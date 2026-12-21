# V-GB-2 卷宗 · A1 残余逐条裁决包（S-A3）

> **角色**：S-A3（A1 残余 → V-GB-2 卷宗叶）。**只做静态证据整理与裁决包，不跑 live、不改产品码、不替人类裁决。**
> **日期**：2026-11-07｜**状态**：**未闭合 / 待人类 V-GB-2 逐条裁决**；本卷宗不宣称 A1 / GB1 / C-GB-1 闭合，不启动 GB2。
> **写面（已守）**：`test_reports/f24gb/channelA/static/final/**` + `ledger/s_a3_brief.md`；**未写** `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md`；**未改** `numbers_a1_final.json` 与任何旧证据；**未跑 live/注入/dev**。
> **静态复算**：经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py` 运行 `final/vgb2_static_audit.py` → **33/33 checks PASS**，wall 0.564s（case 墙 60s / whole 120s / stall 30s），avail 16780.2MB。证据 `final/vgb2_evidence/**` + `final/vgb2_static_audit_result.json`。
> **四锚已读**：`f24-golden-baseline/{spec,topology,tasks,checklist}.md`（2026-11-07，逐份读原文）；另读 `ledger/a1_final_brief.md`、`final/{numbers_a1_final.json,known_diffs_final.md,reuse_gate.json,gate_selftest.json,env_fingerprint_final.json,contract_hashes.json}`、`ledger/resource_opt_brief.md`、`resource_opt/results.json`、`s5-finalization/topology.md §16`（落地版）。

---

## 〇、结论速览（首屏）

| 项 | 结论 |
|---|---|
| **V-GB-2 可裁决条目数** | **6 条**：主条目 3 条（VGB2-01/02/03）+ 附属登记 3 条（VGB2-04/05/06）；另 6 项已消解（不计残余）。 |
| **阻塞 GB2 live 执行？** | **否**（3 条主残余均属静态面；GB2 = A2/B2/RT2 live 执行，不被这些静态残余阻塞）。 |
| **阻塞「A1 静态全绿 / C-GB-1」？** | **是**：VGB2-01（intentional-red 2）与 VGB2-02（cold build BLOCKED）使静态「全绿」不成立；须 V-GB-2 人类裁决（接受/修复/暂缓）后方可宣称 A1 静态面处置完成。 |
| **推荐总口径（供人类参考，非裁决）** | VGB2-01：**接受 known-red 带入 + 启动 s0601 修复**；VGB2-02：**暖增量 cache 为主路径 + 冷构建 BLOCKED 残余接受（不申 2G）**；VGB2-03：**接受 135 全覆盖口径**；VGB2-04/05/06：**接受并登记失效条件**。 |
| **A1 数字链（复算确认）** | 34 片/腿 = **32 PASS / 2 FAIL / 0 BLOCKED / 0 UNDECIDABLE / 0 STALL / 0 TIMEOUT**；2 FAIL 同根 = Fva2B3 的 2 个 intentional 用例；复用门 **26/26 REUSE**。 |

---

## 一、VGB2-01 · intentional-red 2（Fva2B3 `FV-2a` / `FV-2b`；s0601 缺 `unknown→running` 边）

### 1.1 证据（原文/机读）

| 证据 | 内容 |
|---|---|
| 测试文件 | `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts`（58 行；显式「预期 AssertionError（红）」） |
| `FV-2a`（契约层） | `isLegalTransition('unknown','running')` 期望 `true`；现状转移表 `subagentState.ts:92` 的 `from:['unknown']` 只容 `{succeeded,failed,cancelled}` → 无 running 边 → **断言失败（红）**。 |
| `FV-2b`（运行层） | `ingestMadokaStatus(sid,'running')` 自 `unknown` 期望转移到 `running`；现状 `driveTo`（`subagentState.ts:468-473`）把 `unknown` 判终态且 `to∉` 重结算集 → **静默 return（no-op）** → 读数仍 `unknown`、`isRunning=false` → **断言失败（红）**。 |
| 失败计数 | `R9-4files` 重跑：`Test Files 3 passed | 1 failed (4)`、`Tests 30 passed | 2 failed (32)`；2 failed = `FV-2a`/`FV-2b`。 |
| 同根双现 | `numbers_a1_final.json` 中 `R0/Fva-6tests` shard = FAIL、`L1-g` 的 1 个 known-red 文件 = 同一文件（同一根因）。 |
| 分类依据 | `ledger/r9_classification.md`：`FV-2a`/`FV-2b` = **intentional-red**（非 stale、非产品新红）；4 条 stale-red 已在 B 类最小修后转 PASS。 |
| 契约现状 | `public/schema/subagent/subagent_state.schema.json` 仍无 `unknown→running`（r9 记录为 1.2.0）；s0601 草案 `20261018_模块4_FV2_unknown_running_s0601草案.md` 状态 = 分析中/待批准。 |
| 复算 | `final/vgb2_static_audit_result.json`：`fail_shards.ids=['L1-g','R0/Fva-6tests']`、`fail_shards.intentional_attribution=2 shards`、`L1g.red_file_is_Fva2B3=true`。 |

### 1.2 影响

- **层**：渲染层子代理状态投影（委派区「运行态」呈现）；**不涉核执行正确性**（测试文件头注明）。
- **触发条件**：restored 块以 `unknown` 出生，随后权威 `running` 证据到达（reconcile / 卫生反查 / D-4 hook 同一 `ingestMadokaStatus` 入口）。
- **后果**：该记录在委派区恒按非运行态投影（`isRunning=false`），直到其它合法转移发生；即「实际在跑但界面未显示在跑」的受限场景。
- **范围**：单一边（unknown→running 恢复路径）；不扩散到其它状态转移（对照锚 `unknown→succeeded` 在场且正常）。

### 1.3 修复路径（s0601）

1. **契约**（`public/**`，须 s0601 + Geass + 人类批准）：`subagent_state.schema.json` 转移表 `unknown` 增加 `running`（**MINOR add-only**，不改既有边语义）。
2. **镜像代码**：`subagentState.ts` 的 `isLegalTransition` 转移表 + `driveTo` / `ingestMadokaStatus` 放行 `unknown→running`（去静默 no-op）。
3. **测试**：`Fva2B3` 去「预期红」标注 → 转绿复跑（红先证保留）。
4. **同步顺序**：契约 → 渲染层实现 → 测试 → 核配置（如有）→ 复跑；回退锚点 = 改前快照（`public/schema` + 测试原样）。
5. **草案在案**：`f24-dual-channel-suite/ledger/p2_fv2_contract_patch_draft.md` + `p2_fv2_patch_fragment.json`。

### 1.4 若不修的接受风险

- **产品面**：restored 块恢复运行态时，委派区可能短暂/持续显示非运行态（UX/观测偏差）；不影响治理闸门、核执行、账本正确性。
- **基线面**：A1 静态「全绿」不成立；C-GB-1 不能以「零红」口径闭合，只能以「人类逐条接受残余」口径进入后续。
- **可控性**：风险有明确边界（单一状态边）；`unknown→succeeded` 对照边正常，证明非「unknown 永不可转移」。
- **失效条件**：s0601 补边 + 镜像/测试同步后，本条残余即消失，须重新归类（不得以历史红/历史绿替代）。

### 1.5 Owner / 阻塞判定

- **Owner**：模块4 / 模块0（契约 s0601）；渲染层 `subagentState.ts` 归模块8/渲染层协同（草案 affected modules = 模块4/模块0/模块8）。
- **阻塞 GB2 live？** **否**。GB2 = live 执行；本条是静态契约/投影残余。
- **阻塞 A1 静态全绿 / C-GB-1？** **是**（除非人类以 V-GB-2 接受 known-red）。
- **阻塞 V-GB-3 人类活测入口？** 须经 V-GB-2 明确接受，否则作为未闭合产品偏差带入人类活测。

---

## 二、VGB2-02 · typecheck web 冷构建 BLOCKED（1536 资源近物理边界）

### 2.1 数据（复算确认）

| 口径 | 命令/变体 | 状态 | peak child / total (MB) | 备注 |
|---|---|---|---|---|
| **暖增量**（仓库常态，`.tsbuildinfo` 存在） | 标准 `typecheck:web`（node tsgo.js） | **PASS** exit0 | 1241.7 / **1269.2** | `resource_opt A0` |
| 暖增量 + `--singleThreaded` | 标准 + single | **PASS** | 1028.9 / **1056.5** | `A0s` |
| 暖增量稳定复跑 | A0s 复跑 | **PASS** | 1059.2 / **1086.7** | `A6` |
| 暖增量（原生 exe + single） | 直调 exe | **PASS** | 1121.6 / **1149.1** | `A1` |
| **本轮 A1 final 暖跑**（R8 确认） | `L0-e-web`（warm） | **PASS** | 1068.8 / **1096.3** | `rss_limit=1536`，ref `USER-20261107-RSS-1536` |
| **冷构建**（fresh tsbuildinfo）基线 | 原生 exe + single | **BLOCKED** | 1587.7 / **1615.3** | `A2` |
| 冷 + `GOGC=20 GOMEMLIMIT=1024MiB` | — | **BLOCKED** | 1520.8 / **1548.3** | `A3` |
| 冷 + `GOGC=10 GOMEMLIMIT=900MiB GOMAXPROCS=1` | — | **BLOCKED** | 1536.1 / **1563.6** | `A4` |
| **冷 + `--incremental false` + GC 全旋钮** | — | **BLOCKED** | **1510.5 / 1537.9** | `A5`；活集下限，**总超 1536 约 1.9MB**（有效子进程预算 ≈1508.4，差 ~2.1MB） |

> **关键判读**：冷构建最好成绩 1537.9MB > 1536；`tsgo` 为原生 Go 二进制，`NODE_OPTIONS` 无效；有效旋钮为 `--singleThreaded` / `GOGC` / `GOMEMLIMIT` / `GOMAXPROCS` / 增量 cache。GC 只能回收垃圾，**不能压缩必须常驻的类型/符号表**——不是「再跑一次」可解决。暖增量 1056–1269MB 稳定通过。

### 2.2 2G 现状

- **未获批、未使用**：`resource_opt_brief.md` 明确「本叶不代签 2G」；GN-004 D 资源审查（`wave2_ledger.md`，`task_id=ses_e4caaab1cffeZ4JpSmuUGPCLAT`）= **警示放行；当前不同意永久 2G**；建议 **暖增量 / 分段 / 一次性诊断**；永久 2G 需 **人类 + GN-004 + 四锚更新**。
- 现行上限 **1536MB**（仅 cherry renderer-browser / web typecheck 重载例外，且须人类审批 `--rss-limit-mb 1536 --approval-ref`）；`BLOCKED(resource)` 是诚实登记，**不得改写为 PASS**。

### 2.3 可选方案与代价

| 方案 | 内容 | 代价 / 风险 | 建议 |
|---|---|---|---|
| **A. 暖 cache 为主路径**（推荐） | 保留仓库既有 `.tsbuildinfo`；`typecheck:web` 采用 `--singleThreaded`；不 clean 后测量 | 需明确「暖 cache」口径；若 `.tsbuildinfo` 被清理或源码大改触发全量重检 → 回落冷构建 BLOCKED | **推荐（A+D 组合）** |
| **B. 分段 typecheck** | 将 `tsconfig.web.json` 拆子工程 / 分段增量检查 | 需改构建配置（不在 S-A3 写面；须 owner）；覆盖语义需重新论证；重新取证 | 仅当「冷构建」为硬要求时的工程跟进 |
| **C. 一次性诊断（2G 专项）** | 单次获批 2G 跑冷构建，确认下限与是否可过 | 需人类显式授权该轮 + `--rss-limit-mb` 2G 例外 + 复跑；只产出诊断结论，不改稳态政策 | 仅当需证明冷构建可行性时 |
| **D. 接受残余**（推荐组合） | 冷构建 BLOCKED 作为已知资源残余登记；暖 PASS 作为操作口径 | CI 冷构建在 1536 下仍不可验证；须在残余表登记 owner/失效条件 | **推荐（与 A 并列）** |

> **推荐（非裁决）**：**A + D** —— 以暖增量 cache 作为操作口径，冷构建 `BLOCKED` 作为诚实残余接受；**不申 2G**。若人类将「冷构建」定为硬门槛，则走 C（一次性诊断）或 B（分段工程），并承担相应授权/改造/复跑代价。

### 2.4 Owner / 阻塞判定

- **Owner**：f39 / 资源审批（冷构建口径与 2G）；资源优化叶已完成旋钮取证。
- **阻塞 GB2 live？** **否**（typecheck 为静态）。
- **阻塞 A1 静态全绿？** **是**（冷构建口径未定；暖 PASS 不等于冷 PASS）。
- **失效条件**：获批 2G 例外，或 f39 明确接受暖增量 cache 口径；或构建配置分段后冷构建稳定 <1536。

---

## 三、VGB2-03 / 04 · L1-g 135 覆盖口径 + 复用门 26/26 与时间戳门

### 3.1 L1-g：135 文件全覆盖（非全量重跑）

| 口径 | 计数 | 证据 |
|---|---|---|
| 文件总数 | **135** | `numbers_a1_final.json.extra_legs[L1-g:detail]` |
| 门复用 PASS | **129** | `reuse_gate.json`（env + 契约 hash + 时间戳 + 写面不交叠） |
| 本轮重跑 PASS（R4/R5） | **2** | `final/evidence/L1-g`；heap256 + `--maxWorkers=1 --minWorkers=1 --no-file-parallelism` |
| 经 R9 重跑：stale 转绿 | **3** | `final/evidence/R9/R9-4files` |
| 经 R9 重跑：intentional 红文件 | **1**（2 用例） | 同 VGB2-01 |
| 结果 | **134 PASS / 1 FAIL / 0 BLOCKED** = 135 全覆盖 | 129+2+3+1=135（复算 PASS） |
| 峰值 | R4 1428.4 / R5 1434.8（total，heap256，limit 1536） | 余量 ≥67.5MB |

- **残余性质**：**未全量重跑 135**（采用「门复用 + 局部重跑」）；但 135 文件**逐条有归属**，无静默缺口。这是**证据口径残余**，不是「有文件漏测」。
- **失效条件**：renderer 规模增长触发 V8 OOM（回退 320–384 并复跑）；或门复用条件破坏（见 3.2）。

### 3.2 复用门 26/26 与时间戳门

| 门维度 | 结果 | 证据 |
|---|---|---|
| env fingerprint | **PASS**（与 f24 baseline 一致：os/python/pytest/node/vitest×4） | `reuse_gate.json.env_fingerprint.baseline_match=true` |
| 契约 hash | **PASS**：`public/schema/**` 44 files，combined digest `0F18FF24…35EB`，max mtime `2026-11-06 21:17`（早于全部复用证据时间戳） | `contract_hashes.json` + `reuse_gate.json.contract_hash` |
| 时间戳新鲜度 | **PASS**：证据年龄 2.05–2.59h < **6h** 上限 | `reuse_gate.json.shards[*].evidence_age_hours` |
| 修复写面不交叠 | **PASS**（fix write-set exclusion 列表 9 项；26/26 无命中） | `reuse_gate.json.fix_write_set_excluded` |
| 门判红先证 | **all_ok=true**：4 RED 命中 + 3 GREEN 不命中 | `gate_selftest.json` |
| 决策 | **26/26 = REUSE**（与 `numbers` 的 26 个 `execution=reuse` shard 集合完全一致） | 复算 `reuse_gate.set_equals_numbers_reuse=true` |

- **时间戳门失效条件（重要）**：门生成于 `2026-11-07T08:16:49+08:00`，`freshness_limit_hours=6.0` → **约 2026-11-07T14:16:49+08:00 后复用证据过期**。下一波次 / V-GB-1 冻结前若超过该窗口，**必须重跑门判**（低代价）或重跑证据；**不得以过期门判直接复用**。
- **其余失效条件**：`public/schema/**` 任一变更（digest 变化）、env 变化（OS/node/python/vitest 升级）、fix 写面扩展到已复用 shard → 门判失效，须 rerun/BLOCKED。

### 3.3 未重跑项清单（显式，不静默）

- **26 个复用 shard**（不重跑，仅门判复用）：`L0-b`、`L0-d-pyguards`、`L0-c-m9-depDag`、`L0-c-m10-depDag`、`L0-d-m9-asserts`、`L0-d-cherry-mock`、`L1-a-2..8`、`L1-b-1`、`L1-c-1`、`L1-d-1`、`L1-f-1..3`、`L2-a-1..4`、`L2-b-1`、`L2-c-2`、`L2-d-1`。
- **L1-g 129 文件**（门复用，未本轮重跑）。
- **typecheck web 冷构建**（本轮未重跑；沿用 `resource_opt` A2–A5，时间戳稳定）。
- **A2 live（L3–L5）/ SI / 红队 RT2**：**非本叶范围、非 A1 残余**——属 GB-A2 / GB-B2 / GB-RT2 live 面，**不在本卷宗裁决**（避免与 V-GB-2 的 A1 静态面混淆）。

---

## 四、附属登记（测试装置 / 卫生残余，非产品红）

> 以下为**测试缺陷类（D-T2/D-T3/D-T4）**，按 `AGENTS §4.13 v46` 纪律登记，**不得转写成产品红/绿**；不阻塞 GB2。

| 条目 | 类型 | 现状 | Owner | 失效条件 |
|---|---|---|---|---|
| **VGB2-05** `L1-a-3/5/6/7/8` adapter exit ≠ pytest 计数 | **D-T2**（f13 缓冲/merge-exit） | 证据计数满绿（101 / 16 / 162 / 572+16Skipped / 215），按 counts-bearing PASS 复用并标注；`L1-a-3` adapter 曾报 STALL（no-heartbeat，实为缓冲输出） | 测试装置 owner（f13 runner） | f13 runner 重写为 native exit + progress heartbeat 后重取证 |
| **VGB2-06** `L0-d-pyguards` `WinError 145` | **D-T4** flake（Windows tempdir 清理竞态） | 初始 42c/41P+1F；单文件重跑 PASS | f39/f34 test | tempdir 清理加固/隔离后消失 |
| **VGB2-07** f24 `L0/L0-a.txt`、`L0-b.txt` 被上游 runner 误写 | **D-T3**（写面未隔离） | 本轮未回写 f24；已登记污染，不作未污染基线 | f39 runner | runner 增 `--outdir` + 写面前置校验后重建 |

---

## 五、已消解项（不计 V-GB-2 残余，登记失效条件）

> Wave 1 的 4 FAIL（R7/R8/L0-a/L2-c-1）+ L1-a-1 + L1-e-1 的 6 例，经 A 类预授权修复 + F40 重跑 **已转 PASS**；原 14 BLOCKED 已全部降为非 BLOCKED（R4/R5 用 heap256 转 PASS）。**它们不是残余**，但保留失效条件：

| 项 | 现状态 | PASS 依据 | 失效条件 |
|---|---|---|---|
| R7 `L0-e-node` | **PASS** | tsgo node exit 0，peak 766.8MB | `EurekaAgentService.R9BusContract.test.ts` 重写或类型漂移 |
| R8 / typecheck web（暖） | **PASS** | tsgo web exit 0（暖），peak 1068.8MB | tsbuildinfo 清理（转冷）/ 源码变更需全量重检 |
| L0-a / L2-c-1 | **PASS** | `tests/contract` 114 passed | `schemaVersion` 再推进 / fixture 再漂移 |
| L1-a-1 | **PASS** | 282 passed + 14 subtests | 路由表再次 add-only |
| L1-e-1 | **PASS** | 43 passed | f27 affected 口径回退 / fixture 再漂移 |

---

## 六、V-GB-2 逐条裁决表（只给选项与推荐，不替人类裁决）

> **裁决选项定义**：**接受** = 作为已知残余带入 V-GB-3 / 人类活测，登记 owner + 失效条件；**修复** = 进入修复路径（s0601 / 资源审批 / 构建改造），修复后重跑留证；**暂缓** = 本轮不处置，挂起并在下一波次重评（须写重评触发）。
> **总规则**：V-GB-2 **逐条裁决，不接受整组打包**；每条须有前置门证据 + 消除尝试/失败证据 + owner + 失效条件。

| # | 条目 | 现六值 | 选项 | 推荐（非裁决） | 影响面 | 回退点 |
|---|---|---|---|---|---|---|
| **VGB2-01** | intentional-red 2（Fva2B3 `FV-2a`/`FV-2b`；s0601 缺 `unknown→running`） | **FAIL（known/intentional）** | 接受 / 修复 / 暂缓 | **接受 known-red 带入 + 启动 s0601 修复**（修复优先级由人类定） | 渲染层委派区运行态投影；不涉核执行；A1 静态「全绿」不成立 | 回退 f24 条件闭合基线；测试原样保留（不得改绿销毁证据） |
| **VGB2-02** | typecheck web **冷构建** BLOCKED（warm PASS） | **BLOCKED（冷）/ PASS（暖）** | 接受 / 修复 / 暂缓 | **暖 cache 为主路径 + 冷构建残余接受（不申 2G）**；若冷构建为硬门槛 → 2G 专项或分段 | 静态 L0-e；CI 冷验证未覆盖；2G 未获批 | 暖增量 cache（`A0s` 1056.5MB）；回退 f39 typecheck 口径 |
| **VGB2-03** | L1-g 135 未全量重跑（129 复用 + 2 重跑 + 4 R9 = 135） | **FAIL（1 文件）/ 全覆盖** | 接受 / 修复 / 暂缓 | **接受 135 全覆盖口径**；资源充足时可一次性全量重跑作诊断 | L1 渲染层证据口径；无静默缺口 | 回退 129 复用证据 + R4/R5 重跑证据 |
| **VGB2-04** | 复用门 26/26 + 时间戳门（≤6h，约 14:16 过期） | **PASS（生成时）** | 接受 / 修复 / 暂缓 | **接受门判；下一波/V-GB-1 前重跑门判**（低代价） | 26 shard 复用有效性；过期即须 rerun/BLOCKED | 重跑 `reuse_gate` 门判；回退逐 shard 重跑 |
| **VGB2-05** | D-T2 adapter exit / STALL 口径（L1-a-3/5/6/7/8） | 测试装置残余 | 接受 / 修复 / 暂缓 | **接受（非产品红）**；装置 native-exit 重写后重取证 | 仅装置读数口径；不影响 counts-bearing PASS | 回退 counts-bearing 证据 + 标注 |
| **VGB2-06** | D-T3/D-T4 卫生（f24 txt 污染；pyguards flake） | 卫生残余 | 接受 / 修复 / 暂缓 | **接受并登记**；runner 增 `--outdir` + tempdir 加固 | 证据卫生；非产品 | 回退 f24 原证据（未覆盖）；单文件重跑 |

### 6.1 推荐组合（供人类参考）

- **若要 ASAP 进入 GB2 live**：VGB2-01/02/03/04/05/06 **全部选「接受」**（各带 owner + 失效条件）——GB2 live 不被静态残余阻塞；但 A1 静态「全绿」仍不可宣称。
- **若要求 A1 静态全绿后再进 GB2**：VGB2-01 选「修复」（s0601，跨支线 + 人类批准，周期最长）；VGB2-02 选「接受暖 cache」或「2G 专项」；VGB2-03 选「接受」或「全量重跑」；VGB2-04 每次波次重跑门判。
- **不建议**：把 VGB2-01 的 intentional-red 强行改绿（会销毁契约缺边的证据）；把 VGB2-02 的冷构建 BLOCKED 写成 PASS；把复用门过期证据直接沿用。

---

## 七、复算与证据索引

| 用途 | 路径 |
|---|---|
| 静态复算结果（本卷宗） | `test_reports/f24gb/channelA/static/final/vgb2_static_audit_result.json`（33/33 PASS） |
| 静态复算 F40 证据 | `test_reports/f24gb/channelA/static/final/vgb2_evidence/**`（run 级 `summary.json` + case 级 9 件） |
| A1 六值账本 | `test_reports/f24gb/channelA/static/final/numbers_a1_final.json`（**只读，未改**） |
| 差异/known-red | `test_reports/f24gb/channelA/static/final/known_diffs_final.md` |
| 复用门 | `test_reports/f24gb/channelA/static/final/reuse_gate.json` |
| 门判红先证 | `test_reports/f24gb/channelA/static/final/gate_selftest.json` |
| 环境/契约 | `.../final/env_fingerprint_final.json`、`.../final/contract_hashes.json` |
| 资源优化原始证据 | `test_reports/f24gb/channelA/static/resource_opt/results.json`（22 案） |
| R9 分类 | `.trae/specs/f24-golden-baseline/ledger/r9_classification.md` |
| D 资源审查 | `.trae/specs/f24-golden-baseline/ledger/wave2_ledger.md`（`ses_e4caaab1cffeZ4JpSmuUGPCLAT`） |
| s0601 草案 | `.trae/documents/20261018_模块4_FV2_unknown_running_s0601草案.md` + `f24-dual-channel-suite/ledger/p2_fv2_contract_patch_draft.md` |

**复算命令**（本卷宗执行）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelA/static/final/vgb2_static_audit.py `
  --case-id vgb2-static-audit --case-timeout-s 60 --whole-timeout-s 120 `
  --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/f24gb/channelA/static/final/vgb2_evidence
# 期望：counts.PASS=1，wall_actual≈0.56s；vgb2_static_audit_result.json all_ok=true（33/33）
```

---

## 八、不宣称 / 停手声明

- **不宣称**：A1 闭合、GB1 闭合、C-GB-1 达成、V-GB-2 已裁决、可进人类活测。
- **未做**：live / 注入 / dev 启停 / 产品码修改 / `public/**` 修改 / 旧证据修改。
- **待人类**：V-GB-2 逐条裁决（接受/修复/暂缓）；2G 是否申请；s0601 是否启动。
- **时间墙**：本卷宗静态复算走 F40；case 60s / whole 120s / step 30s / stall 30s；实际 wall 0.564s；无 STALL/TIMEOUT/超墙；资源门 avail 16780.2MB（≥6144）、适配器 RSS 远低于 1024MB。
