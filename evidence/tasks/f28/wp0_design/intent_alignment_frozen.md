# f28 C1 · 用户意图对齐设计（冻结版，frozen 2026-11-04）

> **性质**：WP0 正式收口的**用户意图对齐设计冻结**。回答每项能力「摆在哪 / 怎么显示 / 触发什么」。
> **判据**：`.trae/specs/f28-capability-fusion/spec.md §三 f28-C1`；设计基线来自 `test_reports/f28/w0/f28_w0_interface_and_patch_drafts.md`（未重跑盘点，人类 2026-11-03 Q1-A）。
> **红线**：渲染层**不得自造**回滚/压缩/分叉逻辑（I5）；只做「能力 id → 桥端点」接线。非 eureka 会话保持 cherry 现状。
> **FROZEN 标记**：本文件内容自 `frozen 2026-11-04` 起为 C1 设计真相；实现偏离须走 f28 重开/追加批并更新本文件。

---

## 一、总体原则

1. **不是「两套按钮并列」**：eureka 新增项收在消息菜单末尾的 eureka 区段（divider 分隔），文案统一走 `messageMenubar.eureka.*` / `topics.eureka.*`；原生 cherry 项不复制、不改写。
2. **同一能力三处同源**：渲染层只发能力 id + target；桥层按 `CAPABILITY_ROUTES` 构造核请求；幂等键由机制层唯一派生。渲染层**不得**自行拼核路径（例外：fork 幂等请求头按已冻结格式附带，属同源校验材料）。
3. **可见性由能力语义决定**：`compact` 受 f26 档位门控（贤者档不渲染 + 桥 403 双保险）；`fork`/`revert` 常显（桥未配置时 disabled + toast，不静默消失）。
4. **状态呈现只读**：revert/fork 态来自会话投影/消息 metadata，渲染层不本地推断业务状态。

---

## 二、逐能力意图对齐（12 项）

### 2.1 `revert` — 回滚到此处

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | eureka 会话的 chatbox 消息菜单**末尾 eureka 区段**（`MessageMenubar.tsx:334-340`，divider 后第一项） |
| 怎么显示 | 文案 `messageMenubar.eureka.revert`（「回滚到此处」）；`data-eureka-capability="revert"` 机判锚；桥 baseURL 未配置时 `disabled`；成功后会话栏/agents 会话行显示 revert 态徽标（`topics.eureka.revertState`） |
| 触发什么 | `POST /api/session/:sid/revert` body `{messageID}`（桥 → 核 `POST /session/:sid/revert`）；成功后 `metadata.eurekaTopicState="revert"`（`useMessageOperations.ts:646-652`） |

### 2.2 `unrevert` — 恢复全部已回滚

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | **回滚态上下文动作**：会话栏/会话行 revert 徽标所在区段提供「恢复」；不新增独立菜单项 |
| 怎么显示 | 仅在 `data-eureka-topic-state="revert"` 时可见；文案走 `topics.eureka.*` 恢复语义；成功后徽标消失 |
| 触发什么 | `POST /api/session/:sid/unrevert`（无 body）；成功后清除全部 `metadata.eurekaTopicState`（`useMessageOperations.ts:608-620`） |
| 实现现状（登记） | 钩子已备（`useMessageOperations.ts:654-657`）；**UI 触发点尚未实现** → 归 C5 追加批，本叶不假装已实现 |

### 2.3 `compact` — 压缩对话

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | chatbox 消息菜单 eureka 区段（`MessageMenubar.tsx:342-352`），位于 revert 之后、fork 之前 |
| 怎么显示 | 文案 `messageMenubar.eureka.compact`；`data-eureka-capability="compact"`；**仅指挥档/狂奔档渲染**（`isCompactionMenuVisible(loadEurekaTier())`，与桥 403 双保险）；会话级能力，不要求消息上下文 |
| 触发什么 | `POST /api/session/:sid/summarize`（capability id = `compact`）；桥负责缺省模型解析（`u0_http_bridge.py:3592-3600`），核 `SummarizePayload` 强制 providerID/modelID；幂等键 = 内容边界键 `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`（排除 compaction 消息；空内容 `content-0-empty`） |

