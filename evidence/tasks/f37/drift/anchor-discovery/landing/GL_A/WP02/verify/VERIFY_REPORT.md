# GL-A / WP-02 · L4 独立核验报告（四值）

> 角色：L4 独立核验叶（general，叶）。**不采信 L1/L2/L3 自述与数字**；只读代码事实 + 独立复跑。
> 结论四值：**已证 / 证伪 / 当前不可判定 / BLOCKED**。本报告**不宣称 WP-02 闭合**；闭合归 GL-A 整合 + GN-004 + 人类 `[V]`。
> 执行入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）。证据根：`verify/runs/**`（九件套齐全，见 §2）。
> 独立探针：`verify/probe_independent.py`（只用 `cui.api.create_runtime` 公开入口 + `sqlite3` 直查；未 import/复用 L1/L2/L3 探针；未以 L3 证据为 oracle）。
> 强制召回：G0-zero-mask-meta-discipline-ritual（leaf）+ popper-sword-coding（对抗性验证）已显式加载。

---

## 0. 结论总表

| # | 核验项 | 结论 | 独立证据 |
|---|---|---|---|
| 0.1 | durable：WAL + `synchronous=NORMAL` + 批提交（只计 journal append）+ 缓存 seq/offset + `fsync`/`close` 提交 | **已证** | 代码 `storage.py:175-186,214-220,277-316,318-331,422-433,222-240`；运行期 `contract`：3 append→0 commit、CAS→0 commit、`fsync`→1 commit |
| 0.2 | legacy：`synchronous=FULL` + 逐对象 commit | **已证** | 代码 `storage.py:187-190,392-397,473-483,518-531,566-603`；`contract`：3 append→3 commit、CAS→4 |
| 0.3 | `put_node` INSERT-first 且保留 `CUI-E-230` | **已证** | 代码 `storage.py:578-619`；`contract`：首次 `dedup=false`、二次 `dedup=true`、同 oid 改字节→`CUI-E-230` |
| 0.4 | 幂等 / seq / truncate / 只读语义保持 | **已证** | 代码 `storage.py:360-380,435-450,158-174,247-251`；`contract`：同 key 同 seq、异 payload→`CUI-E-303`、truncate 后 seq 回退并重放、read-only 写→`CUI-E-400` |
| 0.5 | reverse 小载荷仍写旧单帧格式 | **已证** | 代码 `runtime.py:1163-1174`；`smallframe`：`single_frame=true`、`segment_count=0`、恢复 50/50 |
| 0.6 | reverse >阈值分段 + 清单（`kind="reverse_delta"` + `checkpoint_*` 兼容） | **已证** | 代码 `runtime.py:1175-1187,1189-1226,1228-1307`；`baseline/reverse`：9 段、清单 9 段/10000 记录、`checkpoint_root/seq/manifest_oid/coverage` 保留；`api.py:575-649` 兼容 |
| 0.7 | 段 ≤ 256KB | **已证** | `reverse`：max canonical payload **261,797** ≤ 262,144；`longpath`：**261,233** |
| 0.8 | 清单 ≤ 256KB（长路径） | **已证** | `longpath`（路径 1,261 字符）：清单 **164,072** ≤ 262,144；`paths` 截断到 128、`paths_count=2000`、`paths_digest` 与段记录重建一致 |
| 0.9 | 每帧 ≤ 1MB | **已证（durable）** | `baseline`：max stored frame **361,982**；`longpath`：**496,933**；均 ≤1,048,576。legacy sqlite 无帧守卫见 §6-R1 |
| 0.10 | 恢复同时支持单帧与段+清单 | **已证** | `smallframe`（单帧）+ `baseline/reverse`（段+清单）重开均 N/N |
| 0.11 | 段帧不驻留（Journal 长驻集） | **已证（长驻）** | 重开 `journal_records=10003` vs sqlite `journal_rows=10012`，差值 9 = 段数；代码 `journal.py:32,297-303,327-385`。瞬时 replay 列表仍物化全部行，见 §6-R4 |
| 0.12 | `cui/api.py` 零改动 | **当前不可判定（证据倾向未改）** | mtime `2026-11-13 13:18:56` < 三产品文件编辑（00:32–01:00）；内容扫描 `reverse_delta_segment=0 / segmented=0 / CUI_DURABLE=0`；`_restore_publisher_from_journal` 只用 manifest 保留字段。无 git 基线，无法证明逐字节同一 |
| 0.13 | `public/**` 零改动 | **当前不可判定（证据倾向未改）** | `public/**` 最新 mtime `2026-11-14 00:12:59`（WP-01 契约），早于 WP-02 产品编辑窗口；00:20 之后无任何 public 文件变化。无 git 基线 |
| 0.14 | HTM1 零改动（WP-02 视角） | **已证（WP-02 未写）** | HTM1 索引属 WP-03（未开始）；`u0_anchor_d2.py` mtime `00:34:38` 但文件头自述 **WP-04**（W2 并行），非 WP-02，见 §6-R7 |
| 1.1 | 1e4 baseline（durable sqlite，单 checkpoint）≤30s | **已证** | `baseline_v2`：**14.3813s**（ingest 2.5568 + checkpoint 11.8245）；另有 13.37/17.46 两次同判据通过 |
| 1.2 | 无 `CUI-E-204` | **已证** | durable 全程无异常；`red204` 反证其非恒真 |
| 1.3 | 读回 journal/tree/reverse = N/N；重开 ready/seq/root 一致 | **已证** | `baseline_v2` 重开：events **10000**、tree **10000**、reverse **10000**、`state=ready`、`last_seq=1`、`last_root=24e88dcf…902a09` 与 ref 一致 |
| 2.1 | reverse 段：段数≥2、每段 payload ≤256KB、帧 ≤1MB、清单段数/记录数一致、恢复 N/N | **已证** | `reverse_v2`：9 段、段字节 `[261797×8, 166425]`、清单 9/10000、digest 全 ok、恢复 10000/10000、`iter_reverse_segments` 9 段 |
| 3.1 | 崩溃恢复：真子进程 kill→新进程重开；confirmed 0 丢失、非静默 seq=0、`integrity_check=ok` | **已证** | `crash`：confirmed **1000**、events **1000**、tree/reverse **1000**、`last_seq=1`、root 逐字一致、`integrity_check=ok`、PID **31996** 一致且已退出 |
| 4.1 | Δ100 双口径原样报数 | **已证（报数）** | P（100 change ingest + `journal.fsync()`）= **38.0473ms**（≤50ms）；F（100 change + `checkpoint()`）= **531.6346ms**（>50ms）。未改维度/门槛 |
| 5.1 | 红先证（≥1） | **已证** | `red204`：legacy + memory N=4000 → **`CUI-E-204`**，失败后 reverse 帧 0；`reverse` 半段篡改→**`CUI-E-302`**（非 N/N） |
| 6.1 | 对抗：未提交缓冲被静默当已确认 | **未发现（已构造验证）** | `crash_unconfirmed`：accepted 100、kill 后 events **0**、`last_seq=0`、`not_ready=true`；缓冲丢失且未被当确认 |
| 6.2 | 对抗：半段/缺段仍返回 N/N | **未发现（已构造验证）** | `reverse` 删 1 段→重开 `CUI-E-302`（显式失败），`fooled_n_of_n=false` |

