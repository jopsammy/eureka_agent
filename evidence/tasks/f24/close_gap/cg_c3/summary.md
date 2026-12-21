# CG-C3 故障批 summary —— L5-c（SI 私有栈杀核/杀桥→恢复）+ dev-11 恢复

> 执行：2026-10-19 02:41 ~ 03:06（f24 包圆攻坚批 CG-C3，执行者子代理）
> 任务书范围：L5-c 私面故障注入（SI 私有栈）+ 安全恢复 dev-11；未执行腿显式登记
> 证据根：`test_reports/f24/close_gap/cg_c3/**`

## 零、结论速览

| 项 | 结果 | 类 |
|---|---|---|
| F-KILL-KERNEL（杀 SI 核 24096→降级断言→复起） | **PASS**（红先证 3 RED-OK + 3 GREEN-OK；器械自检 OK） | a（执行完成） |
| F-KILL-BRIDGE（杀 SI 桥 28770→守护自愈） | **PASS**（红先证 2 RED-OK + 2 GREEN-OK；器械自检 OK；**1.5s 自愈**） | a（执行完成） |
| 停 dev-11（受控） | PASS（三端口释放；root 13788 终止） | a（执行完成） |
| 起 SI / 停 SI | PASS（12.1s 就绪；5 口释放零残留） | a（执行完成） |
| dev-11 恢复 | **PASS**（5184=28928 / 9344+23344=22856；root 35620；63.1s） | a（执行完成） |
| 共享面核对（与步骤 0 一致） | **不一致**（见 §四）：核 10568→**4400**（死→重建）；桥 17344→**27948**（死→他家守护重建） | 事故（已登记+已恢复） |
| ⚠️ 重大发现 | **停 dev-11 连带共享核/桥为架构必然**（/T 与逐杀两路径均如此）——任务书「共享面不变」假设不成立，→ `00_incident_sharedface_cascade.md` | 登记/上报 |

## 一、PID 时间线（本批全链）

| 时刻 | 对象 | 事件 | 证据 |
|---|---|---|---|
| 02:41:10 | 共享核 4096=**10568**；共享桥 8770=**17344**；dev-11 root=13788（vite 5184=23216 / cdp+api=22840） | 步骤 0 采集 | `00_ports.txt` `00_tree.txt` |
| 02:50:20 | 杀 dev-11 electron 22840 → **树级联**（vite/npm/cmd 链退出；start_dev 清理 own 桥；核随 electron 联动） | 步骤 1 | `01_kill_dev11.json` |
| ~02:50:22 | 核 10568 死 / 桥 17344 死（两路径均发生：electron 联动 + start_dev 清理） | 事故 | 同上 |
| 02:50:47-48 | **桥 respawn 27948**（f31[dev-33] start_dev 32444 守护 watch，28s） | 共享桥自愈 | dev-33 guardian events |
| 02:57:35 | SI spawn（root **6292**，detached + EUREKA_SELF_ITERATION=1） | 步骤 2 | `02_si_start.json` `si_launcher.log` |
| 02:57:47 | SI 就绪 12.1s：vite 25173=2292 / cdp 29333+api 43333=33688 / 桥 28770=26100 | 步骤 2 | 同上 |
| 02:58:12 | SI 核就绪 **23924**（CDP ensureReady，restarted:true；health 200） | 步骤 3 | `03_si_kernel.json` |
| 02:59:22 | 杀 SI 核 23924 → API refuse（`[WinError 10061] 由于目标计算机积极拒绝`）+ 桥 channel down（8.2s） | F-KILL-KERNEL | `04_kill_kernel.json` |
| 02:59:35 | SI 核复起 **20064**（ensureReady）health 200 | F-KILL-KERNEL PASS | 同上 |
| 03:00:16 | 杀 SI 桥 26100（guardian 即时记录 dead） | F-KILL-BRIDGE | `05_kill_bridge.json` |
| 03:00:18 | 桥 respawn **21184**（own 守护，**1.5s**）respawn_ok | F-KILL-BRIDGE PASS | SI guardian events |
| 03:01:45 | SI 栈恢复全绿复查：核 20064 / 桥 21184 channel=**up** | 复查 | 本次会话快照 |
| 03:02:12 | 停 SI（root 6292 `/T`）→ 5 口 1.0s 全释放、零残留 | 步骤 5 | `06_si_stop.json` |
| 03:02:49-03:03:52 | 恢复 dev-11（root **35620**；vite 5184=**28928**；electron 9344+23344=**22856**；63.1s） | 步骤 6 | `07_dev11_restore.json` |
| 03:04:17-21 | 共享核重建 **4400**（dev-11 CDP 9344 ensureReady → KernelManager 拉起；health 200） | 核恢复 | `08_kernel_recover.json` + dev 日志 |
| 03:05:52 | 终态核对：核 4096=4400(health 200) / 桥 8770=27948(channel=**up**) / dev-11 三口 / f31 三口(未受扰) | 步骤 6/7 | `09_final_state.json` |

