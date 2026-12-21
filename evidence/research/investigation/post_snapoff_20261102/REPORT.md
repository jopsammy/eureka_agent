# 快照关闭后的策略调查（GL-TRIG · 2026-11-02）

> 调查性质：**只读研究 + 计算 + 方案设计**。未改配置、未启停 dev/核/桥、未 kill 进程、未写 `public/`、`.trae/rules/`、`AGENTS.md`、`opencode/`。
> 本次写入 = `test_reports/investigation/post_snapoff_20261102/` 下 4 叶证据文件 + 本报告（证据域）。
> **结论仅供人类裁决；本组不宣称闭合。**
> 证据等级约定：**[实证]** 直接观测/查询原始数字；**[源码]** 源码读取；**[推断]** 由证据推理，未直接观测。

---

## 〇、结论摘要（五问，给决策用）

| # | 人类意图 | 一句话结论 | 证据等级 |
|---|---|---|---|
| **1** | 行为验证 | **开关对新实例生效、对旧实例无效**：新 run `f1583656` 严格 tracking=0；旧 run `d7059e1e` 在配置写入（04:39:43）与 reload（04:41:02）之后**仍持续 tracking**（边界后 71 条，末 21:10:13Z 仍在写）。`/config/reload` 只作用于收到请求的进程（PID 34132），到不了无监听口的旧实例（推断 PID 17444）。**单步延迟/吞吐的因果变化当前不可判定**（无同负载 OFF 对照）。 | 实证 + 源码；因果=不可判定 |
| **2** | 触发时机收缩 | 5 时机点（Geass/Homura 始末 + GN-004 始）频率：**7.0 次/天**（治理账本口径）/ **18.5 次/天**（核会话口径）；约 **1.6 次/会话**。**语义严重不足**：只覆盖三族自身写，**漏网 71.9% 的 step**（业务叶/主线程直写/bash/apply_patch/用户正文编辑全漏）。"Geass 结束 = 接受"**不成立**（接受发生在执行之前）。单次成本必须压到 **≤0.3s（N=4 时墙钟 1.2s）** 或 **≤1s（低频、N 小）** 才可承受；现况 2.4–3.87s 在 N=4 时每次边界 **9.6–15.5s**，不可接受。 | 实证（频率/覆盖）+ 公式 |
| **3** | O(Δ) 最小组合 | **题述组合（add→write-tree→commit-tree→update-ref）不是 O(Δ)，70k 下 1432–1539ms，<0.3s 不可达**——瓶颈是 `write-tree` 的 cache-tree 全量重建 O(F)（1293.6ms/1456ms）。**真正可达 <0.3s 的是单进程 `git fast-import`（commit + from + M/D）**：70k 实测 **217–233ms**；10k 208.8ms；55k-dir 宽根 342–360ms（边缘）；55 万推断 0.24–0.38s（不保证）。fsmonitor 真实生效（含独立 gitdir），但只加速 tracked-only，**不加速 `ls-files --others`（O(D)）**，对完整 `status` 净负收益。 | 实测（强）+ 推断 |
| **4** | 工程 vs 产品 | 差**数量级**且**多条结论不可搬**：本工程无 commit（`seed()` 恒失效）、66k 未跟踪主体是 `modules/`（非三参考仓）、双实例共 worktree、0B 陈旧锁 15 天；产品有 git 历史（seed 生效）、单实例多会话、仓小 1–2 个量级。**"产品默认关快照"与 f28 在建回滚能力冲突**，不能直接搬。 | 实证 + 推断 |
| **5** | 冲突面 / 独立并行 | **3 强 + 4 弱冲突**。**能独立并行**——但只限「只读分析 + 自管/独立 offset 实例 + 独立临时被测仓」；**不能**并行「改 `opencode/` 基线 / 停启共享核桥 / 热改共享配置 / 清共享影子仓」。最大冲突点 = **共享核 4096 / 桥 8770 的单窗口**（f27/f34/f36/f37 全在排队）。独立 cwd（副本）是快照隔离的**唯一**手段；仅换 offset/SI **不隔离快照**。 | 实证 + 源码 |

---

## 一、组级拓扑复核与组级契约