> 四值口径：**已证** = 代码事实 + 独立运行证据同时成立；**当前不可判定** = 观测面/基线不足（如无 git 基线）；**证伪** = 反证据成立；**BLOCKED** = 前置/资源不满足。本报告**无 BLOCKED**（资源门全程 pass）。

---

## 1. 代码事实核对（file:line）

### 1.1 durable / legacy（`cui/adapters/sqlite/storage.py`）

| 事实 | 证据 |
|---|---|
| durable 打开：WAL + `synchronous=NORMAL` + `wal_autocheckpoint=0` + `cache_size=-65536` + `temp_store=MEMORY` | `storage.py:175-186` |
| durable 打开即 `BEGIN` + 一次性 `_load_cache()` | `:214-220`，缓存加载 `:318-331` |
| 批量边界：**只有 journal append 计数**；达到 `CUI_DURABLE_BATCH` 才 `COMMIT+BEGIN` | `:308-316`（`_note_append`）→ `:277-294`（`_commit_pending`） |
| CAS/tree/checkpoint/root 写 durable 下**不触发提交** | `:296-306`（`_note_write` 在 durable 下空操作）；`put` `:559-575`、`publish_checkpoint` `:470-486`、`write_root` `:516-534` 均无 `with conn:` 分支 |
| `fsync_journal` = durable 提交并重开事务；legacy = `commit()` | `:422-433` |
| `close` = durable 提交 + 关闭；legacy `commit()` + 关闭 | `:222-240` |
| append 用缓存算 offset/seq/prev_hash，不再逐次 SELECT | `:346-405`（durable 分支 `:349-353,385,400-403`） |
| `truncate_journal` 后 durable 重载缓存 | `:435-450`（`:448-449`） |
| legacy：`synchronous=FULL` | `:187-190` |
| legacy：逐对象 `with conn:`（append/put/put_node/publish_checkpoint/write_root/tombstone/sweep/lease） | `:392-397,566-572,597-603,473-483,518-531,657-668,687-694,703-713` |
| legacy append 每次重读 `seq/offset` | `:334-344`（`_last_seq_and_hash`/`_next_offset`），durable 不走此路径 |
| `put_node` INSERT-first；`IntegrityError`→SELECT+字节比较→`CUI-E-230` | `:578-619`（E-230 在 `:614`） |
| 幂等查询 + 索引 | `:360-376`；`CREATE INDEX ... journal_idem` `:103` |
| seq 连续性（`<=` 冲突 / `>` 缺口） | `:356-380` |
| 只读：`mode=ro` + `query_only`；写守卫 `CUI-E-400` | `:158-174,247-251` |

