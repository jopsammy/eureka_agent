/**
 * 搜索与文件配置纯函数测试（无 React 挂载 → jsdom `renderer` project，AGENTS §4.8 例外）。
 *
 * 覆盖：默认 / 合法文档 / legacy provider 归一 / 非法回落 / 序列化 round-trip /
 *       defaultRoot 首次加载辅助纯函数 / 上传编排 wiring。
 * 契约：`<root>/.eureka/config/search_and_files.json`（revision 1，不含密钥；
 *       搜索方案 revision 2：free | deepseek，旧值 auto|exa|parallel 归一为 free）。
 */
import { describe, expect, it, vi } from 'vitest'

import {
  ATTACHMENT_PURPOSES,
  DEFAULT_SEARCH_FILES_INPUT,
  FETCH_PROVIDERS,
  LEGACY_SEARCH_PROVIDERS,
  SEARCH_PROVIDERS,
  UPLOAD_PROVIDER_UNAVAILABLE_CODE,
  buildSearchFilesDraft,
  formatUploadError,
  isAcceptableSearchProvider,
  normalizeSearchProvider,
  parseSearchFilesConfig,
  resolveInitialEurekaRoot,
  runEurekaFileUpload,
  serializeSearchFilesConfig,
  validateSearchFilesInput,
  type SearchFilesInput
} from '../EurekaConfigSettings'

describe('parseSearchFilesConfig — 默认值组', () => {
  it('null（文件缺失）→ 全默认（free）且无警告', () => {
    const { input, warnings } = parseSearchFilesConfig(null)
    expect(input.searchProvider).toBe('free')
    expect(input).toEqual(DEFAULT_SEARCH_FILES_INPUT)
    expect(DEFAULT_SEARCH_FILES_INPUT.searchProvider).toBe('free')
    expect(warnings).toEqual([])
  })

  it('非对象文档 → 默认 + 警告', () => {
    const { input, warnings } = parseSearchFilesConfig('not-an-object')
    expect(input).toEqual(DEFAULT_SEARCH_FILES_INPUT)
    expect(warnings.length).toBeGreaterThan(0)
  })
})

describe('parseSearchFilesConfig — 合法文档组', () => {
  it('完整文档逐字段读取（deepseek）且无警告', () => {
    const doc = {
      version: 1,
      search: { enabled: false, provider: 'deepseek', max_results: 5 },
      fetch: { enabled: false, provider: 'deepseek' },
      files: { enabled: false, default_purpose: 'user_data', max_attachments: 3 }
    }
    const { input, warnings } = parseSearchFilesConfig(doc)
    expect(warnings).toEqual([])
    expect(input).toEqual({
      searchEnabled: false,
      searchProvider: 'deepseek',
      searchMaxResults: 5,
      fetchEnabled: false,
      fetchProvider: 'deepseek',
      filesEnabled: false,
      filesDefaultPurpose: 'user_data',
      filesMaxAttachments: 3
    })
  })

  it('provider=free 直接读取且无警告', () => {
    const { input, warnings } = parseSearchFilesConfig({
      search: { enabled: true, provider: 'free', max_results: 8 }
    })
    expect(warnings).toEqual([])
    expect(input.searchProvider).toBe('free')
  })
})

