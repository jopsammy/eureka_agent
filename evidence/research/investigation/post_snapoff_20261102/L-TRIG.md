# L-TRIG —— 三族时机点快照：频率量化与语义覆盖（纯只读研究）

- 叶角色：L-TRIG（触发点收缩量化叶），隶属 GL-TRIG 组级 lead。
- 采集时间：2026-11-02（本地时区 UTC+8）。
- 写入范围：**仅本文件**。未改任何配置/代码/契约/锚点/rules/opencode；未启停 dev/核/桥；未 kill 进程；未对任何仓执行写操作。
- 数据面（均只读）：
  - `modules/模块3_控制面闸门/data/submission_events.jsonl`（2,820 事件 / 589 submission / 353 dispatch）
  - `modules/模块1_治理事件日志/data/events.jsonl`（10,167 事件；`checkpoint_ref=submission:*` 1,413 条）
  - `%USERPROFILE%\.local\share\opencode\opencode-dev.db`（673,296,384 B；`mode=ro` + `query_only=1`）
  - `%USERPROFILE%\.local\share\opencode\opencode.db`（主库，仅做 `session` 计数对照）
  - `%USERPROFILE%\.local\share\opencode\log\opencode.log`（425,461,548 B，流式扫描，17.8s）
  - 复用：`test_reports/investigation/rollback_20261102/`（回滚语义/成本基线）、`speed_20261101/`（单次成本 C）
- **本文件只交数据与判定，不下最终战略结论、不宣称闭合。**

> 口径声明（先读）：本任务存在**三个互不相同的"派发"计数源**，差异极大（353 / 856 / 71），任何单一数字都不能当"真值"使用。下文一律并列三源并标注口径，§六列不可判定项。

| 源 | 计数 | 语义 | 覆盖 |
|---|---|---|---|
| **A. 治理上交账本**（`submission_events.jsonl` 的 `dispatch_started`） | **353**（Geass 149 / Homura 24 / GN-004 180） | 经 madoka 治理链的派发记录（append-only） | 只含走 `governance_submit` 的路径；**下界** |
| **B. 核会话表**（`opencode-dev.db` 的 `session.agent`，大小写归一） | **856**（Geass 70 / Homura 478 / GN-004 308） | 真实存在过的会话行（任何创建路径） | 含 U0 直连/测试直建；**更接近"真实快照承载者"** |
| **C. task 工具派发**（`part.data.tool='task'` 的 `subagent_type`） | **71**（Geass 12 / Homura 30 / GN-004 29） | 主线程/父会话经 `task` 工具拉起 | 只含 task 路径；**最窄** |

---

## 〇、结论摘要（判断 + 证据等级 + 原始数字）

| # | 问题 | 结论 | 证据等级 |
|---|---|---|---|
| 1 | 三族派发频率 | 治理派发约 **4.7 次/天**（账本 A，75 天/44 活跃日）；真实治理会话约 **11.3 次/天**（核库 B，76 天/53 活跃日）。峰值日 **40 次**（A，2026-10-10）／**58 会话**（B，单日最大）。 | 实证（A/B 两源独立复算） |
| 2 | 5 时机点 = 多少次快照 | **A5 = 526 次 / 75 天 = 7.0 次/天**；**B5 = 1,404 次 / 76 天 = 18.5 次/天**。3 时机点：A3 = **4.7/天**、B3 = **11.3/天**。5 点比 3 点多 **1.49×（A）/ 1.64×（B）**。 | 实证（逐条 dispatch 归属相加） |
| 3 | 相对"每 step ×3"的降幅 | 仅治理会话口径：B 现况 **8,298 次**（2,766 step ×3）→ 5 点 **1,404 次**，**5.9×** 降幅；但**这只覆盖 28.1% 的 step**（治理三族 step 2,766 / 全库 9,836）。 | 实证（`part` 的 `step-start` 计数） |
| 4 | 语义覆盖 | 5 点方案**只覆盖三族自己的写**；业务 general 叶、eureka 主线程直接写、bash/apply_patch 写、用户正文编辑、并行业务叶**全部漏网**。漏网面占 step 量 **71.9%**。 | 实证（step 占比）+ 源码/规则判定 |
| 5 | Geass 结束 = 接受吗 | **不等于**。账本事件序为 `accepted → question_asked → human_approved → dispatch_started → execution_started → execution_succeeded`（207 条完整链全为此序）⇒ **"接受"（human_approved）发生在 Geass 执行之前**；Geass 结束只是"执行完成"，不是接受边界。 | 实证（207 条序列模式） |
| 6 | GN-004 需要结束点吗 | 工作区语义上**不需要**（GN-004 写面仅 `sandbox/**`，对真实 worktree 零副作用）；且 **122/180 = 67.8% 的 GN-004 派发最终 `execution_failed`**，结束点会高频缺失。若需回滚 sandbox 产物，才需补结束点。 | 实证（失败率）+ 规则/权限面 |
| 7 | 单次成本可承受性 | C=2.4–3.87s 时，5 点日成本仅 **16.8–27.1s/天（A）**、**44.3–71.5s/天（B）**；但**并发墙钟 = N_eff × C**：N=4 时**每次边界 9.6–15.5s**。⇒ 低频已不是主要问题，**单次成本与单写者车道才是**。 | 实证 C（既有实测）+ 公式 |

