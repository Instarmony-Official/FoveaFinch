"""Real capture timings, original native practice UI, no agent or score."""
from pathlib import Path
from time import perf_counter
import json
from playwright.sync_api import sync_playwright
from .calibrate import open_browser,make_page,navigate,ROOT
from .screen import ScreenStream
from .episode import capture
def main():
    out=ROOT/"proof/skydive-calibration"
    rows={}
    with sync_playwright() as p:
        b=open_browser(p);ctx,page=make_page(b)
        navigate(page,1,143,405);page.wait_for_timeout(3800)
        for mode in ["png","jpeg"]:
            vals=[]
            for i in range(16):
                st=perf_counter()
                raw=page.screenshot(type=mode,**({"quality":65} if mode=="jpeg" else {}))
                vals.append((perf_counter()-st)*1000)
            rows[mode]=vals
        s=ScreenStream(ctx,page);seq=-1;vals=[];gaps=[];prior=None
        for i in range(30):
            im,t,d,seq=s.capture(seq);vals.append(d)
            if prior is not None:gaps.append((t-prior)*1000)
            prior=t
        im.save(out/"stream-observed.png");s.close();ctx.close();b.close()
        rows["streamWait"]=vals;rows["streamGap"]=gaps
    (out/"capture-bench.json").write_text(json.dumps(rows,indent=2))
    print({k:round(sum(v)/len(v),2) for k,v in rows.items()})
if __name__=="__main__":main()
