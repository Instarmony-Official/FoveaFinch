"""Secondary paired diagnostics from a completed scored run, not model inputs."""

import json, statistics
from pathlib import Path


def pair(data):
    rr = data["rows"]
    by = {}
    for z in rr:
        by.setdefault(z["id"], {})[z["method"]] = z
    out = {}
    for m in ("review", "decompose"):
        improved = regressed = jointwrong = jointcorrect = 0
        examples = {"rescued": [], "harmed": [], "bothWrong": []}
        cases = 0
        agreementWrong = agreementCorrect = adjudicated = 0
        for i, g in by.items():
            if "single" not in g or m not in g:
                continue
            a, b = g["single"], g[m]
            aa = a["actual"] == a["expected"]
            bb = b["actual"] == b["expected"]
            cases += 1
            if bb and not aa:
                improved += 1
                examples["rescued"].append(i)
            elif aa and not bb:
                regressed += 1
                examples["harmed"].append(i)
            elif aa:
                jointcorrect += 1
            else:
                jointwrong += 1
                examples["bothWrong"].append(i)
            if b.get("agreement") is True:
                if bb:
                    agreementCorrect += 1
                else:
                    agreementWrong += 1
            if len(b["calls"]) == 3:
                adjudicated += 1
        out[m] = {
            "pairedCases": cases,
            "rescues": improved,
            "regressions": regressed,
            "bothCorrect": jointcorrect,
            "bothWrong": jointwrong,
            "agreementCorrect": agreementCorrect,
            "agreementWrong": agreementWrong,
            "adjudications": adjudicated,
            "ids": examples,
        }
    return out


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("file")
    a = p.parse_args()
    print(
        json.dumps(pair(json.loads(Path(a.file).read_text(encoding="utf8"))), indent=2)
    )
