# W8 判据退场 / 改写（f42 支线 7H-2 叶）

> 波次：f42 支线 **7H-2 叶（判据退场/改写）**。依据：`WAVES/W8_BASELINE.md §4 STALE` 清单。
> 写面：`test_reports/f42/mdlt/recipes/**`（相关文件）+ 本文件 + `DEFECT_TRIAGE.md`（append）。
> 硬约束：**不改产品代码、不跑 live（复跑归 7H-3）、不碰 8770、不打印密钥**。判据**退场而非放宽**——删除的判据不保留为「只要不崩」的弱断言；改写的判据钉当前**真实文案/真实目标**，仍要求具体 token。
> 自检：`WAVES/W8_criteria_selfcheck.py`（代码级墙，`_harness/deadline.py`）→ `WAVES/W8_criteria_selfcheck.json`；`ok=true`，`runner.py --list` 与 `yaml.safe_load` 均 **258 案**一致。

## 一、计数变化（可解释）

| 口径 | before | after | 差 | 解释 |
|---|---|---|---|---|
| 总 case（全 recipes） | **264** | **258** | **−6** | 退场 3 案（`dialog_w5_c.yaml` 的 permission 合成案）+ 删除整份 `dialog_w7_question_chain.yaml`（3 案，mock 8774） |
| recipe 文件数 | 28 | 27 | −1 | 删除 `dialog_w7_question_chain.yaml` |
| `dialog_w5_c.yaml` | 4 | 1 | −3 | 退场 3 permission 案；保留并改写 `w5.question_pending_synthetic` |

> 改写案（`已回到 Home` ×5、`w5.sessions_list_nav_switch`、`sv.sessions_switch_number`、`w5.question_pending_synthetic`）**不改变案数**，只更新断言/等待表达式。

## 二、退场项清单（删除，非放宽）→ 替代案

| 旧 case（文件） | 退场理由 | 替代案（承担反证/覆盖） |
|---|---|---|
| `w5.permission_pending_synthetic`（`dialog_w5_c.yaml`） | permission 面**已切除**（非 Phase2 延后）；旧合成 permission 帧的「裁决 [permission]」UI 在产品中不存在 | `dialog_w7_permissionless.yaml::w7.permission_legacy_frame_no_ui`（反证：注入旧 permission 帧→无裁决 UI / 不阻塞 / 无回执 / 无错误） |
| `w5.permission_no_auto_decision`（`dialog_w5_c.yaml`） | 同上；旧「合成帧 + r dismiss」依赖 permission 决策盒 | `dialog_w7_permissionless.yaml::w7.permission_legacy_no_receipt`（`a`/`2`/`r` 全落 composer=`a2r`，证明无拦截、无回执） |
| `w5.modal_stack_esc_layers`（`dialog_w5_c.yaml`） | 依赖 permission pending 盒作为底层；该面已切除，层叠关闭语义不再经由 permission | permissionless 反证 + 既有通用模态层叠案 `sh4.modal_captures_input` / `sh4.palette_captures_input` |
| `w7.question_card_allow_receipt`（`dialog_w7_question_chain.yaml`） | mock **8774 已弃用**（真实桥 `/api/u6/signal` 白名单仅 `notification(root_pacing)`，不得放宽）；真链路已具备 | `dialog_w8_question_governance.yaml::w8.question_governance_allow`（real bridge 8770 → `/api/governance/submit` 真链，allow 回执 `execution_succeeded`） |
| `w7.question_card_deny_receipt`（`dialog_w7_question_chain.yaml`） | 同上 | `dialog_w8_question_governance.yaml::w8.question_governance_deny`（deny 回执 `rejected`） |
| `w7.question_card_dismiss_no_receipt`（`dialog_w7_question_chain.yaml`） | 同上 | `dialog_w8_question_governance.yaml::w8.question_governance_dismiss`（`r` 仅关卡片、0 回执、事务停 `awaiting_human`） |

**注册表/清单处置**：冻结注册表 `.opencode/skills/mdlt-machinery/references/recipes.yaml` **未改动**（仍 `f42_tui_dialog` v1.0.0；自检确认不含被删 recipe 文件名）。取代关系以**注释**写入 `manifests/f42_tui_dialog_w7_permissionless.md`（头部 NOTE + `applies_to` + P1 cases 段），并把 question_card 三案指向 w8 真链路。

