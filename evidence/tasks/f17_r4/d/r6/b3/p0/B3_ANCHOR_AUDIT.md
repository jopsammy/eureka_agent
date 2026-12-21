# B3_ANCHOR_AUDIT —— F17 R7-B3 实验链与记录审计报告

> **执行**：本会话（人类委托的 B3 锚点对齐 + 审计任务）；**日期**：2026-10-09。
> **范围**：`test_reports/f17_r4/d/r6/b3/**` 全部 B3 报告与 `runs/*` 证据 + `.trae/documents/` 下 B3 相关变更档 + 已更新的 F17 锚点（note/spec/checklist/tasks）+ `current-note.md` + `AGENTS.md`。
> **纪律**：只读审计 + 锚点/文档变更；**不动产品码**、**不改 `b3/p0/runs/`**、不 commit；GN-004 由主线程拉起，本执行体不自拉；**发现即列出，无法核验即标「当前不可判定」，不编造**。

---

## 一、审计对象清单

### 1.1 B3 报告（`test_reports/f17_r4/d/r6/b3/`）

| 件 | 位置 | 性质 |
|---|---|---|
| `B3P0_STATUS.md` | `b3/p0/` | B3-P0 主线程占用插桩实锤（已闭合） |
| `B3P0_RUNS_STATUS.md` | `b3/p0/` | B3 各 run 运行台账（136 行 seq） |
| `B3P1_DESIGN.md` | `b3/p0/` | B3-P1 刀口设计（§3ter~§3novies 逐段追加） |
| `B3P1_live.md` | `b3/p0/` | B3-P1 归因 live（枪1~4） |
| `B3P1_mount_virtualization.md` | `b3/p0/` | 挂载策略/虚拟化现状（只读） |
| `B3LOC_FINAL.md` | `b3/p0/` | 唤醒整片 App 壳触发点定位（已被后续推翻） |
| `B3ABL_FINAL.md` | `b3/p0/` | 消融刺探（第二枪 + 第三枪） |
| `B3P2_78MS.md` | **`b3/`（非 `b3/p0/`）** | B3-P2 单提交 78ms 终局归因 |
| `runs/B3R7_FINAL_DECOMP.json` | `b3/p0/runs/` | ③④⑤ 三份拆解汇总 |

### 1.2 变更档（`.trae/documents/`）

`20261008_模块0_F17R7状态道解耦立项.md`、`20261009_模块0_B3消融刺探门控.md`、`20261009_模块0_F17R7B3第三枪NotificationProvider消融.md`、`20261009_模块0_F17R7B3P2单提交归因与markdown消融.md`。

---

## 二、结论一致性审计（更正链是否自洽、被推翻结论是否原文保真）

B3 结论经历了**多次反转**，逐段追加、留原文，链条自洽。核对如下：

| 阶段 | 结论 | 状态 | 留痕一致性 |
|---|---|---|---|
| v1（st1b `main_self_top`） | markdown 为主因 | **推翻**（单位误读，µs 级） | `B3P1_DESIGN §3ter` 明列「v1 误判更正…原文保真留档」；`B3P0_STATUS §7` 同步 |
| v2（CPU Profiler 活跃窗） | 广泛 React 重渲染（measure dev 仪表 32.7%）；markdown 0.3% | 采信 | `§3ter` 表 + `B3P1_mount_virtualization §3.3` |
| B3-LOC（`B3LOC_FINAL`） | `Notifications` 为受害者；常驻 ~2Hz 整壳重渲基线；Dnd/Presence 为放大器 | **推翻**（基线 = `rendered` 假阳性；Dnd/Presence 非放大器） | `B3ABL_FINAL §1/§3/§附` + 第三枪 §③ 旁证更正，「§3septies 不成立」 |
| 六枪钉死（`§3quinquies`） | measure dev-only 放大器（22~37% 未塌）；markdown 排除；虚拟化排除；刀口 A | 采信（与 v2 一致） | `§3quinquies` 表 |
| 三份拆解（`§3octies` / `B3R7_FINAL_DECOMP`） | (b) 整壳基线 0.0% + (a) dev-measure ~20% + (c) 消息子树 ~80% | 采信（数值） | `B3ABL_FINAL` 第三枪 ④ + `B3R7_FINAL_DECOMP.json` |
| B3-P2（`B3P2_78MS`） | **(c)「消息子树渲染」之命名更正**：非消息块内容/子树，而是 `useDelegatedSubagentBlocks` 整表订阅广播引发的 `AgentChat`/`AgentSessionInputbar` 重渲 | **终局** | `B3P2_78MS §6` 明列「口径更正登记…原文保真保留；以本批为准」；`§3novies` 同步 |

