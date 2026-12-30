"""Explicitly NON-AI controlled HTTP transport tests, using actual native UI.
The fixture answers test the SDK's real request thread, user authorization,
async stable execution and late-reply invalidation. Not a model benchmark.
"""
from pathlib import Path
import argparse,json,time,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .session import DiagramSession,ModelConfig,ROOT
from .test_api import until,export
from diagram30_lab.score import geom
DEMO=ROOT/'docs/diagram32/demo'
class TestTransport:
    def __init__(self):
        self.contract=json.loads((DEMO/'contracts.json').read_bytes());self.calls=0;self.lock=threading.Lock();self.second_started=threading.Event();self.release_second=threading.Event();self.third_started=threading.Event();self.release_third=threading.Event()
        self.requests=[];stub=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def send(self,o):
                b=json.dumps(o).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
            def do_GET(self):
                if self.path=='/v1/models':self.send({'data':[{'id':'fixture-transport-not-ai'}]})
                else:self.send_error(404)
            def do_POST(self):
                if self.path!='/v1/chat/completions':self.send_error(404);return
                obj=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                assert obj['model']=='fixture-transport-not-ai' and obj['reasoning_effort']=='max';user=json.loads(obj['messages'][1]['content'])
                with stub.lock:stub.calls+=1;n=stub.calls;stub.requests.append({'testRequestNumber':n,'currentGoalVersion':user['currentGoalVersion'],'pendingStableOperations':user['pendingStableOperations'],'actualRequestedEffort':obj['reasoning_effort'],'actualCompletionBudget':obj['max_tokens']})
                if n==1:ops=[x['operation'] for x in stub.contract['initial']['operations']]
                elif n==2:
                    stub.second_started.set();assert stub.release_second.wait(14),'fixture barrier not released'
                    ops=[x['operation'] for x in stub.contract['revision']['operations'] if x['id'] not in stub.contract['revision']['retainedStableOperationIds']]
                elif n==3:
                    stub.third_started.set();assert stub.release_third.wait(14),'fixture barrier not released'
                    ops=[{'op':'fill','sourceLabel':'Public Library','color':'#DAE8FC'}]
                else:raise AssertionError('Unbounded test request')
                # Explicitly deterministic fixture text; no inference and no
                # fake token accounting. Empty usage is intentional.
                self.send({'choices':[{'message':{'content':json.dumps({'operations':ops})},'finish_reason':'stop'}],'usage':{}})
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.server.daemon_threads=True;self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def config(self):return ModelConfig('http://127.0.0.1:'+str(self.server.server_address[1])+'/v1','fixture-transport-not-ai','fixture-only-test-secret','Fixture transport test NOT AI',3,20)
    def close(self):self.release_second.set();self.release_third.set();self.server.shutdown();self.server.server_close();self.thread.join(3)

def main(out):
    out=Path(out);tr=TestTransport();results={}
    try:
        with DiagramSession(out,model_config=tr.config()) as s:
            s.request_model(1);z=until(s,lambda x:x['actualModelCalls']==1 and x['proposal'] and x['proposal']['origin']=='configured_model_proposal')
            assert z['admissions']==0,'Test HTTP response cannot authorize GUI'
            p=z['proposal'];ids=s.authorize(p['id'],1);s.run(step=True);z=until(s,lambda x:x['verified']==1)
            ev=s.revise(tr.contract['revision']['userRequest'],[ids[1]],1,True,ask_model=True);assert tr.second_started.wait(10)
            # Test controlled pending HTTP response. Actual stable GUI work
            # completes before releasing the deterministic fixture response.
            z=until(s,lambda x:x['verified']==2,10);assert z['modelPending'] and z['proposal'] is None
            tr.release_second.set();z=until(s,lambda x:x['actualModelCalls']==2 and x['proposal'] and x['proposal']['origin']=='configured_model_proposal',15)
            assert z['admissions']==2
            p=z['proposal'];s.authorize(p['id'],2);s.run();z=until(s,lambda x:x['verified']==4)
            # Deliberately delayed fixture response arrives after a fresh
            # cancel. It must not create a new proposal or admit a mutation.
            ev3=s.revise('A later draft request not yet approved.',[],2,False,ask_model=True);assert tr.third_started.wait(10)
            cancelled=s.cancel();tr.release_third.set();z=until(s,lambda x:x['actualModelCalls']==3 and x['modelState']=='stale_discarded',15)
            assert z['proposal'] is None and z['verified']==4 and z['admissions']==4
            artifact=export(s)
        n,edges=geom(out/artifact['file']);assert sorted(edges)==sorted([['Asset Intake','Rights Check'],['Rights Check','Private Vault'],['Public Library','Usage Log'],['Private Vault','Usage Log']]);assert n['Private Vault']['style'].get('fillColor')=='#F8CECC'
        log=json.loads((out/'session-log.json').read_bytes());calls=log['modelCalls'];assert calls[1]['verifiedActionRequestOverlap'] and calls[2]['disposition']=='stale_discarded'
        results={'schema':'diagram32-test-transport-no-ai','deterministicFixtureHttpOnly':True,'realInferenceCalls':0,'fixtureHttpRequests':tr.calls,'fixtureUsageNotClaimed':True,'notModelPerformanceBenchmark':True,'actualNativeVerifiedOperations':4,'actualNativeAttachedEdges':edges,'nativeSha256':artifact['sha256'],'actualTestTransportStableOverlap':calls[1]['verifiedActionRequestOverlap'],'actualLateReplyDiscarded':calls[2]['disposition'],'actualNoNewAdmissionAfterCancel':all(x['actualNs']<=cancelled['receivedNs'] for x in log['events'] if x['kind']=='physical_macro_admitted'),'requests':tr.requests}
        assert results['actualNoNewAdmissionAfterCancel']
        (out/'test-transport-result.json').write_text(json.dumps(results,indent=2)+'\n','utf8');print('Explicit fixture HTTP test: zero inference, actual stable overlap and stale reply discarded',flush=True)
    finally:tr.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();main(a.output)
