# F41 · G-B 组级契约（manifest 契约 v1.3.0）

> **性质**：G-B 预制件组的**组级契约**（group contract）。WP-1.1 / WP-1.2 两叶共享本文件；本文件是二者唯一的上游冻结物。
> **owner**：G-B lead（中层）。**写者**：G-B lead（单写者）。叶**只读**本文件，不得修改。
> **冻结时间**：2026-11-20。**当前版本 v1.3.0**（v1.3.0 = P0 provider 绑定改为三级真判定，见 §六-1；字段契约不变）（v1.2.1 = K 口径补「结构/登记类标题不计入分母」，见 §五；分母仍为 37）（v1.2.0 = P0 `agent_api` 鉴权与 `port_reconcile` 缺失源口径补口，见 §六-1）（v1.0.1 = 更正 §五 兄弟口径的 `literal_mdlt` 计数说明；**v1.1.0 = manifest 分文件落点** `references/manifests/<recipe_id>.md`，runbook 头部块降为模板示例；**字段约束 / 阶段名 / K=37 全不变**）。**变更规则**：任何字段变更须 G-B lead 显式发布 v1.0.x 新版本并在 `test_reports/f41/lib/CHANGELOG.md` 留痕；**不得边写边改契约**。
> **上游依据**：`spec.md` FC3 / FC4、`topology.md §六-3`、`tasks.md` WP-1.1 / WP-1.2、指导文档 §3.1 / §3.5。

---

## 一、manifest 字段（**冻结，逐字**）

> manifest 的**唯一落点** = `references/manifests/<recipe_id>.md`（每 recipe 一份净 manifest 块）；`runbook.md` 头部块**仅模板示例**，不得作为通用 manifest。`recipes.yaml` 的每条 recipe 是其**注册投影**（同一 `recipe_id` + `version` 必须一致）。

```yaml
manifest:
  recipe_id: <string>        # 注册表主键；必须命中 recipes.yaml
  version: <semver>          # 必须等于 recipes.yaml 中该 recipe_id 的 version
  applies_to: <string>       # 一句话：本 recipe 适用于哪类被测对象/场景
  phases:
    P0: {steps: [], evidence: [], pass_criteria: []}
    P1: {steps: [], evidence: [], pass_criteria: []}
    P2: {steps: [], evidence: [], pass_criteria: []}
    P3: {steps: [], evidence: [], pass_criteria: []}
  evidence: {}               # map: <文件名> -> {phase: P0..P3, purpose: <string>}
```

**字段语义约束**

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `recipe_id` | string | 是 | `^[a-z][a-z0-9_]{2,63}$`；等于 `recipes.yaml` 的 `recipe_id` |
| `version` | semver | 是 | `x.y.z`；等于注册表同 recipe 的 `version` |
| `applies_to` | string | 是 | 非空；一句话场景（不是步骤描述） |
| `phases` | map | 是 | **必须且仅含 `P0/P1/P2/P3` 四键**；每键含三数组 |
| `phases.Px.steps` | list[str] | 是 | 非空（≥1）；只写**操作步骤**，不写判据细节 |
| `phases.Px.evidence` | list[str] | 是 | 非空（≥1）；文件名必须在顶层 `evidence` 中有定义 |
| `phases.Px.pass_criteria` | list[str] | 是 | 非空（≥1）；**可机判**（等值/计数/结构/枚举），禁开放描述 |
| `evidence` | map | 是 | 非空（≥1）；值为 `{phase, purpose}`，`phase` ∈ P0..P3 |

**禁止**：`verdict_fields` / `channel` / `owner` 等字段本版**不写入 manifest**（四值枚举与 channel 属 `rules-MDLT.md` 语义，防双源）。

---

## 二、阶段名（**逐字冻结**）

| 键 | 名称（逐字） | 职责边界 |
|---|---|---|
| `P0` | `preflight` | 实例身份 + 端口三源 + agent API + 路由 + provider/model/输入口 + 资源门；**不注入** |
| `P1` | `drive` | 真实 UI 动作驱动（导航/开关/输入/注入）+ 每动作读回；**判读留 P2** |
| `P2` | `judge` | 逐环窗口 + 器械自检 + 四值判定（语义见 `rules-MDLT.md`） |
| `P3` | `closeout` | 三方对账 + 唯一 run 证据目录 + 精确清理 + 账本写回 |

