# Leaf-1 · WP-04 桥接线报告（f37 / GL-B）

- 日期：2026-11-16
- 角色：叶（Leaf-1，实现 + 通道 A 探针）
- 状态：**实现 + 通道 A 全绿；待 Leaf-2 独立核验 + GL-B 收口**
- 不构成整体闭合，不产生 GN-004 / 人类 `[V]` PASS。

## 1. 接线机制（file:line）

| 面 | 位置 | 内容 |
|---|---|---|
| D2 事件识别 | `u0_anchor_d2.py:1039` | `change_from_kernel_event`：显式 ChangeRecord / `session.next.tool.success` / `message.part.updated`(tool completed) / `file.*` |
| D2 工具映射 | `u0_anchor_d2.py:991` | `_change_from_tool`：write→add\|modify、edit/multiedit/patch/apply_patch→modify、delete/unlink/remove→delete、rename/move→rename |
| D2 消费 | `u0_anchor_d2.py:1141` | `observe_kernel_event`：`apply_change(..., event_bytes=..., before_hash_resolver=索引查询)`，events_seen/ingested/failed，非法即抛 |
| D2 wiring | `u0_anchor_d2.py:937/948/959` | `set_wired` / `wire_status` / `reset_wire`；`EUREKA_ANCHOR_D2=0` → disabled |
| 磁盘兜底 | `u0_anchor_d2.py:659` | `_disk_path`：`root is None` → `_PROJECT_ROOT`（仅 bytes 缺失时，DEGRADED） |
| 行→记录 | `u0_hsg_signal.py:644` | `records_from_candidate_rows`（与 `header_records` 同形） |
| 同预算拼接 | `u0_hsg_signal.py:598/683` | `_splice_records` / `build_header_segment_from_records` |
| 来源优先级 | `u0_hsg_signal.py:708` | `header_context(..., rows_provider=None)` 四档 + `source/degraded/blind_count` |
| 桥消费单元 | `u0_http_bridge.py:596` | `_consume_governance_event`：feed + HSG + D2 各自 try/except |
| 桥循环 | `u0_http_bridge.py:619` | `_governance_consumer_loop` 调 `_consume_governance_event` |
| 惰性导入 | `u0_http_bridge.py:573` | `_get_anchor_d2`（失败 → None，不阻断） |
| 启动 wiring | `u0_http_bridge.py:5901` | `set_wired(True)`（disabled 尊重 env） |
| healthz | `u0_http_bridge.py:4459` | add-only `anchorD2`（异常不 5xx） |

## 2. W-1..W-5 实测

| # | 判据 | 实测 |
|---|---|---|
| W-1 | 1e4 recall 1.0；`claims==N ∧ rows==N ∧ 渲染段 shown+显式 remainder==claims`（R1 非恒真见证） | recall 1.0（10000/10000）；claims 10000 / rendered_shown 3 / declared_remainder 9997；`prepare_prompt` 注入声明头 + 剩余计数；6.64s |
| W-2 | delete 消失 | `gone.md` 从候选行与注入段消失，`keep.md` 保留（delete before 取索引 body_hash） |
| W-3 | >4KB 显式 | `blind_spots()=1`（os.md）；`blind_count=1` / `degraded=true`；os.md 不入候选行 |
| W-4 | 桥 down fail-closed | `d2_unavailable` + `degraded=true` + 空段；`capture_declared_docs` 调用 0；disabled 同口径 |
| W-5 | 1e4/1e5 | 1e4 6.64s；1e5 18.64s（feed 5.65s），RSS 峰值 214.0MB，recall 1.0 |

## 3. F40 证据

| 运行 | run_id | 计数 | 证据根 |
|---|---|---|---|
| 探针 4 案（R1 前） | `20261116T064124Z_24920` | PASS 4 / 其余 0 | `wire/evidence/probe_wire_run/` |
| HSG 回归（R1 前） | `20261116T063916Z_26272` | PASS 1 / 其余 0 | `wire/evidence/hsg_regression_run/` |
| **探针 4 案（R1 后，当前权威）** | `20261116T070159Z_28352` | PASS 4 / 其余 0 | `wire/evidence/probe_wire_run_r1fix/` |
| **HSG 回归（R1 后，当前权威）** | `20261116T070254Z_25944` | PASS 1 / 其余 0；pytest **12 passed** | `wire/evidence/hsg_regression_run_r1fix/` |

- R1 后 adapter 墙值：recall 7.240s / delete_oversize 1.047s / bridge_down 1.060s / scale_1e5 19.674s；
  whole 29.069s < 300s。R1 修复细节见 `wire/R1_FIX_REPORT.md`。
