# GN-004 验证请求 · 2G / A1-02「是否存在巧妙压在 1536 以下的方案」

> **身份**：W3-I（测量/验证设计叶）｜2026-11-08｜**静态准备，未跑 live、未改产品码/current-note/public/用户 DECISION_SHEET**。
> **用途**：作为 **GN-004 独立审查的输入**（不是审查结论）。本文件**不批准 2G、不写永久 2G、不替人类裁决**。
> **同构关系**：`2G`（01 卷）↔ `VGB2-A1-02`（02 卷）↔ `VGB2-02`（vgb2 卷宗）为**同一裁决**，只裁一次、不重复。
> **决策规则（人类原话语义）**：**成立 → 直接按优化法做，不呈裁；不成立且存在语义分歧 → 充分展开后升级 R**。

---

## 一、要 GN-004 回答的问题（结构化）

### Q1（核心）
是否存在一个**真正满足以下全部条件**的「巧妙压 1536」方案？
1. **冷构建语义**：`tsbuildinfo` 从零（或等价 fresh 状态），不是暖增量复用；
2. **覆盖语义不变**：与被测的 `typecheck:web` 完全相同的文件集/诊断口径，不做「只查部分/跳过未改」的语义放宽；
3. **可复现**：≥3 次独立运行，peak child / total RSS 均 **<1536MB**；
4. **时间内**：在 §4.16 时间墙内（单次测试 ≤5min；重载运行器例外与审批不变）；
5. **不改产品契约**、不引入未授权依赖。

→ **是**：给出方案 + 3 次证据 + 与 `resource_opt` A2–A5 的差异说明；**执行方直接做，不呈裁**。
→ **否**：进入 Q2。

### Q2（语义分歧判定）
若 Q1 为「否」，则「唯一可行路径是否必须改变语义」？
- 备选语义：暖 cache 作为官方口径 / 分段 typecheck / 文件分 shard / CI cache 还原 / 只对改动集检查 / 提高 CI 机器内存。
- 问：**这些语义改变是否可接受？** 若可接受，走 Q3；若不可接受（即「冷构建 + 全量」是硬门槛），走 Q4。

### Q3（若接受语义改变）
「A + D」是否可接受：**暖增量 cache 为主路径 + 冷构建 `BLOCKED` 作为诚实残余接受（不申 2G）**？
- 是：登记残余 owner + 失效条件（`.tsbuildinfo` 被清理 / 源码大改触发全量 / CI 冷验证缺失），结案，不升 R。
- 否：走 Q4。

### Q4（仅当冷构建是硬门槛且无巧压方案）
是否升级 R？可选项与代价：
- **B** 永久 2G（需人类 + GN-004 + 四锚更新；当前 GN-004 不同意永久 2G）；
- **C** 一次性 2G 诊断（单轮人类授权 + `--rss-limit-mb` 例外；只产诊断结论，不改稳态）；
- **D** 分段 typecheck 工程（改构建配置；需 owner + 覆盖语义重新论证）；
- **E** CI 专用更高上限（仅 CI，不改本地门；需人类批准与证据）；
- **F** 接受冷构建不可在 1536 下验证（登记残余，不申 2G）。

### Q5（约束确认）
请 GN-004 明确：**S5_REPLAN 不得新增永久 2G 约束；资源门仍按 AGENTS §4.16（1536 仅重载运行器例外 + 人类审批）；`BLOCKED` 不得改写 PASS。**

---

## 二、现有证据（静态、复算确认）

来源：`test_reports/f24gb/channelA/static/final/vgb2_dossier_20261107.md §二`；`resource_opt/results.json`；`f39 ledger/w1_closure_ledger.md W1-19/W1-20`。

