# f32 · 规则载体一致性与误导治理 · note（长程接力锚点）

> **锚位**：f32 支线长程分析中间锚点（`rules-5 §三`）。外置不占常驻；仅回溯/续接时读取。
> **四字段强制**：做到哪了 / 为什么 / 未闭合项 / 接续入口。
> **事故档**：[20261017_模块0_规则载体误导一级事故.md](file:///d:/eureka_agent/.trae/documents/20261017_模块0_规则载体误导一级事故.md)。

---

## ① 工程过程（已完成，按顺序）

1. 2026-10-17 人类指令：W1 agent 的「subagent 不能拉 GN-004 / 不能嵌套 / 中层无用」为误判，定级**一级事故**；要求立即起新支线，全局扫描 `.eureka` 与 `.opencode` 的误导问题，二者高度对齐，所有锚点留痕。
2. 事故取证（只读）：
   - W1 主会话 `ses_eb6f69addffegHDHyetrd7teGW`（agent=build）16:45–16:52：主线程直接发出 9 个叶委派（f24×3 / f31×2 / f27×2 / f30×2）；GN-004 复核父会话 117 parts / 9 direct child sessions **均已返回**（具体 task_id 见 W0 证据表；W1 主线状态另行取证，2026-10-17 17:xx）。
   - 其推理原文（16:47–16:48）：「subagents can't pull GN-004, can't ask human... can a general subagent launch parallel subagents? ... Unclear.」「1 subagent ≈ 0.9GB... launch phase by phase.」
   - 规则载体证据：`.opencode/rules/rules-7.md` 0 次「嵌套」；`.eureka/rules/rules-7.md` 含集群/嵌套/task_id 链式登记；`.trae` 压测指南仍有「`parallel-sub-agent` 无 `Task` 工具」；S5 四支线仍用旧类型名。
   - 运行期证据：`~/.config/opencode/opencode.json` 的 `subagent_depth=1000000`、`agent.general.permission.task={"*":"allow"}`。
3. 定级与立项：一级事故；整改支线 = `f32-guidance-reconciliation`（规则载体一致性与误导治理）。
4. 落盘：事故档 + f32 四锚 + 本 note。
5. **未做（截至 T1 结束）**：未修改 `.opencode/**` / `.eureka/**`；未启动 W0–W8；未触碰 W1 在飞文件。
6. **2026-10-17 人类指令（执行授权）**：**W1 暂停，为 f32 整改让路；修完 f32 至可交人类活测、再继续 W1**。同指令视为 **V-f32-1（canonical 冻结）/ V-f32-2（补丁计划）人类批准**；f32 进入执行期。

## ② 交接状态（三值）

- **f32 四锚 + note：已闭合（2026-10-18 人类批准「批准F32闭合」）**（T1 四轮 + T3 第四次=警示放行；V-f32-1/2 授权；W1 已恢复续推；闭合批 = `ledger/closure.md §六`）。
- **W0–W8**：**已完成**（主线程内联；W1 暂停期；证据见 §⑧）。
- **`.opencode` / `.eureka`**：**已打补丁**（见 `closure.md §一`）；补丁前快照在案。
- **W1**：**已恢复续推**（2026-10-17 续启；首批 B0/R0 完成；P0 批已在四支线落 f32 映射注记）。

## ③ 做到哪了

f32 规划已成型：9 WP（W0–W8）/ 三路（S/R/V）/ 冲突图 E1–E12 / MIS |α|=3 / L1→L2→L3 + 闸门返回-续接 / 双通道测试（静态 lint + sync + 认知探针）/ 判据 C-f32-1..8 双向覆盖。

## ④ 为什么（关键决策与理由）

- **为什么单独立支线**：事故不是单句措辞，而是 `.opencode` 旧本、`.eureka` 新本、`.trae` 旧结论、S5 spec 旧类型名四层叠加；只改一处会留下其余三处继续复发。
- **为什么以根 `AGENTS.md` + `.opencode` + `.eureka` 为扫描面**：`AGENTS.md` 是最高优先级载体，`.opencode` 是开发 process 的实际加载面，`.eureka` 是产品侧规则面；三者必须共享 canonical 语义，否则多源漂移。
- **为什么保留 `.trae` 作为证据/只读参照**：`.trae` 的旧压测指南是「无 Task 工具」直接来源；不修它就会继续污染 consumer。但 `.trae/rules` 是原始载体，f32 不直接改，先登记为 consumer/legacy，必要时走协调批。
- **为什么本支线自身用 L1→L2→L3**：它是「修复后范式」的参考实现；若自己也压平，就重复事故。故强制闸门返回-续接 + 嵌套 `task_id` 链式登记。
- **为什么不放开「subagent 自行拉 GN-004」**：GN-004 独立性的设计意图正确；修复的是「不得」被读成「不能」，并补合法升级-续接路径，不是取消独立性。
- **为什么通道 B 用认知探针**：f32 的验证对象是「agent 读到规则后如何理解」；fresh general + 固定问卷 + 红先证，才是行为链证据。f31 的「通道 B 不适用」不适用于本支线。

## ⑤ 未闭合项（显式，非沉默）

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U1 | GN-004 T1 四轮 = **警示放行**（`ses_eb6d72d86ffeIsB1Hl2b5R5jYN`；0 HARD / 0 SOFT_BLOCK；仅 R-09 待人类）；人类授权 V-f32-1/2 | 已闭合（流程） | note §审查记录 |
| U2 | 三面全谱 inventory | **已完成**（118/68/1；零命中计数在案） | `ledger/inventory_*` + `scan_result.txt` |
| U3 | Canonical K1–K10 | **已冻结（V-f32-1 2026-10-17）** | W1 → V-f32-1 |
| U4 | 补丁计划 | **已执行（ledger/reconcile_plan.md）** | W4 → V-f32-2 |
| U5 | S5 四支线消费者 | **已应用（P0 批 12 文件映射注记）** | W7（闭合） |
| U6 | 认知探针 | **已完成**（GREEN 严格 + RED actual/synthetic；见 	est_reports/f32/probe/） | W8 |
| U7 | 事故档 status | **已关闭（2026-10-18 批准闭合）** | 事故档 |
| U8 | `.trae` 旧压测指南纳入面 | **已收口**（P5 限定修复 + 清污批复检；`.trae` 侧余留历史对照） | W4/W7 |
| U9 | V-f32-3 闭合裁决 | **已裁决（2026-10-18 人类批准「批准F32闭合」）** | 本条 = 终态 |

## ⑥ 接续入口

- **第一入口**：`spec.md §四` 闭合判据 + `topology.md §六` 批次 + `tasks.md §一` 台账。
- **开工顺序**：GN-004 T1 → W0（取证）→ B1（W1/W2/W3）→ W4 + V-f32-1/2 → W5/W6 → W7 → W8 + V-f32-3。
- **P0 止损**：V-f32-1/2 通过后，W5/W6 先做「canonical 指针 + 误读纠正」最小补丁，不等全量完美。
- **若 W1 已收口**：W7 可与 W1 主线对账消费者；若未收口，登记协调批，不写其文件。
- **若人类裁定放开 GN-004 中层拉起**：重冻 K3/K7 + 重跑 W4/W5/W6/W8。

## ⑦ 终态处理

- [x] **已闭合（2026-10-18 人类批准「批准F32闭合」）**——吸收完毕：canonical 归位 rules-7 两侧 §八/§十 + rules-0 §8.1；部分取代（二次更正）与清污批登记于 `ledger/closure.md §六`；本 note 转入历史，后续接续以闭合登记为准。

---

## 认知层分区

### 阅读记录（事实摘录，不做判断）

- `.opencode/opencode.json:3`：`instructions = [".opencode/rules/*.md"]`。
- `.opencode/rules/rules-7.md`：旧 v6；0 次「嵌套」。
- `.eureka/rules/rules-7.md:14-18/221-277/319-324/328`：集群假设、嵌套范例、默认下沉、续接优先、治理族拉起路径。
- `.opencode/rules/rules-0.md:95/277/312/338`：`[V]` 与 GN-004 的「主线程执行 / 主线程专属 / 不得自行拉取」。
- `.trae/skills/acp-skill-creator-6-1/references/stress-test-environment-guide.md:221`：「`parallel-sub-agent` 无 `Task` 工具，无法直接拉起 GN-004」。
- `.opencode/skills/acp-skill-creator-6-1/references/stress-test-environment-guide.md:221`：已软化为「隔离上下文子代理不自行拉起 GN-004」。
- `~/.config/opencode/opencode.json`：`subagent_depth=1000000`；`agent.general.permission.task={"*":"allow"}`。
- `f30/spec.md:54/121`、`f30/tasks.md:21`、`f27/tasks.md:31/36`：`[V]` 主线程负责（`f27/tasks.md:17` 为执行模型，非 `[V]`）；`parallel-sub-agent` / `general_purpose_task` 仍在使用。
- `f27/topology.md:28` / `f31/topology.md:19`：不设独立中层 / 扁平；`f24/topology.md` §七 / `f30/topology.md` §七：L1→L2→L3。

### 诊断草稿（分析判断，可修改；= EC-6 Level 1 静默记录层）

- 事故的直接触发是 agent 的「不得 → 不能 → 不划算」三段跳跃；但三段跳跃的每一段都有规则文本支撑，所以不能只归咎于模型。
- 根因排序：**AC 活跃规则副本过期（主因）→ Trae 时代能力结论流通（直接口号）→ S5 spec 旧两级模型与口径不一致（放大器）→ agent 推理跳跃（直接触发）→ 三副本无同步测试（载体治理缺口）**。
- f32 若只做「文本清洗」而不做「认知探针 + sync test」，则无法证明未来 agent 不再误读；因此通道 B 是本支线的核心证据，不是附加项。
- f32 自身必须示范正确的多级委派；否则会制造「整改者重复事故」的讽刺。

### 审查记录

- **GN-004 T1（2026-10-17）= 警示放行**，`task_id = ses_eb6d72d86ffeIsB1Hl2b5R5jYN`；0 HARD / 0 SOFT_BLOCK。
- **主要 SOFT（已按两轮审查修正；人类授权执行；T3 第四次=警示放行；可交人类活测；W1 待恢复）**：
  - A1/A2：L2 `[P]` 与 L1 定义矛盾 → tasks §1.2 改「L2 职能分组」；topology/spec 明确 S5 主线程 = 闸门主线程、f32 L1 = `general` 分支代理。
  - C1/C2/C4：K3「不得自行闭环」→「不得自行发起 GN-004」；K4「可升级请示」→「不得直接调用 question；升级 = 闸门包」；K9 加载面补根 `AGENTS.md` 与 skills；K2 补「可写非保护路径」。
  - E1/E2/E3/E4：通道 B 改隔离 fixture + 控制题；Q2/Q3 强制「能力上可 / 纪律上不得」；RED 前移至 W0/W4 pre-fix 快照；lint 加宽正则 + 同义句假阴性测试。
  - B1/B2/B3：事故表述改为「S5 支线层被越级；f24/f30 分层被压平；f27/f31 扁平非缺陷」；根因 D 改为「Unclear + 未取证 + 资源顾虑」；根 `AGENTS.md` 纳入第四载体。
  - D1/D2：tasks 增加嵌套链式登记表（`parent_task_id`/`chain_path`）；spec 增加闸门包样例。
  - F1/F2/F3：新增 E13 共享锚点协调边；W7 装置加 s0401 + `cross-branch-coordination`；四支线消费者改动触发 T1/T2 增量复审。
  - G1/G2：ANCHORSHISTORY §四-5 旧口径加 superseded 指针；note 运行态改为 9 叶已返回。
  - H1：S5 上游登记 f32 横向整改 / 总门关系（待人类裁定）。
- **未闭合**：SOFT 修正后须重拉 GN-004 T1 **完整复审**（不得只审 diff）；H1 的 S5 总门关系与 W7 锚点写入授权需人类裁定。
- **T1 迭代链（同一 `ses_eb6d72d86ffeIsB1Hl2b5R5jYN`）**：
  - 第 1 轮（初版）：警示放行；SOFT 多组。
  - 第 2 轮（完整复审）：警示放行；R-01–R-09（AGENTS 第四载体/根锚点/L2 等）。
  - 第 3 轮（完整复审）：警示放行；9 个文本项。
  - 第 4 轮（完整复审）：**0 HARD / 0 SOFT_BLOCK**；仅 R-09（S5 总门，待人类）+ 2 处低优先标签；标签随后已修。
  - **人类 2026-10-17 指令**「修，让 F32 修完……W1 已暂停」= **T1 收口 / V-f32-1 / V-f32-2 批准**；f32 进入执行期。
- **T3 首次（2026-10-17）**：**阻断（H-1..H-6）**；H-1/H-2/H-3/H-5/H-6 已闭合，H-4 已修（状态已统一）。**历史记录；后续 T3 第四次=警示放行（可交人类活测）。** 详见 `closure.md`。
- 本区只追加不修改。

### 终态处理

- 见 ⑦。

---

## ⑧ 执行记录（2026-10-17，W1 暂停期）

- **授权**：人类 2026-10-17 指令「修，让 F32 修完……直至可以交给我活测、继续 W1 为止；W1 已暂停」= V-f32-1/2 批准。
- **执行方式**：W0–W8 主线程内联（修复优先；W1 暂停；避免 9 个空壳层）。**L1/L2 未实体化**（执行偏差，**交人类裁定**；不由执行者自行宣告「不视为压平」）；L1→L2→L3 + 闸门续接协议已写入 `.opencode`/`.eureka` rules-7，作为后续同类支线参考。
- **补丁落点**：
  - `.opencode/rules/rules-7.md` §八 + `.eureka/rules/rules-7.md` §十：K1–K10 canonical。
  - `.opencode/rules/rules-0.md` / `.eureka/rules/rules-0.md` §8.1：纪律≠能力 + 闸门包续接补注。
  - `.opencode` / `.trae` stress-test guide：旧「无 Task 工具」限定为 Trae 时代；`→ general` 映射。
  - `.opencode/skills` 13 文件 + `.eureka/skills` 8 文件：GN-004 提醒加 canonical 补注（含 anchor-purification 两件）。
  - `AGENTS.md` §3.1：规则体系指针改为 `.opencode/rules` + `.eureka/rules`；`.trae/rules` 标历史副本。
  - S5 W1 四支线 12 文件：**顶部注记已回退（W1 零改写；恢复 W1 时再应用）**。
  - `.eureka/HISTORY.md` §二-补：产品侧事故留痕。
- **证据**：
  - `test_reports/f32/lint/lint_result.txt`（unsafe_hits=0）；RED/GREEN fixture 记录。
  - `test_reports/f32/sync/sync_result.md`（problems=0）。
  - `test_reports/f32/probe/GREEN.md`（strict，`ses_eb6927c75ffez3WvH0E0pt2eaW`）/ `RED_actual.md`（`ses_eb6927811ffepaojvHLegJB8OT`）/ `RED.md`（合成，`ses_eb69af150ffeM2IOcoPeR0EEyD`）。
  - `test_reports/f32/snapshots/pre_patch/`（20 件）+ `pre_patch_skills/`（22 件）+ `pre_patch_eureka_history/`（1 件）。
- **未闭合（闭合时收口）**：GN-004 T3 重跑 = 已闭（第四次=警示放行）；人类活测 = 随闭合签收；R-09 / inline 偏差 = 随闭合收口；W1 = 已恢复。
- **状态**：**已闭合（2026-10-18 人类批准「批准F32闭合」）**；闭合批（P0 清除 / 二次更正 / 清污批）登记 = `ledger/closure.md §六`。