**拓扑复核（rules-7 §十一）**：
- 本组 = 1 组级语义层（GL-TRIG，持有五问结论 + 术语/基线/事实更正常量）+ 4 叶。
- 4 叶证据面互不重叠：L-VERIFY（运行态日志/DB）、L-TRIG（治理账本/核库频率）、L-ALGO（临时仓算法）、L-CONFLICT（支线/资源/产品差异）。
- 无叶间共享可写面（各写各的 `L-*.md`）；组级产物 = 本 REPORT，由我（组 lead）消费后交人类。深度 = 组 lead 下 1 层叶，无空壳层。
- 资源：派发时 avail 10,299MB（过 6,144 门）；收尾时 avail 5,006MB（5 个 opencode 进程），**未再 spawn**。

**组级契约（叶共用口径，防漂移）**：
1. **严格 tracking 口径**：必须用行首正则 `^timestamp=(\S+) level=\S+ run=(\S+) message=tracking hash=`，并按 `cwd="D:\\eureka_agent"` 过滤。朴素 `grep` 会被 permission 评估行污染（曾把 `f1583656` 误计 3 条）。
2. **"派发"三口径并列**：治理账本 A（下界）/ 核会话表 B（含开发期直派）/ task 工具 C（最窄），任何单一数字不得当"真值"。
3. **成本口径**：日成本 = `f×C`（串行等价）；用户感知 = `N_eff×C`（并发墙钟）。两者不可混用。
4. **事实更正**：66k 未跟踪主体是 `modules/`（66,310/72,427），**不是**三个参考仓；"给三仓加 ignore 止血"作废。

**组级独立复核（我本人，非叶）**：[实证] 严格行首 + `cwd` 过滤后，**边界（20:43:54Z）之后唯一的 tracking 来源是 `d7059e1e|D:\\eureka_agent`，计数 71，末 21:10:13.695Z**；其它大量 run id 属其它 cwd/项目（全局日志），不参与本结论。影子仓 `index.lock` = 0B / mtime 2026-10-17 14:46:06；`index` = 541,252B / mtime 2026-10-17 14:46:04。

---

## 二、问题 1：行为验证

### 2.1 判断

**开关是有效的，但只对"配置生效后启动的新实例"有效；对本 worktree 里那个长期存活的旧实例无效。**

| 观测 | 原始数字 | 等级 |
|---|---|---|
| 新实例 run `f1583656`（推断 PID 35360，04:43:54 启动）严格 tracking | **0** | 实证 |
| 旧实例 run `d7059e1e`（推断 PID 17444，17:12 启动）边界后 tracking | **71 条**，末 `21:10:13.695Z`（查询时仍在写） | 实证（组 lead 复核） |
| `POST /config/reload` 落点 | 打到 `127.0.0.1:4096` = PID 34132（run `cc674d95`）；**PID 17444 无监听端口** | 实证 |
| `Config.get()` / `reload()` 语义 | InstanceState 缓存；`reload()` 只 invalidate **本进程** | 源码 `config.ts:604-609/635-646` |
| `enabled()` | `(config.get()).snapshot !== false`，false 时 `track()` 直接 return | 源码 `snapshot/index.ts:167-170, 318-322` |
| snapshot 自身开销 | `track()` 尾部 p50 **3,301ms** / p95 7,443ms / p99 11,876ms（n=3,502），每回合 2–3 次 | 实证（下界） |
| 单步 P50（DB） | ON 样本（旧实例长任务）p50 **68,649ms**；OFF 样本（本调查短事务）p50 **4,656ms** | 实证，但**负载不同** |
| 吞吐（DB） | ON 1.98 msg/min；OFF 11.85 msg/min（全部为本调查链） | 实证，但**因果不可归因** |
| 副作用 | 新实例 0 条 snapshot WARN/ERROR；旧实例边界后 22 条 `failed to add`（index.lock 竞争）；`failed to list`=0 / `failed to restore`=0；会话正常推进（20:46 后新建 6 会话、96 条消息完成） | 实证 |
| revert/restore 现状 | 全日志 restore=1（2026-10-15）、reverting=5（末 2026-10-13）；边界后均 0 | 实证 |
| 关后回滚能力 | 新会话无 snapshot 基线（`processor.ts:111/434/445` → `ctx.snapshot=undefined`；`revert.ts:70-71` 仅在 `session.revert.snapshot` 存在时 restore） | 源码 + 推断 |

### 2.2 方案

1. **要让本 worktree 真正止血**：重启旧实例（推断 PID 17444）。它无监听端口，`/config/reload` 到不了；重启后它会重读已含 `snapshot:false` 的配置。**这会中断该实例上的全部在飞会话**（含 f37/f28/f25/f26 当前会话）⇒ 需人类裁决 + 协调窗口。
2. **不需要重做配置**：文件已是 `snapshot:false`，新实例已验证生效。**不要**再加 `snapshots`（v2 复数键），避免双键歧义。
3. **验收判据（可执行）**：重启后对 `cwd="D:\\eureka_agent"` 做 10 分钟严格统计，`tracking hash=` 新增数应 = 0；影子仓 `index` mtime 不再变化。

