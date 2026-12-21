# L-VERIFY 只读验证报告：snapshot 关闭后 tracking / 延迟 / 副作用

- 验证叶：L-VERIFY（只读；隶属 GL-TRIG）
- 窗口：2026-11-01T20:29Z ~ 20:52Z（本地 2026-11-02 04:29 ~ 04:52，UTC+8）
- 证据等级约定：**[实证]** 直接观测/查询原始数字；**[源码]** 读取源码；**[推断]** 由证据推理，非直接观测
- 所有 SQLite 均以 `file:...?mode=ro` 只读打开；未修改任何配置、未启停进程

---

## ① 结论摘要（判断 + 证据等级 + 原始数字）

1. **开关确实让“新实例”停止 tracking，但仍在运行的旧实例没有停。**
   - 旧实例 run=`d7059e1e`（**推断 = PID 17444**，17:12 本地启动）在 20:43:54Z 新进程启动后仍持续 tracking：`first_after_boundary=20:44:12.077Z`，`last=20:51:56.390Z`（查询时刻仍在写）。**[实证]**
   - 新实例 run=`f1583656`（**推断 = PID 35360**，20:43:54Z 启动）**严格计数 tracking = 0**。**[实证]**

2. **20:43:54Z 之后没有“新 run id”产生 tracking。** 边界后唯一 tracking 来源是旧 run `d7059e1e`；同一时段新 run `f1583656` 为 0。**[实证]**

3. **`POST /config/reload` 的 200 只作用于“收到请求的那个进程”，不影响其它已在运行实例。**
   - 该 POST 打到 `127.0.0.1:4096` = PID 34132（run `cc674d95`）。**[实证]**（端口 owner）
   - PID 17444 **无任何监听端口**，不可能通过该 HTTP 端点被 reload；它自 09:12:34Z 启动时加载/缓存了 `D:\eureka_agent\.opencode\opencode.json` 后从未失效。**[实证 + 源码]**
   - `Config.get()` 是 `InstanceState` 缓存；`Config.reload()` 只 invalidate **本进程**的 global + instance state。**[源码]** `config.ts:604-609, 635-646`
   - 可观测判据：同一 `run=` 在配置生效前启动 → 持续 tracking；生效后启动的新 `run=` → tracking=0。**[实证]**

4. **“关闭后单步延迟/吞吐变化多少” → 当前不可判定（无法同负载对照）。**
   - 朴素前后对比看似大幅变快：A 窗口 p50=31,335ms / 6.40 msg/min → B 窗口 p50=6,288ms / 13.83 msg/min。**[实证]**
   - 但 B 窗口的“快”几乎全部来自**本调查自身及其 L-* 子代理**（同一 deepseek-flash 工具循环，短步）；B 窗口内**所有** `f1583656`（snapshot off）会话都属于本调查链，**不存在非调查的 OFF 对照样本**。**[实证]**
   - 同窗口内旧实例 ON 会话 p50=68,649ms，但属另一批长任务（W1-F37/W1-MODE），不可比。**故不能把差异归因于 snapshot。** **[推断]**

5. **可确定的 snapshot 自身开销（不依赖对照）：** `track()` 尾部（`removing gitignored` → `[failed add]` → `tracking`，同一 run 紧邻日志）**p50=3,301ms，p95=7,443ms，p99=11,876ms，n=3,502**。而 `track()` 每次 assistant 回合至少调用 2~3 次（create / step-start / step-finish）。**[实证 + 源码]** `processor.ts:111,434,445`

6. **tracking 是持续在跑的真实写入，不是残留日志：** 全日志严格计数 tracking=170,575、`removing gitignored`=176,735、`failed to add snapshot files`=157,247。**[实证]**

---

## ② 查询语句与原始输出

### 2.1 配置状态

```powershell
Get-Item "D:\eureka_agent\.opencode\opencode.json" | Select-Object FullName,Length,LastWriteTime,CreationTime
Get-Content "D:\eureka_agent\.opencode\opencode.json" -Raw
```

