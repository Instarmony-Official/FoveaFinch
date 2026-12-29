"""Relative pixel map and deterministic BFS over observed free space."""

from collections import deque
from .vision import Tile, perceive, walkable

D = ((0, -1), (1, 0), (0, 1), (-1, 0))


def plus(a, b, n=1):
    return (a[0] + b[0] * n, a[1] + b[1] * n)


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Memory:
    def __init__(self):
        self.pos = (0, 0)
        self.heading = 0
        self.tiles = {}
        self.origins = {}
        self.views = set()
        self.conflicts = []
        self.last_seq = None
        self.grid = None
        self.visible = {}

    def coordinate(self, r, c):
        return plus(
            plus(self.pos, D[self.heading], 6 - r), D[(self.heading + 1) % 4], c - 3
        )

    @property
    def front_coord(self):
        return plus(self.pos, D[self.heading])

    @property
    def front(self):
        return self.grid[5][3] if self.grid else Tile("unknown")

    @property
    def pose(self):
        return (self.pos, self.heading)

    def update(self, screen, expected_change=None):
        self.grid = perceive(screen)
        self.visible = {}
        self.views.add(self.pose)
        self.last_seq = screen.sequence
        for r, row in enumerate(self.grid):
            for c, t in enumerate(row):
                p = self.coordinate(r, c)
                if t.kind in {"unseen", "unknown", "self"}:
                    continue
                self.visible[p] = t
                old = self.tiles.get(p)
                # Solid walls cannot move; changed objects/doors require
                # observations following an admitted local action.
                if old and ((old.kind == "wall") != (t.kind == "wall")):
                    self.conflicts.append(
                        {
                            "coord": p,
                            "old": old.kind,
                            "new": t.kind,
                            "seq": screen.sequence,
                        }
                    )
                if (
                    old
                    and old.kind == "door"
                    and (t.kind != "door" or old.color != t.color)
                ):
                    self.conflicts.append(
                        {
                            "coord": p,
                            "old": "door:" + old.color,
                            "new": t.kind + ":" + t.color,
                            "seq": screen.sequence,
                        }
                    )
                self.tiles[p] = t
                if t.kind in {"ball", "box", "key"} and p not in self.origins:
                    self.origins[p] = p
        # The agent's location has been reached by our own safe movement.
        if self.pos not in self.tiles:
            self.tiles[self.pos] = Tile("floor")

    def after_action(self, action):
        if action == "left":
            self.heading = (self.heading - 1) % 4
        elif action == "right":
            self.heading = (self.heading + 1) % 4
        elif action == "forward":
            self.pos = plus(self.pos, D[self.heading])

    def paths(self, freed=frozenset(), blocked=frozenset()):
        """Reachable states/path by ordinary moves, on pixel-known floor/open doors."""
        start = self.pose
        queue = deque([start])
        paths = {start: []}
        while queue:
            p, d = queue.popleft()
            transitions = [((p, (d - 1) % 4), "left"), ((p, (d + 1) % 4), "right")]
            nxt = plus(p, D[d])
            if nxt not in blocked and (nxt in freed or walkable(self.tiles.get(nxt))):
                transitions.append(((nxt, d), "forward"))
            for k, a in transitions:
                if k not in paths:
                    paths[k] = paths[(p, d)] + [a]
                    queue.append(k)
        return paths

    def face(self, target, paths=None):
        paths = self.paths() if paths is None else paths
        opts = [
            (len(path), state, path)
            for state, path in paths.items()
            if plus(state[0], D[state[1]]) == target
        ]
        return min(opts, key=lambda q: (q[0], q[1]))[2] if opts else None

    def removal_gain(self, p):
        if self.tiles.get(p) is None:
            return 0
        before = self.paths()
        after = self.paths(freed={p})
        oldpos = {q[0] for q in before}
        newpos = {q[0] for q in after}
        cells = len(newpos - oldpos - {p})
        access = sum(
            1
            for q, t in self.tiles.items()
            if t.kind != "wall"
            and self.face(q, before) is None
            and self.face(q, after) is not None
        )
        frontier = int(p in newpos and any(plus(p, d) not in self.tiles for d in D))
        return cells + access + frontier

    def storage_cost(self, p):
        before = self.paths()
        after = self.paths(blocked={p})
        lost = len({q[0] for q in before} - {q[0] for q in after} - {p})
        access = sum(
            1
            for q, t in self.tiles.items()
            if t.kind == "door"
            and self.face(q, before) is not None
            and self.face(q, after) is None
        )
        return lost + access
