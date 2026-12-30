"""Actual independent app development-only smoke; no model, no formal tasks."""
import json,pathlib
from .host import BoardHost,ROOT
from .vision import Observer
from .executor import Executor
from .build_fixtures import emit
if __name__=='__main__':
 p=ROOT/'proof/diagram30-development';p.mkdir(exist_ok=False,parents=True);f=p/'dev.drawio';emit({'id':'development-only','nodes':[{'label':'Blue Sample','x':70,'y':130,'w':140,'h':60,'kind':'card','fill':'#DBEAFE'},{'label':'Yellow Sample','x':420,'y':360,'w':140,'h':60,'kind':'card','fill':'#FEF3C7'},{'label':'Demo Heading','x':300,'y':30,'w':260,'h':46,'kind':'heading','fill':'#E0E7FF'}]},f)
 h=BoardHost();v=Observer();results=[]
 try:
  for mode in ('direct_coordinates','layered_contract'):
   o=p/mode;o.mkdir();h.launch(f);e=Executor(h,v,o);a=e.observe(o/'initial.png');assert len(a['visibleObjects'])==3 and a['allVisibleLabelsUniqueReadable'];q=next(q for q in a['visibleObjects'] if q['label']=='Blue Sample');target=[260,275];from .vision import screen_point
   cmd={'label':q['label'],'from':q['screenCenter'],'to':screen_point(target,a['pageBox'])} if mode=='direct_coordinates' else {'label':q['label'],'targetDocumentCenter':target};z=e.perform(cmd,mode,e.version);assert z['ok'],z.get('reason');rev=e.revise('Actually, stop right here; no further changes.',z['after']);blocked=e.perform(cmd,mode,1);assert not blocked['ok'] and not blocked['pointerDragSent'];saved=h.save_native(o/'final.drawio',v);results.append({'mode':mode,'initialVisible':a,'actualEdit':z,'revision':rev,'staleBlock':blocked,'nativeArtifact':saved,'externalNetworkBlocked':h.blocked});print(mode,'actual drag verified',z['actualElapsedMs'],'revision reaction',rev['actualReactionMs'],'saved',saved['bytes'],flush=True)
 finally:h.close()
 (p/'development.json').write_text(json.dumps(results,indent=2),encoding='utf8');print('Development actual stages passed; no formal task or model',flush=True)
