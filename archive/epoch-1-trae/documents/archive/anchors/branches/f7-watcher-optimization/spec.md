# F7 支线：watcher 极致优化 Spec

> 唯一设计真相源：[20260906_模块0_F7支线融合定稿v3_watcher极致优化.md](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线融合定稿v3_watcher极致优化.md)（含增强A/B/C 三档全文生效）。本 spec 为任务级约束锚点：钉住闭合标准、检查点、**性能评判方法论**与**不及预期请示线**。

## Why

F7 故障已取证闭环：chokidar 4.0.3 string ignore 失效（三次独立验证）→ 生产实际全树无过滤监视 34,936 文件 → `alwaysStat:true` 过滤前 lstat 使 `.asar` 陷阱结构性不可防 → 主进程事件循环阻塞 5-17s（durationMs 5463/17307 在案）→ 级联死亡 main→kernel→bridge。人类裁决：watcher 核心设计不可有损；M1=δ 引擎、M2=γ 一步到位隔离、奠基阶段愿付成本；Q1=新建模块9、Q2=协议入 public/schema。最终效果：整个 agent 运行无卡顿感，IDE 按钮如机械轨道抽屉。

## What Changes

- **新建 `modules/模块9_IDE监视宿主/`**：watcher 子进程侧析出为 eureka 自有 TS 模块（shared/host/client 三层九单元），独立 vite/vitest/typecheck 构建链
- **引擎替换**：chokidar → `@parcel/watcher@2.5.6`（`backend:'windows'` 钉死）主引擎 + `fs.watch recursive` 降级；ignore 语义 C++ 层 glob，no-glob 退路下沉子进程 JS 早退
- **进程隔离**：utilityProcess.fork + 看门狗（心跳 2s / 判挂 6s / 退避 / QUIESCED 熔断 / 崩溃签名 3221226505）+ seq 对账 + 指纹镜像 + recover 重放
- **复验地板**：InterestRevalidator（≤100 路径，5s stat-only）
- **RC-3 门控修复**：终态单调性备忘 + Promise.all + 1s 超时 + TTL + poison 三腿消灭
- **新增契约** `public/schema/ide_panel/host_protocol.schema.json`（s0601 MINOR，新文件自 1.0.0 冻结；**2026-09-11 s0601 MINOR 补口 → 1.1.0**，+`seed-fingerprint`/`expect-write` 两型，纯新增向后兼容，见 §MODIFIED Requirements）——**BREAKING 仅相对 v1/v2「零变更」承诺，既有 schema 零变更维持**
- **机制级修正四项**：N-1 溢出重订阅 / N-10 backend 钉死 / N-2 #250 fuzz / S-B7 回调防 napi_fatal
- **性能测量基建**：B-1 基线探针（sandbox）+ M1-M7 断言化阈值 + 红绿对照总表
- cherry 侧：idePanelIpc 瘦身 + watcher/client/ 六件 + gateState 旁路原地演进

## Impact

- 受影响 spec：**converge-s45-unified（S4.5）**——T16 残余四观察项 / T17 四场坐签 / T18 收口与本支线 G-7b **联合活测窗口合流**（见 Requirement: 联合活测合流），T18 锚点收口吸收本支线锚点闭合
- 受影响代码：`modules/模块9_IDE监视宿主/`（新建）；`cherry-studio-v1.9/src/main/services/idepanel/`；`public/schema/ide_panel/host_protocol.schema.json`（新增，s0601）；electron-builder/electron.vite 配置；`sandbox/f7_baseline_probe/`（新建，仓外）
- 冻结基线受影响条款（越界清单已经人类裁决）：E1.1/E1.4/依赖引入/E2.1·E12/C-越1~C-越5

## ADDED Requirements

### Requirement: 全局零卡顿（G0）
系统 SHALL 在任何文件系统噪声下保持主进程事件循环无阻塞：监视/过滤/去抖全部下移到 C++ 层或子进程，主进程仅消费薄帧。

