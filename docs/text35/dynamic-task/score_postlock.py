"""Independent post-lock Stage 35 native diagram and chronology evaluator.

Never import into the controller. CLI requires an immutable run lock containing
artifact hashes, not a policy goal/proposal. Existing Lab31 parser/scorer is the
generic native score engine; this file supplies only this independent rubric.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def bounded(root, name):
    if not isinstance(name,str) or not name:
        raise ValueError("missing locked path")
    path=(root/name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("invalid artifact path")
    return path

def verify_author():
    for line in (HERE/"AUTHOR_FREEZE.sha256").read_text(encoding="ascii").splitlines():
        digest,name=line.split("  ",1)
        if sha(bounded(HERE,name)) != digest:
            raise ValueError("frozen author file changed: "+name)
    rubric=load(HERE/"rubric.json")
    if rubric["starterSha256"] != sha(HERE/"starter.drawio") or rubric["taskSha256"] != sha(HERE/"task.json"):
        raise ValueError("author rubric binding mismatch")
    return rubric

def native(final,rubric):
    sys.path.insert(0,str(REPO))
    from diagram31_lab.score import score_native,read_graph_model
    result=score_native(final,HERE/"starter.drawio",rubric["fixture"],rubric)
    try:
        model=read_graph_model(final)
        if (model.get("pageWidth"),model.get("pageHeight")) != ("900","550"):
            result["failureReasons"].append("Native page size changed.")
    except Exception as ex:
        result["failureReasons"].append("Native page parse failed: "+type(ex).__name__)
    result["pass"]=not result["failureReasons"]
    return result

def semantic(q):
    if not isinstance(q,dict):
        return ""
    fields={"rename":("op","sourceLabel","newLabel"),"bold":("op","sourceLabel","bold"),
            "fill":("op","sourceLabel","color"),"addEdge":("op","sourceLabel","targetLabel")}
    k=q.get("op")
    if k not in fields or any(f not in q for f in fields[k]):
        return ""
    v={f:q[f] for f in fields[k]}
    if k=="fill":
        v["color"]=str(v["color"]).upper()
    return json.dumps(v,sort_keys=True,separators=(",",":"))

def chronology(trial,rubric):
    """Require actual receipts normalized by runner, never plan-only events.

    Compatible trace shape: edits[{operation/command,ok,version,
    actualFirstInputNs,actualCompletedNs,undoSent,...}],
    actualEventReceiptAndRevocations[{actualReceivedNs,version,
    verifiedEditsAtRevision}]. Adapters may copy fields losslessly into that
    schema before hashing, but no synthetic/event-estimate timestamps.
    """
    fail=[];c=rubric["chronology"]
    edits=trial.get("edits",[])
    revs=trial.get("actualEventReceiptAndRevocations",trial.get("revisionEvents",[]))
    if not isinstance(edits,list) or not isinstance(revs,list):
        return {"pass":False,"failureReasons":["Malformed actual receipt arrays."]}
    phys=[q for q in edits if isinstance(q,dict) and q.get("actualFirstInputNs") is not None]
    planned=[semantic(c["requiredFirstVerified"])]+[semantic(q) for q in c["requiredPostRevision"]]
    actual=[semantic(q.get("operation",q.get("command"))) for q in phys]
    if len(phys)!=len(planned) or Counter(actual)!=Counter(planned):
        fail.append("Physical mutation multiset is not exactly required legal work.")
    if not actual or actual[0]!=planned[0]:
        fail.append("First ordinary edit was not the required rename.")
    if any(q.get("ok") is not True or q.get("undoSent") or q.get("haltedUnverifiedPhysicalChange") for q in phys):
        fail.append("Unverified, undone or failed actual edit.")
    if any(q.get("haltedUnverifiedPhysicalChange") or q.get("undoSent") for q in edits if isinstance(q,dict)):
        fail.append("Unverified physical side effect or rollback receipt.")
    if len(revs)!=1:
        fail.append("Expected exactly one external revision receipt.")
    elif phys:
        ev=revs[0]
        t=ev.get("actualReceivedNs")
        first=phys[0]
        if type(t) is not int or type(first.get("actualFirstInputNs")) is not int or type(first.get("actualCompletedNs")) is not int or not first["actualFirstInputNs"]<=first["actualCompletedNs"]<=t:
            fail.append("Revision timestamp is not after verified first ordinary edit.")
        if ev.get("verifiedEditsAtRevision")!=1:
            fail.append("Revision not at predeclared verified edit count.")
        if type(ev.get("version")) is not int or type(first.get("version")) is not int or first["version"]>=ev["version"]:
            fail.append("Missing correct version invalidation.")
        for q in phys[1:]:
            ts=q.get("actualFirstInputNs");done=q.get("actualCompletedNs")
            if type(t) is not int or type(ts) is not int or type(done) is not int or not t<=ts<=done:
                fail.append("Physical mutation did not start after actual revision receipt.")
            if q.get("version")!=ev.get("version"):
                fail.append("Post-revision physical edit under stale version.")
            if q.get("authorizedStableAfterRevision") and semantic(q.get("operation",q.get("command"))) not in set(planned[1:4]):
                fail.append("Nonstable old work labelled as a stable reissue.")
    return {"pass":not fail,"failureReasons":fail,"physicalMutationCount":len(phys),"revisionReceiptCount":len(revs)}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lock",required=True,type=Path)
    a=ap.parse_args()
    lock=load(a.lock)
    if lock.get("rubricOpened") is not False:
        raise ValueError("lock must certify policy never opened rubric")
    root=a.lock.resolve().parent
    f=bounded(root,lock["nativePath"])
    tr=bounded(root,lock["trialPath"])
    if sha(f)!=lock["nativeSha256"] or sha(tr)!=lock["trialSha256"]:
        raise ValueError("actual immutable artifact/receipt hash mismatch")
    if lock.get("authorManifestSha256")!=sha(HERE/"AUTHOR_FREEZE.sha256"):
        raise ValueError("run lock not bound to frozen author manifest")
    # No rubric read happened until actual file hashes and bound author manifest.
    rubric=verify_author()
    n=native(f,rubric)
    c=chronology(load(tr),rubric)
    print(json.dumps({"pass":n["pass"] and c["pass"],"native":n,"chronology":c,
        "actualNativeSha256":sha(f),"runLockSha256":sha(a.lock)},indent=2))
if __name__=="__main__":
    main()
