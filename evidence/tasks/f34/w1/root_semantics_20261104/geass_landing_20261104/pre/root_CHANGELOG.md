# 契约版本记录 CHANGELOG

> 契约版本化规则见 rules-3 §六：语义版本号（MAJOR.MINOR.PATCH），变更须在 `public/schema/CHANGELOG.md` 或各契约文件头部 `@version` 标注。冻结后的契约变更必须走 s0601 正式流程（经 GN-004 审查与人类批准）。

## 2026-11-03 —— 移除旧扁平 governance_event_log 1.0.0（统一到家族子目录 1.1.0；人类授权 + Geass 执行）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/governance_event_log.schema.json`（根级扁平，旧） | 1.0.0 → **删除** | **删除**根级扁平旧契约 `public/schema/governance_event_log.schema.json`（sha256 `8492736f…`，2851 B）。唯一权威保留为 `schema/governance_event_log/governance_event_log.schema.json` 1.1.0（sha256 `1b9dfcdf…`，4962 B） | 双源隐患：同一契约两份文件。U1/U2/U3/U4/U5/U5'/U6 与 `tools/ledger_audit.py` 运行时已于 2026-11-03 切到家族子目录 1.1.0；`events.manifest.json` generation=232、`schema_sha=sha256:1b9dfcdf…`、`validate_manifest.ok=true`。人类 2026-11-03 显式授权删除根级扁平 1.0.0 | **删除旧扁平文件**；权威路径不变（家族子目录 1.1.0）；无运行时消费者受影响；证据 = `test_reports/f37/hsg/landing/flat_removal_20261103/` |

## 2026-11-03 —— f37 CH-HSG-1 checkpoint_ref/per_* 写入收敛 + id 严格化（MINOR + 同批迁移，经 s0601，人类批准 + GN-004）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/governance_event_log/governance_event_log.schema.json` | 1.0.0 -> **1.1.0** | ① 新增可选 `ref_kind ∈ {checkpoint, annotation, none}`（**不声明 default**；缺省 = 1.0.0 字面语义）+ 三条条件约束；② **`id` 新增 `format: uuid`（收紧）**；③ `$id` 改 URN `urn:eureka:governance-event-log:1.1.0`。**不改** event_type/source/closure_status 枚举与必填集 | ① U3 把 `per_*` 当 checkpoint_ref（205/940）；② 空 ref 语义不明（1,032 = 995 + 37）；③ 生产 id 存在 32hex（915）/`evt_*`（13），人类裁「严格 uuid + 迁移」 | **MINOR（新增可选字段）+ 同批数据迁移**：928 行 id 迁移（uuid5，sidecar 映射）；**manifest 同窗口重建**；U1/U3/U2 写侧/投影适配；旧行在 `ref_kind` 维度保持合法 |

**数据迁移（同批，已完成）**：`events.jsonl` 10,311 行；928 行 id 改写（32hex 915 + `evt_*` 13）；其余 9,383 行逐字节不变；迁移后严格 uuid 校验 10,311/10,311 通过；`events.manifest.json` generation 203→**204**，`validate_manifest.ok=true`，B7 `_integrity_gate=ok`。证据 = `test_reports/f37/hsg/ch1/{migration/EXECUTION.json,migration/POSTCHECK_EXECUTION.json}`。

**契约测试**：schema 自校验；fixture 4 合法 + 7 非法（精确 pointer）；真账本 10,311/10,311；红先证 2/2（契约）+ 3/3（迁移）+ 2/2（post-check 自检）。证据 = `test_reports/f37/hsg/ch1/submission/{validation.json,red_first.json}`。

**回滚**：schema 回 1.0.0；账本按备份还原或反向映射；**manifest 同步还原/重建**；映射表归档。

## 2026-11-02 —— f37 CH-HSG-2 anchor/v1 + signal + adapter 首发（MINOR，经 s0601，**人类批准 + GN-004**）

