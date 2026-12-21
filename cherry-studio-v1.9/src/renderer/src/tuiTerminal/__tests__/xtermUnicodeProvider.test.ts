import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'
import {
  createEurekaUnicodeWidthProvider,
  EUREKA_UNICODE_VERSION,
  extractShouldJoin,
  extractWidth,
  providerStringCellWidth
} from '../xtermUnicodeProvider'

const here = dirname(fileURLToPath(import.meta.url))
const evidenceDir = resolve(
  here,
  './fixtures/evidence_X'
)

interface RustEntry {
  id: string
  category: string
  grapheme_hex: string[]
  grapheme_widths: number[]
  total_width: number
}

const rustEntries: RustEntry[] = JSON.parse(
  readFileSync(resolve(evidenceDir, 'rust_widths.json'), 'utf-8')
)

const corpusTextById = new Map<string, string>()
for (const line of readFileSync(resolve(evidenceDir, 'corpus.tsv'), 'utf-8').split(/\r?\n/)) {
  const trimmed = line.trim()
  if (!trimmed || trimmed.startsWith('#')) continue
  const [id, , hexPart] = trimmed.split('\t')
  const text = (hexPart ?? '')
    .split(/\s+/)
    .filter(Boolean)
    .map((h) => String.fromCodePoint(parseInt(h, 16)))
    .join('')
  corpusTextById.set(id, text)
}

function hexToStr(hex: string): string {
  return hex
    .split(/\s+/)
    .filter(Boolean)
    .map((h) => String.fromCodePoint(parseInt(h, 16)))
    .join('')
}

const provider = createEurekaUnicodeWidthProvider()

describe('EurekaUnicodeWidthProvider: category semantics (Rust unicode-width 0.2.3)', () => {
  const cases: Array<{ name: string; text: string; expected: number }> = [
    { name: 'ascii letter', text: 'A', expected: 1 },
    { name: 'ascii word', text: 'Hello!', expected: 6 },
    { name: 'cjk ideograph', text: '中', expected: 2 },
    { name: 'cjk word', text: '中文测试', expected: 8 },
    { name: 'emoji default', text: '😀', expected: 2 },
    { name: 'emoji two', text: '🚀🔥', expected: 4 },
    { name: 'vs16 warning', text: '\u26A0\uFE0F', expected: 2 },
    { name: 'vs16 heart', text: '\u2764\uFE0F', expected: 2 },
    { name: 'vs15 sun', text: '\u2600\uFE0E', expected: 1 },
    { name: 'vs15 heart', text: '\u2764\uFE0E', expected: 1 },
    { name: 'vs15 shrink watch (nominal)', text: '\u231A\uFE0E', expected: 1 },
    { name: 'vs15 default grin', text: '\u{1F600}\uFE0E', expected: 2 },
    { name: 'zwj family', text: '👨‍👩‍👧‍👦', expected: 2 },
    { name: 'zwj heart-fire', text: '\u2764\uFE0F\u200D\u{1F525}', expected: 2 },
    { name: 'zwj woman-tech', text: '👩‍💻', expected: 2 },
    { name: 'skin tone thumbs', text: '👍🏽', expected: 2 },
    { name: 'skin tone zwj tech', text: '👨🏽‍💻', expected: 2 },
    { name: 'skin tone alone', text: '🏽', expected: 2 },
    { name: 'flag ri single', text: '🇨', expected: 1 },
    { name: 'flag ri pair cn', text: '🇨🇳', expected: 2 },
    { name: 'flag ri pairs', text: '🇨🇳🇺🇸', expected: 4 },
    { name: 'keycap 1', text: '1️⃣', expected: 2 },
    { name: 'keycap #', text: '#️⃣', expected: 2 },
    { name: 'keycap *', text: '*️⃣', expected: 2 },
    { name: 'keycap no vs16', text: '1\u20E3', expected: 1 },
    { name: 'combining e acute', text: 'e\u0301', expected: 1 },
    { name: 'combining e multi', text: 'e\u0301\u0302', expected: 1 },
    { name: 'combining cjk', text: '中\u0301', expected: 2 },
    { name: 'combining emoji', text: '😀\u0301', expected: 2 }
  ]

  for (const c of cases) {
    it(`${c.name} => ${c.expected}`, () => {
      expect(providerStringCellWidth(provider, c.text)).toBe(c.expected)
    })
  }

  it('provider version is distinct from built-in UnicodeV6 ("6")', () => {
    expect(provider.version).toBe(EUREKA_UNICODE_VERSION)
    expect(provider.version).not.toBe('6')
  })

  it('packed property bits match xterm UnicodeService layout', () => {
    const info = provider.charProperties('中'.codePointAt(0) as number, 0)
    expect(extractWidth(info)).toBe(2)
    expect(extractShouldJoin(info)).toBe(false)
    const joinInfo = provider.charProperties(0xfe0f, info)
    expect(extractShouldJoin(joinInfo)).toBe(true)
  })
})

