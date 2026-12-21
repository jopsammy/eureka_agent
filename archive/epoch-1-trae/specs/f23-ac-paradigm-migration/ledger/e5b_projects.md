# f23 E5b 立项：填空题通道修复（两项目）

> **依据（人类 2026-10-17 即时裁决，原文保真）**：「4c是不是指代没有'填空题'的问题没接通？如果是，立刻原地立项、委派。同理，裁决中心是不是有类似问题，并没有填空题（尤其是拒绝时）。如果是，同构」
> **结论**：两项均实证属实（下述）——**定金立项**。

## 项目 E5b-1：U6 决策 comment（填空/补充）穿透修复

**实证断点（三处消费端丢 comment）**：

| # | 位置 | 断点 |
|---|---|---|
| 1 | `U6QuestionCardList.tsx` L251-255 | `onSubmit` 只取 `selected_option`，comment 丢弃 |
| 2 | `useU6DecisionSubmit.ts` L22-29 | 签名无 comment；`markDecided` 的 `decision.comment: null` 硬编码 |
| 3 | `U6AdjudicationCenter.tsx` L655-663 | `onSubmit` 同上；`submitU6DecisionWithRetry` 的 `comment: null` 硬编码（**旧注释已登记"本批不改——未闭合项"**） |

注：`U6QuestionCard` 默认路径（V7d）已带 comment，但生产两挂载点全走 `onSubmit` 覆盖 → **实际链路 comment 仍断**（即"UI 有填空位、回传被丢"——正是人类所指"拒绝时没有填空"的系统侧真相）。

**目标**：裁决（含拒绝类选项）可附补充说明且穿透传递——渲染三消费端修复 + 主进程链（ipc/EurekaAgentService resolve 段→桥接 payload）comment 穿透核查（断则最小修）。
**验收**：组件级红先证→绿（comment 从输入到 submit 编排到 markDecided 全链带值）；主进程链 comment 达桥接层证据。

## 项目 E5b-2：4c —— 核原生 question 在 eureka 链路接通（呈现+填空+应答回传）

**实证现状**：核 question 可被调用（part `multiple:true` 实锤）；HTTP 列表 / DB / 外部 SSE 三面寻址不可得；`EurekaAgentService` 将 `question.v2.asked` 归 CONTROL_EVENT_TYPES——**不转 chunk**（观察通道）；即 eureka 会话内核原生 question = **无呈现、无回传**（含 `custom` 填空未接通——人类语义命中）。

**目标**：核原生 question（含 custom 填空）在 eureka 会话可获得呈现（路线待设计：A 同构 U6 卡 / B 转 chunk→核原生卡 / C 其他）+ 人类应答（含填空）回传核（reply 端点）。
**本轮**：**设计调研先行**（design-only，不写源文件）→ 设计文档 + 路线呈报（涉契约/schema/桥接协议变更 → 人类裁决点）。

## 执行纪律

- 先文档后代码（rules-6）；红先证；快照 `snapshots/E5b1_pre/`；串行协同：E5b-1 先行（渲染域小改），E5b-2 设计并行（只读）→ 实现待 E5b-1 落定后（避免 U6 卡文件域冲突）。
- 台账：`tasks.md` E5b 表。

## 执行记录

