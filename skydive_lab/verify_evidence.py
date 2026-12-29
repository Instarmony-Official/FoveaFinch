"""Offline integrity and input-boundary verification of published evidence (no model/API)."""
import gzip
import hashlib
import json
from pathlib import Path
from .control import inside,KEYS
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/"docs/skydive/evidence"
def sha(data):return hashlib.sha256(data).hexdigest()
def verify():
    manifest=json.loads((PUBLIC/"manifest.json").read_text(encoding="utf8"))
    rows=manifest["episodes"]; calls=manifest["probeCalls"]; events=0
    for row in rows:
        if row["status"]!="measured":continue
        folder=PUBLIC/row["id"]
        for filename,expected in row["filesSha256"].items():
            assert sha((folder/filename).read_bytes())==expected, (row["id"],filename,"hash mismatch")
        raw=gzip.decompress((folder/"result.json.gz").read_bytes())
        assert sha(raw)==row["rawResultSha256"], "raw result mismatch"
        r=json.loads(raw); replies=r["modelReplies"]; act=r["inputEvents"]
        assert len(replies)==r["actualModelCalls"]==row["actualModelCalls"]
        assert len(act)==row["actualDispatchedInputs"]
        calls+=len(replies);events+=len(act)
        assert r["inputTokens"]==sum(q["response"].get("inputTokens") or 0 for q in replies)
        assert r["outputTokens"]==sum(q["response"].get("outputTokens") or 0 for q in replies)
        if row["id"].startswith("formal-"):
            assert r["registeredHarnessCapSeconds"]==r["nativeLimitSeconds"]
            assert r["actualModelCalls"]<=(5 if r["mode"]=="direct" else 2)
            if r["mode"]=="direct":assert len(act)<=len(replies)
        for a in act:
            if a["action"] in ("click","move","drag"):assert inside(a["x"],a["y"])
            if a["action"]=="drag":assert inside(a["u"],a["v"])
            if a["action"]=="press":assert a["key"] in KEYS
            assert a["action"] in ("click","move","drag","press")
        if act:
            t0=act[0]["at"]-r["firstInputSeconds"]
            assert all(a["at"]-t0<=r["observedElapsedSeconds"]+.1 for a in act)
    assert calls<=36, "preregistered request budget"
    native=PUBLIC/"native-audit.json"
    if native.is_file():
        audit=json.loads(native.read_text(encoding="utf8"))
        assert {r["id"] for r in audit["rows"]} >= {r["id"] for r in rows if r["status"]=="measured"}
        hashes=PUBLIC/"audit-sha256.json"
        if hashes.is_file():
            for filename,expected in json.loads(hashes.read_text(encoding="utf8")).items():assert sha((PUBLIC/"audit"/filename).read_bytes())==expected
    media=PUBLIC/"media-sha256.json"
    if media.is_file():
        for filename,expected in json.loads(media.read_text(encoding="utf8")).items():assert sha((PUBLIC.parent/filename).read_bytes())==expected
    print("Verified",sum(r["status"]=="measured" for r in rows),"recorded episodes,",calls,"actual requests incl probe,",events,"bounded input events.")
    print("Native visible outcome remains independent visual evidence; hashes/guards do not establish score or safety in untested applications.")
if __name__=="__main__":verify()
