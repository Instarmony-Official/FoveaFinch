"""Frozen, bounded same-model native practice pairs (never submits official leaderboard)."""
import importlib
import time
from pathlib import Path
from playwright.sync_api import sync_playwright
from .calibrate import open_browser,ROOT
from . import cases,episode

def run(rt,label):
    # Re-import after development in same ephemeral authorized API session.
    importlib.reload(cases)
    importlib.reload(episode)
    out=ROOT/"proof/skydive-study"/label
    out.mkdir(exist_ok=False,parents=True)
    start=time.perf_counter()
    rows=[]
    with sync_playwright() as p:
        browser=open_browser(p)
        try:
            for idx,case in enumerate(cases.FORMAL):
                # Never start a pair if the registered available wall-clock budget
                # cannot accommodate both full native timers plus cleanup margin.
                limit=case["limit"]
                if time.perf_counter()-start+2*limit+120>34*60:
                    rows.append({"game":case["name"],"status":"notStartedTimeBudget"});continue
                order=["direct","persistent"] if idx%2==0 else ["persistent","direct"]
                for mode in order:
                    print("Formal",idx+1,case["name"],mode,flush=True)
                    key=f"{idx+1:02}-{mode}"
                    result=episode.play(rt,browser,case,mode,out/key,cap_calls=5 if mode=="direct" else 2,record=True)
                    rows.append({"game":case["name"],"mode":mode,"file":key+"/result.json","calls":result["actualModelCalls"],"inputEvents":len(result["inputEvents"]),"elapsed":result["observedElapsedSeconds"],"status":"measuredNativePractice"})
                    episode.write_json(out/"manifest.json",rows)
        finally:browser.close()
    episode.write_json(out/"manifest.json",rows)
    print("Formal study finished",len(rows),"rows",flush=True)
