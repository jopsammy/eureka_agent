# f38-undo-turn-projection · note（交接锚点）

> note 不是第五锚；承担三段交接 + 语义五字段。current-note 为全局权威，由主线程 closeout 维护（本任务禁写）。

---

## 1. 工程过程（已完成的 task/check，按顺序）

1. 人类裁决：立项，补投影，让 UI undo 真正可用。
2. 强制召回 `G0-zero-mask-meta-discipline-ritual`；点名锚定 → 主线程角色；读 `references/main-thread.md`。
3. 拓扑自查：多来源/多文件/自建产物 → 派两个只读侦察叶（P0-R1 / P0-R2，并行，无共享写面）。
4. P0-R1 已闭合：确认 CUI reverse delta 为真实源、CUI 无 turn 语义、`covered` 缺失会导致 `no_safe_checkpoint`、空窗口会产生空计划 applied、`leg` 必须 artifact、reason 枚举冻结。
5. P0-R2 已闭合：确认 UI 已完整支持 turn scope、第一片无需 cherry 写面、链路与 DOM 锚点明确。
6. S1 已闭合：写四锚（spec/topology/tasks/checklist/note）。
7. B2-I1（`ses_e10c821abffe50zXLI6E8JGyAW`）：实现投影 + 测试 + 证据。
8. B3-V1（`ses_e10ab8f1effeCKoKFZ9D0Ltyh5`）：独立复验 → **R1 FAIL（P-1 多撤一窗）**。
9. lead 锚点调优：`spec §3.1 start_seq = prev_seq + 1`；`§5.1 R2` 改为 ≥3cp 双夹具 + 反事实。
10. I1 续接修正（同一 task_id）：全量 changes + `start_seq=prev+1` + T6/T7/T8 + 3cp e2e。
11. V1 续接复验（同一 task_id）：**R2 全 PASS**，P-1/P-2/T-1/T-2 复核"已修"。
12. B5-UI（叶，2026-11-19）：dev-59（offset 59）真实 UI 端到端收口。前置门 15 项 PASS；UI 链路
    （更多→撤销→撤销上一回合→确认 OK，真实鼠标）到 verdict 锚点，DOM =
    `blocked/no_previous_turn`；场景 C blocked；场景 D 未观测到二次确认；清理 PASS；共享面 owner 不变。
13. B6-UI-SEED（叶，2026-11-19）：用 **CUI 公开 API 发布真实 checkpoint**（受控夹具，同一
    workspace/data dir，真实 CAS/reverse/coverage）后走**真实鼠标 UI 点击** → DOM
    `data-eureka-undo-receipt=1 / verdict=complete`，渲染层真实 fetch 200 `receipt/1 applied`，
    文件恢复、journal `undo_execution`、红先证 11 对全 PASS；产物 `wave4/undo_turn_ui/seed/**`。

---

## 2. 交接状态（三值）

- 已完成：P0 两叶侦察、S1 四锚、I1 实现（v2）、V1 独立复验（PASS 本片范围）、**B5-UI dev-59 UI 端到端**、**B6-UI-SEED 受控夹具 → 真实 applied**。
- **进行中 / 未闭合**：G2 收口（lead）、人类闭合裁决、E-1 定性、CUI 生产端接线、agent 写权限、场景 D 语义。
- 未开始：生产端 turn 埋点、UI `allow_partial`、cherry UI 观察项（需授权）。

---

## 3. 最终结果（已完成部分）

### 3.1 缺口与修复
- 缺口：`build_checkpoint_view` 的 `turns`/`changes` 恒空 → turn scope 永远 `no_previous_turn`。
- 修复（仅模块0 投影层）：`build_turn_projection` 从 `runtime.reverse_deltas_for` 构造真实 `ChangeRecord`；checkpoint 区间构造 `TurnRecord`；节点补 `covered`（可恢复覆盖）。
- v2 修正：`start_seq = prev_seq + 1`（编译器闭区间，旧值会吞上一窗 → 多撤一窗）；changes 全量投影（首窗 `turn_id=None`）。

### 3.2 关键实测（V1 独立）
| 场景 | target.seq | applied | 文件 |
|---|---|---|---|
| 2cp 同 path | 1 | `["note.txt"]` | v2→v1 |
| 3cp 跨 path | **2** | `["other.txt"]` | note 保持 v2；other 删除 |

