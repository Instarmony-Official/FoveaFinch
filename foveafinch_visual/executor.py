"""Shared bounded visual macro executor, locally verified current user anchors.

Profile-specific *visible affordance* checks are transparent; all physical
operations are ordinary local mouse/key/drag/text. No native export read here,
no graph solve, DOM, name-to-coordinate inference or whole-canvas equality.
"""
import math,copy,time
import cv2,numpy as np
from PIL import Image
from pathlib import Path
from foveafinch_sdk.contracts import require,ContractError
from .anchors import crop,center,same,now,ms,digest
from .contracts import scope_check
def label_pixels(rgb,b):
    x,y,r,d=b;g=cv2.cvtColor(rgb[y+5:d-5,x+5:r-5],cv2.COLOR_RGB2GRAY);return int((g<125).sum())
def selection_blue(rgb,b,inside=False):
    x,y,r,d=b
    if inside:
        z=rgb[y+5:d-5,x+5:r-5].astype(np.int16)
        return int(((z[:,:,2]-z[:,:,0]>100)&(z[:,:,2]>155)&(z[:,:,0]<100)&(z[:,:,1]<145)).sum())
    z=rgb[max(0,y-5):d+6,max(0,x-5):r+6].astype(np.int16);m=(z[:,:,2]>180)&(z[:,:,1]>120)&(z[:,:,2]-z[:,:,0]>80);e=np.ones_like(m);e[11:-11,11:-11]=False;return int((m&e).sum())
