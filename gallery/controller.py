"""Bounded, versioned visual ticket. It cannot import world truth."""


class Controller:
    def __init__(self):
        self.seq = []
        self.version = 0
        self.deadline = 0
        self.last_click = -10
        self.last_distance = None
        self.previous_time = None

    def grant(self, sequence, now, expires):
        self.revoke()
        self.seq = [tuple(s) for s in sequence]
        self.deadline = min(now + 90, expires)
        return self.version

    def revoke(self):
        self.seq = []
        self.version += 1
        self.last_distance = None
        self.previous_time = None

    def act(self, anchor, obs, t, version, enabled):
        if (
            not enabled
            or version != self.version
            or t >= self.deadline
            or not self.seq
            or anchor is None
        ):
            return None, 0.2
        target = self.seq[0]
        matches = [s for s in obs if (s["shape"], s["pattern"]) == target]
        if len(matches) != 1:
            return None, 0.067
        s = matches[0]
        dx = s["x"] - anchor
        speed_bound = 300
        if self.last_distance is not None and t > self.previous_time:
            speed_bound = max(
                speed_bound,
                1.6 * abs(dx - self.last_distance) / (t - self.previous_time),
            )
        self.last_distance = dx
        self.previous_time = t
        delay = max(1 / 60, min(0.18, (abs(dx) - 31) / speed_bound))
        if abs(dx) > 8 or t - self.last_click < 0.3:
            return None, delay
        self.last_click = t
        self.last_distance = None
        self.previous_time = None
        self.seq.pop(0)
        return {
            "pointer": [s["x"], s["y"]],
            "expectedVisual": list(target),
            "version": version,
        }, delay
