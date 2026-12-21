# f28 C5-3 · 与 f29 会话命名链对账（只读）

- 生成：2026-11-04（f28 C4/C5 全量补干净叶）
- 性质：**只读对账**；本叶未修改 `hooks/useTopic.ts`，未修改 f29 任何文件。
- 批次档：`.trae/documents/20261104_模块0_f28全量补干净.md`（L-C45）
- **授权留痕（S1）**：C4 的 rev.2 收窄口径来自**人类 2026-11-04 任务指令**「C4 按 rev.2 口径**收窄并机判**」，不是执行者自裁；原 spec 更宽口径（原生项也接桥）**显式不在本批范围**。本文件仅做 f28 呈现面 ↔ f29 命名链的只读边界对账。

## 一、零改动证明

| 文件 | 改前 SHA256 | 改后 SHA256 | 结论 |
|---|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/hooks/useTopic.ts` | `D940EF5CA5FB09040D4B252C071193EE73AECFB57A85A80291CCB85826EA84BC` | `D940EF5CA5FB09040D4B252C071193EE73AECFB57A85A80291CCB85826EA84BC` | **逐字节一致（零改动）** |

- 字节备份：`pre/hooks__useTopic.ts`；复算：`certutil -hashfile <path> SHA256` 或 Python `hashlib`。
- 静态断言（既有 f28 测试）：`useTopicState.f28.test.ts` / `topics.f28.test.ts` 均断言 `useTopic.ts` 不含 `eureka` / `getSessionState` / `revertState` / `forkState` / `data-eureka-topic-state`。

## 二、f28 呈现面（本叶写面）

| 文件 / 区段 | 职责 | 与命名链关系 |
|---|---|---|
| `hooks/useTopicState.ts`（f28 所有） | 只读选择器 + **UI 投影缓存**（`eureka:topic-state:<topicId>`） | 仅按 `topic.id` 取键；不读/写 name、prompt、pinned |
| `hooks/useMessageOperations.ts`（仅 f28 能力区段 :469-670） | 桥能力动作 + 成功后投影标记（store + localStorage） | 不触碰 rename/auto-rename |
| `pages/home/Tabs/index.tsx`（仅 `getSessionState` 透传区段） | `useTopicState()` → `Topics` | 无命名字段 |
| `pages/home/Tabs/TopicsTab.tsx`（仅 props 透传） | `getSessionState?` 透传 | 无命名字段 |
| `pages/home/Tabs/components/Topics.tsx`（仅 `TopicStateBadge` / `data-eureka-topic-state` 区段） | 回滚/分叉徽标 | 与 `TopicName` 区段相邻但不重叠 |
| `pages/agents/components/SessionItem.tsx`（仅徽标渲染区段） | agents 会话行徽标 | 无命名字段 |
| i18n `chat.topics.eureka.revertState/forkState` + `messageMenubar.eureka.*` | 文案 | 不触碰 `chat.topics.auto_rename` / `chat.topics.edit.*` |

## 三、f29 命名链面（只读对照）

| 归属 | 落点 | 字段 / 机制 |
|---|---|---|
| f29 命名链 | `hooks/useTopic.ts` | `autoRenameTopic` / `startTopicRenaming` / `finishTopicRenaming` / `TopicManager` |
| f29 运行时状态 | `store/runtime` | `chat.renamingTopics` / `chat.newlyRenamedTopics` |
| f29 菜单/文案 | `Topics.tsx` 菜单 `auto-rename` / `rename`；i18n `chat.topics.auto_rename` / `chat.topics.edit.*` | topic.name / `isNameManuallyEdited` |
| f29 服务 | `services/sessionNaming.ts`（f29 新建，不在本叶写面） | 会话名回填 |

## 四、边界结论

1. **无写面重叠**：f28 只写 `useTopicState.ts` + `useMessageOperations.ts` 能力区段 + 徽标/透传区段 + eureka i18n 命名空间；f29 命名链的 `useTopic.ts` 零改动、`auto-rename`/`rename` 菜单与 `TopicName` 区段未被本叶触碰。
2. **无数据面重叠**：f28 状态键 = `metadata.eurekaTopicState` + `localStorage[eureka:topic-state:<topicId>]`；f29 命名键 = `topic.name` / `isNameManuallyEdited` / `runtime.chat.renamingTopics`。二者不同字段、不同存储。
3. **共享文件区段隔离**：`Topics.tsx` 同时承载 f29 菜单项与 f28 徽标锚，但分别位于 `getTopicMenuItems`（菜单定义）与 `TopicStateBadge`（列表渲染）两个区段；本叶未改菜单定义。
4. **导入面未扩张**：`Topics.tsx` 对 `@renderer/hooks/useTopic` 的导入仍为单条既有语句（`finishTopicRenaming, startTopicRenaming, TopicManager`），f28 的 `useTopicState` 走独立导入。
5. **reload 缓存不参与命名**：`useTopicState` 只读取 `topic.id` 拼接缓存键，不改变 topic 显示名、不写 `db.topics`、不触发 `autoRenameTopic`。

**判定：f28 呈现面与 f29 命名链无撞面（零改动 + 区段隔离 + 字段隔离）。** 该结论为只读对账，不构成对 f29 命名链闭合状态的声明。

## 五、授权与范围（S1）

- **人类 2026-11-04 任务指令**：「C4 按 rev.2 口径**收窄并机判**」——C4 范围 = eureka 新增融汇项 `{revert, compact, fork}` 接桥 + 原生项零回归；「会话标题」= 不适用（归 f29）。
- **原 spec 更宽口径**（把原生项也接桥）**显式不在本批范围**，不构成 f28 已实现声明。
- 本对账中 f29 命名链仅作为**只读边界参照**；f28 不新增/不改写命名逻辑，`useTopic.ts` 零改动。
