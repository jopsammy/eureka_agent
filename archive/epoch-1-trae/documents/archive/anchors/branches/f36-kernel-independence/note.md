# f36 · 核独立看护 · 长程接力锚点（note.md）

> **锚位**：f36 支线**交接锚点**（rules-5 §二 三段交接 / §三 note 元原则）。
> **定位**：跨断面接力——后续 agent 只读本文件即知「做到哪 / 为什么 / 未闭合 / 从哪接」。
> **批号**：**v7**（与 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `ledger/B0_design.md` / `ledger/D15_canonical_lease_ports.md` 同批号；v5 = D15 确认并入批，v6 = D15 观察项修补批，v7 = 呈裁前观察项 O-1~O-14 文本补丁批）。
> **七字段语义**：① 做到哪里 ② 为什么 ③ 已闭合 ④ 未闭合/残余 ⑤ 当前不可判定 ⑥ 下一步 ⑦ 失败回退点。

---

## ① 工程过程（已完成，按顺序）

1. 人类 2026-10-19 立项：dev-抢问题 C 类根因 = offset 实例的 electron 树托管共享核 4096，停任一实例整树连带杀共享核 + 桥 8770（f24 CG-C3 实证）→ 修复 = 让核像桥一样独立看护；另立基建支线 f36，加入 W1-β。
2. 人类 2026-10-20 裁定：W1-β 按 **内核列车**（f31 F4 → f36 → f34）推进；当前先做 **f36 B0 设计（设计-only，不落代码）**。**裁定出处（O-12）= 父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`，时间 02:50 / 03:10 / 03:40。**
3. B0 只读勘察（本批）：
   - `start_dev.py`：核口不清场、只探测；核口解析链；offset 实例注入 per-instance kernel config。
   - Cherry `OpenCodeKernelManager`：核由主进程 spawn 为子进程；基线始终拥有核；offset 实例可能首起核；`killExisting` 树杀/扫杀；`ensureReady` 按需。
   - 端口谱 + `runtime_ports*.json`：kernel 4096 共享、bridge external；运行时权威已漂移（记录 4097，实际 4096）。
   - 桥独立看护：`u0_bridge_standalone.py` + `bridge_guardian.SharedBridgeSupervisor` + sidecar + guard pidfile + 跨进程锁 + healthz respawn。
   - 终止语义：STARTUP 树杀、CG-C3 实测、start_dev 清场边界、父进程正常退出不必然杀核（现网孤儿核）。
4. B0 设计产出：`ledger/B0_design.md` v1（现状事实 / 根因链 / 不变量 / 独立看护架构 / 生命周期 / sidecar/guard/lock/events / 与 f31 F4 接口 / 启动链兼容 / 降级矩阵 / 资源护栏 / 双通道 / 决策 D1~D13〔v2 起为 D1~D14〕/ 判据映射 / 风险回滚 / 不可判定）。
5. 四锚补齐：`spec.md` v2（**当版标注；现统一为 v1**）/ `topology.md` / `tasks.md` / `checklist.md` / 本 note。
6. 证据落盘：`test_reports/f36/b0/readonly_survey.md`（E-01~E-47 + 运行时采样）。
7. **GN-004 审查 T1 独立审查**（2026-10-20）：结论 = **阻断（BLOCKED，有界）**——F1（D4=A 在写面不可实现：baseline free_scan ⇒ 4097）/ F2（D2=A 与 `port_spectrum.json` 声明冲突、写面缺该文件）/ F3（`runtime_ports` 写方静态可判为 4097，非「陈旧」）+ O-1~O-8。
8. **v2 第一次阻断修正批**（设计/锚点-only）：逐条处置见 `ledger/B0_design.md` §〇 修订记录 v2；新增 **W8 端口解析单源** + **D14**；四锚同步；证据 `readonly_survey.md` §2.4 追加更正。**未改任何产品代码/未构建/未重启核桥。**
9. **GN-004 审查 T2 独立复审**（2026-10-20）：结论 = **阻断（有界）**——N-1（`start_dev.py:307-367` 第四套端口解析 + `:471-472` 无条件注入，与发现链层 1 / D14=B 冲突）/ N-2（核心 RED 无批次落位，B2 后旧路径消失）/ N-3（D2×D14 只列 5/9 + prose 与表两说）/ N-10（freshness 三段重叠）；建议 N-4~N-9。
10. **v3 第二次阻断修正批**（设计/锚点-only）：逐条处置见 `ledger/B0_design.md` §〇 修订记录 v3；新增 **§4.6.1 start_dev 解析降级**、**B2-0 前置 RED**、D2×D14 全 9 组合、freshness 互斥三段；四锚同步；证据 `readonly_survey.md` §1.2-v3。**未改任何产品代码/未构建/未重启核桥/未 commit。**
11. **人类裁定回执**（2026-10-20）：D1=A / D8=A / D9=B（授权契约化）/ cherry 三文件授权；D2/D14 原选项均不批准 → **D15**；D4 基线 attach-only（基线仅 offset=0）；D5 = 5+37 = 42 次有界。
12. **v5 D15 确认并入批**（设计/锚点-only）：**D15 已确认**（规范端口优先 + 租约唯一权威 + 仅非核占用时固定顺序回退 + 消费方不扫描）→ ①D15 ledger 转「已确认」+ §2.7 W8 最终接口；②`spec.md` **C-f36-6~10** + 写面 + D4 语义 + v5 修订；③`checklist.md` **A-10e/A-15~A-21 + B-10/B-11** + D5 42 次 + D4 语义；④`tasks.md` W8 改 D15 + OB 文本补丁 + 台账；⑤`topology.md` W2 lease 写方 / W8 消费面 / X-7/X-8；⑥`ledger/B0_design.md` D2/D14 作废 + §10.1 D15 + §9.4 OB。**未改任何产品代码/未触 public/未构建/未重启核桥/未 commit。**
13. **GN-004 D15 并入复审（非 T3）**（2026-10-20，`ses_ea875bdc9ffecpe222IFHwZKMb`）：**警示放行**；W-1~W-9 需在 B2 前收口（W-1 回退口收养 / W-2 `resolveSharedKernelPort` 残口 / W-3 五处旧口径 / W-4 task_id 矛盾 / W-5~W-9 同轮建议）。**命名口径（O-10）**：该轮**不是 T3**；T3 = 本次交付前审查（待做）。
14. **v6 D15 观察项修补批**（`ses_ea86fd2a3ffegjRPGlgoHRqTRR`，设计/锚点-only）：①W-1 全候选区间 4096→4115 归属探测/收养 + **A-22/B-12**；②W-2 `resolveSharedKernelPort()` 处置 + 两个既有测试文件入 W8 写面/A-10f；③W-3 五处旧口径统一（留原文）；④W-4 task_id 统一为 `ses_ea88e82f5ffeDfdiNbjGXjukrj`；⑤W-5 两份变更档状态/路径/计数/出处；⑥W-6 canonical 身份谓词 + A-19 第三分支；⑦W-7 A-21 扫描面；⑧W-8 窗口/契约/锁/轮次命名；⑨W-9 A-20 间隔/持续告警。**未改任何产品代码/未触 public/未构建/未重启核桥/未 commit。**
15. **v7 呈裁前观察项 O-1~O-14 文本补丁批**（本批，设计/锚点-only）：①O-1 静态判据改正则 + 三 token 零命中 + 红先证「改前命中 1」（实测 `start_dev.py:357` 命中 1）；②O-2 契约两段式（W2 冻结临时字段集 → W4 仅公共落位，不前移）；③O-3 `tasks.md` §一 补两行 `task_id`（GN-004 `ses_ea875bdc9ffecpe222IFHwZKMb` / general `ses_ea86fd2a3ffegjRPGlgoHRqTRR`）+ §七 归因更正；④O-4 协同窗口扩至 A-15/A-16/A-22/B-10/B-12；⑤O-5 所有权谓词操作化（字段级 + 不可得三态矩阵，B0 §4.9）；⑥O-6 回退统一「升序首个空闲」；⑦O-7 退避统一 `[0,2,5,10,30]` 严格序列；⑧O-8 有效 lease 下周期区间二核检测 + A-19d；⑨O-9 字段统一 `lease.actualPort`；⑩O-10 审查轮次命名（D15 并入复审（非 T3）／审查 T3 = 本次交付前审查）；⑪O-11 A-10c 单一出口；⑫O-12 裁定出处（父会话 + 三时间点）；⑬O-13 EC-7 判定依据（W-1/W-6 属 D15 细化）；⑭O-14 A-21 证据力 + runbook `PYTHONPATH` + `bridge_guardian.py` 只读复用。**未改任何产品代码/未触 public/未构建/未重启核桥/未 commit。**

---

## ② 交接状态（三值）

- 支线整体：未闭合。
- B0 设计：**v7 呈裁前观察项 O-1~O-14 修补完成**；GN-004 审查 T1/T2 均判阻断（有界）并已修正，**D15 并入复审（非 T3）= 警示放行，W-1~W-9 已由 v6 处置；审查 T3（本次交付前审查）与 C-f36-1 人类批准仍待** → `未闭合`。
- 实现（B2）：`未开始`（复审后启动；**B2-0 前置 RED 为 B2 首步阻断门**；**W2 lease 写方为 W8 消调前置**）。
- 双通道（B3）：`未开始`（用例扩至 A-01~A-22（含 A-19d）/ B-01~B-12）。
- 锚点登记（C-f36-4）：四锚已齐（v5），但「加入 W1-β」的最终登记待 B4。

---

## ③ 做到哪里

- 设计面：`ledger/B0_design.md` v6 + 四锚 + `ledger/D15_canonical_lease_ports.md`（已确认；v6 观察项修补）+ 证据全部落盘。
- 已定位根因链（五段）：核被实例 spawn 为子进程 → 基线和 offset 都可能拥有核 → 实例树终止连带核 → 核无独立看护 → 共享面耦合。
- 已定位**次级根因（端口解析非单源）**：baseline `free_scan` 现算 4097 + 写方落盘 + `start_dev` 第四套解析/无条件注入（v3 识别）+ **`resolveSharedKernelPort` 残留无健康校验读口（v6/W-2）**；**D15 收口为「canonical 优先 + lease 唯一权威 + 固定回退 + 消费方不扫描」**，**W-1 补全回退口收养**。
- 已给出可落地的独立看护架构（guard + **lease 写方** + guard heartbeat + 跨进程锁 + healthz + 有界 respawn + freshness），并明确与 f31 F4 的接口（reload + config 单源）。
- **未落任何产品代码**；**未构建**；**未重启核/桥**。

---

## ④ 为什么

- **问题不在 start_dev 清场**：它早就把核口排除在清场清单外（`start_dev.py:14-17, 619-625`）。真正的耦合是**核的进程归属**（Cherry 主进程子进程）+ **缺少独立看护**。
- **桥的范式可复用**：独立 launcher + supervisor + sidecar + guard pidfile + 跨进程锁已在本工程验证（W10-5），核应同构而不是另造一套。
- **不能用「实例兜底 spawn」修复**：那会把归属耦合重新引入（停 A 仍可能杀核）。必须 attach-only + 独立 guard。
- **必须同时改配置路径**：offset 实例写 per-instance config、共享核读全局 config（`start_dev.py:502` vs `KernelManager.ts:102`）；F4 reload 只能重读核自己的路径，不能跨路径生效。故 D8 推荐共享 config 单源。
- **必须同时拆掉 `start_dev` 的第四套端口解析**（v3/N-1）：它把本机自算值无条件注入 env（`:471-472`），若保留则发现链首层会被本机值占据、**lease 权威**（D14=B 同义）不可能成立。故 `start_dev` 只做「单源投影」，不再自算/扫描（D15 已确认）。
- **不依赖对 CG-C3 精确死因的判定**：独立 guard 让核不在实例树内，job/stdio/树杀三种机制同时失效。
- **D15 为何是「canonical 优先 + lease 唯一 + 升序首个空闲回退」**（人类 2026-10-20 确认；O-6 统一措辞）：单一候选项（固定 4096）牺牲鲁棒性；自由 free_scan 又制造多真相源。D15 把权威前移到 **lease**（guardian 唯一写方），canonical 只作首选；回退只由 guardian 在「非核占用」时按 **4096→4115 升序首个空闲**执行（O-6）；消费方只读 lease、**永远不扫描**——可预测性与鲁棒性同时成立。
- **D4 为何必须钉死语义**：基线 = offset=0 dev-default 的**人类交互席位**，不是系统串行闸门；MDLT 一律用 offset 实例，避免「等基线」把并行活测重新串行化。
- **OB-2 为何用 guard heartbeat 而非 sidecar.asOf**：sidecar 可被其他写入者刷新或保留旧值；blind 判定必须只依赖「guard 仍活着」的证据，否则 guard 死了也会假 fresh。
- **EC-7 判定依据（v7/O-13）**：W-1（回退口收养）与 W-6（canonical 身份谓词）**属对已确认 D15 的细化，不改变 D15 语义**（D15 仍是「canonical 优先 + lease 唯一权威 + 非核占用时确定性回退 + 消费方不扫描」）⇒ 按 EC-7 判为**常规进度（L1 静默记录）**，**不触发新的 L3 请示**；O-5 只是把该谓词**操作化**（原谓词不可执行），同属细化；仅当细化改变语义（如放弃 lease 权威 / 允许消费方扫描）才必须重新呈裁。

---

## ⑤ 未闭合项（显式，非沉默）

1. **C-f36-1~10 全部未满足**：本批只有设计 + D15 并入 + 观察项文本补丁，没有运行期证据。
2. **人类裁定**：D1/D4/D5/D8/D9/**D15** 已确认；D2/D14 由 D15 取代（已确认）；**C-f36-1 批准仍待**。
3. **GN-004 审查 T3 未做**：v7（含 W-1~W-9 + O-1~O-14 修补）待 **审查 T3（本次交付前审查）**（审查 T1/T2 阻断已修正、**D15 并入复审（非 T3）** 为警示放行，v6/v7 修补后须完整复审）。
4. **B2 未启动**：B2-0 需复审 + 协同窗口（不依赖 F4）；**W2 lease 写方**与 W8 消费面等 f31 F4 部署窗。
5. **D9=B 契约未创建**：`public/schema/kernel/kernel_sidecar.schema.json` 需走 s0601 + Geass + 人类；本批禁触 `public/**`。
6. **cherry 参考资产授权**：**已取得（2026-10-20）**；B2 变更档须登记原文 + 日期 + 改动清单；**W-2 追加两个既有测试文件**（随三文件授权批次留痕）。
7. **W8/D15 未落地**：端口解析尚未切到 lease（baseline 仍按 free_scan 算 4097；`start_dev` 仍有第四套解析与无条件注入；**`resolveSharedKernelPort` 仍无健康校验读 `runtime_ports`**）——这是 D4 的前置缺口。
8. **B2-0 前置 RED 未采集**：B2 一旦改码，旧路径消失 ⇒ RED 不可补做（N-2 阻断门）。
9. **桥消费方改动未协同**：`u0_http_bridge.py` / `u0_bridge_standalone.py` 属共享面，B2 前须 `cross-branch-coordination`（X-7）。
10. **OB-1/OB-2/OB-3**：文本补丁已落（`ledger/B0_design.md` §9.4），**实现与机测未做**。
11. **D5 42 次 / D4 语义 / W-1 收养**：机判已定义（A-20/A-21/A-22/B-12），**未执行**。
12. **W-2~W-9**：设计面已收口（v6），**实现/机测未做**。
13. **O-1~O-14（v7）**：文本/判据已收口（本批），**实现与机测未做**——尤其 O-1 的「改前命中 1」必须在 B2 改动**前**实测留证（改后代码已无扫描分支，无法回溯）。

---

## ⑥ 当前不可判定

1. CG-C3 核死亡的精确机制（job object / stdio 断管 / 树杀）——未隔离验证；设计不依赖。
2. detached guard 由 start_dev 拉起能否躲过 `/T` 树杀——未验证；D1 推荐显式独立启动规避。
3. `opencode serve` 在 stdio 重定向到文件 + detached 下的稳定性——未实机验证（B2 首项）。
4. 核是否产生需要 `/T` 清理的长寿子进程（plugin npm install / LSP）——未枚举；D10 采用先精确后核验 `/T`。
5. F4 reload 在共享 config 单源后的实际生效面（provider/model/agent 之外）——依赖 f31 部署 + B-07。
6. Cherry 侧 `KERNEL_PORT` 模块级常量（`OpenCodeKernelManager.ts:61-62`）——**取值时点已判定**（模块加载求值一次）；**D15 要求改动态 lease 解析**，「每请求开销」未评估（B2/B3 复测）。
7. 是否需要在开机/登录时自动启动 guard（Windows 服务/启动项）——超出本支线。
8. guard 在 N=3~4 实例下的 healthz 负载——理论轻量，待 B-08 实测。
9. **核心 RED 能否在改前建立（N-2）**：需先让被测实例成为核 owner；现网核 10012 为孤儿（父进程已消失）⇒ 需由 A/基线实例重启核建立归属。**能否建立、耗时多少，当前不可判定**（B2-0 首步实测）。建立不成 ⇒ A-12/B-02/B-03 的 RED「当前不可判定」并上报，**不得默认跳过**，也不得在 B2 改码后补做。
10. **D15 canonical 归位**：回退 4097 后 4096 释放，是否运行期主动迁移——设计采用**不迁移、下次启动归位**（避免在飞会话换口）；验证待 B3。
11. **无 lease 且 canonical 被非核占用**时消费方只能显式错误（无法自行发现 4097）——错误可行动性待 B3。
12. **D15 回退下的多实例一致性**：所有消费方读同一 lease，但各自 health 校验时点不同，是否存在瞬时「部分实例已看新 lease、部分仍看旧」的窗口——理论存在（原子写 + 单文件），**影响面未实测**（B-10 观察）。

> **已判定（不再列为不可判定）**：`runtime_ports.json` 的 `kernel` 写方在共享核监听 4096 时**稳态写 4097**（每次启动现算现写）——见 `ledger/B0_design.md` §14.1 P-1（v1 的「预期写 4096」假设已被证伪）。

---

## ⑦ 下一步 / 接续入口

**接续入口（唯一）**：`ledger/B0_design.md` §十（决策点 + §10.1 D15）+ §9.4（OB 文本补丁）+ §十四（不可判定）+ 本 note §②。

1. **B1**：拉起 GN-004 **复审 v6（含 W-1~W-9 修补）** + 人类 **C-f36-1 批准**；裁定项（D1/D4/D5/D8/D9/D15）已回执，只需核销。
2. **B2 前 3 项观察**（文本已落、实现时执行）：OB-1（A-10e start_dev 判据）/ OB-2（freshness asOf 唯一源 + 边界）/ OB-3（D15 回退/收养代价）→ 见 `ledger/B0_design.md` §9.4。
3. **B2-0（首步，阻断门）**：旧路径 RED 采集（A-12 / B-02 / B-03）——协同窗口 + owner 前置 + 器械自检 + 红先证；证据落 `test_reports/f36/pre/`（窗口 = `pre/window.md`）；**未落盘不得改码**（`checklist.md` CP-f36-2a）。
4. **B2**（复审放行后）：按内核列车等 f31 F4 部署窗 → **W2 lease 写方/契约（含 W-1 全区间收养）** → **W8 D15 消费面**（`port_spectrum.json` / `portSpectrum` 含 `resolveSharedKernelPort` 处置 / `start_dev` / manager / **bridge+U0 消费方**（协同））→ W3 / W4。
5. **B3**：通道 A（A-01~**A-22**，含 A-10e/A-10f/A-15~A-19/A-20/A-21/A-22）+ 通道 B（B-01~**B-12**）的 **GREEN + 复验**；RED 已由 B2-0 完成，不重复。
6. **B4**：收口 + 锚点登记 + 加入 W1-β。

> **W1-β 内核列车等窗**：不构建、不重启核/桥；共享核/桥任何重启走 `cross-branch-coordination`。

> **O-6 口径（v2 统一）**：本 B0 叶的 `actual agent id` = **`ses_eaa86d68dffelZFdsAHuraSp6y`**，**来源 = 主线程 `task` 工具返回（拉起方回填）**。原文保真（v1 表述）：「本 B0 叶的 `actual agent id` **当前不可判定**——由拉起方从 `task` 工具结果捕获并回填 `tasks.md`；叶内自述无效。」——该表述已作废。

---

## ⑧ 失败回退点

- **设计回退**：本 note + `ledger/B0_design.md` + `topology.md` + `tasks.md` + `checklist.md`（均为本批产出）。
- **实现回退**（未来 B2）：`OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json` / `start_dev.py` / `STARTUP.md` / `u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py` 改前快照 + 新增 guard 文件删除；按 rules-6 变更档。
- **运行回退**：停 guard → 按 `STARTUP.md` 由人类/GUI 手动拉起核（恢复旧路径）。
- **契约回退**（D9=B）：s0601 CHANGELOG / 版本回退。

---

## ⑨ 审查记录

| # | 审查 | 结论 | 备注 |
|---|---|---|---|
| 审查 T1 | GN-004（2026-10-20，B0 设计审查） | **阻断（BLOCKED，有界）** | F1/F2/F3 必改 + O-1~O-8；阻断点 = 端口解析未单源（baseline 算 4097） |
| 审查 T1-fix | v2 第一次阻断修正批 | **修正完成，未复审** | 逐条处置见 `ledger/B0_design.md` §〇 v2；**不构成审查通过** |
| 审查 T2 | GN-004（2026-10-20，v2 复审） | **阻断（BLOCKED，有界）** | N-1（`start_dev` 第四套解析 + 无条件注入）/ N-2（核心 RED 无落位）/ N-3（D2×D14 5/9 + 两说）/ N-10（freshness 重叠）+ N-4~N-9 |
| 审查 T2-fix | v3 第二次阻断修正批 | **修正完成，未复审** | 逐条处置见 `ledger/B0_design.md` §〇 v3；**不构成审查通过** |
| （裁定） | 人类 2026-10-20 最小集回执 | **D1/D4/D5/D8/D9 确认；D2/D14 不批准 → D15** | 非审查结论；触发 D15 设计 |
| **v5 并入** | D15 确认并入批（设计叶） | **并入完成，未复审** | `ledger/B0_design.md` §〇 v5 + §9.4 OB；**不构成审查通过** |
| **D15 并入复审（非 T3）** | GN-004（`ses_ea875bdc9ffecpe222IFHwZKMb`） | **警示放行** | W-1~W-9（W-1/W-2 高；W-3/W-4 中；W-5~W-9 同轮建议）；**非 T3、不构成审查通过** |
| **v6 修补** | D15 观察项修补批（`general`，`ses_ea86fd2a3ffegjRPGlgoHRqTRR`） | **已处置，未复审** | 逐条见 `ledger/B0_design.md` §〇 v6；`test_reports/f36/b0/d15_merge_selfcheck.md` §八；**不构成审查通过** |
| **v7 修补** | 呈裁前 O-1~O-14 文本补丁（`general`） | **已处置，未审查** | 逐条见 `ledger/B0_design.md` §〇 v7；`test_reports/f36/b0/v7_selfcheck.md`；**不构成审查通过** |
| 审查 T3 | GN-004（**本次交付前审查**） | 未开始 | 待拉起；须完整独立复审（不得只审「上次那几点」；**W-1~W-9 + O-1~O-14 必核销**） |

> **流程纪律**：v5 并入后必须**完整独立复审**（不得只审「上次那几点」）；本 note 不声称闭合。

---

## ⑩ s0401 写前闸门记录（本批）

| 项 | 结果 |
|---|---|
| 场景归类 | **工程交接锚点**（`spec` 四件套 + ledger + note；本批未写 current-note） |
| 判定 | **ALLOWED** |
| 路径核对 | 仅 `D:\eureka_agent\.trae\specs\f36-kernel-independence\**` + `D:\eureka_agent\test_reports\f36\b0\**`（新增 `v7_selfcheck.md`）+ 两份 20261020 f36 变更档（状态/口径/出处更正） |
| 核心资产 | 未触 `public/**`、`.trae/rules/**`、根 `AGENTS.md`、入口文件 |
| 破坏性动作 | 无（无删除/覆盖/移动产品代码；仅本文档族内改写 + 证据追加） |
| 格式核对 | 四锚齐；note 三段交接 + 七字段；证据独立落盘（**含 `v7_selfcheck.md`：O-1~O-14 处置 + O-1 两跑红先证 + 四锚映射 + grep 自检**）；B0 含决策点（D1~D15）与判定项/不可判定项分列；**C-f36-1~10 × W1~W8 映射自检（v7 未变更映射）** |
| 三值 | **未闭合**（设计产出 + D15 并入 + W-1~W-9 + O-1~O-14 修补，待审查 T3（本次交付前审查）/ C-f36-1 批准） |

---

*文件：`note.md`｜2026-10-20 v7（呈裁前 O-1~O-14 文本补丁）｜状态：B0 设计产出 + 审查 T1/T2 阻断修正 + D15 并入 + W-1~W-9 修补 + O-1~O-14 修补，未闭合（待审查 T3（本次交付前）+ 人类批准 C-f36-1）*


---

## 审查记录（B0，2026-10-20）

- **审查 T1 一审** ses_eaa77f405ffeMaUfEXsDIlY0GL = **阻断（有界）**：F1 端口解析写面缺口 / F2 单一真相源冲突 / F3 4097 误列不可判定；O-1/O-2/O-6 必改。
- **审查 T1 二审** ses_eaa545231ffeslIHJtKEHYTDCh = **阻断（有界）**：N-1 start_dev 第四套解析与 D14=B 冲突 / N-2 核心 RED 无批次落位 / N-3 D2×D14 表不自洽 / N-10 freshness 区间重叠。
- **审查 T1 三审** ses_eaa3d18c3ffe2CDHP2B1ZDRW0B = **警示放行（CAUTION-PASS，无 SOFT_BLOCK）**；11 观察项（3 中：OB-1 start_dev 侧判据 / OB-2 freshness asOf 源 / OB-3 D2=B 下游代价；8 低）。
- **审查 T3（D15 并入面）** = **警示放行**：W-1（回退口收养）/ W-2（`resolveSharedKernelPort` 残口）/ W-3（五处旧口径）/ W-4（task_id 矛盾）为 B2 前必改，W-5~W-9 同轮建议；**v6 已逐条处置，未复审**。
- **当前** = 待 GN-004 复审 v6 + 人类 C-f36-1 批准；B2 前补 OB-1/OB-2/OB-3 实现时执行；**不构建、不重启**。


---

## 人类裁定回执（2026-10-20，v5 更新；v7 补出处 O-12）

- **裁定出处（O-12）**：父会话 **`ses_eaae0f021ffeYw72rAoR0ixxWJ`**；时间 **2026-10-20 02:50 / 03:10 / 03:40**（最小裁定集 / 呈裁说明成文 / D15 确认回执）。

- **D1 = A**（显式独立启动）；**D8 = A**（共享 config + F4 reload）；**D9 = B**（sidecar 契约化，授权）；**cherry 三文件授权批准**。
- **D2/D14 = 原选项均不批准** → **D15 已确认（2026-10-20）**：**规范端口优先（canonical 4096）+ 租约唯一权威（lease）+ 仅非核占用时 4096→4115 升序首个空闲回退（O-6）+ 消费方不扫描**（正本 `ledger/D15_canonical_lease_ports.md`）。
- **D4 = 基线固定 attach-only**；语义钉死：**基线仅指 offset=0 dev-default**，不是全系统串行闸门；**MDLT 一律用 offset 实例**（不得以基线为前置门）。
- **D5 = 5 次连续 + 37 次 × 5 分钟 = 42 次有界**；耗尽 quiesce + 持续告警；连续健康 10 分钟重置计数。
- 下一步：① **审查 T3（本次交付前审查，含 W-1~W-9 + O-1~O-14 核销）+ C-f36-1 批准**；② B2 前观察（OB-1/OB-2/OB-3 + O-5/O-6/O-8）**文本已落、实现时执行**；③ 按 **W1-β 内核列车**等 f31 F4 部署窗，**不构建、不重启**；④ B2 顺序 = B2-0 → W2 lease 写方 + 冻结临时字段集（含 W-1 全区间收养 / §4.9 谓词 + 出生证 / O-8 周期二核检测）→ W8 D15 消费面（含 W-2 残口）→ W3 → **W4（仅公共落位）**；⑤ 桥消费方改动走跨支线协同（`bridge_guardian.py` 只读复用，O-14）。


---

## C-f36-1 批准（2026-10-20）

- **人类批准 f36 设计方案（C-f36-1）**，并指示 **W1-β 独立推进**（不等 W1 主线 T2 队列；此前 A 冻结解除）。
- 下一步 = **B2-W2（guard + lease）** → W8 → W3 → W4；测试用隔离端口/数据根，**不触 4096/8770**。
- **重启共享核 4096 前另发协同通告 + 取得窗口**；未获窗口不得重启。
- F34 P1 解冻（P2 + 检测器推进）；f27 后段按 W1-β 自身节奏。


---

## B2 实现进度（2026-10-20）

- **W2 完成**（`ses_ea788577effeEupeOp7B73NikU`）：guard/lease/launcher + 32 单测；lease 唯一写方、canonical 优先、42 次、收养、二核检测。
- **W8 完成**（`ses_ea747e949ffetliTxq8uUU3lT9`）：`portSpectrum` / `port_spectrum` / `start_dev` / manager / 桥/U0 改 lease 优先；不扫描。
- **W3 完成**（`ses_ea7046d41ffeaaWmhFj4CNu7Sf`）：非 SI（含基线）attach-only；config reload 不 kill；start_dev 不注入 per-instance config。
- **W4 契约落定**：`public/schema/kernel/kernel_sidecar.schema.json` 1.0.0（Geass `ses_ea6ea5cc6ffeKtIylJpEttfKFA`；与草案逐字节一致）。
- **未做**：W5 双通道（需真实多开/共享核窗口）、W6 集成、W7 收口；**未构建/未重启**。
- **下一步**：B2-0 RED（旧路径）→ W5 通道 A/B（隔离端口/窗口）→ W6 集成 → GN-004 T3 + 人类闭合。


---

## B2/B3 真机批（2026-10-21）

- **guard 修复**：netstat 中文状态词导致扫描恒空（detached 实测）→ 改「远端端口=0」判据；空快照短重试；ours_unhealthy 回收重建；未来心跳 blind。51 passed。
- **核部署**：全平台构建失败（Linux arm64 Bun 产物下载失败）→ `--single --skip-install` 成功；版本 `0.0.0-dev-202610201752`；F4 reload / F34 terminate 真机可用。
- **真机 GREEN**：B-01/B-02/B-03（owner 断言）、B-05、B-06、B-07、B-10/B-12；证据 `test_reports/f36/*.json`。
- **偏差**：B2-0 RED 未采（A-12 当前不可判定）；B-08/B-09/B-11、A-21 动态面未跑；F34 真实卡死未复刻。
- **当前环境**：guard + 独立桥 + 核 4096（新 exe）；无 dev 实例遗留；offset 20 已领用（测试后释放）。


---

## W5b 收口（2026-10-21，人类 C-1/C-2/C-3-C 裁决后）

- **C-1 直接做**：重建 pre-W3 旧路径 + 两处测试接缝（独立口 4124 / 自动 ensureRunning），kernel parent=electron 26096；停树 803ms 内核死；共享 4096/8770 owner 不变 ⇒ A-12/B2-0 RED = GREEN（test_reports/f36/pre/）。
- **C-2 直接做**：B-10/B-12 全量（dummy 4096 → 4097、全区间 owner、核数=1、kill guard+删 lease → adopt 4097、归位 4096）；B-11 严格（offset41 自己的投影篡改 → 重启回 4096、核/桥 owner 不变）；C-f36-2 真实双进程锁（持锁期 false、释放后 true）。
- **C-3-C 阈值 3**：ours_unhealthy 第 1/2 次 fail_loud（不杀），第 3 次 reclaim；healthz 恢复/pid 端口变化/ours 消失清零；6 passed + 红先证。
- **文档**：.trae/documents/20261021_模块0_f36_W5b_B2-0与全证据.md；checklist §十一 / tasks §十二 / D15 §2.3 / B0 §4.4 / spec C-f36-8 已回写。
- **未闭合**：GN-004 审查 T3（纳入本批证据）+ W1-β 联合收口（F34/F27）。


---

## 2026-11-01 T3 P0-2 追认（诊断草稿 · f36 叶）

### ① 做到哪里

- 处置 `GN-004 审查 T3`（`ses_e6b36d9e3ffeGSZ62S78GrM7W7`，阻断有界）的 **P0-2**：按人类批#2 裁决 #4 落「追认 2026-10-21 C-2 直接授权为等价替代 + `b10_b12_full` 降级为辅助 + `C-f36-6/7/8/10` 最终依据 = W6 新证据」。
- 产出：变更档 `.trae/documents/20261101_模块0_f36_T3P0-2追认.md`；四锚追加（`checklist.md §十二` / `tasks.md` 2026-11-01 节 / `topology.md §九` / `spec.md §七` / 本段）；W6 最小窗口方案 `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md`（**只成文、不执行**）。
- **未做**：T3 复审、P0-1（C-f36-4）、P1 群、W6 live、C-f36-1/2/3/5/9 任何补证。

### ② 为什么这样追认

- 人类答复「同理，直接做。没有任何障碍」（`.trae/documents/20261021_模块0_W1β裁决回执与C5统一模型.md:26`）在当时语境（被裁项 = C-2 共享核测试窗口与协同）下，**授权的就是「立即执行真机项」本身**；未选 C-2-A 的窗口形式，也未选 C-2-B/C。
- 故把它登记为**等价授权**而非「无授权」：若判整体作废，等于否认人类当时明确放行；若直接判闭合，等于把流程合规当运行期证据——两者都不忠实。
- 采取第三条路：**降级为辅助 + 最终判据前移到合规 W6 窗口**，同时把「通告/ack/窗口起止缺位」作为**偏差如实登记**（不美化）。
- `B0_design.md:715`「无窗口执行 = 流程违规，结果不得采纳」的规则**未被废除**：它仍对 W6 及以后生效；本次追认只对 **2026-10-21 该单批**作一次性等效认定。

### ③ 已闭合（本批）

- P0-2 的人类裁定项 = **已处置**（不是判据闭合）。
- `pre/window.md` 实况 / `kernelKilled` 次数 / 桥 owner 未变 / 核复原 4096 / C-2 出处 = **已核实并落案**（`checklist.md §十二-④`）。

### ④ 未闭合项

1. **T3 未转通过**：P0-1（四锚状态行 + `current-note` 七字段④）**未做**；P1-1~P1-11 未逐条处置；T3 复审未拉起。
2. **`C-f36-6/7/8/10` 未闭合**（辅助证据在案，最终判据待 W6）。
3. `C-f36-7` 4098 分支、`C-f36-8` `ours_unhealthy` 真机分支、`C-f36-10` A-19d 真机 = **均未实测**（已列入 W6 方案，非本轮）。
4. `C-f36-9` 的 **P1-4 判据级超范围** + `kernel=null` 分支 = 另案未处置。
5. `C-f36-3` 的 **B-04** 仍缺（W6 方案给补齐路径，未执行）。
6. `C-f36-4` 的 `current-note` 七字段④ = **本批未写**（越出本叶写面：`current-note.md` 为根级锚点，归 W7/主线程）。
7. **W6 live 端到端 = 当前不可判定**（共享面窗口未开）。

### ⑤ 当前不可判定

- W6 窗口何时可得（依赖 B7 稳定门 + 与 f27 R9 / f34 T2/T3 错峰）。
- `ours_unhealthy` 真机构造手段（本方案建议 `psutil.Process.suspend()` 保持「活体但不健康」；**是否在本机 PowerShell 安全层下可用，未验证**）。
- A-19d 的 120s 检出在负载下的稳定性（时序判据，标「负载敏感」，需 ≥2 次隔离复跑）。

### ⑥ 下一步 / 接续入口（唯一）

1. **W6 窗口责任入口** = `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md`（§一 前置 → §二 逐案 → §三 时长预算 → §四 协同要求）。
2. 窗口前置：B7 结论/豁免 → 共享核桥 owner + 版本确认 → offset 领用（非 baseline，避开 1~10 保留段）→ B-04 补齐 → 器械自检 + 红先证。
3. 窗口产出回写：`checklist.md` 新证据节 + `tasks.md` W6 行 + 本节 ④ 收敛。
4. 与 P0-1 并行：四锚状态行 + `current-note` 七字段④ 由 W7/主线程落（本叶不越界写）。

### ⑦ 失败回退点

- 删除本段 + `checklist.md §十二` + `tasks.md` 2026-11-01 节 + `topology.md §九` + `spec.md §七` + `test_reports/f36/w1/**`；既有原文未被改写。
- 若人类撤销追认 → `b10_b12_full` 回到「可采纳性未定」，`C-f36-6/7/8/10` 三值**不变**（仍为未闭合），仅失去辅助证据用法。

### ⑧ s0401 写前闸门（本批）

| 项 | 结果 |
|---|---|
| 场景归类 | **工程交接锚点**（`.trae/specs/f36/**` + `.trae/documents/**`）+ 证据域（`test_reports/f36/w1/**`） |
| 判定 | **ALLOWED** |
| 核心资产 | 未触 `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`.trae/specs/s5-finalization/**`、他支线锚点 |
| 破坏性动作 | 无（无删除/覆盖；四锚均为 append-only，既有结论行逐字保留） |
| 格式核对 | 变更档 frontmatter 齐（`issue_id 模块0-20261101-04`）+ 四章齐；命名 `20261101_模块0_f36_T3P0-2追认.md` 合规 |
| 三值 | **未闭合**（追认动作已落；判据未闭合、W6 未执行） |

---

## ⑨ 2026-11-02 GL-S5-W1-INFRA · W6 窗口申请单（诊断草稿，全离线）

### 做到哪了

- 产出 **W6 窗口申请单（一页）** = `test_reports/f36/w1/WINDOW_REQUEST.md`：申请对象/窗口类型/前置 P-1~P-8/**逐案（R0、R0b、C-f36-6、C-f36-7 的 4097 与 4098 分支、C-f36-8 的 R4/R5/R6、C-f36-10 的 R7 + A-19d、R8）命令骨架 · 机判 · 回滚**/时长与停机预算/**lease 切换风险与复原**/协同要求/不执行声明；
- 四锚 append：`checklist.md §十三` / 本段（`tasks.md` 同批登记）；`pre/window.md` 本轮**未追加**（开窗时才先写后做）。

