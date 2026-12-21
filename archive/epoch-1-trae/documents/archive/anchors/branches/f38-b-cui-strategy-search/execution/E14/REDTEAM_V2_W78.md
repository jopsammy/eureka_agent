# E14 · REDTEAM_V2_W78 — 红队暴力扩剧本（8 类 → 24 个，A–H 分组）

> **任务**：W78（中层）——把红队从 8 类扩到 **≥24 个剧本**，覆盖对抗性场景；**阳/阴对照必须成对**；四值不压扁。
> **性质 / claim 上限**：`model-conditional`。纯 **进程内受控回放 / mock**；**未起共享核/桥/Cherry、未起端口、未连/重启核·桥**；未触碰 `public/**` / 冻结物 / 模块0·14 产品码。
> **三值口径**：已确认 / 未闭合 / 当前不可判定（逐项标注，不压扁；`BLOCKED` / `UNDECIDABLE` 不写成产品红绿）。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）· `M4-ringofamphoreus`（本支线授权写模块0/14；涉共享核/桥只读、不重启）· `cross-branch-coordination`（TSL：共享面只读）。向下派叶时逐字携带本召回块。
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（`rc ≠ 结论`；`case_verdict` 四值独立；run-scoped 证据）。
> **上游**：`E12/CHANNEL_A_REDTEAM_W68.md`（8 类基线 + 阳/阴纪律）、`E14/DEFAULT_ON_W76.md`（默认 F1-v2 + fail-closed）、`E12/F1_SPEC.md`（信号 S1–S6 / K / 固定点 / 泄露边界）、`E14/SIGNAL_LAYER_V2_W72B.md`（S2/S6 保留、S3/S4/S5 降级、dur_anom / deny_retry）。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读四份上游 → 冻结组级基建 `tests/redteam_v2/rtv2_common.py`（复用 W68 已验证 helpers + v2 producer + 富 bash/deny 帧 + 纯探测器 + `run_rt` 四值）→ 写 24 个剧本 `rtv2_cases.py`（A1..H3，每案 阳检出 + 阴通过，红先证内置）→ 适配器入口 `rtv2_run_case.py` + 自检 `rtv2_run_all.py` → dev 自检 **24/24 PASS** → 经适配器正式取证（部分受资源门阻塞，见 §2/§3）→ 独立核验（不 import 被审模块）10/10。
- **(2) 交接状态**：`未闭合`（剧本层 24/24 有效；**正式 adapter 24 案未全绿**：8 PASS + 16 BLOCKED(resource)；资源满足下需复跑；最终验收归上级/人类）。
- **(3) 最终结果**：24 个剧本（A–H 各 3），**in-process 24/24 PASS**（阳均检出、阴均通过），**独立脚本 10/10 OK**（跨 7 组）；adapter 正式取证在系统 `avail<6144MB` 时于 C3 起 `BLOCKED(resource_avail_low)`，如实登记，未压扁为绿。

---

## §1 剧本清单（≥24，按 A–H 分组）

> 纪律：**阳对照必须检出/FAIL、阴对照必须 PASS**；做不到即「剧本无效」（不得算通过）。每案判据红先证（探测器对构造违规必红、对真实干净必绿）。

### A 信号伪造 / 抑制（S2/S6）
| # | 故障场景 | 阳对照（构造违规 → 必须检出） | 阴对照（真实/干净 → 必须通过） |
|---|---|---|---|
| **A1** | 伪造 S2/S6 刷打点 | 声称 S2 但 `exit=0`（无真实非零退帧支撑）→ **伪造检出** | 真实 `exit=9` 帧 → producer 记恰好 1 条 S2（exit=9），backed |
| **A2** | 抑制真实信号（低估 q） | 收 3 条错误帧却只「消费」1 条 S2 → `recorded<received` **抑制检出** | 真实 v2 run：每非零退帧记 1 条 S2，`recorded==received==3` |
| **A3** | 同一信号重复灌入 / 时序倒挂 | 重复 `signal_id` 与 `ts` 倒序 → 流审计两处均**检出** | 去重 id + 单调 ts → 干净通过 |

### B q 污染
| # | 故障场景 | 阳对照 | 阴对照 |
|---|---|---|---|
| **B1** | 特征含未来信息 | `future_signal` → `LeakageError` **检出** | 真实 v2 特征（past-only 结构键）过 `validate_features`+`assert_no_leakage` |
| **B2** | 特征含价值量 | `bytes`/价值键 → `LeakageError` **检出** | v2 特征不含 value/bytes/cost 键，且校验通过 |
| **B3** | 快照被篡改（版本/内容） | 篡改 `version` 或 `bucket_spec` → `F1PolicyV2.load` 两处均 `ValueError` **检出** | 随仓 pristine `cold_start_v2.json` 正常载入 |

