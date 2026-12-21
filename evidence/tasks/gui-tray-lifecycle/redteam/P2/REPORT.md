# f48 红队 P2 · 孤儿 / 泄露 live（3 起停循环）

- 角色：f48 redteam 组 lead（中层）；召回块已加载 G0 + mdlt-machinery。
- 日期：2026-12-04 21:19–21:23（+08:00）
- 实例：offset=330，`--self-iteration` + `EUREKA_ISOLATION=full`，独占 kernel 23666 / bridge 9100 / hsg 9109 / vite 5503 / cdp 9663 / api 23663。
- 驱动：`leak_driver.py`（代码级 deadline 285s；每轮 spawn→ready→运行采样→`start_dev --stop`→grace→after 快照；finally 精确清理）。原始数据：`p2_cycles.json`。
- **判定口径**：孤儿 = 本实例自有 PID（state pids + detached child 后代 + 我端口 owner + cmdline 含 `dev-330`/`self-iteration-330`）在 stop 后仍存活（同 create_time）；并附全机 eureka 进程 before/after 差分（诚实标注外部 churn）。

## 一、三轮结果

| 轮 | spawn | isolation | 自有进程数 | stop | stop 报告 killed | 遗留自有 PID（孤儿） | 我端口残留 | tag 进程 | after avail |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ready（39.2s） | full | 17 | stopped rc0 ports_released=true；guard_stops kernel/bridge rc0 | child 7592 / dev 22724 / bridge 32956 | **0** | 无 | 无 | 14878MB |
| 2 | ready（34.7s） | full | 15 | stopped rc0 ports_released=true；guard_stops kernel/bridge rc0 | child 12356 / dev 21312 | **0** | 无 | 无 | 14392MB |
| 3 | ready（35.5s） | full | 16 | stopped rc0 ports_released=true；guard_stops kernel/bridge rc0 | child 13952 / dev 29676 | **0** | 无 | 无 | 14557MB |

- **孤儿数三轮均 = 0**（自有 PID / tag / 我端口 / 我的端口 owner 全部判定死亡或释放，无残留）。
- **端口**：三轮 my-ports（5503/9663/23663/23664/23666/9100/9109）stop 后全 FREE；after `leftover_my_ports=[]`。
- **avail**：起始 ~11941/14877/14306 → 运行 ~9806/12928/11757 → 收尾 14878/14392/14557 MB；**每轮回落且恢复，无单调恶化，无泄露趋势**。全程 ≥6144MB。

## 二、覆盖到的组件（自有进程实测）

三轮自有进程清单（15–17 个）覆盖：electron（主/gpu/renderer/utility 多进程）、node.exe（electron-vite/vite，首轮冷构建 RSS 偏高 ~3.4GB、后续 ~0.66–0.77GB，属冷构建缓存非泄露）、python：`session/server.py`(kernel 23666)、`kernel_guardian`(23666)、`u0_bridge`(9100)、HSG(9109)、`start_dev` child、cui 等。
- **首轮冷构建 RSS 偏高但 avail 已回落** → 非累积泄露。

## 三、共享面完整性（关键：本实例未触碰）

- 三轮**从未**拥有任何共享端口 owner（`shared ports owned by MY instance before = []` 各轮）。
- 本实例 full 隔离下 kernel/bridge/HSG 全在 23666/9100/9109 独占口，**结构上不触碰** 共享 23336/8770/8779/23333。
- **cycle1 共享核 23336 owner 在我 spawn+stop 前后均为 35468（不变）** → 我的 stop 未杀共享核。

## 四、诚实标注：外部并行测试 churn（非本实例孤儿）

全机 eureka 差分（`new_eureka_survivors`）在 cycle2/3 捕获到**外部**进程：`start_dev.py --target chatbox --renderer prebuilt`、`electron-vite preview`、`python -m pytest modules/模块0_核适配层/test_u0_aux_guardian.py ... test_u0_hsg_standalone...`、`u0_reclaim_userdata_archives.py --apply`、以及共享 23336 上的新 `server.py`/`kernel_guardian`/`aep.shard_worker`/`b7_worker`。
- **归因**：这些 cmdline 均不含 `dev-330`/`self-iteration-330`，且改了共享端口 owner（23336:35468→13200、8770:25388→25508 等）——**属另一并行测试在重启共享面/跑 u0 pytest，不是本实例遗留**。
- 因此本轮「全机差分」被外部 churn 污染；**孤儿判定以自有 PID 归因为准（=0）**。
- **附注（诚实）**：任务开始时点名的外部栈 PID 28100 在会话期间消失、共享 owner 变更——证据指向上述外部并行测试自身重启，而**非我的 stop**（我的 stop 只 target offset-330/339s owned PID；killed 列表仅含我 child/dev/bridge；cycle1 共享核 23336 owner 前后不变）。此点提请人类知悉。

## 五、CPU / RSS 代理（方法与局限）

- 方法：每轮运行期对自有进程集采样 `psutil` 的 `cpu_times()` 累积秒 + `memory_info().rss` 汇总（单次采样，非峰值追踪）。
- 观测：自有 CPU 累积 168 / 108 / 108s（首轮含冷构建偏高）；自有 RSS 汇总 5432 / 2469 / 2764MB（首轮含冷构建 electron/vite 峰值）。
- **局限**：单采样、跨轮进程不同不可逐轮纵向比；作为「无跨轮单调增长」的辅助判据 + avail 回落为主。未做长时序 RSS 曲线。

## 六、结论（P2）

- **孤儿：无**（3/3 轮自有孤儿 = 0）。
- **资源泄露：未观测到**（avail 每轮回落恢复、无单调恶化；无跨轮 RSS 单调增长；共享核未被本实例 stop 触碰）。
- **残余**：① 本实例 idle 未 spawn `aep.shard_worker`/`b7_worker`（需 agent 活动）→ 该两类孤儿本轮**未覆盖**（诚实，非宣称无风险）；② OFFSET_REGISTRY 记录的 dev-236「lazy-prewarm kernel guardian leak」属另一路径，本轮未复现（本实例 kernel guardian 已随 stop 干净退出）；③ 外部并行测试持续 churn 共享面，若需在洁净机复验共享面归属，须等外部测试停。
- 证据：`redteam/P2/p2_cycles.json`、`leak_driver.py`、本文件。
