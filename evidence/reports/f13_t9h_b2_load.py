# -*- coding: utf-8 -*-
"""T9-H 通道 B2 洪峰压测器（H.3 批，2026-09-28）：并发洪峰下桥存活韧性。

方法论 = popper-sword-coding；手法1（双路并发：请求洪峰流 + 真实会话事件流）
+ 手法3 成分（真实进程环境，非 mock）。

事故锚（h1_recon §1.5）：2026-09-28 18:40:47 bridge.log 305 行/s 峰值。
勘察结论（本批）：SSE 帧写出路径无 logger（u0_http_bridge.py _drain/_enqueue），
bridge.log 行 ≈ HTTP 请求行（log_message 每请求一行）→ 事故 305 行/s 的本质
= HTTP 请求速率风暴（两 subagent busy 引发前端轮询风暴）。
故载荷 = 受控速率混合请求（touch/status/units——过 ThreadingHTTPServer 线程层
+ 常驻单 event loop）+ 2 路桥 API 直驱会话（真实核回合事件流）+ N 路 SSE 长连
（订阅写放大）。桥侧压力与事故同构且更强。

断言（窗口化 W_flood=120s/阶梯，标定依据 h1_recon §3：事故形态=洪峰后 28s 死亡，
120s ≈ 4× 事故持续窗口）：
  A. /healthz 1s 周期探测全程 200；
  B. guardian 事件文件窗口内零新行（无 dead/respawn）；
  C. blackbox BRG 不落 FAILED（CDP snapshot 阶段前后抽查，替代口径若 CDP 不可用）。
若桥死：guardian 归因三件套应自动齐（dead 事件 + stderr_tail + bridge_log_tail）。

用法（分阶段独立进程跑）：
  python test_reports/f13_t9h_b2_load.py --stage calib           # 标定：2 会话+4 SSE，无请求洪峰，30s
  python test_reports/f13_t9h_b2_load.py --stage t1 --rps 305    # 1× 事故峰值 120s
  python test_reports/f13_t9h_b2_load.py --stage t2 --rps 610    # 2×
  python test_reports/f13_t9h_b2_load.py --stage t4 --rps 1220   # 4×
产物：test_reports/f13_t9h_b2_<stage>.json
"""
import argparse
import datetime
import json
import os
import socket
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVENTS = os.path.join(ROOT, "test_reports", "bridge_guardian_events.log")
BRIDGE_LOG = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "bridge.log")

HEALTHZ = "http://127.0.0.1:8770/healthz"
TOUCH = "http://127.0.0.1:8770/api/blackbox/units/touch"
STATUS = "http://127.0.0.1:8770/api/session/status"
UNITS = "http://127.0.0.1:8770/api/blackbox/units"
SESSION = "http://127.0.0.1:8770/api/session"
PROMPT_T = "http://127.0.0.1:8770/api/session/{}/prompt"

PROMPT_TEXT = (
    "请从 1 逐个数到 400，每行一个数字，只输出数字本身，不要任何解释文字。"
    "这是并发压力测试，请完整输出全部 400 行。"
)

_stop = threading.Event()
_counters = {"req_ok": 0, "req_err": 0, "touch": 0, "status": 0, "units": 0,
             "status_err": 0, "touch_err": 0, "units_err": 0}
_lock = threading.Lock()
_sse_frames = [0] * 16          # 每 SSE 路独立计数
_sse_reconnects = [0] * 16
_session_stats = [{"prompts": 0, "errors": 0, "busy_wait_s": 0.0} for _ in range(16)]  # 动态上限 16（T4 首跑 8 会话 IndexError 教训：勿小于 --sessions）


def post_json(url, payload, timeout=8):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def get_json(url, timeout=8):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


# ---- 腿1：受控速率混合请求 ----------------------------------------------------

def req_worker(idx, rps_per_thread):
    interval = 1.0 / rps_per_thread if rps_per_thread > 0 else 1.0
    # 混合（T1 首跑后修正）：touch 75% / units 25%——status 经核往返慢（实测 118 次/3055
    # 预期即拖垮线程节流），会话线程自身的回合轮询已覆盖 status 形态；洪峰腿全部走
    # 桥本地端点（touch 写注册表 / units 读注册表——线程层 + GIL 层压力，不经核）。
    while not _stop.is_set():
        t0 = time.monotonic()
        m = idx % 4
        try:
            if m in (0, 1, 2):
                post_json(TOUCH, {"unitId": "U0"}, timeout=10)
                with _lock:
                    _counters["touch"] += 1
            else:
                get_json(UNITS, timeout=10)
                with _lock:
                    _counters["units"] += 1
            with _lock:
                _counters["req_ok"] += 1
        except Exception as exc:
            with _lock:
                _counters["req_err"] += 1
                key = "touch_err" if m in (0, 1, 2) else "units_err"
                _counters[key] += 1
                if _counters["req_err"] <= 5:
                    print(f"  [req-err] {type(exc).__name__}: {str(exc)[:100]}", flush=True)
        # 节流至目标速率
        dt = time.monotonic() - t0
        if dt < interval:
            time.sleep(interval - dt)


