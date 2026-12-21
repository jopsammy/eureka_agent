# L-A · 串行点定位叶（纯只读调查）

- 调查日期：2026-11-01；日志时区 **UTC**；文件 mtime 为**本机本地时间 UTC+8**。
- 范围：只做**时间分解 + 重叠验证**。不做源码归因、不做方案、不改任何资产。
- 数据源（唯一）：`%USERPROFILE%\.local\share\opencode\log\opencode.log`（417,588,296 B）+ `~/.local/share/opencode/opencode.db`（16,279 MB）。
- 中间产物（**仅**临时目录，非工程写面）：`C:\Users\jopsa\AppData\Local\Temp\opencode\la_*.{py,jsonl,out}`。

---

## §1 观测面与基线

### 1.1 采点

| # | 观测面 | 具体取法 | 规模 |
|---|--------|---------|------|
| O1 | 核日志逐行 | python 流式读全文件，只保留 `run=d7059e1e` / `run=385c5a19` 的行 → `la_runs.jsonl` | 10,718 行（d7=8,487 / 385c=2,231） |
| O2 | 日志时间窗 | `2026-11-01T10:00:00Z – 11:00:00Z`（= 本地 18:00–19:00） | 4,222 行 |
| O3 | 步骤事件 | `loop session.id=… step=N`、`process session.id=… messageID=…`、`stream … session.id=…` | d7: loop 502 / process 497 / stream 497 |
| O4 | 快照事件 | `"removing gitignored files from snapshot"` → `"failed to add snapshot files"` → `tracking hash=""` | d7: 1,469/1,468/1,468；385c: 414/414/414 |
| O5 | 快照仓库磁盘态 | `stat` 只读：`~/.local/share/opencode/snapshot/global/ee07c444…/` | 见 §3.2 |
| O6 | DB | `opencode.db` 表 `session` / `message` / `part`（只读 `mode=ro` + `query_only=1`） | session 1,489 / part 430,297 |
| O7 | 源码锚（复验） | `processor.ts:111`、`snapshot/index.ts:71` | 已读，见 §5 |

**日志行语法**（复算用）：`timestamp=<ISO>Z level=<LV> run=<8hex> message=<rest>`；`message` 值不带引号时首 token 即事件名，带引号时是带空格事件。

### 1.2 基线（引用主线程已确认事实，未复测）
- 单步墙钟中位：17:30 三会话 20.3s；18:30 12 会话 200.4s；18:40 12 会话 220.3s；按会话中位：叶 225–272s / 组 lead 89–121s / 根 24–33s / 同机其他工程 4–25s。
- 总吞吐 ≈4.5–5.5 步/分。
- DB 体积：`opencode.db` 16GB（WAL 35MB）/ `opencode-dev.db` 673MB / `opencode-local.db` 553KB。

**本轮独立复测到的对应基线**（§2/§6 用）：
- 根 `ses_e6958fea…`（run 385c5a19）单步 `loop→next loop` 中位 **25.4s**（n=66），其中 `loop→process` 中位 **7.9s**、`process→next loop` 中位 **17.6s**——与「根 24–33s」吻合。
- d7059e1e 的叶子步 `loop→next loop` 中位 **172.0s**（n=171），`process→next loop` 中位 **162.5s**——与「叶 225–272s」同量级（口径不同，见 §6-U6）。

---

## §2 step 内时间分解表

### 2.1 根会话（run 385c5a19，`ses_e6958fea3ffesgRT5hfSYWh7SF`）连续 6 步逐段

| 步 | step 起点(UTC) | process/stream | 下一条 step 起点 | 总 | loop→process | process→nextloop |
|----|---------------|----------------|------------------|-----|--------------|------------------|
| 5 | 10:30:16.312 | 10:30:24.362/.363 | 10:30:41.678 | 25.4s | 8.1s | 17.3s |
| 6 | 10:30:41.678 | 10:30:49.066/.067 | 10:31:06.001 | 24.3s | 7.4s | 16.9s |
| 7 | 10:31:06.001 | 10:31:13.402/.403 | 10:31:31.190 | 25.2s | 7.4s | 17.8s |
| 8 | 10:31:31.190 | 10:31:38.547/.548 | 10:31:55.497 | 24.3s | 7.4s | 16.9s |
| 9 | 10:31:55.497 | 10:32:02.844/.845 | 10:32:19.759 | 24.3s | 7.3s | 16.9s |
| 10 | 10:32:19.759 | 10:32:27.380/.381 | 10:32:44.182 | 24.4s | 7.6s | 16.8s |

> 形态高度稳定：**≈7.5s（loop→process）+ ≈17.2s（stream→step 收尾）**。日志中 `process` 与 `stream` 同一毫秒（Δt≤1ms），故二者可视为同一事件。

### 2.2 叶子会话（run d7059e1e）同一步内