### 运行期只读复核（2026-11-02 20:1x）

| 项 | 实测 | 影响 |
|---|---|---|
| 4096 / 构建 | owner **34132**；构建 **`0.0.0-dev-202610240406`**（M13 构建，exe 176,447,488 B / 2026-10-24 12:07:24） | P-2 满足；**核 exe 不需要替换** |
| lease | `state=ready` / `actualPort=4096` / `guardPid=8348` / `generation=2` / `adopted=false` / `fallback.used=false` | P-2 满足；R1 起点即 canonical 空闲态 |
| 8770 | owner **12320** | P-3 满足（本窗只观测） |
| 4097 / 4098 | **均 FREE** | 回退口可用（R2/R3/R7 无需先清障） |
| offset 24 / 26 | 三口 FREE；**25 被未登记实例占用**（34368/33068，20:16 起） | **改用 24 / 26**（偏离 `W6_MIN_WINDOW_PLAN §一 P-4` 的 24/25 建议，属登记缺口，登记在案） |
| 资源 | `avail ≈ 10497MB` | P-8 满足；串行起 A 后约 7.9GB，仍 ≥6144 |

### 为什么

- **申请单 ≠ 方案**：`W6_MIN_WINDOW_PLAN.md` 是逐案执行脚本，缺「申请对象/授权层级/停机次数/lease 切换复原」四项，无法递交裁决；申请单补的正是这四项。
- **诱导最小停机**：R2 复用 R6 产生的「dummy 占 4096 + 核在 4097」状态，不额外停机；全程停机压到 **4 次**，桥 0 次 —— 减少共享面抖动。
- **lease 切换必须先写复原**：guard 每次重启都换 `leaseId/generation`；若中途失败可能留孤儿核。申请单 §5 给出「停 guard → 按旧 pid 停孤儿 → 起 guard → 复核 4096」的确定性复原。
- **B7 门是硬前置**：W0 五判据 0/5 且 ③ CPU 峰值 43.7% > 30%；未拿到人类豁免就开窗 = 违规，故申请单把 P-1 单列为「未满足」。

