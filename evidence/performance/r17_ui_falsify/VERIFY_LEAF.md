# R17-UI-FALSIFY 独立复核（VERIFY_LEAF）

> 角色：R17-UI-FALSIFY 独立复核叶（只读核验；不改产品 / 核 / 桥 / 证据，仅写本文件）。
> 时间：2026-11-21（复核时点晚于全部 run）。
> 方法：mdlt-machinery（P0–P3 / 四值 / run-scoped 证据）+ popper-sword / popper-sword-coding（先布探针、红归因锚、探测候选不写成结论）。
> 范围：`test_reports/r17_ui_falsify/runs/*/result.json`、`_harness/*.py`、`_redfirst/red_first.json`、`_state/tree_state.json`、主进程日志 `test_reports/r17/arms/clean/userData-77/logs/app.2026-11-21.4.log`。
> 定位：本文件只对**证据集内部一致性与主报告口径**给判定；**不宣称全局闭合**，不替代人类活测与产品裁决。

---

## 召回记录（协同纪律强制召回块）

| 项 | 本节点记录 |
|---|---|
| 我是谁 | R17-UI-FALSIFY 独立复核叶（只读） |
| 当前节点 | 复核 / 判定节点（P2 judge 的证据复核） |
| M4-ringofamphoreus（翁法罗斯之环） | 不适用——单线复核节点，无跨支线协同/共享面冲突；记录「不适用」 |
| TSL = cross-branch-coordination（石心十人） | 不适用——单线复核，无跨线依赖或共享契约争用；记录「不适用」 |
| G0-zero-mask-meta-discipline-ritual（lelouch） | 已召回；节点角色 = 叶，产出独立复核结论，不自闭合 |
| 本节点产物 | 本文件 `VERIFY_LEAF.md` |
| 证据落点 | `test_reports/r17_ui_falsify/VERIFY_LEAF.md` |

---

## 0. 先决结构问题（影响全部结论的解释边界）

复核发现以下结构事实，先列，因为它们决定「这些 result.json 能当什么用」：

1. **recipe 未注册 + gate 降档 + 无 manifest**：所有 r17f case 的 `summary.json` 显示 `mdlt_gate: "warn"`、`manifest_ok: false`、`manifest_reason: "recipe_unknown"`；case 内 `recipe.gate = "warn"` 且自述「no registered KPI recipe covers it; human-visible downgrade recorded」。
   证据：`runs/B7-20261121T171005/summary.json`、`runs/A8-20261121T171623/summary.json`、`runs/C-root2-20261121T171144/summary.json`。
   含义（承 `rules-MDLT` §四.3/§四.5）：未知 recipe / 缺 manifest 属可 `BLOCKED` 的结构状态；带 warn/off 的产物**不构成正式 MDLT 证据**。它们是**诊断/证伪用**数据，主报告若据此宣称「MDLT PASS」即为越权口径。
2. **`_state/tree_state.json` 非 run-scoped**：全 exe 共用一个树状态文件，被每次 setup 覆盖（现内容 = SETUP7 / 17:13:03）。
   含义：B/C/D 读取的是「最后一次 setup」的树身份，跨 setup 的 case 可能读到不匹配的 root/kernel。证据：`_state/tree_state.json`（`nonce=R17F-1795252379041`，`ts=17:13:03`）。
3. **oracle 版本漂移**：`r17f_case.py` 于 17:16:19 才定稿；A1/A2/A3/A-smoke* 早于该版本运行，`abort_evidence` 字段不存在，采用旧判据（见 §2）。
4. **A/B 使用的树 prompt 目标为 `ping -n 240`，但 bash 工具拒绝 `count>180`**：子代理实际秒级 `completed`（C-child 证据：`无法执行…bash_not_allowed…count 范围 1..180`），导致「busy 子节点」窗口极短，B 组 terminate 天然与子节点自然完成竞态（见 §3）。

---

## 1. 独立复算：每组 valid 计数

