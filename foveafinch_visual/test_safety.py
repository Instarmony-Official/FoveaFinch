"""Offline synthetic visual-scope and admission fault tests.

No browser, native application, model, real input or network. The synthetic app
records any attempted physical primitive and deliberately raises before it can
do anything. Tests assert that invalid visual proofs never reach admission.
"""
import copy,tempfile,unittest
from pathlib import Path
import numpy as np
from foveafinch_sdk.contracts import ContractError
from foveafinch_sdk.ledger import TicketLedger,now
from .anchors import Anchors,rect
from .contracts import OPS,validate_operations,scope_check
from .executor import Executor,enclosed_white
from .session import VisualSession

W,H=1024,768
CAPS=list(OPS)
TARGET=[120,110,200,150]
WHITE=[166,163,238,222]
DEST=[380,140,510,240]

def frame():
    a=np.full((H,W,3),194,dtype=np.uint8)
    a[21:697,60:1023]=[252,252,252]
    a[110:150,120:200]=[180,205,231]
    a[120:136,130:168]=[25,38,49]
    a[157:228,160:244]=[25,38,49]
    a[163:222,166:238]=255
    a[728:733,71:76]=[255,0,0]
    a[728:733,103:108]=[0,255,0]
    return a

def conf(store,im,id='Target',box=None,allowed=None,fresh=None,replace=False,name='Target',frame_id=1,version=1,selection=12):
    return store.confirm(im,im if fresh is None else fresh,frame_id,version,id,name,box if box is not None else TARGET,allowed if allowed is not None else ['click'],CAPS,replace,selection)

class SyntheticChrome:
    def __init__(self,valid=True):self.valid=valid
    def assert_anchor(self,*args):
        if not self.valid:raise ContractError('Synthetic visible chrome proof mismatch')

class SyntheticApp:
    """No native input implementation; any physical call is an observable test failure."""
    def __init__(self,image,owned=True,label='Target',confidence=.99,chrome=True,name='drawio'):
        self.im=image.copy();self.is_owned=owned;self.label=label;self.confidence=confidence;self.name=name
        self.capabilities=CAPS.copy();self.paint_chrome=SyntheticChrome(chrome);self.attempted=[]
    def owned(self):return self.is_owned
    def frame(self):return self.im.copy()
    def visible_label(self,rgb,b):return {'label':self.label,'confidence':self.confidence}
    def _forbid(self,*a):
        self.attempted.append(a)
        raise AssertionError('Synthetic input trap: no actual native input exists')
    click=double_click=key=text=drag=wait=_forbid

class GrammarFaults(unittest.TestCase):
    def reject(self,rows):
        with self.assertRaises(ContractError):validate_operations(rows)
    def test_not_array(self):self.reject({'op':'click','target':'Target'})
    def test_empty(self):self.reject([])
    def test_too_many(self):self.reject([{'op':'click','target':f'T{i}'} for i in range(9)])
    def test_unknown_shell_capability(self):self.reject([{'op':'exec','target':'Target'}])
    def test_extra_coordinate_field(self):self.reject([{'op':'click','target':'Target','xy':[1,2]}])
    def test_missing_rename_label(self):self.reject([{'op':'rename','target':'Target'}])
    def test_rename_control_character(self):self.reject([{'op':'rename','target':'Target','newLabel':'bad\ntext'}])
    def test_rename_non_plain_text(self):self.reject([{'op':'rename','target':'Target','newLabel':'<script>'}])
    def test_rename_overlength(self):self.reject([{'op':'rename','target':'Target','newLabel':'A'*37}])
    def test_bold_false(self):self.reject([{'op':'bold','target':'Target','bold':False}])
    def test_bold_integer_true(self):self.reject([{'op':'bold','target':'Target','bold':1}])
    def test_mark_unapproved_color(self):self.reject([{'op':'mark','target':'Target','color':'blue'}])
    def test_drag_self(self):self.reject([{'op':'drag','target':'Target','destination':'Target'}])
    def test_destination_missing(self):self.reject([{'op':'drag','target':'Target'}])
    def test_target_path_injection(self):self.reject([{'op':'click','target':'../target'}])
    def test_target_non_ascii(self):self.reject([{'op':'click','target':'目标'}])
    def test_duplicate_exact(self):self.reject([{'op':'hold','target':'Target'}]*2)

