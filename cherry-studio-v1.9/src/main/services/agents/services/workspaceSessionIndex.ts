/**
 * ⚠️ 2026-11-16 已降级为「迁移/历史对照」模块：listSessions 热路径不再读取本模块。
 * 现行列表源 = `workspaceSessionDirectory.ts`（workspace 级 SQLite 会话目录）。
 * 本文件保留仅供旧 JSONL 迁移/回归对照，禁止重新接回 list 热路径。
 *
 * E62（F14d/SB8/L4）工程仓级会话索引——跨实例「同仓一致」的共享源（B 案）。
 *
 * 变更档：.trae/documents/20261002_模块0_会话工程仓维度E62.md §2.1-3；
 * 蓝图：plans/02 §四（B 案：add-only，列表面一致 / 内容面隔离）。
 *
 * 语义：
 * - 落点 = `<workspace_key>/.eureka/sessions.index.jsonl`（用户工程仓内运行时数据，
 *   plans/02 §四 T-8 已显式登记为运行时数据落点）；每工程仓一个，append-only。
 * - 写侧三路径（SessionService）：createSession 成功后 append；deleteSession 后
 *   tombstone（deleted:true 行）；updateSession 搬仓 = 旧仓 tombstone + 新仓 append。
 * - 读侧：按 workspaceKey 惰性读一次入内存缓存（M3：列表查询零新增每次 I/O）；
 *   同 id last-wins；deleted 剔除；半行（截断 JSON）跳过记 warn（fail-loud 留痕，
 *   不静默吞没也不毒化整索引——变更档 §2.3 已知边界）。
 * - 「远端行」消费语义：列表面可见（listSessions 合并）、内容面隔离（本地
 *   getSession 404——本地 DB 无行即天然成立，无额外实现）。
 *
 * 已知边界（变更档 §2.3 登记）：
 * - 多实例并发 append 同一 jsonl：node fs.appendFile 无跨进程原子保证——会话创建
 *   低频，风险低；读侧半行容错兜底。
 * - 缓存惰性读一次：同进程运行期内其他实例新增的远端行需下一进程周期可见
 *   （B 案索引陈旧固有边界）。
 * - 索引是投影不是真相源：写侧失败 warn 留痕、不阻断主流程（本地 DB 为权威）。
 */
import * as fs from 'node:fs'
import * as path from 'node:path'

import { loggerService } from '@logger'

const logger = loggerService.withContext('WorkspaceSessionIndex')

/** B 案行 schema（变更档 §2.1-3）。accessible_paths 存数组（jsonl 行自身 JSON 化）。 */
export interface WorkspaceSessionIndexRow {
  id: string
  agent_id: string
  agent_type: string
  name: string
  accessible_paths: string[]
  model: string
  source: string | null
  parent_session_id: string | null
  created_at: string
  updated_at: string
  workspace_key: string | null
  /** 写入实例标签（plans/02 §2.2 归属可辨；E60 机制就绪前可缺席） */
  instanceTag?: string
  /** 墓碑标记：true = 该 id 已删除，读侧剔除 */
  deleted?: boolean
}

/** instanceTag 来源：E60/E59 的 runtime_ports 机制就绪前以 env 为可选来源。 */
const instanceTag = (): string => process.env.EUREKA_INSTANCE_TAG ?? ''

/**
 * 索引合并保护阈值（2026-11-16 故障修复）：索引是 add-only 投影，历史实现把
 * kernel-mirror / 子会话也写入，单仓可膨胀到 10^5 行；listSessions 远端合并
 * 会把全部行展开，触发 `Maximum call stack size exceeded`（左侧会话列表 500）。
 * 超过阈值时跳过远端合并（本地 DB 仍是真相源），并记录告警。
 */
export const WORKSPACE_INDEX_MERGE_MAX_BYTES = 8 * 1024 * 1024

export function isWorkspaceIndexOversized(workspaceKey: string): boolean {
  try {
    return fs.statSync(workspaceIndexPath(workspaceKey)).size > WORKSPACE_INDEX_MERGE_MAX_BYTES
  } catch {
    return false
  }
}

