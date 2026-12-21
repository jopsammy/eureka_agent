# F702-kernel-potential-release · 定形面（spec.md）

> **锚位**：四锚点之「定形面」（定形 = 本文件 / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`）；另配 `note.md`（三段交接）与 `FOLLOWUP.md`（29 缺口逐条追打表）。
> **定位**：F702 支线的**不变量 / 闭合判据 / 输入输出契约 / 接口 / 红线**。读者 = 验证者、人类、独立审查方。
> **生命周期**：**基线（少变）**；新工作走追加批（append-only），不覆写已闭合结论。
> **性质**：本文件是 `test_reports/kernel_potential_audit/final/REPORT.md`（v1.3）路线图的**执行化改造**，不是对审计结论的重定义；审计数字与口径以报告原文为准。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `F702-kernel-potential-release` |
| 分级 | `L2`（Q2/Q3 均为「是」：多分支、多共享写面、跨会话/跨装置） |
| 版本 | `v1.4`（规划草案；含人类 2026-11-19 V1/V3/V4 裁决） |
| 建立日期 | `2026-11-19` |
| 三值状态 | `未闭合`（四锚草案已落；待 GN-004 观察 + 人类 [V] + Homura 固定） |
| 规划执行者 | F702 规划锻造中层（`X4-kongming-spec-forge` 九步 + `G0` 元纪律） |
| 执行门 | **F701-a 闭合 + R15 终止语义收口（W1 写面冻结）**；门未过不得执行产品改动 |
| 独立审查 | **GN-004 CAUTION（无 HARD）；v1.2 10 条 + v1.3 O1–O6 已处置；人类 V1/V3/V4 已裁**；主线程可再观察；本中层不宣称闭合 |

## 一、Why（目的与价值）

- **目的**：把核潜力审计已识别、但停留在路线图的 29 条缺口与 4 条人类轴心验收，升级为**在 F701-a / R15 冻结后可执行**的支线，使新核从「核内更快」变为「人类可见、可可靠交付、能力不受旧假设压制」。
- **价值判据**（可验收，不写形容词）：
  1. **新核 UI 文本实时可达**：S2 H1/H2 从 `BLOCKED(renderer_event_contract_mismatch)` 变为 n=21 可采；`.message-assistant > 0`；store block 不再 `unknown`。
  2. **P0 四条全闭合**：G20（文本映射）、G01（事件可靠投递）、G03（终态契约对齐）、G02（工具轮解除硬上限）各有独立证据，且不把 `BLOCKED/UNDECIDABLE` 写成 PASS。
  3. **能力与读面回收可量化**：5 步工具任务账本达成率 0%→目标≈100%；busy 读面 8.429ms/4842B→1.743ms/374B（N=103）；catch_up ≤350ms 后才接 readmodel；容量参数与 SSE 入口护栏分别落地（C4a/C4b）。
  4. **回归门可执行**：P0 修完后产出 Baseline v1（n≥50、4 核心格 + 长任务/嵌套），v0 仅作方向性基线。

## 二、不变量（基线，少变）

| # | 不变量 | 理由（为什么不能被便利性侵蚀） |
|---|---|---|
| J1 | **执行门先行**：F701-a 闭合 + R15 终止语义收口前，F702 不改 `session/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py` | 同文件单写；R15/F701-a 写面优先，抢写会造成语义双源与假闭合 |
| J2 | **D1 冻结**：工具轮次**不设产品硬上限**；保留**非计数型安全阀**（无进展检测 / 单 run 墙钟与资源预算 / 人类或治理 interrupt） | 安全阀不得表述为「轮次上限」；硬截断是旧假设 |
| J3 | **D2 冻结**：G01/G03 只在 R15 收口后的 F702 落地，不并入 R15 | 两条支线语义不同，合并会模糊终止语义修复与适配 |
| J4 | **D3/V3 冻结（人类 2026-11-19）**：bash 为**完整开放 shell**——任意命令可执行，**不设审批门、不设沙箱/逃逸防护**；`public/` 仍保护，但由 **OS/ACL/受限令牌/只读挂载**保证（不靠命令解析/审批门） | **人类明示能力优先（解放一切枷锁）**；`public/` 只读由 **OS 层**保证；这是人类明示的设计选择，不是安全缺口 |
| J5 | **D4 冻结**：先静态补覆盖；P0 修完再跑 Baseline v1（n≥50、4 核心格 + 长任务/嵌套）；v0 只作方向性基线 | 当前 v0 受 G01 污染、p95≈第二大值，不可作回归门 |
| J6 | **D5 冻结**：审计报告与裁决档已落盘；`current-note` 的 `status_20261119` **已为 29**，主线程 closeout 只**核实并保持 29**；F702 中层不写 `current-note` | 全局现状唯一权威是 current-note，子代理只读 |
| J7 | **`public/` 保护**：任何 public 契约变更走 s0601 + 人类 [V]，由 Geass 执行；不得直接编辑 | 契约是物理载体，不是可变代码 |
| J8 | **单一真相源**：核真相权威；桥与 UI 只投影，不写第二真相；不双写、不双库 | 防 4096 暗路 / 双真相 / 假闭合 |
| J9 | **共享面不重启**：共享核 / 桥不因 F702 重启或替换；测试用隔离实例/offset；跨支线清场只按自身 PID 树 | 重启共享面会重置他路会话，属跨支线事故 |
| J10 | **写面令牌**：同文件严格串行；同目录不同文件是调度边，不按目录一刀切串行；令牌按文件族登记 | 防伪并行、覆盖写与互阻 |
| J11 | **三值状态**：`已闭合 / 未闭合 / 当前不可判定`；前置/装置不满足写 `BLOCKED`，观测未发生写 `UNDECIDABLE`，二者不得写成 PASS | 假绿比红更危险 |
| J12 | **G2 closeout 归主线程**：任务闭合时**核实并保持 29** + 更新 F702 状态到 `current-note`；F702 只提供 closeout 输入 | note 不替代 current-note |
| J13 | **R15 / F701-a 写面优先级**：`session/**`、`event/**`、`contracts/**`、`aep/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、cherry mirror/stop 以两支线冻结节奏为准 | 报告 §8 的「仅 G05 不重叠」**只对参数部分 C4a 成立**；G05 的入口护栏 C4b 在 `session/http_api.py`，属 R15 E9 写面（gaps.json G05 code 已证） |
| J14 | **模型口径**：真实 provider 只用 `deepseek-flash`；密钥只读注入，不落盘 | v47 纪律；换模型须人类显式授权 |
| J15 | **预算护栏**：单测/复跑 ≤5min；MDLT 单案 ≤120s；`avail ≥6144MB`；本进程 RSS ≤1GB（重载 renderer 例外须审批 2048MB） | 防系统崩溃与 agent 呆滞 |
| J16 | **29 + 1 口径**：产品缺口 29 条（P0 4 / P1 10 / P2 15）；G18（桥建会话残差）为 **29 外单列 UNDECIDABLE**，不计入 29；器械假象 3 条不计入缺陷 | 与报告 v1.3 对齐，防重复计数 |

### 2.1 [V] 价值判断节点（双重闸门：独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| V1 | **已裁 = A（2026-11-19）**：`interrupt()` 接入 F701-a 已建的 **TX4 14 字段事务终态**；两条终态写路归一。A2 不再等待 V1；若动 public schema 按需 s0601。证据目标：桥 `/state` 200 + ≤5ms + 14 字段（替代 503 + 566–628ms） | 已裁（A2 直接执行） | 契约级；实现回退方案②须人类重裁 |
| V2 | **待裁**：G07 公共事件契约 MINOR——解除「一条 part.text、无 delta」钉死 + 契约字面漂移修正 | E1 落盘前 | 公共契约版本推进；契约测试同批 |
| V3 | **已裁 = 完整开放 shell + public/ OS 只读（2026-11-19）**：任意命令可执行；**不设审批门、不设沙箱/逃逸防护**；`public/` 写尝试由 **OS/ACL/受限令牌/只读挂载**拒绝 | 已裁（B2 直接执行） | 能力优先；public/ 保护在 OS 层，不靠命令解析/审批门 |
| V4 | **已裁 = B（2026-11-19）**：`task` **默认异步 + 同步兼容开关**；父 worker 不被 child 轮询阻塞；保留同步回退路径 | 已裁（B6 直接执行） | 默认臂父 worker 释放、fan-out >1；开关臂行为与现状一致；迁移/回滚证据必留 |
| V5 | **G19 `tool_intent` 策略取舍**：词表扩展 vs 默认可视工具 vs 维持硬门 | B8 实现前 | 策略取舍，非纯实现 |
| V6 | **Baseline v1 的 4 核心格**：默认取 B1 建会话 / B3 首文本 / B7 经桥 / B9 停止 + 长任务 5 轮 + 嵌套链；**人类知悉即可**（低风险默认，不阻断） | F4 跑前 | D4 已定 n≥50；默认口径在案，人类可改 |

> **裁决状态（2026-11-19）**：V1=A、V3=完整开放 shell + public/ OS 只读、V4=B 已裁；**V2 仍待裁**；V5 待裁（低风险口径）；V6 为知悉项。V2 未裁前 E1 不得落盘；其余已裁项不再阻断 A2/B2/B6。

## 三、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 / 点 | 证据形态 |
|---|---|---|---|
| FC0 | 四锚 + `note.md` + `FOLLOWUP.md` 齐备；点级矩阵 / 冲突图 / MIS / 调度 / 台账 / 双通道计划完整；三值逐点标注 | 规划层（本中层） | 静态文件断言 + 交叉引用核对 |
| FC1 | **事件/文本/终态交付面闭合**：A1–A6 全过；G20 端到端联验（A3+D5）；新核 UI 文本可达 | A1–A6, D5 | 端口速率 / 投递对账 / 契约测试 / S2 H1/H2 |
| FC2 | **能力与策略面闭合**：B1–B9 全过；工具轮无产品硬上限且有非计数安全阀；**完整开放 shell（任意命令）+ public/ OS 只读 + 无审批门**；lease/孤儿/嵌套一致（含 B6 默认异步/同步开关双路径） | B1–B9 | 账本 0%→≈100% / 任意命令执行 / public 写 OS 拒绝 / 双路径迁移证据 / lease 对账 |
| FC3 | **读面/容量面闭合**：C1–C3 + C4a + C4b + C5 + D8 全过；定向 busy、catch_up 批事务、capacity 单点、SSE 入口护栏、run_start_seq 采信 | C1–C3, C4a, C4b, C5, D8 | N=103 读写对比 / catch_up 计时 / 饱和测试 / 桥 trace |
| FC4 | **cherry 寻址与消费面闭合**：D1–D7 全过；无 4096 暗路；**TX4 14 字段 canonical 终态**有生产消费者；集群树 BFS 可控 | D1–D7 | 静态断言 / renderer 测试 / 注入 canonical / live |
| FC5 | **增量投影面闭合**：E1→E2；契约先解钉，再实施 delta_sink；不产生写放大/fencing | E1, E2 | 契约测试 / probe4 首可见提前 / 回归 |
| FC6 | **人类轴心验收与 Baseline v1**：F1–F5 按四值判据产出；S2 H1/H2 n=21；H4 分段可归因；Baseline v1 n≥50 | F1–F5 | MDLT 证据包 / 逐段计时 / 基线报告 |
| FC7 | **逐条追打覆盖**：`FOLLOWUP.md` 29/29 行有 point ID / 串并行 / 前置 / 验收 / 证据 / 回退 / owner / 是否 s0601-[V]；G18 单列不混入 | 全点 | 29 行逐条核对 + 计数断言 |
| FC8 | **执行门与写面纪律**：门未过不执行；每个同文件点有令牌顺序；无共享核/桥重启；无 public 直改 | 全点 | gate 记录 + token 台账 + 差异清单 |
| FC9 | **G2 全局锚点同步**：主线程 closeout **核实并保持 29** + 写入 F702 状态 / P0 / Baseline v1 结论（W6；依赖 FC1–FC8（FC9 即 G2，不自含）） | 主线程（非本中层） | current-note 差异 + closeout 记录 |

> **双向覆盖**：FC1↔A1–A6/D5；FC2↔B1–B9；FC3↔C1–C3/C4a/C4b/C5/D8；FC4↔D1–D7；FC5↔E1–E2；FC6↔F1–F5；FC7↔全部 36 点；FC8↔全部点；FC9↔G2。检查表逐条映射见 `checklist.md §一`。

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 核潜力审计报告 v1.3（29 缺口 / 4 人类裁决 / 路线图） | `test_reports/kernel_potential_audit/final/REPORT.md` | 稳定（只读） | 阻断规划；不得以旧版 v1.0/1.1 替代 |
| 2 | 机器可读缺口与指标 | `final/gaps.json`、`final/metrics.json` | 稳定（只读） | 以 REPORT.md 表格为准 |
| 3 | 人类轴心 UI 测量 | `wave5b_humanaxis/{s1_scale,s2_scale,s2_scale_fixed}/summary.json` | 稳定（S2 H1/H2 为 BLOCKED） | 保留 BLOCKED 状态，不写 0 |
| 4 | 同窗时钟对账 | `wave5a_clock/reconcile/matrix_summary.json` | 窗口相关 | 不得跨窗比较；2.24s 仅历史值 |
| 5 | F701-a 四锚与状态 | **`.eureka/.anchors/specs/F701-a/**`（Homura 固定权威；`FIXED.json`，17/17 sha）** | 整体未闭合（W1 已启动/在推） | 执行门未过 → 全支线 `BLOCKED(execution_gate)` |
| 6 | R15 四锚与写面 | `.trae/specs/r15-stop-scope-identity/**` | 未闭合（W1 未冻结） | 同上；只允许规划 |
| 7 | 公共契约 | `public/schema/**`、`public/interface_stub/**` | 只读 | 变更走 s0601；不可用则阻断对应点 |
| 8 | 全局现状 | `current-note.md` | 只读（主线程写） | 子代理只读；不得代写 |
| 9 | 四锚模板与方法论 | `.eureka/specs/_template/**`、`X4` references | 稳定 | 不得跳过模板自造四锚 |
| 10 | 人类裁决 D1–D5 | 报告 §0.5 + `.trae/documents/20261118_模块0_核潜力审计总报告与裁决.md` | 冻结 | 阻断；不得自行改写 |

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 29 缺口的修复与证据 | 主线程 / 人类 / GN-004 | FC1–FC7 | `test_reports/f702/**`、模块代码差异 |
| 2 | G20 端到端文本可见 | cherry 用户 | FC1 / FC6 | S2 H1/H2 证据包 |
| 3 | Baseline v1（n≥50、4 格 + 长任务/嵌套） | 回归门 / 后续支线 | FC6 | `test_reports/f702/baseline_v1/**` |
| 4 | 契约变更（s0601 事务） | 下游模块 | FC5 | `public/schema/**` + CHANGELOG |
| 5 | G2 closeout 输入 | 主线程 | FC9 | `current-note.md`（主线程写） |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| F701-a（程序伞） | 终止/桥/集群树语义闭合 | 适配层与消费侧修复 | `session/**`、`event/**`、`contracts/**`、bridge | 严格前置（执行门） |
| R15（停止作用域） | W1 写面冻结、canonical `session.status` | G01/G03/G20 适配 | `session/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、cherry mirror | 严格前置 + 同文件串行 |
| F34（终止测量） | `D_total` 定义与分段口径 | H4 分段归因 | 测量口径 | 接口（口径对齐） |
| `public/schema` | 事件/终端/子树上位契约 | s0601 MINOR / additive | 契约文件 | 严格（s0601） |
| cherry 主进程 | 事件映射、mirror 寻址、轮询 | TYPE_MAPPERS、fail-closed、增量 | `EurekaAgentService.ts`、`OpenCodeKernelManager.ts` | 同文件串行 |
| cherry 渲染层 | canonical terminal、busy | 状态机、哨兵、BFS | `subagentState.ts`、`turnConvergenceSentinel.ts`、`useChildSessions.ts` | 文件级隔离 |
| 模块0 适配层 | 桥/容量/账本 | 映射、容量参数、身份判据 | `u0_http_bridge.py`、`u0_kernel_adapter.py`、`u0_capacity_params.py` | 同文件串行 |
| F40 测试适配器 | 唯一测试入口 | 全部机测证据 | 装置 | 严格（入口纪律） |

## 七、红线（写边界与禁止操作）

- **规划态写面**：仅 `.eureka/specs/F702-kernel-potential-release/**`。不得写 `public/`、`modules/`、`cherry-studio-v1.9/`、`.eureka/.anchors/`、`.trae/`、`AGENTS.md`、`current-note.md`。
- **执行期写面白名单**（门后、逐文件令牌）：见 `topology.md §六`；未列文件默认不可写。
- **禁止动作**：
  1. 门未过改 `session/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`；
  2. 直接编辑 `public/`（契约变更必须 s0601 + Geass）；
  3. 共享核 / 桥重启或按进程名清场；
  4. 同文件并行双写 / 以「同目录」为由一刀切串行或伪并行；
  5. 用固定 sleep / 加大超时兜底 SSE 丢帧；用短回复（"OK"）做流式 A/B；
  6. 把 `BLOCKED` / `UNDECIDABLE` 写成 PASS / 0；把 B9 当 `D_total`；跨窗比较 B4；
  7. 把 W4-06 与 G01 合并修；把状态全表当缺陷；
  8. 在 R15 未冻结前动 cherry 的 R15 区段（E2/E3/E11）。

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| R15 / F701-a 窗口迟迟不冻结 → 全支线阻塞 | 规划先行；W1 仅做门后零冲突点（E1/C4a/F3 的准备）不落产品；状态记 `BLOCKED(execution_gate)` |
| G01 根因三选一未定（游标/订阅时序/写帧） | A1 先做机制取证（端口速率 + 投递对账），再定修形；保留 50ms 轮询回退开关 |
| G03 TX4 终态写路影响事务/幂等/租约 | V1=A 已裁：接 TX4 14 字段；实现期严控幂等/租约；事故回退方案②须人类重裁 |
| G20 映射错误导致重复渲染/队列膨胀 | 映射用生命周期三态（started/delta/ended）+ 幂等键；保留旧 mapper 回退 |
| G02 放开轮次放大 token/事件压力 | B1 与安全阀同批；资源预算/无进展/interrupt 先行；回退恢复上限 |
| G08 完整开放 shell 的能力风险（人类已明示接受） | 不设审批门/沙箱；`public/` 只读由 **OS/ACL/只读挂载/受限令牌**保证；回退：事故暂停 shell（需人类确认） |
| Baseline v1 测量窗口与共享装置冲突 | 一套 self-iteration 串行；offset 领用；不得与 dev 抢口 |
| W4-12 无 profile → 恒 UNDECIDABLE | 只读旁路测量设计；无埋点不报红；标 `当前不可判定` |
| 29 条覆盖遗漏 / 重复计数 | `FOLLOWUP.md` 逐条对账 + 计数断言；G18 单列 |

## 九、独立审查记录

- `2026-11-19`：GN-004 独立复核 = **CAUTION（无 HARD）**，列 10 条必须修；已按 `note.md §二.2` 全部处置并升 v1.2。反馈仅作输入，闭合仍由主线程/人类裁决。

## 十、交接状态（三段，强制）

- **(1) 工程过程**：读报告 v1.3 / gaps / metrics / wave5b / wave5a / 模板 / F701-a / R15 / current-note → 定档 L2 → 规划五问 → 35 点矩阵 → 只读叶复算（36 点/MIS 12）→ 冲突图/MIS/调度/委派树 → 落四锚 + FOLLOWUP → 自跑 SP-01..09。
- **(2) 交接状态**：四锚草案已落，`未闭合`；执行门未过（F701-a 整体未闭合、R15 未冻结）；[V] V1/V3/V4 已裁、V2/V5 待裁（V6 知悉）；GN-004 CAUTION 已处理（v1.2+v1.3）；人类 V1=A / V3=完整开放 shell+public OS 只读 / V4=B 已裁（v1.4）；**V2 仍待裁**；**F702 尚未经 Homura 固定**。
- **(3) 最终结果**：产出 6 个文件（spec/topology/tasks/checklist/note/FOLLOWUP）；29/29 缺口有追打行；36 点、6 波次、8 个 [P] 组；MIS 结构 12 / 首批 3 / 实际宽度 3；未闭合项与接续入口见 `note.md §二/§三`。

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| F701-a / R15 未冻结 | 停在规划态；不 spawn 执行叶；状态 `BLOCKED(execution_gate)` |
| A1 无法定位 G01 根因 | 保留 50ms 轮询开关；A1 记 `当前不可判定`，A2 不启动 |
| V1=A 实现受阻（TX4 不可用） | 回退方案②须人类重裁；A2 设计/契约经 s0601 调整 |
| G20 映射导致渲染回归 | 回退旧 mapper + GetHistory 兜底；A3/D5 记 `未闭合` |
| Baseline v1 被 G01 污染 | 回退 v0 方向性基线；F4 记 `BLOCKED(contaminated)` |
| 共享面冲突 / 资源不足 | 停手、保留 partial 证据、按 §4.15 协同；不私了 |

## 十二、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC0 | `.eureka/specs/F702-kernel-potential-release/**` | `note.md` |
| FC1（A） | `test_reports/f702/a/**` | `tasks.md` 台账 + `note.md` |
| FC2（B） | `test_reports/f702/b/**` | 同上 |
| FC3（C） | `test_reports/f702/c/**` | 同上 |
| FC4（D） | `test_reports/f702/d/**` | 同上 |
| FC5（E） | `test_reports/f702/e/**` | 同上 |
| FC6（F） | `test_reports/f702/f/**` | 同上 |
| FC7 | `FOLLOWUP.md` | `checklist.md` |
| FC9（G2） | `current-note.md`（主线程） | `note.md` closeout 输入 |

## 十三、变更区（append-only）

> v1（`2026-11-19`）：初版。依据审计报告 v1.3 + D1–D5；35 点；门控执行；不写 `.anchors`。
> v1.1（`2026-11-19`）：拓扑复算后修正——G05 拆 C4a（capacity 参数，不占 R15）/ C4b（`http_api` SSE 入口护栏，属 R15 E9）；总点数 35→36；MIS 结构 11→9（DEV-SI 装置互斥：D5/D6/F3 不可同集）；令牌补 4 项；F4 依赖补 D5；详见 `note.md §二`。
> v1.2（`2026-11-19`）：GN-004 CAUTION 10 条修正——MIS 全局重算 **12**；T-bridge/event-http 链统一；令牌 25；F701-a 固定事实；current-note 已 29；补 G2 节点；D5 前移；详见 `note.md §二.2`。
> v1.3（`2026-11-19`）：GN-004 v1.2 增量复审 O1–O6 清零——O1 令牌 25；O2 §4.2 DEV-SI 补全并注明 MIS 入口；O3 C4a 装置统一 ISO-KB；O4 G2 依赖改 FC1–FC8(+G2)；O5 点级三值与批次动作态分离；O6 W2 序改 A1→A2→C4b→A3→A5→A6。
> v1.4（`2026-11-19`）：人类 [V] 裁决——V1=A（interrupt→TX4 14 字段事务终态；A2 不等 V1）；V3=完整开放 shell + public/ OS 只读（无审批门/沙箱）；V4=B（task 默认异步 + 同步开关）；V2 仍待裁；同步 FC2/FC4/J4 与三锚。
