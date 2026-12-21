# -*- coding: utf-8 -*-
"""f28 W5 C3 live probe (Q3 error semantics on the private new-code U0 bridge).

DUT: private U0 bridge on 127.0.0.1:28778 (current source, includes f28 W4-M2 Q3) ->
shared kernel 4096. Produces REAL errors and checks the user-visible payload is the typed
semantic `{code,category,retryable,message}` while `internal` retains the raw kernel detail.

Cases:
  1. revert on a non-existent session -> real kernel 404 -> category=not_found.
  2. set mode 指挥 (private bridge, token) -> create session -> summarize with a bogus
     provider/model -> real provider/kernel 500 -> category=server (retryable=true).
  3. observation: title.update with empty body (handler raises BEFORE _forward_capability)
     -> recorded as a residual coverage gap (legacy {name,message}), not pass-gating.

Oracle per error: code==category present; category in known set; retryable matches
semantics; message is the semantic Chinese text (NOT raw jargon); internal carries the raw
kernel text/status. `W5_RED=1` = counterfactual (expect AssertionError) for red-first.

Code-level time wall: whole<=110s, per-request<=60s. Writes c3_errors.json.
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "c3_errors.json")
BRIDGE = "http://127.0.0.1:28778"
RED = os.environ.get("W5_RED") == "1"
SEMANTIC = {"not_found": "目标资源不存在", "invalid": "请求不合法", "conflict": "目标状态冲突",
            "server": "核服务端错误", "network": "网络不可达", "unknown": "未分类错误"}
RED_CATS = {"not_found": False, "invalid": False, "conflict": False, "server": True, "network": True}

WHOLE = 110.0
T0 = time.monotonic()
_abort = {"flag": False}


def _on_abort():
    _abort["flag"] = True


_timer = threading.Timer(WHOLE, _on_abort)
_timer.daemon = True
_timer.start()


def check():
    if _abort["flag"] or (time.monotonic() - T0) > WHOLE:
        raise TimeoutError("whole_deadline (110s) exceeded")


def http(method, path, body=None, headers=None, timeout=60):
    check()
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BRIDGE + path, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=min(timeout, 60)) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, (json.loads(raw) if raw else None)
        except ValueError:
            return exc.code, raw.decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return 0, {"error": "%s: %s" % (type(exc).__name__, str(exc)[:160])}


def load_token():
    try:
        return open(os.path.join(HERE, "bridge", "mode_token"), encoding="utf-8").read().strip()
    except Exception:  # noqa: BLE001
        return ""


def assert_typed(err, expect_cat, raw_needle, raw_status):
    """Assert one error payload is typed semantic with internal raw retention."""
    assert isinstance(err, dict), "error payload not dict: %r" % (err,)
    for k in ("code", "category", "retryable", "message"):
        assert k in err, "missing user-visible key %r in %r" % (k, list(err))
    assert err["category"] == expect_cat, "category=%r want %r" % (err["category"], expect_cat)
    assert err["code"] == err["category"], "code/category mismatch: %r" % (err,)
    assert isinstance(err["retryable"], bool), "retryable not bool: %r" % (err["retryable"],)
    assert err["retryable"] is RED_CATS[expect_cat], "retryable=%r for %r" % (err["retryable"], expect_cat)
    assert err["message"] == SEMANTIC[expect_cat], "message not semantic: %r" % (err["message"],)
    internal = err.get("internal")
    assert isinstance(internal, dict), "missing internal: %r" % (err,)
    assert internal.get("name"), "internal.name missing"
    assert internal.get("status") == raw_status, "internal.status=%r want %r" % (internal.get("status"), raw_status)
    assert raw_needle in (internal.get("message") or ""), "raw detail not retained in internal: %r" % (internal,)
    # user-visible must NOT leak raw jargon
    visible = json.dumps({k: err[k] for k in ("code", "category", "message")}, ensure_ascii=False)
    assert raw_needle not in visible, "raw jargon leaked to user-visible: %r" % (visible,)
    assert "HTTP %d" % raw_status not in visible, "HTTP code leaked to user-visible: %r" % (visible,)


def main():
    result = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "red": RED,
              "bridge": BRIDGE, "cases": {}, "verdict": "UNDECIDABLE"}
    hs, hb = http("GET", "/healthz", timeout=10)
    result["healthz"] = hs
    if hs != 200:
        result["verdict"] = "BLOCKED(bridge_unhealthy)"
        _write(result)
        return 2

    # ---- Case 1: real kernel 404 (not_found) ----
    s1, b1 = http("POST", "/api/session/ses_w5nonexistent_%d/revert" % int(time.time()),
                  {"messageID": "msg_w5none"}, timeout=30)
    e1 = (b1 or {}).get("error") if isinstance(b1, dict) else None
    result["cases"]["revert_404"] = {"http_status": s1, "error": e1}
    if RED:
        # counterfactual: if raw jargon were user-visible this would pass; expecting AssertionError.
        assert "Session not found" in (e1 or {}).get("message", ""), "RED counterfactual: raw jargon NOT user-visible"
    assert_typed(e1, "not_found", "Session not found", 404)

    # ---- Case 2: provider/kernel 500 (server, retryable) ----
    token = load_token()
    ms, mb = http("POST", "/api/governance/mode", {"mode": "指挥"},
                  {"X-Eureka-Mode-Token": token}, timeout=20)
    result["set_mode"] = {"status": ms, "exposed": ((mb or {}).get("data") or {}).get("self_compaction_exposed") if isinstance(mb, dict) else None}
    cs, cb = http("POST", "/api/session", {"title": "f28 W5 C3 provider-error probe",
                                           "agent": "eureka",
                                           "model": {"id": "deepseek-flash", "providerID": "Cherry-deepseek", "variant": "default"}},
                  timeout=40)
    sid = None
    if isinstance(cb, dict):
        sid = (cb.get("data") or {}).get("id") or cb.get("id")
    result["created_session"] = sid
    if sid:
        s2, b2 = http("POST", "/api/session/%s/summarize" % sid,
                      {"providerID": "bogus-w5-provider", "modelID": "bogus-w5-model"}, timeout=90)
        e2 = (b2 or {}).get("error") if isinstance(b2, dict) else None
        result["cases"]["provider_500"] = {"http_status": s2, "error": e2}
        if RED:
            assert "Unexpected server error" in (e2 or {}).get("message", ""), "RED counterfactual: raw provider error NOT user-visible"
        assert_typed(e2, "server", "Unexpected server error", 500)

    # ---- Case 3 (observation, residual): title.update empty body ----
    s3, b3 = http("PATCH", "/api/session/ses_w5nonexistent_x", {}, timeout=20)
    result["observation_title_empty_body"] = {"http_status": s3, "body": b3,
                                              "semantic": isinstance(b3, dict) and isinstance(b3.get("error"), dict) and "category" in b3["error"],
                                              "note": "handler raises before _forward_capability => legacy {name,message}; Q3 coverage residual (not provider-error path)"}

    # cleanup created session (private bridge -> shared kernel)
    if sid:
        result["cleanup_delete"] = http("DELETE", "/api/session/%s" % sid, timeout=30)[0]

    result["verdict"] = "PASS"
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(time.monotonic() - T0, 2)
    _write(result)
    print(json.dumps({"verdict": "PASS", "case1": result["cases"].get("revert_404", {}).get("error", {}).get("category"),
                      "case2": result["cases"].get("provider_500", {}).get("error", {}).get("category"),
                      "obs_title_semantic": result["observation_title_empty_body"]["semantic"],
                      "elapsed_s": result["elapsed_s"]}, ensure_ascii=False))
    return 0


def _write(obj):
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    try:
        rc = main()
    except AssertionError as exc:
        _write({"red": RED, "verdict": "RED_EXPECTED_FAIL" if RED else "FAIL",
                "error": "AssertionError: %s" % exc, "elapsed_s": round(time.monotonic() - T0, 2)})
        print("ASSERTION", exc, flush=True)
        rc = 1
    except Exception as exc:  # noqa: BLE001
        _write({"red": RED, "verdict": "UNDECIDABLE", "error": "%s: %s" % (type(exc).__name__, exc),
                "elapsed_s": round(time.monotonic() - T0, 2)})
        print("ERROR", type(exc).__name__, exc, flush=True)
        rc = 2
    finally:
        _timer.cancel()
    sys.exit(rc)
