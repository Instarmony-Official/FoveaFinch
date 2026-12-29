"""Synthetic no-network tests: observed part hashes alone never authenticate 2B."""
import hashlib
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from . import resume_2b as b
from . import resume_download as d
from .test_resume_download import FakeResponse, FakeSession

class ObservedTests(unittest.TestCase):
    def setUp(self):
        proof=Path(__file__).resolve().parents[1]/"proof/vla-shadow";proof.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=proof);self.folder=Path(self.temp.name)
        self.control=d.TransferControl(self.folder/"STOP_DOWNLOAD",time.time()+60,1024**2)
        self.control.delay=lambda seconds:self.control.check()
        self.data=bytes(range(32));self.sha=hashlib.sha256(self.data).hexdigest()
        self.row={"index":1,"offset":0,"bytes":32,"file":"observed-01.bin","sha256":None}
    def tearDown(self):self.temp.cleanup()
    def test_real_shape(self):
        m=b.fixed_plan();self.assertFalse(m["originalPartHashesAvailable"])
        self.assertEqual(len(m["parts"]),41);self.assertEqual(m["parts"][-1]["bytes"],74968560)
        self.assertEqual(sum(r["bytes"] for r in m["parts"]),5443677680)
        self.assertTrue(all(r["sha256"] is None for r in m["parts"]))
    def test_unknown_part_hash_observed_receipt_then_revalidate(self):
        session=FakeSession([FakeResponse(206,0,31,[self.data],content_range="bytes 0-31/32")])
        report={}
        with patch.object(d,"public_session",return_value=session):
            d.one_part("https://synthetic.invalid/no-network",self.folder,self.row,self.control,report,32,False)
        self.assertTrue(report["verified"]);self.assertFalse(report["officialOriginalPartShaAvailable"])
        self.assertEqual(report["sha256"],self.sha)
        self.assertEqual(session.ranges,["bytes=0-31"])
        with patch.object(d,"public_session",side_effect=AssertionError("Unexpected network")):
            again={};d.one_part("https://synthetic.invalid/no-network",self.folder,self.row,self.control,again,32,False)
        self.assertTrue(again["verified"]);self.assertTrue(again["cached"])
    def test_wrong_observed_completed_sha_refuses(self):
        p=self.folder/self.row["file"];p.write_bytes(b"x"*32)
        d.save_checkpoint(self.folder/(self.row["file"]+".checkpoint.json"),self.row,32,self.sha)
        report={}
        with patch.object(d,"public_session",side_effect=AssertionError("Unexpected network")):
            d.one_part("https://synthetic.invalid/no-network",self.folder,self.row,self.control,report,32,False)
        self.assertFalse(report["verified"])
    def test_original_08b_mode_cannot_accept_unknown_sha(self):
        report={}
        with patch.object(d,"public_session",side_effect=AssertionError("Unexpected network")):
            d.one_part("https://synthetic.invalid/no-network",self.folder,self.row,self.control,report,32,True)
        self.assertFalse(report["verified"])
    def fixture(self,data,wanted):
        # ONLY synthetic bytes, with separate observed per-part SHA.
        m={"files":{"model.safetensors":(len(data),"sha256",wanted)}}
        rows=[];offset=0
        for i,a in enumerate(range(0,len(data),9)):
            chunk=data[a:a+9];r={"index":i+1,"offset":offset,"bytes":len(chunk),"file":f"local-{i}.bin","sha256":None}
            (self.folder/r["file"]).write_bytes(chunk)
            d.save_checkpoint(self.folder/(r["file"]+".checkpoint.json"),r,len(chunk),hashlib.sha256(chunk).hexdigest())
            rows.append(r);offset+=len(chunk)
        return rows,m
    def test_observed_parts_and_full_official_sha_promote(self):
        rows,m=self.fixture(self.data,self.sha);dst=self.folder/"model.safetensors"
        with patch.multiple(b,TOTAL=len(self.data),FULL_SHA=self.sha,SPEC=m):
            self.assertEqual(b.assemble_observed(rows,self.folder,dst,self.control),dst)
        self.assertEqual(dst.read_bytes(),self.data)
    def test_forged_all_observed_valid_hashes_fail_full_sha(self):
        rows,m=self.fixture(b"x"*32,self.sha);dst=self.folder/"model.safetensors"
        with patch.multiple(b,TOTAL=32,FULL_SHA=self.sha,SPEC=m):
            with self.assertRaises(ValueError):b.assemble_observed(rows,self.folder,dst,self.control)
        self.assertFalse(dst.exists());self.assertTrue((self.folder/"model.safetensors.modelscope-assembled").exists())
    def test_changed_local_part_fails_before_promote(self):
        rows,m=self.fixture(self.data,self.sha);dst=self.folder/"model.safetensors"
        p=self.folder/rows[0]["file"];p.write_bytes(b"x"*rows[0]["bytes"])
        with patch.multiple(b,TOTAL=32,FULL_SHA=self.sha,SPEC=m):
            with self.assertRaises(ValueError):b.assemble_observed(rows,self.folder,dst,self.control)
        self.assertFalse(dst.exists())
if __name__=="__main__":unittest.main(verbosity=2)