> 说明：`write_root` legacy 分支 `with conn:` 之后还有一次 `conn.commit()`（`:531`），为空提交，无副作用。

### 1.2 journal（`cui/core/journal.py`）

| 事实 | 证据 |
|---|---|
| 帧硬上限 1MB（`encode_frame`），**sqlite 适配器不调用它** | `journal.py:25,77-80`；`storage.py:346-405` 仅 INSERT |
| 段帧不进入长驻/幂等索引集合 | `journal.py:32`（`NON_RETAINED_KINDS`）、`:297-303`（recover 跳过）、`:327-385`（`retain=False`） |
| 恢复校验 seq/prev_hash/hash 链 | `:245-317` |

### 1.3 runtime（`cui/core/runtime.py`）

| 事实 | 证据 |
|---|---|
| core 直接读 env（不 import adapters）；模式非法→durable；段大小 clamp `[4096,1MB)` | `:56-86` |
| `ingest` durable 下 `sync=False`（受理≠持久） | `:868`（`sync=durable_mode()=="legacy"`） |
| `checkpoint()` 持久边界：publish + root + journal + reverse 清单同一事务；reverse 清单 `sync=True` 提交 | `:909-983` → `:1120-1187`（`:1173` 单帧 sync；`:1187` 清单 sync） |
| 小载荷单帧旧格式（`payload.reverse`） | `:1163-1174` |
| 分段：`reverse_delta_segment`（sync=False, retain=False）+ 一条 `kind="reverse_delta"` 清单 | `:1228-1307`（段）、`:1175-1187`（清单） |
| 清单保留 `checkpoint_root/seq/manifest_oid/coverage`；`paths` ≤256 + `paths_count`/`paths_digest`；超限继续减半；仍超→`CUI-E-204` | `:1189-1226` |
| 恢复同时支持旧单帧与段+清单；清单齐全且每段 digest 通过才组装；缺段/缺记录记 issue 并跳过 | `:1330-1477`（`:1456-1472`） |
| 流式段迭代（不构造超大单帧） | `:1486-1634` |
| 段帧未驻留的实测：重开 `journal_records=10003`（10000 events + 2 op + 1 manifest），sqlite rows=10012（含 9 段） | `baseline_v2` stdout；`journal.py:32,297-303` |

