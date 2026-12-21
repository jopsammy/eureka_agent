# f28 · WP1 依赖接口 + WP2/3/4 ready-to-apply 草案（不合入）

- **批次**：S5 W0 解门批 · W0-MODE · f28 WP1/WP2/WP3/WP4 早启准备
- **时间**：2026-11-01（CST）
- **性质**：**设计/补丁草案，未应用、未验证、未合入**
- **红线**：WP2 触及 `modules/模块0` U0 桥 → **需令牌**；WP1 触及 `modules/模块3` → **需 madoka 令牌**；WP3/WP4 触及 cherry 共享渲染面 → **本批不落盘**。
- **结论状态**：**未闭合**

---

## 一、WP1 对 f26 madoka token 的依赖接口（只设计）

### 1.1 方向与所有权

| 方向 | 接口 | 提供方 | 消费方 | 稳定性 | 不可用降级 |
|---|---|---|---|---|---|
| f26 → f28 | `self_compaction_gate(mode_name: str) -> bool` | `modules/模块7_档位配置器`（WP1，V3 后） | f28 WP1（compact 语义）/ f26 WP3 | 待 V3 冻结 | WP1 不实现 compact 暴露门控；f26 WP3 以 stub 先验 |
| f28 → f26 | `cap.compact` 端到端能力（语义 + 桥端点 + 渲染入口） | f28 WP1/WP2/WP3 | f26 WP3（自压缩暴露） | 待 f28 WP2 | f26 WP3 回退“不暴露 compact” |
| f26 → f28 | `modules/模块3` 写令牌 | f26（WP2/3/9 完成后释放） | f28 WP1 | 串行令牌 `f26 → f28` | f28 WP1 等待；不得并写 |

### 1.2 语义契约（设计基线）

```
# canonical mode names（见 f26 WP0 证据一）
ModeName = Literal["常规档", "指挥档", "狂奔档"]

# f26 提供（模块7）
def self_compaction_gate(mode_name: str) -> bool:
    """常规档 → False；指挥档/狂奔档 → True；未知 → PresetNotFoundError。"""
```

- f28 **不得**重新定义“哪些档位暴露 compact”；只消费该函数。
- f28 WP1 在 `modules/模块3` 内新增的能力语义，**不得**修改 `madoka_compiler.py` 的权限编译语义；建议新增独立文件（如 `capability_semantics.py`）与独立测试。
- f28 WP1 的幂等键派生是**纯函数**；请求级去重账本建议放桥层（见 f28 WP0 证据 §五风险项）。

### 1.3 令牌握手（建议）

1. f26 WP2/3/9 完成并释放 `modules/模块3` 写令牌（在 f26 note/台账留痕）。
2. f28 WP1 取得令牌 → 只写 `modules/模块3` 新文件 + 新测试。
3. f28 WP1 完成 → 释放令牌；f28 WP5 开始跨层贯通。
4. **禁止**在令牌未释放时预写 `modules/模块3`（本批遵守）。

---

## 二、WP2 · 桥层 patch 草案（**需 U0 令牌，不得应用**）

> 目标文件：`modules/模块0_核适配层/u0_http_bridge.py` + `u0_kernel_adapter.py` + 新测试。
> 现状：桥路由表（`u0_http_bridge.py:2662-2736`）无 revert/unrevert/compact/fork/title/delete/edit 能力端点。
> 草案只给“形状”，具体 payload 字段必须在 WP0 正式核对 `SessionRevert.RevertInput` / `SessionCompaction` 后补齐。

### 2.1 路由草案（尾部 append，保持既有模式不相交）

```python
# 位置：_ROUTES 列表尾部 append（不插队，避免破坏既有冻结顺序）
# 说明：对外能力名用 compact（与 f26 self_compaction_gate 词表一致）；核内部映射 summarize。
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/revert$"),
    "POST",
    "_handle_revert",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/unrevert$"),
    "POST",
    "_handle_unrevert",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/compact$"),
    "POST",
    "_handle_compact",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/fork$"),
    "POST",
    "_handle_fork",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/title$"),
    "PATCH",
    "_handle_update_title",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)$"),
    "DELETE",
    "_handle_delete_message",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$"),
    "DELETE",
    "_handle_delete_part",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$"),
    "PATCH",
    "_handle_update_part",
),
(
    re.compile(r"^/api/session/(?P<sid>[^/]+)$"),
    "DELETE",
    "_handle_delete_session",
),
```

