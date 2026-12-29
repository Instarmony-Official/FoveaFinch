"""Validate the planner boundary without loading weights."""

import json
from pathlib import Path
from planner import validate


def main():
    assert not validate("anything else")[-1]
    assert not validate(json.dumps({"op": "near", "color": "blue", "avoid": "none"}))[
        -1
    ]
    assert not validate(json.dumps({"op": "stop", "color": "red", "avoid": "none"}))[-1]
    assert not validate(json.dumps({"op": "direct", "color": "red", "avoid": "red"}))[
        -1
    ]
    assert validate(json.dumps({"op": "near", "color": "none", "avoid": "blue"}))[-1]
    names = {"coral": "red", "teal": "blue", "gold": "yellow", None: "none"}
    count = 0
    for path in (
        Path(__file__).parent / "docs" / "semantic-probes.json",
        Path(__file__).parent / "docs" / "scene-swap-probes.json",
    ):
        for row in json.loads(path.read_text(encoding="utf8"))["cases"]:
            s = row["selector"]
            # A stronger contract must accept every previously verified valid selector.
            assert validate(
                json.dumps(
                    dict(
                        op=s["mode"],
                        color=names[s["requested"]],
                        avoid=names[s["excluded"]],
                    )
                )
            )[-1], s
            count += 1
    print("PASS", count, "previous valid selectors and invalid combinations")


if __name__ == "__main__":
    main()
