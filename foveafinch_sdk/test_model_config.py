"""Pure synthetic developer-alpha provider config tests; no network or model."""
import os,unittest
from unittest.mock import patch
from foveafinch_sdk.model_config import ModelConfig
class ModelConfigTests(unittest.TestCase):
    def guard(self,fn,accept):
        with patch('sheet_lab.api_runtime.urlopen',side_effect=AssertionError('configuration must not request network')) as req:
            if accept:out=fn()
            else:
                with self.assertRaises(ValueError):fn()
                out=None
            self.assertEqual(req.call_count,0)
            return out
    def test_process_only_and_redacted_repr(self):
        d={'FOVEA_API_BASE':'http://127.0.0.1:12345/v1','FOVEA_API_MODEL':'developer-test-id','FOVEA_API_KEY':'test-config-only','FOVEA_PUBLIC_MODEL':'local test planner'}
        with patch.dict(os.environ,d,clear=True):q=self.guard(lambda:ModelConfig.from_env(2),True)
        self.assertNotIn('test-config-only',repr(q));self.assertNotIn('developer-test-id',repr(q));self.assertNotIn('12345',repr(q));self.assertEqual(q.max_calls,2)
    def test_remote_endpoint_rejected(self):self.guard(lambda:ModelConfig('https://invalid.example','x','key','label'),False)
    def test_endpoint_userinfo_rejected(self):self.guard(lambda:ModelConfig('http://a:b@127.0.0.1:12345/v1','x','key','label'),False)
    def test_empty_credential_rejected(self):self.guard(lambda:ModelConfig('http://127.0.0.1:12345/v1','x','','label'),False)
    def test_call_cap_rejected(self):self.guard(lambda:ModelConfig('http://127.0.0.1:12345/v1','x','key','label',999),False)
    def test_public_url_rejected(self):self.guard(lambda:ModelConfig('http://127.0.0.1:12345/v1','x','key','https://invalid.example'),False)
if __name__=='__main__':unittest.main()