### 未闭合项

| # | 项 | 三值 | 入口 |
|---|---|---|---|
| N1 | C-f36-6 canonical 优先（运行期） | **未闭合（辅助证据）** | 申请单 §3 R1 |
| N2 | C-f36-7 4097 / **4098** 回退 | **未闭合（4098 未实测）** | 申请单 §3 R2/R3 |
| N3 | C-f36-8 回收 / `ours_unhealthy` / adopt | **未闭合（真机分支未复现）** | 申请单 §3 R4/R5/R6 |
| N4 | C-f36-10 单核 + **A-19d** | **未闭合（A-19d 未做）** | 申请单 §3 R7 |
| N5 | W6 live 端到端 | **当前不可判定** | 全部 R 轮 |
| N6 | B7 稳定门 / 人类豁免 | **未满足** | 人类裁决 |
| N7 | D5 第二段授权 | **未获** | 人类裁决 |
| N8 | offset 25 未登记占用 | **登记缺口**（非本支线） | 上报协调（禁清场） |

### 接续入口

1. **授权入口** = 上报申请单 → 等 **D5 第二段授权** + **P-1 豁免**；两者齐备才开窗。
2. **开窗第一动作** = `pre/window.md` 追加条目（起止 + 动作清单 + 复原承诺）——**先写后做**。
3. **执行顺序** = R0 → R0b → R1 → R4 → R5 → R6 → R2 → R3 → R7 → R8；中断重开需从 R6 起重跑（R2 依赖其状态）。

