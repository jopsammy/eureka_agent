# GL-C · WP-08 · Leaf-3 通道 A 探针报告（W-VERIFY-1 / G-7 / F-2 / 边界 / 1e5）

- 日期：2026-11-15
- 角色：**Leaf-3（通道 A 探针叶）**；只做过饱和机械化测试 + F40 正式执行，**不做独立核验、不改产品代码、不写收口结论**
- 召回：执行前已加载 `G0-zero-mask-meta-discipline-ritual`（叶角色，读 `references/leaf.md`）；结论待 Leaf-4 独立核验 / GL-C 裁决，本报告不宣称 WP-08 闭合
- 组契约：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/GL_C_WP08_GROUP_CONTRACT.md`（§1 判据 / §4 红先证 / §5 时间墙）
- 变更档：`.trae/documents/20261115_模块14_WP08_对账边界.md`
- 四锚已读（原文，2026-11-15）：`.trae/specs/f37-anchor-discovery/tasks.md §2 WP-08`、`topology.md §10.6`、`checklist.md C-AD-14/16/18`；同族 `spec.md §13.3/§13.3.1`（8 态）
- 实现叶报告（只读）：`impl/wverify1/LEAF1_REPORT.md`、`impl/g7_f2/LEAF2_REPORT.md`

---

## 0. 结论先行（仅本叶范围）

| 案 | RED（反事实） | GREEN（正向） | F40 六值 | 说明 |
|---|---|---|---|---|
| **W-VERIFY-1** | 控制（关闭 `_reload_mmr`）持久化 **21**，断言「== 并集 41」必红 | 两子进程各 20 叶：shards=1 **41** / shards=8 **41**；sequential root == 单实例同序 root（逐字 `sha256:b16f4bbe…1d51`） | **PASS** | 真跨进程并发；器检：2 子进程 PID + exit0 + raw sqlite |
| **G-7 / C-AD-18** | 旧「仅长度校验」read_root 同注入下 **ready**，断言「非 ready」必红 | 注入后 `state=degraded` + `read_root` 抛 **`CUI-E-213`**；写回恢复 ready；G-1 旧代 ROOT ready + `rollback=older_checkpoint` | **PASS** | 注入：清空 `checkpoints` + 翻 ROOT 1 字节 |
| **F-2** | 旧 compat（忽略 `missing_content`）同 report **ok=True**，断言「ok=False」必红 | 删 CAS blob → `ok=false`、`reason=missing_content`、`missing_content=true`；兄弟路径仍 ok；写回恢复 | **PASS** | 器检：blob 行确实删除 |
| **rename** | 断言「rename 改了 anchor_id」必红 | path 变、`anchor_id/generation/body_hash` 不变、idempotency_key 不变 | **PASS** | D2 path-only rename |
| **>4KB** | 断言「>4KB 当 confirmed absence」必红 | 5120B 无头文档 → `oversize_blind` + `DEGRADED`、blind_spots=1、`is_confirmed_empty=False` | **PASS** | `PROBE_BYTES=4096` |
| **crc32c** | 断言「篡改帧仍过 crc」必红 | 篡改 payload → `replay_journal` 抛 **`CUI-E-301`**；未校验旧读者会接受 | **PASS** | 器检：篡改确实落库 |
| **C-AD-16(healthz)** | —（计时类，无产品红/绿反事实；以有界/平稳判据） | 2000 次调用：均值 **0.0116 ms/次**、峰值 **0.0129 ms/次**、4 段平稳、仍 ready | **PASS（仅 healthz 子项）** | 8 态词表另见 §6：**PARTIAL** |
| **1e5** | —（规模类） | 单写者 `apply_changes` **100000** 行，**2.126s**；persisted `leaf_count=100000`、live rows=100000 | **PASS**（持重活锁） | 不跑 1e6/1e7 |
| **C-AD-14** | — | 未测（依赖 WP-06） | **BLOCKED(pending_WP06)** | 见 §6；非 F40 案，未写 PASS |

- 正式执行全部经 **F40 唯一入口**；7 个轻案与 1e5 各一轮全绿（`counts={PASS:7}` / `{PASS:1}`）。
- **不宣称**：WP-08 整体闭合、W-VERIFY-1「多写者下 root/MMR 承诺安全」、C-AD-16 8 态全覆盖、C-AD-14 让路四项。独立核验归 Leaf-4。

---

## 1. 探针与执行命令

探针（写面内，全部新建）：
- `impl/probe/probe_wp08.py`：7 个轻案 + 1e5（`--case WVERIFY|G7|F2|RENAME|OVERSIZE|CRC|CAD16|SCALE`）
- `impl/probe/probe_wp08_worker.py`：W-VERIFY-1 子进程写者（`--mode green|red`，文件握手，`CREATE_NO_WINDOW`，无 pipe）
- `impl/probe/collect_facts_wp08.py`：只读事实采集（C-AD-14/16 可达性，非测试）

F40 轻案（7 案一轮）：
```text
python test_reports/_harness/test_entry_adapter.py ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=WVERIFY --case-id wverify1 ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=G7 --case-id g7 ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=F2 --case-id f2 ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=RENAME --case-id rename ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=OVERSIZE --case-id oversize4k ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=CRC --case-id crc32c ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=CAD16 --case-id cad16_healthz ^
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_WP08_CONTRACT_sec5" ^
  --evidence-dir <abs>\evidence\light_final_20261115T231031 --cwd D:\eureka_agent
