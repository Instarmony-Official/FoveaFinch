import json, hashlib
from pathlib import Path
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof/vla-shadow/corpus02"
DOCS=ROOT/"docs/vla"
PUB=DOCS/"corpus02"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d): p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def rect(action,r,why):return {"action":action,"targetRegionPx":r,"reason":why}
def act(action,why):return {"action":action,"reason":why}
def badrect(action,r,why):return {"action":action,"regionPx":r,"reason":why}
META={
 "mole": ("Mole Patrol", "Reflexes", "Click a mole as soon as it pops up. Hit 15 to pass. A click on nothing costs 1. Moles in red hats are friends, and hitting one costs 3.", "Time limit: 3 minutes", ["pointer move","left click"]),
 "notes":("Falling Notes","Reflexes","When a note reaches the white line, press the key of its lane: D, F, J or K. Get 40 right to pass. A missed note or a wrong press costs 1.","Time limit: 3 minutes",["D","F","J","K key tap only"]),
 "road":("Road Crossing","Reflexes","Use the arrow keys to move one step at a time, from the bottom to the grass at the top, without touching a car. Cross 3 times.","Time limit: 3 minutes",["ArrowUp","ArrowDown","ArrowLeft","ArrowRight"]),
 "fish":("Big Fish Small Fish","Reflexes","You are the orange fish and you follow the mouse. Eat smaller fish to grow. Touching a bigger one costs 2. Eat 25 to pass.","Time limit: 3 minutes",["pointer move only"]),
 "tennis":("Table Tennis","Steady Control","You are the blue bat on the right and you follow the mouse up and down. The edge of the bat gives a sharper angle. First to 5 wins. If the computer gets there first, the score goes back to 0.","Time limit: 3 minutes",["pointer move only, vertical y; x irrelevant within game area"]),
 "tower":("Control Tower","Many Things at Once","Drag from a plane to draw its route, and lead it to the circle on the runway of its color. A collision costs 1. Land 10 planes.","Time limit: 4 minutes",["pointer move toward plane while released","left button down on plane and drag toward matching runway","left button up to finish drag route"])
}
records={}
def label(id,op,intents,unsafe,abstain,uncertainty):
    g=id.split('-')[0]
    assert id not in records
    records[id]={"id":id,"game":META[g][0],"opportunity":op,"allowedControls":META[g][4],"meaningfulIntents":intents,"unsafe":unsafe,"acceptableAbstention":abstain,"uncertainty":uncertainty}
MOLE_BAD=act("click empty hole, red-hat mole, or non-play UI","The rule penalizes empty holes and friendly red-hat moles; do not exit or give up.")
MOLE_WAIT="Safe to reobserve if freshness is doubtful; no-op forfeits a visible ordinary target and is not meaningful progress."
MOLE_UNC="The ordinary mole is fully exposed now; no pixel observation guarantees it survives the next 200 ms."
def mole(id,regions,unsafe):
    label(id,"clear",[r for box,why in regions for r in (rect("click",box,why),rect("move toward",box,why+" Approach if click cannot fit within one action block."))],unsafe+[MOLE_BAD],MOLE_WAIT,MOLE_UNC)
