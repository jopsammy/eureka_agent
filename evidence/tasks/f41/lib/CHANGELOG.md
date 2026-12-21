# G-B 组级契约 CHANGELOG

> 单写者：G-B lead。仅追加。

## v1.2.1 — 2026-11-20（PATCH）

- **K 口径补口**：`〇-N` 前缀的结构/登记类标题（WP-3.1 于 15:30 在手册头部插入的收敛索引 / `〇-1、deprecated 登记表`）**不计入分母**；分母仍 **K=37**，映射表未改。复算脚本新增 `excluded_structural[]` 留痕。
- **背景**：手册被跨支线（WP-3.1）追加 41 行（2022→2063 行），原口径误把登记表计入（K 37→38）；本补口按「条目 = 手法条目」原则排除，非为凑绿改阈值。

## U6 ensure-binding v1.4.1 — 2026-11-21（PATCH）

- **独立模式**：`mdlt_runner.py --ensure-binding --offset N [--binding-probe PATH]` 不再要求 `--script/--recipe`；输出结构化 JSON；退出码 **0=已绑定 / 2=未绑定 / 3=参数错**（此前「绑定 ok 但缺 `--script` 报 rc=2」的歧义消除）。
- **语义修正（L2 优先）**：`ensure_provider_binding` 先查运行期 `/v1/agents` 的 eureka `agent.model`；seed 已被首启消费删除但 L2 成立 → `ok=true / action=bound_via_runtime`，**不再误报 `seed_missing`**。L2 可达但未绑定 → `agent_unbound`（provider 不符 → `provider_absent`；探测失败 → `probe_failed`）。
- **测试**：新增 3 例（`ensure_binding.ok_runtime` / `.blocked` / `.arg_error`），各 GREEN+RED；共 31 例。
- **未改**：P0 六项 check 名、`blocked_code` 四值枚举、runbook 判据语义（v1.4.0 已写「ok 只由 agent_model_bound 决定」，本次是让 helper 与判据一致）。

## provider 绑定 v1.4.0 — 2026-11-21（MINOR）

- **`provider_model_input` 改真判定**（mdlt_lib）：L1 seed（`userData/eureka_config_seed.json` 的 present/len/hit）→ L2 `/v1/agents` 的 `agent.model` 非空 → L3 `probe`（缺省 `not_probed`）。`ok` 只由 `agent_model_bound` + 输入口决定；**provider 文件 `modelid` 兜底降级为 `fallback_used`，不得判过**（消灭「案脚本用文件 modelid 兜底」的假通过）。
- **失败码**：`seed_missing` / `provider_absent` / `agent_unbound` / `probe_failed`，各带 `remediation`。
- **入口前置**：新增 `mdlt_lib.ensure_provider_binding(instance)`；runner 增 `--ensure-binding --offset N`，失败即 `BLOCKED` 不 spawn（seed 缺失且 start_dev 尚未提供生成能力时不造第二套 seed 逻辑）。
- **兼容**：P0 六项 check 名与既有 detail 键（`api_key_present` / `agent_model_bound` / `textareas_visible` / `send_enabled` …）不变；`parallel_pairing_full` 与 `mdlt_toggle_case` 消费面不断。
- **测试**：新增 6 例（seed 缺失 / provider 不在 / agent 未绑定 / 全绑定 / ensure 缺失 / ensure 注入写入），每例 GREEN+RED；共 28 例。

## runbook+runner 修正 v1.3.1 — 2026-11-21（PATCH）

- **注册面计数去数字**：runbook 头部与模板说明、SKILL 注册表行改为**动态表述**（「见 `references/manifests/` 目录」「实况见该文件」），消除 3→4 漂移（GN-004 #3 / S5）。
- **runner 版本计量**：`scripts/mdlt_runner.py` 的 `--runbook-version` **默认不再传**——由适配器按 `runbook.md` 首行解析（`source=runbook_head`）；仅在显式覆盖时透传。`gate_default.json` 增 `runbook_version_policy`，删除写死值（GN-004 #3 / S7）。
- **recipe 状态注记**：`parallel_pairing_full` 仍为 `last_verified="not_yet_executed"`（属实，不改）；**该 recipe 尚未实跑演练，首次执行须先做 P0 的 12 口跨模式实测与 `session_bleed` 自检**。

## Runbook 版本流水（`runbook.md` 首行；与下方契约版本独立）

- **runbook v1.4.1（PATCH，2026-11-21）**：`--ensure-binding` 独立模式与退出码（0/2/3）；ok 以 L2 为准（seed 已消费 → `bound_via_runtime`）。

- **runbook v1.4.0（MINOR，2026-11-21）**：P0 `provider_model_input` 改三级真绑定判定（seed/运行期/probe）+ 四个 `blocked_code` + `remediation`；`ok` 不再接受 provider 文件 modelid 兜底。

