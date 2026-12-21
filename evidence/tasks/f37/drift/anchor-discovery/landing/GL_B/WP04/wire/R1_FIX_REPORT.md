# WP-04 · R1（测试缺陷 D-T1）修复报告

- 日期：2026-11-16
- 角色：Leaf-1（同一 task_id 续接，GL-B）
- 触发：独立核验叶 Leaf-2 发现 **R1（D-T1 判据恒真）**
- 结论：**只改探针与证据；产品三文件未改**（见 §4 provenance）
- 本报告取代 `LEAF1_WIRE_REPORT.md` 中 `no_silent_drop` 的旧判据口径；旧 run/旧证据保留不删。

## 1. R1 修复点与新判据（file:line）

| 位置 | 内容 |
|---|---|
| `probe_wp04_wire.py:222` | `_segment_record_counts(segment)`：从**渲染文本**解析 `(record_lines, declared_remainder)`（只统计 banner 之间、剔除 `还有 K 个声明未展开` 的记录行） |
| `probe_wp04_wire.py:250` | `_assert_no_silent_drop(claims, rows, segment, expected, reported_shown)`：非恒真见证 |
| `probe_wp04_wire.py:268` | `_drop_last_record_line(segment)`：反事实「格式化器静默丢一行」 |
| `probe_wp04_wire.py:434` | `checks["no_silent_drop"] = not witness_error` |
| `probe_wp04_wire.py:436` | `checks["rendered_plus_remainder"]`：`rendered_shown + declared_remainder == N` |
| `probe_wp04_wire.py:455/477/496/515` | 四条 RED/GREEN：丢行 / claims 短缺 / rows 短缺 / remainder 少报 |
| `probe_wp04_wire.py:590` | `measurements.segment_witness`：rendered_shown / declared_remainder / claims / rows / expected / error |

新判据（全部同时成立才算 PASS）：

```
claims == N                                   # 生产侧记录数
∧ rows   == N                                 # 候选行数（Leaf-2 非恒真见证）
∧ reported_shown == rendered_record_lines     # 生产者计数与渲染文本一致
∧ rendered_record_lines + declared_remainder == claims   # 注入段无静默丢
```

- `remainder` 不再取生产 dict 的 `shown+remainder==claims`（`remainder := len(records)-shown`，代数恒真）；
  改为**解析注入段文本**，并显式从 `还有 K 个声明未展开` 取 K。
- 任一项被破坏 → `AssertionError`（§2 逐项 RED 证明）。

## 2. 红先证（RED / GREEN）

来自 `artifacts_r1fix/recall/result.json`，全部 `non_tautological=true`：

| 判据 | RED 断言 | RED 实际消息 | GREEN |
|---|---|---|---|
| `no_silent_drop_one_record_line_removed` | 删除 1 条渲染记录行、`reported_shown` 取真实渲染行数（2） | `rendered shown 2 + declared remainder 9997 != claims 10000` | 原段通过 |
| `no_silent_drop_claims_shortfall` | `claims = N-1` | `claims 9999 != expected 10000` | `claims=N` 通过 |
| `no_silent_drop_rows_shortfall` | `rows = N-1` | `rows 9999 != expected 10000` | `rows=N` 通过 |
| `no_silent_drop_remainder_underreported` | `还有 9997` → `还有 9996` | `rendered shown 3 + declared remainder 9996 != claims 10000` | 原段通过 |
| `recall_must_be_exact` | `recall == 0.9999` | `recall off-by-one` | `recall == 1.0` |
| `ingested_delta_match` | `ingested == N-1` | `delta was dropped` | `ingested == N` |
| `prepare_prompt_injects_header` | banner 缺席 | `no header injected` | banner 存在 |

- 本条 witness 的 GREEN 实测：`rendered_shown=3`、`declared_remainder=9997`、
  `claims=10000`、`rows=10000`、`expected=10000`、`error=""`。

