"""Independent official native-result exporter, English 1280x800 only.

Only actual screenshot pixel recognition and ordinary local UI controls after
controller lock. No DOM, JavaScript, native state, clipboard or score access
until genuine official browser download is completed. Embedded grayscale refs
are exclusive visible result/export captions, not score or seed content.
A1 terminal cue and A2 terminal/download independently observed.
"""
from pathlib import Path
import base64,io,json,hashlib,asyncio
import cv2
import numpy as np
from PIL import Image
from .host import W,H,ns,sha,write

REFS = {'A1': {'terminal': {'box': (110, 116, 412, 137), 'sourceSha256': '3484658151c2d97cdb772a87ef29cfe446ceaef3e5d2736376bd721302995fc7', 'png': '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'}}, 'A2': {'terminal': {'box': (417, 166, 598, 192), 'sourceSha256': '0d825a024f99d63584ea7a953d1c9d96d5b70aa705a487342370a10d04bd032a', 'png': 'iVBORw0KGgoAAAANSUhEUgAAALUAAAAaCAAAAADUckJOAAAEHklEQVR4nN2Xf0yVVRjHP++9L9xLVxRmggqh1wDFSkt3UypqGUV3mKHmaItJDGz9kJZNNiRLDdwgaynEHza3bBNGOVYSNluzLQa1UHEtGxa0lYFTI7jsIhD3vpd27r16f73vVfol9P3nnOc85z3f73nOc573faUEpiB0TEXomASo6erqOpk0gQdkaFwSMNJYyv8s1uayI9+m/Wtarp9OZgLI3w5O/jPka9LJsF60haXgXNcZfpkJbfHvQ57ct/Ef2U/yy5YYlL5PqkeAhC33xsg4+o5W1TzqfqAp8EzW5ZujYPjM5gHQP7N2rgHF3lrbDUxvMUHjgdeXRio9+w8nbLs/CtuRiivnuiEjLw5nV+1nWtSBdAGa1FQ/URYN6OOLMp7uw7I3ToxFzFmmuumEypXu9qaF0QOk7k0RfX3M6szKOu+EpA+jQT/vtYhNiUDMRnmn11G6QrCnvZVao0WtqUktQx7cKSYILNxD5Ha3aC0Y9nlEu3HLfrdoAWNpjrdn8Sxm3CFEg5Q11zMur/CusDFJg1pTk5pqw1YDfF+4aJcdLOl3mGG8ybqouHWU4pRKwLkmJe1qghQvBS7sXpJRcxE2J8J4i3Xxu5fBuCnKM8PVcFeVQ/D05Fm/A2If9j7qOrzM2ibCn69B7UcX6FBTnWmGS0UtyqE2MGTOFhkkdSvHCnyL+2DMAnrXHhy5UJ19znQfcLqw27GnFljgzajOV4cOdABK7Tfd1X+AdCVox8vs3c/9DCzXoNbUpJbXd0ZA3NdeY07L8Aykxx5oqT+hIprb4kXMvBlomQHKp6L3wQsm9PeIQMJZYAAYaocOpwGdJ1NwNgAjZ+dDtAa1pia1WM/2N2bavxLN9NV19YtVVIuTcH3hNUw6GG8XPWUQpJmExWUR5rDU4RzXqtdb6sdEI1nejmXyQFYb7LW6q6KAsqPi2cxUGeateT9kniK2varTZ0h3CyMuFlw94XmNBlHJREEZ06LW1KQSa5E+8dl+A46ax3N+B2ka2ISyWT5X2zDocm72GK3iNbNK9NZHgSPw7RGCSPEdsfxW4CdN6qt0IZpCVLcNgPxKWTLmwuZKsr+seIiIdKMnlqMukIt818culptf9yTml44mDYlSsfKd5IiSPODHLsJCeurFqOwqE4wd06D2owt2hGbIL40FeqYVFIj+GZiVm+sZ728CUVFI7/C90d+4PREWlJfDoMfQZYliCLby8KLBWFzsbtubtaj96IIcKrfxzWZxMMEYrToP9o+CRn8t6VE1+nedvoZo16Cn/aFEm9pHF6wpVLWy9flTIvEd5xt2c+6UzQmK7Xjux8JXWdsfOPnkIwd7xYRLn//mMy6+l+kLoJbqbSfGwHZoQ58WtT9dsEO6Af/ohdfzLR8WU/P7WsdUhO5GC/hL+BONSY16G3ID/AAAAABJRU5ErkJggg=='}, 'export': {'box': (785, 729, 850, 745), 'sourceSha256': '0d825a024f99d63584ea7a953d1c9d96d5b70aa705a487342370a10d04bd032a', 'png': 'iVBORw0KGgoAAAANSUhEUgAAAEEAAAAQCAAAAABsTk3LAAABjUlEQVR4nGOUZ6AQMDHQ2gSVNhECKlgYGEwjGRguzyfR5qBvO+AmmIa1vWELIdEAVDe8eMPwaxkDQ5oGw+duTZ/uLwxpj3YE2TA87YWp4armBPNU0lg+32RHdy0Tw1WhRLAylqKK76FXmdUZuKTPmOrXFX0GCzMwMLDl3SkC8bgSVhYtNsBwAxPDt0bxvkQGhm/TGH7dYvj2SJRB+9Mn5+NfGM4LQZXoc65mYNgnw+Px/izDnRPYfPGrg62ouJchyIaB4TLDebt9jnsZGNzcGBg+83yBqPn0hYHhGQsHwztc4cDA8GtSuYidYhFDED/DVR8j9psM/5aeRVLDx/OFQerPDwaQo0R+Y/oiwJiBQZuLQeQdA5saA8O3p+ZPvvy648eDUHKVJZSBwenJl0tixgwqKpCwbZFXb4QqYZQHhfTfzjdc1Zz/n3yYz2AasewsOGIYdoFiXCWpDyQFTjCmkQywuGAr+g2LKkYS80XaI1hKQviCJGCqegZdCBySxAGVNBaG/8veoAuT6gtMAACXz3o+mONLzAAAAABJRU5ErkJggg=='}}}
REFS["A1"]["export"] = {'box': (916, 718, 1067, 738), 'sourceSha256': '67e05d57c6a60b2e332702abf46f5e542f0cb1ae80cd6420e134d44cd2e2a444', 'png': 'iVBORw0KGgoAAAANSUhEUgAAAJcAAAAUCAAAAACl0PDTAAADBUlEQVR4nNVWP2gaURj/RXodzlIEvSBVjEP/ECpBeJDRtkQ8i2Nph6Ykg0Pnm4Q4dEogWY6OHW5QapcidDF4IaHklkLggYNS6JQGW8RTGije0FvKu3fqWTRdEmp/4N3z+97vfb/3fe993EIMcwkf5hM+zCd8+B90yXXDMIwquYihGoULzPmj8lQWqZbH7rJhOLNJ1TAMblC5T61nvLrkV0O+qaS2/dsyLhtpqTXeQrymmJk85G0oqVLEScMyD9kUHnt1TUD/KGYvXdd9qzEaB+0efbKmYV3Yp9AOpBcAxHXH1TiP8WJdm7JG41EQUAlQ2y3kqFLImTshpdsnzXuCuUPZDFkRwYaFHHC6wf5abc8CnMvMtnmrtssIi1197BeeQ2O288YwGhDJsycdRJJ09rn3E5XUUrWc2rCCCMMfSoot4MYaldJc1kBRsC3nMzRF4wWsCyU16pXlcJl5L8BNUaE/9h/bwmaVICoMHAnwE9hN4YEz7guhi+7jnZh5iEMz1usuPotBTIbtHtBCB2HmTYonlJ6ISW2tYxC+cf3ziEtc7kuPOSR4Ftf2LEh/nGF6GncK6EaYoWvww893EmqJDwNfrKWYk/IhOBXh/FGmRDHeOEfI5S5Nml2wvOnZki1m27bfc/GP7YRX+zRdSbHfGzijQa9hxfCpm5DOvCE67ishHGgAJgNgyP06aUaBNQMX2gGgdwNJJ5qztvZtQsMUXWTVqtMzKY20dEb17k273Yfd9M5oWKuErLIbFpaXeQD2djHkvvGYezb7BZFAE3K9LiOMDir2Uxn5jPnWmVKx2JPZp91HSQXMIoWi5nLsTqEf7+rRlYkyQoeislm9GCHfhTBeb21a7bsj95BbUUbmth2EFsoZqGmMXSwyv97bKhbZfeaLZll2g+wgA1hg3xPlXz9vf2AVuXyoK++chcuLqqdRzATZAu9ETh03rq9cgSxSNQoI2ryxtQRPI5mNZMA9yPx8VYwryBbdt3NG5D1P0+E5709/QcKuY1zHOYQP8wnfvxYwA78BkiE8/AQ79EQAAAAASUVORK5CYII='}
THRESHOLD=.88
def _image(pixels):
 if isinstance(pixels,(bytes,bytearray,memoryview)):
  pixels=Image.open(io.BytesIO(pixels))
 elif isinstance(pixels,(str,Path)):pixels=Image.open(pixels)
 if isinstance(pixels,Image.Image):pixels=np.asarray(pixels.convert('RGB'))
 a=np.asarray(pixels)
 if a.shape!=(H,W,3):raise ValueError('Exact original 1280x800 RGB pixels required')
 return np.ascontiguousarray(a,dtype=np.uint8)
