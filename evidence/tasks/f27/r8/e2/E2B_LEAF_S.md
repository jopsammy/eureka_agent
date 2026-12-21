# R8 叶 S（subtree 终止全停）证据卷

> 范围：只闭合 `terminateClusterNode(sessionId,'subtree')` 的「target + 全部后代（registry + kernel-only 两腿）busy=false / affected 完整」。
> **不宣称** R8 / T3 / 全闭合；不重启 dev、不杀共享核桥、不跑长 live、不碰 `public/`、不改 terminalFacts/详情。
> 运行日期：2026-10-26。原 E2 修复（pre-stop busy）保留，本卷为 E2b 续接补充（含 GN-004 CAUTION-PASS 后补项）。

## 1. 改动文件

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | ① 停止前冻结 `targetKernelSessionId` 并随 scope 传入；② `stopSessionCascade` 优先用冻结核 id（不再依赖停止后映射）；③ subtree 语义下 busyTruth 不可达仍枚举 kernel 腿；④ preBusy 不可达且为 subtree ⇒ 停止面保守全停；⑤ registry/kernel 两腿按核 id Set 去重；⑥ registry 子停止 unknown + 冻结核 id ⇒ 兜底直停；⑦ 保守面排除 already-succeeded；⑧ affected 同核去重；⑨ 空串核 id 归一；⑩ inflight 强/弱 scope 感知复用（强遇弱 await 后补跑） |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts` | 新增 R8-E2b①~⑩（三轮先红：①~③ / ⑥~⑧ / ⑨~⑩），每案含器械自检 + 反事实红先证；afterEach 还原 env |
| `.trae/documents/20261026_模块0_R8E2子树终止完整性.md` | 追加 §五 R8-E2b 缺口/方案/结果 |

渲染层 `useClusterTreeActions.ts` **未改**：E2 已实现「按 record.affected 全集 driveTo + 事件/留痕」，本叶保证 affected 输入面完整即可。

## 2. 缺陷与归因（修前）

| # | 缺陷 | 修前位置 | 后果 | 处置 |
|---|---|---|---|---|
| 1 | busyTruth 不可达时 kernel 腿整体跳过 | `EurekaAgentService.ts` 修前 `if (mainKernelSessionId && busyIds !== null)` | tree 外（无 cherry 登记）后代不停，核侧仍 busy | 已修（E2b①） |
| 2 | preBusy 不可达时停止面退化回「当前 busy」 | 修前 `stopFace = busyFace(id) \|\| preBusy?.has(id)` | target abort 触发核原生子树级联后后代 idle ⇒ 不进停止面 ⇒ `affected=[]` | 已修（E2b②） |
| 3 | kernel 腿依赖 target 停止后的映射重解析 | 修前 `mainKernelSessionId = getKernelSessionMapping(cherrySessionId)`（在 target 停止之后） | 映射瞬时失败/改写 ⇒ 整腿跳过 | 已修（E2b③） |
| 4 | 两腿去重非 Set 化 / registry 同核无去重 | 修前 `!registryKernelIds.includes(id)` | 重复 abort / affected 重复 | 已修（E2b④⑧） |
| 5 | 子代停止依赖停止后重解析映射（GN-004 O-1） | `stopGovernanceChild` → `resolveGovernanceChildId` | 映射失效 ⇒ fail-close unknown ⇒ 两腿皆不覆盖 | 已修（E2b⑦ 兜底直停） |
| 6 | 保守面把已完成子计入 affected（GN-004 O-2） | `AFFECTED_OUTCOME_STATES` 含 succeeded | UI 将已完成后代误标 cancelled | 已修（E2b⑥ excludeSucceeded） |
| 7 | 空串核 id 绕过 null 语义（GN-004 O-6） | `?? null` | 静默跳 kernel 腿且无 warn | 已修（trim 归一） |

修后锚点（当前行）：`EurekaAgentService.ts:5445-5462`（冻结 target 核 id / 空串归一）、`:5823-5862`（kernel 腿枚举/去重/停止面）、`:5891-5925`（registry 停止 + 冻结核 id 兜底）、`:5264-5330`（affected 过滤）、`:5800-5815`（registry 去重）。

## 3. 红先证（两轮，均先于对应修复）

命令（Python subprocess → `node.exe`，hidden window，单次 <5min）：

```
python -X utf8 run_pnpm.py exec vitest run --project main \
  src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts --reporter=basic
