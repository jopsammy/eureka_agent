# F20 B6-3 排他终验复跑（G1 终判）摘要 —— 第二轮（修正后重跑）

- 运行标识：`run_ts=20261008_003129`；探针 `w6_p1p2_b63c.py`（**未修改**，与产品代码均零改动）；命令 `python -X utf8 w6_p1p2_b63c.py --rounds 1,2,3`（workdir = `D:\eureka_agent\test_reports\f20_live\wave`）
- 起止：2026-10-08 00:31:29 → 00:39:35（探针自记 `elapsed_s=485.9`；退出码 0，bash 调用未被截断）
- 控制台日志（tee）：`D:\eureka_agent\test_reports\f20_live\b6\b63c_console2_20261008_003128.log`
- **重跑前置修正均已生效**：① `f20_geom_probe` 复验窗口几何 `inner=[1440,852] / outer=[1440,852] / dpr=2`（≥700 达标，SW_MAXIMIZE 保持）；② 探针 `excl-f21-quiet-10min` 注册行（L1024）在案，**I8 = 6 对**（首轮死代码仅 5 对，已修复核实）。
- **结论（先行）：G1 终判 = 红** —— `worst t_conv = 3.804s > 3s`（按 P1' v3 + GN-004 O-2 归属「>3s ⇒ 红」档）；R2 另有未收敛 + 停留下限触发（8.514s > 5s）。四要件：**G1 红 / G2 红 / G3 红 / G4 绿**；MB-1 3/3 达标（best=30.1ms）；MB-5 未达；MB-6 红（R2）。
- **质量声明**：三轮**全部干净有效**（无污染轮；点击全命中；I7 器械自检全绿；观测动作全部发生）——本轮为本项**首次全程有效观测**（首轮因窗口几何点击落空，判不可判定）。

---

## ① 环境快照（运行前 00:29–00:31）

**五口 owner pid（netstat LISTENING）**：

| 端口 | owner pid |
|---|---|
| 4096 (kernel) | 3776 |
| 5173 (vite) | 23296 |
| 8770 (bridge) | 27488 |
| 9333 (cdp) | 23352 |
| 23334 (api) | 23352 |

**`test_reports/runtime_ports.json` 全文**：

```json
{
  "ports": { "api": 23334, "vite": 5173, "cdp": 9333, "kernel": 4096, "bridge": 8770 },
  "instanceTag": "dev-default",
  "pid": 23352,
  "asOf": "2026-10-07T14:35:12.892Z",
  "mode": "dev",
  "appVersion": "1.9.13",
  "spectrumOffset": 0
}
```

- 桥→核：`GET :8770/api/session/status` = **200**（`{"data":[]}`）；SSE `GET :8770/api/event` = **200**；`/healthz` = 200；核 `GET :4096/api/health` = 200 `{"healthy":true}`；核 `/session/status` = `{}`（busy=0）。探针内置 port_check：cdp/kernel/bridge/vite live 全 200。
- CDP 锁：`test_reports/f20_live/cdp_run.lock` 与 `f16_live/cdp_run.lock` 运行前**均不在场**；运行中由探针创建（owner=f20_b63b_exclusive）、结束正常释放（运行后复核均不在场）。
- **F21（b63c 排除口径 = f21 全树 − `r9/console/*` − `r9/fixf/start_dev_restore_stdout.log`）**：运行前最新非被动写入 = `r9/closure/dossier_openitems.md` 00:18:58（静默 ≥720s）；被动捕获 `start_dev_restore_stdout.log` 最后写入 00:30:58；**运行全窗（00:31:29–00:39:35）F21 全树零文件写入**（含被动路径）；运行后 00:42:32 被动日志恢复写入。探针每回合前门 `f21_new=0`。
- F17：运行前最新 = `f17_r4/d/r6/b2/p4/P4_RUNS_STATUS.md` 00:01:54；**运行全窗零文件写入**。
- 窗口几何：`inner=[1440,852]`（≥700 前置达标）；探针 `dev_window=already_visible`。

## ② 探针修订说明与器械自检

- b63c = b63b + `f21_quiet` 被动捕获路径排除（`r9/console/*`、`r9/fixf/start_dev_restore_stdout.log`）；本轮核实两个红先证函数（`_r_excl_f21`/`_g_excl_f21`）已在 **L1024** 注册，`excl-f21-quiet-10min` 对 red=PASS / green=PASS ⇒ **判据有效**（首轮「注册行被吞」问题确认修复）。
- 探针冻结：运行前后哈希未变；未杀进程；未动 F17/F21 实例与文件。
- **I7（器械自检）三轮全绿**：
  - `process`：renderer 5173:[23296]、cdp 9333:[23352]、core 4096:[3776]、bridge 8770:[27488]、bridge_healthz 200、core_health 200；
  - `dev_window=already_visible`（restored=[]）；
  - `injection`：`needle_landed=true`（msg.count=3 / hits=2）；`reload.timeOrigin` unchanged=true（三轮）；
  - DOM：`delegated_items=3`、`blocks_n=3`、`pause_btn=true`（三轮）。

## ③ 逐回合表

| 回合 | 排他窗（轮前门） | 点击坐标（命中） | MB-1 | MB-2 t_conv | 停留下限 | G1 | G2 | G3（lifecycle/cascade） | G4 | MB4 / MB6 | excl_mid |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R1 | **获得**（00:31:43 busy=0 f21=0） | (1205, 815.5) found=true | **69.4ms** | **3.412s**（>3s 红） | 2.373s（≤5 未触发） | **红** | 绿 | true / false† | 绿 | true / true | ok（foreign_busy=[] f21=0） |
| R2 | **获得**（00:33:16 busy=0 f21=0） | (1205, 815.5) found=true | **150.2ms** | **未收敛**（15.4s 窗 35 样本） | **8.514s（>5 触发 ⇒ 红/告警）** | **红** | 红 | false / false | —（仅 R1） | false / 红（27 坏样本） | ok（foreign_busy=[] f21=0） |
| R3 | **获得**（00:37:50 busy=0；此前 00:34:19–00:37:20 busy=2→1 等待 ~3.5min） | (891.5, 565.5) found=true | **30.1ms** | **3.804s**（>3s 红） | 2.093s（≤5 未触发） | **红** | 绿 | true / true | — | true / true | ok（foreign_busy=[] f21=0） |

† R1 轮记录 `cascade=false` 为增量读取时序竞态（`jl` 快照早于 cascade 完成行落盘 <1s）；产品主日志 00:32:43 `F20-E1 cascade stop`（line 6444）显示 4/4 outcomes failed/human_aborted ⇒ 判为**捕获缺漏**（登记，不改探针）。总体 G3=红 由 R2 真实 `state=unknown` 驱动，与 R1 此项无关。

**逐回合补充数字**：

- **C1-3 短路锚计数**：R1 `shortcircuit_n=4 / p1_req_n=3 / p1_done_n=3 / p2_invoked_n=7`；R2 `3/3/3/7`；R3 `3/3/3/7`（三轮 p1 链全达）。
- **click→failed（lifecycle_click_to_failed_s）**：R1 {EYMIg4iV: 3.412, jNPKNrl2: 2.461, qH7AAb1t: 2.461}s；R2 {S1zRiYN7: 4.612, 4La0VnW7: 4.612, **V3l3ybiX: null**}；R3 {0HVbzzgn: 4.129, CNqllfR3: 4.129, sGWsEGyY: 2.451}s。`kernel_cancel_rel_s`：R1 {1.697/1.625/1.535}；R2 {S1zRiYN7: 0.91, 4La0VnW7: 0.909}（**gov 无 cancel 记录**）；R3 {2.503/2.29/0.869}。`click_to_lastdone_s`：2.7 / 5.3 / 3.9s。
- **MB-2 双计数器**：R1 3.412s 达成收敛（running=0, stopping=null, active=0, terminal=3）；R3 3.804s 收敛；R2 全程 `running="0"` 但 `stopping=1 / active=1 / terminal=2`（1 个治理子块未终止）⇒ 未收敛。
- **pred_data（P1~P6）**：P1/P2（gov 子块 Δclick→建块 / 终态）：R1 Δ=23.3s → failed/human_aborted；**R2 Δ=2.7s → writing/null（未终止）**；R3 Δ=32.1s → failed/human_aborted。P3（task2）三轮 post=failed；P4 err_blocks_n=0；P6 `wal_scan`：末位版本序列含 writing/failed/done，**全部 `error_on_disk=false`**（无 error 落盘）。
- **aggregates**：`mb1_best=30.1ms (R3)`；`t_conv_worst=3.804`；`t_conv_all=[3.412, 3.804]`；`stall_worst=8.514`；`c13_best=R1`。

