# F20 终波机械活测（MDLT）干净复跑报告

- 执行时间窗：2026-10-06 22:26 ~ 23:03（UTC+8）
- 工作目录：`D:\eureka_agent\test_reports\f20_live\wave`
- 命令：逐案 `python -X utf8 wX_xxx.py`（每案单独一条命令、串行、CDP 单点锁协议）
- 纪律：调用 `popper-sword-coding`（观测优先 / 红先证 / 三值纪律）；I7 器械自检不成立或 I8 红先证不过 ⇒ 只判「当前不可判定」；未修改任何探针判据语义；零进程操作（未 kill/重启任何进程）。

## 一、逐案总表

| 案号 | 判定 | 关键数字 | 证据路径 | 异常 |
|---|---|---|---|---|
| w6 轮1 | 不可判定 | I7 不成立（paint_entries_n=0）；点击未执行（found:false）；G1=F G2=T G3=F G4=F | `w6_console_run1_2226.log`（JSON 已被轮2 覆盖） | 环境级场景自崩：页面 22:27:02.377 整页重载 → SSE 断连 → 回合 abort（早于机器点击 0.2~1s） |
| w6 轮2（正式） | 不可判定（I8 不过） | G1=F G2=T G3=T G4=F；I7 全立（DOM 3/3、frames=850、paint=6、bridge 一致）；点击 found:true；收敛未达（stall=1 持续 ≥6.33s） | `w6_p1p2.json`（= `w6_p1p2_rerun_2233.json`）、`w6_console_run2.log` | G4 形式 false 根因 = 探针接线缺陷（osV 误用注入前缓冲）；详见 §二 |
| w1 | 绿 | c1/c2/c3=T；db_hits=3/3；cascade tree 覆盖全 3 子 id；I8×3 有效；58.8s | `w1_l1_cascade.json`、`w1_console.log` | 前跑症状「c2=2/3」本轮未复现（恢复 3/3） |
| w2 | 绿 | c1 ok:false / c2 桥零 POST / c3 no-mapping 落盘；I8×3 有效；~19s | `w2_l2_failclose.json`、`w2_console.log` | 无 |
| w3 | L-4=绿；L-3b 红/不可判定 | L-4 c1~c4=T；L-3b b1=T b2=F b3=F；lifecycle running→failed/human_aborted；bridge_posts=4；45.1s | `w3_l4_taskstop.json`、`w3_console.log` | L-3b：短子会话确已自然完成（marker 在末行）而 lifecycle 查询仍 running（未沉降 succeeded） |
| w4 | L-3=绿；L-3b 不可判定 | L-3 c1~c4=T（含 ledger execution_failed「人类中止（用户点击停止）」）；L-3b：360s 内未见自然终态；395.5s | `w4_l3_govstop.json`、`w4_console.log` | L-3b 自然沉降等待超窗 |
| w4b | 不可判定 | settled=ledger_execution_failed；lifecycle=running；未到 b1/b2/b3 段 | `w4b_l3b_redo.json`、`w4b_console.log` | 启动延迟 ~585s（F19 并发锁占用）；GN-004 自然完成形态未达（与模型周配额阻断口径一致） |
| w4c | 不可判定 | 硬编码 child `ses_eefd07ea8ffezPKybwZ1RboWyd` 重启后 state=**idle**（非终态）→ 短路形态未构成 | `w4c_terminal_shortcircuit.json`、`w4c_console.log` | 核重启后旧子会话终态丢失（failed → idle）观测 |
| w5 | 绿 | c1 映射==核 sid / c2 persist 日志 / c3 ≤5s 落位；I8×2 有效；51.1s | `w5_l5_abortpersist.json`、`w5_console.log` | 无 |

## 二、w6 专节（主线程点名：G1~G4 逐项值与崩溃点）

### 2.1 轮1（22:26，环境级场景自崩——点击从未发生）

- `pause_click` 结果：**found:false**（`click_rect_of` 语义：finder 未命中 ⇒ **未执行任何点击**）。
- 关键链（三方证据）：
  - `performance.timeOrigin = 1791296822377.8` = **22:27:02.377**（当前文档生存期起点 ⇒ 该时刻发生整页重载；已用只读 CDP 复核，至今未再重载）。
  - Cherry 主日志 22:27:02：`Streaming client disconnected` → `Eureka invocation aborted by client` → `F20 R1-F1 cancelled-turn mapping persisted (rowRegistered:false)`。
  - 核侧：三子会话 bash `"Tool execution aborted"`（interrupted）22:27:03.1~3.4；主会话 msg 级 `MessageAbortedError`；fg task `Task cancelled`。
