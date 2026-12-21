# -*- coding: utf-8 -*-
"""F20 O9 判别实验 —— confirm 段二分（只读驱动 + 插桩观测；零产品/桥/栈改动）。

目的：把「④ confirm（核 cancel → C2 终态帧）」拆成
  (a) 核 abort→idle 结算延迟  ：核收到 abort → 会话在核 /session/status 中真正退出 busy；
  (b) 轮询 RTT/陈旧（detection）：核 idle → coordinator 观测到 idle 并发射 C2 帧。

观测层（先于判定层）：
  - 直连核 `GET 127.0.0.1:4096/session/status` 高频采样（~25ms）→ 每个子会话
    busy→非busy 的真实时刻 = t_idle（**独立于 coordinator 的桥侧 coalesce 快照**）。
  - 场景驱动复用 b63k2（subagent_type=eureka 起 2 task 子 + 1 gov 子，就绪后真实点击「终止」）。
  - 其余端点（核 cancel、dev stdout C2 帧、桥 /healthz counters）后置离线解析。

不改产品语义 / 不改桥 / 不重启栈；单次调用墙钟软护栏（§4.16 v32 ≤5min）。

用法：python -X utf8 f20_o9_discriminate.py [--rounds 1]
"""
from __future__ import annotations

import asyncio
import datetime
import http.client
import json
import os
import re
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import wlib  # noqa: E402
from wlib import (AskResponder, fresh_eureka_session, install_session_keeper,  # noqa: E402
                  install_trust_probe, kernel_persist_gate, ledger_count,
                  pw_connect, cdp_lock, ev, prepare, save, log, file_size,
                  http_json, CORE)

import w6_p1p2_b63k2 as k2  # noqa: E402  （复用场景构造与点击器械）

RUN_TS = time.strftime("%Y%m%d_%H%M%S")
DEV_LOG = os.path.join(HERE, "..", "env", "start_dev_f20.log")
BRIDGE_LOG = wlib.BRIDGE_LOG
INVOCATION_MAX_S = 285.0
POLL_MS = 0.008
TS_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")


def local_sec(epoch: float) -> float:
    d = datetime.datetime.fromtimestamp(epoch)
    return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6


def parse_ts_to_epoch(ts: str) -> float | None:
    """dev stdout 本地 HH:MM:SS.mmm → 本日 epoch（同机墙钟）。"""
    m = TS_RE.search(ts)
    if not m:
        return None
    h, mi, s, ms = (int(x) for x in m.groups())
    today = datetime.date.today()
    dt = datetime.datetime(today.year, today.month, today.day, h, mi, s, ms * 1000)
    return dt.timestamp()


class KernelPoller:
    """直连核 /session/status 的高频只读采样（独立观测面；不经桥）。

    用持久连接（http.client keep-alive）压低单次开销 → 采样分辨率 ~10-20ms，
    以精确捕捉 busy→非busy 跃迁（coordinator 桥侧快照被 coalesce/50ms 粒度遮蔽）。
    """

    def __init__(self):
        self.samples = []          # [epoch, n_busy, rtt_ms, ok, {sid: type}]
        self._stop = False
        self._seen = 0
        self._conn = None

    def start(self):
        t = threading.Thread(target=self._run, daemon=True, name="o9-kernel-poller")
        t.start()
        return t

    def _probe(self):
        if self._conn is None:
            self._conn = http.client.HTTPConnection("127.0.0.1", 4096, timeout=5)
        self._conn.request("GET", "/session/status")
        r = self._conn.getresponse()
        body = r.read()
        if r.status != 200:
            raise RuntimeError(f"http {r.status}")
        return json.loads(body.decode("utf-8", errors="replace"))

    def _run(self):
        while not self._stop:
            t0 = time.time()
            try:
                body = self._probe()
                ok = isinstance(body, dict)
                types = {sid: (ent or {}).get("type") for sid, ent in
                         (body.items() if ok else [])}
                nbusy = sum(1 for v in types.values() if v == "busy")
                self.samples.append([round(t0, 4), nbusy,
                                     round((time.time() - t0) * 1000, 2), int(ok), types])
                self._seen += 1
            except Exception as e:  # noqa: BLE001
                self.samples.append([round(t0, 4), -1, round((time.time() - t0) * 1000, 2),
                                     0, {"_err": str(e)[:60]}])
                try:
                    if self._conn:
                        self._conn.close()
                except Exception:  # noqa: BLE001
                    pass
                self._conn = None
                time.sleep(0.05)
                continue
            time.sleep(POLL_MS)

    def stop(self):
        self._stop = True

    def reset(self):
        self.samples = []


