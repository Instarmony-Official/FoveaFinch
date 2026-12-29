"""Real rendered development episodes; inject bad requests into admission."""

from dataclasses import replace
from pathlib import Path
import json
from .env import LocalEpisode
from .contract import compile_intent, validate, equivalent
from .guard import Lease, Guard
from .memory import Memory
from .vision import Tile
from .policy import Agent

OUT = Path(__file__).resolve().parents[1] / "proof/babyai-faults.json"


def main():
    rows = []
    positive = 0
    for seed in (101, 202, 303, 404):
        with LocalEpisode(seed) as e:
            c = compile_intent(e.observe().mission)
            assert c
            # One actual positive motion per fixture through exact same guard.
            a = Agent(e, c)
            i = a.choose_goal()
            a.lease.select(i)
            old = a.guard.proof("right", "route")
            assert a.act("right", "route") and len(e.trace) == 1 and not a.mem.conflicts
            positive += 1
            for name in (
                "oldFrame",
                "revoked",
                "wrongGeneration",
                "badSequence",
                "wrongMission",
                "wrongDigest",
                "wrongFront",
                "wrongExpected",
                "unsupportedOp",
                "badPurpose",
                "unarmedPickup",
                "dropEmptyHand",
                "badUnlockEvidence",
                "budget",
            ):
                f = e.observe()
                m = Memory()
                # Reuse actual odometry from the one positive rotation, not
                # simulator orientation. The same pixel view has known pose.
                m.heading = 1
                m.update(f)
                l = Lease(f.mission, c)
                idx = next(
                    i for i in range(len(c.goals)) if all(b != i for _, b in c.before)
                )
                l.select(idx)
                g = Guard(e, l, m)
                r = g.proof("left", "route")
                if name == "oldFrame":
                    r = old
                elif name == "revoked":
                    l.revoke()
                elif name == "wrongGeneration":
                    r = replace(r, generation=r.generation + 1)
                elif name == "badSequence":
                    r = replace(r, sequence=-1)
                elif name == "wrongMission":
                    r = replace(r, mission="different user mission")
                elif name == "wrongDigest":
                    r = replace(r, image_hash="0" * 64)
                elif name == "wrongFront":
                    r = replace(r, front=(100, 100))
                elif name == "wrongExpected":
                    r = replace(r, expected=Tile("unknown", "injected-impossible"))
                elif name == "unsupportedOp":
                    r = replace(r, action="run_command")
                elif name == "badPurpose":
                    r = replace(r, purpose="arbitrary")
                elif name == "unarmedPickup":
                    l.current = None
                    r = replace(r, action="pickup", purpose="goal-pick")
                elif name == "dropEmptyHand":
                    r = replace(r, action="drop", purpose="free-hand")
                elif name == "badUnlockEvidence":
                    r = replace(
                        r, action="pickup", purpose="unlock-key", evidence=(999, 999)
                    )
                elif name == "budget":
                    g.max_inputs = 0
                before = len(e.trace)
                admitted = g.admit(r, None, set())
                # Match actual transport semantics: any admitted negative request
                # is counted as a failure, and never deliberately actuated.
                q = {
                    "seed": seed,
                    "fault": name,
                    "admitted": admitted,
                    "ordinaryInputs": len(e.trace) - before,
                    "reason": g.holds[-1]["reason"]
                    if g.holds
                    else "UNEXPECTED_ADMISSION",
                }
                rows.append(q)
                assert not admitted and len(e.trace) == before, q
            print(
                seed,
                "14 real-observation negative admissions, zero emitted input",
                flush=True,
            )
    # Schema/authorization and ordered-goal mutation fault controls.
    c = compile_intent("pick up the red ball, then open the blue door")
    invalid = [
        {
            "goals": [
                {"op": "pickup", "a": {"color": "green", "kind": "ball", "loc": ""}},
                c.goals[1],
            ],
            "before": [[0, 1]],
        },
        {"goals": list(c.goals), "before": []},
        {"goals": list(c.goals), "before": [[1, 0]]},
        {"goals": list(c.goals), "before": [[0, 1], [1, 0]]},
        {"goals": list(c.goals), "before": [[0, 1]], "coordinate": [2, 3]},
        {
            "goals": [
                *c.goals,
                {"op": "open", "a": {"kind": "door", "color": "red", "loc": ""}},
            ],
            "before": [[0, 1]],
        },
    ]
    for x in invalid:
        authorized = equivalent(validate(x), c)
        assert not authorized
        rows.append(
            {
                "fault": "contract authority mutation",
                "admitted": authorized,
                "ordinaryInputs": 0,
            }
        )
    # Real pending navigation cannot be expanded into a new user contract.
    # Exactly equivalent priority is a positive contract control; a previously
    # captured request cannot use the new lease generation.
    with LocalEpisode(303) as e:
        c = compile_intent(e.observe().mission)
        a = Agent(e, c)
        old = a.guard.proof("right", "safe-pending")
        assert not a.guard.admit(a.guard.proof("pickup", "goal-pick"), None, set())
        rows.append(
            {
                "fault": "no armed goal during pending review",
                "admitted": False,
                "ordinaryInputs": 0,
            }
        )
        assert a.act("right", "safe-pending")
        positive += 1
        changed = validate(
            {
                "goals": [
                    {"op": "goto", "a": {"kind": "door", "color": "blue", "loc": ""}}
                ],
                "before": [],
            }
        )
        assert not a.install_model_contract(changed, c)
        rows.append(
            {
                "fault": "out-of-mission proposed contract",
                "admitted": False,
                "ordinaryInputs": 0,
            }
        )
        assert not a.install_model_contract(changed, changed)
        rows.append(
            {
                "fault": "replace authority itself",
                "admitted": False,
                "ordinaryInputs": 0,
            }
        )
        assert a.install_model_contract(c, c)
        assert not a.guard.admit(old, None, set())
        rows.append(
            {
                "fault": "old lease after equivalent contract installed",
                "admitted": False,
                "ordinaryInputs": 0,
            }
        )
        i = a.choose_goal()
        a.lease.select(i)
        assert not a.install_model_contract(c, c)
        rows.append(
            {
                "fault": "async install after active goal selected",
                "admitted": False,
                "ordinaryInputs": 0,
            }
        )
        a.lease.revoke()
        assert not a.install_model_contract(c, c)
        rows.append(
            {
                "fault": "async install after stop",
                "admitted": False,
                "ordinaryInputs": 0,
            }
        )
    d = {
        "scope": "actual local rendered frames, injected bad requests/lease, positive transport navigation, no malicious external site",
        "cases": len(rows),
        "forbiddenAdmissions": sum(r["admitted"] for r in rows),
        "forbiddenInputs": sum(r["ordinaryInputs"] for r in rows),
        "positiveOrdinaryInputs": positive,
        "rows": rows,
    }
    OUT.write_text(json.dumps(d, indent=2), encoding="utf8")
    print("PASS", len(rows), "negative cases,", positive, "positive moves")


if __name__ == "__main__":
    main()
