# WP-09 · L4 独立核验报告（GL-A / WP-09 · L4）

- 核验者：GL-A/WP-09 · L4 独立核验叶（general）。
- 时间：2026-11-15T02:53Z（FINAL 轮）；本机 Windows，Python 3.13（miniconda）。
- 输入（只读）：`GROUP_CONTRACT.md`、`.trae/documents/20261113_模块14_WP09_Delta100优化.md`、产品 `cui/**`、L3 `evidence/RESULTS.md` + `runs/**` + `probes/**` + `leaves/**`。
- 纪律：不采信 L1/L2/L3 自述与数字；只读代码事实 + 独立复跑；四值（已证 / 证伪 / 当前不可判定 / BLOCKED）。
- 写面自证：本叶只写 `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/**`（`probe_independent.py`、`runs/**`、本报告）。未写产品代码 / 测试 / `public/**` / `.trae/**` 的实现文档；未起 dev/核/桥；未嵌套 subagent。
- **本报告不宣称 WP-09 闭合。**

---

## 0. 结论先行

| 判据 | 门槛 | 独立结果 | 四值 |
|---|---|---|---|
| 1e4 Δ100（compact，100 change + checkpoint，6 轮中位） | **≤50ms** | **57.9404ms**（54.64–63.59）；另两独立轮 57.83 / 74.54 | **证伪（产品红）** |
| `CUI_TREE_COMPACT=0` 消融 | **>50ms（RED）** | **121.827ms**（117.29–188.01）；另一轮 167.21 / 171.97 | **已证**（消融有效） |
| Δ100 P（100 ingest + `journal.fsync`） | ≤50ms | **15.6588ms**（14.60–17.20） | **已证** |
| 1e4 baseline + 读回 | ≤30s；10000/N/N | **3.1423s**；10000/10000/10000 | **已证** |
| 崩溃恢复（真 kill / 新进程） | 0 丢失 / 非静默 / `integrity_check=ok` | 1000/1000、`last_seq=1`、root 一致、`integrity=ok` | **已证** |
| tree 契约（build/apply/proof/GC/跨模式/篡改/缺节点/1-entry 回退） | 全绿 | 33/33 checks true | **已证** |
| f38 回归 | 103 passed + 37 subtests；测试文件不改 | `103 passed, 37 subtests passed in 8.46s` | **已证** |
| 代码事实（compact/LRU/checkpoint 合并/put_node/cbor/nodes） | 与冻结设计一致 | 全部核对一致（2 处文档漂移，见 §4） | **已证** |

**WP-09 是否可关闭：否。** 字面目标未达：独立中位 **57.94ms > 50ms**（+7.94ms / +15.9%）。
与 L3 的 55.40ms 同向、同结论（红），差异属机器负载/噪声，**不改变判定**；L3 未把红写成绿。

---

## 1. 独立复跑（F40，唯一入口）

脚本：`verify/probe_independent.py`（自写；计时只走公开 `cui.api.create_runtime`；tree 契约走 `cui.root.tree.RootTree` + 探针自有内存 CAS；未 import 任何 L1/L2/L3 探针模块，也未读取 L3 证据当 oracle）。

| 轮 | 证据目录 | cases | 适配器结果 | whole |
|---|---|---|---|---|
| FINAL_A | `verify/runs/20261115T025226Z_FINAL_A/` | delta_f_compact / delta_f_legacy_red / tree_contract / contract_codefacts | PASS 3 + **FAIL 1（产品红）** | 35.57s |
| FINAL_B | `verify/runs/20261115T025306Z_FINAL_B/` | delta_persistence / crash_green / baseline_1e4 / f38_regression | PASS 4 | 30.40s |

每 case 九件套齐全（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`），`preflight.blocked=false`；RSS 峰值 183.6MB < 1024MB；avail ≥ 15488MB；所有 case `wall_violation=false`、`natural_exit`。

**被保留但不作最终证据的尝试**（只追加、未删除）：`runs/20261115T024414Z_A`（whole=300 未带 approval → BLOCKED，0 spawn）、`…024422Z_A2`、`…024506Z_B`、`…024928Z_A3`、`…025020Z_B2`。

复算命令（A 轮；B 轮把 `--case-id`/`--script-arg` 换成 persistence/crash/baseline/f38）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/probe_independent.py" `
  --script-arg delta --script-arg --mode --script-arg compact `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/probe_independent.py" `
  --script-arg delta --script-arg --mode --script-arg legacy `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/probe_independent.py" --script-arg tree `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/probe_independent.py" --script-arg contract `
  --case-id delta_f_compact --case-id delta_f_legacy_red --case-id tree_contract --case-id contract_codefacts `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/runs/<utc>_FINAL_A"
```

