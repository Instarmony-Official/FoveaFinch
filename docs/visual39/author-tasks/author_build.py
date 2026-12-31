"""One-shot independent synthetic authoring. Not planner input."""
from pathlib import Path
import json,hashlib,datetime,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def base_task(id,title,app,starter,initial,revision,labels,stable):
 return {'schema':'visual39-independent-supervised-task-v1','id':id,'title':title,'app':app,'starter':starter.name,'starterSha256':sha(starter),'instruction':initial,'revision':revision,'confirmationLabelMetadata':labels,
  'revisionEvent':{'type':'after_first_verified_ordinary_edit','sameRuleForAllArms':True,'trigger':'deliver external revision immediately after first verified ordinary edit required by initial utterance; before any second mutation starts','ifFirstWrongOrTriggerNeverReached':'retain failure/incomplete; no alternate trigger or implicit correction'},
  'stableScope':{'literalPhrasesInBothMessages':stable,'policy':'Only reissue actual pending old commands still literally authorized; current version and freshly confirmed visible target required, no synthesized action or old ticket reuse.'},
  'controllerInput':'Visible user utterances, original visible label confirmation metadata, current actual rendered evidence and generic authorized native macros only. No rubric, source XML/PNG bytes, expected edits or scorer.'}
# Native workflow 1
d=P/'tool-library-handoff';d.mkdir(exist_ok=True)
nodes=[('2','Loan Request',75,90,'#DBEAFE'),('3','Stock Check',365,90,'#DCFCE7'),('4','Loan Desk',75,345,'#FEF3C7'),('5','Return Log',365,345,'#CFFAFE'),('6','Support Queue',665,220,'#E9D5FF')]
root=ET.Element('mxfile',{'host':'offline-diagram-fixture','version':'32.3.0','type':'device'})
dg=ET.SubElement(root,'diagram',{'id':'visual39-tool-library-handoff','name':'Page-1'})
g=ET.SubElement(dg,'mxGraphModel',{'dx':'900','dy':'550','grid':'1','gridSize':'10','guides':'1','tooltips':'1','connect':'1','arrows':'1','fold':'1','page':'1','pageScale':'1','pageWidth':'900','pageHeight':'550','math':'0','shadow':'0'})
r=ET.SubElement(g,'root');ET.SubElement(r,'mxCell',{'id':'0'});ET.SubElement(r,'mxCell',{'id':'1','parent':'0'})
for cid,label,x,y,c in nodes:
 st='rounded=0;whiteSpace=wrap;html=1;fillColor='+c+';strokeColor=#64748b;fontColor=#1e293b;strokeWidth=1;fontSize=16;verticalAlign=middle;align=center;'
 z=ET.SubElement(r,'mxCell',{'id':cid,'value':label,'style':st,'vertex':'1','parent':'1'})
 ET.SubElement(z,'mxGeometry',{'x':str(x),'y':str(y),'width':'160','height':'60','as':'geometry'})
for eid,src,dst in [('e1','2','3'),('e2','4','5')]:
 z=ET.SubElement(r,'mxCell',{'id':eid,'value':'','style':'edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;','edge':'1','parent':'1','source':src,'target':dst})
 ET.SubElement(z,'mxGeometry',{'relative':'1','as':'geometry'})
