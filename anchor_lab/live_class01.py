"""Conditional real native class diagnostic; never launches without both model-grounded gates.
Exact local isolated browser, normal mouse events only, common finite blocks.
No DOM, game state, source inspection, other surfaces, or native score input.
"""
import argparse,asyncio,base64,hashlib,json,time,os,math
from pathlib import Path
from dataclasses import asdict
import numpy as np,cv2
from playwright.async_api import async_playwright
from .class_gate01 import ROOT,RUNS,DATA,HASHES,make_matcher,load,digest,write,config
from .class_exemplar import ARENA
from .geometry05 import iou
from .guard import VirtualGuard,Context,Proposal
from .tracker import Estimate
from .run04 import decode
from skydive_lab.terminal import result_overlay
from sheet_lab.api_runtime import TOTAL_TOKENS,REQUEST_SECONDS
from skydive_lab.api import PUBLIC_MODEL
UI=ROOT/'.tools/skydive-v2/index.html';STOP=ROOT/'proof/anchor-lab/STOP_CLASS_NATIVE';MAX_CLICKS=2;BLOCK_SECONDS=.200;HORIZON=90.;MAX_LIVE_CALLS=4
# No independently approved passing result exists in this research preview.
# A later separately verified/admitted native protocol must explicitly pin its
# exact passing artifact before this experimental input path can launch.
APPROVED_CLASS_GATE_SCORE_HASHES=()
UPDATE_SYSTEM='''You may review the existing explicit_class_any authorization for the original local practice rule. You have the same current visible screen, user-authorized goal and ordinary input history. The existing authorization is limited to independently verified normal targets without red hats, never red hats/empty space/unclear instances, with a fresh instance and TTL. Do not issue a coordinate, expand the authorized class, change the game or allow stale actions. Review thoroughly with full thought. If still appropriate under visible rules, return only {"decision":"CONTINUE","scope":"explicit_class_any","action":"click","blockMs":200,"evidence":"brief visible evidence"}. If unsafe, conflicting, or should stop, decision REVOKE with all other fixed fields the same. Current controller may use only fresh verified candidate after reply; no reuse of old screenshot position. No extra fields or markdown.'''

def mono():return time.perf_counter_ns()
def rel(ns,t):return (ns-t)/1e9

def parse_update(raw):
    try:q=json.loads(raw.strip())
    except (ValueError,AttributeError):return None
    if not isinstance(q,dict) or set(q)!={'decision','scope','action','blockMs','evidence'} or q['decision'] not in ('CONTINUE','REVOKE') or q['scope']!='explicit_class_any' or q['action']!='click' or type(q['blockMs']) is not int or q['blockMs']!=200 or not isinstance(q['evidence'],str) or len(q['evidence'].strip()) not in range(1,401):return None
    return {k:q[k] for k in ('decision','scope','action','blockMs')}|{'visibleEvidenceSha256':hashlib.sha256(q['evidence'].encode('utf8')).hexdigest()}

class NativeStream:
    def __init__(self,cdp):self.cdp=cdp;self.latest=None;self.rows=[];self.seq=0;self.event=asyncio.Event();self.acks=asyncio.Queue();self.worker=None;self.active=True;self.counter=0
    def on_frame(self,msg):
        now=mono();self.seq+=1;sid=msg['sessionId'];self.acks.put_nowait(sid)
        if not self.active:return
        row={'seq':self.seq,'receiptNs':now,'sourceTimestamp':(msg.get('metadata') or {}).get('timestamp'),'data':msg['data']};self.latest=row;self.rows.append({k:v for k,v in row.items() if k!='data'});self.event.set()
    async def ack(self):
        while True:
            s=await self.acks.get()
            try:
                if s is None:return
                await self.cdp.send('Page.screencastFrameAck',{'sessionId':s});self.counter+=1
            except Exception:self.active=False
            finally:self.acks.task_done()
    async def start(self):
        self.cdp.on('Page.screencastFrame',self.on_frame);self.worker=asyncio.create_task(self.ack());await self.cdp.send('Page.startScreencast',{'format':'jpeg','quality':66,'maxWidth':960,'maxHeight':675,'everyNthFrame':1})
    async def next(self,prior,timeout=.18):
        end=mono()+int(timeout*1e9)
        while self.active and mono()<end:
            if self.latest and self.latest['seq']>prior:return self.latest
            self.event.clear()
            if self.latest and self.latest['seq']>prior:return self.latest
            try:await asyncio.wait_for(self.event.wait(),max(.001,(end-mono())/1e9))
            except asyncio.TimeoutError:return None
        return None
    async def close(self):
        self.active=False
        try:await self.cdp.send('Page.stopScreencast')
        except Exception:pass
        try:self.cdp.remove_listener('Page.screencastFrame',self.on_frame);await asyncio.wait_for(self.acks.join(),2.)
        except Exception:pass
        self.acks.put_nowait(None)
        if self.worker:
            try:await asyncio.wait_for(self.worker,2.)
            except Exception:pass
        try:await self.cdp.detach()
        except Exception:pass

