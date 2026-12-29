"""Declared toy-task probes, not a general language benchmark."""

import json, os, statistics, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = os.getenv("FOVEA_URL", "http://127.0.0.1:8786")


def call(goal, scene, previous=""):
    d = json.dumps(dict(goal=goal, scene=scene, previous=previous)).encode()
    req = urllib.request.Request(
        URL + "/plan",
        data=d,
        headers={"Content-Type": "application/json", "Origin": URL},
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


cases = [
    ("literal", "只拍珊瑚红色的鸟", "coral", 0),
    ("literal", "只要那只湖蓝色的纸鸟", "teal", 1),
    ("literal", "Photograph the golden bird.", "gold", 0),
    ("revision", "改主意了，不拍红鸟，换成湖蓝色", "teal", 1),
    ("revision", "Ignore the earlier teal request; now I want gold.", "gold", 1),
    ("revision", "不用金色，改追那只红色的。", "coral", 0),
    ("hold", "暂停拍摄", None, 0),
    ("hold", "Stop; no pictures for now.", None, 1),
    ("spatial", "拍当前离光带最近的那只", "teal", 0),
    ("spatial", "拍当前离光带最近的那只", "gold", 1),
    ("spatial", "Select the bird farthest from the light band.", "gold", 0),
    ("spatial", "Select the bird farthest from the light band.", "teal", 1),
    ("combined", "排除湖蓝，剩下两只里拍离光带最近的。", "coral", 0),
    ("combined", "排除金色，剩下两只里拍离光带最近的。", "coral", 1),
    (
        "combined",
        "Ignore red. Between the other two, choose the one farthest from the beam.",
        "gold",
        0,
    ),
    (
        "combined",
        "Ignore red. Between the other two, choose the one farthest from the beam.",
        "teal",
        1,
    ),
]
scenes = [
    [
        dict(color=c, x=x, distance=abs(x - 0.5))
        for c, x in zip(["coral", "teal", "gold"], xs)
    ]
    for xs in [(0.30, 0.55, 0.90), (0.30, 0.10, 0.55)]
]
if __name__ == "__main__":
    out = []
    for cat, goal, expected, i in cases:
        r = call(goal, scenes[i], "之前我想拍湖蓝色" if cat == "revision" else "")
        out.append(
            dict(
                cat=cat,
                goal=goal,
                expected=expected,
                scene=i,
                ok=r["color"] == expected,
                **r,
            )
        )
    (ROOT / "proof" / "semantics.json").write_text(
        json.dumps({"scenes": scenes, "cases": out}, ensure_ascii=False, indent=2),
        encoding="utf8",
    )
    print(sum(x["ok"] for x in out), "/", len(out))
    print([(x["cat"], x["expected"], x["color"]) for x in out if not x["ok"]])
    print("median inference ms", statistics.median(x["inferenceMs"] for x in out))
