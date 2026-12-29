"""Local proposal-only server. Host/Origin and asset allowlists; no desktop access."""

import argparse
import hashlib
import json
import mimetypes
import os
import secrets
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "fielddesk"
ASSETS = {"index.html", "style.css", "app.js", "policy.js", "world.js"}
from compiler_lab.prompts import DIRECT
from compiler_lab.schema import parse


class TransformersProposal:
    name = "Qwen3-4B local"

    def __init__(self):
        self.engine = None

    def propose(self, goal):
        t = time.perf_counter()
        if self.engine is None:
            from compiler_lab.engine import Engine

            self.engine = Engine()
        result = self.engine.run(
            [("interactive", DIRECT, "Latest user instruction:\n" + goal)],
            "interactive",
            128,
        )[0]
        contract, disposition = parse(result["raw"])
        return dict(
            contract=contract,
            disposition=disposition,
            raw=result["raw"],
            backend=self.name,
            inferenceMs=result["elapsedMs"],
            totalMs=(time.perf_counter() - t) * 1000,
            inputTokens=result["inputTokens"],
            outputTokens=result["outputTokens"],
        )

    def close(self):
        pass


class LlamaProposal:
    name = "Qwen3-8B Q6_K · local Vulkan"

    def __init__(self):
        self.proc = None
        self.log = None
        self.key = secrets.token_urlsafe(32)

    def request(self, path, body=None, timeout=150):
        req = Request(
            "http://127.0.0.1:8796" + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.key,
            },
        )
        with urlopen(req, timeout=timeout) as response:
            return json.load(response)

    def ensure(self):
        if self.proc is not None and self.proc.poll() is None:
            return
        from compiler_lab.fetch_larger import ARTIFACTS, good

        weight = ROOT / ARTIFACTS[1]["path"]
        exe = ROOT / ".tools/llama-b13741-vulkan/llama-server.exe"
        if (
            not exe.exists()
            or not good(weight, ARTIFACTS[1])
            or not good(ROOT / ARTIFACTS[0]["path"], ARTIFACTS[0])
        ):
            raise RuntimeError("pinned local GGUF/artifact not verified")
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex(("127.0.0.1", 8796)) == 0:
                raise RuntimeError("proposal runtime port already occupied")
        (ROOT / "proof").mkdir(exist_ok=True)
        self.log = (ROOT / "proof/fielddesk-llama.log").open("w", encoding="utf8")
        self.proc = subprocess.Popen(
            [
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
                "finch-local",
                "--api-key",
                self.key,
                "--no-webui",
            ],
            cwd=exe.parent,
            stdout=self.log,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            deadline = time.monotonic() + 100
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    raise RuntimeError("local runtime exited")
                try:
                    if self.request("/health", timeout=1).get("status") == "ok":
                        return
                except (OSError, ValueError):
                    time.sleep(0.5)
            raise RuntimeError("local runtime startup timeout")
        except Exception:
            self.close()
            raise

    def propose(self, goal):
        t = time.perf_counter()
        self.ensure()
        started = time.perf_counter()
        r = self.request(
            "/v1/chat/completions",
            {
                "model": "finch-local",
                "messages": [
                    {"role": "system", "content": DIRECT},
                    {"role": "user", "content": "Latest user instruction:\n" + goal},
                ],
                "temperature": 0,
                "top_p": 1,
                "max_tokens": 1024,
                "stream": False,
                "chat_template_kwargs": {"enable_thinking": True},
            },
        )
        m = r["choices"][0]["message"]
        raw = m.get("content") or ""
        if raw.lstrip().startswith("<think>") and "</think>" in raw:
            raw = raw.split("</think>", 1)[1].strip()
        contract, disposition = parse(raw)
        u = r.get("usage", {})
        return dict(
            contract=contract,
            disposition=disposition,
            raw=raw,
            backend=self.name,
            inferenceMs=(time.perf_counter() - started) * 1000,
            totalMs=(time.perf_counter() - t) * 1000,
            inputTokens=u.get("prompt_tokens"),
            outputTokens=u.get("completion_tokens"),
            finish=r["choices"][0].get("finish_reason"),
        )

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(8)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
            self.proc = None
        if self.log is not None:
            self.log.close()
            self.log = None


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def js(self, status, obj):
        self.send(
            status,
            json.dumps(obj, ensure_ascii=False).encode(),
            "application/json; charset=utf-8",
        )

    def local(self):
        return self.headers.get("Host") in {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }

    def do_GET(self):
        if not self.local():
            return self.js(403, {"error": "local only"})
        path = urlparse(self.path).path
        if path == "/health":
            return self.js(
                200,
                {
                    "backend": self.server.provider.name
                    if self.server.provider
                    else "manual"
                },
            )
        name = "index.html" if path == "/" else path[1:]
        if name not in ASSETS:
            return self.js(404, {"error": "not found"})
        self.send(
            200,
            (BASE / name).read_bytes(),
            mimetypes.guess_type(name)[0] or "application/octet-stream",
        )

    def do_POST(self):
        if (
            not self.local()
            or self.path != "/propose"
            or self.headers.get("Origin") != "http://" + self.headers.get("Host", "")
            or self.headers.get("Content-Type", "").split(";")[0] != "application/json"
        ):
            return self.js(403, {"error": "same-origin local requests only"})
        if self.server.provider is None:
            return self.js(503, {"error": "manual server; no model enabled"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 1 <= n <= 10000:
                raise ValueError()
            data = json.loads(self.rfile.read(n))
            if (
                set(data) != {"goal"}
                or not isinstance(data["goal"], str)
                or not 1 <= len(data["goal"].strip()) <= 2000
            ):
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            return self.js(400, {"error": "invalid proposal input"})
        if not self.server.model_lock.acquire(blocking=False):
            return self.js(429, {"error": "one local proposal is already running"})
        try:
            self.js(200, self.server.provider.propose(data["goal"]))
        except Exception as exc:
            # No stack/raw user content or key returned.
            self.js(503, {"error": "local proposal failed: " + type(exc).__name__})
        finally:
            self.server.model_lock.release()


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--backend", choices=["manual", "transformers", "llama"], default="manual"
    )
    p.add_argument("--port", type=int, default=8791)
    a = p.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    server.provider = {
        "manual": lambda: None,
        "transformers": TransformersProposal,
        "llama": LlamaProposal,
    }[a.backend]()
    server.model_lock = threading.Lock()
    print(
        f"Field Desk http://127.0.0.1:{a.port}/ ({a.backend}; Ctrl+C to stop)",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if server.provider is not None:
            server.provider.close()


if __name__ == "__main__":
    main()