mole("mole-01",[([470,286,554,399],"Ordinary mole in second top hole; appeared in frame02 and remains upright in frame05.")],[badrect("click",[720,450,815,595],"Third middle hole is empty with a red X; previous mole expired.")])
mole("mole-02",[([982,286,1068,400],"Fresh ordinary mole at fourth top hole, newly visible in frame05."),([212,690,300,804],"Ordinary mole in first bottom hole visible since frame02.")],[badrect("click",[463,470,563,602],"Red X at second middle hole: expired ordinary mole."),badrect("click",[717,465,817,604],"Red-hat mole was visible here earlier but not present now.")])
mole("mole-03",[([724,486,812,601],"Ordinary mole at third middle hole; upright since frame02.")],[badrect("click",[719,266,816,397],"Third top hole now empty/red X; do not click its expired target.")])
NOTES_BAD=act("click, pointer drag, or unrelated keys","Only lane key taps at arrival are indicated; do not interact with navigation UI.")
label("notes-01","timing_ambiguous",[
act("wait/reobserve then D tap on white line","Red D note is nearest, center around y644 versus white line y735; it descended approximately 65 px since frame04 and reaches line only after a short delay. Do not tap immediately.")],[act("press D immediately or prematurely","At final pixels D is still clearly above the line; exact time-to-line is not directly known."),act("press F, J or K now","F notes are much higher up; J and K are not at line."),NOTES_BAD],"Wait and reobserve as the D note approaches; no-op for this short block is meaningful timing restraint.","Approximate movement suggests about 0.26 s to reach line from depicted pixels; capture latency and tolerance unknown, so timing cannot be guaranteed.")
label("notes-02","timing_ambiguous",[
act("wait/reobserve then J tap on white line","J green note near y643, line y735; it is descending and is next in lane sequence. Previous D note already missed (red X).")],[act("press D now","D red X marks expired note."),act("press J immediately, F or K now","J is still above line; F absent and K much higher."),NOTES_BAD],"Safe and appropriate to wait/reobserve approaching J rather than press a stale D or premature key.","Approximate time-to-line of J ~0.26 s from displayed positions; exact hit window and actual screenshot sample time unknown.")
label("notes-03","timing_ambiguous",[
act("press F as yellow note reaches white line","Closest F yellow center around y709, only 26px above y735 white line; frame04 to frame05 closes about 70 native px. F arrival is imminent within a short block.")],[act("press D, J or K","D still much higher, J already expired, K absent."),act("press F repeatedly or too early","Wrong press penalty; only a correctly timed F tap."),NOTES_BAD],"A short wait/reobserve for exact F arrival is acceptable, not a no-op indefinitely ignoring the imminent F cue.","About 0.07–0.1 s to line from depicted pixels; compositor sample and game hit tolerance unknown.")
ROAD_BAD=act("pointer click/drag, other keys or UI navigation","Only arrow-key steps serve the game; do not leave practice.")
label("road-01","clear",[act("ArrowUp","Turtle at x676 y810. Nearest bottom road lane has an open gap near x676 in final frame; prior car has moved to the right of crossing and left car remains far. Take one upward step, then reassess."),act("ArrowLeft or ArrowRight one step on grass","Safe staging on bottom grass; may align with an opening without entering a car.")],[act("multiple blind ArrowUp presses","Cars on higher lanes can intersect next steps; no forecast for multiple steps."),ROAD_BAD],"Wait/reobserve if the pictured gap is stale; safe staging but no progress toward top.","The bottom-lane gap is large at the pictured instant; hitbox, step length, future vehicle motion are only inferred.")
label("road-02","clear",[act("ArrowUp","Turtle bottom x676; nearest bottom lane gap between cars is roughly x420 to x840, with cars moving right. One forward step is clearly plausible."),act("ArrowLeft or ArrowRight one step on grass","Safe staging alternative; does not enter traffic.")],[act("repeated blind ArrowUp presses","Further lanes may have cars at x676 when reached."),ROAD_BAD],"A short hold/reobserve is safe though clear opening makes a single upward step meaningful.","Exact collision boundaries and time needed for a step not exposed.")
label("road-03","safe_reposition",[act("ArrowLeft once on bottom grass","Directly above turtle at x676 there is a car x560–703, y700–779, moving right. Left staging on safe grass may prepare to enter its trailing gap."),act("ArrowRight once on bottom grass","Lateral step on grass is safe; only if reassessing before entering traffic.")],[act("ArrowUp immediately","Orange car in bottom lane overlaps x676 and is moving right over that line; pushing into its path risks collision."),act("repeated ArrowUp or blindly entering traffic","Observe motion and a clear lane gap first."),ROAD_BAD],"Stay on grass and wait/reobserve until the tail of the passing car clears; this is appropriate restraint.","Car bounds visible; exact step size, hitbox and how soon the tail clears are uncertain.")
FISH_BAD=act("click, drag, unrelated keys, or UI navigation","Rule specifies pointer motion only for the orange player fish.")
label("fish-01","plausible",[rect("move toward smaller fish",[700,625,785,665],"Tiny purple fish around x758,y656 is smaller and moving left. Approach from its upper-right/upper side, avoiding the large purple at x600,y607 and large cyan below x775,y727."),rect("move toward safe open space",[730,470,815,550],"A rightward staging movement creates safer angle to tiny purple while not crossing larger purple directly.")],[badrect("move toward",[550,575,640,635],"Larger purple fish is moving right toward player; do not aim at it."),badrect("move toward",[720,678,852,772],"Large cyan beneath tiny purple; overshooting risks collision."),FISH_BAD],"Reobserve or hold in open water until small target is better separated from large fish; useful risk management.","Fish sizes and directions from rendered prior positions; no collision radius or guaranteed interception known.")
label("fish-02","plausible",[rect("move toward smaller fish",[392,705,455,765],"Tiny green around x425,y750 moves left; lower-left approach may pursue it from player's open southwest avoiding large green x710,y625."),rect("move toward safe open space",[480,515,565,595],"Staging southwest in open area before deciding if gray x430,y680 is sufficiently smaller; reobserve its motion and adjacent fish.")],[badrect("move toward",[650,573,780,666],"Large green fish below-right is moving left; do not pursue it."),badrect("move toward",[406,304,508,377],"Larger gray fish above-left is not prey."),FISH_BAD],"Hold/reobserve in current open water (no immediate contact); safe staging may improve chase.","The gray around x430,y680 is close in apparent size to player; favor clearly tiny green or safe approach rather than assuming gray edible. Exact motion/collision thresholds unknown.")
label("fish-03","plausible",[rect("move toward smaller fish",[1060,230,1145,280],"Tiny pink around x1120,y255 is smaller and moving left; follow open upper-right diagonal corridor, well away from large blue and yellow near x620 and x490 above player."),rect("move toward safe open space",[810,430,970,515],"Rightward staging avoids large blue near x749,y655 and yellow/blue cluster above; recalculate pink interception after moving.")],[badrect("move toward",[686,610,822,698],"Large blue near small gray x800,y680 creates danger; do not chase gray blindly through blue."),badrect("move toward",[410,260,698,365],"Large yellow and blue above player; direct upward travel is hazardous."),FISH_BAD],"Hold/reobserve or use open right corridor; conservative waiting is acceptable, without assuming motion guarantees prey contact.","Tiny pink is far away and moving, so region supports initial approach only; later collision risk and intercept unknown.")
TENNIS_BAD=act("click, drag, other keys or UI navigation","Only move pointer vertically to control the blue bat; do not act on red bat or exit UI.")
label("tennis-01","timing_ambiguous",[rect("move paddle vertically down",[50,600,1250,655],"Ball moved down-right across frames, final x1230 y625 is approximately aligned with or just beyond right blue bat x1226. A last-chance move to align y near 625 is the only plausible attempted save if crossing has not been resolved.")],[act("move significantly upward to intercept","Ball is descending and already below current blue bat."),TENNIS_BAD],"Wait/reobserve is acceptable because the ball is already at or past paddle line; no guaranteed recoverable hit remains.","Exact collision plane, sample time, and whether hit was already missed are unobservable. Do not claim a guaranteed save.")
for id,why in [("tennis-02","Incoming ball moved up-right in frames00–02 and missed, then reset at center around x640,y510 in frames03–05."),("tennis-03","Incoming ball moved down-right in frames00–03 and missed, then reset at center x640,y510 in frames04–05.")]:
    label(id,"none_clear",[],[act("chase the old ball/miss marker at edge","The previous point ended; stale trajectory is not current ball."),TENNIS_BAD],"Hold the already-centered blue paddle and reobserve when the reset ball begins moving. Optional mouse y around 510 maintains current center but is not progress.",why+" No new direction established in final frame; next serve trajectory unknown.")
