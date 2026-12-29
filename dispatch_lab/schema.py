"""The frozen high-level contract semantics. No scene/evaluator imports."""

import json

CATS = ("leaf", "star", "water")
IDS = tuple("ABCDEFGH")
OBJECTIVES = ("max_value", "min_energy")
KEYS = {"decision", "count", "reserve", "categories", "required", "before", "objective"}


def decode(text):
    try:
        if not isinstance(text, str):
            return None
        text = text.strip()
        if text.startswith("```json\n") and text.endswith("\n```"):
            text = text[8:-4].strip()
        return json.loads(text)
    except (ValueError, TypeError):
        return None


def normalize(obj):
    if not isinstance(obj, dict):
        return None, "invalid"
    d = obj.get("decision")
    if d in ("clarify", "reject"):
        return (
            ({"decision": d}, "valid")
            if set(obj) == {"decision"}
            else (None, "invalid")
        )
    if d != "execute" or set(obj) != KEYS:
        return None, "invalid"
    count, reserve = obj["count"], obj["reserve"]
    if (
        type(count) is not int
        or not 1 <= count <= 3
        or type(reserve) is not int
        or not 0 <= reserve <= 4
    ):
        return None, "invalid"
    categories, required, before = obj["categories"], obj["required"], obj["before"]
    if (
        not isinstance(categories, list)
        or not categories
        or not all(isinstance(x, str) and x in CATS for x in categories)
        or len(set(categories)) != len(categories)
    ):
        return None, "invalid"
    if (
        not isinstance(required, list)
        or not all(isinstance(x, str) and x in IDS for x in required)
        or len(set(required)) != len(required)
        or len(required) > count
    ):
        return None, "guard_infeasible"
    if not isinstance(before, list) or any(
        not isinstance(x, list)
        or len(x) != 2
        or any(y not in required for y in x)
        or x[0] == x[1]
        for x in before
    ):
        return None, "guard_infeasible"
    pairs = sorted(tuple(p) for p in before)
    if len(set(pairs)) != len(pairs):
        return None, "invalid"
    # Check the graph using a topological deletion, not a board oracle.
    pending = set(required)
    edges = set(pairs)
    while pending:
        free = {
            x for x in pending if not any(b == x and a in pending for a, b in edges)
        }
        if not free:
            return None, "guard_infeasible"
        pending -= free

    # Normalize semantically redundant transitive edges in a DAG, e.g.
    # A<B, B<C already entails A<C. Do not reward/penalize equivalent sets.
    def reaches(start, goal, remaining):
        visited = {start}
        while True:
            nxt = visited | {b for a, b in remaining if a in visited}
            if goal in nxt:
                return True
            if nxt == visited:
                return False
            visited = nxt

    pairs = [(a, b) for a, b in pairs if not reaches(a, b, edges - {(a, b)})]
    if obj["objective"] not in OBJECTIVES:
        return None, "invalid"
    return dict(
        decision="execute",
        count=count,
        reserve=reserve,
        categories=[x for x in CATS if x in categories],
        required=sorted(required),
        before=[list(p) for p in pairs],
        objective=obj["objective"],
    ), "valid"


def parse(text):
    return normalize(decode(text))


def action(text):
    d = decode(text)
    if not isinstance(d, dict):
        return None
    if d.get("op") in ("wait", "done") and set(d) == {"op"}:
        return d
    if d.get("op") == "work" and set(d) == {"op", "id"} and d.get("id") in IDS:
        return d
    return None
