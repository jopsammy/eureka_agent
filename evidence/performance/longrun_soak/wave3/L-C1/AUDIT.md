# L-C1 治理/事件/镜像长跑覆盖审计（Wave 3）

> 角色：Wave 3 叶 L-C1。日期：2026-12-05。授权 `approval_ref=human-20261205-longrun-soak`。
> 资源：只读审计 + 小规模隔离单测/合成数据；未启全栈、未起核、未触碰共享栈/共享 DB。

## 0. 结论速览

| 覆盖项 | 判定 | 一句话 |
|---|---|---|
| U1 治理事件日志增长/轮转 | **PASS（含残差）** | `events.jsonl` append-only 物理无界（设计）；manifest 逻辑分段 + 侧车 5 代轮转**有界且有效**；replay 全量重扫 O(n) |
| U1 多进程同写竞争 | **FAIL（不支持拓扑残差）** | 同账本 6 进程并发 append 丢 74~147/900 行（win32 非原子追加）；**支持拓扑=每实例独立账本单写者** |
| U1 manifest 侧车并发（同进程多线程）| **已修复 RED→GREEN** | 固定 `.tmp` + 无串行化 → 并发损坏；加 `RLock` + 唯一临时名后 errors=0 / manifest 有效 |
| U2 状态投影有界性 | **PASS** | `_checkpoints` 按 `checkpoint_ref` 键控（10000 同 ref → size 1，不同 ref → size=#refs），无 per-event 增长 |
| U3 submission 账本增长 | **FAIL** | `_projection` 进程内全量保留（无终态淘汰）；真实账本 1023 提交长期驻留 |
| U3 awaiting_human 堆积 | **FAIL** | 无超时/清理；`recover_unconfirmed` 明确不动 awaiting_human（设计），未决请示无限累积 |
| U3 append 复杂度 | **FAIL（性能）** | `_durable_tail` 每次 append 全量扫账本；8x 账本 → append 延迟 7.42x（2k→16k 行） |
| U5p / 子会话状态长跑 | **FAIL** | `SubagentStateRegistry._records` 无淘汰（2000 终态全留，0 淘汰）；`reconcile_stale`/`forget_session` **生产从未调用** |
| session mirror / delegation backfill / CTree | **PASS（有界）** | TTL 300s、去重集 cap 10k、对账 memo 按 ref 单行（ON CONFLICT）、CTree LRU=8 / audit=1000、补发幂等 |

> 本叶**不宣称全局闭合**。所有 FAIL 中，U1 多进程 / U3 保留策略 / U5p 淘汰策略属**设计级**（append-only 审计语义、保留期、淘汰默认态），按 AGENTS §4.11 只给方案不改产品语义；仅 U1 manifest 同进程并发属**低风险确定性缺陷**，已就地修复。

---

## 1. U1 治理事件日志（`modules/模块1_治理事件日志/`）

### 1.1 增长与轮转
- **读写点**：落点 `u1_governance_ledger.py:34`（`_DATA_FILE`，env `EUREKA_LEDGER_PATH` 覆盖）；append 实现 `:287 _append` / `:303 open(...,"a")`；读侧全量扫描 `:504 _collect_valid_records` / `:550`。
- **轮转**：账本本体**无物理轮转**（append-only 语义）；`u1_ledger_manifest.py:33 DEFAULT_SEGMENT_MAX_BYTES=4MiB`、`:381` 段封段、`:417 _atomic_write_manifest` 保留 5 代（当前 + `.1..4`）。
- **证据**（`audit_run1.json` / `audit_run2.json` / 真实 data）：
  - 真实账本 `events.jsonl` = 6,280,045 B / 12,208 行 / 1318 refs；侧车 `events.manifest.json{+.1..4}` 各 1365 B（**5 代封顶**）。
  - 合成 800 行：账本线性增长 214,240 B；manifest `segment_count=1`、`generation=811`、`manifest_valid=true`；侧车仅 5 文件、762 B（**有界**）。
  - replay 全量重扫实测：800→1600 行时单次 6.64ms→14.72ms（≈O(lines)）。
- **判定**：**PASS（含残差）** — 侧车有界且守恒有效；账本物理无界属 append-only 设计；replay/watermark 每次全扫为**长跑渐进成本**（残差）。

### 1.2 多进程同写竞争 —— FAIL（不支持拓扑）
- **读写点**：`u1_governance_ledger.py:_append`（`:287`）**无任何进程间锁**；读侧 `u1_ledger_manifest.py:_atomic_write_manifest` 原用固定 `tmp=path+".tmp"`。
- **证据**（`mp_confirm.log`，临时账本，6 进程 ×150）：
  - manifest ON：expected 900 → actual 826（**丢 74**）。
  - manifest OFF（隔离账本写入）：expected 900 → actual 753（**丢 147**）。
  - 说明：win32 `open('a')` 追加非跨进程原子（seek+write 竞争）。
