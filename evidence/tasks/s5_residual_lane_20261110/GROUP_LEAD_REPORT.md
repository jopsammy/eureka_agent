# S5 残余机器面 lane · 组 lead 汇总（2026-11-10）

> **角色**：S5 残余机器面 lane 组 lead（中层语义层）。**人类裁决前提**：F701 纳入 S5 且优先；F34 冻结；整体进度最大化。
> **本 lane 原则**：只在 **F701 测量窗口外 / 不干扰** 的前提下推进**不依赖新核**的 S5 机器面；**不抢 F701 测量窗口**；需要让资源时立即让路。
> **本报告性质**：静态证据汇总 + 调度记录。**不宣称任何支线闭合、不替代各支线四锚/checklist/current-note、不代 GN-004、不代人类 [V]。**

---

## 〇、边界与禁止项（本 lane 实际遵守）

- 未写 F701 任何路径：`.eureka/specs/F701_eureka-prokaryon/**`、`modules/模块i_EurekaProkaryon/**`、`test_reports/f701_eureka_prokaryon/**`。
- 未做 F34 任何新工作。
- 未启 dev / 未连 CDP / 未跑 live/MDLT。
- 未启动、重启、替换、kill 共享核 4096 / 共享桥 8770 / 人类 Cherry 23333。
- 未写 `public/**`、`.anchors/**`、`current-note.md`、rules、根 `AGENTS.md`、产品码。
- 未把 `BLOCKED / UNDECIDABLE / TIMEOUT / —` 写成 PASS；未伪造证据。

**环境快照（组 lead 收口时，只读）**：avail ≈ **17,933 MB**；4096 LISTEN owner=**19804**、8770 LISTEN owner=**3084**、23333 **FREE**；5220/9380/23380/5173/9333 全 **FREE**。
> 观察：4096 owner 与 current-note 2026-11-09 记的 20004 不同；本 lane 未触碰共享核/桥，属窗口内外部变化，仅登记供主线程核对。

---

## 一、派叶台账（真实 task_id）

| 叶 | subagent_type | actual task_id | 证据根 | 状态 |
|---|---|---|---|---|
| f24 B2 静态重扫 | `general` | `ses_e3bd7b779ffeadmtp3ShjrvRWZ` | `test_reports/f24gb/static_rescan_20261110/` | 叶级完成（静态） |
| f38 fixtures 静态接线 | `general` | `ses_e3bd78a9effeeYjk36QiB04pA5` | `test_reports/f38/fixtures_static_20261110/` | 叶级完成（静态） |
| f29 WP8 索引投影静态核对 | `general` | `ses_e3bd7645fffe82pNDywoe02mRP` | `test_reports/f29/wp8_static_20261110/` | 叶级完成（静态） |
| URSL U2–U12 静态/live 分拆 | `general` | `ses_e3bd73e5effeIqTAnyqXcOgV1m` | `test_reports/ursl/static_split_20261110/` | 叶级完成（静态） |
| f36 W7 + f31 CP6 静态整理 | `general` | `ses_e3bd7150affewdvVd3NBd7s7U4` | `test_reports/f36/w7_static_20261110/`、`test_reports/f31/cp6_static_20261110/` | 叶级完成（静态） |

五叶均声明「四锚已读」，写面均限于各自证据根；未发现越界写。

---

## 二、按支线汇总（可做 / 已做 / 需 live / 需人类）

### 2.1 f24 B2 残余（静态重扫）

- **已做**：65 路径 / 136 点全量静态重扫；权威源 = `b2_run_20261108_brief §5.1` + F24-SHARDLIVE deltas；8/8 自校验通过；对陈旧 `chains` 的 **28 条差异**逐条归因（4 条历史 TIMEOUT 已解除：D02→UND、D10→FAIL、E04→PASS、B05-E06→PASS）。
- **重算**：
  - 路径 65：**PASS 32 / FAIL 1 / UNDECIDABLE 16 / BLOCKED 14 / — 2；TIMEOUT 0 / STALL 0**。
  - 点 136：覆盖口径 **71 / 2 / 28 / 35**；严格口径 **51 / 2 / 43 / 40**。
