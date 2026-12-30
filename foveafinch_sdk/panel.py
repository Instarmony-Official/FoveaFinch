"""Loopback-only same-origin control panel for your own isolated local session."""
import json,secrets,threading,hmac
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .contracts import ContractError,require
WEB=Path(__file__).resolve().parent/'web'
class PanelServer:
    def __init__(self,session,port=0):
        self.session=session;self.secret=secrets.token_urlsafe(32)
        panel=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def _send(self,status,body=b'',typ='application/json; charset=utf-8',filename=None):
                self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'");self.send_header('Cross-Origin-Resource-Policy','same-origin')
                if filename:self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
                self.end_headers()
                try:self.wfile.write(body)
                except (BrokenPipeError,ConnectionResetError):pass
            def _json(self,status,obj):self._send(status,json.dumps(obj,ensure_ascii=False,allow_nan=False).encode('utf8'))
            def _host(self):return self.headers.get('Host')==panel.host
            def _authorized(self):
                token=self.headers.get('X-FF-Session','')
                return self._host() and len(token)<=128 and hmac.compare_digest(token,panel.secret) and self.headers.get('Sec-Fetch-Site','same-origin') in ('same-origin','none')
            def do_GET(self):
                p=urlsplit(self.path).path
                if not self._host():return self._json(403,{'error':'Loopback Host required'})
                files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
                if p in files:
                    f,typ=files[p];return self._send(200,(WEB/f).read_bytes(),typ)
                if not p.startswith('/api/'):return self._json(404,{'error':'Unknown local panel resource'})
                if not self._authorized():return self._json(403,{'error':'Current local session token required'})
                panel.session.heartbeat()
                if p=='/api/state':return self._json(200,panel.session.snapshot())
                if p=='/api/frame':
                    b=panel.session.screenshot();return self._send(200,b,'image/png') if b else self._json(404,{'error':'No actual screenshot yet'})
                if p=='/api/export':
                    f=panel.session.latest_export_file();return self._send(200,f.read_bytes(),'application/octet-stream',f.name) if f else self._json(404,{'error':'No verified native export yet'})
                return self._json(404,{'error':'Unknown local API'})
            def do_POST(self):
                if urlsplit(self.path).path!='/api/action':return self._json(404,{'error':'Unknown local API'})
                if not self._authorized() or self.headers.get('Origin')!=panel.origin:return self._json(403,{'error':'Same-origin authenticated session required'})
                if self.headers.get_content_type()!='application/json':return self._json(415,{'error':'Expected JSON'})
                try:
                    n=int(self.headers.get('Content-Length','0'));require(0<n<=65536,'Request size limit');data=json.loads(self.rfile.read(n));require(type(data)==dict,'Expected JSON object');a=data.get('action')
                    allowed={'prepare':{'operations','version','origin'},'authorize':{'proposalId','version'},'run':set(),'step':set(),'pause':set(),'cancel':set(),'revise':{'goal','retainIds','version','runRetained','askModel'},'ask_model':{'version'},'export':set(),'end_session':set()}
                    require(isinstance(a,str) and a in allowed and set(data)=={'action'}|allowed[a],'Invalid control request')
                    if 'version' in data:require(type(data['version'])==int,'Require current integer version')
                    panel.session.heartbeat();s=panel.session
                    if a=='prepare':r=s.prepare(data['operations'],data['version'],data['origin'])
                    elif a=='authorize':r=s.authorize(data['proposalId'],data['version'])
                    elif a=='run':r=s.run()
                    elif a=='step':r=s.run(step=True)
                    elif a=='pause':r=s.pause()
                    elif a=='cancel':r=s.cancel()
                    elif a=='revise':r=s.revise(data['goal'],data['retainIds'],data['version'],data['runRetained'],data['askModel'])
                    elif a=='ask_model':r=s.request_model(data['version'])
                    elif a=='export':r=s.export()
                    else:r=s.close(wait=False)
                    return self._json(200,{'ok':True,'result':r})
                except (ContractError,ValueError,TypeError,KeyError,json.JSONDecodeError) as ex:return self._json(400,{'error':str(ex)[:180] if isinstance(ex,ContractError) else 'Invalid control request'})
                except Exception:return self._json(500,{'error':'Local control error; no additional action authorized'})
        self.server=ThreadingHTTPServer(('127.0.0.1',port),Handler);self.server.daemon_threads=True;self.host=f'127.0.0.1:{self.server.server_address[1]}';self.origin='http://'+self.host;self._thread=None
    @property
    def url(self):return self.origin+'/#'+self.secret
    def start(self):
        require(self._thread is None,'Panel already started');self._thread=threading.Thread(target=self.server.serve_forever,name='foveafinch-loopback-panel',daemon=True);self._thread.start();return self
    def close(self):
        self.server.shutdown();self.server.server_close()
        if self._thread:self._thread.join(4)
        return self.session.close()
