# f36 · 核独立看护（停实例不连带杀共享核/桥）· B0 机制设计 · **v7（观察项 O-1~O-14 文本补丁批）**

> **锚位**：f36 支线 B0 设计件（ledger）——C-f36-1 设计定稿载体。
> **状态**：**B0 设计产出（设计-only，未落代码）→ 未闭合；GN-004 审查 T1 = 阻断（有界，已由 v2 修正）→ 审查 T2 = 阻断（有界，已由 v3 修正）→ v5 并入 D15（人类已确认）→ **D15 并入复审（非 T3）** = 警示放行 → v6 处置 W-1~W-9 → v7 处置 O-1~O-14；仍待 **审查 T3（本次交付前审查）** + 人类批准（C-f36-1）**。
> **批号**：**v7**（与 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` / `ledger/D15_canonical_lease_ports.md` 同批号；v1 = 首版设计，v2 = 第一次阻断修正，v3 = 第二次阻断修正，v4 = 人类裁定批，v5 = D15 确认并入批，v6 = D15 观察项修补批，v7 = 呈裁前观察项 O-1~O-14 文本补丁批）。
> **依据**：人类 2026-10-19 立项裁决（核像桥一样独立看护）；人类 2026-10-20 裁定 W1-β 按内核列车（`f31 F4 → f36 → f34`）推进，当前先做 f36 B0 设计（**父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`；裁定时间点 02:50 / 03:10 / 03:40**，O-12）；GN-004 审查 T1 结论（2026-10-20，阻断/有界）F1/F2/F3 + O-1~O-8；审查 T2 复审结论（2026-10-20，阻断/有界）N-1/N-2/N-3/N-10（必改）+ N-4~N-9（建议）；**D15 并入复审（非 T3）**结论（2026-10-20，**警示放行**，`ses_ea875bdc9ffecpe222IFHwZKMb`）W-1~W-9；**v7 呈裁前观察项 O-1~O-14**（O-1/O-2/O-3 为呈裁前必补）。
> **勘察证据**：`test_reports/f36/b0/readonly_survey.md`（E-01~E-47 + 运行时采样；v2 追加 §2.4 更正；v3 追加 §1.2-v3 端口解析第四套更正；**v6 追加 §1.8 W-2 残留消费方复核 E-48~E-51**）。
> **纪律**：本件不修改任何产品代码；不触 `public/**`；不构建；不重启核/桥；所有启停命令仅为方案。

---

## 〇、修订记录

### v7（2026-10-20，呈裁前观察项 O-1~O-14 文本补丁批）

> **范围**：只改 f36 目录（四锚 + 本件 + D15 ledger）+ `test_reports/f36/b0/**` + 两份 20261020 f36 变更档；**不改产品代码、不构建、不重启核/桥、不 commit**。**本件不声称闭合，也不声称呈裁通过**。
> **来源**：T3 呈裁前审查指出的 O-1~O-14；其中 **O-1（恒真判据）/ O-2（契约先行两说）/ O-3（task_id 台账）为「呈裁前必补」**；O-4/O-5/O-6/O-8 为 B2 前必补；O-7/O-9/O-10/O-11/O-12/O-13/O-14 为可并入 B2 变更档的文本级项。
> **编号说明**：本表 O-1~O-14 为**本批编号**，与 v2 修订记录中的 O-1~O-8（审查 T1 观察项）**互不指代**，勿交叉引用。

