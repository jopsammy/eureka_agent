# 叶-1：历史裁决考古 —— 「核 / 桥 自我复活鲁棒性」原始裁决

> 产出者：叶-1（只读考古）。基线 = `test_reports/guardian_audit/_baseline_contract.md` v1（2026-11-20 冻结）。
> 边界遵守：零 kill / 零启动 / 零改工程文件；唯一写入 = 本文件。
> 词表：`L-SCRIPT`（start_dev 内看护）/ `L-GUARD`（独立 guardian 进程）/ `L-INNER`（组件内置自愈）/ `L-ATTACH`（仅寻址，非复活层）。
> 证据分级：【已证实】附 `file:line` 或逐字原文；【推断】由已证实事实推出；【当前不可判定】证据缺失。

## 三段交接

- **(1) 工程过程**：读基线 → 检索 ANCHORSHISTORY / f36 全目录 / f21 / s5-finalization / `.trae/documents` 关键词 → 逐条回溯原始裁决原文与上下文 → 交叉比对转述口径。
- **(2) 交接状态**：本叶 = `已闭合`（产物 = 本文；遗留判断见 §D，其中 2 项须中层转交叶-2/3/4 或人类）。
- **(3) 最终结果**：6 条裁决主表 + 演进时间线；核心结论 = **核的复活 = L-GUARD（2026-10-19 立项 + 2026-10-20 D1/D5）；桥的复活 = L-GUARD（2026-10-08 方案 (b)）**；但「核 = f36 D15」是**转述混淆**（D15 原文只裁端口模型，不含复活承载层）。两裁决原文覆盖对象均为**旧核 opencode 4096 / U0 桥 8770**，文本未提 prokaryon。

---

## §A 裁决主表