## 二、逐腿证据（红先证两跑制 + 器械自检）

### F-KILL-KERNEL（a 类 · PASS）

| 判据 | RED（反事实，期望 AssertionError） | GREEN（正向） |
|---|---|---|
| owner_changed | RED-OK：杀前 `owner==23924`，断言 `owner!=旧` 抛 AssertionError | GREEN-OK：`23924 → 20064` |
| api_fail | RED-OK：杀前 `code=200, channel=up` | GREEN-OK：kill 后 API 失败原文 `ERR URLError: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>`；桥 channel `up→down`（t=8.2s） |
| health200_recover | RED-OK：复起前 `code=None` | GREEN-OK：复起后 `200 {"healthy":true}` |

- 器械自检：kill_action_happened=true（23924 消失）；observation=healthz×3 + api 探测（发生性成立，RED 已证非恒真）→ verdict OK
- 附加证据（SI 桥 stderr_tail 捕获）：核死瞬间桥侧 `SSE ReadError → kernel_error 1/3→3/3 → GET /api/session/status 502`；复起后 `GET /event 200`（桥对核死的反应链完整、502 三态语义正确）。

### F-KILL-BRIDGE（a 类 · PASS）

| 判据 | RED | GREEN |
|---|---|---|
| owner_changed | RED-OK：杀前 `owner==26100` | GREEN-OK：`26100 → 21184` |
| startedAt_changed | RED-OK：`startedAt=1792349858105` 未变 | GREEN-OK：新 `startedAt=1792350017958` |
| healthz_responsive | — | GREEN-OK：新桥 healthz 应答（pid=21184） |

- 器械自检：kill_action_happened=true（26100 消失）；observation=healthz_after 非空 → verdict OK
- 守护证据（`.eureka-self-iteration/self-iteration-20000/bridge_guardian_events.log`）：
  `03:00:16.652 dead → 03:00:16.657 sidecar_stale_cleared → 03:00:17.665 respawn(21184, backoff 1000ms) → 03:00:18.173 respawn_ok → 03:00:18.175 sidecar_ok`（**死→活 ≈1.5s**）。
- 对照发现：SI own 模式守护（事件驱动）**1.5s** vs attach 模式守护（probe×3）28s——两种守护时延形态实证。

## 三、资源记录（全程未触线）

| 时点 | avail | 关键 RSS |
|---|---|---|
| 步骤 0（02:50） | 8617MB | root 6.9 / 核 10568=531.2 / 桥 17344=38.9 |
| SI 起前（02:57） | 10026MB | — |
| SI 起后（02:57:47） | 8002MB | root 6292=28.3 |
| dev-11 恢复后（03:03:52） | 7878MB | — |
| 终态（03:05:52） | **8088MB** | 核 4400=332.6 / 桥 27948=59.5 / vite 28928=625.3 / electron 22856=403.6（全 <1GB） |

- spawn 门前置（≥6144MB）：满足（10026）；运行期最低 7878MB ≥6144 未触线；单进程 RSS 最大 625.3MB <1GB。
- 单 stage 时限（≤5min）：kill-dev11 3.2s / start-si 12.1s / ensure-kernel 4.4s / kill-kernel 14.9s / kill-bridge 2.8s / stop-si 2.3s / restore-dev11 63.1s——全部 ≪5min。
- 全部等待循环有界（deadline+迭代上限）；装置无窗（短命令 CREATE_NO_WINDOW；SI spawn DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP）；无按名清场；taskkill 仅限 dev-11/SI 自起树 PID（逐杀清单经血缘校验）。

## 四、共享面偏离与恢复（事故登记摘要 → 全文见 `00_incident_sharedface_cascade.md`）

- **事实**：杀 dev-11 electron 后，整树 1.5s 内级联退出；共享核（electron 子进程）联动死亡、共享桥（start_dev 子进程）被 dev 退出清理逻辑终止。**/T 整树与逐杀两路径均不可避**——任务书「共享核/桥绝对不动」假设与架构事实冲突（盲点发现，已登记）。
- **桥**：02:50:47 由 f31（dev-33）start_dev 32444 守护自动 respawn（27948，watch 模式，28s）——**他家机制已自愈**，本批只读记录。
- **核**：03:04:21 经 dev-11 CDP ensureReady 直调（KernelManager 实拉）恢复为 4400（health 200）——作为「恢复 dev-11」的标准步骤执行（STARTUP 口径：核由 GUI/ensureReady 拉起）。
- **与步骤 0 核对**：`kernel_match=false`（10568→4400）；`bridge_match=false`（17344→27948）——**如实登记**（本批全程无隐藏动作；两个新 PID 的生灭过程均有第三方日志互证）。
- **他路影响**：f31（dev-33）栈全程存活（5206/9366/23366 未受扰）；其核侧操作在**核死窗 02:50:20→03:04:21（≈14min）内不可用**（f31 自身未先行 ensureReady；实际由本批 dev-11 恢复一并恢复；其会话数据面（DB/桥账本）无损坏）。
- **数据面**：无损坏证据（核 DB 落盘/桥无状态/账本 append-only）。

