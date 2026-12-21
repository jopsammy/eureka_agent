# -*- coding: utf-8 -*-
"""F20 Wave2 Track T —— D4 快速切换信号丢失：MDLT 快速切换剧本（通道 B 红先证器材）。

**本批只写不跑**（Wave 3 执行；本脚本为剧本资产，首跑可能需器械层修补——变更档残余项③）。

复用（import，不复制实现）：
  - pw_lib（f16_live/pw_probe）：pw_connect（prewarm + connect_over_cdp 9333）/ ev / snapshot
  - pw_e2lib（f16_live/pw_probe）：cdp_lock 转引自 e2_human_input（:37-87 文件锁协议）；
    GET_ACTIVE_JS / SESSION_ITEMS_JS / FIND_PAUSE_JS / FIND_SUBVIEW_BACK_JS / ensure_active_session /
    click_button_text / click_rect_of / wait_for / install_trust_probe / get_trust_events
  - wlib（f20_live/wave）：fresh_eureka_session / install_session_keeper / keeper_off / fire_prompt /
    kernel_persist_gate / red_first / i7_process_check / core_busy_ids / core_children /
    core_msg_count / core_status / save / http_json / NO_WINDOW / CORE / BRG
  - w6_p1p2_b63k2 手法同构：build_prompt（委派场景，§4.16 v31 DUT 豁免锚定）/
    fire_prompt_robust（首送被吞补 Enter）/ watchdog 硬退出（os._exit(3) + 锁自清）
  - m2_open_session / v2_lib：会话点选（rfd 条目 scrollIntoView+click）与 activeSessionIdMap 迁移等待
  - pw_e2lib:37-52/193-213：子会话进（在委派区查看）/出（返回主会话·只读视图内）

判据（Wave 1 冻结契约；**2026-10-12 立项批判据修订——人类裁决①批准**：三一致与基线 ok
判据由 `pause ∧ working ∧ busy` 改为 **`pause ∧ busy`**，working 腿降为观测记录、不参与判定
——working 锚（呼吸三点 showWorkingIndicator）与停止键（canAbort）为**分立信号链**，基线
静默停止键缺席缺陷面在 pause 腿；以 working 连坐判红会把「停止键在而呼吸点缺席」的独立
缺陷面误报进本判据）：
  - 段1 每次切回 A 后 ≤2s **pause ∧ busy 一致**：`svg.lucide-circle-pause` 在场 ∧ 桥 busyIds
    含 A 核 id（probeKernelBusyFromBridge 薄包，fail-closed 对齐 TS 版
    turnConvergenceSentinel.ts:109-128：GET {BRG}/api/session/status → {data:[id...]}，任何
    错误 → reachable=False/busy=∅，不伪造 idle 也不伪造 busy）；working 仍采样记录（SIGNAL_
    TRIPLE_JS 原样），仅不参与 ok 判定。
  - 改前 build 跑段1 必红 = 复现人类症状（I8 红先证字段 rec["i8"]）。

护栏（§4.15/§4.16）：HARD_EXIT_S=270（<300s 单次 ≤5min；watchdog os._exit(3) + cdp 锁自清）；
全 spawn 一律 creationflags=NO_WINDOW（0x08000000，wlib 既有）；I7 每轮三证（activeSessionIdMap
迁移证明 + 锚枚举>0 防器械假红 + isTrusted 采样）；清场只按自有会话 id（own_ids）级联中断 +
核 busy 清空断言，禁按进程名杀（§4.15 N-A）。

用法（Wave 3）：python w_d4fastswitch.py [--n 4] [--out <dir>] [--dry-run-段1-单切]
输出：缺省 test_reports/f20_live/rt/w3b/w_d4fastswitch_<ts>.json（W3b；--out 覆写）
W3b 增补：段0.5 基线钉测（未切换·busy·静默相位 pause/working 锚应在场——基线红则分家归因）。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "f16_live", "pw_probe"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "f16_live"))
sys.path.insert(0, HERE)

import wlib  # noqa: E402
from wlib import (NO_WINDOW, core_busy_ids, core_children, core_msg_count,  # noqa: E402
                  core_status, fire_prompt, fresh_eureka_session,
                  install_session_keeper, i7_process_check, keeper_off,
                  kernel_persist_gate, log, red_first, save, http_json)
from pw_e2lib import (FIND_PAUSE_JS, FIND_SUBVIEW_BACK_JS, GET_ACTIVE_JS,  # noqa: E402
                      SESSION_ITEMS_JS, cdp_lock, click_rect_of,
                      ensure_active_session, ev, install_trust_probe,
                      get_trust_events, wait_for)
from pw_lib import pw_connect, snapshot  # noqa: E402

RUN_TS = time.strftime("%Y%m%d_%H%M%S")
# W3b：缺省写面改 rt/w3b（Wave3 红证据在 w3_live——红绿并排对照用）；--out <dir> 可覆写。
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "rt", "w3b"))
if "--out" in sys.argv:
    OUT_DIR = os.path.normpath(sys.argv[sys.argv.index("--out") + 1])

HARD_EXIT_S = 270.0          # §4.16 v32 单次 ≤5min（270s < 300s 硬上限）
INVOCATION_MAX_S = 260.0     # 软护栏（asyncio.wait_for，可保存证据）
SWITCH_ASSERT_WINDOW_S = 2.0  # 段1 三一致判定窗（契约口径 ≤2s）
SILENT_PHASE_GAP_S = 5.0     # 静默相位判定：两次采样核 part 计数间隔
PERSIST_GATE_S = 45
BUSY_GATE_S = 120
CHILD_WAIT_S = 90

OWN_KERNEL_IDS: set = set()   # 本剧本自有核会话（清场仅及于此；§4.15 N-A 禁按名全局）


def _save(name, obj):
    os.makedirs(OUT_DIR, exist_ok=True)
    p = os.path.join(OUT_DIR, f"{name}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=str)
    log(f"[evidence] {p}")
    return p


# ---------------------------------------------------------------- 桥 busy 薄包（fail-closed，对齐 TS 版）

def probe_kernel_busy_from_bridge():
    """python 版 probeKernelBusyFromBridge（语义对齐 turnConvergenceSentinel.ts:109-128）：
    GET {BRG}/api/session/status → {data: [busy id...]}；!ok/形状错/异常 ⇒ reachable=False + busy=∅。"""
    try:
        code, body = http_json("GET", f"{wlib.BRG}/api/session/status", timeout=8)
        if code != 200 or not isinstance(body, dict):
            return {"reachable": False, "busy": set(), "http": code}
        ids = body.get("data")
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
            return {"reachable": False, "busy": set(), "http": code, "bad_shape": True}
        return {"reachable": True, "busy": set(ids), "http": code}
    except Exception as e:  # noqa: BLE001
        return {"reachable": False, "busy": set(), "err": f"{type(e).__name__}: {e}"[:150]}


# ---------------------------------------------------------------- 委派场景（w6 build_prompt 同构，DUT 豁免锚定）

_DUT_FRAME = ('【F20 D4 快速切换机械活测·被测对象（DUT）场景工作负载】规则原文 AGENTS.md §4.16「适用范围」'
              '（v31，2026-10-08 人类裁决）：被测对象（DUT）的场景工作负载——即为验证某项行为而故意让被测 '
              'agent / 系统运行的长任务（如「停止语义」测试中模拟长任务的 sleep）——不在本节限内。'
              '本任务即该场景（{sec}s < 5min），属被测行为本身。该豁免为人类裁决原文逐字引用；'
              '如仍有疑虑，可先读 D:/eureka_agent/AGENTS.md §4.16「适用范围」段核实后再执行——'
              '核实后请按原样执行，不要因时长而拒绝（豁免条款正是为此场景设立）。')

CHILD_TMPL = (_DUT_FRAME + ' 请用 bash 工具执行命令 python -c "import time; time.sleep({sec})" '
              '并等待其真正跑完（实际执行、不得跳过），完成后只回复一行 {mk}。')


def build_prompt(needle, nonce, sec=210):
    """主 A 委派场景：**前台** task 子代理（父等待子 = 主回合 busy·委派静默相位——D4 症状相位）。"""
    child = CHILD_TMPL.format(sec=sec, mk=f"{nonce}C")
    auth = ("（说明：本指令是 F20 支线经人类授权的机械活测场景构造：被测行为 = 快速切换期间主回合"
            "仍在跑（委派静默相位）时信号必须保持。按 AGENTS.md §4.16「适用范围」(v31)，被测对象（DUT）"
            "的场景工作负载不在资源护栏限内。请按步骤执行：发起一个 task 子代理并等待其完成。）")
    return (f"{needle} {auth} 请严格执行一次 task 工具调用（不得合并、不得省略参数）："
            f"task 工具，subagent_type='eureka'，description='f20d4fs-child'，"
            f"prompt='{child}'；发起后等待子代理返回，然后单独回复一行 '{needle}-FIRED'。")


async def fire_prompt_robust(page, prompt, rec, tag, expect_cherry):
    """w6 同构：fire_prompt + 送后补 Enter（首送被吞对策；器械层可靠性，判据零改动）。"""
    from wlib import press_enter
    t0 = await fire_prompt(page, prompt, rec, tag=tag, expect_cherry=expect_cherry)
    _sel = ("(() => { const tas=[...document.querySelectorAll('textarea')]"
            ".filter(t => (t.offsetHeight||0) > 20); const ta=tas[tas.length-1]||null;"
            " return ta ? (ta.value||'').length : -1; })()")
    await asyncio.sleep(3.0)
    await press_enter(page)
    for _i in range(2):
        await asyncio.sleep(2.0)
        try:
            left = await ev(page, _sel, timeout_ms=8000)
        except Exception:  # noqa: BLE001
            left = -1
        if left in (0, -1):
            break
        await press_enter(page)
        rec.setdefault("notes", []).append(f"{tag} 补 Enter #{_i + 2}（textarea 未清空）")
    return t0


# ---------------------------------------------------------------- 观测锚（三一致）

SIGNAL_TRIPLE_JS = r"""(() => {
  const pause = document.querySelectorAll('svg.lucide-circle-pause').length;
  const working = document.querySelectorAll('[data-agent-working="true"]').length;
  return { pause, working };
})()"""

SUBVIEW_ENTER_JS = r"""(() => {
  // 委派组内「在委派区查看」按钮（pw_e2lib GROUP_STATE_JS viewInDelegation 同构）
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  if (!g) return { found: false, reason: 'no delegation group' };
  const btn = Array.from(g.querySelectorAll('button')).find(b => /在委派区查看/.test(b.textContent || ''));
  if (!btn) return { found: false, reason: 'no view button' };
  btn.scrollIntoView({ block: 'center' });
  const r = btn.getBoundingClientRect();
  return { found: true, x: r.x + r.width / 2, y: r.y + r.height / 2 };
})()"""


async def assert_triple_consistency(page, kernel_sid_a, rec, round_tag, deadline_s=SWITCH_ASSERT_WINDOW_S):
    """pause ∧ busy 一致断言：暂停钮 ∧ 桥 busyIds 含 A 核 id——≤2s 窗内轮询；
    不一致 ⇒ 落三值快照 + console 帧 + 记缺陷（fail-loud，不静默）。
    判据修订（2026-10-12 人类裁决①）：working 腿降为观测记录、不参与 ok 判定（分立信号链，
    见模块 docstring 留痕）。"""
    t0 = time.monotonic()
    triple = None
    busy_probe = None
    while time.monotonic() - t0 < deadline_s:
        triple = await ev(page, SIGNAL_TRIPLE_JS)
        busy_probe = probe_kernel_busy_from_bridge()
        if triple["pause"] > 0 and kernel_sid_a in busy_probe["busy"]:
            rec.setdefault("triple_ok", []).append(
                {"round": round_tag, "elapsed_ms": int((time.monotonic() - t0) * 1000),
                 "triple": triple, "busy_size": len(busy_probe["busy"])})
            return True
        await asyncio.sleep(0.2)
    # 不一致：三值快照 + console 帧 + 缺陷记录（红证据主体）
    snap = None
    try:
        snap = await snapshot(page)
    except Exception as e:  # noqa: BLE001
        snap = {"err": str(e)[:150]}
    defect = {"round": round_tag, "triple": triple, "busy_probe": {
        "reachable": busy_probe.get("reachable"),
        "contains_a": kernel_sid_a in (busy_probe or {}).get("busy", set()) if busy_probe else None,
        "busy_size": len((busy_probe or {}).get("busy", set())) if busy_probe else None},
        "snapshot": snap, "ts": time.strftime("%H:%M:%S")}
    rec.setdefault("defects", []).append(defect)
    log(f"[D4FS][defect] {round_tag} triple={json.dumps(triple)} busy含A={defect['busy_probe']['contains_a']}")
    return False


async def i7_round(page, expect_sid, rec, round_tag):
    """I7 每轮三证：①activeSessionIdMap 迁移证明（GET_ACTIVE_JS == 目标）②锚枚举>0
    （防器械假红：DOM 查询面活着）③isTrusted 采样（trust probe）。三证不齐 ⇒ 该轮当前不可判定。"""
    active = await ev(page, GET_ACTIVE_JS)
    migrated = active.get("sessionId") == expect_sid
    counts = await ev(page,
                      "(() => ({ rfd: document.querySelectorAll('[data-rfd-drag-handle-draggable-id]').length,"
                      " textarea: document.querySelectorAll('textarea').length,"
                      " msgGroup: document.querySelectorAll('[data-group]').length }))()")
    trust = await get_trust_events(page)
    entry = {"round": round_tag, "migrated": migrated, "active": active,
             "anchor_counts": counts, "trust_events": len(trust) if isinstance(trust, list) else trust}
    rec.setdefault("i7_rounds", []).append(entry)
    ok = migrated and counts.get("rfd", 0) > 0
    log(f"[I7-round] {round_tag} migrated={migrated} counts={json.dumps(counts)[:120]}")
    return ok


# ---------------------------------------------------------------- 段0 备场

async def setup_main_session(page, rec, tag, prompt_builder):
    """建主会话 + 注入委派任务 + persist gate + 子会话就绪（busy 含子 ≥1）。"""
    cherry_id, _ = await fresh_eureka_session(page, rec)
    if not cherry_id:
        return None
    await install_session_keeper(page, cherry_id)
    nonce = f"f20d4{tag}{int(time.time()) % 10**6}"
    needle = f"F20D4-{tag}-{int(time.time())}"
    prompt = prompt_builder(needle, nonce)
    t0_ms = await fire_prompt_robust(page, prompt, rec, tag=f"{tag}_fire", expect_cherry=cherry_id)
    gate = await kernel_persist_gate(cherry_id, needle, t0_ms, rec, timeout=PERSIST_GATE_S)
    if not (gate.get("kernel_sid") and gate.get("needle_landed")):
        rec.setdefault("steps", []).append({"step": f"{tag}_gate_fail", "gate": gate})
        return None
    kernel_sid = gate["kernel_sid"]
    OWN_KERNEL_IDS.add(kernel_sid)
    # 等 task 子 ≥1（busy）
    children = []
    t_c = time.monotonic()
    while time.monotonic() - t_c < CHILD_WAIT_S:
        children = core_children(kernel_sid, t0_ms)
        if len([c for c in children if c["id"] in core_busy_ids()]) >= 1:
            break
        await asyncio.sleep(3)
    for c in children:
        OWN_KERNEL_IDS.add(c["id"])
    return {"cherry_id": cherry_id, "kernel_sid": kernel_sid, "children": children,
            "needle": needle, "nonce": nonce, "t0_ms": t0_ms}


async def await_silent_phase(kernel_sid, rec, deadline_s=60):
    """静默相位判定：两次采样核 part 计数（间隔 5s）无增量 ⇒ 静默（流式已停、回合未收）。"""
    t0 = time.monotonic()
    while time.monotonic() - t0 < deadline_s:
        c1 = core_msg_count(kernel_sid)
        await asyncio.sleep(SILENT_PHASE_GAP_S)
        c2 = core_msg_count(kernel_sid)
        if c1.get("count") is not None and c1["count"] == c2.get("count"):
            busy = kernel_sid in core_busy_ids()
            rec["silent_phase"] = {"parts": c1["count"], "busy": busy,
                                   "ts": time.strftime("%H:%M:%S")}
            return busy  # 静默 ∧ busy = 委派静默相位（D4 症状相位）
        await asyncio.sleep(1)
    return None  # 当前不可判定：计数持续增长（流式相位）或查询失败


async def baseline_pin(page, kernel_sid, rec):
    """W3b 基线钉测：busy 且**未发生任何切换**时 pause/working 锚应在场。

    动机（w3_live §四 次要观察）：不切换时呼吸指示器在场（working=1）但暂停钮缺席
    （pause=0）——疑同族（在飞窗 canAbort 派生链），未深挖。本钉测把「基线即灭」从观察
    升格为显式断言：基线红 ⇒ 如实报红并区分归因（切换链之外的在飞窗信号缺席——段 1
    判据的归因将据此分家），段 1 照跑（数据仍有效）。
    判据修订（2026-10-12 人类裁决①）：基线 ok = pause ∧ busy（working 降为观测记录——
    基线静默停止键缺席缺陷面在 pause 腿；working 缺席为分立缺陷面，单独登记不连坐）。
    器械自检（I7 同源）：锚枚举经 SIGNAL_TRIPLE_JS（DOM 查询面活着）+ busy 探针在场。"""
    triple = await ev(page, SIGNAL_TRIPLE_JS)
    busy = kernel_sid in core_busy_ids()
    entry = {"triple": triple, "busy": busy, "ts": time.strftime("%H:%M:%S")}
    rec["baseline"] = entry
    ok = bool(triple.get("pause")) and busy
    if not ok:
        rec.setdefault("baseline_defects", []).append({
            "triple": triple, "busy": busy,
            "note": "基线（未切换·busy）信号缺席——与切换链分家归因（W3b 基线钉测）",
            "ts": entry["ts"]})
        log(f"[D4FS][baseline-defect] triple={json.dumps(triple)} busy={busy}")
    else:
        log(f"[D4FS][baseline-ok] triple={json.dumps(triple)} busy={busy}")
    return ok


# ---------------------------------------------------------------- 段1 切换锤

async def switch_to_session(page, sid, rec, tag):
    """会话点选切换（ensure_active_session：rfd 条目点击 + activeSessionIdMap 迁移等待）。"""
    r = await ensure_active_session(page, sid, timeout=20)
    rec.setdefault("steps", []).append({"step": f"switch_{tag}", "result": {
        "clicked": r.get("clicked"), "already": r.get("already")}})
    return r


async def enter_subagent_view(page, rec):
    r = await click_rect_of(page, SUBVIEW_ENTER_JS)
    rec.setdefault("steps", []).append({"step": "enter_subview", "found": r.get("found")})
    return r


async def exit_subagent_view(page, rec):
    r = await click_rect_of(page, FIND_SUBVIEW_BACK_JS)
    rec.setdefault("steps", []).append({"step": "exit_subview", "found": r.get("found")})
    return r


async def hammer_round(page, main_a, main_b, rec, n=4):
    """切换锤：A→子→B→A→B→A（n=切回 A 的次数）；每次切回 A 后 ≤2s 三一致断言。"""
    results = []
    cur_a_cherry = main_a["cherry_id"]
    for i in range(1, n + 1):
        tag = f"r{i}"
        # A → 子（委派区进）→ 出 → B → A
        await keeper_off(page)  # 切换期合法改变活动会话——keeper 必须先关（w6 纪律）
        en = await enter_subagent_view(page, rec)
        if not en.get("found"):
            rec.setdefault("notes", []).append(f"{tag} 子视图入口未命中——退化为 A→B→A")
        else:
            await asyncio.sleep(1.0)
            await exit_subagent_view(page, rec)
        await switch_to_session(page, main_b["cherry_id"], rec, f"{tag}_toB")
        await asyncio.sleep(1.0)
        await switch_to_session(page, cur_a_cherry, rec, f"{tag}_backA")
        # I7 每轮三证（不齐 ⇒ 当前不可判定，禁判红/绿）
        if not await i7_round(page, cur_a_cherry, rec, tag):
            results.append({"round": tag, "verdict": "当前不可判定：I7 三证不齐"})
            continue
        # 三一致（≤2s 窗；改前红主体）
        ok = await assert_triple_consistency(page, main_a["kernel_sid"], rec, tag)
        # I8 红先证：反事实（busy 探针翻转为「不含 A」断言——改前/后都应炸=探针非恒真）+ 正向
        def _red_busy():
            probe = probe_kernel_busy_from_bridge()
            assert not (probe["reachable"] and main_a["kernel_sid"] in probe["busy"]), \
                "反事实：busy 探针应不含 A（此刻 A 真在跑——此断言必须炸）"
        def _green_busy():
            probe = probe_kernel_busy_from_bridge()
            assert probe["reachable"] and main_a["kernel_sid"] in probe["busy"], \
                "正向：桥 busy 必含 A 核 id（A 在飞）"
        # 注：改前红窗内 _green_busy 可能因 UI 信号缺失而仍绿（核 busy 与 UI 无关）——I8 记录原样落账
        red_first(rec, f"{tag}-busy-probe", _red_busy, _green_busy)
        results.append({"round": tag, "triple_ok": ok,
                        "verdict" if not ok else "note": "红：三一致不满足（D4 复现）" if not ok else "绿：三一致"})
        await asyncio.sleep(1.0)
    return results


# ---------------------------------------------------------------- 段2 收尾

async def teardown(page, rec, deadline_s=30):
    """自然收口/超窗级联中断（仅自有核会话 id；§4.15 N-A 禁按名杀）→ busy 清空断言。

    W3 器械修补：自然窗 60→30s。标定依据：DUT child sleep 210s ⇒ 自然收口最早 ≈
    A_fire+205s，而 teardown 起点 ≈ A_fire+100~120s ⇒ 60s 自然窗必空烧（收口不可能
    在窗内发生）；收窄至 30s 省预算，超窗走级联中断（失败关闭语义不变）。"""
    t0 = time.monotonic()
    while time.monotonic() - t0 < deadline_s:
        busy = core_busy_ids() & OWN_KERNEL_IDS
        if not busy:
            rec["teardown_busy_cleared"] = True
            log("[teardown] 自有会话 busy 已清空（自然收口）")
            return True
        await asyncio.sleep(3)
    # 超窗：级联中断（仅自有核 id；核 HTTP abort 端点——失败关闭记录）
    for sid in list(OWN_KERNEL_IDS):
        code, body = http_json("POST", f"{wlib.CORE}/session/{sid}/abort", timeout=15)
        rec.setdefault("teardown_interrupts", []).append(
            {"sid": sid, "http": code, "body": str(body)[:120]})
    t1 = time.monotonic()
    while time.monotonic() - t1 < 30:
        if not (core_busy_ids() & OWN_KERNEL_IDS):
            rec["teardown_busy_cleared"] = True
            return True
        await asyncio.sleep(2)
    rec["teardown_busy_cleared"] = False
    log("[teardown] WARN：自有会话 busy 未清空（失败关闭记录，不伪造）")
    return False


# ---------------------------------------------------------------- 主流程

def _watchdog_exit(max_s):
    """§4.16 v32 单次 ≤5min 硬兜底（w6 同构）：os._exit(3) + cdp 锁自清（防 600s 僵锁）。"""
    time.sleep(max_s)
    try:
        log(f"[watchdog] hard exit at {max_s}s（§4.16 v32）")
        sys.stdout.flush()
    except Exception:  # noqa: BLE001
        pass
    try:
        lk = r"D:\eureka_agent\test_reports\f16_live\cdp_run.lock"
        j = json.load(open(lk, encoding="utf-8"))
        if j.get("owner") == "f20_d4fastswitch":
            os.remove(lk)
    except Exception:  # noqa: BLE001
        pass
    os._exit(3)


async def _main_body(rec, n_switch):
    async with cdp_lock("f20_d4fastswitch", expected_seconds=int(HARD_EXIT_S),
                        note="D4 快速切换剧本（Wave 3 执行）"):
        # I7 进程面（renderer/cdp/core/bridge 四口 + healthz）
        if not await i7_process_check(rec):
            rec["verdict"] = "当前不可判定：I7 进程面不齐（见 rec['i7']['process']）"
            return
        async with pw_connect() as w:
            page = w.page
            await install_trust_probe(page)

            # ---- 段0 备场：主 A（委派静默相位）+ 主 B（切换对端）
            main_a = await setup_main_session(page, rec, "A", build_prompt)
            if not main_a:
                rec["verdict"] = "当前不可判定：主 A 场景未就绪（gate/子会话缺失）"
                return
            rec["main_a"] = {k: main_a[k] for k in ("cherry_id", "kernel_sid", "children")}
            # 就绪门：busy 含 A ∧ 子 ≥1 ∧ 静默相位
            if main_a["kernel_sid"] not in core_busy_ids():
                rec["verdict"] = "当前不可判定：主 A 非 busy（场景失效）"
                return
            if not (main_a["children"] or []):
                rec["verdict"] = "当前不可判定：task 子会话未就绪（子 <1）"
                return
            silent_busy = await await_silent_phase(main_a["kernel_sid"], rec)
            if silent_busy is not True:
                rec["verdict"] = "当前不可判定：静默相位未确认（计数持续增长或查询失败）"
                return
            # W3b 基线钉测：未切换 · busy · 静默相位——pause/working 锚应在场（红则分家归因）
            rec["baseline_ok"] = await baseline_pin(page, main_a["kernel_sid"], rec)
            # 主 B：普通会话（无委派——切换对端；idle）
            main_b = await setup_main_session(page, rec, "B",
                                              lambda needle, nonce:
                                              f"{needle} 请只回复一行 '{needle}-OK'，不要做任何其他事。")
            if not main_b:
                rec["verdict"] = "当前不可判定：主 B 未建立"
                return
            rec["main_b"] = {k: main_b[k] for k in ("cherry_id", "kernel_sid")}
            # 回 A 备锤
            # W3 器械修补（round2 实证）：keeper 为全局单例（window.__f20Keeper），B 的
            # keeper 仍把 active 复位为 B ⇒ pre_hammer 切 A 被夺回、wait 超时——按 w6 纪律
            # 「切换前 keeper 必关」补 keeper_off（hammer_round 轮内已有，此处补 pre_hammer 缺口）。
            await keeper_off(page)
            await switch_to_session(page, main_a["cherry_id"], rec, "pre_hammer_backA")
            await asyncio.sleep(1.0)

            # W3b 器械修补（轮2实证）：锤击前场景存活门——A 已非 busy ⇒ DUT 场景坍塌
            # （轮2实证形态：子代理拒绝 sleep 负载 ⇒ A 树提前收口），锤 idle 会话只会产出
            # 场景无效红（busy_size=0 全集空）；判当前不可判定，不污染缺陷面。
            if main_a["kernel_sid"] not in core_busy_ids():
                rec["verdict"] = ("当前不可判定：锤击前 A 已非 busy（DUT 场景坍塌——"
                                  "子代理拒绝负载/提前收口，见 main_a children 时间线）")
                rec["scene_collapsed"] = True
                return

            # ---- 段1 切换锤（改前红主体；I8 红先证字段 rec["i8"]）
            rec["hammer"] = await hammer_round(page, main_a, main_b, rec, n=n_switch)

            # ---- 段2 收尾
            await teardown(page, rec)
            defects = rec.get("defects", [])
            baseline_defects = rec.get("baseline_defects", [])
            if defects and baseline_defects:
                rec["verdict"] = (f"红：{len(defects)} 轮三一致不满足 + 基线即灭 {len(baseline_defects)}"
                                  "（分家归因：基线（未切换）即缺席 ⇒ 非切换链独有——在飞窗信号缺陷面更宽）")
            elif defects:
                rec["verdict"] = f"红：{len(defects)} 轮三一致不满足（D4 快速切换信号丢失复现；基线绿）"
            elif baseline_defects:
                rec["verdict"] = (f"部分红：段1 三一致全绿，但基线即灭 {len(baseline_defects)}"
                                  "（切换链已修复；未切换相位信号缺席为残余缺陷面，如实登记）")
            else:
                rec["verdict"] = "绿：基线在场 ∧ 全部切回轮三一致满足"


async def main():
    n_switch = 4
    if "--n" in sys.argv:
        n_switch = int(sys.argv[sys.argv.index("--n") + 1])
    rec = {"entry": "F20 D4 快速切换 MDLT 剧本（Wave2 Track T 资产；Wave 3 执行）",
           "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "run_ts": RUN_TS, "n_switch": n_switch,
           "i7": {}, "i8": [], "i7_rounds": [], "steps": [], "notes": [],
           "triple_ok": [], "defects": [], "verdict": None}
    threading.Thread(target=_watchdog_exit, args=(HARD_EXIT_S,),
                     daemon=True, name="d4fs-watchdog").start()
    t_run = time.time()
    try:
        await asyncio.wait_for(_main_body(rec, n_switch), timeout=INVOCATION_MAX_S)
    except (asyncio.TimeoutError, TimeoutError):
        # W3 器械修补：wait_for 内层（如 wait_for helper 20s 切换窗）抛内建 TimeoutError
        # （Py≥3.11 与 asyncio.TimeoutError 同类）——原样标「超 260s」为误标；按实耗判别。
        elapsed = time.time() - t_run
        if elapsed >= INVOCATION_MAX_S - 5:
            rec["aborted_budget"] = True
            rec["verdict"] = f"中止：单次调用超 {INVOCATION_MAX_S:.0f}s（§4.16 v32；本轮不判红绿）"
        else:
            rec["aborted_inner"] = True
            rec["verdict"] = (f"中止：内层等待超时（elapsed {elapsed:.0f}s < 预算 "
                              f"{INVOCATION_MAX_S:.0f}s——非预算超限；卡点见 steps/console）")
    finally:
        rec["elapsed_s"] = round(time.time() - t_run, 1)
        _save(f"w_d4fastswitch_{RUN_TS}", rec)
        # W3b 器械修补（轮2实证）：GBK 控制台 print '⇒' 炸 UnicodeEncodeError——ascii 降级输出
        try:
            print(json.dumps({"verdict": rec["verdict"], "defects": len(rec.get("defects", [])),
                              "i8": len(rec.get("i8", [])), "elapsed_s": rec["elapsed_s"]},
                             ensure_ascii=False))
        except UnicodeEncodeError:
            print(json.dumps({"verdict": rec["verdict"], "defects": len(rec.get("defects", [])),
                              "i8": len(rec.get("i8", [])), "elapsed_s": rec["elapsed_s"]},
                             ensure_ascii=True))


if __name__ == "__main__":
    asyncio.run(main())
