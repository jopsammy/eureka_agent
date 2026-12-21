# f24 · B-07a 残余：E2 / G2 结论（收口批）

> **日期**：2026-10-21｜**性质**：对 B-07a 两个残余项的正式登记（不冒充绿、不判产品红）。
> **证据来源**：`test_reports/f24/b4/live/{edge,golden}/**`（本批 Live 窗）；B-01 原案卷 `channelB/golden/g2_panel_finding.md`（只读）。

## 一、E2（风暴 lite）：保持 **当前不可判定**，机制特征化 + 第二手段已登记

**本批实测（Live）**

| 项 | 观测 | 证据 |
|---|---|---|
| M2（首条） | 核侧送达（hit=1，助手回显） | `live/edge/case_results.json` E2 |
| M3（1.59s 后第二条） | **未达核**（60s 轮询 hit=0）、未进 DOM、**草稿保留**于输入框 | 同上 |
| 空闲补发 | 同一草稿单次 Enter → M3 送达（hit=1，助手回显，done） | `live/edge/evidence/E2_resubmit_run1.json` |
| E3 召回 | 回复含 M2/M3 唯一载荷全串 → 证明 M3 内容已持久化/可召回 | `live/edge/evidence/E3_run1.json` |
| E2 verdict | **undecidable**（原判据要求风暴窗双送达；本批仍单侧缺失） | `live/edge/case_results.json` |

**机制特征化（描述性，非判据）**：快速二次注入落在前一回合生成窗内时，UI **未排队、未送达、未丢弃**（草稿保留）；空闲后重提交恢复正常。该行为可能是生成态既有设计，**不判产品红**。

**第二手段**：E2-resubmit（空闲补发送达）+ E3 有效召回（M2/M3 唯一载荷全串）→ 证明「M3 未丢失、仅风暴窗未送达」；作为 E2 的第二手段留痕，**不改变 E2 的 undecidable 三值**。

**转绿条件（未满足）**：需一次受控复跑证明「风暴窗内 M2/M3 双送达」；本批未设计/未执行该受控变体。若后续需要，可在 SI 私面用更宽 fire 间隔或显式排队观测复跑，仍须原判据 + 红先证。

## 二、G2（PinnedTodoPanel UI 环）：**待核**，不判产品红

**本批事实**

- 核侧 `todowrite` 正常：tool part 在场、todos=2、双 key 命中、first=in_progress；G2 verdict = PASS（核侧绿）。
- UI 环：PinnedTodoPanel **未挂载/未检出**（面板挂载点零子节点、h=0；body 无「个任务」标题；唯一 radius-17 元素是 inputbar 容器）。
- 本批未重跑 G2 DOM 深探（Live 窗已关闭）；沿用 B-01 `g2_panel_finding.md` 的只读深探结论。

**只读源码复核（本次）**

| 位置 | 现行代码 | 含义 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/store/messageBlock.ts:378` | `if (toolResponse?.tool?.name !== 'TodoWrite') return false` | 只认 PascalCase |
| `.../MessageAgentTools/index.tsx:246` | `if (tool?.name === AgentToolsType.TodoWrite)` | 只认 PascalCase |
| `.../MessageAgentTools/types.ts:12` | `TodoWrite = 'TodoWrite'` | 枚举值 PascalCase |
| 核侧 part | 工具名 = 小写 `todowrite`（B-01/B-07a 案卷） | 无 kernel→UI 归一化 |

**结论**：命中数 0 的**根因候选** = UI 判定 PascalCase `TodoWrite` 与核小写 `todowrite` 不一致 → `isTodoWriteBlock` 不识别 → 面板渲染 `null`，消息流落通用工具卡。按纪律：**只登记待核，不判产品红**；修复属产品 UI/契约面，建议走专项批（含 s0601 若涉契约）并由人类裁决。

**复算**：`python -X utf8 test_reports/f24/channelB/golden/diag_g2_panel.py`（只读 DOM 深探；需 dev 实例在位）。
