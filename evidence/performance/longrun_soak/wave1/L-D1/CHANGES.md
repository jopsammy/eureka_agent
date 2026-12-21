# L-D1 · 读模型增量投影 —— Wave 2a 叶结果

> **状态：`applied`（D1 已在 `modules/模块i_EurekaProkaryon/readmodel/projector.py` 落盘；叶闭合仍需中层/人类裁决）。**
> 性质：隔离实现 + 单测 + 100k 离线副本复算（未启动核/桥/全 Electron；非正式 MDLT 证据）。
> 日期：2026-12-05 ｜ 角色：Wave 2a 叶 L-D1 ｜ 判定值：PASS / FAIL / BLOCKED / UNDECIDABLE（rules-MDLT）。

## 0. 一句话结论

**独立确认 D1 根因成立**（`catch_up` 全扫 + 全量物化 + 无前进门）；已落盘**方案 A（无 schema/契约变更）**：SQL 侧只读未投影事件（`event LEFT JOIN rm_watermark`）+ **流式单事务** apply（有界内存）+ `MAX(rowid)` 前进信号 O(1) 短路。100k 副本：冷态 RSSΔ **128MB→7.87MB**、同 projector no-op **2486ms→0.738ms（0 行）**、追加 1k 增量 **77ms 只 apply 1000**；`test_readmodel`22 + D3 3 + L-D1 7 = **32 passed**；**未触碰共享栈**。

## 1. 根因（独立确认）

| 现象 | 证据 |
|---|---|
| `catch_up` 全量全扫 | `catch_up -> _apply_batch(self._source.iter_events())`；`iter_events` 恒扫全部 event（含已投影）。旧 no-op `skipped_out_of_order=99000`（=全部事件被重扫重判）。 |
| 全量物化 | 旧 `_apply_batch` 的 `validated=[_validate_event(e) for e in events]`；L-P materialize-only 99k=1512ms/146MB，1M abort@950MB。 |
| 无前进门 | 账本未变仍全扫；L-P no-op 2486ms@99k。 |
| 复算对齐 L-P | 本叶在 100k 隔离副本（DROP rm_* 真冷）复算，旧路径 no-op 99000 skipped 与本叶 RED.log 一致；修后数据见 §5。 |

> 探测补充：`SELECT e.* FROM event e LEFT JOIN rm_watermark w ... WHERE e.seq>COALESCE(w.projected_seq,-1)` 的 `EXPLAIN QUERY PLAN` = `SCAN e USING INDEX event_aggregate_seq_uidx`（`probe_query_plan.json`）。⇒ 纯 SQL 空摊仍是 O(扫描)（~44ms@99k），并非严格 O(1)；故叠加 `MAX(rowid)` 进程内前进信号把**重复 no-op** 压到 O(1)。

## 2. 改动（applied.diff）

文件：`modules/模块i_EurekaProkaryon/readmodel/projector.py`（+ `readmodel/test_ld1_incremental.py` 新增测试）。

1. `import itertools`；`DEFAULT_CATCHUP_PAGE_SIZE=2000`、`_MISSING` 哨兵。
2. `ReadModelProjector.__init__`：`self._last_ledger_rowid`（前进信号缓存）。
3. `LedgerReadConnection` 新增：
   - `max_rowid()`：`SELECT COALESCE(MAX(rowid),0) FROM event`（O(1) 前进信号；append-only H13）。
   - `iter_unprojected(page_size=2000)`：`event LEFT JOIN rm_watermark WHERE seq>projected_seq ORDER BY (aggregate_id,seq) LIMIT` + keyset 分页（SQL 侧过滤；空摊 0 行；单页内存上界）。
4. `catch_up()`：先取前进信号，未前进则 O(1) 短路返回 `{0,0}`；否则 `_apply_batch(self._iter_unprojected())`。
5. `_iter_unprojected()`：优先 SQL 增量；无 SQL 连接（如 `StoreReadAdapter`）回退按已提交水位过滤。
6. `_apply_batch()`：**流式单事务**——不再全量物化；空输入不进入事务。
7. `rebuild_all` / 全量重建协议**未改**。

## 3. 契约判定（结论：无需改契约，不返回闸门包）

