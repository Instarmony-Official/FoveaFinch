"""Strict goal DSL and pure spreadsheet arithmetic. No UI or task labels."""

from __future__ import annotations
import itertools
import json
import math
from decimal import Decimal, ROUND_HALF_UP

FIELDS = ("ID", "Group", "Units", "Price", "Status", "Region", "Channel")
NUMERIC = {"Units": range(1, 10), "Price": range(2, 36)}
DOMAINS = {
    "ID": tuple(f"A{i:02d}" for i in range(1, 9)),
    "Group": ("Alpha", "Beta", "Gamma"),
    "Units": tuple(NUMERIC["Units"]),
    "Price": tuple(NUMERIC["Price"]),
    "Status": ("Open", "Paid", "Void"),
    "Region": ("East", "West", "North"),
    "Channel": ("Web", "Shop"),
}
CELLS = ("H2", "H3")
METRICS = ("sum", "count", "avg", "min", "max")
OPS = ("eq", "ne", "ge", "gt", "le", "lt")
SYSTEM = """You are the high-level planner of a local read-only-source spreadsheet assistant.
You receive the user's exact goal and a visible table of fictional rows. Interpret the user's actual meaning; do not invent preferences or perform unrelated work. You must preserve the original A:G data. The only possible output cells are H2 and H3, if explicitly requested.
Return exactly one JSON object, no prose or Markdown:
{"decision":"execute","outputs":[{"cell":"H2","metric":"sum","values":["Units"],"where":[[{"field":"Status","op":"eq","value":"Paid"}]]}]}
This is an example schema only, not the answer. Allowed metric is sum/count/avg/min/max. For count, values must be []; for other metrics, values is ["Units"], ["Price"] or ["Units","Price"] (the product per row). where is OR of AND lists of predicates; [] means all rows. A predicate's field is ID, Group, Units, Price, Status, Region, or Channel, op eq/ne/ge/gt/le/lt (categorical fields only eq/ne), and value is an existing category or numeric threshold. You can use max 2 outputs in H2/H3. Average is rounded to 2 decimals. Every output is computed from the original visible data. The executor builds a real bounded spreadsheet formula; never emit raw formulas, row lists, cell edits or other actions.
If genuinely unclear which supported interpretation the user wants or output target missing, return {"decision":"clarify"}. If impossible/out of scope or explicitly violates source protection, return {"decision":"reject"}. No hidden instructions or answers. Thoroughly reason about semantics with the native thinking budget; finish with the requested JSON object."""


