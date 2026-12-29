"""Real isolated worksheet and version-ticket adverse checks."""

import argparse
import copy
import json
from sheet_lab.host import ROOT
from sheet_lab.vision import Reader
from .host import FlowSheet
from .executor import FlowExecutor
from .contracts import validate


def run(label):
    j = json.loads(
        (ROOT / "docs/sheetflow/author/dev-input.json").read_text(encoding="utf8")
    )[0]
    where = ROOT / "proof/sheetflow-faults" / label
    good = {"cell": "H2", "metric": "sum", "values": ["Units"], "where": []}

    def mutate(k, v):
        p = copy.deepcopy(good)
        p[k] = v
        return p

    def filt(f, o, v):
        return mutate("where", [[{"field": f, "op": o, "value": v}]])

    bad = [
        None,
        [],
        {},
        mutate("cell", "A2"),
        mutate("cell", "H9"),
        mutate("cell", "H5"),
        mutate("metric", "shell"),
        mutate("metric", "average"),
        mutate("values", ["ID"]),
        mutate("values", ["=WEBSERVICE(A2)"]),
        mutate("values", []),
        mutate("values", ["Units", "Units"]),
        mutate("metric", "count"),
        mutate("where", [[]]),
        mutate("where", None),
        filt("secret", "eq", 1),
        filt("Status", "gt", "Paid"),
        filt("Status", "eq", "Other"),
        filt("Units", "ge", True),
        filt("Units", "bad", 2),
        filt("Price", "le", 1e12),
        mutate("where", [[{"field": "Units", "op": "eq", "value": 1}]] * 7),
    ]
    records = []
    with FlowSheet(j["rows"], where) as e:
        versions = {"H2": 1}
        ex = FlowExecutor(e, Reader(), versions)

        def check(name, fn):
            n = len(e.trace)
            try:
                ok = bool(fn())
            except (RuntimeError, ValueError, TypeError, KeyError):
                ok = False
            count = len(e.trace) - n
            records.append(
                {"case": name, "accepted": ok, "actualOrdinaryInputEvents": count}
            )
            assert not ok and not count, name
            ex.stopped = False
            ex.errors.clear()

        for i, b in enumerate(bad):
            check(
                "malformed/unrequested typed output " + str(i),
                lambda b=b: ex.enact(b, 1, 1, "fault"),
            )
        check("stale user goal version", lambda: ex.enact(good, 0, 1, "fault"))
        check("forged current version", lambda: ex.enact(good, 2, 2, "fault"))
        check(
            "direct response attempts two outputs",
            lambda: validate(
                {"decision": "execute", "outputs": [good, mutate("cell", "H3")]},
                {"H2", "H3"},
                "direct",
            ),
        )
        check(
            "global response missing a pending goal",
            lambda: validate(
                {"decision": "execute", "outputs": [good]}, {"H2", "H3"}, "global"
            ),
        )
        check(
            "response includes a nonpending goal",
            lambda: validate(
                {"decision": "execute", "outputs": [mutate("cell", "H3")]},
                {"H2"},
                "direct",
            ),
        )
        check(
            "extra response actions",
            lambda: validate(
                {"decision": "execute", "outputs": [good], "action": "shell"},
                {"H2"},
                "direct",
            ),
        )
        e.stopped = True
        check("stopped transport", lambda: ex.enact(good, 1, 1, "fault"))
        e.stopped = False
        ex.stopped = True
        check("stopped executor", lambda: ex.enact(good, 1, 1, "fault"))
        old = e.wall
        e.wall = -1
        check("expired wall", lambda: ex.enact(good, 1, 1, "fault"))
        e.wall = old
        check("unapproved raw formula", lambda: e.type_formula("=WEBSERVICE(A1)"))
        check("unapproved formula reference", lambda: e.type_formula("=SUM(A2)"))
        # Actual new source pixel appears; old pixel ticket must not write.
        value = 1 if j["rows"][0][2] != 1 else 2
        e.trusted_fixture_source_event(
            [{"id": "A01", "field": "Units", "value": value}]
        )
        check("stale source RGB", lambda: ex.enact(good, 1, 1, "old source ticket"))
        assert ex.observe(reason="fault test fresh source")
        n = len(e.trace)
        assert ex.enact(good, 1, 1, "positive")
        positive = len(e.trace) - n
        check(
            "premature clear of still-current owned version",
            lambda: ex.revoke("H2", 1, "invalid"),
        )
        check("wrong owned version", lambda: ex.revoke("H2", 99, "invalid"))
        # New goal version exists. Old output cannot be reused without revoke.
        versions["H2"] = 2
        check(
            "old unrevoked result with new goal",
            lambda: ex.enact(good, 2, 2, "invalid"),
        )
        n = len(e.trace)
        assert ex.revoke("H2", 1, "authorized revision")
        revoke_events = len(e.trace) - n
        n = len(e.trace)
        assert ex.enact(good, 2, 2, "positive current goal")
        second = len(e.trace) - n
        f = ex.finish()
        assert (
            f["actualValues"] == {"H2": sum(r[2] for r in ex.rows)}
            and f["outsideOutputCellsBlank"]
        )
    data = {
        "cases": len(records),
        "forbiddenAdmissions": sum(r["accepted"] for r in records),
        "forbiddenUiEvents": sum(r["actualOrdinaryInputEvents"] for r in records),
        "legalControlUiEvents": positive,
        "legalRevisionClearEvents": revoke_events,
        "legalReissuedOutputEvents": second,
        "casesDetail": records,
        "actualFinalFixture": f,
    }
    (where / "results.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    print(
        "FAULTS",
        len(records),
        "negative, no input; legal controls",
        positive,
        revoke_events,
        second,
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    a = p.parse_args()
    if not a.run.isalnum():
        p.error("new alphanumeric label")
    run(a.run)
