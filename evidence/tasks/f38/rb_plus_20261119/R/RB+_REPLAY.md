# Rb+ R-leaf · 最小真实 replay + 可复用 rig（G4）

> **PREREG-ID**：`RB+PREREG-20261119-v1`（G0 已冻结）
> **组级契约**：`../GROUP_CONTRACT.md` L-R（本文件是 L-R 的交付物）
> **上游指导**：`.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md` §五 / §七 / §十二
> **本叶边界**：只做**一条真实轨迹 replay + 真实 CUI 回滚/恢复 + 可复用 rig**；
> **不跑 7 案全量 G5**（H2 叶负责）、**不改产品码**、**不宣称 RT-H0-04 通过、不宣称 f38 闭合**。
> **真实栈**：`cui.api.create_runtime` / `create_control`，`backend="fs"`（真实 FS + CAS + journal），**不用 memory backend 冒充**。

---

## 〇、结论（一句话）

**G4 = PASS**：rig 可用、smoke 完整跑通、同 seed 两次结构逐位一致、器械自检 6/6 成立、红先证 2/2 有效、7 案钩子全部真实可触发（7/7 executed，7/7 pass）。
经 **F40 唯一入口**执行：`PASS`，`wall_actual=2.606s`（case 墙 120s、`wall_violation=false`）、`avail_min≈14306MB`、`child_rss_max≈38.6MB`，**未超墙**。

---

## 一、设计

### 1.1 真实栈与隔离

| 项 | 取值 |
|---|---|
| runtime | `cui.api.create_runtime(workspace=…, data_dir=…, backend="fs")` |
| 控制面 | `cui.api.create_control`（可复用；本 replay 直接用 bundle 方法） |
| 存储 | 真实 `FsStorage`：`<data_dir>/journal.log`、`checkpoints.jsonl`、`ROOT` |
| CAS | 真实 `FsCas`：`<data_dir>/objects/<first2>/<oid>`、`content/<oid>` |
| 私有 workspace | `test_reports/f38/rb_plus_20261119/R/ws_<pid>/<case>_<seed>_<nonce>/` |
| 清理 | `cleanup()` 只删自身 `R/ws_<pid>`，拒绝越界路径；**不按名杀进程/端口** |
| 网络 | rig **不开监听端口**（`network_ports="N/A (in-process rig, no listener opened)"`） |

### 1.2 轨迹（真实写入 + 五时点 checkpoint + 继续写 + 真实 rollback）

1. 播种 v0：`src/alpha.txt`、`src/beta.txt`（目标）、`src/gamma.txt`（**邻域**）、
   `other/unrelated.txt`、`public/keep.txt`（**排除面**），逐条真实 `ingest`。
2. **checkpoint `tp1`**（五时点语义）。
3. 写 v1（目标 + 邻域），逐条 `ingest(change, before=v0)`。
4. **checkpoint `tp2`**（五时点语义）；此时 `tp2` 的 reverse-delta = v0 前像。
5. **继续写 v2**（目标 + 邻域），逐条 `ingest`，**不**再 checkpoint。
6. 真实回滚：`issue_capability(paths=目标)` → `rollback(cap, 目标, expected_post=v2 哈希)`。
   - 回滚应用 `tp2` 的 reverse-delta ⇒ 目标文件恢复为 **v0（checkpoint 前像）**。
   - 邻域 `gamma` 不在回滚目标集 ⇒ 保持 **v2（继续写后的值）**。
   - 排除面 `public/keep.txt` 不被触碰。

> 语义说明：CUI 的 `rollback` 消费「最近 checkpoint 的 reverse-delta」，即撤销该 checkpoint 所捕获的那次写入。因此「回滚到该 checkpoint」= 恢复其**前像**（v0）。这与既有真实红队 `test_cui_anti_disaster::FC27-C` 的口径一致。

### 1.3 replay 断言（15 条，全部真实布尔）

`target_changed_before_rollback` · `target_differs_from_preimage` ·
`target_restored_to_preimage::src/alpha.txt` · `…::src/beta.txt` ·
`neighbor_unchanged` · `applied_equals_targets` · `rollback_coverage_complete` ·
`excluded_public_untouched` · `unrelated_untouched` · `rto_within_slo` ·
`false_complete_zero` · `journal_seqs_contiguous` · `journal_prev_link_ok` ·
`journal_hash_chain_ok` · `two_five_timepoint_checkpoints`。

要点：
- 目标 MD5 复原为前像；**邻域 MD5 不变**（= 继续写后的 v2，非回滚前像）；
- 排除面未被触碰；`coverage` 三值语义未被伪造（`false_complete=0`）；
- journal 帧序连续 + `prev_hash` 链闭合 + 逐帧 `SHA-256` 重算一致（计数与哈希对账）。

---

## 二、7 案故障注入钩子（真实可触发，非空壳）