| # | 裁决日期 | 裁决人 / 批准人 | 原文关键句（逐字） | 落点文件:行 | 指定承载层 | 覆盖对象 |
|---|---|---|---|---|---|---|
| **K-0** | 2026-09-28（状态事实，非新裁决） | —（E17 批记录） | 「核有 ensureReady 按需重启先例，桥无任何等价机制」 | `bridge_guardian.py:2-5`（E17 = start_dev 的桥 spawn 配套模块）；`.trae/documents/20260928_模块0_E17桥守护与并发韧性.md:44-45` | 核 = **L-SCRIPT**〔归类〕（实例/Cherry 主进程内按需 `ensureReady`，随树生灭）；桥 = 无 | `OBJ-KERNEL-OPENCODE` / `OBJ-BRIDGE` |
| **K-1** | **2026-10-19**（f36 立项裁决） | **人类** | 「修复 = **让核像桥一样独立看护**（脱离任一实例树）。**另立基建支线；立完直接加入 W1-β**。」 | `.trae/specs/f36-kernel-independence/spec.md:5`；`note.md:12`；`.trae/specs/f34-subagent-hang-guard/spec.md:108`（决策⑤）；`.trae/documents/20261019_模块0_W1β_F34F27整体规划.md:27` | **L-GUARD**（原文「像桥一样独立看护」，层形态由 K-2 钉死） | 共享核 4096（`OBJ-KERNEL-OPENCODE`） |
| **K-2** | **2026-10-20** 02:50–03:40 | **人类**（父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`） | **D1=A**「**A（推荐）显式独立启动**：像桥一样，由 runbook/运维命令单独启动，**不挂在任何实例上**。」（并否决 B `start_dev` 自动拉起、C Cherry 主进程拉起） | `.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md:7,8,16`；`.trae/documents/20261020_模块0_f36决策呈裁说明.md:13,32-37` | **L-GUARD**（显式排除 L-SCRIPT 与「Cherry 内」） | `OBJ-KERNEL-OPENCODE`（opencode serve 4096 段） |
| **K-3** | **2026-10-20** | **人类** | **D5**「前 5 次连续重试，后 37 次每 5 分钟再重试一次，**共计有界尝试 42 次**」；耗尽 → quiesce + 持续告警 | `.../ledger/D15_canonical_lease_ports.md:7,20,167-178`；`.../f36决策呈裁说明.md:70-77` | **L-GUARD 的执行语义**（guardian 内 42 次有界 respawn；非 L-INNER、非 L-SCRIPT） | `OBJ-KERNEL-OPENCODE` |
| **K-4** | **2026-10-20** | **人类** | 「**人类批准 C-f36-1**（f36 设计方案）+ **W1-β 独立推进**（不再等 W1 主线 T2 队列）。」 | `.trae/specs/f36-kernel-independence/tasks.md:228-232`；`.trae/documents/20261024_模块0_f36_W6W7集成收口.md:117` | （批准设计，非独立层裁决；层由 K-1/K-2/K-3 定） | `OBJ-KERNEL-OPENCODE` |
| **B-1** | 2026-09-28（事故定性 + 落地，非「鲁棒性」裁决原文） | 人类定性事故；F13/T9-H 批落地 | 「全仓无桥的进程守护/自动重启（核有 ensureReady 按需重启先例，桥无任何等价机制…）」→ 新增 `BridgeGuardian`（`threading.Thread(daemon=True)`） | `.trae/documents/20260928_模块0_E17桥守护与并发韧性.md:29-33,44-45`；`bridge_guardian.py:2-15` | **L-SCRIPT**〔归类〕（`start_dev` 进程内守护线程，随宿主退出） | `OBJ-BRIDGE`（8770） |
| **B-2** | **2026-10-03 裁决「乙+」**（实现 2026-10-04） | **人类** | 「方向（人类 2026-10-03 裁决「乙+」）：桥自愈从「起桥方 A 的进程内守护线程」**外置为与实例无关的共享资源守护**——任一幸存实例检测到共享桥消失 → 按共享语义重起桥」 | `.trae/documents/20261004_模块0_多开共享桥自愈.md:14-16`；实现 `:41-48`；**明确否决独立 detached 守护** `:51` | **L-SCRIPT**〔归类〕（外置的是「守护归属」→ 任一幸存实例；**仍是 start_dev 内进程内 supervisor 线程**） | `OBJ-BRIDGE`（8770，shared 模式） |
| **B-3** | **2026-10-08** | **F20×F21 支线共识**（episode B §11.1 7/7 ✅）；人类 2026-10-08 指令授权 W10 追加批；入册 AGENTS 经 H4 人类批准 | 「**9.2-3（共享桥生命周期）：采纳 (b) 独立桥看护**。F21 承接实施……实现 = 桥进程**脱离任一 start_dev 树**（**独立 launcher + 自动重启看护** + sidecar 登记保持实例发现链）」 | `.trae/documents/20261008_模块0_F21F20_多开共存与清场纪律协同.md:63-67,135,167-170,203`；`.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md:20-21,31,65-72`；`AGENTS.md:453` | **L-GUARD**（`u0_bridge_standalone.py` 独立常驻 launcher + `SharedBridgeSupervisor` + guard pidfile + 跨进程锁） | `OBJ-BRIDGE`（8770） |

> **层归属判定说明（L-ATTACH 排除）**：两裁决都指定「看护进程负责拉起/重启」，消费方（Cherry / start_dev / 桥）「只读 lease / sidecar」= 纯寻址。故复活承载层不含 `L-ATTACH`；`L-INNER` 均未被选择（K-2 明确否决把 guard 绑回实例，桥侧亦复用外部 supervisor 而非桥内置自愈）。
> **层列口径**：K-1 / K-2 / B-3 的层是**原文直接写明**（「独立」「脱离任一实例树」「不挂 start_dev / Cherry」）；K-0 / B-1 / B-2 的层由本叶按基线词表**归类**（〔归类〕），依据是其载体仍在 `start_dev`/Cherry 进程内（`bridge_guardian.py:2`「start_dev.py 的桥 spawn 配套模块」；`daemon=True` 线程随宿主退出）。

---

## §B 裁决原文上下文摘录（逐字，≥3 行）

### B.1 核：2026-10-19 立项（K-1）

`.trae/specs/f36-kernel-independence/spec.md:5`：

```
> **立项依据**：人类 2026-10-19 裁决——dev-抢问题 C 类**根因**：offset 实例的 electron 树**托管共享核 4096**，停任一实例整树**连带杀共享核 + 桥 8770**（f24 CG-C3 实证）。**修复 = 让核像桥一样独立看护**（脱离任一实例树）。**另立基建支线；立完直接加入 W1-β**。
```

同源记录（交叉印证，非另一裁决）：

- `.trae/specs/f36-kernel-independence/note.md:12`：「人类 2026-10-19 立项：dev-抢问题 C 类根因 = ……→ 修复 = 让核像桥一样独立看护；另立基建支线 f36，加入 W1-β。」
- `.trae/specs/f34-subagent-hang-guard/spec.md:108`：「**人类决策（2026-10-19）**：……⑤**另立 `f36` 基建支线**（核独立看护，加入 W1-β）……」
- `.trae/documents/20261019_模块0_W1β_F34F27整体规划.md:27`：「f36（核独立看护 · 2026-10-19 新立）｜停任一 offset 实例**不连带杀**共享核 4096 / 桥 8770（dev-抢 C 类根因）｜**独立看护（类比桥「方案 b」）**；加入 W1-β（人类 2026-10-19 裁）」

> 关键：立项裁决只定「像桥一样独立看护」，**未指定进程形态**；形态由 2026-10-20 D1 钉死。

### B.2 核：D1=A —— 谁启动 guard（K-2）

`.trae/documents/20261020_模块0_f36决策呈裁说明.md:28-37`（呈裁原文）：

```
## 一、D1：谁来启动「核看护进程」？

