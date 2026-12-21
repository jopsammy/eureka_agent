# GB-WALL 模板（时间墙 / 证据 / 测试缺陷闸门）

> **定位**：f24 黄金基线方能复用的**判据闸门模板**。它校验「每案证据是否齐、墙是否合规、六值是否诚实、缺陷是否登记」，**不生产 oracle、不判定产品对错**。
> **状态**：GB-WALL 模板 = **未闭合（模板与结构断言完成）**；作用于每案，不改变调度宽度。
> **依据**：`AGENTS.md §4.13 v46 + F40`；`test_reports/_harness/README.md §3`；`10_机器活测与对账手册.md §B-增补16/17`。

---

## 一、最小证据集（缺一不得 PASS）

- **run 级 1 件**：`summary.json`（写 run 根）
- **case 级 9 件**：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`
- **另加 3 件**：`selfcheck.json` / `red_first.json` / `defects.json`
- 模板 = `evidence_manifest.template.json`。

**红线**：只校 4 件即 PASS = 绕过 F40（纪律级违规）；缺 run 级 `summary.json` 或 case 级任一 required = 不得 PASS。

---

## 二、`time_wall.json`（适配器实际 schema）

权威定义 = `run_wall/time_wall.schema.json`（取自 `test_entry_adapter.py:780-810`）：

- 顶层：`case_id / case_timeout_s / whole_timeout_s / step_timeout_s / stall_s / approval{...} / wall_actual / wall_limit / wall_violation / wall_trigger / started_at / finished_at`
- `approval`：`approved_overrun / human_approved / approval_ref / case_level / whole_level / effective_case_timeout_s / effective_whole_timeout_s`
- **不写** `resource` / `cleanup` / `evidence` 到本文件：
  - `resource` → `resources.json`
  - `cleanup` / `orphans` → `orphans.json`
  - 观测结果 → `result.json`

**GB-WALL 派生**：`overrun = approval.approved_overrun`；`approved_exception = approval.human_approved && approval_ref != ""`；写在 `wall/` 派生汇总，**不重定义适配器文件**。

---

## 三、六值与三值映射

见 `run_wall/six_value_map.json`。要点：

- 执行判定六值：`PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT`。
- `SKIP` 仅计划态，不计 verdict。
- 六值→三值：`PASS→已闭合`；`FAIL→未闭合`；其余→`当前不可判定`。
- `BLOCKED/UNDECIDABLE` 不得写成产品红/绿；`STALL/TIMEOUT` 不得写成空/False/空数组。

---

## 四、审批门

| 生效墙 | 必须具备 | 缺省 |
|---|---|---|
| `<=120s` | 无 | 允许 |
| `>120s, <=300s` | `--approved-overrun` + 非空 `--approval-ref` | exit 2 / BLOCKED / 不 spawn |
| `>300s` | `--human-approved` + 非空 `--approval-ref` | exit 2 / BLOCKED / 不 spawn |
| `>5min` | 跑前人类显式授权该轮 | 禁跑 |

1536 例外：仅 cherry renderer-browser / web typecheck，须人类审批；`BLOCKED(resource)` 不得改写成 PASS。

---

## 五、器械自检（观测动作发生性）

| 观测类型 | 必填证据 | 不成立 |
|---|---|---|
| 注入 | 提示词 SHA-256 + 核侧消息 id/文本命中 + 时间戳 + offset | UNDECIDABLE |
| DOM | 目标锚点 `querySelector` 命中数 >0 | UNDECIDABLE（命中 0 不得报渲染缺陷） |
| reload | `timeOrigin` 已变 + `nav_type=reload` | UNDECIDABLE |
| 进程/端口 | 目标 PID + 端口 owner（双栈去重，禁 `Select -First 1`） | UNDECIDABLE |
| 静态/文档 | 文件存在 + 关键节 grep + 行号/哈希 | UNDECIDABLE |

---

## 六、红先证两跑

- RED：反事实断言原文 + `AssertionError` 原文 + 时间戳 + 复算命令。
- GREEN：正向断言原文 + 通过输出 + 时间戳 + 复算命令。
- 结论：`pair_ok = GREEN.passed ∧ ¬RED.passed`；否则判据不得判绿。
- external/live 必须真实两跑；`pending_harness` / `not_run` 不作非恒真证据。

---

## 七、测试缺陷 D-T1~D-T5

| 类 | 含义 | 必填 |
|---|---|---|
| D-T1 | oracle 恒真/恒假 | 判据原文 + 反例 + 红先证 |
| D-T2 | 器械缺陷（selector/端口/编码/连接） | 器械自检 + 修正 |
| D-T3 | fixture/环境（状态污染/前置缺失） | 环境指纹 + 复现 |
| D-T4 | flake/负载敏感 | 并发度 + 隔离 ≥2 次结果 |
| D-T5 | stale/契约漂移 | 契约版本/哈希 + 差异 |

> 测试缺陷**不得转写成产品红/绿**；改断言/放宽阈值 = 测试变更，须留证据并重新红先证。

---

## 八、模板校验器

`run_wall/audit_wall_template.py`：

```powershell
python test_reports/f24gb/gb1_static_20261116/run_wall/audit_wall_template.py ^
  --evidence-dir test_reports/f24gb/gb1_static_20261116/channelA_static/evidence/L0-b
```

- 纯静态：读 `summary.json`、case 目录 9 件、`selfcheck/red_first/defects`、`time_wall.json` 字段；
- 断言：10 件 + 3 件齐、`time_wall` schema 合规、六值合法、`STALL/TIMEOUT` 非空 reason、审批字段与墙一致；
- 输出 `audit_wall_result.json`（`--out` 可覆盖）；exit 0/1。
- **不生产 oracle、不改证据**。

---

## 九、本批实际证据（结构自证）

| 证据 | 用途 | 结果 |
|---|---|---|
| `channelA_static/evidence/L0-b/**` | 适配器 10 件 + 3 件样例 | 结构齐（1.556s，RSS 70MB） |
| `channelA_static/evidence/L0-b_attempt1_blocked_approval/**` | 审批门 BLOCKED 原样保留 | BLOCKED（未改写 PASS） |
| `mapping/time_wall.json` / `b1_chain/time_wall.json` / `rt1_schema/time_wall.json` | 静态脚本墙 | `adapter_required=false`，subprocess=0 |

> 本模板**不宣称任何案 PASS**；只证明闸门可执行、证据可校验。