def enclosed_white(rgb,box):
    x,y,r,b=box;u,v=center(box)
    if not np.all(rgb[y:b,x:r]==255):return False
    # Connected actual white component must be wholly in the user-selected
    # visible bounded interior, not the background or a neighboring label.
    # Restrict to actual visible classic native workspace, and reject border.
    cx,cy,cr,cb=60,21,1023,697
    if not(cx+2<=x<u<r<=cr-2 and cy+2<=y<v<b<=cb-2):return False
    m=np.ascontiguousarray((rgb[cy:cb,cx:cr]==255).all(2).astype(np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(m,connectivity=4);idx=l[v-cy,u-cx]
    if idx==0:return False
    a,d,w,h,p=st[idx];return [int(a+cx),int(d+cy),int(a+w+cx),int(d+h+cy)]==box and p==(r-x)*(b-y)

def blank_deselect(rgb,rows):
    """Find a visibly empty gray/white canvas patch, not a named object."""
    h,w=rgb.shape[:2]
    for y in range(130,min(870,h-130),64):
        for x in range(340,min(1190,w-350),64):
            b=[x-17,y-17,x+18,y+18]
            if any(b[0]<q['box'][2]+12 and b[2]>q['box'][0]-12 and b[1]<q['box'][3]+12 and b[3]>q['box'][1]-12 for q in rows.values()):continue
            z=crop(rgb,b).astype(np.int16)
            if z.min()>=230 and np.max(z.max(2)-z.min(2))<=3 and np.count_nonzero(z[:,:,0]>=250)>.45*z.shape[0]*z.shape[1]:return [x,y],b,z.astype(np.uint8)
    raise ContractError('No visible safe blank canvas patch to deselect')

class Executor:
    def __init__(self,app,anchors,ledger,out,publish):
        self.app=app;self.anchors=anchors;self.ledger=ledger;self.out=Path(out);self.publish=publish
    def snap(self):
        a=now();rgb=self.app.frame();t=now();return rgb,t,ms(t-a)
    def _live(self,q):
        l=self.ledger.snapshot();c=l['checking']
        require(self.app.owned() and not l['cancelled'] and not l['halted'] and l['running'] and c and c['id']==q['id'] and c['version']==l['version']==q['version'],'Ticket is stale, cancelled, paused, or outside owned native context')
        return scope_check(q['operation'],self.anchors.rows,self.app.capabilities)
    def execute(self,q):
        t=now();op=q['operation'];r={'ticketId':q['id'],'version':q['version'],'operation':op,'command':op,'authorizedStableAfterRevision':q['origin']=='explicit_user_retention','actualStartedNs':t,'physical':False,'actualInputEvents':0}
        folder=self.out/'edits'/q['id'];folder.mkdir(parents=True,exist_ok=False)
        acted=False
        try:
            anchor=self._live(q);before,receipt,cap=self.snap();self.anchors.prove(op['target'],before)
            box=anchor['box'];pt=center(box);kind=op['op'];r['actualReceiptNs']=receipt;r['actualCaptureMs']=cap;r['targetProofSha256']=anchor['proofSha256'];r['actualCurrentTargetBox']=box
            if kind=='hold':raise ContractError('User-approved HOLD: no physical action')
            if self.app.name=='drawio':blank,blank_box,blank_patch=blank_deselect(before,self.anchors.rows)
            if kind in ('rename','bold'):
                old=self.app.visible_label(before,box);require(old['label'].casefold()==anchor['label'].casefold() and old['confidence']>=.68,'Current visible label does not match explicit confirmed label')
                r['actualBeforeLabel']=old['label']
            if kind=='mark':
                require(enclosed_white(before,box),'Approved white region not a fully enclosed connected visible interior; select precise status box')
                self.app.paint_chrome.assert_anchor(before,'classic-image',.86)
                col=[255,0,0] if op['color']=='red' else [0,255,0];swatch=[73,730] if op['color']=='red' else [105,730]
                x,y=swatch;require(np.all(before[y-2:y+3,x-2:x+3]==col),'Visible exact authorized palette color unavailable')
            if kind=='drag':
                dest=self.anchors.prove(op['destination'],before);target=center(dest['box'])
                zz=crop(before,dest['box']).astype(np.int16);require(zz.min()>=230 and np.max(zz.max(2)-zz.min(2))<=3,'Approved drag destination is not visibly blank')
                move_box=[box[0]+target[0]-pt[0],box[1]+target[1]-pt[1],box[2]+target[0]-pt[0],box[3]+target[1]-pt[1]]
                require(move_box[0]>=dest['box'][0] and move_box[1]>=dest['box'][1] and move_box[2]<=dest['box'][2] and move_box[3]<=dest['box'][3],'Destination must be an approved visible blank rectangle large enough for the entire target')
                r['actualApprovedDestination']=dest['box'];r['requestedNewBox']=move_box
            # Non-overlapping approved anchors are the normal scope. Other
            # anchor crops are independently checked after each effect.
            other={k:v['patch'].copy() for k,v in self.anchors.rows.items() if k!=op['target'] and not(kind=='drag' and k==op['destination'])}
            # Keep exact fresh current pixels, timestamp and actual status proof.
            Image.fromarray(before).save(folder/'before.png')
            self._live(q);r['actualGuardReadyNs']=now()
            # Re-capture before admission if evidence writing took too long.
            if ms(now()-receipt)>250:
                before,receipt,cap=self.snap();self.anchors.prove(op['target'],before);r.update(actualReceiptNs=receipt,actualCaptureMs=cap)
                if kind=='mark':require(enclosed_white(before,box),'Status target changed during save')
                if kind=='drag':self.anchors.prove(op['destination'],before)
            r['actualAdmissionNs']=self.ledger.admit(q['id'],q['version']);r['actualFirstInputNs']=now();r['physical']=True;acted=True
            def click(p):self.app.click(*p);r['actualInputEvents']+=1
            def key(k):self.app.key(k);r['actualInputEvents']+=1
            if kind=='rename':
                self.app.double_click(*pt);r['actualInputEvents']+=1
                require(selection_blue(self.app.frame(),box,True)>=35,'Visible text editing selection missing')
                key('Control+a');self.app.text(op['newLabel']);r['actualInputEvents']+=1;key('Control+Enter');key('Escape')
            elif kind=='bold':
                click(pt);require(selection_blue(self.app.frame(),box)>=40,'Exact visible selection outline absent');key('Control+b');key('Escape')
            elif kind=='mark':
                # Visible profile control affordances, no hidden app state.
                click([40,56]);click(swatch);cur=self.app.frame()
                require(np.all(cur[716:721,14:19]==col),'Selected foreground palette color not visually confirmed')
                self.anchors.prove(op['target'],cur);require(enclosed_white(cur,box),'Current enclosed status proof changed after tool setup')
                click(pt)
            elif kind=='drag':
                self.app.drag(pt,target);r['actualInputEvents']+=1;key('Escape')
            elif kind=='click':click(pt);key('Escape')
            if self.app.name=='drawio':
                cur=self.app.frame();require(same(crop(cur,blank_box),blank_patch),'Previously visible blank deselection patch changed')
                click(blank)
            self.app.wait(110);after,_,_=self.snap();Image.fromarray(after).save(folder/'after.png')
            if kind=='rename':
                v=self.app.visible_label(after,box);require(v['label'].casefold()==op['newLabel'].casefold() and v['confidence']>=.68,'Actual visible renamed label not verified');r['actualAfterLabel']=v['label']
            elif kind=='bold':
                v=self.app.visible_label(after,box);require(v['label'].casefold()==anchor['label'].casefold() and v['confidence']>=.68,'Actual bold label text changed')
                a,b=label_pixels(before,box),label_pixels(after,box);require(b>=a*1.12 and b>a+5,'Actual visible stroke weight not increased');r['actualDarkPixels']=[a,b]
            elif kind=='mark':require(np.all(crop(after,box)==col),'Actual approved visible interior is not expected color')
            elif kind=='drag':
                require(same(crop(after,move_box),crop(before,box)) and not same(crop(after,box),crop(before,box)),'Relocated exact visible patch not verified; hold for developer review')
                # Destination was an explicitly approved blank. No silent
                # persistent reuse of it after it contains the moved object.
                self.anchors.rows[op['destination']]['proofState']='HOLD: destination consumed; reconfirm'
            elif kind=='click':require(same(crop(after,box),crop(before,box)),'Explicit local click changed selected patch; hold for review')
            for id,patch in other.items():
                require(same(patch,crop(after,self.anchors.rows[id]['box'])),'Unrelated confirmed anchor changed; stop for user review')
            self.anchors.update_verified(op['target'],after,label=op['newLabel'] if kind=='rename' else None,box=move_box if kind=='drag' else None)
            r['ok']=True;r['verifiedEffect']='current_relevant_pixel_proof'
            self.publish(after)
        except Exception as ex:
            r['ok']=False;r['reason']=str(ex)[:200] if isinstance(ex,(ContractError,ValueError,AssertionError,RuntimeError)) else type(ex).__name__
            # If a physical macro began and proof failed, no automatic retry
            # or undo. Explicitly halt and show current actual visible state.
            if acted:r['haltedUnverifiedPhysicalChange']=True
            try:self.publish(self.app.frame())
            except Exception:pass
        finally:r['actualCompletedNs']=now();r['actualElapsedMs']=ms(r['actualCompletedNs']-t)
        return r
