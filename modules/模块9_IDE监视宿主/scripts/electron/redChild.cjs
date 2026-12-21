// redChild.cjs——G-6a Task 6a-5 红锚子进程：无防护形态复刻 F7 现场。
//
// 复刻对象（20260906_模块0_IDE面板watcher卡死主进程级联死亡.md RC-2）：
//   app.log 00:19:48 `Uncaught Exception: Invalid package d:\eureka_agent\vscode\
//   extensions\css-language-features\server\test\pathCompletionFixtures\src\data\foo.asar`
//   ——watcher 扫描触到 .asar 后缀路径，Electron asar 化 fs 解析失败同步抛。
//
// 无防护形态 = ① 裸订阅（subscribe 零 ignore——无 .asar 过滤）② 初扫逐路径
// statSync 无 try-catch（chokidar 初扫同形——F7 的崩溃点在扫描期 stat，非事件期）。
// 本探针两者皆做：walk 为 F7 同形主红锚（确定性，订阅建立即触发）；
// 事件路径 stat（setImmediate 异步上下文 = chokidar 回调同形）为第二触发面。
//
// 用法：由 probeMain.cjs 经 utilityProcess.fork 拉起（argv[2] = 投毒树根）。
//
// 取证插桩说明（不改变红锚语义）：Windows 下管道 stdout/stderr 为异步写，首轮实测
// 崩溃时 Node 打印的 uncaught 错误行在进程退出前未冲入管道（证据缺口）。故 stat
// 抛错点先经 fs.writeSync(2,·) 同步落错误原文再原样 rethrow——崩溃照旧发生
// （catch 仅取证不吸收），uncaught 致死语义零变更。
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const parcelWatcher = require('@parcel/watcher')

const root = process.argv[2]
if (!root) {
  console.error('RED_CHILD_USAGE root 必填')
  process.exit(2)
}

/** 取证：同步落盘抛错原文后 rethrow（不改变 uncaught 致死路径）。 */
function statUnprotected(p) {
  try {
    return fs.statSync(p) // ← 无防护点：Electron asar 化 fs 在此同步抛 Invalid package
  } catch (e) {
    fs.writeSync(2, `RED_STAT_THROW message=${e && e.message ? e.message : String(e)} path=${p}\n`)
    throw e
  }
}

/** F7 同形初扫：逐路径 statSync，无兜底（.asar 段路径 → Invalid package 同步抛）。 */
function walk(dir) {
  for (const name of fs.readdirSync(dir)) {
    const p = path.join(dir, name)
    const st = statUnprotected(p)
    console.log('WALK_STAT_OK ' + p)
    if (st.isDirectory()) walk(p)
  }
}

async function main() {
  await parcelWatcher.subscribe(
    root,
    (err, events) => {
      if (err) {
        console.error('SUB_ERR ' + String(err && err.message ? err.message : err))
        return
      }
      for (const e of events) {
        console.log('EVENT ' + e.type + ' ' + String(e.path))
        const p = String(e.path)
        // 事件路径 stat 同形无防护（异步回调上下文 = F7 chokidar 回调形态）
        setImmediate(() => {
          statUnprotected(p)
          console.log('EVENT_STAT_OK ' + p)
        })
      }
    },
    { backend: 'windows' } // 裸订阅：零 ignore（无防护形态定义①）
  )
  console.log('CHILD_SUBSCRIBED root=' + root)
  // 初扫在 setImmediate 中执行——同步抛成为 uncaughtException（F7 app.log 同形），
  // 而非 unhandledRejection（形态保真：F7 栈为 Uncaught Exception）。
  setImmediate(() => {
    walk(root)
    console.log('WALK_DONE_NO_CRASH') // 有防护形态才会到达此处；红锚下不得出现
  })
}

main().catch((e) => {
  console.error('RED_CHILD_MAIN_THROW ' + String(e && e.stack ? e.stack : e))
  process.exit(3)
})
