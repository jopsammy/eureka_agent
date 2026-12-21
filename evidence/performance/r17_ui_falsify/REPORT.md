# R17-UI-FALSIFY 报告（证伪/证实；非全局闭合）

> 角色：R17-UI-FALSIFY 新中层（独立）。栈：dev-77（vite 5250 / CDP 9410 / API 23410 / 核 23349 / 桥 8788）。
> 纪律：G0（lelouch）→ mdlt-machinery → popper-sword / popper-sword-coding；F40 唯一入口；四值；真实指针为主路径；共享核/桥不重启；offset-59 未碰。
> 闸门：`--mdlt-gate warn` + 本地 manifest（`recipe_id=r17_ui_falsify`）。注册表无对应 KPI recipe（`recipe_unknown`），**本批为诊断级证据，非 KPI 级 MDLT**；降档理由已写入每个 case 的 result/manifest_validation。

## 0. 直接回答

1. **当前集群树 UI 是否正常？** 功能上可用（4 个真实指针案例四步全部成立：节点点击→terminate→modal→confirm，B1/B3/B9/B10），但**不是无缺陷的正常**：`[data-cluster-node]` 锚点自身 **0×0**（命中依赖绝对定位的子 SVG，B1 step1 ownRect=0×0 / hit=polygon）；终止归因不一致（B7 内核 terminal 早于 confirm 208ms 且 reason=completed）；历史树在核重启后仍显示 succeeded/running（陈旧）。
2. **正常 UI 是否正常？** 输入、发送、流式正常；**真实指针停止不可靠**：A8/A9/A10 点击后 19.4–19.7s 回合仍自然 `completed`（3/3）；A6/A7 真实指针 18s 内无 terminal，随后 **DOM `button.click()` 在 0.20–0.21s 内产生 `interrupted`**。真实用户路径（指针）未生效，程序化 click 生效。
3. **root 读取失败在哪层？** **核（会话生命周期/核重启）→ 主进程 GetHistory fetch 502 → UI 显示「读取失败 fetch-error」**。`agents.db` 行存在但 root 映射指针为空（`kernel=""`，投影滞后）；in-flight relay 在核存活时可读（app log 17:11:20–24 GetHistory ok），核重启后同一 root 在 17:11:46 `kernel fetch failed 502`。**不是 UI 空态、不是 agents.db 行丢失、不是方法**；UI 的失败提示是诚实的。
4. **桥/核/UI 是否不适配？** **是，桥层不适配**：同一终止 child，核 `/session/:id/state`=200 且 `terminal_event_id/seq/run_start_seq/updated_at_ms` 与核 truth DB 逐项一致，桥 `/api/session/:id/state`=**503**（D1b/D4/D5 三例）。核重启后的历史会话：核 direct 404 + 桥 404（D2c/D3b）。UI DOM 与核终态语义一致（terminated/cancelled + 终止文案），**UI 不是主要失配层**；但 UI `data-run-id` 为 null（核 run_start_seq=0）→ UI runId 投影缺失（次要）。
5. **MDLT 手法是否致命？** **非致命但有实质盲区**：DOM `.click()` 可点 **0×0** 锚点、绕过真实指针命中；`SVGElement.click()` 不存在（旧 harness 的 pause DOM click 在 A4 直接报 `e.click is not a function`）。因此「DOM click 成功」不能证明「用户可点/停止可靠」。本批已改为真实指针主路径、DOM 仅对照。

## 1. 矩阵（A/B/C/D）

| 组 | 组结论 | valid（≥3） | 关键证据 | 根因归属 |
|---|---|---|---|---|
| A 正常 UI | **FAIL** | 3：A8/A9/A10（另 A6/A7 对照） | A8/A9/A10：真实指针 pause，click→terminal `completed` Δ=+19.70/+19.61/+19.37s；A6/A7：真实指针 18s 无 terminal，DOM button.click 后 0.20/0.21s `interrupted` | **普通 UI（停止控制/指针事件链）**；DOM 对照暴露手法盲区 |
| B 集群树完整流程 | **PASS**（有缺陷） | 3：B1/B3/B9（B10 追加 PASS） | B1/B3/B9/B10 四步 live 全 true；目标 busy_at_click=true；confirm→kernel `interrupted`；B7 应改判 **UNDECIDABLE**（terminal `completed` 早于 confirm 208ms，dom_terminated=false） | **集群树 UI 可用**；节点锚点 0×0 = 集群树 UI hit-area 缺陷；B7 = 方法（busy 窗短）+终态归因 |
| C root 读取失败 | **FAIL**（有失败事实） | 3：C-root2 / C-smoke2 / C-child（C-root 追加 PASS） | C-root2：UI「读取失败 fetch-error」；root 映射 `kernel=""`；核 truth 有 session/user/assistant；app log 17:11:20–24 ok→17:11:46 fetch 502；核 pid 28036→29520→33968。C-child/C-root 在核存活时 detail_read_ok | **核（会话生命周期/核重启）+ 主进程 GetHistory fetch**；投影滞后为配角；UI 诚实 |
| D 核/桥/agents.db/UI 四层 | **FAIL** | 3：D1b/D4/D5（D2c/D3b 追加 UNDECIDABLE） | D1b/D4/D5：核 direct `/state`=200 且 event/seq/run_start_seq 一致，桥 `/api/session/:id/state`=503；DOM terminated/cancelled + 终止文案；agents.db 映射一致。D2c/D3b：核重启后核/桥均 404，DOM 仍显示历史 succeeded | **核桥适配（桥 state 路由/fetch_session_state）**；核重启后=核生命周期；UI runId 投影缺失 |