describe('parseSearchFilesConfig — legacy provider 归一与非法回落组', () => {
  it.each(['auto', 'exa', 'parallel'] as const)('旧值 %s → free 并给归一 warning', (legacy) => {
    const { input, warnings } = parseSearchFilesConfig({
      search: { enabled: true, provider: legacy, max_results: 8 }
    })
    expect(input.searchProvider).toBe('free')
    expect(warnings.some((w) => w.includes('legacy value') && w.includes('normalized to free'))).toBe(true)
    expect(warnings).toHaveLength(1)
  })

  it('未知 provider 字符串 → free + invalid warning（不报错）', () => {
    const { input, warnings } = parseSearchFilesConfig({
      search: { enabled: true, provider: 'bogus', max_results: 8 }
    })
    expect(input.searchProvider).toBe('free')
    expect(warnings.some((w) => w.includes('provider is invalid'))).toBe(true)
  })

  it('provider 缺失 → 默认 free 且无警告', () => {
    const { input, warnings } = parseSearchFilesConfig({ search: { enabled: true } })
    expect(input.searchProvider).toBe('free')
    expect(warnings).toEqual([])
  })

  it('空 search 段 { search: {} } → 默认 free 且无警告', () => {
    const { input, warnings } = parseSearchFilesConfig({ search: {} })
    expect(input.searchProvider).toBe('free')
    expect(warnings).toEqual([])
  })

  it('类型 / 枚举 / 范围非法 → 逐字段默认 + 警告', () => {
    const doc = {
      search: { enabled: 'yes', provider: 'bogus', max_results: 999 },
      fetch: { enabled: 1, provider: 'ftp' },
      files: { enabled: 'no', default_purpose: 'nope', max_attachments: 0 }
    }
    const { input, warnings } = parseSearchFilesConfig(doc)
    expect(input).toEqual(DEFAULT_SEARCH_FILES_INPUT)
    expect(warnings.length).toBeGreaterThanOrEqual(6)
  })

  it('validateSearchFilesInput 接受合法域与可归一旧值，拒绝越界与未知枚举', () => {
    expect(validateSearchFilesInput(DEFAULT_SEARCH_FILES_INPUT)).toBeNull()
    expect(validateSearchFilesInput({ ...DEFAULT_SEARCH_FILES_INPUT, searchProvider: 'free' })).toBeNull()
    expect(validateSearchFilesInput({ ...DEFAULT_SEARCH_FILES_INPUT, searchProvider: 'deepseek' })).toBeNull()
    for (const legacy of LEGACY_SEARCH_PROVIDERS) {
      expect(
        validateSearchFilesInput({
          ...DEFAULT_SEARCH_FILES_INPUT,
          searchProvider: legacy as unknown as SearchFilesInput['searchProvider']
        })
      ).toBeNull()
    }
    expect(
      validateSearchFilesInput({ ...DEFAULT_SEARCH_FILES_INPUT, searchMaxResults: 0 })
    ).not.toBeNull()
    expect(
      validateSearchFilesInput({ ...DEFAULT_SEARCH_FILES_INPUT, filesMaxAttachments: 21 })
    ).not.toBeNull()
    expect(
      validateSearchFilesInput({
        ...DEFAULT_SEARCH_FILES_INPUT,
        searchProvider: 'bogus' as unknown as SearchFilesInput['searchProvider']
      })
    ).not.toBeNull()
  })
})

describe('normalizeSearchProvider / isAcceptableSearchProvider', () => {
  it('deepseek 保留；free / legacy / 未知 / 非字符串一律归 free', () => {
    expect(normalizeSearchProvider('deepseek')).toBe('deepseek')
    expect(normalizeSearchProvider('free')).toBe('free')
    expect(normalizeSearchProvider('auto')).toBe('free')
    expect(normalizeSearchProvider('exa')).toBe('free')
    expect(normalizeSearchProvider('parallel')).toBe('free')
    expect(normalizeSearchProvider('bogus')).toBe('free')
    expect(normalizeSearchProvider(undefined)).toBe('free')
    expect(normalizeSearchProvider(123)).toBe('free')
  })

  it('可接受域 = free | deepseek | legacy', () => {
    expect(isAcceptableSearchProvider('free')).toBe(true)
    expect(isAcceptableSearchProvider('deepseek')).toBe(true)
    expect(isAcceptableSearchProvider('auto')).toBe(true)
    expect(isAcceptableSearchProvider('exa')).toBe(true)
    expect(isAcceptableSearchProvider('parallel')).toBe(true)
    expect(isAcceptableSearchProvider('bogus')).toBe(false)
    expect(isAcceptableSearchProvider(undefined)).toBe(false)
  })
})

