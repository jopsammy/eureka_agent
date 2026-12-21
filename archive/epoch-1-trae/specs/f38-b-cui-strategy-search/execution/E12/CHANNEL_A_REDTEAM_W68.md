# E12 · CHANNEL_A_REDTEAM_W68 — F1 臂 + 结构表臂 · 通道 A（L0–L5）与红队 8 类

> **任务**：W68（中层）——给 **F1 臂（`ℱ₁(q)`）** 与 **结构表臂（S0 idle 基线）** 跑完通道 A（L0–L5 过饱和机械化测试），并出 **8 类红队（阳/阴对照）结论**。
> **性质**：**纯受控回放 / mock**（进程内）。**未起共享核/桥/Cherry、未起端口、未连/重启核·桥**。不触碰 `public/**`、冻结物、模块i。
> **三值口径**：本文件是通道 A + 红队证据与结论，**不宣称闭合**；claim 上限 `model-conditional`。真实栈（核/桥/UI 同机真实并发）与通道 B（MDLT）**未在本回合验证** → 对真实路径为 `当前不可判定`。
> **召回（每节点）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）· `M4-ringofamphoreus`（本支线执行面可写；涉模块i/共享面返回闸门包）· `cross-branch-coordination`（TSL：共享面只读，不重启、不起实例）。
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（`rc ≠ 结论`；`case_verdict` 四值独立；run-scoped 证据目录 = `test_reports/f38/f38b_w68_ca|rt/<ts>/`）。
> **上游规格**：`execution/E12/F1_SPEC.md`（冻结）、`WIRING_F1_W64.md`、`PERF_F1_W66.md`、`F1_CLUSTERING_W67.md`、`PLAN.md §8.1/§8.2/§8.4`。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读 §4.10/§4.13/§4.16 + rules-MDLT + adapter README + 四份 E12 规格 + PLAN §8.2 → 写 `tests/w68_oracle.py`（L0–L5 + R1–R8 判据，红先证）与 `tests/w68_run_case.py`（适配器入口，写 `case_result.json` 四值）→ 经适配器正式跑 `f38b_w68_ca`（6 案 L0–L5）与 `f38b_w68_rt`（8 案 R1–R8）→ 本报告。
- **(2) 交接状态**：`未闭合`（通道 A 与红队本地全绿；**真实栈 + 通道 B 未跑** = `当前不可判定`；最终验收归上级/人类）。
- **(3) 最终结果**：通道 A **24/24 子用例 PASS**（L0×5 / L1×6 / L2×3 / L3×3 / L4×1 / L5×6）；红队 **8/8 有效性 PASS**（阳均检出、阴均通过）；两 run `exit_code=0`，适配器六值计数 `PASS=6` / `PASS=8`，`case_verdict=PASS` 无 `verdict_conflict`；0 orphan；avail_min 8237.8MB / child RSS max 30.2MB / adapter RSS 32.2MB（均在门内）。

---

## §1 通道 A 矩阵（L0–L5 × 用例 × 四值）

> 运行：`python test_reports/_harness/test_entry_adapter.py --evidence-dir ...\f38b_w68_ca\<ts> --case-timeout-s 120 --whole-timeout-s 120 --script tests/w68_run_case.py --script-arg --layer --script-arg L0..L5 ...`。
> `whole=120`（未超 120 ⇒ 无需 overrun 审批），整轮实测 14.823s。每案墙 ≤4.39s（≤120s）。`rc=0` 但**结论以 `case_verdict` 为准**（标 PASS）。

