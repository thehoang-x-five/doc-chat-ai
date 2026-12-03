import unittest
from copy import deepcopy
from scope_allocation_20261203 import ALLOCATION, half_qa_cases, restrict_selection, selected_groups


class AllocationTests(unittest.TestCase):
    def setUp(self):
        self.selection = {model: {
            "recover_confirmed_503": {phase: ["recover"] for phase in ("qa", "critic", "policy")},
            "resume_unsent_or_unattempted": {phase: ["missing"] for phase in ("qa", "critic", "policy")},
            "unattempted_product": ["CMP-01:team"]}
            for model in ["gemini-2.5-flash", "gemini-3-flash", "gemini-2.5-flash-thinking",
                          "gemini-3.5-flash-lite", "gemini-3.1-flash-image", "gemini-2.5-flash-lite"]}

    def test_does_not_mutate_parent_selection(self):
        before = deepcopy(self.selection)
        restrict_selection(self.selection)
        self.assertEqual(before, self.selection)

    def test_exactly_one_model_for_each_nonqa_comparison(self):
        for phase in ("critic", "policy", "product"):
            self.assertEqual(len(ALLOCATION[phase]), 1)

    def test_nonassigned_models_never_get_work(self):
        value = restrict_selection(self.selection)
        for model, record in value.items():
            for stage in ("recover_confirmed_503", "resume_unsent_or_unattempted"):
                for phase, keys in record[stage].items():
                    self.assertEqual(bool(keys), model in ALLOCATION[phase])
            self.assertEqual(bool(record["unattempted_product"]), model in ALLOCATION["product"])

    def test_product_alternatives_share_one_model(self):
        value = restrict_selection(self.selection)
        self.assertEqual([m for m, r in value.items() if r["unattempted_product"]], ["gemini-3-flash"])

    def test_status_excludes_unassigned_historical_experiments(self):
        result = selected_groups([
            {"model": "gemini-3-flash", "qa": {"attempted": 0}, "product": {"planned": 8}},
            {"model": "gemini-2.5-flash", "qa": {"planned": 280}, "policy": {"attempted": 32}},
        ])
        self.assertEqual([(r["model"], r["phase"]) for r in result],
                         [("gemini-3-flash", "product"), ("gemini-2.5-flash", "qa")])

    def test_half_sample_is_stratified(self):
        from collections import Counter
        cases = [{"case_id": f"{kind}-{i}", "modality": kind} for kind in ["text", "image", "table"] for i in range(20)]
        selected = half_qa_cases(cases)
        self.assertEqual(Counter(c["modality"] for c in selected), {"text": 10, "image": 10, "table": 10})

    def test_half_sample_independent_of_input_order(self):
        cases = [{"case_id": str(i), "modality": "text"} for i in range(20)]
        self.assertEqual({c["case_id"] for c in half_qa_cases(cases)},
                         {c["case_id"] for c in half_qa_cases(list(reversed(cases)))})

    def test_half_sample_does_not_use_scores(self):
        cases = [{"case_id": str(i), "modality": "text", "score": i} for i in range(20)]
        changed = [{**c, "score": 999 - c["score"]} for c in cases]
        self.assertEqual({c["case_id"] for c in half_qa_cases(cases)},
                         {c["case_id"] for c in half_qa_cases(changed)})

    def test_duplicate_or_odd_groups_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE"):
            half_qa_cases([{"case_id": "a", "modality": "text"}] * 2)
        with self.assertRaisesRegex(ValueError, "EVEN"):
            half_qa_cases([{"case_id": "a", "modality": "text"}])


if __name__ == "__main__":
    unittest.main()