**判定**：更正链**自洽**。被推翻的中间结论**均有原文保真保留 + 「已更正/被推翻」标注**（未见静默删除）。唯一**结构缺口**见发现 F-05（`B3LOC_FINAL.md` 自身未加推翻指针）。

---

## 三、关键数字可复算对照（数字 ↔ 证据出处）

| 数字（锚点/报告所用） | 出处（已实测核对） | 复算结论 |
|---|---|---|
| longtask **p50 121.0ms**（live 提交） | `_b3p0on_analysis.json` → `metrics.longtask.dur_p50=121.0`；`B3P0_STATUS §3` | ✅ 一致 |
| **139/139** 提交被 longtask 覆盖 | `_b3p0on_analysis.json` → `n_uob=139`、`over_uob_n=139` | ✅ 一致 |
| 跨-uob **127.0** vs 无-uob **8.1ms** | 同上 → `raf_gap_with_uob.p50=127.0` / `raf_gap_without_uob.p50=8.1` | ✅ 一致 |
| 同步派发 **4.0ms** | 同上 → `uob_sync_ms.p50=4.0` | ✅ 一致 |
| 一次提交 **98.1ms mean / 93.0 p50** | `runs/B3R7_FINAL_DECOMP.json` → `decomp_base.synth_per_commit_lt_ms_measureON=98.1`、`synth_p50_base=93.0` | ✅ 一致 |
| 三份拆解 **(b)0.0 / (a)19.8 / (c)78.3ms（0%/20%/80%）** | 同上 `decomp_base.b_*=0.0 / a_measure_delta_mean_ms=19.8 / c_message_subtree_ms=78.3` | ✅ 一致 |
| dev 仪表 **32.7%** | `runs/B3ATTR2`（见 `B3P1_DESIGN §3ter`、`B3P1_mount_virtualization §3.3`=32.69%） | ✅ 一致 |
| markdown **0.3% / 0.15%** | `§3ter`（0.30%）/ `B3P1_live §2`（0.15%）、`§3quinquies` 枪3 | ✅ 一致（同量级） |
| measure 计数 **246,033 / uob 375 ≈ 656/提交** | `B3P1_live §1`（`analysis_measure_count.json`） | ✅ 一致 |
| 剂量-响应 **67–76ms 持平**（L 500→12000 × plain/md） | `runs/B3P2A/p2/b3p2_dose.json`：plain lt_max {73,74,71,75}、md {75,74,76,67} | ✅ 一致（**固定、非线性**） |
| 消融 root_ms **40.7~49.0 → 1.1~1.5ms（~30×）** | `runs/B3P2A/p2/gate_delsub.json`：BASE-TGT {49,40.7,40.4}、DELSUB-TGT {1.1,1.5,1.4}、`delsub_hits=12` | ✅ 一致 |
| 孤儿块 = 目标块同值 | `gate_delsub.json` BASE-ORP 39.0 / DELSUB-ORP 1.4；`b3_orphan_probe` | ✅ 一致 |
| **hits**：dnd=8 / presence=10 | `runs/B3ABL6c/b3abl_summary.json` `_abl_before.A.hits.dnd=8`、`_abl_after.B.hits.presence=10` | ✅ 一致 |
| **hits**：mdstub=26 / delsub=12 | `runs/B3P2A/p2/b3p2_abl.json`（mdstub hits=26）/ `gate_delsub.json`（12） | ✅ 一致 |
| 快照 SHA256：Markdown p2bak `1B83061C…`、NotificationProvider 改前 `BB72A4FF…` / 改后 `C9169D06…` | 实测 `Get-FileHash` | ✅ 一致 |
| 消费者落点 `AgentChat.tsx:175` / `AgentSessionInputbar.tsx:386` / `useDelegatedSessions.ts:107` | 实测三文件 grep：`useDelegatedSubagentBlocks(...)` 分别在第 175/386/107 行 | ✅ 一致 |

