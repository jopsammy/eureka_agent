# F21 B2 复测报告 —— K5/K6 隔离修复后复测（2026-10-05 22:58–23:12）

> 复测前提：`electron.vite.config.ts` 5 触点条件 spread + `scripts/instanceBuildPlane.ts`（`EUREKA_SPECTRUM_OFFSET=N` → `out-offset-<N>/` + `node_modules/.vite-offset-<N>`）已落盘，通道 A 全绿。
> 新增硬断言：**基线四口（5173/9333/4096/8770）全程存活 + owner PID 恒定**（连坐回归检查；23333 禁触不查）。
> 证据根：`d:\eureka_agent\test_reports\f21\live\b2retest\`。

---

## K5（E4 多开按钮）= **未达成（隔离修复有效性达成；api 未就位归因 = 新暴露的独立产品缺陷：首启 DB 无 schema 迁移）**

| 判据面 | 结果 | 证据 |
|---|---|---|
| I8 红先证（四口反事实） | ✅ raised（缺 [5273,9433,23433,4196]） | `k5_result.json` i8.red |
| I7 入口锚点 + 截图 | ✅ spawnBtn=1 | `k5_button_anchor.png` |
| 弹层预览谱解析（previewSpawn 异步填充后读取） | ✅「dev-100（offset 100）：vite 5273/cdp 9433/api 23433/kernel 4196；桥共享 8770」 | `k5_confirm_popover.png` + steps.preview_parse |
| trusted 确认 → toast+pid | ✅「已拉起 dev-100（pid 20124）」 | `k5_toast.json` |
| **vite/cdp 就位（上轮死点之后）** | ✅ vite 5273 + cdp 9433 就位（electron 主进程完整引导；上轮 vite 后即逝、cdp 未至） | `k5_spawn_poll.json` |
| **api 23433 就位** | ❌ 360s 未就位。**根因（实例日志实证）**：`MainEntry Failed to check/start API server: SQLITE_ERROR: no such table: scheduled_tasks`（+16.2s）——新实例首启 DB 无 schema 迁移（agents/scheduled_tasks/u6_awaiting_signals 全缺表）→ ApiServer 启动失败 | `start_dev_dev-100.log`（L 载于 k5_result.json 关联 tail） |
| userData 完整性（非仅 audit 桩） | ✅ **2156 文件**（Cache/Local Storage 等 electron 全套标准产物；上轮死例仅 2 桩） | 取证打印 + `k5_cleanup_final.json` 上下文 |
| runtime_ports 落盘一致 | ✅ vite 5273/cdp 9433/kernel 4196 全对；api=null（未绑定诚实落盘）、bridge=null（attach 共享语义）；instanceTag/spectrumOffset=100 对。**取值路径修正**（ports 嵌套，首轮判据路径错已更正） | `k5_cleanup_final.json` runtime_ports_check_fixed（verdict=True） |
| **基线连坐存活（本轮核心断言）** | ✅ **22 个采样点全程 alive，owner PID 恒定**（21044/28180/27220/28036，spawn 前→点火后→轮询 360s→关闭后）——上轮互毁根因消除 | `k5_result.json` baseline（all_alive=True, owner_anomalies=[]） |
| 受控关闭 + 零残留 | ✅ kill_tree(20124) 整树；四口空；`out-offset-100/` + `node_modules/.vite-offset-100/` 删除核对；instances/dev-100 与 runtime_ports 文件清 | `k5_cleanup_final.json`（residue_clean=true） |
| kernel 4196 | — 懒拉起语义（产品预期，未判红） | 日志「请在 Cherry GUI 点 Eureka Agent 一键拉起」 |

**判定**：隔离修复（本复测标的）= **有效达成**（基线零连坐 + 实例完整引导过上轮死点）；K5 案整体 = **未达成**，红在 api 23433——**新暴露的下游独立缺陷（多开实例首启 DB schema 未迁移）**，与互毁根因无关，上轮被更早死点掩盖、通道 A mock spawn 结构性不可覆盖。kernel mirror WARN 流（birth registration failed）为 kernel 懒拉起语义衍生，非缺陷。

## K6（E5 自迭代藏式按钮）= **通过**

| 判据面 | 结果 | 证据 |
|---|---|---|
| I8 红先证（五口反事实） | ✅ raised（缺 [25173,29333,43333,24096,28770]） | `k6_result.json` i8.red |
| UI 零风险面 | ✅ chain=1 → panel 开 → 暗红钮=1 → hover tooltip「⛔ 千万不要点这个按钮（点了会拉起自迭代隔离实例，你确定你认识它？）」→ 弹层「都说了不要点。…饶它一命 / 我意已决，点火」 | `k6_tooltip.png` / `k6_confirm_modal.png` + steps |
| 真点火 | ✅ toast「已点火 self-iteration-20000（pid 3860）」 | `k6_toast.json` |
| **硬三口就位（20000 档谱语义）** | ✅ **+20s 内** vite 25173 / cdp 29333 / **bridge 28770（自迭代独占桥，base+offset）**全就位 | `k6_poll.json` |
| 软项 | api 43333 未起（K5 同根 DB 迁移缺陷，预期内）；kernel 24096 懒拉起未起（语义预期） | 同日志形态 |
| runtime_ports 落盘一致 | ✅ vite/cdp/kernel 匹配；instanceTag='self-iteration-20000'、offset=20000 | `k6_runtime_ports.json` |
| 数据根 | ✅ `.eureka-self-iteration\self-iteration-20000\` 含 **opencode-data/opencode-cache/opencode-config/opencode-state** 四 XDG 件 + userData + 桥日志。**器械假红更正**：首轮判据按无前缀名查（cache/config/state）误红，修正后通过（区分力保留：缺任一件仍 False） | `k6_data_root.json` + `k6_data_root_fixed.json` |
| 受控关闭 + 零残留 | ✅ kill_tree(3860) → **1.9s 五口全空**；`out-offset-20000/` + `.vite-offset-20000/` + 数据根 + 实例目录全清核对 | `k6_result.json` steps + `k6_artifact_cleanup.json` |
| **基线连坐存活** | ✅ 8 采样点全程 alive、owner 恒定 | `k6_result.json` baseline |

## 异常/环境登记

- E1：基线 api 23333 自查测起始终 None（21:40 外部重启后未起；与 dev-100 的 DB 缺表根因是否同源未查——基线归主线程 owns，仅登记）。
- E2：K6 数据根判据首轮器械假红（无前缀口径），已更正落盘，未计入产品缺陷。
- E3：两次 spawn 均走产品按钮（未手动直跑 start_dev.py）；关闭均 PID 精确 taskkill /T /F；基线四口两轮全程未被触碰。
- E4：spawn 预算——K5 本轮用 1（共 2/2 用尽，首轮 21:34 那次已计）；K6 本轮用 1。无重试。

## 给主线程/人类的后续建议（不擅动）

K5/K6 共同红项 api（多开/自迭代实例首启 DB 无 schema 迁移 → ApiServer 拒起）= 新缺陷候选，建议立项修复（首启迁移或 MainEntry 检查容错），修复后 K5 可再补一次真 spawn 收口（预算需人类追加）。