> 本段为诊断草稿（rules-5 §3.2），**不宣称 W6 完成、不宣称 f36 闭合**。

---

## ⑩ 2026-11-07 S-B4 · W7 收口 / W6 集成 / C-f36-1 批准包（静态文书叶）

### 做到哪了

- 产出 `ledger/s_b4_w7_package.md`：W7 逐条判据（证据/缺口/验收/回退 + 「内核独立」L0~L4 分层）、W6 集成计划（触面分级/共享核停机步骤/协同对象/冻结窗口/回退/19 项 checklist，**不执行**）、C-f36-1 人类批准包（A/B/C/D 选项 + 推荐 A+D）、共享面清单与 TK-6 边界（只读 attach vs 重启）。
- 四锚已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note（2026-11-07 10:30–10:38，逐份原文）；另读 `branch_gap_audit` f36 行、`test_reports/f36/{b0,w0,w1,w6_w7}/**`、`f36/ledger/**`、`AGENTS §4.13/§4.15/§4.16`、`s5-finalization` 的 V2/TK-6 口径。

### 只读现状（2026-11-07 10:39，未动共享面）

- 核 4096 = pid 9892（parent guard 9812）；lease `state=ready`/`actualPort=4096`/`adopted=false`/`generation=2`；4097/4098 FREE；桥 8770 = pid 11180（**与历史 14816/12320 不同，owner 侧已重启过**）；`avail≈10594MB`。
- 本叶仅只读查询；未启停/未占用/未杀核·桥·guard。

