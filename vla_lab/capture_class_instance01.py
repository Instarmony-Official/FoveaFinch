"""Fixed independent Mole Patrol class-instance capture; ordinary UI launch only."""
from pathlib import Path
import json,hashlib
from time import perf_counter
from playwright.sync_api import sync_playwright
from skydive_lab.calibrate import open_browser,make_page,navigate
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof/anchor-lab/class-instance01"
PREREG=OUT/"preregistered.json";MAN=OUT/"capture-manifest.json"
EXPECTED="0449531a28e6d4af0a3480f647d7c307c1af4c4cf9ad390fe9e429241e836a22"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def wait_to(page,t):
    while perf_counter()<t:page.wait_for_timeout(max(1,(t-perf_counter())*1000))
def shot(page,path,mark):
    a=perf_counter()
    page.screenshot(path=str(path),type="png",timeout=5000)
    b=perf_counter()
    return {"file":path.relative_to(OUT).as_posix(),"sha256":sha(path),"bytes":path.stat().st_size,"captureStartedMonotonicS":a,"captureFinishedMonotonicS":b,"elapsedSinceLaunchClickS":a-mark,"estimatedActiveElapsedS":a-mark-3.0}
def main():
    assert sha(PREREG)==EXPECTED and not MAN.exists()
    p=json.loads(PREREG.read_text(encoding="utf8"))
    m={"schema":"foveafinch-class-instance-capture-v1","preregisteredSHA256":sha(PREREG),"captureEntrySHA256":sha(Path(__file__)),"nativeResolution":[1280,900],"clockNote":"Operational active estimate = monotonic time since launch click return minus 3s; not game-clock query.","contexts":[]}
    write(MAN,m)
    with sync_playwright() as playwright:
        browser=open_browser(playwright)
        try:
            for plan in p["contexts"]:
                ctxid=plan["id"];dest=OUT/ctxid;dest.mkdir()
                a={"id":ctxid,"role":plan["role"],"freshContext":True,"launchPointerPx":[143,405],"navigationScreen":1,"rule":None,"frames":[{"id":f"{ctxid}-{i+1:02}","plannedActiveElapsedS":s,"status":"planned","capture":None} for i,s in enumerate(plan["plannedActiveElapsedS"])],"status":"started"}
                m["contexts"].append(a);write(MAN,m)
                c=None
                try:
                    c,page=make_page(browser);navigate(page,1,143,405)
                    mark=perf_counter();a["launchClickReturnMonotonicS"]=mark
                    wait_to(page,mark+.15);a["rule"]=shot(page,dest/"rule.png",mark)
                    for f in a["frames"]:
                        try:
                            target=mark+3.0+f["plannedActiveElapsedS"]
                            wait_to(page,target)
                            f["capture"]=shot(page,dest/(f["id"]+".png"),mark)
                            f["capture"]["plannedStartDeviationS"]=f["capture"]["captureStartedMonotonicS"]-target
                            f["status"]="captured_pending_visual_verification"
                        except Exception as e:
                            f["status"]="capture_failed";f["failure"]=f"{type(e).__name__}: {e}"
                        write(MAN,m)
                    a["status"]="captured_pending_visual_verification"
                except Exception as e:
                    a["status"]="capture_failed";a["failure"]=f"{type(e).__name__}: {e}"
                    for f in a["frames"]:
                        if f["status"]=="planned":f["status"]="capture_failed";f["failure"]="Context unavailable"
                finally:
                    if c is not None:c.close()
                    write(MAN,m)
                    print(ctxid,a["status"],sum(f["status"]=="captured_pending_visual_verification" for f in a["frames"]),flush=True)
        finally:browser.close()
if __name__=="__main__":main()