### 2.3 风险 / 授权点

- **重启旧实例 = 强授权点 + §4.15 协同**：会打断全部在飞支线会话；须人类批准并在协同窗口执行。
- 单步延迟/吞吐的**因果增益当前不可判定**：缺"同负载、同类任务、snapshot 开/关"的对照样本。B 窗口的"变快"几乎全部来自本次调查的短事务子代理。**不得把 6,288ms/13.83 msg/min 当作关快照的收益。**
- 关快照后**新会话失去文件级回滚基线**（历史已存 snapshot 的会话仍可 restore）；这与 f28 的产品回滚计划存在语义冲突（见 §六）。

---

## 三、问题 2：触发时机收缩（三族 5 点）

### 3.1 判断

**频率侧可行，语义侧不够。**

#### 频率（两口径并列，勿单用）

| 口径 | 三族派发 | 5 点折算 | 次/天 | 次/会话 |
|---|---|---|---|---|
| A 治理账本（下界，75 天/44 活跃日） | 353（Geass 149 / Homura 24 / GN-004 180） | **526** | **7.01** | ~0.89（/589 submission） |
| B 核会话表（含开发期直派，76 天/53 活跃日） | 856（Geass 70 / Homura 478 / GN-004 308） | **1,404** | **18.47** | ~1.61（/856） |

- 3 点 vs 5 点：A 4.71 vs 7.01（1.49×）；B 11.26 vs 18.47（1.64×）。
- 仅治理会话口径：现况"每 step×3" = 8,298 → 5 点 1,404，**5.9× 降幅**。
- 但治理三族 step 仅占全库 **28.1%**（2,766/9,836）。

#### 语义覆盖（关键）

| 场景 | 5 点判定 | 依据 |
|---|---|---|
| Geass 写 `public/**` / Homura 写 `.anchors/**` | **覆盖**（失败路径需 `finally` 终态） | Geass 失败 19/149；Homura 5/24 |
| GN-004 写 `sandbox/**` | **部分**（sandbox 产物无 end 不可回滚） | 122/180 = **67.8% 失败** |
| 业务 general 叶直接改文件 | **漏** | general 占 step 7.7% |
| eureka 主线程直接 write/edit | **漏** | eureka 占 step **51.9%** |
| bash / apply_patch 写 | **漏** | 无统一写标记 |
| 多业务叶同仓并行写 | **漏 + 危险** | 全树 restore 会抹掉他人已接受断面 |
| 用户正文直接编辑 | **漏** | 无任何事件 |
| 直连核 out-of-band 写 | **漏** | 无边界 |

**漏网面合计占 step 71.9%**（eureka 51.9% + general 7.7% + build 7.1% + explore 3.5%）。

**两条语义更正（实证）**：
1. **"Geass 结束 = 接受"不成立**：207 条完整链全为 `accepted → question_asked → human_approved → dispatch_started → execution_started → execution_succeeded` ⇒ **接受（human_approved）发生在执行之前**；"结束点"应挂 **submission 终态**（`execution_succeeded/failed`），不是进程退出。
2. **GN-004 结束点对工作区不必要**：其写面仅 `sandbox/**`，对真实 worktree 零副作用；且 67.8% 失败会高频缺失。

### 3.2 方案（频率/成本）

```
日成本   = f_day × C                （串行等价，秒/天）
会话成本 = f_session × C
并发墙钟 ≈ N_eff × C                （N_eff = 同 worktree 同时刻排队写者数，单 permit 车道）
f_day(5点) = [2(N_Geass+N_Homura) + N_GN004] / D
```

| C 档 | 日成本 A(7.01) | 日成本 B(18.47) | 会话成本 B(1.61) | 并发墙钟 N=4 | 判断 |
|---|---|---|---|---|---|
| **≤0.3s（无感）** | 2.1s | 5.5s | 0.48s | **1.2s** | ✅ 可放心开 |
| **≤1s（可接受）** | 7.0s | 18.5s | 1.61s | 4.0s | ✅ 低频可接受 |
| ≤2.5s（勉强） | 17.5s | 46.2s | 4.02s | 10.0s | ⚠️ N≥4 可感 |
| 现况 2.4–3.87s | 16.8–27.1s | 44.3–71.5s | 3.85–6.22s | **9.6–15.5s** | ❌ 多会话不可接受 |

