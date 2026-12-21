# L-D：传染性判定 + 解锁方案（只读调查）

- 角色：L-D（传染性 + 解锁叶）· 隶属 GL-SPEED-RCA
- 时间：2026-11-01
- 性质：**纯只读**。未改任何产品代码/契约/锚点/rules/public/opencode 源码；未启停 dev/核/桥；未 kill。
- 证据口径：每条判断附 `file:line`；读不到的写「当前不可判定 + 缺什么」。

---

## §1 传染性矩阵

| # | 面 | 判定 | 依据（file:line） | 说明 |
|---|---|---|---|---|
| 1 | U0 核适配层 | **继承** | `modules/模块0_核适配层/kernel_guardian.py:1948`（`[self.kernel_bin, "serve", "--port", …]` 单进程）；`u0_kernel_standalone.py:4-6`（一 dev/Cherry 实例一个常驻核）；`u0_kernel_adapter.py:750`（`POST /session`）、`:788`（`prompt_async`）、`:1192-1198`（spawn subagent 亦 `POST /session`） | 适配层不自己跑模型：它只是一组指向**同一个** `opencode serve` base URL 的 async HTTP 调用；所有会话都在**同一核进程**内。适配层文件内**无** `Semaphore/pool/max_workers` 命中（grep 该文件仅命中 bridge 侧），即**无自建并发池**。 |
| 2 | U0 桥（含容量参数） | **不继承**（不能绕过） | `u0_http_bridge.py:4-9`（S2 定位：Python 侧 HTTP server 转发到**同一个** `opencode serve`）；`:4307`（`BoundedSemaphore(BRIDGE_MAX_WORKERS)` 只卡 handler）；`:3538`（SSE client token 独立）；`u0_capacity_params.py:84`（worker=24）、`:97`（SSE 池=48）、`:105`（HTTP 池=32）、`:141`（SSE_CLIENT_MAX=8） | 这些全是**桥自身准入 / 桥→核连接池**：只决定「多少请求能同时在桥里排队」，**不给核增加执行槽位**。若串行发生在核内，加宽桥 = 让更多请求更快地进入同一个排队口（更差的观感而已）。**桥不会把症状传下去，也不能把症状解掉。** |
| 3 | 治理三族 subagent | **继承** | `u0_kernel_adapter.py:1161-1207`（`spawn_subagent` = `POST /session` + `agent`，**无 CLI/进程 spawn**；注释明写「非进程启动」）；`:1188-1190`（`parentID` 显式进同一核的会话树）；`模块3_控制面闸门/agent_config/Geass/Geass_config.json:2-3`、`模块2_状态投影引擎/agent_config/Homura/Homura_config.json:2-3`（`id` + `model` = opencode agent 配置形态） | 三族 = **核内 agent 配置下的子会话**，与主会话共享同一核的执行槽位。GN-004 目录存在但 `GN-004_config.json` 本次**未逐行核**（见 §6）。 |
| 4 | 会话数量模型（10+ 并发是否现实） | **继承（症状会出现）** | `u0_kernel_adapter.py:750`（每个 Cherry 会话/agent 一次 `POST /session`）；`:1188-1190`（治理 subagent 挂 `parentID` 继续占同一核）；`modules/模块12_集群树可视化/src/domain/clusterTree.ts`（集群树以**多会话树**为数据模型）、`src/domain/forest.ts`（多根森林） | 产品里「一个 worktree / 一个核」承载：多 tab 会话 + 每会话 tree 的 subagent + 三族治理会话 ⇒ 并发会话数由**用户开 tab 数与委派宽度**决定，**没有核层上限**。即：10+ 并发在产品里是**正常路径**，不是压力测试特例。 |
| 5 | 快照共库（index.lock 互踩） | **取决于 worktree（同 worktree 继承 / 异 worktree 不继承）** | 实测列举 `~/.local/share/opencode/snapshot/`（2026-11-01）：`012780c4…` / `4392b9fd…` / `dd9ae275…` 三个 **project 哈希目录** + `global/`；事实共享路径为 `global/ee07c444…` | 快照仓库按**项目/woktree 分库**：不同 worktree ⇒ 不同哈希目录 ⇒ 不互踩（本机已有 3 个独立目录为证）；**同一 worktree 的多实例**（或核 cwd 落在非 git 目录 → 落入 `global` 桶）⇒ 共用同一 gitdir ⇒ `index.lock` 互踩。核 `serve` 启动行 `kernel_guardian.py:1948` **未带 `--directory`**，工作目录由 Popen 继承 ⇒ 具体桶由启动 cwd 决定（**本项未读取 Popen cwd 实参，见 §6**）。 |

---

## §2 一句话传染性结论