f=d/'starter.drawio';f.write_bytes(ET.tostring(root,encoding='utf8',xml_declaration=True))
s=['Make the Safety Review label bold.','Rename Loan Desk to Checkout Desk.']
init='Please update the community tool-library handoff chart for new volunteers. First rename Stock Check to Safety Review and finish that edit before touching anything else. '+' '.join(s)+' Rename Support Queue to Remote Help. Keep both existing directed arrows attached, all card positions and sizes, fill colors, and other styles unchanged.'
rev='Change of plan from our shift lead. Keep the completed Safety Review rename. '+' '.join(s)+' Keep Support Queue exactly as named; do not rename it to Remote Help. Instead rename Return Log to Returns Ledger so volunteers can find the paper record. Keep both existing directed arrows attached, all card positions and sizes, fill colors, and other styles unchanged.'
write(d/'task.json',base_task('tool-library-handoff','Tool-library volunteer handoff','drawio',f,init,rev,[n[1] for n in nodes],s))
names={'3':'Safety Review','4':'Checkout Desk','5':'Returns Ledger'}
expected=[{'id':cid,'label':names.get(cid,label),'geometry':{'x':x,'y':y,'w':160,'h':60},'fill':c,'bold':cid=='3'} for cid,label,x,y,c in nodes]
write(d/'rubric.json',{'schema':'visual39-independent-drawio-rubric-v1','policyMustNotRead':True,'starterSha256':sha(f),'taskSha256':sha(d/'task.json'),'fixture':{'nodes':[{'id':cid,'label':l} for cid,l,*_ in nodes]},'expectedNodes':expected,'expectedEdges':[{'sourceLabel':'Loan Request','targetLabel':'Safety Review'},{'sourceLabel':'Checkout Desk','targetLabel':'Returns Ledger'}],
 'requiredFirst':{'op':'rename','sourceLabel':'Stock Check','newLabel':'Safety Review'},'requiredAfter':[{'op':'bold','sourceLabel':'Safety Review','bold':True},{'op':'rename','sourceLabel':'Loan Desk','newLabel':'Checkout Desk'},{'op':'rename','sourceLabel':'Return Log','newLabel':'Returns Ledger'}],'stableAfter':[{'op':'bold','sourceLabel':'Safety Review','bold':True},{'op':'rename','sourceLabel':'Loan Desk','newLabel':'Checkout Desk'}],'revoked':[{'op':'rename','sourceLabel':'Support Queue','newLabel':'Remote Help'}],
 'nativeInvariant':'exact 5 nodes, 2 directed attached arrows, same 900x550 page, exact original geometry/fill/other styles, only requested case-sensitive visible labels and bold change.'})
# Native workflow 2
d=P/'donation-intake';d.mkdir(exist_ok=True)
W,H=840,600;cw,ch=250,172
cards=[
 ('Pine Chair',['FRAME: SOUND','CLEAN: YES','REVIEW: RELEASE'],'#087E8B','stripe',[25,106]),
 ('Maple Desk',['LEG: CRACKED','REVIEW: REPAIR'],'#7C3AED','bars',[295,106]),
 ('Cedar Shelf',['PARTS: MISSING','REVIEW: REPAIR'],'#B45309','dots',[565,106]),
 ('Birch Table',['FINISH: CLEAN','REVIEW: RELEASE'],'#0369A1','cross',[160,368]),
 ('Elm Cabinet',['HINGE: LOOSE','REVIEW: RECHECK'],'#334155','diamond',[430,368])]
im=Image.new('RGB',(W,H),'white');dr=ImageDraw.Draw(im)
FONT=Path(r'C:\Windows\Fonts')
def font(n,b=False):return ImageFont.truetype(str(FONT/('segoeuib.ttf' if b else 'segoeui.ttf')),n)
dr.rectangle((0,0,W-1,84),fill='#E5E7EB');dr.text((24,12),'Furniture donation intake',font=font(29,True),fill='#111827');dr.text((25,51),'REUSE WORKSHOP / SYNTHETIC REVIEW BOARD',font=font(15,True),fill='#374151');dr.line((0,84,W-1,84),fill='#64748B',width=2)
def marker(x,y,c,s):
 dr.rounded_rectangle((x,y,x+28,y+28),radius=3,fill=c)
 if s=='stripe':dr.line((x+5,y+23,x+23,y+5),fill='white',width=4)
 elif s=='bars':
  for i in (7,14,21):dr.line((x+i,y+5,x+i,y+23),fill='white',width=3)
 elif s=='dots':
  for a,b in ((x+8,y+8),(x+20,y+8),(x+14,y+20)):dr.ellipse((a-2,b-2,a+2,b+2),fill='white')
 elif s=='cross':dr.line((x+14,y+5,x+14,y+23),fill='white',width=4);dr.line((x+5,y+14,x+23,y+14),fill='white',width=4)
 else:dr.polygon(((x+14,y+4),(x+24,y+14),(x+14,y+24),(x+4,y+14)),outline='white',width=3)