- **问题**：新增一个看护进程（guard），它负责拉起核、探活、重启。谁启动它？
- **现在**：没有 guard；核由 Cherry 主进程当子进程拉起。
- **选项**：
  - **A（推荐）显式独立启动**：像桥一样，由 runbook/运维命令单独启动，不挂在任何实例上。
  - B `start_dev` 自动拉起：方便，但「停实例会不会连带杀 guard」还没验证，风险高。
  - C Cherry 主进程拉起：等于把 guard 又绑回实例，失去独立性。
- **推荐 A 的理由**：只有 A 能保证「停实例不连带杀 guard」，且能独立验证/回滚。
```

裁定回执（`.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md:14-16`）：

```
| # | 人类裁定 | 落地口径 |
|---|---|---|
| **D1** | **A 显式独立启动** | guard 由独立 launcher/runbook 启动；不挂 start_dev / Cherry 实例树；启动命令写入 STARTUP.md。 |
```

> L-GUARD 判据 = 「不挂 start_dev / Cherry 实例树」句。同文件 `:8` 记录裁定出处：父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`，2026-10-20 02:50 / 03:10 / 03:40。
> 运行面证据（现行）：`STARTUP.md:19`「f36 D15 起由独立 kernel guardian 拉起/看护……guard 是租约（`kernel_instance.json`）的**唯一写方**」；`:41`「kernel guardian（独立常驻；由它拉起/看护核，不是 Cherry/start_dev）」。

### B.3 核：D5=42 次有界重试（K-3）

`D15_canonical_lease_ports.md:167-178`：

```
## 四、D5 细化：5 + 37 = 42 次有界重试

| 阶段 | 次数 | 间隔 | 说明 |
|---|---|---|---|
| 快重试 | **5** | **严格序列 `[0,2,5,10,30]` 秒**（O-7：按序取、不指数、不重算） | 「连续重试」，覆盖瞬时崩溃/端口释放抖动 |
| 慢重试 | **37** | 每次间隔 **5 分钟** | 覆盖较长的外部占用/依赖恢复 |
| **合计** | **42** | — | 耗尽 → **quiesce + 持续告警**，停止自动重试，等待人类 |
```

`D15_canonical_lease_ports.md:7`（人类原话要点）：「D5『前 5 次连续重试，后 37 次每 5 分钟再重试一次，共计有界尝试 42 次』」。
相关旁证（guard 缺席不杀核）：`STARTUP.md:80`「**看护失明**：guard 缺席/心跳 `stale_warn`/`blind` 时核仍可用（D7=A），但重启语义不可依赖」。

### B.4 核：**D15 原文不是复活裁决**（纠偏关键）

`D15_canonical_lease_ports.md:1-8`（标题与状态，逐字）：

```
# f36 · 人类裁定回执与 D15 端口方案（2026-10-20）

> **性质**：人类 2026-10-20 对 f36 B0 最小裁定集的正式回执 + 对 D2/D14 的替代方案（D15）。**D15 已于 2026-10-20 经人类正式确认**，本件转为 B0 设计件的**生效端口依据**（ledger），仍不声称支线闭合。
```

`D15_canonical_lease_ports.md:17`（D2 行）：

```
| **D2** | **A/B 均不批准（已由 D15 取代）** | 不采用「严格固定 4096 占用即失败」，也不采用原 B 的「free_scan 为主 + sidecar 事后权威」。**D15（已确认）：规范端口优先 + 租约 + 确定性回退 + 单一发现源**（见 §二）。 |
```

