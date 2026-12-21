# 速度根因调查报告（GL-SPEED-RCA · 2026-11-01）

> 调查性质：**纯只读**。未改产品代码/契约/锚点/rules/opencode 基线源码；未启停 dev/核/桥；未 kill 任何进程。
> 方法：popper-sword（六步骨架）+ popper-sword-coding（域判据库/手法库）。
> 本次唯一写入 = `test_reports/investigation/speed_20261101/*.md`（4 叶证据文件 + 本报告）。
> **结论仅供人类裁决；本组不宣称闭合。**

---

## 〇、拓扑复核（派发前）

| 项 | 结论 |
|---|---|
| 串/并行 | 4 叶**全并行**（证据面互不重叠：日志时间轴 / 假设证伪 / 源码 / 产品代码） |
| 嵌套深度 | 1 层（本任务无组级共享产物，4 叶各有独立闭合判据 ⇒ 直派叶，不设中层空壳） |
| 装置通道 | 全部只读（日志解析 + sqlite `mode=ro` + 源码 grep + 产品代码读）；无 spawn 负载 |
| 主线程角色 | 仅做**口径核对/裁量/报告**，不兜底叶的证据采集 |

**主线程追加的两条独立核验**（叶未做、且承重）：
1. `.gitignore` 只排除 3 个目录（`/test_reports/`、`/.eureka-self-iteration/`、`/sandbox/`）⇒ 参考仓全部参与扫描。
2. 快照 gitdir 实测：**`index.lock` 0 字节、mtime `2026-10-17 14:46:06`（15 天前）**；同目录 `index` 最后写 `2026-10-17 14:46:04` ⇒ **自 10-17 起该 gitdir 的 index 从未被成功写入**。

---

## 一、四问结论

### Q1 · 根因：那 ~25s/步 的串行槽位由什么构成？

**结论（实证）：一条「每 step 必走 3 次的快照 git 通道」，被单个 worktree 级单 permit 串行化，服务时间正比于 worktree 文件基数。**

结构（全部 file:line 可证）：

```
每步 LLM 流之前 ──> processor.create  :  yield* snapshot.track()        processor.ts:111（同步 await，非 fork）
   track()  ──> locked(...)  = per-gitdir Semaphore(1)                  snapshot/index.ts:165（key = state.gitdir）
             ──> add()   : git diff-files               0.87s(实测)
                           git ls-files --others ...  3.37s(实测, 66,284 候选)
                           git check-ignore --stdin
                           fs.stat × 候选集(并发 8)
                           git rm --cached (drop)  ── 需写 index
                           git add --all  (stage)  ── 需写 index   → 「failed to add snapshot files」:156（仅警告，吞掉）
             ──> git write-tree ──> hash = ""                    :341（不校验退出码）
每步工具结束再 track 一次（hash="" 为 falsy ⇒ 去重失效，必重跑） processor.ts:434/:445
每步收尾 patch()  ──> add() 再来一遍 + git diff --cached           snapshot/index.ts:349-358
```

**定量吻合（本报告的判定核心）**

| 量 | 数值 | 出处 |
|---|---|---|
| 单次 `track/patch` 独占车道时间 | 0.87s + 3.37s ≈ **4.2s**（另有 stat/check-ignore/drop/stage，未逐项计时 ⇒ 实际 ≥4.2s） | 主线程实测（§五 E-7/E-8） |
| 每 step 车道调用次数 | ≥3（track×2 + patch×1） | `processor.ts:111`、`:434`/`:445`、`snapshot/index.ts:349` |
| ⇒ 每 step 独占车道 | ≈ **12.6s** | 上式相乘 |
| ⇒ 车道容量 = 全局吞吐上限 | 60 / 12.6 ≈ **4.8 步/分** | — |
| **实测总吞吐** | **4.5–5.5 步/分**（3 / 11 / 12 并发下均如此） | 前置证据 B |
| 单会话（队列长度 1）步时 | 25.4s ≈ 12.6s 车道 + ~12.8s 生成 | L-A §2（n=66） |
| 12–15 会话（队列长度 12–15）步时 | 172.0s ≈ 12 × 12.6s 整除队列 | L-A §2（n=171） |

