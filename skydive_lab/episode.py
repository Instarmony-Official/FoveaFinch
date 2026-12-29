"""Actual native practice episode. A/B share the identical perception/guard/action vocabulary."""
from pathlib import Path
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
import json
import time
import traceback
import numpy as np
from PIL import Image
from .calibrate import make_page,navigate,ROOT
from .vision import Perception,describe,COLORS,BOUNDS
from .control import Ticket,Transport,validate
from .screen import ScreenStream
from .cases import VISIBLE_RULES
from .terminal import result_overlay

SYSTEM="""You are interacting with the original independent local browser game, from only current screenshots and pixel-derived components. You're authorized only the visible game objective in its visible rules. Time is live. The components are generic overlapping HSV masks, not semantic objects; bbox sizes in original viewport pixels, area in pixels, fill ratio, dx/dy estimated screen velocity per second. Use image and components to select meaningful visual features. Coordinates are 1280 x 900. Top header is read-only. No game code, DOM, or hidden state. Do not invent targets. Only output one JSON dictionary typed ticket, no markdown or extra keys. A guarded controller matches the ticket freshly on each screen; if it cannot identify a safe current target, it does nothing.

Allowed actions:
- {"action":"hold","ttl":10} if unsure.
- {"action":"click_each","target":selector,"ttl":90,"interval":0.18} click newly visible matching component once per visual track; different targets allowed. Select actual object, exclude dangerous colors nearby when relevant.
- {"action":"pointer_follow","target":selector,"axis":"x"|"y"|"both","offset":[dx,dy],"ttl":90,"interval":0.09} move pointer toward unique matching object. Ambiguity means hold. At most +/-80 offset.
- {"action":"key_pulse","key":"Space"|"ArrowUp"|"ArrowDown"|"ArrowLeft"|"ArrowRight"|"a"|"d"|"f"|"j"|"k"|"w"|"s"|"z"|"x"|"c","ttl":3,"interval":0.18,"target":selector} press key 40ms, optional unique visible selector.
- {"action":"key_toward","target":selector,"other":selector,"ttl":90,"interval":0.13} move the unique source toward unique destination with short arrow pulses.
- {"action":"drag_pair","target":selector,"other":selector,"ttl":90,"interval":0.25} drag unique source to unique destination by mouse.
- {"action":"line_cross","target":selector,"line":y,"lanes":[[x0,x1,"d"],[x0,x1,"f"]],"ttl":90,"interval":0.09} when component reaches the horizontal visible line, press key for each lane once per track.
A selector is {"color":COLORMASK, "minW":8,"maxW":80,"minH":8,"maxH":80,"minArea":64,"maxArea":10000,"minFill":0.3,"region":[x0,y0,x1,y1],"excludeColor":"red","excludeRadius":80,"excludeMinArea":64,"moving":true}. All except color optional. Colors: """+",".join(COLORS)+""". Region if specified wholly within [8,180,1272,835]. Avoid background components using size, area, fill, optionally region or exclusion. Some colors overlap; inspect actual list. Do not use clicks on menus or controls outside game, use no extra steps. Reason thoroughly but emit exactly one valid JSON."""

def clean_ticket(reply):
    if reply.get("finish")!="stop":return None
    try:
        raw=reply["raw"].strip()
        if raw.startswith("```"):
            lines=raw.splitlines()
            raw="\n".join(lines[1:-1])
        p=json.loads(raw)
        return p if validate(p) else None
    except (KeyError,ValueError,TypeError):return None

def capture(page):
    start=time.perf_counter()
    img=Image.open(BytesIO(page.screenshot(type="png",timeout=5000))).convert("RGB")
    t=time.perf_counter()
    return img,t,(t-start)*1000
def write_json(path,data):
    path.write_text(json.dumps(data,indent=2),encoding="utf8")
def model_turn(rt,mode,img,prior,features,history,remaining,case):
    role=("DIRECT: choose exactly one immediate input; the controller terminates ticket after first actual legal input. You may use a selector that is freshly resolved at response arrival. Think globally if useful but only one input executes."
      if mode=="direct" else
      "PERSISTENT: choose a bounded feedback ticket that may continue executing safe fresh visual matches while you think asynchronously. Choose a strategy valid as the scene evolves, not a screenshot-only coordinate. Next model update replaces the old ticket only when typed validation succeeds.")
    compact=[[p["color"],p["x"],p["y"],p["w"],p["h"],p["area"],p["fill"],p["dx"],p["dy"]] for p in describe(features)]
    user=role+"\nVisible rules (transcribed from original UI): "+VISIBLE_RULES.get(case["name"], "Read the original top header in the screenshot.")+"\nHarness seconds remaining: "+str(round(remaining,1))+".\nPixel feature columns [color,x,y,w,h,area,fill,dx,dy]: "+json.dumps(compact,separators=(",",":"))+"\nRecent ordinary input: "+json.dumps(history[-3:])+"\nImages are real downscaled frames (previous then current). Feature coordinates are full viewport. Return one JSON."
    frames=[im.resize((960,675),Image.Resampling.LANCZOS) for im in ([prior,img] if prior is not None else [img])]
    return rt.infer_screen(SYSTEM,user,frames,timeout=min(100,max(3,remaining+1)),encoding="JPEG")

