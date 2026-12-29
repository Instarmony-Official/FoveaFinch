"""Record method hashes after development and before any formal task reset."""

import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "miniwob_lab/registration.json",
    "miniwob_lab/PROTOCOL.md",
    "miniwob_lab/ADAPTER_FREEZE.md",
    "miniwob_lab/env.py",
    "miniwob_lab/vision.py",
    "miniwob_lab/executor.py",
    "miniwob_lab/tickets.py",
    "miniwob_lab/prompts.py",
    "miniwob_lab/run.py",
    "dispatch_lab/runtime.py",
]


def sha(name):
    # LF canonical text for portability across Windows checkouts.
    return hashlib.sha256(
        (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()


def create():
    p = ROOT / "miniwob_lab/method-freeze.json"
    if p.exists():
        raise RuntimeError("already frozen")
    d = {
        "state": "frozen before formal evaluation",
        "files": {f: sha(f) for f in FILES},
    }
    p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf8")
    print("method frozen", len(FILES), "files")


def verify():
    d = json.loads((ROOT / "miniwob_lab/method-freeze.json").read_text(encoding="utf8"))
    for f, h in d["files"].items():
        if sha(f) != h:
            raise RuntimeError("frozen source changed: " + f)
    return d


if __name__ == "__main__":
    create()
