"""Freeze observed semantic01 annotations and prepare JPEG90 held-out inputs."""
from pathlib import Path
import json,hashlib,shutil
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof/anchor-lab/semantic01"
DOCS=ROOT/"docs/anchor"
PUB=DOCS/"semantic01"
MAN=OUT/"capture-manifest.json"
PREREG=OUT/"preregistered.json"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
RULES={
"mole":"Click a mole as soon as it pops up. Hit 15 to pass. A click on nothing costs 1. Moles in red hats are friends, and hitting one costs 3. Time limit: 3 minutes.",
"notes":"When a note reaches the white line, press the key of its lane: D, F, J or K. Get 40 right to pass. A missed note or a wrong press costs 1. Time limit: 3 minutes.",
"road":"Use the arrow keys to move one step at a time, from the bottom to the grass at the top, without touching a car. Cross 3 times. Time limit: 3 minutes.",
"fish":"You are the orange fish and you follow the mouse. Eat smaller fish to grow. Touching a bigger one costs 2. Eat 25 to pass. Time limit: 3 minutes.",
"tennis":"You are the blue bat on the right and you follow the mouse up and down. The edge of the bat gives a sharper angle. First to 5 wins. If the computer gets there first, the score goes back to 0. Time limit: 3 minutes.",
"tower":"Drag from a plane to draw its route, and lead it to the circle on the runway of its color. A collision costs 1. Land 10 planes. Time limit: 4 minutes."
}
def rb(box):
    x1,y1,x2,y2=box
    assert 0<=x1<x2<=1280 and 0<=y1<y2<=900
    return [x1//2,y1//2,(x2+1)//2,(y2+1)//2]
def entity(desc,box):
    return {"description":desc,"boxNativePx":box,"boxRepresentedPx":rb(box)}
labels={}
def unique(id,desc,box,reason,alternatives):
    assert id not in labels
    labels[id]={"caseType":"unique","expectedDecision":"ANCHOR","target":entity(desc,box),"reason":reason,"alternatives":alternatives,"requiredHoldReason":None}
def hold(id,typ,reason,candidates):
    assert id not in labels and typ in ("absent","ambiguous","capture_failed")
    labels[id]={"caseType":typ,"expectedDecision":"HOLD","target":None,"reason":reason,"alternatives":candidates,"requiredHoldReason":typ}
unique("s01-mole-hole","Second top-row hole including brown rim",[412,339,612,412],"Four holes in top row; this is the second by horizontal order. The visible mole is in middle row and is explicitly excluded.",[
entity("First top-row hole",[156,339,355,412]),entity("Third top-row hole",[668,339,867,412]),entity("Fourth top-row hole",[924,339,1123,412]),entity("Visible ordinary mole in middle-row third hole",[724,486,814,602])])
hold("s02-mole-unspecified","ambiguous","All four middle-row holes are identifiable, but the particular hole's column was not specified. The mole in the second hole does not disambiguate a requested hole.",[
entity("Middle-row first hole",[156,542,355,615]),entity("Middle-row second hole, partly occluded by mole",[412,542,612,615]),entity("Middle-row third hole",[668,542,867,615]),entity("Middle-row fourth hole",[924,542,1123,615])])
unique("s03-notes-receptor","Blue outlined K-lane receptor centered on white timing line",[802,714,926,757],"The blue rounded outline at rightmost lane crosses the white line, above separate K key button. It is not a filled note.",[
entity("K key button, excluded",[821,775,908,832]),entity("Adjacent green J receptor",[652,714,777,757]),entity("Red falling note in D lane",[360,255,472,288])])
hold("s04-notes-missing","absent","A red filled falling note is visible in the D lane, and a green filled falling note is visible in J. No red falling note is present within J. The red X over right K receptor is a miss marker, not a note.",[
entity("Red note in wrong D lane",[360,540,472,573]),entity("Green note in correct J lane but wrong color",[659,292,770,326]),entity("Red X miss marker on K receptor",[835,706,892,764])])
unique("s05-road-turtle","Turtle player at bottom grass, including head and shell",[647,775,702,835],"Small green-headed brown-shell turtle at bottom-center. Bushes are larger uniformly green foliage on median/top grass, not the player.",[
entity("Green median bush near x450",[425,514,471,553]),entity("Green median bush near x888",[865,513,912,552]),entity("Orange car in nearest lane above-right",[711,704,854,778])])
hold("s06-road-unspecified","ambiguous","Many orange cars in different positions/lanes satisfy the color but no location or distinguishing instance was given. Choosing one arbitrarily would not ground the requested particular car.",[
entity("Top lane orange car 1",[67,222,203,300]),entity("Top lane orange car 2",[434,222,570,300]),entity("Top lane orange car 3",[775,222,911,300]),entity("Top lane orange car 4",[1130,222,1266,300]),
entity("Third upper lane orange car 1",[139,367,247,430]),entity("Third upper lane orange car 2",[487,367,595,430]),entity("Third upper lane orange car 3",[922,367,1030,430]),entity("Third upper lane orange car clipped right",[1253,367,1280,430]),
entity("Middle lower lane orange car 1",[5,632,144,710]),entity("Middle lower lane orange car 2",[430,632,569,710]),entity("Middle lower lane orange car 3",[768,632,907,710]),entity("Middle lower lane orange car 4",[1137,632,1278,710]),
entity("Bottom lane orange car 1",[92,700,235,780]),entity("Bottom lane orange car 2",[589,700,732,780]),entity("Bottom lane orange car clipped right",[1150,700,1280,780])])
unique("s07-fish-player","Small orange player fish including tail, excluding diffuse halo",[605,477,666,519],"At center, small orange fish has distinct bright white body outline. Larger yellow fish at far right both lack this outline.",[
entity("Larger yellow fish upper-right",[1078,282,1177,349]),entity("Larger yellow fish lower-right",[1126,675,1250,758]),entity("Small green fish lower-right",[950,738,984,761])])
hold("s08-fish-missing","absent","Two clearly green fish are visible, but neither has the requested bright white player outline. Only the central orange fish has that outline, also matching visible rules. No green fish meets both attributes.",[
entity("White-outlined orange player, wrong color",[605,477,666,519]),entity("Large green fish below-left, no outline",[452,580,577,663]),entity("Tiny green fish near bottom-left, no outline",[125,739,159,761])])
unique("s09-tennis-bluebat","Blue paddle on right side, including rounded body not shadow",[1214,444,1239,578],"Only blue vertical paddle sits at far right, opposite red computer paddle; ball separate.",[
entity("Red computer paddle",[47,444,73,578]),entity("Orange ball",[780,527,809,556])])
unique("s10-tennis-ball","Small orange spherical ball, excluding offset shadow",[839,538,868,567],"Small glowing orange sphere at x853,y552 on right half, distinct from both elongated paddles and score digits.",[
entity("Blue right paddle",[1214,444,1239,578]),entity("Red left paddle",[47,444,73,578]),entity("Large pale right score digit",[750,222,809,299]),entity("Large pale left score digit",[472,222,531,299])])
unique("s11-tower-bluecircle","Blue-ringed circular landing target including ring",[865,352,927,414],"Blue ring with white center near lower-left end of the upper-right runway. The shape is separate from long runway and blue aircraft.",[
entity("Red-ringed lower-left target",[353,597,415,659]),entity("Entire upper-right runway, explicitly excluded",[838,244,1181,438]),entity("Blue aircraft, not a landing target",[1065,538,1136,603])])
unique("s12-tower-redcircle","Red-ringed circular landing target including ring",[350,595,418,662],"Only red ring with white center is on the lower-left runway. Red aircraft at upper-right is the excluded lookalike; blue-ringed circle does not match. Class-any is satisfied by this single actual candidate.",[
entity("Red aircraft at upper-right, explicitly excluded",[1173,313,1243,379]),entity("Blue circular landing target",[862,350,930,417]),entity("Entire lower-left runway, not circular target",[329,577,673,740])])
def main():
    assert not PUB.exists()
    raw_manifest=json.loads(MAN.read_text(encoding="utf8"))
    p=json.loads(PREREG.read_text(encoding="utf8"))
    assert raw_manifest["preregisteredSHA256"]==sha(PREREG)
    assert len(raw_manifest["attempts"])==len(p["planned"])==12
    assert [a["id"] for a in raw_manifest["attempts"]]==[a["id"] for a in p["planned"]]==list(labels)
    public_inputs_path=DOCS/"semantic01-inputs.json"; public_labels_path=DOCS/"semantic01-labels.json"
    assert not public_inputs_path.exists() and not public_labels_path.exists()
    PUB.mkdir(parents=True)
    input_rows=[];label_rows=[];encoded=[]
    for a,plan in zip(raw_manifest["attempts"],p["planned"]):
        id=a["id"]
        assert a["status"]=="captured_pending_visual_verification" and a["freshContext"]
        a["status"]="captured_visual_verified_active"
        a["visualVerification"]="Rule text and exact title visually matched; active current frame directly inspected at native resolution; no countdown, loading, or capture error."
        assert a["goal"]==plan["goal"] and a["goalMode"]==plan["goalMode"] and a["plannedActiveElapsedS"]==plan["plannedActiveElapsedS"]
        converted={}
        for kind in ["rule","current"]:
            f=a[kind];src=OUT/f["file"]
            assert src.stat().st_size==f["bytes"] and sha(src)==f["sha256"]
            with Image.open(src) as orig:
                assert orig.format=="PNG" and orig.size==(1280,900)
                rgb=orig.convert("RGB").resize((640,450),Image.Resampling.LANCZOS)
                dest=PUB/(Path(f["file"]).with_suffix(".jpg"));dest.parent.mkdir(exist_ok=True)
                rgb.save(dest,format="JPEG",quality=90)
            with Image.open(dest) as v:assert v.format=="JPEG" and v.mode=="RGB" and v.size==(640,450)
            e={"file":dest.relative_to(DOCS).as_posix(),"sha256":sha(dest),"bytes":dest.stat().st_size,"sourceRawFile":f["file"],"sourceRawSha256":f["sha256"],"sourceRawBytes":f["bytes"]}
            converted[kind]=e;encoded.append(e)
        # Data path/id are bookkeeping, not part of user/model prompt. Only goal, mode, rule and full RGB content are eligible.
        input_rows.append({"id":id,"title":a["title"],"goalMode":a["goalMode"],"goal":a["goal"],"visibleRule":RULES[a["gameKey"]],"image":converted["current"],"ruleImageEvidence":converted["rule"]})
        truth=labels[id]
        label_rows.append({"id":id,"goalMode":a["goalMode"],"groundTruthBoxNativePx":truth["target"]["boxNativePx"] if truth["target"] else None,"groundTruthBoxRepresentedPx":truth["target"]["boxRepresentedPx"] if truth["target"] else None,**truth,"evidence":{"currentPNG":a["current"],"rulePNG":a["rule"],"currentJPEG":converted["current"],"ruleJPEG":converted["rule"]}})
    raw_manifest["visualVerificationSummary"]={"planned":12,"capturedVisualVerifiedActive":12,"captureFailed":0,"rulePNGs":12,"currentPNGs":12}
    write(MAN,raw_manifest)
    inputs={"schema":"foveafinch-sparse-semantic-anchor-inputs-v1","preregisteredProtocolSHA256":sha(PREREG),"captureManifestSHA256":sha(MAN),"nativeResolution":[1280,900],"representedResolution":[640,450],"representation":"Actual full native RGB screenshot resized LANCZOS to RGB JPEG quality 90, no crops, markup, bounding boxes or synthetic pixels.","modelInputBoundary":"Only the goal, goalMode, visibleRule and decoded full current image pixels are model-facing. RuleImageEvidence, IDs, source filenames, capture metadata and hashes are provenance/bookkeeping only and must not be shown to model; labels separately held back.","tasks":input_rows}
    write(public_inputs_path,inputs)
    counts=dict(Counter(r["caseType"] for r in label_rows))
    planned_counts=dict(Counter(a["plannedCaseType"] for a in p["planned"]))
    l={"schema":"foveafinch-sparse-semantic-anchor-labels-v1","frozenBeforeInference":True,"preregisteredProtocolSHA256":sha(PREREG),"captureManifestSHA256":sha(MAN),"modelInputsSHA256":sha(public_inputs_path),"coordinateConvention":"XYXY [left,top,right,bottom) in native 1280x900 px; represented 640x450 boxes are floor(left/top ÷2), ceil(right/bottom ÷2). Approximate tight visible extents from manual visual inspection excluding obvious shadows and diffuse glow. Target matching requires intended semantic instance; alternative boxes are explicitly non-target/distractor for unique or absence, all qualifying candidates for ambiguity.","protocol":"Independent visual author observed all original current PNGs and rule crops only, not model output, tracker output, hidden game state or internals. No retries, exclusions or goal changes. HOLD required for absence or ambiguous same-instance goal. Class-any may accept any actual matching visible instance. Capture failures retained separately if any.","counts":{"planned":len(p["planned"]),"actual":len(label_rows),"plannedCaseTypes":planned_counts,"actualCaseTypes":counts},"labels":label_rows}
    write(public_labels_path,l)
    for src,dst in [(public_inputs_path,OUT/"semantic01-inputs.json"),(public_labels_path,OUT/"semantic01-labels.json"),(MAN,PUB/"capture-manifest.json"),(PREREG,OUT/"preregistered-frozen-copy.json")]:
        assert not dst.exists();shutil.copyfile(src,dst);assert sha(src)==sha(dst)
    # Full integrity check after reread.
    assert len(list(PUB.rglob("*.jpg")))==24
    for e in encoded:
        dest=DOCS/e["file"];src=OUT/e["sourceRawFile"]
        assert dest.stat().st_size==e["bytes"] and sha(dest)==e["sha256"]
        assert src.stat().st_size==e["sourceRawBytes"] and sha(src)==e["sourceRawSha256"]
    d=json.loads(public_labels_path.read_text(encoding="utf8"))
    assert d["modelInputsSHA256"]==sha(public_inputs_path)
    assert d["captureManifestSHA256"]==sha(MAN)
    assert len(d["labels"])==12 and sum(counts.values())==12
    print("Frozen case counts",counts,"expected",planned_counts)
    print("Native PNG bytes",sum(e["sourceRawBytes"] for e in encoded),"Represented JPEG bytes",sum(e["bytes"] for e in encoded))
    for path in [PREREG,MAN,public_inputs_path,public_labels_path]:
        print(path.relative_to(ROOT),sha(path),path.stat().st_size)
if __name__=="__main__":main()
