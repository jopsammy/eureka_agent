import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'
import * as providerNamespace from '../../../xtermUnicodeProvider'

type ProviderModule = typeof import('../../../xtermUnicodeProvider')
const providerMod = ((providerNamespace as { default?: ProviderModule }).default ??
  providerNamespace) as ProviderModule
const { createEurekaUnicodeWidthProvider, providerStringCellWidth } = providerMod

const here = dirname(fileURLToPath(import.meta.url))
const rustEntries = JSON.parse(readFileSync(resolve(here, 'rust_widths.json'), 'utf-8')) as Array<{
  id: string
  category: string
  grapheme_hex: string[]
  grapheme_widths: number[]
  total_width: number
}>

const corpusText = new Map<string, string>()
for (const line of readFileSync(resolve(here, 'corpus.tsv'), 'utf-8').split(/\r?\n/)) {
  const trimmed = line.trim()
  if (!trimmed || trimmed.startsWith('#')) continue
  const [id, , hexPart] = trimmed.split('\t')
  const text = (hexPart ?? '')
    .split(/\s+/)
    .filter(Boolean)
    .map((h) => String.fromCodePoint(parseInt(h, 16)))
    .join('')
  corpusText.set(id, text)
}

const hexToStr = (hex: string): string =>
  hex
    .split(/\s+/)
    .filter(Boolean)
    .map((h) => String.fromCodePoint(parseInt(h, 16)))
    .join('')

const provider = createEurekaUnicodeWidthProvider()
const rows: Array<Record<string, unknown>> = []
const byCategory = new Map<string, { items: number; mismatches: number }>()
let mismatches = 0

for (const e of rustEntries) {
  const jsGraphemeWidths: number[] = []
  const graphemeMismatch: string[] = []
  e.grapheme_hex.forEach((hex, i) => {
    const js = providerStringCellWidth(provider, hexToStr(hex))
    jsGraphemeWidths.push(js)
    if (js !== e.grapheme_widths[i]) {
      graphemeMismatch.push(`${e.id}#${i}: rust=${e.grapheme_widths[i]} js=${js}`)
      mismatches++
    }
  })
  const totalJs = providerStringCellWidth(provider, corpusText.get(e.id) ?? '')
  const totalMatch = totalJs === e.total_width
  if (!totalMatch) mismatches++
  const cat = byCategory.get(e.category) ?? { items: 0, mismatches: 0 }
  cat.items++
  if (graphemeMismatch.length || !totalMatch) cat.mismatches++
  byCategory.set(e.category, cat)
  rows.push({
    id: e.id,
    category: e.category,
    grapheme_hex: e.grapheme_hex,
    rust_grapheme_widths: e.grapheme_widths,
    js_grapheme_widths: jsGraphemeWidths,
    rust_total_width: e.total_width,
    js_total_width: totalJs,
    match: graphemeMismatch.length === 0 && totalMatch,
    mismatch_detail: graphemeMismatch
  })
}

const out = {
  provider_version: provider.version,
  rust: 'unicode-width 0.2.3 + unicode-segmentation 1.13.3 (UnicodeWidthStr::width(grapheme))',
  js: 'EurekaUnicodeWidthProvider (xterm IUnicodeVersionProvider) folding same as UnicodeService.getStringCellWidth',
  total_cases: rows.length,
  mismatches,
  by_category: Object.fromEntries([...byCategory.entries()].sort()),
  rows
}
writeFileSync(resolve(here, 'corpus_compare.json'), JSON.stringify(out, null, 2) + '\n', 'utf-8')
console.log(JSON.stringify({ total_cases: out.total_cases, mismatches: out.mismatches, by_category: out.by_category }, null, 2))
if (mismatches > 0) {
  console.error(JSON.stringify(rows.filter((r) => !r.match).map((r) => r.mismatch_detail), null, 2))
  process.exit(1)
}