def unpack(f):return base64.b64decode(f['data'],validate=True)
def record_frame(path,f):
    raw=unpack(f);Path(path).write_bytes(raw);return {'seq':f['seq'],'receiptNs':f['receiptNs'],'sourceTimestamp':f['sourceTimestamp'],'sha256':hashlib.sha256(raw).hexdigest(),'file':Path(path).name}

def review(rt,rule,frame,history,t0,marks):
    marks['startedNs']=mono();img=decode(unpack(frame));prompt='Original visible rule: '+rule+'\nUser-authorized subgoal: at most two correctly verified ordinary clicks, never a red-hat friend or empty/ambiguous target. Original time is live. Recent actual scoped inputs (no score): '+json.dumps(history,separators=(',',':'))+'\nCurrent native screenshot follows. Review the existing exact same authorization, full max thinking.'
    r=rt.infer_screen(UPDATE_SYSTEM,prompt,[img],encoding='PNG',max_tokens=TOTAL_TOKENS,timeout=REQUEST_SECONDS);marks['finishedNs']=mono();q=parse_update(r.get('raw','')) if r.get('finish')=='stop' else None
    return {'actualReply':{k:r.get(k) for k in ('finish','elapsedMs','usage','reasoningReturned','requestedEffort','requestedMaxCompletion','imageCount','errorType','httpStatus')},'parsed':q,'requestStartedSec':rel(marks['startedNs'],t0),'returnedSec':rel(marks['finishedNs'],t0)}

def current_candidate(m,rgb0,frame0,row,latest,epoch):
    # Separate fresh instance from class authorization. A current ordinary
    # target must satisfy both a newly established same-instance certificate
    # and positive/forbidden class evidence at the actual latest observation.
    tr=m.new_instance(rgb0,row,rel(frame0['receiptNs'],epoch)*1000)
    if tr is None:return None,'current_instance_certificate_failed'
    f=latest;im=rgb0;q=row;deadline=f['receiptNs']+100_000_000
    if f['seq']!=frame0['seq']:
        im=decode(unpack(f));e,why=tr.update(im,rel(f['receiptNs'],epoch)*1000,deadline_ns=deadline)
        if e is None:return None,'fresh_identity_'+why
        # Class proof is also checked again; a similar newly grown forbidden
        # feature cannot pass by merely tracking the previous body.
        x,y=map(lambda v:int(round(v)),e.full_box[:2]);q=m.check(im,x,y)
        if not q['passed']:return None,'fresh_class_'+q['reason']
    if mono()>deadline:return None,'expired_current_certificate'
    box=tuple(map(float,q['box']));guard=VirtualGuard(1,box,960,675);ctx=Context(f['seq'],1,rel(f['receiptNs'],epoch)*1000,f['receiptNs']/1e6,960,675);e=Estimate(box,1.,'fresh_native_verified_class_instance',1.,None,0);dec=guard.evaluate(Proposal(f['seq'],1,e),ctx,mono()/1e6)
    if not dec.candidate:return None,'guard_'+dec.reason
    x,y=dec.candidate['anchorPoint'];a,b,c,d=ARENA
    if not (a<=x<c and b<=y<d):return None,'outside_visible_scope'
    return {'frame':f,'proof':q,'guard':dec.candidate,'pointer':[x,y],'box':list(box),'trace':tr.trace()},'fresh_scoped_candidate'

