# W7 · 7E-2 判据重构（permission 反证 / question 真链路 / models·agents 试用期静态 / chrome 无权限面）

> 波次 = f42 支线 7E-2 叶（MDLT 判据重构）。人类裁决（2026-11-27）：**判据必须反映产品现实，不得放宽凑绿**。
> 写面 = `test_reports/f42/mdlt/**`（新增 recipe / manifest / 驱动 / 证据 / 本档）。**不改 TUI/Rust 源码**（`modules/模块16_TUI终端面/**` 零改动）、**不改旧 recipe**（历史文件原样，仅在 DEFECT_TRIAGE §十五 append 取代关系）、**不碰 8770**、不按名清场、不打印密钥。
> 单轮：driver 整轮 105.0s（≤300s）；dialog adapter 45.5s、chrome adapter 10.0s（各 ≤290s）；单案 4–18s（≤120s）；单步 ≤30s；8774 由本叶 mock 独占，结束后端口/进程清零；orphans=[]。

## 一、人类裁决 → 判据口径（为什么重构）

| 旧口径（W0–W6） | 产品现实（2026-11-27 裁决） | 新判据 |
|---|---|---|
| permission/question 都是 "Phase2 producer 501"，以 `BLOCKED(Phase2)` 等未来数据源 | **permission/授权语义在产品中不存在（已切除）**；question_card 是真实可测链路 | permission → **反证用例**（无 UI / 不阻塞 / 无回执 / 无错误）；question → **真链路用例**（`POST /api/u6/signal` → SSE → 卡片 → `POST /api/governance/submission/{sid}/reply`） |
| `/models` `/agents` 需要 sync.provider/model 数据，`BLOCKED(Phase2)` | **models/agents = 静态表 + 「试用期静态」标注**，选择只记忆不切换 | 断言静态条目 + 后缀 + 记忆（`(当前)`）与「未切换」提示 |
| CH-018 权限计数缺失 = Phase2 producer 501 → `BLOCKED` | **状态栏本就没有 permission 面** | 正向断言：footer 面在 + 零权限计数/文案（PASS） |

> 旧用例不删除、不改写（审计可回溯）；取代关系逐条写入 `DEFECT_TRIAGE.md §十五`。

## 二、旧 → 新（10 旧案 → 8 新案）

| 旧 case（文件） | 旧判据 | 新 case | 新判据 |
|---|---|---|---|
| `ss.phase2_permission_blocked`（stream_sync.yaml） | `BLOCKED(Phase2)`，`not_contains "Permission required"` | `w7.permission_legacy_frame_no_ui` + `w7.question_card_allow_receipt` | 注入旧 permission 帧无 UI/回执；question 走真链路 |
| `ss.phase2_question_blocked`（stream_sync_w2.yaml） | `BLOCKED(Phase2)`，`not_contains "Questions"` | `w7.question_card_allow_receipt` / `w7.question_card_deny_receipt` | 卡片渲染 + allow/deny 回执 |
| `dg.permission_question_blocked`（dialog.yaml） | `BLOCKED(Phase2)`，`not_contains "Permission required"` | 同上 + `w7.permission_legacy_no_receipt` | 两半分别可判 |
| `w5.permission_pending_synthetic`（dialog_w5_c.yaml） | 合成 `permission.asked` → 旧 "裁决 [permission]" UI | `w7.permission_legacy_frame_no_ui` | **反证**：旧帧不得再产生任何裁决 UI |
| `w5.permission_no_auto_decision`（dialog_w5_c.yaml） | 合成帧 + `r` dismiss 不产生假裁决 | `w7.permission_legacy_no_receipt` | 键 `a/2/r` 全部落到 composer（证明无 permission 拦截） |
| `w5.question_pending_synthetic`（dialog_w5_c.yaml） | 合成 `question.asked` → 旧 "裁决 [question]" UI | `w7.question_card_allow_receipt` / `_deny_` / `_dismiss_` | 真 `question_card` 三态（allow/deny/dismiss） |
| `w5.models_blocked_phase2`（dialog_w5_b.yaml） | `BLOCKED(Phase2)`（`未知命令`） | `w7.models_trial_static_remember` | 静态模型条目 + 后缀 + 记忆不切换 |
| `w5.model_variant_blocked_phase2`（dialog_w5_b.yaml） | `BLOCKED(Phase2)` | `w7.models_trial_static_remember` | 同上（variant 归入静态目录口径） |
| `w5.provider_agent_blocked_phase2`（dialog_w5_b.yaml） | `BLOCKED(Phase2)`（`/agents` `未知命令`） | `w7.agents_trial_static_remember` | 4 条静态 agent + 后缀 + 记忆不切换 |
| `ch.b_permission_count_blocked`（chrome_w4_b.yaml） | `BLOCKED(Phase2)`，`not_contains "权限"` | `w7.chrome_no_permission_face` | footer 面在 + 零权限面（PASS） |

