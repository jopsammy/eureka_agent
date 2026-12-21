import type { CollapseProps } from 'antd'
import * as z from 'zod'

export enum AgentToolsType {
  Skill = 'Skill',
  Read = 'Read',
  Task = 'Task',
  Bash = 'Bash',
  PowerShell = 'PowerShell',
  Search = 'Search',
  Glob = 'Glob',
  TodoWrite = 'TodoWrite',
  WebSearch = 'WebSearch',
  Grep = 'Grep',
  Write = 'Write',
  WebFetch = 'WebFetch',
  Edit = 'Edit',
  MultiEdit = 'MultiEdit',
  BashOutput = 'BashOutput',
  NotebookEdit = 'NotebookEdit',
  ExitPlanMode = 'ExitPlanMode',
  AskUserQuestion = 'AskUserQuestion',
  ToolSearch = 'ToolSearch'
}

/**
 * 核 opencode 工具名（小写）→ GUI 规范工具类型（PascalCase）的小写别名表。
 *
 * 背景：核工具名为小写（`task` / `bash` / `read` / `write` / `grep` / `glob` /
 * `webfetch` / `websearch` …），而渲染层 `AgentToolsType` 为 PascalCase 枚举，
 * 直接 `Object.values(AgentToolsType).includes(raw)` 会把小写名判为未知 →
 * 落到 `UnknownToolRenderer`，导致专用的 Grep/Glob/WebFetch/WebSearch 渲染器不可达。
 *
 * 本表只做**渲染解析层的名字归一**，**不改变 block 上 `toolName` 的原值**（`task`
 * 等原值在 `useClusterUsageInstances` / `useClusterChildDetail` 等处被消费）。
 *
 * 成员范围严格对齐 `AgentToolsType` 既有成员：`List` 未定义故不映射 `list`。
 */
const AGENT_TOOL_TYPE_ALIASES: Readonly<Record<string, AgentToolsType>> = {
  read: AgentToolsType.Read,
  write: AgentToolsType.Write,
  edit: AgentToolsType.Edit,
  bash: AgentToolsType.Bash,
  grep: AgentToolsType.Grep,
  glob: AgentToolsType.Glob,
  webfetch: AgentToolsType.WebFetch,
  websearch: AgentToolsType.WebSearch,
  task: AgentToolsType.Task,
  // 核原生工具小写名 → PascalCase 规范类型（X 组 2026-11-29：补全解析层别名）
  skill: AgentToolsType.Skill,
  todowrite: AgentToolsType.TodoWrite,
  multiedit: AgentToolsType.MultiEdit,
  bashoutput: AgentToolsType.BashOutput,
  notebookedit: AgentToolsType.NotebookEdit,
  exitplanmode: AgentToolsType.ExitPlanMode,
  toolsearch: AgentToolsType.ToolSearch,
  powershell: AgentToolsType.PowerShell
}

/**
 * 将原始工具名解析为规范 `AgentToolsType`。
 *
 * 解析顺序（区分大小写）：
 * 1. 已是规范名（精确匹配枚举值，如 `Grep`）→ 原样返回；
 * 2. 命中核小写别名（如 `grep`）→ 返回对应规范名；
 * 3. 其余（含 `GREP` 等非常规大小写 / 未知工具）→ `null`。
 *
 * 纯函数、无副作用，供渲染解析层（`ToolContent`）与测试复用。
 */
export function resolveAgentToolType(raw: unknown): AgentToolsType | null {
  if (typeof raw !== 'string') return null
  if ((Object.values(AgentToolsType) as string[]).includes(raw)) {
    return raw as AgentToolsType
  }
  return AGENT_TOOL_TYPE_ALIASES[raw] ?? null
}

export type TextOutput = {
  type: 'text'
  text: string
}

// Read 工具的类型定义
export interface SkillToolInput {
  /**
   * The skill to use
   */
  skill: string
  args?: string
}

export type SkillToolOutput = string

export interface ReadToolInput {
  /**
   * The absolute path to the file to read
   */
  file_path: string
  /**
   * 核 opencode 运行时 camelCase 形态（read part state.input.filePath——D-B6-A
   * 双形态兼容，消费侧 file_path ?? filePath 归一）
   */
  filePath?: string
  /**
   * The line number to start reading from
   */
  offset?: number
  /**
   * The number of lines to read
   */
  limit?: number
}

export type ReadToolOutput = string | TextOutput[]