| 会话 | step 起点 | process/stream | 下一条 step | 总 | 步内**该会话**日志行数 |
|------|-----------|----------------|-------------|-----|----------------------|
| `ses_e697a024…` | 10:30:21.985 | 10:30:29.673/.674 | 10:33:42.164 | 192.5s | 仅 loop/process/stream **3 行**，其余 192s **零行** |
| `ses_e6965881…` | 10:30:43.821 | 10:30:50.642/.643 | 10:34:04.454 | 193.8s | 3 行 |
| `ses_e696608f…` | 10:31:14.177 | 10:31:20.685/.686 | 10:34:25.547 | 184.9s | 3 行 |
| `ses_e6965c9b…` | （见 10:30:06.421 stream） | 10:30:06.421 | 10:33:21.393 | 195.0s | 3 行 |
| `ses_e6958aa3…` | — | 10:31:28.671 | 10:34:46.428 | 197.8s | 3 行 |

d7059e1e 全体（10:30–10:50，42 个 step 段）：段内该会话事件恒为 `{loop:1, process:1, stream:1}`；段内**全局**快照周期数 27–33 个（中位 33）。例：10:30:21→10:33:42 段 = 200.2s，含快照周期 28 个。

### 2.3 结论：那 ~25s（~190s）里日志上在发生什么

1. **该会话自身：完全静默**（0 行）——不是"在做别的事并留痕"，而是**没有可观测留痕**。
2. **同一时段全局：快照 git 周期持续运转**。25.4s 的根 step 内中位 **6 个**完整快照周期（min 4 / max 14）；双 run 合并的 `removing` 间隔中位 **5.7s**。
3. **每个周期自身的耗时段**：`removing` → `failed` 中位 **1.8s（d7）/ 2.3s（385c）**，随后 `tracking hash=""` 同毫秒。即 25.4s 的 step 窗口里，约 **6 × 2.0s ≈ 12s** 的墙钟落在 git 子进程的失败等待上（占 ~47%）。
4. **`stream` 行的节律不等于"同时只有一个会话"**：d7059e1e 在 10:00–11:00 有 **171 个** `stream` 行（≈1 个/21.1s），但每个 `stream→next loop` 窗口中位 **162.5s**——按时间积分，**平均 7.8 个**请求窗口同时处于打开态（Σ=28,222 s / 3,600 s）。385c5a19 同口径中位 17.6s、65 个窗口、Σ≈1,261s → 平均 0.35 个。**"同刻只有一个会话在跑"在本轮数据中不成立（在"请求窗口打开"这一观测面上）**；成立的是"**每 ~21s 才新开一个请求**"（吞吐受限），二者不是同一命题（见 §6-U3）。

---

## §3 git / snapshot 对齐表

### 3.1 时间对齐（同一时间窗内）

| 快照事件时间(UTC) | 该时刻打开的 stream 窗口 | 判定 |
|---|---|---|
| 10:30:03.767 removing → 10:30:06.292 failed → .421 tracking | d7 上一条 stream 窗口（10:30:06 之前已开）+ 385c 窗口 | **落在 window 内（并行）** |
| 10:30:12.051 → 10:30:13.913 | d7 `ses_e6965c9b`（10:30:06.421 开，至 10:33:21） | 窗口内 |
| 10:30:13.921 → 10:30:16.225（385c） | 同上 + 385c `ses_e6958fea`（10:30:24 前） | 窗口内 |
| 10:30:19.768 → 10:30:21.883 | 同上 | 窗口内 |
| 10:30:27.482 → 10:30:29.558 | `ses_e697a024`（10:30:29.674 开）之前 + 385c 10:30:24.363 窗口 | 窗口内 |
| 10:30:34.739 → 10:30:36.732 | `ses_e697a024` 窗口（10:30:29.674→10:33:42） | 窗口内 |
| 10:30:48.943 → 10:30:50.549 | 同上 + `ses_e6965881` 10:30:50.643 开 | 窗口内 |

**全窗统计（10:00–11:00，730 个 `removing` 周期）：728 / 730（99.7%）的周期起始时刻落在某个"已打开的 stream 窗口"内。**

判定：**并行（fall in the same window），不是"stream 停下才做"**。日志层面 git 周期与 LLM 流时间上交织；但日志**不能**证明 git 子进程是否阻塞事件循环（§6-U1）。

### 3.2 快照仓库磁盘态（只读 stat）

```
C:\Users\jopsa\.local\share\opencode\snapshot\global\ee07c444da3ef7d99067a020116bfa8f3c5793da\
  index        541,252 B   mtime 2026-10-17T14:46:04（本地 UTC+8）
  index.lock         0 B   mtime 2026-10-17T14:46:06（本地 UTC+8）   ← 已存在 15 天
```

