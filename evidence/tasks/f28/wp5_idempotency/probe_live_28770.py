# -*- coding: utf-8 -*-
"""f28-C6 channel B (MDLT, API level): private bridge 28770 -> shared kernel 4096.

Covers:
  1. fork same key twice -> same child;
  2. child deleted out-of-band (kernel) -> same key forks a NEW child (liveness);
  3. child deleted through the bridge -> same key forks a NEW child (tombstone);
  4. compact same content boundary twice -> exactly 1 compaction message;
  5. revert same target twice -> kernel revert.messageID stable (then unrevert).

Never restarts shared kernel 4096 / shared bridge 8770. Private bridge is stopped
by exact PID at the end. Hard deadline: 280s.
"""
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f28", "wp5_idempotency")
RESULT = os.path.join(OUT, "live_28770.json")
CLEANUP = os.path.join(OUT, "cleanup.json")
LEDGER = os.path.join(OUT, "capability_ledger.jsonl")
BRIDGE = "http://127.0.0.1:28770"
KERNEL = "http://127.0.0.1:4096"
NEEDLE = "F28WP5-20261104"
PROMPT_TEXT = f"只回复 OK，并在回复中原样包含标记 {NEEDLE}。不要调用任何工具。"
DEADLINE_S = 280
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
MODEL = {"id": "kimi-k2.7-code", "providerID": "opencode-go", "variant": "default"}

START = time.time()


def deadline_left():
    return DEADLINE_S - (time.time() - START)


def call(base, method, path, body=None, headers=None, timeout=60, retries=1):
    data = None if body is None else json.dumps(body).encode("utf-8")
    last = None
    for _ in range(max(1, retries)):
        req = urllib.request.Request(base + path, data=data, method=method)
        if body is not None:
            req.add_header("Content-Type", "application/json")
        for key, value in (headers or {}).items():
            req.add_header(key, value)
        try:
            with urllib.request.urlopen(req, timeout=min(timeout, max(5, deadline_left()))) as resp:
                raw = resp.read()
                try:
                    parsed = json.loads(raw) if raw else None
                except ValueError:
                    parsed = raw.decode("utf-8", "replace")
                return resp.status, parsed
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                parsed = json.loads(raw) if raw else None
            except ValueError:
                parsed = raw.decode("utf-8", "replace")
            return exc.code, parsed
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(0.4)
    return 0, {"error": f"connection failed: {last}"}


def mem_avail_mb():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return round(status.ullAvailPhys / (1024 * 1024))


def port_owners(port):
    try:
        out = subprocess.run(
            ["netstat", "-ano", "-p", "TCP"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            creationflags=NO_WINDOW,
        ).stdout
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
    owners = set()
    for line in out.splitlines():
        if "LISTENING" not in line or f":{port} " not in line:
            continue
        parts = line.split()
        if parts and parts[-1].isdigit():
            owners.add(int(parts[-1]))
    return sorted(owners)


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def kernel_messages(sid):
    return call(KERNEL, "GET", f"/session/{sid}/message", timeout=30)


def kernel_session(sid):
    return call(KERNEL, "GET", f"/session/{sid}", timeout=20)


def info_of(message):
    info = message.get("info") if isinstance(message, dict) else None
    return info if isinstance(info, dict) else (message if isinstance(message, dict) else {})


def parts_of(message):
    parts = message.get("parts") if isinstance(message, dict) else None
    return parts if isinstance(parts, list) else []


def message_text(message):
    return "\n".join(
        part.get("text")
        for part in parts_of(message)
        if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str)
    )


def compaction_count(messages):
    count = 0
    for message in messages if isinstance(messages, list) else []:
        for part in parts_of(message):
            if isinstance(part, dict) and part.get("type") == "compaction":
                count += 1
    return count


def content_boundary(messages):
    """独立实现的 stable content fingerprint（排除 compaction 消息）。"""
    ids = []
    for message in messages if isinstance(messages, list) else []:
        info, parts = info_of(message), parts_of(message)
        if str(info.get("type") or "") == "compaction":
            continue
        if any(isinstance(p, dict) and p.get("type") == "compaction" for p in parts):
            continue
        if info.get("role") == "assistant" and info.get("summary"):
            continue
        ids.append(str(info.get("id")))
    digest = hashlib.sha1("\n".join(ids).encode("utf-8")).hexdigest()[:16]
    return {"count": len(ids), "last": ids[-1] if ids else None, "digest": digest}


