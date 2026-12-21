# f39 T10 run-state 残差修复 + T13 root 级（2026-11-07）

> 本文件是**验证证据摘要**，不是 f39 闭合声明。唯一测试入口 = `test_reports/_harness/test_entry_adapter.py`。
> 实例：dev-45（vite 5218 / CDP 9378 / API 23378）；共享核 4096 / 桥 8770 / 人类 Cherry 23333 未触碰、未重启。
> 证据根：`test_reports/f39/w7/fix_20261106/runstate_20261107/`。

## 1. 根因（上一轮定位 + 本轮实证）

- 上一轮：kernel B `busy`、同 session、`reuse:<origin>:B`、`usageReuse=true`、无重复 id 均 PASS；
  但 UI B 节点 `data-state=succeeded`、`data-run-id=null`。
- 本轮诊断（`diag_runstate`）：B 的 cherry 子树活动原始快照 **`runningRuns[0] = {sessionId:B, state:'running'}`**
  且 `activityUnknown=false`——**自身 run 已是 running**，但：
  1. 当前树 `stateOfChild` 只读 `terminalFacts / subagentStateRegistry`（旧 run 终态 succeeded），
     未消费子树活动里的**自身活动 run**；
  2. `computeSubtreeActivity` 的 `runningRuns` **不带 runId**（`pushRun` 未填），
     `data-run-id` 天然为 null；
  3. 宿主把 `childActive` 并入根 run 状态，导致「父 run succeeded + 后代 running」无法投影为
     `waiting_children`（被写成根 running），T13 root 级不可能出现。
- 结论：不是核/桥问题，是 **renderer 投影缺口**（root 视图不把被复用 child 的新 run 证据投影到 run state / runId）。

## 2. 修复（写面：f39 AUTH-UI 区段 + module12 活动门域；未写 public/opencode/specs/current-note/AGENTS）

| 文件 | 区段 | 变更 |
|---|---|---|
| `modules/模块12_集群树可视化/src/domain/state.ts` | f39 活动门派生（新增纯函数） | `ownActiveRunOf` / `runStateFromOwnActivity` / `withActiveRunId`：自身活动 run 覆盖旧终态；只为自身 run 注入 runId；无证据不伪造 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | 子树活动 / stateOfChild / 根状态 / terminalFacts | ① `stateOfChild` = **自身活动 run 状态优先**，否则回退 `terminalFacts/registry`；② 探测目标改为「根 + 当前树子节点」（不依赖 vm，避免取数回环）；③ `subtreeActivityOf` 用本回合 usage 起点注入 `runId = run:<sid>:<atMs>:1`；④ 观测到新 run 时 `noteRunStartEvidence/noteRunIdEvidence` **supersede 旧 terminal fact**；⑤ 根 run 状态只认 `rootTurnActive`（不再并入 `childActive`）⇒ 父 succeeded + 后代 running 走 `waiting_children`；⑥ 历史快照用 `stateOfChildStatic`（T11 turn1 旧终态不被当前 run 改写） |
| `modules/模块12_集群树可视化/dist/**` | 构建产物 | `vite build` 重新生成（新纯函数进入 dist 声明空间，修复 domainParity） |
| 测试 | module12 | 新增 `f39RunStateIncarnation.test.tsx`（4）+ `f39NodeActivity.test.ts` 增补（4） |

不改 `ClusterTreeCanvas.tsx`：`data-state/data-node-activity/data-run-id` 由宿主投影后的 `node.state` +
已含 runId 的 `subtreeActivity` 直接产出。

## 3. 适配器运行台账（六值；`PASS/FAIL` 为进程退出码，不替代脚本 oracle）

| case | status | wall(s) | reason | 证据 |
|---|---|---|---|---|
| m12_t10t13 | PASS | 5.24 | completed_exit_0（25 tests） | `m12_t10t13/` |
| m12_typecheck | PASS | 5.78 | completed_exit_0 | `m12_typecheck/` |
| cherry_main_f39 | PASS | 6.41 | completed_exit_0（127 tests） | `cherry_main_f39/` |
| diag_runstate | PASS | 14.15 | completed_exit_0（B 原始活动取证） | `diag_runstate/` |
| live_t10_t11_t13 | PASS | 16.24 | completed_exit_0（脚本 18/18 checks） | `live_t10_t11_t13/` |
| live_t13_root | PASS | 37.07 | completed_exit_0（脚本 7/7 checks） | `live_t13_root/` |
| m12_build | PASS | 11.56 | completed_exit_0（dist 重建） | `m12_build/` |
| m12_full（第 1 次） | FAIL | 17.40 | nonzero_exit:1（dist 未重建 → domainParity，D-T5） | `m12_full/` |
| m12_full_r2 | PASS | 16.85 | completed_exit_0（308 tests） | `m12_full_r2/` |
| cherry_rb_t10t13 | **BLOCKED** | 5.37 | `resource_rss_high`（adapter+chromium 树 ≈1037MB>1024；avail 11.6GB） | `cherry_rb_t10t13/` |
| cherry_typecheck_web | **BLOCKED** | 5.29 | `resource_rss_high`（tsgo 树 1243MB>1024；avail 10.4GB） | `cherry_typecheck_web/` |
| 批准参数 | — | — | 全部 `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "f39 runstate task: case<=120 whole<=300"` | 各 `time_wall.json` |

- 无 STALL/TIMEOUT；`BLOCKED` 均为**资源门**（非产品红），按规定**未擅自调高** rss 阈值。
- `m12_full` 第 1 次失败是测试/契约同步缺陷（D-T5），`m12_build` 后 `m12_full_r2` 308/308 PASS。
- `cherry_main_f39` 127/127 PASS（f39W2Pure 20 + sessionStreamIpc 15 + clusterActionsContract 92）。

