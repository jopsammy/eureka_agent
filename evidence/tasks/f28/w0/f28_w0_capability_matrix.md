# f28 · WP0 准备证据：能力矩阵与融汇设计基线

- **批次**：S5 W0 解门批 · W0-MODE · f28 WP0（只读准备 / 离线设计）
- **时间**：2026-11-01（CST）
- **性质**：只读盘点 + 设计基线；**未写 `public/`、`modules/模块3`、`modules/模块0`、`opencode/`、cherry**
- **结论状态**：**未闭合**（WP0 设计基线；[V] V2 未拉起；触核/契约判定为“初步”，待 WP0 正式收口）
- **上游依据**：`f28-capability-fusion/spec.md` / `tasks.md` / `topology.md`；S5 `topology.md` §15.3（核 / U0 / madoka 令牌）；`20261101_模块0_S5全局拓扑调优提案.md` §六 D2/D3

---

## 一、盘点范围与判据

- **核能力来源**：`opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts`（路由声明）+ `opencode/packages/core/src/session/{revert,compaction}.ts`（语义）。
- **cherry 能力来源**：`cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx`、`pages/home/Tabs/components/Topics.tsx`。
- **桥现状**：`modules/模块0_核适配层/u0_http_bridge.py` 头部路由表（L12–L19）。
- **穷尽判据**：本支线范围 = 备忘点 17 明示的能力集（回滚 / 压缩 / 分叉 / 标题 / 删除 / 编辑 + chatbox 菜单 + 会话栏）。范围外能力**显式列“不在本支线”**，避免“多余”。

---

## 二、核能力盘点（in-scope）

> `session.ts` 路径前缀 `root = /session`（以核实现为准；桥对外统一 `/api/session`）。

| capability id | 核路由（方法 + path） | 语义 | 本支线 |
|---|---|---|---|
| `cap.revert` | `POST /session/:sessionID/revert` | 回滚到指定消息（撤销其后效果） | **in** |
| `cap.unrevert` | `POST /session/:sessionID/unrevert` | 恢复全部已回滚消息 | **in** |
| `cap.compact` | `POST /session/:sessionID/summarize` | AI 压缩/摘要，保留关键信息 | **in**（命名映射见 §五） |
| `cap.fork` | `POST /session/:sessionID/fork` | 在指定消息点分叉出新会话 | **in** |
| `cap.title.update` | `PATCH /session/:sessionID`（`UpdatePayload.title`） | 改会话标题 | **in** |
| `cap.session.delete` | `DELETE /session/:sessionID` | 删除会话及全部数据 | **in**（chatbox“删除聊天”） |
| `cap.message.delete` | `DELETE /session/:sessionID/message/:messageID` | 删除消息（不回滚文件变更） | **in** |
| `cap.part.delete` | `DELETE /session/:sessionID/message/:messageID/part/:partID` | 删除消息片段 | **in** |
| `cap.part.update` | `PATCH /session/:sessionID/message/:messageID/part/:partID` | 修改消息片段 | **in**（“修改输入/输出”） |
| — | `POST /session/:sessionID/share` / `DELETE …/share` | 分享/取消分享 | **out**（不在备忘点 17） |
| — | `POST /session/:sessionID/init` | 初始化 | **out** |
| — | `POST /session/:sessionID/shell` / `command` | shell/命令 | **out** |
| — | `POST /session/:sessionID/abort` / `terminate` | 中止/终止 | **out**（eureka 已另有 interrupt 通道） |

**初步触核判定**：本支线所需路由**均已存在于核**（`session.ts:111-127, 238-476`）。**初步倾向“经 U0 桥消费核既有路由，不需改核”** → `[V] V2` 可能记“不适用（设计不触核）”。**但**：该判定必须由 WP0 正式核对 payload 与 `SessionRevert`/`SessionCompaction` 语义后落盘；本批不代 WP0 收口，**不宣称已判定**。

---

## 三、cherry 能力盘点

### 3.1 chatbox 消息菜单（`MessageMenubar.tsx`）