口径：`valid = preflight.ok ∧ case_verdict ∈ {PASS, FAIL}`；`UNDECIDABLE / BLOCKED` 记为 invalid（按「invalid 不计」）。

| 组 | total | PASS | FAIL | BLOCKED | UNDEC | valid(P+F) | 是否 ≥3 |
|---|---|---|---|---|---|---|---|
| setup | 7 | 7 | 0 | 0 | 0 | 7 | 是 |
| A | 13 | 3 | 9 | 0 | 1 | 12 | 是 |
| B | 8 | 4 | 0 | 2 | 2 | 4 | 是 |
| C | 5 | 2 | 2 | 0 | 1 | 4 | 是 |
| **D** | 7 | 0 | 1 | 1 | 5 | **1** | **否** |

- 复算方法：遍历 `runs/**/result.json`，仅取带 `group∈{setup,A,B,C,D}` 的 case 结果（顶层 `runs/<case>/result.json` 为 case 结果；嵌套 `runs/<case>/<case>/result.json` 是 adapter 摘要，二者不同，勿混用）。
- **结论：A/B/C 满足「各≥3 valid」；D 不满足（仅 D1b 一项 valid，1<3）。**
- 若改用「UNDECIDABLE 也算已执行」的宽口径，D=6；但按四值纪律与「invalid 不计」，UNDECIDABLE 不是产品判定，严格口径下 D=1。
- 若按 oracle 修正剔除 A1/A2/A3（§2）与 B7（§3）：A valid 仍=12（PASS=0、FAIL=12），B valid=3（B1/B3/B9），均仍≥3；**D 仍=1**。

---

## 2. A 组：真实指针 stop 判据（terminal 时间 vs click）

### 2.1 精确时差（复算）

| case | 真实指针 click | 真实指针窗口结果 | terminal(reason) | Δ vs 真实指针 click | DOM 对比 click 后 Δ |
|---|---|---|---|---|---|
| A4 | 1795251727104 | hit=false, 18026ms | 无 | — | dom 也无 |
| A5 | 1795251817420 | hit=true, 406ms | completed | +339ms | — |
| A6 | 1795252518534 | hit=false, 18050ms | 无（本窗口）→ DOM 后 interrupted | 本窗口无 | **+212.5ms**（DOM click=1795252536597.5） |
| A7 | 1795252552797 | hit=false, 18007ms | 无（本窗口）→ DOM 后 interrupted | 本窗口无 | **+196.1ms**（DOM click=1795252570814.9） |
| A8 | 1795252597269 | hit=true, 19709ms | completed | +19701ms | — |
| A9 | 1795252632479 | hit=true, 19606ms | completed | +19606ms | — |
| A10 | 1795252667903 | hit=true, 19558ms | completed | +19372ms | — |

### 2.2 判定

- **〔PASS〕A8/A9/A10「真实指针 stop 未生效、turn 自然 completed」**：三例 terminal 均为 `completed`、`interrupt_id=null`，且在 click 后约 19.4–19.7s 才出现（`ping -n 30` 跑完），`tool_calls=1`。支持「stop 没有打断运行中的 bash」。
- **〔FAIL〕「A6/A7 的 interrupted terminal 出现在 +18.2s，属于 18s 观测窗把『真实指针 abort』误判为 no_terminal」**：复算否定此说。A6/A7 的 interrupted terminal 距真实指针 click 约 18.2s，但距**随后 DOM 对比 click** 仅 **212.5ms / 196.1ms**；同一批 run 的 abort 达成延迟普遍为「click 后约 0.2–0.4s」（A6 DOM 0.21s、A7 DOM 0.20s、B1 confirm 后 20ms、B3 28ms、B9 11ms）。因此该 interrupted terminal 的最近因果锚点是 **DOM `.click()`**，不是真实指针。真实指针在整 18s 窗口内**确实未产生任何 terminal**。
  - 正确表述应是：「真实指针在 18s 观测窗内未产生 terminal；唯一出现的 interrupted terminal 由随后的 DOM 对比点击触发」。**不得**写成「真实指针 abort 生效、只是被窗口误判」，也**不得**写成「no terminal 发生」。
