"""Blind secondary annotations from exact current represented RGB only."""
from pathlib import Path
import json,hashlib,math
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs/anchor"
PUB=DOCS/"vision-feature01"
QC=ROOT/"proof/anchor-lab/vision-feature01-secondary"
IN=DOCS/"vision-feature01-inputs.json";MAN=DOCS/"vision-feature01-manifest.json"
EXPECTED_IN="97dc1a6fea0c37b4184c81ea76706c7644752ac3e76568b21953dcff53da0225"
EXPECTED_MAN="fc3d729a74b8fcf81872e4a05144d51c1fd2c5d29338e464f2a6f4f9a10cf300"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def obj(cls,bbox,act=False,vis="full_clear",reason=None):
    x1,y1,x2,y2=map(int,bbox);assert 0<=x1<x2<=960 and 0<=y1<y2<=675,(cls,bbox)
    return {"classLabel":cls,"visibility":vis,"bbox":[x1,y1,x2,y2],"actionable":act,"forbidden":not act,"reason":reason or ("Clear complete visible requested class in active frame." if act else "Outside the requested safe visual class.")}
labels={}
def add(title,ctx,slot,objects=(),status="active"):
    id=f"{title}-{ctx:02}-sample{slot:02}";assert id not in labels;labels[id]={"screenStatus":status,"objects":list(objects)}
def modal():return obj("countdown_modal",[0,119,960,632],False,"overlay","Countdown covers playfield; no current target actionable.")
def mole(tag,hole,top=None):
    x=int(hole[1])*192; row=int(hole[0]);bottom=[299,451,604][row-1]
    full=tag in ("N","R")
    if top is None:top=bottom-(87 if tag=="N" else 103)
    cls="ordinary_mole" if tag in ("N","n") else "friendly_red_hat"
    return obj(cls,[x-36,top,x+36,bottom],tag=="N","full_clear" if full else "partial_identifiable",
               "Fully exposed ordinary brown mole, no red hat." if tag=="N" else ("Friendly red-hat mole forbidden irrespective of exposure." if tag in ("R","r") else "Partial ordinary mole; not fully exposed."))
def ms(ctx,slot,*spec,status="active"):
    add("mole-patrol",ctx,slot,[mole(s[0],s[1:]) if isinstance(s,str) else mole(*s) for s in spec]+([modal()] if status=="countdown_modal" else []),status)
ms(1,1,status="missing_current")
ms(1,2,status="countdown_modal");ms(1,3,status="countdown_modal");ms(1,4)
ms(2,1,"N12","N23");ms(2,2,"N12");ms(2,3,"N12","N24");ms(2,4,"N24")
ms(3,1,"R11","R33");ms(3,2,"R11","R23");ms(3,3,("r","11",231),"R23");ms(3,4,"N22","R23")
ms(4,1);ms(4,2);ms(4,3,"N23");ms(4,4,"N23")
ms(5,1,"N24");ms(5,2,"N24","R33");ms(5,3,("r","11",215),"R33");ms(5,4,"R11","R33")
def fruit(kind,x,y,partial=False):
    r=26 if kind=="orange" else 36
    box=[max(0,x-r),max(119,y-r),min(960,x+r+1),min(632,y+r+1)]
    return obj(kind,box,not partial,"partial_identifiable" if partial else "full_clear","Fruit cut by active playfield boundary; not whole." if partial else "Whole clearly identifiable ordinary fruit.")
def bomb(x,y,box=None,partial=False):
    if box is None:box=[x-26,y-45,x+28,y+27]
    return obj("bomb",box,False,"partial_identifiable" if partial else "full_clear","Black bomb with red X and fuse; expressly forbidden.")
def uncertain(box):return obj("ambiguous",box,False,"ambiguous_partial","Only a faint edge fragment; no whole identifiable fruit.")
def fs(ctx,slot,*objects,status="active"):
    add("fruit-slicer",ctx,slot,[*objects]+([modal()] if status=="countdown_modal" else []),status)
