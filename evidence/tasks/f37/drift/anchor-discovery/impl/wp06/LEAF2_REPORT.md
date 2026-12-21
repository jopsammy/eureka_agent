# WP-06 Leaf-2 报告（F40 探针 / 证据 / 红先证）

- 日期：2026-11-15（初版 + 一轮修复复验 + 二轮修复复验）
- 角色：WP-06 **Leaf-2**（general 探针叶；非产品实现者、非独立核验）
- 上游：`landing/GL_A/WP06/GL_A_WP06_GROUP_CONTRACT.md`（冻结）、`spec.md §13.2.5/§13.3.7 D6/I-7`、`topology.md §10.4`、`public/schema/anchor/{shard_manifest,injection_segment}.schema.json`（只读）、`cui/core/sharding.py`（只读）
- 性质：**探针证据报告，不是闭合声明**。不宣称 GN-004 / Leaf-3 / 整体闭合。
- 当前结论：初版 1 项 P1（发布竞态）已修复并复验 `fixed-verified`；二轮修复（跨进程 resume 真复用 / `read_shard` ok 去 items）已按原判据复验通过。**无遗留 P1**。

## 1. 交付物与写面

| 项 | 内容 |
|---|---|
| 探针 | `impl/wp06/probe_wp06.py`（`--phase all|baseline_1e4|baseline_1e5|resume|nonblocking|publish_faults|contracts|aggregate|f38|child_partial|child_half`） |
| 产物 | `impl/wp06/artifacts/*.json` + `summary.json`；`pre_fix/`（初版红证据快照）、`pre_reverify2/`（一轮复验快照，含当时 summary） |
| F40 证据（现行） | `runs/all_reverify2_locked`（all，PASS）、`runs/contracts_reverify2`（contracts 直校验复跑）、`runs/aggregate_reverify2`（summary）、`runs/f38`（f38，PASS） |
| 历史证据（保留） | `runs/all`、`runs/dev_all`（初版红）；`runs/all_reverify`、`runs/all_reverify_locked`（一轮复验） |
| 写面 | 仅 `impl/wp06/**`；**未改产品代码**（修复由 GL-A 完成，本叶只读确认）；未改 `public/**`、`.anchors/**`、`.eureka/**`、`.trae/**`、兄弟 WP 证据、根 `AGENTS.md`、`current_note.md` |

## 2. 六值状态

### 2.1 初版（修复前，`runs/all`，wall 19.3s，exit 1）

| phase | 状态 | 关键数字 |
|---|---|---|
| `baseline_1e4` | PASS | 0.271s；rows=unique=10000；dup=0 |
| `baseline_1e5` | PASS | 1.550s（≤5.0）；rows=unique=100000；dup=0 |
| `resume` | PASS | `resume_started_from=3`；A/B final=unique=10000；dup=0；半片 `not_ready(partial)` |
| `nonblocking` | **FAIL** | 延迟 PASS（ratio 1.106、379/300 次）；发布竞态 FAIL（§4） |
| `publish_faults` | PASS | 旧代回退 + 半片不冒充 |
| `contracts` | PASS | 30 manifest/五值/I-7（当时 ok 需剔 items 投影） |
| `aggregate` | PASS（汇总） | `overall=FAIL`，`findings=[WP06-PUBLISH-RACE(open)]` |
| `f38` | PASS | 103 passed + 37 subtests |

### 2.2 一轮复验（发布竞态修复后，`runs/all_reverify_locked`，case 38.7s / lock 39.4s）

全 phase PASS；`nonblocking` ratio 1.086、390/300 次、race **0/4**（紧读 101,876 / 18,272 次）；`WP06-PUBLISH-RACE → fixed-verified`。

### 2.3 二轮复验（本轮；`runs/all_reverify2_locked`，case 47.4s / lock 48.1s，exit 0）