- **两个 run 解析到同一 gitdir**：`la_runs.jsonl` 中 `git="…"` 的**去重结果 = 1 条**，出现 1,882 次（d7 1,468 + 385c 414）。
- **全 run 快照成功率 = 0**：`tracking hash=""` **1,882 / 1,882**（非空 hash 0 条）。
- 推论（证据级，非方案）：`index.lock` 自 **2026-10-17T14:46:06（本地）** 起常驻，之后每一次 `git add` 都以 exit 128（`index.lock: File exists`）失败；**这不是 18:30 才出现的资源争用，而是持续 15 天的确定性失败**。同时两个进程对**同一 worktree** 共用该 gitdir，即使无陈旧锁也天然互斥。

---

## §4 跨 run 重叠统计

**判据**：窗口 = `[stream_ts, 同会话下一条 loop step_ts)`；两条窗口时间区间交集 > 0 即计重叠。

| 指标 | 数值 |
|---|---|
| d7059e1e 窗口数（10:00–11:00） | 171（中位 162.5s，min 71.9 / max 273.2） |
| 385c5a19 窗口数 | 65（中位 17.6s，min 7.3 / max 72.8） |
| **d7 窗口中有 >0 与 385c 重叠** | **84 / 171（49%）** |
| d7 窗口时间中被 385c 覆盖的比例 | **43%**（12,151s / 28,222s） |
| 示例重叠段 | 10:29:03–10:32:17 重叠 135.0s；10:32:24–10:36:13 重叠 158.6s；10:36:20–10:40:15 重叠 181.4s |

**结论：不是全局串行**。两个 run（两个 opencode 进程、同一 worktree）的 LLM 请求窗口大面积时间重叠（84/171、43% 墙钟），且 1,882/1,882 次快照调用由二者在同一 gitdir 上交替触发（合并间隔中位 5.7s）——**进程级并发成立**。

同时必须限定：
- **"窗口重叠" ≠ "同时占用计算资源"**。窗口包含排队/等待时间，本轮数据无法区分（§6-U3）。
- 真正的**全局互斥点确实存在，但不产生串行收益**：快照 gitdir 是单一互斥资源（1 个 gitdir、1 个陈旧 `index.lock`），所有竞争者**全部失败**——争用只留下 1.8–2.3s/次的失败等待，不换来任何成功快照。
- 因此「全局串行 vs 每进程串行」的二选一应改为第三态：**LLM 层进程级并发、快照层全局互斥且 100% 失败**。

---

## §5 每条结论的证据挂载（含可复算命令）

| # | 结论 | 证据锚 | 复算 |
|---|---|---|---|
| C1 | 日志格式 / 体积 417,588,296 B | 首行 `timestamp=2026-06-23T13:11:30.342Z level=INFO run=c39ed58e message="creating instance" directory="C:\\Users\\jopsa"` | `python -c "import os;print(os.path.getsize(os.path.expanduser('~/.local/share/opencode/log/opencode.log')))"` |
| C2 | 根步 25.4s = 7.9s + 17.6s（n=66）；叶子步 172.0s = 6.2s + 162.5s（n=171） | 日志 O3 事件（§2.1 表逐条时间戳） | `la_an4.py`：按 session 取 `loop`/`process` 时间戳配对；输出 `la_an4.out:19-20` |
| C3 | 叶子步内该会话**零日志**、段内快照 28–33 个 | 例 10:30:21.985→10:33:42.164，事件计数 `{'loop':1,'process':1,'stream':1}`，snaps=28 | `la_an3.py` 输出 `la_an3.out:82-97` |
| C4 | 双 run 合并快照节律中位 5.7s；单周期 failed 耗时 1.8s(d7)/2.3s(385c) | 10:00–11:00：d7 removing=538 / 385c=192；`removing→failed` 中位 | `la_an4.py` 输出 `la_an4.out:2-4` |
| C5 | 728/730（99.7%）快照周期落在已打开的 stream 窗口内 | 10:00–11:00 | `la_an4.py` 输出 `la_an4.out:22` |
| C6 | 两个 run **同一** snapshot gitdir：`…\snapshot\global\ee07c444da3ef7d99067a020116bfa8f3c5793da` | 日志 `tracking hash="" cwd="D:\\eureka_agent" git="C:\\Users\\jopsa\\.local\\share\\opencode\\snapshot\\global\\ee07c444da3ef7d99067a020116bfa8f3c5793da"`；去重=1 | `la_git.py` → `DISTINCT GITDIRS 1` / `1882 …` |
| C7 | 快照成功率 0：`tracking hash=""` 1882 = `removing`/`failed` 1882 | 全 run（09:12:33Z–13:00:06Z） | `la_an3.py` 输出 `la_an3.out:1` |
| C8 | `index.lock` 0 字节、mtime 2026-10-17T14:46:06（本地）→ 陈旧 15 天；`index` mtime 14:46:04 | 磁盘 stat（§3.2） | `python -c "import os,datetime;q=r'C:\Users\jopsa\.local\share\opencode\snapshot\global\ee07c444da3ef7d99067a020116bfa8f3c5793da\index.lock';print(os.path.getsize(q),datetime.datetime.fromtimestamp(os.path.getmtime(q)))"` |
| C9 | 跨 run 重叠 84/171、43% 墙钟 | 10:00–11:00 窗口交集 | `la_an4.py` 输出 `la_an4.out:9-16` |
| C10 | DB 侧：子会话每条 message 时长 23.8–25.9s，part 数 3–5，**全部 part 的 `time_created` 落在 message 结束前 6.9–8.7s 内**（`last_part − completed = −0.0s`）→ 前 ~16–18s 无 part 落库 | `opencode.db`（16GB）表 `message`/`part`；会话 `ses_e698a89ddffeB19982hePo5cQd` / `ses_e698064aeffeU4ieF2DXb24TZY` | `la_db2.py` 输出 `la_db2.out:14-31` |
| C11 | 16GB 库读延迟**不是**候选串行点：索引计数 0.00s；全表 `count(part)`=430,297 用时 **0.99s** | `opencode.db` `PRAGMA query_only=1` + `mode=ro` | `la_db2.py` 输出 `la_db2.out:33` |
| C12 | 根会话属 `opencode.db`（非 dev / local）；子会话 7 个（`parent_id`） | `count(session)`：dev 3,697 / main 1,489 / local 9 | `la_db1.py` 输出 `la_db.out:2-29` |
| C13 | 源码复验：`processor.ts:111` `const initialSnapshot = yield* snapshot.track()`；`snapshot/index.ts:71` `gitdir: path.join(Global.Path.data, "snapshot", ctx.project.id, Hash.fast(ctx.worktree))` | 文件直读 | `python -c "print(open(r'D:\eureka_agent\opencode\packages\opencode\src\session\processor.ts',encoding='utf-8').read().splitlines()[110])"` |