**可以下压到什么地步**：频率侧已不是主矛盾——5 点在 C≤1s 时日成本 <0.5 分钟/天。**真正的不可承受项是 `N_eff × C`**：只要仍是单 permit 车道，C=2.4s、N=4 ⇒ 每次边界多等 9.6s。**降 C 的优先级高于降频率**（C 2.4s→0.3s 使 N=4 墙钟 9.6s→1.2s；3→5 点只省 1.5–1.6× 次数，对墙钟无改善）。

**最小补丁建议（叶建议，非组级裁决）**：
- **P1（+submission 终态）**：把"结束点"从进程退出改为账本终态（含失败路径），+4.7/天。**最小、最贴语义**。
- **P2（+task 返回边界）**：覆盖业务叶写，~41/天（C=2.4s ⇒ 98s/天；C=0.3s ⇒ 12s/天）。**覆盖业务写的唯一低成本档**。
- **P3（写工具前置）**：~966/天，C=2.4s ⇒ **38.6 分钟/天，不可作默认**。
- **P4（bash 缺口）**：非边界快照能解，需文件系统脏集（fsmonitor/RDCW/USN）。
- **P5（并行安全）**：边界快照必须配 `changed_files[]` 的 file-level revert，禁用全树 `restore`（s0601 契约变更）。

### 3.3 风险 / 授权点

- **5 点方案单独落地 = 主动接受"71.9% 的写无快照"**。若人类目标是"治理边界可撤销"，够；若目标是"任何 agent 写都可撤销"，**不够，必须叠加 P2/P4 且接受成本**。
- 频率数字含开发期直派（Homura 369/478 无 parent），**不能当产品频率**。
- 强约束：任何实现都涉及 `processor.ts` / 治理边界 ⇒ **改 `opencode/` 基线**（§4.2 红线）或新增 API，需人类裁决。

---

## 四、问题 3：O(Δ) 最小组合与算法突破

### 4.1 判断：**题述组合不是 O(Δ)；fast-import 才是。**

#### 题述组合（add → write-tree → commit-tree/update-ref）实测

| 操作 @70k（7k dirs） | median ms |
|---|---|
| 进程底噪 `git --version` | 128.6 |
| `git add --pathspec-from-file`（1 路径） | 210.3 |
| **`git write-tree`（紧接 add 后）** | **1121.8** |
| `git write-tree`（warm，无 add） | 164.5 |
| `commit-tree` / `update-ref` | 127.0 / 128.6 |
| **四段合计** | **1431.8（实测 1416.7–1734.6）** |

- **瓶颈 = `write-tree` 紧接 add 后的 cache-tree 全量重建 O(F)**；perf trace `cache-tree.c:491` = 1293.6ms / 总 1456ms。
- 10k 规模合计 **646ms**；55 万推断 **~8.5–9.5s**。
- **裁决：7k/70k 上 <0.3s 不可达（差 4.8–5.1×）；10k 也不可达（0.65s）。不是进程数问题，是算法问题。**

#### 真正 O(Δ)：单进程 `git fast-import`（commit + from + M/D）

| 规模 | 变更集 | 实测/推断 | <0.3s? |
|---|---|---|---|
| 10k | 1–3 文件 | **208.8ms** | ✅ |
| 70k（7k dirs） | 1–3 文件 | **217–233ms** | ✅ |
| 70k | 1 删 + 新目录 + 1 改 | **264.4ms** | ✅ |
| 55k 文件（55k dirs 宽根） | 1–3 文件 | **342–360ms** | ❌ 边缘 |
| **550k（宽根）** | 1–3 文件 | **推断 0.36–0.38s** | ❌（推断） |
| **550k（窄根 ~7k dirs）** | 1–3 文件 | **推断 0.24–0.26s** | ✅（推断） |

**裁决**：**7k/70k 的 <0.3s 成立（实测 0.22s）；55 万不保证 <0.3s**（取决于根树宽度；宽平根是主要风险）。若要 55 万稳定 <0.3s，需**常驻 `git fast-import` 侧车**（省 ~115ms 进程启动，推断 ~0.24s@55k-dir 根）——未实测。

#### fsmonitor

