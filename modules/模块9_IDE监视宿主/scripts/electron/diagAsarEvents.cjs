// diagAsarEvents.cjs——诊断：@parcel/watcher 对 .asar 段路径的原始事件投递行为。
// 用法（模块9 目录下）：python launcher.py node scripts/electron/diagAsarEvents.cjs <tree>
// 订阅与 parcelEngineAdapter 同形（backend 钉死 + \\?\ 前缀 + root 层 ignorePaths），
// 打印 3s 内全部原始事件（含被 JS 早退过滤的），由外部在订阅期间写入注入。
'use strict'
const path = require('node:path')
const parcelWatcher = require('@parcel/watcher')

const root = process.argv[2]
const prefixed = '\\\\?\\' + root.replace(/\//g, '\\')
const IGNORE_DIRS = ['node_modules', '.git', 'dist', 'build', 'out', 'coverage', '.next']
const ignore = IGNORE_DIRS.map((n) => `${prefixed}\\${n}`)

async function main() {
  const sub = await parcelWatcher.subscribe(
    prefixed,
    (err, events) => {
      if (err) {
        console.log('DIAG_ERR ' + String(err && err.message ? err.message : err))
        return
      }
      for (const e of events) console.log('DIAG_EVENT ' + e.type + ' ' + String(e.path))
    },
    { backend: 'windows', ignore }
  )
  console.log('DIAG_SUBSCRIBED ' + prefixed)
  setTimeout(async () => {
    await sub.unsubscribe()
    console.log('DIAG_DONE')
    process.exit(0)
  }, 4000)
}
main().catch((e) => {
  console.log('DIAG_FATAL ' + String(e && e.stack ? e.stack : e))
  process.exit(1)
})
