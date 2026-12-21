# WP2 · 命令与原始输出

> 工作目录：`D:\eureka_agent`。所有正式执行经 F40 适配器（唯一入口）。
> 本文件只记录可复算命令与关键原始输出；完整证据在 `wp2/*.json` 与 `adapter_final_v4/**`。

---

## 1. 编译检查

```powershell
python -m py_compile `
  "modules/模块13_Homura-s-gun锚点契约/extractors/header_declared.py" `
  "modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py" `
  "test_reports/f37/drift/wp2/build_fixtures.py" `
  "test_reports/f37/drift/wp2/wp2_probe.py" `
  "test_reports/f37/drift/wp2/wp2_corpus.py" `
  "test_reports/f37/drift/wp2/wp2_red_first.py"
```

输出：

```text
COMPILE_OK
```

---

## 2. fixture 生成（幂等）

```powershell
python "test_reports/f37/drift/wp2/build_fixtures.py"
python "test_reports/f37/drift/wp2/build_fixtures.py"
```

输出（第一次 / 第二次）：

```text
{"changed_files": 14, "fixtures": 16}
{"changed_files": 0, "fixtures": 16}
```

> 第二次 `changed_files=0` = 幂等。fixture 数与期望：A-D2-01..11（11）+ A-D1-02（1）+ A-D4-01..04（4）= 16。

---

## 3. 主探针（位置矩阵 / 哈希三性质 / 豁免 / 9 格 / 自检）

```powershell
python "test_reports/f37/drift/wp2/wp2_probe.py"
```

输出：

```json
{"status": "PASS", "selfcheck": {"fixtures_all_read": true, "fixtures_count": 16, "position_rows": 16, "capture_calls": 44, "validator_document_calls": 48, "observation_actions_happened": true, "ok": true}, "position": {"status": "PASS", "pass": 16, "count": 16}, "bodyhash": {"status": "PASS", "p1": true, "p2": true, "p3": true, "p3_files": 130}, "exemption": {"status": "PASS", "real": {"legacy_files": 86, "legacy_exempt_on_archive_path": 86, "legacy_not_exempt_on_other_path": 86, "new_standard_files": 86, "new_standard_not_exempt": 86, "h05_exempt_on_exact_path": true, "h05_not_exempt_elsewhere": true}}, "policy": {"status": "PASS", "cells": 9, "carrier_checks": {"header_mode_on_legacy_only": {"primary": "AH-MISSING", "expected": "AH-MISSING", "ok": true}, "legacy_mode_on_header_only": {"rules": ["DOC-UNIQUE"], "expected": "DOC-UNIQUE", "ok": true}}}}
```

证据文件：

```text
test_reports/f37/drift/wp2/position_matrix.json
test_reports/f37/drift/wp2/bodyhash_triple.json
test_reports/f37/drift/wp2/exemption_predicate.json
test_reports/f37/drift/wp2/policy_matrix.json
test_reports/f37/drift/wp2/selfcheck.json
test_reports/f37/drift/wp2/wp2_result.json
```

---

## 4. 真实语料 + off 回退 + CLI 策略

```powershell
python "test_reports/f37/drift/wp2/wp2_corpus.py"
```

输出：

```text
"PASS"
```

`corpus_summary.json`：

```json
{"status": "PASS", "corpus": "PASS", "rollback": "PASS", "cli": "PASS",
 "rows": {"legacy86_warn": true, "legacy86_warn_hash_none": true, "legacy86_enforce": true,
          "new_standard86_warn": true, "new_standard86_enforce": true,
          "h14_44_warn": true, "h05_warn": true, "f701_warn": true,
          "f701_enforce": true, "full_set_warn": true},
 "rollback_rows": {"legacy86": true, "new_standard86": true, "h14_44": true,
                   "h05": true, "f701_v2": true, "h01_fixtures": true,
                   "h02_fixtures": true, "wp2_fixtures": true}}
```

关键语料实测（`corpus_result.json`）：

```text
legacy86_warn:        files=86,  ah_primary={},                legacy_carrier=86,  L-03=8,  ah_block=false
legacy86_warn_hash-none: files=86, verdict=PASS, violations=0, legacy_carrier=86
new_standard86_warn:  files=86,  ah_primary={AH-RETIRED:86},   legacy_carrier=86,  L-03=8,  ah_block=false
h14_44_warn:          files=44,  ah_primary={AH-RETIRED:44},   legacy_carrier=44,  L-03=13, ah_block=false
h05_warn:             claims=86, ah_primary={},                legacy_carrier=1,   L-03=8,  ah_block=false
f701_warn:            ah_primary={}, AH-RETIRED-MANIFEST=1,    L-03=10（5 唯一证据 × 2 claims）, ah_block=false
full_set_warn:        files=217, claims=302, L-03=37, AH-RETIRED=130, legacy_carrier=217
```

off 回退（`rollback_off.json`，与备份 validator `f80df470…` 逐项对拍）：

```text
legacy86            equal=true
new_standard86      equal=true
h14_44              equal=true
h05                 equal=true
f701_v2             equal=true
h01_fixtures        equal=true
h02_fixtures        equal=true
wp2_fixtures        equal=true
problems = []（全部语料）
```

CLI 策略（`cli_carrier_policy.json`）：

```text
off     rc=0 effective=off     ok=true
warn    rc=0 effective=warn    ok=true
enforce rc=0 effective=enforce ok=true
```

