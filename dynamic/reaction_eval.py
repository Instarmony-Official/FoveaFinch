"""Phase-offset safety regression: real RGB observations on a 20 Hz stepped watcher.
Event clock offsets are randomized independently of sample boundaries.
No model or simulated model wait used; measures visual change reaction only."""

import random, json, statistics, math
from pathlib import Path
from .world import DynamicWorld
from .perception import see, signature
from .contracts import allowed
from .summary import pct

ROOT = Path(__file__).resolve().parents[1]


def main():
    rng = random.Random(4201)
    rows = []
    for i in range(24):
        at = 1.0 + rng.random() * 0.45
        kind = "remove" if i % 2 == 0 else "ban"
        ev = (
            dict(kind="remove", target=["circle", "plain"], t=at)
            if kind == "remove"
            else dict(kind="ban", pattern="plain", t=at)
        )
        w = DynamicWorld(1501 + i, [ev])
        contract = ((("circle", "plain", "dotted"),), False)
        ticket = ("circle", "plain")

        def watch(t):
            return see(w.frame(t))

        # The last sample prior to event must still authorise the binding.
        before = math.floor(at / 0.05) * 0.05
        if not allowed(contract, 0, ticket, watch(before), []):
            raise AssertionError("bad precondition")
        detected = None
        for k in range(math.ceil(at / 0.05), math.ceil(at / 0.05) + 4):
            t = round(k * 0.05, 8)
            v = watch(t)
            if not allowed(contract, 0, ticket, v, []):
                detected = t
                break
        rows.append(
            dict(
                seed=1501 + i,
                event=ev,
                detectedAt=detected,
                simulatedDetectionMs=round((detected - at) * 1000, 4)
                if detected is not None
                else None,
                oldTicketRejected=detected is not None,
            )
        )
    data = dict(
        samplePeriodMs=50,
        events=24,
        rejected=sum(z["oldTicketRejected"] for z in rows),
        detectionMs=pct(
            [
                z["simulatedDetectionMs"]
                for z in rows
                if z["simulatedDetectionMs"] is not None
            ]
        ),
        rows=rows,
    )
    (ROOT / "proof" / "dynamic-response.json").write_text(
        json.dumps(data, indent=2), encoding="utf8"
    )
    print({k: v for k, v in data.items() if k != "rows"})
    if data["rejected"] != 24:
        raise SystemExit("missed safety change")


if __name__ == "__main__":
    main()