## 三、改写项（旧 → 新，逐案依据）

### 3.1 question 卡文案（`w5.question_pending_synthetic`，`dialog_w5_c.yaml`）

| 项 | 旧断言（stale） | 新断言（当前真实文案） |
|---|---|---|
| 卡片标题 | `裁决 [question]` | `line_regex "问询\s*#req_q_1"`（非 governance source 卡片标题 = ` 问询 #<id> `） |
| 正文 | `选择颜色?` | `选择颜色?`（保留） |
| 空选项 | — | `（无补充选项）` |
| 决策键 | `[r] dismiss` | `[a/1]` / `[d/2]` / `[r]`（卡片 footer） |
| 状态提示 | — | `line_regex "治理问询待裁决"` |
| 无假回执 | `not_contains 裁决已提交` | 保留 |
| dismiss 后 | `not_contains 裁决 [question]` | `not_contains 选择颜色?` + `not_contains 问询 #req_q_1` |

依据：`modules/模块16_TUI终端面/src/ui/layout.rs:588-596`（`tag/id`，非 governance=`问询`）、`:614`（footer `裁决: [a/1] 通过   [d/2] 否决   [r] 稍后`）、`:430`（hint `治理问询待裁决：a/1 通过 · d/2 否决 · r 稍后`）。证据：`runs/w8a/dialog_w5_c/w5.question_pending_synthetic/screen.txt`（渲染为 `问询 #req_q_1` / `裁决:[a/1]通过[d/2]否决[r]稍后` / `治理问询待裁决：…`；VT 网格在窄卡片内吞空格，故断言用 token）。

> 注：governance source 的卡片标题为 `治理问询 #<id>`（`layout.rs:588-589`），已由 `dialog_w8_question_governance.yaml` 真链路覆盖；本合成案只测通用 pending 卡。

### 3.2 会话列表/切换（`w5.sessions_list_nav_switch`，`dialog_w5_b.yaml`）

| 项 | 旧 | 新 |
|---|---|---|
| 切换目标 id | `contains_at "ses_child"` | `contains_at "ses_other2"` |

依据：列表顺序 `1=子会话(ses_child) → Down → 2=其他会话(ses_other2)`；切换回执 modal = `已切换到会话 {sid}`（`app.rs:952`），列表条目渲染「标题」而非 id（`app.rs:852-866`）。证据：`runs/w8a/dialog_w5_b/w5.sessions_list_nav_switch/screen.txt`（`▸  1. 子会话 … 2.其他会话 … 3.父会话`；Down 后 `▸ 2`；modal `已切换到会话ses_other2`）。「标题替代 id」由原 `list` 屏断言（`父会话`/`子会话`）已覆盖。

### 3.3 「已回到 Home」文案（5 案）

| case（文件） | 旧 | 新 |
|---|---|---|
| `sh4.new_after_switch`（`shell_w4_a.yaml`） | `contains "已回到 Home"` | `wait until {regex:"已回到\s?Home"}` + `line_regex "已回到\s?Home"` |
| `dg.new_session`（`dialog.yaml`） | `contains "已回到Home"`（无空格） | 同上 regex |
| `w5.new_session_entry`（`dialog_w5_b.yaml`） | `contains "已回到Home"` | 同上 regex |
| `w5.new_via_leader`（`dialog_w5_b.yaml`） | `contains "已回到Home"` | 同上 regex |
| `sh.new_returns_home`（`shell.yaml`） | `contains "已回到Home"` | 同上 regex |

依据：产品真实文案 = `已回到 Home（发送消息将新建会话）`（`modules/模块16_TUI终端面/src/app.rs:975`；release 二进制内含带空格字符串）。VT 网格在部分宽度（如 120 列）吞掉中间空格，渲染成 `已回到Home`——故用 `已回到\s?Home` 严格匹配（**仍要求 `Home` token**，非「只要不崩」）。证据：`runs/w8a/shell/sh.new_returns_home/screen.txt`（带空格）vs `runs/w8a/shell_w4_a/sh4.new_after_switch/screen`（无空格，且 `输入消息开始` 已在场 = 确已回 Home）。

