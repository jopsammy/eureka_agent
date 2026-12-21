# -*- coding: utf-8 -*-
"""f28 W5 C6 live probe — content-hash + provider-model compact key + part-edit key change
+ idempotent replay, through the private new-code U0 bridge (28778) -> shared kernel 4096.

Produces a fresh session + one real turn, then exercises the bridge's `summarize` (compact):
  key1 = cap.compact:<sid>:content-v2-<n>-<sha1[:16]>-<provider>_<model>
  * compact twice same       -> replay (no new compact key row)
  * edit a real user text part -> compact -> key2 (different sha1, same model segment)
  * compact with another model -> key3 (different model segment)
  * compact again key3       -> replay

`W5_RED=1` = counterfactual (assert edit did NOT change key; expect AssertionError).
Code-level time wall: whole<=115s, per-request<=90s. Writes c6_key.json. Cleans its session.
"""
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "c6_key.json")
LEDGER = os.path.join(HERE, "bridge", "capability_ledger.jsonl")
BRIDGE = "http://127.0.0.1:28778"
KERNEL = "http://127.0.0.1:4096"
RED = os.environ.get("W5_RED") == "1"
MODEL_A = {"id": "deepseek-flash", "providerID": "Cherry-deepseek", "variant": "default"}
BODY_A = {"providerID": "Cherry-deepseek", "modelID": "deepseek-flash"}
BODY_B = {"providerID": "Cherry-deepseek", "modelID": "deepseek-v4-flash"}
SEG_A = "Cherry-deepseek_deepseek-flash"
SEG_B = "Cherry-deepseek_deepseek-v4-flash"

WHOLE = 115.0
T0 = time.monotonic()
_abort = {"flag": False}
_timer = threading.Timer(WHOLE, lambda: _abort.__setitem__("flag", True))
_timer.daemon = True
_timer.start()


def check():
    if _abort["flag"] or (time.monotonic() - T0) > WHOLE:
        raise TimeoutError("whole_deadline (115s) exceeded")


def http(base, method, path, body=None, headers=None, timeout=90):
    check()
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(base + path, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=min(timeout, 90)) as resp:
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


