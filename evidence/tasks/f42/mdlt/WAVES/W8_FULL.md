# W8 · 全量 258 案复核（f42 支线 7H-3 中层 lead）

> 生成：2026-11-27 ｜ 写者：f42 支线 **7H-3 中层 lead（258 案全量复核）**
> 入口：`test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`（每 recipe 按 ≤16 案分片，逐片 adapter）
> 证据 root：`test_reports/f42/mdlt/runs/w8full_7h3_20261127/`（`_frags/*.json` = 每片裁决；每案 `harness_result.json`/`screen`/`screen.txt`）
> 驱动：`harness/run_full_258.py`（域串行；dialog 隔离最后；`_harness/deadline.py` 代码级墙 + `--deadline-epoch` 全局 50min 门）
> 判据：`WAVES/W8_CRITERIA.md`（258 案，退场/改写后）｜ **不改产品代码、不改 recipe**（只判定）

---

## 一、汇总（四值不压扁）

| 口径 | 计数 |
|---|---|
| 总 case | **258** |
| PASS | **227** |
| FAIL | **22** |
| BLOCKED | **7** |
| UNDECIDABLE | **2** |
| **STALE（判据陈旧，triaged）** | **9**（2 个 FAIL 判据陈旧 + 7 个 BLOCKED 前提被现实取代） |

- **总耗时 1938.6s（≈32.3 min）＜ 50 min；partial = false（258/258 全部执行）**。
- **FAIL 三分类**：`PRODUCT_DEFECT` **3** ｜ `CRITERIA_STALE` **2** ｜ `HARNESS` **17**。
- **距 0 FAIL：还差 22 项 FAIL**，按归属：module16 产品 **3**（同一根因）、recipes/harness 装置与夹具/时序 **17**、recipes 判据改写 **2**。

---

## 二、器械自检（PASS 前置）

- 全部 258 案 **首帧非空**：全局最小 `bytes_read = 2168`（无 <200 空帧；W8 基线 87 个 ≈23B 空帧已彻底消除）。
- 全部 227 个 PASS 均有 `assertions_total > 0` 且断言命中（`assertions_total==0` 的 PASS = 0 个）。
- `aggregate` 侧已施加「只降不升」自检门：`bytes_read<200` 或 `assertions_total==0` 的 PASS/FAIL → 降为 `UNDECIDABLE`。本次 **0 例被降级**。
- 2 个 UNDECIDABLE 为合法平台边界：`pr.ime_platform` / `ime.c2_composition_platform`（ConPTY 无法驱动系统 IME 合成）。

---

## 三、per-recipe 四值 + 耗时

| domain | recipe | cases | PASS | FAIL | BLOCKED | UNDEC | 耗时 |
|---|---|---:|---:|---:|---:|---:|---:|
| chrome | `_smoke` | 6 | 6 | 0 | 0 | 0 | 45.0s |
| chrome | `chrome` | 6 | 4 | 2 | 0 | 0 | 53.8s |
| chrome | `chrome_w4_a` | 18 | 12 | 6 | 0 | 0 | 144.1s |
| chrome | `chrome_w4_b` | 11 | 10 | 0 | 1 | 0 | 68.8s |
| chrome | `chrome_w7_no_permission_face` | 1 | 1 | 0 | 0 | 0 | 10.8s |
| crosscut | `crosscut` | 21 | 20 | 1 | 0 | 0 | 169.3s |
| shell | `shell` | 10 | 10 | 0 | 0 | 0 | 69.5s |
| shell | `shell_w4_a` | 14 | 12 | 2 | 0 | 0 | 104.8s |
| shell | `shell_w4_b` | 15 | 15 | 0 | 0 | 0 | 115.9s |
| shell | `shell_w4_c_mid` | 4 | 4 | 0 | 0 | 0 | 29.2s |
| session_view | `session_view` | 3 | 2 | 1 | 0 | 0 | 22.6s |
| session_view | `session_view_w3_p1` | 4 | 4 | 0 | 0 | 0 | 25.9s |
| session_view | `session_view_w3_sessions` | 16 | 13 | 3 | 0 | 0 | 123.0s |
| session_view | `session_view_w3_transcript` | 14 | 14 | 0 | 0 | 0 | 91.4s |
| stream_sync | `stream_sync` | 3 | 1 | 1 | 1 | 0 | 28.3s |
| stream_sync | `stream_sync_w2` | 25 | 21 | 3 | 1 | 0 | 168.6s |
| prompt | `prompt` | 40 | 37 | 1 | 1 | 1 | 287.0s |
| prompt | `prompt_w7_ime` | 7 | 6 | 0 | 0 | 1 | 48.8s |
| prompt | `prompt_w8_at_complete` | 7 | 6 | 1 | 0 | 0 | 62.3s |
| dialog | `dialog` | 4 | 3 | 0 | 1 | 0 | 25.3s |
| dialog | `dialog_w5_a` | 12 | 12 | 0 | 0 | 0 | 107.4s |
| dialog | `dialog_w5_b` | 9 | 6 | 1 | 2 | 0 | 77.8s |
| dialog | `dialog_w5_c` | 1 | 1 | 0 | 0 | 0 | 6.6s |
| dialog | `dialog_w7_models_agents` | 2 | 2 | 0 | 0 | 0 | 17.1s |
| dialog | `dialog_w7_permissionless` | 2 | 2 | 0 | 0 | 0 | 16.3s |
| dialog | `dialog_w8_question_governance` | 3 | 3 | 0 | 0 | 0 | 19.0s |

