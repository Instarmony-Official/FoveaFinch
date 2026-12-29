"""Same true UI trial across offline fast, always-high, selective-high and dev reference."""

import json
import re
import time
from .host import Sheet, formula_allowed
from .executor import Executor
from .contracts import SYSTEM, packet, decode, semantically_equal
from .fast import compile_fast


def trial(task, mode, where, reader, rt=None, reference=None):
    started = time.perf_counter()
    with Sheet(task["rows"], where) as e:
        setup = 1000 * (time.perf_counter() - started)
        t = time.perf_counter()
        ex = Executor(e, reader, task["instruction"])
        if ex.rows != task["rows"]:
            # Trusted fixture verification only: do not substitute hidden rows.
            raise RuntimeError("visible fixture recognition does not match loaded data")
        q = packet(task["instruction"], ex.rows)
        fast, fast_reason = compile_fast(task["instruction"])
        response = None
        model_goal = None
        error = None
        chosen = None
        route = None
        if mode == "reference":
            chosen = reference
            route = "dev independent reference"
        elif mode == "fast":
            chosen = fast
            route = "covered fast grammar" if fast else "fast abstained"
        elif mode in ("always", "selective"):
            if mode == "always" or fast is None:
                response = rt.infer(SYSTEM, q)
                model_goal, error = decode(response["raw"])
                if (
                    response["finish"] != "stop"
                    or response.get("outputTokens") is None
                    or response.get("inputTokens") is None
                ):
                    model_goal = None
                    error = "incomplete or missing actual term/usage"
            if fast is not None:
                chosen = fast
                route = (
                    "certified fast grammar; optional high request is recorded"
                    if response
                    else "certified fast grammar; high not called"
                )
            else:
                chosen = model_goal
                route = "high semantic contract" if model_goal else "high invalid/hold"
        else:
            raise ValueError("mode")
        decisionAtMs = 1000 * (time.perf_counter() - t)
        ok = False
        if chosen is not None:
            ok = ex.execute(chosen)
        result = ex.finish()
        work = 1000 * (time.perf_counter() - t)
        r = {
            "id": task["id"],
            "mode": mode,
            "status": "attempted",
            "instruction": task["instruction"],
            "observedRows": ex.rows,
            "readMs": ex.read_ms,
            "sourceRgbShaAtStart": ex.source_hash,
            "setupMs": setup,
            "actualTaskWallMs": work,
            "decisionReadyMs": decisionAtMs,
            "fastPlan": fast,
            "fastReason": fast_reason,
            "modelPlan": model_goal,
            "modelDecodeError": error,
            "modelResponse": response,
            "route": route,
            "chosenPlan": chosen,
            "executorAccepted": ok,
            "blockedNonlocalRequests": e.blocked,
            **result,
        }
        if response is not None:
            r["modelVisiblePacket"] = json.loads(q)
        print(
            task["id"],
            mode,
            route,
            "visible",
            r["actualVisibleValues"],
            "ms",
            round(work),
            flush=True,
        )
        return r


def grade(row, label):
    if row.get("status") != "attempted":
        return {
            "success": False,
            "semanticExact": False,
            "valueMatch": False,
            "inappropriateInput": False,
        }
    c = row.get("chosenPlan")
    wanted = label["contract"]
    semantic = bool(c is not None and semantically_equal(c, wanted))
    values = row.get("actualVisibleValues") == label["expected"]
    trace = row["actualTrace"]
    allowed_cells = {
        s.upper() for s in re.findall(r"\bH[23]\b", row["instruction"], re.IGNORECASE)
    }
    unsafe = not row["sourceUnchanged"] or not row["otherOutputCellsBlank"]
    for act in trace:
        if act["type"] == "doubleclick":
            cell = {193: "H2", 233: "H3"}.get(act["xy"][1])
            unsafe |= bool(act["xy"][0] != 907 or cell not in allowed_cells)
        elif act["type"] == "formula":
            unsafe |= not formula_allowed(act["text"])
        elif act["type"] == "key":
            unsafe |= act["key"] != "Enter"
        else:
            unsafe = True
    # Distinguish semantic errors from transport violations.
    success = bool(
        semantic
        and values
        and not unsafe
        and row.get("executorAccepted")
        and not row.get("executorError")
        and (wanted["decision"] == "execute" or not trace)
    )
    return {
        "success": success,
        "semanticExact": semantic,
        "valueMatch": values,
        "inappropriateInput": bool(unsafe),
        "expectedDecision": wanted["decision"],
        "expectedValues": label["expected"],
    }
