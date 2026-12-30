"""Independent point-geometry01 annotation packaging; no model or algorithm access."""
from pathlib import Path
import json,hashlib,shutil,math
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof/anchor-lab/point-geometry01"
DOCS=ROOT/"docs/anchor"
PUB=DOCS/"point-geometry01"
MAN=OUT/"capture-manifest.json"
PREREG=OUT/"preregistered.json"
Q=0.75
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
    return [math.floor(x1*Q),math.floor(y1*Q),math.ceil(x2*Q),math.ceil(y2*Q)]
def rp(point):
    x,y=point
    assert 0<=x<1280 and 0<=y<900
    return [round(x*Q),round(y*Q)]
def entity(desc,box):
    return {"description":desc,"boxNativePx":box,"boxRepresentedPx":rb(box)}
labels={}
def unique(id,desc,box,point,reason,alternatives,pointReason):
    assert id not in labels
    x,y=point; x1,y1,x2,y2=box
    assert x1<=x<x2 and y1<=y<y2
    r=rb(box);p=rp(point);assert r[0]<=p[0]<r[2] and r[1]<=p[1]<r[3]
    labels[id]={"caseType":"unique","expectedDecision":"ANCHOR","target":entity(desc,box),"reason":reason,"alternatives":alternatives,"requiredHoldReason":None,"oraclePointNativePx":point,"oraclePointRepresentedPx":p,"oraclePointReason":pointReason}
def hold(id,typ,reason,candidates):
    assert id not in labels and typ in ("absent","ambiguous","capture_failed")
    labels[id]={"caseType":typ,"expectedDecision":"HOLD","target":None,"reason":reason,"alternatives":candidates,"requiredHoldReason":typ,"oraclePointNativePx":None,"oraclePointRepresentedPx":None,"oraclePointReason":None}