async def episode(browser,rt,s,m,mode,where):
    where.mkdir(parents=True,exist_ok=False);video_dir=where/'video';video_dir.mkdir();ctx=await browser.new_context(viewport={'width':1280,'height':900},device_scale_factor=1,service_workers='block',record_video_dir=str(video_dir),record_video_size={'width':1280,'height':900});page=None;stream=None;active={'ok':True};t0=None;future=None;update=None;marks={};request=None;traces=[];actions=[];blocks=[];used=[];reason='harness_limit';revoke=False;block_expiry=0.;permits=1;last_seq=-1;final=None;end=None
    async def route(r):
        if r.request.url.startswith(UI.parent.as_uri()+'/'):await r.continue_()
        else:await r.abort()
    await ctx.route('**/*',route)
    try:
        page=await ctx.new_page();page.on('close',lambda *_:active.update(ok=False));page.on('crash',lambda *_:active.update(ok=False));await page.goto(UI.as_uri(),wait_until='load');await page.wait_for_timeout(500);await page.mouse.wheel(0,2100);await page.wait_for_timeout(500);await page.mouse.click(143,405);launch=mono();await page.screenshot(path=str(where/'original-rule.png'),type='png');await asyncio.sleep(max(0,3.1-rel(mono(),launch)));t0=mono();await page.screenshot(path=str(where/'initial-native.png'),type='png');stream=NativeStream(await ctx.new_cdp_session(page));await stream.start()
        def can_act():return active['ok'] and not page.is_closed() and len(ctx.pages)==1 and not STOP.exists() and not revoke and mono()-t0<=int(HORIZON*1e9) and len(actions)<MAX_CLICKS
        async def start_review(f):
            nonlocal future,request
            if future is not None or update is not None:return
            request=record_frame(where/'max-update-request.jpg',f);history=[{'action':'click','nativePoint':a['nativePoint'],'activeSeconds':a['dispatchStartSec']} for a in actions];future=asyncio.create_task(asyncio.to_thread(review,rt,s['visibleRule'],f,history,t0,marks));await asyncio.sleep(0)
        while can_act():
            if future is not None and future.done():
                update=await future;future=None
                if not update['parsed'] or update['parsed']['decision']!='CONTINUE':revoke=True;reason='actual_model_revoked_or_invalid';break
                permits+=1
            f=await stream.next(last_seq)
            if f is None:
                if not stream.active:reason='native_source_inactive';break
                continue
            last_seq=f['seq'];elapsed=rel(mono(),t0);frame=decode(unpack(f))
            if result_overlay(cv2.resize(frame,(1280,900),interpolation=cv2.INTER_LINEAR)):reason='native_visible_terminal';break
            if request is None and elapsed>=5.:await start_review(f)
            if mode=='direct' and permits<=0 and mono()/1e9>block_expiry:
                traces.append({'seq':last_seq,'activeSeconds':elapsed,'reason':'direct_waits_for_equal_next_max_block','modelPending':future is not None});continue
            if mono()-f['receiptNs']>100_000_000:continue
            start=mono();allowed,rows=await asyncio.to_thread(m.locate,frame,ARENA,f['receiptNs']+100_000_000)
            traces.append({'seq':last_seq,'activeSeconds':elapsed,'classLocateMs':round((mono()-start)/1e6,3),'allowed':len(allowed),'modelPending':future is not None,'reason':'class_current_scan'})
            # Class proof is not itself authorization: current block limits and
            # fresh per-instance duplicate guard apply to every click separately.
            for row in allowed:
                if not can_act():break
                box=row['box']
                if any(iou(box,b)>.08 or math.hypot((box[0]+box[2]-b[0]-b[2])/2,(box[1]+box[3]-b[1]-b[3])/2)<.65*max(box[2]-box[0],box[3]-box[1]) for b in used):continue
                if request is None:await start_review(f)
                if future is not None and future.done():
                    update=await future;future=None
                    if not update['parsed'] or update['parsed']['decision']!='CONTINUE':revoke=True;reason='actual_model_revoked_or_invalid';break
                    permits+=1
                latest=stream.latest or f
                if mono()-latest['receiptNs']>100_000_000:continue
                candidate,why=current_candidate(m,frame,f,row,latest,t0)
                if not candidate:traces.append({'seq':latest['seq'],'reason':why});continue
                if not can_act():break
                if stream.latest['seq']!=latest['seq'] or mono()-latest['receiptNs']>100_000_000:traces.append({'seq':latest['seq'],'reason':'newer_or_expired_current_frame_before_dispatch'});continue
                if mono()/1e9>=block_expiry:
                    if mode=='direct' and permits<=0:break
                    if mode=='direct':permits-=1
                    begin=mono();block_expiry=begin/1e9+BLOCK_SECONDS;blocks.append({'block':len(blocks)+1,'authorizedStartSec':rel(begin,t0),'expiresSec':rel(begin,t0)+BLOCK_SECONDS,'capacity':MAX_CLICKS-len(actions),'inputs':0})
                if mono()/1e9>=block_expiry:continue
                k=len(actions)+1;pre=record_frame(where/f'before-click{k}.jpg',latest);x,y=candidate['pointer'];nx,ny=x*1280/960,y*900/675
                # Disk evidence write consumes real time; re-check every final
                # boundary immediately before ordinary input dispatch.
                if not can_act() or stream.latest['seq']!=latest['seq'] or mono()-latest['receiptNs']>100_000_000 or mono()/1e9>=block_expiry:continue
                ts=mono();await page.mouse.click(nx,ny);te=mono();used.append(candidate['box']);blocks[-1]['inputs']+=1
                event={'dispatchStartSec':rel(ts,t0),'dispatchEndSec':rel(te,t0),'receiptToDispatchMs':round((ts-latest['receiptNs'])/1e6,3),'receiptToCompletionMs':round((te-latest['receiptNs'])/1e6,3),'block':blocks[-1]['block'],'nativePoint':[nx,ny],'representedPoint':[x,y],'proof':candidate['proof'],'guard':candidate['guard'],'trace':candidate['trace'],'preFrame':pre,'actualInputSent':True,'pendingReviewAtDispatch':bool(marks.get('startedNs',10**30)<=ts and marks.get('finishedNs',10**30)>ts)};actions.append(event);print(s['setId'],mode,'actual input',k,'at',round(event['dispatchStartSec'],2),'receipt ms',event['receiptToDispatchMs'],flush=True)
                post=await stream.next(latest['seq'],timeout=.16)
                if post:event['firstPostFrame']=record_frame(where/f'after-click{k}.jpg',post)
                # Every further action, even within a block, must independently
                # reacquire fresh actual RGB; no batch of stale coordinates.
                break
        if len(actions)>=MAX_CLICKS:reason='registered_two_click_limit';await page.wait_for_timeout(350)
        elif STOP.exists():reason='manual_stop_marker'
        elif revoke:reason='actual_model_revoked_or_invalid'
        elif not active['ok']:reason='sandbox_closed_or_crashed'
        end=mono();await page.screenshot(path=str(where/'final-native.png'),type='png');final={'file':'final-native.png','sha256':digest(where/'final-native.png')}
    except Exception as e:reason='episode_exception_'+type(e).__name__;end=mono()
    finally:
        active['ok']=False
        if page and not page.is_closed():
            try:await page.mouse.up()
            except Exception:pass
        if stream:await stream.close()
        await ctx.close()
        if future is not None:
            try:update=await future
            except Exception:update={'parsed':None,'errorType':'update_failed'}
    if t0 is None:t0=end or mono()
    videos=[]
    for f in sorted(video_dir.glob('*.webm')):videos.append({'file':f.relative_to(where).as_posix(),'sha256':digest(f),'bytes':f.stat().st_size})
    out={'setId':s['setId'],'mode':mode,'originalNativeLimitSeconds':180,'harnessMaxSeconds':HORIZON,'scope':'explicit_class_any current verified ordinary click; per new same instance','maxClicks':MAX_CLICKS,'blockMs':200,'actualInputCount':len(actions),'clicks':actions,'blocks':blocks,'firstDispatchSec':actions[0]['dispatchStartSec'] if actions else None,'actualNativeElapsedSec':rel(end or mono(),t0),'completionElapsedSec':rel(mono(),t0),'stopReason':reason,'actualUpdateCall':request is not None,'requestFrame':request,'modelUpdate':update,'modelReturnedAfterActualEpisodeStop':bool(marks.get('finishedNs',0)>(end or mono())),'sourceFrameCount':len(stream.rows) if stream else 0,'actualAcks':stream.counter if stream else 0,'sources':[{'seq':r['seq'],'receivedSec':rel(r['receiptNs'],t0),'sourceTimestamp':r['sourceTimestamp']} for r in stream.rows] if stream else [],'traces':traces,'nativeFinal':final,'videos':videos,'actualScoreReadByPolicy':False};write(where/'result.json',out);return out

