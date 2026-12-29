"""Typed semantic ticket grammar shared by sparse & direct. No task names or hidden labels."""

import json

KEYS = (
    "<Enter>",
    "<Tab>",
    "<Space>",
    "<Backspace>",
    "<Delete>",
    "<ArrowUp>",
    "<ArrowDown>",
    "<ArrowLeft>",
    "<ArrowRight>",
    "<Home>",
    "<End>",
    "C-a",
)


def valid(t):
    if not isinstance(t, dict):
        return None
    op = t.get("op")

    def text(v, n=64):
        return (
            isinstance(v, str)
            and 0 < len(v) <= n
            and all(32 <= ord(c) <= 126 for c in v)
        )

    if op == "check":
        if set(t) == {"op", "label"} and text(t["label"]):
            return t
        if (
            set(t) == {"op", "index"}
            and type(t["index"]) is int
            and 1 <= t["index"] <= 16
        ):
            return t
    if op == "click" and set(t) == {"op", "text"} and text(t["text"]):
        return t
    if (
        op == "point"
        and set(t) == {"op", "x", "y"}
        and all(type(t[k]) is int and 0 <= t[k] <= 1024 for k in ("x", "y"))
    ):
        return t
    if (
        op == "fill"
        and set(t) == {"op", "text", "label"}
        and text(t["text"])
        and (t["label"] == "" or text(t["label"]))
    ):
        return t
    if (
        op == "choose"
        and set(t) == {"op", "prefix", "suffix"}
        and text(t["prefix"])
        and (t["suffix"] == "" or text(t["suffix"]))
    ):
        return t
    if (
        op == "slider"
        and set(t) == {"op", "value"}
        and type(t["value"]) is int
        and -100 <= t["value"] <= 100
    ):
        return t
    if op == "press" and set(t) == {"op", "key"} and t["key"] in KEYS:
        return t
    if (
        op == "scroll"
        and set(t) == {"op", "direction"}
        and t["direction"] in ("up", "down")
    ):
        return t
    if op == "wait" and set(t) == {"op"}:
        return t
    return None


def decode(text, mode):
    try:
        r = text.strip()
        if r.startswith("```json\n") and r.endswith("\n```"):
            r = r[8:-4].strip()
        d = json.loads(r)
        if mode == "direct":
            if not isinstance(d, dict) or set(d) != {"ticket"}:
                return None
            item = valid(d["ticket"])
            return [item] if item else None
        if (
            not isinstance(d, dict)
            or set(d) != {"tickets"}
            or not isinstance(d["tickets"], list)
            or not 1 <= len(d["tickets"]) <= 10
        ):
            return None
        out = [valid(t) for t in d["tickets"]]
        return out if all(out) else None
    except (ValueError, TypeError, AttributeError, KeyError):
        return None
