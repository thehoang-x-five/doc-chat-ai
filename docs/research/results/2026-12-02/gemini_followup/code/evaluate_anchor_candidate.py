"""Rank-policy replay on archived predictions, not fresh retrieval or QA inference."""
import ast
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
SOURCE=Path(r'C:\Users\THINKPAD\Documents\TheDocAI_Experiments_2026_11_27\collected\runtime\results\mmqa-retrieval-bounded-cpu\20261126T174849Z\multimodalqa_retrieval_predictions.jsonl')
OUT=HERE/'runs'/'anchor_candidate_20261202_v2'
candidate=HERE/'hybrid_retriever_candidate.py'
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,default=SOURCE)
parser.add_argument('--candidate',type=Path,default=candidate)
parser.add_argument('--output',type=Path,default=OUT)
args=parser.parse_args()
SOURCE,candidate,OUT=args.source,args.candidate,args.output
OUT.mkdir(parents=True,exist_ok=True)
tree=ast.parse(candidate.read_text(encoding='utf-8'))
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='HybridRetriever')
function=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_preserve_text_anchor')
function.decorator_list=[]
namespace={}
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),function],type_ignores=[])),'<actual-candidate-method>','exec'),namespace)
preserve=namespace['_preserve_text_anchor']
protocol={'method':'keep one agreed text anchor only if no text is in top5; replace only a repeated modality, preserving sole image/table sources',
    'uses_gold_for_selection':False,'ranking_policy_replay':True,'fresh_retrieval':False,'model_calls':0,
    'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'seed':20261202}
(OUT/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
rows=[]
for line in SOURCE.read_text(encoding='utf-8').splitlines():
    case=json.loads(line)
    ranking=[tuple(k) for k in case['native_hybrid_rrf']]
    sparse={tuple(k):i for i,k in enumerate(case['bm25'],1)}
    dense={tuple(k):i for i,k in enumerate(case['dense'],1)}
    objects=[SimpleNamespace(key=k,modality=k[0],artifact_id=None if k[0]=='text' else k[1],
        bm25_rank=sparse.get(k),vector_rank=dense.get(k),source_metadata={}) for k in ranking]
    selected=[o.key for o in preserve(objects,objects,5)]
    gold={tuple(k) for k in case['gold']}
    before=len(gold.intersection(ranking[:5]))/len(gold) if gold else 0
    after=len(gold.intersection(selected))/len(gold) if gold else 0
    rows.append({'case_id':case['case_id'],'modality':case['modality'], 'before_recall5':before,
        'after_recall5':after,'changed':selected!=ranking[:5],
        'before_keys':ranking[:5],'after_keys':selected,'gold':sorted(gold)})
with (OUT/'raw_policy_replay.jsonl').open('w',encoding='utf-8') as handle:
    for row in rows:
        handle.write(json.dumps(row)+'\n')
summary={'evaluation_type':'offline_rank_policy_replay','cases':len(rows), 'model_calls':0,
    'before_recall5':sum(r['before_recall5'] for r in rows)/len(rows),
    'after_recall5':sum(r['after_recall5'] for r in rows)/len(rows),
    'changed':sum(r['changed'] for r in rows),
    'improved':sum(r['after_recall5']>r['before_recall5'] for r in rows),
    'worsened':sum(r['after_recall5']<r['before_recall5'] for r in rows),
    'per_modality':{}}
for modality in sorted({r['modality'] for r in rows}):
    subset=[r for r in rows if r['modality']==modality]
    summary['per_modality'][modality]={'cases':len(subset),'before':sum(r['before_recall5'] for r in subset)/len(subset),
        'after':sum(r['after_recall5'] for r in subset)/len(subset)}
rng=random.Random(20261202)
deltas=[r['after_recall5']-r['before_recall5'] for r in rows]
samples=sorted(sum(rng.choices(deltas,k=len(deltas)))/len(deltas) for _ in range(2000))
summary['paired_question_bootstrap_delta_ci95']=[samples[49],samples[1949]]
summary['limitations']='Known development questions; replayed archived ranks, not a fresh retrieval or held-out test. No evidence of QA improvement without model evaluation.'
(OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
with (OUT/'per_modality.csv').open('w',newline='',encoding='utf-8-sig') as handle:
    writer=csv.DictWriter(handle,fieldnames=['modality','cases','before','after'])
    writer.writeheader()
    writer.writerows({'modality':m,**v} for m,v in summary['per_modality'].items())
print(json.dumps(summary),flush=True)