describe('serializeSearchFilesConfig — 序列化 round-trip 组', () => {
  it('build → serialize → parse 回到相同 input，且仅含契约字段、无密钥', () => {
    const state: SearchFilesInput = {
      searchEnabled: false,
      searchProvider: 'deepseek',
      searchMaxResults: 12,
      fetchEnabled: true,
      fetchProvider: 'direct',
      filesEnabled: true,
      filesDefaultPurpose: 'rich_layout_recognition',
      filesMaxAttachments: 7
    }
    const text = serializeSearchFilesConfig(state)
    const doc = JSON.parse(text)
    expect(doc).toEqual({
      version: 1,
      search: { enabled: false, provider: 'deepseek', max_results: 12 },
      fetch: { enabled: true, provider: 'direct' },
      files: {
        enabled: true,
        default_purpose: 'rich_layout_recognition',
        max_attachments: 7
      }
    })
    // 契约不含任何密钥字段
    expect(text).not.toMatch(/api[_-]?key/i)
    expect(Object.keys(doc.search)).toEqual(['enabled', 'provider', 'max_results'])

    const round = parseSearchFilesConfig(doc)
    expect(round.warnings).toEqual([])
    expect(round.input).toEqual(state)

    // 红先证：反事实（round-trip 丢失 max_results）必须抛错
    expect(() => expect(round.input.searchMaxResults).toBe(8)).toThrow()
  })

  it('build 对 legacy provider 归一到 free，对未知值回落 free', () => {
    const legacyDoc = buildSearchFilesDraft({
      ...DEFAULT_SEARCH_FILES_INPUT,
      searchProvider: 'exa' as unknown as SearchFilesInput['searchProvider']
    })
    expect(legacyDoc.search.provider).toBe('free')

    const bogusDoc = buildSearchFilesDraft({
      ...DEFAULT_SEARCH_FILES_INPUT,
      searchProvider: 'bogus' as unknown as SearchFilesInput['searchProvider']
    })
    expect(bogusDoc.search.provider).toBe('free')
  })

  it('越界输入被夹取到 1..20', () => {
    const doc = buildSearchFilesDraft({
      ...DEFAULT_SEARCH_FILES_INPUT,
      searchMaxResults: 999,
      filesMaxAttachments: -5
    })
    expect(doc.search.max_results).toBe(20)
    expect(doc.files.max_attachments).toBe(1)
  })

  it('枚举常量域与契约一致', () => {
    expect(SEARCH_PROVIDERS).toEqual(['free', 'deepseek'])
    expect(LEGACY_SEARCH_PROVIDERS).toEqual(['auto', 'exa', 'parallel'])
    expect(FETCH_PROVIDERS).toEqual(['auto', 'direct', 'deepseek'])
    expect(ATTACHMENT_PURPOSES).toEqual([
      'text_recognition',
      'rich_layout_recognition',
      'user_data'
    ])
  })
})

describe('resolveInitialEurekaRoot — 工程根首次加载辅助', () => {
  it('localStorage 已有 root → 直接用 stored，不调用 defaultRoot', async () => {
    const getDefaultRoot = vi.fn(async () => 'D:\\from-default')
    const resolved = await resolveInitialEurekaRoot('  D:\\my-root  ', getDefaultRoot)
    expect(resolved).toEqual({ root: 'D:\\my-root', source: 'stored' })
    expect(getDefaultRoot).not.toHaveBeenCalled()
  })

  it.each(['', '   ', 'null', 'undefined'])(
    'stored 为空/空白/无效值 %j → 调 defaultRoot 并 trim',
    async (stored) => {
    const getDefaultRoot = vi.fn(async () => '  D:\\default-root  ')
    const resolved = await resolveInitialEurekaRoot(stored, getDefaultRoot)
    expect(getDefaultRoot).toHaveBeenCalledTimes(1)
    expect(resolved).toEqual({ root: 'D:\\default-root', source: 'defaultRoot' })
  })

  it('defaultRoot 返回空/空白 → none（empty），不产生假 root', async () => {
    expect(await resolveInitialEurekaRoot('', async () => '')).toEqual({
      root: '',
      source: 'none',
      reason: 'empty'
    })
    expect(await resolveInitialEurekaRoot('', async () => '   ')).toEqual({
      root: '',
      source: 'none',
      reason: 'empty'
    })
  })

  it('window.api / defaultRoot 缺失 → none（bridge_unavailable）', async () => {
    expect(await resolveInitialEurekaRoot('', undefined)).toEqual({
      root: '',
      source: 'none',
      reason: 'bridge_unavailable'
    })
    expect(await resolveInitialEurekaRoot('', null)).toEqual({
      root: '',
      source: 'none',
      reason: 'bridge_unavailable'
    })
  })

  it('defaultRoot 调用抛错 → none 且携带原因（不抛）', async () => {
    const resolved = await resolveInitialEurekaRoot('', async () => {
      throw new Error('ipc down')
    })
    expect(resolved).toEqual({ root: '', source: 'none', reason: 'ipc down' })
  })

  it('红先证：已选 root 被 defaultRoot 覆盖属反事实，必须与结果不符', async () => {
    const resolved = await resolveInitialEurekaRoot('D:\\user-root', async () => 'D:\\default-root')
    expect(() => expect(resolved.root).toBe('D:\\default-root')).toThrow()
    expect(resolved.root).toBe('D:\\user-root')
  })
})