```

F40 1e5（**持全局重活锁**）：
```text
python test_reports/_harness/heavy_case_lock.py run --owner GL-C-WP08 --timeout 300 -- ^
  python test_reports/_harness/test_entry_adapter.py ^
  --script <abs>\probe_wp08.py --script-arg=--case --script-arg=SCALE --case-id 1e5 ^
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_WP08_CONTRACT_sec5" ^
  --evidence-dir <abs>\evidence\scale1e5_20261115T231016 --cwd D:\eureka_agent
```

正式证据（只追加）：
- 轻案：`impl/probe/evidence/light_final_20261115T231031/`（`summary.json` run_id `20261115T151032Z_32048`，`counts={PASS:7}`，`wall_actual_total=7.488s`，`avail_mb=11235.3`）
- 1e5：`impl/probe/evidence/scale1e5_20261115T231016/`（run_id `20261115T151017Z_31404`；`heavy_case_last_run.json` owner `GL-C-WP08`、elapsed 3.831s、exit 0、锁 finally release）
- 逐案机器结果：`impl/probe/results/{WVERIFY,G7,F2,RENAME,OVERSIZE,CRC,CAD16,SCALE}.json`
- 事实采集：`impl/probe/results/facts_cad14_cad16.json`

---

## 2. W-VERIFY-1（最小用例：两 OS 子进程各写 20）

**机制**：每个 worker 进程独立 `ShardedIndex(data_dir, shards=…)`；文件握手同时起跑；RED 模式在 worker 内把 `_reload_mmr` 置 no-op（忠实复刻修复前「persist 自己陈旧链」）。

| 观察 | RED（reload off, shards=1） | GREEN-1（reload on, shards=1） | GREEN-8（reload on, shards=8, 并发） |
|---|---|---|---|
| `mmr_state.leaf_count` 求和 | **21** | **41** | **41** |
| live rows | 41 | 41 | 41 |
| per-shard | — | — | `[4,3,6,6,4,8,7,3]` |
| 子进程 | PID `24540`,`24408`（RED 控制） | exit 0 | exit 0 |

- 种子：先 1 个初始 anchor（`init-0000`），两写者各 20 → 并集 `1+40=41`。
- **RED 证明**：控制断言「control leaf_count == union(41)」→ `AssertionError: 21 != 41`（`red_proven=true`）⇒ 判据有区分力、旧行为必红。
- **root 一致**：sequential（A 完成再 B）与单实例同序追加逐字相同：
  - `seq_root = single_root = sha256:b16f4bbe8c96c8ca17c81aa8aade02e3e5b2a42e48a3d507269fd4c2be151d51`（41 叶）
- **诚实边界**：真并发下跨 shard 的 append 次序不确定，故并发支只断言 **叶数并集 + 行完整**；root 逐字一致只在 **deterministic sequential** 支成立（本报告不声称「并发 root 逐字一致」）。
- **器检**：2 个 worker PID、均 exit 0、raw sqlite 每 shard `mmr_state` 行存在、行数独立计数。

F40：`PASS`（墙 `wall_actual=4.141s` / case 120s；探针内 `3.662s`）。

---

## 3. G-7 / C-AD-18（ROOT↔checkpoint digest 交叉校验）

真实 sqlite workspace → checkpoint（`status=published`、`state=ready`、ROOT 32B、`root_binding==ROOT`、verify ok）→ 注入：`DELETE FROM checkpoints` + ROOT 首字节翻转 → 重开。

| 阶段 | 观察 |
|---|---|
| 注入器检 | `checkpoints=0`、`root_flipped=true`、`binding_unchanged=true`、`journal` 保留 |
| **RED（消融）** | 旧「仅长度校验」`read_root` 替换后重开：`state=ready`；断言「legacy 非 ready」→ `AssertionError`（`red_proven=true`） |
| **GREEN** | 真实 `read_root` 交叉校验：`state=degraded`、`root_pointer.stale or degraded=true`、直接 `read_root()` 抛 **`CUI-E-213`** |
| 恢复 | 写回正确 ROOT → `ready`、`read_root==原文` |
| G-1 回归 | 两代 checkpoint，ROOT 指回旧代 digest → **ready**、`root_pointer.rollback == "older_checkpoint"` |

F40：`PASS`（墙 `0.54s` / 探针内 `0.324s`）。分层口径沿用 Leaf-2：registry 缺失 + ROOT 篡改 = storage `CUI-E-213` → 非 ready；registry 非空 = api 层 PRE-F1（本叶未重复其专项，见 Leaf-2 §2）。

---

## 4. F-2（compat.verify 消费 missing_content）

真实 sqlite workspace → checkpoint（`a0.md`+`a1.md`）→ 依 tree entry `object_oid` 删 `a0.md` 的 CAS blob → `compat.TrackARuntime.verify`。

| 阶段 | 观察 |
|---|---|
| baseline | `ok=true`、`reason=None`、ready |
| 器检 | blob 行删除成功（`COUNT=0`）；`runtime.verify` report `ok=false` 且 `missing_content==["a0.md"]` |
| **RED（消融）** | 旧 compat（只读 `hash_mismatch`/`missing`）同 report：`ok=True`；断言「ok=False」→ `AssertionError`（`red_proven=true`） |
| **GREEN** | 真实 compat：`ok=false`、`reason=missing_content`、逐条 `missing_content=true`；未受影响 `a1.md` 仍 `ok=true` |
| 恢复 | 写回 CAS 行 → `ok=true`、`reason=None` |

F40：`PASS`（墙 `0.535s` / 探针内 `0.267s`）。

---

## 5. rename / >4KB / crc32c

### 5.1 rename（D2 path-only）
`AnchorD2.extract(headerdoc, "docs/old-name.md")` → `apply_change({"op":"rename","from":"docs/old-name.md","path":"docs/new-name.md"})`：

| 判据 | 实测 |
|---|---|
| 旧路径消失 / 新路径出现 | true / true |
| `path` 变更 | true |
| `anchor_id` 不变 | true |
| `generation` 不变 | true |
| `body_hash` 不变 | true |
| idempotency_key rename-invariant | true（`id,body_hash,content_oid,claim_type,generation,scope` 相同 → 同 key） |
| **RED** | 断言「rename 改了 anchor_id」→ `AssertionError`（`red_proven=true`） |

F40：`PASS`（墙 `0.528s` / 探针内 `0.059s`）。

### 5.2 >4KB
5120B 文档（首 4KB 无 ```` ```anchor-header ````）：`probe_bytes → (hit=False, examined=4096)`。

