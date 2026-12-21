import type { CompletionUsage } from '@cherrystudio/openai/resources'
import type { ProviderMetadata } from 'ai'

import type {
  Assistant,
  FileMetadata,
  GenerateImageResponse,
  KnowledgeReference,
  MCPServer,
  MCPToolResponse,
  MemoryItem,
  Metrics,
  Model,
  NormalToolResponse,
  Topic,
  Usage,
  WebSearchResponse,
  WebSearchSource
} from '.'
import type { SerializedError } from './error'

// MessageBlock 类型枚举 - 根据实际API返回特性优化
export enum MessageBlockType {
  UNKNOWN = 'unknown', // 未知类型，用于返回之前
  MAIN_TEXT = 'main_text', // 主要文本内容
  THINKING = 'thinking', // 思考过程（Claude、OpenAI-o系列等）
  TRANSLATION = 'translation', // Re-added
  IMAGE = 'image', // 图片内容
  CODE = 'code', // 代码块
  TOOL = 'tool', // Added unified tool block type
  FILE = 'file', // 文件内容
  ERROR = 'error', // 错误信息
  CITATION = 'citation', // 引用类型 (Now includes web search, grounding, etc.)
  VIDEO = 'video', // 视频内容
  COMPACT = 'compact', // Compact command response
  SUBAGENT = 'subagent' // Sub-agent 委派展示（S2-b，如 Homura 写治理锚点）
}

// 块状态定义
export enum MessageBlockStatus {
  PENDING = 'pending', // 等待处理
  PROCESSING = 'processing', // 正在处理，等待接收
  STREAMING = 'streaming', // 正在流式接收
  SUCCESS = 'success', // 处理成功
  ERROR = 'error', // 处理错误
  PAUSED = 'paused', // 处理暂停
  WRITING = 'writing', // Sub-agent 委派中（S2-b SUBAGENT block）
  DONE = 'done', // Sub-agent 委派已完成（S2-b SUBAGENT block）
  FAILED = 'failed', // Sub-agent 委派异常（S2-b SUBAGENT block）
  // R9 P0（2026-10-27）：统一取消词汇表——取消是独立终态，不得再借用 FAILED 载体。
  // 治理族终止链（terminal frame / cluster action / finish）三面统一使用本 token；
  // 旧枚举保留不变（Dexie 中历史 'failed' 取消块保持可读，不做迁移）。
  CANCELLED = 'cancelled', // Sub-agent 委派已取消（人类终止/治理终止）
  // F19 批次2 Task 2（E1，2026-10-05）：第三态「历史重放·未判定」——restored 重放帧
  // （backfill 无条件 restored:true，E51-c 有意设计）的显式结算载体，替代原 FAILED 载体
  //（假失败病灶：以 FAILED 作「未判定」载体，与真失败/核态 succeeded 不可区分）。
  // 映射状态机契约既有第九态 'unknown'（唯一可逆终态——核态对账命中后可被真实终态覆盖）。
  // 变更档：20261005_模块0_F19E1委派误显第三态.md
  UNKNOWN = 'unknown' // Sub-agent 历史重放·未判定（F19 E1 第三态）
}

// BaseMessageBlock 基础类型 - 更简洁，只包含必要通用属性
export interface BaseMessageBlock {
  id: string // 块ID
  messageId: string // 所属消息ID
  type: MessageBlockType // 块类型
  createdAt: string // 创建时间
  updatedAt?: string // 更新时间
  status: MessageBlockStatus // 块状态
  model?: Model // 使用的模型
  metadata?: Record<string, any> // 通用元数据
  error?: SerializedError // Serializable error object instead of AISDKError
}

export interface PlaceholderMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.UNKNOWN
}

// 主文本块 - 核心内容
export interface MainTextMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.MAIN_TEXT
  content: string
  knowledgeBaseIds?: string[]
  // Citation references
  citationReferences?: {
    citationBlockId?: string
    citationBlockSource?: WebSearchSource
  }[]
}

// 思考块 - 模型推理过程
export interface ThinkingMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.THINKING
  content: string
  thinking_millsec: number
}

// 翻译块
export interface TranslationMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.TRANSLATION
  content: string
  sourceBlockId?: string // Optional: ID of the block that was translated
  sourceLanguage?: string
  targetLanguage: string
}

// 代码块 - 专门处理代码
export interface CodeMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.CODE
  content: string
  language: string // 代码语言
}

export interface ImageMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.IMAGE
  url?: string // For generated images or direct links
  file?: FileMetadata // For user uploaded image files
  metadata?: BaseMessageBlock['metadata'] & {
    prompt?: string
    negativePrompt?: string
    generateImageResponse?: GenerateImageResponse
  }
}

// Added unified ToolBlock
export interface ToolMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.TOOL
  toolId: string
  toolName?: string
  arguments?: Record<string, any>
  content?: string | object
  metadata?: BaseMessageBlock['metadata'] & {
    rawMcpToolResponse?: MCPToolResponse | NormalToolResponse
  }
}

// Consolidated and Enhanced Citation Block
export interface CitationMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.CITATION
  response?: WebSearchResponse
  knowledge?: KnowledgeReference[]
  memories?: MemoryItem[]
}

// 文件块
export interface FileMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.FILE
  file: FileMetadata // 文件信息
}

// 视频块
export interface VideoMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.VIDEO
  url?: string // For generated video or direct links
  filePath?: string // For user uploaded video files
}

// 错误块
export interface ErrorMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.ERROR
}

// Compact块 - 用于显示 /compact 命令的响应
export interface CompactMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.COMPACT
  content: string // 总结消息
  compactedContent: string // 从 <local-command-stdout> 提取的内容
}

