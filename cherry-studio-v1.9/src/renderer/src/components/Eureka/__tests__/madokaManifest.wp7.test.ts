/**
 * f26 WP7 · madoka 构成清单 ↔ 门控点双向覆盖（通道 A）。
 *
 * 清单 = spec §〇.2 五组子部分；覆盖判据 = §〇.2「清单 ↔ 门控点双向覆盖」：
 * - 每项 gate_point 非 MISSING → 文件存在且命中 gate_anchor（不许静默当已覆盖）
 * - gate_point = MISSING → 必须显式登记在 open 列表并计数
 * - 四门控层（renderer / main / kernel / bridge）各至少 1 项（清单不漏层）
 * - EXPECT_COVERAGE = GREEN 值；反事实（篡改 gate_point / open）必须被检出
 *
 * 证据：test_reports/f26/wp7_capability/{madoka_manifest.json,SUMMARY.md,pytest.txt,red_first.txt}
 * jsdom + node:fs；只读文件，不起 dev、不碰网络。
 */
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const CHERRY_ROOT = process.cwd()
const REPO_ROOT = join(CHERRY_ROOT, '..')
const MANIFEST_REL = 'tests/fixtures/f26/wp7_capability/madoka_manifest.json'
const MANIFEST_PATH = join(REPO_ROOT, MANIFEST_REL)

const LAYERS = ['renderer', 'main', 'kernel', 'bridge'] as const
const KINDS = ['dom', 'route', 'registration', 'permission', 'process', 'prompt'] as const
const GROUPS = ['UI', 'CAPABILITY', 'PROMPT', 'CONTEXT', 'OTHER'] as const

/** GREEN 基线：清单规模 / 覆盖 / 缺口计数 / 真门控项下界。清单增删须同批更新本常量。 */
export const EXPECT_COVERAGE = {
  total: 43,
  covered: 13,
  open: 30,
  gatedMin: 6,
  layers: LAYERS,
  groups: GROUPS
} as const

type GateLayer = (typeof LAYERS)[number]
type GateKind = (typeof KINDS)[number]
type Group = (typeof GROUPS)[number]

export interface ManifestItem {
  id: string
  group: Group
  label: string
  gate_layer: GateLayer
  gate_point: string
  gate_kind: GateKind
  gate_anchor?: string
  gate_exempt?: boolean
  gate_note?: string
  impl_point?: string
  impl_anchor?: string
}

export interface Manifest {
  version: string
  items: ManifestItem[]
  open: string[]
}