**通解释明：谁在排队、队列长度由谁决定**
- **谁在排队**：**同一 worktree 内的全部会话 + 全部 subagent**（本场景 12–15 个）。它们共享同一个 `state.gitdir`（`snapshot/index.ts:71` = `Global.Path.data/snapshot/<project.id>/<Hash.fast(worktree)>`），而锁是这条 gitdir 上的 1 个 permit。
- **队列长度由谁决定**：**并发会话数 × 每会话每 step 的快照调用次数**（12–15 × 3）。
- **排队时长的天花板由谁决定**：**车道服务时间**，而后者正比于 **worktree 的文件基数**（本仓 66,284 未跟踪候选 ⇒ 3.37s/次）。这就是「同机其他工程实例 4–25s」的原因：不同 worktree ⇒ 不同 gitdir ⇒ 不同车道且候选集小。
- 通俗类比：**不是 12 个人共用一条宽带**（带宽限制会让每个人均匀变慢、总量恒定——这确实也是现象），而是 **12 个人共用一个只能单人进入的扫描仪，每次进去必须先全仓点名 6.6 万个文件、然后因为坏掉的锁什么都印不出来**。总吞吐 = 60 ÷ 单人占用时长，与排队人数无关；排队人数只决定每个人的等待长度。

**同时必须纠正前置证据 C 的一处读法**（L-A 修正，已复核）：
`message=stream` 日志行是「开始消费」事件（`opencode/src/session/llm.ts:86-93`），**不是时长**。d7 每小时 171 条 ⇒ 新流节律 1 条/21.1s，但每窗口中位 162.5s ⇒ 时间积分平均 **7.8 个窗口同时打开**。「同一时刻只有一个会话在跑」只在「新开流节律」意义上成立，**不等于同一时刻只有一个请求在跑**。L-A 的跨 run 统计也显示两实例窗口重叠 **84/171 = 49%** ⇒ **不存在全局（跨进程）串行**，串行是 **per-process / per-worktree** 的。

---

### Q2 · 归属：opencode 设计缺陷，还是本机本仓状态性问题？

**结论（实证）：双层叠加，且缺一不可。**
- **设计层（opencode 固有，换机器也成立）**：把一条昂贵的全 worktree 扫描放进 **每 step 的关键路径**，且
  ① 锁是**进程内** `Map`（`snapshot/index.ts:55`）+ `withPermits(1)`（`:165`）⇒ 跨进程**无互斥**，唯一互斥是 git 自己的 `index.lock`；
  ② 失败**被吞**：`stage()` 失败只 `logWarning`（`:155-160`）、`write-tree` 不校验退出码就当作 hash（`:341-344`）⇒ **通道 100% 无效但成本 100% 照付**（静默降级 / fail-silent）；
  ③ `hash=""` 是 falsy ⇒ `processor.ts:434` 的 `if (!ctx.snapshot)` 恒成立 ⇒ **去重失效，每 step 重复全量扫描**。
- **本机本仓状态性（放大条件，换仓库即消失或减轻）**：
  ① **陈旧 `index.lock`（0 字节，mtime 2026-10-17 14:46:06）** ⇒ 此后任何 `git add`/`git rm --cached` 在该 gitdir 必然 "index.lock: File exists"（`tracking hash=""` **1882/1882 = 100%**，L-A）；
  ② **worktree 基数 66,284 个未跟踪候选 / 扫描 3.37s**，根因是 `.gitignore` 仅排除 3 个目录、三个参考仓（`opencode/`、`cherry-studio-v1.9/`、`vscode/`）全部参与；
  ③ `opencode.db` **16,253,210,624 B（15.15GB）**，WAL 34.1MB（L-B）；
  ④ 两实例共用同一 `snapshot/global/ee07c444…` gitdir。

