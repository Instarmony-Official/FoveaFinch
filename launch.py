"""Open only our own local app. Reuse it if already running."""

import argparse, json, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8786"


def ours():
    try:
        with urllib.request.urlopen(URL + "/health", timeout=1) as r:
            return json.load(r).get("app") == "FoveaFinch"
    except Exception:
        return False


if __name__ == "__main__":
    if ours():
        webbrowser.open(URL)
    else:
        server = subprocess.Popen(
            [sys.executable, "-u", str(ROOT / "serve.py")], cwd=ROOT
        )
        for _ in range(50):
            if ours():
                webbrowser.open(URL)
                break
            if server.poll() is not None:
                sys.exit("Cannot start local server. Check port 8786.")
            time.sleep(0.12)
        try:
            server.wait()
        except KeyboardInterrupt:
            server.terminate()
