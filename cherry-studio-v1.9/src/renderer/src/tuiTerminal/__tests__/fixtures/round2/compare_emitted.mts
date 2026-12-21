import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'

const here = dirname(fileURLToPath(import.meta.url))
const providerPath = resolve(here, '../../../xtermUnicodeProvider.ts')
const providerUrl = new URL('file:///' + providerPath.replace(/\\/g, '/')).href
const providerNamespace = await import(providerUrl)
type ProviderModule = typeof import('../../../xtermUnicodeProvider')
const providerMod = ((providerNamespace as { default?: ProviderModule }).default ?? providerNamespace) as ProviderModule
const { createEurekaUnicodeWidthProvider, providerStringCellWidth, extractWidth, extractShouldJoin } = providerMod

interface Row {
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
const rows = JSON.parse(readFileSync(resolve(here, 'rust_emitted_widths.json'), 'utf-8')) as Row[]
const provider = createEurekaUnicodeWidthProvider()

function hexToStr(hex: string): string {
  return hex
    .split(/\s+/)
    .filter(Boolean)
    .map((h) => String.fromCodePoint(parseInt(h, 16)))
    .join('')
}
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

interface Mismatch {
  id: string
  category: string
  emitted_hex: string
  rust_display_width: number
  rust_grapheme_sum: number
  rust_ratatui_line_width: number
  js_nominal: number
  xterm_cursor: number
  delta_nominal: number
  delta_cursor: number
}
const nominalMismatches: Mismatch[] = []
const cursorMismatches: Mismatch[] = []
const perGraphemeMismatches: Array<Record<string, unknown>> = []
const ratatuiLineDiffEvents: Array<Record<string, unknown>> = []
const byCategory: Record<string, { total: number; nominal_bad: number; cursor_bad: number }> = {}
let graphemeCount = 0

for (const r of rows) {
  const nominal = providerStringCellWidth(provider, r.emitted_text)
  const cursor = simXtermCursor(r.emitted_text)
  const cat = (byCategory[r.category] ??= { total: 0, nominal_bad: 0, cursor_bad: 0 })
  cat.total++
  if (nominal !== r.display_width) {
    cat.nominal_bad++
    nominalMismatches.push({
      id: r.id, category: r.category, emitted_hex: r.emitted_hex,
      rust_display_width: r.display_width, rust_grapheme_sum: r.grapheme_sum,
      rust_ratatui_line_width: r.ratatui_line_width, js_nominal: nominal, xterm_cursor: cursor,
      delta_nominal: nominal - r.display_width, delta_cursor: cursor - r.display_width
    })
  }
  if (cursor !== r.display_width) {
    cat.cursor_bad++
    cursorMismatches.push({
      id: r.id, category: r.category, emitted_hex: r.emitted_hex,
      rust_display_width: r.display_width, rust_grapheme_sum: r.grapheme_sum,
      rust_ratatui_line_width: r.ratatui_line_width, js_nominal: nominal, xterm_cursor: cursor,
      delta_nominal: nominal - r.display_width, delta_cursor: cursor - r.display_width
    })
  }
  if (r.ratatui_line_width !== r.display_width) {
    ratatuiLineDiffEvents.push({
      id: r.id, category: r.category, display_width: r.display_width, ratatui_line_width: r.ratatui_line_width
    })
  }
  r.grapheme_hex.forEach((ghex, i) => {
    graphemeCount++
    const g = hexToStr(ghex)
    const gn = providerStringCellWidth(provider, g)
    const gc = simXtermCursor(g)
    const rustG = r.grapheme_widths[i]
    const ratG = r.ratatui_grapheme_widths[i]
    if (gn !== rustG || gc !== rustG || rustG !== ratG) {
      perGraphemeMismatches.push({
        id: r.id, index: i, ghex, rust_grapheme_width: rustG, ratatui_grapheme_width: ratG,
        js_nominal: gn, xterm_cursor: gc
      })
    }
  })
}

const realistic = rows.filter((r) => r.category === 'realistic')
const realNominalBad = realistic.filter((r) => providerStringCellWidth(provider, r.emitted_text) !== r.display_width).map((r) => r.id)
const realCursorBad = realistic.filter((r) => simXtermCursor(r.emitted_text) !== r.display_width).map((r) => r.id)
const rGraphemeRatatuiDiff = rows.filter((r) => JSON.stringify(r.grapheme_widths) !== JSON.stringify(r.ratatui_grapheme_widths)).map((r) => r.id)

const summary = {
  provider_version: provider.version,
  rust_layout: 'cjk::normalize_visible (read-only include from module16) -> cjk::display_width / cjk::grapheme_width (ratatui CellWidth +1 for FF9E/FF9F)',
  total_cases: rows.length,
  total_graphemes: graphemeCount,
  emitted_nominal_mismatches: nominalMismatches.length,
  emitted_cursor_mismatches: cursorMismatches.length,
  emitted_per_grapheme_mismatches: perGraphemeMismatches.length,
  emitted_grapheme_width_vs_ratatui_mismatches: rGraphemeRatatuiDiff.length,
  ratatui_whole_line_diff_events: ratatuiLineDiffEvents.length,
  realistic_cases: realistic.length,
  realistic_nominal_mismatches: realNominalBad.length,
  realistic_cursor_mismatches: realCursorBad.length,
  realistic_bad_nominal_ids: realNominalBad,
  realistic_bad_cursor_ids: realCursorBad,
  by_category: Object.fromEntries(Object.entries(byCategory).sort())
}
const out = { summary, nominal_mismatches: nominalMismatches, cursor_mismatches: cursorMismatches, per_grapheme_mismatches: perGraphemeMismatches, ratatui_line_diff_events: ratatuiLineDiffEvents }
writeFileSync(resolve(here, 'emitted_compare.json'), JSON.stringify(out, null, 2) + '\n', 'utf-8')
console.log(JSON.stringify(summary, null, 2))
if (process.argv.includes('--verbose')) {
  console.log('NOMINAL_MISMATCHES', JSON.stringify(nominalMismatches, null, 2))
  console.log('PER_GRAPHEME', JSON.stringify(perGraphemeMismatches, null, 2))
}
process.exitCode = 0