**冲突检查（草案级）**：

- `^/api/session/(?P<sid>[^/]+)$` DELETE 与既有 `^/api/session$` POST、`^/api/session/(?P<sid>[^/]+)/...$` 不冲突。
- **注意**：若既有路由匹配采用“正序 + 首个命中”，必须确认 `^/api/session/(?P<sid>[^/]+)$` 不会抢先匹配 `…/message` 等子路径（正则 `[^/]+` 不跨 `/`，安全）。
- `PATCH` 是否被既有 handler 的 `do_PATCH` 支持需核对（当前只看到 `do_GET`/`do_POST`，`u0_http_bridge.py:2953-2956`）——**这是草案的已知不确定点**。

### 2.2 adapter 草案（函数签名）

```python
# modules/模块0_核适配层/u0_kernel_adapter.py
async def revert_message(session_id: str, message_id: str, part_id: Optional[str] = None) -> dict: ...
async def unrevert_session(session_id: str) -> dict: ...
async def compact_session(session_id: str, boundary_message_id: Optional[str] = None) -> dict: ...
async def fork_session(session_id: str, message_id: Optional[str] = None, request_id: Optional[str] = None) -> dict: ...
async def update_session_title(session_id: str, title: str) -> dict: ...
async def delete_session_message(session_id: str, message_id: str) -> dict: ...
async def delete_message_part(session_id: str, message_id: str, part_id: str) -> dict: ...
async def update_message_part(session_id: str, message_id: str, part_id: str, payload: dict) -> dict: ...
async def delete_session(session_id: str) -> dict: ...
```

### 2.3 幂等账本草案（**架构待确认**）

```python
# 建议：桥层持久化去重账本（不是模块3）
# 键 = 机制层纯函数派生（同源）
# 存储 = 桥自有 sidecar（JSONL / sqlite），按 (key) 唯一
# 语义 = 首次执行记录 outcome；重复键直接返回记录 outcome
```

**待确认（不得自行裁决）**：

1. 账本落点（桥 sidecar vs agents.db vs 新契约）；
2. 账本是否需要 `public/schema/` 契约（若跨进程共享）；
3. `PATCH` 在桥 handler 的支持方式。

### 2.4 验收草案（通道 A）

- 端点契约：方法/路径/载荷/返回形状（`{"data": ...}` / 200 空 body）；
- 异常映射：核 404/409/500 → 桥稳定错误形状；
- 幂等：同键两次 → 同 outcome；
- 形状兼容：TS 侧消费无需改动（对照核路由声明）。

> **状态**：**BLOCKED — 需 U0 令牌**。本批不写、不测、不合入。

---

## 三、WP3 · chatbox 菜单 patch 草案（cherry 共享面，不合入）

> 目标：`pages/home/Messages/MessageMenubar.tsx` + 邻域 hook + i18n（只增 `messageMenubar.*`）。
> 现状：文件无 eureka 分支（grep 无 `eureka` 命中）；菜单能力为 cherry 原生。
> 原则：**只接线，不自造回滚/压缩/分叉逻辑**；用 agent 类型门控，避免影响非 eureka 会话。

### 3.1 设计要点

1. **门控**：仅当当前会话 agent type = `eureka` 时显示新增能力项；非 eureka 保持现状。
2. **能力项**：`revert`（回滚到此处）、`compact`（压缩至此处，受 f26 门控）、`fork`（分叉会话）；其余（copy/edit/delete/export/translate/multiselect/regenerate）沿用 cherry 原生，不重复实现。
3. **接线**：新增 `useEurekaCapabilities(sessionId)`（新文件），封装“能力 id → 桥端点”调用；菜单项只调该 hook。
4. **i18n**：只增 `messageMenubar.eureka.*` key，不覆盖既有 key。
5. **禁用态**：能力不可用（如 revert 不可用）显示禁用 + tooltip，不隐藏到“无反馈”。

### 3.2 草案骨架

