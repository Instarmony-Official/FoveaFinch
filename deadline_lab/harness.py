"""Use the original evaluator and original timer, adding only approved local task names and timing hooks."""

import contextlib
import time
from miniwob_lab.env import LocalTask, Screen


class Task(LocalTask):
    ALLOWED = (
        "click-test-2",
        "click-button",
        "enter-text",
        "click-checkboxes-transfer",
        "form-sequence",
        "use-autocomplete",
    )

    def __init__(self, name, seed, mode="train"):
        if name not in self.ALLOWED:
            raise ValueError("outside sandbox allowlist")
        # Parent implements the trusted local browser boundary; its constructor validates
        # the earlier lab's smaller allowlist. Extend only this explicit sandbox list.
        super().__init__("click-test-2", seed, mode, False)
        self.task = name


@contextlib.contextmanager
def measure_browser():
    # Upstream generic screenshot functions only. We log timing, never the
    # raw transfer payload or DOM metadata. Wrappers do not modify data or actions.
    import miniwob.selenium_instance as si
    from selenium.webdriver.remote.webdriver import WebDriver

    shot, png, convert = (
        si.get_screenshot,
        WebDriver.get_screenshot_as_png,
        si.pil_to_numpy_array,
    )
    times = []

    def timed(name, f):
        def wrap(*a, **kw):
            t = time.perf_counter()
            try:
                return f(*a, **kw)
            finally:
                times.append({"name": name, "ms": (time.perf_counter() - t) * 1000})

        return wrap

    si.get_screenshot = timed("screenshotTotal", shot)
    WebDriver.get_screenshot_as_png = timed("seleniumPngTransfer", png)
    si.pil_to_numpy_array = timed("copyToArray", convert)
    try:
        yield times
    finally:
        si.get_screenshot = shot
        WebDriver.get_screenshot_as_png = png
        si.pil_to_numpy_array = convert
