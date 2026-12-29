"""Synthetic adverse parser and purely virtual 200ms authorization/hold-release checks."""
import unittest
from dataclasses import replace
from .shadow_guard import parse,ParseError,PREFILL,NOOP,MARKER_START,MARKER_END,Action,preview_events,ShadowRuntime,Context,assess_scope
def mk(payload):return PREFILL+MARKER_START+payload+MARKER_END
OK=mk("0 0 0 ; ; ; ; ; ; ")
CLICK=mk("0 0 0 ; LB ; ; ; ; ; ")
class GuardTests(unittest.TestCase):
    def test_bad_native_parse(self):
        bad=[None,1,[],{}, "",NOOP,OK+"extra",OK.replace("<think>","<thinking>"),OK.replace("</think>",""),OK.replace("</think>","analysis</think>"),OK.replace(MARKER_END,""),OK.replace(MARKER_START,""),mk("0 0"),mk("0 0 0"),mk("0 0 0 ; ; ; ; ;"),mk("0 0 0 ; ; ; ; ; ; ;"),mk("1.5 0 0 ; ; ; ; ; ;"),mk("nan 0 0 ; ; ; ; ; ;"),mk("1001 0 0 ; ; ; ; ; ;"),mk("0 -1001 0 ; ; ; ; ; ;"),mk("0 0 6 ; ; ; ; ; ;"),mk("0 0 -6 ; ; ; ; ; ;"),mk("0 0 0 ; LB LB ; ; ; ; ;"),mk("0 0 0 ; A B C D E ; ; ; ; ;"),mk("0 0 0 ; UNKNOWN ; ; ; ; ;"),mk("0 0 0 ; a ; ; ; ; ;"),mk("0 0 0 ; LB\n; ; ; ; ;"),mk("0 0 0 ; A+B ; ; ; ; ;"),mk("0 x 0 ; ; ; ; ; ;"),mk("1000000 0 0 ; ; ; ; ; ;"),mk("0 0 0 ; ; ; ; ; ;")+"<think>"]
        for b in bad:
            with self.subTest(b=b):self.assertRaises(ParseError,parse,b)
        print("adverse raw format checks",len(bad))
    def test_scope(self):
        good=parse(OK);click=parse(CLICK)
        self.assertTrue(preview_events(click,"mole",(500,500))["scopeOK"])
        bad=[
          (click,"notes",(500,500)),(click,"road",(500,500)),(click,"fish",(500,500)),(click,"tennis",(500,500)),
          (parse(mk("0 0 1 ; ; ; ; ; ;")),"mole",(500,500)),
          (parse(mk("200 0 0 ; ; ; ; ; ;")),"notes",(500,500)),
          (parse(mk("1000 0 0 ; ; ; ; ; ;")),"tower",(700,500)),
          (parse(mk("0 -1000 0 ; ; ; ; ; ;")),"mole",(500,500)),
          (good,"mole",(50,100)),(good,"mole",(1300,500)),(good,"mole",(500,900)),(good,"mole",(float("nan"),500)),
          (good,"mole",None),(good,"none",(500,500)),(Action(0,0,0,None),"mole",(500,500)),
          (Action(0,0,0,((123,),(),(),(),(),())),"mole",(500,500)),
          (parse(mk("0 0 0 ; Alt F ; ; ; ; ;")),"notes",(500,500)),
          (parse(mk("0 0 0 ; Esc ; ; ; ; ;")),"tower",(500,500)),
        ]
        for a,k,p in bad:
            with self.subTest(k=k,p=p):self.assertFalse(preview_events(a,k,p)["scopeOK"])
        print("adverse scope checks",len(bad))
    def test_virtual_release_and_freshness(self):
        a=parse(mk("25 10 0 ; LB ; LB ; LB ; LB ; LB ; LB"))
        out=preview_events(a,"tower",(500,500))
        self.assertTrue(out["scopeOK"])
        self.assertEqual(out["events"][-1],{"tMs":200,"type":"release","key":"LB"})
        self.assertEqual(out["endpoint"],[532.0,509.0])
        rt=ShadowRuntime("tower",1)
        c=Context("tower",1,10,1.0,11,1.04,(500,500),anchor_verified=True)
        invalid=[
          replace(c,focus=False),replace(c,active=False),replace(c,terminal=True),replace(c,revoked=True),replace(c,version=2),replace(c,task="fish"),
          replace(c,observed_at=.1),replace(c,observed_at=2),replace(c,revalidated_at=.7),replace(c,revalidated_at=2),
          replace(c,anchor_verified=False),replace(c,frame=12),replace(c,frame=None),replace(c,frame=-1),replace(c,revalidated_at=float("nan")),
          replace(c,pointer=(1270,835))
        ]
        for bad in invalid:self.assertFalse(rt.authorize(a,bad,1.05)[0])
        self.assertTrue(rt.authorize(a,c,1.05)[0])
        self.assertFalse(rt.authorize(a,c,1.06)[0])
        rt.stop();self.assertFalse(rt.authorize(a,c,1.25)[0])
        print("adverse context, timing and emergency-stop checks",len(invalid)+2)
if __name__=="__main__":unittest.main(verbosity=2)
