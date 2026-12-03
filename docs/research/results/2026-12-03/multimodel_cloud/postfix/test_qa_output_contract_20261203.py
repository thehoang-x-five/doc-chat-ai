import unittest
from qa_output_contract_20261203 import answer_schema, source_contract


class OutputContractTests(unittest.TestCase):
    def test_direct_has_no_legal_source_marker(self):
        self.assertEqual(answer_schema(0)['properties']['citations']['enum'], [''])
        self.assertIn('general knowledge', source_contract(0))

    def test_top5_all_citation_combinations_are_in_scope(self):
        values = answer_schema(5)['properties']['citations']['enum']
        self.assertEqual(len(values), 32)
        self.assertIn('[1] [3] [5]', values)
        self.assertFalse(any('[6]' in v for v in values))

    def test_does_not_force_answer_or_require_gold(self):
        schema = answer_schema(3)
        self.assertNotIn('minItems', schema['properties']['answers'])
        self.assertEqual(schema['properties']['answers']['items']['type'], 'string')
        self.assertEqual(schema['properties']['citations']['type'], 'string')

    def test_invalid_counts_fail_closed(self):
        for count in [-1, 6, True, '1']:
            with self.assertRaises(ValueError):
                answer_schema(count)


if __name__ == '__main__':
    unittest.main()