### 1.4 `cui/api.py` 兼容性（只读核对，未改动）

| 事实 | 证据 |
|---|---|
| `_restore_publisher_from_journal` 只取 `kind="reverse_delta"` 且带 `checkpoint_seq/checkpoint_root` 的帧；用 `checkpoint_manifest_oid`/`checkpoint_coverage` | `api.py:584-649` |
| 分段清单沿用 `kind="reverse_delta"` 并保留上述字段 ⇒ head 重建无需改 api | `runtime.py:1176-1187`；`api.py:594-623` |
| api 中无 `reverse_delta_segment` / `segmented` / `CUI_DURABLE` 引用 | 内容扫描计数 0/0/0 |
| api mtime `2026-11-13 13:18:56`（早于三产品文件编辑） | 文件系统事实；sha256 `f8d369ab…2d81` |

### 1.5 public / HTM1

- `public/**` 最新 mtime `2026-11-14 00:12:59`（`public/schema/anchor/*` 与 CHANGELOG = WP-01 契约门产物）；`00:20` 之后无 public 文件变化；三产品文件编辑为 `00:32–01:00` ⇒ WP-02 未在编辑窗口内写 public。
- HTM1 索引实现属 WP-03（未开始）。`modules/模块0_核适配层/u0_anchor_d2.py`（含 HTM1 字样）mtime `2026-11-14 00:34:38`，文件头自述 **“HTM1 D2 boundary (f37 anchor discovery, WP-04)”** ⇒ 并行 WP-04（W2），不是 WP-02 写面。`u0_hsg_signal.py` mtime `2026-11-11 21:01:53`，未动。

---

## 2. 独立复跑（F40 唯一入口）

### 2.1 证据目录与轮次

| 轮 | run dir（`verify/runs/`） | case | 适配器状态 | wall |
|---|---|---|---|---|
| baseline（最终） | `20261113T174500Z_baseline_v2` | `baseline_1e4` | **PASS** | 37.611s |
| reverse（最终） | `20261113T174600Z_reverse_v2` | `reverse_segment_1e4` | **PASS** | 44.991s |
| longpath | `20261113T174400Z_longpath` | `longpath_manifest` | **PASS** | 22.069s |
| smallframe | `20261113T174700Z_smallframe` | `small_single_frame` | **PASS** | 0.543s |
| contract | `20261113T174900Z_contract_v2` | `storage_contract` | **PASS** | 0.532s |
| delta | `20261113T173900Z_delta` | `delta_100` | **PASS**（仅报数） | 18.336s |
| red204 | `20261113T174000Z_red204` | `legacy_red_204` | **PASS**（RED 已建立） | 4.717s |
| crash | `20261113T174100Z_crash` | `crash_recovery` | **PASS** | 7.959s |
| crash-unconfirmed | `20261113T174200Z_crash_unconfirmed` | `crash_unconfirmed_buffer` | **PASS** | 1.081s |