| capability id | cherry 现有能力 | 现状位置（file:line 摘要） | eureka 现状 |
|---|---|---|---|
| `cap.copy` | 复制 | `MessageMenubar.tsx:3`（CopyIcon） | 原生可用 |
| `cap.message.delete` | 删除消息 | `:3`（DeleteIcon）、handlers `:161` | 原生可用；eureka 无治理语义接线 |
| `cap.part.update` | 编辑输入/输出 | `:3`（EditIcon）、`onEdit` `:230` | 原生可用 |
| `cap.regenerate` | 重新生成 | `:3`（RefreshIcon）、`regenerateAssistantMessage` `:163` | 原生可用 |
| `cap.branch` | 新分支 | `onNewBranch` `:216-218`（`EVENT_NAMES.NEW_BRANCH`） | 原生可用；**与核 fork 未打通** |
| `cap.export` | 导出（md/notion/yuque/joplin/siyuan/obsidian） | `:35-42` | 原生可用 |
| `cap.multiselect` | 多选 | `toggleMultiSelectMode` `:153` | 原生可用 |
| `cap.translate` | 翻译 | `:17,21,253-265` | 原生可用 |
| `cap.revert` | 回滚到消息 | **无** | **缺** |
| `cap.compact` | 压缩 | **无** | **缺** |
| `cap.fork` | 分叉 | **无**（只有 cherry new-branch） | **缺** |
| `cap.save` | 保存 | 由 export/save 现有路径承载 | 原生可用 |

### 3.2 会话栏（`Topics.tsx`）

| capability id | cherry 现有能力 | 现状位置（摘要） | eureka 现状 |
|---|---|---|---|
| `cap.title.autorename` | 自动重命名话题 | `:243-260`（auto-rename） | 原生可用 |
| `cap.title.update` | 编辑话题名 | `:272-286`（rename） | 原生可用；**命名链 f29 主导** |
| `cap.topic.prompt.edit` | 编辑话题提示词 | `:300-307` | 原生可用 |
| `cap.topic.pin` | 固定/取消固定 | `:320-323` | 原生可用 |
| `cap.topic.clear` | 清除消息 | `onClearMessages` `:144-147` | 原生可用 |
| `cap.session.delete` | 删除话题 | `onDeleteTopic` `:209` | 原生可用 |
| `cap.export` | 导出话题 | `:28-35` | 原生可用 |
| `cap.revert.state` | 回滚态呈现 | **无** | **缺** |
| `cap.fork.state` | 分叉态呈现 | **无** | **缺** |

> 结论：cherry 的能力大多**已存在**；f28 的价值不在“复制按钮”，而在**让 eureka 会话以 eureka 机制/桥为同源落点**，并补回滚/压缩/分叉及其状态呈现。

---

## 四、三处落点矩阵（mechanism / bridge / renderer）

> 幂等键是矩阵的一部分；矩阵是唯一真相源（I5）。下列为**设计基线**，WP0 正式收口时须逐项核对 payload 与语义。

| capability | 机制层 `modules/模块3` | 桥层 `modules/模块0_核适配层` | 渲染层 cherry | 幂等键（设计） |
|---|---|---|---|---|
| `cap.revert` | 定义 eureka 语义：回滚不改会话主权；幂等键派生 | `POST /api/session/:sid/revert` → 核 revert | 消息菜单“回滚到此处” | `cap.revert:{sid}:{messageID}:{partID?}` |
| `cap.unrevert` | 语义：恢复全部回滚 | `POST /api/session/:sid/unrevert` | 回滚态横幅“恢复” | `cap.unrevert:{sid}` |
| `cap.compact` | 语义：压缩点边界；与 f26 `self_compaction_gate` 对齐 | `POST /api/session/:sid/summarize` | 消息菜单/关键节点入口（受 f26 门控） | `cap.compact:{sid}:{boundaryMessageID}:{contentHash}` |
| `cap.fork` | 语义：分叉会话主权归属子会话；父子登记 | `POST /api/session/:sid/fork` | 消息菜单“分叉”；会话栏分叉态 | `cap.fork:{sid}:{messageID}:{requestID}` |
| `cap.title.update` | 语义：标题更新不触发会话重建 | `PATCH /api/session/:sid`（title） | 会话栏编辑标题（f29 命名链主导，f28 只呈现/接线） | `cap.title:{sid}:{normalizedTitle}` |
| `cap.session.delete` | 语义：终态删除；治理账本留痕 | `DELETE /api/session/:sid` | 消息/会话栏“删除聊天” | `cap.sdel:{sid}` |
| `cap.message.delete` | 语义：删消息不回滚文件 | `DELETE /api/session/:sid/message/:mid` | 消息菜单删除 | `cap.mdel:{sid}:{mid}` |
| `cap.part.delete` | 同上（片段级） | `DELETE …/message/:mid/part/:pid` | 片段编辑/删除 | `cap.pdel:{sid}:{mid}:{pid}` |
| `cap.part.update` | 语义：片段更新幂等（版本/hash） | `PATCH …/message/:mid/part/:pid` | 编辑输入/输出 | `cap.pupd:{sid}:{mid}:{pid}:{contentHash}` |
| `cap.regenerate` | 语义：重生成 = 新 assistant 回合，非重复副作用 | 复用既有 prompt/send 通道（是否新端点待 WP0） | 消息菜单重生成（保留 cherry 原生） | `cap.regen:{sid}:{messageID}:{attempt?}` |
| `cap.branch` | 语义：cherry new-branch vs 核 fork 的边界必须区分 | 若走核 fork 则复用 `cap.fork` 端点 | 新分支入口（保留 cherry 原生，接线到桥） | 同 `cap.fork`（若归并） |
| `cap.export` | 无（纯呈现/文件） | 无 | 保留 cherry 原生 | 无（本地幂等） |
| `cap.copy` / `cap.translate` / `cap.multiselect` | 无 | 无 | 保留 cherry 原生 | 无 |
| `cap.topic.pin` / `cap.topic.clear` | 无（会话栏本地） | 无 | 保留 cherry 原生 | 本地幂等 |