valid 计数：A=3（A8/A9/A10；A6/A7 亦为有效 FAIL 对照）、B=3（B1/B3/B9；B10 追加）、C=3（C-root2/C-smoke2/C-child；C-root 追加）、D=3（D1b/D4/D5）。**A 组 3 例均为 FAIL；B 组 3 例 PASS；C 组 3 例中 2 FAIL + 1 PASS；D 组 3 例均 FAIL（核桥）。**

## 2. 关键证据（逐案）

### A（普通 UI，非集群树操作）
- A8/A9/A10（`runs/A8-*`,`A9-*`,`A10-*`）：`pointer_trusted_n=2`；`progress_gate.assistant_started=true`；真实指针 click 后无 `interrupted`，terminal `completed` 于 click+19.4–19.7s；`abort_evidence.real_pointer_abort=false`。
- A6/A7（`runs/A6-*`,`A7-*`）：真实指针窗（18s）内无 terminal；随后 DOM `button.click()`（对照）→ `interrupted` 于 +0.20/0.21s（距真实指针 click +18.28/18.21s）。**证明真实指针未触发、DOM click 触发。**
- A1–A3（`runs/A1/A2/A3-*`）：旧 oracle（仅看 pause 消失）误判 PASS；实际同为 `completed` 自然完成，**已由独立复核判为旧 oracle 假 PASS，不作为 A 的 PASS**。

### B（集群树四步）
- B1（`runs/B1-*`）：step1 card+action；step2 terminate；step3 modal open（文案含「及其下级」）；step4 confirm；confirm→kernel `interrupted`（`interrupt_id` 非空）+20ms；`pointer_trusted_n=6`。
- B3/B9/B10：同四步；B3 confirm→interrupted（+28ms），B9 +11ms，B10 interrupted。
- B7（`runs/B7-*`）：四步动作成立，但内核 terminal `completed` 早于 confirm 208ms、`interrupt_id=null`、dom_terminated 等满 20s 仍 false → **独立复核判为假 PASS（应 UNDECIDABLE）**，本报告采纳该改判。
- B6/B11：`BLOCKED(flow_step_missing)`（terminate 按钮 disabled / modal 未开）；B8dom：DOM 对照可开 modal（confirm 计数为 harness 记账口径问题）。
- 锚点事实：`[data-cluster-node]` ownRect **0×0**；真实指针命中其子 SVG（`hit.inAnchor=true`）；DOM `.click()` 因直接调用 handler 而不暴露该缺陷。

### C（root/详情读取）
- C-root2（`runs/C-root2-*`）：UI `读取失败：Agent session history unavailable: fetch-error`；`agents_db.kernel=""`（root 映射指针空）；核 truth DB 有 `session.created/user/assistant`；`bridge_state` 404 / `bridge_messages` 502；`tree_state.root_kernel` 用于取核真值（method 标注）。
- app log（`test_reports/r17/arms/clean/userData-77/logs/app.2026-11-21.4.log`）：17:11:20/22/24 `GetHistory ... status=ok`（W3b in-flight）；17:11:46 `GetHistory: kernel fetch failed status=502` → `unavailable/fetch-error`。核 health pid 从 28036→29520→33968（guardian 多次重启）。
- C-smoke2（`runs/C-smoke2-*`）：旧会话（核重启后）同样 fetch-error；agents.db 行在、核 truth 有历史、当前核 runtime 无该会话。
- C-child/C-root（`runs/C-child-*`,`C-root-*`）：核存活时 detail_read_ok（无「读取失败」），说明失败与核会话可用性强相关。

