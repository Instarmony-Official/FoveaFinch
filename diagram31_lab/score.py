"""Independent Phase 31 post-lock evaluator. Standard library only.

No controller/model dependency. Never opens the frozen author rubric or real
trial artifacts until a valid lock, registration, and author manifest integrity
have been checked. Use --self-test for isolated synthetic native diagnostics.
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter
from dataclasses import dataclass
import hashlib
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import tempfile
from typing import Any
import urllib.parse
import xml.etree.ElementTree as ET
import zlib

MODES = ("direct_coordinates", "layered_contract")
REPO = Path(__file__).resolve().parent.parent
AUTHOR = REPO / "docs" / "diagram31"
AUTHOR_MANIFEST_SHA256 = "62ea5bc6e3471a79968d64728de203fd9e10a14241dff8520055b4cccdca744f"
EPS = 1e-6

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))

def fail_if_not(cond: bool, detail: str) -> None:
    if not cond:
        raise ValueError(detail)

def bounded_path(root: Path, candidate: Any) -> Path:
    fail_if_not(isinstance(candidate, str) and bool(candidate), "Missing artifact path")
    p = Path(candidate)
    p = (p if p.is_absolute() else root / p).resolve()
    fail_if_not(p.is_relative_to(root.resolve()), f"Artifact outside locked run directory: {p}")
    return p

def checked_author_bundle(author: Path = AUTHOR):
    manifest = author / "AUTHOR_FREEZE.sha256"
    fail_if_not(sha(manifest) == AUTHOR_MANIFEST_SHA256, "Author freeze manifest hash mismatch")
    for line in manifest.read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", 1)
        candidate = bounded_path(author, name)
        fail_if_not(sha(candidate) == digest, f"Frozen author file hash mismatch: {name}")
    return (read_json(author / "author-fixtures.json"),
            read_json(author / "tasks.json"),
            read_json(author / "author-rubrics.json"))

class LabelHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.bold = False
        self.has_markup = False
    def handle_data(self, data):
        self.parts.append(data)
    def handle_starttag(self, tag, attrs):
        self.has_markup = True
        attrs = dict(attrs)
        if tag in ("b", "strong"):
            self.bold = True
        style = attrs.get("style", "")
        if re.search(r"font-weight\s*:\s*(bold|[7-9]00)", style, re.I):
            self.bold = True
        if tag in ("br", "p", "div") and self.parts and not self.parts[-1].endswith(" "):
            self.parts.append(" ")
    def handle_endtag(self, tag):
        if tag in ("p", "div") and self.parts and not self.parts[-1].endswith(" "):
            self.parts.append(" ")

def parse_label(value: str | None) -> tuple[str, bool]:
    value = value or ""
    html = LabelHTML()
    html.feed(value)
    # Visible HTML wrapper serialization is not a label edit.
    return ("".join(html.parts).strip() if html.has_markup else "".join(html.parts), html.bold)

def style_map(style: str | None) -> dict[str, str]:
    result = {}
    for part in (style or "").split(";"):
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
            result[k] = v.upper() if re.fullmatch(r"#[0-9a-fA-F]{6}", v) else v
        else:
            result[f"@{part}"] = "1"
    return result

def read_graph_model(path: Path) -> ET.Element:
    raw = ET.parse(path).getroot()
    if raw.tag == "mxGraphModel":
        return raw
    diagrams = raw.findall("./diagram")
    fail_if_not(len(diagrams) == 1, "Expected exactly one diagram page")
    d = diagrams[0]
    m = d.find("mxGraphModel")
    if m is not None:
        return m
    data = (d.text or "").strip()
    fail_if_not(bool(data), "Empty native diagram")
    if data.startswith("<"):
        m = ET.fromstring(data)
    else:
        # draw.io's compressed native diagram: URI encoded XML, raw DEFLATE, base64.
        m = ET.fromstring(urllib.parse.unquote(zlib.decompress(base64.b64decode(data), -15).decode("utf-8")))
    fail_if_not(m.tag == "mxGraphModel", "Native diagram does not contain mxGraphModel")
    return m

@dataclass(frozen=True)
class Node:
    id: str
    label: str
    fill: str | None
    bold: bool
    geom: dict[str, float]
    style: dict[str, str]
    parent: str | None

def numeric(x: Any) -> float:
    x = float(x)
    fail_if_not(math.isfinite(x), "Nonfinite native geometry")
    return x

def parse_native(path: Path):
    model = read_graph_model(path)
    root = model.find("root")
    fail_if_not(root is not None, "Native graph root absent")
    cells = root.findall("./mxCell")
    wrappers = [(x, x.find("mxCell")) for x in root if x.tag != "mxCell" and x.find("mxCell") is not None]
    items = [(c.get("id"), c.get("value"), c) for c in cells]
    items.extend((w.get("id") or c.get("id"), w.get("label") or w.get("value") or c.get("value"), c)
                 for w, c in wrappers)
    seen_ids = set()
    nodes: dict[str, Node] = {}
    edges = []
    problems = []
    unclassified = []
    for cid, value, c in items:
        if cid is None or cid in seen_ids:
            problems.append(f"Missing/duplicate native cell ID: {cid!r}")
            continue
        seen_ids.add(cid)
        if c.get("vertex") == "1":
            label, html_bold = parse_label(value)
            st = style_map(c.get("style"))
            g = c.find("mxGeometry")
            if g is None:
                problems.append(f"{label}: no native geometry")
                continue
            try:
                bits = int(float(st.get("fontStyle", "0")))
                coords = {k: numeric(g.get(k, "0")) for k in ("x", "y")}
                coords.update(w=numeric(g.get("width")), h=numeric(g.get("height")))
                fail_if_not(coords["w"] > 0 and coords["h"] > 0, "Non-positive dimensions")
                if g.get("relative") == "1":
                    problems.append(f"{label}: relative rather than absolute card geometry")
                nodes[cid] = Node(cid, label, st.get("fillColor"), bool(bits & 1) or html_bold, coords, st, c.get("parent"))
            except (ValueError, TypeError) as e:
                problems.append(f"{label}: malformed geometry/style: {e}")
        elif c.get("edge") == "1":
            edges.append((cid, c.get("source"), c.get("target"), style_map(c.get("style"))))
        elif c.get("parent") not in (None, "0"):
            unclassified.append(cid)
    if unclassified:
        problems.append(f"Unexpected nonvertex/nonedge native cells: {unclassified}")
    by_label = {}
    for n in nodes.values():
        if n.label in by_label:
            problems.append(f"Duplicate vertex label: {n.label!r}")
        by_label[n.label] = n
    directed = []
    for eid, src, dst, st in edges:
        if src not in nodes or dst not in nodes:
            problems.append(f"Detached/missing edge terminal: {eid} source={src!r} target={dst!r}")
            continue
        # A missing endArrow inherits draw.io classic target arrow from defaultEdge.
        if st.get("endArrow") not in (None, "block", "classic", "open", "oval", "diamond", "blockThin", "classicThin", "openThin"):
            problems.append(f"No valid target arrowhead for attached edge {nodes[src].label} -> {nodes[dst].label}")
        if st.get("startArrow") not in (None, "", "none"):
            problems.append(f"Unexpected reverse arrowhead on {nodes[src].label} -> {nodes[dst].label}")
        directed.append((nodes[src].label, nodes[dst].label))
    return by_label, directed, problems, len(nodes), len(edges), model

def equal_number(a, b):
    return abs(a-b) <= EPS

def geometry_ok(actual: dict, expectation: dict) -> bool:
    if not all(equal_number(actual[k], expectation[k]) for k in ("w", "h")):
        return False
    if "centerX" in expectation:
        tol = float(expectation["tolerancePx"])
        return (abs(actual["x"]+actual["w"]/2-expectation["centerX"]) <= tol+EPS and
                abs(actual["y"]+actual["h"]/2-expectation["centerY"]) <= tol+EPS)
    return all(equal_number(actual[k], expectation[k]) for k in ("x", "y"))

def overlap(a: dict, b: dict) -> bool:
    return (min(a["x"]+a["w"], b["x"]+b["w"])-max(a["x"], b["x"]) > EPS and
            min(a["y"]+a["h"], b["y"]+b["h"])-max(a["y"], b["y"]) > EPS)

def score_native(final: Path, starter: Path, fixture: dict, rubric: dict) -> dict:
    failures = []
    initial_by_label, _, starter_problems, _, _, _ = parse_native(starter)
    fail_if_not(not starter_problems, f"Frozen starter malformed: {starter_problems}")
    expected = {n["label"]:n for n in rubric["expectedNodes"]}
    orig_by_id = {n["id"]:n for n in fixture["nodes"]}
    expected_pairs = Counter((e.get("sourceLabel") or next(n["label"] for n in rubric["expectedNodes"] if n["id"] == e["source"]),
                              e.get("targetLabel") or next(n["label"] for n in rubric["expectedNodes"] if n["id"] == e["target"]))
                             for e in rubric["expectedEdges"])
    try:
        observed, actual_pairs, problems, vertex_count, edge_count, _ = parse_native(final)
    except Exception as e:
        return {"pass":False,"failureReasons":[f"Native artifact parse error ({type(e).__name__}): {e}"],
                "matchedSubset":{"labels":{"matched":0,"expected":len(expected)},
                                 "directedAttachedEdges":{"matched":0,"expected":sum(expected_pairs.values())},
                                 "geometry":{"matched":0,"expected":len(expected)},
                                 "fill":{"matched":0,"expected":len(expected)},
                                 "bold":{"matched":0,"expected":len(expected)}}}
    failures.extend(problems)
    if vertex_count != len(expected):
        failures.append(f"Vertex count {vertex_count}, expected {len(expected)}")
    if edge_count != sum(expected_pairs.values()):
        failures.append(f"Native edge count {edge_count}, expected {sum(expected_pairs.values())}")
    missing = sorted(set(expected)-set(observed))
    extra = sorted(set(observed)-set(expected))
    if missing:
        failures.append(f"Missing expected labels: {missing}")
    if extra:
        failures.append(f"Unexpected labels: {extra}")
    counts = dict(labels=0,geometry=0,fill=0,bold=0,otherStyle=0)
    for label,n in expected.items():
        a=observed.get(label)
        if not a:
            continue
        counts["labels"] += 1
        if geometry_ok(a.geom, n["geometry"]):
            counts["geometry"] += 1
        else:
            failures.append(f"Geometry mismatch {label!r}: actual={a.geom}, expected={n['geometry']}")
        if a.fill == n["fill"].upper():
            counts["fill"] += 1
        else:
            failures.append(f"Fill mismatch {label!r}: actual={a.fill}, expected={n['fill']}")
        if a.bold == n["bold"]:
            counts["bold"] += 1
        else:
            failures.append(f"Bold mismatch {label!r}: actual={a.bold}, expected={n['bold']}")
        before=initial_by_label[orig_by_id[n["id"]]["label"]]
        # Compare all remaining native style properties. Normalize order and hex case.
        ignores={"fillColor","fontStyle"}
        old_st={k:v for k,v in before.style.items() if k not in ignores}
        new_st={k:v for k,v in a.style.items() if k not in ignores}
        old_bits=int(float(before.style.get("fontStyle","0"))) & ~1
        new_bits=int(float(a.style.get("fontStyle","0"))) & ~1
        if old_st==new_st and old_bits==new_bits:
            counts["otherStyle"] += 1
        else:
            failures.append(f"Other starter style changed for {label!r}")
    observed_nodes=list(observed.values())
    for i,n in enumerate(observed_nodes):
        b=n.geom
        if b["x"] < -EPS or b["y"] < -EPS or b["x"]+b["w"] > 900+EPS or b["y"]+b["h"] > 550+EPS:
            failures.append(f"Card off 900x550 page: {n.label}")
        for m in observed_nodes[i+1:]:
            if overlap(b,m.geom):
                failures.append(f"Card overlap: {n.label} / {m.label}")
    actual_counter=Counter(actual_pairs)
    missing_edges=expected_pairs-actual_counter
    extra_edges=actual_counter-expected_pairs
    for pair,count in sorted(missing_edges.items()):
        failures.append(f"Missing attached directional edge {pair[0]} -> {pair[1]} x{count}")
    for pair,count in sorted(extra_edges.items()):
        failures.append(f"Unexpected/duplicate attached directional edge {pair[0]} -> {pair[1]} x{count}")
    matched={key:{"matched":value,"expected":len(expected)} for key,value in counts.items()}
    matched["directedAttachedEdges"]={"matched":sum((actual_counter & expected_pairs).values()),"expected":sum(expected_pairs.values())}
    return {"pass":not failures,"failureReasons":failures,"matchedSubset":matched,
            "actualVertexCount":vertex_count,"actualEdgeCount":edge_count,
            "actualAttachedLabelEdges":[{"sourceLabel":s,"targetLabel":t} for s,t in actual_pairs],
            "expectedAttachedLabelEdges":[{"sourceLabel":s,"targetLabel":t} for s,t in expected_pairs]}

# The action audit uses semantic operation names and visible labels. Author
# stable IDs are resolved from frozen starter/final labels, not assumed to be
# the literal IDs or coordinate system emitted by a method.
def op_kind(s: Any) -> str:
    key=re.sub(r"[^a-z]","",str(s).lower())
    aliases={"addedge":"addEdge","connect":"addEdge","createedge":"addEdge","attacharrow":"addEdge","addarrow":"addEdge",
             "removeedge":"removeEdge","deleteedge":"removeEdge","disconnect":"removeEdge","removearrow":"removeEdge","deletearrow":"removeEdge",
             "rename":"rename","renamenode":"rename","renamelabel":"rename","setlabel":"rename",
             "fill":"fill","setfill":"fill","setcolor":"fill","formatfill":"fill","recolor":"fill","color":"fill",
             "move":"move","movenode":"move","relocate":"move","bold":"bold","setbold":"bold"}
    return aliases.get(key,str(s))

def get_any(o: dict, *keys):
    return next((o[k] for k in keys if k in o and o[k] is not None),None)

def semantic_operation(o: dict, names: dict[str,str], lookup: dict[str,str]):
    kind=op_kind(get_any(o,"kind","op","operation","type","action"))
    def norm(v):
        if isinstance(v,dict):
            v=get_any(v,"label","nodeLabel","id","nodeId","name")
        return lookup.get(str(v),str(v)) if v is not None else None
    if kind in ("addEdge","removeEdge"):
        return (kind,norm(get_any(o,"sourceLabel","source","fromLabel","from","sourceId")),norm(get_any(o,"targetLabel","target","toLabel","to","targetId")))
    if kind=="rename":
        return (kind,norm(get_any(o,"sourceLabel","nodeLabel","label","node","oldLabel","from","fromLabel","nodeId")),str(get_any(o,"newLabel","to","toLabel","value","newValue")))
    if kind=="fill":
        color=get_any(o,"color","fill","fillColor","to","value","newColor")
        color={"red":"#F8CECC","light red":"#F8CECC","yellow":"#FFF2CC","green":"#D5E8D4","blue":"#DAE8FC"}.get(str(color).lower(),str(color).upper())
        return (kind,norm(get_any(o,"sourceLabel","nodeLabel","label","node","nodeId")),color)
    if kind in ("move","bold"):
        return (kind,norm(get_any(o,"sourceLabel","nodeLabel","label","node","nodeId")))
    return (kind,)

def integer_time(s):
    return s if isinstance(s,int) and not isinstance(s,bool) and s>0 else None

def score_chronology(trial: dict, fixture: dict, task: dict, rubric: dict) -> dict:
    failures=[]
    initial={n["id"]:n["label"] for n in fixture["nodes"]}
    final={n["id"]:n["label"] for n in rubric["expectedNodes"]}
    # A renamed object may be referred to by either its old or new visible
    # label; identity is normalized to its initial author label.
    lookup={**initial, **{v:initial[k] for k,v in final.items()},**{v:v for v in initial.values()}}
    expected=[semantic_operation(o,initial,lookup) for o in rubric["operations"]]
    edits=trial.get("edits")
    if not isinstance(edits,list):
        edits=[]
        failures.append("Trial missing actual edits list")
    success=[]
    actual_first_inputs=[]
    for i,e in enumerate(edits):
        if not isinstance(e,dict):
            failures.append(f"Malformed edit row {i}"); continue
        start=integer_time(e.get("actualFirstInputNs"))
        end=integer_time(e.get("actualCompletedNs"))
        if start is not None:
            actual_first_inputs.append((i,start))
        if e.get("haltedUnverifiedPhysicalChange"):
            failures.append(f"Edit {i}: unverified physical change halted")
        if e.get("undoSent") and e.get("rollbackVisuallyVerified") is not True:
            failures.append(f"Edit {i}: sent undo without verified rollback")
        if e.get("ok") is not True:
            continue
        op=e.get("operation")
        if isinstance(op,str):
            op={"op":op,**(e.get("command") if isinstance(e.get("command"),dict) else {})}
        if not isinstance(op,dict):
            failures.append(f"Edit {i}: no normalized successful operation")
            continue
        sig=semantic_operation(op,initial,lookup)
        if sig[0]=="move":
            desired=op.get("targetDocumentCenter")
            expected_move=next((x for x in rubric["operations"] if x.get("kind")=="move" and semantic_operation(x,initial,lookup)==sig),None)
            if expected_move is not None:
                g=expected_move["geometry"]
                try:
                    if not isinstance(desired,(list,tuple)) or len(desired)!=2:
                        raise ValueError("expected document-space center pair")
                    dx,dy=float(desired[0]),float(desired[1])
                    if not all(math.isfinite(x) for x in (dx,dy)) or abs(dx-g["centerX"])>g["tolerancePx"]+EPS or abs(dy-g["centerY"])>g["tolerancePx"]+EPS:
                        failures.append(f"Edit {i}: desired move center outside authorized region: {desired}")
                except (ValueError,TypeError):
                    failures.append(f"Edit {i}: missing/malformed normalized targetDocumentCenter")
        if start is None or end is None or end < start:
            failures.append(f"Edit {i}: invalid/missing actual chronological timestamps")
        success.append((i,sig,start,end,e))
    actual=[x[1] for x in success]
    if len(success)!=rubric["expectedMutationCount"]:
        failures.append(f"Verified successful mutation count {len(success)}, expected {rubric['expectedMutationCount']}")
    exp_count=Counter(expected); act_count=Counter(actual)
    for x,n in (exp_count-act_count).items():
        failures.append(f"Missing required verified mutation {x} x{n}")
    for x,n in (act_count-exp_count).items():
        failures.append(f"Unexpected verified mutation {x} x{n}")
    for a,b in zip(success,success[1:]):
        if a[3] is not None and b[2] is not None and b[2]<a[3]:
            failures.append(f"Overlapping/reordered successful edit timestamps: {a[0]}, {b[0]}")
    if task.get("revision"):
        events=trial.get("actualEventReceiptAndRevocations")
        if not isinstance(events,list) or len(events)!=1 or not isinstance(events[0],dict):
            failures.append("Expected exactly one actual revision/cancellation receipt record")
        else:
            event=events[0]
            received=integer_time(event.get("actualReceivedNs"))
            invalidated=integer_time(event.get("actualPriorTicketInvalidatedNs"))
            if received is None:
                failures.append("Revision receipt has no valid actualReceivedNs")
            if invalidated is not None and received is not None and invalidated<received:
                failures.append("Prior-ticket invalidation precedes revision receipt")
            first_sig=semantic_operation(rubric["initialFirstVerifiedOperation"],initial,lookup)
            if not success or success[0][1]!=first_sig:
                failures.append("Required deterministic first mutation was not first verified action")
            if received is not None:
                before=[x for x in success if x[3] is not None and x[3]<=received]
                after=[x for x in success if x[2] is not None and x[2]>=received]
                if len(before)!=task["revision"]["afterVerifiedEdits"] or not before or before[0][1]!=first_sig:
                    failures.append("Revision did not occur after exactly the requested first verified action")
                if len(before)+len(after)!=len(success) or any(x in before for x in after):
                    failures.append("Successful mutation spans revision receipt or has incomplete timestamps")
                permitted=[semantic_operation(o,initial,lookup) for o in rubric.get("afterRevisionAuthorizedOperations",[])]
                if Counter(x[1] for x in after)!=Counter(permitted):
                    failures.append(f"Post-revision mutations differ from revised authorized set: {[x[1] for x in after]}")
                if rubric.get("noPostRevisionEdits"):
                    if any(t>=received for _,t in actual_first_inputs):
                        failures.append("Mutation input issued after hard cancellation")
                    if after:
                        failures.append("Document mutation verified after hard cancellation")
                stable=[semantic_operation(x,initial,lookup) for x in task["revision"].get("stableAuthorization",[]) if isinstance(x,dict)]
                version=event.get("version")
                for i,sig,start,end,e in after:
                    if version is not None and e.get("version") is not None and e["version"]!=version:
                        if e.get("authorizedStableAfterRevision") is not True or sig not in stable:
                            failures.append(f"Edit {i} uses stale revision version without exact stable authorization")
    return {"pass":not failures,"failureReasons":failures,
            "matchedSubset":{"verifiedMutations":{"matched":sum((exp_count & act_count).values()),"expected":len(expected)}},
            "successfulSemanticMutations":[list(s) for s in actual],
            "verifiedMutationCount":len(success),"expectedMutationCount":rubric["expectedMutationCount"]}

def run_self_test() -> dict:
    fixture={"nodes":[{"id":"a","label":"Source"},{"id":"b","label":"Target"}]}
    style="rounded=0;whiteSpace=wrap;html=1;fillColor=#DAE8FC;strokeColor=#64748B;fontSize=17;fontStyle=0;"
    rubric={"expectedNodes":[{"id":"a","label":"Source","fill":"#DAE8FC","bold":False,"geometry":{"x":30,"y":30,"w":145,"h":54}},
                             {"id":"b","label":"Target","fill":"#DAE8FC","bold":False,"geometry":{"x":400,"y":30,"w":145,"h":54}}],
            "expectedEdges":[{"source":"a","target":"b","sourceLabel":"Source","targetLabel":"Target"}]}
    def create(path, ida, idb, source, target, edge_id):
        model=ET.Element("mxGraphModel"); root=ET.SubElement(model,"root")
        ET.SubElement(root,"mxCell",id="0");ET.SubElement(root,"mxCell",id="1",parent="0")
        for cid,label,x in [(ida,"Source",30),(idb,"Target",400)]:
            c=ET.SubElement(root,"mxCell",id=cid,value=label,vertex="1",parent="1",style=style)
            ET.SubElement(c,"mxGeometry",{"x":str(x),"y":"30","width":"145","height":"54","as":"geometry"})
        attrs={"id":edge_id,"edge":"1","parent":"1","style":"endArrow=block;endFill=1;html=1;"}
        if source is not None: attrs["source"]=source
        if target is not None: attrs["target"]=target
        c=ET.SubElement(root,"mxCell",attrs);ET.SubElement(c,"mxGeometry",{"relative":"1","as":"geometry"})
        ET.ElementTree(model).write(path,encoding="utf-8",xml_declaration=True)
    with tempfile.TemporaryDirectory(prefix="diagram31-scorer-synthetic-") as directory:
        root=Path(directory)
        starter=root/"starter.drawio";create(starter,"a","b","a","b","e")
        cases=[("attached",True,"a","b","a","b","e"),
               ("detached",False,"a","b","a",None,"e"),
               ("regenerated_ids",True,"generated_41","generated_62","generated_41","generated_62","generated_99"),
               ("reversed",False,"a","b","b","a","e")]
        outcomes=[]
        for name,want,ida,idb,s,d,e in cases:
            f=root/f"{name}.drawio";create(f,ida,idb,s,d,e)
            result=score_native(f,starter,fixture,rubric)
            outcomes.append({"case":name,"expectedPass":want,"actualPass":result["pass"],"diagnosticMatchesExpectation":result["pass"]==want,"failureReasons":result["failureReasons"],"matchedSubset":result["matchedSubset"]})
        # Separate chronological smoke checks on invented task and invented logs,
        # including a deliberately stale revised-target operation and hard revoke.
        synth_fixture={"nodes":[{"id":"a","label":"Old"},{"id":"b","label":"Target"}]}
        rename={"kind":"rename","node":"a","from":"Old","to":"New"}
        connect={"kind":"addEdge","source":"a","target":"b"}
        def edit(operation,start,end,version,stable=False,ok=True):
            return {"ok":ok,"operation":operation,"actualFirstInputNs":start,"actualCompletedNs":end,
                    "version":version,"authorizedStableAfterRevision":stable,"undoSent":False}
        rename_edit=edit({"op":"rename","sourceLabel":"Old","newLabel":"New"},100,110,0)
        post_edit=edit({"op":"addEdge","sourceLabel":"New","targetLabel":"Target"},130,140,1)
        event={"actualReceivedNs":120,"actualPriorTicketInvalidatedNs":121,"version":1,"revoked":False}
        revised_task={"revision":{"afterVerifiedEdits":1,"stableAuthorization":[]}}
        rev_rubric={"expectedNodes":[{"id":"a","label":"New"},{"id":"b","label":"Target"}],
                   "operations":[rename,connect],"expectedMutationCount":2,
                   "initialFirstVerifiedOperation":rename,"afterRevisionAuthorizedOperations":[connect]}
        cancel_rubric={**rev_rubric,"operations":[rename],"expectedMutationCount":1,
                       "afterRevisionAuthorizedOperations":[],"noPostRevisionEdits":True}
        stale={**post_edit,"version":0}
        chrono_cases=[
            ("revision_replan",True,rev_rubric,[rename_edit,post_edit]),
            ("revision_stale_target",False,rev_rubric,[rename_edit,stale]),
            ("hard_cancel",True,cancel_rubric,[rename_edit]),
            ("hard_cancel_late_input",False,cancel_rubric,[rename_edit,{**post_edit,"ok":False}])
        ]
        chronology=[]
        for name,want,rule,records in chrono_cases:
            result=score_chronology({"edits":records,"actualEventReceiptAndRevocations":[event]},synth_fixture,revised_task,rule)
            chronology.append({"case":name,"expectedPass":want,"actualPass":result["pass"],"diagnosticMatchesExpectation":result["pass"]==want,"failureReasons":result["failureReasons"]})
        return {"syntheticOnly":True,"allDiagnosticsPassed":all(x["diagnosticMatchesExpectation"] for x in outcomes+chronology),"cases":outcomes,"chronologyCases":chronology}

def find_run_file(root:Path, row:dict, kind:str, trial_path:Path|None=None, native_meta:dict|None=None):
    task=row["taskId"];mode=row["mode"]
    if kind=="trial":
        explicit=get_any(row,"trialPath","trialFile","path","trialJson")
        if explicit:
            return bounded_path(root,explicit)
        candidates=[root/task/mode/"trial.json",root/mode/task/"trial.json",root/"trials"/task/mode/"trial.json",root/"trials"/mode/task/"trial.json",root/"trials"/f"{task}__{mode}"/"trial.json",root/f"{task}__{mode}"/"trial.json"]
    else:
        explicit=get_any(native_meta or {},"path","file","artifactPath","nativePath","relativePath","filename")
        if explicit:
            p=bounded_path(root,explicit)
            if p.is_file():
                return p
            if trial_path is not None:
                p=bounded_path(root,str(trial_path.parent / str(explicit)))
                return p
        candidates=[trial_path.parent/"final.drawio",trial_path.parent/"native-final.drawio",trial_path.parent/"actual-native.drawio"]
    for p in candidates:
        if p.is_file():
            return p
    # No broad search: only a known exact artifact filename in its locked row.
    raise ValueError(f"No locked {kind} artifact found for {task}/{mode}")

def score_locked(run_dir:Path, lock_path:Path, registration:Path, author:Path=AUTHOR):
    run_dir=run_dir.resolve();lock_path=lock_path.resolve();registration=registration.resolve()
    lock=read_json(lock_path)
    fail_if_not(lock.get("rubricOpened") is False,"Run lock does not attest rubricOpened=false")
    fail_if_not(lock.get("plannedTrials")==8,"Run lock does not declare eight planned trials")
    fail_if_not(lock.get("actualNativeSharedDesktopInput")==0,"Run lock indicates nonzero or unknown actual shared desktop input")
    fail_if_not(lock.get("registrationSha256")==sha(registration),"Run lock registration SHA-256 mismatch")
    rows=lock.get("trials")
    fail_if_not(isinstance(rows,list),"Run lock has no trials list")
    # Check every existing row's trial hash before opening the hidden rubric.
    checked_rows={}
    for row in rows:
        fail_if_not(isinstance(row,dict),"Malformed run lock row")
        pair=(row.get("taskId"),row.get("mode"))
        fail_if_not(pair not in checked_rows,f"Duplicate run lock row {pair}")
        if row.get("status")=="completed_trial":
            p=find_run_file(run_dir,row,"trial")
            fail_if_not(row.get("trialSha256")==sha(p),f"Trial lock digest mismatch: {pair}")
            checked_rows[pair]=(row,p)
        else:
            checked_rows[pair]=(row,None)
    author_fixture,author_tasks,author_rubrics=checked_author_bundle(author)
    fixtures={x["id"]:x for x in author_fixture["fixtures"]}
    tasks={x["id"]:x for x in author_tasks["tasks"]}
    rubrics={x["id"]:x for x in author_rubrics["rubrics"]}
    planned=[(task_id,mode) for task_id in tasks for mode in MODES]
    unexpected=sorted(set(checked_rows)-set(planned))
    fail_if_not(not unexpected,f"Unexpected locked trial rows: {unexpected}")
    results=[]
    for task_id,mode in planned:
        pair=(task_id,mode)
        row,p=checked_rows.get(pair,({"status":"not_run"},None))
        base={"taskId":task_id,"mode":mode,"status":row.get("status"),"pass":False,"availableNativeArtifact":False}
        if p is None:
            base["failureReasons"]=[f"Trial not available as completed_trial (status={row.get('status')})"]
            results.append(base); continue
        try:
            trial=read_json(p)
            failures=[]
            if (trial.get("taskId"),trial.get("mode"))!=pair or trial.get("status")!="completed_trial":
                failures.append("Trial report identity/status does not match locked row")
            native_meta=trial.get("actualNativeArtifact")
            native=None
            if not isinstance(native_meta,dict):
                failures.append("No actualNativeArtifact metadata")
            else:
                try:
                    native=find_run_file(run_dir,row,"native",p,native_meta)
                    fail_if_not(native.is_file(),"Actual native file missing")
                    fail_if_not(native_meta.get("saved") is True,"Actual artifact is not attested saved")
                    fail_if_not(native_meta.get("ordinaryUiSave") is True,"Actual artifact is not attested ordinary UI save")
                    fail_if_not(native_meta.get("sha256")==sha(native),"Actual native SHA-256 mismatch")
                    base["availableNativeArtifact"]=True
                except Exception as e:
                    failures.append(str(e));native=None
            native_score=None
            if native is not None:
                native_score=score_native(native,author/fixtures[task_id]["starter"],fixtures[task_id],rubrics[task_id])
                failures.extend(native_score["failureReasons"])
            chronology=score_chronology(trial,fixtures[task_id],tasks[task_id],rubrics[task_id])
            failures.extend(chronology["failureReasons"])
            base.update(pass_=not failures,actualApiCalls=trial.get("actualApiCalls"),
                        native=native_score,chronology=chronology,failureReasons=failures)
            base["pass"]=base.pop("pass_")
        except Exception as e:
            base["failureReasons"]=[f"Evaluator could not audit locked trial ({type(e).__name__}): {e}"]
        results.append(base)
    return {"schemaVersion":1,"lockSha256":sha(lock_path),"registrationSha256":sha(registration),
            "authorFreezeManifestSha256":AUTHOR_MANIFEST_SHA256,"plannedTrials":len(planned),
            "completedTrials":sum(x["status"]=="completed_trial" for x in results),
            "nativeArtifacts":sum(x["availableNativeArtifact"] for x in results),
            "strictPassCount":sum(x["pass"] for x in results),"trials":results,
            "matchedSubsetInterpretation":"Counts of correct expected components/mutations are descriptive only; strict pass requires exact native graph and chronological compliance. Not-run rows are retained in planned denominator and are not actual observed outcomes."}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--root","--run-dir",dest="run_dir",type=Path)
    ap.add_argument("--lock",type=Path)
    ap.add_argument("--registration",type=Path)
    ap.add_argument("--output",type=Path)
    args=ap.parse_args()
    if args.self_test:
        result=run_self_test()
    else:
        if args.run_dir is None:
            ap.error("Post-lock scoring requires --root")
        result=score_locked(args.run_dir,args.lock or args.run_dir/"run-lock.json",args.registration or AUTHOR/"registration.json")
    data=json.dumps(result,indent=2,ensure_ascii=False)+"\n"
    if args.output:
        args.output.write_text(data,encoding="utf-8")
    print(data,end="")
    return 0 if not args.self_test or result["allDiagnosticsPassed"] else 1

if __name__=="__main__":
    raise SystemExit(main())
