"""Private ephemeral configuration for a bounded real formal workflow study."""

import getpass
import json
import os
from sheet_lab.api_runtime import ApiRuntime

PUBLIC_MODEL = "deepseek-v4.1-flash-1214 max"


def main():
    base = os.environ.get("FOVEA_API_BASE") or getpass.getpass(
        "Authorized loopback base (hidden): "
    )
    model = os.environ.get("FOVEA_API_MODEL") or getpass.getpass(
        "Exact routing identifier (hidden): "
    )
    key = os.environ.get("FOVEA_API_KEY") or getpass.getpass("Credential (hidden): ")
    rt = ApiRuntime(base, model, key, PUBLIC_MODEL, effort="max")
    identified = rt.identify()
    print("Private model identification:", json.dumps(identified), flush=True)
    if identified.get("listedExactRequestedModel") is not True:
        print("Exact model not confirmed; no inference.")
        return
    while True:
        try:
            line = input("Private workflow command (study LABEL, quit): ").strip()
        except EOFError:
            break
        if line == "quit":
            break
        s = line.split()
        if len(s) != 2 or s[0] != "study" or not s[1].isalnum():
            print("Invalid command.")
            continue
        try:
            from .study import run

            run(rt, s[1])
        except Exception as exc:
            # Error type only: never echo raw provider/route/config.
            print("Workflow operation failed:", type(exc).__name__, flush=True)
    print("Private session ended.", flush=True)


if __name__ == "__main__":
    main()