## ④ G1 终判（逐回合 + 汇总；P1' v3 + O-2）

- **探针自动终判（原文）**：`G1=红（worst=3.804s > 3s）；MB-1 3/3 达标（best=30.1ms）；MB-2 t_conv=[3.412, 3.804]（≤2s 达标 0/3、≤3s 0/3）；停留 worst=8.514s（线 5s）；…G2=红；G3=红；G4=绿；MB-5(3轮稳定)=未达；MB-6=红；排他窗=（无污染轮）`
- **逐回合 O-2 归属**：

| 回合 | t_conv | 档位 | G1 |
|---|---|---|---|
| R1 | 3.412s | >3s | **红** |
| R2 | 未收敛（stall 8.514s > 5s） | 停留下限判（d） | **红/告警** |
| R3 | 3.804s | >3s | **红** |

- **汇总：G1 = 红**（无 ≤2s 达标档、无 2~3s 呈报档；最坏 3.804s）。
- 其余要件复核：**G2=红**（R2 `kernel_all_idle=false`）；**G3=红**（R2 lifecycle 含 `unknown`）；**G4=绿**（R1 子视图 `entered=true` + 终态徽章「已中止」`terminal_chip=true`）；MB-4：R1/R3 三面一致=true、R2=false；MB-6：R1/R3 `regress_n=0`、R2 `regress_n=27`。

## ⑤ R2 红轮根因链（产品侧证据，逐条可复算）

R2 = 唯一非绿轮。其治理子会话（探针自建 advisory 提交 `f20b63b-gov-2oo8a9` → GN-004 子会话 `ses_ee8c985e3ffeQhUObpV3l3ybiX`）**在点击时在飞**（创建 00:33:28.6，点击 00:33:31.0，Δ=2.4s）：

1. 停止链已发起：主日志 00:33:30/00:33:31 `P2 stopGovernanceChild invoked`（对 2 个 task 子 + gov 子 + 嵌套孙辈均调用）。
2. **中断失败**：主日志 00:33:30、00:33:31 两次 `F20-E1 session-stream interrupt failed`（`error="fetch failed"`，kernelSessionId=ses_ee8c985e…）⇒ 流中断未生效。
3. **无兜底 cancel**：`kernel_cancel_rel_s` 仅含两个 task 子（0.91s / 0.909s），**gov 子无 cancel 记录**。
4. **子会话未被中止**：治理侧快照 `f20b63b-gov-2oo8a9` 终态 error =「**目标文件不存在：**」（updated 00:37:38.4）——即 GN-004 未被停止（对照 R1/R3 同构提交的 error 均为「人类中止（用户点击停止）」）；核记录持续更新至 00:37:37.9（约点击后 4min6s），其间还在读取本轮探针文件（核日志 00:33:59 touched `b6_3_final_rerun_summary.md` / `b63c_run_brief.md` / `b63c_console2_*.log`）。
5. **UI/观测面后果**：gov 子块 `post_status=writing`（pred_data）、lifecycle `unknown` ⇒ MB-2 未收敛 15.4s、停留下限 **8.514s>5s**、MB-6 **27 坏样本**、M(C) `kernel_all_idle=false`（G2 红）。
6. **残余 busy 阻塞下一回合门**：R3 前门等待 00:34:19（busy=2）→ 00:37:20（busy=1）→ 00:37:50（busy=0）；其中至少一项 = R2 残留 GN-004（核记录止于 00:37:37.9，与 00:37:50 idle 吻合），另一 busy 来源未细分（同核他线活动可能，见 §⑦-3）。
7. **storm 行归因**：R2 `storm_window.invalid_storm_lines=4` 的 4 条 `e35-errsem-invalid` 错误（00:34:07–08，run=5fd680a2）经核日志确认 = **该 GN-004 子会话自身复审活动的产物**（非外来污染）。

对照：R1/R3 的 gov 子会话在点击前已完成核活动（kernel updated 早于点击 8.6s / 4.4s），停止链标记 failed 顺利（2.461s / 2.451s）；R1 亦有 1 条 `session-stream interrupt failed`（fetch failed）但子会话已完成、无实际影响。

## ⑥ I8 证据清单（6 对，逐对 red/green/有效性）

| 判据对 | RED | GREEN | criterion_valid |
|---|---|---|---|
| MB1-anchor-300ms | PASS | PASS | **true** ✓ |
| MB2-dual-counter-3s | PASS（有区分力） | **FAIL（worst=3.804s > C1 观测线）** | false（= 产品红，非观测失效） |
| C13-stop-chain-1.8s | PASS | **FAIL（C1-3 未达：p1 链 2.7s/3s）** | false（同上） |
| stall-lower-bound-5s | PASS | **FAIL（停机下限触发 8.514s > 5s）** | false（同上） |
| excl-kernel-busy-zero | PASS | PASS | **true** ✓ |
| excl-f21-quiet-10min | PASS | PASS | **true** ✓（首轮缺对已修复） |

RED 侧 6/6 全过 ⇒ 全部判据具区分力；三项 green 未达 = 正向未达（产品红），按探针口径注释（L1181-1182）「RED 全过=判据有区分力；此时正向未达=红」——不得读成「观测失效」。

## ⑦ 异常与登记项

1. **R1 轮记录 `G3.cascade=false` = 增量读取时序竞态**：M(C) 用的 `jl` 快照读取时刻距 cascade 完成行落盘 <1s（R1 MB-2 早收敛提前跳出导致）；产品日志 00:32:43 line 6444 实证 4/4 outcomes failed/human_aborted。登记（探针冻结未改）；不影响总判（G3 由 R2 驱动）。
2. **`F20-E1 session-stream interrupt failed`（fetch failed）**：R1×1（无影响）+ R2×2（直接致中间断失败）⇒ 候选产品缺陷信号（中断端点在子会话在飞时 fetch failed 且无兜底），登记待主线判读。
3. **同核并行活动（排他覆盖缺口登记）**：run=50434705 在 R2 观测窗内（00:34:08–11）编辑 `.trae/documents/20261008_模块0_并行集群协调实测方案深化.md` 与 `.trae/specs/f22-cross-branch-coordination/tasks.md`（他线活动）；探针 `excl_mid` 为点击瞬时采样未捕获；`f21` 口径文件零活动 ⇒ 不触发 f21 判；对 R2 红归因无影响（R2 证据链来自自建会话 id 的核/治理记录）。
4. **renderer I18N `Missing key: agent.session.delegated.expandChildren`**：运行窗内 24 次（装饰性、未归因，F14 域；首轮同已登记）。
5. **本轮未见** `kernel mirror birth registration failed`（首轮 00:13:31 的该告警本轮未复现）。
6. **「当前不可判定」项（本轮）**：**无**——全部判据均获有效观测；R2 的未收敛按判据（d）判**红/告警**。

## ⑧ 首轮（不可判定）记录（引用旧证据文件名；旧证据文件均保留未删）

- 首轮 `run_ts=20261007_235025` 结论 = **当前不可判定**：R1/R2 前置未恢复（F21 持续活动未获排他窗）；R3 获窗但**停止点击落空**（dev 窗口视口 963×602、暂停钮中心 y≈664 溢出视口 ⇒ 全链路零痕迹，停止动作从未发生）。
- 首轮证据（保留）：`wave\b63c_20261007_235025.json`、`wave\b63c_r{1,2,3}_20261007_235025.json`、`b6\b63c_console_20261007_235024.log`（首版 b63c I8 仅 5 对，`excl-f21-quiet-10min` 未注册）。
- 本文件为第二轮摘要（**本轮内容为主**），首轮摘要要点已由本节承接。
- 首轮登记的器械偏差两条均已修复并核实：① 窗口几何（本轮回 `inner=[1440,852]`）；② I8 注册（本轮回 6 对）。

## ⑨ 证据文件清单

- 本摘要：`D:\eureka_agent\test_reports\f20_live\b6\b6_3_final_rerun_summary.md`
- 控制台日志（tee 全程）：`D:\eureka_agent\test_reports\f20_live\b6\b63c_console2_20261008_003128.log`
- 运行产出 JSON（wave 目录）：
  - `b63c_20261008_003129.json`（总账：verdict / i7 / i8 / rounds / excl_pre / port_check / wal_scan / predictions / aggregates）
  - `b63c_r1_20261008_003129.json` / `b63c_r2_20261008_003129.json` / `b63c_r3_20261008_003129.json`