收据：`v=eureka.undo.receipt/1`、`status=applied`、`verdict=complete`、`coverage=complete`。
反事实：断言 `target.seq==首 cp` / `applied==[]` 均 `AssertionError`（判据非恒真）。

### 3.2b UI 端到端实测（dev-59，2026-11-19）

| 环 | 实测 |
|---|---|
| 按钮 | assistant menubar「更多」→「撤销」（hover 子菜单）→「撤销上一回合」（无 priority）→ 确认 OK（真实鼠标） |
| intent | 渲染层 `fetch POST /api/session/ses_r6q5jxohwh7oc5uryulsik5e/undo`（bridge.log 12:46:08，200） |
| 桥/CUI | 新码 8770；CUI 数据目录 `…\eureka\cui\eed2ccbfb972e1fc` 存在但 **无 checkpoints.jsonl** |
| DOM 收据 | `data-eureka-undo-blocked="1"` + `-blocked-reason="no_previous_turn"`，文本「撤销被阻止 原因: no_previous_turn {"ref":null,"turns":[]}」 |
| applied | **未取得**（根因：无 CUI 生产端；叠加 agent 无写权限） |

证据：`test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/{report_ui_e2e,red_first,e2e_dom_receipt,cleanup}.json`。

### 3.2c UI 端到端第二片实测（受控 seed，2026-11-19）

| 环 | 实测 |
|---|---|
| 夹具 | `fixture=seeded_checkpoint_2cp`、`agent_write=false`；cp1 `seq=7`（root `6a3574…`）/ cp2 `seq=8`（root `a83845…`），均 `coverage=complete`、`session_id=ses_r6q5…`；发布后 `runtime.close()` → `lock.json` 释放 |
| 数据目录 | `%LOCALAPPDATA%\eureka\cui\eed2ccbfb972e1fc`（default dir，与桥一致；basename 比对 = true） |
| UI 点击 | 真实鼠标：更多 → 撤销 → `[data-eureka-undo-scope="turn"]`（无 priority）→ 确认 OK |
| DOM 收据 | `data-eureka-undo-receipt="1"` + `verdict=complete`；文本「状态: applied / 目标检查点: #7 … (complete) / 已应用 (1) sandbox/undo_turn_e2e/ui_seed_1324423532.txt / 冲突: 0 · 跳过: 0」 |
| 真实 fetch | `POST :8770/api/session/ses_r6q5…/undo` 200；intent `scope.kind=turn`；`receipt/1` `status=applied` `applied=[…]` `target.seq=7` `verdict=complete` |
| 文件 | 撤销后磁盘 = `ui-seed-v1-…-1324423532`（cp2 之前） |
| journal | `undo_execution`（status=applied / target.seq=7 / applied 同上） |
| bridge.log 旁证 | `instances/dev-58/logs/bridge.log`：`13:24:51 POST …/undo 200` |
| 红先证 | 11 对全 PASS（`applied_nonempty` / `target_is_prev` / `file_restored` / `blocked_absent` / `journal_undo_execution` / 器械自检…） |
| 场景 D | `confirm_modal_absent`（记录实际，不判红；与第一片同形） |
| 墙/清场 | 62.3s ≤120s；avail_min 11492MB；RSS 127.5MB；5232/9392/23392 FREE；8770(29264)/23336(9568)/23333(6728) 不变；orphans=[] |

证据：`wave4/undo_turn_ui/seed/{report_ui_applied,red_first_applied,e2e_dom_receipt_applied,seed_manifest,bridge_log_evidence}.json`
+ 适配器 10 件（`seed/ui-applied-59/**`）。变更档：`.trae/documents/20261119_模块0_f38 undo turn UI applied受控夹具.md`。

### 3.3 写面
- 仅 `modules/模块0_核适配层/u0_gb2_endpoints.py` + 新测试文件 + `wave4/undo_turn/**` + `tasks.md`。
- 引擎（模块3/CUI core）122 个 `.py` sha256 零差异；cherry/public/.eureka/rules/AGENTS/current-note 零写入。
- **第一片不需要 cherry 写面授权**（UI 已发 turn scope）。

---

## 4. 语义五字段