| # | 级别 | 观察项 | v7 处置 | 落点 |
|---|---|---|---|---|
| **O-1** | **呈裁前必补** | 静态 grep 判据用**字面串** `range(base, base+scan_limit)`，而源码实为 `range(base, base + scan_limit)`（带空格）⇒ **改前改后都命中 0**，判据恒真、两跑制不可捕获 | ①判据改为**正则** `range\(\s*base\s*,\s*base\s*\+\s*scan_limit`；②补 `scan_limit` / `base_fallback` / `SOURCE=scan` **三 token 零命中**断言（`Select-String` **大小写不敏感**，同时覆盖源码里的 `source=scan` 日志与 `source in {..., scan, base_fallback}` 文档串）；③红先证改为「**改前必须命中 1**（同一正则）→ 改后 0」，实测改前 `start_dev.py:357` 命中 **1** | 本 §4.6.1 / §9.4 OB-1 / §9.1 A-10（A-10e 引）；`checklist.md` A-10e / §五；`topology.md` X-6；`spec.md` §四；`tasks.md` W8 |
| **O-2** | **呈裁前必补** | 「契约先行」**两说**：D15 §2.7 硬约束 5 说「lease schema 未落不得作为跨进程契约消费」，而 B2 顺序把 W4（契约）排在 W8 之后 ⇒ 只要照做就必违反其中一说 | **写死两段式**：**W2 冻结 lease 字段集（临时契约，`leaseSchemaRev`）** → **W8 在临时契约上联调** → **W4 仅做 `public/schema/` 公共落位（s0601 + Geass + 人类）**。**W4 不前移**（不得排在 W2/W8 之前），**也不得以 W4 未落位阻断 W8 联调**（以临时契约为准并登记债务）；临时契约与正式契约不一致 ⇒ W4 审查阻断 | `ledger/D15` §2.7 硬约束 5；`tasks.md` §三 W2/W4 + §五；`topology.md` §三 W4 / §五 硬边 / §八；`spec.md` §四 项 8；本 §12.1 项 7 |
| **O-3** | **呈裁前必补** | `tasks.md` §一 台账缺两个**客观存在**的 `task_id`；且 §七 把「D15 并入复审」写成「未落盘」、把 v6 修补归因「主线程 / 本叶」 | ①§一 增两行并**逐字登记**：`ses_ea875bdc9ffecpe222IFHwZKMb`（D15 并入复审，GN-004）、`ses_ea86fd2a3ffegjRPGlgoHRqTRR`（v6 观察项修补，general）；②§七 审查行回填该 GN-004 ID、**删除「未落盘」表述**；③§七 v6 行归因改为该 `general` 子代理；④本 v7 批自身 `task_id` 由拉起方捕获回填（叶不自报 ≠ 不存在） | `tasks.md` §一 / §七；`note.md` ⑨；`test_reports/f36/b0/v7_selfcheck.md` |
| **O-4** | B2 前必补 | 破坏性用例的**协同窗口清单**不全（只列 A-12/B-02/B-03 + B-05） | 扩至 **A-15 / A-16 / A-22 / B-10 / B-12**（凡需**停 / 杀 / 占用共享核 4096** 的用例一律纳入）；另按同一规则登记 **A-17**（若以真实核执行）与 **B-05**（单杀核） | `checklist.md` §五 O-2；`tasks.md` §三 / §五；`topology.md` X-5；`spec.md` §四 纪律；本 §9.3 / §9.2.1 |
| **O-5** | B2 前必补 | 所有权谓词只写「可执行路径 + 配置根 + 环境指纹」，**不可操作**；「环境指纹不可得」时无判定规则（支点风险） | 新增 **§4.9 所有权谓词操作化**：三字段**跨进程取法**（`psutil.Process(pid).exe()` / 出生证 `kernel_birth/<pid>.json` / `psutil.Process(pid).create_time()`）+ **不可得三态判定矩阵**（决定性否决优先；正向需 F1+且第二字段正向；全不可得 ⇒ 不可判定 fail-closed） | 本 §4.9（新增）；`ledger/D15` §2.3 / §2.4；`checklist.md` §五 / A-19；`spec.md` C-f36-10；`tasks.md` W2 |
| **O-6** | B2 前必补 | 回退语义**两说**：「顺序 +1」vs「升序首个空闲」——当 4097 已被非核占用时两说给出不同结论（4098 vs 断言失败） | **统一为「升序首个空闲」**（4096→4115）；**删除「顺序 +1」另一义**；A-16 红先证由「跳号（4096→4099）」改为「**跳过首个空闲口**」 | `ledger/D15` §2.2/§2.3/§2.6/§2.7；本 §4.4 / §十 D15 / §十一；`checklist.md` C-f36-7 / A-16 / §五；`spec.md` C-f36-7；`topology.md` X-8 |
| **O-7** | 可并入（文本） | 退避两说：§八「指数退避（1s→30s 封顶）」与 D5「0/2/5/10/30」并存 | **统一 `[0,2,5,10,30]` 严格序列**（秒；前 5 次快重试按序取，不指数、不封顶重算）；删除「指数退避」表述 | 本 §八 / §4.4；`ledger/D15` §四；`checklist.md` A-20 |
| **O-8** | B2 前必补 | 仅在「lease 缺失/启动决策」时做区间归属探测；**持有有效 lease 期间不检测区间内第二核**（I4 / C-f36-10 有缺口） | ①新增**周期区间归属扫描**（每 12 个 poll ≈ 60s 一次，**单次 `netstat -ano` 快照**、不逐口循环、单轮 deadline ≤1s）作为**独立检测路径**；②有效 lease 下发现第二个「本工程核」⇒ `multi_kernel_anomaly` 红信号（**不杀、不收养、不改 lease**）；③A-19 增**可达分支 d**「有效 lease + 手工起第二核 → ≤2 周期内报 anomaly」 | 本 §4.9.4（新增）/ §4.4 / §9.1 A-19；`ledger/D15` §2.3；`checklist.md` A-19 / C-f36-10 / §五；`spec.md` C-f36-10；`tasks.md` W2 |
| **O-9** | 可并入（文本） | 字段名未定义：`lease.kernelPort`（lease 契约里只有 `actualPort`） | 统一为 **`lease.actualPort`**，删除 `lease.kernelPort` | `checklist.md` B-01；本 §9.2 B-01 |
| **O-10** | 可并入（文本） | 审查轮次命名歧义：把「D15 并入复审」记作「审查 T3」，随后又出现「审查 T3 复审」，读者易误判「T3 已过」 | ①「D15 并入复审」标为 **「D15 并入复审（非 T3）」**；②**审查 T3 = 本次交付前审查**（对 v7 全量交付，待做）；③全锚统一，并声明**不得以「T3 已过」指代 D15 并入复审** | `topology.md` §八（正本）；`checklist.md` CP-f36-1 / §五 / §七；`tasks.md` §〇/§一/§三/§五/§七/§八；`spec.md` 状态行；`note.md` ②/⑤/⑨；`ledger/D15` §2.2；本件头部 / §12 |
| **O-11** | 可并入（文本） | A-10c **双出口**：「投影 `null`」与「当前不可判定」并存，可被当成**跳过出口** | 收敛为**唯一出口**：`buildRuntimePorts().ports.kernel` 必须 `== lease.actualPort`；lease 不可用 ⇒ 必须写 **`null` + WARN**（**确定的可判定输出，不是跳过**）。「当前不可判定」**仅限器械自检失败**（观测动作未发生），且须落器械自检证据 | `checklist.md` A-10/A-10c；本 §9.1 A-10 / §4.6 |
| **O-12** | 可并入（文本） | 裁定出处缺失（仅写「人类 2026-10-20」） | 补 **父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ` + 时间 2026-10-20 02:50 / 03:10 / 03:40** | 本件头部 / §15 回执；`note.md` ⑨/裁定回执；`ledger/D15` 依据行；两份 `20261020_模块0_f36*.md` |
| **O-13** | 可并入（文本） | note 诊断草稿缺 **EC-7 判定依据**（为何 W-1/W-6 未升级为新裁决点） | note ④ 增一句：**W-1/W-6 是对 D15（已获人类确认）的细化，不改变 D15 语义** ⇒ 按 EC-7 判定为「常规进度（L1）」，不触发新的 L3 请示 | `note.md` ④ |
| **O-14** | 可并入（文本） | ①A-21 静态扫描面的**证据力**未说明（易被当成强证据）；②runbook 缺 `PYTHONPATH`；③`bridge_guardian.py` 是否可改未界定 | ①A-21 补「静态扫描 = **弱证据**（只能证明文本不含禁止形），动态 = **承重证据**」；②runbook 补 **`PYTHONPATH=D:\eureka_agent\modules`（`cwd=D:\eureka_agent`）** + `import` 前置自检（`-m 模块0_核适配层.u0_kernel_standalone` 需 `modules` 在 `PYTHONPATH`，对齐 `OpenCodeKernelManager.ts:723`；根级 `import bridge_guardian` 由 `cwd` + `_ROOT` 自插保证）；③**`bridge_guardian.py` 只读复用，不得修改**；任何语义变更走 **X-7**（共享桥面协同） | `checklist.md` A-21 / §五；本 §4.2 / §4.8 / §12.1 项 6；`tasks.md` B2；`topology.md` X-7 |

> **v7 边界**：本批只改 f36 四锚 + B0 设计件 + D15 ledger + `test_reports/f36/b0/**` + 两份变更档；**未改任何产品代码、未触 `public/**`、未构建、未重启核/桥、未 commit**。**本件不声称闭合。**

### v6（2026-10-20，D15 观察项修补批；逐条处置 W-1~W-9）

> **范围**：只改 f36 目录（四锚 + 本件 + D15 ledger）+ `test_reports/f36/b0/**` + 两份 20261020 f36 变更档（仅状态/路径/计数/出处更正）；**不改产品代码、不构建、不重启核/桥、不 commit**。**本件不声称闭合**。
> **来源**：GN-004 对 D15 并入批判 **警示放行**；W-1~W-9 需在 B2 前收口。

| # | 级别 | 观察项 | v6 处置 | 落点 |
|---|---|---|---|---|
| **W-1** | 高（B2 前必改） | guard 重启且 lease 丢失、核仍活在**回退口**（如 4097）时，旧设计只对 4096 做收养 → 跳过 4097 并在 4098 spawn 第二核 | ①D15 §2.3 改为**全候选区间 4096→4115 先逐口归属探测、再判空闲**（本工程核 → 收养含回退口；多核 → anomaly；非核 → 顺序回退；不可判定 → fail-closed）；②D15 §2.2/§2.6/§2.7、`spec.md` C-f36-8、`checklist.md` C-f36-8/§五、`topology.md` W2、`tasks.md` W2 同步；③新增 **A-22（通道 A）+ B-12（通道 B）**「guard 重启 + 核活于回退口 → 收养，核数=1」；④通道计数 A 21→**22**、B 11→**12** | D15 §2.2/§2.3/§2.6/§2.7；`spec.md` §三；`checklist.md` §一/§三/§五/§六；`tasks.md` §四；`topology.md` §一/§二/§三 |
| **W-2** | 高（B2 前必改） | 消费方残口：`portSpectrum.ts:193-214 resolveSharedKernelPort()` 读 `runtime_ports` 且**无健康校验**；`EurekaInstanceLauncher` 经它取端口（`buildRegularSpawnEnv` 已删 env，但 `getInstanceInfo`/`preview` 仍显示旧投影）；既有 cherry 测试 `portSpectrum.r8c.test.ts:32-49` 与 `OpenCodeKernelManager.u4b.test.ts:113` 仍期望 4097 | ①W8 写面/回退清单补 **`resolveSharedKernelPort()` 处置（删除或 lease 优先 + 健康/身份校验）** + **两个测试文件**；②**A-10f** 静态断言范围扩到该函数与两个测试期望；③明确 `EurekaInstanceLauncher` 为**继承显示、非第二注入点**（`INSTANCE_STATE_ENV_KEYS` 已剔 `EUREKA_KERNEL_PORT`）；④D15 §2.7 / `spec.md` §四 / `topology.md` W8/X-6 / `tasks.md` W8 / `checklist.md` §二/§三/§五 同步 | `ledger/D15` §2.7；`spec.md` §四；`topology.md` §二/§三/§四/§七；`tasks.md` §三；`checklist.md` §二/§三/§五；本 §1.5/§4.6.1/§12.1 |
| **W-3** | 中 | 旧口径（按主题 5 类、落点 6 处）：A-06「连续 5 次」/ §十 D5 行 / §十五 D5 问题 / D3 发现链「env>sidecar>runtime_ports>scan>base」/ D4 行「必须先落 W8 + D14」/ §十二 B3「A 14 + B 9」 | 全部改为 **D5 42 次 / D15 消费链 / D4 新语义（W8+D15，D14 作废）/ A 22 + B 12**；每处保留**原文作废引文**（见 §9.1 A-06、§十 D3/D4/D5、§十二、§十五） | 本 §9.1 / §十 / §十二 / §十五 |
| **W-4** | 中 | task_id 口径矛盾：`tasks.md:38` 已填 `ses_ea88e82f5ffeDfdiNbjGXjukrj`，`tasks.md:161/186` 与 `d15_merge_selfcheck.md:110` 写「待回填」 | 统一为「**主线程从 task 工具结果捕获并回填 `ses_ea88e82f5ffeDfdiNbjGXjukrj`**」；删除「叶内不自报/待回填」表述并留原文引文 | `tasks.md` §一/§六/§七；`d15_merge_selfcheck.md` §六 |
| **W-5** | 同轮建议 | 两份 20261020 f36 变更档状态/路径/计数/出处需更正 | ①`20261020_模块0_f36决策呈裁说明.md` status → **已完成**（历史呈裁已决；D2/D14 推荐已被 D15 取代）；②授权路径改为 `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`（**无 `kernel/` 子目录**）；③`20261020_模块0_f36裁定回执与D15说明.md` status → **已确认**；④「6 条新判据 C-f36-6~10」→「**5 条（C-f36-6~10）**」；⑤补人类裁定原文出处（会话/时间） | 两份 `.trae/documents/20261020_模块0_f36*.md` |
| **W-6** | 同轮建议 | 消费方 canonical 探测缺身份谓词；A-19 缺「不可判定占用者」分支 | ①D15 §2.4/§2.7：canonical 单次探测**必须附身份谓词**（healthz 200 不够；身份不可判定 ⇒ 不采用/fail-closed）；②A-19 补第三分支 **不可判定占用者 → fail-closed + `undecidable` 红信号**（并补多核 anomaly） | D15 §2.4/§2.7；`checklist.md` A-19/§五；本 §9.1 A-19 |
| **W-7** | 同轮建议 | A-21 静态扫描面未钉死 | A-21 静态扫描面 = **`test_reports/f36/**` + 相关 `.trae/specs/**` 中标注 MDLT/机械活测的段落**；未覆盖即红 | `checklist.md` A-21/§五；本 §9.1 A-21 |
| **W-8** | 同轮建议 | 窗口证据路径分散；契约名/kind 混用；锁名带固定 4096；T1/T2/T3 与宪法触发类型同名 | ①窗口证据统一 **`test_reports/f36/pre/window.md`**；②**契约名 `kernel_sidecar` + `kind:"kernel_lease"`，运行时文件 `kernel_instance.json`** 统一；③锁名 **`test_reports/kernel_shared.lock`**（去 4096）；④审查轮次统一写 **「审查 T1/T2/T3」**（GN-004 轮次，非宪法触发类型），列车写「W1-β 内核列车」 | `checklist.md` §五/§六；`topology.md` §八；D15 §2.2；本 §4.3/naming |
| **W-9** | 同轮建议 | A-20 缺快速间隔与持续告警机判 | A-20 增加：快间隔序列严格 **0/2/5/10/30s**；quiesce 后**每个 poll 持续产出 `quiesced_alert`**（不得只告警一次） | `checklist.md` A-20；本 §9.1 A-20 |

### v5（2026-10-20，D15 确认并入批；逐条处置）

> **范围**：只改 f36 目录（四锚 + 本件）+ `test_reports/f36/b0/**`；**不改产品代码、不构建、不重启核/桥**。**本件不声称闭合**。

| # | 事项 | 处置 | 落点 |
|---|---|---|---|
| **D15 并入** | 人类 2026-10-20 **确认 D15**（规范端口优先 + 租约唯一权威 + 仅非核占用时固定顺序回退 + 消费方不扫描） | ①`ledger/D15_canonical_lease_ports.md` 状态转「已确认」+ 新增 §2.7 与 W8 最终接口；②`spec.md` 新增 **C-f36-6~10** + 写面 + D4 语义 + 修订 v5；③`checklist.md` 新增 **A-10e/A-15~A-21 + B-10/B-11** 机判与红先证；④`tasks.md` W8 改 D15 实现 + 台账 + 回退；⑤`topology.md` W2 lease 写方 / W8 消费面 / X-7 / X-8；⑥`note.md` 回执与下一步 | 四锚 + D15 ledger + 本件 |
| **D2/D14 作废** | 人类原选项均不批准 | §十 D2/D14 行标「**作废，由 D15 取代（已确认）**」；联动表保留为历史引文（不再作为选择依据） | 本 §十 |
| **OB-1** | 三审观察：`start_dev` 侧缺 D15 判据 | 新增 **A-10e**（无 `range(base, base+scan_limit)`、`EUREKA_KERNEL_PORT_SOURCE` 值域 `{lease,canonical,absent}`、sidecar/canonical 均不可用 ⇒ 不注入）+ 红先证；全文 §9.4 | 本 §9.4；`checklist.md` A-10e；`spec.md` §三/§四 |
| **OB-2** | 三审观察：freshness `asOf` 源不唯一 + 边界缺 | 钉死 **`asOf` 唯一源 = guard heartbeat 文件**（`sidecar.asOf` 仅核健康参考、不参与 blind）；A-11 增 **`d==2×` 归 fresh / `d==3×` 归 stale_warn**；heartbeat 缺失 ⇒ blind | 本 §4.7/§9.4；`checklist.md` A-11/B-06/§五 |
| **OB-3** | 三审观察：D2=B 下游代价 | **改写为 D15 的回退/收养失败面与代价**（D2=B 旧路径代价已不适用）；全文 §9.4 | 本 §9.4 |

### v3（2026-10-20，二次阻断修正批；逐条处置）

> **范围**：只改 f36 目录（四锚 + 本件）+ `test_reports/f36/b0/**`；**不改产品代码、不构建、不重启核/桥**。**本件不声称闭合**。

| # | 级别 | 审查发现（审查 T2） | v3 处置 | 落点 |
|---|---|---|---|---|
| **N-1** | 必改 | `start_dev.py:307-367 resolve_live_shared_kernel_port()` 是**第四套端口解析**（env → runtime_ports+健康 → 4096..4115 扫描 → base）；`:466` shared 分支使用；`:471-472` **无条件注入** `EUREKA_KERNEL_PORT`/`EUREKA_KERNEL_BASE_URL`（SI 与 shared 都注入）。与 §4.6 发现链「层 1 = 显式 env（上游编排）」口径失真，且与 D14=B「一律读 sidecar」冲突 | ①新增 **§4.6.1「start_dev 端口解析降级为单源消费」**（自算链拆除、扫描分支删除、注入改为**单源投影**、不确定不注入）；②§4.6 层 1 改为「显式 env（**排除本机自动注入**）」；③D14=B 行补「**须断开 start_dev 自动注入**（改为 sidecar 投影）」；④W8 写面显式纳入 `start_dev.py` 该函数（`topology.md` / `spec.md` §四 / 本 §12.1）；⑤证据 `readonly_survey.md` 追加 §1.2-v3 | 本 §1.2 / §4.6 / §4.6.1 / §十 D14 / §12.1；`topology.md` W8；`spec.md` §四；`tasks.md` B2；`checklist.md` A-10 |
| **N-2** | 必改 | 核心 RED 无批次落位——B2 实现后旧路径（核为实例子进程）消失，B3 才跑 RED 已不可产出（旧路径不存在 ⇒ 无 RED，仅剩 GREEN 自说自话） | ①`tasks.md` B2 增 **B2-0 前置 RED 采集**（B2 **首步、任何写面改动前**；旧路径 + 协同窗口 + owner 前置 + 器械自检 + 证据落点 `test_reports/f36/pre/`）；②`checklist.md` 增 **CP-f36-2a**（阻断门：未落盘禁止 B2 改码）；③`note.md` ⑥ 增「核心 RED 能否在改前建立」不可判定项、⑦ 排 B2-0 于 W8 之前 | `tasks.md` §三 B2 / §五；`checklist.md` §四 / §五 / §六；`note.md` ⑥/⑦；本 §9.3 / §12 |
| **N-3** | 必改 | D2×D14 联动表只列 5/9 组合；且 prose（「保留 C 则 D2 只能选 B」＝允许 B×C）与表（B×C 判 ❌）**两说** | ①补全 **3×3 全 9 组合**（B×A / C×A / C×B / C×C）；②**统一口径 = D14=C 不可选**（与 A 直接冲突、与 B 的 sidecar 权威互斥、与 D2=C 则本支线无共享核/越界；选 C 等价于撤销 W8 与本支线）；③删除「C 则 D2 只能选 B」表述（原文保真于 §十 表右下注） | 本 §十 D2 行 / D14 行 / D2×D14 联动表 |
| **N-10** | 必改 | §4.7 freshness 三段区间重叠（`<=3×poll` 判 fresh 与 `2×~3×` 判 stale_warn 同属 2×~3×） | 改为互斥三段：`<=2×poll` = **fresh** / `2×poll < d <= 3×poll` = **stale_warn** / `>3×poll` = **blind（红）**；A-11 / B-06 期望值随之明确（含边界 `2×` 归 fresh、`3×` 归 stale_warn） | 本 §4.7 / §9.1 A-11 / §9.2 B-06；`checklist.md` A-11 / B-06 |
| **N-4** | 建议 | A-10a 只写「offset≠0 读 sidecar」，缺 D14=A 分支 | A-10a 增 **D14=A 分支**：offset≠0 且 `runtime_ports` 记 4097（实际 owner 4096）时，仍必须解析 **4096**（返回值 4097 ⇒ 红） | 本 §9.1；`checklist.md` A-10 |
| **N-5** | 建议 | A-10c 无「核未运行 / 无 owner」分支 | A-10c 补：核未运行或 `Get-NetTCPConnection` 无 owner ⇒ 该案判「**当前不可判定**」，不得报红/绿 | 本 §9.1；`checklist.md` A-10 / §五 |
| **N-6** | 建议 | B 组多开与 §4.16「单一重栈」口径未显式对齐 | §八 增「B 组多开豁免与预算」：按 **§4.15** 多开纪律；**§4.16「单一重栈」限测试装置/观测循环**，B 组多实例是**被测对象（DUT）本身**，按 §4.16 **v31 适用范围**不在限内；算式 **3×2.6GB + 核 1GB + 桥/guard ≈ 9GB**，spawn 门 avail ≥ 6144MB 与单案 ≤5min 仍适用 | 本 §八 / §9.2；`checklist.md` B 组抬头 |
| **N-7** | 建议 | P-2「恒 4097」缺前提条件 | P-2 补条件：**在共享核已在 4096 监听的前提下**，baseline 才恒 4097（4096 空闲时 baseline 取 4096，该命题不适用） | 本 §14.1 P-2 |
| **N-8** | 建议 | 批号不一致（spec = v3，其余四锚 = v2） | **全锚统一为 v3**（v1 = 首版设计 / v2 = 第一次阻断修正 / v3 = 本轮）；`spec.md` 历史条目重排并保原文保真 | 五个锚点文件头部 + 修订记录 |
| **N-9** | 建议 | §4.2「不做树杀」与 §4.4 / D10=B「受控 `/T`」措辞冲突 | 统一为「**不整树杀（no tree-kill）**」：默认精确单 PID；**仅 respawn 路径**在 2s 后口仍被占时，对**同一已核验 PID** 做受控 `/T`（D10=B）；`--stop` 不做 `/T` | 本 §4.2 / §4.4 / §4.8 / §13；`spec.md` 不涉及 |

> **v3 边界**：本批只改 f36 四锚 + B0 设计件 + `test_reports/f36/b0/**`；**未改任何产品代码、未触 `public/**`、未构建、未重启核/桥、未 commit**。**本件不声称闭合。**

### v2（2026-10-20，第一次阻断修正批；逐条处置）

| # | 级别 | 审查发现 | v2 处置 | 落点 |
|---|---|---|---|---|
| **F1** | 必改 | D4=A（baseline attach-only）在当前写面**不可实现**：baseline 走 `resolveServicePort('kernel')`（`portSpectrum.ts:232-233`），`port_spectrum.json:40` kernel `pick="free_scan"`，`pickFreePortSync` 跳过在监听口（`portSpectrum.ts:146-160,163-174`）⇒ 共享核在 4096 时 baseline 算出 **4097** 并探活失败；`KERNEL_PORT` 为模块级 const（`OpenCodeKernelManager.ts:61-62`） | ①新增 **W8「端口解析单源化」**（四锚同步）；②新增决策 **D14**（kernel 端口 pick：固定 base / sidecar 权威 / 保留 free_scan）；③**A-10 增 baseline 分支用例**（A-10b/A-10c）；④写面补 `portSpectrum.ts`；⑤D4 后果显式依赖 W8+D14 | 本 §〇 / §一 1.5 / §十 D4+D14 / §十一 / §十二 / `topology.md` W8 / `checklist.md` A-10 |
| **F2** | 必改 | D2=A（严格 4096）与 `port_spectrum.json` 声明 `free_scan` **冲突**；写面未列该文件 → 违反单一真相源 | ①D2 选项 A 附硬约束「**必须同步改 `pick` 或在该文件显式声明 kernel fixed**」；②写面补 `port_spectrum.json`；③D14 与 D2 联动（D2=A ⇒ D14=A/B；~~D14=C 则 D2 只能选 B~~〔**v3 更正：D14=C 不可选**，见 §十〕） | 本 §十 D2/D14 / §十二；`spec.md` §四；`topology.md` W8 |
| **F3** | 必改 | §十四-9 把「runtime_ports 写方」列为不可判定且预期「写 4096」——**静态可判定**：`buildRuntimePorts`（`portSpectrum.ts:490-523`，`ports.kernel` 在 `:504-511`/`:509`）+ baseline free_scan ⇒ **稳态写 4097**；§1.5/evidence §2.4「陈旧值」归因不准确（是每次启动现算现写） | ①§1.5 归因更正（现算现写，非陈旧）；②§十四-9 改 **「已判定（红）」** + 复算命令/行号；③D3 影响面补 **producer 修正**（写方不得落 free_scan 推断值）；④evidence §2.4 追加更正段（原文保真） | 本 §一 1.5 / §十 D3 / §十四-9；`test_reports/f36/b0/readonly_survey.md` §2.4 |
| **O-1** | 必改 | B-02 假绿风险：未断言被测实例是核 owner | B-02/B-03 增**双侧 parent 断言**：**RED（改前）** `kernel.ParentProcessId == A（或基线）的 electron pid`——不成立 ⇒ 该案 RED「**当前不可判定**」；**GREEN（改后）** `kernel.ParentProcessId == guard pid`——仍等于实例 pid ⇒ 不得报绿 | 本 §9.2；`checklist.md` §3.2/§五 |
| **O-2** | 必改 | A-12/B-02/B-03 的 RED 跑语义 = **杀共享核**，未纳入协同 | 三案 RED 一律纳入 `cross-branch-coordination` **协同窗口/通告**；RED 前置含「通告已发 + 窗口已取得 + 当前无他路在飞会话依赖核」 | 本 §9.3；`checklist.md` §五；`tasks.md` B3；`topology.md` X-5 |
| **O-3** | 必改 | C-f36-5 声明「会话创建」但无对应用例 | 新增 **B-09 会话创建**（提示词注入 → 核侧 session + cherry 登记 K2C=0）；C-f36-5 证据补 B-09 | 本 §9.2；`checklist.md` §一/§3.2；`tasks.md` B3 |
| **O-4** | 建议 | blind 红信号缺少 artifact 落点 | 落点明确为 `test_reports/f36/b/B-06_blind_signal.json`（含 asOf/seq/阈值/消费方判定/陈旧度）；纳入证据清单 | 本 §4.7/§9.2；`checklist.md` §3.2/§六 |
| **O-5** | 建议 | 三锚 WP↔判据映射不一致 | 统一为 **W1~W8** 与 C-f36-1~5 的一套映射（见 §十一），四锚同表同编号 | 本 §十一；`topology.md` §二/§三；`checklist.md` §一/§二；`spec.md` §三 |
| **O-6** | 必改 | `tasks.md` B0 台账 `actual agent id` 与 §六/note §⑦「当前不可判定」矛盾 | 统一为：**拉起方已从 task 工具结果回填 `ses_eaa86d68dffelZFdsAHuraSp6y`**（来源 = 主线程 task 返回）；删除「叶自述有效/不可判定」表述 | `tasks.md` §一/§六；`note.md` §⑦ |
| **O-7** | 建议 | `STARTUP.md` 未纳入写面；cherry 参考资产改动未登记授权 | ①`STARTUP.md` 纳入 W8/W3 写面（运行手册同步）；②新增「cherry 参考资产改动授权登记」：`OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json` 三文件改动须人类显式授权（§4.2）+ B2 变更档留痕 | 本 §十二；`spec.md` §四；`note.md` ⑤；`topology.md` W8 |
| **O-8** | 建议 | B 组缺少红先证 | 通道 B **每案**均须「RED 反事实断言（期望 AssertionError）+ GREEN 正向断言」两跑并落盘；不再只要求 B-02/B-03 | `checklist.md` §3.2/§五；`tasks.md` B3 |

> **v2 边界**：本批只改 f36 四锚 + B0 设计件 + `test_reports/f36/b0/**`；**未改任何产品代码、未触 `public/**`、未构建、未重启核/桥、未 commit**。**本件不声称闭合**。

---

## 一、现状事实（只读勘察结论）

### 1.1 核的归属：实例进程的子进程，而不是独立设施

| 事实 | 证据 |
|---|---|
| 核由 Cherry 主进程 `spawnKernel()` 拉起：`spawn(opencode.exe, ['serve','--port',N], {cwd, env, windowsHide})`，**无 `detached`**，stdout/stderr 为 pipe | `OpenCodeKernelManager.ts:657-713`（E-01） |
| 核 pid 只登记在实例进程内（`spawnedProc` / `spawnedPids`），无跨进程 sidecar | `OpenCodeKernelManager.ts:686-692`（E-02） |
| **基线实例（offset=0）始终拥有共享核**：健康即返回，否则直接 spawn | `OpenCodeKernelManager.ts:504-514`（E-03） |
| **任一 offset 实例都可能是核的父进程**：口空闲时 `spawnKernel()` 首起共享核 | `OpenCodeKernelManager.ts:522-540`（E-04） |
| `isSharedOffsetInstance()` 只覆盖 offset≠0，**基线不在 shared 语义内** | `OpenCodeKernelManager.ts:542-545`（E-05） |
| 基线 config 变更走 `killExisting() + spawnKernel()`；shared offset 才走 F4 reload | `OpenCodeKernelManager.ts:559-572`（E-06） |
| `killExisting()` 对自己 spawn 的核 `taskkill /F /T /PID`，并按核口扫杀 | `OpenCodeKernelManager.ts:612-653`（E-08） |
| 核就绪是**按需**（每次 Eureka 调用前 `ensureReady`），不是主动看护 | `EurekaAgentService.ts:1124-1128`（E-09） |

> 本工程**无独立 `KernelManager` 类**；唯一管理器 = `OpenCodeKernelManager` 单例（`OpenCodeKernelManager.ts:866`），调用面 = IPC `Kernel_EnsureReady`（`ipc.ts:700`）+ `EurekaAgentService`（`EurekaAgentService.ts:1127`）（E-10/E-10b）。

### 1.2 start_dev 已经不托管核，但也不看护核

| 事实 | 证据 |
|---|---|
| 本脚本**永不清场核口 4096**；`--scope=all` 也**不按名杀 opencode.exe** | `start_dev.py:14-17`（E-11） |
| 清场清单只含本实例 vite/cdp/api（+非 attach 桥），核口仅探测 | `start_dev.py:619-625`（E-12） |
| 启动末尾只做一次 `/api/health` 探测；不健康时提示人类点 GUI | `start_dev.py:735-738`（E-13） |
| 共享核口解析：env → `runtime_ports.json` 的 `ports.kernel` → 4096..4115 扫描 → base 兜底。**v3（N-1）：这是与 TS `portSpectrum` / bridge resolver 并列的「第四套」解析，`:471-472` 还把结果无条件注入 env（SI 与 shared 都注入）** | `start_dev.py:307-367`（E-14；v3 更正见 §4.6.1） |
| offset 非 SI 实例注入 **per-instance** `EUREKA_KERNEL_CONFIG_PATH=<instance>/opencode.json` | `start_dev.py:479-502`（E-15） |
| shared 模式不注入 XDG 四根（核读全局 config/data） | `start_dev.py:515-540`（E-16） |

### 1.3 桥已有独立看护，核没有

| 事实 | 证据 |
|---|---|
| 桥独立 launcher `u0_bridge_standalone.py`：脱离任一 start_dev 树；env 消毒；guard pidfile；`--status/--stop`；精确单 PID | `u0_bridge_standalone.py:1-48, 74-95, 341-417`（E-23~E-25） |
| 复用 `SharedBridgeSupervisor`：healthz 探活 + 跨进程文件锁 + healthz 二次确认重起 + 陈旧 sidecar 清理 | `bridge_guardian.py:442-497, 500-510, 672-747`（E-26~E-28） |
| 连续 `miss_threshold`（默认 3）次 healthz 失败才判死；输锁指数退避（**桥既有行为，仅作参照**；核 guard 的 respawn 退避按 D5/O-7 = 严格序列 `[0,2,5,10,30]`，不沿用桥的指数语义） | `bridge_guardian.py:387-398, 815-851`（E-29~E-30） |
| 现网证据：guard pid=8452 → 桥 pid=1312；sidecar ready=true；healthz `kernelChannel=up` | `bridge_standalone_guard.json` + `bridge_instance.json`（E-31、§二） |
| **核没有等价层**：没有 guard pidfile、没有 kernel sidecar、没有 healthz 主动看护 | 勘察全局（无 `kernel_standalone` / `kernel_guardian` 件） |

### 1.4 终止语义：哪些路径会连带杀核

| 路径 | 是否连带核 | 证据 |
|---|---|---|
| 基线重启：`taskkill /PID <vite-owner> /T /F` | **是**（核在树内） | `STARTUP.md:107-108, 110-124`（E-32/E-33） |
| 杀某 offset 实例 electron 主进程（单 PID，不带 /T） | **是**（CG-C3 实测 1.5s 内核/桥均死） | `cg_c3/00_incident_sharedface_cascade.md:9-18`（E-34） |
| `/T` 从实例 root 整树杀 | **是**（核/桥均为树后代） | 同上 `:14-16`（E-34） |
| start_dev 清场 | **否**（核口不在清单） | `start_dev.py:619-625`（E-12） |
| `--scope=all` 按名杀 node/electron | 不直接杀 opencode；但会误伤他路实例 | `start_dev.py:117-124`（E-38） |
| Electron 正常退出（父进程消失） | **不一定**：现网采样显示核 10012 的父 8892 已不存在而核仍存活 | §二 2.2（运行时事实） |
| 桥（对照） | 会被 start_dev 清理，但 28s 内由任一 attach 实例守护 respawn | CG-C3 `:29-31`（E-36） |

### 1.5 运行时权威「现算现写」即错（不是陈旧；设计必须先修解析单源）

> **v2 归因更正**（GN-004 F3）：v1 称 `kernel=4097` 为「陈旧值/漂移」**不准确**。该值是**每个实例启动时现算现写**的结果——只要启动瞬间共享核已在 4096 监听，算出来的就是 4097。原文保真（v1 措辞）：「`test_reports/runtime_ports.json` 记录 `kernel=4097`…运行时权威已漂移」。

- `test_reports/runtime_ports.json` 记录 `kernel=4097`（2026-10-19T13:59:26Z），实际核监听 **4096**（E-21、§二 2.4）。
- **静态可判定的产生链（不是采样偶发）**：
  1. `port_spectrum.json:40` `services.kernel` = `{base:4096, pick:"free_scan", scan_limit:20}`；
  2. `resolveServicePort('kernel')`（`portSpectrum.ts:163-174`）→ `pick==='free_scan'` → `pickFreePortSync`（`:146-160`）**跳过在监听口**（`:150,152-155`）；
  3. `resolveInstanceKernelPort()`（`:231-234`）**只对 `offset!==0` 特判**（`:232` 走 `resolveSharedKernelPort`）；**baseline（offset=0）落到 `resolveServicePort('kernel')`**（`:233`）；
  4. `buildRuntimePorts()` 的 `ports.kernel` 直接调用 `resolveInstanceKernelPort()`（`:504-511`，`kernel` 在 `:509`）；
  5. Cherry 主进程启动写 `runtime_ports.json`（`index.ts:173`）。
  ⇒ **核在 4096 监听时启动的 baseline 实例，必然写 `kernel=4097`**（4096 被跳过）。**该写方在生产链路上恒错，属红。**
- **对 baseline attach-only 的直接影响（F1 阻断点）**：`KERNEL_PORT` 是模块级 const（`OpenCodeKernelManager.ts:61-62`，`resolveManagedKernelPort()` → `resolveInstanceKernelPort()`）。baseline 因此得到 `4097`，`ensureReady` 探活 4097 必然失败 ⇒ **D4=A 在当前写面不可实现**；且 attachment 失败后按旧路径还会 spawn，形成「算错口 → 探活失败 → 起第二核/fail-loud」。
- **offset 路径的既有风险**：shared offset 的 `resolveInstanceKernelPort()` 直接返回 `resolveSharedKernelPort()`（`:232`），后者只读 `runtime_ports.json`、**不做健康探测**（`:193-214`）；`start_dev` 注入的 health-resolved `EUREKA_KERNEL_PORT=4096` 在该路径被忽略。⇒ 错误 4097 可被 offset 实例当作核口。**W-2（v6）**：该函数与两个既有测试（`portSpectrum.r8c.test.ts` / `OpenCodeKernelManager.u4b.test.ts`）已纳入 W8 写面；`EurekaInstanceLauncher` 经它显示 `getInstanceInfo`/`preview` 属继承（`buildRegularSpawnEnv` 已剔 `EUREKA_KERNEL_PORT`），非第二注入点。
- **复算命令**（静态，无需运行期）：
  ```powershell
  Select-String -Path "d:\eureka_agent\cherry-studio-v1.9\src\main\apiServer\port_spectrum.json" -Pattern '"kernel"'
  # 期望：base 4096 / pick "free_scan"
  Select-String -Path "d:\eureka_agent\cherry-studio-v1.9\src\main\apiServer\portSpectrum.ts" -Pattern 'pickFreePortSync|resolveInstanceKernelPort|ports.kernel|kernel:'
  Select-String -Path "d:\eureka_agent\cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts" -Pattern 'const KERNEL_PORT'
  ```
- **结论**：这不是「sidecar 引入后的权威顺序」问题，而是**端口解析必须单源化**（W8 + D15）。D2（严格 4096）/D3（租约权威）/D4（baseline attach-only）都**以 W8（D15 口径）落地为前提**。

### 1.6 配置路径仍分叉（与 f31 F4 的接口缺口）

- offset 实例写 `<instance>/opencode.json`（`start_dev.py:502`），共享核读全局 `~/.config/opencode/opencode.json`（E-43）。
- F4 的 `POST /config/reload` 只重读**核进程自己的** config 路径（`config.ts:641-647` + handlers），**不能**把 per-instance 文件变成核的读取源。
- 因此 f36 必须钉死「共享实例写同一份 shared config」；否则 F4 reload 仍可能 reload 到旧内容。

---

## 二、根因链

```text
[1] 核被 Cherry 主进程 spawn 为子进程（无 detached，stdio=pipe）
        │
        ├─[2a] 基线实例始终拥有核（ensureRunning → spawnKernel）
        └─[2b] offset 实例在口空闲时也可能首起核（ensureSharedKernelRunning → spawnKernel）
                │
                ▼
[3] 实例树终止（taskkill /T、启动器清场、electron 退出联动/job/pipe）
        把核当作树后代一并终止
                │
                ▼
[4] 核没有独立看护（无 guard/sidecar/healthz watch），只能等下一次
        ensureReady 按需拉起；期间全部 attach 支线的核面不可用
                │
                ▼
[5] 共享面架构耦合成立：停 A 实例 → 杀共享核 → 影响所有支线
        （f24 CG-C3 实证：核死 14min 才被 ensureReady 恢复）
```

**结论**：问题不在「start_dev 清场核口」（这一层已防住），而在**核的进程归属 + 缺少独立看护**。桥已经用「独立 launcher + supervisor + sidecar + guard pidfile」解决了同类问题（E-23~E-31），核需要同构层。

**次级根因（v2 补，F1/F3）**：**端口解析非单源**——kernel 口在 `port_spectrum.json` 声明为 `free_scan`，baseline 因此按「跳过在监听口」现算出 4097（§1.5），而 `runtime_ports.json` 的写方又把这个现算值落盘。后果不是「记录不准」这么轻，而是 **baseline attach-only 直接不可实现**（`KERNEL_PORT` 模块级 const 取 4097 → 探活失败）。⇒ 修复链上必须先落 **W8（端口解析单源，D15 口径）**，否则 W3 的 attach-only 是空中楼阁。（**v6/W-3 原文作废保真**：旧表述「必须先落 **W8（端口解析单源）+ D14**」作废；D14 已由 D15 取代。）

**对照事实（防止过度归因）**：现网核 10012 的父进程已消失而核仍存活，说明「父进程正常退出」并不必然杀核；CG-C3 的 1.5s 死亡更可能来自 job object / stdio 断管 / 树杀。**本设计不依赖对该机制的精确判定**——独立 guard 让核根本不在实例树内，三种机制同时失效。

---

## 三、目标不变量

| # | 不变量 | 判据 |
|---|---|---|
| I1 | 共享核/桥独立看护，**不随任一实例树生灭** | 停任一实例（含基线）后，核/桥 owner PID 不变；红先证改前必死 |
| I2 | 实例 offset 隔离承诺成立 | 停实例只释放本实例 vite/cdp/api（+SI 桥）；共享面不动 |
| I3 | 资源护栏与容量单点沿用 | §4.16 spawn 门、§4.15 共享面协同；guard 单进程轻量 |
| I4 | 单一核、单一 guard、无脑裂 | guard pidfile + 跨进程锁；**全区间归属探测**（含回退口收养）；口被非核占用按 D15 顺序回退；不可判定进程 fail-closed，不劫持 |
| I5 | 可观测、可复算 | kernel sidecar + guard pidfile + guard events + freshness（asOf/seq） |
| I6 | 启动链兼容 | GUI `ensureReady` / `start_dev` 健康探测 / U0 桥 `kernelBaseUrl` 行为不退化 |
| I7 | 配置语义不退化 | F4 reload 仍生效；共享实例写同一份 shared config |
| I8 | 失败可降级、不静默 | guard 缺席/失明、核缺席、口被占均有显式信号与人工路径 |

---

## 四、独立看护架构

### 4.1 组件图

```text
                 ┌──────────────────────────────────────────┐
                 │  u0_kernel_standalone.py（独立 guard）    │
                 │  - 单实例 pidfile + 跨进程文件锁           │
                 │  - healthz watch / respawn / backoff      │
                 │  - env 消毒 + 无窗 spawn                  │
                 │  - 原子写 kernel sidecar + events         │
                 └───────────────┬──────────────────────────┘
                                 │ spawn（独立于任何 dev 实例树）
                                 ▼
                 ┌──────────────────────────────────────────┐
                 │  opencode serve --port 4096（共享核）      │
                 │  - 读写共享 config / 共享 DB / 共享 state  │
                 └───────────────┬──────────────────────────┘
                                 │ HTTP
        ┌────────────────────────┼─────────────────────────────┐
        ▼                        ▼                             ▼
  Cherry 主进程（每实例）     U0 桥（共享 8770）            start_dev（每实例）
  ensureReady = attach-only   kernelBaseUrl 来自 env/sidecar   只探测/提示
  config 写入 + /config/reload
```

### 4.2 组件职责

| 组件 | 职责 | 不做什么 |
|---|---|---|
| `u0_kernel_standalone.py`（新） | guard：**lease 唯一写方**；**全候选区间 4096→4115 归属探测/收养（含回退口）** + 所有权谓词（§4.9 操作化）+ **升序首个空闲回退（O-6）** + 陈旧租约回收 + **有效 lease 下周期二核检测（O-8）** + 42 次有界；写 lease/guard heartbeat/**出生证**/events；`--status/--stop/--restart` | 不写业务配置；不 reload 配置；不杀实例；**不整树杀**（no tree-kill；唯一例外见 §4.4 / D10=B：respawn 路径对**同一已核验 PID** 的受控 `/T`） |
| `kernel_guardian.py`（新，或并入 standalone 内部） | 复用 `CrossProcessLock` / `emit_event` / health/port probe；单实例互斥、miss 阈值、退避、quiesce；**回退/收养决策** + **所有权谓词（§4.9 操作化）** + **周期区间二核检测（§4.9.2）** | 不复用 `SharedBridgeSupervisor` 的桥语义（避免桥行为变化） |
| `bridge_guardian.py`（根级，**只读复用**） | 复用 `CrossProcessLock` / `emit_event` / `make_spawn_fn` / health probe（与 `u0_bridge_standalone.py:358-360` 同源 `sys.path` 兜底） | **不得修改该文件**（O-14）；任何语义变更 ⇒ 走 **X-7**（共享桥面协同）+ 独立变更档 |
| `OpenCodeKernelManager`（改） | 所有非 SI 实例 **attach-only**：**动态 lease 解析**；健康即复用；config 变更 → `POST /config/reload`；核缺失 → fail-loud 指引 | 不再 spawn/kill 共享核；不再按核口扫杀；**不再用模块级 `KERNEL_PORT` const** |
| `start_dev.py`（改） | **D15 单源消费**：lease → canonical 一次 → absent（不注入）；启动前探测 guard/lease；shared 不注入 per-instance kernel config | 不启动/不停止共享核；**不扫描端口段**；不把核加入清场清单 |
| U0 桥（**D15 消费方**） | kernel channel 改为 **lease 优先**（健康校验后）；lease 缺失 → canonical 单次探测；不扫描 | 不负责核的拉起；**不得反向覆盖 lease** |
| SI 模式（不改语义） | 仍独占核（base+offset），保留现有 spawn/kill/reload 路径 | 不接入共享 guard（见 D12） |

