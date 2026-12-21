# f37-anchor-discovery · 场景发散 A（故障 / 对抗）· 场景与脚本大纲

- 日期：2026-11-16
- 角色：场景发散 A（故障 / 对抗）
- 性质：**只做场景与脚本大纲**；不执行、不改产品、不跑 dev/live、不跑 1e6、不弹窗、不重启核/桥。
- 上级依据：2026-11-15 用户裁决「WP-04 桥接线 / WP-06 生产接线 / **WP-08 场景压测（两 subagent 发散 + 脚本）/ MDLT 必补**；端到端才闭合」。
- 必读来源：`WP-02/03/04/05/06/07/08/09` 组包与四锚（`.trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,gap-plan,lifecycle-plan,note}.md`）、`AGENTS.md §4.13/§4.16`、`test_reports/_harness/{README.md,test_entry_adapter.py,heavy_case_lock.py}`、`lifecycle/evidence/**`、`gap/GAP_REPORT.md`、`impl/wp0*/**`。
- 定位：本文件是 **WP-08 场景压测的故障 / 对面对面输入**；与场景发散 B 互补；**不是 PASS 证据，不产生任何闭合结论**。

---

## 【强制召回块 · 逐字保留并向下传递】

> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

**召回回执**：本节点已加载 `G0-zero-mask-meta-discipline-ritual`；上级已显式指定角色 = 场景发散 A（故障/对抗）；本节点按叶/焦点节点执行，交付物为自建场景设计，**需外置独立核验后才可作为压测依据**。未再向下委派（无 subagent 调用）。

---

## 0. 口径与使用规则（先读）