### 为什么

- `branch_gap_audit` 把 f36 归入「车道 A：W7 文书可并行」；本叶据此只做静态文书与协同材料，不越界触共享面。
- 「内核独立」当前只能到 **L1 实现 + L2 机械证据 + L3 历史辅助**；L4（合规窗口复证 + 锚点 + 人类 final）未达成 ⇒ 对外不得称「已独立/已闭合」。

### 未闭合项

1. **W7 = 未闭合**：C-f36-4 的 P0-1（四锚状态行 + `current-note` 七字段④）未做；`current-note` 属主线程写面，本叶禁写。
2. **W6 = 未闭合**：live 端到端 = 当前不可判定；B-04 缺；窗口未开（D5 第二段授权未获 + P-1 B7 稳定门需人类豁免）。
3. **C-f36-1（判据）= 未闭合**：RED 对象替换 P1-5；W6 未覆盖共享 4096；人类裁 A/B/C/D 待定。
4. **C-f36-6/7/8/10 = 未闭合（辅助证据）**：最终门位 = W6 合规窗口新证据；4098 分支 / `ours_unhealthy` 真机 / A-19d 真机均未跑。
5. **C-f36-9 = 未闭合**（P1-4 判据级超范围）；**C-f36-2/3/5 = 未闭合**（证据包 / B-04 / K2C）。

