# P5 B_render 性能收口报告（dev-77，2026-11-21）

> 角色：P5 B_render 收口 lead。纪律：G0（lelouch）→ popper-sword / popper-sword-coding → mdlt-machinery；
> F40 唯一入口；`--mdlt-gate hard`；四值；真实指针；不改 kernel/bridge/public/current-note；只改 renderer / module12 / harness。
> 证据根：`test_reports/f701a/p5_b_render/`（`diag1..diag6-*` 分解探路；`final/samples.jsonl` = 收口样本）。

## 0. 一句话结论

- **P5 KPI 仍 FAIL**：`D_total` n=22，p50 **424.7ms** / p95 **7360.1ms**（阈值 300；target p50/p95 均未达）。
- **但分解把责任劈清了**：`B_render`（renderer）p50 **242.9ms（<300）**、p95 790.2（13/22 <300，尾部仍在 renderer）；`A_main`（main 侧）p50 131.2、**p95 6945ms**（4 个 1.3–15.4s 离群）——**D 的 p95 由 A_main 离群单方面决定，renderer 无法修**。
- 已交付 4 项 renderer/module12 优化（见 §3），其中 3 项为真收益；1 项（帧路径合帧）A/B 变差已回退为默认 inline（保留显式开关）。

## 1. B_render 分解（取证，不猜）

只读仪表（新增 `--render-decomp`）：F02 marks（`evt/store_pre/store_post/commit/paint`）+ 既有阶段 marks（`handle/render_start/label_start/label_end/label_layout/iso_layout`）+ LongTask + LoAF + DOM mutation 分桶 + CDP CPU profile；每样本 target 归键。

### 1.1 段占比（仪器化样本，`diag1..diag6`，n≈10）

| 段 | p50 量级 | 含义 |
|---|---|---|
| `delivery = t_evt − t_main` | **145–216ms**（尾部 412） | 主进程 `confirmedAt` → renderer 收到终态帧/事件 |
| `store = store_post − t_evt` | 0.2–0.7ms | 事实写入（非瓶颈） |
| `react = commit − store_post` | **45–175ms** | facts 触发的 React 提交 |
| `t_ui − commit` | +1–2ms | MutationObserver flip 与 commit 同步 |

### 1.2 时间轴（`diag6`，相对 confirm click；典型）
```
click 0
 └ handle 66.7   ← 终态帧到达（subagentTerminal）
 └ render_start 73.7 / label_end 91.8
 └ label_layout 206.5     ← LabelLayer useLayoutEffect 强制整面板首帧布局（≈115ms）
 └ iso_layout 226.3
 └ evt 271.5              ← eureka:cluster-terminal 处理（= delivery 结束）
 └ commit 429.0           ← facts 提交（≈157ms）
 └ vm 447.9 / paint 630.6 / canvas_layout 1177
```
DOM 分桶（窗口内）：message 区 **81–153 added + 79–151 removed**（聊天消息 DOM 重建）；cluster-panel 105–125 attribute；profile：`(program)` 57–63%、`react.createElement` 8–11% + `jsxDEV` 7–9%、`getBoundingClientRect`、`dynamicCSS/findStyles` —— 成本是「大范围 React 提交 + 样式/布局」，无单一算法热点。

### 1.3 根因（file:line）
1. `LabelLayer.tsx` follow-measure（原 `:816-830`）：逐元素 `getBoundingClientRect()` 后立即写 `dataset.followError` ⇒ 读-写交错 N 次强制回流；且发生在 commit 内 ⇒ 阻塞后续 IPC/事件（delivery 大头）。
2. `subagentTerminal.handleSubagentTerminal` 的帧路径（`~:254-390`）：`updateOneBlock`（聊天块）+ registry → 聊天/面板大提交；`bridgeTerminalFrameFact` 只 enqueue 不 flush ⇒ 事件排在其后。
3. `useClusterTreeActions.applyTerminalRecordToRenderer`（`:345-404` 原序）：父块 dispatch 在事件前，且 facts 再触发一次 panel 提交 ⇒ **同一终态两次大提交**。
4. **A_main 尾部（main 侧）**：4 例 1.3–15.4s（D 2285/2118/7360/17595），远超 kernel interrupt（bridge `kernel_timing.a_main_kernel_ms` ≈19ms）；同窗 `preflight:bridge_up` 曾闪断一次（f10 BLOCKED）⇒ 主进程/桥/kernel guardian 抖动。renderer 侧不可修。

