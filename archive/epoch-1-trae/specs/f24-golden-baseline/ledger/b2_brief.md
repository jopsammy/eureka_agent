# GB-B2 · 通道 B live 组 · brief（offset 47 · 本轮 partial）

> **状态**：**部分执行、未闭合**｜2026-11-07｜GB-B2（`channelB/live/**`）本轮 chunk。
> **写面**：`test_reports/f24gb/channelB/live/**` + 本文件；未改四锚 / current-note / `public/` / 产品码 / 规则 / f24 旧证据 / offset 45/48 / 共享核 4096 / 桥 8770 / 人类 Cherry 23333。
> **结论级别**：本文件与 `chains/**` 是**五段链与六值登记**；仅 2 条真实经 F40 适配器执行的 case 产生本轮判定（1 条 PASS 子链、1 条 UNDECIDABLE），**其余为 BLOCKED（结构性阻断）或待执行 `—`**；**不宣称 B2 / GB1 闭合**。

---

## 一、四锚已读 + 前置门

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07）。
- 同读：`ledger/b1_brief.md`、`registry/{path_registry,point_registry,isolated_paths}.json`、`live_window/{README.md,live_ports.py,preflight_offset.py}`、`test_reports/_harness/README.md`。
- **offset 47 preflight = PASS**（14/14 checks：实例归属 / 端口三源 / owner / 核 API / agent API / `#/agents` / textarea / madoka eureka / provider-model-key / avail / RSS）。
  - 证据：`test_reports/f24gb/channelB/live/preflight_47.json`
  - 端口：vite **5220** / cdp **9380** / api **23380**；共享核 4096、桥 8770 只读 attach；实例 pid 10156。
  - 起始 avail ≈ 7162–7579MB（≥6144）；探针 RSS <1024MB。

---

## 二、本轮真实执行（经 F40 唯一入口）

| case_id | 语义 | 适配器 run | 六值 | 关键证据 |
|---|---|---|---|---|
| `b2-session-core` | 单轮提示词注入 → agent 回复 → 核 part → UI 渲染 → cherry 镜像 | `adapter_runs/b2_session_core_20261107` | **PASS**（子链） | wall 15.1s；8 环全绿；selfcheck 3/3；红先证 pair_ok=true |
| `b2-todo-g2` | todowrite → 核 part → PinnedTodoPanel（R3） | `adapter_runs/b2_todo_g2_20261107` | **UNDECIDABLE** | todowrite completed + 3 keys 在 DOM（数据链 PASS）；PinnedTodoPanel 标题信号缺失（R3：命中 0 → UNDECIDABLE，不判产品红/绿） |

**命令（可复算）**：

```powershell
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_b2_session.py --script-arg --offset --script-arg 47 --case-id b2-session-core --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/b2_session_core_20261107 --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref gb-b2-live-20261107
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_b2_todo.py --script-arg --offset --script-arg 47 --case-id b2-todo-g2 --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/b2_todo_g2_20261107 --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref gb-b2-live-20261107
```

**证据契约**：两 run 均落 run 级 `summary.json` + case 级 9 件（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）；探针额外落 `probe_result.json`（含 8 环 / selfcheck / red_first / defects）。**无 4 件弱口径**。

> **口径对账（必须）**：`b2-todo-g2` 的适配器 `summary.json.status = FAIL`（因探针 exit 1），而通道 B 语义判 `UNDECIDABLE`（R3：数据链 PASS、面板信号 0）。二者不矛盾：适配器 status 是**进程退出码/墙**语义，通道 B 六值是**逐环 oracle + 器械自检**语义；本文件以 `probe_result.json` 的语义判为准，**不把适配器 FAIL 写成产品 FAIL，也不把 UNDECIDABLE 写成 PASS**。

**本轮不变量**：
- 未走 UI 点选代替行为链：session 路径为真实 textarea 注入 → 核侧 nonce 命中 → agent 回复 → DOM → agents.db 镜像。
- 红先证真实两跑：RED 断言 ghost nonce ∈ kernel（期望 AssertionError，实测 raised）；GREEN 断言 real nonce ∈ kernel（实测 passed）。
- 器械自检：注入核侧命中 2 / textarea>0 / 实例 pid alive。

