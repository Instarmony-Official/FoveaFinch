"""Read experiment output without hiding failed episodes or conflating clock types."""

import argparse, json, statistics
from pathlib import Path


def summarize(data):
    rows = data["runs"]
    result = {}
    by = {}
    for mode in ("sequence", "step"):
        r = [i for i in rows if i["scope"] == mode]
        n = sum(x["success"] for x in r)
        keys = (
            "modelCalls",
            "modelSeconds",
            "generationSeconds",
            "inputTokens",
            "outputTokens",
            "scans",
            "correctOrdered",
            "pixelCpuMs",
        )
        group = {k: round(sum(i[k] for i in r), 3) for k in keys}
        group.update(
            episodes=len(r),
            successes=n,
            successfulTasksSceneMedianSec=round(
                statistics.median(x["elapsedSceneSec"] for x in r if x["success"]), 3
            )
            if n
            else None,
            attemptsPerSuccess=round(len(r) / n, 3) if n else None,
            modelSecondsPerSuccess=round(group["modelSeconds"] / n, 3) if n else None,
        )
        result[mode] = group
        by[mode] = {x["task"]: x for x in r}
    common = [
        (r, by["step"][i])
        for i, r in by["sequence"].items()
        if r["success"] and i in by["step"] and by["step"][i]["success"]
    ]
    pairs = []
    for a, b in common:
        pairs.append(
            dict(
                task=a["task"],
                planScene=a["elapsedSceneSec"],
                stepScene=b["elapsedSceneSec"],
                planModel=a["modelSeconds"],
                stepModel=b["modelSeconds"],
            )
        )
    result["matchedSuccess"] = {
        "pairs": pairs,
        "sequenceModelSeconds": round(sum(a["modelSeconds"] for a, b in common), 3),
        "stepModelSeconds": round(sum(b["modelSeconds"] for a, b in common), 3),
        "sequenceSceneSeconds": round(sum(a["elapsedSceneSec"] for a, b in common), 3),
        "stepSceneSeconds": round(sum(b["elapsedSceneSec"] for a, b in common), 3),
        "fasterSequence": sum(
            a["elapsedSceneSec"] < b["elapsedSceneSec"] for a, b in common
        ),
    }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file")
    a = p.parse_args()
    print(
        json.dumps(
            summarize(json.loads(Path(a.file).read_text(encoding="utf8"))), indent=2
        )
    )