### 4.3 数据面（运行时契约）

> 命名与位置对齐桥的既有范式（`bridge_instance.json` / `bridge_standalone_guard.json`），但**是否正式落 `public/schema/` 见 D9**。

**kernel lease（sidecar）**：`modules/模块0_核适配层/data/logs/kernel_instance.json`（原子写：`.tmp` → `os.replace`；**唯一写方 = guard**；**契约名 = `kernel_sidecar`**，`kind:"kernel_lease"`）

```jsonc
{
  "schemaVersion": "1.0.0",
  "leaseSchemaRev": "1.0.0",          // O-2：W2 冻结的临时契约版本；字段集变更须递增 + 回归
  "kind": "kernel_lease",
  "leaseId": "<uuid>",
  "state": "ready",                  // starting | ready | degraded | quiesced | stopped
  "pid": 10012,
  "kernelHost": "127.0.0.1",
  "actualPort": 4096,
  "canonicalPort": 4096,
  "kernelBaseUrl": "http://127.0.0.1:4096",
  "configPath": "C:\\Users\\<user>\\.config\\opencode\\opencode.json",
  "configHash": "<sha256>",
  "guardPid": 8452,
  "startedAt": "2026-10-20T...+08:00",
  "boundAtMs": 0,
  "adopted": false,
  "fallback": { "used": false, "reason": null },   // reason: canonical_occupied_by_non_kernel
  "generation": 3,
  "guardSeq": 120,
  "asOf": "2026-10-20T...+08:00"                    // 仅核健康参考；blind 判定用 guard heartbeat
}
```

**guard pidfile / heartbeat**：`test_reports/kernel_standalone_guard.json`

```jsonc
{
  "schemaVersion": "1.0.0",
  "kind": "kernel_standalone_guard",
  "pid": 8452,
  "leaseId": "<uuid>",
  "actualPort": 4096,
  "canonicalPort": 4096,
  "sidecarPath": "D:\\eureka_agent\\modules\\模块0_核适配层\\data\\logs\\kernel_instance.json",
  "startedAtMs": 0,
  "heartbeatAtMs": 0,                // OB-2：blind 判定唯一 asOf 源
  "seq": 120,
  "retry": { "fastUsed": 0, "slowUsed": 0, "total": 0, "quiesced": false }
}
```

**锁**：`test_reports/kernel_shared.lock`（复用 `CrossProcessLock`，进程崩溃自动释放；**v6/W-8：不再带固定 4096**）。

**命名统一（v6/W-8）**：契约名 = **`kernel_sidecar`**（schema `public/schema/kernel/kernel_sidecar.schema.json`）；运行时实例文件 = **`kernel_instance.json`**（`kind:"kernel_lease"`）；文档中的「sidecar」一律指该实例文件。审查轮次写作 **「审查 T1/审查 T2/审查 T3」**（GN-004 轮次，**不是**宪法触发类型 T1/T2/T3）；列车写作 **「W1-β 内核列车」**。

**事件**：`test_reports/kernel_standalone_events.log`（append JSON line）：`spawn` / `spawn_ok` / `probe_miss` / `respawn` / `respawn_fail` / `quiesce` / `stopping` / `sidecar_ok` / `sidecar_mismatch` / `fail_loud`。

### 4.4 生命周期状态机