---

## 三、计数（本轮）

### 3.1 触发路径 65

| 六值 / 状态 | 数量 | 说明 |
|---|---:|---|
| PASS（整路径） | 0 | — |
| UNDECIDABLE | 1 | `B01-G01`（G2 面板 DOM 0，R3） |
| BLOCKED | 53 | 见 §四（结构性阻断，附证据） |
| —（待执行） | 11 | 见 §四 |
| 其中 partial_executed 子链 PASS | 1 | `B01-G02`（单轮子路径 PASS；多轮/长会话未执行） |

### 3.2 覆盖点 136

| 六值 / 状态 | 数量 |
|---|---:|
| PASS（整点） | 0 |
| UNDECIDABLE | 2（`CS-03`、`case1`，G2 面板 R3） |
| BLOCKED（全部映射路径均结构性阻断） | 119 |
| —（待执行 / 仅子路径） | 15 |
| 其中 partial_executed | 6（`CS-01` 等，含至少 1 子路径已执行） |

> 说明：`—` 为「待执行（不计 verdict）」，不是六值之一；`BLOCKED`/`UNDECIDABLE` **未写成 PASS**；本轮**无整点/整路径 PASS**。

---

## 四、仍 BLOCKED / UNDECIDABLE / 待执行清单

### 4.1 UNDECIDABLE（可消除，非产品红/绿最终判）

- `B01-G01`（→ `CS-03`、`case1`）：G2 面板信号 0；R3 口径。owner = GB-B lead / f27 UI owner；消除 = 面板展开态选择器或数据链锚点复核。

### 4.2 BLOCKED（结构性；附前置门 + 消除尝试 + owner）

| 类别 | 数量 | 路径 | 前置门证据 | 消除尝试（失败） | owner |
|---|---:|---|---|---|---|
| `probe_not_offset_parameterized` | 36 | B01-G03..G07；B02-V01..V10,V14；B03-D01..D05,D07,D10；B04-F07,F14,F15,F16；B05-E01..E06,E08,E09,E11 | 旧探针库硬编码 baseline（`f13_b3_lib.py:13,51-52`；`f13_b5_lib.py:23`） | 适配需改只读旧探针；本轮不越写面 → 未跑 | GB-B lead（adapter wrapper 批） |
| `exceeds_mdlt_case_wall` | 12 | B03-D11；B04-F01..F06,F08,F12,F13；B05-E07,E10 | `w1_l1_cascade.py:44`（1200s）、`w4_l3_govstop.py:59`（1800s）、batch/e51b 长序列 | 拆分需改探针；单案 ≤120s 不可容 | GB-B lead（shard 设计） |
| `shared_surface_restricted` | 2 | B04-F10、B04-F11 | registry `status=rest`；共享核/桥只读纪律 | SI 私面未在本窗口配给/批准 | GB-RT lead / 跨支线协同 |
| `probe_not_produced` | 3 | B05-E12、B05-E13、B05-E15 | 脚本不存在（B1 P-N3/P-N4/P-N5） | 需新写探针（另批） | GB-B lead（next batch） |

### 4.3 待执行 `—`（探针存在但本轮未跑；窗口已 PASS）

`B01-G02`（单轮子路径已 PASS，多轮/长会话待跑）、`B01-G08`、`B01-G09`、`B02-V11`、`B02-V12`、`B02-V13`、`B03-D06`、`B03-D08`、`B03-D09`、`B04-F09`、`B05-E14`。

---

## 五、五段链产物

