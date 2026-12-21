# WP-04 · GN-004 漂移重跑报告（当前 bridge `15EA17B3`）

- 日期：2026-11-16
- 角色：Leaf-1（同一 task_id 续接，GL-B）
- 触发：LAND-GN004 报 **BLK-8 新漂移**——bridge 现为 `15EA17B3`（18:58:14，345769B），
  WP-04 证据仅覆盖 `15C12BD5`（17:43）
- 结论：**当前版本 4/4 PASS + HSG 12 passed；与 `15C12BD5` 行为一致，无回归**
- 未改产品三文件、未改探针；仅新增 `wire/gn004_*` 证据与报告

## 1. 指纹与 WP-04 区 hash（开工 / 收工一致）

来源：`wire/gn004_provenance_before.json` / `wire/gn004_provenance_after.json`。

| 文件 | sha256 | mtime | size |
|---|---|---|---|
| `u0_http_bridge.py` | `15EA17B38C9E8361CAF149BC281A22B72E3470F520A96CA5257FD3ED4F16D0CC` | 2026-11-16T18:58:14 | 345769 |
| `u0_hsg_signal.py` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` | 2026-11-16T14:33:34 | 40551 |
| `u0_anchor_d2.py` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` | 2026-11-16T14:34:27 | 43208 |

**WP-04 语义区复算**（`def _get_anchor_d2` → `def _dispatch_governance_event`，不含后一个 marker）：
chars = **1872**，sha256 = **`ab7ab0b6fb7ff5e8858d23710c6a36a2e2a7c03f576cd74a59421853a3bf07e0`**
（与 GL-B 预检值逐字一致；before == after）。
说明：结尾 whitespace 计入；`rstrip/strip` 版本为 `a26e1647…`，本报告采用与 GL-B 相同的原文切片口径。

- 期间无外部改动（三文件 before == after；region before == after）。
- `py_compile` 三文件 OK；符号在位：`_get_anchor_d2:573`、`_consume_governance_event:596`、
  `d2.observe_kernel_event:614`、`payload["anchorD2"]:5261`、`set_wired(True):6937`。

## 2. 4 案结果（F40 + 重活锁）

| 项 | 值 |
|---|---|
| run_id | `20261116T112657Z_28476` |
| 计数 | PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0 |
| 证据根 | `wire/evidence/gn004_probe_run/` |
| artifacts | `wire/artifacts_gn004/`（`blk8_*` / `artifacts_blk8` 未覆盖） |
| 锁 | `heavy_case_lock run --owner GL-B-WP04-GN004 --timeout 300` → PASS（avail 9673.5MB） |
| 审批 | `--approved-overrun --approval-ref GL-B-WP04-GN004` |

| case | status | adapter wall | probe 内部 | RSS max |
|---|---|---|---|---|
| recall (1e4) | PASS | 8.885s | 7.775s | 75.2MB |
| delete_oversize | PASS | 1.058s | 0.042s | 53.4MB |
| bridge_down | PASS | 1.063s | 0.037s | 53.3MB |
| scale_1e5 | PASS | 21.822s | 21.117s（feed 6.469s） | 212.9MB |

`wall_actual_total=32.877s` < 300s；每案九件套；`orphans=[]`；avail 最低 9624.4MB（门 6144）。

## 3. 四项实测

| 项 | 实测 |
|---|---|
| recall 1e4 | **1.0**（10000/10000）；claims=rows=N；rendered_shown=3 / declared_remainder=9997；witness `error=""` |
| recall 1e5 | **1.0**（100000/100000）；feed 6.469s；case 21.117s < 120s |
| delete | `{gone,keep}→{keep}`：`gone_candidate_removed=true`、`keep_remains=true`、`gone_injection_removed=true` |
| >4KB | `blind=1`、`blind_explicit=true`、`ctx_degraded=true`，`os_not_candidate=true` |
| 桥 down | `d2_unavailable` + `degraded=true` + `segment=""` + `capture_calls=0`；disabled 同口径 |

## 4. 红先证 / 器械自检

- `artifacts_gn004/<case>/result.json:red_first`：
  recall 7（含 4 条非恒真 `no_silent_drop` 见证）/ delete_oversize 5 / bridge_down 4 / scale 3，
  **全部 `red_ok=true`、`green_ok=true`、`non_tautological=true`**；四案 `instrumented=true`。
- 关键 RED（recall）：
  - 丢 1 行 → `rendered shown 2 + declared remainder 9997 != claims 10000`
  - `claims=N-1` → `claims 9999 != expected 10000`
  - `rows=N-1` → `rows 9999 != expected 10000`
  - remainder 少报 → `rendered shown 3 + declared remainder 9996 != claims 10000`
- 自检：recall events_seen=ingested=rows=claims=10000；delete events=ingested=4、rows 2→1、blind=1；
  down capture_calls=0；scale events_seen=ingested=rows=matched=100000。

## 5. HSG 回归

| 项 | 值 |
|---|---|
| run_id | `20261116T112735Z_29016` |
| 计数 | PASS 1 / 其余 0；pytest **12 passed in 1.97s** |
| 证据根 | `wire/evidence/gn004_hsg_regression/` |
| 锁 | 同一 `heavy_case_lock --owner GL-B-WP04-GN004` → PASS |

## 6. 与 `15C12BD5` 的行为差异

| 维度 | `15C12BD5`（17:43） | `15EA17B3`（18:58） | 差异 |
|---|---|---|---|
| 4 案 | PASS 4/4 | PASS 4/4 | 无 |
| recall 1e4 / 1e5 | 1.0 / 1.0 | 1.0 / 1.0 | 无 |
| delete / >4KB / down | 全 PASS | 全 PASS | 无 |
| 红先证 | 全 `non_tautological=true` | 全 `non_tautological=true` | 无 |
| HSG | 12 passed | 12 passed | 无 |
| 墙值 | recall 11.043 / scale 31.965（adapter） | recall 8.885 / scale 21.822 | 仅性能波动 |

> 行号位移（`payload["anchorD2"] 4920→5261`、`set_wired 5901→6937` 等）来自 bridge 体积变化
> （327036→345769B）；探针按行为/符号断言，不受影响。未记录 `15C12BD5` 的 WP-04 区 hash，
> 故跨版本仅以**行为等价**断言，不声称区字节完全一致；当前区 hash 已复算并与 GL-B 一致。

## 7. 当前版本判定

**PASS。** WP-04 验收在 `15EA17B3` 上 4/4 + HSG 12 passed，判据与红先证全部成立，未发现新缺陷。
中间版本 `68ED78E2`（18:53）未单独运行（已被当前版本取代）；如需该版本证据请另行指派。

## 8. 写面自证

本轮只写 `landing/GL_B/WP04/wire/**`：

- `gn004_provenance_before.json` / `gn004_provenance_after.json`
- `evidence/gn004_probe_run/**`、`evidence/gn004_hsg_regression/**`
- `artifacts_gn004/**`
- 本报告 `GN004_RERUN_REPORT.md`

未写：产品三文件（指纹与 §1 一致）、`public/**`、`cui/**`、`.trae/**`、`.anchors/**`、
`.eureka/**`、`current-note.md`、根 `AGENTS.md`；探针与 `verify/**` 未改；旧证据未覆盖。

## 9. 已知限制

- 通道 B 仍 `BLOCKED(no_dev_live_boundary)`；1e6 未跑（明确排除）。
- 本次为通道 A 重跑，不产生 GN-004 / 人类 `[V]` PASS。
