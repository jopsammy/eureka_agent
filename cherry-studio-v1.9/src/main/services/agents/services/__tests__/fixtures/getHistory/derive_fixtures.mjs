// A-1 fixture 机械派生脚本（test_design §〇-5：fixture ≠ 手写镜像，派生脚本同目录落盘可复跑）。
// 源：T9-B.0 实帧资产 forensics_frames_history.json 的 bridge_raw_head（桥投影 GET /api/session/:id/message 实抓载荷头两条）。
// 派生规则（纯机械）：取 bridge_raw_head 原样记录 → 包为桥端点响应体 { data: [...] }；零字段改写、零增删。
// 复跑：node derive_fixtures.mjs
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

// W4 归档迁移（2026-12-22）：f13 raw 证据已外置到仓库外归档根。
const SOURCE = 'D:/eureka_agent_archive_20261222/external/archive-raw/trae-documents/f13-infra-sweep/evidence/T9B/forensics_frames_history.json'
const here = dirname(fileURLToPath(import.meta.url))

const src = JSON.parse(readFileSync(SOURCE, 'utf8'))
if (!Array.isArray(src.bridge_raw_head) || src.bridge_raw_head.length === 0) {
  throw new Error('source bridge_raw_head missing or empty')
}

const body = { data: src.bridge_raw_head }
const out = join(here, 'kernel_bridge_records_round1.json')
writeFileSync(out, JSON.stringify(body, null, 2))
console.log(`derived ${src.bridge_raw_head.length} records -> ${out}`)
console.log(`source: ${SOURCE} (session=${src.session}, ts=${src.ts})`)
