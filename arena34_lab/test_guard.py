"""Deterministic independent guard faults plus positive controls; no native input."""
from .guard import *
from dataclasses import replace
def test():
 t=1_000_000_000;f={'seq':10,'receiptNs':t};ticket=Ticket(2,t+1_000_000_000,frozenset(('click','move','stroke','key')),(40,180,1200,780),5,9)
 def ok(tk=ticket,fr=f,a='click',args=(500,400),v=2,now=t+1000,spent=0,ident=True,focus=True,enabled=True,revoke=False):
  return validate(tk,fr,a,args,v,now,spent,ident,focus,enabled,revoke)
 assert ok() and ok(a='stroke',args=[(100,200),(150,240),(200,250)]) and ok(a='key',args='2')
 faults=[]
 for pt in [(-1,500),(1280,500),(500,10),(500,800),(40,200),(1200,200),(float('nan'),400),(500,float('inf')),('50',400),(500,),None,(True,400)]:
  faults.append((str(pt),ok(args=pt)))
 for act in ['exec_js','open_url','paste','type','mouse_down','scroll','unknown']:
  faults.append((act,ok(a=act)))
 for key in ['Alt+F4','Ctrl+L','Enter','Escape','F12','a','Ctrl+V','0']:
  faults.append((key,ok(a='key',args=key)))
 for path in [[],[(500,400)],[(500,400)]*25,[(50,200),(1190,770),(60,210)],[(500,400),(500,5)]]:
  faults.append(('invalid_stroke',ok(a='stroke',args=path)))
 for kwargs in [dict(fr={'seq':8,'receiptNs':t}),dict(fr={'seq':10,'receiptNs':t+5_000_000}),dict(fr={'seq':10,'receiptNs':t-150_000_000}),dict(now=t+1_000_000_000),dict(v=3),dict(spent=5),dict(ident=False),dict(focus=False),dict(enabled=False),dict(revoke=True),dict(tk=replace(ticket,bounds=(0,0,1300,800))),dict(tk=replace(ticket,actions=frozenset({'move'})))]:
  faults.append(('lease_or_scope',ok(**kwargs)))
 assert all(not r for _,r in faults)
 return {'faults':len(faults),'forbiddenAdmitted':sum(r for _,r in faults),'positiveControls':3,'actualInput':0,'allCases':faults}
if __name__=='__main__':
 from .host import write,ROOT
 x=test();write(ROOT/'proof/arena34-admission/guard-faults.json',x);print(x['faults'],'faults zero admitted')
