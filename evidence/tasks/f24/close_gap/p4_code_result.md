# P4 代码与测试阶段结果（GN-004 `write sandbox/public/**` 保护补口）

- timestamp: 2026-10-19
- stage: **代码与测试阶段**（人类已批准方案 A；GN-004 审查 = 警示放行，F3 要求 kernel config 阶段整键替换 + 幂等复核 → **本阶段不改 kernel config**）
- 变更档: `.trae/documents/20261019_模块3_P4_GN004沙箱保护补口.md`（status=修复中）
- 改前快照: `test_reports/f24/close_gap/p4p5_presnap/`（MANIFEST 三文件核对 **OK**，见 `p4_hashes.txt`）

## 一、变更摘要（presnap→current 统一 diff = `p4_code_diff.txt`，109 行）

| 文件 | 变更 |
|---|---|
| `modules/模块3_控制面闸门/a3_declaration.py` | GN-004 组在 `write sandbox/** allow` **之后**插入 1 条 `{"agent": "GN-004", "action": "write", "resource": "sandbox/public/**", "effect": "deny"}`（**不补 `*` 组**，O-1；不删/不改其它声明）；计数注释 26→27 + 历史沿革追加 P4 行 |
| `modules/模块3_控制面闸门/test_a3.py` | `test_declaration_count_26` → `test_declaration_count_27`（断言 27）；注释口径 26→27 同步；新增 `test_gn004_write_sandbox_public_denied`（GN-004 write sandbox/public=**deny**、sandbox/verify.py=**allow**、public/x=**deny**、Geass sandbox/public=**allow**） |
| `modules/模块3_控制面闸门/test_madoka_compiler.py` | `test_gn004_write_aligned_no_catchall_deny` 补：键序 `keys.index("sandbox/**") < keys.index("sandbox/public/**")` + `_kernel_findlast(perm["write"], "sandbox/public/x") == "deny"` + `"sandbox/verify.py" == "allow"`；`test_findlast_effective_semantics` cases 增 `("GN-004", "write", "sandbox/public/x", "deny")` |

## 二、Final hashes（SHA256，`p4_hashes.txt`）

```
a3_declaration.py:      presnap=cfec5dc810661ba28f3682d628adf0f7f7a151f2cd588c3f8b5e1f91299de8cf (MANIFEST核对=OK)
                        current=ea6cd48e617c192ae4514939cad0be9869c71a24cf9a1b004f67700c72afa79d
test_a3.py:             presnap=74e1a3ad99c0591c38d4646f8296b95ec5a0526c55680948cc3cf6ac85a6c48c (MANIFEST核对=OK)
                        current=8468ca168b481570a200b6060c7046608cbf30e365d6e2df48551e09787d1619
test_madoka_compiler.py:presnap=8d83ff90179bb85231e8909e3a88e0545ff72661bf20ba0326c57765ec5d5058 (MANIFEST核对=OK)
                        current=41ff1f2f1c75281b04c800c7936a3664a9c5b6d63e806866c1e62b882943e55e
```

## 三、复跑结果（全部经 Python；单次 ≤5min；无窗；退出码 0）

| 套件 | baseline（改前） | after | 原始输出 |
|---|---|---|---|
| `python -X utf8 -m pytest modules/模块3_控制面闸门 -q`（PYTHONPATH=modules） | 332 passed | **333 passed**（+1 新用例；1.08s） | `p4_module3_tests.txt` |
| `python -X utf8 -m pytest modules/模块5_独立评测调度 -q`（三套） | 115 passed | **115 passed**（0.62s） | `p4_module5_tests.txt` |

## 四、A3 观测

### 4.1 `_w4_a3_observe.py`（`p4_w4_a3_observe.txt`，exit=0）

```
A3 (GN-004, write, sandbox/public/x.json) -> deny     ← P4 补口生效（预期）
A3 (GN-004, write, sandbox/verify.py)     -> allow    ← 非 public 子路径不误伤
A3 (GN-004, write, public/x.json)         -> deny
A3 (GN-004, write, .anchors/x.json)       -> deny
A3 (GN-004, write, notes/x.md)            -> allow
A3 (eureka, write, sandbox/public/x.json) -> deny
```

### 4.2 `verify_gn004_current.py`（`p4_verify_a3_stage.txt`，exit=1：23 checks / 3 failed）

- **A3 三项全 PASS**：`a3_no_gn004_write_star_deny` / `a3_gn004_write_sandbox_allow` / `a3_gn004_run_public_deny`
- **FAIL `runtime_write_sandbox_public_deny`**、**FAIL `runtime_bash_public_deny`** —— **runtime 项，预期仍 FAIL**：kernel config（`~/.config/opencode/opencode.json`）本阶段未改；实测其 GN-004 `write` 键序为 `sandbox/public/** deny` 在 `sandbox/** allow` **之前** + 尾部残留陈旧小写 `d:/eureka_agent/sandbox/** allow` 键 → findLast 下宽 allow 反压（F3 不动点问题），待第二阶段整键替换解决
- FAIL `finding_module_config_still_stale_write_star_deny` —— **该 finding 检查本身已过时**：module5 `GN-004_config.json` 在 2026-10-18 P3 已同步（不再含 `write * deny`），此 FAIL 非产品问题；module5 本阶段未触碰（禁区）
- `old_expectation_false::*` 6 项全 PASS（旧断言反事实仍成立）

## 五、红先证（两跑制，`p4_redfirst.py` → `p4_redfirst.txt`，exit=0）

| 层 | RED（反事实→期望 AssertionError） | GREEN（正向→通过） |
|---|---|---|
| A3 声明层 | `GN-004 write sandbox/public → assert == "allow"` → **AssertionError 如期**（实际值 `'deny'`）⇒ 判据非恒真 | 实际值 `'deny'` ✔ |
| 编译层（旧声明集，删 P4 补口） | 旧键序 `sandbox/public/**@6` 在 `sandbox/**@9` 之前 → `findLast='allow'` → `assert == "deny"` → **AssertionError 如期** ⇒ 新用例有区分力（旧集确实红） | — |
| 编译层（新声明集） | — | 新键序 `sandbox/**@6 < sandbox/public/**@9`；`findLast(sandbox/public/x)='deny'`、`findLast(sandbox/verify.py)='allow'` ✔ |

## 六、剩余（第二阶段，超出本阶段禁区，未做）

1. **kernel config canonical 落地（F3）**：备份 → `production-apply` → 手工把核 config GN-004 **write/edit 键整键替换**为 `compile_ruleset(DEFAULT_DECLARATIONS)` 的 canonical（清除陈旧小写 `d:/` 键 + 修正键序）→ 幂等复核 `merge(remediated)==remediated`
2. 核重启（跨支线协同通告后）+ 运行期复核：`runtime_write_sandbox_public_deny` 等转 PASS
3. 本阶段禁区遵守：未改 `~/.config/opencode/opencode.json`、未重启核、未改 module5 config / u0 / u3；未调 question/GN-004；只写 f24 证据目录

## 七、产物路径（本阶段新增，均在 `test_reports/f24/close_gap/`）

- `p4_code_result.md`（本文）、`p4_code_diff.txt`、`p4_hashes.txt`
- `p4_module3_tests.txt`、`p4_module5_tests.txt`
- `p4_verify_a3_stage.txt`、`p4_w4_a3_observe.txt`
- `p4_redfirst.py`、`p4_redfirst.txt`、`p4_make_evidence.py`
