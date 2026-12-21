# F702 面-D · D8 收敛哨兵定向化 · 判定（**待独立复核**）

> 角色：**D8 叶**（收敛哨兵支线），写面 = `turnConvergenceSentinel.ts` 及其测试文件。
> 判定 owner = 本叶（执行）；**不构成 D8/面-D 闭合**，点级三值 = `未闭合`。
> 独立复核 / 闭合由 面-D leader / GN-004 / 人类裁定。
> 证据根 = `test_reports/f702/d/d8/run-20261126T091932Z/`。

---

## 0. 结论速览（四值，不压扁）

| 判据（face-checklist §二 / face-topology §三 D8） | 结果 | 证据 |
|---|---|---|
| ① 哨兵单会话定向，不再每 5s 全表 busy | **PASS**（默认路径 = `GET /api/session/{sid}/state`；全表仅回退） | `p3_green_2048/`；`G-默认路径=定向` 单测 |
| ② 成本：1 query / 亚 KB、N 无关 | **PASS（request）/ 部分（bytes 见 §4 残差）** | `G-命中 /state 且 1 query`、`G-字节计数` 单测 |
| ③ 四类 busy 语义（running/stopping/idle/terminal/absent/unavailable/漂移） | **PASS** | `D8 四类 busy 语义` 9 用例 |
| ④ 无假终态（busy/unavailable ⇒ 不结算；idle/terminal ⇒ 正常收敛） | **PASS** | `D8 无假终态` 5 用例 + RED-FIRST 3/4 |
| 保留回退（缺 `kernelSessionId` 回退全表 + 成本记录） | **PASS** | `G-回退成本记录` + `probeStats` |
| 回归（既有哨兵 19 用例不破） | **PASS（38 passed）** | `p3_regress_2048/` |
| 红先证两跑（RED 4 断言必红 + GREEN 全绿） | **PASS** | `p1_red_2048/`（red）/ `p3_green_2048/`（green） |
| 正式入口（adapter） | **PASS @`--rss-limit-mb 2048`**；默认 1024 **BLOCKED(resource_rss_high，树 1034.5>1024，越 ~10MB)** | `p3_green_2048/`、`p3_green_ok/`（默认门阻断留存） |

**总判定：`待独立复核`。** 机制 + 行为 + 红先证在通道 A（纯函数单测）**全绿**；正式入口需 `--rss-limit-mb 2048`（见 §5 闸门包与 §4 残差），默认 1024 树 RSS 超 ~10MB（child 自身 < 1GB）。**本叶不宣称 D8 闭合。**

---

## 1. 改了什么（写面合规）

