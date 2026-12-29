/* ImageData observer, contract parser, finite resource-scheduling skill and common verifier. */
globalThis.DispatchPolicy=(()=>{
 const G=DispatchGlyph,IDS='ABCDEFGH',CATS=['leaf','star','water'],OBJECTIVES=['max_value','min_energy'];
 function parse(raw){
  try{
   const d=typeof raw==='string'?JSON.parse(raw):structuredClone(raw);
   if(!d||Object.keys(d).sort().join()!=='before,categories,count,decision,objective,required,reserve'||d.decision!=='execute'||!Number.isInteger(d.count)||d.count<1||d.count>3||!Number.isInteger(d.reserve)||d.reserve<0||d.reserve>4||!OBJECTIVES.includes(d.objective))return null;
   if(!Array.isArray(d.categories)||!d.categories.length||d.categories.some(x=>!CATS.includes(x))||new Set(d.categories).size!==d.categories.length)return null;
   if(!Array.isArray(d.required)||d.required.length>d.count||d.required.some(x=>typeof x!=='string'||x.length!==1||!IDS.includes(x))||new Set(d.required).size!==d.required.length)return null;
   if(!Array.isArray(d.before)||d.before.some(x=>!Array.isArray(x)||x.length!==2||x[0]===x[1]||x.some(id=>!d.required.includes(id)))||new Set(d.before.map(x=>x.join(''))).size!==d.before.length)return null;
   const rem=new Set(d.required);while(rem.size){const free=[...rem].filter(x=>!d.before.some(([a,b])=>b===x&&rem.has(a)));if(!free.length)return null;free.forEach(x=>rem.delete(x));}
   d.categories=Object.freeze(d.categories);d.required=Object.freeze(d.required);d.before.forEach(Object.freeze);d.before=Object.freeze(d.before);return Object.freeze(d);
  }catch{return null}
 }
 function observe(frame,t){
  if(frame.width!==640||frame.height!==496)return {safe:false,at:t,signature:'invalid'};
  const num=(x,y,scale=4)=>{const s=G.read(frame,x,y,2,'0123456789',scale);return s===null?null:Number(s)};
  const energy=num(24,30,5),value=num(154,30,5),ready=G.read(frame,312,30,1,'RN',5);
  let safe=energy!==null&&energy>=0&&energy<=11&&value!==null&&ready!==null,items=[];
  for(let i=0;i<8;i++){
   const x=10+(i%4)*157,y=88+Math.floor(i/4)*199;
   const id=G.read(frame,x+12,y+15,1,IDS,6),cat=G.read(frame,x+53,y+18,1,'LSW',4),cost=num(x+12,y+68),reward=num(x+82,y+68),status=G.read(frame,x+12,y+121,1,'ADX',4);
   if(!id||!cat||!status||cost===null||cost<1||cost>5||reward===null||reward<1||reward>12){safe=false;continue}
   items.push({id,category:{L:'leaf',S:'star',W:'water'}[cat],cost,value:reward,status,point:{x:x+75,y:y+167}});
  }
  if(items.length!==8||new Set(items.map(a=>a.id)).size!==8)safe=false;
  const cards=items.map(({point,...a})=>a).sort((a,b)=>a.id.localeCompare(b.id));
  return{safe,at:t,energy,value,ready:ready==='R',items,signature:JSON.stringify([safe,energy,value,ready,cards])};
 }
 function visible(v){return {safe:v.safe,ready:v.ready,energy:v.energy,value:v.value,cards:(v.items||[]).map(({point,...x})=>x).sort((a,b)=>a.id.localeCompare(b.id))}}
 function schedules(c,v,past){
   if(!c||!v.safe||!Array.isArray(past)||past.length>c.count||v.energy<c.reserve||new Set(past).size!==past.length)return [];
   const done=v.items.filter(a=>a.status==='D');
   if(done.length!==past.length||done.some(a=>!past.includes(a.id)||!c.categories.includes(a.category)))return [];
   const need=c.count-past.length,available=v.items.filter(a=>a.status==='A'&&c.categories.includes(a.category));
   const out=[];
   function visit(seq,energy,val){
    if(seq.length===need){
      const completed=[...past,...seq.map(a=>a.id)];
      if(c.required.some(id=>!completed.includes(id))||c.before.some(([a,b])=>completed.indexOf(a)>=completed.indexOf(b)))return;
      out.push({ids:seq.map(a=>a.id),cost:energy,value:val});return;
    }
    for(const a of available)if(!seq.includes(a)&&v.energy-energy-a.cost>=c.reserve)visit([...seq,a],energy+a.cost,val+a.value);
   }visit([],0,0);
   return out.sort((a,b)=>(c.objective==='max_value'?b.value-a.value:a.cost-b.cost)||a.ids.join('').localeCompare(b.ids.join('')));
 }
 function verify(c,v,past,ticket,version,now){
   if(!ticket||ticket.version!==version||ticket.expires<=now||ticket.signature!==v.signature||!v.safe||!v.ready||now-v.at>34||past.length>=c.count)return null;
   if(!schedules(c,v,past).some(s=>s.ids[0]===ticket.id))return null;
   return v.items.find(a=>a.id===ticket.id&&a.status==='A')?.point??null;
 }
 return{parse,observe,visible,schedules,verify};
})();