- 阶段名**不得**写作 `P0_preflight` / `P3_evidence` 等变体（旧指导文档 §3.1 写法已作废）。
- runbook 正文章节标题必须逐字用：`## P0 · preflight` / `## P1 · drive` / `## P2 · judge` / `## P3 · closeout`。

### 2.1 每阶段三件套（runbook 硬要求）

每阶段必须含且只含以下三段标题（逐字）：`通过条件` / `失败分类` / `产物路径`。

- **通过条件**：可机判断言列表（引用 manifest 的 `pass_criteria`）。
- **失败分类**：只允许引用 `PASS / FAIL / BLOCKED / UNDECIDABLE` **四值名**，并给**判定口径**（何时归哪值）；四值的**语义定义**不在此重写（防双源 → `rules-MDLT.md`）。
- **产物路径**：相对 `<evidence-dir>/<case-id>/` 的**文件名**（须与 manifest `evidence` 一致）。

---

## 三、版本号单点位置

**唯一来源**：`runbook.md` 第一行标题 `# MDLT Runbook vX.Y.Z`。

- `recipes.yaml` 各 recipe 的 `version` **必须**等于该单点值的同主次版本（`x.y`），差异只允许 patch 级；
- 适配器 / 账本 / 覆盖率脚本一律**读该行**，不得自带版本常量；
- **manifest 落点（v1.1.0）**：每个 recipe 一份**净 manifest 块** → `references/manifests/<recipe_id>.md`；`runbook.md` 头部块降为**模板示例**（不得再作为通用 manifest，否则 `recipe_hit` 恒指向该 recipe）。
- 版本推进规则：只加 recipe → `MINOR`；改判据/阶段 → `MAJOR`；文案/路径修正 → `PATCH`。

---

## 四、证据契约（manifest.evidence ∩ F40 证据 10 件套）

`evidence` 至少要覆盖 F40 现有 10 件套中的 9 件（`summary.json` 由适配器产、不列入 recipe）：

`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`

外加 MDLT 专属 3 件（**新增，允许**）：

| 文件 | 生产阶段 | 用途 |
|---|---|---|
| `phases.jsonl` | P0–P3 | 阶段账本（每阶段 append 一行：`phase` / `t0` / `t1` / `evidence[]` / `ok`） |
| `selfcheck.json` | P2 | 器械自检（观测动作发生性：reload/DOM/注入/进程 ≥1 类） |
| `red_first.json` | P2 | 红先证两跑记录（RED 期望 `AssertionError`、GREEN 通过） |

**纪律**：证据目录 **run-scoped 唯一**（`<evidence-dir>/<case-id>/`），禁固定文件名跨 run 覆盖（`spec.md` J4）。

---

## 五、U9 分母冻结（K = 37）与覆盖率口径

**判定口径（显式可复算，冻结 v1.0.0）**

> 在 `10_机器活测与对账手册.md` 中取**条目级标题**（行首 `### ` 或 `#### `）；
> 若该条目的**标题或正文**命中下列**冻结 token 集**任一（ASCII token 按词边界、大小写不敏感；中文 token 按子串），则该条目计入分母。
>
> `MDLT` / `preflight` / `watchdog` / `stall` / `deadline` / `time_wall` / `机械活测` / `前置门` / `四值` / `时间墙`

> **结构/登记类排除（v1.2.1）**：标题以 `〇-N` 开头的登记/索引条目（如 2026-11-20 WP-3.1 在手册头部插入的 `〇-1、deprecated 登记表`）**不是手法条目**，不计入分母；其命中 token 仅因引用正文（如「时间墙」）所致。复算脚本在 `coverage.json.excluded_structural[]` 逐条留痕。
>
**冻结值：K = 37**（2026-11-20 实测；复算脚本 `test_reports/f41/runbook/coverage_mdlt_topics.py`）。

- 覆盖率 = `已映射条目数 / 37`；**目标 100%**；未映射项必须逐条写理由（写入 `coverage.json.unmapped[]`）。
- 允许一条目映射到**多个阶段**（`phases: [P0, P3]`），但至少要有一个主阶段。
- **边界声明（不改判据，只做透明）**：同为 MDLT 邻近条目但**不含冻结 token** 者（如 `B-93` 测试缺陷五类、`B-5` 探针复用）不计入 K；runbook 仍须按 ID 引用它们（不承诺计入覆盖率）。
- 兄弟口径（写入 `coverage.json.criteria_siblings`，仅作审计透明，**不作分母**）：标题含 MDLT/机械活测 = 10；标题或正文含 ASCII 字面 `MDLT`（词边界）= 18（v1.0.0 误记为 19，实为「含 `机械活测` 的并集」计数，2026-11-20 v1.0.1 更正）；标题或正文含 `MDLT`/`机械活测` 任一 = 19；广义 marker 集（CDP/preflight/前置门/watchdog/时间墙/四值/needle）= 52。

