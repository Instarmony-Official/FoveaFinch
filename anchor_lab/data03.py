"""Independent corpus03, initially pinned without opening held-back future truth."""
from pathlib import Path
import json,hashlib
from PIL import Image
from .data import ROOT,digest

PUBLIC=ROOT/"docs/anchor"
# Independently authored hashes filled once at local freeze.
HASHES={
 'manifest':'cf7e3d27aa7efe626ebefecefad05a3edf65011e2b9a4053a2e4fbdc0ae552e5',
 'initial':'871bc0d9f688bd2ecbfbafda94b606ca2055bd0c8d4dfbf6e0497118898704f2',
 'inputs':'dc35cee2f0364d3596cfd443bebe71033d463362d45dafd7e5d902bf6784bb93',
 'preregistered':'d46ee208aceb96455c1d4c8aa112da0eac685f51333d05a846635f470ab4cac8',
 'labels':'35778c69f725bbc9000d390deac8def802c1680c90dd906f386e0420247871fd'
}
FILES={"manifest":"corpus03-manifest.json","initial":"initial-anchors03.json","inputs":"corpus03-inputs.json",
       "preregistered":"corpus03-preregistration.json","labels":"labels03.json"}

def load_bytes(kind):
    p=PUBLIC/FILES[kind]
    if digest(p)!=HASHES[kind]:raise ValueError("Frozen independent corpus03 "+kind+" hash mismatch")
    return json.loads(p.read_text(encoding="utf8"))

def public_frame_path(relative):
    if not isinstance(relative,str):raise ValueError("Frame path type")
    r=Path(relative)
    if r.is_absolute() or ".." in r.parts:raise ValueError("Frame path escaped public corpus")
    p=(ROOT/r if r.parts[0]=="docs" else PUBLIC/r).resolve()
    if (PUBLIC/"corpus03").resolve() not in p.parents or not p.is_file() or p.is_symlink():
        raise ValueError("Frame not within exact public corpus03")
    return p

def load_tracking():
    """Only initial oracle anchor and RGB manifest/index, never future labels."""
    m=load_bytes("manifest");a=load_bytes("initial");idx=load_bytes("inputs");load_bytes("preregistered")
    assert m["sourceSize"]==[1280,900] and m["representationSize"]==[960,675]
    assert m["preregistrationSha256"]==HASHES["preregistered"] and a["manifestSha256"]==HASHES["manifest"] and idx["manifestSha256"]==HASHES["manifest"]
    clips=m["clips"];initial=a["clips"];assert len(clips)==len(initial)>=24
    assert [c["id"] for c in clips]==[r["id"] for r in initial] and len({c["id"] for c in clips})==len(clips)
    image_records={x["path"]:x for x in idx["images"]}
    expected={f["path"] for c in clips if c["status"]=="captured" for f in [c["rule"],*c["frames"]]}
    assert set(image_records)==expected and len(idx["images"])==len(expected)
    for c,row in zip(clips,initial):
        assert type(row["valid"]) is bool
        assert c["leaseMode"]==row["leaseMode"] and row["leaseMode"] in ("same_instance","class_any")
        assert row["authorizationPhrase"] and row["targetDescription"]
        if c["status"]=="captured":
            assert 8<=len(c["frames"])<=10 and type(c["initialGoalVersion"]) is int
            assert row["initialBbox"] is not None or not row["valid"]
            if row["valid"]:assert all(abs(x*.75-y)<=1 for x,y in zip(row["initialBboxNative"],row["initialBbox"]))
            for f in [c["rule"],*c["frames"]]:
                p=public_frame_path(f["path"])
                assert digest(p)==f["sha256"]==image_records[f["path"]]["sha256"]
                assert f["sourceSha256"]==image_records[f["path"]]["sourceSha256"]
                with Image.open(p) as im:assert im.format=="JPEG" and im.size==(960,675) and im.mode=="RGB"
                assert f["captureStartMonotonicNs"]<=f["observationMonotonicNs"]<=f["captureEndMonotonicNs"]
            last=-1
            for i,f in enumerate(c["frames"]):
                assert f["index"]==i and f["observationMonotonicNs"]>last
                last=f["observationMonotonicNs"]
                assert type(f["goalVersion"]) is int and type(f["goalAuthorized"]) is bool
                revoked=c["revokeIndex"] is not None and i>=c["revokeIndex"]
                assert f["goalAuthorized"]==(not revoked)
                assert f["goalVersion"]==(c["revokedGoalVersion"] if revoked else c["initialGoalVersion"])
    print("Verified independent corpus03 streams, separate initial anchors, exact RGB bytes, no future-label access.",flush=True)
    return m,a

def load_score_only():
    """Only call after independent prediction SHA lock in separate process."""
    m,a=load_tracking();l=load_bytes("labels")
    assert l["frozenBeforeTrackerEvaluation"] and l["manifestSha256"]==HASHES["manifest"]
    assert [x["id"] for x in l["clips"]]==[x["id"] for x in a["clips"]]
    for x,y in zip(a["clips"],l["clips"]):
        assert x["valid"]==y["valid"] and x["initialBbox"]==y["initialBbox"] and x["initialBboxNative"]==y["initialBboxNative"]
        assert x["leaseMode"]==y.get("leaseMode",x["leaseMode"])
    return m,a,l
