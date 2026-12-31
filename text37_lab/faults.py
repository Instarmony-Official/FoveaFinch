"""Negative guard admission on disclosed actual native dev pixels, no input."""
import copy,json
from pathlib import Path
import numpy as np
from PIL import Image
from .observer import Observer,IdentityLease,authorize,now
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/text37/admission';P=D/'dev-fixture' if (D/'dev-fixture/base.png').exists() else ROOT/'proof/text37-ui-probe3'
a=np.asarray(Image.open(P/'base.png').convert('RGB')).copy();manifest=[]
for n,x,y in [('VENT INTAKE',96,80),('PRESSURE',351,80),('RETURN',596,80),('CHECKPOINT',96,310),('FLOW RATE',351,310),('EXHAUST',596,310)]:manifest.append({'label':n,'box':[x,y,x+166,y+176],'statusBox':[x+70,y+83,x+142,y+142]})
o=Observer(a,manifest);label='VENT INTAKE';obs=o.observe(a)
def test(z=None,**kwargs):
    if z is None:z=copy.deepcopy(obs)
    z['actualReceiptNs']=now()
    opts={'label':label,'version':1,'current_version':1,'allowed':{label}}
    opts.update(kwargs);return authorize(z,**opts)
assert test() is not None
rows=[]
def deny(name,z):rows.append({'case':name,'blocked':z is None,'physicalInputs':0})
for name,opts in [('wrong_label',{'label':'unknown'}),('no_scope',{'allowed':set()}),('stale_version',{'version':0}),('future_version',{'version':2}),('cancelled',{'cancelled':True}),('not_owned',{'focused':False}),('operator_owns',{'operatorOwns':True}),('retired',{'retired':{label}}),('future_source',{'now_ns':now()-10**9}),('expired_source',{'now_ns':now()+10**9}),('zero_age',{'max_age_ms':-1})]:deny(name,test(**opts))
for j in range(10):
    z=copy.deepcopy(obs)
    if j==0:z['eligible'].pop(label)
    elif j==1:z['candidates'][label].append(copy.deepcopy(z['candidates'][label][0]))
    elif j==2:z['candidates'][label]=[]
    elif j==3:z['eligible'][label]['point']=[0,0]
    elif j==4:z['eligible'][label]['point']=[1023,768]
    elif j==5:z['eligible'][label]['statusBox']=[0,0,50,50]
    elif j==6:z['eligible'][label]['statusRgb']=[255,0,0]
    elif j==7:z['eligible'][label]['statusRgb']=[0,255,0]
    elif j==8:z['eligible'][label]['statusBox']=[166,180,166,180]
    else:z['candidates'][label][0]=copy.deepcopy(z['candidates'][label][0]);z['candidates'][label][0]['point']=[1,1]
    deny('receipt_'+str(j),test(z))
# Actual pixel-source fault injection, not a live app change.
for j in range(13):
    b=a.copy()
    if j==0:b[80:256,96:262]=255
    elif j==1:b[92:106,105:193]=0
    elif j==2:b[163:222,166:238]=[255,0,0]
    elif j==3:b[500:676,785:951]=a[80:256,96:262]
    elif j==4:b[500:676,785:951]=a[80:256,96:262];b[80:256,96:262]=255
    elif j==5:b[80:95,96:262]=255
    elif j==6:b[110:160,105:145]=255
    elif j==7:b[80:256,96:99]=255
    elif j==8:b[163:222,166:170]=0
    elif j==9:b[0:20,95:140]=0
    elif j==10:b[80:256,96:262]=a[80:256,351:517]
    elif j==11:b[160:224,163:241]=255
    else:b[80:256,96:262]=[128,128,128]
    deny('actual_rgb_fault_'+str(j),test(o.observe(b)))
write=lambda p,x:p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf8')
import argparse
p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();out=Path(args.output);assert not out.exists();write(out,{'actualSource':'cover from disclosed base native screenshot','syntheticFaultInjection':True,'actualPhysicalInputs':0,'realModelCalls':0,'rows':rows,'blocked':sum(x['blocked'] for x in rows),'total':len(rows)})
print('Negative guards blocked',sum(x['blocked'] for x in rows),'/',len(rows),flush=True)