```text
[not running]
   │  u0_kernel_standalone（无 guard pidfile / 无活 guard）
   ▼
[starting] ── 取跨进程锁 → 读 lease（有效 → attach）
   │            └─ lease 缺失/陈旧 → **全候选区间 4096→4115 归属探测（先判归属、再判空闲）**
   │                                   ├─ 本工程核（含回退口 4097）→ 收养（adopt）+ 写 lease（W-1）
   │                                   ├─ 本工程核但 healthz 失败 → **连续 3 次确认**（同一 port/pid）→ reclaim；未满 3 次 → fail_loud（不劫持/不 spawn 第二核；2026-10-21 C-3-C）
   │                                   ├─ 多个本工程核 → multi_kernel_anomaly（不收养/不 spawn）
   │                                   ├─ 无本工程核 + canonical 空闲 → spawn 绑 4096（fallback.used=false）
   │                                   ├─ 无本工程核 + 非核占用 canonical → 顺序 4097..4115 首个空闲 → spawn（fallback.used=true）
   │                                   ├─ 无法判定 → fail-closed（不 spawn）+ undecidable 红信号
   │                                   └─ 全区间无空闲 → fail_loud / quiesce（不越界）
   ▼
[running] ── 每 poll（默认 5s）GET /api/health（timeout 5s）
   │            ├─ 健康 → seq++ / lease.asOf + guard heartbeat 刷新 / 连续 miss 清零
   │            └─ 连续 miss ≥ threshold（默认 3）→ 取锁 → 二次确认 → respawn
   ▼
[degraded/quiesced] ── 有界重试耗尽（**D5：前 5 快 + 后 37 慢 = 42**）→ 停手 + ERROR 事件 + 持续告警
   │  （`quiesced=true`；不退出；人工 --restart 或连续健康 10min 重置后恢复）
   ▼
[stopped] ── 仅 --stop / Ctrl+C / 进程终止；退出不杀实例
```

**关键语义**：

- **D15 地址模型**：canonical 4096 首选；**lease 唯一权威**；仅「canonical 被非核进程占用」时由 guardian 按 **4096→4115 升序取首个空闲口**回退（**唯一回退语义，O-6**；已删除「顺序 +1」的另一义——4097 已占则取 4098 合法）；消费方永不扫描。
- **attach/收养不劫持**：lease 有效 → attach；**全区间归属探测**发现本工程核但无 lease（含活于回退口）→ 收养并写 lease（`adopted=true`，对齐桥 `_adopt_correct_sidecar`），不 spawn 第二核；**不可判定进程 ⇒ fail-closed**；**多个本工程核 ⇒ anomaly，不猜**。
- **陈旧租约回收**：lease 的 pid 死 / healthz 失败 → 清理 lease 并重建；`leaseId` 必变；不产生第二核。
- **不整树杀（no tree-kill）**：统一措辞（N-9）。重起时只杀 lease 记录的 pid（精确单 PID）；**仅 respawn 路径**若 2s 内口仍被占，才在**同一已核验 pid** 上做受控 `/T`（D10=B）；**禁止**对实例树/进程树根做 `/T`，禁止按名匹配。`--stop` 不走 `/T`（见 §4.8）。
- **不因实例退出而停**：guard 常驻，只有显式 `--stop` 才停。
- **不 reload 配置**：配置写入是实例的职责；guard 只保证进程活着。
- **D5 有界重试**：前 5 次快重试按**严格序列 `[0,2,5,10,30]` 秒**（不指数、不封顶重算）→ 后 37 次每 5min → 共 **42**；耗尽 quiesce + 持续告警；核连续健康 **10min** 计数归零。
- **有效 lease 下仍检测区间第二核（O-8）**：每 12 个 poll（≈60s）做一次**周期区间归属扫描**，见 §4.9.2；发现第二个本工程核 ⇒ `multi_kernel_anomaly` 红信号，**不杀、不收养、不改 lease**。

### 4.5 spawn env 契约（guard 侧）

从当前进程 env 出发，**剔除实例偏移族**（复用桥清单 E-24），再强制：

| 键 | 值 | 理由 |
|---|---|---|
| `EUREKA_KERNEL_PORT` | **lease.actualPort**（D15；canonical 4096 仅首选，非硬固定） | 共享核口由 **lease** 唯一权威；SI 不走本 guard。**无 lease 且 canonical 不可用 ⇒ 不注入** |
| `EUREKA_KERNEL_CONFIG_PATH` | shared config 绝对路径（D8） | 保证核读到的就是实例写的 |
| `XDG_CONFIG_HOME` / `XDG_DATA_HOME` / `XDG_CACHE_HOME` / `XDG_STATE_HOME` | **不设置**（继承共享全局根） | 共享核数据面保持现状；SI 才隔离 |
| `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS` | `true` | 现状由 manager 注入（`OpenCodeKernelManager.ts:679-684`），guard 必须承接 |
| `NO_PROXY` / 代理变量 | `NO_PROXY=*`，删除 HTTP(S)_PROXY/ALL_PROXY | 现状由 manager 注入（L668-677），guard 必须承接 |
| `PYTHONPATH` / 实例 tag / bridge 相关 | 剔除或置空 | 防把实例上下文带进共享核 |
| stdio | 重定向到 `test_reports/kernel_stdout.log` / `kernel_stderr.log` | **不得 pipe 到实例**（防父进程死亡/断管连带）；同时满足无窗 |

**spawn 旗标**：`windowsHide: true` + detached/new process group；`cwd = D:\eureka_agent`；不创建控制台窗口（对齐 `start_dev` 的 `CREATE_NO_WINDOW` 纪律）。

**plugin 预置**：把 `OpenCodeKernelManager.preseedKernelPluginDeps()`（L763-821）的逻辑下沉到 guard（Python）：检查 `<XDG_CONFIG_HOME>/opencode/node_modules/@opencode-ai/plugin`，缺失则从仓内 vendored 复制并写 package.json/lock；失败 fail-loud。否则 guard 先于任何 Cherry 实例启动时，核可能因 plugin 安装失败。

### 4.6 发现链与权威顺序

新增 sidecar 后，共享核地址解析统一为：

```text
D15（已确认，v6）——消费方唯一链：
1. kernel lease（kernel_instance.json：state=ready ∧ pid 活 ∧ healthz 200）→ lease.actualPort
2. lease 缺失/失效 → 探测 canonical 4096（仅此一次；**必须附身份谓词**：healthz 200 ∧ 本工程核指纹）
3. 仍失败 / 身份不可判定 → 显式错误 / absent（**不扫描、不猜、不读 runtime_ports 旧值**）

禁用（D15）：4096..base+scan_limit 扫描；runtime_ports 反向覆盖；任何「每实例现算」。
```

**约束**：lease 必须 `healthz 200` 且 `lease.pid` == 端口 owner 才可用；否则视为 stale（不静默采用，进入 canonical 单次探测）。**旧链层 2/3/4/5（sidecar > runtime_ports > scan > base）为 v4 前历史口径，D15 起不再适用**（原文保真：「2. kernel sidecar（ready=true 且 pid 活、healthz 200）/ 3. dev-default runtime_ports.json 的 ports.kernel（legacy 运行时权威）/ 4. 4096..base+scan_limit 健康扫描 / 5. base 4096 兜底 + 显式 WARN」）。

> **层 1 口径更正（v3，N-1）**：原表述「层 1 = 显式 env（上游编排）」与实际不符——`start_dev.py:471-472` 对**每个实例无条件注入** `EUREKA_KERNEL_PORT`/`EUREKA_KERNEL_BASE_URL`，其值来自本机第四套解析（`resolve_live_shared_kernel_port()`，`:307-367`）。该注入**不是上游编排**，若被当作层 1 就会压过 sidecar（D14=B 直接失效）。⇒ 层 1 仅指**上游显式 env**；本机自动注入一律降级为「单源投影」（§4.6.1）。原文保真：「1. EUREKA_KERNEL_PORT / EUREKA_KERNEL_BASE_URL（显式 env，上游编排）」。

**单源前提（v2，F1/F2；v5 改 D15）**：本解析链只有在 **W2 lease 写方 + W8（D15 消费面）** 落地后才有意义——`resolveInstanceKernelPort()` 必须**对 baseline 与 offset 走同一入口**（当前 `:232-233` 只特判 offset≠0），且 `port_spectrum.json` 必须声明 **canonical-first + fallback policy**（不是 free_scan）；否则 baseline 仍按 free_scan 算 4097（§1.5）。

**写方（v2 补 producer 修正，F3/D3）**：

- guard 是 kernel sidecar 的**唯一写方**（原子写）；实例只读。
- `runtime_ports.json` 仍由实例写，但**写方必须修正**：`buildRuntimePorts()`（`portSpectrum.ts:490-523`，`ports.kernel` 在 `:504-511`/`:509`）**不得**落 `free_scan` 推断值。W8/D15 之后应写 **lease 投影**（`source:"lease"`，值 = `lease.actualPort`）；**lease 不可用 ⇒ 写 `null` + WARN，不得伪造**（对齐 bridge 字段的 `null` 语义）。**`null` 是确定的可判定输出，不是「跳过」出口（O-11）**——A-10c 只认两种可判结果（`== lease.actualPort` 或 `null`+WARN）；「当前不可判定」只保留给**器械自检失败**（观测动作未发生），不得用作跳过。
- 不再把 `runtime_ports.json` 作为共享核的**任何权威**；它是 **lease 的只读投影**（消费方不读它寻址；C-f36-9 验证投影错误不传导）。
- **写方 ↔ 权威的因果**：只要写方还按 free_scan 写，读方无论多权威都会收到错误值（§1.5 的 4097 即此）；故 **W2（lease 写方）→ W8（消费面）→ W4（lease 权威/契约）** 为硬边。

### 4.6.1 start_dev 端口解析降级为「单源消费」（v3，N-1）

**现状事实**（`start_dev.py`，只读）：

| 位置 | 事实 |
|---|---|
| `:307-367 resolve_live_shared_kernel_port()` | 自算四层：`EUREKA_KERNEL_PORT`(env) → `runtime_ports.json` + healthz → `4096..base+scan_limit` 扫描 → base 兜底；返回 `(port, source)`，`source ∈ {env, runtime_ports, scan, base_fallback}` |
| `:466` | shared 分支调用该函数取 `ports['kernel']` |
| `:471-472` | **无条件**写 `EUREKA_KERNEL_PORT` / `EUREKA_KERNEL_BASE_URL`（SI 与 shared 都写；SI 的值为 `base+offset` 投影，不走本函数） |

**问题**：该函数是继 `portSpectrum.resolveInstanceKernelPort()`（读方）、`resolveSharedKernelPort()`（shared offset 读方）、`bridge` resolver 之后的**第四套**口径；其 `scan` 分支与 `runtime_ports` 分支都能覆盖 sidecar，等于在本机再造一个「谁先命中谁算」的真相源。D14=B（sidecar 权威）在此写面下**不可能成立**。

**处置（W8 写面；D15 定稿，非可选）**：**降级为单源消费**——不再自算、不扫描、不猜口；只把 **lease** 的值投影到 env：

| D15 | `resolve_live_shared_kernel_port()` 行为（改造后） | `:471-472` 注入 |
|---|---|---|
| **lease 有效** | 解析值 = lease.actualPort（要求 `state=ready`、`lease.pid` == 端口 owner、healthz 200） | 注入 lease.actualPort；`EUREKA_KERNEL_PORT_SOURCE=lease` |
| **lease 缺失/失效，canonical 活** | 探测 canonical 4096（仅一次） | 注入 4096；`EUREKA_KERNEL_PORT_SOURCE=canonical` |
| **两者皆不可用** | 不解析、不猜 | **不注入** `EUREKA_KERNEL_PORT` / `EUREKA_KERNEL_BASE_URL`；`EUREKA_KERNEL_PORT_SOURCE=absent` |

**硬约束**：

1. **删除** `4096..base+scan_limit` 扫描分支（第二真相源；D15 下不存在「消费方回退」）。**静态判据（O-1，v7 改正则）**：`start_dev.py` 中正则 **`range\(\s*base\s*,\s*base\s*\+\s*scan_limit`** 命中数 = **0**（改前实测命中 **1**，见 §9.4 红先证）。
2. **删除**以本机 `runtime_ports.json` 反向覆盖 lease 的分支（投影不反哺权威）。
3. **不得**在 `start_dev` 内出现任何「新算出来的口」写进 env：env 只能是 lease 的**投影**；解析不确定 ⇒ 不注入（由消费方 fail-loud / 等 guard）。
4. `EUREKA_KERNEL_PORT_SOURCE` 保留为观测面（值域 = **`lease` / `canonical` / `absent`**），**不得**再出现 `scan` / `base_fallback` / `runtime_ports`（OB-1 / A-10e 钉死）。**三 token 零命中断言（O-1）**：`scan_limit` / `base_fallback` / `SOURCE=scan` 在 `start_dev.py` 中命中数均为 **0**（`Select-String` **大小写不敏感**，以覆盖 `source=scan` 日志与文档串）。
5. **SI 分支不变**：SI 核口仍为 `base+offset` 的谱投影（走 `_rp.base('kernel')`），不经本函数、不接共享 guard（D12=A）。
6. 写面归属：`start_dev.py` 属本工程自建工具链（**非 §4.2 参考资产**），无 cherry 参考资产授权门槛；但变更仍须按 rules-6 写变更档，且**必须与 W8 同批**（否则端口会短暂双源）。
7. **判据非恒真（O-1 红先证）**：上述静态判据在**改前**必须命中 **1**（`start_dev.py:357` 的 `for cand in range(base, base + scan_limit):`），改后 **0**；只做「改后 0」的比对不算两跑制（改前改后都 0 = 恒真判据，不可采纳）。

### 4.6.2 残留消费方 `resolveSharedKernelPort()` 处置（v6/W-2）

**事实（只读复核）**：

| 位置 | 事实 |
|---|---|
| `portSpectrum.ts:193-214 resolveSharedKernelPort()` | 只读 `test_reports/runtime_ports.json` 的 `ports.kernel`，**无健康校验、无身份校验**；缺失/损坏 → `base(4096)` 兜底 |
| `portSpectrum.ts:231-234 resolveInstanceKernelPort()` | `offset≠0` 且非 SI → 直接返回 `resolveSharedKernelPort()`（W8 后必须改为 lease 优先，baseline 与 offset 同入口） |
| `EurekaInstanceLauncher.ts:667-668, 694, 711` | `getInstanceInfo()` / `previewSpawn()` 经 `deps.sharedKernelPort()` → `resolveSharedKernelPort()` 显示端口；`buildRegularSpawnEnv()` 已在 `INSTANCE_STATE_ENV_KEYS` 剔除 `EUREKA_KERNEL_PORT`（`:389`）——**launcher 是继承显示，不是第二注入点** |
| `portSpectrum.r8c.test.ts:32-49` | 仍断言 `resolveSharedKernelPort(runtime_ports=4097) === 4097`；`OpenCodeKernelManager.u4b.test.ts:113` 同样期望 4097 |

**处置（W8，非可选）**：`resolveSharedKernelPort()` **删除或改为 lease 优先 + 健康/身份校验**；不得继续「无健康校验直读 runtime_ports」。两个既有测试文件的 4097 期望随 D15 作废并更新（残留旧期望 = A-10f 红）。`EurekaInstanceLauncher` 无需独立写面动作，W8 修函数后自动继承；在 W8 前其显示值**仅供预览，不得作为寻址依据**。

### 4.7 呼吸/新鲜度（freshness）

- guard 每个 poll 周期更新 `guardSeq` 与 `asOf`（guard pidfile + sidecar）。
- **`asOf` 唯一源（OB-2，v5）**：blind 判定只取 **guard heartbeat 文件**（`test_reports/kernel_standalone_guard.json` 的心跳字段）；`sidecar.asOf` 仅作**核健康参考**，不参与 blind 判定；heartbeat 缺失/不可读 ⇒ **blind**（fail-closed）。
- 消费方（Cherry 主进程 / start_dev / 诊断脚本）判定（**v3 互斥三段，N-10**；`d = now - asOf`）：
  - `d <= 2 × poll` → **fresh**（含边界 `d == 2×poll`）；
  - `2 × poll < d <= 3 × poll` → **stale_warn**（含边界 `d == 3×poll`）；
  - `d > 3 × poll` → **supervision blind（红）**：核可能仍健康，但看护已失明，不得判「无异常」。
- 三段**互斥且穷尽**（任一 `d >= 0` 恰落一段）；不得再出现「`<=3×` 判 fresh 且 `2×~3×` 判 stale_warn」的重叠表述（v2 原文保真：「`now - asOf <= 3 × poll` → guard 新鲜；`2×poll < now - asOf <= 3×poll` → `stale_warn`；`now - asOf > 3×poll` → supervision blind」）。
- 该信号只影响**看护可信度**，不阻断已健康核的使用（见 D7）。
- **blind 红信号 artifact 落点（O-4）**：`test_reports/f36/b/B-06_blind_signal.json`——字段 `asOf` / `guardSeq` / `nowMinusAsOfMs` / `pollIntervalMs` / `threshold` / `consumer` / `verdict`（`fresh` / `stale_warn` / `blind`）。消费方（Cherry / start_dev / 诊断脚本）判 blind 时写该 artifact；**无 artifact = 该案当前不可判定**。

### 4.8 显式控制面

| 命令 | 行为 |
|---|---|
| `python -m 模块0_核适配层.u0_kernel_standalone` | 常驻看护（缺省口 4096） |
| `--status` | 只读：guard pid/存活、sidecar pid/port、healthz、freshness（不触发动作） |
| `--stop` | **仅在 guard pidfile 存在时**停 guard + 其核（精确 PID，**不整树杀**；核 pid 必须与 sidecar 一致；`--stop` 不对任何 PID 做 `/T`） |
| `--restart` | 需人类显式执行 + 协同通告；= `--stop` 后重新常驻（不在自动路径中调用） |
| `--port/--guard-path/--sidecar/--log-dir/--miss-threshold/--poll-interval` | 测试/运维钩子（缺省不改变生产语义） |

**启动前置（O-14，runbook 必须落地到 `STARTUP.md`）**：

| 项 | 要求 |
|---|---|
| `PYTHONPATH` | 必须含 **`D:\eureka_agent\modules`**（`cwd` = `D:\eureka_agent`）——①`python -m 模块0_核适配层.u0_kernel_standalone` 的包在 `modules/` 下（对齐既有写法 `OpenCodeKernelManager.ts:723`：`PYTHONPATH=<root>/modules` + `cwd=<root>`）；②guard 需 `import bridge_guardian`（**根级模块**），由 `cwd`（`sys.path[0]`）+ `_ROOT` 自插（对齐 `u0_bridge_standalone.py:358-360`）保证。runbook 写法：`cd D:\eureka_agent; $env:PYTHONPATH = "D:\eureka_agent\modules"` |
| 前置自检 | `python -c "import 模块0_核适配层, bridge_guardian"` 返回 0 才允许启动 guard；失败 ⇒ **fail-loud**（打印缺失项与设置命令），**不得静默重试** |
| `bridge_guardian.py` | **只读复用**（`import` 其 `CrossProcessLock` / `emit_event` / `make_spawn_fn`）；**不得修改该文件**——任何语义变更走 X-7（共享桥面协同）+ 独立变更档（O-14） |