## 五、未执行项登记（第二手段 + 前置）

> 本批 CG-C3 实际执行 = L5-c（F10/F11 的 SI 化：杀核/杀桥两腿）。以下为 CG-C3 台账内未执行腿（均非不可测，第二手段明确）：

| 未执行项 | 类 | 第二手段 | 执行前置 |
|---|---|---|---|
| B04-F01..F05（f20 wave 停止语义族：w1_l1_cascade / w2_l2_failclose / w4_l3_govstop / w4b / w3_l4_taskstop / w4c / w5_l5_abortpersist） | a | 复用 `test_reports/f20_live/wave/w*.py` 探针（runbook `channelB/fault/runbook.md` 表列） | dev 栈在场（dev-11 已恢复；或 SI 窗口）——不涉杀共享面，**下一批可直接在 dev-11 跑** |
| B04-F08（自管桥 8775 kill 注入） | a-SI | `f17_r3/f17_r3_run_arm.py`（X 臂 kill 自管桥 8775） | 先起自管私有桥 8775（f17 先例）或 SI 私有桥 |
| B04-F15（断链降级） | a | f13 b6 case40（`f13_b6_case40` 族） | dev-11 在场即可 |
| B04-F16（修复复验回归） | a | d4b_regress 族探针 | dev-11 在场即可 |
| B04-F06（SSE 波形专属案）/ B04-F07（IDE 呈现族 case38-49） | a | w8_sse_watch.py / f13_b6 case38-44 + b6c case45-49 | dev-11 在场即可（沿 `channelB/fault/summary.md` 原未执行清单） |
| B05-E07（X-6 桥死态导出） | a-SI | f13 case63（`f13_b7_case63.py`） | SI 私有桥窗口（本批 SI 已释放，留后续 SI 窗口） |

> 上述各项的「未执行」为本批范围裁剪（任务书聚焦 L5-c），**非能力缺失**，均登记第二手段与前置条件。

## 六、CG-C4 未执行登记（任务书步骤 8）

| 项 | 状态 | 第二手段 | 执行前置 |
|---|---|---|---|
| CG-C4 重压/双实例批（B04-F09 双实例 killB、F12 风暴/backlog、B05-E14 深度） | **未执行**（SI 窗口占用本批时段；双实例需 offset 12+ 与压测护栏） | `sb8_l3_e2e/e2e_probe.py killB`（双实例）；`t9h`（洪泛）；`e8nest`（深度）——复用既有资产 | ① 领用 offset 12+（避开 f17 保留段 1~10 与近期已用槽，登记 OFFSET_REGISTRY）；② spawn 门 avail ≥6144MB；③ 单轮 ≤5min；④ 压测护栏（并发 ≤256 / 连接超时必关 / 单进程 RSS<1GB / avail<6GB 断言停手）；⑤ 不与 dev-11 重栈并存（禁 2 套重实例） |

## 七、产物清单（`test_reports/f24/close_gap/cg_c3/`）

| 文件 | 内容 |
|---|---|
| `cg3_fault.py` | 全 stage 执行器（kill-dev11/start-si/ensure-kernel/kill-kernel/kill-bridge/stop-si/restore-dev11；含红先证/器械自检/资源断言/有界等待） |
| `00_ports.txt` / `00_tree.txt` | 步骤 0 前置采集（端口 owner + 血缘树 + 约束声明） |
| `00_incident_sharedface_cascade.md` | 共享面连带事故登记（时间线/机制/偏差评估/处置决定） |
| `01_kill_dev11.json` | 停 dev-11 全记录（逐杀步骤/级联观测/核对 FAIL 明细） |
| `si_launcher.log` | SI 启动全输出（stdout，含端口就绪与核未起提示） |
| `02_si_start.json` / `03_si_kernel.json` | SI 就绪 + 核就绪（ensureReady 原始返回） |
| `04_kill_kernel.json` / `05_kill_bridge.json` | 两腿完整记录（红先证/窗口原始/guardian 事件/kill 输出） |
| `06_si_stop.json` | 停 SI（/T 输出/端口释放） |
| `07_dev11_restore.json` / `f24_offset11_launcher_stdout.log` | dev-11 恢复 + 启动输出 |
| `08_kernel_recover.json` / `09_final_state.json` | 核恢复 + 终态全景核对 |
| `OFFSET_REGISTRY.md`（追加行） | SI `self-iteration-20000` 领用/释放登记 |
