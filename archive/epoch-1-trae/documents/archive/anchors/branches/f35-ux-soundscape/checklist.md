# f35 · 关键行为音效系统（反馈音景）· 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **定位**：承载判据 → 工作包 → 独立证据映射 / 逐点闭合信号 / 检查点 / 重开条件 / 对照物清单 / 双通道要点。读者 = 验证者、接续者、独立审查方。
> **纪律**：**判据无独立证据 = 未定义**；勾选至多表示动作完成，**闭合须证据**。
> **本波边界**：设计面证据齐；W4-P4 实现面证据已登记（单测/资产）；W4-T/W9 证据点全部 **未闭合**，不以静态断言冒充。

---

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| **FC1** D1 pytheory 核实 | D1 | `test_reports/f35/w3f/pytheory_probe.md`：PyPI 元数据、npm 404、wheel 名/大小、离线导入（sounddevice=False）、WAV 头、确定性哈希 | 重跑探针命令（见证据 §一~§四）；逐项比对 |
| **FC2** D2 settings 契约 | D2 | `ledger/w3f_design_brief.md` §四：schema、默认 100% 全开、层级、迁移 211、fail-safe | 对照 `store/settings.ts` / `migrate.ts` 字段；A4 契约测试（W4） |
| **FC3** D3 17 项 ↔ 20 音双向覆盖 | D3 | 简报 §五：17 行语义表 + 20 行声音表 + 变体说明 | A1 集合相等断言（W4）；人工对照 B0 `event_inventory.md` |
| **FC4** D4 OS 静音契约 | D4 | 简报 §六 + cherry token 表 + `NotificationService.ts` 现状 | A8 静态断言（W4）；B9 通知选项断言 |
| **FC5** D5 chatbox 两音/其余静默 | D5 | 简报 §七：gate 判据、两音表、Q8 边界 | A7 单测 + B8 行为链（W4） |
| **FC6** D6 合成/资产管线 | D6 | 简报 §三 + §3.4：20 音参数、后处理、manifest 字段、预算 | 对照 §5.2；W4-A 生成复算 |
| **FC7** D7 冷却/并发/降级 | D7 | 简报 §八/§九：参数表 + 降级表 | A2/A6/A7 断言（W4） |
| **FC8** D8 双通道计划 | D8 | 简报 §十 + 本文件 §六：A1–A10、B1–B11、前置门、红先证、器械自检、F40 | 逐条对照；W4-T 执行 |
| **FC9** D9 四锚齐 | D9 | `spec/topology/tasks/checklist/note` 五文件 + 三段交接 | SP-01/SP-03/SP-05/SP-07 自检；人工对照 |
| **FC10** W4-A 资产完整性 | W4-A | 20 WAV + `manifest.json` + SHA-256 + 两跑复现 + 预算 | `Get-FileHash`；manifest 解析；A5 |
| **FC11** W4-B SoundBridge/门控 | W4-B | `services/soundscape/**` + 单测 + `__f35_soundlog`/`__f35_gate` | A1/A2/A3/A6/A7；B1–B8 |
| **FC12** W4-C settings store/UI | W4-C | 4 文件 diff + A4 + B10 证据 | A4/B10；round-trip |
| **FC13** W4-E OS 静音 | W4-E | `NotificationService.ts` diff + A8 + B9 证据 | A8/B9；通知选项日志 |
| **FC14** W4-T 双通道 | W4-T | `test_reports/f35/b3/**` + F40 证据 + 六值判定 | 适配器 `result.json`；逐案复算 |
| **FC15** W9 逐音审批 | W9-H | 20 条审批记录（人类/日期/环境/结论） | 逐条核对；无代批 |

**双向覆盖核对**：