- 每 case 均落九件套（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`），`orphans=[]`，`wall_violation=false`，`wall_limit=120s`。
- 前置资源门全程通过（`avail` 最低 **7,460MB** ≥ 6,144MB；探针 RSS 峰值 **194.1MB** < 1GB）。子进程均 `CREATE_NO_WINDOW`。
- **测试器械自缺陷（D-T2）留存**：`20261113T174800Z_contract` 首跑因探针误用 `CasPut.idempotent`（实际字段 `dedup`）→ FAIL；修正后 `_v2` PASS。该 FAIL **不是产品红**，按测试缺陷纪律登记并保留原样。

### 2.2 关键实测（原文数字）

**baseline_v2**：`elapsed=14.3813s`（ingest 2.5568 + checkpoint 11.8245）；journal rows 10012 / events 10000 / max frame 361,982B；reverse `segmented=true`、9 段、`records_total=10000`、`max_segment_payload=261,797`、清单 24,067B / `paths=256` / `paths_count=10000` / `paths_digest_ok=true`；重开 `state=ready`、`last_seq=1`、`last_root=24e88dcf…902a09`、journal/tree/reverse = 10000/10000/10000。

**reverse_v2**：段字节 `[261797×8, 166425]`、stored frame max 361,982、清单 24,068B、digest 全 ok、`iter_yields=9`、恢复 10000/10000；篡改删段→`CUI-E-302: journal seq gap`、`fooled_n_of_n=false`。

**longpath**（路径 1,261 字符，N=2000）：11 段、max payload 261,233、max stored frame 496,933、清单 **164,072B**、`paths` 截断至 **128**、`paths_count=2000`、`paths_digest_ok=true`、恢复 2000/2000。

**smallframe**（N=50）：`single_frame=true`、`segment_count=0`、恢复 50/50。

**contract**：durable commits `0 → 0 → 1`（3 append→CAS→fsync）；legacy commits `0 → 3 → 4`；`put_node` 首次 `dedup=false`、二次 `true`、改字节→`CUI-E-230`；同 key 同 seq、异 payload→`CUI-E-303`；truncate `5→4`、重放回 `5`；read-only `true` 且写→`CUI-E-400`。

**delta**：P `p_total_ms=38.0473`（ingest 36.9304 + fsync 1.1169，`p_event_delta=100`）；F `f_total_ms=531.6346`（ingest 41.8478 + checkpoint 489.7868，`f_event_delta=100`）。`judgement_policy=record_only__report_both_dimensions_verbatim`。

**crash**：confirmed 1000 / seq 1 / root `bb2a3964…ec69f2` / pid **31996**；kill `exited=true`、`alive_after=false`、`returncode=1`、`kill_wait=0.011s`；verifier：events **1000**、tree **1000**、reverse **1000**、`last_seq=1`、`last_root` 逐字一致、`integrity_check=ok`。

**crash_unconfirmed**：accepted 100、`checkpointed=false`；kill 后 events **0**、`last_seq=0`、`last_root=null`、`manifest_status=undecidable`、`not_ready=true`、`integrity_check=ok`。缓冲丢失且**未**被报告为已确认。

### 2.3 复算命令（可直接重跑）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/verify/probe_independent.py" `
  --script-arg --case --script-arg baseline --case-id baseline_1e4 `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" --evidence-dir "<...>/verify/runs/<新目录>"

# 其余 case 同法替换 --case：reverse / smallframe / longpath / delta / red204 / crash / crash_unconfirmed / contract
#   longpath 追加：--script-arg --n --script-arg 2000
#   red204   追加：--script-arg --n --script-arg 4000
#   crash    追加：--script-arg --n --script-arg 1000
#   crash_unconfirmed 追加：--script-arg --n --script-arg 100
```

---

## 3. 与 L3 数字的对照（差异即差异，不改写）

| 项 | L3（`evidence/RESULTS.md`） | L4（本报告） | 差异 |
|---|---|---|---|
| 1e4 baseline | 13.1499s（ingest 2.9016 / ckpt 10.2484） | 14.3813s（2.5568 / 11.8245） | +1.23s（+9.4%）；另两跑 13.37s、17.46s ⇒ 负载敏感 |
| baseline 段数 | 9 | 9 | 同 |
| max segment payload | 261,945 | 261,797 | −148B |
| max stored frame | 360,738 | 361,982 | +1,244B |
| 重开 journal/tree/reverse | 10000/10000/10000 | 10000/10000/10000 | 同 |
| Δ100 P（ingest+fsync） | 30.0732ms | **38.0473ms** | +7.97ms（同向 ≤50ms） |
| Δ100 F（ingest+checkpoint） | 322.5397ms | **531.6346ms** | +209.1ms（**1.65×**，见下） |
| Δ100 字面判据 | **FAIL**（387.0162 / 322.5397 >50ms） | **FAIL**（F=531.63ms >50ms） | **结论同向：F 红** |
| crash confirmed/events | 1000/1000 | 1000/1000 | 同 |
| crash integrity | ok | ok | 同 |
| legacy 204（memory N=4000） | `CUI-E-204` | `CUI-E-204` | 同 |