- **B03-D10**：静态复核 **FAIL（产品红）成立**；oracle block sha16=`7c94417801e92dbf` 独立重算一致；F05-D10 修复已落但**未 live 生效**（桥 8770 未重启 R1；settled-drop live 未捕获 R2）。**本轮不跑 D10 live（F701 优先）**，登记为「需 live / 排期不跑」。
- **三值**：B2 / GB1 / 136 / 基线可信 = **未闭合**；`mapping_verified=false`。
- **可继续静态做（13 条）**：fixture_prepare / 二元 oracle 设计 / case-id 统一 / 专属夹具等。
- **需 live（32 条）**：standard 19 / overrun 1 / heavy 1 / SI 5 / 桥重启 1 / dedicated 3 / aggregate 1 / dual-instance 1。
- **需人类（14 条）**：`public/` 合法域夹具授权、SI 私面配给、聚合 oracle、长窗授权、D10 桥重启协同、E15 永久 UNDECIDABLE 接受等。
- **证据**：`test_reports/f24gb/static_rescan_20261110/{REPORT.md,rescan.json,counts_recompute.json,APPENDIX_PATHS.md,APPENDIX_POINTS.md,static_wall.json,static_rescan.py}`。
- **wall**：脚本内 0.04–0.06s / 外部 0.19–0.23s；RSS 22.8MB；no orphan。

### 2.2 f38 fixtures（静态接线）

- **已做**：84 条 external oracle registry 四层状态审计（结构接线 / 可执行 / fixture-ready / 运行期 verdict）+ w2d5→w2d6→w2d7 逐项对账；18.55% 文档残留核对；D-11 held-out 静态计划骨架。
- **状态**：结构接线 **84**（O-1 19 / O-2 29 / O-2b 6 / O-3 30）；可执行 callable **33**；fixture-ready **26**；运行期 **25 PASS / 1 FAIL / 58 UNDECIDABLE**。
- **未接线**：O-1 **5** / O-2 **18** / O-2b **5** / O-3 **30**；唯一 FAIL = **RT-H0-04**（`corr(q,p_true)` 未报告）。
- **O-3**：`live_injection_executor_not_wired` 静态确认成立（runner 仅端口自检，无注入执行器）。
- **18.55%**：仍 `[未复现]`；**1 处 in-scope 自相矛盾** = `06_工程规格.md:1874` 仍写「18.55% `[推导]`」，与 `06:2807` 的 `[未复现]` 冲突；另 `22_专项复审_R2汇总.md:58/67` 已过时（称 01/02 未修，实际已修）。
- **需人类裁决的张力**：`spec.md:637`（D-09 要求复现 18.55%）vs `spec.md:654` + 各文件（`[未复现]` + `corrected≤0.05`）。
- **D-11**：PLANNED；threshold 0.06 不放宽；held-out / p50/p95 / 归因均未执行；`evidence/cui/verify/xd_ece/` 不存在。
- **三值**：f38 / V1.1 / CP5 = **未闭合**；本叶静态审计级完成，非产品闭合。
- **需 live（34+1 计划件）**：O-3 30、A-PERF-01、A-CAL-02、RT-U-15/20、D-11 harness。
- **需人类（10 项）**：550k×3、RT-U-19、A-CON-02、RT-H2-10、C4/D-09 口径、D-11 阈值、O-3 接入、C1/C2 清算。
- **证据**：`test_reports/f38/fixtures_static_20261110/{REPORT.md,wiring_matrix.json,residual.json,scan_fixtures_static.py}`。
- **wall**：0.161s（外部）/ 0.036s（脚本内）；未执行产品测试。

### 2.3 f29 WP8（索引投影静态核对）

