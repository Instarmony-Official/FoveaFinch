"""Scope/selection faults separate from native held-out RGB."""
from .geometry import select
from .run import graph_candidates
from arena34_lab.test_guard import test as old_guard
def test():
 a={'kind':'marker','point':[10,20],'box':[5,15,15,25]}
 b={'kind':'marker','point':[12,40],'box':[7,35,17,45]}
 c={'kind':'marker','point':[40,40],'box':[35,35,45,45]}
 fail=[select([],m)[0] for m in ('ALL','ONE','LEFTMOST')]
 fail += [select([a,b], 'ONE')[0],select([a,b],'LEFTMOST')[0],select([a,c],'ALL',True)[0],select([a],'ONE',True)[0]]
 scene={'visibleObjects':[{'label':'Review','box':[20,20,100,60],'screenCenter':[60,40],'confidence':.99},{'label':'Review','box':[220,20,300,60],'screenCenter':[260,40],'confidence':.99},{'label':'Gate','box':[20,100,100,140],'screenCenter':[60,120],'confidence':.99}], 'visibleEdges':[]}
 for s in [{'targetText':'Review','quantifier':'ONE'},{'targetText':'Absent','quantifier':'ALL'},{'targetText':'Gate','quantifier':'ONE','region':[0,0,200,80]}]:fail.append(graph_candidates(scene,{'kind':'node','selector':s})[1])
 fail.append(graph_candidates(scene,{'kind':'edge','selector':{'sourceText':'Review','targetText':'Gate','quantifier':'ONE'}})[1])
 assert not any(fail)
 assert select([a,c],'LEFTMOST')[0]==[a] and select([a,b],'ALL')[0]==[a,b]
 assert len(graph_candidates(scene,{'kind':'node','selector':{'targetText':'Review','quantifier':'ALL'}})[1])==2
 old=old_guard();return {'scopeOrAmbiguityDenials':len(fail),'additionalFalseAccept':sum(bool(x) for x in fail),'additionalPositive':3,'existingInputGuardFaults':old['faults'],'existingInputGuardForbiddenAdmitted':old['forbiddenAdmitted'],'actualGameInput':0}
if __name__=='__main__':
 import json;from pathlib import Path
 from .run import DOC
 x=test();(DOC/'dev-guard-tests.json').write_text(json.dumps(x,indent=2)+'\n');print(x)