// 上传编排 = 纯逻辑 wiring（不挂载 React 树，mock window.api.eurekaFiles.upload，AGENTS §4.8 例外）。
describe('runEurekaFileUpload — 上传编排 wiring 组', () => {
  it('成功信封 → success + fileId，且按选中用途透传 filePath/purpose', async () => {
    const upload = vi.fn(async () => ({
      success: true,
      data: { id: 'file-abc123', filename: 'report.pdf', bytes: 42, purpose: 'user_data' }
    }))
    const outcome = await runEurekaFileUpload({
      filePath: 'D:\\repo\\report.pdf',
      purpose: 'rich_layout_recognition',
      upload
    })
    expect(upload).toHaveBeenCalledWith({
      filePath: 'D:\\repo\\report.pdf',
      purpose: 'rich_layout_recognition'
    })
    expect(outcome).toEqual({
      status: 'success',
      fileId: 'file-abc123',
      filename: 'report.pdf'
    })

    // 红先证：反事实（fileId 取错）必须抛错
    expect(() =>
      expect(outcome.status === 'success' ? outcome.fileId : '').toBe('file-WRONG')
    ).toThrow()
  })

  it('失败信封 → error 原样携带 code + message', async () => {
    const upload = vi.fn(async () => ({
      success: false,
      error: { code: UPLOAD_PROVIDER_UNAVAILABLE_CODE, message: 'no provider' }
    }))
    const outcome = await runEurekaFileUpload({
      filePath: 'D:\\repo\\a.txt',
      purpose: 'text_recognition',
      upload
    })
    expect(outcome).toEqual({
      status: 'error',
      error: { code: UPLOAD_PROVIDER_UNAVAILABLE_CODE, message: 'no provider' }
    })
    // provider 不可用 → 可读提示含「桥未配置 DeepSeek 密钥」
    const text = formatUploadError(
      outcome.status === 'error' ? outcome.error : { code: '', message: '' }
    )
    expect(text).toContain('桥未配置 DeepSeek 密钥')
    expect(text).toContain(UPLOAD_PROVIDER_UNAVAILABLE_CODE)

    // 红先证：反事实（未带出 code）必须抛错
    expect(() =>
      expect(outcome.status === 'error' ? outcome.error.code : '').toBe('files_ok')
    ).toThrow()
  })

  it('IPC 抛异常 → files_ipc_error（不把异常吞成成功）', async () => {
    const upload = vi.fn(async () => {
      throw new Error('ipc boom')
    })
    const outcome = await runEurekaFileUpload({
      filePath: 'D:\\repo\\a.txt',
      purpose: 'user_data',
      upload
    })
    expect(outcome.status).toBe('error')
    if (outcome.status === 'error') {
      expect(outcome.error.code).toBe('files_ipc_error')
      expect(outcome.error.message).toBe('ipc boom')
    }
    expect(outcome.status).not.toBe('success')
  })

  it('信封缺 data.id → 不得判成功', async () => {
    const upload = vi.fn(async () => ({ success: true, data: { filename: 'x.txt' } }))
    const outcome = await runEurekaFileUpload({
      filePath: 'D:\\repo\\x.txt',
      purpose: 'user_data',
      upload: upload as never
    })
    expect(outcome.status).toBe('error')
  })
})