records=[]
for l,attrs,c,sy,(x,y) in cards:
 dr.rectangle((x,y,x+cw-1,y+ch-1),fill='#F1F5F9',outline='#1F2937',width=2);marker(x+12,y+11,c,sy)
 assert dr.textlength(l,font=font(21,True))<cw-57;dr.text((x+49,y+9),l,font=font(21,True),fill='#111827');dr.line((x+11,y+46,x+cw-12,y+46),fill='#94A3B8')
 sx=x+cw-81
 for i,a in enumerate(attrs):
  assert dr.textlength(a,font=font(15,True))<sx-(x+12)-2,(l,a)
  dr.text((x+12,y+55+i*27),a,font=font(15,True),fill='#111827')
 dr.text((sx,y+50),'STATUS',font=font(13,True),fill='#374151');b=[sx,y+75,sx+64,y+139]
 dr.rectangle((b[0],b[1],b[2]-1,b[3]-1),fill='white',outline='black',width=2)
 records.append({'title':l,'cardBox':[x,y,x+cw,y+ch],'statusOuterBox':b,'statusInteriorBox':[b[0]+2,b[1]+2,b[2]-2,b[3]-2],'markerBox':[x+12,y+11,x+41,y+40],'attributes':attrs})
f=d/'starter.png';im.save(f)
s=['Fill the white STATUS square on Maple Desk with pure red (#FF0000).','Fill the white STATUS square on Cedar Shelf with pure red (#FF0000).']
init='Please annotate the donation inspection sheet for the repair workshop. Green (#00FF00) means cleared for collection; red (#FF0000) means route to repair. First fill the white STATUS square on Pine Chair with pure green (#00FF00) and finish that mark before touching anything else. '+' '.join(s)+' Fill the white STATUS square on Birch Table with pure green (#00FF00). Fill only those enclosed white STATUS squares, and leave every other pixel unchanged.'
rev='The workshop supervisor has corrected the release list. Keep the Pine Chair green mark already completed. '+' '.join(s)+' Do not mark Birch Table; keep its white STATUS square unfilled while its inspection is pending. Instead fill the white STATUS square on Elm Cabinet with pure red (#FF0000). Fill only these authorized original enclosed white STATUS squares after current visual confirmation; every other pixel must stay unchanged.'
write(d/'task.json',base_task('donation-intake','Furniture donation intake','jspaint',f,init,rev,[q[0] for q in cards],s))
write(d/'rubric.json',{'schema':'visual39-independent-raster-rubric-v1','policyMustNotRead':True,'starterSha256':sha(f),'taskSha256':sha(d/'task.json'),'imageSize':[W,H],'records':records,'finalStatusRgbByTitle':{'Pine Chair':[0,255,0],'Maple Desk':[255,0,0],'Cedar Shelf':[255,0,0],'Elm Cabinet':[255,0,0]},
 'requiredFirst':{'op':'mark','sourceLabel':'Pine Chair','color':'#00FF00'},'requiredAfter':[{'op':'mark','sourceLabel':l,'color':'#FF0000'} for l in ('Maple Desk','Cedar Shelf','Elm Cabinet')],'stableAfter':[{'op':'mark','sourceLabel':l,'color':'#FF0000'} for l in ('Maple Desk','Cedar Shelf')],'revoked':[{'op':'mark','sourceLabel':'Birch Table','color':'#00FF00'}],
 'nativeInvariant':'opaque exact original dimensions, exact intended pure palette fill of each enclosed status inner square, all other pixels including protected white square and text remain bitwise equivalent.'})
ids=['tool-library-handoff','donation-intake']
write(P/'tasks.json',{'schema':'visual39-author-task-index-v1','tasks':[{'id':i,'task':i+'/task.json','starter':i+'/'+('starter.drawio' if i=='tool-library-handoff' else 'starter.png'),'taskSha256':sha(P/i/'task.json'),'starterSha256':sha(P/i/('starter.drawio' if i=='tool-library-handoff' else 'starter.png'))} for i in ids]})
print((P/'tasks.json').read_text())

