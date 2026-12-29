(() => {
  const $=id=>document.getElementById(id), canvas=$('field'), ctx=canvas.getContext('2d',{willReadFrequently:true}), P=FieldPolicy;
  const params=new URLSearchParams(location.search), seed=Math.max(1,Math.min(999999,Number(params.get('seed'))||27)), scenario=Math.max(0,Math.min(11,Number(params.get('scenario'))||0));
  const world=FieldWorld(canvas,seed,scenario), origin=performance.now(), log=[], reads=[], repairs=[], proposals=[], inputs=[];
  let version=0,active=false,generation=0,contract=null,past=[],plan=null,ticket=null,signature=null,next=0,start=null,stopReason='review required',proposalPending=false,backendName='manual',abort=null,frames=0,lastFrame=0,obs=null,ack=null,mode='adaptive',deadline=0,firstArm=null,dispatching=false;
  const now=()=>performance.now(), elapsed=t=>+(t-origin).toFixed(2);
  function note(kind,detail={},t=now()){const e={at:elapsed(t),version,kind,...detail};log.push(e);const div=document.createElement('div');div.textContent=(e.at/1000).toFixed(2)+'s  '+kind+(detail.message?' · '+detail.message:'');$('events').prepend(div);while($('events').children.length>45)$('events').lastChild.remove();return e}
  function state(s){stopReason=s;$('status').textContent=s;$('lamp').classList.toggle('active',active);$('confirm').disabled=proposalPending||active||!P.parse($('draft').value);$('propose').disabled=proposalPending||$('backend').value!=='local';$('count').textContent=past.length+' / '+(contract?.slots.length||0);$('scans').textContent=reads.length;$('repairs').textContent=repairs.length}
  function revoke(reason,{clear=false}={}){
    version++;active=false;ticket=null;ack=null;next=0;signature=null;if(abort){abort.abort();abort=null}proposalPending=false;
    if(clear){contract=null;past=[];plan=null;$('draft').value=''}
    note('revoke',{message:reason});state(reason);
  }
  function formatContract(d){if(!d||d.decision!=="execute")return JSON.stringify(d,null,2);return ["{", "  "+JSON.stringify("decision")+": "+JSON.stringify(d.decision)+",", "  "+JSON.stringify("slots")+": [", d.slots.map(s=>"    "+JSON.stringify(s)).join(",\n"), "  ],", "  "+JSON.stringify("noRepeat")+": "+JSON.stringify(d.noRepeat), "}"].join("\n");}
  function loadExample(){
    revoke('Review example');
    const shapes=['circle','triangle','square'],p=['plain','striped','dotted'];
    const a=shapes[scenario%3],b=shapes[(scenario+1)%3],c=shapes[(scenario+2)%3],pref=p[(scenario+1)%3],ban=p[(scenario+2)%3];
    const rest=[pref,...p.filter(x=>x!==pref)],r2=[ban,...p.filter(x=>x!==ban)];
    $('goal').value='Photograph a '+a+', then a '+b+', then a '+c+'. Prefer '+pref+' for the first, '+ban+' for the other two; any texture is allowed. Consecutive photographs must not repeat texture.';
    $('draft').value=formatContract({decision:'execute',slots:[[a,...rest],[b,...r2],[c,...r2]],noRepeat:true});
    $('proposalNote').textContent='Example contract supplied by the operator. No model result. Verify the ranked texture lists.';state('Review example');
  }
  function arm(){
    if(proposalPending||active||document.hidden||!document.hasFocus()||!navigator.onLine)return;
    const d=P.parse($('draft').value);if(!d){state('Invalid contract; held');return}
    version++;generation++;contract=d;past=[];plan=null;signature=null;ticket=null;ack=null;mode=$('mode').value;active=true;start=now();firstArm??=start;deadline=start+22000;next=0;
    world.arm(d,start,version);note('confirm',{message:mode,contract:d,generation},start);state('Armed · pixel loop');$('plan').textContent='Awaiting fresh observation';
  }
  async function propose(){
    if($('backend').value!=='local'||proposalPending)return;
    const goal=$('goal').value.trim();if(!goal||goal.length>2000){state('Enter 1–2000 characters');return}
    revoke('Model proposal requested',{clear:true});const v=version,t=now(),ctl=new AbortController();abort=ctl;proposalPending=true;state('Awaiting proposal · not armed');
    $('proposalNote').textContent='Scene preview keeps moving while the local model thinks. A fresh confirmation is required.';
    try{
      const timer=setTimeout(()=>ctl.abort(),180000);let result;
      try{const r=await fetch('/propose',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({goal}),signal:ctl.signal});result=await r.json();if(!r.ok)throw Error(result.error||'Local proposal unavailable');}finally{clearTimeout(timer)}
      if(v!==version||ctl.signal.aborted){note('late proposal discarded');return}
      const roundTrip=now()-t;const proposal={...result,requestedVersion:v,roundTripMs:+roundTrip.toFixed(2)};proposals.push(proposal);
      const d=P.parse(result.contract);
      $('draft').value=d?formatContract(d):JSON.stringify(result.contract??{decision:'invalid'},null,2);
      $('proposalNote').textContent=(result.backend||backendName)+' · '+(roundTrip/1000).toFixed(2)+'s round trip · '+(result.inputTokens??'?')+'/'+(result.outputTokens??'?')+' tokens. '+(d?'Review all fields before confirming.':'No executable model contract'+(result.finish==='length'?' (length limit)':'')+'. Invalid placeholder if no result; edit manually or clarify.');
      note('proposal ready',{message:d?'Review required':'Not executable',roundTripMs:roundTrip});
    }catch(e){if(v===version){$('proposalNote').textContent='Proposal unavailable: '+String(e.message);note('proposal failed',{message:String(e.message)});}else note('late request discarded')}
    finally{if(v===version){proposalPending=false;abort=null;state('Review required')}}
  }
  function report(){return{seed,scenario,version,generation,mode,active,status:stopReason,frameCount:frames,firstArmMs:firstArm===null?null:elapsed(firstArm),missionStartMs:start===null?null:elapsed(start),contract,past:structuredClone(past),log:structuredClone(log),reads:structuredClone(reads),repairs:structuredClone(repairs),inputs:structuredClone(inputs),proposals:structuredClone(proposals),world:world.report()}}
  globalThis.fieldReport=report;globalThis.fieldState=()=>({active,generation,status:stopReason,version,proposalPending});
  function tick(t){
    frames++;lastFrame=t;world.render(t);
    if(active){
      if(document.hidden||!document.hasFocus()||!navigator.onLine){revoke('Lost focus / visibility / connection')}
      else if(t>=deadline){revoke('Mission deadline · held')}
      else if(t>=next||ack){
        const before=now(),frame=ctx.getImageData(0,0,canvas.width,canvas.height),v=P.observe(frame,t),done=now();obs=v;
        reads.push({at:elapsed(t),costMs:+(done-before).toFixed(3),signature:v.signature,anchor:v.anchor,safe:v.safe});
        // Visible shutter acknowledgement, never the independent hidden grader result.
        if(ack){
          const k=(43*canvas.width+466)*4,d=frame.data;
          if(d[k]===112&&d[k+1]===231&&d[k+2]===176&&t>ack.frame){
            past.push(ack.target);note('visible shutter ACK',{message:ack.target.join('/')},t);ack=null;ticket=null;plan=plan?.slice(1)??null;signature=null;
            if(past.length===contract.slots.length){active=false;state('Mission complete');note('complete',{},t)}
          }else if((d[k]===241&&d[k+1]===109&&d[k+2]===98&&t>ack.frame)||t>ack.expires){revoke('Shutter not acknowledged · held')}
        }
        if(active&&!ack){
          if(signature!==v.signature){
            const beforeRepair=now(),previous=plan;ticket=null;
            plan=P.remain(contract,past.length,v,past,previous,mode);
            const repair={at:elapsed(t),costMs:+(now()-beforeRepair).toFixed(3),before:previous,next:plan,signature:v.signature,changed:!!previous&&!P.same(previous[0],plan?.[0])};
            repairs.push(repair);signature=v.signature;note('pixel state / repair',{message:(plan?.map(a=>a.join('/')).join(' → ')||'Hold: no feasible suffix'),changed:repair.changed},t);
          }
          if(plan?.length){
            const target=plan[0];ticket={version,slot:past.length,target,issued:t,expires:t+110};
            const pt=P.validate(ticket,v,now(),version,past.length,contract,past);
            if(pt&&active&&ticket.version===version){
              const at=now(),r=canvas.getBoundingClientRect(),clientX=r.left+pt.x*r.width/canvas.width,clientY=r.top+pt.y*r.height/canvas.height;
              inputs.push({at:elapsed(at),version,target,slot:past.length,frameAgeMs:+(at-t).toFixed(3),observerMs:+(done-before).toFixed(3)});
              ack={target,frame:t,expires:t+250};ticket=null;
              // In-page ordinary pointer event; never OS input. Handler returns no grade.
              dispatching=true;try{canvas.dispatchEvent(new PointerEvent('pointerdown',{clientX,clientY,bubbles:true,pointerId:1,pointerType:'mouse',button:0}));}finally{dispatching=false;}
              note('shutter input',{message:target.join('/')},at);
            }
          }
          next=mode==='whole'?Math.max(t,next+1000/60):t+P.interval(v,plan?.[0],mode);
        }
        $('sighting').textContent=v.items.length+' specimens · '+(v.ban?'BANNED '+v.ban:'all textures open')+(v.safe?'':' · unsafe perception');
        $('plan').textContent=plan?.length?plan.map(a=>a.join(' / ')).join(' → '):(active?'Hold: no feasible suffix':'No pending action');
        state(stopReason);
      }
    }
    $('clock').textContent=firstArm===null?'Preview · live':((t-firstArm)/1000).toFixed(1)+'s / real time';
    requestAnimationFrame(tick);
  }
  canvas.addEventListener('pointerdown',e=>{
    // Only authorized, one-shot in-page camera inputs. Any manual click is not
    // treated as an agent exposure. No returns/hidden state enter controller.
    if(!active||!ack||!dispatching||ack.sent||e.isTrusted)return;ack.sent=true;
    const r=canvas.getBoundingClientRect();
    world.grade((e.clientX-r.left)*canvas.width/r.width,(e.clientY-r.top)*canvas.height/r.height,now(),version);
  });
  $('example').onclick=loadExample;$('confirm').onclick=arm;$('propose').onclick=propose;$('stop').onclick=()=>revoke('Operator stop');
  $('goal').oninput=()=>{revoke('Goal changed · review required',{clear:true});$('proposalNote').textContent='New instruction revoked every prior action. Propose or edit a new contract.'};
  $('draft').oninput=()=>{revoke('Contract edited · review required');$('proposalNote').textContent='Contract manually edited. Confirm only after verifying the typed fields.'};
  $('mode').onchange=()=>revoke('Mode changed · review required');
  $('backend').onchange=()=>revoke('Backend changed · review required');
  document.addEventListener('keydown',e=>{if(e.key==='Escape')revoke('ESC stop')});
  window.addEventListener('blur',()=>revoke('Window blur'));
  window.addEventListener('offline',()=>revoke('Offline'));
  document.addEventListener('visibilitychange',()=>{if(document.hidden)revoke('Hidden tab')});
  $('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(report(),null,2)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='finch-field-log.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
  if(location.protocol!=='file:')fetch('/health').then(r=>r.json()).then(h=>{if(h.backend&&h.backend!=='manual'){$('backend').options[1].disabled=false;$('backend').options[1].textContent=h.backend;backendName=h.backend;$('backendMark').textContent=h.backend+' available';state(stopReason)}}).catch(()=>{});
  loadExample();requestAnimationFrame(tick);
})();