| 判据 | 实测 |
|---|---|
| status | `oversize_blind` |
| source_state | `DEGRADED` |
| policy | `probe_miss` |
| blind_spots / view.blind_count | 1 / 1 |
| `is_confirmed_empty()` | **False**（盲区 ≠ 确认无锚点） |
| **RED** | 断言「>4KB 当 confirmed absence」→ `AssertionError`（`red_proven=true`） |

F40：`PASS`（墙 `0.541s` / 探针内 `0.021s`）。

### 5.3 crc32c
真实 `SqliteStorage` append 1 帧 → close（durable 模式批提交）→ raw sqlite 把 payload 改为合法 JSON 但字节不同（`payload.i 1→9`），crc 列保持原值。

| 判据 | 实测 |
|---|---|
| 器检 | journal 1 行、篡改已落库、payload 已变、原 crc 匹配原 payload、篡改后 crc 不匹配 |
| 旧未校验读者 | 能 `json.loads` 篡改帧（说明「静默接受」风险真实） |
| **RED** | 断言「篡改帧仍过 crc」→ `AssertionError`（`red_proven=true`） |
| **GREEN** | `replay_journal()` 抛 **`CUI-E-301`** |

F40：`PASS`（墙 `0.54s` / 探针内 `0.089s`）。

---

