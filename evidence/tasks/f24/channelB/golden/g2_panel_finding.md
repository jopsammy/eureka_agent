# G2（CS-03）UI 环深诊断：PinnedTodoPanel 未挂载（登记 + 结构性观察）

> 生成：2026-10-18（B-01 工作包 · 位于 `test_reports/f24/channelB/golden/`）
> 事实来源：`cases/g2.json`（案卷）· `cases/g2_dom.txt`（DOM 原文）· `diag_g2_panel.json`（DOM 深探）· cherry 源码直读（只读）
> 性质：**描述性观察**（非规范性判据）；G2 判决按 brief = 核侧通过即 PASS，UI 环登记「待核」，本文件只登记事实与可复核线索。

## 一、观察结论（机判事实）

| # | 事实 | 证据 |
|---|------|------|
| 1 | 核侧 todowrite 正常：tool part 在场、todos=2、双 key 命中、first=in_progress | `cases/g2.json` → `kernel_asserts` |
| 2 | **PinnedTodoPanel 未挂载**：面板挂载点（`div.mt-auto > NarrowLayout`）**零子节点、h=0** | CDP 深探（本文件 §二 probe）：`wrappers[0].kids[0] = {cls: "sc-iteveU jDowKu narrow-mode", h: 0, kids: []}` |
| 3 | body 全文本**无「个任务」字样**（面板标题签名，zh 文案 = `已完成 {{x}}/{{y}} 个任务`） | `diag_g2_panel.json` → `taskTitle: []` |
| 4 | 唯一 radius-17px 元素 = `inputbar-container`（输入栏本体），**非**面板容器 | `diag_g2_panel.json` → `r17[0].cls = "sc-dVqENa hQlxCh inputbar-container"` |
| 5 | todowrite 工具调用**在消息流中以通用工具卡呈现**（未按设计抑制）：DOM 文本含小写 `todowrite` 卡片（"todowrite / 工具 / 已完成"），另有"1 个工具调用 / 1 次思考"工具组 | `cases/g2_dom.txt` 文本行 |
| 6 | key 只经消息流在场（用户 prompt + assistant 文本 + 工具卡），非面板行 | `cases/g2.json` → `rings.D.key_dom_hits = {A:4, B:4}`；`todo_panel.pass1.panelKeyHits=false` |

## 二、结构性线索（源码直读，可复核；不作「缺陷」判定，供 B-06 / 映射表消费）

两条 UI 分支都要求 **PascalCase `TodoWrite`**，而核（opencode）工具名为 **小写 `todowrite`**；全仓未发现该名称的归一化映射：

1. **面板选择器**：`cherry-studio-v1.9/src/renderer/src/store/messageBlock.ts:378`
   `if (toolResponse?.tool?.name !== 'TodoWrite') return false`（`isTodoWriteBlock`）
   → 小写 `todowrite` 块不被识别 → `selectActiveTodoInfo` 返回 undefined → `PinnedTodoPanel` 渲染 `null`（组件 L52-54）。
2. **消息流抑制**：`.../MessageAgentTools/index.tsx:246`
   `if (tool?.name === AgentToolsType.TodoWrite) { return null }`；`AgentToolsType.TodoWrite = 'TodoWrite'`（`types.ts:12`）
   → 小写 `todowrite` 不命中 → 落入通用 `ToolContent` 卡片（与事实 #5 一致）。
3. **核侧名称来源**：核消息 part `tool: "todowrite"`（`cases/g2.json` → `kernel_asserts.tool_names = ["todowrite"]`；f13 case1 v3 同期记录同为 `['todowrite']`）；渲染层主进程映射（`EurekaAgentService.ts` `mapToolCall`）`toolName: asString(fieldOf(event,'tool'))` 直通，无大小写转换；全仓检索 `(?i)todowrite` 仅命中 UI 判定侧（`'TodoWrite'`）与 `ToolHeader` 展示标签，**无 kernel→UI 归一化代码**。

## 三、与 f13 时期「面板挂载」记录的关系（诚实性说明）

- f13 case1 v3（2026-09-23）记录 `A_panel_mounted: True`（`evidence/B3/case1_todo/v3_run1.json`），但其 `panel.head` 实为**消息流容器**文本（`eureka|09/23 14:28|1 个工具调用|...`）——该判据=「body 中出现任一 key 或 '个任务'的 <400 字元素」，**无法区分面板行与消息流复述**（弱判据，可能假阳性）。
- 因此**不能**据 f13 记录断言「当年面板挂载、今为回归」；本文件只登记当日实测事实（#2/#3/#4）。回归判定留待 B-06 / 专项案（可用本文件 §二 线索直接复现）。

## 四、复算命令

```powershell
# 1) 面板挂载点深探（零子节点即未挂载）
python test_reports/f24/channelB/golden/diag_g2_panel.py
# 2) 案卷（核侧断言 + D 环登记）
python -c "import json;d=json.load(open('test_reports/f24/channelB/golden/cases/g2.json',encoding='utf-8'));print(d['kernel_asserts']);print(d['rings']['D'])"
# 3) 源码判定行（只读）
#    messageBlock.ts:378 / MessageAgentTools/index.tsx:246 / types.ts:12
```
