"""Loopback-only authenticated visual control panel; no remote bridge."""
import json,secrets,threading,hmac
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from foveafinch_sdk.contracts import ContractError,require
WEB=Path(__file__).resolve().parents[1]/'foveafinch_sdk/visual_web'
class Panel:
    def __init__(self,session,port=0):
        self.session=session;self.secret=secrets.token_urlsafe(32);panel=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def send(self,status,body=b'',typ='application/json; charset=utf-8',filename=None,frameId=None):
                self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'");self.send_header('Cross-Origin-Resource-Policy','same-origin')
                if frameId is not None:self.send_header('X-FF-Frame-Id',str(frameId))
                if filename:self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
                self.end_headers()
                try:self.wfile.write(body)
                except (BrokenPipeError,ConnectionResetError):pass
            def j(self,status,z):self.send(status,json.dumps(z,ensure_ascii=False,allow_nan=False).encode('utf8'))
            def host_ok(self):return self.headers.get('Host')==panel.host
            def auth(self):
                tok=self.headers.get('X-FF-Session','')
                return self.host_ok() and len(tok)<=128 and hmac.compare_digest(tok,panel.secret) and self.headers.get('Sec-Fetch-Site','same-origin') in ('same-origin','none')
            def do_GET(self):
                p=urlsplit(self.path).path
                if not self.host_ok():return self.j(403,{'error':'Loopback Host required'})
                files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
                if p in files:
                    f,t=files[p];return self.send(200,(WEB/f).read_bytes(),t)
                if not self.auth():return self.j(403,{'error':'Current local session token required'})
                s=panel.session;s.heartbeat()
                if p=='/api/state':return self.j(200,s.snapshot())
                if p=='/api/frame':
                    with s.lock:f=s.frame;fid=s.frame_id
                    return self.send(200,f,'image/png',frameId=fid) if f else self.j(404,{'error':'No actual frame yet'})
                if p=='/api/export':
                    f=s.latest_export_file();return self.send(200,f.read_bytes(),'application/octet-stream',f.name) if f else self.j(404,{'error':'No verified native export yet'})
                return self.j(404,{'error':'Unknown local resource'})
            def do_POST(self):
                if urlsplit(self.path).path!='/api/action':return self.j(404,{'error':'Unknown local control'})
                if not self.auth() or self.headers.get('Origin')!=panel.origin:return self.j(403,{'error':'Same-origin local session required'})
                if self.headers.get_content_type()!='application/json':return self.j(415,{'error':'Expected JSON'})
                try:
                    n=int(self.headers.get('Content-Length','0'));require(0<n<=65536,'Bounded JSON required')
                    d=json.loads(self.rfile.read(n));require(type(d)==dict,'Expected object');a=d.get('action')
                    allowed={'confirm_target':{'frameId','version','id','label','box','allowed','replace','selectionMs'},'prepare':{'operations','version','origin'},'authorize':{'proposalId','version'},'run':{'version'},'step':{'version'},'pause':{'version'},'cancel':{'version'},'revise':{'goal','retainIds','version','runRetained','askModel'},'ask_model':{'version'},'export':{'version'},'end_session':{'version'}}
                    require(type(a)==str and a in allowed and set(d)=={'action'}|allowed[a],'Invalid control request')
                    if 'version' in d:require(type(d['version'])==int,'Require integer current version')
                    s=panel.session;s.heartbeat()
                    require(d.get('version')==s.ledger.version,'Current task version changed; refresh before control')
                    if a=='confirm_target':r=s.confirm_target(d)
                    elif a=='prepare':r=s.prepare(d['operations'],d['version'],d['origin'])
                    elif a=='authorize':r=s.authorize(d['proposalId'],d['version'])
                    elif a=='run':r=s.run()
                    elif a=='step':r=s.run(True)
                    elif a=='pause':r=s.pause()
                    elif a=='cancel':r=s.cancel()
                    elif a=='revise':r=s.revise(d['goal'],d['retainIds'],d['version'],d['runRetained'],d['askModel'])
                    elif a=='ask_model':r=s.request_model(d['version'])
                    elif a=='export':r=s.export()
                    else:r=s.close(wait=False)
                    return self.j(200,{'ok':True,'result':r})
                except (ContractError,ValueError,KeyError,TypeError,json.JSONDecodeError) as ex:return self.j(400,{'error':str(ex)[:180] if isinstance(ex,ContractError) else 'Invalid current visual control'})
                except Exception:return self.j(500,{'error':'Local control failure; no additional action authorized'})
        self.server=ThreadingHTTPServer(('127.0.0.1',port),Handler);self.server.daemon_threads=True;self.host=f'127.0.0.1:{self.server.server_address[1]}';self.origin='http://'+self.host;self.thread=None
    @property
    def url(self):return self.origin+'/#'+self.secret
    def start(self):self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();return self
    def close(self):
        self.server.shutdown();self.server.server_close()
        if self.thread:self.thread.join(4)
        return self.session.close()
