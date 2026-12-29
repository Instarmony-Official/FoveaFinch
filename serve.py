"""Loopback only. Serves allowlisted app assets; never serves models or arbitrary local files."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, json, mimetypes, os
from urllib.parse import urlparse

BASE = Path(__file__).resolve().parent
ASSETS = {"index.html", "style.css", "world.js", "agent.js", "app.js", "bench.js"}


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def js(self, status, data):
        self.send(
            status,
            json.dumps(data, ensure_ascii=False).encode(),
            "application/json; charset=utf-8",
        )

    def local(self):
        return self.headers.get("Host") in {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }

    def do_GET(self):
        if not self.local():
            return self.js(403, {"error": "local hosts only"})
        path = urlparse(self.path).path
        if path == "/health":
            from planner import modelpath

            p = Path(modelpath())
            return self.js(
                200,
                {
                    "app": "FoveaFinch",
                    "model": (p / "model.safetensors").is_file()
                    or (p / "model.safetensors.index.json").is_file(),
                    "name": p.name,
                },
            )
        key = "index.html" if path == "/" else path.removeprefix("/")
        if key not in ASSETS or not (BASE / key).is_file():
            return self.js(404, {"error": "not found"})
        self.send(
            200,
            (BASE / key).read_bytes(),
            mimetypes.guess_type(key)[0] or "application/octet-stream",
        )

    def do_POST(self):
        if (
            not self.local()
            or self.path != "/plan"
            or self.headers.get("Origin") != "http://" + self.headers.get("Host", "")
            or self.headers.get("Content-Type", "").split(";")[0] != "application/json"
        ):
            return self.js(403, {"error": "local app requests only"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                return self.js(400, {"error": "invalid size"})
            data = json.loads(self.rfile.read(size))
            if (
                not isinstance(data.get("goal"), str)
                or not isinstance(data.get("previous", ""), str)
                or not isinstance(data.get("scene"), list)
                or len(data["scene"]) > 5
            ):
                return self.js(400, {"error": "invalid input"})
            from planner import decide

            self.js(200, decide(data))
        except (ValueError, TypeError, KeyError):
            self.js(400, {"error": "bad evidence"})
        except Exception as e:
            import traceback

            traceback.print_exc()
            self.js(
                503,
                {"error": type(e).__name__ + "; 请检查本地权重/依赖，服务日志含详情。"},
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8786)
    p = parser.parse_args()
    print(f"FoveaFinch http://127.0.0.1:{p.port} (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", p.port), Handler).serve_forever()