class AnchorFaults(unittest.TestCase):
    def setUp(self):self.a=Anchors();self.im=frame()
    def test_rectangle_edge(self):
        with self.assertRaises(ContractError):rect([0,110,200,150],self.im.shape)
    def test_rectangle_boolean(self):
        with self.assertRaises(ContractError):rect([True,110,200,150],self.im.shape)
    def test_rectangle_float(self):
        with self.assertRaises(ContractError):rect([120.0,110,200,150],self.im.shape)
    def test_rectangle_too_small(self):
        with self.assertRaises(ContractError):rect([120,110,125,115],self.im.shape)
    def test_rectangle_too_large(self):
        with self.assertRaises(ContractError):rect([120,110,800,450],self.im.shape)
    def test_changed_viewport_rejected(self):
        with self.assertRaises(ContractError):conf(self.a,self.im,fresh=self.im[:700])
        self.assertEqual(self.a.rows,{})
    def test_changed_selected_pixel_rejected(self):
        fresh=self.im.copy();fresh[120,140,0]^=1
        with self.assertRaises(ContractError):conf(self.a,self.im,fresh=fresh)
        self.assertEqual(self.a.rows,{})
    def test_outside_change_not_silent_rebind(self):
        # A change unrelated to the exact confirmed rectangle is not a target change.
        fresh=self.im.copy();fresh[300,300]=0
        q=conf(self.a,self.im,fresh=fresh)
        self.assertEqual(q['box'],TARGET);self.assertNotIn('patch',q)
    def test_no_permissions(self):
        with self.assertRaises(ContractError):conf(self.a,self.im,allowed=[])
    def test_duplicate_permissions(self):
        with self.assertRaises(ContractError):conf(self.a,self.im,allowed=['click','click'])
    def test_unknown_permission(self):
        with self.assertRaises(ContractError):conf(self.a,self.im,allowed=['shell'])
    def test_mark_nonwhite(self):
        with self.assertRaises(ContractError):conf(self.a,self.im,allowed=['mark'])
    def test_invalid_selection_time(self):
        for x in (float('nan'),-1,600001,True):
            with self.subTest(selection=x),self.assertRaises(ContractError):conf(self.a,self.im,selection=x)
    def test_replacement_requires_explicit_flag(self):
        conf(self.a,self.im)
        with self.assertRaises(ContractError):conf(self.a,self.im)
    def test_replace_missing_target_rejected(self):
        with self.assertRaises(ContractError):conf(self.a,self.im,replace=True)
    def test_moved_target_does_not_follow_pixels(self):
        conf(self.a,self.im);fresh=self.im.copy()
        fresh[300:340,400:480]=fresh[110:150,120:200];fresh[110:150,120:200]=[224,224,217]
        with self.assertRaises(ContractError):self.a.prove('Target',fresh)
        self.assertIn('HOLD',self.a.rows['Target']['proofState'])
        self.assertEqual(self.a.rows['Target']['box'],TARGET)
    def test_exact_same_pixels_do_not_rearm_after_hold_without_reconfirm(self):
        """Regression: once declared changed/reconfirm, a silent visual return must not restore authority."""
        conf(self.a,self.im);fresh=self.im.copy();fresh[130,135]=0
        with self.assertRaises(ContractError):self.a.prove('Target',fresh)
        with self.assertRaises(ContractError):self.a.prove('Target',self.im)
    def test_consumed_destination_cannot_silently_rearm(self):
        """Regression: an explicitly consumed destination must stay unconfirmed even if pixels return."""
        conf(self.a,self.im,id='Destination',box=DEST,allowed=['click'])
        self.a.rows['Destination']['proofState']='HOLD: destination consumed; reconfirm'
        with self.assertRaises(ContractError):self.a.prove('Destination',self.im)
    def test_explicit_reconfirmation_after_change(self):
        conf(self.a,self.im);fresh=self.im.copy();fresh[130,135]=0
        with self.assertRaises(ContractError):self.a.prove('Target',fresh)
        q=conf(self.a,fresh,replace=True,version=2)
        self.assertEqual(q['version'],2);self.assertEqual(self.a.prove('Target',fresh)['proofState'],'current_exact_pixels')
    def test_unknown_scope_target(self):
        with self.assertRaises(ContractError):scope_check({'op':'click','target':'Missing'},self.a.rows,CAPS)
    def test_operation_not_authorized(self):
        conf(self.a,self.im,allowed=['click'])
        with self.assertRaises(ContractError):scope_check({'op':'rename','target':'Target','newLabel':'Next'},self.a.rows,CAPS)
    def test_app_capability_not_available(self):
        conf(self.a,self.im,allowed=['click'])
        with self.assertRaises(ContractError):scope_check({'op':'click','target':'Target'},self.a.rows,['hold'])
    def test_unconfirmed_destination(self):
        conf(self.a,self.im,allowed=['drag'])
        with self.assertRaises(ContractError):scope_check({'op':'drag','target':'Target','destination':'Destination'},self.a.rows,CAPS)
    def test_destination_without_click_scope(self):
        conf(self.a,self.im,allowed=['drag']);conf(self.a,self.im,id='Destination',box=DEST,allowed=['hold'])
        with self.assertRaises(ContractError):scope_check({'op':'drag','target':'Target','destination':'Destination'},self.a.rows,CAPS)