**F 差异归因（不改判）**：L3 的 `probe_delta.py` 对 change 事件只给 `data`、**不给 `before`**；`runtime._build_reverse` 对无 `before`/`before_oid` 的 change 直接**不生成 reverse 项**（`runtime.py:1079-1117`），因此其 F 的 reverse 为空、也无 `before` 镜像 CAS put。本叶 F 给 100 条 change 都带 `before`（2KB），F 里的 checkpoint 额外包含 100 次 CAS put + reverse 映射 ⇒ 531.63ms。**两者都 >50ms，F 维度红不变**；但 L3 的 322.54ms 是“无 before 镜像”的下界，不是完整 change checkpoint 的成本。归属/口径裁决仍归 GL-A / GN-004 / 人类。

---

## 4. 对抗性检查

| 对抗目标 | 构造 | 结果 |
|---|---|---|
| 未提交缓冲被静默当成已确认 | durable batch=500；writer ingest 100（<500）→ 写 accepted 文件（accepted=100, checkpointed=false）→ 真 kill → 新进程重开 | events **0**、`last_seq=0`、`not_ready=true`；缓冲丢失且**未**被当确认 ⇒ **未发现假绿**。契约 §3.2「未提交缓冲可丢」成立 |
| 半段/缺段仍返回 N/N | 1e4 分段完成后，直接删 1 条 `reverse_delta_segment` 行 → 新 runtime 重开 | `attach` 显式抛 **`CUI-E-302`（journal seq gap）**；`fooled_n_of_n=false` ⇒ **未发现假绿**（读回判据对缺段敏感） |
| 判据是否恒真（红先证） | legacy + memory N=4000 大 reverse 单帧 | **`CUI-E-204`**、失败后 reverse 帧 0 ⇒「无 204 / 读回 N/N」判据非恒真 |
| 段 digest 是否恒真 | 篡改段 payload 字节会使 digest 不同 | L3 有 `digest_red_probe=true`；本叶用 `paths_digest` 由段记录重建比对（长路径 2000 条全部一致）+ 段 digest 全 ok，且删段被链校验拦截 |

> 未被构造成功的更强反例：构造“**合法 hash 链**但清单声明 N 段、实际只有 N-1 段”的段级半清单。直接改 sqlite 行会先触发 journal hash 链/seq 校验（`CUI-E-301/302`），无法到达 reverse 组装层；要绕过需重算整条链，代价与风险不成比例。登记为**未构造**，不据此报绿。

---

## 5. L3 `RESULTS.md` 审查

| 检查 | 结论 |
|---|---|
| 把 RED 写成 PASS？ | **未发现**。A 轮明确写「PASS 4 / FAIL 1」「A 轮不是全绿」；`crash_red`、`legacy_red_204`、`legacy_red_time` 均标 `RED_ESTABLISHED（非产品绿）` |
| 把 BLOCKED 写绿？ | **未发现**。preflight 拒绝轮原样保留（`BLOCKED:5 / 未 spawn`），随后带审批重跑并单列 |
| 无标定窗口？ | **部分存在**：`crash_green` 的 K1 上界 `journal_events ≤ n+100` 无标定依据（拍脑袋上界）；但下界 `≥n` 是强判据，且本叶用 `==n` 独立通过，故不影响“0 丢失”结论。其余窗口（30s/50ms）有变更档出处 |
| Δ100 口径处理 | **诚实**：F=322.54ms 判红、P=30.07ms 另列，明确「维度不同，裁决归主线程/GN-004，不由本叶改判」；未私自换维度 |
| 诚实边界 | **诚实且与本叶代码事实一致**：sqlite `append_journal` 无 1MB 帧守卫（`storage.py:346-405`）；B2 sqlite 写入 1,164,705B 单帧不抛 204 |
| 残余披露 | R-1..R-5 均列出；未把残余写成闭合 |

---

## 6. 发现的缺陷 / 风险

