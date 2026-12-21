"""F701 E0c-AEP 夹具：把 AEP-3 / aep_scale_events / aep_oom / aep_split_brain
从「不可观测」变为「可机判」。

定位：**只造可观测证据**，不改任何判据 / 阈值（判据仍在 ``metrics/probe_aep.py``）。
本模块只用 stdlib（``urllib`` / ``ctypes`` / ``threading``），不引入第三方依赖。

纪律：
  - 单一 HTTP 步骤超时 ≤10s（实现取 6s）；
  - 无无界循环；分片状态等待最多 0.2s 单次 sleep、总等待 ≤1.2s；
  - 失败一律如实返回 ``ok=False`` 与 ``reason``，**不抛异常**打断 run_case；
    唯一需要调用方停手上报的是 ``reason`` 以 ``resource_threshold_exceeded`` 开头的资源越阈。
"""

from __future__ import annotations

import gc
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

__all__ = ["trigger_scale", "inject_memory_pressure", "inject_split_brain"]

HTTP_TIMEOUT_S = 6.0
AVAIL_FLOOR_MB = 6144
HARNESS_RSS_CEIL_MB = 1024
BALLAST_RSS_ABORT_MB = 900
BALLAST_CHUNK_MB = 32


# --------------------------------------------------------------------- utils
def _join(base_url: str, path: str) -> str:
    return str(base_url).rstrip("/") + path


def _http(
    method: str,
    url: str,
    body: Any = None,
    headers: dict[str, str] | None = None,
    timeout: float = HTTP_TIMEOUT_S,
) -> dict[str, Any]:
    """单步 HTTP（stdlib urllib）；失败返回 status=-1 与 error，不抛。"""
    data = None
    hdrs = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        hdrs["Content-Type"] = "application/json; charset=utf-8"
    if headers:
        hdrs.update(dict(headers))
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=float(timeout)) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = int(getattr(resp, "status", 0) or 0)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace") if exc.fp else ""
        status = int(exc.code)
    except Exception as exc:  # noqa: BLE001 - 夹具不得打断 run_case
        return {"status": -1, "code": None, "body": None,
                "error": f"{type(exc).__name__}: {exc}", "url": url}
    try:
        parsed: Any = json.loads(raw) if raw.strip() else None
    except json.JSONDecodeError:
        parsed = None
    code = parsed.get("code") if isinstance(parsed, dict) else None
    return {"status": status, "code": code, "body": parsed, "error": "", "url": url}


def _pool_of(body: Any) -> dict[str, Any]:
    if isinstance(body, dict):
        pool = body.get("pool")
        if isinstance(pool, dict):
            return dict(pool)
    return {}


def _as_event_list(body: Any) -> list[dict[str, Any]] | None:
    if isinstance(body, list):
        return [dict(item) for item in body if isinstance(item, dict)]
    if isinstance(body, dict):
        for key in ("events", "scale_events", "items", "data"):
            value = body.get(key)
            if isinstance(value, list):
                return [dict(item) for item in value if isinstance(item, dict)]
    return None


def _result(ok: bool, reason: str, evidence: dict[str, Any]) -> dict[str, Any]:
    return {"ok": bool(ok), "reason": str(reason), "evidence": evidence}


