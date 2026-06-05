# -*- coding: utf-8 -*-
"""DeepSeek-only 网页版后端：网页入口和 DeepSeek 代理。"""

from __future__ import annotations

import json
import os
import pathlib
import time
import urllib.error
import urllib.request
from typing import Any

from flask import Flask, jsonify, request
from flask_cors import CORS


ROOT = pathlib.Path(__file__).resolve().parent
APP_ROOT = ROOT.parent
FRONTEND_DIR = APP_ROOT / "启动项"
FRONTEND_FILE = FRONTEND_DIR / "CES情感分析.html"

DEFAULT_DEEPSEEK_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat").strip()
DEEPSEEK_TIMEOUT = float(os.environ.get("DEEPSEEK_TIMEOUT", "25"))
DEEPSEEK_RETRIES = int(os.environ.get("DEEPSEEK_RETRIES", "3"))

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
CORS(app)


class DeepSeekUnavailable(RuntimeError):
    """DeepSeek 不可用。"""


def _json_error(message: str, status: int = 400):
    return jsonify({"ok": False, "message": message}), status


def _read_json_body() -> dict[str, Any]:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _safe_error(exc: Exception) -> str:
    text = str(exc) or exc.__class__.__name__
    return text[:180]


def _normalize_deepseek_url(base_url: str) -> str:
    url = (base_url or DEFAULT_DEEPSEEK_URL).strip().rstrip("/")
    if url.endswith("/chat/completions"):
        return url
    return f"{url}/chat/completions"


def _deepseek_should_retry(status_code: int | None) -> bool:
    return status_code is None or status_code == 429 or status_code >= 500


def _call_deepseek(
    *,
    api_key: str,
    api_base: str,
    messages: list[dict[str, Any]],
    model: str | None = None,
    max_tokens: int = 1200,
    temperature: float = 0.2,
    retries: int | None = None,
) -> str:
    key = (api_key or "").strip()
    if not key:
        raise DeepSeekUnavailable("请先填写 DeepSeek Key")
    if not isinstance(messages, list) or not messages:
        raise DeepSeekUnavailable("messages 不能为空")

    payload = {
        "model": (model or DEEPSEEK_MODEL or "deepseek-chat").strip(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    endpoint = _normalize_deepseek_url(api_base or DEFAULT_DEEPSEEK_URL)
    attempts = max(1, retries if retries is not None else DEEPSEEK_RETRIES)
    last_error: Exception | None = None

    for attempt in range(attempts):
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=DEEPSEEK_TIMEOUT) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            return raw["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as exc:
            last_error = DeepSeekUnavailable(f"DeepSeek HTTP {exc.code}")
            if exc.code in (401, 403) or not _deepseek_should_retry(exc.code) or attempt == attempts - 1:
                raise last_error from exc
        except Exception as exc:
            last_error = DeepSeekUnavailable(_safe_error(exc))
            if attempt == attempts - 1:
                raise last_error from exc
        time.sleep(0.35 * (attempt + 1))

    raise DeepSeekUnavailable(_safe_error(last_error or DeepSeekUnavailable("DeepSeek 连接失败")))


@app.route("/")
def index():
    if not FRONTEND_FILE.exists():
        return "CES情感分析.html 不存在", 500
    html = FRONTEND_FILE.read_text(encoding="utf-8")
    return html, 200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify(
        {
            "ok": FRONTEND_FILE.exists(),
            "frontend": FRONTEND_FILE.exists(),
            "deepseek_default_url": DEFAULT_DEEPSEEK_URL,
            "model": DEEPSEEK_MODEL,
        }
    )


@app.route("/api/deepseek-test", methods=["POST"])
def deepseek_test():
    data = _read_json_body()
    try:
        content = _call_deepseek(
            api_key=(data.get("api_key") or "").strip(),
            api_base=(data.get("api_base") or DEFAULT_DEEPSEEK_URL).strip(),
            messages=[
                {"role": "system", "content": "只输出 JSON。"},
                {"role": "user", "content": '请只回复 {"ok":true}'},
            ],
            max_tokens=50,
            retries=int(data.get("retries") or DEEPSEEK_RETRIES),
        )
        return jsonify({"ok": True, "content": content, "provider": "DeepSeek 回答"})
    except Exception as exc:
        return jsonify({"ok": False, "message": _safe_error(exc), "provider": "参考结果，不一定正确"})


@app.route("/api/deepseek-client", methods=["POST"])
def deepseek_client():
    data = _read_json_body()
    try:
        content = _call_deepseek(
            api_key=(data.get("api_key") or "").strip(),
            api_base=(data.get("api_base") or DEFAULT_DEEPSEEK_URL).strip(),
            messages=data.get("messages"),
            model=(data.get("model") or DEEPSEEK_MODEL or "deepseek-chat").strip(),
            max_tokens=int(data.get("max_tokens") or 1200),
            temperature=float(data.get("temperature") or 0.2),
            retries=int(data.get("retries") or DEEPSEEK_RETRIES),
        )
        return jsonify({"ok": True, "provider": "DeepSeek 回答", "model": DEEPSEEK_MODEL, "content": content})
    except Exception as exc:
        return jsonify({"ok": False, "provider": "参考结果，不一定正确", "message": _safe_error(exc)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8088"))
    print(f"DeepSeek-only CES app ready at http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port)