```
Length : 116
CreationTime  : 2026/10/15 12:42:56
LastWriteTime : 2026/11/2 4:39:43
内容: { "$schema": "...", "instructions": [".opencode/rules/*.md"], "snapshot": false }
```

全局配置 `C:\Users\jopsa\.config\opencode\opencode.json`（21588B）**无 snapshot 键**（`Select-String -Pattern snapshot` 命中 0）。

### 2.2 严格 tracking 统计（关键：必须排除 permission 评估行里的字符串）

> ⚠️ 方法学陷阱：`message=evaluated permission=bash pattern="...message=tracking hash=..."` 会污染朴素 `grep "message=tracking hash="`。本报告改用行首严格正则 `^timestamp=(\S+) level=\S+ run=(\S+) message=tracking hash=`。先前朴素扫描把 `f1583656` 误判为 3 条 tracking，严格扫描后为 **0**。**[实证]**

```python
pat = re.compile(r"^timestamp=(\S+) level=\S+ run=(\S+) message=tracking hash=")
# 逐行流式扫描（tail 150MB / 全量 425MB）
```

原始输出（tail 150MB，按 run 首末）：

```
run=d7059e1e count=4036 first=2026-11-01T09:12:45.260Z last=2026-11-01T20:48:09.952Z
run=349274cd count=56   first=2026-11-01T20:31:19.827Z last=2026-11-01T20:43:38.783Z
run=f1583656  <不存在>   (严格计数 0)
TOTAL_STRICT_TRACKING=106056
```

全量 425MB 严格计数：

```
removing gitignored files from snapshot  176735  last=(20:49:27.909Z, d7059e1e)
tracking hash=                           170575  last=(20:49:35.731Z, d7059e1e)
failed to add snapshot files             157247  last=(20:49:35.561Z, d7059e1e)
reverting                                5        last=(2026-10-13T16:11:35.881Z, c343744a)
restore                                  1        last=(2026-10-15T04:42:56.469Z, 0bb39db1)
failed to list snapshot files            0
failed to restore snapshot               0
```

边界后（`>=2026-11-01T20:43:54`）：

```
failed to add snapshot files            run=d7059e1e n=19
removing gitignored files from snapshot run=d7059e1e n=19
tracking hash=                          run=d7059e1e n=19
（f1583656 无任何 tracking/removing/failed-add）
```

尾部复核（2MB）：

```
last_tracking_in_tail=2026-11-01T20:51:56.390Z run=d7059e1e
first_tracking_after_boundary_in_tail=2026-11-01T20:44:12.077Z run=d7059e1e
```

窗口对比（严格 tracking）：

```python
A = 20:29:43 .. 20:39:43 ; B = 20:43:54 .. 20:51:30
```

```
('A_before', '349274cd') 40
('A_before', 'd7059e1e') 50      # A 合计 90 / 10.7min ≈ 8.4/min
('B_after',  'd7059e1e') 23      # B (7.6min) ≈ 3.0/min
# B_after f1583656 = 0
```

### 2.3 snapshot 自身开销（track 尾部）

```python
# 同一 run 内，removing 紧邻下一快照日志为 failed-add 或 tracking 才配对
# n=3502 有效配对
delta ms p50=3301 p95=7443 p99=11876 max=20211
```

> 口径说明：这是 `add()`（含工作区 git status/add）+ `write-tree` 的尾部耗时，**不含** `track()` 之前的 diff/大文件判定，故为**下界**；但 `add()` 也被 `patch()`/`diff()` 调用（`index.ts:340,352,529`），已用“同一 run 紧邻”配对剔除跨调用错配。**[推断]**

### 2.4 延迟 / 吞吐（DB：`%USERPROFILE%\.local\share\opencode\opencode.db` 只读）

> 活动核库是 **`opencode.db`**（16.4GB，max time_created=20:52Z），**不是** `opencode-dev.db`（最后写入 2026-10-29，已停）。**[实证]**

