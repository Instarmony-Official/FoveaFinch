"""Preregistered fresh admission gate for a user-configured stronger API planner."""

import argparse
import hashlib
import json
import time
from pathlib import Path
from .contracts import SYSTEM, packet, decode, compile_outputs, semantically_equal
from .api_runtime import REQUEST_SECONDS, TOTAL_TOKENS

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/sheet"
HERE = Path(__file__).resolve().parent
AUTHOR = DOC / "author"
OUT = ROOT / "proof/sheet-api-gate"
PUBLIC_MODEL = "deepseek-v4.1-flash-1214 max"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def register():
    p = HERE / "api-gate-registration.json"
    assert not p.exists()
    a = json.loads((AUTHOR / "alt-gate-manifest.json").read_text(encoding="utf8"))
    files = [
        HERE / "contracts.py",
        HERE / "api_runtime.py",
        HERE / "api_session.py",
        HERE / "api_gate.py",
        AUTHOR / "alt-gate-manifest.json",
        AUTHOR / "alt-gate-input.json",
        AUTHOR / "alt-gate-labels.json",
    ]
    d = {
        "status": "four independently authored NEW semantic gate cases after prior local 8B failure; no repeated test tasks. Independently authored task/label hashes preserved.",
        "model": PUBLIC_MODEL,
        "requestedEffort": "max",
        "maxCompletionTokens": TOTAL_TOKENS,
        "providerCaveat": "The optional external compatible API does not document a separately enforceable native thinking/answer split for this model; use requested max effort and generous total ceiling, actual server usage, no claim that backend honors a hidden reasoning allocation. No raw routing, endpoint or account data retained.",
        "threshold": "at least 3/4 complete parseable and semantically correct decisions; one real request per task; report all failures and unrun; no repairs or retries. Actual token usage required for gate success, request wall <=140s, total <=650s.",
        "grading": "strict typed parse, complete stop, actual completion/input usage, exact finite-domain predicate/metric/output semantic equivalence and matching calculated values.",
        "authorManifest": a,
        "hashes": {f.relative_to(ROOT).as_posix(): sha(f) for f in files},
    }
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")
    print("API gate frozen", flush=True)


def load():
    d = json.loads((HERE / "api-gate-registration.json").read_text(encoding="utf8"))
    for f, h in d["hashes"].items():
        assert sha(ROOT / f) == h, f
    return d


def grade(row, label, rows):
    r = row["response"]
    c = row.get("decoded")
    ok = bool(
        c is not None
        and r.get("finish") == "stop"
        and r.get("outputTokens") is not None
        and r.get("inputTokens") is not None
    )
    same = bool(ok and semantically_equal(c, label["contract"]))
    vals = None
    if c is not None:
        try:
            vals = {o["cell"]: o["expected"] for o in compile_outputs(c, rows)}
        except (ValueError, TypeError):
            pass
    return {
        "completeTyped": ok,
        "semanticExact": same,
        "valueMatch": vals == label["expected"],
        "calculated": vals,
        "success": same and vals == label["expected"],
    }


def run(rt, label):
    reg = load()
    if rt.public_name != PUBLIC_MODEL or rt.effort != "max":
        raise ValueError("registered public model/effort mismatch")
    where = OUT / label
    where.mkdir(parents=True, exist_ok=False)
    inputs = json.loads((AUTHOR / "alt-gate-input.json").read_text(encoding="utf8"))
    results = []
    t = time.perf_counter()
    stop = None

    def save():
        (where / "results.json").write_text(
            json.dumps(
                {
                    "registration": reg,
                    "actualStudyWallMs": 1000 * (time.perf_counter() - t),
                    "stopReason": stop,
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf8",
        )

    for task in inputs:
        if 650 - (time.perf_counter() - t) < REQUEST_SECONDS:
            stop = "remaining full-call admission budget"
            break
        q = packet(task["instruction"], task["rows"])
        r = rt.infer(SYSTEM, q)
        c, err = decode(r["raw"])
        results.append(
            {
                "id": task["id"],
                "status": "attempted",
                "userPacket": json.loads(q),
                "response": r,
                "decoded": c,
                "decodeError": err,
            }
        )
        save()
        print(
            task["id"],
            r["finish"],
            "time",
            r["elapsedMs"],
            "tokens",
            r["inputTokens"],
            r["outputTokens"],
            "typed",
            c is not None,
            flush=True,
        )
        if r["finish"] == "transport_error":
            stop = "transport error"
            break
    # The independent labels are read only by the retrospective grader.
    labels = {
        r["id"]: r
        for r in json.loads(
            (AUTHOR / "alt-gate-labels.json").read_text(encoding="utf8")
        )
    }
    for task in inputs:
        row = next((r for r in results if r["id"] == task["id"]), None)
        if row is None:
            results.append(
                {
                    "id": task["id"],
                    "status": "not_run",
                    "reason": stop,
                    "success": False,
                }
            )
        else:
            row.update(grade(row, labels[task["id"]], task["rows"]))
    save()
    print("API GATE", sum(r["success"] for r in results), "/", len(inputs), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--register", action="store_true")
    a = p.parse_args()
    if a.register:
        register()
    else:
        p.error("use --register; inference from private api_session")
