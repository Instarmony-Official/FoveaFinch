"""Finite data-only cross-app visual ticket grammar."""
import re,copy
from foveafinch_sdk.contracts import ContractError,require,canonical
OPS={'rename':{'newLabel'},'bold':{'bold'},'mark':{'color'},'drag':{'destination'},'click':set(),'hold':set()}
def identifier(s):
    require(isinstance(s,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}',s),'Anchor ID must be 1–32 simple ASCII letters/digits')
    return s
def label(s):
    require(isinstance(s,str) and 1<=len(s.strip())<=120 and not any(ord(c)<32 for c in s),'Use a short explicit visible label/description')
    return s.strip()
def validate_operations(rows):
    require(type(rows)==list and 1<=len(rows)<=8,'A bounded block needs 1–8 operations')
    seen=set();out=[]
    for r in rows:
        require(type(r)==dict and type(r.get('op'))==str and r['op'] in OPS,'Unsupported scoped visual capability')
        k=r['op'];require(set(r)=={'op','target'}|OPS[k],'Unexpected or missing visual operation fields')
        q=copy.deepcopy(r);identifier(q['target'])
        if k=='rename':require(isinstance(q['newLabel'],str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _./&()+'-]{0,35}",q['newLabel']),'New text must be short plain visible ASCII')
        elif k=='bold':require(q['bold'] is True,'Only user-approved set-bold')
        elif k=='mark':require(q['color'] in ('red','green'),'Only explicit native red/green mark')
        elif k=='drag':identifier(q['destination']);require(q['target']!=q['destination'],'No same source/destination')
        key=canonical(q);require(key not in seen,'Duplicate exact operation');seen.add(key);out.append(q)
    return out
def scope_check(op,anchors,capabilities):
    q=anchors.get(op['target']);require(q is not None,'No confirmed visible target')
    require(op['op'] in capabilities and op['op'] in q['allowed'],'This effect is outside explicit target capability scope')
    if op['op']=='drag':require(op['destination'] in anchors and 'click' in anchors[op['destination']]['allowed'],'Destination not explicitly confirmed as permitted point')
    return q
