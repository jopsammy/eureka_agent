# f36 · 核独立看护 · 执行面（tasks.md）

> **W1-β 重排覆盖（2026-10-23）**：W6 集成 → 核构建/部署 → W7 收口为串行 infra train；W5 证据为真机批，W6/W7 未闭合（旧“W5 未执行”为历史）。共享核/桥窗口须与 f34/f27 错峰并协同通告。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **锚位**：f36 四锚之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 证据 = `checklist.md` / 交接 = `note.md`）。
> **生命周期**：滚动；新工作追加批（append-only）。
> **批号**：**v7**（与 `spec.md` / `topology.md` / `checklist.md` / `note.md` / `ledger/B0_design.md` / `ledger/D15_canonical_lease_ports.md` 同批号；v5 = D15 确认并入批，v6 = D15 观察项修补批，v7 = 呈裁前观察项 O-1~O-14 文本补丁批）。
> **纪律**：B0 = 设计-only；不修改产品代码；不构建；不重启核/桥。
>
> **修订记录**
> - v1（2026-10-20）：B0 设计批建立。
> - v2（2026-10-20，第一次阻断修正）：GN-004 审查 T1 = 阻断（有界）→ 补 **W8 端口解析单源**（B2 任务）、**D14** 裁定项、B-09 会话创建、B 组逐案红先证、A-12/B-02/B-03 协同窗口；B0 台账 `actual agent id` 统一为 `ses_eaa86d68dffelZFdsAHuraSp6y`（来源 = 主线程 task 返回），删除「当前不可判定」表述。（F1/F2/F3 + O-1~O-8）
> - v3（2026-10-20，二次阻断修正）：GN-004 审查 T2 = 阻断（有界）→ **B2-0 前置 RED 采集**（N-2，B2 首步阻断门）、**W8 写面补 `start_dev.resolve_live_shared_kernel_port()` 降级单源消费**（N-1）、批号统一 v3（N-8）。未闭合。
> - v4（2026-10-20，人类裁定）：D1=A / D8=A / D9=B / cherry 三文件授权；D2/D14 不批准 → D15（当时待确认）；D4 基线 attach-only；D5 42 次有界。
> - **v5（2026-10-20，D15 确认并入）**：**W8 改为 D15 实现**（canonical / lease / fallback / 消费方解析）；B2 前补 **OB-1/OB-2/OB-3** 文本补丁（已落 `ledger/B0_design.md` §9.4）；测试计划补 A-10e/A-15~A-21 + B-10/B-11 + D5 42 次机判 + D4 语义；台账/回退/排期同步。**未闭合。**
> - **v6（2026-10-20，D15 观察项修补）**：W-1 全候选区间归属探测/收养（A-22/B-12，通道 A 22 / B 12）；W-2 `resolveSharedKernelPort` + 两个测试文件入 W8 写面与 A-10 静态断言；W-3 旧口径五处统一；W-4 task_id 口径统一；W-5~W-9 同轮建议落 checklist/B0/变更档。**未闭合。**
> - **v7（2026-10-20，呈裁前观察项 O-1~O-14）**：**O-1** 静态判据改正则 + 三 token 零命中 + 红先证「改前命中 1」（W8 / A-10e / X-6）；**O-2** 契约两段式（W2 冻结临时字段集 → W4 仅公共落位，不前移）；**O-3** §一 补两行 `task_id`（GN-004 `ses_ea875bdc9ffecpe222IFHwZKMb` / general `ses_ea86fd2a3ffegjRPGlgoHRqTRR`）+ §七 归因更正；**O-4** 窗口清单扩至 A-15/A-16/A-22/B-10/B-12；**O-5/O-6/O-7/O-8** W2 侧谓词操作化 / 升序首个空闲 / 严格退避序列 / 有效 lease 下二核检测；**O-9~O-14** 字段名/轮次命名/A-10c 出口/裁定出处/EC-7 依据/A-21 证据力 + runbook PYTHONPATH + bridge_guardian 只读。**未闭合。**

---

## 〇、批次总览

| 批次 | 内容 | 三值 |
|---|---|---|
| **B0** | 只读勘察（start_dev / KernelManager / 端口谱 / 看护件 / 终止语义）+ 机制设计 + 四锚 + 证据 + **v2 第一次阻断修正** + **v3 二次阻断修正** + **v5 D15 确认并入** + **v6 D15 观察项修补** + **v7 呈裁前 O-1~O-14 文本补丁** | **未闭合**（设计产出；GN-004 审查 T1/T2 均阻断已修正、**D15 并入复审（非 T3）**= 警示放行，待**审查 T3（本次交付前审查）**+ 人类批准 C-f36-1） |
| **B1** | GN-004 审查 + 人类裁定（[V]） | **已完成（2026-10-20）**：GN-004 T3=警示放行 + O-1~O-14 已清；人类批准 **C-f36-1** + **W1-β 独立推进**；D15 已确认 |
| **B2** | **B2-0 前置 RED 采集（首步、阻断门）** → 实现：guard 本体 + **lease 写方 + 冻结临时字段集（O-2）** + manager attach-only + **D15 端口解析（W8：canonical/lease/fallback/消费方，含残留 `resolveSharedKernelPort` 处置）** + start_dev + 契约（D9） | 未开始（等审查 T3 + f31 F4 部署窗；B2-0 不依赖该窗口） |
| **B3** | 双通道测试：通道 A（**22**）+ 通道 B（**12**）+ 逐案红先证/器械自检 | 未开始 |
| **B4** | 收口：复验 + 锚点登记 + 加入 W1-β + 变更档/回滚点 | 未开始 |

---

## 一、逐次委派台账（rules-0 §四-11 / rules-7）

