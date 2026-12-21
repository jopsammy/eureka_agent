# W8 · 判据第二波：7 个 BLOCKED 退场 + 2 个 STALE 改写（f42 支线 7I-3 叶）

> 波次：f42 支线 **7I-3 叶（判据）** ｜ 生成：2026-11-27
> 依据：`WAVES/W8_FULL.md`（§5.1 = 2 个 CRITERIA_STALE FAIL；§5.2 = 7 个 BLOCKED 前提被现实取代）+ `DEFECT_TRIAGE.md §十五（7E-2 映射）/ §十六（7H-2 退场）`。
> 写面：`test_reports/f42/mdlt/recipes/**` + 本文 + `DEFECT_TRIAGE.md`（append）。**不改产品代码、不跑 live（复跑归 7H-3）、不碰 8770、不打印密钥、不改冻结注册表 `recipes.yaml`**。
> 判据纪律：**退场而非放宽** —— 删除的判据不换成「只要不崩」；改写的判据钉当前真实文案/真实行为，仍要求具体 token。
> 自检：`runner.py --list`（`harness/runner.py` 内建 `run_with_wall`，代码级墙）→ **251 案 / rc=0**；7 个被改文件 `yaml.safe_load` 全通过（92 案）；改写语义断言逐项校验 `ok=true`；被删 id 全不存在；改文件内无残留 `BLOCKED(Phase2)`。

---

## 一、计数变化（可解释）

| 口径 | before | after | Δ | 解释 |
|---|---|---|---|---|
| 总 case（全 recipes） | **258** | **251** | **−7** | 退场 7 个前提被取代的 BLOCKED 案 |
| recipe 文件数 | 27 | 27 | 0 | 未新增/删除 recipe 文件（仅改既有文件） |
| BLOCKED（superseded 集） | 7 | **0** | −7 | 7 个前提被现实取代，全部退场（替代案已由既有波次落地） |
| CRITERIA_STALE（判据级） | 2 | **0** | −2 | 2 个原地改写为当前语义（案数不变） |

**逐文件计数（本叶改动）**：

| recipe 文件 | before | after | Δ | 处置 |
|---|---:|---:|---:|---|
| `dialog.yaml` | 4 | 3 | −1 | 删 `dg.permission_question_blocked` |
| `chrome_w4_b.yaml` | 11 | 10 | −1 | 删 `ch.b_permission_count_blocked` |
| `stream_sync.yaml` | 3 | 2 | −1 | 删 `ss.phase2_permission_blocked` |
| `stream_sync_w2.yaml` | 25 | 24 | −1 | 删 `ss.phase2_question_blocked` |
| `dialog_w5_b.yaml` | 9 | 7 | −2 | 删 variant/provider 2 案；`w5.models_blocked_phase2` 原地改写（案数不变） |
| `prompt.yaml` | 40 | 39 | −1 | 删 `pr.at_completion_blocked` |
| `prompt_w8_at_complete.yaml` | 7 | 7 | 0 | `w8.at_plain_enter_submits` 原地改写 |

> 合计：99 → 92（−7），与全量 258 → 251 一致。

---

## 二、7 个 BLOCKED 的逐条处置（前提被现实取代 → 退场，指向替代案）

> 判定口径：**permission 面已切除**（非 Phase2 延后）→ 删/反证；**question / models / agents / @ 已实现** → 指向当前语义案；若确属产品当前无能力 → 保留并注「能力未实现 + 人类裁决」。本批 **7/7 全部为「前提被取代」**，无一为「产品当前无此能力」，故 **0 保留**。