```

### 3.1 轮 1（E2b①~⑤）

- 结果：`Tests 3 failed | 35 passed (38)`，RC=1。
- 原始输出：`test_reports/f27/r8/e2/red_e2b_run1.txt`
- 失败原文（三案各对应一缺口）：
  1. `R8-E2b① ... 自检：busy 观测发生（>=3）: expected 2 to be greater than or equal to 3`（kernel 腿未执行）
  2. `R8-E2b② ... preBusy 不可达 ⇒ 保守全停 ... expected [ 'kern_r8e2b2_a' ] to deeply equal ArrayContaining`（后代未停）
  3. `R8-E2b③ ... kernel 腿不得依赖 target 停止后的映射重解析: expected false to be true`（kernel-only 未中断）

### 3.2 轮 2（GN-004 补项 ⑥~⑧）

- 结果：`Tests 3 failed | 5 passed | 33 skipped (41)`（`-t R8-E2b` 子集），RC=1。
- 原始输出：`test_reports/f27/r8/e2/red_e2b_run2.txt`
- 失败原文：
  1. `E2b⑥ 已完成（succeeded）后代不得被记入人类终止 affected: expected [ 'r8e2b6_b', 'r8e2b6_c' ] to deeply equal [ 'r8e2b6_c' ]`
  2. `E2b⑦ 子代映射失效时必须以冻结核 id 兜底直停: expected false to be true`
  3. `E2b⑧ 同核多 cherry 行只保留首项: expected [ 'r8e2b8_x', 'r8e2b8_y' ] to deeply equal [ 'r8e2b8_x' ]`

器械自检：每案先断言「观测动作确实发生」（status 调用数、stopSpy 目标集、interrupt URL 集、auditLog），未命中才判产品红。每案末尾保留反事实断言 `expect(() => expect(旧形态)).toThrow()`。

### 3.3 轮 3（GN-004 O-3 补项 ⑨）

- 结果：`Tests 1 failed | 41 skipped (42)`（`-t R8-E2b⑨`），RC=1。
- 原始输出：`test_reports/f27/r8/e2/red_e2b_run3.txt`
- 失败原文：`E2b⑨ 在途复用：第二路必须拿到同一真实 outcomes（旧实现返回空）: expected [] to deeply equal [ {…}, {…} ]`
- 自检：先等待 10ms 确保第一路确实进入在途；否则不判红。

### 3.4 轮 4（GN-004 O-11 补项 ⑩）

- 结果：`Tests 1 failed | 42 skipped (43)`（`-t R8-E2b⑩`），RC=1。
- 原始输出：`test_reports/f27/r8/e2/red_e2b_run4.txt`
- 失败原文：`E2b⑩ 强 scope 必须补跑自己的停止面: expected [] to deeply equal ArrayContaining{…}`
- 结构：弱级联（abort 路）先阻塞在 busy 快照；强 scope（frozen+preBusy）到达时若直接复用弱 run，则拿到空 outcomes/children ⇒ 后代不停。

## 4. 修后 GREEN + 回归

| 范围 | 结果 | 证据 |
|---|---|---|
| f27ClusterActions（含 E2 原案 + E2b①~⑩） | **43/43 passed**，RC=0 | `green_e2b_run4.txt`（轮 3：42/42；轮 2：41/41；轮 1：38/38） |
| 相关主进程回归（f27 / e1e2 / c13ShortCircuit / m13AbortTerminal / terminalFrame / sessionStreamIpc.f27 / F34EMainActionServer） | **7 files / 111 tests passed**，RC=0 | `regression_e2b_run4.txt`（轮 3：110/110；轮 2：109/109；轮 1：106/106） |
| `pnpm run typecheck:node` | RC=0（0 错误） | 终端输出 |

覆盖矩阵：

| 要求 | 用例 | 断言 |
|---|---|---|
| target 先停 + 后代 actor 合法祖先 | 原 R8-E2 / E2b⑤ | stopSpy 目标 + `sessionRelay.auditLog` actor=root |
| busyTruth 不可达 + kernel-only | E2b① | kernel 树枚举、interrupt 命中 kernel-only、busy 轮询 idle 确证 |
| preBusy 不可达 + native cascade 已 idle | E2b② | target+b+c 全停、affected=[b,c] |
| target 映射停止后失效 | E2b③ | 冻结核 id 使 kernel-only 仍中断 |
| 两腿去重 | E2b④ | registry 子 stop 恰 1 次、无重复 interrupt |
| 中途单子失败 | E2b⑤ | 失败子 error 排除、其他子照停、affected 只含确证 |
| 子代映射停止后失效 | E2b⑦ | 冻结核 id 兜底直停 + idle 确证 + affected 含该子 |
| 已完成子不误标 | E2b⑥ | 保守面 succeeded 不进 affected |
| registry 同核多 cherry | E2b⑧ | 只停一次、affected 只留首项 |
| 同 target 并发级联 | E2b⑨ | 第二路复用进行中 report（不再返回空 outcomes） |
| 强/弱 scope 并发 | E2b⑩ | 强 scope 不复用弱空 report；await 后补跑并拿到完整停止面 |
| 无映射 | 原 P1-4「无核映射的已登记后代排除」 | 不伪造 affected（回归保持绿） |
| target 不含 affected | 原 P1-4 node=[] / F3-β | affected 仅后代 |

## 5. 残余与边界

- **真实 live 未执行**（按叶纪律：需主线程统一重启 dev 后补；本叶未重启/未杀共享核桥）。
- GN-004 观察项状态：O-1/O-2/O-3/O-4/O-6/O-9/O-10/O-11 **已在本叶处置**；保留残余：**O-5（kernel 腿单子失败无专案）**、**O-7（coordinator.stop 被整体替身，真实确认闭环/事件级未覆盖）**、**O-8（核列表有界部分集）**、**O-6 legacy 回退分支（无 scope 的 `?? null`）**、**O-13/O-14（兜底直停不 settle 协调器 / 每子 2s 上界）**、**O-15（weak 先停该子的序下 lifecycle=failed vs record=cancelled）**、**O-16（强遇强复用，第二份冻结快照不消费）**、**O-17（强等弱 + 自成一遍的延迟上界）**。均交上级/人类裁定。
- 保守全停分支（`preBusy=null` 且 subtree）会 abort「终止前可能已 idle」的后代；succeeded 已排除，但 idle→unknown 仍可能不在 affected（无证据可确证，不夸大）。
- kernel-only 后代无 cherry 映射 ⇒ 不进 `affected`（不伪造），仅核侧停止 + `report.tree/outcomes` 留痕；UI 本无该节点。
- 未改 `affectedFromOutcomes` 的默认语义（仅在 `excludeSucceeded` 时排除 succeeded）；未新增契约字段、未触碰 `public/`。
- 兜底直停与 kernel 腿同源（interrupt + idle 确证），仅在 registry 子停止落 unknown 且冻结核 id 在场时触发；unknown 仍可能因桥/核不可达保留。

## 6. 真实 live 复测建议（交主线程）

重启 dev 后复用 `test_reports/f27/r8/e2/live_e2_subtree.py --phase post --mode ui`（≤5min、`live_lock('E2')`、只连本实例 CDP）：

1. 构造 root→middle→grand（grand 跑长任务），对 middle 终止 scope=subtree；
2. 独立反查核侧 busy：middle + grand 均 `busy=false`；
3. 主进程日志 `f27 WP-D subtree cascade completed` 的 `children/outcomes/affected` 含 middle 后代；
4. 渲染层 grand node=cancelled、terminal fact 存在、`eureka:cluster-terminal` 每 id 恰一次；
5. 加测 kernel-only：直连核建 parentID 子会话（无 cherry 登记）→ 终止后同样 idle（需主线程授权 live 构造）。

## 7. GN-004（叶范围）

- task_id：`ses_e88d33cf4ffeC4ln5Avyrr2fds`（subagent_type=GN-004）。
- 结论：**警示放行（CAUTION-PASS）**，无阻断 / 无 SOFT_BLOCK；最终独立复跑 43/43、111/111、typecheck RC=0（首轮为 38/38、106/106）。
- 观察项处置：O-1（子代映射）→ E2b⑦；O-2（已完成误标）→ E2b⑥；O-3（inflight 空 report）→ Map 复用 + E2b⑨；O-4（同核去重）→ E2b⑧；O-6（空串）→ trim 归一；O-9（本文引用/计数）→ 本节；O-10（env 还原）→ afterEach；**O-11（强 scope 复用弱 run）→ scope 感知复用 + E2b⑩**。
- 处置后复跑：43/43、111/111、typecheck RC=0；O-1~O-4/O-6/O-9/O-10/O-11 关闭。
- 保留残余：O-5 / O-7 / O-8 / O-6 legacy / O-13 / O-14 / O-15 / O-16 / O-17（见 §5）；**live 全链路仍未闭合**。
- GN-004 未独立复现的红项：仓库无 git 提交，修前形态无法以 diff 回滚复跑；以原始 red 输出 + 修前路径对应 + mtime 时序判定自洽。
