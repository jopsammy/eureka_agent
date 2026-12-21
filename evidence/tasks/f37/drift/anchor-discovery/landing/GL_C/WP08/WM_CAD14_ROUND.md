# GL-C · WP-08 整合轮（WM 双投影对账 + C-AD-14）

- 日期：2026-11-15
- 依据：人类裁决「用 WP-06 完成 C-AD-14/WM 双投影对账；G-7/F-2/rename/>4KB/crc32c 已做；WP08-FS 先取 GL-A 令牌」
- 变更档：`.trae/documents/20261115_模块14_WP08_CAD14_WM.md`
- 契约增量：`GL_C_WP08_INTEGRATION_ADDENDUM.md`
- 上游 WP-06：`landing/GL_A/WP06/**`（1e5 1.53–1.65s、resume 3/3·9/9；`ShardManifest.input_watermark={q_event,q_write}`）

## 1. WM 双投影水位对账（已落地）

- 落点：`cui/compat.py::TrackARuntime.reconcile_manifests(manifests, *, cui_seq=None, cui_root=None)`（纯函数，不跨模块 import，不写盘）。
- CUI 侧：`status()` 的 `last_seq/last_root/watermarks{q_event,q_write}`；索引侧：WP-06 `manifest()` 每片 `generation/rows/status/root_hash/input_watermark`。
- 规则：水位非负且 ≤ CUI 水位；generation 单调；`complete` 有 `root_hash`；`failed` 有 `error_code`；`pending` rows=0；片 id 唯一。
- **边界（显式）**：CUI `last_root`（checkpoint 记录根）≠ 索引 `root_hash`（片 DB 字节根）——**不判等**；只对账水位/完整性，`projection_note` 明示。

## 2. WM 证据（通道 A + 独立核验）

| 项 | 通道 A（Leaf-3） | 独立核验（Leaf-4） |
|---|---|---|
| GREEN | `consistent=True`；rows=10000、q_event_max=40、q_write_max=30、gen_max=1 | 同；10 片完整 |
| 红先证（4 类） | 水位越界 45>40、generation 回退(1<2)、complete 缺 root_hash、failed 缺 error_code → `consistent=False` + reason | 4/4 PASS；弱旧逻辑同输入 **4/4 误判 True**（非恒真） |
| 不判 root 相等 | `projection_note` 命中 | 改 CUI root / 换片 root 值仍 `consistent=True` ⇒ 边界成立 |

## 3. C-AD-14 四指标（**条件性**，非无条件绿）

> **〔历史 · superseded〕** 本节为 **2026-11-15 代理口径**下的条件性记录（O-6）；表中「四项全过 → PASS」仅为**有界代理**结论，**不再代表现状**。现行 C-AD-14 以 `C_AD_14_MEASURED_PRODUCT.md`（产品 `reconcile_walk`）+ 人类 2026-11-15 裁决 **`during = 产品 I/O`** 为准：ratio 0.93–1.07（preempt p95 0.62–0.69ms / slice 24.5–27.6ms / RSS 82–102MB）**PASS**；**CPU-spin 2.06–2.64 残差保留**，最终 `[V]` 须显式接受 I/O 口径。以下旧表保留为历史。

> 注入为**显式代理**（`u0_anchor_index.MemoryIndex.range_query`，非真实 `InjectionSegment`；`injection_proxy_label=PROXY`）。

| 代理粒度 | preempt p95 | idle p95 | ratio | slice | RSS | 四门 |
|---|---:|---:|---:|---:|---:|---|
| **GATE 有界段 ~100 行（保真）** | **0.0791 ms** | 0.126 ms | **0.628** | **44.3 µs** | **56.3 MB** | **四项全过 → PASS** |
| CROSSCHECK ~1000 行 | 1.9016 ms | 1.5168 ms | 1.254 | 28.9 µs | 56.4 MB | PASS |
| STRESS 满扫 1e4 行 | 24.69 ms | 8.79 ms | **2.811** | 29.5 µs | 60.2 MB | **ratio FAIL** |

- **结论**：**C-AD-14 = 条件性**——「保真有界段代理」四项同时成立（PASS）；「满扫代理」inject ratio **FAIL**（2.811）。**不得写成无条件绿**；须由主线程/人类显式确定注入代理口径后再定论。slice/RSS 稳定；inject ratio 对代理粒度与负载敏感（D-T4）。

## 4. 1e4 / F40 / 回归

- WP-06 `ShardedBaseline.build(1e4, input_watermark)` → `status=complete, rows=10000, generation=1`。
- F40：WM `PASS:1`（`run_id=20261115T163144Z_2056`）；C-AD-14 v3 `PASS:1`（`20261115T163353Z_5148`）；独立 wm PASS；`orphans=[]`。
- 回归：`tests/test_cui_storage_native.py` 32 OK；`test_wp2_journal_cas` 9 OK；`test_wp3_oid_cas` 10 OK。

## 5. 残差 / 令牌（本轮）

| ID | 项 | 状态 |
|---|---|---|
| **WP08-FS** | fs 退役（`cui/adapters/fs/**` + runtime fs 单分支） | **未做；需 GL-A 文件令牌**。本轮**未写 fs/runtime**，只回报请求。冲突面 = `runtime.py` fs 分支（GL-A）；取得令牌后单支处理。 |
| **WP08-CAD14** | 四指标 | **条件性**（有界代理 PASS / 满扫代理 ratio FAIL）；待代理口径裁决 |
| **WP08-G7-STALE** | G-7 达非 ready（degraded+213），`root_pointer.stale` 字段 null | 保留；需 runtime 接线（GL-A 令牌） |
| **WP08-CAD16** | healthz O(1) PASS；8 态 PARTIAL（仅 4 态有 producer） | 保留 |
| R4 | 跨片 2PC 非原子 | 保留（WP-08/后续） |
| 路径 | 本轮叶工作目录解析把产物写到根 `landing/`（非白名单）；GL-C 已**整体迁回** `test_reports/.../landing/GL_C/**` 并删除根 `landing/` | 已纠正 |

## 6. 叶 task_id（逐字）

| 叶 | subagent_type | actual_agent_id（逐字） | 状态 |
|---|---|---|---|
| Leaf-3 WM/C-AD-14 | general | `ses_e2001831fffeEuhmzc2oORehuP` | 已完成（WM 4 红先证；C-AD-14 代理） |
| Leaf-4 独立核验（全局） | general | `ses_e1ff96f24ffen28MmsVRym2s4l` | 已完成（WM PASS；C-AD-14 条件性） |