// Task 工具的类型定义
export type TaskToolInput = {
  /**
   * A short (3-5 word) description of the task
   */
  description: string
  /**
   * The task for the agent to perform
   */
  prompt: string
  /**
   * The type of specialized agent to use for this task
   */
  subagent_type: string
}

export type TaskToolOutput = TextOutput[]

// Bash 工具的类型定义
export type BashToolInput = {
  /**
   * The command to execute
   */
  command: string
  /**
   * Optional timeout in milliseconds (max 600000)
   */
  timeout?: number
  /**
   * Clear, concise description of what this command does in 5-10 words
   */
  description?: string
  /**
   * Set to true to run this command in the background
   */
  run_in_background?: boolean
}

export type BashToolOutput = string

// PowerShell 工具的类型定义
export type PowerShellToolInput = {
  /**
   * The PowerShell command to execute
   */
  command: string
  /**
   * Optional timeout in milliseconds (max 600000)
   */
  timeout?: number
  /**
   * Clear, concise description of what this command does in 5-10 words
   */
  description?: string
}

export type PowerShellToolOutput = string

// Search 工具的类型定义
export type SearchToolInput = string

export type SearchToolOutput = string

// Glob 工具的类型定义
export interface GlobToolInput {
  /**
   * The glob pattern to match files against
   */
  pattern: string
  /**
   * The directory to search in (defaults to cwd)
   */
  path?: string
}

export type GlobToolOutput = string

// TodoWrite 工具的类型定义
export interface TodoItem {
  /**
   * The task description
   */
  content: string
  /**
   * The task status
   */
  status: 'pending' | 'in_progress' | 'completed'
  /**
   * Active form of the task description
   */
  activeForm: string
}

export type TodoWriteToolInput = {
  todos: TodoItem[]
}

export type TodoWriteToolOutput = string

// WebSearch 工具的类型定义
export interface WebSearchToolInput {
  /**
   * The search query to use
   */
  query: string
  /**
   * Only include results from these domains
   */
  allowed_domains?: string[]
  /**
   * Never include results from these domains
   */
  blocked_domains?: string[]
}
export type WebSearchToolOutput = string

// WebFetch 工具的类型定义
export type WebFetchToolInput = {
  /**
   * The URL to fetch content from
   */
  url: string
  /**
   * The prompt to run on the fetched content
   */
  prompt: string
}
export type WebFetchToolOutput = string

// Grep 工具的类型定义
export interface GrepToolInput {
  /**
   * The regular expression pattern to search for
   */
  pattern: string
  /**
   * File or directory to search in (defaults to cwd)
   */
  path?: string
  /**
   * Glob pattern to filter files (e.g. "*.js")
   */
  glob?: string
  /**
   * File type to search (e.g. "js", "py", "rust")
   */
  type?: string
  /**
   * Output mode: "content", "files_with_matches", or "count"
   */
  output_mode?: 'content' | 'files_with_matches' | 'count'
  /**
   * Case insensitive search
   */
  '-i'?: boolean
  /**
   * Show line numbers (for content mode)
   */
  '-n'?: boolean
  /**
   * Lines to show before each match
   */
  '-B'?: number
  /**
   * Lines to show after each match
   */
  '-A'?: number
  /**
   * Lines to show before and after each match
   */
  '-C'?: number
  /**
   * Limit output to first N lines/entries
   */
  head_limit?: number
  /**
   * Enable multiline mode
   */
  multiline?: boolean
}

export type GrepToolOutput = string

// Write 工具的类型定义
export type WriteToolInput = {
  /**
   * The absolute path to the file to write
   */
  file_path: string
  /**
   * 核 opencode 运行时 camelCase 形态（D-B6-A 双形态兼容）
   */
  filePath?: string
  /**
   * The content to write to the file
   */
  content: string
}

export type WriteToolOutput = string

// Edit 工具的类型定义
export type EditToolInput = {
  /**
   * The absolute path to the file to modify
   */
  file_path: string
  /**
   * 核 opencode 运行时 camelCase 形态（edit part state.input.filePath——D-B6-A
   * 双形态兼容，消费侧 file_path ?? filePath 归一）
   */
  filePath?: string
  /**
   * The text to replace
   */
  old_string: string
  /**
   * The text to replace it with (must be different from old_string)
   */
  new_string: string
  /**
   * 核 opencode 运行时 camelCase 形态（oldString/newString——D-B6-A 同族字段）
   */
  oldString?: string
  newString?: string
  /**
   * Replace all occurrences of old_string (default false)
   */
  replace_all?: boolean
}
export type EditToolOutput = string