- **部署边界**：`start_dev.py:3539 env['EUREKA_LEDGER_PATH']=base_dir/events.jsonl` —— **每实例独立账本 = 单写者**；同账本多进程并发不在支持拓扑内。
- **判定**：**FAIL（不支持拓扑残差）**。方案（设计级，不本次改）：在 `_append`+manifest 更新外加进程间文件锁（对齐 `submission_store.py:_interprocess_write_lock` 的 msvcrt/flock 模式），或维持「一实例一账本」为硬约束并在文档标注。改核心账本热路径属设计/性能权衡，呈上层裁决。

### 1.3 manifest 侧车并发（同进程多线程）——【已修复 RED→GREEN】
- **缺陷**：`u1_ledger_manifest.update_after_append` 的「读-改-写 + 5 代轮转」临界区无串行化，且原子写用**固定临时名** `path+".tmp"`；桥接同进程多线程（SSE loop / 治理消费线程 / reconcile executor 均可触发 U1 append）并发时互相覆盖/争用同一 `.tmp` → `ManifestError` 且 manifest 损坏。
- **RED**（`RED.log`，加载 `.orig` 原版，4 线程×60，barrier 起跑）：`errors_thrown=4`、`manifest_valid=False`（`ManifestCorruptError`）。
- **修复**（`modules/模块1_治理事件日志/u1_ledger_manifest.py`，`.orig` 已备份）：
  - 新增 `threading.RLock` `_UPDATE_LOCK`；`update_after_append` 改为持锁 wrapper + 原名体 `_update_after_append_impl`（签名/语义不变）。
  - `_atomic_write_manifest` 临时名唯一化：`<path>.<pid>.<tid>.<uuid>.tmp`。
- **GREEN**（`GREEN.log`）：同探针 `errors_thrown=0`、`manifest_valid=True`、侧车 5 文件封顶；`test_u1_manifest_concurrency.py` 通过。
- **判定**：**修复完成**（低风险、不改账本/格式/轮转代数）。跨进程残差不变（见 1.2）。

---

## 2. U2 状态投影引擎（`modules/模块2_状态投影引擎/`）

- **读写点**：视图 `u2_state_projection.py:219 self._checkpoints: Dict[str,CheckpointStatus]`；upsert `:239-262`（同 ref 后者覆盖）；`feed_event` `:179-186`；冷重建 `:503-535` / 全量枚举 `:468-500`。
- **证据**（`audit_run2.json`）：同 ref 10,000 事件 → `size=1`；+500 不同 ref → `size=501`；再 10,000 事件（同 500 ref 循环）→ `size=501`。即**按不同 checkpoint_ref 计数，非按事件计数**，无 per-event 累积；无 audit list。
- **残差**：`rebuild_projections_from_ledger` / `_iter_ledger_events` 启动期一次性把整本账读入内存（`List`，O(n) 峰值），属**启动期**成本，非稳态泄漏。
- **判定**：**PASS**。

---

## 3. U3 控制面闸门（`modules/模块3_控制面闸门/`）

- **读写点**：`submission_store.py:97 self._projection: Dict[str,Dict]`；加载 `:339 _load`；`find_by_session_id` `:272-281`（OI 遍历 + json 深拷贝）；`_durable_tail` `:540-584` 每次 `_append`（`:602`）调用；`recover_unconfirmed` `:307-317`；转移表 `:33-61`（注释 `:56` 明示 awaiting_human 不覆盖）。
- **增长**：合成 300 提交 → `projection_size=300`（无淘汰）；真实账本 4534 事件 / 1023 submissions 全部驻留内存（`_projection` 与账本一一对应）。
- **awaiting_human**：300 提交中 100 留 awaiting_human；`recover_unconfirmed()` 后 `removed=0`、`still_awaiting=100`；**无 TTL/超时/清理**。真实账本 ~165 条 awaiting_human（1023 accepted − 858 decided）。
- **append 复杂度**（`audit_run2.json`）：账本 2,040 行 → append 均值 10.9ms；16,040 行 → 80.7ms（**7.42x**）；`find_by_session_id` 16.6ms → 183.3ms（11x）。根因：`_durable_tail` 每次 append 全量扫盘解码。
- **判定**：
  - 内存结构有界性：**FAIL**（`_projection` 保留全部历史提交，无终态淘汰；`find_by_session_id` O(n)）。
  - awaiting_human 堆积：**FAIL**（无超时清理）。
  - append 复杂度：**FAIL（性能）**（O(账本大小)/写）。
- **方案（设计级）**：① 为 `_projection` 设「终态 N 条 / 保留期」LRU 淘汰（保留 `snapshot` 按需回读账本尾部）；② awaiting_human 增「超龄只读告警」（不自动拒绝——拒绝是治理裁决，须人类/系统决策）；③ `_durable_tail` 改增量尾读（按 `sequence` 缓存 last offset）替代全量扫。

---

## 4. U5p / subagent 治理域（`modules/模块5p_Subagent治理域/` + U0 状态机）