| 口径 | 变体 | 状态 | peak child / total (MB) | 备注 |
|---|---|---|---|---|
| 暖增量 | 标准 `typecheck:web` | **PASS** | 1241.7 / **1269.2** | A0 |
| 暖增量 | `--singleThreaded` | **PASS** | 1028.9 / **1056.5** | A0s |
| 暖增量 | A0s 复跑 | **PASS** | 1059.2 / **1086.7** | A6 |
| 暖增量 | 原生 exe + single | **PASS** | 1121.6 / **1149.1** | A1 |
| 暖增量 | 本轮 `L0-e-web` | **PASS** | 1068.8 / **1096.3** | ref `USER-20261107-RSS-1536` |
| 冷构建 | 原生 exe + single（基线） | **BLOCKED** | 1587.7 / **1615.3** | A2 |
| 冷 + GC | `GOGC=20 GOMEMLIMIT=1024MiB` | **BLOCKED** | 1520.8 / **1548.3** | A3 |
| 冷 + GC | `GOGC=10 GOMEMLIMIT=900MiB GOMAXPROCS=1` | **BLOCKED** | 1536.1 / **1563.6** | A4 |
| **冷 + 全旋钮** | `--incremental false` + GC 全旋钮 | **BLOCKED** | **1510.5 / 1537.9** | **A5；超 1536 约 1.9MB；有效子进程预算 ≈1508.4，差 ~2.1MB** |

补充事实：
- `tsgo` 为原生 Go 二进制，`NODE_OPTIONS` 无效；有效旋钮 = `--singleThreaded` / `GOGC` / `GOMEMLIMIT` / `GOMAXPROCS` / 增量 cache。
- GC 只能回收垃圾，**不能压缩必须常驻的类型/符号表**——不是「再跑一次」可解决。
- 2G **未获批、未使用**；GN-004 D 资源审查（`ses_e4caaab1cffeZ4JpSmuUGPCLAT`）为**警示放行；当前不同意永久 2G**；建议暖增量/分段/一次性诊断。
- f39 `W1-19`：R4-7 child 1526.9 + adapter 27.5 > 1536 → `BLOCKED(resource)`；`W1-20`：typecheck web 历史 5 组 child 1513.1–1744.3MB 均 `BLOCKED`。

---

## 三、候选「巧压」方案与可验证判据

> 每项都必须以「**冷构建 + 全量语义 + ≥3 次 <1536 + 墙内 + 不改契约**」为总判据；不满足者不得称「成立」。

### C1 · 暖增量 / `.tsbuildinfo` 保留（已知 PASS，但不是冷构建）
- 做法：保留仓库既有 `.tsbuildinfo`；`typecheck:web` 用 `--singleThreaded`；不 clean 后测量。
- 可验证判据：`typecheck:web` exit 0；peak total <1536；`.tsbuildinfo` 存在且新鲜；**明示这是暖口径**。
- 判定：**不满足 Q1 的「冷构建语义」**；只能作为 Q3 的「暖 cache 主路径」候选。
- 失效条件：`.tsbuildinfo` 被清理 / 源码大改触发全量 / CI 无 cache。

### C2 · 分段 typecheck（split tsconfig / 子工程 / shard）
- 做法：把 `tsconfig.web.json` 拆子工程或按目录分 shard，分别检查。
- 可验证判据：**每段**冷构建 peak total <1536；**全部段并集的文件集 = 原文件集**（集合相等，非子集）；诊断口径不变（同 compilerOptions）；总墙 ≤ 允许值；≥3 次复现。
- 判定：若能满足 → Q1 成立（工程手段，不改语义）；若只能靠「跳过未改文件」→ 属语义放宽，进 Q2。
- 风险：改构建配置（owner）；覆盖语义需重新论证；shard 间共享符号表可能反而抬高总峰值（需实测）。

### C3 · 进程树瘦身（减少 wrapper / 直调原生 exe）
- 做法：确认 total − child 的差值来源（A5 中 total−child ≈ 27.4MB）；直接调用 `tsgo` 原生 exe，去掉多余 node wrapper/loader。
- 可验证判据：同命令同覆盖下，total peak <1536；进程树内无重复 node/tsgo 实例；对比 child 与 total 的差值下降 ≥所需 ~2.1MB。
- 判定：若差值是 wrapper 造成且可消除 → Q1 可能成立。

### C4 · 并行降宽 / 单线程
- 做法：`--singleThreaded`（已用）；再试 `--maxWorkers=1` / `--no-file-parallelism` / 限制并行诊断。
- 可验证判据：peak total <1536；覆盖不变；墙内。
- 判定：已知 single 有效（暖），冷构建仍需实测是否够 ~2.1MB。

