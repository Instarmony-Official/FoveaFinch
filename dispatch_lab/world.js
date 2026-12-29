/* Private local world; only its rendered pixels and ordinary canvas inputs cross the policy boundary. */
globalThis.DispatchWorld=(canvas,fixture=null,seed=91)=>{
 const C=canvas.getContext('2d',{willReadFrequently:true}),G=DispatchGlyph,W=640,H=496;
 canvas.width=W;canvas.height=H;
 const example={
  energy:10,cards:[
  {id:'A',category:'leaf',cost:2,value:6},{id:'B',category:'star',cost:4,value:10},
  {id:'C',category:'water',cost:1,value:3},{id:'D',category:'leaf',cost:3,value:9},
  {id:'E',category:'water',cost:2,value:7},{id:'F',category:'star',cost:3,value:8},
  {id:'G',category:'leaf',cost:1,value:2},{id:'H',category:'star',cost:2,value:6}],
  events:[{kind:'withdraw',id:'B'},{kind:'price',id:'E',delta:1}]};
 const source=structuredClone(fixture||example),cards=source.cards.map(a=>({...a,status:'A'}));
 let rng=seed>>>0;function rand(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296;}
 for(let i=cards.length-1;i>0;i--){let j=Math.floor(rand()*(i+1));[cards[i],cards[j]]=[cards[j],cards[i]];}
 const categories={leaf:['L','#7cbd9e'],star:['S','#dfbe73'],water:['W','#84b9df']};
 let energy=source.energy,score=0,epoch=null,first=null,readyAt=0,drawAt=0,history=[],events=[],applied=new Set(),flash=null;
 function xy(i){return{x:10+(i%4)*157,y:88+Math.floor(i/4)*199}}
 function start(t){if(epoch===null){epoch=t;readyAt=t;}}
 function render(t){
  drawAt=t;
  if(first!==null)for(const [i,e] of source.events.entries()){
   const trigger=first+(e.kind==='withdraw'?0:400);
   if(t>=trigger&&!applied.has(i)){
    applied.add(i);const a=cards.find(q=>q.id===e.id);let effect=false,previous=a?.cost;
    if(a&&a.status==='A'){if(e.kind==='withdraw'){a.status='X';effect=true;}else if(e.kind==='price'){a.cost+=e.delta;effect=true;}}
    events.push({kind:e.kind,id:e.id,at:t-epoch,applied:effect,oldCost:previous,newCost:a?.cost});
   }
  }
  const ready=epoch===null||t>=readyAt;
  C.fillStyle='#142122';C.fillRect(0,0,W,H);
  C.fillStyle='#1b3432';C.fillRect(9,8,622,65);
  C.fillStyle='#9fb7ae';C.font='bold 10px system-ui';
  C.fillText('ENERGY LEFT',24,23);G.draw(C,String(energy).padStart(2,'0'),24,30,5);
  C.fillText('VALUE EARNED',154,23);G.draw(C,String(score).padStart(2,'0'),154,30,5);
  C.fillText('FIELD STATUS',312,23);G.draw(C,ready?'R':'N',312,30,5);
  C.fillStyle=ready?'#7adab0':'#f2a072';C.fillRect(337,35,11,11);
  C.fillStyle='#cbd9d1';C.font='14px system-ui';C.fillText(ready?'Ready to work':'Cooling down',356,46);
  C.font='10px system-ui';C.fillStyle='#a9bdb4';C.fillText('VISIBLE LEDGER',514,23);
  for(let i=0;i<cards.length;i++){
   const a=cards[i],{x,y}=xy(i),cat=categories[a.category];let gone=a.status==='X',done=a.status==='D';
   C.fillStyle=done?'#233833':gone?'#282d2c':'#223735';C.fillRect(x,y,150,191);
   C.strokeStyle=gone?'#b47165':done?'#628478':'#48635b';C.strokeRect(x+.5,y+.5,149,190);
   C.fillStyle=cat[1];C.fillRect(x+1,y+1,148,4);
   G.draw(C,a.id,x+12,y+15,6);G.draw(C,cat[0],x+53,y+18,4);
   C.font='12px system-ui';C.fillStyle=cat[1];C.fillText(a.category.toUpperCase(),x+72,y+33);
   C.fillStyle='#91aaa0';C.font='bold 9px system-ui';C.fillText('COST',x+12,y+61);C.fillText('VALUE',x+82,y+61);
   G.draw(C,String(a.cost).padStart(2,'0'),x+12,y+68,4);G.draw(C,String(a.value).padStart(2,'0'),x+82,y+68,4);
   C.fillStyle='#91aaa0';C.font='bold 9px system-ui';C.fillText('STATUS',x+12,y+112);G.draw(C,a.status,x+12,y+121,4);
   C.font='11px system-ui';C.fillStyle=gone?'#f1a092':done?'#8fdbb2':'#a7bfb5';C.fillText(gone?'WITHDRAWN':done?'COMPLETED':'AVAILABLE',x+34,y+136);
   C.fillStyle=gone||done?'#2a3936':ready?'#d9c477':'#46534b';C.fillRect(x+10,y+153,130,27);C.font='bold 11px system-ui';C.fillStyle=gone||done?'#91a59c':'#172623';C.fillText(done?'RECORDED':gone?'UNAVAILABLE':'WORK  →',x+27,y+171);
   if(flash?.id===a.id&&t-flash.at<350){C.strokeStyle='#f3dc87';C.lineWidth=3;C.strokeRect(x+2,y+2,146,187);C.lineWidth=1;}
  }
  C.fillStyle='#93aca2';C.font='10px system-ui';C.fillText('L = LEAF    S = STAR    W = WATER    /    A = AVAILABLE    D = DONE    X = WITHDRAWN',12,488);
 }
 function click(x,y,t,version){
  const index=cards.findIndex((a,i)=>{const p=xy(i);return x>=p.x+10&&x<=p.x+140&&y>=p.y+153&&y<=p.y+180;});
  const a=cards[index],before=energy,eligibleAt=readyAt;
  const physical=!!(epoch!==null&&a&&a.status==='A'&&t>=readyAt&&energy>=a.cost);
  const hit={id:a?.id??null,category:a?.category??null,cost:a?.cost??null,value:a?.value??null,physical,energyBefore:before,at:t-(epoch??t),readyToInputMs:Math.max(0,t-eligibleAt),frameAgeMs:t-drawAt,version};
  if(physical){a.status='D';energy-=a.cost;score+=a.value;first??=t;readyAt=t+700;flash={id:a.id,at:t};}
  hit.energyAfter=energy;history.push(hit);
 }
 return{start,render,click,report:()=>({energy,value:score,shots:structuredClone(history),events:structuredClone(events),initialEnergy:source.energy})};
};