```python
# assistant message 延迟 = data.time.completed - data.time.created
# 会话→run 由日志 session.id= / created id= 映射（推断）
```

查询时刻 20:52:00Z，原始输出：

```
A_before_ALL                     n_finished=64  inflight=0  p50=31335  p95=113767 mean=39904  rate=6.40/min  sess=5
B_after_ALL                      n_finished=112 inflight=10 p50=6288   p95=121344 mean=20960  rate=13.83/min sess=11
B_after_OFF(all f1583656)        n_finished=96  inflight=5  p50=4656   p95=38753  mean=11547  rate=11.85/min sess=6
B_after_OFF_excl_investigation   n_finished=0   inflight=1  (无非调查的 OFF 样本)
B_after_ON(d7059e1e)             n_finished=16  inflight=5  p50=68649  p95=219575 mean=77433  rate=1.98/min  sess=5
```

step span（`step-start` → `step-finish`，part 时间）：

```
ALL_in_range  n=187 p50=7259  p95=31481 mean=10755
OFF_sessions  n=99  p50=5324  p95=31481 mean=10185
ON_sessions   n=88  p50=9758  p95=35890 mean=11398
```

**判读**：OFF 样本全部是本调查的短事务子代理；ON 样本是 W1 长任务。差异来自负载类型而非 snapshot，**不可据此判定因果增益**。

---

## ③ 进程 / 时间线表

所有本地时间 = UTC+8；下表 start 以 UTC 列出。

| run（日志） | 首条日志 (Z) | 推断对应进程 | 进程启动 (Z) | 监听端口 | tracking |
|---|---|---|---|---|---|
| `d7059e1e` | 09:12:33.682 | PID 17444 | 09:12:31 | 无 | **是**，至 20:51:56 仍在写 |
| `cc674d95` | 12:00:54.558 | PID 34132 (`serve --port 4096`) | 12:00:52 | 127.0.0.1:4096 | 无（该进程日志极少） |
| `3ccae032` | 20:34:18.382 | PID 15144 | 20:34:14 | 无 | 无（**不同项目** `D:/opencode-deepseek...`，见下） |
| `f1583656` | 20:43:58.959 | PID 35360 | 20:43:54 | 无 | **无（0）** |
| `349274cd` | 20:30:01.616 | 进程已退出（PID 不可得） | — | — | 是，56 条，末 20:43:38 |
| `385c5a19` | 10:26:41.757 | 进程已退出（PID 不可得） | — | — | 是，1092 条，末 20:29:41 |

时间线（关键锚点）：

| 时间 (Z) | 事件 |
|---|---|
| 09:12:31 | PID 17444 启动 |
| 09:12:34.162 | `d7059e1e` 加载 `D:\eureka_agent\.opencode\opencode.json`（此后缓存，未再失效） |
| 20:00:52 | PID 34132 (`:4096`) 启动 |
| 20:30:01 | run `349274cd` 出现（旧配置，持续 tracking） |
| **20:39:43** | **`.opencode/opencode.json` 最后写入（含 `snapshot:false`）** |
| 20:43:54 | PID 35360 启动 → run `f1583656` |
| 20:43:58.959 | `f1583656` 首条日志 |
| 20:44:12.077 | 边界后第一条 tracking（`d7059e1e`） |
| 20:46:49~20:47:08 | 调查链会话建立（L-VERIFY / L-TRIG / L-ALGO / L-CONFLICT 等） |
| 20:51:56.390 | 查询时最后一条 tracking（`d7059e1e`，仍在继续） |

**进程↔run 映射证据**：各 run 首条日志与对应 PID CreationTime 相差 2~4 秒（`d7059e1e` +2s、`cc674d95` +2s、`3ccae032` +4s、`f1583656` +4s）。属**强推断**（无直接 run→PID 字段）。

**PID 15144 排除说明**：其会话 `ses_e6927a5c...` 的 `session.directory = D:/opencode-deepseek...`（非 `D:/eureka_agent`），故它不读本工程配置，其 0 tracking **不能**作为本开关生效的证据。

