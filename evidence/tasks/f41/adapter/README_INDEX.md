# F41 · G-A 适配器证据索引（README_INDEX）

> 用途：把「**最终字节**」与自测 / 红先证证据一一对齐，替代散落的固定日志名。
> 最后更新：2026-11-21 13:06（GN-004 S12：`--self-test` help 口径校正）。
> 纪律：本文件只索引，不替代证据本体；每个数值都可回溯到目录/日志。

## 一、最终字节

| 文件 | bytes | lines | sha256 | mtime |
|---|---|---|---|---|
| `test_reports/_harness/test_entry_adapter.py` | **159,510** | **3,480** | `a5bfc408b6b9634b8b363080e4f9d06909fd18d6a5347eb27e3a3be54f52a32f` | 2026-11-21T13:04:54 |
| `test_reports/_harness/README.md` | 见 `Get-Item`（本波次更新） | — | — | 2026-11-20 |
| `test_reports/f41/adapter/verify_wp21_gate.py` | 红/绿 gate harness（含 R8 缺 P2） | — | — | 2026-11-20 |
| `test_reports/f41/adapter/verify_hard4_unique.py` | HARD-4 红/绿 harness | — | — | 2026-11-20 |

改前快照：`test_reports/f41/adapter/before_s12/`（S12 help 口径修复前）；上一波 `before_s3/`。
外部变更保留：`read_avail_mb_stable` / `confirm_avail_gate` / `AVAIL_CONFIRM_TICKS`（他方 14:24 引入，本组未改语义）。

> **版本单点（S3）**：`ADAPTER_RUNBOOK_VERSION` 仅作 fallback；运行期读 `.opencode/skills/mdlt-machinery/references/runbook.md` 首行 `# MDLT Runbook vX.Y.Z`。`runbook_version_source` ∈ `runbook_head` / `fallback_const` / `cli`；fallback 时 stderr 告警（不静默）。

## 二、自测（最终口径）

| 口径 | 结果 | 证据 |
|---|---|---|
| **26-id 最终（S12：help 口径校正）** | **PASS · 16.464s** · 26/26 | `test_reports/f40_test_adapter/self_test/20261121T050521Z_22276/`；日志 `f41/adapter/S12_SELF_TEST_final.log`（`RUNBOOK_VERSION_RESOLVED=1.3.1 SOURCE=runbook_head`） |
| 26-id 上一波（S3：版本单点） | PASS · 18.103s | `self_test/20261120T091110Z_35736/` |
| 26-id 上一波（S22/S23 收口） | PASS · 18.298s | `self_test/20261120T085804Z_35416/` |
| 26-id 高负载波动（不作口径） | 46.87s（外部会话占满 CPU） | `self_test/20261120T084237Z_35592/` |
| 24-id 最终（历史口径） | PASS · 15.669s | `self_test/20261120T062533Z_30276/` |
| 24-id 早期波动（勿引用） | 16.336s | `self_test/20261120T052403Z_30612/` |

## 三、红先证（全部在 **最终字节** 上）

| 项 | 结果 | 证据 |
|---|---|---|
| gate GREEN G1–G7 | **7/7 PASS · 4.936s** | `f41/adapter/GREEN_gate_final.log`（`runs_gate/20261120T0857…_green`） |
| gate RED R1–R8 | **8/8 CONFIRMED · 4.517s** | `f41/adapter/RED_gate_final.log`（`runs_gate/20261120T085742Z_21808_red`） |
| **S16 缺 P2 独立红证（R8）** | CONFIRMED：真实 adapter 跑 missing-P2 → `rc=2 / manifest_invalid`；反事实 `rc==0` → AssertionError | `RED_gate_final.log` 的 `R8_G3_missing_p2_accepted`；另有纯函数级 `RED_s16_missing_p2_pure.log` |
| HARD-4 GREEN（S22/S23 + 纯函数 + main 零写入） | **8/8 PASS** | `f41/adapter/GREEN_unique.log`（指向最终自测目录） |
| HARD-4 RED（5 条反事实） | **5/5 CONFIRMED** | `f41/adapter/RED_unique.log` |
| S3 版本单点（运行期读） | `1.2.0` / `runbook_head`（直接 run）；`9.9.9` / `cli`（显式覆盖）；缺失/坏首行 → `fallback_const` + 告警 | `S3_evidence/head_run/01_python/result.json`、`S3_evidence/cli_run/01_python/result.json`、`S3_direct_run_head.log`、`S3_cli_override.log` |

> 两跑 harness 均记录 `adapter_sha256 = 1b1afa4c…`（见 `runs_gate/*/meta.json`），与上表最终字节一致。

## 四、实现定位（最终字节）

| 判据 | 位置 |
|---|---|
| 证据目录唯一性判定 | `check_evidence_dir_policy()` :229 |
| 主入口拦截（零写入、exit 2） | `main()` :1968（`ADAPTER_PREFLIGHT_BLOCKED=`） |
| 非破坏性 touch（替代 `write_bytes(b"")`） | `_create_empty_file()` :102；调用 :1142 |
| 逃生阀 CLI | `--allow-existing-evidence-dir` :1800；写入 `result/summary.evidence_dir_policy` |
| manifest 结构闸门 | `validate_mdlt_manifest()` / `_manifest_shape_problems()` |
| PyYAML 懒加载 | `_get_yaml()` :38（仅省启动成本，不改语义） |
| **版本单点解析（S3）** | `default_runbook_path()` :309 / `read_runbook_version()` :313 / `resolve_runbook_version()` :345；`main()` :2008、`run_self_test()` :2318 |

## 五、环境事实与复跑命令

- 资源采样（阻塞窗口）：`f41/adapter/RESOURCE_GATE_SAMPLES.json`（16:39，avail 3,329–3,341MB）。
- 复跑（可在资源窗口重放）：
```text
python test_reports/_harness/test_entry_adapter.py --self-test
python test_reports/f41/adapter/verify_wp21_gate.py --mode green
python test_reports/f41/adapter/verify_wp21_gate.py --mode red
python test_reports/f41/adapter/verify_hard4_unique.py --mode green --self-test-dir <最新 self_test 目录>
python test_reports/f41/adapter/verify_hard4_unique.py --mode red   --self-test-dir <最新 self_test 目录>
```

## 六、其它

- **S12**：`--self-test` help 已从「S1-S13」改为「S1-S23（26 ids: S6a/b/c, S10a/b, S14-S17, S18-S21, S22/S23）」，与代码 `expected=[...]` 及 README §7 一致；证据 `_s12_help.txt`。
- `verify_wp01_wp02.py`：WP-0.1/0.2 红/绿 harness（13:06，旧字节；语义仍有效）。
- `RESIDUALS.md`：R1–R16；R12/R13/R15/R16 本波次状态见该文件。
- `RESOURCE_GATE_SAMPLES.json`：资源门阻塞证据（非产品结论）。