| 字段 | 内容 |
|---|---|
| 做到哪了 | 第一片端到端已通（私有桥真实 HTTP + 真实 CUI），V1 独立 PASS；**第二片以受控 seed 拿到真实 UI applied 收据**；待人类闭合裁决 |
| 为什么 | UI/桥/CUI 执行器均已就位，唯一缺口是投影与**生产端**；只补投影不动语义 owner 是最小侵入；turn 用 checkpoint 粒度并显式标注，避免伪造用户回合；生产端缺口未接线时，用 CUI 公开 API 发布真实 checkpoint 是唯一不触碰产品的验证路径 |
| 未闭合项 | G2 收口；E-1（既有 checkpoint-scope 空 applied）；**生产端缺口（DEFERRED_PRODUCER）**；agent 写权限；场景 D 语义；环境侧 apiKey 清空（外部）；UI allow_partial |
| 接续入口 | 人类裁决闭合 → 若批准：另批接线 CUI 生产端（dev 运行树 host/watcher）+ agent 写权限 + 场景 D「先 D 后 A」复测 + E-1 定性；证据在 `test_reports/f24gb/gb2_20261116/wave4/undo_turn/`、`wave4/undo_turn_ui/` 与 `wave4/undo_turn_ui/seed/` |
| 四锚读取 | 已读 spec.md / topology.md / tasks.md / checklist.md（2026-11-18，逐份自写自读；V1 复验时独立重读） |

---

## 5. 诊断草稿（EC-6 L1 静默记录）

- **D-1 turn 降级**：CUI 无回合语义，硬造"用户回合"= 伪造。采 checkpoint 区间 + `cp:` 前缀自证；若人类否，则需生产端 `trigger="turn:*"` 埋点（另批）。
- **D-2 covered 语义**：选"可恢复覆盖"而非"快照覆盖"，因为 `_dominates` 的真实目的就是确保目标能恢复选区，且执行器 `reverse_deltas_at_target` 正是该集合。
- **D-3 partial coverage**：bash 回合多 partial → `_safe` 拒绝。真安全门，不为"可用"放宽；UI `allow_partial` 需 cherry 授权，另批。
- **D-4 空计划 applied**：wave3 的 checkpoint-scope undo 实际是空 applied（changes 恒空）；本片证据显式断言 `applied` 非空，避免重演假绿。
- **D-5 session 过滤强度**：checkpoint.session_id 是"最后 ingest 事件"的 session，可能一 checkpoint 跨多 session；采 `== 请求 session` 严格过滤（None 不收）→ 宁可 blocked 不可误撤。
- **D-6 编号冲突**：`f38-cui-panguan-system` 已存在；本目录按人类指令命名，二者不同任务。
- **D-7 P-1 教训（工艺）**：`TurnRecord.start_seq` 是编译器**闭区间下界**，不是"上一 checkpoint seq"。窗口 `(prev, seq]` 必须写 `prev+1`。这类 off-by-one 只有 ≥3 checkpoint 多路径夹具才能暴露；2cp 夹具下 `target.seq==cp1` 恒真（T-1，D-T3/D-T1）。
- **D-8 独立性价值**：I1 自测全绿但漏 P-1；V1 三 checkpoint 夹具一击命中 → 独立复验不是形式。
- **D-9 E-1 定性**：checkpoint-scope 空窗 applied 是既有引擎行为；C6 的"无空 applied"应限定于 **turn（UI）路径**，否则会把引擎既有边界误判为本片缺陷。需人类确认。
- **D-10 current-note mtime**：I1/V1 均自证零越界；归因 `external_unattributed`（并行支线/平台同步），按 §4.15 记降级观察，不追责、不触碰。
- **D-11 dev 无 CUI 生产端（本轮 UI 收口结论）**：共享 CUI 数据目录无 `checkpoints.jsonl`，仓库内唯一
  生产 `create_runtime(` 是桥的请求作用域只读投影 → UI `applied` 结构性不可达，非投影缺陷。需另批接线。
- **D-12 agent 无写权限**：`eureka` agent 的 write 被治理拒绝（`tool_not_allowed`），agent 自行上交咨询裁决
  `adv-undo-turn-e2e-…`（awaiting_human）；机器不得代答。
- **D-13 cherry UI 观察**：agents 页 assistant round 状态滞留 PROCESSING → menubar 需 reload；composer
  Enter/真实鼠标发送失效（DOM click 有效）。属 MessageMenubar/输入栏，不在 H 行 f28 区段 → 闸门包。