> 字段不可删减；`actual agent id` 未启动保持「待回填」。**B0-D15 并入叶的 `task_id` = `ses_ea88e82f5ffeDfdiNbjGXjukrj`**——**由主线程从 `task` 工具结果捕获并回填**（来源 = task 工具返回，非叶内自报）。**v6/W-4 原文作废保真**：旧表述「B0-D15 并入叶的 `task_id` = 待回填（由拉起方捕获，叶内不自报）」及台账「待回填（拉起方捕获）」**作废**；同一 `task_id` 以 §一 `B0-D15` 台账行为准。
>
> **O-3（v7）补登两个客观存在的 `task_id`**（逐字）：**`ses_ea875bdc9ffecpe222IFHwZKMb`** = **D15 并入复审（GN-004）**；**`ses_ea86fd2a3ffegjRPGlgoHRqTRR`** = **v6 观察项修补（general）**。此前 §七 把 D15 并入复审写「未落盘」、把 v6 修补归因「主线程 / 本叶」**均作废**（ID 客观存在，见本 §一两行 + §七）。
>
> **O-6 统一口径**：B0 行 `actual agent id` = **`ses_eaa86d68dffelZFdsAHuraSp6y`**（**来源 = 主线程 task 工具返回，由拉起方回填**）。此前各锚点「当前不可判定 / 叶自述无效」的表述**作废**（原文保真见 `note.md` §⑨ v2 记录）。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| B0 | — | 主线程 / f36 B0 叶 | 只读勘察 + 机制设计 + 四锚 + 证据 | 只读；不写产品代码 | `ledger/B0_design.md` + `topology.md` + `tasks.md` + `checklist.md` + `note.md` + `test_reports/f36/b0/**` | 本目录 | 无（只读） | ses_eaa86d68dffelZFdsAHuraSp6y | **未闭合（待审查/批准）** |
| **B0-D15** | — | `general`（设计叶） | **D15 并入批（设计-only）**：D15 ledger 确认 + `spec.md` C-f36-6~10 + `checklist.md` 机判 + `tasks.md` W8/OB + `topology.md` 点级矩阵 + `note.md` 回执 + B0 D2/D14 作废登记 | 只改 f36 目录 + `test_reports/f36/b0/**`；不触产品代码/public；不构建/重启 | 四锚 v5 + `ledger/D15_canonical_lease_ports.md`（已确认）+ `test_reports/f36/b0/d15_merge_selfcheck.md` | 本目录 | 回退本批 diff（v4 锚点） | ses_ea88e82f5ffeDfdiNbjGXjukrj | **未闭合（待审查 T3（本次交付前审查）/批准）** |
| **B0-D15-R**（D15 并入复审） | — | `GN-004` | **D15 并入复审（非 T3）**：对 v5 D15 并入面独立审查（W-1~W-9 来源） | 独立读取四锚 + B0 + D15 ledger + `test_reports/f36/b0/**` | 审查结论（**警示放行**）+ W-1~W-9 | `note.md` ⑨ / 本文件 §七 | 回退 v5 并入批 | **ses_ea875bdc9ffecpe222IFHwZKMb** | 已完成（**警示放行**；O-1~O-14 由 v7 处置；**复审见 B1**） |
| **B0-v6**（观察项修补） | — | `general` | **v6 D15 观察项修补（设计-only）**：W-1~W-9 逐条处置 + 四锚同步 + 自检 | 只改 f36 目录 + `test_reports/f36/b0/**`；不触产品代码/public；不构建/重启 | 四锚 v6 + `d15_merge_selfcheck.md` §八/§九 | 本目录 + `test_reports/f36/b0/**` | 回退 v5 锚点 | **ses_ea86fd2a3ffegjRPGlgoHRqTRR** | 已完成（设计动作；**不构成审查通过/闭合**） |
| B1 | — | `GN-004` + 人类 | 审查 T3（**本次交付前审查**；[V] 双闸门，**含 W-1~W-9 + O-1~O-14 核销**） | 四锚 + B0 全文 + D15 ledger + 证据 | 审查结论 + C-f36-1 批准 | 本目录 | 回退 B0 | 待回填 | 未开始（裁定已回执，审查 T3 待做） |
| B2 | — | `general` | **B2-0 前置 RED 采集（先于任何写面改动）** → 实现分包：**W2 lease 写方/guard（含 W-1 全区间收养 + §4.9 谓词/出生证 + O-8 周期二核检测）** → **W8 D15 消费面（`portSpectrum`（含 `resolveSharedKernelPort` 处置）/`port_spectrum.json`/`start_dev`/manager/bridge/U0）** / W3 启动链 / W4 契约（**公共落位，不前移**） | 只传批准后的 B0 + 写面 + 授权登记；**B2-0 证据未落盘不得改码**；**lease 字段集由 W2 先冻结（临时契约）** | `test_reports/f36/pre/**` + 代码 + 单测 + 变更档 | 写面 + `test_reports/f36/pre/**` | 回退 B0/B1 | 待回填 | 未开始 |
| B3 | — | `general` | 通道 A（**22**）+ 通道 B（**12**）；**GREEN 与复验**（RED 已由 B2-0 完成，不得重复计入） | 只传实现路径 + 测试纪律 + 协同窗口 | `test_reports/f36/**` | `test_reports/f36/` | 回退 B2 | 待回填 | 未开始 |
| B4 | — | 主线程 + `GN-004` | 复验 + 收口 + 登记 | — | 收口档 | `f36/**` + current-note | — | 待回填 | 未开始 |

---

## 二、B0 已完成项（本批实际产出）

| # | 项 | 产物 | 状态 |
|---|---|---|---|
| B0-1 | 只读勘察：start_dev 核口/清场/解析链 | `test_reports/f36/b0/readonly_survey.md` §1.1~1.2 | 已完成（设计面） |
| B0-2 | 只读勘察：Cherry `OpenCodeKernelManager` / `ensureReady` / spawn / kill | 同上 §1.1 | 已完成 |
| B0-3 | 只读勘察：端口谱 + runtime_ports 漂移 | 同上 §1.3 + §2.4 | 已完成 |
| B0-4 | 只读勘察：桥独立看护范式 + guard/sidecar/锁 | 同上 §1.4 | 已完成 |
| B0-5 | 只读勘察：终止语义（哪些路径树杀核） | 同上 §1.5 | 已完成 |
| B0-6 | 机制设计 + 决策点 + 测试计划 | `ledger/B0_design.md` | 已完成（设计面） |
| B0-7 | 四锚补齐 + note | `spec.md` v2 / `topology.md` / `tasks.md` / `checklist.md` / `note.md` | 已完成（设计面） |
| B0-8 | 证据落盘 | `test_reports/f36/b0/**` | 已完成 |
| B0-9 | **v2 第一次阻断修正**（F1/F2/F3 + O-1~O-8）：新增 W8/D14、D2/D3/D4 后果与写面、A-10 baseline 分支、B-09、逐案红先证、协同窗口、owner 前置断言、映射统一、id 统一、证据 §2.4 更正 | 四锚 + `ledger/B0_design.md` v2 + `readonly_survey.md` §2.4 | 已完成（修正动作；二审由 B0-10 批次提交审查 T2） |
| B0-10 | **v3 二次阻断修正**（N-1/N-2/N-3/N-10 + N-4~N-9）：`start_dev` 端口解析降级单源消费（§4.6.1）、B2-0 前置 RED（§9.2.1）、D2×D14 全 9 组合、freshness 互斥三段、A-10 分支、多开豁免/预算、P-2 条件、批号统一 v3、不整树杀措辞 | 四锚 + `ledger/B0_design.md` v3 + `readonly_survey.md` §1.2-v3 | 已完成（修正动作；**仍待审查 T2 复审**） |
| **B0-11** | **v5 D15 确认并入**（设计-only）：D15 状态转「已确认」+ 与 W8 最终接口；`spec.md` 新增 C-f36-6~10 + D4 语义 + 写面；`checklist.md` 机判/红先证（A-10e/A-15~A-21、B-10/B-11）；`tasks.md` W8 改 D15 + OB 文本补丁 + 台账；`topology.md` W8 点级矩阵/冲突图；`note.md` 回执；`ledger/B0_design.md` D2/D14 作废 + D15 指针 + §9.4 OB | 四锚 v5 + `ledger/D15_canonical_lease_ports.md` + `test_reports/f36/b0/d15_merge_selfcheck.md` | 已完成（设计动作；**不构成审查 T3 通过，不构成闭合**） |
| **B0-12** | **v6 D15 观察项修补**（设计-only）：W-1 全区间归属探测/收养（A-22/B-12）；W-2 `resolveSharedKernelPort` + 两个测试文件；W-3 五处旧口径；W-4 task_id；W-5 两份变更档；W-6 身份谓词/A-19；W-7 A-21；W-8 命名；W-9 A-20 | 四锚 v6 + D15 v6 + `d15_merge_selfcheck.md` §八 + 两份变更档 | 已完成（设计动作；**不构成审查通过/闭合**） |