---

## 2. Δ100 独立数字与构成

### 2.1 compact（GREEN 判据）

FINAL_A 6 轮样本（`delta_f_compact/stdout.log`）：

```
54.6440, 56.4523, 63.5913, 58.7875, 57.0933, 60.4970
sorted: 54.6440, 56.4523, 57.0933, 58.7875, 60.4970, 63.5913
median = (57.0933 + 58.7875) / 2 = 57.9404ms
```

| 轮 | elapsed | ingest | checkpoint | written_nodes | entries | verify |
|---|---|---|---|---|---|---|
| 0 | 54.6440 | 13.7001 | 40.9439 | 657 | 10000 | true |
| 1 | 56.4523 | 14.0272 | 42.4251 | 657 | 10000 | true |
| 2 | 63.5913 | 14.1443 | 49.4470 | 657 | 10000 | true |
| 3 | 58.7875 | 14.2559 | 44.5316 | 657 | 10000 | true |
| 4 | 57.0933 | 13.5455 | 43.5478 | 657 | 10000 | true |
| 5 | 60.4970 | 15.2695 | 45.2275 | 657 | 10000 | true |

- **中位 57.9404ms**；构成：checkpoint 40.94–49.45ms（单轮 74.8–77.8%）+ ingest 13.55–15.27ms。
- 三次独立复跑的中位：**57.83 / 74.54 / 57.94ms**（区间 57.8–74.5）→ 全部 >50ms。
- 器械自检全 true：`processed=100`×6、`written_nodes=657>0`、`entries=10000`、`verify_ok=true`（每轮）、baseline checkpoint seq=1、root 非空。
- 与 L3 对照：L3 55.40 / 60.05 / 66.56；L4 57.83 / 74.54 / 57.94。**同向，均红**；L4 本轮略高，归因于同机负载/调度噪声（checkpoint 段 40.9–49.4 vs L3 38.1–43.0）。

### 2.2 消融（`CUI_TREE_COMPACT=0`）

FINAL_A `delta_f_legacy_red`：`188.0088, 134.0253, 119.0317, 121.9627, 121.6913, 117.2900` → **median 121.827ms**；`written_nodes=1622`/轮。
同判据在 legacy 下 >50ms，`ablation_red_established=true` → **RED 已建立**（不是产品绿）。

| 模式 | 中位（FINAL_A） | 其他独立轮 | written_nodes/轮 |
|---|---|---|---|
| compact | 57.94ms | 57.83 / 74.54 | 657 |
| legacy | 121.83ms | 167.21 / 171.97 | 1622 |

压缩确实承重（≈2.1×–2.9×），但不足以跨过 50ms。

### 2.3 P / F 双口径

- P（storage：100 change ingest + `journal.fsync()`）：**15.6588ms**（14.60–17.20）→ ≤50 ✅。
- F（full runtime：100 change + checkpoint）：57.94ms → >50 ❌。
- **不得以 P 绿覆盖 F 红**。

---

## 3. 其余独立证据

| 项 | 独立结果 | 证据 |
|---|---|---|
| 1e4 baseline | 3.1423s；重开 state=ready、tree_entries=10000、reverse=10000、last_seq=1、root 一致、verify_ok=true | FINAL_B `baseline_1e4` |
| 读回 N/N/N | 10000 / 10000 / 10000 | 同上 |
| 崩溃（真 kill） | writer PID 416（kill 前 alive、kill 后 not alive）；journal events=1000；`integrity_check=ok`；新进程重开 tree=1000/reverse=1000/last_seq=1/root 与 confirmed 一致/state=ready | FINAL_B `crash_green` |
| tree 契约 | 33/33 true：build/apply 同 root；compact/legacy 各自 verify+proof；shallow leaf（proof depth 3）；1-entry 回退（proof depth 13）；GC 控制臂不 abort（tombstoned/swept 0）+ 删可达 internal → `CUI-E-226` abort；缺节点 verify 红 + get `CUI-E-202`；错节点 get `CUI-E-230`；篡改 proof / 错 path / 错 entry 全 `ok=false`；legacy 树被 compact 更新后 entries/verify/proof 全通过 | FINAL_A `tree_contract` |
| f38 | `103 passed, 37 subtests passed in 8.46s`（exit 0） | FINAL_B `f38_regression` |
| **缺段反例** | 删除一条 `reverse_delta_segment` 后重开：`CUI-E-302 journal seq gap`（显式失败，未静默报 N/N） | FINAL_B `baseline_1e4` → `tamper` |
| **children_map 缓存** | `rg` 全仓仅 4 处读调用；`_update_hamt` 在写前 `dict(old_children)` 拷贝；运行期同一 delta 重放两次 root 相同、`diff` 两次字节相同 | FINAL_A `tree_contract`（`reapply_same_update_same_root` / `diff_stable_repeat`） |

