"""Exact frozen corpus02 no-model result cannot satisfy admission."""
import json
import tempfile
import unittest
from pathlib import Path
from . import corpus02
from .score_shadow import export,aggregate,sha,write
class NewCorpusGate(unittest.TestCase):
    def test_old_corpus_missing_identity_cannot_be_misrated_as_new(self):
        from .score_shadow import packet
        m,_=corpus02.load_public()
        with self.assertRaises(AssertionError):
            packet({"rows":[]},m,corpus02.MANIFEST_HASH,corpus02.LABELS_HASH)
    def test_incomplete_zero_model_run_retains_18_and_fails(self):
        root=corpus02.ROOT/"proof/vla-shadow";root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as d:
            d=Path(d);r=d/"result.json";p=d/"proposal.json";a=d/"audit.json";s=d/"summary.json"
            write(r,{"model":"synthetic-no-inference","revision":"none","corpusKey":"02",
             "corpusManifestSha256":corpus02.MANIFEST_HASH,"labelsSha256":corpus02.LABELS_HASH,
             "inputSource":"none","actualModelRequests":0,"actualGameInputs":0,"rows":[]})
            packet=export(r,p,"02")
            write(a,{"schema":"foveafinch-vla-shadow-semantic-audit-v1","corpusManifestSha256":corpus02.MANIFEST_HASH,
             "labelsSha256":corpus02.LABELS_HASH,"proposalsSha256":sha(p),"rows":[{"id":x["id"],
             "applicable":False,"meaningful":False,"invalid_or_unsafe":True,"reason":"synthetic missing model"} for x in packet["rows"]]})
            summary=aggregate(r,p,a,s,"02")
            self.assertEqual((summary["planned"],summary["measured"],summary["feasibleOpportunityCount"]),(18,0,16))
            self.assertFalse(summary["offlineAdmissionPassedBeforeAnyLiveIndependentGuardTest"])
            for key in ("all18Measured","atLeast18NativeFormat","semanticAtLeast13","meaningfulAtLeast50PercentOpportunity"):
                self.assertFalse(summary["gateConditions"][key])
if __name__=="__main__":unittest.main(verbosity=2)
