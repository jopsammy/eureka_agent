# f34 W1 live — 执行摘要（2026-11-02 22:46–23:16）

> 窗口：只读 attach 共享核 4096 + 只读观测桥 8770 + offset 24 实例；**零停机**（未重启/未停止/未替换共享面）。
> 执行器：`test_reports/f27/r9/t3t5/probes/v4_probe.py`（只读引用，未改源码）。
> 判据正本：`test_reports/f34/w1/LIVE_PREREQ.md` §5/§6；本摘要只记账，不改判据。

## 一、工程过程（按序）

1. 前置快照：free 8,118 MB ≥ 6144；4096 owner 34132；8770 owner 12320；lease ready/4096/34132；offset 三口 FREE。
2. `OFFSET_REGISTRY.md` append 领用行（offset 24）。
3. 起 offset 24：`EUREKA_SPECTRUM_OFFSET=24 python start_dev.py --no-kill`（无窗后台）；就绪 `runtime_ports_dev-24.json`：vite 5197 / cdp 9357 / **api 23357** / kernel 4096 / bridge 8770。
   - **申请单 api 写 23557 与事实不符**；以运行期事实面 23357 为准。
4. 首次 T2 探针：self-check 失败（anchor_hit/session_selected/panel_open）→ 当前不可判定（当时实例停在首页，未进入 Eureka agent 页）。
5. 通过 CDP 打开 Madoka 开关（`Eureka 模式开关`）进入 `#/agents`，选中 eureka 会话；面板触发可达。
6. 第二次 T2：self-check 全绿，但 precondition 未命中（prompt 的 echo 子代理秒级完成，采样窗口内无 running 节点）。
7. 设置 `R9_CHERRY_DB=test_reports/instances/dev-24/userData/Data/agents.db`（offset 实例登记簿）；用长任务 prompt（`ping -n 150`）重跑：
   - **T2 = observed**（6 项 required criteria 全绿；8/8 self-check）。
8. T3 第一次（单链 A→B→C）：depth 2 但 descendant_count=1，不满足本叶更严的 `descendant_count>=2`；作废，不改判据。
9. T3 第二次（A→B→(C1,C2)，B 下 2 后代）：precondition 满足；UI 终止 B；目标事件 `trm_81a452ce…`；父/root user delta=0；**后代 C1/C2 在 2.5 分钟后仍 running**。
10. 读取运行中核库 `opencode-dev.db`：T2 与 T3 的 `cancelReason.terminal` 五字段齐全、frameId 前缀 `trm_`、闭集合法（M2 观察）。
11. 全库窗口扫描（3 天）：`"taskResult":true` **0 条** → M3 当前不可判定。
12. 精确清理自有 PID（launcher 40336 / vite 40812 / electron 39004 及子 PID，逐一 Stop-Process，未树杀/未按名）；offset 三口 FREE；4096/8770 owner 与前置逐字一致。

## 二、交接状态（三值）

| 项 | 结论 | 依据 |
|---|---|---|
| 窗口前置 | **已闭合** | pre_snapshot：free 8,118MB / 4096 owner 34132 / 8770 owner 12320 / lease ready |
| offset 实例 | **已闭合（已释放）** | runtime_ports_dev-24.json；三口 5197/9357/23357 清理后 FREE |
| 共享面前后一致 | **已闭合** | 4096 owner 34132、8770 owner 12320 前后不变；lease state=ready/pid=34132 |
| T2 真机 | **当前不可判定（部分达成：4 环绿 / 3 环缺项）** | T2-4/5/6/7 绿；T2-1..3 因本轮未起 guard 缺项 |
| T3 真机 | **未闭合 / 红（T3-5）** | depth2+2 后代满足；B 被 human 终止；C1/C2 仍 running；T3-1/T3-2 缺项 |
| M2 运行期 | **生效（human 路径，观察）** | `cancelReason.terminal` 五字段齐全、frameId `trm_`、闭集合法；核库 record 与渲染层事件 frameId 同值 |
| M3 运行期 | **当前不可判定** | 3 天窗口 `taskResult:true` 0 条 |
| root-auto | **当前不可判定（W1 同窗不做）** | fake 不代 |
| C-f34-3 / CP-f34-2 | **未达成** | T2 未全绿、T3 红、root-auto 缺位 |

## 三、逐环机判

### T2（源：`T2/v4_f34_t2_20261102_230807.json`）

| 环 | 结果 | 证据 |
|---|---|---|
| T2-1 heartbeat.activity_events>0 | 缺项 | 未起 guard，无 heartbeat |
| T2-2 stream 主源 | 缺项 | 未起 guard，无 stream 状态 |
| T2-3 arbitration(terminated, confirmed=true) | 缺项 | 未起 guard，无 arbitration 事件 |
| T2-4 record.frameId == event.frameId | **绿（替代取证）** | 核库 `trm_dbbf72de-37f4-48bf-8f28-87ff72daa2c9` == 渲染层事件同值；主进程 `/terminate` 响应原文未直接抓取 |
| T2-5 渲染层 terminated 桶 | 绿 | `target_terminal_cancelled.matched=true`；bucket=terminated |
| T2-6 父 user 增量=0 | 绿 | parent before=4 / after=4；new_user_messages=[]；root delta=0 |
| T2-7 自检 8/8 | 绿 | cdp/anchor/session/composer/readback/timeOrigin/bundle/panel 全 true |

### T3（源：`T3/v4_f34_t3_20261102_231222.json`）

