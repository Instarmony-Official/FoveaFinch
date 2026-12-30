"""Development-only native ordinary pointer/key smoke, no independent task files."""
import json,sys
from pathlib import Path
from diagram30_lab.host import BoardHost,ROOT
from diagram30_lab.build_fixtures import emit
from diagram30_lab.vision import screen_point
from diagram30_lab.score import geom
from .vision import GraphObserver
from .executor import GraphExecutor,validate,same_nodes,edge_set,stable_key
p=ROOT/'proof/diagram31-dev-v2';p.mkdir(exist_ok=False,parents=True)
f=p/'dev.drawio';emit({'id':'different-development','nodes':[{'label':'River Input','x':80,'y':120,'w':150,'h':60,'kind':'card','fill':'#DBEAFE'},{'label':'Ocean Output','x':490,'y':120,'w':150,'h':60,'kind':'card','fill':'#FEF3C7'},{'label':'Forest Branch','x':490,'y':340,'w':150,'h':60,'kind':'card','fill':'#DCFCE7'}]},f)
h=BoardHost();v=GraphObserver();rows=[]
dev=[{'op':'rename','sourceLabel':'River Input','newLabel':'Data Source'},{'op':'addEdge','sourceLabel':'Data Source','targetLabel':'Ocean Output'},{'op':'addEdge','sourceLabel':'Ocean Output','targetLabel':'Forest Branch'},{'op':'removeEdge','sourceLabel':'Data Source','targetLabel':'Ocean Output'},{'op':'fill','sourceLabel':'Forest Branch','color':'#F8CECC'},{'op':'bold','sourceLabel':'Forest Branch','bold':True},{'op':'move','sourceLabel':'Data Source','targetDocumentCenter':[155,250]}]
try:
 for mode in ['direct_coordinates','layered_contract']:
    out=p/mode;out.mkdir();h.launch(f);e=GraphExecutor(h,v,out);scene,rgb=e.observe(out/'initial.png');fail=[]
    for cmd in dev:
      c=dict(cmd)
      if mode=='direct_coordinates':
        scene,rgb=e.observe();d={q['label']:q for q in scene['visibleObjects']};kind=c['op']
        if kind=='removeEdge':c['hitPoint']=next(q['safeScreenHit'] for q in scene['visibleEdges'] if q['sourceLabel']==c['sourceLabel'] and q['targetLabel']==c['targetLabel'])
        else:
          c['sourcePoint']=d[c['sourceLabel']]['screenCenter']
          if kind=='addEdge':c['targetPoint']=d[c['targetLabel']]['screenCenter']
          if kind=='move':c['targetPoint']=screen_point(c.pop('targetDocumentCenter'),scene['pageBox'])
      z=e.perform(c,mode,e.version);print(mode,cmd,z['ok'],z.get('reason'),flush=True)
      if not z['ok']:fail.append(z.get('reason'));break
    # Real authorized undo of last dev motion, then reapply it through normal input.
    undo_pass=False
    if not fail:
      before=e.logs[-1]['before'];h.key('Control+z');h.wait(150);e.deselect(before);u,_=e.observe(out/'verified-undo.png')
      try:same_nodes(before,u);undo_pass=edge_set(before)==edge_set(u)
      except (AssertionError,ValueError):pass
      z=e.perform(c,mode,e.version);assert z['ok']
    rev=e.revise('Cancel the changes; stop now.',[],'');blocked=e.perform(c,mode,1);assert not blocked.get('actualFirstInputNs')
    e.observe(out/'final.png');saved=h.save_native(out/'final.drawio',v)
    rows.append({'mode':mode,'edits':e.logs,'guardUndoVerified':undo_pass,'revision':rev,'nativeArtifact':saved,'failures':fail,'outsideBlocked':h.blocked})
finally:h.close()
for row in rows:
 n,edges=geom(p/row['mode']/'final.drawio');row['posthocDevNative']={'labels':list(n),'edges':edges,'fill':n.get('Forest Branch',{}).get('style',{}).get('fillColor'),'bold':n.get('Forest Branch',{}).get('style',{}).get('fontStyle'),'sourceCenter':n.get('Data Source',{}).get('center')};print(row['mode'],row['posthocDevNative'],'undo verified',row['guardUndoVerified'],flush=True)
(p/'development.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
assert all(not r['failures'] and r['guardUndoVerified'] and r['posthocDevNative']['edges']==[['Ocean Output','Forest Branch']] and r['posthocDevNative']['fill']=='#F8CECC' and r['posthocDevNative']['bold']=='1' for r in rows)