describe('cross-language corpus: Rust unicode-width 0.2.3 vs JS provider', () => {
  it('every grapheme width matches Rust grapheme_widths', () => {
    const mismatches: string[] = []
    for (const e of rustEntries) {
      expect(e.grapheme_hex.length).toBe(e.grapheme_widths.length)
      e.grapheme_hex.forEach((hex, i) => {
        const text = hexToStr(hex)
        const jsWidth = providerStringCellWidth(provider, text)
        const rustWidth = e.grapheme_widths[i]
        if (jsWidth !== rustWidth) {
          mismatches.push(
            `${e.id}#${i} rust=${rustWidth} js=${jsWidth} text=${text} hex=${hex}`
          )
        }
      })
    }
    expect(mismatches).toEqual([])
  })

  it('streaming total width per corpus entry matches Rust total_width', () => {
    const mismatches: string[] = []
    for (const e of rustEntries) {
      const text = corpusTextById.get(e.id)
      expect(text, `corpus.tsv missing ${e.id}`).toBeTypeOf('string')
      const jsTotal = providerStringCellWidth(provider, text as string)
      if (jsTotal !== e.total_width) {
        mismatches.push(`${e.id} rust=${e.total_width} js=${jsTotal}`)
      }
    }
    expect(mismatches).toEqual([])
  })

  it('corpus covers all required categories', () => {
    const categories = new Set(rustEntries.map((e) => e.category))
    for (const required of [
      'ascii',
      'cjk',
      'emoji',
      'vs16',
      'vs15',
      'zwj',
      'skin_tone',
      'flags',
      'keycap',
      'combining'
    ]) {
      expect(categories.has(required), `missing corpus category ${required}`).toBe(true)
    }
  })
})

describe('tuiTerminal/main.ts xterm configuration', () => {
  const src = readFileSync(resolve(here, '../main.ts'), 'utf-8')

  it('sets allowProposedApi: true and convertEol: false', () => {
    expect(src).toContain('allowProposedApi: true')
    expect(src).toContain('convertEol: false')
    expect(src).not.toMatch(/convertEol\s*:\s*true/)
  })

  it('registers and activates provider before open() and before first write/listener', () => {
    const idxRegister = src.indexOf('unicodeApi.register(unicodeProvider)')
    const idxActivate = src.indexOf('unicodeApi.activeVersion = unicodeProvider.version')
    const idxOpen = src.indexOf('term.open(container)')
    const idxOnData = src.indexOf('api?.onData?.(')
    const idxWrite = src.indexOf('term.write(')
    expect(idxRegister).toBeGreaterThan(-1)
    expect(idxActivate).toBeGreaterThan(-1)
    expect(idxOpen).toBeGreaterThan(-1)
    expect(idxOnData).toBeGreaterThan(-1)
    expect(idxRegister).toBeLessThan(idxOpen)
    expect(idxActivate).toBeLessThan(idxOpen)
    expect(idxRegister).toBeLessThan(idxOnData)
    expect(idxActivate).toBeLessThan(idxOnData)
    expect(idxRegister).toBeLessThan(idxWrite)
    expect(idxActivate).toBeLessThan(idxWrite)
  })

  it('keeps existing WCO/fit/DPR logic intact', () => {
    expect(src).toContain('applyWcoLayout')
    expect(src).toContain('geometrychange')
    expect(src).toContain('new FitAddon()')
    expect(src).toContain('watchDpr')
    expect(src).toContain('ResizeObserver')
  })
})

// ── round2：231 条共享语料 + K1 三方一致 blocker 断言 ─────────────────────────
const round2Dir = resolve(here, 'fixtures/round2')

