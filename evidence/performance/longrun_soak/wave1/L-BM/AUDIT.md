# soak Wave2a · L-BM 审计报告（桥/B7/AEP 无界结构）

- 叶：L-BM
- 日期：2026-12-05
- 资源门：开工 `AvailMB=7509`（≥6144）；
- 约束遵守：未启全栈、未重启共享核(23336)/桥(8770)/HSG(8779)/Cherry/外部 dev 栈；未写共享 DB；B7 评估未实例化运行期库。
- 授权：`approval_ref=human-20261205-longrun-soak`
- 写入面：仅 `test_reports/longrun_soak/wave1/L-BM/` 与 `.trae/documents/`（未向 modules/ 落测试文件）。

## 判定汇总

| # | 目标（原输入 file:line） | 实测判定 | 结论 | 修复 | RED→GREEN | 残差 |
|---|---|---|---|---|---|---|
| 1 | `u0_http_bridge.py:4522/4549` `_message_cache` TTL 只判不删 | **真无界**（写 600 会话驻留 600 键；过期键命中后仍驻留） | **PASS（已修）** | get 过期即删 + put 后 sweep（过期清理 + FIFO 上限 512） | RED: `驻留 600 > 512` / `过期键未删除`；GREEN: `≤512`、过期键删除 | 上限 512（可覆写 `_BP8_MESSAGE_CACHE_MAX`） |
| 2 | `b7_readmodel.py:794` `full_replay` 全账本入内存 | **非持续泄漏**：`list(iter_ledger_records)` 是单次调用 O(N) 瞬时峰值，不跨调用累积；且 `full_replay`/`F9bLedgerView.replay_fold` **仅测试/oracle 使用**（生产 `replay_fold` 走 DB fold，见 :756） | **PASS（有界/受控，非泄漏）** | 未硬改（设计级语义，AGENTS §4.11） | 静态证据 + 生产路径核对（见下） | O(N) 瞬时内存随账本线性增长；若账本极大，建议流式 fold / 按 ref 惰性分页 / 冷缓存阈值（需人类裁决） |
| 3a | `aep/controller.py:159/245` `_released_tokens` 无裁剪 | **真无界**（同会话 1100 次释放驻留 1100 token） | **PASS（已修）** | 每会话保留最近 `_RELEASED_TOKENS_MAX=256` | RED: `1100 > 256`；GREEN: `≤256` | 窗口 256 |
| 3b | `aep/controller.py:257` `_migrations` 无裁剪 | **真无界**（1100 次唯一迁移驻留 1100 条） | **PASS（已修）** | 保留最近 `_MIGRATIONS_MAX=1024`，`migrations_total` 仍单调 | RED: `1100 > 1024`；GREEN: `≤1024` 且 total 累计正确 | 超窗口极旧 handoff 重试不再幂等（窗口 1024 足够） |
| 3c | `aep/pool.py:386/1092/1072/1077/1082` `_scale_events` 无裁剪（**file 修正**：实际在 pool.py，非 controller.py） | **真无界**（写入 1000 条驻留 1001） | **PASS（已修）** | `_SCALE_EVENTS_MAX=512` 保留最近；`scale_events_total`/`directional_events_total` 改独立单调计数器，语义保持累计总数 | RED: `1001 > 512`；GREEN: `≤512` 且 total=base+1000 | 窗口 512（供观测的近期事件） |
| 4 | `模块10 ... blackbox/index.ts:434` `setInterval` 无 clear | **前提不成立**：模块10 src（ui/collector/shared）与 cherry `blackboxHost.ts` **完全无 setInterval/requestAnimationFrame**，由 `noPeriodicTimer.test.ts` 强制 | **PASS（已受控/不存在）** | 无需修 | 静态 grep + `noPeriodicTimer` vitest RC0 | 无；`blackbox/index.ts` 文件不存在（原输入路径疑为旧快照） |
| 5 | `模块12 ... forest.ts:324/332` `audit.push` 无界 | **真无界**（1500 次断言后 audit=1500；仅 clear() 释放） | **PASS（已修）** | 私有 `AUDIT_MAX=1000` + `recordAudit` 保留最近 | RED: vitest `expected 1500 ≤ 1000` 失败；GREEN: `≤1000` | 保留最近 1000 条（模块私有、不改 barrel 导出面） |

> 判定口径：`PASS(有界/已修)` / `FAIL(无界未修)` / `UNDECIDABLE(证据不足)`。上表所有“真无界”项均有实测 RED（反事实断言失败）与 GREEN（修复后通过）；#2/#4 为“非无界/前提不成立”的实证结论。

## 逐项证据

### #1 `_message_cache`（真无界 → 已修）
- 根因：`_bp8_message_cache_get`（原 :4567）`if not data or age_ms >= ttl_ms: ... return None`，**不删键**；`_bp8_message_cache_put`（原 :4578）只覆盖写，无上限。
- 修：
  - `u0_http_bridge.py:4527` `_BP8_MESSAGE_CACHE_MAX = 512`
  - `:4553` 新增 `_bp8_message_cache_sweep()`（过期删除 + 按 `cached_at_ms` FIFO 淘汰超上限）
  - `:4609` 过期/空值命中即 `pop`
  - `:4625` put 后调用 sweep
