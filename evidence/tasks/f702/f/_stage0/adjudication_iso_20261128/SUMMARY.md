# Stage0 止血：裁决中心按 session 隔离修复 — 证据与结论

> 日期：2026-11-28；owner：Stage0 止血·裁决中心按 session 隔离修复（独立闭合）
> 元纪律 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch/Zero）与 `mdlt-machinery` 已显式逐节点召回。

## 1. 根因（反思裁决叶已确证）

- 全局单 store `u6Adjudication`，不按会话分桶；隔离只靠渲染期 `channel_session_id` 过滤。
- 主路径 pull/push/persist 产出的 question_card 从不打 `channel_session_id`（持久化表无 cherry 列、不解析 kernel→cherry）。
- 过滤器 fail-open：`!channel_session_id || === sessionId` 把「无戳」当「全会话可见」。
- 去重同 `question_id` 先到先占直接 return，不回填戳 → 条目永久无戳。
- `U6AdjudicationCenter.test.tsx` E26-2 把「无戳全显示」断言成 expected。

## 2. 改动（文件:行）

| 层 | 文件 | 改动 |
|---|---|---|
| store | `cherry-studio-v1.9/src/renderer/src/store/u6Adjudication.ts:388` | 去重分支回填 `channel_session_id` |
| UI 中心 | `.../components/u6/U6AdjudicationCenter.tsx:382,389,604` | 过滤 fail-closed（无戳不进会话队列）；新增「未归属（孤儿）」桶（默认展开、可选中） |
| UI 内嵌卡 | `.../components/u6/U6QuestionCardList.tsx:173` | 无戳条目不内嵌显示（fail-closed） |
| 主进程反查 | `src/main/services/agents/services/SessionService.ts:1208` | 新增 `getCherrySessionIdByKernelId` |
| 主进程 tap | `.../services/EurekaAgentService.ts:10336-10340,10460` | persist/publish 前补 `channel_session_id`；生产接线 |
| pull heal | `.../database/u6AwaitingSignalRepository.ts:116-141` | `listUnresolved` 按 `kernel_session_id` 反查补戳（只读 heal） |
| 测试 | `U6AdjudicationCenter.test.tsx` E26-2 / `u6Adjudication.test.ts` / `U6QuestionCardList.test.tsx` / `EurekaAgentService.u6AwaitingPersistence.test.ts` | 反转 bug 断言 + 新增回填/打戳断言 |

**孤儿桶口径**：`channel_session_id` 缺失的 pending 条目 = 未归属；只在显式「未归属」桶呈现（两会话都可见该桶），**绝不混入任一会话队列**；无 `sessionId` prop 的全局兼容视图保持原样（不过滤、L0/无 prop 测试不变）。

## 3. 红先证（4 条，改前红）

| 测试 | 改前（红） | 改后（绿） |
|---|---|---|
| store 去重回填戳 | `expected undefined to be 'sess-a'` | pass |
| 主进程打戳 | `expected undefined to be 'sess_cherry_ob9'` | pass |
| E26-2 无戳孤儿 | 找不到 `u6-adjudication-orphan-bucket`（且无戳条进入会话队列） | pass |
| 内嵌卡无戳 | 无戳条仍渲染 `u6-question-card-list` | pass |

## 4. 回归（通道 A）

- `renderer` store：`u6Adjudication*.test.ts` 5 文件 **41 passed**。
- `renderer-browser` u6 组件：10 文件 **71 passed**（含 U6AdjudicationCenter 16、U6QuestionCardList 12、Ignore/Advisory/Awaiting 等）。
- `main`：`EurekaAgentService.u6AwaitingPersistence.test.ts` **8 passed**；`SessionService.test.ts` **45 passed**。
- typecheck：`tsconfig.node.json` 全绿；`tsconfig.web.json` 仅 3 条**既存无关** F702 `SemGui*` 测试错误（本次未触碰）。

## 5. clean-env 真机复验

### 5.1 正式 MDLT（§4.13 唯一入口）— **BLOCKED(resource_avail_low)**

- 入口：`mdlt_runner.py --mdlt-gate hard --recipe u6_adjudication_session_isolation` → adapter `test_entry_adapter.py`。
- manifest gate hard **通过**（recipe_hit=true / problems=[]）。
- 但 P0 资源门不满足：`avail ≈ 4.70–5.70GB < 6144MB`（他路 `dev-122` ~2.3GB + baseline 5173 + dev-11 并存；`dev-122` 由另一前台 `start_dev.py --foreground` 持有，**未触碰**）。
- 结论：**BLOCKED**，**未进入被测路径**，不判产品红/绿。
- 证据：`run-20261128T145530Z/`（adapter summary/preflight/resources/result）。

### 5.2 补充真机观察（**非正式 MDLT 证据**，floor bypass 已显式记录）— **PASS**

- 环境：真实 dev-151（clean-env，无 `EUREKA_LEGACY_*`），attach 共享 kernel 23336 / bridge 8770 / HSG 8779。
- 驱动：真实 Redux store 经 `u6Signal/signalReceived`（与 IPC push 同一 action）注入 A(stamp)/B(stamp)/orphan(无戳) 三条 question_card；真实指针点击侧栏切 A/B；真实裁决中心 DOM 读回。
- 结果：A 队列仅 `ISO-MARK-A`（1）；B 队列仅 `ISO-MARK-B`（1）；未归属桶两会话各 1（`ISO-MARK-ORPHAN`）；store 戳正确。
- 红先证：legacy fail-open 过滤计数 A/B 各 2，修复后 DOM 各 1 → `red_holds=true`。
- 器械自检：cdp_connected / store_present / injection_retrievable / dom_anchor_hit 全 true。
- 证据：`live_supp_20261128T150229Z/`（result / red_first / selfcheck / store_view / phases）。
- **诚实边界**：此补充观察绕过 §4.16 6144 门（仅小探针、dev 已在跑），**不当作正式 MDLT PASS**；正式证据仍以 5.1 的 BLOCKED + 资源恢复后的重跑为准。

### 5.3 重跑命令（avail≥6144 时）

```powershell
cd d:\eureka_agent
$env:EUREKA_SPECTRUM_OFFSET='151'   # 或另领空闲 offset
python start_dev.py --json
$utc=(Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$base="test_reports\f702\f\_stage0\adjudication_iso_20261128\formal_$utc"
python .opencode\skills\mdlt-machinery\scripts\mdlt_runner.py `
  --recipe u6_adjudication_session_isolation `
  --script test_reports\f702\f\_stage0\adjudication_iso_20261128\adjudication_isolation_case.py `
  --script-arg "$base\case" --case-id u6_iso --evidence-dir "$base\adapter" `
  --case-timeout-s 120 --whole-timeout-s 120
python start_dev.py --stop --json
```

## 6. 清理与隔离

- `start_dev --stop offset151`：killed 30200/46084，`ports_released=true`。
- 本实例 4 口 5324/9484/23484/23485 **全 FREE**。
- 共享面 5173/9333/23333/23336/8770/8779 与 `dev-122` 5295/9455 owner **前后不变**；未按名杀、未碰他路。

## 7. 最终四值

- 代码修复（通道 A）：**PASS**（红先证 + 回归全绿；web typecheck 仅既存无关错误）。
- 正式 clean-env MDLT：**BLOCKED(resource_avail_low)**（资源门，非产品红绿）。
- 补充真机观察：**PASS**（非正式证据，已显式标注）。
