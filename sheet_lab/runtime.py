"""Bounded separate-thinking-and-answer runtime. Lab 006 remains unchanged."""

import hashlib
import json
from pathlib import Path
import secrets
import socket
import subprocess
import time
import zipfile
from urllib.request import Request, urlopen
from compiler_lab.fetch_larger import ARTIFACTS, good

ROOT = Path(__file__).resolve().parents[1]
PORT = 8798
THINK_TOKENS = 4096
ANSWER_TOKENS = 1024
BOUNDARY_ALLOWANCE = 16
MAX_TOKENS = THINK_TOKENS + ANSWER_TOKENS + BOUNDARY_ALLOWANCE
CONTEXT = 8192
REQUEST_SECONDS = 180
MODEL = "Qwen3-8B-Q6_K official GGUF"
RUNNER = "llama.cpp b13741 Vulkan"


class Runtime:
    def __init__(self, tag):
        if not tag.replace("-", "").isalnum():
            raise ValueError("tag")
        self.tag = tag
        self.key = secrets.token_urlsafe(32)
        self.proc = None
        self.log = None
        self.init_ms = None

    def request(self, path, body=None, timeout=REQUEST_SECONDS):
        req = Request(
            f"http://127.0.0.1:{PORT}" + path,
            data=None
            if body is None
            else json.dumps(body, ensure_ascii=False).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.key,
            },
        )
        with urlopen(req, timeout=timeout) as res:
            return json.load(res)

    def __enter__(self):
        exe = ROOT / ".tools/llama-b13741-vulkan/llama-server.exe"
        archive = ROOT / ARTIFACTS[0]["path"]
        weight = ROOT / ARTIFACTS[1]["path"]
        if not good(archive, ARTIFACTS[0]) or not good(weight, ARTIFACTS[1]):
            raise RuntimeError("pinned runtime/weight digest mismatch or not present")
        # Verify extracted executables/DLLs directly against the verified official ZIP.
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if not info.filename.lower().endswith((".exe", ".dll")):
                    continue
                dst = (exe.parent / info.filename).resolve()
                if (
                    not dst.is_relative_to(exe.parent.resolve())
                    or not dst.is_file()
                    or dst.stat().st_size != info.file_size
                ):
                    raise RuntimeError("runtime artifact mismatch")
                with dst.open("rb") as f, z.open(info) as member:
                    if (
                        hashlib.file_digest(f, "sha256").digest()
                        != hashlib.file_digest(member, "sha256").digest()
                    ):
                        raise RuntimeError("runtime artifact mismatch")
        with socket.socket() as sock:
            sock.settimeout(0.3)
            if sock.connect_ex(("127.0.0.1", PORT)) == 0:
                raise RuntimeError("local runtime port occupied")
        (ROOT / "proof").mkdir(exist_ok=True)
        self.log = (ROOT / "proof" / ("sheet-" + self.tag + "-runtime.log")).open(
            "w", encoding="utf8"
        )
        args = [
            str(exe),
            "-m",
            str(weight),
            "-ngl",
            "99",
            "-c",
            str(CONTEXT),
            "-t",
            "2",
            "-np",
            "1",
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
            "--alias",
            "sheet-8b",
            "--reasoning",
            "on",
            "--reasoning-budget",
            str(THINK_TOKENS),
            "--api-key",
            self.key,
            "--no-webui",
        ]
        t = time.perf_counter()
        self.proc = subprocess.Popen(
            args,
            cwd=exe.parent,
            stdout=self.log,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            deadline = time.monotonic() + 110
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    raise RuntimeError("local runtime exited")
                try:
                    if self.request("/health", timeout=1).get("status") == "ok":
                        self.init_ms = round((time.perf_counter() - t) * 1000, 2)
                        return self
                except (OSError, ValueError):
                    time.sleep(0.4)
            raise RuntimeError("local runtime initialization timeout")
        except Exception:
            self.close()
            raise

    def infer(self, system, user, timeout=REQUEST_SECONDS):
        start = time.perf_counter()
        result = self.request(
            "/v1/chat/completions",
            {
                "model": "sheet-8b",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0,
                "top_p": 1,
                "max_tokens": MAX_TOKENS,
                "stream": False,
                "chat_template_kwargs": {"enable_thinking": True},
            },
            timeout=max(1, min(REQUEST_SECONDS, timeout)),
        )
        m = result["choices"][0]["message"]
        raw = m.get("content") or ""
        reason = m.get("reasoning_content") or ""
        if raw.lstrip().startswith("<think>") and "</think>" in raw:
            reason += raw.split("</think>", 1)[0]
            raw = raw.split("</think>", 1)[1].strip()
        generation_ms = round((time.perf_counter() - start) * 1000, 2)
        # The engine reports total completion usage, not separately billed
        # reasoning tokens. Retokenize its two actual returned strings with
        # the same model tokenizer. These split counts are diagnostic only;
        # use usage.completion_tokens as the authoritative actual total.
        split = {}
        for name, value in (("reasoning", reason), ("answer", raw)):
            try:
                split[name] = len(
                    self.request(
                        "/tokenize", {"content": value, "add_special": False}, timeout=3
                    )["tokens"]
                )
            except (OSError, ValueError, KeyError, TypeError):
                split[name] = None
        u = result.get("usage", {})
        return dict(
            raw=raw,
            reasoning=reason,
            finish=result["choices"][0].get("finish_reason"),
            elapsedMs=round((time.perf_counter() - start) * 1000, 2),
            generationMs=generation_ms,
            returnedStringTokens=split,
            configuredThinkingTokens=THINK_TOKENS,
            answerReserveTokens=ANSWER_TOKENS,
            boundaryAllowanceTokens=BOUNDARY_ALLOWANCE,
            inputTokens=u.get("prompt_tokens"),
            outputTokens=u.get("completion_tokens"),
            usage=u,
            serverTimings=result.get("timings"),
        )

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(8)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
            self.proc = None
        if self.log is not None:
            self.log.close()
            self.log = None

    def __exit__(self, *exc):
        self.close()


def failed(exc, t):
    return dict(
        raw="",
        reasoning="",
        finish="transport_error",
        elapsedMs=round((time.perf_counter() - t) * 1000, 2),
        inputTokens=None,
        outputTokens=None,
        error=type(exc).__name__,
    )