- **已做**：G1=A 三类 append 点静态核对；append-only / 幂等去重源码符号核对；`.eureka/sessions.index.jsonl` 只读基线复算。
- **索引基线（2026-11-10）**：raw **29034** / folded **28092** / `未命名` **1211** / `parent_session_id` 非空 **1373** / 重复 id **586** / 字段缺失 **0**；单仓 `d:/eureka_agent`。
- **G1 写点**：改名 `SessionService.ts:728`；子会话父子 `:977` + heal `:857`；核镜像出生 `:1212`；helper `workspaceSessionIndex.ts:149`；唯一落盘 `fs.appendFileSync`（`:122`），无 `writeFileSync`/truncate。
- **依赖**：TK-1 已满足；TK-10 / TK-3 对零核路径**不需要**；f25 骨架不构成 WP8 阻塞 → **当前无硬阻塞**。
- **三值**：WP8 / FC8 / CP2 / f29 = **未闭合**；通道 A 静态 green 22/22 + red 10/10；通道 B live = `—`（当前不可判定）。
- **需 live**：主/子/≥3 层三轨迹命名 + 索引对账 + 失败降级 + live 红先证（需 dev + 真实模型窗）。
- **需人类**：H1 FC8「历史行是否回填」（仍 1211 未命名；parent 覆盖约 4.9%）；H2 逐字留痕；H3 降级名堆叠归因（3016 行含 ≥2 冒号、433 含「子任务」）。
- **证据**：`test_reports/f29/wp8_static_20261110/{REPORT.md,index_baseline.json,source_symbols.json,channelA_green.json,channelA_red.json,f40_summary.json,f40_run*/}`。
- **wall**：F40 adapter green 1.061s / red 1.062s / total 2.143s；case/whole 120/120；avail ≥16.8GB；orphans=[]。

### 2.4 URSL（U2–U12 静态/live 分拆）

- **已做**：U1–U12 状态矩阵、P1–P5 / P2a / P2b / P2c / P3.2 / P4 / P5 缺口、static/live/human 三清单、公开契约只读交叉核对。
- **分布**：已闭合 **0**；未闭合 **11（U2–U12）**；当前不可判定 **1（U1：V-URSL-1 note 已记批准 vs checklist §6.1 仍待呈递）**。
- **关键缺口**：P1 G1–G10 未过 GN-004 T2；P2a-2 未开工；P2b session 腿未接真实 F28（诚实 partial）；P2c-2 未开工且桥无 `/undo`、`/recovery` → live `BLOCKED(no_bridge_route)`；P4.2 public 11 文件在盘但与四锚「未触发/未开始」冲突 → **当前不可判定**（不宣称完成）；P5 全部未开工。
- **static-doable（7）**：契约校验器、W4 静态检查、GN-004 台账校验、P4.1 DTO 对齐、P3.2 自检、本叶静态清点等。
- **需 live（8）**：真机 undo/MDLT、双腿 revert、OUT_OF_SCOPE、认知 supersede、redo/compact/fork/terminal、GC 后 redo、跨会话 capability、产品 UI DR。资源窗：单 offset、avail ≥6144MB、RSS<1GB、case≤120s/whole≤300s。
- **需人类（10）**：V-URSL-1、V-URSL-2/P4.2、H-1/H-3/H-4/H-5/H-6、V-URSL-4、G2 closeout、GN-004 终审。
- **证据**：`test_reports/ursl/static_split_20261110/{REPORT.md,u1_u12_matrix.json,wp_gap.json,static_inventory.py,f40_static_inventory_120/}`。
- **wall**：adapter PASS 1/1，wall **0.544s**，whole 0.557s；另一次 `--whole-timeout-s 300` 被审批门 `BLOCKED`（未 spawn），证据保留。

### 2.5 f36 W7（只做文书/证据整理）

- **已做**：W7 四要件 + package 覆盖性静态核对；变更档完整性核对；回滚快照时效性核对；W1-β 登记核对。
- **缺口**：**4 项要件缺口** = R1 锚点登记未完成 / R3 回滚快照部分达成（post 仅 manifest，6/10 现盘漂移）/ R4 W1-β 侧登记未落 / X W6-R、W4-P3 证据未回写四锚；另 **package 覆盖性缺口**（`s_b4_w7_package` 6 处过时）。
- **已达成**：R2 变更档 4 件齐备。
- **三值**：f36 = **未闭合**；W6 live = 当前不可判定；f36 final / GN-004 = **人类/后续**。
- **需人类**：C-f36-1 最终批准、GN-004 T3、W7 回写四锚/current-note（主线程）。
- **证据**：`test_reports/f36/w7_static_20261110/{REPORT.md,w7_requirements.json,w7_static_check.py,runs2/}`。
- **wall**：adapter PASS 0.549s / whole 0.565s。

### 2.6 f31 CP6（静态清单）

