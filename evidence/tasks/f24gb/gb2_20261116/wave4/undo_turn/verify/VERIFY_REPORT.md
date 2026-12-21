# f38 undo-turn 投影 · B3-V1 独立复验报告

> 复验叶：B3-V1（验证叶，只读被测源码 / 只写本目录）。
> 工作区：`D:\eureka_agent`；复验时间：2026-11-19（本地）。
> 纪律：G0 元纪律显式召回（叶角色，references/leaf.md）；全部执行经
> `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；每案代码级墙
> case≤120s / whole≤300s / step≤30s / stall≤30s（`--approved-overrun`,
> approval-ref `f38 B3-V1 independent verify case120/whole300`）。
> **本报告不采信实现叶的任何自述与证据**：所有判定来自本叶自写探针、自跑 HTTP、自算 oracle。

---

## 1. 六值总表（V-1..V-8）

| # | 项目 | 判定 | 归因（一句） |
|---|---|---|---|
| V-1 | 代码审阅 / 反投机 | **PASS** | diff 371 行全部为投影新增 + `build_checkpoint_view` 接线 + 导出；投影函数体内无测试名分支、无写死路径/turn_id、无 receipt/status 伪造；但「最早节点不投影」只是对编译器边界语义的**局部补偿**，不覆盖 ≥3 checkpoint（见 P-1） |
| V-2 | 投影不变量 a–h | **PASS** | a/b/c/d/e/f/g 全部实测通过（跨会话/跨分支零混入；4 个 path 逐字段对照 reverse 原文；covered 自算一致；turn_id 前缀+确定性+trigger 前向兼容；真实 symlink 空窗口不产 turn）；h：截断/读失败有 notes，**最早节点省略无 notes**（观察项，不影响主路径） |
| V-3 | 空计划 applied（C6） | **PASS（可达路径）** | 真实路径 5 类对抗（两 cp / 三 cp 同路径 / 三 cp 跨路径 / 仅 add / partial coverage）均无 `status=applied && applied=[]`；**合成 effect=unknown（当前 CUI 不可产出）可触发空 applied**，登记为潜在路径（L-1），不判产品红 |
| V-4 | 红先证三案 R1/R2/R3 | **FAIL** | R1/R3 PASS；**R2 在「≥3 个真实 checkpoint 且相邻窗口改不同路径」时失败**：`target.seq` 退到 cp1（应为 cp2），`applied` 含上一窗的 `note.txt`，文件被多撤一窗（数据越界） |
| V-5 | 真实 HTTP 端到端 | **FAIL** | 场景 A（两 cp 同路径）PASS：200 / applied=[note.txt] / complete / target=cp1 / 文件 v2→v1 / 端口 owner==桥 pid / 清理闭合；**场景 B（三 cp 跨路径）FAIL**：真实 HTTP 收据 `target.seq=1`（应 2）、`applied=["note.txt","other.txt"]`、`note.txt` 被撤回 v1 |
| V-6 | 证据对账 | **PASS（部分采信）** | manifest 13 件 sha256/bytes 全部复算一致、modified_sources 一致、时间序自洽、e2e 请求/响应/器械/清理自洽；**但覆盖仅 2 checkpoint，RED 输入为手工反事实载荷**→ 其 PASS 不能推出多回合正确 |
| V-7 | 写面/引擎零改动 | **UNDECIDABLE（引擎 PASS）** | 模块3/模块14-cui 全部 122 个 .py 与改前基线 sha256 逐条一致、零新增；保护面窗口内出现 `current-note.md` mtime 与 `.eureka/sessions.index.db-wal`，**均非本叶写**（本叶写面仅 verify/**），但本叶无法证明写者 → 归因不可判定，交主线程/人类确认 |
| V-8 | 回归（F40） | **PASS** | `test_u0_undo_turn_projection.py` PASS（6 tests, 6.7s）；`test_u0_gb2_endpoints.py` PASS（12s）；六值计数 2 PASS / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE / 0 STALL / 0 TIMEOUT |

**总裁定：FAIL**（P-1 产品缺陷：turn undo 会跨窗口多撤一窗）。

---

## 2. 发现的问题分级

### P-1【产品缺陷 · 阻断】连续 checkpoint 改不同路径时，turn undo 越界撤回上一窗

**现象（本叶实测，真实 CUI + 真实 HTTP 两处复现）**

DAG：cp1 = `note.txt` v1 → cp2 = `note.txt` v2 → cp3 = 新增 `other.txt`。
UI 语义（spec §3.1）：「撤销本回合」= 撤销最后窗口 `(cp2, cp3]`，目标 τ = cp2，只应撤 `other.txt`。

实测收据（私有桥 + 真实 HTTP，session `ses_b3v1_e2e_b`）：

```json
{"v":"eureka.undo.receipt/1","status":"applied","verdict":"complete","coverage":"complete",
 "target":{"seq":1,...},"applied":["note.txt","other.txt"], ...}
