"""Trusted MiniWoB wrapper: policy gets only utterance + copied RGB.
No DOM/fields/reward/info escapes through observe or step. Timer-only setter
is allowed in the separately named nonstandard experiment, never policy input.
"""

from dataclasses import dataclass
import contextlib
import os
from pathlib import Path
import socket
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_SOURCE = ROOT / ".tools/miniwob-v1.1/miniwob/html/miniwob"
CHROME_CANDIDATES = [
    Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
    Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
]
DRIVER = ROOT / ".tools/miniwob-deps/chromedriver-win64/chromedriver.exe"
TASKS = (
    "click-checkboxes-transfer",
    "form-sequence",
    "use-autocomplete",
    "click-test-2",
)
KEYS = (
    "<Enter>",
    "<Tab>",
    "<Space>",
    "<Backspace>",
    "<Delete>",
    "<ArrowUp>",
    "<ArrowDown>",
    "<ArrowLeft>",
    "<ArrowRight>",
    "<Home>",
    "<End>",
    "C-a",
)


@dataclass(frozen=True)
class Screen:
    utterance: str
    rgb: np.ndarray
    at: float


@contextlib.contextmanager
def isolated_driver():
    from selenium import webdriver

    original = webdriver.Chrome
    chrome = next((p for p in CHROME_CANDIDATES if p.exists()), None)
    if not chrome or not DRIVER.is_file() or not OFFICIAL_SOURCE.is_dir():
        raise RuntimeError("verified local browser/driver/source missing")
    # The proxy must be closed: HTTP(S)/WebSocket attempts stay on loopback and fail.
    with socket.socket() as s:
        s.settimeout(0.2)
        if s.connect_ex(("127.0.0.1", 65533)) == 0:
            raise RuntimeError("local denial-proxy port occupied")
    old = {
        k: os.environ.get(k) for k in ("MINIWOB_CHROME_BINARY", "MINIWOB_CHROMEDRIVER")
    }
    os.environ["MINIWOB_CHROME_BINARY"] = str(chrome)
    os.environ["MINIWOB_CHROMEDRIVER"] = str(DRIVER)

    def isolated(*args, **kwargs):
        options = kwargs.get("options")
        if options is None:
            raise RuntimeError("expected official Chrome options")
        if any("user-data-dir" in flag for flag in options.arguments):
            raise RuntimeError("non-ephemeral profile not permitted")
        for arg in (
            "--proxy-server=http://127.0.0.1:65533",
            "--proxy-bypass-list=<-loopback>",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost",
            "--disable-background-networking",
            "--disable-quic",
            "--disable-sync",
            "--disable-component-update",
            "--disable-default-apps",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
        ):
            options.add_argument(arg)
        return original(*args, **kwargs)

    webdriver.Chrome = isolated
    try:
        yield
    finally:
        webdriver.Chrome = original
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


