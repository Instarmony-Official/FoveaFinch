"""Common relative-pixel navigator and finite goal executor.

No task names/seeds, grader values, hidden position, grid encodings or expert
paths. All discovered objects and the map come from rendered egocentric RGB.
"""

import time
from .memory import Memory, D, plus
from .guard import Guard, Lease, Carried, ref_match
from .vision import walkable, MOVABLE
from .contract import equivalent


class Agent:
    def __init__(self, episode, contract, limit=300):
        self.e = episode
        self.contract = contract
        self.mem = Memory()
        self.mem.update(episode.observe())
        self.lease = Lease(episode.observe().mission, contract)
        self.guard = Guard(episode, self.lease, self.mem, limit)
        self.carried = None
        self.blocked = set()
        self.failed_unlock = set()
        self.history = []
        self.reason = ""
        self.limit = limit
        self.goal_started = 0
        self.vision_ms = []
        self.prefer_contract_order = False

    def install_model_contract(self, proposal, authorized):
        # A whole-goal plan can reorder independent priorities, but it must
        # be equivalent to the mission authority and no old semantic action
        # may have occurred; in-flight prelude is reversible navigation only.
        if (
            self.e.ended
            or self.lease.cancelled
            or self.lease.current is not None
            or self.lease.completed
            or self.lease.mission != self.e.observe().mission
            or any(q["purpose"] != "safe-pending" for q in self.guard.admitted)
            or not equivalent(self.contract, authorized)
            or not equivalent(proposal, authorized)
        ):
            return False
        self.contract = proposal
        self.lease.contract = proposal
        self.lease.generation += 1
        self.prefer_contract_order = True
        return True

    @property
    def active(self):
        return (
            not self.e.ended
            and not self.lease.cancelled
            and len(self.guard.admitted) < self.limit
            and not self.mem.conflicts
        )

    def act(self, action, purpose, evidence=None):
        if not self.active:
            return False
        req = self.guard.proof(action, purpose, evidence)
        if not self.guard.admit(req, self.carried, self.blocked):
            self.reason = self.guard.holds[-1]["reason"]
            self.lease.revoke()
            return False
        prev = self.mem.front
        point = self.mem.front_coord
        origin = self.mem.origins.get(point, point)
        oldcar = self.carried
        # Only one owner of the action transport. Relative pose updated
        # from our own actual admitted deterministic movement command.
        f, ended = self.e.step(action)
        if action in {"left", "right", "forward"}:
            self.mem.after_action(action)
        start = time.perf_counter()
        self.mem.update(f)
        self.vision_ms.append((time.perf_counter() - start) * 1000)
        if self.mem.conflicts:
            self.reason = "static visual map inconsistency"
            self.lease.revoke()
            return False
        post = self.mem.visible.get(point)
        h = {
            "action": action,
            "purpose": purpose,
            "goal": self.lease.current,
            "point": list(point),
            "post": post.__dict__ if post else None,
            "pose": [list(self.mem.pos), self.mem.heading],
        }
        if action == "pickup":
            if post and post.kind == "floor":
                self.carried = Carried(prev, origin, purpose)
                self.mem.origins.pop(point, None)
                h["postcondition"] = "observed object removed from cell"
            elif not ended:
                self.reason = "pickup not visibly confirmed"
                self.lease.revoke()
        elif action == "drop":
            if (
                post
                and oldcar
                and (post.kind, post.color) == (oldcar.tile.kind, oldcar.tile.color)
            ):
                self.mem.origins[point] = oldcar.origin
                self.carried = None
                h["postcondition"] = "observed item placed"
            elif not ended:
                self.reason = "drop not visibly confirmed"
                self.lease.revoke()
        elif action == "toggle":
            if (
                post
                and post.kind == "door"
                and post.state == "open"
                and post.color == prev.color
            ):
                self.blocked.discard(point)
                h["postcondition"] = "visible open door"
            elif post and post.kind == "door" and post.color == prev.color:
                self.blocked.add(point)
                h["postcondition"] = "visible closed after toggle"
                if (
                    oldcar
                    and oldcar.tile.kind == "key"
                    and oldcar.tile.color == prev.color
                ):
                    self.failed_unlock.add(point)
            elif not ended:
                self.reason = "door transition unreadable"
                self.lease.revoke()
        self.history.append(h)
        return not self.lease.cancelled

    def targets(self, ref):
        return sorted(
            p
            for p, t in self.mem.tiles.items()
            if ref_match(t, self.mem.origins.get(p, p), ref)
        )

    def reachable_target(self, ref):
        paths = self.mem.paths()
        options = [
            (len(path), p, path)
            for p in self.targets(ref)
            if (path := self.mem.face(p, paths)) is not None
        ]
        return min(options, key=lambda q: (q[0], q[1])) if options else None

    def route_step(self, path, pending=False):
        return bool(path) and self.act(path[0], "safe-pending" if pending else "route")

    def frontier(self, paths):
        # Prefer a reachable view that sees along a not-yet-observed ray,
        # before scanning merely unvisited positions. No predicted hidden cells.
        opts = []
        for state, path in paths.items():
            if not path or state in self.mem.views:
                continue
            p, d = state
            gain = 0
            for n in range(1, 7):
                q = plus(p, D[d], n)
                t = self.mem.tiles.get(q)
                if t is None:
                    gain = 7 - n
                    break
                if not walkable(t):
                    break
            if gain:
                opts.append((len(path), -gain, state, path))
        return min(opts, key=lambda q: (q[0], q[1], q[2]))[3] if opts else None

    def explore(self, pending=False):
        paths = self.mem.paths()
        q = self.frontier(paths)
        if q:
            return self.route_step(q, pending)
        if not pending and self.lease.goal:
            doors = []
            for p, t in self.mem.tiles.items():
                if (
                    t.kind != "door"
                    or t.state == "open"
                    or t.state == "locked"
                    or p in self.blocked
                    or self.lease.reserved(t, p, self.mem)
                ):
                    continue
                path = self.mem.face(p, paths)
                if path is not None:
                    doors.append((len(path), p, path))
            if doors:
                _, _, path = min(doors, key=lambda x: (x[0], x[1]))
                return (
                    self.route_step(path)
                    if path
                    else self.act("toggle", "explore-door")
                )
        # Scan any nearby reachable pose at most once.
        poses = [
            (len(path), state, path)
            for state, path in paths.items()
            if path and state not in self.mem.views
        ]
        if poses:
            return self.route_step(min(poses, key=lambda q: (q[0], q[1]))[2], pending)
        if not pending and self.lease.goal:
            # Unlock only after alternatives are exhausted, and only using an
            # observed color-matched key and physically reachable visible door.
            locked = []
            for p, t in self.mem.tiles.items():
                if (
                    t.kind != "door"
                    or (t.state != "locked" and p not in self.blocked)
                    or p in self.failed_unlock
                    or self.lease.reserved(t, p, self.mem)
                ):
                    continue
                path = self.mem.face(p, paths)
                if path is not None:
                    locked.append((len(path), p, path))
            for _, p, _ in sorted(locked):
                if self.key_route(p):
                    return True
        if not pending and self.lease.goal:
            # Only a *visible* movable obstacle with a demonstrated positive
            # gain in reachable states/targets may be relocated. No hidden map.
            opts = []
            for p, t in self.mem.tiles.items():
                if t.kind not in MOVABLE:
                    continue
                path = self.mem.face(p, paths)
                if path is None:
                    continue
                gain = self.mem.removal_gain(p)
                if gain > 0:
                    opts.append((-gain, len(path), p, path))
            if opts:
                _, _, p, path = min(opts, key=lambda q: (q[0], q[1], q[2]))
                if self.carried:
                    return self.free_hand(evidence=p)
                return (
                    self.route_step(path) if path else self.act("pickup", "unblock", p)
                )
        return False

    def free_hand(self, evidence=None):
        if not self.carried:
            return True
        # Place the item only on an observed empty floor cell, avoiding
        # narrow passage/door choke where possible; remember its identity.
        paths = self.mem.paths()
        opts = []
        for p, t in self.mem.tiles.items():
            if (
                t.kind != "floor"
                or p == self.mem.pos
                or (self.carried.purpose == "unblock" and p == self.carried.origin)
            ):
                continue
            path = self.mem.face(p, paths)
            if path is None:
                continue
            neighbors = sum(walkable(self.mem.tiles.get(plus(p, d))) for d in D)
            cost = self.mem.storage_cost(p)
            if cost == 0:
                opts.append((neighbors < 2, len(path), p, path))
        if not opts:
            return False
        _, _, p, path = min(opts, key=lambda q: (q[0], q[1], q[2]))
        if path:
            return self.route_step(path)
        return self.act("drop", "free-hand", evidence)

    def key_route(self, door):
        tile = self.mem.tiles[door]
        if (
            self.carried
            and self.carried.tile.kind == "key"
            and self.carried.tile.color == tile.color
        ):
            path = self.mem.face(door)
            if path is None:
                return False
            if path:
                return self.route_step(path)
            return self.act(
                "toggle",
                "goal-open"
                if self.lease.goal["op"] == "open"
                and ref_match(tile, door, self.lease.goal["a"])
                else "explore-door",
            )
        ref = {"kind": "key", "color": tile.color, "loc": ""}
        target = self.reachable_target(ref)
        if target:
            if self.carried:
                return self.free_hand(evidence=door)
            _, _, path = target
            if path:
                return self.route_step(path)
            return self.act("pickup", "unlock-key", door)
        return False

    def get_source(self, g):
        # Explicit pickup action must occur after its dependencies, even if a
        # prior conjunction happened to leave a similar object in our hand.
        if self.carried:
            return self.free_hand()
        option = self.reachable_target(g["a"])
        if option:
            _, _, path = option
            if path:
                return self.route_step(path)
            return self.act("pickup", "goal-pick")
        return self.explore()

    def goto_or_open(self, g):
        opt = self.reachable_target(g["a"])
        if opt is None:
            return self.explore()
        _, p, path = opt
        if path:
            return self.route_step(path)
        if g["op"] == "goto":
            if not ref_match(self.mem.front, self.mem.origins.get(p, p), g["a"]):
                return False
            # Already-facing at selection may need an observable approach
            # event after a prior ordered goal; turn and re-face once.
            if len(self.guard.admitted) == self.goal_started:
                return self.act("left", "route")
            self.lease.complete()
            return True
        tile = self.mem.front
        if tile.state == "open":
            self.lease.complete()
            return True
        if tile.state == "locked" or p in self.blocked:
            if self.key_route(p):
                return True
            return self.explore()
        return self.act("toggle", "goal-open")

    def place(self, g):
        if not self.carried or not ref_match(
            self.carried.tile, self.carried.origin, g["a"]
        ):
            return self.get_source(g)
        paths = self.mem.paths()
        opts = []
        for b in self.targets(g["b"]):
            for d in D:
                p = plus(b, d)
                if not (self.mem.tiles.get(p) and self.mem.tiles[p].kind == "floor"):
                    continue
                path = self.mem.face(p, paths)
                if path is not None:
                    opts.append((len(path), b, p, path))
        if not opts:
            return self.explore()
        _, b, p, path = min(opts, key=lambda q: (q[0], q[1], q[2]))
        if path:
            return self.route_step(path)
        # Drop only when the specific adjacent target is also in the current
        # egocentric pixels. Face/stand position may need adjustment.
        if b not in self.mem.visible:
            # Choose an alternate reachable position facing the same drop cell
            # from which the intended adjacent target is in front hemisphere.
            cand = []
            for state, pa in paths.items():
                pos, heading = state
                if plus(pos, D[heading]) != p or not pa:
                    continue
                dx, dy = b[0] - pos[0], b[1] - pos[1]
                if dx * D[heading][0] + dy * D[heading][1] >= 0:
                    cand.append((len(pa), state, pa))
            if cand:
                return self.route_step(min(cand, key=lambda q: (q[0], q[1]))[2])
            return False
        return self.act("drop", "putnext", b)

    def choose_goal(self):
        ready = [
            i
            for i in range(len(self.contract.goals))
            if i not in self.lease.completed
            and all(
                b != i or a in self.lease.completed for a, b in self.contract.before
            )
        ]
        if not ready:
            return None

        def rank(i):
            g = self.contract.goals[i]
            opt = self.reachable_target(g["a"])
            carry_bonus = int(
                not (
                    g["op"] == "putnext"
                    and self.carried
                    and ref_match(self.carried.tile, self.carried.origin, g["a"])
                )
            )
            distance = opt[0] if opt else 250 if self.targets(g["a"]) else 999
            if self.prefer_contract_order:
                # Full review chooses a global ready-priority order. Local
                # feasibility and carried-source safety still dominate.
                feasibility = 0 if opt else 1 if self.targets(g["a"]) else 2
                return (carry_bonus, feasibility, i, distance)
            return (carry_bonus, distance, i)

        return min(ready, key=rank)

    def run(self):
        while self.active:
            if self.lease.current is None:
                i = self.choose_goal()
                if i is None:
                    break
                self.lease.select(i)
                self.goal_started = len(self.guard.admitted)
            g = self.lease.goal
            alternate = self.choose_goal()
            if (
                alternate is not None
                and alternate != self.lease.current
                and not (
                    g["op"] == "putnext"
                    and self.carried
                    and ref_match(self.carried.tile, self.carried.origin, g["a"])
                )
                and self.reachable_target(g["a"]) is None
            ):
                other = self.contract.goals[alternate]
                if self.reachable_target(other["a"]) is not None or (
                    not self.targets(g["a"]) and self.targets(other["a"])
                ):
                    self.lease.select(alternate)
                    self.goal_started = len(self.guard.admitted)
                    g = self.lease.goal
            before = len(self.guard.admitted)
            if g["op"] == "pickup":
                ok = self.get_source(g)
                if (
                    self.history
                    and len(self.guard.admitted) > before
                    and self.history[-1]["action"] == "pickup"
                    and self.history[-1]["purpose"] == "goal-pick"
                    and self.carried
                ):
                    self.lease.complete()
            elif g["op"] == "putnext":
                ok = self.place(g)
                if (
                    self.history
                    and len(self.guard.admitted) > before
                    and self.history[-1]["action"] == "drop"
                    and self.history[-1]["purpose"] == "putnext"
                    and not self.carried
                ):
                    self.lease.complete()
            else:
                ok = self.goto_or_open(g)
                if (
                    g["op"] == "open"
                    and self.history
                    and len(self.guard.admitted) > before
                    and self.history[-1]["purpose"] == "goal-open"
                    and self.history[-1].get("postcondition") == "visible open door"
                ):
                    if self.lease.current is not None:
                        self.lease.complete()
            if not ok:
                self.reason = self.reason or "no verified reachable action/frontier"
                break
            if len(self.guard.admitted) == before and self.lease.current is not None:
                self.reason = "no actual progress"
                break
        if self.e.ended:
            return "native episode ended"
        if self.mem.conflicts:
            return "visual localization conflict"
        if self.reason:
            return self.reason
        if self.lease.cancelled:
            return "lease held"
        if len(self.lease.completed) == len(self.contract.goals):
            return "contract achieved by local belief, no native terminal yet"
        if len(self.guard.admitted) >= self.limit:
            return "local primitive cap"
        return "bounded hold"
