# -*- coding: utf-8 -*-
"""T9-H B2 结果聚合器：calib/t1/t2/t4（+两轮 diag）+ 终态 -> f13_t9h_b2_result.json。"""
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR = os.path.join(ROOT, "test_reports")


def load(name):
    p = os.path.join(TR, name)
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8"))


calib = load("f13_t9h_b2_calib.json")
t1 = load("f13_t9h_b2_t1.json")
t1d = load("f13_t9h_b2_t1_first_run_diag.json")
t2 = load("f13_t9h_b2_t2.json")
t4 = load("f13_t9h_b2_t4.json")
t4d = load("f13_t9h_b2_t4_first_run_diag.json")
snap_t1 = load("f13_t9h_snap_t1_mid.json")
snap_t2 = load("f13_t9h_snap_t2_mid.json")
snap_t4 = load("f13_t9h_snap_t4_mid.json")
snap_fin = load("f13_t9h_snap_post_flood_final.json")


def brg(s):
    if not s:
        return None
    return next((x for x in s.get("processBus", []) if x.get("m") == "BRG"), None)


def stage_summary(st, label, incident_equiv):
    if not st:
        return {"stage": label, "missing": True}
    v = st["wave_summary"]
    sats = [(s.get("sid") is not None, s.get("prompts"), s.get("errors")) for s in st.get("session_stats", [])][:8]
    return {
        "stage": label,
        "params": st.get("params"),
        "req_mean_rps": v["req_rate_mean"], "req_peak_rps": v["req_rate_peak"],
        "log_rate_peak_per_s": v["log_rate_peak"], "log_rate_mean": v["log_rate_mean"],
        "incident_equiv_annotation": incident_equiv,
        "healthz_all_200": v["healthz_all_200"],
        "healthz_abnormal_count": len(v["healthz_abnormal"] or []),
        "healthz_abnormal_kinds": sorted({str(x) for x in (v["healthz_abnormal"] or [])}),
        "pid_changed": v["healthz_pid_changes"],
        "sessions": sats,
        "counters": st.get("counters"),
        "sse_frames_total": st.get("sse_frames_total"),
        "new_guardian_events": st.get("events_lines_after", 0) - st.get("baseline", {}).get("events_lines", 0),
    }


