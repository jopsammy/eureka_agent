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
  text: string
  grapheme_hex: string[]
  grapheme_widths: number[]
  grapheme_sum: number
  total_width: number
  char_widths: number[]
}
const rows = JSON.parse(readFileSync(resolve(here, 'rust_raw_widths.json'), 'utf-8')) as Row[]
const provider = createEurekaUnicodeWidthProvider()

function hexToStr(hex: string): string {
  return hex
    .split(/\s+/)
    .filter(Boolean)
    .map((h) => String.fromCodePoint(parseInt(h, 16)))
    .join('')
}

interface CharTrace {
  cp: string
  chW: number
  oldW: number
  join: boolean
  delta: number
}

function simXtermCursor(text: string): { x: number; nominal: number; chars: CharTrace[] } {
  let x = 0
  let nominal = 0
  let preceding = 0
  const chars: CharTrace[] = []
  for (const ch of text) {
    const cp = ch.codePointAt(0) as number
    const info = provider.charProperties(cp, preceding)
    const chW = extractWidth(info)
    const shouldJoin = extractShouldJoin(info)
    const oldW = shouldJoin ? extractWidth(preceding) : 0
    preceding = info
    nominal += shouldJoin ? chW - oldW : chW
    if (shouldJoin) {
      // InputHandler.print: delta = chW - oldWidth; only positive delta advances cells.
      if (chW - oldW > 0) x += chW - oldW
    } else {
      x += chW
    }
    chars.push({
      cp: 'U+' + cp.toString(16).toUpperCase(),
      chW,
      oldW,
      join: shouldJoin,
      delta: shouldJoin ? chW - oldW : chW
    })
  }
  return { x, nominal, chars }
}

interface Mismatch {
  id: string
  category: string
  kind: string
  rust_grapheme_sum: number
  rust_total: number
  js_nominal: number
  xterm_cursor: number
  grapheme_widths?: number[]
  provider_grapheme_widths?: number[]
  chars?: CharTrace[]
  hex: string
}
const nominalGsumMismatches: Mismatch[] = []
const cursorGsumMismatches: Mismatch[] = []
const nominalTotalMismatches: Mismatch[] = []
const cursorTotalMismatches: Mismatch[] = []
const perGraphemeMismatches: Mismatch[] = []
const crossGraphemeEvents: Array<Record<string, unknown>> = []
const byCategory: Record<string, { total: number; nominal_gsum_bad: number; cursor_gsum_bad: number; nominal_total_bad: number; cursor_total_bad: number }> = {}
let graphemeCount = 0