> 授权链：人类 2026-11-02 批（CH-HSG-2 落位批准）+ GN-004 审查结论；送审包 = `test_reports/f37/hsg/ch2/submission/**`（manifest / validation / red_first / BOUNDARY / ROLLBACK / ACCEPTANCE）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/anchor/anchor.schema.json` | **1.0.0（新增）** | 文档级 `anchor` 块契约：顶层 `schema/scope/claims`；claim 14 必填字段；6 类 claim_type、9 种生命周期、4 种 provenance、5 种 authority.kind、5 种 subject.kind；`additionalProperties:false`；显式拒绝 notary 派生字段（`basis_key/content_hash/created_at/updated_at/closed_at/anchor_root`）。**结构上与 H-01 draft 等价**（仅 `$id/title/$comment` 不同） | L1 声明层缺公共契约；H-01 只在 `test_reports/**` 草案区，下游无法合法引用（§4.12 单一真相源） | **新增（无存量消费者）**：模块13 `adapters/anchor_v1.py:SCHEMA_REL` 切公共路径（一行）；H-01/H-02 行为不变；H-14 44 篇文档零改动 |
| `schema/anchor/anchor_evidence.schema.json` | **1.0.0（新增）** | 单条证据引用 `{kind, ref, hash}`：6 类 kind、ref ≤1000、hash `^sha256:[0-9a-f]{64}$`；`witness` 为求值期派生、不入盘；空证据只能 unbacked | 证据引用需独立可复用契约（提取器/UI/notary 输入） | 新增；无存量消费者 |
| `schema/anchor/anchor_scope.schema.json` | **1.0.0（新增）** | scope 注册表结构：`scope_string_form`（grammar/canonical_forms/rules/normalization/match_semantics）+ `scopes[]` 12 字段 + H-04 元数据块核心键；**不枚举 scope**（L-02 读注册表，数据仍在 `modules/模块13/core/scopes.yaml`） | L-02 真相源需结构契约；契约层不得复制 14 个 scope 枚举 | 新增；`scopes.yaml` 回放通过（14 scope / 30 可接受名）；H-02/H-08 读 YAML 不变 |
| `schema/anchor/inconsistency.schema.json` | **1.0.0（新增）** | 冲突记录：`claims[] ≥2`、kind 4 值、severity 3 值、status 3 值、resolution 4 值；`resolved ⇒ resolution` 必填、`open/muted ⇒ resolution` 禁止 | 「冲突是一等状态、不静默选边」（spec §4.5）此前无可持久化契约 | 新增；无存量消费者 |
| `schema/anchor/signal.schema.json` | **1.0.0（新增）** | push/pull 双模信封：push 必填 `boundary/at/ok/status/cards/remaining/root`；pull 必填 `view/depth/graph`；**每张 card 无条件必填 `meaning+action`**（I9）；`root` 强制 sha256；`graph` 计数钉死、节点/边允许附加 | H-09 push/pull 已成事实接口，但只有样本 JSON 无契约 | 新增；h09 push/pull 样本回放通过；模块6/UI 可直引 |
| `schema/anchor/anchor_adapter.interface.json` | **1.0.0（新增）** | 适配器声明：`layer ∈ L0..L3`、`determinism`、`claim_type_allowed[]`、`can_affect_closure`、`predicate_checks[]`；**L2/L3 & heuristic/llm ⇒ can_affect_closure=false** | spec §5.3「L2/L3 只提案」此前仅文档/代码分支，无契约约束 | 新增；无存量消费者 |

**契约测试**：6 schema 自校验 6/6；fixture 合法 12/12 通过、非法 12/12 精确 pointer 拒绝；真实产物回放 3/3（h09 push、h09 pull、live scopes.yaml）；H-01 草案结构等价；反事实红先证 3/3。证据 = `test_reports/f37/hsg/ch2/submission/{validation.json,red_first.json,manifest.json}`。

**未做**：未改 `host_protocol` / `ide_panel/**` / `subagent/**`；未提升 `hsg-ui-snapshot/v1`；未引入跨文件 `$ref`。

**回滚**：删除 6 文件并撤销本条即可（全新增、零消费者）；详见送审包 `ROLLBACK.md`。

## 2026-11-01 —— f26 三档档位扩展（MINOR，经 s0601，**人类批#2 直接授权、批准**）

> 授权链：人类 2026-11-01 批#2 裁决「V3 契约签发 = **直接授权、批准**，由 Geass 按 `20261101_模块0_W0_CONTRACT_V3V4V2决策包.md §2.1.1` 落地 A/B/C/D 四文件」（留痕 = `.trae/documents/20261101_模块0_S5W1启动与批2裁决.md §二 #1`）；决策包 §2.1.7 `V3-1 ~ V3-10` 全部 A 批准。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_mode_preset.schema.json` | 1.0.0 → **1.1.0** | **逐项具名变更**：① `modes.properties` 新增 `"指挥档": {"$ref": "#/definitions/mode_preset"}`；② `defaults.active_mode.enum` `["常规档","狂奔档"]` → **`["常规档","指挥档","狂奔档"]`**（`default` 保持 `"常规档"` 不变）；③ `mode_preset.properties` 新增可选属性 **`self_compaction_exposed`**（boolean，`default: false`，描述写明「缺失按 false，`load_preset` 须归一」——JSON Schema 的 `default` 仅注解、validate 不填值）；④ **`modes.required = ["常规档","指挥档","狂奔档"]`（收紧校验）**；⑤ 头部 `@version` 1.0.0 → **1.1.0** + 三档说明一句（贤者=常规档 / 指挥=指挥档 / 疯狂=狂奔档）。**不动**：`mode_preset.required`（仍 6 字段）、`mode_preset.additionalProperties: false`、`permission_default` 枚举（allow/ask/deny）、`review_court_active` 语义（三档恒 true） | 人类 D4=A「指挥档」裁决；f26 三档体系（贤者/指挥/疯狂）须由契约承载——否则 `active_mode="指挥档"` 被 enum 拒绝、WP3 自压缩门控无契约承载、f26-C1/C4/C9 不可机判（决策包 §2.1.1 A1–A7 / §2.1.2 G1–G11） | **MINOR（新增可选字段 + 新增接口方法）→ 通知依赖模块，不阻断**：U7 零实现 / 零消费者 / 零 Mock / 零测试（决策包 B6 取证），本批无存量适配。**含一处收紧**：④ `modes.required` 使旧两档配置不再合法——**版本裁量理由**：`modes.required` 属收紧校验（rules-3 §六 语义偏 MAJOR），因**零存量消费者**且模板与真值源同批更新，按 **MINOR** 处理并在此显式声明。**迁移指引**：配置实例须补齐 `指挥档` 块（值见 `config_template/governance_mode_preset.presets.json`）。改前 SHA-256 = `F5FDDB6DCBDB33D472A7BAAF1A96128640A06E11BEFA76DE3826EE4F938932C7`（3389 B） |
| `interface_stub/U7_mode_configurator.pyi` | 1.0.0 → **1.1.0** | **逐项具名变更**：① 新增 `def self_compaction_gate(mode_name: str) -> bool:`（docstring：常规档 False / 指挥档 True / 狂奔档 True；未定义档抛 `PresetNotFoundError`）；② `U3Strategy` 新增 `auto_continue: bool` 与 `review_court_active: bool`；③ `RulesetPreset` 新增第 7 字段 `self_compaction_exposed: bool`（docstring 写明配置缺失该键时 `load_preset` 归一为 `False`；与 schema `mode_preset.properties` 7 键对齐）；④ `load_preset` 示例档名补 `"指挥档"`。**不动**：`load_preset` / `compile_to_u3_strategy` 签名、`PresetNotFoundError` / `PresetCompileError`、`RulesetPreset` 原 6 字段 | 同上（D4=A）；`.pyi` 头部已声明与 schema `mode_preset` 对齐，schema 增属性而类型不增会形成契约内自相矛盾（决策包 G6），且 WP3 门控与 C9 编译产物断言需要接口承载（G2/G3） | **MINOR（新增接口方法 + 新增字段）→ 通知依赖模块，不阻断**：U7 零消费者（B6）。**注**：`auto_continue` / `review_court_active` 当前在 U3/核侧**无消费方**（取证 0 命中），仅契约声明；若 WP2 刺探确认无对位实现 → 属 S3 缺口、S5 不补，C3/C9 相应项记 `未闭合`。改前 SHA-256 = `60BE4EF4E331924E886F7EDB7BF01B23F688661109EBCCE39C360F6378B186FC`（1608 B） |
| `config_template/governance_mode_preset.presets.json` | **1.0.0（新增）** | 三档内置实例真值源（`{version:"1.0.0", modes:{常规档,指挥档,狂奔档}, defaults:{active_mode:"常规档"}}`），字段值严格取决策包 §2.1.3 冻结表：常规档 `{ec7_enabled:true, permission_default:"ask", auto_continue:false, review_court_active:true, self_compaction_exposed:false}` / 指挥档 `{true, "allow", true, true, true}` / 狂奔档 `{false, "allow", true, true, true}`。由同目录 schema 1.1.0 自校验（`presets.json ⊂ schema`，jsonschema.validate 通过） | 现状 `public/config_template/` 只有 schema、无任何 preset 实例（决策包 B12）→「三档字段值正确」（f26-C1 / 验收 T7）只能与实现同源比对，EC-3 独立性不足；本文件使期望值成为独立可取用的冻结件（V3-8=A） | **新增孤立文件（无既有消费方）**：f26-C1 由此可机判（与 §2.1.3 表逐字段比对）；回滚 = 删除本文件即回到「无真值源」现状，A/B/C 不受影响 |

**变更适配登记（C-2 五类影响面 / C-3 三级分级，供下游同步使用）**

- **必须立即阻断**：V3 未签发时 f28 顺延 f26 冻结（`s5-finalization/topology.md §15.3`）——本批签发即解除。
- **必须同步更新**：`modules/模块7_档位配置器`（WP1，消费 `self_compaction_gate` / `RulesetPreset` 第 7 字段 / `U3Strategy` 两字段）；`modules/模块3` 档位策略应用点（WP2）；cherry 三档 UI（WP5：`pages/home/Inputbar/tools/permissionModeTool.tsx`、`components/Popups/agent/AgentModal.tsx`、`config/agent.ts`、i18n）；提示词段（WP3 / WP9）。
- **可延后复核**：ruleset preset 其它消费者（**当前 0 个**）；Mock 重生成（**当前 0 份**）；f24 基线是否纳入 U7 契约测试；`auto_continue` / `review_court_active` 的 U3/核消费方（**当前 0 命中**）。
- **映射落点**（V3-10=A）：`契约键 ↔ UI 语义名` 唯一映射表落 `modules/模块7_档位配置器`（`DISPLAY_TO_PRESET`）；i18n 只存显示文案；渲染层不得第二套。

**历史缺陷补记（C2）**：`interface_stub/U7_mode_configurator.pyi` 的 **2026-08-05 GN-004 T3 字段对齐**（本文件下方 `## 2026-08-05 —— GN-004 T3 审查修正（PATCH）` 段）**实际未升版**——该文件因此存在**两条均为 1.0.0** 的记录（字段对齐段 + 初始版本段）。本次三档扩展顺带升版至 **1.1.0** 并在此注明；**不追改旧条目**（原文保真）。

**配套落盘**：改前快照（三份现存文件 sha256 + 字节数，`presets.json` 记「不存在→创建」）= `test_reports/f26/wp0_contract/presnap_sha256.json`；改后快照 = `test_reports/f26/wp0_contract/post_sha256.json`；自校验输出与逐文件 hash/回滚步骤/偏差清单 = `test_reports/f26/wp0_contract/WRITE_REPORT.md`。改前 `CHANGELOG.md` SHA-256 = `3C9555A02111DBCB8C235769A07266DFE619DEF29DB3EDEF3E440F83BD6229AF`（43689 B）。

## 2026-10-06 —— F21 B1 多终端 invocation_id 补口（MINOR，经 s0601，**人类已显式授权**「契约授权」）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/types.schema.json` | 1.0.0 → **1.1.0** | **新增可选属性 `invocation_id`（string, minLength 1，纯新增向后兼容）**：`TerminalStreamEventStart` / `TerminalStreamEventDelta` / `TerminalStreamEventEnd` 三态帧各带——语义 = bash 工具调用标识（=桥接 callID，一次 tool call 唯一；缺省=旧帧/异常路径）；`$comment` @version 同步；TerminalStreamEvent 顶层 description 补 1.1.0 注记。**frames.schema.json / ipc.schema.json 零变更**（前者经 $ref 承接 TerminalStreamEvent 三态定义，无副本字段） | F21 B1 多终端「标签页」方案实施（人类 2026-10-06 终裁：契约授权 ✓ / B1 会话分组+调用级 tab ✓ / 否决分屏）。既有聚合粒度 (session_id, command) 下同会话重跑同命令（反复 `npm test` 是常态）两次调用折叠为一块——不满足「每次 bash 调用一个独立终端实例」硬要求；callID 已于 cherry 聚合器 `traceAggregator.ts:166` 提取（bashCommands 记忆用）但 `emitTerminal` 最后一跳丢弃 | **MINOR（新增可选字段）→ 通知依赖模块，不阻断**：本轮同步 = 模块8 `src/types.ts` 投影 + `dist/` 重建（cherry 主进程/preload 经 `@ide-panel/governance` 消费）+ cherry `traceAggregator.ts` emitTerminal 三态透传 + 契约测试 `idePanelContract.test.ts` 正例 +3/负例 +2（61→66 项）+ 聚合器测试透传用例。**向后兼容确认**：旧 1.0.0 帧（无该键）依旧合法（optional）；旧端点不产该键零影响；附加约束 `additionalProperties:false` 下新字段为显式白名单项。改前 SHA256：`types.schema.json=50DE2198F1D2D4862440E1A56C1CE53A798405B3D51412CE5BC1D784F4B856C7`（全量改前快照 = `test_reports/f21/b1/presnap_sha256.json`）。留痕 = `.trae/documents/20261006_模块8_多终端标签页与invocation契约.md` |

## 2026-09-29 —— f13 T9-K/E22 裁决路由字段 advisory（MINOR，经 s0601，**人类 D12 卡面 + T9 预授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 2.0.0 → **2.1.0** | **新增**：`submission_type` 枚举追加第四值 `advisory`（咨询型）；新增可选属性 `advisory`（advisory_payload：`bind_agent` enum [Geass/Homura/GN-004] 单值——缺省=悬空仅裁决留痕并回传主线程；提供=绑定，人类批准后直拉该治理族）；新增可选属性 `skip_human_review`（boolean 缺省 false，免裁决通路标志：统一经 Madoka 校验/留痕/路由但跳过人类裁决）；`allOf` 新增硬约束（contract 型携带 skip_human_review=true → `then:false` 信封层拒绝——Geass 必经裁决）；@version 描述同步 | 人类 D12 设计决策卡（2026-09-28 四轮裁决逐项定案，卡面全文 = `ledger/33` §九.2）：裁决载体被契约强制二分（contract/anchor/GN-004 全部「批准→直调」），缺「非治理族通用裁决态」载体——核心是人机协同与意图对齐：裁决为准确率、直拉为效率、不处处设绊；授权链 = D12 卡面 + 人类 2026-09-28 预授权「T9已批准…直至T9完全闭合…无需额外请示」+ 2026-09-29 E22 启动呈递被跳过按预授权继续 | **MINOR（新增枚举值+可选字段）→ 通知依赖模块，不阻断**：既有 contract/anchor/GN-004 信封（不带新字段）校验行为不变（add-only）；本批同步 = 模块3 `madoka_orchestrator.py`（advisory 路由 record/dispatch 分支 + `is_human_review_required` + bind_agent 超集透传）+ `submission_store.py`（record_finalized 终态事件，仅 advisory 合法）+ 模块0 `u0_governance_consumer.py`（record 留痕回传 + 免裁决通路入口）；渲染层裁决中心三类呈现（advisory 悬空/绑定/普通）。**零影响确认**：模块6 U6 网关（advisory 仍经 source=governance_submission 分形，接口面零变化）/ 模块5 U5（detect_trigger 只认 GN-004）/ pre_generated_mock、global_mock、AGENTS.md（零引用）。**可延后（MINOR 通知）**：仓外工具层 `~/.config/opencode/tool/governance_submit.ts` zod enum 适配（旧工具提交 advisory 会被工具侧拒，主进程端点/直调不受影响）。改前 MD5：`schema=15B6E094524707AB57FF365C8887F6C2` / `pyi=D3F6027626C32E52F0BFF8C9583AD061`（快照 = `.trae/documents/f13-infra-sweep/evidence/T9K/public_snapshot/`）。留痕 = `.trae/documents/20260929_模块0_E22裁决路由字段.md` |
| `interface_stub/U6_human_signal_gateway.pyi` | 2.0.0 → **2.1.0** | 头部注释登记（接口面零变化）：advisory 上交仍经 question_card source=governance_submission 分形投递（submission_id 非空）；SubmissionQuestion 超集字段（submission_type/bind_agent）按 2.0.0 超集语义透传 | 同上（D12 E22）：submission_type 权威载体在 governance_submission.schema.json，pyi 仅登记路由侧语义，防止下游误读「U6 source 需第三分形」 | **MINOR（注释登记，签名/类型/异常零变更）→ 记录即可**：模块6 `u6_human_signal_gateway.py` 零改动（`_validate_question` 宽容超集字段）；渲染层 u6Signal/u6Decision 零改动 |

## 2026-09-21 —— f9 黑盒支线 snapshot 新增活动直方图节（MINOR，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/snapshot.schema.json` | 1.1.0 → **1.2.0** | **新增可选节 `activityHistogram`（纯新增向后兼容）**：`bucketMs`（桶宽，面板刻度 10s）+ `buckets`（≤30 桶，每桶 `{startMs, total, bySource}`；bySource 键词表 = kernel/watcher/governance/gate/session）；`meta.schemaVersion` const 1.1.0→1.2.0；`$comment` @version 同步。**其余各区零变更；activityHistogram 不入 required（旧帧缺失合法，渲染层如实回落）** | blackbox 修正调优轮实测问题③（人类 2026-09-21 首轮裁决批准「独立直方图+契约 MINOR」）：TIMELINE 原从 eventTail 末 200 行反推直方图——事件 >20/s 时 200 行全落 ~5s → **恒一根柱**；稀疏时多数在 5min 窗外 → 全空。结构性错配 = 拿被驱逐的行缓冲当时间直方图输入。根治 = orchestrator 维护独立滚动直方图（按底层发生数计数：每 delta/每 watcher 帧/每行事件各 +1），与缓冲驱逐彻底解耦 | **MINOR（新增可选字段）→ 通知依赖模块，不阻断**：模块10 collector/types.ts 投影 + orchestrator 直方图累积与快照携带 + panelModel projectTimeline 改读直方图（旧帧回落保留）+ BlackboxPanel tooltip 分源（本轮同步）；契约测试版本钉与 activityHistogram 正负例跟随。改前 SHA256：`snapshot.schema.json=B414D7C16B8E8DC3B70107C330A3E251FA40607DB3B7AD838AA33FFB7A4DDDC0`。留痕 = `.trae/documents/20260921_模块10_事件流与面板四区归因分析.md` |

## 2026-09-20 —— f9 黑盒支线 snapshot sessionRing 活跃分层有界化（MINOR，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/snapshot.schema.json` | 1.0.0 → **1.1.0** | `sessionRing` **新增三个可选整数字段（纯新增向后兼容）**：`totalCount`（全量会话总数）/ `activeCount`（A 层在跑全量计数，面板「N 运行」改由它承载）/ `omittedCount`（窗口截断未入帧数，>0 时面板须显式「显示 X/共 Y」）；`sessions` 字段描述修订：全量 → **活跃分层有界视图**（A 在跑全带上界 64+溢出计数 / B 余温 ≤16（5min 窗）/ C 沉睡按最近活动倒序补足总窗 30）；`meta.schemaVersion` const 1.0.0→1.1.0；`$comment` @version 同步。**其余区（processBus/chainLine/moduleMatrix/governance/eventTail/selfState）与 sessions 条目结构零变更** | T8 实机窗口发现设计跑偏信号「持续超 8KB 帧预算」：取证（一次性分区插桩，同 frameBytes 口径）实锤 = **sessionRing 无界增长**——176 条历史会话吃 23,245B 占帧 90.5%（total 25,693B ≈ 预算 3.1 倍，事件窗裁空仍超）。根因 = 实现语义（全量罗列）偏离设计原意（「正在活跃的会话处于什么状态」）；随使用增长任何固定预算必被击穿。人类 2026-09-20 裁决：8KB 哨兵不动，修内容无界——活跃过滤+有界+少量 idle，计数=全量真相、行=窗口视图（面向未来大规模多 agent 并行） | **MINOR（新增可选字段）→ 通知依赖模块，不阻断**：模块10 shared 投影类型 + orchestrator buildSessionRing 分层有界实现 + panelModel/BlackboxPanel 计数改源与「X/共 Y」呈现（本轮同步）；cherry `services/blackbox/` listGateSessions 投影补 `updated_at`（add-only）+ 预算裁剪序列扩至 sessionRing（结构性保险）；契约测试 `tests/contract/blackbox/test_blackbox_contract.py` 版本钉与 R2 用例跟随（钉死强度不变）。改前 SHA256：`snapshot.schema.json=7DEFD940…67B452` / `CHANGELOG.md=01D82D32…B8FADF`。留痕 = `.trae/documents/20260920_模块10_黑盒快照帧超预算归因.md` |

## 2026-09-18 —— f9 黑盒支线 ipc 追加面板可见性通道（MINOR，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/ipc.schema.json` | 1.0.0 → **1.1.0** | **新增 invoke handler `blackbox:panelVisibility`**（纯新增向后兼容）：channel 枚举 2→3；request 新增 `open`（boolean，面板开/关上报）；response 新增 `applied`（boolean）；$comment @version 同步。**既有 2 handler（getSnapshot/exportDiagnostics）+ 4 推送通道 + 4 错误码零变更** | P0 冻结漏项（T4 设计核查发现）：融合稿 §九 节拍层级③要求「面板收起→面板专属探针停采」，这要求主进程知晓面板开/关；而渲染层订阅推送是渲染层本地动作，主进程不可见，P0 契约未留上报通道。人类 2026-09-18 裁决批准 MINOR 修订（选项 A） | **MINOR（新增接口方法）→ 通知依赖模块，不阻断**：T4 cherry 运行时（services/blackbox/）落地 handler 与 tier③ 采样闸门；T6 面板挂载/卸载时调用；契约测试 R4 通道枚举钉断言跟随（钉死强度不变）。留痕 = `.trae/documents/20260918_模块10_cherry主进程探针层.md` |

## 2026-09-18 —— f9 黑盒支线 probes N6 取数 API 等效替代（PATCH，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/probes.schema.json` | 1.0.0 → **1.0.1** | `version` const 1.0.0→1.0.1；`$comment` @version 标注 PATCH 事由与授权留痕。**结构/判定规则/阈值/枚举零变更** | 融合稿 §十二 #11 核实落地（T4 第一件事，Electron 41.2.1 实测）：N6 原定取数 API `getProcessMemoryInfo`（app/webContents 两级）已被 Electron 移除（实测均 `undefined`）；人类 2026-09-18 裁决「等效替代 + 契约 PATCH」（选项 A） | **PATCH（字段描述修正）→ 记录即可**：模块10 `src/shared/probesRegistry.ts` 投影同步（REGISTRY_VERSION 1.0.1 + N6 target 文本）；契约测试钉层两处版本断言跟随（钉死强度不变）；T4 cherry 探针层按新口径实现 |
| `schema/blackbox/probes.registry.json` | 1.0.0 → **1.0.1** | N6 `target` 描述文本：`webContents + getProcessMemoryInfo + render-process-gone` → `webContents.isDestroyed/isLoading + render-process-gone + getOSProcessId→app.getAppMetrics pid 对账内存读数`（替代链已实测：getAppMetrics 出 Tab 进程内存三键、getOSProcessId 对账成功 workingSetSize=70020KB）；`version` → 1.0.1。**其余 8 探针条目/链段/阈值/判定映射/呈现契约零变更** | 同上（#11） | 同上 |

配套落盘：变更文档 `.trae/documents/20260918_模块10_cherry主进程探针层.md`（含 #11 实测证据表与改前 SHA256 基线）；契约测试 `tests/contract/blackbox/test_blackbox_contract.py` 版本钉断言随 PATCH 跟随（1.0.0→1.0.1，钉死强度不变）。

## 2026-09-18 —— f9 黑盒支线 P0 契约首冻（新增 4 份，经 s0201，人类 P0 [V] 四项裁决前置）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/probes.schema.json` | **1.0.0（新增）** | 探针清单契约：9 探针 id 枚举（N1–N7 补口/新增 + KRL-HEALTH/WCH-HEARTBEAT 既有真相源显式声明）；Probe 九必填字段（id/target/kind/timeoutMs/enabledWhen/phase/chainSegment/verdictRules/cadenceTier）；chainSegments 钉死生命链 5 段成员/次序/探针来源/入链判据（J1/J3）；三阈值冻结（T_min=1200ms / T_idle=10000ms / T_path_ok=1500ms）+ calibration 标定依据三键；verdictRuleSet 冻结六条判定映射（tcp_refused→FAILED 等）且映射对由 rules 数组级 allOf/contains 机械化钉死（GN-004 O-3 补强）；**实例层钉死（O2-B，人类裁决 P0 补强）**：probes 九条端点/超时/phase/链位/节拍层级逐字段 const + chainSegments positional items 按位钉死空间序；structuralWhitelist 三类白名单 + 约束；presentation（compress 值域 + absent 呈现 + chainLine 两态）；multiInstance 一句话定义 | f9 黑盒支线 P0 契约冻结（spec `.trae/specs/f9-blackbox/` 人类 2026-09-18 批准启动）；人类 P0 [V] 裁决：#4 ABSENT 呈现（实心点+「不适用」，融合稿 §2.1 已修订）/ #5 判定规则契约化采纳 / #9 隐私口径（路径留末段、提示词不出、导出脱敏进度反馈）/ #17 多实例语义（主窗口为准、多实例取最近活跃+tooltip 标注）；#15 白名单收紧落盘；O2-B 实例层钉死（人类裁决，否决"由 T3 承接"默认路径）。留痕 = spec §八之一 | **新增契约目录（无既有消费方破坏）**：首批消费方 = P1 桥接补口（N1–N4 端点契约字段）/ P2 模块10 shared/ 投影 / P3 cherry 主进程探针层；任何新增探针须先在本契约声明判定口径 |
| `schema/blackbox/probes.registry.json` | **1.0.0（新增）** | 探针注册表权威实例：9 探针完整条目（N1↔`/healthz`↔300ms↔链位3 等逐探针绑定）+ 链段次序实例（APP→KRL→BRG→RND→WCH 按位钉死）+ 三阈值与标定依据 + 六条判定映射 + presentation/白名单/多实例定义——T3 模块10 shared/ 投影的唯一数据源 | 同上（O2-B 裁决的实体承载：空间序与逐探针绑定在契约层机械化，不再仅文档层冻结） | 同上 |
| `schema/blackbox/snapshot.schema.json` | **1.0.0（新增）** | 真相快照契约：meta（含 dist md5 指纹对）/ processBus 固定 6 行（五态 + asOf + enabledWhen）/ chainLine（PULSE AGE + 两态 + 阈值快照）/ sessionRing（7 态 + 归属）/ moduleMatrix（11 格五态 + 自报制时间戳 + null+reason 降级）/ governance（待裁决计数 + 摘要隐私口径）/ eventTail（seq 游标 + channelAlive + 2000 行有界）/ selfState（OFFLINE 徽记依据） | 同上（面板五区与导出的数据真相源；每值带 asOf 时刻自证） | 同上 |
| `schema/blackbox/frames.schema.json` | **1.0.0（新增）** | main→renderer 三推送帧：snapshot（电平，变化才推，面板专属）/ pulse（不可见节拍，恒 500ms，不驱动画）/ chain（链层帧，5 节点态 + 链线形态，订阅常驻）；SnapshotFrame 跨文件 $ref 投影 snapshot.schema.json | 同上（节拍三层级 §九 的契约承载） | 同上 |
| `schema/blackbox/ipc.schema.json` | **1.0.0（新增）** | blackbox: 命名空间：invoke handler 2（getSnapshot / exportDiagnostics，含 redaction 脱敏声明双 const）+ 推送通道 4（snapshot/pulse/chain + export-progress 导出脱敏进度 sanitizing→sanitized→exported，一次性事件驱动）+ 错误码全集 4（BLACKBOX_INVALID_PAYLOAD/PROBE_UNREACHABLE/EXPORT_FAILED/UNKNOWN_CHANNEL）；沿用 ide_panel 先例无 .pyi | 同上（#9/#19 裁决的 IPC 承载） | 同上 |

配套落盘：契约测试 `tests/contract/blackbox/test_blackbox_contract.py`（pytest + jsonschema，**49 用例** = R1 probes 结构 8 + R1 映射钉死 9 + R1 实例钉死 11 + R2 snapshot 正负例 9 + R3 frames 5 + R4 ipc 4 + R5 跨契约一致 3，2026-09-18 实跑 **49/49** 全绿；rubric 五条 R1–R5 见测试文件头注释；先红 11 例（$id 带子目录前缀致 $ref 错位）→ 修正后转绿；GN-004 P0 第 1 轮阻断项 B-2/O-3 修正新增 9 用例、人类 O2-B 裁决实例层钉死新增 9 用例、GN-004 第 3 轮 O3-C 补齐 N2–N4 enabledWhen 与 N3/N4 T_idle 钉死新增 2 用例——计数三次更正 29→38→47→49）；变更文档 `.trae/documents/20260918_模块10_f9黑盒契约冻结.md`；`工程目录拓扑.md` v4 + 治理区隔第三域登记同步。

## 2026-09-11 —— F7 支线 协议补口（MINOR，经 s0601，**人类已授权** + GN-004 审查前置）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/host_protocol.schema.json` | 1.0.0 → **1.1.0** | **新增 2 条主→子消息 + 3 个定义（纯新增向后兼容）**：`seed-fingerprint`（载荷 `{path}`，面板打开文件 readFile 首载 → 宿主建指纹基线并纳入复验兴趣集）、`expect-write`（载荷 `{path}`，面板自身写盘 saveFile 前登记预期写 → 窗口内该路径首个 fs-event 被吸收，防自身重建回环）；新增定义 `FilePath` / `SeedFingerprintPayload` / `ExpectWritePayload`；方向约定 14 型 → **16 型**（主→子 6 → 8，子→主 8 不变）；`$comment` @version 与冻结态描述对齐（1.0.0 V0.5 冻结 2026-09-11）；错误码枚举（3）/既有 14 型/字段/既有三 schema **零变更**。两条新消息的 `ack(ok=true)` 语义 = 登记已受理（best-effort，非「已生效」） | F7 支线 Q2 裁决（协议升格 `public/schema`）时 V0.5 冻结的 14 型**遗漏**了 v1 设计原本列入的 `seed`/`expectWrite` 两条内部协议消息（v1 §81/§99）；缺口导致跨进程形态下 `FileViewGuard.seedFingerprint`（readFile 建基线唯一入口）与 `InterestRevalidator` 兴趣集（= 面板打开文件路径集）无通道可达 → 面板打开文件被外部改动不出帧、α 复验地板空转，违反 spec「watcher 四职责零收窄 R1-R4」。人类 2026-09-11 授权「补契约再开工」 | **MINOR（新增消息类型 + 新增定义）→ 通知依赖方，不阻断**：模块9 `src/shared/protocol.ts` 投影 + `src/host/hostRuntime.ts` 承接（本轮同步）；cherry 侧发送方（`seed-fingerprint`/`expect-write` 发送）与 `pipelineOps` 真实实现（guard + InterestRevalidator 装配）= **G-5**；旧 1.0.0 对端收新消息 → `IDE_PANEL_HOST_UNKNOWN_TYPE` 显式拒绝 + 降级 InProcessHost（无静默漂移） |

配套落盘：契约测试 `tests/contract/ide_panel/test_host_protocol_contract.py`（rubric R1/R5 扩面至 16 型 + 版本 1.1.0）+ 模块9 `src/shared/__tests__/protocol.contract.test.ts`（16 型逐字对账 + 编解码回环 + 非法双拒绝）；变更文档 `.trae/documents/20260911_模块0_F7协议补口.md`。

## 2026-09-11 —— F7 支线 G-0 host_protocol 契约草案登记（新增，走 s0601 流程，**草案态——待 GN-004 审查 + 人类 V0.5 批准后方冻结**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/host_protocol.schema.json` | **1.0.0（新增，草案态）** | ide_panel 族新增 host_protocol.schema.json（**MINOR，纯新增向后兼容，自 1.0.0 起冻结**——冻结生效以 V0.5 双重闸门通过为准）；**既有 schema 零变更**。内容：F7 主↔监视宿主进程（模块9 host，utilityProcess）MessagePort 协议 14 消息双向面——主→子 6（watch-roots/unwatch-roots/config/heartbeat-ack/recover-request/shutdown）+ 子→主 8（frame-batch/heartbeat/seq-gap/fingerprint-mirror/fault-report/engine-self-check/recover-report/ack）；统一信封 {version,type,id,payload}；frame-batch 内帧 $ref 投影既有 frames.schema.json FsEventFrame（零复制零改形）；错误码全集 3（IDE_PANEL_HOST_INVALID_PAYLOAD/UNKNOWN_TYPE/VERSION_INCOMPATIBLE，ide_panel 族命名风格）；崩溃签名 3221226505 字段（fault-report.exitCode，crash-signature 条件必填）；config 7 字段全带契约默认值（backend 钉死 parcel-windows / ignoreMode cpp-glob / 8 条 ignoreGlobs / 窗口常量默认值与 clocks.ts 标定对齐） | F7 支线（watcher 极致优化）Q2 人类裁决（2026-09-06，融合定稿 v3 §〇-3）：主↔子进程协议走 s0601 入 public/schema（修订 v1/v2「公共契约零变更」承诺为「新增一份 MINOR 契约，既有零变更维持」）；模块9 protocol.ts 将为本契约的 zod+TS 投影 | **新增契约（无既有消费方破坏）**：既有 FsEventFrame/ide_panel 三 schema 零变更维持；模块9 shared/protocol.ts（G-0 后续）+ cherry watcher/client/（G-2 起）为首批消费方，双端对账契约测试钉死一致性 |

配套落盘：契约测试 `tests/contract/ide_panel/test_host_protocol_contract.py`（pytest + jsonschema 4.25.1，51 用例 = 正例 24 + 负例 23 + 默认值填充 2 + 签名面 2，2026-09-11 实跑 51/51 全绿；rubric 六条 R1-R6 见测试文件头注释）。

## 2026-09-02 —— S4.5 T14 ide_panel IPC 契约首冻（新增，经 s0601，GN-004 冻结前置审查 CAUTION-PASS + 人类批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/ipc.schema.json` | **1.0.0（新增）** | 初始版本：ide-panel: 命名空间全部 9 个 invoke handler 载荷契约（readFile/listTree/saveFile/search/reveal/getGateState/sessionDiff/watchRoots/unwatchRoots——请求/响应/错误码信封 oneOf）；错误码全集 6 个（IDE_PANEL_INVALID_PAYLOAD/FILE_TOO_LARGE/NOT_FOUND/IO_ERROR 沿用 T13 错误码族 + GATE_LOCKED/HASH_MISMATCH 新增）；saveFile 拒绝形态 GATE_LOCKED（E17 锁定零写盘）+ HASH_MISMATCH（可选 baseHash 写前校验不符零写盘——E7 面板侧承载）+ 校验顺序 GATE_LOCKED→HASH_MISMATCH→写盘、readFile >2MB FILE_TOO_LARGE 钉死；sessionDiff 基线寻址 `<userData>/ide_panel/baselines/`（勘误 R-04：设计书原文 workspace/ 字样弃用） | schema 落位裁决（2026-09-02 人类 B 方案）：eurekaagent 独有 IPC 契约入 public/schema/ 单一真相源；设计书 v2/v2.1 冻结稿 E1.2/E5/E17/E18/E19 接口全集 schema 化；E7 write-if-unchanged 经 T14 实施勘察结论③由面板侧 baseHash 闸门承载（核侧 edit=oldString 内容匹配+乐观模糊替换、write=纯覆盖，无 hash 语义且 opencode 基线零改动边界禁改）；watchRoots/unwatchRoots 为显式化新增端点（T13 隐式生命周期 → 面板多 root 挂载/卸载显式驱动，[V] 呈报披露项） | **新增契约（无既有消费方破坏）**：T13 已落 3 handler（readFile/listTree/saveFile）载荷逐字段一致零适配（baseHash 可选缺省兼容）；T14 增量 6 handler 按本契约实现（Batch 2 主进程落地）；packages/shared IdePanel* 6 类型降级投影（权威=本 schema，漂移由契约测试拦截） |
| `schema/ide_panel/frames.schema.json` | **1.0.0（新增）** | 初始版本：main→renderer 四推送帧（fs-event/gate-change/trace-event/terminal-event）oneOf 契约；fs-event unlink 无内容 + content/hash 同现两约束钉死（T13 实现行为）；TerminalStreamEvent 三态互斥约束钉死（无 chunk=开始帧/带 chunk=增量帧/带 exit_code=结束帧，chunk 与 exit_code 不得同帧） | 同上；E6.2 三态帧语义 schema 层固化（销 T12.5 v2.1 O-4 尾帧同帧语义疑点） | 同上；T13 fs-event 帧字段逐一致；gate-change/trace-event/terminal-event 三帧 T14 新增（Batch 2 聚合器） |
| `schema/ide_panel/types.schema.json` | **1.0.0（新增）** | 初始版本：九公共类型（FileStat/TreeNode/LockReason/SearchHit/PanelTraceEvent/TerminalStreamEvent/DroppedRef/LineRefResolution 四态分形/ChatRefJump）；LockReason 双判别形（sessions 清单/source_unavailable fail-closed）；LineRefResolution 四态（stable/reanchored/reanchored_ambiguous/invalid——v1 分形原样） | 同上；E3.2/E4.2/E5.2/E6.2/E17 公共类型权威落位 | 同上；T13 六投影类型降级（权威=本 schema，漂移由契约测试拦截）；T14 新类型投影随 Batch 2 迁入 packages/shared |

配套落盘：契约测试 `cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelContract.test.ts`（ajv v8 双向断言 61 = 正例 26 + 负例 35，2026-09-02 实跑全绿；staging 草案证据保留于 `.trae/documents/ide_panel_schema_draft/`）；devDependencies 新增 ajv ^8.20.0。

## 2026-09-01 —— S4.5 T1 U6 人机信号网关升级（MAJOR，经 s0601，GN-004 初审阻断→修正→复审 CAUTION-PASS + 人类批准冻结）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U6_human_signal_gateway.pyi` | 1.0.0 → **2.0.0** | **新增**：SignalType 四类枚举（question_card/awaiting_human/notification/governance_status）、UiSignal 结构化信号单元（signal_id 幂等键 + session_id 寻址键 + payload 按 signal_type 分形）、publish/resolve/set_delivery 三接口、SSE 投递信封帧类型 `u6_signal.v2.published`；**扩展**：Ec7Question 新增寻址字段（question_id/session_id 必填，submission_id 条件必填——governance_submission 场景非空/permission_ask 场景 None）、三键映射回传路由（question_id 唯一主键 ↔ submission_id ↔ per_ request_id）；**语义升级**：ask_user 真阻塞（resolve 唤醒，300s 超时退化 deferred 对齐 SUBMISSION_PENDING_TIMEOUT）；**兼容扩展**：notify 新增可选参数 session_id=None（缺省行为=1.0.0） | S4.5「统一闭合」人类裁决（2026-08-31 八条 + 2026-09-01 五裁决点）：U6 为唯一人机信号网关、双轨制终结——governance_question 工具卡通道与 permission ask 姊妹通道均迁入 U6；notify/ask_user 从「仅落账」升级为真呈现/真阻塞。设计定稿与迁移面见 `.trae/documents/20260901_模块6_U6契约升级设计与迁移面勘察.md` | **MAJOR → 依赖方适配（S4.5 T6-T8 按冻结顺序）**：U3 类型副本对齐（u3_control_plane_gate.py Ec7Option/Ec7Question 副本）；u0_http_bridge P2a-d 调用点结构化迁移 + run_bridge set_delivery/B8 set_gateway 补接线；u2_upgrade_reconcile B8 出口；consumer governance_question 改道；TS 侧 B1-B9/C1-C7（EurekaAgentService/ipc.ts/AskUserQuestionCard/preload/env.d.ts）；test_u6.py 重构 + 7 处测试断言更新。存量 notify(level, content) 调用点（5 处）零破坏 |

## 2026-08-27 —— 三族标准名全局统一（MAJOR + MINOR，经 s0601 批准，人类 2026-08-27 批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 1.2.0 → **2.0.0** | `submission_type` 枚举第三值 `"gn004"` → `"GN-004"`；`evidence_refs`/`probe_instructions` 等描述串中 gn004 表述同步为标准形；@version 描述同步 | 人类裁决（2026-08-27）：「三族 agent 的表面标准名必须为 GN-004、Homura、Geass……必须作为一个独立项，全局修。系统内、对外显示同一标准写法」——统一为唯一真相源声明层（a3_declaration.py）口径 | **MAJOR（枚举值变更）→ 依赖方适配**：工具层 `~/.config/opencode/tool/governance_submit.ts` zod enum 同步（L60）；模块3 `madoka_orchestrator.py` dispatch map/标签/分支同步；账本历史事件不回填（保留痕语义），消费方读时归一 |
| `config_template/resource_boundary_declaration.schema.json` | 1.0.2 → **1.1.0** | `defaults.declarations` 11 条 → **14 条**（对齐 `a3_declaration.py` DEFAULT_DECLARATIONS 实现）：补 `{"agent":"GN-004","action":"write","resource":"sandbox/**","effect":"allow"}` + `{"agent":"GN-004","action":"run","resource":"*","effect":"allow"}` + `{"agent":"*","action":"run","resource":"sandbox/public/**","effect":"deny"}` 三条；全部 agent 字段统一标准形（GN-004/Homura/Geass） | 三族标准名统一 + GN-004 T1 F-7 发现的既有漂移（schema 自述 11 条 vs 实现 14 条差 3 条）一并消解；schema 作为配置契约文档性真相源恢复与声明层一致 | **MINOR（新增默认声明）→ 通知不阻断**：U3 声明层/Madoka 编译以 a3_declaration.py 为准不受影响；声明粒度收紧（GN-004 核验产物写权显式化）与实现既有行为一致 |

## 2026-08-25 —— S3b 步骤④探针指令通道（MINOR，经 s0601 批准，人类 2026-08-25 批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 1.1.0 → **1.2.0** | **新增**：顶层可选字段 `probe_instructions`（array[string]，仅 submission_type=gn004 时使用）——给验证者的执行指令清单，与 what（核验对象声明）/why（申请动机）职责分离；@version 描述同步更新 | S3b 步骤④权限探针两轮活体实测（r2/r3）发现：gn004 指令组装器只取 target/what/evidence_refs，why 字段被丢弃，探针指令无法触达 gn004；需要一条结构化通道传「给验证者的执行指令」 | **MINOR（新增可选字段）**：既有 contract/anchor/gn004 三类上交不带 probe_instructions 时行为不变；模块0 指令组装器（`_gn004_verification_prompt`）紧邻落地透传 |

## 2026-08-21 —— S3b Task 2 契约适配（MINOR，经 s0601 批准，GN-004 T2 警示放行 + 人类批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 1.0.0 → **1.1.0** | **新增**：`submission_type` 枚举追加第三值 `gn004`（中性命名）；顶层新增可选字段 `evidence_refs`（信封级证据引用）；`allOf` 由单一 if/else 改为两条独立 if/then（contract/anchor 各一条），`gn004` 不再落入 anchor_payload 强制分支 | S3b「审得出」第三类上交（独立验证）复用治理上交管道；人类 2026-08-21 批准 s0601 提案一 | **MINOR（新增枚举值+可选字段）**：既有 contract/anchor 两值约束语义等价不变；模块3 orchestrator 第三分支扩展于 S3b Task 4 紧邻落地 |
| `interface_stub/U5_review_scheduler.pyi` | 1.0.0 → **1.1.0** | **语义重释**：三处 docstring——`Event` 类注释（opencode 核事件观测 → Madoka submission 事件消费）、`detect_trigger`（检测 checkpoint 触发信号 → 检测第三类上交 gn004）、`route_conclusion`（三态结论阻断/请示/放行 → 四值结论全部信息回传+落 U1 无机械行为）；签名/类型/3 异常类不变；`Trigger.boundary_type` 两值契约保留不实现 | S3b v2/v3 人类裁决：结论=信息回传（无机械行为）、拉起路径 S3a 同构（governance_submit 申请）、命名中性化 | **MINOR（行为语义重释）**：U5 薄实现（S3b Task 3）按重释后语义实现；无既有消费方 |

## 2026-08-21 —— U0 契约注释补登（PATCH，GN-004 O-8 补登记，人类 2026-08-21 授权）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U0_kernel_adapter.pyi` | 1.1.0（不变） | 端点核实注释更新（2026-08-15 22:37 修改，Task 12 U0 bridge 迁移新 API 配套：端点注释对齐新 `/session/...` API 实际路径）；签名与语义零变更 | GN-004 T3 交付前审查观察项 O-8：pyi 08-15 修改未补登 CHANGELOG；人类 2026-08-21 显式授权补登（「批准。更新文档，确保锚点与现状对齐」覆盖观察项修正清单） | **PATCH（注释/文档性修正）→ 记录即可**：实现侧（u0_kernel_adapter.py / u0_http_bridge.py）已于 Task 12 完成迁移并验证；无消费方受影响 |

## 2026-08-14 —— S3a 治理上交信封 DSL 新增（MINOR，人类 2026-08-14 设计定案）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | **1.0.0（新增）** | 新增治理上交统一信封 schema：envelope（submission_type/submission_id/initiator/target/what/why/excluded_alternatives 等）+ 分类 payload（contract: semver/impact/changelog；anchor: handover_status/三值/闭合判据/证据链）。三态模型（draft→submitted→frozen）+ 双拒绝语义（硬拒绝=边界 deny / 软拒绝=人类带理由） | 人类裁决（2026-08-14 多轮）：从「被动高频拦截」重构为「agent 主动上交 → Madoka 编排 → 双拒绝 → Geass/Homura 直调」的统一治理提交流程，覆盖契约与锚点两类 | **MINOR（新增配置契约）**：Madoka 编排层（`madoka_orchestrator.py`）以本 schema 为唯一信封真相源；桥接新增 `POST /api/governance/submit` + `/api/governance/submission/:sid/reply` 端点；无既有消费方受影响 |

## 2026-08-14 —— S3a 沙箱治理声明补齐（PATCH，人类 2026-08-14 现场指令）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/resource_boundary_declaration.schema.json` | 1.0.1 → **1.0.2** | `defaults.declarations` 补齐 3 条（与 `a3_declaration.py` DEFAULT_DECLARATIONS 十一条一致）：`{"agent":"*","action":"run","resource":"sandbox/**","effect":"deny"}`（sandbox bash 词法拦截）+ `{"agent":"Geass","action":"write","resource":"sandbox/public/**","effect":"allow"}` + `{"agent":"*","action":"write","resource":"sandbox/public/**","effect":"deny"}`（sandbox 契约草稿工作区与 public 同构受治理，写权独占 Geass） | 2026-08-14 绝对路径缺口修复配套：沙箱（`sandbox/**`）若不纳入治理链路，成为绕过 EC-7/Geass 的自由写入点（实测透传 allow + bash 直写），Case 1/4 拦截无法在沙箱内复现 | **PATCH（默认值调整）→ 记录即可**：U3 声明层/Madoka 编译以 a3_declaration.py 为准不受影响；schema 作为配置契约文档性真相源与声明层保持一致 |

## 2026-08-14 —— S3a 配置契约 defaults 补齐（PATCH，经 s0601 批准标识 S3A-V-RBD-01）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/resource_boundary_declaration.schema.json` | 1.0.0 → **1.0.1** | `defaults.declarations` 补齐 3 条（与 `a3_declaration.py` DEFAULT_DECLARATIONS 八条一致）：`{"agent":"*","action":"write","resource":".anchors/**","effect":"deny"}`（锚点写权兜底）+ `{"agent":"*","action":"run","resource":"public/**","effect":"deny"}` + `{"agent":"*","action":"run","resource":".anchors/**","effect":"deny"}`（bash run 词法拦截两条） | s0601 提案三（S3A-V-RBD-01，2026-08-14 GN-004 CAUTION-PASS + 人类批准）：声明层 8 条 vs schema defaults 5 条的文档性真相源漂移；GN-004 T3 复核确认缺口后补齐落地 | **PATCH（默认值调整）→ 记录即可**：U3 声明层/Madoka 编译以 a3_declaration.py 为准不受影响；schema 作为配置契约文档性真相源恢复与声明层一致 |

## 2026-08-14 —— S3a Task 8 锚点格式完善（MAJOR）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `stage_seam_contract.schema.json` | 1.0.0 → **2.0.0** | `definitions.handover_sections` 深化：3 字段（process/handover_status/final_result 全 string）→ 16 字段完整锚点——三段交接深化（final_result 类型 string→object，扩展为 verification_conclusion + artifact_list + content_fingerprint(MD5)）+ 语义标注七字段（progress/rationale/closed_items/open_items/undecided_items/next_steps/fallback_points）+ 软回滚可追溯性（decision_basis/excluded_alternatives）+ contract_version + closure_criteria（B4：file_exists/tests_passed/review_records）+ evidence_refs + dependency_notes（O-ANCHOR-05 轻量化，string\|array） | s0601 提案二（S3A-V-ANCHOR-01，2026-08-14 GN-004 CAUTION-PASS + 人类批准）：锚点 3 字段雏形缺决策依据/闭合判据/证据链/依赖/契约版本，锚点格式完善未生效（spec.md 门槛⑧红线） | **MAJOR（必填性反转 + final_result 类型变更）→ 依赖模块 TODO 适配提示**：模块2 B1 投影推导（u2_state_projection._build_handover）+ B5 校验器（u2_closure_validation）已适配；模块4 B5 校验器（u4_contract_validator）已适配；模块0 锚点写入（u0_governance_consumer）已适配；S2 雏形锚点（`.anchors/S2_步1/2/3.json`）已迁移 v2 并经新 schema 校验（人类 2026-08-14 裁决授权） |

## 2026-08-14 —— S3a Task 7 U0 契约扩展（MINOR，经 s0601 批准标识 S3A-V-U0-01）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U0_kernel_adapter.pyi` | 1.0.0 → 1.1.0 | 新增接口 `interrupt_session(session_id)`（POST /api/session/:sid/interrupt，返回 None）与 `fetch_session_messages(session_id)`（GET /api/session/:sid/message，返回 `list[KernelMessage]`，新增 KernelMessage TypedDict）；端点核实注释补 interrupt（session.ts:345）/ message（message.ts:26） | S3a「拦得住」阶段 U0 契约扩展：interrupt/message 入桥接，收敛 TS 直连核双通道（RAW_KERNEL_BASE_URL），使唯一碰核约束完整落地 | S3a Task 7 模块0 实现 + TS 迁移（EurekaAgentService.ts / sessionStreamIpc.ts）；S2 既有消费方（getSubagentSessionMessages）语义不变随迁；无其他 S1-S4 模块消费新接口，MINOR 不阻断 |

## 2026-08-05 —— GN-004 T3 审查修正（PATCH）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U7_mode_configurator.pyi` | 1.0.0 | `RulesetPreset` 字段对齐 `config_template/governance_mode_preset.schema.json` 的 `mode_preset` 定义：`preset_name`/`mode`/`default_permission`/`rules` → `mode_name`/`permission_default`/`auto_continue`/`review_court_active`/`description`（`ec7_enabled` 保留）；`load_preset(preset_name)` 参数语义标注为档位标识（对应 `mode_name`） | GN-004 T3 审查警示项 4：U7 接口字段与档位配置 schema 命名不一致，S5 实现会产生歧义 | S5 U7 实现；S1-S4 不消费该接口，无连带影响 |

## 2026-08-05 —— 初始版本（S0 契约冻结）

全部 14 份契约首次冻结，均标注 `@version 1.0.0`。

### 数据契约（`public/schema/`，2 份）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `governance_event_log.schema.json` | 1.0.0 | 初始版本：治理事件日志单条条目数据契约（五类 `event_type`、`source` 四类、`closure_status` 三值、必含 8 字段） | S0 数据契约冻结（六稿 §7.1 M1 步） | U1 写入；U2/U3/U4/U5/U5'/U6 全程消费 |
| `stage_seam_contract.schema.json` | 1.0.0 | 初始版本：阶段缝接契约（checkpoint 信号 / 状态断面查询结果 / GN-004 审查结论 / EC-7 请示结构化选项 / 三段交接结构 五种格式） | S0 数据契约冻结（跨阶段共享数据格式） | U2/U3/U5/U6 跨阶段共享 |

### 接口契约（`public/interface_stub/`，9 份）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `U0_kernel_adapter.pyi` | 1.0.0 | 初始版本：核适配层接口（订阅事件/发 prompt/reply 裁决/拉 subagent），签名面向 `opencode serve` HTTP API 源码真实路径 | S0 接口契约冻结（六稿 §4.2 U0） | S1 起唯一碰核边界 |
| `U1_governance_ledger.pyi` | 1.0.0 | 初始版本：治理日志 append/回放接口 | S0 接口契约冻结（U1） | 全系统留痕脊梁 |
| `U2_state_projection.pyi` | 1.0.0 | 初始版本：投影器注册/断面查询/历史重建接口 | S0 接口契约冻结（U2） | S1 骨架→S2 填肉 |
| `U3_control_plane_gate.pyi` | 1.0.0 | 初始版本：决策规则注册位 + reply 策略评估接口 | S0 接口契约冻结（U3） | 唯一执行干预口 |
| `U4_contract_validator.pyi` | 1.0.0 | 初始版本：契约冻结/遵从校验/校验器注册接口 | S0 接口契约冻结（U4） | S3a 启用 |
| `U5_review_scheduler.pyi` | 1.0.0 | 初始版本：触发检测/审查上下文组装/结论路由接口 | S0 接口契约冻结（U5） | S3b 启用 |
| `U5p_subagent_governance.pyi` | 1.0.0 | 初始版本：产出提交/验证接受/责任追溯接口 | S0 接口契约冻结（U5'） | S3b 启用 |
| `U6_human_signal_gateway.pyi` | 1.0.0 | 初始版本：NotifyUser(L2)/AskUserQuestion(L3) + 结构化视图接口 | S0 接口契约冻结（U6） | S2 信号→S4 真 IDE |
| `U7_mode_configurator.pyi` | 1.0.0 | 初始版本：ruleset preset 装载/编译为 U3 策略接口 | S0 接口契约冻结（U7） | S5 启用 |

### 配置契约（`public/config_template/`，3 份）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `resource_boundary_declaration.schema.json` | 1.0.0 | 初始版本：资源治理边界声明 DSL（`{agent,action,resource,effect}`、wildcard、deny>ask>allow、内置三条、用户扩展位） | S0 配置契约冻结（六稿 §5.2） | U3 声明层→Madoka 编译→核 permission |
| `provider_mapping.schema.json` | 1.0.0 | 初始版本：provider 字段映射契约（源格式→目标格式；endpointType 枚举对齐 1.9.13：`anthropic`/`openai-response` 单数/`openai-compatible`） | S0 配置契约冻结（六稿 §5.3） | S1 provider 一键映射器 |
| `governance_mode_preset.schema.json` | 1.0.0 | 初始版本：治理档位 preset（常规档/狂奔档，狂奔=治理权委托非关闭） | S0 配置契约冻结（六稿 §7.6） | U7 档位配置器（S5） |

## 变更规则提醒

- MAJOR（字段删除、类型变更、必填性反转）→ 所有依赖模块 TODO 自动生成适配提示
- MINOR（新增可选字段、新增接口方法）→ 通知依赖模块，不阻断
- PATCH（字段描述修正、默认值调整）→ 记录即可
- 任何对冻结契约的修改必须走 s0601 正式流程，不得直接编辑 `public/` 文件
