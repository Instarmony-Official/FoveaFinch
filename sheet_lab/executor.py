"""Guarded real spreadsheet formula executor; no hidden state or model input transport."""

import re
import time
from .contracts import validate, compile_outputs
from .vision import source_digest, HX0, HX1, Y0, DY


class Executor:
    def __init__(self, e, reader, instruction):
        self.e = e
        self.reader = reader
        self.instruction = instruction
        f = e.capture("initial-screen")
        self.rows, self.read_ms = reader.read(f)
        self.source_hash = source_digest(f)
        self.expected_cells = set(re.findall(r"\bH[23]\b", instruction, re.IGNORECASE))
        self.expected_cells = {x.upper() for x in self.expected_cells}
        self.written = {}
        self.history = []
        self.stopped = False
        self.rejected = 0
        self.error = None
        if not reader.blank(f, 0) or not reader.blank(f, 1):
            raise RuntimeError("result cells not empty at episode start")

    def admission(self, goal, expected_hash):
        self.e.allow()
        if self.stopped or expected_hash != self.source_hash:
            raise RuntimeError("revoked/stale source ticket")
        validate(goal)
        if goal["decision"] != "execute":
            return []
        if not set(o["cell"] for o in goal["outputs"]).issubset(self.expected_cells):
            raise RuntimeError("output position not explicitly requested")
        f = self.e.frame()
        self.reader.check(f)
        if source_digest(f) != expected_hash:
            raise RuntimeError("source pixels changed")
        formulas = compile_outputs(goal, self.rows)
        for ticket in formulas:
            i = int(ticket["cell"][1]) - 2
            if ticket["cell"] in self.written or not self.reader.blank(f, i):
                raise RuntimeError("output cell stale/nonempty")
        return formulas

    def execute(self, goal, expected_hash=None):
        if expected_hash is None:
            expected_hash = self.source_hash
        first = len(self.e.trace)
        try:
            formulas = self.admission(goal, expected_hash)
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self.rejected += 1
            self.error = type(exc).__name__ + ": " + str(exc)
            return False
        if not formulas:
            return True
        for ticket in formulas:
            t = time.perf_counter()
            i = int(ticket["cell"][1]) - 2
            rec = {
                "ticket": ticket,
                "admissionMs": 1000 * (t - self.e.started),
                "inputStartIndex": len(self.e.trace),
                "ok": False,
            }
            try:
                self.e.allow()
                f = self.e.frame()
                self.reader.check(f)
                if (
                    self.stopped
                    or source_digest(f) != expected_hash
                    or not self.reader.blank(f, i)
                ):
                    raise RuntimeError("stale pixels before click")
                x = (HX0 + HX1) // 2
                y = Y0 + i * DY + DY // 2
                self.e.click(x, y, double=True)
                f = self.e.capture(f"selected-{ticket['cell']}")
                if not self.reader.selection(f, i):
                    raise RuntimeError("no visible output selection")
                self.e.type_formula(ticket["formula"])
                self.e.capture(f"typed-{ticket['cell']}")
                if not self.reader.selection(self.e.frame(), i):
                    raise RuntimeError("selection changed before commit")
                self.e.key("Enter")
                f = self.e.capture(f"result-{ticket['cell']}")
                self.reader.check(f)
                if source_digest(f) != expected_hash:
                    raise RuntimeError("source changed after formula")
                actual = self.reader.number(f, i)
                self.written[ticket["cell"]] = actual
                if actual != ticket["expected"]:
                    raise RuntimeError(
                        "actual visible calculated number differs from transparent arithmetic"
                    )
                rec["actualVisibleNumber"] = actual
                rec["ok"] = True
            except (ValueError, TypeError, KeyError, RuntimeError) as exc:
                self.error = type(exc).__name__ + ": " + str(exc)
                self.stopped = True
                rec["error"] = self.error
            rec["elapsedMs"] = 1000 * (time.perf_counter() - t)
            rec["inputCount"] = len(self.e.trace) - rec["inputStartIndex"]
            self.history.append(rec)
            if not rec["ok"]:
                return False
        return len(self.e.trace) > first

    def finish(self):
        f = self.e.capture("final-screen")
        values = {}
        for i in range(2):
            try:
                v = self.reader.number(f, i)
            except RuntimeError:
                v = "unreadable"
            if v is not None:
                values[f"H{i + 2}"] = v
        # H4:H9 must remain empty. Source remains byte-identical in visible cell interiors.
        return {
            "actualVisibleValues": values,
            "sourceUnchanged": source_digest(f) == self.source_hash,
            "otherOutputCellsBlank": all(self.reader.blank(f, i) for i in range(2, 8)),
            "sourceRgbSha": self.source_hash,
            "actualTrace": self.e.trace,
            "history": self.history,
            "rejected": self.rejected,
            "executorError": self.error,
            "firstInputMs": self.e.trace[0]["atMs"] if self.e.trace else None,
        }