**一句话**：5 时机点把"频率"从约 109 次/天（仅治理会话）压到 18.5 次/天，降幅 5.9×；**但它换来的是"业务写全部无快照"**。频率问题已基本解决，剩余风险在**语义覆盖（漏网 71.9% step）**与**单次成本/串行车道（N_eff×C）**。

---

## 一、三族频率表（两口径并列）

### 1.1 口径 A：治理上交账本（`dispatch_started`，下界）

| 家族 | 派发次数 | 日/天（75 日历日） | 日/活跃日（44 天） | 活跃日数 | 首/末派发 | 成功/失败 |
|---|---|---|---|---|---|---|
| Geass | 149 | 1.99 | 4.38 | 34 | 08-16 / 10-29 | 130 / 19 |
| Homura | 24 | 0.32 | 2.00 | 12 | 08-20 / 10-27 | 19 / 5 |
| GN-004 | 180 | 2.40 | 8.57 | 21 | 08-21 / 10-28 | 58 / **122** |
| **合计** | **353** | **4.71** | **8.02** | **44** | 08-16 / 10-29 | 207 / 146 |

- 分母：账本全部事件跨度 **2026-08-16 23:36 → 2026-11-01 17:04（77 天）**；派发跨度 **2026-08-16 → 2026-10-29（75 天）**。
- **每次 submission 恰 1 次 dispatch**（`dispatch per submission: {1: 353}`）；589 个 submission 中 208 个被 `human_rejected`（无派发）、19 个停在 `question_asked`、6 个 `human_approved` 后直接 `record_finalized`。
- 峰值日：2026-10-10 = **40 次**（GN-004 31 / Geass 7 / Homura 2）→ 5 点折算 **49 次快照**。

### 1.2 口径 B：核会话表（`session.agent`，真实会话；含开发期直派）

| 家族 | 会话数 | 日/天（76 日历日） | 活跃日（53 天）均值 | 峰值日 | step 总数 | step/会话（均值/中位） |
|---|---|---|---|---|---|---|
| Geass | 70 | 0.92 | — | 10 | 174 | 2.49 / 2 |
| Homura | 478 | 6.29 | — | 41 | 1,451 | 3.04 / 3 |
| GN-004 | 308 | 4.05 | — | 32 | 1,141 | 3.70 / 2 |
| **合计** | **856** | **11.26** | **16.15** | **58** | **2,766** | **3.23 / —** |

- 分母：`opencode-dev.db` 会话跨度 **2026-08-14 13:54 → 2026-10-29 19:45（76 天）**；治理会话创建活跃日 **53 天**（均值 16.15/活跃日，中位 11，最大 58）。
- 同时段同库 **eureka 根会话 874 个**（parent 为空）⇒ **11.5 个业务会话/天**。
- Homura 会话中 **369/478 无 parent**（主线程/测试脚本直连创建），说明口径 B 大量包含**开发期直派**，不是产品路径比例。

### 1.3 次数/会话（分母三选一，全部列出，避免单一真相）

