# f26 WP0 契约 V3 写入报告（s0601 MINOR 1.0.0 → 1.1.0）

> 执行者：Geass（`public/**` 唯一授权写者）
> 授权链：人类 2026-11-01 批#2 裁决「V3 契约签发 = **直接授权、批准**，由 Geass 按 `20261101_模块0_W0_CONTRACT_V3V4V2决策包.md §2.1.1` 落地 A/B/C/D 四文件」→ `.trae/documents/20261101_模块0_S5W1启动与批2裁决.md §二 #1`
> 决策输入：决策包 §2.1.1（逐文件逐字段）/ §2.1.3（三档冻结真值表）/ §2.1.5（迁移与回滚）/ §2.1.6（T1–T9 验收口径）/ §2.1.7（V3-1~V3-10 全 A）
> 点名加载：`G1-geass-contract-forge`（Read 等价加载：`SKILL.md` + `references/契约格式卡.md` + `references/变更适配卡.md`）+ `s0601-adapting-contract-changes`
> 本报告路径：`test_reports/f26/wp0_contract/WRITE_REPORT.md`

---

## 一、完成项（已闭合）

| # | 项 | 结果 |
|---|---|---|
| 1 | 改前快照 | `presnap_sha256.json`（3 份现存文件 sha256 + 字节数；`presets.json` 记「不存在→创建」） |
| 2 | 文件 A `public/config_template/governance_mode_preset.schema.json` | 1.0.0 → **1.1.0**（A1/A2/A3/A4/A5/A6 全落，A7 不动项已核） |
| 3 | 文件 B `public/interface_stub/U7_mode_configurator.pyi` | 1.0.0 → **1.1.0**（B1/B2/B3/B4 全落，B5 不动项已核） |
| 4 | 文件 C `public/schema/CHANGELOG.md` | 追加 MINOR 节（逐项具名变更 / D4=A 原因 / 影响范围 / 迁移指引 / 版本裁量理由 / C2 历史缺陷补记 / 影响面三级分级） |
| 5 | 文件 D `public/config_template/governance_mode_preset.presets.json` | **新增 1.0.0**（三档实例值严格取 §2.1.3 表） |
| 6 | 自校验（38 项：31 GREEN + 7 红先证） | **PASS / 0 FAIL**（`SELFCHECK_RESULT.json`） |
| 7 | 后快照 | `post_sha256.json` |
| 8 | 本报告 | 逐文件 hash/字节、校验输出、回滚步骤、偏差清单 |

### 1.1 逐文件 hash / 字节（改前 → 改后）

| 文件 | 改前字节 | 改前 SHA-256 | 改后字节 | 改后 SHA-256 |
|---|---|---|---|---|
| `public/config_template/governance_mode_preset.schema.json` | 3389 | `F5FDDB6DCBDB33D472A7BAAF1A96128640A06E11BEFA76DE3826EE4F938932C7` | 4190 | `779E60B9077CF69E4A7C81457F2133C0C485F9238303FA6CEFE0DC011DA0C82A` |
| `public/interface_stub/U7_mode_configurator.pyi` | 1608 | `60BE4EF4E331924E886F7EDB7BF01B23F688661109EBCCE39C360F6378B186FC` | 2783 | `AF8D156FE8967CA088D876010A9B6FB209E8B7163A7C94B608249FBBB95211D9` |
| `public/schema/CHANGELOG.md` | 43689 | `3C9555A02111DBCB8C235769A07266DFE619DEF29DB3EDEF3E440F83BD6229AF` | 50602 | `9710920DC33433CFCA9AE9F4212D75E5811F242A552D6490AFAFE03EA6FC40A6` |
| `public/config_template/governance_mode_preset.presets.json` | **不存在** | — | 1576 | `08BA1AB7B7F53518AD80AFCE735452DE632DF75EF844D431D0CC820CF0D7616F` |

> 机器可复算：`python test_reports/f26/wp0_contract/snapshot_tool.py pre|post`（只读计算，不改契约）。

---

## 二、自校验输出（`SELFCHECK_RESULT.json`）

命令：`python test_reports/f26/wp0_contract/validate_v3.py` → `total=38 green=31 red=7 failed=0 verdict=PASS`

### 2.1 判据覆盖

