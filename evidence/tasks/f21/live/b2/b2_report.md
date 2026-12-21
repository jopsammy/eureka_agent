# F21 通道 B 第二棒（B2）报告 —— K5（E4 多开）/ K6（E5 自迭代）产品入口端到端受控验证

> 执行：2026-10-05 21:33–21:58（B2 subagent，popper-sword-coding 骨架：观测面=端口监听图/进程谱/runtime_ports/实例日志/renderer DOM；参照通道=spawn 前快照+期望终态+独立反查源；三选一不变量=(c) 对账收口 + 关闭后零残留）。
> 证据根：`d:\eureka_agent\test_reports\f21\live\b2\`。
> **结论速览：K5 = 未达成（部分达成面全绿，真 spawn 后实例死于引导期，归因=同仓并发 electron-vite 构建面互毁〔假设级，证据在档〕）；K6 = 当前不可判定（未点火——环境保护冻结，UI 零风险面亦因基线未恢复而未收）。**

---

## 一、K5（E4 多开按钮）—— 三值结论：**未达成（未闭合）**

### 1.1 判据 → 触发路径 → 证据

| 判据面 | 结果 | 证据（本目录） |
|---|---|---|
| I8 红先证（spawn 前反事实断言「base+100 四口全监听」→ 期望 AssertionError） | ✅ **raised=True**（缺 [5273,9433,23433,4196]） | `k5_result.json` `i8.red`；复算：`python b2_lib 语境下断言四口 port_listening` |
| I7 入口在场（agents 页顶栏 SpawnInstanceButton 锚点） | ✅ 命中 1（renderer 含 E4/E5 修复后代码） | `k5_button_anchor.png`（172KB）+ `b2_preflight.json` `anchors.spawnBtn=1` |
| 二次确认弹层（预览谱） | ✅ 预览全对：`dev-100（offset 100）：vite 5273 / cdp 9433 / api 23433 / kernel 4196；桥共享 8770（不随 offset 偏移）`；offset≠0 ✓ 桥共享语义 ✓ | `k5_confirm_popover.png` + `k5_result.json` steps.confirm_popover/preview_parse |
| trusted click 确认 → 真 spawn | ✅ toast「已拉起 dev-100（pid 26380），日志 …\start_dev_dev-100.log」 | `k5_toast.json` |
| spawn 编排正确性（谱口/attach/不掠杀） | ✅ 实例日志实证：端口谱四口+桥全对；`共享模式：检测到已健康桥（口 8770）→ attach 复用`；`桥口不清场（属他实例共享桥）`；`--no-kill 无清场`；vite 5273 **+25.7s 就绪** | `start_dev_dev-100.log`（tail 载于 `k5_e60_consistency.json`） |
| **四口全部 LISTENING（≤300s）** | ❌ 仅 vite 就位（+25.2s）；cdp/api/kernel 未至——新实例死于 electron 引导早期（300s 轮询尽） | `k5_spawn_poll.json` |
| E60 一致性（runtime_ports_dev-100.json 等值机判） | ❌ 文件未落盘（主进程未及落盘即死） | `k5_e60_consistency.json` `found:false` |
| 受控关闭 + 零残留 | ✅（自然清亡 + 核对）四口空、零可疑进程、基线桥 8770 全程未被触碰（owner 28036 恒定） | `b2_final_residue_check.json` `residue_clean:true` |

### 1.2 归因（红先证纪律：假设级标注，证据链公开）

**死亡链**：spawn 21:34:19 → dev-100 vite 就绪 21:34:45 → **21:34:49 dev-100 electron 产生 userData/logs 两个 audit 桩后零输出即死**（`test_reports/instances/dev-100/userData/logs/` 仅 2 个 audit json）→ 同窗口基线死亡（vite 5173/CDP 9333 先死；kernel 4096/api 23333 残存至 21:40:10 被外部重启清场，见 start_dev_latest.log）。

**主假设：同仓并发 electron-vite dev 共享构建面互毁**——第二实例 `npm run dev` 链中 `generate:openapi && biome format --write` 于 21:34:25 触碰共享源树（"Formatted 1 file"）→ 基线 electron-vite watcher 触发 main 重建；双 rolldown **并发写共享 `cherry-studio-v1.9/out/`**（Windows 文件占用竞态）→ 双方构建/引导崩溃。

**证据链**：① 时间强相关（互毁窗口 = spawn 后 90s 内）；② dev-100 日志恰在 `building ssr environment for development` 后截断；③ 双方均无运行期崩溃日志（死于构建/引导期，非运行期）；④ 基线死亡形态非自然（vite node 死而 electron 主进程残存——非窗口关闭形态）；⑤ `generate:openapi` 的 biome 每次运行必触碰 `src/main/apiServer/generated/openapi-spec.json`（三次运行日志均见 "Formatted 1 file"）。

**证据局限（如实登记）**：out/ 的 21:34 直接写证据被 21:40 外部重启重建覆盖（`out/main` 8 件 mtime 全=21:40）；本环境 19:26/19:30 已有两轮自发死亡-重启 churn（start_dev_latest.log）+ F17 支线 6 个 opencode 高负载，**外部因素不能 100% 排除**。mock spawn 单测（E4 impl 22/22）结构上不可能覆盖此缺陷形态——正是通道 B 存在的价值。

### 1.3 处置

真 spawn 预算 1/2 已用；**第 2 次放弃**——重跑大概率再次杀死刚被外部重启、人类活跃使用中的基线（环境保护优先，任务书「操作温和」约束）。K5 判据修复方向（供主线程/人类裁决）：第二实例 spawn 前须隔离构建面（如 `out/` per-instance 化 / 跳过 `generate:openapi` 步骤 / 复制仓快照），属 E4 产品缺陷修复范畴。

---

## 二、K6（E5 自迭代藏式按钮）—— 三值结论：**当前不可判定（未点火）**

| 面 | 状态 | 说明 |
|---|---|---|
| I8 红先证（20000 档五口反事实） | ✅ raised=True（缺 [25173,29333,43333,24096,28770]） | `k6ui_result.json` `i8.red` + `k6ui_ports_before.json` |
| UI 入口链（面板→暗红钮→hover 梗→弹层三按钮→饶它一命） | ❌ 未收 | 零风险脚本就绪（`b2_k6_ui_only.py`，含 spawn 计数哨兵+饶它一命零调用断言）；**基线 CDP 9333 在 21:46–21:56 的 600s 窗口内未恢复**（外部重启 electron 仍在引导）→ 判「当前不可判定（基线 CDP 未在窗口内恢复）」 |
| 点火端到端（五口/数据根 `.eureka-self-iteration/self-iteration-20000`/E61 对账/受控关闭） | ❌ 未执行 | **主动冻结**：K5 已实证同一 spawn IPC 路径（同 `npm run dev` 共享构建面）存在互毁风险；点火 = 大概率二次杀死基线。单测级判据已闭合（E5 impl 38/38 + UI 9/9），端到端留待缺陷修复后补测 |

**K6 处置选项（交人类裁决）**：A. 先修 K5 归因的构建面隔离缺陷，再补 K5/K6 端到端；B. 在无人类使用的窗口期人工陪测一次真点火（接受基线死亡风险）；C. 接受单测级闭合 + 本报告风险登记，端到端标「当前不可判定」结案。

---

## 三、环境事件登记（全部如实）

| # | 时间 | 事件 | 归属 |
|---|---|---|---|
| E1 | 21:33 | 基线四口+api+bridge 在线；**基线无 start_dev 父进程**（19:30 run 的编排 python 已不在——孤儿运行态） | 环境事实（`b2_preflight.json`） |
| E2 | 21:34–21:40 | **基线 dev 实例死亡**（vite 5173/CDP 9333 先死；kernel/api 残存至 21:40）。发生于我 K5 真 spawn 窗口内；**我的脚本该窗口零 taskkill**（`k5_result.json` 无任何 kill_out；唯一清场来自 21:40:09 外部重启 run） | 与 K5 spawn 强相关（归因见 §1.2） |
| E3 | 21:40:09 | **外部行为者（主线程/人类）重启 start_dev.py**（PID 14020；清场杀残留 kernel 1604 + electron 31532） | 非本棒动作（start_dev_latest.log） |
| E4 | 21:40–21:58+ | 重启实例慢引导：vite +17.4s 就绪 → API/module-top 180s 超时（与 19:30 重生同型）→ 至 21:58 CDP/api/kernel 仍未起，但链路进程全活（python 14020→npm→electron-vite 26972→electron 32728）；机器高负载（F17 六 opencode + 4 harness） | 重启方跟进，本棒不介入 |
| E5 | 21:45/21:58 | 两次零残留核对：K5 失败实例四口全空、零可疑进程；基线桥 8770（28036）全程未被触碰 | `b2_final_residue_check.json` |

## 四、红先证与窗口标定（可复算）

- K5/K6 RED = 反事实断言「目标档口全监听」→ AssertionError（各 result json `i8.red.raised=true`）。
- 端口窗 300s = dev 全链路基线 ~35s（F11 实测 module-top +34s）×8；kernel ensureReady 120s = 核冷启 <30s ×4（未用上）。轮询间隔 1s。
- 本棒未发生 LLM 注入（K5/K6 均纯 IPC 驱动，零 API 成本）。

## 五、本棒产出物清单

脚本：`b2_lib.py` / `b2_k5.py` / `b2_k6.py`（完整版未执行）/ `b2_k6_ui_only.py`（就绪未收）/ `b2_preflight.py` / `b2_final_residue.py`。证据：上表所列 json/png + `start_dev_dev-100.log`（根 test_reports/）+ `instances/dev-100/userData/logs/`（引导期死亡实证）。