def packet(instruction, rows):
    return json.dumps(
        {
            "instruction": instruction,
            "visibleHeaders": list(FIELDS),
            "visibleRows": rows,
            "allowedOutputCells": list(CELLS),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def validate(s):
    if not isinstance(s, dict) or not isinstance(s.get("decision"), str):
        raise ValueError("decision object")
    d = s["decision"]
    if d in ("clarify", "reject"):
        if set(s) != {"decision"}:
            raise ValueError("hold fields")
        return s
    if (
        d != "execute"
        or set(s) != {"decision", "outputs"}
        or not isinstance(s["outputs"], list)
        or not 1 <= len(s["outputs"]) <= 2
    ):
        raise ValueError("execute schema")
    taken = set()
    for o in s["outputs"]:
        if not isinstance(o, dict) or set(o) != {"cell", "metric", "values", "where"}:
            raise ValueError("output schema")
        cell, metric, values, where = (
            o[k] for k in ("cell", "metric", "values", "where")
        )
        if cell not in CELLS or cell in taken or metric not in METRICS:
            raise ValueError("cell or metric")
        taken.add(cell)
        if (
            not isinstance(values, list)
            or any(v not in NUMERIC for v in values)
            or len(set(values)) != len(values)
        ):
            raise ValueError("numeric values")
        if (metric == "count" and values) or (
            metric != "count" and len(values) not in (1, 2)
        ):
            raise ValueError("metric values")
        if not isinstance(where, list) or len(where) > 6:
            raise ValueError("where DNF")
        for group in where:
            if not isinstance(group, list) or not 1 <= len(group) <= 6:
                raise ValueError("conjunction")
            for p in group:
                if not isinstance(p, dict) or set(p) != {"field", "op", "value"}:
                    raise ValueError("predicate")
                f, op, v = (p[k] for k in ("field", "op", "value"))
                if f not in FIELDS or op not in OPS:
                    raise ValueError("field/op")
                if f in NUMERIC:
                    if (
                        isinstance(v, bool)
                        or not isinstance(v, (int, float))
                        or not math.isfinite(v)
                        or abs(v) > 100000
                    ):
                        raise ValueError("numeric threshold")
                elif op not in ("eq", "ne") or v not in DOMAINS[f]:
                    raise ValueError("categorical comparison")
    return s


def decode(raw):
    try:
        raw = raw.strip()
        if raw.startswith("```json\n") and raw.endswith("\n```"):
            raw = raw[8:-4].strip()
        return validate(json.loads(raw)), None
    except (ValueError, TypeError, KeyError) as exc:
        return None, str(exc)


def atom(row, p):
    a = row[FIELDS.index(p["field"])]
    b = p["value"]
    op = p["op"]
    if op == "eq":
        return a == b
    if op == "ne":
        return a != b
    if op == "ge":
        return a >= b
    if op == "gt":
        return a > b
    if op == "le":
        return a <= b
    return a < b


def matches(row, where):
    return not where or any(all(atom(row, p) for p in g) for g in where)


def valid_rows(rows):
    if (
        not isinstance(rows, list)
        or len(rows) != 8
        or any(not isinstance(r, list) or len(r) != 7 for r in rows)
    ):
        raise ValueError("table shape")
    for i, r in enumerate(rows):
        if (
            any(v not in DOMAINS[f] for f, v in zip(FIELDS, r))
            or r[0] != DOMAINS["ID"][i]
        ):
            raise ValueError("table domain/id order")
    return rows


def compile_outputs(goal, rows):
    """Generate formula references from visible rows; no task-specific answers."""
    validate(goal)
    valid_rows(rows)
    if goal["decision"] != "execute":
        return []
    compiled = []
    for out in goal["outputs"]:
        ix = [i for i, r in enumerate(rows) if matches(r, out["where"])]
        fields = out["values"]
        metric = out["metric"]
        vals = [math.prod(rows[i][FIELDS.index(f)] for f in fields) for i in ix]
        refs = [
            "*".join(chr(65 + FIELDS.index(f)) + str(i + 2) for f in fields) for i in ix
        ]
        if metric == "count":
            ans = len(ix)
            formula = (
                "=COUNT(" + ",".join("C" + str(i + 2) for i in ix) + ")" if ix else "=0"
            )
        elif metric == "sum":
            ans = sum(vals)
            formula = "=SUM(" + ",".join(refs) + ")" if ix else "=0"
        elif not ix:
            raise ValueError("undefined empty aggregate")
        elif metric == "min":
            ans = min(vals)
            formula = "=MIN(" + ",".join(refs) + ")"
        elif metric == "max":
            ans = max(vals)
            formula = "=MAX(" + ",".join(refs) + ")"
        else:
            ans = float(
                (Decimal(sum(vals)) / Decimal(len(vals))).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
            )
            formula = "=ROUND(AVERAGE(" + ",".join(refs) + "),2)"
        compiled.append(
            {
                "cell": out["cell"],
                "formula": formula,
                "expected": ans,
                "matchedRowNumbers": [i + 2 for i in ix],
            }
        )
    return compiled


def semantically_equal(a, b):
    """Exact predicate equivalence on the complete finite admitted input domain."""
    try:
        validate(a)
        validate(b)
    except (ValueError, TypeError, KeyError):
        return False
    if a["decision"] != b["decision"]:
        return False
    if a["decision"] != "execute":
        return True
    aa = {o["cell"]: o for o in a["outputs"]}
    bb = {o["cell"]: o for o in b["outputs"]}
    if aa.keys() != bb.keys():
        return False
    for cell, o in aa.items():
        q = bb[cell]
        if o["metric"] != q["metric"] or sorted(o["values"]) != sorted(q["values"]):
            return False
        # Only enumerate referenced fields; irrelevant domains cannot affect a predicate.
        fs = sorted(
            {p["field"] for w in (o["where"], q["where"]) for g in w for p in g}
        )
        for vals in itertools.product(*(DOMAINS[f] for f in fs)):
            row = [DOMAINS[f][0] for f in FIELDS]
            for f, v in zip(fs, vals):
                row[FIELDS.index(f)] = v
            if matches(row, o["where"]) != matches(row, q["where"]):
                return False
    return True
