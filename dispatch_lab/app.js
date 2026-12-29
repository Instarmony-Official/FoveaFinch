(async()=>{
 const $=id=>document.getElementById(id),P=DispatchPolicy,canvas=$('board'),ctx=canvas.getContext('2d',{willReadFrequently:true});
 const params=new URLSearchParams(location.search),caseId=params.get('case')||'example',source=params.get('source'),base=performance.now();let fixture=null,seed=Number(params.get('seed'))||91;
 if(caseId!=='example'){
  try{const r=await fetch('/fixture/'+encodeURIComponent(caseId));if(!r.ok)throw Error('fixture unavailable');const j=await r.json();fixture=j.board;seed=j.seed;}catch{$('status').textContent='Fixture unavailable · held';return}
 }
 const world=DispatchWorld(canvas,fixture,seed),log=[],visual=[],inputs=[],model=[],proposals=[],scanCosts=[],now=()=>performance.now(),at=t=>+(t-base).toFixed(2);
 let active=false,everArmed=false,version=0,contract=null,past=[],mode='sparse',start=null,deadline=0,next=0,sign=null,latest=null,ticket=null,ack=null,pending=null,proposalCtl=null,compiling=false,dispatching=false,steps=0,failedSteps=0,holdSince=null,status='Review required',backend=false,frames=0;
 const defaultContract={decision:'execute',count:3,reserve:2,categories:['leaf','water'],required:['A'],before:[],objective:'min_energy'};
 function note(kind,message='',data={},t=now()){const e={at:at(t),version,kind,message,...data};log.push(e);const d=document.createElement('div');d.textContent=(e.at/1000).toFixed(2)+'s  '+kind+(message?' · '+message:'');$('events').prepend(d);while($('events').children.length>50)$('events').lastChild.remove();return e}
 function display(s=status){status=s;$('status').textContent=s;$('confirm').disabled=everArmed||active||compiling||!P.parse($('draft').value);$('propose').disabled=!backend||compiling||everArmed;$('mode').options[1].disabled=!backend;$('count').textContent=past.length+' / '+(contract?.count||0);$('energy').textContent=latest?.safe?latest.energy:'–';$('calls').textContent=steps;}
 function revoke(why){version++;active=false;ticket=null;ack=null;holdSince=null;if(pending){pending.ctl.abort();pending=null}if(proposalCtl){proposalCtl.abort();proposalCtl=null}compiling=false;note('revoke',why);display(why)}
 function format(c){return c?JSON.stringify(c,null,2):JSON.stringify({decision:'invalid'});}
 function example(){if(everArmed)return;revoke('Review manual example');$('goal').value='Complete three tasks. Spend as little energy as possible, keep two energy in reserve, use only leaf or water cards, and include A.';$('draft').value=format(defaultContract);$('proposalNote').textContent='Manual example supplied by operator, not a model result.';display('Review manual example')}
 function arm(){if(everArmed||active||compiling||document.hidden||!document.hasFocus()||!navigator.onLine)return;const c=P.parse($('draft').value);if(!c)return;
  version++;everArmed=true;active=true;contract=c;past=[];mode=$('mode').value;start=now();deadline=start+300000;next=0;sign=null;world.start(start);
  note('confirm',mode,{contract:c},start);display('Armed / '+mode);
 }
 async function compile(){if(!backend||compiling||everArmed)return;const goal=$('goal').value.trim();if(!goal||goal.length>2000)return;revoke('Proposal requested');$('draft').value='';const v=version,ctl=new AbortController(),t=now();proposalCtl=ctl;compiling=true;display('Thinking / not armed');$('proposalNote').textContent='A real local reasoning call is in progress. The proposed contract will not arm itself.';
  try{const r=await fetch('/compile',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({goal,requestId:caseId+'-compile-'+v}),signal:ctl.signal});const d=await r.json();if(v!==version||ctl.signal.aborted)return;proposals.push({...d,roundTripMs:now()-t});$('draft').value=format(P.parse(d.contract)||d.contract);$('proposalNote').textContent='Actual 8B proposal · '+((now()-t)/1000).toFixed(2)+'s · '+(d.inputTokens??'?')+'/'+(d.outputTokens??'?')+' tokens · '+(d.finish||'unknown')+'. Review/edit before confirming.';note('proposal ready',d.contract?.decision||'invalid');}
  catch(e){if(v===version)note('proposal unavailable',String(e.message));}
  finally{if(v===version){proposalCtl=null;compiling=false;display('Review required')}}
 }
 function failStep(why){failedSteps++;ticket=null;note('direct suggestion held',why);if(failedSteps>1||steps>=4)revoke('Direct model failed / bounded hold');else display('Retry fresh direct request');}
 async function askStep(v){if(!active||pending||steps>=4)return;const cv=version,ctl=new AbortController(),t=now(),sig=v.signature,rid=caseId+'-direct-'+cv+'-'+(++steps);pending={ctl,rid,signature:sig};display('Direct model thinking');note('step request',rid,{visible:P.visible(v),past:[...past]},t);
  try{
    const response=await fetch('/step',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({contract,visible:P.visible(v),past:[...past],requestId:rid,timeoutSeconds:Math.max(1,Math.min(165,Math.floor((deadline-t)/1000)))}),signal:ctl.signal});
    const d=await response.json(),end=now();if(!active||cv!==version||ctl.signal.aborted){note('late response discarded',rid);return;}
    model.push({...d,requestId:rid,roundTripMs:end-t,receivedAt:at(end)});pending=null;note('step response',d.action?.id||d.action?.op||d.finish||'invalid',{requestId:rid,roundTripMs:end-t});
    if(d.error){revoke('Model runtime unavailable');return}
    if(!d.action||d.action.op!=='work'||!latest?.safe||latest.signature!==sig){failStep('invalid, non-work or changed pixels');return}
    ticket={id:d.action.id,signature:sig,version:cv,expires:end+250,requestId:rid};display('Validating direct suggestion');
  }catch(e){if(active&&cv===version){pending=null;revoke('Direct transport failed')}}
 }
 function report(){return{caseId,seed,mode,version,active,status,everArmed,missionStartMs:start===null?null:at(start),contract,past:[...past],log:structuredClone(log),observations:structuredClone(visual),inputs:structuredClone(inputs),stepResponses:structuredClone(model),proposals:structuredClone(proposals),scans:[...scanCosts],frames,world:world.report()}}
 globalThis.dispatchReport=report;globalThis.dispatchState=()=>({active,everArmed,status,steps,compiling,version,ready:!!latest?.safe});
 function tick(t){
   frames++;world.render(t);
   if(active&&(document.hidden||!document.hasFocus()||!navigator.onLine))revoke('Lost focus / offline / hidden');
   if(active&&t>=deadline)revoke('Mission deadline');
   if(t>=next||ack||ticket){
     const before=now(),v=P.observe(ctx.getImageData(0,0,canvas.width,canvas.height),t),after=now();latest=v;
     next=Math.max(t,next+1000/60);
     if(active){scanCosts.push(+(after-before).toFixed(3));if(sign!==v.signature){sign=v.signature;visual.push({at:at(t),visible:P.visible(v)});note('pixel ledger',v.safe?'energy '+v.energy+' · '+(v.ready?'ready':'cooldown'):'unsafe pixels',{},t);}
       if(ack){
         const hit=v.items?.find(a=>a.id===ack.id);if(v.safe&&hit?.status==='D'&&v.energy===ack.energy-ack.cost&&t>ack.frame){
           past.push(ack.id);note('visual ACK',ack.id,{},t);ack=null;ticket=null;
           if(past.length===contract.count){const valid=P.schedules(contract,v,past).some(s=>!s.ids.length);active=false;display(valid?'Mission complete':'Contract incomplete');note(valid?'complete':'held','',{},t);}
         }else if(t>=ack.expires)revoke('Shutter ACK failed / held');
       }
       if(active&&!ack&&v.safe&&v.ready){
         const plans=P.schedules(contract,v,past);
         if(!plans.length){holdSince??=t;if(t-holdSince>1500)revoke('No feasible remaining mission');$('plan').textContent='No feasible suffix';}
         else{holdSince=null;$('plan').textContent=mode==='sparse'?plans[0].ids.join(' → '):(pending?'Thinking…':ticket?'Model picked '+ticket.id:'Direct model');
           if(mode==='sparse')ticket={id:plans[0].ids[0],signature:v.signature,version,expires:t+120};
           if(mode==='direct'&&!ticket&&!pending){if(steps>=4)revoke('Step-call budget exhausted');else askStep(v);}
           if(ticket&&active){
             const pt=P.verify(contract,v,past,ticket,version,now());
             if(pt){
               const id=ticket.id,a=v.items.find(q=>q.id===id),hitAt=now(),r=canvas.getBoundingClientRect();
               inputs.push({at:at(hitAt),id,version,frameAgeMs:hitAt-t,visible:P.visible(v),requestId:ticket.requestId??null});ack={id,energy:v.energy,cost:a.cost,frame:t,expires:t+350};ticket=null;
               dispatching=true;try{canvas.dispatchEvent(new PointerEvent('pointerdown',{clientX:r.left+pt.x*r.width/canvas.width,clientY:r.top+pt.y*r.height/canvas.height,pointerType:'mouse',pointerId:1,button:0,bubbles:true}));}finally{dispatching=false}
               note('pointer input',id,{},hitAt);
             }else if(mode==='direct'){if(ticket.signature!==v.signature||ticket.expires<=now()||!plans.some(s=>s.ids[0]===ticket.id))failStep('guard rejected stale/infeasible suggestion');}
           }
         }
       }
       if(active&&!v.safe&&t-start>1500){holdSince??=t;if(t-holdSince>1000)revoke('Unsafe perception / held')}
     }
     $('observed').textContent=v.safe?(v.items.length+' visible cards · '+(v.ready?'ready':'cooldown')+' · value '+v.value):'Unsafe pixel decoding';display();
   }
   $('clock').textContent=start===null?'Live board / preview':((t-start)/1000).toFixed(1)+'s real time';
   requestAnimationFrame(tick);
 }
 canvas.addEventListener('pointerdown',e=>{if(!active||!ack||!dispatching||ack.sent||e.isTrusted)return;ack.sent=true;const r=canvas.getBoundingClientRect();world.click((e.clientX-r.left)*canvas.width/r.width,(e.clientY-r.top)*canvas.height/r.height,now(),version)});
 $('goal').oninput=()=>{revoke('Instruction edited; review required');$('draft').value='';display()};$('draft').oninput=()=>{revoke('Draft edited; review required');$('proposalNote').textContent=source==='pipeline'?'Isolated comparison: actual precompiled 8B proposal supplied unchanged; test confirmation, not human correction.':source==='reference'?'Execution-only known reference contract, not model success.':'Edited by reviewer. Confirm only after inspecting all fields.'};
 $('mode').onchange=()=>revoke('Execution mode changed');$('confirm').onclick=arm;$('propose').onclick=compile;$('example').onclick=example;$('stop').onclick=()=>revoke('Operator stop');$('reset').onclick=()=>location.reload();
 $('export').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(report(),null,2)],{type:'application/json'})),a=document.createElement('a');a.href=u;a.download='dispatch-log.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
 document.addEventListener('keydown',e=>{if(e.key==='Escape')revoke('ESC stop')});window.addEventListener('blur',()=>revoke('Window blur'));window.addEventListener('offline',()=>revoke('Offline'));document.addEventListener('visibilitychange',()=>{if(document.hidden)revoke('Hidden tab')});
 if(location.protocol!=='file:')fetch('/health').then(r=>r.json()).then(h=>{backend=h.backend!=='manual';$('backendMark').textContent=h.backend;display()}).catch(()=>{});
 example();requestAnimationFrame(tick);
})();
