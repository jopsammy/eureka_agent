# f38-undo-turn-projection · tasks（执行面）

> 三值状态：`已闭合` / `未闭合` / `当前不可判定`。批次按拓扑 §6。
> 台账纪律：`actual_agent_id` 逐字取自 task 工具返回的 `task_id`；缺则写"当前不可判定"。

---

## 0. 四锚读取记录（lead）

```
四锚已读: spec.md / topology.md / tasks.md / checklist.md
路径: D:\eureka_agent\.trae\specs\f38-undo-turn-projection\
时间: 2026-11-18（本轮，逐份自写自读）
```

---

## 1. 批次表

| 批次 | 任务 | [P]组 | 状态 | 判据 | 回退点 |
|---|---|---|---|---|---|
| B0 | P0-R1 后端投影源侦察 | P0 | 已闭合 | 报告含 file:line + 三值 | — |
| B0 | P0-R2 UI/写面侦察 | P0 | 已闭合 | 报告含 file:line + 授权判定 | — |
| B1 | S1 四锚 + 设计 | — | 已闭合 | 四锚齐 + spec §4 不变量可判 | P0 |
| B2 | I1-a 投影实现 | I1 | 未闭合（V1 已 PASS，待人类闭合裁决） | 契约测试 + 真实 runtime 用例 | 改前快照 |
| B2 | I1-b 红先证 R1/R2/R3 | I1 | 未闭合（V1 已 PASS） | 两跑制记录（含 3cp 反事实） | I1-a |
| B2 | I1-c 证据 10+3 | I1 | 未闭合（V1 已 PASS） | 文件齐 + sha256 + C6/C7/C8 | I1-a/b |
| B3 | V1 独立复验 | — | 已完成（PASS；R2 复验） | 六值 + 器械自检 + 独立 e2e | I1 产物 |
| B5 | E1 UI e2e（真实 dev-59） | E1 | 未闭合（UI 五环 PASS 至诚实 blocked；applied 结构性不可达） | 按钮→intent→桥→CUI→DOM 逐环 | 无产品改动 |
| B6 | E2 UI applied（受控 seed） | E2 | 未闭合（**UI 真实 applied 收据达成**；产品 producer 缺口 DEFERRED） | 真实 receipt + 文件恢复 + journal | 夹具可重放 |
| B7 | B1 P-1 CUI 生产端（producer） | P1 | 未闭合（实现 + T1–T6 + 桥级 e2e PASS；未接 dev） | 真实 checkpoint + applied/complete | 私有端口/进程内 |
| B8 | B1 P-2 写权限 | P2(侦察) | **BLOCKED(governance_write_denied)** | 最小授权点 + 回滚 | 不改共享面 |
| B9 | B1 真实回回合 UI e2e | — | **BLOCKED(infra_down + write_denied)** | 真实回合→applied | 见 §11 |
| B4 | G2 + 交付 | — | 待启动 | G2=N/A 理由落 note | — |

---

## 2. Subagent 执行台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| P0-R1 | P0 | general | 后端投影源侦察报告（正文） | `ses_e10d76e1dffeiH2fTKHkRuDoZY` | 本文件 §3-R1 | —（无组级共享产物；两份报告由 lead 汇入 S1） | — | 已完成 |
| P0-R2 | P0 | general | UI/写面侦察报告（正文） | `ses_e10d737d9ffeqL3Nd2DE4CoQtY` | 本文件 §3-R2 | —（同上） | — | 已完成 |
| B2-I1 | I1 | general | 投影实现 + 测试 + 证据 | `ses_e10c821abffe50zXLI6E8JGyAW` | `test_reports/f24gb/gb2_20261116/wave4/undo_turn/` | —（单叶，无组级契约） | 改前 `u0_gb2_endpoints.py` 快照 | 未闭合（待 V1 独立复验） |
| B3-V1 | — | general | VERIFY 报告 + 探针 + 适配器证据 | `ses_e10ab8f1effeCKoKFZ9D0Ltyh5` | `test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/` | —（单叶，独立性要求） | I1 产物 | 已完成（PASS 本片范围） |
| B5-E1 | E1 | general | UI e2e（五环 + blocked/跨会话 + 证据） | `ses_e0e23a381ffeau0Vh9rB2Y5nnY` | `test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/` | —（单叶） | 无产品改动 | 未闭合（五环 PASS 至 blocked；见 §8） |
| B6-E2 | E2 | general | UI applied（受控 seed 夹具 + 真实收据） | `ses_e0dd5a71affeUB85BiX5GMki4z` | `test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/seed/` | —（单叶） | 夹具可重放 | 未闭合（applied 达成；DEFERRED_PRODUCER） |
| B7-P1 | P1 | general | CUI 生产端（producer.py + 入口 + 测试 + 桥级 e2e） | `ses_e0d7a6d2affe9u21r1sf3dW6mc` | `test_reports/f24gb/gb2_20261116/wave4/undo_turn_producer/` | —（单叶） | 私有端口/进程内 | 未闭合（实现 PASS；未接 dev） |
| B8-P2 | P2 | general | 写权限放行方案（侦察，只读） | `ses_e0d9e9324ffeKDqq29EqI6d9af` | 本文件 §11 + note §10 | —（单叶） | 不改共享面 | 已完成（结论 BLOCKED + 最小授权点） |
| B9-E2E | — | 主线程（非 subagent） | 真实回合 UI e2e | —（未派发：前置 BLOCKED） | — | — | 待人类裁决后重派 | BLOCKED |
| G2 | — | 主线程（非 subagent） | note 的 G2 说明 | —（主线程） | `note.md` §G2 | — | — | 待启动 |

