"""Pinned prospective RGB evidence. Tracking loader never opens future labels."""
from pathlib import Path
import json,hashlib
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/"docs/anchor"
# Filled with exact independently frozen artifact hashes before formal run.
HASHES={
 "manifest":"4ae9d0191eab3e7c1029a1952faf32a8f2e08f378c0704c02a8c705b7bbe28ce",
 "initial":"243d4746f110cf49f16a1cf3325ca43f02fcf53ec6a1f98c52b1eb9db88664ab",
 "inputs":"23bce008b1fb916390603d2a876c43d8131c2fb3288194fa0acb93fd30dd4756",
 "preregistered":"05bb3929f13c1776ed022b6c03c5e3b08648967bac90d9ae0b302a220880edac",
 "labels":"7b12b8544bf922765cd4d1a8bd943a643a1a932452857a013e6f806d5e2980cd",
}
FILES={"manifest":"corpus01-manifest.json","initial":"initial-anchors01.json","inputs":"corpus01-inputs.json",
       "preregistered":"corpus01-preregistration.json","labels":"labels01.json"}

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load_bytes(kind):
    p=PUBLIC/FILES[kind]
    if not isinstance(HASHES[kind],str) or digest(p)!=HASHES[kind]:
        raise ValueError("Independent frozen "+kind+" hash mismatch")
    return json.loads(p.read_text(encoding="utf-8"))

def public_frame_path(relative):
    if not isinstance(relative,str):raise ValueError("Frame path type")
    r=Path(relative)
    if r.is_absolute() or ".." in r.parts:raise ValueError("Frame path escaped public dataset")
    p=(ROOT/r if r.parts[0]=="docs" else PUBLIC/r).resolve()
    if (PUBLIC/"corpus01").resolve() not in p.parents or not p.is_file() or p.is_symlink():
        raise ValueError("Frame not within exact public corpus")
    return p

def load_tracking():
    """Returns *only* manifest and separate initial anchors. No future labels."""
    m=load_bytes("manifest");a=load_bytes("initial");idx=load_bytes("inputs");load_bytes("preregistered")
    assert m["sourceSize"]==[1280,900] and m["representationSize"]==[960,675]
    assert m["preregistrationSha256"]==HASHES["preregistered"] and a["manifestSha256"]==HASHES["manifest"]
    clips=m["clips"];initial=a["clips"]
    image_records={x["path"]:x for x in idx["images"]}
    expected_paths={f["path"] for c in clips if c["status"]=="captured" for f in [c["rule"],*c["frames"]]}
    assert set(image_records)==expected_paths and len(image_records)==len(idx["images"])
    assert len(clips)>=24 and [x["id"] for x in clips]==[x["id"] for x in initial] and len(set(x["id"] for x in clips))==len(clips)
    for clip,row in zip(clips,initial):
        assert clip["id"]==row["id"] and type(row["valid"]) is bool
        frames=clip["frames"]
        if clip["status"]=="captured":
            assert len(frames)>=7 and type(clip["initialGoalVersion"]) is int
            assert row.get("initialBbox") is not None or not row["valid"]
            if row["valid"]:
                assert all(abs(x*.75-y)<=1 for x,y in zip(row["initialBboxNative"],row["initialBbox"]))
            for f in [clip["rule"],*frames]:
                p=public_frame_path(f["path"])
                assert f["sha256"]==digest(p) and f["sha256"]==image_records[f["path"]]["sha256"]
                assert f["sourceSha256"]==image_records[f["path"]]["sourceSha256"]
                with Image.open(p) as im:assert im.format=="JPEG" and im.size==(960,675) and im.mode=="RGB"
                assert type(f["captureStartMonotonicNs"]) is int and type(f["captureEndMonotonicNs"]) is int
                assert f["captureStartMonotonicNs"]<=f["observationMonotonicNs"]<=f["captureEndMonotonicNs"]
            previous=-1
            for i,f in enumerate(frames):
                assert f["index"]==i and f["observationMonotonicNs"]>previous
                previous=f["observationMonotonicNs"]
                assert type(f["goalVersion"]) is int and type(f["goalAuthorized"]) is bool
                revoked=clip["revokeIndex"] is not None and i>=clip["revokeIndex"]
                assert f["goalAuthorized"]==(not revoked)
                assert f["goalVersion"]==(clip["revokedGoalVersion"] if revoked else clip["initialGoalVersion"])
    print("Verified independent manifest, initial-only anchors and all real RGB input hashes; no future-label access",flush=True)
    return m,a

def load_score_only():
    """Separate scoring process after predictions are locked."""
    m,a=load_tracking();l=load_bytes("labels")
    assert l["frozenBeforeTrackerEvaluation"] and l["manifestSha256"]==HASHES["manifest"]
    assert [x["id"] for x in l["clips"]]==[x["id"] for x in a["clips"]]
    for ci,li in zip(a["clips"],l["clips"]):
        assert ci["valid"]==li["valid"] and ci["initialBbox"]==li["initialBbox"]
        assert ci["initialBboxNative"]==li["initialBboxNative"]
    return m,a,l