| 判据 | 内容 | 结果 |
|---|---|---|
| A5 | 头部 `@version 1.1.0。` + 三档说明（贤者/指挥/疯狂） | GREEN ×4 |
| A1 | `modes.properties` 含 `指挥档`（`$ref mode_preset`） | GREEN |
| A2 | `active_mode.enum == ["常规档","指挥档","狂奔档"]` | GREEN |
| A3 | `active_mode.default == "常规档"` | GREEN |
| A4 | `self_compaction_exposed`：boolean + `default:false` + 描述含「缺失按 false」与 `load_preset` | GREEN |
| A6 | `modes.required == ["常规档","指挥档","狂奔档"]` | GREEN |
| A7 | `mode_preset.required` 仍 6 字段 / `additionalProperties:false` / `permission_default` 枚举 / `review_court_active` 语义（三档恒 true） | GREEN ×4 |
| T1 | `active_mode` 三值逐一 `jsonschema.validate` 通过 | GREEN ×3 |
| T1/T2 | `active_mode="疯狂"` / `"贤者"` / `"unknown"` → **ValidationError** | RED ×3（红先证成立） |
| T8 | 删除 `modes.指挥档` → **ValidationError** | RED（红先证成立） |
| T8 补充 | 移除 `modes.required` 后同一文档变合法 → 证明必填判据有区分力 | GREEN |
| T3 | `default == 常规档`；反事实「默认=指挥档」→ **AssertionError** | GREEN + RED |
| T7a/T7b | `presets.json ⊂ schema`（整体 validate + `iter_errors == 0`） | GREEN ×2 |
| T7c | 三档实例与 §2.1.3 表**逐字段相等**（ec7_enabled / permission_default / auto_continue / review_court_active / self_compaction_exposed / mode_name）+ 单档过 `mode_preset` | GREEN |
| T7 RED | 篡改 `指挥档.permission_default = "ask"` → 与表比对 **AssertionError** | RED（红先证成立） |
| T9 | `.pyi` `RulesetPreset` 字段集（7）**≡** schema `mode_preset.properties` 键集（7） | GREEN |
| T9 RED | 删第 7 字段 → 集合**不等**（AssertionError） | RED（红先证成立） |
| B1 | `self_compaction_gate(mode_name: str) -> bool`（ast 签名核对） | GREEN |
| T4 | docstring 含三档真值（常规 False / 指挥 True / 狂奔 True）+ `PresetNotFoundError` | GREEN |
| B2 | `U3Strategy` 含 `auto_continue` / `review_court_active` | GREEN |
| B3/B5 | `RulesetPreset` 7 字段 / `load_preset` 签名未变 / 两异常类未变 / `load_preset` docstring 含缺失归一义务 | GREEN ×4 |
| B4 | `load_preset` 示例档名含 `指挥档` | GREEN |
| B | 头部 `@version 1.1.0` | GREEN |

### 2.2 器械自检（观测动作发生性）

- 校验对象为**进程内确定性断言**（非 DOM / 非注入）；自检项 = 脚本实际执行且 `total=38 > 0`、退出码 0（非 pytest 的 5「未收集」）。
- 红先证两跑制：7 条 RED 用例**均命中期望异常**（不是恒真），与 31 条 GREEN 同时成立 ⇒ 判据非恒真。
- 判据期望表**硬编码于脚本**（`EXPECTED`），不读 `presets.json` 自身 ⇒ 与 §2.1.3 独立同源（EC-3）。

---

## 三、决策依据与排除的替代方案（软回滚可追溯）

**决策依据（为什么变更）**：人类 D4=A「指挥档」+ 批#2 直接授权。技术依据 = f26 三档体系（贤者/指挥/疯狂）无契约承载：`active_mode="指挥档"` 会被 enum 拒绝（决策包 B4）；`self_compaction_gate` / `self_compaction_exposed` 缺席使 WP3 门控只能硬编码档名（G3）；`U3Strategy` 缺两字段使 f26-C9「编译产物含二者」永不可机判（G2）；`modes` 无 `required` 使「三内置档」不由契约保证（G5）；无 preset 实例使 C1/T7 只能与实现同源比对（G7）。

**排除的替代方案（决策包 §2.1.7 逐项）**：

