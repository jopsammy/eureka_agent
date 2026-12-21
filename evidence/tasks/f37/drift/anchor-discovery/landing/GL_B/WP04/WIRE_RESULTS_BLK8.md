# WP-04 桥接线 · BLK-8 重跑结果（当前版本）

- 日期：2026-11-16
- 触发：LAND-VERIFY **BLK-8** —— bridge 指纹 `15C12BD5`（17:43:24，327036B）≠ WP-04 验收 `C056AE61`（14:44，299120B）
- 结论：**BLK-8 = PASS（当前版本无回归）**
- 约束：1e4/1e5；**未跑 1e6**；未跑 dev/live；未重启核/桥；未 pip；未弹窗；F40 + 重活锁

---

## 1. 当前指纹（重跑前后一致）

| 文件 | sha256 | mtime | size |
|---|---|---|---|
| `u0_http_bridge.py` | `15C12BD50F4006F31DF871A247254CAA016DEF372480F34BB52D724920AE1922` | 2026-11-16T17:43:24 | 327036 |
| `u0_hsg_signal.py` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` | 2026-11-16T14:33:34 | 40551 |
| `u0_anchor_d2.py` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` | 2026-11-16T14:34:27 | 43208 |

- 三文件 `py_compile` OK；WP-04 静态符号在位（`_get_anchor_d2:573`、`_consume_governance_event:596`、`d2.observe_kernel_event:614`、`payload["anchorD2"]:4920`、`set_wired(True):6547`）。
- 实现叶/独立叶均在开工前/收工后取指纹：**运行期未被外部改动**。

---

## 2. 四案结果（F40 + 重活锁）

| 轮次 | run_id | 计数 | wall（recall/delete/over/down/whole） | 证据根 |
|---|---|---|---|---|
| 实现叶 | `20261116T101350Z_31400` | PASS 4 / 其余 0 | 11.043 / 1.070 / 1.056 / 31.965 / 45.190s | `wire/evidence/blk8_probe_run/` |
| 独立叶 | `20261116T101658Z_26516` | PASS 4 / 其余 0 | 10.504 / 1.065 / 1.073 / 34.641 / 47.342s | `wire/verify/evidence/blk8_probe_run_leaf2/` |
| 独立复算 | `20261116T101826Z_29840` | PASS | elapsed 40.168s | `wire/verify/evidence/blk8_recompute_run/` |
| 红先证抽检 | `20261116T101931Z_32300` | PASS | — | `wire/verify/evidence/blk8_r1_run/` |
| HSG 回归（实现） | `20261116T101442Z_26020` | 12 passed | 2.85s | `wire/evidence/blk8_hsg_regression/` |
| HSG 回归（独立） | `20261116T101947Z_35480` | 12 passed | 2.60s | `wire/verify/evidence/blk8_hsg_run/` |

- `orphans=[]`；每案九件套；旧证据/旧 artifacts 未覆盖（新 `blk8_*` 目录）。
- 资源：独立复算 max RSS 179.8MB / min avail 7104.4MB（均在阈值内）。

---

## 3. 判据实测（两主体一致）

| 判据 | 实测 |
|---|---|
| recall 1e4 | **1.0**（10000/10000）；`claims=rows=N`；`rendered_shown=3 + declared_remainder=9997 = claims` |
| recall 1e5 | **1.0**（100000/100000）；feed 8.908s |
| delete | `{gone,keep} → {keep}`；gone 不在候选行/注入段；keep 保留 |
| >4KB | `blind=1`（`os.md`）、`degraded=true`、**不入候选行** |
| 桥 down | `reason=d2_unavailable` + `degraded=true` + `segment=""` + `capture_calls=0` |
| 消融 A–D | 去 D2 → recall 0.0/`d2_unavailable`；disabled → fail-closed；delete 无 before → `D2-E-BEFORE`；>4KB ≠ no_header |

---

## 4. 红先证 / 器械自检

- 四案内建红先证全部 `red_ok/green_ok/non_tautological=true`（recall 7 含 4 条非恒真见证 / delete 5 / down 4 / scale 3）。
- 独立叶自复现 RED（均如实 `AssertionError`）：丢行 `rendered shown 2 + declared remainder 297 != claims 300`；claims-1；rows-1；remainder-1。
- 自检：recall `events_seen=ingested=rows=claims=10000`；scale `100000`；delete `rows 2→1`、`blind=1`；down `capture_calls=0`；四案 `instrumented=true`。

---

## 5. 与旧验收（`C056AE61`）差异

- **行为一致，无回归**：recall/delete/>4KB/down/消融数值逐项相同。
- **仅行号位移**：WP-04 消费区行号与 C056 一致（`557/573/596/619/625`，569–643 正文逐字一致）；healthz `anchorD2` 4457→4915-4931、`set_wired(True)` 5901→6547（仍在 `run_bridge`，`__main__:6763` 真调）。
- 新增 ~463 行落在 643 与 healthz 之间（**WP-04 区之外**）。

---

## 6. BLK-8 判定

**PASS** —— 当前版本 `15C12BD5` 通过 WP-04 全部验收；BLK-8 指纹差异不构成回归。未跑 1e6；通道 B 仍 `BLOCKED(no_dev_live_boundary)`。

---

## 7. GN-004 二次漂移重跑（`15EA17B3`，2026-11-16 晚）

- 触发：LAND-GN004 —— bridge 又变为 `15EA17B3`（18:58:14，345769B）；中间瞬态 `68ED78E2`（18:53）；此前证据只到 `15C12BD5`。
- 指纹：bridge `15EA17B38C9E8361CAF149BC281A22B72E3470F520A96CA5257FD3ED4F16D0CC`；hsg/d2 未变。
- **WP-04 语义区**（`def _get_anchor_d2` → `def _dispatch_governance_event` 前，原文切片）：**1872 chars，sha256 `ab7ab0b6…3bf07e0`**；开工=收工，**未变**（说明文件增长发生在 WP-04 区之外）。
- 重跑（F40 + 重活锁，1e4/1e5，未跑 1e6）：
  - 实现叶 `20261116T112657Z_28476`（**PASS 4**，whole 32.877s）+ HSG `20261116T112735Z_29016`（12 passed）。
  - 独立叶 `20261116T112912Z_30312`（**PASS 4**，whole 30.830s）+ 复算 `20261116T113000Z_12072` + 红先证抽检 `20261116T113040Z_31132` + HSG `20261116T113051Z_34876`（12 passed）。
- 判据：recall **1e4=1.0 / 1e5=1.0**；delete `{gone,keep}→{keep}`；>4KB `blind=1` 不入行；桥 down `d2_unavailable`+`degraded`+空段+`capture_calls=0`；消融 A–D 全 ok。
- 跨版本：C056AE61 / 15C12BD5 / 15EA17B3 **判据逐项一致**；仅行号位移（`anchorD2 4457→4920→5261`、`set_wired 5901→6547→6937`）。
- **判定：BLK-8（15EA17B3）= PASS**。中间 `68ED78E2` 未单独跑（已被当前取代）。
- 注意：bridge 处于**持续并发修改**状态；本结论**钉在指纹 `15EA17B3` + WP-04 区 hash `ab7ab0b6…`**，文件再变则需重跑。