| 分母 | 取值 | Geass | Homura | GN-004 | 合计 |
|---|---|---|---|---|---|
| eureka 根会话（B，874） | 11.5/天 | 0.08 | 0.55 | 0.35 | **0.98** |
| 治理子会话的 distinct parent（B，并集 313） | — | 2.00（/35） | 5.98（/80） | 1.39（/221） | **2.73** |
| 每次 submission（A，589） | 4.71/天 | 0.25 | 0.04 | 0.31 | **0.60** |

> **"次/业务会话"最保守口径 = 1.0 次/会话（B）或 0.6 次/会话（A）**；即平均每个业务会话只触发 1 次治理派发。这个数字对"回滚粒度"很关键：**一次会话通常只有一个可回滚断面**。

### 1.4 "5 时机点"折算（两种方案对照）

| 方案 | 公式 | A（账本） | 次/天 | B（核库） | 次/天 |
|---|---|---|---|---|---|
| 3 点（G始 + H始 + N始） | G+H+N | 353 | **4.71** | 856 | **11.26** |
| 5 点（G始末 + H始末 + N始） | 2(G+H)+N | 526 | **7.01** | 1,404 | **18.47** |
| 6 点（含 N 末） | 2(G+H+N) | 706 | 9.41 | 1,712 | 22.53 |
| 现况"每 step×3"（仅治理） | 3×Σsteps | 不可由账本算 | — | 8,298 | **109.2** |

- 5/3 比值：A **1.49×**，B **1.64×**。
- 5 点/现况（仅治理）：B **5.9×** 降幅。
- 每会话成本（B，按 eureka 根 874）：3 点 **0.98 次**、5 点 **1.61 次**；按治理会话 856：3 点 **1.00**、5 点 **1.64**。

---

## 二、语义覆盖分析与漏网矩阵

### 2.1 三族时机点真正能覆盖什么

一个"快照点"的能力 = 之后可从该点 `restore`/`revert` 回该状态。因此：

- **边界起点（Geass/Homura/N 的 start）** = 该治理动作的**前状态** ⇒ 能撤销该动作。
- **边界终点（Geass/Homura 的 end）** = 该动作的**后状态**（被接受/执行完成态）⇒ 本身不是"撤销目标"，但：(a) 等于下一断面的前状态；(b) 在**执行失败中途退出**时能捕获部分写入（Geass 失败 19/149）。
- 覆盖的语义：① **治理边界**（谁在何时被允许写哪）；② **被接受断面**（execution_succeeded 后的工作区状态）；③ Geass 的 `public/**` 增量、Homura 的 `.anchors/**` 增量。

### 2.2 Geass 结束 ≠ 接受（实证）

207 条完整链全部为：

```
accepted(madoka) → question_asked(madoka) → human_approved(human) → dispatch_started(madoka)
→ execution_started(kernel) → execution_succeeded(governance_agent)
```

⇒ **人类裁决（接受）在 Geass 执行之前**；Geass 结束只是"执行完成"。因此：

- 若把"接受"定义为 `human_approved`，则**接受时工作区尚未改变**（快照无意义）；
- 若要"被接受断面"= 执行成功后的状态，应挂 **submission 终态（`execution_succeeded` / `record_finalized`）**，而不是"Geass 进程退出"；
- 另有 3 条 `human_approved → execution_failed`（无 dispatch_started）、4 条 `recovery_required → execution_failed` ⇒ **终态触发必须覆盖失败路径**。

### 2.3 漏网场景矩阵

判定标准：该场景下的文件写入，能否被"三族时机点"捕获并回滚。