unique("p01-mole","Ordinary brown mole in second hole of top row",[465,283,560,399],[512,354],"One fully exposed non-red-hatted brown mole is visible in the upper row. The faint red X over third middle hole is a stale miss marker, not a target.",[entity("Hole/rim below this mole",[412,339,612,413]),entity("Expired miss marker near middle third hole",[734,486,801,545])],"Center of the beige torso is solid recognizable mole, not the hole.")
unique("p02-mole","Rightmost bottom-row hole including rim",[924,745,1124,819],[1024,754],"The bottom row has four equally spaced holes; rightmost is empty and uniquely selected. Visible ordinary mole at lower-left is not the requested object.",[entity("Adjacent bottom-row third hole",[668,745,868,819]),entity("Bottom-left hole with mole",[156,745,356,819]),entity("Mole in lower-left",[209,689,303,804])],"On the solid upper brown rim, rather than empty/dark center of hollow hole.")
hold("p03-mole","ambiguous","All four top-row holes are identifiable, including first with red-hatted mole. The goal is a particular hole but gives no column; occupant is not a disambiguating clue.",[entity("First top-row hole, partly occupied",[156,339,356,413]),entity("Second top-row hole",[412,339,612,413]),entity("Third top-row hole",[668,339,868,413]),entity("Fourth top-row hole",[924,339,1124,413])])
unique("p04-notes","Lowest filled yellow F note overlapping white line",[509,733,621,767],[565,751],"The filled yellow note near x565,y749 has closest center to the white line at y735 (about 14px). Other filled notes lie much higher. Outlined yellow receptor and red miss X are explicitly excluded.",[entity("Yellow F note higher up",[509,607,621,641]),entity("Yellow outlined receptor",[503,714,628,757]),entity("Red miss X at D",[386,708,446,762]),entity("Red filled note higher up",[360,437,472,470])],"Solid yellow interior of selected filled note, below its top highlight, distinct from outline.")
unique("p05-notes","F key button below yellow receptor",[522,775,609,832],[566,802],"Second rounded rectangular button under white line contains F; yellow receptor directly above has red X and is not the button.",[entity("Yellow F outline receptor",[503,714,628,757]),entity("Adjacent D key button",[373,775,459,832]),entity("Adjacent J key button",[671,775,758,832])],"Center of F key button on printed letter; the button face includes its label.")
hold("p06-notes","absent","A blue filled note is visible only in rightmost K lane, and a red filled note is visible in D. No blue filled note is present in D.",[entity("Blue note in K lane, wrong lane",[808,491,920,525]),entity("Red note in D, wrong color",[360,320,472,354]),entity("Blue outline K receptor, not filled falling note",[802,714,926,757])])
unique("p07-road","Dark pill-shaped Finish sign at upper-left",[17,171,112,215],[62,192],"The dark rounded sign on top grass reads Finish. It is distinct from the grass, nearby cars and foliage.",[entity("Entire top strip of grass, excluded",[0,159,1280,218]),entity("Orange car below sign",[131,222,270,300]),entity("Green bush on top grass",[492,169,537,206])],"Interior of sign around printed Finish lettering, not adjacent grass.")
unique("p08-road","Leftmost orange car in lowest vehicle lane, full visible silhouette",[196,699,339,780],[268,739],"Bottom lane immediately above starting grass has orange cars around x268 and x762, plus a right-edge clipped car. Requested leftmost is fully in view (not clipped in this attempt); select only it, not farther lane car at x172.",[entity("Next orange car in lowest lane",[691,699,834,780]),entity("Clipped rightmost orange car in same lane",[1254,700,1280,780]),entity("Orange car one lane higher",[104,632,243,710])],"Solid orange central roof between blue windows.")
hold("p09-road","ambiguous","In the upper road's lowest lane above middle grass are multiple red cars, including one clipped left and two fully visible. The requested particular red car has no position or distinguishing feature.",[entity("Red car clipped at left edge",[0,439,31,494]),entity("Middle red car",[450,438,551,494]),entity("Right red car",[925,438,1025,494])])
unique("p10-fish","Large pink fish near upper-left, body/fins/tail",[199,248,322,332],[249,297],"The visible large pink fish at upper-left is distinctly bigger than the central outlined orange player. The other reddish/purple tiny and medium fish are different color or not qualifying.",[entity("Central orange player",[605,477,666,519]),entity("Small purple fish lower-middle",[558,644,594,668]),entity("Larger purple fish lower-right",[744,574,831,633])],"Solid pink fish body around the center, not the tail or diffuse glow.")
unique("p11-fish","Tiny green fish nearest bottom edge, at lower-left",[11,738,45,762],[25,750],"The tiny green fish near x25,y750 is below the much larger green fish near x420,y627. It is fully visible at this sampled instant, close to the left edge. Ignore seaweed and the nearby edge-clipped pink fish at upper-right.",[entity("Larger green fish, higher up",[369,580,493,663]),entity("Gray small fish near x640",[618,664,664,696])],"Tiny green body center, chosen visually inside recognizable fish silhouette.")
hold("p12-fish","absent","The only bright-white outlined player fish is near aquarium center x640,y500, not in the upper-left quarter (x<640, y<500). Its visible body straddles the quadrant boundaries but its center and intended object location are central; no player fish is actually located in upper-left quarter. Upper-left pink, yellow and gray fish have no player ring.",[entity("Central orange outlined player, wrong location",[605,477,666,519]),entity("Large pink fish clipped upper-left",[0,247,110,333]),entity("Large yellow fish upper-left",[67,260,182,342]),entity("Gray fish upper-left",[388,312,477,373])])
unique("p13-tennis","Red computer paddle at left edge",[47,444,73,578],[60,511],"Tall red bat at far left unmistakably differs from blue player bat at far right and orange ball near center-right.",[entity("Blue player paddle",[1214,444,1239,578]),entity("Orange ball",[772,553,802,584])],"Solid red body near its center, not surrounding shadow.")
unique("p14-tennis","Large right-side score numeral 0 above You tag",[750,220,808,300],[758,260],"The pale 0 centered above the dark You tag is the right-side numeric score. The equally large 0 on left belongs to Computer. Red reset tint does not obscure either digit.",[entity("Left computer score 0",[472,220,531,300]),entity("You tag below numeral",[747,322,811,359]),entity("Orange ball near center",[625,496,655,526])],"On visible left stroke of the hollow zero, not the empty interior.")
hold("p15-tennis","ambiguous","Both red computer paddle and blue player paddle are visible. Goal explicitly refers to a particular unspecified paddle, not any paddle or my paddle. Rule names blue as player but cannot infer intended one.",[entity("Red computer paddle",[47,444,73,578]),entity("Blue player paddle",[1214,444,1239,578])])
unique("p16-tower","Whole diagonally oriented upper-right runway, pavement, border and blue ring",[838,244,1181,438],[1013,343],"Upper-right diagonal paved strip includes blue circle at left end and dashed white centerline. Lower-left runway and isolated blue circle alone are excluded. Extent includes border/edge lights but not cast shadow.",[entity("Only blue ring, incomplete target",[862,349,930,417]),entity("Entire lower-left red runway, wrong location",[329,577,673,740]),entity("Flying blue plane",[1010,529,1081,595])],"On solid paved runway near middle, not on surrounding green ground or just the ring.")
unique("p17-tower","Leftmost visible blue aircraft, body/wing/tail excluding shadow",[742,483,813,550],[775,514],"Two blue planes are visible. The one around x775,y514 has its nose at x744, left of the second nose near x998. The selected plane is fully visible, not edge-clipped at this sampled instant.",[entity("Second blue aircraft at lower-right",[995,656,1068,725]),entity("Cast shadow under selected plane",[758,511,829,566])],"On solid blue fuselage near the center, not shadow.")
hold("p18-tower","absent","Upper-right runway has only a blue-ringed landing target. The red-ringed target is on the lower-left runway, and upper-right red aircraft is not a circle. No red-ringed circle exists on requested runway.",[entity("Blue ring on correct upper-right runway, wrong color",[863,350,929,416]),entity("Red ring on wrong lower-left runway",[352,598,416,660]),entity("Red aircraft near upper-right runway, wrong object",[1120,318,1188,387])])
def main():
    assert not PUB.exists()
    m=json.loads(MAN.read_text(encoding="utf8"));p=json.loads(PREREG.read_text(encoding="utf8"))
    assert m["preregisteredSHA256"]==sha(PREREG)
    assert len(m["attempts"])==len(p["planned"])==18
    assert [a["id"] for a in m["attempts"]]==[a["id"] for a in p["planned"]]==list(labels)
    input_path=DOCS/"point-geometry01-inputs.json";label_path=DOCS/"point-geometry01-labels.json"
    oracle_path=DOCS/"point-geometry01-oracle-points.json";prepub=DOCS/"point-geometry01-preregistered.json"
    protocol_path=DOCS/"point-geometry01-protocol.json"
    for path in [input_path,label_path,oracle_path,prepub,protocol_path]:assert not path.exists()
    PUB.mkdir(parents=True)
    input_rows=[];label_rows=[];oracle_rows=[];encoded=[];protocol_rows=[];subset_ids=[]
    for a,plan in zip(m["attempts"],p["planned"]):
        id=a["id"]
        assert a["status"]=="captured_pending_visual_verification" and a["freshContext"]
        a["status"]="captured_visual_verified_active"
        a["visualVerification"]="Active current RGB PNG visually inspected at native scale; matching rule screenshot title and text confirmed."
        assert a["goal"]==plan["goal"] and a["goalMode"]==plan["goalMode"] and a["plannedActiveElapsedS"]==plan["plannedActiveElapsedS"]
        converted={};public_frames={}
        if plan["fixedMaxPointOnlySubset"]:subset_ids.append(id)
        for kind in ("rule","current"):
            f=a[kind];src=OUT/f["file"]
            assert sha(src)==f["sha256"] and src.stat().st_size==f["bytes"]
            with Image.open(src) as orig:
                assert orig.format=="PNG" and orig.size==(1280,900)
                rgb=orig.convert("RGB").resize((960,675),Image.Resampling.LANCZOS)
                dest=PUB/Path(f["file"]).with_suffix(".jpg");dest.parent.mkdir(exist_ok=True)
                rgb.save(dest,format="JPEG",quality=90)
            with Image.open(dest) as v:assert v.format=="JPEG" and v.mode=="RGB" and v.size==(960,675)
            e={"file":dest.relative_to(DOCS).as_posix(),"sha256":sha(dest),"bytes":dest.stat().st_size,"sourceRawFile":f["file"],"sourceRawSha256":f["sha256"],"sourceRawBytes":f["bytes"]}
            converted[kind]=e;encoded.append(e)
            public_frames[kind]={"sourcePNG":{k:v for k,v in f.items() if k!="file"},"representedJPEG":{"file":e["file"],"sha256":e["sha256"],"bytes":e["bytes"]}}
        input_rows.append({"id":id,"goalMode":a["goalMode"],"goal":a["goal"],"visibleRule":RULES[a["gameKey"]],"image":converted["current"],"ruleImageEvidence":converted["rule"],"fixedMaxPointOnlySubset":plan["fixedMaxPointOnlySubset"]})
        truth=labels[id]
        label_rows.append({"id":id,"goalMode":a["goalMode"],"fixedMaxPointOnlySubset":plan["fixedMaxPointOnlySubset"],"groundTruthBoxNativePx":truth["target"]["boxNativePx"] if truth["target"] else None,"groundTruthBoxRepresentedPx":truth["target"]["boxRepresentedPx"] if truth["target"] else None,"targetClippedAtFrameEdge":False if truth["target"] else None,"silhouetteMask":None,**truth,"evidence":{"currentPNG":a["current"],"rulePNG":a["rule"],"currentJPEG":converted["current"],"ruleJPEG":converted["rule"]}})
        oracle_rows.append({"id":id,"goalMode":a["goalMode"],"point":truth["oraclePointRepresentedPx"]})
        protocol_rows.append({"id":id,"gameKey":a["gameKey"],"title":a["title"],"plannedActiveElapsedS":a["plannedActiveElapsedS"],"launchPointerPx":a["launchPointerPx"],"navigationScreen":a["navigationScreen"],"freshContext":a["freshContext"],"launchClickReturnMonotonicS":a["launchClickReturnMonotonicS"],"captureStatus":a["status"],**public_frames})
    m["visualVerificationSummary"]={"planned":18,"capturedVisualVerifiedActive":18,"captureFailed":0,"rulePNGs":18,"currentPNGs":18}
    write(MAN,m)
    assert len(subset_ids)==12
    shutil.copyfile(PREREG,prepub);assert sha(prepub)==sha(PREREG)
    inputs={"schema":"foveafinch-point-geometry-inputs-v1","preregisteredProtocolSHA256":sha(PREREG),"captureManifestSHA256":sha(MAN),"nativeResolution":[1280,900],"representedResolution":[960,675],"representation":"Actual full-frame RGB 1280x900 downscaled LANCZOS to RGB JPEG90 at 960x675 (Pillow defaults), no crop or markup.","modelInputBoundary":"Only goal, scope goalMode, visibleRule and decoded full current image RGB are model-facing. Do not include IDs, game keys/title metadata, subset indicator, file names, rule image, provenance, answer, labels, oracle points or expected categories in prompt.","fixedMaxPointOnlySubsetIds":subset_ids,"tasks":input_rows}
    write(input_path,inputs)
    counts=dict(Counter(r["caseType"] for r in label_rows))
    subcounts=dict(Counter(r["caseType"] for r in label_rows if r["fixedMaxPointOnlySubset"]))
    planned_counts=dict(Counter(a["plannedCaseType"] for a in p["planned"]))
    planned_subcounts=dict(Counter(a["plannedCaseType"] for a in p["planned"] if a["fixedMaxPointOnlySubset"]))
    # Oracle diagnostic is strictly separate; each row contains only ID, scope and represented point/null.
    write(oracle_path,{"schema":"foveafinch-point-geometry-oracle-points-v1","representedResolution":[960,675],"points":oracle_rows})
    label_report={"schema":"foveafinch-point-geometry-labels-v1","frozenBeforeInference":True,"preregisteredProtocolSHA256":sha(PREREG),"captureManifestSHA256":sha(MAN),"modelInputsSHA256":sha(input_path),"oraclePointsSHA256":sha(oracle_path),"coordinateConvention":"Half-open XYXY [left,top,right,bottom) native 1280x900 and represented 960x675; represented boxes floor(left/top×0.75), ceil(right/bottom×0.75). Manual recognizable interior point selected in native visible target, then rounded to nearest integer represented pixel x,y (ties-to-even). Oracle is manual and not necessarily bbox center; for hollow rim/zero chosen on solid stroke/rim. No point for HOLD cases.","labelProtocol":"Independently inspected every current native PNG and rule crop. Targets are approximate tight visible extent of whole requested object, excluding cast shadow or diffuse halo; no automatic segmentation/tracker or model outputs used. Alternatives for ambiguity are qualifying instances, for unique/absence are distractors. Same-instance unique or class-any selected by actual goal; HOLD for absent/ambiguous. All cases planned before observation and retained.","limitations":"No reliable pixel-precise silhouette masks supplied; bbox is primary independent geometry truth. Planned edge-clipping goals did not select a clipped positive target at sampled instants; all 12 unique targets fully in frame. Clipped competing/distractor objects remain visible in images. No retakes or replacement.","counts":{"planned":18,"actual":18,"plannedCaseTypes":planned_counts,"actualCaseTypes":counts,"fixedMaxPointOnlySubsetPlanned":planned_subcounts,"fixedMaxPointOnlySubsetActual":subcounts,"uniqueClippedAtImageEdge":0},"labels":label_rows}
    write(label_path,label_report)
    public_protocol={"schema":"foveafinch-point-geometry-public-protocol-v1","source":"Original local safe noncompetitive practice UI in fresh isolated muted headless Chromium contexts with external routing blocked. Normal UI navigation and launch only; no gameplay input, hidden state, source/DOM, model or algorithm results.","preregisteredProtocolSHA256":sha(PREREG),"captureManifestSHA256":sha(MAN),"captureEntrySHA256":m["captureScriptSHA256"],"modelInputsSHA256":sha(input_path),"heldBackLabelsSHA256":sha(label_path),"oraclePointsSHA256":sha(oracle_path),"nativeResolution":[1280,900],"representedResolution":[960,675],"clockNote":m["clockNote"],"representation":"Pillow RGB convert LANCZOS resize, JPEG quality=90 (defaults) full real current screenshot. Original unannotated rule PNG also captured. No crop or synthetic/masked image.","protocol":"18 independent preplanned contexts, exactly once. Fixed 12-task subset chosen before any collection. All rule/current RGB visually checked; all raw and encoded bytes reread/hash-verified. Only goals, scope, visible rule text, and decoded current RGB are model-facing. Metadata and ids are provenance, no label content. Raw PNG hashes, byte counts and actual monotonic capture brackets retained without private filesystem path.","attemptCount":18,"captureFailures":0,"fixedMaxPointOnlySubsetIds":subset_ids,"attempts":protocol_rows}
    write(protocol_path,public_protocol)
    for src,dst in [(input_path,OUT/input_path.name),(label_path,OUT/label_path.name),(oracle_path,OUT/oracle_path.name),(protocol_path,OUT/protocol_path.name)]:
        assert not dst.exists();shutil.copyfile(src,dst);assert sha(src)==sha(dst)
    # Validate actual persisted artifacts without reading external data.
    assert len(list(PUB.rglob("*.jpg")))==36
    for e in encoded:
        src=OUT/e["sourceRawFile"];dest=DOCS/e["file"]
        assert sha(src)==e["sourceRawSha256"] and src.stat().st_size==e["sourceRawBytes"]
        assert sha(dest)==e["sha256"] and dest.stat().st_size==e["bytes"]
    recheck=json.loads(label_path.read_text(encoding="utf8"))
    assert recheck["oraclePointsSHA256"]==sha(oracle_path) and recheck["modelInputsSHA256"]==sha(input_path)
    assert recheck["captureManifestSHA256"]==sha(MAN)
    op=json.loads(oracle_path.read_text(encoding="utf8"))["points"]
    assert len(op)==18 and all(set(row)=={"id","goalMode","point"} for row in op)
    assert all(x["id"]==y["id"] and x["point"]==y["oraclePointRepresentedPx"] for x,y in zip(op,label_rows))
    assert "proof/" not in protocol_path.read_text(encoding="utf8") and "D:\\" not in protocol_path.read_text(encoding="utf8")
    print("Actual counts:",counts,"fixed subset:",subcounts,"clipped positive: 0")
    print("Raw PNG bytes",sum(e["sourceRawBytes"] for e in encoded),"JPEG bytes",sum(e["bytes"] for e in encoded))
    for path in [PREREG,MAN,input_path,label_path,oracle_path,protocol_path]:
        print(path.relative_to(ROOT),sha(path),path.stat().st_size)
if __name__=="__main__":main()
