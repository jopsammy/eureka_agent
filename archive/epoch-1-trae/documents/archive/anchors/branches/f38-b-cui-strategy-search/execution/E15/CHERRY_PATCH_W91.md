# E15 · CHERRY_PATCH_W91 — UI 回滚携带 allow_partial + Electron 代理门控

> **角色**：中层 W91（Cherry 写面：仅本任务两处；共享核/桥只读、不重启）。
> **逐节点召回**：`G0-zero-mask-meta-discipline-ritual`（lelouch）＋ `M4-ringofamphoreus`（翁法罗斯之环）＋ `cross-branch-coordination`（TSL/石心十人）。
> **判定口径**：四值 `PASS / FAIL / BLOCKED / UNDECIDABLE`；**不宣称闭合**。
> **证据根**：`test_reports/f38/f38b_w91_cherry/20261202T055522Z/`
> **实例**：offset **233** · `EUREKA_ISOLATION=full` · private kernel 23569 / bridge 9003 / HSG 9012 · vite 5406 / cdp 9566 / api 23566(+23567)。共享 23336/8770/8779 全程 **BUSY（dev-231 人类 trial）且未触碰/未重启**。
> **时间**：2026-12-02 14:04–14:13（+08:00）。

---

## §1 补丁 A：UI 人类手动撤销携带 `allow_partial`（+ `actor=human`）

### 1.1 语义定位（承 W90）
- 安全闸门 `_safe`：仅 `coverage=="complete"` 或 `partial ∧ allow_partial ∧ actor=="human"` 放行（`modules/模块3_控制面闸门/undo_semantics/compiler.py:411-417`；`allow_partial=true` 强制 `actor=human`：`:203-204`）。
- 真实 partial 检查点（W90 实测）→ UI 默认 `allow_partial=false` 恒 `no_safe_checkpoint`。本补丁**只**让人类手动点击路径携带 `allow_partial=true`，**不弱化** `_safe`、**不动** `buildUrslUndoIntent` 默认（自动化/agent 路径仍 `false`）。

### 1.2 最小 diff
`cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts`（新增两个人类专用 helper，`:864-885`）：
```ts
export function humanTurnUndoOptions(extra?: Partial<UrslUndoOptions>): UrslUndoOptions {
  return { ...extra, scope: { kind: 'turn', ref: null, paths: null }, allowPartial: true }
}
export function humanCheckpointUndoOptions(ref: UrslCheckpointRef, extra?: Partial<UrslUndoOptions>): UrslUndoOptions {
  return { ...extra, scope: { kind: 'checkpoint', ref, paths: null }, allowPartial: true }
}
```
`cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx`（导入 `:23-24`；三处人类点击点）：
```ts
// 撤销本回合（:562）
onClick: run(humanTurnUndoOptions(), t('messageMenubar.eureka.undo.turn'))
// 撤销本回合（抢占，:594）
onClick: run(humanTurnUndoOptions({ priority: 'preempt' as UrslPriority }), ...)
// 撤销到检查点（:895，对话框提交）
await runUrslAction(() => urslActions.undo(humanCheckpointUndoOptions({ seq, root })))
```
- `actor=human` 由 `buildUrslUndoIntent` 既有硬编码（`:845`）保证；helper 的 `scope`/`allowPartial` 在 `...extra` 之后强制，**不可被 extra 覆盖为 false**（单测已钉）。
- **未生效面**：`action` / `selection` / `recovery` / 自动化 `callUrslUndo` 默认路径均不带 `allow_partial`。

## §2 补丁 B：Electron 主进程系统代理门控

### 2.1 语义定位（承 W89 §2.2）
Windows Chromium/Electron 的 `fetch` 走**系统代理**、不读 `NO_PROXY`；死系统代理 `127.0.0.1:7890` 使主进程连本机桥 `net::ERR_PROXY_CONNECTION_FAILED` → madoka 同步失败 → undo 503。**只做门控，不默认关闭代理**。

