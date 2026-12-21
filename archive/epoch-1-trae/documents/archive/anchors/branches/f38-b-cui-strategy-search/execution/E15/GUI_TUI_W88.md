# E15 · GUI_TUI_W88（W88b 续接 · 回合起点端到端取证）

> 角色：中层 W88b（GUI/TUI 续接）。上一轮 W88 被取消（疑似死锁）。
> 本轮判定口径：四值 `PASS / FAIL / BLOCKED / UNDECIDABLE`，不宣称闭合。
> 证据根：`test_reports/f38/f38b_w88b_gui/20261202T123645Z/`
> 时间：2026-12-02 12:39–12:48（+08:00）

## §1 前置（共享面 + offset）

| 项 | 实测 | 判定 |
|---|---|---|
| 共享核 23336 `/healthz` | 连接被拒（DOWN） | 未重启，attach 不可用 |
| 共享桥 8770 `/healthz` | 连接被拒（DOWN） | 未重启 |
| 处置 | 起**私有** kernel 23566 / bridge 9000 / HSG 9009（full isolation） | 符合任务「DOWN 则起私有」 |
| offset | 重新领用 **230**（上轮 CANCELLED-STALE RELEASED，端口复测 FREE），已登记 IN USE→RELEASED | PASS |
| provider | `~/.config/opencode/opencode.json` 存在；`Cherry-deepseek` models=`['deepseek-flash']`，apiKey present | present |
| 顶层 model 风险 | 顶层 `Cherry-deepseek/deepseek-v4-flash` **不在模型表**（上轮 harness 用此 ID → 模型无效） | 本轮显式改用 `deepseek-flash` |

## §2 boot（硬时限 240s）

| 项 | 值 |
|---|---|
| 命令 | `EUREKA_SPECTRUM_OFFSET=230 EUREKA_ISOLATION=full python start_dev.py --json`（Popen+poll） |
| 结果 | `status=ready`，**elapsed 56.04s** ≤240s |
| 端口 | vite 5403 / cdp 9563 / api 23563(+23564) / kernel 23566 / bridge 9000 / hsg 9009 |
| 健康 | kernel 23566 `/healthz`=200；bridge 9000 `kernelChannel=up` `kernelBaseUrl=23566` `default_model=deepseek:deepseek-flash`；governance.eventsPath=`instances/dev-230/submission_events.jsonl`；anchorD2 wired |
| 判定 | **PASS**（boot ready） |

## §3 UI 四项（四值）

| # | 项 | 结果 | 证据 |
|---|---|---|---|
| ① | UI 能显示/查询检查点或治理状态 | **PASS（治理面）/ UNDECIDABLE（检查点面板）** | 页面加载 title=`Eureka Agent` url=`http://127.0.0.1:5403/`；`[data-madoka-switch]=1`（治理开关可见）；但因无成功回合（见 §3-②根因）首页无会话→消息 menubar 的检查点面板不可达。`has_checkpoint_word=false` |
| ② | 回合起点固定点真实产生（`decision_rule=turn_start`） | **PASS** | producer `turn_starts[0]`：`kind=turn_start` `decision_rule=turn_start` `turn_start_index=1` `pre_exec=true` `role=user` `durable_seq=1`；`turn_start_count=1`；`terminal_seen=[ses_uyn…]`。模型无关，**先于模型调用产生**（pre_exec） |
| ③ | 回滚可执行且前端一致 | **UNDECIDABLE（后端 BLOCKED）** | `POST /api/session/{sid}/undo`（turn scope）→ **HTTP 503 `madoka_inactive`**（chatbox，URSL undo 不可达）；且本轮无成功写回合（无 reverse-delta 可撤）。非产品红，属环境态阻塞 |
| ④ | 无错误弹窗/崩溃 | **PASS** | 页面 DOM `dialogs=0` `alerts=0`；截图 `gui_agents.png`(43125B) 正常；app 持续在线（CDP page target 可达） |

**关键发现（写工具回合）**：真实回合 `terminal` 于 prompt 后约 2s 到达，但 `cause=model_network_error`（`error_code=model_network_error`，`http_status=null`，`latency_ms≈2027ms`），**2/2 复现**。故 assistant/tool 帧缺失、`sandbox/w88b/probe.txt` 未写。terminal **如实记错**（非假闭合）。→ 写工具回合 **BLOCKED(model_network_error)**，非 W88 产品缺陷。

## §4 TUI/终端面

| 项 | 证据 | 判定 |
|---|---|---|
| `arm=F1-v2` / `arch=b4` 打点 | `test_reports/start_dev_dev-230.log` 12:40:47：`CUI producer 启动 pid=7280 arm=F1-v2 arch=b4 baseline=['sandbox'] bridge=9000` | **PASS** |
| producer 侧 arm/version | `producer_report.json.f1_arm_state`：arm=`F1-v2` f1_arch=`b4` f1_v2=`true` version=`f1-policy-v2/2.0.0+b4-q` | **PASS** |
| baseline 覆盖 | `baseline=['sandbox']`（写 sandbox 本应被 checkpoint 捕获；本轮因模型错误无写） | 观察项 |

## §5 取证（复算入口）