- 后果：DOM 零点（重载后场景消失，非「收敛」）；paint_entries_n=0 → I7 不成立；判定 = 当前不可判定。
- 归因口径：**abort 早于机器点击，非本探针点击所致**（无 click 调用）。重载触发源未定（候选：并发自动化/外部导航/HMR），登记待主线程裁决。

### 2.2 轮2（22:33，正式证据：未崩、I7 全立、点击真实执行）

- 点击：`found:true`（506.3, 565.5）；收敛窗样本 0.49~6.33s 全程 `stall_n=1`（组头「3 运行中」→ 5.3s 后组刷新为「0 运行中」仍计 1；终态 `runningTexts=2`）→ **P1 收敛未达**（正式口径：P1-convergence-2s 的 I8 红先证不过 ⇒ 不可判定；观测事实 = 滞留未收敛）。
- 上屏证明（F16-E3-1 v1）：convA **ok**（latency 329.4ms）、convB **ok**（39.2ms）；subview 判据返回 indeterminate —— 根因 = **探针接线缺陷**：osV 使用注入 subv marker 之前取的 `obs_main` 元素缓冲评估，而 subv 的 paint 条目实际已捕获（`sub_element_entries`: text-paint / id=f20w61297218subv / renderTime=441448）。**未修改探针（按纪律），如实登记。**
- M(C)：核端全 idle=T；lifecycle 全 failed/human_aborted=T；级联 outcomes 3× failed/human_aborted=T（**G3 本轮达成**）。
- 子视图：entered=T；`[data-subagent-terminal]=`aborted 徽章「已中止」在场（readonlyBadges=1）。
- 四要件：**G1=F（未收敛）G2=T G3=T G4=F（上屏证明被接线缺陷阻断；产品侧证据齐）**；CP-F20-3 未达。
- I8：P1-onscreen-frame 有效、P2-dual-face 有效；P1-convergence-2s 无效（红侧无法构造 ⇒ 正式不可判定）。

### 2.3 历史轮对照（症状澄清）

- 16:52 salvage（曾「绿」）：收敛 0.585s、paint=2、**G1/G2/G3=T、G4=F（委派 DOM 未物化）**——即该轮亦未达 CP。
- 20:55 轮（曾「未收敛且中途崩」）：REC 最后落盘止于收敛段（`w6_p1p2_2055_crash_preserve.json`，26 样本全 stall=1，无 p2_subview/m_of_c）；主日志 20:56:02 同签名 `Streaming client disconnected → aborted by client`（点击 found:true、与断连同秒）；**中途终止点 = 收敛段之后（markers/tracing/subview 阶段），无 traceback 存档**。

## 三、L-3b 专节（主线程点名：b2/b3 值）

- w3（task 子会话 succeeded 竞态）：**b2_succeeded_settled=F、b3_terminal_shortcircuit_zero_post=F**（b1=T）。实证前提：短子会话已自然完成（末行 marker `F20W4S-62BBTB`）且 scenario `short_done=T`，但 L-3b 查询时 `lifecycle_before.state=running` → interrupt 按非终态处理（bridge_posts=4）→ `lifecycle_after=failed/human_aborted`。**与 15:xx 前跑同症状复现。**
- w4（治理子会话 360s 自然沉降窗）：未见自然终态（`natural_settled=null`）⇒ 不可判定。
- w4b（真实文件 target 重做）：`settled=ledger_execution_failed`（非 succeeded）⇒ 不可判定；与 `w4c` 注释登记的「GN-004 模型 kimi-k3 周配额耗尽 ⇒ succeeded 变体构造不可达（环境资源条件，非产品缺陷）」口径一致。
- w4c（已终态短路）：预置 child 在核重启后由 failed 变 **idle** ⇒ 形态未构成，不可判定。

## 四、脚本崩溃或超时的原始症状

**本轮 8 个案例全部 `EXIT=0`，无超时、无 stderr traceback（stderr 已并入各 `wX_console.log`，扫描 `Traceback|Exception|Error` 零命中）。** 以下为需要登记的三处原始症状：

1) w6 轮1（场景自崩）console 尾部原文：

