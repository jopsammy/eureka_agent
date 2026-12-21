import type { SessionDeleteOptions } from '@renderer/api/agent'
import type { S3Config } from '@renderer/types'

export interface SessionBackupSettingsSnapshot {
  webdavHost?: string
  webdavUser?: string
  webdavPass?: string
  webdavPath?: string
  s3?: S3Config
  localBackupDir?: string
}

/**
 * 会话硬删的备份清理参数构造（纯逻辑，供 useSessions.deleteSession 复用/测试）：
 * - WebDAV：`webdavHost` 非空才纳入（复用 settings 的 webdav* 字段）；
 * - S3：`endpoint` + `bucket` 均非空才纳入；
 * - 本地自选目录：非空时经 `resolvePath` 归一（失败留空，不阻断删除）；
 *   handler 侧始终保留默认 temp backupDir。
 * 无任何配置 → 返回 undefined（handler 仍扫默认目录并登记 remote_backup_config_absent）。
 */
export async function buildSessionDeleteOptions(
  settings: SessionBackupSettingsSnapshot,
  resolvePath: (path: string) => Promise<string>
): Promise<SessionDeleteOptions | undefined> {
  const backup: NonNullable<SessionDeleteOptions['backup']> = {}

  const webdavHost = typeof settings.webdavHost === 'string' ? settings.webdavHost.trim() : ''
  if (webdavHost) {
    backup.webdav = {
      webdavHost,
      webdavUser: settings.webdavUser,
      webdavPass: settings.webdavPass,
      webdavPath: settings.webdavPath
    }
  }

  const s3 = settings.s3
  if (s3 && typeof s3.endpoint === 'string' && s3.endpoint.trim() !== '' && typeof s3.bucket === 'string' && s3.bucket.trim() !== '') {
    backup.s3 = s3
  }

  const localBackupDir = typeof settings.localBackupDir === 'string' ? settings.localBackupDir.trim() : ''
  if (localBackupDir) {
    try {
      const resolved = await resolvePath(localBackupDir)
      if (resolved) backup.localBackupDir = resolved
    } catch {
      // 解析失败：留空（不阻断删除）
    }
  }

  return Object.keys(backup).length > 0 ? { backup } : undefined
}
