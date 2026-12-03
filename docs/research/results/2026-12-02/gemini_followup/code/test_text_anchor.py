import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

HERE=Path(__file__).parent
source=HERE/'hybrid_retriever_candidate.py'
if not source.exists():
    source=HERE/'hybrid_retriever_service.py'
tree=ast.parse(source.read_text(encoding='utf-8'))
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='HybridRetriever')
function=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_preserve_text_anchor')
function.decorator_list=[]
namespace={}
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),function],type_ignores=[])),'<candidate-method>','exec'),namespace)
preserve=namespace['_preserve_text_anchor']


def result(name,modality='image',sparse=None,dense=None):
    return SimpleNamespace(chunk_id=name,modality=modality,artifact_id=None if modality=='text' else name,
        bm25_rank=sparse,vector_rank=dense,source_metadata={})


class TextAnchorTests(unittest.TestCase):
    def setUp(self):
        self.images=[result('i'+str(i)) for i in range(4)]
        self.table=result('t','table')
        self.anchor=result('a','text',1,2)

    def test_preserves_sole_table(self):
        selected=preserve([*self.images,self.table,self.anchor],[*self.images,self.table],5)
        self.assertIn(self.table,selected)
        self.assertIn(self.anchor,selected)
        self.assertEqual(len(selected),5)

    def test_preserves_sole_image(self):
        tables=[result('t'+str(i),'table') for i in range(4)]
        selected=preserve([*tables,self.images[0],self.anchor],[*tables,self.images[0]],5)
        self.assertIn(self.images[0],selected)
        self.assertIn(self.anchor,selected)

    def test_does_not_expand_source_scope(self):
        ranked=self.images+[self.table]
        self.assertEqual(preserve(ranked,ranked,5),ranked)

    def test_existing_text_not_displaced(self):
        ranked=[self.images[0],result('text','text'),*self.images[1:]]
        self.assertEqual(preserve([*ranked,self.anchor],ranked,5),ranked)

    def test_requires_both_channels(self):
        anchor=result('a','text',1,None)
        self.assertEqual(preserve([*self.images,self.table,anchor],[*self.images,self.table],5),[*self.images,self.table])

    def test_does_not_override_top_one(self):
        self.assertEqual(preserve([self.images[0],self.anchor],[self.images[0]],1),[self.images[0]])

    def test_two_distinct_modalities_not_displaced(self):
        ranked=[self.images[0],self.table]
        self.assertEqual(preserve([*ranked,self.anchor],ranked,2),ranked)

    def test_image_caption_not_text_anchor(self):
        self.anchor.source_metadata['block_type']='figure'
        ranked=self.images+[self.table]
        self.assertEqual(preserve([*ranked,self.anchor],ranked,5),ranked)

    def test_no_duplicates(self):
        ranked=[self.anchor,*self.images]
        selected=preserve(ranked,ranked,5)
        self.assertEqual(len({r.chunk_id for r in selected}),len(selected))


if __name__=='__main__':
    unittest.main()