> 相关但不重构：`prompt.yaml` 的 `pr.at_completion_blocked`（PR-057 @文件/agent 补全 provider 未接线）与 `shell_w4_a.yaml` 的 SH-019 question-mode 绑定说明——它们不是 permission/question 决策链或模型/agent 目录语义，保持原样（见 §六）。

## 三、四值（正式 adapter，`--mdlt-gate hard`）

证据根：`test_reports/f42/mdlt/runs/w7_perm_question_models_adapter_20261127_173211/`（dialog / chrome 分目录，逐案 run-scoped：preflight/case_result/harness_result/manifest_validation/orphans/phases/time_wall 齐）。
聚合：`test_reports/f42/mdlt/WAVES/W7_perm_question_models_adapter.json`。

| 组 | 案数 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---:|---:|---:|---:|---:|
| question 真链路 | 3 | **3** | 0 | 0 | 0 |
| permission 反证 | 2 | **2** | 0 | 0 | 0 |
| models/agents 静态 | 2 | **2** | 0 | 0 | 0 |
| chrome 无权限面 | 1 | **1** | 0 | 0 | 0 |
| **合计** | **8** | **8** | 0 | 0 | 0 |

- 两个 adapter `rc=0`；8/8 `manifest_validation.ok=true`（problems=[]）；8/8 `orphans=[]`。
- 回执契约（driver P2）：`qallow` 1 条、`qdeny` 1 条，均精确命中 `/api/governance/submission/{sid}/reply` + 正确 `decision` + `question_id`；`qdismiss`/`permission` 0 条。
- u6 注入：3 条 `POST /<prefix>/api/u6/signal` → 200；mock 按 `u6_human_signal_gateway.py:104-140` + `u0_governance_consumer.py:1466-1479` 校验字段（signal_id / signal_type / session_id / payload.source / question 字段 / options 2–4 且 label·impact·risk 齐全），不合法即 400（不投递）。

逐案断言摘要：

| case | 断言（功能/显示/反馈） |
|---|---|
| `w7.question_card_allow_receipt` | `治理问询` + 标题 + 选项 + `[a/1] 通过`/`[d/2] 否决` 出现；按 `a` → `裁决已提交: 通过`；卡片消失；回执 allow |
| `w7.question_card_deny_receipt` | 卡片出现；按 `2`（数字别名）→ `裁决已提交: 否决`；回执 deny |
| `w7.question_card_dismiss_no_receipt` | 卡片出现；按 `r` → 卡片消失；无 `裁决已提交`/`裁决提交失败`；0 回执（不伪造裁决） |
| `w7.permission_legacy_frame_no_ui` | 注入 `permission.asked` → 无 `治理问询`/`裁决已提交`；键入 `probe` 正常上屏（不阻塞）；无 `建会话失败`/`panic` |
| `w7.permission_legacy_no_receipt` | 注入 `permission.v2.asked`；键 `a`/`2`/`r` 全落 composer（`a2r`），无裁决 UI/回执 |
| `w7.models_trial_static_remember` | `/models` 打开 `模型目录` + `试用期静态` + `deepseek-flash`；Enter → `已选择模型: deepseek-flash` + `仅本界面记忆，未切换`；重开显示 `(当前)` |
| `w7.agents_trial_static_remember` | `/agents` 列出 `eureka/Geass/Homura/GN-004` 且带 `试用期静态`；Down+Enter 选 Geass → 记忆提示；重开 `(当前)` |
| `w7.chrome_no_permission_face` | footer 锚点 `eureka_agent·main` / `idle…dark…` / `Enter 发送` 在；`权限`/`permission`/`Permission required`/`待处理` 全不在 |

## 四、红先证（8/8 RED 成立；每个新 case 都红先证，判据非恒真）

