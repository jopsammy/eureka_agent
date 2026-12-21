export type ApiServerConfig = {
  enabled: boolean
  host: string
  port: number
  apiKey: string
}

export type GetApiServerStatusResult = {
  running: boolean
  config: ApiServerConfig | null
  /**
   * F14d/SB8·F-1（D3）：本实例桥**实际** base URL（主进程经 sidecar 解析；env → sidecar 实际口
   * → 谱期望口（仅单实例基线，WARN）→ 不可解析 = null）。渲染层据此寻址，**不得**硬编码 8770。
   * 不可解析（null）时渲染层**失败关闭**（当轮不请求，下轮重试）。
   */
  bridgeBaseURL?: string | null
}

export type StartApiServerStatusResult =
  | {
      success: true
    }
  | {
      success: false
      error: string
    }

export type RestartApiServerStatusResult =
  | {
      success: true
    }
  | {
      success: false
      error: string
    }

export type StopApiServerStatusResult =
  | {
      success: true
    }
  | {
      success: false
      error: string
    }