```tsx
// 新文件：hooks/eureka/useEurekaCapabilities.ts（示意）
export type EurekaCapabilityId = 'revert' | 'compact' | 'fork'

export function useEurekaCapabilities(sessionId: string) {
  const revert = useCallback((messageId: string) =>
    bridgeCall('revert', { sessionId, messageId }), [sessionId])
  const compact = useCallback((boundaryMessageId: string) =>
    bridgeCall('compact', { sessionId, boundaryMessageId }), [sessionId])
  const fork = useCallback((messageId: string) =>
    bridgeCall('fork', { sessionId, messageId, requestId: crypto.randomUUID() }), [sessionId])
  return { revert, compact, fork }
}
```

```tsx
// MessageMenubar.tsx（示意，仅新增）
const { revert, compact, fork } = useEurekaCapabilities(session.id)
const isEureka = assistant.type === 'eureka' // 实际判定以现有 agent type 来源为准

// dropdownItems 末尾按 isEureka 追加：
// { key: 'eureka-revert', label: t('messageMenubar.eureka.revert'), onClick: () => revert(message.id) }
// { key: 'eureka-compact', label: ..., onClick: () => compact(message.id) }
// { key: 'eureka-fork', label: ..., onClick: () => fork(message.id) }
```

**待确认**：

- `assistant.type === 'eureka'` 是否是该文件可用的正确判定源（需查 `Assistant` 类型与 eureka 会话的承载方式）；
- 消息菜单的 `dropdownItems` 组装位置（`MessageMenubar.tsx` 内部 `useMemo`）与 registry 配置（`config/registry/messageMenubar.ts`）的关系；
- 与 f26/f27 的邻域占位避让。

> **状态**：**设计草案，未应用**（cherry 共享面；需集成叶 token + 与 f26/f27/f29/f37 避让确认）。

---

## 四、WP4 · 会话栏 patch 草案（cherry 共享面，不合入）

> 目标：`pages/home/Tabs/components/Topics.tsx` + `hooks/useTopic.ts` + i18n（只增 `topics.*`）。
> 原则：**会话命名链由 f29 主导**——本 WP 只做呈现接线与回滚/分叉态呈现，不实现命名。

### 4.1 设计要点

1. 仅 eureka 会话显示：`revert state` 横幅/标记、`fork state` 标记、`compact` 入口（若产品决定放会话栏）。
2. 命名（auto-rename / rename）保持 cherry 原生 + f29 主导；f28 不新增命名逻辑。
3. 回滚/分叉态数据来自桥/会话投影，不在渲染层本地推断。
4. i18n 只增 `topics.eureka.*`。

### 4.2 草案骨架

```tsx
// Topics.tsx（示意）
const isEureka = _assistant.type === 'eureka'
const eurekaState = useEurekaTopicState(topic.id) // 新 hook，读桥/投影

// 在话题项渲染处按 isEureka && eurekaState.reverted 显示回滚标记
// 在 getTopicMenuItems 末尾按 isEureka 追加 fork/compact 项（若产品决定）
```

**待确认**：

- 会话栏是否真的需要承载 fork/compact（还是只在消息菜单）；
- `Assistant` 是否足以判定 eureka；
- 与 f29 命名链的占位避让边界。

> **状态**：**设计草案，未应用**（cherry 共享面）。

---

## 五、明确“需令牌”清单

| 项 | 阻塞原因 | 解除条件 |
|---|---|---|
| f28 WP1 | `modules/模块3` madoka 令牌未释放 | f26 WP2/3/9 完成并释放令牌 |
| f28 WP2 | `modules/模块0` U0 桥写面 | U0 令牌 + 区段所有权确认（与 f26 WP3 / f29 / f36 避让） |
| f28 WP6 | 核 `opencode/` 定向改动（条件） | WP0 判定“需触核” + `[V] V2` 授权 |
| f28 WP3/WP4 | cherry 共享渲染面 | 集成叶 token + 避让确认 |
| f26 WP1 | `public/` U7 契约未冻结 | s0601 MINOR + `[V] V3` |
| f26 WP2/3/9 | `modules/模块3` 令牌（本支线先持） | V3 后按 f26 批次执行 |
| f26 WP3 WP7 的 U0/核配置门控段 | `modules/模块0` / 核配置共享面 | U0/核配置令牌 |

> 本批**未对以上任一项执行写操作**。