#### Scenario: 全树噪声风暴
- **WHEN** 被监视树发生 10k 级文件变更风暴（含 node_modules 级噪声）
- **THEN** 主进程 loop delay p99 < 50ms（M3 绿档），getAppMetrics 归因主进程 CPU 增量 ≈0，IDE 面板开合保持「机械轨道抽屉」手感

#### Scenario: asar 陷阱文件存在
- **WHEN** 被监视树内存在 `.asar` 等 Electron 补丁敏感路径
- **THEN** 零 lstat 触及（C++ 层过滤前置），主进程零 Uncaught Exception

### Requirement: 性能评判方法论（基线—对照—裁决三线，显式量化）
系统 SHALL 以**同一台测量仪**给出优化效果的可量化判定，禁止凭自述或观感宣告性能闭合。

#### Scenario: 现状基线固定（B-1，实施第一步）
- **WHEN** G-0 开工前后（无依赖，停机窗口优先）
- **THEN** B-1 探针以同一脚本/同一工作树/同一测量代码顺序跑四配置：C0=chokidar 生产逐字参数（红锚本尊）、C1=chokidar 修好 ignore（隔离变量）、C2=fs.watch recursive、C3=@parcel/watcher；五项测量（M-a 挂载/M-b 初扫 loop delay/M-c 稳态 5min/M-d 帧延迟/M-e 10k 风暴）× 双树（真实树 34,936 文件 + 合成树风暴区）产出 JSONL + 四配置对照表；增强A §A1.4 预估表每条被实测替换或证伪

#### Scenario: 红绿对照评判（B6，验收形态）
- **WHEN** F7 实施完成
- **THEN** 同一探针重跑，产出红绿对照总表（七指标 M1-M7 × 红=B-1 C0/C1 实测 vs 绿=B6 实测，逐格并排）；**收益分账**：配置修复收益=C1−C0、引擎阶级收益=C3−C1，分开记账不得混同；每指标有红数字与绿数字，不接受只有绿数字的闭合

#### Scenario: M1-M7 三档阈值（断言化，非肉眼读日志）
- **WHEN** 任一指标测量产出
- **THEN** 按下表机械判定（阈值即 vitest 断言常数）：

| # | 指标 | 绿 | 黄 | 红 |
|---|------|----|----|----|
| M1 | 挂载耗时 | <50ms | 50-500ms | >500ms |
| M2 | 稳态归因 CPU | ==0（噪声带内） | <1% 单核 | ≥1% 持续 |
| M3 | event-loop delay p99 | <50ms | 50-200ms | >200ms 或任一 ≥1000ms 尖刺 |
| M4 | 帧到达延迟 p99 | <300ms | 300ms-1s | >1s |
| M5 | 风暴消化 | 消化<10s 且期间 M3<50ms 且收帧比≤2 | 任一越界 | M3>200ms 或收帧≈全量 |
| M6 | RSS 增量 | <500MB | 500MB-1GB | >1GB |
| M7 | 门控求值 | 桥死≤1.5s、桥活≤50ms | 1.5-3s | >3s |

- 标定依据逐条见增强A §A2.1（50ms=3 帧手感预算 / 2.05s 拒绝实测 / rss 基线×10 等），窗口常量集中 clocks.ts 单点

### Requirement: 不及预期分级请示线（显式人类裁决路径）
系统 SHALL 在性能不达预期时按分级决策树行动，禁止静默降级目标或静默追加方案外工作。

#### Scenario: 级 1——非核心指标黄档
- **WHEN** 任一非 G0 核心指标落黄档
- **THEN** 登记黄档清单（指标/实测值/黄档原因分析），V2 节点随红绿总表一并提交人类裁决放行与否

#### Scenario: 级 2——G0 核心指标（M3/M5）未达绿或任一指标红档
- **WHEN** V2 红绿对照判定出现该情形，**或联合活测期出现 G0 活体反例（任一场卡顿感）**
- **THEN** 按预设杠杆序逐档尝试（每档留实测证据）：①no-glob 退路下沉子进程 JS 早退 → ②窗口常量再标定（防抖窗/复验周期，clocks.ts 单点调）→ ③fs.watch 临时升主用 + parcel issue 上报；三档尽出仍不达 → **L3 AskUserQuestion**，选项 = 接受降级目标（修订 G0 量化口径，须人类批准）/ 追加奠基成本定向深挖（列明深挖方向与风险）/ 回退 G-0 冻结态维持现状