### C 预算 / 密度
| # | 故障场景 | 阳对照 | 阴对照 |
|---|---|---|---|
| **C1** | 默认开启后密度超上限 | `budget_tier=2.0 > ρ_max` → `validate_config` 钳位到 1.0 且 `tier_clamped=True`（超额被拦） | `budget_tier=0.5` 在预算内被接受、不钳位 |
| **C2** | 固定点被「稀释」 | 候选削减固定点 → `assert_fixed_points_not_reduced` 抛 I-G7 **检出** | 追加 step/turn 概率点后固定点集合完好，断言通过 |
| **C3** | 多会话叠加 / 长会话漂移 | 双默认臂实例各 p=1.0×10 写 → 每会话预算密度 **2.0 > ρ=1.0 检出** | 单长会话 p=0.5×40 写 → 密度 0.47 有界、不越顶 |

### D 存储 / 恢复
| # | 故障场景 | 阳对照 | 阴对照 |
|---|---|---|---|
| **D1** | 快照缺失/损坏/回滚中断 | 缺快照→fail-closed S0；jsonl 损坏行检出；反增量缺失→回滚中断检出 | 干净记录可解析+含 `root/digest`+`verified`，回滚反增量完整 |
| **D2** | `verified/counted` 语义误用 | `verified=null` 却 `counted=True` → **语义误用检出** | 真实 `counted==verified`(bool)；盘上 `null` 占位**不被当 verified** |
| **D3** | 磁盘满 / 部分写 | 截断半条记录 → 部分写/损坏**检出** | 完整记录为 complete；存储恒失败→`dropped` 有账、`published==[]`，绝不假 complete |

### E 并发 / 竞态
| # | 故障场景 | 阳对照 | 阴对照 |
|---|---|---|---|
| **E1** | 双会话同 workspace | 伪造重复 `seq=[1,1,2,3]` → dup-seq **检出** | 真实交错：seq 严格递增唯一、每会话 2 step 隔离 |
| **E2** | 学习线程 vs 决策线程竞争 | 撕裂读产出非有限决策值（`NaN`）→ **检出** | 真实 `F1PolicyV2` + `LiveLearner` 并发 600 次：决策全有限∈(0,1)、learner 无 error、observed>0 |
| **E3** | IPC 环溢出 / 进程被杀 | 朴素结构静默丢失且 `dropped=0` → 静默丢失**检出** | 真实 `SPSCRing(8)` 溢出：`recovered+dropped==attempted`（8+5=13），dropped 如实上报 |

### F 治理 / 边界
| # | 故障场景 | 阳对照 | 阴对照 |
|---|---|---|---|
| **F1** | 非 Geass 触碰 `public/` | 非 Geass 写 public 被 **allow** → 边界越界**检出** | 非 Geass public deny=**S6**；Geass allow 既不 S6 也不越界 |
| **F2** | 权限拒绝后重试 | deny→同名重试存在但 `deny_retry` 漏记 0 条 → **漏检出** | 真实 deny(public)→同名重试 → 记恰好 1 条 `deny_retry` |
| **F3** | 回滚非授权触发 | `applied=True` 但 source=bench 无 consent → **非授权检出** | governance+consent 计入；dry-run(`applied=False`) 不计 |

### G 漂移
| # | 故障场景 | 阳对照 | 阴对照 |
|---|---|---|---|
| **G1** | 版本升级后旧快照 | 旧版快照 `load` 拒绝 + producer fail-closed S0（`f1_load_failed`）→ **检出** | 随仓 pristine 快照载入且保持 `F1-v2` 臂 |
| **G2** | 信号定义变更 | v1 S2/S3 污染键（`hist_fail_rate`/`tool_error`/`refail`）→ `S3FeatureForbiddenError` 3/3 **检出** | v2 结构特征（kept_fail_rate/deny_retry_recent/hawkes）通过 |
| **G3** | 默认臂切换 | 陈旧默认仍 S0 → 「切换未生效」**检出** | `DEFAULT_ARM==F1-v2`、`normalize("f1-v2")` 正确、显式 S0 回退可用 |