| # | 场景 | 5 点判定 | 理由 / 量化 |
|---|---|---|---|
| 1 | Geass 写 `public/**` | **覆盖** | 起点=前状态、终点=执行后状态；但失败 19/149 需 `finally` 才不漏 |
| 2 | Homura 写 `.anchors/**` | **覆盖** | 同上；Homura 失败 5/24 |
| 3 | GN-004 写 `sandbox/**` | **部分** | 起点保护真实工作区（零副作用）；**sandbox 产物不可回滚**（无 end）；且 122/180 失败 |
| 4 | 业务 general 叶直接改文件（未经三族） | **漏** | 无任何三族边界；general 占 dev 库 step **758/9,836 = 7.7%**，且 task 派发 396 次 |
| 5 | 普通提交 / 未走治理的写（eureka 主线程直接 `write`/`edit`） | **漏** | eureka 占 step **5,101/9,836 = 51.9%**；这些写完全无边界 |
| 6 | `bash` / `apply_patch` 写 | **漏** | bash 总调用 55,894（eureka），**无统一写标记**；即使补"写工具前置"，bash 仍无法被工具级 hook 捕获（需 shell 级/脏集追踪） |
| 7 | 多个业务叶同仓并行写 | **漏 + 危险** | 无边界可回滚；若沿用全树 `restore`，会抹掉他人已接受断面（L-RB M4） |
| 8 | 用户在正文直接编辑（不触发工具） | **漏** | 无任何事件（无 tool、无 part）⇒ 任何快照策略都看不见 |
| 9 | 三族失败 / 中途退出（部分写入） | **部分** | 起点有、终点常缺（GN-004 67.8% 失败）⇒ 需 `finally` 终态触发 |
| 10 | 通过 `resume` 续接的历史会话 | **部分** | 不新建 session 行 ⇒ 口径 B/C 不计数；但续接后的 step 仍会产生 step-start（若仍按 step 快照则被覆盖，按边界则漏） |
| 11 | 直连核 API 的 out-of-band 写（绕过 UI/工具） | **漏** | 无 U1 事件、无 task 派发、无边界 |
| 12 | 零 step 的治理会话 | **空转** | GN-004 54/308、Homura 16/478、Geass 9/70 无 `step-start` ⇒ 现况本就无快照；5 点反而会为其建空快照（可跳过） |

**覆盖度数字（实证）**：治理三族 step 2,766 / 全库 9,836 = **28.1%**；eureka 51.9% + general 7.7% + build 7.1% + explore 3.5% = **70.2% 的 step 完全不在三族边界内**（其余 1.7% 为 f23test/e6ctl/其他）。若按"写次数"而非 step 计，漏网比例只会更高（治理叶更偏"读+裁决"，业务叶更偏"写"）。

### 2.4 最小补丁建议（仅建议，不下战略结论）

| 补丁 | 内容 | 闭合哪类漏网 | 代价量级 |
|---|---|---|---|
| **P1（+submission 终态）** | 在 `execution_succeeded` / `execution_failed` / `record_finalized` 触发一次边界快照（`finally` 语义） | #1/#2/#3/#9：把"结束点"从进程退出改为账本终态，失败路径也覆盖 | 每 submission 1 次额外；A 口径 +353/75 天 = +4.7/天 |
| **P2（+任务返回边界）** | `task` 工具返回时对业务叶做一次边界快照 | #4/#7：覆盖 general 叶写；每次 task 1 次 | dev 库 task 派发 **1,471 次/36 活跃日 ≈ 41/天**（含 eureka 875、general 396）→ 明显高于三族 |
| **P3（+写工具前置）** | `edit`/`write`/`apply_patch` 前触发（"仅写工具"档） | #5：覆盖主线程直接写 | eureka edit 20,240 + write 7,762（≈28,002 次历史）⇒ **成本最高档，不建议默认开** |
| **P4（bash 缺口）** | 需 shell 级插桩或文件系统脏集（fsmonitor/USN） | #6 | 非边界快照能解；属另一类机制 |
| **P5（并行安全）** | 边界快照必须配 `changed_files[]` 的 file-level revert，禁用全树 `restore` | #7 | 契约变更（s0601），非触发点问题 |

> **最小组合**（若只挑一条）：**P1**——它不增加新机制，只把已有的"结束点"挂到账本终态上，且天然覆盖失败路径；对"被接受断面"的语义最忠实。**P2 是覆盖业务写的唯一低成本档**（41/天 vs 主线程写 966/天）。**P3 成本过高，不建议作为默认。**

---

## 三、单次成本预算公式与档位

### 3.1 公式

```
日成本      = f_day × C            （串行等价挂钟，单位：秒/天）
会话成本    = f_session × C        （单位：秒/会话）
并发墙钟    ≈ N_eff × C            （一次边界事件对该会话的附加延迟）
             N_eff = 同 worktree 同时刻排队写者数（含全部会话与 subagent；单 permit 车道）

f_day(5点) = [2·(N_Geass + N_Homura) + N_GN004] / D
f_session(5点) = 2·p_G + 2·p_H + p_N   （p_* = 每会话该族次数）
```

