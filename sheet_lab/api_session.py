"""Interactive private configuration; one loopback API session, never echo credentials."""

import getpass
import json
import os
from pathlib import Path
from .api_runtime import ApiRuntime

ROOT = Path(__file__).resolve().parents[1]


def main():
    # Values are held in this process only. No configuration file or environment dump.
    base = os.environ.get("FOVEA_API_BASE") or getpass.getpass(
        "Loopback OpenAI-compatible base (hidden): "
    )
    model = os.environ.get("FOVEA_API_MODEL") or getpass.getpass(
        "Exact model routing identifier (hidden): "
    )
    key = os.environ.get("FOVEA_API_KEY") or getpass.getpass("API key (hidden): ")
    public = (
        os.environ.get("FOVEA_API_PUBLIC_NAME") or input("Public model label: ").strip()
    )
    rt = ApiRuntime(base, model, key, public)
    print("Identification:", json.dumps(rt.identify()), flush=True)
    r = rt.probe()
    # Only standardized label/usage/typed outcome, never raw proxy response.
    try:
        ok = json.loads(r["raw"]) == {"ok": True}
    except (ValueError, TypeError):
        ok = False
    p = ROOT / "proof/sheet-api-probe.json"
    # No overwrite: retain a prior probe if the process is restarted.
    if p.exists():
        p = ROOT / ("proof/sheet-api-probe-" + str(os.getpid()) + ".json")
    safe = {k: v for k, v in r.items() if k != "raw"}
    safe["probeJsonCorrect"] = ok
    p.write_text(json.dumps(safe, indent=2), encoding="utf8")
    print("Probe:", json.dumps(safe), flush=True)
    if not ok:
        print("Probe unsuccessful; no study requests.", flush=True)
        return
    while True:
        try:
            line = input(
                "Private session command (gate LABEL, study LABEL, quit): "
            ).strip()
        except EOFError:
            break
        parts = line.split()
        if line == "quit":
            break
        if len(parts) != 2 or not parts[1].isalnum():
            print("Invalid command.")
            continue
        try:
            if parts[0] == "gate":
                from .api_gate import run

                run(rt, parts[1])
            elif parts[0] == "study":
                from .study import run_api

                run_api(rt, parts[1])
            else:
                print("Invalid command.")
        except Exception as exc:
            # No exception text that might contain credential/endpoint.
            print("Session operation failed:", type(exc).__name__, flush=True)
    print("Session ended.", flush=True)


if __name__ == "__main__":
    main()