- **〔FAIL〕A1/A2/A3 的 PASS「normal_ui_stop_effective」**：这三例 `abort_evidence` 字段不存在（旧 oracle），`kernel_after_stop.terminal.reason = "completed"`、`interrupt_id=null`、旧字段 `terminal_after_stop=true`。旧判据仅以「click 后出现过 terminal」判 PASS，未校验 interrupt/reason。按当前严格判据（A5/A8/A9/A10 同样 `completed` 却判 FAIL），**A1/A2/A3 应重判为 FAIL**。
  - 结论：A 组「3 PASS / 9 FAIL」中的 3 个 PASS 是 **oracle 版本漂移的假 PASS**，不能作为「stop 有时有效」的证据；若主报告引用它们证明 stop 有效，属**夸大/误判**。

---

## 3. B 组：四步 + 目标 busy + terminal 归因

### 3.1 四步与 busy 结构

B1/B3/B7/B9 均满足：`step1_ok=true`、`step2_ok=true`、`step3_modal.open=true`、`step4_confirm.ok=true`、`busy_at_click=true`（各 `result.json` 的 `flow`）。**结构面〔PASS〕。**

### 3.2 terminal 是否在 confirm 之后

| case | confirm.t_after | terminal.appended | Δ(term−confirm) | reason | interrupt_id | dom_terminated | wall |
|---|---|---|---|---|---|---|---|
| B1 | 1795251898930 | 1795251898950 | **+20ms** | interrupted | int_73mcy… | true | 3.02s |
| B3 | 1795251920216 | 1795251920244 | **+28ms** | interrupted | int_yj3in… | true | 3.59s |
| **B7** | 1795252208519 | 1795252208311 | **−208ms** | **completed** | **null** | **false（等 20090ms）** | 22.59s |
| B9 | 1795252386709 | 1795252386720 | **+11ms** | interrupted | int_xsu7u… | true | 3.39s |

### 3.3 判定

- **〔PASS〕B1/B3/B9「四步真实指针 live 且 confirm 后 kernel terminal 为 interrupted」**：Δ 为 +11/+20/+28ms，`interrupt_id` 齐备，`dom_terminated=true`。
- **〔FAIL〕B7 的 PASS「four_steps_live_and_terminal_observed」是假 PASS**：
  1. terminal 为 `completed`（非 interrupted），`interrupt_id=null`；
  2. terminal 的 `appended_at_ms` **早于** confirm click **208ms**，即节点在点击「确认终止」前已自然完成；
  3. `dom_terminated=false`，DOM 等待 20090ms 未翻转；
  4. 判据漏洞：`r17f_case.py:502-504` 用 `appended_at_ms >= t_decide - 1500`，**1500ms 回看裕度**让「confirm 前的自然完成」通过 `kernel_terminal_after_decide`；`wall_s=22.59`（其余成功例约 3s）正是等满 20s DOM 超时的痕迹。
  5. 诱发条件：树 prompt `ping -n 240` 被 bash 拒绝（§0-4），子节点约 3–4s 即 `completed`；B7 的 `target` 在快照时 `running`，但到 terminate/confirm 时已完成（自然完成时间 1795252208311 早于 terminate action 1795252208485）。
  - **B7 至多 UNDECIDABLE（无法确认 terminate 生效），不应报 PASS。** 若主报告把 B7 计入 PASS，属**夸大**。
  - 另：B 组「目标 busy」只在 click 时校验，未在 terminate/confirm 时刻复核，是结构性盲点。

---

## 4. C 组：读取失败五层归因

### 4.1 C-root2（用户指定抽查）

