# GB2 Wave2 · L-C live 执行报告（B2 抽样 / RT2 续跑 / A2 资源类）

> 叶：L-C（live 执行）｜组：f24-golden-baseline / GB2 Wave2｜日期：2026-11-18
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（下称 F40）。六值原样；`BLOCKED` / `UNDECIDABLE` **不写成 PASS**。
> **状态声明：未宣称 B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合。** 本报告只交付本叶观察到的六值与归因。

---

## 0. 一句话结论

| 组 | 结果 |
|---|---|
| **器械（前置）** | **D-T2 真因已修并红先证**：`kernel_sessions()` 只吃裸数组，prokaryon 返回 `{"sessions":[...]}` → 静默 0。修后同一端点 **legacy=0 / patched=50**，红先证 C1–C7 `pair_ok=true` |
| **B2 抽样** | 执行 **7 案**：**4 PASS**（session-core / delegate（再裁定）/ cluster-tree / reload-reconcile）、**3 UNDECIDABLE**（todo-g2 / d10-delegate / multiturn）；**0 产品红**。覆盖 10 个 registry 点（其中 case26/case28 为**部分覆盖**） |
| **RT2 续跑** | 22 案逐案复核：**20 UND + 1 BLOCKED + 1 PASS**（与 Wave1 口径一致，**"19 UND" 为委派文字读数差**）。查询面可用性已改正：record/cluster-tree **可用**，undo/idempotency **仍缺**，HSG **仅信号面** |
| **A2 资源类** | 4 片经 F40 以 `--rss-limit-mb 2048 --approval-ref f24-GB2-2048-PERMANENT-20261116` 复跑：**L3-b / L3-c / L5-b / L5-a = FAIL（shard 级）**，但逐案归因后**主因 = D-T5 陈旧 oracle（GN-004 不再需要 awaiting_human）**，**不判产品红**；L5-c 维持 `UNDECIDABLE(si_not_provisioned)` |

---

## 1. 器械修复（D-T2）与红先证

### 1.1 缺陷
`test_reports/f39/w7/live_20261105/live_common.py::kernel_sessions()` 只接受裸 JSON 数组；prokaryon 核 `GET /session` 返回
`{"sessions":[{"session_id","state","updated_at_ms","parentID",...}],"next_cursor":...}`，`GET /session/{sid}/message` 返回
`{"session_id","messages":[{"message_id","role","parts":[{"type","data":{...}}]}]}`。⇒ 旧读层静默返回 `[]`，Wave1 的全部 B2/RT2 `UNDECIDABLE` 由此而来。

### 1.2 修法（**测试侧，零产品改动**）
`wave2/live/dialect.py` 在 `live_ports.prepare_live` 边界上把方言载荷归一化为现有探针期望的形状（`id` / `time.updated` / `info.role` / `parts[].text`），并保留原始字段：
- 不改 `live_common.py`、不改产品码、不改共享核/桥；
- **不伪造**：不可读 → `list_readable=false`＋`errors[]`，绝不与"确认为空"同形。

配套的四项器械加固（均测试侧）：① 注入前**总是**重开新会话（terminal 会话 409 吞 prompt）；② kernel→cherry 镜像行**有界 settle 读回**（`settle_exhausted` 显式上报）；③ kernel 端口**按存活性解析**（`live_ports` 硬编码 4096 且在任一键不匹配时整表回退）；④ runner 每 5s 写 `PROGRESS` 心跳（模型回合静默 >30s 会误触 30s stall）。

### 1.3 红先证（两跑制，`evidence/red-first-dialect-r2/red_first_dialect.json`）
| 判据 | RED（故意错期望→必须 AssertionError） | GREEN（正向→必须通过） | 结果 |
|---|---|---|---|
| C1 旧读层对 dict 载荷返回 0 | 断言 legacy>0 → raised | legacy==0 | ✅ |
| C2 新读层对同一载荷返回行 | 断言 patched==0 → raised | patched>0 | ✅ |
| C3 合成 dict 3 行归一化 | 断言 0 行 → raised | 3 行且 `parentID`/`time.updated` 正确 | ✅ |
| C4 合成 messages 归一化 role/text/tool | 断言幽灵文本存在 → raised | `assistant_text=="echo-NONCE"`、`tools==["task"]` | ✅ |
| C5 不可读必须显式上报 | 断言 readable=True → raised | readable=False 且 count=0 | ✅ |
| C6/C7 镜像 settle 区分有/无 | 幽灵 sid 有行 → raised | 已知 sid 有行 | ✅ |