**关键设计裁决（建议，未定稿）**：

1. `cap.branch`（cherry new-branch）与 `cap.fork`（核 fork）**不是同一能力**：前者是 UI 内消息分支，后者是核会话分叉。WP0 必须明确二者关系，**禁止**把两个不同语义硬映射到同一幂等键。
2. `cap.compact` 的核路由名是 `summarize`：**对外能力 id 用 `cap.compact`，桥端点建议 `/api/session/:sid/compact`（语义名）或 `/summarize`（同构名）必须二选一并全链一致**。本批建议：**桥对外用 `compact`（与 f26 `self_compaction_gate` 词表一致），内部映射核 `summarize`**；需 WP0 确认。
3. 渲染层**不得**自造回滚/压缩/分叉逻辑；只做“能力 id → 桥端点”的接线。

---

## 五、幂等键设计与同源规则

**格式**：`cap.<capability>:<sessionID>:<target...>[:<requestID>]`

**规则**：

1. **同源**：键的派生函数只允许存在于机制层（`modules/模块3`，纯函数），桥层与渲染层**引用同一派生结果/同一格式**，不得各自拼串。
2. **收敛**：重复触发同一键 → 返回同一终态/同一资源 id（尤其 fork 必须返回同一 child session；compact 不得重复入库）。
3. **requestID 只用于“创造型”能力**（fork / 可能的 regenerate）：`requestID` 由渲染层生成并透传，桥层据此去重；`revert/compact/title/delete` 用目标定位即可，无需 requestID。
4. **终态幂等**：delete 类第二次调用应返回“已不存在/成功”的稳定形状，不得产生第二个副作用。
5. **跨层重复**：渲染重复点击 / 桥重复请求 / 机制重复调用，最终状态一致。

**架构风险（需人类/架构确认，不自行裁决）**：

- 机制层（`modules/模块3`）适合承载**纯键派生与语义定义**；**请求级去重账本**若放在机制层，会把“无状态治理语义”变成“有状态执行缓存”，与 madoka 的治理定位可能冲突。
- 建议基线：**机制层 = 键派生契约（纯函数）；桥层 = 幂等账本（持久化去重）**。该分工触及 `modules/模块0` U0 桥与 `modules/模块3` 两个共享面，须在 WP0 收口/令牌获批时明确；本批只登记建议。

---

## 六、触核 / 契约判定（初步，未收口）

| 判定项 | 初步结论 | 依据 | 状态 |
|---|---|---|---|
| 是否需改核 | **初步：不需要**（所需路由均已存在） | `session.ts:111-127, 238-476` | **待 WP0 正式核对 payload/语义** |
| `[V] V2` | 初步：可能“不适用（设计不触核）” | 同上 | **未拉起；不代裁** |
| 是否需改 `public/` | **初步：未发现必需的新契约**；若幂等键/桥形状要跨进程共享，可能需 `public/schema/` | I2/I5 | **待 WP0 契约判定；本批不写 public** |
| 是否需 U0 桥 | **是**（新增能力端点） | `u0_http_bridge.py:12-19` 当前无 revert/compact/fork/title/delete/edit 路由 | **需 U0 令牌** |
| 是否需 `modules/模块3` | **是**（能力语义/幂等键派生） | 令牌 `f26 → f28` | **需 madoka 令牌** |

---

## 七、边界与未闭合项

- 本批**未**核对 `SessionRevert.RevertInput` / `SessionCompaction` 的完整字段与边界条件（只读了路由声明与语义描述）。
- 本批**未**验证任何核路由在运行期的行为（未启 dev/未连核）。
- 因此：矩阵中的“语义”“幂等键”均为**设计基线**，不是运行期事实。
