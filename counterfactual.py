"""Additional scene-swap probes: the exact same utterance must sometimes produce a different action."""

import json, os
from semantic_eval import call, ROOT


def main():
    cases = [
        (
            "Ignore blue. Of the remaining birds, photograph the one closest to the light.",
            "teal",
            "near",
        ),
        ("不要拍黄色，在其他鸟里选离光带最远的。", "gold", "far"),
        ("Pick the closest bird to the illuminated strip.", None, "near"),
        ("选择距离光柱最远的纸鸟。", None, "far"),
    ]
    scenes = [
        [
            dict(color=c, x=x, distance=round(abs(x - 0.5), 2))
            for c, x in zip(["gold", "teal", "coral"], xs)
        ]
        for xs in [(0.51, 0.85, 0.6), (0.81, 0.53, 0.52), (0.70, 0.52, 0.90)]
    ]
    out = []
    for text, exc, mode in cases:
        for i, scene in enumerate(scenes):
            eligible = [s for s in scene if s["color"] != exc]
            expect = (min if mode == "near" else max)(
                eligible, key=lambda s: s["distance"]
            )["color"]
            r = call(text, scene)
            out.append(
                dict(
                    goal=text,
                    scene=i,
                    expected=expect,
                    correctAction=r["color"] == expect,
                    correctSelector=r["selector"]["mode"] == mode
                    and r["selector"]["excluded"] == exc,
                    **r,
                )
            )
    (ROOT / "proof" / "counterfactual.json").write_text(
        json.dumps({"scenes": scenes, "cases": out}, ensure_ascii=False, indent=2),
        encoding="utf8",
    )
    print(
        "Actions",
        sum(x["correctAction"] for x in out),
        "/",
        len(out),
        "selectors",
        sum(x["correctSelector"] for x in out),
        "/",
        len(out),
    )


if __name__ == "__main__":
    main()