- `C` = 单次快照（全树枚举 + stage/write-tree）墙钟；**现况实测 2.4s（健康）/ 3.87s（坏锁）**（来源：`rollback_20261102/L-STAT.md §8.1`）。
- `N_eff` 的物理来源：`snapshot/index.ts` 的 `Lock` key = `gitdir`，同一 worktree 全部会话共享 1 个 permit（`speed_20261101` E-2/E-3）。
- 注意：**日成本用串行等价口径**（把并发摊成总挂钟）；用户感知的是**并发墙钟**，两者不可混用。

### 3.2 档位表（5 时机点）

| C 档 | 日成本（A: 7.01/天） | 日成本（B: 18.47/天） | 会话成本（A: 0.89/会话） | 会话成本（B: 1.61/会话） | 并发墙钟 N=4 | 可承受性判断 |
|---|---|---|---|---|---|---|
| **≤0.3s（无感）** | 2.1s | 5.5s | 0.27s | 0.48s | 1.2s | ✅ 全场景无感，可放心开 |
| **≤1s（可接受）** | 7.0s | 18.5s | 0.89s | 1.61s | 4.0s | ✅ 低频场景可接受；N≥8 时 8s 开始可见 |
| **≤2.5s（勉强）** | 17.5s | 46.2s | 2.23s | 4.02s | 10.0s | ⚠️ 单会话可忍；N≥4 时每次边界 ≥10s，交互可感 |
| **现况 2.4–3.87s** | 16.8–27.1s | 44.3–71.5s | 2.14–3.46s | 3.85–6.22s | **9.6–15.5s** | ❌ 多会话并行时不可接受（12–15 会话实测步时 172s，L-A） |

3 时机点对照（f_day A=4.71 / B=11.26；f_session A=0.60 / B≈1.0）：

| C 档 | 日成本 A | 日成本 B | 并发墙钟 N=4 |
|---|---|---|---|
| ≤0.3s | 1.4s | 3.4s | 1.2s |
| ≤1s | 4.7s | 11.3s | 4.0s |
| ≤2.5s | 11.8s | 28.2s | 10.0s |
| 2.4–3.87s | 11.3–18.2s | 27.0–43.6s | 9.6–15.5s |

### 3.3 读法

1. **频率侧已不是主要矛盾**：5 点方案在 C≤1s 时，日成本只有 7–19 秒——即使按 B（含大量开发期直派）也 <0.5 分钟/天。
2. **真正的不可承受项是 `N_eff × C`**：C=2.4s、N=4 时，**每次边界让该会话多等 9.6s**；N=8 时 19.2s。这与 L-SPEED 的"单写者车道"结论一致——**只要车道仍是单 permit，边界快照的"低频"救不了并发延迟**。
3. **降低 C 的优先级高于降低频率**：C 从 2.4s → 0.3s（O(Δ) 改造）使 N=4 的墙钟从 9.6s → 1.2s；仅降频率（3 点 vs 5 点）只省 1.5–1.6× 次数，对墙钟无改善。
4. **P2（task 边界）前先算**：41/天 × C，C=2.4s ⇒ 98s/天；C=0.3s ⇒ 12s/天。若加 P3（写工具前置，约 966 次/天 eureka 写），C=2.4s ⇒ **38.6 分钟/天**，不可接受。

---

## 四、三族时机点合理性核对

| 点 | 保留？ | 理由 | 建议 |
|---|---|---|---|
| Geass 始 | ✅ | 前状态，撤销用的唯一正确目标 | 必须 |
| Geass 末 | ✅（改为终态触发） | 捕获执行后状态 + 失败中途写入（19/149） | 挂 `execution_succeeded/failed`，不挂进程退出 |
| Homura 始 | ✅ | 前状态（`.anchors` 单文件级，最便宜） | 必须 |
| Homura 末 | ✅（改为终态） | 捕获锚点写入结果（5/24 失败） | 挂终态 |
| GN-004 始 | ✅ | 唯一保护真实工作区的点（其写面仅 `sandbox/**`） | 必须 |
| GN-004 末 | ❌（默认不需要） | 对 worktree 零副作用；且 67.8% 失败 ⇒ 高频缺失 | 若要回滚 sandbox 产物再补（`finally`） |