```
[22:27:01] (+  32.8s) ready: children=3 busy>=2 deleg=3/3
[22:27:03] (+  34.7s) tracing started
[22:27:03] (+  34.7s) pause clicked t_click=1401
[22:27:03] (+  34.9s) convergence: True t=0.046
{"verdict": "当前不可判定：I7 前置不成立（{... \"paint_entries_n\": 0, ...}）", "verdicts": {"G1_P1_visible_convergence": false, "G2_kernel_all_idle": true, "G3_all_human_aborted": false, "G4_P2_dual_face_consistent": false}}
```

（注：该轮 `convergence: True t=0.046` 系重载后 DOM 空场的假收敛；正式落盘判定 = 不可判定。）

2) w4b（F19 并发锁占用导致的启动延迟）console 尾部原文：

```
[22:52:48] (+ 360.2s) [lock] held by f19-e9-nest2-closure (age 383s), retry in 15.0s
...（每 15s 重试，共 ~585s）
[22:56:34] (+ 585.3s) [lock] acquired by f20_wave_w4b_l3b (expected 1200s)
```

3) 20:55 历史轮（本轮无法复跑还原 console）：REC 快照 `w6_p1p2_2055_crash_preserve.json` 最后条目 = 收敛样本 `dt 6.28 / stall_n 1 / blocks 4`；主日志 20:56:02 `Streaming client disconnected` + `Eureka invocation aborted by client`；中断点位于收敛段之后。原始 traceback 不可得。

## 五、环境与并发异常观测（供主线程裁决）

1. **并发运行**：22:46~22:56 存在他方测试运行 `f19-e9-nest2-closure` 持 CDP 锁（w4b 按协议等待 ~585s）；23:00:39 起 `f19-e9-nest2-panel-closure` 再次持锁。此前 w6 轮1（22:26）自崩与 w4b 间的窗口亦可能与并发活动相关（未定）。
2. **核进程重启**：4096 owner 由 `16072` → `13204`（22:46~22:57 之间，非本执行者操作）。旧子会话终态因重启丢失（w4c 实证 failed→idle）。
3. **页面整页重载**：w6 轮1 于 22:27:02.377 发生一次整页重载（timeOrigin 实证），直接导致该轮场景自崩；触发源未定。

## 六、需要主线程裁决的事项

1. **w6-G4 探针接线缺陷**（`w6_p1p2.py` osV 误用注入前 element 缓冲）——是否授权修复后重跑（G4 当前形式恒不可达）。
2. **P1「滞留收敛」判据与委派组头文字的口径冲突**——组头「N 运行中」（含「0 运行中」）是否应计入滞留文本，属判据语义问题；本轮实测「0 运行中」仍令 stall≥1。
3. **环境并发治理**——F19 与 F20 共用 dev/CDP 观测面，锁协议下仍存在页面重载/核重启等外部状态扰动；建议主线程统一排程后再做终波人类活测。

---

## 七、修正后 w6 复跑（主线程修复批）

### 7.1 修复核对（只读，与主线程描述一致）

- **G4 接线修正**：`w6_p1p2.py:441-444` 构建 `elem_entries_all`（= obs_main element ∪ `sub_element_entries`，去重），`:457` `marker_on_screen` 改用合并缓冲 ⇒ osV 不再恒 indeterminate。
- **P1 v3**：`STALL_JS:52-63` 新增 `stallRunningStale`（正则 `[1-9][0-9]*\s*运行中`，N>0）/ `runningZeroTexts`（「0 运行中」仅观察）；`:255-303` 观察窗 15s + strict/spec 双口径 + `t_running_zero`；`:519-543` I8 改合成两跑；`:563-574` verdict 区分「红（有区分力、正向未达）」与「不可判定（无区分力）」；`g1:490` 用 strict 终态值。

### 7.2 本轮两次执行（Run A 崩溃 / Run B 正式）

- **Run A（23:10:41 启动，EXIT=1）**：收敛/子视图/M(C) 段均走完，止于收割步 `w6_p1p2.py:411` `TimeoutError: wait_event timeout after 60s`（`Tracing.tracingComplete` 60s 未达）——**页无重载**（timeOrigin=23:00:48.873 先于本轮启动）；级联已真实落账（23:12:04 human_aborted）。崩溃前保底数据（部分）：点击 found:true；spec 收敛 `t_conv_spec=0.851`；strict 未收敛（截至 dt 15.733 仍 `stallRunningStale=1`、`t_running_zero=None`、group_running 全程「3」）。原始 traceback → `w6_console_fixed.log`。
- **Run B（23:15:17 启动，EXIT=0，elapsed 101.2s）**：完整跑通（tracingComplete 28.1s / 672472 事件 / loss=False）。**本报告字段均出自 Run B**；JSON 副本 = `w6_p1p2_fixed_2315.json`（SHA256 `805C55523D8B493701CC07A8A121A058E140B13C7679F2610D6D581A1CA74C7A`）。