| # | 类型 | 内容 | 影响 | 建议 |
|---|---|---|---|---|
| **R1** | 契约执行缺口（非 WP-02 回归） | sqlite `append_journal` 只 INSERT，不调用 `journal.encode_frame`，**无 1MB 帧守卫**（`storage.py:346-405`）；legacy sqlite 可静默落 >1MB 单帧（L3 B2：1,164,705B） | durable 分段路径帧 ≤1MB（实测 361,982 / 496,933）；legacy 路径与 WP-02 前行为一致，但 §3.3「每帧必须 ≤1MB」在 sqlite 适配器层未被强制 | L1/GL-A 决定：补 sqlite 帧守卫，或在契约/变更档显式登记 sqlite 例外 |
| **R2** | 口径风险 | Δ100 的 F 维度对“change 是否带 before 镜像”敏感：L3 无 before（322.54ms），本叶带 before（531.63ms） | 两者均 >50ms ⇒ F 红不变；但 L3 的 F 是下界 | GL-A/GN-004/人类裁决口径；若改口径须回变更档 §4.1 走文档，不得静默切换 |
| **R3** | 测试窗口（D-T1） | L3 `crash_green` 上界 `n+100` 无标定依据 | 本叶 `==n` 已通过，实际行为更紧；不构成假绿 | 后续把上界改为由 batch/op 帧推导或 `==n` |
| **R4** | 内存残差 | “段帧不驻留”只对 `Journal._records` 成立（实测 10003 vs 10012）；`Journal.recover` 的 `list(replay_journal(0))` 与 `_recover_reverse_deltas` 的两次全扫仍**瞬时物化**全部段行 | 1e4 约几 MB 可接受；1e5 需评估（与 §9 残差一致） | WP-06/08 做流式 replay；本报告不宣称 1e5 内存已解 |
| **R5** | 边界未测 | `_append_reverse_segments._flush` 只校验 ≤1MB，不校验 ≤segment_bytes；单条记录 >256KB 时该段会 >256KB | Windows 路径上限（<32KB）下不可达，未测 | 若未来允许超长路径，补单记录拆分/拒绝 |
| **R6** | 低风险观察 | `Journal.recover` 的 `truncate_journal` 修复在 durable 下未显式 fsync，直到下一次提交 | 修复幂等（下次重开重做），不丢已提交数据 | 可在 recover 后显式提交；非阻塞 |
| **R7** | 归属提醒 | `modules/模块0_核适配层/u0_anchor_d2.py` mtime `2026-11-14 00:34:38` 落在 WP-02 墙钟窗口内，但文件头自述 WP-04；HTM1 索引属 WP-03 | 非 WP-02 写面 | GL-A 在跨支线对账时确认归属（本叶不判他支线） |

---

## 7. 是否建议进入 WP-05 / WP-06

**建议：暂不宣告 WP-02 闭合，也不在未裁决 Δ100 前把 WP-02 作为“已验收”输入交给 WP-05/06。**

- durable 持久核的机制面已独立核验：baseline（14.38s ≤30s）、无 204、读回 N/N、分段/清单/长路径、崩溃恢复（真 kill，0 丢失、`integrity_check=ok`）、legacy 回退、读写/幂等/truncate 语义均成立。
- 但 WP-02 验收条文包含 **Δ100 ≤50ms**；在字面 F 口径下为 **红（531.63ms，L3 亦红 322.54ms）**，且 R1（sqlite 帧守卫）与 R2（口径）未裁决。按四值纪律，**红不得写成绿**。
- 因此：**建议 GL-A 先就 R1/R2 与 Δ100 口径提交 GN-004 / 人类裁决**；若裁决为“P 口径（ingest+fsync）达标、F 口径另立后续 WP”，则应先按 rules-6 改变更档并留痕，再让 WP-05/06 以“WP-02 冻结持久化接口 + Δ100 残余已知”为前提进入；否则不建议进入。

---

## 8. 采信 / 不采信说明

