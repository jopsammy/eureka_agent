"""E2-CLEAN-BASELINE 验证（可经 F40 唯一入口适配器运行）。

流程：起 pristine 基线臂（pristine opencode 1.19.0 + fake provider）
  → ``GET /session`` 200
  → 记录 ``binary_sha256`` / ``version``
  → 1 次短 prompt（fake）
  → 停臂（按 PID 精确清理）
  → stdout 输出**单行 JSON**（进度写 stderr，供 F40 heartbeat）。

三条硬断言：
  1. 二进制路径**不在** ``D:\\eureka_agent\\opencode`` 下（且 npm 硬链接全部在 dev 树外）；
  2. ``opencode --version == 1.19.0``；
  3. 隔离 root 内 ``auth.json`` 副本数 == 0。

代码级时间墙（§4.13 v46）：整案 hard deadline + 单步 deadline + stall 窗口 + 资源断言
+ ``finally`` 精确清理；超时不返回空值，输出 ``status=TIMEOUT`` 并以 exit 4（当前不可判定）退出。

退出码：0 = PASS；1 = FAIL（断言失败）；4 = TIMEOUT / 内部异常（不可判定）。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import arm_env_clean as clean  # noqa: E402

DEFAULT_WALL_S = 100.0
STEP_TIMEOUT_S = 20.0
STALL_S = 30.0
AVAIL_FLOOR_MB = 6144

_ACTIVE: dict = {"state": None, "cleanup": None, "done": False}
_LOCK = threading.Lock()


def progress(event: dict) -> None:
    line = "PROGRESS " + json.dumps(event, ensure_ascii=False)
    print(line, file=sys.stderr, flush=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


def emit(result: dict) -> None:
    out = result.get("_json_out")
    payload = {k: v for k, v in result.items() if not k.startswith("_")}
    print(json.dumps(payload, ensure_ascii=False), flush=True)
    if out:
        try:
            with open(out, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass


def http_json(method: str, url: str, body=None, timeout: float = STEP_TIMEOUT_S):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = int(resp.status)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace") if exc.fp else ""
        status = int(exc.code)
    try:
        return status, json.loads(raw or "null")
    except json.JSONDecodeError:
        return status, None


def available_mb() -> int | None:
    try:
        import psutil  # type: ignore
        return int(psutil.virtual_memory().available / (1024 * 1024))
    except Exception:  # noqa: BLE001
        return None


def cleanup_active() -> dict | None:
    with _LOCK:
        if _ACTIVE["done"]:
            return _ACTIVE["cleanup"]
        state = _ACTIVE["state"]
        _ACTIVE["done"] = True
    if state is not None:
        try:
            _ACTIVE["cleanup"] = clean.stop(state)
        except Exception as exc:  # noqa: BLE001
            _ACTIVE["cleanup"] = {"stopped": False, "error": f"{type(exc).__name__}: {exc}"}
    return _ACTIVE["cleanup"]


def install_watchdog(wall_s: float, base_result: dict) -> threading.Timer:
    def _fire() -> None:
        progress({"phase": "watchdog", "status": "TIMEOUT", "wall_s": wall_s})
        cleanup = cleanup_active()
        payload = dict(base_result)
        payload.update({
            "status": "TIMEOUT",
            "reason": f"case_wall_exceeded:{wall_s}s",
            "cleanup": cleanup,
            "wall_s": round(time.monotonic() - base_result.get("_start", time.monotonic()), 3),
            "asserts": base_result.get("asserts", {}),
        })
        payload.pop("_start", None)
        emit(payload)
        os._exit(4)

    timer = threading.Timer(wall_s, _fire)
    timer.daemon = True
    timer.start()
    return timer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="E2 pristine clean-baseline verify")
    parser.add_argument("--run-dir", default="")
    parser.add_argument("--offset", type=int, default=51)
    parser.add_argument("--provider", default="fake", choices=["fake", "real"])
    parser.add_argument("--case-wall-s", type=float, default=DEFAULT_WALL_S)
    parser.add_argument("--json-out", default="")
    parser.add_argument("--prompt-text", default="e2-clean-baseline-ok")
    args = parser.parse_args(argv)

    start = time.monotonic()
    run_dir = os.path.abspath(args.run_dir) if args.run_dir else os.path.join(
        os.path.dirname(HERE), "e2", "clean_baseline", "runs",
        time.strftime("%Y%m%dT%H%M%S", time.gmtime()) + f"_{os.getpid()}",
    )
    os.makedirs(run_dir, exist_ok=True)
    state_path = os.path.join(run_dir, "clean_arm_state.json")

    result: dict = {
        "case": "e2_clean_baseline",
        "baseline_kind": clean.BASELINE_KIND,
        "provider": args.provider,
        "run_dir": run_dir,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "status": "UNDECIDABLE",
        "reason": "",
        "asserts": {},
        "binary_sha256": None,
        "binary_version": None,
        "binary_size": None,
        "binary_mtime": None,
        "binary_path": None,
        "auth_json_copy_count": None,
        "session_list_status": None,
        "prompt_status": None,
        "real_api_calls": 0,
        "_json_out": args.json_out,
        "_start": start,
    }
    timer = install_watchdog(float(args.case_wall_s), result)
    try:
        # ---------------- preflight（不过门不注入）
        avail = available_mb()
        result["avail_mb"] = avail
        if avail is not None and avail < AVAIL_FLOOR_MB:
            result.update({"status": "BLOCKED", "reason": f"resource_avail_mb:{avail}<{AVAIL_FLOOR_MB}"})
            emit(result)
            return 4
        resolved = clean.resolve_pristine_exe()
        fingerprint = clean.binary_fingerprint(resolved["path"])
        version = clean.opencode_version(resolved["path"])
        provenance = clean.dev_tree_provenance()
        progress({"phase": "preflight", "binary_path": fingerprint["path"], "version": version,
                  "dev_tree_dirty_lines": provenance.get("dirty_lines")})
        result.update({
            "binary_path": fingerprint["path"],
            "binary_sha256": fingerprint["sha256"],
            "binary_size": fingerprint["size"],
            "binary_mtime": fingerprint["mtime"],
            "binary_version": version,
            "binary_resolution": resolved,
            "binary_under_dev_tree": fingerprint["under_dev_tree"],
            "dev_tree_dirty_lines": provenance.get("dirty_lines"),
            "dev_tree_head": provenance.get("head"),
            "dev_tree_provenance_is_provenance_only": True,
            "dev_tree_binaries_present": clean.dev_tree_binaries(),
        })

        # ---------------- 起臂
        state = clean.start_clean_baseline(
            run_dir, offset=int(args.offset), provider=args.provider,
            fake_chunks=2, fake_chunk_delay_ms=20,
        )
        with _LOCK:
            _ACTIVE["state"] = state
        try:
            with open(state_path, "w", encoding="utf-8") as fh:
                json.dump({k: v for k, v in state.items() if not k.startswith("_")},
                          fh, ensure_ascii=False, indent=2)
        except OSError:
            pass
        base_url = state["base_url"]
        result["arm_base_url"] = base_url
        result["arm_ports"] = state.get("ports")
        result["arm_pids"] = state.get("pids")
        progress({"phase": "arm_started", "base_url": base_url, "ports": state.get("ports")})

        # ---------------- GET /session
        list_status, list_body = http_json("GET", f"{base_url}/session")
        sessions = list_body.get("sessions") if isinstance(list_body, dict) else None
        result["session_list_status"] = list_status
        result["session_list_ok"] = bool(list_status == 200 and isinstance(sessions, list))
        progress({"phase": "session_list", "status": list_status,
                  "sessions": len(sessions) if isinstance(sessions, list) else None})

        # ---------------- 1 次短 prompt
        create_status, create_body = http_json("POST", f"{base_url}/session", {})
        sid = create_body.get("session_id") if isinstance(create_body, dict) else None
        result["session_create_status"] = create_status
        if create_status in (200, 201) and sid:
            prompt_status, prompt_body = http_json(
                "POST", f"{base_url}/session/{sid}/prompt", {"text": args.prompt_text},
            )
            result["prompt_status"] = prompt_status
            result["prompt_body"] = prompt_body
            # 等 idle（单步墙）
            idle_deadline = min(start + float(args.case_wall_s) - 8.0, time.monotonic() + STEP_TIMEOUT_S)
            last_state = None
            while time.monotonic() < idle_deadline:
                st_status, st_body = http_json("GET", f"{base_url}/session/{sid}/state")
                last_state = st_body.get("state") if isinstance(st_body, dict) else None
                if st_status == 200 and last_state in ("idle", "terminal"):
                    break
                time.sleep(0.2)
            result["session_final_state"] = last_state
            # 消息可见性有短暂滞后 → 在单步墙内重试（不无限等）
            msg_deadline = time.monotonic() + 8.0
            msg_status, msg_body = None, None
            while time.monotonic() < msg_deadline:
                msg_status, msg_body = http_json("GET", f"{base_url}/session/{sid}/message")
                messages = msg_body.get("messages") if isinstance(msg_body, dict) else None
                if isinstance(messages, list) and messages:
                    break
                time.sleep(0.2)
            messages = msg_body.get("messages") if isinstance(msg_body, dict) else None
            result["message_status"] = msg_status
            result["message_count"] = len(messages) if isinstance(messages, list) else 0
        else:
            result["message_count"] = 0
            result["session_final_state"] = None
    except Exception as exc:  # noqa: BLE001
        result["reason"] = f"exception:{type(exc).__name__}: {exc}"
        result["status"] = "UNDECIDABLE"
        result["cleanup"] = cleanup_active()
        result["wall_s"] = round(time.monotonic() - start, 3)
        emit(result)
        return 4
    finally:
        timer.cancel()

    # ---------------- 停臂
    cleanup = cleanup_active()
    result["cleanup"] = cleanup
    progress({"phase": "stopped", "cleanup": cleanup})

    # ---------------- 三条硬断言
    links = clean.hardlink_list(result["binary_path"] or "")
    result["binary_hardlinks"] = links
    auth = clean.auth_json_copies(run_dir)
    result["auth_json_copy_count"] = auth["auth_json_copy_count"]
    result["auth_json_files"] = auth["auth_json_files"]

    not_dev_tree = (
        result["binary_path"] is not None
        and not clean.is_under(result["binary_path"], clean.DEV_TREE)
        and bool(links.get("all_outside_dev_tree"))
    )
    version_ok = result["binary_version"] == clean.EXPECTED_VERSION
    auth_ok = result["auth_json_copy_count"] == 0
    result["asserts"] = {
        "a_binary_not_under_dev_tree": {"ok": not_dev_tree,
                                        "binary_path": result["binary_path"],
                                        "dev_tree": clean.DEV_TREE,
                                        "hardlinks_outside_dev_tree": links.get("all_outside_dev_tree")},
        "b_version_is_1_19_0": {"ok": version_ok, "actual": result["binary_version"],
                                "expected": clean.EXPECTED_VERSION},
        "c_isolated_root_auth_json_copies_zero": {"ok": auth_ok,
                                                  "count": result["auth_json_copy_count"]},
    }
    extras = {
        "d_session_list_200": result.get("session_list_ok") is True,
        "e_prompt_accepted": result.get("prompt_status") in (200, 201, 202, 204),
        "f_message_recorded": int(result.get("message_count") or 0) >= 1,
        "g_no_alive_pids": all(not row.get("alive") for row in (cleanup or {}).get("alive_after", [])),
        "h_ports_released": all(row.get("released") for row in (cleanup or {}).get("ports_released", {}).values()),
        "i_baseline_kind": result.get("baseline_kind") == clean.BASELINE_KIND,
    }
    result["extras"] = extras
    all_ok = all(v["ok"] for v in result["asserts"].values()) and all(extras.values())
    result["status"] = "PASS" if all_ok else "FAIL"
    result["reason"] = "" if all_ok else "assertion_failed"
    result["wall_s"] = round(time.monotonic() - start, 3)
    result.pop("_start", None)
    emit(result)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
