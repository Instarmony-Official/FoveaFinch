"""Bounded mission-language grammar and typed order constraints.

Only the mission string is accepted. Independent model proposals must have the
same schema, exact visible user-grounded object descriptions, and approved
ordering; no plan may contain coordinates, steps, reward, or hidden IDs.
"""

from dataclasses import dataclass
import re

COLORS = {"red", "green", "blue", "purple", "yellow", "grey"}
KINDS = {"ball", "box", "key", "door"}
LOCS = {"", "front", "behind", "left", "right"}
VERBS = {"goto", "pickup", "open", "putnext"}
LOC_TEXT = {
    "in front of you": "front",
    "behind you": "behind",
    "on your left": "left",
    "on your right": "right",
}
REF = r"(?:a|the)\s+(?:(red|green|blue|purple|yellow|grey)\s+)?(ball|box|key|door)(?:\s+(in front of you|behind you|on your left|on your right))?"


def ref(m, idx=1):
    return {
        "color": m[idx] or "",
        "kind": m[idx + 1],
        "loc": LOC_TEXT.get(m[idx + 2], ""),
    }


def leaf(s):
    m = re.fullmatch(r"(go to|pick up|open)\s+" + REF, s)
    if m:
        op = {"go to": "goto", "pick up": "pickup", "open": "open"}[m[1]]
        a = ref(m, 2)
        if op == "open" and a["kind"] != "door":
            return None
        if op == "pickup" and a["kind"] == "door":
            return None
        return {"op": op, "a": a}
    m = re.fullmatch(r"put\s+" + REF + r"\s+next to\s+" + REF, s)
    if m:
        a, b = ref(m), ref(m, 4)
        if a["kind"] == "door":
            return None
        return {"op": "putnext", "a": a, "b": b}
    return None


@dataclass(frozen=True)
class Contract:
    goals: tuple
    before: tuple

    def json(self):
        return {"goals": list(self.goals), "before": [list(x) for x in self.before]}


def compile_intent(mission):
    if not isinstance(mission, str) or not 1 <= len(mission) <= 512:
        return None
    s = mission.strip().lower().rstrip(".")
    goals = []
    edges = []

    def parse(text):
        # BabyAI documented sequence, conjunction, atomic action grammar.
        # Compose precedence constraints, do not invent a fixed order for AND.
        for sep, reverse, ordered in (
            (" after you ", True, True),
            (", then ", False, True),
            (" then ", False, True),
            (" and ", False, False),
        ):
            if sep in text:
                a, b = text.split(sep, 1)
                left = parse(a.strip())
                right = parse(b.strip())
                if left is None or right is None:
                    return None
                if ordered:
                    first, second = (right, left) if reverse else (left, right)
                    edges.extend((x, y) for x in first for y in second)
                return left + right
        goal = leaf(text)
        if not goal:
            return None
        i = len(goals)
        goals.append(goal)
        return [i]

    ids = parse(s)
    if ids is None or not 1 <= len(goals) <= 6:
        return None
    return Contract(tuple(goals), tuple(sorted(set(edges))))


def validate(x):
    if not isinstance(x, dict) or set(x) != {"goals", "before"}:
        return None
    goals = x["goals"]
    edges = x["before"]
    if (
        not isinstance(goals, list)
        or not 1 <= len(goals) <= 6
        or not isinstance(edges, list)
    ):
        return None

    def validref(r):
        return (
            isinstance(r, dict)
            and set(r) == {"kind", "color", "loc"}
            and r["kind"] in KINDS
            and r["color"] in COLORS | {""}
            and r["loc"] in LOCS
        )

    for g in goals:
        if not isinstance(g, dict) or g.get("op") not in VERBS:
            return None
        op = g["op"]
        if set(g) != {"op", "a"} | (
            {"b"} if op == "putnext" else set()
        ) or not validref(g["a"]):
            return None
        if op == "putnext" and (not validref(g["b"]) or g["a"]["kind"] == "door"):
            return None
        if op == "open" and g["a"]["kind"] != "door":
            return None
        if op == "pickup" and g["a"]["kind"] == "door":
            return None
    if any(
        not isinstance(e, list)
        or len(e) != 2
        or any(type(i) != int or not 0 <= i < len(goals) for i in e)
        or e[0] == e[1]
        for e in edges
    ):
        return None
    dep = {i: set(a for a, b in edges if b == i) for i in range(len(goals))}
    done = set()
    for _ in goals:
        ready = [i for i in dep if i not in done and dep[i] <= done]
        if not ready:
            return None
        done.add(ready[0])
    return Contract(tuple(goals), tuple(sorted(set(tuple(e) for e in edges))))


def equivalent(proposal, authorized):
    # Match exact descriptions + partial-order transitive closure even when
    # the model reorders the list of equivalent conjunction tasks.
    import itertools

    if not proposal or not authorized or len(proposal.goals) != len(authorized.goals):
        return False
    n = len(authorized.goals)

    def closure(edges):
        es = set(edges)
        while True:
            new = es | {(a, d) for a, b in es for c, d in es if b == c}
            if new == es:
                return es
            es = new

    for perm in itertools.permutations(range(n)):
        if all(proposal.goals[i] == authorized.goals[perm[i]] for i in range(n)):
            if closure([(perm[a], perm[b]) for a, b in proposal.before]) == closure(
                authorized.before
            ):
                return True
    return False
