"""Local-only upstream JS Paint harness. Trusted fixture bootstrap and save recorder.

The controller uses page screenshot pixels, coordinate mouse + ordinary key
events. No DOM selectors, accessibility tree, canvas extraction or JS calls.
"""

import http.server
import mimetypes
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit, unquote
from io import BytesIO
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / ".tools/jspaint-v1.1.0"
VIEW = (1024, 768)


class Host:
    def __init__(self, fixture):
        self.fixture = fixture.resolve()
        allowed = [
            ROOT / "editor_lab/tasks",
            ROOT / "editor_lab/model-tasks",
            ROOT / "proof/editor-calibration",
        ]
        if not any(self.fixture.is_relative_to(q.resolve()) for q in allowed):
            raise RuntimeError("fixture outside generated sandbox")
        self.server = None

    def __enter__(self):
        scope = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                name = unquote(urlsplit(self.path).path)
                if name == "/__fixture__/input.png":
                    target = scope.fixture
                else:
                    if name == "/":
                        name = "/index.html"
                    parts = Path(name.lstrip("/")).parts
                    if any(
                        q in (".", "..") or q.startswith(".") or ":" in q for q in parts
                    ):
                        self.send_error(404)
                        return
                    target = (UPSTREAM / Path(*parts)).resolve()
                    if (
                        not target.is_relative_to(UPSTREAM.resolve())
                        or not target.is_file()
                    ):
                        self.send_error(404)
                        return
                if not target.is_file():
                    self.send_error(404)
                    return
                raw = target.read_bytes()
                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    mimetypes.guess_type(str(target))[0] or "application/octet-stream",
                )
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = f"http://127.0.0.1:{self.server.server_address[1]}"
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)


class Editor:
    def __init__(self, fixture, where):
        self.fixture = fixture
        self.where = where
        self.trace = []
        self.downloads = []
        self.blocked = 0
        self.seq = 0
        self.stopped = False
        self.host = None
        self.pw = None
        self.browser = None
        self.ctx = None

    def __enter__(self):
        from playwright.sync_api import sync_playwright

        self.where.mkdir(parents=True, exist_ok=False)
        try:
            self.host = Host(self.fixture).__enter__()
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(
                channel="chrome",
                headless=True,
                args=[
                    "--disable-background-networking",
                    "--disable-component-update",
                    "--disable-sync",
                    "--disable-default-apps",
                    "--disable-extensions",
                    "--no-first-run",
                ],
            )
            self.ctx = self.browser.new_context(
                viewport={"width": VIEW[0], "height": VIEW[1]},
                device_scale_factor=1,
                locale="en-US",
                accept_downloads=True,
                service_workers="block",
            )

            def route(r):
                u = r.request.url
                if u.startswith(self.host.origin + "/"):
                    r.continue_()
                else:
                    self.blocked += 1
                    r.abort()

            self.ctx.route("**/*", route)
            self.page = self.ctx.new_page()
            # Only accept file downloads in this isolated created page.
            self.page.on("download", lambda d: self.downloads.append(d))
            self.page.goto(
                self.host.origin
                + "/#load:"
                + self.host.origin
                + "/__fixture__/input.png"
            )
            self.page.wait_for_timeout(1400)
            self.started = time.perf_counter()
            self.bootstrap_theme()
            self.bootstrap_trace = list(self.trace)
            self.trace.clear()
            self.started = time.perf_counter()
        except Exception:
            self.__exit__()
            raise
        return self

    def bootstrap_theme(self):
        from .pixels import Anchors

        a = Anchors()
        f = self.frame()
        if a.matches(f, "classic-image", 0.86):
            return
        a.assert_anchor(f, "winter-extras", 0.90)
        self.click(435, 16)
        a.assert_anchor(self.frame(), "winter-menu", 0.90)
        self.click(490, 166)
        a.assert_anchor(self.frame(), "winter-classic", 0.90)
        self.click(895, 168)
        self.page.wait_for_timeout(260)
        a.assert_anchor(self.frame(), "classic-image", 0.86)

    def allow(self):
        if (
            self.stopped
            or not self.page.url.startswith(self.host.origin + "/")
            or len(self.ctx.pages) != 1
        ):
            raise RuntimeError("input outside owned local editor")
        if len(self.trace) >= 120 or time.perf_counter() - self.started > 45:
            raise RuntimeError("editor UI primitive or wall budget")

    def frame(self):
        if self.stopped:
            raise RuntimeError("editor stopped")
        self.seq += 1
        image = Image.open(BytesIO(self.page.screenshot())).convert("RGB")
        return np.array(image, copy=True)

    def click(self, x, y):
        self.allow()
        if not (0 <= x < VIEW[0] and 0 <= y < VIEW[1]):
            raise ValueError("outside view")
        start = time.perf_counter()
        self.page.mouse.click(x, y)
        self.page.wait_for_timeout(80)
        self.trace.append(
            {
                "op": "click",
                "xy": [x, y],
                "atMs": (start - self.started) * 1000,
                "ms": (time.perf_counter() - start) * 1000,
            }
        )

    def drag(self, x0, y0, x1, y1):
        self.allow()
        if not all(
            0 <= x < VIEW[0] and 0 <= y < VIEW[1] for x, y in ((x0, y0), (x1, y1))
        ):
            raise ValueError("outside view")
        start = time.perf_counter()
        m = self.page.mouse
        m.move(x0, y0)
        m.down()
        m.move(x1, y1, steps=6)
        m.up()
        self.page.wait_for_timeout(100)
        self.trace.append(
            {
                "op": "drag",
                "xy": [x0, y0, x1, y1],
                "atMs": (start - self.started) * 1000,
                "ms": (time.perf_counter() - start) * 1000,
            }
        )

    def key(self, key):
        self.allow()
        start = time.perf_counter()
        self.page.keyboard.press(key)
        self.page.wait_for_timeout(90)
        self.trace.append(
            {
                "op": "key",
                "key": key,
                "atMs": (start - self.started) * 1000,
                "ms": (time.perf_counter() - start) * 1000,
            }
        )

    def text(self, string):
        self.allow()
        start = time.perf_counter()
        self.page.keyboard.type(string)
        self.page.wait_for_timeout(80)
        self.trace.append(
            {
                "op": "text",
                "text": string,
                "atMs": (start - self.started) * 1000,
                "ms": (time.perf_counter() - start) * 1000,
            }
        )

    def capture(self, label):
        rgb = self.frame()
        Image.fromarray(rgb).save(self.where / (label + ".png"))
        return rgb

    def finish_download(self):
        # Trusted recorder ONLY after controller's ordinary Save UI steps.
        for i in range(15):
            if self.downloads:
                break
            self.page.wait_for_timeout(100)
        if len(self.downloads) != 1:
            return None
        path = self.where / "actual-output.png"
        self.downloads[0].save_as(str(path))
        return path

    def __exit__(self, *exc):
        self.stopped = True
        if self.ctx is not None:
            self.ctx.close()
        if self.browser is not None:
            self.browser.close()
        if self.pw is not None:
            self.pw.stop()
        if self.host is not None:
            self.host.__exit__()
