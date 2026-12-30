(() => {
"use strict";
const token=location.hash.slice(1), E=id=>document.getElementById(id);
let state=null, selected=new Set(), frameId=-1, frameURL=null, fetchingFrame=false, first=true, timer=null, origin='manual_supplied',polling=false,lastEligibilityKey=null,lastHistoryKey=null;
const headers={"X-FF-Session":token};
function msg(t,bad=false){E("notice").textContent=t;E("notice").classList.toggle("bad",bad)}
function desc(o){if(!o)return "Operation"; switch(o.op){case "rename":return 'Rename '+o.sourceLabel+' → '+o.newLabel;case "addEdge":return 'Attach '+o.sourceLabel+' → '+o.targetLabel;case "removeEdge":return 'Remove '+o.sourceLabel+' → '+o.targetLabel;case "fill":return 'Fill '+o.sourceLabel+' '+o.color;case "bold":return 'Set bold '+o.sourceLabel;case "move":return 'Move '+o.sourceLabel+' → '+o.targetDocumentCenter.join(', ');default:return o.op;}}
function canonical(x){return JSON.stringify(x,Object.keys(x).sort())}
async function act(action,extra={},message="Request accepted."){
 try {const r=await fetch('/api/action',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({action,...extra})});const o=await r.json();if(!r.ok)throw Error(o.error||"Local request failed");msg(message);await refresh();return o.result;}catch(e){msg(e.message,true);return null;}
}
async function refresh(){
 if(polling)return;polling=true;
 try{const r=await fetch('/api/state',{headers,cache:'no-store'});if(!r.ok)throw Error('Local session unavailable or expired');state=await r.json();render();}catch(e){msg(e.message,true)}finally{polling=false}
}
function render(){
 const s=state;if(!s)return;
 if(first){E('goal').value=s.goal;if(s.proposal){E('draft').value=JSON.stringify(s.proposal.operations,null,2);origin=s.proposal.origin==='fixture_supplied'?'fixture_supplied':'manual_supplied'}first=false}
 E('mode').textContent=s.modelMode==='offline_manual'?'OFFLINE · FIXTURE / MANUAL':'OPT-IN · MODEL PROPOSALS';
 E('connection').textContent=s.status==='ready'?'Local isolated editor · connected':s.status;
 E('version').textContent='v'+s.version;E('verified').textContent=s.verified+' / '+s.admissions;E('pending').textContent=s.pending.length+(s.checking&&s.checking.status==='checking'?1:0);E('calls').textContent=s.actualModelCalls;
 E('run-status').textContent=s.halted?'Halted':s.cancelled?'Cancelled':s.inflight?'Executing admitted macro':s.checking?'Checking current pixels':s.running?'Running':s.status==='ready'?'Paused / ready':s.status;
 E('physical').textContent='Shared desktop input: '+s.actualNativeSharedDesktopInput;
 E('framedata').textContent=s.frameId?'Actual frame #'+s.frameId+' · '+(s.scene?.visibleObjects?.length??'—')+' visible labels':'No actual screenshot yet';
 if(s.frameId&&s.frameId!==frameId&&!fetchingFrame){fetchingFrame=true;const target=s.frameId;fetch('/api/frame',{headers,cache:'no-store'}).then(r=>{if(!r.ok)throw Error();return r.blob()}).then(blob=>{const u=URL.createObjectURL(blob);if(frameURL)URL.revokeObjectURL(frameURL);frameURL=u;E('frame').dataset.loaded='no';E('frame').onload=()=>{E('frame').dataset.loaded='yes'};E('frame').src=u;E('frame').hidden=false;E('frame-wait').hidden=true;frameId=target}).catch(()=>{}).finally(()=>{fetchingFrame=false})}
 const ready=s.status==='ready'&&!s.halted,canRun=ready&&!s.cancelled&&(s.pending.length>0||!!s.checking||!!s.inflight);
 E('step').disabled=!canRun;E('run').disabled=!canRun;E('pause').disabled=!ready;E('cancel').disabled=s.status!=='ready';
 E('prepare').disabled=!ready||s.cancelled;E('authorize').disabled=!ready||s.cancelled||!s.proposal;E('revise').disabled=!ready;
 E('export').disabled=!ready||s.exportPending;E('download').disabled=!s.latestExport;
 E('demo-tools').hidden=!s.demo;E('ask-after-row').hidden=s.modelMode==='offline_manual';E('ask-model').disabled=!ready||s.cancelled||s.modelMode==='offline_manual'||!!s.modelPending||s.actualModelCalls>=s.modelCallCap||s.modelState==='model_disabled_until_restart';
 E('origin-note').textContent=s.modelMode==='offline_manual'?'Offline: actual typed operations are supplied by you or the demo fixture. No model calls. Free-text goal describes your authority; it does not generate a plan.':'Model mode: a real configured full Max model can propose a block only after you ask. Review and authorize it separately; requests may incur service fees.';
 let elig=[...s.pending];if(s.checking?.status==='checking'&&s.checking.version===s.version)elig.unshift(s.checking);
 const eligible=new Set(elig.map(t=>t.id));selected=new Set([...selected].filter(id=>eligible.has(id)));
 const eligibilityKey=elig.map(t=>t.id+':'+t.status+':'+selected.has(t.id)).join('|');if(lastEligibilityKey!==eligibilityKey){lastEligibilityKey=eligibilityKey;E('retention').replaceChildren();if(!elig.length){const e=document.createElement('div');e.className='muted';e.textContent='No eligible pending ticket.';E('retention').append(e)}
 for(const t of elig){const row=document.createElement('label');row.className='ticket';const box=document.createElement('input');box.type='checkbox';box.checked=selected.has(t.id);box.dataset.ticketId=t.id;box.addEventListener('change',()=>box.checked?selected.add(t.id):selected.delete(t.id));const text=document.createElement('div'),b=document.createElement('strong'),m=document.createElement('small');b.textContent=desc(t.operation);m.textContent=t.id+' · v'+t.version+' · '+t.status+(t.olderTicketId?' · retained from '+t.olderTicketId:'');text.append(b,m);row.append(box,text);E('retention').append(row)}}
 E('proposal').textContent=s.proposal?(s.proposal.origin+' · '+s.proposal.id+' · v'+s.proposal.version+'\n'+s.proposal.operations.map((o,i)=>(i+1)+'. '+desc(o)).join('\n')):'No current proposal.';
 const historyKey=s.recentTickets.map(t=>t.id+':'+t.status).join('|');if(historyKey!==lastHistoryKey){lastHistoryKey=historyKey;const scroll=E('history').scrollTop;E('history').replaceChildren();for(const t of [...s.recentTickets].reverse()){const row=document.createElement('div');row.className='row';const b=document.createElement('b'),tag=document.createElement('span');b.textContent=t.id+'  '+desc(t.operation);tag.className='tag '+t.status;const edit=s.recentEdits.find(x=>x.ticketId===t.id&&x.ok);tag.textContent=t.status+' v'+t.version+(edit?' · '+Math.round(edit.actualElapsedMs)+'ms':'');row.append(b,tag);E('history').append(row)}E('history').scrollTop=scroll}
 const revision=[...s.events].reverse().find(e=>['user_revision','user_cancel','user_cancel_halted'].includes(e.kind));E('recent-revision').textContent=revision?revision.kind.replaceAll('_',' ')+' · v'+revision.version+' · revoked '+(revision.invalidatedOldTicketIds?.length||0)+' · reticketed '+(revision.reticketedIds?.length||0)+(revision.alreadyAdmittedTicketMayComplete?' · admitted '+revision.alreadyAdmittedTicketMayComplete+' may finish':''):'';
 E('model-log').textContent=s.modelMode==='offline_manual'?'Offline: 0 model calls.':s.modelState.replaceAll('_',' ')+' · '+s.actualModelCalls+'/'+s.modelCallCap+' requests'+(s.modelPending?' · request for v'+s.modelPending.version+' · '+(s.modelPending.pendingAgeMs/1000).toFixed(1)+'s pending':'')+'\n'+s.actualModelHistory.map(c=>c.publicModel+' · '+c.finish+' · '+(c.elapsedMs==null?'':(c.elapsedMs/1000).toFixed(2)+' s')+' · '+(c.usage?.total_tokens??'unknown')+' reported tokens'+((c.verifiedActionRequestOverlap||[]).length?' · '+Math.round(c.verifiedActionRequestOverlap.reduce((n,x)=>n+x.actualOverlapMs,0))+'ms verified request overlap':'')).join('\n');
 E('export-status').textContent=s.latestExport?'Saved actual editable native artifact · '+s.latestExport.bytes+' bytes · SHA256 '+s.latestExport.sha256:s.exportPending?'Saving native artifact via visible UI…':'No native export yet.';
 if(s.error)msg(s.error,true);
 requestAnimationFrame(()=>{document.documentElement.dataset.overflow=document.documentElement.scrollWidth>innerWidth?'yes':'no'});
}
function goalMatches(){if(!state)return false;if(E('goal').value.trim()!==state.goal){msg('Goal text differs from the active version. Submit revision/new goal first.',true);return false}return true}
E('load-initial').onclick=()=>{if(!state?.demo)return;E('goal').value=state.demo.initial.userRequest;E('draft').value=JSON.stringify(state.demo.initial.operations.map(x=>x.operation),null,2);origin='fixture_supplied';msg('Fixture-supplied initial contract loaded. Review explicitly.')};
E('load-revision').onclick=()=>{if(!state?.demo)return;const r=state.demo.revision;E('goal').value=r.userRequest;const stable=new Set(r.retainedStableOperations.map(x=>canonical(x.operation)));selected=new Set([...state.pending,...(state.checking?[state.checking]:[])].filter(t=>stable.has(canonical(t.operation))).map(t=>t.id));E('draft').value=JSON.stringify(r.operations.filter(x=>!r.retainedStableOperationIds.includes(x.id)).map(x=>x.operation),null,2);origin='fixture_supplied';lastEligibilityKey=null;render();msg('Fixture correction loaded. Inspect the selected exact stable ticket, then submit revision.')};
E('draft').addEventListener('input',()=>origin='manual_supplied');
E('prepare').onclick=()=>{if(!goalMatches())return;try{const operations=JSON.parse(E('draft').value);act('prepare',{operations,version:state.version,origin},'Typed proposal ready for explicit review.')}catch(e){msg('Invalid JSON array in draft.',true)}};
E('authorize').onclick=()=>{if(state?.proposal)act('authorize',{proposalId:state.proposal.id,version:state.version},'Exact displayed plan authorized; choose Step or Run.')};
E('step').onclick=()=>act('step',{},'One currently authorized macro requested.');
E('run').onclick=()=>act('run',{},'Run current authorized queue.');
E('pause').onclick=()=>act('pause',{},'Paused: no new macro may be admitted.');
E('cancel').onclick=()=>{selected.clear();act('cancel',{},'Cancelled all not-yet-admitted operations. Any already admitted macro may finish or safely roll back.')};
E('revise').onclick=()=>act('revise',{goal:E('goal').value,retainIds:[...selected],version:state.version,runRetained:E('run-retained').checked,askModel:!E('ask-after-row').hidden&&E('ask-after').checked},'Submitted new version. Only explicitly selected old tickets can continue.')
E('ask-model').onclick=()=>{if(goalMatches())act('ask_model',{version:state.version},'Real model proposal requested. No action is authorized by a model reply.')};
E('end-session').onclick=()=>{if(confirm('End this isolated session? Save a native copy first if you want to keep the edited diagram.'))act('end_session',{},'Closing local session. No more edits.')};
E('export').onclick=()=>act('export',{},'Paused new macros; native save requested through actual editor.');
E('download').onclick=async()=>{try{const r=await fetch('/api/export',{headers});if(!r.ok)throw Error('No native export');const u=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=u;a.download=state.latestExport?.file||'diagram.drawio';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000)}catch(e){msg(e.message,true)}};
if(!token){msg('Open the private local session link printed by the launcher.',true);return}
refresh();timer=setInterval(refresh,450);window.addEventListener('pagehide',()=>{clearInterval(timer);if(frameURL)URL.revokeObjectURL(frameURL)});
})();
