"""User-invoked generic supervised visual local studio."""
import argparse,time,uuid,webbrowser,json
from pathlib import Path
from diagram30_lab.host import ROOT
from foveafinch_sdk.model_config import ModelConfig
from .session import VisualSession
from .panel import Panel
def main():
    p=argparse.ArgumentParser(description='FoveaFinch supervised visual local studio (owned offline native app only)')
    p.add_argument('--app',choices=['drawio','jspaint'],default='drawio');p.add_argument('--starter',help='Explicit authorized local .drawio or PNG, never edited in place');p.add_argument('--goal');p.add_argument('--model',action='store_true',help='Optional separately authorized text Max via process environment. No request until Ask model.');p.add_argument('--max-model-calls',type=int,default=3);p.add_argument('--out');p.add_argument('--no-open',action='store_true')
    a=p.parse_args();demo=ROOT/'docs/visual39/author-tasks'/('tool-library-handoff' if a.app=='drawio' else 'donation-intake')
    if a.starter:starter=Path(a.starter).resolve();goal=a.goal or 'Select visible anchors and describe your approved editing goal.'
    else:
        d=json.loads((demo/'task.json').read_bytes());starter=demo/d['starter'];goal=a.goal or d['instruction']
    out=Path(a.out).resolve() if a.out else ROOT/'proof/visual-sessions'/('session-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
    cfg=ModelConfig.from_env(a.max_model_calls) if a.model else None
    s=VisualSession(out,a.app,starter,goal,cfg);panel=Panel(s).start();s.start()
    try:
        print('FoveaFinch Visual Studio • isolated local app; close or Ctrl+C to stop.',flush=True);print('Private local panel (do not share session link): '+panel.url,flush=True)
        if not a.no_open:webbrowser.open(panel.url)
        while not s.closed:time.sleep(.25)
    except KeyboardInterrupt:pass
    finally:panel.close()
    print('Local session closed. Artifacts: '+str(out),flush=True)
if __name__=='__main__':main()
