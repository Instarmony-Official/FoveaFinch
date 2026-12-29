"""All six fixed development seeds with independently reviewed mission-only contracts."""

import argparse, json, time
from pathlib import Path
from PIL import Image
from .env import LocalEpisode
from .contract import validate
from .policy import Agent

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "proof/babyai-gate"


def save_frames(where, images):
    where.mkdir(exist_ok=True, parents=True)
    timeline = []
    for i, (at, op, rgb) in enumerate(images):
        name = f"frame-{i:03}.png"
        Image.fromarray(rgb).save(where / name)
        timeline.append({"file": name, "atMs": at, "action": op})
    (where / "timeline.json").write_text(
        json.dumps(timeline, indent=2), encoding="utf8"
    )


def trial(row, where):
    seed = row["seed"]
    contract = validate(row["contract"])
    if contract is None:
        raise RuntimeError("bad reviewed contract")
    with LocalEpisode(seed) as e:
        if e.observe().mission != row["mission"]:
            raise RuntimeError("mission changed")
        a = Agent(e, contract)
        reason = a.run()
        result = e.result()
        data = {
            "seed": seed,
            "mission": row["mission"],
            "reviewedContract": row["contract"],
            "reason": reason,
            "success": result["success"],
            "result": result,
            "initialShape": list(e.images[0][2].shape),
            "admitted": a.guard.admitted,
            "holds": a.guard.holds,
            "completedGoals": sorted(a.lease.completed),
            "actionHistory": a.history,
            "relativeMap": [
                {"coord": list(p), **t.__dict__} for p, t in sorted(a.mem.tiles.items())
            ],
            "localizationConflicts": a.mem.conflicts,
            "visionMs": a.vision_ms,
            "blockedDoors": [list(p) for p in sorted(a.blocked)],
        }
        save_frames(where / str(seed), e.images)
        print(
            seed,
            result["success"],
            result["nativeReward"],
            result["stepCount"],
            reason,
            data["completedGoals"],
            flush=True,
        )
        return data


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--label", required=True)
    a = p.parse_args()
    if not a.label.isalnum():
        raise RuntimeError("label")
    where = OUT / a.label
    where.mkdir(exist_ok=False, parents=True)
    reg = json.loads(
        (HERE / "development-registration.json").read_text(encoding="utf8")
    )
    rev = json.loads((HERE / "development-reviewed.json").read_text(encoding="utf8"))[
        "rows"
    ]
    assert [r["seed"] for r in rev] == reg["gateSeeds"]
    t = time.perf_counter()
    rows = []
    for r in rev:
        try:
            res = trial(r, where)
        except Exception as e:
            res = {
                "seed": r["seed"],
                "mission": r["mission"],
                "success": False,
                "reason": type(e).__name__ + ": " + str(e),
            }
            print("ERROR", res, flush=True)
        rows.append(res)
        (where / "gate.json").write_text(
            json.dumps(
                {
                    "developmentOnly": True,
                    "rows": rows,
                    "wallMs": (time.perf_counter() - t) * 1000,
                    "success": sum(r["success"] for r in rows),
                },
                indent=2,
            ),
            encoding="utf8",
        )
    print("GATE", sum(r["success"] for r in rows), "/6", flush=True)


if __name__ == "__main__":
    main()