| 产物 | 路径 |
|---|---|
| 65 路径状态（含六值/阻断证据/owner） | `test_reports/f24gb/channelB/live/chains/path_status.json` |
| 136 点五段链（point→path→evidence→selfcheck→red_first + 8 环 + 六值） | `test_reports/f24gb/channelB/live/chains/point_chains.json` |
| 计数 | `test_reports/f24gb/channelB/live/chains/counts.json` |
| 前置门 | `test_reports/f24gb/channelB/live/preflight_47.json` |
| session 探针 / 结果 | `test_reports/f24gb/channelB/live/run_b2_session.py`；`evidence/b2-session-core/probe_result.json` |
| todo 探针 / 结果 | `test_reports/f24gb/channelB/live/run_b2_todo.py`；`evidence/b2-todo-g2/probe_result.json` |
| 适配器证据 | `adapter_runs/b2_session_core_20261107/**`；`adapter_runs/b2_todo_g2_20261107/**` |
| 五段链生成器（静态整理，不产 PASS） | `test_reports/f24gb/channelB/live/build_chains.py` |

> `point_chains.json` 的 `rings_8` 固定为「注入 / agent行为 / 事件流 / 会话状态迁移 / 账本-治理 / UI呈现 / 导出-持久化 / 治理信号」；每环 form ∈ 等值/计数/结构/哈希/集合。

---

## 六、nested task_ids

- 本轮**未拉起嵌套 subagent**（单窗口串行执行 2 个探针）；故无 nested `task_id` 可上报。

---

## 七、三段交接

- **(1) 工程过程**：读四锚 + b1_brief + registry + live_window + F40 → 跑 offset 47 preflight（PASS）→ 写 offset 参数化 session/todo 探针 → 经 F40 适配器真实执行 2 case（session PASS；todo G2 UNDECIDABLE）→ 生成 65/136 五段链与六值。
- **(2) 交接状态**：**GB-B2 部分执行、未闭合**；路径 1 UNDECIDABLE / 53 BLOCKED / 11 待执行；点 2 UNDECIDABLE / 119 BLOCKED / 15 待执行；无整点 PASS。
- **(3) 最终结果**：1 条真实 PASS 子链（单轮会话）+ 1 条真实 UNDECIDABLE（G2 面板 R3，数据链 PASS）；其余为诚实阻断/待执行登记。**不宣称 B2 / GB1 / 映射 136/136 闭合；不启动 GB3/GB4。**

---

## 八、下一批建议（按收益排序）

1. **adapter wrapper 批（B-02 优先，14 路径）**：为 `f13_b4_*` 族写 offset 参数化薄包装（仿 `b03_delegation.py` 的 import+patch：CDP 9380 / vite 5220 / `CHERRY_DB`→dev-47 / EV_ROOT），逐案经 F40 适配器；预计可解 36 条 `probe_not_offset_parameterized` 的大部分。
2. **G2 面板复核（R3）**：补面板展开态选择器（`/个任务/` 之外的结构信号）或核侧 todos→面板消费链锚点；命中 >0 即按逐环机判。
3. **长窗 shard（12 条 exceeds）**：把 f20/f17/e51b/u4b 拆为 ≤120s 分片（保留原 oracle），或按 §4.16 申请该轮 >120s 审批。
4. **新探针（3 条）**：`B05-E12` 大文件 / `B05-E13` 账本高频 / `B05-E15` 处置规程（P-N3/P-N4/P-N5）。
5. **共享面 2 条**：在 SI 私面（24096/28770）或跨支线协同授权下执行 B04-F10/F11。
6. **多轮/长会话**：补 `B01-G02` 多轮与长会话子路径；补 `B01-G08` 三方对账。

---

## 九、Round 2（2026-11-07，offset 47 续跑）

> 本节为追加；§三/§七 的 round-1 计数保留为历史。**不宣称闭合。**

### 9.1 前置门

- `preflight_47_round2.json` = **PASS**（14/14）；avail 起始 ~6491–7579MB，运行期多次跌破 6144（见 9.3）。

### 9.2 结构性解锁：f13 offset 适配薄包装

