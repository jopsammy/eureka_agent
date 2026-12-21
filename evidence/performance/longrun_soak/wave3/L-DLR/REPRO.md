# L-DLR · REPRO — D-LR-1 assistant 直播多回合不回显（独立复现）

- 断面：2026-12-05；叶：L-DLR（Wave3）；D-LR-1；角色：叶（不宣称全局闭合）
- 授权：`approval_ref=human-20261205-longrun-soak`
- 隔离实例：`EUREKA_ISOLATION=full` + `EUREKA_SPECTRUM_OFFSET=341`，tag=`dev-341`
- 端口（自有，bind 实测空闲）：vite 5514 / cdp 9674 / api 23674 / kernel 23677 / bridge 9111 / hsg 9120；stub provider 26992
- 共享栈（只读）：kernel 23336(37500) / bridge 8770(27576) / HSG 8779(39180)；外部 dev 栈 3004/23732 未触碰
- 器械：`bringup.py`（隔离全栈+stub）、`repro.py`（CDP 驱动 N 回合 + 三路 SSE 抓取 + DB 对账）、`sse_capture.py`、`analyze.py`、`db_truth.py`、`cleanup.py`

## 一、器械自检（实例确由本叶拉起）

- `bringup_meta.json`：`start_dev_state.status=ready`、`kernel.owned=true pid`（本实例）、bridge 9111 pid（standalone，本实例）、HSG 9120 guardian、stub pid；`shared_before==shared_after`（23336/8770/8779 owner 不变）。
- CDP 可连：`/json/version` Chrome/146.0.7680.188（Electron 41.2.1）；页面 target `Eureka Agent` @ `http://127.0.0.1:5514/`。
- 渲染层可交互：`data-madoka-switch` 存在，真实 OS 鼠标点击 chatbox→eureka，`添加会话`/`textarea`/`i.icon-ic_send` 命中。
- 端到端真实链路：UI 输入 → send → EurekaAgentService → bridge 9111 → kernel 23677 → stub 26992 → 内核 DB 持久化 assistant（`rm_message` 实证）。

## 二、RED（修复前，运行中旧代码）— 问题确实存在

`repro.py --run-id RED_20 --turns 20`（offset-341 隔离全栈，stub 固定回复）：

| 指标 | 值 |
|---|---|
| 回合 posted / total | 20 / 20 |
| 直播回显 acked（DOM） | 3 / 20 → **ack_live_ratio = 0.15** |
| conv_errors | 0 |
| 内核 DB assistant（truth_eureka.db） | **20 / 20**（全部已持久化，含 SOAK-ACK） |
| bridge `/api/event` 输出 `session.next.text.delta` | 23（每回合都有） |

**关键：桥已发出文本，但渲染主进程 turn listener 未收到。** 主进程日志 RED 窗口（06:58:10–07:01:30）逐类计数：

```
{"types": {"message.user":18, "session.status":24, "session.idle":6,
           "session.next.step.ended":18},
 "stream_finished": 18, "has_text": false}      <-- 0 个 session.next.text.*
```

对照 bridge `/api/event` 抓取的**帧顺序**（RED，首回合）：

```
message.user
session.status
session.next.step.ended        <-- 终态先
session.next.text.started      <-- 文本后（被 settle 后丢弃）
session.next.text.delta
session.next.text.ended
```

→ `first_step_before_text = true`。

## 三、复现的现象学（与 Wave2b L-R 一致）

- 用户气泡即时出现；assistant 直播不回显（ack_live_ratio 0.077~0.174 区间复现为 0.15）。
- 内核 DB 已含完整 assistant；reload / 历史回填后显示。
- 多回合下桥每回合都产出 `session.next.text.*`（23 帧），但 dividend 被渲染侧丢弃 → 只有个别回合（时序侥幸）回显。

## 四、B7 `lagMs` 判读更正（排除项）

Wave2b 将 `bridge /healthz` 的 `B7 lagMs≈104.5s` 当作「桥→核 relay 滞后≈104s」并据此指向 B7。**本叶实证否定**：

- `b7_worker._lag_ms(state) = now - state.last_tick_ts`，`last_tick_ts` 在 `_run_trip` 设为**最后消费的 tick 的 ts**——即「距上次消费 tick 的空闲时长」，**非 relay 延迟**。
- 实测 `modules/模块0_核适配层/data/b7-dev-340/status.json`：`lagMs=81104, state="idle"`（空闲时天然增长）；共享 `data/b7/status.json`：`lagMs=13905310`（~3.86h）。
- B7 是治理读模型侧车，**不经手 assistant 文本投递**；bridge 抓取显示文本路径正常。二者的相关性不成立。

## 五、结论

- **问题独立复现**：隔离全栈、真实 CDP 驱动、20 回合，ack_live_ratio 0.15，DB 20/20。
- 根因**不在 B7 / 不在渲染 DOM 泄漏**，而在「回合终态先于同回合内容到达」+ 渲染侧 settle 后丢帧（详见 LOCALIZE.md）。
- 复算命令：
  ```powershell
  python test_reports\longrun_soak\wave3\L-DLR\bringup.py
  python test_reports\longrun_soak\wave3\L-DLR\repro.py --run-id RED --turns 20 --turn-timeout 12
  python test_reports\longrun_soak\wave3\L-DLR\db_truth.py
  ```

> 性质声明：本文件为叶内复现证据，非 MDLT 正式证据，不宣称全局闭合。