def compact_keys(sid):
    prefix = "cap.compact:%s:" % sid
    keys = []
    if not os.path.isfile(LEDGER):
        return keys
    with open(LEDGER, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            k = row.get("key")
            if isinstance(k, str) and k.startswith(prefix) and row.get("capability") == "compact":
                if k not in keys:
                    keys.append(k)
    return keys


def compaction_count(sid):
    s, msgs = http(KERNEL, "GET", "/session/%s/message" % sid, timeout=20)
    n = 0
    if s == 200 and isinstance(msgs, list):
        for m in msgs:
            info = m.get("info") or {}
            parts = m.get("parts") or []
            if info.get("summary") is True:
                n += 1
            if any(isinstance(p, dict) and p.get("type") == "compaction" for p in parts):
                n += 1
    return n


def wait_turn(sid, budget=80):
    end = min(time.monotonic() + budget, T0 + WHOLE - 5)
    while time.monotonic() < end:
        check()
        s, msgs = http(KERNEL, "GET", "/session/%s/message" % sid, timeout=15)
        if s == 200 and isinstance(msgs, list):
            asst = [m for m in msgs if (m.get("info") or {}).get("role") == "assistant"
                    and not (m.get("info") or {}).get("summary")]
            if asst and ((asst[-1].get("info") or {}).get("time") or {}).get("completed"):
                return True, msgs
        time.sleep(1.5)
    return False, []


def find_user_text_part(msgs):
    for m in msgs:
        info = m.get("info") or {}
        if info.get("role") != "user" or info.get("summary"):
            continue
        for p in m.get("parts") or []:
            if p.get("type") == "text" and (p.get("text") or "").strip():
                return info, p
    return None, None


def main():
    result = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "red": RED, "steps": {},
              "verdict": "UNDECIDABLE"}
    hs, _ = http(BRIDGE, "GET", "/healthz", timeout=10)
    if hs != 200:
        result["verdict"] = "BLOCKED(bridge_unhealthy)"; _write(result); return 2
    token = load_token()
    ms, mb = http(BRIDGE, "POST", "/api/governance/mode", {"mode": "指挥"},
                  {"X-Eureka-Mode-Token": token}, timeout=20)
    result["set_mode"] = {"status": ms,
                          "exposed": ((mb or {}).get("data") or {}).get("self_compaction_exposed") if isinstance(mb, dict) else None}
    if result["set_mode"]["exposed"] is not True:
        result["verdict"] = "BLOCKED(compaction_not_exposed)"; _write(result); return 2

    cs, cb = http(BRIDGE, "POST", "/api/session",
                  {"title": "f28 W5 C6 key probe", "agent": "eureka", "model": MODEL_A}, timeout=40)
    sid = (cb.get("data") or {}).get("id") if isinstance(cb, dict) else None
    result["session_id"] = sid
    if not sid:
        result["verdict"] = "BLOCKED(session_create_failed)"; _write(result); return 2

    ps, _ = http(BRIDGE, "POST", "/api/session/%s/prompt" % sid,
                 {"prompt": {"text": "只回复 OK。不要调用任何工具。"}, "agent": "eureka"}, timeout=60)
    ok_turn, msgs = wait_turn(sid)
    result["steps"]["prompt"] = ps
    result["steps"]["turn_ok"] = ok_turn
    if not ok_turn:
        result["verdict"] = "UNDECIDABLE(turn_not_completed)"; _write(result); return 2

    # compact #1
    s1, b1 = http(BRIDGE, "POST", "/api/session/%s/summarize" % sid, BODY_A, timeout=90)
    keys_after_1 = compact_keys(sid)
    result["steps"]["compact1"] = {"status": s1, "body": b1, "keys": keys_after_1}
    assert s1 == 200 and isinstance(b1, dict) and b1.get("data") is True, "compact1 not 200/true"
    assert keys_after_1, "no compact ledger key written"
    key1 = keys_after_1[-1]
    pat = re.compile(r"^cap\.compact:%s:content-v2-(\d+)-([0-9a-f]{16})-%s$" % (re.escape(sid), re.escape(SEG_A)))
    assert pat.match(key1), "key1 format/content-hash/provider-model wrong: %s" % key1
    n1 = pat.match(key1).group(1)
    assert int(n1) >= 1, "content count should be >=1 with a real turn: %s" % key1
    result["key1"] = key1

    # compact #2 same -> replay (no new key)
    keys_before = list(keys_after_1)
    c_before = compaction_count(sid)
    s2, b2 = http(BRIDGE, "POST", "/api/session/%s/summarize" % sid, BODY_A, timeout=90)
    keys_after_2 = compact_keys(sid)
    c_after = compaction_count(sid)
    result["steps"]["compact2_replay"] = {"status": s2, "body": b2, "keys": keys_after_2,
                                          "compaction_before": c_before, "compaction_after": c_after}
    assert s2 == 200 and isinstance(b2, dict) and b2.get("data") is True, "compact2 not 200/true"
    assert keys_after_2 == keys_before, "replay wrote a new compact key: %r -> %r" % (keys_before, keys_after_2)
    assert c_after == c_before, "replay increased compaction count: %r -> %r" % (c_before, c_after)

    # edit a real user text part -> compact -> new key (hash changed)
    info, part = find_user_text_part(msgs)
    assert info is not None and part is not None, "no editable user text part found"
    edited = dict(part)
    edited["text"] = (edited.get("text") or "") + " [W5EDIT]"
    es, eb = http(BRIDGE, "PATCH", "/api/session/%s/message/%s/part/%s" % (sid, info["id"], part["id"]),
                  edited, timeout=30)
    result["steps"]["part_edit"] = {"status": es, "body": str(eb)[:200]}
    assert es == 200, "part edit failed: %s %r" % (es, eb)
    keys_before_edit = list(keys_after_2)
    s3, b3 = http(BRIDGE, "POST", "/api/session/%s/summarize" % sid, BODY_A, timeout=90)
    keys_after_3 = compact_keys(sid)
    result["steps"]["compact3_after_edit"] = {"status": s3, "body": b3, "keys": keys_after_3}
    assert s3 == 200, "compact3 not 200"
    new_keys = [k for k in keys_after_3 if k not in keys_before_edit]
    assert new_keys, "edit did not change compact key (no new key row)"
    key2 = new_keys[-1]
    assert pat.match(key2), "key2 format wrong: %s" % key2
    assert key2 != key1, "key unchanged after part edit"
    assert pat.match(key2).group(2) != pat.match(key1).group(2), "hash segment unchanged after part edit"
    result["key2"] = key2
    if RED:
        # counterfactual: old (id-sequence-only) key would be unchanged by a part edit.
        assert key2 == key1, "RED counterfactual: part edit DID change key"

    # provider-model dimension: compact with another model -> different model segment
    keys_before_model = list(keys_after_3)
    s4, b4 = http(BRIDGE, "POST", "/api/session/%s/summarize" % sid, BODY_B, timeout=90)
    keys_after_4 = compact_keys(sid)
    pat_b = re.compile(r"^cap\.compact:%s:content-v2-(\d+)-([0-9a-f]{16})-%s$" % (re.escape(sid), re.escape(SEG_B)))
    new_b = [k for k in keys_after_4 if k not in keys_before_model and pat_b.match(k)]
    result["steps"]["compact4_model_b"] = {"status": s4, "body": b4, "keys": keys_after_4}
    assert s4 == 200, "compact4 not 200"
    assert new_b, "model change did not produce a new model-segment key"
    result["key3"] = new_b[-1]

    # replay key3
    keys_before_replay = list(keys_after_4)
    s5, b5 = http(BRIDGE, "POST", "/api/session/%s/summarize" % sid, BODY_B, timeout=90)
    keys_after_5 = compact_keys(sid)
    result["steps"]["compact5_replay_model_b"] = {"status": s5, "body": b5, "keys": keys_after_5}
    assert s5 == 200 and keys_after_5 == keys_before_replay, "model-b replay wrote a new key"

    result["checks"] = {
        "content_v2_with_content_hash": True,
        "provider_model_in_key": True,
        "part_edit_changes_key": True,
        "same_key_replay_no_duplicate": True,
        "provider_model_change_new_key": True,
        "provider_model_replay_no_duplicate": True,
    }
    result["verdict"] = "PASS"
    result["cleanup_delete"] = http(BRIDGE, "DELETE", "/api/session/%s" % sid, timeout=30)[0]
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(time.monotonic() - T0, 2)
    _write(result)
    print(json.dumps({"verdict": "PASS", "key1": result.get("key1"), "key2": result.get("key2"),
                      "key3": result.get("key3"), "elapsed_s": result["elapsed_s"]}, ensure_ascii=False))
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