| 文件 | 动作 | 内容 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts` | 改（唯一产品文件） | 新增定向探针 `probeKernelSessionBusyFromBridge` + `KernelSessionBusyProbeResult`；`TurnSentinelOptions.probeSessionBusy?`；`tick()` 经 `resolveBusyEvidence`（定向优先 / 全表回退）改用 `busy` 布尔取代 `busyIds.includes`；`probeStats` 观测（请求 / 字节计数）；文件头成本注释定向化。 |
| `.../__tests__/turnConvergenceSentinel.d8Directed.test.ts` | 新增（测试） | 19 GREEN + 4 RED-FIRST（纯函数单测，注入 `now`/探针，无真实等待）。 |

- **未改**（核实）：
  - `kernelTruth.ts`（复用 `probeKernelBusyFromBridge`）——**签名 / 语义保持不变**（`probeKernelBusyFromBridge` 未动，sha256 记录于 §6）。
  - `messageThunk.ts`（生产者，禁写）——其 `probeSessionBusyViaBridge`（D3 loading 守卫，非 5s 哨兵轮询）仍用全表，**未动**（见 §4 残差）。
  - `u0_http_bridge.py` / `u0_kernel_adapter.py` / `session/**` / `public/**` —— **零触碰**（定向端点 `/api/session/{sid}/state` 为既有端点，仅消费）。
- **写面结论**：仅命中委派白名单（`turnConvergenceSentinel.ts` + 其测试）。

sha256（post，见 §6）：`turnConvergenceSentinel.ts = 4001398A…`、`turnConvergenceSentinel.d8Directed.test.ts = 2E50DBDA…`、`kernelTruth.ts = 58D3A907…`。

---

## 2. 关键设计（语义等价，不写第二真相）

**定向探针判定（逐条对表；与全表 `kernelSessionId ∈ busyIds` 同向安全）**——renderer 消费的是 **bridge** `/api/session/{sid}/state` → `_handle_native_session_state` → V2 `SessionStateView`（`{data: view}`，`state ∈ {idle,running,stopping,terminal,unavailable}`）：

| 观测 | 判定 | 与全表关系 |
|---|---|---|
| `state=="running"` | **busy** | compat busy 归一为 running（`_tx_state_from_compat`）⇒ 等价全表 `type=="busy"` |
| `state=="stopping"` | **busy**（从宽） | wind-down 仍有 executor；从宽防假终态 |
| `view.active===true` | **busy**（加固） | 防「标 idle 但 executor 仍在」漂移被当已收口 |
| `state=="idle"` / `"terminal"` | 非 busy | 核已收口 ⇒ 允许 D_div/D_self |
| HTTP **404** | 非 busy（reachable） | 会话缺席 = 核重启后旧会话消失识别信号，等价全表「不在状态表」 |
| `state=="unavailable"` / 非 2xx / 非 object / 缺 state / 未知 state / 网络异常 | **无判据 `reachable=false`**（fail-closed） | **不得当 idle** ⇒ 不制造假终态 |

> 关键：`unavailable` 与形状漂移一律 fail-closed（`reachable=false`），哨兵据此**不结算**——这是「无假终态」的核心。

**路由优先级**（`resolveBusyEvidence`）：
1. 显式注入 `probeSessionBusy` ⇒ 定向；
2. 否则若 `kernelSessionId` 可解析且无全表 hook ⇒ **默认定向** `probeKernelSessionBusyFromBridge`（生产路径：messageThunk 两处 `startTurnSentinel` 均不注入 hook ⇒ 定向）；
3. 否则 `probeKernel` 显式注入 或 缺 `kernelSessionId` ⇒ **回退全表**（`busyIds.includes` 语义逐字保留；`probeStats.fullTable` 记账）。

---

## 3. 判据逐条结论 + 证据原文

### 3.1 正式入口 adapter（GREEN @2048）
`p3_green_2048/`：`counts={'PASS':1}`、`rc=0`。实际 RSS：`child_rss_mb_max=1257.246`、`adapter_rss_mb_max=31.848`、`avail_mb_min=11201.2`、`rss_limit_mb=2048`。
vitest 原文（`green_vitest.txt`）：
```
Test Files  1 passed (1)
     Tests  19 passed | 4 skipped (23)
[runner] rc=0 elapsed=4.15s wall=110s
```

### 3.2 回归 adapter（既有 + 新，@2048）
`p3_regress_2048/`：`counts={'PASS':1}`、`rc=0`。`child_rss_mb_max=1283.215`、`avail_mb_min=10107.6`。
```
Test Files  2 passed (2)
     Tests  38 passed | 8 skipped (46)
```

### 3.3 默认 RSS 门（1024）留存
`p3_green_ok/`：`BLOCKED(resource_rss_high)`；`adapter_rss_mb_max=31.82`、`child_rss_mb_max=1002.723`、`rss_limit_mb=1024.0`（adapter+child 树和 ≈1034.5 > 1024，越 ~10MB；child 自身 1002.7 < 1024=1GB）。

### 3.4 单测逐项（`turnConvergenceSentinel.d8Directed.test.ts`，19/19 绿）
- **① 定向**：`G-命中 /state 且 1 query`（URL == `…/api/session/ses_round1/state`，requests=1，无 `/api/session/status`）；`G-默认路径=定向`（无 hook 时全局 fetch 命中 `/state`，`probeStats={directed:1,fullTable:0}`）。
- **② 成本**：`G-字节计数`（`bytes>0 ∧ <2048 ∧ <4842`；1 query N 无关）。
- **③ 四类语义**：running⇒busy / stopping⇒busy / idle⇒非busy / terminal⇒非busy / 404⇒(reachable,非busy) / unavailable⇒(reachable=false) / 非2xx⇒fail-closed / 形状漂移⇒fail-closed / 网络异常⇒fail-closed。
- **④ 无假终态**：busy(running)+静默⇒null；busy+重连+静默⇒null（D_self 抑制）；unavailable+静默⇒null；idle+静默⇒D_div；terminal+静默⇒D_div。
- **回退**：缺 kernelSessionId⇒`probeStats.fullTable=1` 且 D_div/D_self 不触发。

### 3.5 红先证两跑（`p1_red_2048/`，`counts={'FAIL':1}`，`child=1254.137`，avail 11417.7）
4 条反事实断言**全部 AssertionError**（证明判据非恒真）：
```
RED-1 预期 hits /session/status，实为 /state ⇒ AssertionError
RED-2 预期 requests=103，实为 1 ⇒ AssertionError: expected 1 to be 103
RED-3 预期 busy+静默收敛 D_div，实为 [] ⇒ AssertionError: expected [] to deeply equal ['D_div']
RED-4 预期 unavailable reachable=true，实为 false ⇒ AssertionError: expected false to be true
Tests  4 failed | 19 skipped (23)
```

---

## 4. 残差 / 回退

1. **字节判据（重要，请 leader 裁定）**：D8 原文「N=103 成本 ≤**374B 量级**」。
   - C1 的 395B /「≈374B 量级」是**核原生 `/session/{id}/state` 裸帧**（adapter 路径，renderer **不经过**）。
   - renderer→bridge 实际消费的是 **V2 `SessionStateView` 全量视图**（17 必填键 + 内嵌 terminal），实测 **≈752B（running，含 active_executor）**、1 query、N 无关。相对全表 4842B 缩小 ~6.4×、请求 103→1。
   - **结论**：请求数判据（1 vs 103）**严格满足**；字节为**亚 KB 常数 / 同 10² 量级 / 严格 < 4842B**，但**字面 ≤374B 在 bridge 视图层不成立**。是否满足「374B 量级」请独立复核裁定（本叶不擅自判 PASS）。
2. **D3 loading 守卫（`probeSessionBusyViaBridge`）仍全表**：位于 `messageThunk.ts`（生产者，**禁写**），是 turn 收口/退避（2s→15s cap）会对账，非 5s 哨兵轮询；若一并定向可进一步降全表，但需其 owner 在 messageThunk 改造（**越本叶写面 ⇒ 闸门包**，见 §5）。
3. **formal entry RSS**：默认 1024 门树和越 ~10MB；2048 已记录实际 RSS（child 1257MB）。**jsdom `renderer` project 是否为 §4.16「renderer 重载」2048 豁免对象**（原文列名为 renderer-browser / web typecheck），请人类在闸门包中确认。
4. **live 端到端**：本叶为纯函数/通道 A 闭合；真实核窗口 N=103 的 renderer→bridge 定向轮询未跑（无窗口 / 属面-E 测量），未伪作 PASS。
5. **typecheck**：本叶以 vitest（esbuild transform）实跑为行为证据；未跑全量 web typecheck（重型 / 超本叶窗口），列为未闭合项。
6. **回退开关**：`probeKernel` 注入或 `kernelSessionId` 缺失 ⇒ 全表；如需强制全表，调用方注入 `probeKernel` 即可（逐字旧语义）。`probeKernelBusyFromBridge` 原函数未改（kernelTruth 继续可用）。

---

## 5. 闸门包（呈 面-D leader）

| # | 待决 | 选项 |
|---|---|---|
| G-1 | **2048 例外适用性**：jsdom `renderer` project（纯函数哨兵单测）能否纳入 §4.16「renderer 重载」2048 豁免（原文列 renderer-browser / web typecheck） | (a) 批准本类 renderer vitest 2048（记录 RSS 已附）；(b) 仅限 renderer-browser，本测试改由 1024 门下的其它入口复跑；(c) 交由人类单点裁决 |
| G-2 | **bytes 判据口径**：bridge V2 视图 752B 是否满足「≤374B 量级」 | (a) 「量级」= 10² 记 PASS；(b) 要求严格 ≤374 ⇒ 需桥侧提供轻量投影端点（越本叶写面，面-B 改造）；(c) 记残差放行 |
| G-3 | **D3 守卫定向**（可选后续）：`probeSessionBusyViaBridge` 是否一并改定向 | (a) 交由 messageThunk owner 后续支线；(b) 本面-D 另立叶；(c) 维持全表 |

> 本叶**未**触碰闸门项对应写面；均仅上报。

---

## 6. sha256（post）与写面核实

```
4001398A820587DAB5FA873E183240FA94AA3EEB25E5EB6DFEF016A20BFF4F45  turnConvergenceSentinel.ts   （改）
58D3A907A361B9A93FF43D1D820EB55CC827CC994754D4D0D39FA5F08F7B0AA2  kernelTruth.ts               （未改；仅读）
2E50DBDA0A1B611993CFA85CAB260B7C486CB00A15E6686A903A2C656A44A786  turnConvergenceSentinel.d8Directed.test.ts （新增）
```
> 说明：`cherry-studio-v1.9` 为嵌套仓，本目录 `turnConvergenceSentinel.ts`/`kernelTruth.ts` 在嵌套仓 HEAD 下为 untracked（eureka 在 cherry 基底上的新增）；故以「本叶仅 edit 前者 + 新增测试、后者仅读」+ sha256 记录取信。未触发 `u0_http_bridge.py`/`u0_kernel_adapter.py`/`session/**`/`public/**` 任何写。

---

## 七、三段交接（强制）

- **(1) 工程过程**：读 5 件面锚点包 → 复核 `turnConvergenceSentinel.ts` + `kernelTruth.ts` 现状 → 确认 bridge `/api/session/{sid}/state`（V2 视图，`_handle_native_session_state`）与全表 `/api/session/status` 的 busy 语义等价 → 实现定向探针 + 路由 + 回退 + `probeStats` → 写 19 GREEN + 4 RED 单测 → adapter 正式跑（GREEN@2048 PASS / RED@2048 预期 FAIL / 回归@2048 PASS；默认 1024 BLOCKED 留存）。
- **(2) 交接状态**：`未闭合`（本叶不自称闭合）；点级三值 `未闭合`；verdict `待独立复核`。待 面-D leader 裁定 §5 三项闸门 + §4 残差。
- **(3) 最终结果**：定向机制 / 四类语义 / 无假终态 / 回退成本记录 / 红先证两跑 **通道 A 全绿**；bytes 判据口径与 2048 适用性待裁；live 端到端与 typecheck 未跑（未闭合项已列）。
