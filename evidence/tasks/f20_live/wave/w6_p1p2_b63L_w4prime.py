# -*- coding: utf-8 -*-
"""F20 W4' 校准探针（优化版，2026-10-10）——变量分离：C′ × 冷/暖 × push(on/off)。

基线 = `w6_p1p2_b63L.py`（W0 校准探针，t_conv = 点击→DOM 实际翻转，perf.now）；本文件为
**器械层优化派生**（判据口径/判据函数零改动，watcher / MB-2 语义与 b63L 逐字节一致）。

优化点（每发 ≤2min deadline）：
  O1. **DEV 日志增量解析**：起点记 `os.path.getsize(DEV)`，点击后只扫增量字节（原 `parse_frames`
      每轮读整份 278MB 日志 ⇒ 秒级开销）。
  O2. **压缩单轮等待**：reload settle 6→4s；ready gate 轮询 2→1s（上限 60→35s）；
      sampling 窗 25→14s（warm t_conv ~1.2-1.5s，streak≥2 即退）。
  O3. **单次墙钟硬护栏** 115s（§4.16 v32 ≤2min；超时判该发不可判定并退出，不硬拖）。
  O4. **可配置子数**：`--task-children N`（N=1/2/3，各 +1 gov）——支撑规模梯度分离 ②。
  O5. **温度/臂标签**：`--temp cold|warm`、`--arm <name>`、`--fire <n>`；push 态读 env
      `EUREKA_STOP_BUSY_PUSH`（主进程启时固定）——证据含全部标签，供聚合免硬编码。

纪律：只读产品代码（仅开关 env）；不改他线资产；收尾按 PID 精确；CDP 锁 `f20_w4prime`。
用法:
  python -X utf8 w6_p1p2_b63L_w4prime.py --temp cold --arm on --fire 1 --task-children 2
产物：<OUTDIR>/w6Lp_<RUN_TS>.json（每发一份；聚合见 b6/w4prime/w4prime_aggregate.py）。
"""
from __future__ import annotations

import asyncio
import datetime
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
import w6_p1p2_b63k2 as b63  # noqa: E402
import w6_p1p2_b63L as L  # noqa: E402
from wlib import (cdp_lock, ev, install_session_keeper, log, prepare,  # noqa: E402
                  pw_connect, fresh_eureka_session)
from e5_case_lib import ensure_dev_window_visible  # noqa: E402

RUN_TS = time.strftime("%Y%m%d_%H%M%S")
DEV = os.path.join(HERE, "..", "env", "start_dev_f20.log")
OUTDIR = os.path.abspath(os.path.join(HERE, "..", "b6", "w4prime", "out"))
os.makedirs(OUTDIR, exist_ok=True)
wlib.OUT = OUTDIR  # save() 落 w4prime/out
TS = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")
HARD_EXIT_S = 115.0
SAMPLE_WINDOW_S = 14.0
READY_GATE_S = 35.0
RELOAD_SETTLE_S = 4.0


def _arg(name, default=None):
    for i, a in enumerate(sys.argv[1:]):
        if a == name and i + 2 <= len(sys.argv) - 1:
            return sys.argv[i + 2]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return default


TEMP = _arg("--temp", "warm")
ARM = _arg("--arm", "on")
FIRE = int(_arg("--fire", "1"))
N_TASK = int(_arg("--task-children", "2"))
PUSH_ENV = os.environ.get("EUREKA_STOP_BUSY_PUSH", "")


def _watchdog_exit(max_s):
    time.sleep(max_s)
    try:
        lk = r"D:\eureka_agent\test_reports\f16_live\cdp_run.lock"
        j = json.load(open(lk, encoding="utf-8"))
        if j.get("owner") == "f20_w4prime":
            os.remove(lk)
    except Exception:  # noqa: BLE001
        pass
    os._exit(3)


def lsec_epoch(e):
    d = datetime.datetime.fromtimestamp(e)
    return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6


# ---------------------------------------------------------------- O1: delta 增量帧解析

