# L2 · 灾难恢复 / 索引重建 + 降级 Homura 协议（设计草案）

- 叶：L2 `disaster-degrade`（GL-LIFE 组，P1 并行设计叶）
- 日期：2026-11-13
- 性质：**只做设计**。不写产品代码、不改契约、不触碰 `public/**` / `.eureka/**` / `.anchors/**` / `modules/**`（CUI 只读）/ cherry / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md`
- 上游（冻结基线，未改口径）：`lifecycle/GL_LIFE_GROUP_CONTRACT.md`、`.trae/specs/f37-anchor-discovery/{spec.md,decision.md,gap-plan.md,experiments.md}`、`gap/GAP_REPORT.md`（重点 §2.5/2.7、§3 GAP-S1/S2/P2/D1/D2、§4）
- 同级输入：`lifecycle/drafts/L1_lifecycle-core.md`（状态机基线，本叶**复用不重定义**）、`L4_reconcile-multi.md`（对账/多写者，本叶只引用不重复）
- 下游：GL-LIFE 整合 `lifecycle-plan.md` → 人类裁决 → 后续执行批（不属本批）
- 状态：**本叶最小可验收单元完成（设计草案）**；不越级宣称整体闭合

> **强制召回块（逐字保留并向下传递）**
> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

---

## 0. 口径、边界与「会改变设计」的现状事实

### 0.1 写作纪律（承组级契约 §1.4、§3）

1. `现状事实` 必给 `file:line`；只经他档登记、未直读的标「经 `GAP_REPORT.md:行` 登记」。
2. `[设计建议]` 一律显式标注；未标注的判据不得当作已裁决契约。
3. 不可机测的断言标 `BLOCKED(reason)` / `UNDECIDABLE(reason)`；**超时/缺证据不得写成「确认空 / False / 0 条」**。
4. 本叶**不重复** L1 的 8 态定义与 40 条迁移；仅在其上做**灾难路径的判据细分**与**降级 Homura 的独立状态机**。

### 0.2 与 L1 的状态机接口

- 基础状态机 = `L1_lifecycle-core.md` §1.1（`INITIALIZING / FRESH / STALE / DEGRADED / UNKNOWN / REBUILDING / QUARANTINED / DRAINING`）。
- 本叶的每个灾难场景只声明：**检测后落到哪个基础状态**、**是否允许自动恢复**、**恢复期 reader 行为**。不新增第 9 个全局态。
- `[设计建议]` 对 L1 的一处**判据细分**（非推翻）：L1 `journal_chain=torn` 一律 `QUARANTINED`；本叶建议拆为 `ok | torn_tail | corrupt`——`torn_tail`（仅尾部不完整帧）可自动截断恢复，`corrupt`（非尾部 CRC/seq/hash 断链）才 `QUARANTINED`。否则一次崩溃遗留的尾部撕裂会把整个代际误隔离。

### 0.3 机判输入字段（在 L1 §0.2 基础上追加，灾难路径专用）

| 字段 | 取值 | 来源 | 用途 |
|---|---|---|---|
| `root_record_digest` | 32B hex | `ROOT` / `root.digest`（`sqlite/storage.py:300-307`；`fs/storage.py:276-290`） | ① ROOT 自身一致性 |
| `checkpoint_digest` | 32B hex | `checkpoints[latest].digest`（`checkpoint.py:319-333`） | ② ROOT ↔ checkpoint |
| `checkpoint_root` | str | `checkpoints[latest].root`（`checkpoint.py:377-394`） | ③ checkpoint ↔ tree |
| `recomputed_root` | str | `tree.verify()`（`tree.py:1076-1169`） | ③ checkpoint ↔ tree |
| `manifest_oid` | str/null | `checkpoints[latest].manifest_oid`（`checkpoint.py:386`） | ④ manifest 可解析 |
| `journal_scan` | `{records,valid_offset,torn,code,truncated_bytes}` | `JournalRecovery.to_dict()`（`journal.py:193-212`） | ⑤ 日志完整性 |
| `verify_result` | `{ok,checked,missing[],hash_mismatch[],decode_error[]}` | `tree.verify()` | ⑥ CAS/树完整性 |
| `shard_status[]` | `pending/building/partial/complete/failed` | per-shard manifest（L1 §2.0.1；产品未实现，见 F-5） | ⑦ 片级可用性 |
| `index_integrity` | `ok/corrupt/unknown` | `PRAGMA integrity_check`（产品未实现，见 F-6） | ⑧ 索引库完整性 |
| `overflow_count` | int | RDCW `TRUE+0B` 计数（原型 `gap/wp4_source/rdcw_watcher.py:203-216`） | ⑨ 变更源完整性 |
| `recovery_op` | `{op_id,kind,started_at}` | journal `op.started`（`runtime.py:371-405`） | ⑩ 崩溃恢复 |
| `lock_state` | `held/read_only/free` | `WriteLock.status()`（`lock.py:386-397`） | ⑪ 恢复写权 |

`[设计建议]` 每次恢复必须落一份 `RecoveryReport`：`{scenario, detected_at, evidence, isolation, sources_used[], steps[], resume_from, result, verify_numbers, authorized_by, rollback_point}`。没有该报告的恢复视为未恢复（不可复核）。

### 0.4 会改变设计的现状事实（先摆，后文反复引用）

| # | 现状事实 | 证据 | 对设计的硬影响 |
|---|---|---|---|
| **F-1** | **`ROOT` 存的不是树根哈希，而是「checkpoint 记录的 canonical digest」** | `checkpoint.py:319-333`（`digest=sha256(canonical_checkpoint(record))` → `write_root(bytes.fromhex(digest))`）；`sqlite/storage.py:300-323`；`tree.py:345-359`（树根是 `global_root_hash`） | 「`read_root` 与 `tree.verify().root_hash` 直接比对」是**错的**。必须三项分开比：ROOT↔checkpoint.digest、checkpoint.root↔重算树根、manifest 可解析 |
| **F-2** | 健康门只检查 ROOT 长度，不与 checkpoint 比对 | `runtime.py:684-702`（`raw_root is not None and len(raw_root)!=32` 才失败） | 根不一致可一路进 `ready`；本叶 D1 必须补「三方比对」 |
| **F-3** | CUI runtime **没有 `QUARANTINED` 状态** | `runtime.py:276`（`_state="init"`）、`:607-641`（attach/ready/degraded）、`:743-751`（`_degrade` 只写 `degraded`） | `QUARANTINED` 目前是**设计态/隔离标记**，需新增持久 marker + 读侧拒绝；不能假设运行时已有 |
| **F-4** | 只读加入者遇尾部撕裂 → 回放 0 条，但仍可能被判 ready | `journal.py:252-261`（read_only 不修复，`raw_records=[]`，`code=CUI-E-306`）；`runtime.py:688`（拒绝码只含 300/301/302/303，**不含 306**） | D2 必须把「read_only + torn → records=0 却 ready」列为**假就绪红例**，禁止当 FRESH |
| **F-5** | 产品侧**没有**分片索引/HTM1 索引/`per-shard manifest`；只有 `test_reports/**/gap` 原型 | `GAP_REPORT.md:131,171,189`（GAP-C3/C4）；`gap/wp7_cold/reader.py:42-63` | D5/D6 的验收目前只能对**原型**或**设计契约**成立；产品态标 `BLOCKED(未实现)` |
| **F-6** | 产品 `modules/模块14_崔判官系统/cui/**` 内**没有** `PRAGMA integrity_check` | 全目录检索 `integrity_check` 命中 0（CUI 代码）；原型 wp6 的结果记录了 `integrity_check=ok`（`GAP_REPORT.md:120`，本叶未直读其检测代码） | D5 的检测面当前不存在；必须新增检测函数，不能声称「已能检测」 |
| **F-7** | RDCW 同步 API 的 `TRUE + lpBytesReturned=0` 被当「本次无变化」 | `gap/wp4_source/rdcw_watcher.py:203-216`（只有 `ERROR_INSUFFICIENT_BUFFER` 计 overflow；`count.value==0` 直接跳过）；GAP-S1 `GAP_REPORT.md:148`；实测 4KB+停 1.97s → **2999/3000 丢失** | D7 的核心红例；`count==0` 必须计 overflow，不得当空 |
| **F-8** | **现行 Homura 降级路径会直接写 `.anchors/**`** | `u0_governance_consumer.py:651-719`（`_write_checkpoint_anchor` 直接 `open(path,"w")`）；`:999-1020`（spawn 失败 catch 后调用它）；`:3416-3417`（`homura_mode=="direct"` 直接绕过 spawn） | 与组级契约 §1.4 第 5 条「任何路径都不得由发现层直接写 `.anchors/**`」**正面冲突**；本叶 B 节必须给迁移方案，不能把现状写成合规 |
| **F-9** | 待写锚点队列是**进程内内存**，重启即失效 | `u0_governance_consumer.py:274`（`_PENDING_ANCHORS: Dict`）；`:3258-3330`（回合末结算并 pop）；`:3282-3298`（用文件 mtime + 进程启动时间做「上一进程已处理」代际判断） | B 节要求「降级不丢候选」→ 必须落**持久 pending 队列**，不能沿用内存 dict |
| **F-10** | 发现枚举有硬 cap 且只收 `.md`、只走 registry 前缀 | `u0_hsg_signal.py:281`（`HEADER_SCAN_MAX_FILES=64`）、`:282`（深度 6）、`:423`（只收 `.md`）、`:405-406`（无前缀→空）、`:430-431`（达上限即返回） | 「0 候选」与「确认无锚点」同形；D5/D7/降级都要把「未就绪/被截断」与「确认空」分开 |
| **F-11** | 注入链吞掉 header 异常并返回空段 | `u0_hsg_signal.py:811-819`（`header_context` 异常→`header={}`→无段→原样返回） | 索引坏/没建好 = 注入面「无锚点」；灾难态必须由状态机显式阻断，不靠注入段自证 |
| **F-12** | CUI `degraded` 下仍允许 ingest，但 checkpoint/verify 被拒 | `runtime.py:753-775`（`_require_ready`）；`:778-785`（ingest 只拦 stopped/draining/init） | 降级期间 journal 会持续增长、`dirty` 累积；恢复时必须补 checkpoint + 对账，不能只看 `state=ready` |

---

## 1. §A 灾难 / 索引损坏协议

### 1.0 通用恢复契约（所有场景共用，先冻结）

#### 1.0.1 八条硬断言（DA）

| ID | 硬断言 | 违反检测（机判） | 违反后果 |
|---|---|---|---|
| **DA-1** | **任何检测到的不一致不得静默当 FRESH** | 存在 `mismatch=true` 的证据而状态字面为 `FRESH` | 强制 `QUARANTINED` + 告警 + 审计 |
| **DA-2** | **重建必须可断点续跑** | 重建中断后重启，已完成片被重写或 `resume_from` 倒退 | 重建中止，回退点恢复 |
| **DA-3** | **重建期间 reader 行为明确** | reader 读到非 `complete` 片却未返回 `not_ready`；或把 `not_ready` 格式化为空 | 读侧断言失败（器械自检红） |
| **DA-4** | **重建结果必须复核** | 缺 `root_hash` 复算 / `entries` 计数 / 抽样重算 三者任一 | 不得宣布恢复完成 |
| **DA-5** | 恢复不得删除旧代际/旧备份 | 旧代际目录在恢复中被删或覆盖 | 恢复被拒（回退点破坏） |
| **DA-6** | 恢复动作必须留痕可审计 | 缺 `RecoveryReport` 或缺 `authorized_by` | 恢复不成立 |
| **DA-7** | **超时 ≠ 空** | 校验/读片超时返回 `[]`/`0`/`False` | 只能是 `UNDECIDABLE(timeout)` |
| **DA-8** | 任何恢复路径**不得直接写 `.anchors/**`** | 恢复代码出现 `.anchors` 写 | 直接判违规；恢复只能产出「候选」交 Homura |

#### 1.0.2 恢复三阶段（固定顺序，不可跳）

1. **检测（Detect）**：只读扫描 + 三方/四方比对；产出 `evidence`（含 file:line 级证据与数值）。**不得边检测边修复**。
2. **隔离（Isolate）**：先让受损面**停止被消费**（`QUARANTINED` / 片级 `not_ready` / 只读代际），再谈修复。隔离必须先于修复——否则修复中的半成品会被 reader 读走。
3. **重建 + 复核（Rebuild & Verify）**：按来源优先级取数 → 断点续跑 → 三方复核（根/计数/抽样）→ 才允许状态迁移。

#### 1.0.3 恢复期 reader 行为（统一契约）

| 受损面 | reader 行为 | 禁止行为 |
|---|---|---|
| 全局 `QUARANTINED` | `deny`：零 claim，只给横幅 + 原因 | 返回空段冒充「无锚点」 |
| 片级 `partial/failed` | `not_ready(reason=manifest_status=…)`，其余 `complete` 片可用 | 把未完成片当空片 |
| 旧代际只读 | 可读，但标 `STALE`，不得作闭合依据 | 用旧代际冒充新代际 |
| 重建中 | 只读 `complete` 片；未完成片显式 `not_ready` | 同步等待重建完成 |
| 校验超时 | `UNDECIDABLE(timeout)` | `[]` / `False` / `0 条` |

`现状事实`：现行注入链没有 `not_ready`；异常直接降级为空段（`u0_hsg_signal.py:811-819`）。⇒ 上表是 `[设计建议]`，落地前必须新增读侧契约。

### 1.1 灾难矩阵总表（场景 → 检测 → 隔离 → 恢复来源 → 状态 → 自动/人工）

| # | 场景 | 检测观测面（首查） | 第一隔离动作 | 主恢复来源（顺序） | 目标状态 | 自动？ |
|---|---|---|---|---|---|---|
| **D1** | root hash 不一致 | `checkpoint.digest` vs `ROOT`；`checkpoint.root` vs `tree.verify().root_hash`；`tree.py:361-392,1076-1169` | 代际 `QUARANTINED`（只读） | checkpoint → CAS 树节点 → journal → fs 抽样 → 备份（`ROOT.prev`/旧代际） | `QUARANTINED` → `REBUILDING` → `FRESH` | 部分（记录摘要层可自动；树根重算不等=人工） |
| **D2** | journal 截断/损坏/torn | `journal.py:100-151`（`scan_frames`）、`:239-310`（`recover`）；`runtime.py:1431`（status.journal） | `torn_tail`：截断到 `valid_offset`；`corrupt`：代际隔离 | journal 有效前缀 → checkpoint → CAS → fs → 备份 | `torn_tail` → `DEGRADED`→复核→原态；`corrupt` → `QUARANTINED` | 尾部可自动；中段断链=人工 |
| **D3** | CAS 缺失（blob/树节点） | `tree.verify().missing[]`；`sqlite/storage.py:387-402`（CUI-E-202）；`tree.py:156-174,279-295` | 受影响片/代际只读 | journal（reverse/before_oid）→ CAS 其他副本 → fs 重哈希 → 备份 | `QUARANTINED` → `REBUILDING` → `FRESH`；不可恢复=`BLOCKED(需备份)` | 内容可从 fs 找回=自动；否则人工 |
| **D4** | checkpoint 不可解/缺 manifest | `checkpoint.py:168-179`（CUI-E-304）；`api.py:419-453`；`sqlite/storage.py:287-297` | 选上一有效 checkpoint，只读 | 上一 checkpoint → journal → CAS → fs → 备份 | `STALE`/`UNKNOWN` → `REBUILDING` → `FRESH` | 有上一 checkpoint=自动；全坏=人工 |
| **D5** | 索引库损坏（integrity_check/分片 manifest 不一致） | `sqlite/storage.py:109-125,161-166`（CUI-E-207）；`PRAGMA integrity_check`（**产品未实现**，见 F-6）；片 manifest `complete_count` 对账（L1 §2.0.4） | 索引库整体隔离，不原地修 | complete 片 → journal/水位 → fs 重扫 → 备份 | 索引 `QUARANTINED`；全局 `DEGRADED`/`STALE` → `REBUILDING` | 索引级自动重建（新代际）；库文件不可修 |
| **D6** | 部分分片丢失/半写 | 片 manifest `partial/failed`；final DB 缺失；`.tmp` 存在（`gap/wp7_cold/reader.py:42-63`） | 仅该片 `not_ready`，不全局隔离 | 已完成片 → 片内 `rows` 行水位续建 → fs 重扫该片范围 → 备份 | `INITIALIZING`/`REBUILDING`（`shard_complete_ratio<1`） | 自动（断点续跑） |
| **D7** | watcher overflow（count==0） | `rdcw_watcher.py:203-216`；`overflow_count`；对账 `missing/stale`（`GAP_REPORT.md:94-96`） | 全局 `STALE(rebaseline_required)` | rebaseline（fs 全扫）→ 水位对账 → 备份 | `STALE` → `REBUILDING` → `FRESH` | 自动 rebaseline |
| **D8** | 崩溃恢复（事务中断/提交后 kill） | `runtime.py:475-508`（`op.started` 无 `op.finished`）；`journal.py:239-310`；wp6 `GAP_REPORT.md:120` | 先恢复 op 台账 + 处理 torn tail；不删旧代际 | journal → checkpoint → CAS → fs 对账 → 备份 | 回原态；有未提交脏数据 → `STALE` | 自动（恢复后必须对账） |

### 1.2 重建来源优先级表（**按对象分轴，不给单一线性顺序**）

> 任务给的默认顺序 `journal → checkpoint → CAS → 文件系统 → 备份` 是对的**变更/内容真值**顺序；但对「树根/索引/当前文档」不能直接套用，否则会用陈旧 checkpoint 覆盖当前真相。下表为**分对象**口径，默认顺序是其中一行。

| 对象 | 1（最高） | 2 | 3 | 4 | 5（最低） | 理由 |
|---|---|---|---|---|---|---|
| **CUI 变更历史（事件/op）** | journal 有效前缀（链校验） | checkpoint 记录（seq/root 边界） | CAS | fs | 备份 | journal 是 append-only 单一真值（`runtime.py:622-627` 注释） |
| **reverse / undo** | journal `reverse_delta`（`runtime.py:1069-1127`） | checkpoint + CAS before 镜像 | CAS `before_oid` | fs 当前内容反推 | 备份 | reverse 必须与 checkpoint 一一绑定，不能用「最新」代替（`runtime.py:1179-1199`） |
| **内容 blob** | CAS（`content_oid` 校验） | fs 同哈希重入 | journal 引用（仅 oid） | 备份 | — | 内容缺失不可凭空重建；fs 可作来源但必须重哈希 |
| **tree 节点 / root** | checkpoint.root/manifest | CAS 节点（`tree.verify`） | journal deltas 重放建树 | fs 重新 ingest | 备份/旧代际 | 树是投影，可由 deltas 重建 |
| **checkpoint 元数据** | checkpoints 注册表（按 seq） | journal `checkpoint`/`checkpoint_branch` | 旧代际的 ROOT.prev | 备份 | — | 注册表是发布记录；坏记录保留不删 |
| **发现索引分片（HTM1）** | complete 片 manifest | CUI ChangeRecord/水位 | fs 重扫（当前文档真值） | 旧代际索引 | 备份 | 索引是 L3 可弃投影；当前真相在 fs |
| **anchor 声明（`.anchors/**`）** | **只允许 Homura 正式化** | 草稿/候选（pending） | — | — | — | DA-8：恢复不得直写；只能产候选 |

**默认顺序（仅当对象不明确时）**：`journal → checkpoint → CAS → fs → 备份`。
**覆盖规则**：只要目标是「当前文档真值」（发现索引、D7 rebaseline、D6 片范围重扫），**fs 升到第 1**；只要是「历史点/回滚」，**journal/checkpoint 优先，fs 最后**（fs 可能已被后续写入污染）。

### 1.3 重建决策树

```text
检测到不一致
│
├─ Q0 是否只是「尾部不完整帧」（torn_tail）？
│   ├─ 是 → 截断到 valid_offset（仅 writable；read_only 只标记）
│   │        → 复核 seq/链/计数 → 原状态（DEGRADED until verified）
│   └─ 否 → 继续
│
├─ Q1 是否只是片级 partial/failed（全局元数据一致）？
│   ├─ 是 → 片级 not_ready + 从 rows 水位续跑（D6）
│   │        → retry>3 → failed → ESCALATED/BLOCKED(需人类)
│   └─ 否 → 继续
│
├─ Q2 哪一项不一致？（三方比对）
│   ├─ (a) ROOT.digest ≠ checkpoints[latest].digest
│   │      → fs: 用 ROOT.prev 回退；sqlite: 从 checkpoints 重算 digest
│   │      → 复核；仍不等 → QUARANTINED
│   ├─ (b) checkpoints[latest].root ≠ tree.verify().root_hash
│   │      → 重建树：checkpoint.manifest → CAS 节点 → journal deltas → fs
│   │      → 复核；仍不等 → QUARANTINED
│   ├─ (c) manifest_oid 不可解析 / checkpoint 记录坏
│   │      → 取上一有效 checkpoint（seq 降序）→ 复核
│   │      → 无任一有效 → BLOCKED(需备份/需人类)
│   └─ (d) 索引库 integrity_check ≠ ok 或 complete_count 矛盾
│          → 隔离库文件 → 新代际重建（complete 片 → journal → fs）(D5)
│
├─ Q3 是否 CAS 缺对象？
│   ├─ 可从 journal reverse / before_oid 重建 → 自动
│   ├─ fs 有同哈希内容 → 重新 ingest → 自动
│   └─ 都没有 → BLOCKED(需备份)
│
├─ Q4 是否 watcher overflow / 对账 missing>0？
│   └─ 是 → 强制 rebaseline（O(N)）→ STALE → FRESH（D7）
│
├─ Q5 是否崩溃遗留（op.started 无 op.finished）？
│   └─ 是 → 恢复 op 台账 → 处理 torn tail → 对账 → 原态/STALE（D8）
│
└─ 任一分支若「重算仍不等」或「无可信来源」
   → QUARANTINED + BLOCKED(需人类/需备份)
   → 禁止：自动硬重置、自动删旧代际、自动把 0 当空、自动直写 .anchors
```

### 1.4 场景逐条（七字段 + 检测/隔离/来源）

> 七字段固定为：**状态 / 触发 / 机制 / 用户可见行为 / 恢复 / 验收 / 回退**。
> 每个场景额外给三行：**检测观测面 / 隔离 / 来源优先级**。

---

#### D1 · root hash 不一致

**检测观测面（现状事实）**
- 树根解析：`cui/root/tree.py:361-392`（`_resolve_root`；oid 与字节不符、reference 与字节不符 → `CUI-E-213`）。
- 全树自检：`cui/root/tree.py:1076-1169`（`verify()` 返回 `missing/hash_mismatch/decode_error`；`:1167-1168` 汇总 `ok`）。
- checkpoint 记录的摘要：`cui/core/checkpoint.py:319-333`（`digest = sha256(canonical(record 去 digest))`；写入 `ROOT`）。
- ROOT 读取：`cui/adapters/sqlite/storage.py:300-307`（只校验 32B）；`cui/adapters/fs/storage.py:276-290`（ROOT 无效回退 `ROOT.prev`；两者都坏 → `CUI-E-306`）。
- 健康门：`cui/core/runtime.py:684-702`（**只**查长度，不比对）。
- 启动恢复：`cui/api.py:419-453`（以 `checkpoints` 最新 `root` 为 publisher 根，`manifest_oid` 缺失回退 root）。
- **F-1 提醒**：`ROOT` 是记录摘要，不是树根；三方比对不可省。

**隔离**
`[设计建议]` 受影响代际置 `QUARANTINED`（只读 marker + 读侧 deny）；**不先修树**，先冻结消费。`现状事实`：CUI 无该状态字面（F-3），需新增 marker。

**来源优先级**
`checkpoint 注册表（上一有效） → CAS 树节点 → journal deltas → fs 抽样 → 备份（ROOT.prev/旧代际）`。

| 字段 | 内容 |
|---|---|
| **状态** | `QUARANTINED`（树根重算仍不等）→ 授权后 `REBUILDING` → `FRESH`；仅 ROOT 记录摘要不一致且 checkpoint 完好 → `DEGRADED`（修复中）→ `FRESH`。**任何分支都不得直接 `FRESH`** |
| **触发** | 启动/`verify()`/健康检查出现任一：① `ROOT.digest ≠ checkpoints[latest].digest`；② `checkpoints[latest].root ≠ tree.verify().root_hash`；③ `manifest_oid` 不可解析；④ `CUI-E-213/212`；⑤ 同 `generation` 两个不同 `root_hash` |
| **机制** | ① **只读**三方比对，产出 `root_mismatch_report`（三值 + 各自来源）；② 按 Q2 分支修复：ROOT 摘要层用 `ROOT.prev`/注册表重算；树根层用 checkpoint.manifest + CAS 节点重建，缺节点回 journal deltas，再缺回 fs 抽样；③ 重建必须**新代际**（`generation+1`），旧代际保留只读；④ 每步落 `RecoveryReport`；⑤ 复核通过才解除隔离 |
| **用户可见行为** | 「锚点索引自检未通过（根指纹不一致），已**隔离**；本次结果不参与闭合判断。正在从上一检查点恢复（第 X/Y 步）。」恢复完成：「索引已恢复并复核通过（根指纹一致，共 N 条，抽样 M 条一致）。」 |
| **恢复** | 自动：ROOT 摘要层（可回退 `ROOT.prev` 或从 `checkpoints` 重算）；树根层若 `verify` 的 `missing=0` 且仅代际元数据错，可重建 publisher 指向。需人工：重算树根仍不等、无有效 checkpoint、`generation` 回退、跨代 `root_hash` 复用。需备份：树节点与内容都缺。断点续跑：按片 `manifest` 的 `rows`/`status` 续建（同 D6）。 |
| **验收（数值化）** | ① `recomputed_root == checkpoints[latest].root`；② `tree.verify()`：`missing=0 ∧ hash_mismatch=0 ∧ decode_error=0`；③ `entries == Σ shard.rows` 且 `complete_count == count(status=complete)`；④ 抽样：≥1% 且 ≥100 个文档重算 `content_oid` 全等；⑤ `CUI-E-213/212` 计数 = 0；⑥ 新代际 `generation = old+1`，旧代际可打开只读且 `verify=ok`；⑦ `RecoveryReport` 存在且 `sources_used` 非空 |
| **回退** | 切回旧代际只读 + `STALE`（不可闭合）；保留两份 `ROOT`/`ROOT.prev`；禁止删除旧代际（DA-5）。硬重置（弃索引）只允许 `authorized_by` 非空 + 人类授权（L1 T35）。`feature flag: lifecycle.root_repair=off` → 只报警不修复（仍 `QUARANTINED`） |

---

#### D2 · journal 截断 / 损坏 / torn frame

**检测观测面（现状事实）**
- 帧格式与上限：`cui/core/journal.py:1-11`、`:25`（`DEFAULT_MAX_FRAME_BYTES=1_048_576`）、`:71-74`（超限 `CUI-E-204`）。
- 扫描/撕裂分类：`:100-151`（短头/帧不完整/CRC 不符→`_torn`；`strict_crc` 可抛 `CUI-E-301`）、`:154-167`（`torn=True, code=CUI-E-306, truncated_bytes`）。
- 恢复：`:239-310`（replay → seq 检查 `CUI-E-302` → prev_hash `CUI-E-303` → record hash `CUI-E-301`）；`:252-261`（**read_only 不修复**，`raw_records=[]`，`torn=True`）。
- 截断：`:402-404`（`truncate(valid_offset)` → `storage.truncate_journal`）。
- 适配器：`sqlite/storage.py:224-256`（replay CRC→`CUI-E-301`；truncate 按 offset 删）；`fs/storage.py:162-211`。
- 健康门：`runtime.py:684-702`（拒绝 300/301/302/303，**不拒绝 306**）。
- 状态暴露：`runtime.py:1431`（`status.journal = recovery.to_dict()`）。

**隔离**
`[设计建议]` `torn_tail` → 代际先 `DEGRADED`（恢复中），截断+复核后回原态；`corrupt`（非尾部断链）→ `QUARANTINED`。`现状事实`：read_only 加入者可直接 `ready`（F-4），必须改为 `QUARANTINED`/`DEGRADED` + `not_ready`。

**来源优先级**
`journal 有效前缀（唯一权威） → checkpoint（seq 边界） → CAS（reverse/before） → fs（对账） → 备份`。

| 字段 | 内容 |
|---|---|
| **状态** | `torn_tail`：`DEGRADED`（恢复中）→ 复核后原态；`corrupt`：`QUARANTINED`；`read_only + torn`：`QUARANTINED`（不得 `ready`/`FRESH`） |
| **触发** | ① `scan_frames` 返回 `torn=true`；② `CUI-E-300/301/302/303`；③ `seq` 不连续；④ `prev_hash` 断链；⑤ 记录 hash 不符；⑥ `truncated_bytes>0` |
| **机制** | ① **先判尾部还是中段**：只允许「首个坏帧位于合法前缀末尾」判 `torn_tail`；② writable：`truncate(valid_offset)` → 重新 replay → 链校验；③ read_only：**不写**，保留 `records=[]` 并把状态置 `QUARANTINED`（或至少 `DEGRADED` + `not_ready`），禁止 ready；④ 中段断链：不截断（会丢已提交历史），隔离代际，改走 D4/D3 从 checkpoint/CAS 重建；⑤ 原损坏文件保留为 `journal.corrupt.<ts>`（不覆盖）；⑥ 落 `RecoveryReport` |
| **用户可见行为** | 尾部：「运行日志尾部有一次不完整写入（崩溃遗留），已安全截断 N 字节；**已提交记录不受影响**。」中段：「运行日志出现非尾部损坏，已隔离；将从上一检查点恢复，恢复前结果不可用。」只读加入者：「另一进程持有写锁，且日志尾部异常；本实例只读且**不声称可用**。」 |
| **恢复** | 尾部：自动截断 + 复核；中段：checkpoint → CAS → fs 对账；若 journal 已提交前缀丢失且无备份 → `BLOCKED(需备份)`。断点续跑：按 journal `seq` 水位；不得重放已截断帧。 |
| **验收（数值化）** | ① 修复后 `records == 合法前缀帧数`，`torn=false`，`truncated_bytes` 已记录；② `seq` 连续 `1..N`；③ 所有记录 `prev_hash`/`hash` 校验通过；④ `CUI-E-301/302/303` = 0；⑤ read_only + torn 场景必须 `state != ready` 且 reader `not_ready`（红先证：反事实「torn→ready」必须失败）；⑥ 修复前后**合法前缀逐帧字节一致**（哈希对比） |
| **回退** | 保留 `journal.corrupt.<ts>`；从备份恢复整段；`feature flag: lifecycle.journal_autotruncate=off` → 只隔离不截断。**禁止**对中段损坏自动截断（会静默丢已提交历史） |

---

#### D3 · CAS 缺失（blob / tree node 不存在）

**检测观测面（现状事实）**
- 取对象：`tree.py:156-174`（`_cas_get`；缺失→`CUI-E-202`）；`tree.py:279-295`（节点 hash 不符→`CUI-E-230`；类型不符→`CUI-E-220`）。
- 适配器：`sqlite/storage.py:387-402`（`get` 缺失→`CUI-E-202`；`object_oid`/`content_oid` 不符→`CUI-E-203`）；`:404-418`（`stat`）。
- 全树自检：`tree.py:1076-1169`（`missing`/`hash_mismatch`/`decode_error`）。
- reverse 引用：`runtime.py:1005-1067`（`before`→CAS put；`before_oid`→reverse 引用）。

**隔离**
`[设计建议]` 受影响片/代际 `QUARANTINED`；reader 对该片 `not_ready`。不得「缺对象就跳过」——`verify()` 已记录 `missing`，但消费侧必须拒绝该片。

**来源优先级**
`journal（reverse/before_oid/事件引用） → checkpoint/CAS 其他副本 → fs 同哈希重入 → 备份`。树节点可由 leaves 重建；**内容 blob 不可凭空重建**。

| 字段 | 内容 |
|---|---|
| **状态** | `QUARANTINED`（受影响面）→ 授权后 `REBUILDING` → `FRESH`；内容不可恢复 → `BLOCKED(需备份)` |
| **触发** | ① `verify().missing` 非空；② `CUI-E-202`（cas miss）；③ `CUI-E-203`（oid/content 不符）；④ `CUI-E-220/230`（节点解码/hash 不符）；⑤ reverse delta 的 `content_oid` 打不开 |
| **机制** | ① 从 `verify()` 收集缺失 OID 集合（**精确枚举，不抽样猜测**）；② 对每个 OID 按来源优先级找替代：journal reverse 的 `before`/`before_oid`、CAS 其他副本、fs 中同 `content_oid` 的文件；③ 内容找回后**重哈希校验**再入 CAS；④ 树节点缺失：用 `checkpoint.manifest` + 现存节点 + journal deltas 重建树；⑤ 无法找回：保留缺失清单，`BLOCKED(需备份)`，**禁止写空对象/伪造内容**；⑥ 断点续跑：按缺失 OID/片粒度 |
| **用户可见行为** | 「索引有 N 个内容对象丢失（已列出），受影响的 M 个条目本次**不参与判断**。正在从变更日志/文件系统恢复；无法恢复的会要求备份。」 |
| **恢复** | 自动：journal/CAS 副本/fs 可找回；人工：需备份；断点续跑：逐 OID/逐片。恢复写 CAS 时必须保持内容寻址幂等（同 `content_oid` 不重复写、不覆盖不同字节——`sqlite/storage.py:343-347` `CUI-E-230` 已有保护）。 |
| **验收（数值化）** | ① `verify().missing=0 ∧ hash_mismatch=0 ∧ decode_error=0`；② `object_oid == sha256(stored)` 且 `content_oid == sha256(raw)`（适配器 `get` 已校验，`:397-401`）；③ `entries == Σ shard.rows`；④ 抽样 ≥100 个找回对象重哈希 100% 一致；⑤ 零 `CUI-E-202/203/230`；⑥ `BLOCKED` 时必须有完整缺失清单且未伪造对象 |
| **回退** | 旧代际只读；从备份恢复 CAS 目录/行；`feature flag: lifecycle.cas_repair=off` → 只隔离不重建。**禁止**把缺失对象当空对象或跳过计数 |

---

#### D4 · checkpoint 不可解 / 缺 manifest

**检测观测面（现状事实）**
- 当前引用：`checkpoint.py:168-179`（`current_ref()` 无 root → `CUI-E-304`）。
- 启动恢复：`api.py:419-453`（读 `read_checkpoints`；`seq` 非数值 → `CUI-E-300`；`root` 空直接 return；`manifest_oid` 缺失回退 root）。
- 注册表读写：`sqlite/storage.py:259-297`；`fs/storage.py:213-274`。
- DAG/heads：`checkpoint.py:402-512`（`load_records`/`heads`）。
- 覆盖度：`checkpoint.py:203-204,387`（`coverage ∈ complete/partial/undecidable`）。

**隔离**
`[设计建议]` 最新 checkpoint 不可解 → 回退到**上一有效 checkpoint**，状态 `STALE`/`UNKNOWN`（只读），不覆盖坏记录；全部不可解 → `QUARANTINED`。

**来源优先级**
`上一有效 checkpoint（seq 降序，digest 校验） → journal checkpoint 帧 → CAS（root/manifest 节点） → fs（重建） → 备份`。

| 字段 | 内容 |
|---|---|
| **状态** | `STALE`/`UNKNOWN`（有上一有效）→ `REBUILDING` → `FRESH`；全不可解 → `QUARANTINED` |
| **触发** | ① `CUI-E-304`（no published checkpoint root）；② `checkpoint` 记录 JSON 坏/`seq` 非数值（`CUI-E-300`）；③ `manifest_oid` 不可解析；④ `root` 为空；⑤ `digest` 与记录不符；⑥ `seq` 回退/重复 |
| **机制** | ① 只读遍历 `checkpoints`（`seq` 降序），逐条校验 `digest`；② 取第一条 `root` 可解析且 `manifest/root` 可打开的记录作为 `recovery_head`；③ 用该 head 恢复 publisher（不覆盖坏记录，坏记录保留并标记 `bad_checkpoint`）；④ 新发布一条 `recovery` checkpoint（`parents=[recovery_head.root]`，`coverage=partial`），不篡改历史；⑤ 若 head 的树/对象不全，转 D3；⑥ 断点续跑：按 `seq` 边界 |
| **用户可见行为** | 「最近一次检查点不完整，已回退到上一检查点（seq=K，时间 HH:MM）。恢复期间索引只读、**不参与闭合判定**；坏记录已保留供审计。」 |
| **恢复** | 自动：有上一有效 checkpoint；人工：全部不可解或 `seq` 回退；需备份：`checkpoints` 表/文件损坏且无备份。恢复后必须补一次对账（F-12：degraded 期间 ingest 未 checkpoint）。 |
| **验收（数值化）** | ① `current_ref()` 成功；② `seq` 单调不减且新 recovery 节点 `seq = head.seq+1`；③ `manifest_oid` 可解析且 `root` 可打开；④ `digest == sha256(canonical(record 去 digest))`；⑤ `heads()` 唯一（除显式分支）；⑥ 坏记录仍在（数量不变）且标记 `bad_checkpoint`；⑦ `CUI-E-304/300` = 0 |
| **回退** | 保持 `recovery_head` 只读 + `STALE`；从备份恢复 `checkpoints`；**禁止**删除坏记录或改写 `seq`（审计需要）。`feature flag: lifecycle.checkpoint_fallback=off` → 直接 `QUARANTINED` |

---

#### D5 · 索引库损坏（sqlite integrity_check / 分片 manifest 不一致）

**检测观测面（现状事实 + 缺口）**
- 打开/查询错误映射：`sqlite/storage.py:109-125`（open/schema `DatabaseError` → `CUI-E-207`）；`:161-166`（query `DatabaseError` → `CUI-E-207`）。
- WAL/FULL：`sqlite/storage.py:106-107`。
- 相关错误码：`errors.py:51-52`（`CUI-E-206 db_busy` / `CUI-E-207 db_corrupt`）。
- 分片 manifest：产品**未实现**（F-5）；原型 `gap/wp7_cold/reader.py:42-63` 已证明 `manifest_missing/status!=complete → not_ready`；GAP-C3/C4 `GAP_REPORT.md:171,189`。
- **`PRAGMA integrity_check` 在产品 CUI 中不存在（F-6）**：本场景的「检测」目前是**设计缺口**，不得声称已具备。

**隔离**
`[设计建议]` 索引库文件整体隔离（改名 `.corrupt.<ts>`，**不原地修**）；全局发现层 `DEGRADED`/`STALE`；受影响的 anchor 层 `QUARANTINED`（不参与闭合）。reader 只读 `complete` 片，其它 `not_ready`。

**来源优先级**
`complete 片（manifest 校验） → CUI journal/水位 → fs 重扫（当前文档） → 旧代际索引 → 备份`。**不修复原库**，只重建新代际。

| 字段 | 内容 |
|---|---|
| **状态** | 索引面 `QUARANTINED`；全局 `DEGRADED`/`STALE` → `REBUILDING` → `FRESH`/`DEGRADED` |
| **触发** | ① `CUI-E-207`（open/query/schema）；② `PRAGMA integrity_check != 'ok'`（**需新增检测**）；③ `complete_count != count(status=complete)`；④ `Σ shard.rows != entries`；⑤ 片 manifest 版本/`generation` 与集合 manifest 不一致；⑥ 同一 `(path, content_oid)` 跨片重复计数 |
| **机制** | ① 检测：先 `quick_check`，再 `integrity_check`（只读连接）；② 隔离：库文件改名保留，**不原地 VACUUM/REINDEX**（可能扩大损坏）；③ 重建：按 `manifest_set` 的 `complete` 片建立新代际；缺片按 D6 续建；片内数据缺失回 CUI journal/水位；再缺回 fs 重扫该片范围；④ 新代际发布前复核 `complete_count/rows/entries/root`；⑤ 断点续跑：按片；⑥ 原损坏库保留供取证 |
| **用户可见行为** | 「锚点索引数据库损坏（原因：完整性问题 / 分片清单不一致），已**隔离**；本次不引用索引。正在重建（已完成 X/Y 片），完成后恢复；期间未完成部分不参与判断。」 |
| **恢复** | 自动：索引级重建（新代际）；人工：重建后仍不一致/版本不支持；需备份：原始文档与 journal 都缺。**内容真值在 CUI/fs，索引可弃**，所以通常可自动。 |
| **验收（数值化）** | ① 新库 `PRAGMA integrity_check = 'ok'` 且 `quick_check='ok'`；② `complete_count == count(status=complete)`；③ `Σ shard.rows == entries` 且 `unique == entries`、`dup=0`；④ 抽样 ≥100 条 `anchor_id/path/body_hash` 与 fs 重算一致；⑤ 查询 p95：1e6 `query_id ≤100µs`、`segment k100 ≤5ms`（承 `gap-plan.md:102`）；⑥ 零 `CUI-E-207`；⑦ 原损坏库仍存在（未删） |
| **回退** | 保留旧代际索引只读；从备份恢复库文件；`feature flag: lifecycle.index_rebuild=off` → 仅隔离、发现层 `DEGRADED`（可继续用 fs 发现）。**禁止**边损坏边服务、禁止把 `not_ready` 当空 |

---

#### D6 · 部分分片丢失 / 半写

**检测观测面（原型事实 + 产品缺口）**
- 片 manifest / `not_ready`：`gap/wp7_cold/reader.py:42-63`（`manifest_missing` / `manifest_entry_missing` / `status != complete` / root 不符 → `not_ready`）。
- 中断语义：GAP `GAP_REPORT.md:131`（中途中断：`shard5 partial(500)`、final DB 不存在；续跑 `final=10000/unique=10000/dup=0`）。
- 产品缺口：GAP-C3/C4（`GAP_REPORT.md:171,189`）——无 per-shard manifest、无读侧 `not_ready`。
- L1 契约：`L1_lifecycle-core.md` §2.0.1/§2.0.4。

**隔离**
`[设计建议]` **只隔离该片**（`not_ready`），不全局 `QUARANTINED`；其余 `complete` 片正常可用。全局状态 `INITIALIZING`（首次）或 `REBUILDING`（有旧代际）且 `shard_complete_ratio<1`。

**来源优先级**
`已完成片（跳过并校验） → 该片 `rows` 行水位续建 → fs 重扫该片范围 → 备份`。

| 字段 | 内容 |
|---|---|
| **状态** | `INITIALIZING`（首次，`op_in_progress=cold_init`）或 `REBUILDING`（有旧代际）；`shard_complete_ratio<1`；不得 `FRESH` |
| **触发** | ① 片 `status ∈ {pending,building,partial,failed}`；② final DB 不存在而 `.tmp` 存在；③ `complete_count != count(complete)`；④ 片 `root_hash` 与重算不符；⑤ 进程中断/断电/取消 |
| **机制** | ① 读侧：非 `complete` 片一律 `not_ready(reason=...)`，**不返回空数组**；② 写侧：`partial` 片按 `rows` 行水位续写（排序键 `path` 保证确定性）；③ 已 `complete` 片**跳过 + 校验**，不重写；④ 原子发布：`shard_N.db.tmp → fsync → rename`，再写 manifest；⑤ 行级去重键 `(path, content_oid)`；⑥ 提交批量 500/事务；⑦ 取消位在片边界检查 |
| **用户可见行为** | 「索引尚未建完（已完成 X/Y 片）。未完成的片本次**不参与判断**；已完成的片可用。」续跑：「从第 K 片第 R 行继续，不重复已完成的片。」 |
| **恢复** | 自动续跑；`retry_count>3` 或 `failed` → `ESCALATED`/`BLOCKED(需人类)`；不可恢复的片 → 重建该片（fs 重扫范围）。 |
| **验收（数值化）** | ① `final_rows == N ∧ unique == N ∧ duplicates == 0`；② `resume_started_from == min{shard | status≠complete}`；③ `manifest_set.complete_count == count(status=complete)`；④ 半片绝不 `complete`（红先证：反事实「partial→complete」必须失败）；⑤ 构建期注入 p95 <5× 空闲（实测 1.08–1.10×，`GAP_REPORT.md:132`）；⑥ 零 `CUI-E-204`（分段 ≤256KB） |
| **回退** | 丢弃未发布代际目录（`gen_<n>` 未发布）；已 `complete` 片保留复用；`feature flag: lifecycle.resume=off` → 全量重跑（不推荐）。 |

---

#### D7 · watcher overflow（`count==0` 被误当正常读取）

**检测观测面（原型事实 + 产品缺口）**
- 原型：`gap/wp4_source/rdcw_watcher.py:203-216`——`ERROR_INSUFFICIENT_BUFFER` 才 `overflow+=1`；`ok=true && count.value==0` **直接跳过**，不计数、不报错。
- 实测：4KB + 消费者停 1.97s → **捕获 1/3000，2999 丢失，overflow 计数 = 1 且被当正常**（`GAP_REPORT.md:94`；GAP-S1 `:148`）。
- 缓冲阈值口径：GAP-S3 `GAP_REPORT.md:163`（由「速率 × 消费者停滞」决定，不是变更总数）。
- 目录事件：GAP-S5 `:165`（目录事件占 25%，`is_dir()` 汇总时判定）。
- 对账：`gap/wp4_source/freshness.py:82-114`（根哈希 + `missing/extra/stale`）；`GAP_REPORT.md:96`（停机窗口 lag=50）。

**隔离**
`[设计建议]` 立即把发现层置 `STALE(rebaseline_required)`（**不是 DEGRADED、更不是 FRESH**）；停止把当前索引当闭合依据；触发一次 rebaseline。

**来源优先级**
`fs 全扫（rebaseline 真值） → 持久水位/对账 → journal 事件 → 备份`。watcher 只作增量，不作为完整性来源。

| 字段 | 内容 |
|---|---|
| **状态** | `STALE(rebaseline_required)` → `REBUILDING` → `FRESH`（仅在持久源 + 对账覆盖 + 根一致后）；若只有 watcher → 恢复后也恒 `DEGRADED` |
| **触发** | ① `ReadDirectoryChangesW` 返回 `TRUE` 且 `lpBytesReturned==0`（**必须计 overflow**）；② `ERROR_INSUFFICIENT_BUFFER`；③ 对账 `missing+stale > 0`；④ `lag > lag_threshold`；⑤ 停机窗口标记 |
| **机制** | ① 修复检测：`count==0` → `overflow_count += 1` + 记 `overflow_evidence`（时间、buffer、lag）；② **不得**产生「无变更」事件；③ 强制 `rebaseline`：fs 全扫 + 根哈希/计数对账；④ 四值显式：watcher-only 恒 `DEGRADED`，停机窗口 `STALE`，无源 `UNKNOWN`（承 `gap-plan.md:65-72`、`spec.md:129-132`）；⑤ 恢复后 `verify` 抽样 + `lag=0` 才解除；⑥ 落 `RecoveryReport` |
| **用户可见行为** | 「监听器发生一次**溢出**（缓冲不足），可能漏掉 N 处变更。索引已标记为**过期**，需要重新建立基线后才能作为判断依据；当前显示内容仅供参考。」 |
| **恢复** | 自动 rebaseline；若 rebaseline 期间变更仍在发生 → 记录窗口并重复直到稳定；USN 不可用 → 周期对账兜底（`GAP_REPORT.md:98`）。停机窗口无法补事件时保持 `STALE`/`DEGRADED`。 |
| **验收（数值化）** | ① 4KB+停滞红例：`overflow_count > 0` 且状态 `STALE`，**不得**出现「0 丢失/正常读取」；② 修复后同一 case 捕获 100%（3000/3000）；③ rebaseline 后 `lag=0`、`missing=0`、`stale=0`；④ 根哈希 `recomputed == expected`；⑤ watcher-only 场景状态字面永不 `FRESH`（红先证） |
| **回退** | 降级为轮询（`UNKNOWN`/`DEGRADED`），**不得**回 `FRESH`；`feature flag: lifecycle.watcher_overflow=off` 只作复现旧行为，不得用于生产。 |

---

#### D8 · 崩溃恢复（事务中断 / 提交后 kill）

**检测观测面（现状事实）**
- op 帧：`runtime.py:371-405`（`op.started`/`op.finished` 结构）；`:407-457`（`write_session` 嵌套/续租/异常收口）。
- 恢复 op：`runtime.py:475-508`（`started` 无 `finished` = abandoned；writable 时补 `op.recovered`；read_only 只记录）。
- reverse 恢复：`runtime.py:1099-1127`（按 `checkpoint_root/checkpoint_seq` 重建 per-checkpoint reverse）。
- journal 恢复：`journal.py:239-310`。
- 启动链：`api.py:455-457`（`_restore_publisher` → `runtime.attach`）。
- 实测：事务中 kill → `integrity_check=ok` + 回滚到旧值；提交后 kill → 新值可读（`GAP_REPORT.md:120`；L4 §4.4 有并发侧细节）。

**隔离**
`[设计建议]` 崩溃本身**不是**隔离理由；先恢复 op/journal，再对账。只有发现「已提交数据不可读 / 链断 / 计数矛盾」才进入 D2/D3/D4 的隔离分支。恢复期间 reader `not_ready`（或只读最近一次完整 checkpoint）。

**来源优先级**
`journal（op 帧 + 有效前缀） → checkpoint（最后一次已提交） → CAS → fs 对账 → 备份`。

| 字段 | 内容 |
|---|---|
| **状态** | 恢复后回**崩溃前最后已提交状态**；若有未提交 `dirty`/事件丢失 → `STALE`（需对账）；若 journal 中段坏 → D2 `QUARANTINED` |
| **触发** | ① 进程 kill/断电/崩溃；② `op.started` 存在但无 `op.finished`/`op.recovered`；③ 尾部 torn（D2）；④ 重启后 `dirty` 非空但无 checkpoint；⑤ `recovery_in_progress` 残留 |
| **机制** | ① 启动先 `journal.recover()`（只读扫描，writable 才截断尾部）；② `_recover_ops()`：对每条 abandoned op 补 `op.recovered`（1:1，不重复）；③ `_recover_reverse_deltas()`：按 checkpoint 重建 reverse；④ `_restore_publisher()`：取最后已提交 checkpoint 作为 head；⑤ 有 `dirty`/未提交事件 → 不假装已提交，置 `STALE` 并对账；⑥ 复核 `verify()` + 计数；⑦ 落 `RecoveryReport` |
| **用户可见行为** | 「上次运行意外中断，已恢复到**最后一次已提交检查点**（seq=K，时间 HH:MM）。中断前**未提交**的改动不计入；已提交内容可读。正在核对磁盘（X/Y）。」 |
| **恢复** | 自动：op 恢复 + 尾部截断 + checkpoint head 恢复 + 对账；人工：提交后数据不可读/链断/多 head 冲突；需备份：已提交前缀丢失。恢复后必须补 checkpoint（F-12）。 |
| **验收（数值化）** | ① `PRAGMA integrity_check='ok'`（sqlite）或 `read_root` 32B + `verify=ok`（fs）；② 已提交 checkpoint 的 `root` 可读且 `verify` 通过；③ 未提交改动**不存在**（键值等于崩溃前旧值）；④ 每条 abandoned op 有且仅有一条 `op.recovered`（`count(started)-count(finished) == count(recovered)`）；⑤ `recovery_in_progress=false`；⑥ 重复启动幂等：第二次启动不新增 `op.recovered`、不改 head；⑦ 对账 `lag=0`（有持久源时） |
| **回退** | 回到上一 checkpoint 只读（`STALE`）；保留崩溃现场（journal/锁文件/进程日志）；`feature flag: lifecycle.crash_recover=off` → 只读启动、拒绝写入。**禁止**用「重启一次」洗白未提交改动 |

### 1.5 恢复验收判据汇总（可机判）

| ID | 判据 | 阈值 / 等值 | 适用场景 | 当前可达性 |
|---|---|---|---|---|
| **RV-1** | 根三方一致 | `ROOT.digest==checkpoint.digest` ∧ `checkpoint.root==recomputed_root` | D1/D4 | `BLOCKED(检测未实现，F-2)` |
| **RV-2** | 树完整 | `missing=0 ∧ hash_mismatch=0 ∧ decode_error=0` | D1/D3 | 可机判（`tree.verify`） |
| **RV-3** | 计数一致 | `entries==Σ shard.rows` ∧ `complete_count==count(complete)` | D1/D5/D6 | `BLOCKED(产品无分片)` |
| **RV-4** | 抽样一致 | ≥1% 且 ≥100 文档 `content_oid` 全等 | D1/D3/D5 | 可机判（需语料） |
| **RV-5** | journal 链 | `seq` 连续 + `prev_hash/hash` 全过 + `torn=false` | D2/D8 | 可机判（`Journal.recovery`） |
| **RV-6** | read_only+torn 不 ready | `state != ready` ∧ reader `not_ready` | D2 | `BLOCKED(需改现状)` |
| **RV-7** | 半片不冒充完整 | `partial` 时 `read_shard=not_ready` | D5/D6 | 原型可判；产品 `BLOCKED` |
| **RV-8** | overflow 显式 | `overflow_count>0 → STALE` | D7 | `BLOCKED(产品未接 watcher)` |
| **RV-9** | 崩溃幂等 | `started-finished == recovered`；二次启动不新增 | D8 | 可机判（journal） |
| **RV-10** | 恢复留痕 | `RecoveryReport` 存在，含 sources/steps/verify | 全部 | 设计新增 |
| **RV-11** | 无静默 FRESH | 任一 `mismatch=true` 时 `state!=FRESH` | 全部 | 可机判（快照断言） |
| **RV-12** | 无 `.anchors` 直写 | 恢复代码/日志中 `.anchors` 写次数 = 0 | 全部 | `BLOCKED(现状违反，F-8)` |

### 1.6 自动恢复 vs `BLOCKED(需人类/需备份)`

| 损坏类型 | 自动恢复？ | 条件 | 否则 |
|---|---|---|---|
| 尾部 torn frame | ✅ 自动 | 仅尾部、writable、合法前缀完整 | read_only → `QUARANTINED`（不静默 ready） |
| 片级 partial/failed | ✅ 自动 | manifest+行水位可读，retry≤3 | retry>3 → `BLOCKED(需人类)` |
| 索引库逻辑不一致/损坏 | ✅ 自动（新代际重建） | journal/fs 可作来源 | 来源全缺 → `BLOCKED(需备份)` |
| watcher overflow | ✅ 自动（rebaseline） | fs 可全扫 | 无源 → `UNKNOWN` |
| 崩溃 op 未收口 | ✅ 自动 | journal 有效 | journal 中段坏 → D2 |
| ROOT 记录摘要不一致 | ✅ 自动 | checkpoint 完好 / ROOT.prev 可用 | 无有效 checkpoint → 人工 |
| 树根重算不一致 | ⚠️ 条件自动 | CAS 节点齐全或可从 journal/fs 重建 | 仍不等 → `QUARANTINED` + 人类 |
| journal 中段断链 | ❌ 人工 | — | `QUARANTINED` + 备份 |
| CAS 内容 blob 缺失 | ⚠️ 条件自动 | journal/fs 有同哈希内容 | `BLOCKED(需备份)` |
| checkpoint 注册表全坏 | ❌ 人工 | — | `BLOCKED(需备份/需人类)` |
| `generation` 回退 / 跨代 root 复用 | ❌ 人工 | — | `QUARANTINED` |
| 硬重置（弃索引） | ❌ 人类显式授权 | `authorized_by` 非空 | 拒绝 |

---

## 2. §B 降级 Homura 协议

### 2.0 正常路径（现状事实，按调用顺序）

| # | 步骤 | 代码证据 |
|---|---|---|
| 1 | 执行者调用 `governance_submit`（anchor 型），桥接路由 `POST /api/governance/submit` | `u0_http_bridge.py:3052`（路由）、`:4146-4176`（handler） |
| 2 | HSG 观测上交边界（anchor 且 `handover_status=已闭合` → `pre_closure`） | `u0_hsg_signal.py:824-840`；桥接 `:4173` |
| 3 | Madoka 校验信封 + 目标域前置校验；不通过直接拒收 | `u0_governance_consumer.py:1755-1777` |
| 4 | 事务落账 `store.submit`；需要人类裁决 → `ask_question` + 投递请示卡 | `:1785-1799` |
| 5 | 人类裁决 → `resolve_submission_decision` → Madoka 路由 → 账本 decision → U1 留痕 | `:1965-2001` |
| 6 | 按治理族派发；anchor → `_dispatch_homura_for_submission` | `:2022-2028`、`:2206-2217` |
| 7 | `_spawn_homura`：`spawn({"id":"Homura"})` → 投递写锚点 prompt → 写 `.anchors/<ref>.json` | `:904-1020`；prompt `:722-746` |
| 8 | Homura 写前判定 + 三值 + 16 字段 + 11 条硬规则 + 写后 `anchor_validate` | `Homura_prompt.md:79-137`、`:153-196`；`.opencode/agents/Homura/prompt.md:18` |
| 9 | 终态观察 → `execution_succeeded` / `execution_failed`；可选自动续跑 | `:2319-2330`（回执入口）、`:2245-2316`（续跑） |

> **正常路径验收**：`submission.status ∈ {execution_succeeded}`；`.anchors/<ref>.json` 存在且 16 字段完整；`anchor_validate` 无 `block`；`ledger_record_ok=true`；`closure_status` 与裁决同源（不得硬编码「已闭合」——`:1868-1875` 注释明确）。

### 2.1 「不得经 `task` 直拉」如何解释与遵守

`现状事实`：Homura 提示词写明「本代理经治理上交通道被拉起——执行者经 `governance_submit`（anchor 型）发起 → 人类裁决 → 治理层派发；**不得经 `task` 直拉**」（`Homura_prompt.md:18`；`.opencode/agents/Homura/prompt.md:18`）。

`[设计建议]` 正确解释 = **不是「引擎没有 spawn 能力」**（治理层自己就是用 `spawn_subagent` 拉起，`:941-944`），而是：

1. **写权必须经人类裁决 + 账本 + U1 留痕**。`task` 直拉会绕过 `store.submit` / `ask_question` / `resolve_submission_decision` / `_record_submission_decision`，等于「执行者自己批准自己写状态」——正是状态-权力二分要禁止的形态。
2. **写前判定需要同源治理支撑**（`Homura_prompt.md:84-106`）。直拉时没有 `submission_id`、没有人类裁决事件，Homura 只能 `escalate`；即便强行写，也是无见证闭合（11 条硬规则第 2/4/8 条）。
3. **「不得」是纪律禁止，不是能力否定**。遵守方式 = 所有写路径只经 `governance_submit`；`task` 不用于 Homura 写入。

### 2.2 降级触发（逐项，含现状事实）

| # | 触发 | 现状证据 | 判定 |
|---|---|---|---|
| H-T1 | Madoka 未启用（chatbox） | `u0_governance_consumer.py:1760-1766`（`governance_available()` false → `rejected=madoka_inactive`）；桥 `:4161-4164` | 裁决通道关闭 |
| H-T2 | 信封校验失败 / 目标域不符 | `:1771-1777` | 确定性拒绝（不重试） |
| H-T3 | 人类 deny | `:2002-2009`（`verdict=reject`） | 拒绝（不重试；可改信封后重提） |
| H-T4 | 并发准入拒绝 | `:932-939`（`ConcurrencyLimitError` → `_on_spawn_rejected`；无 submission 时直接 `_write_checkpoint_anchor`） | 瞬时（可重试）**且现状含违规直写** |
| H-T5 | Homura 拉起/投递失败 | `:999-1020`（catch → `report_execution(False)` + `_write_checkpoint_anchor`） | 瞬时（可重试）**且现状含违规直写** |
| H-T6 | `homura_mode=="direct"` | `:3416-3417`（绕过 spawn 直接写） | **配置性绕过**（应退役） |
| H-T7 | Homura 慢/等待超时 | 桥 `:4155-4216`（`GOVERNANCE_WAIT_TIMEOUT_S=300`；超时 504，事务仍 `awaiting_human`） | 等待超时；不改变事务，不可当失败 |
| H-T8 | Homura 未在环（非 submission 路径） | `:3258-3306`（回合末 `_settle_pending_anchors` 兜底拉起）；`:274`（内存 pending） | 未在环；现状靠回合末兜底 |
| H-T9 | 人类中止治理子会话 | `:2132-2152`（`settle_submission_human_aborted` → `execution_failed`） | 终止（需重新提交） |
| H-T10 | 请示卡投递失败 | `:1794-1795` 注释（`SignalDeliveryError` → fail-closed） | 通道故障（不可静默） |

### 2.3 降级语义（冻结口径）

1. **发现仍工作**：Homura 停摆只影响**正式化**，不影响 D1/D3 发现；`C-AD-8` 明确「Homura 停摆时 A2/A3 仍能发现（覆盖率降级但不为零）」（`spec.md:159`）。A1（写路径自注册）会失效，标 `DEGRADED`。
2. **候选进 `pending` 待确认队列**：候选 = `{anchor_id, path, claim_type, body_hash, content_oid, scope, provenance}`；**不得**因为 Homura 不在就丢弃。
3. **正式化入队**：恢复后按批次补提 `governance_submit(anchor)`；幂等 + 去重（见 §2.5）。
4. **闭合不受影响（准确表述）**：
   - 「不受影响」= 闭合**流程**可继续（GN-004/人类裁决照常），不因 Homura 停摆而全局冻结；
   - 但**发现不直接产生 SUPPORTED**（`spec.md:40`、I12/I13）；pending 候选**不得**被当作已正式化；
   - 因此闭合判定**不因 pending 而假绿**：若 closure 依赖的 claim 仍在 pending，闭合结论必须是 `未闭合` / `当前不可判定`，并显式标注 `pending_formalization=N`；若 pending 与 closure 无关，可继续闭合，但报告必须列「待正式化 N 条（不影响本次结论）」。
5. **如何标记**（每候选）：
   - `provenance`：`{source: a1|a2|a3|a4|manual, session_id, extractor_version, generation, discovered_at}`；
   - `pending_reason`：枚举 `homura_unavailable | homura_timeout | homura_rejected | not_in_loop | channel_closed | conflict | queue_full`；
   - `age`：`now - discovered_at`（秒）；`state ∈ {queued, stale_pending, escalated}`；
   - `closure_relevant: bool`：该候选是否被当前 closure 引用（决定闭合是否可继续）。
6. **如何补正式化**：
   - **重试**：仅瞬时原因（unavailable/timeout/busy/channel_closed）指数退避（1s/5s/30s/2m/10m，上限 10min，最多 8 次，带 jitter）；
   - **批量**：每批 ≤50 候选，单次 `governance_submit` 信封含 `candidates[]` 与 `batch_key`；在飞 ≤4 批；
   - **幂等**：`idempotency_key = sha256(anchor_id|path|body_hash|extractor_version|claim_type|generation)`；同 key 重复提交不产生新 `.anchors` generation；
   - **去重**：同 `anchor_id` 同 `body_hash` 合并；同 `anchor_id` 不同 `body_hash` → `conflict`（见 §2.5）；
   - **过期**：T1 后 `STALE_PENDING`，T2 后 `ESCALATED`，硬 TTL 后归档（保留 provenance，不删除）。

### 2.4 降级状态机（NORMAL / QUEUED / STALE_PENDING / ESCALATED）

#### 2.4.1 状态定义

| 状态 | 定义 | 进入（机判） | 退出（机判） |
|---|---|---|---|
| `NORMAL` | 治理通道健康，正式化及时 | 最近一次 `governance_submit(anchor)` 成功 ∧ `pending=0` ∧ 无 closure-relevant pending ∧ 无未决 `ESCALATED` | → `QUEUED`：任一 H-T1/T4/T5/T6/T8/T10；→ `STALE_PENDING`：backlog 超阈；→ `ESCALATED`：冲突/确定性拒绝 |
| `QUEUED` | 发现继续，候选排队，自动重试 | 任一降级触发，但队列未超阈、候选未过期、无冲突 | → `NORMAL`：一次批量正式化成功且 `pending=0`；→ `STALE_PENDING`：`oldest_age>T1` ∨ `backlog>B1` ∨ 连续失败≥K1；→ `ESCALATED`：`oldest_age>T2` ∨ 失败≥K2 ∨ `queue≥cap` ∨ `conflict` |
| `STALE_PENDING` | 队列陈旧，正式化滞后已可见；仍自动重试 | `oldest_age>T1`（建议 24h）∨ `backlog>B1`（建议 512）∨ 连续失败≥K1（建议 3） | → `NORMAL`：`pending=0` 且健康探测通过；→ `QUEUED`：部分排空且健康；→ `ESCALATED`：`oldest_age>T2` ∨ 失败≥K2 ∨ 容量满 |
| `ESCALATED` | 自动路径不可解，**BLOCKED(需人类)**；不得自动回绿 | `oldest_age>T2`（建议 7d）∨ 失败≥K2（建议 8）∨ `queue≥cap` ∨ `conflict` ∨ closure-relevant pending 超 T2 | → `QUEUED`/`NORMAL`：**仅**人类授权 + 队列排空/冲突裁定；→ `ESCALATED` 保持：无授权 |

`[设计建议]` 四态是**治理正式化侧**的状态，不替代 L1 的发现侧 8 态。两者正交：发现侧可 `FRESH`，正式化侧可 `QUEUED`（发现新鲜，但声明未正式化）。

#### 2.4.2 迁移表

| # | from → to | 触发 | 守卫 |
|---|---|---|---|
| H-01 | `NORMAL → QUEUED` | H-T1/T4/T5/T6/T8/T10 | `pending` 记录已落盘；`pending_reason` 已写 |
| H-02 | `NORMAL → STALE_PENDING` | backlog/age 超阈 | 队列统计已写快照 |
| H-03 | `NORMAL → ESCALATED` | 冲突 / 确定性拒绝 | `conflict` 证据（两候选 body_hash） |
| H-04 | `QUEUED → NORMAL` | 批量正式化成功且 `pending=0` | 幂等键全命中；`.anchors` 写入由 Homura 完成 |
| H-05 | `QUEUED → STALE_PENDING` | `oldest_age>T1` ∨ `backlog>B1` ∨ 失败≥K1 | `age`/`backlog` 可复算 |
| H-06 | `QUEUED → ESCALATED` | `oldest_age>T2` ∨ 失败≥K2 ∨ `queue≥cap` ∨ `conflict` | 不丢候选；队列满必须显式拒绝新候选 |
| H-07 | `STALE_PENDING → NORMAL` | 排空 + 健康 | 健康探测 = 一次真实 `governance_submit` 成功（非 ping） |
| H-08 | `STALE_PENDING → QUEUED` | 部分排空 | `pending>0` |
| H-09 | `STALE_PENDING → ESCALATED` | `oldest_age>T2` ∨ 失败≥K2 ∨ 容量满 | 同 H-06 |
| H-10 | `ESCALATED → QUEUED` | 人类授权重试 | `authorized_by` 非空 + 队列已排空/冲突已裁 |
| H-11 | `ESCALATED → NORMAL` | 人类裁定 + 一次性正式化成功 | `authorized_by` + `pending=0` |
| H-12 | 任意 → `ESCALATED` | closure-relevant pending 超 T2 | 闭合必须已被阻断（不得先绿后升） |

#### 2.4.3 状态图（文本）

```text
                 H-T1/T4/T5/T6/T8/T10
        ┌──────────────────────────────┐
        ▼                              │
   ┌─────────┐   backlog/age>T1    ┌───────────────┐
   │ NORMAL  │────────────────────▶│    QUEUED     │
   └─────────┘◀────────────────────└───────────────┘
        ▲        批量成功+pending=0        │
        │                                 │ age>T2 / 失败≥K2 / 满 / 冲突
        │                                 ▼
        │                          ┌───────────────┐
        │      人类授权+排空        │ STALE_PENDING │
        └──────────────────────────└───────────────┘
                                         │
                                         │ age>T2 / 失败≥K2 / 满
                                         ▼
                                  ┌───────────────┐
                                  │   ESCALATED   │  ← BLOCKED(需人类)
                                  └───────────────┘
                                   仅人类授权可出
```

#### 2.4.4 不变量（HB）

| ID | 不变量 | 违反检测 | 后果 |
|---|---|---|---|
| **HB-1** | 除 Homura 外任何路径不得写 `.anchors/**` | 审计日志出现发现层/降级层 `.anchors` 写 | 违规（DA-8） |
| **HB-2** | pending 永不等于 SUPPORTED | 闭合证据里出现 `status=pending` 的 claim | 闭合结论无效 |
| **HB-3** | closure-relevant pending ⇒ 闭合 ≠ `已闭合` | 闭合结论 `已闭合` 且其依赖候选在 pending | 判假绿，阻断 |
| **HB-4** | 补正式化幂等 | 同 `idempotency_key` 重放产生新 `.anchors` generation | 拒绝重放 |
| **HB-5** | 升级不可自动解除 | `ESCALATED` 无 `authorized_by` 直接迁出 | 迁移被拒 |
| **HB-6** | 队列满必须显式拒绝，不得静默丢 | `queue≥cap` 仍 `append` 且无 `queue_full` 记录 | 违规 |
| **HB-7** | 每候选必须有 provenance/pending_reason/age | 缺任一字段 | 候选非法，不接收 |
| **HB-8** | 降级态可观测 | `/healthz`/`status` 无 degraded 子状态 | 不可判定（器械自检红） |

### 2.5 pending 队列设计（容量 / 过期 / 幂等 / 重试 / 批次 / 冲突）

#### 2.5.1 记录结构

```json
{
  "candidate_id": "cand_<sha256_16>",
  "idempotency_key": "sha256(anchor_id|path|body_hash|extractor_version|claim_type|generation)",
  "anchor_id": "…",
  "path": "…",
  "claim_type": "…",
  "scope": "…",
  "body_hash": "sha256:…",
  "content_oid": "sha256:…",
  "generation": 7,
  "provenance": {
    "source": "a1|a2|a3|a4|manual",
    "session_id": "…",
    "extractor_version": "…",
    "discovered_at": "2026-11-13T…Z"
  },
  "pending_reason": "homura_unavailable|homura_timeout|homura_rejected|not_in_loop|channel_closed|conflict|queue_full",
  "state": "queued|stale_pending|escalated",
  "age_s": 0,
  "retry_count": 0,
  "next_retry_at": "…",
  "last_error": "",
  "closure_relevant": false,
  "supersedes": null,
  "batch_key": null,
  "hard_ttl_at": "…"
}
```

`[设计建议]` 队列必须**持久化**（append-only + 位图/索引），不能沿用 `_PENDING_ANCHORS` 内存 dict（F-9）。建议落点：L3 投影库的 `pending_candidates` 表（与索引同库不同表，跟随 L3 可重建）。

#### 2.5.2 容量 / 过期 / 重试

| 项 | 建议值 | 说明 |
|---|---|---|
| 硬容量 `cap` | **4096 候选 / 32MB** | 超过 → 停止接收 + `queue_full` + `ESCALATED`；**不静默丢弃** |
| 软阈值 `B1` | 512 候选 | 超过 → `STALE_PENDING` |
| T1（stale） | **24h** | `oldest_age>T1` → `STALE_PENDING` |
| T2（escalate） | **7d** | `oldest_age>T2` → `ESCALATED` |
| 硬 TTL | **30d** | 归档（保留 provenance，不删）；需人类确认是否重提 |
| 重试 | 1s/5s/30s/2m/10m（上限 10min，jitter±20%） | 最多 8 次 |
| 连续失败阈值 K1/K2 | 3 / 8 | K1 → `STALE_PENDING`；K2 → `ESCALATED` |
| 批次大小 | 50 候选/批 | 在飞 ≤4 批 |
| 单批时限 | ≤30s 提交 + 300s 等待上限（承桥 `GOVERNANCE_WAIT_TIMEOUT_S`） | 超时 = `UNDECIDABLE`，不判失败 |

#### 2.5.3 幂等与去重

- **幂等键**：`sha256(anchor_id|path|body_hash|extractor_version|claim_type|generation)`（分隔符用 `\x00` 防拼接碰撞）。
- **批键**：`sha256(sorted(candidate_keys) + formalizer_version)`；同批重放不重复提交。
- **同键**：直接返回已有候选（`dedup=true`），不新增。
- **同 `anchor_id` 不同 `body_hash`**：`conflict`——两条都保留，标 `conflict`，转 `ESCALATED`；**禁止**后写覆盖先写（Homura 11 条硬规则第 6 条：修正必须新 `generation` + `supersedes`）。
- **同 `path` 多 `anchor_id`**：允许（一文档多 claim），但每条独立幂等键。
- **最终一致**：正式化后回写 `formalized_generation` + `anchor_digest`；队列条目转 `done`（保留 7 天供审计）。

#### 2.5.4 补正式化流程（状态机 + 验收）

```text
QUEUED/STALE_PENDING
  → 取批（≤50，按 age 升序，closure_relevant 优先）
  → 构造 governance_submit(anchor) 信封（candidates[] + batch_key）
  → 人类裁决（或免裁决通路，若策略允许）
  → Homura 执行（写前判定 + anchor_validate）
  → 成功：候选转 done；失败：retry_count+1 / pending_reason 更新
  → 队列排空且健康探测成功 → NORMAL
```

**补正式化验收判据**：

| ID | 判据 | 阈值 |
|---|---|---|
| HF-1 | 队列排空 | `pending=0` ∧ `oldest_age<T1` |
| HF-2 | closure-relevant 全覆盖 | `formalized_ratio(closure_relevant)=1.0` |
| HF-3 | 幂等重放 | 同 `batch_key` 重放新增 `.anchors` 写 = 0 |
| HF-4 | 去重 | `duplicates=0`（同键合并） |
| HF-5 | 无直写 | 审计中非 Homura 的 `.anchors` 写 = 0 |
| HF-6 | 不假绿 | 有 closure-relevant pending 时闭合 ≠ `已闭合` |
| HF-7 | 可观测 | `status.pending_candidates={total,stale,escalated,oldest_age}` 可读 |
| HF-8 | 时延 | NORMAL 下 p95 正式化 ≤5min；QUEUED 下 ≤24h；超阈即 `STALE_PENDING` |

### 2.6 明确禁止项（含现状违规点）

| # | 禁止 | 现状 | 处置 |
|---|---|---|---|
| P-1 | 任何发现层/降级路径直接写 `.anchors/**` | **违反**：`_write_checkpoint_anchor` 直写（`u0_governance_consumer.py:651-719`）；spawn 失败兜底直写（`:1020`）；`homura_mode=="direct"`（`:3416-3417`） | 迁移：删除直写；失败只入 pending；`direct` 模式退役或限只读 |
| P-2 | `task` 直拉 Homura 写锚点 | 提示词已禁（`Homura_prompt.md:18`） | 保持禁令；见 Q7（只读咨询也不建议开） |
| P-3 | 发现候选直接产生 `SUPPORTED` / 影响闭合 | 设计已禁（`spec.md:40,156`；I12/I13） | 保持 |
| P-4 | 队列满时静默丢弃 | 现状无持久队列（F-9） | 新队列必须 `queue_full` 显式 + `ESCALATED` |
| P-5 | 重试覆盖旧 generation | Homura 规则已禁（第 6 条） | 保留；冲突转 `ESCALATED` |
| P-6 | 把 pending 当已正式化、闭合假绿 | 现状无 pending 语义 | HB-2/HB-3 硬断言 |
| P-7 | 降级/恢复路径触碰 `public/**`、`.eureka/**` | 规则已禁 | 保持 |

**关于 `task` 直拉 Homura 的结论（本叶建议）**：**不允许任何 `task` 直拉（含只读咨询）**。理由：
1. 当前 Homura 的 agent 配置保留完整工具能力（`Homura_prompt.md:165-167` 明确「含 Write/exec」），没有「只读 Homura」的强制隔离；直拉无法保证它不写。
2. 提示词的「不得经 task 直拉」没有只读例外；开例外会让「写」与「读」在审计上不可区分。
3. 只读咨询有更便宜的合规通道：`governance_submit(advisory, bind_agent=Homura)`（人类批准后拉起，`advisory.bind_agent` 单值）或直接查已有 `.anchors` 只读投影。
4. 若未来确需只读咨询，必须先有 **`Homura-readonly` 独立 agent 配置（`tools` 禁写）+ 独立 spawn 路径 + 审计标记**；在此之前一律禁。

### 2.7 降级验收（数值化，汇总）

| ID | 判据 | 阈值 | 当前可达性 |
|---|---|---|---|
| HD-1 | 发现不中断 | Homura 停摆时 D1/D3 仍产出候选（>0） | 设计可判；需故障注入 |
| HD-2 | 候选不丢 | 降级期发现的候选 100% 入 pending | 需持久队列实现 |
| HD-3 | 不假绿 | closure-relevant pending 时闭合 ≠ `已闭合` | 可机判（快照断言） |
| HD-4 | 正式化可补 | 恢复后 `pending=0` 且 `formalized_ratio=1.0` | 需实现 |
| HD-5 | 幂等 | 重放同批新增 `.anchors` 写 = 0 | 需实现 |
| HD-6 | 无直写 | 非 Homura 的 `.anchors` 写 = 0 | **现状违反（P-1）** → `BLOCKED(需迁移)` |
| HD-7 | 队列有界 | `pending ≤ cap` 且溢出显式 | 需实现 |
| HD-8 | 可观测 | 四态 + `pending` 统计出现在 `status`/`healthz` | 需实现 |

---

## 3. 开放问题（选择题 + 推荐）

> 只给选项与推荐，**不自行裁决**。

**Q1 · 重建来源是否采用「单一线性优先级」？**
- (a) 【推荐】**分对象两轴**：内容/版本按 `journal→checkpoint→CAS→fs→备份`；当前文档真值（索引/rebaseline/片范围重扫）把 `fs` 升到第 1。见 §1.2。
- (b) 全局固定 `journal→checkpoint→CAS→fs→备份`。
- (c) 全局固定 `fs→journal→checkpoint→CAS→备份`。
- **推荐 (a)**：单一顺序必有一头错——历史点会用到被后续写入污染的 fs；当前真值会被陈旧 checkpoint 覆盖。

**Q2 · 自动恢复的边界？**
- (a) 【推荐】索引/片/尾部/overflow/崩溃可自动；journal 中段断链、root 重算不等、CAS 内容缺失、checkpoint 全坏 → 人类/备份。
- (b) 全部自动（含硬重置）。
- (c) 全部人工。
- **推荐 (a)**：自动化的收益在「可重建的投影」；内容/历史的不可逆损坏必须人判。

**Q3 · `ROOT` 与树根的关系如何冻结？**
- (a) 【推荐】`ROOT` = checkpoint 记录摘要（现状 F-1），另存 `checkpoint.root` 为树根；三方比对（ROOT↔digest、root↔重算、manifest 可解析）。
- (b) 改 `ROOT` 为树根哈希（需迁移/版本化，改契约）。
- (c) 只比 `ROOT` 长度（现状，不推荐）。
- **推荐 (a)**：不改契约即可补检测；代价是文档必须写清「ROOT 不是树根」。

**Q4 · 旧代际保留几个？**
- (a) 【推荐】至少 1 个（只读回退点），恢复期间不删。
- (b) 保留 2 个（更安全，存储翻倍）。
- (c) 发布后删除（不推荐）。
- **推荐 (a)**：与 L1 §1.5「旧代际保留只读至少一个代数」一致；存储按 1e7 ≈2GB/代际评估。

**Q5 · 重建期 reader 策略？**
- (a) 【推荐】只读 `complete` 片 + 未完成片 `not_ready` + 横幅。
- (b) 重建期全局 `deny`（最保守，但可用性差）。
- (c) 继续读旧代际且不标注（不推荐）。
- **推荐 (a)**：与 L1 §1.3 `REBUILDING` 行一致；wp7 已证非阻塞可行。

**Q6 · 现行 Homura 直写兜底（F-8）怎么处理？**
- (a) 【推荐】**删除直写**：spawn 失败只入 pending，不再写 `.anchors`；`homura_mode=="direct"` 退役。
- (b) 保留直写但仅限 T0 记录级，并强制审计标记。
- (c) 维持现状（与组级契约冲突，不推荐）。
- **推荐 (a)**：组级契约 §1.4 第 5 条是硬约束；「降级直接写」正是它要禁止的形态。若担心可用性，可用「pending + 人类可见」替代。

**Q7 · `task` 直拉 Homura 的只读咨询是否开口？**
- (a) 【推荐】**不开口**：写与只读一律走治理通道；只读用 advisory/查询。
- (b) 允许只读咨询，但要求专用 `Homura-readonly`（禁写）+ 审计标记。
- (c) 允许任意直拉。
- **推荐 (a)**（当前）；若选 (b)，必须先落独立只读 agent 配置与审计，不能只靠提示词。

**Q8 · pending 容量/过期默认值？**
- (a) 【推荐】cap 4096 / B1 512 / T1 24h / T2 7d / 硬 TTL 30d。
- (b) cap 1024 / T1 1h / T2 24h（更激进）。
- (c) 无界 + 不过期（不推荐）。
- **推荐 (a)**：与「发现可达 1e6、正式化是低频批」的量级匹配；(b) 会在一次长停摆中过早升级。

**Q9 · closure 遇 pending 的行为？**
- (a) 【推荐】closure-relevant pending ⇒ 闭合 = `未闭合`/`当前不可判定` + 显式 `pending_formalization=N`；非相关 pending 不阻断，但报告列明。
- (b) 任何 pending 都阻断闭合（最保守）。
- (c) pending 不阻断且不标注（假绿，不推荐）。
- **推荐 (a)**：既不放水也不把无关候选变成全局锁。

**Q10 · 自动恢复是否需要 `authorized_by`？**
- (a) 【推荐】索引/片级自动恢复用策略 ID（`authorized_by="policy:auto-index-repair/v1"`）；硬重置/删代际/人类裁决点必须真人。
- (b) 任何恢复都要人类。
- (c) 任何恢复都不要授权（不推荐）。
- **推荐 (a)**：与 L1 T34「`authorized_by` 非空」兼容，同时避免每次片抖动都打扰人类。

---

## 4. 未闭合 / 不可判定项

| # | 项 | 状态 | 原因 / 需要什么前置 |
|---|---|---|---|
| U-1 | 产品侧分片索引 / per-shard manifest / `not_ready` | `BLOCKED(未实现)` | 产品只有 CUI + 原型（F-5）；D5/D6 的片级验收需等 WP-03/06 落地 |
| U-2 | `PRAGMA integrity_check` 检测 | `BLOCKED(未实现)` | 产品 CUI 检索 0 命中（F-6）；需新增检测函数与只读连接 |
| U-3 | 根三方比对检测 | `BLOCKED(未实现)` | 健康门只查长度（F-2）；需新增 `root_consistency_check` |
| U-4 | watcher overflow 修复 | `BLOCKED(未接产品)` | 原型已证 `count==0` 丢事件（F-7）；产品发现仍是 `os.walk`（`u0_hsg_signal.py:389-432`），watcher 未接入 |
| U-5 | 持久 pending 队列 | `BLOCKED(未实现)` | 现状是内存 dict（F-9）；容量/过期/幂等的数值需实现后标定 |
| U-6 | Homura 单次 spawn 的硬超时 | `UNDECIDABLE(未找到)` | 代码中未见 per-spawn deadline；只有桥 300s 等待上限。需确认核侧是否有超时 |
| U-7 | 恢复的 RPO/RTO | `UNDECIDABLE(未实测)` | 崩溃/断电注入只做了「事务中/提交后 kill」两例（`GAP_REPORT.md:120`）；未做真实断电、磁盘满、WAL 损坏矩阵 |
| U-8 | 抽样阈值（1%/100 文件） | `UNDECIDABLE(阈值未标定)` | 与 L1 U-5 同源；需构造漂移比例 p 的注入实验 |
| U-9 | `QUARANTINED` 判定阈值（几次 CRC/多少行差） | `UNDECIDABLE(阈值未标定)` | 需故障注入矩阵（L5）标定，避免误隔离 |
| U-10 | 1e6 级 `verify()` / 重建耗时 | `BLOCKED(时间墙)` | 全量 verify 可能超单案 120s；需分片/后台，或人类授权 >5min 单轮 |
| U-11 | 只读 Homura 的强制隔离 | `BLOCKED(无配置)` | 当前 Homura 保留 Write/exec（`Homura_prompt.md:165-167`）；Q7 选 (b) 才需新配置 |
| U-12 | 现行直写兜底的迁移影响面 | `UNDECIDABLE(未裁决)` | F-8 是产品行为改变，需 Q6 人类裁决后才能排执行 |

> 说明：U-1~U-5、U-8~U-12 属「设计可行、实现/裁决未到位」；本叶不以设计代替实测，也不把 `BLOCKED` 写成绿。

---

## 5. 写面自证

### 5.1 实际写过的路径（逐条）

| 路径 | 操作 |
|---|---|
| `test_reports/f37/drift/anchor-discovery/lifecycle/drafts/L2_disaster-degrade.md` | 新建（本文件） |

**未写**（逐项确认）：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`、`.trae/specs/**`（只读）、`lifecycle/` 下其他叶的 drafts/evidence/verify。

### 5.2 只读引用清单（读过原文）

- 组级契约：`lifecycle/GL_LIFE_GROUP_CONTRACT.md`（全文）
- 上游 spec：`.trae/specs/f37-anchor-discovery/spec.md`、`decision.md`、`gap-plan.md`（全文）；`GAP_REPORT.md`（全文）
- 同级草案：`L1_lifecycle-core.md`（§0、§1.1–§1.8、§2.0–§2.7、§4–§6）；`L4_reconcile-multi.md`（目录级，未复制其内容）
- CUI 只读：`cui/core/journal.py`（全文）、`cui/core/checkpoint.py`（全文）、`cui/core/rollback.py`（全文）、`cui/core/runtime.py`（生命周期/checkpoint/reverse/recover/verify/status）、`cui/root/tree.py`（root 解析、verify、CAS 取数）、`cui/lock.py`（全文）、`cui/errors.py`（全文）、`cui/constants.py`（全文）、`cui/adapters/sqlite/storage.py`（全文）、`cui/adapters/fs/storage.py`（ROOT/journal/checkpoint）、`cui/adapters/memory/storage.py`（ROOT/journal 摘要）、`cui/api.py`（`_restore_publisher`）
- 治理通道：`u0_http_bridge.py:3052,4146-4216`、`u0_hsg_signal.py:276-290,389-432,767-840`、`u0_governance_consumer.py:274,646-760,904-1020,1755-2035,2206-2217,3258-3330,3360-3420`
- Homura：`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`（全文）、`.opencode/agents/Homura/prompt.md`（全文）
- 原型证据：`gap/wp4_source/rdcw_watcher.py:203-216`、`gap/wp4_source/freshness.py:82-114`、`gap/wp7_cold/reader.py:42-63`

### 5.3 逐字 task_id 台账

| 项 | 值 |
|---|---|
| 本叶 `subagent_type` | `general` |
| 本叶 `actual_agent_id` | 由拉起方 GL-LIFE 从 `task` 工具返回结果捕获并逐字回填至 `GL_LIFE_GROUP_CONTRACT.md §6`；本叶自述不构成 ID 证据 |
| 嵌套 | 未嵌套（本叶未向下拉起任何 subagent） |

### 5.4 本叶边界声明

- 本草案是**设计输入**，不是契约、不是裁决、不是闭合证据；所有 `[设计建议]` 在人类裁决前不得被下游当作既定口径。
- 本叶未跑 dev/live、未重启共享核/桥、未 pip 安装、未弹窗、未执行任何构建或测试脚本（全程只读文件 + 只读查询）。
- 本叶**未**对产品代码做任何修改；F-8（现行 Homura 直写）等现状违规点只登记、不修复——修复属后续执行批。
- 本叶设计成果的独立核对由 GL-LIFE 整合期与 P2 `L7 verify` 承担；**本叶不自审自判闭环**。

---

## 6. 给 GL-LIFE 的合并接口（建议）

1. **状态机**：L1 8 态为唯一全局态；本叶只补充 `journal_chain` 三值细分（`ok/torn_tail/corrupt`）与 `QUARANTINED` 的持久 marker 需求（F-3），合并时请写入 L1 §1.1/§1.2 的注记，不新增第 9 态。
2. **灾难矩阵**：直接取 §1.1；其中 D1/D4/D5/D6/D7/D8 与 L1 的冷启动/对账章节有交叠，合并时以「灾难触发」为入口、指向 L1 的片级/对账契约，不复制 L1 正文。
3. **降级 Homura**：§2.4 四态与 §2.5 队列是**独立治理面**；与 L1 发现侧状态正交。合并时请在 `lifecycle-plan.md` 明确「发现新鲜 ≠ 声明已正式化」。
4. **必须上呈的冲突**：F-8（现行直写 `.anchors`）与组级契约 §1.4 第 5 条冲突；请在整合报告中单列，交人类裁决（Q6），不得在整合中静默抹平。
5. **证据衔接**：本叶所有 `BLOCKED/UNDECIDABLE` 项（§4）应进入 GL-LIFE 的「未闭合清单」，由 L5 故障注入与 L7 独立核验逐项销号；未销号前不得写成已闭合。
