# f36 · 核独立看护（停实例不连带杀共享核/桥）· 定形面（spec.md）

> **W1-β 重排覆盖（2026-10-23）**：W6 集成 / W7 收口并入串行 infra train，与 f34 final、f27 MDLT 共享核/桥窗口错峰；不得单方重启共享核/桥。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **立项依据**：人类 2026-10-19 裁决——dev-抢问题 C 类**根因**：offset 实例的 electron 树**托管共享核 4096**，停任一实例整树**连带杀共享核 + 桥 8770**（f24 CG-C3 实证）。**修复 = 让核像桥一样独立看护**（脱离任一实例树）。**另立基建支线；立完直接加入 W1-β**。
> **锚位**：本支线四锚之「定形面」（topology/tasks/checklist 已补，见 §六）。
> **状态（2026-10-23 对齐）**：B2 的 W2/W8/W3/W4 已完成；W5 真机批有证据（B-01/B-02/B-03/B-05/B-07/B-09/B-06/B-11 等，含部分项）；**W6 集成 / W7 收口未完成**，f36 未闭合。重启共享核/桥前仍须协同通告。
> **原状态**：**B0 设计产出（v7：呈裁前观察项 O-1~O-14 文本补丁，2026-10-20）——设计-only，未落代码；未闭合（人类裁定 D1/D4/D5/D8/D9 与 D15 已确认；GN-004 审查 T3（本次交付前审查）+ 人类批准 C-f36-1 仍待）**。
> **批号**：**v7**（与 `topology.md` / `tasks.md` / `checklist.md` / `note.md` / `ledger/B0_design.md` / `ledger/D15_canonical_lease_ports.md` 同批号；v5 = D15 确认并入批，v6 = D15 观察项修补批，v7 = 呈裁前观察项 O-1~O-14 文本补丁批）。

## 一、目的

- 使**共享核（4096 段）**与**桥（8770）**一样**独立于任一 dev 实例树**：实例重启/停止**不连带**杀共享核/桥；共享面生命周期由独立看护管理（类比桥「方案 b 独立看护」）。
- 服务于 §4.15「多开并行不互阻塞」：消除「停 A 实例杀共享核 → 影响全部支线」的架构耦合。

## 二、不变量

| # | 不变量 |
|---|---|
| I1 | 共享核/桥独立看护，**不随任一实例树生灭**；重启/替换走协同一通告。 |
| I2 | 实例 offset 隔离承诺成立（停实例只影响本实例端口/进程）。 |
| I3 | 资源护栏（§4.16）与容量单点（§4.15）沿用。 |

## 三、闭合判据（v3 定稿措辞）