**会出现，且取决于并发会话数**：eurekaagent 的会话、subagent、三族治理全部落在**同一个 `opencode serve` 进程**里（`u0_kernel_adapter.py:750/1192`），桥与容量参数只做准入不加核槽（`u0_http_bridge.py:4307`），因此「同核内多会话串行 + 单步 200–270s」在产品里会随「多 tab / 宽委派」重现；快照 `index.lock` 只在**同 worktree 多实例**（或核 cwd 非 git 落入 `global` 桶）时复现。

---

## §3 方案表（开发 harness：只影响我们自己的并行开发效率）

| # | 做法 | 预期收益 | 代价与风险 | 一句话机测判据 | 红线检查 |
|---|---|---|---|---|---|
| H1 | **多核分片 + offset 隔离**：把 5 组 lead 按闭包拆到 2–3 个核实例，各组 `EUREKA_SPECTRUM_OFFSET=<N>`（vite 5173+N / cdp 9333+N / api 23333+N），桥共享（worker=24 已按 N=6 设计，`u0_capacity_params.py:84`），每核用**独立 worktree/cwd** 使快照分库 | 串行从「进程内 1 条」变「进程间 N 条」，总吞吐近似 ×N（受内存门限制 N=3~4，`u0_capacity_params.py:9-14`） | 内存：单实例 ~2.6GB + 每核 ~1GB（`u0_capacity_params.py:9-11`）；需清理/回收，跨实例会话登记一致性需自查；分片会带来跨片协同（TSL）开销 | 同一批 12–15 会话：总吞吐 4.5–5.5 步/分 → **≥ 2×**，且每实例 `opencode.log` 在 60s 窗口内 `index.lock` 错误计数 **= 0** | 不改 `public/`、不改 `opencode/`（只用 cwd/env/offset 外部手段）；§4.15：禁「他路在场即阻塞」、必登记 offset、**禁跨线 kill**（只按自有 PID 树）；§4.16 资源门 avail ≥6144MB、单次测试 ≤5min |
| H2 | **快照隔离**：给每个并发实例一个**独立 cwd/worktree**（`git worktree add` 或复制工作树），使 `~/.local/share/opencode/snapshot/` 落不同哈希目录；退路 = 若核支持 snapshot 开关 env，则按实例关快照（**env 名未实证 → 需先探**） | 直接消除「每 ~7s 一次 `index.lock` 失败 ⇒ 工具前置重试」的整段附加延迟；单步墙钟预计显著下降 | 磁盘/同步成本；工作树副本可能引入「代码不同步」误判；关闭快照会丢回滚能力（仅限开发 harness） | 12–15 会话并发 60s：`index.lock` 错误 **0 次**（当前 ~每 7s 一次），且单步墙钟 P50 相对基线下降 ≥ 30% | 不改 `opencode/` 源码（`AGENTS §4.2` 基线零改动）；不改 `public/`；快照目录属 `~/.local`（非受保护路径） |
| H3 | **降低总工作量**：lead 复读锚点改为一次性摘要 + 叶一律 `resume` 同一 `task_id`（`rules-7 §四`），合并粒度更粗的批次 | 步数下降 ⇒ 在恒定 4.5–5.5 步/分下直接减总时长（**不改引擎也能提速**） | 上下文质量下降风险；resume 会累积旧上下文；须防「假闭合」 | 同一任务族：总工具步数相对基线下降 ≥ 25%，且闭合判据（文件/测试/审查）不减少 | 不删语义层（`rules-7 §十一-4`）；不省 GN-004/`[V]`；不省资源门 |
| H4（低优先） | **DB 治理**：`VACUUM` / 分库 / 换 `opencode-dev.db` | 若 DB 写入是每步瓶颈，可降单步耗时 | 收益**当前不可判定**：本次无 DB 侧 profile 证据；VACUUM 需停机窗口 | 判据待定：需先测「单步墙钟 vs DB 文件 mtime/写入量」相关性 | 不碰共享核（`§4.15` 共享面重启须协同） |

---

## §4 方案表（最终产物 eurekaagent：影响用户可见性能）