- RED：`RED.log` → `消息缓存键无界: 写入 600 个会话后驻留 600 个键`、`TTL 过期键未被删除`
- GREEN：`GREEN.log` → `≤512`、过期键删除，`0 failed`
- 回归：`test_u0_bridge_compat_reconcile.py`(39) / coalesce(11) / sse_pool / b7(42) / u0_http_bridge+errors+terminal+run_start 均通过（见 `pytest.log` / `pytest_bridge_extra.log`）。

### #2 `b7_readmodel.full_replay`（非泄漏 / 设计级）
- `full_replay`（:792）与 `F9bLedgerView.replay_fold`（:1204）均 `list(iter_ledger_records(...))`。
- 消费面：`rg 'F9bLedgerView'` → 仅 `test_b7_readmodel.py:1127`；`full_replay` → 仅 `test_b7_readmodel.py:403`。生产 `ReadModel.replay_fold`（:756）走 `ref_fold` DB 行，不读全账本。
- 结论：**不是进程生命周期内无界累积**（列表随调用建立、返回后释放），是测试/oracle/隔离视图的全量扫描；对超大账本存在 O(N) 瞬时内存与时延风险。
- 处置：按 AGENTS §4.11（设计级/高风险语义）**不硬改**；量化建议——流式 `fold_events(iter_ledger_records(...))`（去掉 `list` 物化）、或按 `checkpoint_ref` 索引/分页惰性重放、或冷热分层；需人类裁决后实施。

### #3 AEP controller/pool（真无界 → 已修）
- `controller.py`: `_RELEASED_TOKENS_MAX=256`(:26)、`_MIGRATIONS_MAX=1024`(:27)、`_remember_released_token`(:278)、`_remember_migration`(:286)；release/handoff 改用 helper。
- `pool.py`: `_SCALE_EVENTS_MAX=512`(:365)、计数器 `_scale_events_seen`/`_directional_events_seen`(:394/395)、`_record_scale` 裁剪(:1113 起)；`scale_events_total`/`directional_events_total` 改读计数器以保持“累计总数”语义。
- RED：`RED.log` → released 1100>256 / migrations 1100>1024 / scale_events 1001>512。
- GREEN：`GREEN.log` → 全部 `≤` 上限且计数器精确，`0 failed`。
- 回归：`aep/test_aep.py + test_autoscaler.py + test_capacity.py` → 37 passed（`pytest_aep.log`）。现有 `scale_events_total==len(scale_events())` 断言在小规模（<512）下仍成立。

### #4 模块10 setInterval（前提不成立）
- 全 `src` grep：**无** `setInterval`/`requestAnimationFrame`（仅注释与防回归测试提及）。
- `noPeriodicTimer.test.ts` 明扫模块10 src + cherry `blackboxHost.ts`，断言 hits 为空；`vitest_m10.log` RC0。
- 原输入 `blackbox/index.ts:434` 文件不存在（模块10 为 `src/index.ts`/`src/ui/*`/`src/collector/index.ts`）。

### #5 `forest.ts` audit（真无界 → 已修）
- `src/domain/forest.ts:90` 私有 `AUDIT_MAX=1000`；`:343` `recordAudit`（push 后 `splice(0, overflow)`）；`assertCanControl/assertCanObserve` 改调 `recordAudit`。
- RED：`RED_ts.log` → `AssertionError: expected 1500 to be less than or equal to 1000`。
- GREEN：`GREEN_ts.log` → 2 passed。
- 回归：`modules/模块12` `clusterTree`+`domainParity` → 86 passed（`vitest_m12.log` RC0）。**注意**：初版曾 `export const AUDIT_MAX`，触发 `domainParity`“barrel 相对 dist 额外值”断言失败（dist 未重建），已改为**模块私有**解决。

## 改动文件
- `modules/模块0_核适配层/u0_http_bridge.py`（`_message_cache` 有界）
- `modules/模块i_EurekaProkaryon/aep/controller.py`（`_released_tokens`/`_migrations` 有界）
- `modules/模块i_EurekaProkaryon/aep/pool.py`（`_scale_events` 有界 + 计数器）
- `modules/模块12_集群树可视化/src/domain/forest.ts`（`audit` 有界）
- `.trae/documents/20261205_模块0_消息缓存无界与B7全账本审计.md`
- `.trae/documents/20261205_模块i_AEP内存裁剪.md`
- `.trae/documents/20261205_模块12_审计日志有界.md`

## 与既有测试的已知差异（非本叶引入）
- `test_u0_bridge_terminal_routes.py::TestBridgeNativeRoutes::test_green_no_bridge_aggregation_or_aep` 失败：期望 `/api/session` 404，实际 200（`source: kernel:/session`）。**已用 `.orig` 基线复跑确认修前同样失败（pre-existing，与 `_message_cache` 改动无关）**。

## 生效条件（需重启；本叶未触碰共享栈）
- `u0_http_bridge.py`：桥进程需重启（`u0_bridge_standalone` / start_dev 的桥）后生效。
- `aep/controller.py` / `aep/pool.py`：EurekaProkaryon exec 进程需重启后生效。
- `forest.ts`：前端需重建（模块12 dist）+ Cherry 渲染层重载。
- 共享核 23336 / 桥 8770 / HSG 8779 / Cherry / 外部 dev 栈：**未触碰、未重启**。

## 回退开关
- `_BP8_MESSAGE_CACHE_MAX`（bridge）、`_RELEASED_TOKENS_MAX` / `_MIGRATIONS_MAX`（controller）、`_SCALE_EVENTS_MAX`（pool）、`AUDIT_MAX`（forest，模块私有）。
- 逐文件 `.orig` 备份见本目录；完整补丁 `applied.diff`。
