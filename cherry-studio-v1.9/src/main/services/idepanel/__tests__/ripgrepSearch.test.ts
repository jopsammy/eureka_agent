/**
 * E19 工作区全局搜索测试（S4.5 T14 · Batch 2，设计书 v2 E19）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §3.3（先红后绿）。
 *
 * 覆盖（E19 验收①③ + 翻车点降级）：
 * - 命中正确性：rg 引擎与手写期望对账（path/line/text 行级命中）；
 * - 双引擎对账：rg 结果 == Node 遍历降级结果（同 pattern 同目录）；
 * - maxHits 截断 → truncated=true；
 * - glob 过滤生效；
 * - rg 缺失环境 → 降级 Node 遍历（SearchHit 形态不变——E19 翻车点对策）。
 */
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

import iconv from 'iconv-lite'
import { describe, expect, it } from 'vitest'

import { SEARCH_MAX_HITS_DEFAULT, searchWorkspace } from '../ripgrepSearch'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

async function makeFixture(): Promise<string> {
  const root = await mkdtemp(join(tmpRoot, 'e19-fix-'))
  await writeFile(join(root, 'app.ts'), 'const needle = 1\n// nothing here\nneedle++\n', 'utf-8')
  await writeFile(join(root, 'notes.md'), '# notes\nfind needle in docs\n', 'utf-8')
  await mkdir(join(root, 'sub'), { recursive: true })
  await writeFile(join(root, 'sub', 'deep.ts'), 'export const needle = "deep"\n', 'utf-8')
  // ignore 规则：node_modules 不被搜索
  await mkdir(join(root, 'node_modules', 'pkg'), { recursive: true })
  await writeFile(join(root, 'node_modules', 'pkg', 'skip.js'), 'needle in node_modules\n', 'utf-8')
  return root
}

describe('E19 searchWorkspace（rg 引擎）', () => {
  it('命中正确性：行级命中 {path, line, text} 与手写期望一致（node_modules 排除）', async () => {
    const root = await makeFixture()
    try {
      const { hits, truncated, engine } = await searchWorkspace(root, 'needle')
      expect(truncated).toBe(false)
      // 行级断言用 文件名:行:文本（绝对路径前缀形态跨引擎差异不影响命中语义）
      const rows = hits.map((h) => `${h.path.split('/').pop()}:${h.line}:${h.text.trim()}`).sort()
      expect(rows).toEqual([
        'app.ts:1:const needle = 1',
        'app.ts:3:needle++',
        'deep.ts:1:export const needle = "deep"',
        'notes.md:2:find needle in docs'
      ])
      expect(rows.some((r) => r.includes('node_modules') || r.includes('skip.js'))).toBe(false)
      expect(engine).toBe('rg')
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('双引擎对账（E19 验收①）：rg 结果与 Node 遍历降级结果一致', async () => {
    const root = await makeFixture()
    try {
      const rg = await searchWorkspace(root, 'needle')
      const node = await searchWorkspace(root, 'needle', { maxHits: 100 }, { rgPath: 'D:/definitely-missing/rg.exe' })
      expect(node.engine).toBe('node')
      // 对账键 = 文件名:行号（rg Windows 输出的绝对路径形态与 Node join 存在
      // 形态学差异——对账本质是命中集合等价；posix 归一由实现层 toPosix 保证）
      const key = (hits: typeof rg.hits) => hits.map((h) => `${h.path.split('/').pop()}:${h.line}`).sort().join('|')
      expect(key(node.hits)).toBe(key(rg.hits))
      // 路径形态契约：两引擎 hit.path 均 '/' 分隔（无反斜杠残留）
      expect(rg.hits.every((h) => !h.path.includes('\\'))).toBe(true)
      expect(node.hits.every((h) => !h.path.includes('\\'))).toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('maxHits 截断 → truncated=true（截断标注契约承载）', async () => {
    const root = await makeFixture()
    try {
      const { hits, truncated } = await searchWorkspace(root, 'needle', { maxHits: 2 })
      expect(hits).toHaveLength(2)
      expect(truncated).toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('glob 过滤：*.ts 命中排除 notes.md', async () => {
    const root = await makeFixture()
    try {
      const { hits } = await searchWorkspace(root, 'needle', { glob: '*.ts' })
      expect(hits.length).toBeGreaterThanOrEqual(3)
      expect(hits.some((h) => h.path.endsWith('.md'))).toBe(false)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('缺省 maxHits = 1000（SEARCH_MAX_HITS_DEFAULT）', async () => {
    expect(SEARCH_MAX_HITS_DEFAULT).toBe(1000)
  })

  it('正则 pattern（rg 语法子集）：word-boundary 类 pattern 生效', async () => {
    const root = await makeFixture()
    try {
      const { hits } = await searchWorkspace(root, 'needle\\+\\+')
      expect(hits).toHaveLength(1)
      expect(hits[0].text.trim()).toBe('needle++')
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })
})

// 2026-12-05：非 UTF-8 命中行显示（变更档 20261205_模块0_IDE面板文件编码鲁棒性.md）。
// rg --json 对非 UTF-8 命中行输出 data.lines.bytes（base64 原始字节）；旧实现只读
// lines.text → 命中 text 空串。红先证：本题在旧实现上 text 不含中文。
describe('E19 非 UTF-8 命中行解码（lines.bytes / Node 降级）', () => {
  /** 真实批量脚本形态，含 GBK 中文行且该行带 ASCII pattern。 */
  function gbkBody(): string {
    const lines: string[] = ['@echo off', 'chcp 936 >nul', 'REM 座签活测一键启动', 'set NEEDLE=needle_value']
    for (let i = 0; i < 40; i++) lines.push(`set V${i}=D:\\\\x\\\\y${i}`)
    lines.push('echo needle 中文内容 完成')
    return `${lines.join('\r\n')}\r\n`
  }

  async function makeGbkFixture(): Promise<string> {
    const root = await mkdtemp(join(tmpRoot, 'e19-gbk-'))
    await writeFile(join(root, 'launcher.bat'), iconv.encode(gbkBody(), 'GB18030'))
    return root
  }

  it('rg 命中行 lines.bytes（GBK base64）→ hit.text 正确中文', async () => {
    const root = await makeGbkFixture()
    try {
      const { hits, engine } = await searchWorkspace(root, 'needle')
      expect(engine).toBe('rg')
      const chineseHit = hits.find((h) => h.text.includes('中文内容'))
      expect(chineseHit).toBeTruthy()
      expect(chineseHit?.text.includes('\uFFFD')).toBe(false)
      expect(chineseHit?.text.trim()).toBe('echo needle 中文内容 完成')
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('Node 降级读 GBK 夹具 → text 正确中文', async () => {
    const root = await makeGbkFixture()
    try {
      const { hits, engine } = await searchWorkspace(
        root,
        'needle',
        { maxHits: 100 },
        { rgPath: 'D:/definitely-missing/rg.exe' }
      )
      expect(engine).toBe('node')
      const chineseHit = hits.find((h) => h.text.includes('中文内容'))
      expect(chineseHit).toBeTruthy()
      expect(chineseHit?.text.includes('\uFFFD')).toBe(false)
      expect(chineseHit?.text.trim()).toBe('echo needle 中文内容 完成')
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })
})