| # | 做法 | 预期收益 | 代价与风险 | 一句话机测判据 | 红线检查 |
|---|---|---|---|---|---|
| P1 | **多核分片路由（产品层）**：U0/实例层按 **worktree / project** 把会话路由到不同核实例（同 project 内多会话仍同核，跨 project 并行）；Cherry 侧仍只见一个逻辑工作区 | 用户开多 project / 多集群时吞吐近似 ×N，避免「一个核拖全站」 | 内存与端口成本；跨核会话树/登记簿聚合（`模块12` 需聚合多核 inventory）；实现面大 | 同一 worktree 10 会话并发：单步墙钟 ≤ **3×** 单会话基线；跨 worktree 2 组并发的总吞吐 ≥ 1.8× 单组 | 不改 `public/` 契约（新增端点须走 s0601）；不改 `opencode/`（`§4.2`）；U0 只改 `modules/模块0_核适配层`；不破坏 `§4.15` offset 隔离 |
| P2 | **快照按实例/按 worktree 隔离**：核 `serve` 启动时显式指定 `cwd`（或 `--directory`）为真实 worktree，确保不走 `global` 桶；同 worktree 多窗口时给第二实例独立快照根 | 消除 `index.lock` 互踩 ⇒ 单步耗时下降；**多用户/多窗口场景最直接** | 需确认核 CLI 是否支持 `--directory`（`kernel_guardian.py:1948` 目前只传 `serve --port`，支持性未核）；快照目录磁盘增长 | 同 worktree 双实例并发 60s：`index.lock` 错误 **0**；单步墙钟 P50 下降 ≥ 30% | `opencode/` 零改动（只用启动参数/cwd）；`public/` 不改；`kernel_guardian.py` 属 `modules/` 自建（可改） |
| P3 | **产品并发闸（UX 层排队）**：Cherry 侧限制单核**同时活跃**会话数（如 ≤3），其余排队并在集群树显示「排队中」；不删会话 | 并发劣化从「所有人一起变慢」改为「线性排队」，单会话体验可预测 | 用户感知「我不能全都并行」；需 UI 状态与取消路径（`模块12` TerminationModal 已有停止链） | 会话数从 3→12：单步墙钟增幅 ≤ 1.5×（当前 200–270s/步为无闸劣化） | 不改 `public/`；渲染层改动须走 `§4.2.1` 逐文件列名授权；不影响治理裁决语义 |
| P4（低优先） | **降低单步固定成本**：上下文压缩阈值 / 复读锚点瘦身 / 减少每次 prompt 注入段（`prompt_segments/` 现有分段可裁剪） | 直接降低每步 200–270s 中的固定开销 | 治理正确性风险（少了纪律段可能踩红线）；收益需实测 | 同会话同任务：单步墙钟相对基线下降 ≥ 20%，且治理类红线用例全绿 | 不得削减 `rules-0` 保留义务段 / GN-004 / EC-6/EC-7；不改 rules 正本 |

---

## §5 推荐

**开发 harness 首选 = H1（多核分片 + offset + 独立 cwd/快照）**：串行主体在核进程内（`u0_kernel_adapter.py:750` + `kernel_guardian.py:1948` 单核），加宽桥无效（`u0_http_bridge.py:4307` 仅准入），只有「多进程」能真正扩大并行宽度；§4.15 已提供 offset 与登记表，落地成本最低。快照锁再用 H2 收尾（H1 里天然包含独立 cwd）。

**最终产物首选 = P2 + P1 组合，先 P2**：P2（快照/`cwd` 隔离）改动小、直接命中已测「每 7s `index.lock`」，且不触碰契约；P1（多核路由）才是产品「10+ 会话」的根本解，但需先补 `kernel_guardian.py:1948` 的 `--directory`/cwd 支持与跨核登记聚合设计。

---

## §6 未闭合项（当前不可判定 + 缺什么）

1. **核 `serve` 的实际 cwd 与 `--directory` 支持性** —— `kernel_guardian.py:1948` 只见 `[kernel_bin, "serve", "--port", port]`，未读到 Popen 的 `cwd=` 实参（本次工具调用预算未能覆盖该行段）。缺：`kernel_guardian.py` 中 Popen 调用处实参 + `opencode serve --help` 输出。
2. **快照 `global` 桶的判定条件** —— 已实测存在 3 个 project 哈希目录 + `global/`，但「何时落 `global`」未实证。缺：核侧 project id 计算逻辑（`opencode/` 源码只读查阅）+ 两个实例的启动 cwd 实证。
3. **串行的真正瓶颈（核内单活跃 turn vs 快照重试 vs DB 写）** —— 「`message=stream` 严格轮转」是现象，未定位到核内具体闸门；快照 `index.lock` 是否在关键路径上仍未量化。缺：核内 `/session/status` 时间线 + `index.lock` 失败与 step 起止时间戳的对齐 + DB 写入耗时。
4. **GN-004 配置是否与 Geass/Homura 同形** —— `模块5_独立评测调度/agent_config/GN-004/` 目录存在，`GN-004_config.json` 未逐行核。缺：该文件 `id`/`model`/`tools` 行号。
5. **产品端 10+ 并发是否真被触发** —— `模块12` 提供多会话树模型（`clusterTree.ts`/`forest.ts`），但「一次真实用户路径能否稳定产生 10+ 同核会话」未实测。缺：Cherry tab 并发开/委派宽度实测（通道 B 机械活测）。
6. **桥 `BRIDGE_SSE_CLIENT_MAX=8`（`u0_capacity_params.py:141`，按 N=6 实例 GES 6 条设定）在产品单实例多 tab 下是否成为新上限** —— 未实证。缺：单实例多 tab 的 SSE 连接数实测。