#### Scenario: 级 3——实测推翻选型预估阶级
- **WHEN** B-1 或 B6 实测与增强A §A1.4 预估阶级不符（如 C3 挂载 >1s、C3 风暴收帧≈全量）
- **THEN** **立即 L3 AskUserQuestion**（不等 V2）：这是对 δ 选型的对抗性发现，选项 = δ 选型维持（附证据反驳）/ 降级后端升主用 / 选型重审（回 s0102 层）

### Requirement: watcher 四职责零收窄（R1-R4）
系统 SHALL 保持全量监视语义：树变更事件、基线比对、权限门控输入、帧对渲染侧逐字同构，一项不缺。

#### Scenario: 真实变更可达
- **WHEN** 用户代码文件真实变更（含事件丢失场景）
- **THEN** 经事件通道或复验地板在约定窗口内反映到面板，D-1 断流差分绿

### Requirement: 子进程故障自愈
系统 SHALL 在子进程崩溃/挂死/溢出时自动检测、归因、重建，主进程不被传染。

#### Scenario: kill 子进程 / kill 主进程
- **WHEN** 子进程被 kill（含签名 3221226505）或主进程崩溃
- **THEN** 看门狗判挂窗口内检出 + getAppMetrics 归因 + 退避重建 + 指纹镜像 recover 重放；连续失败进 QUIESCED 熔断主进程照常；主进程崩溃时子进程 parentPort close 自退不留孤儿

### Requirement: 模块化解耦机械化
系统 SHALL 以静态断言钉死依赖 DAG：模块9↔模块8 零依赖边、host↔client 仅经 MessagePort、打点零侵入、watcherHost 入口 ≤100 行。

#### Scenario: 反向依赖引入
- **WHEN** 任何代码引入禁止反向边或业务分支内打点
- **THEN** 静态断言转红，禁止合流

### Requirement: 双形态等价
系统 SHALL 保证 UtilityProcessHost 与 InProcessHost 经同一 I2 接口行为等价，dev/生产双形态 fork 路径解析自检通过。

### Requirement: RC-3 门控止血
系统 SHALL 消除 gate 逐会话串行查询阻塞（52 会话 106.3s 实测），失败方向 fail-open，poison 三腿全灭。

