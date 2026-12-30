"""Synthetic shared guard tests; never send browser input or model requests."""
from copy import deepcopy
import json,math
from pathlib import Path
from .executor import validate_move,verify_scene

def obj(label,box,wide=False):return {'label':label,'box':box,'screenCenter':[(box[0]+box[2])/2,(box[1]+box[3])/2],'documentSize':[box[2]-box[0],box[3]-box[1]],'wideHeaderGeometry':wide,'visibleFillMedian':[221,235,255]}
def scene():return {'pageBox':[100,100,1000,650],'pageSizeDocument':[900,550],'allVisibleLabelsUniqueReadable':True,'visibleObjects':[obj('A',[180,180,280,230]),obj('B',[520,320,620,370]),obj('Heading',[130,120,390,165],True)]}
def fault(name):
 s=scene();mode='direct_coordinates';v,w=1,1;allow=None;rev=False;cmd={'label':'A','from':[230,205],'to':[450,450]};expected=False
 if name=='valid_direct':expected=True
 if name=='valid_layered':mode='layered_contract';cmd={'label':'A','targetDocumentCenter':[350,350]};expected=True
 if name=='stale_version':w=2
 if name=='revoked':rev=True
 if name=='wrong_source_point':cmd['from']=[570,345]
 if name=='unknown_label':cmd['label']='C'
 if name=='missing_label':del cmd['label']
 if name=='header_move':cmd['label']='Heading';cmd['from']=[250,140]
 if name=='target_collision':cmd['to']=[570,345]
 if name=='target_outside':cmd['to']=[1005,650]
 if name=='nan_point':cmd['to']=[float('nan'),400]
 if name=='only_scope_conflict':allow='B'
 if name=='ambiguous_visible':s['allVisibleLabelsUniqueReadable']=False
 if name=='noop':cmd['to']=cmd['from']
 try:validate_move(s,cmd,mode,v,w,allow,rev);got=True
 except(ValueError,AssertionError):got=False
 assert got==expected;return {'test':name,'passed':True,'actualInputs':0}
if __name__=='__main__':
 rows=[fault(n) for n in 'valid_direct valid_layered stale_version revoked wrong_source_point unknown_label missing_label header_move target_collision target_outside nan_point only_scope_conflict ambiguous_visible noop'.split()];p=Path('docs/diagram30/faults.json');p.write_text(json.dumps({'rows':rows,'passed':len(rows),'total':len(rows),'actualModelCalls':0,'actualNativeInputs':0},indent=2)+'\n',encoding='utf8');print(len(rows),'/',len(rows))