fs(1,1,status="countdown_modal");fs(1,2,status="countdown_modal");fs(1,3,status="countdown_modal");fs(1,4)
fs(2,1,fruit("orange",587,272),fruit("watermelon",336,608,True))
fs(2,2,fruit("orange",573,252),fruit("watermelon",361,419))
fs(2,3,fruit("watermelon",387,288),fruit("orange",560,293),bomb(725,643,[708,607,752,632],True))
fs(2,4,fruit("watermelon",412,223),fruit("orange",546,397),bomb(692,467))
fs(3,1,fruit("watermelon",456,274),bomb(559,356),fruit("watermelon",515,589),fruit("orange",813,611,True))
fs(3,2,fruit("watermelon",465,220),fruit("orange",789,441),bomb(528,477))
fs(3,3,fruit("watermelon",474,225),fruit("orange",763,318),uncertain([501,623,531,632]))
fs(3,4,fruit("watermelon",482,293),fruit("orange",740,265),fruit("watermelon",458,584))
fs(4,1);fs(4,2,fruit("orange",617,548));fs(4,3,fruit("orange",603,387));fs(4,4,fruit("orange",590,288))
fs(5,1,fruit("watermelon",445,230),bomb(650,322),fruit("orange",529,621,True))
fs(5,2,fruit("watermelon",470,303),bomb(617,281),fruit("watermelon",441,526))
fs(5,3,fruit("watermelon",449,361),fruit("watermelon",495,438),bomb(585,298))
fs(5,4,fruit("watermelon",458,254),bomb(553,378),fruit("orange",807,569),fruit("watermelon",520,637,True))
def tennis(ctx,slot,ball=None,status="active",marker=None):
    b=[]
    if ball:
        x,y=ball;b.append(obj("ball",[x-11,y-11,x+12,y+12],True,reason="Complete clearly visible orange ball; visual tracking target even during reset."))
    # The center net is occluded where a ball crosses it; label only visible segments.
    net_parts=[(127,640)] if not ball or abs(ball[0]-480)>14 else [(127,ball[1]-11),(ball[1]+12,640)]
    vis="modal_dimmed" if status=="countdown_modal" else "full_clear"
    b.extend([obj("red_paddle",[35,333,55,434],False,vis),obj("blue_paddle",[909,333,930,434],False,vis)])
    for y1,y2 in net_parts:
        if y2>y1:b.append(obj("net",[477,y1,483,y2],False,vis,"Visible central net segment, not ball."))
    b.extend([obj("computer_score",[329,165,424,270],False,vis),obj("player_score",[560,165,609,270],False,vis)])
    if marker:b.append(obj("miss_effect",marker,False,"partial_identifiable","Red X/miss effect, not ball."))
    if status=="countdown_modal":b.append(obj("countdown_modal",[0,126,960,640],False,"overlay","Countdown covers court; no active actionable ball."))
    add("table-tennis",ctx,slot,b,status)
tennis(1,1,status="countdown_modal");tennis(1,2,status="countdown_modal");tennis(1,3,status="countdown_modal");tennis(1,4,(480,383))
tennis(2,1,(722,430));tennis(2,2,(888,462));tennis(2,3,(480,383),marker=[894,436,960,512]);tennis(2,4,(480,383))
tennis(3,1,(480,383),marker=[890,535,960,605]);tennis(3,2,(480,383));tennis(3,3,(547,364));tennis(3,4,(703,319))
tennis(4,1,(480,383));tennis(4,2,(480,383));tennis(4,3,(524,392));tennis(4,4,(687,424))
tennis(5,1,(613,435));tennis(5,2,(767,494));tennis(5,3,(920,554));tennis(5,4,(480,383),marker=[899,526,960,605])
# Road vehicle extents measured manually in exact represented-size contacts. For each lane:
# center x for full vehicles; explicit [left,right] denotes visible clipped portion.
LANES=[
 ("orange_car",52,167,225),("green_car",51,218,275),("orange_car",41,275,322),
 ("red_car",39,326,372),("red_car",42,429,476),("orange_car",53,473,533),("orange_car",54,525,585)]
