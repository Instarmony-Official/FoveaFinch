"""Preregistered point-geometry independent observation collection."""
from pathlib import Path
import json,hashlib
from time import perf_counter
from playwright.sync_api import sync_playwright
from skydive_lab.calibrate import open_browser,make_page,navigate

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof/anchor-lab/point-geometry01"
PREREG=OUT/"preregistered.json"
EXPECTED_PREREG="cc4d383c1b777f3d5ae59e2a5ddada504f9d14a0cc0a8cb0b6cf8f4d236d9053"
MANIFEST=OUT/"capture-manifest.json"
COUNTDOWN_ESTIMATE=3.0
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d): p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def wait_to(page,t):
    while perf_counter()<t:
        page.wait_for_timeout(max(1,(t-perf_counter())*1000))
def screenshot(page,path,mark):
    a=perf_counter()
    page.screenshot(path=str(path),type="png",timeout=5000)
    b=perf_counter()
    return {"file":path.relative_to(OUT).as_posix(),"sha256":sha(path),"bytes":path.stat().st_size,"captureStartedMonotonicS":a,"captureFinishedMonotonicS":b,"elapsedSinceLaunchClickS":a-mark,"estimatedActiveElapsedS":a-mark-COUNTDOWN_ESTIMATE}
def main():
    assert sha(PREREG)==EXPECTED_PREREG
    assert not MANIFEST.exists(),"No silent restart or replacement"
    prereg=json.loads(PREREG.read_text(encoding="utf8"))
    m={"schema":"foveafinch-point-geometry-capture-v1","preregisteredSHA256":sha(PREREG),"captureScriptSHA256":sha(Path(__file__)),"resolution":[1280,900],"source":"Only actual local compositor screenshots; isolated muted headless native Chromium via established launch/navigation code; no gameplay inputs or source/state reads","clockNote":"Operational estimate: active play starts 3 seconds after launch click return. Not a game-clock query; actual monotonic screenshot brackets retained.","attempts":[]}
    write(MANIFEST,m)
    with sync_playwright() as p:
        browser=open_browser(p)
        try:
            for planned in prereg["planned"]:
                id=planned["id"];g=prereg["games"][planned["gameKey"]]
                dest=OUT/id;dest.mkdir()
                a={"id":id,"gameKey":planned["gameKey"],"title":g["title"],"goal":planned["goal"],"goalMode":planned["goalMode"],"plannedActiveElapsedS":planned["plannedActiveElapsedS"],"launchPointerPx":g["launch_pointer_px"],"navigationScreen":g["screen"],"freshContext":True,"rule":None,"current":None,"status":"started"}
                m["attempts"].append(a);write(MANIFEST,m)
                c=None
                try:
                    c,page=make_page(browser)
                    navigate(page,g["screen"],*g["launch_pointer_px"])
                    click_mark=perf_counter();a["launchClickReturnMonotonicS"]=click_mark
                    wait_to(page,click_mark+0.15)
                    a["rule"]=screenshot(page,dest/"rule.png",click_mark)
                    target=click_mark+COUNTDOWN_ESTIMATE+planned["plannedActiveElapsedS"]
                    wait_to(page,target)
                    a["current"]=screenshot(page,dest/"current.png",click_mark)
                    a["current"]["plannedStartDeviationS"]=a["current"]["captureStartedMonotonicS"]-target
                    a["status"]="captured_pending_visual_verification"
                except Exception as e:
                    a["status"]="capture_failed"
                    a["failure"]=f"{type(e).__name__}: {e}"
                finally:
                    if c is not None:c.close()
                    write(MANIFEST,m)
                    print(id,a["status"],flush=True)
        finally:browser.close()
if __name__=="__main__":main()
