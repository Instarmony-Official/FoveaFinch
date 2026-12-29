"""No-weight tests of pixel changes, contracts, minimum scope, stale response boundary."""

import json
from .contracts import parse, assignments, candidates, allowed
from .world import DynamicWorld, HEADER
from .perception import see, signature
from .tasks import TASKS


def main():
    assert parse('{"slots":[["circle","plain"]],"adjacent":false}') == (
        (("circle", "plain"),),
        False,
    )
    assert parse('{"slots":[["circle","plain","plain"]],"adjacent":false}') is None
    assert parse('{"slots":[["hexagon","plain"]],"adjacent":false}') is None
    assert parse('{"slots":[["circle","plain"]],"adjacent":0}') is None
    task = TASKS[0]
    w = DynamicWorld(task["seed"], task["events"])
    contract = task["expected"]
    a = see(w.frame(0))
    b = see(w.frame(1.45))
    c = see(w.frame(5.05))
    assert len(a["items"]) == 9 and len(b["items"]) == 8
    assert ("circle", "plain") in signature(a)[0] and (
        "circle",
        "plain",
    ) not in signature(b)[0]
    assert c["ban"] == "dotted"
    assert abs(see(w.frame(3.15))["anchor"] - see(w.frame(3.25))["anchor"]) > 42
    old = list(assignments(contract, 0, a, [])[0])
    assert old == [("triangle", "striped"), ("circle", "plain"), ("square", "dotted")]
    opts, scope = candidates("local", contract, 0, b, [], old)
    assert scope == [1] and all(q[0] == old[0] and q[2] == old[2] for q in opts)
    assert all(old[1] != q[1] for q in opts)
    opts2, scope2 = candidates("whole", contract, 0, b, [], old)
    assert scope2 == [0, 1, 2] and len(opts2) >= len(opts)
    # A returned plan that was valid at t=1.45 can be stale when the ban arrives.
    stale = opts[0]
    assert stale not in assignments(contract, 0, c, [])
    assert not allowed(contract, 1, ("circle", "plain"), c, [old[0]])
    assert not allowed(
        contract, 2, ("square", "dotted"), c, [old[0], ("circle", "striped")]
    )
    print(
        "PASS: strict immutable contract, pixel-only withdrawal/ban/rail change, minimum scope, stale option and guard"
    )


if __name__ == "__main__":
    main()