### 4.9 所有权谓词操作化（v7/O-5）与周期区间二核检测（v7/O-8）

> **为什么需要本节**：W-1/W-6 已把「归属探测 + fail-closed」定为不变量，但「环境指纹」原先只是一个词——跨进程**取不到**时无判定规则，等于把 I4/C-f36-10 挂在一个不可执行的支点上。本节把谓词拆成**字段级可执行取法**，并给出**不可得时的三态判定矩阵**。**取法可用性已在本工程核实**：`psutil` 已被现有代码使用（`modules/模块0_核适配层/u0_bridge_standalone.py:48`），故 F1/F3 无需引入新依赖。

#### 4.9.1 三字段：取法与期望值

| 字段 | 跨进程取法（guard 为 Python，同用户态） | 可取性 | 期望值 |
|---|---|---|---|
| **F1 可执行路径** | 主路：`psutil.Process(pid).exe()` → `os.path.normcase(os.path.realpath())`；备路：`Get-CimInstance Win32_Process -Filter "ProcessId=<pid>"` 取 `ExecutablePath` | 同用户常可取；`AccessDenied` / `NoSuchProcess` / 空值 ⇒ **不可得** | == `EUREKA_KERNEL_BIN`；未设时 == `D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe`（与 `OpenCodeKernelManager.ts:85-95` 的 `DEFAULT_KERNEL_BIN` 同源） |
| **F2 配置根** | 跨进程 **env 不可读**（Windows 无受支持读法）⇒ 三条替代源按序：①**出生证**（见下）的 `configPath` + `xdgRoots`；②`Win32_Process.CommandLine`——仅当命令行显式出现 `--config` / `--cwd`；③有效 lease 的 `configPath`（且 `lease.pid == pid`） | 均有前提；否则 **不可得** | 规范化后 == shared config 绝对路径（D8）+ XDG 四根 = 全局共享根 |
| **F3 环境指纹** | `psutil.Process(pid).create_time()`（epoch 秒）与出生证 `createdAtMs` 比对（容差 ±2s，**防 PID 复用**）；辅以出生证 `configHash` 与**当下** `sha256(shared config)` 比对——不一致只标 `configDrifted=true`，**不据此判非本工程**（配置可变，exe/创建时刻不可变） | 同用户常可取；`AccessDenied` / `NoSuchProcess` ⇒ **不可得** | `create_time` ≈ 出生证 `createdAt`（±2s） |
| **出生证 `kernel_birth/<pid>.json`** | **guard 在 spawn 成功后原子写**：`{pid, createdAtMs, exePath, configPath, xdgRoots, configHash, leaseId, canonicalPort, actualPort}`；guard 停止**不删除**（供重启后收养）；路径 = `test_reports/kernel_birth/<pid>.json` | guard 自有（唯一写方） | — |

#### 4.9.2 判定规则（按序求值；决定性否决优先）

```text
R1 否决：F1 可取且 ≠ 期望 exe                          ⇒ 非本工程进程
R2 否决：F3 可取 ∧ 出生证存在 ∧ |create_time − createdAt| > 2s ⇒ 非本工程（PID 复用）
R3 正向：F1=+ ∧ F3=+                                  ⇒ 本工程核（F2 负 ⇒ 附 configDrifted=true，不否决）
R4 正向：F1=? ∧ F2=+ ∧ F3=+                            ⇒ 本工程核（identity.degraded=true）
R5 其余（含全不可得 / 仅单字段正向）                    ⇒ 不可判定 → fail-closed（不 spawn、不收养，报 `undecidable`）
```

> **口径理由**：F1（exe）与 F3（进程创建时刻）是**内在不可变**事实，可作否决；F2（配置根）是**可变工件**（D8 后路径可能迁移、证书可能陈旧），故只作**佐证**，**单独为负不否决**（避免把自家核误判成外来进程，从而跳口再 spawn 第二核）。

#### 4.9.3 三态判定矩阵（F1/F2/F3 = `+` 正向 / `-` 负向 / `?` 不可得）

| # | F1 | F2 | F3 | 判定 | 动作 |
|---|---|---|---|---|---|
| 1 | + | + | + | 本工程核 | 健康则收养（`adopted=true`） |
| 2 | + | ? | + | 本工程核 | 收养（`identity.degraded=true`） |
| 3 | + | − | + | 本工程核（`configDrifted=true`） | 收养 + WARN 事件（不否决） |
| 4 | + | + | ? | 本工程核 | 收养（`identity.degraded=true`） |
| 5 | + | ? | ? | **不可判定** | fail-closed + `undecidable` |
| 6 | + | − | ? | **不可判定** | fail-closed + `undecidable` |
| 7 | ? | + | + | 本工程核 | 收养（`identity.degraded=true`） |
| 8 | ? | + | ? | **不可判定** | fail-closed + `undecidable` |
| 9 | ? | − | + | **不可判定** | fail-closed + `undecidable` |
| 10 | ? | ? | ? | **不可判定** | fail-closed + `undecidable` |
| 11 | − | any | any | **非本工程** | 非核占用 ⇒ 升序回退（canonical 位记 `canonical_occupied_by_non_kernel`） |
| 12 | any | any | −（出生证存在且偏差 > 2s） | **非本工程** | 同上（PID 复用，不得收养） |

> **幂等**：矩阵 12 行覆盖全部组合（`+ / − / ?` 的 3³ = 27 种，按 R1/R2 先否决后归并为 12 类）；任一行都有**唯一**动作，**不存在「看情况」出口**。

#### 4.9.4 周期区间二核检测（O-8，独立检测路径）

- **触发**：guard **持有有效 lease** 时，每 `SECOND_KERNEL_SCAN_EVERY = 12` 个 poll（默认 5s ⇒ **≈60s**）执行一次。
- **取法（有界）**：**单次** `netstat -ano` 快照（**一次调用，不逐口循环**），筛出 4096–4115 段 LISTENING owner（IPv4/IPv6 去重）；对 `owner != lease.pid` 的每个 owner 跑 §4.9.2 谓词。单轮探针数 ≤ 20、单轮 deadline ≤ 1s、**无无界循环**（§4.16 规则 4）。
- **判定与动作**：
  - 「本工程核」⇒ **`multi_kernel_anomaly` 红信号** + 事件；`/healthz` 增 `anomaly:"multi_kernel"`；**不杀、不收养、不改 lease**（保持主核与 lease 可用，等人类处置）。
  - 「非本工程」⇒ 仅记录（区间口被外部占用是**合法**场景，不升告警）。
  - 「不可判定」⇒ 记 `undecidable_owner`（WARN），**不升 anomaly**（避免把外部程序误报成二核）；若同一 owner 后续可判定为本工程核，下一轮升红。
- **与启动决策的关系**：同一谓词/枚举函数在 guard 启动决策时对**全区间**跑一次（W-1 收养）；周期扫描只是把它**延伸到运行期**，不新增第二套判定逻辑。
- **已知限制（诚实边界）**：检出延迟 ≤ **2 个扫描周期（≈120s）**；窗口内二核可共存（消费方按 `lease.actualPort` 仍只连主核）。该限制由 C-f36-10 的 A-19d 明示，不以「理论上一发现」掩盖。

---

## 五、与 f31 F4 的接口

### 5.1 F4 提供的能力

- `POST /config/reload`（`config.ts:131/641-647`；route `groups/config.ts:48-59`；handler `handlers/config.ts:34-43`）。
- 语义：重读磁盘 config，失效 Config/Provider/Agent 实例态；**不中断在飞会话**；不覆盖 plugin/mcp/lsp 等（f31 note §9.2）。

### 5.2 f36 的消费方式

1. 所有共享实例（**含基线**）config 变更后调用 `POST /config/reload`；**不再 kill+spawn**。
2. `OpenCodeKernelManager.ensureReadyInternal()` 的 `changed → restart()` 改为 `changed → reloadKernelConfig()`；reload 失败 → 显式 WARN + 不杀核（下次可重试），而不是 fallback 到 restart。
3. 配置路径必须单源（D8）：非 SI 实例不注入 per-instance `EUREKA_KERNEL_CONFIG_PATH`；`KERNEL_CONFIG_PATH` 解析为 shared 路径。否则 reload 读到的仍是旧文件。
4. f36 **不改 opencode 源码**；F4 的部署窗口（构建 + 共享核替换）仍按 W1-β 内核列车协同执行。

### 5.3 先后关系

```text
f31 F4（核侧 reload + Cherry 触发）→ 部署窗（共享核替换，需协同）
        ↓
f36（本设计）：guard + manager attach-only + 配置路径单源
        ↓
f34（卡死仲裁）：复用本 guard 的独立进程/新鲜度范式
```

> 若 F4 尚未部署，f36 仍可先落 guard（它不依赖 reload）；但「配置变更不杀核」需 F4 就绪后才完整。设计按 W1-β 内核列车串行顺序登记。

---

## 六、启动链兼容

### 6.1 Cherry GUI `ensureReady`

- **改前**：健康即返回；不健康且 baseline → spawn；shared offset → 等口/首起。
- **改后**：健康即返回；不健康 → 读 sidecar / 等 guard 重起（有界等待，如 15s）；仍不健康 → **fail-loud**，错误信息包含「启动 `u0_kernel_standalone`」的可执行指引。
- **不再**在非 SI 路径调用 `spawnKernel()` / `killExisting()`。
- `onReady` 事件语义不变（guard 重起后，实例侧可在下一次 `ensureReady` 重新就绪；可选增强：guard 事件 → 主进程触发 reanchor）。

### 6.2 start_dev

- 启动前读 guard pidfile + sidecar + healthz：
  - 核健康 + guard 新鲜 → INFO「共享核由独立 guard 托管（pid/port）」；
  - 核健康 + guard 缺席/stale → WARN「看护失明（核仍可用）」；
  - 核不健康 → WARN + 指引（不自动拉起，D11）。
- **shared 不注入 per-instance kernel config**（D8）；SI 保持现状。
- **端口解析降级（v3/N-1）**：`resolve_live_shared_kernel_port()` 不再自算/扫描，只做单源投影（§4.6.1）；解析不确定时**不注入** `EUREKA_KERNEL_PORT`。
- 清场清单不变（核口永不清场）。

### 6.3 U0 桥

- 桥继续读 `EUREKA_KERNEL_BASE_URL`（env）与自身 sidecar 的 `kernelBaseUrl`。
- 核在同一口重起时，桥的 `kernelChannel` 由 down → up（现有 reanchor 逻辑）；无需改协议。
- 若未来允许核换口（D2 的 B 选项），桥必须按 sidecar 重新解析；B0 推荐固定 4096 以规避。

---

## 七、失败降级矩阵

| 场景 | 核 | guard | 实例行为 | 信号 | 处置 |
|---|---|---|---|---|---|
| 正常 | 健康 | 新鲜 | attach；reload 正常 | 绿 | — |
| 看护失明 | 健康 | 死/stale | attach 仍可用；不 spawn | **红（supervision blind）** | 人工启动 guard；不误判「无异常」 |
| 核死 | 死 | 活 | ensureReady 有界等待 → fail-loud；不 spawn | guard `respawn` / 实例错误 | guard 自动重起（有界） |
| 全死 | 死 | 死 | fail-loud + 指引 | 红 | 人工启动 guard；**不得**让实例兜底 spawn |
| 口被非核进程占用 | — | 活 | fail-loud | guard `fail_loud` | 人工排查；不劫持、不杀未知进程 |
| 核重起失败循环 | 死 | 活 | fail-loud | `respawn_fail` ×N → `quiesce` | 停手 + 持续告警 + 人工 |
| guard 与实例同时启动竞态 | 健康 | 活 | 锁内二次确认 → attach | `already_healthy` | 无重复核 |
| 配置 reload 失败 | 健康 | 活 | WARN；旧配置继续运行 | 实例 WARN | 下次重试；不杀核 |

**禁止的降级**：任何实例在共享模式下「兜底 spawn 第二核」或「按核口扫杀」——这会重建归属耦合（D4）。

---

## 八、资源护栏

| 项 | 约束 |
|---|---|
| guard 进程 | 单实例；目标 RSS < 100MB（桥实测 ≤77.6MB）；无常驻 SSE；仅 HTTP healthz |
| poll | 默认 5s；每次 health 请求 timeout 5s；**无无界循环**；每轮有 deadline |
| spawn 门 | avail ≥ 6144MB（目标 8192MB）；不满足 → 拒绝 spawn + ERROR（§4.16 规则 2） |
| respawn | **退避 = 严格序列 `[0,2,5,10,30]` 秒**（O-7：删除旧「指数退避 1s→30s 封顶」的另一义，快重试按序取、不重算、不封顶外推）；**D5 有界：前 5 快（`[0,2,5,10,30]`）+ 后 37 慢（每 5min）= 42 次**；耗尽 → quiesce（停手 + 持续告警）；连续健康 10min 重置计数 |
| 窗口 | 所有子进程 `windowsHide` / `CREATE_NO_WINDOW`；不得出现控制台弹窗。**不依赖** `ps_burst_guard.py` 类事后隐藏兜底（E-47：仅应急，源侧旗标才是根修） |
| 日志 | stdout/stderr 落文件 + 轮转（参照 `bridge_guardian.rotate_if_needed`） |
| 单次测试 | ≤5min；超时即停（§4.16 v32） |
| 清理 | 只按 guard pidfile / sidecar pid 精确清理；禁止按名杀 `opencode.exe` |

**B 组多开豁免与预算（v3，N-6）**：

- **适用纪律**：通道 B 的多实例（guard + **基线实例 + offset A + offset B（共 3 个 dev 实例）**）按 **§4.15 多开并行活测纪律**执行——offset 领用（`EUREKA_SPECTRUM_OFFSET` N / `OFFSET_REGISTRY.md` 登记）、**串行启动**、默认并行不互阻、共享核/桥走协同。
- **与 §4.16 的关系（口径显式化）**：§4.16 的「**单一重栈**」限的是**测试装置 / agent 自身监视、轮询、守护循环**；B 组的多实例是**被测对象（DUT）本身**（「停实例不连带杀核」的被测语义即由这些实例承载），按 §4.16 **v31「适用范围」**（被测对象不在本节限内）**不在该限内**。**不豁免**的是：spawn 前资源门（avail ≥ 6144MB）、单案 ≤5min、装置 deadline/无窗（§4.13/§4.15/§4.16 火灾线仍适用）。
- **资源算式**：`3 × 2.6GB`（dev 实例）+ `1GB`（共享核）+ `≈0.06GB`（桥）+ `≈0.1GB`（guard）≈ **9GB**；逐台 spawn 前检查 avail ≥ **6144MB**（目标 8192MB），启动峰值 ≈ 2.9GB/台 ⇒ **必须串行启动**。avail 不足或需 N>3 ⇒ 按 §4.15 触发 `cross-branch-coordination` 协调，**不得盲启**。

---

## 九、双通道测试计划

> 两通道全绿才允许进入人类活测（§4.13/§4.10）。所有判据必须**先红后绿**，并提交**器械自检**（观测动作确实发生）。

### 9.1 通道 A：受控机械化测试

