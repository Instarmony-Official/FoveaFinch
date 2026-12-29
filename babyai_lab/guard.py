"""Versioned visible-action admission; model never owns the environment."""

from dataclasses import dataclass
import hashlib
from .vision import Tile, MOVABLE, walkable, perceive
from .memory import manhattan


def hash_screen(s):
    return hashlib.sha256(s.rgb.tobytes()).hexdigest()


def ref_match(tile, position, ref):
    if (
        not tile
        or tile.kind != ref["kind"]
        or (ref["color"] and ref["color"] != tile.color)
    ):
        return False
    x, y = position
    loc = ref["loc"]
    # Relative initial coordinates from our own odometry, not upstream pose.
    if loc == "left":
        return x < 0
    if loc == "right":
        return x > 0
    if loc == "front":
        return y < 0
    if loc == "behind":
        return y > 0
    return True


@dataclass(frozen=True)
class Carried:
    tile: Tile
    origin: tuple
    purpose: str = "goal-pick"


@dataclass(frozen=True)
class Request:
    action: str
    purpose: str
    generation: int
    sequence: int
    image_hash: str
    mission: str
    front: tuple
    expected: Tile
    evidence: tuple | None = None


class Lease:
    def __init__(self, mission, contract):
        self.mission = mission
        self.contract = contract
        self.generation = 1
        self.current = None
        self.completed = set()
        self.cancelled = False

    def select(self, i):
        if (
            self.cancelled
            or i in self.completed
            or type(i) is not int
            or not 0 <= i < len(self.contract.goals)
            or any(b == i and a not in self.completed for a, b in self.contract.before)
        ):
            raise RuntimeError("invalid ready goal")
        self.current = i
        self.generation += 1

    def complete(self):
        self.completed.add(self.current)
        self.current = None
        self.generation += 1

    def revoke(self):
        self.cancelled = True
        self.generation += 1

    @property
    def goal(self):
        return self.contract.goals[self.current] if self.current is not None else None

    def reserved(self, tile, p, mem):
        # Preserve explicit incomplete door targets. For a wholly existential
        # "open a door" constraint, reserve a distinct observed candidate;
        # other known doors can be genuine navigation prerequisites.
        for i, g in enumerate(self.contract.goals):
            if (
                i in self.completed
                or i == self.current
                or g["op"] != "open"
                or not ref_match(tile, p, g["a"])
            ):
                continue
            if g["a"]["color"] or g["a"]["loc"]:
                return True
            choices = sorted(
                q
                for q, t in mem.tiles.items()
                if t.kind == "door" and t.state != "open" and ref_match(t, q, g["a"])
            )
            if not choices or p == choices[0]:
                return True
        return False


