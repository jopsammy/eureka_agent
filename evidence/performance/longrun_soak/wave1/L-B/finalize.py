# -*- coding: utf-8 -*-
"""L-B finalize：把共享桥重启归因与观测性残差写入证据（不改判定，仅补充归因/证据）。"""
import json
import os

LB = os.path.join(r"D:\eureka_agent", "test_reports", "longrun_soak", "wave1", "L-B")
RUN = os.path.join(LB, "run_full_20261205_1")

ATTRIBUTION = {
    "event": "shared_bridge_8770_owner_changed_during_run",
    "owner_before": {"pid": 38020, "sidecar_bridgePort": 8770,
                     "kernelBaseUrl": "http://127.0.0.1:23336"},
    "owner_after": {"pid": 27576, "sidecar_bridgePort": 8770,
                    "kernelBaseUrl": "http://127.0.0.1:23336"},
    "attribution": "EXTERNAL — start_dev.py --replace --foreground 于 02:54:19 启动"
                   "（pid 3004），其拉起 bridge_standalone 看护（pid 36964, 02:54:21），"
                   "该看护于 02:54:29 cleared 旧 sidecar(pid 38020)、02:54:31 bootstrap "
                   "新桥(pid 27576)。非 L-B 触发。",
    "evidence": [
        "test_reports/bridge_standalone_events.log: "
        "sidecar_stale_cleared sidecar_pid=38020 @02:54:29; "
        "respawn reason=bootstrap pid=27576 @02:54:31; respawn_ok @02:54:32",
        "guardian pid=36964 create=02:54:21 ppid=3004 cmdline='start_dev.py --replace --foreground' (pid 3004 create=02:54:19)",
        "L-B samples @02:54:22 avail_mb=11290.3, proc cpu≈0, kernel RSS 156.8MB, bridge RSS 60.6MB (无资源压力)",
        "L-B isolated sidecar run_full_.../logs/bridge_instance.json = pid 38728 / bridgePort 26082 / kernelBaseUrl 26081（未写共享 sidecar）",
        "共享 sidecar 内容指向 kernelBaseUrl 23336 / bridgePort 8770（共享核/桥），非 L-B 的 26081/26082",
    ],
    "not_caused_by_L_B": True,
    "strict_zero_touch": "FAIL(owner changed) — 但归因外部 start_dev --replace",
    "coordination_note": "按 AGENTS §4.15 N-A/协同通告：跨线重载/清场须先协同通告；"
                         "本次 start_dev --replace 替换了共享桥，建议中层核查该 start_dev 由何方拉起并留痕。",
    "shared_kernel_unchanged": True,
    "shared_hsg_unchanged": True,
}

FINDINGS = [
    {"id": "OBS-1", "severity": "info",
     "title": "bridge /api/session/status|active 在并发风暴下返回 503",
     "detail": "full run: bridge status storm calls=1365, 503=168 (~12%); active poll calls=1359,"
               " 503=139。风暴期与核端 20 并发 status 风暴叠加；核 /session/status 走 K1 fail-closed"
               "（active_session_ids 收集失败→503，不误报 idle）。属过载 fail-closed 行为，非崩溃/泄漏。",
     "suggestion": "如判定为缺陷：核查 bridge _handle_session_status 对核 status 超时的退避与池隔离；"
                   "但需先确认是否属预期 fail-closed（K1）。风险：改为缓存/降级可能误报 idle。"},
    {"id": "OBS-2", "severity": "info",
     "title": "风暴期客户端延迟触 4s 上限",
     "detail": "latency_storm last_p95: status≈4024ms / list≈4029ms / active≈4025ms（=客户端 timeout=4s）。"
               "20+10 并发 status + SSE 连接风暴叠加时饱和。闲置同负载窗口 p95 末窗<首窗（未退化）。",
     "suggestion": "如需改善风暴期体验：评估 bridge/核 status 快路径的并发隔离；风暴属极端负载。"},
    {"id": "OBS-3", "severity": "info",
     "title": "healthz.counters.event_append_lag_ms 随闲置单调增至 ~607s",
     "detail": "event_lag 73ms→606733ms；同期 queue_depth=0、events_appended 增长正常、无积压。"
               "疑似该指标语义为『距上次 append 的时长』而非 outbox backlog；闲置期无 append 故增长。",
     "suggestion": "核对 event_port counters.event_append_lag_ms 语义；若确为“距上次 append”，"
                   "建议标注语义或改名，避免误读为积压。"},
    {"id": "OBS-4", "severity": "info",
     "title": "lease_conflicts_total 随回合增长至 1220（约 1/回合）",
     "detail": "10 会话并发于固定 1 shard，1230 回合；lease 计数 9→1220。需确认该计数语义（冲突/获取）。",
     "suggestion": "核对 healthz.counters.lease_conflicts_total 与 lease_acquired_total 语义；"
                   "单 shard 多会话争用属预期即无需修。"},
]

