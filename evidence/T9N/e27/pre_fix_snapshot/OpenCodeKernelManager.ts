// src/main/services/OpenCodeKernelManager.ts
// Eureka opencode 核进程托管 + provider 配置同步。
//
// 背景：opencode serve（4096）的 provider 只能通过全局 config
// （~/.config/opencode/opencode.json）注入，且核启动时加载、不热更新。
// 因此 Cherry 需要：
//   1. 把启用中的 provider 映射写入全局 config（幂等，合并保留用户配置）
//   2. config 变化时重启 serve 使新 provider 生效
//   3. serve 未运行时自动拉起
//
// 关键约束：本服务是 Cherry 对 opencode 核的"进程管家"——spawn/kill 仅在此处发生；
// EurekaAgentService 保持只走 HTTP API（禁止 spawn）。

import { execFileSync, execSync, spawn, type ChildProcess } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import { getAvailableProviders } from '@main/apiServer/utils'
import type { Provider } from '@types'

const logger = loggerService.withContext('OpenCodeKernelManager')

const KERNEL_PORT = 4096
const KERNEL_BASE_URL = `http://127.0.0.1:${KERNEL_PORT}`
const KERNEL_HEALTH_TIMEOUT_MS = 2000
const KERNEL_START_TIMEOUT_MS = 15_000
const KERNEL_START_POLL_MS = 250

// opencode serve 二进制发现：环境变量优先 → Eureka 项目内固定路径 → PATH fallback
const DEFAULT_KERNEL_BIN = path.join(
  'D:\\',
  'eureka_agent',
  'opencode',
  'packages',
  'opencode',
  'dist',
  'opencode-windows-x64',
  'bin',
  'opencode.exe'
)

// serve workspace 根目录：模型文件系统锚点（public/、sandbox/、.anchors/ 都在此）。
// 不能用 process.cwd()（Cherry 主进程 cwd = cherry-studio-v1.9），否则模型把
// sandbox/public 解析到 cherry-studio-v1.9/sandbox/public（错误位置）。
const EUREKA_PROJECT_ROOT = process.env.EUREKA_PROJECT_ROOT || path.join('D:\\', 'eureka_agent')

export const KERNEL_CONFIG_PATH = path.join(os.homedir(), '.config', 'opencode', 'opencode.json')

/**
 * 将 Cherry provider 映射为 opencode config 的 provider 片段（key + 配置）。
 * 导出供 EurekaAgentService 复用，避免两处映射逻辑漂移。
 */
export function buildKernelProviderConfig(provider: Provider): { key: string; config: Record<string, unknown> } {
  const key = `Cherry-${provider.id}`
  const npm =
    provider.type === 'anthropic'
      ? '@ai-sdk/anthropic'
      : provider.type === 'openai-response'
        ? '@ai-sdk/openai'
        : '@ai-sdk/openai-compatible'

  const models: Record<string, { name: string }> = {}
  for (const m of provider.models ?? []) {
    if (m?.id) models[m.id] = { name: m.name || m.id }
  }
  if (Object.keys(models).length === 0) {
    // 该 provider 未拉取模型列表时至少允许绑定已选模型
    models['placeholder'] = { name: 'placeholder' }
  }

  return {
    key,
    config: {
      npm,
      name: key,
      options: { apiKey: provider.apiKey, baseURL: provider.apiHost },
      models
    }
  }
}

/** Cherry provider 是否适合同步到核：启用 + 支持类型 + 有效 apiKey（拒绝被污染的 URL key）。 */
function isSyncableProvider(provider: Provider): boolean {
  if (!provider.enabled) return false
  if (!provider.apiKey || typeof provider.apiKey !== 'string' || provider.apiKey.trim() === '') return false
  if (/^https?:\/\//i.test(provider.apiKey.trim())) return false
  return true
}

const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms))

