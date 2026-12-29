"""Versioned multi-output semantic workflow. Reuse the exact previous typed arithmetic."""

import copy
import json
from sheet_lab.contracts import (
    FIELDS,
    validate as base_validate,
    compile_outputs as base_compile,
    semantically_equal as base_equal,
)

CELLS = ("H2", "H3", "H4", "H5")
BASE_SYSTEM = """You are a high-level semantic planner for a disposable, read-only-source spreadsheet workflow. The user has given separate latest natural-language goals for named output cells. Their version counters are explicit user revisions. Interpret actual intent; use visible table fields only. Never modify original source rows, choose arbitrary cell, invent a missing field, or calculate/write raw answers. The only allowed output cells H2/H3/H4/H5 must be among unresolved current goals.
Return one JSON object, no prose/Markdown:
{"decision":"execute","outputs":[{"cell":"H2","metric":"sum","values":["Units"],"where":[[{"field":"Status","op":"eq","value":"Paid"}]]}]}
Allowed metric sum/count/avg/min/max; count values []; others ["Units"], ["Price"] or ["Units","Price"] (product per row). where is OR-of-AND predicates; [] = all rows. A predicate uses field ID, Group, Units, Price, Status, Region, Channel; op eq/ne/ge/gt/le/lt (categorical only eq/ne), actual category or numeric threshold. Empty conjunction is not allowed. Average round to 2 decimals. The fast local executor will safely generate real spreadsheet formula references from current observed data and verify actual results. Do not output row coordinates, formulas, numbers, actions or unrequested goals.
If the unresolved user's goal is truly missing information, return {"decision":"clarify"}; if it explicitly violates supported source/output boundaries, {"decision":"reject"}. Already resolved still-current contracts are provided as context, not targets for a new response. Preserve intent. Native reasoning is available; thoroughly plan globally before returning complete typed JSON."""
GLOBAL = (
    BASE_SYSTEM
    + """\nGLOBAL mode: return one complete typed output contract for EACH currently unresolved output cell, no other cells. You may reason about the complete workflow, then emit all unresolved outputs together."""
)
DIRECT = (
    BASE_SYSTEM
    + """\nNEXT-OUTPUT mode: reason globally about the entire same workflow and all unresolved user goals, but return EXACTLY ONE next unresolved output contract. After actual verified UI execution you will receive the latest visible table, current goals and prior completed typed contracts, and can continue."""
)


def single(o):
    if not isinstance(o, dict) or o.get("cell") not in CELLS:
        raise ValueError("output cell")
    q = copy.deepcopy(o)
    q["cell"] = "H2"
    base_validate({"decision": "execute", "outputs": [q]})
    return q


def validate(d, allowed, mode):
    if not isinstance(d, dict):
        raise ValueError("goal object")
    k = d.get("decision")
    if k in ("clarify", "reject"):
        if set(d) != {"decision"}:
            raise ValueError("hold schema")
        return d
    if (
        k != "execute"
        or set(d) != {"decision", "outputs"}
        or not isinstance(d["outputs"], list)
        or not d["outputs"]
    ):
        raise ValueError("execute schema")
    cells = []
    for o in d["outputs"]:
        single(o)
        cells.append(o["cell"])
    if len(set(cells)) != len(cells) or not set(cells).issubset(allowed):
        raise ValueError("unresolved current cells only")
    if mode == "direct" and len(cells) != 1:
        raise ValueError("one next output only")
    if mode == "global" and set(cells) != set(allowed):
        raise ValueError("complete current unresolved output set required")
    return d


def decode(raw, allowed, mode):
    try:
        s = raw.strip()
        if s.startswith("```json\n") and s.endswith("\n```"):
            s = s[8:-4].strip()
        return validate(json.loads(s), set(allowed), mode), None
    except (ValueError, TypeError, KeyError) as exc:
        return None, str(exc)


def compile_one(o, rows):
    q = single(o)
    t = base_compile({"decision": "execute", "outputs": [q]}, rows)[0]
    t["cell"] = o["cell"]
    return t


def same_one(a, b):
    try:
        return a["cell"] == b["cell"] and base_equal(
            {"decision": "execute", "outputs": [single(a)]},
            {"decision": "execute", "outputs": [single(b)]},
        )
    except (TypeError, KeyError, ValueError):
        return False


def packet(rows, goals, versions, contracts, values, pending):
    return json.dumps(
        {
            "visibleHeaders": list(FIELDS),
            "actualVisibleRows": rows,
            "latestUserGoals": [
                {"cell": cell, "text": text, "version": versions[cell]}
                for cell, text in sorted(goals.items())
            ],
            "unresolvedCells": sorted(pending),
            "alreadyVerifiedCurrentContracts": [
                {
                    "cell": c,
                    "version": v["version"],
                    "contract": v["output"],
                    "lastVisibleValue": values.get(c),
                }
                for c, v in sorted(contracts.items())
                if c in values
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
