"""Deterministic offline ledger/fault tests: no fake UI inputs or model calls."""
import unittest,time
from .ledger import TicketLedger,now
from .contracts import validate_operations,ContractError
A={'op':'rename','sourceLabel':'Alpha','newLabel':'Alpha New'}
B={'op':'addEdge','sourceLabel':'Alpha New','targetLabel':'Beta'}
C={'op':'addEdge','sourceLabel':'Beta','targetLabel':'Gamma'}
NEW={'op':'fill','sourceLabel':'Gamma','color':'#F8CECC'}
class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.l=TicketLedger('Fixture goal',120,8);p=self.l.propose([A,B,C],1,'manual_supplied');self.ids=self.l.authorize(p['id'],1)
    def test_proposal_not_authorization(self):
        l=TicketLedger('Goal');l.propose([A],1);self.assertIsNone(l.dispatch());self.assertEqual(l.admissions,0)
    def test_unreviewed_no_input(self):
        self.assertIsNone(self.l.dispatch());self.assertEqual(self.l.admissions,0)
    def test_bad_id_no_authorize(self):
        with self.assertRaises(ContractError):self.l.authorize('P999',1)
    def test_pause_during_check_denies(self):
        self.l.start();q=self.l.dispatch();self.l.pause()
        with self.assertRaises(ContractError):self.l.admit(q['id'],q['version'])
        self.l.finish(q['id'],{'ok':False,'reason':'paused'});self.assertEqual(self.l.tickets[q['id']]['status'],'queued');self.assertEqual(self.l.admissions,0)
    def test_revision_during_check_denies_old(self):
        self.l.start();q=self.l.dispatch();v=self.l.revise('New goal',[q['id']],True)
        with self.assertRaises(ContractError):self.l.admit(q['id'],q['version'])
        self.l.finish(q['id'],{'ok':False});n=self.l.dispatch();self.assertEqual(n['operation'],q['operation']);self.assertEqual(n['olderTicketId'],q['id']);self.assertEqual(n['version'],2);self.assertEqual(len(v['reticketedIds']),1)
    def test_cancel_during_check_no_new_mutation(self):
        self.l.start();q=self.l.dispatch();self.l.cancel()
        with self.assertRaises(ContractError):self.l.admit(q['id'],q['version'])
        self.l.finish(q['id'],{'ok':False});self.assertIsNone(self.l.dispatch());self.assertEqual(self.l.admissions,0)
    def test_cancel_during_atomic_macro(self):
        self.l.start();q=self.l.dispatch();self.l.admit(q['id'],q['version']);ev=self.l.cancel()
        self.assertEqual(ev['alreadyAdmittedTicketMayComplete'],q['id']);self.l.finish(q['id'],{'ok':True});self.assertIsNone(self.l.dispatch());self.assertEqual(self.l.admissions,1);self.assertEqual(self.l.verified,1)
    def test_retain_exact_only(self):
        q=self.l.revise('Different goal',[self.ids[1]],True);t=self.l.dispatch();self.assertEqual(t['operation'],B);self.assertEqual(t['olderTicketId'],self.ids[1]);self.assertEqual(len(q['reticketedIds']),1)
    def test_retain_unknown_reject_atomically(self):
        with self.assertRaises(ContractError):self.l.revise('Other',['T999'],True)
        self.assertEqual(self.l.version,1);self.assertEqual(len(self.l.queue),3)
    def test_no_version_old_proposal(self):
        self.l.revise('Other',[],False)
        with self.assertRaises(ContractError):self.l.propose([NEW],1)
    def test_no_cancelled_late_proposal(self):
        self.l.cancel()
        with self.assertRaises(ContractError):self.l.propose([NEW],self.l.version)
    def test_revision_new_proposal_not_auto(self):
        self.l.revise('Other',[self.ids[1]],True);self.l.propose([NEW],2)
        t=self.l.dispatch();self.assertEqual(t['operation'],B);self.l.admit(t['id'],2);self.l.finish(t['id'],{'ok':True});self.assertIsNone(self.l.dispatch());self.assertIsNotNone(self.l.proposal)
    def test_duplicate_active_operation(self):
        p=self.l.propose([B],1)
        with self.assertRaises(ContractError):self.l.authorize(p['id'],1)
    def test_expired_ticket(self):
        self.l.tickets[self.ids[0]]['expiresNs']=now()-1;self.l.start();self.assertIsNone(self.l.dispatch());self.assertEqual(self.l.tickets[self.ids[0]]['status'],'expired')
    def test_step_once(self):
        self.l.start(step=True);q=self.l.dispatch();self.l.admit(q['id'],1);self.l.finish(q['id'],{'ok':True});self.assertIsNone(self.l.dispatch());self.assertEqual(len(self.l.queue),2)
    def test_unverified_rollback_halts(self):
        self.l.start();q=self.l.dispatch();self.l.admit(q['id'],1);self.l.finish(q['id'],{'ok':False,'haltedUnverifiedPhysicalChange':True});self.assertTrue(self.l.halted);self.assertIsNone(self.l.dispatch())
        with self.assertRaises(ContractError):self.l.revise('Other',[],True)
    def test_action_budget(self):
        l=TicketLedger('Goal',max_actions=1);p=l.propose([A,B],1)
        with self.assertRaises(ContractError):l.authorize(p['id'],1)
    def test_grammar_negatives(self):
        bad=[[{'op':'exec','sourceLabel':'x'}],[dict(A,bad='x')],[dict(B,targetLabel='Alpha New')],[dict(NEW,color='#000000')],[{'op':'move','sourceLabel':'A','targetDocumentCenter':[float('nan'),0]}],[A,A],[A]*9,[{'op':'rename','sourceLabel':'X','newLabel':'bad\ntext'}]]
        for x in bad:
            with self.subTest(contract=x),self.assertRaises(ContractError):validate_operations(x)
if __name__=='__main__':unittest.main(verbosity=2)
