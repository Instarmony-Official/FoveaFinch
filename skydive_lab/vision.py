"""Generic pixel-only component perception. No game identifiers or semantics."""
from dataclasses import dataclass,asdict
from math import hypot
import cv2
import numpy as np

# Screen-space rectangle from the visible common game canvas, conservative margins.
BOUNDS=(8,180,1272,835)
COLORS={
 "red":((0,9,155,255,130,255),(171,179,155,255,130,255)),
 "orange":((7,19,135,255,160,255),),
 "gold":((16,36,130,255,174,255),),
 "tan":((6,30,35,155,164,255),),
 "brown":((3,28,70,255,55,163),),
 "green":((37,88,90,255,115,255),),
 "cyan":((82,102,95,255,130,255),),
 "blue":((101,128,120,255,135,255),),
 "purple":((125,165,95,255,130,255),),
 "pink":((153,179,55,175,165,255),),
 "white":((0,179,0,40,210,255),),
 "dark":((0,179,0,255,0,65),),
}
@dataclass(frozen=True)
class Feature:
    color:str
    x:int
    y:int
    w:int
    h:int
    area:int
    fill:float
    dx:float=0
    dy:float=0
    id:int=0
    def public(self):
        return asdict(self)

class Perception:
    def __init__(self):
        self.previous=[]; self.next_id=1; self.previous_t=None
    def observe(self,rgb,now,colors=None):
        x0,y0,x1,y1=BOUNDS
        im=cv2.resize(rgb[y0:y1,x0:x1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
        hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV)
        fs=[]; used=set()
        for name,ranges in COLORS.items():
            if colors is not None and name not in colors: continue
            mask=np.zeros(hsv.shape[:2],np.uint8)
            for h0,h1,s0,s1,v0,v1 in ranges:
                mask |= cv2.inRange(hsv,(h0,s0,v0),(h1,s1,v1))
            # Tiny components are not promoted to control candidates.
            n,_,stats,cent=cv2.connectedComponentsWithStats(mask,8)
            for i in range(1,n):
                l,t,w,h,area=[int(q) for q in stats[i]]
                if area<16 or w<3 or h<3 or area>54000:continue
                x=int(cent[i,0]*2+x0); y=int(cent[i,1]*2+y0)
                candidates=[p for p in self.previous if p.color==name and p.id not in used and hypot(p.x-x,p.y-y)<max(140,w*2,h*2)]
                p=min(candidates,key=lambda p:hypot(p.x-x,p.y-y)) if candidates else None
                dt=max(.015,now-self.previous_t) if self.previous_t is not None else 1
                if p:
                    ident=p.id; used.add(ident); dx=(x-p.x)/dt; dy=(y-p.y)/dt
                else:
                    ident=self.next_id; self.next_id+=1; dx=dy=0
                fs.append(Feature(name,x,y,w*2,h*2,area*4,round(area/(w*h),2),round(dx,1),round(dy,1),ident))
        # IDs are actual current visual tracks, not environment identities.
        self.previous=fs; self.previous_t=now
        return fs
def describe(features,limit=100):
    # Representation includes enough size/color/position evidence; no inferred labels.
    out=[]
    for name in COLORS:
        f=sorted([p for p in features if p.color==name],key=lambda q:q.area,reverse=True)[:10]
        out.extend(p.public() for p in f)
    return out[:limit]