**判别证据（回答「凭什么这么归」）**
| 判别 | 观测 | 排除的解释 |
|---|---|---|
| 队列长度 1 vs 12–15 | 25.4s vs 172.0s（≈12×） | 排除「API 慢」「上下文长」「provider 差」（同 provider 换模型步时不变，F；上下文 83k→152k 步时反向，A） |
| 吞吐恒定 4.5–5.5 步/分 | 并发 3/4/11/12 全不变 | 排除「并发即线性恶化」的排队论饱和型（那也会恒定，但需服务时间与实测吻合，见 Q1 表） |
| 16 logical CPU，L-B 测得 4 个 opencode 进程合计 ≈523% | **523 / 1600 = 32.7%**（主线程口径核对；L-B 报的「total CPU 79–91%」是计数器口径，二者并不矛盾） | 排除「CPU 饱和」为 binding |
| 同库内两会话步时差 9–11 倍（25.0s vs 225–272s） | 若 DB 单连接是 binding，应同时恶化 | 排除「SQLite 为唯一根因」（降级为次级放大） |
| 同版本、同 provider、不同工程目录 | 4–25s/步 | 指向 worktree/DB 状态性 |

⇒ **裁决**：**「把全 worktree 快照扫描放进每 step 关键路径 + 失败静默 + 去重失效」是设计层必要条件；「15 天陈旧的 index.lock + 66k 候选 + 16GB DB + 两实例共库」是本机本仓的充分放大条件。** 单独任一都不足以造成 4.8 步/分硬顶（设计层单独：每 step 仍只付 4.2s×3 的真实有效工作；状态性单独：若无关键路径阻塞，只是后台慢）。

---

### Q3 · 传染性：会不会传染到最终产物 eurekaagent？

**结论（实证 + 一处不可判定）：会传染，走同一条设计路径；强度取决于 ① 产品 worktree 的文件基数 ② 同核并发会话数。可规避（配置级），但需人类裁决。**

| 面 | 判定 | 依据（file:line） |
|---|---|---|
| U0 核适配层 | **继承** | 每会话 `POST /session` 到**同一核**：`modules/模块0_核适配层/u0_kernel_adapter.py:750` |
| subagent 调度 | **继承** | spawn subagent 亦走 `POST /session`（同进程会话，非独立进程）：`u0_kernel_adapter.py:1192-1198`；核侧 `tool/task.ts:202-218`、`:256-266` ⇒ `prompt.ts:1222-1228` ⇒ `processor.ts:111`（同一条 track） |
| 三族治理 subagent（Geass/Homura/GN-004） | **继承** | 三族 = **核内 subagent**（`agent_config/*` 为 AgentConfig，非独立进程）⇒ 与业务会话共享同一 per-process 快照车道 + 同一 sqlite 单连接 |
| U0 桥容量（worker=24 / SSE=48 / HTTP=32） | **不能规避** | 三者都是**桥侧池**：`u0_capacity_params.py:84/97/105`、`u0_http_bridge.py:4307`（`BoundedSemaphore(BRIDGE_MAX_WORKERS)` 仅卡 handler）⇒ 加宽桥无法绕过核内车道 |
| 快照共库 | **取决于部署** | gitdir 按 `<project.id>/<hash(worktree)>` 分桶（`snapshot/index.ts:71`）⇒ 同一 worktree 多实例 = 同桶 = index.lock 互踩；不同 worktree 天然隔离 |
| **产品端是否真会 10+ 同核并发** | **当前不可判定** | 需 Cherry 多 tab / `模块12_集群树` 的实测并发画像；L-D 未能在代码中确认「10+ 同核会话」的实际触发路径 |

**通俗解释**：eurekaagent 不是「另一个程序」，它是**同一个核进程换了套 UI**。核里那条单人扫描仪照样在，只是排队的人换成「用户的 tab + 治理三族」。用户只开一个会话 ⇒ 每步多付一次 ~4.2s×3 的扫描（延迟可见但不致命，尤其当用户工程目录很大时）；一旦多 tab 或并行 subagent ⇒ 立刻继承同一条队列。

---

### Q4 · 解锁方案

红线基线：**不得改 `public/`、不得改 `opencode/` 基线源码（§4.2）、不得破坏并行纪律（§4.15：禁「他路在场即阻塞」/ offset 隔离 / 禁跨线 kill）**。

#### (A) 本工程开发 harness