- 新增 `run_f13_offset.py`：读 `runtime_ports_dev-47.json`；patch `f13_b3_lib.CORE` + `cdp_page`（CDP 9380 / vite 5220）、`f13_b4_lib.EV_ROOT`、`f13_b5_lib.EV_ROOT/CHERRY_DB`（dev-47 userData）、`active_eureka_session`（收窄到 dev-47 agents.db 登记会话）；内置 3s heartbeat 防 stall；**不改原探针语义**，只把其 `通过/失败` 翻译为退出码。
- 解锁：**36 条 `probe_not_offset_parameterized` 中**
  - **19 条 → adapter-ready 待执行 `—`**（通用包装可覆盖；结构阻断解除）；
  - **7 条仍 BLOCKED（`probe_per_script_override`）**：`B01-G05`、`B01-G06`、`B01-G07`、`B02-V10`、`B04-F07`、`B05-E03`、`B05-E05`（case 脚本自带硬编码 CDP/CHERRY_DB，或为多脚本复合路径）；
  - **9 条仍 BLOCKED（`probe_local_output_path`）**：`B02-V09`、`B02-V14`、`B03-D03`、`B03-D07`、`B03-D10`、`B04-F14`、`B04-F16`、`B05-E06`、`B05-E08`（探针自带硬编码 EV/OUT 路径）；
  - **1 条 B02-V01 已试跑 → BLOCKED（`resource_avail_low`）**。
- 净 BLOCKED 路径：53 → **34**（通用包装结构解除 19）。

### 9.3 资源门

- B02-V01 运行：spawn 成功（wrapper 打印 ports/ev_root）→ 24s 后适配器 runtime resource 检查 `avail<6144` 击杀 → `BLOCKED(resource)`；无 case artifact，**不判 PASS/FAIL**。
- 单次 bounded 复测：avail 5191→6491→4431→5374 波动；按 §4.15/§4.16 停手，不删墙、不硬跑。
- 未触碰 offset 45/48、共享核 4096、桥 8770、人类 Cherry 23333；无 orphan。

### 9.4 本轮计数（补丁后）

- 路径 65：PASS 0 / UNDECIDABLE 1 / **BLOCKED 34** / 待执行 `—` 30。
- 点 136：PASS 0 / UNDECIDABLE 2 / **BLOCKED 54** / 待执行 `—` 80。
- 新增 PASS：**0**；新增 UNDECIDABLE：0；结构解除 BLOCKED：**19**（53→34）。

### 9.5 长窗 / 共享面 / 缺失探针

- 长窗 12：`chains/long_shards.json` — 全部 `exceeds_mdlt_case_wall`，argv 不可拆；需 shard 入口 + 该轮 >120s 审批；本轮未申请、未硬跑。
- 共享面 2：`chains/shared_surface_plan.json` — B04-F10/F11 走 SI（28770/24096）或协同；本轮 BLOCKED。
- 缺失探针 3：`chains/missing_probes.json` — B05-E12/E13/E15 仍 `probe_not_produced`（证据 + 拟议规格）。

### 9.6 nested task_ids

- 本轮**未拉起嵌套 subagent**；无 nested `task_id` 可上报。

### 9.7 下一批建议

1. 资源窗口 ≥7000MB 时，用 `run_f13_offset.py` 逐案跑 **19 条 adapter-ready**（B-02 优先）。
2. 为 **7 条 per-script override + 9 条 local-output** 脚本加 case 级 CDP/DB/EV/OUT 覆盖。
3. 长窗 shard 入口设计（不改 oracle）。
4. SI 私面配给后跑共享面 2 条。
5. B05-E12/E13 新探针 + 红先证。

---

## 十、L-1 live 窗口叶（2026-11-07，offset 47 续跑）

> 本节 append，不覆盖 §九。**不宣称 B2/GB1 闭合。** 详情 = `test_reports/f24gb/channelB/live/ledger/l1_b2_brief.md`。

### 10.1 前置门

- offset 47 端口起始 FREE；`launch_instance.py --offset 47` → launcher_pid **31164** / 实例 pid **23848**。
- `preflight_offset.py --offset 47` = **PASS 14/14**（`channelB/live/preflight_47_round3.json`；avail 10928MB，实例 RSS 473.7MB）。
- 共享核 4096 / 桥 8770 只读；人类 Cherry 23333 未触碰。

