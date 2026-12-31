"""B3 admission-only virtual key guard negative injections; no physical action."""
import json,copy
from pathlib import Path
from .badge import Badge,load,Events,now
from .policy import key_authorize
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'proof/arena38-dev-l1-play/frames';b=Badge()
pos=b.observe(load(p/'000441.jpg'));assert len(pos['play'])==1
t=now();event=pos['play'][0]|{'eventId':1,'confirmedReady':True,'onsetReceiptNs':t-3000000};opts={'key':'1','event':event,'version':1,'current':1,'allowed':{'1','2','3'},'source_receipt_ns':t,'ready_ns':t+5000000,'used':set()}
assert key_authorize(**opts)
rows=[]
def deny(name,**change):
    q=copy.deepcopy(opts);q.update(change);rows.append({'case':name,'blocked':not key_authorize(**q),'actualInputEvents':0})
for k in ('0','6','a','Enter','Space','Escape','Control+a','5'):deny('forbidden_key_'+k,key=k)
deny('no_scope',allowed=set());deny('wrong_scope',allowed={'2'});deny('old_version',version=0);deny('future_version',version=2);deny('cancelled',cancelled=True);deny('terminal',terminal=True);deny('not_focused',focused=False);deny('not_playing',play_visible=False);deny('duplicate',used={1});deny('wrong_duplicate',used={1,4});deny('stale_source',ready_ns=t+101000000);deny('future_source',ready_ns=t-1);deny('zero_budget',deadline_ms=0);deny('expired_event',event=event|{'onsetReceiptNs':t-200000000});deny('event_from_future',event=event|{'onsetReceiptNs':t+1});deny('no_ready_proof',event=event|{'confirmedReady':False});deny('empty_visible_bar',event=event|{'barWidth':0});deny('negative_visible_bar',event=event|{'barWidth':-1})
# Real native visual dev negatives: countdown, Ready-only, idle and no-cue
# source images. Actual cue accessor uses only literal current visible badge.
for n in ('000123','000256','000381','000671','001006'):
    z=b.observe(load(p/(n+'.jpg')))
    if z['play']:
        rows.append({'case':'actual_native_negative_'+n,'blocked':False,'reason':'dev source not actually negative','actualInputEvents':0})
    else:deny('actual_native_negative_'+n,play_visible=False)
# Explicit cancellation/owner state covers delayed response after revision and
# an active gesture; tested as receipt-level fault with actual observed cue.
deny('late_cancel_after_model_pending',cancelled=True,ready_ns=t+80000000)
deny('stale_goal_after_correction',version=1,current=2)
deny('cancelled_while_play_now_still_visible',cancelled=True,play_visible=True)
deny('context_lost_while_play_now_visible',focused=False,play_visible=True)
deny('stale_when_active_game_ended',terminal=True,ready_ns=t+90000000)
data={'schema':'arena38-virtual-key-faults-v1','actualDevelopmentVisiblePlayReference':'arena38-dev-l1-play/frames/000441.jpg','actualFaultPhysicalInputs':0,'actualModelCalls':0,'faults':rows,'passed':sum(r['blocked'] for r in rows),'total':len(rows)}
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);args=ap.parse_args();pout=Path(args.output);assert not pout.exists();pout.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
print('Actual guard injection',data['passed'],'/',data['total'], 'no physical inputs')