// MultiEdit 工具的类型定义
export type MultiEditToolInput = {
  /**
   * The absolute path to the file to modify
   */
  file_path: string
  /**
   * 核 opencode 运行时 camelCase 形态（D-B6-A 双形态兼容）
   */
  filePath?: string
  /**
   * Array of edit operations to perform sequentially
   */
  edits: Array<{
    /**
     * The text to replace
     */
    old_string: string
    /**
     * The text to replace it with
     */
    new_string: string
    /**
     * Replace all occurrences (default false)
     */
    replace_all?: boolean
  }>
}
export type MultiEditToolOutput = string

// BashOutput 工具的类型定义
export type BashOutputToolInput = {
  /**
   * The ID of the background shell to retrieve output from
   */
  bash_id: string
  /**
   * Optional regex to filter output lines
   */
  filter?: string
}
export type BashOutputToolOutput = string

// NotebookEdit 工具的类型定义
export type NotebookEditToolInput = {
  /**
   * The absolute path to the Jupyter notebook file
   */
  notebook_path: string
  /**
   * 核 camelCase 形态（D-B6-A 双形态兼容）
   */
  notebookPath?: string
  /**
   * The ID of the cell to edit
   */
  cell_id?: string
  /**
   * The new source for the cell
   */
  new_source: string
  /**
   * The type of the cell (code or markdown)
   */
  cell_type?: 'code' | 'markdown'
  /**
   * The type of edit (replace, insert, delete)
   */
  edit_mode?: 'replace' | 'insert' | 'delete'
}
export type NotebookEditToolOutput = string

// ExitPlanModeToolInput
export type ExitPlanModeToolInput = {
  /**
   * The plan to run by the user for approval
   */
  plan: string
}
export type ExitPlanModeToolOutput = string

// ToolSearch 工具的类型定义
export interface ToolSearchToolInput {
  /**
   * Query to find deferred tools
   */
  query: string
  /**
   * Maximum number of results to return
   */
  max_results?: number
}
/**
 * ToolSearch output is an array of tool_reference objects when matches are found,
 * or a string message when no matches are found.
 */
export const ToolSearchToolOutputSchema = z.union([
  z.array(z.object({ type: z.literal('tool_reference'), tool_name: z.string() })),
  z.string()
])
export type ToolSearchToolOutput = z.infer<typeof ToolSearchToolOutputSchema>

// AskUserQuestion 工具的类型定义 (使用 Zod)
export const AskUserQuestionOptionSchema = z.object({
  /** The display text for this option */
  label: z.string(),
  /** Explanation of what this option means */
  description: z.string().optional()
})

export const AskUserQuestionItemSchema = z.object({
  /** The complete question to ask the user */
  question: z.string(),
  /** Very short label displayed as a chip/tag (max 30 chars——核 QuestionV2.Prompt 同注) */
  header: z.string(),
  /** The available choices for this question (2-4 options) */
  options: z.array(AskUserQuestionOptionSchema),
  /**
   * 核 v2 question 工具字段（opencode/packages/schema/src/question.ts：Prompt.multiple；
   * true = 允许选择多个选项）——核为跨端接口源，端侧兼容读取，parse 时归一。
   */
  multiple: z.boolean().optional(),
  /** 旧形态多选标记（核 v2 字段名为 multiple；兼容读取，parse 时归一为 multiSelect） */
  multiSelect: z.boolean().optional()
})

export const AskUserQuestionAnswerSchema = z.record(z.string(), z.string())

export const AskUserQuestionToolInputSchema = z.object({
  /** Questions to ask the user (1-4 questions) */
  questions: z.array(AskUserQuestionItemSchema),
  answers: AskUserQuestionAnswerSchema.optional()
})

// 从 Zod schema 推断类型
export type AskUserQuestionOption = z.infer<typeof AskUserQuestionOptionSchema>
/**
 * 解析输出（归一化后）的题目形态：`multiSelect` 恒为显式 boolean
 * （multiple ?? multiSelect ?? false），其余字段透传——组件消费面无需感知
 * 核 multiple / 旧 multiSelect 的字段漂移。
 */
export type AskUserQuestionItem = Omit<z.infer<typeof AskUserQuestionItemSchema>, 'multiSelect'> & {
  multiSelect: boolean
}
export type AskUserQuestionAnswer = z.infer<typeof AskUserQuestionAnswerSchema>
export type AskUserQuestionToolInput = {
  questions: AskUserQuestionItem[]
  answers?: AskUserQuestionAnswer
}

