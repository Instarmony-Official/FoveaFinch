"""Actual ordinary local native bucket primitive, scoped to confirmed status boxes."""
from pathlib import Path
import numpy as np, time
from PIL import Image
from editor_lab.pixels import Anchors
from .observer import Observer,IdentityLease,authorize,CANVAS,now,ms,stable_rgb_equal
SWATCH={(255,0,0):(73,730),(0,255,0):(105,730)}
def snapshot(e):
    a=now();rgb=e.frame();b=now();return rgb,b,ms(b-a)
def owned(e):
    return not e.stopped and not e.page.is_closed() and len(e.ctx.pages)==1 and e.ctx.pages[0]==e.page and e.page.url.startswith(e.host.origin+'/')
def select_fill(e,color):
    assert tuple(color) in SWATCH and owned(e)
    ux,uy=SWATCH[tuple(color)]
    # Use actual visible classic UI anchors and exact swatches.
    v=e.frame();Anchors().assert_anchor(v,'classic-image',.86);assert np.all(v[uy-2:uy+3,ux-2:ux+3]==color),'Exact palette swatch unavailable'
    e.click(40,56);e.click(ux,uy)
    # The active foreground swatch is visible in the palette box.
    v=e.frame();assert np.all(v[716:721,14:19]==color),'Exact selected foreground color not visibly confirmed'
    return True

def fill(e,o,l,label,color,version,current,allowed,out,operatorOwns=False):
    start=now();r={'label':label,'color':color,'version':version,'actualStartedNs':start,'physical':False}
    try:
        if operatorOwns or not owned(e) or version!=current or label not in allowed or label in l.retired:raise RuntimeError('No authorized owned candidate')
        # Selection of tools and color does not alter raster. Revalidate after.
        select_fill(e,color)
        rgb,receipt,cap=snapshot(e);obs=l.update(o.observe(rgb,receipt));q=authorize(obs,label,version,current,allowed,focused=owned(e),retired=l.retired,operatorOwns=operatorOwns)
        r.update(actualReceiptNs=receipt,captureMs=cap,actualCandidateReadyNs=now(),candidate=q,observationMs=obs['observationMs'])
        if q is None:raise RuntimeError('Fresh exact current status proof unavailable')
        x,y,b,d=q['statusBox'];u,v=q['point'];assert np.all(rgb[y:d,x:b]==255)
        Image.fromarray(rgb).save(Path(out)/'before.png')
        # Capture/proof had a finite deadline; image save must not admit stale.
        if authorize(obs,label,version,current,allowed,focused=owned(e),retired=l.retired,operatorOwns=operatorOwns) is None:
            # A slow evidence write does not justify stale mutation; fresh proof.
            rgb,receipt,cap=snapshot(e);obs=l.update(o.observe(rgb,receipt));q=authorize(obs,label,version,current,allowed,focused=owned(e),retired=l.retired,operatorOwns=operatorOwns)
            if q is None:raise RuntimeError('Fresh recheck denied')
            x,y,b,d=q['statusBox'];u,v=q['point'];r.update(actualReceiptNs=receipt,captureMs=cap,actualCandidateReadyNs=now(),candidate=q,observationMs=obs['observationMs'],freshRecheck=True)
        # Actual mutation boundary; no DOM, hidden graph or native file.
        assert owned(e);e.allow()
        r['actualFirstInputNs']=now();r['physical']=True;e.page.mouse.click(u,v);e.page.wait_for_timeout(100)
        a,_,_=snapshot(e);Image.fromarray(a).save(Path(out)/'after.png')
        cx,cy,cr,cb=CANVAS;expect=rgb[cy:cb,cx:cr].copy();expect[y-cy:d-cy,x-cx:b-cx]=color
        actual=a[cy:cb,cx:cr]
        if not stable_rgb_equal(expect,actual) or not np.all(actual[y-cy:d-cy,x-cx:b-cx]==color):raise RuntimeError('Actual visible raster status proof disagrees')
        aa=l.update(o.observe(a));zz=aa['eligible'].get(label)
        if zz is None or zz['statusRgb']!=list(color):raise RuntimeError('Post edit target identity not verified')
        r['ok']=True
    except (AssertionError,ValueError,RuntimeError) as ex:r['ok']=False;r['reason']=str(ex)[:160]
    finally:r['actualCompletedNs']=now();r['elapsedMs']=ms(r['actualCompletedNs']-start)
    return r

def save_png(e,out):
    # Recorder after policy has stopped. Independent native scorer later.
    a=Anchors();a.assert_anchor(e.frame(),'classic-file',.86);e.key('Control+Shift+s');a.assert_anchor(e.frame(),'save-title',.90)
    a.assert_anchor(e.frame(),'save-png',.90);e.click(480,375);e.key('Control+a');e.text('foveafinch-output')
    f=e.capture('save-dialog');a.assert_anchor(f,'save-png',.90);a.assert_anchor(f,'save-button',.90);e.click(695,377)
    return e.finish_download()