| 对象 | 采信 | 说明 |
|---|---|---|
| L1/L2 自述（“已落地/加速/分段”） | **不采信** | 全部以代码 file:line + 本叶独立运行证据重判 |
| L3 `RESULTS.md` 的数字 | **不采信** | 本叶独立复跑；数字对照见 §3，差异原样列出 |
| L3 的探针作为判据 | **不使用** | 本叶自写 `probe_independent.py`，只用公开 API + sqlite3 |
| L3 的诚实边界（sqlite 无帧守卫） | **采信但已独立复核** | 以 `storage.py:346-405` 代码事实确认；未采信其 97s 的 B2 复跑（本叶未重跑），故只把“代码事实”作为证据 |
| L3 的 RED 集（204/时长） | **部分采信** | 本叶独立复现 memory 204；sqlite >1MB 单帧以代码事实 + L3 B2 原始字段为旁证，未独立复跑 |
| `cui/api.py` 零改动 | **当前不可判定** | 无 git 基线；mtime + 内容兼容为支持性证据，不冒充逐字节证明 |
| `public/**` 零改动 | **当前不可判定** | 同上；mtime 支持“WP-02 未写” |

---

## 9. 局限与未闭合项

1. 无 git 基线：`cui/api.py` / `public/**` 的“零改动”只能以 mtime + 内容兼容支持，不能作逐字节证明；已按“当前不可判定”登记。
2. sqlite legacy 大载荷 >1MB 的独立复跑未做：L3 B2 需 ~97s，逼近 120s case 墙；本叶以代码事实（无帧守卫）+ L3 原始字段为证据，不冒充独立复跑。
3. “合法 hash 链的半清单”反例未构造（见 §4）；不据此报绿。
4. `replay_journal(0)` 瞬时物化全部段行（R4）；1e5 内存未评估。
5. 本叶未测试多写者/并发（WP-07）、未测试 1e5（WP-06）、未测试 coverage 语义（WP-05）。

---

## 10. 写路径自证 + task_id

- **实际写入路径**（仅此）：
  - `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/verify/probe_independent.py`
  - `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/verify/VERIFY_REPORT.md`
  - `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/verify/runs/**`（13 个 run 目录，九件套）
  - `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/verify/__pycache__/**`（`py_compile` 产物）
- **未写**：产品代码（`modules/模块14_崔判官系统/cui/**` 的 mtime 在本叶执行前后未变：storage 01:00:58 / journal 00:32:04 / runtime 00:59:33 / api 13:18:56）、`public/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、`current-note.md`、L1/L2/L3 证据目录。
- **嵌套 task_id**：本叶**未再拉起任何 subagent**（未使用 `task` 工具），故无下级 `task_id` 可登记；本叶自身的 `task_id` 由**拉起方**从其 `task` 工具返回结果逐字捕获（本叶不可自证）。按 `rules-7-a §四`，请 GL-A 在组台账回填本叶真实 `task_id`。
- **不宣称 WP-02 闭合**；本报告只提交 L4 独立核验结论。

---

## 11. 证据索引（最终引用）

| 用途 | 路径 |
|---|---|
| 独立探针 | `verify/probe_independent.py` |
| baseline 最终 | `verify/runs/20261113T174500Z_baseline_v2/baseline_1e4/` |
| reverse 最终（含篡改） | `verify/runs/20261113T174600Z_reverse_v2/reverse_segment_1e4/` |
| 长路径清单 | `verify/runs/20261113T174400Z_longpath/longpath_manifest/` |
| 单帧旧格式 | `verify/runs/20261113T174700Z_smallframe/small_single_frame/` |
| 存储契约 | `verify/runs/20261113T174900Z_contract_v2/storage_contract/` |
| Δ100 双口径 | `verify/runs/20261113T173900Z_delta/delta_100/` |
| RED 204 | `verify/runs/20261113T174000Z_red204/legacy_red_204/` |
| 崩溃恢复 | `verify/runs/20261113T174100Z_crash/crash_recovery/` |
| 未提交缓冲对抗 | `verify/runs/20261113T174200Z_crash_unconfirmed/crash_unconfirmed_buffer/` |
| 器械自缺陷（D-T2，非产品红） | `verify/runs/20261113T174800Z_contract/storage_contract/` |
