"""Native B3 operator navigation extracted from actual visible official controls.
No gameplay key input, DOM, app implementation, hidden state or score reads.
"""
import asyncio,hashlib,statistics,json
from pathlib import Path
from .host import session,ROOT,shot,Stream,rgb,ns,sha,write
async def prepare(p,level,out):
    # Real observed official task card/settings; normal pointer.
    await p.mouse.click(189,528);await asyncio.sleep(.25)
    await p.mouse.click(579,664);await asyncio.sleep(.16)
    await p.mouse.click(500,243);await asyncio.sleep(.1) # Agent
    await p.mouse.click(389,430);await asyncio.sleep(.1) # Single
    await p.mouse.click([189,239,289,339,389][level-1],542);await asyncio.sleep(.12)
    await shot(p,out/'settings.png')
    await p.mouse.click(1074,125);await asyncio.sleep(.2)
    await shot(p,out/'prep.png')
async def capture(level,out,duration=30,sample_ms=100,export=False):
    out.mkdir(exist_ok=False,parents=True);(out/'frames').mkdir();video_dir=out/'recordings';video_dir.mkdir();video=None
    async with session(video_dir) as (ctx,p,blocked,errors):
        video=p.video
        await prepare(p,level,out)
        start_button_ns=ns();await p.mouse.click(640,590);await asyncio.sleep(.25);await shot(p,out/'reel-ready.png')
        # The official Agent instruction and observed SILENT REEL view explicitly
        # require clicking the separate visible Play button; no pad or key inputs.
        from PIL import Image
        import numpy as np
        settled=np.asarray(Image.open(out/'reel-ready.png').convert('RGB'));reference=np.asarray(Image.open(ROOT/'proof/arena38-dev-l1/end.png').convert('RGB'))
        a=settled[235:315,353:926].astype('int16');b=reference[235:315,353:926].astype('int16')
        def gold(z):return (z[:,:,0]>190)&(z[:,:,1]>160)&(z[:,:,2]>100)&(z[:,:,0]>z[:,:,2]+20)
        x,y=gold(a),gold(b);assert (x&y).sum()/max(1,(x|y).sum())>.95,'Actual visible SILENT REEL glyph proof missing'
        s=Stream(ctx,p);await s.start();rows=[];seen=set();last=-1;nextsave=0
        try:
            t0=ns();await p.mouse.click(640,460);start_return=ns()
            while ns()-t0<duration*1e9:
                f=await s.next(last,.1)
                if f is None:continue
                last=f['seq'];t=ns()
                if f['receiptNs']<t0:continue
                im=rgb(f);rd=sha(im.tobytes());elapsed=(f['receiptNs']-t0)/1e6
                r={'seq':last,'receiptNs':f['receiptNs'],'sourceTimestamp':f['sourceTimestamp'],'elapsedMs':elapsed,'jpegSHA':f['jpegSHA'],'rgbSHA':rd,'decodeHashMs':(ns()-t)/1e6,'newRgb':rd not in seen}
                seen.add(rd)
                if elapsed>=nextsave:
                    pth=out/'frames'/f'{last:06}.jpg';pth.write_bytes(f['raw']);r['file']='frames/'+pth.name;nextsave=elapsed+sample_ms
                rows.append(r)
        finally:await s.close()
        end=ns();await shot(p,out/'end.png')
        meta={'schema':'arena38-native-no-input-capture-v1','level':level,'originalMode':'Advanced Single Official Agent','actualGameplayKeyInputs':0,'actualSharedDesktopInputs':0,'actualModelCalls':0,'mutedHostBrowser':True,'startButtonNs':start_button_ns,'playClickNs':t0,'playClickReturnedNs':start_return,'endNs':end,'wallSec':(end-t0)/1e9,'actualSourceEvents':s.seq,'actualConsumed':len(rows),'uniqueRgb':len(seen),'allWindowDistinctHz':len(seen)/((end-t0)/1e9),'ackCount':s.acks,'overflow':s.overflow,'ackErrors':s.ackErrors,'outsideRequestsBlocked':len(blocked),'pageErrors':errors,'rows':rows}
        write(out/'source-manifest.json',meta)
        # Source input/frames locked before any terminal score or export UI.
        write(out/'source-before-results.json',meta)
        write(out/'source-lock-before-results.json',{'sourceManifestSha256':sha((out/'source-before-results.json').read_bytes()),'actualGameplayKeyInputs':0,'resultOpened':False,'captureStopped':True})
        if export:
            a=np.asarray(Image.open(out/'end.png').convert('RGB'));ref=np.asarray(Image.open(ROOT/'proof/arena38-dev-l5-play/end.png').convert('RGB'))
            # Only visible terminal Results label, independently observed on dev.
            region=(slice(400,441),slice(574,706))
            if np.mean(np.abs(a[region].astype('int16')-ref[region].astype('int16'))<8)>.94:
                await p.mouse.click(640,418);await asyncio.sleep(.35);await shot(p,out/'native-results.png')
                req=out/'export-coordinate.json';deadline=ns()+35*10**9
                while not req.is_file() and ns()<deadline:await asyncio.sleep(.15)
                if req.is_file():
                    q=json.loads(req.read_bytes());assert q['screenshotSha256']==sha((out/'native-results.png').read_bytes())
                    assert 0<=q['x']<1280 and 0<=q['y']<800
                    try:
                        async with p.expect_download(timeout=6000) as dl:await p.mouse.click(q['x'],q['y'])
                        d=await dl.value;await d.save_as(str(out/'native-result.json'))
                    except Exception as ex:write(out/'export-error.json',{'errorType':type(ex).__name__})
                else:write(out/'export-error.json',{'reason':'No verified visible export control supplied within bound'})
            else:write(out/'export-error.json',{'reason':'No actual visible terminal Results label at fixed capture end'})
    raw=Path(await video.path());d=out/'actual-browser.webm';assert raw.exists();raw.rename(d);meta['nativeRecording']={'file':d.name,'sha256':sha(d.read_bytes()),'bytes':d.stat().st_size};write(out/'source-manifest.json',meta)
    print('B3 native no-input L',level,'rows',len(rows),'unique RGB',len(seen),'all-window Hz',meta['allWindowDistinctHz'],'recording bytes',d.stat().st_size,flush=True)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--level',type=int,required=True,choices=range(1,6));p.add_argument('--output',required=True);p.add_argument('--duration',type=float,default=30);p.add_argument('--sample-ms',type=float,default=100);p.add_argument('--export',action='store_true');a=p.parse_args();asyncio.run(capture(a.level,Path(a.output),a.duration,a.sample_ms,a.export))