def healthz():
    code, body = http_json("GET", f"{wlib.BRG}/healthz", timeout=6)
    counters = None
    if isinstance(body, dict):
        if isinstance(body.get("data"), dict):
            counters = body.get("data")
        elif isinstance(body.get("bridgeCounters"), dict):
            counters = body.get("bridgeCounters")
    return {"code": code, "counters": counters}


def dev_delta_scan(base_size, poller_note):
    """读 dev log 自 base_size 的增量，抓 C2 帧锚（含重复）。返回 (new_size, [frame dict])。"""
    lines = wlib.read_delta(DEV_LOG, base_size)
    new_size = file_size(DEV_LOG)
    frames = []
    buf = lines
    for i, L in enumerate(buf):
        if "F20 terminal frame emitted" not in L:
            continue
        m = TS_RE.search(L)
        blob = "\n".join(buf[i:i + 12])
        ks = re.search(r"childKernelSessionId['\"]?\s*[:=]\s*['\"]([^'\"]+)", blob)
        am = re.search(r"atMs['\"]?\s*[:=]\s*(\d+)", blob)
        frames.append({"stdout_ts": m.group(0) if m else None,
                       "kernel_sid": ks.group(1) if ks else None,
                       "atMs": int(am.group(1)) if am else None,
                       "line_head": L[:160]})
    return new_size, frames


async def o9_round(page, rnd, REC, poller):
    R = {"round": rnd, "ts": time.strftime("%H:%M:%S"), "frames": [], "notes": []}

    # ---- 场景：2 task 子（b63k2 就绪门）----
    setup = await k2.setup_round_scenario(page, rnd, REC)
    if not setup.get("ok"):
        R["fail"] = "setup 未就绪"
        return R
    kernel_sid = setup["kernel_sid"]
    children = setup.get("children") or []
    R["cherry_id"] = setup["cherry_id"]
    R["kernel_sid"] = kernel_sid
    R["children"] = [c["id"] for c in children]

    responder = AskResponder()
    rtask = asyncio.create_task(responder.run())
    responder.allowed.add(kernel_sid)
    for c in children:
        responder.allowed.add(c["id"])

    # ---- 可选：补 1 个治理子（3 子风暴贴近 n=10；失败不致命）----
    l0 = ledger_count()
    gov = None
    cand, gov_sub = await k2.submit_gov_child(kernel_sid, l0, REC)
    if cand:
        t_b = time.monotonic()
        while time.monotonic() - t_b < k2.GOV_BUSY_WAIT_S:
            if cand in wlib.core_busy_ids():
                gov = cand
                responder.allowed.add(cand)
                break
            await asyncio.sleep(1)
    R["gov_child"] = gov
    R["gov_submission_id"] = gov_sub
    if not gov:
        R["notes"].append("治理子未 busy——本轮按 2 task 子继续（登记）")

    stop_ids = [c["id"] for c in children] + ([gov] if gov else [])
    R["stop_ids"] = stop_ids

    # ---- 就绪门（轻量：暂停钮在场 + stop_ids 全 busy）----
    ready = False
    t_r = time.monotonic()
    while time.monotonic() - t_r < 60:
        busy = wlib.core_busy_ids()
        if all(s in busy for s in stop_ids):
            try:
                pb = await ev(page, "(() => !!document.querySelector('svg.lucide-circle-pause'))()",
                              timeout_ms=8000)
            except Exception:  # noqa: BLE001
                pb = False
            if pb:
                ready = True
                break
        await asyncio.sleep(2)
    R["ready"] = ready
    if not ready:
        responder.stop()
        rtask.cancel()
        R["fail"] = "就绪门未过（暂停钮/busy）"
        return R

    # ---- 观测基线 ----
    dev_size0 = file_size(DEV_LOG)
    br_size0 = file_size(BRIDGE_LOG)
    R["healthz_before"] = healthz()
    poller.reset()

    # ---- 真实点击「终止」----
    from pw_e2lib import click_rect_of
    click_pnow = await ev(page, "performance.now()", timeout_ms=10000)
    t_click_wall = time.time()
    R["click_pnow"] = click_pnow
    R["click_wall"] = t_click_wall
    R["click_local"] = local_sec(t_click_wall)
    click = await click_rect_of(page, k2.FIND_PAUSE_JS_LOCAL)
    R["click_result"] = click
    log(f"[O9 R{rnd}] stop clicked")

    # ---- 观测 confirm：轮询 dev 增量直到各 stop_id 帧见或超时 ----
    seen = set()
    t_end = time.monotonic() + 9.0
    while time.monotonic() < t_end:
        new_size, frames = dev_delta_scan(dev_size0, None)
        if frames:
            for f in frames:
                if f["kernel_sid"] in stop_ids and f["kernel_sid"] not in seen:
                    f["seen_epoch"] = time.time()
                    R["frames"].append(f)
                    seen.add(f["kernel_sid"])
        if seen and len(seen) >= len(stop_ids):
            break
        await asyncio.sleep(0.15)

    R["frames_seen_n"] = len(seen)
    R["frames_wanted_n"] = len(stop_ids)
    R["dev_size0"] = dev_size0
    R["dev_size1"] = file_size(DEV_LOG)
    R["bridge_size0"] = br_size0
    R["bridge_size1"] = file_size(BRIDGE_LOG)
    R["healthz_after"] = healthz()
    R["poller_samples"] = poller.samples[:]  # 含点击前后窗（poller 连续运行）
    R["poll_n"] = len(poller.samples)

    # 立即落盘（清理阶段任何异常都不再丢数据）
    save(f"f20_o9_r{rnd}_{RUN_TS}", R)

    poller.stop()  # 本轮结束即停（避免多余负载）
    responder.stop()
    rtask.cancel()
    try:
        await rtask
    except (asyncio.CancelledError, Exception):  # noqa: BLE001
        pass
    return R