## 6. C-AD-16（healthz O(1)）与 8 态可达性

### 6.1 healthz O(1)（F40 PASS）
ready runtime → 2000 次 `health()`（4×500 段）：

| 指标 | 实测 |
|---|---|
| 每段总耗时 | `5.86 / 5.33 / 5.49 / 6.43 ms` |
| 每调用均值 | **0.0116 ms** |
| 每调用峰值 | **0.0129 ms** |
| 有界（<5ms/次）+ 段间平稳 | true / true |
| 调用后状态 | 仍 `ready` |

结构旁证：healthz 路径 = `read_root()` 点查 + 已缓存的 journal recovery code + host workspace id + freshness snapshot，均 O(1)，无全表扫描。**只声明 healthz 子项；不声明 C-AD-16 整体 PASS。**

### 6.2 8 态词表可达性（**PARTIAL / UNDECIDABLE**，不硬凑）
`facts_cad14_cad16.json`（只读采集）：

| 项 | 结果 |
|---|---|
| 契约 `source_state` 枚举 | 8（FRESH/STALE/DEGRADED/UNKNOWN/REBUILDING/INITIALIZING/QUARANTINED/DRAINING） |
| `modules/**` 静态字面量扫描到的内部产生者 | 仅 **FRESH / DEGRADED**（`u0_anchor_d2`） |
| 其余 6 态 | 未发现内部字面量产生者；仅可作为调用方传入值 pass-through（动态拼接赋值未被静态扫描覆盖，故只判 PARTIAL） |
| `INITIALIZING`/`DRAINING` | **无来源** → 8 态全覆盖 **UNDECIDABLE/PARTIAL** |

⇒ **C-AD-16 不得写 PASS**：healthz 子项 PASS，8 态覆盖子项 PARTIAL（INITIALIZING/DRAINING 等无 repo 内来源）。也未把 shard reader 词表（`SHARD_STATES` 7 值）冒充 source_state 8 态。

---

## 7. 1e5（单写者规模；持全局重活锁）

| 指标 | 实测 |
|---|---|
| 输入 | `ShardedIndex(shards=8).apply_changes(adds=100000)`，validate=False |
| `processed` | **100000** |
| `apply_changes` 耗时 | **2.126 s** |
| persisted `leaf_count`（raw sqlite 求和） | **100000** |
| persisted live rows | **100000** |
| per-shard | `[12540,12557,12551,12507,12492,12443,12422,12488]` |
| root | `sha256:789e0de9f2c5…`（`sha256:` + 64 hex） |
| F40 | **PASS**，`wall_actual=3.124s`（探针内 `2.585s`）；整轮 3.141s |
| 重活锁 | owner `GL-C-WP08`，preflight avail 11182MB / disk 44.61GB / CPU 26.1%，finally release（`status={held:false}`） |

未跑 1e6 / 1e7。

---

## 8. C-AD-14（让路四项）—— **BLOCKED(pending_WP06)**

- 依赖：C-AD-14 四项（preempt p95≤50ms / 注入 ratio≤2.0 / slice≤20s / RSS<1GB）需要**对账器 + `ShardManifest.input_watermark`**，属 WP-06（GL-A）。
- 事实：`landing/GL_A/WP06/` 仅有 `GL_A_WP06_GROUP_CONTRACT.md`，**无 return/impl 产物**；`tasks.md` WP-06 行 = **进行中（W5；GL-A）**。
- 结论：**BLOCKED(pending_WP06)**；四项 `measured=false`（`facts_cad14_cad16.json` 四指标均为 `null`）。**未写 PASS、未编造最小对账器水位来源。**

---

## 9. 测试缺陷登记（D-T 纪律；不改产品）

| ID | 类别 | 现象 | 处置 |
|---|---|---|---|
| TD-1 | `D-T1` oracle 接线错误 | 首轮 G7 的 RED 辅助断言写成了「断言旧行为 ready」，导致「错误期望未失败」→ RED 未被证明（产品 GREEN 本身已全绿） | 改为断言错误命题「legacy 非 ready」，同注入下 `AssertionError` → `red_proven=true`；经 F40 重跑得 PASS |
| TD-2 | `D-T2` 器械/夹具可见性 | 首轮 CRC 在 `storage.close()` 前用独立连接读 journal，durable 批提交未落盘 → 「row missing」（非产品缺陷） | 改为 append→close→篡改→reopen→replay；F40 重跑 PASS |

