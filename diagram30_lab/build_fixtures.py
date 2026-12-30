"""Build public synthetic starter native diagram files; not a policy input."""
import json,xml.etree.ElementTree as ET,hashlib
from pathlib import Path
from .author_frozen import FIXTURES,RUBRICS
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/diagram30'
def emit(f,target):
 root=ET.Element('mxfile',{'host':'offline-diagram-fixture','version':'32.3.0','type':'device'});dg=ET.SubElement(root,'diagram',{'id':f['id'],'name':'Page-1'});g=ET.SubElement(dg,'mxGraphModel',{'dx':'900','dy':'550','grid':'1','gridSize':'10','guides':'1','tooltips':'1','connect':'1','arrows':'1','fold':'1','page':'1','pageScale':'1','pageWidth':'900','pageHeight':'550','math':'0','shadow':'0'});r=ET.SubElement(g,'root');ET.SubElement(r,'mxCell',{'id':'0'});ET.SubElement(r,'mxCell',{'id':'1','parent':'0'});
 for i,n in enumerate(f['nodes'],2):
  style='rounded=0;whiteSpace=wrap;html=1;fillColor='+n['fill']+';strokeColor=#64748b;fontColor=#1e293b;strokeWidth=1;fontSize='+('18;fontStyle=1' if n['kind']=='heading' else '16')+';verticalAlign=middle;align=center;'
  c=ET.SubElement(r,'mxCell',{'id':str(i),'value':n['label'],'style':style,'vertex':'1','parent':'1'});ET.SubElement(c,'mxGeometry',{'x':str(n['x']),'y':str(n['y']),'width':str(n['w']),'height':str(n['h']),'as':'geometry'})
 target.write_bytes(ET.tostring(root,encoding='utf-8',xml_declaration=True));return hashlib.sha256(target.read_bytes()).hexdigest()
def write(file,x):file.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
 D.mkdir(exist_ok=True);st=D/'starters';st.mkdir(exist_ok=True);tasks=[];assert not (D/'tasks.json').exists();assert len(FIXTURES)==len(RUBRICS)==6
 for f in FIXTURES:
  p=st/(f['id']+'.drawio');h=emit(f,p);tasks.append({k:f[k] for k in ('id','title','instruction','revision')}|{'starter':str(p.relative_to(ROOT)).replace('\\','/'),'starterSha256':h})
 write(D/'tasks.json',{'schema':'diagram30-independent-task-utterances-v1','tasks':tasks,'policyReadsOnlyTaskUtteranceAndActualRGB':True});write(D/'author-fixtures.json',{'schema':'diagram30-independent-author-starters-v1','fixtures':FIXTURES});write(D/'author-rubrics.json',{'schema':'diagram30-independent-author-posthoc-rubrics-v1','rubrics':RUBRICS,'policyMustNotRead':True});print('frozen fixtures',len(tasks))