> ⇒ D15 = 端口解析模型；复活承载层在 **D1（谁启动）** 与 **D5（重启多少次）**。`STARTUP.md:28` 标题「共享核独立看护（f36 D15，2026-10-20）」是**合并转述**，把「D15 端口方案」与「f36 独立看护」压成一名（见 §D-1）。

### B.5 桥：2026-09-28 最早机制（B-1）

`.trae/documents/20260928_模块0_E17桥守护与并发韧性.md:29-33`：

```
- 2026-09-28 18:41:14 起，U0 桥接进程（BRG，8770）进程级死亡且无人恢复：
  - 黑盒导出包 `blackbox_20260928_190508/`：链位 3 桥 BRG=FAILED（README.txt L14）、chainLine=broken（L10）、channelAlive=false（L49）、U0-U6 全部 tcp_refused、治理口 tcp_refused。
  - `modules/模块0_核适配层/data/logs/bridge.log` 末行 `2026-09-28 18:41:14,294`（普通 200 访问行，非 Traceback），此后零写入——至本批探针时刻（20:06:36）**死亡状态持续 ≥85 分钟，宿主 start_dev 仍活着但无任何重启动作**。
```

同文 `:44-45`：

```
| D1 | 桥 stdout/stderr 全部 DEVNULL——崩溃 traceback 与退出码现场必然丢失 | [start_dev.py:151](../../../start_dev.py#L151)（`stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT`）；全脚本无 `bridge.poll()/wait()` 读退出码 |
| D2 | 全仓无桥的进程守护/自动重启（核有 ensureReady 按需重启先例，桥无任何等价机制；TS 侧无任何消费方会拉起桥） | [start_dev.py:191-199](../../../start_dev.py#L191-L199)（主线程 `dev.wait()` 阻塞，桥不被看护）；对照核先例 [OpenCodeKernelManager.ts:365-369](../../../cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts#L365-L369) |
```

`bridge_guardian.py:2-5`（模块 docstring）：

```
"""桥进程守护（E17 / T9-H·H.2 落地批，2026-09-28）——start_dev.py 的桥 spawn 配套模块。

设计档（冻结）：.trae/documents/f13-infra-sweep/evidence/T9H/h1_recon.md §2.2
变更档：.trae/documents/20260928_模块0_E17桥守护与并发韧性.md
```

### B.6 桥：2026-10-03「乙+」外置为共享守护（B-2，**仍是进程内**）

`.trae/documents/20261004_模块0_多开共享桥自愈.md:14-16`：

```
> 任务：F14d/SB8/L3 · U-4b 乙+ 批1 —— 多开共享桥「自愈外置」（解决「A 关 → B 失明」）。
> 方向（人类 2026-10-03 裁决「乙+」）：桥自愈从「起桥方 A 的进程内守护线程」**外置为与实例无关的共享资源守护**——任一幸存实例检测到共享桥消失 → 按共享语义重起桥；**重起的桥指向本实例的核**（普通多开核数据同源，会话全在）。
```

同文 `:50-52`（**否决独立进程**，与 B-3 形成方向反转，见 §D-2）：

```
### 替代方案与否决理由
- **独立 detached 守护进程**：否决——独立守护无法在重起时得知「哪个核还活着」，会指向已死的核（乙+ 明确要求「重起桥指向本实例核」）；且需额外生命周期管理。
- **沿用 handle-based `BridgeGuardian` 跨实例接管桥**：否决——handle-based 守护持有自己 spawn 的桥句柄，桥被他实例重起后无法 adopt 新进程句柄（无法 `proc.wait` 新桥），会反复误判死亡。故共享场景必须 health-based 检测。
```

### B.7 桥：2026-10-08 方案 (b) 独立桥看护（B-3）

`20261008_模块0_F21F20_多开共存与清场纪律协同.md:63-67`（议案三选项）：

```
### 3.3 共享桥生命周期（三选项，请表态或呈裁）
- (a) 保持现状 + **下线前协同通告**（最轻）；
- (b) **独立桥看护**：桥作为共享基础设施脱离任一栈的 start_dev 树（F21 侧有 bridge_guardian/sidecar 经验可承载）；
- (c) 每栈自桥（需端口谱扩桥口；评估成本高）。
- F21 倾向 (b) 或 (a)；请 F20 表态，未决呈人类。
```