---

## 3. 侦察结论（供 I1/V1 消费）

### 3.1 R1（后端）

- `[已证实]` reverse delta 真实存在且可按 (root,seq) 精确读取：`cui/core/runtime.py:1271-1333`（构建）、`1335-1407`（持久化）、`1860-1866`（`reverse_deltas_for`）、`1884-1926`（`after` / `at_target`）。
- `[已证实]` 帧值形状：`{"kind": "write"|"unlink", "content_oid"?: str, "before_hash"?, "result_hash"?, "post_hash"?}`；`add` 类反转为 `unlink`。
- `[已证实]` CUI 无 turn 语义：checkpoint 记录无 turn/round；timeline `RoundRecord` 无生产注入。
- `[已证实]` `_dominates` 缺 `covered` 直接 False（`compiler.py:423-428`）；`covered` 必须补。
- `[已证实]` turn 窗口空 → 空计划 applied（`compiler.py:540-566` + `cui/api.py:1293-1327`）→ 投影必须不产出空窗口 turn。
- `[已证实]` `leg` 默认 `"session"` 会进未接线 session leg（`dto.py:698`、`cui/session_leg.py`）→ 必须显式 `artifact`。
- `[已证实]` reason 枚举被 public schema 冻结 → 只复用既有码。
- `[已证实]` checkpoint 记录的 `session_id` 来自"最后一次 ingest 事件的 session"（`runtime.py:1082-1083`）→ 必须按请求 session 过滤，防跨会话。
- `[不可判定]` 生产端 `runtime.checkpoint()` 的真实调用者与切分粒度（本片不依赖）。

### 3.2 R2（UI/写面）

- `[已证实]` 链路：`MessageMenubar.tsx:546-616` → `useUrslUndoActions`（`useMessageOperations.ts:1081-1140`）→ `buildUrslUndoIntent`（`:819-862`）→ `fetch` 直连 `/api/session/{sid}/undo`（`:890-893,1003-1054`）→ 桥 `u0_http_bridge.py:4958-4967,5782-5784` → `u0_gb2_endpoints.py`。
- `[已证实]` UI **已发 turn scope**：默认 `{kind:'turn', ref:null, paths:null}`；`UrslScopeKind` 含 `turn`；菜单含 turn / turn+preempt 两项。
- `[已证实]` **第一片无需 cherry 写面授权**。
- `[已证实]` DOM 机判锚点：`data-eureka-undo-receipt` / `-verdict` / `-out-of-scope-count` / `data-eureka-undo-blocked` / `-blocked-reason`；组件 local state，非 Redux。
- `[已证实]` `allow_partial` 默认 false（`:856`）→ coverage=partial 时诚实 blocked（D-3）。
- `[不可判定]` `ActionRecord.session_id` 与 UI 直传 `topicId` 的 id 空间一致性（本片用 reverse-delta 的 checkpoint.session_id，仍按请求 sid 过滤）。

---

## 4. I1 实现要点（交付给实现叶的最小契约）

1. 新函数（同文件）：

```python
def build_turn_projection(runtime, session_id, *, dag_records, head) -> dict
# -> {"changes": [...], "turns": [...], "last_completed_turn": str|None, "notes": [...]}
```

2. `build_checkpoint_view` 变更：
   - 为每个 node 补 `covered = tuple(sorted(paths_changed_after(node)))`（同分支、`seq > node.seq`、`<= head.seq`）；
   - `changes` / `turns` 用 `build_turn_projection` 结果；`receipts`/`objects` 维持 `{}`；
   - 空 DAG 保留 `head.seq=0/root=""` 与空 turns（`no_previous_turn`）。
3. session 过滤：只收 `record.get("session_id") in (session_id, None)`？—— **不**：仅 `== session_id` 才收（None 不收，fail-closed）；若因此真实场景恒空，登记闸门包，不得放宽。
4. 异常隔离：单 checkpoint reverse 读取抛错 → 跳过该 checkpoint + `notes` 记录（含 root/seq/exc），不得整体 503（读取面 fail-closed 到"无该 turn"）。
5. 性能上限：最多回看最近 `UNDO_TURN_MAX_CHECKPOINTS = 200` 个 checkpoint；截断时 `notes` 记 `truncated`。
6. 不改编译器/执行器/CUI core。
7. 测试：新建 `test_u0_undo_turn_projection.py`；两跑制；经 F40 适配器执行；证据 10+3。

---

## 5. 回退点
| 点 | 内容 |
|---|---|
| RB-0 | 本项目无 git 提交基线 → 改前对 `u0_gb2_endpoints.py` 做 sha256 + 原文副本（落 `wave4/undo_turn/pre_change/`） |
| RB-1 | I1 失败 → 恢复 RB-0 副本；保留 partial 证据；note 记原因 |
| RB-2 | V1 判 FAIL → 回到 I1（同一叶续接）或重派；不得放宽断言 |
| RB-3 | 资源门 BLOCKED → 不 spawn；记录 avail/RSS，降并发重试 |

---

## 6. I1 交付记录（实现叶回填；v2 = V1 FAIL 后修正，2026-11-18）

**改动文件**