**live pair：`legacy_count=0` / `patched_count=50`（同一端点、同一次运行）**，`pair_ok=true`。
复算：`python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/gb2_20261116/wave2/live/red_first_dialect.py --script-arg --out-dir --script-arg ... --case-id w2-lc-redfirst-dialect`
证据：`adapter_runs/redfirst_dialect_r3/`（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` 齐备）。

---

## 2. B2 抽样（7 案 / 10 点）

> 五段链（点→路径→证据→自检→红先证）逐案见 `ledger.json`；此处给六值与关键读数。

| # | case_id | offset | 六值 | wall | 关键读数 | 覆盖点 |
|---|---|---|---:|---|---|---|
| 1 | `B2S-session-core` | 46 | **PASS** | 26.0s | 8/8 环：nonce 进核+进 DOM、busy→idle、会话行 `updated` 前进、**cherry 镜像行 1.6s 内落地** | CS-01（单轮） |
| 2 | `B2S-todo-g2` | 47 | **UNDECIDABLE** | 7.0s | 注入与回合成立；agent 明确回答工具集**无 `todowrite`**（f701_echo/task/bash/read/write/governance_submit） | CS-02 |
| 3 | `B2S-d10-delegate` | 47 | **UNDECIDABLE** | 109.1s | 主会话 assistant **空回复**；D10 oracle 三通道（DOM/回填日志/DB 子行）全 false；但核内确有 **Homura 子会话**（`ses_2jbe…`）答"锚点已写入 .anchors/S2_步1.json"，锚点文件存在 | B03-D10 |
| 4 | `B2S-delegate` | 46 | **PASS（再裁定）** | 10.7s | 子会话 `ses_xtfk…` 且 `parentID==根`；子 nonce 在子消息中；父回复回带根 nonce | CS-13 / case26 / case28（后两者**部分**） |
| 5 | `B2S-cluster-tree` | 47 | **PASS** | 3.8s | 50 行窗口、15 条 `parentID` 边、34 根；反查集合==核真值；幽灵父=空 | case30 / CS-16 / S5-05/06（查询面半） |
| 6 | `B2S-reload-reconcile` | 47 | **PASS** | 34.8s | reload 自检 `timeOrigin` 变+`nav_type=reload`；核真值 2→2 不变；历史内容点击后可见 | case6 / CS-19-a |
| 7 | `B2S-multiturn` | 47 | **UNDECIDABLE** | 65.5s | 4 次尝试：terminal 吞 prompt / 上交面板吞 Enter / 注入后核侧 40s 内无该 nonce 会话 | case9 / CS-01（多轮） |

**为什么只有 7 案（低于 10–20）**：① 本窗口 **offset 46 与 47 不能同时重开**——实例同时监听 `api` 与 `api+1`，dev-46 的 23379 与 dev-47 的 23380 相邻，dev-46 重启时 `start_dev` 直接因 23380 被占退出；② 47 的渲染层有一次长期残留「上交面板」吞 Enter，加固后仍有 2 次注入未被核侧观测到；③ 时间配额优先给了 RT2 与 A2（重载件）。**未执行的 B2 点见 §6 残余**。

**`B2S-delegate` 的判定口径（重要，未静默）**：首跑（batchC，offset 46）记录的 verdict 是 `UNDECIDABLE`，原因是当时的判据 v1 要求"必须看到 `task` 工具 part"——而 prokaryon `/message` 载荷**根本不投影 tool part**（全库观测到 0 条 tool part）。判据 v2 改为按**效应链**判定（子会话 `parentID==根` ∧ 子 nonce 在子消息 ∧ 父回复回带根 nonce），**同一份已记录证据**满足三条 ⇒ 记为 **PASS（再裁定）**，原始 `probe_result.json` 未被修改。随后三次补跑（在**新 boot** 的 47 上）均未完成：`r2`/`r4` = `UNDECIDABLE(inner_step_timeout，CDP 单步 >30s)`、`r3` = `BLOCKED(resource_avail_low 5149MB)`。即：**PASS 来自首跑证据 + 修正后的判定规则，补跑受器械/资源限制**，证据见 `evidence/b2s-delegate*` 与 `adapter_runs/b2_delegate_r{2,3,4}`。

### 2.1 必须上报的两条 B2 观察（不是产品红）
1. **`b2s-todo-g2` 的 `6_ui_render` 是假阳性（D-T1）**：探针把注入提示词里回显的待办标题算成 `PinnedTodoPanel` 命中（`panel_present=true` 而 todo 工具 part 为 0）。本轮判定顺序在它之前短路，**未产出假绿**，但该环不能作绿证。
2. **`d10` 的判定层把"回合结束"当成"已尝试委派"**：本回合 assistant 为空，而 Homura 子会话实际运行并写了锚点。按原判定层会打印 `product_red`，本叶改判 `UNDECIDABLE`（核真值与 oracle 通道分歧，无法裁定产品红）。

---

## 3. RT2 续跑（22 案）

证据：`evidence/rt2-readjudicate/rt2_readjudicate.json`（`selfcheck.pair_ok=true`、`red_first.instrument_pair.pair_ok=true`）。
逐案 `oracle` 原文 + `oracle_source` + 查询面事实 + 判定，全部写入该 JSON（`cases[]`）。

### 3.1 口径差复核（19 vs 20）
- 权威逐案账本 `wave1/rt2/rt2_ledger.json`：**`UNDECIDABLE=20` / `BLOCKED=1` / `PASS=1`（共 22）**。
- 委派文字「19 UND」**少 1**；`wave1/rt2/ledger.json` 的 "22 PASS" 是 **adapter status**，不是产品结论。
- ⇒ **以逐案账本 20 UND 为准**；本叶未改写 Wave1 证据，只在报告中记口径差。

### 3.2 查询面改正后的事实（L-B + 本叶实测）
| 面 | 实测 | 结论 |
|---|---|---|
| record | 会话→上交列表 200；真实 submission id → status 200（`execution_failed`）；cross-section 200（5 检查点，`contract_version=2.0.0`）；ledger-tail 200（200 条事件） | **可用** |
| cluster-tree | `:23336/session` 行含 `parentID`（本窗口 50 行/15 边/34 根） | **可用（派生）** |
| HSG | signal/latest、signal/log 200；`/api/hsg/anchor` **404** | 部分（PRODUCT_GAP） |
| undo | 核 `/session/{id}/undo` 404、桥 `/api/session/{id}/undo` 404 | **缺**（PRODUCT_GAP） |
| idempotency | `/api/idempotency` 404；仅 `/api/capability/semantics` 200（策略投影） | **缺**（PRODUCT_GAP） |

### 3.3 可解锁 vs 仍阻塞
- **RT-S5-01 可解锁到 2/3 子句**：`a) record 字段集合==契约 2.0.0`——**200 条真实治理事件**逐条对 `public/schema/governance_event_log` 2.0.0 校验：`missing_field=0`、`bad_enum=0`、`extra_field=0`；`b) submission.status 与 checkpoint.closure_status 分离`——`submission_statuses={execution_failed}` vs `closure_statuses={已闭合,未闭合}`，**词表不相交**；`c) inconsistent_record.accepted==0`——需要一条"不一致记录"写入面，**无安全夹具 → 未执行**。⇒ **UNDECIDABLE（2/3 子句成立，非 PASS）**。
- **仍阻塞**：S5-03/04（undo）、S5-07（HSG anchor/fold）、S5-08（幂等）= **PRODUCT_GAP**；S5-09/10（无安全受保护路径夹具）；S5-11（本窗口一次只能持 1 个 offset）；S5-12/13（无基线）；S5-14（无 store handle）；S5-02/05/06（缺受控多轮/挂起窗口）。
- **BLOCKED**：S5-15（D-T5 三源陈旧前提）。**PASS**：S5-16（静态器械审计，静态可复算）。
- **不得伪造**：本叶**未**新增任何产品端点、**未**把"面可用"写成 PASS。

---

## 4. A2 资源类（2048 口径）

| 片 | 六值 | wall | child RSS max | 审批引用 | 归因 |
|---|---|---:|---:|---|---|
| **L3-b** | FAIL | 45.2s | **1057.0MB** | `f24-GB2-2048-PERMANENT-20261116` | **D-T5 陈旧 oracle** |
| **L3-c** | FAIL | 192.2s | **1058.3MB** | 同上 | 2 通过 / 1 **D-T5** |
| **L5-b** | FAIL | 83.0s | 522.4MB | 同上 | 3 通过 / 2 **D-T5** / 1 **D-T3**（私有核启动超时） |
| **L5-a** | FAIL | 43.3s | 506.2MB | 同上 | 杀核恢复 PASS / 桥投影 **D-T5** |
| **L5-c** | UNDECIDABLE | — | — | — | `si_not_provisioned`（维持） |

### 4.1 L5-a / L3 / L5-b 的归因（分三类，不合并）
**主因 = D-T5（陈旧 oracle）**，证据是本轮真实响应：
```
status: executing
decision: {value: allow, rationale: "GN-004 观察入口：无授权语义，无需人类裁决；仅事务留痕"}
dispatch: {agent: GN-004, child_session_id: ses_e11dd0830ffeIFACX86wFNiW6e}
```
而失败断言是 `assert status == "awaiting_human"`（`test_gn004_chain.py:116`、`test_contract_anchor_chain.py:50`、`test_timing_injection.py:72/333`、`test_fault_injection.py:144`）。
**GN-004 自 2026-11-16 语义切薄后不再要人类裁决**（AGENTS §四-8 / `governance_event_log` 2.0.0），故这些断言期望的是已被移除的行为 ⇒ **测试口径陈旧，不是产品回归**。
**次因 = D-T3**：L5-b 的 I-06 在 setup 阶段私有核 `:12462` `/api/health` 超时（fixture flake）。
**D-T2**：L5-a 日志另见桥锚定探针指向死掉的 **4096**（私有核在随机端口）——环境归因，与 oracle 归因分开登记。
**产品红：0 条**（本轮无一条断言在"行为已发生且 oracle 仍为假"的前提下失败）。

---

## 5. 资源与共享面

| 指标 | 值 |
|---|---|
| 采样 | **99 条**（每 30s，17:20:14–18:19:23，`resources_samples.jsonl`） |
| `avail_min` | **5342MB** @17:23:19（**双实例 boot 峰值**）；清理后 11750MB；**测试窗口内未再低于 6144**（第二次掉门见下） |
| `cpu_pct_max` | **91%** @17:55:16（模型回合 + CDP），无新增负载后回落 |
| `mem_use_pct_max` | **81%**（同期 boot 峰值） |
| 实例树 RSS max | dev-46 **1302MB** / dev-47 **1561MB**（boot 峰值；稳态 556–851MB） |
| 子进程 RSS max | **L3-c 1058.3MB**、L3-b 1057.0MB（>1024，**2048 永久审批覆盖**）、L5-b 522.4MB、L5-a 506.2MB、B2-d10 49.3MB |
| 适配器 RSS max | 29.2MB |
| mem-cleaner | 手动 WinMemoryCleaner **2 次**：① 17:23:23（双实例 boot 后）5756→11750MB；② 18:28:30（delegate 补跑前）5149→9828MB。F40 `--mem-cleaner` 本轮 **0 次**（手动清理均先于 spawn） |

> **第二次踩门（如实记录）**：18:26 为补跑 delegate 重启 dev-47 后，适配器在 18:28:07 以 `BLOCKED(resource_avail_low)` 拒绝 spawn（`avail=5149MB`）——**门按设计生效，未 spawn**。清理后 9828MB 再跑，结果 `UNDECIDABLE(inner_step_timeout)`。采样器已于 18:19 停止，故该次读数取自 `adapter_runs/b2_delegate_r3/result.json`（非采样行）。

| 共享面 | 进入前 | 退出后 |
|---|---|---|
| 核 23336 | pid 9712 | **pid 9712**（未重启/未替换） |
| 桥 8770 | pid 28480 | **pid 28480**（未重启/未替换） |
| 人类 Cherry 23333 | pid 19856 | **pid 19856**（未触碰） |

**清理**：`dev-46` / `dev-47` 均 `own_ports_all_free=true`、`pids_still_alive=[]`、`shared_unchanged={23336:true,8770:true,23333:true}`（`stop_dev46.json` / `stop_dev47.json`）。`dev-45` 未 boot（23379 被 dev-46 占用，`start_dev` 拒绝并退出）。
**孤儿**：本叶 **0**；`orphans.json` 记了两个非本叶进程（PID 15292 `start_dev.py`，创建于本叶开工前；dev-58 的 electron 树）——**未触碰**。
sampler 已退出（99 条后 `sampler_exit`）。

---

## 6. 残余 / 阻塞（owner + 最小下一步）

| # | 项 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| R-1 | **A2 suites 的 `awaiting_human` 断言**（5 处） | D-T5 | A2/L3/L5 测试 owner | 按 GN-004 2.0.0 语义改为 allow/executing/dispatch 判据；改后复跑 L3-b/c、L5-a/b |
| R-2 | `b2s-multiturn` 多轮链未建立 | UNDECIDABLE | L-C 后续 / B2 owner | 用 `open_fresh_session` 后先读回"新会话已注册"再注入；或改用单案单注入的 3 个独立点 |
| R-2b | `b2s-delegate` 补跑未完成（新 boot 实例上 CDP 单步 >30s） | UNDECIDABLE | L-C 后续 | 首跑证据已满足 v2 判据；若需独立 PASS，应在长期运行实例上跑，或把 `snap`/`ensure_madoka` 的单步墙下调并重试 |
| R-3 | `b2s-d10-delegate` 核真值与 oracle 通道分歧 | UNDECIDABLE | D10 owner（f13/f24） | 修 D10 判定层（要求非空回复或已见子会话），并核对子会话镜像行缺失 |
| R-4 | 待办/G2 面板无法执行 | config/product gap | agent 配置 owner | 在 eureka 工具集补 `todowrite`，或书面确认该点不适用 |
| R-5 | `todo` 探针 `6_ui_render` 恒真风险 | D-T1 | B2 测试 owner | 命中改为只数 `PinnedTodoPanel` 容器内文本 |
| R-6 | undo / idempotency / HSG anchor 端点缺席 | PRODUCT_GAP | 产品侧（人类裁决） | 接线 URSL undo 与幂等面，或登记为已知缺口 |
| R-7 | `/session/:id/children` 404 | PRODUCT_GAP | f34 owner | 树可由 `parentID` 派生；确认消费方是否必须专用端点 |
| R-8 | dev-46/dev-47 **不能同时重开**（api 与 api+1 相邻 23379/23380） | 环境事实 | 下一波调度 | 选 offset 时至少隔 2（如 46 与 48），或改用非相邻段 |
| R-9 | 多实例 boot 峰值踩穿 6144 门 | 资源观察 | 下一波 | boot 前先清理（本轮已做），boot 时串行并留 ≥2GB 余量 |
| R-10 | 未执行的 B2 点（case8 diagnostics 导出、case11/12/13 工具面、case18/19/20/21 治理三型、case33/34/35 并发） | 未执行 | 下一波 | 按 §2 的器械（`run_probe.py`+`probe_common`）扩展，注意 R-8 的 offset 隔离 |

---

## 7. 复算命令（提要）

```powershell
# 器械红先证
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave2/live/red_first_dialect.py `
  --script-arg --out-dir --script-arg test_reports/f24gb/gb2_20261116/wave2/live/evidence/red-first-dialect-r2 `
  --case-id w2-lc-redfirst-dialect --case-timeout-s 60

