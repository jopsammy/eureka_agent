# G2 报告 —— 核 / 桥「自我复活」历史裁决考古 + 当前看护覆盖度审计

> 审计者：中层语义层（group lead）；执行方式：4 叶（历史 / 核实现 / 桥实现 / 运行态）并行取证 + 中层交叉校验与收口。
> 时间：2026-11-20 22:04–22:30。**全程只读，未启停任何进程，未改任何代码/配置/锚点。**
> 证据分级：`【已证实】`= file:line 或逐字原文；`【推断】`= 有据但无直接证据；`【当前不可判定】`= 观测未发生 / 证据缺失。

---

## §0 一句话答案（先给结论）

**当年既不是「脚本里看护」，也不是「桥核自身内置自愈」——两次裁决都明确指定「独立 guardian 进程」（L-GUARD）承载复活。**

但**今天的实现已经偏离裁决**：核的 guardian 只认旧核 `opencode.exe`（4096 段），对 2026-11-17 起默认的新核 prokaryon（23336）覆盖 = 0；桥的「方案 (b) 独立桥看护」**从未接入任何默认启动路径**，今天的桥实际仍由 `start_dev` 栈内 supervisor 线程看护（L-SCRIPT），桥随栈同灭。

⇒ **「桥和核实际上都是新的」这件事，正好落在两次裁决的覆盖边界之外/之外沿**：新桥是同一组件的改造（仍在 (b) 语义内，但 (b) 没落地）；新核是换了一个内核进程，**历史裁决文本完全没提**，而旧 guardian 从发现面、身份面、动作面三层都不认它。

---

## §1 历史裁决表（原文引用 + 落点）

### 1.1 主表

| # | 裁决日期 | 裁决人 / 批准人 | 原文关键句（逐字） | 落点 file:line | 指定承载层 | 覆盖对象 |
|---|---|---|---|---|---|---|
| **K-0** | 2026-09-28（状态事实，非新裁决） | —（E17 批记录） | 「核有 ensureReady 按需重启先例，桥无任何等价机制」 | `.trae/documents/20260928_模块0_E17桥守护与并发韧性.md:44-45`；`bridge_guardian.py:2-5` | 核 = **L-SCRIPT**〔归类〕（Cherry 进程内 `ensureReady`，随树生灭）；桥 = 无 | 旧核 / 桥 |
| **K-1** | **2026-10-19**（f36 立项） | **人类** | 「修复 = **让核像桥一样独立看护**（脱离任一实例树）。另立基建支线；立完直接加入 W1-β。」 | `.trae/specs/f36-kernel-independence/spec.md:5`；`note.md:12`；`.trae/specs/f34-subagent-hang-guard/spec.md:108`（决策⑤） | **L-GUARD**（形态由 K-2 钉死） | 共享核 4096（`OBJ-KERNEL-OPENCODE`） |
| **K-2** | **2026-10-20** 02:50–03:40 | **人类**（父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`） | **D1=A**「**A（推荐）显式独立启动**：像桥一样，由 runbook/运维命令单独启动，**不挂在任何实例上**。」（同时否决 B = start_dev 自动拉起、C = Cherry 主进程拉起） | `.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md:7,8,16`；`.trae/documents/20261020_模块0_f36决策呈裁说明.md:13,32-37` | **L-GUARD**（**显式排除** L-SCRIPT 与「Cherry 内」） | `OBJ-KERNEL-OPENCODE` |
| **K-3** | **2026-10-20** | **人类** | **D5**「前 5 次连续重试，后 37 次每 5 分钟再重试一次，**共计有界尝试 42 次**」；耗尽 → quiesce + 持续告警 | `.../ledger/D15_canonical_lease_ports.md:7,20,167-178`；`.../f36决策呈裁说明.md:70-77` | **L-GUARD 的执行语义**（guardian 内 42 次有界 respawn） | `OBJ-KERNEL-OPENCODE` |
| **K-4** | 2026-10-20 | **人类** | 「**人类批准 C-f36-1**（f36 设计方案）+ **W1-β 独立推进**（不再等 W1 主线 T2 队列）」 | `.trae/specs/f36-kernel-independence/tasks.md:228-232` | 批准设计（层由 K-1/K-2/K-3 定） | `OBJ-KERNEL-OPENCODE` |
| **B-1** | 2026-09-28（事故定性 + 落地） | 人类定性事故；F13/T9-H 落地 | 「全仓无桥的进程守护/自动重启（核有 ensureReady 按需重启先例，桥无任何等价机制…）」→ 新增 `BridgeGuardian`（`threading.Thread(daemon=True)`） | `.trae/documents/20260928_模块0_E17桥守护与并发韧性.md:29-33,44-45`；`bridge_guardian.py:2-15` | **L-SCRIPT**〔归类〕（start_dev 进程内守护线程） | `OBJ-BRIDGE` |
| **B-2** | **2026-10-03 裁决「乙+」**（实现 10-04） | **人类** | 「桥自愈从『起桥方 A 的进程内守护线程』**外置为与实例无关的共享资源守护**——任一幸存实例检测到共享桥消失 → 按共享语义重起桥」 | `.trae/documents/20261004_模块0_多开共享桥自愈.md:14-16`；**明确否决独立 detached 守护** `:51` | **L-SCRIPT**〔归类〕（外置的是「守护归属」→ 任一幸存实例；仍是栈内 supervisor 线程） | `OBJ-BRIDGE` |
| **B-3** | **2026-10-08** | F20×F21 支线共识（episode B §11.1 **7/7 ✅**）+ 人类 2026-10-08 W10 追加批指令 + **AGENTS v29 入册经人类批准** | 「**9.2-3（共享桥生命周期）：采纳 (b) 独立桥看护**。实现 = 桥进程**脱离任一 start_dev 树**（**独立 launcher + 自动重启看护** + sidecar 登记保持实例发现链）」 | `.trae/documents/20261008_模块0_F21F20_多开共存与清场纪律协同.md:63-67,135,167-170,203`；`.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md:20-21,31,65-72`；`AGENTS.md:453` | **L-GUARD**（`u0_bridge_standalone.py` + `SharedBridgeSupervisor` + guard pidfile + 跨进程锁） | `OBJ-BRIDGE`（8770） |

**层归属口径**：K-1/K-2/B-3 的层是**原文直接写明**（「独立」「脱离任一实例树」「不挂 start_dev / Cherry」）；K-0/B-1/B-2 由本审计按基线词表**归类**〔归类〕，依据是载体仍在 `start_dev`/Cherry 进程内（`bridge_guardian.py:2` 自述「start_dev.py 的桥 spawn 配套模块」；`daemon=True` 线程随宿主退出）。

### 1.2 裁决演进时间线（含取代 / 继承）

```
2026-09-28  E17：桥无守护事故 → start_dev 内 BridgeGuardian（L-SCRIPT）
             └ 核 = Cherry ensureReady 按需拉起（L-SCRIPT 性质，实例拥有）
