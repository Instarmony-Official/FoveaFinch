"""Live product adapter over the preserved Lab31 graph primitive.
Same pixel guard, optional additional selected-connector proof; no XML/DOM.
"""
import math, numpy as np
from PIL import Image
from diagram30_lab.executor import now,ms,unique,inside,close,overlap,target_box,safe_blank
from diagram30_lab.vision import screen_point,document_point
from diagram31_lab.vision import graph_edges,edge_set,green_anchor,outline_blue,selected_text_blue,document_pixels
from diagram31_lab.executor import GraphExecutor,validate,same_nodes,stable_key

class LiveGraphExecutor(GraphExecutor):
    def __init__(self,h,observer,out,ledger,publish,crossing_verifier=None):
        super().__init__(h,observer,out);self.ledger=ledger;self.publish=publish;self.ticket=None;self.crossing_verifier=crossing_verifier
    def observe(self,path=None):
        s,rgb=super().observe(path);self.publish(s,rgb);return s,rgb
    def execute_ticket(self,ticket):
        self.ticket=ticket;self.version=ticket['version'];self.revoked=False
        try:return self.perform(ticket['operation'],'layered_contract',ticket['version'])
        finally:self.ticket=None
    def physical(self,rec):
        if 'actualFirstInputNs' not in rec:
            assert self.ticket is not None
            rec['actualAdmissionNs']=self.ledger.admit(self.ticket['id'],self.ticket['version'])
            rec['ticketId']=self.ticket['id']
        super().physical(rec)
    def perform(self,cmd,mode,version,stable=False):
        t=now();rec={'seq':len(self.logs)+1,'version':version,'command':cmd,'actualStartedNs':t,'authorizedStableAfterRevision':bool(stable),'undoSent':False};before=None;acted=False;edit_committed=False;selected_rgb=None
        try:
            if self.revoked or version!=self.version:raise ValueError('Revoked or stale version')
            if version>1 and stable_key(cmd) in self.deniedOld:raise ValueError('Exact old unauthorized operation is invalidated')
            if stable and stable_key(cmd) not in self.stable:raise ValueError('No explicit independent stable-operation lease')
            before,brgb=self.observe(self.out/f'edit{rec["seq"]:02}-before.png');rec['before']=before
            op,q,s,dest,other=validate(before,brgb,cmd,mode);rec['operation']=op;rec['guardReadyNs']=now();kind=op['op'];label=q['label'].casefold()
            if kind=='rename':
                self.h.page.mouse.dblclick(*s);self.h.wait(150)
                if selected_text_blue(self.h.frame(),q['box'])<35:self.h.key('Escape');raise ValueError('Visible text-selection evidence missing')
                self.physical(rec);acted=True;self.h.key('Control+a');self.h.page.keyboard.type(op['newLabel']);self.h.key('Control+Enter');edit_committed=True
            elif kind=='fill':
                self.h.click(*s);self.h.wait(140)
                if outline_blue(self.h.frame(),q['box'])<40:raise ValueError('Exact current selected shape not visible')
                self.h.click(1337,119);self.h.wait(100);self.h.click(1490,298);self.h.wait(160)
                title=self.o.label(self.h.frame(),[1330,100,1430,132])
                if title['label'].casefold()!='fill color' or title['confidence']<.65:self.h.key('Escape');raise ValueError('Visible Fill Color dialog unavailable')
                self.physical(rec);acted=True;self.h.key('Control+a');self.h.page.keyboard.type(op['color'][1:]);self.h.key('Enter');edit_committed=True
            elif kind=='bold':
                self.h.click(*s);self.h.wait(140)
                if outline_blue(self.h.frame(),q['box'])<40:raise ValueError('Exact selected card outline absent')
                self.physical(rec);acted=True;self.h.key('Control+b');edit_committed=True
            elif kind=='move':
                # Exact numeric position is an ordinary *visible* UI primitive, not
                # a graph/DOM API. It avoids drag-grid/guideline rounding. Both arms
                # use the same current screenshot/OCR reading of width & position.
                self.h.click(*s);self.h.wait(120)
                if outline_blue(self.h.frame(),q['box'])<40:raise ValueError('Exact selected card outline absent')
                self.h.click(1495,120);self.h.wait(170);ui=self.h.frame()
                title=self.o.label(ui,[1306,316,1365,347])
                if title['label'].casefold()!='position' or title['confidence']<.65:raise ValueError('Visible Arrange Position fields unavailable')
                def numeric(b):
                    r=self.o.label(ui,b);match=re.fullmatch(r'([0-9]+(?:[.]?[0-9]+)?)\s*(?:pt)?',r['label'].strip())
                    if not match or r['confidence']<.65:raise ValueError('Unreadable current visible Arrange value')
                    return float(match.group(1))
                w,ht=numeric([1385,253,1442,280]),numeric([1456,253,1512,280]);x,y=numeric([1385,325,1442,352]),numeric([1456,325,1513,352])
                if not(close([w,ht],q['documentSize'],3.2) and close([x+w/2,y+ht/2],q['documentCenter'],3.2)):raise ValueError('Visible numeric/geometry disagreement')
                desired=op['targetDocumentCenter'];goal=[round((desired[0]-w/2)*2)/2,round((desired[1]-ht/2)*2)/2];rec['visibleArrangeInitial']=[x,y,w,ht];rec['actualRequestedTopLeft']=goal
                current=[x,y];todo=[i for i in range(2) if abs(goal[i]-current[i])>.49]
                if not todo:raise ValueError('No-op numeric placement')
                if len(todo)==2:
                    others=[n['box'] for n in unique(before).values() if n['label'].casefold()!=label]
                    def safe_intermediate(i):
                        c=current[:];c[i]=goal[i];point=screen_point([c[0]+w/2,c[1]+ht/2],before['pageBox']);return not any(overlap(target_box(point,q['box']),n,3) for n in others)
                    if not safe_intermediate(todo[0]):
                        if not safe_intermediate(todo[1]):raise ValueError('No safe collision-free intermediate numeric axis edit')
                        todo.reverse()
                rec['nativeSubedits']=0
                for i in todo:
                    self.physical(rec);acted=True;self.h.click([1412,1485][i],337);self.h.key('Control+a');self.h.page.keyboard.type(str(int(goal[i])) if goal[i].is_integer() else str(goal[i]));self.h.key('Enter');self.h.wait(130)
                    rec['nativeSubedits']+=1;edit_committed=True
                Image.fromarray(self.h.frame()).save(self.out/f'edit{rec["seq"]:02}-position-fields.png')
            elif kind=='addEdge':
                # Fixed connection point on current source. Official green active
                # anchor and live blue target highlight checked BEFORE releasing.
                a=q['box'];c=q['screenCenter'];dx=other['screenCenter'][0]-c[0];dy=other['screenCenter'][1]-c[1]
                if abs(dx)/max(1,a[2]-a[0])>=abs(dy)/max(1,a[3]-a[1]):
                    direction=(1 if dx>0 else -1,0);base=[a[2]+1 if dx>0 else a[0]-1,c[1]]
                else:
                    direction=(0,1 if dy>0 else -1);base=[c[0],a[3]+1 if dy>0 else a[1]-1]
                self.h.page.mouse.move(*c);self.h.wait(210);found=None
                for j in (0,-1,1,-2,2):
                    pt=[base[0]+direction[0]*j,base[1]+direction[1]*j];self.h.page.mouse.move(*pt);self.h.wait(90);green=green_anchor(self.h.frame(),pt)
                    if green>=24:found=pt;rec['actualSourceAnchorGreenPixels']=green;break
                if found is None:raise ValueError('No visible active connection anchor')
                self.physical(rec);acted=True;rec['actualConnectionSourcePoint']=found
                self.h.page.mouse.down();self.drag=True;self.h.page.mouse.move(*dest,steps=16);self.h.wait(130)
                rgb=self.h.frame();blue=outline_blue(rgb,other['box']);rec['actualTargetConnectionBluePixels']=blue;Image.fromarray(rgb).save(self.out/f'edit{rec["seq"]:02}-attach.png')
                if blue<180:
                    self.h.key('Escape');self.h.page.mouse.up();self.drag=False;raise ValueError('No current blue attached target highlight; aborted physical drag')
                self.h.page.mouse.up();self.drag=False;edit_committed=True
            elif kind=='removeEdge':
                self.h.click(*s);self.h.wait(140);rgb=self.h.frame();x,y,r,b=other['box'];z=rgb[max(0,y-12):b+13,max(0,x-12):r+13].astype(np.int16);bl=int(((z[:,:,2]>175)&(z[:,:,1]>110)&(z[:,:,2]-z[:,:,0]>75)).sum());rec['selectedEdgeBluePixels']=bl
                if bl<24:raise ValueError('Visible selected connector handles missing')
                self.physical(rec);acted=True;self.h.key('Delete');edit_committed=True
            self.h.wait(140)
            if kind=='addEdge':
                self.h.page.mouse.move(*safe_blank(before));self.h.wait(150)
                selected_rgb=self.h.frame();Image.fromarray(selected_rgb).save(self.out/f'edit{rec["seq"]:02}-selected-edge.png')
            self.deselect(before);after,argb=self.observe(self.out/f'edit{rec["seq"]:02}-after.png');rec['after']=after
            # The exact visible graph relation must be preserved/changed as intended;
            # native attachment is independently checked only after controller exits.
            rk=edge_set(before);ak=edge_set(after);otherkey=op.get('targetLabel','').casefold()
            if kind=='rename':
                rename={label:op['newLabel'].casefold()};same_nodes(before,after,renaming=rename)
                want={(rename.get(a,a),rename.get(b,b)) for a,b in rk}
            elif kind=='move':
                same_nodes(before,after,moving=label);ch=unique(after)[label];rec['actualVisibleTargetDocumentCenter']=ch['documentCenter'];assert math.dist(ch['documentCenter'],op['targetDocumentCenter'])<=3.0,'Exact intended document center not achieved'
                assert not any(overlap(ch['box'],z['box'],0) for k,z in unique(after).items() if k!=label),'Actual visible overlap';want=rk
            elif kind=='fill':
                same_nodes(before,after,fill=label);ch=unique(after)[label];assert ch['visibleFillMedian']==list(bytes.fromhex(op['color'][1:])),'Exact fill color not achieved';want=rk
            elif kind=='bold':
                same_nodes(before,after,bold=label);ch=unique(after)[label];assert ch['textDarkPixels']>=1.16*q['textDarkPixels'],'Visible text stroke weight not increased';want=rk
            else:
                same_nodes(before,after);want=rk|{(label,otherkey)} if kind=='addEdge' else rk-{(label,otherkey)}
            if ak==want and len(after['ambiguousVisibleInk'])<=len(before['ambiguousVisibleInk']):
                rec['graphVerification']='standard_current_pixel_graph_delta'
            elif kind=='addEdge' and selected_rgb is not None and self.crossing_verifier is not None:
                # Only a *newly attached* selected connector, exact source/target
                # highlights and additive pixel proof can justify this ambiguity.
                # Do not invent graph state or make ambiguous old deletion legal.
                evidence=self.crossing_verifier(brgb,selected_rgb,argb,before,after,op['sourceLabel'],op['targetLabel'],rec.get('actualSourceAnchorGreenPixels',0),rec.get('actualTargetConnectionBluePixels',0))
                rec['selectedConnectorEvidence']=evidence
                assert evidence.get('ok') is True,'Selected connector evidence inconclusive; strict rollback'
                rec['graphVerification']='selected_endpoint_and_additive_ink'
            else:raise AssertionError('Visible directed graph delta disagrees with typed action')
            rec['ok']=True;rec['actualPhysicalEditCommitted']=True;self.verified+=1
            if stable:self.stable.pop(stable_key(cmd),None)
        except (ValueError,AssertionError,RuntimeError) as ex:
            rec['ok']=False;rec['reason']=str(ex)[:180]
            if self.drag:self.h.key('Escape');self.h.page.mouse.up();self.drag=False
            if before is not None:
                try:
                    self.h.key('Escape');self.deselect(before);cur,crgb=self.observe()
                    def equivalent(a,b,x,y):
                        try:same_nodes(a,b);return edge_set(a)==edge_set(b) and len(a['ambiguousVisibleInk'])==len(b['ambiguousVisibleInk']) and bool(np.count_nonzero(np.any(document_pixels(x,a)!=document_pixels(y,b),axis=2))<180)
                        except (AssertionError,ValueError):return False
                    if not equivalent(before,cur,brgb,crgb) and acted and version==self.version and not self.revoked:
                        for j in range(max(1,rec.get('nativeSubedits',1))):
                            if equivalent(before,cur,brgb,crgb):break
                            self.h.key('Control+z');self.undos+=1;rec['undoSent']=True;self.h.wait(160);self.deselect(before);cur,crgb=self.observe(self.out/f'edit{rec["seq"]:02}-rollback.png')
                    rec['rollbackVisuallyVerified']=equivalent(before,cur,brgb,crgb)
                except Exception:rec['rollbackVisuallyVerified']=False
                if not rec.get('rollbackVisuallyVerified'):
                    self.revoked=True;self.version+=1;self.stable.clear();rec['haltedUnverifiedPhysicalChange']=True
        finally:
            if self.drag:self.h.page.mouse.up();self.drag=False
            rec['actualCompletedNs']=now();rec['actualElapsedMs']=ms(now()-t);self.logs.append(rec)
        return rec
