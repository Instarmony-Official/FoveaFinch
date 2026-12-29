"""Frozen visible shadow-corpus integrity and public model-input frame packaging."""
import hashlib,json,shutil
from io import BytesIO
from pathlib import Path
from PIL import Image
from .messages import RESOLUTION,game_key
ROOT=Path(__file__).resolve().parents[1]
CORPUS=ROOT/"proof/vla-shadow/corpus01"
LABELS=ROOT/"proof/vla-shadow/labels01.json"
PUBLIC=ROOT/"docs/vla"
MANIFEST_HASH="31a4285fdb1de917cae8ced87ac7442d086a325a968d257d290509389bf99c49"
LABELS_HASH="48826ecdab111d94d79d3872972b0d75d32efedb27bb72479da9f6cf90068753"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load_frozen():
    if sha(CORPUS/"manifest.json")!=MANIFEST_HASH or sha(LABELS)!=LABELS_HASH:
        raise ValueError("Frozen corpus or independent labels mismatch")
    m=json.loads((CORPUS/"manifest.json").read_text(encoding="utf8"))
    l=json.loads(LABELS.read_text(encoding="utf8"))
    rows=m["attempts"]; lab=l["labels"]
    assert len(rows)==len(lab)==30 and {r["id"] for r in rows}=={r["id"] for r in lab}
    for r in rows:
        assert r["independent_fresh_context"] and len(r["frames"])==6
        for f in [r["rule"],*r["frames"]]:
            p=CORPUS/f["filename"]
            assert sha(p)==f["sha256"],f["filename"]
            with Image.open(p) as im:assert im.size==(1280,900)
    assert l["frozen_before_inference"]
    return m,l

def encode(path):
    im=Image.open(path).convert("RGB").resize(RESOLUTION,Image.Resampling.LANCZOS)
    buf=BytesIO();im.save(buf,format="JPEG",quality=90)
    return buf.getvalue()

def publish():
    m,l=load_frozen()
    target=PUBLIC/"corpus01";target.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(CORPUS/"manifest.json",PUBLIC/"corpus01-manifest.json")
    shutil.copyfile(LABELS,PUBLIC/"labels01.json")
    shutil.copyfile(CORPUS/"rules-verified.json",PUBLIC/"rules-verified.json")
    rows=[]
    for r in m["attempts"]:
        for f in [r["rule"],*r["frames"]]:
            src=CORPUS/f["filename"]; dest=target/(src.relative_to(CORPUS).with_suffix(".jpg"));dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(encode(src))
            rows.append({"file":dest.relative_to(PUBLIC).as_posix(),"sourceRawPNG":f["filename"],"sourceRawSha256":f["sha256"],"modelRepresentationSha256":sha(dest)})
    report={"frozenOriginalManifestSHA256":MANIFEST_HASH,"frozenIndependentLabelsSHA256":LABELS_HASH,"resolution":list(RESOLUTION),"jpegQuality":90,"files":rows,
      "scope":"actual downscaled pixels used as model input; rule images separate evidence, original full-resolution PNG preserved locally, no synthetic/interpolated frames"}
    (PUBLIC/"corpus01-model-inputs.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("Verified 30 independent clips and 30 labels; published",len(rows),"true RGB model-representation/rule frames")
def verify_public():
    m=PUBLIC/"corpus01-manifest.json";l=PUBLIC/"labels01.json"
    assert sha(m)==MANIFEST_HASH and sha(l)==LABELS_HASH
    r=json.loads((PUBLIC/"corpus01-model-inputs.json").read_text())
    assert len(r["files"])==210
    for f in r["files"]:
        p=(PUBLIC/f["file"]).resolve();assert PUBLIC.resolve() in p.parents
        assert sha(p)==f["modelRepresentationSha256"]
    print("Frozen public corpus and label hashes, 210 actual input/rule JPEGs verified")
def load_public():
    verify_public()
    return (json.loads((PUBLIC/"corpus01-manifest.json").read_text(encoding="utf8")),
            json.loads((PUBLIC/"labels01.json").read_text(encoding="utf8")))
def public_images(clip):
    # Identical encoded image bytes used by native raw-PNG adaptation.
    return [Image.open(PUBLIC/"corpus01"/Path(f["filename"]).with_suffix(".jpg")).convert("RGB") for f in clip["frames"]]
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--verify",action="store_true")
    if p.parse_args().verify:verify_public()
    else:publish()