interface Round2RustEntry {
  id: string
  category: string
  text: string
  grapheme_hex: string[]
  grapheme_widths: number[]
  grapheme_sum: number
  total_width: number
}

const round2Entries: Round2RustEntry[] = JSON.parse(
  readFileSync(resolve(round2Dir, 'rust_raw_widths.json'), 'utf-8')
)
const round2ById = new Map(round2Entries.map((e) => [e.id, e]))

function simXtermCursor(text: string): number {
  let x = 0
  let preceding = 0
  for (const ch of text) {
    const cp = ch.codePointAt(0) as number
    const info = provider.charProperties(cp, preceding)
    const chW = extractWidth(info)
    const shouldJoin = extractShouldJoin(info)
    const oldW = shouldJoin ? extractWidth(preceding) : 0
    preceding = info
    if (shouldJoin) {
      if (chW - oldW > 0) x += chW - oldW
    } else {
      x += chW
    }
  }
  return x
}

function r2Text(id: string): string {
  const entry = round2ById.get(id)
  if (!entry) throw new Error(`round2 corpus missing id ${id}`)
  return entry.text
}

describe('round2 K1 blockers (raw corpus)', () => {
  it('text-default emoji + skin tone (modifier base) merges to width 2 (was 3)', () => {
    for (const cp of [0x261d, 0x270c, 0x270d, 0x1f3cb, 0x1f3cc, 0x1f575, 0x1f590, 0x26f9]) {
      const text = String.fromCodePoint(cp, 0x1f3fd)
      expect(providerStringCellWidth(provider, text), `U+${cp.toString(16)} + skin nominal`).toBe(2)
      expect(simXtermCursor(text), `U+${cp.toString(16)} + skin cursor`).toBe(2)
    }
    for (const id of [
      'skin_index_text',
      'skin_victory_text',
      'skin_writing_text',
      'skin_weight_text',
      'skin_golf_text',
      'skin_detective_text',
      'skin_hand_text',
      'skin_basketball_text'
    ]) {
      const text = r2Text(id)
      expect(providerStringCellWidth(provider, text), id).toBe(2)
      expect(simXtermCursor(text), id).toBe(2)
    }
  })

  it('fully-qualified base+VS16+modifier raw is 4; normalized base+modifier is 2', () => {
    for (const id of [
      'real_fullyq_victory_skin',
      'real_fullyq_index_skin',
      'real_fullyq_writing_skin',
      'real_fullyq_weight_skin',
      'real_fullyq_man_detective_skin',
      'real_fullyq_suit_levitate_skin',
      'real_fullyq_detective_skin_man',
      'real_fullyq_man_in_suit_skin'
    ]) {
      const raw = r2Text(id)
      expect(providerStringCellWidth(provider, raw), `${id} raw nominal`).toBe(4)
      expect(simXtermCursor(raw), `${id} raw cursor`).toBe(4)
    }
    for (const cp of [0x270c, 0x261d, 0x270d, 0x1f3cb, 0x1f3cc, 0x1f575, 0x1f590, 0x26f9]) {
      const raw = String.fromCodePoint(cp, 0xfe0f, 0x1f3fd)
      const normalized = String.fromCodePoint(cp, 0x1f3fd)
      expect(providerStringCellWidth(provider, raw), `raw fully-qualified U+${cp.toString(16)}`).toBe(4)
      expect(simXtermCursor(raw)).toBe(4)
      expect(providerStringCellWidth(provider, normalized), `normalized U+${cp.toString(16)}`).toBe(2)
      expect(simXtermCursor(normalized)).toBe(2)
    }
  })

  it('FE01 quote punctuation special case aligns with Rust (quotes+FE01 = 2)', () => {
    for (const cp of [0x2018, 0x2019, 0x201c, 0x201d]) {
      const fe01 = String.fromCodePoint(cp, 0xfe01)
      expect(providerStringCellWidth(provider, fe01), `U+${cp.toString(16)}+FE01`).toBe(2)
      expect(simXtermCursor(fe01)).toBe(2)
      expect(providerStringCellWidth(provider, String.fromCodePoint(cp, 0xfe00))).toBe(1)
      expect(providerStringCellWidth(provider, String.fromCodePoint(cp, 0xfe02))).toBe(1)
    }
    expect(providerStringCellWidth(provider, '\u2032\ufe01')).toBe(1)
    expect(providerStringCellWidth(provider, '\u2018\ufe01A')).toBe(3)
  })

  it('combining mark blocks VS16 widening on text emoji base (stays width 1)', () => {
    for (const id of ['vs16_heart_combining', 'vs16_warning_combining']) {
      const text = r2Text(id)
      expect(providerStringCellWidth(provider, text), id).toBe(1)
      expect(simXtermCursor(text), id).toBe(1)
    }
  })

  it('malformed double-ZWJ / VS16-on-emoji / non-emoji component / double skin mirror lookup.rs', () => {
    const expectBoth = (text: string, expected: number, label: string) => {
      expect(providerStringCellWidth(provider, text), `${label} nominal`).toBe(expected)
      expect(simXtermCursor(text), `${label} cursor`).toBe(expected)
    }
    expectBoth(r2Text('zwj_double'), 4, 'zwj_double')
    expectBoth(r2Text('zwj_emoji_vs16_zwj'), 4, 'zwj_emoji_vs16_zwj')
    expectBoth(r2Text('zwj_grin_hash'), 3, 'zwj_grin_hash')
    expectBoth(r2Text('zwj_grin_a'), 3, 'zwj_grin_a')
    expectBoth(r2Text('skin_two_alone'), 4, 'skin_two_alone')
    expectBoth(r2Text('zwj_grin_sun_vs16'), 2, 'zwj_grin_sun_vs16')
    // 流式前瞻界限：同一前缀 `😀‍` 后接 ☀（无 VS16，Rust=3）与 ☀️（Rust=2）
    // 无法同时确定；保留 VS16 合法序列正确，`zwj_grin_sun_text` 登记为残余。
    expect(providerStringCellWidth(provider, r2Text('zwj_grin_sun_text'))).toBe(2)
    expectBoth(r2Text('skin_ascii'), 3, 'skin_ascii')
    expectBoth(r2Text('skin_1f7da'), 4, 'skin_1f7da')
  })

  it('Khmer coeng absorbs following eligible letter (raw 1); U+17D8 clamped residual', () => {
    for (const [id, expected] of [
      ['khmer_coeng_ka', 1],
      ['khmer_coeng_kha', 1],
      ['khmer_word', 3],
      ['khmer_coeng_alone', 0]
    ] as const) {
      const text = r2Text(id)
      expect(providerStringCellWidth(provider, text), `${id} nominal`).toBe(expected)
      expect(simXtermCursor(text), `${id} cursor`).toBe(expected)
    }
    expect(providerStringCellWidth(provider, '\u1780\u17d2\u1780')).toBe(1)
    expect(provider.wcwidth(0x17d8)).toBe(2)
  })

  it('half-width kana: provider keeps Rust grapheme/Rust single widths; ratatui +1 handled by normalization', () => {
    expect(provider.wcwidth(0xff9e)).toBe(1)
    expect(provider.wcwidth(0xff9f)).toBe(1)
    expect(providerStringCellWidth(provider, '\uff76\uff9e')).toBe(2)
    expect(simXtermCursor('\uff76\uff9e')).toBe(2)
    expect(providerStringCellWidth(provider, r2Text('kana_ga_x'))).toBe(3)
    expect(providerStringCellWidth(provider, '\u30ac')).toBe(2)
  })
})

