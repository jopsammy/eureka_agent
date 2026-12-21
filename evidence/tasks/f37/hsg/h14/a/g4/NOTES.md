# H-14a · G4 组盘点（12 task）· 只读盘点记录

> 组：G4（f27–f37-homura-s-gun）｜范围：`.trae/specs/**` 只读｜写面：`test_reports/f37/hsg/h14/a/g4/**`
> 本文件不生成正式 claim，不宣称任何 task / H-14 / F37 闭合。

## 一、逐 task 摘要（slug | status_raw | authority | feasibility | 关键 open item）

| # | slug | status_raw | authority | feasibility | 关键 open item |
|---|---|---|---|---|---|
| 1 | f27-agent-cluster-tree | 状态 = 未闭合（R1~R5 未启动） | gn004 | evidence | CP-V [V] / CP5 人类坐签 / CP6 均未闭合（checklist.md:84-86） |
| 2 | f28-capability-fusion | 未闭合（WP0~WP7 全部未开始） | gn004 | evidence | CP1~CP6 未闭合（checklist.md:65-70） |
| 3 | f29-runtime-config | 四锚 = 未闭合（11 工作包均未开始） | gn004 | evidence | CP0b V2 核授权 / CP4 V2b 冻结未闭合（checklist.md:59,64） |
| 4 | f30-brand-presentation | H1 终裁 2026-10-21：f30 已闭合（人类批准） | human | closure | 残余 ⑨ 另批 / ⑪ f26 W2 / V1–V3 未启动（checklist.md:124） |
| 5 | f31-architecture-audit | 已闭合（审计范围；2026-10-21 人类终裁） | human+gn004 | closure | 执行期清理 / D3 agent 行·UI 门 / P1 67 项（checklist.md:124） |
| 6 | f32-guidance-reconciliation | 已闭合（2026-10-18 人类批准「批准F32闭合」） | human+gn004 | closure | R-09 / U5 inline 偏差 / U8 随闭合收口（closure.md:131） |
| 7 | f33-cherry-skill-harvest | 已闭合（H1 人类 2026-10-21 批准） | human+gn004 | closure | T-B4 产品面孤儿 / D1 / D2 / D7 待后续批（tasks.md:42） |
| 8 | f34-subagent-hang-guard | CP-f34-final W1-β 联合收口 未闭合 | human+gn004 | evidence | CP-f34-2 双通道未闭合；D-U1/U3/U4/U10（checklist.md:35-37；note.md:310） |
| 9 | f35-ux-soundscape | 三值总标：未闭合（设计面已闭合；裁决面未裁） | none | evidence | D1–D5 待裁 + 四锚不齐（note.md:13） |
| 10 | f36-kernel-independence | W6 集成 / W7 收口未完成，f36 未闭合 | human+gn004 | evidence | CP-f36-0 未闭合；W6/W7 未完（checklist.md:109；spec.md:7） |
| 11 | f37-b7-reconcile-overhaul | 已批准基线 v1.2 + 实施进行中…B7 未闭合、CH-1 awaiting_human | human+gn004 | evidence | CH-1 awaiting_human；C-f37-9/10 未闭合（checklist.md:28,315,316） |
| 12 | f37-homura-s-gun | W1–W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受；W6 P0 验证通过；F37 未最终闭合 | human+gn004 | evidence | H2 最终签收未发生；C-HSG-6/10/12/16/21 未闭合（checklist.md:32-52） |

## 二、本节统计

- **覆盖**：12/12（清单顺序逐字一致，无遗漏、无多余）。
- **四锚（spec+topology+tasks+checklist）完整数**：**10/12**。
- **缺 topology**：**2** → `f33-cherry-skill-harvest`、`f35-ux-soundscape`。
- **缺 checklist**：**1** → `f35-ux-soundscape`。
- **缺 note.md**：**2** → `f37-b7-reconcile-overhaul`、`f37-homura-s-gun`。
- **有 ledger/ 目录**：5 → f27、f31、f32、f34、f36。
- **craft_candidates.md**：**0/12**（全部不存在）。

### status_raw 值分布

| 类别 | 数量 | slug |
|---|---|---|
| 明确「已闭合」 | 4 | f30、f31、f32、f33 |
| 明确「未闭合」 | 7 | f27、f28、f29、f34、f35、f36、f37-b7-reconcile-overhaul |
| 波次闭合 + 「未最终闭合」并存 | 1 | f37-homura-s-gun |

### authority 分布

| 值 | 数量 | slug |
|---|---|---|
| human | 1 | f30 |
| gn004 | 3 | f27、f28、f29 |
| human+gn004 | 7 | f31、f32、f33、f34、f36、f37-b7、f37-hsg |
| none | 1 | f35 |
| unknown | 0 | — |

