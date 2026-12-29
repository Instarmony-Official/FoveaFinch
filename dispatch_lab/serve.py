"""Local-only Dispatch board and actual proposal/step model adapter."""

import argparse
import json
import mimetypes
import re
import threading
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from .runtime import Runtime, failed, REQUEST_SECONDS
from .prompts import DIRECT, STEP
from .schema import normalize, parse, action, IDS, CATS

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "dispatch_lab"
ASSETS = {"index.html", "style.css", "glyphs.js", "world.js", "policy.js", "app.js"}


def fixtures():
    return {
        q["id"]: {"seed": q["seed"], "board": q["board"]}
        for q in json.loads((BASE / "holdout.json").read_text(encoding="utf8"))
    }


def visible_ok(v, past):
    if (
        not isinstance(v, dict)
        or set(v) != {"safe", "ready", "energy", "value", "cards"}
        or not v["safe"]
        or not v["ready"]
        or type(v["energy"]) is not int
        or not 0 <= v["energy"] <= 11
        or type(v["value"]) is not int
        or not 0 <= v["value"] <= 36
    ):
        return False
    cs = v["cards"]
    if (
        not isinstance(cs, list)
        or len(cs) != 8
        or not isinstance(past, list)
        or len(past) > 3
        or not all(isinstance(i, str) and i in IDS for i in past)
        or len(set(past)) != len(past)
    ):
        return False
    if any(
        not isinstance(a, dict)
        or set(a) != {"id", "category", "cost", "value", "status"}
        or a["id"] not in IDS
        or a["category"] not in CATS
        or type(a["cost"]) is not int
        or not 1 <= a["cost"] <= 5
        or type(a["value"]) is not int
        or not 1 <= a["value"] <= 12
        or a["status"] not in ("A", "D", "X")
        for a in cs
    ):
        return False
    return {a["id"] for a in cs} == set(IDS) and set(past) == {
        a["id"] for a in cs if a["status"] == "D"
    }


class Provider:
    def __init__(self, tag="browser"):
        self.tag = tag
        self.runtime = None
        self.dead = False
        self.records = []
        self.lock = threading.Lock()

    def ensure(self):
        if self.dead:
            raise RuntimeError("runtime retired after error")
        if self.runtime is None:
            self.runtime = Runtime(self.tag)
            self.runtime.__enter__()
        return self.runtime

    def invoke(self, kind, data, timeout=REQUEST_SECONDS):
        if not self.lock.acquire(blocking=False):
            raise RuntimeError("one model request already running")
        t = time.perf_counter()
        try:
            rt = self.ensure()
            if kind == "compile":
                r = rt.infer(
                    DIRECT, "Latest user instruction:\n" + data["goal"], timeout
                )
                d, disposition = parse(r["raw"])
                r.update(contract=d, disposition=disposition)
            else:
                message = {
                    "contract": data["contract"],
                    "visible": data["visible"],
                    "completedInOrder": data["past"],
                }
                r = rt.infer(
                    STEP,
                    json.dumps(message, ensure_ascii=False, separators=(",", ":")),
                    timeout,
                )
                r["action"] = action(r["raw"])
            r.update(
                requestId=data["requestId"],
                kind=kind,
                totalMs=round((time.perf_counter() - t) * 1000, 2),
                backend="Qwen3-8B Q6_K Vulkan · thinking",
            )
        except Exception as exc:
            self.dead = True
            if self.runtime:
                self.runtime.close()
            r = {
                **failed(exc, t),
                "requestId": data["requestId"],
                "kind": kind,
                "error": type(exc).__name__,
            }
        finally:
            if "r" in locals():
                self.records.append({"request": data, "result": r})
            self.lock.release()
        return r

    def close(self):
        if self.runtime:
            self.runtime.close()
            self.runtime = None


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
        return self.headers.get("Host") in (
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        )

    def do_GET(self):
        if not self.local():
            return self.js(403, {"error": "local only"})
        path = urlparse(self.path).path
        if path == "/health":
            return self.js(
                200,
                {"backend": "local 8B thinking" if self.server.provider else "manual"},
            )
        if path.startswith("/fixture/"):
            key = path.removeprefix("/fixture/")
            if key in self.server.fixtures:
                return self.js(200, self.server.fixtures[key])
            return self.js(404, {"error": "unknown fixture"})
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
            or self.path not in ("/compile", "/step")
            or self.headers.get("Origin") != "http://" + self.headers.get("Host", "")
            or self.headers.get("Content-Type", "").split(";")[0] != "application/json"
        ):
            return self.js(403, {"error": "same-origin local only"})
        if self.server.provider is None:
            return self.js(503, {"error": "no model backend"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 1 <= n <= 24000:
                raise ValueError()
            data = json.loads(self.rfile.read(n))
            rid = data.get("requestId")
            if not isinstance(rid, str) or not re.fullmatch(
                r"[A-Za-z0-9_-]{1,100}", rid
            ):
                raise ValueError()
            if self.path == "/compile":
                if (
                    set(data) != {"goal", "requestId"}
                    or not isinstance(data["goal"], str)
                    or not 1 <= len(data["goal"].strip()) <= 2000
                ):
                    raise ValueError()
                kind = "compile"
                timeout = REQUEST_SECONDS
            else:
                if set(data) != {
                    "contract",
                    "visible",
                    "past",
                    "requestId",
                    "timeoutSeconds",
                }:
                    raise ValueError()
                c, disp = normalize(data["contract"])
                if (
                    c is None
                    or c["decision"] != "execute"
                    or not visible_ok(data["visible"], data["past"])
                ):
                    raise ValueError()
                timeout = data["timeoutSeconds"]
                if type(timeout) is not int or not 1 <= timeout <= REQUEST_SECONDS:
                    raise ValueError()
                data["contract"] = c
                kind = "step"
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.js(400, {"error": "invalid model request"})
        try:
            self.js(200, self.server.provider.invoke(kind, data, timeout))
        except RuntimeError:
            return self.js(429, {"error": "model busy"})


def make_server(port=8793, provider=None):
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    s.provider = provider
    s.fixtures = fixtures()
    return s


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", choices=["manual", "llama"], default="manual")
    p.add_argument("--port", type=int, default=8793)
    a = p.parse_args()
    provider = Provider() if a.backend == "llama" else None
    server = make_server(a.port, provider)
    print(
        f"Dispatch http://127.0.0.1:{a.port}/ ({a.backend}; Ctrl+C to stop)", flush=True
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if provider:
            provider.close()


if __name__ == "__main__":
    main()