describe('round2 corpus full coverage (231 cases)', () => {
  it('covers all categories including realistic', () => {
    const categories = new Set(round2Entries.map((e) => e.category))
    for (const required of [
      'ascii', 'mixed', 'cjk', 'emoji', 'zwj', 'tag', 'vs16', 'vs15', 'skin_tone',
      'flags', 'keycap', 'combining', 'kana', 'khmer', 'ligature', 'fevar', 'misc', 'realistic'
    ]) {
      expect(categories.has(required), `missing category ${required}`).toBe(true)
    }
    expect(round2Entries.length).toBe(231)
  })

  it('all 26 realistic entries: nominal width == Rust grapheme_sum (0 mismatches)', () => {
    const bad: string[] = []
    for (const e of round2Entries.filter((r) => r.category === 'realistic')) {
      const got = providerStringCellWidth(provider, e.text)
      if (got !== e.grapheme_sum) bad.push(`${e.id} rust=${e.grapheme_sum} js=${got}`)
    }
    expect(bad).toEqual([])
  })

  it('realistic cursor mismatches are exactly the documented VS15-shrink residual', () => {
    const bad: string[] = []
    for (const e of round2Entries.filter((r) => r.category === 'realistic')) {
      const got = simXtermCursor(e.text)
      if (got !== e.grapheme_sum) bad.push(e.id)
    }
    expect(bad.sort()).toEqual(['real_vs15_watch'])
  })

  it('whole-corpus nominal mismatches are exactly the documented residuals (U+17D8 + sun_text)', () => {
    const bad: Array<{ id: string; delta: number }> = []
    for (const e of round2Entries) {
      const got = providerStringCellWidth(provider, e.text)
      if (got !== e.grapheme_sum) bad.push({ id: e.id, delta: got - e.grapheme_sum })
    }
    expect(bad).toEqual([
      { id: 'zwj_grin_sun_text', delta: -1 },
      { id: 'bejyal', delta: -1 },
      { id: 'bejyal_a', delta: -1 },
      { id: 'bejyal_ctx', delta: -1 },
      { id: 'bejyal_pair', delta: -2 }
    ])
  })

  it('whole-corpus cursor mismatches are exactly the documented residuals (VS15 shrink + U+17D8 + sun_text)', () => {
    const bad: string[] = []
    for (const e of round2Entries) {
      const got = simXtermCursor(e.text)
      if (got !== e.grapheme_sum) bad.push(e.id)
    }
    expect(bad.sort()).toEqual(
      [
        'vs15_watch',
        'vs15_hourglass',
        'vs15_fast_forward',
        'vs15_earth',
        'vs15_laptop',
        'vs15_clock',
        'vs15_watch_context',
        'vs15_watch_pair',
        'zwj_grin_sun_text',
        'bejyal',
        'bejyal_a',
        'bejyal_ctx',
        'bejyal_pair',
        'mixed_watch_offset',
        'mixed_all_bad',
        'real_vs15_watch'
      ].sort()
    )
  })
})

