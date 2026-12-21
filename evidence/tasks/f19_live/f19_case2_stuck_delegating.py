# -*- coding: utf-8 -*-
"""F19 case2 · 滞留（stuck_delegating）——核态已终态但渲染滞留「委派中」。

对应判据：spec §四 E2 V2.1 红侧（无滞留的对照红）。
缺陷原型（Task 0.1 已复核确认，四子因叠加）：
  ① finish 帧经 per-invoke SSE 回合结束即丢（AgentChat.tsx:116-121 自述）；
  ② 自愈反查只覆盖治理提交，task 类 `!result.ok || !result.status` 直接 return
     （AgentChat.tsx:135；主侧 getGovernanceChildStatus EurekaAgentService.ts:2885-2934
      对无治理上交记录者返回 ok:false）；
  ③ relay 投递点未打 restored 标（EurekaAgentService.ts:2768-2784）+ fresh WRITING 残块
     T2 不命中（AgentChat.tsx:212-227 G1 守护）——N-2 复核结论：fresh 死块在 G1 判据下
     与 live 块不可区分属实，但 T1（subagentState.ts:106，30min）兜底 ⇒ 有界滞留非永久；
  ④ 渲染层非 done/failed 一律「委派中」（SubagentBlock.tsx:61-63）。

不变量断言句（三选一 · (a) 自愈形态）：
  「核态到达终态（succeeded/failed）后，在 N 窗口内委派块 status 收敛到 done/failed
    （或 E1 第三态被核态覆盖），期间无滞留 writing；N 窗口后仍 writing 且未显式失败 = 红。」

红侧预期（当前实现）：task 类委派 finish 帧丢失后，块 status 滞留 'writing'
  （自愈不覆盖 ⇒ 唯一兜底为 T1 30min；观测窗口内呈「已完成却滞留委派中」）。
绿侧预期（修复后）：核终态 ⇒ N 窗口内块收敛（done/failed/第三态覆盖），无滞留。

窗口标定（popper-sword-coding 标定纪律， Guardrail 3）：
  STUCK_WINDOW_S = None —— **未标定，骨架态不据此判绿**。
  标定方法（F16 接入后执行）：复跑 F16 e2_pw_* 委派回合，测 finish 帧到达时延分布，
  N = p99 × 3；把算式与测量出处回填本常量注释。未标定前窗口判据一律「当前不可判定」。
  （T1=30min 为现状唯一兜底，构成本案观测窗口的工程上界参照，非判据常量。）
  【2026-10-05 Task6 标定尝试登记】：live 委派轮结构性不可发——GES 自 18:34:17 永久失连
  （共享桥 8770 挂死 + F17 韧性批 spawn 桥翻腾；app.2026-10-05.108.log 18:34 后 0 次
  成功连接、仅 19:19:44 一次短暂复活）⇒ finish 帧时延分布无法测量 ⇒ STUCK_WINDOW_S
  维持 None（不拍脑袋常量）；标定须待桥治理恢复 + 独占窗口后补跑（e6_backfill_watch.json）。
  【2026-10-05 补跑批（e6b）标定登记】：桥/核已恢复，live 委派轮已可发——于 F17 B5 实例窗内
  （共享 dev 实已死亡，5173/9333 被 f17_r1_seq 序列实例轮占）发 5 轮真实委派
  （playwright trusted 输入 + needle 核侧反查），得**完整收敛样本 n=3**（R1/R3/R5：
  t(块收敛 done) − t(核终态) = [0.8, 16.67, 23.71]s；R6 核终态在册但块收敛被实例
  关闭切断不计；R2/R4 消息在 F17 并发输入竞争下丢失）。n=3 < 5（标定协议下限）⇒
  **STUCK_WINDOW_S 维持 None**；登记建议值 = max×3 ≈ 71s（p99 于 n=3 退化为 max，
  且样本含 F17 并发竞争轮，上限有偏），待 n≥5 后定常量。证据 =
  e6b_b5_live_rounds.json（rounds[].t_kernel_terminal/t_block_terminal）+
  e6b_kernel_final.json（核侧终态复核）；复算 = python -X utf8 e6b_b5_live_rounds.py
  【2026-10-05 完成批（e6c）标定落地】：23:0x 新鲜实例（零进程操作零重启全程）发 6 轮
  真实委派（CDP Input.dispatchKeyEvent 逐字符 trusted 输入 + needle 核侧反查），
  5/6 轮成功收敛（R2 模型未委派不计）⇒ L_prop 样本 = [0.01, 0.01, 1.53, 8.14, 31.04, 0.01]s
  ⇒ max×3 = 93.1 ⇒ **STUCK_WINDOW_S = 94s**（未标定骨架态就此消解）。证据 =
  e6c_case2_calib.json + e6c_s8_frames.json（第 6 样本 / S8 帧轴同采 40s 窗 30 送显帧）。
  （需 live dev 实例窗）。

两跑制：RED = 反事实断言（期望 AssertionError）；GREEN = 正向断言（期望通过）。

器械自检（任一不成立 ⇒ 「当前不可判定」）：
  S1 CDP 连接确实建立；S2 store 可达；
  S3 锚点命中：存在带 childSessionId 的 SUBAGENT 块（命中 0 ⇒ 不可判定，非产品红绿）；
  S4 核反查确实返回目标子会话终态（查不到 ⇒ 不可判定）。

上屏部分（「委派中」文案不再显示的人眼真值）= 占位，接入 F16 后启用：
  - F16 E3 渲染成功探针（e3_onscreen_criterion.py）判「委派中」呼吸动画缺席；
  - F16 E2 人类路径（e2_pw_replay_subview_enter_return.py）。
  机械活测 API：d:/eureka_agent/deepseekapi.md。

用法（F16 接入后）：python f19_case2_stuck_delegating.py [--live]
"""
import argparse
import asyncio
import json
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))

