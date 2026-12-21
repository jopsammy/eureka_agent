# f37-anchor-discovery · 场景发散 B（长尾 / 运营）

- 角色：**场景发散 B（长尾 / 运营）**
- 性质：**只做场景与脚本大纲**；不执行、不改产品、不跑 1e6、不跑 dev/live、不弹窗。
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md,topology.md,tasks.md,checklist.md}`；`test_reports/f37/drift/anchor-discovery/landing/GL_A/{WP02,WP05,WP06,WP09}/**`、`landing/GL_B/{WP03,WP04}/**`、`landing/GL_C/{WP07,WP08}/**`；`test_reports/_harness/README.md`；`AGENTS.md §4.13/§4.15/§4.16`。
- 本文件**不产生任何 PASS / FAIL / 闭合声明**；`P0/P1/P2` 是规划优先级，不是执行结论。
- 本组只覆盖**长尾 / 运营处置面**；核心 10 类生命周期场景的逐环复算归 A 组，对抗/故障注入归 C 组，本组只做运营长尾、人工处置、预算/保留、集群/多实例、UI/会话与注入载体。

## 【强制召回块 · 逐字保留并向下传递】

> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

---

## 1. 分类总览

| 分类 | 代号 | 案数 | 覆盖的长尾/运营面 |
|---|---|---:|---|
| 人工锚点 / 迁移导入 / 净化 | OPS | 7 | 任意路径手写、imported、rename/delete、scope 迁移、冲突、quarantine、净化批 |
| Homura 降级与 pending | HOM | 3 | Homura 停摆、非 Homura 直写、pending 队列满/幂等 |
| 多写者 / 多实例 / 集群 | MW / CLU | 5 | 两实例并集、20/20、锁与只读、跨片 2PC、多会话隔离 |
| 规模 / 对账预算 / 资源 | SCL / REC | 6 | 1e5、1e6 包线、超规模诚实性、预算耗尽、让路、overflow/停机窗 |
| 冷启动 / 分片 / not_ready | COL | 4 | 首启不阻塞、半片/resume、五值、manifest 回退 |
| retention / compaction / GC | RET | 3 | soft delete/tombstone、pack prev 链、代际 GC |
| UI / MDLT / 会话 / 注入载体 | UI | 5 | 前置门、提示词注入、会话边界、长会话 compaction、降级文案 |
| 环境边界 | ENV | 5 | >4KB、symlink/UNC/ADS、权限/占用、磁盘满、时钟漂移 |
| 可观测 / 契约运营 | OBS / GOV | 2 | 8 态 + healthz、契约版本/双喂/双拒绝 |
| **合计** | — | **40** | — |

---

## 2. 通用约定（所有案共用）

### 2.1 执行入口与时间墙

- **唯一入口**：一切正式执行/复跑/取证必须经 `test_reports/_harness/test_entry_adapter.py`；本大纲中的脚本只是**骨架**，不得直跑产出闭合证据。
- 默认墙：`case=120s` / `whole=300s` / `step=30s` / `stall=30s`；`>120s` 须 `--approved-overrun --approval-ref`；`>300s` 须 `--human-approved --approval-ref`；`>5min` 单轮另需人类对该轮显式授权。
- **1e6 / >30s 磁盘重活**：先取 `test_reports/_harness/heavy_case_lock.py`；全机同一时刻只允许 1 个重活；锁忙时 `BLOCKED`，不得绕过。
- 资源门：`avail≥6144MB`；本进程树 RSS 默认 `<1024MB`（重载运行器例外须审批，最高 1536MB）；`finally` 精确清理本实例 PID/端口/浏览器；不按进程名/端口模糊杀。
- 无窗：子进程 `creationflags=0x08000000` / `windowsHide`；不弹窗。
- 证据九件套：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；缺证据不得 PASS。
- 六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；超时/未观测绝不写成空/False/空数组。

### 2.2 红先证与器械自检

- 每案至少 1 条 RED（反事实断言，期望 `AssertionError`）+ 1 条 GREEN（正向通过）；记录 `red_ok / green_ok / non_tautological`。
- 观测类案在报结论前先交器械自检：目标 DOM 锚点命中数 >0、注入内容核侧可检索、目标 PID/端口 owner 与预期一致、`timeOrigin` 已变（reload 类）。
- 任一自检不成立 → `UNDECIDABLE`，不得报产品红/绿。

### 2.3 不写面

- 不写 `public/**`、`.eureka/**`（全树）、`.anchors/**`、`cherry/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。
- 本组只写 `test_reports/f37/drift/anchor-discovery/scenarios/B/**`。
- 所有“发现/降级”路径必须只产 pending；`.anchors/**` 只允许 Homura 经 `governance_submit(anchor)` 写入。
- 任何“无锚点”文案必须在 `items==0 ∧ coverage=complete ∧ not_ready=0 ∧ timeout=0` 时才允许；否则必须表达“未就绪/不可判定/盲区”。

### 2.4 脚本骨架约定

- 全部骨架文件带 `skeleton_main` 守卫：未加 `--implemented` 时只输出 `BLOCKED(skeleton_only)`，**不触碰产品代码、不写证据、不 spawn**。
- `--list` 只列本文件登记表；`--dry-run` 只打印前置/断言计划。
- 每个 case 的函数名 `run_<case_id 小写，替换 - 为 _>`；实现后必须接入 F40 唯一入口，不得直跑。

---

## 3. 场景卡

### 3.1 人工锚点 / 迁移导入 / 净化（OPS）

#### B-OPS-01 任意路径手写锚点
- **优先级/风险**：P1 / M
- **前置**：临时 workspace；索引就绪（`FRESH` 或显式 `DEGRADED`）；准备 5 份 F701 型最小反例：非 `.md`、非注册前缀、深层目录、中文路径、`.eureka/` 类路径各一。
- **动作**：写入合法 `anchor-header`；发 `ChangeRecord(add)`；按 `anchor_id` 与 `path` 查询；构造注入段；删除 header 后再发 `modify/delete`。
- **预期不变量**：任意路径可发现、`recall=1.0`；不得依赖后缀/固定目录/registry 前缀；`origin=declared`；`source_state` 非 `UNKNOWN`；删除后候选消失且注入口径同步；`.anchors` 零写。
- **证据**：`f701_recall.json`（5 份前后对照）、`candidate_rows.json`、`injection_segment.json`、`anchors_write_scan.txt`。
- **红先证**：RED = 保留旧“仅 `.md` + 前缀”过滤器，合法 header 必须漏检；GREEN = 去掉过滤器后命中。
- **脚本骨架**：`scripts/b_manual_import_purify.py::run_b_ops_01` → `preflight() → make_workspace(5 paths) → write_header() → ingest(add) → query() → assert(recall==1.0) → delete_header() → assert(gone) → evidence()`；`finally: cleanup()`。

#### B-OPS-02 迁移 / 复制导入
- **优先级/风险**：P0 / H
- **前置**：来源 workspace 含 declared 锚点；目标 workspace 空索引；导入包带 `anchor/v1` 与来源 scope/证据。
- **动作**：执行导入（含 `apply=True` 直活尝试）；查询活跃集；在目标仓重新声明同内容为新代；再查询。
- **预期不变量**：`origin=imported`；导入即 `quarantined(imported)`，**不得进入活跃集**；`apply=True` 必须显式拒绝（RED）；不继承来源 scope/证据；本仓新代重声明后才活跃；导入不得产生 `.anchors` 直写。
- **证据**：`import_result.json`（拒绝码）、`pending_imported.json`、`active_before_after.json`、`anchors_write_scan.txt`。
- **红先证**：RED = 去掉 quarantine 守卫，imported 必须进入注入；GREEN = 加回后不进入。
- **脚本骨架**：`run_b_ops_02` → `make_source() → export() → import(apply=True) → assert(rejected) → assert(active==0) → redeclare(new_gen) → assert(active==1) → evidence()`。

#### B-OPS-03 rename / move / delete 人工操作
- **优先级/风险**：P0 / H
- **前置**：锚点 `p`（同内容、同 size、不同目录）；目标路径已存在案例；case-only 重命名案例；跨卷模拟案例。
- **动作**：发 `rename{from,to}`、`delete{path,before_hash}`；查旧/新 path；构造注入；不配对时观察状态。
- **预期不变量**：`op=rename ⇔ from 存在`；纯移动 `anchor_id/generation/body_hash` 不变，仅 path 迁移；目标已存在 → `BLOCKED(rename_target_exists)`；case-only 由对账发现；跨卷按 `content_oid` 配对且显式非原子；`delete` 必带 `before_hash` 并留 tombstone；未配对 → `DEGRADED(unpaired_rename)`，不得静默当 delete+add。
- **证据**：`rename_cases.json`、`old_new_query.json`、`delete_tombstone.json`、`injection_after.json`。
- **红先证**：RED = rename 缺 `from` 仍被接受 / id 被改 / 旧 path 仍活跃；GREEN = 逐项拒绝或保持身份。
- **脚本骨架**：`run_b_ops_03` → `seed(p) → rename(p→q) → assert(id/gen/body_hash same) → assert(old=none,new=hit) → target_exists_case() → assert(BLOCKED) → delete(q,before) → assert(tombstone+no injection) → evidence()`。

#### B-OPS-04 scope 变更 / 索引键迁移
- **优先级/风险**：P1 / H
- **前置**：锚点 `a` 在 scope `s1`；`scope_idx(scope,claim_type,status)` 已建；准备同 id 同代改 scope 的反例。
- **动作**：执行 scope 变更（应走新代 + `supersedes`）；按旧/新 scope 范围查询；注入。
- **预期不变量**：scope 变更只能新 generation + `supersedes`，旧代 archived；不得同代原地改 scope；`scope_idx` 查询新 scope 命中、旧 scope 零活跃；注入只含新代；同一 `anchor_id` 不得双 active。
- **证据**：`scope_transition.json`、`scope_range_query.json`、`injection_scope.json`。
- **红先证**：RED = 允许同代改 scope 后旧 scope 仍返回；GREEN = 新代隔离后旧零新一。
- **脚本骨架**：`run_b_ops_04` → `seed(s1) → change_scope(s1→s2) → assert(old_scope==0) → assert(new_scope==1) → assert(generation+1 & supersedes) → evidence()`。

#### B-OPS-05 未知 / 多 scope 与重复 id 冲突
- **优先级/风险**：P1 / M
- **前置**：未知 scope；同时声明两个 scope 的同一 id；同代异内容；完整/断裂的 `supersedes` 链各一。
- **动作**：逐类 ingest；查询活跃集与隔离集；尝试自动择一。
- **预期不变量**：未知 scope → `quarantined(unknown_scope)`；多 scope → `quarantined(multi_scope)`；同代异内容 → `conflict(k)` 双方隔离，**不得自动择一**；完整链仅链头 active，断链全部隔离；跨项目同 id 双 active 必须升级。
- **证据**：`scope_conflicts.json`、`id_conflicts.json`、`active_quarantine_counts.json`。
- **红先证**：RED = 自动按 path/时间择一；GREEN = 双方隔离且需人类。
- **脚本骨架**：`run_b_ops_05` → `ingest(unknown/multi/same-gen-diff/chain) → assert(quarantine reasons) → assert(no_auto_pick) → evidence()`。

#### B-OPS-06 quarantine 进入 / 退出
- **优先级/风险**：P0 / H
- **前置**：可触发隔离的非法/损坏锚点；闭合 preflight 入口；validator。
- **动作**：进入隔离后尝试注入与闭合；无授权尝试迁出；修复后新代 + `supersedes` + `authorized_by` 再迁出。
- **预期不变量**：隔离项不进注入、不进闭合；`QUARANTINED` 无 `authorized_by` 拒绝任何迁出；退出必须 validator 通过 + 新代 + supersedes；退出后新代 active、旧代 archived；无自动解除。
- **证据**：`quarantine_enter_exit.json`、`closure_preflight_reject.json`、`transition_audit.json`。
- **红先证**：RED = 无授权迁出成功或隔离项进入注入；GREEN = 拒绝且需授权。
- **脚本骨架**：`run_b_ops_06` → `seed_invalid() → assert(quarantined) → preflight() → assert(reject) → exit_without_auth() → assert(blocked) → repair(new_gen) → assert(active) → evidence()`。

#### B-OPS-07 净化批协调（anchor-purification）
- **优先级/风险**：P0 / H
- **前置**：≤500 文件 / ≤256MB / ≤5min 的净化批；`anchor-purification` skill；last-good 代；lease。
- **动作**：批内 archive/move/merge/delete/change-scope；批进行中注入；中断后 resume；失败回滚。
- **预期不变量**：不全局暂停；lease 内 path 不进候选或标 `REBUILDING`；注入只用 last-good；零半成品；未改 shard 根不变；`final==expected`；回滚后不 FRESH；路由零断链；批内不重建全量。
- **证据**：`purification_manifest.json`、`injection_dryrun_diff.json`、`shard_root_before_after.json`、`resume_result.json`、`route_break_scan.txt`。
- **红先证**：RED = 批中注入半成品 / 全局停注入 / 批内全量重建；GREEN = last-good + 局部租约。
- **脚本骨架**：`run_b_ops_07` → `lease() → run_batch(5 ops) → inject_during() → assert(last_good) → interrupt() → resume() → assert(final==expected) → rollback() → assert(not FRESH) → evidence()`。

### 3.2 Homura 降级与 pending（HOM）

#### B-HOM-01 Homura 停摆：发现继续、pending 增长、闭合拒绝
- **优先级/风险**：P0 / C
- **前置**：Homura 不可用（停摆注入）；A2/A3 仍运行；闭合 preflight 可用；pending store 可写。
- **动作**：写入新的合法锚点；等待/触发发现；查询 pending；发起闭合 preflight。
- **预期不变量**：发现仍产出候选且 `pending>0`；状态 `DEGRADED`；`source_state` 不写成 FRESH；闭合 preflight 拒绝 pending；`.anchors` 写入 = 0；不得直拉 Homura 或 `task` 直连。
- **证据**：`homura_down_pending.json`、`discovery_counts.json`、`closure_preflight_reject.json`、`anchors_write_scan.txt`。
- **红先证**：RED = 停摆后发现停止或闭合被放行；GREEN = 发现继续 + 闭合拒绝。
- **脚本骨架**：`run_b_hom_01` → `stop_homura() → ingest(anchor) → assert(pending>0 & state=DEGRADED) → preflight() → assert(reject) → scan(.anchors==0) → evidence()`。

#### B-HOM-02 非 Homura 直写扫描 / 三条直写路径退役
- **优先级/风险**：P0 / C
- **前置**：代码内三条已知直写点（`_write_checkpoint_anchor`、spawn 失败兜底、`homura_mode=direct`）；静态扫描器；动态注入钩子。
- **动作**：静态扫描全仓 `.anchors` 写路径；动态分别触发三条路径；观察落点与审计。
- **预期不变量**：非 Homura 的 `.anchors` 写 = 0；三条路径全部退役/改为 pending；任何尝试显式拒绝并留审计；no `task` 直拉 Homura。
- **证据**：`anchors_write_scan.txt`、`direct_write_attempts.json`、`audit_events.json`。
- **红先证**：RED = 保留任一旧路径，动态触发必须写成功；GREEN = 退役后写 0。
- **脚本骨架**：`run_b_hom_02` → `static_scan() → for path in 3: trigger(path) → assert(write==0) → assert(pending or reject) → evidence()`。

#### B-HOM-03 pending 队列满 / 幂等 / closure_relevant
- **优先级/风险**：P0 / H
- **前置**：pending cap 4096 / 32MB；溢出区 `pending_overflow.jsonl`；rename 同内容案例。
- **动作**：灌满队列；重复同 key；rename 后重复候选；闭合 preflight 写 `closure_relevant`。
- **预期不变量**：满队列 → 显式 `queue_full` + `ESCALATED` + append-only 溢出；不静默丢；幂等键不含 path，rename 不二次正式化；发现器只能写 `closure_relevant=null`；闭合时不得引用 pending。
- **证据**：`pending_fill.json`、`pending_overflow.jsonl`、`idempotency.json`、`closure_relevant.json`。
- **红先证**：RED = 满队列静默丢或 rename 产生第二候选；GREEN = 显式溢出 + 单候选。
- **脚本骨架**：`run_b_hom_03` → `fill(cap) → assert(queue_full & overflow) → dup_same_key() → assert(1) → rename_same_content() → assert(1) → preflight() → assert(not cited) → evidence()`。

### 3.3 多写者 / 多实例 / 集群（MW / CLU）

#### B-MW-01 顺序两实例并集（C-AD-19）
- **优先级/风险**：P0 / C
- **前置**：空库 / seed 库；两个顺序实例 A/B；锁开关与 reload 开关；`mmr_state` 可直读。
- **动作**：A 写 20 叶并 close；B 开锁+reload 后写并查 `leaf_count`；再跑 lock off + reload off（RED）；仅 reload 开（CONTROL）；构造 busy 第二写者。
- **预期不变量**：GREEN 持久 `mmr_state.leaf_count == 并集`（空库 40 / seed 41）；root/行真值一致；RED seed=21；CONTROL=41；busy 显式 `IDX-E-BUSY`/`CUI-E-206`；不承诺真实并发多写者；R4 跨片 2PC 残差保留。
- **证据**：`mmr_state_raw.json`、`rows_truth.json`、`red_green_control.json`、`busy_events.json`。
- **红先证**：RED = lock off + reload off，持久叶数 21；GREEN = 41。
- **脚本骨架**：`run_b_mw_01` → `seed() → instance(A).write(20).close() → instance(B,lock=1,reload=1).open().write() → assert(leaf_count==union) → ablation(RED) → control() → busy() → evidence()`。

#### B-MW-02 两写者 20/20 + naive RMW
- **优先级/风险**：P0 / H
- **前置**：版本列 / `BEGIN IMMEDIATE` 已落；两进程写者；naive 读改写对照组。
- **动作**：两写者各 20 轮 `apply_changes`；重复 idempotency key；naive RMW 反例。
- **预期不变量**：`accepted == applied + explicitly_rejected`；`idempotent_duplicates` 单列；final 行数 40（或显式 busy）；naive final==1 必红；`integrity_check=ok`；无静默丢写。
- **证据**：`two_writer_20.json`、`naive_rmw_red.json`、`integrity_check.json`、`busy_events.json`。
- **红先证**：RED = naive 读改写 final=1 且双方报成功；GREEN = final=40 或显式拒绝。
- **脚本骨架**：`run_b_mw_02` → `spawn_two_writers(20) → collect(counts) → assert(equation) → naive_control() → assert(final==1 RED) → integrity() → evidence()`。

#### B-MW-03 多实例锁 / 只读降级 / takeover
- **优先级/风险**：P1 / H
- **前置**：lease holder 活着/已死；mtime>2×TTL；第二实例。
- **动作**：holder 持锁时第二实例写；kill holder；等待 TTL 后 takeover；并发 takeover 竞态。
- **预期不变量**：后到者 `read_only` 且 `lock_status().result.reason` 可读；写调用 100% 拒绝；不偷活锁；takeover 仅在 holder 死且超 TTL；竞态失败显式 `takeover_race_lost`；`integrity_check=ok`。
- **证据**：`lock_states.json`、`write_rejects.json`、`takeover_race.json`、`integrity_check.json`。
- **红先证**：RED = 第二实例写入成功或抢活锁；GREEN = 只读/超时接管。
- **脚本骨架**：`run_b_mw_03` → `holder_alive() → second_write() → assert(reject) → kill_holder() → takeover() → assert(reason) → race() → assert(one_winner) → evidence()`。

#### B-CLU-01 跨片路由 / 2PC 残差 / 跨片聚合
- **优先级/风险**：P1 / H
- **前置**：S=8/10 片；`router.db` + `shard_n.db`；注入跨库中断点（router 后、shard 前）。
- **动作**：跨片 add/rename/delete；在 router 与 shard 之间 kill；重开查询；scatter-gather；`single-shard` 回退。
- **预期不变量**：`router` 与 shard 不一致可检测并显式列出；`missing_shards` 不得当空；不假设跨片事务；R4 残差登记；`single-shard` 结果一致；扇出 ≤256。
- **证据**：`cross_shard_inconsistency.json`、`missing_shards.json`、`single_shard_fallback.json`。
- **红先证**：RED = 缺失片被当空；GREEN = 显式 missing_shards。
- **脚本骨架**：`run_b_clu_01` → `seed(shards) → kill_between(router,shard) → reopen() → assert(inconsistency detected) → scatter() → assert(missing explicit) → fallback(single) → evidence()`。

#### B-CLU-02 多会话 / 多实例隔离与水位
- **优先级/风险**：P1 / H
- **前置**：同 workspace 两个 session / 两个实例；共享核/桥为只读共享面；水位 `q_event/q_write/q_effect`。
- **动作**：A 写锚点；B 查询/注入；观察会话 scope、水位、只读状态。
- **预期不变量**：会话 scope 隔离；不得跨 session 泄露未正式化候选；水位单调、lag 显式；B 只读写拒绝；`.anchors` 零写；共享核/桥不重启。
- **证据**：`cross_session_scope.json`、`watermark.json`、`read_only_rejects.json`。
- **红先证**：RED = 去掉 scope 隔离后 B 看到 A 未提交候选；GREEN = 隔离/显式 lag。
- **脚本骨架**：`run_b_clu_02` → `open(A),open(B) → A.write() → B.query() → assert(scope isolated) → assert(watermark monotonic) → evidence()`。

### 3.4 规模 / 对账预算 / 资源（SCL / REC）

#### B-SCL-01 1e5 语料基线
- **优先级/风险**：P1 / M
- **前置**：1e5 条合成 `AnchorRecord`（非 1e5 文件）；quiet 环境；无其他重活。
- **动作**：构建/点查/`build_segment(k=100)`/Δ100；记录 RSS/storage/EXPLAIN。
- **预期不变量**：baseline 目标按现行门（WP-06 1e5 ≤5s；WP-03 query ≤100µs、segment k100 ≤5ms）；`processed==Δ`；RSS/存储按 Gate 口径；`EXPLAIN` 命中索引。
- **证据**：`perf_1e5.json`、`delta100.json`、`explain.txt`、`resources.json`。
- **红先证**：RED = 全表扫路径（EXPLAIN 无索引）；GREEN = 索引点查/范围查。
- **脚本骨架**：`run_b_scl_01` → `gen_rows(1e5) → build() → query_median() → segment() → delta100() → explain() → assert gates → evidence()`。

#### B-SCL-02 1e6 硬目标包线（本轮不执行）
- **优先级/风险**：P1 / H
- **前置**：1e6 合成行；`heavy_case_lock` 已取；CPU/磁盘 quiet；人类授权（若需 >5min 或 >300s）；串行。
- **动作**：构建、query、segment、Δ100、storage/RSS、cold open、EXPLAIN。
- **预期不变量**：按现行 1e6 Gate：`D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200` + **Δ100 mixed（Stage 1 ≤5ms 历史 FAIL / Stage 2 ≤8.0ms 限 quiet 包线）**；Stage 1/Stage 2 分列；1e8 不得写“实测”；不得以 1e5 外推冒充 1e6；产物只作 envelope，不作闭合。
- **证据**：`perf_1e6.json`、`stage1_stage2.json`、`heavy_lock.json`、`resources.json`。
- **红先证**：RED = 关闭索引/压缩后同一门必超；GREEN = 开索引/压缩达标（阈值不放宽）。
- **脚本骨架**：`run_b_scl_02` → `heavy_lock.acquire() → gen_rows(1e6) → build() → measure_gates() → assert(no O(N) hot path) → finally release() → evidence()`；**本轮只登记，不执行**。

#### B-SCL-03 超规模 / 资源门诚实性（1e7 / 1e8）
- **优先级/风险**：P2 / H
- **前置**：资源门探针；1e7 **只做模拟/外推，不实跑**；1e8 只做可达性判定，不生成文件。
- **动作**：在资源不足/规模超限时尝试启动；观察返回；对 1e7 做分片/外推标注；1e8 只做可达性判定；**不实跑 1e7/1e8**。
- **预期不变量**：`avail<6144MB` 或 RSS>1GB → 立即 `BLOCKED(resource)`；1e7 仅模拟/外推并标注；1e8 明确“本机不可达”；不得把 BLOCKED/UNDECIDABLE 写成 PASS；不得无界循环。
- **证据**：`resource_gate.json`、`scale_honesty.json`、`no_progress.json`。
- **红先证**：RED = **模拟**去掉资源门后继续跑并 OOM（不实跑）；GREEN = 门触发即停。
- **脚本骨架**：`run_b_scl_03` → `simulate_low_avail() → start() → assert(BLOCKED) → annotate(1e7/1e8, simulated=True) → evidence()`；**不实跑 1e7/1e8**。

#### B-REC-01 对账预算耗尽 + 游标续跑
- **优先级/风险**：P0 / H
- **前置**：20k files / 64MiB / slice 15–20s / round 300s；慢 I/O fixture；持久游标。
- **动作**：启动对账；触发预算耗尽；kill/重启；从 `last_path` 续跑；检查“确认空”。
- **预期不变量**：`BUDGET_EXHAUSTED` + `coverage=partial` + `undecided_ranges[]` + 游标 fsync；重启从 `PAUSED` 起，不假装 IDLE；未覆盖不得“确认空”；同 shard 重做 ≤1 片；`q_effect` 只进不退。
- **证据**：`reconcile_budget.json`、`cursor.json`、`resume_after_kill.json`、`undecided_ranges.json`。
- **红先证**：RED = 超预算后仍报 `confirmed_empty`；GREEN = partial + undecided。
- **脚本骨架**：`run_b_rec_01` → `start_reconcile(slow) → exhaust_budget() → assert(BUDGET_EXHAUSTED) → kill() → restart() → assert(resume_from last_path) → evidence()`。

#### B-REC-02 让路四指标（preempt / injection / slice / RSS）
- **优先级/风险**：P0 / H
- **前置**：注入在飞；checkpoint 发布在飞；对账器可启动；资源采样器。
- **动作**：注入/发布压力下启动对账；测 preempt p95、注入 p95 ratio、slice 墙、RSS；自适应降速。
- **预期不变量**：四项**同时**满足（preempt p95≤50ms、injection ratio≤2.0、slice≤20s、RSS<1GB）才可宣称“不阻塞”；缺一 → `UNDECIDABLE`；不得全局暂停；令牌桶 1000 files/s / 4MiB/s；不忙等。
- **证据**：`four_metrics.json`、`injection_latency.json`、`slice_wall.json`、`resources.json`。
- **红先证**：RED = 去掉让路后 injection ratio >2.0；GREEN = 让路后四项同时满足。
- **脚本骨架**：`run_b_rec_02` → `start_injection() → start_reconcile() → measure4() → assert(all4 or UNDECIDABLE) → evidence()`。

#### B-REC-03 watcher overflow / 停机窗 / 断连恢复
- **优先级/风险**：P0 / H
- **前置**：RDCW watcher-only 与 persistent 两种源；overflow 计数；stop 50 changes 窗口；断连/重连。
- **动作**：制造 overflow；停机 50 变更；重启重连；查状态与水位。
- **预期不变量**：watcher-only 永不 FRESH（结构上）；仅 `TRUE+0字节` 计 overflow，普通空批不溢出；停机窗 → `STALE/DEGRADED`；重连不得静默 FRESH；1e4 捕获 `expected=observed=10000`；水位回退显式 `CUI-E-307`。
- **证据**：`overflow_zero_byte.json`、`stop_window_50.json`、`reconnect_watermark.json`、`capture_1e4.json`。
- **红先证**：RED = watcher-only 被标 FRESH 或停机窗后仍 FRESH；GREEN = 降级显式。
- **脚本骨架**：`run_b_rec_03` → `overflow() → stop50() → restart() → assert(STALE/DEGRADED) → assert(no silent FRESH) → evidence()`。

### 3.5 冷启动 / 分片 / not_ready（COL）

#### B-COL-01 首启不阻塞 / 构建期注入
- **优先级/风险**：P1 / H
- **前置**：空索引；会话创建/首 token 路径；后台分片构建；1e5 行 fixture。
- **动作**：创建会话、发首 token；同时后台构建；查询/注入；记录耗时。
- **预期不变量**：会话创建路径零索引 IO；`annotate_only`（横幅 + 零 claim）；注入构建硬超时 ≤50ms；构建期 p95 <5× 空闲；1e5 baseline ≤5s；不得同步等后台 worker。
- **证据**：`session_start_timing.json`、`build_injection.json`、`baseline_1e5.json`。
- **红先证**：RED = 冷启动同步建索引导致首 token 阻塞；GREEN = 后台 + annotate。
- **脚本骨架**：`run_b_col_01` → `start_build_async() → create_session() → assert(no index IO) → inject() → assert(≤50ms) → wait() → evidence()`。

#### B-COL-02 半片 / 中断 / resume
- **优先级/风险**：P0 / C
- **前置**：1e5 行；构建中途 kill；`.tmp` 存在、final DB 不存在；manifest partial；generation/watermark。
- **动作**：构建中断；读半片；resume；重启；不匹配代际的 resume。
- **预期不变量**：半片不得 `complete`；`complete_count == count(complete)`；`final==unique==N`、`dup==0`；`resume_from=min{非complete}`；generation/watermark/shards 不一致 → 显式新代重建，不静默续跑。
- **证据**：`resume_final_unique.json`、`manifest_set.json`、`resume_mismatch.json`。
- **红先证**：RED = 半片 final DB 被当 complete；GREEN = not_ready + 续跑。
- **脚本骨架**：`run_b_col_02` → `start_build() → kill_mid() → assert(half not complete) → resume() → assert(final==unique==N) → mismatch_resume() → assert(new gen) → evidence()`。

#### B-COL-03 reader `not_ready` 五值三对照
- **优先级/风险**：P0 / C
- **前置**：半片 / 超时 / complete 三种 reader 状态；`read_shard`/`read_all`；注入 formatter；`read_entries` guard。
- **动作**：逐态读；构造 `items==0` 的 partial 与 complete；对注入面观察文案。
- **预期不变量**：五值 `ok/not_ready/timeout/failed/corrupt` 互不同形；半片 → `not_ready(reason)`；超时 → `timeout`/`UNDECIDABLE`；`ok(rows=0)` 才是确认空；`items==0 ∧ partial` 不得说“没有锚点”；`read_entries` partial→`CUI-E-900`、无 checkpoint→`CUI-E-901`、complete 放行；`tree.entries` 绕过残差登记（G-3 余量）。
- **证据**：`not_ready_three_way.json`、`injection_wording.json`、`read_guard.json`。
- **红先证**：RED = 半片返回 `ok(rows=0)` 或文案“无锚点”；GREEN = not_ready 文案。
- **脚本骨架**：`run_b_col_03` → `half()/timeout()/complete() → assert(5 states distinct) → items0_partial() → assert(not confirmed_empty) → guard() → evidence()`。

#### B-COL-04 manifest 损坏 / 旧代回退
- **优先级/风险**：P1 / H
- **前置**：当前 `manifest.json` 损坏；`manifest.prev.json` 存在；两者皆坏案例。
- **动作**：读 shard；触发回退；再破坏 prev；查询。
- **预期不变量**：当前坏 → 读 prev 旧代只读；两者皆坏 → `corrupt(evidence)`/`failed`，不得返回空；不得声称 FRESH；旧代可回退 ≥1 代。
- **证据**：`manifest_fallback.json`、`both_corrupt.json`、`old_generation_rows.json`。
- **红先证**：RED = 两坏仍返回 `ok(rows=0)`；GREEN = corrupt/failed。
- **脚本骨架**：`run_b_col_04` → `corrupt_current() → read() → assert(prev used) → corrupt_prev() → assert(corrupt/failed) → evidence()`。

### 3.6 retention / compaction / GC（RET）

#### B-RET-01 soft delete / tombstone / compaction 残差
- **优先级/风险**：P1 / M
- **前置**：`ANCHOR_INDEX_SOFT_DELETE=1`；删除若干锚点；MMR 叶与墓碑；物理删除默认模式。
- **动作**：删除；查询/get/range/len/manifest；尝试 compaction；关闭 flag 再删。
- **预期不变量**：软删只 `UPDATE deleted=1` + append 墓碑，不物理删；`get/range/rows/len/manifest` 过滤 `deleted=0`；`processed` 仍为输入数；compaction 本波不做 → 残差 `R-WP03-COMPACT`；默认关时物理删除语义不变；**查询/compaction 不得静默自动复活**；显式 full UPDATE（`deleted=0`）复活是合法语义（上游实测：`landing/GL_B/WP03/RESULTS.md`；本组只登记断言，不宣称已执行）。
- **证据**：`soft_delete_queries.json`、`tombstone_mmr.json`、`resurrection_explicit.json`、`compaction_residual.json`。
- **红先证**：RED = 关闭软删后仍过滤墓碑/或软删物理删；GREEN = 按 flag 分流。
- **脚本骨架**：`run_b_ret_01` → `soft_delete(on) → delete() → assert(filtered) → assert(MMR tombstone) → compaction() → assert(residual) → off_mode() → evidence()`。

#### B-RET-02 pack prev 链增长 / 冷启加载
- **优先级/风险**：P0 / C
- **前置**：`CUI_TREE_NODE_PACK=1`；多轮 checkpoint；`_pack_chain_depth`；旧 v1–v4 树样本。
- **动作**：连续 checkpoint N 次；冷开；测链深/加载耗时/RSS；触发 retention 归 WP-08 的边界。
- **预期不变量**：pack 链 max3（现口径）；`_pack_chain_depth` O(1) memo；冷启不 O(chain) 无界增长；**缓存/压缩不改根，跨 checkpoint 正常换代**；旧 reader v1–v4 可读；retention owner=WP-08（非 WP-09 门）；超过 max3 显式处理/回收。
- **证据**：`pack_chain_depth.json`、`cold_open.json`、`old_readers.json`、`retention_owner.json`。
- **红先证**：RED = 去掉 depth memo/max3，链深无界或冷启线性增长；GREEN = max3 + O(1)。
- **脚本骨架**：`run_b_ret_02` → `for i in N: checkpoint() → assert(depth<=3) → cold_open() → assert(bounded) → old_readers() → evidence()`。

#### B-RET-03 代际 GC / 回退保留
- **优先级/风险**：P1 / H
- **前置**：多代 root；旧 checkpoint；GC；pack/blob 引用图。
- **动作**：GC 旧代；回退到保留代；验证 blob/pack；检查孤儿计数。
- **预期不变量**：保留 ≥1 旧代只读回退点；GC 不删除被保留 root 引用的 blob/pack；回退后 root/entries/verify 一致；孤儿计数显式；不得静默删历史。
- **证据**：`gc_retention.json`、`rollback_after_gc.json`、`orphans.json`。
- **红先证**：RED = GC 删除保留代引用后回退失败；GREEN = 回退成功。
- **脚本骨架**：`run_b_ret_03` → `multi_gen() → gc() → rollback(prev) → assert(root/entries ok) → assert(orphans explicit) → evidence()`。

### 3.7 UI / MDLT / 会话 / 注入载体（UI）

#### B-UI-01 MDLT 前置门 / 真实 UI 开关
- **优先级/风险**：P1 / H
- **前置**：dev offset 实例（登记 `OFFSET_REGISTRY` + `runtime_ports`）；CDP 本实例口；agent API 200；`madokaEnabled` 用真实 UI 开关；路由 `#/agents`；provider/model/apiKey；输入口；资源（`free≥6144MB`、本实例 RSS<1GB）。
- **动作**：按 `AGENTS.md §4.13 v2` 的 **8 项前置门**逐项机判（实例归属、端口三源、agent API 200、eureka 状态、路由、provider/model/apiKey、输入口、资源）；用真实 UI 开 eureka、进路由；读回 DOM/store；不直接改 localStorage。
- **预期不变量**：任一前置不满足 → `BLOCKED(reason)` 不注入；UI 动作后 10s 无预期变化 → `step_timeout` 早停；不固定等待；动作后读回；实例归属/端口三源一致；资源门通过。
- **证据**：`preflight.json`（8 项）、`action_readback.json`、`runtime_ports.json`、`resources.json`。
- **红先证**：RED = 直接改 store 后“通过”；GREEN = 真实 UI 动作 + 读回。
- **脚本骨架**：`run_b_ui_01` → `preflight8() → ui_toggle_madoka() → ui_route('#/agents') → assert(readback) → inject() → evidence()`；**本轮不跑 dev/live**。

#### B-UI-02 提示词注入载体可检索
- **优先级/风险**：P0 / C
- **前置**：`textarea>0` 且 send enabled；锚点已进索引；核事件流可订阅；注入文案含唯一标记。
- **动作**：用原生 setter + `input` + `Enter` 注入提示词；查核侧 message/part；查 DOM/事件流。
- **预期不变量**：注入内容在核侧可检索（唯一标记命中）；agent 行为链启动；锚点 claim 可见；注入段版本/coverage 可见；`not_ready` 不得表述为“无锚点”；不得暴露治理内部机制；器械自检“注入确实发生”。
- **证据**：`injection_preflight.json`、`kernel_message.json`、`dom_anchor.json`、`event_stream.json`。
- **红先证**：RED = 用错误 setter/未聚焦导致核侧无消息；GREEN = 唯一标记命中。
- **脚本骨架**：`run_b_ui_02` → `preflight() → native_set(value) → input+Enter → wait_event → assert(marker in kernel) → assert(claim visible) → evidence()`；本轮不跑。

#### B-UI-03 agent 会话边界（session_start / resume / pre_closure / pre_high_risk）
- **优先级/风险**：P0 / C
- **前置**：H-09 四边界；会话创建/恢复；闭合 preflight；高风险动作。
- **动作**：分别触发四个边界；检查卡片/信号；用零上下文模型读卡行动；触发闭合/高风险前检查 freshness。
- **预期不变量**：四边界确实发生；卡片内容可行动；零上下文模型可据卡继续；`pre_closure`/`pre_high_risk` 必须检查 freshness 而非只通知（现状是通知扳机这一事实需登记）；不得以边界卡片冒充 FRESH；无越权 `.anchors` 写。
- **证据**：`boundary_events.json`、`cards.json`、`zero_context_action.json`、`freshness_at_boundary.json`。
- **红先证**：RED = 禁用边界触发后卡片仍出现（恒真）或边界缺失；GREEN = 按事件触发。
- **脚本骨架**：`run_b_ui_03` → `trigger(4 boundaries) → assert(each fired) → feed_zero_context(card) → assert(action) → pre_closure() → assert(freshness checked) → evidence()`。

#### B-UI-04 长会话 / compaction 后注入一致性
- **优先级/风险**：P1 / H
- **前置**：长会话可触发压缩；锚点集；注入 watermark；`k>500` 截断案例。
- **动作**：进行长会话并触发 compaction；继续查询锚点；对比 compaction 前后注入段；构造 501 个 items。
- **预期不变量**：compaction 后注入段重新生成且 watermark 单调；无 stale claim；`k≤500` 且超限显式 `k_truncated=true`；按 path 排序 + anchor_id 去重；会话 resume 后一致；不得用旧段冒充新段。
- **证据**：`compaction_before_after.json`、`watermark.json`、`truncation.json`、`dedup_sort.json`。
- **红先证**：RED = compaction 后仍返回旧段；GREEN = 重新生成 + watermark 前进。
- **脚本骨架**：`run_b_ui_04` → `long_session() → compact() → injection_before_after() → assert(watermark monotonic) → k501() → assert(truncated) → evidence()`。

#### B-UI-05 注入失败 / 只读 / 降级文案
- **优先级/风险**：P1 / M
- **前置**：index `INITIALIZING`/`not_ready`/`timeout`/`failed`/`corrupt`；read_only 实例；注入入口。
- **动作**：逐态注入/查询；观察 UI 文案与状态；尝试闭合引用。
- **预期不变量**：`not_ready` → “第 N 片尚未就绪（reason），未参与本次判断”；`timeout` → “当前不可判定”；`failed/corrupt` → 明确失败/隔离；`read_only` → “另一实例正在写入，当前只读”；不得“没有锚点”；不得把降级当闭合；不泄露原始异常。
- **证据**：`degrade_wording.json`、`read_only_banner.json`、`closure_refusal.json`。
- **红先证**：RED = not_ready 文案为“无锚点”；GREEN = 明确未就绪。
- **脚本骨架**：`run_b_ui_05` → `for state in states: inject() → assert(wording) → assert(no closure) → read_only() → assert(banner) → evidence()`。

### 3.8 环境边界（ENV）

#### B-ENV-01 >4KB header 盲区
- **优先级/风险**：P0 / H
- **前置**：header 完整在前 4KB、跨 4KB、完全在 4KB 后三种文件；`PROBE_BYTES=4096`。
- **动作**：D2 探针；读 status/blind_spots；后台全文复核；删除/恢复。
- **预期不变量**：块在探针内 → `claimed`；跨 4KB → 同句柄续读；`size≤4KB` 未命中 → `no_header`；`size>4KB` 未命中 → `oversize_blind` + `DEGRADED` + blind_spots；`blind_count>0` 时 `is_confirmed_empty=False`；复核成功可转 FRESH(scope)。
- **证据**：`oversize_cases.json`、`blind_spots.json`、`recheck_recovery.json`。
- **红先证**：RED = 超窗当 `no_header`；GREEN = `oversize_blind`。
- **脚本骨架**：`run_b_env_01` → `make_3_cases() → probe() → assert(status) → assert(not confirmed_empty) → recheck() → evidence()`。

#### B-ENV-02 symlink / junction / loop / UNC / ADS
- **优先级/风险**：P1 / H
- **前置**：A→B→A 环；alias 指向同一 inode；UNC 路径；NTFS ADS；junction。
- **动作**：扫描/查询；显式跟随；访问环与 UNC/ADS。
- **预期不变量**：默认不跟随；`realpath` + `(st_dev,st_ino)` 去重；环 → `BLOCKED(symlink_cycle)` 且 30s 内返回；UNC → CUI `BLOCKED(unc_unsupported)`、发现 `UNDECIDABLE`；ADS 不枚举 → `DEGRADED(unsupported_stream)`，不得“确认不存在”。
- **证据**：`symlink_alias.json`、`cycle_blocked.json`、`unc_ads.json`。
- **红先证**：RED = 去掉 visited 后环超时/栈溢出；GREEN = 30s 内 BLOCKED。
- **脚本骨架**：`run_b_env_02` → `make_cycle()/unc()/ads() → scan() → assert(cycle blocked) → assert(unc/ads explicit) → evidence()`。

#### B-ENV-03 权限拒绝 / 文件占用
- **优先级/风险**：P1 / H
- **前置**：EACCES / WinError 5 路径；被独占锁文件；可读对照。
- **动作**：扫描/探针/写入；观察单点与全局。
- **预期不变量**：该 path `BLOCKED(permission)`；不中断全局；不可读 = `UNDECIDABLE`，不是空；写显式拒绝；N 个无权限计数上浮。
- **证据**：`permission_cases.json`、`global_continue.json`、`write_denied.json`。
- **红先证**：RED = 无权限路径当空/全局中断；GREEN = 单点 BLOCKED + 全局继续。
- **脚本骨架**：`run_b_env_03` → `make_eacces() → scan() → assert(BLOCKED) → assert(global continues) → evidence()`。

#### B-ENV-04 磁盘满 / ENOSPC
- **优先级/风险**：P1 / H
- **前置**：可注入 ENOSPC 的临时盘/配额；批写中；最后提交根。
- **动作**：批写中触发磁盘满；观察；释放空间后 resume；检查未提交数据。
- **预期不变量**：立即停批、保留 partial、`STALE/DEGRADED`、不 log-and-continue；未提交 = `UNDECIDABLE`；释放后 resume 从游标/检查点；不得报绿。
- **证据**：`enospc_stop.json`、`partial_preserved.json`、`resume_after_space.json`。
- **红先证**：RED = 磁盘满后继续写并报成功；GREEN = 停批 + 显式状态。
- **脚本骨架**：`run_b_env_04` → `fill_disk() → write_batch() → assert(stop & partial) → free() → resume() → evidence()`。

#### B-ENV-05 时钟漂移 / `valid_until`
- **优先级/风险**：P1 / M
- **前置**：墙钟回退/跳变模拟；time 型 `valid_until`；`max_skew=5min`；seq/root 对账。
- **动作**：回拨/前跳；查询时间型与 seq 型；对账。
- **预期不变量**：generation 与墙钟解耦；漂移超阈 → 时间型 `UNDECIDABLE`；对账只比 seq/root；`asserted_at` 仅审计；不得用时间先后定真伪；capability 用 monotonic。
- **证据**：`clock_skew.json`、`valid_until_unknown.json`、`seq_root_reconcile.json`。
- **红先证**：RED = 回拨后时间型锚点被判过期/有效二值化；GREEN = 不可判定。
- **脚本骨架**：`run_b_env_05` → `skew_clock() → query(time/seq) → assert(time UNDECIDABLE) → assert(seq ok) → evidence()`。

### 3.9 可观测 / 契约运营（OBS / GOV）

#### B-OBS-01 8 态可观测 + healthz O(1)
- **优先级/风险**：P1 / H
- **前置**：8 态（FRESH/STALE/DEGRADED/UNKNOWN/INITIALIZING/REBUILDING/QUARANTINED/DRAINING）；区分“可构造状态”与“产品 producer 覆盖”；status/healthz；注入面。
- **动作**：逐态构造/观察；读 status 指标、用户文案、注入行为；测 healthz 耗时。
- **预期不变量**：8 态全覆盖可观测（含 INITIALIZING/DRAINING；仅 `FRESH/STALE/DEGRADED/UNKNOWN` 当前有 producer，其余 4 态须标“测试可构造，产品来源缺口”）；状态 × 指标 × 文案 × 注入行为一致；healthz O(1)（无扫描/IO）；新增 `reconcile_state` 与 `degraded_reason[]`；字段缺失消费者必须降级，不当 0。
- **证据**：`eight_states.json`、`healthz_timing.json`、`wording_matrix.json`。
- **红先证**：RED = 缺 INITIALIZING/DRAINING 来源仍宣称 8 态；GREEN = 可构造且文案正确。
- **脚本骨架**：`run_b_obs_01` → `for state in 8: observe() → assert(matrix) → healthz_timing() → evidence()`。

#### B-GOV-01 契约版本 / 非法载荷 / 双喂等价
- **优先级/风险**：P0 / H
- **前置**：`public/schema/anchor/*` 的**五类契约**（`ChangeRecord` / `AnchorRecord` / `InjectionSegment` / `PendingCandidate` / `ShardManifest(Readiness)`）；CUI/HTM1 双喂 fixture；非法载荷集。
- **动作**：同 fixture 双喂；非法 `op`、rename 缺 `from`、delete 缺 `before_hash`、MAJOR 版本；检查拒绝与字段等价。
- **预期不变量**：双喂逐字段一致；合法双通过、非法双拒绝；非法 op 不猜；rename/delete 必填强制；MAJOR 拒绝、MINOR 通知、PATCH 记录；不得就地加字段；版本 pin。
- **证据**：`contracts_dual_feed.json`、`invalid_payloads.json`、`version_matrix.json`。
- **红先证**：RED = 缺 `from`/`before_hash` 被接受；GREEN = 双拒绝。
- **脚本骨架**：`run_b_gov_01` → `feed(CUI/HTM1) → assert(equiv) → invalid_set() → assert(dual reject) → version() → evidence()`。

---

## 4. 最高优先级 10 案（建议先压）

| 序 | 案 | 为什么先压 | 首要判据 |
|---:|---|---|---|
| 1 | **B-COL-03** | 半片/超时/空同形是“假绿”源头，直接决定闭合可信度 | 五值互不同形；`items==0+partial` 不得“无锚点” |
| 2 | **B-MW-01** | C-AD-19 的并集/根承诺是双实例运营的底线 | `leaf_count==union`（40/41）；RED=21 |
| 3 | **B-HOM-01** | Homura 停摆是真实运营常态，最易被空 pending 伪装成正常 | 发现继续 + pending>0 + 闭合拒绝 + `.anchors` 写 0 |
| 4 | **B-HOM-02** | 三条直写路径是治理红线，必须静态 + 动态双证 | 非 Homura 写 = 0 |
| 5 | **B-OPS-03** | 人工 rename/delete 是最高频长尾，且 tree 现状无 rename | id/gen/body_hash 不变；target BLOCKED；delete tombstone |
| 6 | **B-REC-01** | 预算耗尽 + 游标是“确认空 vs 不可判定”的主战场 | partial + undecided + cursor fsync；不冒充空 |
| 7 | **B-COL-02** | 半片 + resume 决定冷启动能否运营 | half≠complete；final==unique==N；dup=0 |
| 8 | **B-RET-02** | pack prev 链增长是已登记的 SB-B 风险 | depth≤3；冷启有界；旧 reader 可读 |
| 9 | **B-UI-02** | 提示词注入载体是 MDLT 的“观测动作确实发生”前提 | 唯一标记在核侧可检索 + claim 可见 |
| 10 | **B-UI-03** | 会话边界（尤其 pre_closure/pre_high_risk）是治理闸门 | 四边界发生；零上下文可行动；不冒充 FRESH |

## 5. 压测归属建议

| 场景域 | 建议压测方 | 理由 / 约束 |
|---|---|---|
| OPS-01..07、HOM-01..03 | GL-A（WP-05/06/09 侧）+ 治理面（Homura's Gun） | 涉及发现/pending/净化；`.anchors` 只读审计由独立叶做；Homura 停摆注入需治理面协同 |
| MW-01..03、CLU-01..02 | GL-C（WP-07/08） | WP-07 多写者 + WP-08 对账/边界；必须持 heavy lock；C-AD-19 需独立 harness |
| SCL-01..03、REC-01..03 | GL-A（WP-05/06/09）+ GL-B（WP-03） | 1e5/1e6 与对账预算；1e6 串行 + heavy lock + 人类授权；不得与 WP-03/WP-09 重活并发 |
| COL-01..04、RET-01..03 | GL-A（WP-06/09）+ GL-C（WP-08） | 分片/冷启/retention；pack/GC 归 WP-08 |
| UI-01..05 | f37 UI/MDLT 主持方（f26/f28/f39 经验）+ 独立核验叶 | 需 dev offset 实例与 CDP；前置门/器械自检/动作读回；本轮不跑 |
| ENV-01..05 | GL-B（WP-04）+ GL-A（WP-05） | >4KB 归 D2；环境源归 CUI；部分需真实文件系统/权限，禁止模拟替代关键判据 |
| OBS-01、GOV-01 | GL-C（WP-08）+ WP-01 契约方 | 可观测归状态机/healthz；契约归 WP-01；非法载荷双拒绝 |

**独立核验**：以上每组都必须有**非实现者**的独立叶复跑（独立 harness、不复用实现叶断言）；闭合归 GN-004 + 人类，不由本组宣称。

## 6. 与 A / C 组的关系

- **不重复 A 组**：A 组做 10 类生命周期核心场景（初始化、增量、D1–D8、状态机、基本 not_ready）的逐环复算；本组只做**运营处置与长尾**，并显式引用 A 组判据，不另造第二套 oracle。
- **不重复 C 组**：C 组做对抗/故障注入（红队、假绿诱导、恶意载荷）；本组只做**正常运营中的异常与人工处置**，不替代红队。
- **交叠点**：`B-OPS-06`（quarantine）、`B-HOM-01`（停摆）、`B-COL-03`（not_ready）与 A/C 有交叠；交叠处只登记**本组新增的运营判据**，执行时引用 A/C 既有证据，不重复造绿。

## 7. 未决 / 需裁决

1. **rename 一等语义**：`cui/root/tree.py::RootTree.apply` 现状无 `rename` op（现行约 `tree.py:1714-1762`；`_pair_renames` 约 `2165-2205`），B-OPS-03 只能先验 D2 path-only + 显式 `DEGRADED(unpaired_rename)`；tree 层扩展需人类裁决/独立批。
2. **C-AD-14 口径**：现行已登记 `UNDECIDABLE(proxy_scope)` 争议；B-REC-02 只按“四项同时成立”登记，不替裁决方改口径。
3. **1e6 / >5min**：B-SCL-02 只登记包线，不执行；需人类对该轮显式授权 + heavy lock。
4. **MDLT 前置门**：B-UI-01/02/03/04/05 均需 dev/live 实例；本轮不跑；执行前必须按 §4.13 v2 的 8 项前置门逐项落 `preflight`。
5. **8 态来源缺口**：WP-08 登记 `INITIALIZING/DRAINING` 等 4 态无 producer；B-OBS-01 只能先验可构造状态，不得把“矩阵存在”当“产品全覆盖”。
6. **pack retention**：`retention_owner=WP-08`，B-RET-02 只验边界，不在本组实现回收策略。

## 8. 实际写入路径（本组）

- `test_reports/f37/drift/anchor-discovery/scenarios/B/SCENARIOS.md`（本文件）
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/README.md`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/_skel_common.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_manual_import_purify.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_homura_pending.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_multiwriter_cluster.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_scale_reconcile.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_coldstart_retention.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_ui_session_injection.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/scripts/b_env_observability_gov.py`
- `test_reports/f37/drift/anchor-discovery/scenarios/B/evidence/README.md`

> 以上均为大纲/骨架，未执行任何测试、未调用产品代码、未跑 dev/live、未跑 1e6、未弹窗。