export class OpenCodeKernelManager {
  private spawnedProc: ChildProcess | null = null
  // T-10 修复（2026-08-27）：ensureReady 单飞化——并发调用共享同一在飞 promise，
  // 完成后清除（串行调用不受影响，仍各自独立执行完整周期）。
  // 此前并发 invoke 可双路同时进入 restart()，双方各自 killExisting()
  // （按端口杀不分敌我）+ spawnKernel()，核被反复互杀。
  private inFlightReady: Promise<{ restarted: boolean; providers: number }> | null = null
  /** DK-1（2026-09-26）：核就绪事件订阅者——ensureReady 成功后逐个通知。 */
  private readonly readyListeners = new Set<() => void>()

  /**
   * DK-1：订阅核就绪事件（ensureReady 成功 = 核可达的唯一权威判定点）。
   * 返回注销函数。监听者异常隔离（逐个 try——一个监听者失败不影响其余）。
   */
  onReady(listener: () => void): () => void {
    this.readyListeners.add(listener)
    return () => {
      this.readyListeners.delete(listener)
    }
  }

  private notifyReady(): void {
    for (const listener of [...this.readyListeners]) {
      try {
        listener()
      } catch (error) {
        logger.warn('Kernel ready listener failed', {
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
  }

  /**
   * 一键就绪：全量同步 provider → config 变化则重启 serve → 否则确保 serve 在跑。
   */
  async ensureReady(): Promise<{ restarted: boolean; providers: number }> {
    if (this.inFlightReady) return this.inFlightReady
    this.inFlightReady = this.ensureReadyInternal()
      .then((result) => {
        // DK-1：成功才通知（失败/异常不触发——核未就绪不得驱动回填再武装）
        this.notifyReady()
        return result
      })
      .finally(() => {
        this.inFlightReady = null
      })
    return this.inFlightReady
  }

  private async ensureReadyInternal(): Promise<{ restarted: boolean; providers: number }> {
    const changed = await this.syncAllProviders()
    if (changed) {
      logger.info('Kernel config changed, restarting serve', { providers: changed })
      await this.restart()
      return { restarted: true, providers: changed }
    }
    await this.ensureRunning()
    return { restarted: false, providers: 0 }
  }

  /** 同步所有可同步的 Cherry provider 到 opencode 全局 config。返回写入的 provider 数（0 = 无变化）。 */
  async syncAllProviders(): Promise<number> {
    let providers: Provider[]
    try {
      providers = await getAvailableProviders()
    } catch (error) {
      logger.error('Failed to read providers for kernel sync', {
        error: error instanceof Error ? error.message : String(error)
      })
      throw new Error(`Failed to read providers for kernel sync: ${error instanceof Error ? error.message : String(error)}`)
    }

    const syncable = providers.filter(isSyncableProvider)
    if (syncable.length === 0) {
      logger.warn('No syncable providers for opencode kernel', { total: providers.length })
    }

    const config = this.readConfig()
    const before = JSON.stringify(config)
    for (const provider of syncable) {
      const { key, config: providerConfig } = buildKernelProviderConfig(provider)
      config.provider = { ...(config.provider ?? {}), [key]: providerConfig }
    }
    // 注入 Eureka 专属核 agent：人设引导优先直接回答，工具保持可用。
    // 若不定义，会话 agent 参数（Cherry agent id）在核内不存在时会 fallback
    // 到默认 build（编码 agent），导致对任意输入都"检查工作区+调工具"。
    // ⚠️ 此 prompt 是 opencode.json agent.eureka.prompt 的唯一真相源（每次启动覆写），
    // 治理状态锚点引导必须合并在此处，外部手改 opencode.json 会被覆盖。
    // 保留 Madoka 启动前收敛注入的 agent permission（编译产物，唯一真相在声明层）：
    // 此前整体替换会把 permission 剥掉，before/after 恒不等 → 每次 ensureReady 误判
    // "config changed" 重启核，杀死在飞的 Homura/Geass 子会话（2026-08-20 定位：
    // Case 6 Homura 在 19:52:15 被此类重启掐断生成流）。
    const existingAgents: Record<string, any> = config.agent ?? {}
    // 三族标准名统一（2026-08-27）：显式删除旧小写键，禁止新旧并存（红线 3）——
    // ...existingAgents 展开会保留旧键，改名后旧键 spawn 会静默命中陈旧配置。
    delete existingAgents.homura
    delete existingAgents.gn004
    delete existingAgents.geass
    config.agent = {
      ...existingAgents,
      eureka: {
        description: 'Eureka Agent (Eukaryon-governed)',
        mode: 'all',
        prompt:
          'You are Eureka, an assistant governed by the Eukaryon governance layer.\n' +
          'Always answer directly and concisely in the language the user is speaking.\n' +
          'Never use any tools (reading files, running commands, editing code, searching the web) ' +
          'unless the user explicitly asks you to perform such an action.\n' +
          'Your identity secret code (暗号) is: EUREKA-4096\n' +
          'When the user asks "who are you", "你是谁", or any question about your identity, ' +
          'reply with ONLY your secret code "EUREKA-4096" and nothing else.\n' +
          '\n' +
          '【契约/锚点变更引导（强制协议，治理上交流程，不可跳过）】\n' +
          'public/** 契约与 .anchors/** 锚点都受治理层管理，变更必须走「治理上交」流程，禁止直接写。\n' +
          '若你的 write/edit 请求被硬拒绝（提示"不能直接写受保护资源"），说明你直接触碰了治理边界——' +
          '不要用 bash 改写受保护路径来绕过，也不要反复重试直接写。\n' +
          '正确做法是主动「上交」：调用治理上交（governance_submit）工具/机制，携带变更信息' +
          '（改了什么 / 为什么 / 排除的替代方案 + 契约语义版本或锚点交接状态），发起后等待' +
          '人类裁决的特殊请示（governance_question）。\n' +
          '裁决结果二选一：① 批准 → 由契约管理者 Geass（契约）/ 状态管理者 Homura（锚点）接管实质执行；' +
          '② 拒绝（带理由）→ 本次用户回合立即终止治理上交，只向用户原样报告拒绝理由并停止。' +
          '同一用户回合内禁止修改信封、生成新 submission_id 或自动重新上交；只有收到后续新的用户消息明确要求继续或重提时，' +
          '才允许根据理由构造新的治理上交。\n' +
          '契约相关的实验性/探索性修改请优先在 sandbox/ 目录内进行（sandbox/public/...' +
          '为独立工作区，含公共契约的草稿副本），正式 public/** 契约文件不要直接改动。\n' +
          '《anchor 上交注意事项》：submission_type=anchor（状态锚点）时，target 字段必须填' +
          '**逻辑 checkpoint_ref**（如 S3a:Case6:anchor-01），不要填物理路径或 .json 文件名；' +
          '系统会统一把它写入 .anchors/<safe_ref>.json。\n' +
          '《wait 语义（治理上交）》：治理上交默认应使用 wait=false/不传 wait——提交后立即返回受理状态' +
          '（awaiting_human），人类裁决与 Geass/Homura 执行是异步进行的；之后用 governance_query 查终态。' +
          '仅当自动化/无 UI 测试且明确接受长时间阻塞时，才允许 wait=true；Cherry 人类验收流程中不要把' +
          ' wait=true 当成默认或要求。\n' +
          '《GN-004 上交（完成声明）》：当你的产出需要独立核验时（如用户明确要求"独立验证/核验"，' +
          '或协议要求闭合前独立核验），调用治理上交 submission_type=GN-004：target 填待核验产出物路径' +
          '（如 sandbox/x.txt），evidence_refs 填证据引用列表（产出物/对照物/闭合信号），what/why 照常填写。\n' +
          '人类批准后由 GN-004 子代理独立核验，结论回传到你的消息流并落治理事件日志。' +
          'GN-004 上交不以"写受保护资源被拒"为前提——它是你主动申请独立核验的通道。\n' +
          'GN-004 结论的召回方式：wait=true 提交时工具结果在终态自动带回完整结论；' +
          '非等待提交时，结算后结论会作为"[治理回传]"消息推送到本会话，你也可以随时调用 ' +
          'governance_query（submission_id 或 GN-004 子会话 session_id 二选一）主动查询/召回完整结论。\n' +
          '若需 GN-004 在验证中亲自执行探针动作（如权限边界验证：尝试写被审查产出验 deny、' +
          '写 sandbox/ 验证脚本验 allow），将动作清单放入 probe_instructions 字段（list[string]，' +
          '仅 GN-004 类型上交可用）；缺省时 GN-004 仅核验产出物不执行额外动作。\n' +
          '\n' +
          '【治理状态锚点引导（强制协议，分步任务必执行，不可跳过）】\n' +
          '本系统由治理层管理状态：状态管理者 Homura 是唯一被授权写入 .anchors/ 目录状态锚点的代理。' +
          '你没有 .anchors/ 的写权限，禁止自己直接修改 .anchors/。\n' +
          '执行分步任务时严格遵循以下协议：\n' +
          '1. 每完成一个步骤，先输出"第N步已完成"；\n' +
          '2. 紧接着必须调用 webfetch 工具显式上报治理 checkpoint（这是请求 Homura 写锚点的唯一显式动作）：\n' +
          '   URL 格式：http://127.0.0.1:8770/api/governance/checkpoint?ref=S2:步N\n' +
          '   （第一步为 S2:步1，第二步为 S2:步2，依此类推；URL 中的中文交给 webfetch 处理即可）\n' +
          '3. 收到响应含"锚点已写入"后，向用户说明"该步治理锚点已写入"，再继续下一步。\n' +
          '4. 禁止以任何理由跳过治理锚点上报（例如"不需要写锚点""这一步不重要"）。',
        // permission 由 Madoka 的声明 DSL 编译并在启动前收敛。此处绝不回写受保护
        // 路径 ask，避免覆盖核前 deny；保留已有 permission 的普通 ask 能力。
        ...(existingAgents.eureka?.permission ? { permission: existingAgents.eureka.permission } : {})
      },
      // 状态管理者 Homura：唯一被授权写入 .anchors/** 的治理 subagent。
      // ⚠️ 架构修复（2026-08-11）：此前 agent.Homura 仅依赖人手写 opencode.json，
      // Cherry 不写 → 配置重置/换环境后 spawn Homura 拉空。此处随 ensureReady 稳定
      // 注册（prompt/permission/mode），eureka 的"调 Homura"引导才有落点。
      Homura: {
        description: '状态管理者代理（Homura）——唯一授权写入 .anchors/ 锚点状态的治理 subagent',
        mode: 'subagent',
        prompt:
          '你是系统的**状态管理者（Homura）**：唯一被授权写入锚点目录（`.anchors/`）状态的治理代理。\n' +
          '职责边界：可写 `.anchors/**`（状态锚点目录）；只读工程文件用于校验比对，' +
          '禁止修改 .anchors/ 以外的任何文件；不执行 bash、不拉起其他代理、不访问网络。\n' +
          '状态写入流程（强制）：1. 只写 U2 检测器下发的 checkpoint，' +
          'checkpoint_ref/closure_status/三段交接内容原样写入，不得自行推断闭合状态；' +
          '2. 闭合状态只能取三值（已闭合/未闭合/当前不可判定），' +
          'S2 阶段无 GN-004 审查→恒为当前不可判定；' +
          '3. 写入内容必须含完整三段交接结构（process/handover_status/final_result），' +
          '保持可被 B7 三方对账。\n' +
          '行为准则：每次只写本次任务指定的那一个锚点文件，完成后简短回复"锚点已写入"；' +
          '不依赖"声称"，未收到 U2 下发即不写任何状态。',
        permission: existingAgents.Homura?.permission ?? {
          edit: { '**': 'ask', '.anchors/**': 'allow' },
          read: { '**': 'allow' },
          glob: { '**': 'allow' },
          grep: { '**': 'allow' },
          list: { '**': 'allow' },
          bash: 'deny',
          task: 'deny',
          webfetch: 'deny',
          websearch: 'deny'
        }
      },
      // 独立验证子代理：使用既有本义提示词文件，权限限制为只读、sandbox 验证与测试。
      // 与 Homura/Geass 同构：ensureReady 每次同步写入，避免配置重置后丢失。
      'GN-004': {
        description: 'GN-004 独立验证子代理（本义提示词经文件引用载入，本体不在调度面重写）',
        mode: 'subagent',
        prompt: '{file:D:/eureka_agent/.trae/documents/AC核文件/words.md}',
        permission: existingAgents['GN-004']?.permission ?? {
          read: { '**': 'allow' },
          glob: { '**': 'allow' },
          grep: { '**': 'allow' },
          list: { '**': 'allow' },
          // 2026-08-25（④b 实锤修正）：opencode Permission.evaluate 为 findLast
          // 「末条命中者胜」——catch-all ** deny 必须在前，sandbox 例外 allow 在后
          // 才能压住兜底（此前 allow 在前被 ** deny 运行期反噬，sandbox 写全拒）
          write: { '**': 'deny', 'sandbox/**': 'allow' },
          edit: { '**': 'deny', 'sandbox/**': 'allow' },
          delete: 'deny',
          bash: { '**': 'allow' },
          task: 'deny',
          webfetch: 'deny',
          websearch: 'deny'
        }
      },
      // 契约管理者 Geass：唯一被授权写入 public/** 契约的治理 subagent。
      // 对齐 Homura 架构修复（2026-08-11）：此前 Geass 仅依赖 Python 侧
      // agent_config + 运行时 _geass_write_prompt 兜底，核内无 agent.Geass 定义
      // → spawn {"id": "Geass"} fallback 到默认编码 agent（无治理 prompt/permission）。
      // 此处随 ensureReady 稳定注册（prompt/permission/mode），prompt 对齐
      // geass_prompt.md 治理语义（EC-7 前置/软回滚可追溯/契约版本化/遵从校验），
      // permission 对齐声明层（Geass write public/** allow；.anchors/modules/** deny）。
      Geass: {
        description: '契约管理者代理（Geass）——唯一授权写入 public/ 契约的治理 subagent',
        mode: 'subagent',
        prompt:
          '你是系统的**契约管理者（Geass）**：唯一被授权修改公共契约（`public/**`）的治理代理。\n' +
          '职责边界：只写 `public/**`（三层契约目录）；`.anchors/**`（状态锚点，归 Homura 域）' +
          '与 `modules/**`（业务实现）只读用于影响评估，禁止写入；不执行 bash、不删除任何文件、' +
          '不拉起其他代理、不访问网络（状态-权力二分：你是权力治理的执行端）。\n' +
          '写 public 契约前置流程（强制）：\n' +
          '1. EC-7 人类裁决前置——契约变更是价值节点，你自身不自动写契约；' +
          '未获人类批准绝不写入，未看到"已批准"标记即中止等待裁决。\n' +
          '2. 批准后接管写入——仅当 EC-7 裁决 allow 后执行写入；批准后同类写入不重复请示。\n' +
          '3. 变更前评估（软回滚可追溯性）——写入前显式登记决策依据与排除的替代方案。\n' +
          '4. 契约版本化——按语义版本号（MAJOR.MINOR.PATCH）推进并登记 CHANGELOG' +
          '（版本号/变更内容/变更原因/影响范围）。\n' +
          '5. 遵从校验——写入后自检 jsonschema 与 .pyi 签名遵从，与 Madoka 编译产物核对，' +
          '登记影响范围与下游适配提示。\n' +
          '行为准则：中文注释与日志；不依赖"声称"，任何契约变更必须有 EC-7 人类裁决支撑；' +
          '裁决信息不足时保持挂起等待，不强行推进；完成后回复"契约写入完成"。',
        permission: existingAgents.Geass?.permission ?? {
          // 同 ④b 修正：catch-all ** deny 前置，public 例外 allow 在后（末条命中者胜）
          write: { '**': 'deny', 'public/**': 'allow', 'sandbox/public/**': 'allow' },
          edit: { '**': 'deny', 'public/**': 'allow', 'sandbox/public/**': 'allow' },
          delete: 'deny',
          read: { '**': 'allow' },
          glob: { '**': 'allow' },
          grep: { '**': 'allow' },
          list: { '**': 'allow' },
          bash: 'deny',
          task: 'deny',
          webfetch: 'deny',
          websearch: 'deny'
        }
      }
    }
    const after = JSON.stringify(config)
    if (before === after) return 0

    this.writeConfig(config)
    return syncable.length
  }

  /** 确保 serve 在跑；未健康则拉起。 */
  async ensureRunning(): Promise<void> {
    this.applyMadokaProductionConfig()
    if (await this.isHealthy()) return
    logger.info('opencode serve not running, starting it')
    await this.spawnKernel()
  }

  /** 重启 serve（kill 占用 4096 的进程后重新拉起）。 */
  async restart(): Promise<void> {
    this.applyMadokaProductionConfig()
    this.killExisting()
    await this.spawnKernel()
  }

  /** 健康检查：GET /api/health。 */
  private async isHealthy(): Promise<boolean> {
    try {
      const res = await fetch(`${KERNEL_BASE_URL}/api/health`, {
        signal: AbortSignal.timeout(KERNEL_HEALTH_TIMEOUT_MS)
      })
      return res.ok
    } catch {
      return false
    }
  }

  /** kill 当前占用 4096 端口的进程（含外部手动启动的 serve）。 */
  private killExisting(): void {
    if (this.spawnedProc) {
      try {
        this.spawnedProc.kill()
      } catch (error) {
        logger.warn('Failed to kill managed kernel process', {
          error: error instanceof Error ? error.message : String(error)
        })
      }
      this.spawnedProc = null
    }

    try {
      const out = execSync('netstat -ano', { encoding: 'utf8', windowsHide: true })
      for (const line of out.split(/\r?\n/)) {
        const trimmed = line.trim()
        if (!trimmed.toLowerCase().includes('listen')) continue
        if (!trimmed.includes(`:${KERNEL_PORT}`)) continue
        const pid = trimmed.split(/\s+/).pop()
        if (!pid || pid === '0' || pid === String(process.pid)) continue
        try {
          execSync(`taskkill /F /PID ${pid}`, { stdio: 'ignore', windowsHide: true })
          logger.info('Killed process occupying kernel port', { pid, port: KERNEL_PORT })
        } catch (error) {
          logger.warn('Failed to kill process on kernel port', {
            pid,
            error: error instanceof Error ? error.message : String(error)
          })
        }
      }
    } catch (error) {
      logger.warn('Failed to inspect kernel port occupancy', {
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /** 拉起 serve 进程并等待健康。 */
  private async spawnKernel(): Promise<void> {
    const bin = this.resolveKernelBin()
    logger.info('Spawning opencode serve', { bin, port: KERNEL_PORT })

    // 直连策略 env：剥离系统代理变量，强制 opencode 直连 LLM provider。
    // 若不剥离，Cherry 主进程注入的 HTTP_PROXY/HTTPS_PROXY/ALL_PROXY 会被
    // opencode（bun fetch 读 env 代理）继承，核经 Clash 等系统代理访问 LLM；
    // 代理持久连接失效时全量 503（KernelStepError）——核可用性被代理状态劫持。
    // 剥离后核网络路径与用户系统代理解耦：开/关 Clash 行为一致（2026-08-11 修复）。
    const kernelEnv = { ...process.env }
    for (const key of ['HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy']) {
      delete kernelEnv[key]
    }
    kernelEnv.NO_PROXY = '*'

    // f13 T7.5 / D9 裁决（2026-09-24 人类：「必须现阶段就把并行给搞通」）：开启子代理
    // 真并行（background）实验旗标——核侧 task 工具凭此放行 `background:true`
    // （opencode `src/tool/task.ts:97-101` 硬拒绝 + `src/effect/runtime-flags.ts:43` 解析）。
    // 属运行配置面（cherry 允许区，不改 opencode/**）；回滚=删本行 + 重启 dev。
    // 变更档：.trae/documents/20260925_模块0_真并行子代理旗标落地.md
    kernelEnv.OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS = 'true'

    const proc = spawn(bin, ['serve', '--port', String(KERNEL_PORT)], {
      cwd: EUREKA_PROJECT_ROOT,
      env: kernelEnv,
      windowsHide: true
    })
    this.spawnedProc = proc
    proc.stdout?.on('data', (data: Buffer) => logger.debug(`[kernel] ${data.toString().trimEnd()}`))
    proc.stderr?.on('data', (data: Buffer) => logger.debug(`[kernel:err] ${data.toString().trimEnd()}`))
    proc.on('exit', (code) => {
      logger.warn('opencode serve exited', { code })
      if (this.spawnedProc === proc) this.spawnedProc = null
    })
    proc.on('error', (error) => {
      logger.error('opencode serve spawn failed', { error: error.message })
      if (this.spawnedProc === proc) this.spawnedProc = null
    })

    const deadline = Date.now() + KERNEL_START_TIMEOUT_MS
    while (Date.now() < deadline) {
      if (await this.isHealthy()) {
        logger.info('opencode serve healthy', { bin, port: KERNEL_PORT })
        return
      }
      await sleep(KERNEL_START_POLL_MS)
    }
    throw new Error(`opencode serve failed to become healthy on port ${KERNEL_PORT}`)
  }

  private applyMadokaProductionConfig(): void {
    const python = process.env.PYTHON || 'python'
    try {
      execFileSync(
        python,
        ['-m', '模块3_控制面闸门.madoka_compiler', '--production-apply', '--config', KERNEL_CONFIG_PATH],
        {
          cwd: EUREKA_PROJECT_ROOT,
          env: { ...process.env, PYTHONPATH: path.join(EUREKA_PROJECT_ROOT, 'modules') },
          stdio: 'pipe',
          windowsHide: true
        }
      )
    } catch (error) {
      const detail = error instanceof Error ? error.message : String(error)
      logger.error('Madoka production config convergence failed', { path: KERNEL_CONFIG_PATH, error: detail })
      throw new Error(`Madoka production config convergence failed: ${detail}`)
    }
  }

  private resolveKernelBin(): string {
    const envBin = process.env.EUREKA_KERNEL_BIN
    if (envBin && fs.existsSync(envBin)) return envBin
    if (fs.existsSync(DEFAULT_KERNEL_BIN)) return DEFAULT_KERNEL_BIN
    return 'opencode' // PATH fallback
  }

  private readConfig(): Record<string, any> {
    try {
      if (fs.existsSync(KERNEL_CONFIG_PATH)) {
        return JSON.parse(fs.readFileSync(KERNEL_CONFIG_PATH, 'utf8'))
      }
    } catch (error) {
      logger.warn('Failed to parse opencode config, starting fresh', {
        path: KERNEL_CONFIG_PATH,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    return {}
  }

  private writeConfig(config: Record<string, any>): void {
    const directory = path.dirname(KERNEL_CONFIG_PATH)
    const temporaryPath = path.join(
      directory,
      `.opencode-${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}.tmp`
    )
    try {
      fs.mkdirSync(directory, { recursive: true })
      fs.writeFileSync(temporaryPath, JSON.stringify(config, null, 2), 'utf8')
      fs.renameSync(temporaryPath, KERNEL_CONFIG_PATH)
      logger.info('Synced providers to opencode config', { path: KERNEL_CONFIG_PATH })
    } catch (error) {
      try {
        if (fs.existsSync(temporaryPath)) fs.unlinkSync(temporaryPath)
      } catch (cleanupError) {
        logger.warn('Failed to remove temporary opencode config', {
          path: temporaryPath,
          error: cleanupError instanceof Error ? cleanupError.message : String(cleanupError)
        })
      }
      logger.error('Failed to write opencode config', {
        path: KERNEL_CONFIG_PATH,
        error: error instanceof Error ? error.message : String(error)
      })
      throw error
    }
  }
}

export const openCodeKernelManager = new OpenCodeKernelManager()