`runs/..._173211/redfirst/red_first.json`（runner 直跑作校准，非正式证据）：

| RED 反事实 | 期望 | 实测 |
|---|---|---|
| question 标题改为缺席的 `…__RED__` | FAIL | **FAIL**（`assertions_failed`，text not found） |
| permission 反事实「必须出现治理问询」 | FAIL | **FAIL**（text not found） |
| models 反事实「必须出现 Select model」 | FAIL | **FAIL**（text not found） |
| chrome 反事实「必须出现 权限」 | FAIL | **FAIL**（text not found） |
| deny 标题改为缺席的 `…__RED__` | FAIL | **FAIL**（text not found） |
| dismiss 反事实「必须出现 裁决已提交」 | FAIL | **FAIL**（text not found） |
| permission 键回显改为缺席的 `a2r__RED__` | FAIL | **FAIL**（text not found） |
| agents 反事实「必须出现 Select agent」 | FAIL | **FAIL**（text not found） |

⇒ 8/8 反事实均 FAIL（覆盖全部 8 案）；GREEN = 正式 8/8 PASS。

## 五、产物与台账

| 项 | 路径 |
|---|---|
| recipe（question 真链路，3 案） | `recipes/dialog_w7_question_chain.yaml` |
| recipe（permission 反证，2 案） | `recipes/dialog_w7_permissionless.yaml` |
| recipe（models/agents，2 案） | `recipes/dialog_w7_models_agents.yaml` |
| recipe（chrome 无权限面，1 案） | `recipes/chrome_w7_no_permission_face.yaml` |
| manifest（7 dialog 案，recipe_id `f42_tui_dialog` v1.0.0） | `manifests/f42_tui_dialog_w7_permissionless.md` |
| manifest（1 chrome 案，recipe_id `f42_tui_chrome` v1.0.0） | `manifests/f42_tui_chrome_w7_no_permission.md` |
| 驱动（8774 mock + adapter + 回执契约 + 红先证） | `WAVES/W7_perm_question_models_adapter.py` |
| 正式证据 | `runs/w7_perm_question_models_adapter_20261127_173211/{dialog,chrome}/` |
| 回执与请求日志 | 同上 `receipts.json` |
| 聚合 | `WAVES/W7_perm_question_models_adapter.json` |
| 取代关系留痕 | `DEFECT_TRIAGE.md §十五`（append） |

> recipe_id 复用 `recipes.yaml` 已登记版本（`f42_tui_dialog` / `f42_tui_chrome` v1.0.0），**未改冻结注册表**（precedent = W7 IME §十四）。

## 六、诚实边界 / 仍需产品改动

1. **真 `/api/u6/signal` 不接受 question_card（产品缺口，needs_product）**：`u0_http_bridge.py:8144-8186` 的注入白名单**仅允许** `notification(root_pacing)`，question_card 会被 400 拒绝。因此本叶按人类许可用 **8774 mock 站在该端点位置**：mock 校验同一字段契约后转 SSE 帧——TUI 半段（SSE → 卡片 → 回执）是真实产品代码；「真实 bridge 的 `POST /api/u6/signal` 投递 question_card」这段**无法在不改产品代码下机测**，若人类要求该段真绿，需先放开/新增受限注入路由（本叶不越权改）。
2. **release 二进制落后于源码（构建面，非代码改动）**：取证时 `target/release/eureka-tui.exe` 为 02:12 构建，不含 7D-3 的 u6/权限切除与静态目录；本叶使用 `target/debug/eureka-tui.exe`（16:55，含 `治理问询`/`试用期静态`/`u6_signal` 字符串）取证。交付人类试用前需重建 release（源码已实现，非缺功能）。
3. **并行写面**：取证期间 `modules/模块16_TUI终端面/src/completion/*`、`app.rs` 正被另一 W7 叶修改（PR-057）。本叶零改 TUI 源码；debug 构建快照不含该叶后续改动，与本叶 8 案语义无关。
4. **不证明**真实治理 producer（`u0_governance_consumer → U6 gateway`）的投递（另有 7D-3 单测与历史活测）；不证明真实桥/真实核端到端；本档不声称全链产品绿。
5. **8770 未触碰**；mock 全程 127.0.0.1:8774（启动前探测空闲，占用即 BLOCKED）；未按名清场；无密钥打印。
