# GB1 静态批（2026-11-16）· 组级契约（GROUP_CONTRACT）

> **角色**：f24 黄金基线支线 · GB1 静态组 lead（组级中层）。
> **授权**：人类本轮授权「排除人类活测签收」的并行任务；GB1 静态批开工；**GB2 live 不启动**。
> **上级锚点**：`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist,note}.md`（2026-11-16 全文已读）。
> **性质**：本契约是**组级口径与验收基线**，不产生任何产品 PASS、不宣称 GB1 / CP-GB-B / CP-GB-final 闭合。

---

## 一、组级交付物（本批唯一写面）

`test_reports/f24gb/gb1_static_20261116/`：

| 目录/文件 | WP | 内容 |
|---|---|---|
| `GROUP_CONTRACT.md` | 组级 | 本文件 |
| `GROUP_LEDGER.md` | 组级 | 组账（task_id 链 / 批次 / 资源 / 残差） |
| `gb1_status.json` | 组级 | 每 WP 三值 + 证据路径 + 复算命令 |
| `mapping/` | GB-M1 | `semantic_map.delta.md` 增量核验 + 本批追加段 + 哈希/计数/append-only 审计 |
| `channelA_static/` | GB-A1 | 通道 A 静态分片可执行入口 + 证据 schema + 可跑子集结果（无 dev） |
| `b1_chain/` | GB-B1 | 136 点五段链骨架 + 65 路径注册表 + 18 孤立路径处置 + 136↔65 双向对账（可复算） |
| `rt1_schema/` | GB-RT1 | 三源剧本 schema 校验（字段齐 / 双真值 / oracle 来源 / 预期判据），不做 live |
| `run_wall/` | GB-RUN 初版 + GB-WALL 模板 | 适配器调用入口模板、审批门、10 件证据模板、`time_wall.json` 实际 schema、六值映射 |
| `live_prep.md` | GB-LIVE prep | offset / 依赖 / 前置门清单；**明确「未执行」** |
| `static_verify.py` | 组级 | 组级可复算总校验（汇总全部 WP 证据并复算计数/断言） |

**禁止写**：`cherry-studio-v1.9/**`、`modules/**`、`opencode/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`、`test_reports/f24/**`（只读基线）、`test_reports/_harness/**`（只读使用）。
**允许 append**：`.trae/specs/f24-golden-baseline/note.md`、`.trae/specs/f24-golden-baseline/tasks.md`、`.trae/specs/f24-golden-baseline/ledger/semantic_map.delta.md`（仅 append）。

---

## 二、共享口径（四组必须一致）

### 2.1 五段链（通道 B 点级）

`覆盖点(point) → 映射路径(path) → 执行证据(evidence) → 器械自检(selfcheck) → 红先证(red_first)`

- 136 点**逐点**具备五段；缺任一 = 该点骨架不完整（不是 PASS，也不是 FAIL）。
- 骨架诚实性：本批只建**骨架**，`this_round` 一律 `unexecuted` / `not_run`；不得把历史基线写成本轮 PASS。

### 2.2 证据契约（每案 10 件 + 3 件）

- **run 级** `summary.json`（1 件）
- **case 级 9 件**：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`
- 另加：`selfcheck.json` / `red_first.json` / `defects.json`
- **缺一不得 PASS**；只校 4 件即 PASS = 绕过 F40。

### 2.3 `time_wall.json`（适配器实际 schema）

`case_id` / `case_timeout_s` / `whole_timeout_s` / `step_timeout_s` / `stall_s` /
`approval{approved_overrun,human_approved,approval_ref,case_level,whole_level,effective_case_timeout_s,effective_whole_timeout_s}` /
`wall_actual` / `wall_limit` / `wall_violation` / `wall_trigger` / `started_at` / `finished_at`。
`resource` → `resources.json`；`cleanup/orphans` → `orphans.json`；`overrun/approved_exception` 由 `approval.*` 派生，不重定义适配器文件。

### 2.4 六值 / 三值

- 执行判定六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`（`SKIP` 不计 verdict）。
- 交接三值：`已闭合 / 未闭合 / 当前不可判定`。
- **BLOCKED / UNDECIDABLE / STALL / TIMEOUT 不得写成 PASS**；`STALL/TIMEOUT` 不得写成空/False/空数组。

### 2.5 时间墙（本批硬上限）

- 单步 ≤30s；单案 ≤120s；整轮 ≤300s；stall 30s。
- 资源：`avail ≥ 6144MB`、本进程 RSS <1GB；spawn 门前检查 `FreePhysicalMemory ≥ 7,500,000 KB`。
- 超时/异常必须 `finally` 清理并留 partial 证据；无墙或未获批超墙 = P0 停手上报。

### 2.6 适配器纪律

- 任何**执行型**脚本（跑测试/探针/子进程）必须经 `test_reports/_harness/test_entry_adapter.py`。
- 纯静态 JSON/文本解析脚本允许直跑，但必须在证据里写明 `adapter_required=false` + 理由（不执行产品/测试代码、不 spawn）。
- 只读使用 `test_reports/_harness/**`，**不得修改**。

---

## 三、组级验收

1. 每 WP 有独立证据目录 + **复算命令**（可在本机重复执行）。
2. `gb1_status.json` 与证据一致；三值如实（本批预期：四组均 `未闭合`，不得写 `已闭合`）。
3. 136↔65 双向断言可跑；`mapping_source` / `mapping_verified` 在案（`mapping_verified` 只能由 R-05/GN-004 复核置真，本批保持 `false`）。
4. 18 孤立路径逐条处置（extension_mapping 或 exemption），不得留未映射。
5. RT1 98 案 schema 校验：字段齐、`expected ∈ {REJECT,CONVERGE}`、`oracle_source` 非空、`baseline_verdict ≠ expected_verdict`、`round_verdict = NOT_RUN`。
6. BLOCKED/UNDECIDABLE 保留六值原样；任何执行型脚本经适配器；`time_wall` 记录（case≤120 / whole≤300 / step,stall≤30 / cleanup）。
7. **不宣称** GB1 / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。

---

## 四、拓扑

- 4 个 [P] WP：GB-M1 / GB-A1 / GB-B1 / GB-RT1（结构上限 4；写面两两不相交）。
- 本批组级中层持组级契约；叶最多 3 个（串行 spawn，每次 spawn 前资源门）。
- 叶间不共享写面；共享的是**口径**（五段链 / 10+3 件 / 六值 / time_wall），由本契约冻结。
- GB-RUN / GB-WALL / GB-LIVE prep / gb1_status / static_verify 由组级中层持有（非叶）。

---

## 五、失败与残差

- 叶失败/超时 → 回退本组契约的「骨架 + 诚实未执行」；不得伪造 PASS。
- 任何 BLOCKED/UNDECIDABLE 必须带 `reason` + owner + 最小下一步；登记 `GROUP_LEDGER.md` 残差段。
- 设计分叉（改产品码 / 改 f24 冻结值 / 改共享脚本 / 改 public 契约）→ 停手，返回闸门包，不在本批自行裁决。