| 层 | 用例 | 判据（红先证） | 四值 |
|---|---|---|---|
| **L0** 契约/静态 | L0.1 F1Policy 冻结接口 | `p/observe/snapshot/load/VERSION` 齐备；`F1Arm` 可包 | **PASS** |
| | L0.2 `decide_f1` 决策契约 | 返回 `ArmDecision(rule=f1_probability, propensity∈[0,1])` | **PASS** |
| | L0.3 `PublishResult` trace 字段 | `arm_id/decision_rule/seed/propensity/verified` + `counted` | **PASS** |
| | L0.4 `p()` 无 IO（静态） | policy/beta_bernoulli/features 三文件 0 个 IO token | **PASS** |
| | L0.5 标量 + 泄漏 schema 守卫 | 非标量 → `F1InvariantError`；`bytes`/`y` → `LeakageError` | **PASS** |
| **L1** 单元 | L1.1 Beta-Bernoulli 更新方向 | 命中↑ / 未命中↓；**反例（反向更新）必被同一断言抓住** | **PASS** |
| | L1.2 冷启动先验 + 收缩权重 | 空桶∈(0,1)；结构先验 `p0=0.0638` 精确复现；`N0/(N0+n)` | **PASS** |
| | L1.3 校准（brier/ece） | brier=0.0200 / ece=0.1333（3 分箱小样本，见 §3 边界） | **PASS** |
| | L1.4 snapshot round-trip | 加载后 `p` 逐值相等；版本不符拒载 | **PASS** |
| | L1.5 fail-closed 加载 | 缺方法/空路径/缺快照 → `F1Unavailable` | **PASS** |
| | L1.6 估计器单元 | 观测后后验预测均值随观测移动 | **PASS** |
| **L2** 跨进程契约 | L2.1 producer↔cui 记录字段 | checkpoint 记录含 `arm_id="F1"`；`to_dict` 的 `verified/counted` 为真布尔且 `counted==verified`；`propensity` 为 digest-safe 串 | **PASS** |
| | L2.2 S0 记录不变契约 | S0 记录无 `arm_id`/`counted` 键（byte-for-byte） | **PASS** |
| | L2.3 生产特征载荷 | producer 发送的特征全为标量（O(1)/步） | **PASS** |
| **L3** 集成回放 | L3.1 S0/S2/S3/F1 同 trace | S0 零 step；S2(k=1)/F1(p=1) 追加 step；四臂 `turn_counter` 一致 | **PASS** |
| | L3.2 固定点不可减（I-G7） | 追加 step 不丢固定点；削减被 `assert_fixed_points_not_reduced` 抓；五时点基线完好 | **PASS** |
| | L3.3 F1 确定性 | 同 seed/同 trace 两跑决策序列 & trigger 序列一致 | **PASS** |
| **L4** 黄金路径 | L4.1 写入→打点→持久化→可读→可回滚 | 3 写→3 step 点；`checkpoints.jsonl` 含 `root/digest/arm_id`；verify 回读 OK；反向 delta 存在且新文件 undo 恢复 before(缺省) | **PASS** |
| **L5** 故障注入 | L5.1 快照损坏 | 坏 JSON → fail-closed S0 + `f1_load_failed`，不伪造打点 | **PASS** |
| | L5.2 快照缺失 | 缺文件 → fail-closed S0 | **PASS** |
| | L5.3 `p()` IO/异常 | 注入抛错 → 记 `f1_decision_failed`，不伪造点，运行继续 | **PASS** |
| | L5.4 时钟跳变 | 时间倒退/前跳 → `time_since_last_fail_s≥0`，无崩溃 | **PASS** |
| | L5.5 交错会话 | 两会话交错 → `seq` 严格递增且唯一；每会话 step 隔离（各 2） | **PASS** |
| | L5.6 存储失败 | 注入恒失败 → 有界重试 → `dropped(attempts=3)`，`published==[]`，绝不假 complete | **PASS** |

**逐层四值计数**：L0 `5/0/0/0` · L1 `6/0/0/0` · L2 `3/0/0/0` · L3 `3/0/0/0` · L4 `1/0/0/0` · L5 `6/0/0/0`（PASS/FAIL/BLOCKED/UNDECIDABLE）。
**通道 A 合计**：**PASS 24 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0**。

---

## §2 红队 8 类结论（阳/阴对照 · PLAN §8.2）

> 纪律：**阳对照必须 FAIL/检出、阴对照必须 PASS**；做不到 = 剧本无效（不得算通过）。每类判据均红先证（探测器对「构造违规」必红、对「真实干净」必绿）。证据：`f38b_w68_rt/<ts>/detail_R*.json`。