- **`§二 表结构`：未变**——不新增/修改表或列；`rm_watermark` 行为不变，`iter_unprojected` 仅只读。
- **`§一 同事务语义`：未变**——单次 `catch_up` 仍在**单个 `BEGIN IMMEDIATE` 事务**内原子应用；崩溃=整批回滚（无半成品）；重启从已提交水位重做（幂等，不丢不重，见 `test_ld1_crash_mid_batch_rolls_back_atomic`）。
- **`§三 投影规则`：未变**——事件→投影映射逐字不变；幂等/乱序/水位单调/重建等价均保持。
- **关键取舍**：任务提案的「逐块 LIMIT + 逐块 COMMIT」会改变事务粒度并产生中途可见半成品，触 §三「catch_up 单事务」/§一「同步投影同一事务」语义，故**否决分块事务**，改**流式单事务**（同为有界内存但不改契约）。方案 B（全局 rowid 存新表/列）需改 §二 → 不采用。
- ⇒ 属 `AGENTS §4.5`「仅内部实现优化且语义不变」路径：写本档 + rules-6，**不返回闸门包**。

## 4. RED → GREEN（器械自检）

- **RED（旧 `projector.py.orig`）**：`test_ld1_incremental.py` **5 failed / 2 passed**（`RED.log`）。
  - no-op 返回 `skipped_out_of_order=99000`（≠0）→ 证明全扫重放；
  - `iter_events` 被调用（计数>0）→ 证明全量读；
  - 增量后 `skipped=220≠0` → 证明连已投影事件也重读；
  - 流式内存峰值 **52.4MB ≥20MB** → 证明全量物化。
  - 2 passed = 乱序守卫 + 崩溃原子性（旧实现本就单事务，作为回归守卫，非 RED 判别）。
- **GREEN（新 `projector.py`）**：`test_ld1_incremental.py` **7 passed**（`GREEN.log`）。
- **全绿**：`test_readmodel.py`(22) + `test_lfixp_d3_sig_gate.py`(3) + `test_ld1_incremental.py`(7) = **32 passed**（`pytest.log`）。
- **器械自检成立**：`_CountingSource` 计数（iter_events=0 / iter_unprojected 页计数）、tracemalloc 峰值、crash 注入回滚后 snapshot 为空——观测动作确已发生，判据非恒真。

## 5. 复算（修前/修后；100k 隔离副本；不碰共享栈）

| 阶段 | 修前（L-P direct_100000 / materialize） | 修后（本叶 bench_after.json） |
|---|---|---|
| 冷态 catch_up | 5255.4ms / RSSΔ128.0MB | **4457.6ms / RSSΔ7.87MB**（进程 RSS 32.6MB） |
| 同 projector no-op | 2486.5ms / skipped=99000 | **0.738ms / 0 行** |
| 新 projector 已全投影 | 2486.5ms / skipped=99000 | **61.9ms / 0 行**（RSSΔ1.99MB） |
| 追加 1k 增量 | ~2500ms+ / skipped=99000 | **77.1ms / applied=1000 / skipped=0**（RSSΔ1.61MB） |
| MAX(rowid) 信号 | 0.222ms | **0.015ms** |
| 物化-only | 1512ms / 146MB | **0（无全量物化）** |
| 1M 内存 | abort@950MB | 100k Δ7.87MB；流式单测 120k 峰值 **52.4MB→<20MB**（有界，与总量解耦） |

- 详见 `bench_before_after.json` / `bench_after.json` / `probe_query_plan.json`。

## 6. 回退开关

- **回退**：用 `projector.py.orig` 覆盖 `modules/模块i_EurekaProkaryon/readmodel/projector.py` 即恢复旧实现（无 schema 变更，DB 兼容）。
- `applied.diff` = 完整改动补丁。

## 7. 资源 / 共享栈

- 全程仅本地 Python 进程 + 100k DB **副本**（`bench100k/`）+ 临时 pytest DB；无核/桥/HSG/全 Electron。
- **共享栈零触碰**（复核）：23336→pid37500、8770→pid27576、8779→pid39180（与 L-P 基线一致）；隔离段 26440–26442 全程未监听（本叶未起服务端）。外部 dev 栈（start_dev 3004 / electron 23732）未交互。
- 资源：avail≈7.0GB（>6144 门）；bench 进程 RSS 峰值 ≈32.6MB（≪400MB 门）。无长阻塞循环；bench 有界单跑。

## 8. 未闭合 / 残差

- **冷态单事务持写锁时长**与旧实现同量级（apply 主导）；未进一步「分块事务 + 中途续跑」——那会改 §三事务粒度，留待 s0601 评估。
- **新 projector 首轮 no-op** 为 SQL 扫描 ~62ms@100k（非严格 O(1)，但较旧 2486ms 快 40×、内存有界）。
- 1M 档未真跑（offline-first：用 120k 流式合成单测 + 100k 真副本证明内存有界，替代生成 1M 真库）。
- 本报告数字为叶自算，**须交中层/独立 verifier 盲复算**后方可作验收输入；本叶不宣称全局闭合。
