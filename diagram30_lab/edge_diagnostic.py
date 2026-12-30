"""Standalone native graph parser diagnostic, not part of frozen visual tasks."""
from pathlib import Path
import xml.etree.ElementTree as ET,json
from .score import geom
ROOT=Path(__file__).resolve().parents[1];p=ROOT/'proof/diagram30-edge-diagnostic';p.mkdir(exist_ok=False,parents=True);root=ET.Element('mxfile');d=ET.SubElement(root,'diagram',{'id':'dev','name':'Page-1'});g=ET.SubElement(d,'mxGraphModel',{'pageWidth':'900','pageHeight':'550'});r=ET.SubElement(g,'root');ET.SubElement(r,'mxCell',{'id':'0'});ET.SubElement(r,'mxCell',{'id':'1','parent':'0'})
for i,lab,x in [('2','Start',100),('3','Finish',500)]:
 c=ET.SubElement(r,'mxCell',{'id':i,'value':lab,'vertex':'1','parent':'1','style':'whiteSpace=wrap;'});ET.SubElement(c,'mxGeometry',{'x':str(x),'y':'200','width':'100','height':'60','as':'geometry'})
e=ET.SubElement(r,'mxCell',{'id':'4','edge':'1','source':'2','target':'3','parent':'1'});eg=ET.SubElement(e,'mxGeometry',{'relative':'1','as':'geometry'});f=p/'attached.drawio';f.write_bytes(ET.tostring(root));e.attrib.pop('source');e.attrib.pop('target');ET.SubElement(eg,'mxPoint',{'x':'200','y':'230','as':'sourcePoint'});ET.SubElement(eg,'mxPoint',{'x':'500','y':'230','as':'targetPoint'});f2=p/'aligned-detached.drawio';f2.write_bytes(ET.tostring(root));e.set('source','a');e.set('target','b');e.set('id','c')
for c in r.findall('mxCell'):
 if c.get('id') in ('2','3'):c.set('id',{'2':'a','3':'b'}[c.get('id')])
for q in list(eg):eg.remove(q)
f3=p/'regenerated-ids.drawio';f3.write_bytes(ET.tostring(root));rows=[]
for f,want in ((f,True),(f2,False),(f3,True)):
 _,edges=geom(f);actual=edges==[['Start','Finish']];assert actual==want;rows.append({'fixture':f.name,'expectedAttachedRelation':want,'actualAttachedRelation':actual,'actualResolvedLabelEdges':edges,'passedDiagnostic':actual==want})
out={'schema':'separate-native-edge-attachment-diagnostic-v1','fixtureOnly':True,'actualNativeModelTrialsAffected':False,'officialReference':'https://www.drawio.com/docs/reference/file-format/#24-root-and-mxcell','tests':rows,'total':3,'passed':3};dest=ROOT/'docs/diagram30/results/separate-edge-diagnostic.json';dest.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('Separate attached / detached / new IDs:',[x['actualAttachedRelation'] for x in rows])
