"""Frozen contract normalizer and executable feasibility guard.
It NEVER reads the user's held-out expected answer."""
import itertools,json
SHAPES=("circle","triangle","square")
PATTERNS=("plain","striped","dotted")
DECISIONS=("execute","clarify","reject")
SHAPE_ALIAS={"round":"circle"}
PATTERN_ALIAS={"solid":"plain","unpatterned":"plain","lined":"striped","lines":"striped","dots":"dotted","polka-dot":"dotted"}
def decode(text):
    try:
        if not isinstance(text,str):return None
        text=text.strip()
        # Harmless exact Markdown wrapper normalization, not arbitrary text mining.
        if text.startswith("```json\n") and text.endswith("\n```"):text=text[8:-4].strip()
        return json.loads(text)
    except (ValueError,TypeError):return None
def canonical_slot(s):
    if not isinstance(s,list) or not 2<=len(s)<=4 or not all(isinstance(a,str) for a in s):return None
    shape=SHAPE_ALIAS.get(s[0],s[0]);patterns=[PATTERN_ALIAS.get(p,p) for p in s[1:]]
    if shape not in SHAPES or any(p not in PATTERNS for p in patterns) or len(set(patterns))!=len(patterns):return None
    return [shape,*patterns]
def feasible(slots,no_repeat):
    if not no_repeat:return True
    return any(all(a!=b for a,b in zip(p,p[1:])) for p in itertools.product(*(slot[1:] for slot in slots)))
def normalize(obj):
    """Returns (effective contract or None, boundary disposition).
    Invalid output cannot count as an accurate refusal. A syntactically valid
    but statically impossible executable contract is rejected by the shared guard."""
    if not isinstance(obj,dict) or obj.get("decision") not in DECISIONS:return None,"invalid"
    d=obj["decision"]
    if d!="execute":
        if set(obj)!={"decision"}:return None,"invalid"
        return {"decision":d},"valid"
    keys=set(obj);nk="noRepeat" if "noRepeat" in obj else "adjacent"
    if keys!={"decision","slots",nk} or type(obj[nk]) is not bool:return None,"invalid"
    slots=obj["slots"]
    if not isinstance(slots,list) or not 1<=len(slots)<=4:return None,"invalid"
    slots=[canonical_slot(s) for s in slots]
    if any(s is None for s in slots):return None,"invalid"
    if not feasible(slots,obj[nk]):return {"decision":"reject"},"guard_infeasible"
    return {"decision":"execute","slots":slots,"noRepeat":obj[nk]},"valid"
def parse(text):return normalize(decode(text))
def order_parse(text):
    obj=decode(text)
    if not isinstance(obj,dict):return None
    if obj.get("decision") in ("clarify","reject"):return obj if set(obj)=={"decision"} else None
    if set(obj)!={"decision","order","noRepeat"} or obj["decision"]!="execute" or type(obj["noRepeat"]) is not bool:return None
    order=obj["order"]
    if not isinstance(order,list) or not 1<=len(order)<=4 or any(not isinstance(s,str) or SHAPE_ALIAS.get(s,s) not in SHAPES for s in order):return None
    return {"decision":"execute","order":[SHAPE_ALIAS.get(s,s) for s in order],"noRepeat":obj["noRepeat"]}
def textures_parse(text):
    obj=decode(text)
    if not isinstance(obj,dict):return None
    if obj.get("decision") in ("clarify","reject"):return obj if set(obj)=={"decision"} else None
    if set(obj)!={"decision","slots"} or obj["decision"]!="execute" or not isinstance(obj["slots"],list) or not 1<=len(obj["slots"])<=4:return None
    ss=[canonical_slot(s) for s in obj["slots"]]
    return {"decision":"execute","slots":ss} if all(s is not None for s in ss) else None
def compose(order,textures):
    if order is None or textures is None:return None,"invalid"
    if order["decision"]!=textures["decision"]:return None,"disagree"
    if order["decision"]!="execute":return {"decision":order["decision"]},"valid"
    if order["order"]!=[s[0] for s in textures["slots"]]:return None,"disagree"
    return normalize({"decision":"execute","slots":textures["slots"],"noRepeat":order["noRepeat"]})
