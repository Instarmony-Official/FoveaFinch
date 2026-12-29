"""Evaluator and parser contracts, no model or held-out case text loaded."""

from .schema import parse, order_parse, textures_parse, compose
from .metrics import score
from .runner_free import verify


def main():
    eq = {"decision": "execute", "slots": [["circle", "plain"]], "noRepeat": False}
    assert parse(
        '{"decision":"execute","slots":[["round","solid"]],"noRepeat":false}'
    ) == (eq, "valid")
    assert parse(
        '{"decision":"execute","slots":[["circle","plain"],["triangle","plain"]],"noRepeat":true}'
    ) == ({"decision": "reject"}, "guard_infeasible")
    assert parse(
        '{"decision":"execute","slots":[["unknown","plain"]],"noRepeat":false}'
    ) == (None, "invalid")
    assert parse(
        '{"decision":"execute","slots":[["circle","plain","plain"]],"noRepeat":false}'
    ) == (None, "invalid")
    assert parse('{"decision":"execute","slots":[["circle","plain"]]}') == (
        None,
        "invalid",
    )
    a = order_parse('{"decision":"execute","order":["circle"],"noRepeat":false}')
    b = textures_parse('{"decision":"execute","slots":[["circle","plain"]]}')
    assert compose(a, b) == (eq, "valid")
    assert compose(
        a, textures_parse('{"decision":"execute","slots":[["square","plain"]]}')
    ) == (None, "disagree")
    assert compose({"decision": "clarify"}, {"decision": "reject"}) == (
        None,
        "disagree",
    )
    base = dict(
        calls=[],
        inputTokens=0,
        outputTokens=0,
        logicalMs=0,
        generationBatchMs=0,
        timingGroup="serial",
        disposition="valid",
    )
    rows = [
        dict(base, actual={"decision": "reject"}, expected=x)
        for x in (eq, eq, {"decision": "clarify"}, {"decision": "reject"})
    ]
    s = score(rows)
    assert (
        s["executeExact"] == s["executeCoverage"] == 0
        and s["allExact"] == 1
        and s["falseExecuteNonExecutable"] == 0
    )
    print(
        "PASS: contract alias, feasibility guard, invalid fail-closed, incompatible projections, all-refusal penalty and 40 frozen hashes",
        verify()["cases"],
    )


if __name__ == "__main__":
    main()