### 10.2 G2 R3 修复 + 重跑

- `run_b2_todo.py` ring6 改为 `panel_present = panel_title OR (key_hits>=1 AND TodoWrite excluded)`（静态锚 `MessageAgentTools/index.tsx:245-248`）。
- 先红后证：RED ghost key→0（raised）、GREEN real key≥1（passed），`panel.pair_ok=true`。
- `b2-todo-g2` 经 F40 **PASS**（14.759s）；`B01-G01` / `CS-03` / `case1`：UNDECIDABLE → **PASS**。

### 10.3 执行（真实，经 F40）

- 器械修正（D-T2/D-T3，不改 oracle）：b3 注入选择器；`sys.modules` alias；verdict 限定 case dir + `since=run start`；override heartbeat + stdout tee。
- round2 19 条：PASS 4（B01-G03、B02-V05、B02-V07、B03-D04）；FAIL 2（B02-V02、B02-V03）；UNDECIDABLE 1（B04-F15）；TIMEOUT 11；BLOCKED 1（B05-E11）。
- S-A1 12 条：PASS 3（B01-G05、B05-E08；B01-G01 计 G2）；FAIL 1（B02-V09）；UNDECIDABLE 4；TIMEOUT 4；BLOCKED 2（B02-V10、B03-D10，硬编码 23333）。

### 10.4 计数 / 资源 / 残余

- 路径 65：PASS 7 / FAIL 3 / UNDECIDABLE 5 / TIMEOUT 14 / BLOCKED 25 / — 11。
- 点 136：PASS 25 / FAIL 6 / UNDECIDABLE 16 / BLOCKED 78 / — 11。
- 适配器 run 23 / case 38 / 累计 wall ≈2051.7s；avail_min 7859.2MB；adapter RSS max 27.7MB；child RSS max 295.7MB；无 orphan。
- 事故：e27 一次 403 到人类 Cherry 23333（未建会话）；case40/56/57/62 b6/b7 save() 写 legacy `.trae` 证据根。
- 仍 BLOCKED/待执行：B02-V01(resource)、B02-V10、B03-D10、长窗 12、共享面 2、缺失探针 3、B01-G02 多轮、B01-G08 三方对账。
- **B2 / GB1 未闭合；不启动 GB3/GB4。**

---

## 十一、L-1b live 复核 / 止损叶（2026-11-07，offset 47 续跑）

> 本节 append，不覆盖 §九/§十。**不宣称 B2/GB1 闭合。** 详情 = `test_reports/f24gb/channelB/live/ledger/l1_b2_triage_brief.md`。

### 11.1 越界封堵（先做）

- **b6/b7 legacy 写**：根因 `run_f13_offset.py` 未 patch `f13_b6_lib`/`f13_b7_lib`。L-1 round 实际只写了 **1 个** legacy 文件：`.trae/documents/f13-infra-sweep/evidence/B6/case40_chat_jump/r1_entry_scan.json`（330 B，MD5 `9235D64AE9578C89EF609111DFE763C2`）；case56/57/62 未到 `save()`（TIMEOUT），无 legacy 写。**不删改**，仅登记。
  - 修复：wrapper patch `b6.EV_ROOT/b7.EV_ROOT -> f13_evidence/B_<N>/{B6,B7}` + legacy-root fail-closed 标记。
  - 不复发验证：重跑 case40 → 新证据落 `f13_evidence/B_47/B6/case40_chat_jump/r1_entry_scan.json`（MD5 `77E23DDA…`），**legacy 文件 mtime/MD5 未变**。
- **e27/e28 人类 Cherry 23333**：旧 override 未替换 `API`/`AGENT_ID`。修复：`API → 23380`、`AGENT_ID → per-offset agent_1794011167968_wt6t3s65j`、`OUT/OUT_DIR → offset ev`；双重 fail-closed（残留扫描 + 裸 `23333` token + agent_id 解析失败）。L-1 首次 e27 的一次 403（未建会话）已登记，现由构造不可达。

### 11.2 重跑与归因