| # | 做法 | 预期收益 | 代价/风险 | 一句话机测判据 | 红线 |
|---|---|---|---|---|---|
| **A1** ⭐ | 把 `"snapshot": false` 写进**该实例**配置（`enabled()` 直接短路：`snapshot/index.ts:167-170`），**先**清理陈旧 `index.lock` | 每 step 车道 12.6s → ~0；吞吐 4.8 → 预计 ≥10 步/分 | 丢失 revert/snapshot 能力（本工程未用）；**配置写面不在 §4.1 白名单**，且机器级配置会影响隔壁支线 ⇒ **需人类授权 + §4.15 协同通告** | 同一 12–15 会话配置下测 10 分钟：`grep -c "removing gitignored files from snapshot"` 由 ~85/分 → 0，且总吞吐 ≥10 步/分 | 不触 `public/`、不触 `opencode/`；跨支线影响需协同 |
| **A2** | 给三个参考仓（`opencode/`、`cherry-studio-v1.9/`、`vscode/`）加 ignore（可回退） | `ls-files --others` 3.37s → <200ms；车道服务时间降到 ~1s 级 | 改根 `.gitignore`（**不在 §4.1 白名单 ⇒ 需授权**）；会改变 rg 检索语境（该文件注释明示「参考仓全部保持可搜索」） | `git --git-dir=<snap> --work-tree=D:\eureka_agent ls-files --others --exclude-standard -- . \| Measure-Object` 从 66,284/3.37s → <2,000/<200ms | 需授权；不可默认执行 |
| **A3** | **多核分片 + offset 隔离**（§4.15 已支持）：把 4–5 个组 lead 拆到 2–3 个独立核/实例，各自独立 worktree 或独立 `cwd` | 每核独立车道 ⇒ 总吞吐 ≈ N × 4.8 步/分 | 每实例 ≈2.6GB；需 ≤3–4 并行（资源门）；**同一 worktree 多实例不会扩容**（同 gitdir 且跨进程无锁 ⇒ 只会互踩）⇒ **必须不同 cwd/worktree** | 两实例并发各跑 10 分钟，各自吞吐 ≥4.5 步/分，且 `index.lock` 错误数 = 0 | 合 §4.15；需资源门 ≥6144MB |
| **A4** | DB 治理：dev 用 `opencode-dev.db`(673MB) 而非 16GB 主库 / 定期 VACUUM | 降低 SQLite 次级放大（全局扫描 2.6–15.4s 曾实测） | 需停机窗口；16GB 库 VACUUM 耗时不可控（>5min 风险 ⇒ 需人类豁免） | 只读探针 `SELECT ... ORDER BY time_created LIMIT N` 从 2,599ms（仅 id）降到 <100ms | 不触红线 |

#### (B) 最终产物 eurekaagent

| # | 做法 | 预期收益 | 代价/风险 | 一句话机测判据 | 红线 |
|---|---|---|---|---|---|
| **B1** ⭐ | **产品默认 `snapshot: false`**（若 eureka 不依赖 revert/快照追溯） | 直接消除整条车道（含治理三族） | 丢失文件级回滚；**须先证明 eureka 未使用**（U3/U0 是否调 `revert`/`patch` — **当前未实证**） | 12 会话并发 + 治理三族在跑：`removing gitignored files` 计数 = 0，单步 P50 降 ≥30% | 需契约/需求确认，属设计取舍 ⇒ 呈人类 |
| **B2** | **每实例独立 cwd/工作根**（核 `serve` 显式 directory，使 `Hash.fast(worktree)` 分桶） | 多实例互不踩 index.lock；防止故障扩散 | 需 U0 起核参数改造（`modules/模块0_核适配层`）；不同桶 ⇒ 无共享快照 | 同 worktree 双实例 60s 内 `index.lock` 错误 = 0（L-D 给的判据） | 改 U0 属自建路径，合法；不改 `opencode/` |
| **B3** | **按 worktree/project 多核路由**（一个用户工程一个核） | 车道并行 ⇒ 吞吐 ≈ 核数 × 容量 | 内存 ≈1GB/核 + 编排复杂度；桥需按核路由 SSE | N 个用户工程并发，各自单步 P50 不随总数上升 | 需桥侧路由改造 |
| **B4** | 把**治理三族**下沉到独立核/独立 worktree（评审类只需读） | 治理不占用户会话车道 | 跨核上下文传递成本；治理状态投影需对账 | 三族 review 期间，用户会话单步 P50 不升高 | 涉治理架构 ⇒ §4.11 呈人类 |

