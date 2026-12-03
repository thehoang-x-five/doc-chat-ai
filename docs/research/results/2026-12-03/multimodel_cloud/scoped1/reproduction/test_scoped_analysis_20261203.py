import unittest
from types import SimpleNamespace
from scoped_analysis_20261203 import json_shape_diagnosis, qa_statistics


class AnalysisTests(unittest.TestCase):
    def test_schema_is_diagnosed_not_coerced(self):
        self.assertEqual(json_shape_diagnosis('{"answers":["x"],"citations":["[1]"]}'),
                         'citation_array_instead_of_contract_string')

    def test_truncated_json_is_not_repaired(self):
        self.assertEqual(json_shape_diagnosis('{"answers":["x"'), 'not_complete_json')

    def test_no_final_score_until_all_pairs_attempted(self):
        scorer = SimpleNamespace(list_em=lambda *_:1, list_f1=lambda *_:1)
        keys = {'q:1:B0','q:2:B0','q:1:M02','q:2:M02'}
        records = [{'key':'q:1:B0','configuration':'B0','status':'answered','answers':['x'],'gold_answers':['x']}]
        metrics, _ = qa_statistics(records, keys, scorer)
        self.assertIsNone(metrics[0]['f1_all_planned'])
        self.assertTrue(metrics[0]['scores_pending_full_coverage'])

    def test_error_with_existing_raw_answer_still_scores_zero(self):
        scorer = SimpleNamespace(list_em=lambda *_:1, list_f1=lambda *_:1)
        keys = {'q:1:B0','q:2:B0','q:1:M02','q:2:M02'}
        records = [{'key':key,'configuration':key.split(':')[-1],'status':'answered',
                    'answers':['x'],'gold_answers':['x']} for key in sorted(keys)]
        records[0].update(status='error', error_code='ANSWER_FORMAT_INVALID',
                          raw_answer='{"answers":["x"],"citations":["[1]"]}')
        metrics, failures = qa_statistics(records, keys, scorer)
        self.assertEqual(metrics[0]['planned'], 2)
        self.assertEqual(metrics[0]['f1_all_planned'], .5)
        self.assertEqual(failures[0]['schema_diagnosis'], 'citation_array_instead_of_contract_string')

    def test_unselected_rows_do_not_change_half_sample_denominator(self):
        scorer = SimpleNamespace(list_em=lambda *_:1, list_f1=lambda *_:1)
        records = [{'key':'outside:B0','configuration':'B0','status':'answered','answers':['x'],'gold_answers':['x']}]
        metrics, _ = qa_statistics(records, {'selected:B0','selected:M02'}, scorer)
        self.assertEqual(metrics[0]['planned'],1)
        self.assertEqual(metrics[0]['attempted'],0)


if __name__ == '__main__':
    unittest.main()
