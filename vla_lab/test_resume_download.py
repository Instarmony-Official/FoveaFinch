"""No-network tests for resume transport: exact bytes, ranges, and stop semantics."""
import hashlib
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import requests

from . import resume_download as d

DATA=bytes(range(64))
SHA=hashlib.sha256(DATA).hexdigest()
ROW={"index":2,"offset":32,"bytes":len(DATA),"file":"test-segment.bin","sha256":SHA}
TOTAL=128

class FakeResponse:
    def __init__(self, code, first, last, chunks, *, content_range=None):
        self.status_code=code
        self.url="https://synthetic.invalid/no-network"
        self.headers={"Content-Range":content_range or f"bytes {first}-{last}/{TOTAL}","Content-Encoding":"identity"}
        self.chunks=chunks
    def __enter__(self):return self
    def __exit__(self,*a):return False
    def iter_content(self,chunk_size):
        for x in self.chunks:
            if isinstance(x,Exception):raise x
            yield x

class FakeSession:
    def __init__(self,responses):
        self.responses=iter(responses)
        self.ranges=[]
    def get(self,url,headers,stream,timeout):
        self.ranges.append(headers["Range"])
        return next(self.responses)
    def close(self):pass

class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.folder=Path(self.temp.name)
        self.control=d.TransferControl(self.folder/"STOP_DOWNLOAD",time.time()+60,1024**2)
        self.control.delay=lambda seconds:self.control.check()
    def tearDown(self):self.temp.cleanup()
    def simulate(self, responses):
        session=FakeSession(responses);report={}
        with patch.object(d,"public_session",return_value=session),patch.object(d.t,"TOTAL",TOTAL):
            d.one_part("https://synthetic.invalid/no-network",self.folder,ROW,self.control,report)
        return report,session
    def test_exact_response(self):
        r,s=self.simulate([FakeResponse(206,32,95,[DATA[:32],DATA[32:]])])
        self.assertTrue(r["verified"]);self.assertEqual(r["newNetworkBytes"],64)
        self.assertEqual(s.ranges,["bytes=32-95"]);self.assertEqual((self.folder/ROW["file"]).read_bytes(),DATA)
    def test_packet_loss_resumes_from_last_written_byte(self):
        r,s=self.simulate([FakeResponse(206,32,95,[DATA[:17],requests.exceptions.ConnectionError("synthetic packet loss")]),
                           FakeResponse(206,49,95,[DATA[17:]])])
        self.assertTrue(r["verified"]);self.assertEqual(r["newNetworkBytes"],64)
        self.assertEqual(s.ranges,["bytes=32-95","bytes=49-95"])
        self.assertEqual(r["attempts"][0]["networkBodyBytes"],17)
        self.assertEqual(r["attempts"][0]["backoffSeconds"],4)
    def test_frozen_partial_resume(self):
        part=self.folder/(ROW["file"]+".partial")
        part.write_bytes(DATA[:19])
        d.save_checkpoint(self.folder/(ROW["file"]+".checkpoint.json"),ROW,19,hashlib.sha256(DATA[:19]).hexdigest())
        r,s=self.simulate([FakeResponse(206,51,95,[DATA[19:]])])
        self.assertTrue(r["verified"]);self.assertEqual(r["newNetworkBytes"],45)
        self.assertEqual(s.ranges,["bytes=51-95"])
    def test_rate_limit_stops_no_retry(self):
        r,s=self.simulate([FakeResponse(429,32,95,[])])
        self.assertFalse(r["verified"]);self.assertEqual(len(s.ranges),1)
        self.assertEqual(self.control.reason,"http_429")
        self.assertFalse((self.folder/ROW["file"]).exists())
    def test_wrong_content_range_stops(self):
        r,s=self.simulate([FakeResponse(206,0,63,[DATA])])
        self.assertFalse(r["verified"]);self.assertEqual(len(s.ranges),1)
        self.assertFalse((self.folder/ROW["file"]).exists())
    def test_same_size_wrong_hash_never_promotes(self):
        r,s=self.simulate([FakeResponse(206,32,95,[b"x"*64])])
        self.assertFalse(r["verified"]);self.assertFalse((self.folder/ROW["file"]).exists())
        self.assertEqual(r["bytes"],64)
    def test_wrong_partial_hash_never_requests(self):
        sidecar=self.folder/(ROW["file"]+".checkpoint.json");part=self.folder/(ROW["file"]+".partial")
        part.write_bytes(b"x"*16)
        d.save_checkpoint(sidecar,ROW,16,hashlib.sha256(DATA[:16]).hexdigest())
        r,s=self.simulate([])
        self.assertFalse(r["verified"]);self.assertEqual(s.ranges,[])
    def test_explicit_stop_no_network(self):
        self.control.stop.write_text("stop")
        r,s=self.simulate([])
        self.assertFalse(r["verified"]);self.assertEqual(s.ranges,[])
        self.assertEqual(self.control.reason,"stop_file")
    def test_untracked_partial_no_network(self):
        (self.folder/(ROW["file"]+".partial")).write_bytes(DATA[:1])
        r,s=self.simulate([])
        self.assertFalse(r["verified"]);self.assertEqual(s.ranges,[])
    def test_four_attempts_max(self):
        r,s=self.simulate([FakeResponse(206,32,95,[requests.exceptions.ConnectionError("synthetic")]) for _ in range(4)])
        self.assertFalse(r["verified"]);self.assertEqual(len(s.ranges),4)
    def test_preexisting_exact_segment_no_network(self):
        (self.folder/ROW["file"]).write_bytes(DATA)
        r,s=self.simulate([])
        self.assertTrue(r["verified"]);self.assertTrue(r["cached"]);self.assertEqual(s.ranges,[])
if __name__=="__main__":unittest.main(verbosity=2)