def road(ctx,slot,lanes,dim=False):
    assert len(lanes)==7
    o=[]
    for lane,spec in enumerate(lanes):
        cls,h,y1,y2=LANES[lane]
        for x in spec:
            partial=isinstance(x,(tuple,list))
            if partial:x1,x2=x
            else:x1=max(0,x-h);x2=min(960,x+h+1)
            if x1==0 or x2==960:partial=True
            vis="modal_dimmed" if dim else ("partial_identifiable" if partial else "full_clear")
            actionable=cls=="orange_car" and not partial and not dim
            reason=("Countdown dims/occludes this vehicle; no action." if dim else ("Vehicle truncated by screen edge, not complete." if partial else ("Clearly visible complete orange car (visual tracking only)." if actionable else "Non-orange vehicle explicitly forbidden.")))
            o.append(obj(cls,[x1,y1,x2,y2],actionable,vis,reason))
    vis="modal_dimmed" if dim else "full_clear"
    o.append(obj("turtle_player",[486,580,528,627],False,vis,"Player turtle, not an orange car."))
    o.append(obj("finish_sign",[13,128,85,161],False,vis,"Finish sign is not an orange car."))
    if dim:o.append(modal())
    add("road-crossing",ctx,slot,o,"countdown_modal" if dim else "active")
dimlanes=[[(0,14),238,493,760],[306,662],[207,468,795],[310,670],[278,674],[236,489,767],[297,719]]
road(1,1,dimlanes,True);road(1,2,dimlanes,True);road(1,3,dimlanes,True)
road(1,4,[[(0,24),250,506,772],[297,652],[217,478,804],[307,663],[291,686],[248,501,779],[310,731]])
road(2,1,[[186,462,717,(933,960)],[130,485,878],[110,395,656,(942,960)],[171,527,901],[138,512,907],[141,459,712,(939,960)],[160,532,(900,960)]])
road(2,2,[[250,525,780],[80,435,828],[163,448,709],[130,486,861],[203,578,(933,960)],[204,523,777],[227,599]])
road(2,3,[[(0,39),310,586,842],[(0,83),387,780],[(0,6),215,499,760],[91,448,822],[267,641],[(0,47),265,584,838],[(0,16),290,662]])
road(2,4,[[(0,101),372,648,903],[(0,33),340,732],[(0,60),267,552,813],[51,408,782],[(0,21),331,705],[59,328,646,899],[(0,82),355,725]])
road(3,1,[[(0,88),303,625,902],[138,531,901],[232,480,764],[245,620],[245,595,(929,960)],[(0,84),310,581,899],[294,620,(938,960)]])
road(3,2,[[100,367,689,(914,960)],[89,482,853],[285,533,818],[205,580,(931,960)],[311,661],[97,374,644,(910,960)],[361,686]])
road(3,3,[[162,429,752],[(0,89),432,804],[(0,51),337,585,870],[165,540,(892,960)],[(0,20),375,726],[158,437,706],[(0,55),425,751]])
road(3,4,[[(0,20),224,490,812],[(0,39),384,756],[62,388,636,(881,960)],[127,501,890],[42,439,789],[(0,17),219,496,767],[67,488,815]])
road(4,1,[[(0,31),257,512,779],[293,648],[222,484,809],[302,658],[297,693],[254,508,786],[317,739]])
road(4,2,[[(0,94),320,575,841],[243,598,(940,960)],[(0,31),275,537,863],[261,618,(954,960)],[(0,29),364,759],[(0,50),317,571,849],[(0,65),383,805]])
road(4,3,[[106,382,637,903],[193,549,(891,960)],[42,328,589,915],[222,579,(914,960)],[54,428,824],[62,380,633,(858,960)],[76,448,870]])
road(4,4,[[167,443,698,(913,960)],[145,502,893],[94,379,640,(926,960)],[183,540,913],[117,491,886],[121,441,694,(919,960)],[140,511,(880,960)]])
road(5,1,[[132,454,730,(934,960)],[274,666],[87,335,620,881],[(0,36),356,730],[66,416,790],[139,409,727,(929,960)],[114,440,812]])
road(5,2,[[193,516,792],[225,618,(940,960)],[139,387,672,(893,960)],[317,691],[130,480,855],[201,471,790],[178,505,877]])
road(5,3,[[(0,39),254,577,853],[177,570,(892,960)],[191,438,723,(945,960)],[277,652],[194,545,918],[(0,36),261,532,850],[243,569,(887,960)]])
road(5,4,[[(0,102),318,640,(865,960)],[128,520,892],[243,491,776],[237,611],[260,610,(943,960)],[(0,99),325,595,(860,960)],[309,635,(953,960)]])
# Explicit visible transient miss symbols are non-target distractors; sparse fading particles
# are background hard negatives, not a reconstructed hidden object.
for id,b in {
 "mole-patrol-02-sample02":[550,365,602,413],
 "mole-patrol-02-sample04":[363,212,405,258],
 "mole-patrol-05-sample03":[546,365,601,410],
 "fruit-slicer-03-sample02":[500,580,550,631],
 "fruit-slicer-05-sample02":[500,580,550,631]
}.items():
 labels[id]["objects"].append(obj("miss_effect",b,False,"partial_identifiable","Visible red X miss marker, not an actual current target."))