# ---- 腿2：SSE 长连订阅 ---------------------------------------------------------

def sse_worker(idx):
    while not _stop.is_set():
        try:
            s = socket.create_connection(("127.0.0.1", 8770), timeout=10)
            s.sendall(b"GET /api/event HTTP/1.1\r\nHost: 127.0.0.1:8770\r\n"
                      b"Accept: text/event-stream\r\n\r\n")
            s.settimeout(30)
            buf = b""
            while not _stop.is_set():
                chunk = s.recv(65536)
                if not chunk:
                    break
                buf += chunk
                n = buf.count(b"\n\n")
                if n:
                    _sse_frames[idx] += buf.count(b"data: ")
                    buf = buf.split(b"\n\n")[-1]
            s.close()
        except Exception:
            pass
        if not _stop.is_set():
            _sse_reconnects[idx] += 1
            time.sleep(1.0)


# ---- 腿3：桥 API 直驱会话（真实核回合） ---------------------------------------

def session_worker(idx, tag):
    # 不带自定义 id：核对手造 id（非 ses_ 格式）的 GET /session/{id} 会 500（标定轮实证），
    # 让核生成 id 并从响应 data.id 取回。create 带重试（T1 二跑实证：洪峰启动瞬间
    # accept backlog 饱和会瞬时拒连，无重试即永久损失该路会话）。
    sid = None
    for attempt in range(6):
        try:
            _, body = post_json(SESSION, {}, timeout=15)
            sid = (json.loads(body).get("data") or {}).get("id")
            if sid:
                break
        except Exception as exc:
            _session_stats[idx]["errors"] += 1
            if attempt == 5:
                print(f"  [session{idx}] create err (final): {exc}", flush=True)
                return
            time.sleep(2.0)
    if not sid:
        _session_stats[idx]["errors"] += 1
        print(f"  [session{idx}] create no id in response: {body[:200]}", flush=True)
        return
    _session_stats[idx]["sid"] = sid
    print(f"  [session{idx}] created sid={sid}", flush=True)
    while not _stop.is_set():
        try:
            post_json(PROMPT_T.format(sid), {"prompt": {"text": PROMPT_TEXT}}, timeout=60)
            _session_stats[idx]["prompts"] += 1
        except Exception as exc:
            _session_stats[idx]["errors"] += 1
            if _session_stats[idx]["errors"] <= 3:
                print(f"  [session{idx}] prompt err: {type(exc).__name__}: {str(exc)[:120]}", flush=True)
            time.sleep(1.0)
            continue
        # 等回合完成（busy 集合不含自己）——最长 90s
        t_wait = time.monotonic()
        while time.monotonic() - t_wait < 90 and not _stop.is_set():
            try:
                _, body = get_json(STATUS, timeout=8)
                busy = json.loads(body).get("data") or []
                if sid not in busy:
                    _session_stats[idx]["busy_wait_s"] += time.monotonic() - t_wait
                    break
            except Exception:
                pass
            time.sleep(0.7)
        else:
            _session_stats[idx]["busy_wait_s"] += 90.0


# ---- 监控 ---------------------------------------------------------------------