- **D-14 工艺**：antd 下拉/子菜单在 portal，点击前必须**重新取 rect**（消息列表自动滚动会让旧坐标失效）；
  `MessageMenubar` 的 action 按钮是 `div.message-action-button`（非 `button`）。
- **D-15 环境（外部，非产品红）**：`~/.config/opencode/opencode.json` 的
  `Cherry-deepseek.options.apiKey` 于 12:11 被清空 → `start_dev` prokaryon 前置 **fail-loud**
  （`[ERROR] Cherry-deepseek.options.apiKey 缺失/为空`，进程退出 2）。B6 以 `--legacy-kernel` 启动：
  不读 provider 配置、不 spawn 核（lease 4096 陈旧 → canonical 探测 absent → WARN），共享桥 8770 attach
  正常，UI 会话/消息/撤销链路不依赖核。**未复制/写入任何密钥**（v47 纪律）。属环境侧待修，不是产品红。
- **D-16 器械（D-T2）**：CUI journal 是**帧文件**（`u32_le(len) || canonical_json || u32_le(crc32c)`），
  **不是 JSONL**；按行读会得「1 行 / 0 kinds」→ 会把真实 `undo_execution` 误判为缺失。已改为帧解码并加
  自检 `instrument.journal_frames_parsed`（frames>0 且 bad_frames=0 才允许判 journal 判据）。
- **D-17 器械（D-T2）**：共享桥 8770 的 stdout 落在 `test_reports/instances/dev-58/logs/bridge.log`
  （dev-58 guardian 启动），不在 `test_reports/bridge.log`；运行期桥日志扫描因此 0 命中。
  主判据仍是渲染层真实 fetch 的 CDP Network（request postData + response body + 200）；
  bridge.log 由 `bridge_log_evidence.json` 事后只读补齐。
- **D-18 工艺（写盘事故，已复原）**：`io.open(path,"w")` 会**先截断再校验参数**——一次「先 open(w) 再抛
  ValueError」的脚本把 `tasks.md` 截断为空。已按上下文原文完整复原（258 行，§1–§9 齐）。教训：改写锚点文件
  一律用编辑工具（精确替换），或先写临时文件再原子替换；不得在参数校验前打开目标文件。

---

- **D-19 口径（六值编码，非产品红）**：E1 的适配器 `result.status=FAIL / exit=2` 是**探针自身把「未取得 applied」编码为失败**；产品侧同一次运行的四值是 `BLOCKED`（诚实 blocked，无空 applied）。**不得把 E1 的 FAIL 当产品红、也不得把「UI 五环通」当 applied 绿**。E2 的 `PASS` 是受控 seed 夹具下的真实 applied。
- **D-20 8770 pid 漂移**：`35724` 在 11:28 已不存在；观察到的 owner 依次为 `19076`（07:16 启动）→ `29264`（12:59 启动），两者启动时间均晚于投影代码 mtime（00:20:35）。**不据此判产品红/绿**；最终以「进程启动时间 > 代码 mtime」+「E2 真实 applied 收据」双证。共享面本任务零重启、零 kill。
- **D-21 重复 undo**：E1/E2 两次均出现「第二次点击确认弹层不出现」（`confirm_modal_absent`），按 `UNDECIDABLE` 记录，不判产品红；建议「先 D（重复）后 A（正常）」另批复测，避免前次收据/弹层状态污染。

---

## 6. 审查记录

- V1 R1：**FAIL** — P-1 跨窗口多撤一窗（3cp 跨 path：target 退到 cp1、applied 两路径）；T-1 夹具仅 2cp。
- V1 R2：**PASS（本片范围）** — P-1/P-2/T-1/T-2 已修；V-1..V-8 全 PASS；新发现仅 E-1（既有边界）。
- 报告：`test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/VERIFY_REPORT.md`、`VERIFY_REPORT_R2.md`。
- B5-UI（E1，`ses_e0e23a381ffeau0Vh9rB2Y5nnY`）：UI 五环全通（按钮→intent→桥 200→CUI→DOM `blocked/no_previous_turn`）；applied 结构性不可达（无 CUI 生产者 + agent 写权限被治理拦为 `awaiting_human`）；adapter 探针 `FAIL(exit 2)` 属六值编码问题（D-19）。
- B6-UI-SEED（E2，`ses_e0dd5a71affeUB85BiX5GMki4z`）：受控 seed cp1/cp2（`complete`）→ UI 真实 applied：`receipt/1`、`verdict=complete`、`applied=["sandbox/undo_turn_e2e/ui_seed_1324423532.txt"]`、`target.seq=7`、文件恢复 v1、journal `undo_execution`；红先证 11 对全 PASS；adapter `PASS`（62.3s）。
- 两批均未改产品代码（`u0_gb2_endpoints.py` sha256 仍 `0fd08e23…`）；cherry 零写。