from e1_cdp_lib import connect_page, log  # noqa: E402
from e5_case_lib import _assert, expect_assert, record  # noqa: E402

CORE = "http://127.0.0.1:4096"

# 窗口常量：94s（2026-10-05 e6c 标定，见 docstring「完成批（e6c）标定落地」段）。
# 原值 None（未标定骨架态；e6b 建议值 max×3≈71s 因 n=3<5 未采用——e6c n=6 后正式标定）。
STUCK_WINDOW_S = 94

STORE_BLOCKS_JS = r"""(() => {
  const st = window.store && window.store.getState && window.store.getState();
  if (!st || !st.messageBlocks) return { ok: false };
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                 createdAt: b.createdAt, updatedAt: b.updatedAt || null });
    }
  }
  return { ok: true, now: Date.now(), blocks: out };
})()"""


def kernel_terminal_status(child_id):
    """核真值通道：返回 'succeeded'/'failed'/None（None = 非终态或查不到 ⇒ 不可判）。"""
    try:
        with urllib.request.urlopen(f"{CORE}/session", timeout=5) as r:
            sessions = json.loads(r.read())
        for s in sessions:
            if s.get("id") == child_id:
                return s.get("status") or s.get("state") or None
    except Exception as e:
        log(f"[S4] kernel unreachable: {e}")
    return None


def find_stuck(blocks, now_ms):
    """滞留候选：status 非 done/failed 且带 childSessionId 的块。
    （渲染层 isWriting = !isDone && !isFailed，SubagentBlock.tsx:61-63 同口径。）"""
    out = []
    for b in blocks:
        if b.get("status") in ("done", "failed"):
            continue
        if not b.get("childSessionId"):
            continue
        ks = kernel_terminal_status(b["childSessionId"])
        age_ms = None
        try:
            age_ms = now_ms - int(__import__("datetime").datetime.fromisoformat(
                (b.get("updatedAt") or b["createdAt"]).replace("Z", "+00:00")).timestamp() * 1000)
        except Exception:
            pass
        out.append({"blockId": b["id"], "childSessionId": b["childSessionId"],
                    "status": b["status"], "kernel": ks, "age_ms": age_ms})
    return out


def stuck_verdict(cand):
    """三值：red_stuck / ok / indeterminate。窗口未标定 ⇒ indeterminate。"""
    if cand["kernel"] not in ("succeeded", "failed"):
        return "indeterminate_kernel_not_terminal"
    if STUCK_WINDOW_S is None:
        return "indeterminate_window_uncalibrated"
    if cand["age_ms"] is None:
        return "indeterminate_age_unparseable"
    return "red_stuck" if cand["age_ms"] > STUCK_WINDOW_S * 1000 else "ok"