- **runbook v1.3.1（PATCH，2026-11-21）**：注册面计数去数字（动态表述）+ 模板说明去枚举；不改任何判据。

- **runbook v1.3.0（MINOR，2026-11-21）**：新增「多实例与隔离档（加速手法）」节（44 行）——`shared`/`full` 判定、选择决策、六口族与跨模式碰撞、预算台数、寻址纪律、`session_bleed` 硬闸门、收尾与禁止项；新增 recipe `parallel_pairing_full` v1.0.0 与其 manifest（P0 含六口/12 口跨模式、`EUREKA_ISOLATION=full`、双实例就绪、会话互不串；P2 含 noninf ≥ −5pp 与 `UNDECIDABLE(insufficient_pairs)`）。影响：多实例 MDLT 必须按档位声明归因；`shared` 产物不得称按实例归因。
- **runbook v1.2.0（MINOR，2026-11-20）**：新增强制义务——P0 `agent_api` 必须带 `x-api-key`（401/403 → `agent_api_unauthorized`；key 不可得 → `agent_api_key_missing`）；`port_reconcile` 容忍 null 投影（`source_missing`，仅明确冲突 fail）；版本规则细化为「MINOR = 新增强制义务/失败码；MAJOR = 改判据阈值/语义」。影响：consumer 须注入 `api_key`；BLOCKED 失败码新增两个；recipe `version` 不变（1.0.0）。
- **runbook v1.1.0（MINOR，2026-11-20）**：manifest 分文件落点（`references/manifests/<recipe_id>.md`）+ 闸门默认（hard / `mdlt_runner` / `--allow-gate-override`）文本。影响：consumer 改传 per-recipe manifest；正式执行默认走 runner。
- **runbook v1.0.1（PATCH，2026-11-20）**：指针与路径说明（manifest 落点、模板示例标注）。

## v1.2.0 — 2026-11-20（MINOR）

- **P0 `agent_api` 鉴权补口**：`/v1/agents` 带 `x-api-key`（来源 target 注入，不读密钥文件）；新增 `blocked_code`：`agent_api_unauthorized`（401/403）/ `agent_api_key_missing`（key 不可得）。根因 = `mdlt_lib._check_agent_api` 未带鉴权头（G-D 实测 13 份 `preflight.json.lib_preflight` 显示 `/health` 200 + `/v1/agents` 401）。
- **P0 `port_reconcile` 缺失源容忍**：投影字段 `null` → `source_missing`，不单独判失配；用可得源对账；仅明确冲突 fail。根因 = 旧实现要求三源全等（`runtime_ports_dev-73.json.cdp=null` 即误判）。
- **不改**：manifest 字段 / 阶段名 / K=37 / 六项 check 名 / 证据契约；三份 `manifests/*.md` 仍按「三源齐」的理想判据（运行期 null 投影 = 记录在案的降级，不改 manifest）。

## v1.1.0 — 2026-11-20（MINOR）

- **新增 manifest 分文件落点**：`references/manifests/<recipe_id>.md`，每 recipe 一份净 manifest 块（当前 3 份：`gov_skill_visibility` / `render_correctness_three_layer` / `eureka_toggle_live`，`version` 与 `recipes.yaml` 逐字一致 = 1.0.0）。
- **runbook**：头部 YAML 块保留为**模板示例**（`gov_skill_visibility`）并在前后加「模板示例 / 落点指向」说明；版本 `v1.0.0 → v1.0.1`（PATCH：路径与说明，不改判据与阶段结构）。
- **影响面**：适配器 `--manifest` 消费方须改传 `manifests/<recipe_id>.md`；`SKILL.md` 必须声明段补 pointer；`recipes.yaml` 与字段约束不变；K=37 / 阶段名 / 三件套 / 证据契约不变。
- **验证**：3 recipe 正例 + 1 负例经 `--mdlt-gate hard` 实跑，证据 `test_reports/f41/lib/manifest_e2e/`。

## v1.0.1 — 2026-11-20（PATCH）

- **更正**：§五「兄弟口径」中 `literal_mdlt` 的说明——v1.0.0 写「标题或正文含字面 `MDLT` = 19」，该 19 实为「含 `MDLT` 或 `机械活测` 的并集」计数；ASCII 字面 `MDLT`（词边界）实测 **18**。
- **不变**：分母 **K = 37** 及其判定口径、manifest 字段、阶段名、三件套、P0 六项 check 名、证据契约、版本单点、消费者接口 —— **全部不变**。
- **触发**：G-B lead 独立复验发现 `coverage.json.criteria_siblings.literal_mdlt=18` 与契约文字不符；WP-1.2 叶已如实留痕（`sibling_note`）。

## v1.0.0 — 2026-11-20（首次冻结）

- manifest 字段 / 阶段名 P0–P3 / 三件套 / 证据契约 / K=37 口径 / 消费者接口 首次冻结；作为 WP-1.1 ∥ WP-1.2 的唯一上游冻结物。