### 7.3 Run B 点名字段原文值

| 字段 | 原文值 |
|---|---|
| `verdict` | `红：判据有区分力且正向断言未达——P1-convergence-2s=滞留未收敛（strict）：[{'dt': 11.908, 'stall_n': 1, 'stall_spec': 0, 'stallStop': 0, 'stallDeleg': 0, 'stallRunningStale': 1, 'runningZeroTexts': 0, ...` |
| `verdicts`（G1~G4） | `G1=false, G2=true, G3=true, G4=true`（**G4 修复生效**） |
| `p1_detail.converged` / `t_conv_s` | `true` / `12.329`（strict 收敛迟到，超 2s 闸门） |
| `p1_detail.converged_spec` / `t_conv_spec` | `true` / `0.741` |
| `p1_detail.t_running_zero` | `12.329` |
| `p1_detail.stall_final` | `{"stallStop":0,"stallDeleg":0,"stallRunningStale":0,"runningZeroTexts":1,"runningTexts":1,"group":{"total":"3","running":"0","done":"0","failed":"3","text":"委派 (3 · 0 运行中)3 个委派失败…"},"delegatedItems":3,"blocks":3}`；`stall_final_spec=0` |
| `on_screen` | convA `ok`（t_paint=929360 / latency 475.1ms）· convB `ok`（t_paint=930224 / latency 387.1ms）· **subview `ok`**（t_paint=935080 / latency 33.3ms）；bridge offsets `[7425686.339, 7425686.426, 7425686.413]` 一致 |
| `i7.overall` | `true`（dom 3/3 + subview_badges=1；frames=749；paint_entries_n=5；进程类 PASS） |
| `i8` 三项 | P1-convergence-2s：red=**PASS** / green=**FAIL** / criterion_valid=**False**（red 侧合成收敛序列判别成立 ⇒ 有区分力；正向未达）；P1-onscreen-frame：red=PASS / green=PASS / valid=**True**；P2-dual-face：red=PASS / green=PASS / valid=**True** |
| `present_meta.count` | `749`（fps 28.5；trace_events 672472；source Display::DrawAndSwap） |

### 7.4 运行计数滞留时间线（「3 运行中」长期滞留核实）

- Run B：`0.741s` 起组头「3 运行中」；`~10.1s` 前持续为 3；`10.7s→2`、`11.1~11.9s→1`、**`12.329s→0`**（同刻 `t_running_zero=12.329`、`runningZeroTexts=1`、failed=3）；即**运行计数归零滞后点击 ≈12.3s**。
- Run A 部分数据：≥15.7s 窗内「3 运行中」未归零（`t_running_zero=None`）。
- 对照 22:33 轮：归零约 5.3s。⇒ 归零时刻不稳（5.3s / 12.3s / >15.7s），「N 运行中」滞留为真实观测量，非重载伪影（本轮无重载）。

### 7.5 结论（一句话）

- **P1' strict 口径 = 红**（2s 闸门未达；滞后 12.329s）；**spec 字面口径 = 绿**（0.741s ≤ 2s）。
- **P2' = 绿**（G4 首次成立：入子视图 + 终态徽章「已中止」+ 子视图上屏 ok + 核端全 idle）。
- **CP-F20-3 = 未达**（四要件 3/4：G2/G3/G4 绿，G1 红阻断）。

### 7.6 环境扰动登记（本轮）

1. Run A 收割步 `tracingComplete` 60s 超时（基建级偶发；Run B 复跑正常 28.1s/loss=False）——与 20:55 历史轮「收敛段之后中途终止」疑同源（假设，未证）。
2. **正常停止流确认**：`Streaming client disconnected → Eureka invocation aborted by client` 在每次机器点击时刻均出现（w1 22:36:39 / w5 23:02:49 / w6 22:34:08 / Run A 23:12:04）⇒ 属停止按钮正常链；22:26 轮1 的异常在于该签名**无点击先发**（整页重载所致）。
3. Run A/B 期间均无页面重载（timeOrigin=23:00:48.873 恒定）；核心端口 owner run 内无变化。
