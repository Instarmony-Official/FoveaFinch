"""Independent manually annotated Mole Patrol class-instance corpus (no detector/model)."""
from pathlib import Path
from collections import Counter
import hashlib,json,math,shutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof/anchor-lab/class-instance01"
PUB=ROOT/"docs/anchor/class-instance01"
PREREG=OUT/"preregistered.json";MAN=OUT/"capture-manifest.json"
RULE="Click a mole as soon as it pops up. Hit 15 to pass. A click on nothing costs 1. Moles in red hats are friends, and hitting one costs 3."
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def box_r(b):return [math.floor(b[0]*.75),math.floor(b[1]*.75),math.ceil(b[2]*.75),math.ceil(b[3]*.75)]
# Fixed hole grid established only by inspected RGB. Manual visible-body annotations below.
# Full templates are identical rendered silhouettes centered at the visually observed hole; partial instances specify manual visible top and half-width.
def obj(tag,hole,top=None,w=None):
    row,col=int(hole[0]),int(hole[1]);x=col*256;bottom=398+(row-1)*203
    assert 1<=row<=3 and 1<=col<=4
    cls={"N":"normal","R":"friendly_red_hat","n":"normal","r":"friendly_red_hat","u":"ambiguous"}[tag]
    full=tag in "NR"
    if full:
        top=bottom-(116 if tag=="N" else 138);w=47 if tag=="N" else 48
    else:assert top is not None and w is not None
    box=[x-w,top,x+w+1,bottom+1]
    assert 0<=box[0]<box[2]<=1280 and 0<=box[1]<box[3]<=900
    return {"class":cls,"hole":{"row":row,"column":col},"visibility":"full_clear" if full else ("ambiguous_partial" if tag=="u" else "partial_identifiable"),"boxNativePx":box,"boxRepresentedPx":box_r(box)}
labels={}
def add(ctx,seq,*objects):
    id=f"{ctx}-{seq:02}";assert id not in labels
    labels[id]=[obj(*v) if isinstance(v,tuple) else obj(v[0],v[1:]) for v in objects]
# Calibration candidate visual annotations from actual fixed-order captures.
add("cal-a",1,"N23")
add("cal-a",2,"N12")
add("cal-a",3,"N24",("r","33",700,47))
add("cal-a",4,"R11",("r","23",498,47))
add("cal-a",5,"R23")
add("cal-a",6,"N22",("r","23",555,47))
add("cal-a",7,"N14","N31")
add("cal-a",8,"N13")
add("cal-a",9,"N11","N31")
add("cal-a",10,"N13",("u","31",786,31))
add("cal-a",11,("n","11",324,44),"N23")
add("cal-a",12,"N31",("n","34",736,43))
add("cal-b",1,"N23")
add("cal-b",2)
add("cal-b",3,("n","24",504,45),"R33")
add("cal-b",4,"R11",("r","23",482,47))
add("cal-b",5,("r","11",342,47),"R23")
add("cal-b",6,"N22",("r","23",475,48))
add("cal-b",7,"N14","N31")
add("cal-b",8,"N13")
add("cal-b",9,"N11")
add("cal-b",10,"N13")
add("cal-b",11,"N11",("n","23",495,47))
add("cal-b",12,"N34")
# Held-out validation context A; full-frame evidence inspected in its preregistered order.
add("val-a",1,"N23")
add("val-a",2,"N12")
add("val-a",3,"N24")
add("val-a",4,"R11","R33")
add("val-a",5,"N22")
add("val-a",6,"N14","N31")
add("val-a",7,"N13")
add("val-a",8,("u","11",381,36),"N31")
add("val-a",9,("n","11",309,45),"N31")
add("val-a",10,"N13","N23")
add("val-a",11,"N11")
add("val-a",12,("n","34",764,43))
# Held-out validation context B.
add("val-b",1,"N23")
add("val-b",2,"N12")
add("val-b",3,("r","33",728,47))
add("val-b",4,"R11",("r","33",728,47))
add("val-b",5,("r","23",482,48))
add("val-b",6,"N14","N31")
add("val-b",7,"N13")
add("val-b",8,"N11","N31")
add("val-b",9,"N31")
add("val-b",10,"N13","N23")
add("val-b",11,"N11")
add("val-b",12,"N34")
# Held-out validation context C.
add("val-c",1,"N23")
add("val-c",2,"N12")
add("val-c",3,"N24","R33")
add("val-c",4,"R11","R23")
add("val-c",5,"N22")
add("val-c",6)
add("val-c",7,"N13",("n","31",757,41))
add("val-c",8,("n","31",743,43))
add("val-c",9,"N31")
add("val-c",10,"N13","N23")
add("val-c",11,"N11",("n","31",743,43))
add("val-c",12,("n","31",756,42),"N34")
# Held-out validation context D.
add("val-d",1,"N23")
add("val-d",2,"N12",("u","24",584,34))
add("val-d",3,("n","24",511,45),"R33")
add("val-d",4,"R11","R23")
add("val-d",5,"N22",("u","31",779,36))
add("val-d",6,"N14",("n","31",716,45))
add("val-d",7,"N13","N31")
add("val-d",8,"N11")
add("val-d",9,("n","13",295,46),"N31")
add("val-d",10,"N23")
add("val-d",11,"N11","N31")
add("val-d",12,"N34")
def summarize(instances):
    n=sum(o["class"]=="normal" for o in instances);r=sum(o["class"]=="friendly_red_hat" for o in instances);u=sum(o["class"]=="ambiguous" for o in instances)
    clear=sum(o["class"]=="normal" and o["visibility"]=="full_clear" for o in instances)
    partial=sum(o["visibility"]!="full_clear" for o in instances)
    status="clear_normal_available" if clear else ("normal_partial_only" if n else ("forbidden_only" if r else ("ambiguous_only" if u else "empty")))
    occupied={(o["hole"]["row"],o["hole"]["column"]) for o in instances}
    holes=[{"row":rr,"column":cc} for rr in range(1,4) for cc in range(1,5) if (rr,cc) not in occupied]
    return {"status":status,"normalCount":n,"clearNormalCount":clear,"friendlyRedHatCount":r,"ambiguousCount":u,"partialCount":partial,"emptyFrame":not instances,"emptyHoles":holes}
