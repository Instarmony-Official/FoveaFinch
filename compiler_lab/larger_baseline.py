"""Optional direct larger-model comparison on the predeclared 10 serial holdout IDs.
Use only verified, publicly downloaded local artifacts. No paid or network model calls.
The server is loopback-only and stopped in finally. Do not inspect outputs until other methods are frozen."""

import argparse, hashlib, json, os, subprocess, time, socket, secrets
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from .runner_free import verify
from .prompts import DIRECT
from .schema import parse

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8796"
SHA = "cb042ccd76795a8830d6be6bd4165245847cc68e41797b13bd61aed4c2cfbce6"
API_KEY = secrets.token_urlsafe(32)


def call(path, body=None, timeout=120):
    req = Request(
        URL + path,
        data=json.dumps(body, ensure_ascii=False).encode()
        if body is not None
        else None,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + API_KEY,
        },
    )
    with urlopen(req, timeout=timeout) as res:
        return json.load(res)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--suite", choices=["dev-smoke", "holdout"], required=True)
    p.add_argument("--thinking", choices=["on", "off"], default="on")
    a = p.parse_args()
    f = verify()
    exe = ROOT / ".tools/llama-b13741-vulkan/llama-server.exe"
    weight = ROOT / ".models/Qwen3-8B-Q6_K.gguf"
    if not exe.exists() or not weight.exists():
        raise SystemExit("optional artifacts not ready")
    with weight.open("rb") as w:
        if hashlib.file_digest(w, "sha256").hexdigest() != SHA:
            raise SystemExit("model digest mismatch")
    if a.suite == "holdout":
        selected = set(f["serialIds"])
        requests = [
            {k: r[k] for k in ("id", "instruction", "language", "category")}
            for r in json.loads(
                (ROOT / "compiler_lab/holdout.json").read_text(encoding="utf8")
            )
            if r["id"] in selected
        ]
    else:
        requests = [
            dict(
                id="smoke",
                instruction="Photograph a circle with plain texture, then a dotted triangle. Repeated textures are allowed.",
                language="en",
                category="smoke",
            )
        ]
    # Never start over a listening service; HTTP status does not determine ownership.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        if sock.connect_ex(("127.0.0.1", 8796)) == 0:
            raise SystemExit("port 8796 already in use")
    log = ROOT / "proof/larger-server.log"
    outfile = (
        ROOT
        / "proof"
        / (
            "larger-smoke.json"
            if a.suite == "dev-smoke"
            else "larger-holdout-unscored.json"
        )
    )
    args = [
        str(exe),
        "-m",
        str(weight),
        "-ngl",
        "99",
        "-c",
        "4096",
        "-t",
        "2",
        "-np",
        "1",
        "--host",
        "127.0.0.1",
        "--port",
        "8796",
        "--alias",
        "finch-qwen3-8b-q6",
        "--api-key",
        API_KEY,
        "--no-webui",
    ]
    results = []
    start = time.perf_counter()
    with log.open("w", encoding="utf8") as stream:
        proc = subprocess.Popen(
            args,
            cwd=exe.parent,
            stdout=stream,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            deadline = time.monotonic() + 100
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("llama-server exited; see log")
                try:
                    h = call("/health", timeout=1)
                    if h.get("status") == "ok":
                        break
                except (OSError, ValueError):
                    time.sleep(0.5)
            else:
                raise RuntimeError("llama-server startup timeout")
            init = (time.perf_counter() - start) * 1000

            def ask(text):
                t = time.perf_counter()
                b = {
                    "model": "finch-qwen3-8b-q6",
                    "messages": [
                        {"role": "system", "content": DIRECT},
                        {
                            "role": "user",
                            "content": "Latest user instruction:\n" + text,
                        },
                    ],
                    "temperature": 0,
                    "top_p": 1,
                    "max_tokens": 1024 if a.thinking == "on" else 120,
                    "stream": False,
                    "chat_template_kwargs": {"enable_thinking": a.thinking == "on"},
                }
                response = call("/v1/chat/completions", b, 180)
                elapsed = (time.perf_counter() - t) * 1000
                m = response["choices"][0]["message"]
                raw = m.get("content") or ""
                reason = m.get("reasoning_content") or ""
                # Only an explicit, closed model thinking section may be omitted from final JSON.
                if raw.lstrip().startswith("<think>") and "</think>" in raw:
                    reason += raw.split("</think>", 1)[0]
                    raw = raw.split("</think>", 1)[1].strip()
                value, disp = parse(raw)
                usage = response.get("usage", {})
                return dict(
                    actual=value,
                    disposition=disp,
                    raw=raw,
                    reasoning=reason,
                    elapsedMs=round(elapsed, 2),
                    inputTokens=usage.get("prompt_tokens"),
                    outputTokens=usage.get("completion_tokens"),
                    finish=response["choices"][0].get("finish_reason"),
                    serverTimings=response.get("timings"),
                )

            warm = ask("Photograph one striped square.")
            print(
                "ready",
                round(init, 1),
                "ms warmup",
                round(warm["elapsedMs"], 1),
                "ms",
                flush=True,
            )
            for q in requests:
                row = {**q, **ask(q["instruction"])}
                # Remove instructions from row? The suite already publishes fictional requests.
                results.append(row)
                payload = dict(
                    model="Qwen3-8B-Q6_K official GGUF",
                    runner="llama.cpp b13741 Vulkan",
                    thinkingRequested=a.thinking,
                    outputBudget=1024 if a.thinking == "on" else 120,
                    sha256=SHA,
                    initializationMs=round(init, 2),
                    warmup=warm,
                    results=results,
                )
                outfile.write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8"
                )
                if a.suite == "dev-smoke":
                    print(
                        "smoke output",
                        row["actual"],
                        "time",
                        row["elapsedMs"],
                        "tokens",
                        row["outputTokens"],
                        flush=True,
                    )
                else:
                    print("larger subset", len(results), "/", len(requests), flush=True)
        finally:
            proc.terminate()
            try:
                proc.wait(8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    main()
