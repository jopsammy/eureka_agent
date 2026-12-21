// b6StormWriter.cjs——G-6b Task 6b 风暴注入器（独立 utilityProcess，先红后绿的「刺激源」）。
//
// 为什么要独立进程：B6 的口径是「主进程（Electron Browser 进程）仅消费薄帧」——
// 注入负载若落在被测主进程内，M2/M3 会把注入器自身成本记到主进程头上（假红）。
// 生产现场的风暴来自外部进程（构建工具/IDE/格式化器），独立注入进程 = 生产同构。
// 口径差异显式登记：G-1a B-1 probe.js 的注入在主进程内（含注入负载，偏严）；
// 本注入器独立（纯消费口径，偏宽）——两侧结论均以 M3 绿档 50ms 判定，见 REPORT。
//
// 注入面逐字同构 G-1a probe.js measureStorm（同一探针原则，增强A §A3.3）：
//   dir 清空 → 128 worker 并发写 `s_{i%uniq}.txt`（每次新内容）+ 向 noiseDir 注入
//   noiseWrites 个文件（node_modules 死参数/早退过滤探针）。
//
// 协议（父 → 子）：{type:'inject', dir, uniq, total, noiseDir, noiseWrites}
//                {type:'shutdown'}
// 协议（子 → 父）：{type:'injected', injectMs} / {type:'inject-error', error}
'use strict'
const fs = require('node:fs')
const path = require('node:path')

function report(obj) {
  try {
    process.parentPort.postMessage(obj)
  } catch {
    /* 信道已死，丢弃 */
  }
}

async function runInject(msg) {
  const { dir, uniq, total, noiseDir, noiseWrites } = msg
  fs.mkdirSync(dir, { recursive: true })
  for (const f of fs.readdirSync(dir)) fs.rmSync(path.join(dir, f), { recursive: true, force: true })
  fs.mkdirSync(noiseDir, { recursive: true })

  const t0 = performance.now()
  let idx = 0
  async function worker() {
    while (idx < total) {
      const i = idx++
      await fs.promises.writeFile(path.join(dir, `s_${i % uniq}.txt`), `storm ${i} ${Math.random()}`)
    }
  }
  const workers = []
  for (let k = 0; k < 128; k++) workers.push(worker())
  for (let i = 0; i < noiseWrites; i++) {
    await fs.promises.writeFile(path.join(noiseDir, `noise_${i}.txt`), `n${i}`)
  }
  await Promise.all(workers)
  report({ type: 'injected', injectMs: +(performance.now() - t0).toFixed(1) })
}

process.parentPort.on('message', (e) => {
  const msg = e && e.data
  if (!msg || typeof msg !== 'object') return
  if (msg.type === 'inject') {
    runInject(msg).catch((err) => report({ type: 'inject-error', error: String(err && err.stack ? err.stack : err) }))
  } else if (msg.type === 'shutdown') {
    process.exit(0)
  }
})
