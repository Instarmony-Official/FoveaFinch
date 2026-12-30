"""Optional user-invoked offline editor, no autonomous input or model calls."""
from pathlib import Path
import argparse,http.server,functools,webbrowser,hashlib
from urllib.parse import quote
from .host import APP,WAR,PIN,Handler
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--file');a=p.parse_args();assert WAR.stat().st_size==48556259 and hashlib.sha256(WAR.read_bytes()).hexdigest()==PIN and (APP/'index.html').is_file()
 s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(APP)));url=f'http://127.0.0.1:{s.server_address[1]}/?offline=1&local=1&lockdown=1&pwa=0&mode=device&gapi=0&od=0&gh=0&gl=0&db=0&tr=0&lang=en'
 if a.file:
  f=Path(a.file).resolve();assert f.is_file() and f.suffix.lower()=='.drawio' and f.stat().st_size<2*1024**2;url+='#R'+quote(f.read_text('utf8'),safe='')
 print('Local offline editor serving. Press Ctrl+C here to stop the server when done.');webbrowser.open(url)
 try:s.serve_forever()
 except KeyboardInterrupt:pass
 finally:s.server_close()
