# f36 · 人类裁定回执与 D15 端口方案（2026-10-20）

> **性质**：人类 2026-10-20 对 f36 B0 最小裁定集的正式回执 + 对 D2/D14 的替代方案（D15）。**D15 已于 2026-10-20 经人类正式确认**，本件转为 B0 设计件的**生效端口依据**（ledger），仍不声称支线闭合。
> **状态**：**D15 = 已确认（人类 2026-10-20）**；**批号 v7**（与四锚 + `B0_design.md` 同批号；v6 观察项 W-1~W-9 已并入，v7 呈裁前 O-1~O-14 已并入）。已并入 `spec.md`（C-f36-6~10）/ `checklist.md` / `tasks.md`（W8 改为 D15 实现）/ `topology.md`（W8 点级矩阵）/ `note.md`（裁定回执）/ `ledger/B0_design.md`。**实现仍未开始**（B2 等 f31 F4 部署窗）。
> **v6 修订（2026-10-20，D15 观察项修补；原文保留）**：①**W-1** §2.3 启动决策改为**全候选区间 4096→4115 先归属探测、再判空闲**（guard 重启 + lease 丢失 + 核活于回退口 → 收养，不 spawn 第二核）；②**W-2** §2.7 补 `resolveSharedKernelPort()` 残留消费方处置与两个测试文件；③**W-6** §2.4 canonical 单次探测加**身份谓词**；④**W-8** 统一窗口证据、契约名/kind、锁名与审查轮次命名；⑤**W-9** 仅影响 checklist/B0 的 A-20 机判。原文旧表述一律保留引文（作废保真）。
> **v7 修订（2026-10-20，O-1~O-14 文本补丁）**：①**O-1** §2.7 `start_dev` 静态判据改正则 + 三 token 零命中 + 红先证「改前命中 1」；②**O-2** §2.7 硬约束 5 改为**两段式**（W2 冻结临时字段集 → W4 仅公共落位，不前移）；③**O-5** §2.3/§2.4 所有权谓词指向 `B0_design.md` §4.9（字段级取法 + 三态矩阵）；④**O-6** 回退统一「**升序首个空闲**」，删「顺序 +1」；⑤**O-7** §四 退避统一 `[0,2,5,10,30]` 严格序列；⑥**O-8** §2.3/§2.6 有效 lease 下的**周期区间二核检测**；⑦**O-10** §2.2 审查轮次命名（D15 并入复审（非 T3）／审查 T3 = 本次交付前审查）；⑧**O-12** 依据行补裁定出处（父会话 + 时间）。**原文旧表述一律保留引文（作废保真）。**
> **依据**：人类原话（要点）：D1 显式独立启动；D2「均不批准……现在系统核端口会找空闲就是端口阻塞的鲁棒性设计」；D14 同理；D4「基线应该固定死……不能什么玩意都动不动就基线而导致整个 MDLT 方案变得非常阻塞、串行」；D5「前 5 次连续重试，后 37 次每 5 分钟再重试一次，共计有界尝试 42 次」；D8=A；D9=B + 授权契约化；cherry 三文件授权批准；**D15 确认口径 = 规范端口优先 + 租约唯一权威 + 仅非核占用时固定顺序回退 + 消费方不扫描**。
> **裁定出处（O-12）**：**父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`**；时间 **2026-10-20 02:50 / 03:10 / 03:40**（最小裁定集 / 呈裁说明 / D15 确认回执）。

---

## 一、裁定回执（逐项）

| # | 人类裁定 | 落地口径 |
|---|---|---|
| **D1** | **A 显式独立启动** | guard 由独立 launcher/runbook 启动；不挂 start_dev / Cherry 实例树；启动命令写入 STARTUP.md。 |
| **D2** | **A/B 均不批准（已由 D15 取代）** | 不采用「严格固定 4096 占用即失败」，也不采用原 B 的「free_scan 为主 + sidecar 事后权威」。**D15（已确认）：规范端口优先 + 租约 + 确定性回退 + 单一发现源**（见 §二）。 |
| **D14** | **均不批准（已由 D15 取代）** | 同上，D14 的 A/B/C 全部作废；端口解析语义统一由 D15 定义（不再保留 free_scan 作为多实例各自现算的规则）。 |
| **D4** | **基线固定死（attach-only）** | 「基线」**唯一指 offset=0 的 dev-default 实例**；基线固定为 attach-only、永不拥有/拉起核。**其余所有实例（offset N、SI、MDLT）都不是基线**，可并行，不得因「基线」语义被串行化（见 §三）。 |
| **D5** | **5 + 37 = 42 次有界重试** | 前 5 次连续快速重试；后 37 次每 5 分钟一次；总计 42 次。耗尽 → quiesce + 持续告警，等待人类处置（见 §四）。 |
| **D8** | **A 批准** | 非 SI 实例不注入 per-instance kernel config；统一共享配置路径 + F4 `POST /config/reload`。 |
| **D9** | **B 批准（授权契约化）** | sidecar 契约落 `public/schema/`，走 s0601 + Geass + 人类批准；TS 仅作投影。 |
| **cherry 三文件** | **授权批准** | `OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json` 定向改动授权；B2 变更档逐项留痕。 |

---

## 二、D15：规范端口优先 + 租约 + 确定性回退 + 单一发现源

### 2.1 要同时满足的两件事

1. **可预测**：任何消费方（桥、Cherry、start_dev、MDLT）问「核在哪」时，必须得到**唯一、经健康校验的地址**，不得各自现算、不得读到陈旧值。
2. **鲁棒**：4096 被占用时核仍能起来（保留现有 free_scan 的鲁棒性意图），且**不得**产生第二个核、不得静默漂移。

### 2.2 三层地址模型

| 层 | 名称 | 作用 | 谁写 | 谁读 |
|---|---|---|---|---|
| L0 | **规范端口 canonical = 4096** | 首选地址；`port_spectrum.json` 声明为 `preferred`（不是 `fixed`） | 静态声明 | 仅 guardian |
| L1 | **租约 lease**（OS 跨进程锁 + 原子写 `kernel_instance.json`；**契约名 `kernel_sidecar`，`kind:"kernel_lease"`**） | 唯一权威：`{leaseId, leaseSchemaRev, guardPid, pid, actualPort, canonicalPort, startedAt, configHash, adopted, fallback:{used,reason}, state, asOf}`（`leaseSchemaRev` = **W2 冻结的临时契约版本**，O-2；`asOf` 仅作核健康参考，**blind 判定唯一源 = guard heartbeat 文件**，见 OB-2） | 仅持锁 guardian | 所有消费方 |
| L2 | **候选/归属区间** 4096→4097→…→4115（**区间固定、升序遍历；选口 = 首个空闲**，O-6） | **guardian 内部**：先逐口做**归属探测**（本工程核 → 收养；非核占用 → 记候选；空闲 → 记候选；不可判定 → fail-closed），再按 canonical-first + **升序取首个空闲**选口；不对外暴露为规则 | guardian | 不对外暴露为规则 |

**命名统一（v6/W-8）**：**契约名 = `kernel_sidecar`**（schema 文件 `public/schema/kernel/kernel_sidecar.schema.json`）；**运行时实例文件 = `kernel_instance.json`**（`kind:"kernel_lease"`）；文档中说「sidecar」时一律指该 lease 实例文件，不再与契约名混用。锁名 = `test_reports/kernel_shared.lock`（**不带固定 4096**）。审查轮次统一写作 **「审查 T1 / 审查 T2 / 审查 T3」**（GN-004 独立审查轮次，**不是**宪法触发类型 T1/T2/T3）；列车统一写作 **「W1-β 内核列车」**。**轮次口径（v7/O-10）**：「**D15 并入复审（非 T3）**」= 对 v5 D15 并入面的**中间复审轮**（警示放行，W-1~W-9 来源，**不是 T3**）；「**审查 T3**」= **本次交付前审查**（对 v7 全量设计交付，待做）；**不得以「T3 已过」指代 D15 并入复审**。

**核心纪律**：**消费方永不扫描、永不自行计算端口**；只读 L1（健康校验后）。L2 只存在于 guardian 内部。

### 2.3 启动与自愈决策（guardian 持锁后）

```text
1. 取 OS 跨进程锁（单实例 guardian）。
2. 若 lease 存在且 pid 存活且 healthz OK → 直接 attach（不 spawn、不改端口）。
3. 若 lease 陈旧（pid 不存在/healthz 失败）→ 清理 lease，进入 4。
4. **全候选区间归属探测（W-1）**：对 4096→4115 **逐口**执行所有权谓词
   （**字段级取法与不可得三态矩阵 = `B0_design.md` §4.9，O-5**：可执行路径 + 配置根 + 环境指纹；healthz 200 仅作健康前提，不单独构成归属）：
   a. 发现「本工程核」且 healthz OK（**不论在 4096 还是回退口**）→ **收养（adopt）该口**
       并写 lease（adopted=true），不 spawn 第二个；guard 重启 + lease 丢失 + 核活于 4097
       ⇒ 收养 4097（不得跳过 4097 去 4098 spawn）。
   a-2. 发现「本工程核」但 healthz 失败 → **条件化**（2026-10-21 人类裁决 C-3-C，阈值 3）：
        **连续 3 次** healthz 失败（同一 `(port,pid)`）→ **reclaim**（精确停该 PID、清 lease、
        下一 poll 重建；不 spawn 第二核）；未满 3 次 → **fail_loud（保留现场，不杀、不删 lease）**
        并继续确认计数。healthz 恢复 / pid/端口变化 / ours 消失 → 计数清零。
        guard 重启计数清零（宁可少杀，不误杀）。
   b. 发现多个「本工程核」→ **异常**：不猜、不收养、不 spawn；报 `multi_kernel_anomaly`
      + 红信号，等人类（C-f36-10）。
   c. 无本工程核 → 判空闲：canonical 4096 空闲 → spawn 绑 4096（fallback.used=false）。
   d. canonical 被「非核进程」占用 → 按 **4096→4115 升序取首个空闲口**，spawn 并写 lease
      （fallback.used=true, reason=canonical_occupied_by_non_kernel, actualPort=N；O-6 唯一语义）。
   e. 被「无法判定的进程」占用 → 不 spawn；guardian 报 `undecidable` + 红信号，
      等待人类/下一次探测（fail-closed，不猜）。
   f. 全区间无空闲且无本工程核 → fail-loud / quiesce，不越界、不抢口。