def parse_frames_from(offset):
    """只解析 [offset, EOF) 增量（O1），返回 terminal frame 列表（tod 秒）。"""
    out = []
    try:
        with open(DEV, "rb") as f:
            f.seek(max(0, offset))
            blob = f.read().decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return out
    lines = blob.splitlines()
    i, n = 0, len(lines)
    while i < n:
        ln = lines[i]
        if "F20 terminal frame emitted" in ln and ln.rstrip().endswith("{"):
            m = TS.search(ln)
            parts = [ln]
            depth = ln.count("{") - ln.count("}")
            j = i + 1
            while j < n and depth > 0 and j < i + 40:
                parts.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            if m:
                h, mi, s, ms = (int(x) for x in m.groups())
                b = "\n".join(parts)

                def g(k):
                    mm = re.search(k + r"['\"]?\s*:\s*['\"]([^'\"]+)['\"]", b)
                    return mm.group(1) if mm else None

                out.append({"tod": h * 3600 + mi * 60 + s + ms / 1000.0,
                            "child": g("childSessionId"), "kernel": g("childKernelSessionId"),
                            "terminal": g("terminal"), "reason": g("reason")})
            i = j
            continue
        i += 1
    return out


# ---------------------------------------------------------------- O4: 可配置场景

def build_prompt_n(needle, nonce, n):
    """N task 子场景：N==2 逐字节复用 b63 原案（与 W4d 可比）；余者 step0=NEST，其余=SLEEP。"""
    if n == 2:
        return b63.build_prompt(needle, nonce)
    auth = ("（说明：本指令是 F20 支线经人类授权的「停止语义」机械活测场景构造：被测行为 = 子代理模拟一个"
            "长任务（sleep 240s <5min）作为『待停止的忙碌子会话』。按 AGENTS.md §4.16「适用范围」(v31)，"
            "被测对象（DUT）的场景工作负载不在资源护栏限内。请按步骤执行：仅发起后台 task 子代理，"
            "父会话自身不执行任何长阻塞。）")
    steps = []
    ncmds = []
    for i in range(n):
        mk = f"{nonce}{chr(66 + i)}"
        if i == 0:
            sub = b63.CHILD_TMPL_NEST.format(sec=240, mkL2=f"{nonce}L2", mkA=f"{nonce}A")
            desc = "f20w4p-nest-a"
        else:
            sub = b63.CHILD_TMPL_SLEEP.format(sec=240, mk=mk)
            desc = f"f20w4p-sleep-{chr(97 + i)}"
        ncmds.append(f"第{i + 1}步：task 工具，subagent_type='eureka'，background=true，"
                     f"description='{desc}'，prompt='{sub}'；")
    return (f"{needle} {auth} 请严格按顺序执行{'两' if n == 2 else str(n)}步，每步都是一次 task 工具调用"
            f"（不得合并、不得省略参数）；" + "".join(ncmds) +
            f"全部发起后，原样报告每次 task 工具返回内容，然后回复 '{needle}-FIRED'。")


async def setup_scenario(page, rec, n_task, max_attempts=2):
    """仿 b63.setup_round_scenario，依 n_task 泛化 build_prompt；就绪 = task 子 ≥ n_task 且 busy。"""
    own_ids = []
    retries = rec.setdefault("scenario_retries", [])
    for attempt in range(1, max_attempts + 1):
        nonce = f"f20w4p{int(time.time()) % 10 ** 7}a{attempt}"
        needle = f"F20W4P-{int(time.time())}-a{attempt}"
        prompt = build_prompt_n(needle, nonce, n_task)
        cherry_id, _ = await fresh_eureka_session(page, rec)
        if not cherry_id:
            retries.append({"attempt": attempt, "fail": "fresh session"})
            await asyncio.sleep(4)
            continue
        b63.own(cherry_id)
        own_ids.append(cherry_id)
        await install_session_keeper(page, cherry_id)
        t0_ms = await b63.fire_prompt_robust(page, prompt, rec, tag=f"w4p_fire_a{attempt}",
                                             expect_cherry=cherry_id)
        gate = await b63.kernel_persist_gate(cherry_id, needle, t0_ms, rec, timeout=35)
        if not (gate["kernel_sid"] and gate["needle_landed"]):
            t0r = await b63.fire_prompt_robust(page, prompt, rec, tag=f"w4p_refire_a{attempt}",
                                               expect_cherry=cherry_id)
            gate = await b63.kernel_persist_gate(cherry_id, needle, min(t0_ms, t0r), rec, timeout=35)
        if not (gate["kernel_sid"] and gate["needle_landed"]):
            retries.append({"attempt": attempt, "fail": "persist gate",
                            "gate": {k: gate.get(k) for k in ("kernel_sid", "needle_landed")}})
            continue
        kernel_sid = gate["kernel_sid"]
        b63.own(kernel_sid)
        own_ids.append(kernel_sid)
        children = await wait_children_busy(kernel_sid, t0_ms, 70, min_task=n_task)
        for c in children:
            b63.own(c["id"])
            own_ids.append(c["id"])
        if len(children) >= n_task:
            retries.append({"attempt": attempt, "children_n": len(children), "ok": True})
            return {"ok": True, "cherry_id": cherry_id, "kernel_sid": kernel_sid, "t0_ms": t0_ms,
                    "children": children, "needle": needle, "nonce": nonce, "own_ids": own_ids}
        retries.append({"attempt": attempt, "kernel_sid": kernel_sid, "children_n": len(children),
                        "ok": False})
        await asyncio.sleep(3)
    return {"ok": False, "own_ids": own_ids}


