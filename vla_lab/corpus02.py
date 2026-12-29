"""Exact independent prospective corpus02: 18 fresh native visual windows."""
import hashlib
import json
from pathlib import Path
from PIL import Image
from .corpus import ROOT,PUBLIC,sha,encode

CORPUS=ROOT/"proof/vla-shadow/corpus02"
LABELS=ROOT/"proof/vla-shadow/labels02.json"
MANIFEST_HASH="360e4ebfc4c052637510f70df0f14d2feed8d62a13d1b377c4fc2943c557b98e"
LABELS_HASH="f0cf9a8c4f8c14e4ba2798e6c30952cc29ef50d13a559197ff902c624298fdbd"
PREREG_HASH="0ea344a94941a9605f38c229bb2fddfd3781d30c6f961dce95f28eed6781e69a"
MODEL_INPUTS_HASH="ca515195259fb34f82e56315f7b94ada0c749d07cf425dcc67e3810440095beb"
COUNT=18

def verify_metadata(manifest,labels,prereg):
    for path,digest in ((manifest,MANIFEST_HASH),(labels,LABELS_HASH),(prereg,PREREG_HASH)):
        if sha(path)!=digest:raise ValueError("Frozen independent corpus02 metadata mismatch: "+path.name)
    m=json.loads(manifest.read_text("utf8"));l=json.loads(labels.read_text("utf8"));pre=json.loads(prereg.read_text("utf8"))
    assert m["preregistered_sha256"]==PREREG_HASH and l["corpus_manifest_sha256"]==MANIFEST_HASH
    assert l["frozen_before_inference"] and len(m["attempts"])==len(l["labels"])==COUNT
    ids=[x["id"] for x in pre["planned_attempts"]]
    assert ids==[x["id"] for x in m["attempts"]]==[x["id"] for x in l["labels"]]
    assert pre["planned_clip_starts_after_countdown_s"]==[.85,5.65,11.25]
    assert len(set(ids))==COUNT and m["visual_verification_summary"]["failures"]==0
    for r in m["attempts"]:
        assert r["status"]=="captured_visual_verified_active" and r["independent_fresh_context"] and len(r["frames"])==6
    return m,l

def load_public():
    m,l=verify_metadata(PUBLIC/"corpus02-manifest.json",PUBLIC/"labels02.json",PUBLIC/"corpus02/preregistered.json")
    index=PUBLIC/"corpus02-model-inputs.json"
    assert sha(index)==MODEL_INPUTS_HASH
    reg=json.loads(index.read_text("utf8"))
    assert reg["frozenOriginalManifestSHA256"]==MANIFEST_HASH and reg["frozenIndependentLabelsSHA256"]==LABELS_HASH and reg["preregisteredProtocolSHA256"]==PREREG_HASH
    assert reg["resolution"]==[640,450] and reg["jpegQuality"]==90 and len(reg["files"])==COUNT*7
    expected={f["filename"]:f for r in m["attempts"] for f in [r["rule"],*r["frames"]]}
    assert len(expected)==COUNT*7 and {f["sourceRawPNG"] for f in reg["files"]}==set(expected)
    for f in reg["files"]:
        src=expected[f["sourceRawPNG"]]
        assert f["sourceRawSha256"]==src["sha256"] and f["sourceRawBytes"]==src["bytes"]
        p=(PUBLIC/f["file"]).resolve()
        assert p.parent.parent==(PUBLIC/"corpus02").resolve() and p.is_file() and not p.is_symlink()
        assert p.stat().st_size==f["modelRepresentationBytes"] and sha(p)==f["modelRepresentationSha256"]
        with Image.open(p) as im:assert im.format=="JPEG" and im.size==(640,450) and im.mode=="RGB"
    print("Verified 18 independently frozen corpus02 clips and 126 exact public RGB JPEGs",flush=True)
    return m,l

def load_frozen():
    m,l=verify_metadata(CORPUS/"manifest.json",LABELS,CORPUS/"preregistered.json")
    load_public()
    index=json.loads((PUBLIC/"corpus02-model-inputs.json").read_text("utf8"))
    for f in index["files"]:
        p=(CORPUS/f["sourceRawPNG"]).resolve()
        assert p.parent.parent==CORPUS.resolve() and p.is_file() and not p.is_symlink()
        assert p.stat().st_size==f["sourceRawBytes"] and sha(p)==f["sourceRawSha256"]
        with Image.open(p) as im:assert im.format=="PNG" and im.size==(1280,900)
        assert hashlib.sha256(encode(p)).hexdigest()==f["modelRepresentationSha256"]
    print("Verified 126 independent raw PNGs and exact identical preprocessing to public model JPEGs",flush=True)
    return m,l

def public_images(clip):
    return [Image.open(PUBLIC/"corpus02"/Path(f["filename"]).with_suffix(".jpg")).convert("RGB") for f in clip["frames"]]

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--raw",action="store_true");a=p.parse_args()
    (load_frozen if a.raw else load_public)()