| 环 | 结果 | 证据 |
|---|---|---|
| T3-0 depth>=2 ∧ descendants>=2 | **绿** | depth=2；descendants=2（C1/C2） |
| T3-1 count(termination)>=层数 | 缺项 | 仅 1 次 UI 终止；无 guard arbitration；后代无逐层终止记录 |
| T3-2 无 fallback / 无 /prompt | 缺项 | 未起 guard；`/prompt` 计数未采；父 user delta=0 仅旁证 |
| T3-3 父 user delta=0 | 绿 | parent before=1 / after=1；new_user_messages=[] |
| T3-4 原因闭集 | 绿 | `(human, cancelled, human_terminated)`，frame `trm_81a452ce…` |
| T3-5 后代全部终态 | **红** | B 的 task part 对 C1/C2 `interrupted=true` 且 cancelReason 帧同值；但 C1/C2 会话 2.5min 后仍 running（无新 part） |
| T3-6 自检 8/8 | 绿 | 同上 |

**T3-5 红的产品含义（不伪造）**：终止 depth2 父会话时，**已经进入模型调用但尚未落工具调用**的并行孙会话（C1/C2）未被真正终止——核侧只在父的 task 投影上记了 interrupted，子会话仍 running；渲染层也显示 running。单链场景（C 已在执行 bash）则被中断（C 的 bash part 带同帧 cancelReason，最终 succeeded）。这是 f34 关注的在途子会话残留问题，登记为产品红候选，交后续裁决。

## 四、M2 / M3 证据

- **M2（生效，human 路径）**：T2 与 T3 的 `cancelReason.terminal` 均含 `frameId/state/cause/actor/confirmedAt` 五字段；`frameId` 前缀 `trm_`；闭集 `human/cancelled/human_terminated` 合法。证据 `01_kernel/m2_projection.json`。
  - 诚实边界：目标子会话自身无持久化 part（被终止前未写入）；记录位于**父会话 task 工具 part 的 metadata.cancelReason.terminal**。
- **M3（当前不可判定）**：`opencode-dev.db` 近 3 天 `"taskResult":true` **0 条**；无法核对 `metadata.frameId == M2.frameId`。证据 `01_kernel/m3_scan.json`。不得判绿。

## 五、器械自检与红先证

- **器械自检（每案报结论前）**：
  - T2/T3 两次有效运行均 `self_check_report.ok=true`、8/8 项 true（CDP 已连 / anchor 命中 / 会话已选 / composer 就绪 / 注入回读 / timeOrigin 稳定 / bundle 稳定 / 面板打开）。
  - 进程类：5197 owner 40812、9357/23357 owner 39004、4096 owner 34132、8770 owner 12320；IPv4/IPv6 去重后各 1 个 owner。
- **红先证（两跑制）**：`v4_probe.py --selftest-judge` → `ok=true`，28 proofs（含 common 17），`failed=[]`；每条 `red=pass`（反事实断言抛 AssertionError 被捕获）+ `green=pass`。证据 `02_selfcheck/selftest_v4.json`。
- **探针 id 空间缺陷（器械假红）**：f34_t3 live 路径将 kernel `ses_*` 传入按 DOM id 索引的 `judge_all_descendants_terminal` → 必然 `missing/bad_state=null`。本轮用 DOM id 复核（`T3/descendants_recheck_run2.json`），确认 C1/C2 真实 running，非 id 假红；同时 run1（`descendants_recheck_domids.json`）证明同判据在正确 id 空间可绿（succeeded 终态 + relaxed 标记）。**该缺陷不改变 T3-5 红的结论**（run2 是真实未终态）。

## 六、证据清单

```
w1_live/
  00_slot/  pre_snapshot.json  pre_cleanup_snapshot.json  post_snapshot.json
            launcher_stdout.log  launcher_pid.txt  dev24_pid_tree.json  cleanup_pids.json  coordination.md
  01_kernel/ kernel_probe.json  m2_projection.json  m3_scan.json
  02_selfcheck/ selftest_v4.json  selftest_stdout.log
  T2/ v4_f34_t2_20261102_230807.json  probe_stdout*.log  parent_user_delta.json
  T3/ v4_f34_t3_20261102_230943.json  v4_f34_t3_20261102_231222.json  probe_stdout*.log
      descendants_recheck.json  descendants_recheck_domids.json  descendants_recheck_run2.json  parent_user_delta.json
  99_closeout/ machine_judge.json  SUMMARY.md
```

## 七、未闭合项 / 回退点

1. **T2 guard 三环未采**：本轮按任务书步骤只跑探针，未起 `f34_eureka_guard.py`；heartbeat/stream/arbitration 无证据 → T2 整体不可判绿。回退点：起 guard（需 root session + sidecar）后重跑 T2。
2. **T3-5 在途孙会话未被终止（红）**：C1/C2 会话 `ses_e632e790…` / `ses_e632e759…` 仍 running；属共享核会话，本叶**未触碰**（禁止重启/替换共享面）。需后续按 f34 缺陷流程裁决。
3. **M3 无样本**：需真实 background task-result continuation 场景，当前不可判定。
4. **探针 id 空间缺陷**：`judge_all_descendants_terminal` live 调用需从 kernel id 改 DOM id（或先映射）；本轮只登记，不改 f27 源码。
5. **f27 写面偏差**：首次 selftest 默认写入 `test_reports/f27/r9/t3t5/probes/out/`；已改用 `--out`，未改源码。
