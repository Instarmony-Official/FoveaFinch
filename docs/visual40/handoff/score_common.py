"""Independent locked handoff score helpers. Never policy/controller input."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text("utf-8-sig"))
def bounded(root,name):
 p=(root/name).resolve()
 if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError("invalid locked path: "+str(name))
 return p
def lock_inputs(path,side):
 lock=load(path)
 if lock.get("rubricOpened") is not False or lock.get("taskId")!="venue-kit-"+side or lock.get("authorManifestSha256")!=sha(HERE/"AUTHOR_FREEZE.sha256"):raise ValueError("author lock mismatch")
 base=path.resolve().parent;native=bounded(base,lock["nativePath"]);trace=bounded(base,lock["trialPath"])
 if sha(native)!=lock["nativeSha256"] or sha(trace)!=lock["trialSha256"]:raise ValueError("actual native/trace hash mismatch")
 handoff=None
 if side=="raster":
  handoff=bounded(base,lock["handoffScreenshotPath"])
  if sha(handoff)!=lock["handoffScreenshotSha256"]:raise ValueError("actual handoff screenshot hash mismatch")
 for line in (HERE/"AUTHOR_FREEZE.sha256").read_text("ascii").splitlines():
  h,n=line.split("  ",1)
  if sha(bounded(HERE,n))!=h:raise ValueError("author freeze changed: "+n)
 d=HERE/side;starter=d/("starter.drawio" if side=="diagram" else "starter.png");r=load(d/"rubric.json")
 if r["starterSha256"]!=sha(starter) or r["taskSha256"]!=sha(d/"task.json"):raise ValueError("rubric binding mismatch")
 return native,load(trace),starter,r,handoff
def canonical(q):
 if not isinstance(q,dict):return ""
 k=q.get("op")
 fields={"rename":("op","sourceLabel","newLabel"),"bold":("op","sourceLabel","bold"),"mark":("op","sourceLabel","color")}
 if k not in fields or any(f not in q for f in fields[k]):return ""
 a={f:q[f] for f in fields[k]}
 if k=="mark":a["color"]=str(a["color"]).upper()
 return json.dumps(a,sort_keys=True,separators=(",",":"))
def phys(trace):
 e=trace.get("edits",[])
 if not isinstance(e,list):raise ValueError("malformed actual edits")
 return e,[q for q in e if isinstance(q,dict) and q.get("actualFirstInputNs") is not None]
def integer(x):return type(x) is int
def all_ok(edits,physical):
 return all(q.get("ok") is True and not q.get("undoSent") and not q.get("haltedUnverifiedPhysicalChange") for q in physical) and not any(q.get("undoSent") or q.get("haltedUnverifiedPhysicalChange") for q in edits)
def diagram_chronology(trace,r):
 f=[];edits,physical=phys(trace);ev=trace.get("revisionEvents",trace.get("actualEventReceiptAndRevocations",[]))
 wanted=[canonical(r["requiredFirst"])]+[canonical(x) for x in r["requiredAfter"]]
 actual=[canonical(q.get("operation",q.get("command"))) for q in physical]
 if not actual or actual[0]!=wanted[0] or Counter(actual)!=Counter(wanted):f.append("Actual physical scope/order mismatch.")
 if not all_ok(edits,physical):f.append("Unverified or rolled back physical mutation.")
 if len(ev)!=1 or not physical:return {"pass":False,"failureReasons":f+["Missing required actual revision/physical receipts."]}
 e=ev[0];t=e.get("actualReceivedNs");v=e.get("version");q=physical[0]
 if not all(integer(i) for i in (t,v,q.get("version"),q.get("actualFirstInputNs"),q.get("actualCompletedNs"))) or not q["version"]<v or not q["actualFirstInputNs"]<=q["actualCompletedNs"]<=t or e.get("verifiedEditsAtRevision")!=1:f.append("Wrong revision trigger/version/timing.")
 stable={canonical(x) for x in r["stableAfter"]}
 for q in physical[1:]:
  a,b=q.get("actualFirstInputNs"),q.get("actualCompletedNs")
  if not all(integer(i) for i in (t,a,b)) or not t<=a<=b or q.get("version")!=v:f.append("Stale/postrevision timing/receipt failure.")
  if q.get("authorizedStableAfterRevision") and canonical(q.get("operation",q.get("command"))) not in stable:f.append("Unchanged-scope stable reissue mismatch.")
 return {"pass":not f,"failureReasons":f,"actualPhysicalMutations":len(physical),"actualRevisionReceipts":len(ev)}
def raster_chronology(trace,r,screen):
 f=[];edits,physical=phys(trace);h=trace.get("handoff") or {};t=h.get("actualReceiptNs");c=h.get("actualConfirmedNs")
 if not integer(t) or not integer(c) or c<t or h.get("developerConfirmed") is not True or h.get("screenshotSha256")!=sha(screen):f.append("Missing actual screenshot-bound developer handoff receipt.")
 if Counter(h.get("visibleLabels",[]))!=Counter(r["expectedVisibleHandoffLabels"]):f.append("Developer-observed final chart labels not exact.")
 wanted=Counter(canonical(q) for q in r["requiredMarks"]);actual=Counter(canonical(q.get("operation",q.get("command"))) for q in physical)
 if actual!=wanted:f.append("Actual physical mark scope mismatch.")
 if not all_ok(edits,physical):f.append("Unverified or rolled back physical mark.")
 for q in physical:
  a,b=q.get("actualFirstInputNs"),q.get("actualCompletedNs")
  if not all(integer(i) for i in (c,a,b)) or not c<=a<=b:f.append("Raster mark before actual confirmed handoff or missing timing.")
 return {"pass":not f,"failureReasons":f,"actualPhysicalMarks":len(physical),"confirmedVisibleHandoff":not any("handoff" in x or "chart labels" in x for x in f)}