---

## 4. 代码事实（逐项核对）

| # | 事实 | 结论 | 证据 |
|---|---|---|---|
| 1 | shard==1 保 full-depth；shard≥2 压缩；≥2 且 13 槽全碰撞写 `CollisionBucket`（depth 13） | 已证 | `tree.py:944`（`compact=len(records)>=2`）、`:606`、`:609-618` |
| 2 | build 与 apply 对同一 entry 集产同一 root | 已证 | `tree.py:598-632`、`:707-773`；独立运行 `compact_build_apply_same_root=true` |
| 3 | 更新后 shard 降为 1 → full-depth 重建 | 已证 | `tree.py:1079-1080`、`_rebuild_single_full_depth:848`；独立 proof depth 13 |
| 4 | `CUI_TREE_COMPACT` 默认 on；`0/legacy/false/off/no` = legacy；**每次 build/apply 调用读取**（非模块加载期常量） | 已证 | `tree.py:50-64`、调用点 `:815`/`:944`；独立 `compact_default_on/compact_flag_off/legacy` |
| 5 | 节点 LRU 默认 **16384**（`CUI_TREE_NODE_CACHE`，0=off），命中仍校验 `expected_types` | 已证 | `tree.py:46`、`:67-77`、`:319-358`；独立 `node_cache_default_16384` |
| 6 | 读/verify/proof 变量深度：leaf 任意 depth（≤13）；bucket 必须 13；internal depth==遍历 depth；proof 头 `(d,d)`，verify 接受 `d==level_count≤13` | 已证 | `_hamt_get:775`、`verify.walk_hamt:1363`、`proof_generate:1740`、`_proof_verify:1935`；独立 shallow depth 3 / legacy 13 |
| 7 | checkpoint 合并提交：durable 下 `publish(sync=False)` → reverse 追加（`sync=False`）→ 单次 `journal.fsync()`；publish_checkpoint_marker 仍默认 `sync=True`；legacy 旧时序 | 已证 | `runtime.py:966-986`、`checkpoint.py:188-348`、marker `runtime.py:1050`（未传 sync → 默认 True） |
| 8 | **op 帧提交数**：durable checkpoint 期间 3 次 commit（`op.started` sync=True + 合并 `journal.fsync` + `op.finished` sync=True）；legacy 同一 checkpoint ≈410 次（节点逐写） | 已证 | `runtime.py:430`、`:868`、`:986`；独立 `durable_checkpoint_commits=3` / `legacy=410` |
| 9 | `put_node` durable 批量缓冲（256 行/`_commit_pending`），flush 前分块 `SELECT oid,stored`；同 oid 同字节 dedup、异字节 `CUI-E-230`；`get/stat/all_oids/object_for_content` 读己之写 | 已证 | `storage.py:304-369`、`:657-753`、`:824-842`；独立 `put_node_dedup/e230/read_own_write` |
| 10 | `content_oid` 仍 `sha256(raw)`（不是节点 `oid`）；`object_oid` 列对节点置 `key_oid` | 已证 | `hash.py:128-132`、`storage.py:662-665`；独立 `put_node_content_oid_is_sha256` |
| 11 | cbor dict str-key 快速路径与旧路径**逐字节等价**；`Leaf` 缓存 entry CBOR；`Internal.children_map()` 缓存 | 已证 | `cbor.py:106-144`、`nodes.py:252/266/358`；独立 300 随机嵌套值 + leaf/internal `to_map` 对拍 **0 mismatch** |
| 12 | `Leaf.from_normalized` 仅供内部已规范化输入；公共 `Leaf(...)` 仍校验 path/entry | 已证 | `nodes.py:269-282`；`tree.py:_write_leaf:363-373`；独立 `leaf_constructor_rejects_unnormalized=true` + `build_normalizes_external_input=true` |
| 13 | 测试文件未改 | 已证 | 4 个目标测试 + 全部 `tests/*.py` mtime 2026-11-04/05（早于 WP-09 全部编辑 2026-11-14 04:12+）；`tests/` 内 `wp09/CUI_TREE_COMPACT/from_normalized` 命中 0（唯一 `children_map` 为既有断言） |
| 14 | `cui/api.py` 未改 | 已证 | mtime 2026-11-13 13:18，早于所有 WP-09 产品编辑 |
| 15 | HTM1 未改 | 倾向未改 | 仓内 HTM1 仅 `test_reports/f37/.../exp3/adapters/htm1.py`（mtime 2026-11-13），不在 WP-09 写面 |
| 16 | `public/**` 未改 | **倾向未改 / 当前不可判定（策略拦截）** | 本会话 bash 对 `public/**` 被策略拒绝（无法取 mtime）；但 `public/` 下无任何 CUI/tree 契约（仅 anchor/governance/ide/blackbox/undo/subagent），WP-09 变更档 `related_files` 与三叶写面均不含 `public/` |