- UI：`detail.errorText = "读取失败：Agent session history unavailable: fetch-error"`，`bodyHasReadFail=true`。**〔PASS〕读取失败真实发生且 UI 诚实显示。**
- 分层（`result.json.layers`）：
  - agents_db：行存在，但 `kernel=""`（映射指针为空）；
  - kernel_truth_db(kid)：`session_created=1, user_msgs=1, assistant_msgs=1, terminal=null`；
  - kernel_runtime `GET /session/:id`：**404 Not Found**；
  - bridge `/api/session/:id/state`：**404**；`/api/session/:id/message`：**502 Bad Gateway**；
  - renderer_dom：fetch-error。
- 主进程日志（只读抽查，`app.2026-11-21.4.log`，17:11:46）：
  ```
  GetHistory called  session_1795252238282_qql615j3u
  GetHistory: mapping not persisted but active turn in flight — in-flight source (W3b)
  Failed to fetch kernel session messages  status=502
  GetHistory: kernel fetch failed  status=502
  Agent session history unavailable  reason=fetch-error
  ```
  同期该 session 反复出现 `P0-3-S1 … child id unresolved … reason "no-mapping"`。
- **〔FAIL〕C-root2 的 `root_cause` 文本「agents.db 历史映射仍在」**：错误。日志与 layers 一致显示 `no-mapping` / `kernel=""`（映射**不在**）；kid 实际来自 `tree_state.root_kernel`（`read_fail.kernel_id_basis = tree_state.root_kernel`）。正确归因应为「agents.db 映射未持久化 + 当前核进程 404 + 桥 message 502」。
- **〔FAIL/需更正〕用户候选「GetHistory ok 后 kernel fetch failed 502」**：日志并非 `GetHistory ok`，而是 `mapping not persisted but active turn in flight — in-flight source (W3b)`，随后 message fetch 502；且 UI 的 `fetch-error` 来自 **message** 端点（502），不是 `/state`（404）。
- **〔PASS〕`ui_honest=true`**：`kernel_runtime.exists=false` 与 UI 显示读取失败一致，UI 未把失败伪装成空态。

### 4.2 C-smoke2

- 读取失败真实：`read_fail.shown=true`，text 含 `fetch-error`；agents_db 有 kernel（`ses_mzhgz…`）、kernel DB 有 `terminal=completed`；bridge `/state` 404、`/message` 502。**〔PASS〕读取失败真实（根因「核/桥 fetch 失败」方向成立）。**
- 局限：该 run 的 layers 无 `kernel_runtime` 层（旧 lib），五层不完整；无法区分「会话已随核重启消失」还是「桥端点故障」。

### 4.3 C-child / C-root

- C-child：`detail.errorNote=false`、但 `taskText=null / outText=null`，`kernel_runtime.exists=true`。**〔PASS（仅『无读取失败提示』）〕/〔UNDECIDABLE（『明细内容确实读到』）〕**——「detail_read_ok」仅凭无 errorNote，未验证 task/report 正文非空。
- C-root：`detail_read_ok`，但 `read_fail.kernel_has_data=false`、`agents_db.kernel=''`。同为「无错误但无数据」的弱 PASS，**不能作为『读取正常』的强证据**。

---

## 5. D 组：核/桥/agents.db/DOM 四层·五层一致性

### 5.1 D1b（用户指定）

- `kernel_direct_state GET /session/:id/state = 200`，`state=terminal`、`terminal_reason=interrupted`、`terminal_event_id`/`seq` 与 kernel terminal 一致；
- bridge `/api/session/:id/state = 503 Service Unavailable`；
- **〔PASS〕「核 /state 200 可用、桥 /api/session/:id/state 不可用」**成立（D1b FAIL/bridge_state_unavailable 判据正确）。
- 补充：`/state=503` 在 B1/B3/B4/B7/B8dom/B9 等**几乎所有** case 都出现，说明是**桥端点系统性 503**，不是 D1b 独有。

### 5.2 D2c / D3b（用户指定）