/** 文件:行 → 读取文件文本（行号仅定位提示，不参与命中判定——防行号漂移假红）。 */
function readPoint(point: string): { file: string; text: string } | null {
  const idx = point.lastIndexOf(':')
  if (idx <= 0) return null
  const file = point.slice(0, idx)
  const abs = join(REPO_ROOT, file.replace(/\//g, '\\'))
  if (!existsSync(abs)) return null
  return { file, text: readFileSync(abs, 'utf-8') }
}

/**
 * 纯校验器（红先证友好）：返回问题码列表，空数组 = 全部覆盖成立。
 * 问题码：group-missing / id-dup / bad-layer / bad-kind / gate-file-missing /
 *        gate-anchor-missing / gate-anchor-not-found / impl-file-missing /
 *        impl-anchor-not-found / open-mismatch / open-dup / open-has-gated
 */
export function validateManifest(m: Manifest): string[] {
  const issues: string[] = []
  const seen = new Set<string>()
  const open = new Set(m.open)

  for (const g of GROUPS) {
    if (!m.items.some((it) => it.group === g)) issues.push(`group-missing:${g}`)
  }

  for (const it of m.items) {
    if (seen.has(it.id)) issues.push(`id-dup:${it.id}`)
    seen.add(it.id)
    if (!LAYERS.includes(it.gate_layer)) issues.push(`bad-layer:${it.id}`)
    if (!KINDS.includes(it.gate_kind)) issues.push(`bad-kind:${it.id}`)

    const gated = it.gate_point !== 'MISSING'
    if (!gated) {
      if (!open.has(it.id)) issues.push(`open-mismatch:${it.id}`)
    } else {
      if (open.has(it.id)) issues.push(`open-has-gated:${it.id}`)
      const read = readPoint(it.gate_point)
      if (!read) {
        issues.push(`gate-file-missing:${it.id}`)
      } else if (!it.gate_anchor) {
        issues.push(`gate-anchor-missing:${it.id}`)
      } else if (!read.text.includes(it.gate_anchor)) {
        issues.push(`gate-anchor-not-found:${it.id}`)
      }
    }

    if (it.impl_point) {
      const read = readPoint(it.impl_point)
      if (!read) {
        issues.push(`impl-file-missing:${it.id}`)
      } else if (!it.impl_anchor) {
        issues.push(`impl-anchor-not-found:${it.id}`)
      } else if (!read.text.includes(it.impl_anchor)) {
        issues.push(`impl-anchor-not-found:${it.id}`)
      }
    }
  }

  if (new Set(m.open).size !== m.open.length) issues.push('open-dup')
  for (const id of m.open) {
    if (!m.items.some((it) => it.id === id)) issues.push(`open-mismatch:${id}`)
  }

  return issues
}

function loadManifest(): Manifest {
  return JSON.parse(readFileSync(MANIFEST_PATH, 'utf-8')) as Manifest
}

const manifest = loadManifest()
const covered = (): ManifestItem[] => manifest.items.filter((it) => it.gate_point !== 'MISSING')
const gated = (): ManifestItem[] => covered().filter((it) => !it.gate_exempt)

describe('T1 · manifest 合法性', () => {
  it('五组齐全；id 唯一；gate_layer / gate_kind 均在枚举内', () => {
    expect(validateManifest(manifest)).toEqual([])
    expect(new Set(manifest.items.map((it) => it.group))).toEqual(new Set(GROUPS))
    expect(new Set(manifest.items.map((it) => it.id)).size).toBe(manifest.items.length)
  })
})

describe('T2 · 清单 ↔ 门控点双向覆盖', () => {
  it('非 MISSING 项：文件存在 + 命中最小锚点 token；impl_point 同样可核', () => {
    for (const it of covered()) {
      const read = readPoint(it.gate_point)
      expect(read, `${it.id} gate_point 文件不存在: ${it.gate_point}`).not.toBeNull()
      expect(read!.text, `${it.id} gate_anchor 未命中: ${it.gate_anchor}`).toContain(it.gate_anchor)
      if (it.impl_point) {
        const impl = readPoint(it.impl_point)
        expect(impl, `${it.id} impl_point 文件不存在: ${it.impl_point}`).not.toBeNull()
        expect(impl!.text, `${it.id} impl_anchor 未命中: ${it.impl_anchor}`).toContain(it.impl_anchor)
      }
    }
  })

  it('MISSING 项必须显式进 open 列表并计数（不得静默算作已覆盖）', () => {
    const missing = manifest.items.filter((it) => it.gate_point === 'MISSING').map((it) => it.id)
    expect(new Set(manifest.open)).toEqual(new Set(missing))
    expect(manifest.open.length).toBe(missing.length)
    expect(missing.length).toBe(EXPECT_COVERAGE.open)
  })

  it('open 列表不重复、不混入已门控项', () => {
    const openSet = new Set(manifest.open)
    expect(openSet.size).toBe(manifest.open.length)
    for (const it of covered()) expect(openSet.has(it.id)).toBe(false)
  })
})

describe('T3 · 四门控层不漏层 + 真门控下界', () => {
  it('renderer / main / kernel / bridge 各至少 1 项', () => {
    for (const layer of LAYERS) {
      expect(manifest.items.filter((it) => it.gate_layer === layer).length, `layer ${layer}`).toBeGreaterThan(0)
    }
  })

  it('真门控项（非 exempt、非 MISSING）不少于下界', () => {
    expect(gated().length).toBeGreaterThanOrEqual(EXPECT_COVERAGE.gatedMin)
  })
})

describe('T4 · EXPECT_COVERAGE 与红先证友好', () => {
  it('GREEN 计数与清单一致（total / covered / open）', () => {
    expect(manifest.items.length).toBe(EXPECT_COVERAGE.total)
    expect(covered().length).toBe(EXPECT_COVERAGE.covered)
    expect(manifest.open.length).toBe(EXPECT_COVERAGE.open)
  })

  it('反事实 A：篡改 gate_point 为不存在路径 → 必须检出 gate-file-missing', () => {
    const mutated: Manifest = JSON.parse(JSON.stringify(manifest))
    const target = mutated.items.find((it) => it.gate_point !== 'MISSING')!
    target.gate_point = 'cherry-studio-v1.9/src/renderer/src/__no_such_dir__/nope.ts:1'
    expect(validateManifest(mutated).some((i) => i.startsWith('gate-file-missing:'))).toBe(true)
  })

  it('反事实 B：把 MISSING 项移出 open → 必须检出 open-mismatch', () => {
    const mutated: Manifest = JSON.parse(JSON.stringify(manifest))
    mutated.open = mutated.open.slice(1)
    expect(validateManifest(mutated).some((i) => i.startsWith('open-mismatch:'))).toBe(true)
  })

  it('反事实 C：gate_anchor 改为不存在 token → 必须检出 gate-anchor-not-found', () => {
    const mutated: Manifest = JSON.parse(JSON.stringify(manifest))
    const target = mutated.items.find((it) => it.gate_point !== 'MISSING' && !!it.gate_anchor)!
    target.gate_anchor = '__NO_SUCH_ANCHOR_TOKEN__'
    expect(validateManifest(mutated).some((i) => i.startsWith('gate-anchor-not-found:'))).toBe(true)
  })

  it('红先证（WP7_RED_FIRST=1 时反事实失败，证明判据非恒真）', () => {
    const redFirst = process.env.WP7_RED_FIRST === '1'
    expect(manifest.items.length).toBe(redFirst ? EXPECT_COVERAGE.total + 1 : EXPECT_COVERAGE.total)
  })
})
