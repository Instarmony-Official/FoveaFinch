// Typed contract + pure RGBA observer + bounded pixel-derived click decisions.
// No field renderer, schedule, DOM, hidden actor state, grader or model is imported.
globalThis.FieldPolicy=(()=>{
 const SHAPES=['circle','triangle','square'],TEXTURES=['plain','striped','dotted'];
 const same=(a,b)=>!!a&&!!b&&a[0]===b[0]&&a[1]===b[1];
 function all(contract,start,v,past){
   let out=[[]];for(let i=start;i<contract.slots.length;i++){
     const [shape,...prefs]=contract.slots[i];let next=[];
     for(const prefix of out)for(const p of prefs){
       const last=prefix.at(-1)||past.at(-1);
       if((!v||(v.safe&&p!==v.ban&&v.items.some(a=>a.shape===shape&&a.pattern===p)))&&(!contract.noRepeat||!last||last[1]!==p))next.push([...prefix,[shape,p]]);
     }out=next;
   }return out;
 }
 function parse(text){
   try{
     const d=typeof text==='string'?JSON.parse(text):structuredClone(text);
     if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).sort().join()!=='decision,noRepeat,slots'||d.decision!=='execute'||typeof d.noRepeat!=='boolean'||!Array.isArray(d.slots)||!d.slots.length||d.slots.length>4)return null;
     for(const a of d.slots)if(!Array.isArray(a)||a.length<2||a.length>4||!SHAPES.includes(a[0])||a.slice(1).some(p=>!TEXTURES.includes(p))||new Set(a.slice(1)).size!==a.length-1)return null;
     if(!all(d,0,null,[]).length)return null;
     d.slots.forEach(Object.freeze);Object.freeze(d.slots);return Object.freeze(d);
   }catch{return null}
 }
 function observe(frame,at){
   const {width:w,height:h,data:d}=frame;
   let sum=0,n=0;const color=(x,y,r,g,b,t=0)=>{const k=(y*w+x)*4;return Math.abs(d[k]-r)+Math.abs(d[k+1]-g)+Math.abs(d[k+2]-b)<=t;};
   for(let x=0;x<w;x++)if(color(x,3,213,184,103)){sum+=x;n++}
   let anchor=n===41?sum/n:null,safe=anchor!==null,bans=[];
   for(let i=0;i<3;i++){
     let x=9+i*99;
     if(color(x,11,241,109,98))bans.push(TEXTURES[i]);
     else if(!color(x,11,76,105,99))safe=false;
   }
   if(bans.length>1)safe=false;
   let items=[];
   // The 9 separated lanes are part of the visible gallery layout, NOT identity labels.
   // Find each silhouette's bounding box; identify shape by upper/lower widths.
   // Recognise the drawn texture from pigment runs across its interior.
   for(let j=0;j<9;j++){
     const cy=56+54*j+27;let minx=w,maxx=-1,miny=h,maxy=-1;
     const mark=(x,y)=>color(x,y,214,226,219,14);
     for(let y=cy-19;y<=cy+19;y+=2)for(let x=6;x<w-6;x+=2)if(mark(x,y)){minx=Math.min(minx,x);maxx=Math.max(maxx,x);miny=Math.min(miny,y);maxy=Math.max(maxy,y)}
     if(maxx-minx<25||maxy-miny<26)continue;
     const cx=(minx+maxx)/2,mid=cy;
     const width=y=>{let lo=w,hi=-1;for(let x=minx-2;x<=maxx+2;x++)if(mark(x,y)){lo=Math.min(lo,x);hi=Math.max(hi,x)}return hi<lo?0:hi-lo+1;};
     const top=width(mid-10),bottom=width(mid+10),span=maxx-minx+1;
     let shape=top<bottom*.65?'triangle':(top>span*.86&&bottom>span*.86?'square':'circle');
     let ink=0,longest=0;for(let x=Math.round(cx)-8;x<=Math.round(cx)+8;x++){let run=0;for(let y=mid-4;y<=mid+10;y++){
       if(color(x,y,87,104,98,18)){ink++;run++;longest=Math.max(run,longest)}else run=0;
     }}
     const pattern=longest>=8?'striped':ink>=5?'dotted':'plain';
     items.push({shape,pattern,x:cx,y:cy});
   }
   // Duplicate classified identities are ambiguous; fail closed.
   const keys=items.map(a=>a.shape+'/'+a.pattern).sort();if(new Set(keys).size!==keys.length)safe=false;
   return{at,anchor,ban:bans[0]??null,safe,items,signature:JSON.stringify([safe,bans,keys])};
 }
 function remain(contract,start,v,past,old,mode){
   const opts=all(contract,start,v,past);if(!opts.length)return null;
   if(mode==='whole')return opts[0];
   // Minimise the number of changed future slots without abandoning global feasibility.
   let best=opts[0],cost=Infinity;for(const a of opts){let k=0;for(let i=0;i<a.length;i++)if(!same(a[i],old?.[i]))k++;if(k<cost){best=a;cost=k;}}
   return best;
 }
 function validate(ticket,v,now,version,index,contract,past){
   if(!ticket||ticket.version!==version||ticket.slot!==index||now>=ticket.expires||now-v.at>34||!v.safe||v.anchor===null)return null;
   const target=ticket.target,slot=contract.slots[index];if(!slot||slot[0]!==target[0]||!slot.slice(1).includes(target[1])||v.ban===target[1]||(contract.noRepeat&&past.at(-1)?.[1]===target[1]))return null;
   const a=v.items.find(x=>x.shape===target[0]&&x.pattern===target[1]);if(!a||Math.abs(a.x-v.anchor)>14)return null;
   return{x:a.x,y:a.y};
 }
 function interval(v,target,mode){
   if(mode==='whole')return 1000/60;if(!target||!v.safe||v.anchor===null)return 0;
   const a=v.items.find(x=>x.shape===target[0]&&x.pattern===target[1]);if(!a)return 0;
   // A conservative pixel-motion bound and a hard 67ms cap. A sudden gate shift
   // may violate the prior; only a fresh observation can authorize an input.
   return Math.max(0,Math.min(67,(Math.abs(a.x-v.anchor)-34)/.42));
 }
 return{parse,observe,remain,validate,interval,same};
})();