# B2（以 session-core 为例）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave2/live/run_probe.py `
  --script-arg --probe --script-arg session --script-arg --offset --script-arg 46 `
  --script-arg --settle-s --script-arg 70 `
  --script-arg --case-id --script-arg b2s-session-core `
  --script-arg --out-dir --script-arg test_reports/f24gb/gb2_20261116/wave2/live/evidence/b2s-session-core-r5 `
  --case-id w2lc-b2s-session-core-r5 --case-timeout-s 120

# RT2
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave2/live/rt2_readjudicate.py `
  --script-arg --out-dir --script-arg test_reports/f24gb/gb2_20261116/wave2/live/evidence/rt2-readjudicate `
  --case-id w2lc-rt2-readjudicate --case-timeout-s 120

# A2（L3-b）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave2/live/a2/run_l3_w2.py `
  --script-arg --only --script-arg L3-b --case-id w2lc-a2-L3-b `
  --case-timeout-s 300 --whole-timeout-s 300 --approved-overrun `
  --approval-ref f24-GB2-2048-PERMANENT-20261116 --rss-limit-mb 2048
```

---

## 8. 边界与声明

- 写面：`wave2/live/**`（新建，追加式）＋ `wave2/unlock/` 与 `wave2/live/a2/` 的**本叶新文件**；未改 `channelB/live/**`（Wave1 探针原样复用）；未改产品码 / `public/**` / `.eureka/**` / rules / 根 `AGENTS.md` / `current-note.md`。
- 共享面零触碰（核/桥/Cherry 的 owner 前后一致）；未重启、未 kill。
- 六值原样：`BLOCKED` / `UNDECIDABLE` 未改写为 PASS；超时未写成空/0。
- **未宣称**：B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合。