// Sub-agent 委派块（S2-b）——status 使用 MessageBlockStatus 的
// WRITING（委派中）/ DONE（已完成）/ FAILED（异常）语义，与其他 block 同构，
// 保证 Partial<MessageBlock> 等联合派生类型保持统一（不可自定义独立状态类型，
// 否则会破坏现有 callbacks 对 Partial<MessageBlock> 的赋值匹配）。
export interface SubagentMessageBlock extends BaseMessageBlock {
  type: MessageBlockType.SUBAGENT
  /** subagent 标识：{ name, kind }，kind 供图标/配色分级（governance/authority/review） */
  subagent: { name: string; kind: string }
  /** 委派引用（如 'S2:步N'），用于配对 subagent-start / subagent-finish */
  ref: string
  /**
   * 归属键（≡ f8 规则 2 的 delegationId）：Homura 等子 agent 的 opencode session id
   * （L2 委派区进入子会话视图用）。**无归属时为 null 且键恒存在**（供未归属占位判据）。
   */
  childSessionId?: string | null
  /**
   * 归属键（≡ f8 规则 2 的 parentDelegationId）：主会话 id。
   * 无归属时为 null 且键恒存在（f8-T2 归一化；原"S3b 补齐"已由桥接 A2 补归属承接）。
   */
  parentSessionId?: string | null
  /** 委派任务描述（如 '写入治理锚点 S2:步N'） */
  task: string
  /** 完成时写入的锚点文件路径（如 '.anchors/S2_步N.json'） */
  anchorPath?: string
  /** 完成时 subagent 的决策/结果 */
  decision?: string
  /**
   * f8 支线（2026-09-14）：失败原因副标——仅承载协调器结算的
   * `failed(human_aborted)`（人类中止）。取值域与主进程 `ChildLifecycleStatus.reason`
   * 完全一致。**缺失或 `'error'` 一律不显示副标**（读不到信号即不显示，不伪造）；
   * 随块持久化到 Dexie（reconcileDelegationHumanAbort 写入）。
   */
  failureReason?: 'error' | 'human_aborted'
}

// MessageBlock 联合类型
export type MessageBlock =
  | PlaceholderMessageBlock
  | MainTextMessageBlock
  | ThinkingMessageBlock
  | TranslationMessageBlock
  | CodeMessageBlock
  | ImageMessageBlock
  | ToolMessageBlock
  | FileMessageBlock
  | ErrorMessageBlock
  | CitationMessageBlock
  | VideoMessageBlock
  | CompactMessageBlock
  | SubagentMessageBlock

export enum UserMessageStatus {
  SUCCESS = 'success'
}

export enum AssistantMessageStatus {
  PROCESSING = 'processing',
  PENDING = 'pending',
  SEARCHING = 'searching',
  SUCCESS = 'success',
  PAUSED = 'paused',
  ERROR = 'error',
  // F17 R5 / D3（2026-10-06，B4+B5 批）：第三态「回合在册但连续性被打断·自愈中」——
  // 语义 = 非终态（不得当 success/error/paused）、非活跃正常态（不显示普通转圈，显示恢复条）。
  // 交换语义未收口（对齐 F19 E4 复用 guard），恢复经**复用原消息**续写；断窗结束由
  // 协调器回落 processing 或经卡 B 采纳转 success。渲染层局部枚举，非 public 契约
  // （设计稿 §2.6.4；枚举消费者审计见变更档）。变更档：20261006_模块0_F17R5B4B5断线自愈动作与UI.md。
  INTERRUPTED = 'interrupted'
}
// Message 核心类型 - 包含元数据和块集合
export type Message = {
  id: string
  role: 'user' | 'assistant' | 'system'
  assistantId: string
  topicId: string
  createdAt: string
  updatedAt?: string
  status: UserMessageStatus | AssistantMessageStatus

  // 消息元数据
  modelId?: string
  model?: Model
  type?: 'clear'
  useful?: boolean
  askId?: string // 关联的问题消息ID
  mentions?: Model[]
  /**
   * @deprecated
   */
  enabledMCPs?: MCPServer[]

  usage?: Usage
  metrics?: Metrics

  // UI相关
  multiModelMessageStyle?: 'horizontal' | 'vertical' | 'fold' | 'grid'
  foldSelected?: boolean

  // 块集合
  blocks: MessageBlock['id'][]

  // 跟踪Id
  traceId?: string

  // Agent session identifier used to resume Claude Code runs
  agentSessionId?: string

  // raw data
  // TODO: add this providerMetadata to MessageBlock to save raw provider data for each block
  providerMetadata?: ProviderMetadata

  // F17 R5 / D3（2026-10-06，B4+B5 批）：消息级通用元数据（渲染层局部，非 public 契约）。
  // 承载运行时恢复子状态 `metadata.recovery = { phase, attempt, reason, lastKernelState, since }`
  // （设计稿 §2.6.1；元数据为运行时态，不承担持久化契约）。
  metadata?: Record<string, any>
}

export interface Response {
  text?: string
  reasoning_content?: string
  usage?: Usage
  metrics?: Metrics
  webSearch?: WebSearchResponse
  mcpToolResponse?: MCPToolResponse[]
  generateImage?: GenerateImageResponse
  error?: ResponseError
}

// FIXME: Weak type safety. It may be a specific class instance which inherits Error in runtime.
export type ResponseError = Record<string, any>

export interface MessageInputBaseParams {
  assistant: Assistant
  topic: Topic
  content?: string
  files?: FileMetadata[]
  knowledgeBaseIds?: string[]
  mentions?: Model[]
  /**
   * @deprecated
   */
  enabledMCPs?: MCPServer[]
  usage?: CompletionUsage
}
