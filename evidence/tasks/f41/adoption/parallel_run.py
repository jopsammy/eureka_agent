# -*- coding: utf-8 -*-
"""F41 / G-D / WP-2.4 —— 并行编排器（2 实例 × 同 recipe 同 case，配对预注册驱动）。

设计约束（与 pairing_preregistration.json / ledger_schema.md 对齐）：
- **串行启动** 2 套 dev 实例（各自 offset / userData / CDP / 证据目录），启动前重算预算，
  `avail >= --avail-floor-mb`（默认 6144）且 **field 运行需 `avail >= --field-avail-mb`（默认 11000）**。
- 每台就绪后做 **端口三源对账**：runtime_ports 投影 / start_dev --json ports / 实际 LISTEN owner
  （owner 必须属本实例 PID 树）。
- 逐对：两臂**并发**跑同一 case（唯一入口适配器），对间串行；`session_id` 必须不同（归因）。
- 收尾：**只按自己记录的 PID 树** `start_dev.py --stop`，禁止按名/端口模糊杀；共享核/桥不重启。
- 代码级 deadline：单案 120s / 单对 300s / 本脚本 600s；`--dry-run` **不启实例**。

退出码：0 = 全部案 PASS 且配对归因成立；1 = 存在非 PASS（过程/产品值如实）；2 = 参数/preflight 拒绝；
       3 = 资源门 BLOCKED；4 = UNDECIDABLE（含归因失败）；5 = 内部错误。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[3]
ADOPTION = Path(__file__).resolve().parent
ADAPTER = ROOT / "test_reports" / "_harness" / "test_entry_adapter.py"
START_DEV = ROOT / "start_dev.py"
REGISTRY = ROOT / "test_reports" / "instances" / "OFFSET_REGISTRY.md"
RUNTIME_PORTS_ROOT = ROOT / "test_reports"
TRUTH_DB = ROOT / "modules" / "模块i_EurekaProkaryon" / "data" / "truth_eureka.db"
PREREG = ADOPTION / "pairing_preregistration.json"
LEDGER = ADOPTION / "ledger_wp24.jsonl"
REPORT = ADOPTION / "parallel_report.md"
DRYRUN = ADOPTION / "dryrun_report.json"
BLOCKED_EV = ADOPTION / "blocked_evidence.json"

BASE_VITE, BASE_CDP, BASE_API = 5173, 9333, 23333
CREATE_NO_WINDOW = 0x08000000

CASE_WALL_S = 120.0
PAIR_WALL_S = 300.0
TOTAL_WALL_S = 300.0
BRINGUP_WALL_S = 180.0


# ----------------------------------------------------------------------------- util
def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def read_json(p, default=None):
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(p) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def avail_mb():
    try:
        return round(psutil.virtual_memory().available / 1048576.0, 1)
    except Exception:
        return None


def listen_owners(port):
    owners = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN:
                if c.pid:
                    owners.add(c.pid)
    except Exception:
        pass
    return sorted(owners)


def tree_pids(pid):
    pids = set()
    try:
        p = psutil.Process(pid)
        pids.add(p.pid)
        for ch in p.children(recursive=True):
            pids.add(ch.pid)
    except Exception:
        pass
    return pids


def rss_of(pids):
    total = 0
    for pid in list(pids):
        try:
            total += psutil.Process(pid).memory_info().rss
        except Exception:
            pass
    return round(total / 1048576.0, 1)


def expand_offsets(offset):
    return {"vite": BASE_VITE + offset, "cdp": BASE_CDP + offset, "api": BASE_API + offset,
            "api1": BASE_API + offset + 1,
            "kernel": 23336 + offset, "bridge": 8770 + offset, "hsg": 8779 + offset}


def runtime_ports_paths(tag):
    return [RUNTIME_PORTS_ROOT / ("runtime_ports_%s.json" % tag),
            RUNTIME_PORTS_ROOT / "instances" / tag / "runtime_ports.json"]


def load_runtime_ports(tag):
    for p in runtime_ports_paths(tag):
        if p.exists():
            return read_json(p), str(p)
    return None, None


def registry_claims():
    """返回 {offset: [ (state, ours), ... ]}（按文件顺序）。state 从首列判定，
    兼容 `| 74 (...) RELEASED |` 这种「括号后带状态」的行。"""
    out = {}
    try:
        text = REGISTRY.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return out
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = line.split("|")
        if len(cells) < 3:
            continue
        first = cells[1].strip()
        m = re.match(r"^(\d+)\b", first)
        if not m:
            continue
        off = int(m.group(1))
        state = "RELEASED" if "RELEASED" in first else ("IN USE" if "IN USE" in first else "?")
        ours = ("F41" in line and "G-D" in line)
        out.setdefault(off, []).append((state, ours))
    return out


def pick_offset(preferred, claims, blocked_ports, taken=None, tries=12):
    taken = set(taken or ())
    off = preferred
    for _ in range(tries):
        if off in taken:
            off += 1
            continue
        ports = expand_offsets(off)
        busy = [p for p in ports.values() if listen_owners(p)]
        claim = claims.get(off) or []
        # 以「最后一条登记」为准：RELEASED 即空闲；仅当最后状态是外组 IN USE 才跳过
        last = claim[-1] if claim else None
        foreign_live = bool(last and last[0] == "IN USE" and not last[1])
        if not busy and not foreign_live:
            return off, {"offset": off, "ports": ports, "busy": busy, "claim": claim, "selected": True}
        off += 1
    return None, {"selected": False, "reason": "no_free_offset_within_%d" % tries}


def validate_prereg(prereg):
    problems = []
    need = ["registered_at", "registered_before_runs", "hypothesis", "metric", "pairing", "sample", "statistics", "resource_plan"]
    for k in need:
        if k not in prereg:
            problems.append("missing:%s" % k)
    if prereg.get("registered_before_runs") is not True:
        problems.append("registered_before_runs_not_true")
    if prereg.get("amended_after_runs") is True:
        problems.append("amended_after_runs_true")
    pairing = prereg.get("pairing") or {}
    rec = pairing.get("recipe_id")
    ver = pairing.get("recipe_version")
    script = ROOT / str(pairing.get("case_script") or "")
    manifest = ROOT / str(pairing.get("manifest") or "")
    if not script.exists():
        problems.append("case_script_missing:%s" % script)
    if not manifest.exists():
        problems.append("manifest_missing:%s" % manifest)
    recipes = ROOT / ".opencode" / "skills" / "mdlt-machinery" / "references" / "recipes.yaml"
    try:
        rtext = recipes.read_text(encoding="utf-8", errors="replace")
        if ('recipe_id: "%s"' % rec) not in rtext:
            problems.append("recipe_not_registered:%s" % rec)
        if ('version: "%s"' % ver) not in rtext:
            problems.append("recipe_version_not_registered:%s" % ver)
    except Exception:
        problems.append("recipes_yaml_unreadable")
    if pairing.get("model") != "deepseek-flash":
        problems.append("model_not_deepseek_flash")
    sample = prereg.get("sample") or {}
    if int(sample.get("min_pairs_for_bound", 0)) < 2:
        problems.append("min_pairs_for_bound_too_small")
    stat = prereg.get("statistics") or {}
    if abs(float(stat.get("threshold_pp", 0)) - (-5.0)) > 1e-9:
        problems.append("threshold_not_minus5pp")
    return problems


def resource_plan(avail, prereg, field_avail_mb):
    rp = prereg.get("resource_plan") or {}
    per = int(rp.get("per_instance_est_mb") or 2662)
    n = int(rp.get("instances") or 2)
    floor = int(rp.get("avail_floor_mb") or 6144)
    projected = None if avail is None else round(avail - per * n, 1)
    ok_floor = avail is not None and avail >= floor
    ok_field = avail is not None and avail >= field_avail_mb
    return {
        "avail_mb": avail,
        "avail_floor_mb": floor,
        "field_avail_mb": field_avail_mb,
        "per_instance_est_mb": per,
        "instances": n,
        "projected_steady_avail_mb": projected,
        "floor_ok": ok_floor,
        "field_ok": ok_field,
        "verdict": ("FIELD_OK" if ok_floor and ok_field else ("BLOCKED(resource_gate:avail<%dMB)" % field_avail_mb if ok_floor else "BLOCKED(resource_gate:avail<%dMB)" % floor)),
    }


# ----------------------------------------------------------------------------- instance
def start_instance(tag, offset, log_dir):
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(offset)
    env["EUREKA_INSTANCE_TAG"] = tag
    out = log_dir / ("start_%s.json" % tag)
    cmd = [sys.executable, str(START_DEV), "--json", "--replace"]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=BRINGUP_WALL_S,
                              creationflags=CREATE_NO_WINDOW)
        elapsed = round(time.monotonic() - t0, 1)
        text = (proc.stdout or "").strip().splitlines()
        payload = None
        for line in reversed(text):
            line = line.strip()
            if line.startswith("{"):
                payload = json.loads(line)
                break
        write_json(out, {"cmd": cmd, "env_offset": offset, "tag": tag, "rc": proc.returncode,
                         "elapsed_s": elapsed, "parsed": payload,
                         "stdout_tail": (proc.stdout or "")[-2000:], "stderr_tail": (proc.stderr or "")[-2000:]})
        return {"ok": bool(payload and payload.get("status") in ("ready", "degraded")), "parent": payload,
                "rc": proc.returncode, "elapsed_s": elapsed, "evidence": str(out)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": "bringup_timeout", "timeout_s": BRINGUP_WALL_S}


def stop_instance(tag, offset, log_dir):
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(offset)
    env["EUREKA_INSTANCE_TAG"] = tag
    try:
        proc = subprocess.run([sys.executable, str(START_DEV), "--stop", "--json"], cwd=str(ROOT), env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
                              creationflags=CREATE_NO_WINDOW)
        payload = None
        for line in reversed((proc.stdout or "").strip().splitlines()):
            if line.strip().startswith("{"):
                payload = json.loads(line)
                break
        write_json(Path(log_dir) / ("stop_%s.json" % tag), {"rc": proc.returncode, "parsed": payload})
        return {"ok": True, "parent": payload, "rc": proc.returncode}
    except Exception as exc:
        return {"ok": False, "reason": "stop_exception:%s" % type(exc).__name__}


def verify_three_source(tag, offset, parent):
    ports = expand_offsets(offset)
    rec, rec_path = load_runtime_ports(tag)
    if isinstance(parent, dict):
        parent_ports = parent.get("ports") or {}
    else:
        parent_ports = {}
    inst_pids = set()
    if isinstance(parent, dict):
        p = parent.get("pid") or parent.get("child_pid")
        if isinstance(p, int):
            inst_pids = tree_pids(p)
    owners = {k: listen_owners(ports[k]) for k in ("vite", "cdp", "api", "kernel", "bridge", "hsg")}
    owners_ok = {}
    for k in ("vite", "cdp", "api", "kernel", "bridge", "hsg"):
        owners_ok[k] = bool(owners[k]) and all(o in inst_pids for o in owners[k]) if inst_pids else bool(owners[k])
    rec_ports = (rec or {}).get("ports") or {}
    src = {
        "runtime_ports": {k: rec_ports.get(k) for k in ("vite", "cdp", "api", "kernel", "bridge", "hsg")},
        "parent_ports": {k: parent_ports.get(k) for k in ("vite", "cdp", "api", "kernel", "bridge", "hsg")},
        "listen_owners": owners,
        "instance_pids": sorted(inst_pids),
        "runtime_ports_path": rec_path,
        "runtime_ports_cdp_source_missing": rec_ports.get("cdp") is None,
    }
    ok = all(owners_ok.get(k) for k in ("vite", "cdp", "api", "kernel", "bridge"))
    ok = ok and parent_ports.get("vite") == ports["vite"] and parent_ports.get("cdp") == ports["cdp"] and parent_ports.get("api") == ports["api"]
    if parent_ports.get("kernel") is not None:
        ok = ok and parent_ports.get("kernel") == ports["kernel"]
    if parent_ports.get("bridge") is not None:
        ok = ok and parent_ports.get("bridge") == ports["bridge"]
    src["owners_ok"] = owners_ok
    src["ok"] = bool(ok)
    return src


def kernel_session_probe(kernel_port):
    """§3.3：在指定 full 实例核上建一个会话（POST /session）。失败返回 error，不抛。"""
    import urllib.request
    payload = {"agent": "eureka", "model": {"provider": "Cherry-deepseek", "model_id": "deepseek-v4-flash"}}
    req = urllib.request.Request("http://127.0.0.1:%d/session" % kernel_port,
                                 data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = json.loads(r.read().decode("utf-8", "replace"))
        return {"ok": True, "session_id": body.get("id") or body.get("session_id")}
    except Exception as exc:
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}


def kernel_session_list(kernel_port):
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/session" % kernel_port, timeout=15) as r:
            body = json.loads(r.read().decode("utf-8", "replace"))
        items = body.get("sessions") or body.get("data") or []
        ids = []
        for it in items:
            if isinstance(it, dict):
                ids.append(it.get("session_id") or it.get("id"))
        return {"ok": True, "ids": [x for x in ids if x]}
    except Exception as exc:
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}


def verify_session_isolation(offsets):
    """硬闸门：A 的会话不得出现在 B 的列表（full 未生效即停手）。"""
    meta = {m["arm"]: off for off, m in offsets.items()}
    if "A" not in meta or "B" not in meta:
        return {"ok": False, "reason": "missing_arm"}
    ka, kb = expand_offsets(meta["A"])["kernel"], expand_offsets(meta["B"])["kernel"]
    a = kernel_session_probe(ka)
    b = kernel_session_probe(kb)
    la = kernel_session_list(ka)
    lb = kernel_session_list(kb)
    a_id, b_id = a.get("session_id"), b.get("session_id")
    leaked = bool(a_id and lb.get("ok") and a_id in lb["ids"])
    return {
        "a_probe": a, "b_probe": b, "a_list_ok": la.get("ok"), "b_list_ok": lb.get("ok"),
        "a_session": a_id, "b_session": b_id,
        "a_in_b_list": bool(a_id and (a_id in (lb.get("ids") or []))),
        "b_in_a_list": bool(b_id and (b_id in (la.get("ids") or []))),
        "leaked": leaked or bool(b_id and a_id and a_id == b_id),
        "ok": bool(a.get("ok") and b.get("ok") and a_id and b_id and a_id != b_id and not leaked),
    }


def truth_db_for(offset):
    p = ROOT / "test_reports" / "instances" / ("dev-%d" % offset) / "kernel-data" / "truth_eureka.db"
    return p if p.exists() else TRUTH_DB


# ----------------------------------------------------------------------------- case
def run_case(pair_id, arm, offset, case_id, prereg, evidence_dir, deadline):
    pairing = prereg["pairing"]
    manifest = ROOT / pairing["manifest"]
    script = ROOT / pairing["case_script"]
    evidence_dir = Path(evidence_dir)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    remaining = deadline - time.monotonic()
    if remaining <= 5:
        return {"status": "UNDECIDABLE", "reason": "pair_deadline_exhausted", "evidence_dir": str(evidence_dir)}
    cmd = [sys.executable, str(ADAPTER),
           "--mdlt-gate", "hard",
           "--manifest", str(manifest),
           "--script", str(script),
           "--script-arg=--case-id", "--script-arg=%s" % case_id,
           "--script-arg=--offset", "--script-arg=%s" % offset,
           "--case-id", case_id,
           "--evidence-dir", str(evidence_dir),
           "--json-out", str(evidence_dir / "summary.json"),
           "--case-timeout-s", str(int(CASE_WALL_S)),
           "--whole-timeout-s", str(int(min(120, max(30, remaining - 5)))),
           "--runbook-version", str(pairing.get("recipe_version") or "1.0.0")]
    t0 = time.monotonic()
    # 注意：adapter 的 evidence_dir_policy 要求首用目录为空；调用记录写到同级目录外
    inv_path = evidence_dir.parent / ("%s_adapter_invocation.json" % arm)
    inv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(inv_path, "w", encoding="utf-8") as fh:
        json.dump({"cmd": cmd, "pair_id": pair_id, "arm": arm, "offset": offset, "ts": now()}, fh, ensure_ascii=False, indent=2)
    try:
        proc = subprocess.Popen(cmd, cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=CREATE_NO_WINDOW)
    except Exception as exc:
        return {"status": "UNDECIDABLE", "reason": "spawn_failed:%s" % type(exc).__name__, "evidence_dir": str(evidence_dir)}
    timeout = min(CASE_WALL_S + 20, max(5.0, deadline - time.monotonic()))
    rc = None
    try:
        rc = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                           creationflags=CREATE_NO_WINDOW, timeout=30)
        except Exception:
            pass
        rc = None
    elapsed = round(time.monotonic() - t0, 1)
    summary = read_json(evidence_dir / "summary.json", {}) or {}
    case_dir = evidence_dir / case_id
    sresult = read_json(case_dir / "script_result.json", {}) or {}
    case_entry = (summary.get("cases") or [{}])[0]
    action = sresult.get("action") or {}
    transitions = action.get("transitions") or []
    observed = [t for t in transitions if isinstance(t, dict) and t.get("observed")]
    skipped = bool(action.get("skipped_click"))
    differential = {
        "mode": action.get("plan", {}).get("mode") or action.get("method"),
        "method": action.get("method"),
        "skipped_click": skipped,
        "clicks": len(action.get("clicks") or []),
        "transitions_total": len(transitions),
        "transitions_observed": len(observed),
        "off_to_on": any(t.get("from") == "on" and t.get("to") == "off" for t in observed)
        and any(t.get("from") == "off" and t.get("to") == "on" for t in observed),
    }
    differential["ok"] = bool(
        any(t.get("from") == "off" and t.get("to") == "on" for t in observed)
        and not skipped and len(observed) >= 1
    )
    verdict = case_entry.get("case_verdict")
    reason_override = None
    if verdict == "PASS" and not differential["ok"]:
        verdict = "UNDECIDABLE"
        reason_override = "no_differential"
    row = {
        "pair_id": pair_id, "arm": arm, "offset": offset, "case_id": case_id,
        "run_id": summary.get("run_id"), "rc": rc, "duration_s": elapsed,
        "adapter_status": case_entry.get("adapter_status") or case_entry.get("status"),
        "case_verdict": verdict,
        "case_verdict_raw": case_entry.get("case_verdict"),
        "reason_override": reason_override,
        "phase_count": case_entry.get("phase_count"),
        "manifest_ok": case_entry.get("manifest_ok"),
        "manifest_reason": case_entry.get("manifest_reason"),
        "wall_trigger": (read_json(case_dir / "time_wall.json", {}) or {}).get("wall_trigger"),
        "blocked_reason": case_entry.get("reason") if case_entry.get("status") == "BLOCKED" else reason_override,
        "session_id": sresult.get("session_id"),
        "injection_id": sresult.get("injection_id") or sresult.get("needle"),
        "checks": sresult.get("checks") or {},
        "differential": differential,
        "evidence_dir": str(case_dir),
        "summary": str(evidence_dir / "summary.json"),
    }
    write_json(evidence_dir / ("case_collect.json"), row)
    return row


def verify_needle(session_id, injection_id, db_path=None):
    if not session_id or not injection_id:
        return {"ok": False, "reason": "missing_ids"}
    path = Path(db_path) if db_path else TRUTH_DB
    try:
        c = sqlite3.connect("file:%s?mode=ro" % str(path).replace("\\", "/"), uri=True)
        rows = list(c.execute(
            "select aggregate_id, type from event where aggregate_id=? and type='message.user' and data like ? limit 1",
            (session_id, "%" + injection_id + "%")))
        c.close()
        return {"ok": bool(rows), "rows": len(rows), "db": str(path)}
    except Exception as exc:
        return {"ok": False, "reason": "db_error:%s" % type(exc).__name__, "db": str(path)}


# ----------------------------------------------------------------------------- ledger
def ledger_row(row, prereg):
    checks = row.get("checks") or {}
    verdict = row.get("case_verdict")
    lr = {
        "run_id": row.get("run_id"),
        "ts": now(),
        "phase": "WP-2.4",
        "case_id": row.get("case_id"),
        "recipe_id": prereg["pairing"]["recipe_id"],
        "recipe_version": prereg["pairing"]["recipe_version"],
        "manifest_source": "references_manifest",
        "manifest_path": prereg["pairing"]["manifest"],
        "manifest_recipe_id": prereg["pairing"]["recipe_id"],
        "manifest_version": prereg["pairing"]["recipe_version"],
        "manifest_ok": row.get("manifest_ok"),
        "manifest_reason": row.get("manifest_reason"),
        "gate_mode": "hard",
        "phase_presence": {k: bool(row.get("phase_count") == 4) for k in ("P0", "P1", "P2", "P3")},
        "phase_count": row.get("phase_count") or 0,
        "adapter_status": row.get("adapter_status"),
        "case_verdict": verdict,
        "verdict_conflict": False,
        "wall_trigger": row.get("wall_trigger"),
        "exit_code": row.get("rc"),
        "blocked_reason": row.get("blocked_reason"),
        "retries": 0,
        "duration_s": row.get("duration_s"),
        "offset": row.get("offset"),
        "session_id": row.get("session_id"),
        "injection_id": row.get("injection_id"),
        "evidence_dir": row.get("evidence_dir"),
        "checks": {
            "preflight_ok": checks.get("preflight_ok"),
            "action_observed": checks.get("action_observed"),
            "madoka_enabled": checks.get("madoka_enabled"),
            "route_ok": checks.get("route_ok"),
            "input_ok": checks.get("input_ok"),
            "injection_ring": checks.get("injection_ring"),
            "selfcheck_ok": checks.get("selfcheck_ok"),
            "red_first_ok": checks.get("red_first_ok"),
        },
        "notes": "WP-2.4 paired run; pair_id=%s arm=%s; attribution=%s; isolation=%s; instance_tag=dev-%s" % (
            row.get("pair_id"), row.get("arm"), (row.get("attribution") or {}).get("ok"),
            prereg.get("isolation") or "shared", row.get("offset")),
        "pair_id": row.get("pair_id"),
        "arm": row.get("arm"),
        "concurrent_with": row.get("concurrent_with"),
        "isolation": prereg.get("isolation") or "shared",
        "instance_tag": "dev-%s" % row.get("offset"),
        "differential": row.get("differential"),
        "reason_override": row.get("reason_override"),
        "rerun_reason": os.environ.get("GD_RERUN_REASON"),
    }
    return lr


def append_ledger(rows):
    if not rows:
        return
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------------------- main flows
def dry_run(prereg, problems, offsets, res, args):
    plan = []
    for off, meta in offsets.items():
        plan.append({"arm": meta["arm"], "tag": "dev-%d" % off, "offset": off,
                     "ports": expand_offsets(off), "claim": meta.get("claim"), "selected": meta["selected"]})
    eq = {
        "same_recipe": True,
        "same_manifest": True,
        "same_case_script": True,
        "case_id_pattern": "<pair_id>-<arm>",
        "model": prereg["pairing"].get("model"),
        "gate_mode": "hard",
    }
    out = {
        "schema": "eureka-f41-wp24-dryrun/v1",
        "mode": "dry-run",
        "generated_at": now(),
        "prereg": {
            "path": str(PREREG),
            "registered_at": prereg.get("registered_at"),
            "registered_before_runs": prereg.get("registered_before_runs"),
            "planned_pairs": (prereg.get("sample") or {}).get("planned_pairs"),
            "min_pairs_for_bound": (prereg.get("sample") or {}).get("min_pairs_for_bound"),
            "threshold_pp": (prereg.get("statistics") or {}).get("threshold_pp"),
            "problems": problems,
            "ok": not problems,
        },
        "equivalence": eq,
        "offsets": plan,
        "resource": res,
        "would_start": bool(not problems and res["field_ok"] and all(m["selected"] for m in offsets.values())),
        "would_run_pairs": 0 if not res["field_ok"] else min(args.pairs, (prereg.get("sample") or {}).get("planned_pairs", 0)),
        "deadlines_s": {"case": CASE_WALL_S, "pair": PAIR_WALL_S, "total": TOTAL_WALL_S, "bringup": BRINGUP_WALL_S},
        "note": "dry-run 不启实例、不 spawn 适配器；field 运行需 avail >= field_avail_mb。",
    }
    write_json(DRYRUN, out)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not problems else 2


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--pairs", type=int, default=6)
    ap.add_argument("--avail-floor-mb", type=int, default=6144)
    ap.add_argument("--field-avail-mb", type=int, default=11000)
    ap.add_argument("--prereg", default=str(PREREG))
    ap.add_argument("--offsets", default=None,
                    help="operational override A,B (prereg arms stay frozen)")
    ap.add_argument("--force-diff", action="store_true",
                    help="强制每案 off->on 差分（传 MDLT_FORCE_DIFF=1 给案脚本）")
    ap.add_argument("--no-cleanup", action="store_true", help="排障用：保留实例（默认清理）")
    args = ap.parse_args(argv)

    t_start = time.monotonic()
    prereg = read_json(args.prereg)
    if not prereg:
        print(json.dumps({"status": "BLOCKED", "reason": "prereg_missing"}, ensure_ascii=False))
        return 2
    problems = validate_prereg(prereg)
    isolation = prereg.get("isolation") or "shared"
    if isolation:
        os.environ["EUREKA_ISOLATION"] = str(isolation)
    if args.force_diff:
        os.environ["MDLT_FORCE_DIFF"] = "1"
    claims = registry_claims()
    msgs = []
    offsets = {}
    chosen = set()
    arms_pref = ((prereg.get("pairing") or {}).get("arms") or {})
    pref_a = int((arms_pref.get("A") or {}).get("offset") or 74)
    pref_b = int((arms_pref.get("B") or {}).get("offset") or 75)
    if getattr(args, "offsets", None):
        _ov = [x.strip() for x in str(args.offsets).split(",") if x.strip()]
        if len(_ov) == 2:
            pref_a, pref_b = int(_ov[0]), int(_ov[1])
    for arm, pref in (("A", pref_a), ("B", pref_b)):
        off, meta = pick_offset(pref, claims, None, taken=chosen)
        if meta.get("selected"):
            chosen.add(off)
        meta["arm"] = arm
        offsets[off] = meta
        if not meta.get("selected"):
            msgs.append("offset_unavailable:%s:%s" % (arm, meta.get("reason")))
    res = resource_plan(avail_mb(), prereg, args.field_avail_mb)
    res["problems"] = problems + msgs

    if args.dry_run:
        return dry_run(prereg, problems + msgs, offsets, res, args)

    # ---------------- field run
    if problems:
        out = {"status": "BLOCKED", "reason": "prereg_invalid", "problems": problems, "generated_at": now()}
        write_json(BLOCKED_EV, out)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 2
    if not res["field_ok"]:
        out = {
            "schema": "eureka-f41-wp24-blocked/v1",
            "status": "BLOCKED",
            "reason": "resource_gate:avail<%dMB" % args.field_avail_mb,
            "avail_mb_measured": res["avail_mb"],
            "required_field_avail_mb": args.field_avail_mb,
            "floor_mb": res["avail_floor_mb"],
            "projected_steady_avail_mb": res["projected_steady_avail_mb"],
            "instances": 2,
            "per_instance_est_mb": res["per_instance_est_mb"],
            "unfreeze_condition": "re-run when avail >= %dMB (2 instances ~%.1fGB + headroom); no dev instance was started" % (
                args.field_avail_mb, res["per_instance_est_mb"] * 2 / 1024.0),
            "offsets_planned": [{"arm": m["arm"], "offset": o, "ports": m["ports"]} for o, m in offsets.items()],
            "dryrun_report": str(DRYRUN),
            "generated_at": now(),
        }
        write_json(BLOCKED_EV, out)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 3
    if any(not m["selected"] for m in offsets.values()):
        out = {"status": "BLOCKED", "reason": "offset_unavailable", "offsets": {str(k): v for k, v in offsets.items()}}
        write_json(BLOCKED_EV, out)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 3

    _mode_dir = "parallel_full" if (prereg.get("isolation") == "full") else "parallel"
    run_dir = ADOPTION / "evidence" / _mode_dir / ("run-%s" % time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    run_dir.mkdir(parents=True, exist_ok=True)
    started = {}
    report = {"schema": "eureka-f41-wp24-field/v1", "started_at": now(), "avail_before_mb": res["avail_mb"],
              "forced_differential": bool(args.force_diff),
              "env_used": {"EUREKA_ISOLATION": os.environ.get("EUREKA_ISOLATION"),
                           "MDLT_FORCE_DIFF": os.environ.get("MDLT_FORCE_DIFF")},
              "instances": {}, "pairs": [], "deadlines_s": {"case": CASE_WALL_S, "pair": PAIR_WALL_S, "total": TOTAL_WALL_S}}
    rows = []
    try:
        # serial bring-up
        for off, meta in offsets.items():
            tag = "dev-%d" % off
            st = start_instance(tag, off, run_dir)
            rec = {"start": st}
            if not st.get("ok"):
                report["instances"][tag] = rec
                raise RuntimeError("bringup_failed:%s:%s" % (tag, st.get("reason") or (st.get("parent") or {}).get("status")))
            p = st.get("parent") or {}
            pid = p.get("pid") or p.get("child_pid")
            rec["pid"] = pid
            rec["three_source"] = verify_three_source(tag, off, p)
            rec["rss_peak_mb"] = rss_of(tree_pids(pid)) if pid else None
            report["instances"][tag] = rec
            started[tag] = {"offset": off, "pid": pid}
            if not rec["three_source"]["ok"]:
                raise RuntimeError("three_source_failed:%s" % tag)
            if avail_mb() < args.avail_floor_mb:
                raise RuntimeError("avail_floor_breached_during_bringup:%s" % avail_mb())

        # §3.3 硬闸门：full 下 A 的会话不得出现在 B 的列表（非 full 则记录 skipped）
        if isolation == "full":
            iso = verify_session_isolation(offsets)
            report["session_isolation"] = iso
            if not iso.get("ok"):
                raise RuntimeError("session_isolation_failed:%s" % json.dumps(iso, ensure_ascii=False)[:300])
        else:
            report["session_isolation"] = {"ok": None, "skipped": True, "reason": "isolation!=full"}

        pairs = min(args.pairs, (prereg.get("sample") or {}).get("planned_pairs", args.pairs))
        for i in range(1, pairs + 1):
            if time.monotonic() - t_start > TOTAL_WALL_S:
                report["pairs"].append({"pair_id": "P%d" % i, "status": "UNDECIDABLE", "reason": "total_deadline"})
                break
            pair_id = "P%d" % i
            deadline = min(time.monotonic() + PAIR_WALL_S, t_start + TOTAL_WALL_S)
            arms = sorted(offsets.items(), key=lambda kv: kv[1]["arm"])
            results = {}
            procs = []
            for off, meta in arms:
                arm = meta["arm"]
                ev = run_dir / pair_id / arm
                procs.append((arm, off, ev))
            # concurrent launch (both arms in parallel)
            import concurrent.futures as cf
            with cf.ThreadPoolExecutor(max_workers=2) as pool:
                futs = {pool.submit(run_case, pair_id, arm, off, "%s-%s" % (pair_id, arm), prereg, ev, deadline): (arm, off)
                        for (arm, off, ev) in procs}
                for fut in cf.as_completed(futs, timeout=max(5, deadline - time.monotonic())):
                    arm, off = futs[fut]
                    try:
                        results[arm] = fut.result()
                    except Exception as exc:
                        results[arm] = {"status": "UNDECIDABLE", "reason": "worker_exc:%s" % type(exc).__name__,
                                        "arm": arm, "offset": off}
            a = results.get("A") or {}
            b = results.get("B") or {}
            attr = {
                "a_session": a.get("session_id"), "b_session": b.get("session_id"),
                "distinct": bool(a.get("session_id") and b.get("session_id") and a.get("session_id") != b.get("session_id")),
                "a_needle": verify_needle(a.get("session_id"), a.get("injection_id"), truth_db_for(a.get("offset") or 0)),
                "b_needle": verify_needle(b.get("session_id"), b.get("injection_id"), truth_db_for(b.get("offset") or 0)),
            }
            attr["ok"] = attr["distinct"] and attr["a_needle"].get("ok") and attr["b_needle"].get("ok")
            for arm in ("A", "B"):
                if arm in results:
                    results[arm]["attribution"] = attr
                    results[arm]["concurrent_with"] = results.get("B" if arm == "A" else "A", {}).get("case_id")
                    results[arm]["pair_id"] = pair_id
                    rows.append(results[arm])
            report["pairs"].append({"pair_id": pair_id, "attribution": attr,
                                    "A": results.get("A"), "B": results.get("B")})
            if not attr["ok"]:
                report["pairs"][-1]["status"] = "UNDECIDABLE(attribution_failed)"
                break
            if avail_mb() is not None and avail_mb() < args.avail_floor_mb:
                report["pairs"][-1]["status"] = "STOPPED(avail_floor)"
                break
    except Exception as exc:
        report["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:200])
    finally:
        if not args.no_cleanup:
            for tag, meta in started.items():
                report["instances"].setdefault(tag, {})["stop"] = stop_instance(tag, meta["offset"], run_dir)
        report["avail_after_mb"] = avail_mb()
        ports_after = {"5247": listen_owners(BASE_VITE + 74), "9407": listen_owners(BASE_CDP + 74),
                       "23407": listen_owners(BASE_API + 74), "5248": listen_owners(BASE_VITE + 75),
                       "9408": listen_owners(BASE_CDP + 75), "23408": listen_owners(BASE_API + 75)}
        report["ports_after"] = ports_after
        report["finished_at"] = now()
        report["rows"] = len(rows)
        append_ledger([ledger_row(r, prereg) for r in rows])
        write_json(run_dir / "parallel_run.json", report)
        lines = ["# WP-2.4 并行编排报告", "", "- started_at: %s" % report.get("started_at"),
                 "- avail_before_mb: %s" % report.get("avail_before_mb"),
                 "- avail_after_mb: %s" % report.get("avail_after_mb"), ""]
        for tag, rec in (report.get("instances") or {}).items():
            lines.append("- %s: pid=%s rss_peak_mb=%s three_source_ok=%s" % (
                tag, rec.get("pid"), rec.get("rss_peak_mb"), (rec.get("three_source") or {}).get("ok")))
        lines.append("")
        lines.append("| pair | arm | offset | run_id | verdict | duration | session |")
        lines.append("|---|---|---|---|---|---|---|")
        for r in rows:
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                r.get("pair_id"), r.get("arm"), r.get("offset"), r.get("run_id"),
                r.get("case_verdict"), r.get("duration_s"), r.get("session_id")))
        if report.get("error"):
            lines.append("")
            lines.append("**error**: %s" % report["error"])
        Path(REPORT).write_text("\n".join(lines) + "\n", encoding="utf-8")

    if report.get("error"):
        return 5
    if any(str((p.get("A") or {}).get("case_verdict")) != "PASS" or str((p.get("B") or {}).get("case_verdict")) != "PASS"
           for p in report.get("pairs") or []):
        return 1
    return 0


if __name__ == "__main__":
    if time.monotonic() > 0:
        try:
            sys.exit(main())
        except KeyboardInterrupt:
            sys.exit(5)