def ledger_rows():
    if not os.path.isfile(LEDGER):
        return []
    rows = []
    with open(LEDGER, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    return rows


def stop_pid(pid):
    if not pid:
        return False
    try:
        subprocess.run(
            ["taskkill", "/F", "/PID", str(pid)],
            capture_output=True,
            text=True,
            timeout=20,
            creationflags=NO_WINDOW,
        )
    except Exception:  # noqa: BLE001
        return False
    for _ in range(20):
        if not port_owners(28770):
            return True
        time.sleep(0.5)
    return not bool(port_owners(28770))


def main():
    result = {
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "needle": NEEDLE,
        "bridge": BRIDGE,
        "kernel": KERNEL,
        "checks": {},
        "steps": {},
        "evidence": {},
    }
    meta = load_json(os.path.join(OUT, "prod_bridge.json"))
    bridge_pid = meta.get("pid")
    pre_avail = mem_avail_mb()
    pre_ports = {"4096": port_owners(4096), "8770": port_owners(8770), "28770": port_owners(28770)}
    try:
        segment_path = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "prompt_segments", "active.md")
        with open(segment_path, "rb") as fh:
            segment_before = hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        segment_before = None

    result["preflight"] = {
        "avail_mb": pre_avail,
        "ports": pre_ports,
        "bridge_pid": bridge_pid,
        "active_segment_sha256": segment_before,
    }

    session_id = None
    children = []
    try:
        # ---- preflight gate -----------------------------------------------------------
        blocked = []
        if pre_avail < 6144:
            blocked.append(f"avail={pre_avail}MB < 6144MB")
        if not pre_ports.get("4096"):
            blocked.append("kernel 4096 not listening")
        if bridge_pid and port_owners(28770) != [bridge_pid]:
            blocked.append(f"28770 owner={port_owners(28770)} != bridge pid {bridge_pid}")
        status, health = call(BRIDGE, "GET", "/healthz", timeout=10)
        if status != 200:
            blocked.append(f"bridge healthz={status}")
        status, sessions = call(KERNEL, "GET", "/session", timeout=20)
        if status != 200:
            blocked.append(f"kernel GET /session={status}")
        result["checks"]["preflight"] = not blocked
        if blocked:
            result["verdict"] = "BLOCKED"
            result["blocked_reasons"] = blocked
            return result

        # ---- session + real turn ------------------------------------------------------
        status, created = call(
            BRIDGE,
            "POST",
            "/api/session",
            {"title": "f28 wp5 idempotency", "agent": "eureka", "model": MODEL},
            timeout=30,
        )
        session_id = ((created or {}).get("data") or {}).get("id") if isinstance(created, dict) else None
        result["steps"]["create_session"] = {"status": status, "id": session_id}
        result["checks"]["create_session"] = bool(status == 200 and session_id)
        if not session_id:
            result["verdict"] = "UNDECIDABLE"
            result["reasons"] = ["session create failed; observation never happened"]
            return result

        status, prompted = call(
            BRIDGE,
            "POST",
            f"/api/session/{session_id}/prompt",
            {"prompt": {"text": PROMPT_TEXT}, "agent": "eureka"},
            timeout=90,
        )
        result["steps"]["prompt"] = {"status": status, "body": str(prompted)[:200]}

        turn = {
            "needle_hit": False,
            "needle_in_user": False,
            "needle_in_assistant": False,
            "user_mid": None,
            "assistant_mid": None,
            "assistant_text": "",
            "messages": 0,
        }
        turn_deadline = min(time.time() + 150, START + DEADLINE_S - 40)
        while time.time() < turn_deadline:
            status, messages = kernel_messages(session_id)
            if status == 200 and isinstance(messages, list):
                turn["messages"] = len(messages)
                for message in messages:
                    info = info_of(message)
                    text = message_text(message)
                    blob = json.dumps(message, ensure_ascii=False)
                    if info.get("role") == "user":
                        has_needle = NEEDLE in blob
                        if has_needle:
                            turn["needle_in_user"] = True
                            turn["user_mid"] = info.get("id")
                        elif not turn["user_mid"]:
                            turn["user_mid"] = info.get("id")
                    if info.get("role") == "assistant":
                        turn["assistant_mid"] = info.get("id")
                        if text:
                            turn["assistant_text"] = text[:200]
                        turn["needle_in_assistant"] = NEEDLE in (text or blob)
                turn["needle_hit"] = turn["needle_in_user"] and turn["needle_in_assistant"]
                if turn["user_mid"] and turn["assistant_text"]:
                    break
            time.sleep(3)
        result["turn"] = turn
        result["checks"]["injection_observed"] = bool(turn["needle_in_user"])
        result["checks"]["needle_hit"] = bool(turn["needle_hit"])
        result["checks"]["assistant_replied"] = bool(turn["assistant_mid"] and turn["assistant_text"])
        if not turn["needle_in_user"] or not turn["assistant_mid"]:
            result["verdict"] = "UNDECIDABLE"
            result["reasons"] = ["prompt/assistant turn never observed in kernel messages"]
            return result

        user_mid = turn["user_mid"]
        headers = {"X-Eureka-Request-Id": f"ui-{user_mid}"}

        # ---- fork replay -------------------------------------------------------------
        def fork():
            status, body = call(
                BRIDGE,
                "POST",
                f"/api/session/{session_id}/fork",
                {"messageID": user_mid},
                headers=headers,
                timeout=60,
            )
            child = ((body or {}).get("data") or {}).get("id") if isinstance(body, dict) else None
            return status, child

        s1, child1 = fork()
        s2, child2 = fork()
        result["steps"]["fork_same_key"] = {"status": [s1, s2], "children": [child1, child2]}
        result["checks"]["fork_same_child"] = bool(child1 and child1 == child2)
        result["checks"]["fork_child_alive"] = bool(child1 and kernel_session(child1)[0] == 200)
        if child1:
            children.append(child1)

        # ---- liveness: delete child out-of-band, then same key must fork anew ----------
        status, _ = call(KERNEL, "DELETE", f"/session/{child1}", timeout=30)
        gone = kernel_session(child1)[0] == 404
        s3, child3 = fork()
        result["steps"]["fork_after_kernel_delete"] = {
            "kernel_delete_status": status,
            "child_gone": gone,
            "fork_status": s3,
            "child": child3,
        }
        result["checks"]["liveness_new_child"] = bool(
            gone and child3 and child3 != child1 and kernel_session(child3)[0] == 200
        )
        if child3:
            children.append(child3)

        # ---- tombstone: delete through the bridge, then same key must fork anew -------
        status, _ = call(BRIDGE, "DELETE", f"/api/session/{child3}", timeout=40)
        gone = kernel_session(child3)[0] == 404
        s4, child4 = fork()
        result["steps"]["fork_after_bridge_delete"] = {
            "bridge_delete_status": status,
            "child_gone": gone,
            "fork_status": s4,
            "child": child4,
        }
        result["checks"]["tombstone_new_child"] = bool(
            gone and child4 and child4 != child3 and kernel_session(child4)[0] == 200
        )
        if child4:
            children.append(child4)

        # ---- compact same boundary twice --------------------------------------------
        status, mode = call(BRIDGE, "POST", "/api/governance/mode", {"mode": "指挥"}, timeout=60)
        result["steps"]["mode_command"] = {
            "status": status,
            "exposed": ((mode or {}).get("data") or {}).get("self_compaction_exposed"),
        }
        km_status, messages_before = kernel_messages(session_id)
        boundary_before = content_boundary(messages_before)
        compactions_before = compaction_count(messages_before)
        c1_status, c1_body = call(BRIDGE, "POST", f"/api/session/{session_id}/summarize", None, timeout=150)
        km_status2, messages_after_1 = kernel_messages(session_id)
        compactions_after_1 = compaction_count(messages_after_1)
        boundary_after_1 = content_boundary(messages_after_1)
        c2_status, c2_body = call(BRIDGE, "POST", f"/api/session/{session_id}/summarize", None, timeout=150)
        km_status3, messages_after_2 = kernel_messages(session_id)
        compactions_after_2 = compaction_count(messages_after_2)
        result["steps"]["compact"] = {
            "status": [c1_status, c2_status],
            "body": [str(c1_body)[:120], str(c2_body)[:120]],
            "compactions_before": compactions_before,
            "compactions_after_1": compactions_after_1,
            "compactions_after_2": compactions_after_2,
            "boundary_before": boundary_before,
            "boundary_after_1": boundary_after_1,
        }
        result["checks"]["compact_single"] = bool(
            compactions_before == 0 and compactions_after_1 == 1 and compactions_after_2 == 1
        )
        result["checks"]["compact_replay_equal"] = bool(c1_status == 200 and c2_status == 200 and c1_body == c2_body)
        result["checks"]["compact_boundary_stable"] = boundary_before == boundary_after_1

        # ---- revert same target twice ------------------------------------------------
        r1_status, r1_body = call(
            BRIDGE,
            "POST",
            f"/api/session/{session_id}/revert",
            {"messageID": user_mid},
            timeout=40,
        )
        _, session_1 = kernel_session(session_id)
        r2_status, r2_body = call(
            BRIDGE,
            "POST",
            f"/api/session/{session_id}/revert",
            {"messageID": user_mid},
            timeout=40,
        )
        _, session_2 = kernel_session(session_id)
        revert_1 = (session_1 or {}).get("revert") if isinstance(session_1, dict) else None
        revert_2 = (session_2 or {}).get("revert") if isinstance(session_2, dict) else None
        u_status, _ = call(BRIDGE, "POST", f"/api/session/{session_id}/unrevert", None, timeout=40)
        _, session_3 = kernel_session(session_id)
        revert_3 = (session_3 or {}).get("revert") if isinstance(session_3, dict) else None
        result["steps"]["revert"] = {
            "status": [r1_status, r2_status, u_status],
            "revert_after_first": revert_1,
            "revert_after_second": revert_2,
            "revert_after_unrevert": revert_3,
        }

        def revert_target(value):
            if isinstance(value, dict):
                return value.get("messageID") or value.get("messageId")
            return value

        result["checks"]["revert_same_target"] = bool(
            r1_status == 200 and r2_status == 200 and revert_target(revert_1) == user_mid and revert_target(revert_2) == user_mid
        )
        result["checks"]["revert_restored"] = bool(revert_3 in (None, {}, False))

        # ---- instrumentation self-check ---------------------------------------------
        rows = ledger_rows()
        effective = {}
        for row in rows:
            key = row.get("key")
            if not isinstance(key, str):
                continue
            if row.get("invalidated") is True:
                effective.pop(key, None)
            else:
                effective[key] = row
        fork_prefix = f"cap.fork:{session_id}:"
        record_fork = [
            row for row in rows
            if not row.get("invalidated") and row.get("capability") == "fork"
            and row.get("key", "").startswith(fork_prefix)
        ]
        active_fork = [
            row for key, row in effective.items()
            if row.get("capability") == "fork" and key.startswith(fork_prefix)
        ]
        tombstones = [
            row for row in rows
            if row.get("invalidated") and row.get("key", "").startswith(fork_prefix)
        ]
        result["evidence"]["ledger"] = {
            "path": LEDGER,
            "rows": len(rows),
            "fork_record_rows": len(record_fork),
            "active_fork_keys_effective": [row.get("key") for row in active_fork],
            "active_fork_resource_ids": [row.get("resource_ids") for row in active_fork],
            "tombstones": len(tombstones),
        }
        result["checks"]["ledger_rows_present"] = bool(rows and record_fork)
        result["checks"]["ledger_tombstones_present"] = len(tombstones) >= 2
        result["checks"]["ledger_effective_active_is_last_child"] = bool(
            len(active_fork) == 1
            and child4
            and active_fork[0].get("resource_ids") == [child4]
        )
        result["checks"]["port_28770_owned_by_bridge"] = port_owners(28770) == ([bridge_pid] if bridge_pid else [])
        result["evidence"]["kernel_message_counts"] = {
            "before_compact": len(messages_before) if isinstance(messages_before, list) else None,
            "after_two_compacts": len(messages_after_2) if isinstance(messages_after_2, list) else None,
        }
        result["checks"]["kernel_messages_observed"] = bool(
            isinstance(messages_before, list) and isinstance(messages_after_2, list) and messages_before
        )
    except Exception as exc:  # noqa: BLE001 - 记录后按可判定性收口
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        cleanup = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        # delete remaining test sessions (best effort, through the bridge)
        for child in children:
            call(BRIDGE, "DELETE", f"/api/session/{child}", timeout=20, retries=1)
        if session_id:
            call(BRIDGE, "DELETE", f"/api/session/{session_id}", timeout=20, retries=1)
        cleanup["parent_gone"] = bool(session_id) and kernel_session(session_id)[0] == 404
        cleanup["children"] = children
        # restore mode segment to default (pre-state was empty), then stop the private bridge
        try:
            call(BRIDGE, "POST", "/api/governance/mode", {"mode": "常规档"}, timeout=60, retries=1)
        except Exception:  # noqa: BLE001
            pass
        cleanup["bridge_pid"] = bridge_pid
        cleanup["bridge_stopped"] = stop_pid(bridge_pid)
        post_ports = {"4096": port_owners(4096), "8770": port_owners(8770), "28770": port_owners(28770)}
        cleanup["ports_after"] = post_ports
        cleanup["shared_4096_unchanged"] = pre_ports.get("4096") == post_ports.get("4096")
        cleanup["shared_8770_unchanged"] = pre_ports.get("8770") == post_ports.get("8770")
        cleanup["avail_mb"] = mem_avail_mb()
        try:
            segment_path = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "prompt_segments", "active.md")
            with open(segment_path, "rb") as fh:
                cleanup["active_segment_sha256_after"] = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            cleanup["active_segment_sha256_after"] = None
        cleanup["active_segment_restored"] = (
            cleanup.get("active_segment_sha256_after") == result.get("preflight", {}).get("active_segment_sha256")
        )
        cleanup["verdict"] = "PASS" if (
            cleanup["bridge_stopped"]
            and not post_ports["28770"]
            and cleanup["shared_4096_unchanged"]
            and cleanup["shared_8770_unchanged"]
            and cleanup["active_segment_restored"]
        ) else "FAIL"
        with open(CLEANUP, "w", encoding="utf-8") as fh:
            json.dump(cleanup, fh, ensure_ascii=False, indent=2)
        result["cleanup"] = cleanup

    # ---- verdict (four values) -------------------------------------------------------
    required = [
        "preflight",
        "create_session",
        "injection_observed",
        "assistant_replied",
        "needle_hit",
        "fork_same_child",
        "fork_child_alive",
        "liveness_new_child",
        "tombstone_new_child",
        "compact_single",
        "compact_replay_equal",
        "compact_boundary_stable",
        "revert_same_target",
        "revert_restored",
        "ledger_rows_present",
        "ledger_tombstones_present",
        "ledger_effective_active_is_last_child",
        "port_28770_owned_by_bridge",
        "kernel_messages_observed",
    ]
    checks = result.get("checks", {})
    self_check_ok = all(
        checks.get(name)
        for name in ("preflight", "injection_observed", "kernel_messages_observed", "ledger_rows_present")
    )
    if "verdict" not in result:
        if not self_check_ok:
            result["verdict"] = "UNDECIDABLE"
            result["reasons"] = ["instrumentation self-check failed; observation may not have happened"]
        elif all(checks.get(name) for name in required):
            result["verdict"] = "PASS"
        else:
            result["verdict"] = "FAIL"
            result["reasons"] = [name for name in required if not checks.get(name)]
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(time.time() - START, 1)
    return result


if __name__ == "__main__":
    outcome = main()
    with open(RESULT, "w", encoding="utf-8") as fh:
        json.dump(outcome, fh, ensure_ascii=False, indent=2)
    print(json.dumps(
        {
            "verdict": outcome.get("verdict"),
            "reasons": outcome.get("reasons"),
            "checks": outcome.get("checks"),
            "cleanup": outcome.get("cleanup", {}).get("verdict"),
            "elapsed_s": outcome.get("elapsed_s"),
        },
        ensure_ascii=False,
        indent=2,
    ))
    sys.exit(0 if outcome.get("verdict") == "PASS" else 1)