---

## ④ 混淆项与不可判定清单

1. **本调查自身产生 tracking？→ 否（本次否证）。** 本调查链运行在 `f1583656`（新实例），严格 tracking=0。**但本调查会产生大量 DB message/part**（B 窗口 96 条完成消息），使“关闭后吞吐”虚高——这是真实混淆项。**[实证]**
2. **朴素 grep 假阳性**：permission 评估行包含 `message=tracking hash=` 字样，导致 `f1583656` 被误计 3 条。已用行首严格正则剔除（见 ②2.2）。**[实证]**
3. **无同负载 OFF 对照**：边界后所有 OFF 会话都是本调查；不存在可比的“同类任务 snapshot 开/关”样本。⇒ **单步延迟/吞吐的因果变化：当前不可判定**。缺的是：在 snapshot:off 实例上跑一段与旧实例同构的 W1 任务，或反之。
4. **run↔PID 映射为推断**（基于 ±2~4s 时间吻合），非直接字段。缺的是：核内 run-id 与 OS PID 的显式关联日志。
5. **已退出进程的 PID 不可得**：`349274cd`、`385c5a19` 只能由 run 首末日志推断生命周期。
6. **配置写入历史不可得**：文件未纳入 git（`git status` 显示 `?? .opencode/opencode.json`，仓库无 commit），无法确认 20:39:43 之前是否已含 `snapshot:false`。但行为证据一致：20:43:54 后启动的 `f1583656` 为 0 tracking。当前可判定：**新进程读到了 false**；不可判定：旧文件内容精确变更时刻。
7. **旧实例 17444 是否暴露其它可 reload 端口**：`Get-NetTCPConnection -OwningProcess 17444 -State Listen` 返回空 → 当前不可判定它是否有 HTTP 入口；至少 4096 不是它。
8. **PID 34132（4096）为何日志极少**：20 行、无 tracking；与本调查所关心的会话不在同一进程。不影响结论，但“GET /config 返回 false”只能证明 **4096 进程**的配置状态，不能代表 17444。

---

## ⑤ 副作用清单

| 项 | 观察 | 证据 |
|---|---|---|
| `failed to add snapshot files` | 全日志 157,247；边界后 22 条，**全部来自旧实例 `d7059e1e`**；原因 `exitCode=128`、`fatal: Unable to create '.../index.lock': File exists`（多进程共享同一 snapshot gitdir 的锁竞争） | [实证] |
| `failed to list snapshot files` | 全日志 0 | [实证] |
| `failed to restore snapshot` | 全日志 0 | [实证] |
| 边界后 ERROR | 1 条：`run=3ccae032 message=process ... error=Aborted`（20:50:21Z，**不同项目** `D:/opencode-deepseek...`，属用户中止，与本工程无关） | [实证] |
| 边界后 WARN | 22 条，全部 `failed to add snapshot files`（旧实例，snapshot 仍开） | [实证] |
| 新实例会话中断 | 无。20:46:49~20:47:08 新建 6 个调查会话，20:43:54~20:52:00 内 96 条 assistant 消息完成、5 条在飞 | [实证] |
| 关掉后副作用 | 新实例 0 条 snapshot 相关 WARN/ERROR；不再产生 index.lock 竞争 | [实证] |
| 日志体积 | 旧实例仍在写 tracking，日志继续增长（425,448,400B @04:46:25，持续上升） | [实证] |

---

## ⑥ revert / restore 能力现状（问题 5）

**严格日志计数（全量）**：

```
reverting = 5  (last 2026-10-13T16:11:35.881Z, run=c343744a, file=D:/eureka_agent/find_my_session.py)
restore   = 1  (last 2026-10-15T04:42:56.469Z, run=0bb39db1, commit=9d0b5272...)
边界后：restore=0，reverting=0
```