**判定**：**核心数字全部可在对应 `runs/*` 复算，无编造**。

---

## 四、命名 / 元数据审计（rules-6）

变更档均具备 frontmatter（timestamp/issue_id/status/related_files/affected_modules）+ 四章结构 + status。**但发现以下不一致**：

- **F-01【重复 issue_id】**：`20261009_模块0_B3消融刺探门控.md` 与 `20261009_模块0_F17R7B3P2单提交归因与markdown消融.md` **同为** `issue_id: 模块0-20261009-03`。→ 违反「同日序号唯一」。（`20261009_模块0_F17R7B3第三枪…` = `-04`，正常。）
- **F-02【时间戳疑不一致】**：`20261009_模块0_F17R7B3P2单提交归因与markdown消融.md` frontmatter `timestamp: 2026-10-09 05:30:00`；但其记录的 `B3P2A` run 实测发生于 `17:10:03~17:14:46`（`B3P0_RUNS_STATUS.md`）、文件 mtime `17:22`，且其「结果（最终）」段引用了 B3P2A 产物。→ **疑似时间戳与实测不符**；原因**当前不可判定**（不编造）。
- **F-07【变更档自相矛盾】**：同为 `20261009_模块0_F17R7B3P2…` 档：首行/§二称产品码改动「**仅一处**运行期门控」；§三却列 **3 处**（`Markdown.tsx` + `AgentSessionMessages.tsx` + `useDelegatedSubagentBlocks.ts`），且 `B3P2_78MS.md §8` 亦作「产品码（**3 处**）」。→ 首行「仅一处」应为「3 处」。

---

## 五、器械自检 / 门控一致性审计

- 门控变量（实测源码）与报告一致：`__b3_ablate_dnd`→`__b3_abl_hit_dnd`（`Sortable.tsx`）、`__b3_ablate_presence`→`..._presence`（`Blocks/index.tsx`）、`__b3_ablate_notif`→`..._notif`（`NotificationProvider.tsx`）、`__b3_ablate_mdstub`→`..._mdstub`（`Markdown.tsx`）、`__b3_ablate_asmsg`→`..._asmsg`（`AgentSessionMessages.tsx`）、`__b3_ablate_delsub`→`..._delsub`（`useDelegatedSubagentBlocks.ts`）。
- **hits 记载与门控代码一致**（见三、数字表）；idle vs synth 区分力正控、`_stub_marker=1`、`mdstub hits=26 却无效应` 等器械自检项在各档均如实登记。
- **dead-round / env 失败如实登记**：`B3P2A` = `DEAD_ROUND`（deltas=0，`analysis_B3P2A.json`）与报告 `B3P2_78MS §9-5` 一致；`B3P1_live §5` 列 9 条 env 失败（`ENV-UNOBSERVABLE`/`runtime-timeout`/`Renderer crashed`）——**均标「非产品判定」**，无粉饰。
- **器械缺陷如实登记**：`B3_LOC_HOOK` 对 bail-out fiber 假阳性（`render_list/rendered`）、measure 消融桩「未 `Page.enable` + 跨会话隔离」曾未生效——均在 `B3ABL_FINAL §1` / `B3P1_live §3.2` 登记。
- **§4.16 v32（单次测试 ≤5min）自报违规**：明确 **2 处**——`B3ABL5` 首跑 4 轮 ~10min（`B3ABL_FINAL §6-5` + 门控变更档 §5.4）、`B3R7ABL2` = 306s（`B3ABL_FINAL` 第三枪 §3/§7、`第三枪` 变更档 §5-3）。**另**：`B3P1_live` 若干轮 `runtime-timeout`（boot >480s）壁钟亦 >5min，但性质 = env 失败（未完成测试），登记口径（是否计入 v32）**当前不可判定**，待主线程确认。

---

## 六、发现清单（问题 → 处置）

