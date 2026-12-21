# gap · verify · 独立核验报告（L-VERIFY）

- 日期：2026-11-13
- 角色：GL-GAP 组 · **独立核验叶 L-VERIFY**（只读核验方）
- 性质：**不采信实验叶自述**；只依据原始证据 + 本叶独立复算/小规模复跑下判断。不写实验结论，只写核验结论。
- 对象：`wp1_scale` / `wp2_persist` / `wp4_source` / `wp5_d2` / `wp6_multi` / `wp7_cold`
- 组级契约：`gap/_baseline/GROUP_CONTRACT.md`（冻结 v1）
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md,exp3-results.md,decision.md}`
- 唯一执行入口：`test_reports/_harness/test_entry_adapter.py`（F40）
- 写面（自证）：**仅** `gap/verify/**`（`verify.py` / `result.json` / `VERIFY_GAP.md` / `_partials/**` / `runs/**` / `_scratch/**` 运行期清理）

> **口径声明**：F40 每个 case 的 `PASS` 只表示「本核验探针跑完并落证据」，**不表示被核验对象产品闭合**。核验结论一律以 `gap/verify/result.json#items[].status` 为准（四值：`PASS / MISMATCH / GAP / UNDECIDABLE`）。

---

## 0. 汇总

| 指标 | 值 |
|---|---|
| items 总数 | **31** |
| `PASS` | **24** |
| `MISMATCH` | **4** |
| `GAP` | **3** |
| `UNDECIDABLE` | **0** |
| overall | **`VERIFIED_WITH_FINDINGS`** |
| 六 WP 的 phase 执行 | 全部自然退出、无 STALL/TIMEOUT/BLOCKED |

四个 `MISMATCH` 均为「精确数字可复现性 / 文档会计」问题，**不推翻任何 WP 的定性结论**；三个 `GAP` 为证据链/命名/报告完整性问题，详见 §4/§5。

| WP | 观测面 | 触发结构性 | 红归因锚 | 关键数字复算 | 四值语义 |
|---|---|---|---|---|---|
| wp1_scale | PASS | PASS | PASS | PASS + **MISMATCH（R1/R2 精确比值）** | **GAP**（cold 无结构化证据） |
| wp2_persist | PASS | PASS | PASS | PASS | **GAP**（measurement 命名/自检键名） |
| wp4_source | PASS | PASS | PASS | PASS | PASS |
| wp5_d2 | PASS | PASS | PASS | **MISMATCH**（链式会计） | PASS |
| wp6_multi | PASS | PASS | PASS | **MISMATCH**（samples 不可复算） | **GAP**（首轮 2 FAIL 未披露） |
| wp7_cold | PASS | PASS | PASS | **MISMATCH**（1e6 外推口径） | PASS |

---

## 1. 方法与独立复跑

### 1.1 五类核验的定义（本叶执行口径）

1. **观测面真实**：测量动作确实发生（`rows==N` / `query_hits>0` / `raw_events>0` / `read_cycles>0` / `manifest_read_back` / `integrity_check_ran`；跨进程 case 的 PID/kill/文件指纹自洽）。
2. **触发结构性**：读 `probe.py`/`worker.py`/`reader.py` 判断是否存在 `sleep` 撞概率/固定等待；握手指令/屏障/哨兵是否真实。
3. **红归因锚**：`red_first` 是否两跑制（RED 真抛 `AssertionError`、GREEN 通过）；红是否可能来自测试自身缺陷（D-T1/T2/T3）而非目标机制；失败/异常是否被吞。
4. **关键数字复算**：从 `result.json.samples` / `runs/**/result.json` / `_partials/**` / `time_wall.json` / `resources.json` 复算中位数、p95、比值；并从零独立复跑目标机制；偏差 >20% 标 `MISMATCH`。
5. **四值语义**：`BLOCKED/UNDECIDABLE/TIMEOUT/STALL` 是否被伪装成 `PASS/FAIL`；`PASS` 是否只表示实验有效而非产品闭合。

### 1.2 独立复跑清单（全部经 F40，单 case ≤120s）

| phase | 独立复跑内容 | F40 wall | 证据目录 |
|---|---|---:|---|
| wp1_scale | 从零建 1e4/1e5/1e6 合成索引；measured open/query_id/query_path/segment k=100/Δ=100/fullscan；1e4↔1e6 同进程交错；**只读 immutable 打开 WP 的 1e7 DB**（`COUNT(*)` + 1000 点查 ×2 轮）；1e7 分块秒和复算 | 16.31s | `runs/wp1_scale/` |
| wp2_persist | CUI 真实 `encode_frame` 单帧 >1MB → `CUI-E-204`；10000 记录分段 → CUI `scan_frames` 读回 N/N；CUI `SqliteStorage.put` 600 对象 vs 自建 WAL+NORMAL+batch=500 小样本；源码行核对 `synchronous=FULL`/1MB | 4.21s | `runs/wp2_persist/` |
| wp4_source | RDCW 真实 watcher：K=1000 捕获对账（sentinel + 事件驱动 settle）；受控停止（CancelIoEx+995）；**30 变更停机窗口** → UNKNOWN/STALE；重启后 30 变更捕获；内联 ctypes USN 复核 | 1.59s | `runs/wp4_source/` |
| wp5_d2 | `corpus3.build(1e4)` 真实语料 + HTM1 baseline（5013 entries）+ Δ=10（6 mod / 2 add / 2 del）→ recall/delete；段由 HTM1 字节重建并解析；CUI payload 字段白名单核对 | 11.03s | `runs/wp5_d2/` |
| wp6_multi | 真实 sqlite WAL：未提交不脏读（BEGIN IMMEDIATE 握手）；naive RMW 丢写；**真实 `proc.kill()`** 事务中/提交后 → `integrity_check=ok` | 0.54s | `runs/wp6_multi/` |
| wp7_cold | 1e4 / 4 分片：子进程 `os._exit(7)` 在 shard 边界中断 → manifest 回读 → 续跑 final/unique；跨进程构建期 vs 空闲注入延迟（k=10 段格式化） | 1.06s | `runs/wp7_cold/` |
| aggregate | 合并 partials → `result.json` | 0.55s | `runs/aggregate/` |

资源：child RSS 峰值 **112.6MB**（wp1，1e6 构建）；avail 最低 **11843MB**；均远优于门限（1024MB / 6144MB）。全部 case `wall_violation=false`，无 `STALL/TIMEOUT`。

---

## 2. 逐 WP 五类核验结论

### 2.1 wp1_scale（规模热路径）

| 检查 | 结论 | 证据 |
|---|---|---|
| 观测面真实 | **PASS** | 独立建 1e4/1e5/1e6 → rows=10000/100000/1000000；**只读 immutable 打开 1e7** → `COUNT(*)=10,000,000`；DB 实际 **2,149,359,616 B = 2049.79 MiB**（与 `storage_mb_1e7=2049.79` 完全一致）；query hits 1000/1000 |
| 触发结构性 | **PASS** | `probe.py` **0 处 `time.sleep`**；N 梯度即触发；`EXPLAIN` = `SEARCH files USING INDEX idx_anchor`；O(N) 全扫作为显式对照；Δ 用 `total_changes` 前后差 |
| 红归因锚 | **PASS** | WP 5 项 `non_tautological=true`；独立 RED/GREEN 成立；R3 dedup 独立 `parts=71 == unique=71`（WP 70/70，采样集合略异）；R4 `changed=100` |
| 关键数字复算 | **PASS**（samples/chunk）+ **MISMATCH**（R1/R2 精确比值） | 8 组 samples 中位数/p95 复算偏差 **0.00%**；1e7 分块 sum=**219.1012s**（= WP `build_seconds_1e7`）、median(10)×10=**141.27s**（= WP fresh est）；**R1 独立 1.26× vs 报告 1.87×（-32.6%）**、**R2 独立 78.0× vs 报告 168×（-53.6%）** |
| 四值语义 | **GAP** | 1e8 正确标 `extrapolated`；但 cold open `2385.5ms` **只存在于 `runs/hot_1e7/01_probe.py/stdout.log`**，对应 partial 已被 warm 复跑覆盖（`_partials/hot_1e7_cold.json` 不存在）；冷态无法非破坏性复现 |

补充（不改变判定）：
- `1e7 warm query_id` 独立复跑 **33.2µs / 49.8µs**（两次独立运行，n=1000；后者偏差 -27.6%）→ **39.0µs 落在 33–50µs 区间**（热缓存前提下可复现；跨会话 D-T4 波动）。
- `1e7` 的 `first-touch` 在本次运行中已被 `COUNT(*)` 预热（35.1–52.5µs），**未能独立复现冷态 236.5µs/2385.5ms**；这不构成反证，只说明 cold 数字证据链弱。
- 分块 `c07=90.5651s` 为 shell 超时后的幂等重跑；`fresh_est` 用 **10 个 chunk 的中位数×10**（含 rerun，但中位数对单点离群稳健）；`extrapolations` 的文字写 "excludes one idempotent rerun chunk" 与算法不符（数值不受影响）。

### 2.2 wp2_persist（CUI 持久化 + 1MB 帧）

| 检查 | 结论 | 证据 |
|---|---|---|
| 观测面真实 | **PASS** | 独立构造 **5,460,001 B** 单帧 → `CUI-E-204`；10000 记录 → 21 段、max frame **262,131 B < 1 MiB**、`scan_frames` 读回 **10000/10000**、`torn=false`；CUI `put` 600 对象 → CAS 行 600 |
| 触发结构性 | **PASS** | 单帧超限由 1e4 记录一次性 `canonical_json` 构造；分段预算 256KB；PRAGMA/事务边界为确定性开关；`probe.py` 0 处 sleep |
| 红归因锚 | **PASS** | WP 11 项 `non_tautological=true`；独立 RED=`assert not expect204` / GREEN=`assert expect204` 成立；WP R3 均断言 `code == "CUI-E-204"`（`probe.py:545-549`） |
| 关键数字复算 | **PASS** | 报告比值全部复算：39.4× / 533.5× / 42.8× / 47.8× / **1.84×（NORMAL 批提交未达 2×，已诚实登记）**；最大偏差 **0.09%**；分段帧开销 0.0684%、1e5 存储/输入 +0.47% |
| 四值语义 | **GAP** | 四 phase 均 PASS；但 `cui_fs_1e4_baseline_s=20.0086` 实为 **20s budget 中断（done=1204/10000）**，不是 baseline；`seg_100000_cui_encode_ok` 的 evidence 是 `encode_mode='fast'`（仅 1 段抽样走 CUI `encode_frame`）。findings §7.2 已披露后者 |

补充：独立小样本 CUI `put` 600 对象 **0.903s（664/s）** vs 自建 WAL+NORMAL+batch=500 **56,680/s** → 约 **85×** 差距（与 WP 的 42.8×/47.8× 同向；规模不同，不作精确比对）。

### 2.3 wp4_source（变更源捕获 / 停机四值 / USN）

| 检查 | 结论 | 证据 |
|---|---|---|
| 观测面真实 | **PASS** | armed=True + **sentinel 事件回读=True**；planned=1000 / captured=1000 / **missing=0 / extra=0** / settle=`all_observed`；raw_events=2002、read_cycles=2003；停止 `CancelIoEx=True` / `995=True` / joined=True；重启后 30/30 |
| 触发结构性 | **PASS** | 就绪用哨兵事件（不只信 `armed` 标志）；等待为事件驱动 + **5s stall 检测**；停止受控；停机窗口为真实无 watcher 变更；sleep 仅 poll 循环且每步 `dl.check()` |
| 红归因锚 | **PASS** | WP 10 项 `non_tautological=true`；独立捕获 RED/GREEN 与停机窗口 RED/GREEN 均 `non_tautological=true` |
| 关键数字复算 | **PASS** | 独立 K=1000：**1000/1000、0/0**；独立停机 30 变更 → **missing=10 / extra=10 / stale=10 / lag=30**；USN 独立内联 `CreateFileW` → `opened=False, WinError=5`；samples 复算 p50/p95=0/0，零值（≈clamp 负值）**979/1000 = 97.9%**（与 WP 一致） |
| 四值语义 | **PASS** | 独立：无 watcher=`UNKNOWN`、停机窗口后=`STALE`（missed=10）；WP `watcher-only steady=DEGRADED`；USN `BLOCKED(WinError 5)` 未写成产品红/绿 |

补充：`rdcw_watcher.py` 复制件与 `exp3/e4_source/rdcw_watcher.py` **SHA256 完全一致**（`5e36a961…bdb0`）；`WATCH_FLAGS` 不含 `DIR_NAME` 但实测仍收到父目录 modify（raw 计数），与 findings 的 5999/10000 同源。`burst64k.lock_held_ms=6483.7` 实际是 `apply_ops` 墙钟（`hold_lock=False`），见 §4 D-T2。

### 2.4 wp5_d2（CUI D1/D3 → HTM1 D2）

| 检查 | 结论 | 证据 |
|---|---|---|
| 观测面真实 | **PASS** | 独立 `corpus3.build(1e4)`：files=10000 / anchors=**5013**；HTM1 entries=**5013**、probe_hits=**5013**；`apply_changes` processed=**10**；段字节解析回 8 个 anchor |
| 触发结构性 | **PASS** | Δ 规模梯度；delete 由 corpus3 确定性 op 混合（独立复跑得到 6 modify / 2 add / 2 delete）；`probe.py` 0 处 sleep |
| 红归因锚 | **PASS** | WP 14 项 `non_tautological=true`；独立 recall/delete RED/GREEN 成立；R5 的 GREEN 以 **manifest anchor 为 oracle**（非 payload 自重抽） |
| 关键数字复算 | **MISMATCH** | 独立 recall=**1.0**、deleted 残留 **0**、段内残留 **0**（与 WP 一致）；但 findings 表头写 `chain = CUI(ingest+ckpt) + D2 + 段`，四列之和 **7.346ms ≠ 报出 9.155ms**（差 **1.809ms / 24.6%**）；d10 差 3.519ms、d100 差 14.464ms 未列分项 |
| 四值语义 | **PASS** | CUI payload 字段 = `path/kind/data/before/before_hash/content_oid/target/mode`（`runtime.py:890-896`）→ **无 `anchor_id`**；Δ 绝对 ms 为 n=1 且已登记 D-T4 |

补充：差额来自 `_apply_cui_delta` 内部未计入 `cui_t` 的工作、D2 之后的 CUI 跨源核对（`tree.get` 删除路径）与 `_segment_candidates`；headline `chain_ms` 本身是实测端到端，**结论数值可信，分解公式错误**。

### 2.5 wp6_multi（多写者 / 崩溃恢复）

| 检查 | 结论 | 证据 |
|---|---|---|
| 观测面真实 | **PASS** | 独立：during=`OLD_DIRTY` → after=`NEW_DIRTY`；naive RMW `base1=base2=0, final=1`；真实 kill：rollback `value=C1_OLD, integrity=ok`、commit `value=C2_NEW, integrity=ok`，子进程均未写 `survived` |
| 触发结构性 | **PASS** | 脏读窗口 `BEGIN IMMEDIATE → 读 → COMMIT` 握手；naive RMW 确定性读同 base；kill 在 ready 后精确 `proc.kill()`；sleep 仅握手轮询且带 deadline |
| 红归因锚 | **PASS** | WP 5 项 `non_tautological=true`；独立 dirty/RMW/kill 三组 RED/GREEN 全部 `non_tautological=true` |
| 关键数字复算 | **MISMATCH** | 从 `result.json.samples` 复算：id **0.0516ms vs 报告 0.0212ms（+143%）**、path **0.05385 vs 0.0255（+111%）**、commit **0.0351 vs 0.0228（+54%）**；samples 仅存前 500，measurement 用全量 7957 → **证据不足以复算** |
| 四值语义 | **GAP** | WP status=PASS；但首轮 `runs/all` **2 PASS / 2 FAIL**（03 cuilock=`UNDECIDABLE`、04 aggregate 连带 FAIL），`runs/all_rerun` 才 4/4 PASS；findings 写「四 case 串行，exit_code=0」只描述了 rerun，且首轮 UNDECIDABLE 的 worker 日志已随 tmp 清理 |

补充：CUILOCK 的 UNDECIDABLE→重跑 PASS 属于**正确四值处理**（未伪装成 PASS），但报告遗漏首轮失败。独立复跑未包含 CUI 写锁（任务清单未要求）。

### 2.6 wp7_cold（冷启动 / 断点续跑 / 不阻塞注入）

| 检查 | 结论 | 证据 |
|---|---|---|
| 观测面真实 | **PASS** | 子进程 `os._exit(7)`：manifest `completed=[0,1]`；续跑 **rows=10000 / unique=10000**；非阻塞 idle n=400 / concurrent n=850 |
| 触发结构性 | **PASS** | 真进程退出（非 mock/非 sleep 概率）；manifest `tmp + os.replace` 原子替换；构建子进程与读采样跨进程并发；sleep 仅 poll |
| 红归因锚 | **PASS** | WP 6 项 `non_tautological=true`；独立 resume / nonblocking RED/GREEN 成立（独立 ratio=1.08） |
| 关键数字复算 | **MISMATCH** | 独立 p95 比 **1.08×**（WP 1.102×，差 -2%）；WP samples 复算 **1.211×**（差 +9.9%）；**findings §3.2 的「1e6≈8.76s」与 result.json `extrapolations.build_1e6_from_1e5=11.92s` 不一致（-26.5%）** |
| 四值语义 | **PASS** | 四个 phase 均 PASS；1e6/1e8 正确标 `extrapolated`；中断码 7 + `partial` state 被显式读取，不冒充 complete |

补充：独立 «注入延迟» 用 k=10 段格式化，idle p95 **0.091ms** / concurrent **0.098ms**；WP 的绝对值为 0.477/0.525ms（其 reader 进程/采样口径不同），**比值一致**。

---

## 3. 关键数字对照表

> 偏差 = (独立复算 − WP 报出) / |WP 报出|；>20% 标 **MISMATCH**。跨会话绝对 ms 属 D-T4，不单独判 MISMATCH；此处只对「可复算数字」与「报出的精确比值」判级。

| WP | 指标 | WP 报出 | 独立复算 | 偏差 | 判定 |
|---|---|---|---:|---:|---|
| wp1 | rows 1e4/1e5/1e6 | 1e4/1e5/1e6 | 同 | 0% | PASS |
| wp1 | 1e7 rows（只读 COUNT） | 10,000,000（自检） | 10,000,000 | 0% | PASS |
| wp1 | 1e7 DB 字节 | 2049.79 MiB | 2,149,359,616 B = 2049.79 MiB | 0% | PASS |
| wp1 | samples 中位数/p95（8 组） | — | 逐项一致 | **0.00%** | PASS |
| wp1 | 1e7 build 分块 sum / fresh est | 219.1012 s / 141.27 s | 219.1012 s / 141.27 s | 0% | PASS |
| wp1 | 1e7 warm query_id | 39.0 µs | 33.2 / 49.8 µs（两次） | -14.9% / -27.6% | PASS（D-T4 区间） |
| wp1 | **R1 1e6/1e4 比** | **1.87×** | **1.26×** | **-32.6%** | **MISMATCH** |
| wp1 | **R2 fullscan/indexed @1e5** | **168×** | **78.0×** | **-53.6%** | **MISMATCH** |
| wp2 | 单帧 >1MB 错误码 | CUI-E-204 | CUI-E-204（5,460,001 B） | 精确 | PASS |
| wp2 | 分段读回 | 10000/10000 | 10000/10000（21 段，max 262,131 B） | 精确 | PASS |
| wp2 | baseline 1e4 提升 | 39.4× | 39.4× | 0% | PASS |
| wp2 | Δ100 提升 | 533× | 533.5× | +0.09% | PASS |
| wp2 | R1 FULL→NORMAL | 42.8× | 42.8× | 0% | PASS |
| wp2 | R2 FULL 批提交 | 47.8× | 47.8× | 0% | PASS |
| wp2 | R2 NORMAL 批提交 | 1.84×（未达 2×） | 1.84× | 0% | PASS（已诚实登记） |
| wp4 | K=1000 捕获 | 1000/1000, 0/0 | 1000/1000, 0/0 | 精确 | PASS |
| wp4 | 停机窗口 lag | 50（20/10/20，K=50） | 30（10/10/10，K=30） | 结构一致 | PASS |
| wp4 | USN | BLOCKED(WinError 5) | opened=False, WinError=5 | 精确 | PASS |
| wp4 | 延迟负值比例 | 97.9% | 97.9%（979/1000 zeros） | 0% | PASS |
| wp5 | HTM1 entries | 5013 | 5013 | 0% | PASS |
| wp5 | recall / delete | 1.0 / 2/2、20/20 | 1.0 / 0 残留、0 段内残留 | 精确 | PASS |
| wp5 | **d1 chain 分项和 vs headline** | 9.155 ms | 7.346 ms | **-24.6%** | **MISMATCH** |
| wp6 | 未提交不脏读 | OLD→NEW | OLD→NEW | 精确 | PASS |
| wp6 | naive RMW final | 1 | 1 | 精确 | PASS |
| wp6 | kill 后 integrity | ok / C1_OLD / C2_NEW | ok / C1_OLD / C2_NEW | 精确 | PASS |
| wp6 | **query_id 中位** | **0.0212 ms** | **0.0516 ms（samples n=500）** | **+143%** | **MISMATCH** |
| wp6 | **query_path 中位** | **0.0255 ms** | **0.05385 ms** | **+111%** | **MISMATCH** |
| wp6 | **commit 中位** | **0.0228 ms** | **0.0351 ms** | **+54%** | **MISMATCH** |
| wp7 | resume final rows/unique | 10000/10000 | 10000/10000 | 精确 | PASS |
| wp7 | 非阻塞 p95 比 | 1.102× | 1.08×（独立）/ 1.211×（samples） | -2% / +9.9% | PASS |
| wp7 | **1e6 build 外推** | **findings 8.76 s** | **result.json 11.92 s** | **-26.5%** | **MISMATCH** |

---

## 4. 发现的器械缺陷 / 假红 / 假绿（D-T1..D-T5）

> 分类口径：`D-T1` 判据恒真/恒假（oracle 缺陷）· `D-T2` 器械缺陷 · `D-T3` fixture/环境缺陷 · `D-T4` flake/负载敏感 · `D-T5` stale/契约漂移。

| 类 | 位置 | 现象 | 影响 / 处置 |
|---|---|---|---|
| **D-T1** | wp1 `R1` 阈值 3×/5× | 主 hot 样本 1e4→1e6 = **3.44×**（>3× green 阈值）失败；WP 新增同进程交错 `r1` 得到 **1.87×** 才过 | 阈值无标定依据（popper-sword Guardrail 3）；独立交错 **1.26×** 支持「非 O(N)」，定性结论保留；精确 1.87× 降级（见 §5） |
| **D-T1** | wp7 `R3` 阈值 5×/10× | 无实测底噪/标定注释 | 独立 1.08× 与 WP 1.102× 同向；阈值本身属未标定常量，登记待补 |
| **D-T1** | wp2 `R2` | red-first 只覆盖 **FULL**；NORMAL 批提交仅 **1.84× < 2×**，未进入 red-first | findings 已诚实披露；但「批提交≥2×」的主张在 NORMAL 下不成立，不得外推 |
| **D-T1** | wp4 `freshness` 四值矩阵 | `FreshnessAssessor` 8 场景表 + 7 场景矩阵是**对自身实现的表驱动测试**（oracle=实现） | 「watcher-only 永不 FRESH」是**设计判据**（spec §5.4）而非独立观测；live 侧只有 lag=0 被独立佐证。不构成假绿，但不得表述为「实测发现」 |
| **D-T2** | wp4 `burst64k.lock_held_ms` | `hold_lock=False` 时仍报 **6483.7ms**——该字段实为 `apply_ops` 墙钟，不是「持锁时长」 | 测量名与语义不符；findings 未把该值当作溢出证据（`overflow_applicable=0`），不产生假绿 |
| **D-T2** | wp2 `seg_100000_cui_encode_ok` | 1e5 走 `encode_mode='fast'`，仅 **1 段抽样**走 CUI `encode_frame`；`conformance_cui_encode_ok=true` 来自该抽样 | 自检键名过度承诺；findings §7.2 已披露，不推翻「<1MB 无 204」 |
| **D-T2** | wp6 `samples` 只存前 500 | measurement 用全量 7957 次查询；前 500 明显更慢（warmup/争用） | 导致 reported median 不可由落盘证据复算（§3 MISMATCH）；后续应存全量或分层采样 |
| **D-T3** | wp6 首轮 `runs/all` 03/04 | cuilock 抛异常→`UNDECIDABLE`，04 aggregate 连带 exit 1；worker 日志随 tmp 清理，**根因未保留** | 正确的四值没有被伪装，但失败现场丢失；findings 未披露首轮失败 |
| **D-T3** | wp1 `build_1e7_c07` | shell 超时后幂等重跑，单块 **90.5651s** | 已披露；`fresh_est` 用中位数稳健处理；不构成假红 |
| **D-T3** | wp5 首轮 `e2e_d1` | `AttributeError: 'HTM1' object has no attribute '_parse_file'`（D-T2 器械，非产品） | 已登记 `runs/f40_e2e_d1/.../stderr.log`；不转写为产品红 |
| **D-T4** | 跨会话/冷热 | wp1 hot 3.44× vs interleaved 1.87×；wp5 d10 chain 89.78→37.65ms；wp7 p95 比 1.10↔1.21 | 各 WP 均已登记；本报告不据此判产品红/绿 |
| **D-T5** | wp7 findings vs result | findings `1e6≈8.76s` vs result `11.92s` | findings 数字疑为旧轮 0.876s×10；**以 result.json 为准 → 11.92s** |
| **D-T5** | wp5 findings 链式公式 | 「chain = CUI + D2 + 段」与实际 chain 组成不符（含跨源核对/候选查询） | 分解公式需修；headline 端到端数值保留 |
| **D-T5** | wp1 extrapolations 文字 | basis 写 "excludes one idempotent rerun chunk"，实际 median(10) 含 rerun | 文字瑕疵；141.27s 可复算（median×10） |

**未发现「假红」**：所有被核验的 WP 均未把测试器械报错转写成产品红；wp5 的 AttributeError 与 wp6 的 UNDECIDABLE 均按器械/四值处理。

---

## 5. 被推翻或需降级的具体结论（逐条）

1. **wp1「R1=1.87×、R2=168×」→ 降级为「精确比值不可复现」**。独立复跑 1.26× / 78.0×；方向一致（热路径远快于全扫、1e6/1e4 远小于 100×），但精确数字跨会话不可复现（D-T4）。
2. **wp1「1e7 cold open 2385.5ms」→ 降级为「单跑观测，证据链不完整」**。结构化 partial 已被 warm 复跑覆盖；本叶无法非破坏性复现冷态（`COUNT(*)` 预热）。**warm 39µs 落在独立区间（33.2–49.8µs）**。
3. **wp5「chain = CUI(ingest+ckpt) + D2 + 段」→ 推翻（会计恒等式不成立）**。四列之和 7.346ms ≠ 9.155ms；差额 1.809/3.519/14.464ms 含未列分项。端到端 `change_to_injectable_ms` 本身保留。
4. **wp6「query_id/path/commit 中位 0.0212/0.0255/0.0228ms」→ 降级为「全量运行中位，落盘证据不足」**。由 samples 复算为 0.0516/0.05385/0.0351ms（+143%/+111%/+54%）。定性结论（WAL 读不阻塞写、不脏读、无静默丢写、kill 后 integrity ok）不受影响。
5. **wp7「1e6 ≈ 8.76s」→ 修正为 11.92s**（result.json `extrapolations.build_1e6_from_1e5`，1.1918s×10）；findings 的 8.76s 为 stale。
6. **wp2「cui_fs_1e4_baseline_s=20.0086」→ 不得作为 baseline 引用**。它是 20s budget 中断（1204/10000）；正确口径是 `BLOCKED(cost)` + 外推 166.2s。
7. **wp6「四 case 串行，exit_code=0」→ 修正为「首轮 2 PASS/2 FAIL，rerun 4/4 PASS」**。UNDECIDABLE 被保留在 `runs/all`，但没有进入 findings 自述。

**未被推翻的定性结论**（独立复跑支持）：
- wp1：热路径非 O(N)（1e6/1e4 ≈ 1.3×；全扫远慢于索引）；memory 后端 ~2e6 触顶 1GB；1e7 单文件 ~2GB。
- wp2：单帧 >1MB → `CUI-E-204`；分段 256KB 可读回 N/N；WAL+NORMAL+批提交远快于 CUI 现状。
- wp4：RDCW 顺序写 K=1000 捕获完备（0/0）；停机窗口变更为 STALE（不可静默 FRESH）；USN WinError 5。
- wp5：Δ=10 端到端 recall=1.0、删除 2/2 消失；CUI payload 无 `anchor_id`；op 词表不一致（读码 + 源码行确认）。
- wp6：未提交不脏读；naive RMW 静默丢写；真实 kill 后 integrity_check=ok + 回滚/提交语义正确。
- wp7：4 分片边界中断 + 续跑 rows/unique=10000/10000；构建期注入 p95 比 ≈1.08×（<5×）。

---

## 6. 未复跑项 + 原因

| 项 | 状态 | 原因 |
|---|---|---|
| wp1 1e8 | **未复跑** | 外推项（~20GB / ~23.5min 下界）；超出单 case 120s 且无必要重建 |
| wp1 1e7 cold open | **不可判定** | 非破坏性手段无法制造冷缓存（需 drop-cache/重启 OS）；且 cold partial 已被覆盖 |
| wp2 full runtime 1e4（87.4s） | **未复跑** | 任务要求「小样本吞吐比」；87s 虽在 120s 内，但会挤占资源且不增加判定信息；改用 600 对象 + WAL/NORMAL 对照 |
| wp4 1e4 捕获 | **未复跑** | 任务明确要求 K=1000；1e4 为 WP 自身测量，已核对其 samples/测量结构 |
| wp5 Δ=1/Δ=100 | **未复跑** | 任务明确要求 Δ=10；其余两臂已核对其 result 字段与 recall/delete 结构 |
| wp6 CUI 写锁降级（D 项） | **未复跑** | 任务清单只列「未提交不脏读 / naive RMW / kill 后 integrity」三项；CUILOCK 已由 WP 两跑（首轮 UNDECIDABLE→rerun PASS） |
| wp7 1e5 synth / 1e8 | **未复跑** | 任务要求 1e4/4 分片 resume + 延迟比；1e5/1e8 为 WP 测量/外推，已核对 result 结构 |
| 全量 `pytest`/`vitest` | **未跑** | 本任务是实验产物核验，不涉及产品测试套件；且按「不直跑 vitest」纪律 |

---

## 7. 写面自证与 F40 evidence-dir

### 7.1 实际写过的路径（仅 `gap/verify/**`）

```
test_reports/f37/drift/anchor-discovery/gap/verify/
  verify.py                      # 84,868 B（唯一核验探针）
  result.json                    # 32,301 B（31 items / summary / overall）
  VERIFY_GAP.md                  # 本文件
  _partials/
    wp1_scale.json  wp2_persist.json  wp4_source.json
    wp5_d2.json  wp6_multi.json  wp7_cold.json
  runs/
    wp1_scale/   wp2_persist/   wp4_source/
    wp5_d2/      wp6_multi/     wp7_cold/     aggregate/
      <case>/ {result,time_wall,preflight,cmd,resources,orphans}.json
                {stdout,stderr,progress}.log|txt
      adapter.log  summary.json
  _scratch/                      # 运行期临时目录；每 phase finally 清理（当前为空）
  __pycache__/                   # 仅 verify.py 自身 pyc（本地 py_compile 产物）
```

**未写**：任何 WP 产物（`wp1_scale/**` … `wp7_cold/**`）、`_harness/**`、`modules/**`、`public/**`、`.trae/**`、`.eureka/**`、`exp3/**`。
**只读 import**：`gap/_harness/{gap_common,synth}.py`、`wp4_source/rdcw_watcher.py`（SHA256 与 exp3 原件一致）、`exp3/_harness/corpus3.py`、`exp3/adapters/htm1.py`、`modules/模块14_崔判官系统/cui/**`。
**子进程**：全部 `CREATE_NO_WINDOW` + stdout 重定向文件 + 精确 PID `kill`；`finally` 清理自建 tmp；未触碰 dev/live、共享核/桥、人类 Cherry。

### 7.2 F40 evidence-dir（唯一入口）

```
runs/wp1_scale/    runs/wp2_persist/  runs/wp4_source/
runs/wp5_d2/       runs/wp6_multi/    runs/wp7_cold/
runs/aggregate/
```

### 7.3 复跑命令（逐 phase，单 case ≤120s / 整轮 ≤120s）

```powershell
cd D:\eureka_agent
$verify = "test_reports\f37\drift\anchor-discovery\gap\verify\verify.py"
$runs   = "test_reports\f37\drift\anchor-discovery\gap\verify\runs"
$common = @("--script", $verify, "--cwd", "D:\eureka_agent",
            "--case-timeout-s", "120", "--whole-timeout-s", "120",
            "--stall-s", "30", "--step-timeout-s", "30")

python test_reports\_harness\test_entry_adapter.py @common --script-arg --phase --script-arg wp1_scale   --evidence-dir "$runs\wp1_scale"
python test_reports\_harness\test_entry_adapter.py @common --script-arg --phase --script-arg wp2_persist --evidence-dir "$runs\wp2_persist"
python test_reports\_harness\test_entry_adapter.py @common --script-arg --phase --script-arg wp4_source  --evidence-dir "$runs\wp4_source"
python test_reports\_harness\test_entry_adapter.py @common --script-arg --phase --script-arg wp5_d2      --evidence-dir "$runs\wp5_d2"
python test_reports\_harness\test_entry_adapter.py @common --script-arg --phase --script-arg wp6_multi   --evidence-dir "$runs\wp6_multi"
python test_reports\_harness\test_entry_adapter.py @common --script-arg --phase --script-arg wp7_cold    --evidence-dir "$runs\wp7_cold"
python test_reports\_harness\test_entry_adapter.py @common --script-arg --phase --script-arg aggregate   --evidence-dir "$runs\aggregate"
```

> `aggregate` 只需 ~0.55s；它读取 `_partials/*.json` 生成 `result.json`。**不要**绕过 F40 直跑 `verify.py` 产生闭合证据。

---

## 8. 未闭合项（交 GL-GAP / 人类）

1. **wp1 cold open 证据链**：2385.5ms / 236.5µs 仅存于 stdout，无结构化 partial；是否作为 P1 GAP-08 的正式证据需补一次「冷启动专项」（需 OS 缓存控制或重启窗口）。
2. **wp1 R1/R2 阈值标定**：3×/5×、5×/10× 无底噪依据；建议补「最坏跨会话噪声 × 安全系数」的标定注释，或在报告中改为「比值 <10× 即非 O(N)」的宽松判据。
3. **wp6 证据采样**：建议 `samples` 保存全量（或至少分层抽样：前/中/后各 500），否则 reported median 不可复算。
4. **wp6 首轮 UNDECIDABLE 根因**：worker 日志随 tmp 清理，无法判断是 `create_runtime` 慢还是异常；建议失败时保留 worker 日志到 `runs/**`。
5. **wp7 findings 8.76s**：需按 result.json 改为 11.92s（或其外推口径说明）。
6. **wp5 chain 分解公式**：需把 `_apply_cui_delta` 内部未计入 `cui_t` 的工作、跨源核对、`_segment_candidates` 单列，或删掉「chain = 四列之和」的表述。
7. **wp2 measurement 命名**：`cui_fs_1e4_baseline_s` 建议改名 `cui_fs_1e4_attempt_20s_aborted`；`seg_100000_cui_encode_ok` 建议改 `seg_100000_sampled_cui_conformance`。
8. **wp4 `lock_held_ms` 命名**：建议区分 `apply_ops_wall_ms` 与 `lock_held_ms`（仅 hold_lock=True 时有意义）。

---

## 9. 返回 GL-GAP（逐字要点）

- **计数**：PASS 24 / MISMATCH 4 / GAP 3 / UNDECIDABLE 0（31 items）；overall `VERIFIED_WITH_FINDINGS`。
- **四值**：六 WP phase 全部自然退出；无 STALL/TIMEOUT/BLOCKED；`UNDECIDABLE` 仅出现在 wp6 **首轮** `runs/all`（未伪装），rerun 后 PASS。
- **task_id**：**未嵌套**（本叶无下级 task_id）。
- **关键独立数字**：wp1 1e6/1e4=1.26×、1e7 warm=33.2–49.8µs、1e7 DB=2,149,359,616 B；wp2 单帧 5,460,001B→204、分段 10000/10000；wp4 K=1000→1000/0/0、停机 30→lag 30、USN WinError 5；wp5 entries=5013、recall=1.0、delete 0 残留；wp6 dirty OLD→NEW、RMW final=1、kill integrity=ok；wp7 rows/unique=10000/10000、p95 比=1.08。
- **最重要降级**：wp1 R1/R2 精确比值、wp6 samples 中位、wp5 chain 分解、wp7 1e6 外推 8.76s、wp1 cold-open 证据。