RESIDUAL = [
    "soak 时长 ~11.5min（1230 回合 + 300s 闲置 + 风暴）；RSS 斜率在 300s 闲置窗口内判定（delta<阈值）。",
    "共享桥 8770 在本 run 期间被外部 start_dev --replace 替换（见附录 A），严格零触碰判定 FAIL-外部归因。",
    "DB 由 111.5MB→123.0MB（1230 回合持久事件 ~9.3KB/回合），WAL 4.24→6.02MB（ratio 1.15，有界）。",
    "bridge/kernel 风暴期 503/4s 上限为过载观测项，非确认缺陷；未改动业务代码。",
]


def load(p):
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def dump(p, obj):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def main():
    for base in (RUN, LB):
        rp = os.path.join(base, "result.json")
        cp = os.path.join(base, "cleanup.json")
        if os.path.exists(rp):
            r = load(rp)
            r["shared_attribution"] = ATTRIBUTION
            r["findings_observational"] = FINDINGS
            r["residual"] = RESIDUAL
            dump(rp, r)
        if os.path.exists(cp):
            c = load(cp)
            c["shared_attribution"] = ATTRIBUTION
            dump(cp, c)

    appendix = []
    appendix.append("")
    appendix.append("## 附录 A｜共享桥 8770 owner 变更归因（外部）")
    appendix.append("")
    appendix.append("严格零触碰判定 = **FAIL（owner 变更）**，但归因为**外部** `start_dev.py --replace --foreground`：")
    appendix.append("")
    appendix.append("- 02:54:19 新进程 pid=3004 `start_dev.py --replace --foreground` 启动；")
    appendix.append("- 02:54:21 其拉起 `bridge_standalone` 看护 pid=36964；")
    appendix.append("- 02:54:29 看护 cleared 旧 sidecar(pid=38020)；02:54:31 `respawn reason=bootstrap` 新桥 pid=27576；")
    appendix.append("- 02:54:22 L-B 采样：avail=11290MB、本进程 CPU≈0、kernel 156MB / bridge 61MB —— 无资源压力；")
    appendix.append("- L-B 隔离 sidecar = pid 38728 / port 26082 / kernelBaseUrl 26081；共享 sidecar 指向 23336/8770（非 L-B）。")
    appendix.append("")
    appendix.append("证据：`test_reports/bridge_standalone_events.log`；`bridge_standalone_guard.json`；本 run `samples.jsonl`。")
    appendix.append("共享核 23336(pid 37500)/HSG 8779(pid 39180) **未变更**；当前共享栈健康（kernel ready / bridge 200）。")
    appendix.append("")
    appendix.append("## 附录 B｜观测性残差（非确认缺陷，未改业务代码）")
    appendix.append("")
    for f in FINDINGS:
        appendix.append("- **%s %s**：%s" % (f["id"], f["title"], f["detail"]))
        appendix.append("  - 建议/风险：%s" % f["suggestion"])
    appendix.append("")
    appendix.append("## 附录 C｜残差清单")
    appendix.append("")
    for x in RESIDUAL:
        appendix.append("- %s" % x)
    appendix.append("")
    text = "\n".join(appendix)

    for base in (RUN, LB):
        rp = os.path.join(base, "RESULT.md")
        if os.path.exists(rp):
            with open(rp, "r", encoding="utf-8") as fh:
                cur = fh.read()
            if "附录 A｜共享桥" not in cur:
                with open(rp, "a", encoding="utf-8") as fh:
                    fh.write(text)
    with open(os.path.join(LB, "ATTRIBUTION.md"), "w", encoding="utf-8") as fh:
        fh.write("# L-B 共享桥重启归因与观测残差\n" + text)
    print("FINALIZE_OK")


if __name__ == "__main__":
    main()
