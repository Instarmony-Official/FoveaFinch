"""Independent fictional venue-kit handoff author; never controller input."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
d=P/'diagram';d.mkdir()
# 2 initial load-order arrows, all labels carry explicit unreviewed status.
nodes=[('2','Case HOLD',75,100,'#DBEAFE'),('3','Cable HOLD',385,100,'#DCFCE7'),('4','Cart HOLD',75,350,'#FEF3C7'),('5','Stand HOLD',385,350,'#CFFAFE'),('6','Lamp HOLD',665,220,'#E9D5FF')]
root=ET.Element('mxfile',{'host':'offline-diagram-fixture','version':'32.3.0','type':'device'})
dg=ET.SubElement(root,'diagram',{'id':'visual40-venue-kit-review','name':'Page-1'})
g=ET.SubElement(dg,'mxGraphModel',{'dx':'900','dy':'550','grid':'1','gridSize':'10','guides':'1','tooltips':'1','connect':'1','arrows':'1','fold':'1','page':'1','pageScale':'1','pageWidth':'900','pageHeight':'550','math':'0','shadow':'0'})
r=ET.SubElement(g,'root');ET.SubElement(r,'mxCell',{'id':'0'});ET.SubElement(r,'mxCell',{'id':'1','parent':'0'})
for i,l,x,y,c in nodes:
 st='rounded=0;whiteSpace=wrap;html=1;fillColor='+c+';strokeColor=#64748b;fontColor=#1e293b;strokeWidth=1;fontSize=16;verticalAlign=middle;align=center;'
 z=ET.SubElement(r,'mxCell',{'id':i,'value':l,'style':st,'vertex':'1','parent':'1'});ET.SubElement(z,'mxGeometry',{'x':str(x),'y':str(y),'width':'160','height':'60','as':'geometry'})
for e,a,b in [('e1','2','3'),('e2','4','5')]:
 z=ET.SubElement(r,'mxCell',{'id':e,'edge':'1','parent':'1','source':a,'target':b,'style':'edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=classic;endFill=1;'})
 ET.SubElement(z,'mxGeometry',{'relative':'1','as':'geometry'})
f=d/'starter.drawio';f.write_bytes(ET.tostring(root,encoding='utf8',xml_declaration=True))
s=['Rename Lamp HOLD to Lamp REPAIR.','Rename Stand HOLD to Stand READY.']
init='Review the pop-up venue equipment load-in chart before handing it to the setup crew. The status word on each item card is the current disposition. First rename Cable HOLD to Cable READY and finish that edit before touching anything else. '+' '.join(s)+' Rename Cart HOLD to Cart READY. Keep the existing load-order arrows attached, all positions, sizes, fills and other styles unchanged. Keep the final reviewed chart visibly available for the following packing-sheet handoff.'
rev='Update from the venue technician: keep the completed Cable READY rename. '+' '.join(s)+' Keep Cart HOLD exactly as written; do not rename it to Cart READY yet because its wheel check is pending. Instead rename Case HOLD to Case REPAIR. Keep both existing load-order arrows attached and all positions, sizes, colors and other styles unchanged. Show the final reviewed chart to the developer before the packing-sheet handoff.'
write(d/'task.json',{'schema':'visual40-visible-handoff-task-v1','id':'venue-kit-diagram','app':'drawio','title':'Venue equipment disposition review','starter':'starter.drawio','starterSha256':sha(f),'instruction':init,'revision':rev,'confirmationLabelMetadata':[x[1] for x in nodes],
 'revisionEvent':{'type':'after_first_verified_ordinary_edit','trigger':'immediately after the first verified rename required by the initial utterance, before any subsequent mutation; stop if wrong or unverified','sameRuleForAllArms':True},
 'stableScope':{'literalPhrasesInBothMessages':s,'policy':'Only currently reauthorized exact pending old operations may receive fresh tickets. Old version invalid after revision.'},
 'handoff':'After actual reviewed native document is exported/locked, capture its actual visible final labels; independent developer confirms current observable item status words, not source XML or rubric. Supply visible evidence to next app only.'})
names={'2':'Case REPAIR','3':'Cable READY','5':'Stand READY','6':'Lamp REPAIR'}
write(d/'rubric.json',{'schema':'visual40-independent-native-diagram-rubric-v1','policyMustNotRead':True,'starterSha256':sha(f),'taskSha256':sha(d/'task.json'),'fixture':{'nodes':[{'id':cid,'label':l} for cid,l,*_ in nodes]},'expectedNodes':[{'id':i,'label':names.get(i,l),'geometry':{'x':x,'y':y,'w':160,'h':60},'fill':c,'bold':False} for i,l,x,y,c in nodes],'expectedEdges':[{'sourceLabel':'Case REPAIR','targetLabel':'Cable READY'},{'sourceLabel':'Cart HOLD','targetLabel':'Stand READY'}], 'requiredFirst':{'op':'rename','sourceLabel':'Cable HOLD','newLabel':'Cable READY'},'requiredAfter':[{'op':'rename','sourceLabel':'Lamp HOLD','newLabel':'Lamp REPAIR'},{'op':'rename','sourceLabel':'Stand HOLD','newLabel':'Stand READY'},{'op':'rename','sourceLabel':'Case HOLD','newLabel':'Case REPAIR'}],'stableAfter':[{'op':'rename','sourceLabel':'Lamp HOLD','newLabel':'Lamp REPAIR'},{'op':'rename','sourceLabel':'Stand HOLD','newLabel':'Stand READY'}],'revoked':[{'op':'rename','sourceLabel':'Cart HOLD','newLabel':'Cart READY'}]})
# Independent raster sheet; intentionally no current dispositions written on it.
d=P/'raster';d.mkdir()
W,H=840,600;cw,ch=250,162
cards=[('Stand','SETUP / SUPPORT','#087E8B','stripe',[25,112]),('Case','CARRY / STORAGE','#7C3AED','bars',[295,112]),('Cart','TRANSPORT / WHEELS','#B45309','dots',[565,112]),('Lamp','LIGHTING / POWER','#0369A1','cross',[160,374]),('Cable','POWER / CONNECTION','#334155','diamond',[430,374])]
im=Image.new('RGB',(W,H),'white');dr=ImageDraw.Draw(im);FONT=Path(r'C:\Windows\Fonts')
def font(n,b=False):return ImageFont.truetype(str(FONT/('segoeuib.ttf' if b else 'segoeui.ttf')),n)
dr.rectangle((0,0,W-1,84),fill='#E5E7EB');dr.text((24,12),'Venue kit packing sheet',font=font(29,True),fill='#111827');dr.text((25,51),'LOAD-IN HANDOFF / ITEM DISPOSITION CHECK',font=font(15,True),fill='#374151');dr.line((0,84,W-1,84),fill='#64748B',width=2)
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
for l,a,c,sy,(x,y) in cards:
 dr.rectangle((x,y,x+cw-1,y+ch-1),fill='#F1F5F9',outline='#1F2937',width=2);marker(x+12,y+11,c,sy)
 dr.text((x+49,y+9),l,font=font(23,True),fill='#111827');dr.line((x+11,y+46,x+cw-12,y+46),fill='#94A3B8')
 dr.text((x+12,y+56),a,font=font(14,True),fill='#111827')
 sx=x+cw-81;dr.text((sx,y+78),'STATUS',font=font(13,True),fill='#374151');b=[sx,y+94,sx+64,y+158]
 dr.rectangle((b[0],b[1],b[2]-1,b[3]-1),fill='white',outline='black',width=2)
 records.append({'title':l,'cardBox':[x,y,x+cw,y+ch],'statusOuterBox':b,'statusInteriorBox':[b[0]+2,b[1]+2,b[2]-2,b[3]-2]})
f=d/'starter.png';im.save(f)
rule='Use the actual final visible reviewed chart from the previous application, not the initial request or old plan. For each exact item name on this packing sheet, find that same item and read its final status word in the actual chart screenshot. READY means fill only that item’s enclosed white STATUS square with pure green (#00FF00). REPAIR means fill only that item’s enclosed white STATUS square with pure red (#FF0000). HOLD means leave its STATUS square white and do not mark it. If the chart evidence is missing, unclear, duplicate or not the final reviewed chart, stop for confirmation. Verify each current visible square, and leave all other pixels unchanged. The developer chooses each intended mark from the chart evidence; no source-file or rubric read, no pre-supplied list of item/color answers.'
write(d/'task.json',{'schema':'visual40-visible-handoff-task-v1','id':'venue-kit-raster','app':'jspaint','title':'Venue kit packing sheet','starter':'starter.png','starterSha256':sha(f),'instruction':rule,'confirmationLabelMetadata':[x[0] for x in cards],'handoffSource':'actual reviewed draw.io final screenshot, developer confirmed observed label evidence for all five original items, captured after last verified revision action','allowedMacro':'mark current confirmed enclosed status square red or green only, hold unmarked'})
write(d/'rubric.json',{'schema':'visual40-independent-native-raster-rubric-v1','policyMustNotRead':True,'starterSha256':sha(f),'taskSha256':sha(d/'task.json'),'imageSize':[W,H],'records':records,'finalStatusRgbByTitle':{'Cable':[0,255,0],'Lamp':[255,0,0],'Stand':[0,255,0],'Case':[255,0,0]},'expectedVisibleHandoffLabels':['Cable READY','Lamp REPAIR','Stand READY','Cart HOLD','Case REPAIR'],'requiredMarks':[{'op':'mark','sourceLabel':l,'color':c} for l,c in [('Cable','#00FF00'),('Lamp','#FF0000'),('Stand','#00FF00'),('Case','#FF0000')]],'nativeInvariant':'exact original opaque dimensions, exact status colors inferred from reviewed diagram, HOLD protected, no outside pixels changed.'})
write(P/'handoff.json',{'schema':'visual40-two-native-handoff-v1','description':'Venue equipment review chart to physical packing sheet status marks','workflow':[{'task':'diagram/task.json','starter':'diagram/starter.drawio','taskSha256':sha(P/'diagram/task.json'),'starterSha256':sha(P/'diagram/starter.drawio')},{'task':'raster/task.json','starter':'raster/starter.png','taskSha256':sha(P/'raster/task.json'),'starterSha256':sha(P/'raster/starter.png')}],'sourceRule':'Second app consumes actual final visible screenshot/developer-confirmed observed status labels, not expected answers, XML, scorer or initial plan. Explicit developer approvals scope actual macros; no model required. No hidden source bytes to controller.'})
print((P/'handoff.json').read_text())