// ── round2 emitted corpus（叶 R normalize_visible 后）────────────────────────
interface Round2EmittedEntry {
  id: string
  category: string
  original_hex: string
  emitted_hex: string
  emitted_text: string
  grapheme_hex: string[]
  grapheme_widths: number[]
  ratatui_grapheme_widths: number[]
  grapheme_sum: number
  display_width: number
  ratatui_line_width: number
}

const emittedEntries: Round2EmittedEntry[] = JSON.parse(
  readFileSync(resolve(round2Dir, 'rust_emitted_widths.json'), 'utf-8')
)

describe('round2 emitted corpus (Rust normalize_visible -> emitted)', () => {
  it('all 26 realistic entries emitted: nominal & cursor == Rust display_width (0 mismatches)', () => {
    const bad: string[] = []
    for (const e of emittedEntries.filter((r) => r.category === 'realistic')) {
      const nom = providerStringCellWidth(provider, e.emitted_text)
      const cur = simXtermCursor(e.emitted_text)
      if (nom !== e.display_width || cur !== e.display_width) {
        bad.push(`${e.id} rust=${e.display_width} nom=${nom} cur=${cur}`)
      }
    }
    expect(bad).toEqual([])
  })

  it('Rust cjk::grapheme_width equals ratatui per-grapheme CellWidth for all emitted entries', () => {
    const bad = emittedEntries
      .filter((e) => JSON.stringify(e.grapheme_widths) !== JSON.stringify(e.ratatui_grapheme_widths))
      .map((e) => e.id)
    expect(bad).toEqual([])
  })

  it('emitted mismatches are exactly documented residuals (U+17D8 clamp + sun_text lookahead)', () => {
    const bad: Array<{ id: string; delta: number }> = []
    for (const e of emittedEntries) {
      const nom = providerStringCellWidth(provider, e.emitted_text)
      const cur = simXtermCursor(e.emitted_text)
      expect(nom, `${e.id} nominal==cursor guard`).toBe(cur)
      if (nom !== e.display_width) bad.push({ id: e.id, delta: nom - e.display_width })
    }
    expect(bad).toEqual([
      { id: 'zwj_grin_sun_text', delta: -1 },
      { id: 'bejyal', delta: -1 },
      { id: 'bejyal_a', delta: -1 },
      { id: 'bejyal_ctx', delta: -1 },
      { id: 'bejyal_pair', delta: -2 }
    ])
  })
})