/** 归一化 workspace_key（正斜杠形态）→ 索引文件物理路径。 */
export function workspaceIndexPath(workspaceKey: string): string {
  // win32 下 key 为小写正斜杠形态——Windows 文件系统大小写不敏感，反斜杠化后有效；
  // POSIX 下 key 保留段大小写与正斜杠，replace 为 no-op。
  const native = workspaceKey.replace(/\//g, path.sep)
  return path.join(native, '.eureka', 'sessions.index.jsonl')
}

/**
 * 折叠态缓存：workspaceKey → (id → 生效行)。
 * 已完成 last-wins 与 deleted 剔除，读侧直接消费；写侧 append 后增量 apply
 * （M3：每 key 每进程只读一次文件，列表查询零新增每次 I/O）。
 */
const foldedCache = new Map<string, Map<string, WorkspaceSessionIndexRow>>()

/** 单行折叠进缓存（last-wins + deleted 剔除语义的唯一实现，读写两侧共用）。 */
function foldRowInto(cache: Map<string, WorkspaceSessionIndexRow>, row: WorkspaceSessionIndexRow): void {
  if (row.deleted === true) {
    cache.delete(row.id)
  } else {
    cache.set(row.id, row)
  }
}

/** 惰性读一次入缓存（文件不存在/不可读 = 空折叠态，warn 留痕不炸）。 */
function foldedRowsOf(workspaceKey: string): Map<string, WorkspaceSessionIndexRow> {
  const cached = foldedCache.get(workspaceKey)
  if (cached) return cached

  const fresh = new Map<string, WorkspaceSessionIndexRow>()
  const file = workspaceIndexPath(workspaceKey)
  try {
    if (fs.existsSync(file)) {
      const content = fs.readFileSync(file, 'utf-8')
      const lines = content.split('\n')
      for (let i = 0; i < lines.length; i++) {
        const line = lines[i]!.trim()
        if (line === '') continue
        try {
          const parsed = JSON.parse(line) as WorkspaceSessionIndexRow
          if (typeof parsed?.id !== 'string' || parsed.id === '') continue
          foldRowInto(fresh, parsed)
        } catch {
          // 半行（截断 JSON / 并发写竞态）：跳过记 warn（fail-loud 留痕）
          logger.warn('workspace session index: skip malformed line (half-written JSON?)', {
            file,
            line: i + 1,
            preview: line.slice(0, 80)
          })
        }
      }
    }
  } catch (error) {
    logger.warn('workspace session index: read failed, treating as empty', {
      file,
      error: error instanceof Error ? error.message : String(error)
    })
  }

  foldedCache.set(workspaceKey, fresh)
  return fresh
}

/** 追加写（add-only）+ 缓存增量 apply。失败 warn 不上抛（投影非真相源）。 */
function appendLine(workspaceKey: string, row: WorkspaceSessionIndexRow): void {
  const file = workspaceIndexPath(workspaceKey)
  try {
    fs.mkdirSync(path.dirname(file), { recursive: true })
    fs.appendFileSync(file, `${JSON.stringify(row)}\n`, 'utf-8')
    foldRowInto(foldedRowsOf(workspaceKey), row)
  } catch (error) {
    logger.warn('workspace session index: append failed (projection drift tolerated, DB is truth)', {
      file,
      sessionId: row.id,
      error: error instanceof Error ? error.message : String(error)
    })
  }
}

/** createSession / updateSession（新仓）投影：追加生效行。 */
export function appendWorkspaceSessionIndex(workspaceKey: string, row: WorkspaceSessionIndexRow): void {
  const tag = instanceTag()
  appendLine(workspaceKey, tag ? { ...row, instanceTag: tag } : row)
}

/**
 * F-04（2026-11-09）：幂等追加——若折叠态当前生效行与目标行「关键字段」一致则跳过写。
 *
 * 目的：改名 / 子会话登记 / 核镜像登记可能因 SSE 重放、subagent-start 重复消费、桥接
 * 重试而重复触发；直接 append 会让 jsonl 无界增长（折叠后生效行仍为 1，但物理行虚增）。
 * 本函数只比较**语义字段**（不含 updated_at / instanceTag），避免把「时间戳变化」误判为
 * 「内容变化」。语义未变 ⇒ 不写（读侧 last-wins 结果恒等），语义变化 ⇒ 追加一行。
 *
 * 返回 true = 实际追加；false = 未变跳过。失败隔离沿用 appendLine（warn 容忍，不上抛）。
 */
export function appendWorkspaceSessionIndexIfChanged(
  workspaceKey: string,
  row: WorkspaceSessionIndexRow
): boolean {
  const prev = foldedRowsOf(workspaceKey).get(row.id)
  if (prev && isIndexRowSemanticallyEqual(prev, row)) {
    return false
  }
  const tag = instanceTag()
  appendLine(workspaceKey, tag ? { ...row, instanceTag: tag } : row)
  return true
}

/** 索引行语义等价：只比内容字段，不比 updated_at / instanceTag（时间戳非语义）。 */
function isIndexRowSemanticallyEqual(a: WorkspaceSessionIndexRow, b: WorkspaceSessionIndexRow): boolean {
  if (a.deleted !== b.deleted) return false
  if (a.deleted === true) return a.id === b.id
  return (
    a.id === b.id &&
    a.agent_id === b.agent_id &&
    a.agent_type === b.agent_type &&
    a.name === b.name &&
    a.model === b.model &&
    a.source === b.source &&
    a.parent_session_id === b.parent_session_id &&
    a.workspace_key === b.workspace_key &&
    pathsEqual(a.accessible_paths, b.accessible_paths)
  )
}

function pathsEqual(a: string[] | undefined, b: string[] | undefined): boolean {
  const la = Array.isArray(a) ? a : []
  const lb = Array.isArray(b) ? b : []
  if (la.length !== lb.length) return false
  for (let i = 0; i < la.length; i++) {
    if (la[i] !== lb[i]) return false
  }
  return true
}

/** deleteSession / updateSession（旧仓）投影：追加墓碑行（deleted:true）。 */
export function tombstoneWorkspaceSessionIndex(
  workspaceKey: string,
  row: Pick<WorkspaceSessionIndexRow, 'id' | 'agent_id' | 'agent_type' | 'workspace_key'>
): void {
  appendLine(workspaceKey, {
    id: row.id,
    agent_id: row.agent_id,
    agent_type: row.agent_type,
    name: row.id,
    accessible_paths: [],
    model: '',
    source: null,
    parent_session_id: null,
    created_at: '',
    updated_at: new Date().toISOString(),
    workspace_key: row.workspace_key ?? workspaceKey,
    deleted: true
  })
}

/**
 * 远端行读取：该仓索引中本地无行的生效行（「另一实例」写入的共享源）。
 * 列表面可见、内容面隔离（消费方 = listSessions 合并；getSession 不改）。
 */
export function listRemoteWorkspaceSessions(
  workspaceKey: string,
  excludeLocalIds: Iterable<string>
): WorkspaceSessionIndexRow[] {
  const exclude = new Set(excludeLocalIds)
  const folded = foldedRowsOf(workspaceKey)
  const remote: WorkspaceSessionIndexRow[] = []
  for (const [id, row] of folded) {
    if (exclude.has(id)) continue // 本地有行 = 本地行权威（DB 真相源）
    if (row.workspace_key !== null && row.workspace_key !== workspaceKey) continue // 不串仓
    remote.push(row)
  }
  void remote.sort((a, b) => (a.created_at < b.created_at ? 1 : a.created_at > b.created_at ? -1 : 0))
  return remote
}

/** 测试隔离：清空折叠缓存（生产无消费者）。 */
export function resetWorkspaceSessionIndexCacheForTests(): void {
  foldedCache.clear()
}