## 4. 目标四值（最终证据）

| 目标 | 值 | 证据 |
|---|---|---|
| **T10 run-state / run incarnation** | **PASS** | `live_t10_t11_t13`：`T10_ui_run_state_running=true`、`T10_run_id_observed=true`；其余 16 checks 全 true（kernel B 重激活 / 同 session / reuse 锚点 / usageReuse / 无重复 id）。诊断样本：B `state=running`、`activity=running`、`data-run-id=run:session_1793978118441_d9mfzv4eu:1793988070116:1`；run 结束后回 `succeeded/completed` |
| **T11 跨回合可见性 / archive** | **PASS** | `live_t10_t11_t13`：turn1 origin nodes / archive scene / historyCount / origins isolated / current-turn multinode / **无 renderer exception** 全 true |
| **T13（B 级）** | **PASS** | `LIVE3_B_waiting_then_completed=true`；`panel_reopened=false` |
| **T13（root 级，新增）** | **PASS** | `live_t13_root`：root `data-state=succeeded` + `data-node-activity=waiting_children`（t=7.0~27.2s，后代 kernel busy）→ 后代结束 → root `completed`（t=33.9s）；`panel_reopened=false`；7/7 checks true；红先证 `non_tautological=true` |
| **LIVE-1/2/3** | **PASS** | 同上（reuse 投影 / 核 idle 不永久 requested / 无面板重开） |

> T13 root 场景 = 真实后台子代理（kernel `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true` 已实测），
> 父回合结束、后代仍跑；样本中 t=29.4 根短暂 running 是后台完成注入的合成回合，随后 completed，属预期。

## 5. 红先证（非恒真）

- T10 live 判据：上一轮同一探针 `adapter_runs/live_t10_t11_t13_5` 实测 **两条 run-state 判据为 FALSE（真红）**，本轮同判据 TRUE —— 红→绿真实转换（非构造恒真）。
- T13 root 判据：`live_t13_root` 内建两跑制 RED=AssertionError / GREEN=PASS，`non_tautological=true`。
- module12 纯函数/组件：`f39NodeActivity.test.ts`、`f39RunStateIncarnation.test.tsx` 均含反事实 `mustThrowAssertion`（旧 succeeded 冒充 / 自身 run 标 waiting / data-run-id 缺失 / 子孙运行中根 completed 必抛）。

## 6. 测试缺陷分类（D-T1~D-T5）

- **D-T1（判据恒真/恒假）**：无新增。T10 旧判据曾真红（上一轮），T13 root 两跑制通过；module12 反事实通过。
- **D-T2（器械/选择器/端口）**：无新增。诊断直接读 cherry 原始子树活动（`clusterSubtreeActivity`）与 DOM 双源；`children` 差分识别后台子会话正确。历史 D-T2 项沿用（`defects.json`）。
- **D-T3（fixture/环境）**：无新增。后台子代理 fixture 依赖 kernel 能力，已做前置门（`backgroundSubagents=true`）；不满足则 `BLOCKED` 而非产品红。
- **D-T4（flake/负载敏感）**：无新增；T13 root 全程 ~37s，样本稳定。
- **D-T5（stale/契约漂移）**：**命中 1 次**——新增 module12 导出后未重建 `dist`，`domainParity.r9.test.ts` 首跑 FAIL（`m12_full`）。处理：`vite build`（`m12_build`）→ `m12_full_r2` 308/308 PASS。属测试/契约同步缺陷，非产品红。

## 7. 剩余未闭合 / 需人类裁决

1. **cherry renderer-browser 定向测试 = BLOCKED(resource)**：`ClusterTreeTrigger.test.tsx` /
   `ClusterTreeReuse.r5b.test.tsx` / `R4Integration.r4.test.tsx` / `terminalFacts.r8e4.test.ts`
   在默认 1024 上限下 adapter+chromium 树 ≈1037MB（avail 11.6GB）。按规定未调高。
   **请示**：是否批准本轮将 `--rss-limit-mb` 提至 1536（或接受 module12 308 + live 证据作为通道 A/B 覆盖）。
2. **cherry web typecheck = BLOCKED(resource)**：tsgo 进程树 1243MB。**请示**同上（1536 或接受 module12 typecheck + live）。
3. **旧 terminal fact supersede 未被 live fixture 直接触发**：本轮 B 在该回合前无**活动** terminal fact
   （`data-state=succeeded` 而非 cancelled/failed）。supersede 原语由既有 `terminalFacts.r8e4` 覆盖，
   宿主接线为本轮新增（代码审阅 + 类型/实跑间接验证）；如需直接 live 证据，需要「先终止 child → 再续接」两段场景。
4. **runId 来源为 renderer 回合作用域**：`run:<sid>:<taskBlockAtMs>:1`（本回合 usage 起点），与 main
   `runIncarnations` 的终止期 id 不保证逐字相等；spec 将 `data-run-id` 锚点归 WP8-R，主进程 runId 贯通仍属该工作包残余。
5. **未宣称 f39 闭合**；`current-note.md` 未写（主线程 G2 closeout 负责）；`.trae/specs/**` 未写。

## 8. 复算 / 证据索引

- 诊断：`live/diag_runstate_results.json`（原始 `runningRuns`/`activityUnknown` 证据）。
- T10/T11/B-T13：`live/t10_t11_t13_results.json` + `adapter_runs` 对应 `stdout.log`。
- T13 root：`live/t13_root_results.json`（含 `samples` / `red_first` / `cleanup`）。
- module12：`m12_t10t13`、`m12_full_r2`、`m12_typecheck`、`m12_build`。
- cherry main：`cherry_main_f39`。
- 资源门：`cherry_rb_t10t13`、`cherry_typecheck_web`（`resources.json` / `time_wall.json`）。