- **判据 → 工作包**：FC1→D1；FC2→D2；FC3→D3；FC4→D4；FC5→D5；FC6→D6；FC7→D7；FC8→D8；FC9→D9；FC10→W4-A；FC11→W4-B；FC12→W4-C；FC13→W4-E；FC14→W4-T；FC15→W9-H —— **无漏**。
- **工作包 → 判据**：D1–D9、W4-A/B/C/E/T、W9-H 均至少 1 条判据 —— **无余**。
- **跨点判据**：FC3（D3↔W4-A↔W4-B）、FC5（D5↔W4-B↔W4-T）、FC8（D8↔W4-T）为横切判据；已在对应行声明。

---

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（必须可机判或可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **D1** | 探针记录 PyPI/npm/wheel/许可/离线/确定性，且任一项可重跑复算 | **已闭合**（设计面） | `test_reports/f35/w3f/pytheory_probe.md` |
| **D2** | schema 含总/分类/事件/焦点/chatbox；默认 100% 全开；迁移 211 可描述 | **已闭合**（设计面） | 简报 §四 |
| **D3** | 17 项 ↔ B0 MVP9+后续8；20 音无孤立；逐音参数/默认音量/审批状态齐 | **已闭合**（设计面） | 简报 §五 |
| **D4** | `silent` 透传设计 + eureka payload 条件 + cherry token 逐文件表 | **已闭合**（设计面） | 简报 §六 |
| **D5** | chatbox gate 判据 + 两音表 + Q8 边界 + 验收用例 | **已闭合**（设计面） | 简报 §七 |
| **D6** | 20 音参数 + 后处理 + manifest 字段 + 预算 + 复现约束 | **已闭合**（设计面） | 简报 §三 |
| **D7** | 冷却/去重/并发/聚合/降级参数表 | **已闭合**（设计面） | 简报 §八/§九 |
| **D8** | A1–A10 + B1–B11 + 前置门 + 红先证 + 器械自检 + F40 + 六值 | **已闭合**（设计面） | 简报 §十 + 本文件 §六 |
| **D9** | 四锚齐 + `note.md` 三段 + 本文件双向覆盖 | **已闭合**（设计面） | 四锚 + `note.md` |
| **W4-A** | 20 WAV + manifest + SHA-256 + 两跑复现 + 预算 | **未闭合**（实现面已交付；缺正式 A5） | `test_reports/f35/w4p4/**` + 资产目录 |
| **W4-B** | 单 `AudioContext`/单播放出口 + 门控/冷却/去重/降级全绿 + 观测面可用 | **未闭合**（实现面已交付；缺通道 B） | `test_reports/f35/w4p4/f40_run10/**` |
| **W4-C** | schema + 默认 100% + round-trip + 迁移 211 + UI 可达 + 试听 | **未闭合**（实现面已交付；缺 B10） | `test_reports/f35/w4p4/f40_run10/**` |
| **W4-E** | `silent` 透传 + eureka payload `silent:true` + 无双响 | **未闭合**（实现面已交付；缺 B9） | `services`/`main` diff |
| **W4-T** | 通道 A/B 全绿 + 每案器械自检/红先证 + F40 证据齐 | **未闭合** | `test_reports/f35/b3/**`（待建） |
| **W9-H** | 20 音逐条审批记录 + chatbox 两音语义确认 + 无代批 | **未闭合** | W9 审批记录（待建） |

> 任一点证据缺失或器械自检不成立 → 该点判 **`当前不可判定`**（不得降级为「默认完成」）。
> 同一检查点连续 2 次仍不可判定 → **必须升级请示**，不得继续静默搁置。

---

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 设计锚点齐 + GN-004 | 四锚齐 + FC1–FC9 设计面证据 + GN-004 无 HARD | **未闭合**（四锚/设计面齐；GN-004 未发起） |
| **CP0b** 人类 `[V]` + 固定 | 开发侧 f35 **不套 `.eureka/.anchors` Homura 固定**；人类对 D1–D5 的裁决已在 `DECISION_ALIGNMENT` 落账 | **N/A（开发侧）**；若未来转产品侧固定，另按 f25/Homura 流程 |
| **CP1** W4-P4 首批收口 | W4-A/B/C/E 达 FC10–FC13；W4-T 至少通道 A + B1–B8 全绿 | **未闭合** |
| **CP2** 交付/人类签收 | FC14–FC15 全满足；20 音审批记录齐；W9 签收 | **未闭合** |

