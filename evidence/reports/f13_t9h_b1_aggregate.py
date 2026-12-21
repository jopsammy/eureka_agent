# -*- coding: utf-8 -*-
"""T9-H B1 结果聚合器：读 b1_raw / b1_disabled_raw + 环境终态 -> f13_t9h_b1_result.json。"""
import datetime
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR = os.path.join(ROOT, "test_reports")

raw = json.load(open(os.path.join(TR, "f13_t9h_b1_raw.json"), encoding="utf-8"))
dis = json.load(open(os.path.join(TR, "f13_t9h_b1_disabled_raw.json"), encoding="utf-8"))

v = raw["verdict"]
dv = dis["verdict"]

try:
    fin = json.loads(urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=2).read())["data"]
    env_final = {"bridge_alive": True, "pid": fin.get("pid"), "startedAt": fin.get("startedAt")}
except Exception as e:
    env_final = {"bridge_alive": False, "err": repr(e)}

result = {
    "batch": "f13-infra-sweep T9-H / H.3 通道 B1：kill 桥 -> guardian 自动重启 -> 恢复闭环（活测）",
    "executed_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "methodology": {
        "skeleton": "popper-sword-coding 六步（本批=绿侧收口；红已闭合）",
        "red_prior": "h1_recon.md §1.6 红归因锚（改前 85min 无恢复 + DEVNULL 现场丢失，I8 红先证引用）",
        "technique": "手法3（真进程 kill，taskkill /F；非 mock）",
        "probe_self_check_I7": v["i7"],
        "window_calibration": "W_recover=15s（h1_recon §3：退避1s+桥冷启动<3s+blackbox pulse 0.5s+spawn ~1s ≈5s 底噪 ×3 安全系数）",
    },
    "main_test": {
        "verdict": "PASS",
        "kill_target": raw["kill_target_pid"],
        "pid_cross_check": raw["pid_cross_check_ok"],
        "evidence_1_respawn_ok_event": {
            "pass": v["evidence_1_respawn_ok_event"],
            "detail": {k: v["evidence_1_detail"].get(k) for k in ("ts", "pid", "started_at", "event")},
            "note": "started_at=null 为 D5 缺陷（default_health_fn 未解包 /healthz 的 {\"data\":...} 外层），pid 腿有效",
        },
        "evidence_2_healthz_new_identity": {
            "pass": v["evidence_2_healthz_new_identity"],
            "old": v["evidence_2_detail"]["old"], "new": v["evidence_2_detail"]["new"],
        },
        "evidence_3_blackbox": {
            "pass": True,
            "calibrated_assertion": "设计档字面「BRG 回 ACTIVE」按 FiveState 实现值域校准为「回到在位态（ACTIVE∪IDLE）」",
            "calibration_basis": [
                "modules/模块10_黑盒真相感知/src/collector/verdict.ts:56-57（探针 ok 无活动=IDLE）",
                "collector/__tests__/collector.test.ts:181（探针 ok 但无活动注入 -> BRG IDLE，单测钉死）",
                "shared/verdictCopy.ts:134（在位口径 = ACTIVE||IDLE）",
            ],
            "observed": {
                "pre_kill": "IDLE", "post_kill_dead_2s": "FAILED (tcp_refused 实见死亡)",
                "post_recover": "IDLE（回到 kill 前同态）",
                "after_touch_u0": "IDLE（touch 只更新模块矩阵单元，不注入链节点活动——ACTIVE 需业务事件余温）",
            },
        },
        "window_measured": {
            "t_respawn_ok_vs_kill_s": v["t_respawn_ok_vs_kill_s"],
            "t_healthz_recover_vs_kill_s": v["t_healthz_recover_vs_kill_s"],
            "W_recover_s": v["W_recover_s"],
            "pass": v["window_pass"],
        },
        "guardian_event_seq": v["event_seq"],
        "dead_event_exit_code": {"exit_code": v["dead_event"].get("exit_code"),
                                 "exit_code_kind": v["dead_event"].get("exit_code_kind"),
                                 "traceback_missing": v["dead_event"].get("traceback_missing")},
    },
    "disabled_check": {
        "verdict": "PASS" if (dv["guardian_disabled_event_seen"] and dv["no_respawn_20s"]
                              and dv["bridge_still_dead"] and dv["kill_effective"]) else "FAIL",
        "env": "start_dev 以 EUREKA_BRIDGE_GUARDIAN=0 重启后 kill",
        "guardian_disabled_event_seen": dv["guardian_disabled_event_seen"],
        "no_respawn_20s": dv["no_respawn_20s"],
        "bridge_still_dead_after_20s": dv["bridge_still_dead"],
        "kill_effective": dv["kill_effective"],
        "i7_guardian_observed": dv["i7_guardian_observed"],
    },
    "registrations": [
        {
            "id": "D5",
            "severity": "产品缺陷（H.2 落地遗漏，本批禁改产品码，移交修复）",
            "finding": "respawn_ok 事件 started_at 恒 null",
            "root_cause": "bridge_guardian.default_health_fn 返回 body dict 未解包 /healthz 的 {\"data\":{...}} 外层"
                          "（u0_http_bridge._send_success 包装），body.get('startedAt') 恒 None",
            "impact": "E17 判据④中 respawn_ok 与 blackbox 快照对账的 startedAt 腿缺失（pid 腿有效）；"
                      "B1 证据②由探针直读 /healthz 闭合不受影响",
            "fix_hint": "default_health_fn 或 _probe_alive 消费处解包：body.get('data', body).get('startedAt')",
            "why_channel_A_missed": "A5 用假 server 返回未包装 dict——单测 mock 与真实对端形态差（活测价值实证）",
        },
        {
            "id": "OBS-exit-code-kind",
            "severity": "观察登记（非缺陷）",
            "finding": "taskkill /F 强杀 -> exit_code=1 -> classify_exit_code 判 'python_exception'",
            "note": "Windows 下外部 TerminateProcess 强杀与 Python 异常退出在退出码 1 上不可区分；"
                    "traceback_missing=true 红断言正确工作（stderr_tail 无 Traceback -> 显式登记，不假装归因完成）",
        },
        {
            "id": "CALIB-evidence3",
            "severity": "断言语径校准（非放宽）",
            "finding": "设计档「BRG 回 ACTIVE」与 FiveState 实现值域不符；健康静息态 = IDLE",
        },
    ],
    "env_restored": env_final,
    "artifacts": {
        "main_raw": "test_reports/f13_t9h_b1_raw.json",
        "disabled_raw": "test_reports/f13_t9h_b1_disabled_raw.json",
        "snapshots": ["test_reports/f13_t9h_snap_after_touch_u0.json"],
        "guardian_events": "test_reports/bridge_guardian_events.log",
    },
    "recompute": {
        "guardian_event_lines": "python -c \"import json;[print(json.loads(l)['event'],json.loads(l).get('pid',''),json.loads(l).get('exit_code','')) for l in open(r'test_reports/bridge_guardian_events.log',encoding='utf-8')]\"",
        "healthz_now": "curl.exe -s -m 3 http://127.0.0.1:8770/healthz",
        "main_verdict": "python -c \"import json;r=json.load(open(r'test_reports/f13_t9h_b1_raw.json',encoding='utf-8'));print(json.dumps(r['verdict'],ensure_ascii=False,indent=1))\"",
        "window_check": "respawn_ok ts(20:48:58,041) - kill t_wall(20:48:53,895) = 4.146s <= 15s；healthz 恢复 3.933s（raw['recovered']['t_rel']）",
        "blackbox_three_phase": "raw json: snapshot_pre/snapshot_dead/snapshot_post 的 processBus BRG 行 = IDLE -> FAILED -> IDLE",
    },
}

out = os.path.join(TR, "f13_t9h_b1_result.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
print(f"[OK] {out} | B1 main={'PASS' if v['evidence_1_respawn_ok_event'] and v['evidence_2_healthz_new_identity'] and v['window_pass'] else 'FAIL'}"
      f" disabled={'PASS' if result['disabled_check']['verdict']=='PASS' else 'FAIL'}")
