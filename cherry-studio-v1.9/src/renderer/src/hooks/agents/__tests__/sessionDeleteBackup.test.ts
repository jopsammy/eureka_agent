import { describe, expect, it, vi } from 'vitest'

import { buildSessionDeleteOptions } from '../sessionDeleteBackup'

describe('buildSessionDeleteOptions（D3 会话硬删备份参数）', () => {
  it('webdav host + s3 + 自选目录 → 构造 backup 形状', async () => {
    const resolvePath = vi.fn(async (target: string) => `resolved:${target}`)

    const options = await buildSessionDeleteOptions(
      {
        webdavHost: 'https://dav.example',
        webdavUser: 'u',
        webdavPass: 'p',
        webdavPath: '/x',
        s3: {
          endpoint: 'https://s3.example',
          region: 'r',
          bucket: 'b',
          accessKeyId: 'a',
          secretAccessKey: 's',
          skipBackupFile: false,
          autoSync: false,
          syncInterval: 0,
          maxBackups: 0
        },
        localBackupDir: 'D:/custom'
      },
      resolvePath
    )

    expect(options?.backup?.webdav).toEqual({
      webdavHost: 'https://dav.example',
      webdavUser: 'u',
      webdavPass: 'p',
      webdavPath: '/x'
    })
    expect(options?.backup?.s3?.endpoint).toBe('https://s3.example')
    expect(options?.backup?.s3?.bucket).toBe('b')
    expect(options?.backup?.localBackupDir).toBe('resolved:D:/custom')
    expect(resolvePath).toHaveBeenCalledWith('D:/custom')
  })

  it('无任何配置 → undefined（handler 仍扫默认目录）', async () => {
    const options = await buildSessionDeleteOptions({}, vi.fn())
    expect(options).toBeUndefined()
  })

  it('s3 缺 bucket → 不纳入 s3', async () => {
    const options = await buildSessionDeleteOptions(
      {
        s3: {
          endpoint: 'https://s3.example',
          region: '',
          bucket: '',
          accessKeyId: '',
          secretAccessKey: '',
          skipBackupFile: false,
          autoSync: false,
          syncInterval: 0,
          maxBackups: 0
        }
      },
      vi.fn()
    )
    expect(options).toBeUndefined()
  })

  it('locatePath 解析失败 → 留空、不抛（不阻断删除）', async () => {
    const resolvePath = vi.fn(async () => {
      throw new Error('resolve failed')
    })
    const options = await buildSessionDeleteOptions({ localBackupDir: 'D:/x' }, resolvePath)
    expect(options).toBeUndefined()
  })
})