证据根 `test_reports/f38/f38b_w88b_gui/20261202T123645Z/`：
- `progress.json`（每步 elapsed 追加，§8 数据源）
- `boot.py` / `boot.out.log` / `boot.err.log` / `boot_result.json`
- `harness_fixed.py` / `harness_result.json` / `producer_report.json` / `raw_events.jsonl` / `session_id.txt`
- `retry_once.py` / `retry_result.json` / `raw_retry.jsonl`（模型网络错误 2/2）
- `raw_cdp.py` / `cdp_page.json` / `gui_agents.png`（页面级 CDP websocket DOM 快照）
- `cdp_probe.py` / `cdp_result.json`（undo 503 原文）
- `stop.py` / `stop.out.log` / `stop_result.json`
- `inspect_provider.py`（模型表）、`inspect_msgs.py`

复算要点：
- 回合起点：`python -c "import json;d=json.load(open('producer_report.json'));print(d['producer']['turn_starts'])"`
- 模型错误：`python -c "import json;[print(json.loads(l)['data'].get('cause')) for l in open('raw_retry.jsonl') if '\"session.terminal\"' in l]"`

## §6 清理

| 项 | 结果 |
|---|---|
| `start_dev.py --stop`（offset 230, full） | `status=stopped` rc0 `ports_released=true`；killed child 5768 / dev 11664 / hsg 13612；`guard_stops` kernel+bridge 均 rc0 |
| 本实例 7 端口 | 5403/9563/23563/23564/23566/9000/9009 **全 FREE** |
| 共享面 23336/8770/8779 | 全程 DOWN 未触碰（未重启） |
| avail | 收尾 ≈15184MB |

## §7 边界（诚实残差）

1. **写工具真实回合 = BLOCKED(model_network_error)**：provider 配置存在但模型调用 2/2 网络错误（http_status=null ~2s），非本支线可修，非 W88 产品红。在不重启共享面/不改 provider 前提下无法产出含写工具的成功回合并据此验回滚。
2. **回滚前端一致未验**：undo 前置要求 madoka/eureka 生效（本轮 `madoka_enabled=false`→503）；即使激活，本轮也无 captured changes。故 ③ 只得到「诚实 blocked」路径，前端 receipt/blocked 锚点（`data-eureka-undo-receipt`/`data-eureka-undo-blocked-reason`）未触发。→ UNDECIDABLE。
3. **孤儿进程（非本实例 PID，不处置）**：`pid 14036 python fake_writer_server.py` 属**上轮 W88 证据目录** `f38b_w88_gui/20261202T034843Z`（上轮 release 声称无孤儿，实为遗漏）。按「不杀非自身 PID」本轮未清理，登记供主线处置。其余 node/python（aep.shard_worker / npx MCP）为 opencode 工具进程，非本实例。
4. **playwright 浏览器级 `connect_over_cdp` 挂起**（ws 已连但握手超时），改用**页面级 raw CDP websocket** 成功取 DOM；属器械差异，非产品问题。

## §8 反死锁执行记录（每步 elapsed，全部 Popen+poll，无 run/wait/communicate 超时阻塞）

| 步 | 结果 | elapsed(s) | 说明 |
|---|---|---|---|
| boot_spawn/poll | ready | 0→56.04 | 硬时限 240s，未触；Popen+poll 2s 轮询，每轮落盘 |
| create_session | ok | 0.12 | bridge POST，模型=`Cherry-deepseek/deepseek-flash` |
| producer_spawn | pid 9608 | 0.12 | CREATE_NO_WINDOW + stdin=DEVNULL + stdout/stderr→file |
| prompt | sent | 1.16 | 真实写工具提示（nonce W88B_GUI_124157） |
| wait(turn) | timeout | 81.8 | 有界 80s（未检 terminal；改进点见下）；非死锁 |
| turn_observed | timeout | 81.8 | file=false assistant=false（模型网络错误） |
| harness total | exit | 96.31 | 无悬挂 |
| retry_once | terminal=model_network_error | 36.14 | 有界 32s，检 raw terminal；2/2 复现 |
| cdp_probe(playwright) | fail | ~15 | connect_over_cdp 超时（器械），bounded |
| cdp_probe2(playwright 40s) | fail | ~40 | 同上 bounded |
| raw_cdp(page ws) | DOM+png | <5 | 成功；console GBK 打印崩但 JSON 已落盘 |
| stop | stopped | 11.0 | Popen+poll 60s 墙，实际 11s |

**改进点（诚实）**：首次 harness 未在 raw 中检测 `session.terminal`，白等满 80s（有界，非死锁）；retry 已改为检 terminal 早停（32s 内）。末轮未出现无界等待 / 未出现 kill 超时。

---

**结论摘要**：boot PASS；TUI(arm=F1-v2/arch=b4) PASS；**回合起点固定点 `decision_rule=turn_start` 真实产生 PASS**；UI 无崩溃 PASS；治理开关可见 PASS；**写工具成功回合 BLOCKED(model_network_error 2/2)**；**回滚 UNDECIDABLE(503 madoka_inactive + 无 captured changes)**。清理干净，共享核/桥未触碰。**不宣称闭合**。
