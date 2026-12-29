"""Small guarded, game-independent visual-control contract interpreter."""
import math
import time
from .vision import COLORS,BOUNDS

ACTIONS={"hold","click_each","pointer_follow","key_pulse","key_toward","line_cross","drag_pair"}
KEYS={"ArrowUp","ArrowDown","ArrowLeft","ArrowRight","Space","a","d","f","j","k","w","s","z","x","c"}
SEL_KEYS={"color","minW","maxW","minH","maxH","minArea","maxArea","minFill","region","excludeColor","excludeRadius","excludeMinArea","moving"}
TOP_KEYS={"action","target","axis","key","keys","line","lanes","other","ttl","interval","offset"}
def num(v,l,h):return type(v) in (float,int) and math.isfinite(v) and l<=v<=h
def region(r):
    return isinstance(r,list) and len(r)==4 and all(num(z,0,1280) for z in r) and BOUNDS[0]<=r[0]<r[2]<=BOUNDS[2] and BOUNDS[1]<=r[1]<r[3]<=BOUNDS[3]
def selector(s):
    if not isinstance(s,dict) or set(s)-SEL_KEYS or s.get("color") not in COLORS:return False
    for k in ("minW","maxW","minH","maxH","minArea","maxArea","excludeRadius","excludeMinArea"):
        if k in s and not num(s[k],0,800000 if "Area" in k else 1280):return False
    for lo,hi in (("minW","maxW"),("minH","maxH"),("minArea","maxArea")):
        if lo in s and hi in s and s[lo]>s[hi]:return False
    if "minFill" in s and not num(s["minFill"],0,1):return False
    if "region" in s and not region(s["region"]):return False
    if "excludeColor" in s and s["excludeColor"] not in COLORS:return False
    if "moving" in s and type(s["moving"]) is not bool:return False
    return True
def validate(p):
    if not isinstance(p,dict) or set(p)-TOP_KEYS or p.get("action") not in ACTIONS:return False
    a=p["action"]
    if not num(p.get("ttl",30),.15,180) or not num(p.get("interval",.18),.09,4):return False
    if a=="hold":return True
    if a!="key_pulse" and not selector(p.get("target")):return False
    if a=="pointer_follow" and p.get("axis","both") not in ("x","y","both"):return False
    if a=="key_pulse" and (p.get("key") not in KEYS or "target" in p and not selector(p["target"])):return False
    if a in ("key_toward","drag_pair") and not selector(p.get("other")):return False
    if a=="line_cross":
        if not num(p.get("line"),BOUNDS[1],BOUNDS[3]) or not isinstance(p.get("lanes"),list) or not 1<=len(p["lanes"])<=8:return False
        for lane in p["lanes"]:
            if not isinstance(lane,list) or len(lane)!=3 or not num(lane[0],BOUNDS[0],BOUNDS[2]) or not num(lane[1],BOUNDS[0],BOUNDS[2]) or lane[0]>=lane[1] or lane[2] not in KEYS:return False
    if "offset" in p and (not isinstance(p["offset"],list) or len(p["offset"])!=2 or not all(num(q,-80,80) for q in p["offset"])):return False
    if "keys" in p:return False
    return True

def matches(s,fs):
    r=s.get("region",BOUNDS)
    out=[]
    for f in fs:
        if f.color!=s["color"] or not (r[0]<=f.x<=r[2] and r[1]<=f.y<=r[3]):continue
        if any(not s.get(lo,0)<=v<=s.get(hi,800000) for lo,hi,v in (("minW","maxW",f.w),("minH","maxH",f.h),("minArea","maxArea",f.area))):continue
        if f.fill<s.get("minFill",0):continue
        if s.get("moving") and math.hypot(f.dx,f.dy)<45:continue
        if "excludeColor" in s and any(q.color==s["excludeColor"] and q.area>=s.get("excludeMinArea",64) and math.hypot(q.x-f.x,q.y-f.y)<=s.get("excludeRadius",80) for q in fs):continue
        out.append(f)
    return out