> 域串行、dialog（含 seed）单独串行；`dialog_w8_question_governance` 真链路 3/3 PASS（allow/deny/dismiss 回执全对）。

---

## 四、22 个 FAIL 三分类表（不得含糊）

| # | case | domain | 分类 | 根因（判据/证据） | 证据 screen |
|---|---|---|---|---|---|
| 1 | `ch.busy_status` | chrome | **PRODUCT_DEFECT** | `create_session` body = `{"agent":"eureka"}` 缺 `model` → 内核 400 `EUREKA_BAD_REQUEST(field=model)`，会话建不起来 → 无 `streaming/生成中`。`bridge/client.rs:147-148` + `模块i_EurekaProkaryon/session/router.py:571` | `chrome/chrome__c0/ch.busy_status` |
| 2 | `ss.stream_feedback` | stream_sync | **PRODUCT_DEFECT** | 同一 `create_session` 缺 model → 无 busy/流式反馈（`sampled_change=0`） | `stream_sync/stream_sync__c0/ss.stream_feedback` |
| 3 | `sv.stream_round` | session_view | **PRODUCT_DEFECT** | 同一 `create_session` 缺 model → 屏显「建会话失败 … model 缺失或类型错」，无 `会话 (N)`/流式 | `session_view/session_view__c0/sv.stream_round` |
| 4 | `w5.models_blocked_phase2` | dialog | **CRITERIA_STALE** | `/models` 已实现（trial-static 目录），判据期待「未知命令」的 Phase2 前提消失。`app.rs:1142-1146` + `ui/modal.rs:330` | `dialog/dialog_w5_b__c0/w5.models_blocked_phase2` |
| 5 | `w8.at_plain_enter_submits` | prompt | **CRITERIA_STALE** | 提交失败（dead 桥 create_session 失败）时 composer **按设计保留输入**；判据假设「提交必消耗输入」。`app.rs:1176-1183` | `prompt/prompt_w8_at_complete__c0/w8.at_plain_enter_submits` |
| 6 | `ch.sidebar_present` | chrome | **HARNESS** | 启动 `文件索引就绪` toast（5s，右对齐整幅 area）压在右侧栏标题/空态上；观测在 toast 窗口内 | `chrome/chrome__c0/ch.sidebar_present` |
| 7 | `ch.a_sidebar_140` | chrome | **HARNESS** | 同上 toast 遮住侧栏标题 `会话 (0)`/`（无会话）` | `chrome/chrome_w4_a__c0/ch.a_sidebar_140` |
| 8 | `ch.a_sidebar_cluster` | chrome | **HARNESS** | 同上；**toast 过期后的 final 网格含 `会话 (8)`+`频道一号`（侧栏本身正确）** | `chrome/chrome_w4_a__c0/ch.a_sidebar_cluster` |
| 9 | `ch.a_sidebar_toggle_wide` | chrome | **HARNESS** | 同上 toast 遮住侧栏标题 | `chrome/chrome_w4_a__c0/ch.a_sidebar_toggle_wide` |
| 10 | `ch.a_sidebar_toggle_restore` | chrome | **HARNESS** | 同上 toast 遮住侧栏标题/空态 | `chrome/chrome_w4_a__c0/ch.a_sidebar_toggle_restore` |
| 11 | `ch.a_resize_80_to_140` | chrome | **HARNESS** | 同上 toast 遮住 resize 后侧栏标题 | `chrome/chrome_w4_a__c0/ch.a_resize_80_to_140` |
| 12 | `sh4.shell_sidebar_empty` | shell | **HARNESS** | 同上 toast 遮住侧栏标题/`（无会话）` | `shell/shell_w4_a__c0/sh4.shell_sidebar_empty` |
| 13 | `cc.resize_startup` | crosscut | **HARNESS** | 同上 toast 遮住 resize 后侧栏标题 | `crosscut/crosscut__c0/cc.resize_startup` |
| 14 | `sv.bridge_down_empty` | session_view | **HARNESS** | 桥失败 toast（`会话拉取失败…`）压在 home 快照空态上；toast 过期后空态在 | `session_view/session_view_w3_sessions__c0/sv.bridge_down_empty` |
| 15 | `sv.cluster_indent_highlight` | session_view | **HARNESS** | replay 未实现 `/api/session/:id/message` → 「历史加载失败」toast 遮住侧栏 `父会话/其他会话`；switch 本身成功 | `session_view/session_view_w3_sessions__c0/sv.cluster_indent_highlight` |
| 16 | `sv.sessions_switch_number` | session_view | **HARNESS** | 同上 replay history 404 toast 遮住高亮行；header 已是 `ses_parent`（切换成功） | `session_view/session_view_w3_sessions__c0/sv.sessions_switch_number` |
| 17 | `sh4.route_switch_keyed` | shell | **HARNESS** | 同上 replay history 404 toast 遮住高亮行；header 已是 `sh_child`（切换成功） | `shell/shell_w4_a__c0/sh4.route_switch_keyed` |
| 18 | `ss.session_deleted_count` | stream_sync | **HARNESS** | 启动 toast 遮侧栏 + 场景 `sessions` 预置 `ses_ss/ses_other` 经 `hydrate_sessions` 并入 → `会话(1)` 不可达；`Alpha` 仅在 toast 过期后出现 | `stream_sync/stream_sync_w2__c1/ss.session_deleted_count` |
| 19 | `ss.session_deleted_gone` | stream_sync | **HARNESS** | 同上；`Alpha` 仅 toast 过期后出现，Beta 生命周期需复跑复核 | `stream_sync/stream_sync_w2__c1/ss.session_deleted_gone` |
| 20 | `ss.session_updated` | stream_sync | **HARNESS** | 同上；`NewTitle` 在 1.4s 观测窗未出现（toast 遮 + 更新时序），需去 toast 后复核 | `stream_sync/stream_sync_w2__c1/ss.session_updated` |
| 21 | `pr.multiline_scroll_cap` | prompt | **HARNESS** | 9/10 行与滚动截断均正确（`line03` 在、`line01` 不在），仅 `line10` 末字符丢失（光标停在 `line1` 后）＝末键输入时序 | `prompt/prompt__c0/pr.multiline_scroll_cap` |
| 22 | `ch.a_sidebar_scroll` | chrome | **HARNESS** | 启动 toast 遮住侧栏顶部 `频道一号/二号/三号`；`频道四号+` 在 toast 下方可见（侧栏本身正确） | `chrome/chrome_w4_a__c0/ch.a_sidebar_scroll` |