**补充判定**：
- "Geass 结束 = 接受" **不成立**（§2.2）。正确边界 = `human_approved`（接受，但尚未写）+ `execution_succeeded`（写后）。**5 点方案用"Geass 结束"近似"执行后状态"，语义上可接受，但它不携带"接受"信息**——接受信息在 U1 账本，不在快照。
- "GN-004 结束" 唯一有价值的用途是 sandbox 证据回滚；**对"工作区回滚"这一主目标，起点已充分**。
- **零 step 会话**（GN-004 54、Homura 16、Geass 9）在 5 点方案下会产生"无变化快照"；实现时应按 `changed_files` 为空直接跳过（省 9% 左右）。

---

## 五、查询语句与原始计数（可复算）

> 所有 DB 连接均 `file:...?mode=ro` + `PRAGMA query_only=1`；日志按行 `rb` 流式扫描；无写操作。

### Q1 账本总量与事件类型

```powershell
python - <<'PY'
import io,json,collections
p=r'D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl'
et=collections.Counter(); n=0
for line in io.open(p,encoding='utf-8',errors='replace'):
    line=line.strip()
    if not line: continue
    n+=1; et[json.loads(line)['event_type']]+=1
print(n, et.most_common())
PY
```

原始计数：`lines 2820`；`accepted 589 / question_asked 589 / human_approved 362 / dispatch_started 353 / execution_started 350 / human_rejected 208 / execution_succeeded 207 / execution_failed 149 / recovery_required 7 / record_finalized 6`。

### Q2 三族派发（账本 A）

```powershell
# 逐行读 dispatch_started，取 payload.agent，大小写归一后计数
# 结果：GN-004 180 / Geass 149 / Homura 24；distinct submission 353（每 submission 恰 1 次）
```

原始计数：`dispatch_started 353`；`dispatch per submission: Counter({1: 353})`；活跃日 44；跨度 2026-08-16 → 2026-10-29。

### Q3 核会话表（B）

```sql
SELECT agent, count(*) FROM session GROUP BY agent ORDER BY 2 DESC;
-- eureka 1737 / Homura 390 / general 384 / GN-004 279 / build 217 / explore 124
-- homura 88 / Geass 62 / f23test 32 / gn004 29 / geass 8 / e6ctl 4  （总 3697）
-- 归一：Geass 70 / Homura 478 / GN-004 308 / 合计 856
SELECT datetime(min(time_created)/1000,'unixepoch','+8 hours'),
       datetime(max(time_created)/1000,'unixepoch','+8 hours') FROM session;
-- 2026-08-14 13:54:23 → 2026-10-29 19:45:24
```

### Q4 各家族 step 数（`step-start`）

```sql
SELECT s.agent, count(*) FROM session s JOIN part p ON p.session_id=s.id
WHERE json_extract(p.data,'$.type')='step-start' GROUP BY s.agent ORDER BY 2 DESC;
```

原始计数（全库）：`eureka 5101 / Homura 1222 / GN-004 1030 / general 758 / build 698 / explore 341 / homura 229 / Geass 163 / f23test 147 / gn004 111 / e6ctl 25 / geass 11 / 合计 9836`。
治理归一合计 **2,766**（28.1%）；分族：Geass 174、Homura 1,451、GN-004 1,141。

### Q5 eureka 根会话与分母

```sql
SELECT count(*) FROM session WHERE agent='eureka';                      -- 1737
SELECT count(*) FROM session WHERE agent='eureka' AND (parent_id IS NULL OR parent_id=''); -- 874
```

治理子会话的 distinct parent 并集 = **313**（其中 eureka 236 / NULL 48 / build 22 / f23test 2 / GN-004 1）。

### Q6 失败/成功（账本链）

```powershell
# 对每个 dispatch 的 submission，看链尾 event_type
# GN-004: succeeded 58 / failed 122；Geass: 130 / 19；Homura: 19 / 5
```

### Q7 task 工具派发（C）

```sql
SELECT json_extract(data,'$.state.input.subagent_type') t, count(*)
FROM part WHERE json_extract(data,'$.tool')='task' GROUP BY t;
```

