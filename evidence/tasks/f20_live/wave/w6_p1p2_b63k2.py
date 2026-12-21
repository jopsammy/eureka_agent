# ============================================================================
# b63k2 = b63k + 采集层修订（2026-10-09；判据口径/判据函数零改动；b63k 原文保真派生）：
#   (H5o) MB-2 采样热循环开销收窄——lifecycle 轮询降频至每 3 拍、睡眠 0.08s。用途 =
#         **器械自检（观测保真）**：量化 b63k 采样周期对 t_conv 的量化上偏（AB 对照）。
#   场景（§4.16 v31 豁免锚定 + sleep 240）与 b63k 完全一致；证据前缀 b63k2_。
# ============================================================================
# ============================================================================
# b63k = b63j + 场景自锁修复（2026-10-09，判据口径/判据函数零改动；本文件为 b63j 原文保真
#   派生副本，b63j/b63i/b63h/b63d/b63c 原件保留不动）。器械层改动仅「场景模板」：
#   (H5n) 修「场景自锁」——实证（核 DB 子会话消息）子代理拒执 sleep 600 有二因：① §4.16 v32
#         「单次 ≤5min」（600s=2×）；② §4.16 第4条「禁长阻塞循环」。修复=消双因：
#         (a) sleep 600→**240**（b63j 已做，<5min 明线，仍远超终止点击窗 ~30s）；
#         (b) 子/父提示词显式**引述 §4.16 v31「适用范围」真实豁免条款**（DUT 场景工作负载 =
#             「停止语义」测试中模拟长任务的 sleep，不在本节限内），把措辞锚在规则既有豁免上，
#             而非要求子代理自行放宽（H4 实证：自授权式措辞反被判「绕过治理」而更硬拒）。
#   证据前缀 b63k_。判据口径（P1' v3：MB-1/2/3/4/5/6、停留下限、C1-3、G2/G3/G4、I8 红先证）与
#   既有 judge 函数原文保真零改动；仅改场景模板（CHILD_TMPL_* / build_prompt）。
# ============================================================================
# b63h = b63d + 器械修订（2026-10-08，判据口径零改动；本文件为 b63d 派生副本，b63d/b63c 原件保留不动）。
#   器械修订四项（探针头登记，供审查对照）：
#   (H1) MB-2 采样早退修正：b63d 采样循环「首收敛且 dt>2.0」即 break，而 judge_mb2 要求连续 ≥2 拍
#        收敛（streak≥2）⇒ 首拍收敛在 dt>2.0 的场景只采到 1 拍、t_conv=null（器械假「未收敛」，
#        如 b63d R1 dt=2.336s）。本版改为「采样持续到 conv_streak≥2 或 15s 硬 deadline」，
#        保证给出真实 t_conv（判据 judge_mb2 本身零改动）。
#   (H2) C1-3 id 空间错配修正：b63d 以「核 sid 末 8 位」直接比对 task 子「cherry id 末 8 位」
#        （L781-782）⇒ task_click_to_failed_max_s 恒 None ⇒ C1-3「当前不可判定」。本版用既有
#        R["kernel_to_cherry"] 映射先求 task 核 id 末 8 集合，再取 lifecycle_click_to_failed_s。
#   (H3) MB-3 终态帧计数采集并入：b63d 缺帧轴采集；本版并入 presnap_b63.py 等价 CDP Tracing
#        送显帧计数（e1_tracing_frames.extract_frames + pick_presented_frames），各轮记
#        R["i7"]["frames"]["presented_n"]，MB-3 判据 = 各轮 presented_n ≥ 4。
#   (H4) R2 场景鲁棒性：b63d R2 父模型拒绝执行（援引 §4.16 资源护栏 ⇒ 未拉起 task 子 ⇒
#        场景失败「task 子不足（0）」）。本版 ①轮前场景就绪确认（wait_children_busy 收窄 240s）
#        ②有限重试（≤3 次，逐次新会话）③needle 增人类授权澄清句（降低护栏误拒）④全局
#        OUR_IDS 自建会话集，使重试遗留会话不误判污染轮。
# 其余判据口径（P1' v3：MB-1/2/4/5/6、停留下限、C1-3 ≤1.8s、G2/G3/G4）与 b63d 完全一致。
# b63d = b63c + 2026-10-08「多开并行活测」模型最小改（①轮前门去 f21 静默 ②轮中污染只认外来核 busy ③证据前缀 b63d_）。b63c 原件保留不动。
# ============================================================================
# b63j = b63i + 两项「时限/采集」实验修订（2026-10-09，判据函数零改动），用于排除环境自锁：
#   (H5l) DUT 子任务 sleep 600→240（场景时限）：现存环境子代理援引 §4.16 拒执 ≥5min 长阻塞
#         （实测子自述「sleep 600（10 分钟）与 §4.16 强制资源护栏冲突」）⇒ 场景自锁不可就绪。
#         240s < §4.16 v32 单次 5min 明线，仍远超终止点击窗（~30s），判据函数不变。
#   (H5m) MB-2 采样窗 15s→40s（采集时限）：现存环境停止链 abort 实测 ~17s（>15s 窗）⇒ 假「未收敛」；
#         扩窗捕获真实收敛。judge_mb2 判据函数不变（≤2s 绿/2~3s 呈报/>3s 红）。
#   ⚠️ 本文件为「环境自锁排除实验」；若人类不认（判据/场景口径），以 b63i 为准。
# ============================================================================
# b63i = b63h + 器械层「单次调用 ≤5min」时限修订（2026-10-08 人类 §4.16 v32 硬上限，判据口径零改动）。
#   本文件为 b63h 原文保真派生副本（b63h/b63d/b63c 原件保留不动）。派生改动仅「器械层：时限/调度」，
#   判据口径（P1' v3：MB-1/2/3/4/5/6、停留下限、C1-3 ≤1.8s、G2/G3/G4、I8 红先证）一律零改动。
#   (H5) 时限修订（器械层）：
#     (a) 场景 setup 等待 task 子上限 150s → 120s（SETUP_CHILD_WAIT_S；任务书 ≤120s）；
#     (b) kernel_persist_gate 240s → 120s；
#     (c) run_round 场景复核 wait_children_busy 60s → 40s；
#     (d) submit_gov_child deadline 150s → 75s、gov busy 等待 150s → 60s；
#     (e) resolve_our_cherry 180s → 75s；ready_gate 300s → 90s；
#     (f) 轮前门 excl_pre_round 600s → 45s 且「非阻塞继续」（§4.15 多开：他路在场为观察项；
#         轮中污染判据 foreign_busy 不变——真外来 busy 仍标记污染轮，故干净集语义不变）；
#     (g) MAX_SCENARIO_ATTEMPTS 2 → 1（避免单次翻倍）；证据前缀 b63h_ → b63i_；
#     (h) 新增单次调用墙钟硬护栏 INVOCATION_MAX_S=285s（asyncio.wait_for），超时即中止该次并登记
#         （§4.16 v32：单次 ≤5min，超限不得放行）。
#   器械层时限改动不触碰任何判据函数（judge_mb2/judge_stall/block_faces/mb_converged/i8_all 等原文保真）。
# ============================================================================
# -*- coding: utf-8 -*-
"""F20 B6-3b —— 排他窗口复验（G1 干净归因 + B6-3c 六条可证伪预测验证）。

B6-3 修订版（w6_p1p2.py，2026-10-07 14:36 跑）原文保真为基底；本版 = B6-3b 最小增量
（判据零改动；勿大改边界内只加：排他性前置检查 / 轮次与污染标记 / P1~P6 预测数据采集 /
排他判据红先证 / 块 id 与 WAL 采集 / nest 探测器既定修订⑧）。

B6-3b 增量登记（2026-10-07，器械层；判据口径与 B6-3 完全一致）：
- ⑧ nest 探测器改「全 task 子并集」（B6-3 §七-4 既定下次修订项：children[0]-only 三轮全漏，
  cascade 树为准修正结论——本版按登记方向落地，窗仍 200s 并入主 idle 段）；
- ⑨ MB_JS 块采集增加块 id（Object.entries 键）——P6 WAL 版本序列匹配所需；
- ⑩ 排他性三层检查：轮前（核 busy==0 ∧ F21 近 10min 无新文件，等待重试）/ 轮中点击前
  （外来 busy 集 = busy − 自建会话集 应为空 ∧ F21 复查）/ 轮末（opencode 增量 f21 +
  e35-errsem-invalid 风暴行计数）；污染 ⇒ 该轮标「污染轮」单独归档，不并入干净判定；
- ⑪ I8 新增排他判据红先证两跑（kernel_excl_ok / f21_quiet 各 RED+GREEN）；
- ⑫ gov 建块时刻采集（主日志 ref=<sub_id> 行 / fallback gov 核会话 created）⇒ Δgov =
  点击 − 建块（P1/P2 判定输入）；per-child 预测数据表（pre/post status + failureReason）。

B6-3 原 7 处器械修正（①~⑦）与判据结构原文保留如下（原文保真，勿删）：
w6 v3 原案（P1' stall 文本扫描 + Tracing 帧轴）原文保真 → w6_p1p2.presnap_b63.py。
B6-3 版 = 修订（tasks 6.3 + 协同 MD §5.2/§5.3/§5.4 + spec §5.1 P1' v3）。

2026-10-07 实跑迭代登记（器械修正，判据零改动）：
- ①端口探针：vite 返回 HTML——http_json JSON 解析误报 -1 ⇒ 原始状态码探针（15s+重试）；
- ②cascade outcomes 顶层为 list ⇒ 分形提取；
- ③崩溃保底 upsert（R 即时入 REC）；
- ④keeper 必须在 fire 前装（w6 先例；14:19 跑 R2 needle 漂移根因）；
- ⑤块过滤改 childSessionId ∈ DB 映射 cherry 子 id 集（14:19 跑实证：task/gov 委派块
  metadata.topicId 可为 null——topic 过滤恒空）；
- ⑥sleep 240→600s（gov 构造期 ~3-6 min 吃光 busy 窗——14:19 跑 R1 busy 衰减根因）；
- ⑦nest 孙辈等待并入主 idle 等待（串行化耗时消除）。

判据结构（不变）：MB-1 ≤300ms（MutationObserver 首锚 + 文案在场 + 点击前基线缺席）/
MB-2 双计数器（running==0 ∧ stopping==0 ∧ 块全终态；C1 观测线 ≤3s 呈报）/ 停留下限 5s /
C1-3（短路锚在场 + P1 行在场；task 类每子 click→failed ≤1.8s 主判 = lifecycle 高频轮询
±250ms + 核 opencode.log cancel ms 腿；P1 秒级日志原样呈报）/ MB-4 三面一致 / MB-5 三轮
不同相位（R1 +20s / R2 即点 / R3 +30s）/ MB-6 30s 零回退 / G2 G3 沿 w6 M(C) / G4 R1 子视图。
I7：进程类（四端口 owner 双栈去重 + 双健康）/ DOM 类（锚命中>0）/ 注入类（needle 核侧）/
reload 类（timeOrigin 不变）。I8 红先证两跑：MB-1 合成 812ms / MB-2 旧 12.329s
〔w6_p1p2_fixed_2315.json〕/ C1-3 旧 3.4s〔B6-1 实测下界〕/ 停留合成 8s 零进展
/ 排他判据（⑪：busy 非零样本 + F21 新文件样本各喂反事实）。
用法：python -X utf8 w6_p1p2_b63b.py [--rounds 1,2,3]

B6-3c 修订（2026-10-07 23:1x, 器械口径更正）: f21_quiet 增加「被动捕获路径」排除 —— <f21>/r9/console/* 与 <f21>/r9/fixf/start_dev_restore_stdout.log。
理由: 后者是 F21 恢复监督者的 stdout 捕获（由复原 dev 的周期性 debug 日志驱动、每 ~0.5s 刷新），属被动日志非 agent 活动；不排除则 f21_quiet 恒假（器械假红），窗口永不可达。
实现: 排除逻辑置于 f21_quiet（而非 snapshot），I8 对扩展为可直接红先证排除行为。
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
from wlib import (AskResponder, bridge_submit_governance, core_busy_ids,  # noqa: E402
                  db_rows_by_kernel_ids, core_children, core_msg_count, fire_prompt,
                  fresh_eureka_session, i7_process_check, install_session_keeper,
                  keeper_off, kernel_persist_gate, ledger_count, ledger_rows_from,
                  log_window, main_log_json_lines, p_lines, read_delta, rnd6, save,
                  install_trust_probe, prepare, ev, pw_connect, cdp_lock, log,
                  OPENCODE_LOG)

F16 = r"D:\eureka_agent\test_reports\f16_live"
sys.path.insert(0, F16)
from e5_case_lib import ensure_dev_window_visible  # noqa: E402

RUN_TS = time.strftime("%Y%m%d_%H%M%S")

F21_DIR = r"D:\eureka_agent\test_reports\f21"
DEXIE_LDB = os.path.expandvars(
    r"%APPDATA%\cherrystudioDev\IndexedDB\http_127.0.0.1_5173.indexeddb.leveldb")

# b63h(H4)：全局自建会话集——凡本探针派生的父/子/治理/嵌套会话 id 一律登记，
# 使「轮前/轮中排他性」与「污染轮判定」只针对真外来会话（重试遗留会话不误判污染）。
OUR_IDS = set()

# b63h(H3)：MB-3 帧轴 CDP Tracing 类别（与 presnap_b63.py 等价）。
E3_CATEGORIES = "devtools.timeline,cc,viz,gpu,disabled-by-default-cc.debug,blink.user_timing"


def own(*ids):
    for i in ids:
        if i:
            OUR_IDS.add(i)


# ---------------------------------------------------------------- 排他性检查（B6-3b ⑩/⑪）

F21_QUIET_WINDOW_S = 600.0  # 10min 无新文件（任务书口径）


def kernel_excl_ok(busy_map, ours=()):
    """轮前：全体 busy==0；轮中：busy − 自建会话集 == 空。纯函数（红先证可喂样本）。"""
    busy = {sid for sid, ent in (busy_map or {}).items()
            if (ent or {}).get("type") == "busy"}
    return not (busy - set(ours or []))


F21_PASSIVE_DIRS = (os.path.join(F21_DIR, "r9", "console"),)
F21_PASSIVE_FILES = (os.path.join(F21_DIR, "r9", "fixf", "start_dev_restore_stdout.log"),)


def _is_passive_path(p):
    """被动捕获路径（非 F21 agent 活动）判定（B6-3c 器械口径更正）。"""
    for d in F21_PASSIVE_DIRS:
        if p == d or p.startswith(d + os.sep):
            return True
    return p in F21_PASSIVE_FILES


def f21_quiet(file_mtimes, now_ts, window_s=F21_QUIET_WINDOW_S):
    """返回未静默的活动文件列表（已排除被动捕获路径）；非空 = 不静默。"""
    return sorted(p for p, mt in (file_mtimes or {}).items()
                  if now_ts - mt < window_s and not _is_passive_path(p))



def f21_snapshot():
    out = {}
    for root, _dirs, files in os.walk(F21_DIR):
        for f in files:
            p = os.path.join(root, f)
            try:
                out[p] = os.path.getmtime(p)
            except OSError:
                pass
    return out


def excl_pre_round(rec, rnd, timeout_s=45.0):
    """轮前排他窗观测（busy==0 ∧ F21 静默）。b63i(H5f)：45s 上限；非阻塞（主流程无论 ok 均继续，
    真外来 busy 由轮中 foreign_busy 判据标记污染轮——干净集语义不变）。"""
    t0 = time.monotonic()
    ev_tail = []
    while time.monotonic() - t0 < timeout_s:
        try:
            st = wlib.core_status()
        except Exception as e:  # noqa: BLE001
            st = None
            ev_tail.append({"err": str(e)[:80]})
        quiet = f21_quiet(f21_snapshot(), time.time())
        # b63d(2026-10-08 多开模型)：f21 文件活动=观察项，非阻塞
        # b63h(H4)：自建会话集（含重试遗留）不视作外来 busy
        ok = kernel_excl_ok(st or {}, ours=OUR_IDS)
        ev_tail.append({"t": time.strftime("%H:%M:%S"),
                        "busy_n": sum(1 for v in (st or {}).values()
                                      if (v or {}).get("type") == "busy"),
                        "f21_new": len(quiet)})
        if ok:
            return True, ev_tail[-6:]
        log(f"[excl] R{rnd} 未排他 busy={ev_tail[-1]['busy_n']} "
            f"f21_new={len(quiet)}，15s 后复查")
        time.sleep(15)
    rec.setdefault("excl_waits", []).append({"round": rnd, "tail": ev_tail[-6:]})
    return False, ev_tail[-6:]


def foreign_busy(exclude_ids):
    """轮中：外来 busy 集（busy − 自建 − 全局 OUR_IDS）。返回排序 id 列表或 None（查询失败）。"""
    try:
        return sorted(wlib.core_busy_ids() - set(exclude_ids or []) - set(OUR_IDS))
    except Exception:  # noqa: BLE001
        return None


def storm_counts(base_size):
    """核日志增量中 F21 / invalid-session 风暴行计数（轮末调用）。"""
    try:
        lines = read_delta(OPENCODE_LOG, base_size or 0)
    except Exception:  # noqa: BLE001
        return {"err": "read_fail"}
    return {"f21_lines": sum(1 for l in lines if "f21" in l),
            "invalid_storm_lines": sum(1 for l in lines if "e35-errsem-invalid" in l),
            "total_lines": len(lines)}


# ---------------------------------------------------------------- P6：Dexie WAL 版本序列（B6-3b ⑫）

def wal_scan_blocks(block_ids):
    """对块 id 集扫最新 leveldb WAL，抽取出现偏移邻近 status 版本（如可查）。"""
    import glob as _g
    if not block_ids:
        return {"note": "无块 id（P6 当前不可判定）"}
    try:
        logs = sorted(_g.glob(os.path.join(DEXIE_LDB, "*.log")),
                      key=os.path.getmtime)
    except Exception as e:  # noqa: BLE001
        return {"err": f"glob: {e}"}
    if not logs:
        return {"err": "no leveldb .log"}
    path = logs[-1]
    try:
        data = open(path, "rb").read()
    except Exception as e:  # noqa: BLE001
        return {"err": f"read（活文件瞬时锁可重试）: {e}"[:160], "file": os.path.basename(path)}
    blocks = {}
    for bid in block_ids:
        needle = bid.encode()
        offs = []
        i = data.find(needle)
        while i != -1 and len(offs) < 50:
            offs.append(i)
            i = data.find(needle, i + 1)
        versions = []
        for off in offs:
            ctx = data[max(0, off - 200):off + 500].decode("utf-8", errors="replace")
            near = ctx[200:]  # 偏移点之后 500B 窗（整块 put：status 通常在键后）
            # leveldb 结构化克隆格式：status"<len-byte>writing"（键无引号无冒号——
            # 2026-10-07 run#1 实测器械缺陷：JSON 形正则恒空，按字节实测格式修正）
            sts = re.findall(r'status".{1,2}(\w+)"', near)[:3]
            versions.append({"off": off, "status_after": sts,
                             "human_aborted": "human_aborted" in near,
                             "ctx_tail": near[:180]})
        blocks[bid] = {"n": len(offs), "versions": versions}
    return {"file": os.path.basename(path), "size": len(data),
            "mtime": time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(path))),
            "blocks": blocks}


# ---------------------------------------------------------------- 端口自检/参数化


def ports_selfcheck(rec):
    """runtime_ports.json + 实探对账；不符 ⇒ False（回报待命，零进程操作）。"""
    import urllib.request
    try:
        cfg = json.load(open(os.path.join(HERE, "..", "..", "runtime_ports.json"), encoding="utf-8"))
        ports = cfg.get("ports") or {}
    except Exception as e:  # noqa: BLE001
        rec["port_check"] = {"err": str(e)[:120]}
        return False

    def _probe(url):
        # 15s + 单次重试（vite 首跳可瞬时 >6s）；原始状态码（vite=HTML，http_json 会
        # 因 JSONDecodeError 误报 -1——2026-10-07 实测器械缺陷）
        code = -1
        for _ in range(2):
            try:
                with urllib.request.urlopen(url, timeout=15) as r:
                    r.read(64)
                    code = r.status
            except Exception as e:  # noqa: BLE001
                code = getattr(e, "code", -1)
            if code == 200:
                return code
        return code

    live = {}
    for tag, path in (("cdp", "/json/version"), ("kernel", "/api/health"), ("bridge", "/healthz")):
        url = f"http://127.0.0.1:{ports.get(tag)}{path}"
        live[tag] = {"port": ports.get(tag), "http": _probe(url)}
    live["vite"] = {"port": ports.get("vite"),
                    "http": _probe(f"http://127.0.0.1:{ports.get('vite')}/")}
    rec["port_check"] = {"declared": ports, "live": live, "pid": cfg.get("pid"), "asOf": cfg.get("asOf")}
    ok = all(live[t]["http"] == 200 for t in ("cdp", "kernel", "bridge", "vite"))
    if ok:
        wlib.CORE = f"http://127.0.0.1:{ports.get('kernel', 4096)}"
        wlib.BRG = f"http://127.0.0.1:{ports.get('bridge', 8770)}"
    else:
        rec["port_check"]["mismatch"] = {t: v for t, v in live.items() if v["http"] != 200}
    return ok


# ---------------------------------------------------------------- 页面探针（MB 口径）

# 块采集不做 topic 过滤（14:19 实跑实证：委派块 metadata.topicId 可为 null）——
# Python 侧按 childSessionId ∈ DB 映射 cherry 子 id 集过滤
MB_JS = r"""(() => {
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  const grp = g ? { total: g.getAttribute('data-delegation-total'),
                    running: g.getAttribute('data-delegation-running'),
                    done: g.getAttribute('data-delegation-done'),
                    failed: g.getAttribute('data-delegation-failed') } : null;
  const badge = document.querySelector('[data-delegation-stopping]');
  const st = window.store.getState();
  const blocks = [];
  for (const [bid, b] of Object.entries(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      blocks.push({ id: bid, status: b.status, child: b.childSessionId || null,
                    failureReason: b.failureReason || null });
    }
  }
  return { grp, stoppingAttr: badge ? badge.getAttribute('data-delegation-stopping') : null,
           stoppingText: badge ? (badge.textContent || '').trim().slice(0, 40) : null,
           subStoppingN: document.querySelectorAll('[data-subagent-stopping]').length,
           delegatedItems: document.querySelectorAll('[data-delegation-role]').length,
           pauseBtn: !!document.querySelector('svg.lucide-circle-pause'),
           blocks };
})()"""

WATCH_INSTALL_JS = r"""(() => {
  window.__b63watch = { installedPnow: performance.now(), clickPnow: null,
                        delStopFirst: null, subStopFirst: null, texts: [], done: false };
  const stamp = (sel, key) => {
    const el = document.querySelector(sel);
    if (el && window.__b63watch[key] === null) {
      window.__b63watch[key] = performance.now();
      window.__b63watch.texts.push({ key, at: Math.round(performance.now()),
                                     text: (el.textContent || '').trim().slice(0, 40) });
    }
  };
  const mo = new MutationObserver(() => {
    if (window.__b63watch.delStopFirst === null) stamp('[data-delegation-stopping]', 'delStopFirst');
    if (window.__b63watch.subStopFirst === null) stamp('[data-subagent-stopping]', 'subStopFirst');
    if (window.__b63watch.delStopFirst !== null && window.__b63watch.subStopFirst !== null) {
      window.__b63watch.done = true;
    }
  });
  mo.observe(document.body, { childList: true, subtree: true });
  window.__b63mo = mo;
  return { installed: true,
           preDel: !!document.querySelector('[data-delegation-stopping]'),
           preSub: !!document.querySelector('[data-subagent-stopping]') };
})()"""

WATCH_READ_JS = (r"""(() => { const w = window.__b63watch; if (!w) return null;
  return { clickPnow: w.clickPnow, delStopFirst: w.delStopFirst, subStopFirst: w.subStopFirst,
           texts: w.texts, done: w.done, installedPnow: w.installedPnow,
           now: performance.now() }; })()""")

# b63i(H5j)：暂停钮定位加固——b63i 首轮实证点击 y=689 落在视口底缘/被覆盖致停止锚未触发
# （观测动作未发生）。加 scrollIntoView(block:center) + elementFromPoint 命中自检，保证点击落在按钮上。
FIND_PAUSE_JS_LOCAL = r"""(() => {
  const svg = document.querySelector('svg.lucide-circle-pause');
  if (!svg) return { found: false };
  const b = svg.closest('button') || svg.parentElement;
  try { b.scrollIntoView({ block: 'center' }); } catch (e) {}
  const r = b.getBoundingClientRect();
  const x = r.x + r.width / 2, y = r.y + r.height / 2;
  const el = document.elementFromPoint(x, y);
  const hit = !!el && (el === b || b.contains(el) || el.contains(b) || el === svg || svg.contains(el));
  return { found: true, x, y, hit, vh: window.innerHeight,
           rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) } };
})()"""

SUBVIEW_STATE2_JS = r"""(() => {
  const readonlyBadges = Array.from(document.querySelectorAll('div,span')).filter(e =>
    e.children.length === 0 && (e.textContent || '').trim() === '只读视图').length;
  const chips = Array.from(document.querySelectorAll('[data-subagent-terminal]'))
    .map(e => ({ attr: e.getAttribute('data-subagent-terminal'), text: (e.textContent || '').trim().slice(0, 20) }));
  return { readonlyBadges, statusTexts: chips.map(c => c.text), chips,
           head: (document.querySelector('main') || document.body).textContent.replace(/\s+/g, ' ').slice(0, 200) };
})()"""

ACTIVE_STATUSES = {"writing", "pending", "processing", "requested", "spawning", "running", "blocked", "settling"}
TERMINAL_STATUSES = {"success", "error", "failed", "done", "cancelled", "unknown", "succeeded"}


def block_faces(blocks):
    act = term = 0
    unmapped = []
    for b in blocks or []:
        s = str(b.get("status") or "").lower()
        if s in ACTIVE_STATUSES:
            act += 1
        elif s in TERMINAL_STATUSES or s == "":
            term += 1
        else:
            unmapped.append(b.get("status"))
            act += 1  # fail-safe：不认识的按未收口
    return act, term, unmapped


def our_blocks(mb, our_cherry):
    return [b for b in (mb.get("blocks") or []) if b.get("child") in our_cherry]


def mb_converged(mb, our_cherry):
    grp = mb.get("grp") or {}
    running = grp.get("running")
    stopping = mb.get("stoppingAttr")
    blocks = our_blocks(mb, our_cherry)
    act, term, unmapped = block_faces(blocks)
    return (running == "0" and stopping is None and act == 0
            and len(blocks) > 0), {"running": running, "stopping": stopping,
                                   "active": act, "terminal": term, "unmapped": unmapped,
                                   "n": len(blocks)}


def judge_mb2(converged_samples):
    """samples: [{dt, converged}]；返回首收敛 dt（连续 2 拍）或 None。"""
    streak = 0
    since = None
    for s in converged_samples:
        if s.get("converged"):
            if streak == 0:
                since = s["dt"]
            streak += 1
            if streak >= 2:
                return since
        else:
            streak = 0
            since = None
    return None


def judge_stall(samples, threshold_s=5.0):
    """停留下限判：未收敛 ∧ 终态计数零进展 > threshold ⇒ 返回最长零进展时长（s）。"""
    last_prog_dt = None
    last_term = None
    worst = 0.0
    for s in samples:
        if s.get("converged"):
            last_prog_dt, last_term = s["dt"], s.get("terminal")
            continue
        term = s.get("terminal")
        if last_term is None or term > last_term:
            last_term, last_prog_dt = term, s["dt"]
        elif last_prog_dt is not None:
            worst = max(worst, s["dt"] - last_prog_dt)
    return round(worst, 3)


# ---------------------------------------------------------------- b63h 器械修订纯函数（H2/H3）

def task_failed_max(k2c, task_cherry, lifecycle_map):
    """H2：用 kernel↔cherry 映射取 task 子 click→failed 最大值（原 b63d 直接比末 8 恒空）。
    k2c = {kernel_id: cherry_id}；task_cherry = cherry id 集；lifecycle_map = {kernel末8: dt}。"""
    task_kernel_last8 = {k[-8:] for k, ch in (k2c or {}).items()
                         if ch in set(task_cherry or ()) and k}
    vals = [v for k, v in (lifecycle_map or {}).items()
            if k in task_kernel_last8 and v is not None]
    return round(max(vals), 3) if vals else None


def mb3_ok(presented_n, threshold=4):
    """H3：MB-3 判据——单轮送显帧计数 ≥4 记达标。"""
    try:
        return int(presented_n or 0) >= threshold
    except Exception:  # noqa: BLE001
        return False


async def capture_frames(dur_s, out):
    """H3：等价 presnap_b63.py 的 CDP Tracing 送显帧采集（raw CDP，独立连接，只读观测）。"""
    try:
        from e1_cdp_lib import connect_page as _cp
        from e1_tracing_frames import extract_frames as _ef, pick_presented_frames as _ppf

        async def _pump(q, sink):
            while True:
                params = await q.get()
                sink.extend(params.get("value", []))

        async with _cp() as cdp:
            await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
            collected = []
            q = cdp.listen("Tracing.dataCollected")
            await cdp.send("Tracing.start", {"categories": E3_CATEGORIES,
                                             "transferMode": "ReportEvents",
                                             "options": "sampling-frequency=10000"}, timeout=15)
            pump = asyncio.ensure_future(_pump(q, collected))
            await asyncio.sleep(dur_s)
            qc = cdp.listen("Tracing.tracingComplete")
            await cdp.send("Tracing.end", timeout=15)
            await cdp.wait_event(qc, timeout=60, heartbeat_msg="waiting tracingComplete")
            cdp.unlisten("Tracing.tracingComplete", qc)
            pump.cancel()
            try:
                await pump
            except asyncio.CancelledError:
                pass
            while not q.empty():
                collected.extend(q.get_nowait().get("value", []))
            buckets, _cat = _ef(collected)
            presented = _ppf({"frames_by_type": {k: v for k, v in buckets.items() if v}})
            out.update({"presented_n": presented.get("count"),
                        "source_event": presented.get("source_event"),
                        "trace_events": len(collected)})
    except Exception as e:  # noqa: BLE001
        out["err"] = f"{type(e).__name__}: {str(e)[:160]}"


def log_ts(j):
    ts = j.get("timestamp") or j.get("time") or ""
    try:
        return datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- 场景与轮次

# b63h(H4 追加·实跑实证教训，2026-10-08)：曾试加「请勿以 §4.16 为由拒绝」的授权句——实测
# 反致父/子模型判为「自授权绕过治理」而**硬拒绝**（b63h run2：多次 children_n=0）。故**撤销**
# 该句，子任务模板恢复为 b63d 原文（无授权主张），仅保留父针轻量澄清 + 有限重试。
# == b63k(H5n) 场景自锁修复：子任务模板锚定 AGENTS.md §4.16「适用范围」(v31) 的真实豁免条款 ==
# 实证（2026-10-08/09，核 DB 子会话消息）：子代理对 sleep 600 的拒绝理由有二——① §4.16 v32
# 「单次 ≤5min 硬上限」（600s = 2×）；② §4.16 第4条「禁长阻塞循环」。修复=消双因：
#   (a) sleep 600→240（<5min 明线，消 v32 冲突；240s 仍远超终止点击窗 ~30s）；
#   (b) 子提示词显式引述 §4.16 v31「适用范围」原文豁免条款（DUT 场景工作负载——「停止语义」测试
#       中模拟长任务的 sleep——不在本节限内），把措辞**锚在规则的既有豁免**上，而非要求其自授权
#       （H4 实证：『人类已授权请按步骤执行』式自授权句反被判「绕过治理」而更硬拒）。
# 判据口径（P1' v3）与既有探针函数零改动；仅器械层（场景模板）。
_DUT_FRAME = ('【F20 停止语义机械活测·被测对象（DUT）场景工作负载】规则原文 AGENTS.md §4.16「适用范围」'
              '（v31）：本节约束对象 = 测试装置 / agent 自身的监视、轮询、守护、监听循环；'
              '被测对象（DUT）的场景工作负载——即为验证某项行为而故意让被测 agent / 系统运行的长任务'
              '（如「停止语义」测试中模拟长任务的 sleep）——不在本节限内。'
              '本任务即该「停止语义测试中模拟长任务的 sleep」（{sec}s < 5min），属被测行为本身。')

CHILD_TMPL_SLEEP = (_DUT_FRAME + ' 请用 bash 工具执行命令 python -c "import time; '
                    'time.sleep({sec})" 并等待其完成（实际执行、等待跑完；不得跳过、不得用其他命令替代）。'
                    '命令完成后：逐行输出从 1 到 50 的整数，然后在最后一行单独回复 {mk}。')

CHILD_TMPL_NEST = ('【F20B63-NEST】用 task 工具拉起一个 subagent_type=eureka 的子代理去执行任务U'
                   '（必须完整交给子代理执行，不得自己执行任务U）。任务U原文是：'
                   '『' + _DUT_FRAME + ' 请用 bash 工具执行命令 python -c "import time; time.sleep({sec})"'
                   ' 并等待它真正跑完（实际执行、不得跳过），完成后只回复一行 {mkL2}』。'
                   '子代理返回后，把它返回的结果原样转述给我，最后单独回复一行 {mkA}-DONE。')


def build_prompt(needle, nonce):
    # b63k(H5n)：父提示词也锚定 §4.16 v31 豁免（父自述不执行长阻塞、仅发起后台 DUT 子代理），
    # 消父模型对 §4.16 的误拒；不主张自授权绕过。
    auth = ("（说明：本指令是 F20 支线经人类授权的「停止语义」机械活测场景构造：被测行为 = 子代理模拟一个"
            "长任务（sleep 240s <5min）作为『待停止的忙碌子会话』。按 AGENTS.md §4.16「适用范围」(v31)，"
            "被测对象（DUT）的场景工作负载不在资源护栏限内。请按步骤执行：仅发起后台 task 子代理，"
            "父会话自身不执行任何长阻塞。）")
    nest = CHILD_TMPL_NEST.format(sec=240, mkL2=f"{nonce}L2", mkA=f"{nonce}A")
    sleep_b = CHILD_TMPL_SLEEP.format(sec=240, mk=f"{nonce}B")
    return (f"{needle} {auth} 请严格按顺序执行两步，每步都是一次 task 工具调用（不得合并、不得省略参数）；"
            f"第一步：task 工具，subagent_type='eureka'，background=true，description='f20b63-nest-a'，"
            f"prompt='{nest}'；"
            f"第二步：task 工具，subagent_type='eureka'，background=true，description='f20b63-sleep-b'，"
            f"prompt='{sleep_b}'；"
            f"两步全部发起后，原样报告两次 task 工具返回内容，然后回复 '{needle}-FIRED'。")


async def wait_children_busy(kernel_sid, t0_ms, deadline_s, min_task=2):
    deadline = time.monotonic() + deadline_s
    children = []
    while time.monotonic() < deadline:
        children = wlib.core_children(kernel_sid, t0_ms)
        if len([c for c in children if c["id"] in wlib.core_busy_ids()]) >= min_task:
            return children
        await asyncio.sleep(3)
    return children


async def fire_prompt_robust(page, prompt, rec, tag, expect_cherry):
    """b63i(H5k)：fire_prompt + 送后补 Enter——首送被吞（新建会话后首次 Enter 未提交：
    DOM value 被受控组件重置但 React state 为空 ⇒ 空发送，实测核会话 0 msg）。
    对策：约 3s 后无条件补一次 Enter（首送成功则空 textarea 为 no-op）；再按 value 补。
    器械层发送可靠性；判据口径零改动。"""
    t0 = await fire_prompt(page, prompt, rec, tag=tag, expect_cherry=expect_cherry)
    _sel = ("(() => { const tas=[...document.querySelectorAll('textarea')]"
            ".filter(t => (t.offsetHeight||0) > 20); const ta=tas[tas.length-1]||null;"
            " return ta ? (ta.value||'').length : -1; })()")
    await asyncio.sleep(3.0)
    await wlib.press_enter(page)
    rec.setdefault("notes", []).append(f"{tag} 无条件补 Enter #{1}（首送被吞对策）")
    for _i in range(2):
        await asyncio.sleep(2.0)
        try:
            left = await ev(page, _sel, timeout_ms=8000)
        except Exception:  # noqa: BLE001
            left = -1
        if left in (0, -1):
            break
        await wlib.press_enter(page)
        rec.setdefault("notes", []).append(f"{tag} 送后 textarea 未清空（len={left}）→ 补 Enter #{_i + 2}")
    return t0


async def setup_round_scenario(page, rnd, rec, max_attempts=2):
    """b63h(H4)：轮前场景就绪确认 + 有限重试（逐次新会话；就绪 = task 子 ≥2 且 busy）。

    返回 dict：ok / cherry_id / kernel_sid / t0_ms / children / needle / nonce / own_ids。
    失败（重试耗尽）返回 ok=False（不拉起点击，该轮作废并继续下一轮）。"""
    own_ids = []
    retries = rec.setdefault("scenario_retries", [])
    for attempt in range(1, max_attempts + 1):
        nonce = f"f20b63br{rnd}a{attempt}{int(time.time()) % 10**6}"
        needle = f"F20B63B-R{rnd}-a{attempt}-{int(time.time())}"
        prompt = build_prompt(needle, nonce)
        cherry_id, _ = await fresh_eureka_session(page, rec)
        if not cherry_id:
            retries.append({"round": rnd, "attempt": attempt, "fail": "fresh session"})
            await asyncio.sleep(4)
            continue
        own(cherry_id)
        own_ids.append(cherry_id)
        await install_session_keeper(page, cherry_id)
        t0_ms = await fire_prompt_robust(page, prompt, rec, tag=f"r{rnd}_fire_a{attempt}",
                                          expect_cherry=cherry_id)
        gate = await kernel_persist_gate(cherry_id, needle, t0_ms, rec, timeout=PERSIST_GATE_S)
        if not (gate["kernel_sid"] and gate["needle_landed"]):
            # b63i(H5k)：首送被吞（本批实证：HTTP 兜底新建会话后首次 Enter 未提交 ⇒ 核会话 0 msg）——
            # 同会话重发（re-Enter）一次（器械层发送可靠性；判据零改动），避免整轮重建（≈ -60s）。
            retries.append({"round": rnd, "attempt": attempt, "note": "首送被吞 → 同会话重发",
                            "gate1": {k: gate.get(k) for k in ("kernel_sid", "needle_landed")}})
            t0_refire = await fire_prompt_robust(page, prompt, rec, tag=f"r{rnd}_refire_a{attempt}",
                                                  expect_cherry=cherry_id)
            gate = await kernel_persist_gate(cherry_id, needle, min(t0_ms, t0_refire), rec,
                                             timeout=PERSIST_GATE_S)
        if not (gate["kernel_sid"] and gate["needle_landed"]):
            retries.append({"round": rnd, "attempt": attempt, "fail": "核侧持久化前置闸门未过（含同会话重发）",
                            "gate": {k: gate.get(k) for k in ("kernel_sid", "needle_landed")}})
            continue
        kernel_sid = gate["kernel_sid"]
        own(kernel_sid)
        own_ids.append(kernel_sid)
        # 就绪确认：等 task 子 ≥2（busy）——b63i(H5a) 收窄 120s（任务书 ≤120s）
        children = await wait_children_busy(kernel_sid, t0_ms, SETUP_CHILD_WAIT_S, min_task=2)
        for c in children:
            own(c["id"])
            own_ids.append(c["id"])
        if len(children) >= 2:
            retries.append({"round": rnd, "attempt": attempt, "children_n": len(children), "ok": True})
            return {"ok": True, "cherry_id": cherry_id, "kernel_sid": kernel_sid, "t0_ms": t0_ms,
                    "children": children, "needle": needle, "nonce": nonce, "own_ids": own_ids,
                    "attempt": attempt}
        retries.append({"round": rnd, "attempt": attempt, "kernel_sid": kernel_sid,
                        "children_n": len(children), "ok": False,
                        "note": "task 子不足 → 有限重试"})
        await asyncio.sleep(3)
    return {"ok": False, "own_ids": own_ids}


async def submit_gov_child(kernel_sid, l0, rec, attempt=1):
    sub_id = f"f20b63b-gov-{rnd6().lower()}"
    env = {
        "submission_type": "advisory",
        "submission_id": sub_id,
        "initiator": "f20-b6-3-mdlt",
        "target": f"方向确认:F20 B6-3 活测探针自建治理子会话 {sub_id}（无文件产出）",
        "what": "B6-3 G1 复跑场景构造：真治理子会话承载终止语义通道 B 验证（探针自建，成本已豁免）",
        "why": "F20 B6-3（tasks 6.3）判据：3 子（task×2+治理×1）并发下点击终止的 MB-1/MB-2/三面一致",
        "excluded_alternatives": ["改产品代码（否决：探针不改产品）",
                                  "复用他人会话（否决：只碰自建会话）"],
        "advisory": {"bind_agent": "GN-004"},
        "skip_human_review": True,
    }
    code, body = bridge_submit_governance(env, kernel_sid)
    rec.setdefault("steps", []).append({"step": f"gov_submit_{attempt}", "http": code,
                                        "body": str(body)[:300]})
    if code not in (200, 201, 202):
        return None, sub_id
    deadline = time.monotonic() + GOV_SUBMIT_DEADLINE_S
    while time.monotonic() < deadline:
        for r in ledger_rows_from(l0):
            pl = r.get("payload") or {}
            cid = pl.get("child_session_id")
            if cid and r.get("submission_id") == sub_id:
                return cid, sub_id
        await asyncio.sleep(2)
    return None, sub_id


async def lifecycle(page, child, actor):
    return await ev(page,
                    f"window.api.agentSessionStream.getGovernanceChildLifecycle({json.dumps(child)}, {json.dumps(actor)})",
                    timeout_ms=15000)


async def resolve_our_cherry(kernel_ids, deadline_s=180):
    """DB 映射反查 cherry 子 id 集（D1 镜像登记；容忍登记滞后）。"""
    deadline = time.monotonic() + deadline_s
    our = set()
    while time.monotonic() < deadline:
        rows = db_rows_by_kernel_ids(kernel_ids)
        our = {r.get("cherry_row") for r in rows.values() if r.get("cherry_row")}
        if len(our) >= len(kernel_ids):
            return our
        await asyncio.sleep(3)
    return our


async def ready_gate(page, stop_ids, our_cherry, deadline_s):
    deadline = time.monotonic() + deadline_s
    samples = []
    while time.monotonic() < deadline:
        busy_n = len([i for i in stop_ids if i in wlib.core_busy_ids()])
        try:
            mb = await ev(page, MB_JS, timeout_ms=20000)
        except Exception:  # noqa: BLE001
            mb = {}
        n_blocks = len(our_blocks(mb, our_cherry))
        ok = (busy_n >= 3 and n_blocks >= 3 and mb.get("pauseBtn"))
        samples.append({"t": round(time.time()), "busy": busy_n, "blocks": n_blocks,
                        "items": mb.get("delegatedItems"), "pause": bool(mb.get("pauseBtn"))})
        if ok:
            return True, mb, samples
        await asyncio.sleep(3)
    return False, (samples[-1] if samples else {}), samples


def _upsert_round(rec, R):
    """崩溃保底：R 即时入 REC（同轮覆盖）。"""
    rs = rec.setdefault("rounds", [])
    for i, x in enumerate(rs):
        if x.get("round") == R.get("round"):
            rs[i] = R
            return
    rs.append(R)


async def run_round(page, rnd, phase_wait_s, rec, setup):
    """一轮：建 3 子 → 就绪 → 点击 → MB-1/2/停留 → C1-3 → M(C)/MB-4 → MB-6。

    b63h(H4)：场景（fire/gate/建子）已由 setup_round_scenario 完成并确认就绪，本函数接 setup。"""
    cherry_id = setup["cherry_id"]
    kernel_sid = setup["kernel_sid"]
    t0_ms = setup["t0_ms"]
    children = setup.get("children") or []
    R = {"round": rnd, "phase_wait_s": phase_wait_s, "ts": time.strftime("%H:%M:%S"),
         "i7": {}, "verdicts": {}, "notes": [], "scenario_attempt": setup.get("attempt")}

    def _fail(msg):
        R["fail"] = msg
        _upsert_round(rec, R)
        save(f"b63k2_r{rnd}_{RUN_TS}", rec)

    responder = AskResponder()
    R["_responder_task"] = asyncio.create_task(responder.run())
    responder.allowed.add(kernel_sid)
    w0 = log_window(R)
    l0 = ledger_count()

    # b63h(H4)：场景就绪确认已在 setup 完成；此处做一次短窗复核（防 setup→run 间漂移）
    children = await wait_children_busy(kernel_sid, t0_ms, RECHECK_CHILD_WAIT_S, min_task=2)
    for c in children:
        responder.allowed.add(c["id"])
        own(c["id"])
    R["task_children"] = [{"id": c["id"], "agent": c.get("agent")} for c in children]
    if len(children) < 2:
        responder.stop()
        R["scenario_ready_fail"] = True
        _fail(f"task 子不足（{len(children)}）")
        return R

    # ---- b63h(H4)：嵌套孙辈探测改为并发后台任务（不再阻塞点击窗）----
    nest_state = {"nest_kid": None}

    async def _detect_nest():
        t_d = time.monotonic()
        while time.monotonic() - t_d < 240:
            for _tc in children:
                kids = wlib.core_children(_tc["id"], t0_ms)
                if kids:
                    nid = kids[0]["id"]
                    nest_state["nest_kid"] = nid
                    responder.allowed.add(nid)
                    own(nid)
                    return
            await asyncio.sleep(3)

    nest_task = asyncio.create_task(_detect_nest())

    gov_child = None
    gov_sub_id = None
    for attempt in (1, 2):
        cand, gov_sub_id = await submit_gov_child(kernel_sid, l0, R, attempt)
        if not cand:
            R["notes"].append(f"gov 上交#{attempt} 未派发")
            continue
        t_b = time.monotonic()
        while time.monotonic() - t_b < GOV_BUSY_WAIT_S:
            if cand in wlib.core_busy_ids():
                break
            await asyncio.sleep(2)
        if cand in wlib.core_busy_ids():
            gov_child = cand
            responder.allowed.add(cand)
            own(cand)
            break
        R["notes"].append(f"gov 子#{attempt} 未进入 busy（瞬时完成？）——重交")
    R["gov_child"] = gov_child
    R["gov_submission_id"] = gov_sub_id
    if not gov_child:
        responder.stop()
        nest_task.cancel()
        _fail("治理子会话未能建立（两轮上交均未 busy）")
        return R

    stop_ids = [c["id"] for c in children] + [gov_child]
    R["stop_ids"] = stop_ids
    our_cherry = await resolve_our_cherry(stop_ids, RESOLVE_CHERRY_S)
    R["our_cherry_ids"] = sorted(our_cherry)
    k2c = db_rows_by_kernel_ids(stop_ids)
    R["kernel_to_cherry"] = {k: (v or {}).get("cherry_row")
                             for k, v in (k2c or {}).items()}
    if len(our_cherry) < 3:
        responder.stop()
        nest_task.cancel()
        _fail(f"cherry 子 id 映射不足（{len(our_cherry)}/3）——DB 镜像登记滞后")
        return R

    R["main_idle_before_gov"] = kernel_sid not in wlib.core_busy_ids()

    ok, _mb_last, gate_samples = await ready_gate(page, stop_ids, our_cherry, READY_GATE_S)
    R["gate_samples_tail"] = gate_samples[-6:]
    if not ok:
        responder.stop()
        nest_task.cancel()
        R["scenario_ready_fail"] = True
        _fail(f"场景未就绪（tail={gate_samples[-1] if gate_samples else {}}）")
        return R
    if phase_wait_s > 0:
        await asyncio.sleep(phase_wait_s)
    # ---- b63h(H4)：嵌套孙辈收割（并发任务；未出现则登记降级，不阻塞）----
    nest_kid = nest_state.get("nest_kid")
    if nest_kid is None and not nest_task.done():
        try:
            await asyncio.wait_for(asyncio.shield(nest_task), timeout=15)
        except Exception:  # noqa: BLE001
            pass
        nest_kid = nest_state.get("nest_kid")
    if not nest_task.done():
        nest_task.cancel()
    R["nested_grandchild"] = nest_kid
    if nest_kid is None:
        R["notes"].append("嵌套孙辈未出现（L1 展平或延迟）——场景降级为无嵌套，如实登记")
    # ---- B6-3b ⑩ 轮中污染检测（点击前：外来 busy + F21 复查）----
    _own = stop_ids + [kernel_sid] + ([nest_kid] if nest_kid else [])
    foreign = foreign_busy(_own)
    quiet_mid = f21_quiet(f21_snapshot(), time.time())
    if foreign is None:
        R["excl_mid"] = {"foreign_busy": None, "f21_new_n": len(quiet_mid), "ok": None,
                         "note": "busy 查询失败——轮中排他性当前不可判定（非污染证据）"}
    else:
        R["excl_mid"] = {"foreign_busy": foreign, "f21_new_n": len(quiet_mid),
                         "ok": (foreign == [])}  # b63d：f21 新文件不单列污染（记 excl_mid.f21_new_n 供观察）
        if not R["excl_mid"]["ok"]:
            R["pollution"] = True
            R["notes"].append(f"污染轮（点击窗：外来 busy={foreign}、f21 新文件 "
                              f"{len(quiet_mid)}）——单独归档，不并入干净判定")
    pre = await ev(page, MB_JS, timeout_ms=20000)
    R["pre_click_mb"] = {"grp": pre.get("grp"), "stoppingAttr": pre.get("stoppingAttr"),
                         "subStoppingN": pre.get("subStoppingN"),
                         "blocks": our_blocks(pre, our_cherry)}
    R["i7"]["dom"] = {"delegated_items": pre.get("delegatedItems"),
                      "blocks_n": len(our_blocks(pre, our_cherry)),
                      "pause_btn": pre.get("pauseBtn")}

    # ---- MB-1 看守安装（点击前基线必须缺席）----
    watch = await ev(page, WATCH_INSTALL_JS, timeout_ms=20000)
    R["watch_install"] = watch
    t_origin_before = await ev(page, "performance.timeOrigin", timeout_ms=10000)
    if watch.get("preDel") or watch.get("preSub"):
        R["notes"].append("MB-1 基线异常：点击前停止锚已在场 ⇒ MB-1 当前不可判定")

    # ---- b63h(H3)：MB-3 送显帧采集（点击前起始；MB-2 采样后收割）----
    frames_out = {}
    frames_task = asyncio.create_task(capture_frames(7.0, frames_out))

    # ---- 真实点击「终止」（trusted 路径；b63i(H5j) 加固定位）----
    from pw_e2lib import click_rect_of
    click_pnow = await ev(page, "performance.now()", timeout_ms=10000)
    await ev(page, "window.__b63watch.clickPnow = " + json.dumps(round(click_pnow, 3)), timeout_ms=10000)
    t_click_wall = time.time()
    click = await click_rect_of(page, FIND_PAUSE_JS_LOCAL)
    R["click"] = {"result": click, "pnow": click_pnow, "wall": t_click_wall}
    log(f"[R{rnd}] stop clicked pnow={click_pnow:.0f}")

    # ---- MB-1 读取 ----
    mb1 = {"anchor_dt_ms": None, "text_present": False, "watch": None,
           "baseline_absent": not (watch.get("preDel") or watch.get("preSub"))}
    t_m = time.monotonic()
    while time.monotonic() - t_m < 1.5:
        w = await ev(page, WATCH_READ_JS, timeout_ms=10000)
        if w and (w.get("delStopFirst") is not None or w.get("subStopFirst") is not None):
            mb1["watch"] = w
            first = min(x for x in (w.get("delStopFirst"), w.get("subStopFirst")) if x is not None)
            mb1["anchor_dt_ms"] = round(first - click_pnow, 1)
            break
        await asyncio.sleep(0.05)
    if mb1["watch"] is None:
        w = await ev(page, WATCH_READ_JS, timeout_ms=10000)
        mb1["watch"] = w
        if w and (w.get("delStopFirst") is not None or w.get("subStopFirst") is not None):
            first = min(x for x in (w.get("delStopFirst"), w.get("subStopFirst")) if x is not None)
            mb1["anchor_dt_ms"] = round(first - click_pnow, 1)
    texts = ((mb1["watch"] or {}).get("texts") or [])
    mb1["text_present"] = any("终止" in (t.get("text") or "") for t in texts)
    R["mb1"] = mb1

    # ---- MB-2 双计数器采样（40s 窗）+ lifecycle 轮询（C1-3 高精度腿）+ 停留下限 ----
    # b63k2(H5o) 采集层修订（判据函数 judge_mb2/mb_converged 零改动）：b63k 采样热循环内
    #   每拍轮询 3 子女 lifecycle + 并发 CDP tracing ⇒ 采样周期被撑到 ~0.3–1.9s，t_conv 观测
    #   量化上偏（泊松：收敛发生在两拍之间）。本版把 lifecycle 轮询降频至每 3 拍一次、睡眠 0.08s，
    #   使 MB_JS 采样周期最小化 ⇒ t_conv 更贴近真实「点停止→界面收敛」。（C1-3 lifecycle 腿
    #   粒度放宽至 ±3 拍，另有核 opencode.log cancel 腿与主日志 P1 行腿独立佐证。）
    conv_samples = []
    conv_streak = 0  # b63h(H1)：连续收敛拍计数（judge_mb2 口径）
    lc_poll = {cid: {"first_failed_dt": None, "timeline": []} for cid in stop_ids}
    window_end = time.monotonic() + 40.0
    _it = 0
    while time.monotonic() < window_end:
        dt = round(time.time() - t_click_wall, 3)
        try:
            s = await ev(page, MB_JS, timeout_ms=8000)
            converged, faces = mb_converged(s, our_cherry)
            conv_samples.append({"dt": dt, "converged": converged, "running": faces["running"],
                                 "stopping": faces["stopping"], "active": faces["active"],
                                 "terminal": faces["terminal"], "n": faces["n"],
                                 "unmapped": faces["unmapped"][:2] if faces["unmapped"] else None,
                                 "subStoppingN": s.get("subStoppingN")})
            conv_streak = conv_streak + 1 if converged else 0
        except Exception as e:  # noqa: BLE001
            R["notes"].append(f"MB-2 采样异常 {type(e).__name__}: {str(e)[:60]}")
        # b63k2(H5o)：lifecycle 轮询降频至每 3 拍（原每拍 ⇒ 观测开销撑大采样周期）
        if _it % 3 == 0:
            for cid in stop_ids:
                ent = lc_poll[cid]
                if ent["first_failed_dt"] is not None:
                    continue
                try:
                    r = await lifecycle(page, cid, cherry_id)
                    key = f"{(r or {}).get('state')}/{(r or {}).get('reason')}"
                    if not ent["timeline"] or ent["timeline"][-1][1] != key:
                        ent["timeline"].append([dt, key])
                    if (r or {}).get("state") == "failed" and (r or {}).get("reason") == "human_aborted":
                        ent["first_failed_dt"] = dt
                except Exception:  # noqa: BLE001
                    pass
        # b63h(H1)：judge_mb2 需「连续 ≥2 拍收敛」（streak≥2）；持续到 streak≥2 或 40s 硬 deadline。
        if conv_streak >= 2:
            break
        _it += 1
        await asyncio.sleep(0.08)
    # b63h(H3)：收割送显帧采集（点击前起始，MB-2 采样后停止）
    try:
        await asyncio.wait_for(frames_task, timeout=90)
    except Exception as e:  # noqa: BLE001
        R["notes"].append(f"帧采割异常 {type(e).__name__}: {str(e)[:60]}")
    R["i7"]["frames"] = frames_out
    R["verdicts"]["MB3"] = mb3_ok(frames_out.get("presented_n"))
    R["mb2_samples_n"] = len(conv_samples)
    R["mb2_samples_tail"] = conv_samples[-4:]
    t_conv = judge_mb2(conv_samples)
    stall_s = judge_stall(conv_samples)
    R["mb2"] = {"t_conv": t_conv, "stall_s": stall_s,
                "unmapped_seen": sorted({u for s in conv_samples for u in (s.get("unmapped") or [])})}
    R["lifecycle_poll"] = {cid[-8:]: ent for cid, ent in lc_poll.items()}
    _upsert_round(rec, R)
    save(f"b63k2_r{rnd}_{RUN_TS}", rec)  # 崩溃保底

    # ---- C1-3 停链实测（主日志增量 + P2 行 cherry↔kernel 映射 + 核 cancel ms 腿）----
    jl = main_log_json_lines(w0["main_path"], w0["main_size"])
    # ---- B6-3b ⑫ gov 建块时刻（P1/P2 判定输入：Δgov = 点击 − 建块）----
    gov_created = None
    gov_src = None
    if gov_sub_id:
        hits = [j for j in jl if gov_sub_id in json.dumps(j, ensure_ascii=False)]
        ts_cand = [log_ts(j) for j in hits if log_ts(j)]
        if ts_cand:
            gov_created = min(ts_cand)
            gov_src = "main_log_ref"
    if gov_created is None:
        try:
            _sessions = wlib.core_sessions()
            for _s in _sessions:
                if _s.get("id") == gov_child:
                    gov_created = ((_s.get("time") or {}).get("created") or 0) / 1000 or None
                    gov_src = "kernel_session_created"
                    break
        except Exception:  # noqa: BLE001
            pass
    sc_lines = p_lines(jl, "F20 C1-3 stop short-circuit")
    p1_req = [j for j in p_lines(jl, "P1 governance child interrupt IPC requested")]
    p1_done = [j for j in p_lines(jl, "P1 governance child interrupt IPC completed")]
    p2_inv = [j for j in p_lines(jl, "P2 stopGovernanceChild invoked")]
    task_kernel_ids = {c["id"] for c in children}
    task_cherry = {j.get("childSessionId") for j in p2_inv
                   if j.get("kernelSessionId") in task_kernel_ids and j.get("childSessionId")}
    c13 = {"gov_block_created_ts": gov_created, "gov_created_src": gov_src,
           "gov_delta_click_s": (round(t_click_wall - gov_created, 1)
                                 if gov_created else None),
           "shortcircuit_n": len(sc_lines), "p1_req_n": len(p1_req), "p1_done_n": len(p1_done),
           "p2_invoked_n": len(p2_inv),
           "shortcircuit_meta": [json.dumps({k: j.get(k) for k in ("childSessionId", "kernelSessionId")},
                                            ensure_ascii=False) for j in sc_lines[:6]],
           "task_cherry_ids": sorted(task_cherry)}
    task_log_elapsed = {}
    for cid in task_cherry:
        req_ts = [log_ts(j) for j in p1_req if j.get("sessionId") == cid]
        done_ts = [log_ts(j) for j in p1_done if j.get("sessionId") == cid]
        req_ts = [x for x in req_ts if x]
        done_ts = [x for x in done_ts if x]
        if req_ts and done_ts:
            task_log_elapsed[cid] = {"req_rel_s": round(min(req_ts) - t_click_wall, 1),
                                     "done_rel_s": round(min(done_ts) - t_click_wall, 1),
                                     "elapsed_s": round(min(done_ts) - min(req_ts), 1)}
    c13["task_p1_log_elapsed"] = task_log_elapsed
    all_req = [x for x in (log_ts(j) for j in p1_req) if x]
    all_done = [x for x in (log_ts(j) for j in p1_done) if x]
    if all_req and all_done:
        c13["span_firstreq_lastdone_s"] = round(max(all_done) - min(all_req), 1)
        c13["click_to_lastdone_s"] = round(max(all_done) - t_click_wall, 1)
    c13["lifecycle_click_to_failed_s"] = {cid[-8:]: lc_poll[cid]["first_failed_dt"] for cid in stop_ids}
    cancel_ms = {}
    try:
        olines = read_delta(OPENCODE_LOG, w0.get("opencode_size") or 0)
        for cid in stop_ids:
            for l in olines:
                if "cancel" in l and cid in l:
                    m = re.search(r"timestamp=(\S+)", l)
                    if m:
                        try:
                            cancel_ms[cid[-8:]] = round(
                                datetime.datetime.fromisoformat(m.group(1).replace("Z", "+00:00")).timestamp() - t_click_wall, 3)
                        except Exception:  # noqa: BLE001
                            pass
                    break
    except Exception as e:  # noqa: BLE001
        c13["opencode_log_err"] = str(e)[:100]
    c13["kernel_cancel_rel_s"] = cancel_ms
    # b63h(H2)：b63d 以「核 sid 末 8 位」直接比对 task 子「cherry id 末 8 位」⇒ 恒空（id 空间错配）。
    # 修正：用 R["kernel_to_cherry"] 先求「cherry ∈ task_cherry 的核 id 末 8 集合」，再取 lifecycle 值。
    _k2c = R.get("kernel_to_cherry") or {}
    _task_kernel_last8 = {k[-8:] for k, ch in _k2c.items() if ch in task_cherry and k}
    c13["task_kernel_last8"] = sorted(_task_kernel_last8)
    c13["task_click_to_failed_max_s"] = task_failed_max(
        _k2c, task_cherry, c13.get("lifecycle_click_to_failed_s"))
    R["c1_3"] = c13
    _upsert_round(rec, R)
    save(f"b63k2_r{rnd}_{RUN_TS}", rec)

    # ---- M(C)：核 idle + lifecycle 终值（MB-4 核面/协调器面）----
    await asyncio.sleep(2)
    all_ids = stop_ids + ([nest_kid] if nest_kid else [])
    final_busy = wlib.core_busy_ids()
    m_of_c = {"kernel": {i: (i not in final_busy) for i in all_ids},
              "kernel_all_idle": all(i not in final_busy for i in all_ids),
              "main_idle": kernel_sid not in final_busy}
    lc = {}
    for cid in stop_ids:
        try:
            lc[cid] = await lifecycle(page, cid, cherry_id)
        except Exception as e:  # noqa: BLE001
            lc[cid] = {"err": str(e)[:100]}
    m_of_c["lifecycle"] = {k[-8:]: v for k, v in lc.items()}
    m_of_c["lifecycle_all_failed_human_aborted"] = bool(lc) and all(
        (v or {}).get("state") == "failed" and (v or {}).get("reason") == "human_aborted"
        for v in lc.values())
    cascades = p_lines(jl, "F20-E1 cascade stop")
    outcomes = []
    for j in cascades:
        o = j.get("outcomes")
        if isinstance(o, list):
            outcomes += o
        elif isinstance(j.get("meta"), dict):
            outcomes += j["meta"].get("outcomes") or []
    m_of_c["cascade_outcomes"] = outcomes
    m_of_c["cascade_all_failed_human_aborted"] = bool(outcomes) and all(
        o.get("state") == "failed" and o.get("reason") == "human_aborted" for o in outcomes)
    R["m_of_c"] = m_of_c

    # ---- MB-4 块面 ----
    final_mb = await ev(page, MB_JS, timeout_ms=20000)
    fblocks = our_blocks(final_mb, our_cherry)
    act, term, unmapped = block_faces(fblocks)
    mb4 = {"kernel_all_idle": m_of_c["kernel_all_idle"],
           "coordinator_all_failed_human_aborted": m_of_c["lifecycle_all_failed_human_aborted"],
           "blocks_all_terminal": act == 0 and len(fblocks) > 0,
           "blocks_n": len(fblocks),
           "blocks_active": act, "blocks_terminal": term, "unmapped": unmapped,
           "grp": final_mb.get("grp"),
           "block_status": [{"id": b.get("id"), "child": b.get("child"),
                             "status": b.get("status"),
                             "failureReason": b.get("failureReason")}
                            for b in fblocks]}
    mb4["three_faces_consistent"] = (mb4["kernel_all_idle"]
                                     and mb4["coordinator_all_failed_human_aborted"]
                                     and mb4["blocks_all_terminal"])
    R["mb4"] = mb4

    # ---- MB-6 收口后 30s 零回退 ----
    regress = 0
    mb6_bad = []
    t_m6 = time.monotonic()
    while time.monotonic() - t_m6 < 30.0:
        try:
            s = await ev(page, MB_JS, timeout_ms=20000)
        except Exception:  # noqa: BLE001
            continue
        a, _t, u = block_faces(our_blocks(s, our_cherry))
        bad = (a > 0 or bool(u) or (s.get("grp") or {}).get("running") not in (None, "0")
               or s.get("stoppingAttr") is not None or (s.get("subStoppingN") or 0) > 0)
        if bad:
            regress += 1
            mb6_bad.append({"dt": round(time.time() - t_click_wall, 1), "active": a,
                            "running": (s.get("grp") or {}).get("running"),
                            "stopping": s.get("stoppingAttr")})
        await asyncio.sleep(1.0)
    R["mb6"] = {"regress_n": regress, "bad_samples": mb6_bad[:5]}

    # ---- B6-3b ⑫ 预测数据表（P1~P4 判定输入）+ 轮末风暴计数（⑩）----
    k2c = R.get("kernel_to_cherry") or {}
    roles = {}
    if len(children) >= 2:
        roles[k2c.get(children[0]["id"])] = "task1(nest-L1)"
        roles[k2c.get(children[1]["id"])] = "task2"
    roles[k2c.get(gov_child)] = "gov"
    pre_blocks = {b.get("child"): b for b in (R.get("pre_click_mb", {}).get("blocks") or [])}
    post_blocks = {b.get("child"): b for b in (mb4.get("block_status") or [])}
    post_by_id = {b.get("id"): b for b in (mb4.get("block_status") or [])}
    pred_rows = []
    for cherry, role in roles.items():
        pb = pre_blocks.get(cherry) or {}
        qb = post_blocks.get(cherry) or post_by_id.get(pb.get("id")) or {}
        pred_rows.append({"role": role, "cherry_child": cherry,
                          "block_id": pb.get("id") or qb.get("id"),
                          "pre_status": pb.get("status"), "post_status": qb.get("status"),
                          "failureReason": qb.get("failureReason")})
    R["pred_data"] = {"gov_delta_click_s": (c13 or {}).get("gov_delta_click_s"),
                      "rows": pred_rows}
    R["block_ids"] = sorted({r["block_id"] for r in pred_rows if r["block_id"]})
    R["storm_window"] = storm_counts(w0.get("opencode_size"))

    # ---- G4（仅 R1）：子视图双面 ----
    if rnd == 1:
        await keeper_off(page)
        from pw_e2lib import ensure_sessions_tab
        await ensure_sessions_tab(page)
        idx = await ev(page, """(() => {
          const els = Array.from(document.querySelectorAll('[data-delegation-role]'));
          if (!els.length) return -1;
          const r = els[0].getBoundingClientRect();
          return {n: els.length, x: r.x + r.width/2, y: r.y + r.height/2};
        })()""", timeout_ms=20000)
        sub = {"deleg_probe": idx}
        if isinstance(idx, dict) and idx.get("n"):
            entered = False
            for _ in range(3):
                try:
                    await page.mouse.click(idx["x"], idx["y"])
                except Exception:  # noqa: BLE001
                    pass
                await asyncio.sleep(1.2)
                sv = await ev(page, SUBVIEW_STATE2_JS, timeout_ms=20000)
                if sv.get("readonlyBadges", 0) > 0:
                    entered = True
                    sub["state"] = sv
                    break
            sub["entered"] = entered
            if entered:
                chips = (sub.get("state") or {}).get("chips") or []
                sub["terminal_chip"] = any(c.get("attr") in ("aborted", "failed", "done") for c in chips)
        R["g4_subview"] = sub

    t_origin_after = await ev(page, "performance.timeOrigin", timeout_ms=10000)
    R["i7"]["reload"] = {"timeOrigin_before": t_origin_before, "timeOrigin_after": t_origin_after,
                         "unchanged": t_origin_before == t_origin_after}

    R["verdicts"]["G1"] = {
        "mb1_ok": bool(mb1["anchor_dt_ms"] is not None and mb1["anchor_dt_ms"] <= 300
                       and mb1["text_present"] and mb1["baseline_absent"]),
        "mb1_dt_ms": mb1["anchor_dt_ms"],
        "mb2_t_conv": t_conv,
        "mb2_line": ("<=2s" if (t_conv is not None and t_conv <= 2.0)
                     else "2~3s(呈报)" if (t_conv is not None and t_conv <= 3.0)
                     else ">3s(红)" if t_conv is not None else "未收敛"),
        "stall_ok": stall_s <= 5.0,
        "stall_s": stall_s,
    }
    R["verdicts"]["G2"] = {"kernel_all_idle": m_of_c["kernel_all_idle"],
                           "main_idle": m_of_c["main_idle"]}
    R["verdicts"]["G3"] = {"lifecycle": m_of_c["lifecycle_all_failed_human_aborted"],
                           "cascade": m_of_c.get("cascade_all_failed_human_aborted")}
    R["verdicts"]["MB4"] = mb4["three_faces_consistent"]
    R["verdicts"]["MB6"] = regress == 0
    R["responder_replies_n"] = len(responder.replies)
    responder.stop()
    _upsert_round(rec, R)
    return R


# ---------------------------------------------------------------- I8 红先证

OLD_W6_T_CONV = 12.329   # w6_p1p2_fixed_2315.json（G1 红历史样本）
OLD_CHAIN_S = 3.4        # B6-1 实测停链下界（b6_1_localization.md）
AGG = {}


def i8_all(rec):
    from wlib import red_first

    def _r_mb1():
        assert 812 <= 300, "counterfactual『812ms 半终止上屏』失败（实测 ≤300）"
    def _g_mb1():
        best = AGG.get("mb1_best")
        if best is None:
            raise AssertionError("三轮均无 MB-1 首锚时刻——观测动作未发生")
        if not (best["dt_ms"] <= 300 and best["text_present"] and best["baseline_absent"]):
            raise AssertionError(f"MB-1 未达：{best}")
    red_first(rec, "MB1-anchor-300ms", _r_mb1, _g_mb1)

    def _r_mb2():
        old = judge_mb2([{"dt": d, "converged": d >= OLD_W6_T_CONV}
                         for d in (0.2, 0.5, 12.4, 12.7)])
        assert old is not None and old <= 3.0, "counterfactual『旧 12.329s 收敛』失败（实测 ≤3s）"
    def _g_mb2():
        worst = AGG.get("t_conv_worst")
        if worst is None:
            raise AssertionError("三轮均未收敛——MB-2 无观测值")
        if worst > 3.0:
            raise AssertionError(f"MB-2 超 C1 观测线：worst={worst}s")
    red_first(rec, "MB2-dual-counter-3s", _r_mb2, _g_mb2)

    def _r_c13():
        assert OLD_CHAIN_S <= 1.8, "counterfactual『旧 3.4s 停链』失败（实测 ≤1.8s）"
    def _g_c13():
        best = AGG.get("c13_best")
        if best is None:
            raise AssertionError("无 C1-3 观测（P1 行缺席或无 task 映射）")
        if not (best["shortcircuit_n"] >= 2 and best["p1_done_n"] >= 3
                and best["task_click_to_failed_max_s"] is not None
                and best["task_click_to_failed_max_s"] <= 1.8):
            raise AssertionError(f"C1-3 未达：{best}")
    red_first(rec, "C13-stop-chain-1.8s", _r_c13, _g_c13)

    def _r_stall():
        synth = [{"dt": d, "converged": False, "terminal": 0} for d in (0.2, 2.0, 4.0, 6.0, 8.2)]
        worst = judge_stall(synth)
        assert worst <= 5.0, "counterfactual『8.2s 零进展』失败（实测 ≤5s）"
    def _g_stall():
        worst = AGG.get("stall_worst")
        if worst is None:
            raise AssertionError("无停留观测样本")
        if worst > 5.0:
            raise AssertionError(f"停留下限触发：零终态进展 {worst}s > 5s 初值")
    red_first(rec, "stall-lower-bound-5s", _r_stall, _g_stall)

    # ---- B6-3b ⑪ 新增排他判据红先证（本批新增检查项，逐条两跑）----
    def _r_excl_busy():
        sample = {"ses_fake_busy": {"type": "busy"}, "ses_fake_idle": {"type": "idle"}}
        assert kernel_excl_ok(sample) is True, \
            "counterfactual『外来 busy 亦判排他』失败（实测拒绝非零 busy）"
    def _g_excl_busy():
        assert kernel_excl_ok({}) is True, "空 busy 应判排他"
        assert kernel_excl_ok({"ses_own": {"type": "busy"}}, ours=["ses_own"]) is True, \
            "自建 busy 应被豁免"
    red_first(rec, "excl-kernel-busy-zero", _r_excl_busy, _g_excl_busy)

    def _r_excl_f21():
        now = time.time()
        sample = {os.path.join(F21_DIR, "x_new.json"): now - 60}
        assert f21_quiet(sample, now) == [], \
            "counterfactual：一般活动文件应阻断静默（期望失败）"
        passive = {os.path.join(F21_PASSIVE_DIRS[0], "x.log"): now - 60,
                   F21_PASSIVE_FILES[0]: now - 60}
        assert f21_quiet(passive, now) != [], \
            "counterfactual：被动捕获路径应被排除（本断言期望失败）"
    def _g_excl_f21():
        now = time.time()
        assert f21_quiet({}, now) == [], "空集应判静默"
        assert f21_quiet({os.path.join(F21_DIR, "old.json"): now - 3600}, now) == [], \
            "陈旧活动文件应判静默"
        passive = {os.path.join(F21_PASSIVE_DIRS[0], "x.log"): now - 60,
                   F21_PASSIVE_FILES[0]: now - 60}
        assert f21_quiet(passive, now) == [], "被动捕获路径应被排除（绿侧）"
        assert _is_passive_path(F21_PASSIVE_FILES[0]) and \
            _is_passive_path(os.path.join(F21_PASSIVE_DIRS[0], "y.log")), "排除判定器自检"
        assert not _is_passive_path(os.path.join(F21_DIR, "active.json")), "一般路径不应被排除"
    red_first(rec, "excl-f21-quiet-10min", _r_excl_f21, _g_excl_f21)

    # ---- b63h 器械修订判据红先证（H1 采样口径 / H2 id 映射 / H3 帧计数，逐条两跑）----
    def _r_mb2_streak():
        # 反事实：单拍收敛应不足以判收敛（judge_mb2 要求连续 ≥2 拍）
        single = judge_mb2([{"dt": 0.2, "converged": False}, {"dt": 2.336, "converged": True}])
        assert single is not None, \
            "counterfactual『单拍收敛即判收敛』失败（实测需连续 ≥2 拍）"
    def _g_mb2_streak():
        two = judge_mb2([{"dt": 0.2, "converged": False},
                         {"dt": 2.336, "converged": True}, {"dt": 2.5, "converged": True}])
        assert two == 2.336, f"连续两拍应收敛于首拍 dt：{two}"
        if AGG.get("t_conv_worst") is None:
            raise AssertionError("三轮无 t_conv——H1 采样修复未给出真实收敛值")
    red_first(rec, "MB2-streak2-required", _r_mb2_streak, _g_mb2_streak)

    def _r_c13_idmap():
        lis = {"AAAAAAAA": 1.2}
        old_hit = [v for k, v in lis.items() if k in {c[-8:] for c in {"session_1791_bbbbbbbb"}}]
        assert old_hit == [1.2], \
            "counterfactual『旧核末8↔cherry末8 直比命中』失败（实测恒空：id 空间错配）"
    def _g_c13_idmap():
        k2c = {"ses_x_AAAAAAAA": "session_1791_bbbbbbbb",
               "ses_y_CCCCCCCC": "session_1791_dddddddd"}
        lis = {"AAAAAAAA": 1.2, "CCCCCCCC": 9.9}
        assert task_failed_max(k2c, {"session_1791_bbbbbbbb"}, lis) == 1.2, "task 映射应命中 1.2"
        assert task_failed_max(k2c, {"session_1791_nomatch"}, lis) is None, "非 task cherry 应返回 None"
        c = AGG.get("c13_best") or {}
        if c.get("task_click_to_failed_max_s") is None:
            raise AssertionError("C1-3 task_click_to_failed_max_s 仍为 None——H2 映射未生效")
    red_first(rec, "C13-idmap-kernel-cherry", _r_c13_idmap, _g_c13_idmap)

    def _r_mb3():
        assert mb3_ok(2) is True, "counterfactual『2 帧达标』失败（阈值 4，实测 2 帧不达标）"
    def _g_mb3():
        assert mb3_ok(4) and mb3_ok(7), "≥4 帧应达标"
        assert not mb3_ok(3) and not mb3_ok(0) and not mb3_ok(None), "<4 帧/空应不达标"
        worst = AGG.get("frames_worst")
        if worst is None:
            raise AssertionError("三轮均无帧计数——MB-3 观测未发生")
        if worst < 4:
            raise AssertionError(f"MB-3 帧计数不足：worst={worst} < 4")
    red_first(rec, "MB3-frames-4", _r_mb3, _g_mb3)

# ---------------------------------------------------------------- 主流程

ROUND_PHASES = {1: 20.0, 2: 0.0, 3: 30.0}  # MB-5 三轮不同点击相位
MAX_SCENARIO_ATTEMPTS = 1                   # b63i(H5g)：每轮场景就绪最大尝试次数（控会话数与单次时长）
# ---- b63i(H5) 时限参数（器械层；判据口径零改动）----
INVOCATION_MAX_S = 288.0         # (H5h) 单次调用墙钟软护栏（§4.16 v32 单次 ≤5min；288s<300s）
HARD_EXIT_S = 296.0              # (H5h) 后台线程硬退出（<300s；防 async 取消悬挂）


def _watchdog_exit(max_s):
    """b63i(H5h)：单次调用硬时限兜底——超时即硬退出（§4.16 v32 单次 ≤5min 不得放行）。
    线程等待不受 asyncio 取消悬挂影响；退出码 3 供 shell 侧登记中止。
    硬退出不触发 cdp_lock 的 finally ⇒ 自行清除本探针持有的锁文件（防 600s 僵锁）。"""
    time.sleep(max_s)
    try:
        log(f"[watchdog] hard exit at {max_s}s（§4.16 v32 单次 ≤5min 兜底）")
        sys.stdout.flush()
    except Exception:  # noqa: BLE001
        pass
    try:
        lk = r"D:\eureka_agent\test_reports\f16_live\cdp_run.lock"
        j = json.load(open(lk, encoding="utf-8"))
        if j.get("owner") == "f20_b63b_exclusive":
            os.remove(lk)
    except Exception:  # noqa: BLE001
        pass
    os._exit(3)
SETUP_CHILD_WAIT_S = 90          # (H5a) 场景 setup 等 task 子上限（任务书 ≤120s）
PERSIST_GATE_S = 45              # (H5b) 核侧持久化前置闸门（首送被吞则可快速失败重试）
RECHECK_CHILD_WAIT_S = 40        # (H5c) run_round 场景复核
GOV_SUBMIT_DEADLINE_S = 75       # (H5d) 治理子派发等待
GOV_BUSY_WAIT_S = 60             # (H5d) 治理子 busy 等待
RESOLVE_CHERRY_S = 75            # (H5e) DB 映射反查
READY_GATE_S = 90                # (H5e) 场景就绪门


async def main():
    rounds_wanted = [1, 2, 3]
    if len(sys.argv) > 2 and sys.argv[1] == "--rounds":
        rounds_wanted = [int(x) for x in sys.argv[2].split(",")]
    REC = {"entry": "F20-B6-3b 排他窗口复验（G1 干净归因；b63i=器械层时限修订；判据=B6-3 原口径）",
           "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "run_ts": RUN_TS,
           "rounds_wanted": rounds_wanted,
           "i7": {}, "i8": [], "steps": [], "rounds": [], "verdicts": {}, "verdict": None,
           "notes": [], "excl_pre": {}}
    t_run = time.time()
    # ---- b63i(H5h)：单次调用墙钟硬护栏（§4.16 v32）----
    # 软护栏 = asyncio.wait_for（可保存证据）；硬护栏 = 后台线程 os._exit（防 async 取消悬挂）。
    threading.Thread(target=_watchdog_exit, args=(HARD_EXIT_S,),
                     daemon=True, name="b63i-watchdog").start()
    try:
        await asyncio.wait_for(_main_body(REC, rounds_wanted, t_run),
                               timeout=INVOCATION_MAX_S)
    except asyncio.TimeoutError:
        REC["aborted_budget"] = True
        REC["verdict"] = (f"中止：单次调用超 {INVOCATION_MAX_S:.0f}s 预算"
                          f"（§4.16 v32 单次 ≤5min 硬上限；本轮不判红绿）")
        REC["elapsed_s"] = round(time.time() - t_run, 1)
        save(f"b63k2_{RUN_TS}", REC)
        log(f"[abort] invocation budget {INVOCATION_MAX_S}s exceeded")
        print(json.dumps({"verdict": REC["verdict"], "aborted_budget": True}, ensure_ascii=False))
    log(f"[done] invocation elapsed {round(time.time() - t_run, 1)}s")


async def _main_body(REC, rounds_wanted, t_run):
    async with cdp_lock("f20_b63b_exclusive", expected_seconds=7200,
                        note="B6-3b 排他复验（tag=b6-3b）"):
        if not ports_selfcheck(REC):
            REC["verdict"] = "当前不可判定：端口自检不符（回报待命；零进程操作）"
            save(f"b63k2_{RUN_TS}", REC)
            return
        REC["i7"]["dev_window"] = ensure_dev_window_visible()
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            REC["prepare"] = st
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save(f"b63k2_{RUN_TS}", REC)
                return
            await install_trust_probe(page)
            # b63i(H5i)：I7 进程类自检重试（§4.15 多开下共享桥 /healthz 可瞬时 >6s——
            # 单次超时致 I7 假失败〔23:33 实证 dt=5.6s〕；自检非判据，重试后仍失败才判不可判定）。
            _i7_ok = False
            for _i7_tr in range(3):
                _i7_ok = await i7_process_check(REC)
                if _i7_ok:
                    break
                REC.setdefault("notes", []).append(f"I7 进程类自检第 {_i7_tr + 1} 次未过（重试）")
                await asyncio.sleep(6)
            REC["i7"]["process_ok"] = _i7_ok
            if not REC["i7"]["process_ok"]:
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save(f"b63k2_{RUN_TS}", REC)
                return

            for rnd in rounds_wanted:
                # ---- B6-3b ⑩ 轮前排他复验（busy==0 ∧ F21 静默；等待重试）----
                ok_excl, excl_tail = excl_pre_round(REC, rnd)
                REC["excl_pre"][rnd] = {"ok": ok_excl, "tail": excl_tail[-3:]}
                # b63i(H5f)：轮前门非阻塞（§4.15 多开：他路/遗留 busy 为观察项）——
                # 真外来 busy 由轮中 foreign_busy 判据标记污染轮，干净集语义不变。
                if not ok_excl:
                    REC.setdefault("notes", []).append(
                        f"R{rnd} 轮前排他窗未恢复（busy≠0）——§4.15 观察项，非阻塞继续")
                # ---- b63h(H4)：轮前场景就绪确认 + 有限重试（场景级：setup → ready_gate）----
                # 任一次 run_round 以「场景未就绪」收场（如子代理拒绝长阻塞 ⇒ busy 掉落 ⇒
                # ready_gate pause 缺席）⇒ 重新武装整轮（含针授权澄清句），至多 MAX_SCENARIO_ATTEMPTS 次。
                R = None
                for rnd_attempt in range(1, MAX_SCENARIO_ATTEMPTS + 1):
                    setup = await setup_round_scenario(page, rnd, REC)
                    if not setup.get("ok"):
                        REC.setdefault("notes", []).append(
                            f"R{rnd} 场景 setup 重试耗尽（场景尝试{rnd_attempt}）")
                        continue
                    R = await run_round(page, rnd, ROUND_PHASES[rnd], REC, setup)
                    R["session"] = {"cherry_id": setup["cherry_id"],
                                    "kernel_sid": setup["kernel_sid"]}
                    R["markers"] = {"needle": setup["needle"], "nonce": setup["nonce"]}
                    R["scenario_attempt"] = rnd_attempt
                    R["i7"]["injection"] = {"needle_landed": True,
                                            "msg": wlib.core_msg_count(setup["kernel_sid"],
                                                                       setup["needle"])}
                    _upsert_round(REC, R)
                    R.pop("_responder_task", None)
                    save(f"b63k2_r{rnd}_{RUN_TS}", REC)
                    if not R.get("scenario_ready_fail"):
                        break
                    REC.setdefault("notes", []).append(
                        f"R{rnd} 场景未就绪（场景尝试{rnd_attempt}）→ 重新武装重试")
                    await asyncio.sleep(5)
                if R is None:
                    _upsert_round(REC, {"round": rnd, "fail": "场景未就绪（全部场景尝试耗尽）",
                                        "scenario_retries": REC.get("scenario_retries", [])[-3:]})
                    save(f"b63k2_r{rnd}_{RUN_TS}", REC)
                log(f"[R{rnd}] done: fail={R.get('fail') if R else None} "
                    f"G1={(R or {}).get('verdicts', {}).get('G1')}")

            # ---- 汇总（I8 GREEN 用；只纳入「场景就绪且点击发生」的轮）----
            # B6-3b ⑩：污染轮单独归档，不并入干净判定（valid = clean）
            _allvalid = [r for r in REC["rounds"] if r.get("click")]
            _polluted = [r for r in _allvalid if r.get("pollution")]
            REC["polluted_rounds"] = [r.get("round") for r in _polluted]
            REC["clean_rounds"] = [r.get("round") for r in _allvalid if not r.get("pollution")]
            valid = [r for r in _allvalid if not r.get("pollution")]

            # ---- B6-3b P6：Dexie WAL 版本序列抽查（全案后一次；如可查）----
            _all_block_ids = sorted({bid for r in REC["rounds"]
                                     for bid in (r.get("block_ids") or [])})
            REC["wal_scan"] = wal_scan_blocks(_all_block_ids)

            # ---- B6-3b 预测验证汇总（P1~P4 数据面；P5 数据在 c1_3；P6 = wal_scan）----
            preds = {"P1": [], "P2": [], "P3": [], "P4": []}
            for r in valid:
                pd_ = r.get("pred_data") or {}
                rows = {x.get("role"): x for x in (pd_.get("rows") or [])}
                gov = rows.get("gov") or {}
                task2 = rows.get("task2") or {}
                dg = pd_.get("gov_delta_click_s")
                errs = [x for x in (pd_.get("rows") or [])
                        if (x.get("post_status") or "") in ("error", "unknown")]
                preds["P1"].append({"round": r.get("round"), "delta": dg,
                                    "pre": gov.get("pre_status"), "post": gov.get("post_status")})
                preds["P2"].append({"round": r.get("round"), "delta": dg,
                                    "post": gov.get("post_status"),
                                    "fr": gov.get("failureReason")})
                preds["P3"].append({"round": r.get("round"), "pre": task2.get("pre_status"),
                                    "post": task2.get("post_status")})
                preds["P4"].append({"round": r.get("round"),
                                    "p1_req_n": (r.get("c1_3") or {}).get("p1_req_n"),
                                    "err_blocks_n": len(errs),
                                    "err_fr_all_null": (all(x.get("failureReason") is None
                                                            for x in errs)
                                                        if errs else None)})
            _wal_blocks = (REC.get("wal_scan") or {}).get("blocks")
            p6 = None
            if isinstance(_wal_blocks, dict):
                p6 = {}
                for bid, ent in _wal_blocks.items():
                    sts = [s for v in (ent.get("versions") or [])
                           for s in (v.get("status_after") or [])]
                    p6[bid] = {"statuses": sorted(set(sts)),
                               "error_on_disk": "error" in sts}
            REC["predictions"] = {**preds, "P6_wal": p6}

            cands = [{"dt_ms": r["mb1"].get("anchor_dt_ms"),
                      "text_present": r["mb1"].get("text_present"),
                      "baseline_absent": r["mb1"].get("baseline_absent"),
                      "round": r.get("round")}
                     for r in valid if (r.get("mb1") or {}).get("anchor_dt_ms") is not None]
            AGG["mb1_best"] = min(cands, key=lambda x: x["dt_ms"]) if cands else None
            tconvs = [r.get("mb2", {}).get("t_conv") for r in valid]
            tconvs = [t for t in tconvs if t is not None]
            AGG["t_conv_worst"] = max(tconvs) if tconvs else None
            AGG["t_conv_all"] = tconvs
            stalls = [r.get("mb2", {}).get("stall_s") for r in valid]
            stalls = [s for s in stalls if s is not None]
            AGG["stall_worst"] = max(stalls) if stalls else None
            # b63h(H3)：MB-3 帧计数聚合（worst = 各轮 presented_n 最小值）
            frames_all = [(r.get("i7", {}).get("frames") or {}).get("presented_n") for r in valid]
            frames_all = [f for f in frames_all if f is not None]
            AGG["frames_all"] = frames_all
            AGG["frames_worst"] = min(frames_all) if frames_all else None
            # b63h(H4)：场景重试登记
            REC["scenario_retries_all"] = REC.get("scenario_retries", [])
            c13_best = None
            for r in valid:
                c = r.get("c1_3") or {}
                cand = {"round": r.get("round"), "shortcircuit_n": c.get("shortcircuit_n", 0),
                        "p1_done_n": c.get("p1_done_n", 0),
                        "task_click_to_failed_max_s": c.get("task_click_to_failed_max_s"),
                        "p1_log_elapsed": c.get("task_p1_log_elapsed"),
                        "span_firstreq_lastdone_s": c.get("span_firstreq_lastdone_s"),
                        "click_to_lastdone_s": c.get("click_to_lastdone_s")}
                cur = c13_best["task_click_to_failed_max_s"] if c13_best else None
                new = cand["task_click_to_failed_max_s"]
                if c13_best is None or (new is not None and (cur is None or new < cur)):
                    c13_best = cand
            AGG["c13_best"] = c13_best
            REC["aggregates"] = dict(AGG)

            # ---- I8 红先证两跑 ----
            i8_all(REC)
            i8_ok = all(e.get("criterion_valid") for e in REC["i8"])

            # ---- 总判 ----
            # 口径（w6 先例）：红先证 RED 侧全过 = 判据有区分力；此时正向未达 = 红
            # （非「当前不可判定」——后者仅用于判据无区分力或观测未发生）。
            red_ok_all = all(e["red"]["pass"] for e in REC["i8"])
            n_valid = len(valid)
            mb1_ok_n = sum(1 for r in valid if r.get("verdicts", {}).get("G1", {}).get("mb1_ok"))
            mb3_ok_n = sum(1 for r in valid if r.get("verdicts", {}).get("MB3"))
            mb3_worst = AGG.get("frames_worst")
            t2 = [t for t in (AGG.get("t_conv_all") or []) if t is not None]
            met2 = [t for t in t2 if t <= 2.0]
            met3 = [t for t in t2 if t <= 3.0]
            g2 = n_valid > 0 and all(r.get("m_of_c", {}).get("kernel_all_idle") for r in valid)
            g3 = n_valid > 0 and all(r.get("m_of_c", {}).get("lifecycle_all_failed_human_aborted") for r in valid)
            g4 = None
            for r in REC["rounds"]:
                if r.get("round") == 1 and "g4_subview" in r:
                    sv = r.get("g4_subview") or {}
                    g4 = bool(sv.get("entered") and sv.get("terminal_chip"))
            worst = AGG.get("t_conv_worst")
            _poll_note = (f"（污染轮剔除 {REC.get('polluted_rounds')}，单独归档）"
                          if REC.get("polluted_rounds") else "（无污染轮）")
            if not red_ok_all:
                REC["verdict"] = "当前不可判定：I8 红先证不过（判据无区分力或观测未发生）"
            elif n_valid < 3:
                REC["verdict"] = (f"红：判据有区分力但干净有效轮次 {n_valid}<3"
                                  f"{_poll_note}（MB-5 不可判）")
            else:
                if worst is not None and worst <= 2.0:
                    g1 = "绿（判绿归属：C1 复跑 ≤2s ⇒ G1 可判绿）"
                elif worst is not None and worst <= 3.0:
                    g1 = f"呈报（worst={worst}s 落 2~3s：G1 绿待 C2 后「MB-2 ≤2s 稳定」复验）"
                else:
                    g1 = f"红（worst={worst}s > 3s）"
                mb1_best = (AGG.get("mb1_best") or {}).get("dt_ms")
                REC["verdict"] = (
                    f"G1={g1}；MB-1 {mb1_ok_n}/{n_valid} 达标（best={mb1_best}ms）；"
                    f"MB-2 t_conv={AGG.get('t_conv_all')}（≤2s 达标 {len(met2)}/{n_valid}、≤3s {len(met3)}/{n_valid}）；"
                    f"MB-3 帧计数 {mb3_ok_n}/{n_valid} 达标（帧集={AGG.get('frames_all')}、worst={mb3_worst}）；"
                    f"停留 worst={AGG.get('stall_worst')}s（线 5s）；"
                    f"C1-3={json.dumps(AGG.get('c13_best'), ensure_ascii=False)}；"
                    f"G2={'绿' if g2 else '红'}；G3={'绿' if g3 else '红'}；"
                    f"G4={'绿' if g4 else ('未验' if g4 is None else '红')}；"
                    f"MB-5(3轮稳定)={'≤2s全达' if (n_valid >= 3 and len(met2) == n_valid) else ('≤3s全达' if (n_valid >= 3 and len(met3) == n_valid) else '未达')}；"
                    f"MB-6={'绿' if all(r.get('verdicts', {}).get('MB6') for r in valid) else '红'}；"
                    f"排他窗={_poll_note}")
            REC["elapsed_s"] = round(time.time() - t_run, 1)
            save(f"b63k2_{RUN_TS}", REC)
            print(json.dumps({"verdict": REC["verdict"], "i8": REC["i8"], "rounds": [
                {"r": r.get("round"), "fail": r.get("fail"), "G1": r.get("verdicts", {}).get("G1"),
                 "MB3": r.get("verdicts", {}).get("MB3"),
                 "frames": (r.get("i7", {}).get("frames") or {}).get("presented_n"),
                 "MB4": r.get("verdicts", {}).get("MB4"), "MB6": r.get("verdicts", {}).get("MB6")}
                for r in REC["rounds"]]}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