5. 每次判定写结构化事件（U1/guard events）；`/healthz` 暴露 canonical/actual/fallback。
6. **运行期同谓词复检（O-8）**：持有效 lease 时每 12 个 poll（≈60s）做一次**单次 `netstat -ano`** 区间快照，
   对 `owner != lease.pid` 者跑同一谓词；判「本工程核」⇒ `multi_kernel_anomaly` 红信号（不杀/不收养/不改 lease）；
   判「非本工程」⇒ 仅记录；判「不可判定」⇒ WARN `undecidable_owner`（不升 anomaly）。细则 = `B0_design.md` §4.9.4。
```

> **W-1 原文作废保真**（v6 前旧表述）：「4. 探测 canonical 4096：a. 空闲 → spawn 核并绑 4096… b. 被『本工程核』占用… c. 被『非核进程』占用… d. 被『无法判定的进程』占用…」。**作废原因**：只探测 canonical 会漏掉「guard 重启 + lease 丢失 + 核仍活在回退口（如 4097）」——旧设计会跳过 4097 并在 4098 spawn 第二核。

- **可预测性**：不管端口是否回退，消费方读到的都是同一份 lease；lease 带 health 校验，不会读到陈旧 4097。
- **鲁棒性**：非核占用不再导致核起不来；陈旧租约自动回收；所有权谓词防止「认错核」。
- **W-1 不变式**：**归属探测覆盖整个 4096→4115**，且**先判归属、再判空闲**——只要区间内存在本工程核，就收养它（含回退口），**绝不因 lease 丢失而在更高口再 spawn 一个**。guard 重启场景由 A-22（通道 A）/ B-12（通道 B）钉死。
- **不做**：不因为 4096 被占就静默把 4097 当规范口写进 `runtime_ports`；`runtime_ports` 降为 lease 的只读投影。

### 2.4 消费方解析顺序（唯一规则）

```text
lease(kernel_instance.json；契约 kernel_sidecar) --健康校验(state=ready ∧ pid 活 ∧ healthz 200)--> 使用 actualPort
   └─ lease 缺失/校验失败 → 探测 canonical 4096（仅此一次；**必须附身份谓词**）
        ├─ healthz 200 ∧ 身份谓词命中（本工程核指纹）→ 使用 4096（临时地址；由 guardian 归位）
        ├─ healthz 200 但身份不可判定 → **不采用**（fail-closed；显式错误/absent）
        └─ 失败 → 显式错误（不得扫描、不得回退到 runtime_ports 的旧值）