- 主日志（cherry）：`C:\Users\jopsa\AppData\Roaming\cherrystudioDev\logs\app.2026-10-08.log`（关键行：6444=R1 cascade stop、6752=R2 cascade stop、6674–6705=R2 P2/中断 warn、7849=R3 cascade stop）
- 核日志（opencode）：`C:\Users\jopsa\.local\share\opencode\log\opencode.log`（R2 gov 子会话 run=5fd680a2 活动与 4 条 invalid-session 错误：约 line 370630–370660）
- 治理侧快照（只读查询）：`f20b63b-gov-xa0jjh`（R1：人类中止）· `f20b63b-gov-2oo8a9`（R2：目标文件不存在）· `f20b63b-gov-4o8zvl`（R3：人类中止）
- 历史对照：`wave\w6_p1p2_b63_20261007_143625.json`（14:36 首跑，t_conv 8.812/5.743/未收敛）；`wave\b63b_20261007_154049.json`（污染轮）；`wave\b63c_20261007_235025.json`（首轮不可判定）
- 锁状态：运行前后 `f20_live/cdp_run.lock` 与 `f16_live/cdp_run.lock` 均不在场（探针已正常释放）。

---

## ⑩ 终验轮（b63d，2026-10-08）——**环境阻塞：共享核 4100 宕机 ⇒ 当前不可判定**

> 结论（先行）：**G1 = 当前不可判定（非绿非红）**。终验轮**从未进入回合执行**——探针前置 `ports_selfcheck` 两次即失败（共享 dev 核 4100 连接被拒），**点击动作从未发生**，故 MB-1/MB-2/停留下限/MB-3 帧计数/G1~G4 全部**未获观测**，不作绿/红判定。根因 = **环境阻塞（共享核宕机）**，非产品缺陷、非判据问题。

### ① 探针与命令
- 探针：`w6_p1p2_b63d.py`（= b63c + 2026-10-08「多开并行活测」模型 3 处最小改；**未修改**，与产品代码均零改动）。SHA256 = `8501A88ED521C42213D3C1B96142F01FEEDFDF28F57AD62B28A3CB61B649EAA6`；`py_compile` OK。
- 命令：`python -X utf8 w6_p1p2_b63d.py --rounds 1,2,3`（workdir = `D:\eureka_agent\test_reports\f20_live\wave`）。
- 尝试 1（后台 detached）：`run_ts=20261008_152739`，console `b63d_console_20261008_152739.log`；**4.2s 早退**。
- 尝试 2（任务书「稍候重试一次」同步重试，约 7.5 min 后）：`run_ts=20261008_153507`；**同样 4.2s 早退**。
- 两次 verdict 均为：`当前不可判定：端口自检不符（回报待命；零进程操作）`。

### ② port_check（两次一致）
| 口 | 声明 | 实探 |
|---|---|---|
| cdp 9333 | 9333 | **200** |
| vite 5173 | 5173 | **200** |
| bridge 8770 | 8770 | **200** |
| **kernel 4100** | 4100 | **-1（连接被拒）** |

### ③ 根因链（只读取证，逐条可复算）
1. **4100 无监听**：`Get-NetTCPConnection -LocalPort 4100` 计数 0；候选核口全扫（4096–4125）**全空**。
2. **无 dev 核进程**：无 `opencode serve` / `--port 4100` 进程。当前 3 个活 `opencode.exe` = 2760(`--port 27879`)/20204(`--port 33902`)/12692(`--port 47473`)，**均非 4100**（属他例/自迭代偏移实例）。
3. **核 DB 停写**：`%USERPROFILE%\.local\share\opencode\opencode-dev.db` 最后写 **15:16:10**（核停写）。
4. **桥认定核 down**：`GET :8770/healthz` → `kernelChannel=down`，`kernelBaseUrl=http://127.0.0.1:4100`；桥日志（`模块0_核适配层/data/logs/bridge.log`）持续 `ConnectError…http://127.0.0.1:4100…状态 down`。
5. **app 侧事件流风暴**：`app-error.2026-10-08.log` 持续 `Global event stream subscribe failed: HTTP 500`（15:33→15:35…每 ~6s），证实 app→核全局事件流不通。
6. **app 自身仍在**：cherry API `:23334/health` = 200；vite 5173 / cdp 9333 / bridge 8770 均正常。**唯一 down = 共享核**。
7. **时间线**：核 4100 于 15:24（本子代理首次探活 = 200）之后、15:27:43（探针首次被拒）之前消失；opencode-dev.db 停写于 15:16:10；bridge 自 ~15:2x 起持续 down（至本文 15:35 仍未恢复）。

### ④ 环境快照（终验轮，2026-10-08 15:2x–15:35）
- 口 owner：vite 5173=21276 · cdp 9333=13952 · api 23334=13952 · bridge 8770=24156 · **kernel 4100=无**。
- 窗口几何：`inner=[1440,852] / outer=[1440,852] / dpr=2`（≥700 达标；`f20_geom_probe` 需先跑 `pw_prewarm.py` 唤醒空 url page target 方可连接——本轮已唤醒）。
- CDP 锁：`f20_live/cdp_run.lock` 与 `f16_live/cdp_run.lock` 运行前后**均不在场**（探针正常获取/释放）。
- 桥→核：`GET :8770/api/session/status` = 200（桥自身在），但 `/healthz` 报 `kernelChannel=down`。

### ⑤ F17 / F21 活动观察窗（只读，零触碰）
- **F21**：`r10/w10_2` 于 **15:13:33–15:28:44** 密集跑 U0 pytest 回归（`regress_core_a/b`、`regress_gov_heavy`、`regress_overload_reanchor_blackbox`、`recheck_stall_prefix[_retry]`）；**15:28:44 后停放**（无新写入）。
- **F17**：`test_reports/f17*` 今日**零活动**（各目录最后写入均 ≤ 2026-10-07 23:23）。
- 纪律：未改产品代码、未改探针、**未 kill/重启任何进程**、未触碰 F17/F21 实例与文件。

### ⑥ 器械自检与红先证
- **I7/I8 未进入**：`ports_selfcheck` 为前置，失败即早退，故 I7 器械自检、I8 红先证对（含 `excl-f21-quiet-10min`）**本轮未执行**——属「观测动作未发生」，按三值纪律记**当前不可判定**（不顶绿、不报红）。

### ⑦ 阻塞点与解阻建议
- **阻塞点**：共享 dev 核（`http://127.0.0.1:4100`）宕机，桥 `kernelChannel=down`，探针前置自检不成立，回合零执行。
- **解阻建议（需主线程/人类执行，本子代理不自行重启进程）**：① 按 dev 流程重启共享核至 4100（或重建 dev 实例），复核 `GET :8770/healthz` 的 `kernelChannel` 回到 up 且 `GET :4100/api/health`=200；② 用 `test_reports/runtime_ports.json` 核口与实探对齐；③ 恢复后以本任务书原样重跑 `w6_p1p2_b63d.py --rounds 1,2,3`。

### ⑧ 证据路径
- 探针总账 JSON：`wave\b63d_20261008_152739.json`、`wave\b63d_20261008_153507.json`（`verdict` 均为「端口自检不符」；`port_check.live.kernel.http=-1`）。
- 控制台日志：`b6\b63d_console_20261008_152739.log`。
- 取证源：`bridge.log`（`模块0_核适配层/data/logs/bridge.log`）· `app-error.2026-10-08.log` · `opencode-dev.db`（mtime）· `bridge_guardian_events.log`（仅管桥不管核）。
- 复算命令（示例）：`Get-NetTCPConnection -State Listen -LocalPort 4100`；`python -X utf8 -c "import urllib.request,json;print(json.load(urllib.request.urlopen('http://127.0.0.1:8770/healthz'))['data']['kernelChannel'])"`。

### ⑩-2 解阻后重跑（核 4101，2026-10-08 15:38）——**I7 进程类自检不成立（核口硬编码 4096）⇒ 仍当前不可判定**

> 主线程已解阻（核 4100→4101，bridge `kernelChannel=up`），但**冻结探针的 I7 进程类检查硬编码核口=4096**，与实况 4101 不符 ⇒ 探针按纪律早退，**回合仍零执行**（点击未发生）。属**器械/环境端口不一致**，非产品缺陷、非判据问题、非核宕。

**① 解阻凭据复核（开跑前实测，全过）**：kernel `:4101`（owner 12132，`/api/health`=200）· bridge `/healthz` → `kernelChannel=up`、`kernelBaseUrl=http://127.0.0.1:4101` · `runtime_ports.json` kernel=4101 · vite 5173 / cdp 9333 / bridge 8770 全 200 · CDP 锁不在场 · 窗口几何 `inner=[1440,852]`。

**② 重跑**：`run_ts=20261008_153845`（后台 detached；console `b6\b63d_console_20261008_153845.log`）。

