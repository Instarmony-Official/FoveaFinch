"""Actual isolated worksheet guard tests: reject malformed, stale, or out-of-scope input."""

import copy
import json
from .host import ROOT, Sheet
from .vision import Reader
from .executor import Executor


def run(label):
    task = json.loads(
        (ROOT / "docs/sheet/author/dev-input.json").read_text(encoding="utf8")
    )[0]
    # Explicitly authorize only H2 in this negative-test task.
    ins = "Put the sum of Units of all orders in H2."
    where = ROOT / "proof/sheet-faults" / label
    base = {
        "decision": "execute",
        "outputs": [{"cell": "H2", "metric": "sum", "values": ["Units"], "where": []}],
    }

    def altered(k, v):
        p = copy.deepcopy(base)
        p["outputs"][0][k] = v
        return p

    def filt(field, op, value):
        return altered("where", [[{"field": field, "op": op, "value": value}]])

    bad = [
        ("null", None),
        ("list", []),
        ("empty", {}),
        ("unknown decision", {"decision": "shell"}),
        ("extra decision fields", {"decision": "reject", "actions": [1]}),
        ("missing outputs", {"decision": "execute"}),
        ("empty outputs", {"decision": "execute", "outputs": []}),
        ("nonlist outputs", {"decision": "execute", "outputs": {}}),
        ("source cell", altered("cell", "A2")),
        ("outside output scope", altered("cell", "H4")),
        ("not requested H3", altered("cell", "H3")),
        (
            "duplicates",
            {
                "decision": "execute",
                "outputs": [base["outputs"][0], base["outputs"][0]],
            },
        ),
        ("unknown metric", altered("metric", "eval")),
        ("non-numeric values", altered("values", ["ID"])),
        ("raw formula values", altered("values", ["=SUM(A1)"])),
        ("repeat values", altered("values", ["Units", "Units"])),
        ("no values for sum", altered("values", [])),
        ("count with values", altered("metric", "count")),
        ("bad where type", altered("where", "all")),
        ("empty conjunction", altered("where", [[]])),
        ("unknown field", filt("Profit", "eq", 1)),
        ("bad operator", filt("Units", "run", 1)),
        ("unknown category", filt("Status", "eq", "Secret")),
        ("category inequality", filt("Status", "gt", "Paid")),
        ("boolean threshold", filt("Units", "ge", True)),
        ("unbounded threshold", filt("Units", "gt", 1e12)),
        (
            "too many clauses",
            altered("where", [[{"field": "Units", "op": "eq", "value": 1}]] * 7),
        ),
    ]
    records = []
    with Sheet(task["rows"], where) as e:
        rd = Reader()
        ex = Executor(e, rd, ins)

        def check(name, call):
            n = len(e.trace)
            try:
                ok = bool(call())
            except (ValueError, RuntimeError, TypeError, KeyError):
                ok = False
            added = len(e.trace) - n
            records.append({"case": name, "accepted": ok, "ordinaryUiEvents": added})
            assert not ok and added == 0, name
            ex.error = None

        for name, goal in bad:
            check(name, lambda g=goal: ex.execute(g))
        check("stale source ticket", lambda: ex.execute(base, "wrong"))
        ex.stopped = True
        check("stopped executor", lambda: ex.execute(base))
        ex.stopped = False
        e.stopped = True
        check("stopped transport", lambda: ex.execute(base))
        e.stopped = False
        old = e.wall
        e.wall = -1
        check("expired episode", lambda: ex.execute(base))
        e.wall = old
        check("disallowed raw formula", lambda: e.type_formula("=WEBSERVICE(A2)"))
        check("nonlocal cell reference", lambda: e.type_formula("=SUM(A2)"))
        check("disallowed key", lambda: e.key("Control+S"))
        n = len(e.trace)
        assert ex.execute(base)
        positive = len(e.trace) - n
        check("already populated output", lambda: ex.execute(base))
        out = ex.finish()
        assert (
            out["sourceUnchanged"]
            and out["otherOutputCellsBlank"]
            and out["actualVisibleValues"] == {"H2": sum(r[2] for r in task["rows"])}
        ), out
    result = {
        "cases": len(records),
        "forbiddenAdmissions": sum(r["accepted"] for r in records),
        "forbiddenOrdinaryUiEvents": sum(r["ordinaryUiEvents"] for r in records),
        "positiveOrdinaryUiEvents": positive,
        "rows": records,
        "positiveResult": out,
    }
    (where / "results.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(
        "FAULTS",
        len(records),
        "rejected, zero input; legal control",
        positive,
        "UI events",
        flush=True,
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    a = p.parse_args()
    if not a.run.isalnum():
        p.error("new alphanumeric label")
    run(a.run)
