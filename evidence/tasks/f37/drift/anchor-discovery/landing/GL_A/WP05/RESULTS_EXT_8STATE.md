# GL-A · WP-05 扩展结果：8 态 / 40 合法 / 16 非法（2026-11-15）

- 性质：扩展实现 + 探针 + 独立核验证据摘要；**不宣称 WP-05 闭合**（闭合归 GN-004 + 人类）。
- 人类裁决：WP-05 补 8 态/40 迁移（C-AD-8/9/12）；1e4；不跑 1e6。
- 契约：`GROUP_CONTRACT_EXT_8STATE.md`；变更档：`.trae/documents/20261115_模块14_WP05_八态迁移扩展.md`。
- 产品：`cui/core/freshness.py`（sha256 `8d4419117dad1fb8d3f95883fbf98e5e9887585f7e1f490a8c3f372c7e39d61e`，size 49363，mtime_ns `1794759612422210000`）；`runtime.py` 未改（既有 `freshness_signal` 单点转发）。

## 1. 判据

| 判据 | 结果 | 证据 |
|---|---|---|
| C-AD-9 8 态 / 56 对 / 40 合法 / 16 非法 | **PASS**（独立 40/40 落地、16/16 blocked、状态不变；表外 5/5 blocked；同态 8/8 no-op） | `impl/wp05/verify/independent.json`、`verify/table.json` |
| C-AD-8 Homura 停摆 | **PASS**（DEGRADED、非 FRESH、`homura_down=true`、coverage candidates=3>0；resume→FRESH） | `verify/cad8.json` |
| C-AD-12 D1–D8 状态层 | **PASS 8/8**（D1 root mismatch→QUARANTINED；D2 torn_tail→DEGRADED；D3 CAS missing→QUARANTINED；D4 no checkpoint→UNKNOWN；D5 index corrupt→QUARANTINED；D6 partial→DEGRADED；D7 overflow→STALE；D8 crash/torn→DEGRADED；恢复路径见 artifact） | `verify/cad12.json` |
| 1e4 捕获 | **PASS** 10000/10000，ratio 1.0，add=10000 | `impl/wp05/artifacts/capture_1e4.json` |
| f38 | **PASS** 103 passed + 37 subtests | `verify/f38.json` / F40 f38 |
| 红先证/器械自检 | **PASS** 13/13 red+green，non-tautological；自检全 true | `verify/independent.json` |
| 代码指纹 | before==after，证据期间 `freshness.py` 未变 | `artifacts/code_fingerprint.json` |
| 独立核验 | **PASS 2 / FAIL 0 / UNDECIDABLE 0** | `verify/VERIFY_EXT_WP05_8STATE.md` |

## 2. 关键语义

- `transition()` 是唯一状态写入口；`classify()` 只算候选；非法/表外 blocked + 审计，不写状态。
- `STALE→FRESH`、`STALE→DEGRADED`、`QUARANTINED→FRESH/DEGRADED/STALE/UNKNOWN` 均 blocked；恢复走 `REBUILDING`（或表中允许路径）。
- `DEGRADED→FRESH` 有证据门（persistent + shards complete + reconcile covered + lag 0 + 非 watcher/只读/盲区）；自动 `_recompute` 携带 `fields`；无 evidence 的表驱动仍按白名单（C-AD-9）。
- 旧四值 API/常量保留；旧 L4 证据中 `STALE→FRESH` 直接恢复的路径由本次扩展改为显式 `REBUILDING`，旧证据不作为新判据。

## 3. 证据/台账

- Leaf-1 `ses_e20072a9bffeC2Tm7y52r3tg6J`；Leaf-2 `ses_e1ffc57eaffe4YI5ZUiXnaZazT`；Leaf-3 `ses_e1ff5530effejAAq711zyzws1o`。
- 探针：`impl/wp05/probe_wp05_8state.py`；`transition_56.json` / `cad8.json` / `cad12.json` / `capture_1e4.json` / `contracts.json` / `redfirst.json` / `selfcheck.json` / `code_fingerprint.json`。
- F40：`impl/wp05/evidence/run_all_20261116_002815/**`、`run_f38_20261116_002745/**`；独立：`impl/wp05/verify/runs/core_20261116/**`、`f38_20261116/**`。
- 台账：`ledger.json` 已回填三叶 task_id、F40 run、code fingerprint；`RESULTS.md` 的 `status()`/`_health_view()` 行号标签互换已加更正（代码未变）。

## 4. 残差

- D1–D8 的真实隔离/重建/恢复实现归 WP-08；本层为状态层闭环。
- I-10 `authorized_by` 未在 `transition()` 强制（P2，供 GN-004/人类裁决）；`signal("drain")` 仍兼容 close，新语义用 `draining`。
- 1e6/dev/live 未跑；旧 L4 四值证据保留但语义已由扩展 supersede。
- WP-05 整体未闭合：待 GN-004 + 人类 `[V]`。