def _reference(task,kind):
 d=REFS[task][kind]
 with Image.open(io.BytesIO(base64.b64decode(d['png']))) as im:return np.array(im.convert('L'))
def _match(task,kind,pixels,search):
 a=cv2.cvtColor(_image(pixels),cv2.COLOR_RGB2GRAY);x1,y1,x2,y2=search;t=_reference(task,kind)
 if y2-y1<t.shape[0] or x2-x1<t.shape[1]:return None
 out=cv2.matchTemplate(a[y1:y2,x1:x2],t,cv2.TM_CCOEFF_NORMED)
 _,conf,_,pt=cv2.minMaxLoc(out);x=x1+pt[0];y=y1+pt[1]
 return dict(confidence=float(conf),bbox=[x,y,x+t.shape[1],y+t.shape[0]],matched=bool(conf>=THRESHOLD))
def terminal_evidence(task,pixels):
 if task not in REFS:return None
 area=(70,75,600,235) if task=='A1' else (320,80,950,300)
 m=_match(task,'terminal',pixels,area)
 return m if m and m['matched'] else None
def result_cue(task,pixels):
 """Pure RGB boolean; safe to use for declaring controller stop, not result scoring."""
 return terminal_evidence(task,pixels) is not None
def export_evidence(task,pixels):
 if task not in REFS or 'export' not in REFS[task]:return None
 area=(620,570,1000,795) if task=='A2' else (830,650,1170,785)
 m=_match(task,'export',pixels,area)
 return m if m and m['matched'] else None
