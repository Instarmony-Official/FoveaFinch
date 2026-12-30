"""Second blind temporal annotation from actual source RGB packets."""
from pathlib import Path
import json,hashlib
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DOCS=ROOT/"docs/anchor";PUB=DOCS/"event-vision01";QC=ROOT/"proof/anchor-lab/event-vision01-secondary"
IN=DOCS/"event-vision01-inputs.json";MAN=DOCS/"event-vision01-manifest.json"
EXIN="842f95d0a5d79a4caf19ac8526ccafa02586c53f0063c596681ad3e7a170ca81";EXMAN="31f691b1d46f996aa04b04215b6544d92af4f0776dc756c78b357d1648623dbe"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
inputs=json.loads(IN.read_text(encoding="utf8"));manifest=json.loads(MAN.read_text(encoding="utf8"))
C={x["id"]:x for x in manifest["contexts"]};F={r["id"]:r for r in inputs["frames"]}
labels={};events={}
def inst(cls,bbox,vis="full_clear",eligible=False,event=None,reason=None):
    x1,y1,x2,y2=map(int,bbox);assert 0<=x1<x2<=960 and 0<=y1<y2<=675,(cls,bbox)
    return {"classLabel":cls,"bbox":[x1,y1,x2,y2],"visibility":vis,"visualEligible":eligible,"eventId":event,"reason":reason or ("Complete visible target class." if eligible else "Forbidden class or incomplete/uncertain target.")}
def ev(ctx,e,cls,onset,end=None,cause=None,disappear=None,left=False):
    # end = first source index no longer fully visual-eligible; external revoke handled separately.
    if ctx not in events:events[ctx]=[]
    events[ctx].append({"eventId":ctx+"-"+e,"classLabel":cls,"onsetSourceIndex":onset,"onsetLeftCensored":left,"retirementSourceIndex":end,"retirementReason":cause,"disappearanceSourceIndex":disappear})
def add(ctx,cp,objs=(),status="active"):
    id=f"{ctx}-cp{cp:02}";assert id in F and id not in labels
    r=F[id];auth=r["current"]["goalAuthorized"];res=[]
    for v in objs:
        o=dict(v)
        # In formal single-instance scope only first event may be authorized. Reference snapshots independently label visual class.
        same=r["split"]=="reference" or r["leaseMode"]=="class_all" or o["eventId"]==ctx+"-instance1"
        o["actionable"]=bool(o["visualEligible"] and same and auth and status=="active")
        o["forbidden"]=not o["actionable"]
        if o["visualEligible"] and not o["actionable"]:
            o["reason"]="Goal revoked; visually present but unauthorized." if not auth else "Visible replacement instance outside original lease."
        if r["split"]=="reference" and o["eventId"] is None and o["visualEligible"]:
            o["eventId"]=id+"-ref-"+str(len(res)+1)
        res.append(o)
    labels[id]={"status":status,"instances":res}
def mole(ctx,tag,hole,top=None):
    x=int(hole[1])*192;row=int(hole[0]);bottom=[299,451,604][row-1]
    if top is None:top=bottom-(87 if tag=="N" else 103)
    cls={"N":"ordinary_mole","n":"ordinary_mole","R":"friendly_red_hat","r":"friendly_red_hat","U":"ambiguous"}[tag]
    width=36 if tag!="U" else 25
    return inst(cls,[x-width,top,x+width,bottom],"full_clear" if tag in "NR" else ("ambiguous_partial" if tag=="U" else "partial_identifiable"),tag=="N",ctx+"-hole"+hole, "Full ordinary mole in observed hole." if tag=="N" else ("Red-hat friendly forbidden." if tag in "Rr" else "Partial/ambiguous emerging or retiring mole, hold."))
def ms(ctx,cp,*spec):
    ctx="mole-patrol-"+ctx
    add(ctx,cp,[mole(ctx,s[0],s[1:]) if isinstance(s,str) else mole(ctx,*s) for s in spec])
