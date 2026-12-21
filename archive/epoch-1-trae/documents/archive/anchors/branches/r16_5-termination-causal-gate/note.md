---
task: r16_5-termination-causal-gate
type: note（跨断面交接）
created: "2026-11-19"
---

# R16.5 · note

## (1) 工程过程

1. 加载 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）→ 中层参考；加载 popper-sword → popper-sword-coding。
2. 读语义权威：`.trae/documents/20261119_模块0_R16_5终止因果门与基线校准指导.md` 全文（§0/§1/§2/§3/§7/§9/§10/§12 为重点）。
3. 读 STARTUP.md（共享核 prokaryon 23336 / 桥 8770 / offset 谱）、OFFSET_REGISTRY（67 已释放、f17 保留 1–10）、资源门（avail 15722.7MB）。
4. 建四锚：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`（本文件）。

## (2) 交接状态（三值）

| 项 | 状态 | 说明 |
|---|---|---|
| 四锚 | **已闭合** | 五件齐备；G1–G5 已记录 |
| N1 共享面启动 | **已闭合** | kernel 23336 pid 9568 / bridge 8770 pid 19076（guard 9248）；4096/23333 FREE；`r16_5/shared/owners.json` |
| N1 offset 领用 | **已闭合** | offset 68（5241/9401/23401），`OFFSET_REGISTRY` 已 append |
| N2 器械改造 | **已闭合** | `ses_e0f0cf186ffekJO2iEL3R8CRbd`；redfirst `all_ok=true`（原 5+5，C3 9 项）；pilot 3/3 valid；cleanup PASS；共享 owner 不变 |
| N3 臂可行性 | **已闭合** | `ses_e0f0cbd6bffegkd4ySvPm32XXM`；C1 `UNDECIDABLE(needs_main_process_write)`；C2 `UNDECIDABLE(needs_unauthorized_write)`（`useSubagentRunning.ts`/`AgentChat.tsx`）；C4 `REPLAYABLE_READONLY`（dual-source） |
| N4 采样 | **已闭合（C0 双池）** | `ses_e0eff7f9fffeqMTDbB3n3OVhBk`；clean 35/21、storm 33/22（`sentinel=false`）；cleanup PASS×2；共享 owner 不变 |
| N4e C4 replay | **已闭合** | `ses_e0ea70f3bffeOgitPJc4WrTAWV`；n=9/9 valid；`D_DOM_MO` p50 218.9（vs C0 197.1，+21.8）；排除事件词汇；redfirst 5R/6G |
| N5 交付 | **已闭合** | `ses_e0ea6eb6bffed2FIokjSqNM3Li`；BASELINE/CAUSAL/GATE/REPORT/LEDGER/实施记录；C4 段由中层回填 |
| N6 GN-004 | 待启动 | 独立观察（不作闭合前提） |

## 诊断草稿

### D-1 关键口径冲突与处置（须并入交付报告）

- 观察：指导书 §2.1 臂定义要求 clean=`EUREKA_F02R9B_INSTRUMENT=0`、storm=`1`；该 instrument 是**桥侧**语义（R15.5g 原文：bridge 臂差异）。若共享桥 8770 只读 attach，则**无法在不重启共享桥的前提下**按臂切换 instrument。
- 判定：**共享面（23336/8770）按人类授权启动并全程只读**；臂实验使用**专属 bridge + 隔离 kernel**（R15.5g 同法，per-arm 数据/truth DB/owner），以保证 clean/storm 口径与 owner 稳定性。
- 依据：指导书 §6 要求 owner 全程不变（共享核 owner 可能被 guardian 漂移）；R15.5g harness 以专属 8777/23339 + per-arm kernel-data 实现 clean=新 truth DB / storm=199 sessions。
- 风险：与「启动后只读 attach」字面不完全一致 → 已在报告 `human_decisions_required` 记录；不构成禁写违规（未改代码、未重启共享面）。

### D-2 待核事项

- C1 语义改动落在主进程（`EurekaAgentService.ts`/`ChildSessionCoordinator.ts` = 禁写）。若不存在既有 test-only 钩子 → C1 只能 `UNDECIDABLE`（不得越界）。
- C2 仅 module12 + 已授权 cherry 区段可加 default-OFF 开关；需未授权代码 → 降级 trace/static + `UNDECIDABLE`。

## 四锚已读

`spec.md` / `topology.md` / `tasks.md` / `checklist.md` — 原文已读（2026-11-19，本轮建立）。

## (3) 最终结果

### Q1 基线（可信，n≥21，C0 零改动）
- clean valid 21（attempted 35）：`D_total` p50 **481.8** / p95 877.5；`A_main` 114.6；`B_render` 369.3；`D_commit` 169.7；`D_DOM_MO` **197.1**（p95 259.4）；`D_DOM_paint` 421.8；`t_first_feedback_visible` p50 6.1（surface=stop_button）。
- storm valid 22（attempted 33）：`D_total` p50 **580.7**；`D_DOM_MO` **199.75**；`D_DOM_paint` 429.95；`post_idle` p50 66.0 / p95 77.8。
- 恒等式逐样本 `abs_err` 最大 **0.0ms**；clean 无双峰（19/21 在 158.9–226.5）；c08 非离群（含/不含 197.1/194.9）。
- 会话漂移：early 180.7 → mid 203.7 → late 203.1（+23ms 后持平）。

### Q2 归因
- `undecidable`。C1 `UNDECIDABLE(needs_main_process_write)`；C2 `UNDECIDABLE(needs_unauthorized_write)`。
- C4（n=9，非 paired）**排除终态事件词汇**：replay `D_DOM_MO` p50 218.9 ≈ C0 197.1（+21.8）且远高于 60ms。
- 余下嫌疑：renderer build/label、render boundary 扇出、measurement 构造——未分离。

### Q3 闸门
- `attribution=undecidable` / `gate=UNDECIDABLE`；`human_decisions_required` H-1…H-7（详见 `R16_5_GATE.json`）。
- R17 建议：先解 H-1/H-2，再做同栈 paired C0/C1/C2；否则只做 build/label 观测，不能回答 root-wake 因果。

### 写面核对
未写 `public/`、主进程、桥/核代码、`.trae/specs/**`（除本任务四锚）、`current-note.md`；产品默认值未变；共享面 owner 采样前后一致（23336=9568 / 8770=19076）。

### 残差（显式）
1. `commit_seq` / `runId` / `terminalId` / root-subtree commit 计数 = null（D-T2/无插桩），非 0。
2. storm 无「最终候选」臂（C2 UNDECIDABLE）→ H-6。
3. R16.5 clean 与 R15.5g clean 差异（197.1 vs 131.2）→ H-7。
4. C1/C2 未运行 → 因果门未开/未关。


## (4) N6 GN-004 独立观察（`ses_e0e8cab3effeoOoRe1FMmbInIZ`）—— SOFT_BLOCK

`review_verdict: SOFT_BLOCK`；无 HARD_BLOCK。三项 SOFT_BLOCK 与本轮处置：

| # | SOFT_BLOCK | 处置 |
|---|---|---|
| 1 | redfirst 未覆盖 notify / root-subtree commit / layout_hash / label_count 计数 → G-7 不应 PASS | 已改 G-7 = **PARTIAL**（保留原始 redfirst 证据，不补造） |
| 2 | 报告「未触碰共享核/桥」与实体矛盾（owners.json: reused=false / OFFSET_REGISTRY 明写 STARTED） | 已改 REPORT.md/.html 为「授权启动、其后只读；臂用 8778/23340」；H-8 记录 |
| 3 | `D_DOM_paint` 归属未自检（C0 421.8 vs C4 226.3） | 已登记 GATE `instrument_limits.D_DOM_paint`（D-T2/D-T4 候选）+ H-8；CAUSAL/实施记录同步标注 |

DEVIATION 中「已登记偏差」（commit_seq null / runId null / post_idle n=0 / C1/C2 UNDECIDABLE / C4 限定）经 GN-004 确认处理正确。
元数据缺陷（GATE generated_at 早于 C4 证据、实施记录残留 C4 pending、tasks 批次表未回填、offset 68 未释放）已修复（09:50–09:55）。

**纪律**：SOFT_BLOCK 原样保留于此，最终裁决归人类；本中层**不自判无效、不自宣闭合**。

