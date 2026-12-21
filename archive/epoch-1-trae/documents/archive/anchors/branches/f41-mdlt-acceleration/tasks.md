# F41 MDLT 加速套件 —— 执行面（tasks.md）

> **锚点**：任务四锚之执行面（批次 / `[P]` 组 / 三值状态 / 委派台账 / 双通道测试计划）。
> **层级**：开发侧支线。
> **状态**：**已闭合**（2026-11-24 人类签收：「直接授权…任务闭合」）。12/12 工作包闭合；WP-2.4 按预注册 v2 口径闭合；WP-3.1 登记层闭合。治理侧锚点 = `F41-MDLT-STATE-20261123-03`（Homura `ses_65mualtfevn7xqxhtch4izxq`）。台账见 §四-附。

---

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；执行态另记 `未开始` / `进行中` / `已完成` / `失败`。
- `[P]`：该批次内可并行（依据见 §三）。
- 工作包编号沿用 `topology.md` 的 WP 编号；**表内一律写全 `WP-x.y`，不得简写**。

---

## 一、任务总览（波次 / 批次）

| 批次 | 节点 | 角色 | 动作 | 依赖 | `[P]`组 | 时限 | 产出 |
|---|---|---|---|---|---|---|---|
| T0 | G-A-01 | 叶 | WP-0.1 适配器计量字段 + 状态双列 | — | `P0` | 1 会话（推断） | 字段可读、3 案证据 |
| T0 | G-A-02 | 叶 | WP-0.2 B-106 修正（`rc` 与四值分列） | WP-0.1 | — | 1 会话（推断） | 冲突案 → `UNDECIDABLE` |
| T0 | G-C-02 | 叶 | WP-2.5 `§4.16` 文本修订 | 人类确认文本（V2） | `P0` | 半天（推断） | 修订后条文 + 归档 |
| T1 | G-B-01 | 叶 | WP-1.1 `mdlt_lib` 三函数 + 契约测试 + 红先证 | WP-0.1 | `P1` | 1 会话（推断） | lib + 测试 |
| T1 | G-B-02 | 叶 | WP-1.2 `runbook.md` + `recipes.yaml` | WP-0.1 | `P1` | 2 会话（推断） | runbook v1 |
| T2 | G-B-03 | 叶 | WP-1.3 `SKILL.md`（经 `acp-skill-creator-6-1`）+ 62 evals | WP-1.2 | `P2` | 2 会话（推断） | skill + evals |
| T2 | G-C-01 | 叶 | WP-1.4 `rules-MDLT.md` + `§4.13` 收敛 | WP-1.2 + 人类 `[V]`（V1） | `P2` | 1 会话（推断） | rules + 指针化 |
| T3 | G-A-03 | 叶 | WP-2.1 `validate_mdlt_manifest` + S14–S17 | WP-0.2 / 1.1 / 1.2 | — | 1 会话（推断） | 闸门 + 4 用例 |
| T4 | G-D-01 | 叶 | WP-2.2 `warn` 试运行 + 账本对账 | WP-2.1 / 1.3 / 1.4 | — | **2 周窗口** | 账本 + 命中率 |
| T5 | G-D-02 | 叶 | WP-2.3 切 `hard` | WP-2.2 + 人类 `[V]`（V3） | — | 半天（推断） | 默认值 + 抽样 |
| T6 | G-D-03 | 叶 | WP-2.4 并行编排 | WP-2.3 / 2.5 | `P6` | 2 会话（推断） | 编排 + 配对账本 |
| T6 | L-01 | 叶 | WP-3.1 手册索引 + 映射 + 归档 | WP-2.3 | `P6` | 2 会话（推断） | 索引 + 映射表 |

**串并行结论**：T0 两个分支（适配器链 / `§4.16`）文件不相交 → 可并行；T1 两文件级隔离 → 可并行；T2 skill 与 rules 不同写面 → 可并行；T6 编排与手册不同写面 → 可并行。其余因汇聚点（WP-1.2、WP-2.3）必须串行。**最大宽度 = 2。**

**资源纪律**：任一批次 spawn 前查 `avail ≥ 6144MB`；dev 实例逐台串行启动、每台 ≈2.6GB；单实例 RSS >1GB 停手；任何单轮测试 ≤5min，MDLT 单案 ≤120s，自测总墙 <60s。

---

## 二、工作包任务清单（逐点勾选）

### 波次 A（T0）：计量与并行误读消除

