"""Control-plane smoke: max one actual authorized Max inference, no retry."""
import argparse,getpass,json,os,pathlib
from sheet_lab.api_runtime import ApiRuntime
PUBLIC='deepseek-v4.1-flash-1214 max'
def config():
 return (os.environ.get('FOVEA_API_BASE') or getpass.getpass('Authorized local base (hidden): '),os.environ.get('FOVEA_API_MODEL') or getpass.getpass('Exact authorized model ID (hidden): '),os.environ.get('FOVEA_API_KEY') or getpass.getpass('Authorized API credential (hidden): '))
def main(path):
 p=pathlib.Path(path)
 if p.exists():raise FileExistsError('Smoke record already exists. Never repeat this smoke.')
 # Mark intent first so a process interruption cannot inadvertently retry.
 p.parent.mkdir(exist_ok=True,parents=True)
 p.write_text(json.dumps({'state':'one_smoke_reserved_before_network','publicModel':PUBLIC,'maxActualRequests':1,'unknownActualUsageIfInterrupted':True})+'\n',encoding='utf8')
 b,m,k=config();r=ApiRuntime(b,m,k,PUBLIC,effort='max')
 identity=r.identify();out={'publicModel':PUBLIC,'actualReadOnlyIdentification':identity,'actualInferenceRequests':0,'maxActualRequests':1,'actualPriceKnown':False}
 if identity.get('listedExactRequestedModel') is True:
  x=r.infer('Return exactly one JSON object without commentary.','Check the transport and structured output. What is 17 + 26? Return {"sum":43} if correct.',timeout=110,max_tokens=2048)
  try:passed=json.loads(x.get('raw',''))=={'sum':43}
  except (TypeError,ValueError):passed=False
  # Whitelist only safe measurement fields, never full raw route response or credentials.
  out.update(actualInferenceRequests=r.calls,requestedEffort='max',requestedCompletionBudget=2048,correctStructuredResult=passed,actualInference={k:x[k] for k in ('finish','elapsedMs','inputTokens','outputTokens','usage','reasoningReturned','reasoningCharCount','httpStatus','errorType') if k in x},state='admitted' if passed and x.get('finish')=='stop' else 'blocked')
 else:out.update(state='blocked_exact_model_not_verified',correctStructuredResult=False)
 p.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();main(a.output)