| 裁决项 | 采纳 | 排除的替代与否决理由 |
|---|---|---|
| V3-1 命名 | A 契约键 `常规档/指挥档/狂奔档` | B 纯语义键（贤者/指挥/疯狂）→ 须 MAJOR 迁移；C 拒绝 |
| V3-2 默认档 | A 保持 `常规档` | B 默认 `指挥档` → 更激进，出厂状态失保守性 |
| V3-3 门控入接口 | A 入 `.pyi` | B 不入 → 门控留提示词层，C4 降级为未闭合 |
| V3-4 自压缩承载 | A 显式可选字段 + `default:false` | B 派生自 `mode_name` 硬编码 → 与「档位可扩展」违约 |
| V3-5 编译产物 | A 补 `auto_continue`/`review_court_active` | B 不补 → C9 断言对象须改为 preset 字段 |
| V3-6 版本 | A MINOR | B MAJOR → 要求全下游适配（实际零消费者，过度） |
| V3-7 门控签名 | A `(mode_name: str) -> bool` | B `(preset: RulesetPreset)` → 调用方须先构造对象，且须同步改 f26 四锚真值表 |
| V3-8 真值源 | A 新增 `presets.json` | B 不新增 → C1 降级为人工复核弱判据 |
| V3-9 三档必填 | A `modes.required` | B 不加 → 缺档由 `load_preset` 运行时兜底；已知缺口 G5 |
| V3-10 映射落点 | A `modules/模块7` 单点（`DISPLAY_TO_PRESET`） | B 前端 i18n 单点 → 须删模块7 侧；G8 两侧相反，取与 f26 判据调用一致者 |

> 软回滚节点：本报告 + `presnap_sha256.json` 构成「变更前决策节点」的可复原点；事后可据此重开分叉（回 §3 表逐项改选 B/C 分支）。

---

## 四、变更适配登记（`G1 §C 变更适配卡` C-1~C-7）

**C-1 差异摘要**：新增 1 个 enum 值 / 1 个模式键 / 1 个可选属性（+`default:false` 注解）/ 1 条 `required`（收紧）/ 1 个接口方法 / 2 个 `U3Strategy` 字段 / 1 个 `RulesetPreset` 字段 / 1 份实例真值源；签名与异常**零变更**。

**C-2 五类影响面**

| # | 影响面 | 相关项 |
|---|---|---|
| 1 | 替身 | **无**（`public/pre_generated_mock`、`public/global_mock` 均不存在；决策包 B6） |
| 2 | 规则模板 | 无直接项（本变更不触 AGENTS/rules；提示词段 WP3/WP9 属**实现侧**同步） |
| 3 | 模块拆分 | `modules/模块7_档位配置器`（WP1 消费者）/ `modules/模块3`（WP2 策略应用点） |
| 4 | 测试入口 | `test_reports/f26/wp0_contract/`（本批）；后续 `tests/contract/**` U7 契约测试尚未建立（当前 0） |
| 5 | 实现分支 | f26 WP1/WP2/WP3/WP5/WP9（M 车道）；f28 顺延（已由本批签发解除） |

**C-3 三级分级**

- **必须立即阻断**（已解除）：V3 未签发 → f28 顺延 f26 冻结（`s5-finalization/topology.md §15.3`）。本批签发即解除。
- **必须同步更新**：模块7 WP1（消费 `self_compaction_gate` / 第 7 字段 / `U3Strategy` 两字段）；模块3 WP2；cherry 三档 UI WP5（`pages/home/Inputbar/tools/permissionModeTool.tsx` / `components/Popups/agent/AgentModal.tsx` / `config/agent.ts` / i18n）；提示词段 WP3/WP9。
- **可延后复核**：其它 ruleset preset 消费者（**当前 0**）；Mock 重生成（**当前 0 份**）；f24 基线是否纳入 U7 契约测试；`auto_continue` / `review_court_active` 的 U3/核消费方（**当前 0 命中**）。

**C-4 阻断项**：本批无「影响面未厘清」阻断（五类逐项已核）。**下游存在已知风险（显式登记，不静默跳过）**：`auto_continue` / `review_court_active` 在 U3/核侧无消费方 → 若 WP2 刺探确认「自主续跑」无对位实现，属 **S3 缺口**，按 f26 spec §八-3「S5 不补治理逻辑」处理，C3/C9 相应项记 `未闭合`。

**C-5 同步顺序**：契约（本批，已完成）→ 模块7 WP1（先，字段消费方）→ 模块3 WP2（后，策略应用）→ cherry UI WP5 / 提示词 WP3/WP9（并行，不同写面）。

**C-6 回退锚点（现存可复原点位）**：`test_reports/f26/wp0_contract/presnap_sha256.json` + 见 §五回滚步骤。

**C-7 接续清单（本代理域止于登记与提示）**