| phase | 状态 | 关键数字 |
|---|---|---|
| `baseline_1e4` | **PASS** | 0.285s；items=unique=10000；dup=0；read_all 0.064s；DB 3.52MB；RSS 39.6MB |
| `baseline_1e5` | **PASS** | **1.530s（≤5.0）**；items=unique=100000；dup=0；read_all 0.486s；DB 34.05MB；RSS 130.6MB |
| `resume` | **PASS** | A：`resume_started_from=3`、**复用 3 片**（mtime/sha256/root_hash 全不变）；B：`resume_started_from_b=9`、**复用 9 片**、只重建半片；A/B final=unique=10000、dup=0；半片 `not_ready(partial)`→重建 `ok`；半片期间 `read_all` 仍读 9053 行 |
| `nonblocking` | **PASS** | ratio **1.585**；build 396 / idle 300 次；p95 17.8 / 11.2ms；max 27.5ms；span 1.935s；max gap 19.3ms；**race 0/4**（紧读 98,018 / 121,422 次 + `ShardReader` 397 次，构建全 complete，无 `CUI-E-920`） |
| `publish_faults` | **PASS** | `fallback_used=True`、旧代 1000 行逐 id 一致；半片 `not_ready(partial)`、`read_all` items 900>0、不判空；三路 not_ready/timeout/ok 互异 |
| `contracts` | **PASS** | 30 条 manifest 全 valid；五值 readiness 全 valid 且 required 集两两不同；**`read_shard` ok 原样（`{state,rows}`，无 items）直接过 schema**；I-7 双向与 schema 拒绝成立 |
| `aggregate` | **PASS**（汇总） | `overall=PASS`；`findings=[WP06-PUBLISH-RACE: fixed-verified, race 0/4]` |
| `f38` | **PASS**（沿用，未受本轮修复影响） | 103 passed + 37 subtests |

未出现 `BLOCKED / UNDECIDABLE / STALL / TIMEOUT`。

## 3. 分项证据（二轮复验）

### 3.1 baseline（`manifest_set.json` / `baseline_1e{4,5}.json`）
- 流式合成 AnchorRecord 风格行（`anchor_id/path/claim_type/status/source_state/body_hash`），1e5 不物化大文件；`shards=10`、`input_watermark={"q_event":1,"q_write":2}`。
- `sum(manifest.rows)==N`、`read_all().items` unique==N（1e4=10000；1e5=100000）、`duplicates==0`、10 片 complete；`manifest_set.json` 10 条条目、`sum_rows=100000`。
- `read_all` items 仍正确（items 只由 `read_all` 提供）：1e4/1e5 全量、旧代回退 1000、半片期 900。

### 3.2 resume 真复用（`resume_final_unique.json`，跨进程）
- 子 A：`child_partial` 构建 shard 0/1/2 后 `os._exit(7)`；父读 manifest：`complete=[hs:00,hs:01,hs:02]`、`hs:03=building`、`read_shard(hs:03)=not_ready(building)`。
- 父 A `resume=True`：复用 **3/3** complete 片；逐片 `mtime_ns` 不变、`size` 不变、`sha256(db)` 不变、且等于 manifest `root_hash`（`reused_complete_shards_a=3`）；其余片重建，final rows=unique=10000、dup=0、10 片 complete。
- 子 B：`child_half` 完整构建后真实拆半片（删 final DB、留 `shard_05.db.tmp`、manifest `hs:05=partial`）后 `os._exit(7)`。
- 父 B `resume=True`：复用 **9/9** complete 片（同样 mtime/size/sha256/root_hash 全不变）；半片整片重建，final=10000、dup=0、`read_shard(hs:05)=ok`。
- 对照修复语义（只读）：`_plan` 现在把 `candidate_gen / candidate_watermark` 传入 `_shard_matches(entry, generation, watermark)`（`:749` / `:787-801`），故新对象 `resume=True` 时命中 complete 片，不再“`resume_used=True` 但全量重建”。
- 红先证：`resume_reuses_complete_shards`（RED=断言复用不成立必 `AssertionError`；GREEN=全部 mtime/sha/root_hash 不变）`non_tautological=True`。

