"""Independent native post-hoc checker for Phase 32's fixture-supplied demo.

Only parse a caller-supplied saved native artifact. No model, UI, or controller.
--self-test builds isolated synthetic native samples to exercise the checker.
"""
from __future__ import annotations
import argparse
from collections import Counter
import base64
import hashlib
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote
import xml.etree.ElementTree as ET
import zlib

ROOT=Path(__file__).resolve().parent
EPS=1e-6
# Independent expected state, frozen explicitly rather than synthesized by applying
# the supplied contract. Coordinates are native document-space, dimensions exact.
BASE={
    "Asset Intake":(35,245,145,54,"#FFF2CC"),
    "Rights Check":(235,245,145,54,"#E1D5E7"),
    "Public Library":(465,90,145,54,"#D5E8D4"),
    "Private Vault":(465,400,145,54,"#DAE8FC"),
    "Usage Log":(715,245,145,54,"#FFE6CC"),
}
BASE_EDGES={("Public Library","Usage Log"),("Private Vault","Usage Log")}
EXPECTED={
    "revised": {
        "nodes":{**BASE,"Private Vault":(465,400,145,54,"#F8CECC")},
        "edges":BASE_EDGES|{("Asset Intake","Rights Check"),("Rights Check","Private Vault")},
        "expectedVerifiedOperationIds":["rights-rename","intake-to-rights","rights-to-private","private-restricted-red"],
    },
    "cancelled":{
        "nodes":BASE,
        "edges":BASE_EDGES,
        "expectedVerifiedOperationIds":["rights-rename"],
    },
}