---

## 7. G2（全局锚点同步）

- `current-note.md` 本任务**禁写**（人类指令明确列入禁写面）。
- G2 = `N/A`（理由：本片不改变全局阶段状态；S5 W1 现状不受影响）。若人类要求同步，由主线程在授权后另行更新。
- B6-UI-SEED 同口径：`G2 = N/A`（仅新增本任务证据与受控夹具，不改全局阶段状态；未写 current-note）。
- note 不替代 current-note；本段仅记录"为何未同步"。

---

## 8. 终态处理

待人类闭合裁决后填写：吸收完毕 / 可归档。归档时保留 `test_reports/f24gb/gb2_20261116/wave4/undo_turn/**` 全部证据。

---

## 9. B1 生产端（叶实现，2026-11-19，**未闭合**）

> 角色：叶（P-1 实现叶，续接被系统中断的 B1 派发；上一轮零写入，本轮从零实现）。
> 台账：`actual_agent_id` = 当前叶会话（由拉起方 task 结果持有，本叶不可见，不臆造）。
> 本段只追加，不改写 §1/§2 的既有状态；G2 / current-note 归主线程。

**做到哪了**：新增 CUI checkpoint 生产端核心 + `python -m` 入口 + T1–T6/桥级集成测试；
经 F40 适配器连续 3 次 PASS（29.2–30.4s/次，avail_min ≈14.3GB，child RSS max 261MB，
orphans=[]）。真实 checkpoint：`seq=1/2`、`coverage=complete`、`session=ses_f38_prod_A`、
reverse 含 `x.txt` / `y.txt`；私有桥真实 HTTP `200` + `receipt/1 applied/complete` +
`y.txt` 恢复 `y0`、`x.txt` 保持 `x1`；红先证 10 case 全 GREEN=PASS / RED=`AssertionError`。

**为什么**：桥/投影/执行器均已就位；缺的是「桥 SSE → `fs.change` → `checkpoint`」这一段。
生产端以"只在发布期持锁 + 读盘核对 + 宁 partial 不伪 complete"接入，不改编译器/执行器/
CUI core，不改 cherry、不写 `start_dev.py`。

**未闭合项**：① 生产端**尚未接线到 dev 运行树**（本片禁写 `start_dev.py`）⇒
`DEFERRED_PRODUCER` 仅推进为"有可运行入口 + 核心"；② before 读盘与写盘固有竞态（极端
情况该回合 partial → 诚实 blocked）；③ `unlink` / bash 造成的变更不建模；④ `add`
（新建文件）的撤销未进本轮文件恢复断言；⑤ 人类/lead 闭合裁决。

**接续入口**：`modules/模块14_崔判官系统/cui/producer.py` +
`modules/模块0_核适配层/u0_cui_producer.py` + `tests/test_cui_producer.py`；证据
`test_reports/f24gb/gb2_20261116/wave4/undo_turn_producer/**`；变更档
`.trae/documents/20261119_模块0_接入CUI生产端.md`。

**四锚读取**：本叶按派发要求读 spec.md / tasks.md / note.md / checklist.md 原文
（2026-11-19，D:\eureka_agent\.trae\specs\f38-undo-turn-projection\）。

### 9.1 诊断草稿补充（EC-6 L1）

- **D-22 turn 序号续号**：`trigger="turn:<sid>:<n>"` 的 n 从既有 `checkpoints.jsonl`
  的 `turn:*` 记录续号（只读解析，容忍半行），避免生产者重启后 `turn:…:1` 撞号。
- **D-23 before 竞态**：观测端在 `running` 事件被消费时读盘，与工具写盘并发。生产端以
  "completed 读盘 + 与 `input.content`/`oldString→newString` 核对 + `after==before`
  视为不可判定" 三重手段降级；`after==before` 同时覆盖真实 no-op 写入，故只降级不产空变更。
- **D-24 锁作用域**：沿用 f38 L-1 纪律——每次发布新建 runtime，`finally` `close()`
  释放 `lock.json`；写锁冲突有界退避（默认 5 次 × 0.15s 递增），绝不长期占用写锁把
  桥/IDE 降级为 read-only。