- **注意**：`模块5p_Subagent治理域/` 当前仅 `.gitkeep`（未落地实现）；子会话状态权威实际在 `模块0_核适配层/u0_subagent_state.py`。
- **读写点**：`u0_subagent_state.py:324 SubagentStateRegistry`，`_records: Dict[str,Dict]` `:327`；`apply` 写入 `:371`；`reconcile` `:452-460`（仅把陈旧非终态标 `unknown`，**不移除**）；`remove/forget_session` `:462/562`；生产单例 `_PRODUCTION_REGISTRY` `:510`，由 `feed_kernel_event` 经 `u0_governance_consumer.py:1502 / :3348` 持续喂入。
- **证据**（`audit_run1.json` u5p）：
  - 2000 个子会话 spawn→running→settling→succeeded（全终态）→ `records_after_2000_terminal=2000`；`reconcile()` 后 `swept=0`、`size=2000`（**终态不淘汰**）。
  - 陈旧非终态：`reconcile` 后 state 变 `unknown`，但记录仍在（`size` 不降）。
  - 静态：`forget_session` / `reconcile_stale` 在生产代码中**仅出现在 `__all__`（:62-63），无任何调用点**（`forget_session_callsites_in_prod` / `reconcile_stale_callsites_in_prod` 仅命中 `__all__` 两行）。
- **判定**：**FAIL** — ① 长跑内存无界（每个子会话一条记录，终态永不释放）；② 陈旧运行态无周期清扫（`reconcile_stale` 未接生产），「running」可能长期虚挂。
- **方案（设计级）**：在桥接既有周期看护（如 `u0_http_bridge._sidecar_kernel_reconciler`）接线 `reconcile_stale()`；在会话删除/终态后按保留期调用 `forget_session()`；或 `SubagentStateRegistry` 增「终态 LRU 上限 + 不淘汰非终态」的自有淘汰。淘汰默认投影态需裁决（当前 `get()` 未知 id 返回 `requested`，不可直接用于已淘汰终态）。

---

## 5. session mirror / delegation backfill / CTree

- **mirror 对账 memo**：`u0_核适配层/b7_readmodel.py:983 reconcile` —— 键 `(ref,last_seq,anchor_hash,policy_version)`，命中即返回不重算 `:1005-1013`；DB `ON CONFLICT(ref)` 单行 `:1024-1041` → **按 ref 有界，无无界重试**。
- **backfill**：`u0_governance_consumer.py:839 _backfill_ownership_publish` —— 幂等三端（同核 child id / 渲染层按 ref / ownership_republished 恰一次，docstring `:853-863`）；待补发登记 `_AWAIT_OWNERSHIP_BACKFILL` 带 **TTL=300s**（`:297-298`，清理 `:3565-3570`）。
- **去重集**：`_SEEN_EVENT_IDS` cap 10,000（`:269-270`），超限整体 `clear()`（`:3368-3369`）→ 内存有界（代价：清空后去重窗重置，属已知设计取舍）。
- **CTree 域模型**（`模块12_集群树可视化/src/domain/`）：`clusterTree.ts:269 MAX_STABLE_TREE_ROOTS=8`（LRU 淘汰 `:290-292`）、`:668 MAX_STABLE_LAYOUTS=8`（`:723-725`）；`forest.ts:90 AUDIT_MAX=1000`（splice 裁剪 `:344-347`）；节点集 `forest.nodes` 镜像会话集本身（非 per-event 累积）。
- **判定**：**PASS（有界/幂等/TTL）**。残差：① `_PENDING_ASK`（`u0_governance_consumer.py:280`）无 TTL，未应答请示在进程存活期驻留（低危，重启清空）；② `reconcile_all`（`b7_readmodel` 逐 ref 全扫）为 O(refs×账本行) 的后台执行器单 worker（非泄漏，长跑渐进成本）。

---

## 6. 器械自检（验证动作确实发生）

- 合成数据行数/结构断言：见 `audit_run1.json`（u1 ledger_lines=800、manifest segment/generation、u2 size 1/501/501、u3 projection_size=300、u5p size=2000）与 `audit_run2.json`（u3 by_size lines 2040/16040）。
- 真实数据计数（只读）：`events.jsonl` 12,208 行 / 1318 refs；`submission_events.jsonl` 4534 事件 / 1023 subs。
- 修复 RED→GREEN：`RED.log`（原版 errors=4 / manifest 损坏）、`GREEN.log`（修复后 errors=0 / valid）+ `test_u1_manifest_concurrency.py`。
- baseline 回归：`pytest_u1.log`（46 passed）、`pytest_u0_u3.log`（42 passed）；修复后 U1 套件 + 新并发测试 **47 passed**。

## 7. 是否触碰共享栈 / 共享 DB

**未触碰**。全程仅：读代码；写 `test_reports/longrun_soak/wave3/L-C1/` 与 `.trae/documents/`；修改 `modules/模块1_治理事件日志/u1_ledger_manifest.py`（+ `.orig` 备份、新增测试）。未启核/桥/HSG/Cherry/外部 dev；未写任何 `modules/*/data/*.jsonl`；合成数据全在 tempfile 临时目录（已清理）。详见 `cleanup.json`。