### 2.4 `fork` — 分叉会话

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | chatbox 消息菜单 eureka 区段（`MessageMenubar.tsx:353-359`） |
| 怎么显示 | 文案 `messageMenubar.eureka.fork`；`data-eureka-capability="fork"`；成功后会话栏/agents 行显示 fork 态徽标（`topics.eureka.forkState`） |
| 触发什么 | `POST /api/session/:sid/fork` body `{messageID}` + `X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key`；**同一消息重复点击 → 同一 child**（桥账本回放，`u0_capability_ledger.py:114-140`） |

### 2.5 `title.update` — 编辑会话/话题名

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | 会话栏右键菜单 `rename`（`Topics.tsx:290-309`） |
| 怎么显示 | cherry 原生 PromptPopup；**命名链由 f29 主导**，f28 只保证更新经 eureka 桥/核生效 |
| 触发什么 | `PATCH /api/session/:sid` body `{title}` → 核 `UpdatePayload.title`；成功后会话列表标题刷新 |

### 2.6 `session.delete` — 删除会话/话题

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | 会话栏右键菜单末位危险项 `delete`（`Topics.tsx:507-516`，仅 >1 个话题且未固定时出现） |
| 怎么显示 | cherry 原生危险样式；保留既有确认流程 |
| 触发什么 | `DELETE /api/session/:sid`；终态幂等（二次调用返回稳定「已不存在/成功」形状） |

### 2.7 `message.delete` — 删除消息

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | chatbox 消息操作按钮 `delete`（`MessageMenubar.tsx:1020-1035`；registry `messageMenubar.ts:14`） |
| 怎么显示 | cherry 原生删除按钮 + 确认；不改文案/不新增 eureka 锚 |
| 触发什么 | `DELETE /api/session/:sid/message/:mid`；语义 = 只删消息，不回滚文件变更 |

### 2.8 `part.delete` — 删除消息片段

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | cherry 原生片段编辑/删除路径（`MessageMenubar.tsx:3` DeleteIcon；编辑入口 `:367-373`） |
| 怎么显示 | 保持 cherry 原生；f28 **不自造新入口** |
| 触发什么 | `DELETE /api/session/:sid/message/:mid/part/:pid`（桥端点已备；当前 UI 走原生路径） |

### 2.9 `part.update` — 编辑输入/输出

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | chatbox 下拉 `edit`（`:367-373`）/ 消息按钮 `user-edit`（`:795`） |
| 怎么显示 | cherry 原生编辑器；f28 不改视觉 |
| 触发什么 | `PATCH /api/session/:sid/message/:mid/part/:pid`；键含 `contentHash`，重复提交同内容收敛 |

### 2.10 `regenerate` — 重新生成

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | chatbox 原生重生成按钮（user `:753` / assistant `:816`） |
| 怎么显示 | cherry 原生按钮；f28 **不新增**按钮、不改位置 |
| 触发什么 | 复用既有 prompt 通道 → U0 `send_prompt` → 核 `POST /session/:sid/prompt_async`；语义 = 新 assistant 回合，不是重复副作用；键属创造型（带 requestID） |

### 2.11 `branch` — 新分支（≠ 分叉会话）

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | chatbox 下拉 `new-branch`（`MessageMenubar.tsx:375-380`），保留 cherry 原生 |
| 怎么显示 | cherry 原生名称/图标；**不显示为 eureka 能力锚**（避免与 fork 混淆） |
| 触发什么 | cherry 原生 `EVENT_NAMES.NEW_BRANCH`（UI 内消息分支）；桥路由表 `reuse="fork"` 仅作形状参考，渲染层不接桥；幂等键 `cap.branch:*` **独立于** `cap.fork:*` |

### 2.12 `export` — 导出

