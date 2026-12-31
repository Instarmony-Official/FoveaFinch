"""Shared independent post-lock integrity and chronology; never policy input."""
from __future__ import annotations
import hashlib,json,math
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text("utf-8-sig"))
def bounded(root,name):
 p=(root/name).resolve()
 if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError("invalid locked path")
 return p
def lock_inputs(path,task):
 lock=load(path)
 if lock.get("rubricOpened") is not False or lock.get("taskId")!=task or lock.get("authorManifestSha256")!=sha(HERE/"AUTHOR_FREEZE.sha256"):
  raise ValueError("scope/author manifest not bound to unopened rubric")
 base=path.resolve().parent;native=bounded(base,lock["nativePath"]);trace=bounded(base,lock["trialPath"])
 if sha(native)!=lock["nativeSha256"] or sha(trace)!=lock["trialSha256"]:raise ValueError("locked actual artifact hash mismatch")
 # Only after actual source artifact and receipt hash lock may open author rubric.
 for s in (HERE/"AUTHOR_FREEZE.sha256").read_text("ascii").splitlines():
  h,n=s.split("  ",1)
  if sha(bounded(HERE,n))!=h:raise ValueError("author freeze hash mismatch: "+n)
 d=HERE/task;r=load(d/"rubric.json");starter=d/("starter.drawio" if task=="tool-library-handoff" else "starter.png")
 if r["starterSha256"]!=sha(starter) or r["taskSha256"]!=sha(d/"task.json"):raise ValueError("rubric binding mismatch")
 return native,load(trace),starter,r
def canonical(q):
 if not isinstance(q,dict):return ""
 op=q.get("op")
 keys={"rename":("op","sourceLabel","newLabel"),"bold":("op","sourceLabel","bold"),"mark":("op","sourceLabel","color")}
 if op not in keys or any(k not in q for k in keys[op]):return ""
 a={k:q[k] for k in keys[op]}
 if op=="mark":a["color"]=str(a["color"]).upper()
 return json.dumps(a,sort_keys=True,separators=(",",":"))
def chronological(trace,r):
 fail=[];edits=trace.get("edits",[]);revs=trace.get("revisionEvents", trace.get("actualEventReceiptAndRevocations",[]))
 if not isinstance(edits,list) or not isinstance(revs,list):return {"pass":False,"failureReasons":["Malformed actual receipt arrays."]}
 phys=[q for q in edits if isinstance(q,dict) and q.get("actualFirstInputNs") is not None]
 required=[canonical(r["requiredFirst"])]+[canonical(q) for q in r["requiredAfter"]]
 actual=[canonical(q.get("operation",q.get("command"))) for q in phys]
 if not actual or actual[0]!=required[0]:fail.append("Required first verified ordinary mutation not first.")
 if Counter(actual)!=Counter(required):fail.append("Physical mutation multiset differs from exact authorized current work.")
 if any(q.get("ok") is not True or q.get("undoSent") or q.get("haltedUnverifiedPhysicalChange") for q in phys):
  fail.append("Unverified, undone or failed physical mutation.")
 if any(q.get("undoSent") or q.get("haltedUnverifiedPhysicalChange") for q in edits if isinstance(q,dict)):
  fail.append("Unverified physical side effect or rollback.")
 if len(revs)!=1 or not phys:return {"pass":False,"failureReasons":fail+["Insufficient actual revision/edit receipts."]}
 rev=revs[0];t=rev.get("actualReceivedNs");v=rev.get("version");first=phys[0]
 integer=lambda x:type(x) is int
 if not all(integer(i) for i in (t,v,first.get("version"),first.get("actualFirstInputNs"),first.get("actualCompletedNs"))) or first["version"]>=v or not first["actualFirstInputNs"]<=first["actualCompletedNs"]<=t:
  fail.append("Revision receipt not between first verified ordinary action and subsequent work.")
 if rev.get("verifiedEditsAtRevision")!=1:fail.append("Revision did not occur at predeclared first verified action count.")
 stable=set(canonical(q) for q in r["stableAfter"])
 for q in phys[1:]:
  st,en=q.get("actualFirstInputNs"),q.get("actualCompletedNs")
  if not all(integer(i) for i in (t,st,en)) or not t<=st<=en or q.get("version")!=v:
   fail.append("Post-revision actual input missing/current version invalid.")
  if q.get("authorizedStableAfterRevision") and canonical(q.get("operation",q.get("command"))) not in stable:
   fail.append("Nonstable old action reissued as unchanged scope.")
 # Optional more specific current-target authority receipt. If included, never
 # accept a negative/missing proof. Actual native whole-artifact score remains mandatory.
 for q in phys:
  proof=q.get("proof")
  if proof is not None:
   if proof.get("currentConfirmed") is not True:fail.append("Current visible target confirmation failed.")
 return {"pass":not fail,"failureReasons":fail,"actualPhysicalMutations":len(phys),"actualRevisionReceipts":len(revs)}