同文 `:135`（F20 表态，含回退条件）：

```
3. **共享桥生命周期（3.3）**：**表态 = 倾向 (b) 独立桥看护**（桥脱离任一 start_dev 树，作共享基础设施；F21 有 bridge_guardian/sidecar 经验），**回退 (a)**（保持现状 + 下线前协同通告）。理由：F20 需重载 dev 装载新码，桥随栈生灭会反复连带 F21（E3）。(b) 根治。**无论 a/b，F20 重载前必先协同通告**。
```

同文 `:167-170`（F21 采纳与实现/过渡/回退）：

```
- **9.2-3（共享桥生命周期）**：**采纳 (b) 独立桥看护**。F21 承接实施（桥容量域所有者）：
  - 实现 = 桥进程脱离任一 start_dev 树（独立 launcher + 自动重启看护 + sidecar 登记保持实例发现链）；复用 F21 bridge_guardian/sidecar 既有经验。
  - 过渡 = **受控单目标重载**（精确杀桥 PID，非树杀；不含他方进程）→ 独立看护拉起新桥 8770 → 各栈重连；过渡前经协同通告约定窗口；回退 (a)。
  - F20「无论 a/b 重载前必先协同通告」承诺 = 互认对称义务（F21 重载亦通告）。
```

同文 `:203`（共识表行）：「| 3.3 | 桥生命周期 | 倾向 (b)；回退 (a)；重载前通告 | 采纳 (b)；F21 承接实施 + 过渡方案 | ✅（方向；(b) 过渡细节待 ack） |」

落地档 `.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md:65-72`：

```
**③ 独立桥看护（(b) 方案实施，本批静态+mock；live 过渡延协同窗口）**

- 新增 `modules/模块0_核适配层/u0_bridge_standalone.py`（独立 launcher + 自动重启看护 + sidecar 登记）：
  - **复用** `bridge_guardian.SharedBridgeSupervisor`（healthz 判活 / 跨进程文件锁互斥重起 / sidecar 陈旧清理与收养修正 / 探活窗口）——不重造；
  - **env 消毒**：构造 bridge 子进程 env 时剔除实例偏移族键（…）……**保 dev-default sidecar 发现链**；
  - **guard pidfile**（`test_reports/bridge_standalone_guard.json`）+ `--status` / `--stop`（精确单 PID：taskkill `/PID` 不 `/T`…）；
  - **miss_threshold=2**（默认）：竞速数学上先于各栈 supervisor 的 3 连失阈值……
```

规则侧沉淀 `AGENTS.md:453`：

```
- **桥生命周期（方案 (b) 独立桥看护）**：桥脱离任一 `start_dev` 树（独立 launcher `u0_bridge_standalone.py` + 自动重启 + sidecar 登记；过渡 = 精确单 PID 受控重载 + 协同通告窗口；回退 (a)；runbook = W10-5 档）——桥不再随任一栈生灭连带全体 attach 实例（episode B §10.2-3 共识）。
```

**方案 (a) 与 (b) 的差别（原文）**：(a) = 「保持现状 + 下线前协同通告」；现状 = 桥由 `start_dev` 树持有（`20261008_模块0_桥backlog与独立看护收敛.md:31`：「8770 由 F20 `start_dev` 树持有（现 pid 32320）」）。(b) = 桥进程脱离任一 `start_dev` 树。
**回退条件（原文）**：(b) → 回退 (a)（episode B `:135`、`:169`）；(c) 改太大 → 回退 (a)（`:99`）；运维回退路径 = 「停 guard → 停桥 → 栈内 start_dev 重起」（W10-5 档 `:112`；`AGENTS.md:453`「回退 (a)」）。

---

## §C 裁决演进时间线（含是否被取代 / 继承）