| 文件 | 内容 |
|---|---|
| `modules/模块0_核适配层/u0_gb2_endpoints.py` | 新增 `UNDO_TURN_MAX_CHECKPOINTS` / `_normalize_object_ref` / `_turn_id_for` / `_project_change` / `build_turn_projection`（398–711 行）；`build_checkpoint_view` 消费投影并补 `covered`（714–795 行）；模块 docstring 更新「turn = checkpoint 粒度（降级语义）」 |
| `modules/模块0_核适配层/test_u0_undo_turn_projection.py` | 新增（T1–T8 + 契约双通过/双拒绝 + 两跑制红先证；T6/T7/T8 为 V1 P-1 回归） |
| `test_reports/f24gb/gb2_20261116/wave4/undo_turn/probe_undo_turn_e2e.py` | 新增（通道 B 第一层：私有桥 + 真实 CUI + 真实 HTTP；2 场景：2cp 同 path / **3cp 跨 path**） |
| `test_reports/f24gb/gb2_20261116/wave4/undo_turn/assemble_evidence.py` | 新增（证据装配 + manifest + C6/C7/C8 机判） |

**v2 修正（对 V1 结论）**

| V1 项 | 修正 |
|---|---|
| P-1（`start_seq=prev` 吞上一窗 → 多撤一窗） | `start_seq = prev_seq + 1`（编译器闭区间下界）；T6/T7 断言 `target.seq == 紧邻前一`，T6 e2e 实测 `target.seq=2` / `applied=["c.txt"]` |
| P-2（首窗口不投影无 note） | 改回**所有** checkpoint 的 change 都投影（首窗口 `turn_id=None`），并写 `no_predecessor_window` note |
| T-1（2cp 夹具下 `target==cp1` 恒真） | 新增 3cp 夹具 + 反事实「断言 `target.seq == 首 checkpoint` 必须失败」 |
| T-2（`red_first.raised` 文案误导） | 改为 `assertion` = `"AssertionError raised as expected"` + `assertion_message`；`rule` 显式说明 verdict=PASS 表示"已按预期抛断言" |
| D-1（C3 场景未限定） | 由 lead 在 spec §5.1 R2 限定（≥3cp 跨 path + 2cp 同 path 双夹具） |

**执行结果（均经 F40 唯一入口，`--approved-overrun`：case 120s / whole 300s）**

| 通道 | 命令 | 结果 |
|---|---|---|
| A 投影 | `test_u0_undo_turn_projection.py` | PASS（9 tests；red_first 16 条全 GREEN=PASS / RED=AssertionError） |
| A 回归 | `test_u0_gb2_endpoints.py` | PASS |
| B 第一层 | `probe_undo_turn_e2e.py` | PASS 两场景：2cp 同 path（`target.seq=1` / `applied=["note.txt"]` / `verdict=complete`）；**3cp 跨 path**（`target.seq=2` / `applied=["c.txt"]` / `verdict=complete` / a、b 未变 / c 恢复 c0） |
| B 第二层 | dev UI 点击 | `BLOCKED(shared_bridge_old_code)`（继承 wave3 U-1，不得写成产品红） |
| 证据 | `assemble_evidence.py` | PASS（`missing=[]` / `engine_changed=[]` / `protected_unexplained=0` / `external_unattributed=['current-note.md']`（外部写入，须 lead 确认）/ `empty_applied=0`） |

**证据目录**：`test_reports/f24gb/gb2_20261116/wave4/undo_turn/`
（10 件机器证据 + `report_projection.json` / `red_first.json` / `e2e_receipt.json` + `manifest.json` 含 sha256；
原始适配器 run 保留在 `adapter_a/` `adapter_b/` `adapter_regress/` `adapter_assemble/`；改前快照 + 引擎基线在 `pre_change/`）

**已知边界（不修，登记）**

1. 无变更的 checkpoint 在 CUI 里会**自我为父**（root 不变 → `parents=[自身 root]`），
   会截断 `_ancestors` 链 → 老目标 turn 可能 `no_safe_checkpoint`；属 `modules/模块3` 语义层
   （本片零改动），T5 已用「symlink 变更 → 空 reverse 帧」的真实形态覆盖空窗口判据。
2. 首窗口（无前驱 checkpoint）的 change **保留但 `turn_id=None`**（无可撤销目标）；
   投影写 `no_predecessor_window` note，docstring 同步说明。
3. 单 checkpoint reverse 读取失败 → 该 checkpoint 不进 `changes`、其参与窗口不产 turn
   （`turn_skipped_unreadable_window`），属 fail-closed；此时其它作用域（checkpoint/
   selection）只能看到已读到的 change（残余风险，登记不修；分段损坏属 CUI 自身边界）。
4. 生产端 `trigger="turn:*"` 埋点未做（本片只做前向兼容读取）。

---

## 7. V1 独立复验记录（R2，2026-11-18）

- 报告：`test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/VERIFY_REPORT_R2.md`
- 六值：V-1..V-8 全 PASS；P-1/P-2/T-1/T-2 复核全部"已修"。
- 独立 e2e（自建探针）：A（2cp 同 path）`target.seq=1/applied=["note.txt"]`；B（3cp 跨 path）`target.seq=2/applied=["other.txt"]/note 保持 v2`。
- 独立反事实：断言 `target.seq==首 checkpoint` 与 `applied==[]` 均按预期 `AssertionError`。
- 证据对账：实现叶 manifest 12 件 sha256/bytes 全一致 → **采信为自洽证据**（功能结论以 V1 独立复现为准）。
- 写面：引擎 122 个 `.py` sha256 零差异；保护面 `violations=[]`；V1 越界写入 0。