> **注意**：以上「已完成」仅指**设计批的产出动作**；**支线整体未闭合**，C-f36-1~10 均未满足，待 B1~B4。**v2/v3/v5/v6/v7 的修并、并入与修补均不构成 GN-004 审查通过，也不构成人类批准或闭合。**

---

## 三、B1~B4 任务拆解

### B1 · 审查与裁定

- [ ] GN-004 独立读取四锚 + B0 + D15 ledger + `test_reports/f36/b0/**`（**审查 T3（本次交付前审查）**；审查 T1/T2 两次阻断 + D15 并入复审（非 T3）的 W-1~W-9 + v7 的 O-1~O-14 均需逐条核销）。
- [ ] 人类裁定最小集：D1/D4/D5/D8/D9 **已确认**；**D15 已确认**（取代 D2/D14）；**C-f36-1 最终批准待**。
- [ ] 人类**授权登记**：cherry 参考资产三处改动（`OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json`）**已授权（2026-10-20）**；B2 变更档须登记原文 + 日期 + 改动清单。
- [ ] 裁定结果回写 `note.md` ⑤ 与 `spec.md` 修订记录（**v7 已回写**）。

### B2 · 实现（按 W1-β 内核列车串行）

- [ ] **B2 前文本补丁（OB-1/OB-2/OB-3，已落设计，B2 实现时逐条落地）**：OB-1 = A-10e（`start_dev` 静态/动态判据 + 红先证）；OB-2 = freshness `asOf` 唯一源 = guard heartbeat（`sidecar.asOf` 仅核健康参考）+ A-11 `d==2×/3×` 边界；OB-3 = D15 回退/收养失败面与代价（D2=B 旧路径代价作废）。详见 `ledger/B0_design.md` §9.4。
- [ ] **B2-0（首步，阻断门）**：前置 RED 采集——旧路径下停实例（A / 基线）→ 核死；**协同窗口 + owner 前置断言（`kernel.ParentProcessId == 被测实例 electron pid`）+ 器械自检 + 红先证**；证据落 `test_reports/f36/pre/{A-12,B-02,B-03}_red.json` + `pre/window.md` + `pre/instrumentation_selfcheck.json`；**未落盘禁止任何 B2 写面改动**（`checklist.md` CP-f36-2a，详见 B0 §9.2.1）。
- [ ] **W2（D15 授权层）**：`u0_kernel_standalone.py` + `kernel_guardian.py`；**lease 唯一写方**（原子写 `kernel_instance.json`：`leaseId/leaseSchemaRev/guardPid/pid/actualPort/canonicalPort/startedAt/configHash/adopted/fallback{used,reason}/state/asOf`；契约名 `kernel_sidecar`，`kind:"kernel_lease"`；**W2 先冻结字段集 = 临时契约，O-2**）；**出生证 `test_reports/kernel_birth/<pid>.json`（O-5）**；guard heartbeat 文件；跨进程锁 `test_reports/kernel_shared.lock` / pidfile / events；**全候选区间 4096→4115 归属探测 + 收养（含回退口，W-1；先判归属、再判空闲）** + **所有权谓词（§4.9 字段级 + 三态矩阵，O-5）** + **升序首个空闲回退（4096→4115，O-6）** + 陈旧租约回收 + **有效 lease 下周期二核检测（O-8）** + **D5 42 次有界重试（严格 `[0,2,5,10,30]`，O-7）**；`--status/--stop/--restart`；**`bridge_guardian.py` 只读复用、不改（O-14）**。
- [ ] **W2**：plugin 预置下沉（对齐 `OpenCodeKernelManager.ts:763-821`）+ env 消毒 + 无窗 + stdio 落文件。
- [ ] **W8（D15 消费面，前置）**：
  - [ ] `port_spectrum.json`：kernel 改 **canonical-first + fallback policy**（`canonical:4096` / `fallback.order:"ascending"` / `fallback.only_when:"canonical_occupied_by_non_kernel"` / `scan_limit:20`），删除每实例 `free_scan` 语义。
  - [ ] `portSpectrum.ts`：`resolveInstanceKernelPort()` **baseline 与 offset 同一入口** → lease（健康校验）→ canonical 单次探测（**附身份谓词，W-6**）→ 显式错误；`buildRuntimePorts().ports.kernel` = lease 投影（不确定 `null` + WARN）；删 kernel free_scan 分支。**W-2 残留消费方**：`resolveSharedKernelPort()`（`:193-214`）**删除或改为 lease 优先 + 健康/身份校验**（不得无健康校验直读 `runtime_ports`）；**兼改 `__tests__/portSpectrum.r8c.test.ts:32-49` 与 `__tests__/OpenCodeKernelManager.u4b.test.ts:113` 的旧 4097 期望**。`EurekaInstanceLauncher` 经该函数显示 `getInstanceInfo`/`preview` 属**继承**，非第二注入点（`buildRegularSpawnEnv` 已剔 env）。
  - [ ] `start_dev.py:307-367 resolve_live_shared_kernel_port()`：**D15 单源消费**——lease → canonical 一次 → absent；删端口段扫描（**静态判据 = 正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit` 命中 0；`scan_limit`/`base_fallback`/`SOURCE=scan` 三 token 零命中；**红先证：改前必须命中 1**，O-1）与 runtime_ports 反向覆盖；`:471-472` 仅在确定时投影；`EUREKA_KERNEL_PORT_SOURCE ∈ {lease,canonical,absent}`；**lease（sidecar）不可用且 canonical 不可用 ⇒ 不注入**（A-10e）。
  - [ ] `OpenCodeKernelManager.ts`：`KERNEL_PORT` 模块级 const → **动态 lease 解析**；非 SI 全部 attach-only；config 变更 → reload（含基线）。
  - [ ] bridge / U0 消费方：`u0_http_bridge.py`（kernel channel 解析 → lease 优先）、`u0_bridge_standalone.py`（env 投影随 lease）、`u0_kernel_adapter.py`（`candidate_kernel_ports()` / 重锚 → lease 优先；shared 不扫描；**SI 不变**）；**桥为共享面，须 `cross-branch-coordination`**。
  - [ ] `runtime_ports.json`：降为 lease 只读投影（`source:"lease"`），不得反向覆盖活 lease。
  - [ ] `STARTUP.md` runbook：guard 独立启动、**`PYTHONPATH=D:\eureka_agent\modules`（`cwd=D:\eureka_agent`）+ `import 模块0_核适配层, bridge_guardian` 前置自检（O-14）**、lease 检查、回退与 canonical 归位、协调窗口。
- [ ] W3：`start_dev.py` shared 不注入 per-instance kernel config（D8）；启动前 guard/lease 探测。
- [ ] W4：**lease 契约（D9=B）仅公共落位** `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0 + s0601 + Geass + 人类（**不前移**；字段集已由 W2 冻结为临时契约，O-2）；TS/Python 仅投影 + 契约测试（样例双通过 + 非法双拒绝；**临时契约与正式契约不一致 ⇒ 阻断**）。
- [ ] W7：变更档（rules-6）+ 改前快照 + 回滚点（含 cherry 三文件授权登记 + D15 消费方改动清单）。

### B3 · 双通道

