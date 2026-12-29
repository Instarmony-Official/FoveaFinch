"""Independent semantic protocol admission. Not a browser benchmark."""

import argparse, hashlib, json, time
from pathlib import Path
from .contracts import SYSTEM, packet, decode, compile_outputs, semantically_equal
from .runtime import Runtime, failed, ANSWER_TOKENS, REQUEST_SECONDS

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/sheet"
AUTHOR = DOC / "author"
OUT = ROOT / "proof/sheet-gate"
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def register():
    p = HERE / "gate-registration.json"
    assert not p.exists()
    manifest = json.loads((AUTHOR / "manifest.json").read_text(encoding="utf8"))
    files = [
        "sheet_lab/contracts.py",
        "sheet_lab/runtime.py",
        "sheet_lab/gate.py",
        "docs/sheet/author/manifest.json",
        "docs/sheet/author/gate-input.json",
        "docs/sheet/author/gate-labels.json",
    ]
    for n in ("gate-input.json", "gate-labels.json"):
        assert sha(AUTHOR / n) == manifest["sha256"][n]
    d = {
        "status": "four independent newly authored text-visible table semantic gate tasks frozen before inference; no UI or GPU head-to-head claim",
        "runtime": "official Qwen3-8B Q6_K, llama.cpp b13741 Vulkan; native thinking-budget=4096; max_tokens=5136 (4096+1024 answer reserve+16 boundary overhead). Count actual total server usage; diagnostic split retokenization of returned strings.",
        "threshold": "at least 3/4 complete parseable and semantically correct decisions; no retries, no answer repair; full completion used; each call <=180s, total <=850s including startup; count all unattempted as not passed",
        "grading": "complete JSON and supported typed schema; final answer string tokenizer count <=1024 if known, actual completion usage available, no length or transport finish; exact finite-domain predicate/metric/output semantic equivalence to frozen independent labels; computed values also equal",
        "data": "Gate sees explicit visible-style ASCII table as text; actual spreadsheet separately validated screen-derived.",
        "hashes": {f: sha(ROOT / f) for f in files},
    }
    p.write_text(json.dumps(d, indent=2), encoding="utf8")
    print("gate frozen")


def load():
    d = json.loads((HERE / "gate-registration.json").read_text(encoding="utf8"))
    for f, h in d["hashes"].items():
        assert sha(ROOT / f) == h, f
    return d


def grade(row, label, rows):
    c = row.get("decoded")
    rsp = row["response"]
    split = rsp.get("returnedStringTokens", {}).get("answer")
    ok = bool(
        c is not None
        and rsp.get("finish") not in ("length", "transport_error")
        and rsp.get("outputTokens") is not None
        and split is not None
        and split <= ANSWER_TOKENS
    )
    same = bool(ok and semantically_equal(c, label["contract"]))
    values = None
    if c is not None:
        try:
            values = {j["cell"]: j["expected"] for j in compile_outputs(c, rows)}
        except (ValueError, TypeError):
            pass
    return {
        "completeTyped": ok,
        "semanticExact": same,
        "valueMatch": values == label["expected"],
        "success": same and values == label["expected"],
        "calculated": values,
    }


def run(label):
    reg = load()
    where = OUT / label
    where.mkdir(parents=True, exist_ok=False)
    inputs = json.loads((AUTHOR / "gate-input.json").read_text(encoding="utf8"))
    results = []
    t = time.perf_counter()
    runtime_init = None
    stop = None

    def save():
        (where / "results.json").write_text(
            json.dumps(
                {
                    "registration": reg,
                    "runtimeInitMs": runtime_init,
                    "wallMs": 1000 * (time.perf_counter() - t),
                    "stopReason": stop,
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf8",
        )

    try:
        with Runtime("gate11") as rt:
            runtime_init = rt.init_ms
            for task in inputs:
                if 850 - (time.perf_counter() - t) < REQUEST_SECONDS:
                    stop = "remaining full-call budget"
                    break
                q = packet(task["instruction"], task["rows"])
                st = time.perf_counter()
                try:
                    r = rt.infer(SYSTEM, q)
                except Exception as exc:
                    r = failed(exc, st)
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
                    r.get("finish"),
                    r.get("outputTokens"),
                    r.get("returnedStringTokens"),
                    "typed",
                    c is not None,
                    flush=True,
                )
                if r.get("finish") == "transport_error":
                    stop = "transport"
                    break
    except Exception as exc:
        stop = "runtime " + type(exc).__name__
    # Only now access the independent answers; no expected information in model calls.
    labels = {
        x["id"]: x
        for x in json.loads((AUTHOR / "gate-labels.json").read_text(encoding="utf8"))
    }
    for task in inputs:
        row = next((r for r in results if r["id"] == task["id"]), None)
        if row is None:
            results.append(
                {
                    "id": task["id"],
                    "status": "not_run",
                    "success": False,
                    "reason": stop,
                }
            )
        else:
            row.update(grade(row, labels[task["id"]], task["rows"]))
    save()
    print(
        "GATE",
        sum(x.get("success", False) for x in results),
        "/",
        len(inputs),
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--register", action="store_true")
    p.add_argument("--run")
    a = p.parse_args()
    if a.register:
        register()
    elif a.run and a.run.isalnum():
        run(a.run)
    else:
        p.error("--register or --run LABEL")