| # | 发现 | 类型 | 处置（本次） |
|---|---|---|---|
| **F-01** | `模块0-20261009-03` 重复 issue_id（门控档 + B3P2 档） | rules-6 元数据矛盾 | **登记**（建议主线程改 B3P2 档为 `-05` 或更合适序号；未擅自改他人变更档） |
| **F-02** | B3P2 档时间戳 `05:30` 与实测 `17:10~17:22` 不符 | 元数据疑不一致 | **登记**；原因当前不可判定（待核实） |
| **F-03** | `B3P2_78MS.md` 引 `useDelegatedSubagentBlocks.ts:24` 为订阅点；实测当前**门控占 `:24-31`、selector 在 `:32-35`**（任务给定亦 `:32-35`） | 行号漂移 | 已在锚点采用准确值 **`:32-35`**；报告旧值原样保留，登记更正 |
| **F-04** | 任务指 `b3/p0/B3P2_78MS.md`；实际落 **`b3/B3P2_78MS.md`** | 路径差异 | 登记（非缺陷；引用以实际为准） |
| **F-05** | `B3LOC_FINAL.md` 自身未加「已被后续推翻」指针（其「常驻整壳重渲基线」结论已废） | 文档风险 | 登记；建议后续给该档加眉标（本次不改证据域文件——遵守「不改 `b3/p0/runs`」及证据域边界；note/本审计已集中登记推翻关系） |
| **F-06** | B3 各报告/变更档**均未记录 task_id**（`grep ses_` 零命中）；执行主体自称「B3 主会话/子会话」 | rules-0 §四-11 / rules-7 台账缺口 | tasks 台账 `actual_agent_id` 登记为「缺失（未见 task_id）→ **当前不可判定**」 |
| **F-07** | B3P2 变更档首行「仅一处」vs §三/报告「3 处」 | 内部矛盾 | 登记（建议改为「3 处」） |
| **F-08** | 「B3-P2」命名二义：spec 批次定义 = **实施主刀**；`B3P2_78MS.md` = **单提交 78ms 归因批** | 口径歧义 | 已在 spec §15.5 末尾加「命名口径登记」区分 |

---

## 七、未决 / 「当前不可判定」

1. **F-02 时间戳成因**：当前不可判定（缺 B3P2 档的创建/修改历史；不编造）。
2. **F-06 task_id**：B3 全链未见 task_id → 台账 ID **当前不可判定**（「缺失」）。
3. **~40ms 在 `AgentChat` vs `AgentSessionInputbar` 的精确归属**：`B3P2_78MS §9-2` 自标「待一枪」（门控同时停二者，未再细分）——**未闭合**。
4. **live 真值 78ms 与合成 40ms 的差额**：`B3P2_78MS §9-3` 自标「当前不可判定（env）」（死轮 + 后段 rAF 退化）。
5. **`useDelegatedSessions`→`Sessions` 侧未单独测量**：`§9-4` 自标（并入 delsU 门控坍塌）。
6. **§4.16 v32 对 env 超时轮的口径**：是否计入违规当前不可判定（见五）。
7. **F-03/F-05/F-07 的实际更正**：本次仅登记（未改他人变更档/证据域文件），交由主线程按其留痕流程处置。

---

## 八、3 天实验链是否自洽 —— 总判定

**自洽。** 依据：

1. **时间线连续**：2026-10-08（B3-P0 插桩实锤 → B3-P1 live/静态六枪）→ 2026-10-09 凌晨（B3-LOC → B3-ABL 两枪 → 三份拆解）→ 2026-10-09 下午（B3-P2 单提交归因）——`B3P0_RUNS_STATUS.md` 136 行 seq 与各报告时间戳可对齐。
2. **更正链完整且原文保真**：markdown（推翻）/ 整壳基线（推翻）/ Dnd-Presence（推翻）/ NotificationProvider·黑盒·定时器（否证）/ 「消息子树」命名（更正）——每步留旧表述 + 更正登记，无静默删除。
3. **数字可复算**：第三节全部数字在 `runs/*` 有出处，无编造。
4. **hits / 门控 / dead-round / env / 器械缺陷 / §4.16 违规**：各处记载与代码、与证据一致，如实登记。
5. **锚点对齐后无矛盾**：F17 note/spec/checklist/tasks/current-note/AGENTS.md 六处 B3 三态（P0 闭合 / P1 定位钉死 / P2 根因+修复实施中）一致。

**残留（非自洽性缺陷，属登记/待办）**：F-01/F-02/F-03/F-05/F-06/F-07 六项登记 + 七节 3~7 项「未闭合/当前不可判定」（多由报告自身如实标注）。
