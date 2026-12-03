import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


class AnchorPlanTests(unittest.TestCase):
    def test_exact_question_and_candidate_identity(self):
        parent_path=HERE/'container/locked_mmqa_plan.json'
        updated_path=HERE/'locked_mmqa_anchor_v3_plan.json'
        if not parent_path.exists():
            parent_path=HERE.parent/'inputs/parent_mmqa_plan.json'
            updated_path=HERE.parent/'inputs/locked_mmqa_anchor_v3_plan.json'
        parent = json.loads(parent_path.read_text(encoding='utf-8'))
        updated = json.loads(updated_path.read_text(encoding='utf-8'))
        self.assertEqual(len(updated['cases']), 140)
        for old, new in zip(parent['cases'], updated['cases']):
            for key in ('case_id', 'question', 'candidate_keys', 'modality'):
                self.assertEqual(old[key], new[key], (new['case_id'], key))
            self.assertLessEqual(len(new['retrieved_keys']), 5)
            self.assertTrue(set(map(tuple, new['retrieved_keys'])) <= set(map(tuple, new['candidate_keys'])))


if __name__ == '__main__':
    unittest.main()
