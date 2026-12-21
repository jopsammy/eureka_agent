// mirrorCostProbe.mjs——G-6a 承接项 D-6a 指纹镜像成本实测探针（standalone Node
// 脚本，不经 vitest；node 须经 python launcher 绕行——P-A2 安全层）。
//
// 目的：在真实大仓（缺省 d:\eureka_agent，~35k 文件含 .asar/node_modules）实测
// 「一次全量指纹镜像快照」的成本与 30s 周期（clocks.FINGERPRINT_MIRROR_SNAPSHOT_INTERVAL_MS，
// G-5 标定）的真实占空比，验证或证伪 G-5 的 30s 标定。
//
// 生产同构口径声明（同步源注释，与 soakProbe.mjs 同纪律）：
// - ignore 过滤：直接用 dist 出口的 shouldIgnoreEarlyExit + normalizePath
//   （src/shared/ignoreRules.ts / pathNorm.ts——no-glob 早退 matcher，V1 裁决路线 a
//   的生产口径）；目录段命中即剪枝不递归，'.asar' 后缀文件剔除。
// - 条目指纹：与 src/host/pipeline/fileFingerprint.ts statSnapshotEntry 逐字同构
//   （stat → { path, mtimeMs: Math.floor(s.mtimeMs), size }，stat-only 双键、禁全文——
//   增强C stateMirror 明文纪律）。
// - 顺序 stat：与生产 snapshotInterest/buildSnapshot 的顺序 await 同构（不并发——
//   测最保守上界；G-1a stat100 实测并发 stat 反而更快（1ms/100 路径），顺序是上界口径）。
//
// 重要口径注记：生产镜像（HostPipeline.emitMirrorNow → snapshotInterest）实际只扫
// 兴趣集（≤REVALIDATE_MAX_PATHS=100，成本已由 G-1a stat100 标定 4.19-8.22ms）。
// 本探针测的是「若镜像扩为全树」的假想全量快照成本——D-6a 任务原文要求的真实大仓
// 占空比实测；若全树口径占空比仍远低于阈值，则兴趣集口径（生产）的 30s 标定更成立。
//
// 用法（模块9 目录下）：
//   python launcher.py node scripts/mirrorCostProbe.mjs --root d:\eureka_agent --out <abs json> [--rounds 3]
// 输出：JSON（rounds 逐轮明细 + summary 汇总）；控制台逐轮一行 + 末行 MIRROR_DONE。
import { readdir, stat } from 'node:fs/promises'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { normalizePath, shouldIgnoreEarlyExit } from '../dist/index.js'

const HERE = dirname(fileURLToPath(import.meta.url))
const REPO_ROOT = resolve(HERE, '..', '..', '..')

function parseArgs(argv) {
  const args = { root: REPO_ROOT, out: null, rounds: 3 }
  for (let i = 0; i < argv.length; i += 2) {
    const k = argv[i].replace(/^--/, '')
    const v = argv[i + 1]
    if (!(k in args)) throw new Error(`unknown arg --${k}`)
    args[k] = k === 'out' || k === 'root' ? v : Number(v)
  }
  if (!args.out) throw new Error('--out <abs json path> 必填')
  if (!(args.rounds > 0)) throw new Error('rounds 必须为正数')
  return args
}

