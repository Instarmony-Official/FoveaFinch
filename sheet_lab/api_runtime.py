"""Optional user-configured loopback OpenAI-compatible planner. No credentials in Git."""

import json
import re
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError

TOTAL_TOKENS = 16384
REQUEST_SECONDS = 140


class ApiRuntime:
    def __init__(self, base, model, key, public_name, effort="max"):
        p = urlsplit(base)
        if (
            p.scheme != "http"
            or p.hostname not in ("127.0.0.1", "localhost", "::1")
            or p.username
            or p.password
            or p.query
            or p.fragment
        ):
            raise ValueError("API must be explicitly configured loopback HTTP")
        if not model or not key or not public_name:
            raise ValueError("explicit configuration required")
        self.base = base.rstrip("/")
        self.model = model
        self.key = key
        self.public_name = public_name
        self.effort = effort
        self.calls = 0
        self.init_ms = 0.0

    def request(self, path, payload=None, timeout=REQUEST_SECONDS):
        req = Request(
            self.base + path,
            data=None
            if payload is None
            else json.dumps(payload, ensure_ascii=False).encode("utf8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.key,
            },
        )
        with urlopen(req, timeout=timeout) as r:
            return json.load(r)

    def identify(self):
        t = time.perf_counter()
        try:
            d = self.request("/models", timeout=8)
            found = any(
                m.get("id") == self.model
                for m in d.get("data", [])
                if isinstance(m, dict)
            )
            return {
                "listedExactRequestedModel": found,
                "listAvailable": True,
                "elapsedMs": 1000 * (time.perf_counter() - t),
            }
        except Exception as exc:
            return {
                "listedExactRequestedModel": None,
                "listAvailable": False,
                "errorType": type(exc).__name__,
                "httpStatus": exc.code if isinstance(exc, HTTPError) else None,
            }

    def sanitize(self, text):
        if not isinstance(text, str):
            return ""
        # Responses are untrusted. Do not publish routing identifiers, key,
        # request URLs or provider-identifying metadata.
        for v in (self.key, self.model, self.base):
            if v:
                text = text.replace(v, "[redacted]")
        text = re.sub(r"(?i)https?://[^\s\"'<>]+", "[redacted-url]", text)
        text = re.sub(r"(?i)\bsk-[a-z0-9_-]{12,}\b", "[redacted-key]", text)
        text = re.sub(
            r"(?i)\b(?:chatcmpl|req|request|trace)[-_][a-z0-9_-]{12,}\b",
            "[redacted-id]",
            text,
        )
        return text

    @staticmethod
    def used(u):
        # Strict usage whitelist: no IDs, endpoint, route, billing account or raw metadata.
        out = {
            k: u[k]
            for k in (
                "prompt_tokens",
                "completion_tokens",
                "total_tokens",
                "reasoning_tokens",
            )
            if isinstance(u.get(k), int)
        }
        for name, fields in (
            (
                "completion_tokens_details",
                (
                    "reasoning_tokens",
                    "accepted_prediction_tokens",
                    "rejected_prediction_tokens",
                ),
            ),
            ("prompt_tokens_details", ("cached_tokens",)),
        ):
            d = u.get(name)
            if isinstance(d, dict):
                out[name] = {k: d[k] for k in fields if isinstance(d.get(k), int)}
        return out

    def infer(self, system, user, timeout=REQUEST_SECONDS, max_tokens=TOTAL_TOKENS):
        t = time.perf_counter()
        self.calls += 1
        try:
            d = self.request(
                "/chat/completions",
                {
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "reasoning_effort": self.effort,
                    "max_tokens": max_tokens,
                    "stream": False,
                },
                timeout=timeout,
            )
            ch = d["choices"][0]
            msg = ch["message"]
            raw = msg.get("content") or ""
            reason = msg.get("reasoning_content") or msg.get("reasoning") or ""
            if (
                isinstance(raw, str)
                and raw.lstrip().startswith("<think>")
                and "</think>" in raw
            ):
                inner, raw = raw.split("</think>", 1)
                reason = (reason if isinstance(reason, str) else "") + inner
            u = self.used(d.get("usage") or {})
            finish = ch.get("finish_reason")
            if finish not in (
                "stop",
                "length",
                "tool_calls",
                "content_filter",
                "function_call",
            ):
                finish = "other"
            return {
                "raw": self.sanitize(raw),
                "finish": finish,
                "elapsedMs": round(1000 * (time.perf_counter() - t), 2),
                "inputTokens": u.get("prompt_tokens"),
                "outputTokens": u.get("completion_tokens"),
                "usage": u,
                "reasoningReturned": bool(reason),
                "reasoningCharCount": len(reason) if isinstance(reason, str) else None,
                "requestedEffort": self.effort,
                "requestedMaxCompletion": max_tokens,
                "publicModel": self.public_name,
            }
        except Exception as exc:
            return {
                "raw": "",
                "finish": "transport_error",
                "elapsedMs": round(1000 * (time.perf_counter() - t), 2),
                "inputTokens": None,
                "outputTokens": None,
                "usage": {},
                "errorType": type(exc).__name__,
                "httpStatus": exc.code if isinstance(exc, HTTPError) else None,
                "requestedEffort": self.effort,
                "requestedMaxCompletion": max_tokens,
                "publicModel": self.public_name,
            }

    def probe(self):
        return self.infer(
            "Return the requested one valid JSON object, no prose.",
            'Return exactly {"ok":true}',
            max_tokens=512,
            timeout=45,
        )