| ID | 判据 | 红先证（反事实） | 器械自检 |
|---|---|---|---|
| A-01 | guard env 消毒：实例偏移族键被剔除；config path/port 被强制 | 注入 `EUREKA_SPECTRUM_OFFSET=300` 后仍出现在核 env → 红 | 读取实际 spawn env（fake spawn 捕获） |
| A-02 | sidecar 原子写读；损坏/缺失 → 不伪造 | 写坏 JSON → 读取应返回 None；若返回对象则红 | 文件存在 + mtime 变化 |
| A-03 | 单 guard：第二个 guard 启动被拒绝（pidfile + 锁） | 两个 guard 同时 spawn → 两个核 → 红 | 进程计数 + 锁持有 |
| A-04 | attach：口上有健康核 → 不 spawn 第二核 | 强制 spawn → 核数=2 → 红 | 端口 owner / 子进程计数 |
| A-05 | respawn：连续 3 次 healthz 失败后重起（fake clock） | 2 次即重起或永不重起 → 红 | 事件序列 `probe_miss`×3 → `respawn` |
| A-06 | quiesce：**D5 42 次（5 快 + 37 慢）耗尽后**停手 + ERROR + 持续告警 | 无界重起 / 42 次前停手 → 红 | 事件计数 + 进程存活 + `quiesced` 标志 |
| A-07 | manager 共享模式不再 spawn/kill（静态 + mock） | 代码仍调用 `spawn`/`taskkill` → 红 | grep + mock 调用记录 |
| A-08 | manager 基线也走 reload（不再 kill+spawn） | 基线 config 变更触发 `spawnKernel` → 红 | mock 调用记录 |
| A-09 | 核缺失 + guard 缺失 → fail-loud 且错误含可执行指引 | 静默继续或兜底 spawn → 红 | 错误文本 + 无新进程 |
| A-10 | 发现链（**D15：lease 优先**）：**A-10a** offset≠0 读 lease.actualPort；**A-10b** baseline（offset=0）与 offset 同一入口（核在 4096 时必须解析 4096）；**A-10c（v7/O-11 单一出口）** `buildRuntimePorts().ports.kernel` 只认两个**可判**结果——①`== lease.actualPort`，②lease 不可用 ⇒ **必须 `null` + WARN**（`null` 是确定输出，不是跳过）；**核未运行时同样期望 `null`（可判）**；「当前不可判定」**仅限器械自检失败**（无 owner / 观测动作未发生），且必须落器械自检证据，**不得当跳过出口**；**A-10d** stale lease（pid≠owner / healthz 失败）不采用 → canonical 单次探测（附身份谓词）；**A-10e** `start_dev` 单源判据（§9.4 OB-1）；**A-10f（W-2）** 静态断言范围扩至 `resolveSharedKernelPort()`（不得无健康/身份校验直读 `runtime_ports`）+ `portSpectrum.r8c.test.ts` / `OpenCodeKernelManager.u4b.test.ts` 旧 4097 期望必须更新 | ①采用 stale pid → 红；②baseline 返回 4097 → 红；③lease 有效却返回 4097 → 红；④监听 4096 而写 `kernel=4097` → 红；⑤消费方扫描 → 红；⑥`resolveSharedKernelPort` 仍无健康校验直读 → 红；⑦两个测试仍断言 4097 → 红；⑧lease 不可用却既未写 `null` 也未报错（静默跳过）→ 红 | lease pid vs 端口 owner；`resolveInstanceKernelPort` / `resolveSharedKernelPort` 直调 + `buildRuntimePorts()` 输出 vs `Get-NetTCPConnection` 全 owner 去重；grep 测试期望；器械自检失败时记「当前不可判定」并留证 |
| A-11 | freshness：**`d > 3×poll` → blind（红）；`2× < d <= 3×` → stale_warn；`d <= 2×` → fresh**（v3/N-10 互斥三段）。**OB-2**：`d==2×` 归 fresh / `d==3×` 归 stale_warn；**`asOf` 唯一源 = guard heartbeat**（`sidecar.asOf` 不参与 blind）；heartbeat 缺失 ⇒ blind | ①恒判新鲜 → 红；②`d = 2.5×poll` 判 fresh → 红；③`d = 3.5×poll` 判非 blind → 红；④`d==2×` 判 stale_warn → 红；⑤`d==3×` 判 fresh/blind → 红；⑥`sidecar.asOf` 新鲜但 heartbeat 陈旧却判 fresh → 红 | 注入旧 `asOf`（1.5× / 2.5× / 3.5× + 边界 2×/3×）+ heartbeat/sidecar 双源对照，核对 verdict 三值 |
| A-12 | **停实例不杀核（核心红先证；RED 采集 = B2-0，见 §9.2.1）** | 改前：实例树内含核 → 树杀后核死（RED）；改后：guard-owned 核存活（GREEN） | 核 pid/端口 owner 前后对比；杀进程确实发生 |
| A-13 | 无窗：guard/核 spawn 无控制台窗口 | 出现新窗口 → 红 | 窗口枚举/启动日志 |
| A-14 | 资源：spawn 门与 deadline 生效；无无界循环 | 去掉 deadline 仍通过 → 红 | 注入 avail/超时 |
| **A-15** | **canonical 优先（C-f36-6）**：4096 空闲 → 核绑 4096；lease `actualPort=4096` / `fallback.used=false` | 断言 `actualPort==4097` / `fallback.used==true` ⇒ AssertionError | 端口 owner + lease 文件 |
| **A-16** | **非核占用回退（C-f36-7；O-6 唯一语义）**：非核占 4096 → 核绑 **4096 之后升序首个空闲口**（4097 空闲即 4097；4097 亦被非核占用则 4098）；lease `actualPort=N` / `fallback.used=true` / `reason=canonical_occupied_by_non_kernel`；消费方解析 = N | ①断言核未启动 / `fallback.used=false` ⇒ AssertionError；②断言**跳过首个空闲口**（4097 空闲却绑 4099）⇒ AssertionError；③断言**逆序**（绑 4096 之前的口）⇒ AssertionError | 占用进程 owner + 核 owner + lease 字段（4096/4097/4098 全 owner 去重） |
| **A-17** | **陈旧租约回收（C-f36-8）**：lease pid 置死 → guardian 回收并重建；核数=1；`leaseId` 变化 | 断言旧 lease 沿用 / 核数=2 ⇒ AssertionError | 旧/新 leaseId + 进程计数 |
| **A-18** | **篡改投影仍按 lease 连通（C-f36-9）**：`runtime_ports.kernel` 改 4097/null → 消费方仍按 lease 连通 | 断言消费方改用 4097 / 502 ⇒ AssertionError | 篡改前后解析值 + healthz |
| **A-19** | **单核单 guard（C-f36-10）**：**a** 第二个 guard 被锁拒绝；**b** 外来进程不得被 adopt；**c** 占用者不可判定 → fail-closed（不 spawn/不收养）+ `undecidable` 红信号；**d（v7/O-8 可达分支）** **有效 lease 在场**（4096 主核健康、`lease.actualPort=4096`）时，手工在 4097 起第二个本工程核 → 周期区间扫描须在 **≤2 个扫描周期（≈120s）**内报 `multi_kernel_anomaly`，且 **lease 不变（`leaseId` / `actualPort` 不变）、不收养、不杀**；多本工程核同样归入 anomaly | 断言第二 guard 成功 / 外来进程被写 lease / 不可判定占用者被 spawn 或 adopt / **有效 lease 下第二核未被发现（无 anomaly 事件）或 lease 被改 / 第二核被 adopt 或被杀** ⇒ AssertionError | 锁持有 + 进程计数 + lease.guardPid + `undecidable`/`multi_kernel_anomaly` 事件 + 4096/4097 全 owner 去重 + 扫描周期计时 |
| **A-20** | **D5 42 次有界（O-7 严格序列）**：前 5 快按**严格序列 `[0,2,5,10,30]` 秒**（不指数、不重算）+ 后 37 慢（每 5min）= 42；耗尽 quiesce；**quiesce 后每 poll 持续告警（`quiesced_alert`）**；连续健康 10min 归零 | 快 6 次 / 慢 36·38 次 / 快速间隔序列 ≠ `[0,2,5,10,30]`s / **出现指数增长间隔** / 42 后仍 respawn / 9min 重置 / **quiesce 后告警停止** ⇒ AssertionError | fake clock + 事件时间差序列 + 事件序列计数 + quiesced 标志 + quiesce 后连续告警计数 |
| **A-21** | **D4 语义（MDLT 不依赖基线）**：MDLT 计划/脚本不得以 baseline（offset=0）为执行载体或前置门；基线不在场时 offset MDLT 仍通过。**静态扫描面（W-7）** = `test_reports/f36/**` + 相关 `.trae/specs/**` 中标注 MDLT/机械活测的段落；未覆盖即红。**证据力（v7/O-14）**：静态扫描是**弱证据**——只能证明「文本中不含以基线为载体/前置门的表述」，**不能证明实际执行确实不依赖基线**；**承重证据 = 动态部分**（基线不在场时 offset MDLT 仍通过）。报告必须并列两者，不得以静态命中 0 替代动态通过 | 断言 MDLT 需基线就绪 / 以 offset=0 运行 / 扫描面外泄 / **只报静态 0 而无动态证据** ⇒ AssertionError | 静态命中（应 0）+ 扫描面清单落盘 + offset env/owner + 基线进程不在场 + 动态通过记录 |
| **A-22** | **guard 重启 + 回退口收养（W-1；C-f36-8/C-f36-10）**：非核占 4096 → 核在 4097 → 杀 guard + 删除/损坏 lease → 重启 guard → 全区间归属探测命中 4097 → 收养（`adopted=true`、`actualPort=4097`、新 `leaseId`）；核数=1；4098 无新 listener | 断言 4098 spawn 第二核 / 核数=2 / `adopted=false` / `actualPort=4096` / 4098 有 listener ⇒ AssertionError | 旧/新 leaseId + `adopted/actualPort` + 4096/4097/4098 全 owner 去重 + 核进程计数 + `adopt` 事件 |

> **W-3 原文作废保真（A-06）**：旧表述「quiesce：连续 5 次 respawn 失败后停手 + ERROR」+「无界重起 → 红」**作废**；D5 人类裁定 = 5 快 + 37 慢 = **42 次**后才 quiesce。

### 9.2 通道 B：真实多开实例（每案两跑：RED 反事实 + GREEN 正向）

| ID | 场景 | 机判判据（禁开放描述） | 红先证（反事实，期望 AssertionError） |
|---|---|---|---|
| B-01 | 启动 guard + 基线实例 + offset 实例 A；记录核 4096 / 桥 8770 / guard 的 pid | 核 healthz 200；lease `state=ready`；A attach 成功；`lease.actualPort=4096`（O-9：字段名统一 `actualPort`，无 `kernelPort`） | 断言 `lease.actualPort==4097`（错值）⇒ 必须 AssertionError |
| B-02 | **停 A 实例（按 A 的 vite 口 owner `/T`）** | **RED 前置（改前）**：`kernel.ParentProcessId == A 的 electron pid`（证明被测实例是核 owner；不成立 ⇒ 该案 RED「**当前不可判定**」）。**GREEN（改后）**：`kernel.ParentProcessId == guard pid`（核已脱离 A 树）。主判：A 的 vite/cdp/api 释放；**核 4096 与桥 8770 owner PID 不变**；guard 存活 | ①断言 A 端口未释放；②断言核 owner PID 变化；③断言改后核 parent 仍是 A ⇒ 均须 AssertionError |
| B-03 | 停基线实例（5173 树） | **RED 前置（改前）**：`kernel.ParentProcessId == 基线 electron pid`；**GREEN（改后）**：`kernel.ParentProcessId == guard pid`。主判：核/桥 owner PID 不变 | 断言改前基线 electron pid ≠ 核 parent（RED 场景不成立 → 当前不可判定）或断言 owner 变化 |
| B-04 | 启动新 offset 实例 B | B attach 成功；核进程计数 = 1；无第二监听口 | 断言核进程数 == 2 ⇒ AssertionError |
| B-05 | 单杀核 pid | guard 在阈值内 respawn 同口；核 pid **确实变化**；healthz 200；桥 `kernelChannel` 恢复 `up` | 断言核 pid 未变化（证明 kill 未发生）⇒ AssertionError |
| B-06 | 单杀 guard pid | 核仍活；消费方报 **supervision blind（红信号）**；无实例兜底 spawn。**freshness 判据（N-10 + OB-2）**：`d <= 2×poll` = fresh / `2×~3×` = stale_warn（**非 blind**）/ `d > 3×` = **blind**；`asOf` 唯一源 = **guard heartbeat**（`sidecar.asOf` 不参与）；guard 死后 heartbeat 停止，本案以 `d > 3×` 落 `verdict=blind` | 断言「未报 blind 且 guard 已死」⇒ 该错误的「无异常」结论必须被反事实打断；heartbeat 缺失仍判 fresh ⇒ 红 |
| B-07 | 设置面板改 provider/key → reload | 核 pid 不变；`/config`（或 `/config/providers`）出现新值（F4 集成） | 断言新值未出现 ⇒ AssertionError（防「改前残留即算通过」） |
| B-08 | 观察 2min | 无新控制台窗口；guard RSS/avail 在护栏内 | 断言窗口计数 > 0（人为造窗）⇒ AssertionError |
| **B-09** | **会话创建（MDLT：提示词注入）** | 注入一条真实提示词 → 核侧 `session` 出现 + 消息落库；cherry 登记簿与核侧 **K2C=0**（§4.14 三方对账） | 断言「会话数增量为 0」⇒ AssertionError（防「界面有壳无会话」假绿） |
| **B-10** | **canonical / 回退双分支（D15）** | 分支①canonical 空闲：核 owner=4096，lease.actualPort=4096，实例 attach；分支②非核进程占 4096：guard 顺序回退 4097，lease.actualPort=4097 + fallback 理由，实例/桥按 lease 连通，核数=1 | ①断言回退分支 `actualPort=4096` ⇒ AssertionError；②断言消费方仍连 4096（失败）⇒ AssertionError |
| **B-11** | **投影篡改（D15）** | `runtime_ports.json.kernel` 改 4097/null → 重启实例（不重启核）→ 按 lease.actualPort 连通；核/桥 owner 不变 | 断言实例改为连接 4097 或启动失败 ⇒ AssertionError |
| **B-12** | **guard 重启 + 回退口收养（W-1）** | 非核占 4096 → 核在 4097；单杀 guard + 删除/损坏 lease → 重启 guard → 收养 4097（`adopted=true`、`actualPort=4097`）；核数=1；4098 无 listener；实例按 lease 连通 | 断言 4098 出现第二核 / 核数=2 / `actualPort=4096` / `adopted=false` ⇒ AssertionError |

> **通道 B 的 provider 前置**：可复用 f31 资产 `test_reports/f31/provider/seed_instance.py`（实例 provider 种子）与 `assert_provider_ready.py`（就绪断言），避免「全局残留掩盖」导致 B-07 假绿（f31 D3 MDLT 已实证该风险）。
>
> **O-1 口径（RED/GREEN 双侧）**：B-02/B-03 的「被测实例是核 owner」是 **RED 能否成立的前提**（改前断言 `kernel.ParentProcessId == 被测实例 electron pid`；不成立即「当前不可判定」，不得报红/绿）。**GREEN 侧则相反**：必须断言 `kernel.ParentProcessId == guard pid`——若改后仍等于实例 electron pid，说明核未脱离实例树，**不得报绿**。
>
> **O-4 口径**：B-06 的 blind 红信号必须落 artifact `test_reports/f36/b/B-06_blind_signal.json`（字段：`asOf` / `guardSeq` / `nowMinusAsOfMs` / `pollIntervalMs` / `threshold` / `consumer` / `verdict=blind`），不得只写「看了下日志」。
>
> **N-6 口径（多开豁免与预算）**：本组 3 实例按 §4.15 执行；§4.16「单一重栈」限装置而非被测对象（v31 适用范围），**不豁免** spawn 门（avail ≥ 6144MB）与单案 ≤5min；算式与协调触发见 §八「B 组多开豁免与预算」。

### 9.2.1 B2-0 前置 RED 采集（v3，N-2）

> **为什么必须在 B2 之前**：核心 RED 的被测前提是「旧路径存在（核为实例 electron 子进程）」。B2 一旦落地（guard 托管 + attach-only），旧路径消失，RED **不可再产出**；B3 才跑 RED 等于只能跑 GREEN 后自证。故 RED 采集**前移为 B2-0**，作为 B2 的**首步阻断门**。

| 项 | 要求 |
|---|---|
| 时机 | **B2 首步，任何写面改动（W8/W2/W3/W4）之前**；B1 裁定与 cherry 授权完成后即可执行（不依赖 f31 F4 部署窗） |
| 前置 | ①协同窗口已取得（`cross-branch-coordination`；涉争面 = 共享核 4096；**B2-0 三案**；B3 的 **A-15/A-16/A-22/B-10/B-12** 见 §9.3 O-4）；②**owner 前置断言**成立：`kernel.ParentProcessId == 被测实例（A / 基线）的 electron pid`（现网核 10012 为孤儿、parent 已消失 ⇒ 需先用被测实例重启核以建立归属；建立不成 ⇒ 该案「当前不可判定」并上报，不得默认跳过） |
| 触发 | 旧路径：按被测实例的 vite owner `/T` 停树（A / 基线各一案），观察核 |
| 机判 | RED 反事实断言 = 「核存活」（旧路径下核必死 ⇒ 期望 `AssertionError`）；同时记录 `kernel pid / 端口 owner / kill 命令 / 时间 / 恢复动作` |
| 器械自检 | kill 前后核 pid 确实变化（动作发生）+ `Get-NetTCPConnection` 命中 >0（IPv4/IPv6 全 owner 去重） |
| 证据落点 | `test_reports/f36/pre/A-12_red.json` / `pre/B-02_red.json` / `pre/B-03_red.json` + `pre/window.md` + `pre/instrumentation_selfcheck.json` |
| 恢复 | guard 未上线 ⇒ 由被测实例 / GUI `ensureReady` 重新拉起核；恢复后核对核/桥 owner + healthz，再释放窗口 |
| 时长 | 单案 ≤5min（§4.16 v32）；超时即停并上报 |
| 阻断门 | **B2-0 证据未落盘 ⇒ 禁止开始任何 B2 写面改动**（`checklist.md` CP-f36-2a）；B3 只做 GREEN 与复验，**不得**把 B2-0 的 RED 当作 B3 产出 |

### 9.3 红先证与器械自检（强制）

- **A-12/B-02/B-03 必须先跑改前 RED（= B2-0，见 §9.2.1）**：在旧路径（核是实例子进程）下停实例树 → 核死；记录核 pid、端口 owner、kill 命令与时间。**B2 落地后旧路径消失，RED 不可补做**（N-2）。
- **O-2（v2）（协同窗口，硬前置）**：A-12 / B-02 / B-03 的 RED 跑**语义 = 杀共享核**（改前 RED 必然让核死）。因此三案在执行前必须：
  1. 按 `cross-branch-coordination` 发协同通告（涉争面 = 共享核 4096），取得他路 **ack + 避让窗口**；
  2. 记录通告锚点引用与窗口起止时间到案卷；
  3. 窗口内完成 RED（含 guard 恢复），**不得在没有窗口时单方执行**；
  4. 复原后核对核/桥 owner 与 healthz，再释放窗口。
- **O-4（窗口清单扩面，v7）**：窗口要求**不止** A-12/B-02/B-03。**判据 = 该用例是否需要停 / 杀 / 占用共享核 4096**；凡命中即纳入协同窗口：
  - **B2-0（杀核）**：A-12 / B-02 / B-03；
  - **扩充（v7/O-4）**：**A-15**（起核占 4096）、**A-16**（外部进程占 4096）、**A-22**（杀 guard + 删 lease + 占 4096）、**B-10**（canonical/回退双分支，含占用 4096）、**B-12**（guard 重启 + 回退口收养）；
  - **按同一规则登记**：B-05（单杀核）、**A-17**（若以真实核执行；若以 fake pid/模拟进程执行则不需窗口，须在案卷注明实现方式）。
  - **无窗口执行 = 流程违规**，结果不得采纳（同 O-2 判定）。窗口记录仍统一落 `test_reports/f36/pre/window.md`（W-8）。