**推荐**：开发 harness → **A1（先删陈旧 lock + snapshot:false，最便宜且决定性）**，其次 A2/A3；最终产物 → **B1 优先评估（需先证 eureka 不用快照）**，否则 B2（隔离）→ B3（多核路由）。

---

## 二、假设证伪表（含主线程口径核对）

| # | 假设 | 判据 | 实测 | 裁决 |
|---|---|---|---|---|
| H-A | 模型/API 吞吐是瓶颈 | 并发 12 vs 16 是否衰减；单步是否 ≈ 上下文/tok·s；换 provider 是否改善 | 12/16 并发墙钟均 21s（零衰减）；单步 25s ≫ 生成所需 3–11s；同进程换 deepseek-flash 25.0s→29.2s（不变） | **被证伪** |
| H-B | 上下文长度是瓶颈 | 83k vs 152k 同会话步时 | 83k → 270.1s；152k → 225.4s（**反向**） | **被证伪** |
| H-C | 机器资源（CPU/内存/磁盘）饱和 | CPU 占用率 / avail / 磁盘队列 | 16 logical CPU，4 进程合计 ≈523% ⇒ **32.7%**（主线程口径核对）；avail 7,415MB–11.7GB；磁盘队列 0–1、空闲 95–99% | **被证伪**（CPU/内存/磁盘均未饱和） |
| H-D | SQLite（16GB）单连接是唯一根因 | 同库内不同会话是否同时恶化；热路径读延迟 | 同库内 25.0s vs 225–272s（差 9–11 倍，**未同时恶化**）；按 session 读 1.68–3.88ms；`Semaphore.make(1)`（`core/src/database/sqlite.node.ts:115`）确实全进程串行，但 ms 级 | **作为唯一根因被证伪；作为次级放大未被证伪** |
| **H-E** | **快照 git 车道（per-worktree 单 permit + 关键路径）是 binding 约束** | ① 车道容量模型 60/(3×4.2s)=4.8 步/分 是否等于实测吞吐；② 车道是否在关键路径；③ 是否 100% 无效产出；④ 是否 per-worktree（能解释「别的工程快」） | ① 4.8 ≈ 实测 4.5–5.5（吻合）；② `processor.ts:111` 同步 await；③ `tracking hash=""` 1882/1882；④ `snapshot/index.ts:71` 按 hash(worktree) 分桶 | **未被证伪（保留为根因）** |
| H-F | 存在进程内全局 LLM 并发限制（解释「轮转」） | 源码是否有全局 Semaphore；日志行语义 | `packages/llm/**` 无 Semaphore；`llm.ts:95-103` 仅 4 个 lookup 用 `concurrency:"unbounded"`；stream 行是「开始消费」事件（`:86-93`） | **作为「LLM 层限流」被证伪**；其「轮转」现象由 H-E 的车道节律解释 |

---

## 三、证据索引（可复算）

