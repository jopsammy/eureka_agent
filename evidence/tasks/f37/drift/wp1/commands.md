# f37 drift repair · WP1 契约与策略层 · 命令与原始输出

> 叶子：叶 P1（WP1）· 写面自证见 `REPORT.md` §九。
> 全部命令在 `D:\eureka_agent` 下执行；无 dev/live、无核/桥、无网络。
> 唯一入口纪律：正式执行 = 适配器 `test_reports/_harness/test_entry_adapter.py`；直跑仅作调试与辅助证据（P1-12 口径）。

---

## 1. fixture 哈希回填（幂等自检）

```text
> python test_reports/f37/drift/wp1/set_fixture_hashes.py
{"files": 10, "changed": 9, "unchanged": 1, "second_pass_changed": 0, "errors": []}

> python test_reports/f37/drift/wp1/set_fixture_hashes.py
{"files": 10, "changed": 0, "unchanged": 10, "second_pass_changed": 0, "errors": []}
```

第二次 `changed=0` = 幂等；`second_pass_changed=0` = 进程内二次复算也不再变化；无 placeholder 残留、`body_hash` 稳定。

> 说明：`set_fixture_hashes.py` 同时把每个 fixture 里「引用本 schema 的 evidence.hash」刷新到 schema 当前 sha256（`evidence_hash_replaced`），因此 schema 任何后续改动都会被下一次运行对齐，不会被旧的证据哈希悄悄带偏。

## 2. 主探针（schema / policy / AH 码表 / 10 fixture / 单点 grep）

```text
> python test_reports/f37/drift/wp1/wp1_probe.py
{"checks_total": 19, "checks_failed": [], "fixtures": 10, "files_scanned": 111}
exit=0
```

## 3. 红先证（两跑制）

```text
> python test_reports/f37/drift/wp1/wp1_red_first.py
{"pairs_total": 7, "pairs_failed": []}
exit=0
```

7 对「RED 必败 / GREEN 必过」全部成立（明细见 `red_first_result.json`）。

## 4. 正式执行：F40 唯一入口适配器

### 4.1 首次尝试（被审批门拒绝，如实登记）

```text
> python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/f37/drift/wp1/wp1_probe.py --case-id wp1-schema-policy \
    --script test_reports/f37/drift/wp1/wp1_red_first.py --case-id wp1-red-first \
    --script test_reports/f37/drift/wp1/set_fixture_hashes.py --case-id wp1-fixture-hashes-idempotency \
    --evidence-dir test_reports/f37/drift/wp1/adapter --case-timeout-s 120 --whole-timeout-s 300

2026-11-11T11:45:35+00:00 approval_ok=False reason=whole_timeout_s=300.0s>120s requires --approved-overrun (approval_required)
2026-11-11T11:45:35+00:00 exit_code=2 counts={'PASS': 0, 'FAIL': 0, 'BLOCKED': 3, ...} total_wall=0.025s
exit=2
```

`BLOCKED(approval_required)`、未 spawn —— 非产品红/绿，不改判据，改走 `≤120s` 墙重跑。

### 4.2 全绿运行（3 case ≤120s 墙）

```text
> python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/f37/drift/wp1/wp1_probe.py --case-id wp1-schema-policy \
    --script test_reports/f37/drift/wp1/wp1_red_first.py --case-id wp1-red-first \
    --script test_reports/f37/drift/wp1/set_fixture_hashes.py --case-id wp1-fixture-hashes-idempotency \
    --evidence-dir test_reports/f37/drift/wp1/adapter_final --case-timeout-s 120 --whole-timeout-s 120

2026-11-11T11:49:44+00:00 approval_ok=True
2026-11-11T11:49:44+00:00 [wp1-schema-policy] natural exit rc=0 status=PASS
2026-11-11T11:49:45+00:00 [wp1-red-first] natural exit rc=0 status=PASS
2026-11-11T11:49:45+00:00 [wp1-fixture-hashes-idempotency] natural exit rc=0 status=PASS
2026-11-11T11:49:45+00:00 exit_code=0 counts={'PASS': 3, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0} total_wall=1.638s
exit=0
```

早前一轮同参数（代码尚未含 evidence-hash 刷新，故其证据已被本轮取代）也 3/3 PASS：`drift/wp1/adapter/summary.json`（`run_id=20261111T114544Z_36868`）。**权威证据 = `adapter_final/summary.json`（`run_id=20261111T114944Z_35680`）**。

## 5. 单点 grep（独立第二来源）

`rg` 不在 PATH（`不是 cmdlet/脚本或可运行程序`），改用 opencode 专用 Grep 工具（不经 bash，故 `public/**` 不在 bash 权限门内）：

```text
Grep("EUREKA_HSG_HEADER", path=D:\eureka_agent\modules)
Found 2 matches
  modules/模块13_Homura-s-gun锚点契约/core/header_policy.py
    Line 3: ``EUREKA_HSG_HEADER`` is read **only here** (spec 2.5 single-point discipline,
    Line 28: ENV_VAR: Final = "EUREKA_HSG_HEADER"

Grep("EUREKA_HSG_HEADER", path=D:\eureka_agent\.opencode)  -> No files found
Grep("EUREKA_HSG_HEADER", path=D:\eureka_agent\.eureka)    -> No files found
Grep("EUREKA_HSG_HEADER", path=D:\eureka_agent\public)     -> No files found
```

机器扫描（`wp1_probe.py` 的 `grep.single_read_point`，代码面 `.py/.ts/.tsx/.js/.jsx`，roots = `modules` / `.opencode` / `.eureka`）：

```text
{"path": "modules/模块13_Homura-s-gun锚点契约/core/header_policy.py", "env_name_occurrences": 2, "environ_accesses": 1}
files_scanned=111, bytes_scanned 见 wp1_result.json
```

即：**唯一读取点** = `core/header_policy.py`；该文件 `os.environ` 访问数 = **1**（`os.environ.get(ENV_VAR)`）；`ah_codes.py` 对该变量名 **0 次提及**（只导入 `POLICY_WARN/POLICY_ENFORCE` 常量）。

## 6. 语法闸门

```text
> python -m py_compile core/header_policy.py core/ah_codes.py wp1_probe.py wp1_red_first.py set_fixture_hashes.py
compile_exit=0
```

## 7. 产物哈希（复算命令）

```text
Get-FileHash -LiteralPath <file> -Algorithm SHA256
```

见 `REPORT.md` §六 表格（sha256 已逐文件登记）。