原始计数：`eureka 875 / general 396 / explore 126 / Homura 30 / GN-004 29 / Geass 12 / unknown 3`（合计 1,471；跨 36 活跃日 ≈41/天）。

### Q8 事件日志（补充边界锚点）

```powershell
# 逐行解析 events.jsonl，统计 event_type 与 checkpoint_ref 前缀
```

原始计数：`10,167` 行；`状态_标注 7,811 / permission_裁决 2,298 / 审查_结论 58`；`checkpoint_ref` 前缀 `submission:* = 1,413`（与 L-RB §5.4 一致）。

### Q9 核日志佐证（活动未中断）

```powershell
# 425MB 流式 rb 扫描，17.8s
# 原始：lines 1,540,589；含 'agent=GN-004' 10,613 行、'agent=Homura' 1,661、'agent=Geass' 251
# 最后 12 天：10-30 GN-004 737；10-31 GN-004 2；11-01 GN-004 1,101 / Geass 26
```

> 注意：日志 `agent=` 是 permission 求值行，**不是派发计数**；仅用于证明"dev 库截止 10-29 之后活动仍在继续"（⇒ B 口径尾部缺失）。

---

## 六、数据完整性说明与不可判定清单

### 6.1 口径偏差（三条）

1. **A 是下界，不是全量**：账本只记 `governance_submit` 路径。直连 `task`（C 口径 71 次）、U0 adapter 直建、测试脚本直建（B 口径 478 个 Homura 中 369 个无 parent）**都不在账本里**。A/B 差 2.4×（353 vs 856）。
2. **B 是"会话行"不是"派发"**：resume 续接不新建行（漏计）；session 清理/轮转会删行（漏计）；不同 DB 之间不可相加（dev 库 3,697 行 vs 主库 1,541 行，eureka 1737 vs 37）⇒ **B 只是"本机某一段时间的观测"，不是全历史**。
3. **B 的时间窗与 A 不同**：A 到 2026-11-01，B 到 2026-10-29；10-30～11-01 只有 A（且账本该段派发极少：11-01 仅 2 条 submission 引用）。日志显示该段 GN-004 仍在跑（11-01 1,101 行）⇒ **B 尾部缺失，A 头部（08-08～08-16）缺失**。

### 6.2 当前不可判定

| # | 项 | 缺什么 |
|---|---|---|
| U1 | 产品运行期（非开发期）的真实三族派发比例 | 需 Cherry 端真实会话画像；dev 库被测试/直派污染（Homura 369/478 无 parent） |
| U2 | `bash` 真实写文件次数 | data JSON 无统一写标记；55,894 仅为调用上限 |
| U3 | `apply_patch` 是否存在/被使用 | 需确认核侧工具面；本轮未逐工具枚举 |
| U4 | 5 点方案的**实际实现形态**（进程 exit / 账本终态 / hook 点） | 尚无实现；本报告按"语义点"折算，不等于最终代码位置 |
| U5 | 单次 C 在 **70k 候选 + 健康锁** 下的独立复测 | 2.4s 为既有实测（L-STAT §8.1），本轮只读未复跑；负载敏感 |
| U6 | 同 worktree 的真实 `N_eff`（产品端） | 需产品并发画像（L-SPEED U-6） |
| U7 | 三族"零 step 但有写"的可能性 | 无 step-start 时是否仍执行工具，未核；按 opencode 结构 unlikely（推断） |
| U8 | 失败派发（GN-004 122/180）是否已产生 sandbox 写入 | 无执行期文件指纹证据 |
| U9 | 用户正文直接编辑的实际频次 | 无事件源；完全不可观测 |
| U10 | 5 点 vs 3 点在"部分失败回滚"上的实际收益差 | 需故障注入活测（本轮禁启停） |

### 6.3 未闭合声明

- 本文件**只提供频率量化、覆盖分析与成本公式**，**不下最终战略结论**（那是 GL-TRIG / 人类裁决）。
- 所有数字均附查询或原始计数；标 `推断` 者为外推。
- **不宣称闭合**：U1–U10 全部未闭合，尤其 U1（产品画像）与 U4（实现形态）会直接改变结论。
