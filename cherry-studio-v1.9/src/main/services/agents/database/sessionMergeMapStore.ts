/**
 * session_merge_0005.json 映射快照存取（data_0005 渲染层缓存失效的权威源）
 *
 * data_0005 迁移合并存量脏行后，被删行 topicId 对应的渲染层 Dexie 缓存与 store 键
 * 需在迁移后首轮启动时失效重建（冻结条款第 3 步）。主进程把合并映射落盘为本快照，
 * 渲染层经 IPC（AgentSession_GetSessionMergeMap）拉取消费：
 *   - Dexie message_blocks 中 metadata.topicId = `agent-session:{removedId}` 的行
 *     重指到主行 topicId（主行历史以 opencode 内核为权威源经 fetchMessages 重建）；
 *   - Redux store 键为内存态，重启自清。
 * 消费完成后渲染层回调 MarkSessionMergeMapApplied 写入 appliedAt（幂等：不再重复消费）。
 *
 * 数据目录解析优先级：环境变量 AGENTS_DB_DATA_DIR（CLI 演练/真实库执行注入，
 * 避免污染真实 Data 目录或反向写错目录）> electron app.getPath('userData')/Data。
 */

import fs from 'node:fs/promises'
import path from 'node:path'

export const MERGE_MAP_FILENAME = 'session_merge_0005.json'

export interface SessionMergeEntry {
  kernelId: string
  keptId: string
  removedId: string
  /** 定主判据（msg_count / ext_refs / parent_activity / self_updated / id_tiebreak） */
  rule: string
}

export interface SessionMergeSnapshot {
  version: number
  createdAt: string
  /** 渲染层消费完成时间戳；null = 待消费 */
  appliedAt: string | null
  merges: SessionMergeEntry[]
}

export function resolveMergeMapPath(syncDataDir: string): string {
  return path.join(syncDataDir, MERGE_MAP_FILENAME)
}

/**
 * 解析映射快照所在 Data 目录。electron 上下文外（CLI/测试）且未注入
 * AGENTS_DB_DATA_DIR 时抛错——由调用方决定是否降级（迁移内 catch 后仅告警）。
 */
export async function resolveDataDir(): Promise<string> {
  if (process.env.AGENTS_DB_DATA_DIR) {
    return process.env.AGENTS_DB_DATA_DIR
  }
  const electron = (await import('electron')) as unknown as {
    app?: { getPath: (name: string) => string }
    default?: { app?: { getPath: (name: string) => string } }
  }
  const app = electron.app ?? electron.default?.app
  if (!app?.getPath) {
    throw new Error('sessionMergeMapStore: electron app unavailable; set AGENTS_DB_DATA_DIR for non-electron contexts')
  }
  return path.join(app.getPath('userData'), 'Data')
}

/**
 * 写入合并快照（幂等：文件已存在时保留原件返回 false——原快照即核快照证据）。
 */
export async function writeMergeSnapshot(merges: SessionMergeEntry[]): Promise<boolean> {
  const dataDir = await resolveDataDir()
  await fs.mkdir(dataDir, { recursive: true })
  const filePath = resolveMergeMapPath(dataDir)

  try {
    await fs.access(filePath)
    return false
  } catch {
    // 文件不存在，继续写入
  }

  const snapshot: SessionMergeSnapshot = {
    version: 10005,
    createdAt: new Date().toISOString(),
    appliedAt: null,
    merges
  }
  await fs.writeFile(filePath, JSON.stringify(snapshot, null, 2), 'utf-8')
  return true
}

/**
 * 读取合并快照；文件不存在或损坏返回 null。
 */
export async function readMergeSnapshot(): Promise<SessionMergeSnapshot | null> {
  const dataDir = await resolveDataDir()
  const filePath = resolveMergeMapPath(dataDir)
  try {
    const raw = await fs.readFile(filePath, 'utf-8')
    const parsed = JSON.parse(raw) as SessionMergeSnapshot
    if (!parsed || !Array.isArray(parsed.merges)) return null
    return parsed
  } catch {
    return null
  }
}

/**
 * 标记渲染层消费完成（appliedAt 时间戳）。返回是否成功推进。
 */
export async function markMergeSnapshotApplied(): Promise<boolean> {
  const snapshot = await readMergeSnapshot()
  if (!snapshot || snapshot.appliedAt) return false
  snapshot.appliedAt = new Date().toISOString()
  const dataDir = await resolveDataDir()
  await fs.writeFile(resolveMergeMapPath(dataDir), JSON.stringify(snapshot, null, 2), 'utf-8')
  return true
}