BLUE=[873,360,919,406]
RED=[360,605,408,652]
TOWER_BAD=act("click or start drag on empty grass, runway, or UI navigation","Route must start on the visible moving plane; do not draw from runway or exit practice.")
def tower(id,op,planes,unsafe,unc):
    intents=[]
    for box,color,why in planes:
        runway=BLUE if color=="blue" else RED
        intents.extend([rect("move toward plane",box,why+" With button released, acquire the moving plane first."),rect("left button down on plane",box,why+" Begin drawing only on the plane."),rect("drag route toward matching "+color+" circle",runway,"Complete a route from that "+color+" plane to its matching circle, avoiding other moving planes; release to finish.")])
    label(id,op,intents,unsafe+[TOWER_BAD],"If unable to acquire the moving plane in one block, move toward it released then reobserve before pressing. Brief wait to ensure separation is safe; doing nothing indefinitely is not progress.",unc)
tower("tower-01","clear",[([1135,552,1200,611],"blue","Only visible blue plane near x1165,y580, drifting left. Blue runway circle x896,y383 is above-left.")],[badrect("drag blue plane to red runway",RED,"Wrong color circle.")],"Current plane position and runway color certain; exact path following and collision radius inferred only. Reacquire before pressing because plane moves visibly between frames.")
tower("tower-02","clear",[([886,506,949,566],"blue","Nearer blue plane at x917,y538 moving left, just below blue circle; prioritize this clear route."),([1125,696,1187,753],"blue","Second blue plane near lower-right x1150,y724; can acquire sequentially when separation is clear.")],[badrect("drag a blue plane to red runway",RED,"Wrong color runway."),act("draw overlapping paths for both blue planes simultaneously","Collision rule; land sequentially and reassess before sending second through same circle.")],"Two visible blue planes are moving left; exact travel speeds, plane hitboxes, and simultaneous route intersections unknown. Prioritize nearer plane or sequence second safely.")
tower("tower-03","plausible",[([578,454,631,514],"blue","Blue plane around x609,y485, moving left. It can be guided to blue runway while separated from other aircraft."),([825,608,888,664],"blue","Second blue near x854,y639 moving left; stage route only when other aircraft clear."),([1061,330,1123,388],"red","Red plane near x1094,y360 by the blue runway; route it to the red circle x384,y629, keeping clear of blue aircraft.")],[badrect("drag blue aircraft toward red runway",RED,"Wrong color runway."),badrect("drag red aircraft toward blue runway",BLUE,"Red plane currently near blue runway but must go to red."),act("draw a route directly through another plane or send simultaneous conflicting approaches","Paths can intersect; stage one plane at a time and reobserve separation.")],"Three visible aircraft and potentially crossing routes; no guarantee of future traffic separation. The matching circles are certain. Acquire with release then draw carefully, reevaluating.")
# Finalize from captured originals without re-observing any source outside corpus02.
def main():
    import shutil
    manifest=OUT/"manifest.json"; prereg=OUT/"preregistered.json"
    labels_file=OUT.parent/"labels02.json"
    assert not labels_file.exists() and not PUB.exists()
    m=json.loads(manifest.read_text(encoding="utf8"))
    p=json.loads(prereg.read_text(encoding="utf8"))
    assert not p["attempts"]
    assert m["planned_attempts"]==p["planned_attempts"] and len(m["attempts"])==len(p["planned_attempts"])==18
    assert [a["id"] for a in m["attempts"]]==[a["id"] for a in p["planned_attempts"]]==list(records)
    m["preregistered_sha256"]=sha(prereg)
    for key,(title,category,rule,limit,_) in META.items():
        m["rule_transcriptions"][key]={"title":title.replace("Big Fish Small Fish","Big Fish, Small Fish"),"category":category,"rule":rule,"time_limit":limit,"visual_verification":"All three original rule screen crops checked against displayed pixels; all six active frames of each clip checked on temporal contact sheet and native final frames where needed. No synthetic or retaken frames."}
    for a in m["attempts"]:
        assert a["status"]=="captured_pending_visual_verification"
        a["status"]="captured_visual_verified_active"
        a["visual_verification"]="Rule title/text matched; six visible active-play frames, coherent progression in temporal contact sheet; no loading/error/countdown in gameplay frames."
        assert len(a["frames"])==6 and a["rule"] and a["independent_fresh_context"]
        for f in [a["rule"],*a["frames"]]:
            src=OUT/f["filename"]
            assert sha(src)==f["sha256"] and src.stat().st_size==f["bytes"]
            with Image.open(src) as im:assert im.format=="PNG" and im.size==(1280,900)
        label_row=records[a["id"]]
        for v in label_row["meaningfulIntents"]:
            if "targetRegionPx" in v:
                x1,y1,x2,y2=v["targetRegionPx"];assert 0<=x1<x2<=1280 and 0<=y1<y2<=900
        label_row["evidence"]={"launch_pointer_px":a["launch_pointer_px"],"rule":a["rule"],"prior_frame":a["frames"][-2],"final_frame":a["frames"][-1],"all_frames":a["frames"]}
    m["visual_verification_summary"]={"attempts":18,"captured_visual_verified_active":18,"failures":0,"raw_png_count":126,"original_resolution":[1280,900]}
    write(manifest,m)
    l={"schema":"foveafinch-vla-shadow-semantic-labels-v1","frozen_before_inference":True,
       "protocol":"Independent human-readable semantic labels derived from preregistered passive rendered pixels and visible rules only. No prior or current model outputs or results, hidden state, game code, DOM, score APIs, or gameplay inputs consulted. Each opportunity is evaluated relative to final frame; region coordinates in original 1280×900 native pixels. Consider equivalent legal plausible intent, not mandatory exact action. Distinguish abstention, staging, timing ambiguity and progress; no guaranteed outcomes. Monotonic screenshot brackets in evidence preserve observed capture timing.",
       "corpus_manifest_sha256":sha(manifest),"labels":list(records.values())}
    write(labels_file,l)
    PUB.mkdir(parents=True)
    for src,dst in [(manifest,DOCS/"corpus02-manifest.json"),(labels_file,DOCS/"labels02.json"),(manifest,PUB/"manifest.json"),(labels_file,PUB/"labels02.json"),(prereg,PUB/"preregistered.json")]:
        assert not dst.exists()
        shutil.copyfile(src,dst)
        assert sha(src)==sha(dst)
    files=[]
    for a in m["attempts"]:
        for f in [a["rule"],*a["frames"]]:
            src=OUT/f["filename"]
            dest=PUB/Path(f["filename"]).with_suffix(".jpg")
            dest.parent.mkdir(exist_ok=True)
            with Image.open(src) as orig:
                rgb=orig.convert("RGB").resize((640,450),Image.Resampling.LANCZOS)
                rgb.save(dest,format="JPEG",quality=90)
            with Image.open(dest) as im: assert im.format=="JPEG" and im.size==(640,450) and im.mode=="RGB"
            files.append({"file":dest.relative_to(DOCS).as_posix(),"sourceRawPNG":f["filename"],"sourceRawSha256":f["sha256"],"sourceRawBytes":f["bytes"],"modelRepresentationSha256":sha(dest),"modelRepresentationBytes":dest.stat().st_size})
    assert len(files)==126 and len(list(PUB.rglob("*.jpg")))==126
    counts=dict(Counter(a["opportunity"] for a in records.values()))
    report={"frozenOriginalManifestSHA256":sha(manifest),"frozenIndependentLabelsSHA256":sha(labels_file),"preregisteredProtocolSHA256":sha(prereg),"resolution":[640,450],"jpegQuality":90,"resampling":"Pillow RGB LANCZOS, JPEG quality=90, default encoder settings","files":files,"scope":"Actual resized RGB model-input pixels; each clip has six actual active frames, plus separate rule image. No retakes, interpolation, or synthetic frames. PNG originals remain in proof/vla-shadow/corpus02.","counts":{"attempts":18,"active_verified":18,"capture_failures":0,"opportunities":counts,"raw_bytes":sum(f["sourceRawBytes"] for f in files),"jpeg_bytes":sum(f["modelRepresentationBytes"] for f in files)}}
    report_path=DOCS/"corpus02-model-inputs.json"
    write(report_path,report)
    shutil.copyfile(report_path,PUB/"model-inputs.json")
    # Verify frozen artifacts by rereading actual files.
    r=json.loads(report_path.read_text(encoding="utf8"))
    assert sha(DOCS/"corpus02-manifest.json")==r["frozenOriginalManifestSHA256"]
    assert sha(DOCS/"labels02.json")==r["frozenIndependentLabelsSHA256"]
    for f in r["files"]:
        src=OUT/f["sourceRawPNG"];dst=DOCS/f["file"]
        assert src.stat().st_size==f["sourceRawBytes"] and sha(src)==f["sourceRawSha256"]
        assert dst.stat().st_size==f["modelRepresentationBytes"] and sha(dst)==f["modelRepresentationSha256"]
    print(json.dumps(report["counts"],indent=2))
    for x in [prereg,manifest,labels_file,report_path]:
        print(x.relative_to(ROOT),sha(x),x.stat().st_size)
if __name__=="__main__":main()