## 2. 修复与 A/B

运行期开关（可回滚）：
- `__eureka_terminal_block_mode`：record 路径 `inline|after-facts|deferred`（默认 deferred）。
- `__eureka_terminal_frame_block_mode`：帧路径 `inline|after-facts|deferred`（**默认 inline**；A/B 后回退）。
- `__eureka_terminal_event_batch=false`：事件合帧回滚。

A/B live（5 样本级）：
- 帧路径 `deferred`（事件先 flush + 块延后）⇒ `delivery` 150–215ms → **5–18ms**，但同一提交把 registry+facts 合并 ⇒ `react` 45–120 → **133–204ms**，B_render 反而 200–283 → **334–429** ⇒ **回退默认 inline**。
- record 路径 `deferred`：单目标同步 flush；对 child-stop 多为惰性（帧路径已先收敛），无害；保留并留开关。

## 3. 改动文件 + sha256

| 文件 | sha256 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts` | `C91E577D363A31061680557019E12015EA2AF0F8482CAAB0E213F8151ADA2011` |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts` | `9ABC89AD543F707759CDFD1B8187F51C30BFBC6A870078D192A99F10A1611BFA` |
| `modules/模块12_集群树可视化/src/view/LabelLayer.tsx` | `290ACF2B6E0916C2AC812FEEE1A3ED7431C340E19CFAD56ADB89A8EF701B9BAC` |
| `cherry.../__tests__/subagentTerminal.test.ts` | `ED8B7C39980040D68B0BFA85BD7FC6D5E23646CBBA3058FDD13CEA143D9ABAE2` |
| `cherry.../__tests__/subagentTerminal.f2batch.r15.test.ts` | `1987B602746014A9667C9D4F48A8079A1FFE62E611434F1335725AD357AAFB71` |
| `cherry.../__tests__/subagentTerminal.serialization.test.ts` | `ABFACFEFFFA3770F3F4F7EE4DED97429AF5A94A807FC69ED11D73510D00411E1` |
| `cherry.../__tests__/subagentTerminal.flushSync.test.ts` | `84CBDAFB981FEA3E7420CE9AC3B102C25EC1F6E9B851C69331053F36866F28E3` |
| `cherry.../__tests__/R7TerminalBlockSync.test.tsx` | `50684D3680C7225F4B532B44B4CC2ADED49A1E3A4CCB8BC41487D2DFFB5A906B` |
| `cherry.../__tests__/terminalRecordPresetOrder.r17.test.ts`（新） | `A97DE5A7D868608803BF0FD59FB09665D0BCE316F6B6E5A77D186CED4B72E423` |
| `modules/模块12.../__tests__/labelFollowMeasure.f701a.test.ts`（新） | `C35ABDC5A241A3896E65CFE4977E7E3C436941B3FB094653721C1A8C19B987B0` |
| `test_reports/r17_add_r17/_harness/r17add_case_child_stop.py`（仪器 + force-fresh-tree） | `50A2D165F5B4AEE14FC144A63257F1FD92886153F066B6041184690BA28962B4` |

变更档：`.trae/documents/20261121_模块0_终端停止渲染收口.md`、`..._Brender投影顺序优化.md`、`..._终态帧块提交时序延后.md`、`.trae/documents/20261121_模块12_标签跟手度量批量化.md`。

## 4. 单测

