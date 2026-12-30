"""Independent corpus02, initially pinned without opening held-back future truth."""
from pathlib import Path
import json,hashlib
from PIL import Image
from .data import ROOT,digest

PUBLIC=ROOT/"docs/anchor"
HASHES={
 "manifest":"33c91e3a4e0fbcb1dd31fccd8eb1cb9a3c5e01215ea5008c759c94427154ff54",
 "initial":"3325609ace69d164d2e28a688921693677ce5ef7e3404949acaea50e60698d72",
 "inputs":"33ac5477b4f1e516481802dbf24167bcb964bcd832c4859aa6552a2fe4171979",
 "preregistered":"e0858120bd5fcba7545ba9a749d10889f5402a759b19b74b60c2037b2f6c73f6",
 "labels":"6a2dbae6206d4e7d5e23961193eeabd3d524a5597e3a3e7df0ab00412575f8c1"
}
FILES={"manifest":"corpus02-manifest.json","initial":"initial-anchors02.json","inputs":"corpus02-inputs.json",
       "preregistered":"corpus02-preregistration.json","labels":"labels02.json"}

def load_bytes(kind):
    p=PUBLIC/FILES[kind]
    if digest(p)!=HASHES[kind]:raise ValueError("Frozen independent corpus02 "+kind+" hash mismatch")
    return json.loads(p.read_text(encoding="utf8"))

def public_frame_path(relative):
    if not isinstance(relative,str):raise ValueError("Frame path type")
    r=Path(relative)
    if r.is_absolute() or ".." in r.parts:raise ValueError("Frame path escaped public corpus")
    p=(ROOT/r if r.parts[0]=="docs" else PUBLIC/r).resolve()
    if (PUBLIC/"corpus02").resolve() not in p.parents or not p.is_file() or p.is_symlink():
        raise ValueError("Frame not within exact public corpus02")
    return p

def load_tracking():
    """Only initial oracle anchor and RGB manifest/index, never future labels."""
    m=load_bytes("manifest");a=load_bytes("initial");idx=load_bytes("inputs");load_bytes("preregistered")
    assert m["sourceSize"]==[1280,900] and m["representationSize"]==[960,675]
    assert m["preregistrationSha256"]==HASHES["preregistered"] and a["manifestSha256"]==HASHES["manifest"] and idx["manifestSha256"]==HASHES["manifest"]
    clips=m["clips"];initial=a["clips"];assert len(clips)==len(initial)==24
    assert [c["id"] for c in clips]==[r["id"] for r in initial] and len({c["id"] for c in clips})==24
    image_records={x["path"]:x for x in idx["images"]}
    expected={f["path"] for c in clips if c["status"]=="captured" for f in [c["rule"],*c["frames"]]}
    assert set(image_records)==expected and len(idx["images"])==len(expected)
    for c,row in zip(clips,initial):
        assert type(row["valid"]) is bool
        if c["status"]=="captured":
            assert len(c["frames"])==8 and type(c["initialGoalVersion"]) is int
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
    print("Verified independent 24 corpus02 streams, separate initial anchors, exact RGB bytes, no future-label access.",flush=True)
    return m,a

def load_score_only():
    """Only call after independent prediction SHA lock in separate process."""
    m,a=load_tracking();l=load_bytes("labels")
    assert l["frozenBeforeTrackerEvaluation"] and l["manifestSha256"]==HASHES["manifest"]
    assert [x["id"] for x in l["clips"]]==[x["id"] for x in a["clips"]]
    for x,y in zip(a["clips"],l["clips"]):
        assert x["valid"]==y["valid"] and x["initialBbox"]==y["initialBbox"] and x["initialBboxNative"]==y["initialBboxNative"]
    return m,a,l