/** 全树一轮快照：ignore 剪枝 walk + kept 文件顺序 stat（生产同构口径，见文件头）。 */
async function snapshotOnce(root) {
  const t0 = performance.now()
  let dirsVisited = 0
  let dirsIgnored = 0
  let filesKept = 0
  let filesIgnored = 0
  let symlinksSkipped = 0
  let statErrors = 0
  let readErrors = 0
  let bytesTotal = 0

  async function walk(dir) {
    let entries
    try {
      entries = await readdir(dir, { withFileTypes: true })
    } catch {
      readErrors++
      return
    }
    dirsVisited++
    for (const e of entries) {
      const full = join(dir, e.name)
      if (e.isSymbolicLink()) {
        symlinksSkipped++ // 符号链接不跟随（防环；生产无全树走查口径，保守跳过）
        continue
      }
      const norm = normalizePath(full)
      if (e.isDirectory()) {
        if (shouldIgnoreEarlyExit(norm + '/')) {
          dirsIgnored++ // 目录段命中 → 剪枝不递归（no-glob 早退同构）
          continue
        }
        await walk(full)
      } else if (e.isFile()) {
        if (shouldIgnoreEarlyExit(norm)) {
          filesIgnored++ // '.asar' 后缀剔除
          continue
        }
        filesKept++
        try {
          const s = await stat(full) // statSnapshotEntry 同构（mtimeMs 取整略——测成本不比对）
          bytesTotal += s.size
        } catch {
          statErrors++ // ENOENT/EPERM 竞态（如后台 churn 删除）→ 生产口径同为跳过
        }
      }
    }
  }

  await walk(root)
  const wallMs = Math.round((performance.now() - t0) * 100) / 100
  return {
    wallMs,
    dirsVisited,
    dirsIgnored,
    filesKept,
    filesIgnored,
    symlinksSkipped,
    statErrors,
    readErrors,
    bytesTotal,
    perFileMs: filesKept > 0 ? Math.round((wallMs / filesKept) * 1000) / 1000 : null,
    dutyCyclePct30s: Math.round((wallMs / 30000) * 100 * 10000) / 10000 // 30s 周期占空比 %
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2))
  mkdirSync(dirname(args.out), { recursive: true })

  const rounds = []
  for (let r = 0; r < args.rounds; r++) {
    const res = await snapshotOnce(args.root)
    res.round = r
    rounds.push(res)
    console.log(
      `[MIRROR] round=${r} wallMs=${res.wallMs} kept=${res.filesKept} dirs=${res.dirsVisited} ` +
        `ignoredDirs=${res.dirsIgnored} ignoredFiles=${res.filesIgnored} statErr=${res.statErrors} ` +
        `perFileMs=${res.perFileMs} duty30s=${res.dutyCyclePct30s}%`
    )
  }

  const walls = rounds.map((r) => r.wallMs).sort((a, b) => a - b)
  const p50 = walls[Math.floor((walls.length - 1) / 2)]
  const max = walls[walls.length - 1]
  const kept = rounds[rounds.length - 1].filesKept
  const summary = {
    type: 'summary',
    ts: new Date().toISOString(),
    root: args.root,
    rounds: args.rounds,
    // G-1a 标定对照（test_reports/f7_baseline_20260911/data/stat100.jsonl）：
    // 100 路径顺序 stat 4.19-8.22ms → per-path 0.042-0.082ms；按下界/上界外推全树。
    calibrationG1a: { perPathMsMin: 0.042, perPathMsMax: 0.082, stat100Ms: '4.19-8.22' },
    extrapolatedFullTreeMsMin: Math.round(kept * 0.042 * 100) / 100,
    extrapolatedFullTreeMsMax: Math.round(kept * 0.082 * 100) / 100,
    wallMsP50: p50,
    wallMsMax: max,
    dutyCyclePct30sP50: Math.round((p50 / 30000) * 100 * 10000) / 10000,
    dutyCyclePct30sMax: Math.round((max / 30000) * 100 * 10000) / 10000,
    mirrorIntervalMs: 30000, // clocks.FINGERPRINT_MIRROR_SNAPSHOT_INTERVAL_MS（G-5 标定）
    note: '后台 30min soak 探针并发运行中（合成树轻量 churn）——statErrors 可能含其 churn 竞态，如实计数不剔除'
  }
  const doc = { probe: 'mirrorCostProbe', summary, rounds }
  writeFileSync(args.out, JSON.stringify(doc, null, 2), 'utf8')
  console.log('MIRROR_DONE ' + JSON.stringify(summary))
  process.exit(0)
}

main().catch((e) => {
  console.error('MIRROR_FATAL ' + String(e && e.stack ? e.stack : e))
  process.exit(1)
})