**E-1（既有边界，非本片引入，需人类定性 C6 范围）**：`scope.kind="checkpoint"` 空窗（目标=head 或显式 paths 全不命中）可产生 `status=applied, applied=[]`。V1 用 v1/v2 同场景复算证明与本改动无关（`compiler.py:359-394,540-566` + `cui/api.py:1293-1301`，引擎本片零改动）。UI 只发 turn scope，turn 路径实测 0 例。

**current-note.md mtime 变更**：非 I1/V1 写入（两叶均禁写并自证 0 越界）；归因 `external_unattributed`，按 §4.15 记降级观察项，未触碰。

---

## 8. UI 端到端收口记录（B5-UI，2026-11-19）

> 角色：叶（UI e2e 执行叶）。实例 dev-59 / offset 59（5232/9392/23392）；共享核 23336 + 共享桥 8770
> **只读 attach、未重启**；人类 Cherry 23333 未触碰；dev-58 未触碰。全部执行经 F40 唯一入口适配器。

### 8.1 结果（四值）

| 项 | 结果 | 证据 |
|---|---|---|
| 前置门（15 项） | **PASS** | `wave4/undo_turn_ui/preflight.json` |
| UI 链路（更多→撤销→撤销上一回合→确认 OK） | **PASS**（到 verdict 锚点） | `report_ui_e2e.json.ui_click_A` / `e2e_dom_receipt.json` |
| 收据类型 | **blocked**，`data-eureka-undo-blocked-reason="no_previous_turn"` | 同上（DOM outerHTML） |
| 空 applied（`status=applied, applied=[]`） | **0 例** | `red_first.json A.honest_no_empty_applied` |
| `applied` 非空分支 | **NOT_SATISFIED（不可达）** | `red_first.json A.applied_nonempty` |
| 场景 C（跨会话/伪造 session，UI 无法构造 → 桥 HTTP 代偿） | **PASS** `blocked/no_previous_turn` | `report_ui_e2e.json.scenario_c` |
| 场景 D（重复 undo） | 未观测到二次确认弹层 → **登记，不判红** | `ui_click_D` / `ui_click_D_retry` |
| intent 证据（渲染层→桥） | `POST /api/session/ses_r6q5jxohwh7oc5uryulsik5e/undo` 12:46:08 | `bridge_intent_evidence`（bridge.log） |
| 墙 / 资源 | case 71.3s ≤120s；avail_min 10184MB；child RSS max 89.5MB | `time_wall.json` / `resources.json` |
| 清理 | launcher 15520 树终止；5232/9392/23392 FREE；8770(19076)/23336(9568)/23333(6728) owner 不变；orphans=[] | `cleanup.json` / `orphans.json` |

### 8.2 `applied` 不可达的根因（不是投影缺陷）

1. **dev 运行树无 CUI checkpoint 生产端**：共享 CUI 数据目录 `%LOCALAPPDATA%\eureka\cui\eed2ccbfb972e1fc`
   有 `journal.log` 但**无 `checkpoints.jsonl`**（0 条）；仓库内 `create_runtime(` 的生产调用点只有
   `u0_gb2_endpoints.py`（请求作用域只读投影），start_dev 不启动任何 CUI host/watcher → 投影永无 turn。
2. **`eureka` agent 无写权限**：write 被治理拒绝（`agent=eureka 无写权限` / `tool_not_allowed`），
   会话内上交咨询裁决 `adv-undo-turn-e2e-…`（awaiting_human，未由机器代答）。

### 8.3 本轮环境侧观察（登记，不判产品红）

- dev-59 初建 agent 未绑定模型（`agents.model=''`）；经 UI 启用内置 `deepseek` provider（**未写 key**）
  并绑定 `deepseek:deepseek-v4-flash` 后 `/v1/models` 返回 2 个模型，agents.db 与 dev-58 一致。
- agents 页 round assistant 回合结束后状态滞留 PROCESSING → `MessageMenubar` 不挂载（90s/45 样本）；
  **页面 reload 后**菜单栏正常（menus=2）。⇒ 探针在点击前固定 reload 并重开最新会话。
- 该窗口内 composer「Enter 不提交、发送图标真实鼠标点击被拦截」（`elementFromPoint` 命中图标本身），
  DOM `.click()` 可提交且达核；本轮注入采用 DOM click 兜底（撤销点击仍为真实鼠标事件）。
- `~/.config/opencode/opencode.json` 的 `options.apiKey` 于 12:11:15 变为空（`auth.json` 仍有 deepseek
  key；模型调用正常）；非本批写入，登记外部观察。

### 8.4 证据路径

`test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/`：
`result.json` / `time_wall.json` / `preflight.json` / `preflight_adapter.json` / `cmd.json` / `stdout.log` /
`stderr.log` / `progress.txt` / `resources.json` / `orphans.json` / `cleanup.json` / `report_ui_e2e.json` +
`red_first.json` / `e2e_dom_receipt.json` / `manifest.json`（sha256）；适配器原始 run 在 `adapter_run_ui/`
与 `adapter_assemble/`；诊断矩阵在 `diag_*.json`。

### 8.5 变更档

`.trae/documents/20261119_模块0_f38 undo turn UI e2e 收口.md`

---

## 9. UI 端到端第二片：受控 CUI checkpoint 夹具 → 真实 applied（B6-UI-SEED，2026-11-19）