```

—— `target.seq=1`（应 2）、`applied` 2 项（应 1 项）、`note.txt` 实际被撤回 `v1`（应保持 `v2`）。
即「撤销最后回合」把**上一回合也一起撤了**（越界 / 多撤一窗 / 数据丢失）。

**根因链（投影与冻结语义的边界交互）**

1. 投影为每个非首节点产出 change，`seq = 本节点 seq`、`turn_id = 本窗口 turn`
   （`modules/模块0_核适配层/u0_gb2_endpoints.py:597-628`）。
2. 编译器 turn 选区是**闭区间 OR**：
   `c.turn_id == turn.turn_id or (turn.start_seq <= c.seq <= turn.end_seq)`
   （`modules/模块3_控制面闸门/undo_semantics/compiler.py:341-346`）——
   `start_seq` = 前一 checkpoint seq，于是**上一窗的 change 被算进本窗选区**。
3. 选区 required = `{note.txt, other.txt}`，但目标 cp2 的 `covered` 只含其后节点
   （`other.txt`；`compiler.py:423-428`），`_dominates(cp2, required)` 失败 →
   目标回退到 cp1（`compiler.py:494-537`）。
4. 执行器按 cp1 取累计 reverse，把 `note.txt` 与 `other.txt` 一起回滚
   （`modules/模块14_崔判官系统/cui/api.py:1205-1299,1343-1377`）。

**实现叶已知的一半**：代码注释明确写了「编译器 turn 选区一端含 start_seq…把它放进
changes 会被误算进下一个 turn 的选区」(`u0_gb2_endpoints.py:593-596`)，但只跳过
**index 0（最早节点）**；当 turn 数 ≥2 时，边界节点（index≥1）的 change 仍被上一窗
turn 的闭区间选中 → 复现。

**违反的锚点**：spec §3.1 字段语义（target=前一 checkpoint）、§4-2「不跨 turn 越界」、
§5.1 C3（`target.seq == 前一 checkpoint`）、checklist §3 硬闸门 2。

**复算命令**

```powershell
# 单元（真实 CUI，模块3 router + 模块14 executor）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/verify_projection.py `
  --case-id v1-unit `
  --evidence-dir test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/adapter_unit `
  --approved-overrun --approval-ref "f38 B3-V1 independent verify case120/whole300"
# → machine_projection.json samples.v4_3diff（target=1 / applied=[note.txt, other.txt] / note_after=v1）

# 真实 HTTP（私有桥）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/verify_e2e.py `
  --case-id v1-e2e `
  --evidence-dir test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/adapter_e2e `
  --approved-overrun --approval-ref "f38 B3-V1 independent verify case120/whole300"