```
2026-09-28  E17：桥无守护事故 → start_dev 内 BridgeGuardian（L-SCRIPT）
            └ 同时记录：核 = Cherry ensureReady 按需拉起（L-SCRIPT 性质，实例拥有）
2026-10-03  人类裁决「乙+」→ 2026-10-04 U-4b：SharedBridgeSupervisor 外置为「任一幸存实例」共享守护
            └ 仍 L-SCRIPT（进程内 supervisor 线程）；**明确否决独立 detached 守护进程**
2026-10-08  F20×F21 episode B §9.2-3 / §10.2 → W10-5：方案 (b) 独立桥看护
            └ L-GUARD（u0_bridge_standalone.py）；**方向反转 B-2 的否决**（见 §D-2）
2026-10-17  S5W1 波次启动：按 W10-5 (b) 恢复独立桥看护（guard pid 21980 / bridge pid 13200）
2026-10-19  人类立项 f36：核「像桥一样独立看护」（K-1）——**继承桥 (b) 范式**
2026-10-20  D1=A → L-GUARD（K-2）；D5=42 → 有界 respawn（K-3）；C-f36-1 批准（K-4）
            └ 核侧复活层 = 由 L-SCRIPT（Cherry ensureReady）**被取代**为 L-GUARD
2026-10-24  f36 W6/W7 集成收口（引用 C-f36-1 批准 2026-10-20）
2026-11-11  R17 桥槽位解耦：同一 u0_http_bridge.py 改造，明示「独立看护 (b) 语义不变」
2026-11-16  U-31：kernel_guardian 健康判定修复（探测窗口/判据），**不改复活承载层**
2026-11-17  默认核后端改为 prokaryon 23336（STARTUP.md:21-24）——历史裁决文本未覆盖（见 §D-3）
2026-11-20  current-note：prokaryon 无看护 / lease 无 TTL / 全仓无 prokaryon watchdog（运行态事实，交叶-2/3/4）
```

**取代 / 继承关系**：

| 前驱 | 后继 | 关系 | 依据 |
|---|---|---|---|
| K-0 核 `ensureReady`（Cherry 内） | K-1/K-2（L-GUARD） | **被取代**（实例拥有 → 独立 guard） | `f36决策呈裁说明.md:31,34-35`；`spec.md:5` |
| B-1 E17 in-process `BridgeGuardian` | B-2 `SharedBridgeSupervisor` | **被取代**（单实例 → 任一幸存实例） | `20261004…:14-16` |
| B-2（L-SCRIPT） | B-3 方案 (b)（L-GUARD） | **被取代**（且反转 B-2 的「否决独立进程」） | episode B `:167-169`；W10-5 `:65-72` |
| B-3 方案 (b) | R17 / F3-A 后的桥（同一 `u0_http_bridge.py`） | **继承**（语义不变） | R17 变更档 `:19,46`；`ANCHORSHISTORY.md:215`「backlog/独立看护 (b) 语义不变」 |
| K-1~K-4（opencode 4096） | prokaryon 23336（2026-11-17 起默认） | **文本未覆盖**（无继承也无取代声明） | `STARTUP.md:21-24`；`spec.md:5` 只写「共享核 4096」 |

---

## §D 冲突与不确定项

### D-1【已证实】「核 = f36 D15」是把两件事压成一个名字（转述混淆）

- D15 原文性质 = 「人类 2026-10-20 对 f36 B0 最小裁定集的正式回执 + **对 D2/D14 的替代方案（D15）**」，内容 = 「规范端口优先 + 租约 + 确定性回退 + 单一发现源」（`ledger/D15_canonical_lease_ports.md:1-3,17`）。
- 复活承载层在 **D1**（「guard 由独立 launcher/runbook 启动；不挂 start_dev / Cherry 实例树」，`:16`）与 **D5**（42 次有界，`:20`）。
- 冲突转述：`STARTUP.md:13,19,28,233` 与 `cherry-studio-v1.9/out-offset-*/main/index.js:5159` 注释均以「f36 D15」统称「共享核独立看护」。**含义上不错（D15 与 D1/D5 同批裁定），但若据「D15」去找复活承载层会找错文档**——复活语义只在 D1/D5。

### D-2【已证实原文并存 / 【推断】解释】桥的方向反转

- 2026-10-03 乙+ 原文**否决「独立 detached 守护进程」**，理由 = 「独立守护无法在重起时得知『哪个核还活着』，会指向已死的核」（`20261004…:51`）。
- 2026-10-08 方案 (b) 却采纳独立看护（`episode B:167-169`）。
- 两原文并存、无一条文档显式回收 2026-10-03 的否决理由 ⇒ 【推断】10-08 时主矛盾已变为「桥随栈生灭连带全体 attach 实例（E3）」，且 (b) 通过 **env 消毒 + sidecar 钉回 dev-default 绝对路径**（W10-5 `:69`）取代「守护自己知道哪个核活着」的旧解法；但**该论证在 10-08 文件中没有逐字写出** ⇒ 论证链存在缺口，标注为【推断】。

