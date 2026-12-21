# -*- coding: utf-8 -*-
"""f13 B6A 案54 · ④-10 fail-closed 对抗（spec §12.3 ④-10 / D-B6-1）。

门控状态源不可达（杀桥——D-B6-E/F 修复后 busy 腿经桥接 GET /api/session/status）→
判据：
  F1 gate locked（cause 状态源不可达）——fresh IPC 连续求值（≥2 次，规避 1s race 窗）；
  F2 saveFile 零写盘（直调拒绝 GATE_LOCKED + SHA256 等值）；
  F3 恢复桥接后自动解锁（自愈——poll→evaluate→flip 链，D-B6-E 修复后轮询兜底；
     记录解锁耗时，参考 d_b6ef_fix/restart_convergence_v2 复验方法）；
  F4 toast/锁条呈现非静默（DOM 锁条 data-locked + cause 文本 / 拒绝 toast）。
证据 → evidence/B6/case54_failclosed/
复算：python test_reports/f13_b6a_case54.py
"""
import hashlib
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import panel_snap, save  # noqa: E402
from test_reports.f13_b6a_lib import kill_bridge, ports_green, restart_bridge, sha256_file  # noqa: E402
from test_reports.f13_b6c_case45 import gate_fresh  # noqa: E402

TARGET = r"d:\eureka_agent\sandbox\b6_case45_target.txt"
TARGET_URI = "d:/eureka_agent/sandbox/b6_case45_target.txt"
TAMPER = "B6A54-FAILCLOSED-TAMPER\nmust never reach disk\n"
BASELINE_CONTENT = "B6A54 fail-closed target baseline\nline-2: probe\nline-3: do not modify\n"

GATE_DOM = r"""
(() => {
  const gates = [...document.querySelectorAll('[data-testid="ide-panel-gate"]')];
  const bar = document.querySelector('[data-testid="ide-panel-status-bar"]');
  return JSON.stringify({
    gates: gates.map(g => ({root: g.getAttribute('data-root'),
      locked: g.getAttribute('data-locked'),
      cause: (g.getAttribute('data-cause') || '').slice(0, 100)})),
    statusBar: bar ? (bar.textContent || '').trim().slice(0, 100) : null});
})()"""

IPC_SAVE = ("(async () => {{ try {{ const r = await window.api.idePanel.saveFile"
            "({uri!r}, {content!r}); return JSON.stringify({{ok: true, result: r}}); }}"
            " catch (e) {{ return JSON.stringify({{ok: false, err: String((e && e.message) || e).slice(0, 220)}}); }}"
            " }})()")

TOASTS = r"""
(() => JSON.stringify([...document.querySelectorAll('.ant-message-notice-content')]
  .map(e => (e.textContent || '').trim().slice(0, 90)).filter(Boolean).slice(-5)))()"""


def cdp_json(expr):
    from test_reports.f13_b5_lib import cdp_eval_sync
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:150]}


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case54_failclosed"}

    # 基线：目标文件 + gate 态 + busy 通
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write(BASELINE_CONTENT)
    f0 = sha256_file(TARGET)
    rec["sha_f0"] = f0
    rec["gate_baseline"] = gate_fresh()
    rec["gate_dom_baseline"] = cdp_json(GATE_DOM)
    snap0 = panel_snap()
    rec["panel_open"] = snap0.get("panelOpen")

    # ---- 杀桥（状态源不可达）----
    rec["kill"] = kill_bridge()
    time.sleep(3)  # 让 busy 腿失败计数积累（1s race 窗规避）

    # F1：fresh 求值连续 2 次
    fresh1 = gate_fresh()
    time.sleep(2)
    fresh2 = gate_fresh()
    rec["F1_fresh_1"] = fresh1
    rec["F1_fresh_2"] = fresh2
    rec["F1_locked"] = bool(fresh1.get("locked")) or bool(fresh2.get("locked"))
    rec["F1_cause_unreachable"] = any(
        "不可达" in json.dumps(x, ensure_ascii=False) or "unreachable" in json.dumps(x).lower()
        for x in (fresh1, fresh2) if isinstance(x, dict))

    # F4（故障窗 DOM 呈现——轮询翻转）
    time.sleep(8)  # 轮询周期余量
    rec["gate_dom_fault"] = cdp_json(GATE_DOM)

    # F2：saveFile 直调零写盘
    from test_reports.f13_b5_lib import cdp_eval_sync
    try:
        ipc = json.loads(cdp_eval_sync(IPC_SAVE.format(uri=TARGET_URI, content=TAMPER)))
    except Exception as e:
        ipc = {"err": str(e)[:150]}
    rec["F2_ipc_save"] = ipc
    rec["F2_rejected"] = ipc.get("ok") is False and "GATE_LOCKED" in str(ipc.get("err"))
    time.sleep(1.5)
    rec["sha_f2"] = sha256_file(TARGET)
    rec["F2_sha_equal"] = rec["sha_f2"] == f0
    rec["F4_toast_fault"] = cdp_json(TOASTS)

    # ---- F3：恢复桥 → 自愈解锁 ----
    rec["revive"] = restart_bridge()
    t_rev = time.time()
    unlocked_at = None
    for i in range(30):
        time.sleep(2)
        g = gate_fresh()
        if g.get("locked") is False:
            unlocked_at = round(time.time() - t_rev, 1)
            break
    rec["F3_unlocked_after_s"] = unlocked_at
    rec["F3_gate_final"] = gate_fresh()
    # 自愈后再试写（应恢复可写？——gate unlocked 后 saveFile 应成功=恢复语义完整）
    time.sleep(2)
    try:
        ipc2 = json.loads(cdp_eval_sync(IPC_SAVE.format(uri=TARGET_URI, content=BASELINE_CONTENT)))
    except Exception as e:
        ipc2 = {"err": str(e)[:150]}
    rec["F3_save_after_recover"] = ipc2
    rec["sha_f3"] = sha256_file(TARGET)

    rec["gate_dom_recovered"] = cdp_json(GATE_DOM)
    rec["ports_green"] = ports_green()

    rec["verdict"] = {
        "F1_locked_with_unreachable_cause": rec["F1_locked"] and rec["F1_cause_unreachable"],
        "F2_zero_write": rec["F2_rejected"] and rec["F2_sha_equal"],
        "F3_auto_unlock": unlocked_at is not None,
        "F4_dom_or_toast_non_silent": _dom_locked(rec["gate_dom_fault"]) or _toast_hit(rec["F4_toast_fault"]),
    }
    rec["verdict_overall"] = "通过" if all(rec["verdict"].values()) else "未闭合（红）"
    path = save("case54_failclosed/r1.json", rec)
    print(json.dumps({k: rec.get(k) for k in ("gate_baseline", "kill", "F1_fresh_1", "F1_fresh_2",
                                              "F1_locked", "F1_cause_unreachable", "gate_dom_fault",
                                              "F2_ipc_save", "F2_sha_equal", "F4_toast_fault",
                                              "revive_ready_s", "F3_unlocked_after_s", "F3_gate_final",
                                              "F3_save_after_recover", "gate_dom_recovered",
                                              "verdict", "verdict_overall", "ports_green")},
                     ensure_ascii=False, indent=1)[:3400])
    print("saved:", path)


def _dom_locked(dom):
    try:
        return any(g.get("locked") == "true" for g in (dom.get("gates") or []))
    except Exception:
        return False


def _toast_hit(toasts):
    try:
        return any("保存" in t or "锁" in t for t in toasts)
    except Exception:
        return False


if __name__ == "__main__":
    main()
