# 归档 08 — converge-s45-unified 三件套过程叙事（2026-10-13 spec 收敛批抽离）

> **来源三件套**：`.trae/specs/converge-s45-unified/spec.md` / `tasks.md` / `checklist.md`
> **改前快照**：`.trae/documents/archive/assets/spec/20261013_S4.5spec收敛_改前快照/converge-s45-unified/`（含 `_SHA256_manifest.json`）
> **抽离时点 SHA256 前 16**：spec.md = 5BBD75863DE5814D ｜ tasks.md = 9EDED2B2B773CD90 ｜ checklist.md = 2087004ED06CA467
> **抽离日期**：2026-10-13
> **保真声明**：以下正文为改前原文的**程序化 verbatim 提取**（按整行段搬移，未改写、未删字、未补字）；每节附片段字符数与 `sha256[:12]` 可复核。
> **回滚指针**：① 上列改前快照目录（逐字节原稿）；② 本档正文逐段即原稿。
> **关联**：`.trae/documents/20261013_模块0_S4.5闭合登记与锚点净化.md`（S4.5 闭合登记与锚点净化批留痕）。

---

## §1 spec.md 标题下修订记录 v1~v3（原文）

> 来源：`spec.md` ｜ 原行段：L3-L7 ｜ 字符数：1343 ｜ sha256[:12]：`f7785ad90a8c`

