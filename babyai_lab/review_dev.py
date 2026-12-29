"""Read only registered development mission text for the reviewer."""

from pathlib import Path
import json
from .env import LocalEpisode

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "proof/babyai-dev-missions.json"


def main():
    d = json.loads((HERE / "development-registration.json").read_text(encoding="utf8"))
    rows = []
    for seed in d["gateSeeds"]:
        with LocalEpisode(seed) as e:
            mission = e.observe().mission
            rows.append({"seed": seed, "mission": mission})
            print(seed, mission, flush=True)
    OUT.write_text(json.dumps(rows, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
