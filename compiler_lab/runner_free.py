"""Hash validation shared with offline scorer without loading any model."""

import hashlib, json
from pathlib import Path


def verify():
    d = Path(__file__).resolve().parent
    freeze = json.loads((d / "freeze.json").read_text(encoding="utf8"))
    for n, h in freeze["files"].items():
        if hashlib.sha256((d / n).read_bytes()).hexdigest() != h:
            raise RuntimeError("frozen file differs: " + n)
    return freeze