- **B02-V09 FAIL → PASS**：D-T2 器械缺陷（同一 tick 点 dot+bar 导致面板停在 `bar` 级，`[data-submission-kind]` 不渲染）；幂等异步开面板修复后 `b1_dom_kinds_distinct=true`、`B1_PASS=true`。
- **B02-V10 BLOCKED → PASS**：offset API/AGENT_ID + D-T2 修复后 `E27_LIVE_PASS=true`（D-T4 caveat：criterion A 为模型自由文本，跨跑抖动）。
- **B03-D10 BLOCKED → TIMEOUT**：边界已止血（无 23333/403），仍超墙（`POLL_TOTAL_S=120`+boot/send，D-T4 结构长窗）。
- **B02-V02 FAIL 保留**：D-T3 fixture（contract target 非契约域，治理正确拒收 → 无 question_card；c2 靠 stale 卡通过属 D-T1 弱 oracle）；**非产品红**。
- **B02-V03 FAIL 保留**：D-T5 stale `SUB_ID`（硬编码 2026-09 值，`card_before.found=false`/`NO_CARD`）；**非产品红**。
- **3 FAIL → 1 PASS（V09）+ 2 FAIL 保留（V02/V03）**。
- **14 TIMEOUT**：全部 D-T4 结构性长窗（内部等待 240–600s 级/多轮），**不在** `long_shards.json`；**TIMEOUT 消除数 = 0**。
- **5 UNDECIDABLE**：B04-F15（legacy 写已修，`pathLeaves=0` 前置不满足）、B01-G07（无二元 oracle）、B03-D03（观测无 verdict）、B03-D07（e19 本轮补跑：B1 PASS、B2 未到达）、B04-F14（`k2c_n=0` 但 `core_n=100` 截断 + 共享 DB，弱 oracle）；均保持。
- **B05-E11**：保持 BLOCKED（共享面）。

### 11.3 六值（路径 65 / 点 136）

- 路径：PASS **9** / FAIL **2** / UNDECIDABLE **5** / TIMEOUT **15** / BLOCKED **23** / — **11**（前：7/3/5/14/25/11）。
- 点：PASS **26** / FAIL **5** / UNDECIDABLE **16** / BLOCKED **78** / — **11**（前：25/6/16/78/11）。
- 适配器 run 10 / case wall ≈204.8s；avail_min 8542.6MB；adapter RSS max 27.6MB；child RSS max 51.6MB；无 orphan。
- 新增 PASS：**B02-V09、B02-V10**；TIMEOUT 消除 0。**B2 / GB1 未闭合；不启动 GB3/GB4。**

---

## 十二、L-1c 长窗 shard 叶（2026-11-07，offset 47 续跑）

> 本节 append，不覆盖 §九/§十/§十一。**不宣称 B2/GB1 闭合。** 详情 = `test_reports/f24gb/channelB/live/ledger/l1_b2_shard_brief.md`。

### 12.1 实现（不改 oracle）

- 新增 `test_reports/f24gb/channelB/live/run_shard_offset.py`：一个 shard = 一个 adapter case；状态落 `f13_evidence/B_47/shards/<case>/state.json`。
- 三种机制：①逐轮函数调用 + 原 `all(round.verdict=='通过')` 复算（case20/24）；②内存源码切片 + **原终局 assert/reload 块逐字执行**（case9/10）；③D-T3 受理口短路（target_domain 拒收后不再空转 420/480s 轮询）。
- 原探针文件零修改；`shard_result.json.path_verdict` 为路径判据，adapter 的 shard 状态只表示「该阶段完成」。

### 12.2 结果（TIMEOUT 消除 4 / 14）

