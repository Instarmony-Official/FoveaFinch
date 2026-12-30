"""Explicit user-invoked local panel entrypoint."""
import argparse,time,webbrowser,uuid
from pathlib import Path
from diagram30_lab.host import ROOT,WAR,APP
from .session import DiagramSession,ModelConfig
from .panel import PanelServer
def main():
    p=argparse.ArgumentParser(description='FoveaFinch isolated native visual diagram session. Offline typed demo by default.')
    p.add_argument('--starter',help='Explicit trusted local native .drawio file; default synthetic demo')
    p.add_argument('--out',help='Fresh output directory, default ignored proof/sdk-sessions')
    p.add_argument('--model',action='store_true',help='Opt-in separately authorized API; environment only. No requests until user clicks Ask model.')
    p.add_argument('--max-model-calls',type=int,default=4);p.add_argument('--max-actions',type=int,default=24);p.add_argument('--no-open',action='store_true',help='Print local dashboard link without opening foreground browser')
    a=p.parse_args()
    if not WAR.is_file() or not (APP/'index.html').is_file():p.error('Verified official draw.io bundle unavailable. Run python -m diagram30_lab.prepare_drawio --download explicitly or supply the pinned official package first (README).')
    cfg=ModelConfig.from_env(a.max_model_calls) if a.model else None
    dest=Path(a.out).resolve() if a.out else ROOT/'proof/sdk-sessions'/('session-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:7])
    s=DiagramSession(dest,starter=a.starter,model_config=cfg,max_actions=a.max_actions,panel_heartbeat_seconds=8)
    panel=PanelServer(s).start();s.start()
    try:
        print('FoveaFinch local control panel. Keep this window open. Ctrl+C stops the session.',flush=True)
        print('Open this local link (private session authority, do not share): '+panel.url,flush=True)
        if not a.no_open:webbrowser.open(panel.url)
        while not s.closed:time.sleep(.3)
    except KeyboardInterrupt:pass
    finally:panel.close()
    print('Session stopped; local artifacts: '+str(dest),flush=True)
if __name__=='__main__':main()