**DB `session.revert` 非空会话 = 3**（均为历史；2 个 `snapshot:""`，1 个仅 messageID）：**[实证]**

```
ses_ef5b39850ffeeWU7mUPVS1yU4c  {"messageID":"msg_10a4c67c6001P4ENEb8yb9aCGS"}
ses_e914a115fffeMs1M37GwHhfceP  {"messageID":"msg_16eefa9d3001uQfryrfos67w5T","snapshot":""}
ses_e6902879fffefby4q5hNX1FwYW  {"messageID":"msg_196fd78a2001BX9qZLLIbe0lUr","snapshot":""}
```

与背景“历史 1 restore / 3 file revert”比对：restore=1 相符；`reverting` 日志 5 行（涉及 2 个文件/3 次调用，其中 2 行同 hash 重复）——按**调用行数**为 5，按**不同文件**为 3（`D:/opencodetext/opencode/...md`、`20261012_模块0_F20...md`、`find_my_session.py`）。**[实证 + 推断]**

**关闭后回滚能力归零？** **[源码 + 推断]**
- `snapshot.enabled()=false` → `track()` 直接 return，不返回 hash（`snapshot/index.ts:167-170, 318-322`）。
- `processor.ts:111,434,445` 把 `ctx.snapshot` 写入 step-start / 消息；关闭后为 `undefined`。
- `revert.ts:70` `rev.snapshot = session.revert?.snapshot ?? track()` → 新会话无 snapshot；`revert.ts:71` 仅当 `session.revert?.snapshot` 才 `restore()`。
- ⇒ **推断**：配置变更后新产生的会话**没有可回滚的 checkpoint 快照**（checkpoint restore 归零）；文件级 `revert` 依赖 patch part 的 hash，仍可能对已记录 patch 生效，但失去基线快照。历史会话中已存在 `session.revert.snapshot` 的仍可 restore/unrevert（能力未被删代码，只是新数据不再产生）。
- 实测边界后 restore/revert 调用均为 0，**未触发**，故“能力是否真的失效”未做行为验证 → 该点证据等级 **[源码+推断]**，非实证。

**不改配置的恢复路径（仅描述，未执行）**：
1. 目标应是 PID 17444（旧实例）。它**无监听端口**，不能 `POST /config/reload`；唯一不漏改配置的方式是**重启该实例**——它启动时会重新读 `D:\eureka_agent\.opencode\opencode.json`（已含 `snapshot:false`），从而停止 tracking。
2. 若要“恢复快照能力”，则需把该文件改回 `snapshot` 缺省/`true`（属配置变更，本次不做）。
3. 不得 kill 其他支线进程；PID 34132（共享 4096）如需 reload，只能由有权限方按 §4.15 协同后执行。

---

## ⑦ 附：源码依据（只读）

- `opencode/packages/opencode/src/config/paths.ts`：`directories()` 含 `Global.Path.config` + 向上发现的 `.opencode`；`fileInDirectory` = `opencode.json/.jsonc`。
- `config.ts:399-411`：先 global，再 `ConfigPaths.files("opencode", ctx.directory, ctx.worktree)`；`config.ts:425-427`：对 `.opencode` 目录加载 `opencode.json/opencode.jsonc`。
- `config.ts:604-609`：`Config.get()` 读 `InstanceState` 缓存；`config.ts:635-646`：`reload()` 只 `invalidateGlobal` + `InstanceState.invalidate(state)`（本进程内）。
- `snapshot/index.ts:167-170`：`enabled() = (config.get()).snapshot !== false`。
- `snapshot/index.ts:318-343`：`track()` 在 `locked()` 内先判 `enabled()`，false 直接返回；true 才 `add()` + `write-tree` + 日志 `tracking`。
- `session/processor.ts:111,434,445`：每个 assistant 回合 create / step-start / step-finish 均 `snapshot.track()`。
- `session/revert.ts:70-71`：`rev.snapshot = session.revert?.snapshot ?? snap.track()`；仅当 snapshot 存在才 restore。