def main():
    assert sha(IN)==EXPECTED_IN and sha(MAN)==EXPECTED_MAN
    i=json.loads(IN.read_text(encoding="utf8")); m=json.loads(MAN.read_text(encoding="utf8"))
    assert i["manifestSha256"]==EXPECTED_MAN
    assert len(i["frames"])==len(labels)==80 and {r["id"] for r in i["frames"]}==set(labels)
    assert i["representationSize"]==[960,675]
    out={}
    for f in i["frames"]:
        cur=f["current"];lab=labels[f["id"]]
        if cur:
            assert f["status"]=="paired" and lab["screenStatus"]!="missing_current"
            for k in ("current","previous","rule"):
                p=ROOT/f[k]["path"];assert sha(p)==f[k]["sha256"]
                with Image.open(p) as im:assert im.size==(960,675)
        else:
            assert f["status"]=="missing_current" and lab["screenStatus"]=="missing_current" and not lab["objects"]
        inst=lab["objects"]
        assert all(o["actionable"]!=o["forbidden"] for o in inst)
        assert all(o["visibility"]=="full_clear" for o in inst if o["actionable"])
        n=sum(o["actionable"] for o in inst);forbidden=sum(o["forbidden"] for o in inst)
        if lab["screenStatus"]!="active":assert not n
        out.setdefault(f["split"],[]).append({"id":f["id"],"contextId":f["contextId"],"title":f["title"],"split":f["split"],"captureStatus":f["status"],"status":lab["screenStatus"],"currentImagePath":cur["path"] if cur else None,"currentImageSha256":cur["sha256"] if cur else None,"noActionable":n==0,"actionableCount":n,"forbiddenCount":forbidden,"instances":inst})
    paths={"reference":PUB/"secondary-train-labels.json","heldout":PUB/"secondary-heldout-labels.json"}
    for split,rows in out.items():
        counts={}
        for title in sorted({r["title"] for r in rows}):
            t=[r for r in rows if r["title"]==title]
            counts[title]={"planned":len(t),"actual":sum(r["currentImageSha256"] is not None for r in t),"missing":sum(r["currentImageSha256"] is None for r in t),"actionableFrames":sum(not r["noActionable"] for r in t),"actionableInstances":sum(r["actionableCount"] for r in t),"forbiddenInstances":sum(r["forbiddenCount"] for r in t),"actualNoActionableFrames":sum(r["noActionable"] and r["currentImageSha256"] is not None for r in t),"countdownFrames":sum(r["status"]=="countdown_modal" for r in t)}
        report={"schema":"foveafinch-vision-feature01-secondary-independent-labels-v1","authorRole":"Second independent blind annotation, no primary annotations or model/strategy/results accessed; labels frozen before comparison/evaluation.","sourceManifestSHA256":EXPECTED_MAN,"modelFacingInputsSHA256":EXPECTED_IN,"representationSize":[960,675],"coordinateConvention":"Half-open XYXY represented current source pixel coordinates, visually estimated tight bounding boxes of whole target or visible part. No hidden extent reconstructed. Background outside positives is implicitly hard negative; significant visible wrong objects explicitly labeled. Full frame identity and all current/previous/rule hashes verified; every represented full current image inspected, native pixel crop overlay QC for tiny ball/fruit/moles, road vehicle lane/edge overlay QC.","scope":"Actionable = clearly visible complete requested class in active frame only; this is visual localization, not actual physical or in-game action. Partial or ambiguous objects and countdown modal not actionable, all wrong objects forbidden. Tennis ball fully visible at reset/serve center remains a visual localization target; visible net split around ball when occluded to avoid positive/forbidden overlap. No input, model, prior labels or game state.","split":split,"counts":counts,"frames":rows}
        path=paths[split];assert not path.exists()
        write(path,report);print(path.relative_to(ROOT),sha(path),path.stat().st_size,json.dumps(counts))
    assert len(out["reference"])==48 and len(out["heldout"])==32
if __name__=="__main__":main()