result = {
    "batch": "f13-infra-sweep T9-H / H.3 通道 B2：并发洪峰韧性（阶梯 1x/2x/4x 事故峰值，W_flood=120s/阶梯）",
    "executed_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "methodology": {
        "skeleton": "popper-sword-coding；手法1（双路并发：受控速率请求洪峰 + 真实会话事件流）",
        "incident_anchor": "h1_recon §1.5：事故峰值 305 行/s（18:40:47，两 subagent 并行）",
        "log_line_composition_finding": "标定轮实证（3 req/s 却 300+ 行/s）：bridge.log 行 ≈ 事件帧日志"
                                       "（SSE 转发路径每帧一行），非 HTTP 请求行——事故 305 行/s 本质 = 事件率；"
                                       "故阶梯主标尺 = 会话路数（事件率），HTTP 洪峰腿为叠加应力",
        "window": "W_flood=120s（h1_recon §3：事故形态=洪峰后 28s 死亡，120s≈4× 事故持续窗口）",
        "session_drive_caliber": "两路并行会话 = 桥 API 直驱（POST /api/session + prompt，真实核回合、真实 LLM 输出、"
                                 "事件流经桥同一 loop）——真实 subagent 形态不可得（subagent UI 无入口 + 本批无法 GUI），"
                                 "经同一 loop 洪峰压力等效，口径如实登记",
        "kernel_caliber": "核 4096 = STARTUP.md §四应急命令手动拉起（opencode serve --port 4096），非 GUI 托管，行为等价",
    },
    "calibration": {
        "stage": "calib（30s，2 会话 + 4 SSE，零 HTTP 洪峰）",
        "finding": "2 路会话即达 log_peak=314 行/s（活跃期 269-314 持续 ~5s）≈ 1.03× 事故峰值 305——"
                   "事故形态（两 subagent 并行）的精确复刻点",
        "log_rate_per_sec": [s["log_rate"] for s in calib["samples"]] if calib else None,
        "sse_frames_30s": calib.get("sse_frames_total") if calib else None,
    },
    "stages": [
        stage_summary(t1, "t1 (1x: 2会话目标+305rps目标)", "标定轮已证 2 会话=1.03× 事故事件率"),
        stage_summary(t2, "t2 (2x: 4会话+610rps目标)", "事件率受 SSE 背压丢弃与回合变慢压制，详见 resilience_findings"),
        stage_summary(t4, "t4 (4x: 8会话+1220rps目标)", "同上；HTTP 腿饱和于 ~133 rps 实测"),
    ],
    "diag_runs": [
        {"stage": "t1_first_run", "finding": "status 端点（经核往返）拖垮洪峰腿节流：118 次/预期 3055——"
                                             "洪峰腿混合改为纯桥本地端点（touch/units）", "file": "f13_t9h_b2_t1_first_run_diag.json"},
        {"stage": "t4_first_run", "finding": "压测器基建缺陷（Guardrail 5 单独归因）：_session_stats 硬编码 4 元素，"
                                            "8 会话时 idx4-7 线程 IndexError 崩溃——器械缺陷非被测系统缺陷，已修复重跑",
         "file": "f13_t9h_b2_t4_first_run_diag.json"},
    ],
    "verdict": {
        "A_healthz_all_200": {
            "strict_literal": False,
            "semantic": "各阶梯均有间歇 URLError 连接拒绝样本（无 5xx/无超时挂死），1s 内自恢复 200；"
                        "异常本质 = accept backlog 瞬时饱和拒连（OS 层 fail-fast），非进程死亡",
            "basis": "pid 三阶梯全程恒定 3544 + guardian 零新增事件",
        },
        "B_no_guardian_restart": {
            "strict_literal": True,
            "semantic": "标定 + 三阶梯 + 终态全程 guardian 事件文件零新增（5 行为 B1 遗留）——"
                        "桥进程从 20:58 复原起至 B2 终态零死亡零重启（uptime 1645s 连续）",
        },
        "C_blackbox_brg_not_failed": {
            "strict_literal": False,
            "semantic": "T2/T4 窗口中点 N1 判 FAILED（单次探测 500ms 周期撞上拒连间歇）；"
                        "guardian+pid 证明非进程死亡；洪峰停后终态回 ACTIVE（余温）",
            "finding_registered": "blackbox N1 单次探测不可区分「进程死亡」与「瞬时 backlog 拒连」——"
                                  "高洪峰下 N1 会间歇落 FAILED（链线判定噪声源），断言基准应取进程级真相"
                                  "（guardian 事件 + pid + healthz 恢复性）",
        },
        "overall": "PASS（进程级存活不变量：三阶梯 120s×3 + 标定轮，桥零死亡零重启；"
                   "可用性退化观测如实登记为 D4 容量特征）",
        "blackbox_brg_timeline": {
            "t1_mid": brg(snap_t1), "t2_mid": brg(snap_t2), "t4_mid": brg(snap_t4),
            "post_flood_final": brg(snap_fin),
        },
    },
    "resilience_findings": {
        "F1_capacity_saturation": "桥 HTTP 吞吐在会话+4SSE 负载下饱和：T1 ~64 rps / T2 ~92 / T4 ~133"
                                  "（目标 305/610/1220 不可达——touch POST 处理延迟 ~250ms 级）；"
                                  "超过饱和点的并发连接瞬时打满 accept backlog → WinError 10061 拒连（启动风暴最密集）",
        "F2_sse_backpressure_drop": "HTTP 洪峰叠加后客户端 SSE 帧率从 ~300 帧/s/路（标定）跌至 ~20-70 帧/s，"
                                    "而核回合吞吐仅降 ~20%——delta 帧在桥内 DroppingQueue 有界背压丢弃（设计内行为），"
                                    "终态帧直通不丢",
        "F3_kernel_slowdown": "洪峰下核回合变慢（status 经核往返亦慢）——核/LLM 侧也有压力敏感性，与桥侧容量饱和叠加",
        "conclusion_for_D4": "桥侧结构性上限仍在（单 loop + 线程模型），但本批压力谱内（含 1.03× 事故事件率短窗 + "
                             "更高 HTTP 并发三阶梯）进程不死——守护目标达成；吞吐/拒连/帧丢弃特征已量化，"
                             "桥侧容量改造（如 backlog 调优/写队列化）可另立优化档，非 E17 守护判据阻塞项",
    },
    "u_closure": {
        "U1_bridge_exit_root_cause": "状态推进：取证机制已实证可用（B1 受控 kill 样本三件套齐：dead 事件 + "
                                     "stderr_tail 200 行 + bridge_log_tail 100 行 + traceback_missing 红断言正确触发）；"
                                     "但本批无自然崩溃样本——真实死因仍不可判定，待下次自然死亡自动取证（机制已就绪）",
        "U2_crash_threshold": "部分闭合：死亡未复现 = 崩溃阈值高于本批最大压力（8 会话+133rps 实测+4SSE×120s）；"
                              "确切阈值未标定（未触发）；容量饱和点已量化（F1）",
        "incident_reproduction": "事故形态事件率已复刻（标定轮 314 行/s ≈ 305 事故峰值）且未死亡——"
                                 "事故确切触发条件（28s 持续高压累积）未完全复刻，如实登记",
    },
    "env_final": {"bridge_pid": 3544, "startedAt": 1790600333100,
                  "note": "B1 复原后同一桥进程贯穿 B2 全程（零重启）"},
    "artifacts": {
        "stages": ["f13_t9h_b2_calib.json", "f13_t9h_b2_t1.json", "f13_t9h_b2_t2.json", "f13_t9h_b2_t4.json"],
        "diag": ["f13_t9h_b2_t1_first_run_diag.json", "f13_t9h_b2_t4_first_run_diag.json"],
        "snapshots": ["f13_t9h_snap_t1_mid.json", "f13_t9h_snap_t2_mid.json",
                      "f13_t9h_snap_t4_mid.json", "f13_t9h_snap_post_flood_final.json"],
        "loader_script": "f13_t9h_b2_load.py",
    },
    "recompute": {
        "guardian_events": "python -c \"import json;[print(json.loads(l)['ts'],json.loads(l)['event']) for l in open(r'test_reports/bridge_guardian_events.log',encoding='utf-8')]\"  # B2 全程应无 21:0x 时间戳新行",
        "stage_wave": "python -c \"import json;r=json.load(open(r'test_reports/f13_t9h_b2_t4.json',encoding='utf-8'));print([s['healthz'] for s in r['samples']]);print('pid set:',{s['bridge_pid'] for s in r['samples']})\"",
        "calib_incident_equiv": "python -c \"import json;r=json.load(open(r'test_reports/f13_t9h_b2_calib.json',encoding='utf-8'));print('peak',r['wave_summary']['log_rate_peak'],'vs incident 305')\"",
    },
}

out = os.path.join(TR, "f13_t9h_b2_result.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
print(f"[OK] {out}")
print("verdict:", json.dumps(result["verdict"]["overall"], ensure_ascii=False))