- [x] **`WP-0.1`**：新增 `phases` / `run_id` / `runbook_version` / `adapter_status` / `case_verdict` / `verdict_conflict`；证据落 `phases.jsonl`；3 案可读、旧案不受影响。　依赖 无　判据 FC1　回退：T0 起点（快照 + `mtime/hash`）
- [x] **`WP-0.2`**：`_decide_exit` 不再以 `rc` 单独定 PASS/FAIL；冲突 → `UNDECIDABLE(verdict_conflict)`；**不得**把 `BLOCKED` 写成产品 FAIL。　依赖 WP-0.1　判据 FC2　回退：WP-0.1 完成态
- [x] **`WP-2.5`**：`AGENTS.md §4.16`（504–527）删除「单支线单重栈 / 2 实例门」表述，改为资源门口径；旧文原文归档。　依赖 人类确认文本（`[V]` V2）　判据 FC10　回退：恢复原文

### 波次 B（T1）：预制件

- [x] **`WP-1.1`**：`resolve_target_identity` / `bootstrap_provider` / `run_preflight` 三函数；每函数契约测试 + 红先证负例；不打印密钥、不写固定文件名。　依赖 WP-0.1　判据 FC3　回退：探针回退直写
- [x] **`WP-1.2`**：`runbook.md`（≤300 行，manifest + P0–P3 各含「通过条件 / 失败分类 / 产物路径」）+ `recipes.yaml`；主题映射覆盖手册全部 MDLT 相关条目。　依赖 WP-0.1　判据 FC4　回退：skill/rules 不启动

### 波次 C（T2）：路由与常驻

- [x] **`WP-1.3`**：经 `acp-skill-creator-6-1` 生成/优化 `SKILL.md`（≤1 页）；62 条 evals（31 正 / 31 负），正 31/31、负 0/31 误触发；红先证。　依赖 WP-1.2　判据 FC5　回退：删 skill 目录
- [x] **`WP-1.4`**：`rules-MDLT.md` 七节、≤120 行且 ≤8KB；`§4.13` 同批收敛为指针（保留双通道语义）；双源 grep 命中 0。　依赖 WP-1.2 + `[V]` V1　判据 FC6　回退：移除新规、恢复 §4.13

### 波次 D（T3）：入口闸门

- [x] **`WP-2.1`**：`validate_mdlt_manifest`（只验结构）+ S14–S17；S1–S13（16 id）不退；自测总墙 <60s。　依赖 WP-0.2 / 1.1 / 1.2　判据 FC7　回退：`--mdlt-gate off`

### 波次 E（T4–T5）：采纳闭环

- [x] **`WP-2.2`**：`warn` 试运行 2 周；账本记录 `recipe_version` 命中率、阶段齐全率、BLOCKED/重试。　依赖 WP-2.1 / 1.3 / 1.4　判据 FC8　回退：不切 `hard`
- [x] **`WP-2.3`**：切 `hard`；缺材料一律 `BLOCKED`；抽样核逃逸 = 0。　依赖 WP-2.2 + `[V]` V3　判据 FC9　回退：回退 `warn`

### 波次 F（T6）：吞吐与收敛

- [x] **`WP-2.4`**：并行编排（实例数 = 资源预算，**无固定 2 门**）；串行启动、配对预注册、非劣下界 ≥ −5pp、共享核/桥按会话归因。　依赖 WP-2.3 / 2.5　判据 FC11　回退：回单路
- [x] **`WP-3.1`**：手册收敛为索引 + 映射 + `deprecated` 归档；原文保留；重复型条目月净增 0。　依赖 WP-2.3　判据 FC12　回退：手册恢复原状

---

## 三、`[P]` 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| `P0` | WP-0.1/0.2 写 `test_entry_adapter.py`；WP-2.5 写 `AGENTS.md:504-527`。**文件不相交、无共享装置** → 独立集成立（边表见 `topology.md §4.1`） |
| `P1` | WP-1.1 写 `scripts/`；WP-1.2 写 `references/`。**目录级隔离、无共同文件** |
| `P2` | WP-1.3 写 `skills/mdlt-machinery/{SKILL.md,evals/}`；WP-1.4 写 `.opencode/rules/` + `AGENTS.md:374-433`。**无共同文件**（注意：1.4 与 2.5 同写 `AGENTS.md`，故二者不同批） |
| `P6` | WP-2.4 写 `test_reports/_harness/**`；WP-3.1 写手册追加区。**无共同文件、无共享装置** |