> 角色：叶（UI e2e 第二片）。实例 dev-59 / offset 59（5232/9392/23392）；共享核 23336 + 共享桥 8770
> **只读 attach、未重启**；人类 Cherry 23333 未触碰；dev-58 未触碰。经 F40 唯一入口适配器执行。
> 证据：`test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/seed/**`；变更档
> `.trae/documents/20261119_模块0_f38 undo turn UI applied受控夹具.md`

### 9.1 结论（四值）

| 项 | 结果 |
|---|---|
| 前置门（15 项） | **PASS** |
| 受控 seed（CUI 公开 API，真实 CAS/reverse/coverage） | **PASS**（cp1 `seq=7` / cp2 `seq=8`，均 complete、同 session） |
| UI 点击（更多→撤销→`scope=turn` 无 priority→确认 OK，真实鼠标） | **PASS** |
| DOM 收据 | **applied**：`data-eureka-undo-receipt="1"` + `verdict=complete`，无 blocked 锚点 |
| 真实 fetch（CDP Network 抓取） | `POST :8770/api/session/ses_r6q5…/undo` **200**；`scope.kind="turn"`；`receipt/1` `status=applied` `applied=["sandbox/undo_turn_e2e/ui_seed_1324423532.txt"]` `target.seq=7` |
| 文件恢复 | **PASS**（磁盘 = cp2 之前的 v1） |
| journal `undo_execution` | **PASS**（status=applied / target.seq=7 / applied 同上） |
| 红先证 | **11 对全 PASS**（GREEN 通过 + RED 反事实 AssertionError） |
| 场景 D（重复 undo） | **未观测到确认弹层**（`confirm_modal_absent`）→ 记录实际，不判产品红 |
| 墙 / 资源 / 清场 | case 62.3s ≤120s；avail_min 11492MB；RSS 127.5MB；5232/9392/23392 FREE；8770(29264)/23336(9568)/23333(6728) 不变；orphans=[] |

### 9.2 与第一片的差异（必须显式标注）

1. **夹具 = 受控 seed**（`fixture="seeded_checkpoint_2cp"`，`agent_write=false`）：checkpoint 由
   `create_runtime(workspace="D:\eureka_agent", data_dir=None).ingest()/checkpoint()` 真实发布，
   **不是 agent 回合产生**；UI 点击 / 桥路由 / 收据均为真实。
2. **本片未能「新建会话 + 注入提示词」**：dev-59 以 `--legacy-kernel` 启动（外部把
   `~/.config/opencode/opencode.json` 的 `Cherry-deepseek.options.apiKey` 清空 → prokaryon 前置
   fail-loud；未复制/写入任何密钥）。legacy 模式下 UI 从本地 DB 渲染既有会话（5 节点 / 3 assistant /
   3 menubar），撤销链路不依赖核。第一片已单独证明「真实注入 + 真回合」路径可用。
3. **共享桥日志位置**：8770 的 stdout 落在 `test_reports/instances/dev-58/logs/bridge.log`
   （dev-58 guardian 启动）；运行期探针只扫 `test_reports/` 根与模块 data/logs（D-T2 盲点），
   已让 `bridge_log_evidence.json` 事后只读补齐（`13:24:51 … /undo 200`）。

### 9.3 `DEFERRED_PRODUCER`（未闭合，另批）

产品仍缺 **CUI checkpoint 生产端**（dev 运行树无 host/watcher）与 **eureka agent 写权限**
⇒ `applied` 分支在**无夹具**的真实回合下仍不可达。本片只把该缺口从「结构性不可达」降级为
「产品功能缺口」，未改变产品代码（模块0/14/cherry 零写）。

---

## 10. 生产端接线第一片（B1-PRODUCER，叶实现，2026-11-19，**未闭合**）

> 角色：叶（P-1 实现叶）。上一轮派发被系统中断（未产生写入），本轮从零实现。
> 台账：`actual_agent_id` = 当前叶会话（由拉起方 task 工具结果持有，本叶不可见；
> 不臆造 ID）。状态 `未闭合（待 lead / 人类裁决）`，本叶不自称闭合。

### 10.1 交付物

| 文件 | 内容 |
|---|---|
| `modules/模块14_崔判官系统/cui/producer.py` | `CheckpointProducer`（纯逻辑 + 可注入事件流）/ `normalize_event` / `PublishResult`；回合边界、变更集、coverage、发布与写锁退避 |
| `modules/模块0_核适配层/u0_cui_producer.py` | `python -m 模块0_核适配层.u0_cui_producer --bridge-url … --workspace … --data-dir …`；stdlib SSE 客户端 + 代码级 deadline/idle/step 墙 + `--report` |
| `modules/模块14_崔判官系统/tests/test_cui_producer.py` | T1–T6 两跑制 + 私有桥真实 HTTP 集成 |
| `test_reports/f24gb/gb2_20261116/wave4/undo_turn_producer/**` | 测试证据（red_first / report_projection / bridge_e2e / result_producer / adapter_run_1..3） |

**事件帧来源（诚实）**：`fixture_frames=derived_from_kernel_part_shape` —— tool part
形状取自 `~/.local/share/opencode/opencode-dev.db` 的 `part.data`（只读 sqlite），SSE
外壳取自 `schema/src/event.ts` + `cui/adapters/opencode/events.py`。非手工 seed
checkpoint、非线上抓包（当前无 `checkpoints.jsonl` 可抓）。

### 10.2 实测（经 F40 唯一入口；`--approved-overrun`，case 120s / whole 300s）