### D（四层/五层）
- D1b/D4/D5（`runs/D1b-*`,`D4-*`,`D5-*`）：同一终止 child：
  - 核 truth：`session.terminal`（event_id/seq/terminal_seq）+ `event_run_terminal.run_start_seq`；
  - 核 direct `/session/:id/state`：200，`terminal_event_id/seq/run_start_seq/updated_at_ms` 与 truth 一致（`kernel_state_event_matches=true`）；
  - 桥 `/api/session/:id/state`：**503**（`bridge_state_200=false`）；
  - agents.db：`agent_session_id` 映射一致；
  - UI DOM：`terminated=true`/state `cancelled`，详情卡终止文案存在；`data-run-id=null`。
  → **核↔桥不适配**；UI 与核真值语义一致，但 runId 未投影。
- D2c/D3b（历史会话，核重启后）：核 direct 404 + 桥 404，DOM 仍显示历史 succeeded/cancelled → **核生命周期（重启）** 为根因；非 UI 渲染错误。

## 3. 根因矩阵

| 现象 | 归属 | 证据 |
|---|---|---|
| 真实指针停止无效（turn 自然 completed） | **普通 UI**（指针事件链/停止控制） | A8/A9/A10 |
| DOM click 能停、真实指针不能 | **普通 UI + 手法盲区** | A6/A7 |
| 集群树四步可用 | 集群树 UI（功能） | B1/B3/B9/B10 |
| 节点锚点 0×0、依赖子 SVG 命中 | **集群树 UI（hit-area/可访问性）** | B1 step1；DOM 探针 |
| B7 terminal 早于 confirm 且 reason 错 | **方法**（busy 窗短/树 prompt 被 bash 拒绝）+ 核终态归因 | B7 |
| root 读取失败 fetch-error | **核会话生命周期/核重启 + 主进程 fetch** | C-root2/C-smoke2 + app log |
| root 映射指针空 | **投影滞后**（in-flight 兜底可用） | agents.db kernel="" |
| 桥 state 503 vs 核 200 | **核桥适配** | D1b/D4/D5 |
| 核重启后历史会话核/桥 404 | **核生命周期 + 桥** | D2c/D3b |
| UI runId null | **UI 投影（runId 未投影）** | D layers |

## 4. 独立复核（叶）

- 独立复核叶：`ses_e029719b3ffeAXBMzxzIFUKxe5`，产物 `test_reports/r17_ui_falsify/VERIFY_LEAF.md`。
- 采纳其改判：B7 假 PASS→UNDECIDABLE；A1–A3 旧 oracle 假 PASS 不计；C-root2「agents.db 历史映射仍在」表述纠正为「映射指针空 + in-flight + fetch 502」；D 以 D1b/D4/D5 三例成立（其原判 D=1 因只计 determinate 案例；本报告以 determinate FAIL 计 3）。
- 时序说明：独立复核在 `D4/D5` 运行前完成（其 D=1 是**复核时点**的计数）；`D4/D5` 为复核后补跑，raw 证据 `runs/D4-*`、`runs/D5-*`，与 D1b 同一判据（核 `/state` 200 + event/seq 匹配，桥 503）。
- 复核指出的残余风险：`gate=warn` + `recipe_unknown`（诊断级）；`_state/tree_state.json` 非 run-scoped（跨 setup 错配风险，已在 C/D 记录 `kernel_id_basis`）；树 prompt `ping -n 240` 被 bash 拒绝（>180）→ 子节点快速完成、busy 窗口极短（B7 根因）；C-child/C-root 的 `detail_read_ok` 仅为「无 errorNote」的弱 PASS（task/report 正文为空）。

## 5. 合规 / 资源 / 清场

- F40 唯一入口；全部 case run-scoped 证据目录；无产品/核/桥/start_dev 写入；共享核/桥未重启；offset-59 未碰。
- 资源门：多次尝试因 `resource_avail_low` BLOCKED（外部 opencode 会话占用），未降门；成功案例起始 avail 6.8–8.6GB。
- 本报告**不宣称**全局闭合；R17 KPI（D_total）本轮不测量、不引用 1002/1016 判集群树 UI。

## 6. 复算命令

```powershell
python -c "import json,io,glob,os;[print(os.path.basename(os.path.dirname(p)),json.load(io.open(p,encoding='utf-8')).get('group'),json.load(io.open(p,encoding='utf-8')).get('verdict')) for p in glob.glob(r'D:\\eureka_agent\\test_reports\\r17_ui_falsify\\runs\\*\\result.json')]"
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17_ui_falsify/_harness/redfirst_r17f.py --case-id REDFIRST2 --evidence-dir <new-dir> --approved-overrun --approval-ref R17-UI-FALSIFY-instr
```