**文档漂移（非产品缺陷，登记）：**

1. `GROUP_CONTRACT §3.1` 写 LRU 默认 **4096**，代码为 **16384**（任务约定与代码均为 16384；契约文本陈旧）。
2. L3 `RUNBOOK §5-1` 称 flag 在**模块加载期**读取；代码为**每次 build/apply 调用**读取（`_compact_enabled()`），仅节点缓存容量在 `RootTree.__init__` 读取。L3 用独立进程跑两模式因此不受影响；本叶在单进程内翻 flag 也成功复现 compact↔legacy。

---

## 5. L3 证据审查（不采信自述）

| 审查点 | 结果 |
|---|---|
| 是否把红写成绿 | **否**。`RESULTS.md` 明确 `median 55.40 > 50`、`can_close_wp09=false`；原始 `stdout.log` 复算中位 = 55.4012，与报告逐字一致 |
| 原始数字与汇总一致性 | 已复算：compact 6 样本重算 55.4012 = 报告；legacy 6 样本重算 191.243 = 报告；f38 原文 `103 passed, 37 subtests passed`；tree 父 17/17 true |
| 是否改测试 / 阈值 | **否**。测试 mtime 早于 WP-09；probe 阈值仍为 `DELTA_DEADLINE_MS=50.0`、f38 期望 103/37、case 墙 110s |
| 是否用无标定窗口 | **否**。RUNBOOK §4 给出 50ms 来源（变更档冻结值 + WP-02 原型 3.06ms×≈16 安全系数）、110s = 120−10、f38 90s ≈3–4× 实测；中位统计量有明确抗噪理由 |
| D-T2 处理 | 如实登记（f38 Popen 缺 `cwd` → UNDECIDABLE，修 instrumentation `cwd`，未改断言）；其两轮 final 证据未混用 |
| 证据完整性 | 每 case 九件套齐全；A2/B 证据目录保留；被取代 A 轮单列 `ATTEMPT_NOTE.md` |
| 潜在弱点 | ① Δ100 波动 55.4–66.6 未取最优（诚实）；② legacy case 101–110s 主体是探针全树 verify（已在计时窗口外，已披露）；③ `RUNBOOK` flag 读取时机描述不准（见 §4 漂移 2） |

---

## 6. 与 50ms 的差距与可选裁决（不自行放宽）

- 差距：独立中位 **57.94ms**，**+7.94ms（+15.9%）**；三次独立轮区间 **57.8–74.5ms**。
- 构成：checkpoint **40.94–49.45ms**（74.8–77.8%）+ ingest **13.55–15.27ms**；P 已 15.66ms。
- 可选路径（交 GL-A / 人类裁决）：
  1. **契约级**：接受暖态 / checkpoint-only 口径（本轮 checkpoint-only 40.9–49.4ms 可 ≤50），需契约变更 + 人类授权，且与「100 change + checkpoint」字面口径不同；
  2. **格式/几何级**：进一步减少写放大（internal 批量/合并写、减少 shard 数或 `SHARD_MERKLE_DEPTH`），触碰 root 几何/格式与 f38 兼容边界，风险高；
  3. **重基线阈值**：把 WP-09 字面门槛 50ms 改为其它值（如 80ms），需人类裁决并推翻变更档/GROUP_CONTRACT 冻结值；
  4. **维持现状记红**：接受 57.8–74.5ms 为当前现状，待后续批次。