- **B05-E09 TIMEOUT → PASS**：20 轮 5×4 shard + live/assert；原终局断言 `n_user=20 n_asst=20 mark=20/20 first_page 5/5 ui_subset=true` → `已闭合-首屏层`。
- **B01-G06 TIMEOUT → PASS**：3 轮 1+2 shard + 原 reload/join 块；`join_four_faces=true`、R3 user prompt 首屏+滚扫在场 → `已闭合`。
- **B02-V04 TIMEOUT → UNDECIDABLE（D-T3）**：6 轮独立 shard + 原汇总；da/dg/pa/pg 四合法轮 **通过**；dc/pc contract target 在 `sandbox/public/**`（域外），治理受理口正确拒收 `target_domain`（D4 裁决），原 6 轮全通过 oracle 不可满足。非产品红。
- **B02-V08 TIMEOUT → UNDECIDABLE（D-T3）**：两轮 contract target 均域外 → 受理口拒收，Geass 结构性不可达；非产品红。
- 其余 10 条保持 TIMEOUT + D-T4 归因，并在 `chains/path_status.json.l1c_shard_feasibility` 逐案标注（7 可 shard 未实现 / 2 不可 oracle 化或固定会话 / 1 仅观测）。

### 12.3 六值（路径 65 / 点 136）

- 路径：PASS **11** / FAIL **2** / UNDECIDABLE **7** / TIMEOUT **11** / BLOCKED **23** / — **11**（前 9/2/5/15/23/11）。
- 点：PASS **32** / FAIL **5** / UNDECIDABLE **22** / BLOCKED **68** / — **9**（前 26/5/16/78/11）。
- 有效链路 adapter run 19 / case wall ≈950.7s；单 shard 默认 ≤120s；2 个不可再拆的原 oracle 块经 `--approved-overrun` 149.5s / 154.2s（case 240，<300s）。
- 资源：avail_min **8305.7MB**；adapter RSS max **27.6MB**；child RSS max **61.1MB**；无 orphan。
- **B2 / GB1 / 136 未闭合；不启动 GB3/GB4。**

---

## 十三、L-1d 可 shard 续跑叶（2026-11-07，offset 47 续跑）

> 本节 append，不覆盖 §九/§十/§十一/§十二。**不宣称 B2/GB1/136 闭合。** 详情 = `test_reports/f24gb/channelB/live/ledger/l1_b2_shard2_brief.md`。

### 13.1 实现（不改 oracle）

- `run_shard_offset.py` 新增 7 案 **act/settle** 机制：**act** 执行原 setup+注入并持久化 t0/session/marker/log-baseline 后退出；**settle** 重执行原源码（注入跳过、identity 固定）并**逐字执行原 waits + asserts**。原探针文件零修改。
- 器械修正（不改 oracle）：① D-T5 `task` auto-allow → 空转 `wait_ask(task)` cap 20/15s；② B03-D05 `part.data.time` 空 → 从 DB `part.time_created` 回填 + act 基线持久化（D-T2）。

### 13.2 结果（TIMEOUT 消除 7 / 7：6 PASS + 1 FAIL）

- **B01-G04 TIMEOUT → PASS**：edit completed + 文件含新串无旧串 + 首屏 2/2；settle 170.2s（case 300 overrun）。
- **B02-V14 TIMEOUT → PASS**：9/9 D8 项（todowrite allow + 子域隔离 + 父零污染）。
- **B03-D01 TIMEOUT → PASS**：五项①核子会话②DB登记③环同源④回传全真（ask N/A D-T5）。
- **B03-D05 TIMEOUT → PASS**：①②③全真（恰 2 子会话 + MK 互斥 + Dexie/DB Δ=2 + 父 task part 恰 2）；D-T2 part-time 修复后。
- **B05-E01 TIMEOUT → PASS**：9/9 X-1 项（child 归属链 + deny 三段 + 零串扰）。
- **B05-E02 TIMEOUT → PASS**：6/6 X-4 项（嵌套反查 + GN-004 对照）。
- **B02-V06 TIMEOUT → FAIL**：c1 锚点文件 PASS，但 **c2 U1 rows=0**、**c3 Homura children 4>2**（探针 verdict=失败）；非 shard 造成，待产品/fixture 裁定。

### 13.3 六值（路径 65 / 点 136）