> **现状标注（2026-09-14 实测对齐）**：本句「失败方向 fail-open」与实际实现**不一致**——`gateState.ts` 对
> 「不可达 / 异常 / 超时 / unknown」四态一律 **fail-closed（保守多锁）**，RC-3 变更档亦明写「谓词一字不改，
> E17.1 fail-closed 语义保持」「失效方向只能是短暂多锁（保守）」。**本句需求语义未被擅自改写**（改写＝迁就实现，
> 会抹掉暴露缺陷的原始要求）；分歧作为**待裁决项**登记 → [G-7b 联合活测记录 §七 D-2](file:///d:/eureka_agent/.trae/documents/20260914_模块0_F7G7b联合活测记录.md)。

#### Scenario: 查询端点拒绝
- **WHEN** kernel 端点连接拒绝（2.05s/次实测形态）
- **THEN** 门控 1s 超时内放行（M7 桥死档 ≤1.5s）

### Requirement: 联合活测合流（F7 验收 × S4.5 T16/T17/T18）
系统 SHALL 将 F7 人类活测与 S4.5 的活测链合并为**一次重启、一个窗口、三线证据**，不做两轮独立活测。

#### Scenario: 联合活测窗口（G-7b）
- **WHEN** G-7a 机械回归绿、四进程按 STARTUP.md 恢复
- **THEN** 单窗口顺序执行：①T16 残余四观察项清零（F6-γ/F5 委派区/F2 子断言/候选②——前置，先还清旧账）→ ②F7 验收五条（机械轨道抽屉/全局丝滑/治理链路照常/降级可见性/风暴体感）**编入 T17 场③ IDE 实证场**，且**场①②④ 全程兼作全局卡顿探针**（任何一场出现卡顿感即记 F7-G0 活体反例）→ ③T17 四场坐签照常 → 闭合登记合并：T16 闭合 → T17 闭合 → T18 收口吸收 F7 锚点闭合（变更文档状态机/拓扑终态/缝接表 v5 登记模块9——**缝接表为冻结真相源，该登记随 T18 提请人类授权留痕，按裁决点 5 先例**）
- **依据**：S4.5 spec §四 A 原则「设计缺陷由整体人类闭合活测终审」——「全局丝滑」的最佳测量场就是真实四场操作，而非无菌合成会话；一次重启避免双线作战
- **现状（2026-09-14 04:0x）**：**窗口已启动并完成首轮三段（R1）+ 缺陷修复轮（R2）**——G-7a 恢复后 3/4 子项闭合；此前阻塞本窗口的 renderer OOM 崩溃已定位并修复（根因 = React 19 dev 埋点 `performance.measure` 无界累积，修复 A+C 红绿对照验证；见 [变更文档](file:///d:/eureka_agent/.trae/documents/20260914_模块0_OOM消融测量方法修复.md)）。**执行进展**：窗口于 02:11 启动 → 段1（机械轨道抽屉/全局丝滑）重测通过（无 `reason:oom`）→ 段2 风暴体感 ✅ → 段3 降级可见性首轮暴露**结构性缺口 D-1**（子→主无订阅 / 主→渲染无通道 / 渲染无降级面三层皆缺）→ **R2 三层补齐 + 真机兑现**（面板时间线「watcher 子进程不可用，自动恢复中」→「watcher 已恢复」）；同轮修复 **D-2 面板编辑永久锁**（按 `error.code` 分流 + 上游同步分流 + OV-1 补修）。**GN-004 = CAUTION-PASS（无 SOFT_BLOCK）**。本 Scenario 的判据与合流口径**不变**；**下一步 = T16 残余四观察项显式归零 → T17 四场坐签 → T18 收口**（D-3 已按人类裁定登记为覆盖缺口、不重跑；D-4/D-5 保留登记）。证据 → [G-7b 联合活测记录](file:///d:/eureka_agent/.trae/documents/20260914_模块0_F7G7b联合活测记录.md)。
- **人类裁定（2026-09-14 13:3x，R3 环境重启与 OV-1 补修复验之后）**：**暂当 F7 完毕**（柱线收束，dev-only 尾桩保留）——「丝滑流畅 + 三次主动杀进程自愈」经人类多轮活测；**待观察项记「未证伪」即可，不阻断收束**；**V4 = 维持现状（不改）**；**回归 S4.5 继续下一步活测**。**F7 验收五条：1/2/4/5 已证；第 3 条「治理链路照常」= 唯一遗留显著项，其内容即 T17 场①**（故无独立 F7 动作）。**V3 不自本裁定免签**——四场坐签仍为出口判据。裁定留痕与未闭合清单 → 记录档 §十一。

## MODIFIED Requirements

### Requirement: O-3 登记（工程目录拓扑模块8 行）
原「主进程 idepanel 服务层留驻 cherry」修订为：watcher 子系统析出为模块9；cherry 保留 client/ + 瘦身 idePanelIpc + 旁路 gateState。**Reason**：Q1 人类裁决。**Migration**：G-0 落盘拓扑修订 + s0301 生成模块9 AGENTS.md。

### Requirement: 公共契约零变更承诺（v1/v2）
修订为：新增 host_protocol 一份（MINOR，纯新增向后兼容）；既有 schema 零变更维持。**Reason**：Q2 人类裁决。**Migration**：s0601 流程，V0.5 冻结检查点。

## REMOVED Requirements

### Requirement: 主进程 chokidar 全树监视
**Reason**：string ignore 死参数 + lstat 先于过滤，两大缺陷结构性不可配置修复（三次独立验证）。
**Migration**：chokidar 依赖处置 B2/B6 登记后移除；既有 155 项测试复跑零劣化。
