"""Isolated actual Jspreadsheet CE editor: trusted fixture boot, RGB and ordinary input only."""

import hashlib
import http.server
import json
import threading
import secrets
import re
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / ".tools/sheet-upstream"
VIEW = (1200, 720)
FILES = {
    "/jexcel.js": "jspreadsheet-ce-4.15.0/package/dist/index.js",
    "/jexcel.css": "jspreadsheet-ce-4.15.0/package/dist/jspreadsheet.css",
    "/jsuites.js": "jsuites-5.6.5/package/dist/jsuites.js",
    "/jsuites.css": "jsuites-5.6.5/package/dist/jsuites.css",
}
HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>FoveaFinch | actual spreadsheet lab</title>
<link rel="stylesheet" href="/jsuites.css"><link rel="stylesheet" href="/jexcel.css"><script src="/jsuites.js"></script><script src="/jexcel.js"></script>
<style>
body{margin:0;padding:24px 30px;background:#f4f7fb;color:#152b40;font-family:Arial,sans-serif}
h1{font-size:23px;margin:0 0 8px}p{font-size:15px;margin:0 0 22px;color:#465d71}
#sheet{background:#fff;display:inline-block;padding:0}
#sheet table.jexcel{font-family:Arial,sans-serif;font-size:19px;border-color:#bbc6d3}
#sheet table.jexcel td{height:40px!important;font-family:Arial,sans-serif;font-size:19px!important;color:#142839;padding:3px 6px!important;text-align:center!important}
#sheet table.jexcel thead td{height:34px!important;background:#d8e4f2!important;color:#142839!important;font-weight:bold}
#sheet table.jexcel tbody tr:first-child td{font-weight:bold;background:#edf5fc}
#sheet table.jexcel tbody td.readonly{color:#142839!important}
#sheet table.jexcel tbody td[data-x="7"]{background:#f1fbf2}
#sheet table.jexcel tbody td[data-x="7"].highlight{background:#e8f9ec}
#sheet table.jexcel input{font-size:19px!important}
aside{margin-top:20px;font-size:15px;color:#46617b}
</style></head><body>
<h1>FoveaFinch &nbsp; / &nbsp; Local spreadsheet lab</h1>
<p>Actual Jspreadsheet CE 4.15.0 &middot; Original source columns A:G protected; H2/H3 are disposable result cells.</p>
<div id="sheet"></div><aside>Only the source data and results are part of this isolated worksheet. No account or network connection.</aside>
<script>
const rows=__ROWS__;
const columns=Array.from({length:8},(_,i)=>({title:String.fromCharCode(65+i),type:"text",width:i===7?140:108,readOnly:i<7,align:"center"}));
jspreadsheet(document.getElementById("sheet"),{
 data:rows, columns:columns, minDimensions:[8,9], allowInsertRow:false, allowInsertColumn:false,
 allowDeleteRow:false,allowDeleteColumn:false,allowRenameColumn:false,columnSorting:false,
 columnDrag:false,rowDrag:false,allowManualInsertRow:false,allowManualInsertColumn:false,
 contextMenu:false,tableOverflow:false,wordWrap:false,search:false,pagination:false,csvHeaders:false
});
</script></body></html>"""


def formula_allowed(formula):
    """Only generated bounded local arithmetic over source numeric cells."""
    if not isinstance(formula, str) or len(formula) > 220:
        return False
    ref = r"[CD][2-9](?:\*[CD][2-9])?"
    args = rf"{ref}(?:,{ref}){{0,7}}"
    return bool(
        re.fullmatch(
            rf"=(?:0|COUNT\(C[2-9](?:,C[2-9]){{0,7}}\)|(?:SUM|MIN|MAX)\({args}\)|ROUND\(AVERAGE\({args}\),2\))",
            formula,
        )
    )


class Host:
    def __init__(self, rows):
        from .contracts import FIELDS, valid_rows
        from .fetch_upstream import verify_assets

        verify_assets()

        self.rows = valid_rows(rows)
        self.html = HTML.replace(
            "__ROWS__",
            json.dumps([list(FIELDS) + ["Result"]] + [r + [""] for r in rows]).replace(
                "<", "\\u003c"
            ),
        )
        self.server = None

    def __enter__(self):
        scope = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path = urlsplit(self.path).path
                if path == "/":
                    raw = scope.html.encode("utf8")
                    typ = "text/html; charset=utf-8"
                elif path in FILES:
                    raw = (UP / FILES[path]).read_bytes()
                    typ = (
                        "application/javascript" if path.endswith(".js") else "text/css"
                    )
                else:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", typ)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        # Pick a free high loopback port not on Chromium's blocked-port list.
        for _ in range(12):
            try:
                self.server = http.server.ThreadingHTTPServer(
                    ("127.0.0.1", 20000 + secrets.randbelow(10000)), Handler
                )
                break
            except OSError:
                continue
        if self.server is None:
            raise RuntimeError("no available safe loopback port")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = f"http://127.0.0.1:{self.server.server_address[1]}"
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)


class Sheet:
    def __init__(self, rows, where, wall=240):
        self.rows = rows
        self.where = where
        self.wall = wall
        self.trace = []
        self.blocked = 0
        self.stopped = False
        self.pw = self.browser = self.ctx = self.host = None

    def __enter__(self):
        from playwright.sync_api import sync_playwright

        self.where.mkdir(parents=True, exist_ok=False)
        try:
            self.host = Host(self.rows).__enter__()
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
                service_workers="block",
            )

            def route(r):
                if r.request.url.startswith(self.host.origin + "/"):
                    r.continue_()
                else:
                    self.blocked += 1
                    r.abort()

            self.ctx.route("**/*", route)
            self.page = self.ctx.new_page()
            self.page.goto(self.host.origin + "/")
            self.page.wait_for_timeout(900)
            self.started = time.perf_counter()
            return self
        except Exception:
            self.__exit__()
            raise

    def allow(self):
        if (
            self.stopped
            or self.page.url != self.host.origin + "/"
            or len(self.ctx.pages) != 1
            or len(self.trace) >= 12
            or time.perf_counter() - self.started > self.wall
        ):
            raise RuntimeError("owned sheet input boundary")

    def frame(self):
        if self.stopped:
            raise RuntimeError("sheet stopped")
        return np.array(
            Image.open(BytesIO(self.page.screenshot())).convert("RGB"), copy=True
        )

    def capture(self, name):
        f = self.frame()
        Image.fromarray(f).save(self.where / (name + ".png"))
        return f

    def click(self, x, y, double=False):
        self.allow()
        t = time.perf_counter()
        if not (0 <= x < VIEW[0] and 0 <= y < VIEW[1]):
            raise ValueError("pixel boundary")
        if double:
            self.page.mouse.dblclick(x, y)
        else:
            self.page.mouse.click(x, y)
        self.page.wait_for_timeout(70)
        self.trace.append(
            {
                "type": "doubleclick" if double else "click",
                "xy": [x, y],
                "atMs": 1000 * (t - self.started),
                "durationMs": 1000 * (time.perf_counter() - t),
            }
        )

    def key(self, key):
        self.allow()
        if key not in ("F2", "Enter", "Escape"):
            raise ValueError("key outside vocabulary")
        t = time.perf_counter()
        self.page.keyboard.press(key)
        self.page.wait_for_timeout(80)
        self.trace.append(
            {
                "type": "key",
                "key": key,
                "atMs": 1000 * (t - self.started),
                "durationMs": 1000 * (time.perf_counter() - t),
            }
        )

    def type_formula(self, formula):
        self.allow()
        if not formula_allowed(formula):
            raise ValueError("nonlocal/unsupported formula character")
        t = time.perf_counter()
        self.page.keyboard.type(formula, delay=0)
        self.page.wait_for_timeout(70)
        self.trace.append(
            {
                "type": "formula",
                "text": formula,
                "atMs": 1000 * (t - self.started),
                "durationMs": 1000 * (time.perf_counter() - t),
            }
        )

    def __exit__(self, *args):
        for item in ("ctx", "browser", "pw"):
            a = getattr(self, item, None)
            if a:
                try:
                    a.stop() if item == "pw" else a.close()
                except Exception:
                    pass
            setattr(self, item, None)
        if self.host:
            self.host.__exit__()
            self.host = None


def rgb_sha(a):
    return hashlib.sha256(a.tobytes()).hexdigest()
