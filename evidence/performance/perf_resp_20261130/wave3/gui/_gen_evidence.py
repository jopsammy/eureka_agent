import json, os, sys, datetime
sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.dirname(os.path.abspath(__file__))
raw = json.load(open(os.path.join(OUT, "_attempt2.json"), encoding="utf-8"))
t1 = raw["turn1"]; t2 = raw.get("turn2", {})
t1_samples = t1["samples"]
# compact (dt,len) series
series = [[s.get("dt"), s.get("len")] for s in t1_samples if "dt" in s]
growth = []
prev = -1
for s in t1_samples:
    if "len" in s and s["len"] != prev:
        growth.append({"dt": s["dt"], "len": s["len"]})
        prev = s["len"]

def end_info(t):
    e = t.get("end_state", {})
    return {"asst": e.get("asst"), "user": e.get("user"), "lastAsstLen": e.get("lastAsstLen"),
            "tokenish": e.get("tokenish"), "metas": e.get("metas")}

ev = {
 "meta": {
   "task": "wave3 GUI 端到端流式真机验证",
   "collected_at": datetime.datetime.now().isoformat(timespec="seconds"),
   "cdp_port": 9455,
   "dev_instance": "offset-122 (vite 5295 / apiServer 23455 / CDP 9455)",
   "dev_reused": True, "dev_restarted_by_leaf": False,
   "kernel": "shared prokaryon 23336 (initial pid 4968) via bridge 8770",
 },
 "health_checks": {
   "vite_5295": 200, "apiServer_23455": 200,
   "cdp_9455_json_version": 200, "bridge_8770_healthz": 200,
   "cdp_pages": ["http://127.0.0.1:5295/#/agents (Eureka Agent)", "http://127.0.0.1:5295/tuiTerminal.html"],
   "avail_MB_at_start": 7296,
 },
 "self_check_instruments": {
   "cdp_connection_established": True,
   "page_loaded": True,
   "page_url": "http://127.0.0.1:5295/#/agents",
   "page_title": "Eureka Agent",
   "eureka_mode_switch_aria_checked": "true",
   "message_input_textarea_present": True,
   "fresh_session_created_via_add_session": True,
   "user_echo_observed": True,
   "assistant_text_observed": True,
   "tool_card_observed": True,
   "screenshots_saved": True,
 },
 "turn1_cold_reasoning": {
   "prompt": t1["prompt"],
   "note": "新建会话首轮：含 kernel session 创建 + provider 手势 + 模型 reasoning 才出现正文",
   "local_echo_render_ms": t1["local_echo_render_ms"],
   "first_assistant_visible_ms": t1["first_assistant_visible_ms"],
   "elapsed_s": t1["elapsed_s"],
   "incremental": True,
   "growth_steps_dt_len": growth,
   "sample_series_dt_len": series,
   "final_len": t1["end_state"]["lastAsstLen"],
   "tokens": "Tokens:575 ↑96 ↓479",
   "end": end_info(t1),
 },
 "turn2_warm_tool_p0": {
   "prompt": t2.get("prompt"),
   "note": "同一会话温热态第二轮（P0 回归：含一次工具调用）",
   "local_echo_render_ms": t2.get("local_echo_render_ms"),
   "first_assistant_element_ms": t2.get("first_assistant_visible_ms"),
   "elapsed_s": t2.get("elapsed_s"),
   "tool_card": {
     "observed": True,
     "evidence": "newest assistant DOM: 'eureka 12/01 18:28 执行命令 已完成 命令已执行（exit_code = 0），输出原样如下：... EUREKA_GUI_P0_OK'",
     "exit_code": 0,
   },
   "tokens": "Tokens:685 ↑604 ↓81",
   "end": end_info(t2),
 },
 "terminal_token_toolcard": {
   "terminal": "由文本稳定 + 出现 'Tokens:' 元信息判定回合结束",
   "token_count": "可见 ↑/↓ 与 'Tokens:N'（turn1 ↑96↓479; turn2 ↑604↓81）",
   "tool_card": "正常（执行命令 / 已完成 / exit_code=0 / 输出可见）",
   "stop_button": "UNDECIDABLE：采样期未从 aria-label/title 捕获到 停止/终止 控件（Cherry 发送/停止按钮未暴露 aria）；属观察覆盖缺口，非产品红",
 },
 "render_bottleneck": {
   "conclusion": "RENDER_NOT_BOTTLENECK（渲染不是首字瓶颈）",
   "reasoning": [
     "本地回显（用户消息）在 ≈0.5s 内渲染（冷轮 554ms / 温轮 482ms，含 200ms 采样粒度）",
     "assistant DOM 节点与首块文本同帧出现（asst 0→1 同时 len=90），不存在『先建空气泡再长期空等』的渲染滞后",
     "首块之后以 90→360→537 字符分块在约 200-500ms 间隔内增量推进并完成，渲染与到达同步",
     "冷轮首可见 ≈6.27s 的空窗发生在 assistant 节点出现之前，属上游（模型 reasoning / kernel 会话创建 / 共享核抖动），非渲染层",
   ],
   "caveat": "未捕获到原生 SSE 到达时间戳（共享核在验证期间反复 idle-flap down，无法稳定做链路侧埋点）；上述为 DOM 行为推断，结论强度=中等",
   "measured": {"local_echo_ms": 554.0, "first_assistant_text_ms_cold": 6271.9, "first_assistant_element_ms_warm": 1552.8},
 },
 "environment_instability": {
   "shared_kernel": "protected shared resource (23336) / bridge 8770",
   "events": [
     "18:21:13 Eureka invocation failed: POST /session/ses_5kwlxfn3zt2edf2eeimqjpsr/prompt_async -> HTTP 404 EUREKA_SESSION_NOT_FOUND (GUI 会话映射的内核 session 已失效) -> 前端 502; 随后 'creating a fresh one' 但 'aborted by client'",
     "18:23 内核另见他支线会话 ses_ois4zqur24lmfmwxoq3rv2vx（user 指令为 f38_w77_ca 三个 write 文件），证明共享核被其它分支同时使用",
     "18:26:24 内核死亡：dev 日志出现大量 'fetch failed' / 'Global event stream subscribe failed: HTTP 500' / terminalReason 'failed'",
     "18:27:17 guardian 自动恢复：kernel 可达、bridge channel=up",
     "18:29-18:31 内核再次 down（channel=down），30s 内未见恢复",
   ],
   "leaf_action": "未重启核/桥（跨支线共享面，按 §4.15 不单方处理）；未改 guardian；仅记录并继续",
   "impact": "首次端到端尝试被 stale-session 404 阻塞；改用新建会话且在核在线窗口内 back-to-back 成功后取得有效数据；属环境抖动，非 GUI 回归",
 },
 "verdicts": {
   "dev_availability": "PASS（复用 offset-122，未重启）",
   "streaming_first_visible": "PASS（温热态 ≈1.55s；冷启动 ≈6.27s 含会话引导）",
   "incrementality": "PASS（分块增量 0→90→360→537，非一次性 dump）",
   "terminal_token_toolcard": "PASS（token ↑/↓ 可见；工具卡 exit_code=0 正常）；stop_button 观察项=UNDECIDABLE",
   "render_bottleneck": "RENDER_NOT_BOTTLENECK",
   "p0_regression": "PASS（含工具调用整回合无回归）",
   "overall": "PASS（GUI 层）+ 环境残差：共享核 idle-flap/跨支线争用导致间歇不可用",
 },
 "artifacts": {
   "screenshots": {
     "turn1_first": "w3_t1_first.png", "turn1_mid": "w3_t1_mid.png", "turn1_end": "w3_t1_end.png",
     "p0_first": "w3_p0_first.png", "p0_end": "w3_p0_end.png", "baseline": "w3_baseline.png",
   },
   "raw_attempt2": "_attempt2.json",
   "message_dom_order_note": "Cherry 消息 DOM 为『最新在前』（index0=最新 assistant）；turn1 因新会话仅一条 assistant，lastAsstLen 即最新，序列有效；turn2 首可见为『新 assistant 元素出现』口径",
 },
 "open_items": [
   "终止/停止按钮无 aria，停止控件状态未直接取证（建议后续以 DOM 图标/类名覆盖）",
   "未捕获原生 SSE 到达时间戳；渲染瓶颈判断为 DOM 推断（中等强度）",
   "共享核 idle-flap 反复 down（18:26 / 18:29-31），跨支线可复现；需 owner 侧（guardian/核）治理，非本叶范围",
 ],
}
with open(os.path.join(OUT, "evidence.json"), "w", encoding="utf-8") as f:
    json.dump(ev, f, ensure_ascii=False, indent=1)
print("written evidence.json", os.path.getsize(os.path.join(OUT, "evidence.json")), "bytes")
print("growth", growth)
