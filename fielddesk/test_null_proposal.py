"""Regression: no-result proposal uses a visibly invalid UI placeholder, not a model decision."""

import json, os
from playwright.sync_api import sync_playwright
from .test_browser import URL, local_server, new_context, wait_state, save


def main():
    with local_server(), sync_playwright() as pw:
        b = pw.chromium.launch(
            channel=os.getenv("FOVEA_BROWSER", "chrome"), headless=True
        )
        ctx = new_context(b)
        page = ctx.new_page()
        page.route(
            "**/health",
            lambda route: route.fulfill(json={"backend": "FAULT STUB · not a model"}),
        )
        page.route(
            "**/propose",
            lambda route: route.fulfill(
                json={
                    "contract": None,
                    "raw": "",
                    "finish": "length",
                    "inputTokens": 11,
                    "outputTokens": 1024,
                    "backend": "FAULT STUB",
                }
            ),
        )
        page.goto(URL)
        wait_state(page, "!document.querySelector('#backend').options[1].disabled")
        page.locator("#backend").select_option("local")
        page.locator("#propose").click()
        wait_state(page, "!fieldState().proposalPending")
        r = page.evaluate("fieldReport()")
        d = json.loads(page.locator("#draft").input_value())
        assert d == {"decision": "invalid"} and page.locator("#confirm").is_disabled()
        assert (
            not r["active"]
            and r["generation"] == 0
            and not r["inputs"]
            and r["proposals"][0]["contract"] is None
        )
        assert "length limit" in page.locator("#proposalNote").inner_text()
        save("fielddesk-null-proposal.json", {"passed": True, "draft": d, "report": r})
        print(
            "PASS null proposal displayed as UI invalid placeholder; no input",
            flush=True,
        )
        ctx.close()
        b.close()


if __name__ == "__main__":
    main()
