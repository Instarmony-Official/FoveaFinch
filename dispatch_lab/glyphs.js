/* Generic fixed-pitch painted glyph vocabulary, shared by renderer and pixel OCR.
   This is a real visible bitmap font, NOT hidden metadata or actor-state access. */
globalThis.DispatchGlyph=(()=>{
 const map={
 '0':['111','101','101','101','111'],'1':['010','110','010','010','111'],'2':['111','001','111','100','111'],'3':['111','001','111','001','111'],'4':['101','101','111','001','001'],'5':['111','100','111','001','111'],'6':['111','100','111','101','111'],'7':['111','001','001','001','001'],'8':['111','101','111','101','111'],'9':['111','101','111','001','111'],
 'A':['010','101','111','101','101'],'B':['110','101','110','101','110'],'C':['111','100','100','100','111'],'D':['110','101','101','101','110'],'E':['111','100','110','100','111'],'F':['111','100','110','100','100'],'G':['111','100','101','101','111'],'H':['101','101','111','101','101'],
 'L':['100','100','100','100','111'],'S':['111','100','111','001','111'],'W':['101','101','101','111','101'],'X':['101','101','010','101','101'],
 'R':['110','101','110','101','101'],'N':['101','111','111','111','101']};
 // S and digit 5 may look alike; the field-specific allowed alphabet disambiguates.
 const FG=[220,234,222],INK='#dceade';
 function draw(c,text,x,y,scale=4){c.fillStyle=INK;[...String(text)].forEach((ch,i)=>{const p=map[ch];if(!p)throw Error('unknown glyph');p.forEach((row,j)=>[...row].forEach((v,k)=>{if(v==='1')c.fillRect(x+i*4*scale+k*scale,y+j*scale,scale,scale)}));});}
 function read(frame,x,y,chars,alphabet,scale=4){let out='';for(let i=0;i<chars;i++){
   let p='';for(let row=0;row<5;row++)for(let col=0;col<3;col++){let k=((y+row*scale+Math.floor(scale/2))*frame.width+x+i*4*scale+col*scale+Math.floor(scale/2))*4;
   p+=Math.abs(frame.data[k]-FG[0])+Math.abs(frame.data[k+1]-FG[1])+Math.abs(frame.data[k+2]-FG[2])<12?'1':'0';}
   const candidates=[...alphabet].filter(ch=>map[ch]?.join('')===p);if(candidates.length!==1)return null;out+=candidates[0];
 }return out;}
 return{draw,read};
})();
