/**
 * f45 P10 · 自定义代理（GUI /settings/agents）· 数据模型与下拉选项类型。
 *
 * 唯一真相源 = `.eureka/agents/<id>.md`（核 AgentRegistry 经桥 REST 代理，P10 经
 * `window.api.eurekaAgents.*` 消费；J2：GUI 不直接写文件）。
 *
 * 边界：只在 `pages/settings/CustomAgentsSettings/**` 内使用；不改主进程 / preload / 核。
 */

/**
 * 会话绑定允许的 mode（V8）：`primary | all` 可被输入栏套皮；`subagent` 仅经 task。
 * 本页仍展示 `all`（与 V8 不冲突：all 含 primary 语义）。
 */
export type CustomAgentMode = 'primary' | 'subagent' | 'all'

/** 自定义 agent 定义（对齐 `.eureka/agents/<id>.md` frontmatter + prompt 正文）。 */
export interface CustomAgent {
  /** 唯一 id（= 文件名 / 显示名，V7：v0 不增 name）。 */
  id: string
  description: string
  /** prompt 正文（核侧装配末尾追加，J3）。 */
  prompt: string
  mode: CustomAgentMode
  /** 锁定供应商模型与思考档位（仅模式内生效，J4）。 */
  lock_model: boolean
  model: string
  /** 思考档位；空 = 用 provider 默认（V7）。 */
  variant: string
  restrict_tools: boolean
  /** 精确工具子集；restrict_tools=false 时为 []。 */
  allowed_tools: string[]
  /**
   * 本 UI 不管理的 frontmatter 原样保留（F2）：temperature/top_p/steps/hidden/color/
   * permission + record.extra 未知键。保存时先铺该对象，再用 GUI 管理字段覆盖。
   */
  raw_frontmatter?: Record<string, unknown>
}

/** 核 `GET /api/agent/:id` / 列表摘要的记录投影（列表不含 prompt）。 */
export interface EurekaAgentRecord {
  id: string
  description: string
  mode: string
  model: string | null
  variant: string | null
  prompt?: string
  temperature?: number | null
  top_p?: number | null
  steps?: number | null
  hidden?: boolean
  color?: string | null
  permission: Record<string, unknown>
  eureka: {
    lock_model: boolean
    lock_variant: boolean
    restrict_tools: boolean
    allowed_tools: string[]
  }
  file: string
  extra: Record<string, unknown>
}

/** 非法 md 的 fail-loud 扫描错误项。 */
export interface EurekaAgentScanError {
  id: string
  file: string
  code: string
  message: string
  field: string
}

/** 统一返回信封（与 P12 主进程 service 同形；renderer 侧局部声明，不跨层 import main）。 */
export interface EurekaAgentIpcEnvelope<T = unknown> {
  success: boolean
  status: number
  data?: T
  error?: {
    code: string
    message: string
    field?: string
    details?: unknown
  }
}

export interface SelectOption {
  value: string
  label: string
}

/**
 * 单个 provider 的脱敏目录项（`GET /api/provider/catalog` 投影，来自核/桥）。
 * `variants` 为空 = 该 provider 只有默认档位（空串）。
 */
export interface ProviderCatalogEntry {
  models: string[]
  variants: string[]
  default_variant: string | null
  unknown_variant_policy: string
}

/** 模型 / 工具 / 档位下拉目录（model 优先来自核 catalog，tool 来自核）。 */
export interface AgentCatalog {
  modelOptions: SelectOption[]
  toolOptions: SelectOption[]
  /** 兼容保留：无 model 时的派生档位（通常只含 `''`）；实际按 model 用 buildVariantOptionsForModel 派生。 */
  variantOptions: SelectOption[]
  /** provider 目录（model/variant 派生的唯一来源）；catalog 不可用时为空对象。 */
  providers: Record<string, ProviderCatalogEntry>
  loading: boolean
  /** 工具清单加载错误（兼容既有展示）。 */
  error: string | null
  /** provider catalog 加载错误（fail-loud，不静默）。 */
  catalogError: string | null
}

export const MODE_OPTIONS: CustomAgentMode[] = ['primary', 'subagent', 'all']

export const createEmptyCustomAgent = (): CustomAgent => ({
  id: '',
  description: '',
  prompt: '',
  mode: 'primary',
  lock_model: false,
  model: '',
  variant: '',
  restrict_tools: false,
  allowed_tools: [],
  raw_frontmatter: {}
})