### 接续入口（唯一）

1. `ledger/s_b4_w7_package.md` §六「待人类 / 待协同」→ 先取 H1（C-f36-1 有条件批准）、H2（D5）、H3（P-1 豁免）、H4（窗口 + ack）。
2. 窗口执行 = `test_reports/f36/w1/WINDOW_REQUEST.md` + `W6_MIN_WINDOW_PLAN.md §二`（开窗先写 `pre/window.md`）。
3. P0-1 由主线程落 `current-note` 七字段④ + 四锚状态行；随后拉起 GN-004 T3 复审。

### 失败回退点

- 删除 `ledger/s_b4_w7_package.md` + 本段；既有四锚 / 证据原文未被改写。
- 若人类选 C（不批准 C-f36-1）⇒ 本包 §4 的 A 选项作废，f36 维持未闭合，W6 仍按既有计划但不作闭合依据。

### s0401 写前闸门（本段）

| 项 | 结果 |
|---|---|
| 场景归类 | **工程交接锚点**（`f36/ledger/**` + `note.md` append） |
| 判定 | **ALLOWED** |
| 核心资产 | 未触 `public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、他支线锚点 |
| 破坏性动作 | 无（新增文件 + note 追加；未覆盖既有结论） |
| 三值 | **未闭合**（文书交付；判据未动） |

> 本段**不宣称 W6 完成、不宣称 W7 完成、不宣称 f36 闭合**。


<!-- S5-GLOBAL-20261113 -->
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/f36.md`（8 待裁 / 25 选项 / 20 证据）。
- 事实校正：W6 已于 2026-11-08 在 D-PL-4 授权下执行 R1–R8（R5a=UNDECIDABLE，其余 PASS）；仍未闭合（GN-004 T3 / 人类 final / 锚点回写）。
- **共享核停机窗口本批禁止开启**（须新授权 + 协同 ack + 资源门 + 先写 pre/window.md；共享面 PID 已变须重采）。
- 三值：材料完成；裁决未开始；f36 未闭合。

<!-- S5-PARALLEL-20261113 -->
## 人类门材料 · 独立复核（append-only，2026-11-13）

- 叶 task_id：`ses_e2dd1df57ffes07hE6Lo1WLo1V`（S5-PARALLEL E4）。
- 44 项 / 129 选项独立复算一致；本支线 8 项 / 25 选项；证据存在率 100%。
- stale 校正：W6 已于 D-PL-4 执行 R1–R8（仍未闭合，GN-004 T3 / 人类 final / 锚点回写待）；共享核停机窗口仍禁止开启。
- V2 五件仍 `awaiting_human`（5/5），`public/schema/prokaryon/` 不存在；治理可达，状态未变。
- 证据：`test_reports/s5_parallel_20261113/human_gates/**` + `v2_state/**`；组账 `LEDGER.md §五`。
- 三值：材料完成；裁决未开始；f36 未闭合。
