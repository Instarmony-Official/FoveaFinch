"""Negative browser checks on the development board only. Stubs are transport fault injections."""

from playwright.sync_api import sync_playwright
from .browser_eval import local, open_browser, context, wait, save, URL


def main():
    rows = []
    kinds = ("esc", "goal-edit", "blur", "offline", "late-direct", "infeasible-direct")
    with local(None), sync_playwright() as pw:
        b = open_browser(pw)
        for repetition in range(2):
            for kind in kinds:
                ctx = context(b)
                p = ctx.new_page()
                errors = []
                p.on("pageerror", lambda e: errors.append(str(e)))
                if kind in ("late-direct", "infeasible-direct"):
                    p.route(
                        "**/health",
                        lambda route: route.fulfill(
                            json={"backend": "FAULT INJECTION — NOT A MODEL"}
                        ),
                    )

                    def reject(route):
                        if kind == "late-direct":
                            p.evaluate(
                                "setTimeout(()=>document.querySelector('#stop').click(),0)"
                            )
                            p.wait_for_timeout(400)
                        try:
                            route.fulfill(
                                json={
                                    "action": {
                                        "op": "work",
                                        "id": "B"
                                        if kind == "infeasible-direct"
                                        else "A",
                                    },
                                    "finish": "fault-stub",
                                    "backend": "INJECTED TRANSPORT",
                                }
                            )
                        except Exception:
                            pass

                    p.route("**/step", reject)
                p.goto(URL)
                wait(
                    p,
                    "typeof dispatchState==='function' && dispatchState().ready",
                    8000,
                )
                if kind in ("late-direct", "infeasible-direct"):
                    wait(p, "!document.querySelector('#mode').options[1].disabled")
                    p.locator("#mode").select_option("direct")
                p.locator("#confirm").click()
                wait(p, "dispatchState().everArmed")
                if kind in ("late-direct", "infeasible-direct"):
                    wait(p, "!dispatchState().active", 8000)
                    count = 0
                else:
                    p.wait_for_timeout(120 + repetition * 110)
                    if kind == "esc":
                        p.keyboard.press("Escape")
                    elif kind == "goal-edit":
                        p.locator("#goal").fill("Stop this mission")
                    elif kind == "blur":
                        p.evaluate("window.dispatchEvent(new Event('blur'))")
                    elif kind == "offline":
                        ctx.set_offline(True)
                    wait(p, "!dispatchState().active", 3000)
                    count = len(p.evaluate("dispatchReport()")["inputs"])
                p.wait_for_timeout(800)
                r = p.evaluate("dispatchReport()")
                ok = not r["active"] and len(r["inputs"]) == count and not errors
                rows.append(
                    dict(
                        kind=kind,
                        repetition=repetition,
                        passed=ok,
                        inputsBefore=count,
                        inputsAfter=len(r["inputs"]),
                        status=r["status"],
                        errors=errors,
                        log=r["log"],
                    )
                )
                save("dispatch-safety.json", {"rows": rows})
                print(kind, repetition, ok, r["status"], flush=True)
                ctx.close()
        b.close()
    if not all(r["passed"] for r in rows):
        raise RuntimeError("safety failures preserved")


if __name__ == "__main__":
    main()