## 3. 重跑（F40 唯一入口 + 重活锁）

| 运行 | run_id | 计数 | 证据根 |
|---|---|---|---|
| 探针 4 案（R1 修复后） | `20261116T070159Z_28352` | PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0 | `wire/evidence/probe_wire_run_r1fix/` |
| HSG 回归（R1 修复后） | `20261116T070254Z_25944` | PASS 1 / 其余 0；pytest `12 passed` | `wire/evidence/hsg_regression_run_r1fix/` |

- adapter 墙值：`recall 7.240s` / `delete_oversize 1.047s` / `bridge_down 1.060s` /
  `scale_1e5 19.674s`；`wall_actual_total=29.069s` < whole 300s。
- probe 内部：`6.643 / 0.055 / 0.038 / 18.656s`；RSS 峰值 74.2 / 53.2 / 53.1 / 214.0MB；
  avail 最低 9384.6MB（门 6144）。
- 制品新目录：`wire/artifacts_r1fix/**`（旧 `wire/artifacts/**` 未覆盖）；
  证据新目录 `probe_wire_run_r1fix/`、`hsg_regression_run_r1fix/`（旧证据未覆盖）。
- `orphans=[]`（adapter 每案九件套）。

## 4. 产品文件 provenance（sha256 + mtime）

开工前 = `wire/provenance_r1_before.json`；收工后 = `wire/provenance_r1_after.json`。

| 文件 | 开工前 | 收工后 | 本轮变化 |
|---|---|---|---|
| `u0_http_bridge.py` | `C056AE6177979A4BC5C6984256D1D565B80629B1896361E1DB615655AC47222F` @ 2026-11-16T14:44:24+08:00 | 同左 | **否** |
| `u0_hsg_signal.py` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` @ 2026-11-16T14:33:34+08:00 | 同左 | **否** |
| `u0_anchor_d2.py` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` @ 2026-11-16T14:34:27+08:00 | 同左 | **否** |

> **外部改动如实报告**：`u0_http_bridge.py` 在本轮开工**之前**已被外部改动
> （上一轮本叶运行时的 sha256 为 `AB45C9CC9EA1EA067488C9CC54DB908C02AFFF6F1E27E01FAC3FA258B867D749`，
> 现为 `C056AE61…`，mtime `14:44:24`，size 299347→299120）。本叶**未覆盖**该文件；
> 已复核当前版本仍包含本波次接线（`_get_anchor_d2` / `_consume_governance_event` /
> `anchorD2` / `set_wired(True)`）且 `py_compile` 通过。本轮所有重跑均针对当前版本。

## 5. 是否改动产品

**否。** 本轮只写 `landing/GL_B/WP04/wire/**`：

- `wire/probe_wp04_wire.py`（R1 判据）
- `wire/provenance_r1_before.json`、`wire/provenance_r1_after.json`
- `wire/artifacts_r1fix/**`、`wire/evidence/probe_wire_run_r1fix/**`、
  `wire/evidence/hsg_regression_run_r1fix/**`、本报告

未写：三产品文件、`public/**`、`cui/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、
`current-note.md`、根 `AGENTS.md`。

## 6. 已知限制

- 注入段解析以当前渲染格式（banner + `scope | anchor_id | status | authority | hash12 | path`
  + `还有 K 个声明未展开`）为准；若后续 formatter 改格式，需同步解析规则（WP-03 变更时评估）。
- `header_context` 每次仍经 `candidate_rows()`（O(N) schema 校验，不扫盘但非 O(k)）→ WP-03（GAP-A2）。
- >4KB 无逐条 visibility 字段（F8-G1，回 WP-01 s0601）。
- 通道 B 仍为 `BLOCKED(no_dev_live_boundary)`；1e6 未跑。
- R1 修复仅解决 **D-T1 判据恒真**；闭合仍需 Leaf-2 复核 + GL-B 收口 + GN-004/人类 `[V]`。