- [ ] 通道 A：A-01~**A-22**（见 `checklist.md` §三；A-10 含 offset/baseline/**A-10c 单一出口**（O-11）/无 owner 分支 A-10a/A-10b/A-10c + **A-10e start_dev 单源判据（正则判据 + 三 token 零命中 + 改前命中 1，O-1）** + **`resolveSharedKernelPort` 静态断言（W-2）**；**A-15~A-19 = C-f36-6~10**，其中 **A-19d = 有效 lease 下二核检出（O-8）**；**A-20 = D5 42 次（含严格 `[0,2,5,10,30]` 快间隔 + 持续告警，O-7）**；**A-21 = D4 语义（静态弱证据 + 动态承重，O-14）**；**A-22 = guard 重启 + 回退口收养（W-1）**）。
- [ ] 通道 B：B-01~**B-12**（真实多开；offset 登记；单案 ≤5min；B-09 = 会话创建 MDLT；**B-10 = canonical/回退双分支**；**B-11 = 投影篡改**；**B-12 = guard 重启 + 回退口收养（W-1）**）。
- [ ] **核心 GREEN + 复验**：A-12 / B-02 / B-03 的 GREEN 与全轮复验 + 器械自检 + **owner 前置断言**（GREEN：`kernel.ParentProcessId == guard pid`）。**RED 已由 B2-0 采集，B3 不得重复产出或补齐**（旧路径已消失，N-2）。
- [ ] **D15 专项**：C-f36-6~10 的 A/B 双通道证据；canonical 归位（回退后释放 4096 → guard 重启/下次判定的归位行为）与 `runtime_ports` 投影篡改。
- [ ] **D5 专项**：42 次有界（5 快 + 37 慢）、quiesce、10 分钟重置；fake clock 单测 + 事件序列机判。
- [ ] **D4 专项**：MDLT 不以基线为执行载体/前置门（A-21）；基线仅 offset=0 dev-default attach-only。
- [ ] **O-2（v2）协同窗口 + O-4（v7）扩面清单**：A-12 / B-02 / B-03 的 RED（语义 = 杀共享核）在 **B2-0** 窗口内执行；B3 的 GREEN 若仍可能连带，以及 **B-05 单杀**，同样必须先发 `cross-branch-coordination` 通告并取得窗口，窗口记录入案卷。**O-4（v7）扩面**：判据 = 是否停/杀/占用共享核 4096；**A-15 / A-16 / A-22 / B-10 / B-12** 一律纳入窗口；**A-17** 若以真实核执行同样纳入（fake pid 模拟则免窗口并注明）。
- [ ] **O-8（v2）逐案红先证**：通道 B **每案**两跑（RED 反事实期望 `AssertionError` + GREEN 正向通过）；**例外**：B-02/B-03（及 A-12）的核心 RED 已在 **B2-0** 采集，B3 引用其证据、只做 GREEN。
- [ ] 证据落 `test_reports/f36/`（B-06 blind 信号落 `B-06_blind_signal.json`）。

### B4 · 收口

- [ ] 复验 A/B 全绿；GN-004 收口审查。
- [ ] 锚点登记：`spec.md` 状态、`checklist.md` CP、`note.md` 终态。
- [ ] 加入 W1-β 列车登记（current-note / 协同锚点）。

---

## 四、双通道测试计划（摘要）

### 通道 A（受控机械化）

| 组 | 用例 |
|---|---|
| guard 行为 | A-01 env 消毒 / A-02 sidecar 原子写读 / A-03 单 guard / A-04 attach 不起第二核 / A-05 respawn / A-06 quiesce（D5 42 次耗尽后） / **A-19 单核单 guard（a/b/c + **d 有效 lease 下二核检出**；含所有权谓词 §4.9 + 不可判定占用者 fail-closed）** / **A-20 D5 42 次有界 + 严格 `[0,2,5,10,30]` 快间隔 + 持续告警 + 10min 重置** / **A-22 guard 重启 + 核活于回退口 → 收养（核数=1，W-1）** |
| 启动链 | A-07 manager 不 spawn/kill / A-08 基线走 reload / A-09 缺失 fail-loud / **A-10 发现链（含 baseline 分支 A-10b/A-10c + 写方一致 + A-10f 残留消费方）** / **A-10e start_dev D15 单源（静态+动态）** / A-11 freshness（含 `d==2×/3×` 边界 + heartbeat 唯一源） |
| **D15 端口** | **A-15 canonical 优先 / A-16 非核占用回退（升序首个空闲，O-6） / A-17 陈旧租约回收 / A-18 篡改投影仍按 lease 连通 / A-22 回退口收养（W-1）** |
| 核心 | **A-12 停实例不杀核（RED→GREEN；RED 需协同窗口）** |
| 装置 / 语义 | A-13 无窗 / A-14 资源与 deadline / **A-21 D4 语义（MDLT 不依赖基线；静态弱证据 + 动态承重，O-14）** |

### 通道 B（真实多开；**每案两跑**）

| ID | 场景 |
|---|---|
| B-01 | guard + 基线 + offset A attach；记录 owner |
| B-02 | 停 A（vite owner `/T`）→ 核/桥 owner 不变（**前置：核 parent == A electron pid**；RED 需窗口） |
| B-03 | 停基线（5173 树）→ 核/桥 owner 不变（**前置：核 parent == 基线 electron pid**；RED 需窗口） |
| B-04 | 启 offset B → attach，无第二核 |
| B-05 | 单杀核 → guard respawn 同口；桥恢复（需窗口） |
| B-06 | 单杀 guard → 核活 + supervision blind 红信号（落 `B-06_blind_signal.json`） |
| B-07 | 设置面板改 provider/key → reload，核 pid 不变 |
| B-08 | 2min 无窗 + 资源护栏 |
| **B-09** | **会话创建（MDLT 提示词注入）→ 核侧 session + cherry 登记 K2C=0** |
| **B-10** | **canonical / 回退双分支**：空闲 → 4096；非核占用 → 4097 + lease fallback；消费方按 lease 连通、核数=1 |
| **B-11** | **投影篡改**：`runtime_ports.kernel=4097/null` → 实例仍按 lease.actualPort 连通，核/桥 owner 不变 |
| **B-12** | **guard 重启 + 回退口收养（W-1）**：核活于 4097、lease 丢失 → 重启 guard → 收养 4097（不 spawn 4098 第二核）；核数=1；消费方按 lease 连通 |

> 详细判据与红先证要求 → `checklist.md` §三 / `ledger/B0_design.md` §九。
>
> **B 组执行口径（v3）**：①多开按 §4.15（offset 领用 / 串行启动 / 默认并行不互阻）；**3 个 dev 实例（基线 + A + B）**是**被测对象（DUT）**，按 §4.16 **v31 适用范围**不受「单一重栈」限，但 spawn 门 avail ≥ 6144MB 与单案 ≤5min 仍适用（算式 3×2.6GB + 核 1GB + 桥/guard ≈ 9GB，见 B0 §八）；②**RED 统一在 B2-0 采集**（旧路径），B3 只做 GREEN/复验。

---

## 五、依赖与串并行

- **B0 → B1 → B2 → B3 → B4** 严格串行（B1 的裁定决定 B2 形态）；**D15 已确认，B1 只剩审查 T3（本次交付前审查）**。
- **B2 内部顺序（D15；O-2 两段式契约）**：**B2-0（前置 RED，阻断门）** → **W2 lease 写方 + 冻结 lease 字段集（临时契约，`leaseSchemaRev`）**（含 W-1 全区间收养 / §4.9 谓词 + 出生证 / O-8 周期二核检测）→ **W8 D15 消费面**（声明面 / `start_dev` / `portSpectrum`（含 `resolveSharedKernelPort` + 两个测试文件，W-2）/ manager / bridge/U0）→ W3 → **W4（仅公共落位，不前移）**。B2-0 **不依赖** f31 F4 部署窗（只依赖旧路径仍存在）。
- **W2 ↔ W8 硬边**：W8 消费方联调必须等 **W2 lease 写方**可写有效 lease；**契约口径（O-2）**：W2 冻结字段集（临时契约）→ W8 据此联调 → **W4 只做公共落位（不前移）**；`port_spectrum.json` 声明面与 `start_dev` 降级可与 W2 并行（不同文件），但不得在 W2 前声称 C-f36-6~9 可验证。
- **W1-β 内核列车**：f31 F4 部署窗 → f36 B2 代码改动 → f34；f36 B2 前不得构建/替换共享核。
- **B3 多开**：offset 领用 + `OFFSET_REGISTRY.md`；B-05 单杀核需协同窗口（RED 已在 B2-0 窗口内完成）；**B-10 / B-12 及 A-15 / A-16 / A-22 同样纳入协同窗口（O-4）**；**B-10 的「非核占用 canonical」需可控占用进程（不得占用他路核）**。
- **桥共享面协同**：W8 触及 `u0_http_bridge.py` / `u0_bridge_standalone.py`（共享桥），B2 前须按 `cross-branch-coordination` 通告（桥 owner / 并行支线），取得 ack 与窗口。
- **与 f34 协同**：f34 复用本设计的「独立进程 + freshness」范式；f36 先落地 guard，f34 后接。

---

## 六、当前不可判定 / 未回填项

1. ~~B0 叶 `actual agent id`~~ → **已回填**：`ses_eaa86d68dffelZFdsAHuraSp6y`（来源 = 主线程 `task` 工具返回，拉起方回填；见 §一 台账行）。**B0-D15 并入叶的 `task_id` = `ses_ea88e82f5ffeDfdiNbjGXjukrj`**（**主线程从 `task` 工具结果捕获并回填**；旧表述「待回填（由拉起方捕获，叶内不自报）」已作废，原文保真见 §一 抬头）。
2. D1/D4/D5/D8/D9/**D15**：**已确认**（2026-10-20）；D2/D14 由 D15 取代（已确认），不再挂起。
3. **核心 RED 能否在改前建立（N-2）**：需先让被测实例成为核 owner。现网核 10012 为孤儿（父进程已消失）⇒ 必须先由 A/基线实例重启核建立归属；**能否建立、耗时多少，当前不可判定**（B2-0 首步实测）。建立不成 ⇒ A-12/B-02/B-03 的 RED「**当前不可判定**」并上报，**不得默认跳过**，也不得在 B2 改码后补做（旧路径已消失）。
4. CG-C3 核死亡精确机制：不可判定（不影响本设计）。
5. detached guard 是否能躲过 `/T`：不可判定（D1 推荐显式独立启动规避）。
6. `opencode serve` 文件重定向稳定性：不可判定（B2 首项验证）。
7. cherry 参考资产改动授权：**已取得**（2026-10-20）；B2 变更档登记原文 + 日期 + 改动清单。
8. **D15 的 canonical 归位行为**：回退到 4097 后，4096 释放时 guardian 是「下次重启归位」还是「运行期主动归位」——设计采用**运行期不迁移、下次启动归位**（避免在飞会话换口）；该行为的具体验证（B-10 后半段）**待 B3 实测**。
9. **无 lease 且 canonical 被非核占用时消费方的可诊断性**：按 D15 只能报显式错误，无法自行发现 4097；错误文案/引导是否足够可行动，**待 B3 实测**。

> **口径纪律**：`runtime_ports` 写方「预期写 4096」的旧假设已**证伪**并升为「已判定（红）」（`ledger/B0_design.md` §14.1 P-1）；不得再以「不可判定」表述掩盖。


---

## 七、B0 设计与审查链（2026-10-20）

| 节点 | 类型 | task_id | 结果 |
|---|---|---|---|
| B0-设计 | general | ses_eaa86d68dffelZFdsAHuraSp6y | v1 设计 + 四锚 + 证据 |
| 审查 T1 一审 | GN-004 | ses_eaa77f405ffeMaUfEXsDIlY0GL | **阻断（有界）**：F1/F2/F3 + O-1/O-2/O-6 |
| B0-修正 1 | general | ses_eaa68c87cffejq5SqC81FJlY8j | v2 修正（F1/F2/F3 + O-1~O-8） |
| 审查 T1 二审 | GN-004 | ses_eaa545231ffeslIHJtKEHYTDCh | **阻断（有界）**：N-1/N-2/N-3/N-10 |
| B0-修正 2 | general | ses_eaa4d24a2ffey7BO1kPMm6XSOM | v3 修正（N-1~N-10） |
| 审查 T1 三审 | GN-004 | ses_eaa3d18c3ffe2CDHP2B1ZDRW0B | **警示放行**（无 SOFT_BLOCK；11 观察项：OB-1/2/3 已由 v5 补文本、W-1~W-9 已由 v6 处置） |
| **B0-D15 并入** | general（设计叶） | **ses_ea88e82f5ffeDfdiNbjGXjukrj**（主线程从 task 工具结果捕获并回填） | v5：D15 确认并入四锚 + OB-1/2/3 文本补丁（**非审查结论**）；**v6 观察项修补由 `ses_ea86fd2a3ffegjRPGlgoHRqTRR` 追加、v7 由本批追加** |
| **D15 并入复审（非 T3）** | GN-004 | **ses_ea875bdc9ffecpe222IFHwZKMb** | **警示放行**：D15 并入面 W-1~W-9（v6 已逐条处置、v7 续修；**不构成审查 T3 通过**） |
| **B0-D15 观察项修补（v6）** | `general`（子代理） | **ses_ea86fd2a3ffegjRPGlgoHRqTRR** | W-1~W-9 逐条处置 + 四锚同步 + 自检（**设计动作，非审查结论**） |
| **B0-v7 观察项修补（v7）** | `general`（子代理） | 由拉起方从 `task` 工具结果捕获回填（本叶不自报；未回填 ≠ 不存在） | O-1~O-14 逐条处置 + 四锚同步 + `v7_selfcheck.md`（**设计动作，非审查结论**） |

- **当前** = 人类裁定已回执（D1/D4/D5/D8/D9 + **D15 已确认** + cherry 三文件授权；**裁定出处 = 父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`，02:50 / 03:10 / 03:40，O-12**）；**待 审查 T3（本次交付前审查）**；呈裁说明 = .trae/documents/20261020_模块0_f36决策呈裁说明.md。
- **B2 前必补（已补文本、待实现）**：OB-1 start_dev 侧判据（A-10e，**O-1 正则 + 三 token 零命中 + 改前命中 1**）/ OB-2 freshness `asOf` 唯一源 + `d==2×/3×` 边界 / OB-3 D15 回退/收养失败面与代价 → 全文见 `ledger/B0_design.md` §9.4；另 **O-5 谓词操作化（§4.9）/ O-8 周期二核检测（§4.9.4）/ O-6 升序首个空闲 / O-2 契约两段式** 为 B2 前必补（v7）。
- **冻结（历史时点，2026-10-21）**：B2 起产品代码改动须等 f31 F4 部署窗 + 审查 T3 / 人类放行；**现态已构建部署，后续改动仍须 T3/人类放行**。


---

## 八、人类裁定登记（2026-10-20）

| 项 | 裁定 | 落地 |
|---|---|---|
| D1 | A 显式独立启动 | launcher/runbook；STARTUP.md |
| D2 | **均不批准** | 由 D15 取代（规范端口优先 + 租约 + 确定性回退 + 单一发现源） |
| D14 | **均不批准** | 同上；原 A/B/C 作废 |
| **D15** | **已确认（2026-10-20；出处 = 父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ` / 03:40）** | **canonical 4096 优先 + lease 唯一权威 + 仅非核占用时 4096→4115 升序首个空闲回退（O-6）+ 消费方不扫描**；已并入 C-f36-6~10 / W8 / checklist |
| D4 | 基线固定 attach-only | **基线仅指 offset=0 dev-default**；非系统串行闸门；MDLT 一律用 offset 实例、不得以基线为前置门 |
| D5 | 5 次连续 + 37 次 × 5 分钟 = 42 次 | 耗尽 quiesce + 告警；连续健康 10 分钟重置；A-20 机判；**快重试 = 严格序列 `[0,2,5,10,30]`（O-7）** |
| D8 | A 批准 | 共享 config + F4 reload |
| D9 | B 批准（授权契约化） | `public/schema/kernel/kernel_sidecar.schema.json` 走 s0601 |
| cherry 三文件 | 授权批准 | B2 变更档逐项留痕 |

- **D15 状态 = 已确认**（人类 2026-10-20）：已并入判据与 W8，**实现仍待 B2**（不得以设计代替实现/验证）。
- **仍待**：GN-004 **审查 T3（本次交付前审查）**（v7，含 W-1~W-9 / O-1~O-14 核销）+ 人类 **C-f36-1 批准**；**不得自称闭合**。


---

## 九、C-f36-1 批准与解冻（2026-10-20）

- **人类批准 C-f36-1**（f36 设计方案）+ **W1-β 独立推进**（不再等 W1 主线 T2 队列）。
- **B2 启动**：W2（guard + lease）→ W8（端口消费面）→ W3（attach-only）→ W4（公共契约）；**代码/测试可在隔离端口进行，不触 4096/8770**。
- **重启共享核 4096 = 单独协同动作**：实施到该步前必须发跨线通告并取得窗口；未获窗口不得重启。
- F34 P1 同步解冻（P2 + 检测器可推进）。


---

## 十、B2 实现批（2026-10-20，C-f36-1 批准后）

| 组 | 内容 | actual agent id | 结果 |
|---|---|---|---|
| W2 | guard + lease + launcher | `ses_ea788577effeEupeOp7B73NikU` | pytest 32 passed；红先证 3 条；未触真实 4096/8770 |
| W8 | 端口消费面（lease 优先/不扫描） | `ses_ea747e949ffetliTxq8uUU3lT9` | tsgo 0；目标 vitest 28 passed；main 1993 passed；W8 pytest 17 passed |
| W3 | 非 SI attach-only + start_dev | `ses_ea7046d41ffeaaWmhFj4CNu7Sf` | tsgo 0；目标 vitest 31 passed；main 1998 passed；W3 pytest 17 passed |
| W4 | `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0 | Geass child `ses_ea6ea5cc6ffeKtIylJpEttfKFA` | contract `f36-kernel-sidecar-1.0.0-20261020` execution_succeeded；2759B / md5 `e691af0ae0ec6b5e83ed824e7f9be343`，与草案一致 |

- **未执行**：W6 集成、W7 收口、CHANGELOG 登记。W5 双通道已有 §十一 证据（W5b），但**不得据此宣称 W6/W7 完成**。
- **变更档** = `.trae/documents/20261020_模块0_f36_B2实现批.md`。


---

## 十一、B2/B3 执行结果（2026-10-21）

> 本节为**最新执行面**；§〇 表格的「未开始」为历史口径，以本节为准。

| 项 | 结果 | 证据 |
|---|---|---|
| W2/W8/W3/W4 | 已完成（见 §十） | `test_reports/f36/{w2,w8,w3}/` + 契约文件 |
| guard 缺陷修复 | netstat locale 解析 / 空快照重试 / ours_unhealthy 回收重建 / 未来心跳 blind | `test_u0_kernel_guardian.py` + `test_f36_w5a_gaps.py` = **51 passed**；`test_reports/f36/w5a/` |
| 核构建部署 | Windows x64 dev build `0.0.0-dev-202610201752`；旧 exe 备份 | `test_reports/f36/build_opencode_single.log` + `opencode_prev.exe` |
| B-01/B-02/B-03 | **GREEN**（owner 断言；offset=20） | `test_reports/f36/b01_b02_b03_instances.json` |
| B-05 | **GREEN**（杀核 → 同口 respawn；桥 channel up） | `test_reports/f36/b05_kernel_respawn.json` |
| B-06 | **GREEN**（核存活+attach 同核；blind d=24.4s>3×poll，`b06_blind_signal.json`） | `test_reports/f36/b06_guard_kill.json` + `b06_blind_signal.json` |
| B-07 | **GREEN**（改 username→reload→`/config` 新值可见→恢复；核 pid 不变） | `test_reports/f36/b07_config_reload.json` |
| B-10/B-12 | **核心 GREEN / 计数面部分**（回退/收养/归位成立；未枚举 4096–4115 全 owner 与 opencode.exe 总数） | `test_reports/f36/b10_b12_fallback_adoption.json` |
| F34-D | 检测器 + 33 passed（fake 核/SSE） | `modules/模块0_核适配层/f34_hang_guard*.py` + `test_reports/f34/f34d/` |
| F34 真机 terminate | subtree 200（结构化 cancelReason）；self 400 | 会话 `ses_ea5871f37fferk3XcOu8F3ftnG`（已终止） |

### 未闭合 / 偏差

- **B2-0 前置 RED 未在改码前采集**：旧路径已随 W3 失去运行载体；替代证据 = CG-C3 真实事故（`test_reports/f24/close_gap/cg_c3/**`）+ W3 改前快照。**A-12 RED = 当前不可判定**。
- **B-09（MDLT 会话创建 + Cherry 登记 K2C=0）未跑**；B-08（2min 无窗/资源）未跑；B-11（投影篡改）未跑。
- **A-21 动态面**未跑；A-03/A-13/A-18 的完整动态面未全跑。
- **新核偶发 `ServeError`**：01:55–01:56 出现一次（terminate/reload 单独复测均稳定 30s），未归因；已登记。
- **CHANGELOG**：contract 执行器强制 JSON 校验，`kernel_sidecar` 的 `.md` 登记待专用流程。


### 补记（2026-10-21 02:15）

- **B-07**：`/config/reload` 200 JSON，核 pid 5176 不变 → **GREEN**（`test_reports/f36/b07_config_reload.json`）。
- **B-08**：2min 观测 avail ≥17.9GB、guard RSS ≤44.4MB、无 electron 窗、核/桥 owner 稳定 → **GREEN**（`b08_2min_resource.json`）。
- **B-11**：`runtime_ports.kernel=4097/null` 篡改 → `start_dev.resolve_live_shared_kernel_port()` 仍返回 `(4096,"lease")` → **GREEN**（`b11_projection_tamper.json`）。
- **B-09 GREEN（2026-10-21 09:xx 修正后）**：先按 `deepseekapi.md` 配置 **DeepSeek**（provider deepseek / model deepseek-flash / key），并绑定 eureka agent 模型；再切 Eureka 模式注入。核会话 `ses_ea3fa51b1ffeqAxhJ1dZ0aVtgZ` + Cherry 登记 + assistant 响应（deepseek-flash，output 68）全绿；provider readiness = READY。证据 `b09_mdlt_session.json` + `b09_provider_ready.log`。
  - **环境事实**：`api.deepseek.cn` 在本机 DNS 不可解析（getaddrinfo failed）；`api.deepseek.com` 可达且同 key/model 200。实例/全局 config 使用 `.com`。

---

## 十二、W5b 执行结果（2026-10-21，人类 C-1/C-2/C-3-C 裁决后）

| 项 | 结果 | 证据 |
|---|---|---|
| **B2-0 / A-12 核心 RED** | **GREEN**：旧路径 kernel parent=electron 26096；停树 803ms 内核死；共享 4096/8770 owner 不变 | `test_reports/f36/pre/A-12_red.json` + `instrumentation_selfcheck.json` + `window.md` |
| **B-02/B-03 RED** | 同一 B2-0 派生引用 | `pre/B-02_red.json` / `pre/B-03_red.json` |
| **B-10/B-12 全量** | **GREEN**：dummy 4096 → 核 4097；4096..4115 owner 全枚举；核数=1；kill guard + 删 lease → adopt 4097；归位 4096 | `test_reports/f36/b10_b12_full/b10_b12_full.json` |
| **B-11 严格** | **GREEN**：篡改 offset41 自己的投影为 4097 → 重启后回 4096；核/桥 owner 不变 | `test_reports/f36/b11_strict/b11_strict.json` |
| **C-f36-2 双进程** | **GREEN**：持锁期第二进程 false；释放后 true | `test_reports/f36/c2_dual/c2_dual.json` |
| **C-3-C 阈值 3** | **GREEN**：1/2 次 fail_loud、第 3 次 reclaim；恢复清零 | `test_reports/f36/c3c/REPORT.md` + `red_first.json` |

- 变更档：`.trae/documents/20261021_模块0_f36_W5b_B2-0与全证据.md`
- 当前未闭合：GN-004 审查 T3 + W6 集成 + W7 收口 + W1-β 联合收口（F34/F27）。

---

## 十四、W6 集成 / W7 收口代码批（2026-10-24，append-only）

> 执行 = G6 组 lead（`ses_e93fa19b0ffehKM7KB5V5OOoGT`）；报告 = `test_reports/f36/w6_w7/G6_REPORT.md`；变更档 = [20261024_模块0_f36_W6W7集成收口.md](file:///d:/eureka_agent/.trae/documents/20261024_模块0_f36_W6W7集成收口.md)。

| 项 | 结果 | 证据 |
|---|---|---|
| W6 消费面复核 | `start_dev.py` / `OpenCodeKernelManager.ts` / 桥/U0 / `runtime_ports.json` 已符合 D15（零改动）；补 `portSpectrum.ts` 预览口健康/身份校验 + 投影 `source` | `test_reports/f36/w6_w7/` |
| W6 目标测试 | 7 files / 58 passed；全 main 191 files / 2149 passed / 8 skipped；start_dev 18 / U0 52 / W8 lease 15 | `test_reports/f36/w6_w7/` |
| W7 材料 | 变更档 + pre/post 快照 + 授权/回滚点 + 锚点建议 | 同上 |
| 静态判据 | 区间正则 0 / 三 token 0 / resolver 可执行代码 0 处读 runtime_ports | 同上 |
| **live 端到端** | **当前不可判定**（未重启共享面；R5 真机已独立验证核/桥/树链） | `test_reports/f36/kernel_m13/live_m2/` |
| **GN-004 收口审查** | **未执行**（待主线程） | — |

- **内核 M13 部署（W6/W7 联动）**：`0.0.0-dev-202610240406`（pid 24264）+ M2 真机通过；证据 = `test_reports/f36/kernel_m13/`。
- **f36 未闭合**：GN-004 T3 收口 + 锚点回写（主线程）未完成；不得宣称 f36 闭合。

## 2026-11-01 W0-INFRA · W7 文书 + 审查 T3 登记（append-only）

- W7 文书 = `test_reports/f36/w0/W7_CLOSEOUT.md`；变更档 = `.trae/documents/20261101_模块0_W0_INFRA_f27f34f36.md`。
- **GN-004 审查 T3（交付前审查）**：subagent_type = `GN-004`；**actual agent id（task 工具返回，逐字）= `ses_e6b36d9e3ffeGSZ62S78GrM7W7`**；source = task 工具返回结果 `task id` 字段；**结论 = 阻断（有界 BLOCKED）**。
- 主要阻断：P0-1 C-f36-4 未满足（四锚状态行 + current-note 登记未做）；P0-2 `b10_b12_full` 批次实际停杀共享核/guard，指定窗口 `pre/window.md` 无记录 → 证据可采纳性未定，须人类裁定（追认 / 回退复跑）。
- 主要 P1：CHANGELOG 误报（实为已登记，已更正）；`asOf` 契约语义冲突；契约不可验证；C-f36-9 GREEN 超范围；C-f36-1 RED 对象替换；锚点不自洽；B-04 无补齐方案；A-21 零证据；B 组红先证缺；B-09 K2C 收窄；证据索引与 checklist 不对应。
- **三值 = 未闭合**；W6 live = **当前不可判定**（共享面窗口另列，本批不执行）；不得宣称 f36 闭合或 W6/W7 完成。

## 2026-11-01 f36 T3 P0-2 追认登记 + W6 最小窗口方案（append-only）

> 依据：人类批#2 裁决 #4（`.trae/documents/20261101_模块0_S5W1启动与批2裁决.md:36`）+ 变更档 `.trae/documents/20261101_模块0_f36_T3P0-2追认.md`。
> **性质**：追认 **≠** 判据闭合；本节**只追加**，不覆盖 §〇 / §十二 / 上一节（2026-11-01 W0-INFRA）任何已记结论。

### 一、追认登记（4 条）

1. **追认 2026-10-21 C-2 直接授权为等价替代**。原文出处 = `.trae/documents/20261021_模块0_W1β裁决回执与C5统一模型.md:26`「同理，直接做。没有任何障碍。」（前置 = 同档 `:24`）。**适用边界**：仅作 `b10_b12_full` 批**窗口流程合规的等价授权**；**不改变判据内容**；**不构成形式要件补齐**（协同通告 / ack / 窗口起止当日仍缺）。
2. **`b10_b12_full` 证据降级为「辅助」**（含 `b10_b12_fallback_adoption.json`）：可作旁证/回归对照，**不得单独判 `C-f36-6/7/8/10` 闭合**。
3. **`C-f36-6/7/8/10` 的最终依据 = W6 合规窗口新证据**（须含窗口条目 + 协同通告/ack + 器械自检 + 红先证 + 单轮 ≤5min + 复原核对）。
4. **偏差登记（不视为无偏差）**：`pre/window.md` 全文 7 行、**只有 B2-0 一条**且明写「不触碰共享核 4096 / 桥 8770 / guard」；而 `b10_b12_full` 实际发生 **`kernelKilled=true` 3 次**（`18:55:12` guard 22600/kernel 3924、`18:55:46` guard 19880/kernel 26728、`18:55:50` guard 2108/kernel 32720）+ **单杀 guard 1 次**（`18:55:48` guard 31848）⇒ **guard 停杀共 4 次（3 次 guard+kernel 完整停杀）**。桥 8770 owner（14816）全程未变、核已复原 4096（均自 `b10_b12_full.json` preconditions/final 独立复核）。

### 二、§四-A 口径冲突处置（**保留原文，只追加说明**）

- **原文保留**：`tasks.md:26`（本文件第 26 行）「**已完成（2026-10-20）：GN-004 T3=警示放行 + O-1~O-14 已清；人类批准 C-f36-1 + W1-β 独立推进；D15 已确认**」——该行为**历史旧口径，作废但保留**。
- **作废理由（`W7_CLOSEOUT.md §四-A`）**：该行把 **「D15 并入复审（非 T3）」** 误记为「审查 T3」；轮次口径正本 = `topology.md §八`（D15 并入复审（非 T3）= 中间复审轮·警示放行；**审查 T3 = 本次交付前审查**）。同档 `tasks.md:47` / `note.md:146` / `checklist.md:110` 的「T3=未开始」为 W7 时点口径。
- **现行口径（本节起为准）**：
  1. **审查 T3 = 已执行**（2026-11-01，W0-INFRA；`subagent_type=GN-004`；`actual agent id = ses_e6b36d9e3ffeGSZ62S78GrM7W7`；结论 = **阻断（有界 BLOCKED）**）。
  2. **P0-2 = 已被人类追认处置**（本批）；`C-f36-6/7/8/10` 的闭合**前移到 W6 新证据**。
  3. **T3 仍未转「通过」**：P0-1（`C-f36-4`）+ P1-1~P1-11 + W6 live 端到端 + T3 复审**未完成**。
  4. 任何「T3=警示放行」表述**不得**再作现状引用（仅可作历史引文并注明作废）。

### 三、三值重述（与 `checklist.md §十二-⑤` 逐字同源）

| 对象 | 三值 |
|---|---|
| GN-004 审查 T3 | **未闭合**（阻断有界；P0-2 已处置，P0-1 + P1 群 + W6 + 复审未完成） |
| C-f36-1 | 未闭合（RED 对象替换 P1-5；W6 未覆盖） |
| C-f36-2 | 未闭合（无单一证据包；D5 真机未跑） |
| C-f36-3 | 未闭合（**B-04 缺失**） |
| **C-f36-4** | **未闭合**（P0-1：状态行 + `current-note` 七字段④ 未做） |
| C-f36-5 | 未闭合（B-09 K2C 收窄；A-13 artifact 缺） |
| **C-f36-6** | **未闭合（部分达成 / 辅助证据）**——最终判据待 W6 |
| **C-f36-7** | **未闭合（部分达成 / 辅助证据）**——**4098 分支未实测** |
| **C-f36-8** | **未闭合（部分达成 / 辅助证据）**——**`ours_unhealthy` 真机分支未复现** |
| C-f36-9 | 未闭合（P1-4 超范围；`kernel=null` 未测；不在追认范围） |
| **C-f36-10** | **未闭合（部分达成 / 辅助证据）**——**A-19d 真机未做** |
| W6 | **未闭合**（静态/逻辑面达成；live 端到端 = **当前不可判定**） |
| W7 | **未闭合**（文书面已交；锚点回写部分推进：P0-2 追认登记已落；`C-f36-4` 仍未满足） |
| f36 整支 | **未闭合** |

### 四、本批台账（rules-7）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|
| **W1-T3P0-2**（f36 叶） | — | `general`（GL-S5-W1-INFRA 组下的 f36 叶） | T3 P0-2 追认登记 + W6 最小窗口方案（不执行） | 变更档 + 四锚追加 + `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md` | 本目录 + `.trae/documents/20261101_模块0_f36_T3P0-2追认.md` | 删除本批追加小节 + 删除 `w1/` 新件（原文保留） | **由拉起方（GL-S5-W1-INFRA）从 `task` 工具结果捕获并回填**（本叶不自报；未回填 ≠ 不存在） | 进行中→（以回填为准） |

> **台账口径**：本叶 `actual agent id` **只能**由拉起方从 `task` 工具返回的 `task_id` 字段逐字回填；本叶**不得**自报 ID，也不得以「叶内未自报」推出「系统不具备续接能力」（rules-7 §三/§八）。

---

## 2026-11-02 GL-S5-W1-INFRA · W6 窗口申请单登记（append-only）

> 本叶 = GL-S5-W1-INFRA / f36「窗口申请单」叶；**全离线**（未启 dev / 未连 CDP / 未连 4096·8770 / 未启停核·桥·guard / 未跑 live / 未 git 写）。
> 变更档 = `.trae/documents/20261102_模块0_f34f36_W6窗口申请.md`；四锚对应 = `checklist.md §十三` + 本节 + `note.md`。**本节不改 §十/§十一/§十二 任何已记结论。**

### 一、本批产物

| 件 | 路径 | 性质 |
|---|---|---|
| W6 窗口申请单（一页） | `test_reports/f36/w1/WINDOW_REQUEST.md` | **未执行**；含 C-f36-6/7/8/10 + A-19d 逐案命令/判据/回滚/证据、停机次数与时长预算、lease 切换风险与复原、协同要求 |
| 最小窗口方案（原样保留） | `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md` | 方案（不执行） |
| 协同窗口记录 | `test_reports/f36/pre/window.md` | 本轮**未追加**（开窗时先写后做） |

### 二、申请范围

- 共享核 4096 段（4096/4097/4098）+ 共享 guard；2 个 offset 实例（A/B）；**桥 8770 只观测**。
- 窗口类型 = 只读观测 + attach + **lease 切换**（guard 重启改 `leaseId`/`generation`）；**核 exe 不替换**。
- 时长：单轮 ≤5min；总 ≈39min（申请 45min）；**共享面停机 4 次**（R6 两次 / R3 一次 / R7 前复原一次）；桥停机 0 次。

### 三、本批台账（rules-7）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|
| **W1-W6-REQ**（f36 叶） | — | `general`（GL-S5-W1-INFRA 组下的 f36 叶） | W6 窗口申请单（一页）+ 四锚 append + 运行期只读复核 | `test_reports/f36/w1/WINDOW_REQUEST.md` + 变更档 + 四锚追加 | 本目录 + `.trae/documents/20261102_模块0_f34f36_W6窗口申请.md` | 删除本批新增件与本段 append（原文保留） | **由拉起方（GL-S5-W1-INFRA）从 `task` 工具结果捕获并回填**（本叶不自报；未回填 ≠ 不存在） | 已完成（文书段） |

### 四、授权状态与下一批次

- **待 D5 第二段授权**；另 **P-1（B7 稳定门）须人类显式豁免**（W0：5 判据 0/5）。
- 执行责任人 = **GL-S5-W1-INFRA 派出的执行叶**；按 `WINDOW_REQUEST.md §3` 逐案执行，`pre/window.md` 先写后做。
- 三值**不变**：`C-f36-6/7/8/10` 未闭合（部分达成 / 辅助证据）；`W6` 未闭合（live = 当前不可判定）；f36 整支未闭合。