def play(rt,browser,case,mode,where,cap_calls=2,cap_seconds=None,record=True):
    where.mkdir(parents=True,exist_ok=False)
    budget=case["limit"] if cap_seconds is None else min(case["limit"],cap_seconds)
    context,page=make_page(browser,where/"video" if record else None)
    guard=Transport(page); stream=None
    page.on("close",lambda *_:setattr(guard,"focus",False))
    page.on("crash",lambda *_:setattr(guard,"focus",False))
    vision=Perception(); future=None; ticket=None; req_count=0; replies=[]; traces=[]; captures=[]; samples=[]
    pool=ThreadPoolExecutor(max_workers=1)
    try:
        navigate(page,case["screen"],*case["card"])
        rule,_,_=capture(page); rule.save(where/"rule.png")
        # Original UI shows 3-second rule countdown; do not intercept, slow or pause.
        page.wait_for_timeout(3100)
        stream=ScreenStream(context,page); seq=-1
        t0=time.perf_counter(); next_request=t0+1.3; prev=None; header=None; last_checkpoint=-1; last_event=0; last_plan=None; final=None; termination="native_timer_or_registered_harness_cutoff"
        while time.perf_counter()-t0<budget+.4:
            im,ft,cap_ms,seq=stream.capture(seq)
            elapsed=ft-t0
            rgb=np.asarray(im)
            if result_overlay(rgb):
                im.save(where/"native-terminal.png"); termination="visible_native_result_overlay"; final=im; guard.stop(); break
            # Verify the prominent visible left title before any action. Do not inspect DOM.
            h=rgb[20:95,12:170].copy()
            if header is None:header=h
            changed=float(np.mean(np.abs(h.astype(float)-header.astype(float))))>14
            if changed:
                for ix, image in enumerate(captures[-5:]):image.save(where/f"before-end-{ix}.png")
                termination="visible_header_changed"
                final=im;break
            fs=vision.observe(rgb,ft)
            perception_ms=1000*(time.perf_counter()-ft)
            if int(elapsed//8)>last_checkpoint:
                last_checkpoint=int(elapsed//8)
                im.save(where/f"sample-{last_checkpoint:02}.png")
                samples.append({"elapsedSeconds":round(elapsed,3),"file":f"sample-{last_checkpoint:02}.png"})
            if future is not None and future.done():
                response=future.result(); future=None
                raw=clean_ticket(response); valid=raw is not None
                replies.append({"request":req_count,"returnedAtSec":round(time.perf_counter()-t0,3),"response":response,"typedValid":valid,"ticket":raw})
                print(case["name"],mode,"response",req_count,"s",round(response.get("elapsedMs",0)/1000,2),"valid",valid,"ticket",raw,flush=True)
                if valid:
                    ticket=Ticket(raw,time.perf_counter(),mode!="direct");last_plan=elapsed
                elif mode=="direct":ticket=None
                next_request=elapsed+.35+t0
            if req_count<cap_calls and future is None:
                # Same budget and prompts across conditions, only lifetime differs. The
                # persistent condition requests only on no plan, expiry, or no recent input.
                requires=(ticket is None or ticket.done or elapsed-(last_plan or 0)>ticket.p.get("ttl",30))
                if mode!="direct" and ticket and not requires:
                    requires=elapsed-(max(last_event,last_plan or 0))>5
                if (requires and ft>=next_request and elapsed<budget-2):
                    req_count+=1; im.save(where/f"request-{req_count}.png")
                    if prev is not None:prev.save(where/f"request-{req_count}-previous.png")
                    write_json(where/f"request-{req_count}-features.json",describe(fs))
                    # No browser calls in worker thread; fresh RGB/control loop remains running.
                    future=pool.submit(model_turn,rt,mode,im.copy(),prev.copy() if prev else None,fs.copy(),guard.events.copy(),max(0,budget-elapsed),case)
                    print(case["name"],mode,"request",req_count,"at",round(elapsed,2),flush=True)
            if ticket is not None:
                if ticket.step(fs,guard,ft,time.perf_counter()):
                    last_event=time.perf_counter()-t0
            traces.append({"elapsedSeconds":round(elapsed,4),"captureMs":round(cap_ms,2),"perceptionMs":round(perception_ms,2),"features":len(fs),"modelInFlight":future is not None,"events":len(guard.events)})
            captures.append(im)
            if len(captures)>10:captures.pop(0)
            if len(captures)>1:prev=captures[0]
            final=im
            time.sleep(max(0,.040-(time.perf_counter()-ft)))
        if final is not None:final.save(where/"final.png")
        game_end=time.perf_counter()-t0
        guard.stop()
        # A model's late result is recorded and never applied after actual game stop.
        if future is not None:
            r=future.result()
            replies.append({"request":req_count,"returnedAtSec":round(time.perf_counter()-t0,3),"response":r,"typedValid":clean_ticket(r) is not None,"lateAfterStop":True})
        result={"case":case["name"],"mode":mode,"nativeLimitSeconds":case["limit"],"registeredHarnessCapSeconds":budget,"observedElapsedSeconds":round(game_end,3),"stopReason":termination,
            "actualModelCalls":req_count,"inputTokens":sum(q["response"].get("inputTokens") or 0 for q in replies),"outputTokens":sum(q["response"].get("outputTokens") or 0 for q in replies),"modelReplies":replies,"inputEvents":guard.events,"observationTrace":traces,"nativeSamples":samples,"firstInputSeconds":round(guard.events[0]["at"]-t0,4) if guard.events else None}
        write_json(where/"result.json",result)
        print(case["name"],mode,"complete",{"calls":req_count,"inputs":len(guard.events),"elapsed":result["observedElapsedSeconds"],"first":result["firstInputSeconds"]},flush=True)
        return result
    finally:
        guard.stop()
        if stream is not None:stream.close()
        pool.shutdown(wait=True,cancel_futures=True)
        context.close()
