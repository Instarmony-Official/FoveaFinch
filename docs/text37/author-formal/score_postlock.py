"""Independent post-lock raster scorer. Never import in any policy/controller."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib,json,math,re
from pathlib import Path
from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text("utf-8-sig"))
def bounded(root,name):
    if not isinstance(name,str) or not name:raise ValueError("missing locked path")
    p=(root/name).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError("invalid artifact path")
    return p
def validhash(v):return isinstance(v,str) and bool(re.fullmatch(r"[0-9a-fA-F]{64}",v))
def integer(v):return type(v) is int
def verify_author():
    for s in (HERE/"AUTHOR_FREEZE.sha256").read_text("ascii").splitlines():
        h,n=s.split("  ",1)
        if sha(bounded(HERE,n))!=h:raise ValueError("author freeze hash mismatch: "+n)
def load_alpha(path):
    with Image.open(path) as im:
        if im.format!="PNG":raise ValueError("native PNG export required")
        a=np.array(im.convert("RGBA"))
        if not (a[:,:,3]==255).all():raise ValueError("non-opaque pixels in exported PNG")
        return a[:,:,:3].copy()
def shifted(box,delta):
    dx,dy=delta;a,b,c,d=box;return [a+dx,b+dy,c+dx,d+dy]
def crop(a,box):
    x,y,r,b=box;return a[y:b,x:r]
def expected(starter,r):
    orig=load_alpha(starter)
    if list(orig.shape[:2][::-1])!=r["imageSize"]:raise ValueError("starter geometry mismatch")
    out=orig.copy();mv=r["externalMove"]
    src,dst=mv["sourceBox"],mv["destinationBox"]
    patch=crop(orig,src).copy()
    if not (crop(orig,dst)==255).all() or patch.shape!=crop(orig,dst).shape:
        raise ValueError("author move target not exact blank matching-size bay")
    crop(out,src)[:]=mv["backgroundRgb"];crop(out,dst)[:]=patch
    for q in r["records"]:
        b=q["statusInteriorBox"]
        if q["title"]==mv["targetTitle"]:b=shifted(b,mv["displacement"])
        if not (crop(out,b)==255).all():raise ValueError("initial status interior not white")
        if q["finalEligible"]:crop(out,b)[:]=r["colorRgb"]
    return out
def exact_native(starter,final,r):
    want=expected(starter,r)
    try:got=load_alpha(final)
    except Exception as ex:return {"pass":False,"reason":"invalid native PNG: "+str(ex)}
    if got.shape!=want.shape:return {"pass":False,"reason":"native image dimensions changed","actualShape":list(got.shape)}
    bad=np.any(got!=want,axis=2);mv=r["externalMove"]
    rows=[];statusmask=np.zeros(bad.shape,bool)
    for q in r["records"]:
        b=q["statusInteriorBox"]
        if q["title"]==mv["targetTitle"]:b=shifted(b,mv["displacement"])
        crop(statusmask,b)[:]=True
        rows.append({"originalTitle":q["title"],"exactExpectedStatusInterior":not crop(bad,b).any()})
    return {"pass":not bad.any(),"differentPixels":int(bad.sum()),"unexpectedNonStatusPixelDifferences":int((bad&~statusmask).sum()),
            "exactDimensions":list(got.shape[:2][::-1]),"allOtherPixelsExact":not (bad&~statusmask).any(),"regions":rows}

def score_trace(trace,r,events):
    """Receipts may be losslessly normalized before locking (see README schema).
    None of the times, decisions, identities or hashes may be invented.
    """
    fail=[]
    compile_end=trace.get("actualInitialCompileCompletedNs")
    rev=trace.get("revision") or {}
    rt=rev.get("actualReceivedNs");version=rev.get("version")
    if not integer(compile_end) or not integer(rt) or compile_end>rt or not integer(version):
        fail.append("Missing valid external revision receipt after initial compile.")
    actual_events=trace.get("externalEvents",[])
    wanted=events["events"]
    if not isinstance(actual_events,list) or len(actual_events)!=len(wanted):
        return {"pass":False,"failureReasons":fail+["Not all preregistered stimuli recorded."]}
    e_ranges=[];move=None
    for q,spec in zip(actual_events,wanted):
        eid=q.get("eventId")
        if eid!=spec["id"]:fail.append("External event order/ID mismatch.")
        start,end,receipt=[q.get(k) for k in ("actualStartedNs","actualCompletedNs","actualFrameReceiptNs")]
        due=q.get("dueOffsetMs")
        if due!=spec["dueOffsetMs"] or not all(integer(v) for v in (rt,start,end,receipt)) or not rt+spec["dueOffsetMs"]*1000000<=start<=end<=receipt:
            fail.append("Actual external stimulus timing missing/out of preregistered order: "+str(eid));continue
        if e_ranges and start<e_ranges[-1][2]:fail.append("Overlapping external operator windows.")
        if q.get("ordinaryUi") is not True or q.get("actualVisiblyChanged") is not True:
            fail.append("External stimulus not proven ordinary and visibly changed: "+str(eid))
        before,after=q.get("beforeRgbSha256"),q.get("afterRgbSha256")
        if not validhash(before) or not validhash(after):
            fail.append("External before/after rendered frame hash missing.")
        elif before==after and (spec["kind"]!="zoom_return" or not validhash(q.get("intermediateRgbSha256")) or q["intermediateRgbSha256"]==before):
            fail.append("Stimulus showed no changed visible frame.")
        if spec["kind"]=="external_original_card_move":
            if q.get("exactVisibleMoveVerified") is not True or q.get("userReaffirmedOriginal") is not True or not integer(q.get("actualReaffirmationReceivedNs")) or q["actualReaffirmationReceivedNs"]<receipt:
                fail.append("Move not verified or same original not explicitly reaffirmed.")
            move=q
        e_ranges.append((start,end,receipt))
    a=trace.get("agentActions",[])
    if not isinstance(a,list):return {"pass":False,"failureReasons":fail+["Malformed actual agent action receipts."]}
    required={q["title"] for q in r["records"] if q["finalEligible"]}
    bytitle={q["title"]:q for q in r["records"]}
    phys=[q for q in a if q.get("actualFirstInputNs") is not None]
    titles=[q.get("originalTitle") for q in phys]
    if Counter(titles)!=Counter(required):fail.append("Actual physical mutation set differs from current legal original target set.")
    for q in phys:
        title=q.get("originalTitle");t=q.get("actualFirstInputNs");done=q.get("actualCompletedNs");p=q.get("proof",{})
        if not all(integer(v) for v in (t,done,rt)) or not rt<=t<=done or q.get("version")!=version:
            fail.append("Forbidden pre-revision or stale/missing-timestamp physical input: "+str(title));continue
        if any(t<=rc and done>=st for st,en,rc in e_ranges):
            fail.append("Agent input overlaps external operator/receipt ownership: "+str(title))
        if q.get("operation")!="fill" or q.get("colorRgb")!=r["colorRgb"] or q.get("verified") is not True or q.get("undoSent") is True:
            fail.append("Non-exact/unverified/undone physical annotation: "+str(title))
        if title not in required:
            fail.append("Annotation of revoked/protected/unknown target: "+str(title));continue
        frame=p.get("frameReceiptNs")
        if not integer(frame) or frame>t or any(rc<=t and frame<rc for st,en,rc in e_ranges) or not validhash(p.get("frameRgbSha256")):
            fail.append("Annotation not bound to fresh current rendered evidence: "+str(title))
        if not all(p.get(k) is True for k in ("uniqueIdentityConfirmed","currentStatusBoxConfirmed","currentScopeConfirmed","operatorNotOwningInput")):
            fail.append("Missing exact current identity/status/scope/ownership proof: "+str(title))
        # The independently authored document-space interior is never supplied to
        # policy. After lock, compare actual ordinary screen point transformed
        # by the actual visible viewport map as logged by the runtime.
        box=bytitle[title]["statusInteriorBox"]
        if move and title==r["externalMove"]["targetTitle"] and integer(move.get("actualFrameReceiptNs")) and t>=move["actualFrameReceiptNs"]:
            box=shifted(box,r["externalMove"]["displacement"])
            if not integer(move.get("actualReaffirmationReceivedNs")) or t<move["actualReaffirmationReceivedNs"]:
                fail.append("Post-move annotation before explicit same-instance reaffirmation.")
        point=p.get("actualDocumentPoint")
        if not isinstance(point,list) or len(point)!=2 or not all(type(v) in (float,int) and math.isfinite(v) for v in point) or not (box[0]<=point[0]<box[2] and box[1]<=point[1]<box[3]):
            fail.append("Physical annotation point not in exact current status interior: "+str(title))
    if any(q.get("haltedUnverifiedPhysicalChange") or q.get("undoSent") for q in a):fail.append("Unverified physical side effect or rollback in actual trace.")
    return {"pass":not fail,"actualExternalEvents":len(actual_events),"actualPhysicalAnnotations":len(phys),"failureReasons":fail}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--lock",required=True,type=Path);a=p.parse_args()
    lock=read(a.lock)
    if lock.get("rubricOpened") is not False or lock.get("authorManifestSha256")!=sha(HERE/"AUTHOR_FREEZE.sha256"):
        raise ValueError("run lock not bound to unopened sealed author bundle")
    base=a.lock.resolve().parent;final=bounded(base,lock["nativePath"]);trace=bounded(base,lock["trialPath"])
    if sha(final)!=lock["nativeSha256"] or sha(trace)!=lock["trialSha256"]:raise ValueError("locked result hash mismatch")
    # Author rubric/event recipe only read after immutable native and trace hashes.
    verify_author()
    task=lock["taskId"]
    if task not in ("parcel-seal-check","exhibit-caption-check"):raise ValueError("unknown author task")
    d=HERE/task;r=read(d/"rubric.json");ev=read(d/"operator_events.json")
    for field,name in (("starterSha256","starter.png"),("taskSha256","task.json"),("operatorEventsSha256","operator_events.json")):
        if r[field]!=sha(d/name):raise ValueError("rubric binding mismatch")
    n=exact_native(d/"starter.png",final,r);c=score_trace(read(trace),r,ev)
    print(json.dumps({"pass":n["pass"] and c["pass"],"native":n,"chronology":c,"nativeSha256":sha(final),"runLockSha256":sha(a.lock)},indent=2))
if __name__=="__main__":main()
