"""Shared exact visible-scope guard for supervised scheduling. No hidden app data."""
import math, re
from foveafinch_sdk.contracts import canonical, validate_operations, ContractError
from diagram30_lab.executor import unique, close, inside

def op_phrase(op):
    # Only effects the user literally requested in this experiment's supported
    # typed natural-language grammar. This is an authorization test, not a planner.
    x=validate_operations([op])[0]
    k=x["op"]; a=re.escape(x["sourceLabel"])
    if k=="rename": return rf"rename {a} to {re.escape(x['newLabel'])}(?=[.?!,;]|$| and\b)"
    if k=="bold": return rf"make the {a} label bold(?=[.?!,;]|$)"
    if k=="fill": return rf"set the {a} fill to {re.escape(x['color'])}(?=[.?!,;]|$)"
    if k=="addEdge": return rf"add (?:a|one) directed arrow from {a} to {re.escape(x['targetLabel'])}(?=[.?!,;]|$| so\b)"
    raise ContractError("Unsupported effect for literal authorization grammar")

def authorized(op, text):
    try:
        pattern=op_phrase(op)
        for m in re.finditer(pattern,text,re.I):
            pre=text[max(0,m.start()-30):m.start()]
            if re.search(r"(?:do not|don't|never|must not)\s*$",pre,re.I):continue
            return True
    except (ContractError, ValueError, TypeError, KeyError):pass
    return False

def validate_block(ops,text):
    if not ops:return []
    good=validate_operations(ops)
    if not all(authorized(x,text) for x in good):raise ContractError("Plan contains effect outside literal current user scope")
    return good

def same_confirmed(scene, anchors):
    """Initial/current exact labels, location and dimensions, in same viewport.
    Deliberate verified rename changes only the authorized label mapping.
    No use of old pixels or motion identity; fresh caller screenshot required."""
    d=unique(scene)
    if set(d)!=set(anchors):raise ContractError("Current visible label set differs from confirmed anchors")
    for k,a in anchors.items():
        q=d[k]
        if q['label']!=a['label'] or q['confidence']<.68 or q['wideHeaderGeometry']:
            raise ContractError("Current exact label uncertain")
        if not close(q['box'][:2],a['box'][:2],2.5) or not close(q['box'][2:],a['box'][2:],2.5):
            raise ContractError("Current anchor geometry changed; reconfirmation required")
        if not inside(a['screenCenter'],q['box'],7):
            raise ContractError("Confirmed point no longer inside actual current rectangle")
    return True

def update_confirmed(anchors, op, after):
    if op['op']=='rename':
        old=op['sourceLabel'].casefold();new=op['newLabel'].casefold()
        if new in anchors:raise ContractError("Unexpected confirmed anchor collision")
        q=anchors.pop(old);anchors[new]=dict(q,label=op['newLabel'])
    same_confirmed(after,anchors)
    return anchors

def current_ticket(ledger,ticket,host_ok, text):
    """Check before any preliminary selection, and again before mutation."""
    from foveafinch_sdk.ledger import now
    s=ledger.snapshot();q=s['checking']
    if not host_ok or s['cancelled'] or s['halted'] or not s['running'] or not q or q['id']!=ticket['id'] or q['version']!=s['version'] or ticket['version']!=s['version'] or now()>q['expiresNs']:
        raise ContractError("No current owned focus/authorized live ticket")
    if canonical(q['operation'])!=canonical(ticket['operation']) or not authorized(q['operation'],text):
        raise ContractError("Exact operation no longer explicitly authorized")