- **真实生效**，三种形态（普通 `.git` / `--separate-git-dir` / 纯 `--git-dir --work-tree`）均有 `GIT_TRACE_FSMONITOR` 证据 + daemon watching。
- 收益：70k `status -uno` 473→160ms（≈3×）、`diff --name-only` 470→140ms（≈3.3×）。
- **边界**：不加速 `ls-files --others`（O(D) 枚举）；对**完整 `status` 净负收益**（490–578→1415ms）；对 fast-import 完全无关。
- **旧疑点"独立 gitdir 下不生效"→ 证伪：生效。**

### 4.2 方案：落地三档

| 档 | 项 | 判定 | 最小改动点 |
|---|---|---|---|
| **可挂（不改基线）** | 外部只读采集器跑组合 / fast-import 写独立 ref | 可挂，但 **opencode 不消费** ⇒ 仅取证/对照 | 无 |
| **需改基线** | fsmonitor 开启 | `snapshot/index.ts:331` + `core/src/git.ts:386`（2 行）→ 只省 `diff-files` ~300ms | `snapshot/index.ts:331`、`core/src/git.ts:386` |
| **需改基线** | `add()+write-tree` → fast-import | **70k <0.3s 的唯一路径**；需把 `track()`（`index.ts:318-347`）改为构造 fast-import 流，并改 `patch()`（`index.ts:349-380`）为 tree-vs-tree（fast-import 不更新 index）；`restore()` 对 tree 仍成立 | `snapshot/index.ts:340-341/349-380` |
| **需新增旁路** | 常驻 fast-import 侧车 | 55 万稳定 <0.3s 的关键（推断） | 新进程 + 基线小改 |

### 4.3 其他算法 / 空间换时间（复杂度 + 本机可行性）

| 算法 | 复杂度（单次） | 本机可行性 | 备注 |
|---|---|---|---|
| git fast-import | O(Δ + 根宽 + 深度) | ✅ 已实测 | 70k 217–233ms |
| 题述组合 | O(F cache-tree) + O(Δ) | ✅ | 70k 1432ms |
| Merkle 树（自建持久子树 oid） | O(Δ·depth + 祖先条目) | ✅（需侧车） | fast-import 即其工程化 |
| 内容寻址 CAS | O(Δ 字节) | ✅ | 与 git 对象库一致 |
| 滚动校验 RDC/rsync | O(Δ·窗口) | ✅ | 本地盘必要性低 |
| 持久 manifest | O(Δ) 查表 + O(F) 内存 | ✅（需侧车） | watcher 驱动时无 O(F) 扫描 |
| 事件流 RDCW | O(Δ) 实时 | ✅（非管理员；`@parcel/watcher` 已有） | 需处理溢出重扫 |
| 事件流 USN Journal | O(Δ) 实时可回溯 | ❌ 需管理员 | — |
| 批处理 / debounce | 降频不降单次 | ✅（配置） | 与 <0.3s 正交 |
| 内存缓存 index/cache-tree | O(Δ) 查表 | ✅（需侧车） | 免 index 解析 |
| 磁盘 CAS | O(Δ) | ✅ | 写放大 + GC |
| CPU 并行/分片 | O(F/P)（扫描类） | ✅ | write-tree/fast-import 单线程，分片复杂 |
| ProjFS | 按需物化 | ❌ 需管理员/启用功能 | 不适配本目标 |
| reflink | O(1) 元数据 | ❌ NTFS 不支持 | 不能解决"记录哪变了" |

### 4.4 风险 / 授权点

- **fast-import 路径必须改 `opencode/` 基线**（§4.2 零改动红线）⇒ 人类裁决 + 独立支线 + 窗口。**不是纯配置可达。**
- fast-import **不更新 index** ⇒ `diff-files` 会报全量，必须同步改 `patch()` 的 diff 基准（tree-vs-tree），否则会出现"快照变快但 diff 全错"的新缺陷。
- `core.fsmonitor=true` 若写全局 config **会影响全机所有 repo**；只能写影子 gitdir（且新项目 init 仍写 false，需改代码）。
- 55 万 / 常驻侧车均为**推断**，未实测；不得当已知。

---

## 五、问题 4：本工程 vs 最终产品 eurekaagent