async def export_after_lock(task,page,out,*,controller_locked=False):
 """Fail closed without explicit controller stop or terminal pixels; genuine native download."""
 if controller_locked is not True:raise RuntimeError('Controller lock required before posthoc export')
 if task not in REFS or 'export' not in REFS[task]:raise RuntimeError('Native export not admitted for this task')
 out=Path(out);out.mkdir(parents=True,exist_ok=True);result=out/'official-result.json'
 if result.exists():raise FileExistsError(result)
 raw=await page.screenshot(type='png',timeout=7000);terminal=terminal_evidence(task,raw)
 if terminal is None:raise RuntimeError('Native terminal caption not verified; no click')
 (out/'terminal-result.png').write_bytes(raw)
 terminal_raw=raw
 if task=='A1':
  # Verified original result modal has an internal scrollbar and Download log (JSON)
  # only at its lower edge. Scroll permitted ONLY after explicit lock + terminal cue.
  await page.mouse.move(1120,730);await page.mouse.wheel(0,1600);await asyncio.sleep(.5)
  raw=await page.screenshot(type='png',timeout=7000)
 button=export_evidence(task,raw)
 if button is None:raise RuntimeError('Native export caption not verified; no click')
 x1,y1,x2,y2=button['bbox'];xy=((x1+x2)//2,(y1+y2)//2)
 (out/'before-export.png').write_bytes(raw)
 async with page.expect_download(timeout=8000) as pending:await page.mouse.click(*xy)
 downloaded=await pending.value;await downloaded.save_as(result)
 # Original native bytes are retained. JSON inspection starts only now.
 native=json.loads(result.read_text(encoding='utf-8-sig'));validate_native(task,native)
 raw2=await page.screenshot(type='png',timeout=7000);(out/'after-export.png').write_bytes(raw2)
 meta=dict(task=task,controllerLocked=True,terminalCaption=terminal,exportCaption=button,clickXY=list(xy),downloadNs=ns(),nativeFilename=downloaded.suggested_filename,nativeSha256=sha(result.read_bytes()),terminalSha256=sha(terminal_raw),afterExportSha256=sha(raw2))
 write(out/'official-export-meta.json',meta);return meta

def validate_native(task,d):
 """Post-download schema sanity, not scoring or seed answers."""
 if not isinstance(d,dict):raise ValueError('Native export must be JSON object')
 if task=='A2':
  if d.get('id')!='penguin' or d.get('role')!='agent' or d.get('mode')!='ladder' or d.get('complete') is not True:raise ValueError('Not complete native A2 Agent ladder')
  rows=d.get('rounds')
  if not isinstance(rows,list) or len(rows)!=5 or sorted(r.get('level') for r in rows)!=[1,2,3,4,5]:raise ValueError('A2 ladder levels missing')
  if not isinstance(d.get('seed'),str) or not d['seed'] or any(not isinstance(r.get('seed'),str) or not r['seed'] for r in rows):raise ValueError('A2 native seed metadata missing')
 elif task=='A1':
  if d.get('game')!='A1-cups' or not isinstance(d.get('player'),dict) or d['player'].get('type')!='agent' or d.get('mode')!='ladder' or not d.get('startedAt') or not d.get('endedAt'):raise ValueError('Not complete native A1 Agent ladder')
  env=d.get('env')
  if not isinstance(env,dict) or env.get('viewport')!=[1280,800] or env.get('dpr')!=1:raise ValueError('Unexpected native A1 original viewport')
  rows=d.get('rounds');summary=d.get('summary')
  if not isinstance(rows,list) or len(rows)!=10 or [r.get('idx') for r in rows]!=list(range(10)) or [r.get('level') for r in rows]!=[1,1,2,2,3,3,4,4,5,5]:raise ValueError('A1 complete ladder round identities missing')
  if not isinstance(summary,dict) or summary.get('rounds')!=10 or summary.get('max')!=1000:raise ValueError('A1 native summary not complete/normalized')
  if not isinstance(d.get('seedBase'),str) or not d['seedBase'] or not isinstance(d.get('fingerprint'),str) or not d['fingerprint'] or any(not isinstance(r.get('seed'),str) or not r['seed'] or not isinstance(r.get('scriptHash'),str) or not r['scriptHash'] for r in rows):raise ValueError('A1 native seed/script metadata missing')
 else:raise ValueError('Native result schema not admitted')