2026-10-03  人类裁决「乙+」→ 10-04 SharedBridgeSupervisor 外置为「任一幸存实例」共享守护
             └ 仍 L-SCRIPT；**明确否决独立 detached 守护进程**
2026-10-08  F20×F21 episode B → W10-5：方案 (b) 独立桥看护（L-GUARD）—— 反转 10-03 的否决
2026-10-17  S5W1：按 (b) 实际起过一次独立桥守护（guard pid 21980 / bridge pid 13200）
2026-10-19  人类立项 f36：核「像桥一样独立看护」（K-1）—— 继承桥 (b) 范式
2026-10-20  D1=A → L-GUARD；D5=42 → 有界 respawn；C-f36-1 批准
             └ 核侧复活层 = 由 L-SCRIPT（Cherry ensureReady）被取代为 L-GUARD
2026-11-11  R17 桥槽位解耦：同一 u0_http_bridge.py，明示「独立看护 (b) 语义不变」
2026-11-16  U-31：kernel_guardian 健康判定修复（不改复活承载层）
2026-11-17  默认核后端改为 prokaryon 23336 —— **历史裁决文本未覆盖**
2026-11-20  current-note 登记：prokaryon 无看护 / lease 无 TTL / 全仓无 prokaryon watchdog
```

### 1.3 三处必须说清的「原文纠偏」

1. **「核 = f36 D15」是把两件事压成一个名字（转述混淆）**【已证实】
   D15 原文性质 = 「人类 2026-10-20 对 f36 B0 最小裁定集的正式回执 + 对 D2/D14 的替代方案」，内容 = **规范端口优先 + 租约 + 确定性回退 + 单一发现源**（`f36/ledger/D15_canonical_lease_ports.md:1-3,17`）。
   **复活承载层不在 D15**，在 **D1**（`:16`「显式独立启动……不挂在任何实例上」）与 **D5**（`:20`，42 次有界）。`STARTUP.md:13,19,28,233` 统称「f36 D15 独立看护」——含义不错（同批裁定），但**据「D15」去找复活承载层会找错文档**。

2. **桥「方案 (b)」没有单独的人类批准原文**【已证实】
   (b) 是 **F20×F21 支线共识 7/7**（episode B `:203,:225`），不在 episode B §11.3 的人类待裁清单（`:213-214`）。人类侧可引用的是**间接授权**：① 2026-10-08「继续 W10 追加批」指令；② AGENTS §4.15 v29 入册经人类批准（`工艺锚点族/10_机器活测与对账手册.md:1465`）。回答「谁批准」必须诚实分层。

3. **两裁决都明确不是组件内置自愈**【已证实】
   核：D1 选项 C「Cherry 主进程拉起：等于把 guard 又绑回实例」被否决（`f36决策呈裁说明.md:35`）；桥：W10-5 复用**外部** `SharedBridgeSupervisor` + 独立 launcher，桥自身无 supervisor（`W10-5:65-72`）。
   ⇒ 「是不是桥核自身机制自看护？」——**历史文本答：不是**。

### 1.4 历史层的两处缺口（观察登记，不判产品红绿）

- **D-5｜ANCHORSHISTORY 缺独立裁决条目**【已证实】：全文检索 `f36` / `核独立看护` / `W10-5` / `独立桥`，仅命中 `ANCHORSHISTORY.md:218` 一处 R17 旁带提及，**没有**「W10-5 桥独立看护裁决」或「f36 核独立看护立项」的独立登记条目 ⇒ **这正是人类「时间太久忘了」的结构原因**：裁决只能经 `.trae/documents` 与 `.trae/specs` 找到。
- **D-2｜桥方向反转缺论证回收**【已证实原文并存 / 【推断】解释】：2026-10-03 明确否决独立守护（理由「独立守护无法在重起时得知哪个核还活着」），10-08 却采纳 (b)，**无文档显式回收旧否决理由**。推断新解法 = env 消毒 + sidecar 钉回 dev-default 绝对路径（W10-5 `:69`），但该论证未逐字写出。

---

## §2 当前机制覆盖矩阵

### 2.1 机制台账（谁、怎么发现、凭什么认、怎么重启、登记在哪）

| 机制 | 承载层 | 覆盖对象 | 发现方式 | ownership 判据（逐字/要点） | 重启动作 | 登记落点 | 支持 prokaryon |
|---|---|---|---|---|---|---|---|
| `kernel_guardian.py` + `u0_kernel_standalone.py` | **L-GUARD** | `OBJ-KERNEL-OPENCODE`（4096..4115） | 周期 poll 5s + 缺健康 3 次 | `F1` = exe 严格等于 `opencode.exe`（644-647）；`F1=-` 且 basename 无 "opencode" ⇒ `OWNER_NON_KERNEL`（663-666）；扫描面**仅 4096–4115**（777、1338） | `Popen([kernel_bin, "serve", "--port", ...])`（2204-2213）；D5 有界 42 次 | `kernel_instance.json`（**唯一写方**，9-10）；guard pidfile；出生证；events | **否（0 覆盖）**；全文件无 `prokaryon` |
| `start_dev.ensure_prokaryon_kernel` | **L-SCRIPT（一次性启动器）** | `OBJ-KERNEL-PROKARYON`（23336） | **仅启动时 1 次**（调用点唯一 = `:2523`） | 仅「口 LISTENING + `GET /healthz` 2xx」（1066-1070）；**无 exe/cmdline/出生证身份判据** | spawn 一次（1027-1032）；失败即 `ProkaryonStartError`（1116-1123），**无重试/无 watchdog** | `test_reports/logs/prokaryon_kernel_<tag>.json`（**无 `kind=kernel_lease`**） | 是（自身） |
| `bridge_guardian.SharedBridgeSupervisor`（由 `start_dev.py:2594` 实例化） | **L-SCRIPT**（栈内 daemon 线程） | `OBJ-BRIDGE` 8770 | `/healthz` 5s，连失 **3** 次 | 无 pid 归属：`if self.health_fn() is not None: return 'healthy'`（825-827）+ 跨进程锁内二次确认（688-697）+ 口被占但 HTTP 死 → **保守不动**（699-702） | `spawn_fn` → `python -m 模块0_核适配层.u0_http_bridge`（`start_dev.py:2596`） | 桥自写 sidecar（实例路径）；events | 是（env 继承 `EUREKA_KERNEL_BASE_URL`） |
| `u0_bridge_standalone.py`（壳）→ 同一 `SharedBridgeSupervisor` | **L-GUARD**（设计），**默认未启用** | `OBJ-BRIDGE` 8770 | 同库 healthz，连失 **2** 次（`67`/`1009`） | 同库 + guard pidfile 单实例门（972-979） | 同库 spawn（999-1001） | guard pidfile `test_reports/bridge_standalone_guard.json` + sidecar（钉 dev-default） | 是（strict） |
| `bridge_guardian.BridgeGuardian` | **L-SCRIPT**（自迭代/独占桥用） | 非 shared 桥 | 持有 `Popen` 句柄轮询 | 归属 = **自己持有的进程句柄**（280-283），无端口/healthz 归属 | 退避 1s→30s，5 次失败 quiesce | events + sidecar 清理 | 是（走注入 spawn_fn） |
| `f34_hang_guard(.py/_standalone.py)` | **独立进程（但只管会话挂起）** | `OBJ-HANG`（subagent 无响应） | tick 5s + 事件流心跳 | `arbitrable`/`safe_target`（9-21，busy & !awaiting_human & 窗口 & deepest） | `POST /session/:id/terminate`（677）——**不重启核**；自述「起搏不在 F34-D 范围」（26） | f34 events/heartbeat/pidfile | **否**：lease 缺失 → 只探 canonical 4096，`KernelUnavailable`（526-559） |
| `start_dev.ensure_hsg_start` | L-SCRIPT（一次性） | `OBJ-HSG` 8779 | 一次性 `hsg_summary_ok` | 桥语义一致三选一（1514-1519） | **无看护/无重试** | `hsg_state_path` 原子写 | 是（只吃桥口 http base） |

> 关系澄清（B7）：**不是两套实现，是「1 个库 + 2 个壳」**。`bridge_guardian.py`（工程根 40KB）为唯一库；`u0_bridge_standalone.py`（46KB）是独立壳；`start_dev.py:2504` 与 `u0_bridge_standalone.py:970` 各自 `import bridge_guardian`，互不 import。`BridgeGuardian` / `SharedBridgeSupervisor` 类定义**不在** `start_dev.py`。

### 2.2 覆盖矩阵（对象 × 四环节 × 是否生效）

图例：`●` 有且生效 / `◐` 有能力但未启用（dormant）/ `○` 有但受限 / `×` 缺

| 对象 | 裁决指定层 | **当前实际承载层** | 发现 | 判定 | 重启 | 登记 | 结论 |
|---|---|---|---|---|---|---|---|
| `OBJ-KERNEL-OPENCODE`（4096） | L-GUARD（f36 K-1/K-2/K-3） | L-GUARD（代码完整） | ● | ● | ●（42 次有界） | ●（lease 唯一写方） | **◐ 能力完整但默认不启用**：需人工 `u0_kernel_standalone`；`start_dev` 只 WARN 不拉起（717/751/2818）。当前 4096 无监听 |
| `OBJ-KERNEL-PROKARYON`（23336） | **无裁决**（历史文本未覆盖） | L-SCRIPT（一次性启动器） | ×（仅启动 1 次） | ×（只端口+健康，无身份） | ×（失败即抛，无 watchdog） | ○（私有侧车，非 lease 契约） | **× 复活链不完整**：四环节缺 3 |
| `OBJ-BRIDGE`（8770） | L-GUARD（方案 (b)） | **L-SCRIPT**（栈内 supervisor） | ● | ○（healthz + 锁，**无 pid 归属**） | ●（但随栈同灭） | ●（sidecar，无 TTL） | **名义 (b)、实际 (a)**；L-GUARD 存在但零默认入口、guard 自身无看护 |
| `OBJ-HANG`（会话挂起） | 独立进程（f34 自身裁决） | 独立进程（未启用） | ● | ● | ●（terminate 会话） | ● | 对旧核可用；**对 23336 端点不可达** = 整体不可用 |
| `OBJ-HSG`（8779） | 无裁决 | L-SCRIPT（一次性） | ◐ | ○ | × | ● | 桥就绪后托管，崩溃无复活（易被误当桥看护） |

### 2.3 运行态实证（2026-11-20 22:13–22:17）

| 对象 | 监听 | owner PID | 父进程 | 独立 guardian？ | sidecar 状态 |
|---|---|---|---|---|---|
| 23336 核 | 是 | **30760** (`session/server.py --port 23336`) | **21988**（`start_dev.py --foreground`） | **无** | `prokaryon_kernel_dev-78.json` 新鲜一致 |
| 8770 桥 | 是 | **31192** (`-m 模块0_核适配层.u0_http_bridge`) | **21988** | **无** | `instances/dev-78/logs/bridge_instance.json` 新鲜一致 |
| 4096 旧核 | **无监听** | — | — | **无** | `kernel_instance.json` **文件缺失**（仅剩 `.stale-20261120.bak`，guardPid 23180 / kernelPid 33776 均 DEAD） |
| 8779 HSG | 是 | 20780 | 21988 | 无 | `hsg_8779.json` 新鲜一致 |

- 关键字全扫（`kernel_guardian` / `u0_kernel_standalone` / `u0_bridge_standalone` / `bridge_guardian` / `SharedBridgeSupervisor` / `f34_hang_guard`）→ **0 命中**【已证实】。
- `bridge_standalone_guard.json` = 2026-11-13（陈旧 7 天），pid 24464 **DEAD**，端口 8771 无监听【已证实】。
- OS 层自启：计划任务、两个 Startup 目录、HKCU/HKLM Run **均无 eureka 相关项**【已证实】。

⇒ **运行态一句话**：dev-78 栈在跑，核/桥都是 `start_dev`(21988) 的直接子进程；**不存在任何脱离栈的 guardian**；OS 层无自启。start_dev 树整体死亡 = 核/桥同时失去看护。

### 2.4 「假覆盖」判定

| # | 假覆盖形态 | 判定 | 证据 |
|---|---|---|---|
| F-1 | guardian 只认 `opencode`，新核永不被认 | **成立**（判据是**可执行路径严格相等**，比 cmdline 更硬） | `kernel_guardian.py:73-75,590,644-647,663-666`；发现面还先被 4096–4115 截断（777、1338）⇒ 23336 **连被 evaluate 的机会都没有** |
| F-2 | standalone 默认命令硬编码 `opencode serve` | **成立** | `u0_kernel_standalone.py:53-57`；`kernel_guardian.py:2204-2205`，`kernel_bin` 默认 opencode.exe（1062）；**无 `--backend`**（参数表 272-298 仅 `--kernel-bin`/`--port`） |
| F-3 | 只看端口不看写平面 | **对 prokaryon 实质成立** | 旧核判据不止端口（F1/F2/F3 + lease.pid↔端口 owner，1225-1248）；但只认 `kernel_instance.json` 一个写方（9-10、60），**从不问「当前后端是谁的侧车 / 谁有重启权」**；prokaryon 私有侧车不在任何判据内 |
| F-4 | standalone 存在但从不被拉起 | **成立（核 guard 与 f34 均如此）** | `start_dev` 对 `u0_kernel_standalone` 只有 WARN 文案（751、2818）；对 `f34*` 零引用；对 `u0_bridge_standalone` **零引用**（`*.py/*.ps1/*.bat/*.cmd/*.json` 全 0） |
| F-5 | 反向风险：旧 guard 被误启 → 起第二核 | **成立（代码路径）** | 它看不到 23336 → 认为「核不存在」→ 在 4096 spawn **第二个 opencode 核**（1417-1431）；`multi_kernel_scan` 同样只看 4096–4115（1937-1972），**不会把 23336 计为多核**。实际是否发生过=运行态，当前未发生 |
| F-6 | 「端口活 / HTTP 死 = 永不复活」 | **成立** | `bridge_guardian.py:699-702`（锁内）/`833-836`（watch）→ `skipped_occupied`，仅 WARN，**永不重启、无升级路径**。机制**看见了**异常却按设计不动作——最典型的假覆盖 |
| F-7 | 健康端点不兼容（过度归因） | **不成立** | prokaryon `session/http_api.py:354` 实现 `GET /api/health`，`/healthz` 亦在 357-359 ⇒ 阻断点是**端口发现面 + 进程身份面 + spawn 命令面**，不是健康路径 |
| F-8 | 按文档取证会「查无此文件」 | **成立** | `u0_bridge_standalone.py:71` 定义 `bridge_standalone_events.log`，但 `run_guard` 未传 `--events` 时实际写 `bridge_guardian_events.log`（1006）；W10-5 runbook 让运维读前者（`runbook_transition.md:77`）——前者默认不产生 |

---

## §3 缺口清单

### P0（结构性，导致「复活」在实际运行路径上不成立）

| id | 对象 | 缺口 | 具体缺什么动作（发现→判定→重启→登记） | 依据 |
|---|---|---|---|---|
| **P0-1** | `OBJ-KERNEL-PROKARYON` | **零复活覆盖** | ① 发现：无周期探测 23336（`ensure_prokaryon_kernel` 仅 `:2523` 单调用）；② 判定：无 prokaryon ownership（需 `exe==python(sys.executable)` ∧ `cmdline` 含 `模块i_EurekaProkaryon/session/server.py` ∧ `--port 23336`）；③ 重启：核死后无人执行 `_spawn_prokaryon_server` 等价路径；④ 登记：`kernel_instance.json` 在新核路径**零写方**，而 f34 / 桥 / adapter 全按 lease 读 | `start_dev.py:1066-1070,1116-1123,1408-1411,2523`；`kernel_guardian.py:644-647` |
| **P0-2** | `OBJ-BRIDGE` | **方案 (b) 未落地 + guard 自身无看护** | ① 默认启动路径 `start_dev` 只实例化栈内 supervisor，`u0_bridge_standalone` 零引用；② 栈退出时 `_cleanup_runtime` 终止 self-spawn 桥（1418-1433）⇒ 桥随栈同灭，全体 attach 实例失明；③ 没有任何组件监控 `bridge_standalone_guard.json` 的 pid（`status_report` 只读） | `start_dev.py:2504,2594,2854-2856`；`bridge_guardian.py:203-207,375-378`；`u0_bridge_standalone.py:818-852,1068` |
| **P0-3** | 两者 | **降级不复活、无升级路径** | 桥：「端口在听 + `/healthz` 不通」= `skipped_occupied` 保守不动，仅 WARN；核（旧）：健康判定有修复但仍 `fail-closed` 不动作。需定义「受控重载」升级路径（含协同通告窗口） | `bridge_guardian.py:699-702,833-836`；`start_dev.py:2573-2578,2775-2784` |

### P1（削弱可靠性 / 阻碍 (b) 启用 / 造成取证失真）

| id | 缺口 | 具体 | 依据 |
|---|---|---|---|
| **P1-1** | 双守护配置分裂 | `miss_threshold` 栈内 **3** vs standalone **2**；sidecar 落点：实例路径 vs 钉 dev-default；stderr 同文件互轮转；`--stop` 在 attach 场景会杀非本 guard 拥有的桥（883-889，文档已承认「双看护竞态」） | `bridge_guardian.py:394` / `u0_bridge_standalone.py:67,74,993-996`；`20261116_模块0_8770受控重启协同.md:38`；`current-note.md:37`（N3） |
| **P1-2** | f34 对 23336 不可达 | lease 缺失 → 只探 canonical 4096 → `KernelUnavailable`；新核挂起无仲裁 | `f34_hang_guard.py:526-559` |
| **P1-3** | 跨后端双核检测缺失 | guardian 扫描面 4096–4115，看不到 23336；误启旧 guard 会起第二核；无互斥声明 | `kernel_guardian.py:777,1338,1937-1972` |
| **P1-4** | 登记面碎片 / 无 TTL | prokaryon 侧车**无 `kind`、无 TTL**；桥 sidecar 13 字段**无 TTL/续约/instance token**；桥 sidecar 有「1 主写方 + 2 修正写方」；事件落点与文档不符（F-8） | `start_dev.py:949-954`；`u0_http_bridge.py:9192-9211,9203-9204`；`bridge_guardian.py:606-657`；`u0_bridge_standalone.py:71,1006` |
| **P1-5** | 历史路由缺口 | ANCHORSHISTORY 无两条复活裁决的独立条目 → 人类跨断面遗忘 | `ANCHORSHISTORY.md` 全文仅 L218 旁带 |
| **P1-6** | 核 registry 残留 | `kernel_instance.json` 缺失但 `.stale-20261120.bak` 留存；消费方（f34/桥/adapter）读缺失资产时的降级行为取决于各自实现，无统一「lease absent」契约 | 叶-4 §C/D |

---

## §4 推荐架构

### 4.1 先回答一个结构性问题：为什么不能选「组件内置自愈」

**L-INNER 对「进程死亡」在原理上不可能生效**——进程已经死了，进程内的 watchdog 线程也随之消亡，没有任何主体还能执行重启。`prokaryon session/server.py` 若内置自愈线程，最多只能救「子组件挂起 / 单请求卡死」，救不了「整进程崩溃」。

这与历史裁决也一致：f36 D1 明确否决「Cherry 主进程拉起」，因为那等于把 guard 绑回实例（`f36决策呈裁说明.md:35`）。**桥侧同理**（W10-5 复用外部 supervisor）。

⇒ **复活必须由「进程外主体」承担**。范围只剩 L-GUARD（推荐）与 L-SCRIPT（现状，不可靠）。**不要走 L-INNER。**

### 4.2 推荐方案：**A′「多后端 guardian」——扩展现有 kernel_guardian 为 backend 策略化，桥侧真正落地 (b)**

**核心判断**：不新建第二套看护进程，而是把**已有的、成熟度最高**的 `kernel_guardian.py`（104KB，四环节完整、D5 42 次有界重试、跨进程锁、出生证、sidecar 对账）改造成「按后端选策略」的单一 guardian。

理由（代价/收益）：

| 维度 | A′（推荐） | 理由 |
|---|---|---|
| 复用既有工程资产 | ★★★ | 发现-判定-重启-登记四环 + 42 次有界 + quiesce 告警 + 出生证防 pid 复用，全部可直接继承；opencode 策略可保持**零行为变化** |
| 避免双守护竞态 | ★★★ | N3（`current-note.md:37`「多栈 guardian 竞抢全局 8770 属结构缺陷」）已是前科；再来一套 prokaryon guardian 会复制同一结构缺陷 |
| 改动风险 | ★★ | 需把三处 opencode 专属假设抽成策略接口（ownership / spawn / scan / lease 归属），是最小的「外科手术」点 |
| 契约定型 | ★★ | 统一 lease 唯一写权，消费方（f34/桥/adapter）不再分叉 |

**具体三处策略化（改动面已定位）**：

1. **ownership 策略**（`kernel_guardian.py:590-687`）：把 `expected_exe` + `F1/F2/F3` 三字段判据抽成 `KernelOwnershipStrategy`；新增 `ProkaryonStrategy`：
   - `exe == sys.executable`（python）∧ `cmdline` 含 `模块i_EurekaProkaryon/session/server.py` ∧ `--port 23336`（± 出生证 pid 交叉校验）；
   - 旧 `OpencodeStrategy` 行为逐字不变（守卫点：`F1` 严格等值仍在）。
2. **spawn 策略**（`:2204-2213`）：抽成 `spawn_cmd(port)`；prokaryon 分支复用 `start_dev` 现有 `_spawn_prokaryon_server` 的 argv（`start_dev.py:1027-1032`，含 `--host/--port/--db`），并继承 `EUREKA_KERNEL_BASE_URL` 注入。
3. **发现面**（`:777,1338`）：扫描面从「硬编码 4096–4115」改为「按后端取端口集合」；prokaryon = `{23336}`，opencode 保持 `[4096,4115]`。**双核检测**改为「跨后端联合视图」，任一见第二核即 `multi_kernel_anomaly`（不杀），避免 F-5。

**桥侧（同批，不新造）**：把 `AGENTS.md §4.15` 的 (b) 真正接进默认路径——
- `start_dev` 默认行为从「自己 spawn 桥 + 栈内 supervisor」改为「**探测 standalone guard → 无则拉起 standalone（或 fail-loud 提示人工）→ 自己 attach-only**」；
- 保留栈内 supervisor 仅作 `--legacy-bridge-guard` 显式回退（对齐 (b)→(a) 的回退声明）；
- 同时消灭 P1-1 配置分裂：阈值/sidecar 解析/事件落点收敛到 `bridge_guardian.py` 单点。

**分级落地（可按资源分批）**：

- **阶段 1（P0-1 最小可复活）**：prokaryon 纳入 guardian（策略化），lease 唯一写权统一，`start_dev` 只 attach。→ 目标：核死后 5s 发现、42 次有界复活、lease 可被 f34/桥正确消费。
- **阶段 2（P0-2）**：桥 (b) 默认化 + guard 自身保活（见 4.4）。
- **阶段 3（P0-3 / P1）**：降级升级路径、跨后端双核互斥、TTL、事件落点、ANCHORSHISTORY 补条目。

### 4.3 备选方案与取舍

| 方案 | 内容 | 优点 | 代价 | 何时选 |
|---|---|---|---|---|
| **B｜新建独立 prokaryon guardian** | 新进程 `u0_prokaryon_standalone.py`，只管 23336 | 隔离干净、可快速落地、不碰 104KB 旧 guardian | 两套看护并存 → 必须新增**跨后端互斥锁**，否则 4096/23336 双核（F-5）；长期双份维护；lease 写权需重新分配 | 若阶段 1 时间窗极紧、且愿接受双守护治理成本 |
| **C｜组件内置自愈（prokaryon server 内 watchdog）** | 进程内线程自愈 | 改动局部 | **救不了进程崩溃**（原理性）；违背 f36 D1 否决精神；污染产品内核 | **不推荐**（仅可作为「子组件挂起」的补充，不作复活主机制） |
| **D｜统一共享资源守护（长期）** | 一个 guard 管 核 + 桥 + HSG，替代两套 | 根治 N3 与配置分裂；single owner | 爆炸半径最大，需跨支线协同窗口；HSG 语义（8779）需重新定义 | 中长期目标，建议先做 A′ 再收敛到 D |

### 4.4 「guard 的 guard」怎么解（复活机制的最后一块）

三层不该叠第三层常驻进程（成本/观感）。推荐**两级兜底**：

1. **随栈 ensure（默认）**：`start_dev` 启动时若探测不到活 guard → 拉起它（或 fail-loud）。这样「只要有人启 dev，guard 就在」。
2. **OS 层兜底（可选，需人类裁决）**：计划任务 / 登录自启跑一个**轻量单发检查**（非常驻轮询）——检查 guard pidfile 存活，死则拉起 guard。当前 OS 层**完全为空**（叶-4 §E 已证实），这是「宿主机重启后无人复活」的根缺口。

> 注：这与 f36 D1=A「不挂在任何实例上」不冲突——guard 仍独立于实例；ensure 只是「启动编排时的拉起动作」，不是「由实例生命期看护」。

### 4.5 需要人类裁决的分叉（不得由 LLM 自行决定）

| # | 分叉 | 选项 | 影响 |
|---|---|---|---|
| **V-1** | 复活承载层最终形态 | A′ 扩展既有 guardian ／ B 新建 prokaryon guardian ／ C 组件内置（不推荐） | 奠基性架构选择（AGENTS §4.11），决定后续所有看护工程 |
| **V-2** | 桥 (b) 是否真正切默认 | ① `start_dev` 自动拉起 standalone ② 仅 fail-loud 提示人工 ③ 保持现状 (a) | 改变启动流程与运维习惯；需协同窗口 |
| **V-3** | lease 契约归口 | ① prokaryon 守护成为 `kernel_instance.json` 合规写方（与「kernel_guardian 唯一写方」纪律冲突，需解） ② 消费方升级为「lease 或 prokaryon 侧车」双源 | **契约变更，须走 s0601** |
| **V-4** | 是否引入 TTL / 续约 | 是（lease + sidecar 都加）／ 否 | 影响 pid 复用与陈旧判定（P1-4/P1-6） |
| **V-5** | 是否引入 OS 层自启（计划任务） | 是／否 | 宿主机重启后的唯一复活路径；涉及安全与观感偏好 |
| **V-6** | 「端口活 / HTTP 死」策略 | 保持保守 `skipped_occupied` ／ 升级为受控重载（需协同通告） | 直接决定 F-6 假覆盖是否闭合 |

---

## §5 执行台账（4 叶 + task_id 逐字）

| 叶 | 任务 | subagent_type | actual_agent_id（逐字） | 产物 | 状态 |
|---|---|---|---|---|---|
| 叶-1 | 历史裁决考古 | general | `ses_e06b95347ffehPXqzo1EmrYRXN` | `test_reports/guardian_audit/leaf1_history.md`（26KB） | 已闭合（2 项转交已吸收） |
| 叶-2 | 核侧看护实现审计 | general | `ses_e06b950f9ffeZfrFCQpdSgHtT9` | `test_reports/guardian_audit/leaf2_kernel_impl.md`（23KB） | 已闭合 |
| 叶-3 | 桥侧看护实现审计 | general | `ses_e06b94f4bffe6Mw5LVjdXq8f9b` | `test_reports/guardian_audit/leaf3_bridge_impl.md`（28KB） | 已闭合 |
| 叶-4 | 运行态看护实证 | general | `ses_e06b2e707ffew9zlCFtFlvcPK2` | `test_reports/guardian_audit/leaf4_runtime.md`（14KB） | 已闭合 |

- 组级基线：`test_reports/guardian_audit/_baseline_contract.md`（词表 / 四环节 / 表结构 / 边界冻结于 22:04）。
- 中层交叉校验（独立于叶的自述）：核 guardian ownership 谓词（`kernel_guardian.py:665`）、`u0_kernel_standalone` 无 `--backend`（参数表 272-298）、桥 sidecar 落点分裂、运行态 PID 30760/31192/21988 —— 均已回读源码/进程复核一致。
- 资源门：spawn 前 avail=9035MB（≥6144 硬门）；3 叶并行后派第 4 叶（串行波次），全程未触碰进程。
- **本报告的 G2 收口归上级/人类**；中层不自宣称整体闭合。

---

## §6 残余与未取证

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| R-1 | 刻意改名的非 python 看护进程 | 【推断】风险最小 | 叶-4 方法学为「关键字 + 全量 python.exe 清单」；非 python 伪装的 guard 未被绝对排除 |
| R-2 | 桥 sidecar 的 TS 消费方（`readBridgeSidecar` / blackbox / portSpectrum） | 【当前不可判定】 | 叶-3 未逐文件核；不影响覆盖结论（消费侧≠复活侧） |
| R-3 | 旧 guardian 若被误启是否真实产生过第二核 | 【当前不可判定】 | 当前 4096 无监听、lease 缺失；历史是否发生过需查更早 log |
| R-4 | prokaryon `--db` / truth_db 与 lease 语义耦合 | 未取证 | 属阶段 1 设计期需补 |