async def _main_body(REC, rounds_wanted, t_run):
    async with cdp_lock("f20_b63b_exclusive", expected_seconds=1800, note="O9 判别实验"):
        if not k2.ports_selfcheck(REC):
            REC["verdict"] = "当前不可判定：端口自检不符"
            save(f"f20_o9_{RUN_TS}", REC)
            return
        async with pw_connect() as w:
            page = w.page
            REC["i7_dev_window"] = k2.ensure_dev_window_visible()
            st = await prepare(page, require_target_session=False)
            REC["prepare"] = st
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save(f"f20_o9_{RUN_TS}", REC)
                return
            await install_trust_probe(page)
            for rnd in rounds_wanted:
                poller = KernelPoller()
                poller.start()
                try:
                    R = await o9_round(page, rnd, REC, poller)
                except Exception as e:  # noqa: BLE001
                    R = {"round": rnd, "error": f"{type(e).__name__}: {e}"[:300]}
                poller.stop()
                REC.setdefault("rounds", []).append(R)
                save(f"f20_o9_{RUN_TS}", REC)
                log(f"[O9 R{rnd}] done fail={R.get('fail')} frames={R.get('frames_seen_n')}/{R.get('frames_wanted_n')}")
                await asyncio.sleep(3)


async def main():
    rounds_wanted = [1]
    if len(sys.argv) > 2 and sys.argv[1] == "--rounds":
        rounds_wanted = [int(x) for x in sys.argv[2].split(",")]
    REC = {"entry": "F20 O9 判别实验（confirm 二分：核结算 vs 轮询 RTT/陈旧）",
           "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "run_ts": RUN_TS,
           "rounds_wanted": rounds_wanted, "rounds": [], "notes": []}
    t_run = time.time()
    try:
        await asyncio.wait_for(_main_body(REC, rounds_wanted, t_run), timeout=INVOCATION_MAX_S)
    except asyncio.TimeoutError:
        REC["aborted_budget"] = True
        REC["notes"].append(f"单次调用超 {INVOCATION_MAX_S:.0f}s 预算（§4.16 v32）")
    REC["elapsed_s"] = round(time.time() - t_run, 1)
    save(f"f20_o9_{RUN_TS}", REC)
    log(f"[done] elapsed {REC['elapsed_s']}s")


if __name__ == "__main__":
    asyncio.run(main())
