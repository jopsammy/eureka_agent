# -*- coding: utf-8 -*-
"""W6-B thin driver: production-scale live trace re-acquisition (continue W5-A).

Reuses trace_collector + W5 pilot pattern (read-only). Difference from W5:
tool surface in prokaryon is ONLY {bash, read, write, ...} (no edit/grep/glob),
so the prompt builds a 6-8 tool chain from read/write/bash only to reach a high
per-window tool count. Also pre-creates seed files + write dir and reports a
per-window tools histogram and a disk-file byte distribution (NOT logical bytes).

Live = real prokaryon kernel + real provider deepseek-flash + real write.
NOT "CUI". Not G3 / not strategy / not 90% / not causal.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import time
from collections import defaultdict
from typing import Optional
from urllib.parse import urlsplit

REPO = r"D:\eureka_agent"
RD_TRACE_DIR = r"D:\eureka_agent\test_reports\f38\rd_20261120\run\trace"
PILOT_DRIVER = os.path.join(RD_TRACE_DIR, "pilot_driver.py")
TRACE_COLLECTOR = os.path.join(RD_TRACE_DIR, "trace_collector.py")
KERNEL_FILES = [
    r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py",
    r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\model_runner.py",
    r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\builtin_tools.py",
    r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py",
    r"D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\provider_contract.json",
]
BRIDGE_FILES = [
    r"D:\eureka_agent\modules\模块0_核适配层\u0_bridge_standalone.py",
    r"D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py",
    r"D:\eureka_agent\modules\模块0_核适配层\u0_kernel_adapter.py",
]
if RD_TRACE_DIR not in sys.path:
    sys.path.insert(0, RD_TRACE_DIR)
import trace_collector as tc  # noqa: E402

REQUIRED_S4 = ["window_index", "step.seq", "decision_event", "arm_id",
               "decision_rule", "seed", "bytes", "counted", "verified",
               "emitted", "coverage", "trigger_id", "propensity",
               "consent_ref", "features"]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def code_sha() -> dict:
    out = {}
    for label, path in [("w6_driver.py", os.path.abspath(__file__)),
                        ("pilot_driver.py", PILOT_DRIVER),
                        ("trace_collector.py", TRACE_COLLECTOR)] + \
            [("kernel/" + os.path.basename(p), p) for p in KERNEL_FILES] + \
            [("bridge/" + os.path.basename(p), p) for p in BRIDGE_FILES]:
        try:
            out[label] = sha256_file(path)
        except Exception as exc:  # noqa: BLE001
            out[label] = "ERR:%s" % exc
    return out


def _http(method, url, body, timeout_s):
    info = {"url": url, "status": None, "ok": False, "json": None, "error": None}
    parts = urlsplit(url)
    try:
        import http.client as http_client
        conn = http_client.HTTPConnection(parts.hostname or "127.0.0.1",
                                          int(parts.port or 80), timeout=timeout_s)
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        payload = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=payload, headers=headers)
        resp = conn.getresponse(); raw = resp.read()
        info["status"] = int(resp.status)
        try:
            info["json"] = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            info["json"] = None
        info["ok"] = 200 <= int(resp.status) < 300
        conn.close()
    except Exception as exc:  # noqa: BLE001
        info["error"] = "%s: %s" % (type(exc).__name__, exc)
    return info


def _dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def _session_id(payload):
    if not isinstance(payload, dict):
        return None
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    for key in ("session_id", "sessionID", "id"):
        v = data.get(key) if isinstance(data, dict) else None
        if v:
            return str(v)
    return None


def _is_idle(payload) -> bool:
    if not isinstance(payload, dict):
        return False
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    text = json.dumps(data, ensure_ascii=False).lower() if isinstance(data, dict) else ""
    return ("idle" in text) or ("terminal" in text) or ("completed" in text)


def _busy_ids(payload):
    if not isinstance(payload, dict):
        return None
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    if isinstance(data, list):
        return [str(x) for x in data]
    if isinstance(data, dict):
        for key in ("session_ids", "busy", "sessions"):
            v = data.get(key)
            if isinstance(v, list):
                return [str(x) for x in v]
    return None


def wait_all_idle(bridge_url: str, deadline_s: float) -> bool:
    """Poll /api/session/status until the busy list is empty for 2 consecutive checks."""
    bridge = bridge_url.rstrip("/")
    started = time.monotonic(); empty = 0
    while time.monotonic() - started < deadline_s:
        busy = _busy_ids(_http("GET", bridge + "/api/session/status", None, 8.0).get("json"))
        if busy is not None and len(busy) == 0:
            empty += 1
            if empty >= 2:
                return True
        else:
            empty = 0
        time.sleep(1.5)
    return False


def _model_ref(spec: str) -> dict:
    text = str(spec or "").strip()
    if ":" in text:
        provider, model_id = text.split(":", 1)
        if provider and model_id:
            return {"providerID": provider, "id": model_id}
    return {"id": text or "deepseek-flash"}


def ensure_write_dir(ws: str, write_dir: str) -> str:
    absd = os.path.join(ws, write_dir.replace("/", os.sep))
    os.makedirs(absd, exist_ok=True)
    for name in ("seed_a.txt", "seed_b.txt"):
        p = os.path.join(absd, name)
        if not os.path.isfile(p):
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("seed %s for w6 trace\n" % name)
    return absd


W6_FILES = "abcdef"


def build_prompt(write_dir: str, idx: int) -> str:
    paths = {k: "%s/rd_probe_%02d_%s.txt" % (write_dir, idx, k) for k in W6_FILES}
    tokens = {"a": ("EUREKA_W6_", 130), "b": ("EUREKA_W6B_", 120), "c": ("EUREKA_W6C_", 120),
              "d": ("EUREKA_W6D_", 120), "e": ("EUREKA_W6E_", 120), "f": ("EUREKA_W6F_", 120)}
    lines = []
    for n, k in enumerate(W6_FILES, 1):
        tok, reps = tokens[k]
        lines.append("%d) 用 write 工具写入文件 %s，内容为把字符串 '%s' 连续重复 %d 次形成的单行文本（约1.3KB），不得省略或改写。" % (
            n, paths[k], tok, reps))
    body = "\n".join(lines)
    return (
        "这是一个必须自动、连续执行的多步工具任务。请在**同一条回复中一次性并行发起以下 6 个 write 工具调用**"
        "（不要分多轮、不要省略、不要只做一部分、不要在完成前输出任何总结或结束语）；"
        "**若只发起少于 6 个 write 就停止，任务判为失败**。完成这 6 次 write 之后，才允许用一句话报告。\n"
        + body
    )


def build_ns(a, bridge_url):
    return argparse.Namespace(
        bridge_url=bridge_url, kernel_url=a.kernel_url, model=a.model,
        consent=a.consent, consent_id=a.consent_id, source="live-optin",
        run_dir=os.path.abspath(a.run_dir), run_id=a.run_id or os.path.basename(a.run_dir),
        workspace=REPO, http_timeout=6.0, kernel_timeout=5.0,
        sessions=os.path.join(os.path.abspath(a.run_dir), "sessions.json"),
        session_seconds=float(a.session_seconds), idle_seconds=8.0,
        backfill_seconds=6.0, whole_seconds=float(a.whole_seconds),
    )


def drive(a, ns, pf, producer):
    bridge = a.bridge_url.rstrip("/")
    created, errors = [], []
    started = time.monotonic()
    for i in range(1, int(a.sessions) + 1):
        if time.monotonic() - started > float(a.whole_seconds):
            errors.append("round_budget_exceeded"); break
        resp = _http("POST", bridge + "/api/session",
                     {"agent": a.agent, "model": _model_ref(a.model)}, 15.0)
        sid = _session_id(resp.get("json"))
        if not sid:
            errors.append("create_session_failed:%s:%s" % (
                resp.get("error") or resp.get("status"), (resp.get("json") or {})))
            continue
        print("PROGRESS session_created sid=%s idx=%d" % (sid, i), flush=True)
        prompt = build_prompt(a.write_dir, i)
        send = _http("POST", bridge + "/api/session/" + sid + "/prompt",
                     {"prompt": {"text": prompt}, "agent": a.agent}, 20.0)
        print("PROGRESS prompt_sent sid=%s status=%s" % (sid, send.get("status")), flush=True)
        if not send.get("ok"):
            errors.append("send_prompt_failed:%s:%s" % (sid, send.get("error") or send.get("status")))
            continue
        deadline = time.monotonic() + float(a.session_seconds)
        prompt_at = time.monotonic()
        idle = False
        idle_streak = 0
        empty_streak = 0
        saw_busy = False
        last_beat = time.monotonic()
        time.sleep(3.0)
        while time.monotonic() < deadline:
            busy = _busy_ids(_http("GET", bridge + "/api/session/status", None, 8.0).get("json"))
            state = _http("GET", bridge + "/api/session/" + sid + "/state", None, 8.0)
            st_idle = _is_idle(state.get("json"))
            if busy is not None and sid in busy:
                saw_busy = True
            not_busy = (busy is not None and sid not in busy)
            if busy is not None and len(busy) == 0:
                empty_streak += 1
            else:
                empty_streak = 0
            elapsed = time.monotonic() - prompt_at
            settled = (saw_busy and not_busy) or (elapsed >= 6.0 and empty_streak >= 3) or \
                      (elapsed >= 6.0 and st_idle)
            if settled:
                idle_streak += 1
                if idle_streak >= 2:
                    idle = True
                    break
            else:
                idle_streak = 0
            if time.monotonic() - last_beat >= 8.0:
                last_beat = time.monotonic()
                print("PROGRESS waiting_idle sid=%s t=%.1f saw_busy=%s" % (
                    sid, time.monotonic() - started, saw_busy), flush=True)
            time.sleep(1.5)
        if not idle:
            errors.append("idle_timeout:%s" % sid)
        print("PROGRESS idle sid=%s idle=%s elapsed=%.1f" % (sid, idle, time.monotonic() - started), flush=True)
        created.append({
            "session_id": sid, "agent": a.agent, "model": a.model,
            "started_at": int(time.time() * 1000), "prompts": [prompt],
            "idle_observed": idle, "write_dir": a.write_dir,
            "expected_files": ["%s/rd_probe_%02d_%s.txt" % (a.write_dir, i, k) for k in W6_FILES],
        })
    _dump(ns.sessions, {"sessions": created})
    return {"created": created, "errors": errors, "drive_duration_s": round(time.monotonic() - started, 3)}


def verify_files(created, workspace):
    checks = []
    for meta in created:
        for rel in meta.get("expected_files") or []:
            ap = os.path.join(workspace, rel.replace("/", os.sep))
            exists = os.path.isfile(ap)
            size = os.path.getsize(ap) if exists else None
            checks.append({"session_id": meta.get("session_id"), "path": rel,
                           "abs_path": ap, "exists": exists, "size": size,
                           "ok": bool(exists and size and size > 0)})
    return checks


def load_trace(path):
    events = []
    if not os.path.isfile(path):
        return events
    with open(path, "r", encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict):
                events.append(obj)
    return events


def _coverage_map(cov):
    if cov in ("complete", "partial", "undecidable"):
        return cov
    return "undecidable"


def materialize_s4(events, workspace, seed):
    records = []
    for ev in events:
        step = ev.get("step") or {}
        if step.get("phase") != "idle_boundary":
            continue
        req = ev.get("request") or {}; ck = ev.get("checkpoint") or {}; wr = ev.get("write") or {}
        paths = [p for p in (wr.get("paths") or []) if isinstance(p, str)]
        emitted = bool(ck.get("emitted"))
        nbytes = int(wr.get("bytes_logical") or 0)
        disk_ok = bool(paths) and all(
            os.path.isfile(os.path.join(workspace, p.replace("/", os.sep))) and
            os.path.getsize(os.path.join(workspace, p.replace("/", os.sep))) > 0 for p in paths)
        verified = bool(emitted and nbytes > 0 and disk_ok)
        rec = {
            "window_index": req.get("window_index"),
            "step.seq": step.get("seq"),
            "decision_event": "window_close",
            "arm_id": "S0",
            "decision_rule": "idle",
            "seed": seed,
            "bytes": nbytes,
            "counted": bool(verified and verified),
            "verified": verified,
            "emitted": emitted,
            "coverage": _coverage_map(str(ck.get("coverage") or "undecidable")),
            "trigger_id": ck.get("trigger_id"),
            "propensity": None,
            "consent_ref": ev.get("consent_ref"),
            "features": {},
            "session_id": (ev.get("session") or {}).get("session_id"),
            "source": ev.get("source"),
            "persisted": verified,
            "path_scope_list": paths,
        }
        rec["_s4_missing"] = [k for k in REQUIRED_S4 if k not in rec]
        records.append(rec)
    return records


def per_window_tools(events):
    """Count tool events per (session_token, window_id)."""
    counts = defaultdict(int)
    for ev in events:
        step = ev.get("step") or {}; win = ev.get("window") or {}
        if step.get("phase") in ("pre_exec", "post_exec") and step.get("tool_name") \
                and step.get("tool_name") != "idle_boundary":
            key = ((ev.get("session") or {}).get("session_id"), win.get("window_id"))
            counts[key] += 1
    return {("|".join(str(x) for x in k)): v for k, v in counts.items()}


def judge(mode, events, records, created, files, drive_info, tool_counts, windows_target):
    windows = sum(1 for e in events if (e.get("step") or {}).get("phase") == "idle_boundary")
    write_events = [e for e in events if (e.get("tool") or {}).get("kind") in ("write", "edit")]
    write_attempts = len(write_events)
    success_writes = sum(1 for e in write_events
                         if (e.get("tool") or {}).get("reversible") is True
                         and int((e.get("write") or {}).get("bytes_logical") or 0) > 0)
    checkpoint_emitted = sum(1 for e in events
                             if (e.get("step") or {}).get("phase") == "idle_boundary"
                             and (e.get("checkpoint") or {}).get("emitted") is True)
    files_verified = sum(1 for f in files if f["ok"])
    disk_sizes = [f["size"] for f in files if f["ok"] and f.get("size")]
    s4_ok = bool(records) and all(not r.get("_s4_missing") for r in records)
    tools_vals = list(tool_counts.values())
    tools_med = statistics.median(tools_vals) if tools_vals else 0
    tools_mean = round(statistics.mean(tools_vals), 2) if tools_vals else 0
    if mode == "smoke":
        single = tools_vals[0] if len(tools_vals) == 1 else (max(tools_vals) if tools_vals else 0)
        checks = {
            "sessions_created_gt0": len(created) > 0,
            "success_writes_ge2": success_writes >= 2,
            "one_write_in_1_2_1_5kb": any(1200 <= s <= 1500 for s in disk_sizes),
            "window_tools_ge6": single >= 6,
            "s4_fields_complete": s4_ok,
            "trace_lines_gt0": len(events) > 0,
            "disk_independent_observation": files_verified > 0,
        }
        status = "PASS" if all(checks.values()) else (
            "BLOCKED" if (len(created) == 0 or single < 6) else "UNDECIDABLE")
    else:
        checks = {
            "success_write_gt0": success_writes > 0,
            "windows_ge_target": windows >= int(windows_target),
            "tools_median_ge6": tools_med >= 6,
            "s4_fields_complete": s4_ok,
            "trace_lines_gt0": len(events) > 0,
            "disk_independent_observation": files_verified > 0,
        }
        status = "PASS" if all(checks.values()) else (
            "BLOCKED" if (len(created) == 0 or success_writes == 0) else "UNDECIDABLE")
    return {"mode": mode, "status": status, "checks": checks,
            "windows": windows, "trace_events": len(events),
            "write_attempts": write_attempts, "successful_writes": success_writes,
            "checkpoint_emitted": checkpoint_emitted, "files_verified": files_verified,
            "records": len(records),
            "counted_records": sum(1 for r in records if r.get("counted") is True),
            "s4_fields_complete": s4_ok,
            "tools_per_window": tools_vals, "tools_median": tools_med,
            "tools_mean": tools_mean,
            "disk_sizes": disk_sizes, "errors": drive_info.get("errors")}


def write_case_result(ns, status, reason, detail):
    path = os.environ.get("TEST_WALL_CASE_RESULT_FILE") or os.path.join(ns.run_dir, "case_result.json")
    _dump(path, {"status": status, "case_verdict": status, "reason": reason,
                 "detail": detail, "ts": int(time.time() * 1000),
                 "script": os.path.abspath(__file__)})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preflight", "acquire"], default="acquire")
    ap.add_argument("--bridge-url", required=True)
    ap.add_argument("--kernel-url", default="")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--run-id", default="")
    ap.add_argument("--consent", required=True)
    ap.add_argument("--consent-id", default=tc.DEFAULT_CONSENT_ID)
    ap.add_argument("--model", default="Cherry-deepseek:deepseek-v4-flash")
    ap.add_argument("--agent", default="eureka")
    ap.add_argument("--sessions", type=int, default=1)
    ap.add_argument("--session-seconds", type=float, default=55.0)
    ap.add_argument("--whole-seconds", type=float, default=110.0)
    ap.add_argument("--write-dir", default="sandbox/undo_turn_e2e/rd_trace_w6")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--windows-target", type=int, default=1)
    ap.add_argument("--settle-seconds", type=float, default=9.0)
    a = ap.parse_args(argv)
    os.makedirs(a.run_dir, exist_ok=True)
    ns = build_ns(a, a.bridge_url)

    if a.mode == "preflight":
        pf = tc.preflight(ns)
        _dump(os.path.join(ns.run_dir, "preflight.json"), pf)
        print(json.dumps({"mode": "preflight", "status": pf.get("status"), "checks": pf.get("checks")}))
        return 0 if pf.get("status") == "PASS" else 3

    pf = tc.preflight(ns)
    if pf.get("status") != "PASS":
        write_case_result(ns, "BLOCKED", "preflight_blocked:%s" % pf.get("reason"), pf.get("checks"))
        _dump(os.path.join(ns.run_dir, "blocked.json"), {"status": "BLOCKED", "reason": pf.get("reason"),
                                                          "checks": pf.get("checks")})
        return 3
    producer = tc._import_producer()
    consent = pf.get("consent") or {}
    ensure_write_dir(REPO, a.write_dir)
    drive_info = drive(a, ns, pf, producer)
    created = drive_info["created"]
    print("PROGRESS drive_done sessions=%d errors=%s" % (len(created), drive_info.get("errors")), flush=True)
    # wait until nothing is busy (turn truly finished), then settle, then collect with retries
    wait_all_idle(a.bridge_url, 30.0)
    print("PROGRESS settle %.1fs" % float(a.settle_seconds), flush=True)
    time.sleep(max(0.0, float(a.settle_seconds)))
    trace_path = os.path.join(ns.run_dir, "trace.jsonl")
    rc = 4
    events = []
    for attempt in range(1, 4):
        print("PROGRESS collect_start attempt=%d" % attempt, flush=True)
        rc = tc.run_collect(ns, pf, consent, producer)
        events = load_trace(trace_path)
        windows_now = sum(1 for e in events if (e.get("step") or {}).get("phase") == "idle_boundary")
        print("PROGRESS collect_done attempt=%d rc=%s windows=%d" % (attempt, rc, windows_now), flush=True)
        if windows_now > 0:
            break
        time.sleep(6.0)
    files = verify_files(created, REPO)
    records = materialize_s4(events, REPO, a.seed)
    recs_path = os.path.join(ns.run_dir, "records_live_s0.jsonl")
    with open(recs_path, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    tool_counts = per_window_tools(events)
    j = judge(a.mode, events, records, created, files, drive_info, tool_counts, a.windows_target)
    report = {
        "schema_version": "w6-driver-1.0.0",
        "ts": int(time.time() * 1000), "mode": a.mode,
        "run_dir": os.path.abspath(ns.run_dir), "run_id": ns.run_id,
        "provider_model": a.model, "agent": a.agent, "seed": a.seed,
        "bridge_url": a.bridge_url, "kernel_url": ns.kernel_url,
        "consent_ref": consent.get("consent_ref") if isinstance(consent, dict) else None,
        "source": "live-optin", "collector_rc": rc,
        "sessions_created": len(created),
        "sessions": [{"session_id": m["session_id"], "idle": m["idle_observed"],
                      "expected_files": m["expected_files"]} for m in created],
        "file_checks": files, "drive_duration_s": drive_info.get("drive_duration_s"),
        "judge": j, "code_sha": code_sha(),
        "trace_file": trace_path, "records_file": recs_path,
    }
    _dump(os.path.join(ns.run_dir, "driver_report.json"), report)
    write_case_result(ns, j["status"], "w6_%s" % j["status"],
                      {"windows": j["windows"], "successful_writes": j["successful_writes"],
                       "tools_median": j["tools_median"], "tools_per_window": j["tools_per_window"],
                       "files_verified": j["files_verified"], "records": j["records"],
                       "s4_fields_complete": j["s4_fields_complete"]})
    print(json.dumps({"mode": a.mode, "status": j["status"], "windows": j["windows"],
                      "successful_writes": j["successful_writes"],
                      "tools_per_window": j["tools_per_window"], "tools_median": j["tools_median"],
                      "files_verified": j["files_verified"], "records": j["records"]}))
    if j["status"] == "PASS":
        return 0
    if j["status"] == "BLOCKED":
        return 3
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
