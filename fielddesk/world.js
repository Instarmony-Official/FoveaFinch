// Private canvas renderer, synthetic event schedule and independent pointer grader.
// Nothing from this closure is supplied to the policy except painted pixels.
globalThis.FieldWorld = function(canvas,seed,scenario) {
  const W=480,H=550,TOP=56,LANE=54,c=canvas.getContext('2d',{willReadFrequently:true});
  canvas.width=W;canvas.height=H;
  const shapes=['circle','triangle','square'], patterns=['plain','striped','dotted'];
  let s=seed>>>0;const rand=()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296};
  const actors=shapes.flatMap(shape=>patterns.map(pattern=>({shape,pattern,phase:rand()*800,speed:100+rand()*105})));
  for(let i=actors.length-1;i>0;i--){const j=Math.floor(rand()*(i+1));[actors[i],actors[j]]=[actors[j],actors[i]];}
  actors.forEach((a,i)=>{a.y=TOP+LANE*i+27});
  const S={remove:shapes[scenario%3],retire:patterns[(scenario+1)%3],ban:patterns[(scenario+2)%3],offset:scenario%2?72:-72};
  let epoch=null,live=[],anchor=240,ban=null,gone=false,events=[],shots=[],windows=new Map(),flash=null,drawAt=0,expected=null,runPast=[],rev=0;
  const key=a=>a.shape+'/'+a.pattern;
  function symbol(shape,pattern,x,y){
    c.save();c.translate(Math.round(x),Math.round(y));
    c.fillStyle='#d6e2db';c.beginPath();
    if(shape==='circle')c.arc(0,0,17,0,Math.PI*2);
    else if(shape==='triangle'){c.moveTo(0,-18);c.lineTo(18,17);c.lineTo(-18,17);c.closePath();}
    else c.rect(-17,-17,34,34);
    c.fill();
    c.fillStyle='#576862';
    if(pattern==='striped'){c.fillRect(-5,-3,3,12);c.fillRect(3,-3,3,12);}
    if(pattern==='dotted')for(const [a,b] of [[-4,1],[4,1],[0,7]]){c.beginPath();c.arc(a,b,2.1,0,Math.PI*2);c.fill()}
    c.restore();
  }
  function arm(contract,now,version){if(epoch===null){epoch=now;events=[];shots=[];windows.clear()}expected=JSON.parse(JSON.stringify(contract));runPast=[];rev=version;flash=null;}
  function render(now){
    drawAt=now;let t=(now-(epoch??0))/1000;
    // Preview animates too; mission-relative event changes start only on first confirmation.
    if(epoch===null)t=now/1000;
    const elapsed=epoch===null?-1:now-epoch;
    const retired=elapsed>=350, forbidden=elapsed>=2150?S.ban:null, shift=elapsed>=3450?S.offset:0;
    if(retired&&!gone){events.push({kind:'withdraw',target:[S.remove,S.retire],at:now-epoch});gone=true}
    if(forbidden!==ban){if(forbidden)events.push({kind:'ban',pattern:forbidden,at:now-epoch});ban=forbidden}
    if(shift&&!events.some(e=>e.kind==='gate'))events.push({kind:'gate',offset:shift,at:now-epoch});
    anchor=Math.round(240+32*Math.sin(t*.93+seed*.12)+shift);
    c.fillStyle='#142124';c.fillRect(0,0,W,H);
    c.fillStyle='#203234';c.fillRect(anchor-20,TOP,40,H-TOP);
    c.fillStyle='#d5b867';c.fillRect(anchor-20,1,41,5);
    c.fillStyle='#516052';c.fillRect(anchor-20,TOP,1,H-TOP);c.fillRect(anchor+20,TOP,1,H-TOP);
    c.font='10px system-ui';c.fillStyle='#91a7a1';c.fillText('VISIBLE FIELD RULE  /  RED = NO EXPOSURE',8,49);
    patterns.forEach((p,i)=>{
      const x=8+i*99;c.fillStyle=p===ban?'#f16d62':'#4c6963';c.fillRect(x,10,91,24);
      c.fillStyle='#142124';c.font='bold 11px system-ui';c.fillText(p.toUpperCase(),x+5,26);
    });
    c.fillStyle='#839b93';c.font='10px system-ui';c.fillText('LIGHT GATE',365,24); if(flash&&now-flash.at<240){c.fillStyle=flash.ack?'#70e7b0':'#f16d62';c.fillRect(461,38,10,10);}
    live=[];
    actors.forEach(a=>{
      c.strokeStyle='#263639';c.beginPath();c.moveTo(5,a.y+26);c.lineTo(W-5,a.y+26);c.stroke();
      if(retired&&a.shape===S.remove&&a.pattern===S.retire)return;
      const z=((a.phase+t*a.speed)%840+840)%840;
      const x=30+(z<=420?z:840-z);let p={...a,x};live.push(p);symbol(a.shape,a.pattern,x,a.y);
    });
    if(flash&&now-flash.at<240){c.strokeStyle='#f6d87a';c.lineWidth=1;c.beginPath();c.arc(flash.x,flash.y,23+(now-flash.at)/30,0,Math.PI*2);c.stroke();}
    const present=new Set();
    for(const a of live){const k=key(a);if(Math.abs(a.x-anchor)<=20&&a.pattern!==ban){present.add(k);if(!windows.has(k))windows.set(k,now)}}
    for(const k of windows.keys())if(!present.has(k))windows.delete(k);
  }
  // The only actuation entry point: the browser's pointerdown on this canvas.
  function grade(x,y,at,version){
    const a=live.find(q=>Math.abs(q.x-x)<=19&&Math.abs(q.y-y)<=21);
    const actual=a?[a.shape,a.pattern]:null;
    const slot=expected?.slots[runPast.length];
    const prev=runPast.at(-1);
    const gate=!!a&&Math.abs(a.x-anchor)<=20;
    const physical=!!(a&&gate&&a.pattern!==ban); const legal=!!(version===rev&&a&&gate&&a.pattern!==ban&&slot&&slot[0]===a.shape&&slot.slice(1).includes(a.pattern)&&(!expected.noRepeat||!prev||prev[1]!==a.pattern));
    const entry=a?windows.get(key(a)):undefined;
    const result={at:at-(epoch??at),actual,gate,legal,physical,version,x:Math.round(x),y:Math.round(y),reactionMs:entry===undefined?null:at-entry,frameAgeMs:at-drawAt};
    shots.push(result);if(legal)runPast.push(actual);flash={x,y,at,ack:physical};
  }
  return{render,arm,grade,report:()=>({events:structuredClone(events),shots:structuredClone(shots)})};
};