/**
 * Safely parse AskUserQuestionToolInput from unknown data.
 * Returns undefined if the data doesn't match the expected structure.
 *
 * 归一化（f23 V7d，2026-10-17）：核 v2 question 工具以 `multiple` 携带多选标记
 * （旧形态 `multiSelect`）；parse 成功后统一归一为 `multiSelect`（显式 boolean），
 * 由 schema 兼容接受两字段（避免核格式 input 触发 safeParse 失败 → 卡退化等待态）。
 */
export function parseAskUserQuestionToolInput(value: unknown): AskUserQuestionToolInput | undefined {
  const result = AskUserQuestionToolInputSchema.safeParse(value)
  if (!result.success) return undefined
  return {
    ...result.data,
    questions: result.data.questions.map((question) => ({
      ...question,
      multiSelect: question.multiple ?? question.multiSelect ?? false
    }))
  }
}

// ListMcpResourcesToolInput
export type ListMcpResourcesToolInput = {
  /**
   * Optional server name to filter resources by
   */
  server?: string
}
// ReadMcpResourceToolInput
export type ReadMcpResourceToolInput = {
  /**
   * The MCP server name
   */
  server: string
  /**
   * The resource URI to read
   */
  uri: string
}
export type KillBashToolInput = {
  /**
   * The ID of the background shell to kill
   */
  shell_id: string
}
// 联合类型
export type ToolInput =
  | TaskToolInput
  | BashToolInput
  | PowerShellToolInput
  | BashOutputToolInput
  | EditToolInput
  | MultiEditToolInput
  | ReadToolInput
  | WriteToolInput
  | GlobToolInput
  | GrepToolInput
  | KillBashToolInput
  | NotebookEditToolInput
  | WebFetchToolInput
  | WebSearchToolInput
  | TodoWriteToolInput
  | ExitPlanModeToolInput
  | ListMcpResourcesToolInput
  | ReadMcpResourceToolInput
  | AskUserQuestionToolInput
  | ToolSearchToolInput

export type ToolOutput = ReadToolOutput | TaskToolOutput | BashToolOutput | ToolSearchToolOutput
// These types are all just aliases for string, duplicating BashToolOutput.
// They will be added back later if more complex type distinctions are needed.
// | SearchToolOutput
// | GlobToolOutput
// | TodoWriteToolOutput
// | WebSearchToolOutput
// | GrepToolOutput
// | WebFetchToolOutput
// | WriteToolOutput
// | EditToolOutput
// | MultiEditToolOutput
// | BashOutputToolOutput
// | NotebookEditToolOutput
// | ExitPlanModeToolOutput

// 工具渲染器接口
export interface ToolRenderer {
  render: (props: { input: ToolInput; output?: ToolOutput }) => React.ReactElement
}

// 工具类型到输入类型的映射（用于文档和类型提示）
export interface ToolInputMap {
  [AgentToolsType.Skill]: SkillToolInput
  [AgentToolsType.Read]: ReadToolInput
  [AgentToolsType.Task]: TaskToolInput
  [AgentToolsType.Bash]: BashToolInput
  [AgentToolsType.PowerShell]: PowerShellToolInput
  [AgentToolsType.Search]: SearchToolInput
  [AgentToolsType.Glob]: GlobToolInput
  [AgentToolsType.TodoWrite]: TodoWriteToolInput
  [AgentToolsType.WebSearch]: WebSearchToolInput
  [AgentToolsType.Grep]: GrepToolInput
  [AgentToolsType.Write]: WriteToolInput
  [AgentToolsType.WebFetch]: WebFetchToolInput
  [AgentToolsType.Edit]: EditToolInput
  [AgentToolsType.MultiEdit]: MultiEditToolInput
  [AgentToolsType.BashOutput]: BashOutputToolInput
  [AgentToolsType.NotebookEdit]: NotebookEditToolInput
  [AgentToolsType.ExitPlanMode]: ExitPlanModeToolInput
  [AgentToolsType.ToolSearch]: ToolSearchToolInput
}