**③ 卡点（逐条可复算）**：
- `ports_selfcheck` **通过**（cdp/vite/bridge/**kernel 4101** 全 200；`port_check.live.kernel.http=200`）。
- **`I7-process` 失败**：`wlib.i7_process_check`（**`wlib.py:315`**）核口**写死 4096** → `i7.process.core = {"port": 4096, "owners": []}`（4096 无监听，owner 空）⇒ `process_ok=false`。
- 对照组：`core_health=200`（该值用 `CORE`=4101）· `renderer/cdp/bridge` owner 均非空（5173→21276 / 9333→13952 / 8770→24156）。
- 即：同一 harness 内，`ports_selfcheck` 已按 `runtime_ports` **动态取核口（4101）**，但 I7 的 **owner 检查未同步**（写死 4096）——**器械内部不一致**。
- verdict：`当前不可判定：I7 进程类自检不成立`；`i8=[]`、`rounds=[]`。

**④ 阻塞点与解阻路线（二选一，需主线程裁决；本子代理不自行重启进程、不改探针）**：
- **甲（推荐，零改冻结资产）**：将共享核恢复至 **4096**（`port_spectrum.json` kernel base=4096；当前 4096 空闲），使 bridge `kernelBaseUrl=4096` ∧ `runtime_ports.kernel=4096` → 本 probe（及 w1~w6 全波，皆用 4096）I7 即可通过，再以本任务书**原样重跑**。
- **乙（改器械，需显式授权）**：将 `wlib.py:315` 的核口由硬编码 `4096` 改为随运行时核口（`runtime_ports`/`CORE`）取值（一行最小改）。此改动触及**共享 harness（w1~w6 共用）**，须主线程/人类**显式授权**后方可执行，本子代理不擅自改。

**⑤ 证据**：`wave\b63d_20261008_153845.json`（`i7.process.core.port=4096 / owners=[]`；`verdict=当前不可判定：I7 进程类自检不成立`）· `b6\b63d_console_20261008_153845.log`。

---

### ⑩-3 终验轮·真实结果（b63d，`run_ts=20261008_154255`）——**G1 = 红（R3 >3s）· MB-1 3/3 · G2/G3/G4 全绿**

> 上文 §⑩（核 4100 宕机）与 §⑩-2（I7 核口硬编码 4096）均为**阻塞期记录**；本段为「解阻 + 器械修复（人类授权乙）」后**唯一一次完整观测**的真实结果。三轮**全干净**（`polluted_rounds=[]`，`clean_rounds=[1,2,3]`，`excl_mid.foreign_busy=[]`）。

**① 运行与器械修复**
- `run_ts=20261008_154255`；命令 `python -X utf8 w6_p1p2_b63d.py --rounds 1,2,3`（workdir = wave）；起止 15:42:55 → 15:47:07（探针 `elapsed_s=251.6`；退出码 0）。
- 器械修复（人类授权**乙**，非产品/非 b63d）：`wlib.i7_process_check` 核口改按运行时 `CORE` 取（`wlib.py:319-322`；旧表述引文保留 `:317`）；`SHA256=BE2627F8923D95A1AD80C39EFBDBC2B8431C3679B1FA6563E57442ECA4BEDEFF`；py_compile OK。
- 环境（全程存活）：kernel `:4101`(owner 12132) · vite 5173 · cdp 9333 · bridge 8770 → 全 200；bridge `kernelChannel=up`；CDP 锁运行前后不在场；窗口几何 `inner=[1440,852]`。

**② I7 器械自检（三轮全绿）**：`process_ok=true`（core 4101:[12132]）· `dev_window=already_visible` · DOM（`delegated_items=3 / blocks_n=3 / pause_btn=true`）3/3 · `injection.needle_landed=true`（msg.count=3，hits=2/2/3）· `reload.timeOrigin` unchanged 3/3。

**③ 逐回合表**

| 回合 | 相位 | 点击命中 | MB-1 | MB-2 t_conv（双计数器） | 停留下限 | **G1(P1'v3+O-2)** | G2 | G3 | G4 | MB4 | MB6 | excl_mid（foreign/f21_new） | 污染 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R1 | +20s | (1205,815.5) found | **44.1ms** | **2.823s**（2~3s） | 2.427s（≤5） | **呈报** | 绿 | 绿 | **绿** | true | true(0) | []/2 | 否 |
| R2 | 即点 | (1205,815.5) found | **161.4ms** | **2.976s**（2~3s） | 1.113s（≤5） | **呈报** | 绿 | 绿 | —（仅 R1） | true | true(0) | []/2 | 否 |
| R3 | +30s | (1205,815.5) found | **45.6ms** | **≈4.21s（>3s）**† | 1.839s（≤5） | **红** | 绿 | 绿 | — | true | true(0) | []/4 | 否 |

† **R3 关键归因（原始样本为准）**：`mb2_samples_tail` 末二拍 = `dt=3.045s {stopping:"1", active:1, terminal:2}`（未收敛）→ `dt=4.21s {running:"0", stopping:null, active:0, terminal:3}`（**已收敛**）⇒ 双计数器收敛 ∈ (3.045, 4.21]s，**>3s**。探针 `mb2.t_conv=null`（"未收敛"）系**器械早退 artifact**：`judge_mb2` 要求「连续 2 拍」而 MB-2 循环在 `converged ∧ lc_all_done` 时于 R3 第 1 拍收敛处即 `break` ⇒ 仅采到 1 拍。**这是器械假绿方向**（探针聚合丢 R3 → 报「呈报」，偏乐观），已登记（勿改冻结探针）。
- 补充：R1/R2 亦为同一 judge（各自采到 2 拍：R1 2.823/3.646、R2 2.976/3.335）。

**④ G1 终判（逐回合 + 汇总；P1' v3 + O-2）**

| 回合 | t_conv（校正后） | 档位 | G1 |
|---|---|---|---|
| R1 | 2.823s | 2~3s | 呈报 |
| R2 | 2.976s | 2~3s | 呈报 |
| R3 | ≈4.21s | **>3s** | **红** |

- **汇总 = 红**（R3 落「>3s ⇒ 红」档；无 ≤2s 达标轮 ⇒ C2「3/3 ≤2s」未达）。
- **与探针内置汇总的差异**：探针 `verdict` 报「G1=呈报（worst=2.976s 落 2~3s）」，因其 `t_conv_all=[2.823,2.976]` 丢弃 R3 的 `null`；按 O-2 以原始样本校正 ⇒ **红**。此差异为**器械聚合口径缺口**（R3 实为 >3s），非产品二次判定。
- 其余要件（探针聚合，可信）：**G2=绿**（三轮 `kernel_all_idle=true`）· **G3=绿**（三轮 `lifecycle_all_failed_human_aborted=true` ∧ `cascade_all_failed_human_aborted=true`）· **G4=绿**（R1 子视图 `entered=true` + 终态徽章「已中止」`terminal_chip=true`）· **MB-5（3 轮稳定）=未达** · **MB-6=绿**（三轮 `regress_n=0`）。

**⑤ 短路锚与 C1-3（逐回合）**：`shortcircuit_n` / `p1_req_n` / `p1_done_n` / `p2_invoked_n` = R1 `4/2/2/6` · R2 `2/3/3/6` · R3 `4/3/3/7`（R1 少 1 个 p1 系治理子点击前已 `success` 完成，无需中断）。three-face 终态：三轮块全 `failed/human_aborted`（R3 task1 块 `done` 且 `failureReason=human_aborted`）。**C1-3 观测（`task_click_to_failed_max_s`）三轮均为 `null`**——系探针键不匹配 artifact（`lifecycle_click_to_failed_s` 键=核会话末 8 位，过滤集=`task_cherry` 的 cherry 末 8 位，永不命中）⇒ 该指标当前不可判定（登记，勿改冻结探针）。

**⑥ I8 红先证（6 对，含 `excl-f21-quiet-10min`）**

| 判据对 | RED | GREEN | criterion_valid |
|---|---|---|---|
| MB1-anchor-300ms | PASS | PASS | **true** ✓ |
| MB2-dual-counter-3s | PASS | PASS（worst 2.976≤3，注：未含 R3 校正值） | **true** |
| C13-stop-chain-1.8s | PASS | **FAIL**（`task_click_to_failed_max_s=null` 器械 artifact ∧ R1 `p1_done_n=2`） | false（=器械 artifact，非产品红） |
| stall-lower-bound-5s | PASS | PASS | **true** ✓ |
| excl-kernel-busy-zero | PASS | PASS | **true** ✓ |
| excl-f21-quiet-10min | PASS | PASS | **true** ✓ |

- RED 侧 **6/6 全过** ⇒ 全部判据具区分力（非恒真/恒假）。green 侧 C13 未达 = 探针键 artifact（非产品缺陷）；其余 5 对双侧全过。

**⑦ MB-3 终态帧计数（主日志 `F20 terminal frame emitted`）**
- 主日志：`%APPDATA%\CherryStudioDev\logs\app.2026-10-08.log`；全轮 **11 帧**（3 轮）。
- 逐回合行数（**与「被终止会话数」一致**，含级联孙辈）：**R1=4**（gov `buqqzx12s` / task1 `uh7zr8b0i` / task2 `6su7k6pzq` / 级联孙 `zslha3sc7`）· **R2=3**（gov `lwkqiq5iz` / task2 `2f3qxxuwu` / task1 `lvqxs3fyz`）· **R3=4**（gov `4uvaaw0oz` / task1 `xrskcpvqt` / task2 `7yvhftp78` / 级联孙 `uqzy90xkn`）。**3 个委派子在每轮均各得 1 帧**（R1/R3 另含 1 帧级联孙辈）。
- 载荷齐全：每帧含 `childSessionId` / `terminal`（=`failed`）/ `reason`（=`human_aborted`）/ `atMs`（另含 `childKernelSessionId` / `channelId` / `cause=stop-confirmed`）。
- **帧 `atMs` ↔ 协调器终态翻转**时差抽样（≤500ms 判）：R1 三委派 ≈ `236 / 292 / 248` ms；R2 ≈ `137 / 248 / 285` ms；R3 ≈ `112 / 65 / 587` ms。**R3 task2 = ~587ms（略超 500ms）**——帧 `atMs=1791445594129` 晚于协调器 failed（lifecycle 3.045s→1791445593542）587ms；余均在 ≤500ms 内。抽样登记（`≤500ms` 主判基本成立，R3 task2 单项边际超标）。

**⑧ F17/F21 观察窗（只读，零触碰）**
- **F21**（非阻塞观察项）：运行窗内写 3 文件——`r10/w10_2/logs/diag_faulthandler.txt`(15:43:19)、`r10/ps_burst_guard.py`(15:46:18)、`r10/ps_guard.log`(15:46:24)；`excl_mid.f21_new_n=2/2/4`；`storm_window.f21_lines=1/0/4`、`invalid_storm_lines=0/0/0`。**无外来核 busy**（`foreign_busy=[]` ×3）⇒ 无污染轮。
- **F17**：运行窗（15:42–15:48）`f17_r4/r5` **零文件写入**。
- 纪律：未改产品代码、未改 b63d 探针、未 kill/重启任何进程；唯一的器械改动 = 人类授权乙（wlib I7 核口取值）。

**⑨ 证据路径**
- 本轮总账：`wave\b63d_20261008_154255.json`（含 i7/i8/rounds/excl_pre/polluted_rounds/clean_rounds/wal_scan/predictions/aggregates）。
- 逐回合：`wave\b63d_r1_20261008_154255.json` · `r2` · `r3`。
- 控制台日志：`b6\b63d_console_20261008_154255.log`。
- 主日志帧行：`app.2026-10-08.log` L29082~30633（11 帧）。
- 器械修复前档（阻塞记录）：`wave\b63d_20261008_152739.json`（核宕）· `wave\b63d_20261008_153845.json`（I7 核口硬编码）。

---

## ⑪ 批C装载后终验（b63e，`run_ts=20261008_160551`）——**G1=红（探针口径 R3=3.861s>3s）· ≤2s 未达 · 批C 收益边际且受 F21 负载混杂**

> 本轮 = 收敛压缩 **批C（C1+C2）装载后**。探针 `w6_p1p2_b63d.py` **原样**（未改）；产品侧仅批C装载（out/main 重建）。

**① 设备自检（批C 标记核证，跑前）**
- `cherry-studio-v1.9/out/main/index.js` mtime = **16:04:06**（重建）；grep 计数：`EUREKA_STOP_BUSY_COALESCE_MS`=1 · `EUREKA_STOP_PRECHECK_DEDUP_MS`=1 · `getKernelBusySessionIdsCoalesced`=5 · `shouldShortCircuitTaskStopDeduped`=2（4/4 在场）。
- 环境：kernel **4096**(owner 12860) · vite 5173(33152) · cdp 9333(24416) · api 23334(24416) · bridge 8770(32320)；bridge `kernelChannel=up`、`kernelBaseUrl=http://127.0.0.1:4096`；`runtime_ports.kernel=4096`；CDP 锁不在场。
- **几何修正**：跑前窗口被重建缩至 `inner=[963,602]`（<700，已知点击落空风险）→ 按 brief 跑 `f20_maximize_dev_win.py 24416` → `inner=[1440,852]`（达标）。**这一几何处理属环境动作，非改产品/探针/进程。**

**② 运行**：`run_ts=20261008_160551`；命令 `python -X utf8 w6_p1p2_b63d.py --rounds 1,2,3`；起止 16:05:51 → 16:10:20（`elapsed_s=268.0`；退出码 0）。三轮**全干净**（`polluted_rounds=[]`、`foreign_busy=[]`×3）。

**③ 逐回合表**

| 回合 | 相位 | 命中 | MB-1 | MB-2 t_conv（探针采样） | 帧驱动末次终态† | 停留下限 | **G1** | G2/G3/G4 | MB4/MB6 | excl_mid(foreign/f21_new) |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | +20s | found (891.5,565.5) | **51.3ms** | **null**（∈(2.115,3.402]） | ≈**2.475s** | 1.848s（≤5） | 未收敛→（帧口径 2~3s） | 绿/绿/**绿** | true/true | []**/29** |
| R2 | 即点 | found (891.5,565.5) | **161.3ms** | **2.814s**（2~3s） | ≈**2.703s** | 0.999s（≤5） | 呈报 | 绿/绿/— | true/true | []**/28** |
| R3 | +30s | found (891.5,565.5) | **516.3ms（F）** | **3.861s(>3s)** | ≈**2.822s** | 0.483s（≤5） | **红** | 绿/绿/— | true/true | []**/30** |