class VisibleLabel(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text=[]
        self.is_bold=False
    def handle_data(self,data):
        self.text.append(data)
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ("b","strong") or re.search(r"font-weight\s*:\s*(bold|[7-9]00)",attrs.get("style",""),re.I):
            self.is_bold=True
        if tag in ("br","div","p") and self.text and not self.text[-1].endswith(" "):
            self.text.append(" ")
    def handle_endtag(self,tag):
        if tag in ("div","p") and self.text and not self.text[-1].endswith(" "):
            self.text.append(" ")

def style(s):
    result={}
    for part in (s or "").split(";"):
        if not part: continue
        if "=" not in part:
            result["@"+part]="1"
        else:
            k,v=part.split("=",1)
            result[k]=v.upper() if re.fullmatch("#[0-9a-fA-F]{6}",v) else v
    return result

def get_model(path):
    x=ET.parse(path).getroot()
    if x.tag=="mxGraphModel":return x
    diagrams=x.findall("./diagram")
    if len(diagrams)!=1:raise ValueError("Expected exactly one diagram page")
    d=diagrams[0]
    m=d.find("mxGraphModel")
    if m is not None:return m
    s=(d.text or "").strip()
    if not s:raise ValueError("Missing native graph model")
    if s.startswith("<"):m=ET.fromstring(s)
    else:m=ET.fromstring(unquote(zlib.decompress(base64.b64decode(s),-15).decode("utf-8")))
    if m.tag!="mxGraphModel":raise ValueError("Decoded file is not mxGraphModel")
    return m

def finite(s):
    n=float(s)
    if not math.isfinite(n):raise ValueError("Nonfinite geometry")
    return n

def graph(path):
    m=get_model(path)
    root=m.find("root")
    if root is None:raise ValueError("Missing graph root")
    items=[]
    problems=[]
    for child in root:
        if child.tag=="mxCell": items.append((child,child.get("id"),child.get("value")))
        else:
            c=child.find("mxCell")
            if c is not None:items.append((c,child.get("id") or c.get("id"),child.get("label") or child.get("value") or c.get("value")))
            else:problems.append(f"Unexpected graph object {child.tag}")
    ids=set()
    layers={cid for c,cid,_ in items if c.get("parent")=="0" and c.get("vertex")!="1" and c.get("edge")!="1"}
    nodes={}
    raw_edges=[]
    for c,cid,label in items:
        if not cid or cid in ids:
            problems.append(f"Missing or duplicate cell ID {cid}")
            continue
        ids.add(cid)
        if c.get("vertex")=="1":
            hp=VisibleLabel();hp.feed(label or "");label="".join(hp.text).strip()
            st=style(c.get("style"))
            g=c.find("mxGeometry")
            if g is None:problems.append(f"Missing rectangle geometry: {label}");continue
            if c.get("parent") not in layers:problems.append(f"Vertex is not on the top-level page layer: {label}")
            if g.get("relative")=="1":problems.append(f"Unexpected relative card geometry: {label}")
            try:
                box=(finite(g.get("x","0")),finite(g.get("y","0")),finite(g.get("width")),finite(g.get("height")))
                if box[2]<=0 or box[3]<=0:raise ValueError("Nonpositive card size")
                bits=int(float(st.get("fontStyle","0")))
                nodes[cid]={"label":label,"box":box,"style":st,"fill":st.get("fillColor"),"bold":bool(bits&1) or hp.is_bold}
            except (ValueError,TypeError) as ex:problems.append(f"{label}: invalid geometry/style {ex}")
        elif c.get("edge")=="1":
            raw_edges.append((cid,c.get("source"),c.get("target"),style(c.get("style"))))
        elif c.get("parent") not in ("0",None):
            problems.append(f"Unexpected additional graph cell {cid}")
    labels={}
    for n in nodes.values():
        label=n["label"]
        if label in labels: problems.append(f"Duplicate visible label: {label}")
        labels[label]=n
    attached=[]
    for eid,src,dst,st in raw_edges:
        if src not in nodes or dst not in nodes:
            problems.append(f"Detached edge {eid}: source={src!r} target={dst!r}")
            continue
        s,t=nodes[src]["label"],nodes[dst]["label"]
        # An absent endArrow inherits draw.io's arrowhead-bearing default edge style;
        # explicit 'none' is not a directed arrow.
        if st.get("endArrow") not in (None,"block","classic","open","blockThin","classicThin","openThin"):
            problems.append(f"Missing/invalid target arrowhead: {s} -> {t}")
        if st.get("startArrow") not in (None,"","none"):
            problems.append(f"Unexpected source arrowhead: {s} -> {t}")
        attached.append((s,t))
    return labels,Counter(attached),len(nodes),len(raw_edges),problems,m

def check_native(path,scenario,starter=ROOT/"starter.drawio"):
    expected=EXPECTED[scenario]
    errors=[]
    try:
        old,_,_,_,old_problems,_=graph(starter)
        if old_problems:raise ValueError(f"Starter malformed: {old_problems}")
        nodes,edges,ncount,ecount,problems,m=graph(path)
        errors.extend(problems)
    except Exception as exc:
        return {"scenario":scenario,"nativePass":False,"failureReasons":[f"Native parse failure: {type(exc).__name__}: {exc}"]}
    if ncount!=len(expected["nodes"]):errors.append(f"Vertex count {ncount}, expected {len(expected['nodes'])}")
    if ecount!=len(expected["edges"]):errors.append(f"Native edge count {ecount}, expected {len(expected['edges'])}")
    if set(nodes)!=set(expected["nodes"]):
        errors.append(f"Missing labels {sorted(set(expected['nodes'])-set(nodes))}; extra labels {sorted(set(nodes)-set(expected['nodes']))}")
    counts={"labels":0,"geometry":0,"fill":0,"style":0,"bold":0}
    for label,values in expected["nodes"].items():
        if label not in nodes:continue
        n=nodes[label];counts["labels"]+=1
        if all(abs(a-b)<=EPS for a,b in zip(n["box"],values[:4])):counts["geometry"]+=1
        else:errors.append(f"Geometry mismatch {label}: {n['box']} vs {values[:4]}")
        if n["fill"]==values[4]:counts["fill"]+=1
        else:errors.append(f"Fill mismatch {label}: {n['fill']} vs {values[4]}")
        if n["bold"] is False:counts["bold"]+=1
        else:errors.append(f"Unexpected bold formatting: {label}")
        prior=old["Rights Review" if label=="Rights Check" else label]
        old_st={k:v for k,v in prior["style"].items() if k!="fillColor"}
        actual_st={k:v for k,v in n["style"].items() if k!="fillColor"}
        if old_st==actual_st:counts["style"]+=1
        else:errors.append(f"Unexpected rectangle style change: {label}")
    expected_edges=Counter(expected["edges"])
    for (s,t),count in sorted((expected_edges-edges).items()):
        errors.append(f"Missing attached directional edge {s} -> {t} x{count}")
    for (s,t),count in sorted((edges-expected_edges).items()):
        errors.append(f"Unexpected or duplicate attached directional edge {s} -> {t} x{count}")
    # Exact fixture positions already forbid overlap and off-page displacement.
    # Explicitly verify every observed rectangle as well for useful diagnostics.
    vals=list(nodes.values())
    for i,n in enumerate(vals):
        x,y,w,h=n["box"]
        if min(x,y)<-EPS or x+w>900+EPS or y+h>550+EPS:errors.append(f"Off-page rectangle {n['label']}")
        for n2 in vals[i+1:]:
            X,Y,W,H=n2["box"]
            if min(x+w,X+W)-max(x,X)>EPS and min(y+h,Y+H)-max(y,Y)>EPS:
                errors.append(f"Overlapping rectangles {n['label']} / {n2['label']}")
    if m.get("pageWidth") is not None and abs(finite(m.get("pageWidth"))-900)>EPS: errors.append("Page width changed")
    if m.get("pageHeight") is not None and abs(finite(m.get("pageHeight"))-550)>EPS: errors.append("Page height changed")
    matched={k:{"matched":v,"expected":len(expected["nodes"])} for k,v in counts.items()}
    matched["directedAttachedEdges"]={"matched":sum((edges&expected_edges).values()),"expected":len(expected["edges"])}
    return {"scenario":scenario,"nativePass":not errors,"failureReasons":errors,
            "actualNativeSha256":hashlib.sha256(Path(path).read_bytes()).hexdigest(),
            "actualVertexCount":ncount,"actualEdgeCount":ecount,"matchedSubset":matched,
            "actualAttachedEdges":[{"sourceLabel":s,"targetLabel":t,"count":count} for (s,t),count in sorted(edges.items())],
            "expectedVerifiedOperationIds":expected["expectedVerifiedOperationIds"],
            "chronologyAudited":False,
            "chronologyNote":"An exact native result establishes final state only; actual SDK event/input trace is required to prove revision/cancellation chronology and no intermediate edits."}

def self_test():
    # Only isolated synthetic documents, never real UI artifacts.
    with tempfile.TemporaryDirectory(prefix="phase32-demo-native-check-") as tmp:
        p=Path(tmp)
        def sample(name,which,detached=False,wrong=False):
            tree=ET.parse(ROOT/"starter.drawio")
            r=tree.find(".//root")
            cells={c.get("id"):c for c in r.findall("mxCell")}
            cells["rights"].set("value","Rights Check")
            if which=="revised":
                s=cells["private"].get("style")
                cells["private"].set("style",s.replace("fillColor=#DAE8FC","fillColor=#F8CECC"))
                for i,(src,dst) in enumerate([("asset","rights"),("rights","public" if wrong else "private")]):
                    a={"id":"synthetic-edge-"+str(i),"edge":"1","parent":"1","source":src,
                       "style":"endArrow=block;endFill=1;html=1;"}
                    if not(detached and i==1):a["target"]=dst
                    c=ET.SubElement(r,"mxCell",a)
                    ET.SubElement(c,"mxGeometry",{"relative":"1","as":"geometry"})
            target=p/name
            tree.write(target,encoding="utf-8",xml_declaration=True)
            return target
        revised=sample("revised.drawio","revised")
        cancel=sample("cancel.drawio","cancelled")
        detached=sample("detached.drawio","revised",detached=True)
        wrong=sample("obsolete-target.drawio","revised",wrong=True)
        cases=[("revised_exact",revised,"revised",True),
               ("cancel_exact",cancel,"cancelled",True),
               ("detached_arrow",detached,"revised",False),
               ("obsolete_public_destination",wrong,"revised",False),
               ("extra_edits_after_cancel",revised,"cancelled",False)]
        results=[]
        for name,path,scenario,want in cases:
            result=check_native(path,scenario)
            results.append({"case":name,"expectedNativePass":want,"actualNativePass":result["nativePass"],
                            "matchesExpectation":want==result["nativePass"],"failureReasons":result["failureReasons"]})
        return {"syntheticOnly":True,"allDiagnosticsPassed":all(x["matchesExpectation"] for x in results),"cases":results}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native",type=Path)
    parser.add_argument("--scenario",choices=sorted(EXPECTED))
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.self_test:result=self_test();ok=result["allDiagnosticsPassed"]
    else:
        if args.native is None or args.scenario is None:parser.error("Use --native FILE --scenario revised|cancelled, or --self-test")
        result=check_native(args.native,args.scenario);ok=result["nativePass"]
    text=json.dumps(result,indent=2)+"\n"
    if args.output:args.output.write_text(text,encoding="utf-8")
    print(text,end="")
    return 0 if ok else 1
if __name__=="__main__":raise SystemExit(main())