- `subagentTerminal.{test,f2batch.r15,serialization,flushSync}`：**34/34 passed**（含新时序用例：deferred 显式 → 事件同步命中、块 flush 前未写、flush 后 CANCELLED；inline 对照臂块先于事件）。
- `R7TerminalBlockSync` + `terminalRecordPresetOrder.r17`：7/7 passed（deferred 显式）。
- module12 `labelFollowMeasure.f701a`：13/13 passed（批量读后写 + 同值跳过 + rAF 双帧时序；真消融红 2 例）。
- module12 全量：533 passed / **3 failed（改前基线同项红）**：`domainParity.r9`（dist 陈旧）、`terminalViewFact`（import.meta URL）、`isNodeEdgeIncremental`（13>12，基线同 13）。
- `tsc --noEmit`（module12）：RC=0。

## 5. P5 新分布（F40 hard finalize，无仪器化）

`test_reports/f701a/p5_b_render/final/p5-final/case_result.json`：
```
verdict = FAIL
reason  = threshold_exceeded(p50=424.7, p95=7360.1, threshold=300ms)
valid_n = 22 / samples_total = 32；invalid = 10（flow_missing:modal_open ×10 等）
D_total : n=22 min=301.6 p50=424.7 p95=7360.1 max=17595.3  (<300 = 0)
A_main  : n=22 min=55.1  p50=131.2 p95=6945   max=15442.8  (<300 = 18)
B_render: n=22 min=200.7 p50=242.9 p95=790.2  max=2152.5   (<300 = 13)
identity: 22/22 ok；root-stop excluded=0；t_main_source=eureka:cluster-terminal.endedAt
```
离群归因（全部 A_main，非 renderer）：`f7#2 D=7360(A=6945,B=415)`、`f14#0 D=17595(A=15443,B=2153)`、`f7#0 D=2118(A=1328)`、`f6#2 D=2285(A=1508)`。

## 6. 最小后端请求（不越界）

1. **A_main 尾部**：kernel `a_main_kernel_ms`≈19ms，但 A_main p95 6945ms ⇒ 主进程在「click→kernel ack→record.confirmedAt / push」之间存在秒级停顿（疑似 bridge SSE 回压 / guardian churn / 主线程阻塞）。请在 main 侧加两段只读时间锚（`bridge.request→frame`、`frame→emitTerminalRecord`、`emit→push`）并定位停顿段。
2. **桥稳定性**：本批出现 `preflight:bridge_up` 闪断（f10 BLOCKED）与 kernel pid churn；请核查 bridge/kernel guardian 的抖动窗口。
3. 若 `t_main` 口径可提前（kernel ack 即产 `endedAt`），A_main 将下降；但**属契约口径变更，需人类裁决**，本支线未动。

## 7. 残余风险 / 回滚

- renderer B 尾部 790–2152ms 仍在（dev 模式大提交；label/iso 布局 + 聊天 DOM 重建）；进一步需「只更新目标节点 / 缩窄聊天订阅 / 渲染预算」的更深改造。
- 已落地行为变更：LabelLayer 跟手度量 post-paint（`data-follow-error` 晚 ≤2 帧）；record 路径父块投影延后一个任务；帧路径默认 inline（旧行为）。
- 回滚：`globalThis.__eureka_terminal_block_mode='inline'`、`__eureka_terminal_frame_block_mode='inline'`、`__eureka_terminal_event_batch=false`；或回滚上述文件 hunk。

## 8. 台账（task_id）

| 叶 | 产物 | task_id |
|---|---|---|
| P5 收口叶（投影顺序/帧路径） | useClusterTreeActions / subagentTerminal + 测试 | `ses_e0168831dffeFg9UFue72S3Va0` |
| P5 收口叶 B（label 度量） | LabelLayer + 测试 | `ses_e0168831dffeFg9UFue72S3Va0`（同会话续接） |
| 本 lead | 契约/分解/收口 | 当前不可判定（发起方可见） |