> **CP0 说明**：本波是人类授权「补四锚 + 设计」，不是「支线闭合」；四锚齐只满足 CP0 的机械件，GN-004 未跑，故 CP0 仍为未闭合。不得把「设计面已闭合」写成「CP0 已闭合」。
> **CP1 说明**：W4-P4 实现面已交付（D1–D5 产品码 + 33 单测），但 **W4-T 通道 A/B 未跑**、B10/B9/B1–B8 未做，故 CP1 仍为未闭合。

---

## 四、重开条件

| 触发 | 动作 |
|---|---|
| pytheory B2 复核不可用/许可变化/复现失败 | 重评 D1/D6/W4-A；启用替代 A/B/C；登记不升 R（语义不变） |
| D2 默认 100% 被人类听感否决 | 重评 D2/W4-C；只改默认值/响度，不改契约结构 |
| D5 chatbox 两音被 Q8 否决或听感泄漏 | 重评 D5/W4-B/W9；中性变体或调整 gate |
| D4 严格口径被人类要求改为「f35 关时恢复 OS 音」 | 重评 D4/W4-E；只改 payload 条件 |
| cherry token 未批 / 与其它支线冲突 | 暂停 W4-C/W4-E；按 §4.15 协同；不私写 |
| 20 音中某音不通过 | 只重做该音资产/参数；重审该音；不重开全案 |
| 资源门不满足 / 共享核桥故障 | W4-T 暂停；按 §4.15/§4.16 协同；不盲启 |
| 观测面（`__f35_soundlog`/`__f35_gate`/探针）不可用 | 判 `UNDECIDABLE`；先修观测面，不得报产品红/绿 |

---

## 五、对照物清单（独立审查必备输入）

- [x] `spec.md`（定形面；D1–D5 追加段）
- [x] `topology.md`（结构面）
- [x] `tasks.md`（执行面；W3-F/W4-P4 追加段）
- [x] `checklist.md`（证据面，本文件）
- [x] 点级矩阵（topology §三）
- [x] 冲突图 + 最大独立集（topology §四/§五）
- [x] 调度设计（topology §六）
- [x] 逐次委派台账（tasks §一/§四/§六）
- [x] 双通道测试计划（简报 §十 + 本文件 §六）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十/§十六）
- [x] 逐点委派就绪 brief（topology §八）
- [x] `note.md`（三段交接）
- [x] `ledger/w3f_design_brief.md`（设计正文）
- [x] `ledger/w4p4_impl_brief.md`（实现正文）
- [x] `test_reports/f35/w3f/pytheory_probe.md`（D1 证据）
- [x] B0 四文件（`package/event_inventory/design/test_plan`）
- [x] 裁决卷 03（`DECISION_ALIGNMENT` / `volume_03_alignment` / `S5_REPLAN_v2`）
- [x] `branch_gap_audit.md`
- [x] `AGENTS.md §4.10/§4.13/§4.15/§4.16`、`rules-5/7/8`

> 缺任一 → 审查不可进行，判 `当前不可判定`（组织不可评定）。

---

## 六、双通道测试要点

### 6.1 通道 A（过饱和机械化）

| 用例 | 判据 | 证据 |
|---|---|---|
| A1 契约完整性 | 20 `SoundEventId` ↔ 17 清单双向覆盖；字段齐 | 集合相等断言输出 |
| A2 播放引擎 | 静音/冷却/去重/并发/抢占/缺 key/解码失败/上下文失败 | 单测输出 + 红先证 |
| A3 单点纪律 | `new Audio`/`new AudioContext` = 1；无新增音频包；映射唯一 | 静态扫描输出 |
| A4 settings | schema + 默认 100% + round-trip + 迁移 211 + 读取失败静音 | 契约测试输出 |
| A5 资产 | 20 WAV + manifest + SHA-256 + 时长/峰值/RMS + 无静音 + 许可 | manifest + `Get-FileHash` |
| A6 Madoka 门控 | chatbox/eureka/过渡/重复点击 | 单测输出 |
| A7 chatbox 门控 | 只放行 2 语义；其余 18 ID 0；错误聚合 | 单测输出 |
| A8 OS 静音 | `silent` 透传；eureka payload true；无其他 OS 音源 | 静态断言 + diff |
| A9 预算/性能 | dist ≤700KB；无轮询；预解码一次 | 预算快照 + 性能断言 |
| A10 红先证 | 每判据 RED/GREEN 两跑 | `test_reports/f35/b3/channelA/` |