- **GREEN**：改后同法 → 核 owner 不变（GREEN 不杀核，只停实例；但若实例侧仍会连带，需按同上窗口执行）。
- 两跑结果、复算命令、器械自检（目标锚点 `Get-NetTCPConnection` 命中数 >0；kill 前后核 pid 变化确实发生）落 `test_reports/f36/`。
- **O-8（v2）**：通道 B **每案**（B-01~**B-12**）都必须给出 RED 反事实断言 + GREEN 正向断言两跑证据；「只跑一次看着对」不算通过。**例外**：B-02/B-03（及 A-12）的核心 RED 已在 **B2-0**（§9.2.1）采集，B3 引用其证据、只做 GREEN。
- 单案 ≤5min；多开 offset 登记 `test_reports/instances/OFFSET_REGISTRY.md`；共享核重启走协同通告（本设计不要求重启核；仅 **B2-0 的受控 RED** 与 B-05 的受控单杀需窗口）。

### 9.4 B2 前观察项文本补丁（OB-1 / OB-2 / OB-3，v5）

> 来源：GN-004 三审（警示放行，11 观察项）中 3 项「B2 前必补」。本批为**文本补丁**（已并入 checklist / D15），实现与机测在 B2/B3 执行。

#### OB-1：`start_dev` 侧 D15 判据（A-10e）

| 侧 | 判据 | 红先证（反事实） |
|---|---|---|
| **静态（O-1 改正则 + 三 token 零命中 + 改前命中 1）** | `start_dev.py` 的 kernel 解析路径**无**端口段枚举：正则 **`range\(\s*base\s*,\s*base\s*\+\s*scan_limit`** 命中 **0**；**`scan_limit` / `base_fallback` / `SOURCE=scan` 三 token 命中均 0**（`Select-String` **大小写不敏感**，以覆盖源码 `source=scan` 日志与 `source in {..., scan, base_fallback}` 文档串）；`EUREKA_KERNEL_PORT_SOURCE` 字面量值域 = **`{lease, canonical, absent}`** | **红先证（静态判据两跑）**：**改前必须命中 1**（同一正则；实测 `start_dev.py:357` = `for cand in range(base, base + scan_limit):`）→ 证明判据有区分力；**改后 0** → GREEN。若「改前」也命中 0，则该判据**恒真**（旧字面串 `range(base, base+scan_limit)` 即此病），**不得采纳**。改后命中 `scan_limit` / `base_fallback` / `SOURCE=scan`（任一）→ 红 |
| **动态** | lease 有效 ⇒ 注入 `lease.actualPort` + `SOURCE=lease`；lease 缺失且 canonical 活 ⇒ 注入 `4096` + `SOURCE=canonical`；**两者皆无 ⇒ 不注入** `EUREKA_KERNEL_PORT` / `EUREKA_KERNEL_BASE_URL` + `SOURCE=absent` | ① lease 缺失 + canonical 死仍注入 → 红；② lease 有效却注入 canonical → 红；③ 出现 `SOURCE=scan` → 红 |

- **器械自检**：静态 grep **两跑记录**（**改前命中 1 / 改后命中 0**，正则 + 三 token 各一行）+ 捕获实际注入 env（`Get-CimInstance` / fake spawn）+ 目标文件存在性。**只记「改后 0」= 器械自检不成立**（无法区分「判据有效」与「判据恒真」）。
- **证据**：`test_reports/f36/a/A-10e_startdev.txt`。

#### OB-2：freshness `asOf` 唯一源 + 边界

- **唯一源**：blind 判定的 `asOf` **只取 guard heartbeat 文件**（`test_reports/kernel_standalone_guard.json` 的心跳字段）。
- **`sidecar.asOf` 仅作核健康参考**（adoption / healthz 辅助），**不参与 blind 判定**——防止「guard 已死但 sidecar 仍被别的写入者刷新」导致假 fresh。
- **heartbeat 缺失/不可读 ⇒ `blind`**（fail-closed；不得以 sidecar 代替）。
- **边界（互斥三段）**：`d == 2×poll` ⇒ **fresh**；`d == 3×poll` ⇒ **stale_warn**；`d > 3×poll` ⇒ **blind**。
- **红先证**：① 用 `sidecar.asOf` 判 fresh（heartbeat 陈旧）→ 必须 `AssertionError`；② `d==2×` 判 stale_warn → 红；③ `d==3×` 判 fresh/blind → 红。
- **证据**：`test_reports/f36/a/A-11_freshness.txt` + `b/B-06_blind_signal.json`。

#### OB-3：D15 的回退/收养失败面与代价（改写；D2=B 旧路径代价作废）

原 OB-3 是「D2=B（free_scan + sidecar 事后权威）的下游代价」；**D2=B 已作废**，本项改写为 D15 的失败面：

| 失败面 | 触发 | 行为 | 代价 / 缓解 |
|---|---|---|---|
| **canonical 被非核占用** | 外部进程占 4096 | guardian 顺序回退到 4097（或首个空闲）；lease 记 `fallback.used=true` + 理由；消费方按 lease 连通 | 端口不再是 4096 → 日志/诊断/人工脚本需读 lease（不得硬编码 4096）；4096 释放后**运行期不迁移**，下次启动归位 |
| **无法判定占用者** | 4096 被占且所有权谓词无法确认（非本工程核 / 非核） | **fail-closed**：不 spawn、不收养；报 `undecidable` 红信号，等人类/下次探测 | 核暂不可用（诚实失败）；缓解 = 人类确认后清理占用或显式指定 |
| **lease 丢失且 canonical 被非核占用** | 文件被删/损坏 + 4096 被占 | 消费方只能探测 canonical 一次 → 失败 ⇒ **显式错误**（无法自行发现 4097） | 需 guard 重写 lease 或人类介入；缓解 = lease 原子写 + guard 看护 + 错误文案含「启动/检查 `u0_kernel_standalone`」 |
| **收养误判** | 所有权谓词过宽 | 可能把外来进程当核 → 错误 attach | 谓词 = 可执行路径 + 配置根 + 环境指纹；不可判定一律 fail-closed（A-19 红先证） |
| **投影陈旧** | 旧写方仍写 `runtime_ports=4097` | 消费方不读投影，不影响连通；但诊断会看到错值 | W8 修写方（lease 投影 / 不确定 `null` + WARN）；A-18/B-11 验证 |
| **桥面改动** | bridge 消费方切 lease | 若桥 owner 同时改动 → 冲突 | `cross-branch-coordination` 通告 + 窗口；回退 = 恢复 env 注入 + 旧解析快照 |

- **代价结论**：D15 用「**消费方永不扫描**」换取确定性，代价是**端口可诊断性依赖 lease**（lease 丢失时消费方无法自行发现回退口）。该代价以「guard 唯一写方 + 原子写 + 显式错误」承担；**不以 reintroduce free_scan 解决**。
- **红先证**：断言「lease 丢失后消费方扫描到 4097」→ 必须 `AssertionError`（证明消费方确实不扫描）。

---

## 十、决策点（EC-7 选择题）

> 每项给出选项、判据、推荐与默认。**未获人类裁定前不落代码**。

| # | 决策 | 选项 | 判据 | 推荐/默认 |
|---|---|---|---|---|
| **D1**（**人类 2026-10-20 裁 = A**） | guard 由谁启动 | **A** 显式独立 launcher（runbook/运维启动）· **B** `start_dev` 自动以 detached/breakaway 拉起 · **C** Cherry 主进程拉起 | 独立性 / 可验证性 / 使用成本 / 回滚 | **A**（Phase-1）；B 需先证明 `/T` 不连带，列为 Phase-2 可选 |
| **D2**（**作废，由 D15 取代（已确认，2026-10-20）**；原 A/B 均不批准） | 共享核端口（原选项，历史保留） | **A** 严格 4096，占用即 fail-loud · **B** 保留 free_scan + sidecar 权威 · **C** 类 SI 偏移口（**越界：本支线不做共享核以外的偏移语义**） | 单点确定性 / 兼容旧漂移 / 多开 | **A**。**硬约束（F2）**：选 A **必须同步改** `port_spectrum.json:40` 的 kernel `pick`（`free_scan` → 固定/不扫）**或在该文件显式声明 kernel fixed**——否则声明与实现冲突（违反单一真相源，`port_spectrum.json` 为本工程端口唯一声明面）。选 B 则 **D14 必须 = B**（sidecar 绑定后权威），并改 baseline 分支读 sidecar、**断开 `start_dev` 自动注入**（§4.6.1）。**D14=C 不可选**（见 D14 行与联动表）⇒ 不存在「D2=A 或 B + D14=C」的组合。副作用：A 下「4096 被非核进程占用」= fail-loud（不漂移）。 |
| **D3** | 发现权威（**v6 改为 D15 口径**） | **A** **D15 消费链**：lease（健康校验）→ canonical 单次探测（附身份谓词）→ absent/显式错误；**不扫描、不读 runtime_ports 旧值**（本机自动注入不计入层 1，见 §4.6.1）· **B** 仅 runtime_ports · **C** 仅 env | 漂移鲁棒性 / 单一真相源 | **A（D15）**。**影响面补 producer 修正（F3）**：`buildRuntimePorts` 仍会按 free_scan 写 4097；W8 必须同时修**写方**（写 lease 投影，不确定写 `null`）。**W-3 原文作废保真**：旧选项 A 表述「上游显式 env > sidecar > runtime_ports > scan > base」**作废**（D15 起不存在 sidecar→runtime_ports→scan→base 的五层链）。 |
| **D4**（**人类 2026-10-20 裁 = A：基线固定 attach-only；基线仅指 offset=0 dev-default，绝不作为全系统串行闸门**） | 基线实例行为 | **A** 基线也 attach-only（与 offset 同语义）· **B** guard 缺席时基线可兜底 spawn · **C** 基线 spawn detached | I1 独立性 / 冷启动可用性 | **A**。**前置依赖（F1；v6 改 D15）**：A 在当前写面**不可实现**——baseline 走 free_scan（`portSpectrum.ts:232-233`）⇒ 共享核在 4096 时算 4097 ⇒ 探活失败。**必须先落 W8（D15 端口解析单源：lease 唯一权威 + canonical 优先）**，A 才成立；**D14 已作废，不再作为前置**。B 会重建归属耦合，仅在人类明确接受时启用。**W-3 原文作废保真**：旧表述「必须先落 W8（端口解析单源）+ D14」**作废**（D14 已由 D15 取代）。 |
| **D5**（**人类 2026-10-20 裁 = 5 次连续 + 37 次每 5 分钟 = 42 次有界**，非原 A/B/C） | 自动重起策略 | **A** 无限重起 · **B** 有界（**42 次耗尽 → quiesce + 持续告警**）· **C** 不自动，只告警 | 可用性 / 崩溃循环风险 | **B（已确认为 42 次）**。**W-3 原文作废保真**：旧推荐「**B** 有界（连续 5 次失败 → quiesce + 持续告警）」**作废**；「连续 5 次」仅为快速段，非总上限。 |
| **D6** | 判死阈值 | **A** 2 连失 · **B** 3 连失（对齐桥）· **C** 1 次 | 检出时延 / 过载假阳性 | **B**（≥15s 检出，与桥一致） |
| **D7** | guard 失明时 | **A** 核仍可用 + 红信号 · **B** fail-closed 拒绝使用核 · **C** 忽略 | 可用性 / 诚实性 | **A**（不把「看护失明」误报为「核坏」） |
| **D8**（**人类 2026-10-20 批准 = A**） | 共享 config 路径 | **A** 非 SI 不注入 per-instance config；全部写 shared 路径 + F4 reload · **B** 核 reload 接受 per-instance 路径（需改核）· **C** 维持现状 | F4 闭环 / 改动面 / 契约 | **A**（与 f31 F1 方向一致；需 start_dev + manager 同步） |
| **D9**（**人类 2026-10-20 批准 = B，授权契约化**） | sidecar 契约落位 | **A** 运行时 artifact + TS 投影（桥先例）· **B** `public/schema/` + s0601（§4.12 合规）· **C** 仅 TS 类型 | 合规 / 交付速度 / 漂移风险 | **B**（推荐正式契约；若人类优先 T2 速度，可选 A + 显式债务登记） |
| **D10** | 重起杀进程语义 | **A** 精确单 PID（永不 /T）· **B** 精确 PID → 2s 后口仍占则对同一已核验 PID `/T` · **C** 直接 `/T` | 孤儿残留 / 误杀风险 | **B**（先精确；仅对 sidecar 核验过的 PID 用 /T） |
| **D11** | start_dev 无 guard 时 | **A** WARN + 继续（UI 可独立开发）· **B** fail-loud 退出 · **C** 自动启动 guard | 开发体验 / 共享面保障 | **A** + 可选 `--require-kernel` |
| **D12** | SI 范围 | **A** 不纳入（SI 已独占核）· **B** SI 也接 guard（每 SI 一个）· **C** 复用 guard 代码但独占口/锁 | 改动面 / 隔离语义 | **A** |
| **D13** | guard 代码复用 | **A** 新建 `kernel_guardian.py`，复用 `CrossProcessLock`/`emit_event` · **B** 把 `SharedBridgeSupervisor` 泛化为通用 supervisor · **C** 复制一份 | 风险 / 维护成本 | **A**（不动桥行为；后续可提炼公共层） |
| **D14**（**作废，由 D15 取代（已确认，2026-10-20）**；原 A/B/C 均不批准） | **kernel 端口 pick 语义（端口解析单源）** | **A** 固定 base：`port_spectrum.json` kernel `pick` 改为固定/不扫，恒 4096（占用即 fail-loud）· **B** sidecar 权威：`pick` 仅作冷启动候选；绑定后 `resolveInstanceKernelPort()`（**含 baseline 分支**）与 `buildRuntimePorts()` 一律读 sidecar 实际口；**须断开 `start_dev` 自动注入**（`start_dev.py:471-472` 改为 sidecar 投影，§4.6.1）· **C** 保留 `free_scan`（每实例现算，跳过在监听口）——**不可选** | 单一真相源 / 与 D2 一致性 / 改动面 / 兼容旧漂移 | **A**（与 D2=A 同向、改动最小、确定性最高）。**B** 为次选（需改 `portSpectrum.ts:231-234` 的 baseline 分支 + 写方 + 读方 + **`start_dev` 注入面**）。**C 不可选（v3/N-3 统一口径）**：C 与 D2=A 直接冲突（baseline 恒算 4097）、与 D2=B 的 sidecar 权威互斥（B×C 亦不自洽）、与 D2=C 则本支线无共享核（越界）；**选 C 等价于保留现状 = 撤销 W8 与本支线**。**落地 = W8**（`portSpectrum.ts` + `port_spectrum.json` + 写方修正 + `KERNEL_PORT` 取值语义 + `start_dev.py` 解析降级）。 |

**需人类裁定的最小集（v5 更新）**：D1 / D4 / D5 / D8 / D9 / **D15**（均已确认）；**D2 / D14 已作废 → 由 D15 取代（已确认）**。其余可由执行侧按推荐默认并在 B1 复核。

> **D2×D14 联动表（v3 补全 3×3 = 9 组合；N-3）**：
>
> | D2 | D14 | 是否自洽 | 说明 |
> |---|---|---|---|
> | **A 严格 4096** | **A 固定 base** | ✅ **推荐** | 声明与实现一致；baseline/offset 都解析到 4096；`port_spectrum.json` 同步改 `pick` |
> | **A 严格 4096** | **B sidecar 权威** | ✅ 可行 | 冷启动候选 4096，绑定后读 sidecar（实际也应为 4096）；须断开 `start_dev` 自动注入 |
> | **A 严格 4096** | **C free_scan** | ❌ 冲突 | `port_spectrum.json` 声明 free_scan ⇒ baseline 算 4097（F1/F2） |
> | **B free_scan + sidecar** | **A 固定 base** | ❌ 不自洽 | D2=B 的「保留 free_scan」被 D14=A 抹掉 ⇒ 等价于选 A×A，组合无区分度（若要固定 base，应直接选 A×A） |
> | **B free_scan + sidecar** | **B sidecar 权威** | ✅ 可行 | 允许冷启动漂移，绑定后单源；须断开 `start_dev` 自动注入 |
> | **B free_scan + sidecar** | **C free_scan** | ❌ 冲突 | 无 sidecar 权威 ⇒ 读方多源漂移（且 D14=C 即现状，等于不修） |
> | **C 类 SI 偏移口** | **A 固定 base** | ❌ 越界/冲突 | D2=C 让核口随实例偏移（= 无共享核）与「共享核固定 base」互斥；且超出 f36 范围 |
> | **C 类 SI 偏移口** | **B sidecar 权威** | ❌ 越界/无对象 | D2=C 下无共享核，sidecar 权威无对象；且超出 f36 范围 |
> | **C 类 SI 偏移口** | **C free_scan** | ❌ 越界/现状 | 既不修端口单源，也不做共享核；等于撤销本支线 |
>
> **口径收口（v3）**：**D14=C 在全部 D2 选项下均不可选**；「保留 C 则 D2 只能选 B」的旧表述**作废**（它与本表 B×C 冲突——原文保真：「**C 与 D2=A 互斥**——保留 C 则 D2 只能选 B」）。D2=B 的唯一自洽 D14 = **B**；D2=A 的自洽 D14 = **A / B**。

### 10.1 D15（已确认）——D2/D14 的替代语义

> **状态**：**已确认（人类 2026-10-20）**；正本 = `ledger/D15_canonical_lease_ports.md`（§2.7 与 W8 最终接口）。D2/D14 的原选项与联动表**仅作历史保留**，不再作为实现依据。

| 层 | 语义（D15） |
|---|---|
| L0 canonical | **4096 首选**（`port_spectrum.json` 声明为 canonical-first，不是 fixed/fail-loud） |
| L1 lease | **唯一权威**：guardian 持锁写 `kernel_instance.json`（`leaseId/guardPid/pid/actualPort/canonicalPort/startedAt/configHash/adopted/fallback{used,reason}/state/asOf`）；**所有消费方只读 lease** |
| L2 fallback | **仅** canonical 被**非核进程**占用时，由 guardian 按 **4096→4115 升序取首个空闲口**回退（**O-6 唯一语义**）；消费方不感知、不扫描 |

