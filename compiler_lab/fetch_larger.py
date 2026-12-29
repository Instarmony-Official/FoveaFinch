"""Optional, bounded public-file download, pinned digest; no installer or remote code.
Portable runner extraction is confined to this project's ignored .tools folder."""

import hashlib, json, os, time, zipfile
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = [
    dict(
        path=".tools/llama-b13741-win-vulkan.zip",
        size=31199912,
        sha="8e1d647036d8b755c55bcba6d0fd826a0cfed07acfe918573f5dd42f0866b615",
        url="https://github.com/ggml-org/llama.cpp/releases/download/b13741/llama-b13741-bin-win-vulkan-x64.zip",
    ),
    dict(
        path=".models/Qwen3-8B-Q6_K.gguf",
        size=6725899040,
        sha="cb042ccd76795a8830d6be6bd4165245847cc68e41797b13bd61aed4c2cfbce6",
        url="https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/6a569868d07d3bd59e8b97fb001bf8c0b254bb20/Qwen3-8B-Q6_K.gguf",
    ),
]


def good(path, x):
    if not path.is_file() or path.stat().st_size != x["size"]:
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == x["sha"]


def fetch(x, deadline):
    p = ROOT / x["path"]
    p.parent.mkdir(exist_ok=True, parents=True)
    tmp = p.with_suffix(p.suffix + ".part")
    if good(p, x):
        return p
    count = 0
    while time.monotonic() < deadline and count < 12:
        have = tmp.stat().st_size if tmp.exists() else 0
        if have == x["size"] and good(tmp, x):
            os.replace(tmp, p)
            return p
        headers = {"User-Agent": "FoveaFinch-optional-local-baseline/1"}
        if have:
            headers["Range"] = f"bytes={have}-"
        t = time.monotonic()
        n = 0
        try:
            req = Request(
                x["url"]
                + (
                    "?download=true&offset=" + str(have)
                    if "huggingface" in x["url"]
                    else ""
                ),
                headers=headers,
            )
            with urlopen(req, timeout=25) as response:
                append = have and response.status == 206
                if append and not response.headers.get("Content-Range", "").startswith(
                    f"bytes {have}-"
                ):
                    raise RuntimeError("unexpected range")
                with tmp.open("ab" if append else "wb") as f:
                    while time.monotonic() < deadline:
                        chunk = response.read(2**20)
                        if not chunk:
                            break
                        f.write(chunk)
                        n += len(chunk)
                        # One connection, capped at 18 MB/s to leave normal computer use headroom.
                        wait = n / 18_000_000 - (time.monotonic() - t)
                        if wait > 0:
                            time.sleep(wait)
            if good(tmp, x):
                os.replace(tmp, p)
                print("verified", p.name, flush=True)
                return p
        except Exception as e:
            print(
                p.name,
                "resume from",
                tmp.stat().st_size if tmp.exists() else 0,
                type(e).__name__,
                flush=True,
            )
        count += 1
    raise RuntimeError("optional bounded download incomplete: " + p.name)


def main():
    seconds = int(os.getenv("FOVEA_DOWNLOAD_SECONDS", "480"))
    if not 1 <= seconds <= 480:
        raise ValueError("bounded download seconds")
    deadline = time.monotonic() + seconds
    zip_path = fetch(ARTIFACTS[0], deadline)
    out = ROOT / ".tools" / "llama-b13741-vulkan"
    out.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            dst = (out / info.filename).resolve()
            if not dst.is_relative_to(out.resolve()):
                raise RuntimeError("archive path outside project")
        z.extractall(out)
    weight = fetch(ARTIFACTS[1], deadline)
    print("ready", weight.name, flush=True)


if __name__ == "__main__":
    main()