| # | 旧 case（文件） | 旧前提 | 现实（依据） | 处置 | 替代案 |
|---|---|---|---|---|---|
| 1 | `dg.permission_question_blocked`（`dialog.yaml`） | permission/question producer 501 | permission **面已切除**；question 是**真治理链**（W8_FULL `w8.question_governance_*` 3/3 PASS） | **退场** | `dialog_w7_permissionless.yaml`（permission 反证）+ `dialog_w8_question_governance.yaml`（question 真链） |
| 2 | `ch.b_permission_count_blocked`（`chrome_w4_b.yaml`） | 状态栏 permission 计数（Phase2 501） | 状态栏**本无 permission 面**（footer 面在、`权限` 全不在；W8_FULL `w7.chrome_no_permission_face` PASS） | **退场** | `chrome_w7_no_permission_face.yaml::w7.chrome_no_permission_face` |
| 3 | `ss.phase2_permission_blocked`（`stream_sync.yaml`） | permission producer 501 | permission **面已切除** | **退场** | `dialog_w7_permissionless.yaml`（`w7.permission_legacy_*` 反证） |
| 4 | `ss.phase2_question_blocked`（`stream_sync_w2.yaml`） | question producer 501 | question **真链已具备**（submit→U6→SSE→TUI→reply→status） | **退场** | `dialog_w8_question_governance.yaml`（allow/deny/dismiss 真回执） |
| 5 | `w5.model_variant_blocked_phase2`（`dialog_w5_b.yaml`） | Phase2 才有 variant | `/models` **静态表已实现**（`app.rs:1142-1146`、`app.rs:1285-1295`）；variant（DG-130）并入同一静态目录 | **退场** | `dialog_w7_models_agents.yaml::w7.models_trial_static_remember` |
| 6 | `w5.provider_agent_blocked_phase2`（`dialog_w5_b.yaml`） | Phase2 才有 agent/provider | `/agents` **静态表已实现**（`app.rs:1295-1317`，4 agent + 后缀 + 记忆） | **退场** | `dialog_w7_models_agents.yaml::w7.agents_trial_static_remember` |
| 7 | `pr.at_completion_blocked`（`prompt.yaml`） | Phase2 才有 @ 补全 | `@` 补全**已实现**（`completion/{mod,scan,score,index}.rs`；`app.rs:1128-1134` 接线） | **退场** | `prompt_w8_at_complete.yaml`（`w8.at_*` 7 案：触发/选择插入/esc/引号/CJK/禁用/纯回车） |

### 说明（非「放宽」而是「去重 + 指向当前语义」）

- 7 案的替代案**早已存在并通过**（7E-2 / 7F / 7H 落地，见 `DEFECT_TRIAGE.md §十五/§十六` 与 W8_FULL 汇总）；本叶不再重复造同义案，避免「同一语义两份判据」。
- 对 **permission**：不是「放宽到不崩」，而是产品**根本没有这个面**；保留一个永远 `BLOCKED` 的「Phase2」案会把「能力已切除」伪装成「能力待实现」，与事实不符。反证案（`dialog_w7_permissionless`）更强：注入旧帧证明**无 UI / 不阻塞 / 无回执 / 无错误**。
- 对 **models/agents/@**：静态表 / 补全是**已实现能力**，旧案期待「未知命令 / Phase2」与当前产品冲突；当前语义案钉具体 token（`模型目录` / `试用期静态` / `deepseek-flash` / `命令面板` / `@…`），非弱断言。
- **`/variants` 命令本身仍不存在**（`command.rs:96` 会落「未知命令」）——但 variant **语义需求**已由 `/models` 静态目录承载（DG-130 与 DG-120 同表）。故按「需求被别处满足」退场，**不是**声明 `/variants` 已实现。

---

## 三、2 个 STALE（FAIL）的改写要点

### 3.1 `w5.models_blocked_phase2`（`dialog_w5_b.yaml`）→ 静态表断言

| 项 | 旧（stale） | 新（当前真实） |
|---|---|---|
| expected | `BLOCKED(Phase2)` + `blocked_if {contains: 未知命令}` | `{status: PASS}` |
| 等待 | `until {contains: 未知命令}` | `until {contains: 模型目录}` |
| 断言 | `contains 未知命令` + `contains /models` + `not Select model` | `contains 模型目录` + `contains 试用期静态` + `contains deepseek-flash` + **`not_contains 未知命令`** + `not_contains Select model` |