def bridge_log_lines():
    try:
        with open(BRIDGE_LOG, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return -1


def monitor(duration, out_samples):
    t0 = time.monotonic()
    prev_req = 0
    prev_log = bridge_log_lines()
    prev_frames = 0
    while time.monotonic() - t0 < duration and not _stop.is_set():
        time.sleep(1.0)
        with _lock:
            req_total = _counters["req_ok"] + _counters["req_err"]
        log_now = bridge_log_lines()
        frames_now = sum(_sse_frames)
        h_state = "ok"
        h_pid = None
        try:
            with urllib.request.urlopen(HEALTHZ, timeout=3) as r:
                body = json.loads(r.read().decode("utf-8"))
                h_pid = body.get("data", {}).get("pid")
                h_state = r.status
        except Exception as exc:
            h_state = f"ERR:{type(exc).__name__}"
        out_samples.append({
            "t": round(time.monotonic() - t0, 1),
            "req_total": req_total, "req_rate": req_total - prev_req,
            "log_lines": log_now, "log_rate": (log_now - prev_log) if log_now >= 0 and prev_log >= 0 else None,
            "sse_frames": frames_now, "sse_frame_rate": frames_now - prev_frames,
            "healthz": h_state, "bridge_pid": h_pid,
        })
        prev_req, prev_log, prev_frames = req_total, log_now, frames_now


def events_count():
    if not os.path.exists(EVENTS):
        return 0
    with open(EVENTS, "r", encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)


def run_stage(stage, rps, duration, n_sse, n_sessions):
    tag = stage
    print(f"=== stage {stage}: rps={rps} duration={duration}s sse={n_sse} sessions={n_sessions} ===", flush=True)
    base = {
        "stage": stage, "started_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "params": {"target_rps": rps, "duration_s": duration, "n_sse": n_sse, "n_sessions": n_sessions},
    }
    h0 = None
    try:
        with urllib.request.urlopen(HEALTHZ, timeout=3) as r:
            h0 = json.loads(r.read()).get("data")
    except Exception as exc:
        print(f"FATAL: bridge not alive at stage start: {exc}", flush=True)
        base["fatal"] = repr(exc)
        return base
    base["baseline"] = {"healthz": h0, "events_lines": events_count()}

    threads = []
    n_req_threads = max(4, min(48, rps // 20)) if rps > 0 else 0
    rps_per_thread = (rps / n_req_threads) if n_req_threads else 0
    base["params"]["n_req_threads"] = n_req_threads
    for i in range(n_req_threads):
        threads.append(threading.Thread(target=req_worker, args=(i, rps_per_thread), daemon=True))
    for i in range(n_sse):
        threads.append(threading.Thread(target=sse_worker, args=(i,), daemon=True))
    for i in range(n_sessions):
        threads.append(threading.Thread(target=session_worker, args=(i, tag), daemon=True))
    samples = []
    mon = threading.Thread(target=monitor, args=(duration, samples), daemon=True)
    for t in threads:
        t.start()
    mon.start()
    time.sleep(duration)
    _stop.set()
    time.sleep(2.0)

    with _lock:
        counters = dict(_counters)
    base["samples"] = samples
    base["counters"] = counters
    base["sse_frames_total"] = sum(_sse_frames)
    base["sse_reconnects"] = list(_sse_reconnects[:n_sse])
    base["session_stats"] = _session_stats[:n_sessions]
    base["events_lines_after"] = events_count()
    try:
        with urllib.request.urlopen(HEALTHZ, timeout=3) as r:
            base["healthz_after"] = json.loads(r.read()).get("data")
    except Exception as exc:
        base["healthz_after"] = {"err": repr(exc)}

    # 波形摘要
    rates = [s["log_rate"] for s in samples if s.get("log_rate") is not None]
    req_rates = [s["req_rate"] for s in samples]
    healthz_states = [s["healthz"] for s in samples]
    base["wave_summary"] = {
        "log_rate_peak": max(rates) if rates else None,
        "log_rate_mean": round(sum(rates) / len(rates), 1) if rates else None,
        "req_rate_mean": round(sum(req_rates) / len(req_rates), 1) if req_rates else None,
        "req_rate_peak": max(req_rates) if req_rates else None,
        "healthz_all_200": all(s == 200 for s in healthz_states),
        "healthz_abnormal": [s for s in healthz_states if s != 200][:10],
        "healthz_pid_changes": len({s.get("bridge_pid") for s in samples if s.get("bridge_pid")}) > 1,
    }
    v = base["wave_summary"]
    print(f"--- {stage} done: req_mean={v['req_rate_mean']}/s log_peak={v['log_rate_peak']}/s "
          f"frames={base['sse_frames_total']} healthz_all_200={v['healthz_all_200']} "
          f"pid_changed={v['healthz_pid_changes']} new_guardian_events={base['events_lines_after'] - base['baseline']['events_lines']}", flush=True)
    return base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True,
                    choices=["calib", "t1", "t2", "t4"])
    ap.add_argument("--rps", type=int, default=0)
    ap.add_argument("--duration", type=int, default=None)
    ap.add_argument("--sse", type=int, default=4)
    ap.add_argument("--sessions", type=int, default=2)
    args = ap.parse_args()
    dur = args.duration or {"calib": 30}.get(args.stage, 120)
    rps = args.rps or {"t1": 305, "t2": 610, "t4": 1220}.get(args.stage, 0)
    r = run_stage(args.stage, rps, dur, args.sse, args.sessions)
    out = os.path.join(ROOT, "test_reports", f"f13_t9h_b2_{args.stage}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(f"[OK] {out}")


if __name__ == "__main__":
    main()