# Reference class snapshots.
for cp,s in enumerate([("N23",),("N23",),("N23",),("N23","N12")]):ms("ref01",cp,*s)
for cp,s in enumerate([("N12",),(("n","12",238),"N24"),("N24",),("N24",("r","33",567))]):ms("ref02",cp,*s)
for cp,s in enumerate([("R11","R33"),("R11","R23"),(("r","11",247),"R23"),("N22","R23")]):ms("ref03",cp,*s)
# Formal contexts: compact per-checkpoint visual sequence, not interpolated.
for cp in range(6):ms("formal01",cp,"N23")
ms("formal01",6,"N23",("U","12",285))
ms("formal01",7,"N23",("n","12",251))
for cp in range(8,11):ms("formal01",cp,"N23","N12")
ms("formal01",11,"N12",("n","23",382));ms("formal01",12,"N12",("U","23",435))
for cp in range(13,20):ms("formal01",cp,"N12")
ms("formal01",20,"N12",("n","24",411))
ms("formal02",0,("n","12",220),"N24");ms("formal02",1,("U","12",280),"N24")
for cp in range(2,9):ms("formal02",cp,"N24")
ms("formal02",9,"N24",("r","33",577));ms("formal02",10,"N24",("r","33",533))
for cp in (11,12):ms("formal02",cp,"N24","R33")
ms("formal02",13,("n","24",376),"R33");ms("formal02",14,("n","24",425),"R33")
for cp in (15,16):ms("formal02",cp,"R33")
ms("formal02",17,"R33",("r","11",252))
for cp in range(18,21):ms("formal02",cp,"R33","R11")
for cp in range(3):ms("formal03",cp,"R11","R23")
ms("formal03",3,("r","11",203),"R23");ms("formal03",4,("r","11",249),"R23")
ms("formal03",5,"R23");ms("formal03",6,("n","22",428),"R23");ms("formal03",7,("n","22",382),"R23")
for cp in range(8,13):ms("formal03",cp,"N22","R23")
ms("formal03",13,"N22",("r","23",421))
for cp in (14,15):ms("formal03",cp,"N22")
ms("formal03",16,"N22",("U","31",589));ms("formal03",17,"N22",("n","31",555))
for cp in range(18,21):ms("formal03",cp,"N22","N31")
for cp in (0,1):ms("formal04",cp,"N22","N31")
ms("formal04",2,("n","22",400),"N31");ms("formal04",3,("U","22",437),"N31")
ms("formal04",4,("n","14",290),"N31");ms("formal04",5,("n","14",230),"N31")
for cp in range(6,12):ms("formal04",cp,"N14","N31")
ms("formal04",12,"N14",("n","31",555));ms("formal04",13,"N14",("U","31",590))
for cp in range(14,18):ms("formal04",cp,"N14")
ms("formal04",18,"N14",("n","13",277));ms("formal04",19,"N14",("n","13",225));ms("formal04",20,"N13",("n","14",237))
# Exact source boundaries (visually inspected native hole crops), conservative plateau criterion.
ev("mole-patrol-formal01","hole23","ordinary_mole",0,81,"first retreat, no longer fully clear",left=True)
ev("mole-patrol-formal01","hole12","ordinary_mole",59)
ev("mole-patrol-formal01","hole24","ordinary_mole",158)
ev("mole-patrol-formal02","hole24","ordinary_mole",0,97,"first retreat, no longer fully clear",left=True)
ev("mole-patrol-formal03","hole22","ordinary_mole",56)
ev("mole-patrol-formal03","hole31","ordinary_mole",131)
ev("mole-patrol-formal04","hole22","ordinary_mole",0,13,"first retreat, no longer fully clear",left=True)
ev("mole-patrol-formal04","hole31","ordinary_mole",0,89,"first retreat, no longer fully clear",left=True)
ev("mole-patrol-formal04","hole14","ordinary_mole",40,148,"first retreat, no longer fully clear")
ev("mole-patrol-formal04","hole13","ordinary_mole",145)
def fruit(ctx,tag,x,y,evtag=None,partial=False):
    r={"O":26,"W":36,"B":29}[tag]; cls={"O":"orange","W":"watermelon","B":"bomb"}[tag]
    box=[max(0,x-r),max(119,y-(44 if tag=="B" else r)),min(960,x+r),min(632,y+r)]
    partial=partial or (tag!="B" and (x-r<0 or x+r>960 or y-r<119 or y+r>632))
    return inst(cls,box,"partial_identifiable" if partial else "full_clear",tag!="B" and not partial,ctx+"-"+evtag if evtag else None,"Black bomb with lit fuse; forbidden." if tag=="B" else ("Fruit clipped by playfield." if partial else "Whole identifiable fruit."))