### feasibility 分布

| 值 | 数量 | slug |
|---|---|---|
| closure | 4 | f30、f31、f32、f33 |
| craft | 0 | — |
| evidence | 8 | f27、f28、f29、f34、f35、f36、f37-b7、f37-hsg |
| unmappable | 0 | — |

### 不可判定清单

- **unmappable = 0**；status_raw = unknown 的 task = 0（12 个全部找到显式状态原文）。
- 但存在 2 个**限定口径**需下游注意（非 unknown）：f31「已闭合（**审计范围**）」，f37-hsg「W1–W4 已闭合…**F37 未最终闭合**」。

## 三、风险 / 异常

1. **f37-homura-s-gun 无 note.md、无 ledger/ 目录**（文件系统事实）：其 W1–W5 波次状态与 G-HSG 审查记录**全部内联在 `tasks.md` §10–§16 与 `checklist.md`**，与任务书预期「有大量 ledger/wave 状态」不一致——盘点按实际文件系统登记，未假定 ledger 存在。
2. **f37-homura-s-gun 存在并存状态**：`spec.md:3` / `tasks.md:20-21` 同时给出「W1–W4 已闭合（CAUTION-PASS）· W5 机器闭环 + T3 接受（警示放行）· W6 P0 验证通过」与「F37 未最终闭合」，`checklist.md:20` 另写「C-HSG 最终闭合仍待人类签收」。两段均已原文照录，未合并、未择一。
3. **f37-b7-reconcile-overhaul 为 predecessor（冻结）**：`spec.md:3` 原文「本目录已冻结为 predecessor；活跃计划 = f37-homura-s-gun…本文件仅作历史基线，不再新增 W1–W7 工作」。盘点未自行判定哪一个生效；其 `B7 未闭合` / `CH-1 awaiting_human` 仍需按原文保留。
4. **f35 四锚不齐属自陈事实**：`note.md:13` ⑤ 原文「f35 四锚不齐（缺 topology.md / checklist.md）」，与文件系统一致。
5. **f30 权威记 human 而非 human+gn004**：`note.md:186` 原文「闭合方式 = 人类终裁；GN-004 T3 未在本批执行」——无 GN-004 审查结论参与该闭合，故不升格。
6. **f31 为限定范围闭合**：`note.md:47` 原文「已闭合（**审计范围**；2026-10-21 人类终裁）」，残余项明确「不并入审计闭合」（checklist.md:124）；下游不得把「审计范围闭合」读成「全部残余清空」。
7. **f27 / f28 / f29 仅有 GN-004 警示放行**：人类动作原文只涉及 V10.3 冻结 / V2 授权类，未出现「批准闭合」，故 authority 记 gn004。
8. **机器测试全绿未被当作 human**：f27（27/27 绿）、f34（166 passed 等）、f37-hsg（A 67/67、B 22/22）等证据仅入 closure_evidence，不影响 authority 判定；f37-hsg 的 human 依据是 `tasks.md:75`「人类门 H1 已于 2026-10-30 批准」。
9. **tools 控制台编码**：PowerShell `Get-Content` 读中文会乱码，本次盘点全部经 Read/Grep/Glob 读取；JSON 校验改用 `[System.IO.File]::ReadAllText(..., UTF8)` + `ConvertFrom-Json`（默认 `Get-Content -Raw` 会按 ANSI 解码而误报 JSON 无效）。
10. **documents_refs 打点口径**：仅挂文件名 token 命中并确认内容涉及该 task 的 `.trae/documents/**`；f28 / f29 无命中文件，登记为空数组（非「文档不存在」的判定，仅为「无按 task token 命中的明确相关档」）。

## 四、自查记录

- `inventory.json` 解析：12 个对象，逐对象 `anchors` 7 键、`source_refs` / `documents_refs` / `closure_evidence` / `open_items` 计数已打印核对。
- 12 个 slug 与任务清单逐字一致（顺序相同）。
- 行号复核（Read/Grep 实读，非推断）示例：
  - `f27/spec.md:145` = 「(2) 交接状态：**f27 四锚 + note 已落盘**…**状态 = 未闭合**（**GN-004 T1 已执行 = 警示放行**…）」——命中。
  - `f35/note.md:5` = 「**三值总标**：**未闭合**（设计面已闭合；验证面未闭合；裁决面未裁）。」——命中。
  - `f37-homura-s-gun/tasks.md:20-21` = W1–W4 已闭合（CAUTION-PASS）／W5 机器闭环 + T3 接受；H-14 已登记、未启动；F37 未最终闭合——命中。