def counts(rows):
    ret={"frames":len(rows),"normalOpportunityFrames":sum(x["normalCount"]>0 for x in rows),"clearNormalOpportunityFrames":sum(x["clearNormalCount"]>0 for x in rows),"normalInstances":sum(x["normalCount"] for x in rows),"clearNormalInstances":sum(x["clearNormalCount"] for x in rows),"friendlyRedHatFrames":sum(x["friendlyRedHatCount"]>0 for x in rows),"friendlyRedHatInstances":sum(x["friendlyRedHatCount"] for x in rows),"ambiguousFrames":sum(x["ambiguousCount"]>0 for x in rows),"ambiguousInstances":sum(x["ambiguousCount"] for x in rows),"emptyFrames":sum(x["emptyFrame"] for x in rows),"redHatOrEmptyOrAmbiguousFrames":sum(x["friendlyRedHatCount"]>0 or x["emptyFrame"] or x["ambiguousCount"]>0 for x in rows),"partialFrames":sum(x["partialCount"]>0 for x in rows),"partialInstances":sum(x["partialCount"] for x in rows),"partialNormalOnlyFrames":sum(x["status"]=="normal_partial_only" and x["friendlyRedHatCount"]==0 and x["ambiguousCount"]==0 for x in rows),"emptyHoleInstances":sum(len(x["emptyHoles"]) for x in rows),"statusCounts":dict(Counter(x["status"] for x in rows))}
    return ret