### 3.4 会话切换数字→目标（`sv.sessions_switch_number`，`session_view_w3_sessions.yaml`）

| 项 | 旧 | 新 |
|---|---|---|
| 切换命令 | `/switch 1`（假设 #1=父会话） | `/switch ses_parent`（按 id 确定性切换） |
| 断言 | `▸ 父会话` / `ses_parent` | 保留（侧栏 `▸`+标题 + footer id） |

依据：当前侧栏/集群顺序为 `其他会话 / 父会话 / 子会话`（`/switch 1` 会解析到其他会话），侧栏当前项 = `▸ ` + 标题（若有否则 id）（`src/ui/layout.rs:324-334`），footer 显示会话 id。证据：`runs/w8a/session_view_w3_sessions/sv.sessions_switch_number/screen.txt`（侧栏 `▸ 其他会话`、列表 `1.子会话 / 2.其他会话 / 3.父会话`）。本条属 §三 FAIL（`needs_product_recheck`）而非 §4 STALE，经证据复核判定为**判据假设错误**（非产品缺陷），故改写。

## 四、剩余 STALE

- **判据级 STALE = 0**（本叶表内项已全部删除或改写；`W8_criteria_selfcheck.json.ok=true`）。
- **detector 误报（非判据陈旧）**：`w7.permission_legacy_frame_no_ui` / `w7.permission_legacy_no_receipt`（`dialog_w7_permissionless.yaml`）。
  - 性质：这是 permission 面的**替代反证案**（保留），W8 自动分类因 **case id 含 `permission` token** 将其标 `STALE`；属分类器 ID 误报。
  - W8 generic 基线中二者 FAIL 的原因是 `bytes_read=23`（**空白启动**）——generic runner 不启动 8774 mock（其专用 `W7_perm_question_models_adapter.py` 才起 8774），非产品缺陷。专用 adapter 下 7E-2 已 **8/8 PASS**（`DEFECT_TRIAGE.md §15.2`）。
  - 处置：7H-3 复跑须经其专用 adapter（起 8774 mock）或标 `BLOCKED(mock_8774_not_started)`，**不得**判产品红。
- **非本叶表内、保留待 7H-3 复核的既有非绿（未改）**：
  - FAIL `sv.bridge_down_empty`（`session_view_w3_sessions.yaml`）：`home` 快照在 1000ms（footer/空态未绘）→ 最终屏已有 `○ 未连接`（`layout.rs:498`）+ `（空：尚无会话…）`（`app.rs:843`）；判定为 **observe 时机**嫌疑，非确认产品缺陷，转 7H-3 live 复核。
  - FAIL `w5.models_blocked_phase2`（`dialog_w5_b.yaml`）：`BLOCKED(Phase2)`「未知命令」未观测；替代案 `w7.models_trial_static_remember`（`dialog_w7_models_agents.yaml`）已在 DEFECT §十五登记；不在本叶 §4 STALE 表，保留待 owner/7H-3。
  - 残留 `BLOCKED(Phase2)` permission/question/models 旧案（`dg.permission_question_blocked`、`ch.b_permission_count_blocked`、`ss.phase2_permission_blocked`、`w5.model_variant_blocked_phase2`、`w5.provider_agent_blocked_phase2`）：前提（Phase2 延后）已被现实取代（permission 切除 / question 真链 / models 静态），替代案见 `DEFECT_TRIAGE.md §十五`；本叶按「§4 STALE 表」范围**未删**（属 BLOCKED 非 STALE），flags 给 7H-3/owner 决定是否退场。

## 五、产品缺陷判定

本叶**未确认新增产品缺陷**。所有表内失败均归因到「文案/渲染空格」「判据假设（切换目标）」「harness 启动滞后 / mock 未起」，并按证据给出 `file:line`。若 7H-3 live 复核推翻了 `已回到 Home` 空格 = VT 渲染归因（即确为产品文案不一致），应按产品缺陷登记 `modules/模块16_TUI终端面/src/app.rs:975`，不得以本次 regex 掩盖。
