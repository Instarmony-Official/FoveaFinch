"""Adversarial guard and actual Playwright-independent input trace checks."""
from time import perf_counter
from copy import deepcopy
from .control import validate,Ticket,Transport
from .vision import Feature
import unittest

class Mock:
    def __init__(self):self.calls=[];self.mouse=self;self.keyboard=self
    def click(self,*a,**k):self.calls.append(("click",a))
    def move(self,*a,**k):self.calls.append(("move",a))
    def up(self,*a,**k):self.calls.append(("up",a))
    def down(self,*a,**k):self.calls.append(("down",a))
    def press(self,*a,**k):self.calls.append(("press",a))

class Guard(unittest.TestCase):
    def test_invalid_contracts(self):
        base={"action":"click_each","target":{"color":"gold"}}
        cases=[None,[],{},"click",{"action":"execute_js"},{"action":"click_each"},{"action":"hold","data":"bad"}]
        for k,v in [("ttl",181),("ttl",0),("ttl",float("nan")),("ttl",True),("interval",0),("interval",10),("offset",[1]),("offset",[81,0]),("offset",[0,"a"]),("keys",["x"])]:
            cases.append(dict(base,**{k:v}))
        for k,v in [("color","unknown"),("x",0),("minW",-1),("maxW",float("inf")),("minArea","4"),("minFill",1.1),("region",[0,0,1280,899]),("region",[9,185,10,170]),("moving","yes"),("excludeColor","bad"),("excludeRadius",-1),("excludeMinArea",-1)]:
            p=deepcopy(base);p["target"][k]=v;cases.append(p)
        cases.extend([{"action":"key_pulse","key":"Alt+F4"},{"action":"key_pulse","key":"Enter"},{"action":"key_toward","target":{"color":"gold"}},{"action":"pointer_follow","target":{"color":"gold"},"axis":"bad"},{"action":"drag_pair","target":{"color":"gold"},"other":{"color":"bad"}},{"action":"line_cross","target":{"color":"gold"},"line":130,"lanes":[[10,20,"a"]]},{"action":"line_cross","target":{"color":"gold"},"line":500,"lanes":[[30,20,"a"]]}])
        for p in cases:
            with self.subTest(p=p):self.assertFalse(validate(p))
        print("invalid-contract checks",len(cases))
    def test_transport_illegal(self):
        m=Mock();t=Transport(m);now=perf_counter()
        for x,y in [(-1,500),(1300,500),(600,70),(600,899),(float("nan"),480),(8,179),(1273,300),(100,836)]:
            self.assertFalse(t.send("click",0,now,x=x,y=y))
        self.assertFalse(t.send("move",0,now-1,x=500,y=500))
        self.assertFalse(t.send("press",0,now,key="Alt+F4"))
        self.assertFalse(t.send("drag",0,now,x=500,y=500,u=1200,v=50))
        self.assertFalse(t.send("unknown",0,now))
        t.focus=False;self.assertFalse(t.send("click",0,now,x=500,y=500));t.focus=True
        t.enabled=False;self.assertFalse(t.send("click",0,now,x=500,y=500))
        self.assertEqual(m.calls,[])
    def test_tickets(self):
        m=Mock(); tr=Transport(m); now=perf_counter()
        f=Feature("tan",500,500,40,50,1500,.75,id=1)
        near=Feature("red",500,470,40,30,500,.5,id=2)
        p={"action":"click_each","target":{"color":"tan","excludeColor":"red","excludeRadius":60,"excludeMinArea":100},"ttl":10}
        t=Ticket(p,now,True)
        self.assertFalse(t.step([f,near],tr,now,now))
        self.assertTrue(t.step([f],tr,now,now))
        self.assertFalse(t.step([f],tr,now,now+.25))
        self.assertFalse(t.step([f],tr,now,now+11))
        self.assertFalse(Ticket({"action":"pointer_follow","target":{"color":"tan"}},now,True).step([f,f],tr,now,now))
        d=Ticket(p,now,False);self.assertTrue(d.step([f],tr,now,now));self.assertTrue(d.done);self.assertFalse(d.step([f],tr,now,now+.2))
        self.assertEqual(len(tr.events),2)
if __name__=="__main__":unittest.main(verbosity=2)