for (const r of rows) {
  const jsNominal = providerStringCellWidth(provider, r.text)
  const sim = simXtermCursor(r.text)
  const hex = [...r.text].map((c) => (c.codePointAt(0) as number).toString(16).toUpperCase()).join(' ')
  const cat = (byCategory[r.category] ??= { total: 0, nominal_gsum_bad: 0, cursor_gsum_bad: 0, nominal_total_bad: 0, cursor_total_bad: 0 })
  cat.total++
  if (jsNominal !== r.grapheme_sum) {
    cat.nominal_gsum_bad++
    nominalGsumMismatches.push({ id: r.id, category: r.category, kind: 'nominal_vs_grapheme_sum', rust_grapheme_sum: r.grapheme_sum, rust_total: r.total_width, js_nominal: jsNominal, xterm_cursor: sim.x, grapheme_widths: r.grapheme_widths, hex, chars: sim.chars })
  }
  if (sim.x !== r.grapheme_sum) {
    cat.cursor_gsum_bad++
    cursorGsumMismatches.push({ id: r.id, category: r.category, kind: 'cursor_vs_grapheme_sum', rust_grapheme_sum: r.grapheme_sum, rust_total: r.total_width, js_nominal: jsNominal, xterm_cursor: sim.x, grapheme_widths: r.grapheme_widths, hex, chars: sim.chars })
  }
  if (jsNominal !== r.total_width) {
    cat.nominal_total_bad++
    nominalTotalMismatches.push({ id: r.id, category: r.category, kind: 'nominal_vs_total', rust_grapheme_sum: r.grapheme_sum, rust_total: r.total_width, js_nominal: jsNominal, xterm_cursor: sim.x, grapheme_widths: r.grapheme_widths, hex })
  }
  if (sim.x !== r.total_width) {
    cat.cursor_total_bad++
    cursorTotalMismatches.push({ id: r.id, category: r.category, kind: 'cursor_vs_total', rust_grapheme_sum: r.grapheme_sum, rust_total: r.total_width, js_nominal: jsNominal, xterm_cursor: sim.x, grapheme_widths: r.grapheme_widths, hex })
  }
  if (r.total_width !== r.grapheme_sum) {
    crossGraphemeEvents.push({ id: r.id, category: r.category, rust_total: r.total_width, rust_grapheme_sum: r.grapheme_sum, grapheme_hex: r.grapheme_hex })
  }
  r.grapheme_hex.forEach((ghex, i) => {
    graphemeCount++
    const g = hexToStr(ghex)
    const gNom = providerStringCellWidth(provider, g)
    const gCursor = simXtermCursor(g).x
    const rustG = r.grapheme_widths[i]
    if (gNom !== rustG || gCursor !== rustG) {
      perGraphemeMismatches.push({
        id: r.id, category: r.category, kind: `grapheme#${i}`, rust_grapheme_sum: rustG, rust_total: rustG,
        js_nominal: gNom, xterm_cursor: gCursor, hex: ghex, grapheme_widths: [rustG], provider_grapheme_widths: [gNom]
      })
    }
  })
}

const realistic = rows.filter((r) => r.category === 'realistic')
const realBadNominal = realistic.filter((r) => providerStringCellWidth(provider, r.text) !== r.grapheme_sum).map((r) => r.id)
const realBadCursor = realistic.filter((r) => simXtermCursor(r.text).x !== r.grapheme_sum).map((r) => ({ id: r.id, rust_gsum: r.grapheme_sum, cursor: simXtermCursor(r.text).x }))

const summary = {
  provider_version: provider.version,
  total_cases: rows.length,
  total_graphemes: graphemeCount,
  nominal_vs_grapheme_sum_mismatches: nominalGsumMismatches.length,
  cursor_vs_grapheme_sum_mismatches: cursorGsumMismatches.length,
  nominal_vs_total_mismatches: nominalTotalMismatches.length,
  cursor_vs_total_mismatches: cursorTotalMismatches.length,
  per_grapheme_mismatches: perGraphemeMismatches.length,
  cross_grapheme_events: crossGraphemeEvents.length,
  realistic_cases: realistic.length,
  realistic_nominal_mismatches: realBadNominal.length,
  realistic_cursor_mismatches: realBadCursor.length,
  realistic_bad_nominal_ids: realBadNominal,
  realistic_bad_cursor: realBadCursor,
  by_category: Object.fromEntries(Object.entries(byCategory).sort())
}

const out = {
  summary,
  nominal_gsum_mismatches: nominalGsumMismatches,
  cursor_gsum_mismatches: cursorGsumMismatches,
  nominal_total_mismatches: nominalTotalMismatches,
  cursor_total_mismatches: cursorTotalMismatches,
  per_grapheme_mismatches: perGraphemeMismatches,
  cross_grapheme_events: crossGraphemeEvents
}
writeFileSync(resolve(here, 'raw_compare.json'), JSON.stringify(out, null, 2) + '\n', 'utf-8')
console.log(JSON.stringify(summary, null, 2))
if (process.argv.includes('--verbose')) {
  for (const m of cursorGsumMismatches) console.log('CURSOR_GSUM', JSON.stringify(m))
  for (const m of nominalGsumMismatches) console.log('NOMINAL_GSUM', JSON.stringify(m))
}
process.exitCode = 0