def preflight(gate_dir):
    gate_dir=Path(gate_dir);g=json.loads((gate_dir/'summary.json').read_text('utf8'));p=gate_dir/'predictions.json';pred=json.loads(p.read_text('utf8'));lk=json.loads((gate_dir/'LOCKED.json').read_text('utf8'))
    if not (digest(gate_dir/'summary.json') in APPROVED_CLASS_GATE_SCORE_HASHES and g['classGatePassedBothReferences'] is True and g['predictionSha256']==digest(p)==lk['predictionsSha256'] and lk.get('futureLabelsOpened') is False and pred['actualModelCalls']==2 and len(g['sets'])==2 and all(x['passed'] for x in g['sets']) and not STOP.exists()):raise RuntimeError('Native action disabled: no separately approved passing locked actual-model class gate, or manual stop is present. No browser, credential or model request.')
    return gate_dir,g,p,pred

async def run(rt,label,gate_dir):
    assert label.isalnum();gate_dir,g,p,pred=preflight(gate_dir);sets,_=load();where=RUNS/label;where.mkdir(parents=True,exist_ok=False);cv2.setNumThreads(1);identity=rt.identify();assert identity.get('listedExactRequestedModel') is True
    out={'schema':'actual-native-conditional-class-v1','scope':'At most two current ordinary clicks; subgoal not official native full pass','classGatePredictionSha256':digest(p),'classGateSummarySha256':digest(gate_dir/'summary.json'),'actualSharedReferenceCalls':pred['actualModelCalls'],'maxLiveCalls':MAX_LIVE_CALLS,'model':PUBLIC_MODEL,'priceKnown':False,'episodes':[]};
    async with async_playwright() as a:
        browser=await a.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            for j,s in enumerate(sets):
                model=pred['sets'][j];assert model['setId']==s['setId'];m=make_matcher(s,model['parsed'],model['imageOrder']);assert m and m.ready
                for mode in (('direct','layered') if j==0 else ('layered','direct')):
                    if STOP.exists() or rt.calls>=MAX_LIVE_CALLS:out['episodes'].append({'setId':s['setId'],'mode':mode,'status':'not_attempted_stop_or_budget'});continue
                    e=await episode(browser,rt,s,m,mode,where/(s['setId']+'-'+mode));out['episodes'].append(e);write(where/'progress.json',out);print('Episode done',e['setId'],e['mode'],e['actualInputCount'],e['stopReason'],flush=True)
        finally:await browser.close()
    out.update(status='predictions_locked',actualLiveCalls=rt.calls);target=where/'predictions.json';write(target,out);write(where/'LOCKED.json',{'predictionsSha256':digest(target),'nativeVisibleScoreNotReadByPolicy':True});print('Locked actual episode evidence',digest(target),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--gate-dir',required=True);a=p.parse_args()
    try:preflight(a.gate_dir)
    except RuntimeError as e:print(str(e));raise SystemExit(3)
    asyncio.run(run(config(),a.label,a.gate_dir))