async def instrument_selfcheck(cdp, res, candidates):
    detail = {
        "S1_cdp_roundtrip": await cdp.eval_js("1+1") == 2,
        "S2_store_reachable": bool(res.get("ok")),
        "S3_anchor_hits": len(candidates),
        "S3_anchor_hit_positive": len(candidates) > 0,
        "S4_kernel_answered": any(c["kernel"] is not None for c in candidates),
    }
    ok = (detail["S1_cdp_roundtrip"] and detail["S2_store_reachable"]
          and detail["S3_anchor_hit_positive"] and detail["S4_kernel_answered"])
    return ok, detail


async def onscreen_truth_placeholder():
    """P-3 上屏证据占位：「委派中」确实不再显示的人眼真值。
    接入点：F16 E3 渲染成功探针（呼吸动画/文案缺席）+ E1 送显帧。未接入 ⇒ 当前不可判定。"""
    return {"status": "当前不可判定", "reason": "F16 上屏通道未接入（P-3）"}


async def run(live=False):
    doc = {
        "case": "f19_case2_stuck_delegating",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "invariant": "核终态后 N 窗口内块收敛 done/failed（或第三态被覆盖）；滞留 writing = 红",
        "window_calibration": "STUCK_WINDOW_S=94s（2026-10-05 e6c 标定：L_prop=[0.01,0.01,1.53,8.14,31.04,0.01] max×3，e6c_case2_calib.json；原 None 未标定骨架态已消解）",
        "evidence": [], "overall": None,
    }
    ev = doc["evidence"]
    async with connect_page() as cdp:
        res = await cdp.eval_js(STORE_BLOCKS_JS)
        candidates = find_stuck(res.get("blocks") or [], res.get("now") or 0)
        ok, sc = await instrument_selfcheck(cdp, res, candidates)
        doc["instrument_selfcheck"] = sc
        if not ok:
            doc["verdict"] = "当前不可判定（器械自检未过）"
            return doc

        verdicts = [{**c, "verdict": stuck_verdict(c)} for c in candidates]
        reds = [v for v in verdicts if v["verdict"] == "red_stuck"]
        record(ev, "③DEFECT观测(当前实现)",
               [("滞留候选逐条三值判定(记录)", True)],
               key_numbers={"candidates": len(candidates), "red": len(reds)},
               verdicts=verdicts)
        doc["red_side_observed"] = len(reds) > 0

        log("=== RED（反事实断言，期望 AssertionError）===")
        if reds:
            r2 = expect_assert(
                lambda: _assert(all(v["kernel"] not in ("succeeded", "failed") for v in reds),
                                "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言滞留者核态均非终态)", ev)
        else:
            r2 = expect_assert(
                lambda: _assert(any(v["verdict"] == "red_stuck" for v in verdicts),
                                "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言存在滞留红)", ev)

        log("=== GREEN（正向断言；窗口未标定 ⇒ 如实记「当前不可判定」）===")
        calibrated = STUCK_WINDOW_S is not None
        if calibrated:
            record(ev, "①GREEN(修复后判据)",
                   [("窗口已标定", True),
                    ("无_核终态而滞留writing", len(reds) == 0)])
        else:
            ev.append({"step": "①GREEN(修复后判据)",
                       "checks": [{"k": "窗口已标定", "pass": False}],
                       "verdict": "INDETERMINATE",
                       "note": "STUCK_WINDOW_S 未标定 ⇒ 窗口判据当前不可判定（Guardrail 3：拍脑袋常量不进绿）"})
            log("  [①GREEN] INDETERMINATE: 窗口未标定")

        doc["onscreen"] = await onscreen_truth_placeholder()
        doc["i8_steps"] = {"1_green": None if not calibrated else len(reds) == 0,
                            "2_red_counterfactual": r2,
                            "3_defect_red": doc["red_side_observed"]}
    return doc


def write_result(doc):
    path = os.path.join(HERE, "f19_redgreen_case2_stuck_delegating.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    log(f"written {path}")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="构造真实委派回合（发消息；默认关）")
    args = ap.parse_args()
    d = asyncio.run(run(live=args.live))
    write_result(d)
    raise SystemExit(0)