| ID | 证据 | 位置 / 命令 |
|---|---|---|
| E-1 | track 在每步 LLM 流前**同步** await | `opencode/packages/opencode/src/session/processor.ts:107-111`（注释：Pre-capture snapshot before the LLM stream starts） |
| E-2 | 每 worktree 一把单 permit 锁，key=gitdir，**进程内 Map** | `snapshot/index.ts:55-64`（`new Map<string, Semaphore.Semaphore>()`）、`:165`（`lock(state.gitdir).withPermits(1)`） |
| E-3 | gitdir 按 `<project.id>/<hash(worktree)>` 分桶 | `snapshot/index.ts:71` |
| E-4 | 失败被吞：stage 只 warning；write-tree 不校验退出码 | `snapshot/index.ts:146-160`、`:341-344` |
| E-5 | track/patch 内部即全 worktree 扫描 | `snapshot/index.ts:235-298`（`add()`：`diff-files` + `ls-files --others --exclude-standard` + `check-ignore` + `fs.stat` + `drop`/`stage`）、`:349-358`（`patch()` 再 `add()` 一次） |
| E-6 | 清理循环是**每 1 小时**，故 7s 节律**不是**后台 prune，而是各会话 track 请求 | `snapshot/index.ts:761-766`（`Schedule.spaced(Duration.hours(1))`） |
| E-7 | 主线程只读实测：`ls-files --others` = **66,284 候选 / 3,370ms** | `git --git-dir=<snap> --work-tree="D:\eureka_agent" ls-files --full-name --others --exclude-standard -- .`（`GIT_OPTIONAL_LOCKS=0`） |
| E-8 | 主线程只读实测：`diff-files` = 264 变更 / **873ms**；index 条目 6,109 / 181ms | `git --git-dir=<snap> --git-dir ... diff-files --name-only -- .`、`git --git-dir=<snap> ls-files` |
| E-9 | **陈旧 index.lock**：0 字节，mtime `2026-10-17 14:46:06`；index 最后写 `2026-10-17 14:46:04` | `Get-ChildItem "$env:USERPROFILE\.local\share\opencode\snapshot\global\ee07c444…" -File \| Select Name,Length,LastWriteTime` |
| E-10 | track 成功率 0：`tracking hash=""` 1882/1882 | L-A §5（日志 `%USERPROFILE%\.local\share\opencode\log\opencode.log`，UTC，+8=本地） |
| E-11 | 两实例窗口重叠 84/171 = 49% ⇒ 无跨进程串行 | L-A §4（同日志，按 run `385c5a19` / `d7059e1e` 分段） |
| E-12 | 单会话（队列 1）25.4s/步 vs 12–15 会话 172.0s/步；步内该会话**零日志**（静默等待） | L-A §2（n=66 / n=171） |
| E-13 | SQLite 全进程单连接串行 | `opencode/packages/core/src/database/sqlite.node.ts:115-116`（`Semaphore.make(1)`） |
| E-14 | LLM 层无全局并发限制 | `opencode/packages/opencode/src/session/llm.ts:86-93`（stream 日志）、`:95-103`（仅 lookup 用 unbounded）；`packages/llm/**` 无 Semaphore（L-C §4） |
| E-15 | 子会话与父共享同进程/同 Session/同快照 | `opencode/packages/opencode/src/tool/task.ts:202-218`、`:256-266` → `prompt.ts:1222-1228` → `processor.ts:111` |
| E-16 | U0 每会话及 subagent 均 `POST /session` 到同一核 | `modules/模块0_核适配层/u0_kernel_adapter.py:750`、`:1192-1198` |
| E-17 | 桥池只在桥侧，不能绕过核内车道 | `modules/模块0_核适配层/u0_capacity_params.py:84/97/105`、`u0_http_bridge.py:4307` |
| E-18 | worktree 规模（repo 自述）：~556K 文件 / ~23.8GB；`.gitignore` 仅排除 3 目录 | `D:\eureka_agent\.gitignore`（2026-10-12 注释） |
| E-19 | DB 规模与参数 | `opencode.db` 16,253,210,624B；journal_mode=wal / page_size 4096 / page_count 3,970,674 / busy_timeout 5000（L-B §2） |

---

## 四、未闭合项（明确「当前不可判定」+ 缺什么观测面）

