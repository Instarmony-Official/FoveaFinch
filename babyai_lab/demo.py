"""Reproduce the published fast-only BabyAI example locally, with no model."""

import argparse, json
from pathlib import Path
from .env import LocalEpisode
from .contract import compile_intent
from .policy import Agent
from .gate import save_frames


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=1889108424)
    p.add_argument("--output", type=Path, default=Path("proof/babyai-local-demo"))
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    with LocalEpisode(a.seed) as e:
        mission = e.observe().mission
        c = compile_intent(mission)
        reason = Agent(e, c).run() if c else "unsupported complete mission"
        result = e.result()
        summary = {
            "seed": a.seed,
            "mission": mission,
            "result": result,
            "reason": reason,
            "mode": "fast grammar + relative pixel search, no model",
            "contract": c.json() if c else None,
        }
        (a.output / "result.json").write_text(
            json.dumps(summary, indent=2), encoding="utf8"
        )
        save_frames(a.output / "frames", e.images)
        print(mission)
        print(
            "native success:",
            result["success"],
            "reward:",
            result["nativeReward"],
            "steps:",
            result["stepCount"],
            "actual wall ms:",
            round(result["wallMs"]),
            reason,
        )


if __name__ == "__main__":
    main()