### D-3【当前不可判定（历史文本未覆盖）】新核 / 新桥是否在两次裁决覆盖内

- 历史裁决文本的覆盖对象均写死为「共享核 4096」/「opencode serve」与「U0 桥 8770」（`spec.md:5`；`episode B:63-67`），**全文无 prokaryon / 23336 字样**（检索 f36 全目录与 episode B 全文）。
- 桥：R17 与 F3-A 改的是**同一 `u0_http_bridge.py` 同一 8770 组件**，且明示「独立看护 (b) 语义不变」（R17 `:19,46`；`ANCHORSHISTORY.md:215`）⇒ 【已证实】桥侧仍在该裁决覆盖内（不因改造而脱保）。
- 核：2026-11-17 起默认 `prokaryon`（`STARTUP.md:21-24`）；`current-note.md:25` 记录「`start_dev.py` 无 prokaryon 看护……`kernel_guardian` 只认 `opencode.exe`」⇒ 【已证实旁证】旧裁决的 L-GUARD **未延伸到新核**；但「新核该由哪层复活」= 历史裁决**未裁**，须中层/叶-2/3/4 定，本叶不下结论。

### D-4【已证实】桥 (b) 的「批准人」不是一次直接人类裁定

- episode B `:213-214`（§11.3 人类裁定登记）：「pending：offset 登记落点（备案）；Episode A 未决 #4……」。**(b) 本身不在人类待裁清单里**——即 (b) 是 **F20×F21 支线共识**（`:203` / `:225` 7/7 ✅），不是人类逐条裁定。
- 人类侧可引用的是**间接授权**：① 2026-10-08 指令「继续 W10 追加批（多开并行活测能力落实）」（W10-5 档 `:20`）；② AGENTS §4.15 v29 入册经 H4 人类批准（`工艺锚点族/10_机器活测与对账手册.md:1465`：「H4 人类批准（2026-10-08 指令…）」）。
- ⇒ 回答「谁批准」须诚实分层：**方向 = 支线共识；(b) 的规则化入册 = 人类批准 AGENTS v29；无单独的人类「批准方案 (b)」原文**。

### D-5【已证实】ANCHORSHISTORY 缺独立裁决条目（路由观察，不作产品判定）

- 全文检索 `ANCHORSHISTORY.md`：`f36` / `核独立看护` / `W10-5` / `独立桥` 仅命中 **L218**，且是 R17 段的旁带提及（「backlog/独立看护 (b) 语义不变」），**没有**「W10-5 桥独立看护裁决」或「f36 核独立看护立项」的独立登记条目。
- ⇒ 锚点历史中枢存在路由缺口（复活裁决只能经 `.trae/documents` 与 `.trae/specs` 找到）。按基线 §4 只作观察登记，不判任何产品红绿。

### D-6【已证实】两裁决的「复活」均非组件内置自愈

- 核：`L-INNER` 被呈裁文档明确排除（D1 选项 C「Cherry 主进程拉起：等于把 guard 又绑回实例」，`呈裁说明:35`；D1=A 落地「不挂 start_dev / Cherry 实例树」）。
- 桥：W10-5 复用外部 `SharedBridgeSupervisor` + 独立 launcher，桥自身无 supervisor（`W10-5:65-72`）。
- ⇒ 若今日看到「桥/核自身机制自看护」的印象，与历史裁决文本不符；历史只裁了 **L-GUARD**（核 B-1/B-2 阶段为 L-SCRIPT）。

---

## 附：本叶未做 / 转交

| 项 | 原因 | 转交 |
|---|---|---|
| prokaryon 23336 当前实际被哪条看护覆盖（发现→判定→重启→登记） | 属实现面考古 | 叶-2 / 叶-3 / 中层汇总 C9 |
| `kernel_guardian.py` ownership 谓词是否认 23336 | 属实现面 | 叶-2（B4） |
| `u0_bridge_standalone.py` / `bridge_guardian.py` 当前是否在跑 | 属运行态 | 叶-3 / 叶-4（B6） |
| 「新核/新桥该由哪层复活」的**新裁决** | 历史未裁，属价值/架构取舍 | 中层 → 人类（不在本叶权限内） |
