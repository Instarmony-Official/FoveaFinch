"""Development-only visual adaptation diagnostics; never imports official parsed fields.
Hand-authored development tickets from permitted utterances, not model benchmark.
"""

import json, re, time
from PIL import Image
from .env import LocalTask, ROOT
from .vision import Vision
from .executor import Executor, checkbox_words, find_word

OUT = ROOT / "proof/miniwob-dev"


def dev_tickets(task, text):
    # This regex is ONLY a development operator convenience, never inference policy.
    if task == "click-test-2":
        return [{"op": "click", "text": "ONE"}]
    if task == "click-checkboxes-transfer":
        raw = re.match(r"Select (.*?)(?: and click Submit)\.?$", text).group(1)
        targets = (
            []
            if raw.lower() == "nothing"
            else [q.strip() for q in raw.replace(" and ", ", ").split(",") if q.strip()]
        )
        return [{"op": "check", "label": q} for q in targets] + [
            {"op": "click", "text": "Submit"}
        ]
    if task == "form-sequence":
        value = int(re.search(r"Select (-?\d+) with the slider", text).group(1))
        index = int(
            re.search(r"click the (\d+)(?:st|nd|rd|th) checkbox", text).group(1)
        )
        return [
            {"op": "slider", "value": value},
            {"op": "check", "index": index},
            {"op": "click", "text": "Submit"},
        ]
    prefix = re.search(r'starts with "([^"]+)"', text).group(1)
    m = re.search(r'ends with "([^"]+)"', text)
    suffix = m.group(1) if m else ""
    return [
        {"op": "fill", "label": "", "text": prefix},
        {"op": "choose", "prefix": prefix, "suffix": suffix},
        {"op": "click", "text": "Submit"},
    ]


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    v = Vision()
    started = time.perf_counter()
    rows = []
    for task in (
        "click-test-2",
        "click-checkboxes-transfer",
        "form-sequence",
        "use-autocomplete",
    ):
        for seed in [101] if task == "click-test-2" else [101, 202]:
            with LocalTask(task, seed, "train", True) as env:
                f = env.observe()
                ticks = dev_tickets(task, f.utterance)
                ex = Executor(env, v)
                Image.fromarray(f.rgb).save(OUT / f"{task}-{seed}-raw.png")
                _, view = ex.snapshot()
                labels = [
                    q["label"] for q in ticks if q["op"] == "check" and "label" in q
                ]
                hits = [
                    {
                        "target": label,
                        "match": (
                            h[1]
                            if (
                                h := find_word(
                                    [w for w, c in checkbox_words(view)], label
                                )
                            )
                            else None
                        ),
                    }
                    for label in labels
                ]
                for ticket in ticks:
                    if env.finished:
                        break
                    ok, note = ex.execute(ticket)
                    print(task, seed, ticket, ok, note, flush=True)
                    if not ok:
                        break
                # If task just submitted but UI has not yet terminal, poll only briefly.
                for _ in range(3):
                    if env.finished:
                        break
                    if not ex.history or not ex.history[-1]["ok"]:
                        break
                    time.sleep(0.1)
                    ex.poll()
                Image.fromarray(env.observe().rgb).save(OUT / f"{task}-{seed}-end.png")
                row = {
                    "utterance": f.utterance,
                    "developmentOnly": True,
                    "tickets": ticks,
                    "output": env.result(),
                    "labelBinding": hits,
                    "initialView": view,
                    "history": ex.history,
                    "views": ex.views,
                    "ocrWallMs": ex.ocr_ms,
                    "primitiveCount": ex.primitives,
                }
                rows.append(row)
                (OUT / "development.json").write_text(
                    json.dumps(
                        {
                            "ocrInitMs": v.init_ms,
                            "wallMs": (time.perf_counter() - started) * 1000,
                            "rows": rows,
                        },
                        indent=2,
                    ),
                    encoding="utf8",
                )
                print(
                    "dev end",
                    task,
                    seed,
                    row["output"]["finalReward"],
                    row["output"]["wallMs"],
                    flush=True,
                )


if __name__ == "__main__":
    main()
