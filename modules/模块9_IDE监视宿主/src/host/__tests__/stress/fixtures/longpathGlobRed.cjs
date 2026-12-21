// longpathGlobRed.cjs——6a-2 V1 红臂A fixture（子进程隔离运行，pool=forks 之外再隔一层：
// #250 崩溃形态 0xC0000409 是进程级致命，绝不在 vitest fork 内直接引爆）。
//
// 复刻 #250/G-3a red-glob-control 的真实结构：root = **短基座**（plain，无前缀）
// + glob ignore（'**/node_modules/**'）+ 深层 ≥260 UTF-16 字符文件写入 →
// 事件长路径进 wrapper.js isGlob 分类后的 ignoreGlobs → C++ std::regex 匹配长
// 路径 → 预期进程崩溃 exitCode 3221226505（0xC0000409，G-3a 前置实证
// ignorepaths_longpath_report.json arms[0]，0.78s 即崩）。
// 【注意】root 必须是短路径：≥260 root 无前缀订阅在 subscribe 即 "Invalid handle"
// 失败（本族首跑实证），事件流不到 regex，无法复现崩溃。
//
// 用法：node longpathGlobRed.cjs <shortBasePlain> <longFilePlain>
// 输出（ASCII-only，防控制台编码污染）：SUBSCRIBE_OK / EVENT <type> <pathLen> /
// RESULT {...}（若未崩溃）。崩溃则无 RESULT，exitCode 即红证据。
const fs = require('node:fs')
const watcher = require('@parcel/watcher')

const [root, file] = process.argv.slice(2)
if (!root || !file) {
  console.error('usage: node longpathGlobRed.cjs <root> <file>')
  process.exit(2)
}

function toPrefixed(p) {
  return '\\\\?\\' + p.replace(/\//g, '\\')
}

let events = 0
let crashed = false

async function main() {
  const sub = await watcher.subscribe(
    root, // 生产形态：无前缀 + glob ignore（#250 翻车配置）
    (err, evts) => {
      if (err) {
        console.log('EVENT_ERR ' + String(err && err.message ? err.message : err))
        return
      }
      events += evts.length
      for (const e of evts) console.log('EVENT ' + e.type + ' len=' + String(e.path).length)
    },
    { backend: 'windows', ignore: ['**/node_modules/**'] }
  )
  console.log('SUBSCRIBE_OK')
  // 触发事件：写深层长路径文件（fs 侧加前缀——隔离变量：红只来自引擎 glob 形态）
  fs.writeFileSync(toPrefixed(file), 'red-arm-a')
  // 观察窗 3s：崩溃预期在事件投递路径上发生（G-3a 红臂 0.78s 即崩）
  await new Promise((r) => setTimeout(r, 3000))
  console.log('RESULT ' + JSON.stringify({ mode: 'red-glob-control', events, crashed }))
  await sub.unsubscribe()
  process.exit(0)
}

main().catch((e) => {
  console.log('RESULT ' + JSON.stringify({ mode: 'red-glob-control', events, crashed, error: String(e) }))
  process.exit(1)
})
