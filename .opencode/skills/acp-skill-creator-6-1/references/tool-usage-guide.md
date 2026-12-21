
# 工具使用指南

## question

**使用场景：**
- 澄清用户需求
- 收集用户偏好
- 确认理解是否正确
- 提供选项让用户选择

**禁止使用场景：**
- ❌ Plan/Spec模式下请求确认（应使用 `notify_user`）
- ❌ 已明确的需求重复确认

**使用示例：**
- "我理解你的需求是XXX，对吗？"
- "你希望使用A方案还是B方案？"

---

## notify_user

**说明：** 协议语义名——opencode 无独立工具，落地 = 直接输出文本；阻塞式请示一律用 `question`。

**使用场景：**
- Plan模式下请求计划确认
- Spec模式下请求规范确认
- 展示结果并等待用户确认

**禁止使用场景：**
- ❌ 一般需求澄清（应使用 `question`）

---

## todowrite

**使用场景：**
- 复杂多步骤任务管理
- 跟踪进度
- 确保不遗漏步骤

**建议：**
- 每个任务有清晰的验收标准
- 及时更新状态（pending → in_progress → completed）

---

## task（Subagent）

**使用场景：**
- 并行任务分配
- 搜索调研
- 独立模块处理

**参数说明：**
- `description`: A short (3-5 words) description of the task
- `prompt`: The task for the agent to perform (&lt;= 30 words). Provide reasonable and clear requirements and fabrication is prohibited.（语言要求写进 prompt）
- `subagent_type`: The type of specialized agent to use for this task
  - `general`: 优先使用，适合并行与隔离上下文任务
  - 治理类子代理（如 `GN-004`）按对应规范经 `task` 拉起
- 语言要求：opencode 无 `response_language` 参数，直接写进 `prompt`

**调用格式示例：**
```json
{
  "name": "task",
  "params": {
    "description": "文档重构",
    "prompt": "重构SKILL.md到500行以内（用中文回复）",
    "subagent_type": "general"
  }
}
```

**并行策略与降级策略：**
1. 优先尝试：`subagent_type=general`（并行 = 同一消息中多个 `task` 调用），语言要求在 `prompt` 中注明
2. 若报错降级：尝试其他可用子代理类型，改用英文 `prompt` 重试
3. 若仍报错：直接子任务串行处理

**注意：**
- Launch multiple agents concurrently whenever possible, to maximize performance; to do that, use a single message with multiple tool uses.
- 仅在可用且任务受益于并行时使用
- 不可用时则串行执行
- 纯搜索任务优先用 `grep` / `glob` / `read` 完成，无需为此拉起子代理

---

## websearch

**功能 / What it does：**
- 用于联网搜索（谨慎使用：频繁搜索成本高、体验差）。

**使用场景 / When to use：**
- 需要**实时信息**（例如“最新文档/最新公告/当前版本差异”）
- 需要**外部知识**且本地仓库无法提供
- 用户指出你之前的回答不准确，需要外部核验

**不使用场景 / When not to use：**
- 能通过本地仓库搜索（`grep` / `glob` / `read`）解决的问题
- 只是“补充链接”但不影响当前交付

**参数 / Params：**
- `query`: The search query to be executed
- `numResults`: Maximum number of search results to return (default: 8)
- `livecrawl`: Live crawl mode ('fallback' / 'preferred')
- `type`: Search type ('auto' / 'fast' / 'deep')

**失败降级 / Fallback：**
1. 先尝试 `websearch`
2. 若 `websearch` 不可用/报错 → 用 Playwright 做网页检索/抓取（导航页面后提取可见文本）
3. 若仍不可用 → 放弃外部搜索，继续推进，但必须在产出文档的“调研记录/环境限制”里明确写明：当前环境无法执行外部搜索

---

## webfetch

**功能 / What it does：**
- 直接抓取指定URL内容（HTML会被转换成可读文本/Markdown）。

**使用场景 / When to use：**
- 已经有明确URL，需要读取页面正文（而不是搜索）

**参数 / Params：**
- `url`: The URL to fetch content from
- `format`: The format to return the content in (text, markdown, or html; default: markdown)
- `timeout`: Optional timeout in seconds (max 120)

**失败降级 / Fallback：**
- 同 `websearch`：`webfetch` 失败 → Playwright → 记录不可用并继续推进
