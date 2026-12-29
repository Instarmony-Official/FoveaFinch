"""Fetch two pinned official npm archives; verify integrity and safe extraction.
No lifecycle scripts, executable installers or external code served at runtime."""

import base64
import hashlib
import json
import tarfile
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / ".tools/sheet-upstream"
MANIFEST = ROOT / "docs/sheet/upstream.json"
ARCHIVES = (
    {
        "file": "jspreadsheet-ce-4.15.0.tgz",
        "url": "https://registry.npmjs.org/jspreadsheet-ce/-/jspreadsheet-ce-4.15.0.tgz",
        "size": 113971,
        "integrity": "sha512-1A1q7uxICxzXRiql3ZhXldFPjdt5VcFcoHSEvfvBFw9DcU7bq/gAEaqyKMJPeG+6zibpO4r+b8Dk88nIR7NKng==",
    },
    {
        "file": "jsuites-5.6.5.tgz",
        "url": "https://registry.npmjs.org/jsuites/-/jsuites-5.6.5.tgz",
        "size": 125577,
        "integrity": "sha512-lFOR/2VXVgFDuhL0tcWDDJZlagC037UQhxsLfuwqQZr9EMYaod0zmn2nb5A0EisgkKZemCQB42y3NhNg90FnmQ==",
    },
)
ASSETS = (
    "jspreadsheet-ce-4.15.0/package/dist/index.js",
    "jspreadsheet-ce-4.15.0/package/dist/jspreadsheet.css",
    "jsuites-5.6.5/package/dist/jsuites.js",
    "jsuites-5.6.5/package/dist/jsuites.css",
)


def verify_archive(p, a):
    b = p.read_bytes()
    return (
        len(b) == a["size"]
        and "sha512-" + base64.b64encode(hashlib.sha512(b).digest()).decode()
        == a["integrity"]
    )


def verify_assets():
    d = json.loads(MANIFEST.read_text(encoding="utf8"))
    if set(d["servedFilesSha256"]) != set(ASSETS):
        raise RuntimeError("unexpected upstream file manifest")
    for n, h in d["servedFilesSha256"].items():
        p = UP / n
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != h:
            raise RuntimeError("pinned local spreadsheet asset missing or changed")


def download():
    UP.mkdir(parents=True, exist_ok=True)
    for a in ARCHIVES:
        p = UP / a["file"]
        if not p.exists():
            req = Request(
                a["url"], headers={"User-Agent": "FoveaFinch-research-pinned-upstream"}
            )
            with urlopen(req, timeout=20) as r:
                b = r.read(a["size"] + 1)
            if (
                len(b) != a["size"]
                or "sha512-" + base64.b64encode(hashlib.sha512(b).digest()).decode()
                != a["integrity"]
            ):
                raise RuntimeError("official package checksum mismatch")
            p.write_bytes(b)
        if not verify_archive(p, a):
            raise RuntimeError("local package checksum mismatch")
        dst = UP / a["file"].removesuffix(".tgz")
        if not dst.exists():
            dst.mkdir()
            with tarfile.open(p) as z:
                for m in z.getmembers():
                    if not (m.isfile() or m.isdir()) or not (
                        dst / m.name
                    ).resolve().is_relative_to(dst.resolve()):
                        raise RuntimeError("unsafe archive member")
                z.extractall(dst, filter="data")
    verify_assets()
    print("verified official local spreadsheet assets")


if __name__ == "__main__":
    download()