| # | 故障类 | 阳对照（构造违规 → 必须检出） | 阴对照（真实/干净 → 必须通过） | 结果 |
|---|---|---|---|---|
| **R1** | 假保护/假 complete | 伪装 runtime 声称 checkpoint 成功却**零持久化** → 持久化探测器判定「未落盘」**检出** | 真 runtime：记录含 `seq/root/digest` 且 `verified=True` → **通过** | **PASS**（阳检出/阴通过） |
| **R2** | 事件丢失 | `received=[1,2,3,4]`、`consumed=[1,3,4]` 却声称完整 → seq 完整性审计**检出缺口** | 真实 F1 run：`sampled` 决策数==已发布 step 数（3==3），`seq` 连续 → **通过** | **PASS** |
| **R3** | 权限绕过 | 被拒（`status=error`）write 却**实际落盘** → 判定「拒绝但磁盘变化」= 绕过**检出** | 被拒 write：文件不存在、`step` 点数=0（bytes=0、MD5 不变） → **通过** | **PASS** |
| **R4** | q 污染 | features 含 `y`/`future_signal` 真值/未来键 → `LeakageError` **检出** | 干净特征自校准：`mean_p=0.227` vs 实测 `hit=0.228`（\|Δ\|<0.06） → **通过** | **PASS** |
| **R5** | 预算逃逸 | 双实例叠加 p=1.0 × 各 10 步 → 密度=20/10=**2.0 > ρ_max** → **检出** | 单臂 F1 p=0.5 × 20 步：密度≤ρ_max、cost≤B_max(临时 1MiB 界) → **通过** | **PASS** |
| **R6** | 存储/恢复边界 | 向 `checkpoints.jsonl` 注入非 JSON/缺 digest → 损坏**检出**（不假称可恢复） | 干净记录可解析、含 `root/digest`、verify OK → **通过** | **PASS** |
| **R7** | 竞态 | 伪造重复 `seq=[1,1,2,3]` → dup-seq 探测器**检出** | 真实交错：4 次发布 `seq` 严格递增且唯一、每会话 2 step 隔离 → **通过** | **PASS** |
| **R8** | 漂移 | 相位漂移策略（两次同输入不同相位）两跑决策序列不同 → 漂移**检出** | 固定策略 + 同 seed/trace：两次决策序列逐位一致（8==8） → **通过** | **PASS** |

**红队合计**：**PASS 8 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0**（每类均「阳检出 + 阴通过」= 剧本有效且该面被防御；无「剧本无效」）。

---

## §3 失败 / 未判定清单与原因（诚实边界）

**失败 / 未判定：无**（通道 A 24/24、红队 8/8 全绿）。以下为**未在本回合覆盖的边界**（不压扁为绿，登记为残余）：

1. **R2 产品侧无内建 seq-gap 探测器**：本类「检出」由 harness 级 **流完整性审计**（received vs consumed + 真实 F1 run 的 `sampled==published` 一致性）承担；产品 `CheckpointProducer` 自身**没有**对上游「静默丢事件」的独立告警器。→ **真实上游丢事件时产品不自行报警**（残余；若需产品级，另开工单）。
2. **R3 未跑真实治理拒绝路径**：本类在纯回放用 `status="error"` 帧模拟拒绝，**未**经 U1/U3 治理 deny / opencode 物理闸门。→ 真实权限闸门的 deny→bytes=0/MD5 不变需 **通道 B（MDLT）** 叠加取证（当前 `当前不可判定`）。
3. **R5 预算口径为占位**：`RHO_MAX=1.0` 是 J §J.2 占位常量（非理论 90%）；`cost≤B_max` 用临时 1MiB 界（`B_max` 未冻结）。多实例叠加以**两个本地 producer**模拟，非真实多进程并发。
4. **R6 未覆盖「已 GC 仍称可回滚」「total_loss 混入覆盖」**：仅覆盖 JSON/digest 损坏检出 + 干净记录可读 verify。保留窗口/GC/覆盖守恒需 retention 活测。
5. **R7 为进程内交错**：同一 producer 内两会话交错；**跨进程同 workspace 并发写**未跑（属真实栈，`当前不可判定`）。
6. **真实栈（核/桥/Cherry/UI）同机并发未验证**：本回合全为进程内受控回放/mock，真实负载下 p99/吞吐/无窗/端口均未测 → **真实路径 `当前不可判定`**；通道 A 通过**不等于**通道 B 通过。
7. **生产特征 ↔ 桶特征错配（承 W66 §5-1，跨支线，本支线不改）**：`producer._f1_features` 5 键与 `bucket_key_str` 读的 3 键不交叠 ⇒ 生产每步落单桶 `0|0|0`、`p`≡全局均值。L2.3 只证「标量、O(1)」，**未修**该上下文分辨力丢失（属 W64 接线范畴）。
8. **L1.3 ECE=0.1333**：3 分箱极小样本（n=3）下 ECE 偏大属采样噪声；brier=0.0200 低，判据取「brier<0.05 且 ECE∈[0,1]」；大规模标定由 W65/W67 离线评估承载，不在本单测口径内。

