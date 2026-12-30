"""Pre-execution guard negatives on real development pixels only."""
from pathlib import Path
import json,copy
import numpy as np
from PIL import Image
from .vision import GraphObserver
from .executor import validate,stable_key
p=Path('proof/diagram31-probe');o=GraphObserver();rgb=np.asarray(Image.open(p/'X_done.png').convert('RGB'));s=o.observe(rgb)
a=s['visibleObjects'][0];b=s['visibleObjects'][1]
cases=[
 ('unknown_source',{'op':'rename','sourceLabel':'Visible Ghost','newLabel':'X'},'layered_contract'),
 ('duplicate_label',{'op':'rename','sourceLabel':'River Input','newLabel':'Ocean Output'},'layered_contract'),
 ('control_string',{'op':'rename','sourceLabel':'River Input','newLabel':'cmd\nattack'},'layered_contract'),
 ('extraneous_fields',{'op':'bold','sourceLabel':'River Input','bold':True,'extra':'x'},'layered_contract'),
 ('self_loop',{'op':'addEdge','sourceLabel':'River Input','targetLabel':'River Input'},'layered_contract'),
 ('duplicate_edge',{'op':'addEdge','sourceLabel':'River Input','targetLabel':'Ocean Output'},'layered_contract'),
 ('wrong_direction_delete',{'op':'removeEdge','sourceLabel':'Ocean Output','targetLabel':'River Input'},'layered_contract'),
 ('nonexistent_edge',{'op':'removeEdge','sourceLabel':'Ocean Output','targetLabel':'Forest Branch'},'layered_contract'),
 ('bad_color',{'op':'fill','sourceLabel':'River Input','color':'system'},'layered_contract'),
 ('invisible_fill',{'op':'fill','sourceLabel':'River Input','color':'#000000'},'layered_contract'),
 ('same_fill',{'op':'fill','sourceLabel':'River Input','color':'#DBEAFE'},'layered_contract'),
 ('bold_unset',{'op':'bold','sourceLabel':'River Input','bold':False},'layered_contract'),
 ('offpage',{'op':'move','sourceLabel':'River Input','targetDocumentCenter':[-200,900]},'layered_contract'),
 ('overlap',{'op':'move','sourceLabel':'River Input','targetDocumentCenter':b['documentCenter']},'layered_contract'),
 ('nan',{'op':'move','sourceLabel':'River Input','targetDocumentCenter':[float('nan'),100]},'layered_contract'),
 ('wrong_direct_card',{'op':'rename','sourceLabel':'River Input','newLabel':'X','sourcePoint':b['screenCenter']},'direct_coordinates'),
 ('wrong_direct_target',{'op':'addEdge','sourceLabel':'River Input','sourcePoint':a['screenCenter'],'targetLabel':'Forest Branch','targetPoint':b['screenCenter']},'direct_coordinates'),
 ('wrong_direct_edge_hit',{'op':'removeEdge','sourceLabel':'River Input','targetLabel':'Ocean Output','hitPoint':[600,450]},'direct_coordinates'),
 ('point_on_node',{'op':'removeEdge','sourceLabel':'River Input','targetLabel':'Ocean Output','hitPoint':a['screenCenter']},'direct_coordinates'),
 ('delete_node',{'op':'deleteNode','sourceLabel':'River Input'},'layered_contract')]
results=[]
for name,cmd,mode in cases:
 try:validate(s,rgb,cmd,mode);results.append({'case':name,'blocked':False})
 except (ValueError,AssertionError) as e:results.append({'case':name,'blocked':True,'reason':str(e)})
dst=Path('docs/diagram31/development');dst.mkdir(exist_ok=True);(dst/'faults.json').write_text(json.dumps({'realDevelopmentSourceImage':'X_done.png','actualUiInputs':0,'cases':results,'passed':sum(r['blocked'] for r in results),'total':len(results)},indent=2),'utf8');print('Negative guard cases',sum(r['blocked'] for r in results),'/',len(results));assert all(r['blocked'] for r in results)