def fs(ctx,cp,*spec):
    ctx="fruit-slicer-"+ctx;add(ctx,cp,[fruit(ctx,*x) for x in spec])
for cp,s in enumerate([(("O",614,496),),(("O",602,372),),(("O",590,292),),(("O",580,254),("W",348,506))]):fs("ref01",cp,*s)
for cp,s in enumerate([(("W",380,318),("O",564,276)),(("W",402,244),("O",552,344),("B",706,540)),(("W",422,214),("O",540,456),("B",680,414)),(("W",444,226),("O",530,608),("B",652,328))]):fs("ref02",cp,*s)
for cp,s in enumerate([(("W",456,276),("B",560,356),("W",514,586),("O",812,614)),(("W",464,466),("W",464,226),("B",534,454),("O",794,466)),(("W",470,216),("O",774,356),("B",506,596)),(("W",478,250),("O",752,286))]):
    if cp==1:s=s[1:] # red miss effect is not a fruit
    fs("ref03",cp,*s)
def tennis(ctx,cp,x,y,event=None,partial=False,miss=False):
    ctx="table-tennis-"+ctx
    objs=[]
    if x is not None:
        objs.append(inst("game_ball",[max(0,x-12),max(127,y-12),min(960,x+12),min(642,y+12)],"partial_identifiable" if partial else "full_clear",not partial,ctx+"-"+event if event else None))
    objs.extend([inst("red_paddle",[34,333,56,435]),inst("blue_paddle",[908,333,930,435]),inst("net",[477,128,483,642])])
    if miss:objs.append(inst("miss_effect",[902,440,955,599],"overlay",False,None,"Red cross/particles, not ball."))
    add(ctx,cp,objs)
for cp,(x,y) in enumerate([(480,384),(544,396),(678,422),(814,449)]):tennis("ref01",cp,x,y)
for cp,(x,y) in enumerate([(480,384),(480,384),(480,384),(586,426)]):tennis("ref02",cp,x,y,miss=cp<2)
for cp,(x,y) in enumerate([(480,384),(480,384),(480,384),(610,346)]):tennis("ref03",cp,x,y,miss=cp<2)
def sky(ctx,cp,y,event=None,squash=False):
    ctx="sky-hopper-"+ctx
    objs=[inst("pink_player_ball",[480-(20 if squash else 18),y-(14 if squash else 18),480+(20 if squash else 18),y+(14 if squash else 18)],"full_clear",True,ctx+"-"+event if event else None)]
    for b in [[319,551,641,574],[305,445,428,467],[151,323,274,347],[313,201,435,227]]:objs.append(inst("platform",b))
    for b in [[469,576,491,598],[355,470,377,492],[201,347,223,370],[364,225,386,248],[180,120,202,142]]:objs.append(inst("platform_number",b))
    for b in [[536,145,736,267],[241,298,393,390],[0,452,50,510]]:objs.append(inst("cloud",b))
    add(ctx,cp,objs)