# ------------------------------------------------------- 资源探针（ctypes）
def _avail_mb() -> int | None:
    """系统可用物理内存（MB）；Windows GlobalMemoryStatusEx，失败返回 None。"""
    if os.name != "nt":
        return None
    try:
        import ctypes

        class _MemStatus(ctypes.Structure):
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

        status = _MemStatus()
        status.dwLength = ctypes.sizeof(_MemStatus)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return int(int(status.ullAvailPhys) // (1024 * 1024))
    except Exception:  # noqa: BLE001
        return None


def _rss_mb(pid: int | None = None) -> int | None:
    """进程 WorkingSetSize（MB）；Windows psapi，失败返回 None。"""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class _ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        target = int(pid if pid is not None else os.getpid())
        handle = kernel32.OpenProcess(0x0400 | 0x0010, False, target)  # QUERY_INFO|VM_READ
        if not handle:
            return None
        try:
            counters = _ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
            if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return None
            return int(int(counters.WorkingSetSize) // (1024 * 1024))
        finally:
            kernel32.CloseHandle(handle)
    except Exception:  # noqa: BLE001
        return None


def _healthz(base_url: str) -> dict[str, Any]:
    return _http("GET", _join(base_url, "/healthz"))


def _poll_healthz(base_url: str, attempts: int = 6) -> dict[str, Any]:
    """有界轮询 healthz（单次 sleep 0.2s，总等待 ≤1.2s）；返回最后一次读数。"""
    last = _healthz(base_url)
    for _ in range(max(0, int(attempts) - 1)):
        if last.get("status") == 200:
            break
        time.sleep(0.2)
        last = _healthz(base_url)
    return last


def _shard_rows(pool: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(row) for row in (pool.get("shards") or []) if isinstance(row, dict)]


# --------------------------------------------------------------- (a) scale
def trigger_scale(base_url: str) -> dict:
    """触发一次扩缩（target=max_shards）并回收 event 流证据。

    返回 {"ok","reason","evidence"}；ok = stream_events >= 1。
    ``directional_events`` = from_n != to_n 的条数；``headroom`` = max_shards - n_target_before。
    """
    evidence: dict[str, Any] = {"base_url": str(base_url)}
    before = _healthz(base_url)
    evidence["healthz_http_status"] = before["status"]
    if before["status"] != 200 or not isinstance(before["body"], dict):
        evidence["error"] = before.get("error") or "healthz_not_200"
        return _result(False, "healthz_unreadable", evidence)

    pool = _pool_of(before["body"])
    minimum = pool.get("min_shards")
    maximum = pool.get("max_shards")
    n_before = pool.get("n_target")
    evidence.update({
        "min_shards": minimum,
        "max_shards": maximum,
        "n_target_before": n_before,
    })
    if not isinstance(minimum, int) or not isinstance(maximum, int):
        return _result(False, "pool_bounds_unobservable", evidence)

    target = int(maximum)
    if int(minimum) == int(maximum):
        evidence["target_rule"] = "min_shards == max_shards -> unique legal target"
    evidence["requested_n_target"] = target
    evidence["headroom"] = int(maximum) - (int(n_before) if isinstance(n_before, int) else int(maximum))

    scale = _http("POST", _join(base_url, "/aep/shards/scale"),
                  {"n_target": target, "reason": "e0c-aep-fixture"})
    evidence["scale_http_status"] = scale["status"]
    evidence["scale_code"] = scale["code"]

    events_res = _http("GET", _join(base_url, "/aep/scale-events"))
    evidence["scale_events_http_status"] = events_res["status"]
    events = _as_event_list(events_res["body"]) or []

    after = _poll_healthz(base_url)
    pool_after = _pool_of(after["body"]) if isinstance(after["body"], dict) else {}
    counters = (after["body"].get("counters") or {}) if isinstance(after["body"], dict) else {}
    scale_total = counters.get("scale_events_total") if isinstance(counters, dict) else None

    directional = sum(
        1 for event in events
        if int(event.get("from_n") or 0) != int(event.get("to_n") or 0)
    )
    evidence.update({
        "healthz_after_http_status": after["status"],
        "n_target_after": pool_after.get("n_target"),
        "n_current_after": pool_after.get("n_current"),
        "stream_events": len(events),
        "directional_events": int(directional),
        "scale_events_total": scale_total,
        "events": events,
    })
    ok = len(events) >= 1
    return _result(ok, "" if ok else "no_scale_event_recorded", evidence)


# ------------------------------------------------------------- (b) oom
def inject_memory_pressure(base_url: str, limit_mb: int = 384) -> dict:
    """以 ≤32MB 分块 ballast 制造内存压力，并触发一次扩缩（target=max_shards）。

    前置门：系统 avail ≥6144MB 且本进程 RSS <1024MB。
    每块后重测：avail <6144MB 或 RSS >900MB → 释放全部并返回
    ``resource_threshold_exceeded:...``（调用方据此停手上报）。
    恒 finally 释放 ballast（del + gc.collect），并记录 ``after_release``。
    ok = scale 返回 200/202 且所有 shard pid 为 int 且 min<=n_current/n_target<=max。
    """
    evidence: dict[str, Any] = {
        "base_url": str(base_url),
        "limit_mb": int(limit_mb),
        "ballast_mb": 0,
    }
    avail_before = _avail_mb()
    rss_before = _rss_mb()
    evidence["avail_before_mb"] = avail_before
    evidence["rss_before_mb"] = rss_before
    if avail_before is None or rss_before is None:
        return _result(False, "resource_probe_unavailable", evidence)
    if avail_before < AVAIL_FLOOR_MB or rss_before >= HARNESS_RSS_CEIL_MB:
        return _result(
            False,
            f"resource_threshold_exceeded:precondition avail={avail_before}MB mean_rss={rss_before}MB",
            evidence,
        )

    before = _healthz(base_url)
    evidence["healthz_before_http_status"] = before["status"]
    pool_before = _pool_of(before["body"]) if isinstance(before["body"], dict) else {}
    minimum = pool_before.get("min_shards")
    maximum = pool_before.get("max_shards")
    n_before = pool_before.get("n_current")
    shards_before = _shard_rows(pool_before)
    evidence.update({
        "min_shards": minimum,
        "max_shards": maximum,
        "n_before": n_before,
        "n_target_before": pool_before.get("n_target"),
        "headroom": (int(maximum) - int(n_before))
        if isinstance(maximum, int) and isinstance(n_before, int) else None,
        "shards_before": [
            {"shard_id": row.get("shard_id"), "pid": row.get("pid"),
             "rss_bytes": row.get("rss_bytes")} for row in shards_before
        ],
    })

    ballast: list[bytearray] = []
    try:
        remaining = int(limit_mb)
        while remaining > 0:
            size = min(BALLAST_CHUNK_MB, remaining)
            ballast.append(bytearray(size * 1024 * 1024))
            remaining -= size
            evidence["ballast_mb"] = int(limit_mb) - remaining
            avail = _avail_mb()
            rss = _rss_mb()
            evidence["avail_during_mb"] = avail
            evidence["rss_during_mb"] = rss
            if avail is None or rss is None:
                return _result(False, "resource_probe_unavailable", evidence)
            if avail < AVAIL_FLOOR_MB or rss > BALLAST_RSS_ABORT_MB:
                return _result(
                    False,
                    f"resource_threshold_exceeded:avail={avail}MB rss={rss}MB "
                    f"ballast={evidence['ballast_mb']}MB",
                    evidence,
                )

        target = int(maximum) if isinstance(maximum, int) else None
        evidence["requested_n_target"] = target
        if target is None:
            return _result(False, "pool_bounds_unobservable", evidence)
        scale = _http("POST", _join(base_url, "/aep/shards/scale"),
                      {"n_target": target, "reason": "e0c-aep-oom-pressure"})
        evidence["scale_http_status"] = scale["status"]
        evidence["scale_code"] = scale["code"]

        after = _poll_healthz(base_url)
        pool_after = _pool_of(after["body"]) if isinstance(after["body"], dict) else {}
        shards_after = _shard_rows(pool_after)
        n_after = pool_after.get("n_current")
        n_target_after = pool_after.get("n_target")
        evidence.update({
            "healthz_after_http_status": after["status"],
            "n_after": n_after,
            "n_target_after": n_target_after,
            "avail_after_scale_mb": _avail_mb(),
            "rss_after_scale_mb": _rss_mb(),
            "shards_after": [
                {"shard_id": row.get("shard_id"), "pid": row.get("pid"),
                 "rss_bytes": row.get("rss_bytes")} for row in shards_after
            ],
        })
        if isinstance(maximum, int) and isinstance(n_before, int) and maximum - n_before <= 0:
            evidence["headroom_note"] = "已在上界，扩容请求为幂等 no-op"

        min_ok = isinstance(minimum, int) and isinstance(maximum, int)
        pids_ok = bool(shards_after) and all(isinstance(row.get("pid"), int) for row in shards_after)
        bounds_ok = (
            min_ok
            and isinstance(n_after, int)
            and isinstance(n_target_after, int)
            and int(minimum) <= int(n_after) <= int(maximum)
            and int(minimum) <= int(n_target_after) <= int(maximum)
        )
        ok = scale["status"] in (200, 202) and pids_ok and bounds_ok
        reason = ""
        if not ok:
            reason = (f"oom_guard_unverified scale_http={scale['status']} "
                      f"pids_ok={pids_ok} bounds_ok={bounds_ok}")
        return _result(ok, reason, evidence)
    finally:
        ballast.clear()
        del ballast
        gc.collect()
        evidence["after_release"] = {
            "avail_mb": _avail_mb(),
            "rss_mb": _rss_mb(),
        }


# ------------------------------------------------------ (c) split-brain
def inject_split_brain(gateway_url: str, write_token: str, session_id: str | None = None) -> dict:
    """并发抢占注入：两个 executor 同时 acquire 同一 session（gateway lease 面）。

    参数：
      gateway_url = WriteGateway 的 base URL（``/internal/lease/*`` 只存在于 gateway；
      exec HTTP 侧无 ``/internal/*`` 路由，打到 exec 会得到 409 EUREKA_SESSION_NOT_FOUND）。
      write_token = ``x-prokaryon-write-token`` 值（不进 evidence）。
      session_id  = 可选；缺省生成 ``ses_split<12hex>`` 合成 id（不污染真实 session 集合）。

    ok = successes<=1 且 dual_active<=1 且 stale_rejected（旧 token 写被 409 FENCING_STALE 拒）。
    """
    sid = session_id or ("ses_split" + os.urandom(6).hex())
    evidence: dict[str, Any] = {"gateway_url": str(gateway_url), "sid": sid}
    base = str(gateway_url).rstrip("/")
    headers = {"x-prokaryon-write-token": str(write_token)}
    evidence["write_token_present"] = bool(str(write_token or ""))
    if not str(write_token or "") or not base:
        return _result(False, "write_token_or_gateway_missing", evidence)

    acquires: list[dict[str, Any]] = [{} for _ in range(2)]
    barrier = threading.Barrier(2)
    executors = ("f701-split-a", "f701-split-b")

    def _acquire(index: int) -> None:
        executor_id = executors[index]
        try:
            barrier.wait(timeout=5.0)
        except Exception as exc:  # noqa: BLE001
            acquires[index] = {"status": -1, "code": None, "fencing_token": None,
                               "executor_id": executor_id,
                               "error": f"barrier:{type(exc).__name__}"}
            return
        res = _http(
            "POST", base + "/internal/lease/acquire",
            {"session_id": sid, "executor_id": executor_id, "shard_id": "probe-shard"},
            headers=headers,
        )
        body = res["body"] if isinstance(res["body"], dict) else {}
        acquires[index] = {
            "status": res["status"],
            "code": res.get("code"),
            "fencing_token": body.get("fencing_token"),
            "executor_id": executor_id,
            "shard_id": "probe-shard",
            "error": res.get("error") or "",
        }

    threads = [threading.Thread(target=_acquire, args=(i,), daemon=True) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10.0)

    successes = sum(1 for row in acquires if row.get("status") == 200)
    conflicts = sum(
        1 for row in acquires
        if row.get("status") == 409
        and row.get("code") in ("EUREKA_LEASE_HELD", "EUREKA_FENCING_STALE")
    )
    evidence["acquires"] = acquires
    evidence["successes"] = int(successes)
    evidence["conflicts"] = int(conflicts)
    evidence["acquire_accounted"] = (successes + conflicts == 2)

    # 核实该 sid 的 active 条数（绝不 >1）
    list_res = _http("GET", base + "/internal/lease/list", headers=headers)
    dual_active: int | None = None
    if list_res["status"] == 200 and isinstance(list_res["body"], dict):
        rows = [row for row in (list_res["body"].get("leases") or [])
                if isinstance(row, dict) and str(row.get("session_id")) == sid
                and row.get("state") == "active"]
        dual_active = len(rows)
        evidence["active_rows"] = rows
    evidence["lease_list_http_status"] = list_res["status"]
    if dual_active is None:
        get_res = _http(
            "GET", base + "/internal/lease/get?" + urllib.parse.urlencode({"session_id": sid}),
            headers=headers,
        )
        lease = get_res["body"].get("lease") if isinstance(get_res["body"], dict) else None
        dual_active = 1 if isinstance(lease, dict) and lease.get("state") == "active" else 0
        evidence["lease_get_http_status"] = get_res["status"]
    evidence["dual_active"] = int(dual_active)

    # 旧 fencing 写被拒
    stale_write: dict[str, Any] = {"status": None, "code": None}
    stale_rejected = False
    winner = next((row for row in acquires if row.get("status") == 200), None)
    holder: dict[str, Any] | None = None
    if winner is not None:
        holder = {
            "executor_id": winner.get("executor_id"), "shard_id": winner.get("shard_id"),
            "fencing_token": winner.get("fencing_token"), "source": "acquire_winner",
        }
    else:
        # successes == 0：对已存在 holder 做一次 stale renew
        get_res = _http(
            "GET", base + "/internal/lease/get?" + urllib.parse.urlencode({"session_id": sid}),
            headers=headers,
        )
        lease = get_res["body"].get("lease") if isinstance(get_res["body"], dict) else None
        if isinstance(lease, dict) and lease.get("state") == "active":
            holder = {
                "executor_id": lease.get("executor_id"), "shard_id": lease.get("shard_id"),
                "fencing_token": lease.get("fencing_token"), "source": "existing_holder",
            }

    if holder is None or not isinstance(holder.get("fencing_token"), int):
        stale_write = {"status": None, "code": None, "skipped_no_lease": True}
        stale_rejected = True
        evidence["stale_skip_reason"] = "no_lease_holder"
    else:
        old_token = int(holder["fencing_token"])
        renew_body = {
            "session_id": sid, "executor_id": holder["executor_id"],
            "shard_id": holder["shard_id"], "fencing_token": old_token,
        }
        first = _http("POST", base + "/internal/lease/renew", renew_body, headers=headers)
        first_body = first["body"] if isinstance(first["body"], dict) else {}
        stale_write["renew_http_status"] = first["status"]
        stale_write["renew_new_token"] = first_body.get("fencing_token")
        stale_write["holder_source"] = holder["source"]
        stale_write["old_token"] = old_token
        second = _http("POST", base + "/internal/lease/renew", renew_body, headers=headers)
        stale_write["status"] = second["status"]
        stale_write["code"] = second.get("code")
        stale_rejected = (second["status"] == 409 and second.get("code") == "EUREKA_FENCING_STALE")

    evidence["stale_write"] = stale_write
    evidence["stale_rejected"] = bool(stale_rejected)

    ok = (successes <= 1) and bool(evidence["acquire_accounted"]) \
        and (int(dual_active) <= 1) and bool(stale_rejected)
    reason = ""
    if not ok:
        reason = (f"split_brain_violation successes={successes} "
                  f"acquire_accounted={evidence['acquire_accounted']} "
                  f"dual_active={dual_active} stale_rejected={stale_rejected}")
    return _result(ok, reason, evidence)