| 维度 | 本工程（dev harness） | 最终产品 | 对本方案的影响 |
|---|---|---|---|
| git 历史 | **无 commit**（`rev-parse --verify HEAD` → fatal；`ls-files`=0） | 真实用户仓，有 commit | `seed()` 在本工程**恒失效** ⇒ U≈全树；产品侧 seed 生效，**基础成本更低** |
| worktree 基数 | 未跟踪 **72,427**；`modules/` **66,310**（含 node_modules/dist）；`.trae` 3,297；`.opencode` 205 | 通常 10²~10⁴ 文件 | "66k 主体是三参考仓"**是错的**；"给三仓加 ignore 止血"**作废**（三仓合计仅 3 条目，嵌套仓折叠） |
| 实例拓扑 | **多实例共 worktree**（5 个 opencode 进程）；影子仓单桶；跨进程 `index.lock` 互踩 | 单实例多会话 + 三族子会话 | 开发态多一层跨进程互踩；产品态主要是进程内单 permit 排队 |
| 配置面 | 项目 `.opencode/opencode.json`（116B）+ 全局 21,588B | 随包默认 + 用户项目配置 | 本工程关快照改 1 个 116B 文件；产品要改**默认值/契约**，影响所有用户 |
| 治理三族 | 核内 subagent，同进程同 worktree | 同构 | 三族时机点在产品上**同样只覆盖三族自己的写**，不覆盖业务写 |
| 回滚语义 | 现无 UI 消费；`revert` 5 / `restore` 1；42 次 session revert 的 `session_diff` 全空 | **f28 在建产品级回滚**（revert/unrevert 在 U0 能力清单，HTTP 未接线） | **"产品默认关快照"与 f28 冲突，不能直接搬** |
| 影子锁健康 | `index.lock` 0B / mtime 2026-10-17（15 天）；index 541,252B/6,109 条 | 新装环境无陈旧锁 | 本工程 100% 空 hash 是**状态性放大**，非设计必然 |

**成本/风险结论**：
- **开发 harness**：关快照 = 低风险、纯开关、对新实例立即生效；但旧实例需重启才能全局止血。O(Δ) 改造无消费者（快照已关），暂无法测收益。
- **产品**：关快照 = **高风险设计取舍**（削掉 f28 回滚）；必须改默认值/契约 + 全量用户影响。O(Δ)/fast-import 是产品侧真正需要的（大仓 + 多 agent），但必须改基线。

**不能直接搬运的结论**：
1. "66k 未跟踪主体是三参考仓" → 错，主体是 `modules/`。
2. "每步 7.2s / 11.6s" 的绝对数值 → 依赖本仓无 commit + 66k + 坏锁；产品不可同值外推。
3. "关快照损失可接受" → 本工程成立；产品不成立（f28 在建）。
4. "双实例共库互踩" → 开发 harness 特有；产品不成立，但"进程内 N 会话排队"仍成立。
5. "SI 可隔离快照" → 错，SI 只换端口/核/桥/DB，**不换 worktree ⇒ 同影子仓**。
6. 三族频率 4.7~11.3 次/天 → 含开发期直派，**不能当产品频率**。

---

## 六、问题 5：冲突面与独立并行可行性

### 6.1 冲突面：3 强 + 4 弱

**强冲突**：
1. **共享核 4096 / 桥 8770 的单窗口**——f27（R9/CP-V）、f34（T2/T3）、f36（W6）、f37（B7，现 0/5）全在等；本方案 live 验证会第五个排队。
2. **`opencode/` 基线改造**（§4.2 零改动红线）——"三族时机点"挂 `processor.ts:111/434/445`；"O(Δ)/fast-import"挂 `snapshot/index.ts`。**不改基线只能停在"关快照"这一档。**
3. **配置热改 + 实例缓存**——`.opencode/opencode.json` 按 worktree 生效，覆盖 cwd=D:\eureka_agent 的**全部支线会话**；reload 只对本进程；旧实例无法 reload。

**弱冲突**：cherry 受控写面（§4.2.1 精确列名）、`current-note.md`（单文件主线程所有）、端口 offset、证据域。

**额外语义冲突（易漏）**：**f28 在建产品级回滚**（`revert`/`unrevert` 已在 U0 能力清单，HTTP handler 未接线）⇒ "产品默认关快照"与 f28 方向冲突。
**额外写面漂移**：三族 prompt 双源（`.opencode/agents/{Geass,Homura}/prompt.md` 5,294/10,925B vs `modules/.../agent_config` 5,638/14,614B，GN-004 一致）；[推断] 活源 = `.opencode/agents`，改错源不生效。

### 6.2 独立并行裁决

**能独立并行——但只限「隔离形态」。**