**观测工具说明**：只用 `python` 流式读 + 只读 sqlite（`mode=ro`/`query_only=1`/超时 progress-handler）。未启停任何进程、未 kill、未写工程内任何文件（除本 md）。

---

## §6 未闭合项（当前不可判定 + 缺什么观测面）

- **U1（核心）**：快照 git 子进程是否**阻塞**事件循环——不可判定。日志只能证明"时间上并行/交织"，不能证明"是否占住同一执行线程"。缺：`stream` 窗口内的进程 CPU 采样或 Effect fiber 级时间线（如 `SIGUSR`/trace 导出、或对外层 `git` 子进程 spawn→exit 的精确配对）。
- **U2**：`loop step=N` 行是"步开始"还是"步结束"标记——未从源码确认（只用了相对时序）。若为"步结束"，§2 的分段语义需整体平移；结论（静默 + 快照并行）不受影响。缺：`session/processor.ts` 或 `session/index.ts` 中 `loop` 日志的发出点。
- **U3**：§2.3-4 的"平均 7.8 个窗口同时打开"是否等于"7.8 个请求真的在跑"——不可判定。窗口含排队时间。缺：provider 端请求起止（或核侧 HTTP 出站日志）、以及并发上限配置。
- **U4**：每 ~21s 才新开一个 stream 的限流点在哪（provider 配额 / 核内串行调度 / 快照同步调用）——不可判定。缺：above U1+U3，另需 provider 响应头/网关侧时间。
- **U5**：16GB `opencode.db` 仅测了"索引计数 + 全表计数"两类查询；应用实际的热路径查询未逐条测（如按 message 聚合 part、todo/event 写入）。不能据此排除**写侧**（WAL/fsync）延迟。缺：写事务耗时埋点。
- **U6**：本轮叶子步 `loop→loop` 中位 172.0s 与主线程 DB 口径「叶 225–272s」不同源（我的 DB 抽样窗口在 09:40 附近，子会话 message 时长仅 ~24s）；两者不矛盾但不能互相替代。缺：同一会话同时刻的 log 段与 DB 行按 messageID 对齐的逐对核验。
- **U7**：`snapshot/` 下另有 3 个 gitdir（`012780c4…` / `4392b9fd…` / `dd9ae275…`），未确认它们对应的 worktree，故"只有 D:\eureka_agent 两进程相撞"仍是**推断**而非实测。缺：各 gitdir 的 `config`/`info` 内 worktree 记录或对 `Hash.fast(worktree)` 的复算。
- **U8**：`info/` 目录 mtime 为 2026-11-01T20:27:46（本地）而 `index` 仍停在 10-17——有一次近期写入未走 `index`；未查其来源（可能为 `git` 清理动作）。缺：该时刻的进程/子进程追踪。
