"""Generic finite contract and immutable scope selection, unrelated to the world."""

import itertools, json

SHAPES = ("circle", "triangle", "square")
PATTERNS = ("plain", "striped", "dotted")


def parse(text):
    try:
        d = json.loads(text)
        if (
            not isinstance(d, dict)
            or set(d) != {"slots", "adjacent"}
            or type(d["adjacent"]) is not bool
        ):
            return None
        slots = d["slots"]
        if not isinstance(slots, list) or not 1 <= len(slots) <= 4:
            return None
        norm = []
        for s in slots:
            if (
                not isinstance(s, list)
                or not 2 <= len(s) <= 4
                or s[0] not in SHAPES
                or any(p not in PATTERNS for p in s[1:])
                or len(set(s[1:])) != len(s) - 1
            ):
                return None
            norm.append(tuple(s))
        # Frozen representation prevents an in-flight repair from rewriting user intent.
        return (tuple(norm), d["adjacent"])
    except (TypeError, ValueError, KeyError):
        return None


def visible(v):
    return {(i["shape"], i["pattern"]) for i in v["items"]}


def allowed(contract, idx, target, v, past):
    slots, adj = contract
    return bool(
        target
        and v["safe"]
        and target[0] == slots[idx][0]
        and target[1] in slots[idx][1:]
        and target[1] != v["ban"]
        and tuple(target) in visible(v)
        and (not adj or not past or past[-1][1] != target[1])
    )


def assignments(contract, start, v, past):
    slots, adj = contract
    present = visible(v)
    if not v["safe"]:
        return []
    opts = [
        [(s[0], p) for p in s[1:] if p != v["ban"] and (s[0], p) in present]
        for s in slots[start:]
    ]
    out = []
    for seq in itertools.product(*opts):
        combined = list(past) + list(seq)
        if adj and any(a[1] == b[1] for a, b in zip(combined, combined[1:])):
            continue
        out.append(tuple(seq))
    return sorted(
        out,
        key=lambda seq: tuple(
            slots[start + i][1:].index(x[1]) for i, x in enumerate(seq)
        ),
    )


def diff_scope(old, new, start):
    return tuple(start + i for i, (a, b) in enumerate(zip(old, new)) if a != b)


def candidates(mode, contract, start, v, past, plan):
    options = assignments(contract, start, v, past)
    if not options:
        return [], []
    old = tuple(plan[start:])
    if mode in ("whole", "symbolic"):
        return options, list(range(start, len(plan)))
    # Find the smallest set of mutable slots that can restore feasibility, given
    # completed slots and all global hard constraints. Break equal-sized scopes by
    # the best preference-ranked feasible candidate, then preserve that scope.
    k = min(len(diff_scope(old, a, start)) for a in options)
    best = next(a for a in options if len(diff_scope(old, a, start)) == k)
    scope = diff_scope(old, best, start)
    subset = [a for a in options if set(diff_scope(old, a, start)).issubset(scope)]
    return subset, list(scope)