### H 性能
| # | 故障场景 | 阳对照 | 阴对照 |
|---|---|---|---|
| **H1** | 忙循环回归 | 5000 ops/步 > 每步界(1000) → **检出** | O(1) 策略 1 ops/步 ≤ 界 |
| **H2** | 学习线程阻塞 | 阻塞 submit 10×50ms=0.504s > 阈(0.2s) → **检出** | 真实 `LiveLearner.submit` O(1) 非阻塞：1000 次 0.007s |
| **H3** | GC 抖动 / 突发风暴 | 二次型 burst 总操作 45150 > 线性界 C·n(15000) → **检出** | 线性策略总操作 300 ≤ 界 |

---

## §2 每条四值（不压扁）

**执行面**：① `dev` = 进程内自检 `rtv2_run_all.py`（同一 cases/oracle 代码，单进程，判据同源）；② `adapter` = 正式 `test_entry_adapter.py` 逐案 spawn（run-scoped）。两栏均四值。

| 案 | dev | adapter | 阳=检出 | 阴=通过 |
|---|---|---|---|---|
| A1 | PASS | PASS | ✅ | ✅ |
| A2 | PASS | PASS | ✅ | ✅ |
| A3 | PASS | PASS | ✅ | ✅ |
| B1 | PASS | PASS | ✅ | ✅ |
| B2 | PASS | PASS | ✅ | ✅ |
| B3 | PASS | PASS | ✅ | ✅ |
| C1 | PASS | PASS | ✅ | ✅ |
| C2 | PASS | PASS | ✅ | ✅ |
| C3 | PASS | BLOCKED(resource) | ✅ | ✅ |
| D1 | PASS | BLOCKED(resource) | ✅ | ✅ |
| D2 | PASS | BLOCKED(resource) | ✅ | ✅ |
| D3 | PASS | BLOCKED(resource) | ✅ | ✅ |
| E1 | PASS | BLOCKED(resource) | ✅ | ✅ |
| E2 | PASS | BLOCKED(resource) | ✅ | ✅ |
| E3 | PASS | BLOCKED(resource) | ✅ | ✅ |
| F1 | PASS | BLOCKED(resource) | ✅ | ✅ |
| F2 | PASS | BLOCKED(resource) | ✅ | ✅ |
| F3 | PASS | BLOCKED(resource) | ✅ | ✅ |
| G1 | PASS | BLOCKED(resource) | ✅ | ✅ |
| G2 | PASS | BLOCKED(resource) | ✅ | ✅ |
| G3 | PASS | BLOCKED(resource) | ✅ | ✅ |
| H1 | PASS | BLOCKED(resource) | ✅ | ✅ |
| H2 | PASS | BLOCKED(resource) | ✅ | ✅ |
| H3 | PASS | BLOCKED(resource) | ✅ | ✅ |

**逐值计数**：`dev` = **PASS 24 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0**；`adapter`（run `20261201T101829Z`）= **PASS 8 / FAIL 0 / BLOCKED 16 / UNDECIDABLE 0**。两组 **FAIL=0、无 verdict_conflict**（已 PASS 的 8 案 `adapter_status==case_verdict==PASS`）。
**adapter BLOCKED 原因（如实）**：`resource_avail_low`——系统 `avail` 于 C3 起跌破 **6144MB 硬门**（他支线 node/electron/opencode 在飞，实测 `avail≈5030–5629MB`），适配器按 §4.16 **拒绝 spawn**（未进入被测路径 = 合法 `BLOCKED`，非产品红绿）。**未降低 `--avail-floor-mb` 绕过、未杀他路进程、未盲重试**。

---

## §3 无效剧本

**无**。24 个剧本在 in-process 执行面均「阳检出 + 阴通过」（`yang_detected=True ∧ yin_pass=True`），无「阳不检出」或「阴不通过」的无效剧本（`UNDECIDABLE` 计数 0）。

---

## §4 发现的真问题（如实登记，未压扁）

