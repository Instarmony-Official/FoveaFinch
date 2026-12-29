"""Trusted local environment. Policy sees only a copy of rendered POV RGB and mission."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
from dataclasses import dataclass
import time
import numpy as np

TASK = "BabyAI-MiniBossLevel-v0"
TILE = 32
ACTIONS = {"left": 0, "right": 1, "forward": 2, "pickup": 3, "drop": 4, "toggle": 5}


@dataclass(frozen=True)
class Screen:
    mission: str
    rgb: np.ndarray
    sequence: int
    at: float


class LocalEpisode:
    def __init__(self, seed, limit=300):
        self.seed = int(seed)
        self.limit = limit
        self.trace = []
        self.ended = False
        self.terminated = False
        self.truncated = False
        self.rewards = []
        self.images = []
        self.env = None

    def __enter__(self):
        import gymnasium as gym
        from minigrid.wrappers import RGBImgPartialObsWrapper

        self.env = RGBImgPartialObsWrapper(
            gym.make(TASK, render_mode=None), tile_size=TILE
        )
        self.start = time.perf_counter()
        o, _ = self.env.reset(seed=self.seed)
        self.current = self._screen(o, 0)
        self.images.append((0, "reset", self.current.rgb.copy()))
        return self

    def _screen(self, obs, n):
        # Only two documented observer fields; deliberately do not read direction,
        # internal grid codes, reward metadata, agent position, or carried object.
        rgb = obs["image"]
        mission = obs["mission"]
        if (
            not isinstance(mission, str)
            or rgb.dtype != np.uint8
            or rgb.shape != (7 * TILE, 7 * TILE, 3)
        ):
            raise RuntimeError("unexpected rendered partial RGB shape")
        data = np.array(rgb, copy=True)
        data.setflags(write=False)
        return Screen(mission, data, n, time.perf_counter())

    def observe(self):
        return self.current

    def step(self, name):
        if name not in ACTIONS or self.ended or len(self.trace) >= self.limit:
            raise RuntimeError("outside bounded sandbox action")
        t = time.perf_counter()
        o, reward, terminated, truncated, _ = self.env.step(ACTIONS[name])
        self.terminated = bool(terminated)
        self.truncated = bool(truncated)
        self.ended = self.terminated or self.truncated
        self.rewards.append(float(reward))
        self.current = self._screen(o, len(self.trace) + 1)
        self.trace.append(
            {
                "action": name,
                "atMs": (t - self.start) * 1000,
                "durationMs": (time.perf_counter() - t) * 1000,
                "ending": self.ended,
            }
        )
        self.images.append(
            ((self.current.at - self.start) * 1000, name, self.current.rgb.copy())
        )
        return self.current, self.ended

    def result(self):
        # Trusted recorder only, after execution stops.
        return {
            "seed": self.seed,
            "nativeTerminated": self.terminated,
            "nativeTruncated": self.truncated,
            "nativeReward": self.rewards[-1] if self.rewards else None,
            "stepCount": len(self.trace),
            "success": self.terminated and bool(self.rewards and self.rewards[-1] > 0),
            "trace": self.trace,
            "rewardTrace": self.rewards,
            "wallMs": (time.perf_counter() - self.start) * 1000,
        }

    def __exit__(self, *exc):
        if self.env is not None:
            self.env.close()
