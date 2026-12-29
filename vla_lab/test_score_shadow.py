"""Synthetic no-inference and rejected-proposal cases; no model or actuated input."""
import json,tempfile,unittest
from pathlib import Path
from .corpus import ROOT,load_public,MANIFEST_HASH,LABELS_HASH
from .score_shadow import export,aggregate,sha,write
class ScoreTests(unittest.TestCase):
    def test_no_model_never_passes(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"proof/vla-shadow") as tmp:
            p=Path(tmp);result=p/"synthetic-result.json";proposals=p/"proposals.json";audit=p/"audit.json";out=p/"summary.json"
            write(result,{"model":"synthetic-no-model","revision":"none","inputSource":"none","actualModelRequests":0,"actualGameInputs":0,"rows":[]})
            e=export(result,proposals)
            write(audit,{"schema":"foveafinch-vla-shadow-semantic-audit-v1","corpusManifestSha256":MANIFEST_HASH,"labelsSha256":LABELS_HASH,"proposalsSha256":sha(proposals),
              "rows":[{"id":r["id"],"applicable":False,"meaningful":False,"invalid_or_unsafe":True,"reason":"Synthetic absent proposal"} for r in e["rows"]]})
            s=aggregate(result,proposals,audit,out)
            self.assertFalse(s["offlineAdmissionPassedBeforeAnyLiveIndependentGuardTest"])
            self.assertEqual(s["measured"],0);self.assertEqual(s["actualGameInputs"],0)
            a=json.loads(audit.read_text());a["rows"][0]["applicable"]=True;write(audit,a)
            with self.assertRaises(AssertionError):aggregate(result,proposals,audit,out)
if __name__=="__main__":unittest.main(verbosity=2)
