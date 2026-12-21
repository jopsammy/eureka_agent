"""Independent live connectivity verification for opencode providers.

Reads keys from %USERPROFILE%/.local/share/opencode/auth.json at runtime only.
Never prints or writes key material; all output is redacted and asserted clean.
Runs through test_entry_adapter.py (code-level wall inside this script too).
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = r"D:\eureka_agent"
SESSION_DIR = os.path.join(REPO_ROOT, "modules", "模块i_EurekaProkaryon", "session")
if SESSION_DIR not in sys.path:
    sys.path.insert(0, SESSION_DIR)

from model_runner import (  # noqa: E402
    DEFAULT_USER_AGENT,
    ModelBlockedError,
    ModelCallError,
    ModelRunner,
)
from provider_runner_pool import ProviderRunnerPool  # noqa: E402

MODEL = "deepseek-v4.1-flash"
GO_BASE = "https://opencode.ai/zen/go/v1"
ZEN_BASE = "https://opencode.ai/zen/v1"
WALL_S = 110.0
AVAIL_FLOOR_MB = 6144.0
RSS_LIMIT_MB = 1024.0
PROMPT = [{"role": "user", "content": "Reply with OK only."}]


class ResourceGateError(RuntimeError):
    pass


def _avail_mb() -> float:
    return round(psutil.virtual_memory().available / (1024 * 1024), 1)


def _rss_mb() -> float:
    return round(psutil.Process().memory_info().rss / (1024 * 1024), 1)


def _snap() -> dict:
    return {"avail_mb": _avail_mb(), "rss_mb": _rss_mb()}


def _check_resources() -> dict:
    s = _snap()
    if s["avail_mb"] < AVAIL_FLOOR_MB:
        raise ResourceGateError(f"avail_below_floor:{s['avail_mb']}<{AVAIL_FLOOR_MB}")
    if s["rss_mb"] > RSS_LIMIT_MB:
        raise ResourceGateError(f"rss_above_limit:{s['rss_mb']}>{RSS_LIMIT_MB}")
    return s


def _redact(text: str, secrets: list[str]) -> str:
    out = str(text)
    for s in secrets:
        if s:
            out = out.replace(s, "***")
    return out


def _load_keys() -> tuple[str, str]:
    path = os.path.expanduser("~/.local/share/opencode/auth.json")
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    def key(name: str) -> str:
        entry = data.get(name) if isinstance(data, dict) else None
        if isinstance(entry, dict):
            val = entry.get("key")
            if isinstance(val, str) and val.strip():
                return val.strip()
        return ""

    return key("opencode-go"), key("opencode")


def _summarize(resp, elapsed_ms: int) -> dict:
    text = str(getattr(resp, "text", "") or "")
    status = "PASS" if int(getattr(resp, "http_status", 0)) == 200 and bool(text.strip()) else "FAIL"
    return {
        "status": status,
        "http_status": int(getattr(resp, "http_status", 0)),
        "text_len": len(text),
        "text_excerpt": text[:80],
        "stream": bool(getattr(resp, "stream", False)),
        "chunks": int(getattr(resp, "chunks", 0) or 0),
        "elapsed_ms": elapsed_ms,
    }


def _direct(provider: str, base_url: str, key: str, stream: bool,
            secrets: list[str], session_id: str | None = None) -> dict:
    t0 = time.monotonic()
    try:
        _check_resources()
        runner = ModelRunner(api_key=key, base_url=base_url, model=MODEL,
                             timeout_s=30, ttft_timeout_s=30,
                             stream_idle_timeout_s=30, provider=provider, stream=stream)
        kwargs = {"session_id": session_id} if session_id else {}
        resp = runner.chat(PROMPT, **kwargs)
        rec = _summarize(resp, int((time.monotonic() - t0) * 1000))
        rec.update({"provider": provider, "base_url": base_url})
        return rec
    except ResourceGateError as exc:
        return {"provider": provider, "status": "BLOCKED", "error": _redact(str(exc), secrets)[:300]}
    except ModelBlockedError as exc:
        return {"provider": provider, "status": "BLOCKED",
                "error_code": getattr(exc, "code", "model_blocked")}
    except ModelCallError as exc:
        return {"provider": provider, "status": "FAIL",
                "error_code": getattr(exc, "code", None),
                "http_status": getattr(exc, "http_status", None),
                "error": _redact(getattr(exc, "message", str(exc)), secrets)[:300],
                "elapsed_ms": int((time.monotonic() - t0) * 1000)}
    except Exception as exc:  # noqa: BLE001
        return {"provider": provider, "status": "FAIL",
                "error_code": type(exc).__name__,
                "error": _redact(str(exc), secrets)[:300]}


def _raw_post(url: str, key: str, with_session_header: bool, secrets: list[str]) -> dict:
    body = json.dumps({"model": MODEL, "messages": PROMPT, "stream": False}).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Authorization": f"Bearer {key}",
        "User-Agent": DEFAULT_USER_AGENT,
    }
    if with_session_header:
        headers["x-opencode-session"] = "verify-raw-session-1"
    req = urllib.request.Request(url, data=body, method="POST", headers=headers)
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            status = int(resp.status)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = int(exc.code)
    except Exception as exc:  # noqa: BLE001
        return {"status": "FAIL", "error_code": type(exc).__name__,
                "error": _redact(str(exc), secrets)[:300]}
    elapsed = int((time.monotonic() - t0) * 1000)
    text = raw.decode("utf-8", "replace")
    rec = {"http_status": status, "elapsed_ms": elapsed, "body_excerpt": _redact(text, secrets)[:400]}
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            err = parsed.get("error") if isinstance(parsed.get("error"), dict) else {}
            rec["error_type"] = parsed.get("type") or err.get("type")
            rec["has_content"] = bool(parsed.get("choices"))
        rec["json_parsed"] = True
    except Exception:
        rec["json_parsed"] = False
    return rec


def _pool_resolve_chat(go_key: str, zen_key: str, secrets: list[str]) -> dict:
    t0 = time.monotonic()
    try:
        _check_resources()
        contract_path = os.path.join(HERE, "verify_tmp_contract.json")
        contract = {"providers": {
            "opencode": {"base_url": ZEN_BASE, "api_key_env": "EUREKA_PKEY_VERIFY_OPENCODE",
                         "models": {MODEL: MODEL}},
            "opencode-go": {"base_url": GO_BASE, "api_key_env": "EUREKA_PKEY_VERIFY_OPENCODE_GO",
                            "models": {MODEL: MODEL}},
        }}
        with open(contract_path, "w", encoding="utf-8") as fh:
            json.dump(contract, fh, ensure_ascii=False, indent=2)
        env = {
            "EUREKA_PKEY_VERIFY_OPENCODE": zen_key,
            "EUREKA_PKEY_VERIFY_OPENCODE_GO": go_key,
            "EUREKA_PROVIDER_KEYS_PATH": os.path.join(HERE, "no_such_overlay_verify.json"),
            "F701_MODEL_STREAM": "0",
            "F701_MODEL_TIMEOUT_S": "30",
            "F701_MODEL_TTFT_S": "30",
            "F701_MODEL_STREAM_IDLE_S": "30",
        }
        pool = ProviderRunnerPool(contract_path, env=env)
        resolved = pool.resolve("opencode-go", MODEL)
        runner = resolved.runner
        info = {
            "provider": runner.provider,
            "base_url": runner.base_url,
            "model": runner.model,
            "stream": bool(runner.stream),
            "credential_present": runner.blocked_reason is None,
            "opencode_family": runner._is_opencode_family(),
        }
        resp = runner.chat(PROMPT, session_id="verify-live-pool-1")
        rec = _summarize(resp, int((time.monotonic() - t0) * 1000))
        rec.update({"provider": "opencode-go", "base_url": GO_BASE, "runner": info,
                    "resolve": {"provider": resolved.provider, "model_ref": resolved.model_ref,
                                "variant": resolved.variant},
                    "contract_path": os.path.relpath(contract_path, REPO_ROOT)})
        rec["status"] = ("PASS" if rec["status"] == "PASS"
                         and info["provider"] == "opencode-go"
                         and info["base_url"] == GO_BASE
                         and info["model"] == MODEL
                         and info["credential_present"]
                         and info["opencode_family"] else "FAIL")
        return rec
    except ResourceGateError as exc:
        return {"status": "BLOCKED", "error": _redact(str(exc), secrets)[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "FAIL", "error_code": type(exc).__name__,
                "error": _redact(str(exc), secrets)[:300],
                "elapsed_ms": int((time.monotonic() - t0) * 1000)}


def _run() -> tuple[dict, int]:
    go_key, zen_key = _load_keys()
    secrets = [k for k in (go_key, zen_key) if k]
    report: dict = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": MODEL,
        "keys_present": {"opencode-go": bool(go_key), "opencode": bool(zen_key)},
        "resources_start": _snap(),
        "results": {},
        "counterfactual": {},
        "residual": {},
    }
    if not go_key:
        report["overall"] = "BLOCKED"
        report["blocked_reason"] = "auth_json_opencode_go_key_missing"
        return report, 2

    report["results"]["opencode_go_nonstream"] = _direct(
        "opencode-go", GO_BASE, go_key, False, secrets)
    report["results"]["opencode_go_stream"] = _direct(
        "opencode-go", GO_BASE, go_key, True, secrets)
    report["results"]["pool_resolve_chat"] = _pool_resolve_chat(go_key, zen_key, secrets)

    no_hdr = _raw_post(GO_BASE + "/chat/completions", go_key, False, secrets)
    yes_hdr = _raw_post(GO_BASE + "/chat/completions", go_key, True, secrets)
    no_hdr["expectation"] = "HTTP 400 MissingSessionID (MissingSessionID) without x-opencode-session"
    no_hdr["passed"] = (no_hdr.get("http_status") == 400
                        and "MissingSessionID" in (no_hdr.get("body_excerpt") or ""))
    yes_hdr["expectation"] = "HTTP 200 with x-opencode-session"
    yes_hdr["passed"] = yes_hdr.get("http_status") == 200 and bool(yes_hdr.get("has_content"))
    report["counterfactual"] = {"no_header": no_hdr, "with_header": yes_hdr}

    if zen_key:
        zen = _direct("opencode", ZEN_BASE, zen_key, False, secrets)
        zen["observed"] = "401 Invalid credential expected residual" if zen.get("http_status") == 401 else "see record"
        report["residual"]["opencode_zen_local_key"] = zen
    else:
        report["residual"]["opencode_zen_local_key"] = {
            "status": "BLOCKED", "error_code": "auth_json_opencode_key_missing"}

    report["resources_end"] = _snap()
    required = [report["results"]["opencode_go_nonstream"],
                report["results"]["opencode_go_stream"],
                report["results"]["pool_resolve_chat"],
                {"status": "PASS" if no_hdr["passed"] else "FAIL"},
                {"status": "PASS" if yes_hdr["passed"] else "FAIL"}]
    ok = all(x.get("status") == "PASS" for x in required)
    report["overall"] = "PASS" if ok else "FAIL"
    return report, (0 if ok else 1)


def main() -> int:
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        HERE, "verify_live_result.json")
    timer = threading.Timer(WALL_S, lambda: os._exit(99))
    timer.daemon = True
    timer.start()
    try:
        report, rc = _run()
    finally:
        timer.cancel()
    try:
        go_key, zen_key = _load_keys()
    except Exception:
        go_key, zen_key = "", ""
    secrets = [k for k in (go_key, zen_key) if k]
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    serialized = _redact(serialized, secrets)
    for s in secrets:
        assert s not in serialized, "secret redaction failed; refusing to write"
    assert "Authorization" not in serialized and "authorization" not in serialized
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(serialized + "\n")
    print(serialized)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