† **帧驱动末次终态** = 该轮 `F20 terminal frame emitted` 帧的最大 `atMs` − 点击 ms（见 §⑧）；反映「块终态翻转」物理时刻，比采样更精。

**④ G1 终判（P1' v3 + O-2）**
- **探针口径**：`MB-2 t_conv=[2.814,3.861]`（R1=null 被丢弃）；**worst=3.861s > 3s ⇒ 红**（无 ≤2s、≤3s 仅 1/3）；MB-1 **2/3**（R3 516.3ms 超线）。
- **独立校正（器械自检）**：R3 采样间隙 `dt=1.707s → 3.861s = 2.15s`（F21 重载下每迭代 MB_JS + 3×lifecycle 变慢）；而 R3 帧驱动末次终态 = **+2.822s** ⇒ R3 真值 **∈[2.82, 3.86]，跨 3s 边界**（探针 3.861 存在**高估倾向**）。同理 R1 真值 ≤3.402（帧 2.475）、R2 真值 ~2.70-2.81。
- **汇总**：**G1 = 红（探针 O-2 口径）**；若一律以帧驱动终态口径，则 R1/R2/R3 = 2.48/2.70/2.82 全 ≤3 ⇒ **呈报档**。**两口径下均无 ≤2s 轮 ⇒ 不具备绿条件**（C2「3/3 ≤2s」未达）。
- G2/G3/G4 = **绿**（三轮 `kernel_all_idle=true`、`lifecycle_all_failed_human_aborted=true ∧ cascade_all_failed_human_aborted=true`、R1 子视图 `entered=true`+「已中止」`terminal_chip=true`）；MB-4/MB-6 三轮 true（`regress_n=0`）。

**⑤ 停留下限**：worst = 1.848s（R1）≤5 ⇒ **未触发**。

**⑥ I7 器械自检**：三轮全绿 —— `process_ok=true`（core **4096**:[12860]）· `dev_window=already_visible` · DOM（delegated_items=3/blocks_n=3/pause_btn=true）3/3 · `injection.needle_landed=true`（count=3）· `reload.timeOrigin` unchanged 3/3。

**⑦ I8 红先证（6 对）**

| 判据对 | RED | GREEN | criterion_valid |
|---|---|---|---|
| MB1-anchor-300ms | PASS | PASS | true ✓ |
| MB2-dual-counter-3s | PASS | **FAIL**（worst=3.861>3） | **false** |
| C13-stop-chain-1.8s | PASS | **FAIL**（`task_click_to_failed_max_s=null` 器械键 artifact） | **false** |
| stall-lower-bound-5s | PASS | PASS | true ✓ |
| excl-kernel-busy-zero | PASS | PASS | true ✓ |
| excl-f21-quiet-10min | PASS | PASS | true ✓ |

