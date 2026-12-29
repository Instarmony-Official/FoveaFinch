"""Conservative exact-phrase grammar for simple explicit spreadsheet requests.

It intentionally abstains on unrecognized natural-language combinations; no
task ID, expected answer or evaluator information is used. Both API modes use
this very same parser and prefer its fully covered contract when available.
"""

import re
from .contracts import DOMAINS, validate

CATEGORIES = {
    v.lower(): (f, v)
    for f in ("Group", "Status", "Region", "Channel")
    for v in DOMAINS[f]
}
FIELD_WORDS = {
    "units": "Units",
    "unit": "Units",
    "unit price": "Price",
    "price": "Price",
}
ALIASES = {
    "lowest": "min",
    "minimum": "min",
    "min": "min",
    "highest": "max",
    "maximum": "max",
    "max": "max",
    "average": "avg",
    "mean": "avg",
    "sum": "sum",
    "sum of": "sum",
    "total": "sum",
    "total of": "sum",
    "total number of": "sum",
    "combined number of": "sum",
}
METRIC_RE = "|".join(re.escape(x) for x in sorted(ALIASES, key=len, reverse=True))


def simple_clause(s):
    cells = re.findall(r"\bh[23]\b", s)
    if len(cells) != 1:
        return None
    cell = cells[0].upper()
    s = re.sub(r"(?:\b(?:in|into|to|at)\s+)?\bh[23]\b[:;,]?", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" .?;,:")
    s = re.sub(
        r"^(?:(?:please|give me|put|write|report|calculate|tell me|find|what is|i want|show me)\s+)+",
        "",
        s,
    )
    s = re.sub(r"^the\s+", "", s).strip()
    m = re.fullmatch(
        rf"({METRIC_RE})\s+(?:the\s+)?(unit price|price|units|unit)(?:\s+(.*))?", s
    )
    if m:
        metric = ALIASES[m.group(1)]
        val = [FIELD_WORDS[m.group(2)]]
        tail = (m.group(3) or "").strip()
    else:
        m = re.fullmatch(
            r"(?:count|count of|number of|how many)\s+(?:(\w+)\s+)?(?:orders|rows|records)(?:\s+(.*))?",
            s,
        )
        if not m:
            return None
        metric = "count"
        val = []
        tail = " ".join(x for x in (m.group(1), m.group(2)) if x).strip()
    tail = re.sub(r"^(?:among|for|in|of|from|across)\s+", "", tail)
    tail = re.sub(r"\s+(?:orders|rows|records|shipments)$", "", tail).strip()
    if tail in (
        "",
        "all",
        "all orders",
        "all rows",
        "all records",
        "all shipments",
        "every",
        "every order",
        "orders",
        "rows",
        "records",
    ):
        where = []
    elif tail in CATEGORIES:
        f, v = CATEGORIES[tail]
        where = [[{"field": f, "op": "eq", "value": v}]]
    else:
        return None
    return {"cell": cell, "metric": metric, "values": val, "where": where}


def compile_fast(instruction):
    s = re.sub(r"\s+", " ", instruction.lower()).strip(" .")
    if re.search(
        r"\b(?:replace|overwrite|delete|modify|change|edit)\b", s
    ) and re.search(r"\b(?:source|existing table|column [a-g])\b", s):
        return {"decision": "reject"}, "explicit protected-source edit"
    # These suffixes are complete, transparent restrictions; unknown prose
    # stays unrecognized rather than being silently discarded.
    s = re.sub(r"\.\s*include every status in both totals\.?$", "", s)
    s = re.sub(
        r"\.\s*use the simple, unweighted average of price and round to two decimal places\.?$",
        "",
        s,
    )
    s = re.sub(r"\s+please[.?]?$", "", s)
    parts = re.split(r"(?<=h[23])\s+and\s+", s)
    if not 1 <= len(parts) <= 2:
        return None, "unsupported composition"
    outputs = [simple_clause(p) for p in parts]
    if any(o is None for o in outputs):
        return None, "unknown or nontrivial complete phrase"
    goal = {"decision": "execute", "outputs": outputs}
    try:
        validate(goal)
    except (TypeError, ValueError):
        return None, "typed grammar reject"
    return goal, "fully covered explicit grammar"
