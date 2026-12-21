---
timestamp: "2026-11-07"
issue_id: "模块0-20261107-TOPOPROP"
status: "待分析"
related_files:
  - "d:/eureka_agent/.trae/specs/s5-finalization/spec.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/topology.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/tasks.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/checklist.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/ledger/branch_gap_audit.md"
  - "d:/eureka_agent/.trae/specs/f24-golden-baseline/spec.md"
  - "d:/eureka_agent/.trae/specs/f24-golden-baseline/topology.md"
  - "d:/eureka_agent/.trae/specs/f24-golden-baseline/tasks.md"
  - "d:/eureka_agent/.trae/specs/f24-golden-baseline/checklist.md"
  - "d:/eureka_agent/.trae/specs/f24-golden-baseline/note.md"
  - "d:/eureka_agent/.trae/documents/20261107_模块0_f24A1残余与GB2闸门裁决.md"
affected_modules: ["模块0", "S5-finalization", "f24-golden-baseline"]
---

# S5 全局串并行拓扑优化提案（topology_opt_proposal.md）

> **性质**：**静态分析与调度提案**。本文件**不跑 live、不跑产品测试、不启 dev、不宣称任何支线/基线闭合**；所有状态均为引用，不重新判定。
> **角色**：S5 全局拓扑优化叶（主线程委派）。写面 = 本文件 + `topology.md` + `note.md`（GN-004 无阻断后 append）；`tasks.md` / `checklist.md` 仅最小 append；**不写** `current-note.md`（主线程 G2）、`public/**`、产品码、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`。
> **依据**：`s5-finalization` 四锚 + `branch_gap_audit.md`；`f24-golden-baseline` 四锚/note/ledger；`test_reports/f24gb/live_window/**` + `runtime_ports_dev-{45,46,47,48}.json` + `OFFSET_REGISTRY.md`；`AGENTS.md §4.13/§4.15/§4.16`；`20261107_模块0_f24A1残余与GB2闸门裁决.md`（含人类裁决与修订拓扑段）；`current-note.md` 2026-11-07 七字段（只读）。
> **时间墙**：本叶只做文档/静态分析；单步 ≤30s、整轮 ≤5min；不跑 live；无无界循环；如用只读脚本只读端口/资源，`finally` 清理。

---

## 〇、结论摘要（首屏）

1. **当前拓扑的真问题不是“并行不够”，而是“层次混在一起”**：S5 根 `topology.md` 的 §15.2 仍写着 live 单实例、W1 双车道；f24-golden-baseline 的 §13 已改为多 offset 多窗口，但 S5 根层未同步。结果是：静态缺口、live 缺口、人类裁决、共享写面被当成同一张批次表，无法按“可立即并行 / 等依赖 / 等人类 / 不可并行”四类分别推进。
2. **当前资源事实必须先于“多窗口”口号**：`dev-45` 运行中，47/48 已清理，46 环境 BLOCKED，当前 avail ≈8.2GB。按 §4.16：新 dev ≈2.6GB、静态 subagent ≈0.9GB、floor 6144MB。**8.2GB 下可新起 dev 的余量不足**（8.2−2.6=5.6GB < 6144MB，且 preflight 资源门会失败）；当前最多 **2 个轻量静态叶 + 1 个已有 dev**。**真正的“进度最大化”不是现在硬开 3 窗口，而是：5 条静态车道立即并行（按宽度门分批）+ 复用/释放 1 个 live 窗口 + 人类裁决前置打包 + 资源回升后自动加宽。** 硬开多窗口 = 违反 §4.16，属资源红线。
3. **真正的关键路径 = 人类裁决延迟 + 基线 live 链**：`V-GB-2 → B2/RT2/A2 → M2/F1/F2 → V-GB-1/3`；`F37-SYS 软门 → f24-β → T3 → V6`。支线闭合（f25/f26/f27/f28/f29/f34/f37/f38/f39/f40/URSL）大多可并行，但被 `V4/V3/V1/V-URSL-1` 与各自 live 窗口分段卡住。
4. **建议排布**：**5 条静态车道（S-A~S-E）+ 1 条人类裁决车道（H1/H2）+ 动态 live 窗口（L-1..L-15）**；连续滚动、不设“等全部完成”的软闸门；只保留 §4.13/§4.16/F40/GN-004/人类 `[V]` 硬门。
5. **本提案通过 GN-004 后**，只在 `topology.md` 追加“2026-11-07 拓扑优化”段、在 `note.md` 写三段交接/七字段/接续入口；`tasks.md`/`checklist.md` 仅 append 指针，不改历史判据。

---

## 一、当前拓扑问题（逐条）

| # | 问题 | 证据/原文 | 后果 |
|---|---|---|---|
| T1 | **S5 根拓扑仍保留单窗口/单实例口径** | `topology.md §15.2`：「live 单实例」；`§15.7` 已说 dev 非全局锁，但 W1 表仍写「live 单实例」 | 执行者会在“多窗口”和“单窗口”之间反复判断，或把 dev-45 当成全局锁 |
| T2 | **f24 与 S5 根拓扑不同步** | f24 `topology.md §13` 已改「多 offset 多窗口」；S5 根未吸收 | 基线窗口 47/48 与 S5 支线窗口 45/46 的调度没有统一权威 |
| T3 | **批次表把静态、live、人类裁决混在一起** | `topology.md §15.2` W0/W1/W2/W3；`branch_gap_audit.md §五` 三车道 | 静态工作被 live 窗口阻塞；live 工作被人类裁决阻塞；无法按类别并行 |
| T4 | **资源门与“3 窗口”目标冲突** | 当前 avail ≈8.2GB；46 BLOCKED；47/48 已清理；`AGENTS §4.16` | 若直接按“3 窗口”执行，会触发资源红线或 preflight BLOCKED |
| T5 | **共享写面无统一令牌表** | cherry alias/AgentNavbar、`modules/模块0` U0、`modules/模块3` madoka、`public/`、f24 锚点分散 | 并行时可能互写；靠“自觉避让”不可靠 |
| T6 | **基线静态缺口未拆成可立即执行包** | B2：19 adapter-ready + 7 per-script + 9 local-output + 12 长窗 + 3 缺失探针 + G2 selector；B1 `mapping_verified=false` | 执行者只知道“B2 partial”，不知道先做哪几件 |
| T7 | **人类裁决未打包** | V-GB-2 / V3 / V4 / V-URSL-1 / f38 V1 / f37 签收 / f40 签收 / Q1–Q15 / Q1–Q7 / N6/N7/N13 / D9/D11 / 2G | 人类被逐项打断，决策延迟成为最长路径 |
| T8 | **F37-SYS 软门与 f24-β 未提前准备** | `checklist.md CP6b`；`branch_gap_audit.md §3.8` | 临近收口才做 44 文档/冻结，最后一段串行过长 |
| T9 | **18 条孤立路径 + B1 映射未复核** | `f24/topology.md §十一`；`coverage_matrix.md` | 不能宣称 136/136；B2 分母不干净 |
| T10 | **A1 残余未逐条形成 V-GB-2 卷宗** | A1 final = 32P / 2 intentional F / 0 shard B；typecheck web 冷构建 BLOCKED；L1-g 残余 | V-GB-2 无法逐条裁，GB3 不能收口 |
| T11 | **f39 T11/heavy、f34 root-auto、f27 B7 的阻塞没有独立车道** | `branch_gap_audit §3.6/§3.3/§3.2` | 这些支线被夹在 W1/W2 里，无法按窗口机会推进 |

---

## 二、现状事实、资源模型与共享面

### 2.1 现状事实（引用，不改写）

| 项 | 事实 | 来源 |
|---|---|---|
| S5 总状态 | 4 已闭（f23/f30/f32/f33）/ 2 条件或审计闭（f24 条件 / f31 审计）/ 12 未闭（f25 f26 f27 f28 f29 f34 f36 f37 f38 f39 f40 URSL）/ 2 预留（f24-β/f35）/ 1 规划中·执行中（f24-golden-baseline）/ 1 冻结前身（f37-b7） | `branch_gap_audit.md §一` |
| S5 总门 | C1/C2/C4/C5/C7/C8/C9/C10/C11 + C2b + V3/V4/V6 + GN-004 T3 + V-GB-1/2/3 + G2 **未满足**；C3/C6/C12 已满足；V1/V2/V5 已满足 | `branch_gap_audit.md §四` |
| A1 | **32 PASS / 2 intentional FAIL / 0 shard BLOCKED**；2 个 intentional = Fva2B3 的 2 用例（s0601 缺 `unknown→running` 边）；typecheck web 暖增量 PASS、冷构建 BLOCKED；L1-g R4/R5 经优化 PASS；A1 整体未闭合 | `ledger/a1_final_brief.md`；`wave2_ledger.md` |
| B2 | partial：**1 PASS（b2-session-core）+ 1 UNDECIDABLE（b2-todo-g2，G2 面板命中 0）**；路径 **34 BLOCKED / 30 待执行**；点 **54 BLOCKED / 80 待执行**；round2 结构解除 19 条；B2 未闭合 | `ledger/b2_brief.md §三/§九` |
| RT2 | **98/98 有记录：PASS 47 / UNDECIDABLE 22 / BLOCKED 29 / FAIL 0**；RT-F38 45 PASS；RT-F13 剩余 20 资源 BLOCKED；RT-S5 2 PASS / 13 UNDECIDABLE / 1 BLOCKED；RT2 未闭合 | `ledger/rt2_brief.md` |
| B1 | 65 路径 / 136 点 / 18 孤立；`mapping_verified=false`；108 点 / 58 路径未执行 | `ledger/coverage_matrix.md`；`branch_gap_audit.md` |
| 覆盖 | 矩阵 **22/22 纳入**；13 条部分纳入；F40 8 条 M1 条目；M1 补充后 **50 条**（14 域） | `ledger/coverage_matrix.md`；`wave2_ledger.md` |
| 覆盖矩阵哈希 | f24 主表 SHA-256 `5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A` | `coverage_matrix.md` |
| dev-45 | 运行中；`runtime_ports_dev-45.json`：vite 5218 / cdp 9378 / api 23378；pid 13256 | `runtime_ports_dev-45.json` |
| dev-46 | **BLOCKED**（vite 5219 IPv4 EACCES/WinError 10013；不得重试除非 netsh 排除段授权） | `live_window/README.md`；`preflight_46.json` |
| dev-47 | 运行期事实面：端口 **FREE**（GN-004 只读实测）；可重启；计划 vite 5220 / cdp 9380 / api 23380；preflight 曾 PASS；**OFFSET_REGISTRY 计划面「在用/就绪」行已过期，下一 agent append 释放行** | `preflight_47.json`；GN-004 只读实测 |
| dev-48 | 运行期事实面：端口 **FREE**（GN-004 只读实测）；可重启；计划 vite 5221 / cdp 9381 / api 23381；preflight 曾 PASS；**OFFSET_REGISTRY 计划面「在用/就绪」行已过期，下一 agent append 释放行** | `preflight_48.json`；GN-004 只读实测 |
| 共享面 | 共享核 4096（pid 3300）/ 桥 8770（pid 11180）只读 attach；人类 Cherry 23333（pid 16492）不触 | `preflight_47/48.json`；`live_window/README.md` |
| 当前资源 | 任务书给定 avail ≈8.2GB；**以运行期只读采集为准**（本叶不跑 live） | 任务书；`AGENTS §4.16` |
| 人类裁决 | A 类预授权；B R9 逐条二分；C L1-e-1 已 triage 为 **6 例 D-T5、0 产品缺陷**；D 先优化、**2G 未获批**（1536 上限）；全 S5 + F40 纳入；连续基线 + 多窗口 | `20261107...裁决.md` 追加段；`wave2_ledger.md` |
| 已知关键路径 | V-GB-2 → B2/RT2/A2 → F1/F2 → V-GB-1/3；f39 W1/T11/heavy；f27 B7 桥；f34 CP-f34-2；f37 H-14f；f38 V1；f25 V4/C4；f26 V3/疯狂指挥 live；f28 Q1–Q7；f29 WP7/8/9；f40 签收；URSL V-URSL-1 | 任务书；`branch_gap_audit.md §六` |

### 2.2 资源模型与宽度治理器

**实测/既定量级**（`AGENTS §4.16`）：单 dev ≈2.6GB；单 subagent ≈0.9GB；共享核 ≈1GB；桥 ≈60MB；floor = **avail ≥6144MB**；本进程 RSS <1GB；单测/复跑整轮 ≤5min；MDLT 单案 ≤120s。

**宽度治理器（硬门，不是建议；由公式派生，禁止拍脑袋档位）**：

```
B = A - 6144                      # 预算（MB）
LiveCost   = 2600MB/新窗口
StaticCost = 900MB/叶

N_live_new   = clamp(floor(B / 2600), 0, 3)
N_static     = clamp(floor((B - 2600*N_live_new) / 900), 0, 6)
N_live_total = N_live_new + (1 if 已有 dev 正在运行 else 0)

# 起后 preflight 必须仍 ≥6144；由 N_live_new 的定义保证 A - 2600*N_live_new ≥ 6144。
# 若已有 dev 在跑，先扣其占用；已有 dev 不重复计入 N_live_new。
# B<900：0 新 live / 0 静态；900≤B<1800：0 新 live / 1 静态；1800≤B<2600：0 新 live / 2 静态。
```

**当前 A≈8434MB（GN-004 只读实测；任务书 ≈8.2GB 同档）的直接结论**：

- `B≈2290MB` → `N_live_new=0`（2290<2600），**不得新起 dev**；`N_static=2`（2290/900=2）；
- 若保留 dev-45：**2 静态叶 + 1 个已有 live 窗口**（`N_live_total=1`）；
- 若释放 dev-45（仅确认 f39 下一 chunk 不需要它时）：A≈11000MB → `B≈4856MB` → 可选 **(a) 1 个新 live + 2 静态**（2600+1800=4400）或 **(b) 0 新 live + 5 静态**（4500）；按“下一关键块是否 live”二选一；
- 公式派生边界（不得按旧表拍档）：**1 新 live** 需 `B≥2600`（A≥8744）；**1 live+2 static** 需 `B≥4400`（A≥10544）；**2 live+2 static** 需 `B≥7000`（A≥13144）；**3 live+2 static** 需 `B≥9600`（A≥15744）；
- `A<6144MB`：**禁止 spawn**；清理自有实例；`BLOCKED(resource)` 上报。

> **进度最大化的正确形态**：不是“现在硬开 3 窗口”，而是“**现在 5 条静态车道已就绪、按宽度门分批派发 + 保留/复用 1 个 live 窗口 + 人类裁决前置打包；资源回升即按公式自动加宽**”。这既满足人类“不保守”的要求，又不违反资源红线。

### 2.3 共享面与令牌（同文件/同装置不可并行）

| 令牌 | 共享面 | 规则 | 当前持有/顺序 |
|---|---|---|---|
| **TK-1 cherry 渲染/构建 alias** | `electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` / `AgentNavbar.tsx` | **集成叶单写**；各支线只交片段；同刻只一个写者 | f27 P0 已完成 → f26 UI → f29 UI → f37 host（已写，只读避让） |
| **TK-2 `modules/模块3` madoka/U3** | madoka 治理子部分 | **串行令牌** | f26（U7 + WP2/3/9）→ f28 WP1 |
| **TK-3 `modules/模块0` U0 桥** | 同文件区段 | 区段所有权隔离；无法隔离则先到者保持、后到者让位/串行 | f28 WP2 → f26 WP3 → f29 WP6/WP4 → f36 lease |
| **TK-4 `public/` 契约** | U7 / CH-HSG-2 等 | **Geass + 人类单通道**；不得并行改 | f26 U7（V3）→ f37 CH-HSG-2（自身队列） |
| **TK-5 f24 / f24gb 锚点与证据** | `semantic_map.md` / `semantic_map.delta.md` / 同一注册表文件 / f24 冻结值 | **同一文件/同一注册表单写**；append-only；f24 冻结值只读；**不同子目录（`channelA/**`、`channelB/live/**`、`channelB/registry/**`、`redteam/live/**`）可并行**，不因 TK-5 串行化 | M1→M2 串行；证据分目录 |
| **TK-6 共享核 4096 / 桥 8770** | 全机共享 | **只读 attach**；不重启/不替换；变更走协同 | 所有窗口共用；饱和时降并发 |
| **TK-7 dev 窗口** | 每个 offset 一个实例 | **同刻一窗口一分支**；CDP 只连本窗口；禁止跨支线注入同一实例；**窗口按波次复用，跨分支须释放后重领** | 45/47/48/49… |
| **TK-8 F40 适配器** | 唯一测试入口 | 不是并行上限；`--parallel N` 时每 case 独立墙/证据目录；缺证据不得 PASS | 所有 A/B/RT 正式执行 |
| **TK-9 `.eureka/**`** | f25 骨架 → f29 init/迁移/config | **文件级隔离**；六对标物目录约定由 f25 在 W0 定义并落锚；f29 不写 f25 未冻结区 | f25 → f29 |
| **TK-10 `opencode/` 触核写面** | f28 触核段 → f29 触核段 | **按支线一次性授权 + [V] + 留痕**；分次落地、各自回归；不得并行改同一区段 | f28 → f29 |

### 2.4 依赖 DAG（简化）

```mermaid
flowchart TD
  H2["H2 人类裁决：V-GB-2 / V-GB-1/3 / 签收"] --> F1
  H1["H1 人类裁决：V3 / V4 / V-URSL-1 / V1 / Q 包"] --> L5["支线 live（f25/f26/f28/f29/f38/URSL）"]
  SA1["S-A1 B2 静态解锁"] --> L1["L-1 B2 live"]
  SA2["S-A2 B1 映射复核"] --> L1
  SA3["S-A3 A1 残余卷宗"] --> H2
  L1 --> F1
  L2["L-2 RT2 剩余"] --> F1
  L3["L-3 A2 live"] --> F1
  L5 --> BR["支线闭合"]
  F1 --> F2 --> VGB13["V-GB-1/3"]
  BR --> F24B["f24-β"]
  VGB13 --> F24B
  F37SYS["F37-SYS 软门"] --> F24B --> T3["GN-004 T3"] --> V6["V6"]
  G2["G2 主线程 current-note"] --> V6
```

**关键路径**：
- **CP-1（基线）**：`V-GB-2（人） ∥ S-A1/S-A2/S-A3（静） → L-1/L-2 → L-3 → M2 → F1 → F2 → V-GB-1/3`。
- **CP-2（支线）**：`V4/V3/V1/V-URSL-1（人） ∥ 静态车道 → 各自 live → 支线闭合`。
- **CP-3（总门）**：`F37-SYS 软门 → f24-β → T3 → V6`；`G2` 由主线程在 closeout 做。
- **最长约束**：H2（V-GB-2）与 live 窗口资源；支线闭合可并行，不是串行链。

---

## 三、优化方案

### 3.1 原则

1. **四分类调度**：任何工作项先归入「可立即并行 / 必须等依赖 / 只等人类裁决 / 不能并行（共享写面/装置）」，不再用单一批次表混排。
2. **连续滚动**：每条车道独立推进；完成一个可交付物立即跑受影响子集；**不设“等全部完成才允许下一步”的软闸门**；只保留硬门（F40 / ≤120s / ≤5min / 资源 floor / GN-004 / 人类 `[V]`）。
3. **人类裁决前置打包**：把可并行的裁决项压成 **H1（契约/模式/规划/语义）** 与 **H2（基线残余/签收/范围）** 两包，减少人类往返；**不把可自行执行的 A 类塞进裁决包**。
4. **live 窗口按价值排序**：当前只有 1 个窗口容量时，优先给 **B2（V-GB-2→F1 链上）**；f39 T11/heavy 与 f34 root-auto 次之；支线 live 按“是否卡住关键路径”排序，不按支线编号。
5. **共享面令牌先于并行**：拿不到 TK-1..TK-4 令牌的写者，只做只读准备，不抢写。
6. **F40 唯一入口**：所有正式执行/复跑/取证经 `test_entry_adapter.py`；直跑只作 `--script` 或非测试静态证据；缺 10+3 证据不得 PASS。
7. **证据 append-only**：f24 冻结值、`semantic_map.md`、历史证据不重写；新增只进 `semantic_map.delta.md` / `residual.md` / 新证据目录。

### 3.2 五条静态车道（已就绪，按宽度门分批派发）

> 写面互不重叠；每条车道内部再按“最小可判产物”拆叶。当前 A≈8.2GB 时先跑 **S-A1 + S-A2**（2 叶），资源回升后加宽到 S-A3/S-A4/S-B1…。

| 车道 | 主题 | 具体工作包 | 写面 | 依赖 | 交付物 |
|---|---|---|---|---|---|
| **S-A 基线残余** | 把 B2/B1/A1 变成可执行包 | **S-A1 B2 静态解锁**（为 **19 条 adapter-ready 准备执行通道与校验，本轮不执行**；7 per-script override + 9 local-output + G2 selector + 12 长窗 shard 设计 + 3 缺失探针规格；另含 2 shared `B04-F10/F11` + 1 resource `B02-V01` 处置方案）【摘要，非穷尽：34 BLOCKED = 7+9+12+**2**+3+**1**；30 待执行 = **19+11**】；**S-A2 B1 映射复核**（136↔65、18 孤立路径处置、`mapping_source/verified`）；**S-A3 A1 残余卷宗**（2 intentional + typecheck web 冷构建 + L1-g）→ V-GB-2 逐条；**S-A4 M2 delta 对账**（M1+RT1 已静态齐） | `test_reports/f24gb/channelB/**`、`channelA/**`、`freeze/**`；`ledger/*_brief.md` | 无（S-A2 需 R-05/GN-004 复核；S-A4 需 M1+RT1） | 可执行包/卷宗/对账草稿 |
| **S-B 收口准备** | 把“最后一段串行”提前 | S-B1 f37 H-14f 审查包 + legacy 86 封存方案 + `.anchors` 归档方案；S-B2 f34 真实 root-auto 样本设计 + CP-f34-2 证据包；S-B3 f40 签收包 + 脚本迁移清单 + 非 Windows 评估；S-B4 f36 W7 文书 + 共享核/桥协同申请 | f37/f34/f40/f36 各自目录 | 无（真实样本/live 后置） | 签收包/方案/申请 |
| **S-C 支线静态** | f25/f26/f28/f29 可离线部分 | S-C1 f25 C4/H3/V4 证据包；S-C2 f26 V3 确认包 + Q1–Q15 + 六组合计划；S-C3 f28 Q1–Q7 + 非 live P0/P1；S-C4 f29 WP7/8/9 静态设计 | f25/f26/f28/f29 各自目录 | S-C4 等 f25 骨架（设计可先起） | 裁决包/设计/测试计划 |
| **S-D 追加支线静态** | f38/f39/URSL 可离线部分 | S-D1 f38 V1 包 + Track A/B 实施计划；**S-D2 f39 T11 探针修复 + heavy 分片计划 + W1 实现包**（W1 实现当前未开始，必须有车道，不得只登记在事实表）；S-D3 URSL P1–P5 静态设计（语义冻结前只设计） | f38/f39/ursl 各自目录 | S-D3 实现等 V-URSL-1 | 计划/修复/设计 |
| **S-E 收口编排** | 总门与人类裁决包 | S-E1 F37-SYS 软门 44 文档包 + f24-β 触发/范围备忘（D9/D11）+ V-GB 卷宗 + T3 预读；S-E2 跨支线协同锚点 + 令牌台账 | `s5-finalization/ledger/**`、f37、f24gb | S-E1 需各支线证据只读 | 软门包/备忘/令牌表 |

### 3.3 live 车道（窗口按资源与关键路径分配）

> 同一 offset 一个分支；同一实例不跨支线注入。每次执行经 F40；每案 10+3 证据；单案 ≤120s、整轮 ≤5min；超墙须该轮人类显式授权。

| ID | 内容 | 优先 | 窗口 | 前置 | 备注 |
|---|---|---|---|---|---|
| **L-1** | **B2 剩余**（19 adapter-ready + G2 selector + 长窗 shard） | P0 | 47（或复用 45） | S-A1 完成 + preflight PASS | 基线关键路径；长窗 >120s 须逐轮 `--approved-overrun` |
| **L-2** | **RT2 剩余**（RT-F13 20 资源 BLOCKED + RT-S5 13 UNDECIDABLE 夹具） | P0/P1 | 48（第二窗口） | 资源允许 + 夹具/窗口 | 与 L-1 并行需 `N_live_new≥2`（按 §2.2 公式，B≥5200） |
| **L-3** | **A2 live（L3–L5 / SI）** | P0 | 47/48 | **V-GB-2（A1 残余处置）** + S-A3 | A2 明确等 A1 残余，不提前 |
| **L-4** | **f39 T11 + heavy + W1 实现** | P0/P1 | 45（保留）或 49 | S-D2 + **1536 例外已在案（人类已批，不得再高）** | T11 专用 turn1→turn2；heavy/W1 仍逐案判 `BLOCKED(resource)`，不写 PASS |
| **L-5** | **f26 疯狂/指挥 live + 六组合** | P1 | 48/49 | V3 确认 + S-C2 | 疯狂档无 question/不暂停；指挥档关键分叉请示 |
| **L-6** | **f25 C4 实际拉起 + H3** | P1 | 47/48 | 窗口 + S-C1（V4 可并行呈裁，不阻塞 C4 机器面） | 四锚产物 + T1 |
| **L-7** | **f29 WP7/8/9 live + CP3/CP4** | P1 | 47/48 | f25 骨架 + V2 留痕 | 不占 madoka 写面 |
| **L-8** | **f27 R1–R5 / B7** | P1 | 48/49 | B7 桥稳定 + f34 协同 + S-B2 f34 | B7 不稳则只做非 live 收口 |
| **L-9** | **f34 真实 root-auto** | P1 | 49 | S-B2 样本 + 窗口 | 不得用 fake 样本冒充 |
| **L-10** | **f28 C2/C5/C8 live** | P1 | 48/49 | S-C3 Q 裁决 + 窗口 | 8770 部署面注意只读 |
| **L-11** | **f37 H-14f 终验 / 人类签收** | P1 | 49 | S-B1 + 窗口 | 红/不可判 ⇒ C7/C8 登记残余 |
| **L-12** | **f38 Track A/B** | P2 | 49 | V1 + 550k 授权 + 窗口 | 未授权不实现 |
| **L-13** | **URSL 真机 undo/recovery** | P2 | 49 | V-URSL-1 + 窗口 | 单写锁/恢复/抢占 |
| **L-14** | **typecheck web 冷构建** | P2 | 无 dev | D 类优化 + **1536 例外已在案（人类已批，不得再高）** | 暖增量 PASS 可复用；冷构建仍 `BLOCKED(resource)` 诚实登记，不写 PASS |
| **L-15** | **f24-β 全量复跑** | 收口 | 多窗口 | 全部 S5 支线闭合 + 分发前 + 主线程激活 | CH-HSG-2 顺序约束不得静默并存 |

### 3.4 人类裁决车道（只等人类，不占执行宽度）

| 包 | 内容 | 为什么打包 | 不阻塞的并行工作 |
|---|---|---|---|
| **H1 契约/模式/规划/语义** | V3 签发终态；V4；f26 Q1–Q15；f28 Q1–Q7；V-URSL-1；f38 V1；**f39-V1/V2（分支级冻结/授权，区别于 S5 的 V1/V2）**；f35 D1–D5；（可选）2G 特批 | 同属“语义/契约冻结”，可一次呈裁 | S-A/S-B/S-C/S-D/S-E 静态；B2 静态解锁；f37 H-14f 准备 |
| **H2 基线残余/签收/范围** | **V-GB-2 逐条**（A1 2 intentional + typecheck 冷构建 + L1-g + B2/RT2 残余）；V-GB-1/3；f37 签收；f40 签收；f34 N6/N7/N13/T3-5；**f27 CP-V（GN-004 先行 → 人类 [V] → C9 证据）**；**f29 CP4 B-2 人类收口**；**f36 C-f36-1**；f24-β 范围 D9/D11；f31 P1 67 接受/关闭 | 同属“验收/残余接受”，可一次呈裁 | L-1 B2 / L-4 f39 / 支线静态；不启动 A2/f24-β |
| **H3 总门** | V6；T3 人类批准；**CP6（末尾总签）** | 交付前集中签 | 收口材料准备 |

> **纪律**：H1/H2 不得把 A 类预授权项（R7/R8、L0-a/L2-c-1/L1-a-1、测试卫生、F40 纳入）再塞回人类；A 类直接修/纳入并留证。

---

## 四、串并行矩阵

### 4.1 可立即并行（无新依赖、无新人类裁决；资源门另计）

| 工作项 | 类型 | 写面 | 并行约束 | 当前宽度 |
|---|---|---|---|---|
| S-A1 B2 静态解锁 | 静态 | `test_reports/f24gb/channelB/live/**`（新文件/新目录） | 不与 S-A2/S-A3 同文件；不改旧探针 | 可立即（第 1 叶） |
| S-A2 B1 映射复核 + 18 孤立路径 | 静态 | `test_reports/f24gb/channelB/registry/**` | 只读 f24 `semantic_map.md` | 可立即（第 2 叶） |
| S-A3 A1 残余卷宗 | 静态 | `test_reports/f24gb/channelA/**` + `ledger/**` | 不覆写 `numbers_a1.json` | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-A4 M2 delta 对账 | 静态 | `semantic_map.delta.md`（M2 段） | M1→M2 串行；不得并行写同文件 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-B1 f37 H-14f 包 | 静态 | f37 目录 | 不与 S-B2/S-B3 同文件 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-B2 f34 样本/证据包 | 静态 | f34 目录 | 不跑 fake live | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-B3 f40 签收包 | 静态 | f40 目录 | 不改适配器源码 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-B4 f36 W7 文书 | 静态 | f36 目录 | 不重启共享面 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-C1 f25 C4/H3/V4 包 | 静态 | f25 目录 | 不写 `.eureka/specs` 之外 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-C2 f26 V3/Q1–Q15 包 | 静态 | f26 目录 | 不动 `public/`（V3 已由 Geass 落） | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-C3 f28 Q1–Q7/P0/P1 | 静态 | f28 目录 | 不写 `public/` | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-C4 f29 WP7/8/9 设计 | 静态 | f29 目录 | 等 f25 骨架（设计可先起） | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-D1 f38 V1/Track 计划 | 静态 | f38 目录 | 实现等 V1/550k | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-D2 f39 T11/heavy 计划 | 静态 | f39 目录 | heavy live 等审批 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-D3 URSL P1–P5 设计 | 静态 | URSL 目录 | 实现等 V-URSL-1 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-E1 F37-SYS/f24-β/V-GB 包 | 静态 | `s5-finalization/ledger/**`、f37、f24gb | 只读各支线证据 | 按 §2.2 公式加宽（3 静态需 A≥8844MB） |
| S-E2 协同锚点/令牌表 | 静态 | `s5-finalization/ledger/**` | 单写 | 可立即（轻量） |

### 4.2 必须等依赖（依赖满足才可推进）

| 工作项 | 等什么 | 依赖类型 | 满足后动作 |
|---|---|---|---|
| L-1 B2 live | S-A1 静态解锁 + 窗口 preflight + 资源 | 静态→live | 经 F40 跑 19 ready + G2 + 长窗 |
| L-2 RT2 剩余 | 资源 + 夹具/窗口 | 资源/装置 | 经 F40 逐案 |
| L-3 A2 live | **V-GB-2** + S-A3 + 窗口 | 人类→live | L3–L5/SI |
| L-5 f26 live | V3 确认 + S-C2 + 窗口 | 人类→live | 疯狂/指挥 + 六组合 |
| L-6 f25 C4 | 窗口（V4 可并行呈裁） | 装置 | 四锚产物 + T1 |
| L-7 f29 WP7/8/9 | f25 骨架 + V2 留痕 + 窗口 | 支线→live | 非核段先；触核段按授权 |
| L-8 f27 R1–R5 | **B7 桥稳定** + f34 协同 + 窗口 | 共享面/支线 | R1–R5；B7 不稳只做收口 |
| L-9 f34 root-auto | S-B2 真实样本 + 窗口 | 静态→live | 真实 root-auto |
| L-10 f28 C2/C5/C8 | S-C3 Q 裁决 + 窗口 | 人类→live | 幂等/消费/渲染 |
| L-11 f37 H-14f | S-B1 + 窗口 | 静态→live | 终验 + 签收 |
| L-12 f38 Track | V1 + 550k + 窗口 | 人类→实现 | 实现/红队 |
| L-13 URSL | V-URSL-1 + 窗口 | 人类→live | 真机 undo/recovery |
| L-14 typecheck cold | D 优化 + **1536 例外已在案（人类已批，不得再高）** | 资源 | 冷构建复跑或 BLOCKED 登记 |
| L-15 f24-β | 全部 S5 支线闭合 + 分发前 + 主线程激活 | 收口门 | 全量 A/B/RT + 再冻结 |
| M2/F1/F2 | B2/RT2/A2 + M1/M2 | 基线 | 数字链/快照/残余 |

### 4.3 只等人类裁决（机器面已就绪或可先备料）

| 项 | 状态 | 人类动作 | 不阻塞的并行 |
|---|---|---|---|
| V3 签发终态 | 契约已由 Geass 落 1.1.0；spec 仍记未签发 | 确认签发/拒签 | f26 静态；V3 以外的 f28/f29 |
| V4 | 未决 | 批准/要求修正 | f25 静态；C4 机器面可先跑 |
| V-GB-2 | 未裁 | 逐条接受/修复/暂停（A1 2 intentional、typecheck 冷、L1-g、B2/RT2 残余） | S-A1/S-A2/S-A3、L-1/L-2、支线静态 |
| V-GB-1/3 | 未裁 | 冻结/活测入口 | 收口材料准备 |
| f38 V1 | 未裁 | 冻结 spec、550k | f38 静态；其他支线 |
| f37 签收 | 未签 | 签收 | S-B1；其他支线 |
| f40 签收 | 未签 | 签收/全局闭合 | S-B3；其他支线 |
| Q1–Q15（f26） | 未裁 | 逐项 | S-C2；f26 非该 Q 的机器面 |
| Q1–Q7（f28） | 未裁 | 逐项 | S-C3；f28 非该 Q 的机器面 |
| N6/N7/N13 / T3-5（f34） | 未裁 | 逐项 | S-B2；f34 静态 |
| **f27 CP-V** | 未闭（CP-V-Design 条件性可闭、CP-V-Value 未闭） | **GN-004 先行 → 人类 [V] → C9 证据** | S-B2/L-8；f27 非 live 收口 |
| **f29 CP4 B-2** | 未闭（B-2 人类收口） | 人类收口 | S-C4；f29 非该面 |
| **f36 C-f36-1** | 待人类批准 | 批准/驳回 | S-B4；f36 静态 |
| **f39-V1/V2（分支级）** | 未裁（分支级业务/实现冻结；**区别于 S5 的 V1/V2**） | 逐项 | S-D2；f39 静态 |
| D9/D11（f24-β 范围） | 未裁 | 定范围 | S-E1；基线静态 |
| V-URSL-1 | 未裁 | 冻结/驳回 | S-D3 设计；URSL 静态 |
| 2G | 未获批 | 批/不批 | 先优化；1536 上限 |
| f35 D1–D5 | 未裁 | 逐项 | 不启动（B0 预留） |

### 4.4 不能并行（共享写面 / 共享装置）

| 面 | 为什么不能并行 | 必须的串行/令牌 |
|---|---|---|
| `public/**` 契约 | 契约唯一真相源；并发写会双源漂移 | TK-4：Geass + 人类单通道 |
| cherry 渲染/alias/AgentNavbar | 多支线同文件；并发写会互相覆盖 | TK-1：集成叶单写；各支线只交片段 |
| `modules/模块3` madoka/U3 | 同一治理子部分 | TK-2：f26 → f28 |
| `modules/模块0` U0 桥 | 同文件区段 | TK-3：区段所有权或串行 |
| f24 / f24gb 锚点与证据 | 冻结值不可重写；同一文件/注册表单写 | TK-5：M1→M2；同文件单写；不同子目录可并行；append-only |
| 共享核 4096 / 桥 8770 | 全机共享；重启影响所有支线 | TK-6：只读 attach；变更走协同；不重启 |
| 同一 dev 实例 | 会话/DB/注入会污染 | TK-7：一窗口一分支；CDP 只连本窗口；跨分支释放后重领 |
| `.eureka/**` | f25 骨架 → f29 init/迁移/config | TK-9：文件级隔离；f29 不写 f25 未冻结区 |
| `opencode/` 触核写面 | f28 → f29 | TK-10：按支线一次性授权 + [V] + 留痕；不并行改同一区段 |
| 同文件 `topology.md` / `note.md` / `tasks.md` | 本拓扑优化本身 | 单写；append；不并行改同段 |

---

## 五、offset / 窗口分配与最大并行宽度

### 5.1 窗口分配（建议，以运行期 preflight 为准）

| offset | 用途 | 状态/动作 | 端口 | 备注 |
|---|---|---|---|---|
| **45** | f39 live（T11/heavy） | **保留**，若 f39 是下一 live 块；否则按 **5218/9378/23378 端口 owner**（GN-004 只读实测 owner 692/13256/13256）或 dev-45 自身 launcher 登记精确释放；**不引用不存在的 `launcher_pid_45.json`** | 5218/9378/23378 | 释放后 avail 约 +2.6GB |
| **46** | 环境 BLOCKED | **不重试**（vite 5219 IPv4 EACCES 10013；除非 netsh 排除段获授权） | 5219/9379/23379 | 记录为环境事实 |
| **47** | **B2 主窗口** / f25 C4 | 运行期事实面：端口 **FREE**（GN-004 只读实测）；可重启；preflight 曾 PASS | 5220/9380/23380 | B2 第一优先；静态解锁完成后再注入 |
| **48** | RT2 / f26 / f34 | 运行期事实面：端口 **FREE**（GN-004 只读实测）；可重启；preflight 曾 PASS | 5221/9381/23381 | 第二窗口，需 `N_live_new≥2`（按 §2.2 公式，B≥5200） |
| **49** | f39/f34/f27/f28/f37 | 需新领用 + 端口预检 | 5222/9382/23382 | **9356 为已知幽灵口（gsupservice.exe pid 5872）；9366/9376 无在案幽灵证据，领用时 bind 实测确认，不预设为幽灵** |
| **50+** | 预留 | 按需 | — | 不写死；领用即登记 |

**端口纪律**：`vite=5173+N / cdp=9333+N / api=23333+N`；领用前 `127.0.0.1` + `0.0.0.0` bind 实测；禁 `Select -First 1`；CDP 只连本实例；不连 baseline 9333；不碰人类 Cherry 23333；共享核 4096 / 桥 8770 只读。
**窗口复用纪律**：47/48/49 是**候选槽**，不是同时挂多分支；**同刻一窗口一分支**，跨分支须释放后重领；`OFFSET_REGISTRY.md` 计划面行（47/48「在用/就绪」）已过期，下一 agent 须 append 释放/领用行，以运行期事实面为准。

### 5.2 最大并行宽度（结论表）

> 由 §2.2 公式派生（`B=A−6144`；`N_live_new=floor(B/2600)`；`N_static=floor((B−2600*N_live_new)/900)`）；下表为**示例档位**，不是拍脑袋档位。

| A (MB) | B (MB) | N_live_new | N_static | 说明 |
|---:|---:|---:|---:|---|
| <6144 | <0 | 0 | 0 | **BLOCKED**；清理自有实例；上报 |
| 6144–7043 | 0–899 | 0 | 0 | 只允许已有实例轻量收尾；不 spawn |
| 7044–7943 | 900–1799 | 0 | 1 | 1 静态叶 |
| 7944–8743 | 1800–2599 | 0 | 2 | **当前 ≈8434MB 的档位（B≈2290）**；保留/复用 1 已有 dev，**不得新起 dev** |
| 8744–10543 | 2600–4399 | 1 | 0–1 | 可新起 1 个 live；或 0 live + 3 static（B≥2700） |
| 10544–11343 | 4400–5199 | 1 | 2 | 1 live + 2 static |
| 11344–13143 | 5200–6999 | 2 | 0–1 | 2 live + 0–1 static |
| 13144–13943 | 7000–7799 | 2 | 2 | 2 live + 2 static |
| 13944–15743 | 7800–9599 | 3 | 0–1 | 3 live + 0–1 static |
| ≥15744 | ≥9600 | 3 | 2 | 3 live + 2 static；按桥容量/资源再收 |

> **最大并行宽度不是拍脑袋的 6/8**：结构上静态车道有 5 条、live 车道有 15 项，但**实际宽度 = 资源宽度**；在 8.4GB 下就是 **2 静态 + 1 已有 live**（`N_live_new=0`）。资源回升后按公式加宽，**不删语义层、不合并证据**。

### 5.3 前置门与清理（每个窗口）

1. `OFFSET_REGISTRY.md` 领用（append 一行；不删他人行）。
2. 端口三源对账：`runtime_ports_dev-N.json` == 渲染层实际口 == 主进程 `getStatus.config_port` == 实际 LISTEN owner。
3. `preflight_offset.py --offset N`：14 项全 PASS（实例归属 / 端口 / owner / kernel API / agent API / `#/agents` / textarea / madoka eureka / provider-model-key / avail / RSS / human Cherry untouched）。
4. 装置无可见窗；单步 ≤30s；动作-读回 10s 无变化 = `step_timeout`；单案 ≤120s；整轮 ≤5min；`finally` 精确清理自有 PID 树；**禁按名杀进程**。
5. 共享核/桥只读；需重启/替换 → `cross-branch-coordination` + 人类/协同 ack。

---

## 六、关键路径与优先级排布（连续滚动，不是阶段闸门）

### 6.1 P0（现在/下一步，直接决定能否进人类活测）

1. **人类裁决打包**：H2（V-GB-2 逐条 + V-GB-1/3 + 签收/范围）与 H1（V3/V4/Q 包/V-URSL-1/V1）**并行呈递**；主线程只做人类门。
2. **S-A1 B2 静态解锁** + **S-A2 B1 映射复核**（当前 2 静态叶）。
3. **S-A3 A1 残余卷宗** → 支撑 H2 V-GB-2。
4. **L-1 B2 live**（窗口 47/45）——S-A1 完成后立即；长窗 shard 逐轮审批。
5. **L-4 f39 T11/heavy/W1 实现**（窗口 45/49）——与 B2 争夺窗口时，按“是否卡 F1”排序；f39 若不影响 C1，可让 B2 先行；**1536 例外已在案（人类已批，不得再高）**，heavy/W1 仍逐案判 `BLOCKED(resource)`。
6. **L-3 A2** 只在 V-GB-2 后；**L-15 f24-β** 只在全部支线闭合 + 分发前。

### 6.2 P1（并行推进，按窗口机会）

- S-B1 f37 H-14f / S-B2 f34 / S-B3 f40 / S-B4 f36；
- S-C1 f25 / S-C2 f26 / S-C3 f28 / S-C4 f29（设计先起，live 等依赖）；
- S-D1 f38 / S-D2 f39 / S-D3 URSL；
- L-5..L-13 按窗口与依赖触发；同一类写面拿 TK 令牌。

### 6.3 P2/P3（收口与背景）

- S-E1 F37-SYS 软门 44 文档包（**提前做**，不等到 W3）；
- S-E2 f24-β 触发/范围备忘 + V-GB 卷宗 + T3 预读；
- L-14 typecheck cold（D 优化 + 1536）；
- L-15 f24-β（最终）。

### 6.4 连续滚动规则

- **完成一个可交付物** → 立即跑受影响 A/B/RT 子集（经 F40）→ 刷新 delta/residual；不等“整批完成”。
- **每波次** → 在可用窗口跑完整分片；结果入 R-GB 草稿；V-GB-1 才冻结。
- **不设“等全部完成才允许下一步”**；只保留硬门。
- **失败即标记，不阻塞其他车道**；失败车道按 §七 回退。

---

## 七、失败回退、风险与停止条件

### 7.1 回退点

| 层 | 回退点 |
|---|---|
| S-A1 B2 静态 | 回退 f24 B-00 注册表；新包装只写新目录；不改旧探针 |
| S-A2 B1 映射 | 回退 f24 `semantic_map.md`（只读）；`mapping_verified=false` 保留 |
| S-A3 A1 残余 | 回退 `channelA/static/retry/**` / `final/**`；不覆写 `numbers_a1.json` |
| S-A4 M2 | 回退 M1 增量 |
| S-B1 f37 | 回退 H-14b/c/d/e 现状；不动 legacy 86 |
| S-B2 f34 | 回退 C-f34-3 证据；不用 fake 样本 |
| S-B3 f40 | 回退 self-test/trial 证据 |
| S-C1 f25 | 回退 f25 W1 产物 |
| S-C2 f26 | 回退 V3 契约状态（public 未变） |
| S-C3 f28 | 回退 closeout package |
| S-C4 f29 | 回退 WP2/FC2 |
| S-D1 f38 | 回退规划文档 |
| S-D2 f39 | 回退 T10 parity / T11 证据 |
| S-D3 URSL | 回退 P0/P2b 证据 |
| live 车道 | 回退到上一个 preflight PASS 的静态面；释放本窗口 |
| 全局 | 回到 `current-note.md` 七字段 + 本提案 §〇；子代理不写 current-note |

### 7.2 风险

| 风险 | 缓解 |
|---|---|
| 8.2GB 资源不支持多窗口 | 宽度治理器；先静态；资源回升再加宽；不硬开 |
| dev-45 归属/ f39 需求冲突 | 先确认 owner 与下一 chunk；需要则保留，否则精确释放；不按名杀 |
| 46 环境 / 9356 幽灵口 | 不重试 46（5219 EACCES）；避开 **9356**（gsupservice.exe pid 5872）；9366/9376 无在案幽灵证据，领用时 bind 实测确认，不预设 |
| B2 包装触碰只读旧探针 | 新目录/薄包装；不改 `f13_*` 库；只 import+patch |
| 人类裁决延迟 | H1/H2 打包；A 类不塞回人类；静态先跑 |
| 2G 未批 / typecheck 冷构建 | 先优化；1536 上限；BLOCKED 不改写 PASS |
| 共享桥 8770 不稳影响 f27 B7 | B7 只做非 live 收口；重启走协同 |
| 多窗口核/桥饱和 | 桥容量 24/48/32；饱和先降并发，不重启 |
| 同文件互写 | TK 令牌；拿不到只做只读 |
| 代理上下文漂移 | 短时序子会话；task_id 续接；G0 仪式 |
| 锚点/证据被重写 | append-only；f24 冻结值只读哈希断言 |

### 7.3 停止条件（任一命中即停）

- avail <6144MB / 本进程 RSS >1GB / CPU 100% 持续；
- 单案 >120s 未获 `--approved-overrun`；整轮 >5min 未获该轮人类显式授权；
- 30s 无进展 `STALL`；
- preflight BLOCKED 且不可消除；
- 端口/offset 撞号或幽灵口；
- 共享核/桥 down 且需重启（走协同，不单方重启）；
- 同一案连续 2 检查点 UNDECIDABLE；
- 共享写面令牌冲突；
- F40 违规（绕过唯一入口 / 缺 run 级 summary + case 9 件 / 只校 4 件即 PASS / STALL·TIMEOUT 写成空）；
- 测试缺陷未登记或为变绿改断言/放宽阈值；
- 任何 P0 时间墙事故。

> **六值口径（F40）**：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`SKIP` 仅计划态、不计 verdict；**超时不得返回 `None` / `False` / 空数组**，必须保留三值超时语义（命中 / 确认空 / 当前不可判定）。

### 7.4 假设清单（已验证 vs 推断）与重开条件

**已验证（有原文/事实面）**：dev-45 在运行且端口 owner 一致（GN-004 只读实测）；47/48 端口 FREE；46 环境 BLOCKED；共享核 4096/桥 8770/人类 Cherry 23333 owner 与提案一致；A1/B1/B2/RT2 计数与 ledger 一致；f24 主表哈希在案。

**推断（执行期验证；不得当作已成立事实）**：
- dev-45 可安全复用/释放（取决于 f39 下一 chunk；**推断**）；
- 单 subagent 0.9GB 足够（文档值；**带 playwright 的静态叶可能更高**）；
- 49 槽端口可用（未实测）；
- B2 wrapper 可薄包装旧探针（需执行期验证写面/接口）；
- 资源回升到 A≥8844/10544 的时点（**推断**）。

**重开条件**：资源谱/窗口事实变化；f39 下一 chunk 变化；人类裁决改变 V-GB-2/V3/V4/V1/V-URSL-1/2G；共享桥稳定性变化；f24 冻结值/哈希变化；`AGENTS §4.13/§4.15/§4.16` 修订；B2 wrapper 触碰只读旧探针；出现同文件令牌冲突。

---

## 八、下一个 agent 接手步骤（按顺序）

> 第一条指令：**先做 5 分钟资源/窗口裁决，再派静态叶；不要先开 47/48 多窗口。**

1. **读原文**：`s5-finalization/{spec,topology,tasks,checklist}.md` + 本提案 + `current-note.md` 首屏（只读）+ `branch_gap_audit.md` + `f24-golden-baseline` 四锚/note/ledger + `live_window/README.md` + `AGENTS §4.13/§4.15/§4.16`。在 note/current-note 记 `四锚已读`（路径+时间）。**注意：`s5-finalization/note.md` 当前不存在；本叶将在 GN-004 通过后新建，后续 append。**
2. **资源/窗口裁决（≤5min，只读）**：读 `runtime_ports_dev-45.json` + 实际端口 owner + avail；确认 dev-45 归属与 f39 下一 chunk 是否 live。
   - 若 f39 下一块不是 live 且 dev-45 空闲：按 **5218/9378/23378 端口 owner**（GN-004 只读实测 owner 692/13256/13256）**先枚举 13256 的后代 PID 逐个停止（不 /T、不按名）**，再复核 5218/9378/23378 closed、共享 4096/8770/23333 owner 不变；在 `OFFSET_REGISTRY.md` append 释放行 + 留 PID 清单证据（**不引用不存在的 `launcher_pid_45.json`**）。
   - 若 f39 需要：保留 dev-45，**只跑 2 静态叶**，不新起 dev。
3. **提交 H1/H2 人类裁决包**（主线程；子代理只准备材料）：按 §3.4 的两包逐项列清；A 类不回塞。
4. **派发静态叶（当前宽度 2）**：先 **S-A1 B2 静态解锁** + **S-A2 B1 映射复核**；各自 `time_wall`（单步≤30s / 整轮≤5min / stall 30s / 资源 floor / finally / 证据落点）。完成即回报，不等待其他车道。
5. **A1 残余卷宗（S-A3）**：形成 V-GB-2 逐条卷宗；不启动 A2。
6. **L-1 窗口**：**若 dev-45 已按步骤 2 释放（A≥8744，`N_live_new≥1`）→ 起 47 并 `preflight_offset.py --offset 47`；若保留 dev-45（A<8744）→ L-1 复用 dev-45，不新起 47**。PASS 后经 F40 跑 **L-1 B2**（19 adapter-ready + G2 selector；长窗 shard 逐轮审批）；每案 10+3 证据。
7. **资源回升后加宽**：按 §2.2 公式，`N_live_new≥2`（B≥5200，约 A≥11344MB）时开 48（L-2 RT2 / L-5 f26）；`N_live_new≥3`（B≥7800，约 A≥13944MB）时开 49（L-4 f39 / L-9 f34 / L-8 f27）；**先预检后 spawn**。
8. **分支静态车道滚动**：S-B1..S-B4、S-C1..S-C4、S-D1..S-D3、S-E1..S-E2 按宽度门滚动；拿 TK 令牌的写面串行。
9. **基线收口**：B2/RT2 完成后 → A2（V-GB-2 后）→ M2/F1/F2 → V-GB-1/3。
10. **总门准备**：F37-SYS 软门 44 文档包 → f24-β（全部支线闭合 + 分发前 + 主线程激活）→ GN-004 T3 → V6；主线程 G2 同步 current-note。
11. **签收**：f37/f40/f34 N6/N7/N13 等按 H2 裁决；不宣称闭合。
12. **记录**：每个 subagent 的 `task_id` 逐字回填台账 + `time_wall` 实际值；失败/回退登记；不写 `current-note.md`（子代理只读）。

---

## 九、残余与待人类项 / 不宣称

### 9.1 本提案不宣称

- 不宣称 S5 闭合、f24-golden-baseline 闭合、任何支线闭合、任何产品 PASS；
- 不宣称 B2/RT2/A2 已完成；不宣称 136/136；
- **不启动 GB2 的冻结/收口（V-GB-1/2/3）**；**L-1/L-2 为 B2/RT2 续跑**，依据 = 人类 2026-11-07 cadence 裁决（连续基线/多窗口）+ Wave 2 已执行事实（`b2_brief`/`rt2_brief`/`wave2_ledger`）；**若主线程认为该授权需补登记，则标 `当前不可判定（授权依据缺登记）`，不得以既成事实代替授权**；
- 不启动 f24-β（触发未满足）；不改 `public/`、产品码、规则、current-note。

### 9.2 残余（引用）

- A1：2 intentional Fva2B3 + typecheck web 冷构建 BLOCKED + L1-g 残余（见 `a1_final_brief.md`）。
- B1：`mapping_verified=false` + 18 孤立路径 + 108 点/58 路径（见 `b1_brief` / `coverage_matrix`）。
- B2：34 路径 BLOCKED / 30 待执行；54 点 BLOCKED / 80 待执行；G2 面板 UNDECIDABLE（见 `b2_brief`）。**34 BLOCKED = 7 per-script + 9 local-output + 12 长窗 + 2 shared + 3 缺失探针 + 1 resource；30 待执行 = 19 adapter-ready + 11 待执行**；2 shared = `B04-F10/F11`；1 resource = `B02-V01`；11 待执行 = `B01-G02/G08/G09`、`B02-V11/V12/V13`、`B03-D06/D08/D09`、`B04-F09`、`B05-E14`。
- RT2：22 UNDECIDABLE + 29 BLOCKED（见 `rt2_brief`）。
- 支线：f25/f26/f27/f28/f29/f34/f36/f37/f38/f39/f40/URSL 各自残余（见 `branch_gap_audit §二`）；**f39 W1 实现未开始**已在 S-D2/L-4 获得车道。
- 人类：V-GB-1/2/3、V3/V4/V6、V-URSL-1、f38 V1、f39-V1/V2、f27 CP-V、f29 CP4 B-2、f36 C-f36-1、f37/f40 签收、Q 包、N6/N7/N13、D9/D11、2G。
- `s5-finalization/note.md` 原缺；本叶将在 GN-004 通过后新建，后续 append。

---

## 十、复算 / 只读断言（示意）

```powershell
# 资源/窗口事实（只读；不启 dev）
Get-Content -LiteralPath "test_reports/runtime_ports_dev-45.json"
Get-Content -LiteralPath "test_reports/runtime_ports_dev-47.json"
Get-Content -LiteralPath "test_reports/runtime_ports_dev-48.json"
Get-Content -LiteralPath "test_reports/f24gb/live_window/preflight_47.json"
Get-Content -LiteralPath "test_reports/f24gb/live_window/preflight_48.json"
Get-Content -LiteralPath "test_reports/instances/OFFSET_REGISTRY.md" | Select-Object -Last 15

# f24 主表哈希（只读；不得变）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 覆盖矩阵行数（静态）
(Select-String -LiteralPath ".trae/specs/f24-golden-baseline/ledger/coverage_matrix.md" -Pattern '^\| \d+ \|').Count

# 分支缺口审计行数（静态）
(Select-String -LiteralPath ".trae/specs/s5-finalization/ledger/branch_gap_audit.md" -Pattern '^\| \d+ \|').Count

# 端口/资源只读探针（如使用，须带 finally 清理；不跑 live）
# python test_reports/f24gb/live_window/preflight_offset.py --offset 47   # 只在窗口启动后使用；本叶不跑
```

---

## 十一、锚点同步计划（GN-004 通过后执行）

1. **`topology.md`**：append「## 十六、2026-11-07 拓扑优化（本提案落地）」——工作图/车道/窗口/令牌/宽度治理器/关键路径/回退/停止/接手顺序；保留 §15 旧段（历史）。**首行必须写 supersede 句**：本节 supersede §15.2 的「live 单实例」与 §15.7 的旧 offset 分配（PLAN=21/22、MODE=23、INFRA=24）；f24 §11.4/§13 的「初始 3 dev + 4–6 静态」视为建议值，一律受 §4.16 资源门与本节宽度治理器约束；与旧文冲突处以本节为准；spec §七 的「现行波次 = §十五」指针以本节为准（主线程后续批同步 spec）。
2. **`note.md`**：**当前不存在；GN-004 通过后新建**——三段交接（工程过程 / 交接状态 / 最终结果）+ 七字段 + 接续入口 + 四锚已读 + GN-004 task_id/结论；写清“下一个 agent 第一步”。
3. **`tasks.md`**：append 一条 `§7.20 2026-11-07 拓扑优化`（3–5 行 + 指针），不改 §7.1–§7.19；**在该节内附委派台账八字段表**（阶段标签/[P]组/subagent_type/预期产物/actual agent id/第二落点/组级包/失败回退点/状态；actual id 写「待回填（启动后填入真实 task_id）」）+ **C1–C12 ↔ 车道/工作包 ↔ 证据映射表**（P1-5）。
4. **`checklist.md`**：append 一条 **`§七 拓扑优化不改变判据`**（3–5 行 + 指针），不改 CP0–CP6b；**不写 §十一**（现只到 §六）。
5. **不写**：`current-note.md`（主线程 G2）、`public/**`、产品码、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`。

---

## 十二、GN-004 审查记录（本叶）

- **一审（2026-11-07）**：**警示放行（CAUTION-PASS）**；**P0=0 / P1=6 / P2=14 / `[SOFT_BLOCK]` 无**；**actual `task_id` = `ses_e4c73852bffeFv6mnQKgUn2ZCy`**（从 task 工具结果逐字抄录）。
- 一审要求：P1-1..P1-6、P2-1/P2-2/P2-3 必须在 append 文本内落实；append 后回报四处 diff 供复审（可续接同一会话）。
- 本叶处置：P1-1 宽度治理器改为公式派生；P1-2 TK-5 收窄 + 补 TK-9/TK-10；P1-3 补 f27 CP-V/f29 CP4/f36 C-f36-1/f39-V1/V2；P1-4 GB2 口径改为“不启动 GB2 冻结/收口 + B2/RT2 续跑依据登记”；P1-6 supersede 句；P1-5 随 `tasks §7.20` 落台账/映射；P2 项已就地修或登记。
- **复审（append 后，同一 `task_id` 续接）**：**警示放行（CAUTION-PASS）**；**P0=0 / P1=1（P1-新1：L-1 起窗口缺前置门）/ P2=3（P2-新1 表值、P2-新2 H3 CP-V、P2-新3 dev-45 PID 树）；无 `[SOFT_BLOCK]`**；结论 = **允许完成，不再整体返工/不需重新全审**。P1-新1 已补：`note §五-6` / `topology §16.3 47 行` / `§16.5` / 本节 §8-6；P2-新1/2/3 已补：§5.2 表、H3 改 CP6、dev-45 后代 PID 枚举。