| 并行目标 | 能否 | 理由 |
|---|---|---|
| 只读分析 / 源码研读 / 日志与 DB 只读查询 | **能** | 无共享写面；DB `mode=ro` |
| 纯 git 算法实验（临时仓、合成阶梯、fsmonitor） | **能** | 不经过 opencode；不占核/桥/端口/影子仓 |
| 独立 cwd（副本）+ 独立 offset 实例 + 独立临时被测仓 | **能** | 影子仓 = `<project.id>/<hash(worktree)>`，**不同 worktree 天然不同桶** |
| 仅换 offset / `--self-iteration`（同 cwd） | **不能隔离快照** | SI 只换端口（+20000）/桥/核/DB；**worktree 不变 ⇒ 同一 gitdir** |
| 改配置 / 改基线 / 停启共享核桥 / 清共享影子仓 | **不能** | 见下 |

### 6.3 可执行隔离清单

| # | 面 | 做法 |
|---|---|---|
| 1 | 目录 | 算法实验落 `test_reports/investigation/post_snapoff_20261102/_algo_<tag>/`；实验后精确删除自建目录/PID |
| 2 | 独立 cwd | 仅在必须"不同影子仓"时复制；**排除** `*/node_modules`、`.git`、`test_reports/`；复制后须带 `.opencode/opencode.json`（否则回落全局默认 `true`） |
| 3 | 配置隔离 | 优先 `OPENCODE_CONFIG_CONTENT='{"snapshot":true}'` / `OPENCODE_CONFIG=<file>` / `OPENCODE_DISABLE_PROJECT_CONFIG=1`（**只对自起核有效**；attach 共享 4096 无效） |
| 4 | 禁碰配置 | `~/.config/opencode/opencode.json`（全机共享）；`.opencode/opencode.json`（本 worktree 全支线共享） |
| 5 | 实例 offset | 领 `EUREKA_SPECTRUM_OFFSET=60`（避开 1~10 与近期已用 11/12/13/14/20/21/22/23/31/32/33/41）；领前 bind 实测；append `OFFSET_REGISTRY.md` |
| 6 | CDP/API | 连本实例 `9333+N` / `23333+N`；**禁连 baseline 9333**；vite `5173+N` |
| 7 | 核/桥 | 只读 → attach 共享 4096/8770（不 reload/不重启）；需停杀 → **只用 SI 私面**（核 24096/桥 28770），注明"替代覆盖，非共享面执行" |
| 8 | 影子仓 | 默认不动；验成本 → 临时仓复现；**绝不在** `...\snapshot\global\ee07c444…` 上实验；`index.lock` 仅在协同窗口按「0B + mtime 停滞 + 无持有者」判据删 |
| 9 | 报告落点 | 只写本目录；不写他支线 `test_reports/f2x/**` |
| 10 | 锚点边界 | 不写 `current-note.md` / `.trae/specs/**` / `.eureka/**` / `.anchors/**`；`.trae/documents/**` 仅 append + 变更档 |
| 11 | 资源预算 | 单 dev ≈2.6GB；spawn 门 avail ≥6,144MB；本轮收尾 avail **5,006MB**，**不可再 spawn**；不与 f34/f36 live 窗口叠加 |
| 12 | 装置卫生 | 探针带无窗旗标（py `creationflags=0x08000000`；node `windowsHide`）；循环带 deadline；单轮 ≤5min |

### 6.4 绝对不能并行

1. 改 `opencode/` 基线（`snapshot/index.ts`、`processor.ts`、任何 `packages/**`）——§4.2 红线。
2. 停/重启/替换共享核 4096 或桥 8770——打断全部在飞支线。
3. `POST /config/reload` 或再热改 `.opencode/opencode.json`——改变该进程所有会话语义；且旧实例无法 reload。
4. 删除/重建共享影子仓、删 0B `index.lock`——破坏了共享面，且不可逆。
5. 跨支线清场（按进程名 kill、树杀）——§4.15 明令。
6. 写 `public/**`（s0601）、根 `AGENTS.md`/`rules`、`.opencode/agents/**` 或 `modules/.../agent_config/**`（f37/f25 所有，且双源）。
7. 在 f34/f36/f27/f37 的 live 窗口内叠加本方案 live 验证。

---

## 七、叶台账（rules-7 §四）

