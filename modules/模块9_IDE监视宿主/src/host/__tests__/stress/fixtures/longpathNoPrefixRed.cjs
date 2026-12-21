// longpathNoPrefixRed.cjs——6a-2 V1 红臂B fixture：无前缀订阅长路径树（零 ignore），
// 测量 V1②「入引擎 \\?\ 前缀」的必要性——无前缀形态在 ≥260 树上的事件可达性
// （G-3a 三臂均未测 root 无前缀形态：red=glob 崩溃 / 两绿臂 root 均带前缀）。
// 本臂是真实测量不是断言预设立场：丢帧（events=0）或订阅失败 = 红成立；
// 事件到达 = 记录为本族发现（红锚转由臂A 承载）。
//
// 用法：node longpathNoPrefixRed.cjs <rootPlain> <filePlain>
const fs = require('node:fs')
const watcher = require('@parcel/watcher')

const [root, file] = process.argv.slice(2)
if (!root || !file) {
  console.error('usage: node longpathNoPrefixRed.cjs <root> <file>')
  process.exit(2)
}

function toPrefixed(p) {
  return '\\\\?\\' + p.replace(/\//g, '\\')
}

async function main() {
  let events = 0
  let subError = null
  let sub = null
  try {
    sub = await watcher.subscribe(root, (err, evts) => {
      if (err) {
        console.log('EVENT_ERR ' + String(err && err.message ? err.message : err))
        return
      }
      events += evts.length
    })
  } catch (e) {
    subError = String(e && e.message ? e.message : e)
  }
  if (subError !== null) {
    console.log('RESULT ' + JSON.stringify({ mode: 'red-no-prefix', subError, events: 0 }))
    process.exit(0) // 订阅失败本身是红证据，进程正常退出（失败关闭形态）
    return
  }
  console.log('SUBSCRIBE_OK')
  fs.writeFileSync(toPrefixed(file), 'red-arm-b')
  // 观察窗 3s = G-1a C3 帧延迟 max 172.71ms ×17 余量（丢帧判定窗）
  await new Promise((r) => setTimeout(r, 3000))
  console.log('RESULT ' + JSON.stringify({ mode: 'red-no-prefix', subError: null, events }))
  await sub.unsubscribe()
  process.exit(0)
}

main().catch((e) => {
  console.log('RESULT ' + JSON.stringify({ mode: 'red-no-prefix', fatal: String(e) }))
  process.exit(1)
})
