"""Preregistered independent corpus02 passive native practice corpus. Compositor PNG screenshot pixels only."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter
from playwright.sync_api import sync_playwright
from skydive_lab.calibrate import open_browser, make_page, navigate

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof/vla-shadow/corpus02"
GAMES=[
    ("mole","Mole Patrol",1,143,405),
    ("notes","Falling Notes",1,650,410),
    ("road","Road Crossing",1,894,410),
    ("fish","Big Fish Small Fish",1,887,730),
    ("tennis","Table Tennis",2,650,425),
    ("tower","Control Tower",3,650,470),
]
STARTS=[0.85,5.65,11.25]
COUNTDOWN_ESTIMATE=3.0
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def write_manifest(m):
    (OUT/"manifest.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def read_manifest():
    p=OUT/"manifest.json"
    if p.exists():
        raise RuntimeError("Frozen protocol may not be restarted: "+str(p))
    return {"source":"original local practice UI; isolated muted headless Chromium contexts; compositor lossless PNG screenshots only; no gameplay inputs, no game state or score read","timing_note":"Countdown end operationally estimated at 3 s after launch click; monotonic screenshot brackets record actual timing; estimated active elapsed is not direct game-clock access.","planned_clip_starts_after_countdown_s":STARTS,"planned_frame_spacing_s":0.2,"planned_attempts":[{"id":f"{key}-{i+1:02}","title":title,"planned_active_elapsed_s":s} for key,title,_,_,_ in GAMES for i,s in enumerate(STARTS)],"attempts":[],"rule_transcriptions":{}}
def wait_to(page,t):
    while perf_counter()<t:
        page.wait_for_timeout(max(1,(t-perf_counter())*1000))
def shot(page,path,click_mark):
    a=perf_counter()
    page.screenshot(path=str(path),type="png",timeout=5000)
    b=perf_counter()
    return {"filename":str(path.relative_to(OUT)).replace("\\","/"),"sha256":sha(path),"bytes":path.stat().st_size,"capture_started_monotonic_s":a,"capture_finished_monotonic_s":b,"elapsed_since_launch_click_s":a-click_mark,"estimated_active_elapsed_s":a-click_mark-COUNTDOWN_ESTIMATE}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("game",choices=[g[0] for g in GAMES]+["all"])
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    if args.game!="all":raise RuntimeError("Only the complete preregistered corpus is allowed")
    m=read_manifest()
    m["protocol"]="Independent fixed schedule, no outcome-based selection or retakes; all 18 attempts retained. Offsets 0.85, 5.65 and 11.25 seconds sample early, middle and later active play distinct from corpus01."
    (OUT/"preregistered.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    write_manifest(m)
    with sync_playwright() as p:
        browser=open_browser(p)
        try:
            for key,title,screen,x,y in GAMES:
                if args.game not in (key,"all"):continue
                for i,s in enumerate(STARTS):
                    id=f"{key}-{i+1:02}"
                    if any(a["id"]==id for a in m["attempts"]):raise RuntimeError("Attempt already present; no silent retake: "+id)
                    dest=OUT/id
                    dest.mkdir()
                    attempt={"id":id,"title":title,"planned_active_elapsed_s":s,"launch_pointer_px":[x,y],"navigation_card_screen":screen,"independent_fresh_context":True,"rule":None,"frames":[],"status":"started"}
                    m["attempts"].append(attempt)
                    write_manifest(m)
                    c=None
                    try:
                        c,page=make_page(browser)
                        navigate(page,screen,x,y)
                        click_mark=perf_counter()
                        attempt["launch_click_return_monotonic_s"]=click_mark
                        wait_to(page,click_mark+0.15)
                        attempt["rule"]=shot(page,dest/"rule.png",click_mark)
                        for j in range(6):
                            target=click_mark+COUNTDOWN_ESTIMATE+s+j*0.2
                            wait_to(page,target)
                            f=shot(page,dest/f"frame{j:02}.png",click_mark)
                            f["planned_active_elapsed_s"]=s+j*0.2
                            f["start_deviation_s"]=f["capture_started_monotonic_s"]-target
                            f["delta_from_prior_frame_start_s"]=None if j==0 else f["capture_started_monotonic_s"]-attempt["frames"][-1]["capture_started_monotonic_s"]
                            attempt["frames"].append(f)
                        attempt["status"]="captured_pending_visual_verification"
                    except Exception as e:
                        attempt["status"]="capture_failed"
                        attempt["failure"]=f"{type(e).__name__}: {e}"
                    finally:
                        if c is not None:c.close()
                        write_manifest(m)
                        print(id,attempt["status"],flush=True)
        finally:
            browser.close()
if __name__=="__main__":main()