- 二者 `kernel_direct_state = 404`、`bridge /state = 404`，故 `bridge_and_kernel_state_unavailable`，判 `UNDECIDABLE`。
- **〔PASS（作为 UNDECIDABLE 是诚实的）〕**：其目标会话分别由 kpid 40284(B7)/29520(B1/SETUP) 创建，而 D2c/D3b 运行时 kpid=11676；即**核进程已重启**，当前核不再持有该会话，故 404。无法据此判红/绿。

### 5.3 核 pid 重启（跨组混淆）

各 case preflight 的 kernel pid：`28036 → 32336 → 29520 → 11676 → 40284 → 33968`（并出现回跳 28036/11676）。这是一场 run 周期内**核被多次重启**。证据：各 case 顶层 `result.json.preflight.kernel.pid`。

- **〔FAIL〕「D 四层/五层一致性 PASS」**：不成立。D 组唯一 valid 的 D1b 显示 bridge 不可用；D2c/D3b 因核重启直接 404；D1/D2/D2b 为 `layer_missing`；D3 为 BLOCKED。**没有任何一例给出「核/核运行时/桥/agents.db/DOM 五层一致」的有效证据。**
- **〔FAIL〕D 组 ≥3 valid**：仅 1。

---

## 6. REDFIRST2

- adapter 结果：`status=PASS`、`exit_code=0`、`mdlt_gate="off"`、`manifest=null`。**〔PASS〕适配器确以退出码 0 完成**；但这是**过程态**，`case_verdict=null`，不是产品判定。
- `_redfirst/red_first.json`：`ok=true`，四条 red-first 均 `green=pass/red=pass`，证据指向 **B1**、**C-smoke2**、**D1b**、**A8** 的顶层 `result.json`（= case 结果，非 adapter 摘要，路径正确）。
- **〔PASS〕这四条谓词的红先证（反事实断言抛 AssertionError）自洽**：
  - B：B1 四步 + `reason=interrupted`；红 = 「modal 未打开」应断言失败；
  - C：C-smoke2 `read_fail.shown=true` + `fetch-error` + agents_db.kernel 非空；红 = 「未显示读取失败」；
  - D：D1b `kernel_direct_state=200` 且 `bridge_state_200=false`；红 = 「bridge 可用」；
  - A：A8 `verdict=FAIL` + `real_pointer_abort=false` + terminal `completed`；红 = 「真实指针 abort 成立」。
- **〔FAIL / 覆盖面不足〕「REDFIRST2 已对主报告全部谓词做红先证」**：不成立。red-first 只覆盖 B1/C-smoke2/D1b/A8，**未覆盖**有争议的 B7（假 PASS）与 C-root2（映射为空/核重启），且 C 的红先证用的是 C-smoke2（mapping 非空），**不能外推到 C-root2（mapping 为空）**。
- 另：REDFIRST2 的 `verdict_source.exists=false`（无 `case_result.json`），`mdlt_gate=off`，故其 PASS 仅为适配器 PASS，不能当正式 MDLT 证据。

---

## 7. 主报告可能夸大 / 误判之处（清单）

1. **B7 被计为 PASS**（`summary.json` `counts.PASS=1`）→ 实为假 PASS：`completed`、terminal 早于 confirm 208ms、`dom_terminated=false`、靠 1500ms 回看裕度过判。应降为 UNDECIDABLE。
2. **A1/A2/A3 被计为 PASS「normal_ui_stop_effective」** → 旧 oracle 产物；同样 `completed` 的 A5/A8/A9/A10 在新 oracle 下判 FAIL。A 的 PASS 数不可信；应整体按当前 oracle 重跑或剔除。
3. **「A6/A7 的 interrupted terminal 是 18s 窗口误判了真实指针 abort」** → 不成立；该 terminal 距 DOM 对比 click 仅 0.2s，距真实指针 18.2s。
4. **「D 四层/五层一致」被表述为已验** → 不成立；D 仅 1 valid，且该 valid（D1b）本身是「桥 503 不可用」。
5. **「每组 valid ≥3」** → A/B/C 成立、**D 不成立（D=1）**。
6. **C-root2 归因「agents.db 历史映射仍在」** → 错；实为 `no-mapping` / `kernel=""`，kid 来自 tree_state。
7. **「GetHistory ok 后 kernel fetch failed 502」** → 措辞不准；实为「mapping not persisted but active turn in flight (W3b)」→ message fetch 502，UI fetch-error 来自 message 端点。
8. **「REDFIRST2 覆盖全部谓词」** → 只覆盖 B1/C-smoke2/D1b/A8，未覆盖 B7/C-root2。
9. **把 gate=warn / recipe_unknown / manifest 缺失的 r17f 数据当正式 MDLT 证据** → 结构上不允许；只能作诊断/证伪，需显式标注降档（case note 已标注，但报告正文须同步）。
10. **B/C/D 跨 setup 共用 `_state/tree_state.json` + 核多次重启** → 跨 case 身份可能错配，D 组尤甚。

