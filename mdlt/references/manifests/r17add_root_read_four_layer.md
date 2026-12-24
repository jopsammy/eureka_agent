# manifest · r17add_root_read_four_layer v1.0.0

```yaml
manifest:
  recipe_id: "r17add_root_read_four_layer"
  version: "1.0.0"
  applies_to: "只读取证：选集群 root 节点，跨 L0 核真值 DB / L1 桥 / L2 DOM 节点属性 / L3 detail 卡片四层读取其存在·标识·状态，读失败逐层归因（不点击、不终止）"
  phases:
    P0:
      steps:
        - "复用共享 envelope 前置门（r17add_lib.main_envelope -> run_preflight），不另造第二前置门（B-108）"
        - "页面 URL 命中本实例 vite 口（page_url_ok）"
        - "核 /api/health 健康（kernel_healthy）；桥 /healthz kernelChannel==up 且 kernelBaseUrl 命中本实例核口（bridge_up / bridge_kernel_matches）"
        - "provider/model 三级绑定在共享 envelope 内断言；只读取证不调用模型，但 envelope 前置仍校验；未绑定 -> BLOCKED（envelope 前置，非 root_read 缺陷）"
        - "输入口可见且 enabled；eureka 态成立（必要时共享 ensure_eureka 真实 UI 读回）"
        - "资源门：avail_ge_6144 且 rss_lt_1024"
        - "任一项不成立 -> BLOCKED，不进入四层读取、不判产品红绿"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true"
        - "checks 中 page_url_ok / kernel_healthy / bridge_up / bridge_kernel_matches / provider_model_bound / model_is_deepseek_flash / textarea_present / textarea_enabled / eureka_state / avail_ge_6144 / rss_lt_1024 全为 true"
    P1:
      steps:
        - "只读前置：集群面板须已打开（[data-cluster-panel-root] 存在）；本探针不点击 trigger 打开面板；无节点 / 面板关闭 -> BLOCKED"
        - "选 root：role=root | solver=true | depth=0，否则首节点；--target <id> 可显式覆盖；显式 target 不存在 -> BLOCKED(target_node_absent)"
        - "L0：cherry_row(root) 解析 kernel_id（agents.db；缺则回退 tree_state.root_kernel），kernel_terminal(kernel_id) 读核真值"
        - "L1：bridge_state(kernel_id) / bridge_messages(kernel_id) 读桥侧 state/terminal/run_start_seq"
        - "L2：snap().rootNode 读 DOM state/activity/role/depth/runId/terminated"
        - "L3：snap().detail 读 errorNote/loading/taskText/outText/termination（只读取证，不点击节点；卡片未打开 -> not_observed 并归因）"
        - "支持 --n 多趟读取（上限 5 趟），每趟 verdict 落 root_read.json.passes_summary"
      evidence: ["phases.jsonl", "root_read.json", "result.json"]
      pass_criteria:
        - "root 节点已定位（或显式 target 存在）"
        - "四层各自产出 L0/L1/L2/L3 记录（含 status 与 attribution）"
        - "selfcheck.observation_occurred == true（snap 成功且 nodes>=1）"
        - "不把 rc 或 needle 当四值（B-106）"
    P2:
      steps:
        - "纯函数 evaluate_root_read 逐趟判定：逐层 status ∈ {aligned, read_failure, not_observed}"
        - "读失败归因：agents.db 无行 / 映射指针空 / 核无会话 / 桥 404 / detail 读取失败（mapping-missing·kernel-unreachable·ipc 分类）；不得只报『读取失败』而无层"
        - "身份对账：DOM id -> agents.db row -> kernel_id 一致；状态对账：核 terminal 与 DOM terminated / 桥 terminal event_id 一致；非终态双方一致亦为 aligned"
        - "红先证两跑（离线纯函数，不连 CDP）：RED = 未归因读失败 / 身份失配，期望 AssertionError；GREEN = 四层 aligned 或 not_observed 归因，期望通过 -> red_first.json"
        - "四值：root 缺失 -> BLOCKED；仅器械层失败（核 DB 文件缺失 / 桥连接错误）-> UNDECIDABLE；产品层读失败 / 身份·状态失配 / 未归因读失败 -> FAIL；四层 aligned 或已归因而无矛盾 -> PASS"
        - "产品读失败不静默：product_read_failure 与 root_cause 单独落 result.json / root_read.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "root_read.json"]
      pass_criteria:
        - "selfcheck.observation_occurred == true（否则 UNDECIDABLE，不得 PASS）"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "每层 status 已判定（aligned / read_failure / not_observed）；read_failure 必带 attribution（无 attribution 即 FAIL:unattributed_read_failure）"
        - "PASS 条件：四层 aligned 或 not_observed 归因，且 identity_aligned != false，state_aligned != false"
        - "L3 卡片未打开时记 not_observed(detail_card_not_open_no_click)，不得据此判产品读失败"
        - "red_first.json：red_ok == true（每条 error_type == AssertionError）且 green_ok == true"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（<out-dir>/result.json 不覆盖既有 run；L.require_clean_out_dir）"
        - "写代码级墙实际值：step<=30s / case<=120s（--case-wall 默认 110）/ stall<=30s"
        - "只读探针不 spawn 子进程、不重启栈、不碰共享核/桥；orphans 应为空"
        - "落 time_wall.json / selfcheck.json / phases.jsonl / result.json"
      evidence: ["time_wall.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 stall_s <= 30"
        - "证据目录唯一（无跨 run 覆盖）"
        - "orphans == []（只读探针不产生自起进程）"
  evidence:
    result.json: {phase: "P2", purpose: "四值 verdict / reason / checks / root_cause / product_read_failure"}
    preflight.json: {phase: "P0", purpose: "共享 envelope 前置门 checks 与 verdict"}
    root_read.json: {phase: "P1", purpose: "四层逐层 status/attribution + 身份/状态对账 + 多趟 verdict"}
    selfcheck.json: {phase: "P2", purpose: "观测动作发生性（snap 成功 + nodes>=1 + 层读取计数）"}
    red_first.json: {phase: "P2", purpose: "红先证：判定函数对未归因读失败 / 身份失配确实能红"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
```
