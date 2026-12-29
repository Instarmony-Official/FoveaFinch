"""Private optional max-effort planner with an explicit image-modality admission probe."""

import base64
import time
from io import BytesIO
from urllib.error import HTTPError
from PIL import Image
from sheet_lab.api_runtime import ApiRuntime, TOTAL_TOKENS, REQUEST_SECONDS

PUBLIC_MODEL = "deepseek-v4.1-flash-1214 max"


class ScreenApi(ApiRuntime):
    def infer_screen(
        self, system, user, frames=(), timeout=REQUEST_SECONDS, max_tokens=TOTAL_TOKENS, encoding="PNG"
    ):
        # Frame payloads contain only synthetic benchmark viewport, never personal UI.
        if not frames:
            return self.infer(system, user, timeout=timeout, max_tokens=max_tokens)
        t = time.perf_counter()
        self.calls += 1
        try:
            content = [{"type": "text", "text": user}]
            for frame in frames:
                buf = BytesIO()
                if not isinstance(frame, Image.Image):
                    frame = Image.fromarray(frame)
                frame.convert("RGB").save(buf, format=encoding, **({"quality": 82} if encoding == "JPEG" else {}))
                content.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": ("data:image/jpeg;base64," if encoding == "JPEG" else "data:image/png;base64,")
                            + base64.b64encode(buf.getvalue()).decode("ascii")
                        },
                    }
                )
            q = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": content},
                ],
                "reasoning_effort": self.effort,
                "max_tokens": max_tokens,
                "stream": False,
            }
            d = self.request("/chat/completions", q, timeout=timeout)
            ch = d["choices"][0]
            msg = ch["message"]
            raw = msg.get("content") or ""
            reason = msg.get("reasoning_content") or msg.get("reasoning") or ""
            if (
                isinstance(raw, str)
                and raw.lstrip().startswith("<think>")
                and "</think>" in raw
            ):
                _, raw = raw.split("</think>", 1)
                reason = reason or "present"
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
                "requestedEffort": self.effort,
                "requestedMaxCompletion": max_tokens,
                "publicModel": self.public_name,
                "imageCount": len(frames),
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
                "imageCount": len(frames),
            }