```

- **W-6 身份谓词（v6；**操作化 = v7/O-5**）**：canonical 单次探测**不得只看 healthz**——必须同时满足「本工程核」指纹（可执行路径 + 配置根 + 环境指纹）。身份不可判定 ⇒ **不采用该口**，按 absent/显式错误处理（临时提示可说明「guard 未就绪，疑似核在 4096 但无法确认」），**不得把未知进程当核**。**三字段的跨进程取法与不可得时的三态判定矩阵 = `B0_design.md` §4.9.1~§4.9.3**（决定性否决优先；正向需 F1+ 且第二字段正向；全不可得 ⇒ 不可判定 fail-closed）。
- 上游显式 env 仅作**测试/编排覆盖**，且必须同时写入 lease（否则消费方仍以 lease 为准）。
- `start_dev.py` 的第四套解析（`resolve_live_shared_kernel_port`）降级为 **lease 的单源投影**：删除 `range(base, base+scan_limit)` 扫描与 `runtime_ports` 反向覆盖；不确定时不注入。
- `runtime_ports.json` 只写 lease 投影（`source:"lease"`），不再由各实例现算。

### 2.5 与 D2/D14 旧选项的关系

- D2=A（严格固定）被否：不牺牲鲁棒性。
- D2=B / D14=B 被否：不接受「先自由漂移、事后才权威」——D15 把权威前移到租约，并在 canonical 可用时**始终优先 canonical**。
- D14=C（保留各自 free_scan）被否：多实例各自现算是漂移根源。
- **D15 = 规范优先 + 租约唯一 + 确定性回退**；原 D2/D14 选项全部作废。

### 2.6 闭合判据（已并入 `checklist.md` C-f36-6~10）

| # | 判据 | 机判 |
|---|---|---|
| C-f36-6 | canonical 空闲时，核必绑 4096，lease.actualPort=4096 / canonicalPort=4096 / fallback.used=false | 端口 owner + lease 字段 |
| C-f36-7 | canonical 被**非核进程**占用时，核仍启动；guardian 按 4096→4115 **升序取首个空闲口**回退（O-6）；lease 记录 actualPort + `fallback:{used:true,reason:canonical_occupied_by_non_kernel}`；消费方只读 lease 即成功 | 占用前后对比 + lease 字段 + 消费方连通 |
| C-f36-8 | lease 存在但 pid 死亡 / healthz 失败 → guardian 回收租约并重建，不产生第二核；`leaseId` 变化。**含 guard 重启 + lease 丢失 + 核活于回退口（4097）→ 全区间归属探测收养，核数=1**（W-1） | 进程数 + owner 计数 + leaseId 前后 + `adopted/actualPort` |
| C-f36-9 | `runtime_ports.json` 被写错（4097 / null）时，消费方仍按 lease.actualPort 连通；投影错误不传导 | 篡改投影后仍连通 |
| C-f36-10 | 同一时刻最多 1 个核 + 1 个 guardian（跨进程锁）；所有权谓词不把非本工程进程误认成核（**§4.9 操作化 + 三态矩阵，O-5**）；**不可判定占用者 → fail-closed + `undecidable` 红信号；多个本工程核 → `multi_kernel_anomaly` 红信号**（W-6）；**持有效 lease 时由周期区间扫描检出第二核（O-8，A-19d）** | 进程/端口 owner 计数 + 锁持有 + `multi_kernel_anomaly` 事件 |

### 2.7 与 W8 的最终接口（D15 落地口径，已确认）

**职责切分**（W8 = 消费方与声明面；W2 = 租约写方/持有方）：

| 文件 / 组件 | D15 职责 | 归属 |
|---|---|---|
| `port_spectrum.json` | kernel 声明从 `pick:"free_scan"` 改为 **canonical-first**：`canonical:4096` + `fallback.order:"ascending"` / `fallback.scan_limit:20` / `fallback.only_when:"canonical_occupied_by_non_kernel"`；**不再声明「每实例现算」** | W8 |
| `portSpectrum.ts` | `resolveInstanceKernelPort()`（**baseline 与 offset 同一入口**）→ 读 lease + health 校验；lease 缺失/失效 → **仅探测 canonical 4096 一次（附身份谓词，W-6）**；仍失败 → 显式错误（不扫描、不读 runtime_ports 旧值）。**`resolveSharedKernelPort()` 残留消费方处置（W-2）**：删除或改为 lease 优先 + 健康/身份校验，不得继续「只读 runtime_ports 无健康校验」；`buildRuntimePorts().ports.kernel` = lease 投影（`null` + WARN 当不确定）。**兼改** `__tests__/portSpectrum.r8c.test.ts`（`:32-49` 的 4097 期望）与 `__tests__/OpenCodeKernelManager.u4b.test.ts`（`:113` 的 4097 期望）——旧期望随 D15 作废。 | W8 |
| `EurekaInstanceLauncher.ts` | **不是第二注入点**：`buildRegularSpawnEnv()` 已剔除 `EUREKA_KERNEL_PORT`（`INSTANCE_STATE_ENV_KEYS`）；但 `getInstanceInfo()` / `previewSpawn()` 仍经 `deps.sharedKernelPort()` → `resolveSharedKernelPort()` 显示旧投影。W8 修 `resolveSharedKernelPort` 后自动继承；在此之前显示值**仅供预览、不得作为寻址依据**（W-2）。 | W8（继承；无独立写面动作） |
| `start_dev.py` | `resolve_live_shared_kernel_port()` **降级为单源消费**：lease → canonical 一次 → absent；删除 `range(base, base+scan_limit)` 扫描与 runtime_ports 反向覆盖；lease 不可用且 canonical 不可用 ⇒ **不注入** `EUREKA_KERNEL_PORT`/`EUREKA_KERNEL_BASE_URL`；`EUREKA_KERNEL_PORT_SOURCE ∈ {lease, canonical, absent}`。**静态判据（O-1，v7 改正则）**：正则 **`range\(\s*base\s*,\s*base\s*\+\s*scan_limit`** 命中 0（**改前必须命中 1** 作红先证）；`scan_limit` / `base_fallback` / `SOURCE=scan` 三 token 零命中（大小写不敏感） | W8 |
| `OpenCodeKernelManager.ts` | `KERNEL_PORT` 模块级 const → **动态 lease 解析**（attach-only；lease 缺失 → canonical 一次 → fail-loud）；不再 spawn/kill 共享核 | W8 |
| `u0_http_bridge.py` / `u0_bridge_standalone.py` | bridge 的 `kernelBaseUrl` / kernel channel 解析改为 **lease 优先**（健康校验后）；不扫描；canonical 仅作 lease 缺失时的单次探测 | W8（**共享桥面 → 需跨支线协同**） |
| `u0_kernel_adapter.py` | `candidate_kernel_ports()` / 重锚候选改为 **lease 优先**；shared 不扫描；**SI 分支不变**（`base+offset` 独占） | W8 |
| `kernel_guardian.py` / `u0_kernel_standalone.py` | 持有跨进程锁；写 lease（唯一写方）+ **出生证 `test_reports/kernel_birth/<pid>.json`（O-5）**；**全候选区间 4096→4115 归属探测 + 收养（含回退口）** + 所有权谓词（§4.9 操作化） + **升序首个空闲回退（O-6）** + 陈旧租约回收 + **有效 lease 下的周期区间二核检测（O-8）** + 42 次有界重试（W-1/W-3） | W2 |
| `public/schema/kernel/kernel_sidecar.schema.json` | lease 契约 1.0.0（D9=B，s0601 + Geass + 人类） | W4 |

**统一解析顺序（消费方唯一规则，任何文件不得另立）**：

```text
lease(健康校验: state=ready ∧ pid 活 ∧ healthz 200)
  ├─ 命中 → 使用 lease.actualPort
  └─ 缺失/失效 → 探测 canonical 4096（仅此一次；附身份谓词）
       ├─ 命中（healthz 200 ∧ 本工程核指纹）→ 使用 4096（不写 lease；由 guardian 归位）
       ├─ healthz 200 但身份不可判定 → 不采用（fail-closed；absent/显式错误）
       └─ 失败 → 显式错误 / absent（不扫描、不猜、不读 runtime_ports 旧值）
```

**硬约束（D15 确认后生效；v6 补 W-1/W-6）**：

1. **唯一写方**：lease 只由持锁 guardian 写；实例/桥/start_dev 只读。`runtime_ports.json` 降为 lease 的**只读投影**。
2. **唯一回退者**：**升序首个空闲**（4096→4115）的回退只存在于 guardian；消费方无任何扫描分支（正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit` 命中 0；三 token 零命中，O-1）。
3. **回退触发条件唯一**：仅 canonical 被**非核进程**占用。**归属探测覆盖整个候选区间**：被本工程核占用（含回退口）且无有效 lease → 收养 + 写 lease；**不可判定进程** → fail-closed（不 spawn，报 `undecidable` 红信号）；**多个本工程核** → `multi_kernel_anomaly`，不收养、不 spawn。**持有效 lease 期间**由周期区间扫描复检（每 12 poll ≈60s，O-8）：发现第二个本工程核 ⇒ `multi_kernel_anomaly`（不杀/不收养/不改 lease）。
4. **单核单 guard**：跨进程锁 + pidfile；锁不成立即拒绝启动（不产生第二核）。
5. **契约先行 —— 两段式（v7/O-2 写死，消除「W4 前移」歧义）**：①**W2 冻结 lease 字段集（临时契约）**——字段集 = §2.2 L1 + `leaseSchemaRev`；冻结后 **W2（写方）与 W8（消费方）可在不落 `public/` 的前提下联调**；②**W4 仅做公共落位**——把已冻结字段集镜像为 `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0（s0601 + Geass + 人类）；③**W4 不前移**（不得排在 W2/W8 之前），**也不得以「W4 未落位」阻断 W8 联调**（以临时契约为准，债务在 B2 变更档登记）；④W4 落位后字段集变更须走 s0601 版本推进；**临时契约与正式契约不一致 ⇒ W4 审查阻断**。**原文作废保真**（v6 硬约束 5）：「lease schema 未落（D9=B 的 s0601）不得把 lease 作为跨进程契约消费；B2 顺序 = W2 lease writer/契约 → W8 消费方联调。」
6. **canonical 单次探测必须附身份谓词（W-6）**：healthz 200 不足以采用；身份不可判定 ⇒ 不采用。

---

## 三、D4 语义钉死：什么是「基线」，什么不是

| 项 | 定义 |
|---|---|
| **基线（baseline）** | **唯一指 offset=0 的 dev-default 实例**（人类日常交互用）。基线 = **attach-only**：只接入 lease 指向的核，**永不 spawn/拥有核**。 |
| **非基线实例** | 所有 offset N 实例、自迭代（SI）实例、MDLT 实例。它们**不是基线**，彼此可并行；不得套用基线的「固定/串行」语义。 |
| **MDLT 纪律** | MDLT 一律使用 **offset 实例**（各自端口谱偏移），**不得以基线作为默认执行载体**；基线只做人类交互与最终观感验证。 |
| **禁止** | 把「基线固定」解释为「所有测试都排队等基线」；把任一 offset 实例称作「基线」；让基线的启停成为 MDLT 的前置门。 |
| **资源** | 多开默认按 §4.15；真阻塞口径仅端口/内存/共享面，不以「基线在场」判阻塞。 |

> 一句话：**基线是「一个固定的人类交互席位」，不是「全系统的串行闸门」。**

---

## 四、D5 细化：5 + 37 = 42 次有界重试

| 阶段 | 次数 | 间隔 | 说明 |
|---|---|---|---|
| 快重试 | **5** | **严格序列 `[0,2,5,10,30]` 秒**（O-7：按序取、不指数、不重算） | 「连续重试」，覆盖瞬时崩溃/端口释放抖动 |
| 慢重试 | **37** | 每次间隔 **5 分钟** | 覆盖较长的外部占用/依赖恢复 |
| **合计** | **42** | — | 耗尽 → **quiesce + 持续告警**，停止自动重试，等待人类 |

- **计数重置**：核连续健康 **10 分钟**后，重试计数归零（避免长期运行累积）。
- **告警**：每次失败写结构化事件；第 42 次后 `/healthz` 标 `quiesced=true`，UI/日志持续显示。
- **人类恢复**：人类修复后可通过 launcher 的 `--reset`（或重启 guardian）重新计数。
- **与 F34 的一致性**：42 与 F34 根起搏上限同数，便于统一心智模型；但两者语义独立（此处 = 核重启次数）。

---

## 五、D9 契约化范围（B 批准）

- 新契约：`public/schema/kernel/kernel_sidecar.schema.json`（1.0.0，新增），字段 = §2.2 L1；走 s0601 + Geass + 人类批准。
- TS 侧仅投影（cherry `kernelSidecar.ts` / Python 读取端），以契约测试钉一致性（样例双通过 + 非法双拒绝）。
- `public/schema` 写入仍只经 Geass；本设计不直接写。

---

## 六、已确认结论 / 下一步

1. **D15 已确认（人类 2026-10-20）**：正式并入四锚（`spec.md` C-f36-6~10 / `checklist.md` 机判 / `tasks.md` W8 / `topology.md` 点级矩阵 / `note.md` 回执 / `ledger/B0_design.md`），并作为 **B2 端口实现依据**；**v6 观察项 W-1~W-9 已并入**（全区间收养 / 残留消费方 / 身份谓词 / 命名统一 / A-20 机判）；**v7 呈裁前观察项 O-1~O-14 已并入**（正则判据 + 三 token 零命中 / 契约两段式 / 谓词操作化 + 三态矩阵 / 升序首个空闲 / 严格退避序列 / 运行期二核检测 / 轮次命名 / 裁定出处）。
2. **B2 前 3 项观察（OB-1/OB-2/OB-3）文本补丁已落**（见 `ledger/B0_design.md` §9.4）：
   - **OB-1**：A-10e（start_dev 侧静态/动态判据：无 `range(base, base+scan_limit)`、`EUREKA_KERNEL_PORT_SOURCE` 值域、sidecar 不可用时不注入）+ 红先证；
   - **OB-2**：freshness `asOf` 唯一源钉死（guard heartbeat 文件；`sidecar.asOf` 仅核健康参考）+ A-11 边界 `d==2×/3×`；
   - **OB-3**：改写为 D15 的**回退/收养失败面与代价**（D2=B 旧路径代价已不适用）。
3. **W1-β 内核列车队列**：不构建、不重启核/桥，等 f31 F4 部署窗；B2-0 前置 RED 不依赖该窗口。
4. cherry 三文件授权已获；**新增 D15 消费方写面**（`u0_http_bridge.py` / `u0_kernel_adapter.py` / `u0_bridge_standalone.py`）属本工程自建 `模块0`，仍需跨支线协同（桥为共享面）与 rules-6 变更档。

> 本件不声称支线闭合；D15 作为端口实现依据已生效，实现与验证仍待 B2~B4。