---

## 5. 红先证（10 对）

```powershell
python "test_reports/f37/drift/wp2/wp2_red_first.py"
```

输出：

```text
{"status": "PASS", "pass": 10, "count": 10}
```

逐对（`red_first_result.json`）：

```text
R1-tail               RED ok  GREEN ok
R2-after-h2           RED ok  GREEN ok
R3-paragraph-before   RED ok  GREEN ok
R4-dual               RED ok  GREEN ok
R5-no-header          RED ok  GREEN ok
R6-archive-active     RED ok  GREEN ok
R6b-archive-positive  RED ok  GREEN ok
R7-bodyhash-position  RED ok  GREEN ok
R8-bodyhash-body      RED ok  GREEN ok
R9-warn-severity      RED ok  GREEN ok
```

RED 原始断言示例：

```text
A-D2-05_block_at_tail.md: expected None, got 'AH-POSITION'
A-D2-07_header_and_anchor.md: expected 'AH-MISSING', got 'AH-DUAL'
is_archived_legacy_doc expected True, got False          # active claim 反例
is_archived_legacy_doc expected False, got True          # 合规 archived 正例
body_hash position: values unexpectedly equal (...)       # 误期望“不相等”
body_hash body sensitivity: ... values unexpectedly equal # 误期望“不变”
A-D2-08_legacy_only_active.md: expected severity 'block', got 'warn'
```

---

## 6. F40 唯一入口（正式执行）

```powershell
python "test_reports/_harness/test_entry_adapter.py" `
  --cwd "D:/eureka_agent" `
  --script "test_reports/f37/drift/wp2/wp2_probe.py" `
  --script "test_reports/f37/drift/wp2/wp2_corpus.py" `
  --script "test_reports/f37/drift/wp2/wp2_red_first.py" `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f37/drift/wp2/adapter_final_v4" `
  --parallel 1
```

输出（适配器日志）：

```text
run_id=20261111T122349Z_34836
[01_wp2_probe.py]     natural exit rc=0 status=PASS
[02_wp2_corpus.py]    natural exit rc=0 status=PASS
[03_wp2_red_first.py] natural exit rc=0 status=PASS
exit_code=0 counts={'PASS': 3, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0} total_wall=6.825s
```

`adapter_final_v4/summary.json` 关键字段：

```json
{"run_id": "20261111T122349Z_34836",
 "counts": {"PASS": 3, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0, "STALL": 0, "TIMEOUT": 0},
 "exit_code": 0,
 "wall_actual_total": 6.825,
 "cases": [
   {"id": "01_wp2_probe.py", "status": "PASS", "wall_actual": 1.053, "exit_code": 0},
   {"id": "02_wp2_corpus.py", "status": "PASS", "wall_actual": 5.201, "exit_code": 0},
   {"id": "03_wp2_red_first.py", "status": "PASS", "wall_actual": 0.543, "exit_code": 0}
 ]}
```

> 首次适配器运行（`adapter_final`）同为 3/3 PASS；`adapter_final_v4` 为最终证据（代码/README 收尾后复跑）。

---

## 7. 与原 validator 的 diff（可复算）

```powershell
python -c "import difflib,pathlib; b=pathlib.Path(r'test_reports/f37/drift/backup/f80df470453c7aee319e8aed07dc70d47b2f041c08906c6546f08a02fd0e23db.md').read_text(encoding='utf-8').splitlines(); n=pathlib.Path(r'modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py').read_text(encoding='utf-8').splitlines(); d=list(difflib.unified_diff(b,n,fromfile='backup/anchor_validate.py',tofile='validators/anchor_validate.py',lineterm='')); pathlib.Path(r'test_reports/f37/drift/wp2/diff').mkdir(parents=True,exist_ok=True); pathlib.Path(r'test_reports/f37/drift/wp2/diff/anchor_validate.diff').write_text('\n'.join(d)+'\n',encoding='utf-8',newline='\n')"
```

统计：

```text
old_lines 1540  new_lines 2309  added 786  removed 17  diff_lines 980
```

> 备份文件 `f80df470…md` 的 sha256 与修复前 `validators/anchor_validate.py` 完全一致（56660 B）。

---

## 8. 复算补充命令

```powershell
# 单 fixture warn
$env:EUREKA_HSG_HEADER='warn'
python "modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py" `
  "test_reports/f37/drift/wp2/fixtures/A-D2-05_block_at_tail.md" --quiet --json-out tmp_one.json

# 策略打印
python "modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py" --print-carrier-policy

# 归档语料（warn）
$env:EUREKA_HSG_HEADER='warn'
python "modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py" `
  ".trae/documents/archive/anchors/legacy" `
  --hash-scope all --max-files 240 --max-claims 512 --timeout 60 --quiet --json-out tmp_legacy.json
```

> 注：归档目录含 `index.md`（无块，不计载体）；WP2 的 86 计数使用显式 86 文件清单（排除 `index.md`），见 `wp2_corpus.py`。

---

## 9. 时间墙 / 资源

- 适配器 case 墙 120s / whole 120s；实测 6.825s。
- 脚本内 `time.monotonic` 硬 deadline：probe 100s / corpus 100s / red 90s；每次调用 `check_deadline()`。
- 无 dev/live、无浏览器、无可见窗；所有子进程经适配器/Python 默认无窗。