- RED 侧 **6/6 全过** ⇒ 判据具区分力。green 侧 MB2（真值红，受采样影响）、C13（器械键 artifact）未达。

**⑧ MB-3 终态帧计数（主日志 `app.2026-10-08.log`，本轮 +12 帧）**
- 逐回合行数（与「被终止会话数」一致，含级联孙辈）：**R1=4** · **R2=4** · **R3=4**。**3 委派子每轮各 1 帧** + 级联孙辈帧（本轮 R1/R2/R3 均含孙辈帧）。
- 载荷齐全：`childSessionId` / `terminal`(=failed) / `reason`(=human_aborted) / `atMs`（另含 `childKernelSessionId`/`channelId`/`cause=stop-confirmed`）。
- 帧 `atMs` 相对点击：R1 gov `+2056ms`、tasks `+2473/2474ms`、孙 `+2475ms`；R2 gov `+1612ms`、tasks `+2703ms`、孙 `+2703ms`；R3 gov `+1617ms`、tasks `+2822ms`、孙 `+2823ms`。**均落在 ≤3s 内**（R3 末次 +2.822s）。

**⑨ 环境与 F17/F21 观察（只读）**
- **F21**：窗内 `r10/w10_2` 活跃 —— `excl_mid.f21_new_n=29/28/30`（10min 内新文件数，**远高于 b63d 的 2/2/4**）；窗内实测写 `finish_stall_probe_*`/`finish_probe_ctl_capacity_pool.txt` 等 5 文件。`foreign_busy=[]`（点击瞬时无外来核 busy，无污染）。**F21 重载为本轮时序的可疑混杂（load）**，须登记。
- **F17**：窗内（16:05–16:11）**零文件写入**。
- 纪律：未改产品代码、未改 b63d 探针、未 kill/重启任何进程（geometry 处理为窗口几何）。

**⑩ 与 b63d（批C前）对比 · Δs · 是否 ≤2s**

| 轮 | b63d t_conv（批C前） | **b63e t_conv（批C后）** | Δ（探针口径） | b63d 帧末次 | b63e 帧末次 | Δ（帧口径） |
|---|---|---|---|---|---|---|
| R1 | 2.823s | null（∈(2.115,3.402]） | 不可比 | 2.684s | 2.475s | **-0.209s** |
| R2 | 2.976s | **2.814s** | **-0.162s** | 2.691s | 2.703s | +0.012s |
| R3 | 4.21s | **3.861s** | **-0.349s** | 3.945s | 2.822s | **-1.122s** |

- **是否达到 ≤2s：否**（两口径下 3 轮最小值 = 2.475s > 2s ⇒ **0/3 ≤2s**）。
- **批C 实测收益**：探针口径 R2/R3 分别 **-0.162s / -0.349s**（边际）；帧口径 R1/R3 分别 -0.209s / **-1.122s**（R3 收益最明显）。R2 帧口径基本持平。
- **混杂警示**：b63e 在 **F21 重载**下运行（f21_new_n 29–30 vs b63d 2–4），且 R3 MB-1 由 b63d 45.6ms 劣化至 **516.3ms**（疑负载/调度抖动）。故上述 Δ 可能**低估批C净收益**；建议**空闲相复跑**取净收益再定论。

**⑪ 证据路径**
- 总账：`wave\b63d_20261008_160551.json`；逐回合 `wave\b63d_r{1,2,3}_20261008_160551.json`。
- 控制台：`b6\b63d_console_20261008_160551.log`。
- 主日志帧行：`app.2026-10-08.log` L34406 ~ L35403（本轮 12 帧）。

---

## ⑫ 桥 backlog 后终验（b63f，`run_ts=20261008_182838`）——**整机 CPU 饱和污染 ⇒ t_conv 当前不可判定（probe 判红）；桥 `rejected==0` 达标**

> 本轮 = F21 **W10-5 桥 backlog 硬化 + `bridgeCounters`** 装载后。探针 `w6_p1p2_b63d.py` **原样**。**结论先行**：桥专项指标（连接级拒连归零）**达成**；但**本轮 t_conv 严重退化且不可用于判定**——整机 CPU=100%、内存低于 §4.15 真阻塞阈值、多线 + F21 测试在飞 ⇒ **归因 = 资源饥饿，非桥 backlog 之果**。

**① 环境与桥计数（前后实测）**
- `out/main/index.js` 18:23:10 重建；全链标记在场：`interrupt_retry_recovered_n`=4 · `EUREKA_TERMINAL_FRAME`=1 · `EUREKA_STOP_BUSY_COALESCE_MS`=1。
- kernel **4096**(21192) · vite 5173(19996) · cdp 9333(14540) · api 23334(14540) · bridge 8770(19800) → 全 200；`runtime_ports.kernel=4096`；几何 `inner=[1440,852]`；CDP 锁不在场。
- **bridgeCounters 前 → 后**：`{accepted:1083, rejected:0, queueDepth:0, queueDepthMax:1, workerBusy:3, workerCapacity:24, listenBacklog:128}` → `{accepted:5564, rejected:0, queueDepth:0, queueDepthMax:1, …}`。**Δaccepted=+4481 · Δrejected=0 · ΔqueueDepthMax=0** ⇒ **全窗 `rejected==0`（F2 连接级拒连归零）达标**；`listenBacklog=128` 硬化生效。

**② 运行**：`run_ts=20261008_182838`；起止 18:28:38 → 18:38:07（`elapsed=569.1s`；退出码 0）。**仅 2 有效轮**（R1/R2 有点击；**R3 前置闸门 240s 未过** ⇒ 作废）。

**③ 逐回合表**

| 回合 | MB-1 | MB-2 t_conv | 停留下限 | G2 | G3 | G4 | MB4 | MB6 | excl_mid(foreign/f21_new) |
|---|---|---|---|---|---|---|---|---|---|
| R1 | 151.3ms | **未收敛**（15s 窗内 terminal 仅 0→1，dt 14.4→15.4） | **14.037s（>5 触发）** | 绿 | **红**（lifecycle/cascade=false） | **绿** | **false** | true(0) | []/10 |
| R2 | **3714.5ms（F）** | **未收敛**（terminal 恒 0，dt 15.4→17.3） | **13.19s（>5 触发）** | 绿 | 绿 | — | **false** | **false（regress_n=9）** | []/11 |
| R3 | 未点击 | — | — | — | — | — | — | — | —（`needle_landed=false`，闸门超时） |

**④ 停链实测（异常慢，对照异常）**：R1 `shortcircuit_n=0`、P1 IPC `done_rel=+11.5s`（elapsed 12.0s）；R2 `shortcircuit_n=0`、P1 `done_rel=+17.6s`（elapsed 16.0s）。对照 b63d/b63e：`shortcircuit_n=4~5`、P1 `≈+2s`。

**⑤ 探针终判**：`红：判据有区分力但干净有效轮次 2<3（MB-5 不可判）`。**I8**：RED **6/6 过**；GREEN 仅 MB1✓ / excl-busy✓ / excl-f21✓，**MB2✗（两轮均未收敛）、C13✗、stall✗（14.037>5）**。

**⑥ 污染/不可归因证据（关键）**
- 整机 **`LoadPercentage=100%`**（前后两次实测均 100%）；**`FreeMem≈5666–5751MB < 6144MB`**（AGENTS §4.15 真阻塞阈值）。
- **多路 opencode 并行**（≥5 常驻 opencode.exe）+ **F21 r10/`w7_1` 测试在飞**（窗内 `k2_check_dev280_ready` / `w7_c_search` / `w7_b_diff` 等）+ 两个 1.6GB node 进程。
- **app 侧**：`Eureka kernel request timeout (TimeoutError)` + `Error reading agent stream`（18:34，= R3 会话）⇒ 核/桥请求超时实证。
- 桥 accepted 窗内 **+4481**（重载），但 **rejected 恒 0、queueDepthMax 恒 1**。
- ⇒ **本轮退化（未收敛 / 停链 12–16s / MB-1 3.7s / 闸门 240s 超时）归因 = 整机 CPU/资源饥饿（多线重载）**，**非桥 backlog 变更**（桥侧指标健康）。

**⑦ 桥 backlog 后核心问题（t_conv ≤2s？）**：**当前不可判定**。本轮 t_conv **未获有效观测**（R1/R2 未收敛、R3 作废），且系统处于真阻塞口径 ⇒ **既不能判「达 ≤2s」，也不能判「桥变更有害」**。与 b63e（2.814/3.861s）**无可比净收益**。建议：**资源门（avail≥6144MB、CPU 低位）下重跑**取净收益。