### 2.2 最小 diff
新增 `cherry-studio-v1.9/src/main/utils/proxyGate.ts`（15 行，纯函数、无 electron 依赖）：
```ts
export function shouldDisableSystemProxy(env: Record<string, string | undefined>): boolean {
  if (env.EUREKA_NO_PROXY === '1') return true
  const noProxy = env.NO_PROXY ?? env.no_proxy ?? ''
  if (!noProxy) return false
  return noProxy.split(/[,\s]+/).map((t) => t.trim()).some((t) => t === '*')
}
```
`cherry-studio-v1.9/src/main/index.ts`（导入 `:64`；`app` ready 前 `:86-92`）：
```ts
// W91 补丁 B（2026-12-02）：系统代理门控（仅显式声明时绕过，不默认关闭）。
if (shouldDisableSystemProxy(process.env)) {
  app.commandLine.appendSwitch('no-proxy-server')
}
```
- 触发：`EUREKA_NO_PROXY=1` 或 `NO_PROXY`/`no_proxy` 含通配 token `*`；普通 `NO_PROXY=localhost,127.0.0.1` **不触发**（不影响正常网络）。

## §3 红先证（两跑制，`W91_PATCH_A_RED=1` / `W91_PATCH_B_RED=1`）

| 补丁 | GREEN（正向） | RED（反事实，期望失败） |
|---|---|---|
| A | `patchA_renderer.out.txt` **7 passed**（human turn/checkpoint → allow_partial=true & actor=human；agent 默认 → false；extra 不可覆盖） | `patchA_renderer_RED.out.txt` **2 failed**：`expected false to be true`（human 未带 allow_partial）+ `expected true to be false`（agent 被误带 allow_partial） |
| B | `patchB_main.out.txt` **6 passed**（未设 env→false；`*`/`EUREKA_NO_PROXY=1`→true；普通列表→false） | `patchB_main_RED.out.txt` **1 failed**：`expected false to be true`（未设 env 却被强制 no-proxy） |

复算：`python run_tests.py`（GREEN）／`python run_red.py`（RED）；结果 `tests_result.json` / `tests_red_result.json`。

## §4 typecheck（L0-e）

`typecheck_web.out.txt` / `typecheck_node.out.txt`：rc=2，但 **4 web + 1 node 错误全部在无关既有文件**（`src/main/services/idepanel/traceAggregator.ts`、`SemGui*/*.f702.test.tsx`），**W91 触碰的 4 个文件零错误**（grep `useMessageOperations|MessageMenubar|proxyGate|main/index` 无命中）。判定：**W91 未引入新类型错误**（既有错误非本支线，不掩盖）。

## §5 真实 UI 验证（两回合含写 → UI 点击撤销到检查点）

驱动：真实 Cherry Electron（CDP 9566），真实 provider `deepseek-flash`，写目标 `sandbox/undo_turn_e2e/f38_w91/probe{A,B}.txt`（内核 eureka 白名单内）。boot 64.07s ready。