- **已做**：「剩余 59」账本复算 + 现盘核验；CP6 材料缺口 G1–G5 状态；提交前静态 checklist。
- **计数**：账本 **59 = 54 核侧 + 5 渲染侧**；四类 **真问题 1（B-091）/ 历史残留 56 / 重复过期 2 / 需架构裁决 0**；已消解 8（SD-1=A）。
- **现盘漂移**：**58 项在盘**；**P1-B-082（`pages/settings/SkillsSettings/`）已不存在且无删除登记** → 须主线程确认归因（空目录挥发 / 未留痕删除 / 他批清理），不得静默按 59 计数。
- **B-091**：`CodeToolsService.ts` 仍在盘（claude 命中 33 cs / 44 ci；`async run(` L950 红线未触）；UI 面已消解。
- **CP6 G1–G5**：G1 未闭合（人类显式接受待办）；G2 核侧 53 项待无动作接受；G3 执行批 5 项未按授权执行（B-082 消失未留痕）；G4 B-091 未显式终裁；G5 机器面大部分已执行，四锚/CP6 未回写。**「接受 ≠ 闭合」「审计闭合 ≠ f31 闭合」**。
- **三值**：f31 审计闭合；CP6 = **未闭合**；剩余 59/58 = **未闭合**。
- **需人类**：G1 剩余项接受、G2 53 项接受、G4 B-091 残余、G5 R1–R8 与 R1 接受、B-082 归因、G3 四项执行授权。
- **证据**：`test_reports/f31/cp6_static_20261110/{REPORT.md,recount59.json,cp6_checklist.json,recount59.py,runs2/}`。
- **wall**：adapter PASS 6.137s / whole 6.161s。

---

## 三、跨支线重要发现（供主线程）

1. **f24 `chains` 已陈旧**：2026-11-07 的 65/136 链值（17/3/7/23/4/11）与最新真实执行面差 **28 条**；后续任何复算必须用 `b2_run_20261108_brief §5.1` + shardlive deltas，不得直接采信 `chains.six_value`。
2. **f38 文档仍有 18.55% 口径冲突**：`06:1874` vs `06:2807`；`22` 报告过时；`spec.md:637` 与 `spec.md:654` 存在「要求复现 vs 接受未复现」张力 → 需人类裁定后统一文档。
3. **f29 索引体量激增但非缺陷**：raw 从 1163 → 29034（11-09/11-10 占绝大多数），parent 从 0 → 1373，与 G1 落地及冷启动差集回填一致；但 `未命名` 仍 1211，需人类定 FC8 历史行口径。
4. **URSL P4.2 台账与实物冲突**：`public/schema/undo/` 11 文件在盘且 CHANGELOG 自述已批准，但四锚仍记「未开始/未触发」→ 当前不可判定，禁止写成完成；`recovery_receipt.sa` 描述亦需 s0601 PATCH。
5. **f31 B-082 无留痕消失**：账本 59 vs 现盘 58；此漂移影响 CP6 G1/G3 计数，须主线程确认归因。
6. **f36 W7 不能代签**：文书缺口可继续静态补，但 C-f36-4/current-note 回写归主线程；final/GN-004 归人类/后续。

---

## 四、调度结论（下一轮）

- **可继续静态、无需 live**：f24 的 13 条 static-doable；f38 文档口径统一（除需人类裁决项）；f29 索引历史行口径材料；URSL 的 7 个既有静态脚本复核；f36 W7 文书补全（除 current-note 回写）；f31 CP6 材料整理。
- **必须等资源窗 / live**：f24 的 32 条（D10 重跑尤其需桥受控重启协同）；f38 O-3 30 + D-11 harness；f29 三轨迹命名；URSL 8 项真机；f36 W6 live。
- **必须等人类**：f24 14 项；f38 10 项（含 550k / V1 / D-09 口径）；f29 H1–H3；URSL V-URSL-1/2/4 等；f36 C-f36-1/GN-004；f31 G1–G5 接受与 B-082 归因。
- **F701 让路**：本 lane 全程未占测量窗口、未启 dev。若 F701 需要资源，立即停止静态批并让路。

**本 lane 三值 = 未闭合（静态证据已交付，无任何支线闭合声明）。**
