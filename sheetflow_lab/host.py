"""Same actual independently-authored sheet. Trusted fixture changes are not policy input APIs."""

import time
from sheet_lab.host import Host as OriginalHost, Sheet as OriginalSheet, VIEW
from sheet_lab.contracts import DOMAINS, FIELDS


class FlowHost(OriginalHost):
    def __init__(self, rows):
        super().__init__(rows)
        self.html = self.html.replace(
            "H2/H3 are disposable result cells", "H2-H5 are disposable result cells"
        )
        needle = 'jspreadsheet(document.getElementById("sheet"),{'
        if needle not in self.html:
            raise RuntimeError("upstream fixture bootstrap changed")
        self.html = self.html.replace(
            needle,
            'const fixtureEditor=jspreadsheet(document.getElementById("sheet"),{',
            1,
        )
        # The fixture environment owns source events. Only trusted driver calls
        # this narrow function; neither planner nor action executor receives it.
        self.html = self.html.replace(
            "<script>\nconst rows=",
            '<div id="flow-status" style="position:absolute;left:30px;top:565px;width:1100px;min-height:66px;padding:12px 16px;background:#e2ebf7;border:1px solid #aabed2;color:#183b55;font-size:18px;font-weight:bold;white-space:pre-wrap">Lab 012 | actual local spreadsheet</div><script>\nconst rows=',
            1,
        )
        self.html = self.html.replace(
            "</script></body></html>",
            """window.__trustedFixtureStatus = (message) => { document.getElementById("flow-status").textContent=message; };
        window.__trustedFixtureUpdate = (updates) => {
            for (const u of updates) fixtureEditor.setValueFromCoords(u.x, u.y, u.value, true);
        };
        </script></body></html>""",
        )


class FlowSheet(OriginalSheet):
    def __init__(self, rows, where, wall=240, record=False):
        super().__init__(rows, where, wall)
        self.record = record
        self.fixture_trace = []

    def __enter__(self):
        from playwright.sync_api import sync_playwright

        self.where.mkdir(parents=True, exist_ok=False)
        try:
            self.host = FlowHost(self.rows).__enter__()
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
            record_options = (
                {
                    "record_video_dir": str(self.where / "realtime"),
                    "record_video_size": {"width": VIEW[0], "height": VIEW[1]},
                }
                if self.record
                else {}
            )
            self.ctx = self.browser.new_context(
                **record_options,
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
            or len(self.trace) >= 50
            or time.perf_counter() - self.started > self.wall
        ):
            raise RuntimeError("owned worksheet input boundary")

    def key(self, key):
        self.allow()
        if key not in ("F2", "Enter", "Escape", "Delete"):
            raise ValueError("disallowed key")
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

    def trusted_status(self, message):
        # Display-only instrumentation outside the spreadsheet, never used by policy.
        self.page.evaluate(
            "(message)=>window.__trustedFixtureStatus(message)", message[:280]
        )

    def trusted_fixture_source_event(self, updates):
        # Not an executor action. This separate input driver modifies only
        # authored synthetic source cells, as a real upstream app event.
        payload = []
        for u in updates:
            if (
                set(u) != {"id", "field", "value"}
                or u["id"] not in DOMAINS["ID"]
                or u["field"] not in FIELDS[1:]
                or u["value"] not in DOMAINS[u["field"]]
            ):
                raise ValueError("invalid authored fixture stimulus")
            payload.append(
                {
                    "x": FIELDS.index(u["field"]),
                    "y": DOMAINS["ID"].index(u["id"]) + 1,
                    "value": u["value"],
                }
            )
        if self.page.url != self.host.origin + "/" or self.stopped:
            raise RuntimeError("fixture outside owned page")
        t = time.perf_counter()
        self.page.evaluate("(changes)=>window.__trustedFixtureUpdate(changes)", payload)
        # The fixture driver has no role in scoring or agent action admission.
        self.page.wait_for_timeout(60)
        self.fixture_trace.append(
            {
                "updates": updates,
                "startedAtMs": 1000 * (t - self.started),
                "appliedAtMs": 1000 * (time.perf_counter() - self.started),
            }
        )
        return self.fixture_trace[-1]
