"""F701 E0-ARM-HARNESS · 用例运行器（起臂 → 调既有探针 → 精确清理）。

用法（示例）：
    python run_case.py --arm baseline --metric M1 --run-dir <dir> --samples 2
    python run_case.py --arm fixed    --metric M3 --run-dir <dir> --n-sweep 1
    python run_case.py --arm baseline --metric M4 --run-dir <dir> --allow-kill \
        --coordination-anchor <anchor.md>

关键纪律：
  - **同一套探针**（``metrics/probe_m*.py``，只读引用，不修改）经 ``probe.main(argv)`` 调用。
  - **代码级墙**：整案 ≤110s（threading.Timer）；单步 30s / stall 30s（下传探针）。
    超 110s → 清理后写 ``OVERRUN_REQUEST.json`` 并 ``exit(3)``（**不降 N**）。
  - **退出码 = 探针退出码**（0 才 PASS）。
  - 阈值：默认写 harness 本地 ``threshold_manifest.harness.json`` + ``baseline_reference.harness.json``
    （**plumbing-only**，非 prereg 派生；见 README「已知偏置」）。可用 ``--manifest`` / ``--baseline-json`` 覆盖。
  - M4 基线：``--allow-kill`` 时注入对象 = **记录的 opencode serve PID**（唯一 executor）。
    探针按"端口 owner"解析注入对象；基线臂端口 owner 是适配器进程，故 harness 以
    ``harness_shim.json`` 记录该映射（仅 ``probe_m4.resolve_target`` 单点替换），其余观测全部原样。
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import os
import sys
import threading
import time
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
METRICS_DIR = os.path.join(os.path.dirname(HERE), "metrics")
sys.path.insert(0, HERE)
sys.path.insert(0, METRICS_DIR)

import arm_env  # noqa: E402

METRIC_MODULES = {
    "M1": "probe_m1",
    "M2": "probe_m2",
    "M2LOOP": "probe_m2_loop",
    "M3": "probe_m3",
    "M4": "probe_m4",
    "SEM": "sem_collect",
    "AEP": "probe_aep",
}
MODEL_POLICY_ALLOWED = ("deepseek-flash", "deepseek/deepseek-flash")
WHOLE_WALL_S = 110.0
STEP_WALL_S = 30.0
STALL_S = 30.0
PROBE_WALL_S = 108.0


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)


def _harness_manifest(n_sweep: list[int]) -> dict[str, Any]:
    return {
        "manifest_id": "f701_arm_harness_plumbing@0",
        "kind": "harness_plumbing_only",
        "note": (
            "仅用于 ARM/HARNESS 自测：证明探针能在基线与处理臂上端到端跑通并产出可判读数。"
            "本文件阈值**不是** prereg 派生的正式 threshold_manifest；正式判定须用独立 "
            "threshold_manifest（prereg.threshold_source_plan）。"
        ),
        "m1_ratio": 1.0,
        "m2_ratio": 0.001,
        "queue_bound": 1000,
        "mem_threshold": {str(n): 1024.0 for n in n_sweep if n > 0},
    }


def _harness_baseline_reference(n_sweep: list[int]) -> dict[str, Any]:
    return {
        "kind": "harness_reference_scale",
        "note": "plumbing-only reference scale（非实测基线；不用于结论性判定）",
        "p50_ms": 5000,
        "throughput_eps": 1.0,
        "affected_ratio": 1.0,
        "mem_mb_per_session": {str(n): 1024.0 for n in n_sweep if n > 0},
    }


class OverrunGuard:
    """110s 代码级墙：超时不降 N，写 OVERRUN_REQUEST 后 exit(3)；118s 兜底 exit(97)。"""

    def __init__(self, run_dir: str, state_box: dict[str, Any], stop_fn) -> None:
        self.run_dir = run_dir
        self.state_box = state_box
        self.stop_fn = stop_fn
        self.started = time.monotonic()
        self._lock = threading.Lock()
        self._fired = False
        self._timer = threading.Timer(WHOLE_WALL_S, self._fire)
        self._timer.daemon = True
        self._hard = threading.Timer(WHOLE_WALL_S + 8.0, lambda: os._exit(97))
        self._hard.daemon = True

    def start(self) -> None:
        self._timer.start()
        self._hard.start()

    def cancel(self) -> None:
        self._timer.cancel()
        self._hard.cancel()

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def _fire(self) -> None:
        with self._lock:
            if self._fired:
                return
            self._fired = True
        elapsed = self.elapsed()
        payload = {
            "type": "OVERRUN_REQUEST",
            "target": f"{self.state_box.get('arm')}/{self.state_box.get('metric')}",
            "measured_s": round(elapsed, 3),
            "limit_s": WHOLE_WALL_S,
            "reason": "case_wall_exceeded: 不降低 N（保持 N=100 负载设计），请求单轮超墙授权",
            "cleanup_plan": "按记录的 PID 精确终止本实例；端口释放断言；保留 partial 证据",
            "partial_evidence_dir": self.run_dir,
        }
        try:
            self.stop_fn()
        except Exception:  # noqa: BLE001
            pass
        try:
            _write_json(os.path.join(self.run_dir, "OVERRUN_REQUEST.json"), payload)
        except Exception:  # noqa: BLE001
            pass
        try:
            sys.stderr.write("OVERRUN_REQUEST " + json.dumps(payload, ensure_ascii=False) + "\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass
        os._exit(3)


def _parse_n_sweep(raw: str) -> list[int]:
    return sorted({int(x) for x in str(raw).split(",") if str(x).strip() != ""})


def _progress(note: str, **extra: Any) -> None:
    """F40 heartbeat：把 PROGRESS 行写入 TEST_WALL_PROGRESS_FILE（防启动/清理期误判 STALL）。"""
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    payload = {"runner": note, "t_ms": int(time.time() * 1000)}
    payload.update(extra)
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
    except OSError:
        pass


def _dump_events(run_dir: str, state: dict[str, Any] | None, *, arm: str,
                 provider: str, metric: str, case_id: str) -> dict[str, Any]:
    """把本臂事件导出为 events_dump.json（data_head 截断 200 字符）。

    基线 = mirror ``arm.db``；处理臂 = gateway ``treatment.db``（同一 event 表形状）。
    """
    import sqlite3

    db_path = (state or {}).get("db") or ""
    payload: dict[str, Any] = {
        "arm": arm,
        "provider": provider,
        "metric": metric,
        "case_id": case_id,
        "db": db_path,
        "cases": [],
        "counts_by_type": {},
        "events_total": 0,
    }
    if not db_path or not os.path.exists(db_path):
        payload["error"] = "db_missing"
        _write_json(os.path.join(run_dir, "events_dump.json"), payload)
        return payload

    rows: list[tuple] = []
    try:
        conn = sqlite3.connect(db_path, timeout=5.0)
        try:
            rows = list(conn.execute(
                "SELECT event_id, aggregate_id, seq, type, data, appended_at_ms "
                "FROM event ORDER BY aggregate_id, seq"
            ))
        finally:
            conn.close()
    except sqlite3.Error as exc:
        payload["error"] = f"{type(exc).__name__}: {exc}"
        _write_json(os.path.join(run_dir, "events_dump.json"), payload)
        return payload

    groups: dict[str, list[dict[str, Any]]] = {}
    counts: dict[str, int] = {}
    for event_id, aggregate_id, seq, type_, data, appended_at_ms in rows:
        aggregate = str(aggregate_id)
        text = data if isinstance(data, str) else str(data)
        groups.setdefault(aggregate, []).append({
            "event_id": str(event_id),
            "aggregate_id": aggregate,
            "seq": int(seq),
            "type": str(type_),
            "data_head": text[:200],
            "appended_at_ms": int(appended_at_ms),
        })
        counts[str(type_)] = counts.get(str(type_), 0) + 1
    payload["cases"] = [
        {"case_id": case_id, "session_id": aggregate, "events": events}
        for aggregate, events in groups.items()
    ]
    payload["counts_by_type"] = dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
    payload["events_total"] = len(rows)
    payload["sessions_total"] = len(groups)
    _write_json(os.path.join(run_dir, "events_dump.json"), payload)
    return payload


def _port_owner_pids(port: int) -> list[int]:
    try:
        import psutil  # type: ignore
        owners: set[int] = set()
        for conn in psutil.net_connections(kind="tcp"):
            if conn.laddr and int(conn.laddr.port) == int(port) and conn.pid:
                owners.add(int(conn.pid))
        return sorted(owners)
    except Exception:  # noqa: BLE001
        return []


SHARED_PORTS = {"shared_kernel_4096": 4096, "bridge_8770": 8770, "cherry_23333": 23333}


def _shared_pid_map() -> dict[str, list[int]]:
    return {name: _port_owner_pids(port) for name, port in SHARED_PORTS.items()}


def _get_json(url: str) -> dict[str, Any]:
    import urllib.request

    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=8.0) as resp:
        return json.loads(resp.read().decode("utf-8") or "{}")


def _write_coordination_anchor(
    path: str,
    state: dict[str, Any],
    *,
    shard_pid: int,
    opencode_pid: int | None,
    shared: dict[str, list[int]],
    checks: dict[str, Any],
) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    lines = [
        "# F701 E0-M4 coordination anchor (baseline arm)",
        "",
        f"- generated_at: {time.strftime('%Y-%m-%dT%H:%M:%S%z')}",
        f"- offset: {state.get('offset')}",
        f"- adapter_base_url: {state.get('base_url')} (pid={state.get('adapter_pid')})",
        f"- opencode_executor_pid: {opencode_pid}",
        f"- fake_provider_pid: {state.get('fake_pid')}",
        f"- ports: {json.dumps(state.get('ports'), ensure_ascii=False)}",
        f"- pool.shards[0].pid: {shard_pid}",
        f"- shard_pid == opencode_pid: {checks.get('shard_pid_eq_opencode_pid')}",
        f"- target_not_in_shared_ports: {checks.get('target_not_in_shared')}",
        f"- shared_port_owners: {json.dumps(shared, ensure_ascii=False)}",
        "",
        "**声明**：仅注入本实例唯一 executor（opencode_pid 如上）；",
        "不触碰共享核 4096 / 桥 8770 / Cherry 23333；只按记录的 PID 精确终止，不按进程名。",
        "依据：AGENTS §4.15 / metrics_contract@0 §二 M4 / execution_contract@0 §4。",
        "",
    ]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def _install_fast_process_table_shim() -> dict[str, Any] | None:
    """把 probe_lib.process_table 换成「一次性快照 + ctypes 每样本刷新」。

    背景（实测）：本机 ~297 进程时 ``psutil.process_iter([... cmdline ...]) + memory_info()``
    单次 **≈5.5s**；M3 每样本调用一次 → 40 样本必超探针 30s 步墙（器械假 TIMEOUT）。
    ctypes 版 ``CreateToolhelp32Snapshot + GetProcessMemoryInfo`` 单次 **≈0.03s**，读数同为
    WorkingSetSize。此 shim 只替换 **进程表读取实现**（os 观测层），不动探针判据。
    """
    if os.name != "nt":
        return None
    try:
        import probe_lib as lib
    except Exception:  # noqa: BLE001
        return None
    if getattr(lib, "_F701_FAST_TABLE", False):
        return None
    psu = lib._psutil_module()
    base: dict[int, dict[str, Any]] = {}
    if psu is not None:
        try:
            base = {int(pid): dict(row) for pid, row in lib.process_table().items()}
        except Exception:  # noqa: BLE001
            base = {}

    def fast_process_table() -> dict[int, dict[str, Any]]:
        live = lib._ctypes_process_table()
        out: dict[int, dict[str, Any]] = {}
        for pid, row in live.items():
            seed = base.get(int(pid))
            item = dict(seed) if seed else dict(row)
            item["pid"] = int(pid)
            item["ppid"] = int(row.get("ppid") or item.get("ppid") or 0)
            item["rss_bytes"] = lib._ctypes_rss_bytes(int(pid))
            if not item.get("cmdline"):
                item["cmdline"] = row.get("cmdline") or ""
            out[int(pid)] = item
        return out

    lib.process_table = fast_process_table  # type: ignore[assignment]
    lib._F701_FAST_TABLE = True  # type: ignore[attr-defined]
    return {
        "shim": "probe_lib.process_table",
        "reason": "measured psutil table ≈5.5s/sample @297 procs vs ctypes ≈0.03s; M3 40 samples "
                  "would false-TIMEOUT against the 30s step wall",
        "one_time_psutil_snapshot_rows": len(base),
        "equivalent_read": "WorkingSetSize (RSS)",
    }


def _install_m4_baseline_shim(probe_m4: Any, state: dict[str, Any]) -> dict[str, Any]:
    """把探针的「端口 owner」解析替换为记录的 opencode executor PID（单点 shim）。"""
    oc_pid = int(state["opencode_pid"])
    target = {
        "arm": "baseline",
        "injection_object": "unique_opencode_executor",
        "pid": oc_pid,
        "shard_id": None,
        "sessions_active": None,
        "port_owner_pids": [oc_pid],
        "rule": (
            "harness shim: baseline_adapter fronts exactly one opencode serve executor; "
            "injection PID = recorded opencode_pid (arm_env), not the adapter's port owner"
        ),
    }

    def resolve_target(client, arm, expected_port, shared_pids):  # noqa: ANN001
        if int(oc_pid) in {int(p) for p in (shared_pids or [])}:
            import probe_lib as lib
            raise lib.ObservationUnavailable(f"target pid={oc_pid} is shared kernel/bridge; forbidden")
        return dict(target)

    probe_m4.resolve_target = resolve_target
    return {
        "shim": "probe_m4.resolve_target",
        "reason": "baseline adapter is a canonical front-end; real executor = opencode serve pid",
        "opencode_pid": oc_pid,
        "adapter_pid": state.get("adapter_pid"),
        "scope": "M4 baseline injection target only; all observations unchanged",
    }


def _post_json(base_url: str, path: str, body: dict) -> tuple[int, dict[str, Any]]:
    import urllib.request

    req = urllib.request.Request(
        base_url + path, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw or "{}")
            except json.JSONDecodeError:
                parsed = {}
            return int(resp.status), parsed if isinstance(parsed, dict) else {}
    except Exception:  # noqa: BLE001
        return -1, {}


def _shard_sort_key(shard_id: str) -> tuple[int, Any]:
    try:
        return (0, int(str(shard_id).rsplit("-", 1)[1]))
    except Exception:  # noqa: BLE001
        return (1, str(shard_id))


def _session_id_for_shard(target: str, shard_ids: list[str]) -> str:
    """生成落在 target 分片的 session id（镜像 pool.place 的 blake2b 放置）。"""
    if len(shard_ids) <= 1:
        return "ses_" + os.urandom(12).hex()
    import hashlib

    for _ in range(200):
        sid = "ses_" + os.urandom(12).hex()
        digest = hashlib.blake2b(sid.encode("utf-8"), digest_size=8).hexdigest()
        if shard_ids[int(digest, 16) % len(shard_ids)] == target:
            return sid
    return "ses_" + os.urandom(12).hex()


def _create_sessions(base_url: str, count: int = 3) -> list[str]:
    """建 count 个 canonical 空闲会话（AEP drain / 观测前置）。"""
    created: list[str] = []
    for _ in range(max(1, int(count))):
        sid = "ses_" + os.urandom(12).hex()
        status, _body = _post_json(base_url, "/session", {
            "session_id": sid, "agent": "eureka",
            "model": {"provider": "probe", "model_id": "probe"},
        })
        if status in (200, 201):
            created.append(sid)
    return created


def _seed_sessions(base_url: str, seed_per_shard: int = 2,
                   count: int | None = None) -> list[dict[str, Any]]:
    """M4 前置：按 /healthz.pool.shards[] 轮转分配种子会话。

    - 显式 ``count``：**两臂等分母**（A0 = seed_per_shard × n_shards；baseline 单
      executor 取同一总数），按分片轮转均分，保证 ``total_sessions`` 两臂相等；
    - 缺省 ``count=None``：每 shard ``seed_per_shard`` 个（旧口径，向后兼容）。

    落点 id 以 pool.place 的同一 blake2b 放置预测生成；baseline 单 shard
    （opencode-executor）时全部映射到该 unique executor。
    """
    health = _get_json(base_url + "/healthz")
    pool = health.get("pool") if isinstance(health, dict) else {}
    shards = (pool or {}).get("shards") or []
    shard_ids = sorted({str(s.get("shard_id")) for s in shards if isinstance(s, dict)
                        and s.get("shard_id")}, key=_shard_sort_key)
    if not shard_ids:
        shard_ids = ["single"]
    total = (max(1, int(count)) if count is not None
             else max(1, int(seed_per_shard)) * len(shard_ids))
    records: list[dict[str, Any]] = []
    for index in range(total):
        target = shard_ids[index % len(shard_ids)]
        round_index = index // len(shard_ids)
        sid = _session_id_for_shard(target, shard_ids)
        status, body = _post_json(base_url, "/session", {
            "session_id": sid, "agent": "eureka",
            "model": {"provider": "probe", "model_id": "probe"},
        })
        if status not in (200, 201):
            continue
        _post_json(base_url, f"/session/{sid}/prompt", {
            "message_id": "msg_" + os.urandom(12).hex(),
            "text": f"[m4-seed r{round_index}] hold this session",
        })
        actual = str(body.get("executor_shard_id") or target)
        records.append({
            "session_id": sid,
            "shard_id": actual,
            "target_shard_id": target,
            "round": round_index,
        })
    return records


def _aep_scale_sweep(base_url: str, repeats: int = 2) -> dict[str, Any]:
    """AEP 夹具：显式发起 ≥2 次**被接受**的 scale（同向 / 幂等），保证可判。

    - 先读 ``min/max/n_target``；adaptive 必须有 headroom（n_target < max）才请求 max；
    - 每次请求都应是「被接受」（202，非 suppressed），幂等（from==to）同样计入事件；
    - 目标：``directional + idempotent >= 2`` 且 ``/healthz.counters.scale_events_total``
      与 ``/aep/scale-events`` 一致。
    """
    health = _get_json(base_url + "/healthz")
    pool = health.get("pool") if isinstance(health, dict) else {}
    minimum = (pool or {}).get("min_shards")
    maximum = (pool or {}).get("max_shards")
    n_before = (pool or {}).get("n_target")
    evidence: dict[str, Any] = {
        "min_shards": minimum,
        "max_shards": maximum,
        "n_target_before": n_before,
        "mode": (pool or {}).get("mode"),
    }
    if not isinstance(minimum, int) or not isinstance(maximum, int):
        return {"ok": False, "reason": "pool_bounds_unobservable", "evidence": evidence}
    target = int(maximum)
    headroom = target - (int(n_before) if isinstance(n_before, int) else target)
    evidence["headroom"] = int(headroom)
    if (pool or {}).get("mode") == "adaptive" and headroom <= 0:
        evidence["headroom_note"] = (
            "前置夹具已把 adaptive 扩到 max（起始 headroom 由 trigger_scale 证据给出）；"
            "sweep 只做同向 / 幂等请求")

    requests: list[dict[str, Any]] = []
    for index in range(max(2, int(repeats))):
        status, body = _post_json(base_url, "/aep/shards/scale",
                                  {"n": target, "reason": f"e2b-aep-scale-sweep-{index}"})
        requests.append({
            "index": index,
            "n_target": target,
            "http_status": status,
            "suppressed": bool((body or {}).get("suppressed")),
            "n_current": (body or {}).get("n_current"),
            "reason": (body or {}).get("reason"),
        })

    events = _get_json(base_url + "/aep/scale-events")
    rows = events if isinstance(events, list) else (
        (events.get("events") if isinstance(events, dict) else []) or [])
    directional = sum(1 for row in rows if isinstance(row, dict)
                      and int(row.get("from_n") or 0) != int(row.get("to_n") or 0))
    idempotent = sum(1 for row in rows if isinstance(row, dict)
                     and int(row.get("from_n") or 0) == int(row.get("to_n") or 0))
    after = _get_json(base_url + "/healthz")
    counters = (after.get("counters") or {}) if isinstance(after, dict) else {}
    scale_total = counters.get("scale_events_total") if isinstance(counters, dict) else None
    accepted = sum(1 for row in requests
                   if row["http_status"] in (200, 202) and not row["suppressed"])
    evidence.update({
        "requests": requests,
        "requests_accepted": int(accepted),
        "stream_events": len(rows),
        "directional_events": int(directional),
        "idempotent_events": int(idempotent),
        "scale_events_total": scale_total,
        "counter_matches_stream": isinstance(scale_total, int) and int(scale_total) == len(rows),
    })
    ok = (accepted >= 2 and directional + idempotent >= 2
          and evidence["counter_matches_stream"])
    reason = "" if ok else (
        f"scale_sweep_insufficient accepted={accepted} "
        f"directional+idempotent={directional + idempotent} "
        f"counter_matches_stream={evidence['counter_matches_stream']}")
    return {"ok": bool(ok), "reason": reason, "evidence": evidence}


def _resolve_provider_model(state: dict[str, Any], provider: str) -> str:
    """本 case 实际模型 id（模型纪律取证）。"""
    if provider != "real":
        return "f701-fake/fake-1" if state.get("kind") == "baseline" else "legacy-loop"
    if state.get("kind") == "baseline":
        return str(state.get("model") or "")
    try:
        health = _get_json(state["base_url"] + "/healthz")
        shards = ((health.get("pool") or {}).get("shards") or [])
        for shard in shards:
            port = shard.get("port") if isinstance(shard, dict) else None
            if not port:
                continue
            try:
                shard_health = _get_json(f"http://127.0.0.1:{int(port)}/healthz")
            except Exception:  # noqa: BLE001
                continue
            model = shard_health.get("model") if isinstance(shard_health, dict) else {}
            if isinstance(model, dict) and model.get("model"):
                return str(model["model"])
        model = health.get("model") if isinstance(health, dict) else {}
        return str(model.get("model") or "") if isinstance(model, dict) else ""
    except Exception:  # noqa: BLE001
        return ""


def _augment_case_timing(path: str, started_ms: int, finished_ms: int) -> None:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        if not isinstance(payload, dict):
            return
        payload["harness_timing"] = {"started_ms": int(started_ms),
                                     "finished_ms": int(finished_ms)}
        _write_json(path, payload)
    except Exception:  # noqa: BLE001
        pass


_AEP_THRESHOLD_KEYS = ("thrash_max", "scale_thrash_max")


def _manifest_has_aep_thresholds(path: str) -> bool:
    """manifest 是否含 AEP 判据阈值（probe_aep 读 thrash_max；扁平或嵌套二选一）。"""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    for key in _AEP_THRESHOLD_KEYS:
        value = data.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return True
    section = data.get("aep_scale_events")
    if isinstance(section, dict):
        value = section.get("thrash_max")
        if isinstance(value, int) and not isinstance(value, bool):
            return True
    return False


def _resolve_aep_manifest(run_dir: str) -> str:
    """AEP manifest 解析：**secondary 优先**，flat 次之（仅当含 thrash_max）。

    搜索面（由近及远，同一层先 secondary 后 flat）：
    1. ``<run_dir>/threshold_manifest.{secondary_aep,flat}.json``
    2. 每个祖先目录的 ``threshold_manifest.{secondary_aep,flat}.json``
    3. 每个祖先目录下的 ``obs/threshold_manifest.{secondary_aep,flat}.json``

    返回第一个**含 AEP 阈值**（thrash_max）的路径；找不到返回 ``""``（调用方回落
    harness plumbing manifest，并如实记入 ``aep_manifest_used.json``）。
    """
    run_abs = os.path.abspath(run_dir)
    names = ("threshold_manifest.secondary_aep.json", "threshold_manifest.flat.json")
    candidates: list[str] = [os.path.join(run_abs, name) for name in names]
    node = run_abs
    while True:
        parent = os.path.dirname(node)
        if parent == node:
            break
        for name in names:
            candidates.append(os.path.join(parent, name))
            candidates.append(os.path.join(parent, "obs", name))
        node = parent
    for path in candidates:
        if os.path.isfile(path) and _manifest_has_aep_thresholds(path):
            return path
    return ""


def _merge_aep_manifest(base_path: str, secondary_path: str, out_path: str) -> str:
    """把 secondary 的 AEP 阈值并入显式 manifest（如用户传 flat 但缺 thrash_max）。

    只补 AEP 判据所需键（不改既有键、不改判据语义），产物写 ``out_path``。
    任何读写异常都退回原 ``base_path``（如实降级，不伪造）。
    """
    try:
        with open(base_path, "r", encoding="utf-8") as fh:
            base = json.load(fh)
        with open(secondary_path, "r", encoding="utf-8") as fh:
            secondary = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return base_path
    if not isinstance(base, dict) or not isinstance(secondary, dict):
        return base_path
    for key in ("thrash_max", "scale_thrash_max", "scale_events_max"):
        if key not in base and isinstance(secondary.get(key), int):
            base[key] = secondary[key]
    sec_block = secondary.get("aep_scale_events")
    if isinstance(sec_block, dict):
        merged_block = base.get("aep_scale_events")
        if not isinstance(merged_block, dict):
            merged_block = {}
            base["aep_scale_events"] = merged_block
        for key, value in sec_block.items():
            merged_block.setdefault(key, value)
    _write_json(out_path, base)
    return out_path


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="F701 E0 arm case runner")
    parser.add_argument("--arm", required=True, choices=("baseline", "fixed", "adaptive"))
    parser.add_argument("--metric", required=True,
                        choices=("M1", "M2", "M2LOOP", "M3", "M4", "SEM", "AEP"))
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--w-ms", type=int, default=200)
    parser.add_argument("--n-sweep", default="1,10,50,100")
    parser.add_argument("--steady-ms", type=int, default=5000)
    # 2026-11-10 E0b closed-loop 压载（M2LOOP）透传参数；其它 metric 忽略。
    parser.add_argument("--n", type=int, default=100, help="M2LOOP closed-loop worker 数（不得降）")
    parser.add_argument("--warmup-ms", type=int, default=1000)
    parser.add_argument("--drain-ms", type=int, default=3000)
    parser.add_argument("--max-api-calls", type=int, default=0)
    parser.add_argument("--min-window-share", type=float, default=0.07)
    parser.add_argument("--poll-ms", type=int, default=0)
    parser.add_argument("--offset", type=int, default=None)
    parser.add_argument("--manifest", default="")
    parser.add_argument("--baseline-json", default="")
    parser.add_argument("--allow-kill", action="store_true")
    parser.add_argument("--allow-mutations", action="store_true",
                        help="AEP：允许 drain / scale / acquire 变更类端点")
    parser.add_argument("--coordination-anchor", default="")
    parser.add_argument("--n-shards", default="auto",
                        help="shard capacity: auto = max(2, ceil(N/16)+1) capped at 16; or an explicit int")
    # 2026-11-10 E0c：M4 种子按 shard 轮转分配（每分片 seed_per_shard 个）。
    parser.add_argument("--seed-per-shard", type=int, default=2)
    # 2026-11-10 E0c：AEP 透传参数（--allow-mutations 与 M4 kill 共用）。
    parser.add_argument("--aep-check", default="all")
    parser.add_argument("--cooldown-ms", type=int, default=30000)
    parser.add_argument("--memory-pressure-injected", action="store_true")
    parser.add_argument("--split-brain-injected", action="store_true")
    parser.add_argument("--aep-sessions", type=int, default=3)
    # 2026-11-10 E0c-AEP 夹具：默认开启（仅 AEP + --allow-mutations 生效）。
    parser.add_argument("--aep-fixtures", action="store_true",
                        help="AEP 夹具（默认行为即开启；显式写出同义）")
    parser.add_argument("--no-aep-fixtures", action="store_true",
                        help="AEP：关闭夹具注入（scale / oom / split-brain 证据不产出）")
    # 2026-11-10 E0-REAL-ARM：基线臂 provider 选择（默认 fake，向后兼容）；
    # 处理臂无模型（provider 参数对其无语义影响）。
    parser.add_argument("--provider", choices=("fake", "real"), default="fake")
    parser.add_argument("--baseline-kind", choices=("dev", "clean"), default="dev")
    parser.add_argument("--sem-prompts", nargs="*", default=None,
                        help="SEM：覆盖默认 prompt 集（real 冒烟可只给 1 条）")
    parser.add_argument("--case-id", default="")
    args = parser.parse_args(argv)

    run_dir = os.path.abspath(args.run_dir)
    os.makedirs(run_dir, exist_ok=True)
    metric = args.metric.upper()
    offset = args.offset if args.offset is not None else (49 if args.arm == "baseline" else 50)
    # Shard capacity provisioning (E2b-SCALE): capacity must cover N, otherwise
    # fixed pools fail with EUREKA_SHARD_DOWN (lease slots = n_shards * target).
    _aep_target = 16
    if str(args.n_shards).strip().lower() == "auto":
        _need = int(math.ceil(max(1, int(args.n)) / _aep_target)) + 1
        _resolved = max(2, min(16, _need))
        _mode = "auto"
    else:
        _resolved = max(1, min(16, int(args.n_shards)))
        _mode = "explicit"
    args.n_shards = _resolved
    args.shard_capacity = {"mode": _mode, "n": int(args.n), "n_shards": _resolved,
                           "target_sessions_per_shard": _aep_target,
                           "capacity": _resolved * _aep_target,
                           "covers_n": _resolved * _aep_target >= int(args.n)}
    _write_json(os.path.join(run_dir, "shard_capacity.json"), args.shard_capacity)
    n_sweep = _parse_n_sweep(args.n_sweep)
    out_path = os.path.join(run_dir, f"{metric}.{args.arm}.json")
    case_meta_path = os.path.join(run_dir, "case_meta.json")

    if metric == "AEP" and args.arm == "baseline":
        blocked = {
            "metric": "AEP", "arm": "baseline", "status": "BLOCKED",
            "reason": "aep_not_available_on_baseline: AEP 管理面只在 A0 处理臂存在",
            "value": None, "unit": "invariant", "samples_n": 0,
            "judgement": "undecidable", "evidence": {}, "selfcheck": [], "wall": {},
        }
        _write_json(out_path, blocked)
        _write_json(case_meta_path, {
            "arm": "baseline", "metric": "AEP", "provider": args.provider,
            "provider_model": "", "status": "BLOCKED",
            "reason": blocked["reason"],
        })
        return 2

    harness_path = os.path.join(run_dir, "threshold_manifest.harness.json")
    baseline_path = args.baseline_json or os.path.join(run_dir, "baseline_reference.harness.json")
    if not args.manifest:
        _write_json(harness_path, _harness_manifest(n_sweep))
    if not args.baseline_json:
        _write_json(baseline_path, _harness_baseline_reference(n_sweep))

    # AEP：必须把含 thrash_max 的 manifest 透传给 probe_aep（probe 无 --thrash-max 参数）。
    # 显式 --manifest 优先；否则按「secondary 优先 → flat 次之」自动解析（判据不变）。
    manifest_path = args.manifest
    manifest_source = "explicit" if args.manifest else "harness_default"
    if not manifest_path and metric == "AEP":
        manifest_path = _resolve_aep_manifest(run_dir)
        if manifest_path:
            manifest_source = "auto_secondary_preferred"
    if (metric == "AEP" and manifest_path
            and not _manifest_has_aep_thresholds(manifest_path)):
        secondary = _resolve_aep_manifest(run_dir)
        if secondary:
            manifest_path = _merge_aep_manifest(
                manifest_path, secondary,
                os.path.join(run_dir, "threshold_manifest.aep_merged.json"))
            manifest_source = "explicit_merged_with_secondary"
    if not manifest_path:
        manifest_path = harness_path
    if metric == "AEP":
        _write_json(os.path.join(run_dir, "aep_manifest_used.json"), {
            "manifest": os.path.abspath(manifest_path),
            "source": manifest_source,
            "has_thrash_max": _manifest_has_aep_thresholds(manifest_path),
            "run_dir": run_dir,
            "note": "probe_aep.check_scale_events 读 manifest_value(manifest,'thrash_max',"
                    "'scale_thrash_max')；secondary 优先以保证可判",
        })
        _progress("aep_manifest_resolved", source=manifest_source,
                  manifest=os.path.abspath(manifest_path),
                  has_thrash_max=_manifest_has_aep_thresholds(manifest_path))

    state_box: dict[str, Any] = {"arm": args.arm, "metric": metric, "run_dir": run_dir}
    stop_lock = threading.Lock()
    stopped = {"done": False}
    cleanup_box: dict[str, Any] = {}

    def do_stop() -> dict[str, Any]:
        with stop_lock:
            if stopped["done"]:
                return cleanup_box
            stopped["done"] = True
            cleanup_box.update(arm_env.stop(state_box.get("state")))
            return cleanup_box

    guard = OverrunGuard(run_dir, state_box, do_stop)
    guard.start()
    exit_code = 4
    case_started_ms = int(time.time() * 1000)
    try:
        started = time.monotonic()
        _progress("start_arm", metric=metric, arm=args.arm)
        if args.arm == "baseline":
            if getattr(args, "baseline_kind", "dev") == "clean":
                import arm_env_clean as _clean
                state = _clean.start_clean_baseline(run_dir, offset=offset, provider=args.provider)
            elif args.provider == "real":
                import arm_env_real
                state = arm_env_real.start_baseline_real(run_dir, offset=offset)
            else:
                # M1 需要 ~1s 的可中断响应；M2/M3 用 ~10ms 响应以解阻 N=100 超墙。
                chunks, delay = (15, 60) if metric == "M1" else (2, 5)
                state = arm_env.start_baseline(run_dir, offset=offset,
                                               fake_chunks=chunks, fake_chunk_delay_ms=delay)
        else:
            # E0b：处理臂按 provider 决定是否启用模型执行面（A1）。
            # real：从 auth.json 只读注入 env（不落盘）；fake：显式关闭模型面（纯控制面口径）。
            _prev_runner = os.environ.get("EUREKA_MODEL_RUNNER")
            _prev_key = os.environ.get("DEEPSEEK_API_KEY")
            try:
                if args.provider == "real":
                    import arm_env_real as _ar
                    _key = _ar.read_deepseek_key()
                    if not _key:
                        raise RuntimeError("deepseek_api_key_missing_in_auth_json")
                    os.environ["DEEPSEEK_API_KEY"] = _key
                    os.environ["EUREKA_MODEL_RUNNER"] = "active"
                else:
                    os.environ["EUREKA_MODEL_RUNNER"] = "off"
                state = arm_env.start_treatment(run_dir, offset=offset,
                                                mode=args.arm, n_shards=args.n_shards)
            finally:
                if _prev_runner is None:
                    os.environ.pop("EUREKA_MODEL_RUNNER", None)
                else:
                    os.environ["EUREKA_MODEL_RUNNER"] = _prev_runner
                if _prev_key is None:
                    os.environ.pop("DEEPSEEK_API_KEY", None)
                else:
                    os.environ["DEEPSEEK_API_KEY"] = _prev_key
        state_box["state"] = state
        _progress("arm_started", metric=metric, arm=args.arm)
        _write_json(os.path.join(run_dir, "arm_state.json"), {
            **arm_env.sanitized_state(state), "start_elapsed_s": round(time.monotonic() - started, 3),
        })

        provider_model = _resolve_provider_model(state, args.provider)
        case_meta: dict[str, Any] = {
            "arm": args.arm,
            "metric": metric,
            "provider": args.provider,
            "provider_model": provider_model,
            "shard_capacity": args.shard_capacity,
            "status": "RUNNING",
            "reason": "",
            "started_ms": case_started_ms,
        }
        _write_json(case_meta_path, case_meta)
        if args.provider == "real" and provider_model not in MODEL_POLICY_ALLOWED:
            blocked = {
                "metric": metric, "arm": args.arm, "status": "BLOCKED",
                "reason": f"model_policy_violation: provider_model={provider_model!r} "
                          f"(allowed={list(MODEL_POLICY_ALLOWED)})",
                "provider_model": provider_model,
                "value": None, "unit": "model", "samples_n": 0,
                "judgement": "undecidable", "evidence": {"provider_model": provider_model},
                "selfcheck": [], "wall": {},
            }
            _write_json(out_path, blocked)
            case_meta.update({"status": "BLOCKED", "reason": blocked["reason"],
                              "finished_ms": int(time.time() * 1000)})
            _write_json(case_meta_path, case_meta)
            exit_code = 2
            return 2

        aep_sessions: list[str] = []
        if metric == "AEP":
            aep_sessions = _create_sessions(state["base_url"], count=args.aep_sessions)
            _write_json(os.path.join(run_dir, "aep_sessions.json"),
                        {"session_ids": aep_sessions, "requested": args.aep_sessions})
            _progress("aep_seeded", sessions=len(aep_sessions))

        # 2026-11-10 E0c-AEP 夹具：把 AEP-3 / aep_scale_events / aep_oom / aep_split_brain
        # 从「不可观测」变为「可机判」。顺序固定，全部在 probe 之前；总预算 ≤25s。
        aep_fixture_flags: list[str] = []
        if metric == "AEP" and args.allow_mutations and not args.no_aep_fixtures:
            import aep_fixtures  # 同目录 arms/，经 sys.path[0] 可导入

            fixture_started = time.monotonic()
            gateway_url = (state.get("gateway_url")
                           or f"http://127.0.0.1:{state['ports']['gateway']}")
            _progress("aep_fixtures_start", gateway_url=gateway_url)

            try:
                split = aep_fixtures.inject_split_brain(
                    gateway_url, state.get("write_token") or "")
            except Exception as exc:  # noqa: BLE001 - 夹具不得打断 run_case
                split = {"ok": False, "reason": f"{type(exc).__name__}: {exc}", "evidence": {}}
            _write_json(os.path.join(run_dir, "aep_split_brain.json"), split)
            if split.get("ok") is True:
                aep_fixture_flags.append("--split-brain-injected")

            try:
                scale = aep_fixtures.trigger_scale(state["base_url"])
            except Exception as exc:  # noqa: BLE001
                scale = {"ok": False, "reason": f"{type(exc).__name__}: {exc}", "evidence": {}}
            _write_json(os.path.join(run_dir, "aep_scale_events.json"), scale)

            try:
                oom = aep_fixtures.inject_memory_pressure(state["base_url"])
            except Exception as exc:  # noqa: BLE001
                oom = {"ok": False, "reason": f"{type(exc).__name__}: {exc}", "evidence": {}}
            _write_json(os.path.join(run_dir, "aep_oom.json"), oom)
            oom_reason = str(oom.get("reason") or "")
            if oom.get("ok") is True:
                aep_fixture_flags.append("--memory-pressure-injected")

            # 显式 ≥2 次被接受的 scale（同向 / 幂等）：保证 directional+idempotent ≥2
            # 且 healthz.counters.scale_events_total 与 /aep/scale-events 一致。
            try:
                sweep = _aep_scale_sweep(state["base_url"])
            except Exception as exc:  # noqa: BLE001
                sweep = {"ok": False, "reason": f"{type(exc).__name__}: {exc}",
                         "evidence": {}}
            _write_json(os.path.join(run_dir, "aep_scale_sweep.json"), sweep)

            _progress("aep_fixtures", split_ok=bool(split.get("ok")),
                      scale_ok=bool(scale.get("ok")), oom_ok=bool(oom.get("ok")),
                      sweep_ok=bool(sweep.get("ok")),
                      elapsed_s=round(time.monotonic() - fixture_started, 3))

            if oom_reason.startswith("resource_threshold_exceeded"):
                _write_json(os.path.join(run_dir, "RESOURCE_ABORT.json"), {
                    "type": "RESOURCE_ABORT",
                    "reason": oom_reason,
                    "evidence": oom.get("evidence"),
                    "fixture_elapsed_s": round(time.monotonic() - fixture_started, 3),
                    "cleanup_plan": "按记录的 PID 精确终止本实例；端口释放断言；保留 partial 证据",
                    "run_dir": run_dir,
                })
                _progress("aep_fixtures_resource_abort", reason=oom_reason)
                exit_code = 2
                return 2

        shared_args: list[str] = []
        if metric == "M4":
            # 崩溃注入需要活跃会话：先按 shard 轮转建种子会话（探针自身不建会话）。
            # 两臂等分母：A0 = seed_per_shard × n_shards；baseline 单 executor 取同一总数。
            seed_count = max(1, int(args.seed_per_shard)) * max(1, int(args.n_shards))
            seed_records = _seed_sessions(state["base_url"],
                                          seed_per_shard=args.seed_per_shard,
                                          count=seed_count)
            seeded = [row["session_id"] for row in seed_records]
            by_shard: dict[str, list[str]] = {}
            for row in seed_records:
                by_shard.setdefault(str(row.get("shard_id")), []).append(row["session_id"])
            _write_json(os.path.join(run_dir, "m4_seed_sessions.json"), {
                "seed_per_shard": args.seed_per_shard,
                "seed_count": seed_count,
                "expected_total_sessions": seed_count,
                "observed_seeded": len(seeded),
                "sessions": seed_records,
                "session_ids": seeded,
                "by_shard": by_shard,
            })
            time.sleep(0.5)
            _progress("m4_seeded", sessions=len(seeded))

            shared = _shared_pid_map()
            flat_shared = sorted({pid for pids in shared.values() for pid in pids})
            shared_args = [x for pid in flat_shared for x in ("--shared-pid", str(pid))]
            checks: dict[str, Any] = {"shard_pid_eq_opencode_pid": None,
                                      "target_not_in_shared": None}
            shard_pid = -1
            oc_pid = int(state.get("opencode_pid") or -1)
            if args.arm == "baseline":
                health = _get_json(state["base_url"] + "/healthz")
                pool = health.get("pool") if isinstance(health, dict) else {}
                shards = (pool or {}).get("shards") or []
                shard_pid = int(shards[0]["pid"]) if shards else -1
                checks["shard_pid_eq_opencode_pid"] = (shard_pid == oc_pid)
                checks["target_not_in_shared"] = (oc_pid not in flat_shared)
            preflight = {
                "offset": offset,
                "arm": args.arm,
                "shards": shard_pid,
                "opencode_pid": oc_pid,
                "shared_pids": shared,
                "shared_ports": SHARED_PORTS,
                "checks": checks,
                "ok": (checks["shard_pid_eq_opencode_pid"] is not False
                       and checks["target_not_in_shared"] is not False),
            }
            _write_json(os.path.join(run_dir, "m4_preflight.json"), preflight)
            if preflight["ok"] and args.arm == "baseline" and args.coordination_anchor:
                _write_coordination_anchor(
                    args.coordination_anchor, state,
                    shard_pid=shard_pid, opencode_pid=oc_pid,
                    shared=shared, checks=checks,
                )
            if not preflight["ok"]:
                _progress("m4_preflight_blocked")
                exit_code = 2
                return 2

        shims: list[dict[str, Any]] = []
        fast = _install_fast_process_table_shim() if metric == "M3" else None
        if fast:
            shims.append(fast)
        probe_module = importlib.import_module(METRIC_MODULES[metric])
        if metric == "M4" and args.arm == "baseline":
            shims.append(_install_m4_baseline_shim(probe_module, state))
        if shims:
            _write_json(os.path.join(run_dir, "harness_shims.json"), shims)

        probe_argv = [
            "--arm", args.arm,
            "--metric", metric,
            "--base-url", state["base_url"],
            "--db", state["db"],
            "--offset", str(offset),
            "--samples", str(args.samples),
            "--w-ms", str(args.w_ms),
            "--n-sweep", args.n_sweep,
            "--manifest", manifest_path,
            "--baseline-json", baseline_path,
            "--json-out", out_path,
            "--step-timeout-s", str(STEP_WALL_S),
            "--stall-s", str(STALL_S),
            "--case-timeout-s", str(PROBE_WALL_S),
            "--whole-timeout-s", str(PROBE_WALL_S),
        ]
        if metric == "M2":
            probe_argv.extend(["--steady-ms", str(args.steady_ms)])
        if metric == "M2LOOP":
            probe_argv.extend([
                "--n", str(args.n),
                "--steady-ms", str(args.steady_ms),
                "--warmup-ms", str(args.warmup_ms),
                "--drain-ms", str(args.drain_ms),
                "--max-api-calls", str(args.max_api_calls),
                "--min-window-share", str(args.min_window_share),
            ])
            if int(getattr(args, "poll_ms", 0) or 0) > 0:
                probe_argv.extend(["--poll-ms", str(args.poll_ms)])
        if metric == "M4":
            if args.allow_kill:
                probe_argv.append("--allow-kill")
            if args.coordination_anchor:
                probe_argv.extend(["--coordination-anchor", args.coordination_anchor])
            probe_argv.extend(shared_args)
        if metric == "SEM":
            probe_argv.extend([
                "--provider", args.provider,
                "--provider-model", provider_model,
                "--dump-out", os.path.join(run_dir, "sem_dump.json"),
            ])
            if args.sem_prompts:
                probe_argv.append("--prompts")
                probe_argv.extend(list(args.sem_prompts))
        if metric == "AEP":
            probe_argv.extend(["--check", str(args.aep_check),
                               "--cooldown-ms", str(args.cooldown_ms)])
            if aep_sessions:
                probe_argv.extend(["--session-ids", *aep_sessions])
            if args.allow_mutations:
                probe_argv.append("--allow-mutations")
            # 用户显式给出的注入前置照旧透传；夹具结果只做「追加」。
            if args.memory_pressure_injected or "--memory-pressure-injected" in aep_fixture_flags:
                probe_argv.append("--memory-pressure-injected")
            if args.split_brain_injected or "--split-brain-injected" in aep_fixture_flags:
                probe_argv.append("--split-brain-injected")
            gateway_port = (state.get("ports") or {}).get("gateway")
            gateway_url = state.get("gateway_url") or (
                f"http://127.0.0.1:{gateway_port}" if gateway_port else "")
            if gateway_url:
                probe_argv.extend(["--gateway-url", str(gateway_url)])

        # AEP-3 并发 acquire 需要写 token（仅注入探针进程 env；不落盘，finally 恢复）。
        _prev_prok_token = os.environ.get("EUREKA_PROKARYON_WRITE_TOKEN")
        _prok_token_set = False
        if metric == "AEP" and state.get("write_token"):
            os.environ["EUREKA_PROKARYON_WRITE_TOKEN"] = str(state["write_token"])
            _prok_token_set = True

        _progress("probe_start", metric=metric, arm=args.arm)
        try:
            exit_code = int(probe_module.main(probe_argv))
        finally:
            if _prok_token_set:
                if _prev_prok_token is None:
                    os.environ.pop("EUREKA_PROKARYON_WRITE_TOKEN", None)
                else:
                    os.environ["EUREKA_PROKARYON_WRITE_TOKEN"] = _prev_prok_token
        _progress("probe_done", exit_code=exit_code)
        if metric in ("AEP", "SEM"):
            _augment_case_timing(out_path, case_started_ms, int(time.time() * 1000))
        return exit_code
    finally:
        elapsed = guard.elapsed()
        guard.cancel()
        cleanup = do_stop()
        cleanup["elapsed_s"] = round(elapsed, 3)
        cleanup["exit_code"] = exit_code
        provider_label = args.provider if args.arm == "baseline" else "none"
        cleanup["provider"] = provider_label
        try:
            _write_json(os.path.join(run_dir, "cleanup.json"), cleanup)
        except Exception:  # noqa: BLE001
            pass
        try:
            meta = {}
            if os.path.isfile(case_meta_path):
                with open(case_meta_path, "r", encoding="utf-8") as fh:
                    loaded = json.load(fh)
                    meta = loaded if isinstance(loaded, dict) else {}
            if meta.get("status") != "BLOCKED":
                meta["status"] = "PASS" if int(exit_code) == 0 else "NONZERO"
            meta["exit_code"] = int(exit_code)
            meta["finished_ms"] = int(time.time() * 1000)
            _write_json(case_meta_path, meta)
        except Exception:  # noqa: BLE001
            pass
        case_id = args.case_id or os.path.basename(run_dir)
        try:
            _dump_events(run_dir, state_box.get("state"), arm=args.arm,
                         provider=provider_label, metric=metric, case_id=case_id)
        except Exception as exc:  # noqa: BLE001
            try:
                _write_json(os.path.join(run_dir, "events_dump.json"), {
                    "arm": args.arm, "provider": provider_label, "metric": metric,
                    "case_id": case_id, "cases": [],
                    "error": f"{type(exc).__name__}: {exc}",
                })
            except Exception:  # noqa: BLE001
                pass
        if args.provider == "real":
            try:
                import arm_env_real
                key = arm_env_real.read_deepseek_key()
                report = arm_env_real.secret_disk_check(
                    os.path.abspath(run_dir), key)
                report["checked_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                _write_json(os.path.join(run_dir, "secret_check.json"), report)
            except Exception as exc:  # noqa: BLE001
                try:
                    _write_json(os.path.join(run_dir, "secret_check.json"), {
                        "ok": False, "error": f"{type(exc).__name__}: {exc}",
                    })
                except Exception:  # noqa: BLE001
                    pass


if __name__ == "__main__":
    raise SystemExit(main())