**⑧ MB-3 帧计数**：本轮 **+4 帧，全部属 R2**（gov/task/task/级联孙，`atMs≈点击+14.1s`）；**R1（stop 未确认，无 `stop-confirmed`）与 R3（未启动）零帧**。全日志累计 27 帧（11 b63d + 12 b63e + 4 b63f）⇒ 本轮**终端帧发射不全**（R1/R3 缺）。

**⑨ 证据**：`wave\b63d_20261008_182838.json` + `b63d_r{1,2,3}_20261008_182838.json` · `b6\b63d_console_20261008_182838.log` · 主日志帧行 L46573~L46579。纪律：未改产品/探针、未 kill 进程；geometry 无需处理（跑前已 1440×852）。

---

## ⑬ b63f 净跑（`run_ts=20261008_185449`，2026-10-08 18:54:49→19:00:14）——**环境非净（F21 W7-1 全程在飞 + F17 并行 + 共享核中途自动重启）⇒ 净收益 Δs 与 ≤2s = 当前不可判定；探针机械口径 G1=红（worst 7.867s）；桥专项 `rejected==0` 达标**

> 本轮 = 批C + 桥 backlog 硬化后，负载回落窗口的原样复跑（任务书「b63f 净跑」）。探针 `w6_p1p2_b63d.py` **原样**（SHA256 = `8501A88ED521C42213D3C1B96142F01FEEDFDF28F57AD62B28A3CB61B649EAA6`，与 §⑩ 记录一致 ⇒ 零改动）。
> **结论先行**：桥专项（连接级拒连归零）**达成**（全窗 `rejected==0`）；但 **本轮不是净跑**——F21 `r10/w7_1` 全程在飞、F17 B3 并行、且**共享核 4096 在 18:55:31 被 F20 栈中途自动重启**（8892→15064）⇒ t_conv 观测**不可归因于桥 backlog 硬化**，「净收益 Δs / 是否达 ≤2s」= **当前不可判定**；探针机械口径仍报 **G1=红**（记录在案，不作净结论）。

**① 环境快照与桥计数（跑前 18:53:35 / 跑后 19:00:23，逐条实测）**
- 负载：CPU **24% → 23%**；FreeMem **11740MB → 11539MB**（memLoad 58%→59%）⇒ 资源门达标（>6144MB）。
- 五口 owner（跑前）：**kernel 4096=8892** · vite 5173=19996 · bridge 8770=19800 · cdp 9333=14540 · api 23334=14540。（跑后 4096=**15064**，见 §④。）
- `runtime_ports.json`：kernel=4096 · vite=5173 · bridge=8770 · cdp=9333 · api=23334（asOf 2026-10-08T10:20:40Z）。CDP 锁前后均不在场。窗口几何 `inner=[1440,852] dpr=2`（≥700 达标）。
- 核/桥存活：kernel `/api/health`=200（全程）；bridge `/healthz` → `kernelChannel=up`、`kernelBaseUrl=http://127.0.0.1:4096`、pid 19800（全程未变）。
- **bridgeCounters 前 → 后**：`{accepted:13424, rejected:0, queueDepth:0, queueDepthMax:1, workerBusy:3, workerCapacity:24, listenBacklog:128}` → `{accepted:14737, rejected:0, queueDepth:0, queueDepthMax:1, workerBusy:2, workerCapacity:24, listenBacklog:128}`。**Δaccepted=+1313 · Δrejected=0 · ΔqueueDepthMax=0** ⇒ **全窗 `rejected==0` 达标**、`listenBacklog=128` 硬化在位。
- **F21 `r10/w7_1` 在飞（污染标记，跑前跑后各查）**：跑前最新 = `w7_d_frames.json` 18:53:30（age 5.2s）；探针实测窗内**每 ~5s 持续写入**（`bridge_lifecheck.json`/`bridge_lifecheck_par5s.json` 等）；`w7_1_report.md` 18:57:41（**运行中**）；探针 `excl_mid.f21_new_n=27/29/31`、`excl_pre.f21_new=27/28/27`。⇒ **F21 属并行活跃支线，非静默**。

**② 运行**：`run_ts=20261008_185449`；命令 `python -X utf8 w6_p1p2_b63d.py --rounds 1,2,3`（workdir=wave）；起止 18:54:49 → 19:00:14（`elapsed_s=325.4`；退出码 0）。三轮**探针判全干净**（`polluted_rounds=[]`、`clean_rounds=[1,2,3]`、`excl_mid.foreign_busy=[]`×3）——但探针污染模型只认「外来核 busy」，**未捕获 F21 文件活动与核进程更替**（见 §④）。

**③ 逐回合表**

| 回合 | 相位 | 点击命中 | MB-1 | MB-2 t_conv（探针） | 帧驱动末次终态† | 停留下限 | **G1** | G2 | G3 | G4 | MB4 | MB6 | excl_mid(foreign/f21_new) | 污染 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R1 | +20s | (891.5,565.5) found | **305.4ms（F）** | **null**（∈(2.679,3.664]） | ≈**3.003s** | 1.069s（≤5） | **红**（帧口径 >3s） | 绿 | 绿 | **绿** | true | true(0) | []/27 | 否 |
| R2 | 即点 | (891.5,565.5) found | **2995.1ms（F）** | **7.867s（>3s）** | ≈**7.042s** | 0.788s（≤5） | **红** | 绿 | 绿 | —（仅 R1） | true | true(0) | []/29 | 否 |
| R3 | +30s | (891.5,565.5) found | **3056.1ms（F）** | **4.165s（>3s）** | ≈**3.911s** | 0.683s（≤5） | **红** | 绿 | 绿 | — | true | true(0) | []/31 | 否 |

† **帧驱动末次终态** = 该轮主日志 `F20 terminal frame emitted` 帧最大 `atMs` − 点击 ms（末次块终态物理翻转时刻，比采样更精；§⑧）。R1 帧末次 +3.003s 与探针「未收敛（null）」（judge 需连续 2 拍、R1 仅采到 1 拍即 break 的 artifact，真值 ~3.664s）方向一致——**两口径均落 >3s**。
- 补充：MB-1 0/3 达标（best=305.4ms）——**R2/R3 MB-1 ≈3s 为本轮最大异常**（对照 b63d 44/161/46ms、b63e 51/161/516ms）。R2/R3 的看护「安装→点击」间隔亦达 3031ms/2005ms（对照 R1 6ms）⇒ 渲染层/主线程被压慢（负载征象）。

**④ 污染与不可归因证据（关键，逐条可复算）**
1. **F21 W7-1 在飞**：`test_reports/f21/r10/w7_1/w7_1_report.md`（18:57:41 写，运行中）实证 F21 同窗在跑「环境重建 + W3~W6 live 抽查 + 桥生活检查」——**含 `bridge_lifecheck.py`/`bridge_lifecheck_par5s.py` 主动压测共享桥 8770**，并自起 dev-280 实例（vite 5453 / cdp 9613 / api 23613）。其报告自记「UI 点击→清单 9.4s（静环境 0.9s）」「桥→核转发 7.9s（风暴期）vs 0.64~0.77s（平时）」。
2. **F17 B3 并行**：端口 9772/8772/5175/9334/23335（F17 B3P0ON/B）在飞；B3P0ONB 于 **18:57:02** 以「rAF 节流未解除」自行中止（他方状态）。
3. **共享核 4096 中途自动重启（决定性）**：`pid 8892` 已 DEAD；`pid 15064`（`opencode.exe serve --port 4096`）**StartTime=18:55:32**——即 **I7 进程自检（18:55:06，owner=8892）与 R1 执行（r1_fire 18:55:32）之间**，F20 dev-default 栈的 KernelManager 按「config 变更→重启核」为既成行为（F21 W7-1 报告 §六-4 同证：21192→8892→15064 三代更替）。**核进程更替＝共享面事件，落入 F20 测量窗**。
4. **负载窗口征象**：主日志窗内 `F20-E1 session-stream interrupt failed`×3（R1×1 无影响、R2×2）——同 §⑤ 形态；`[probe] SKIPPED(active-turn)`、`Worker dispose request timeout`（19:01:20，跑后）。
- ⇒ **归因**：本轮 t_conv 严重慢化（R1 ~3.66 / R2 7.867 / R3 4.165，帧末次 3.00/7.04/3.91）**与 F21/F17 并行负载 + 共享核中途重启同窗**，**不能归因于桥 backlog 硬化**。**探针未触及此二类污染**（登记：探针污染模型覆盖缺口，勿改冻结探针）。