### 6.2 通道 B（MDLT）

| 用例 | 触发 | 机判 | 证据 |
|---|---|---|---|
| B1 回合完成 | 真实 UI 注入提示词 | `turn_complete` 1；视觉消失；探针 +1 | soundlog + DOM + 探针 |
| B2 裁决到达 | 触发 question_card | `decision_required` 1；补拉/刷新不重复 | soundlog + DOM + 核/桥 |
| B3 工具拒绝 | 注入受保护路径写 | `tool_rejected` 1；deny；MD5 不变 | 核日志/U1 + soundlog + 探针 |
| B4 流错误 | 注入失败/超时 | `turn_failed` 1；无 `turn_complete` | soundlog + 错误块 + 探针 |
| B5 IDE drop | dragstart + drop | `ide_ref_dropped` 1；chip +1 | soundlog + DOM + 探针 |
| B6 启闭+静音+焦点 | 真实点击开关/设置静音 | engage/disengage 1；静音 0；焦点分支 | `__f35_gate` + soundlog + DOM |
| B7 子代理终态 | 注入委派 | N 终态聚合 1；不与完成双响 | soundlog + 集群树 |
| B8 chatbox 两音 | 关 eureka → 普通/错误提示 | 完成 1 / 异常 1；其余 18 ID 0 | soundlog + DOM |
| B9 OS 静音 | 触发 eureka 通知 | Notification `silent===true`；f35 声 1 | 主进程选项日志 + soundlog |
| B10 设置持久化 | UI 改音量/开关 → 刷新 | 值一致；`__f35_gate` 一致 | UI 读回 + 持久化 |
| B11 回归 | 纯 chatbox/长回答/刷新/切换/补拉 | 0 误报；不重复；不提前完成 | soundlog + DOM |

### 6.3 共同纪律

- **前置门**（AGENTS §4.13 v2）：实例归属 / 端口三源 / agent API 200 / eureka 真实开启 / `#/agents` / provider / 输入口 / 资源；任一不满足 → `BLOCKED`，不注入。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据（注入文本可检索、DOM 锚点 >0、soundlog 非 undefined、探针计数可读）；不成立 → `UNDECIDABLE`。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**；UI 点选只作辅助，不得替代行为链。
- **F40 唯一入口**：`test_reports/_harness/test_entry_adapter.py`；默认墙 `case=120s / whole=300s / step=30s / stall=30s`；证据九件套；六值判定；按 PID 树清理。
- **资源/多开**：OFFSET_REGISTRY + 本实例 CDP；共享核/桥不重启；free ≥6144MB；单实例 RSS <1GB；单次测试 ≤5min。
- **不可执行时**：如实登记 `BLOCKED` / `UNDECIDABLE` + 理由；**禁止用静态断言冒充实测**。

---

## 七、交付前校验清单