class LocalTask:
    def __init__(self, task, seed, mode="train", relaxed=False):
        if task not in TASKS:
            raise ValueError("task not allowlisted")
        self.task = task
        self.seed = int(seed)
        self.mode = mode
        self.relaxed = relaxed
        self.env = None
        self.scope = None
        self.frame = None
        self.finished = False
        self.rewards = []
        self.raw_rewards = []
        self.trace = []
        self.timer_ms = None
        self.original_timer_ms = None

    def __enter__(self):
        import gymnasium as gym
        from miniwob.action import ActionSpaceConfig, ActionTypes
        from miniwob.reward import get_original_reward, get_raw_reward

        def score_only(metadata):
            self.raw_rewards.append(float(get_raw_reward(metadata)))
            return get_original_reward(metadata)

        self.scope = isolated_driver()
        self.scope.__enter__()
        try:
            cfg = ActionSpaceConfig(
                action_types=[
                    ActionTypes.NONE,
                    ActionTypes.CLICK_COORDS,
                    ActionTypes.PRESS_KEY,
                    ActionTypes.TYPE_TEXT,
                    ActionTypes.SCROLL_UP_COORDS,
                    ActionTypes.SCROLL_DOWN_COORDS,
                ],
                allowed_keys=list(KEYS),
                text_max_len=64,
            )
            self.env = gym.make(
                "miniwob/" + self.task + "-v1",
                base_url=OFFICIAL_SOURCE.as_uri() + "/",
                action_space_config=cfg,
                field_extractor=lambda _: [],
                reward_processor=score_only,
                render_mode=None,
                data_mode=self.mode,
            )
            # Strictly timer metadata/configuration only on the generic official runtime.
            # No other JavaScript API is called by our adapter.
            driver = self.env.unwrapped.instance.driver
            self.original_timer_ms = int(
                driver.execute_script("return core.EPISODE_MAX_TIME;")
            )
            if self.relaxed:
                driver.execute_script("core.EPISODE_MAX_TIME = 300000;")
            self.start = time.perf_counter()
            result, _ = self.env.reset(seed=self.seed, options={"data_mode": self.mode})
            self.timer_ms = int(driver.execute_script("return core.EPISODE_MAX_TIME;"))
            if (self.relaxed and self.timer_ms != 300000) or (
                not self.relaxed and self.timer_ms != self.original_timer_ms
            ):
                raise RuntimeError("timer configuration did not match condition")
            self.frame = self._screen(result)
            return self
        except Exception:
            self.close()
            raise

    @staticmethod
    def _screen(obs):
        # Exactly two documented fields. Do not inspect the others.
        if not isinstance(obs, dict):
            raise RuntimeError("unsupported observation")
        text = obs["utterance"]
        rgb = obs["screenshot"]
        if (
            not isinstance(text, str)
            or not isinstance(rgb, np.ndarray)
            or rgb.ndim != 3
            or rgb.shape[-1] != 3
            or rgb.dtype != np.uint8
        ):
            raise RuntimeError("invalid RGB observation")
        image = np.array(rgb, copy=True)
        image.setflags(write=False)
        return Screen(text, image, time.perf_counter())

    def observe(self):
        return self.frame

    def step(self, op, argument=None):
        if self.finished:
            raise RuntimeError("episode already ended")
        from miniwob.action import ActionTypes as A

        if op == "none":
            a = self.env.unwrapped.create_action(A.NONE)
        elif op in ("click", "scroll_up", "scroll_down"):
            x, y = argument
            h, w = self.frame.rgb.shape[:2]
            if not (0 <= x < w and 0 <= y < h):
                raise ValueError("outside local screenshot")
            a = self.env.unwrapped.create_action(
                {
                    "click": A.CLICK_COORDS,
                    "scroll_up": A.SCROLL_UP_COORDS,
                    "scroll_down": A.SCROLL_DOWN_COORDS,
                }[op],
                coords=np.array([x, y], dtype=np.float32),
            )
        elif op == "key":
            if argument not in KEYS:
                raise ValueError("key not allowed")
            a = self.env.unwrapped.create_action(A.PRESS_KEY, key=KEYS.index(argument))
        elif op == "type":
            if (
                not isinstance(argument, str)
                or not 1 <= len(argument) <= 64
                or any(ord(c) < 32 or ord(c) > 126 for c in argument)
            ):
                raise ValueError("unsupported text")
            a = self.env.unwrapped.create_action(A.TYPE_TEXT, text=argument)
        else:
            raise ValueError("unallowed primitive")
        start = time.perf_counter()
        obs, reward, terminated, truncated, _ = self.env.step(a)
        self.frame = self._screen(obs)
        self.finished = bool(terminated or truncated)
        self.rewards.append(float(reward))
        self.trace.append(
            {
                "op": op,
                "argument": argument,
                "atMs": round((start - self.start) * 1000, 2),
                "durationMs": round((time.perf_counter() - start) * 1000, 2),
                "reward": float(reward),
                "terminal": self.finished,
            }
        )
        return self.frame, self.finished

    def result(self):
        # After stopping only; never used in the controller.
        return {
            "task": self.task,
            "seed": self.seed,
            "mode": self.mode,
            "relaxed": self.relaxed,
            "officialTimerMs": self.original_timer_ms,
            "timerMs": self.timer_ms,
            "terminated": self.finished,
            "finalReward": self.rewards[-1] if self.finished and self.rewards else None,
            "rawFinalReward": self.raw_rewards[-1]
            if self.finished and self.raw_rewards
            else None,
            "rewardTrace": self.rewards,
            "wallMs": round((time.perf_counter() - self.start) * 1000, 2),
            "inputs": self.trace,
        }

    def close(self):
        if self.env is not None:
            try:
                self.env.close()
            finally:
                self.env = None
        if self.scope is not None:
            self.scope.__exit__(None, None, None)
            self.scope = None

    def __exit__(self, *args):
        self.close()