class Guard:
    def __init__(self, episode, lease, mem, max_inputs=300):
        self.episode = episode
        self.lease = lease
        self.mem = mem
        self.max_inputs = max_inputs
        self.admitted = []
        self.holds = []

    def proof(self, action, purpose, evidence=None):
        f = self.episode.observe()
        return Request(
            action,
            purpose,
            self.lease.generation,
            f.sequence,
            hash_screen(f),
            f.mission,
            self.mem.front_coord,
            self.mem.front,
            evidence,
        )

    def admit(self, r, carried, blocked):
        e = self.episode
        l = self.lease
        m = self.mem
        f = e.observe()

        def hold(why):
            self.holds.append(
                {
                    "reason": why,
                    "action": r.action,
                    "purpose": r.purpose,
                    "sequence": f.sequence,
                }
            )
            return False

        if e.ended or l.cancelled or len(self.admitted) >= self.max_inputs:
            return hold("terminal/stopped/budget")
        if (
            r.generation != l.generation
            or r.sequence != f.sequence
            or r.mission != l.mission
            or f.mission != l.mission
            or r.image_hash != hash_screen(f)
        ):
            return hold("stale frame/mission/version")
        if m.last_seq != f.sequence or m.conflicts:
            return hold("relative map invalid/unobserved frame")
        current = perceive(f)[5][3]
        if r.front != m.front_coord or r.expected != current or current != m.front:
            return hold("front binding changed")
        g = l.goal
        if r.action in {"left", "right", "forward"}:
            if r.purpose not in {"route", "explore", "safe-pending"}:
                return hold("unsupported motion purpose")
            if not g and r.purpose != "safe-pending":
                return hold("no armed contract goal")
            if r.action == "forward" and not walkable(current):
                return hold("not visible passable floor/door")
        elif not g:
            return hold("no armed contract goal")
        elif r.action == "toggle":
            if current.kind != "door" or current.state == "open":
                return hold("door not visibly closed")
            if r.purpose == "goal-open":
                if g["op"] != "open" or not ref_match(current, r.front, g["a"]):
                    return hold("not authorized target door")
            elif r.purpose == "explore-door":
                if l.reserved(current, r.front, m):
                    return hold("future ordered door protected")
            else:
                return hold("unsupported toggle purpose")
            if current.state == "locked" or r.front in blocked:
                if (
                    carried is None
                    or carried.tile.kind != "key"
                    or carried.tile.color != current.color
                ):
                    return hold("matching observed key absent")
        elif r.action == "pickup":
            if carried is not None or current.kind not in MOVABLE:
                return hold("hand occupied or not visibly movable")
            if r.purpose == "goal-pick":
                if g["op"] not in {"pickup", "putnext"} or not ref_match(
                    current, m.origins.get(r.front, r.front), g["a"]
                ):
                    return hold("not authorized source")
            elif r.purpose == "unlock-key":
                door = m.tiles.get(r.evidence)
                if (
                    current.kind != "key"
                    or not door
                    or door.kind != "door"
                    or door.color != current.color
                    or (r.evidence not in blocked and door.state != "locked")
                ):
                    return hold("no observed matching locked door")
            elif r.purpose == "unblock":
                if m.removal_gain(r.front) <= 0:
                    return hold("no visible path/frontier gain from obstacle removal")
            else:
                return hold("pickup purpose unsupported")
        elif r.action == "drop":
            if carried is None or current.kind != "floor":
                return hold("no observed carry or drop floor unavailable")
            if r.purpose == "putnext":
                b = m.visible.get(r.evidence)
                if (
                    g["op"] != "putnext"
                    or not ref_match(carried.tile, carried.origin, g["a"])
                    or not ref_match(b, m.origins.get(r.evidence, r.evidence), g["b"])
                    or manhattan(r.front, r.evidence) != 1
                ):
                    return hold(
                        "placement target/relationship not authorized and visible"
                    )
            elif r.purpose == "free-hand":
                if carried is None:
                    return hold("no item to relocate")
                # Do not gratuitously drop a retained goal item on a door.
                # The drop must be a known floor, needed for the next pickup
                # or matching key, and independently observed.
                if m.storage_cost(r.front) > 0:
                    return hold("drop would block known passage/door access")
                if carried.purpose not in {"unblock", "unlock-key"} and g["op"] not in {
                    "pickup",
                    "putnext",
                }:
                    obstacle = m.tiles.get(r.evidence)
                    if not obstacle or not (
                        (obstacle.kind in MOVABLE and m.removal_gain(r.evidence) > 0)
                        or (
                            obstacle.kind == "door"
                            and (obstacle.state == "locked" or r.evidence in blocked)
                        )
                    ):
                        return hold("no visible need for free hand")
            else:
                return hold("drop purpose unsupported")
        else:
            return hold("primitive not allowlisted")
        self.admitted.append(
            {
                "sequence": f.sequence,
                "generation": l.generation,
                "goal": l.current,
                "action": r.action,
                "purpose": r.purpose,
                "front": list(r.front),
                "visible": current.__dict__,
                "captureSha": r.image_hash,
                "evidence": list(r.evidence) if r.evidence else None,
            }
        )
        return True