| # | 项 | 结果 | 证据 |
|---|---|---|---|
| ① | Patch B：UI 主进程可达本机桥（死代理绕过） | **PASS** | `state_before` bridgeBaseURL=`http://127.0.0.1:9003`；UI 点开关后 `madoka_enabled_setting=true` / `state=eureka`（~1s，`state_after_switch`）；undo 非 503 |
| ② | 回合 1 写工具（probeA） | **PASS** | `turn1.written=true`，3.6s；文件 `W91A_141012` |
| ③ | 回合 2 写工具（probeB） | **PASS** | `turn2.written=true`，2.0s；DOM 见「写入/已完成」 |
| ④ | 检查点产生 | **PASS** | `checkpoints.jsonl` 2 条：seq1 `turn:…:1`、seq2 `turn:…:2`，均 `coverage=partial`、`decision_rule=window_close` |
| ⑤ | UI 点击「撤销到检查点」→ **applied 非空** | **PASS** | 对话框填 seq=1/root=`2c8be66e…` → OK → receipt：`状态: applied`、`覆盖度: complete`、`目标检查点 #1 (partial)`、`已应用 (1)`、`冲突: 0 · 跳过: 0` |
| ⑥ | 目标文件回滚 + 邻居不动 | **PASS** | `probeB.txt` **已删除**（`B_exists=false`）；`probeA.txt` **保留** `W91A_141012`（`A_exists=true`） |
| ⑦ | 前端 receipt 一致 | **PASS** | DOM `[data-eureka-undo-receipt]` present & visible；`data-eureka-undo-verdict=partial`；文本列出 applied=`sandbox/undo_turn_e2e/f38_w91/probeB.txt` |
| ⑧ | 无错误弹窗/blocked | **PASS** | `blocked_present=false`；receipt 正常渲染，无崩溃 |

**核心结论**：两补丁合起来打通了 W90 遗留的最后一环——**真实 UI 点击 → allow_partial(human) → 编译器 `_safe` 放行 partial → `ControlServer` 执行 → applied 删除 probeB、probeA 不动、receipt 一致**。这不是离线复算，是真实 Electron UI + 真实桥/核。

## §6 清理与边界

| 项 | 结果 |
|---|---|
| `start_dev.py --stop`（offset 233, full） | `stop_rc=0`，11.0s，`state=stopped`，`ports_released=true` |
| 本实例 7 端口 5406/9566/23566/23567/23569/9003/9012 | **全 FREE** |
| 共享 23336/8770/8779 | **全程 BUSY（dev-231 人类 trial），未触碰/未重启** |
| 非自身 PID | 未杀 |

## §7 残差（诚实三值，不宣称闭合）

- **已确认**：两补丁红先证成立；真实 UI 两回合写 + UI 撤销到检查点 **applied**（probeB 回滚、probeA 不动、receipt 一致）；Patch B 使 UI↔桥同步恢复（madoka chatbox→eureka）。
- **既有非本支线**：typecheck 4 web + 1 node 错误在 `traceAggregator.ts` / `SemGui*.f702.test.tsx`（非 W91 文件）。
- **范围限制**：本次撤销目标是 partial 检查点（设计上即 partial 分类）；`complete` 检查点路径未单独重跑（既有 `_safe` complete 分支不变）。`EUREKA_NO_PROXY` 为新增 env，生产默认不设（不改变正常代理行为）。
- **不宣称**：技术全绿 / 阶段闭合 / 产品可用。真实 UI 验证基于 offset 233 私有 full 栈（共享面未触碰）。

## §8 复算入口

```
python test_reports/f38/f38b_w91_cherry/20261202T055522Z/run_tests.py      # §3 GREEN
python test_reports/f38/f38b_w91_cherry/20261202T055522Z/run_red.py        # §3 RED
python test_reports/f38/f38b_w91_cherry/20261202T055522Z/run_typecheck.py  # §4
python test_reports/f38/f38b_w91_cherry/20261202T055522Z/w91_boot.py       # §5 boot（已 stop）
python test_reports/f38/f38b_w91_cherry/20261202T055522Z/w91_ui.py         # §5 两回合写
python test_reports/f38/f38b_w91_cherry/20261202T055522Z/w91_undo.py       # §5 UI 撤销
python test_reports/f38/f38b_w91_cherry/20261202T055522Z/w91_stop.py       # §6
```

## §9 台账

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W91 中层） | —（直接执行，未起 subagent） | `当前不可判定`（本会话未见自身 `task` 工具返回的 `ses_…`；按 `rules-7-a §四` 记不可判定，由拉起方捕获回填） | 本文件 + 两补丁 + 测试 + 证据 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（单中层内联收口） | — | N/A |