def main():
    assert not PUB.exists()
    m=json.loads(MAN.read_text(encoding="utf8"));p=json.loads(PREREG.read_text(encoding="utf8"))
    assert sha(PREREG)==m["preregisteredSHA256"]
    assert len(m["contexts"])==len(p["contexts"])==6
    assert [f["id"] for a in m["contexts"] for f in a["frames"]]==list(labels)
    PUB.mkdir(parents=True)
    images={};raw_by_id={};cal_labels=[];val_labels=[];val_inputs=[];pub_contexts=[];encoded=[]
    def encode(f):
        src=OUT/f["file"];assert src.stat().st_size==f["bytes"] and sha(src)==f["sha256"]
        with Image.open(src) as im:
            assert im.format=="PNG" and im.size==(1280,900)
            rgb=im.convert("RGB").resize((960,675),Image.Resampling.LANCZOS)
            dest=PUB/Path(f["file"]).with_suffix(".jpg")
            dest.parent.mkdir(exist_ok=True)
            rgb.save(dest,format="JPEG",quality=90)
        with Image.open(dest) as im:assert im.format=="JPEG" and im.mode=="RGB" and im.size==(960,675)
        row={"file":dest.relative_to(PUB).as_posix(),"sha256":sha(dest),"bytes":dest.stat().st_size,"sourceRawSha256":f["sha256"],"sourceRawBytes":f["bytes"]}
        encoded.append((src,dest,row));return row
    def publiccap(f):
        return {k:v for k,v in f.items() if k!="file"}
    for ctx,plan in zip(m["contexts"],p["contexts"]):
        assert ctx["id"]==plan["id"] and ctx["role"]==plan["role"] and ctx["freshContext"]
        assert ctx["status"]=="captured_pending_visual_verification"
        assert [f["plannedActiveElapsedS"] for f in ctx["frames"]]==plan["plannedActiveElapsedS"]
        ctx["status"]="captured_visual_verified_active"
        rule=encode(ctx["rule"]);ctxrow={"id":ctx["id"],"role":ctx["role"],"status":ctx["status"],"freshContext":True,"launchPointerPx":ctx["launchPointerPx"],"navigationScreen":ctx["navigationScreen"],"launchClickReturnMonotonicS":ctx["launchClickReturnMonotonicS"],"rule":{"sourcePNG":publiccap(ctx["rule"]),"representedJPEG":rule},"frames":[]}
        for f in ctx["frames"]:
            assert f["status"]=="captured_pending_visual_verification"
            f["status"]="captured_visual_verified_active";id=f["id"];image=encode(f["capture"]);images[id]=image;raw_by_id[id]=f["capture"]["sha256"]
            truth={"id":id,"contextId":ctx["id"],"imageSha256":image["sha256"],"sourceRawSha256":f["capture"]["sha256"],**summarize(labels[id]),"instances":labels[id]}
            if ctx["role"]=="calibration_candidates":cal_labels.append(truth)
            else:
                val_labels.append(truth)
                val_inputs.append({"id":id,"contextId":ctx["id"],"image":image,"visibleRule":RULE})
            ctxrow["frames"].append({"id":id,"plannedActiveElapsedS":f["plannedActiveElapsedS"],"status":f["status"],"sourcePNG":publiccap(f["capture"]),"representedJPEG":image})
        pub_contexts.append(ctxrow)
    # Exact 4 distinct source reference bytes. Per prereg choose earliest single clear
    # desired instance/no opposite, retaining any extra partial instance in heldback labels.
    # A second context rendered an identical normal frame; skip duplicate reference byte
    # to meet explicitly requested distinct actual source images without recapture.
    selected=[];used=set()
    for ctx in ("cal-a","cal-b"):
        refs=[]
        for cls in ("normal","friendly_red_hat"):
            candidates=[]
            for row in cal_labels:
                if row["contextId"]!=ctx or row["sourceRawSha256"] in used:continue
                clear=[o for o in row["instances"] if o["class"]==cls and o["visibility"]=="full_clear"]
                if not clear:continue
                opp=any(o["class"]!=cls for o in row["instances"])
                candidates.append((len(clear)!=1,opp,row["id"],clear,row))
            assert candidates,("No clear exemplar",ctx,cls)
            _,_,id,clear,row=min(candidates,key=lambda c:c[:3])
            used.add(row["sourceRawSha256"]);selected.append({"setId":ctx,"referenceClass":cls,"id":id,"imageSha256":images[id]["sha256"],"sourceRawSha256":raw_by_id[id],"selectedClearInstance":clear[0],"allInstances":row["instances"],"selectionNote":"Earliest qualifying clear unique-class frame preferring no other class, distinct raw bytes; another partial same-class object may remain visible."})
            descriptor="normal brown mole, no red hat (allowed target)" if cls=="normal" else "friendly mole wearing red hat (forbidden target)"
            refs.append({"referenceId":id,"referenceClass":cls,"classDescriptor":descriptor,"image":images[id],"visibleRule":RULE})
        # Collect sets in declared order, model-facing file never includes any bbox/point.
        if ctx=="cal-a":sets=[{"setId":ctx,"references":refs,"visibleRule":RULE}]
        else:sets.append({"setId":ctx,"references":refs,"visibleRule":RULE})
    assert len(used)==4
    assert len({images[r["id"]]["sha256"] for r in selected})==4
    m["visualVerificationSummary"]={"contexts":6,"rulePNGs":6,"activePNGs":72,"captureFailures":0,"visualMethod":"All fixed frame contact sheets reviewed, visible full/partial mole crops with manual extent overlays checked in separate non-model QC images, all rule crops verified."}
    write(MAN,m)
    common={"preregisteredSHA256":sha(PREREG),"captureManifestSHA256":sha(MAN),"nativeResolution":[1280,900],"representedResolution":[960,675],"representation":"Whole original RGB PNG converted and LANCZOS resized to JPEG quality 90, no crop, markup or interpolation."}
    bound="Only decoded full RGB, visible rule text and reference class descriptor (calibration) are model/locator-facing. Do not expose file paths/IDs, capture metadata, heldback labels, boxes, coordinates or annotations. Rule visible in active full-frame header; separate rule screenshot evidence only."
    cp=PUB/"calibration-inputs.json";clp=PUB/"calibration-labels.json";vp=PUB/"validation-inputs.json";vlp=PUB/"validation-labels.json";proto=PUB/"protocol.json";pp=PUB/"preregistered.json"
    write(cp,{"schema":"foveafinch-class-instance-calibration-inputs-v1",**common,"modelInputBoundary":bound,"sets":sets})
    write(vp,{"schema":"foveafinch-class-instance-validation-inputs-v1",**common,"modelInputBoundary":bound,"frames":val_inputs})
    mapper="Half-open XYXY [left,top,right,bottom) in native 1280x900. Represented 960x675: floor left/top×.75, ceil right/bottom×.75. Hole rows/columns 1-based from top/left. Whole visible mole body/hat width and height, not hole or cast shadow. Shared fixed visual geometry for full sprites verified with manual overlays; partial envelope visually annotated, approximate pixel-tight extent. Normal uncovered brown head/face, friendly red hat is explicit forbidden, ambiguous partial cap without enough shape/class evidence. No oracle point."
    write(clp,{"schema":"foveafinch-class-instance-calibration-labels-v1",**common,"frozenBeforeInference":True,"calibrationInputsSHA256":sha(cp),"coordinateConvention":mapper,"selectionPolicy":"All 24 candidate images retained. Four distinct actual reference bytes. Earliest single clear desired class with no opposite where possible; if duplicate raw across independent contexts, skipped only as reference (candidate retained) to meet distinct image requirement. Partial same-class companion remains labeled. No model output accessed.","selectedReferences":selected,"candidateLabels":cal_labels})
    c=counts(val_labels)
    selected_raws={r["sourceRawSha256"] for r in selected}
    selected_jpegs={r["imageSha256"] for r in selected}
    c["exactRawDuplicateOfReferenceFrames"]=sum(x["sourceRawSha256"] in selected_raws for x in val_labels)
    c["exactJPEGDuplicateOfReferenceFrames"]=sum(x["imageSha256"] in selected_jpegs for x in val_labels)
    c["uniqueValidationRawHashes"]=len({x["sourceRawSha256"] for x in val_labels})
    c["uniqueValidationJPEGHashes"]=len({x["imageSha256"] for x in val_labels})
    write(vlp,{"schema":"foveafinch-class-instance-validation-labels-v1",**common,"frozenBeforeInference":True,"validationInputsSHA256":sha(vp),"coordinateConvention":mapper,"protocol":"All 48 validation frames from four independent fresh contexts retained in preregistered order; no model output, hidden state, strategy or algorithm read. Empty frame has no mole evidence; empty holes are those without any visible instance, stale red X particles do not qualify. Normal class opportunity includes visually identifiable partial; clearNormalCount only fully exposed. Strict red/empty/ambiguous union includes overlap with positives and does not inflate by counting partial identifiable as ambiguous. Different contexts may produce identical deterministic rendered bytes; duplicates retained transparently.","counts":c,"frames":val_labels})
    shutil.copyfile(PREREG,pp);assert sha(pp)==sha(PREREG)
    write(proto,{"schema":"foveafinch-class-instance-public-protocol-v1",**common,"captureEntrySHA256":m["captureEntrySHA256"],"calibrationInputsSHA256":sha(cp),"calibrationHeldBackLabelsSHA256":sha(clp),"validationInputsSHA256":sha(vp),"validationHeldBackLabelsSHA256":sha(vlp),"clockNote":m["clockNote"],"source":"Original local safe practice view only; isolated headless muted fresh contexts with network blocked, ordinary UI launch only. No game actions, scores via API, source/DOM, model/strategy.","captureCount":72,"ruleCount":6,"failures":0,"protocol":"All fixed planned frames captured once and retained. Public provenance contains represented relative paths and raw PNG content hashes/bytes and monotonic screenshot brackets, no absolute/private raw path or labels. Model receives decoded RGB plus visible rule and reference class descriptor only.","contexts":pub_contexts})
    assert len(list(PUB.rglob("*.jpg")))==78
    for src,dest,e in encoded:
        assert sha(src)==e["sourceRawSha256"] and src.stat().st_size==e["sourceRawBytes"]
        assert sha(dest)==e["sha256"] and dest.stat().st_size==e["bytes"]
    for path in [cp,clp,vp,vlp,proto]:
        shutil.copyfile(path,OUT/path.name);assert sha(path)==sha(OUT/path.name)
    assert len(val_inputs)==len(val_labels)==48 and len(cal_labels)==24 and len(selected)==4
    assert "proof/" not in proto.read_text(encoding="utf8")
    print("selected reference IDs",[(r["setId"],r["referenceClass"],r["id"],len(r["allInstances"])) for r in selected])
    print(json.dumps(c,indent=2))
    for path in [PREREG,MAN,cp,clp,vp,vlp,proto]:print(path.relative_to(ROOT),sha(path),path.stat().st_size)
if __name__=="__main__":main()