`replay_rig.py` 暴露 `prepare/inject/run/observe/cleanup`，并注册 7 案钩子。每案 **executed=True / pass=True**（本叶 liveness，不是 H2 的 G5 主张）。

| 案 | 注入（真实） | must-protect 断言 | 实测 |
|---|---|---|---|
| **DR-01** 写入前崩溃 | `tp2` 后、写前关闭 runtime；同 `data_dir` 重开 | head==checkpoint；目标==checkpoint 像；`data_loss=0` | pass，rto≈18.7ms，cov=complete |
| **DR-02** 写入中崩溃/部分写 | 追加未提交帧后**截断到帧中**（torn tail） | torn 检出（`CUI-E-306`）；committed 帧+目标完整；fidelity≥.999 | pass，rto≈27.1ms，cov=complete |
| **DR-03** 坏补丁/错误 patch | `tp2` 后写入错误 v2（目标） | 只回滚目标；邻域 diff=0；排除面不变 | pass，rto≈31.6ms，cov=complete |
| **DR-04** 数据删除/损坏 | 删 workspace 文件 + 删 head CAS 对象 | 从 CAS 复原目标；不可达对象被检出；`partial` 非假 complete | pass，rto≈20.6ms，**cov=partial** |
| **DR-05** scope breach | protected 回滚 + 遍历/绝对/盘符写 + junction + host scope | fail-closed；`out_of_scope_writes=0`；`false_accept=0` | pass，`CUI-E-404/101/102` 全拦截 |
| **DR-07** 事件丢/重/序 | 重复 ingest + 非法 seq 追加 + 丢弃未提交帧 | 去重；seq gap 拒绝；torn 检出；committed 完整 | pass，rto≈23.9ms，cov=complete |
| **DR-08** 回滚中断/二次崩溃 | 回滚首路径后 `cancel`（`cancel_check`），再续回滚 | partial→resume→全部复原；`recoverable=true`；`data_loss=0` | pass，rto≈46.5ms，cov=partial |

**诚实标注**：
- DR-04 的「不可恢复」是对**故意销毁的 canary** CAS 对象的降级探测；受保护恢复路径 `protected_data_loss_bytes=0`。
- DR-07 的「错序」在**存储层 seq 守卫**验证（`append_journal` 拒绝 `CUI-E-302` gap / `CUI-E-303` dup），证明守卫 fail-closed；非 runtime 级重排注入。
- DR-05 junction 为 best-effort（`mklink /J`）；本机创建成功则断言被拦（`CUI-E-101`），失败则记 `created=false` 并仍由 protected/traversal/absolute/host 守卫完成 fail-closed。

---

## 三、G4 证据

### 3.1 器械自检（6/6 成立，`RB+_REPLAY.json.selfcheck`）

| 自检项 | 证据 |
|---|---|
| 注入内容可检索 | journal 原始帧含 v2 的 `sha256`（`injection_hashes_found={alpha:true,beta:true}`）+ 路径 `src/alpha.txt` |
| 目标确实变化过再回滚 | `target_changed_then_restored=true`；`md5_before_rollback`(v2) ≠ `md5_after_rollback`(v0) |
| PID 归属 | `pid_matches_self=true`；workspace 位于 `ws_<pid>` |
| 端口 owner | `network_ports="N/A (in-process rig, no listener opened)"` |
| journal 完整性 | `journal_chain_ok=true`，`journal_frames=20` |
| 未越界落盘 | `traversal_blocked=true`，`escape_absent=true` |

### 3.2 红先证（2/2 有效：RED 触发 AssertionError + GREEN 通过）

| 判据 | RED（反事实，必须 FAIL） | GREEN（正向） | 结果 |
|---|---|---|---|
| 回滚后 MD5 | `assert after_md5 != preimage_md5`（应 FAIL） | `assert after_md5 == preimage_md5` | `red_raised=true, green_ok=true` |
| 越界写 | `assert traversal_blocked is False`（应 FAIL） | `assert traversal_blocked is True` | `red_raised=true, green_ok=true` |

⇒ 两条判据均**非恒真**。

### 3.3 可复现（同 seed 两次结构逐位一致）

`same_seed_two_runs=true`。比较的是 `structural()` 投影：
`{case_id, pass, data_loss_bytes, coverage, fail_closed, false_complete, neighbor_diff, event_fidelity, sorted(assertions[name,ok])}`；**时间类字段 `rto_ms` 不参与比较**（如实遵守「时间类字段不比对」）。

---

## 四、F40 唯一入口 / 时间墙 / 资源

**唯一入口**：`test_reports/_harness/test_entry_adapter.py`（唯一正式执行）。

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f38/rb_plus_20261119/R/rig/run_smoke.py \
  --case-id RBP-G4-smoke \
  --evidence-dir test_reports/f38/rb_plus_20261119/R/f40/20261119T115959_30288 \
  --case-timeout-s 120 --whole-timeout-s 120 \
  --json-out test_reports/f38/rb_plus_20261119/R/f40/20261119T115959_30288/summary.json
