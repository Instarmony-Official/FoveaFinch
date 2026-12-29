"""Ephemeral user-authorized local API config; no routing or credential persisted."""

import getpass
import json
import os
import secrets
import hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .api import ScreenApi, PUBLIC_MODEL

ROOT = Path(__file__).resolve().parents[1]


def probe(rt, label):
    where = ROOT / "proof/skydive-vision-probe" / label
    where.mkdir(parents=True, exist_ok=False)
    # Random code and shape count actually drawn into image pixels, absent
    # from text prompt. A correct answer demonstrates this endpoint's input
    # path can perceive image content, not proof of a particular architecture.
    code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
    count = 1 + secrets.randbelow(3)
    im = Image.new("RGB", (640, 360), "#ffffff")
    d = ImageDraw.Draw(im)
    fontpath = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arialbd.ttf"
    f = ImageFont.truetype(str(fontpath), 64)
    for i in range(4):
        x = 50 + 150 * i
        if i < count:
            d.ellipse((x, 32, x + 85, 117), fill="#d02020")
        else:
            d.rectangle((x, 32, x + 85, 117), fill="#2566d2")
    d.text((320, 245), code, font=f, fill="#182733", anchor="mm")
    path = where / "observed.png"
    im.save(path)
    system = "Interpret only the visibly supplied image. Return exactly a JSON object."
    q = 'Read the six-character printed code and count the red circles. Return {"code":"...","redCircles":0} with actual values.'
    r = rt.infer_screen(system, q, [im], max_tokens=1024, timeout=60)
    try:
        answer = json.loads(r["raw"].strip())
    except (ValueError, TypeError):
        answer = None
    correct = (
        answer == {"code": code, "redCircles": count}
        and r.get("finish") == "stop"
        and r.get("inputTokens") is not None
    )
    result = {
        "purpose": "one independent synthetic image-modality admission, not formal game score",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "expected": {"code": code, "redCircles": count},
        "response": r,
        "actualAnswer": answer,
        "correct": correct,
    }
    (where / "result.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(
        "Image probe:",
        {
            "correct": correct,
            "finish": r.get("finish"),
            "httpStatus": r.get("httpStatus"),
            "inputTokens": r.get("inputTokens"),
            "outputTokens": r.get("outputTokens"),
            "elapsedMs": r.get("elapsedMs"),
        },
        flush=True,
    )
    return correct


def main():
    base = os.environ.get("FOVEA_API_BASE") or getpass.getpass(
        "Authorized loopback base (hidden): "
    )
    model = os.environ.get("FOVEA_API_MODEL") or getpass.getpass(
        "Exact model selection (hidden): "
    )
    key = os.environ.get("FOVEA_API_KEY") or getpass.getpass("Credential (hidden): ")
    rt = ScreenApi(base, model, key, PUBLIC_MODEL, effort="max")
    found = rt.identify()
    print("Private model identification:", found, flush=True)
    if found.get("listedExactRequestedModel") is not True:
        print("Exact requested model not confirmed. No inference.")
        return
    while True:
        try:
            line = input(
                "Private session (probe LABEL, develop LABEL, study LABEL, quit): "
            ).strip()
        except EOFError:
            break
        if line == "quit":
            break
        s = line.split()
        if len(s) != 2 or not s[1].isalnum():
            print("Invalid.")
            continue
        try:
            if s[0] == "probe":
                probe(rt, s[1])
            elif s[0] == "develop":
                from .development import run_api

                run_api(rt, s[1])
            elif s[0] == "study":
                from .study import run

                run(rt, s[1])
            else:
                print("Invalid.")
        except Exception as exc:
            print("Operation failed:", type(exc).__name__, flush=True)
    print("Private session ended.", flush=True)


if __name__ == "__main__":
    main()