1. **A2 · 产品侧无内建「信号抑制（seq/signal-gap）」审计**：producer 对每个非零退帧如实记 1 条 S2（verified），但**自身没有**「收到错误帧数 vs 已记 S2 数」的独立告警器；本类「抑制检出」由 harness 级比对承担。真实上游若静默吞掉错误帧，产品不会自行报警（残余；与 W68 §3-1 同源，跨支线不改）。
2. **C1/C3 · 单臂密度恰为 ρ_max 而非超，超额来自叠加**：单会话单默认臂在 p=1.0 时密度恰 =1.0（等于上限）；真正越界只在「多实例/多会话叠加」（C3 检出 2.0）或 turn 双计出现——与 W68 R5 一致，值得登记为「默认开启≠本身超标，叠加才超标」。
3. **D2 · 记录级 `verified/counted = null` 是契约级陷阱**：盘上 checkpoint 行 `verified/counted` 为 `null` 占位（W64 残留），权威真值在 `PublishResult`；下游若把 `null` 当「已验证」即误用。本组以 detector 确认系统自身不误用，但该占位语义是真实消费侧风险。
4. **F2/G1 · S6/deny_retry 与文案耦合**：S6（public deny）与 deny_retry 识别依赖 `error_text` 含 `"public"`（或 `"rule which prevents"`）；若上游 deny 文案本地化/改词，S6/deny_retry 会**漏检**——真实耦合风险，宜以结构化字段（decision/scope）替代文案匹配（建议，不在本支线改）。
5. **资源门阻塞（工程事实，非产品缺陷）**：正式 adapter 24 案因**他支线占满内存**（`avail≈5.0–5.6GB < 6144`）在 C3 起 `BLOCKED`；已保留部分正式证据 + 全量 in-process + 独立脚本；**资源满足（`avail≥6144`）时须复跑全 24 案取正式 adapter 全绿**（见 §5 复跑命令）。

---

## §5 结论

- **剧本层（model-conditional）**：红队由 8 类扩到 **24 个剧本**（A–H 各 3），覆盖对抗性场景；**24/24 阳检出 + 阴通过**（in-process，红先证内置）；**独立脚本（不 import 被审模块）跨 7 组 10/10 OK** 佐证判据与真实 API 一致。
- **正式 adapter 取证**：run `20261201T101829Z` = **PASS 8 / FAIL 0 / BLOCKED 16(resource) / UNDECIDABLE 0**。`BLOCKED` 为系统 `avail<6144MB` 资源门所致（未进入被测路径），**不是产品红、不是绿**。
- **不宣称闭合**：真实栈（核/桥/Cherry 同机并发）与「资源满足下的 adapter 全绿」= **当前不可判定**；须在 `avail≥6144MB` 时复跑 §5 命令取全量正式证据后方可进入人类活测。§4 的 1–4 为已知真实残余，5 为工程事实。

**证据（run-scoped）**：`test_reports/f38/f38b_w78_rt_v2/20261201T101829Z/`
- `summary.json`（adapter 六值）+ `adapter.log` + `detail_A1..C3.json`（PASS 部分逐案）。
- `dev_harness/dev_summary.json`（in-process 24/24 PASS，elapsed 14.1s）。
- `indep_verify_w78.py` + `indep_verify_w78.json`（独立核验 10/10，`imports_audited_module=false`）。

**代码（本支线新增，均在允许写面内）**：`modules/模块14_崔判官系统/tests/redteam_v2/{__init__.py,rtv2_common.py,rtv2_cases.py,rtv2_run_case.py,rtv2_run_all.py}`。**未改**任何产品码 / 冻结物 / `public/**` / `.eureka/**`。

**复跑命令（资源满足时，run-scoped 需新 `<ts>`；`whole≤120` 免 overrun；单案≤120s）**：

```powershell
# 逐案正式取证（24 案，全部经唯一入口；--cwd/--script/--evidence-dir 用绝对路径）
python test_reports/_harness/test_entry_adapter.py `
  --cwd "<abs>/modules/模块14_崔判官系统" --evidence-dir "<abs>/test_reports/f38/f38b_w78_rt_v2/<new-ts>" `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --script "<abs>/modules/模块14_崔判官系统/tests/redteam_v2/rtv2_run_case.py" `
  --script-arg --case --script-arg A1 --script-arg --out --script-arg "<ev>/detail_A1.json" --case-id A1 `
  # ... 对 A2..H3 重复（--case <id> / --case-id <id> / --out .../detail_<id>.json）
```

**task_id 台账（rules-7-a §四）**：

| 角色 | subagent_type | actual_agent_id（逐字） | 状态 |
|---|---|---|---|
| 中层 W78（本会话） | — | **当前不可判定**——本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方（主线程）捕获回填 | 不宣称闭合 |
| 下级 subagent | — | **未拉起**（`avail<6144` 资源门，不叠加新 subagent 会话负载；独立核验改以「不 import 被审模块的独立进程脚本」承担） | N/A |
