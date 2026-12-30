"""Serialize exact local geometry masks without exposing model/provider prose."""
import base64,hashlib,cv2,numpy as np
from .geometry05 import Geometry

def serialize(g):
    if g is None:return None
    ok,enc=cv2.imencode('.png',g.mask)
    if not ok:raise ValueError('mask encoding failed')
    raw=enc.tobytes();return {'box':list(g.box),'maskShape':list(g.mask.shape),'maskPngBase64':base64.b64encode(raw).decode('ascii'),'maskSha256':hashlib.sha256(raw).hexdigest(),
             'maskPixelCount':int(np.count_nonzero(g.mask)),'score':g.score,'source':g.source,'candidateCount':g.candidate_count,'runnerUp':g.runner_up,'evidence':g.evidence}

def verify(obj):
    if obj is None:return None
    raw=base64.b64decode(obj['maskPngBase64'],validate=True);assert hashlib.sha256(raw).hexdigest()==obj['maskSha256'];m=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_GRAYSCALE)
    assert list(m.shape)==obj['maskShape'] and np.count_nonzero(m)==obj['maskPixelCount'] and set(np.unique(m)).issubset({0,255})
    b=obj['box'];assert m.shape==(int(round(b[3]-b[1])),int(round(b[2]-b[0])))
    return m