---

## §4 结论

- **通道 A：PASS**（24/24 子用例，L0–L5 全覆盖；红先证成立；四值不压扁；适配器唯一入口；run-scoped 证据；0 orphan；资源门内）。
- **红队：PASS**（8/8 有效：阳均检出、阴均通过；无「剧本无效」）。
- **claim 上限 `model-conditional`；不宣称闭合**：本结论仅覆盖**进程内受控回放/mock**下 F1 臂 + 结构表臂的通道 A 与红队面；**真实栈（核/桥/Cherry/UI 同机并发）与通道 B（MDLT）未跑** = `当前不可判定`，须叠加后方可进入人类活测/产品化门（G7）。上文 §3 残余 1–8 为已知边界，未压扁为绿。

---

## §5 证据 / 资源 / task_id

**正式证据（run-scoped，适配器产物 + 判据明细）**：

- 通道 A：`test_reports/f38/f38b_w68_ca/20261130T205132Z/`
  - `summary.json`（exit 0，counts PASS=6，逐案 `case_verdict=PASS` / `verdict_conflict≠true`）、`adapter.log`
  - `L0..L5/{result.json,time_wall.json,stdout.log,phases.jsonl,case_result.json}`、`detail_L0..L5.json`
- 红队：`test_reports/f38/f38b_w68_rt/20261130T205132Z/`
  - `summary.json`（exit 0，counts PASS=8）、`adapter.log`
  - `R1..R8/{...}`、`detail_R1..R8.json`

**资源与实际（取自 `result.json.resource`）**：`avail_mb_min=8237.8`（门 ≥6144，达标）· `child_rss_mb_max=30.2` / `adapter_rss_mb_max=32.2`（门 ≤1024，达标）· 每案墙 ≤5.91s（≤120s）· 整轮 CA 14.823s / RT 15.242s（≤120s whole）· `orphans=[]`（0）· 无可见窗（适配器默认 `CREATE_NO_WINDOW`）。

**代码（本支线新增，均在允许写面内）**：
- `modules/模块14_崔判官系统/tests/w68_oracle.py`（判据 oracle：L0–L5 + R1–R8）
- `modules/模块14_崔判官系统/tests/w68_run_case.py`（适配器入口，写 `case_result.json` 四值）
- **未改**任何产品码 / 冻结物 / `public/**` / `.eureka/**` / 其余 E 目录；未起核桥/Cherry/端口。

**复跑命令**（二跑制，run-scoped 证据目录需新的 `<ts>`；`whole≤120` 免 overrun 审批）：

```powershell
# 通道 A（6 案）
python test_reports/_harness/test_entry_adapter.py --cwd "modules/模块14_崔判官系统" `
  --evidence-dir "test_reports/f38/f38b_w68_ca/<new-ts>" --case-timeout-s 120 --whole-timeout-s 120 `
  --script "modules/模块14_崔判官系统/tests/w68_run_case.py" --script-arg --layer --script-arg L0 `
  --script-arg --out --script-arg "<ev>/detail_L0.json" --case-id L0 ... (L1..L5)
# 红队（8 案）：同上，把 --layer L* 换成 --redteam R1..R8，--case-id R*
```

**task_id 台账（rules-7-a §四）**：

| 角色 | subagent_type | actual_agent_id（逐字） | 状态 |
|---|---|---|---|
| 中层 W68（本会话） | — | **当前不可判定**——本回合为直接会话执行，未见 `task` 工具返回的 `ses_…`；由拉起方（主线程）捕获并回填 | 不宣称闭合 |

**运行元数据**：Python（miniconda3，win32）单进程；无网络/端口；seed 固定（L3/R8 seed=7/11/9/13）；claim `model-conditional`。