| # | 判据 | 承载 WP | 证据 |
|---|---|---|---|
| C-f36-1 | 停任一 offset 实例（**含基线**），共享核/桥 **owner PID 不变**；改前 RED 必死、改后 GREEN 存活 | W2 / W3 / W5 | 前后 PID/端口 owner 对比 + **owner 前置断言**（RED：`kernel.ParentProcessId == 被测实例 electron pid`；GREEN：`== guard pid`）+ 红先证两跑 + 器械自检（`test_reports/f36/pre/**` 的 **B2-0 RED** + `test_reports/f36/**` A-12/B-02/B-03 GREEN） |
| C-f36-2 | 共享核独立看护：guard + healthz + **有界 respawn（D5 42 次）** + lease + **freshness（互斥三段）** + 单实例互斥 | W2 / W4 / W5 | 单测 A-01~A-06/A-10/A-11/**A-20** + guard events + lease/guard heartbeat |
| C-f36-3 | 启动链兼容：GUI `ensureReady` **attach-only**、start_dev 不托管核、U0 桥寻址不退化、**F4 reload 生效**、**端口解析单源（含 `start_dev` 不自算）** | W3 / W4 / W6 / **W8** | 集成测试 B-01/B-04/B-07 + 静态断言 A-07/A-08 + A-10a/A-10b/A-10c/**A-10e/A-10f** |
| C-f36-4 | 锚点登记 + 加入 W1-β 列车 | W1 / W7 | 四锚 diff + current-note / 协同锚点登记 |
| C-f36-5 | 无回归：**会话创建**/配置 reload/桥 `kernelChannel` 恢复；资源护栏与无窗成立 | W5 / W6 | **B-09**（会话创建）/B-05/B-07/B-08 + A-13/A-14 |
| **C-f36-6** | **canonical 优先**：canonical 4096 空闲时核必绑 4096；lease `actualPort=4096` / `canonicalPort=4096` / `fallback.used=false` | W2 / W8 / W5 | A-15 + B-10（canonical 空闲分支）+ lease 字段 |
| **C-f36-7** | **非核占用时升序首个空闲回退**：canonical 被非核进程占用 → 核仍启动；guardian 按 4096→4115 **升序取首个空闲口**（O-6）；lease 记录实际口 + `fallback.reason`；消费方只读 lease 即连通 | W2 / W8 / W5 | A-16 + B-10 + 占用前后 owner/lease 对比 |
| **C-f36-8** | **陈旧租约回收**：lease 存在但 pid 死 / healthz 失败 → guardian 回收并重建，不产生第二核；`leaseId` 变化。**`ours_unhealthy` 条件化（2026-10-21 C-3-C，阈值 3）**：同一 `(port,pid)` 连续 3 次 healthz 失败才 reclaim；未满 3 次 fail_loud 保留现场；恢复/变化即清零。**含 guard 重启 + lease 丢失 + 核活于回退口（4097）→ 全候选区间归属探测收养，核数=1**（W-1） | W2 / W4 / W5 | A-17 + **A-22/B-12** + `c3c` + leaseId/进程数证据 |
| **C-f36-9** | **篡改投影仍按 lease 连通**：`runtime_ports.json` 写错（4097/null）时消费方仍按 lease.actualPort 连通；投影不反向覆盖租约 | W8 / W5 | A-18 + B-11 + 篡改前后连通性 |
| **C-f36-10** | **单核单 guard**：同一时刻最多 1 个核 + 1 个 guardian（跨进程锁）；所有权谓词不误认非本工程进程（**B0 §4.9 操作化 + 三态矩阵**，O-5）；**不可判定占用者 → fail-closed + `undecidable`；多个本工程核 → `multi_kernel_anomaly`**（W-6）；**持有效 lease 时由周期区间扫描检出第二核**（O-8） | W2 / W5 | A-19（a/b/c/**d**）+ A-04/A-03 + **A-22** + 进程/owner 计数 |

> **WP 口径（v2/v3 统一，v5 扩 D15，v6 补 W-1/W-2，O-5/N-8）**：W1~W8 定义见 `topology.md` §二；本表与 `topology.md` §二/§三、`checklist.md` §一/§二、`ledger/B0_design.md` §十一逐字同映射。**W1 的执行只作设计面，不构成 C-f36-1~3 / C-f36-6~10 的运行期证据。** C-f36-6~10 的端口/租约语义正本 = `ledger/D15_canonical_lease_ports.md`（**已确认；v6/v7 修订**）。**契约落位口径（O-2）**：W2 先冻结 lease 字段集（临时契约）→ W8 联调 → W4 仅公共落位（不前移）。

> v1 原措辞（C-f36-1「停任一 offset 实例，共享核/桥存活（owner 不变）」/ C-f36-2「healthz + supervisor + 重启语义」/ C-f36-3「GUI ensureReady / start_dev 不再托管核为子进程」）保留于本 §五 修订记录，非静默删除。

## 四、写面与排期

- 写面（B2 起，v7 完整清单，D15）：
  1. `modules/模块0_核适配层/**`（新增 guard + **lease 写方** + sidecar；**全候选区间 4096→4115 归属探测/收养**，W-1）；
  2. `start_dev.py`（**含 `resolve_live_shared_kernel_port()` 降级为 D15 单源消费——lease → canonical 一次 → absent；删端口段扫描与 runtime_ports 反向覆盖；不确定不注入，N-1/D15**；**静态判据 = 正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit` 命中 0 + `scan_limit`/`base_fallback`/`SOURCE=scan` 三 token 零命中 + 红先证「改前命中 1」，O-1**）；
  3. `STARTUP.md`（runbook 同步：guard 独立启动 + **`PYTHONPATH=D:\eureka_agent\modules`（`cwd=D:\eureka_agent`）与 `import 模块0_核适配层, bridge_guardian` 前置自检（O-14）** + lease 检查 + 回退观察）；
  4. `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`（`KERNEL_PORT` const → 动态 lease 解析，attach-only）；
  5. **`cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts`**（消费方 lease 优先 + canonical 单次探测（**附身份谓词**）；**`resolveSharedKernelPort()` 残留消费方：删除或 lease 优先 + 健康/身份校验**，W-2；兼改 `__tests__/portSpectrum.r8c.test.ts` 与 `__tests__/OpenCodeKernelManager.u4b.test.ts` 的旧 4097 期望；`EurekaInstanceLauncher` 经该函数显示 `getInstanceInfo`/`preview` 属**继承**，非第二注入点）；
  6. **`cherry-studio-v1.9/src/main/apiServer/port_spectrum.json`**（kernel **canonical-first + fallback policy** 声明，D15；端口唯一声明面）；
  7. **`modules/模块0_核适配层/u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py`**（bridge / U0 消费方 lease 优先、不扫描；桥为共享面，须协同）；
  8. 若 D9=B 则加 `public/schema/kernel/kernel_sidecar.schema.json`（s0601 + Geass + 人类）——**W4 仅公共落位，不前移；字段集由 W2 先冻结（临时契约 + `leaseSchemaRev`，O-2）**。
- **cherry 参考资产改动授权登记（O-7）**：第 4/5/6 项属 §4.2 参考资产定向改造——**人类 2026-10-20 已授权**（`note.md` ⑤ + B2 变更档登记授权原文 + 日期 + 改动清单）；未登记禁止改动。
- **D4 语义（已确认，写入本 spec）**：
  - **基线** = **仅指 offset=0 的 dev-default 实例**（人类日常交互席位），**attach-only、永不 spawn/拥有核**。
  - **非基线** = 所有 offset N 实例 / 自迭代（SI）实例 / **MDLT 实例**；彼此可并行，**不得**套用基线语义。
  - **MDLT 纪律** = 一律使用 **offset 实例**（`EUREKA_SPECTRUM_OFFSET=N`），**不得以基线作为默认执行载体**，也不得把基线启停作为 MDLT 前置门；基线只做人类交互与最终观感验证。
  - **禁止**：把「基线固定」解释为「所有测试排队等基线」；把任一 offset 实例称作「基线」。
- 排期：**W1-β 内核列车**（人类 2026-10-20 裁定）：`f31 F4 部署窗 → f36 → f34` 串行；B0 设计不触共享面。
- 纪律：设计-only 批（B0/v2/v3/v5/v6/v7 修正、并入与修补批）不修改任何产品代码、不构建、不重启核/桥；**协同窗口判据 = 是否停/杀/占用共享核 4096**——A-12/B-02/B-03 的 RED、B-05 单杀、以及 **A-15/A-16/A-22/B-10/B-12（O-4 扩面）** 均走 `cross-branch-coordination` 通告 + 窗口；**核心 RED 在 B2-0（B2 首步）采集**。

## 五、修订记录

- **v1**（2026-10-19 ~ 10-20）：**立项 + B0 设计产出**。立项原措辞：「C-f36-1 停任一 offset 实例，共享核/桥**存活**（owner 不变）」/「C-f36-2 共享核/桥独立看护（healthz + supervisor + 重启语义）」/「C-f36-3 启动链兼容（GUI ensureReady / start_dev 不再托管核为子进程）」/「C-f36-4 锚点登记 + 加入 W1-β」。写面原措辞：「`模块0_核适配层/**` + 看护脚本 + `start_dev.py` 相关（须协同）」。B0 产出原措辞（原标 v2）：「B0 设计产出（`ledger/B0_design.md` v1）+ 四锚补齐 + 证据 `test_reports/f36/b0/readonly_survey.md`；判据细化为 C-f36-1~5；补 T2 列车排期与决策点 D1~D13；状态 = 未闭合（待 GN-004 + 人类）」。
- **v2**（2026-10-20，第一次阻断修正；原标「v3」）：GN-004 审查 T1 = 阻断（有界）→ F1/F2/F3 + O-1~O-8 逐条处置（详见 `ledger/B0_design.md` §〇 修订记录 v2）：新增 **W8 端口解析单源** + 决策 **D14**；D2/D3/D4 后果与写面更新（补 `portSpectrum.ts` / `port_spectrum.json` / `STARTUP.md`）；C-f36-3 增「端口解析单源」、C-f36-5 增 B-09；RED 语义纳入协同窗口；`tasks.md` B0 `actual agent id` 统一为 `ses_eaa86d68dffelZFdsAHuraSp6y`。
- **v3**（2026-10-20，**第二次阻断修正**，本批）：GN-004 审查 T2 = 阻断（有界）→ **N-1**（`start_dev.py:307-367` 第四套端口解析 + `:471-472` 无条件注入 → 降级为单源消费；发现链层 1 排除本机自动注入；D14=B 须断开该注入）、**N-2**（B2 增 **B2-0 前置 RED** + CP-f36-2a）、**N-3**（D2×D14 补全 9 组合、C 统一不可选）、**N-10**（freshness 改互斥三段）；建议项 N-4~N-9 一并处置。**仍为未闭合。**

- **v4**（2026-10-20，人类裁定）：D1=A / D8=A / D9=B（授权契约化）/ cherry 三文件授权；**D2/D14 原选项均不批准 → D15 端口方案（当时待人类确认）**；D4 = 基线固定 attach-only（基线仅指 offset=0 dev-default，非系统串行闸门）；D5 = 5 次连续 + 37 次 × 5 分钟 = **42 次有界**。D15 详情 = `ledger/D15_canonical_lease_ports.md`。
- **v5**（2026-10-20，**D15 确认并入**，本批）：人类**确认 D15**（规范端口优先 + 租约唯一权威 + 仅非核占用时固定顺序回退 + 消费方不扫描）→ ①新增 **C-f36-6~10**（canonical 优先 / 非核占用回退 / 陈旧租约回收 / 篡改投影仍按 lease 连通 / 单核单 guard）；②写面补 D15 消费方（`start_dev` 单源消费、`portSpectrum.ts`、`port_spectrum.json` canonical-first、`OpenCodeKernelManager.ts` 动态 lease、bridge/U0 消费方、lease schema）；③**D4 语义**写入本文件 §四；④**OB-1/OB-2/OB-3** 文本补丁落 `ledger/B0_design.md` §9.4（A-10e / freshness asOf 唯一源 + A-11 边界 / D15 回退代价）；⑤批号统一 **v5**。**仍为未闭合**（待 GN-004 T3 + 人类批准 C-f36-1）。
- **v6**（2026-10-20，**D15 观察项修补**，本批）：GN-004 对 D15 并入批判 **警示放行**；W-1~W-9 逐条处置（全文 = `ledger/B0_design.md` §〇 v6）：
  - **W-1（高）**：guard 重启 + lease 丢失 + 核活于回退口 → 只探测 4096 会跳过 4097 并在 4098 spawn 第二核。**修**：§三 C-f36-8 扩为「**全候选区间 4096→4115 先归属探测、再判空闲**」；新增通道 A **A-22** + 通道 B **B-12**（guard 重启 + 回退口收养，核数=1）；D15 §2.3/§2.7 同步。
  - **W-2（高）**：`portSpectrum.ts:193-214 resolveSharedKernelPort()` 仍只读 `runtime_ports` 且无健康校验；`EurekaInstanceLauncher` 经它取端口（`buildRegularSpawnEnv` 已删 env，但 `getInstanceInfo`/`preview` 仍显示旧投影）；既有测试 `portSpectrum.r8c.test.ts:32-49` 与 `OpenCodeKernelManager.u4b.test.ts:113` 仍期望 4097。**修**：§四写面第 5 项纳入 `resolveSharedKernelPort()` 处置（删除或 lease 优先）+ 两个测试文件；A-10 静态断言范围扩至该函数；`EurekaInstanceLauncher` 说明为「继承、非第二注入点」。
  - **W-3（中）**：旧口径（按主题 5 类、落点 6 处：A-06「连续 5 次」/ §十 D5 行 / §十五 D5 问题 / D3 发现链旧链 / D4「必须先落 W8 + D14」/ §十二 B3「A 14 + B 9」）统一改为 **D5 42 次 / D15 链 / D4 新语义 / A 22 + B 12**，并保留原文作废引文（全文 = B0 §〇 v6）。
  - **W-4（中）**：`tasks.md` 的 task_id 口径统一为「主线程从 task 工具结果捕获并回填 `ses_ea88e82f5ffeDfdiNbjGXjukrj`」；删除「叶内不自报/待回填」表述并留原文引文。
  - **W-5~W-9（同轮建议）**：两份 20261020 f36 变更档状态/路径/计数/出处更正（W-5）；canonical 探测加身份谓词 + A-19 第三分支（W-6）；A-21 静态扫描面钉死（W-7）；窗口证据路径统一 `pre/window.md`、契约名/kind/锁名/审查轮次命名统一（W-8）；A-20 补快速间隔与持续告警机判（W-9）。详见 `ledger/B0_design.md` §〇 v6 与 `test_reports/f36/b0/d15_merge_selfcheck.md` v6 节。
  - **仍为未闭合**（待 GN-004 **审查 T3（本次交付前审查）** + 人类批准 C-f36-1）；本批**不落代码、不构建、不重启、不 commit**。
- **v7**（2026-10-20，**呈裁前观察项 O-1~O-14 文本补丁**，本批）：O-1 静态判据改正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit` + `scan_limit`/`base_fallback`/`SOURCE=scan` 三 token 零命中 + 红先证「**改前必须命中 1**」（实测 `start_dev.py:357`）；O-2 契约两段式（**W2 冻结临时字段集 → W8 联调 → W4 仅公共落位，不前移**）；O-3 `tasks.md` §一 补两行 `task_id`（GN-004 `ses_ea875bdc9ffecpe222IFHwZKMb` / general `ses_ea86fd2a3ffegjRPGlgoHRqTRR`）；O-4 协同窗口清单扩至 **A-15/A-16/A-22/B-10/B-12**（判据 = 停/杀/占用共享核 4096）；O-5 所有权谓词操作化（字段级取法 + 不可得三态矩阵 → B0 §4.9）；O-6 回退统一「**升序首个空闲**」；O-7 退避统一 `[0,2,5,10,30]` 严格序列；O-8 有效 lease 下**周期区间二核检测** + A-19d；O-9 字段统一 `lease.actualPort`；O-10 审查轮次命名（**D15 并入复审（非 T3）** / **审查 T3 = 本次交付前审查**）；O-11 A-10c 单一出口（`actualPort` 或 `null`+WARN）；O-12 裁定出处（父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ` / 02:50·03:10·03:40）；O-13 note 补 EC-7 判定依据；O-14 A-21 证据力 + runbook `PYTHONPATH` + `bridge_guardian.py` 只读复用。**仍为未闭合**（待审查 T3 + 人类批准 C-f36-1）；本批**不落代码、不构建、不重启、不 commit**。

## 六、四锚索引与关键指针

| 锚 | 路径 | 内容 |
|---|---|---|
| 定形面 | 本文件 | 目的 / 不变量 / 闭合判据 / 写面排期 |
| 结构面 | `topology.md` | 工作图 / 点级矩阵 / 冲突图 / 独立集 / 委派 |
| 执行面 | `tasks.md` | B0~B4 批次 / 委派台账 / 双通道计划 |
| 证据面 | `checklist.md` | 判据↔WP 双向覆盖 / 测试矩阵 / 红先证 / 证据路径 |
| 设计件 | `ledger/B0_design.md` | 现状事实 / 根因链 / 架构 / 生命周期 / 决策点（D1~D15）/ **已判定项 + 不可判定项** / **OB 文本补丁（§9.4）** / **所有权谓词与二核检测（§4.9）** / 修订记录 |
| **端口方案（已确认）** | `ledger/D15_canonical_lease_ports.md` | **D15 = 规范端口优先 + 租约唯一权威 + 4096→4115 升序首个空闲回退（O-6）+ 消费方不扫描**；lease/guardian/消费方接口 |
| 交接 | `note.md` | 三段交接 + 七字段 + s0401 记录 |
| 证据 | `test_reports/f36/b0/readonly_survey.md` | E-01~E-51 + 运行时采样（§1.8 = v6/W-2 复核） |
| 自检 | `test_reports/f36/b0/d15_merge_selfcheck.md` + **`test_reports/f36/b0/v7_selfcheck.md`** | 四锚映射 / v6 W-1~W-9 处置 / **v7 O-1~O-14 处置** / grep 两跑自检（**非审查结论**） |

---

## 七、追认口径引用（2026-11-01，append-only）

- **追认口径（人类批#2 裁决 #4）**：2026-10-21 C-2「直接做」被**追认**为 `b10_b12_full` 批的**窗口流程等价授权**（仅合规性认定，不改变本 §三 C-f36-6~10 判据内容）；该批证据**降级为辅助**，**`C-f36-6/7/8/10` 的最终依据 = W6 合规窗口新证据**（`b10_b12_full` 不得单独判闭合）。
- 执行边界与偏差登记 → `checklist.md §十二`；门位与回退 → `topology.md §九`；W6 最小窗口方案（**不执行**）→ `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md`。
