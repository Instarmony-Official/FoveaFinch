"""The actual native loading metadata may include sets in Transformers 5.x."""
import json
import unittest
from .run_shadow import loading_json
class LoadingDiagnosticsTests(unittest.TestCase):
    def test_empty_sets_preserve_pass(self):
        v=loading_json({"missing_keys":set(),"unexpected_keys":frozenset(),"error_msgs":[]})
        self.assertFalse(any(v.values()));self.assertEqual(json.loads(json.dumps(v)),v)
    def test_nonempty_sets_preserve_failure_and_reasons(self):
        v=loading_json({"missing_keys":{"tensor_b","tensor_a"},"unexpected_keys":frozenset(),"mismatched_keys":[("q",1,2)]})
        self.assertTrue(any(v.values()));self.assertEqual(v["missing_keys"],["tensor_a","tensor_b"]);self.assertEqual(v["mismatched_keys"],[["q",1,2]])
if __name__=="__main__":unittest.main(verbosity=2)