- [ ] FC1–FC9 设计面证据齐（本波：FC1–FC9 已具备；FC10–FC15 未具备）
- [ ] FC10–FC14 实现/测试证据齐（W4）
- [ ] FC15 人类逐音审批记录齐（W9）
- [ ] 判据镜像 / 跨点判据对账差异清单为空
- [ ] `note.md` 终态处理已标注
- [ ] 变更档已填最终结果（本波为设计档 + 实现档；W4-T 另写）
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`
- [ ] `[V]` / 人类门记录在案（D1–D5 已在裁决卷；W9 未做）
- [ ] 不把「设计通过」当「支线闭合」；不把「静态断言」当「测试通过」

---

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC1 / D1 | `test_reports/f35/w3f/pytheory_probe.md` | 简报 §二；`tasks.md` §四 |
| FC2–FC8 / D2–D8 | `ledger/w3f_design_brief.md` | 本文件 §一；`tasks.md` §四 |
| FC9 / D9 | 四锚 + `note.md` | `topology.md` §十五 |
| FC10 / W4-A | `test_reports/f35/w4p4/**` + `assets/audio/f35/manifest.json` | `manifest.json`；`tasks.md` 台账 |
| FC11 / W4-B | `test_reports/f35/w4p4/f40_run10/**` | `__f35_soundlog` 证据；`tasks.md` 台账 |
| FC12 / W4-C | `test_reports/f35/w4p4/f40_run10/**` + `test_reports/f35/b3/channelB/B10*` | `tasks.md` 台账 |
| FC13 / W4-E | `test_reports/f35/w4p4/` + `test_reports/f35/b3/channelB/B9*` | `tasks.md` 台账 |
| FC14 / W4-T | `test_reports/f35/b3/**` | F40 `result.json` 等九件套 |
| FC15 / W9-H | W9 审批记录 | `note.md` §六；`tasks.md` 台账 |

---

## 九、交接（三段，强制）

- **(1) 工程过程**：读裁决卷 03 + B0 包 + 代码锚点 → 核实 pytheory（离线探针）→ 写设计简报 → 补 topology/checklist → append spec/tasks/note → 本文件 → W4-P4 实现/单测 → §十 append。
- **(2) 交接状态**：**`未闭合`**。FC1–FC9 设计面已具备；CP0 未闭合（GN-004 未跑）；CP0b = N/A（开发侧）；CP1/CP2 未闭合；W4-P4 实现面已交付；W4-T/W9 未开始。
- **(3) 最终结果**：设计面证据链（D1–D9）已建立；实现面证据（33 单测/资产哈希）已登记；实现/测试/人类审批证据点（FC10–FC15）全部未闭合。**未做**：live、通道 B、GN-004、人类听感签收。

---

## 十、W4-P4 实现证据登记（2026-11-08 · append-only）

> **口径**：本节登记「实现已落 + 已有单测/静态证据」，**不改变** §二 的三值判定；**FC10–FC15 仍为未闭合**（缺双通道/live/人类审批）。

| 工作包 | 本波证据 | 三值（仍按 §二） |
|---|---|---|
| **W4-A** | 20 WAV + `manifest.json`（SHA-256/时长/峰值/RMS）+ `THIRD_PARTY_NOTICES.md`；两跑 SHA-256 20/20；490,390 B | **未闭合**（缺 W4-T A5 正式复算证据） |
| **W4-B** | `services/soundscape/**`；F40 单测 33/33 PASS；`__f35_soundlog`/`__f35_gate` 已实现 | **未闭合**（缺通道 B / 观测面 live 自检） |
| **W4-C** | settings 默认 100%/round-trip/read-fail 单测；211 迁移；面板 | **未闭合**（缺 B10 live 持久化） |
| **W4-E** | `NotificationService` silent 透传；`userConfirmation` silent:true | **未闭合**（缺 B9 主进程选项断言） |
| **W4-T** | 未开始 | **未闭合** |
| **W9-H** | 未开始 | **未闭合** |

**本波 F40 证据**：

- 单测：`test_reports/f35/w4p4/f40_run10/**` → **PASS**（7 files / 33 tests，wall 3.7s）。
- 核心静态类型：`f40_typecheck15/**` → **PASS**（tsgo soundscape 子集；此前 `f40_typecheck5/8` 同结论）。
- 集成/UI 静态类型：`f40_typecheck6/7/9/**` → **BLOCKED(resource)**（tsgo RSS 超 F40 1024/1536MB 上限）；**未取得类型结论，不得写成 PASS**。
- 未跑：通道 A 自动化用例 A1–A10（除已内化于单测的契约/门控/设置/资产哈希校验外）、通道 B B1–B11、live、人类听感。

**新增未落项**：P-01 精确触发、P-06 聚合时机、P-07 启动演出、O-09 单一出口、D4 baseCallbacks 残余、全量 typecheck、i18n —— 详见 `ledger/w4p4_impl_brief.md` §八。

> **不得以本节登记宣称 CP1/CP2 或 F35 闭合**；CP0 仍因 GN-004 未跑未闭合。

---

## 十一、W4-P6 证据登记（2026-11-09 · append-only）

| 判据 | 证据 | 三值 |
|---|---|---|
| 脚本拆分可独立复现（逐字节不变） | `test_reports/f35/scripts_split/**` + `verify_independent/verify_repro_run.txt`（full 20/20 + indep 20/20） | **PASS（独立复核）** |
| 逐音脚本一对一 | `scripts/sounds/gen_*.py` = 20；AST 仅 import core | **PASS（独立复核）** |
| 审查 HTML 完整/自包含 | `review_html/verify_result.json` + `verify_independent/**`；20 data URI、20 卡片、20/20 SHA、零外部引用 | **PASS（独立复核）** |

> 本节登记不改变 §二 三值：FC10–FC15、CP1/CP2、W9、F35 仍未闭合。

---

## 十二、W4-P7 V2 证据登记（2026-11-09 · append-only）

| 判据 | 证据 | 三值 |
|---|---|---|
| V1 未动 | `verify_independent_v2/**`：20/20 SHA == manifest | **PASS（独立）** |
| V2 可独立复现 | `v2_design/two_run_sha_diff.json` + `verify_independent_v2/**`：22/22 full + 22/22 indep | **PASS（独立）** |
| V2 逐音脚本一对一 | `sounds_v2/gen_*.py` = 22，仅 import core_v2 | **PASS（独立）** |
| V2 审查 HTML | `REVIEW_V2.html`：42 data URI、22 卡（20 A/B + 2 新）、7 章、外部引用 0 | **PASS（独立）** |
| 预算/时长 | V2 22 WAV=680,108B（超 600KB）；4 音超 V1 时长带 | **候选未接线；接线前处置** |

> 不改变 §二 三值：接线/W9/GN-004/F35 仍未闭合。

---

## 十三、W4-P8 V3 证据登记（2026-11-09 · append-only）

| 判据 | 证据 | 三值 |
|---|---|---|
| V1/V2 未动 | `verify_independent_v3/**`：V1 20/20、V2 22/22；两 REVIEW 尺寸不变 | **PASS（独立）** |
| V3 可独立复现 | `v3_design/two_run_sha_diff.json` + `verify_independent_v3/**`：22/22 full + 22/22 indep | **PASS（独立）** |
| V3 逐音脚本一对一 | `sounds_v3/gen_*.py` = 22，仅 import core_v3 | **PASS（独立）** |
| 三版审查 HTML | `REVIEW_V3.html`：64 data URI（20+22+22）、22 卡（20 三试听 + 2 双试听）、7 章、外部引用 0 | **PASS（独立）** |
| 预算/时长 | V3 22 WAV=621,014B（超 600KB 的 103.5%）；3 音超时长带 | **候选未接线；接线前处置** |

> 不改变 §二 三值：接线/W9/GN-004/F35 仍未闭合。

---

## 十四、W4-P9 V4 证据登记（2026-11-09 · append-only）

| 判据 | 证据 | 三值 |
|---|---|---|
| V1/V2/V3 未动 | `verify_independent_v4/**`：20/20、22/22、22/22 SHA；三 REVIEW 尺寸不变 | **PASS（独立）** |
| V4 可独立复现 | `v4_design/two_run_sha_diff.json` + `verify_independent_v4/**`：22/22 full + 22/22 indep | **PASS（独立）** |
| 冻结 8 音 V4==V3 | `frozen_v4_eq_v3_proof.json` + `verify_independent_v4/**`：8/8 SHA 相等 | **PASS（独立）** |
| 四版审查 HTML | `REVIEW_V4.html`：86 data URI、22 卡（20 四试听 + 2 三试听）、冻结标注 8/8、7 章、外部引用 0 | **PASS（独立）** |
| 预算/时长 | V4 22 WAV=621,014B（与 V3 等量，超 600KB 的 103.5%）；3 音超时长带 | **候选未接线；接线前处置** |

> 不改变 §二 三值：接线/W9/GN-004/F35 仍未闭合。

---

## 十五、W4-P10 接线证据登记（2026-11-09 · append-only）

| 判据 | 证据 | 三值 |
|---|---|---|
| V4 资产切换（22/22 指 v4） | `verify_wiring/**`：non-v4=0、V1-root 残留=0 | **PASS（独立）** |
| 22 音目录一致 | types 22 / catalog 22 / ALL_SOUND_IDS 22；V4 WAV 22 | **PASS（独立）** |
| question_asked 接通 | adapters 读 `payload.source`；vitest 8 files/46 tests PASS | **PASS（独立）** |
| settings v2 + 迁移 212 | 源码核对 + 独立临时 vitest 4/4（补键不覆盖、fail-safe） | **PASS（独立）** |
| root_pacing 触发器 | `wiring_20261109/root_pacing_channel_survey.md`；独立证实无合规事件源 | **BLOCKED（闸门包）** |
| 写面合规 | 仅 `services/soundscape/**` + `store/{index,migrate}.ts` | **PASS（独立）** |
| W9 人类批准 | 人类 2026-11-09 全量批准 V4 22 音并冻结（非逐音记录） | **已获批（全量）** |
| typecheck:web | `f40_typecheck_web/**`：resource_rss_high（1573>1536） | **BLOCKED（不写 PASS）** |

> F35 未全局闭合：root_pacing 触发器 BLOCKED；live/MDLT/GN-004 未做。

---

## 十六、W4-P11 root_pacing 证据登记（2026-11-09 · append-only）

| 判据 | 证据 | 三值 |
|---|---|---|
| 桥路由加法式+白名单 | `verify_root_pacing/**`：7 新用例 + 79 回归 PASS；仅 `notification+kind=root_pacing` | **PASS（独立）** |
| guard 仅成功起搏发布 | `verify_root_pacing/**`：delivered 发布；failed/无令牌/non-2xx 不发布 | **PASS（独立）** |
| 渲染层触发+幂等 | `verify_root_pacing/**`：vitest 47/47；root_pacing 仅 kind 命中 | **PASS（独立）** |
| 无 toast | `U6SignalPresenter` 无 content 跳过；下游不拒 | **PASS（静态）** |
| 写面合规/共享面未重启 | 6 文件均在允许面；8770/4096 起时早于本轮编辑 | **PASS（独立）** |
| 生产部署（桥） | `root_pacing_deploy_20261109.json`：8770 PID 8400；403/400/200；核未动 | **PASS（桥）** |
| 生产生产者（F34-E guard） | PID 25800；heartbeat running；0 动作；会话数 100；重启后 0 新增 blind | **PASS（保守运行）** |
| 真实起搏+发音 | 未人为诱发（安全）；桥/guard/渲染层三段代码路径经 V1/V2 独立验证 | **未诱发（live/MDLT 待真实事件）** |

> F35 未全局闭合：生产部署窗口 + live/MDLT + GN-004 未做。

---

## 十七、现状对齐（2026-11-09 13:00 · 整机重启后）

| 项 | 事实 |
|---|---|
| 事故 | 12:45:17 意外关机（Kernel-Power 41）；12:52:22 重启 |
| 运行态（20:21） | 桥 8770=3084 + 核 4096=20004 + guardian 8988 已由他方恢复；**F34-E guard 仍未运行**；5173/23333 FREE |
| 保留 | V4 资产/代码 + 接线代码 + 测试证据均在磁盘 |
| 未闭合 | 运行态恢复、真实起搏+发音、live/MDLT、GN-004、typecheck:web |

> F35 未全局闭合。
