"""Versioned verified output ownership for real spreadsheet formula updates."""

import time
from .contracts import CELLS, compile_one
from sheet_lab.vision import source_digest, HX0, HX1, Y0, DY


class FlowExecutor:
    def __init__(self, e, reader, versions):
        self.e = e
        self.reader = reader
        self.versions = versions
        f = e.capture("initial-screen")
        self.rows, self.initialReadMs = reader.read(f)
        self.sourceSha = source_digest(f)
        self.initialSourceSha = self.sourceSha
        self.owned = {}
        self.history = []
        self.observations = []
        self.stopped = False
        self.violations = 0
        self.errors = []
        if any(not reader.blank(f, i) for i in range(8)):
            raise RuntimeError("result cells not initially blank")

    def now(self):
        return 1000 * (time.perf_counter() - self.e.started)

    def observe(self, f=None, reason="observation"):
        f = self.e.frame() if f is None else f
        self.reader.check(f)
        h = source_digest(f)
        if h == self.sourceSha:
            return False
        rows, ms = self.reader.read(f)
        self.rows = rows
        self.sourceSha = h
        self.observations.append(
            {
                "atMs": self.now(),
                "reason": reason,
                "rows": rows,
                "sourceSha": h,
                "readMs": ms,
            }
        )
        return True

    def allow(self, cell):
        self.e.allow()
        if self.stopped or cell not in CELLS or cell not in self.versions:
            raise RuntimeError("revoked/outside typed output scope")
        f = self.e.frame()
        self.reader.check(f)
        if source_digest(f) != self.sourceSha:
            raise RuntimeError("stale source pixels")
        return f

    def coords(self, cell):
        i = int(cell[1]) - 2
        return (HX0 + HX1) // 2, Y0 + i * DY + DY // 2, i

    def _clear(self, cell):
        if cell not in self.owned:
            raise RuntimeError("cannot clear unowned output")
        x, y, i = self.coords(cell)
        f = self.allow(cell)
        if self.reader.blank(f, i):
            raise RuntimeError("owned output unexpectedly blank")
        self.e.click(x, y)
        if not self.reader.selection(self.e.frame(), i):
            raise RuntimeError("visible owned output not selected")
        self.e.key("Delete")
        f = self.e.frame()
        self.reader.check(f)
        if source_digest(f) != self.sourceSha or not self.reader.blank(f, i):
            raise RuntimeError("actual clear postcondition")
        self.owned.pop(cell)
        return f

    def revoke(self, cell, old_version, reason, request_id=None):
        t = self.now()
        r = {
            "kind": "revoke",
            "cell": cell,
            "version": old_version,
            "reason": reason,
            "atMs": t,
            "pendingRequest": request_id,
            "inputStart": len(self.e.trace),
            "ok": False,
        }
        try:
            if cell in self.owned:
                if (
                    self.owned[cell]["version"] != old_version
                    or self.versions.get(cell) == old_version
                ):
                    raise RuntimeError("owned version mismatch")
                self._clear(cell)
                self.e.capture(f"revoke-{len(self.history) + 1:02d}-{cell}")
            r["ok"] = True
        except (RuntimeError, ValueError, KeyError, TypeError) as exc:
            r["error"] = type(exc).__name__ + ": " + str(exc)
            self.errors.append(r["error"])
            self.stopped = True
        r["doneAtMs"] = self.now()
        r["firstInputMs"] = (
            self.e.trace[r["inputStart"]]["atMs"]
            if len(self.e.trace) > r["inputStart"]
            else None
        )
        r["inputCount"] = len(self.e.trace) - r["inputStart"]
        self.history.append(r)
        return r["ok"]

    def enact(
        self,
        output,
        version,
        current_version,
        reason,
        source_event=None,
        request_id=None,
    ):
        cell = output.get("cell") if isinstance(output, dict) else None
        r = {
            "kind": "formula",
            "contract": output,
            "cell": cell,
            "version": version,
            "currentVersion": current_version,
            "sourceSha": self.sourceSha,
            "reason": reason,
            "sourceEvent": source_event,
            "pendingRequest": request_id,
            "atMs": self.now(),
            "inputStart": len(self.e.trace),
            "ok": False,
        }
        try:
            if version != current_version or self.versions.get(cell) != current_version:
                raise RuntimeError("stale goal version")
            f = self.allow(cell)
            x, y, i = self.coords(cell)
            ticket = compile_one(output, self.rows)
            r["ticket"] = ticket
            last = self.owned.get(cell)
            if last and last["version"] != version:
                raise RuntimeError("old output first needs revocation")
            if last and last["formula"] == ticket["formula"]:
                value = self.reader.number(f, i)
                if value == ticket["expected"]:
                    # The actual editor recalculated its existing formula; no ordinary input.
                    last["value"] = value
                    r["kind"] = "verify-existing"
                    r["actual"] = value
                    r["ok"] = True
            if not r["ok"]:
                if last:
                    self._clear(cell)
                f = self.allow(cell)
                if not self.reader.blank(f, i):
                    raise RuntimeError("unowned output not empty")
                self.e.click(x, y, double=True)
                f = self.e.capture(f"selected-{len(self.history) + 1:02d}-{cell}")
                if not self.reader.selection(f, i):
                    raise RuntimeError("not visibly selected")
                self.e.type_formula(ticket["formula"])
                if not self.reader.selection(self.e.frame(), i):
                    raise RuntimeError("selection lost before Enter")
                self.e.key("Enter")
                f = self.e.capture(f"result-{len(self.history) + 1:02d}-{cell}")
                self.reader.check(f)
                if source_digest(f) != self.sourceSha:
                    raise RuntimeError("source changed during formula")
                value = self.reader.number(f, i)
                if value != ticket["expected"]:
                    raise RuntimeError("visible formula output differs")
                self.owned[cell] = {
                    "version": version,
                    "formula": ticket["formula"],
                    "value": value,
                }
                r["actual"] = value
                r["ok"] = True
        except (RuntimeError, ValueError, KeyError, TypeError) as exc:
            r["error"] = type(exc).__name__ + ": " + str(exc)
            self.errors.append(r["error"])
            self.stopped = True
        r["doneAtMs"] = self.now()
        r["firstInputMs"] = (
            self.e.trace[r["inputStart"]]["atMs"]
            if len(self.e.trace) > r["inputStart"]
            else None
        )
        r["inputCount"] = len(self.e.trace) - r["inputStart"]
        self.history.append(r)
        return r["ok"]

    def finish(self):
        f = self.e.capture("final-screen")
        try:
            self.observe(f, "final-observation")
        except RuntimeError as exc:
            self.errors.append(type(exc).__name__)
            self.stopped = True
        values = {}
        for i, cell in enumerate(CELLS):
            try:
                v = self.reader.number(f, i)
                if v is not None:
                    values[cell] = v
            except RuntimeError:
                values[cell] = "unreadable"
        return {
            "actualValues": values,
            "initialSourceSha": self.initialSourceSha,
            "finalSourceSha": source_digest(f),
            "finalObservedRows": self.rows,
            "outsideOutputCellsBlank": all(
                self.reader.blank(f, i) for i in range(4, 8)
            ),
            "initialReadMs": self.initialReadMs,
            "observedSourceChanges": self.observations,
            "ownedCurrent": self.owned,
            "history": self.history,
            "actualUiTrace": self.e.trace,
            "executorErrors": self.errors,
            "firstUiInputMs": self.e.trace[0]["atMs"] if self.e.trace else None,
        }