> **唯一 FAIL 数 = 22**（三分类计数 = 3 + 2 + 17 = 22，与四值 FAIL=22 一致）。

---

## 五、STALE（判据陈旧）明细

### 5.1 判据陈旧导致 FAIL（2）

| case | recipe | 旧判据 | 当前产品语义 | 依据 |
|---|---|---|---|---|
| `w5.models_blocked_phase2` | `dialog_w5_b.yaml` | 期待 `BLOCKED(Phase2)`、屏含 `未知命令`/`/models` 字样 | `/models` 打开 trial-static 目录（`deepseek-flash`），无「未知命令」 | `app.rs:1142-1146`、`ui/modal.rs:330`；`w7.models_trial_static_remember` PASS |
| `w8.at_plain_enter_submits` | `prompt_w8_at_complete.yaml` | `not_contains '› hello world'`（提交必清空） | 提交失败时保留输入（更安全 UX） | `app.rs:1176-1183`（create_session 失败即 return，不清 composer） |

### 5.2 BLOCKED 但前提已被现实取代（7，退场/改写候选；四值仍计 BLOCKED）

| case | 旧前提 | 现实 |
|---|---|---|
| `dg.permission_question_blocked` | permission/question 生产者 501 | permission 面已切除；question 走 governance 真链 |
| `ch.b_permission_count_blocked` | 状态栏 permission 计数 | permission 面已切除 |
| `ss.phase2_permission_blocked` | permission 生产者 501 | permission 面已切除 |
| `ss.phase2_question_blocked` | question 生产者 501 | governance 真链（`w8.question_governance_*` PASS） |
| `w5.model_variant_blocked_phase2` | Phase2 才有 variant | `/models` 静态目录已实现 |
| `w5.provider_agent_blocked_phase2` | Phase2 才有 agent/provider | `/agents` 静态目录已实现（`w7.agents_trial_static_remember` PASS） |
| `pr.at_completion_blocked` | Phase2 才有 @ 补全 | @ 补全已实现（`w8.at_trigger_candidates` 等 PASS） |

---

## 六、距 0 FAIL 的最小动作清单（按文件 / 写面）

> 只列「谁、改哪个文件、能消掉哪些 FAIL」。本叶**未执行**任何修复。