**K 冻结后**：runbook 头部（`# MDLT Runbook vX.Y.Z` 之后的 `> K=37 …` 行）必须写明 K 与该口径的复算命令。

---

## 六、消费者与接口

| 消费者 | 消费什么 | 约束 |
|---|---|---|
| WP-1.3（`SKILL.md`） | runbook 的 P0–P3 节标题与 manifest 字段名 | 只引用，不复制正文 |
| WP-1.4（`rules-MDLT.md` + `§4.13` 指针） | manifest 字段名 + 阶段名 + runbook 路径 | 规则只写义务，不写步骤 |
| WP-2.1（`validate_mdlt_manifest`） | 本文件 §一 / §二 / §三 的结构约束 | 只验结构，不判语义（`spec.md` J1） |
| WP-1.1（`mdlt_lib.py`） | **不消费 manifest**（只消费字段名做注释对齐）；`run_preflight` 产出的 `checks[]` **须与 P0 通过条件同名** | 防实现与 runbook 漂移 |
| 后续 MDLT 执行者 | runbook 全文 | 唯一操作真相 |

**P0 检查项名（冻结，`run_preflight` 与 runbook 共用，逐字）**

`target_identity` / `port_reconcile` / `agent_api` / `route_agents` / `provider_model_input` / `resource`

> **P0 provider 绑定补口（v1.3.0）**：`provider_model_input` 的 `detail` 增 `binding{seed_present, providers_count, provider_hit, agent_model_bound, model_id, probe}` 与 `blocked_code` / `remediation`；**`ok` 仅由 `agent_model_bound` + 输入口决定**，provider 文件 `modelid` 只作 `fallback_used` 标注。`blocked_code ∈ {seed_missing, provider_absent, agent_unbound, probe_failed}`。兼容：六项 check 名与既有 detail 键不变。
>
> **P0 口径补口（v1.2.0，源于 G-D 真实采纳期实测）**
>
> - `agent_api`：`/v1/agents` 必须带 `x-api-key`。key 来源 = 驱动侧 `apiServer.getStatus().config.apiKey`，经 `target["api_key"]` 或 `target["api_server_config"]["apiKey"]` 注入（lib 不读密钥文件）。`401/403` → `blocked_code=agent_api_unauthorized`；key 不可得 → `agent_api_key_missing`（均经 `blocked_reason` 透出，**不与泛 fail 混同**）。
> - `port_reconcile`：`runtime_ports*.json` 投影字段为 `null` 时记 `source_missing=[...]`，**不单独判失配**；改用可得源（另一投影字段 + 驱动侧 `api_server_actual_port` / `main_getstatus_port` + 实际 LISTEN owner）对账。**仅明确冲突**（可得投影/驱动侧与期望不一致，或必需源无 LISTEN owner）判 fail。三源齐时行为不变。

> 说明：三份 `manifests/*.md` 的 P0 `pass_criteria` 已同步本条口径（`source_missing` 容忍 / 仅明确冲突 fail）。
> 说明：`provider_model_input` 一项内须同时断言 `apiKey present`、`model 非空`、`textarea>0 且 send enabled`（B-103 教训：只验 apiKey 会假 PASS）。

---

## 七、失败回退

| 触发 | 回退 |
|---|---|
| manifest 契约不稳（字段/阶段名变更） | 停两叶，先由 G-B lead 发 v1.0.x 新版本；**不得边写边改** |
| runbook 超 300 行 / manifest 不可解析 | WP-1.2 未闭合；回退到「无 runbook 状态」（skill/rules 不启动） |
| lib 契约测试或红先证失败 | WP-1.1 未闭合；回退到「无预制件状态」（探针回退直写） |

---

## 八、三值状态

- **契约本体** = `已闭合`（本文件 v1.2.1）。
- **WP-1.1** / **WP-1.2** = `已闭合`（WP 级 · G-B lead 整合验收，2026-11-20）。
- **WP-1.3** = `已闭合`（WP 级 · lead 验收，2026-11-20；G-B 组与 F41 支线仍未闭合）。