| 叶 | 职责 | task_id（原文，由本 lead 从 task 工具结果逐字捕获） | 第二落点 | 状态 |
|---|---|---|---|---|
| L-VERIFY | 开关行为验证 | `ses_e672297e8ffeV1lUiTZnylGpCK` | `test_reports/investigation/post_snapoff_20261102/L-VERIFY.md` | 已完成（调查） |
| L-TRIG | 触发点收缩量化 | `ses_e672281bfffevDi0CbdimM95FO` | `.../L-TRIG.md` | 已完成（调查） |
| L-ALGO | O(Δ) 组合实测 | `ses_e67226834ffeYeFmOeL6yQJptk` | `.../L-ALGO.md` | 已完成（调查） |
| L-CONFLICT | 冲突面与并行隔离 | `ses_e67224e55ffe0IdSGi3EADtevX` | `.../L-CONFLICT.md` | 已完成（调查） |
| GL-TRIG（本线程） | 拓扑复核 / 组级契约 / 独立复核 / 报告 | —（非 subagent） | 本文件 | 已完成（调查） |

> 各叶未自报 task_id（正确，rules-7：task_id 由拉起方捕获）。上表 ID 由本 lead 逐字抄录自 task 工具返回。
> 状态为「已完成（调查）」，**非「已闭合」**。

---

## 八、当前不可判定（不得当作已知）

| # | 项 | 缺什么 |
|---|---|---|
| U-1 | 关快照后的**单步 P50/吞吐因果增益** | 无同负载、同类任务的 snapshot 开/关对照样本 |
| U-2 | run id ↔ PID 精确映射（`d7059e1e`=17444？`f1583656`=35360？） | 日志无 PID 字段；仅时间对齐（强推断） |
| U-3 | 旧实例 17444 是否有其它可 reload 端口 | `Get-NetTCPConnection -OwningProcess 17444 -State Listen` 为空 |
| U-4 | 关快照后 revert/restore **是否真的失效** | 边界后 restore/revert 调用为 0；仅源码+推断 |
| U-5 | 配置写入前（04:39:43 前）的精确内容 | 文件未入 git，无历史 |
| U-6 | 产品运行期真实三族派发比例 | dev 库被测试/直派污染（Homura 369/478 无 parent） |
| U-7 | bash 真实写文件次数 / apply_patch 是否在用 | data JSON 无统一写标记 |
| U-8 | 55 万 fast-import 实测 + 常驻侧车收益 | 55 万建树 280s 超时；侧车未测 |
| U-9 | `core.fsmonitor` 在真实大仓（含 .gitignore/子模块/长路径）的收益 | 仅合成仓实测 |
| U-10 | 产品侧真实并发画像（单实例多少 tab / 三族并行度） | 需产品活测 |
| U-11 | `.opencode/opencode.json` 本次写入的人类授权凭据 | 本组只读，未见授权原文（L-CONFLICT U-1） |
| U-12 | 三族 prompt 活源（`.opencode/agents` vs `modules/.../agent_config`） | 需运行期 `GET /config` 或实际派发观测 |
| U-13 | `modules/` 66,310 中 node_modules/dist 占比 | 需按目录统计（未做） |

---

## 九、待人类裁决的关键点

1. **是否重启旧实例（推断 PID 17444）让 `snapshot:false` 全局生效**——会中断全部在飞会话，需协同窗口 + 人类批准。
2. **快照语义目标**：接受"仅三族边界可回滚"（5 点 + P1），还是要求"任何 agent 写都可回滚"（必须叠加 P2/P4，成本显著上升）？
3. **是否立项改 `opencode/` 基线**（O(Δ)/fast-import + 三族时机点）——§4.2 红线例外，需独立支线 + 窗口 + GN-004。
4. **产品侧默认值**：是否保留快照（与 f28 回滚能力对账），还是默认关闭并把回滚改为"断面账本逆运算"？
5. **是否批准本方案的隔离实验形态**（独立 cwd + offset 60 + 临时仓）与后续 live 验证排队。

---

## 十、方法学陷阱记录（本轮实证）

1. **严格行首正则**：`message=evaluated permission=bash pattern="...tracking..."` 会污染朴素 grep；曾把 `f1583656` 误计 3 条，严格后 = 0。
2. **全局日志 ≠ 本 worktree**：日志含多项目；必须按 `cwd="D:\\eureka_agent"` 过滤，否则会把其它项目的 tracking 误归因。
3. **配置 reload ≠ 全实例生效**：`config.get()` 是 InstanceState 缓存；`reload()` 只影响本进程；无监听口的旧实例只能重启。
4. **write-tree 的"O(Δ) 错觉"**：pathspec add 确实 O(Δ)，但紧随其后的 `write-tree` 会全量重建 cache-tree（O(F)）；只看 add 会误判。
5. **fsmonitor 的"生效 ≠ 有收益"**：它只加速 tracked-only；含 untracked 的完整 `status` 反而变慢。