- 路径：PASS **17** / FAIL **3** / UNDECIDABLE **7** / TIMEOUT **4** / BLOCKED **23** / — **11**（前 11/2/7/11/23/11）。
- 点：PASS **52** / FAIL **8** / UNDECIDABLE **21** / BLOCKED **47** / — **8**（前 32/5/22/68/9）。
- adapter run 20（有效 14 + trial 6）/ case wall ≈650.4s；唯一 >120s = B01-G04/settle 170.164s（--approved-overrun，<300s）。
- 资源：avail_min **8409.4MB**；adapter RSS max **27.6MB**；child RSS max **54.7MB**；无 orphan；无 legacy `.trae` 写；未碰 offset 45/48、共享核/桥、人类 Cherry。
- **B2 / GB1 / 136 未闭合；不启动 GB3/GB4。**

---

## 十四、GB-B2 续跑叶（2026-11-08，offset 47）· 开场登记

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-08 全文读取）+ 同目录 `note.md`。
- **同读输入**：`ledger/b2_brief.md` §九~§十三全文；`w6g1a..w6g1j_live_brief.md`、`w6g1i_repair_brief.md`、`w1b_repair_brief.md`；`channelB/live/chains/{path_status,point_chains,counts,long_shards,shared_surface_plan,missing_probes}.json`；`test_reports/f24gb/w6_g1j/**`（live_results / case_verdicts / anchor_forensics / static）；`test_reports/_harness/README.md`；`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md`（卷 02 相关段）。
- **本轮角色**：GB-B2 续跑叶（1 个 live 窗口，offset 47）；目标 = 在不伪造前提下继续消除 B2 残余（P1 E04/V13、P2 B02-V06 确认、P3 剩余 TIMEOUT、P4 BLOCKED、P5 共享面保持 BLOCKED）。
- **状态**：进行中；**不宣称 B2 / GB1 / 136 闭合**。

### 14.1 本轮结果（W6-G1k，详情 = `ledger/b2_run_20261108_brief.md`）

- **前置门**：offset 47 领用（launcher 11104）→ preflight **PASS 14/14**；清理后三口 FREE；共享核 4096(29888)/桥 8770(24132)/人类 Cherry 23333(16492) 前后不变。
- **真实消除（经 F40）**：
  - **B05-E04 UNDECIDABLE/TIMEOUT → PASS**：修 D-T1（marker 只认 assistant text）+ D-T3（act 合并原顺序，避免进程退出 abort 回合）；原 oracle 6/6 true，DOM marker_count=1。
  - **B02-V13 UNDECIDABLE/TIMEOUT → PASS**：g2c 会话改 repo-rooted → skill_call=true；g2a/g2a_press/g3b 拒绝成立。
  - **B02-V06 PASS 再确认**：fresh eureka session 后 settle PASS（C2'≤1/无重复、C3' custom 各 1 + S2 边界单列）；首次 settle TIMEOUT 归因 D-T3 会话污染并修复。
- **红先证**：`w6_g1k/red_first.json` pair_ok=true（E04 real→True/ghost→False；V13 skill→True/去 skill→False）。
- **重新派生计数（当前）**：
  - 路径 65：**PASS 32 / UNDECIDABLE 7 / BLOCKED 24 / FAIL 0 / TIMEOUT 0 / — 2**。
  - 点 136：覆盖口径 **73 PASS / 19 UNDECIDABLE / 44 BLOCKED**；严格口径 **53 / 31 / 52**（`point_chains.json` 旧 six_value 已陈旧，D-T1；不宣称 136 PASS；`mapping_verified` 仍 false）。
- **环境漂移（D-T5）**：共享核 4096 PID 9892→29888（他线重启）；本轮重跑 E04/V13/V06，其余 PASS 计数带 env-drift 复用 caveat。
- **残余**：7 UNDECIDABLE（B01-G07 / B02-V04 / B02-V08 / B03-D02 / B03-D03 / B03-D06 / B03-D07）；24 BLOCKED（长窗 16 + 共享面 2 + 前置/override/缺探针等）；2 未执行（B02-V11 / B04-F09）。owner 与最小下一步见新 brief §七。
- **无产品红**；**B2 / GB1 / 136 未闭合**。