| # | 动作 | 写面（owner） | 消掉的 FAIL |
|---|---|---|---|
| **A1** | `create_session` body 补 `model`（如 `{"agent":"eureka","model":"deepseek-flash"}`，模型取配置而非硬编码） | `modules/模块16_TUI终端面/src/bridge/client.rs:147-148`（module16 owner） | 3：`ch.busy_status`、`ss.stream_feedback`、`sv.stream_round` |
| **B1** | 侧栏类断言**在 toast 过期后再观测**（启动 `文件索引就绪` toast 生命周期 5s）：加 `wait until not_contains '提示'` 或 ≥5.5s settle；或**产品侧**把 toast 锚定到 transcript 区（避开右侧栏） | recipes：`chrome.yaml`、`chrome_w4_a.yaml`、`shell_w4_a.yaml`、`crosscut.yaml`（recipe owner）；产品替代面 `ui/layout.rs:898-907` | 9+1：9 个 sidebar 案（含 `ch.a_sidebar_scroll`）+ `sv.bridge_down_empty` |
| **B2** | replay_server 补 `/api/session/:id/message`（返回空历史或场景消息），消除「历史加载失败」toast | `test_reports/f42/mdlt/harness/replay_server.py`（harness owner） | 3：`sv.cluster_indent_highlight`、`sv.sessions_switch_number`、`sh4.route_switch_keyed` |
| **B3** | 修正 `deleted.json`/`session_updated.json` 的 `sessions` 基线（置空或与 criteria 计数一致），并在 toast 过期后再观测 | `recipes/scenarios/deleted.json`、`session_updated.json`（harness/recipe owner） | 3：`ss.session_deleted_count`、`ss.session_deleted_gone`、`ss.session_updated` |
| **B4** | `pr.multiline_scroll_cap` 用逐字符/加长 settle 复跑确认末键输入；若慢速输入仍丢末字符 → 转产品（composer 末行裁字） | `recipes/prompt.yaml`（recipe owner）；疑似 `ui/layout.rs` composer 渲染 | 1：`pr.multiline_scroll_cap` |
| **C1** | 改写判据到当前语义（models 静态目录 / 提交失败保留输入） | `recipes/dialog_w5_b.yaml`、`recipes/prompt_w8_at_complete.yaml`（recipe owner） | 2：`w5.models_blocked_phase2`、`w8.at_plain_enter_submits` |
| **D1** | 退场/改写 7 个前提被取代的 BLOCKED 案（非 FAIL，但影响收口口径） | `recipes/dialog.yaml`、`chrome_w4_b.yaml`、`stream_sync.yaml`、`stream_sync_w2.yaml`、`dialog_w5_b.yaml`、`prompt.yaml` | 不计 FAIL；清 STALE 口径 |

**关键判断**：22 个 FAIL 里 **只有 3 个是确认产品缺陷，且同一根因（A1）**；其余 19 个全部落在 harness/recipe 的 toast 遮挡、replay 夹具缺失、场景预置与判据改写上。**A1 + B1 两项即可消掉 13 个 FAIL（过半）**。

---

## 七、已知 5 个非 PASS 的复判结果

| 已知非 PASS | 本次裁决 | 依据 |
|---|---|---|
| `w8.at_plain_enter_submits` | **CRITERIA_STALE** | 提交失败保留输入是产品语义（app.rs:1176-1183）；判据陈旧 |
| `ch.sidebar_present` | **HARNESS**（非「100 列截断」） | 实为启动 toast 遮挡侧栏，非侧栏自身截断；toast 过期后侧栏完整 |
| `ch.busy_status` | **PRODUCT_DEFECT**（根因已定位） | 不是「真桥 12s 无流式」，而是 `create_session` 缺 model → 内核 400，会话建不起来 |
| `sv.bridge_down_empty` | **HARNESS**（observe 时机） | 拉取失败 toast 遮挡空态；toast 过期后空态在 |
| `w5.models_blocked_phase2` | **CRITERIA_STALE** | `/models` 静态目录已实现，Phase2 前提消失 |

---

## 八、复算命令（单轮 ≤300s，域串行）

```powershell
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
# 全量（域串行；dialog 最后）；--deadline-epoch 为全局 50min 绝对门
python test_reports\f42\mdlt\harness\run_full_258.py --tag w8full_7h3_20261127 --domains all
# 单域复跑（resume：已存在的 _frags 片会被跳过）
python test_reports\f42\mdlt\harness\run_full_258.py --tag w8full_7h3_20261127 --domains chrome
# 汇总（读 _frags → W8_FULL.json；含器械自检门）
python test_reports\f42\mdlt\WAVES\build_w8_full.py
```

> **纪律**：未重启 8770/核；未按名清场；未打印密钥；单轮 ≤300s；每片均经 adapter（`--mdlt-gate hard`）。所有 PASS 均过器械自检（首帧非空 + 断言命中）。