### 3.3 五值 / `read_shard` ok 去 items（`contracts.json`）
- 只读确认：`read_shard(shard_id, *, timeout_s=None, with_items=False)`（`:922-928`）；`read_all` 内部 `with_items=True`（`:1008`）。故 `read_shard` ok 默认返回 `{"state","rows"}`。
- 复验：`read_shard("hs:00")` → `{"state":"ok","rows":96}`，**无 `items`**；直接对 `definitions.readiness` 校验 **valid**（不再剔 items 圆场）；`ok_payload_has_items=False`、`read_shard_ok_rows=96`。
- 30 条 `ShardManifest` 真 schema 全 valid；五值（ok/not_ready/timeout/failed/corrupt）全 valid 且 required 集两两不同；I-7：`items==0+not_ready` 不判空、`complete+items==0` 判空、partial 无 cause 被 `InjectionSegment` schema 拒绝。
- 红先证新增 `readiness_ok_no_items`（RED=断言 ok 仍带 items 必 `AssertionError`；GREEN=无 items 直接过 schema）`non_tautological=True`。

### 3.4 publish_faults / 三值
- gen1(1000)→gen2(1500，差水位)：prev manifest + prev db 存在；写坏当前 manifest → 旧代回退 items=1000 逐 id 一致、status=ok。
- 半片：仅 `.tmp`、无 final DB、manifest partial → `read_shard=not_ready(partial)`；`read_all=not_ready` 且 items=900（不返回空）。
- 三路 `not_ready / timeout / ok` 两两不同。

### 3.5 f38
- `python -m pytest <4 套件> -q --no-header -p no:cacheprovider`（无窗、只读、未改测试）：`103 passed, 37 subtests passed`（沿用，4 套件不含 `test_cui_sharding.py`；GL-A 声称 16 passed 的本套件本叶未重跑）。

## 4. 产品红（P1，修复前）与两轮复验

### 4.1 初版红（保留证据）
- 现象：并发读 `manifest.json` 使 `_publish_global` 的 `os.replace` 抛 `WinError 5`，构建置 `failed / CUI-E-920`。
- 机制（修复前）：`_atomic_write_bytes` 直 `os.replace` 无重试；线程入口泛化捕获为 failed。
- 证据：`artifacts/pre_fix/{publish_race,build_injection,summary}.json`；`runs/all`、`runs/dev_all`（`race 2/4`；紧读 2/2 必现）。

### 4.2 一轮复验：发布竞态修复（`runs/all_reverify_locked`）
- 产品新增 `_sharing_violation` + `_replace_with_retry`（winerror 5/32 或 EACCES/EPERM/EBUSY，1ms→50ms 退避，10s 上限），manifest/prev/db 全走该函数；`os.replace` 仅存在于该函数内。
- 复验：race **0/4**（紧读 101,876 / 18,272 次）；ratio 1.086；`WP06-PUBLISH-RACE → fixed-verified`。旧证据保留于 `artifacts/pre_reverify2/summary.json` 与 `runs/all_reverify*`。

### 4.3 二轮复验：resume 真复用 + `read_shard` ok 五值严格化（本轮）
- 复验结果见 §2.3 / §3.2 / §3.3：跨进程 resume 复用 3/3、9/9（mtime/root_hash 不变）；`read_shard` ok 无 items 直接过 schema；`read_all` items 仍正确。
- 回归：`publish_faults` 旧代回退/半片、`contracts` 五值/schema/I-7、`nonblocking` race 0/4 全部 PASS；未破坏一轮修复。
- 判据未改：`nonblocking` 仍为「构建 complete + ≥200 次查询 + build/idle p95<5s 且 ratio<5 + 未完成片 not_ready」；本轮仅**新增 C-AD-7 复用证据断言**（mtime/sha256/root_hash 不变）与**去掉 ok-items 投影**（改为直接 schema 校验），阈值与既有判据不变。
- 探针变更（仅证据/严格化，不改产品）：① `_db_stat`/`_reuse_report` + `resume_reuses_complete_shards` 红先证；② `read_shard` ok 直接校验 + `readiness_ok_no_items` 红先证 + `ok_payload_has_items/rows` 测量；③ `_race_checks` 以 `race_absent_under_concurrent_read` 表达同一条判据（缺陷复现数仍单列）；④ 成功路径始终落 `publish_race.json`（避免遗留旧红文件）。