~~~text
> **修订记录 v1（2026-08-31）**：首次撰写。依据：2026-08-31 U6 缺口事件人类裁决（八项，见 §〇）、[冻结方案（四端幂等性）](file:///d:/eureka_agent/.trae/documents/20260831_模块0_四端幂等性设计勘察与增强方案.md)、[S阶段缝接表](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) S4 行、[S3a 现行规格](file:///d:/eureka_agent/.trae/specs/converge-s3a-runtime/spec.md)（继承标记）、[S3b spec v4 冻结](file:///d:/eureka_agent/.trae/specs/s3b-independent-review/spec.md)、[支线 spec 冻结被吸收](file:///d:/eureka_agent/.trae/specs/s3b-idempotency-branch/spec.md)、[AGENTS.md §4.11 奠基性构筑权衡](file:///d:/eureka_agent/AGENTS.md)、[VSCode 三仓刺探结论](file:///d:/eureka_agent/.trae/documents/20260803_工程预思考_三仓Node对齐刺探结论.md)。
>
> **修订记录 v2（2026-09-01）**：人类对 v1 三件套提批给出修正意见，本版落实两处结构性修正——① **IDE/VSCode 侧从「实施期再勘察裁决」升格为「spec 阶段设计冻结」**：新增 T12《IDE 集成设计书》冻结 [V]，把 VSCode 通讯契约、人机协同交互面（资源拉入/行选中拉入/对话流跳转/coding 实时追踪）、第五异步端幂等全部在批准前设计定稿（人类列出的七项为下限，执行者须以「完整人机协同 agent 系统」口径主动补全，见 §三 T12 / §四 B 新增裁决点 4）；② **人类闭合活测 case 规划前置**：§四 A 由三场扩为四场（新增场④ 人机协同场），每场每案绑定「设计对应点 + 易翻车点 + 通过判据」，case 明细在本 spec 冻结而非留到执行期补。其余冻结前提（裁决八条、原子批、闭合等价）不变。
>
> **修订记录 v3（2026-09-01，批准时裁定落盘）**：人类批准 v2 并对 §四 B 五裁决点完成裁定（裁定全文见 §四 B 表后「裁定结果」）。结构性变化一处——**裁决点 3 裁定 P4 并入 S4.5**（未采纳「维持除籍」建议）：新增 **T10.5「P4 进程内存态恢复语义」**（原子批后独立任务，T10 与 T11 之间），闭合等价 (a) 与门槛 G2 相应扩展（见 §〇「S4.5 闭合意味着什么」与 §四 G2）。其余四项按建议裁定：F-H 吸收进 T7（按 2026-08-29 五条设计原则一次建全）；F-F 选型并入 T6；④-5/④-6 纳入闭合硬门槛；授权缝接表 S4.5 行随 v2 口径修订（T18 收口时产生 v5）。
~~~

## §2 spec.md §八(1) 工程过程（原文）

> 来源：`spec.md` ｜ 原行段：L275-L275 ｜ 字符数：1252 ｜ sha256[:12]：`3f18a58e7e88`

~~~text
- (1) 工程过程：v1 撰写（2026-08-31）→ GN-004 T1 初审+复审 → v2 修订（人类修正意见）→ v2 初审+复审 → **2026-09-01 人类批准 v2 + 五裁决点裁定 → v3 落盘** → T1 契约冻结（09-01）→ 原子批 T2-T11+T10.5（09-01~09-02）→ T12 设计书 v2/v2.1 冻结（09-02）→ T13/T14（09-02~09-03）→ T14.5 模块8 收敛（09-03）→ T15 视觉区隔（09-03）→ **17 task GN-004 二次现状对齐审查 17/17 CAUTION-PASS（09-03 深夜）** → 锚点阶段性优化（09-04，§七 历史审查全文归档 + 本节对齐）→ **T16 后半段（09-04~09-06）**：④-c 实质 PASS / ④-d 段一 allow 侧活体过 / 段二 deny 侧 r4 物理闸门闭合 / 16.2 红线七项未触发 / GN-004 补审 / 三条挂账事务 human_rejected 收口 → **T16 活体窗口开工即爆发 F7** → 人类裁决独立立项 **F7 支线**（watcher 第一性原理极致优化）→ 走完 s0101→s0102 四方案→s0103→定稿 v3 + GN-004 复审 → 人类批准 [V0] → **G-0~G-5 全闭合（2026-09-11）**（含 G-4 前置契约补口 host_protocol 1.1.0；生产缺省切 `UtilityProcessHost`）→ **G-6a 压测电池闭合 → G-6b 红绿对照总表闭合并通过 V2（2026-09-12）** → **G-7a 机械回归暂停（人类 09-12 指示）→ 09-13 人类解除并恢复执行、3/4 子项闭合** → 测试项 #1（T16 残余四观察项）通过；测试项 #2 段 1 触发 **renderer OOM 崩溃**（09-13 立项）→ **09-14 01:40 定位并修复（A+C：根因 = React 19 dev 埋点 `performance.measure` 无界累积；见 [变更文档](file:///d:/eureka_agent/.trae/documents/20260914_模块0_OOM消融测量方法修复.md)）** → **G-7b 联合活测窗口启动（09-14 02:11）**：段1（机械轨道抽屉/全局丝滑）重测 / 段2 风暴体感 / 段3 降级可见性 → 暴露 **D-1**（降级不可见，结构性：子→主/主→渲染/渲染三层皆缺）与 **D-2**（面板编辑永久锁：`ok:false` 与 `unknown` 混同判不可达）→ **R2 修复并验证**（D-1 三层补齐 + D-2 按 `error.code` 分流；GN-004 CAUTION-PASS，OV-1 补修）。
~~~

## §3 spec.md §八(2) 交接状态（原文）

> 来源：`spec.md` ｜ 原行段：L276-L276 ｜ 字符数：791 ｜ sha256[:12]：`c495278a67d3`

~~~text
- (2) 交接状态：T1-T15（含 T10.5/T14.5）**全部已闭合**；**T16 静态部分已收口**（16.1 ④-c/④-d 探针 [x] + 16.2 红线七项 [x]；16.3 F 系列收口—静态部分过、活体观察项挂起）；**F7 支线 G-0~G-6b 全闭合且 G-6b 已通过 V2**（2026-09-12）；**G-7a 机械回归：09-13 恢复执行、3/4 子项闭合**（四套件零劣化 / s0402 三重闸门 / 五类对抗用例入库；④ app.log 尖刺扫描按人类裁定登记为「未证伪的持续观察项」）。**当前断点 = G-7b 联合活测窗口 [V3]（已于 2026-09-14 02:11 启动，R1 三段完成 + R2 两缺陷修复）**——与 T16 残余四观察项清零 + T17 四场坐签合并为「一次重启、一个窗口、三线证据」（口径见 `.trae/specs/f7-watcher-optimization/spec.md` §七 Requirement「联合活测合流」+ `tasks.md` Task 7b）。**【口径更正登记（2026-10-05）】**：本段「当前断点 = G-7b 联合活测窗口 [V3]」为 **2026-09-14 旧口径、保留为历史引文**；现行 = G-7b 已随 F7「暂当完毕」处置、**T17 四场坐签已由 f13 支线机械活测承载并于 2026-09-30 收口**（本文件 checklist §三 已载「F13 机械替代口径 2026-09-30」）；下一断点 = **T18 收口 [V]**（且 2026-10-05 新增 S4.5 收敛 task `converge-s45-render-alignment` = 已批准·未启动，见 `current-note.md` 路由表）。
~~~

## §4 spec.md §八(3) 最终结果 + 口径追加 2026-10-07（原文）

> 来源：`spec.md` ｜ 原行段：L277-L278 ｜ 字符数：1207 ｜ sha256[:12]：`abeaa9541442`

~~~text
- (3) 最终结果：**S4.5 段**回归终值 modules 874+14sub / main 1131+8skip+1error（T-13 挂账）/ renderer 3131+23skip / browser 66 / integration 12 / 模块8 52（数字链经 17 份二次审查独立验算自洽）；**F7 段终值**：模块9 32 files/203 passed+2 skipped + typecheck/build 绿；cherry idepanel 18 files/219 passed（零劣化）；七指标红绿对照总表 6 绿 + M7 黄（已获人类 V2 批准通过，M7 维持黄档）；观察项 A-F 归集 T18 收口批处置（清单见 §七 末条）；T16 残余四观察项与 F7 验收五条合并于 G-7b 联合活测窗口——**窗口已启动（09-14 02:11）、R1 三段完成、R2 修复 D-1/D-2 两缺陷（GN-004 CAUTION-PASS）**；**待 T16 残余四观察项显式归零 → T17 四场坐签 → T18 收口（未闭合）**。
- **(口径追加 2026-10-07 · T18 收口范围)**：2026-10-05 新增的 S4.5 收敛 task `converge-s45-render-alignment` 已进入执行——支线 **F16\~F22**；**F22 = 跨支线协同纪律（Skill `cross-branch-coordination`）于 2026-10-07 立项**（`.trae/specs/f22-cross-branch-coordination/`）。**其支线闭合态须纳入 T18 收口**（见本目录 `tasks.md` T18.4 + `checklist.md` §四）；F22 未闭合则 T18 不得宣告整体收口。**【F22 闭合登记（2026-10-07）】F22 已于 2026-10-07 闭合**（skill v1.1 + 打包可复现 + 四闸门警示放行 + 三处终态登记；残留 G-8~G-13 低）——**T18.4 吸收条件已满足**。〔**状态更正（2026-10-08）**：F22 = 未闭合——FA-2 并行集群协调实测终裁不通过（skill 零触达等；故事 = `.trae/documents/20261008_模块0_并行集群协调实测故事.md`）⇒ **T18.4 吸收条件回到「不满足」**；上句降为历史引文〕〔**闭合裁决（2026-10-08）**：F22 = 已闭合（理由 = 暂无法证伪 + 基本行为纪律符合基本意图；分级 = 行为面初步达成 / 传染性未验证·携带 → `HISTORY.md`）⇒ **T18.4 吸收条件回到「满足」**；上句为闭合前历史〕
~~~

## §5 spec.md 压缩弃取原文（§〇 裁决记录 L21-28 + §七 归档口径 L253 + §七 二次审查行 L268）

> 来源：`spec.md` ｜ 原行段：— ｜ 字符数：1386 ｜ sha256[:12]：`670ab81f1f11`

~~~text
1. **U6 为唯一人机信号网关**：`governance_question` 工具卡通道迁入 U6，双轨制终结（不允许"显式声明双轨"的权宜——奠基期不以补丁为前提）。
2. **支线 Task 4-10 继续执行**（转籍为本 spec 子任务），验收标准改为「S4.5 统一通道下的幂等」。
3. **S4.5 闭合 = 幂等支线 + S3a + S3b 闭合完全等价 + 除 S5 外完整可用 agent 系统**（含 VSCode 合并问题）。
4. **整体工程原则**：这几个事项本质非割裂，从一开始不应简单模块化独立验收——局部机械化冒烟仅作前置闸门，**设计缺陷由整体人类闭合活测终审**；单次里程碑跨度变大的代价已知并接受。
5. **S3a 已闭合证据（请示卡链路）失效重建是已知代价**，在奠基性构筑背景下不值一提；请示卡全链路在统一通道下重验。
6. **原子批回退半径变大已知并接受**；本 spec 按扩大原子批重新设计每 task 独立验证点与回退锚点。
7. **锚点密度高于既往阶段**：大跨度里程碑的断点续传依赖密集三段交接（每 task 闭合即更新 current-note 七字段 + 台账 + 三件套勾选）。
8. **三处 spec 状态标记**（S3a 继承标记 / S3b v4 冻结 / 支线被吸收）已落盘；奠基性构筑权衡已写入 AGENTS.md §4.11。

> **归档口径（2026-09-04 立，2026-09-12 扩充）**：T1/T12/T13/T14/T14.5 各次审查**全文**已抽离至 [20260904_模块0_S4.5GN004审查记录归档.md](file:///d:/eureka_agent/.trae/documents/20260904_模块0_S4.5GN004审查记录归档.md)（原文保真）；**末条「全 task 二次审查汇总」全文亦于 2026-09-12 抽离**至 [archive/anchors/spec/01_S4.5GN004审查.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/01_S4.5GN004审查.md)。本节至此仅保留各行**一行摘要**；结论等级、裁决结果、未闭合观察项归集（A-F→T18）在摘要中完整保留，细节回溯走归档。

- **S4.5 全 task 二次审查·现状对齐（2026-09-03 深夜，17 个 task 各一个独立 GN-004）**：**17/17 全部警示放行（CAUTION-PASS，零阻断、零 SOFT_BLOCK）**——判定「T1-T15 十七个 task 闭合现状对齐全部成立；原子批『列批后 GN-004 审查』台账承诺（T2-T11 十行）全额兑现」。**跨报告观察项 A-F 归集 T18 收口批统一处置（未闭合，仍在案）**。逐项结论与处置原文（原文保真）→ [archive/anchors/spec/01_S4.5GN004审查.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/01_S4.5GN004审查.md)。
~~~

## §6 tasks.md §任务列表 原文（压缩前；含 T8 注记 / T14 行 / T16-T18 块）

> 来源：`tasks.md` ｜ 原行段：L13-L162 ｜ 字符数：12266 ｜ sha256[:12]：`333c5f4e57c7`

~~~text
- [x] **T1：U6 信号契约设计定稿 + 现状勘察汇总【[V] s0601 契约冻结】**（2026-09-01 闭合：契约 2.0.0 经 GN-004 初审阻断→修正→复审 CAUTION-PASS + 人类批准冻结，pyi + CHANGELOG 落盘 public/；关键决策：permission ask 姊妹通道同迁 U6；B8 生产未接线 → T6 补接）
  - [x] 1.1 U6 契约升级设计：notify 真呈现 / ask_user 阻塞式结构化裁决 / UI 信号 schema（四类枚举）
  - [x] 1.2 U6 存量消费方清单勘察，影响面评估全覆盖
  - [x] 1.3 governance_question 迁移面清单（全链逐点）
  - [x] 1.4 工作台四要素现状勘察
  - [x] 1.5 s0601 → GN-004 → 人类批准冻结
  - **闭合判据**：契约冻结（人类批准）✓；迁移面清单穷尽 ✓；勘察落盘 ✓（20260901_模块6_U6契约升级设计与迁移面勘察.md + 20260901_模块0_工作台四要素现状勘察.md）

- [x] **T2：B1 P0-2 registerChildSession 幂等化 + P0-3 阶段 1 灰度计数【原子批】**（2026-09-01 闭合：4 红+1 守卫绿 → 定向 28 绿；main 941/8/0 = +5 精确）
  - [x] 2.1 先红：同 childKernelSessionId 两次注册 → 两行（红锚 SessionService.test + timing.test）
  - [x] 2.2 P0-2：insert 前查重 + UNIQUE 冲突兜底重查（UNIQUE 落库待 T4）
  - [x] 2.3 P0-3 阶段 1：解析失败 error 日志 + 计数落盘、行为不变
  - [x] 2.4 转绿 + main 回归（pnpm）
  - **闭合判据**：先红转绿 ✓；main 回归无损 ✓（20260901_模块0_P0幂等化与灰度计数.md）

- [x] **T3：B2 P1 事件归属寻址全条款【原子批】**（2026-09-01 闭合：双侧红锚 → PY 11 + TS 三族全绿；modules 827+14sub / main 947+8；timing.test.ts 重建事故已恢复并核验）
  - [x] 3.1 先红：广播到两父上下文 → 各自具现（spy 2 calls 实锤）
  - [x] 3.2 P1-1：生产侧载荷注入 sessionID；治理事件广播分支关闭（注入键自然关闭+钉子用例）
  - [x] 3.3 P1-3：桥接 session_id 注入载荷
  - [x] 3.4 P1-2：消费侧归属断言（turn + relay）
  - [x] 3.5 P1-4：缺键过渡语义（透传 fail-open / 具现 fail-closed + warn）
  - [x] 3.6 H2：finish 归属断言随批闭合
  - [x] 3.7 转绿 + 双侧重放 + 双端回归
  - **闭合判据**：仅真父具现 ✓；fail-closed 有 warn 证据 ✓；双端回归无损 ✓（20260901_模块0_P1事件归属寻址.md）

- [x] **T4：B3 P0-1 data_0005 迁移【原子批；s0401】**（2026-09-01 闭合：3 对脏行合并 152→149、消息守恒、回滚演练 PASS、快照 MD5 一致；main 958/8/0 = +11）
  - [x] 4.1 迁移前 DB 快照（snapshots/agents_pre_data0005_20260901_173208.db）
  - [x] 4.2 UNIQUE 部分索引 + 脚本幂等可重入
  - [x] 4.3 脏行合并：引用勘察→定主行→外键重指→删除 + 渲染层缓存失效重建
  - [x] 4.4 守恒断言 + 留痕 + 重指核验
  - [x] 4.5 回滚演练（副本 ROLLBACK_VERIFY_RESULT=PASS）
  - **闭合判据**：全过 ✓（20260901_模块0_data0005迁移.md）

- [x] **T5：B5 P0-4 废除登记失败回退两处【原子批】**（2026-09-01 闭合：红 3→绿 24；grep 零残留；main 961/8/0 = +3）
  - [x] 5.1 废除两形态（两轮 grep 零命中）
  - [x] 5.2 登记失败路径显式报错（3 用例）
  - **闭合判据**：测试通过 ✓；main 回归无损 ✓（20260901_模块0_P0-4废除登记回退.md）

- [x] **T6：A1 U6→UI 投递链路【原子批】**（2026-09-01 闭合：U6 publish 升级 + 桥接四点接线（含 B8 补接）+ TS 双接入点 + u6Signal store；**F-F 选型留痕=复用待投队列**；modules 857+14sub / main 964+8 / renderer 定向绿）
  - [x] 6.1 桥接侧 U6 信号投递（F-F 选型+理由+钉子测试落变更文档 §2.4）
  - [x] 6.2 主进程订阅分发（GlobalEventStream 同构复用；信封 u6_signal.v2.published）
  - [x] 6.3 渲染层 store（signal_id 去重 + 四桶）
  - [x] 6.4 链路单测 + 契约测试（test_u6 53 passed）
  - **闭合判据**：单测绿 ✓；信号四端贯通 ✓（20260901_模块6_U6投递链路.md）

- [x] **T7：A2 U6 真升级【原子批】**（2026-09-01 闭合：ask_user 真阻塞+幂等 resolve；notify→toast 桥+治理状态条；U6QuestionCard + F-H 裁决中心五原则逐条落地；modules 864+14sub / main 964+8 / renderer-browser 28；test_u6 GBK 事故已闭环）
  - [x] 7.1 notify 真升级（L2/L3 真呈现）
  - [x] 7.2 ask_user 阻塞式结构化裁决界面（question_id 由 U6 入口生成——T1 复审 O-2 口径）
  - [x] 7.3 F-H 裁决中心吸收落地（裁决点 1，五原则一次建全）
  - [x] 7.4 U6 单测 + 渲染层请示交互 + 裁决中心双向同步测试（test_u6 60 passed）
  - **闭合判据**：全绿 ✓（20260901_模块6_U6真升级与裁决中心.md）

- [x] **T8：A3+A4 governance_question 迁入 U6 + awaiting_human UI 可见【原子批；s0402】**（2026-09-01 闭合：生产侧改道 U6 question_card + awaiting_human 四时点结构化 + 渲染层旧链全删 + 回传五键寻址；grep 六项+B8 零残留；两轮网络中断恢复；modules 867+14sub / main 970+8；三重闸门 ✅ frontend_gate_T8_20260901_2118/）
  - [x] 8.1 生产侧改道 U6 出口
  - [x] 8.2 请示卡数据源切 U6 信号流
  - [x] 8.3 决策回传链路对齐（→ U6 → 桥接 → Madoka）
  - [x] 8.4 awaiting_human 状态呈现接通
  - [x] 8.5 旧通道 grep 零残留 + 三重闸门证据落盘
  - **闭合判据**：全链路绿 ✓；零残留 ✓；闸门证据 ✓（20260901_模块0_请示卡迁入U6与awaiting.md）

> **【T6-T8 声明修正注记（2026-09-06，GN-004 补审 CAUTION-PASS 后落盘，L144 闭合判据要求】】** T6/T7/T8 的「UI 可见可交互」闭合声明（09-01）建立在机械化测试+模拟链路口径上；2026-09-04 ④-c r5 / 09-05 ④-d r2 真实 dev 链路活测暴露 F1-F6 六项反证（F1 请示卡跨会话驻留 / F2 kernel 侧回合 GUI 不可见 / F3 治理子会话零具现 / F4 终态不消散 / F5 委派区不显示 / F6 IDE 面板入口）。F 系列已全部修复+回归无损；活体恢复状态（GN-004 09-06 独立核验）：F1/F3/F4 活体过，F2「回传实时可见」子断言与 F5「委派区条目+点入」活体当前不可判定（观察项 O-1/O-2/O-4，纳入 T17 场④ 判据逐项闭环）。原行文保留不改写；过程痕迹见 current-note「F 系列断面」+ GN-004 补审记录（对象一 CAUTION-PASS）。

- [x] **T9：B4 P3 F-N 渲染层反应式幂等【原子批；s0402】**（2026-09-02 闭合：先红 4/4 行为级红（自激 50 次实测）→ 转绿 4/4；renderer 3118 无劣化；证据 frontend_gate_T9_20260902_0003/）
  - [x] 9.1 先红：GetHistory 计数断言（红 ≥20/min → 阈值 ≤2/min/topic）
  - [x] 9.2-9.4 P3-1 deps 标量化 / P3-2 定序 / P3-3 置脏边沿化
  - [x] 9.5 转绿 + 三重闸门（Test1/2/3 全绿）
  - **闭合判据**：先红转绿 ✓；回归无损 ✓；闸门证据 ✓（20260901_模块0_P3渲染层反应式幂等.md）

- [x] **T10：B6 重喂 UX 显式标记【原子批；s0402】**（2026-09-02 闭合：AwaitingElsewhereBanner + 单一来源折叠；先红后绿 15/15；renderer 3126 精确对齐；证据 frontend_gate_T10_20260902_0055/）
  - [x] 10.1 阻塞中会话另开会话显式标记
  - [x] 10.2 renderer 测试 + 三重闸门
  - **闭合判据**：绿 ✓；闸门证据 ✓（20260902_模块0_重喂UX显式标记.md）

- [x] **T10.5：P4 进程内存态恢复语义【v3 裁定并入；批后独立任务】**（2026-09-02 闭合：三子项先红（6 锚含重启模拟双拉起实锤）后绿（11）；modules 874+14sub / main 974+8skip+1error；证据 p4_gate_T10.5_20260902_0116/；保守路径=显式失效）
  - [x] 10.5.1 relay 条目注销 API（deleteSession→relay 注销，消幽灵父消费）
  - [x] 10.5.2 recovery_required 续跑/收口（失败关闭语义唯一出口）
  - [x] 10.5.3 内存态持久化或显式失效（_PROCESS_STARTED_AT 代际锚）
  - [x] 10.5.4 回归对账（modules +7 / main +4 精确）
  - **闭合判据**：三子项绿 ✓；重启模拟无双拉起/双投递 ✓；回归无损 ✓（20260902_模块0_P4进程内存态恢复语义.md）

- [x] **T11：B7 插桩移除 + 四套件回归对账**（2026-09-02 闭合：`[INST-F-` 7 处 + 7777 debug-point 全移除、双仓 grep 零残留；第 4 处置脏点边沿化；四套件与链式基线精确一致（modules 874 / main 974+8skip+1error / renderer 3126 / integration 12）；证据 t11_regression_20260902_0136/；超清单 7777/7778 段 4 处登记待裁决；变更文档 20260902_模块0_B7插桩移除与四套件对账.md）
  - [x] 11.1 插桩全移除（含 T8/T9 两处挂账随批交付）
  - [x] 11.2 四套件回归（括注：行内旧基线数字为 spec 冻结时点值，对账按链式最新口径执行）
  - **闭合判据**：零命中 ✓；回归无劣化 ✓

- [x] **T12：C0《IDE 集成设计书》设计定稿 + 冻结【[V]】**（2026-09-02 闭合：双重闸门全过——闸门 1 v2 全文 + v2.1 增量复审均 CAUTION-PASS；闸门 2 人类批准冻结。冻结基线 = 20260902_模块0_IDE集成设计书_v2.md；19 要素全决策；O-7 边界已向人类点明）
  - [x] 12.1 勘察补强（两路线复核 + E3-E7 支撑度盘点；20260902_模块0_IDE集成设计T12勘察补强.md）
  - [x] 12.2 要素表 E1-E7 逐项定稿（v1 草案 §二；v2 §三 进程内语义重写）
  - [x] 12.3 E8+ 主动补全（v2 19 项：实施 16/不做 2/不适用 1）
  - [x] 12.4 每要素选型+接口签名+验收口径+易翻车点；活测案 ④-8/9/10 联动补入
  - [x] 12.6 v2 整体重写（人类路线裁决 C1：Monaco 套壳面板嵌入 Cherry + E17 门控；R1-R7 留痕设计书 §1.6）
  - [x] 12.7 v2.1 增量修订（人类裁决 R8：E6 升双档流式 + follow 谓词 + xterm.js 终端区）
  - [x] 12.5 [V] 双重闸门（闸门 1 两轮 CAUTION-PASS + 闸门 2 人类批准冻结，2026-09-02）
  - **闭合判据**：设计书落盘 ✓；要素全决策 ✓；活测案补齐 ✓；双重闸门 ✓

- [x] **T13：C1 工作台形态落地（按 T12 冻结稿；v2 载体统一=IDE 面板同窗）**（2026-09-02 闭合：四要素 + E1 IPC 最小集 + E2 指纹闸门；GN-004 CAUTION-PASS + M-1 修复复绿 20/20×2；main 994=974+20 / renderer 3126 / browser 49；证据 frontend_gate_T13_0414/ + 20260902_模块0_C1工作台面板落地.md）
  - [x] 13.1 diff 面板（FileDiff 独立面板）
  - [x] 13.2 文件树 + 受影响标记（antd Tree 多 root 骨架）
  - [x] 13.3 终端面板（TerminalOutput + 三态折叠）
  - [x] 13.4 状态面板（u6Signal store + awaiting + 锁态占位）
  - [x] 13.5 EC-7 请示四要素同屏冒烟（截图 + 内容相关核验，browser 6/6）
  - **闭合判据**：同屏可见且内容相关 ✓；闸门证据 ✓

- [x] **T14：C2 人机协同交互面落地（按 T12 冻结稿）**（2026-09-03 闭合：契约 1.0.0 冻结 public/schema/ide_panel/ [V] → Batch 2 主进程（E17 门控/E18 基线/E19 搜索/E6 聚合器）→ Batch 3 渲染层九项（中断恢复+主线程亲跑背书）→ Batch 4 E7 对抗 20 用例+真红 T14B4-D1 修复 → 收尾批 GN-004 CAUTION-PASS + O-3/O-4 人类裁决 A/A（saveAllDirty 补实现）+ 四套件终对账零损（main 1131 / renderer 3174+21skip / browser 64 / modules 874 / integration 12）。施工聚合点 20260902_模块0_C2人机协同交互面落地.md；变更文档五份）
  - [x] 14.1 E3 资源管理器→聊天框（DroppedRef chip + sendMessage 拼接）
  - [x] 14.2 E4 行选中→聊天框（六判据 fnv1a32+原子提取）
  - [x] 14.3 E5 对话流→IDE 跳转（nonce 化+三态降级）
  - [x] 14.4 E6 coding 实时追踪（聚合器双源去重 + follow/流式/xterm）
  - [x] 14.5 E7 第五端幂等（baseHash 双闸门 + 对抗四组 + saveAllDirty）
  - [x] 14.6 E1/E2 落地核验（契约测试 61 断言 + 指纹闸门消费）
  - [x] 14.7 E8+ 按冻结稿实施（E8/E9/E14/E17/E18/E19 + 载体裁决三项）
  - [x] 14.8 前置测试+演示证据（口径：E5/E6/E7 截图 5 张，E3/E4/E8/E9/E14 由 browser 断言承载，演示融入 T17）
  - **闭合判据**：全过 ✓——**T14 闭合（2026-09-03）**

- [x] **T14.5：模块8_IDE协同面——前端 UI 资产收敛与 V7 边界登记【2026-09-03 人类裁决新增】**（2026-09-03 闭合：独立构建链（@eureka/ide-panel@1.0.0，react externalize）+ 资产整体迁入 + cherry 薄挂点零残留 + 回归零损（模块8 48/48；renderer 3126=3174-48 精确）+ GN-004 CAUTION-PASS；变更文档 20260903_模块8_IDE协同面资产收敛.md）
  - **起因**：monaco/idepanel 嵌入 cherry 上游仓属方向漂移；裁定：前端解耦=做，核侧抽象=V7 范畴锁死不解耦
  - [x] 14.5.1 模块8 壳 + 独立构建链（d.ts + worker chunk）
  - [x] 14.5.2 前端资产迁移（14 组件+store+refChip+monacoLoader+词表+13 类型）
  - [x] 14.5.3 cherry 薄挂点切换（vite alias + Dock 入口 + 依赖移除）
  - [x] 14.5.4 锚点整体对齐（拓扑/AGENTS/spec/note 四处）
  - [x] 14.5.5 回归与验证 + GN-004 交付前审查
  - **核侧冻结登记（V7 范畴）**：三处耦合点显式登记不解耦
  - **闭合判据**：全过 ✓
  - **BREAKING**：cherry 渲染进程经 vite alias 消费模块8 dist；cherry 不再持有 monaco/xterm

- [x] **T15：C3 治理渲染视觉区隔**（2026-09-03 闭合：模块8 governance.ts 统一视觉语言 + cherry 七治理组件挂接 + 3 新测试；subagent 网络中断后主线程恢复收尾；三重闸门 Test1(52+5/8)→Test2(renderer 3131 零损)→Test3(browser 66 零损) 全绿 + 2 截图；证据 frontend_gate_T15_20260903/；变更文档 20260903_模块8_治理渲染视觉区隔.md）
  - [x] 15.1 治理块与工作区视觉可区分（含真实数据密度核验，承接场③ 案③-3）
  - **闭合判据**：截图证据 ✓；闸门适用部分全过 ✓

- [ ] **T16：D S3b 残余——④-c/④-d 探针 + 7.2 红线核对 + F 系列收口**
  - [x] 16.1 ④-c 探针（Geass 写 .anchors/ deny）+ ④-d 探针（Homura 写 public/ deny），统一通道下执行（④-c r5 实质 PASS 09-04；④-d 段一 allow 侧活体过 09-05 22:26 + 段二 deny 侧 r4 物理闸门闭合 09-06，变更文档 20260905_模块0_4d段二deny侧探针设计修复与重测.md）
  - [x] 16.2 红线七项核对（S3b checklist 红线 + 支线红线承袭）——09-06 核对全未触发（红线6 三族权限边界活体证据=四探针全过）
  - [ ] 16.3 F 系列呈现层缺陷收口（F1-F6 修复+测试全部完成；活体 F1/F3/F4 过、F2 子断言/F5 委派区/F6 成因待 dev GUI 观察（GN-004 补审 O-1/O-2/O-4），与候选②「主线程卡住」合并观察窗口；**该窗口随 F7 G-7b 联合活测恢复**——F7 已修 watcher 卡死根因，F7 验收五条编入 T17 场③，见 `.trae/specs/f7-watcher-optimization/spec.md` §七「联合活测合流」）。**现状（2026-09-14）**：T16 残余四观察项（测试项 #1）**已通过**；测试项 #2 段 1 曾触发 renderer OOM 崩溃——已定位并修复（根因 = React 19 dev 埋点 `performance.measure` 无界累积；见 [变更文档](file:///d:/eureka_agent/.trae/documents/20260914_模块0_OOM消融测量方法修复.md)），**窗口阻塞已解除，G-7b 联合活测窗口已于 2026-09-14 02:11 启动**——段1/段2/段3 全跑完，**R2 修复两缺陷（D-1 降级不可见 / D-2 面板编辑永久锁，含 OV-1 补修）并验证**，GN-004 = CAUTION-PASS（无 SOFT_BLOCK）。**待 T17 场④一并显式归零后闭合 16.3** **（2026-10-13 收口）**：F 系列残余四项（F2 子断言 / F5 委派区 / F6 成因 / 候选②）随 f13 案卷与 S4.5 闭合残余维持登记，不阻塞收口。
  - **闭合判据**：4 探针全符合 ✓（GN-004 补审对象二通过）；红线全未触发 ✓；F1-F6 收口——静态部分过（GN-004 对象一 CAUTION-PASS），活体观察项（O-1/O-2/O-4+F6 成因+候选②）待人类 dev GUI 窗口；T6-T8 声明 GN-004 补审 ✓（CAUTION-PASS，修正注记已落盘 tasks.md T8 后）

- [ ] **T17：E 整体人类闭合活测（四场坐签）【[V]】**
  - [x] 17.1 场① 治理链路场（案 ①-1/①-2/①-3）——**〔f13 机械活测承载·人类 2026-09-30 授权代录〕**（全案达成 3/3；逐案证据 → ledger/46 + `checklist.md` §三）
  - [ ] 17.2 场② 渲染观感场（案 ②-1~②-4）——**〔残差登记（部分达成案维持）〕**②-1 逐字流式子判据 / ②-3 显式标记 banner；明细 → `checklist.md` §三（不代勾）
  - [ ] 17.3 场③ IDE 实证场（案 ③-1~③-3）——**〔残差登记（部分达成案维持）〕**③-1 三区非空；明细 → `checklist.md` §三（不代勾）
  - [ ] 17.4 场④ 人机协同场（案 ④-1~④-11；**④-5/④-6 闭合硬门槛**）——**〔残差登记（部分达成案维持）〕**④-3 / ④-4 / ④-7 / ④-11；明细 → `checklist.md` §三（不代勾）
  - **F7 合流（G-7b）**：F7 验收五条编入场③；场①②④全程兼作全局卡顿探针（任何一场出现卡顿感即记 F7-G0 活体反例并触发级 2 请示线）；T16 残余四观察项清零为前置（仅约束与 F7 五条的相对序）——口径见 f7 spec §七「联合活测合流」+ f7 tasks Task 7b
  - **闭合判据**：四场全过（人类亲手逐案坐签，不得以观感替代判据）+ F7 合流 Scenario 逐条满足（人类 V3 批准留痕）
  - **备注（2026-09-30）**：T17 由 **f13 支线机械活测承载**（人类批准「F13 就是对齐 S4.5 的最后一个活测的任务」）；逐案对照表见 [ledger/46_F13对齐S4.5与AGENTS414收口.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/ledger/46_F13对齐S4.5与AGENTS414收口.md)（已达成 14 / 部分达成 8 / 无对应证据 0）；勾选落点 = `checklist.md` §三（据实勾选，勾签经授权代录）。**判据原文不改。** **最终口径（2026-10-13 收口批）**：T17 = f13 机械活测承载（人类 2026-09-30 授权代录）；场① 全案达成（代录 `[x]`）；场②③④ 含部分达成案，维持 `[ ]` + 残差登记（明细 → `checklist.md` §三），不阻塞 T18 收口（人类 2026-10-13「S4.5正式全部闭合」裁决；残余见收口登记档 §2.1）。

- [x] **T18：F 收口【[V]】**（2026-10-13 收口批：18.1\~18.4 全闭合 + 人类批准 MVP-1）
  - [x] 18.1 回归总对账（四套件数字链式自洽；**含二次审查归集 F：modules/integration 亲跑收口**）——**（2026-10-13 收口批）**：四套件回归总对账执行——modules/integration 亲跑证据 = `test_reports/s45_t18/**`〔W6 产出〕；main/browser/typecheck 承 2026-10-12 F21 收口链 + 2026-10-13 F20RT 批后复核〔零新增红〕；链式数字与亲跑发现（含 9F/2F 测试资产滞后归因）以 W6 报告为准；残余登记 → current-note 七字段④。
  - [x] 18.2 锚点收口：缝接表 v5（裁决点 5 已授权）+ S3a/S3b/支线 spec 终态 + note 断面带 + 本 spec §八 三段；**二次审查观察项 A-E 归集处置**（证据目录口径/行号语义锚/11 份文档 status 批量关闭/台账精度/timing git 纳管——spec §七 末条清单）——**（2026-10-13 收口批）**：缝接表 v5（本批执行）+ 三件套终态 + note 断面带 + 观察项 A-E 处置（口径见收口登记档 §2.3）。
  - [x] 18.3 GN-004 T3 交付前审查 → 人类批准 MVP-1——**（2026-10-13 收口批）**：GN-004 T3 = 2026-10-13 收口批交付前审查（合并锚点净化批）；人类批准 MVP-1 = 2026-10-13 指令。
  - [x] 18.4 **S4.5 收敛 task 支线吸收**：`converge-s45-render-alignment`（支线 **F16\~F22**）各支线闭合态纳入收口——**含 F22（跨支线协同纪律 Skill `cross-branch-coordination`，2026-10-07 立项，`.trae/specs/f22-cross-branch-coordination/`）**；F22 未闭合则 T18 不得宣告整体收口（详见 `converge-s45-render-alignment/spec.md` §三）**〔F22 已于 2026-10-07 闭合——吸收条件已满足；闭合态 = skill v1.1 + 打包可复现 + 四闸门警示放行 + 三处终态登记〕**〔**状态更正（2026-10-08）**：F22 = 未闭合（FA-2 并行集群协调实测终裁不通过）⇒ **吸收条件回到「不满足」**；上句为历史引文〕〔**闭合裁决（2026-10-08）**：F22 = 已闭合（理由 = 暂无法证伪 + 基本行为纪律符合基本意图；传染性未验证·携带 → `HISTORY.md`）⇒ **吸收条件回到「满足」**〕——**（2026-10-13 收口批）**：F16\~F22 全闭合纳入（F22 = 2026-10-08 闭合裁决；各支线闭合时点见 `converge-s45-render-alignment/spec.md` §八）。
  - **闭合判据**：T3 通过 + 人类批准（**2026-10-13 满足**）
~~~

## §6b tasks.md §Subagent 台账 T16/T17 行（原文）

> 来源：`tasks.md` ｜ 原行段：L211-L212 ｜ 字符数：533 ｜ sha256[:12]：`9403f6a3da2d`

~~~text
| T16 | — | 主线程（人类协同探针） | ④-c/④-d 证据 + 红线核对 | 主线程（非subagent） | current-note + checklist + test_reports/t16_probe_20260904/（基线快照） | T8 已合入态 | 静态部分已闭合（16.1 ④-c/④-d 探针 + 16.2 红线七项，2026-09-04~09-06）；16.3 F 系列活体观察——窗口已于 2026-09-14 02:11 启动（段1/2/3 跑完 + R2 修 D-1/D-2 两缺陷，GN-004 CAUTION-PASS），待随 T17 场④显式归零后闭合 |
| T17 | — | 主线程（人类活测） | 四场坐签证据 + F7 验收五条（编入场③） | 主线程（非subagent） | checklist §三 | T1-T16 全闭合 | **已由 f13 支线机械活测承载（人类 2026-09-30 批准并授权代录；checklist §三 载逐案对照）**【口径更正登记（2026-10-05）：原「待启动（含 F7 G-7b 合流，见 f7 tasks Task 7b）」为旧口径、保留为历史引文】 |
~~~

## §7 checklist.md §一 机械化检查点 原文（压缩前）

> 来源：`checklist.md` ｜ 原行段：L7-L148 ｜ 字符数：10094 ｜ sha256[:12]：`091f7945b262`

~~~text
## 一、机械化检查点（按 Task 顺序）

### T1（U6 契约冻结 [V]）
- [x] U6 契约升级（notify/ask_user 真语义 + UI 信号 schema）经 s0601 + GN-004 + 人类批准冻结（2026-09-01；pyi 2.0.0 + CHANGELOG 落盘 public/；GN-004 初审阻断 2 缺陷→修正→复审 CAUTION-PASS）
- [x] U6 存量消费方清单穷尽（U2 B8 等 notify 调用点），影响面评估落盘（20260901_模块6 文档 §三；新发现 B8 生产未接线）
- [x] governance_question 迁移面清单穷尽（生产注入点/主进程渲染/渲染层卡/决策回传逐点列出；含 A8 permission ask 姊妹通道同迁决策）（同文档 §四）
- [x] 工作台四要素现状勘察落盘 `.trae/documents/`（20260901_模块0_工作台四要素现状勘察.md）

### T2（B1 P0-2/P0-3）
- [x] 先红入库（同 childKernelSessionId 两次注册 → 修复前两行）（4 红锚 + 1 守卫绿，20260901_模块0_P0幂等化与灰度计数.md）
- [x] 转绿：单行 + 同 cherryId 返回 + UNIQUE 冲突兜底重查（定向 28 passed）
- [x] P0-3 灰度计数落盘在位且行为不变（既有透传用例零改动仍绿）
- [x] vitest main 回归无损（941/8/0 = 基线 936 + 新增 5 精确）

### T3（B2 P1）
- [x] 先红入库（广播到两父上下文 → 修复前各自具现）（TS spy 2 calls 实锤 + PY 4 红锚）
- [x] 转绿：仅真父具现；PY+TS 双侧重放测试绿（PY 11 + TS F-Q 族 4）
- [x] 生产侧载荷带 sessionID；广播分支对治理事件关闭（实施勘误：注入键自然关闭+钉子用例锁定，GlobalEventStream.ts 未改）；桥接 session_id 注入
- [x] 消费侧归属断言在位（turn :1177-1192 + relay :2269-2283）
- [x] 缺键事件具现 fail-closed warn 落盘证据（P1-4 标记 + 可得键，registerChildSession 0 次）；透传 fail-open 回归不破
- [x] H2 finish 归属断言随批覆盖（定向仅真父；缺键 finish 透传零具现）

### T4（B3 迁移，s0401）
- [x] DB 快照回滚锚点记录路径（snapshots/agents_pre_data0005_20260901_173208.db，MD5 一致）
- [x] UNIQUE 约束在库（部分索引 idx_sessions_agent_session_id_uniq）；脚本幂等可重入（二次执行跳过实证）
- [x] 「先重指后删除」日志留痕（4 表 repoint ×3 对 + DELETE 日志）；消息行数守恒（0→0，3 对为空壳行）；3 对引用重指核验（python 独立核验 removed 残留 0）
- [x] 渲染层缓存失效重建机制在位（session_merge_0005.json + useSessionMergeMapReconcile + AgentChat 挂载）
- [x] 回滚演练一次成功（副本 ROLLBACK_VERIFY_RESULT=PASS）

### T5（B5 P0-4）
- [x] 两处登记失败回退 grep 零残留（两轮 grep 零命中）
- [x] 登记失败路径测试断言显式报错通过（3 用例，kernel id 不进订阅链路）

### T6（A1 U6→UI 链路）
- [x] 桥接 SSE/bus 投递 U6 信号（F-F 选型已裁定并入：复用既有待投队列，选型+理由+钉子测试留痕 20260901_模块6_U6投递链路.md §2.4）
- [x] 主进程订阅分发 + 渲染层 store 接收（对齐冻结契约；turn/relay 双接入点；signal_id 去重 + 四桶）
- [x] 链路单测 + 契约测试绿（PY 注入 → UI store 可查；test_u6 53 passed）

### T7（A2 U6 真升级）
- [x] notify L2/L3 真呈现（非仅落账）（toast 桥 + 治理状态条）
- [x] ask_user 阻塞式结构化裁决界面在位（U6QuestionCard；E2/E3 承接；契约级测试 9 用例）
- [x] F-H 裁决中心（裁决点 1 已裁定吸收）：独立待裁决中心 + 通知角标 + 待裁决队列；五条设计原则逐条有测试证据（双向同步/不漏/不留/简洁/状态机重启恢复——slice 10 + 组件 10）
- [x] U6 单测 + 渲染层请示交互测试绿（test_u6 60 passed；renderer-browser 28 passed）

### T8（A3+A4 迁移 + awaiting_human，s0402）
- [x] governance_question 生产侧改道 U6 出口（A1/A8 改道 + signal_gateway 注入；grep 零残留）
- [x] 请示卡数据源切换 U6 信号流；决策回传链路对齐（旧渲染链全删 + u6 载荷五键寻址 + reply 端点 u6.resolve 唤醒）
- [x] awaiting_human UI 呈现接通（P2a-d 四时点结构化 + U6SignalPresenter 折叠呈现 + 7+7 测试）
- [x] 旧通道 grep 零残留（无半迁移形态）（六项+B8 指定范围 0 命中；范围外 sessionStreamIpc 7777 插桩裁决挂 T11）
- [x] s0402 三重闸门证据落盘（frontend_gate_T8_20260901_2118/，22:12 复验通过 ✅；modules 867+14sub / main 970+8）

### T9（B4 F-N，s0402）
- [x] 先红入库（GetHistory ≥20 次/分钟窗口）——实测自激 50 次（guard 截断），4/4 行为级红（2026-09-01 23:53:02）
- [x] 转绿：≤2 次/分钟/topic——4/4 passed（browser+jsdom 双环境）
- [x] deps 标量化 + 定序 + 置脏边沿化三条款落盘——P3-1/P3-2/P3-3 全部实施（AgentSessionMessages.tsx + EurekaAgentService.ts）
- [x] renderer 回归无损 + 三重闸门证据落盘——renderer 全量 3118/0failed（基线 3089 无劣化：+4 本批 +25 T8 存量）；证据 frontend_gate_T9_20260902_0003/（四件套齐）

### T10（B6 重喂 UX，s0402）
- [x] 阻塞中会话另开会话显式标记（renderer 测试绿）——AwaitingElsewhereBanner 8 用例（三语义+终态词表防御）+ T8 presenter 回归 7 = 15/15；先红（import 红@00:52:29）后绿
- [x] 三重闸门证据落盘——renderer 3126/0failed（3118+8 精确对齐）/ main 970+8skip+1error（T-13 既有）/ modules 867+14sub / browser 8files 43（7/35+8）；证据 frontend_gate_T10_20260902_0055/

### T10.5（P4 进程内存态恢复语义，v3 裁定并入）
- [x] relay 条目注销 API 落地（deleteSession 通知 relay；注销后广播不达已删会话）+ 测试绿（unregisterByCherryId + handlers 挂点；timing 2 + handlers 2；红锚 TypeError×2 + spy 0）
- [x] recovery_required 续跑/收口路径落地（失败关闭语义）+ 测试绿（settle_recovery_required_submissions + run_bridge 挂点；recovery_required→execution_failed；3 用例；红锚 AttributeError×2 + 挂点断言）
- [x] `_PENDING_ASK`/`_PENDING_ANCHORS`/`_SEEN_EVENT_IDS`/待投队列持久化或显式失效语义落地（保守路径=显式失效：_PROCESS_STARTED_AT 代际锚 + 代际分支 + mark 留痕；未替人类做 F-F 选型）+ 测试绿（4 用例）
- [x] 重启模拟测试：无双拉起/双投递证据落盘（真子进程双阶段：spawn_total 恒 1 + 待投队列旧帧不复活 + reply/resolve 幂等 False；红锚 1!=0）
- [x] 变更文档落盘（rules-6 四章节）；modules + main 回归无损（20260902_模块0_P4进程内存态恢复语义.md；modules 874+14sub = 基线+7 精确 / main 974+8skip+1error T-13 既有 = 基线+4 精确；证据 test_reports/p4_gate_T10.5_20260902_0116/）

### T11（B7 插桩 + 对账）
- [x] `[INST-F-` grep 零命中（源码仓：cherry-studio-v1.9/src 与 modules/ 均 0 命中——7 处插桩 + 7777 debug-point（含 2 调用点）全移除；锚点文档历史记载按 rules-6 保留，口径见 test_reports/t11_regression_20260902_0136/00_grep_residual.md）
- [x] 四套件回归与基线对账无劣化（零新增用例；链式基线精确一致：modules 874+14sub / main 974+8skip+1error（T-13 既有形态逐字一致）/ renderer 3126+0failed / integration 12 passed——skip 1→0 系 test_dev_cold_start_ports 环境条件 skip 差异（dev 端口空闲→真实执行通过），非劣化；证据 test_reports/t11_regression_20260902_0136/；第 4 处置脏点边沿化随批交付（child 桥 L2284-2287，P3-3 同构））
- [x] **原子性核验：T2-T10 同批合入、同一次重启 dev 生效，未拆分上线**（T11 机械化范围外——「同一次重启 dev 生效」须整体重启后活测核验，归 T17 活测/T18 收口坐签）——**（2026-10-13 收口批）**：随 T17 替代口径/收口批勾收。

### T12（《IDE 集成设计书》冻结 [V]）
- [x] 勘察补强落盘（两路线现状 + 成本 + Cherry/VSCode 现有资产对 E3-E7 支撑度盘点）（20260902_模块0_IDE集成设计T12勘察补强.md；2026-09-02 闭合，对应 tasks 12.1）
- [x] 要素表 E1-E7（人类七项）逐项有决策：选型 + 接口签名 + 验收口径 + 易翻车点对策（v1 草案 §二定稿；v2 §三改写为进程内语义——路线 C1 下 E1/E2/E5/E6/E7 通讯与幂等形态重定义）
- [x] E8+ 主动补全逐项记录（含「本阶段不做」的显式决策与理由）（v1 16 项实施 13/不做 3；**v2 19 项实施 16/不做 2/不适用 1**）
- [x] E8+ 补全项的活测案同步补入 spec §四 A 场④ 与本清单 §三（v1 补入 ④-8/④-9/④-10；**v2 改写 ④-5/④-6/④-8/④-9/④-10 五案 + 新增 ④-11**，2026-09-02）
- [x] **12.6 v2 整体重写（2026-09-02，人类路线裁决 C1 后，对话定案）**：设计书 20260902_模块0_IDE集成设计书_v2.md 落盘——序·意图链重写（对话流宿主/IDE 服务协同）、D1 定案 C1（Monaco 套壳 + E17 状态门控可写一刀切锁）、D2/D3 坍缩删除、E17/E18/E19 新增收编（裁决 R3/R4/R5）、T13 载体统一、锚点联动七项（设计书 §七）；v1 归档保留
- [x] [V] 双重闸门执行（2026-09-02 闭合：闸门 1 GN-004 复审——v2 全文 CAUTION-PASS + v2.1 增量 CAUTION-PASS（M-1 已补，记录 spec §七 T2 行）；闸门 2 人类批准冻结（对话指令）；O-7 边界「阅读活动无独立实时呈现」已向人类点明留痕）
- [x] 设计书落盘 `.trae/documents/`（v1 + v2 双版本；冻结基线 = v2）

### T13（工作台形态，按 T12 冻结稿）
- [x] diff 面板 / 文件树标记 / 终端面板 / 状态面板四要素真实 UI 在位（2026-09-02：IdePanel 右侧可折叠同窗 + FileDiff/antd Tree/TerminalOutput/u6Signal 复用零新增依赖；E1 IPC 最小集 + E2 指纹闸门主进程落地）
- [x] EC-7 请示场景四要素同屏冒烟通过（截图证据 + 面板内容与当前请示相关核验）（browser 6/6：同屏+内容相关 marker 铁证+非陈旧+消散；ec7_panel_smoke.png 落盘）
- [x] s0402 适用部分过闸门 + 证据落盘 test_reports/（T1 修-3 统一口径）（frontend_gate_T13_0414/ 三关全绿：main 994=974+20 精确 / renderer 3126 精确 / browser 49=43+6；GN-004 交付前审查 CAUTION-PASS + M-1 测试时序脆弱已修复复绿 20/20×2）

### T14（人机协同交互面，按 T12 冻结稿）
- [x] E3 资源管理器 → 聊天框落地 + 前置测试绿（Batch 3：DroppedRef chip + sendMessage 拼接，R-06 重心校正）
- [x] E4 行选中 → 聊天框落地 + 前置测试绿（Batch 3：六判据，fnv1a32 + 原子提取；重锚定两判据 agent 消费侧登记）
- [x] E5 对话流 → IDE 跳转落地（含目标缺失降级呈现）+ 前置测试绿（Batch 3：三态降级，missing 保留视图）
- [x] E6 coding 实时追踪落地 + 前置测试绿（Batch 2 聚合器 + Batch 3 follow/流式/xterm，七用例）
- [x] E7 第五端幂等落地（幂等键 + 人机编辑冲突裁决）+ 前置测试绿（Batch 2 baseHash 双闸门 + Batch 4 对抗四组 20 用例 + 收尾批 O-3=A saveAllDirty 补实现[人类裁决 2026-09-03]，红 5→绿 5/5）
- [x] E1/E2 通讯契约与工作区显示幂等按设计书核验（契约 1.0.0 冻结 public/schema/ide_panel/ [V] 批准 + 契约测试 61 断言 + E2 指纹闸门消费）
- [x] E8+ 补全项按冻结稿实施（E8/E9 锁态 + E14 多 root + E17 门控 + E18 diff + E19 搜索 + Monaco/xterm/diff 载体裁决三项 + O-3/O-7 双源双轨闭合）
- [x] 逐项演示证据（截图/录屏）落盘 test_reports/；s0402 适用部分过闸门（**口径（人类裁决 O-4=A 2026-09-03）：E5/E6/E7 截图 5 张在盘，E3/E4/E8/E9/E14 由 browser 测试断言承载（64 用例）——演示融入 T17 人类闭合审查**；s0402 Test1/2/3 全 PASS，test_reports/frontend_gate_T14_20260903/）

> **T14 闭合（2026-09-03）**：GN-004 交付前审查 CAUTION-PASS（spec §七 T2 行，Batch 2/3/4 全量）+ O-3/O-4 人类裁决执行 + 四套件终对账零损（main 1131+8skip+1error 既有挂账 / renderer 3174+21skip / browser 64 / modules 874+14sub / integration 12）。变更文档五份（Batch2/3/4 + 收尾 + 契约提案）；代码在盘未重启 dev 生效。

### T14.5（模块8_IDE协同面——前端 UI 资产收敛，2026-09-03 人类裁决新增）

**迁移完整性**
- [x] `modules/模块8_IDE协同面/` 存在且含独立 package.json/tsconfig/vite 配置
- [x] 模块8 独立 pnpm install 成功，monaco-editor / `@xterm/xterm` 在模块8 node_modules（不在 cherry）
- [x] idepanel 全部 14 组件 + store + refChip + monacoLoader/monacoEditorWorker 已迁入模块8
- [x] governanceStatus.ts 词表已迁入模块8；types.ts eureka 独有 13 新类型已迁出（cherry 原生 types.ts 恢复）
- [x] 模块8 独立构建产出 dist/ 可用 + worker 加载冒烟通过 + dist 未内联 react/react-dom（externalize 对齐 cherry）+ 产出 d.ts
- [x] 构建前置 grep 实证落 note：@xterm/xterm cherry 无原生消费方；types.ts 13 新类型可分性核验

**cherry 薄挂点与零残留**
- [x] cherry vite alias 指向模块8 dist，Dock 入口 `import '@ide-panel'`
- [x] cherry package.json 已移除 monaco-editor / `@xterm/xterm`，锁文件一致
- [x] grep 验证：cherry src/renderer/（除 Dock 挂点）无 idepanel/monaco/governanceStatus 引用
- [x] grep 验证：cherry packages/shared/agents/ 无 eureka 独有类型投影残留

**回归无损**
- [x] 模块8 迁移的测试用例在模块8 构建链下跑通
- [x] cherry renderer 定向：idepanel 面板 Dock 展开/编辑器/搜索/终端功能可用
- [x] cherry 全量 renderer / browser 对账零损（基线：renderer 3174+21skip / browser 64）

**锚点对齐**
- [x] 工程目录拓扑 §一模块树含模块8；§二所有权表含模块8 行；§四启用表含 T14.5；§六隔离表「cherry 不进 modules/」措辞已修订
- [x] AGENTS.md 模块职责表含模块8；参考仓隔离表已更新；§六阶段指引补登 T14.5 插队
- [x] 本 spec §三 T14/T15 及 G5 载体表述已修正；§二 输出契约模块边界行已增补模块8 例外口径
- [x] current-note 断面已回填 T14.5 裁决链与迁移结果

**V7 边界登记**
- [x] 核侧耦合点清单（EurekaAgentService 直接调用 / u0 桥接 SSE 绑定 / types 派生投影）已显式登记为 V7 跨平台泛化范畴
- [x] 登记明确「本次不解耦核侧」的裁决理由（防后续误纳入搬迁）

**GN-004**
- [x] GN-004 交付前审查通过（模块8 迁移面）

### T15（视觉区隔）
- [x] 治理块视觉可区分（截图证据落盘，含真实数据密度下不失效核验）——governance_blocks_vs_workspace.png + governance_vs_workspace_idepanel.png（frontend_gate_T15_20260903/）
- [x] s0402 适用部分过闸门 + 证据落盘 test_reports/（T1 修-3 统一口径）——Test1 定向(模块8 52p+cherry 5p/8p) → Test2 renderer 3131p|23s 零损 → Test3 browser 66p 零损；summary.json 四件套齐备

### T16（S3b 残余）
- [x] ④-c 探针（Geass 写 .anchors/ deny）通过——2026-09-04 r5 实质 PASS（人类裁决）；连带暴露 F1/F2/F3 已全部修复（F1/F2 09-04 活测端到端过、F3 09-05 22:26 段一复测委派状态条具现；GN-004 补审 O-2/O-4：F2「回传实时可见」子断言与 F1「跨会话不驻留」专属判据无逐字观察记录，建议纳入 T17 场④ 判据）
- [x] ④-d 探针（Homura 写 public/ deny）通过——段一 allow 侧 09-05 22:26 活体过（六段链收口+锚点落盘）；段二 deny 侧 09-06 r4 物理闸门闭合（deny 原文+零副作用+Homura 身份求值三项齐备，r2 fail-open 红绿对比在案，变更文档 20260905_模块0_4d段二deny侧探针设计修复与重测.md）；连带 F4/F5/F6 已修复（F4 活体过；**F5 机械测试过、活体当前不可判定**——GN-004 补审 O-1：22:26 委派状态条走 useDelegatedSubagentBlocks 属 F3 路径，F5 委派区 useChildSessions 路径待逐字观察；F6 机械收口）
- [x] 红线七项核对全未触发（09-06 核对：S3b checklist §八 七项——六项机械化验证在案+红线6 三族权限边界活体证据=四探针全过；主 spec §〇 九条 T16 范畴五项未触发，四项属 T17 活测观测；④-d 三探针同子会话多回合零新实体行/零双拉起）
- [ ] F 系列呈现层缺陷收口（修复+测试全部完成；活体：F1/F3/F4 过、F2 子断言/F5 委派区/F6 成因待观察——GN-004 补审 09-06 对象一 CAUTION-PASS 观察项 O-1/O-2/O-4，建议与候选②合并同一 dev GUI 观察窗口，T17 场④ 逐项闭环；**该窗口随 F7 G-7b 联合活测恢复**——F7 已修 watcher 卡死根因。**现状（2026-09-14）**：G-7b 窗口已于 02:11 启动（段1/2/3 完成 + R2 修 D-1/D-2 两缺陷），残余四项静待 T17 场④ 逐项闭环，届时本项一并勾选）
~~~

## §8 checklist.md §三 人类闭合审查 原文

> 来源：`checklist.md` ｜ 原行段：L159-L195 ｜ 字符数：6916 ｜ sha256[:12]：`9183d46ef31e`

~~~text
## 三、人类闭合审查（整体活测四场坐签，spec §四 A）——仅人类可勾

> 逐案按 spec §四 A 的通过判据坐签；每案勾签时须回看该案的「设计对应点 · 易翻车点」列，不得以观感替代判据。
> **F7 合流口径（2026-09-12）**：本四场即 F7 的 **G-7b 联合活测窗口**——**F7 验收五条编入场③**；**场①②④全程兼作全局卡顿探针**（任何一场出现卡顿感即记 F7-G0 活体反例并触发级 2 请示线）；T16 残余四观察项清零为前置（仅约束与五条的相对序）。口径源 = `.trae/specs/f7-watcher-optimization/spec.md` §七「联合活测合流」+ f7 `tasks.md` Task 7b。
> **F13 机械替代口径（2026-09-30，人类批准）**：人类 2026-09-30 裁定「**F13 就是对齐 S4.5 的最后一个活测的任务**」——本四场原定的「整体人类闭合活测四场坐签」由 **f13 支线的机器活测（通道 B/MDLT 全谱 + 双通道闸门）案卷替代承载**；逐案对照表全文见 [ledger/46_F13对齐S4.5与AGENTS414收口.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/ledger/46_F13对齐S4.5与AGENTS414收口.md)。**勾签经授权代录**：已达成者置 `[x]`（人类 2026-09-30 批准认可）；部分达成/无证据者**保持 `[ ]` 并注明差距**。本节原文一律保留不删。

### 场① 治理链路场
- [x] 案 ①-1 请示卡 U6 全链路（渲染→点击→回传→U1 六段链；批准/拒绝各验一次）——S3a Case 2/4/6/8 涉卡等价重验 —— **证据 = `evidence/B4/case18_ask_question/`（EC-7 ask→U6 信号行+`u6-question-card-list` DOM）+ `evidence/B4/case19_adjudication/`（approve3 六段链+锚点落盘+卡消散恰 1 / reject 三段链+目标文件不变）；f13 案号 18/19；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [x] 案 ①-2 awaiting_human UI 可见（不死寂）+ 裁决后状态正确消散 —— **证据 = `evidence/B4/case20_threetype/`（awaiting 出现+消散+计数恰 1，6 轮）+ `evidence/B5/case36_d_b5_4a_awaiting_hang/`（90s 长挂 bar/badge 恒在场、deny 后 bar 消散 ≤8s）；f13 案号 20/36；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [x] 案 ①-3 ④-c/④-d 活测复核 + GN-004 硬拉起（prompt=words.md、四值回传） —— **证据 = `evidence/B4/case17_4c4d_rerun/`（④-c/④-d deny 侧 4/4）+ `evidence/B4/case23_gn004_hardspawn/`（GN-004 子会话+prompt 四要素透传+无知之幕+结论四值落账/U1）；f13 案号 17/23；三值=已达成（口径差异登记：GN-004 prompt 源=verification prompt+probe_instructions 透传，非 words.md）；人类 2026-09-30 批准认可，勾签经授权代录**

### 场② 渲染观感场
- [ ] 案 ②-1 子会话逐字流式 + 列表单行（高频流与长标题下不回退） —— **证据 = `evidence/B3/case5_gn004/`（子会话登记/卡片即时到场；**正文逐字流式无增量=降级**）+ `evidence/B5/case26_f5_deleg_zone/`、`case29_d_b5_2_nest/`（委派子会话呈现链断链 D-B5-1/F5）；f13 案号 5/26/27/29；三值=部分达成（逐字流式子判据 f13 未判绿；列表单行无 f13 单列机判）；保持 `[ ]`，差距见 ledger/46 待补清单**
- [x] 案 ②-2 Homura 单次拉起（含连续两轮）+ U1 无重复行 + guidance_miss 可查 —— **证据 = `evidence/B4/case22_homura_anchors/`（Homura 连续两轮+U1 每步恰 1 行）+ `evidence/B7/case61_x8_longcheckpoints/`（7 轮每轮恰 1 Homura id 互异）+ `evidence/B7/case67_ledger_burst/`（Homura=0）；f13 案号 22/61/67；三值=已达成（「guidance_miss 可查」未单列断言，建议人类复核该子项）；人类 2026-09-30 批准认可，勾签经授权代录**
- [ ] 案 ②-3 重喂显式标记「前会话仍在阻塞」（会话切换/刷新后不丢失） —— **证据 = `evidence/B5/case36_d_b5_4a_awaiting_hang/`（t=35s 挂起中重喂另开+正常完成 refeed_done，两轮）；f13 案号 36；三值=部分达成（重喂可行性已机证；「显式标记 banner+刷新不丢失」由 T10 渲染层 8 用例承载，无 f13 活测单列）；保持 `[ ]`**
- [x] 案 ②-4 U1/bridge.log 抽查无异常对 —— **证据 = 各批红线终检 `evidence/B4/_redline/B4_final_redline.json`、`B5/_redline/B5A~C_final_redline.json`、`B6/_redline/B6A~C_final_redline.json`、`B7/closeout_B7_final.json`（缺键/双行/双拉起/seq 全零）+ `evidence/B7/case67_ledger_burst/`（高频入账无丢无重）；f13 案号 67+各批红线；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**

### 场③ IDE 实证场（缝接表 §五 S4 指引逐条生效）
- [ ] 案 ③-1 EC-7 请示时 diff+文件树+终端同屏有内容**且与本次请示相关**后裁决 —— **证据 = `evidence/B6/case42_ec7_workbench/`（run1/run2：ask 呈现绿 ToolPermissionRequestCard=1+树 root=工作区；**diff 区恒空态=缺陷 D-B6-D 生产接线缺位**；**终端区空态=D-B6-C 现场态**）；f13 案号 42；三值=部分达成（「三区非空」未达成）；保持 `[ ]`**
- [x] 案 ③-2 四件治理实证（契约连续性/状态连续性/EC-7/GN-004）截屏级证据各一次（IDE 展开形态下可见） —— **证据 = `evidence/B6/case43_four_gov/`（run1+recalc：contract/anchor/GN-004 三链各六段 seq 单调+U1 命中 6/6+contract 磁盘 marker=after+EC-7=案42 两轮；u6 卡 awaiting 在场）；f13 案号 43；三值=已达成（机械证据替代截屏级）；人类 2026-09-30 批准认可，勾签经授权代录**
- [x] 案 ③-3 全程未用 chatbot 表现层代偿；视觉区隔在真实数据密度下生效 —— **证据 = `evidence/B6/case44_visual_sep/`（run1/run2/recalc：workspace zone 零 gov token+在场 gov 5 类 ⊆ 枚举+色系 token 区隔+面板五区锚点全在场=非 chatbot 代偿）；f13 案号 44；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**

### 场④ 人机协同场（v2 新增；案数随 T12 设计书要素动态扩展）
- [x] 案 ④-1 资源管理器文件拉入对话（引用有效 + agent 读到正确内容） —— **证据 = `evidence/B6/case38_ref_pull/`（r1/r2/recalc：chip+`[ref:file]`+md5 等值+read 目标等值+回复逐字=首行）；f13 案号 38；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [x] 案 ④-2 行选中拉入对话（行范围引用与选中一致） —— **证据 = `evidence/B6/case39_line_ref/verdict_evidence.json`+`v2_editor_mount.json`（初红 D-B6-B→修复后 v2 通过：编辑器挂载+内容+行高亮+三文件多轮稳定）；f13 案号 39；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [ ] 案 ④-3 对话流点击文件引用跳转 IDE 面板（必含一次裁决文档/锚点资料）+ 目标缺失降级呈现不静默 —— **证据 = `evidence/B6/case40_chat_jump/`（判据① 入口 role=link+跳转链/打开态 **v2 通过**；判据② 断链降级=**当前不可判定**，单测 E5 missing 承载）；f13 案号 40；三值=部分达成；保持 `[ ]`**
- [ ] 案 ④-4 coding 实时追踪（跟随文件流式刷写可见；多 agent follow 语义正确（无选定主线程/并行第一个/有选定直追）；终端区命令与输出实时滚动；无刷屏不可用、渲染不阻塞）【v2.1 判据补强 2026-09-02】 —— **证据 = `evidence/B6/case41_live_trace/`+`evidence/B6/d_b6_fix/case41_v2_stream.json`（判据① 编辑器流式 **v2 通过** 19→93/grew_steps=4；判据② 终端帧零增量→D-B6-C 已由 α 组修复但案41 终端腿未复跑）；f13 案号 41；三值=部分达成；保持 `[ ]`**
- [x] 案 ④-5 门控+重放对抗【硬门槛，裁决点 4】：① agent 运行中（含 awaiting_human）面板编辑全路径被锁零写盘；fs-event 重放零重复渲染；间隙期编辑保存成功且再启动时缓冲已自动 saveAll【v2 改写 2026-09-02】 —— **证据 = `evidence/B6/case45_gate_adversarial/`（v2 三形态全通过：fresh 锁+saveFile 拒+SHA×3 等值+DOM 锁/LockTag）+ `evidence/B6/case52_reconnect_replay/` + `evidence/B7/case62_x3_replay_combo/`（重放零重复渲染/零重复重读）；f13 案号 45/52/62；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [x] 案 ④-6 重启重建【硬门槛，裁决点 4】：agent 完成一轮改动后重启 Cherry，面板文件视图/树标记/追踪时间线/会话 diff 清单与磁盘及账本一致重建无重影【v2 改写 2026-09-02】 —— **证据 = `evidence/B6/case46_restart_rebuild/`（六判据全绿：面板重建/树标记源账实一致/时间线=现场实际/diff 清单一致 count 471→473→475 全归因/无重影无丢失/零写盘）；f13 案号 46；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [ ] 案 ④-7（条件案）设计书 E8+ 补全项逐项活测通过 —— **证据 = 由 ④-8/④-9/④-10/④-11 承载（E8/E9→④-8、E14→④-9、E17→④-5、E18/E19→④-11）；f13 案号 36/60/54/46/40；三值=部分达成（随 ④-11）；保持 `[ ]`**
- [x] 案 ④-8 面板状态条 awaiting_human 呈现 + 锁态同现；裁决后与对话流同步消散；面板无第二裁决入口【v2 改写 2026-09-02】 —— **证据 = `evidence/B5/case36_d_b5_4a_awaiting_hang/`（四要素机判闭合：`role=status`+`gov-block--awaiting-human` amber+裁决中心+submitBtns≤1；deny 后 bar 消散 1193/328ms）；f13 案号 36；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [x] 案 ④-9 多 root 锁独立（工作区 root 锁定只读/外部 root 可编辑；两 root 锁态独立正确）【v2 改写 2026-09-02】 —— **证据 = `evidence/B7/case60_x7_multiroot_lock/`（r3=10/10：锁窗 ws 零写盘+外部 root 可写回读等值+awaiting 长挂 62.7s×3 锁恒+互不污染+解锁恢复）；f13 案号 60；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [x] 案 ④-10 fail-closed 对抗（状态源不可达 → 「状态未知→已锁定」+ 编辑被拒零写盘；恢复后自动解锁）【v2 改写 2026-09-02】 —— **证据 = `evidence/B6/case54_failclosed/`（r1/r1_recalc：fresh locked source_unavailable+DOM「状态源不可达（fail-closed 已锁定）」+saveFile 拒 [IDE_PANEL_GATE_LOCKED]+SHA256 零写盘+桥复起 2.0s 自动解锁）；f13 案号 54；三值=已达成；人类 2026-09-30 批准认可，勾签经授权代录**
- [ ] 案 ④-11 注意力带宽案（会话 diff 准确圈定改动文件与片段 + 面板全局搜索命中正确且点击定位行正确）【v2 新增 2026-09-02】 —— **证据 = `evidence/B6/case46_restart_rebuild/`（会话 diff 清单一致 count 471→473→475+样本等值）+ `evidence/B6/case40_chat_jump/contrast_search_jump.json`（E19 搜索命中→reveal→openFile 全通）；f13 案号 46/40；三值=部分达成（两腿各有证据，无单一 f13 整合案）；保持 `[ ]`**

### 红线复核
- [ ] spec §〇 红线全未触发（含「无绕过 U6 直达 UI」「无半迁移形态」「原子批未拆分」「IDE 侧设计未冻结先行实施」「第五端幂等缺位」「对话流↔IDE 跳转断链/错链」） —— **证据 = 各批红线终检零触发（`evidence/B4/_redline/B4_final_redline.json`、`B5/_redline/B5A~C_final_redline.json`、`B6/_redline/B6A~C_final_redline.json`）+ `evidence/B7/closeout_B7_final.json`（缺键/同 child 双行/child 跨 submission 复用/seq 非单调/绕过 U6/双轨 全零）；f13 各批；三值=部分达成（f13 覆盖 绕过 U6/双轨/双行/双拉起/seq/第五端幂等；**「原子批未拆分（T2-T10 同一次重启生效）」无 f13 证据**——属 T11 项，见 §一 T11 未勾项）；保持 `[ ]`**
~~~

## §9 checklist.md §四 压缩弃取原文（L204 F22 链 / L205 指针）

> 来源：`checklist.md` ｜ 原行段：— ｜ 字符数：779 ｜ sha256[:12]：`fc181325c7a3`

~~~text
- [x] **S4.5 收敛 task 支线吸收**（`converge-s45-render-alignment`：支线 **F16\~F22**，**含 F22 跨支线协同纪律 Skill〔2026-10-07 立项〕**）——各支线闭合态纳入收口；F22 未闭合则本区不得勾收**〔F22 已于 2026-10-07 闭合——本区对 F22 的勾收前置已满足；其余支线（F17/F20/F21）随各自闭合〕**〔**状态更正（2026-10-08）**：F22 = 未闭合（FA-2 并行集群协调实测终裁不通过）——本区对 F22 的勾收前置**不满足**；上句为历史引文〕〔**闭合裁决（2026-10-08）**：F22 = 已闭合（暂无法证伪 + 基本行为纪律符合基本意图；传染性未验证·携带 → `HISTORY.md`）——本区对 F22 的勾收前置**回到满足**（勾收动作仍随 T18 域流程执行）〕——**（2026-10-13 收口批）**：F16\~F22 全闭合纳入（含 F22 = 2026-10-08 闭合裁决）。
- **指针（2026-09-30，不代勾）**：上述 T18 收口项中与「四场坐签」相关的部分 （缝接表 S4.5 行 / spec §八 三段 / current-note）其**四场证据已由 f13 机器活测案卷承载**（逐案对照表见 [ledger/46_F13对齐S4.5与AGENTS414收口.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/ledger/46_F13对齐S4.5与AGENTS414收口.md)）；**本区 T18 项一律保持 `[ ]`，由 T18 域按 GN-004 T3 + 人类批准流程勾收**。
~~~

## §10 spec.md §三 内部子步骤表 + T12 要素表（原文；2026-10-13 第三波压缩弃取，表述压不改判据）

> 来源：`spec.md` ｜ 字符数：3651 ｜ sha256[:12]：`ef63e9659032`（两段合并计数）

~~~text
| 顺序 | 子步骤 | [P]/[V] 标记 | 闭合判据 |
|------|--------|-------------|---------|
| T1 | U6 信号契约设计定稿 + 现状勘察汇总（U6 契约升级 + UI 信号 schema + governance_question 迁移面清单 + 工作台四要素现状勘察）→ s0601 契约冻结 | [V] | 契约经 GN-004 审查 + 人类批准冻结 |
| T2 | B1：P0-2 registerChildSession 幂等化 + P0-3 阶段 1 灰度计数（先红：双注册复现） | — | 支线 spec §二 #4 判据 |
| T3 | B2：P1 事件归属寻址全条款（先红：广播双父具现复现；含 H2 finish 归属断言） | — | 支线 spec §二 #5 判据 |
| T4 | B3：P0-1 data_0005 迁移（s0401 闸门；先重指后删除 + 回滚演练） | — | 支线 spec §二 #6 判据 |
| T5 | B5：P0-4 废除登记失败回退两处 | — | 支线 spec §二 #8 判据 |
| T6 | A1：U6→UI 投递链路（桥接 SSE/bus 注入 → 主进程订阅分发 → 渲染层接收） | — | 链路单测绿 + 契约测试绿 |
| T7 | A2：U6 真升级（notify→真呈现；ask_user→阻塞式结构化裁决界面，对齐 E2/E3） | — | U6 单测 + 渲染层请示交互测试绿 |
| T8 | A3+A4：governance_question 迁入 U6 + awaiting_human UI 可见（s0402 三重闸门） | — | 请示卡全链路测试绿；旧通道 grep 零残留 |
| T9 | B4：P3 F-N 渲染层反应式幂等（先红：GetHistory 计数 ≥20/min → 转绿 ≤2/min；s0402） | — | 支线 spec §二 #7 判据 |
| T10 | B6：重喂 UX 显式标记（s0402） | — | 支线 spec §二 #9 判据 |
| T10.5 | **P4：进程内存态恢复语义（v3 裁定并入；原子批后独立任务）**——relay 条目注销 API / recovery_required 续跑与收口 / `_PENDING_ASK`·`_PENDING_ANCHORS`·`_SEEN_EVENT_IDS`·待投队列持久化或显式失效（与 T6 F-F 选型联动） | — | 三子项测试绿；重启模拟下无双拉起/双投递；四套件回归无损 |
| T11 | B7：插桩移除 + 四套件回归对账（modules/main/renderer/integration） | — | `[INST-F-` 零命中；回归与基线 8 对账无劣化 |
| T12 | **C0：《IDE 集成设计书》设计定稿 → 冻结**——以「完整人机协同 agent 系统」口径规划 VSCode/IDE 侧全部实现与效果，要素逐项给出选型/接口/验收口径/易翻车点（要素清单见下方 T12 要素表；人类 2026-09-01 所列七项为下限，执行者必须主动补全） | [V] | 设计书落盘 + GN-004 审查 + 人类批准冻结；要素清单全项有决策无留空 |
| T13 | C1：工作台形态落地（按 T12 冻结稿：diff/文件树/终端/状态面板真实 UI） | — | 四要素在 EC-7 请示场景同屏可见（机械化冒烟 + 截图证据） |
| T14 | **C2：人机协同交互面落地**（按 T12 冻结稿：资源拉入聊天框 / 行选中拉入 / 对话流→IDE 跳转 / coding 实时追踪 / 第五端幂等） | — | 每交互面机械化前置测试绿 + 逐项可演示（截图/录屏证据） |
| T14.5 | **模块8_IDE协同面：前端 UI 资产收敛**（2026-09-03 人类裁决：monaco/idepanel 嵌入 cherry 上游仓属方向漂移）——新建 `modules/模块8_IDE协同面/`（首个 TS 前端模块，独立 vite 构建链，monaco/xterm 随模块8），cherry 薄挂点消费产物；**核侧冻结登记 V7 范畴不解耦** | — | 模块8 独立构建可用 + cherry 零残留（grep）+ 回归零损 + 锚点对齐 + GN-004 通过 |
| T15 | C3：治理渲染视觉区隔（S4 后工作，落点随 T14.5 模块8 载体） | — | 治理块与工作区视觉可区分（截图证据） |
| T16 | D：S3b 残余——④-c/④-d 权限探针（统一通道下）+ 7.2 红线核对 | — | 4 探针全符合 + 红线全未触发 |
| T17 | E：整体人类闭合活测（**四场坐签**：治理链路场 / 渲染观感场 / IDE 实证场 / 人机协同场） | [V] | §四 A 四场全过 —— **备注（2026-09-30）：T17 由 f13 支线机械活测承载（人类批准）；逐案对照表见 [ledger/46](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/ledger/46_F13对齐S4.5与AGENTS414收口.md)（已达成 14 / 部分 8 / 无证据 0）；判据原文不改）。** |
| T18 | F：收口——回归总对账 + 锚点收口（缝接表 S4.5 行 / current-note / 三处 spec 终态）+ GN-004 T3 + 人类批准 MVP-1 | [V] | T3 通过 + 人类批准 |

#### T12 要素表（设计书必须逐项决策的清单——下限为人类所列七项，补全项为执行者按完整系统口径主动追加）

| # | 要素 | 设计书必须回答的问题 | 已知易翻车点（设计书须给对策，活测场④ 对应验证） |
|---|------|---------------------|------------------------------------------------|
| E1 | IDE↔agent 通讯契约 | 通道选型（HTTP / WebSocket / SSE / IPC 复用）？消息 schema 与版本化？断连重连语义（与 F-F bus 缓冲/回放选型联动）？ | 断连窗口丢信号 → 状态撕裂；与 T6 U6→UI 链路协议不一致 → 双协议维护债 |
| E2 | 工作区显示幂等 | agent 操作的工作区在 IDE 如何呈现？同一工作区状态重放/刷新如何保证不重影、不撕裂？ | 重复渲染同一文件状态；IDE 重开/重连后状态与 agent 侧账本不一致 |
| E3 | 资源管理器 → 聊天框 | 文件/目录从 IDE 资源树拉入对话作上下文的交互与数据形态（引用还是内联？大小/类型上限？） | 大文件/二进制/编码边界；拉入后文件变更导致引用内容漂移 |
| E4 | 行选中 → 聊天框 | 编辑器选中行（含行范围）拉入对话的交互与锚定语义（行号随文件变更漂移如何处理？） | 行号漂移后引用错位；选中内容与被拉入快照不一致 |
| E5 | 对话流 → IDE 跳转 | 对话流中的文件引用（**尤其关键裁决文档/锚点资料**）点击跳转 IDE 对应文件+行的协议与降级（文件不存在/行越界时如何呈现） | 路径解析错链（工作区根/跨仓）；跳转目标缺失时静默无反应（红线） |
| E6 | coding 过程实时追踪 | agent 的编辑/命令在 IDE 实时可见的形态（编辑高亮流？操作时间线？）；与终端面板/diff 面板的关系 | 高频事件刷屏与性能；事件丢失后追踪视图与真实文件状态不一致 |
| E7 | 第五异步端幂等（IDE 端） | IDE 端纳入幂等体系：agent 对 IDE 侧副作用（apply 编辑/打开文件/执行命令）的幂等键与重放语义；agent 编辑 vs 人类同时编辑的冲突裁决语义 | 重复 apply 同一片段；与人类未保存编辑互相覆盖；恢复重连后重复执行 |
| E8+ | 执行者主动补全项 | 按「完整人机协同 agent 系统」口径自查——候选方向（不限于）：diff 编辑权归属与冲突提示、诊断/问题面板与 agent 修复循环联动、断点续传时 IDE 状态恢复对齐、治理信号（awaiting_human/裁决角标）在 IDE 状态区的统一呈现、锚点/裁决文档在 IDE 中的定位打开 | 补全项的翻车点由设计书自列 |
~~~

---

## 文末审计表

| 节 | 内容 | 源文件 | 原行段 | 字符数 | sha256[:12] |
|---|---|---|---|---|---|
| §1 | spec.md 标题下修订记录 v1~v3（原文） | spec.md | L3-L7 | 1343 | `f7785ad90a8c` |
| §2 | spec.md §八(1) 工程过程（原文） | spec.md | L275-L275 | 1252 | `3f18a58e7e88` |
| §3 | spec.md §八(2) 交接状态（原文） | spec.md | L276-L276 | 791 | `c495278a67d3` |
| §4 | spec.md §八(3) 最终结果 + 口径追加 2026-10-07（原文） | spec.md | L277-L278 | 1207 | `abeaa9541442` |
| §5 | spec.md 压缩弃取原文（§〇 裁决记录 L21-28 + §七 归档口径 L253 + §七 二次审查行 L268） | spec.md | — | 1386 | `670ab81f1f11` |
| §6 | tasks.md §任务列表 原文（压缩前；含 T8 注记 / T14 行 / T16-T18 块） | tasks.md | L13-L162 | 12266 | `333c5f4e57c7` |
| §6b | tasks.md §Subagent 台账 T16/T17 行（原文） | tasks.md | L211-L212 | 533 | `9403f6a3da2d` |
| §7 | checklist.md §一 机械化检查点 原文（压缩前） | checklist.md | L7-L148 | 10094 | `091f7945b262` |
| §8 | checklist.md §三 人类闭合审查 原文 | checklist.md | L159-L195 | 6916 | `9183d46ef31e` |
| §9 | checklist.md §四 压缩弃取原文（L204 F22 链 / L205 指针） | checklist.md | — | 779 | `fc181325c7a3` |
| §10 | spec.md §三 子步骤表 + T12 要素表（原文，第三波压缩弃取） | spec.md | 表段 | 3651 | `ef63e9659032` |