| 用例 | 结果 |
|---|---|
| T1 无 producer → `blocked/no_previous_turn` | PASS（RED=`AssertionError`） |
| T2 两回合写不同 path → cp1/cp2 `complete`；`applied=["b.txt"]` / `verdict=complete` / `target.seq=1` / b 恢复 / a 未多撤 | PASS（RED 空 applied、target 指向 head） |
| T3 空回合 → 不 publish（0 行）→ blocked | PASS |
| T4 bash+write 窗 `partial` 作目标 → `blocked/no_safe_checkpoint` | PASS |
| T5 跨会话：B 的 undo 只撤 `d.txt`，A 的 a/b 不变 | PASS |
| T6 `durable.seq` 2→9 跳号 → `partial`，后续 undo blocked | PASS |
| 桥级：私有桥真实 HTTP 200 + `receipt/1 applied/complete` + `y.txt→y0` / `x.txt` 保持 `x1` | PASS |
| 红先证（两跑制） | 10 case 全 GREEN=PASS / RED=`AssertionError` |
| 墙 / 资源 / 清场 | 29.2–30.4s；avail_min ≈14.3GB；child RSS max 261MB；orphans=[]；私有端口已关 |

**真实 checkpoint 证据**（`undo_turn_producer/producer_run_last.json`）：
`seq=1 root=004db5b4… coverage=complete session=ses_f38_prod_A turn:…:1 reverse=x.txt`；
`seq=2 root=27e832c6… coverage=complete … turn:…:2 reverse=y.txt`（reverse 帧含
`content_oid` / `before_hash` / `post_hash`）。

### 10.3 语义与边界

- turn = **checkpoint 粒度（降级语义）**；`trigger_id="turn:<sid>:<n>"`，投影层
  前向兼容读为 `trig:<sid>:<n>`；
- coverage 降级：bash / 读失败 / after 不一致 / `durable.seq` 跳号 / 断连 /
  未建模写工具 → `partial`；workspace 越界 → `undecidable`；**不伪 complete**；
- 空窗口不 publish；发布失败 → `dropped` + `uncheckpointed_window` 结转；
- 只在发布期持 CUI 写锁（每次发布新建 runtime → ingest/checkpoint → close）。

### 10.4 未闭合 / 残余风险

1. **生产端尚未接线到 dev 运行树**（`start_dev.py` 本片禁写）⇒ `DEFERRED_PRODUCER`
   仅从「无实现」推进到「有可运行入口 + 核心」，**未改变真实回合的 applied 可达性**。
2. before 读盘与工具写盘固有竞态 → 极端情况该回合 `partial`（UI 诚实 blocked）。
3. `unlink` 与 bash 造成的文件变更不建模；该窗口作撤销目标时阻塞。
4. `write` 新建文件（`add`→reverse `unlink`）未进本轮文件恢复 e2e 断言。
5. 写面：仅本表 3 个新文件 + 证据 + 本追加段；`public/**` / `.eureka/**` /
   `current-note.md` / rules / AGENTS / `start_dev.py` / cherry /
   `modules/模块i_EurekaProkaryon/**` **零写入**。

**证据**：`test_reports/f24gb/gb2_20261116/wave4/undo_turn_producer/`
（`red_first.json` / `report_projection.json` / `bridge_e2e.json` /
`result_producer.json` / `producer_run_last.json` / `adapter_run_1|2|3/**`）。
变更档：`.trae/documents/20261119_模块0_接入CUI生产端.md`。

---

## 11. B1 · P-2 写权限 + 真实回合 E2E（lead 汇总，2026-11-19）

### 11.1 环境事实（与人类消息不一致，按实际 LISTEN 记）

- 人类消息：「8770 新码已生效（实测 owner 29264）」。
- 本批开场实测：**8770 / 23336 / 23333 全部 FREE（无 LISTEN）**；共享桥、共享核、人类 Cherry 均已停止。
- 结论：本批**不启动任何共享端口**（遵守「不重启共享桥/核」），P-2/E2E 的 dev 前置因此不可用；该事实已记入 evidence，不据此判产品红/绿。

### 11.2 P-2 侦察结论（叶 `ses_e0d9e9324ffeKDqq29EqI6d9af`，只读）

| 项 | 结论 | 依据 |
|---|---|---|
| 非治理 agent 替代 | **不可行** | dev-59 `agents.db` 仅 eureka 一行；内置 agent 因无 Anthropic 兼容模型被跳过；非 eureka 会话无 kernel 镜像登记（`SessionService.ts:1472` fail-closed）→ undo 取不到 kernel sessionId → `no_session` |
| undo 菜单可见性 | 与 agent 类型无关 | `MessageMenubar.tsx:332` 仅依赖 `bridgeBaseURL`；非 eureka 会话也可点，但无 session |
| eureka 写权限判定点 | **Prokaryon 硬编码白名单** | `modules/模块i_EurekaProkaryon/session/builtin_tools.py:277-280` `_WRITE_PREFIXES`；eureka 不在表内 → `tool_not_allowed` |
| 实例级注入通道 | **不存在** | 执行器只读 5 个 `EUREKA_*` env（均与写前缀无关）；dev-59 与人类 Cherry 共用同一执行器进程 |
| 最小授权点 | 1 行 diff + 执行器重启 | `+ "eureka": ("sandbox/undo_turn_e2e/",)`；生效需重启 23336 owner → **影响人类 Cherry** |

**判定：`BLOCKED(governance_write_denied)`**。按人类约束「绝不改人类 Cherry/生产治理配置」，本批**未**改 `modules/模块i_EurekaProkaryon/**`（且不在本任务写面）。