# → machine_e2e.json scenarios.B_three_diff_paths.response.raw
```

**修复取向（需人类裁决，见 §5 闸门包）**

- A（推荐）：修编译器 turn 选区为 `turn_id` 独占（或 `start_seq < c.seq`），
  `compiler.py:341-346` 一处；属**语义 owner（模块3）**变更，本片非目标 → 需授权 + GN-004。
- B：接受降级语义（turn undo 只保证 2 checkpoint 场景；≥3 时 UI 仍会多撤）→ 与题目「UI undo 真正可用」冲突。
- C：投影侧只投影“最后窗口”的 changes：会让 T1 失去 change，选中旧 turn 时可能空计划；
  需同步改 spec 语义，且 C6 风险回升。

### P-2【观察 · 非产品红】投影 `notes` 未记录“最早节点省略”

`u0_gb2_endpoints.py:593-596` 故意不投影最早节点变更，运行时无对应 `notes` 条目
（`machine_projection.json` `checks[V2h-earliest-omission-trace].observation_no_note=true`）。
spec 未强制留痕，主路径不受影响；建议在 notes 里加 `kind:"omitted_earliest"` 便于审计。

### L-1【潜在路径 · 非当前可达】effect=unknown → 空 applied

合成视图（把真实投影的 `effect` 改为 `unknown`，当前 CUI `_build_reverse` **不会**产出
write/unlink 之外的 kind）→ 编译器可逆集为空 → 执行器返回
`status=applied, applied=[]`（`machine_projection.json.latent_observations`）。
属组合层空计划路径（CUI/编译器既有），当前不可达；若未来 reverse kind 扩展，需补守卫。

### L-2【观察】撤销后视图仍把“已被撤的窗口”列为 last_completed_turn

首次撤销后重建视图：被撤窗口的 change 仍在投影（undo marker 无 reverse 帧），
再次请求命中执行器幂等账本返回 `status=noop`（未产生空 applied）。
语义未在 spec 定义；登记观察，不判红。

### T-1【测试缺陷 · D-T3 夹具覆盖】实现叶 R2/e2e 只覆盖 2 checkpoint

其 e2e fixture 仅 `cp1/cp2` 同一路径一窗（`e2e_receipt.json.fixture`），因此其
`target.seq==cp1` 断言在该场景下**恒成立**，无法暴露 P-1；`red_first.json` 的 RED
输入是手工构造的反事实载荷（只能证明判据非恒真，不能证明系统不会产出坏收据）。
→ 归类 `D-T3`（fixture/环境覆盖缺陷）+ `D-T1`（oracle 覆盖不足，非恒真）。

### T-2【证据问题 · 轻微】red_first 消息文本误导

RED 正确失败时 `raised` 字段是断言消息“RED 反事实竟然通过…”，读者易误读为 RED 通过；
建议改为“判据已正确拒绝红输入”。不影响结论（本叶已复算 sha256 与语义）。

### D-1【文档/声明】C3 的通过范围被过度表述

tasks.md §6 记录 e2e PASS 与 `target.seq=1`，但未声明“仅覆盖 2 checkpoint”；spec §5.1 C3
未限定场景。P-1 表明 C3 不成立为一般命题。

---

## 3. 本叶 e2e 收据关键字段（自建探针）

| 字段 | 场景 A（两 cp 同路径） | 场景 B（三 cp 跨路径） |
|---|---|---|
| 私有桥端口 / pid / owner | 3839 / 3084 / 3084（owner==pid） | 6598 / 41040 / 41040 |
| `v` | `eureka.undo.receipt/1` | `eureka.undo.receipt/1` |
| `status` / `verdict` / `coverage` | applied / complete / complete | applied / complete / complete |
| `applied` | `["note.txt"]` | `["note.txt","other.txt"]` ← **应仅 other.txt** |
| `target.seq` | 1（= cp1，正确） | 1 ← **应 2** |
| `request_id` / `session_id` 回显 | `b3v1-A` / `ses_b3v1_e2e_a` | `b3v1-B` / `ses_b3v1_e2e_b` |
| 文件结果 | `note.txt` v2→v1（正确） | `note.txt` v2→v1（**越界**）、`other.txt` 删除 |
| 器械自检 | port_owner==bridge_pid ✓、guardian alive ✓、RSS≈122MB | 同 ✓ |
| 清理 | port_closed=true、bridge_pid_alive_after=false | 同 |

前置：`avail≈10760–11004MB`（≥6144）；共享桥 8770 仅观测（未连接/未重启）；
人类 Cherry 23333 未起；全程 `EUREKA_*` 隔离到 tmp。

---

## 4. 对实现叶证据的对账结论

| 证据 | 复算结果 | 结论 |
|---|---|---|
| `manifest.json` 13 件 sha256/bytes | 全部一致（`machine_recon.json`） | 自洽 |
| `modified_sources` 4 文件 sha256 | 与磁盘一致 | 自洽 |
| 时间序 | red_first(23:39:02) ≤ adapter result(23:39:02) ≤ manifest(23:39:22) | 自洽 |
| `e2e_receipt.json` | 请求/响应/文件/器械/清理 13 项全部对齐 | 自洽 |
| `red_first.json` 7 条 | GREEN 全 PASS / RED 全 AssertionError | 自洽（但 RED 为手工载荷） |
| 覆盖边界 | fixture 仅 cp1/cp2 | **不足**（D-T3） |

**采信等级：部分采信。** 文件级与自洽级可采信；**其“turn undo 可用”的功能结论不可采信**——
未覆盖 ≥3 checkpoint，而 P-1 在该场景下必现。其 e2e PASS 与本叶场景 A 一致（本叶独立复现
2-cp 正确性），与本叶场景 B 冲突（本叶独立复现越界）。

---

## 5. 未闭合项与闸门包

**闸门包（需人类裁决）**

1. **P-1 修复路径**（架构/契约级语义取舍，属 `AGENTS §4.11` 奠基性决策）：
   - A：授权修改 `modules/模块3_控制面闸门/undo_semantics/compiler.py:341-346`
     （turn 选区 `turn_id` 独占 / `start_seq < c.seq`）+ 契约测试 + GN-004；本片“模块3 零改动”随之放宽。
   - B：维持零改动，接受 P-1（turn undo ≥3 checkpoint 不可靠）→ 与目标冲突。
   - C：投影侧只投影最后窗口 + 修订 spec（C6/旧 turn 语义需重定）。
2. **V-7 归因**：`current-note.md` 在复验窗口内 mtime 更新（00:07:15），非本叶写；
   请主线程确认是否为其 G2/平台同步；`.eureka/sessions.index.db-wal` 属运行时自管（同类历史已登记）。
3. **dev UI 层 e2e**：继承 `BLOCKED(shared_bridge_old_code)`（共享桥 8770 旧代码；
   重启需跨支线协同），未做，不得写成产品红/绿。

**其余未闭合**

- L-1 潜在空 applied（合成，不可达）——建议加“非 write/unlink 帧 → 不投影 + note”守卫（投影内可做）。
- P-2 最早节点省略无 notes（可观测性）。
- L-2 撤销后旧窗口仍列 last_completed_turn（幂等账本拦下；语义未定义）。
- 生产端 `trigger="turn:*"` 埋点未做（前向兼容读取已验证）。

---

## 6. 证据路径清单（全部在本叶写面内）

```
test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/
├─ VERIFY_REPORT.md                     （本报告）
├─ W1_diff.patch                        （改前副本 ↔ 现文件 全量 diff）
├─ verify_projection.py                 （V-1/V-2/V-3/V-4 自建探针）
├─ verify_e2e.py                        （V-5 私有桥 + 真实 HTTP）
├─ verify_evidence_recon.py             （V-6 证据对账）
├─ verify_audit.py                      （V-7 引擎/写面审计）
├─ machine_projection.json              （32 PASS / 2 FAIL + samples + latent）
├─ machine_e2e.json                     （A 场景 PASS / B 场景 FAIL 原文收据）
├─ machine_recon.json                   （manifest/时间序/e2e 自洽）
├─ machine_audit.json                   （sha256 全一致 + mtime 窗口）
├─ adapter_unit/  adapter_e2e/  adapter_regress/  adapter_recon/  adapter_audit_final/
│    （F40 每案 result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）
└─ rerun_impl_test_evidence/            （回归复跑时实现测试的 red_first/report，避免覆写其目录）
```

器械自检：所有 adapter `orphans.json` 均为空；自起端口 3839/6598 已闭合；未连接/未重启
共享桥 8770、共享核、人类 Cherry。

---

## 7. 本叶越界写入

**0。** 本叶全部写操作 = 上述 `verify/**` 内文件（探针/证据/报告）。
未写：被测源码、实现叶证据目录、`public/**`、`.eureka/**`、rules、AGENTS、current-note、cherry。
（回归复跑实现测试时以 `UNDO_TURN_EVIDENCE_DIR` 指向 `verify/rerun_impl_test_evidence/`，
避免覆写实现叶的 10+3 证据。）