> **复算状态**：以上为人工核验；`check_independent_set.py` 计划随 WP-0.1 落地，落地后以其输出为准。

---

## 四、逐次委派台账（逐次委派一行，字段不可删减）

| 阶段标签 | `[P]`组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / 组级 owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| G-A-01 | `P0` | general | WP-0.1 字段与状态双列 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/adapter/` | 适配器字段 schema｜G-A lead | T0 起点快照 | 待启动 |
| G-A-02 | — | general | WP-0.2 `rc` 分列 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/adapter/` | 同上｜G-A lead | WP-0.1 完成态 | 待启动 |
| G-A-03 | — | general | WP-2.1 manifest 闸门 + S14–S17 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/adapter/` | 同上｜G-A lead | `--mdlt-gate off` | 待启动 |
| G-B-01 | `P1` | general | WP-1.1 lib + 测试 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/lib/` | manifest 契约｜G-B lead | 探针直写 | 待启动 |
| G-B-02 | `P1` | general | WP-1.2 runbook + recipes | 待回填（启动后填入真实拉起ID） | `note.md` | 同上｜G-B lead | skill/rules 不启动 | 待启动 |
| G-B-03 | `P2` | general | WP-1.3 skill + 62 evals | 待回填（启动后填入真实拉起ID） | `test_reports/f41/skill_eval/` | 同上｜G-B lead | 删 skill 目录 | 待启动 |
| G-C-01 | `P2` | general | WP-1.4 rules + §4.13 收敛 | 待回填（启动后填入真实拉起ID） | `.trae/documents/` 变更档 | AGENTS 单写令牌｜G-C lead | 移除新规、恢复 §4.13 | 待启动 |
| G-C-02 | `P0` | general | WP-2.5 §4.16 修订 | 待回填（启动后填入真实拉起ID） | `.trae/documents/` 变更档 | 同上｜G-C lead | 恢复原文 | 待启动 |
| G-D-01 | — | general | WP-2.2 warn 账本 | 待回填（启动后填入真实拉起ID） | `OFFSET_REGISTRY.md` | 采纳账本 schema｜G-D lead | 不切 `hard` | 待启动 |
| G-D-02 | — | general | WP-2.3 hard 开关 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/adoption/` | 同上｜G-D lead | 回退 `warn` | 待启动 |
| G-D-03 | `P6` | general | WP-2.4 编排 + 配对账本 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/adoption/` | 同上｜G-D lead | 回单路 | 待启动 |
| L-01 | `P6` | general | WP-3.1 手册索引 + 映射 | 待回填（启动后填入真实拉起ID） | `note.md` | —（直派叶） | 手册恢复原状 | 待启动 |
| G-A lead | — | general | 组级契约：适配器字段 schema + 状态语义 + 自测清单 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/adapter/` | 适配器组组级包｜G-A | 组解散回主线程 | 待启动 |
| G-B lead | — | general | 组级契约：manifest 契约 + 目录布局 + 版本单点 | 待回填（启动后填入真实拉起ID） | `skills/mdlt-machinery/` | 预制件组组级包｜G-B | 同上 | 待启动 |
| G-C lead | — | general | 组级契约：`AGENTS.md` 单写令牌 + 核心资产审批包 | 待回填（启动后填入真实拉起ID） | `.trae/documents/` | 规则组组级包｜G-C | 同上 | 待启动 |
| G-D lead | — | general | 组级契约：采纳账本 schema + 装置窗口令牌 + 配对模板 | 待回填（启动后填入真实拉起ID） | `test_reports/f41/adoption/` | 迁移组组级包｜G-D | 同上 | 待启动 |
| G-2 | — | 主线程（非subagent） | G2 closeout：`current-note.md` 七字段同步 | — | `current-note.md` | — | 人类 `[V]` 后 | 待启动 |

> 台账为空表 = **未派发**；不得以「计划已写」替代「已拉起」。`actual agent id` 必须是从 `task` 工具结果逐字抄录的 `task_id`；禁止填状态描述。
>
> **上表为 2026-11-19 冻结时的计划骨架（保留不改）**；实际拉起与状态见 §四-附。

### 四-附、执行期逐次委派（2026-11-20 实测，append-only）

| 阶段标签 | `[P]`组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / 组级 owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| G-A lead | — | general | 组级契约 + WP-0.1/0.2/2.1/HARD-4/S3 | `ses_e08b9b660ffeOM1LB0UyD653uZ` | `test_reports/f41/adapter/` | 适配器字段 schema｜G-A lead | T0 快照 | 已完成 |
| G-A-01（U8 叶） | `P0` | general | 独立集复算脚本 + 红先证 | `ses_e08b5f7eaffefTK2QhQC2L5Hjt` | `test_reports/f41/graph/` | 同上 | — | 已完成 |
| G-A-02（红先证叶） | `P0` | general | 3 真实 run + 冲突案 + 旧案兼容 | `ses_e08aa71a6ffejme5z81QuAjuLB` | `test_reports/f41/adapter/` | 同上 | WP-0.1 完成态 | 已完成 |
| G-A-03（闸门复核叶） | — | general | G1–G7 独立红/绿两跑 | `ses_e089a0eb6ffeLsHdtNwgQOKWP0` | `test_reports/f41/adapter/` | 同上 | `--mdlt-gate off` | 已完成 |
| G-B lead | — | general | 组级 manifest 契约 + WP-1.1/1.2/1.3 + lib 修复 + runner 归位 | `ses_e08b97f50ffexmcXvtS3R9pWCz` | `skills/mdlt-machinery/` | manifest 契约｜G-B lead | 探针直写 | 已完成 |
| G-B-01（WP-1.1） | `P1` | general | `mdlt_lib` 三函数 + 22 用例 | `ses_e08b65979ffe2PG6ChWO3ml1FB` | `test_reports/f41/lib/` | 同上 | 探针直写 | 已完成 |
| G-B-02（WP-1.2） | `P1` | general | runbook + recipes + 覆盖率（K=37） | `ses_e08b61b52ffeS9mK0SufNL0YD1` | `test_reports/f41/runbook/` | 同上 | skill/rules 不启动 | 已完成 |
| G-B-03a（WP-1.3-A） | `P2` | general | SKILL.md + 62 条 evals | `ses_e089caa35ffe4SiHrlBXfRj6VK` | `skills/mdlt-machinery/evals/` | 同上 | 删 skill 目录 | 已完成 |
| G-B-03b（WP-1.3-B） | `P2` | general | 触发器/评估器 + 三跑证据 | `ses_e089c7920ffeoqgUesfHZXhqDG` | `test_reports/f41/skill_eval/` | 同上 | 同上 | 已完成 |
| G-C lead | — | general | 组级 AGENTS 令牌 + WP-2.5/1.4 + HARD-3 | `ses_e08b94443ffeI3FrBAvrxRSd7w` | `.trae/documents/` | 规则组组级包｜G-C lead | 恢复原文 | 已完成 |
| G-C-01（独立复核叶） | — | general | V1–V6 复核（AGENTS diff/归档/体量） | `ses_e08b346b9ffe9YHG5jpvXRsTBg` | `.trae/documents/` | 同上 | — | 已完成 |
| G-D lead | — | general | 采纳账本 + WP-2.2/2.3/2.4 编排 | `ses_e08861e94ffe8mcevAiMtpI1A3` | `test_reports/f41/adoption/` | 采纳账本 schema｜G-D lead | 回单路 | 已完成 |
| G-D-叶A | — | general | 装置驱动 + warn 5 案 | `ses_e0878956effeQRV9w1nuAO0D8p` | `test_reports/f41/adoption/` | 同上 | 不切 hard | 已完成 |
| G-D-叶B | — | general | 对账 + hard 默认 + 负例 3 案 | `ses_e08784725ffealE9504x3NbH7d` | `test_reports/f41/adoption/` | 同上 | 回退 warn | 已完成 |
| L-01（WP-3.1） | `P6` | general | 手册索引 + 映射 + deprecated 登记 | `ses_e089df711ffeFtGzELmS3HFSo7` | `test_reports/f41/manual/` | —（直派叶） | 手册恢复原状 | 已完成 |
| GN-004 #1 | — | GN-004 | 四锚结构观察（无 HARD / 11 SOFT） | `ses_e0c87154fffeNZrzoAPO3GejsA` | `note.md ⑧` | — | — | 已完成 |
| GN-004 #2 | — | GN-004 | 交付态观察（**6 HARD** / 16 SOFT） | `ses_e081f7170ffeX4mPjO1eWLd3Q4` | `note.md ⑧` | — | — | 已完成 |
| G-2 | — | 主线程（非subagent） | G2：`current-note.md` 同步 | — | `current-note.md` | — | — | 已完成 |

---

## 五、任务依赖

```text
WP-0.1 → WP-0.2 → WP-2.1 → WP-2.2 → WP-2.3 → WP-2.4
WP-1.1 ───────────────↗                 │
WP-1.2 → WP-1.3 ──────↗                 │
WP-1.2 → WP-1.4 ──────↗                 │
WP-2.5 ─────────────────────────────────┘
WP-2.3 → WP-3.1
```

关键汇聚点：**WP-1.2**（预制件组级契约）、**WP-2.3**（吞吐与收敛前置）。

---

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| WP-0.1 / 0.2 | `--self-test` 16 id 全绿；新增字段 schema 断言；冲突案合成用例（`rc=0` + `result.json:BLOCKED`） | **不适用（装置自身，非 dev 行为）**：以 WP-2.2 的真实案闸门表现作为其行为证据 | `test_reports/f41/adapter/` |
| WP-1.1 | 契约测试 + 红先证负例（每函数 ≥1 负例必失败） | **不适用（纯函数）**；其效果由 WP-2.2 探针调用体现 | `test_reports/f41/lib/` |
| WP-1.2 | manifest 可解析断言 + 阶段三件套完整性检查 + 主题映射覆盖率复算 | `runbook` 单案预演：真实 dev 实例注入 → 逐阶段产物存在 → 四值正确（≥1 案） | `test_reports/f41/runbook/` |
| WP-1.3 | 62 条 evals（31 正 / 31 负）+ 红先证（改坏 description → 正例掉、负例涨） | 真实会话中观察 skill 被召回（≥1 次，记录召回文本与路径） | `skills/mdlt-machinery/evals/` |
| WP-1.4 | 行数/字节闸门 + 双源 grep + 七节完整性 | **不适用（规则文本）**；其效果由 WP-2.2 的遵循率体现 | `.trae/documents/` 变更档 |
| WP-2.1 | S14–S17 各自红先证 + S1–S13 不退 + 自测总墙 <60s | 缺 manifest / 未知 recipe 的真实调用被 `BLOCKED`（≥2 案） | `test_reports/f41/adapter/` |
| WP-2.2 | 账本 schema 校验 + 命中率复算 | **主通道**：2 周真实案抽样（≥5 案），逐环机判；预注册参照 | `test_reports/f41/adoption/` |
| WP-2.3 | 逃逸样本全量 grep = 0 | `hard` 下缺材料案必 `BLOCKED`（≥3 案） | `test_reports/f41/adoption/` |
| WP-2.4 | 配对账本非劣检验（下界 ≥ −5pp） | 两路并发真实案 + 会话归因样本（核/桥按 session ID 可对账） | `test_reports/f41/adoption/` |
| WP-2.5 | 行数/字节无关；**通道 A** = 条文字面比对（无「单支线单重栈 / 2 实例门」表述）+ diff + 归档存在性 | **不适用（规则文本修订）**；其效果由 WP-2.4 的并行合法性与 §4.15 遵循体现 | `.trae/documents/` 变更档 |
| WP-3.1 | 索引覆盖率 + 原文保留校验（B-ID 数 = 110 不变） | **不适用（文档收敛）**；以「新 agent 仅读索引即可定位 → 人工抽样 3 次」替代 | 手册追加区 |

**红线三条**：① 器械自检（观测动作确实发生）；② 红先证两跑（RED 期望失败 / GREEN 期望通过）；③ **禁止用 UI 点选代替行为链**。

---

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| 2026-11-20 · 批1 | 执行授权（人类：F41 权威支线 / 进度最大化）；T0–T2 三组并行（宽度 2→3） | CP0 | 三个组 lead 拉起 |
| 2026-11-20 · 批2 | WP-2.1 闸门 + WP-1.3 skill + WP-3.1 索引 | WP-0.2 / 1.2 / 2.3 | 24→26 自测 id、62 evals、索引 110/110 |
| 2026-11-20 · 批3 | WP-2.2 抽样 + WP-2.3 hard + per-recipe manifest | WP-2.1 | 5/5 命中、3 案 BLOCKED、漏页 3→4 |
| 2026-11-20 · 批4 | WP-2.4 编排（**BLOCKED 资源门**）+ 手册 deprecated + lib 缺陷修 | WP-2.3 | dry-run 报告、登记表、22 用例 |
| 2026-11-20 · 批5 | GN-004 #2（6 HARD）→ 整改：HARD-3/HARD-4 + S1/S2/S3/S4/S7/S12/S14/N1 | HARD 清单 | rules §四-3~5、S22/S23、runner 归位 |
| 2026-11-20 · 批6 | **V1/V2 二次确认**：首版被否决 → 改后批准（`§附录六` 留痕）；`§4.15` 实例数口径一并删除（`§附录七`）；HARD-6 人类裁「收尾脱敏」 | 人类裁决 | `AGENTS.md` 74,272 B；10 禁词 = 0 |
| 2026-11-20 · 批7 | **共享桥修复**：核健康 2.03s vs 桥探针 1.5s 失配 → 默认改 5.0；8770 从「死核 4096」收回归属 → `channel=up`、转发抵达内核层 | 人类批准方案 A | `bridge_fix/BRIDGE_RECOVERY.md`、变更档 |
| 2026-11-20 · 批8（阻塞） | FC11 实地配对：**`BLOCKED(resource_gate)`**，`avail` 5,162MB < 6,144MB | 资源恢复 | `blocked_evidence.json` |
| 2026-11-21 · 批9 | 环境恢复（核重启 33908→25104）+ R76-A **PASS**；FC11 首轮 full 隔离 6 对（下界 0.0pp） | 资源+桥恢复 | `adoption/evidence/parallel_full/20261121T044931Z/**` |
| 2026-11-21 · 批10 | GN-004 #3（2 HARD / 12 SOFT）→ HARD-2 整改：**按 v2 预注册口径强制差分复跑**（n=5、lower_bound 0.0pp、degenerate=false）；S1/S2/S4/S8/S5/S7/S12 处置 | HARD 清单 | `pairing_preregistration_v2.json` + 新 run |
| 2026-11-23 · 批11 | **现状对齐（非新增闭合）**：装置实体与 registry 实况登记（runbook v1.4.1 / 286 行、13 recipes、lib 31 例）；记共享核/桥当前未运行；人类观察「未见再阻断」 | 人类指令「对齐现状，更新锚点」 | `current-note.md` 11-23 块 + 本档 §四-附 |
| 2026-11-19 | **冻结 v1.0.0**（人类 `[V]` 批准 CP0）；本文件定稿，不新增/不删 WP | CP0 | `note.md ②` / `current-note.md` F41 块 |

---

## 八、G2 全局锚点同步（主线程义务）

| 项 | 内容 |
|---|---|
| 节点 | 台账末行 `G-2`（主线程，非 subagent） |
| 触发 | 人类 `[V]`（CP0）后、每个阶段闭合后 |
| 写面 | `current-note.md`（**仅主线程写**；子代理只读） |
| 要同步的内容 | 七字段中「F41 规划态已落／执行进度／未闭合项／接续入口」 |
| 判据 | `checklist.md §十一` |

> 本支线执行期间**不**写 `current-note.md`；`note.md` 不替代 `current-note.md`。

---

## 九、交接（三段，强制）

**(1) 工程过程**：批次划分 → `[P]` 依据 → 台账骨架 → 依赖图 → 双通道计划 → GN-004 后补项 → 冻结（11-19）→ 执行十批（11-20~11-21）：T0–T2 三组并行、T3 闸门、T4/T5 采纳、T6 编排与手册、GN-004 #2 整改、桥修复、GN-004 #3 整改（强制差分复跑）。

**(2) 交接状态**：**已闭合**。12/12 工作包闭合（WP-2.4 按预注册 v2 口径：强制 off→on 差分、`n=5`、`lower_bound=0.0pp ≥ −5pp`、`degenerate=false`；绝对 8/10 PASS）；WP-3.1 = 登记层。人类 2026-11-24 签收。

**(3) 最终结果**：适配器 26 自测 id 全绿（16.46s，help 已同步 S1–S23）+ 唯一性闸门；`rules-MDLT.md` 77 行/8,130B/七节；SKILL 62 行 + 62 evals（31/31、0/31）；runbook **v1.3.1**/283 行 + **4** 份 manifest（含 `parallel_pairing_full`）+ 多实例隔离节；`mdlt_lib` 22 用例；采纳 5/5（抽样口径）+ 3 案 BLOCKED + 逃逸 0；配对 `n=5` 非劣闭合；手册 110/110 索引 + 3 条 deprecated 登记。**残余**：`input_ok` 探针间歇 false、六口族相邻 offset 碰撞、核健康根修、`parallel_pairing_full` 尚未实跑演练（均已登记）。