依据：`/models` 打开**项目内静态表**（`app.rs:1142-1146` `open_models`；文案 `app.rs:1285-1295`「模型目录…试用期静态…选择只在界面记忆，未切换」；后缀常量 `ui/modal.rs:322` `TRIAL_STATIC_SUFFIX="试用期静态"`）。选择+记忆+重开 `(当前)` 由 `w7.models_trial_static_remember` 覆盖；本案只钉「静态目录本身渲染出具体表项」。
红先证（RED）：断言 `contains 未知命令`（旧行为）→ 必须 FAIL；GREEN = 新静态表断言 PASS。

### 3.2 `w8.at_plain_enter_submits`（`prompt_w8_at_complete.yaml`）→ 提交失败保留输入 + 可重试

| 项 | 旧（stale） | 新（当前真实） |
|---|---|---|
| `typed` | `contains '› hello world'` + `not 命令面板` | 保留 |
| `sent` | **`not_contains '› hello world'`**（假定提交必清空） | **`contains '› hello world'`**（失败保留）+ `not 命令面板` |
| 语义 | 提交消耗输入 | 提交**失败**时 composer **按设计保留**输入（可重试），且纯回车**不被 @ 面板吞** |

依据：`send_prompt` 在 `create_session` 失败（dead 桥）时开错误模态并 `return`，输入**不被静默丢失**（`modules/模块16_TUI终端面/src/app.rs:1176-1183`）；W8_FULL 实测证据屏（`runs/w8full_7h3_20261127/prompt/prompt_w8_at_complete__c0/w8.at_plain_enter_submits/screen.txt`）在 Enter 后仍含 `› hello world` —— 旧判据 `not_contains` 因此 FAIL。改写把「输入保留（可重试）」钉为正断言，同时保留「纯回车不被 @ 补全面板吞（`not 命令面板`）」这一本条核心意图。
红先证（RED）：断言 `not_contains '› hello world' on sent`（旧「提交即清空」）→ 必须 FAIL；GREEN = 新「保留」断言 PASS。
> **诚实边界**：本叶只改写判据，**未跑 live**。两案改写后是否转 PASS 由 7H-3 复跑认定；若复跑仍 FAIL，则为真实产品/harness 问题，按新断言原样暴露，不以本改写掩盖。

---

## 四、剩余 BLOCKED 及理由

- **本批 7 个 BLOCKED → 0 保留**：逐条前提均被现实取代（permission 切除 / question 真链 / models·agents 静态 / @ 已实现），无一属「产品当前无此能力」。
- 因此当前 recipe 集**不再含**由本批核对的 7 个 `BLOCKED(Phase2)` 案；W8_FULL 的 `BLOCKED=7` 在本叶后归零。
- **不在本叶范围、仍可能非绿**（未改，归 7H-3 / owner）：3 个 `PRODUCT_DEFECT`（`ch.busy_status`/`ss.stream_feedback`/`sv.stream_round`，同一根因 `create_session` 缺 model）、17 个 `HARNESS`（toast 遮挡 / replay 夹具 / 时序）、2 个 `UNDECIDABLE(platform)`（IME 组合态）。这些是 FAIL/UNDECIDABLE，非 BLOCKED，不因本叶而变。

---

## 五、复算命令（单轮 ≤300s，代码级墙）

```powershell
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
# 案数 + id 自检（runner 内建 run_with_wall）
python test_reports\f42\mdlt\harness\runner.py --cases test_reports\f42\mdlt\recipes --out %TEMP%\f42_7i3_list --list
# 期望：251 案，rc=0；被删 7 id 不存在；w5.models_blocked_phase2 / w8.at_plain_enter_submits 仍在
```

> **纪律**：未重启 8770/核；未按名清场；未打印密钥；未跑 live；未改产品代码/冻结注册表。