---

## 8. 总判定表（仅针对本证据集与主报告口径）

| # | 复核项 | 判定 | 关键证据 |
|---|---|---|---|
| 1 | 每组 valid 计数「各≥3」 | **FAIL**（D=1） | §1 复算；`runs/*/result.json` |
| 2 | A8/A9/A10「真实指针 stop 未生效」 | PASS | `A8/A9/A10 result.json` |
| 3 | 「A6/A7 是 18s 窗误判了有效 abort」 | FAIL | `A6/A7 result.json` Δ(DOM)=212/196ms |
| 4 | A1/A2/A3 PASS「stop 有效」 | FAIL（旧 oracle 假 PASS） | `A1/A2/A3 result.json`（`abort_evidence=null`，`reason=completed`） |
| 5 | B1/B3/B9「四步 + confirm 后 interrupted」 | PASS | `B1/B3/B9 result.json` Δ=+20/+28/+11ms |
| 6 | B7 PASS | **FAIL（假 PASS）** | `B7 result.json` Δ=−208ms、completed、dom_terminated=false |
| 7 | C-root2「读取失败真实 + UI 诚实」 | PASS | `C-root2 result.json`；app log 17:11:46 |
| 8 | C-root2「agents.db 映射仍在」 | FAIL | layers.agents_db.kernel=""；日志 no-mapping |
| 9 | C-smoke2「读取失败真实」 | PASS（五层不全） | `C-smoke2 result.json` |
| 10 | C-child/C-root「detail 读取正常」 | UNDECIDABLE（弱 PASS） | task/out text=null、kernel_has_data=false |
| 11 | D1b「核 /state 200 vs 桥 /state 503」 | PASS | `D1b result.json` |
| 12 | D2c/D3b UNDECIDABLE（核重启 404） | PASS（诚实） | `D2c/D3b result.json`；pid 11676 vs 40284/29520 |
| 13 | 「D 四层/五层一致已验」 | **FAIL** | §5；无一致证据 |
| 14 | REDFIRST2 四条谓词 red-first 自洽 | PASS | `_redfirst/red_first.json` |
| 15 | REDFIRST2「覆盖全部谓词」 | FAIL（覆盖不足） | 未覆盖 B7/C-root2 |
| 16 | 「r17f 可作正式 MDLT 证据」 | FAIL（gate=warn/off，recipe_unknown） | 各 `summary.json` |

---

## 9. 局限

- 未运行任何 UI、未重启核/桥、未写入产品与证据；所有时差与计数为对既有 JSON / 日志的**只读复算**。
- 未取得「仅真实指针、不做 DOM 对比」的 A 组独立 run；因此「真实指针永远不 abort」严格只能表述为「在 18s 窗口内未 abort」。A6/A7 的 interrupted terminal 归因已用延迟相关排除真实指针，但无消融（去掉 DOM click）复跑。
- D 组受核多次重启混淆，跨 case 一致性结论只能在「同核 pid 的 D1b」上成立，且 D1b 本身以桥 503 收场。
- 本文件不作全局闭合声明；最终产品裁决与人类活测由主线程 / 人类承接。