- R1 前 adapter 墙值：recall 7.249s / delete_oversize 1.046s / bridge_down 0.525s / scale_1e5 21.700s；
  whole 30.561s < 300s；case 120s / whole 300s / step·stall 30s；
  `--approved-overrun --approval-ref GL-B-WP04`。
- 重活锁：`heavy_case_lock.py run --owner GL-B-WP04 --timeout 300` → PASS
  （avail 11198.1MB / D: 44GB+ / CPU ≤70%）。
- HSG 回归：`pytest test_u0_hsg_signal.py` → **12 passed**。

## 4. 红先证与器械自检

- 红先证（R1 后）：recall 7（含 4 条非恒真 `no_silent_drop` 见证）/ delete_oversize 5 /
  bridge_down 4 / scale 3，全部 `red_ok=true`、`green_ok=true`、`non_tautological=true`
  （明细 `wire/artifacts_r1fix/<case>/result.json:red_first`；R1 前明细保留在 `wire/artifacts/`）。
- 器械自检（全部成立）：recall events_seen=ingested=rows=claims=10000、
  rendered_shown=3>0、declared_remainder=9997>0、witness error=""；
  delete/oversize events_seen=ingested=4、rows 2→1、blind=1；
  bridge-down capture_calls=0；scale events_seen=ingested=rows=matched=100000。

## 5. 变更档 / 组包路径

- 变更档：`landing/GL_B/WP04/20261116_模块0_WP04_桥接线.md`（status=已完成，未置已关闭）。
- 探针：`landing/GL_B/WP04/wire/probe_wp04_wire.py`
- 回归：`landing/GL_B/WP04/wire/run_hsg_regression.py`
- 证据：`landing/GL_B/WP04/wire/evidence/**`、`wire/artifacts/**`、`wire/artifacts_r1fix/**`
- R1 修复报告：`landing/GL_B/WP04/wire/R1_FIX_REPORT.md`
- **未写 `.trae/**`**（硬边界）；`.trae/documents/` 正式镜像由主线程并。

## 6. 写面自证

实际写：

| 文件 | sha256 | mtime |
|---|---|---|
| `modules/模块0_核适配层/u0_anchor_d2.py` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` | 2026-11-16T14:34:27+08:00 |
| `modules/模块0_核适配层/u0_hsg_signal.py` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` | 2026-11-16T14:33:34+08:00 |
| `modules/模块0_核适配层/u0_http_bridge.py` | `C056AE6177979A4BC5C6984256D1D565B80629B1896361E1DB615655AC47222F` | 2026-11-16T14:44:24+08:00 |
| `landing/GL_B/WP04/wire/**` + 变更档 | — | 2026-11-16 |

> **bridge 外部并发改动（非本叶）**：`u0_http_bridge.py` 在本波次实现之后于
> `2026-11-16 14:44:24` 被外部并发改动（本叶上一轮记录为
> `AB45C9CC…B867D749` @ 14:33:49；现为 `C056AE61…47222F` @ 14:44:24）。
> 本叶**未覆盖**该文件；已复核当前版本接线完整（`_get_anchor_d2` /
> `_consume_governance_event` / `anchorD2` / `set_wired(True)` 均在位）、
> `py_compile` 通过，且独立核验叶复跑 **PASS**。

未写：`public/**`、`cui/**`、`.trae/**`、`current-note.md`、根 `AGENTS.md`、
`.anchors/**`、`.eureka/**`、其余 `modules/**`；四锚未改。

> 观察项：`.opencode/rules/*` 与 `.eureka/rules/*` 在 14:33–14:37 出现双侧同步 mtime
> 变化，与本叶写入动作无对应关系，归因外部镜像进程；本叶未写入任何 rules 文件。

## 7. 残差 / 已知限制

- 通道 B：`BLOCKED(no_dev_live_boundary)`（不跑 dev/live，不写 PASS）。
- 注入侧 `header_context` 每次仍经 `candidate_rows()`（O(N) schema 校验，1e4≈1.3s；
  不扫盘但非 O(k)）；分片索引 + O(k) 注入段归 WP-03（GAP-A2）。
- >4KB 无逐条 visibility 字段（F8-G1，回 WP-01 s0601）。
- `feed_kernel_event` 在探针中打桩（U1 账本 I/O 不在本写面）；桩计数证明 wiring 真调用。
- 1e6 未跑（明确排除）；1e5 为本波上限。
- 闭合仍需 Leaf-2 独立核验、GL-B 收口、GN-004/人类 `[V]`。