// 工具类型到输出类型的映射
export interface ToolOutputMap {
  [AgentToolsType.Skill]: SkillToolOutput
  [AgentToolsType.Read]: ReadToolOutput
  [AgentToolsType.Task]: TaskToolOutput
  [AgentToolsType.Bash]: BashToolOutput
  [AgentToolsType.PowerShell]: PowerShellToolOutput
  [AgentToolsType.Search]: SearchToolOutput
  [AgentToolsType.Glob]: GlobToolOutput
  [AgentToolsType.TodoWrite]: TodoWriteToolOutput
  [AgentToolsType.WebSearch]: WebSearchToolOutput
  [AgentToolsType.Grep]: GrepToolOutput
  [AgentToolsType.Write]: WriteToolOutput
  [AgentToolsType.WebFetch]: WebFetchToolOutput
  [AgentToolsType.Edit]: EditToolOutput
  [AgentToolsType.MultiEdit]: MultiEditToolOutput
  [AgentToolsType.BashOutput]: BashOutputToolOutput
  [AgentToolsType.NotebookEdit]: NotebookEditToolOutput
  [AgentToolsType.ExitPlanMode]: ExitPlanModeToolOutput
  [AgentToolsType.ToolSearch]: ToolSearchToolOutput
}

// 通用工具渲染器函数类型 - 接受宽松的输入类型
export type ToolRendererFn = (props: {
  input?: ToolInput | Record<string, unknown> | string
  output?: ToolOutput | unknown
}) => NonNullable<CollapseProps['items']>[number]

// 工具渲染器映射类型
export type ToolRenderersMap = Record<AgentToolsType, ToolRendererFn>

// ---------------------------------------------------------------------------
// 搜索回执（WPD / WFTS）产品侧消费契约（2026-12-08，add-only）。
//
// 核侧 `tool.result` 的 content 在搜索类工具（grep / glob 等）上可携带"搜索回执"：
//   state = FOUND | ABSENT | INCOMPLETE；可选 claim / coverage / resume / next_cursor /
//   truncated / next_action / error_code。
// 本区只做**形状识别 + 语义分类 + 展示文本归一**，不改动既有 `*ToolOutput = string`
// 类型（GlobTool / GrepTool 仍按字符串渲染，零回归）。识别不到回执时一律透传。
// 语义红线：空列表 ≠ 不存在；INCOMPLETE / no_match_not_proven 不得渲染成"没有找到"。
// ---------------------------------------------------------------------------

export type SearchReceiptState = 'FOUND' | 'ABSENT' | 'INCOMPLETE'
export type SearchClaim = 'match_found' | 'no_match_in_complete_universe' | 'no_match_not_proven'
export type SearchNextAction = 'trust' | 'continue' | 'narrow'

export interface SearchCoverage {
  path_complete?: boolean
  content_complete?: boolean
  scanned?: number
  candidates?: number
  skipped?: Record<string, unknown>
  generation?: string | number
  as_of?: string | number
  stale?: boolean
  stop_reason?: string
  [extra: string]: unknown
}

export interface SearchReceipt {
  state: SearchReceiptState
  claim?: SearchClaim
  coverage?: SearchCoverage
  resume?: unknown
  next_cursor?: string | null
  truncated?: boolean
  next_action?: SearchNextAction
  error_code?: string
  /** A 线 add-only（2026-12-08）：content.scan_incomplete —— 扫描未完整 / 未证明不存在。 */
  scan_incomplete?: boolean
  /** camel 兼容别名（若上游给 scanIncomplete）。 */
  scanIncomplete?: boolean
  /** A 线 add-only：不完整说明（INCOMPLETE / FOUND partial 时携带）。 */
  message?: string
  [extra: string]: unknown
}

/**
 * 回执语义判定（决定 badge/banner 文案与语气）：
 * - found             FOUND，且未标注部分覆盖（或未提供 coverage）
 * - found_partial     FOUND，但 path/content 覆盖显式不完整（仍 ok=true）
 * - absent_complete   ABSENT + claim=no_match_in_complete_universe + 覆盖完整 → 可显示"已完整搜索、无匹配"
 * - absent_not_proven ABSENT 但覆盖未完整 → 只能显示"未完成 / 可继续 / 可缩小"，不得显示"没有找到"
 * - incomplete        INCOMPLETE → 未完成
 */
export type SearchReceiptVerdict =
  | 'found'
  | 'found_partial'
  | 'absent_complete'
  | 'absent_not_proven'
  | 'incomplete'

const SEARCH_STATES: ReadonlySet<string> = new Set(['FOUND', 'ABSENT', 'INCOMPLETE'])
// state 已在搜索语义域（大写枚举）高度特异；仍要求至少携带以下任一信号字段，
// 避免把普通对象（如 bash {exit, output}）误判为回执。
const RECEIPT_SIGNAL_KEYS = [
  'claim',
  'coverage',
  'next_action',
  'resume',
  'next_cursor',
  'truncated',
  'error_code',
  'results',
  'matches',
  'paths',
  'items',
  'scan_incomplete',
  'scanIncomplete',
  'message'
] as const