| # | 未闭合项 | 缺的观测面 |
|---|---|---|
| U-1 | **binding 归属是「反推」而非直接观测**：H-E 靠吞吐容量模型吻合（4.8 vs 4.5–5.5）判定 | 缺**通道占用率打点**（track 起止时间戳 / 每 gitdir permit 占用直方图）或 Effect fiber dump。**这是本报告最重的一条未闭合** |
| U-2 | `loop step=N` 日志是步首还是步尾 ⇒ L-A §2 的分段语义可能有整体平移 | 需源码确认该日志点（L-A 未查） |
| U-3 | 单次测量：3.37s / 0.87s 均为单发，**负载敏感**，未做 ≥2 次隔离复跑与冷/热缓存区分 | 缺多次采样 + 底噪标定（§R-04-4 口径） |
| U-4 | L-A 报的「track 周期 ≈2.2s」与主线程实测 4.2s 的差异口径未对齐（2.2s 可能只是 `removing→failed` 段） | 缺 `GIT_TRACE_PERFORMANCE` 或分段打点 |
| U-5 | 陈旧 index.lock 的**原始持有者**无法归因（进程早已退出；仅剩 mtime 10-17 14:46:06） | 无法补：历史进程不可回溯 ⇒ 永久「当前不可判定」 |
| U-6 | 产品端是否真会 10+ 同核并发（Cherry 多 tab / 集群树 / 三族并行） | 缺产品运行期并发会话画像（需活测，本轮只读不启 dev） |
| U-7 | eureka 是否使用 snapshot/revert（决定 B1 是否可行） | 缺 U0/U3 中 `revert`/`snapshot`/`patch` 调用面检索（L-D 未做） |
| U-8 | 16GB DB 写侧锁等待 | 只读约束禁写 ⇒ 无法测；需独立实例做注入实验 |
| U-9 | 3 个其他 project 桶（`012780…`/`4392b9…`/`dd9ae2…`）对应哪个 worktree 未核 ⇒ 「只有本仓两进程相撞」仍属推断 | 缺桶 → worktree 的映射核验 |

---

## 五、建议主线程下一步验证两件事（先红后绿，单变量消融）

1. **车道消融（决定性、最便宜）**：在同一 12–15 会话配置下，(a) 先只**清理陈旧 `index.lock`**（0 字节、10-17 遗留）测 10 分钟；(b) 再设**该实例** `"snapshot": false` 测 10 分钟。
   - **判绿**：总吞吐 4.5–5.5 → **≥10 步/分**，且 `removing gitignored files from snapshot` 计数 → 0。
   - **判红（先红证）**：若吞吐仍 ≈4.8，则 H-E 被推翻 ⇒ 车道不是 binding，须回到 CPU/sqlite fiber 面（此时 U-1 升级为主攻项）。
   - ⚠️ 需人类授权（配置写面不在 §4.1 白名单；机器级配置会影响隔壁支线 ⇒ §4.15 协同通告 + 对方 ack）。
2. **成本归因消融**：临时给 `opencode/`、`cherry-studio-v1.9/`、`vscode/` 加 ignore（可回退，1 行 3 条），复测 `ls-files --others` 时间与吞吐。
   - **判绿**：66,284/3,370ms → <2,000/<200ms，且单步 P50 下降 ≈ 车道服务时间的差额。
   - 该实验同时证明「车道服务时间 ∝ worktree 基数」，即**本机本仓状态性**的确切权重。

---

## 六、叶台账

| 叶 | 职责 | task_id（原文） | 第二落点 | 状态 |
|---|---|---|---|---|
| L-A | 串行点定位（日志时间轴 + 跨 run 重叠） | `ses_e68d4f894ffeWYThCh6q2bhD0o` | `test_reports/investigation/speed_20261101/L-A.md` | 已完成 |
| L-B | 替代假设证伪（API/上下文/CPU/DB） | `ses_e68d4d99fffeJyNp86nRUyKQoS` | `.../L-B.md` | 已完成 |
| L-C | opencode 源码归因 | `ses_e68d4ac53ffeyYZLqpw0iWTqzU` | `.../L-C.md` | 已完成 |
| L-D | 传染性 + 解锁方案（产品代码/契约） | `ses_e68d4926affeKt1FeZJLJ5qXJ4` | `.../L-D.md` | 已完成 |
| 主线程 | 拓扑复核 + 口径核对（E-7/E-8/E-9/E-18 独立实测）+ 报告 | —（非 subagent） | 本文件 | 已完成 |

> 状态为「已完成（调查）」，非「已闭合」：U-1~U-9 未闭合，根因归属**待人类裁决**，两个消融实验**未执行**（本轮只读约束）。