def inside(x,y):return num(x,BOUNDS[0],BOUNDS[2]) and num(y,BOUNDS[1],BOUNDS[3])
class Transport:
    def __init__(self,page):
        self.page=page; self.enabled=True; self.focus=True; self.events=[]; self.xy=(640,500)
    def send(self,a,t,frame_t,**kw):
        # frame_t from completed capture, freshness also measured from capture start by caller.
        now=time.perf_counter()
        if not self.enabled or not self.focus or now-frame_t>.3 or now<t: return False
        if a in ("click","move"):
            x,y=kw["x"],kw["y"]
            if not inside(x,y):return False
            if a=="click":self.page.mouse.click(x,y)
            else:self.page.mouse.move(x,y)
            self.xy=(x,y)
        elif a=="press":
            if kw.get("key") not in KEYS:return False
            self.page.keyboard.press(kw["key"],delay=40)
        elif a=="drag":
            x,y,u,v=(kw[k] for k in ("x","y","u","v"))
            if not inside(x,y) or not inside(u,v):return False
            self.page.mouse.move(x,y); self.page.mouse.down()
            try:self.page.mouse.move(u,v,steps=5)
            finally:self.page.mouse.up()
            self.xy=(u,v)
        else:return False
        self.events.append({"action":a,"at":round(time.perf_counter(),6),"captureToInputMs":round(1000*(time.perf_counter()-frame_t),2),**kw})
        return True
    def stop(self):
        self.enabled=False
        try:self.page.mouse.up()
        except Exception:pass

class Ticket:
    def __init__(self,p,created,persistent):
        if not validate(p):raise ValueError("invalid ticket")
        self.p=p;self.created=created;self.persistent=persistent;self.last=0;self.done=False;self.emitted=0;self.seen={};self.norec=0
    def step(self,fs,transport,frame_t,now):
        p=self.p; a=p["action"]
        if self.done or a=="hold" or now-self.created>p.get("ttl",30):return False
        if now-self.last<p.get("interval",.18):return False
        ts=matches(p["target"],fs) if "target" in p else []
        offset=p.get("offset",[0,0])
        def send(action,**kw):return transport.send(action,self.created,frame_t,**kw)
        sent=False
        if a=="click_each":
            candidates=[f for f in ts if now-self.seen.get(f.id,-100)>2.5]
            if candidates:
                f=max(candidates,key=lambda q:q.area)
                sent=send("click",x=f.x+offset[0],y=f.y+offset[1])
                if sent:self.seen[f.id]=now
        elif a=="pointer_follow" and len(ts)==1:
            f=ts[0]; x,y=f.x+offset[0],f.y+offset[1]
            if p.get("axis")=="x":y=transport.xy[1]
            if p.get("axis")=="y":x=transport.xy[0]
            sent=send("move",x=x,y=y)
        elif a=="key_pulse" and ("target" not in p or len(ts)==1):
            sent=send("press",key=p["key"])
        elif a in ("key_toward","drag_pair"):
            others=matches(p["other"],fs)
            if len(ts)==len(others)==1:
                f,g=ts[0],others[0]
                if a=="drag_pair":sent=send("drag",x=f.x,y=f.y,u=g.x,v=g.y)
                else:
                    dx=g.x-f.x;dy=g.y-f.y
                    if max(abs(dx),abs(dy))>10:
                        key=("ArrowRight" if dx>0 else "ArrowLeft") if abs(dx)>abs(dy) else ("ArrowDown" if dy>0 else "ArrowUp")
                        sent=send("press",key=key)
        elif a=="line_cross":
            cand=[f for f in ts if abs(f.y-p["line"])<=max(24,f.h*.5) and f.id not in self.seen]
            for f in cand:
                lanes=[z for z in p["lanes"] if z[0]<=f.x<z[1]]
                if len(lanes)==1:
                    sent=send("press",key=lanes[0][2])
                    if sent:self.seen[f.id]=now;break
        if sent:
            self.last=now;self.emitted+=1
            if not self.persistent:self.done=True
        return sent
