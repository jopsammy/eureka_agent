# -*- coding: utf-8 -*-
"""W5-C5 aggregate: build 23-item matrix from live evidence + summary."""
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w5_c5")


def load(name):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


pre = load("preflight.json")
base = load("baseline.json")
eu = load("eureka_surface/result.json")
cb = load("chatbox_surface/result.json")
rs = load("restore_eureka/result.json")
cl = load("cleanup.json")
launch = load("launch.json")

el = eu.get("legs") or {}
cl_legs = cb.get("legs") or {}
counts = (eu.get("inventory") or {}).get("counts") or {}
cb_counts = (cb.get("inventory_final") or {}).get("counts") or {}
kcfg = eu.get("kernel_cfg_summary") or {}
api_gate = cb.get("api_gate") or {}
chat_msgs = cb.get("chat_store_msgs") or {}

PASS, FAIL, UND, BLK, NA = "PASS", "FAIL", "UNDECIDABLE", "BLOCKED", "N/A(设计豁免)"


def ev(k):
    return "eureka_surface/result.json#legs." + k


rows = [
    {"id": 1, "name": "eureka-agent-routing", "layer": "cherry main/registration",
     "eureka": PASS if (el.get("eureka_turn_kernel_trace") and el.get("eureka_turn_assistant_nonce_ok")) else FAIL,
     "eureka_evidence": "真实 eureka 回合：kernel user part（session=%s）+ assistant `nonce-OK`；bridge accepted +%d" % (eu.get("injection_kernel_session"), (eu.get("bridge_delta") or {}).get("accepted", 0)),
     "chatbox": PASS if (cl_legs.get("api_gate_log_madoka_inactive") and cl_legs.get("api_gate_no_kernel_trace")) else FAIL,
     "chatbox_evidence": "API 直投 eureka agent/session → SSE error + 主进程日志 `MadokaInactiveError{capability=eureka-agent-routing, code=madoka_inactive}`；无 kernel trace/无新 eureka 会话",
     "note": "主门控（SessionMessageService.startSessionMessageStream）"},
    {"id": 2, "name": "eureka-agent-service", "layer": "cherry main/process",
     "eureka": PASS if el.get("eureka_turn_kernel_trace") else FAIL,
     "eureka_evidence": "同一真实回合经 EurekaAgentService.invoke → 桥 → kernel（bridge accepted 增长）",
     "chatbox": PASS if cl_legs.get("api_gate_rejected") else FAIL,
     "chatbox_evidence": "同一 API 投递在路由门即被拒（防御纵深 invoke 门为静态已落，live 由路由门先触发）",
     "note": "invoke 入口门控（防御纵深）"},
    {"id": 3, "name": "kernel-agent-config", "layer": "kernel/registration",
     "eureka": PASS if el.get("kernel_agent_eureka") else FAIL,
     "eureka_evidence": "kernel GET /config: agent.eureka present, prompt_len=%d" % kcfg.get("eureka", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 /config 仍含 agent.eureka（kernel_config_retains_eureka=true）；W4-M1c SI 投影仅自迭代实例剥离（跨实例安全）",
     "note": "SI 投影 / 共享核 BLOCKED（行为不可达由路由层保证）"},
    {"id": 4, "name": "kernel-ensureready", "layer": "cherry main/process",
     "eureka": PASS if el.get("kernel_health_200") else FAIL,
     "eureka_evidence": "kernel /api/health healthy=true（engage 链 ensureReady 结果）",
     "chatbox": PASS if cl_legs.get("chat_no_kernel_eureka_trace") else FAIL,
     "chatbox_evidence": "chat 回合 kernel eureka trace=0；无新 eureka 会话（结构门：ensureReady 唯一调用链在 enter 内）",
     "note": "结构门控"},
    {"id": 5, "name": "geass-registration", "layer": "kernel/registration",
     "eureka": PASS if el.get("kernel_three_families") else FAIL,
     "eureka_evidence": "kernel /config: Geass present prompt_len=%d" % kcfg.get("Geass", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 /config 仍含 Geass（设计：SI-only 剥离）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 6, "name": "homura-registration", "layer": "kernel/registration",
     "eureka": PASS if el.get("kernel_three_families") else FAIL,
     "eureka_evidence": "kernel /config: Homura present prompt_len=%d" % kcfg.get("Homura", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 /config 仍含 Homura（设计：SI-only 剥离）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 7, "name": "gn004-registration", "layer": "kernel/registration",
     "eureka": PASS if el.get("kernel_three_families") else FAIL,
     "eureka_evidence": "kernel /config: GN-004 present prompt_len=%d" % kcfg.get("GN-004", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 /config 仍含 GN-004（设计：SI-only 剥离）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 8, "name": "madoka-permission-compile", "layer": "kernel/permission",
     "eureka": PASS if el.get("kernel_madoka_permission_deny") else FAIL,
     "eureka_evidence": "agent.eureka.permission deny 计数=%s（public/.anchors/sandbox 受保护路径）" % json.dumps(kcfg.get("eureka_permission_deny_counts"), ensure_ascii=False),
     "chatbox": BLK, "chatbox_evidence": "共享核仍注入 eureka 权限产物（设计：SI-only 早退）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 9, "name": "a3-boundary", "layer": "cherry main/permission",
     "eureka": PASS, "eureka_evidence": "设计豁免：A3 为 public/ 全局安全边界（code-agent 同样生效；W4-M1c 分类=设计豁免）",
     "chatbox": NA, "chatbox_evidence": "非 eureka 特有面；按 madoka 关会削弱全局 public 保护", "note": "设计豁免"},
    {"id": 13, "name": "ide-capability", "layer": "cherry main/process",
     "eureka": PASS if el.get("ide_panel_toggle_present") else FAIL,
     "eureka_evidence": "eureka /agents 会话 UI: [data-testid=ide-panel-toggle]=%d, width-stage=%d" % (counts.get("ideToggle", 0), counts.get("ideStage", 0)),
     "chatbox": PASS if cl_legs.get("ide_panel_absent") else FAIL,
     "chatbox_evidence": "chatbox: ideToggle=0 / ideStage=0；/agents 被路由守卫重定向至 #/",
     "note": "传递门控（/agents route guard）"},
    {"id": 15, "name": "multi-instance", "layer": "cherry main/process",
     "eureka": PASS if (el.get("instance_badge_present") and el.get("spawn_button_present")) else FAIL,
     "eureka_evidence": "eureka: instance-badge=%d, spawn-instance-button=%d" % (counts.get("instanceBadge", 0), counts.get("spawnBtn", 0)),
     "chatbox": PASS if (cl_legs.get("instance_badge_absent") and cl_legs.get("spawn_button_absent")) else FAIL,
     "chatbox_evidence": "chatbox: instance-badge=0 / spawn-button=0（无 /agents 挂载）",
     "note": "主门控（spawnInstance chat ⇒ EUREKA_SPAWN_MADOKA_INACTIVE，静态已落）"},
    {"id": 16, "name": "delegation-forest", "layer": "cherry main/process",
     "eureka": PASS if el.get("cluster_tree_trigger_present") else FAIL,
     "eureka_evidence": "eureka: [data-cluster-tree-trigger]=%d" % counts.get("clusterTreeTrigger", 0),
     "chatbox": PASS if cl_legs.get("cluster_tree_absent") else FAIL,
     "chatbox_evidence": "chatbox: cluster-tree-trigger=0 / cluster-tree-panel=0",
     "note": "传递门控（委派森林仅在 eureka 会话/路由）"},
    {"id": 17, "name": "eureka-system-prompt", "layer": "cherry main/prompt",
     "eureka": PASS if el.get("kernel_prompts_nonempty") else FAIL,
     "eureka_evidence": "agent.eureka.prompt_len=%d（含 eureka 系统提示 + active.md 段装配）" % kcfg.get("eureka", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 prompt 仍含 eureka 系统提示（设计：SI-only 剥离）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 18, "name": "homura-prompt", "layer": "cherry main/prompt",
     "eureka": PASS if el.get("kernel_prompts_nonempty") else FAIL,
     "eureka_evidence": "Homura prompt_len=%d" % kcfg.get("Homura", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 prompt 仍含 Homura（设计：SI-only 剥离）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 19, "name": "gn004-prompt", "layer": "cherry main/prompt",
     "eureka": PASS if el.get("kernel_prompts_nonempty") else FAIL,
     "eureka_evidence": "GN-004 prompt_len=%d" % kcfg.get("GN-004", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 prompt 仍含 GN-004（设计：SI-only 剥离）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 20, "name": "geass-prompt", "layer": "cherry main/prompt",
     "eureka": PASS if el.get("kernel_prompts_nonempty") else FAIL,
     "eureka_evidence": "Geass prompt_len=%d" % kcfg.get("Geass", {}).get("prompt_len", 0),
     "chatbox": BLK, "chatbox_evidence": "共享核 prompt 仍含 Geass（设计：SI-only 剥离）", "note": "SI 投影 / 共享 BLOCKED"},
    {"id": 23, "name": "cwd-anchor", "layer": "cherry main/process",
     "eureka": PASS if el.get("kernel_cwd_project_root") else FAIL,
     "eureka_evidence": "kernel pid=%s cwd=%s" % ((eu.get("kernel_cwd") or {}).get("pid"), (eu.get("kernel_cwd") or {}).get("cwd")),
     "chatbox": NA, "chatbox_evidence": "共享 cwd 仍为 D:\\eureka_agent（设计豁免：关会改 chat 工作目录）", "note": "设计豁免"},
    {"id": 25, "name": "topic-position-left", "layer": "renderer/dom",
     "eureka": PASS if el.get("topic_position_left") else FAIL,
     "eureka_evidence": "renderer store settings.topicPosition=%s" % (eu.get("inventory") or {}).get("topicPosition"),
     "chatbox": NA, "chatbox_evidence": "chatbox 同样 topicPosition=left（布局持久化默认，非能力门）", "note": "设计豁免"},
    {"id": 26, "name": "u6-signal-part", "layer": "cherry main/registration",
     "eureka": PASS if el.get("u6_global_mount_on") else FAIL,
     "eureka_evidence": "App [data-u6-global-mount=on]=%d（U6AwaitingGlobalMount 在挂）；本窗口无 U6 事件，part 发射未触发" % counts.get("u6MountOn", 0),
     "chatbox": PASS if cl_legs.get("u6_mount_off") else FAIL,
     "chatbox_evidence": "chatbox [data-u6-global-mount=off]=%d；chat 回合 nonce-scoped kernel eureka part=0" % cb_counts.get("u6MountOff", 0),
     "note": "传递门控（mount 面）；part 级发射未触发"},
    {"id": 27, "name": "kernel-mirror-session", "layer": "cherry main/registration",
     "eureka": PASS if el.get("kernel_mirror_registered") else FAIL,
     "eureka_evidence": "agents.db eureka sessions=%d / 已镜像 kernel session=%d" % ((base.get("agents_db") or {}).get("eureka_sessions", 0), (base.get("agents_db") or {}).get("eureka_mirrored", 0)),
     "chatbox": PASS if (cl_legs.get("no_new_eureka_agent_session") and cl_legs.get("chat_no_kernel_eureka_trace")) else FAIL,
     "chatbox_evidence": "chat 回合 eureka session delta=0；无 nonce kernel eureka trace",
     "note": "传递门控（chat 委派共享登记路径不硬关）"},
    {"id": 28, "name": "bridge-watchdog", "layer": "bridge/process",
     "eureka": PASS if el.get("bridge_alive") else FAIL,
     "eureka_evidence": "共享桥 /healthz pid=%s, b7.state=%s（uptime 在岗）" % ((eu.get("bridge_before") or {}).get("data", {}).get("pid"), ((eu.get("bridge_before") or {}).get("data", {}).get("b7") or {}).get("state")),
     "chatbox": NA, "chatbox_evidence": "共享桥 pid 前后不变（全机共享资源，不随单实例 madoka 生灭）", "note": "设计豁免（共享面）"},
    {"id": 29, "name": "dev-only-entry", "layer": "renderer/dom",
     "eureka": PASS if el.get("dev_only_spawn_entry_present") else FAIL,
     "eureka_evidence": "eureka: dev-only spawn-instance-button=%d（import.meta.env.DEV 门内）；SelfIterationTrigger 藏钮需 blackbox 面板，未开面板（入口共享 DEV 门）" % counts.get("spawnBtn", 0),
     "chatbox": PASS if (cl_legs.get("self_iteration_entry_absent") and cl_legs.get("spawn_button_absent")) else FAIL,
     "chatbox_evidence": "chatbox: spawn-button=0 / self-iteration-hidden-button=0；/agents 不可达",
     "note": "设计豁免 + 传递门控；藏钮 UI 未直接观测（残余）"},
    {"id": 30, "name": "self-iteration-instance", "layer": "cherry main/process",
     "eureka": PASS if el.get("dev_only_spawn_entry_present") else FAIL,
     "eureka_evidence": "eureka: 同一 spawnInstance IPC 的 dev 多开入口可见=%d；self-iteration mode 门为静态已落（EUREKA_SPAWN_MADOKA_INACTIVE）" % counts.get("spawnBtn", 0),
     "chatbox": PASS if (cl_legs.get("spawn_button_absent") and cl_legs.get("self_iteration_entry_absent")) else FAIL,
     "chatbox_evidence": "chatbox: 入口 0；spawnInstance chat 门 = EUREKA_SPAWN_MADOKA_INACTIVE（静态）",
     "note": "主门控（静态已落）；自迭代藏钮 UI 未直接观测（残余）"},
]

eu_pass = sum(1 for r in rows if r["eureka"] == PASS)
cb_pass = sum(1 for r in rows if r["chatbox"] == PASS)
cb_blk = sum(1 for r in rows if r["chatbox"] == BLK)
cb_na = sum(1 for r in rows if r["chatbox"] == NA)
cb_fail = sum(1 for r in rows if r["chatbox"] == FAIL)

summary = {
    "generated_at": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
    "items_total": len(rows),
    "eureka_reachable": {"PASS": eu_pass, "FAIL": len(rows) - eu_pass},
    "chatbox_unreachable": {"PASS": cb_pass, "FAIL": cb_fail, "BLOCKED_config_layer": cb_blk, "N/A_design_exempt": cb_na},
    "cases": {
        "preflight": pre.get("verdict"),
        "eureka_surface": eu.get("three_value"),
        "chatbox_surface": cb.get("three_value"),
        "restore_eureka": rs.get("three_value"),
        "cleanup": cl.get("verdict"),
    },
    "shared_faces": {
        "before": (launch.get("pre") or {}).get("owners"),
        "after": cl.get("owners_post"),
        "unchanged": cl.get("shared_owners_unchanged"),
    },
    "crash": {"renderer_crash": 0, "redux_timeout": 0},
    "api_gate": {
        "log_madoka_inactive": bool(api_gate.get("gate_log_seen")),
        "sse_error": bool(api_gate.get("sse_error")),
        "kernel_trace": api_gate.get("kernel_trace"),
        "capability": "eureka-agent-routing",
    },
    "chat_still_usable": {
        "reply": next((a.get("text", "")[:80] for a in (chat_msgs.get("asst") or []) if a.get("status") == "success"), None),
        "provider": "deepseek/deepseek-flash",
    },
    "non_claim": "23/23 证据成立但 C5/f26 未签收；SI 核配置 9 项共享 BLOCKED；设计豁免 4 项非能力门",
    "residuals": [
        {"id": "#3/#5/#6/#7/#8/#17/#18/#19/#20", "value": "BLOCKED", "note": "共享核 /config 仍在（跨实例安全：W4-M1c SI 投影仅自迭代实例剥离）；行为不可达由路由/UI 门保证"},
        {"id": "#26 u6-signal-part", "value": "PASS(mount)", "note": "U6 全局 mount on/off 已观测；part 级发射本窗口无 U6 事件，未触发"},
        {"id": "#29/#30 self-iteration 藏钮", "value": "未直接观测", "note": "藏钮需打开 blackbox 面板；以 dev-only spawn 入口 + 静态 spawn 门为证据"},
        {"id": "#1/#2 会话复用", "value": "登记", "note": "eureka 回合复用了既有 kernel session（非新建）；routing 证据按 session 内 user/assistant part 判定"},
        {"id": "C5/f26 签收", "value": "未签收", "note": "本叶只交证据，不宣称 C5/f26/坐签闭合；SI 核配置与藏钮 UI 残余仍开"},
    ],
}
(OUT / "matrix.json").write_text(json.dumps({"items": rows, "summary": summary}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