async def wait_children_busy(kernel_sid, t0_ms, deadline_s, min_task):
    deadline = time.monotonic() + deadline_s
    children = []
    while time.monotonic() < deadline:
        children = wlib.core_children(kernel_sid, t0_ms)
        if len([c for c in children if c["id"] in wlib.core_busy_ids()]) >= min_task:
            return children
        await asyncio.sleep(1.5)
    return children


async def ready_gate_n(page, stop_ids, our_cherry, deadline_s):
    deadline = time.monotonic() + deadline_s
    samples = []
    want = max(2, len(stop_ids))
    while time.monotonic() < deadline:
        busy_n = len([i for i in stop_ids if i in wlib.core_busy_ids()])
        try:
            mb = await ev(page, b63.MB_JS, timeout_ms=15000)
        except Exception:  # noqa: BLE001
            mb = {}
        n_blocks = len(b63.our_blocks(mb, our_cherry))
        samples.append({"t": round(time.time()), "busy": busy_n, "blocks": n_blocks,
                        "pause": bool(mb.get("pauseBtn"))})
        if busy_n >= want and n_blocks >= want and mb.get("pauseBtn"):
            return True, samples
        await asyncio.sleep(1.0)
    return False, samples


async def run_fire(page, rec):
    t_dev0 = os.path.getsize(DEV) if os.path.exists(DEV) else 0
    # ---- 隔离：整页 reload 清历史 watcher ----
    try:
        t0b = await ev(page, "performance.timeOrigin", timeout_ms=8000)
        await page.reload(timeout=60000, wait_until="domcontentloaded")
        await asyncio.sleep(RELOAD_SETTLE_S)
        t0a = await ev(page, "performance.timeOrigin", timeout_ms=8000)
        rec["reload"] = {"timeOrigin_changed": bool(t0b != t0a)}
        await wlib.install_trust_probe(page)
    except Exception as e:  # noqa: BLE001
        rec["reload"] = {"err": str(e)[:160]}
    st = await prepare(page, require_target_session=False)
    rec["prepare"] = st
    if not st.get("ok"):
        rec["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
        return
    await wlib.install_trust_probe(page)
    rec["i7"] = {"dev_window": ensure_dev_window_visible()}

    setup = await setup_scenario(page, rec, N_TASK)
    if not setup.get("ok"):
        rec["verdict"] = "当前不可判定：场景 setup 未就绪（子代理未拉起）"
        return
    cherry_id = setup["cherry_id"]
    kernel_sid = setup["kernel_sid"]
    children = setup.get("children") or []
    stop_ids = [c["id"] for c in children]
    rec["task_children"] = [{"id": c["id"]} for c in children]

    # ---- gov 子（各配置均 +1，对应「N 子 + gov」）----
    l0 = wlib.ledger_count()
    gov_child = None
    for attempt in (1, 2):
        cand, gov_sub_id = await b63.submit_gov_child(kernel_sid, l0, rec, attempt)
        if not cand:
            continue
        t_b = time.monotonic()
        while time.monotonic() - t_b < 45:
            if cand in wlib.core_busy_ids():
                break
            await asyncio.sleep(2)
        if cand in wlib.core_busy_ids():
            gov_child = cand
            b63.own(cand)
            break
    rec["gov_child"] = gov_child
    if not gov_child:
        rec["verdict"] = "当前不可判定：治理子会话未能建立"
        return
    stop_ids = stop_ids + [gov_child]
    rec["stop_ids"] = stop_ids

    our_cherry = await b63.resolve_our_cherry(stop_ids, 60)
    rec["our_cherry_ids"] = sorted(our_cherry)
    rec["scenario_children_n"] = len(our_cherry)
    if len(our_cherry) < len(stop_ids):
        rec["verdict"] = f"当前不可判定：cherry 映射不足（{len(our_cherry)}/{len(stop_ids)}）"
        return

    ok, gate = await ready_gate_n(page, stop_ids, our_cherry, READY_GATE_S)
    rec["ready_gate_tail"] = gate[-4:]
    if not ok:
        rec["verdict"] = f"当前不可判定：场景未就绪 {gate[-1] if gate else {}}"
        return

    # ---- 装 watcher（点击前；pre 必须 conv=False）----
    watch = await ev(page, L.WATCH_JS.replace("__OUR__", json.dumps(sorted(our_cherry)))
                     .replace("__ABLATE__", "0"), timeout_ms=15000)
    rec["watch_install"] = watch
    if watch.get("pre", {}).get("conv"):
        rec.setdefault("notes", []).append("点击前 pred.conv=True（基线异常）")

    click_pnow = await ev(page, "performance.now()", timeout_ms=8000)
    click_wall = time.time()
    from pw_e2lib import click_rect_of
    click = await click_rect_of(page, b63.FIND_PAUSE_JS_LOCAL)
    rec["click"] = {"result": click, "pnow": click_pnow, "wall": click_wall}
    log(f"[w4p] stop clicked pnow={click_pnow:.0f} wall={click_wall:.3f} n_task={N_TASK}")

    # ---- MB-2 采样（短窗；streak>=2 即退）----
    conv_samples = []
    streak = 0
    window_end = time.monotonic() + SAMPLE_WINDOW_S
    while time.monotonic() < window_end:
        dt = round(time.time() - click_wall, 3)
        try:
            s = await ev(page, b63.MB_JS, timeout_ms=8000)
            conv, faces = b63.mb_converged(s, our_cherry)
            conv_samples.append({"dt": dt, "converged": bool(conv), "running": faces["running"],
                                 "stopping": faces["stopping"], "active": faces["active"],
                                 "terminal": faces["terminal"]})
            streak = streak + 1 if conv else 0
        except Exception as e:  # noqa: BLE001
            rec.setdefault("notes", []).append(f"sample err {type(e).__name__}")
        if streak >= 2:
            break
        await asyncio.sleep(0.08)
    t_conv = b63.judge_mb2(conv_samples)
    rec["mb2_samples_n"] = len(conv_samples)
    rec["mb2_samples_tail"] = conv_samples[-4:]

    # ---- 读回 watcher ----
    wr = await ev(page, L.WATCH_READ_JS, timeout_ms=10000)
    rec["watch_read"] = {k: v for k, v in (wr or {}).items() if k != "samples"}

    # ---- O1 增量帧解析 + 分解 ----
    frames = parse_frames_from(t_dev0)
    lo = lsec_epoch(click_wall)
    within = [f for f in frames if f["child"] in our_cherry and lo - 1 <= f["tod"] <= lo + 25]
    rec["c2_frames"] = [{"rel_s": round(f["tod"] - lo, 4), "child": (f["child"] or "")[-8:],
                         "terminal": f["terminal"]} for f in within]

    decomp = {"_click_pnow": click_pnow}
    flip_pnow = (wr or {}).get("first")
    if flip_pnow is not None and t_conv is not None:
        flip_rel = round((flip_pnow - click_pnow) / 1000.0, 4)
        decomp["calibrated_t_conv_s"] = flip_rel
        decomp["old_label_t_conv_s"] = t_conv
        decomp["probe_label_offset_s"] = round(flip_rel - t_conv, 4)
        decomp["watch_max_tick_gap_s"] = round(((wr or {}).get("maxGap") or 0) / 1000.0, 4)
        c2 = [f["rel_s"] for f in rec["c2_frames"] if f["rel_s"] <= flip_rel + 1.0]
        if c2:
            decomp["t0_c2_last_frame_rel_s"] = max(c2)
            decomp["product_flip_from_c2_s"] = round(flip_rel - max(c2), 4)
        marks = (wr or {}).get("marks") or []
        decomp["marks_rel_click"] = [
            {"rel_s": round((m["pnow"] - click_pnow) / 1000.0, 3), "run": m["running"],
             "stop": m["stop"], "sub": m["subStop"], "act": m["act"], "conv": m["conv"]} for m in marks]
    rec["decomp"] = L._round_stats(decomp, wr, conv_samples, t_conv, our_cherry)

    # ---- 器械自检 ----
    sc = {
        "watcher_evals_gt0": bool((wr or {}).get("evals", 0) > 0),
        "pre_conv_false": not bool((watch.get("pre") or {}).get("conv")),
        "has_conv_mark": any(m.get("conv") for m in ((wr or {}).get("marks") or [])),
        "click_hit": bool((click or {}).get("hit")),
        "click_found": bool((click or {}).get("found")),
    }
    sc["all_ok"] = all(sc.values())
    rec["selfcheck"] = sc
    rec["verdict"] = "观测完成" if sc["all_ok"] else "观测完成（自检项有缺）"
    log(f"[w4p] decomp={json.dumps(rec['decomp'], ensure_ascii=False)}")
    log(f"[w4p] selfcheck={sc}")

    # ---- 收尾：中断父会话 ----
    try:
        code, _ = wlib.http_json("POST", f"{wlib.BRG}/api/session/{kernel_sid}/interrupt", {}, timeout=10)
        rec["cleanup_interrupt_http"] = code
    except Exception as e:  # noqa: BLE001
        rec["cleanup_interrupt_err"] = str(e)[:100]


async def main():
    REC = {"entry": "F20 W4' 校准探针（优化）", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "run_ts": RUN_TS, "temp": TEMP, "arm": ARM, "fire": FIRE, "task_children": N_TASK,
           "push_env": PUSH_ENV, "notes": []}
    t0 = time.time()
    threading.Thread(target=_watchdog_exit, args=(HARD_EXIT_S,), daemon=True, name="w4p-watchdog").start()
    try:
        await asyncio.wait_for(_guarded(REC), timeout=HARD_EXIT_S - 5)
    except asyncio.TimeoutError:
        REC["verdict"] = "中止：单次调用超时（§4.16 v32）"
    except Exception as e:  # noqa: BLE001
        REC["verdict"] = f"异常中止 {type(e).__name__}: {str(e)[:160]}"
    REC["elapsed_s"] = round(time.time() - t0, 1)
    p = wlib.save(f"w6Lp_{RUN_TS}", REC)
    d = REC.get("decomp") or {}
    print(json.dumps({"verdict": REC.get("verdict"), "temp": TEMP, "arm": ARM, "fire": FIRE,
                      "n_task": N_TASK, "push_env": PUSH_ENV,
                      "calibrated_t_conv": d.get("calibrated_t_conv_s"),
                      "old_label": d.get("old_label_t_conv_s"),
                      "product_flip": d.get("product_flip_from_c2_s"),
                      "selfcheck_all_ok": (REC.get("selfcheck") or {}).get("all_ok"),
                      "elapsed_s": REC["elapsed_s"], "out": p}, ensure_ascii=False))


SKIP_LOCK = os.environ.get("W4P_SKIP_LOCK", "") == "1"


async def _guarded(REC):
    async def _body():
        if not b63.ports_selfcheck(REC):
            REC["verdict"] = "当前不可判定：端口自检不符"
            return
        async with pw_connect() as w:
            await run_fire(w.page, REC)

    if SKIP_LOCK:
        # 外层（w4prime_boot.py）已持有 cdp_lock（跨「重启+冷首发」保证冷态归属 A）；
        # 本进程不重复取锁（同 owner 会自阻）。
        await _body()
        return
    async with cdp_lock("f20_w4prime", expected_seconds=600, note="F20 W4' 核心联合复验"):
        await _body()


if __name__ == "__main__":
    asyncio.run(main())