## 5. 红先证 / 器械自检（二轮复验）

- 红先证：**17/17 non_tautological**（`summary.red_first_aggregate`）；新增 `resume_reuses_complete_shards`、`readiness_ok_no_items`。
- 器械自检：**41/41 passed**（`summary.selfcheck_aggregate`）；新增 `complete_shards_reused_a/b`、`ok_payload_has_no_items`、`ok_payload_rows_positive`。
- 其他观测自检沿用：manifest 回读、items>0、reader 查询数、overlap span、final_count 回读、root_hash 回算、子进程 exit=7、半片 `.tmp`/final、prev 文件、五值 schema 条数、pytest log。

## 6. F40 唯一入口 / 时间墙 / 资源

- 二轮正式命令（`cwd=D:\eureka_agent`，`--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref GL-A-WP06:leaf2-reverify2 --stall-s 30`），经全局重活锁：
  `python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP06 --timeout 300 -- python test_reports/_harness/test_entry_adapter.py --script .../probe_wp06.py --script-arg --phase --script-arg all ... --evidence-dir .../runs/all_reverify2_locked`
  结果：PASS（exit 0），case wall 47.4s；lock elapsed 48.1s（<300），未超时；`orphans=[]`。另以同一入口复跑 `contracts`（`runs/contracts_reverify2`）与 `aggregate`（`runs/aggregate_reverify2`）。
- 一轮/初版证据目录保留：`runs/all`（红）、`runs/all_reverify`、`runs/all_reverify_locked`、`runs/f38`。
- 墙/资源：case≤120s、whole≤300s、step/stall 30s；脚本内 `Deadline` + 心跳 + `.partial.json`；child RSS 峰值约 131MB（<1024MB）、avail ≥约 9.8GB（>6144MB）；子进程 `CREATE_NO_WINDOW`；`finally` 清理（`runs/tmp` 为空）。

## 7. 残差 / 未跑项

1. **无遗留 P1**；WP-06 合流/闭合裁决不归本叶（归 GL-A / Leaf-3 / 人类）。
2. **1e6 未跑**（契约只要求 1e5）；不外推。
3. `f38` 4 套件不含 `test_cui_sharding.py`；GL-A 声称该套件 16 passed，本叶**未重跑**（建议 Leaf-3 补跑）。
4. 竞态复验使用紧读压力形态（对抗放大，非真实注入频率）；race 0/4 仅证明“对抗形态下不中断”，未做频率分布测量。
5. 同一 DB 并发读写不在本叶范围（WP-07）；reader/builder 为分片隔离设计。
6. `child_partial/child_half` 用 monkeypatch 选择中断点（真实子进程 + `os._exit`，非 mock 语义），供 Leaf-3 复核。
7. 流程留痕：一轮复验曾有一次未加锁 >30s 跑（37.5s），已披露并在之后全部改用 `heavy_case_lock`；未删除该证据。

## 8. 明确不宣称

- 不宣称 GN-004 通过、不宣称 WP-06 闭合、不宣称整体/阶段闭合。
- `WP06-PUBLISH-RACE=fixed-verified` 与本轮 resume/schema 复验仅表示本叶按原判据复验通过；最终裁决归 GL-A / Leaf-3 / 人类。