| 序 | 任务 | 判据 | 回退点 | 归属 |
|---|---|---|---|---|
| 1 | 模块7 WP1 实现 `self_compaction_gate` + `RulesetPreset` 归一 | 三档真值表 + 缺失归一 False | WP1 前基线 | f26（下游） |
| 2 | 模块7 落 `DISPLAY_TO_PRESET` 单点映射（V3-10=A） | i18n 无映射键、渲染层无第二套 | WP1 前基线 | f26（下游） |
| 3 | 模块3 WP2 消费 `U3Strategy` 两字段 | 指挥档编译产物 = `{allow, ec7:true, auto_continue:true, review_court_active:true}` | WP2 前基线 | f26（下游） |
| 4 | f26 支线按 V3-5=A 锁定 C9 断言（P1-3b） | 断言「编译产物含两字段」 | C9 文本两分支句 | f26 支线（**非本代理域**） |

---

## 五、回滚指引

**未发布撤销路径（当前适用——U7 零消费者，决策包 §2.1.5）**：

1. 恢复 A/B 两份文件至改前字节（对照 SHA-256）：
   - `governance_mode_preset.schema.json` → `F5FDDB6D…932C7`（3389 B）
   - `U7_mode_configurator.pyi` → `60BE4EF4…186FC`（1608 B）
   （若仓库有版本库，直接 `git checkout` 该两文件；无版本库则用改前快照/备份还原。）
2. **删除** `public/config_template/governance_mode_preset.presets.json`（新增文件，删除即回到「无真值源」现状）。
3. 在 `public/schema/CHANGELOG.md` **追加**「1.1.0 撤回（未发布）」条目（append-only，**不删**本次 1.1.0 节，原文保真）。
4. **不升 MAJOR**；重跑 `validate_v3.py` 应转为预期失败（证明回滚生效）。

**已发布路径（若 1.1.0 已被任一模块消费后再撤回）**：删除枚举值 / 接口方法属**破坏性** → 按 rules-3 §六 走 **MAJOR + 全下游适配**，不得静默回退（决策包 §2.1.5）。

---

## 六、与决策包的偏差清单（逐项声明）

> 判定口径：**契约语义零偏差**（A1–A7 / B1–B5 / C1–C4 / D1–D3 全部按决策包落地）。以下为**文书层面**的必要补充，均不改变契约语义。

| # | 偏差项 | 事实 | 理由 / 依据 |
|---|---|---|---|
| DV-1 | schema 内 6 处字段/集合描述文案补入第三档 | `modes.description`（两种→三档）、`mode_preset.description`（常规/狂奔→常规/指挥/狂奔）、`mode_name`/`ec7_enabled`/`permission_default`/`auto_continue` 描述增「指挥档」、`review_court_active` 描述「两档」→「三档」 | 决策包 A5 只点名头部说明；但若保留原文，1.1.0 契约将自述「两种内置档位 / 两档均应为 true」而与 `modes.required` 三档相矛盾 → 违反契约格式卡 **A-5 一致性互核**（职责/边界冲突即阻断）。**语义零变化**（`review_court_active` 仍三档恒 true、`mode_preset.required` 仍 6 字段） |
| DV-2 | `self_compaction_exposed` 在 `mode_preset.properties` 中的**位置** | 置于 `review_court_active` 与 `description` 之间 | 决策包未指定位置；放在语义相邻处便于阅读。不影响键集（T9 已验） |
| DV-3 | `.pyi` 头部新增 1.1.0 变更说明注释块（6 行） | 决策包 B 表仅列 B1–B5，未列头部注释 | `@version` 由 1.0.0→1.1.0 属版本化必需（rules-3 §六）；注释逐条对应 B1/B2/B3，便于下游对位。零签名影响 |
| DV-4 | `.pyi` 把「缺失归 False」义务**同时**写入 `RulesetPreset` 类 docstring 与 `load_preset` docstring | 决策包 R2/B3 仅要求 B3 docstring | 强化可发现性：归一义务的执行点就在 `load_preset`，写在其 docstring 更贴近调用侧。**不新增语义** |
| DV-5 | `presets.json` 根部额外携带 `version` + `description` 两键 | 决策包 D1 只给 `{modes:{...}}`；D2 要求 `version:"1.0.0"` | `version` 为 D2 明示要求；根 schema `additionalProperties: true` 允许，`description` 为说明性元数据（记录真值源与映射落点，防双源） |
| DV-6 | `presets.json` 每档补 `description` 字段值 | 决策包 §2.1.3 表未列 `description` 值 | schema `mode_preset.required` **含 `description`**（6 必填之一），不填则 `presets.json` 无法通过自校验（T7a）。取值按档位语义撰写，不含新语义 |
| DV-7 | 未新增 `.trae/documents/` 变更档 | rules-6 要求先写变更档 | 本批次**红线明确禁止** `.trae/**` 写入。既有变更档 = `.trae/documents/20261101_模块0_S5W1启动与批2裁决.md`（主线程 17:30 已落，含批#2 授权与回滚指引）+ 本 `WRITE_REPORT.md` 承接。**需主线程/gov 侧确认此替代可接受** |