class WhiteComponentFaults(unittest.TestCase):
    def test_exact_interior(self):self.assertTrue(enclosed_white(frame(),WHITE))
    def test_partial_interior(self):self.assertFalse(enclosed_white(frame(),[170,167,232,218]))
    def test_border_included(self):self.assertFalse(enclosed_white(frame(),[160,157,244,228]))
    def test_one_pixel_nonwhite(self):
        im=frame();im[190,190]=[254,255,255];self.assertFalse(enclosed_white(im,WHITE))
    def test_white_component_extends_outside(self):
        im=frame();im[190,238:260]=255;self.assertFalse(enclosed_white(im,WHITE))
    def test_white_region_touches_workspace_edge(self):
        im=frame();im[21:60,60:90]=255;self.assertFalse(enclosed_white(im,[60,21,90,60]))
    def test_unbounded_canvas_background(self):
        im=frame();im[21:697,60:1023]=255;self.assertFalse(enclosed_white(im,WHITE))
    def test_white_hole_disqualifies_component(self):
        im=frame();im[180:184,180:184]=0;self.assertFalse(enclosed_white(im,WHITE))

class SyntheticAdmissionFaults(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.out=Path(self.tmp.name);self.im=frame();self.a=Anchors()
        self.l=TicketLedger('Synthetic proof-only goal',max_actions=8,validator=validate_operations)
    def tearDown(self):self.tmp.cleanup()
    def ticket(self,op):
        p=self.l.propose([op],self.l.version,'manual_supplied');self.l.authorize(p['id'],self.l.version);self.l.start();q=self.l.dispatch();self.assertIsNotNone(q);return q
    def denied(self,q,app,expected):
        result=Executor(app,self.a,self.l,self.out,lambda _:None).execute(q)
        self.assertFalse(result['ok']);self.assertFalse(result['physical'],result)
        self.assertEqual(result['actualInputEvents'],0);self.assertEqual(app.attempted,[])
        self.assertEqual(self.l.admissions,0)
        self.assertIn(expected,result['reason'],result)
        return result
    def test_unowned_app(self):
        conf(self.a,self.im);q=self.ticket({'op':'click','target':'Target'})
        self.denied(q,SyntheticApp(self.im,owned=False),'stale, cancelled, paused')
    def test_target_disappeared(self):
        conf(self.a,self.im);q=self.ticket({'op':'click','target':'Target'});f=self.im.copy();f[110:150,120:200]=0
        self.denied(q,SyntheticApp(f),'Current visual target differs')
    def test_rename_label_mismatch(self):
        conf(self.a,self.im,allowed=['rename']);q=self.ticket({'op':'rename','target':'Target','newLabel':'Next'})
        self.denied(q,SyntheticApp(self.im,label='Other'),'Current visible label does not match')
    def test_rename_low_confidence(self):
        conf(self.a,self.im,allowed=['rename']);q=self.ticket({'op':'rename','target':'Target','newLabel':'Next'})
        self.denied(q,SyntheticApp(self.im,confidence=.67),'Current visible label does not match')
    def test_bold_label_mismatch(self):
        conf(self.a,self.im,allowed=['bold']);q=self.ticket({'op':'bold','target':'Target','bold':True})
        self.denied(q,SyntheticApp(self.im,label='Other'),'Current visible label does not match')
    def test_hold_is_no_physical_input(self):
        conf(self.a,self.im,allowed=['hold']);q=self.ticket({'op':'hold','target':'Target'})
        self.denied(q,SyntheticApp(self.im),'User-approved HOLD')
    def test_mark_partial_component(self):
        conf(self.a,self.im,box=[170,167,232,218],allowed=['mark']);q=self.ticket({'op':'mark','target':'Target','color':'red'})
        self.denied(q,SyntheticApp(self.im,name='jspaint'),'fully enclosed connected visible interior')
    def test_mark_chrome_invalid(self):
        conf(self.a,self.im,box=WHITE,allowed=['mark']);q=self.ticket({'op':'mark','target':'Target','color':'red'})
        self.denied(q,SyntheticApp(self.im,chrome=False,name='jspaint'),'Synthetic visible chrome proof mismatch')
    def test_mark_palette_wrong(self):
        conf(self.a,self.im,box=WHITE,allowed=['mark']);q=self.ticket({'op':'mark','target':'Target','color':'red'});f=self.im.copy();f[728:733,71:76]=[254,0,0]
        self.denied(q,SyntheticApp(f,name='jspaint'),'Visible exact authorized palette color unavailable')
    def test_destination_changed(self):
        conf(self.a,self.im,allowed=['drag']);conf(self.a,self.im,id='Destination',box=DEST,allowed=['click']);q=self.ticket({'op':'drag','target':'Target','destination':'Destination'})
        f=self.im.copy();f[160,400]=0;self.denied(q,SyntheticApp(f),'Current visual target differs')
    def test_destination_too_small(self):
        conf(self.a,self.im,allowed=['drag']);conf(self.a,self.im,id='Destination',box=[400,150,440,180],allowed=['click']);q=self.ticket({'op':'drag','target':'Target','destination':'Destination'})
        self.denied(q,SyntheticApp(self.im),'large enough for the entire target')
    def test_destination_contains_visible_ink_no_admission(self):
        """Regression: click-authorized region is not automatically blank drag authority."""
        f=self.im.copy();f[165:210,420:470]=[24,39,55]
        conf(self.a,f,allowed=['drag']);conf(self.a,f,id='Destination',box=DEST,allowed=['click']);q=self.ticket({'op':'drag','target':'Target','destination':'Destination'})
        self.denied(q,SyntheticApp(f),'not visibly blank')
    def test_permission_narrowed_after_proposal(self):
        conf(self.a,self.im);q=self.ticket({'op':'click','target':'Target'});self.a.rows['Target']['allowed']=['hold']
        self.denied(q,SyntheticApp(self.im),'outside explicit target capability scope')
    def test_cancel_after_dispatch_before_proof(self):
        conf(self.a,self.im);q=self.ticket({'op':'click','target':'Target'});self.l.cancel()
        self.denied(q,SyntheticApp(self.im),'stale, cancelled, paused')
    def test_pause_after_dispatch_before_proof(self):
        conf(self.a,self.im);q=self.ticket({'op':'click','target':'Target'});self.l.pause()
        self.denied(q,SyntheticApp(self.im),'stale, cancelled, paused')
    def test_old_ticket_after_revision(self):
        conf(self.a,self.im);q=self.ticket({'op':'click','target':'Target'});self.l.revise('New scope',[],False)
        self.denied(q,SyntheticApp(self.im),'stale, cancelled, paused')
    def test_no_visible_blank_deselection_patch(self):
        f=self.im.copy();f[100:650,300:760]=[50,50,50]
        conf(self.a,f);q=self.ticket({'op':'click','target':'Target'})
        self.denied(q,SyntheticApp(f),'No visible safe blank canvas patch')

class SyntheticDisplayedFrameFaults(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name)
        self.s=VisualSession(p/'session','drawio',p/'unused-fixture','Synthetic confirmation goal')
        self.s.status='ready';self.im=frame();self.s._publish(self.im)
    def tearDown(self):self.tmp.cleanup()
    def data(self,**kw):
        d={'frameId':self.s.frame_id,'version':self.s.ledger.version,'id':'Target','label':'Target','box':TARGET,'allowed':['click'],'replace':False,'selectionMs':10}
        d.update(kw);return d
    def test_missing_display_frame(self):
        with self.assertRaises(ContractError):self.s._confirm_worker(SyntheticApp(self.im),self.data(frameId=999))
        self.assertEqual(self.s.anchors.rows,{})
    def test_old_version_selection(self):
        d=self.data();self.s.ledger.revise('New scope',[],False)
        with self.assertRaises(ContractError):self.s._confirm_worker(SyntheticApp(self.im),d)
    def test_displayed_pixel_changed_before_confirmation(self):
        d=self.data();fresh=self.im.copy();fresh[130,135]=0;self.s._publish(fresh)
        with self.assertRaises(ContractError):self.s._confirm_worker(SyntheticApp(fresh),d)
    def test_cached_display_frame_evicted(self):
        d=self.data()
        for i in range(10):
            f=self.im.copy();f[300,300]=i;self.s._publish(f)
        with self.assertRaises(ContractError):self.s._confirm_worker(SyntheticApp(self.im),d)
    def test_pending_proposal_blocks_confirmation(self):
        self.s.ledger.propose([{'op':'click','target':'Target'}],1)
        with self.assertRaises(ContractError):self.s._confirm_worker(SyntheticApp(self.im),self.data())
    def test_queued_ticket_blocks_confirmation(self):
        p=self.s.ledger.propose([{'op':'click','target':'Target'}],1);self.s.ledger.authorize(p['id'],1)
        with self.assertRaises(ContractError):self.s._confirm_worker(SyntheticApp(self.im),self.data())
    def test_explicit_reconfirmation_invalidates_version(self):
        self.s._confirm_worker(SyntheticApp(self.im),self.data())
        q=self.s._confirm_worker(SyntheticApp(self.im),self.data(replace=True,label='Updated target'))
        self.assertEqual(self.s.ledger.version,2);self.assertEqual(q['version'],2);self.assertEqual(q['label'],'Updated target')
        with self.assertRaises(ContractError):self.s.prepare([{'op':'click','target':'Target'}],1,'manual_supplied')

if __name__=='__main__':unittest.main(verbosity=2)