**⑤ G1 终判（逐回合 + 汇总；P1' v3 + O-2）**

| 回合 | t_conv（探针 / 帧校正） | 档位 | 探针 G1 |
|---|---|---|---|
| R1 | null（真值 ∈(2.679,3.664]；帧 3.003s） | >3s | **红** |
| R2 | 7.867s（帧 7.042s） | >3s | **红** |
| R3 | 4.165s（帧 3.911s） | >3s | **红** |

- **探针机械口径 = 红**（worst=7.867s > 3s；无 ≤2s / ≤3s 达标轮）。原文：`G1=红（worst=7.867s > 3s）；MB-1 0/3 达标（best=305.4ms）；MB-2 t_conv=[7.867, 4.165]（≤2s 达标 0/3、≤3s 0/3）；停留 worst=1.069s（线 5s）；G2=绿；G3=绿；G4=绿；MB-5=未达；MB-6=绿；排他窗=（无污染轮）`。
- **净跑有效性终判 = 当前不可判定**：环境非排他（F21 在飞 + F17 并行 + 核中途自动重启）⇒ **t_conv 不可归因**，**既不能判「桥 backlog 达 ≤2s」，也不能判「桥 backlog 有害」**。不得以本轮红下产品结论。
- 其余要件（探针聚合，可信）：**G2=绿**（三轮 `kernel_all_idle=true`，含孙辈）· **G3=绿**（三轮 `lifecycle_all_failed_human_aborted=true` ∧ `cascade_all_failed_human_aborted=true`）· **G4=绿**（R1 子视图 `entered=true` + 终态徽章「已中止」`terminal_chip=true`）· **MB-4** 三轮 true · **MB-6** 三轮 `regress_n=0`。

**⑥ 停留下限**：worst = **1.069s**（R1）≤5 ⇒ **未触发**。

**⑦ I7 器械自检（三轮全绿）**：`process_ok=true`（renderer 5173:[19996] · cdp 9333:[14540] · **core 4096:[8892]** · bridge 8770:[19800] · bridge_healthz 200 · core_health 200）· `dev_window=restored(853332)` · DOM（delegated_items=3 / blocks_n=3 / pause_btn=true）3/3 · `injection.needle_landed=true`（msg.count=3/3/5，hits=2/3/2）· `reload.timeOrigin` unchanged 3/3。（注：I7 于 18:55:06 对 8892 采证通过；核 18:55:32 更替为 15064，端口不变故探针续用无碍。）

**⑧ I8 红先证（6 对）**

| 判据对 | RED | GREEN | criterion_valid |
|---|---|---|---|
| MB1-anchor-300ms | PASS | **FAIL**（305.4ms>300） | false（产品红） |
| MB2-dual-counter-3s | PASS | **FAIL**（worst=7.867s>3） | false（产品红） |
| C13-stop-chain-1.8s | PASS | **FAIL**（`task_click_to_failed_max_s=null` 器械键 artifact ∧ R3 `p1_done_n=2`） | false |
| stall-lower-bound-5s | PASS | PASS | true ✓ |
| excl-kernel-busy-zero | PASS | PASS | true ✓ |
| excl-f21-quiet-10min | PASS | PASS | true ✓ |

- **RED 侧 6/6 全过** ⇒ 判据具区分力（非恒真/恒假）。green 侧 MB1/MB2 未达 = 正向红；C13 = 探针键 artifact（`lifecycle_click_to_failed_s` 键=核会话末 8 位、过滤集=`task_cherry` cherry 末 8 位，永不命中，登记不改冻结探针）；其余 3 对双侧全过。

**⑨ C1-3 / 停链（逐回合）**：`shortcircuit_n`/`p1_req_n`/`p1_done_n`/`p2_invoked_n` = R1 `5/3/3/7` · R2 `1/3/3/7` · R3 `5/2/2/6`。`task_p1_log_elapsed`：R1 2.0s · R2 5.0s · R3 2.0s（对照 b63e ≈2s；R2 5.0s 慢化）。`click_to_lastdone_s`：2.1 / 6.8 / 3.5s。`kernel_cancel_rel_s`：R1 {1.164/2.096/0.861} · R2 {3.913/3.874/3.169} · R3 {2.79/2.879/2.637}s。`task_click_to_failed_max_s=null`（上述 artifact）。P1/P2（gov Δclick→建块 / 终态）：22.9 / 9.2 / 39.5s → 三轮均 `failed/human_aborted`；P3 task2 post=failed 全；P4 `err_blocks_n=0`；P6 WAL 全部 `error_on_disk=false`。

**⑩ MB-3 终态帧计数（主日志 `F20 terminal frame emitted`，本轮 +12 帧）**
- 逐回合行数（与「被终止会话数」一致，含级联孙辈）：**R1=4** · **R2=4** · **R3=4**（3 委派子每轮各 1 帧 + 每轮 1 帧级联孙辈）。载荷齐全（`childSessionId`/`terminal=failed`/`reason=human_aborted`/`atMs`/`childKernelSessionId`/`channelId`/`cause=stop-confirmed`）。
- 帧 `atMs` 相对点击：**R1** gov/task/task/孙 = `+2462/+2463/+2570/+3003ms`；**R2** = `+5971/+6412/+7041/+7042ms`；**R3** = `+3635/+3910/+3911/+3911ms`。⇒ **R1/R3 ≈3.0/3.9s、R2 ≈7.0s**，与探针 t_conv 同向，**证实慢化为系统真实行为（非判据 artifact）**——但环境非净，仍不可归因。

**⑪ 与 b63e 对比 · Δs · 是否 ≤2s**（BOTH 口径，均标污染）

| 轮 | b63e t_conv（探针） | **b63f净跑 t_conv（探针）** | Δ（探针） | b63e 帧末次 | b63f净跑 帧末次 | Δ（帧） |
|---|---|---|---|---|---|---|
| R1 | null（∈(2.115,3.402]） | null（∈(2.679,3.664]） | 不可比 | 2.475s | 3.003s | **+0.528s** |
| R2 | **2.814s** | **7.867s** | **+5.053s** | 2.703s | 7.042s | **+4.339s** |
| R3 | **3.861s** | **4.165s** | **+0.304s** | 2.822s | 3.911s | **+1.089s** |

- **是否达 ≤2s：否**（两口径下均 0/3 ≤2s；探针 min=4.165s、帧 min=3.003s）。
- **桥 backlog 净收益 Δs**：**当前不可判定**——两口径数值均**劣化**（帧 +0.53~+4.34s），但同窗存在 F21 桥压测/F17 并行/**共享核中途重启**，**不能归因于桥 backlog 变更**（不能据此判「退化」）。对照 b63e 亦有 F21 载（`f21_new_n` 29–30），本轮额外因素 = 核重启 + F17 ⇒ 劣化更可能为环境。
- 桥专项（本轮唯一可判）：**`rejected==0` 全窗达标**（Δaccepted +1313、queueDepthMax 恒 1、backlog 128 在位）。

**⑫ 证据路径**
- 本轮总账：`wave\b63d_20261008_185449.json`（i7/i8/rounds/excl_pre/port_check/polluted_rounds=[]/wal_scan/predictions/aggregates）。
- 逐回合：`wave\b63d_r1_20261008_185449.json` · `r2` · `r3`。
- 控制台（tee，stdout 7050B / stderr 0B）：`b6\b63f_console_20261008_185448.log` · `b6\b63f_err_20261008_185448.log`。
- 主日志帧行：`%APPDATA%\CherryStudioDev\logs\app.2026-10-08.log` L50501~L52389（本轮 12 帧）。
- 污染取证：`test_reports/f21/r10/w7_1/w7_1_report.md`（F21 在飞 + 核三代更替 21192→8892→15064）· 进程事实面（pid 15064 `opencode.exe serve --port 4096` StartTime=18:55:32；pid 8892 DEAD）。
- 纪律：未改产品代码、未改 b63d 探针（SHA256 未变）、**未 kill/重启任何进程**（核更替系 F20 栈 KernelManager 自动行为，非本子代理动作）；geometry 无需处理（跑前已 1440×852）。

**⑬ 结论与建议**：桥专项 `rejected==0` **达标**；**t_conv ≤2s 未达（0/3）且本轮非净跑（F21 W7-1 在飞 + F17 并行 + 共享核中途自动重启）⇒ 净收益 Δs / G1 净判 = 当前不可判定**；探针机械口径 G1=红（记录在案）。**建议**：待 F21/F17 均静默、共享核稳定（无 config-change 重启）的**独占窗口**下原样重跑，方可得可比净收益。