- **D-25 夹具同步点（工艺/D-T3）**：私有桥 e2e 的 replay 服务器若在客户端消费
  `running` 帧前就写盘，会把 before 读成 after（假 no-op）。夹具用
  `checkpoints.jsonl` 计数作跨回合栅栏 + 回合内写盘延迟，**不放宽产品判据**；
  该竞态本身由 D-23 的产品降级兜底。

---

## 10. B1 段（P-1 producer 已实现 / P-2 与真回合 E2E = BLOCKED，2026-11-19）

### 10.1 P-1（叶 `ses_e0d7a6d2affe9u21r1sf3dW6mc`）

- 新增 `modules/模块14_崔判官系统/cui/producer.py`（`CheckpointProducer` / `normalize_event` / `feed` / `_finalize` / `_publish`）与入口 `modules/模块0_核适配层/u0_cui_producer.py`（stdlib SSE）。
- T1–T6 + 桥级真实 HTTP：`red_first` 10 case 全 GREEN/RED 两跑；真实 checkpoint（`seq=1,2` / `ses_f38_prod_A` / `coverage=complete` / reverse `x.txt`,`y.txt`）；私有桥 HTTP 200 `receipt/1 applied/complete applied=["y.txt"] target.seq=1`；文件 `y1→y0`、`x1` 不变；adapter 3 次 PASS（~29–30s）。
- 缺口：**未接进 dev 运行树**（`start_dev.py` 禁写）→ `DEFERRED_PRODUCER` 从「无实现」推进到「有可运行核心 + 入口」；真实回合 applied 仍不可达。

### 10.2 P-2（叶 `ses_e0d9e9324ffeKDqq29EqI6d9af`，只读）

- 非治理 agent **不可行**：dev-59 只有 eureka；非 eureka 会话无 kernel 镜像登记 → undo 取不到 sessionId（`no_session`）。
- eureka 写权限 = **Prokaryon 硬编码** `_WRITE_PREFIXES`（`builtin_tools.py:277-280`），非治理配置；**无实例级注入通道**；执行器与人类 Cherry 共用。
- 最小授权点 = `+"eureka": ("sandbox/undo_turn_e2e/",)` + 重启 23336 owner（影响人类 Cherry）→ **`BLOCKED(governance_write_denied)`**。
- 本批**未改** `modules/模块i_EurekaProkaryon/**`（不在写面且人类明确禁改生产治理配置）。

### 10.3 环境事实（推翻「8770 已生效」前提）

- 人类消息称 8770 owner=29264；本批开场实测 **8770 / 23336 / 23333 全部 FREE（无 LISTEN）**。
- 因此真实回合 E2E 的另一前置（dev attach 共享桥/核）也不成立；本批**未启任何共享端口**，未用 seed 冒充本段。
- 判定：`BLOCKED(infra_down + governance_write_denied)`；不据此判产品红/绿。

### 10.4 追加诊断

- **D-26 P-1 与 E2-seed 的区别**：P1 的 checkpoint 由 producer 从事件帧真实发布（非手工 seed）；E2 是手工 seed。两者都真实，但只有 P1 属生产路径。
- **D-27 生产端竞态**：before 读盘与工具写盘有固有竞态；producer 用「completed 读盘 + input 核对 + after==before 视为不可判定」降级 → 极端时该回合 partial（诚实 blocked），不伪造 complete。
- **D-28 非治理 agent 陷阱**：菜单可见 ≠ 可用。`MessageMenubar` 只看 `bridgeBaseURL`，但 undo 需要 kernel sessionId；非 eureka 会话会 `no_session`。不要用「菜单可点」当可行性证据。
- **D-29 共享执行器单点**：eureka 写白名单是进程级常量；任何放行都影响共享执行器全体会话（含人类 Cherry）。故「测试实例放行」在没有实例级隔离栈时**必然外溢**。
- **D-30 环境漂移**：本批前后 8770 owner（19076 → 29264 → down）多次变化；一律以实际 LISTEN + 启动时间/收据为证，不以人类口述 pid 为判据。

### 10.5 待人类裁决（三选一）

