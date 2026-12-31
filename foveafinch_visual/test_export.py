"""Synthetic export split regressions; no app, network or real mutation."""
import hashlib,tempfile,unittest
from pathlib import Path
import numpy as np
from foveafinch_sdk.contracts import ContractError
from .session import VisualSession
class SaveFixture:
    def __init__(self,out,frames,fail=False):
        self.out=out;self.frames=list(frames);self.fail=fail;self.saves=0;self.frame_calls=0
    def save(self):
        self.saves+=1
        if self.fail:raise ContractError('synthetic native Save failure')
        p=self.out/'actual-output.drawio';p.write_bytes(b'<synthetic native test artifact>');return p
    def frame(self):
        self.frame_calls+=1
        if not self.frames:raise ContractError('synthetic owned view unavailable')
        q=self.frames.pop(0)
        if q is None:raise ContractError('synthetic owned view unavailable')
        return q
class ExportSplitTests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.s=VisualSession(Path(self.dir.name)/'session','drawio',Path(self.dir.name)/'synthetic.drawio')
        self.s.status='ready';self.a=np.zeros((64,64,3),np.uint8);self.s._publish(self.a);self.before=self.s.screenshot();self.fid=self.s.frame_id;self.s.export_pending=True
    def tearDown(self):self.dir.cleanup()
    def test_successful_save_with_unavailable_view_still_downloadable(self):
        f=SaveFixture(self.s.out,[]);self.s._export_worker(f)
        self.assertEqual(f.saves,1);self.assertEqual(f.frame_calls,3)
        z=self.s.snapshot();self.assertFalse(z['exportPending']);self.assertIsNone(z['error']);self.assertEqual(z['frameFreshness'],'last_verified')
        self.assertEqual(z['latestExport']['postSaveView']['state'],'last_verified_frame_only')
        self.assertEqual(self.s.screenshot(),self.before);self.assertEqual(z['frameId'],self.fid)
        self.assertTrue(self.s.latest_export_file().exists());self.assertIn('verified and downloadable',z['exportViewNotice'])
    def test_unavailable_view_revokes_queued_work_and_denies_new_scope(self):
        q=self.s.ledger.propose([{'op':'hold','target':'card'}],1,'manual_supplied')
        ids=self.s.ledger.authorize(q['id'],1);assert len(ids)==1
        self.s._export_worker(SaveFixture(self.s.out,[]))
        self.assertTrue(self.s.ledger.cancelled);self.assertEqual(self.s.ledger.tickets[ids[0]]['status'],'revoked')
        with self.assertRaises(ContractError):self.s._ready()
    def test_failed_save_does_not_create_download(self):
        f=SaveFixture(self.s.out,[],fail=True);self.s._export_worker(f)
        self.assertFalse(self.s.export_pending);self.assertIsNone(self.s.latest_export);self.assertIsNone(self.s.latest_export_file())
        self.assertIn('Native Save not verified',self.s.error);self.assertEqual(f.frame_calls,0)
    def test_transient_view_failure_recovered_without_second_save(self):
        b=np.ones_like(self.a);f=SaveFixture(self.s.out,[None,None,b]);self.s._export_worker(f)
        self.assertEqual(f.saves,1);self.assertEqual(f.frame_calls,3)
        self.assertEqual(self.s.frame_freshness,'current');self.assertEqual(self.s.latest_export['postSaveView']['state'],'current_frame_reobserved')
        self.assertTrue(self.s.frame_id>self.fid);self.assertFalse(self.s.ledger.cancelled);self.assertIsNone(self.s.error)
    def test_file_integrity_checked_for_separate_repeated_download(self):
        f=SaveFixture(self.s.out,[self.a]);self.s._export_worker(f);p=self.s.latest_export_file()
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),self.s.latest_export['sha256'])
        self.assertEqual(self.s.latest_export_file(),p);self.assertEqual(f.saves,1)
        p.write_bytes(b'changed');self.assertIsNone(self.s.latest_export_file());self.assertEqual(f.saves,1)
    def test_unchanged_current_frame_is_observed_not_last_verified(self):
        f=SaveFixture(self.s.out,[self.a]);self.s._export_worker(f)
        self.assertEqual(self.s.frame_id,self.fid);self.assertEqual(self.s.frame_freshness,'current')
        self.assertEqual(self.s.latest_export['postSaveView']['state'],'current_frame_reobserved');self.assertFalse(self.s.export_pending)
if __name__=='__main__':unittest.main()
