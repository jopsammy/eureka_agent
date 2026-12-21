# 实现说明（IMPL_NOTES）· f34 T3 严格口径

- 日期：2026-11-03
- 变更档：`.trae/documents/20261103_模块0_f34T3逐层证据与fallback门.md`（issue_id `模块0-20261103-06`）
- 写面：`modules/模块0_核适配层/**`（判定模块 + 单测）、`test_reports/f34/**`、
  `.trae/documents/**`、`.trae/specs/f34-subagent-hang-guard/**`（append）、
  `.trae/specs/s5-finalization/tasks.md`（追加行）、`current-note.md`（追加段）
- **未触碰**：cherry 三文件（本轮不需改）、`opencode/**`、`public/**`、`.eureka/**`、
  根 `AGENTS.md`、f27/f36 锚点；未 git 写；未起 dev / 未连 CDP / 未碰 4096 / 8770。

## 1. 文件与行号

### 1.1 `modules/模块0_核适配层/f34_t3_criteria.py`

| 行 | 符号 | 作用 |
|---|---|---|
| ~44 | `T3_1_MIN_EVIDENCE_PER_LAYER` / `EVIDENCE_FACE_*` / `EVIDENCE_FACES` | 严格口径常量 |
| ~306 | `evidence_faces_from_rows()` | 由守卫账本 + 外部证据面集合组装 `(face → sessions)` |
| ~330 | `judge_t3_1_layered()` | 目标子树逐层、每层证据 ≥2；required layers = `0..depth-1` |
| ~470 | `judge_t3_2()` | 新增 `forbid_fallback` 门（`fallback_count == 0`）+ `bare_parent_message` 明细 |
| 原 | `judge_t3_1()` / `judge_t3_4()` | 保留（旧口径作 `legacy` 对照 / 不回退） |

### 1.2 `modules/模块0_核适配层/test_f34_eureka_guard.py`

| 行 | 用例 | 说明 |
|---|---|---|
| 尾 | `test_t3_1_per_layer_min_two_evidence` | 构造样本层证据 `[3,4]` 判绿；总数 4 但 layer1=1 判不成立（旧口径仍绿） |
| 尾 | `test_t3_2_fallback_bare_parent_message_rejected` | fallback 事件 + `main_action_attempt(parent_message)` ⇒ 判不成立；`forbid_fallback=False` 对照 |

### 1.3 live 夹具 `test_reports/f34/w1_live/guard_map_20261103/guard_case.py`

| 行 | 改动 |
|---|---|
| ~159 | 新增 `kernel_terminal_session_ids()`：只读 sqlite，`cancelReason.terminal` 或 assistant `*AbortedError` |
| ~795 | `criteria["T3_1_layered_strict"] = judge_t3_1_layered(...)`（逐层证据表）；旧 `T3_1_layered` 保留 |
| — | 同步副本 `test_reports/f34/w1/fix_r4/guard_case_r4.py`（SHA256 两文件一致 `BCBD94D4…`） |

### 1.4 证据包脚本

| 文件 | 作用 |
|---|---|
| `analyze_t3_strict.py` | 任一 artifact → 逐层计数表 + T3-1/2/4（只读 DB + 账本） |
| `red_first_strict.py` | 器械自检 8 项 + 8 组两跑红先证 |
| `split_red_green_logs.py` | 拆出 `RED_run.log` / `GREEN_run.log` |
| `run_regression.py` | pytest 4 套件 + vitest 22/68 + typecheck:node |
| `assemble_verdicts.py` | 汇总 `three_valued.json` |
| `db_evidence_probe.py` / `guard_events_probe.py` | 原始证据面取数样例（本 artifact） |

## 2. 判据定义（冻结）

```text
T3-1 strict:
  required_layers = [0 .. target_depth-1]
  evidence_total(layer) = Σ_face |{s ∈ layer : s ∈ face}|
  faces = {arbitration, kernel_terminal, projection}   # (session, face) 去重
  ok = evaluable ∧ 每 required layer 存在 ∧ 每层 evidence_total >= 2
  兄弟/旁支终止 → excluded（不计）

T3-2:
  ok = delivered(≥1 且全 true) ∧ parent_delta=0 ∧ root_delta=0
       ∧ parent_message_calls=0 ∧ fallback_count=0

T3-4:
  ok = ("guard","failed","arbitrated") ∧ mismatch == false
```

> **口径解释（须留痕）**：「每层 ≥2 证据」实现为**每层 ≥2 条独立证据记录**
> （证据面 × 会话去重）。若人类原意为「每层 ≥2 个被终止的会话」，则 layer0
> （单个 target）在结构上不可能满足，需要改测试树（每层 ≥2 节点）。
> 本包同时输出 `terminated_sessions` 列，两种读法都可直接复核；**未改阈值凑绿**。

## 3. cherry 是否需要改（结论：不需要）

- `EurekaAgentService.ts:4975/4989/4997/5615/5682`：`driver` 闭集 + `resolveTerminalAttribution`
  已存在（fix_r3 授权落地）。
- `F34EMainActionServer.ts:33/238/267/378`：`driver` 解析与透传已存在。
- 证据：`fix_r3_live` 真实 record = `guard/failed/arbitrated`、`mismatch=false`；
  主进程 22 + 68 passed（human 缺省回归逐字不变）。

## 4. 回滚

- `f34_t3_criteria.py`：删除 `judge_t3_1_layered` / `evidence_faces_from_rows` / 新常量；
  `judge_t3_2` 移除 `forbid_fallback` 参数与 `fallback_gate`。
- `test_f34_eureka_guard.py`：删除末尾两个用例。
- `guard_case.py`：删除 `kernel_terminal_session_ids` 与 `T3_1_layered_strict` 块；
  还原 `fix_r4/guard_case_r4.py` 同步副本。
- 证据包可整目录保留（只读分析，不影响产品）。

## 5. 文件 SHA256（本轮最终态）

| 文件 | SHA256 |
|---|---|
| `modules/模块0_核适配层/f34_t3_criteria.py` | `7A331CB018C85079FD5CBCCA8A33D2032EEB213152E7FAD0E187FDCC74890614` |
| `modules/模块0_核适配层/test_f34_eureka_guard.py` | `59AEA20CC2B01C39C8585ED8809D529976024EEF0EEE7CCE82244C46766ADE12` |
| `test_reports/f34/w1_live/guard_map_20261103/guard_case.py` | `BCBD94D4406B85B914AE39AA0813C890417BD3AF6C99DB185E9FA038DE2B0F39` |
| `test_reports/f34/w1/fix_r4/guard_case_r4.py`（同步副本） | `BCBD94D4406B85B914AE39AA0813C890417BD3AF6C99DB185E9FA038DE2B0F39` |

> 证据包内各文件 SHA256 → `MANIFEST.sha256.json`（30 件；清单自身不入表）。

## 6. 边界与诚实说明

- 本轮**无新 live 观测**；T3-1 的「未闭合」是对既有 artifact 的如实复算，
  不是「判据无法满足」的推断——新样本需让目标后代保持挂起。
- `retry_013544` 的 `terminal_events` 为 DOM id，未做 DOM→kernel 映射，
  其 projection 面计 0（已知边界，不影响 guard 驱动路径）。
- 口径歧义（「每层 ≥2 证据」）：当前实现 = 每层 ≥2 条**独立证据记录**（三面去重）。
  若原意为「每层 ≥2 个被终止会话」，layer0（单 target）结构上不可满足，需改测试树；
  本包同时输出 `terminated_sessions` 列供直接复核。