- **回退触发唯一**：非核占用。被本工程核占用且无 lease → 收养（写 lease，`adopted=true`）；**不可判定进程** → fail-closed + `undecidable` 红信号，不 spawn。
- **消费方唯一顺序**：lease（健康校验）→ canonical 一次 → 显式错误/absent；**禁止扫描、禁止 runtime_ports 反向覆盖**。
- **判据**：C-f36-6~10（canonical 优先 / 非核占用回退 / 陈旧租约回收 / 篡改投影仍按 lease 连通 / 单核单 guard）。

---

## 十一、闭合判据映射

> **统一口径（O-5；v2 建立 / v3 沿用）**：WP 编号与判据映射四锚同表——本表 = `topology.md` §二/§三 = `checklist.md` §一/§二 = `spec.md` §三。**新增 W8（端口解析单源化）**。

| 判据 | 内容（v3 措辞） | 承载 WP | 证据 |
|---|---|---|---|
| **C-f36-1** | 停任一 offset 实例（含基线），共享核/桥 **owner PID 不变**；改前 RED 必死、改后 GREEN 存活 | W2 / W3 / W5 | `test_reports/f36/pre/**`（**B2-0 RED**）+ A-12 / B-02 / B-03（GREEN；含 owner 前置断言） |
| **C-f36-2** | 共享核独立看护：guard + healthz + **有界 respawn（D5 42 次）** + lease + **freshness（互斥三段）** + 单实例互斥 | W2 / W4 / W5 | 单测（A-01~A-06/A-10/A-11/**A-20**）+ guard events + lease/guard heartbeat |
| **C-f36-3** | 启动链兼容：GUI `ensureReady` attach-only、start_dev 不托管核、U0 桥寻址不退化、F4 reload 生效、**端口解析单源（含 `start_dev` 不自算）** | W3 / W4 / W6 / **W8** | 集成测试（B-01/B-04/B-07）+ 静态断言（A-07/A-08）+ A-10a/A-10b/A-10c/**A-10e/A-10f** |
| **C-f36-4** | 锚点登记 + 加入 W1-β 列车 | W1 / W7 | 四锚 + current-note 登记 |
| **C-f36-5** | 无回归：**会话创建**/配置 reload/桥 `kernelChannel` 恢复；资源护栏与无窗成立 | W5 / W6 | B-05 / B-07 / B-08 / **B-09** + A-13/A-14 |
| **C-f36-6** | **canonical 优先**：4096 空闲 → 核绑 4096；lease `actualPort=4096` / `canonicalPort=4096` / `fallback.used=false` | W2 / W8 / W5 | A-15 + B-10（空闲分支） |
| **C-f36-7** | **非核占用回退**：canonical 被非核进程占用 → 核仍启动；guardian 按 4096→4115 **升序取首个空闲口**（O-6）；lease 记录 actualPort + fallback 理由；消费方读 lease 连通 | W2 / W8 / W5 | A-16 + B-10 |
| **C-f36-8** | **陈旧租约回收**：lease pid 死 / healthz 失败 → guardian 回收并重建，不产生第二核；`leaseId` 变化。**含 guard 重启 + lease 丢失 + 核活于回退口（4097）→ 全候选区间归属探测收养，核数=1** | W2 / W4 / W5 | A-17 + **A-22/B-12** |
| **C-f36-9** | **篡改投影仍按 lease 连通**：`runtime_ports` 写错（4097/null）→ 消费方仍按 lease.actualPort 连通 | W8 / W5 | A-18 + B-11 |
| **C-f36-10** | **单核单 guard**：最多 1 核 + 1 guardian（跨进程锁）；所有权谓词不误认非本工程进程（**§4.9 操作化 + 三态矩阵**）；**不可判定占用者 → fail-closed + `undecidable`；多个本工程核 → `multi_kernel_anomaly`**（W-6）；**有效 lease 下的区间第二核由周期扫描检出（O-8，A-19d）** | W2 / W5 | A-19（a/b/c/**d**）+ A-22 + A-03/A-04 |
| —（设计面） | 设计产出本身不构成运行期证据 | W1 | 四锚 + `ledger/B0_design.md`；W1 不作 C-f36-1 的闭合证据 |

---

## 十二、写面、批次与 W1-β 内核列车排期

| 批次 | 内容 | 写面 | 三值 |
|---|---|---|---|
| **B0** | 本设计 + 四锚 + 证据（设计-only，v6/v7 观察项修补） | `f36/**` + `test_reports/f36/**` | **未闭合（待审查 T3（本次交付前审查）+ 人类）** |
| B1 | GN-004 **审查 T3（本次交付前审查）** + 人类裁定 D1/D4/D5/D8/D9/**D15**（[V]；D2/D14 已由 D15 取代） | 锚点 | 待启动（裁定已回执） |
| B2 | **B2-0 前置 RED 采集（首步、阻断门，§9.2.1）** → 实现：`u0_kernel_standalone.py` + `kernel_guardian.py` + manager/start_dev 改造 + **D15 端口解析单源（W8，含 `start_dev` 解析降级 + `resolveSharedKernelPort` 处置）** | `模块0/**`、`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`、`cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts`、`cherry-studio-v1.9/src/main/apiServer/port_spectrum.json`、`start_dev.py`、`STARTUP.md`、**`portSpectrum.r8c.test.ts` / `OpenCodeKernelManager.u4b.test.ts`** | 待启动（须等 f31 F4 部署窗 + 协同 + **cherry 参考资产改动授权**） |
| B3 | 双通道测试（**A 22 + B 12**；D15 端口专项 + D5 42 次 + D4 语义；每案红先证/器械自检） | `test_reports/f36/**` | 待启动 |
| B4 | 收口 + 锚点登记 + 加入 W1-β | `f36/**` + current-note | 待启动 |

**W1-β 内核列车串行纪律**：f31 F4 部署窗 → f36 B2 → f34；任一时刻只有一个支线改内核/启动链；共享核重启走 `cross-branch-coordination` 通告 + 窗口。B0 设计本身**不触共享面**。

### 12.1 写面清单（v6 完整版，D15）

| # | 写面 | 用途 | 授权/流程 |
|---|---|---|---|
| 1 | `modules/模块0_核适配层/**`（新增 `u0_kernel_standalone.py` / `kernel_guardian.py`；改 `u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py`） | guard 本体 / **lease 唯一写方** / **出生证 `test_reports/kernel_birth/<pid>.json`** / guard heartbeat / events；**bridge+U0 消费方 lease 优先、不扫描** | 自建资产，常规 §4.1；**桥为共享面 → `cross-branch-coordination`** + rules-6 变更档；**`bridge_guardian.py` 只读复用，不改（O-14）** |
| 2 | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` | attach-only + reload；**`KERNEL_PORT` const → 动态 lease 解析** | **cherry 参考资产定向改动 → 人类 2026-10-20 已授权**（§4.2）+ rules-6 变更档 |
| 3 | `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts`（含 **`resolveSharedKernelPort()` 删除或 lease 优先 + 健康/身份校验，W-2**；**兼改 `__tests__/portSpectrum.r8c.test.ts` / `__tests__/OpenCodeKernelManager.u4b.test.ts`**） | `resolveInstanceKernelPort()` **baseline+offset 同入口 → lease**；`resolveSharedKernelPort()` 残留消费方收口；`buildRuntimePorts()` lease 投影（`null` + WARN，O-11） | **同上（已授权）**；两个既有测试随三文件授权批次留痕 |
| 4 | `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json` | kernel **canonical-first + fallback policy** 声明（D15）；回退语义 = **升序首个空闲**（O-6） | **同上（已授权）**；该文件是端口**唯一声明面**，不许在代码里写第二份常量语义 |
| 5 | `start_dev.py`（**`resolve_live_shared_kernel_port()` 降级为 D15 单源消费**：lease → canonical 一次 → absent；删扫描与 runtime_ports 反向覆盖；不确定不注入） | 探测 guard/lease；shared 不注入 per-instance kernel config；**端口解析不再自算**；静态判据 = **正则 + 三 token 零命中 + 改前命中 1**（O-1） | 自建工具链（rules-6 变更档；无 §4.2 授权门槛） |
| 6 | `STARTUP.md` | 启动/重启 runbook 同步（guard 独立启动前置、**`PYTHONPATH=D:\eureka_agent\modules` + `cwd=D:\eureka_agent` + `import 模块0_核适配层, bridge_guardian` 前置自检（O-14）**、lease 检查、回退/归位、窗口纪律） | 根级锚点，rules-6 变更档 |
| 7 | `public/schema/kernel/kernel_sidecar.schema.json` | D9=B lease 契约 1.0.0（s0601 + Geass + 人类）——**W4 仅公共落位，不前移；字段集由 W2 先冻结（临时契约 + `leaseSchemaRev`，O-2）** | 受保护契约面 |
| 8 | `test_reports/f36/**`（含 **`kernel_birth/`**） | 证据 + 出生证 | 证据域 |

> **cherry 参考资产改动授权登记（O-7）**：`OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json` 三处属 §4.2 参考资产定向改造范围。**本设计批不授权即不落代码**；B2 启动前须在 `note.md` ⑤ 与变更档中登记「人类授权原文 + 日期 + 改动清单」，未登记即禁止改动。

---

## 十三、风险与回滚

| 风险 | 缓解 | 回滚 |
|---|---|---|
| guard 把核拉成第二核 / 抢口 | 单实例 pidfile + 跨进程锁 + healthz 二次确认 + 口占保守跳过 | 停 guard；由人工按 STARTUP 手动拉起核 |
| guard 与实例竞态 | 锁内二次确认；实例 attach-only；sidecar pid 校验 | 关 guard；恢复旧 manager（代码回滚点） |
| `/T` 误杀 | **不整树杀**（N-9）：只对 sidecar 核验过的**同一 PID**、先精确单 PID、2s 后口仍占才受控 `/T`（D10=B）；`--stop` 不做 `/T` | 停自动重起，人工处置 |
| 配置路径切换导致 provider 丢失 | D8 单源 + `/config` 断言；B-07 验证 | 恢复 per-instance 注入（启动参数级回滚） |
| 看护失明被误判为健康 | freshness 红信号 + 器械自检 | 人工 `--status` 复核 |
| 资源超限 | spawn 门 + quiesce + RSS 观测 | 停 guard；释放实例 |

**回滚点**：B0 = 本设计件；B2 = 改前快照（`OpenCodeKernelManager.ts` / `start_dev.py` / 新增 guard 文件），实现批必须按 rules-6 写变更档并留快照。

---

## 十四、判定项与当前不可判定项

### 14.1 已判定（红）——静态可判定，不再列为不可判定（F3）

| # | 命题 | 判定 | 依据 / 复算 |
|---|---|---|---|
| **P-1** | `runtime_ports.json` 的 `ports.kernel` 在「共享核已在 4096 监听」时由 baseline 写入 **4097**（每次启动现算现写，**不是陈旧值**） | **已判定（红）** | `port_spectrum.json:40` `pick="free_scan"` → `resolveServicePort`（`portSpectrum.ts:163-174`）→ `pickFreePortSync` 跳过在监听口（`:146-160`）→ `resolveInstanceKernelPort` baseline 分支（`:231-234`，`:233`）→ `buildRuntimePorts` 的 `ports.kernel`（`:504-511`，`:509`）→ `index.ts:173` 写盘。**运行时采样一致**：`runtime_ports.json` kernel=4097 / 实际监听 4096（`live_state_20261020.txt` §1/§4） |
| **P-2** | **在共享核已在 4096 监听的前提下**，baseline attach-only（D4）在**未落 W8/D15** 时不可实现（baseline 端口恒 4097；若 4096 空闲则 baseline 取 4096，本命题不适用） | **已判定（红）** | `KERNEL_PORT = resolveManagedKernelPort()` 为模块级 const（`OpenCodeKernelManager.ts:61-62`）⇒ 在上述前提下 baseline 端口恒 4097 ⇒ `isHealthy()` 失败（`:505-507`）⇒ attach 不成立。**v3 补条件（N-7）**：前提不成立时不得套用本命题；**v5：D15 落地后本命题由 C-f36-6/9 取代**（不再以 free_scan 为语义） |
| **P-3** | `port_spectrum.json` 的 `kernel pick=free_scan` 与 D2=A（严格 4096）冲突 | **已判定（红）→ 已被 D15 取代** | 声明面与实现面矛盾（`port_spectrum.json` kernel `pick=free_scan` vs D2=A）；D2=A 已作废，D15 要求声明面改 **canonical-first + fallback policy**（A-10e/A-15/A-16 验证）。**历史判定保留，不再作为当前实现依据** |
| **P-4**（v5） | D15 下 `runtime_ports.json.kernel` 仍可能被旧写方写成 4097/null | **已判定（红，投影缺陷）** | 该错误**不再传导到消费方**（消费方只读 lease，C-f36-9/A-18/B-11）；但投影本身仍须修正（W8 写方 = lease 投影，不确定写 `null` + WARN） |

> **复算命令**（只读）：见 §1.5「复算命令」。**判据非恒真**：P-1 的 RED 侧 = 断言行 `kernel==4096`（应失败）。

### 14.2 当前不可判定项

1. **CG-C3 核死亡的精确机制**（job object / stdio 断管 / 树杀）未隔离验证；本设计不依赖该判定（独立 guard 使三种机制同时失效）。
2. **detached guard 由 start_dev 拉起时能否躲过 `/T` 树杀**——未验证；故 D1 推荐显式独立启动。
3. **`opencode serve` 在 stdout/stderr 重定向到文件 + detached 下的稳定性**——未实机验证（B2 首项验证）。
4. **核是否产生需要 `/T` 清理的长寿子进程**（plugin npm install / LSP）——未枚举；D10 采用「先精确、后核验 `/T`」。
5. **F4 reload 在共享 config 路径单一化后的实际生效面**（provider/model/agent 之外）——依赖 f31 部署与 B-07 实测。
6. **Cherry 侧 `KERNEL_PORT` 模块级常量**（`OpenCodeKernelManager.ts:61-62`）在 lease 换口场景下的动态性——**口已判定（`const` 只在模块加载求值一次）**；D15 要求改为**动态 lease 解析**，「改为动态解析后是否引入每请求开销」**未评估**（B2/B3 复测）。
7. **是否需要在开机/登录时自动启动 guard**（Windows 服务/启动项）——超出本支线，登记为运维项。
8. **guard 在 N=3~4 实例下的 healthz 负载**——理论轻量（5s×1），需 B-08 实测。
9. ~~`runtime_ports.json` 的写方在 guard 先启动时是否会写入错误值~~ → **已升为 §14.1 P-1「已判定（红）」**（原「预期写 4096」的假设被证伪：稳态写 4097）。原文保真：「**`runtime_ports.json` 的写方在 guard 先启动时是否会写入错误值**——需 B-01 采样确认（预期写解析后的 4096）。」
10. **D1~D14 的人类裁定**——**已回执**（D1/D4/D5/D8/D9 确认；D2/D14 由 D15 取代并已确认）；**C-f36-1 批准与审查 T3（本次交付前审查）仍待**。
11. **D15 canonical 归位**：回退到 4097 后 4096 释放时是否运行期主动迁移——**设计采用运行期不迁移、下次启动归位**（避免在飞会话换口）；验证待 B3。
12. **无 lease 且 canonical 被非核占用**时消费方只能显式错误（无法自行发现 4097）——错误可行动性待 B3 实测。

---

## 十五、请人类裁定（最小集）

| # | 问题 | 推荐 |
|---|---|---|
| D1 | guard 是否由显式独立 launcher 启动（而非 start_dev/Cherry 自动拉起）？ | **A 显式独立（已确认）** |
| D2 | 共享核是否严格固定 4096（占用即 fail-loud）？ | **已作废 → 由 D15 取代（已确认）** |
| **D14** | kernel 端口 pick 语义：固定 base / sidecar 权威 / 保留 free_scan？ | **已作废 → 由 D15 取代（已确认）** |
| **D15** | 规范端口优先 + 租约唯一权威 + 仅非核占用时**升序首个空闲回退（O-6）** + 消费方不扫描 | **已确认（2026-10-20）** |
| D4 | 基线实例是否也 attach-only（不再拥有核）？**依赖 W2 lease + W8（D15）** | **A 是（已确认）** |
| D5 | 自动重起是否有界？**人类已裁：5 快 + 37 慢 = 42 次有界，耗尽 quiesce + 持续告警** | **已确认（42 次）**（W-3 原文作废保真：旧问题「连续 5 次失败后 quiesce？」作废） |
| D8 | 是否改为「非 SI 共享同一份 config 路径 + F4 reload」？ | **A 是** |
| D9 | kernel sidecar 是否走 `public/schema/` + s0601 正式契约？ | **B 正式契约**（若优先速度可选 A + 债务登记） |

> 上述裁定完成后进入 B1（GN-004 + 人类 [V]），再按 W1-β 内核列车队列等待 f31 F4 部署窗后启动 B2。**本件不声称闭合。**

### 人类裁定回执（2026-10-20，v5 更新；v7 补出处 O-12）

- **裁定出处（O-12）**：**父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`**，裁定时间点 **2026-10-20 02:50 / 03:10 / 03:40**（分别对应：最小裁定集回执 / 决策呈裁说明成文 / D15 确认回执）。
- D1 = A（显式独立启动）；D8 = A（共享 config + F4 reload）；D9 = B（授权契约化）；cherry 三文件授权批准。
- **D2/D14 = 原选项均不批准 → D15 已确认**（规范端口优先 + **租约唯一权威** + **仅非核占用时 4096→4115 升序首个空闲回退（O-6）** + **消费方不扫描**）；正本 = `ledger/D15_canonical_lease_ports.md`；已并入 C-f36-6~10 / W8 / checklist。
- D4 = 基线固定 attach-only；**基线仅指 offset=0 dev-default**，不是全系统串行闸门；**MDLT 一律用 offset 实例**（A-21 机判）。
- D5 = 5 次连续 + 37 次每 5 分钟 = **42 次有界**；耗尽 quiesce + 持续告警；连续健康 10 分钟重置计数（A-20 机判）。
- **仍待**：GN-004 **审查 T3（本次交付前审查）**（v7，含 W-1~W-9 / O-1~O-14 处置）+ 人类 **C-f36-1 批准**。**本件不声称闭合。**