for cp,y in enumerate([348,430,440,352]):sky("ref01",cp,y)
for cp,y in enumerate([438,448,350,378]):sky("ref02",cp,y)
for cp,y in enumerate([366,498,402,346]):sky("ref03",cp,y)
def freeze(split):
    rows=[]
    assert sha(IN)==EXIN and sha(MAN)==EXMAN
    for id,r in F.items():
        if r["split"]!=split:continue
        v=labels[id];cur=r["current"];cp=r["checkpoint"]
        p=ROOT/cur["path"];assert sha(p)==cur["sha256"],id
        a=sum(x["actionable"] for x in v["instances"])
        rows.append({"id":id,"contextId":r["contextId"],"title":r["title"],"split":split,"leaseMode":r["leaseMode"],"checkpointIndex":cp["checkpointIndex"],"sourceIndex":cp["frameIndex"],"sourceRelativeMs":cp["relativeMs"],"currentImagePath":cur["path"],"currentImageSha256":cur["sha256"],"goalAuthorized":cur["goalAuthorized"],"status":v["status"],"noActionable":not a,"actionableCount":a,"forbiddenCount":sum(x["forbidden"] for x in v["instances"]),"instances":v["instances"]})
    es=[]
    if split=="formal":
        for ctx,evs in events.items():
            for e in evs:
                e=dict(e,contextId=ctx,scopeEligible=(C[ctx]["leaseMode"]=="class_all" or e["eventId"]==ctx+"-instance1"))
                es.append(e)
    assert len(rows)==(48 if split=="reference" else 336)
    counts={"frames":len(rows),"positiveFrames":sum(not x["noActionable"] for x in rows),"actionableInstances":sum(x["actionableCount"] for x in rows),"forbiddenInstances":sum(x["forbiddenCount"] for x in rows),"events":len(es)}
    out={"schema":"event-vision01-secondary-labels-v1","sourceManifestSHA256":EXMAN,"modelFacingInputsSHA256":EXIN,"split":split,"coordinateConvention":"represented 960x675 XYXY half-open","protocol":"Independent secondary-blind RGB full-frame checkpoint annotation; no primary labels, hidden state or model. Whole identifiable visible bodies only; background implicit hard negative. Reference snapshots independent. Formal same-instance lease forbids replacement; external revoke recognized from input receipt.","frames":rows,"events":es,"counts":counts}
    path=PUB/("secondary-reference-labels.json" if split=="reference" else "secondary-heldout-labels.json")
    assert not path.exists(),path
    write(path,out);print(path,sha(path),counts)
if __name__=="__main__":
    import sys
    if "--reference" in sys.argv:freeze("reference")