1. **本文件只做设计**：所有条目的执行状态一律为 `设计（未执行）`；不得预填 `PASS`。
2. **六值纪律**：执行时只允许 `PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；超时、未就绪、观测动作未发生均不得写成空 / `0 条` / `False`。
3. **失败关闭优先**：凡「静默 FRESH / 静默丢事件 / 静默覆盖 / 半片当完整 / 损坏当空」均为产品红；不得以「实现了自愈」掩盖。
4. **红先证两跑制**：每个判据必须 `RED = 反事实断言抛 AssertionError` + `GREEN = 正向通过`；只有 `judge_discriminating` 成立，才可判产品红/绿。
5. **器械自检**：每案先证明观测动作确实发生（锚点命中 / 事件计数 / PID/端口 / reload 时间基准 / 文件指纹变化）；不成立 → `UNDECIDABLE`。
6. **唯一入口**：正式执行只经 `test_reports/_harness/test_entry_adapter.py`；>30s 磁盘重活必须持 `heavy_case_lock.py`；不跑 1e6 / dev / live。
7. **复用优先**：优先扩展 `lifecycle/evidence/probe_*.py` 与 `impl/wp0*/**` 既有资产，不另造第二套抽取/器械。
8. **不破坏既有 PASS**：不得为让新场景变绿而放宽既有断言；测试变更须单独留痕并重新红先证。
9. **写面**：本文件与 `scripts/**` 仅落 `test_reports/f37/drift/anchor-discovery/scenarios/A/**`；不写产品、四锚、`.anchors/**`、`public/**`、`.eureka/**`。

### 0.1 不变量三分（每案必须标其一或多项）

- **自愈（S）**：允许系统按协议自动恢复；恢复前后必须有可机判证据，且恢复不能掩盖原始损坏。
- **失败关闭（F）**：不得 ready / 不得 FRESH / 不得写入 / 不得声称成功；必须给出显式错误码或 `BLOCKED` / `UNDECIDABLE(reason)`。
- **对账收口（R）**：双投影/水位/计数/root/MMR/行真值必须可对账；差分必须逐条归因，未归因即红。

### 0.2 证据九件套（每案执行时必落）

`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；外加本场景的 `redfirst.json`、`machinery.json`、`attribution.json`（RED 反事实 / 自检 / 归因锚）。

---

## 1. 场景总览

| 分类 | 数量 | 主题 | 主责 WP | 覆盖缺口 |
|---|---:|---|---|---|
| **A-F** 故障 / 损坏 / 恢复 | 15 | ROOT / journal / checkpoint / CAS / 索引库 / 崩溃 / 代际 | WP-02、WP-08 | F-L5-01/02/04/05/06/09、C-AD-18、PRE-F1/2/3/G2/G6、D1–D5/D8 |
| **A-P** 半写 / 冷启动 / reader | 7 | 半片、`.tmp`、resume、not_ready、非阻塞 | WP-03、WP-06 | F-L5-08、PRE-F4、C-AD-7/10、D6、I-1/I-7 |
| **A-C** 并发 / 锁 / MMR | 6 | 顺序两实例、busy、丢写、跨片 2PC | WP-07、WP-08 | W-VERIFY-1、C-AD-15/19、R4 |
| **A-S** 变更源 / 四值 / 溢出 | 6 | overflow、停机窗、watcher-only、USN、目录事件 | WP-05 | GAP-S1/S2/S5/S6、F-L5-07、C-AD-4/11、D7 |
| **A-B** 边界 / rename / >4KB / 桥 | 11 | 4KB 头、delete-before、rename、桥/SSE、权限、8 态 | WP-04、WP-08 | GAP-D1/D2/D8、F8-G1、C-AD-9/13/16 |
| **A-R** 资源 / 性能 / 时钟 / GC | 7 | 磁盘满、IO 饱和、时钟漂移、GC、1MB 帧、内存/全扫 | WP-02、WP-03、WP-08 | GAP-A1/A2/P2、C-AD-14、Q16 |
| **合计** | **52** | — | — | — |

> 优先级：**P0 = 20**（失败关闭 / 静默丢 / 阻断闭合）· **P1 = 27** · **P2 = 5**。全部状态 = `设计（未执行）`。

---

## 2. A-F：故障 / 损坏 / 恢复（15 案）

#### A-F01 · ROOT 32B 指针 1B 篡改（D1 / PRE-F1 / F-L5-01）
- **前置**：已建立完整基线（1e4 合成语料即可），`state=ready`、`verify.ok=true`；备份 ROOT 原文。
- **动作**：翻转 ROOT 32B 中 1B（保持长度不变）；关闭并重开 runtime；读出 `state / attach_error_code / verify.ok`；随后写回原 ROOT。
- **预期不变量**：**失败关闭（F）**：不得 `ready/verify ok`；必须显式错误（`CUI-E-213` 或等价）或 `state != ready`；写回后 **自愈（S）** 恢复 ready + verify ok。
- **证据**：ROOT 前后 hash；`root_binding(seq, checkpoint_root, digest)`；`state`；`verify.ok`；错误码原文；写回后对照。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F01`
- **复用**：`lifecycle/evidence/probe_root_mismatch.py`、`lifecycle/evidence/results/root_mismatch.json`
- **风险 / 优先级**：高（静默 ready 会污染全部闭合证据）/ **P0**

#### A-F02 · ROOT↔journal/checkpoint digest 不一致（C-AD-18 / G-7）
- **前置**：registry 与 journal 完好；ROOT 与 checkpoint 的 digest 可分别读取。
- **动作**：构造「registry 缺失 + ROOT 被篡改」组合注入；观察是否 fail-closed；做消融（关闭交叉校验）必须回到旧行为（RED）。
- **预期不变量**：**失败关闭（F）**：`ROOT.digest != checkpoint.digest` ⇒ 非 ready / 显式 `root_pointer.stale` / `CUI-E-213`；**消融必红**（旧行为 ready）；组合注入不得被当成「registry 缺失可回退」而放行。
- **证据**：两 digest 原文；`state`；`root_pointer.stale`（可为 null 但须登记字段缺口）；消融前后对照；`G-1` 老代 fallback 不得被误判为本次修复。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F02`
- **复用**：`impl/wp08/**`（`storage.py` root_binding / `read_root` 交叉校验）、`impl/wp08/g7_f2/**`
- **风险 / 优先级**：高（C-AD-18 尚未验证）/ **P0**

#### A-F03 · CAS 内容缺失（D3 / PRE-F2 / F-L5-02 / F-2）
- **前置**：基线含引用 `object_oid` 的文档与至少一个树节点 blob；`verify()` 可读。
- **动作**：变体 a：删除一个内容 blob；变体 b：删除一个 tree 节点 blob；变体 c：`compat.verify` 读取 `missing_content`；每次删除后 `verify`，再写回复原。
- **预期不变量**：**失败关闭（F）**：`verify.ok=false` + `missing_content` / `missing_blobs` 非空；不得因「entry hash 对工作区文件一致」而报 ok；写回后 **自愈（S）** 恢复 ok；`compat.verify` 必须消费 `missing_content`（F-2）。
- **证据**：删除清单；`verify` 原文；`missing_content` 数组；`compat.verify` 结果；写回后对照；blob hash。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F03`
- **复用**：`lifecycle/evidence/probe_cas_missing.py`、`results/cas_missing.json`、`impl/wp08/g7_f2/**`
- **风险 / 优先级**：高（CAS 不可达仍 ok = 假绿）/ **P0**

#### A-F04 · journal 尾部撕裂（torn_tail，D2）
- **前置**：journal 有效前缀完整；持写锁（或构造单写者）。
- **动作**：在文件尾追加一帧不完整帧（半 magic / 半 length / 半 body），保留全部完整前缀；重开并触发 `Journal.recover`。
- **预期不变量**：**自愈（S）+ 失败关闭（F）**：分类为 `torn_tail`（不得 `corrupt`）；仅在持锁时截断到 `valid_offset`；状态 `DEGRADED`；复核通过后可回原态；不得无告警静默丢弃、不得整代隔离。
- **证据**：`scan_frames` 分类；`valid_offset`；截断前后文件长度/hash；`state`；复核记录。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F04`
- **复用**：`lifecycle/evidence/probe_journal_corrupt.py`、`results/journal_corrupt.json`
- **风险 / 优先级**：高（torn/corrupt 混用会误隔离或丢帧）/ **P0**

#### A-F05 · journal 中段损坏 / crc32c 不符（D2 / F-L5-09）
- **前置**：≥3 帧 journal，中段与后续帧完整。
- **动作**：变体 a：翻转中段帧 1B（保持 length）；变体 b：篡改帧 payload 使 crc32c 不符；重放。
- **预期不变量**：**失败关闭（F）**：分类 `corrupt` → `QUARANTINED`；显式 `CUI-E-301` 或 `CUI-E-306`（按实现口径）；**不得**把中段损坏当 `torn_tail` 截断而丢掉后续完整帧；`QUARANTINED` 不进闭合（I-3）。
- **证据**：帧偏移/长度/crc 原文；分类结果；后续完整帧是否保留；`state`；错误码。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F05`
- **复用**：`probe_journal_corrupt.py`（扩中段位翻转/crc 两变体）
- **风险 / 优先级**：高（中段截断会静默丢后续有效帧）/ **P0**

#### A-F06 · checkpoint ghost root（D4 / PRE-F3 / F-L5-04）
- **前置**：存在可解析的历史 checkpoint；可写 registry。
- **动作**：把最新 checkpoint 的 root 指向不存在的对象/节点（ghost）；重开。
- **预期不变量**：**失败关闭（F）**：非 ready / 显式错误（`CUI-E-304` 或等价）；**不得** `ready` 且 `revert_enabled=True`；不得自动把 ghost 当空。
- **证据**：checkpoint 记录；root 可解析性；`state`；`revert_enabled`；错误码；上一有效 checkpoint 是否只读可见。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F06`
- **复用**：`lifecycle/evidence/probe_checkpoint_bad.py`、`results/checkpoint_bad.json`
- **风险 / 优先级**：高 / **P0**

#### A-F07 · registry 删除 → 回退 journal head（D4 / F-L5-05）
- **前置**：journal 完好且含 checkpoint 记录；registry 可备份删除。
- **动作**：删除 checkpoint registry；重开；对照 journal head 的 `seq/root`。
- **预期不变量**：**自愈（S）+ 失败关闭（F）**：必须回退 journal checkpoint 记录（`root/seq` 一致）或 `UNKNOWN`；**禁止 seq=0**、禁止新 checkpoint 从 1 重来；写回 registry 后恢复。
- **证据**：journal head `seq/root`；重开后 `seq/root`；新 checkpoint 序号；写回后对照。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F07`
- **复用**：`probe_checkpoint_bad.py`（扩 registry 删除变体）
- **风险 / 优先级**：高（seq 归零会覆盖既有状态）/ **P0**

#### A-F08 · registry 尾行不可解析（D4 / F-L5-06）
- **前置**：registry 多行；最后一行为最新记录。
- **动作**：截断/篡改最后一行使其不可 JSON 解析；重开。
- **预期不变量**：**失败关闭（F）**：显式 `degraded` + 告警；**不得**按 torn-tail 无告警静默丢弃；须保留可回溯的原始行/偏移。
- **证据**：原始末行；解析错误原文；`state/degraded`；`state_reason`；是否选择上一有效行。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F08`
- **复用**：`probe_checkpoint_bad.py`（扩尾行变体）
- **风险 / 优先级**：中高 / **P1**

#### A-F09 · checkpoint 双丢（registry + journal，ROOT 保留）（PRE-G2）
- **前置**：完整基线；可分别备份 registry 与 journal。
- **动作**：同时删除 registry 与 journal，仅保留 32B ROOT；重开；观察是否 `ready + seq=0`；写回 registry/journal 复原。
- **预期不变量**：**失败关闭（F）**：不得 `ready + seq=0`；必须显式非 ready + reason（`root_pointer.stale` / `checkpoint_registry_unresolved`）；写回后 **自愈（S）**；消融（打桩回修复前坏态）必红。
- **证据**：删除清单；`state`；`seq`；`reasons`；`root_pointer`；写回后对照；消融结果。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F09`
- **复用**：`prebatch/evidence/**`（PRE-G2 证据）+ `probe_checkpoint_bad.py`
- **风险 / 优先级**：高 / **P0**

#### A-F10 · registry 最新行缺 root/manifest（PRE-G6）
- **前置**：journal 完好；registry 最新行可编辑。
- **动作**：变体 a：删除最新行的 root/manifest（journal 保留）；变体 b：同时删除 journal（ROOT 保留）。
- **预期不变量**：**自愈（S）/ 失败关闭（F）**：a = 重建 head（ready，seq/root 一致）；b = `degraded` + `checkpoint_registry_unresolved`；写回复原；消融必红。
- **证据**：registry 行原文；journal head；重建后 seq/root；`state/reason`；消融结果。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F10`
- **复用**：`prebatch/evidence/**`（PRE-G6）+ `probe_checkpoint_bad.py`
- **风险 / 优先级**：高 / **P0**

#### A-F11 · 索引库损坏（D5）
- **前置**：分片 SQLite 索引；可定位 `shard_n.db` 与 manifest。
- **动作**：翻转 sqlite 头页/中页字节，或截断 DB；运行 `PRAGMA integrity_check`；触发 reader 查询。
- **预期不变量**：**失败关闭（F）+ 对账收口（R）**：`integrity_check != ok` ⇒ 隔离整库（不原地修）；全局 `DEGRADED/STALE`；新代重建后 root 一致；不得把损坏库当空库或静默跳过。
- **证据**：`integrity_check` 原文；损坏偏移；隔离记录；新代 manifest/root；重建前后计数。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F11`
- **复用**：`impl/wp03/**`（分片索引）+ `impl/wp08/**`（GC/pack）
- **风险 / 优先级**：高（D5 产品未实现 integrity_check）/ **P1**（当前可能 `UNDECIDABLE(product_no_integrity_check)`）

#### A-F12 · 崩溃：未提交 vs 已提交（D8）
- **前置**：可控子进程写事务；可 `SIGKILL`（Windows `taskkill /PID /F` 仅自有 PID）。
- **动作**：变体 a：`BEGIN` 后、`COMMIT` 前 kill；变体 b：`COMMIT` 后、checkpoint 前 kill；重开读行。
- **预期不变量**：**失败关闭（F）+ 自愈（S）**：a 未提交不可见、`integrity_check=ok`；b 已提交可读、op 台账恢复、恢复后必须对账；不得丢已提交、不得把未提交当已提交。
- **证据**：kill 时刻（`progress`）；事务阶段标记；重开后行/`seq/root`；`integrity_check`；对账结果；`orphans=[]`。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F12`
- **复用**：`lifecycle/evidence/probe_crash_recovery.py`、`results/crash_recovery.json`、`child_crash.py`
- **风险 / 优先级**：高 / **P1**

#### A-F13 · 在飞 op 台账恢复（D8）
- **前置**：可注入 `op.started` 无 `op.finished` 的遗留标记。
- **动作**：写入遗留 op 标记 + 重放 journal；重开；重复提交同一 payload。
- **预期不变量**：**自愈（S）+ 对账收口（R）**：恢复 op 台账并结算；幂等键保证不重复 apply；不得产生第二条内容/第二个 anchor；`processed==Δ` 或计数守恒。
- **证据**：op 台账前后；重复提交计数；行/`anchor_id` 去重；`seq` 单调。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F13`
- **复用**：`probe_crash_recovery.py` + `impl/wp07/**`（行版本/幂等）
- **风险 / 优先级**：中高 / **P1**

#### A-F14 · 老代 fallback / ROOT.prev 回滚可见性（G-1）
- **前置**：存在 ≥1 个旧代只读回退点；ROOT 可回退。
- **动作**：构造最新代 ROOT 不可解析或 digest 不符；观察是否自动提升旧代为 ready；显式 ROOT.prev 回退；核对 `root_pointer.rollback`。
- **预期不变量**：**失败关闭（F）**：旧代只读可见，不得自动把旧代当最新代 ready；不得自动删旧代；回退动作必须可观测（`root_pointer.rollback`）。
- **证据**：代际清单；`root_pointer`；`state`；旧代/新代 root；是否发生自动提升。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F14`
- **复用**：`impl/wp08/**`、`lifecycle/evidence/**`
- **风险 / 优先级**：中 / **P2**

#### A-F15 · 恢复来源分轴正确性（spec §5.2）
- **前置**：同时存在 journal、checkpoint、CAS、fs、旧代备份；可分别制造不一致。
- **动作**：分别构造「历史回滚目标」与「当前文档真值目标」两类恢复；检查取源顺序。
- **预期不变量**：**对账收口（R）**：历史/回滚 = journal→checkpoint→CAS→fs→备份；当前真值 = fs 第 1；anchor 声明只允许 Homura 正式化；禁止自动硬重置/自动删旧代/自动直写 `.anchors`。
- **证据**：每对象的取源记录；恢复后 root/行真值；禁止动作的静态/运行审计。
- **骨架**：`scripts/skel_a_fault_recovery.py :: A-F15`
- **复用**：`lifecycle/evidence/**`、`impl/wp08/**`
- **风险 / 优先级**：中 / **P2**

---

## 3. A-P：半写 / 冷启动 / reader（7 案）

#### A-P01 · 半片 → reader `not_ready`（PRE-F4 / D6）
- **前置**：4 分片 fixture（`shard_3` 为 partial，1–3 complete）；可写 manifest。
- **动作**：`coverage=partial`；读侧查询；对照 complete 与无 checkpoint 三态；走 `read_entries()` guard。
- **预期不变量**：**失败关闭（F）**：partial ⇒ `not_ready=True`；`read_entries()` → `CUI-E-900`；无 checkpoint → `CUI-E-901`；complete → 放行；`tree.entries` 保持 f38 兼容（已知可绕过余量须登记）。
- **证据**：manifest 三态；`not_ready`；guard 错误码；放行行数；`tree.entries` 行为。
- **骨架**：`scripts/skel_a_partial_readiness.py :: A-P01`
- **复用**：`lifecycle/evidence/probe_reader_not_ready.py`、`results/reader_not_ready.json`
- **风险 / 优先级**：高（半片当完整 = 假绿）/ **P0**

#### A-P02 · `.tmp` 存在但 final 不存在 / manifest complete 但 DB 缺失（D6）
- **前置**：分片发布流程可注入；manifest 可写。
- **动作**：变体 a：保留 `shard_N.db.tmp`、删除 final；变体 b：manifest 标 complete 但删除 `shard_N.db`。
- **预期不变量**：**失败关闭（F）+ 对账收口（R）**：a ⇒ manifest `partial` / reader `not_ready`；b ⇒ `complete_count != count(complete)` 检出并隔离；不得静默跳过该片。
- **证据**：文件清单；manifest 状态；`complete_count`；`not_ready`；错误码。
- **骨架**：`scripts/skel_a_partial_readiness.py :: A-P02`
- **复用**：`impl/wp06/**`、`impl/wp03/**`
- **风险 / 优先级**：高 / **P1**

#### A-P03 · 冷启动中断 + 断点续跑（D6 / C-AD-7）
- **前置**：1e4/1e5 分片构建；可在分片边界与中途中断。
- **动作**：变体 a：分片边界中断；变体 b：片内中途中断（`shard5 partial(500)`）；续跑。
- **预期不变量**：**自愈（S）+ 对账收口（R）**：`resume_from` 正确；`final==unique==N`、`dup==0`；中断时 final DB 不存在；不得把 partial 片算作完成。
- **证据**：中断点；`completed` 列表；`resume_from`；`final/unique/dup`；manifest；`orphans=[]`。
- **骨架**：`scripts/skel_a_partial_readiness.py :: A-P03`
- **复用**：`gap/wp7_cold/**`、`impl/wp06/**`
- **风险 / 优先级**：高 / **P1**

#### A-P04 · reader 五值契约（C-AD-10 / F-L5-08）
- **前置**：可构造 complete / partial / timeout / failed / corrupt 五种读侧返回。
- **动作**：逐值调用 reader；断言五值互不混同；构造 `claims==0` 且 `not_ready>0` / `timeout>0`。
- **预期不变量**：**失败关闭（F）**：`not_ready` ≠ 空、`timeout` ≠ 空、`corrupt` ≠ 空；`claims==0 && (not_ready>0 || timeout>0)` 禁止表达「无锚点」；`ok(rows=0)` 只允许「确认空」。
- **证据**：五值原文；`not_ready_count/timeout_count/complete_shard_count`；注入段文案；红先证（把 timeout 当空必红）。
- **骨架**：`scripts/skel_a_partial_readiness.py :: A-P04`
- **复用**：`probe_reader_not_ready.py`（扩五值）、`impl/wp03/**`（`not_ready` 实现）
- **风险 / 优先级**：高（超时≠空是硬红线）/ **P0**

#### A-P05 · 半片当完整的红先证 + complete_count 对账（D6）
- **前置**：与 A-P01 同 fixture；可关闭 guard 做反事实。
- **动作**：RED = 关闭 guard / 把 partial 当 complete，断言不得通过；GREEN = 开启 guard；对照 `complete_count == count(complete)`。
- **预期不变量**：**失败关闭（F）**：RED 必 `AssertionError`；GREEN 必须 `not_ready`；`complete_count` 与 manifest 计数一致。
- **证据**：RED/GREEN 两跑；`complete_count`；guard 开关记录；器械自检（partial 片确实被读到）。
- **骨架**：`scripts/skel_a_partial_readiness.py :: A-P05`
- **复用**：`probe_reader_not_ready.py`
- **风险 / 优先级**：高 / **P1**

#### A-P06 · 冷启动非阻塞边界（§13.3.7）
- **前置**：后台构建 worker 在跑；可测会话创建/首 token 路径。
- **动作**：构建期触发会话创建 / 首 token / 注入构建；测量索引 IO 与注入硬超时。
- **预期不变量**：**自愈（S）+ 失败关闭（F）**：会话创建路径零索引 IO；`prepare_prompt` 立即 `annotate_only`；注入构建硬超时 ≤50ms；禁止同步等后台 worker；拿不到 FRESH 证据时闭合 preflight 显式拒绝。
- **证据**：路径耗时分解；索引 IO 计数；注入超时；`annotate_only` 标记；preflight 拒绝记录。
- **骨架**：`scripts/skel_a_partial_readiness.py :: A-P06`
- **复用**：`impl/wp06/**`、`gap/wp7_cold/results/nonblocking.json`
- **风险 / 优先级**：中高 / **P1**

#### A-P07 · 陈旧 generation 清单 / 跨代 root 复用（I-6 / I-8）
- **前置**：两个 generation 的 manifest/DB；可切换读取。
- **动作**：保留旧代 manifest 指向新代 DB（或反之）；构造两个不同 root 同 generation。
- **预期不变量**：**失败关闭（F）**：generation 必须单调；跨代复用 root / 同代双 root ⇒ `QUARANTINED`；不得用旧 manifest 读新 DB 还报 ready。
- **证据**：generation 序列；manifest `generation`；两 root 原文；`state`；隔离记录。
- **骨架**：`scripts/skel_a_partial_readiness.py :: A-P07`
- **复用**：`impl/wp06/**`、`spec §13.3.6`
- **风险 / 优先级**：中高 / **P1**

---

## 4. A-C：并发 / 锁 / MMR（6 案）

#### A-C01 · 顺序两实例 + 锁关闭反事实（C-AD-19 / W-VERIFY-1）
- **前置**：空库（40 叶基线）/ seed（41）；可开/关持久 MMR 重载；可开/关写锁。
- **动作**：GREEN = 开锁 + reload，A 写 40 后 close，B open 写 seed；RED = lock off + reload off，A/B 均先 open 后写；CONTROL = 仅 reload 开。
- **预期不变量**：**对账收口（R）+ 失败关闭（F）**：GREEN 持久 `mmr_state.leaf_count == 并集`（空库 40 / seed 41），root/行真值一致；RED seed=21（旧 per-instance 覆盖）；CONTROL=41（GREEN 承重）；开锁第二写者 busy；不承诺真实并发多写者；R4 跨片 2PC 残差显式。
- **证据**：三跑 leaf_count/root/行数；`mmr_state` peaks；raw sqlite 真值；RED/CONTROL 对照；独立核验。
- **骨架**：`scripts/skel_a_concurrency_mmr.py :: A-C01`
- **复用**：`impl/wp07/cad19/**`、`impl/wp08/wverify1/**`、`landing/GL_C/WP07/**`
- **风险 / 优先级**：高（root/MMR 静默缺失对方叶）/ **P0**

#### A-C02 · 第二写者 busy + lock_status 原因（C-AD-15 / GAP-M3）
- **前置**：第一写者已持有写锁；第二写者构造时即取写锁（不得构造只读并发实例）。
- **动作**：第二写者提交写；观察错误码与 `lock_status()`；释放后再写。
- **预期不变量**：**失败关闭（F）**：显式 `IDX-E-BUSY` / `CUI-E-206`；不得静默写入 / 静默降级为只读；`lock_status` 必须暴露 holder_pid / reason（现状 `result=null` 须登记为缺口）。
- **证据**：错误码；`lock_status` 原文；holder_pid；释放后成功写；计数守恒。
- **骨架**：`scripts/skel_a_concurrency_mmr.py :: A-C02`
- **复用**：`impl/wp07/**`、`gap/wp6_multi/results/cuilock.json`
- **风险 / 优先级**：高 / **P0**

#### A-C03 · 两写者 20/20 + 计数守恒（C-AD-15）
- **前置**：两进程；`BEGIN IMMEDIATE` + `busy_timeout`；可读 raw sqlite。
- **动作**：两写者各提交 20 次（含幂等重复）；统计 `accepted / applied / explicitly_rejected`。
- **预期不变量**：**对账收口（R）**：`accepted == applied + explicitly_rejected`（幂等重复单列）；`final_row_version == applied`；无静默丢写；争用显式 busy；kill 后 `integrity_check=ok`。
- **证据**：20/20 记录；三计数等式；`row_version`；幂等单列；`integrity_check`。
- **骨架**：`scripts/skel_a_concurrency_mmr.py :: A-C03`
- **复用**：`impl/wp07/**`、`gap/wp6_multi/results/concurrency.json`
- **风险 / 优先级**：高 / **P0**

#### A-C04 · naive RMW 反例（RED，证明判据有区分力）
- **前置**：同 A-C03；可运行对照实现（read-modify-write，跨事务）。
- **动作**：两写者对同一行 `base=0` 做 `+1`；对照实现不加锁。
- **预期不变量**：**失败关闭（F）**：naive 实现 `final==1`（静默丢写）必须被判红；这是**判据区分力证据**，不得被当成产品行为；正式产品路径必须 `final==2`。
- **证据**：naive `base1/base2/final`；RED 断言原文；产品路径对照。
- **骨架**：`scripts/skel_a_concurrency_mmr.py :: A-C04`
- **复用**：`gap/wp6_multi/**`
- **风险 / 优先级**：中高（D-T1 防恒真）/ **P1**

#### A-C05 · 锁持有者被 kill / stale lock（D8 + 锁）
- **前置**：写者持锁；可 `taskkill` 自有 PID。
- **动作**：kill holder；第二写者尝试取锁；观察 stale 判定与 `integrity_check`。
- **预期不变量**：**自愈（S）+ 失败关闭（F）**：PID 已死 / 年龄 >3600s 才可清 stale；PID 仍活不得抢占；不得死锁；`integrity_check=ok`；不得按进程名/端口模糊杀。
- **证据**：holder PID/年龄；stale 清除记录；第二写者结果；`integrity_check`；`orphans=[]`。
- **骨架**：`scripts/skel_a_concurrency_mmr.py :: A-C05`
- **复用**：`test_reports/_harness/heavy_case_lock.py`、`impl/wp07/**`
- **风险 / 优先级**：中高 / **P1**

#### A-C06 · 跨片 2PC 残差（R4）
- **前置**：`router.db` + `shard_n.db`；可注入两库提交间失败。
- **动作**：在 router 提交后、shard 提交前 kill/抛错；重开对账。
- **预期不变量**：**失败关闭（F）+ 对账收口（R）**：必须检出非原子（router/shard 不一致）；显式残留/`BLOCKED`；**不得**宣称跨库原子；对账差分须逐条归因。
- **证据**：两库行/root；失败点；差分清单；归因；恢复动作。
- **骨架**：`scripts/skel_a_concurrency_mmr.py :: A-C06`
- **复用**：`impl/wp08/**`、`landing/GL_C/WP08/**`
- **风险 / 优先级**：中高（已知残差）/ **P1**

---

## 5. A-S：变更源 / 四值 / 溢出（6 案）

#### A-S01 · RDCW overflow `TRUE+0` 静默丢事件（GAP-S1 / D7 / F-L5-07）
- **前置**：真实 RDCW reader 循环 + fake kernel 可注入 `count=0`；FS 观测面可数文件。
- **动作**：消费者停滞 1.97s + 4KB 变更；内核返回 `TRUE + lpBytesReturned=0`；观察捕获数与 overflow/rebalseline。
- **预期不变量**：**失败关闭（F）**：`count==0` 必须计 overflow + 强制 rebaseline；不得当正常读取；不得出现 1/3000 静默丢；rebaseline 后 lag=0、状态 `STALE→REBUILDING→FRESH`。
- **证据**：内核调用序列（count/ok）；raw_events；overflow 计数；lag missing/extra/stale；状态迁移；FS 文件数。
- **骨架**：`scripts/skel_a_source_freshness.py :: A-S01`
- **复用**：`gap/wp4_source/rdcw_watcher.py`、`lifecycle/evidence/probe_overflow.py`、`results/overflow_semantics.json`
- **风险 / 优先级**：高（静默丢事件破坏发现完整性）/ **P0**

#### A-S02 · overflow 哨兵防误报（GAP-S1 风险缓解）
- **前置**：正常空读（无变更）与真正 overflow 两种 `count=0`。
- **动作**：变体 a：无变更时 `count=0`；变体 b：内核丢事件 `count=0`；对照 floor 判定。
- **预期不变量**：**失败关闭（F）**：只有「`TRUE` 且零字节」的真实溢出才触发 rebaseline；正常空读不得误报；哨兵自检必须可复算；误报也须留痕。
- **证据**：两 case 的 count/ok/lag；哨兵值；误报计数。
- **骨架**：`scripts/skel_a_source_freshness.py :: A-S02`
- **复用**：`probe_overflow.py`
- **风险 / 优先级**：中高（修 overflow 引入误报）/ **P1**

#### A-S03 · watcher-only 永不 FRESH + lag 阈值（C-AD-11 / I-2）
- **前置**：`source_kind=rdcw_only`；可制造小 lag 与大 lag。
- **动作**：稳态无 lag；制造 lag 低于/高于阈值；观察四值。
- **预期不变量**：**失败关闭（F）**：watcher-only 稳态必须 `DEGRADED`（结构性，永不 FRESH）；lag>阈值 ⇒ `STALE(rebaseline_required)`；不得静默 FRESH；注入面标注「可能不完整」。
- **证据**：`source_kind`；`state`；`lag`；`requires_rebaseline`；注入面文案。
- **骨架**：`scripts/skel_a_source_freshness.py :: A-S03`
- **复用**：`gap/wp4_source/freshness.py`、`impl/wp05/**`
- **风险 / 优先级**：高 / **P1**

#### A-S04 · 停机窗口 50 变更（GAP-S2 / D7 / C-AD-11）
- **前置**：watcher 可停/启；可制造 20 add + 10 delete + 20 modify。
- **动作**：停 watcher；变更 50；启 watcher；观察是否补发、状态与对账；执行 rebaseline。
- **预期不变量**：**失败关闭（F）+ 自愈（S）**：重启后不得静默 FRESH；必须 `STALE(rebaseline_required)` 或 `DEGRADED`；对账报 missing/extra/stale；rebaseline 后 lag=0 / FRESH。
- **证据**：停机窗口变更清单；lag 计数；状态；rebaseline 前后 root；补发事件数（预期 0）。
- **骨架**：`scripts/skel_a_source_freshness.py :: A-S04`
- **复用**：`gap/wp4_source/**`、`impl/wp05/**`
- **风险 / 优先级**：高 / **P0**

#### A-S05 · USN 非管理员 `WinError 5` 回退（GAP-S6）
- **前置**：非管理员；`CreateFileW(\\.\D:)` 可触发 `WinError 5`。
- **动作**：尝试 USN 打开；观察 `opened/winerror`；回退 watcher-only。
- **预期不变量**：**失败关闭（F）**：USN `BLOCKED` / `UNKNOWN`；必须回退 `DEGRADED`；不得把 USN 不可用当 FRESH；不得提权强求。
- **证据**：`opened`；`winerror`；回退后 `source_kind/state`；注入面文案。
- **骨架**：`scripts/skel_a_source_freshness.py :: A-S05`
- **复用**：`gap/wp4_source/runs/usn/**`
- **风险 / 优先级**：中 / **P2**

#### A-S06 · 目录事件分类 + op 归一（GAP-S5 / GAP-D1）
- **前置**：可制造文件/目录 add/modify/delete/rename；事件含 path 类型快照。
- **动作**：统计目录 modify 事件占比；检查父目录 modify 是否被当文件变更；检查 op 归一。
- **预期不变量**：**对账收口（R）**：目录事件按路径类型快照标注；父目录 modify 不得计入文件 Δ；`change/add/unlink` 与 `modify/add/delete` 必须归一为唯一 `op`；非法 op 显式拒绝。
- **证据**：事件分类计数；目录/文件比例；op 归一表；非法 op 拒绝原文。
- **骨架**：`scripts/skel_a_source_freshness.py :: A-S06`
- **复用**：`gap/wp4_source/rdcw_watcher.py`、`impl/wp04/**`（op 白名单）
- **风险 / 优先级**：中高 / **P1**

---

## 6. A-B：边界 / rename / >4KB / 桥 / 状态（11 案）

#### A-B01 · >4KB 晚声明盲区（GAP-D2 / F8-G1）
- **前置**：5KB 文档，锚点声明位于 offset 5002；`PROBE_BYTES=4096`。
- **动作**：D2 读取头 4096B；抽取 claim；查询 `blind_spots` 与注入面。
- **预期不变量**：**失败关闭（F）**：必须 `oversize_blind` + `DEGRADED` + 盲区清单；`bytes_read=4096`（有界）；`is_confirmed_empty(blind>0)=False`；**不得**表达「无锚点」；逐条可见性字段缺失须登记（F8-G1）。
- **证据**：文档偏移；claim 位置；`bytes_read`；`blind_spots`；`source_state`；注入段文案。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B01`
- **复用**：`impl/wp04/**`、`impl/wp08/**`（>4KB 验证）
- **风险 / 优先级**：高（永久盲区被当空）/ **P0**

#### A-B02 · >4KB 早声明可见 vs `no_header` 确认空
- **前置**：8KB 文档声明在头部；43B 无 header 文档。
- **动作**：分别抽取；对照 `claimed` / `no_header` / `oversize_blind`。
- **预期不变量**：**失败关闭（F）+ 对账收口（R）**：早声明可见（`claimed`）；无 header 小文件 = `no_header`（确认空）；二者和 `not_ready`/`blind` 必须可区分；不得互相冒充。
- **证据**：三类结果；`bytes_read`；`blind_spots`；`is_confirmed_empty`。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B02`
- **复用**：`impl/wp04/**`（oversize cases）
- **风险 / 优先级**：中高 / **P1**

#### A-B03 · delete before image 缺失（GAP-D2）
- **前置**：schema 要求 `delete` 带 `before_hash`；可构造缺失/错误 before。
- **动作**：提交 `op=delete` 且 `before_hash` 缺失/不匹配；观察契约与 reverse 行为。
- **预期不变量**：**失败关闭（F）**：缺失 `before_hash` 必须显式拒绝（契约错误）；不可反推时不得静默「删除成功」；不得用空 before 覆盖。
- **证据**：schema 校验原文；`before_hash`；reverse 结果；错误码。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B03`
- **复用**：`public/schema/**`（只读）、`impl/wp04/**`、`impl/wp02/**`
- **风险 / 优先级**：高 / **P1**

#### A-B04 · rename path-only + case-only（D2 / Q8）
- **前置**：已索引文档；可做普通 rename 与 Windows case-only rename。
- **动作**：rename；读回 `anchor_id / generation / body_hash / path`；再做 case-only。
- **预期不变量**：**对账收口（R）**：rename 仅迁移 `path`；`anchor_id/generation/body_hash` 不变；旧 path 消失；case-only 不产生重复 anchor；幂等键不含 path。
- **证据**：rename 前后四字段；旧/新 path 查询；重复行计数；幂等键。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B04`
- **复用**：`impl/wp04/**`、`impl/wp08/**`（rename 验证）
- **风险 / 优先级**：高 / **P1**

#### A-B05 · rename 跨卷非原子（GAP-D8 / Q8）
- **前置**：跨卷（D:→C:）rename；可注入中间失败。
- **动作**：执行跨卷 rename；在中途 kill/失败；观察 `cross_volume` 字段与索引。
- **预期不变量**：**失败关闭（F）**：必须标 `cross_volume=true`；不得假设原子；失败时旧/新至少一方可解释，不得两边都丢；对账可发现。
- **证据**：`cross_volume`；失败点；旧/新 path 查询；行计数；对账差分。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B05`
- **复用**：`impl/wp04/**`、`impl/wp08/**`
- **风险 / 优先级**：中高 / **P1**

#### A-B06 · delete / rename 注入一致性 + 顺序
- **前置**：锚点已注入；事件序列可控。
- **动作**：delete 后查询注入段；rename 后查询；乱序事件（rename 先于 add）观察。
- **预期不变量**：**对账收口（R）**：delete 后锚点全退出注入段；rename 后新 path 同 `anchor_id`；事件顺序与 seq 一致；乱序不得产生幽灵/重复。
- **证据**：注入段前后；anchor 集合；seq 顺序；重复/幽灵计数。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B06`
- **复用**：`impl/wp04/**`、`impl/wp03/**`（注入段）
- **风险 / 优先级**：高 / **P1**

#### A-B07 · 桥 down / SSE 断连后的追平（R-WP04-V6）
- **前置**：D2 事件消费经桥/SSE；可停桥或断流；可读水位。
- **动作**：断流期间产生 Δ；恢复连接；观察是否补发/对账。
- **预期不变量**：**失败关闭（F）+ 对账收口（R）**：断连期间不得 FRESH；恢复后按 `last_cui_seq/root` 水位追平；无法追平时显式 `STALE/DEGRADED`；不得静默丢 Δ。
- **证据**：断流窗口；Δ 清单；水位前后；追平结果；状态；注入段差异。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B07`
- **复用**：`impl/wp08/**`（水位对账）、桥侧（只读）
- **风险 / 优先级**：高（桥接线未做，可能 `UNDECIDABLE(no_bridge_wiring)`）/ **P0**

#### A-B08 · 桥事件字段缺失 / op 词表不一致（GAP-D1/D2）
- **前置**：可注入缺 `anchor_id/content_oid/op` 的事件；两种词表。
- **动作**：分别投递缺失字段与非法 op；观察消费端。
- **预期不变量**：**失败关闭（F）**：字段缺失必须显式失败（不得默认值/猜测）；`op` 不在白名单必须拒绝；不得静默错配。
- **证据**：事件原文；拒绝错误原文；消费端计数；schema 校验。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B08`
- **复用**：`impl/wp04/**`（op 白名单）、`public/schema/**`（只读）
- **风险 / 优先级**：高 / **P1**

#### A-B09 · 文件读取权限拒绝（ACL）
- **前置**：目标文件 ACL 拒绝读取；D2 探针可运行。
- **动作**：抽取该文件；观察错误与状态。
- **预期不变量**：**失败关闭（F）**：显式 `DEGRADED` / 盲区；不得崩溃；不得当「确认无锚点」；不得静默跳过而无计数。
- **证据**：错误码/异常原文；`blind_spots`；状态；后续查询。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B09`
- **复用**：`impl/wp04/**`（D2 探针）
- **风险 / 优先级**：中高 / **P1**

#### A-B10 · 8 态可观测 + healthz O(1)（C-AD-16）
- **前置**：可诱导 `INITIALIZING / FRESH / STALE / DEGRADED / UNKNOWN / REBUILDING / QUARANTINED / DRAINING` 八态；`healthz` 可计时。
- **动作**：逐态观测 `state`、`state_reason`、`state_since`、`evidence_ref`；对 healthz 做 2000 次计时并与文件数 ×10 对照。
- **预期不变量**：**失败关闭（F）**：8 态全覆盖；缺 `state_reason/state_since/evidence_ref` 任一即拒绝（I-5）；healthz O(1)（无全量 verify；ratio 接近 1）；无 producer 的状态必须标 `PARTIAL/UNDECIDABLE`，不得硬凑。
- **证据**：8 态表；四字段；healthz 均值/ratio；`PARTIAL` 清单。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B10`
- **复用**：`impl/wp08/probe/**`（C-AD-16）、`impl/wp05/**`（状态生产）
- **风险 / 优先级**：中高（现状 8 态 PARTIAL）/ **P1**

#### A-B11 · 状态不变量与 56 迁移（C-AD-9 / I-1..I-10）
- **前置**：`transition()` 可调用；40 合法 / 16 非法迁移表。
- **动作**：表驱动跑 56 有序对；重点反例 `STALE→FRESH`、`DRAINING→FRESH`、`QUARANTINED` 无授权迁出。
- **预期不变量**：**失败关闭（F）**：表外拒绝且不写状态；`STALE→FRESH` 必须经 REBUILDING/rebaseline；`QUARANTINED` 无 `authorized_by` 不得迁出；`INITIALIZING` 不得当 FRESH；`REBUILDING` 的 complete 片不得作闭合证据。
- **证据**：56 对表；拒绝原文；状态前后；`authorized_by`。
- **骨架**：`scripts/skel_a_boundary_bridge.py :: A-B11`
- **复用**：`impl/wp05/**`（transition 执行器）
- **风险 / 优先级**：中高 / **P1**

---

## 7. A-R：资源 / 性能 / 时钟 / GC（7 案）

#### A-R01 · 磁盘满（写入 / 证据）
- **前置**：小容量临时盘/配额，或注入 ENOSPC；可写 journal/CAS/证据目录。
- **动作**：在 commit / CAS fsync / 证据落盘时触发 ENOSPC。
- **预期不变量**：**失败关闭（F）**：不得出现部分提交可见；显式错误（`CUI-E-...`）；证据写失败时该案 `UNDECIDABLE(reason=evidence_write_failed)`，**绝不 PASS**；写回空间后恢复。
- **证据**：ENOSPC 注入点；错误码；DB 行/`seq`；证据文件状态；恢复记录。
- **骨架**：`scripts/skel_a_resource_perf.py :: A-R01`
- **复用**：`lifecycle/evidence/**`、`impl/wp02/**`
- **风险 / 优先级**：高 / **P0**

#### A-R02 · 磁盘 IO 饱和 + C-AD-14 四指标
- **前置**：产品接线 reconcile + preempt 抢占点；可制造 I/O 饱和（不跑 1e6；1e4/1e5 级别）。
- **动作**：并行注入 + 对账；测 `preempt p95`、注入 `ratio`、`slice`、`RSS`。
- **预期不变量**：**失败关闭（F）**：四项**同时**成立才可声明（preempt p95≤50ms、I/O ratio≤2.0、slice≤20s、RSS<1GB）；任一不成立 = 不通过；CPU-spin ratio 残差须单列，不得混入 I/O ratio 充数。
- **证据**：四指标原始样本；p95/median；ratio 定义（I/O vs CPU-spin）；RSS 曲线；`heavy_case_lock` 记录。
- **骨架**：`scripts/skel_a_resource_perf.py :: A-R02`
- **复用**：`impl/wp08/preempt_slice/probe_cad14.py`、`FOUR_METRIC_TABLE.md`、`impl/wp08/verify2/**`
- **风险 / 优先级**：高（C-AD-14 为闭合判据）/ **P0**

#### A-R03 · 时钟漂移 / 非单调时间（Q16）
- **前置**：事件 `ts` 可注入回退/跳变；`seq` 单调。
- **动作**：构造 `ts` 倒退、重复、跳变；观察排序与水位。
- **预期不变量**：**对账收口（R）**：排序/水位以 per-source `seq` + 全局并水位为准，不以 wall clock 为准；不得因 `ts` 倒退丢事件或重复；`source_seq` 单调。
- **证据**：`ts/seq` 序列；排序结果；水位；丢/重计数。
- **骨架**：`scripts/skel_a_resource_perf.py :: A-R03`
- **复用**：`impl/wp05/**`、`gap/wp4_source/**`
- **风险 / 优先级**：中 / **P2**

#### A-R04 · GC / retention 与 reader 竞态（WP-08 pack/gc）
- **前置**：≥2 代；GC 可运行；reader 持有旧代引用。
- **动作**：reader 打开旧代后触发 GC；再查询；对照 retention 策略。
- **预期不变量**：**失败关闭（F）**：旧代不得在 ≥1 个只读回退点之前被删；被回收时 reader 必须 `not_ready`/显式旧代不可用；不得 use-after-free / 静默返回空。
- **证据**：代际清单；GC 动作；reader 结果；`not_ready`；retention 配置。
- **骨架**：`scripts/skel_a_resource_perf.py :: A-R04`
- **复用**：`impl/wp08/pack_fs/**`、`impl/wp08/probe/**`（GC）
- **风险 / 优先级**：中高 / **P1**

#### A-R05 · 1MB 单帧回归（GAP-P2）
- **前置**：reverse delta 可构造 >1MB 单条；分段阈值 256KB。
- **动作**：变体 a：强制单帧 >1MB（RED）；变体 b：走分段（GREEN）；读回 N/N。
- **预期不变量**：**失败关闭（F）+ 自愈（S）**：单帧 >1MB 必须显式 `CUI-E-204`（不得静默截断）；分段后每段 ≤256KB、清单原子发布、流式读回 N/N；不得因分段丢记录。
- **证据**：单帧大小；错误码；段清单；段大小；读回计数；RSS 增量。
- **骨架**：`scripts/skel_a_resource_perf.py :: A-R05`
- **复用**：`gap/wp2_persist/**`、`impl/wp02/**`
- **风险 / 优先级**：高 / **P1**

#### A-R06 · 内存交叉点 + 热路径全扫（GAP-A1 / GAP-A2）
- **前置**：memory 后端可跑到 guard；索引可 `EXPLAIN`；1e4/1e5 级别。
- **动作**：变体 a：memory 接近 1.89e6/2.15e6 交叉点，观察 guard/RSS；变体 b：注入段走全扫 vs 索引，`EXPLAIN` 断言。
- **预期不变量**：**失败关闭（F）**：memory 仅 ≤1e5 LRU；1e6+ 必须落盘/分片；不得 1GB 爆内存；热路径必须 `SEARCH ... USING INDEX`，fullscan/indexed ratio >5；全扫仅基线/对账/重建。
- **证据**：built/RSS 曲线；交叉点；`EXPLAIN` 原文；fullscan/indexed 两跑比值；`processed==Δ`。
- **骨架**：`scripts/skel_a_resource_perf.py :: A-R06`
- **复用**：`gap/wp1_scale/**`、`impl/wp03/**`
- **风险 / 优先级**：高 / **P1**

#### A-R07 · 重活进程 kill / 全局锁（process kill + heavy_case_lock）
- **前置**：重活（>30s）持 `heavy_case_lock`；可 kill 自有 PID 树。
- **动作**：kill 构建 worker；检查锁状态、orphan、DB、resume。
- **预期不变量**：**自愈（S）+ 失败关闭（F）**：锁释放或 stale（PID 死）可清；不得抢占活 PID；`orphans=[]`；`integrity_check=ok`；可 resume；不得留活实例。
- **证据**：锁 owner/age；kill PID；`heavy_case_last_run.json`；`orphans.json`；resume 结果。
- **骨架**：`scripts/skel_a_resource_perf.py :: A-R07`
- **复用**：`test_reports/_harness/heavy_case_lock.py`、`gap/wp7_cold/**`
- **风险 / 优先级**：中高（第一等工程事故边界）/ **P1**

---

## 8. 最高优先级 10 案（建议先做）

| # | 案 ID | 理由 | 关联已暴露缺口 |
|---:|---|---|---|
| 1 | **A-F01** | ROOT 1B 篡改后仍 ready = 全部闭合证据可被污染 | F-L5-01 / PRE-F1 / D1 |
| 2 | **A-F02** | ROOT↔digest 交叉校验未验证，组合注入可能 fail-open | C-AD-18 / G-7 |
| 3 | **A-F03** | CAS 缺失仍 verify ok = 假绿 | F-L5-02 / PRE-F2 / F-2 |
| 4 | **A-F06 / A-F07 / A-F09** | ghost / registry 丢失 / 双丢 → seq=0 或静默 ready | F-L5-04/05 / PRE-F3/G2 |
| 5 | **A-P01 / A-P04** | 半片当完整 / 超时当空 = 读侧假绿 | PRE-F4 / F-L5-08 / C-AD-10 |
| 6 | **A-C01** | 持久 MMR 被按实例覆盖 = root 承诺静默缺失 | W-VERIFY-1 / C-AD-19 |
| 7 | **A-C02** | 第二写者 busy / lock_status 原因缺失 | C-AD-15 / GAP-M3 |
| 8 | **A-S01** | overflow `count==0` 静默丢 2999/3000 | GAP-S1 / F-L5-07 / D7 |
| 9 | **A-S04** | 停机窗口 50 变更永久缺失 / 静默 FRESH | GAP-S2 / C-AD-11 / D7 |
| 10 | **A-R02** | C-AD-14 四指标同时成立是闭合判据 | C-AD-14 |

**备选（前 10 替补）**：A-F05（journal torn vs corrupt）、A-F11（索引库损坏 / D5）、A-B01（>4KB 永久盲区）、A-R05（1MB 帧）、A-B07（桥 down / SSE 断连）。

---

## 9. 脚本骨架索引

| 文件 | 覆盖案 | 定位 |
|---|---|---|
| `scripts/README.md` | — | 执行前必读：F40 唯一入口、时间墙、资源门、红先证、证据九件套、复用资产 |
| `scripts/_skeleton.py` | — | 共享骨架模板（OUTLINE ONLY；preflight → setup → red/green → evidence → cleanup） |
| `scripts/skel_a_fault_recovery.py` | A-F01..A-F15 | 故障 / 损坏 / 恢复 |
| `scripts/skel_a_partial_readiness.py` | A-P01..A-P07 | 半写 / 冷启动 / reader |
| `scripts/skel_a_concurrency_mmr.py` | A-C01..A-C06 | 并发 / 锁 / MMR |
| `scripts/skel_a_source_freshness.py` | A-S01..A-S06 | 变更源 / 四值 / 溢出 |
| `scripts/skel_a_boundary_bridge.py` | A-B01..A-B11 | 边界 / rename / >4KB / 桥 / 状态 |
| `scripts/skel_a_resource_perf.py` | A-R01..A-R07 | 资源 / 性能 / 时钟 / GC |

> 骨架均**不可执行**（`OUTLINE_ONLY`；`__main__` 直接 `SystemExit`）。落地时由实现叶把对应 case 的 `run_*` 填实，再经 F40 入口执行；不得跳过 preflight / 红先证 / 器械自检。

---

## 10. 建议交给谁压测（归属与串并行）

> 原则：**实现者不给自己当裁判**；每类先由实现组补/复跑，再由**独立核验叶**复跑关键小规模 case；重活串行持 `heavy_case_lock`。

| 分类 | 首选压测归属 | 协同 / 独立核验 | 说明 |
|---|---|---|---|
| A-F01..A-F05（ROOT/journal/CAS） | **GL-A**（CUI 核心 / checkpoint / journal） | GL-C（WP-08 digest/verify）+ 独立核验叶 | GL-A 拥有 `runtime/checkpoint/journal`；GL-C 提供 root/digest 交叉校验；不得由同一叶既改又验 |
| A-F06..A-F10（checkpoint/registry） | **GL-A** | GL-C + 独立核验叶 | PRE-F3/G2/G6 修复已落，需回归 + 组合注入 |
| A-F11..A-F15（索引库/崩溃/代际/来源） | **GL-C**（WP-08） | GL-A（WP-02 崩溃）+ 独立核验叶 | D5 integrity_check 可能 `UNDECIDABLE(product_no_integrity_check)` |
| A-P01..A-P07（半写/冷启动/reader） | **GL-A**（WP-06 冷启动）+ **GL-B**（WP-03 索引） | 独立核验叶；f38 回归 | reader 五值契约归 WP-03/06 共担 |
| A-C01..A-C06（并发/锁/MMR） | **GL-C**（WP-07/08） | 独立核验叶；`heavy_case_lock` | C-AD-19 已有实现证据，需场景化回归 |
| A-S01..A-S06（变更源/四值） | **GL-A**（WP-05） | 独立核验叶 | RDCW 真实循环 + fake kernel；禁 sleep 撞概率 |
| A-B01..A-B06（>4KB/delete/rename） | **GL-B**（WP-04） | GL-C（WP-08 rename/>4KB 验证）+ 独立核验 | 桥接线未做时，桥侧案件标 `UNDECIDABLE(no_bridge_wiring)` |
| A-B07..A-B09（桥/SSE/权限） | **主线程 / 桥 owner**（文件级令牌） | GL-B（D2 消费）+ 独立核验 | 改桥需主线程令牌；本节点不碰桥 |
| A-B10..A-B11（8 态/迁移） | **GL-C**（WP-08）+ **GL-A**（WP-05 状态生产） | 独立核验 | 8 态现状 PARTIAL，缺 producer 的态标 `UNDECIDABLE` |
| A-R01..A-R07（资源/性能/GC） | **GL-B**（WP-03 规模）+ **GL-C**（WP-08 C-AD-14/GC） | 独立核验 + `heavy_case_lock` owner | 只跑 1e4/1e5；不跑 1e6；重活串行 |

**执行顺序建议**：先 P0 的 F/P/C/S 面（失败关闭与静默丢），再 B 面（边界/注入），最后 R 面（资源/性能）；每类先 1e4 冒烟 + 红先证，再 1e5 复跑；**全部经 F40**。

---

## 11. 残差与明确边界

| ID | 边界 / 残差 | 处理 |
|---|---|---|
| S-A-1 | 本文件为**设计**，未执行 | 不得引用为 PASS；执行后另落证据 |
| S-A-2 | 场景发散 A 只覆盖**故障/对抗**；正常用户流程与 UI 观感归场景 B / MDLT / 人类 [V] | 不越界 |
| S-A-3 | 桥接线（R-WP04-V6）未做；A-B07/A-B08 可能 `UNDECIDABLE(no_bridge_wiring)` | 待主线程令牌 / 桥 owner |
| S-A-4 | D5 `integrity_check` 产品未必实现；A-F11 可能 `UNDECIDABLE(product_no_integrity_check)` | 不得写成红/绿 |
| S-A-5 | 8 态中 INITIALIZING/DRAINING 等可能无 producer；A-B10 可能 `PARTIAL` | 不硬凑 |
| S-A-6 | C-AD-14 的 ratio 定义需区分 I/O 与 CPU-spin；不得用 CPU-spin 残差充 I/O 通过 | 单列残差 |
| S-A-7 | 1e8 不在本场景范围；1e6 也不跑 | 只 1e4/1e5 |
| S-A-8 | 本节点未向下委派；task_id 由拉起方捕获回填 | 不自述 task_id |

---

## 12. 写面自证 / 未执行声明

**本节点实际写**：
1. `test_reports/f37/drift/anchor-discovery/scenarios/A/SCENARIOS.md`（本文件）
2. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/README.md`
3. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/_skeleton.py`
4. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/skel_a_fault_recovery.py`
5. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/skel_a_partial_readiness.py`
6. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/skel_a_concurrency_mmr.py`
7. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/skel_a_source_freshness.py`
8. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/skel_a_boundary_bridge.py`
9. `test_reports/f37/drift/anchor-discovery/scenarios/A/scripts/skel_a_resource_perf.py`

**本节点未写**：`modules/**`、`public/**`、`.anchors/**`、`.eureka/**`、`.trae/**`、根 `AGENTS.md`、`current-note.md`、cherry、桥侧文件。
**未执行**：未跑任何探针 / 测试 / dev / live；未跑 1e6；未重启核/桥；未 pip；未弹窗。
**独立核验需求**：本场景目录是自建设计产物；进入压测前须由独立核验叶 / GN-004 按本文件与四锚对照审查（尤其 P0 判据的可机判性、红先证设计、`UNDECIDABLE` 边界）。