- 2026-10-17：**E5b-1 完成**（`ses_eb7e0ed7bffePcoh9F74KXiuLn`）——三消费端修复 + **主进程链新发现断点修复**（`EurekaAgentService` governance_submission 分支 body 修前丢 comment，已补 add-only 字段）；permission_ask 分支核查=已通（comment 达桥接 u6.resolve）。红先证（3+2 败）→绿（5+14）；回归 76+289 全绿；typecheck 0。**遗留**：桥接端 u6.resolve 唤醒 comment 仍取 rationale（"comment 优先"涉桥接语义——登记，随 E5b-2 实现批处置）。
- 2026-10-17：**E5b-2 设计完成**（`ses_eb7e0e6b7ffeynFQxm64LZc8Y8`）——文档 `ledger/e5b_4c_design.md`：requestID 确定答案（`data.id` 已可提取）；三面寻址归因（V1/V2 双服务并存 + 实例路由 + /api/event 死流）；**推荐 B1 路线**（工具块特判渲染 question → AskUserQuestionCard + callID→que 映射 + 桥接回传扩展；只动 U0 pyi add-only；与 U6 零冲突）；**8 分叉点呈裁**（D1 路线/D5 U0 契约 MINOR 回传载荷/D6 拒绝挂起语义 等）。
- 2026-10-17：**裁决**——D1=B1；D5=批准 U0 契约 MINOR（`string[][]`，add-only）；D6=拒绝+稍后双出口。
- 2026-10-17：**E5b-3 实现完成**（`ses_eb7bcac54fferrelDEuesrHET9`）——U0 桥接（`reply_question_answers`/`reject_question`；全形 `string[][]` 透传 + reject 路由）、主进程（`KernelQuestionRelay` callID→que/sid 映射 + `resolveKernelQuestionDecision`）、渲染层（question 特判卡 + 拒绝/稍后双出口 + i18n）。红先证（py 10 / 主进程 10 / 渲染 5 败）→绿；回归 81+299+495（4 存量红经字节级 A/B 证实改前同红）；**通道 B MDLT PASS 16/16**（callID↔part 等值钉死；**旧桥降维红参照 vs 新桥全形 `[["方案甲","方案乙"],["自定义补充"]]` 达核**；reject 404→200→dismissed）；DOM 环降级登记（CDP 不可达 + 主进程 bundle 需重启）。**契约 pyi：直写硬拒 → governance_submit（contract 型，`f23-e5b3-u0-question-reply-minor-20261017`）已上交 awaiting_human——拟改 @2.1.0 全文备于 `test_reports/f23/e5b3_pyi_proposed/`，待批准后由 Geass 落盘**。新发现登记：拒绝停止回合后首个后续 prompt 唤醒滞留 75s（内核侧，基线零改动范围外）；拒绝语义=回合停止+下轮续跑（已实证）。

## 移交登记（人类 2026-10-17 指示：「下个波次立支线合并支线一起修」）

- **移交项**：① 内核侧·拒绝后唤醒滞留（上记未确定项 2）；② U0 桥接·u6.resolve comment 优先（E5b-1 遗留）。→ **下波次立支线合并修复**；已登记 `current-note.md` 七字段④。
- 维持登记（不随波次）：未确定项 1（契约 pyi 待人类批准落盘）、3（拒绝语义沿用）、4（E5b-1 遗留中 E5b-3 已核对项）。
- 2026-10-17：**E5b-3 实现完成**（人类裁决 B1 + 批准 U0 契约 MINOR + 拒绝/稍后双出口）——U0 python（`reply_question_answers`/`reject_question` + 桥 reject 路由 + 全形 string[][] 透传）、主进程（callID→que relay + `kernelQuestion` IPC 分流）、渲染层（`question` 特判 → 核原生卡 + 双出口 + string[][] 载荷 + 工具组自动展开）全落地；红先证 10+10+5 败 → 绿 98+10+5；回归 81+299 全绿（python 全谱 495 passed + 4 存量红 A/B 证实改前同红）+ typecheck 0。**通道 B MDLT PASS**（核直连 API 级 16/16：旧桥降维红参照 `[["方案甲"]]` / 新桥全形 `[["方案甲","方案乙"],["自定义补充"]]` 达核 + reject 404→200→dismissed；DOM/UI 环 CDP 不可达降级登记；发现内核拒绝后唤醒滞留，登记）。**契约 pyi 2.0.0→2.1.0 上交 `awaiting_human`**（`f23-e5b3-u0-question-reply-minor-20261017`；拟改全文 `test_reports/f23/e5b3_pyi_proposed/`；待人类裁决 → Geass 落盘）。变更档：`.trae/documents/20261017_模块0_U0契约回传载荷扩展.md`；证据：`test_reports/f23/live/e5b3/MDLT_E5B3_REPORT.md` + `e5b3_*.log`；快照 `snapshots/E5b3_pre/`。