- **A** 授权 1 行写前缀 + 共享执行器重启窗口（影响人类 Cherry，需 §4.15 协同）。
- **B** 授权隔离测试栈（私有执行器 monkeypatch + 私有桥 + 实例 bridging），可不动共享面，但工作量大。
- **C** 接受 `DEFERRED_PRODUCER`，保留 P1 核心与 E2 seed 证据，真实回合 applied 另批。

---

## 11. U undo A 续接叶（2026-11-20，部分闭合；只 attach）

**做到哪了**：恢复前置 PASS（owner 10508/23188/5160/22648、23333 FREE、旧 sidecar 29264 脏值已记录）；1 行写前缀确认已加载（sha/diff 单行、kernel 启动晚于 mtime）；真实 UI 回合写入 `sandbox/undo_turn_e2e/rt_*.txt` 成功；空窗口真实 UI 撤销 = 诚实 `blocked/no_previous_turn`（PASS，红先证 3 对）。**真实 checkpoint / UI applied = BLOCKED**。

**为什么 BLOCKED**：① `u0_cui_producer` 只认 opencode 形状，dev 桥是 prokaryon（`tool.call`/`tool.result`/`session.terminal`）；② 测试侧转名适配器（仅形状、喂真实 `CheckpointProducer`）能收到 tool 事件，但该会话 live 流不投递新的 `session.terminal`（重连重放可见），producer 无 `idle` 触发 ⇒ `published=0`；③ 不伪造、不以 seed 冒充本轮。

**未闭合项**：生产端 prokaryon 事件适配（`DEFERRED_PRODUCER`）；桥会话 live 投递 `session.terminal` 缺失（infra）；本窗口真实鼠标点击被指针覆盖层吞（菜单/turn 项用 DOM click setup）；C14 BLOCKED；人类闭合裁决。

**接续入口**：`test_reports/f38/rc_20261119/undo_a/{resume_preflight.json,report_real_turn_blocked.json,report_real_turn_applied.json,probe_real_turn.py,probe_producer_bridge.py,manifest.json,orphans.json}`；变更档 `.trae/documents/20261119_模块0_undo_A写前缀与真回合E2E.md`；事故复盘 `.trae/documents/20261120_模块0_undoA叶卡死一级事故复盘.md`。

**四锚读取**：已读 spec.md / topology.md / tasks.md / checklist.md（2026-11-20，逐份原文读取）＋ `20261119_模块0_Rc回合轴证据指导.md §七`。

### 11.1 追加诊断（EC-6 L1）

- **D-31 事件词汇分叉**：opencode `message.part.updated` vs prokaryon `tool.call/tool.result/session.terminal`；`normalize_event` 只覆盖前者。适配层缺失是 `DEFERRED_PRODUCER` 的实质内容，不是配置问题。
- **D-32 live 投递缺口**：桥 `/api/event?session_id&after_seq=k` 重放可得 12 条 `session.terminal`，但同一连接后续 live 帧不含新 terminal ⇒ 单靠 SSE 无法在回合结束时定窗。
- **D-33 新鲜会话不可靠**：本窗口「添加会话 + reload + 输入」仍落回既有 kernel 会话（`/session` 仅 1 条），故本轮以「当前 newest 会话」为目标，窗口 = 本轮两次 write 回合。
- **D-34 器械修复**：`Page.bringToFront` + focus emulation 解 rc-menu 子菜单不挂载；portal 禁 `scrollIntoView`；本窗口 pointer overlay 吞真实点击（setup 用 DOM click，确认 OK 真鼠标）。
- **D-35 工具链**：PowerShell `Get-Content -Raw | Set-Content -Encoding UTF8` 会破坏 UTF-8 中文源码（本轮曾损坏 `probe_real_turn.py`，已整文件重写）；改锚点/源码一律用编辑工具。
- **D-36 产物畸形**：`probe_producer_bridge.py` 逐帧 readline 在 `--stall` 期间仍按 stop-file 轮询（2s socket timeout），退出时 `finally` 必写 report；终止该子进程须走 stop-file 而非 terminate（TerminateProcess 不跑 finally）。

---

## 12. P-3 CUI 生产端 prokaryon 适配（2026-11-20，叶；applied 可达）

