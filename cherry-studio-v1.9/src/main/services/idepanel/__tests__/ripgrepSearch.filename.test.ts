/**
 * F21 R6——工作区搜索「文件名优先匹配通路」测试（先红后绿，popper-sword-coding）。
 *
 * 变更文档：.trae/documents/20261006_模块8_工作区搜索缺陷修复.md（模块8-20261006-01）。
 *
 * 红先证（改前行为快照基线，2026-10-06 channel A 探针）：
 * - 人类活测「搜 README.md 不命中」根因 = 内容单通路 + maxHits 截断按 rg 遍历序——
 *   真实仓（d:/eureka_agent）首 200 命中全为内容引用型（根 README.md = False），
 *   而 rg 单文件直测根 README.md 有 4 行内容命中（引擎/路径/参数均无罪）。
 * - 注入设计（手法 #7 变因对照 + #5 契约驱动）：夹具同构人类场景——目标文件内容
 *   不自引用（README 类常态）+ 海量内容引用淹没源；断言钉消费方契约
 *   （SearchHit {path,line,text} 形态 + 文件名命中置首）。
 */
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import { searchWorkspace } from '../ripgrepSearch'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

/** 人类场景同构夹具：目标文件名为 X.md 但内容不自引用 + 300 行内容引用淹没源。 */
async function makeSpamFixture(): Promise<string> {
  const root = await mkdtemp(join(tmpRoot, 'f21r6-fix-'))
  await writeFile(join(root, 'X.md'), '# title\nhello world\nno self reference here\n', 'utf-8')
  await writeFile(
    join(root, 'spam.txt'),
    `${Array.from({ length: 300 }, (_, i) => `line ${i}: see X.md in docs`).join('\n')}\n`,
    'utf-8'
  )
  await mkdir(join(root, 'node_modules', 'pkg'), { recursive: true })
  await writeFile(join(root, 'node_modules', 'pkg', 'skip.js'), 'X.md in node_modules\n', 'utf-8')
  return root
}

describe('F21 R6：文件名优先匹配通路（搜文件名须命中目标文件本身）', () => {
  it('rg 引擎：内容引用淹没 + maxHits=200 截断下，搜 X.md 须命中 X.md 本身且置首', async () => {
    const root = await makeSpamFixture()
    try {
      const { hits } = await searchWorkspace(root, 'X.md', { maxHits: 200 })
      // 改前红：内容通路只回 spam.txt 的 200 条（truncated），X.md 本身完全缺席
      const self = hits.filter((h) => h.path.endsWith('/X.md'))
      expect(self.length, '改前红锚：搜文件名 X.md 时目标文件本身缺席（文件名通路缺失）').toBeGreaterThanOrEqual(1)
      // 契约形态：文件名命中 = {line:1, text:''}（types.schema.json SearchHit——text 无 minLength）
      expect(self[0].line).toBe(1)
      expect(self[0].text).toBe('')
      // 文件名优先：置于结果最前（「找文件」意图优先应答）
      expect(hits[0].path.endsWith('/X.md'), '改前红锚：文件名命中须置首').toBe(true)
      // ignore 规则保全：node_modules 不进文件名通路
      expect(hits.some((h) => h.path.includes('node_modules'))).toBe(false)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('node 遍历降级路径同断言（rg 缺失注入——降级档文件名通路不缺失）', async () => {
    const root = await makeSpamFixture()
    try {
      const { hits, engine } = await searchWorkspace(root, 'X.md', { maxHits: 200 }, { rgPath: 'D:/definitely-missing/rg.exe' })
      expect(engine).toBe('node')
      const self = hits.filter((h) => h.path.endsWith('/X.md'))
      expect(self.length, '改前红锚：降级档同样缺文件名通路').toBeGreaterThanOrEqual(1)
      expect(hits[0].path.endsWith('/X.md')).toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('文件名命中与内容命中去重：目标文件内容含自引用时不重复占 (path,line)', async () => {
    const root = await mkdtemp(join(tmpRoot, 'f21r6-dedup-'))
    try {
      await writeFile(join(root, 'Y.md'), 'refer Y.md below\nplain line\n', 'utf-8')
      const { hits } = await searchWorkspace(root, 'Y\\.md', { maxHits: 50 })
      const yHits = hits.filter((h) => h.path.endsWith('/Y.md'))
      // 文件名命中 {line:1,text:''} + 内容命中 {line:1,text:'refer...'} —— (path,line) 相同须合并为一
      const line1 = yHits.filter((h) => h.line === 1)
      expect(line1.length, '同 (path,line) 不得重复占位（去重契约）').toBe(1)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('JS RegExp 不支持的 rg 语法：文件名通路优雅跳过，搜索不整体失败', async () => {
    const root = await makeSpamFixture()
    try {
      // (?P<name>…) 为 Rust regex 语法（rg 支持）；JS RegExp 抛错 → 文件名通路跳过，
      // 内容通路走 rg 引擎照常执行（降级语义：不因增强通路牺牲既有能力）
      const { hits } = await searchWorkspace(root, 'X(?P<w>\\.md)', { maxHits: 50 })
      expect(Array.isArray(hits)).toBe(true)
      expect(hits.length).toBeGreaterThan(0)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })
})

describe('F21 R6：真实工作仓 channel A 断言（人类活测场景直证）', () => {
  // 窗口标定：rg 全仓扫描实测秒级（1130 文件 / 4484 命中，2026-10-06 探针）→
  // 60s = 实测底噪（~2s）× 30 安全系数（连续 IO 波动余量）
  it(
    'searchWorkspace(d:/eureka_agent, README.md, {maxHits:200}) 含根 README.md 文件名命中',
    { timeout: 60000 },
    async () => {
      const { hits, truncated } = await searchWorkspace('d:/eureka_agent', 'README.md', { maxHits: 200 })
      expect(truncated, '4484 内容命中 > 200 预算 → 截断标注在场').toBe(true)
      const self = hits.filter((h) => h.path.replaceAll('\\', '/').toLowerCase() === 'd:/eureka_agent/readme.md')
      expect(self.length, '改前红锚：真实仓根 README.md 缺席（人类活测直证）').toBeGreaterThanOrEqual(1)
      expect(self[0].line).toBe(1)
      expect(self[0].text).toBe('')
    }
  )
})