### 11.3 真实回合 UI e2e：`BLOCKED(infra_down + write_denied)`

- 前置 1：共享桥/核/Cherry 均 down → 无 dev 可 attach（且本批禁启共享端口）。
- 前置 2：即使起 dev，eureka write 必被 `tool_not_allowed` 拦（§11.2）。
- 因此**未派发**真实回合 UI e2e 叶；不以 seed 冒充本段，不伪造 applied。

### 11.4 与已闭合证据的关系（不宣称全局闭合）

- 投影：V1 PASS（桥级 2cp/3cp、红先证）。
- UI→收据：E2 受控 seed 下真实 `applied/complete`。
- 生产端：P1 真实 checkpoint + 桥级真实 HTTP applied。
- **缺口**：把 P1 接进 dev 运行树 + 放行 eureka 写权限，才能在**一条真实回合**里同时看到 checkpoint 与 UI applied。

### 11.5 供人类裁决的最小选项

1. **A（最小代码改动）**：授权改 `builtin_tools.py` 写前缀（仅 `sandbox/undo_turn_e2e/`）+ 安排共享执行器重启窗口（影响人类 Cherry 会话面，需 §4.15 协同）。
2. **B（隔离栈）**：授权为测试 dev 起私有 Prokaryon 执行器（测试态 monkeypatch 写前缀，不改仓库/共享面）+ 私有桥 + 实例侧 bridging；需开发/验证额外入口，工作量更大。
3. **C（降级）**：接受现状：投影 + producer + UI(seed) 均已证；真实回合 applied 标 `DEFERRED_PRODUCER`，待 A/B。

---

## 12. U undo A 续接叶：写前缀 + 真回合 E2E（2026-11-20，**部分闭合**）

> 角色：叶（续接被取消的前一叶；本轮**只 attach**，零重启共享栈、零改产品其它行）。
> 前置事实：上一叶已落 1 行写前缀并在前台 `start_dev.py` `dev.wait()` 处被工具取消；共享栈实为健康。

### 12.1 恢复前置（PASS）

- 实际 owner：23336→10508、8770→23188、5232→5160、9392/23392→22648；23333 FREE；`start_dev.py` 24292 存活。
- 健康：23336/8770 `/healthz` 200、5232 `/` 200、23392 `/` 200；avail 12954MB。
- **旧 sidecar 脏值**：`shared_launch.json` 的 `bridge.sidecar.pid=29264` / `bridge_health=false` 与实际 owner 23188 不一致（D-T2 器械事实，按实际 LISTEN 记录）。
- 证据：`test_reports/f38/rc_20261119/undo_a/resume_preflight.json`（PASS，含 sha/diff/owner/health/CUI survey）。

### 12.2 1 行写前缀（PASS）

- `builtin_tools.py` sha256 `e751c39b…6148d`；orig `3156cf2d…ff9fa`；`git diff --no-index` = 单行 `+    "eureka": ("sandbox/undo_turn_e2e/",),`。
- 执行器 10508 启动时间 17:57:47 > 文件 mtime 17:51:25 ⇒ 进程级常量已加载（本轮零重启）。

### 12.3 真实回合（写侧 PASS，checkpoint/applied BLOCKED）

- 真实 UI 注入 → eureka 会话 `ses_z6uxz5phaenferr5pqwld27l` → agent 用 `write` 成功写入 `sandbox/undo_turn_e2e/rt_*.txt`（**写前缀生效、真实回合通过**），内核 `terminal_reason=completed`。
- **BLOCKED(real_checkpoint_unreachable)**：
  1. `u0_cui_producer` 只识别 opencode 形状（`part.type=="tool"` / `session.idle`），而 dev 桥事件为 prokaryon（`tool.call`/`tool.result`/`session.terminal`）——生产端未适配（`DEFERRED_PRODUCER` 仍成立）。
  2. 测试侧桥适配器（`probe_producer_bridge.py`，仅转名/形状、喂真实 `CheckpointProducer`）可拿到 tool 事件，但桥该会话的 **live 流不投递新的 `session.terminal`**（重连重放才可见 12 条 terminal）⇒ producer 的 `idle` 触发点缺失，`published=0`。
  3. 结论：真实 checkpoint 未发布 ⇒ UI applied 分支结构性不可达；**不伪造**、不以 seed 冒充。
- 证据：`report_real_turn_applied.json`、`producer_*.json`、`adapter_applied5/**`。
- 最后一轮（applied6）实测计数器：`frames=162 / mapped=91 / published=0 / idle_polls=1349`；`dropped=[]`（未发生发布尝试）⇒ 变更集为空，非锁冲突、非判据放宽。证据：`adapter_applied6/**`、`producer_115606.json`。

### 12.4 真实 UI 撤销 + 空窗口 blocked（PASS）

- 真实回合（纯文本、无写）→ CUI 无该会话 checkpoint → 真实 UI「更多→撤销→撤销上一回合→确认 OK」→ DOM `data-eureka-undo-blocked=1 / reason=no_previous_turn`、无 receipt、journal 无 `undo_execution`、无回退。
- 红先证 3 对（blocked_present / no_empty_applied / no_rollback_journal）全 PASS；adapter `PASS`（47.0s）。
- 证据：`report_real_turn_blocked.json`、`adapter_blocked5/**`。

### 12.5 UI 器械修复（D-T2，工艺）