---

## 七、三值状态与交接

- **(1) 工程过程**：读决策包 §2.1.1/§2.1.3/§2.1.5/§2.1.6/§2.1.7 + 批#2 裁决档 → 点名加载 `G1-geass-contract-forge`（SKILL + §A + §C 卡）+ `s0601` → 取改前快照 → 写 A → 写 B → 写 D → 追加 C → 自校验（38 项，含红先证）→ 取后快照 → 核写面（`public/` 4 文件 + `test_reports/f26/wp0_contract/**`，未见越界写入）。
- **(2) 交接状态**：
  - **本代理交付（4 文件落地 + 自校验）：`已闭合`**
  - **下游适配（模块7/模块3/cherry/提示词/f26 P1-3b）：`未闭合`**（不属于本代理域，C-7 已登记接续清单）
  - **`auto_continue` / `review_court_active` 运行时生效语义：`当前不可判定`**（U3/核侧零消费方，待 WP2 刺探；若确无对位 = S3 缺口、S5 不补）
- **(3) 最终结果**：`public/` 三改一增全部落地；38 项自校验 PASS（31 GREEN + 7 红先证，0 FAIL）；契约三层格式底线满足（数据 = JSON Schema draft-07 / 接口 = `.pyi` 零实现签名 / 配置 = JSON Schema 含 default 与归一义务）；异常契约显式覆盖（`PresetNotFoundError` / `PresetCompileError`，不止正常路径）；四判据满足（唯一真相源 = `presets.json` 为三档实例唯一机器可读真值源 / 版本化 + CHANGELOG 留痕 / 遵从校验已跑 / 正式流程 = 人类批#2 授权）。

### 7.1 与 Madoka 编译产物核对（诚实边界）

**不适用**：U7 当前零实现、零消费者（决策包 B6），不存在 `preset → U3Strategy` 的编译产物可比对。契约层已声明编译产物字段（`U3Strategy`），其实际产出待 f26 WP1/WP2 实现后由 C9 断言。

**配置契约「默认值自动补齐」**：`self_compaction_exposed` 的 `default: false` 在 JSON Schema 中仅为**注解**（validate 不填值）；补齐义务已显式下压至 `load_preset`（schema 描述 + `.pyi` 双 docstring）。**运行时补齐行为当前不可判定**（无实现）——不得据本报告宣称「自动补齐已验证」。

---

## 八、证据路径索引

| 证据 | 路径 |
|---|---|
| 改前快照 | `test_reports/f26/wp0_contract/presnap_sha256.json` |
| 改后快照 | `test_reports/f26/wp0_contract/post_sha256.json` |
| 自校验机器结果（38 项逐条） | `test_reports/f26/wp0_contract/SELFCHECK_RESULT.json` |
| 自校验脚本（可复跑） | `test_reports/f26/wp0_contract/validate_v3.py` |
| 快照工具（可复算） | `test_reports/f26/wp0_contract/snapshot_tool.py` |
| 本报告 | `test_reports/f26/wp0_contract/WRITE_REPORT.md` |
| 授权留痕 | `.trae/documents/20261101_模块0_S5W1启动与批2裁决.md §二 #1` |
| 决策依据 | `.trae/documents/20261101_模块0_W0_CONTRACT_V3V4V2决策包.md §2.1` |

## 九、写面自检（红线核对）

- 写入文件**仅**：`public/config_template/governance_mode_preset.schema.json`、`public/interface_stub/U7_mode_configurator.pyi`、`public/schema/CHANGELOG.md`、`public/config_template/governance_mode_preset.presets.json` + `test_reports/f26/wp0_contract/**`（5 件）。
- **未写**：`modules/**`、`.trae/**`、`.eureka/**`、`.opencode/**`、`AGENTS.md`、cherry、`opencode/`。
- **未执行**：启 dev、碰共享核 4096 / 桥 8770、live、git 提交、node。
- 观察项（非本代理写入）：`modules/模块0_核适配层/data/b7/status.json` 于 `17:41:28` 刷新——内容为运行中桥进程心跳（`pid:6992, state:"running"`），非本批写入。