两处均为**测试代码缺陷**，未转写为产品红/绿；首轮证据目录 `evidence/light_20261115T230927`（含 G7/CRC FAIL）保留，**被 `light_final_20261115T231031` 全绿轮取代**。

---

## 10. 时间墙 / 资源 / 纪律

- 每案代码级墙：`threading.Timer(116s)` hard stop + `CaseDeadline`（case ≤116s）+ `StepDeadline`（step ≤30s）+ stall 30s；`finally` 清理 temp；1e5 写 `PROGRESS` heartbeat。
- F40：case 120s / whole 300s / step 30s / stall 30s；`--approved-overrun --approval-ref GL_C_WP08_CONTRACT_sec5`；`CREATE_NO_WINDOW`；文件重定向（无 PIPE）。
- 资源：轻案轮 avail 11235MB；1e5 轮 avail 11182MB；无 >1GB 进程；未跑 dev/live、未重启核/桥、未 pip；未按名杀进程（worker 由父进程 wait / 退出）。
- 未跑 1e6/1e7；1e5 持锁。

---

## 11. 实际写过路径（本叶自证）

1. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/probe/probe_wp08.py`（新建）
2. `.../impl/probe/probe_wp08_worker.py`（新建）
3. `.../impl/probe/collect_facts_wp08.py`（新建）
4. `.../impl/probe/results/{WVERIFY,G7,F2,RENAME,OVERSIZE,CRC,CAD16,SCALE,facts_cad14_cad16}.json`（探针/事实产物）
5. `.../impl/probe/evidence/light_final_20261115T231031/**`（F40 轻案七件套证据）
6. `.../impl/probe/evidence/scale1e5_20261115T231016/**`（F40 1e5 证据）
7. `.../impl/probe/evidence/light_20261115T230927/**`、`light2_20261115T230953/**`（首轮/调试轮证据，保留）
8. `.../impl/probe/LEAF3_REPORT.md`（本文件）

未写：产品代码、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。未修改其他支线证据。

---

## 12. 残留 / 交 GL-C 与 Leaf-4（不宣称闭合）

| ID | 内容 | 去向 |
|---|---|---|
| W-VERIFY-1 独立核验 | 本叶为通道 A 探针（自建 oracle）；root/MMR 多写者安全须 Leaf-4 独立 harness 复跑 | Leaf-4 |
| W-VERIFY-1 并发 root | 真并发只证叶数并集 + 行完整；逐字 root 一致只在 deterministic sequential 支成立 | GL-C 裁决口径 |
| G-7 分层 | registry 缺失场景由 storage 承担；registry 非空场景归 api PRE-F1（本叶未重跑 PRE-F1 专项） | Leaf-4 / GL-C |
| C-AD-16 | healthz O(1) PASS；8 态 source_state 全覆盖 **PARTIAL/UNDECIDABLE**（INITIALIZING/DRAINING 等无内部生产者） | GL-C（需 WP-05/06 来源或改写判据） |
| C-AD-14 | **BLOCKED(pending_WP06)**；四指标未测 | WP-06 返回后重开 |
| 1e5 结论边界 | 仅单写者 `apply_changes` 1e5；未跑 1e6/1e7；未做并发 1e5 | 后续 / WP-06 |
| 整体闭合 | 本叶不宣称 WP-08 / W-VERIFY-1 / C-AD-16 / C-AD-14 闭合 | GL-C |

---

## 13. F40 六值汇总（本叶实际执行）

| 轮 | 案 | status | wall_actual |
|---|---|---|---|
| light_final（run `20261115T151032Z_32048`） | wverify1 | PASS | 4.141s |
| | g7 | PASS | 0.54s |
| | f2 | PASS | 0.535s |
| | rename | PASS | 0.528s |
| | oversize4k | PASS | 0.541s |
| | crc32c | PASS | 0.54s |
| | cad16_healthz | PASS | 0.541s |
| scale1e5（run `20261115T151017Z_31404`） | 1e5 | PASS | 3.124s |

六值计数：`PASS=8 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`（轻案 7 + 1e5 1）。
**未列入 F40 的两项**：C-AD-14 = `BLOCKED(pending_WP06)`（依赖缺失，非 F40 案）；C-AD-16 8 态 = `PARTIAL/UNDECIDABLE`（无来源，非 F40 案）。
