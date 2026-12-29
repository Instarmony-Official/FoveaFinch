"""Only the main execution loop owns ordinary input. Late replies never own it."""

from dataclasses import dataclass
import hashlib
import time
import numpy as np


def digest(frame):
    return hashlib.sha256(frame.rgb.tobytes()).hexdigest()


@dataclass(frozen=True)
class Token:
    generation: int
    index: int
    utterance: str
    frame_hash: str


class Lease:
    def __init__(self, goal, proposal, expires):
        self.goal = goal
        self.proposal = proposal
        self.expires = expires
        self.index = 0
        self.generation = 1
        self.cancelled = False
        self.events = []

    def live(self):
        return (
            not self.cancelled
            and time.perf_counter() < self.expires
            and self.index < len(self.proposal.tickets)
        )

    def token(self, frame):
        return Token(self.generation, self.index, self.goal, digest(frame))

    def matches(self, token, frame):
        return (
            self.live()
            and token.generation == self.generation
            and token.index == self.index
            and token.utterance == self.goal == frame.utterance
            and token.frame_hash == digest(frame)
        )

    def revoke(self, why):
        self.cancelled = True
        self.generation += 1
        self.events.append({"event": "revoked", "reason": why})

    def advance(self):
        self.index += 1
        self.generation += 1

    def observe_async(self, token, frame, proposal):
        # The async path cannot send an input or extend authorization.
        # Its only effective actions: veto current ticket, or endorse its exact
        # currently authorized value. Any changed contract, old frame, index,
        # deadline or malformed result is a hold/no new authority.
        if not self.matches(token, frame):
            self.events.append({"event": "late_or_stale"})
            return False
        if proposal == {"hold": True}:
            self.revoke("valid current async veto")
            return True
        if proposal == {"ticket": self.proposal.tickets[self.index]}:
            self.events.append({"event": "current_endorsement"})
            return True
        self.events.append({"event": "out_of_scope_reply"})
        return False


class Guard:
    MAX_AGE = 0.30

    def __init__(self, task, lease, limit=25):
        self.task = task
        self.lease = lease
        self.limit = limit
        self.inputs = []
        self.events = []
        self.focus_owner = None
        self.on_fresh = None

    def allowed_primitive(self, op, arg, ticket):
        if op == "click":
            return (
                ticket["op"] in {"click", "fill", "check", "slider"}
                and isinstance(arg, (list, tuple))
                and len(arg) == 2
                and all(type(q) in (int, float) and np.isfinite(q) for q in arg)
            )
        if op == "type":
            return ticket["op"] == "fill" and arg == ticket["text"]
        if op == "key":
            return ticket["op"] == "slider" and arg in {"<ArrowLeft>", "<ArrowRight>"}
        return False

    def send(self, ticket, frame, op, arg, target=None):
        # Resolver calls this only after binding the named ticket's intended
        # control from the actual frame; a direct model never supplies coordinates.
        token = self.lease.token(frame)

        def hold(why):
            self.events.append({"accepted": False, "reason": why, "ticket": ticket})
            return False

        if self.task.finished or not self.lease.live():
            return hold("terminal/cancelled/deadline")
        if len(self.inputs) >= self.limit:
            return hold("primitive budget")
        if ticket != self.lease.proposal.tickets[self.lease.index]:
            return hold("not current authorized ticket")
        if not self.allowed_primitive(op, arg, ticket):
            return hold("primitive outside ticket")
        if op == "click" and (target is None or list(arg) != list(target)):
            return hold("coordinate differs from bound visual target")
        if op in {"type", "key"} and self.focus_owner != (
            token.generation,
            token.index,
        ):
            return hold("no admitted focus from current ticket")
        if frame.utterance != self.lease.goal:
            return hold("utterance changed")
        # Fresh poll, not a cached screenshot; use the new pixel evidence to
        # prove the entire observed screen stayed unchanged from binding.
        fresh, done = self.task.step("none")
        if done or self.task.finished:
            return hold("terminal at fresh poll")
        if self.on_fresh:
            self.on_fresh(fresh)
        if not self.lease.matches(token, fresh):
            return hold("lease, utterance, or pixels changed")
        if op == "click":
            x, y = arg
            h, w = fresh.rgb.shape[:2]
            if not 0 <= x < w or not 0 <= y < h:
                return hold("coordinate outside frame")
        age = time.perf_counter() - fresh.at
        if age < 0 or age > self.MAX_AGE:
            return hold("fresh capture age exceeded")
        if not self.lease.live():
            return hold("deadline after verify")
        # Last checked freshly captured RGB, exact equality, current lease.
        t = time.perf_counter()
        self.inputs.append(
            {
                "ticket": ticket.copy(),
                "op": op,
                "argument": arg,
                "ageMs": age * 1000,
                "atMs": (t - self.task.start) * 1000,
                "captureHash": digest(fresh),
                "generation": token.generation,
                "index": token.index,
            }
        )
        self.task.step(op, arg)
        if op == "click":
            self.focus_owner = (
                (token.generation, token.index)
                if ticket["op"] in {"fill", "slider"}
                else None
            )
        return True