- 渲染窗口未聚焦/被遮挡时 CSS motion 卡在 `enter-prepare`，rc-menu 标 `submenu-open` 但不挂载子菜单 ⇒ turn 项永不出现。修法：`Page.bringToFront` + `Emulation.setFocusEmulationEnabled` 后再开菜单。
- antd 菜单为 fixed portal：**不得**对 portal 内项 `scrollIntoView`（触发 scroll 事件直接关闭下拉）。
- 本窗口真实鼠标点击仍被指针覆盖层吞掉：菜单/turn 项以 DOM click 作 setup，确认 OK 仍为真实鼠标；已在证据中显式标注。

### 12.6 写面与清理

- 仅追加 `test_reports/f38/rc_20261119/undo_a/**` 与本锚点三份；未写 `public/**`、`.eureka/**`、rules、AGENTS、cherry、current-note。
- 共享栈零重启、零 kill（24292/5160/22648/10508/23188 保持）；探针/适配器子进程按 stop-file 自退，orphans=[]。

### 12.7 主线程台账（task_id）

| 节点 | task_id | 状态 | 证据 |
|---|---|---|---|
| 原始 U 叶 | **当前不可判定**（task 工具返回 `Task cancelled`，未返回 id） | 已取消（一级事故：前台 `start_dev.py` `dev.wait()` 未返回） | `.trae/documents/20261120_模块0_undoA叶卡死一级事故复盘.md` |
| 续接 U 叶 | **`ses_e091ee73fffeDorL2fEo7j72lT`** | 已完成（部分：写侧/blocked PASS；applied BLOCKED） | `test_reports/f38/rc_20261119/undo_a/**` |
| Rc group lead | **`ses_e0ccbbdfbffeXtGQsXwR1eK5TE`** | 已完成（组级交付；全局不闭合） | `test_reports/f38/rc_20261119/**` |
| Rc 独立审计 | **`ses_e091ee54bffe3t4B6evC3i2CDT`** | 已完成（15/15 复算；附红旗） | `test_reports/f38/rc_20261119/audit/**` |

---

## 13. P-3 CUI 生产端 prokaryon 适配（2026-11-20，叶；applied 可达）

> 角色：叶（P-3）。只做生产端适配 + 真实回合 E2E；不改共享桥/核/Cherry，不重启共享栈。

### 13.1 交付物

| 文件 | 内容 |
|---|---|
| `modules/模块14_崔判官系统/cui/producer.py` | prokaryon 归一化（tool.call/tool.result/session.terminal）+ 执行后 before 重建（baseline/last-after/edit 反向）+ 真实 no-op 语义 + degraded 留痕 |
| `modules/模块0_核适配层/u0_cui_producer.py` | session 定向 + after_seq + 桥 replay 终态补读 + stop-file + baseline-prefix + require-terminal |
| `test_reports/f38/rc_20261119/undo_a/p3/test_producer_prokaryon.py` | 通道 A：a/b/c/d 红先证 + 器械自检 |
| `test_reports/f38/rc_20261119/undo_a/p3/probe_real_turn_p3.py` | 真实回合 E2E（产品入口；窗口取 checkpoint view） |

### 13.2 实测（F40 唯一入口；case 120s / whole 300s，approval-ref `undo-a-p3-20261120`）

| 用例 | 结果 | 墙 |
|---|---|---|
| 真实 applied（`adapter_applied_p3j`） | **PASS**：cp 26/27 complete；DOM receipt applied/complete；applied ⊆ 本窗；target=26（前一 cp）；文件 v2→v1（=reverse before_hash）；journal undo_execution applied | 55.9s |
| 空窗回归（`adapter_blocked_p3d`） | **PASS**：published=0；UI `status=noop`（长会话已 checkpoint / 末窗已 undo），不 applied、无 undo_execution | 41.9s |
| 通道 A（`adapter_channel_a_final`） | **PASS**：a/b/c/d 全绿 | 3.6s |
| 原回归（`adapter_channel_a_regression_final`） | **PASS**：T1–T6 + 私有桥 E2E | 22.8s |

### 13.3 边界 / 残余

- **不改共享桥**：live 段漏投新 `session.terminal` 由 `after_seq` replay 面补读兜底；
  如未来桥修复 live 投递，可关 `--terminal-poll`。
- 窗口以**真实 checkpoint view** 为准（长会话模型可能继续执行历史请求），不依赖某一
  nonce 文件被写入；文件恢复用 reverse `before_hash` 核对。
- 共享栈零重启/零 kill；orphans=[]；`builtin_tools.py` sha 未变；23333 FREE。
- 变更档：`.trae/documents/20261120_模块0_undoA生产端prokaryon适配.md`。

### 13.4 主线程台账（task_id）

| 节点 | task_id | 状态 | 证据 |
|---|---|---|---|
| P-3 生产端适配叶 | **`ses_e08e4a4faffe84gQy53N0kW48C`** | 已完成（applied/blocked/A/回归自述 PASS） | `test_reports/f38/rc_20261119/undo_a/p3/**` |
| P-3 独立复验叶 | **`ses_e08be7cfbffezvfAJlDbFLJ7dv`** | 已完成（applied/A/回归 PASS；P-3 blocked 自证据 UNDECIDABLE，独立 fresh-session blocked PASS） | `test_reports/f38/rc_20261119/undo_a/p3_audit/**` |
| 续接 U 叶 | **`ses_e091ee73fffeDorL2fEo7j72lT`** | 已完成（写侧/blocked PASS） | `undo_a/resume_preflight.json` 等 |
| 原始 U 叶 | **当前不可判定**（`Task cancelled`，未返回 id） | 已取消（一级事故） | 事故复盘档 |