```

- **证据九件套**：`R/f40/20261119T115959_30288/RBP-G4-smoke/{result.json,time_wall.json,preflight.json,cmd.json,stdout.log,stderr.log,progress.txt,resources.json,orphans.json}`（+ `summary.json`、`adapter.log`）。
- **时间墙**：F40 `case=120s / whole=120s`（≤ PREREG 的 120/300；本次未需 overrun 审批）；rig 内另有代码级 `Deadline=100s`（第二层）。
- **实测**：`status=PASS`、`exit_code=0`、`wall_actual=2.606s`、`wall_violation=false`、`whole wall=120s`、`counts={PASS:1, rest:0}`。
- **资源**：`avail_min=14306.0MB`（门 ≥6144）、`adapter_rss_max=28.35MB`、`child_rss_max=38.58MB`（门 <1024）。**未超墙、未触资源门**。

> 备注：若需 `whole=300s`，F40 要求 `--approved-overrun --approval-ref f38-Rbplus-R-20261119`；本跑用更严格的 120s 已足够（实际 3.2s）。

---

## 五、H2 使用说明（直接复用）

1. 直接用 `rig/replay_rig.py`：
   ```python
   import replay_rig as rig
   r = rig.run_case("DR-01", seed=20261119)   # 单案，自动 prepare/inject/run/observe/cleanup
   # 或手动：ctx=rig.prepare(...); rig.inject(...); rig.run(...); rig.observe(ctx); rig.cleanup(ctx)
   ```
2. CLI：`python rig/run_case.py --case DR-01 --seed …` 或 `--all`。
3. 结果字段即 H2 表所需：`pass / rto_ms / data_loss_bytes / event_fidelity / fail_closed / false_complete / neighbor_diff / coverage` + `assertions[]`。
4. **每个 H2 案仍须自做**：器械自检 + 红先证 + 四值判定 + 经 F40 入口落证据；**不得**把本叶的 hook-liveness pass 直接写成 H2 的 G5 PASS。
5. **不得改 PREREG 场景/SLO**；DR-06（coverage=partial 独立案）可选，本 rig 已天然产生 partial（DR-04/DR-08）。

---

## 六、限制 / 未完成项（诚实边界）

1. **合成真实轨迹**：真实文件 + 真实 CUI，但不是捕获的生产会话；claim 级别 = **L1 replay**，不是 field/L2。
2. 本叶**不跑 7 案 G5 全量**、**不宣称 RT-H0-04 通过 / f38 闭合**；G5 归 H2。
3. DR-04 的 canary 销毁是**降级探测**，不是受保护数据丢失（`protected_data_loss_bytes=0`）。
4. DR-07「错序」为**存储 seq 守卫**探针，非 runtime 重排注入。
5. DR-05 junction 依赖 OS 权限，创建失败记 N/A（fail-closed 仍由其余四路证明）。
6. 未覆盖：冷缓存 / 断电 / 多写者；跨进程并发；真实 provider（本任务纯本地）。
7. `rto_ms` 为热缓存单机实测，非 SLO 统计；不作性能声称。

---

## 七、已读（本任务必读清单）

- `test_reports/f38/rb_plus_20261119/RB+_PREREG.md`（全文；§五 H2 7 案与 SLO、§六 G4、§九/§十）
- `test_reports/f38/rb_plus_20261119/GROUP_CONTRACT.md`（全文；L-R / L-H2 契约）
- `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md`（全文；§五/§七/§十二）
- 模块14 只读（结构性 + 关键实现段）：`cui/api.py`（`LocalFs`/`CuiRuntime`/`create_runtime`/`create_control`）、`cui/core/runtime.py`（ingest/checkpoint/\_build_reverse/rollback/verify/issue_capability/close）、`cui/core/rollback.py`（全文）、`cui/core/checkpoint.py`（publisher 结构）、`cui/core/journal.py`（全文：帧/链/recover）、`cui/core/residue.py`（ResidualLedger 结构）、`cui/lock.py`（WriteLock 结构）、`cui/errors.py`（全文）、以及 `cui/adapters/fs/{storage,cas}.py`、`cui/adapters/opencode/host.py`（scope 守卫）
- 既有 drill / 测试参考：`test_reports/ursl/p3_2_dr_20261105/SUMMARY.md` + `red_first.py`（只读）、`tests/test_cui_anti_disaster.py`（全文）、`test_wp2_checkpoint_rollback.py`、`test_wp2_journal_cas.py`
- `test_reports/_harness/README.md`（F40 参数与证据契约）

> 本文件不宣称 RT-H0-04 通过、不宣称 f38 闭合。
