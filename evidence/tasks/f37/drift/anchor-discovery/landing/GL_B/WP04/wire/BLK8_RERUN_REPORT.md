# WP-04 · BLK-8 当前版本重跑报告

- 日期：2026-11-16
- 角色：Leaf-1（同一 task_id 续接，GL-B）
- 触发：LAND-VERIFY **BLK-8**——当前 `u0_http_bridge.py` 指纹与上次验收不同，需在当前版本重跑 WP-04 验收
- 结论：**当前版本 4/4 PASS + HSG 12 passed；WP-04 判据与旧验收一致（无回归）**
- 未改产品三文件、未改探针；仅新增 `wire/**` 证据与报告

## 1. Provenance（开工 / 收工）

来源：`wire/blk8_provenance_before.json` / `wire/blk8_provenance_after.json`（完全一致）。

| 文件 | sha256 | mtime | size |
|---|---|---|---|
| `u0_http_bridge.py` | `15C12BD50F4006F31DF871A247254CAA016DEF372480F34BB52D724920AE1922` | 2026-11-16T17:43:24+08:00 | 327036 |
| `u0_hsg_signal.py` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` | 2026-11-16T14:33:34+08:00 | 40551 |
| `u0_anchor_d2.py` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` | 2026-11-16T14:34:27+08:00 | 43208 |

- 与 GL-B 预检一致（bridge `15C12BD5…1922` / 17:43:24 / 327036B）。
- 重跑期间**无外部改动**（before == after）。
- 三文件 `py_compile` OK；bridge 当前符号在位：
  `_get_anchor_d2:573`、`_consume_governance_event:596`、
  `d2.observe_kernel_event:614`、`payload["anchorD2"]:4920`、`set_wired(True):6547`。

## 2. 4 案结果（F40 + 重活锁）

| 项 | 值 |
|---|---|
| run_id | `20261116T101350Z_31400` |
| 计数 | PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0 |
| 证据根 | `wire/evidence/blk8_probe_run/` |
| artifacts | `wire/artifacts_blk8/`（旧 artifacts 未覆盖） |
| 锁 | `heavy_case_lock run --owner GL-B-WP04-BLK8 --timeout 300` → PASS（avail 7171MB） |
| 审批 | `--approved-overrun --approval-ref GL-B-WP04-BLK8` |

| case | status | adapter wall | probe 内部 | RSS max |
|---|---|---|---|---|
| recall (1e4) | PASS | 11.043s | 10.056s | 75.0MB |
| delete_oversize | PASS | 1.070s | 0.044s | 53.1MB |
| bridge_down | PASS | 1.056s | 0.041s | 53.6MB |
| scale_1e5 | PASS | 31.965s | 31.088s（feed 8.908s） | 213.6MB |

- `wall_actual_total=45.190s` < 300s；每案九件套；`orphans=[]`。
- avail 最低 7031.9MB（门 6144）。

## 3. 判据实测（当前版本）

| # | 判据 | 实测 |
|---|---|---|
| recall 1e4 | recall==1.0；claims==rows==N；非恒真注入见证 | recall 1.0（10000/10000）；rendered_shown=3 / declared_remainder=9997 / claims=10000；witness `error=""` |
| recall 1e5 | recall==1.0 | recall 1.0（100000/100000）；feed 8.908s；case 31.088s < 120s |
| delete | `{gone,keep}→{keep}` | `before_two=true`、`gone_candidate_removed=true`、`keep_remains=true`、`gone_injection_removed=true` |
| >4KB | blind=1 且不入候选行 | `blind_present=true`、`blind_explicit=true`、`ctx_blind_count=true`、`ctx_degraded=true`、`os_not_candidate=true` |
| 桥 down | d2_unavailable + degraded + 空段 + FS 零调用 | `down_reason=true`、`down_degraded=true`、`down_segment_empty=true`、`no_fs_fallback=true`；disabled 同口径 |

## 4. 红先证 / 器械自检（当前版本复跑）

- `artifacts_blk8/<case>/result.json:red_first`：recall 7（含 4 条非恒真 `no_silent_drop` 见证）/
  delete_oversize 5 / bridge_down 4 / scale 3，**全部 `red_ok=true`、`green_ok=true`、
  `non_tautological=true`**；`instrumented=true`（四案）。
- 关键 RED 实测（recall）：
  - 丢 1 条渲染记录行 → `rendered shown 2 + declared remainder 9997 != claims 10000`
  - `claims=N-1` → `claims 9999 != expected 10000`
  - `rows=N-1` → `rows 9999 != expected 10000`
  - remainder 少报 → `rendered shown 3 + declared remainder 9996 != claims 10000`
- 自检：recall events_seen=ingested=rows=claims=10000；delete events=ingested=4、rows 2→1、blind=1；
  down capture_calls=0；scale events_seen=ingested=rows=matched=100000。

## 5. HSG 回归

| 项 | 值 |
|---|---|
| run_id | `20261116T101442Z_26020` |
| 计数 | PASS 1 / 其余 0；pytest **12 passed**（`12 passed in 2.85s`） |
| 证据根 | `wire/evidence/blk8_hsg_regression/` |
| 锁 | 同一 `heavy_case_lock --owner GL-B-WP04-BLK8` → PASS |

## 6. 与旧验收一致性 / BLK-8 判定

- **BLK-8 当前版本：PASS（WP-04 无回归）**。
- 与上次验收（bridge `C056AE61…` / 14:44）对比：判据集合、4 案 PASS、红先证非恒真、
  HSG 12 passed 全部一致；差异仅为 bridge 指纹/体积（299120→327036B）导致的行号位移
  （如 healthz `4459→4920`、`set_wired` `5901→6547`），探针按符号/行为断言，不受行号影响。
- 本次重跑未发现新缺陷。

## 7. 写面自证

本轮只写 `landing/GL_B/WP04/wire/**`：

- `blk8_provenance_before.json` / `blk8_provenance_after.json`
- `evidence/blk8_probe_run/**`、`evidence/blk8_hsg_regression/**`
- `artifacts_blk8/**`
- 本报告 `BLK8_RERUN_REPORT.md`

未写：产品三文件（hash/mtime 与 §1 完全一致）、`public/**`、`cui/**`、`.trae/**`、
`.anchors/**`、`.eureka/**`、`current-note.md`、根 `AGENTS.md`；探针与 `verify/**` 未改。

## 8. 已知限制

- 通道 B 仍 `BLOCKED(no_dev_live_boundary)`；1e6 未跑（明确排除）。
- 本次为通道 A 重跑，不产生 GN-004/人类 `[V]` PASS。
- 旧证据（`probe_wire_run*/`、`artifacts*/`）保留未覆盖。