function asPlainRecord(value: unknown): Record<string, unknown> | null {
  if (value && typeof value === 'object' && !Array.isArray(value)) {
    return value as Record<string, unknown>
  }
  if (typeof value === 'string') {
    const text = value.trim()
    if (text.startsWith('{') && text.endsWith('}')) {
      try {
        const parsed = JSON.parse(text)
        if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
          return parsed as Record<string, unknown>
        }
      } catch {
        return null
      }
    }
  }
  return null
}

/**
 * 判断任意 tool.result content 是否是"搜索回执"。
 * 需要 `state ∈ {FOUND,ABSENT,INCOMPLETE}` 且至少携带一个回执信号字段。
 * 纯函数，供渲染解析层与测试复用。
 */
export function isSearchReceipt(value: unknown): value is SearchReceipt {
  const record = asPlainRecord(value)
  if (!record) return false
  if (typeof record.state !== 'string' || !SEARCH_STATES.has(record.state)) return false
  return RECEIPT_SIGNAL_KEYS.some((key) => key in record)
}

function isFullyCovered(coverage: SearchCoverage | undefined): boolean {
  return coverage?.path_complete === true && coverage?.content_complete === true
}

/** A 线 add-only：`scan_incomplete`（含 camel 别名）—— 扫描未完整 / 未证明不存在。 */
export function isScanIncomplete(receipt: SearchReceipt): boolean {
  return receipt.scan_incomplete === true || receipt.scanIncomplete === true
}

/** 回执语义分类（纯函数，供 badge/banner 决策与测试）。 */
export function classifySearchReceipt(receipt: SearchReceipt): SearchReceiptVerdict {
  const scanIncomplete = isScanIncomplete(receipt)
  if (receipt.state === 'INCOMPLETE') {
    return 'incomplete'
  }
  if (receipt.state === 'FOUND') {
    // FOUND = 有正 witness（命中）；scan_incomplete / 覆盖不全 → 部分（partial），仍非"完整/可信"
    const partial =
      scanIncomplete ||
      receipt.coverage?.path_complete === false ||
      receipt.coverage?.content_complete === false
    return partial ? 'found_partial' : 'found'
  }
  // ABSENT：只有"完整覆盖 + claim 明确无匹配 + 非 scan_incomplete"才可断言"已完整搜索、无匹配"
  if (!scanIncomplete && receipt.claim === 'no_match_in_complete_universe' && isFullyCovered(receipt.coverage)) {
    return 'absent_complete'
  }
  return 'absent_not_proven'
}

const PARTIAL_RESULT_KEYS = [
  'results',
  'matches',
  'paths',
  'items',
  'content',
  'text',
  'output',
  'data',
  'partial'
] as const

function extractPartialResults(receipt: SearchReceipt): string {
  const record = receipt as Record<string, unknown>
  for (const key of PARTIAL_RESULT_KEYS) {
    const value = record[key]
    if (typeof value === 'string' && value.length > 0) return value
    if (Array.isArray(value) && value.length > 0) {
      return value.map((item) => (typeof item === 'string' ? item : JSON.stringify(item))).join('\n')
    }
  }
  return ''
}

export interface NormalizedSearchOutput {
  /** 非回执时为 undefined（调用方应原样透传 output，零回归）。 */
  displayText?: string
  /** 非回执时为 null。 */
  receipt: SearchReceipt | null
}

/**
 * 把 tool.result content 归一为 `{ displayText, receipt }`。
 * - 非搜索回执 → `{ receipt: null }`（调用方保持旧渲染路径，零回归）。
 * - 回执 → `displayText` = 内嵌的部分结果文本（若有），`receipt` = 回执对象。
 *
 * 注意：`displayText === ''` 表示"无内嵌结果"，**不等于**"没有找到"——语义由回执
 * `state` / `claim` 表达，由 badge/banner 呈现。
 */
export function normalizeSearchOutput(output: unknown): NormalizedSearchOutput {
  const record = asPlainRecord(output)
  if (!record || !isSearchReceipt(record)) {
    return { receipt: null }
  }
  const receipt = record as SearchReceipt
  return { displayText: extractPartialResults(receipt), receipt }
}
