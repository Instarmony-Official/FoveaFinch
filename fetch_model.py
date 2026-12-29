"""Optional one-time public download. Auth-free. Only pinned, inert model data; no remote code."""

import concurrent.futures, hashlib, json, os
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import quote
import sys

big = "--4b" in sys.argv
repo, rev = (
    ("Qwen/Qwen3-4B-Instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")
    if big
    else ("Qwen/Qwen3-0.6B", "c1899de289a04d12100db370d81485cdf75e47ca")
)
out = Path(__file__).resolve().parent / ".models" / repo.split("/")[-1]


def fetch(x):
    name = x["rfilename"]
    url = f"https://huggingface.co/{repo}/resolve/{rev}/{quote(name)}?download=true"
    dst = out / name
    tmp = dst.with_suffix(dst.suffix + ".part")

    def good(path):
        if not path.is_file() or path.stat().st_size != x["size"]:
            return False
        with path.open("rb") as f:
            if "lfs" in x:
                return (
                    hashlib.file_digest(f, "sha256").hexdigest() == x["lfs"]["sha256"]
                )
            h = hashlib.sha1(f"blob {x['size']}\0".encode())
            h.update(f.read())
            return h.hexdigest() == x["blobId"]

    if good(dst):
        return
    # Resume interrupted public HTTP downloads. Validate both byte range and final hash.
    for attempt in range(8):
        have = tmp.stat().st_size if tmp.exists() else 0
        if have == x["size"]:
            break
        headers = {"User-Agent": "FoveaFinch-local-demo/1"}
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            u = url + f"&offset={have}"
            with urlopen(Request(u, headers=headers), timeout=45) as r:
                append = bool(have and r.status == 206)
                if append and not r.headers.get("Content-Range", "").startswith(
                    f"bytes {have}-"
                ):
                    raise RuntimeError("incorrect resume offset")
                with tmp.open("ab" if append else "wb") as f:
                    for chunk in iter(lambda: r.read(2**20), b""):
                        f.write(chunk)
        except (OSError, TimeoutError) as e:
            print(
                name,
                "paused at",
                tmp.stat().st_size if tmp.exists() else 0,
                type(e).__name__,
                flush=True,
            )
    if not good(tmp):
        raise RuntimeError("Weight integrity/size mismatch: " + name)
    os.replace(tmp, dst)
    print("verified", name, x["size"], flush=True)


if __name__ == "__main__":
    out.mkdir(exist_ok=True, parents=True)
    with urlopen(
        f"https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true",
        timeout=20,
    ) as r:
        data = json.load(r)
    allowed = {
        "config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "model.safetensors",
        "LICENSE",
        "generation_config.json",
        "merges.txt",
        "vocab.json",
    }
    if big:
        allowed.update(
            {
                "model.safetensors.index.json",
                *[f"model-{i:05d}-of-00003.safetensors" for i in range(1, 4)],
            }
        )
    files = [x for x in data["siblings"] if x["rfilename"] in allowed]
    if not {
        "config.json",
        "tokenizer.json",
        ("model.safetensors.index.json" if big else "model.safetensors"),
    }.issubset({x["rfilename"] for x in files}):
        raise RuntimeError("unexpected model file layout")
    print(
        "downloading and verifying",
        round(sum(x["size"] for x in files) / 1e6),
        "MB",
        flush=True,
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:
        list(p.map(fetch, files))
