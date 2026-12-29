"""Non-model browser regression: deliberately delayed fake response only to test revocation."""

import asyncio, os
from playwright.async_api import async_playwright
from pathlib import Path

ROOT = Path(__file__).resolve().parent


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(
            channel=os.getenv("FOVEA_BROWSER", "chrome"), headless=True
        )
        p = await b.new_page(viewport={"width": 390, "height": 844})
        await p.goto((ROOT / "index.html").as_uri())
        await p.locator("#apply").click()
        await p.wait_for_function("finchReport().marks.length===1")
        for sig in ["blur", "offline"]:
            await p.evaluate("name=>window.dispatchEvent(new Event(name))", sig)
            assert not await p.evaluate("finchReport().active")
            await p.locator("#apply").click()
        await p.keyboard.press("Escape")
        assert not await p.evaluate("finchReport().active")
        assert await p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        await p.goto(os.getenv("FOVEA_URL", "http://127.0.0.1:8786"))
        await p.wait_for_selector("#arena")
        gate = asyncio.Event()
        began = asyncio.Event()

        async def late(r):
            began.set()
            await gate.wait()
            await r.fulfill(
                status=200,
                content_type="application/json",
                body='{"color":"teal","backend":"TEST_STUB"}',
            )

        await p.route("**/plan", late)
        await p.locator("#backend").select_option("model")
        await p.locator("#apply").click()
        await asyncio.wait_for(began.wait(), 3)
        await p.wait_for_function("document.querySelector('#status').textContent.includes('已等')",timeout=2500)
        await p.keyboard.press("Escape")
        gate.set()
        await p.wait_for_timeout(250)
        rr = await p.evaluate("finchReport()")
        assert not rr["active"] and not rr["marks"] and not rr["shots"]
        await b.close()
        print(
            "PASS: file-entry grammar; mobile layout; blur/offline/Esc; stale async response discarded."
        )


if __name__ == "__main__":
    asyncio.run(main())