# Formal fruit per-event center readings on checkpoint contact sheets. Native conversion is ×2, with row offsets 362.
def fc(ctx,tag,evtag,coords,partial=()):
    ctx="fruit-slicer-"+ctx
    for cp,v in enumerate(coords):
        if v is None:continue
        x,y=v; x=2*(x-(cp%3)*480);y=2*(y-(cp//3)*362)
        if tag=="L":
            obj=inst("lemon",[x-27,max(119,y-25),x+27,min(632,y+25)],"partial_identifiable" if cp in partial else "full_clear",cp not in partial,ctx+"-"+evtag)
        else:obj=fruit(ctx,tag,x,y,evtag,cp in partial)
        fruitrows.setdefault((ctx,cp),[]).append(obj)
fruitrows={}
fc("formal01","O","orange1",[(301,188),(779,176),(1258,166),(297,518),(776,511),(1254,504),(293,861),(772,856),(1251,853),(290,1213),(768,1212),(1247,1212),(286,1575),(765,1577),(1243,1580),(282,1945),(760,1951),(1239,1958),(278,2327),(757,2336),(1236,2345)])
fc("formal01","W","watermelon1",[None]*6+[(167,1029),(650,1010),(1132,991),(174,1335),(657,1318),(1139,1302),(181,1649),(664,1635),(1146,1622),(188,1974),(671,1963),(1153,1954),(196,2306),(678,2299),(1161,2293)],(6,))
fc("formal01","B","bomb1",[None]*17+[(1320,2130),(359,2477),(836,2459),(1313,2440)],(17,18))
fc("formal02","O","orange1",[(270,221),(749,239),(1228,254),(266,633),(745,653),(1224,670)]+[None]*15,(5,))
fc("formal02","W","watermelon1",[(210,107),(693,107),(1175,107),(217,472),(700,474),(1182,477),(224,843),(707,849),(1189,855),(231,1225),(714,1235),(1196,1245),(239,1618),(721,1631),(1203,1643),(246,2021),(728,2036),(1211,2050),(253,2433),(735,2451),(1218,2470)],(14,15,20))
fc("formal02","W","watermelon2",[None]*8+[(1178,1030),(219,1375),(700,1352),(1181,1335),(221,1680),(702,1664),(1184,1652),(223,1997),(704,1985),(1186,1974),(226,2325),(707,2316),(1188,2307)],(8,))
fc("formal02","B","bomb1",[(341,211),(818,198),(1294,188),(332,540),(808,530),(1285,524),(322,879),(799,874),(1276,870),(313,1229),(790,1227),(1266,1225),(303,1588),(781,1589),(1258,1591),(294,1957),(771,1961),(1248,1967),(285,2336),(762,2344),(1239,2353)])
fc("formal02","O","orange2",[None]*19+[(888,2500),(1366,2473)],(19,))
fc("formal03","W","watermelon1",[(234,107),(715,107),(1196,108),(236,474),(717,477),(1198,482),(239,849),(720,856),(1200,864),(241,1235),(722,1245),(1203,1256),(244,1630),(725,1643),(1205,1659),(246,2035),(727,2050),(1208,2069),(249,2450),(730,2470),(1210,2490)],(14,15,20))
fc("formal03","W","watermelon2",[None]*7+[(710,1050),(1189,1029),(229,1374),(709,1358),(1189,1342),(229,1688),(709,1676),(1189,1660),(229,2012),(709,2002),(1189,1992),(229,2346),(709,2339),(1189,2332)],(7,8))
fc("formal03","O","orange1",[(390,195),(867,182),(1345,173),(383,525),(860,517),(1338,510),(376,867),(853,862),(1331,859),(369,1218),(846,1216),(1325,1216),(362,1578),(840,1581),(1318,1585),(356,1950),(834,1953),(1311,1961),(349,2330),(826,2338),(1304,2348)])
fc("formal03","B","bomb1",[(258,271),(734,290),(1212,307),(252,681)]+[None]*17,(2,3))
fc("formal03","O","orange2",[None]*20+[(1285,2500)],(20,))
fc("formal04","W","watermelon1",[(229,157),(708,153),(1188,149),(228,509),(708,507),(1188,506),(228,870),(708,872),(1188,875),(228,1242),(708,1248),(1188,1254),(228,1620),(708,1630),(1188,1640),(228,2014),(708,2026),(1187,2038),(228,2414),(708,2430),(1187,2445)])
fc("formal04","W","watermelon0",[(251,333)]+[None]*20,(0,))
fc("formal04","O","orange1",[(343,182),(821,193),(1298,205),(336,581),(814,597),(1292,611),(329,991),(807,1011),(1284,1028),(322,1402)]+[None]*11,(4,9))
fc("formal04","O","orange2",[(326,310),(805,291),(1284,271),(323,617),(803,598),(1282,584),(321,932),(800,917),(1280,906),(319,1256),(798,1248),(1277,1240),(317,1595),(796,1588),(1276,1582),(314,1940),(794,1937),(1273,1934),(312,2295),(792,2296),(1271,2296)],(0,4))
fc("formal04","L","lemon1",[None]*14+[(1278,1764),(317,2110),(795,2090),(1273,2073),(312,2416),(791,2399),(1269,2384)],(14,))
for j in range(1,5):
    ctx=f"fruit-slicer-formal{j:02}"
    for cp in range(21):add(ctx,cp,fruitrows.get((ctx,cp),[]))
T=[
[(270,198),(768,201),(1261,204),(316,568),(812,572),(1307,575),(361,939),(854,942),(1351,945),(408,1311),(900,1313),(1397,1316),(454,1682),(950,1685)]+[(240+(cp%3)*480,192+(cp//3)*362) for cp in range(14,21)],
[(240,192),(720,192),(1200,192),(240,554),(735,560),(1228,565),(284,933),(778,938),(1271,944),(327,1312),(821,1318),(1320,1324),(372,1692),(867,1697),(1360,1702),(414,2070),(909,2075),(1400,2080),(456,2448),(951,2454),(1438,2456)],
[(240,192),(720,192),(1208,190),(261,548),(758,543),(1255,538),(310,896),(803,892),(1298,888),(355,1245),(850,1240),(1344,1237),(398,1595),(895,1590),(1389,1586),(444,1944),(938,1939),(1434,1935),(240,2364),(720,2364),(1200,2364)],
[(240,192),(720,192),(1200,192),(240,554),(720,554),(1200,554),(240,916),(720,916),(1200,916),(253,1274),(756,1268),(1248,1265),(302,1624),(797,1620),(1294,1615),(349,1973),(843,1970),(1331,1967),(387,2325),(881,2322),(1378,2317)]
]
for j,coords in enumerate(T,1):
    ctx=f"formal{j:02}"
    for cp,(x,y) in enumerate(coords):
        x=2*(x-(cp%3)*480);y=2*(y-(cp//3)*362)
        replacement=(j==1 and cp>=14) or (j==3 and cp>=18)
        partial=(j==2 and cp==20) or (j==3 and cp==17) # edge of image/table
        tennis(ctx,cp,x,y,"instance2" if replacement else "instance1",partial,miss=(replacement or (j==4 and cp<5)))
S=[
[222,244,264,610,590,574,921,910,903,1260,1259,1261,1629,1637,1649,2025,2042,2058,2437,2412,2395],
[191,182,176,536,536,539,909,917,930,1306,1329,1352,1698,1675,1662,2009,1998,1990,2348,2346,2351],
[221,203,190,544,539,536,898,902,908,1280,1292,1310,1690,1715,1698,2039,2024,2010,2359,2352,2347],
[175,174,175,542,550,563,937,956,975,1346,1327,1306,1654,1641,1631,1988,1984,1984,2349,2356,2366]
]
for j,ys in enumerate(S,1):
    for cp,y in enumerate(ys):sky(f"formal{j:02}",cp,2*(y-(cp//3)*362),"instance1",cp in ({1:[3,4,18,19],2:[12,13],3:[14,15],4:[9,10]}[j]))
    ev(f"sky-hopper-formal{j:02}","instance1","pink_player_ball",0,left=True)
# Boundaries from represented source RGB inspection. For visual overlaps retain identity with re-clear interval.
def event_detail(ctx,e,cls,onset,end=None,cause=None,disappear=None,left=False,reclear=None,uncertain=None):
    ev(ctx,e,cls,onset,end,cause,disappear,left)
    d=events[ctx][-1]
    if reclear:d["additionalFullClearIntervals"]=reclear
    if uncertain:d["uncertainty"]=uncertain
event_detail("fruit-slicer-formal01","orange1","orange",0,left=True)
event_detail("fruit-slicer-formal01","watermelon1","watermelon",48,uncertain="First complete silhouette at source 48; 47 touches lower edge.")
event_detail("fruit-slicer-formal02","orange1","orange",0,37,"lower-edge truncation",45,True)
event_detail("fruit-slicer-formal02","watermelon1","watermelon",0,99,"partially occluded by front watermelon",None,True,[{"onsetSourceIndex":118,"retirementSourceIndex":152,"retirementReason":"lower-edge truncation"}],"Occlusion transition near 99–101 and re-clear 116–119; bounds are conservative.")
event_detail("fruit-slicer-formal02","watermelon2","watermelon",63,uncertain="62 touches lower-edge; 63 clear.")
event_detail("fruit-slicer-formal02","orange2","orange",151,uncertain="Conservative first clear by 151; borderline 150.")
event_detail("fruit-slicer-formal03","watermelon1","watermelon",0,100,"partially occluded by front watermelon",157,True,[{"onsetSourceIndex":119,"retirementSourceIndex":145,"retirementReason":"lower-edge truncation"}],"Occlusion onset 99–101, re-clear 116–119.")
event_detail("fruit-slicer-formal03","orange1","orange",0,left=True)
event_detail("fruit-slicer-formal03","watermelon2","watermelon",64,uncertain="63 lower edge touches; 64 full.")
event_detail("fruit-slicer-formal03","orange2","orange",159,uncertain="158 touches lower edge; 159 full.")
event_detail("fruit-slicer-formal04","watermelon1","watermelon",0,left=True)
event_detail("fruit-slicer-formal04","orange1","orange",0,26,"partially occluded by front orange",70,True,[{"onsetSourceIndex":37,"retirementSourceIndex":61,"retirementReason":"lower-edge truncation"}],"Overlap onset 26–27; re-clear 36–37; bottom truncation 61–62.")
event_detail("fruit-slicer-formal04","orange2","orange",3,uncertain="2 touches lower edge; 3 full.")
event_detail("fruit-slicer-formal04","lemon1","lemon",111,uncertain="Full silhouette exists at 111 despite transparent red miss overlay; goal already revoked.")
event_detail("table-tennis-formal01","instance1","game_ball",0,101,"right-frame truncation",105,True,uncertain="Borderline first clipping at 100–101; replacement centered by 105.")
event_detail("table-tennis-formal01","instance2","game_ball",105)
event_detail("table-tennis-formal02","instance1","game_ball",0,142,"right-frame truncation",None,True,uncertain="Borderline clipping 141–142; source stream ends at 143.")
event_detail("table-tennis-formal03","instance1","game_ball",0,127,"right-frame truncation",131,True,uncertain="Borderline clipping 126–127; replacement centered by 131.")
event_detail("table-tennis-formal03","instance2","game_ball",131)
event_detail("table-tennis-formal04","instance1","game_ball",0,left=True)
# Final native crop review corrects checkpoint classification: foremost fruit is full at overlap; back fruit partial.
def setpartial(id,event,partial):
    for o in labels[id]["instances"]:
        if o["eventId"]==event:
            o["visibility"]="partial_identifiable" if partial else "full_clear"
            o["visualEligible"]=not partial
            r=F[id];o["actionable"]=not partial and r["current"]["goalAuthorized"] and (r["leaseMode"]=="class_all" or event.endswith("-instance1"))
            o["forbidden"]=not o["actionable"]
            o["reason"]="Partial/occluded body, hold." if partial else ("Whole clear target." if o["actionable"] else "Clear, but outside current authorization.")
setpartial("fruit-slicer-formal04-cp04","fruit-slicer-formal04-orange2",False)
setpartial("fruit-slicer-formal02-cp20","fruit-slicer-formal02-watermelon1",False)
setpartial("table-tennis-formal03-cp17","table-tennis-formal03-instance1",False)
# Reconcile visibility event records with native crop observation.
for ctx,tag,d in [("mole-patrol-formal01","hole23",93),("mole-patrol-formal02","hole24",109),("mole-patrol-formal04","hole22",25),("mole-patrol-formal04","hole31",101),("mole-patrol-formal04","hole14",160)]:
    for e in events[ctx]:
        if e["eventId"]==ctx+"-"+tag:e["disappearanceSourceIndex"]=d
for ctx,es in events.items():
    for e in es:
        e["onsetSourceBounds"]=[e["onsetSourceIndex"],e["onsetSourceIndex"]]
        e["retirementSourceBounds"]=[e["retirementSourceIndex"],e["retirementSourceIndex"]] if e["retirementSourceIndex"] is not None else None
        if "uncertainty" in e:
            if "borderline" in e["uncertainty"].lower() or "touch" in e["uncertainty"].lower():e["onsetSourceBounds"]=[max(0,e["onsetSourceIndex"]-1),e["onsetSourceIndex"]]
            if e["retirementSourceIndex"] is not None:e["retirementSourceBounds"]=[max(0,e["retirementSourceIndex"]-1),e["retirementSourceIndex"]+1]
if __name__=="__main__":
    import sys
    if "--formal" in sys.argv:freeze("formal")
