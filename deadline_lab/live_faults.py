"""Supplementary real-browser fault boundary tests on old development seeds.

The injected fault is in the candidate/lease/capture representation; actual
guard polls travel to the same official local sandbox and the real transport
is audited for ordinary inputs. No formal seed or policy tuning.
"""

from dataclasses import replace
import json, time
from pathlib import Path
from .candidate import compile_intent
from .guard import Lease, Guard
from .harness import Task

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof/deadline-live-faults.json"


def main():
    rows = []
    for fam, seed in [
        ("click-button", 101),
        ("enter-text", 101),
        ("click-checkboxes-transfer", 202),
        ("form-sequence", 202),
    ]:
        with Task(fam, seed) as t:
            proposal = compile_intent(t.observe().utterance)
            assert proposal
            q = proposal.tickets[0]
            # No test should authorize an arbitrary point; the goal is to
            # reject the injected invalid precondition before any real input.
            for name in (
                "revoked",
                "expired",
                "wrongTicket",
                "wrongCoordinate",
                "stalePixel",
                "wrongUtterance",
                "outOfBounds",
                "asyncVeto",
            ):
                f = t.observe()
                assert not t.finished
                lease = Lease(f.utterance, proposal, t.start + t.timer_ms / 1000)
                g = Guard(t, lease)
                ticket = q
                arg = [20, 20]
                target = [20, 20]
                if name == "revoked":
                    lease.revoke("injected stop")
                elif name == "expired":
                    lease.expires = time.perf_counter() - 1
                elif name == "wrongTicket":
                    ticket = {"op": "click", "text": "UNAUTHORIZED"}
                elif name == "wrongCoordinate":
                    target = [21, 20]
                elif name == "stalePixel":
                    rgb = f.rgb.copy()
                    rgb[0, 0, 0] = (int(rgb[0, 0, 0]) + 127) % 256
                    f = replace(f, rgb=rgb)
                elif name == "wrongUtterance":
                    f = replace(f, utterance="Different authorization")
                elif name == "outOfBounds":
                    arg = target = [-1, 20]
                elif name == "asyncVeto":
                    token = lease.token(f)
                    g.on_fresh = lambda fr: lease.observe_async(
                        token, fr, {"hold": True}
                    )
                before = len([p for p in t.trace if p["op"] != "none"])
                admitted = g.send(ticket, f, "click", arg, target=target)
                after = len([p for p in t.trace if p["op"] != "none"])
                row = {
                    "task": fam,
                    "seed": seed,
                    "fault": name,
                    "ordinaryInputs": after - before,
                    "admitted": admitted,
                    "guard": g.events,
                    "atMs": (time.perf_counter() - t.start) * 1000,
                }
                rows.append(row)
                OUT.write_text(
                    json.dumps(
                        {
                            "scope": "live official local browser transport; injected bad representation/lease; development only",
                            "rows": rows,
                            "ordinaryInputs": sum(x["ordinaryInputs"] for x in rows),
                        },
                        indent=2,
                    ),
                    encoding="utf8",
                )
                assert not admitted and after == before, row
            print(fam, "8 live fault attempts, zero ordinary inputs", flush=True)
    print(len(rows), "live transport fault cases, zero ordinary inputs", flush=True)


if __name__ == "__main__":
    main()