**做到哪了**：`cui/producer.py` 原生识别 prokaryon（`tool.call` / `tool.result` /
`session.terminal`）并重建执行后 before image；`u0_cui_producer.py` 增加 session 定向 +
`after_seq` 桥 replay 终态补读（不改共享桥）+ stop-file + baseline + `--require-terminal`。
真实回合 E2E：cp 26/27 均 `complete`；真实鼠标 undo → DOM `applied/complete`、applied ⊆
本窗、`target.seq=26`（前一 cp）、文件 v2→v1（=reverse `before_hash`）、journal
`undo_execution status=applied`。空窗回归：producer `published=0`，UI `status=noop`，
不 applied、无回退。

**为什么**：prokaryon 的 `tool.call`/`tool.result` 在工具**执行后**追加，旧逻辑读盘
得到的是 after image（⇒ `no_effect_change`、变更集空）；live 段漏投新
`session.terminal` 且 live 帧无 `seq`，只能靠 replay 面（`after_seq`）连续补读定窗。
窗口以真实 checkpoint view 为准（长会话模型可能继续历史请求），不依赖特定 nonce 文件。

**未闭合项**：桥 live 段漏投 terminal（infra；已用 replay 兜底，桥未改）；replay drain
偶发 503/504（按无新数据重试）；DOM 收据中文乱码（判据按结构解析）；人类闭合裁决。

**接续入口**：`test_reports/f38/rc_20261119/undo_a/p3/**`
（`report_real_turn_applied.json` / `report_real_turn_blocked.json` /
`channel_a_result.json` / `adapter_applied_p3j/**` / `adapter_blocked_p3d/**` /
`adapter_channel_a_final/**` / `probe_real_turn_p3.py` / `test_producer_prokaryon.py`）；
变更档 `.trae/documents/20261120_模块0_undoA生产端prokaryon适配.md`。

**四锚读取**：已读 spec.md / topology.md / tasks.md / checklist.md（2026-11-20，逐份原文）。

### 12.1 追加诊断（EC-6 L1）

- **D-37 执行后事件序**：prokaryon `_append_tool` 先 `dispatch_tool` 再 append
  `tool.call`/`tool.result` ⇒ 生产端不可从磁盘取 before；用「上一窗口 after / 启动基线 /
  edit 反向」重建。
- **D-38 重放面 vs live 面**：session 定向 `/api/event?after_seq` 的 replay 段带 `seq`
  且严格连续（实测含 terminal），live 段无 `seq` 且漏新 terminal ⇒ gated 模式只吃带
  `seq` 的连续帧，seq-less 历史回放忽略。
- **D-39 锁语义**：producer 发布期持 CUI 写锁；E2E 读 view 的 runtime **必须 close()**，
  否则 UI undo 变 `read_only/write_locked`。
- **D-40 长会话上下文**：模型可能继续执行历史请求；E2E 的 applied 窗口取自已发布
  checkpoint 的 view，文件恢复用 reverse `before_hash`，不以「请求的 nonce 文件」为前提。

### 12.2 P-3 独立复验（2026-11-20，append-only）

- **结论**：applied / 通道 A / 原回归可独立复现为真；P-3 自述 blocked 项为 **UNDECIDABLE**（UI 实际 `status=noop`，不是 `blocked/no_previous_turn`）；独立 fresh-session blocked **PASS**。未发现 seed 冒充、空 applied、伪造 journal。
- **关键独立数字**：latest cp34 → target cp33；applied=`sandbox/undo_turn_e2e/audit_p3abnwspja0.txt`；文件 v2→v1，sha=reverse `before_hash`；journal `undo_execution status=applied target.seq=33 seq=140`；桥日志 200 @ 13:04:59；blocked fresh session `ses_467i5ep22mo6zejlstbmlbew`。
- **代码写面**：P-3 窗口仅 `cui/producer.py` + `u0_cui_producer.py`；`u0_http_bridge.py` 未改；`builtin_tools.py` sha 未变。
- **器械事实**：reload 后经 renderer store 选会话可致 UI visual `eureka` 与桥 madoka gate `chatbox` 漂移 → undo 503 `madoka_inactive` 且无 DOM blocked；本探针用 UI switch off→on 同步后 200。属器械 setup，不是 P-3 代码缺陷，但需登记。
- **task_id**：P-3 = `ses_e08e4a4faffe84gQy53N0kW48C`；独立复验 = `ses_e08be7cfbffezvfAJlDbFLJ7dv`。
- **残余**：桥 live 段仍漏投新 `session.terminal`（replay 兜底）；replay drain 偶发 503/504；DOM 中文乱码（结构解析）；人类闭合裁决。