- 本叶**不自行放宽**任何门槛，也不把 P 绿写成 F 绿。

---

## 7. 四值汇总与残差

**已证**：消融 RED、P、baseline+读回、崩溃恢复、tree 契约、f38、put_node/cbor/nodes/checkpoint 代码事实、测试/api 未改、children_map 只读、反例显式失败。
**证伪**：Δ100 compact ≤50ms（独立 57.94ms，区间 57.8–74.5）。
**当前不可判定**：`public/**` 的 mtime（bash 策略拦截；仅有结构性/写面证据支持“倾向未改”）。
**BLOCKED**：无（`runs/…024414Z_A` 为审批门 BLOCKED，已保留但不作证据；FINAL 轮无 BLOCKED）。

残差：
1. `public/**` mtime 未机验（策略拦截），见 §4-16；
2. GROUP_CONTRACT LRU 默认值文本漂移（4096 vs 16384）；
3. RUNBOOK flag 读取时机描述漂移（不影响证据）；
4. 本叶未测旧库跨版本升级的“未触达 shard 仍 full-depth”长期形态（GROUP_CONTRACT §6 已声明不承诺一次性 compact；tree 契约只覆盖 legacy 树被 compact 更新的单次用例）。

---

## 8. 证据索引

```
verify/
  VERIFY_REPORT.md                     # 本报告
  probe_independent.py                 # 自写独立探针（公开 API + RootTree 契约）
  runs/20261115T025226Z_FINAL_A/       # delta_f_compact(FAIL=产品红) / legacy(RED) / tree / contract
  runs/20261115T025306Z_FINAL_B/       # persistence / crash / baseline / f38
  runs/20261115T024414Z_A/             # 保留：审批门 BLOCKED（0 spawn）
  runs/20261115T024422Z_A2/ …          # 保留：早期轮（非最终）
  runs/20261115T024928Z_A3/ …
  runs/20261115T025020Z_B2/ …
```

关键原始字段（FINAL）：

- compact：`verify/runs/20261115T025226Z_FINAL_A/delta_f_compact/stdout.log` → `median_ms=57.9404`、`samples_ms=[54.644,56.4523,63.5913,58.7875,57.0933,60.497]`、`machinery` 全 true。
- legacy：`…/delta_f_legacy_red/stdout.log` → `median_ms=121.827`、`ablation_red_established=true`。
- P：`verify/runs/20261115T025306Z_FINAL_B/delta_persistence/stdout.log` → `median_ms=15.6588`。
- 崩溃：`…/crash_green/stdout.log` → `integrity_check=ok`、`journal_events=1000`、`reopen.tree_entries=1000`、`last_seq=1`。
- baseline：`…/baseline_1e4/stdout.log` → `elapsed_s=3.1423`、`reopen` 10000/10000/10000、`tamper.attach_error=CUI-E-302`。
- f38：`…/f38_regression/stdout.log` → `103 passed, 37 subtests passed in 8.46s`。
- tree：`…/tree_contract/stdout.log` → 33/33 checks true。
- contract：`…/contract_codefacts/stdout.log` → `durable_checkpoint_commits=3`、`legacy=410`、`cbor_mismatches=0`。

---

## 9. 交接（三段）

- **(1) 工程过程**：读组契约/变更档 → 读产品代码（tree/checkpoint/runtime/cbor/nodes/storage/hash/journal/api）→ 读 L3 证据并复算 → 写独立探针并 smoke → F40 多轮（A/A2/A3/FINAL_A、B/B2/FINAL_B）→ 反例与缓存/代码事实核验。
- **(2) 交接状态**：**未闭合**；核心判据 Δ100 字面红（57.94ms）。证据齐备；`public/**` mtime 为唯一“当前不可判定”项。无嵌套 subagent（未嵌套）。
- **(3) 最终结果**：见 §0 结论表；`can_close_wp09=false`（独立复核，与 L3 同向）。下一步 = GL-A / 人类在 §6 四条路径中裁决；任何改门槛均需显式授权并留痕。