| 维度 | 冻结设计 |
|---|---|
| 摆在哪 | chatbox 菜单 `export`（`:411-503`）与会话栏 `export`（`Topics.tsx:420-487`），保留 cherry 原生多格式 |
| 怎么显示 | cherry 原生二级菜单（image/markdown/word/notion/yuque/obsidian/joplin/siyuan） |
| 触发什么 | 本地导出/保存，无桥、无核；本地幂等（同内容重复导出不产生额外服务端副作用） |

---

## 三、out-of-scope 的意图处理（保留原生，不融汇）

> **口径（H1 同步，frozen 2026-11-04）**：C5 项集合以 `capability_matrix_frozen.md §四-2` 为唯一真相源；`f28_wiring=in` 与 `out(native)` 是**接线分类**，不是「是否在 C5 范围」。`w0` 旧矩阵与 `c45_20261104/item_sets.json` 的旧口径在本文件/冻结矩阵处**以冻结矩阵为准**。

### 3.1 C5 会话栏项（spec C5 原文 5 项逐项落位）

| spec C5 项 | capability id | cherry 落点 | f28_wiring | 意图处理 |
|---|---|---|---|---|
| 编辑话题名 | `title.update` | `rename` | **in** | 接桥 `PATCH /api/session/:sid`；命名链 f29 主导，f28 只接线/呈现 |
| 导出 | `export` | `export` | **in** | 保留 cherry 原生多格式导出；矩阵归口（无桥、本地幂等） |
| 重新生成话题名 | `title.autorename` | `auto-rename` | **out(native)** | 保留 cherry 原生；命名链 f29 主导，f28 不接桥 |
| 固定 | `topic.pin` | `pin` | **out(native)** | 保留原生 pin/unpin（本地 UI 状态） |
| 清除 | `topic.clear` | `clear-messages` | **out(native)** | 保留原生清除消息 |
| 删除话题（C5 证据项） | `session.delete` | `delete` | **in** | 接桥删除会话（危险项置底） |
| 回滚/分叉态（C5 证据项） | `revert.state` / `fork.state` | `data-eureka-topic-state` | **in** | 只读呈现（Topics + SessionItem 双面） |
| 编辑话题提示词（C5 证据项） | `topic.prompt.edit` | `topic-prompt` | **out(native)** | 保留原生；不在 spec 原文 5 项，显式 out |

### 3.2 非 C5 的 cherry 原生项（不在 C5 项集合）

| cherry 项 | 意图处理 |
|---|---|
| copy（消息/话题） | 保留 cherry 原生复制；不接 eureka 机制 |
| translate（翻译/复制/关闭） | 保留原生翻译浮层 |
| multi-select（多选） | 保留原生多选模式 |
| save / file / knowledge / notes | 保留原生保存/知识库 |
| topic-position / left / right / move | 保留原生 UI 位置/移动 |
| mention-model / useful / trace / inspect-data / more-menu | 保留原生辅助/可观测/调试项 |

> 以上 out 项**不是实现缺口**：它们按设计不进入 eureka 机制/桥；机判已逐 key 分类，未知 key = 0。C5 范围内的 `pin/clear/auto-rename/topic-prompt` 同样是 `out(native)`（保留原生），并由 §3.1 显式分类，不再出现「w0 说是 in、冻结矩阵说是 out、spec 又列范围」的三套口径。


---

## 四、冻结边界与后续

- **本文件冻结的是设计**：实际渲染/桥/核行为是否达成由 C4/C5/C3 判据各自闭合。
- **偏离纪律**：实现中若需改变「摆在哪 / 怎么显示 / 触发什么」，须先更新本文件（C1 重冻）并登记，不得静默漂移（spec §一 I5 / 红线 3）。
- **已知未实现**：`unrevert` UI 触发点（C5 追加批）；其余 11 项渲染落点均可在源码定位（见 `capability_matrix_frozen.md §二` 与 `matrix_exhaustive.json`）。
- **不与 f29 撞面**：`title.update` / `auto-rename` 的命名链归 f29；f28 只呈现/接线（spec I8 / C5）。

**frozen 2026-11-04** — f28 C1 叶（wp0_design）。