### C5 · GC / 内存旋钮
- 做法：`GOGC` / `GOMEMLIMIT` / `GOMAXPROCS` 组合（A3/A4 已试）。
- 可验证判据：peak total <1536；不触发 OOM；覆盖不变。
- 判定：A3/A4 未过；A5 组合最好仍 1537.9。**除非找到新组合，否则判「不成立」**。

### C6 · `--incremental false` 与 cache 策略
- 做法：A5 已用 `--incremental false`；反向可试「保留最小增量状态以降低全量符号驻留」。
- 可验证判据：冷语义下 peak total <1536；若依赖增量状态则属暖口径。
- 判定：需实测；A5 已是该方向最好成绩。

### C7 · 工具链拆分（node/web 分跑、两遍式）
- 做法：node typecheck 与 web typecheck 已分开；再拆 web 为两遍（先 emit 声明再检查 / 先粗后细）。
- 可验证判据：每遍 peak <1536；并集覆盖 = 原覆盖；总墙内。
- 判定：可能降单遍峰值，但总时长与语义需论证。

### C8 · CI cache 还原（把冷构建变成「从缓存恢复」）
- 做法：CI 从已知好的 `.tsbuildinfo` cache 恢复后运行。
- 可验证判据：恢复后 exit 0、peak <1536；**明确这是暖语义**。
- 判定：属 Q3 语义改变，不是 Q1 冷构建。

### C9 · Profile 定位峰值来源（诊断，不是方案）
- 做法：对 A5 冷构建做 heap/profile，定位常驻类型/符号表峰值（是否可裁剪/懒加载）。
- 可验证判据：给出 ≥2.1MB 的可执行削减点 + 原型实测 <1536；否则只能作为「为何压不下去」的证据。
- 判定：若找到可执行削减点 → Q1 可能成立；否则作为 Q2 的「不成立」证据。

### C10 · 仅检查改动集 / 跳过未改
- 做法：按 git diff 只检查改动文件。
- 可验证判据：覆盖 = 全量？**否** → 语义放宽。
- 判定：直接进 Q2（语义分歧），不算 Q1 成立。

---

## 四、验证执行口径（供 GN-004 / 后续实测叶）

- **唯一入口**：F40 `test_reports/_harness/test_entry_adapter.py`。
- **1536 例外**：仅 cherry renderer-browser / web typecheck 重载运行器，且须人类审批 `--rss-limit-mb 1536 --approval-ref <ref>`；**不得再高**。
- **冷构建判定**：在**临时副本**中移除 `.tsbuildinfo`（不改仓库原状态）或使用 clean temp dir；记录 temp 路径与 SHA。
- **采样**：每个候选 ≥3 次独立运行；记录 `peak_child`、`peak_total`、wall、exit code、coverage 文件集。
- **判据**：三次均 exit 0 且 `peak_total < 1536` 且文件集相等 → Q1 成立；任一不满足 → 该候选不成立。
- **红先证**：对「<1536」判定函数做反事实（喂 1600MB 必须判不成立）与正向（喂 1500MB 判成立）两跑。
- **器械自检**：确认 RSS 读数来自 `ctypes.GlobalMemoryStatusEx`/psutil 且采样确实发生；进程树 owner 正确；否则 `UNDECIDABLE`。
- **不得**：把 `BLOCKED(resource)` 写成 PASS；不得以「暖跑过了」冒充冷构成立；不得自行升 2G。

---

## 五、本叶的明确边界

- **不批准 2G**；本文件仅为 GN-004 的问题与证据包。
- **不写永久 2G**；S5_REPLAN 的任何「永久 2G」表述都应删除。
- **不替 GN-004 下结论**；结论由独立审查 + 人类裁决产生。
- **未跑 live/未测资源**：上表数值均为既有证据的复述，不是本轮实测。

---

*W3-I（测量/验证设计叶）｜2026-11-08｜供 GN-004 独立审查；未跑 live、未改产品码/current-note/public/用户 DECISION_SHEET*
