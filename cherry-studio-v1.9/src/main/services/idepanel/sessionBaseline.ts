/**
 * E18 会话基线 diff（S4.5 T14 · Batch 2，设计书 v2 E18 + 勘误 R-04）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §2.4/§3.3。
 *
 * 机制（E18）：会话启动时落基线清单（{path, mtimeMs, size, hash?} 全量快照），
 * 终态后「本次会话改动」= 当前磁盘 vs 基线清单比对 → modified/added/deleted。
 * 不假设工作区有 git（哈希清单自造，工作区无关）。
 *
 * 落点（R-04 勘误裁定）：<userData>/ide_panel/baselines/<session_id>.json——
 * Cherry 用户数据区（先例 utils getDataPath），不污染 agent 工作区、不入 E17
 * 锁定域（设计书原文 workspace/ 字样自相矛盾，登记勘误）。
 *
 * 实施权衡（E18 翻车点「清单膨胀」登记项的兑现）：>2MB 文件 hash 缺省
 * （stat-only——与 O-2 / E2.4-② 同款权衡），比对时 stat 双键判定；幂等：同
 * sessionId 二次捕获不覆盖（会话首轮落基线，后续轮不重落——重启后同一会话
 * 基线仍在，E12 重启重建语义）。
 *
 * 竞态闭合（E18 验收①）：runBeforeFirstPrompt 由 EurekaAgentService.invoke 在
 * send_prompt 前 await（先落清单再发首指令——顺序由调用方结构保证，hooks 依序
 * 执行）；单 handler 失败降级 warn 不阻断对话（治理「降级不阻断」先例）。
 *
 * F21 R17 lane S（2026-10-11，变更档 20261011_模块8_R17发送入口基线异步化.md）：
 * **基线捕获异步化**——D3 实证（test_reports/f21/r17/d3/REPORT.md）首发送 6.2s 中
 * 5094ms（92.7%）= 本模块全量捕获被 sendKernelPrompt 前同步 await。本批将 wiring
 * handler 改为 fire-and-forget + 单飞 + 有限状态（pending/ready/failed）+ 轮快照
 * 就绪门 + 失败负缓存（见 ensureBaselineCaptured / getBaselineCaptureState）；
 * 基线未就绪时 diff 功能走既有降级（NOT_FOUND / 轮快照缺级联，渲染层零改动）。
 * 原文保真（被本批更新的旧语义）：「先落清单再发首指令——首改动不漏计」→ 新语义 =
 * 「捕获在 sendKernelPrompt 前**即时启动**、发送不等待」（残余窄窗见变更档 §2.3）。
 *
 * F21 R10 W4（2026-10-08，变更档 20261008_模块8_会话改动diff修复与FollowSelect.md）：
 * - 枚举 DFS→BFS + 实例噪声跳过集（真实改动不再被深层实例数据吞掉）；
 * - 捕获时对 ≤256KB 文本写**内容快照**（预算 32MB）——供渲染层内容级 diff；
 * - `baselineId` = 快照根绝对路径（回指键；存量基线仍为会话 id → 渲染层回退提示）；
 * - diff 侧 stat-first 指纹（未变文件零读盘，消除 10s 级主进程阻塞）。
 *
 * F21 R14D（2026-10-11，变更档 20261011_模块8_R14D_diff按轮快照.md）：**轮起点快照（B2）**——
 * 每轮 invoke（runBeforeFirstPrompt 由 EurekaAgentService.runInvocation 每轮 await）在基线
 * 捕获之后调用 `captureRoundSnapshot`：对「当前指纹 ≠ 基线」的脏文件集把**当前内容**（= 本轮
 * 起点内容）镜像写入 `<sessionId>.round.snap`（与基线快照根同级）；单轮保留（先 rotate）。
 * 渲染层由 `baselineId` 后缀替换推导轮根 + 同构镜像公式（零契约），“该轮净变化” = 轮起点
 * 内容 ↔ 轮终点（当前）内容。
 */
import type { Dirent } from 'node:fs'
import { mkdir, readdir, readFile, rm, stat, writeFile } from 'node:fs/promises'
import { basename, dirname, join, relative } from 'node:path'

import type { IdePanelSessionDiffResult } from '@ide-panel/governance'
import { loggerService } from '@logger'
import { app } from 'electron'

import { md5OfContent, statSnapshot } from './fileFingerprint'
import { readTextFileDecoded } from './textEncoding'
import { TREE_IGNORED_DIRS } from './treeList'

const logger = loggerService.withContext('IdePanelBaseline')

/**
 * D3 预案最小插桩（R17 lane S）：EUREKA_PERF_TRACE=1 时按函数打**单行** debug 聚合
 * 计时（四点位细分 + 内循环累计），供收口批复测细分「剩余时长构成」；默认关
 * （生产 info 档零输出、零扰动——插桩不得改变生产行为）。
 */
function isPerfTraceEnabled(): boolean {
  return process.env.EUREKA_PERF_TRACE === '1'
}

/** >2MB 文件 hash 缺省（stat-only——清单膨胀权衡，与 O-2 同款）。 */
export const BASELINE_HASH_MAX_BYTES = 2 * 1024 * 1024

/**
 * 基线枚举深度上限（与树枚举 depth 上限一致）。
 */
const BASELINE_MAX_DEPTH = 8

/**
 * 基线文件数上限（E18 翻车点「清单膨胀」的登记兑现）：eureka 会话 root =
 * 工程根（含多仓源码，TREE_IGNORED_DIRS 滤后仍可达数万文件），全量 hash 会
 * 阻塞首轮 invoke——达上限即停并标记 truncated（清单退化为前缀覆盖，added
 * 检测不全；sessionDiff 仍可用，log warn 显式不静默）。
 */
export const BASELINE_MAX_FILES = 12000

/**
 * F21 R10 W4（2026-10-08，模块8-20261008-01）：基线专跳过集——实例运行时数据 / 调试
 * 日志 / 会话索引（持续自变、非工作区内容；dev 实证其吞掉 2000 上限导致真实改动漏检）。
 * 与 TREE_IGNORED_DIRS（树/枚举共用）分置：不改动树可见性语义。
 */
export const BASELINE_SKIP_DIRS = new Set([
  '.eureka-self-iteration',
  '.dbg',
  '.eureka',
  // 2026-11-27 GUI-116：构建产物目录不是会话工作区（Rust `target` 单目录 >13k 文件，
  // 在旧 2000 名额下会把 modules/ 真实源码全部挤出窗口）。
  'target',
  'playwright-report',
  'runtime'
])
/** 相对 root 的路径前缀跳过（实例数据根——runtime/instances/** 与旧 test_reports/instances/**）。 */
export const BASELINE_SKIP_REL_PREFIXES = ['runtime/instances', 'test_reports/instances']

/**
 * 2026-11-27 GUI-116：**低优先目录**——证据/台账/参考仓等大而少变的目录排到源码工作区
 * 之后扫描。旧实现为纯 FIFO BFS + 2000 上限：`test_reports`（≈486k 文件）+ `sandbox`
 * 在深度 2 就把名额吃光，生产基线实测 `modules/` 覆盖数为 0（dev-24 manifest：
 * truncated=true / test_reports=1264 / modules=0）⇒ 深层源码改动永远不可见。
 * 分档后 P0（modules/public/.opencode/.eureka/.anchors/specs/tests）先完整覆盖，
 * 再按剩余名额覆盖低优先目录。
 */
export const BASELINE_LOW_PRIORITY_TOPS = new Set([
  'test_reports',
  'runtime',
  'sandbox',
  'vscode',
  'opencode',
  'evidence',
  'phaseC',
  'mdlt',
  '.nodejs',
  'probe-targets',
  'skill_tune_env',
  'execution',
  '工程预思考',
  '理论基础',
  'eureka规划前置思考与资料',
  '每周前沿临时测试框架分享-硬件',
  '关于aisdk的useChat与长程实践的理解'
])

/**
 * W4 内容快照上限：单文件 ≤256KB 且非二进制（无 NUL）方写内容副本——供渲染层
 * 内容级 diff（基线只存指纹物理上无法出 diff）；全会话预算 32MB，超限不写
 * （渲染层回退「基线内容未捕获」提示，不伪造）。
 */
export const BASELINE_SNAPSHOT_MAX_BYTES = 256 * 1024
export const BASELINE_SNAPSHOT_BUDGET_BYTES = 128 * 1024 * 1024

/**
 * M4-S（2026-10-09，变更档 20261009_模块8_缺快照预判与清单降噪.md）：diffable 预判的
 * stat 调用预算（防病态清单）——仅 modified/deleted 消耗；按 changed 排序后（路径升序）
 * 顺序核验，预算耗尽后的条目按 false（未核验不当 true）。added 恒 true、不消耗预算。
 */
export const DIFFABLE_STAT_BUDGET = 2000

/**
 * 会话基线滚动回收（2026-11-23，变更档 20261123_模块8_基线滚动回收.md，模块8-20261123-01）：
 * 每 userData 独立配额——默认 1GiB（个位数 G 级有界），env `EUREKA_IDE_BASELINE_MAX_BYTES` 覆盖。
 * 只回收**内容目录**（`<sid>.snap` / `<sid>.round.snap`）；`<sid>.json` 清单保留 ⇒
 * `sessionDiff` 语义/返回形状不变（被回收会话仍按指纹出 changed，内容快照缺失仅使
 * `diffable=false` 走既有降级）。
 */
export const BASELINE_QUOTA_DEFAULT_BYTES = 1024 * 1024 * 1024

/** 配额解析：env 正整数覆盖默认；缺省/非法（含 0、负数、NaN）回落默认。 */
export function baselineQuotaBytes(): number {
  const raw = process.env.EUREKA_IDE_BASELINE_MAX_BYTES
  if (!raw) return BASELINE_QUOTA_DEFAULT_BYTES
  const value = Number(raw)
  return Number.isFinite(value) && value > 0 ? Math.floor(value) : BASELINE_QUOTA_DEFAULT_BYTES
}

export interface BaselineEntry {
  /** 绝对路径（'/' 分隔——与 TreeNode.path 同形）。 */
  path: string
  mtimeMs: number
  size: number
  /** 内容 MD5；>2MB 文件缺省（stat-only 档）。 */
  hash?: string
}

export interface BaselineManifest {
  baselineId: string
  sessionId: string
  root: string
  capturedAt: string
  files: BaselineEntry[]
  /** 达 BASELINE_MAX_FILES 截断（清单退化为前缀覆盖——log warn 显式不静默）。 */
  truncated?: boolean
}

/** 基线清单不存在（handler 层转 IDE_PANEL_NOT_FOUND）。 */
export class BaselineNotFoundError extends Error {
  constructor(public readonly sessionId: string) {
    super(`基线清单不存在: ${sessionId}`)
    this.name = 'BaselineNotFoundError'
  }
}

// ---- baselines 目录解析（生产 userData；测试可注入 tmp） --------------------------

let baselinesDirOverride: string | null = null

function defaultBaselinesDir(): string {
  return join(app.getPath('userData'), 'ide_panel', 'baselines')
}

export function getBaselinesDir(): string {
  return baselinesDirOverride ?? defaultBaselinesDir()
}

/** 测试注入用；生产恒走 userData 默认。 */
export function setBaselinesDir(dir: string): void {
  baselinesDirOverride = dir
  baselineContentBytesCache.clear()
}

export function resetBaselinesDir(): void {
  baselinesDirOverride = null
  baselineContentBytesCache.clear()
}

// ---- 基线捕获与比对 ----------------------------------------------------------------

function toPosix(p: string): string {
  return p.replaceAll('\\', '/')
}

/** W4：目录跳过判定（TREE_IGNORED_DIRS ∪ 基线专跳过集 + 相对前缀 + 构建产物命名）。 */
function shouldSkipDir(root: string, dirPath: string): boolean {
  const name = basename(dirPath)
  if (TREE_IGNORED_DIRS.has(name) || BASELINE_SKIP_DIRS.has(name)) return true
  // 多开实例的 electron-vite 产物（out-offset-N）不属于工作区内容。
  if (/^out-offset-\d+$/.test(name)) return true
  const rel = toPosix(relative(root, dirPath))
  for (const prefix of BASELINE_SKIP_REL_PREFIXES) {
    if (rel === prefix || rel.startsWith(`${prefix}/`)) return true
  }
  return false
}

/**
 * 2026-11-27 GUI-116：目录优先级（数字越小越先）。
 * - P0：源码 / 契约 / 治理锚点（modules、public、.opencode、.eureka、.anchors、specs…）；
 * - P1：表现层源码仓；
 * - P2：`.trae`（变更档/规格）与小型杂项；
 * - P3：`BASELINE_LOW_PRIORITY_TOPS`（证据/台账/参考仓）。
 */
function dirPriority(root: string, dirPath: string): number {
  const rel = toPosix(relative(root, dirPath))
  const top = rel.split('/')[0]
  if (BASELINE_LOW_PRIORITY_TOPS.has(top)) return 3
  if (top === '.trae') {
    // `.trae/specs` 是任务级约束锚点，按源码面优先；documents 等随后。
    return rel.startsWith('.trae/specs') ? 0 : 2
  }
  // W4 归档迁移（2026-12-22）：原 `.trae` 已整体迁入 `archive/epoch-1-trae/`；
  // specs 同属任务级约束锚点按 P0，其余归档文档按 P2。
  if (rel === 'archive/epoch-1-trae' || rel.startsWith('archive/epoch-1-trae/')) {
    return rel.startsWith('archive/epoch-1-trae/specs') ? 0 : 2
  }
  if (top === 'cherry-studio-v1.9' || top === 'cherry-studio') return 1
  return 0
}

/** 低优先目录判定（供 IDE 面板 sessionDiff 缓存失效降噪复用）。 */
export function isLowPriorityBaselineTop(name: string): boolean {
  return BASELINE_LOW_PRIORITY_TOPS.has(name)
}

/**
 * 2026-11-27 GUI-116：**分档优先级枚举**（取代纯 FIFO BFS 的唯一门槛）。
 *
 * 语义：先完整扫描 P0（源码/契约/锚点）→ P1（表现层）→ P2（.trae 等）→ P3（低优先），
 * 同档内保持 BFS（浅层先出，防单个深层重目录吃光名额）。这样在 12000 名额内
 * `modules/…/src/*.ts(x)`、`public/…`、`.trae/specs/**` 等真实工作区文件一定被覆盖，
 * 不再被 `test_reports`（486k 文件）在深度 2 挤出窗口。
 *
 * 仍保留深度上限 `BASELINE_MAX_DEPTH` 与 symlink 跳过（同旧实现）；跳过集见
 * shouldSkipDir。捕获与 diff 共用本函数 ⇒ 两侧窗口一致。
 */
async function* walkFiles(root: string, maxFiles = BASELINE_MAX_FILES): AsyncGenerator<string> {
  const queues: Array<Array<{ dir: string; depth: number }>> = [[], [], [], []]
  let emitted = 0

  // 根层：先输出根文件（浅层真实改动优先），再按优先级把顶级目录入队。
  let rootEntries: Dirent[]
  try {
    rootEntries = await readdir(root, { withFileTypes: true })
  } catch (error) {
    const code = (error as NodeJS.ErrnoException)?.code
    if (code === 'ENOENT' || code === 'ENOTDIR') return
    throw error
  }
  for (const entry of rootEntries) {
    if (emitted >= maxFiles) return
    const childPath = join(root, entry.name)
    if (entry.isDirectory()) {
      if (shouldSkipDir(root, childPath)) continue
      queues[dirPriority(root, childPath)].push({ dir: childPath, depth: BASELINE_MAX_DEPTH - 1 })
    } else if (entry.isFile()) {
      emitted += 1
      yield childPath
    }
  }

  while (emitted < maxFiles) {
    const priority = queues.findIndex((queue) => queue.length > 0)
    if (priority < 0) return
    const head = queues[priority].shift()!
    if (head.depth < 1) continue
    let entries: Dirent[]
    try {
      entries = await readdir(head.dir, { withFileTypes: true })
    } catch (error) {
      const code = (error as NodeJS.ErrnoException)?.code
      if (code === 'ENOENT' || code === 'ENOTDIR') continue // 竞态：枚举后即删——跳过
      throw error
    }
    for (const entry of entries) {
      if (emitted >= maxFiles) return
      const childPath = join(head.dir, entry.name)
      if (entry.isDirectory()) {
        if (shouldSkipDir(root, childPath)) continue
        // 逐目录重算优先级：允许 `.trae/specs` 从 P2 提升到 P0（不能只继承顶级档）。
        queues[dirPriority(root, childPath)].push({ dir: childPath, depth: head.depth - 1 })
      } else if (entry.isFile()) {
        emitted += 1
        yield childPath
      }
    }
  }
}

interface FingerprintResult {
  entry: BaselineEntry
  /** 读取到的文本内容（≤2MB 文件方有——快照素材/复用）。 */
  content?: string
}

async function fingerprintForBaseline(path: string): Promise<FingerprintResult> {
  const snap = await statSnapshot(path)
  const entry: BaselineEntry = { path: toPosix(path), mtimeMs: snap.mtimeMs, size: snap.size }
  let content: string | undefined
  if (snap.size <= BASELINE_HASH_MAX_BYTES) {
    // 2026-12-05：按探测编码解码（GBK 等不再变 U+FFFD；hash 基于归一化文本）
    content = (await readTextFileDecoded(path)).text
    entry.hash = md5OfContent(content)
  }
  return { entry, content }
}

/**
 * W4：快照镜像路径（与渲染层同构公式——`toPosix` + 去 ':'；渲染层 `baselineId`
 * 即快照根，据此经既有 readFile 通道读取；改动须双侧同步，变更档登记）。
 */
function mirrorEntryPath(absPath: string): string {
  return toPosix(absPath).replaceAll(':', '')
}

/**
 * M4-S：快照条目路径（diffable 预判的 stat 目标——与渲染层 IdePanel.tsx 的
 * `baselineSnapshotEntryPath` 同构公式：`baselineId + '/' + 去 ':' 的文件路径`；
 * **改动须双侧同步**〔W4 纪律，注释双侧登记〕）。
 * 存量基线（baselineId = 会话 id，无路径分隔符形态）→ null（快照根不可定位）。
 */
export function baselineSnapshotEntryPath(baselineId: string, filePath: string): string | null {
  if (!baselineId) return null
  const isPathRef = baselineId.includes('/') || baselineId.includes('\\')
  if (!isPathRef) return null
  return join(baselineId, mirrorEntryPath(filePath))
}

/** W4：基线快照根（baselineId 回指实体——'/' 分隔绝对路径）。 */
export function baselineSnapshotRoot(baselinesDir: string, sessionId: string): string {
  return toPosix(join(baselinesDir, `${sessionId}.snap`))
}

/**
 * F21 R14D：轮快照根（与基线快照根同级：`<sessionId>.round.snap`）。渲染层由 `baselineId`
 * 后缀替换推导（`…/<sessionId>.snap` → `…/<sessionId>.round.snap`——与渲染层
 * `roundSnapshotEntryPath` 同构，**改动须双侧同步**〔W4 纪律〕）。
 */
export function roundSnapshotRoot(baselinesDir: string, sessionId: string): string {
  return toPosix(join(baselinesDir, `${sessionId}.round.snap`))
}

/**
 * 捕获会话基线（幂等：清单已存在即返回既有，不覆盖——会话首轮语义）。
 * 原子写：先写完整 JSON 再落目标位（mkdir -p 容器）。
 *
 * W4 增量：枚举 BFS + 实例噪声跳过集 + 内容快照（≤256KB 文本，预算 32MB，供
 * 渲染层内容级 diff）+ baselineId = 快照根回指（新基线形态；存量基线仍为会话 id）。
 */
export async function captureBaseline(
  baselinesDir: string,
  root: string,
  sessionId: string
): Promise<{ baselineId: string; fileCount: number }> {
  // R17 lane S 插桩（默认关=EUREKA_PERF_TRACE≠1 时零扰动）：内循环累计 + 四点位。
  const perf = isPerfTraceEnabled() ? { t0: Date.now(), fingerprintMs: 0, snapWriteMs: 0 } : null
  const manifestPath = join(baselinesDir, `${sessionId}.json`)
  const existing = await readFile(manifestPath, 'utf-8').then(
    (raw) => JSON.parse(raw) as BaselineManifest,
    () => null
  )
  if (existing) {
    return { baselineId: existing.baselineId, fileCount: existing.files.length }
  }

  const snapshotRoot = baselineSnapshotRoot(baselinesDir, sessionId)
  let snapshotBytes = 0
  const files: BaselineEntry[] = []
  let truncated = false
  for await (const path of walkFiles(root)) {
    let result: FingerprintResult
    const tFp = perf ? Date.now() : 0
    try {
      result = await fingerprintForBaseline(path)
    } catch (error) {
      const code = (error as NodeJS.ErrnoException)?.code
      if (code === 'ENOENT') continue // 竞态：枚举后即删——跳过
      throw error
    }
    if (perf) perf.fingerprintMs += Date.now() - tFp
    files.push(result.entry)
    // W4 内容快照：文本 + 尺寸/预算闸门；写失败降级（不阻断捕获，不静默——warn）
    const content = result.content
    if (
      content !== undefined &&
      result.entry.size <= BASELINE_SNAPSHOT_MAX_BYTES &&
      !content.includes('\u0000') &&
      snapshotBytes + result.entry.size <= BASELINE_SNAPSHOT_BUDGET_BYTES
    ) {
      const tW = perf ? Date.now() : 0
      try {
        const dest = join(snapshotRoot, mirrorEntryPath(path))
        await mkdir(dirname(dest), { recursive: true })
        await writeFile(dest, content, 'utf-8')
        snapshotBytes += result.entry.size
      } catch (error) {
        logger.warn('baseline snapshot write failed (degraded, non-blocking)', {
          path,
          error: error instanceof Error ? error.message : String(error)
        })
      }
      if (perf) perf.snapWriteMs += Date.now() - tW
    }
    if (files.length >= BASELINE_MAX_FILES) {
      truncated = true
      logger.warn('session baseline truncated: file count limit reached', {
        root,
        sessionId,
        limit: BASELINE_MAX_FILES
      })
      break
    }
  }
  const tLoopEnd = perf ? Date.now() : 0
  files.sort((a, b) => a.path.localeCompare(b.path))
  const tSortEnd = perf ? Date.now() : 0

  const manifest: BaselineManifest = {
    baselineId: snapshotRoot,
    sessionId,
    root: toPosix(root),
    capturedAt: new Date().toISOString(),
    files,
    ...(truncated ? { truncated: true } : {})
  }
  await mkdir(dirname(manifestPath), { recursive: true })
  await writeFile(manifestPath, JSON.stringify(manifest, null, 2), 'utf-8')
  logger.info('session baseline captured', {
    sessionId,
    root,
    fileCount: files.length,
    snapshotBytes
  })
  if (perf) {
    logger.debug('session baseline perf trace', {
      sessionId,
      fileCount: files.length,
      snapshotBytes,
      totalMs: Date.now() - perf.t0,
      loopMs: tLoopEnd - perf.t0,
      fingerprintMs: perf.fingerprintMs,
      snapWriteMs: perf.snapWriteMs,
      sortMs: tSortEnd - tLoopEnd,
      manifestWriteMs: Date.now() - tSortEnd
    })
  }
  return { baselineId: manifest.baselineId, fileCount: files.length }
}

/**
 * F21 R14D：捕获轮起点快照（B2——「该轮净变化」的前态素材；人类第九轮案1 裁决）。
 *
 * 每轮（runBeforeFirstPrompt——EurekaAgentService.runInvocation 每轮 invoke 均 await）
 * 在 `captureBaseline` 之后调用：对「当前指纹 ≠ 基线指纹」的**脏文件集**，把**当前内容**
 * （= 本轮起点内容——此刻 agent 尚未开始本轮动作）镜像写入轮快照根；单轮保留（先 rotate，
 * 覆盖上一轮——「刚才那轮改了什么」只看最新轮起点）。
 *
 * 语义论证（为什么脏集（vs 基线）就够）：轮 N 起点内容 = 该文件在轮 N 起点的磁盘内容。
 * 文件在轮 N 起点已脏 ⇒ 轮快照给出准确前态；未脏（≡ 基线）⇒ **基线快照内容恰等于轮 N
 * 起点内容**（构造性）⇒ 渲染层「轮快照 → 缺则基线快照」级联对 modified/deleted 两种情况
 * 都拿到正确的轮起点前态；added（基线无记录）由轮快照有无区分「先建后改」（有）/「本会话
 * 首现」（无——渲染层停 diff，不伪造）。
 *
 * 与 sessionDiff 同窗口/跳过集（walkFiles）；脏判定 = stat 双键（mtimeMs/size——与 diff 侧
 * stat-first 短路同一语义域；不做 hash 终判：touch 同内容假脏仅多写一份同内容，diff 仍空，
 * 无害；内容变更必随 mtime/size 变化被捕获）。预算对齐基线快照（≤256KB/文件、≤32MB/会话、
 * 非二进制〔NUL 排除〕）；行内读/写失败降级跳过（warn 不阻断——承治理「降级不阻断」先例）。
 */
export async function captureRoundSnapshot(
  baselinesDir: string,
  sessionId: string
): Promise<{ dirtyCount: number; capturedCount: number; capturedBytes: number }> {
  const perf = isPerfTraceEnabled() ? { t0: Date.now() } : null
  const manifest = await readBaseline(baselinesDir, sessionId)
  const roundRoot = roundSnapshotRoot(baselinesDir, sessionId)
  // rotate：清上一轮（单轮保留语义——只服务「刚才那轮改了什么」），防陈旧累积
  await rm(roundRoot, { recursive: true, force: true })
  const baselineByPath = new Map<string, BaselineEntry>()
  for (const entry of manifest.files) baselineByPath.set(entry.path, entry)
  let dirtyCount = 0
  let capturedCount = 0
  let capturedBytes = 0
  for await (const path of walkFiles(manifest.root)) {
    const base = baselineByPath.get(toPosix(path))
    let snap: Awaited<ReturnType<typeof statSnapshot>>
    try {
      snap = await statSnapshot(path)
    } catch (error) {
      const code = (error as NodeJS.ErrnoException)?.code
      if (code === 'ENOENT') continue // 竞态：枚举后即删——跳过（捕获/diff 同款）
      throw error
    }
    const statDirty = !base || base.mtimeMs !== snap.mtimeMs || base.size !== snap.size
    if (!statDirty) continue
    dirtyCount += 1
    if (snap.size > BASELINE_SNAPSHOT_MAX_BYTES) continue
    if (capturedBytes + snap.size > BASELINE_SNAPSHOT_BUDGET_BYTES) continue
    try {
      // 2026-12-05：按探测编码解码（轮起点内容为归一化文本；快照仍写 UTF-8 副本）
      const content = (await readTextFileDecoded(path)).text
      if (content.includes('\u0000')) continue // 二进制——不写（同基线口径）
      const dest = join(roundRoot, mirrorEntryPath(path))
      await mkdir(dirname(dest), { recursive: true })
      await writeFile(dest, content, 'utf-8')
      capturedBytes += snap.size
      capturedCount += 1
    } catch (error) {
      const code = (error as NodeJS.ErrnoException)?.code
      if (code === 'ENOENT') continue
      logger.warn('round snapshot write failed (degraded, non-blocking)', {
        path,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }
  logger.info('session round snapshot captured', { sessionId, dirtyCount, capturedCount, capturedBytes })
  if (perf) {
    logger.debug('session round snapshot perf trace', {
      sessionId,
      totalMs: Date.now() - perf.t0,
      dirtyCount,
      capturedCount,
      capturedBytes
    })
  }
  return { dirtyCount, capturedCount, capturedBytes }
}

/** 读基线清单（不存在 → BaselineNotFoundError）。 */
export async function readBaseline(baselinesDir: string, sessionId: string): Promise<BaselineManifest> {
  const manifestPath = join(baselinesDir, `${sessionId}.json`)
  try {
    const raw = await readFile(manifestPath, 'utf-8')
    return JSON.parse(raw) as BaselineManifest
  } catch (error) {
    const code = (error as NodeJS.ErrnoException)?.code
    if (code === 'ENOENT') throw new BaselineNotFoundError(sessionId)
    throw error
  }
}

/**
 * W4：diff 侧指纹（stat-first 短路）——stat 与基线 mtime+size 全等 → 直接复用基线
 * hash（零读盘）；stat 有变才读+hash 复核（保持「touch 同内容不计 modified」与
 * 「等大小内容变更可检出」语义）。added（基线无条目）stat-only 免 hash。
 */
async function fingerprintForDiff(path: string, baseline?: BaselineEntry): Promise<BaselineEntry> {
  const snap = await statSnapshot(path)
  const entry: BaselineEntry = { path: toPosix(path), mtimeMs: snap.mtimeMs, size: snap.size }
  if (baseline && baseline.mtimeMs === snap.mtimeMs && baseline.size === snap.size) {
    if (baseline.hash) entry.hash = baseline.hash
    return entry
  }
  if (snap.size <= BASELINE_HASH_MAX_BYTES) {
    // 2026-12-05：按探测编码解码（与捕获侧同口径——hash 基于归一化文本）
    const content = (await readTextFileDecoded(path)).text
    entry.hash = md5OfContent(content)
  }
  return entry
}

/**
 * F21 R13A（2026-10-11，变更档 20261011_模块8_R13A_diff缺改删.md）：指纹同判——命中扫描
 * 与磁盘复核两路共用。hash 档比对 MD5；stat-only 档（>2MB/无 hash）双键退化为等值比较。
 */
function sameFingerprint(baseline: BaselineEntry, now: BaselineEntry): boolean {
  if (baseline.hash && now.hash) return baseline.hash === now.hash
  return baseline.mtimeMs === now.mtimeMs && baseline.size === now.size
}

/**
 * F21 R13A：扫描窗口缺席条目的磁盘复核（deleted 判定前的强制关卡）。
 * 返回 null = 磁盘确不存在（真删；含 ENOENT/ENOTDIR 与非文件形态——路径被目录顶替时
 * 扫描面本就不把目录当文件 yield，与删除不可区分）；非 null = 存在（调用方据
 * sameFingerprint 复判 modified/unchanged）。
 *
 * 动因（dev 实证）：**窗口缺席 ≠ 删除**——基线可能截断（BASELINE_MAX_FILES=2000，
 * manifest.truncated=true），会话内新增文件使 BFS 窗口整体位移 ⇒ 捕获时的边界文件
 * 跌出当前扫描窗口（实测 +1 位移恰落 #2001 出窗）⇒ 改前直判 deleted = 假 deleted。
 * 截断语义由此显式：diff 侧不再把「未扫到」等同于「已删除」。
 */
async function fingerprintMissingEntry(entry: BaselineEntry): Promise<BaselineEntry | null> {
  let st: Awaited<ReturnType<typeof stat>>
  try {
    st = await stat(entry.path)
  } catch (error) {
    const code = (error as NodeJS.ErrnoException)?.code
    if (code === 'ENOENT' || code === 'ENOTDIR') return null
    throw error // 与扫描循环同款：非 ENOENT 异常不吞
  }
  if (!st.isFile()) return null
  return fingerprintForDiff(entry.path, entry)
}

/**
 * M4-S：diffable 扩展条目（契约 MINOR——ipc.schema SessionDiffChangedEntry 增可选
 * `diffable`，**待 Geass 落盘**）。cherry 侧经 @ide-panel/governance 的类型投影
 * （dist/*.d.ts）暂未含该字段（本批禁重建 dist，M4-C 收口统一）⇒ 以结构扩展承载：
 * 返回数组含 `diffable`，类型面与既有投影 assignable 兼容；dist 重建后自然收敛。
 */
type DiffableChangedEntry = IdePanelSessionDiffResult['changed'][number] & { diffable?: boolean }

/**
 * M4-S：逐条预判 diffable（能否渲染内容级 diff——渲染层据此置灰/降噪排序/跳过自动打开）。
 * 规则（变更档 §2.1）：
 * - added 恒 true（diff 素材 = '' ↔ 当前，不依赖快照根）；
 * - modified/deleted = 基线内容快照文件存在（stat；公式与渲染层 W4 同构）；
 * - 存量基线（baselineId 无路径分隔符）→ false（快照根不可定位）；
 * - stat 异常（非 ENOENT 亦然）→ false；DIFFABLE_STAT_BUDGET 耗尽 → false（不伪造）。
 * 顺序 = 排序后（路径升序）逐条——预算消耗确定可复算。
 */
async function markDiffable(
  baselineId: string,
  changed: IdePanelSessionDiffResult['changed']
): Promise<DiffableChangedEntry[]> {
  const out: DiffableChangedEntry[] = []
  let statBudgetUsed = 0
  for (const entry of changed) {
    if (entry.kind === 'added') {
      out.push({ ...entry, diffable: true })
      continue
    }
    const snapshotPath = baselineSnapshotEntryPath(baselineId, entry.path)
    if (snapshotPath === null || statBudgetUsed >= DIFFABLE_STAT_BUDGET) {
      out.push({ ...entry, diffable: false })
      continue
    }
    statBudgetUsed += 1
    let exists = false
    try {
      exists = (await stat(snapshotPath)).isFile()
    } catch {
      exists = false // stat 异常一律按不可对比（不伪造）
    }
    out.push({ ...entry, diffable: exists })
  }
  return out
}

/**
 * 会话改动比对（E18 验收②：与磁盘真值一致）：
 * - 基线有 + 现无 → deleted；基线无 + 现有 → added；
 * - 双方有：hash 档比对 MD5；stat-only 档（>2MB/无 hash）比对 mtime+size 双键
 *   （touch 形态经 hash 终判不计入——与 E2 闸门同语义）。
 * W4：BFS 枚举（同捕获侧一致口径）+ stat-first 指纹（未变文件零读盘——改前
 * 全量读+hash 达 10.6s/次、阻塞主进程 IPC）。
 * R13A（2026-10-11，变更档 20261011_模块8_R13A_diff缺改删.md）：扫描窗口缺席 ≠ 删除——
 * deleted 判定前强制磁盘复核（fingerprintMissingEntry）；截断基线（truncated）窗口位移
 * 场景不再假 deleted（救回发生即 warn 登记，不改 IPC 形状）。
 */
export async function sessionDiff(
  baselinesDir: string,
  sessionId: string
): Promise<IdePanelSessionDiffResult> {
  const readKey = baselineReadKey(baselinesDir, sessionId)
  // 读取中标记：并发回收（capture 侧 fire-and-forget）不得淘汰本会话
  activeBaselineReads.add(readKey)
  try {
    // 配额预检（轻量门：缓存命中且未超阈值 → O(1) 早退）；失败降级不阻断 diff
    try {
      await maybeEnforceBaselineQuota(baselinesDir, sessionId)
    } catch (error) {
      logger.warn('baseline quota precheck failed (degraded, non-blocking)', {
        baselinesDir,
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    return await computeSessionDiff(baselinesDir, sessionId)
  } finally {
    activeBaselineReads.delete(readKey)
  }
}

async function computeSessionDiff(
  baselinesDir: string,
  sessionId: string
): Promise<IdePanelSessionDiffResult> {
  const manifest = await readBaseline(baselinesDir, sessionId)
  const root = manifest.root
  const baselineByPath = new Map<string, BaselineEntry>()
  for (const entry of manifest.files) baselineByPath.set(entry.path, entry)
  const current = new Map<string, BaselineEntry>()
  for await (const path of walkFiles(root)) {
    try {
      current.set(toPosix(path), await fingerprintForDiff(path, baselineByPath.get(toPosix(path))))
    } catch (error) {
      const code = (error as NodeJS.ErrnoException)?.code
      if (code === 'ENOENT') continue
      throw error
    }
    if (current.size >= BASELINE_MAX_FILES) {
      // 与捕获同上限（截断基线的 added 检测本就不全，对账枚举同样封顶防慢查询）
      break
    }
  }

  const changed: IdePanelSessionDiffResult['changed'] = []
  // R13A：扫描窗口缺席但磁盘复核确认存在的条数（截断基线窗口位移诊断）
  let windowMissRescued = 0
  for (const entry of manifest.files) {
    const now = current.get(entry.path)
    if (!now) {
      // R13A：扫描缺席 ≠ 删除（基线截断 + 新增文件位移 ⇒ 边界文件跌出窗口）。
      // deleted 判定必须过磁盘复核：存在 → 指纹复判（未变不入清单 / 已变 modified）；
      // 确不存在（ENOENT/ENOTDIR/非文件）→ deleted。
      const diskNow = await fingerprintMissingEntry(entry)
      if (!diskNow) {
        changed.push({ path: entry.path, kind: 'deleted' })
        continue
      }
      windowMissRescued += 1
      if (!sameFingerprint(entry, diskNow)) changed.push({ path: entry.path, kind: 'modified' })
      continue
    }
    current.delete(entry.path)
    if (!sameFingerprint(entry, now)) changed.push({ path: entry.path, kind: 'modified' })
  }
  for (const rest of current.keys()) {
    changed.push({ path: rest, kind: 'added' })
  }
  changed.sort((a, b) => a.path.localeCompare(b.path))
  if (windowMissRescued > 0) {
    // 显式不静默：窗口位移救回发生即登记（truncated 标志随附——截断语义可追）
    logger.warn('sessionDiff: entries missed by scan window confirmed on disk (window shift / truncated baseline)', {
      sessionId,
      rescued: windowMissRescued,
      truncated: manifest.truncated === true
    })
  }
  // M4-S：diffable 预判（契约 MINOR——【待 Geass 落盘】；主进程先行供真值，渲染层零猜测）
  const changedWithDiffable = await markDiffable(manifest.baselineId, changed)
  return { changed: changedWithDiffable, baselineId: manifest.baselineId }
}

// ---- 会话基线滚动回收（有界配额；2026-11-23，模块8-20261123-01） --------------------
//
// 机制：每次捕获新基线后 + 每次 sessionDiff 读取前做一次配额检查；按 `<sid>.snap`
// 目录 mtime 最旧优先删除内容目录，直到内容字节 ≤ 配额。**永不淘汰当前会话**与
// 正在被读取的会话；删除前重核 mtime（并发写入中跳过）。任何异常 warn 不阻断；
// 每条淘汰写一行结构化日志（sessionId / freedBytes / remainingBytes）。

export interface BaselineEvictionRecord {
  sessionId: string
  freedBytes: number
  remainingBytes: number
}

export interface BaselineQuotaResult {
  enforced: boolean
  beforeBytes: number
  afterBytes: number
  quotaBytes: number
  evicted: BaselineEvictionRecord[]
  skipped: string[]
  error?: string
}

interface BaselineUsageEntry {
  sessionId: string
  contentBytes: number
  snapMtimeMs: number
}

interface BaselineUsage {
  totalContentBytes: number
  entries: BaselineUsageEntry[]
}

/** 轻量门缓存：dir → 上次收敛后的内容字节（未超阈值 → sessionDiff 前 O(1) 早退）。 */
const baselineContentBytesCache = new Map<string, number>()
/** 同 dir 串行化（capture 侧与 diff 侧并发检查不重复淘汰/竞态）。 */
const baselineQuotaChains = new Map<string, Promise<unknown>>()
/** 正在被 sessionDiff 读取的会话（dir\0sessionId）——淘汰时跳过。 */
const activeBaselineReads = new Set<string>()

function baselineReadKey(baselinesDir: string, sessionId: string): string {
  return `${baselinesDir}\u0000${sessionId}`
}

/** 递归求目录字节（symlink 跳过；ENOENT/ENOTDIR 视作 0）。 */
async function treeBytes(dir: string): Promise<number> {
  let total = 0
  const stack: string[] = [dir]
  while (stack.length > 0) {
    const cur = stack.pop() as string
    let entries: Dirent[]
    try {
      entries = await readdir(cur, { withFileTypes: true })
    } catch (error) {
      const code = (error as NodeJS.ErrnoException)?.code
      if (code === 'ENOENT' || code === 'ENOTDIR') continue
      throw error
    }
    for (const entry of entries) {
      if (entry.isSymbolicLink()) continue
      const child = join(cur, entry.name)
      if (entry.isDirectory()) {
        stack.push(child)
        continue
      }
      if (!entry.isFile()) continue
      try {
        total += (await stat(child)).size
      } catch (error) {
        const code = (error as NodeJS.ErrnoException)?.code
        if (code === 'ENOENT') continue
        throw error
      }
    }
  }
  return total
}

/** 计量各会话内容目录字节（`<sid>.snap` + `<sid>.round.snap`）与 `.snap` mtime。 */
async function measureBaselineUsage(baselinesDir: string): Promise<BaselineUsage> {
  let top: Dirent[]
  try {
    top = await readdir(baselinesDir, { withFileTypes: true })
  } catch (error) {
    const code = (error as NodeJS.ErrnoException)?.code
    if (code === 'ENOENT' || code === 'ENOTDIR') return { totalContentBytes: 0, entries: [] }
    throw error
  }
  const entries: BaselineUsageEntry[] = []
  let totalContentBytes = 0
  for (const entry of top) {
    if (!entry.isDirectory() || entry.isSymbolicLink()) continue
    if (!entry.name.endsWith('.snap') || entry.name.endsWith('.round.snap')) continue
    const sessionId = entry.name.slice(0, -'.snap'.length)
    let snapMtimeMs = 0
    try {
      snapMtimeMs = (await stat(join(baselinesDir, entry.name))).mtimeMs
    } catch {
      snapMtimeMs = 0
    }
    const contentBytes =
      (await treeBytes(join(baselinesDir, entry.name))) +
      (await treeBytes(join(baselinesDir, `${sessionId}.round.snap`)))
    totalContentBytes += contentBytes
    entries.push({ sessionId, contentBytes, snapMtimeMs })
  }
  return { totalContentBytes, entries }
}

/** 内容目录总字节（诊断/测试用；不含清单）。 */
export async function baselineContentBytes(baselinesDir: string): Promise<number> {
  return (await measureBaselineUsage(baselinesDir)).totalContentBytes
}

function runBaselineQuotaExclusive<T>(baselinesDir: string, task: () => Promise<T>): Promise<T> {
  const prev = baselineQuotaChains.get(baselinesDir) ?? Promise.resolve()
  const next = prev.then(task, task)
  baselineQuotaChains.set(
    baselinesDir,
    next.then(
      () => undefined,
      () => undefined
    )
  )
  return next
}

/**
 * 执行配额回收（永不 reject——内部降级）。protectSessionId = 当前会话（capture / diff 传入），
 * 与其同 dir 的 active-read 会话一并保护。
 */
export async function enforceBaselineQuota(
  baselinesDir: string,
  protectSessionId?: string
): Promise<BaselineQuotaResult> {
  const quotaBytes = baselineQuotaBytes()
  return runBaselineQuotaExclusive(baselinesDir, async () => {
    const result: BaselineQuotaResult = {
      enforced: false,
      beforeBytes: 0,
      afterBytes: 0,
      quotaBytes,
      evicted: [],
      skipped: []
    }
    let usage: BaselineUsage
    try {
      usage = await measureBaselineUsage(baselinesDir)
    } catch (error) {
      result.error = error instanceof Error ? error.message : String(error)
      logger.warn('baseline quota measure failed (degraded, non-blocking)', {
        baselinesDir,
        error: result.error
      })
      return result
    }
    let remaining = usage.totalContentBytes
    result.beforeBytes = remaining
    if (remaining <= quotaBytes) {
      baselineContentBytesCache.set(baselinesDir, remaining)
      result.afterBytes = remaining
      return result
    }
    result.enforced = true
    const protectedSessions = new Set<string>()
    if (protectSessionId) protectedSessions.add(protectSessionId)
    const prefix = `${baselinesDir}\u0000`
    for (const key of activeBaselineReads) {
      if (key.startsWith(prefix)) protectedSessions.add(key.slice(prefix.length))
    }
    const candidates = [...usage.entries].sort((a, b) => a.snapMtimeMs - b.snapMtimeMs)
    for (const entry of candidates) {
      if (remaining <= quotaBytes) break
      const sessionId = entry.sessionId
      if (protectedSessions.has(sessionId)) {
        result.skipped.push(sessionId)
        continue
      }
      // 淘汰前再核：目录 mtime 变化（并发捕获写入中）或被删 → 本轮跳过
      try {
        const nowMtimeMs = (await stat(join(baselinesDir, `${sessionId}.snap`))).mtimeMs
        if (nowMtimeMs !== entry.snapMtimeMs) {
          result.skipped.push(sessionId)
          continue
        }
      } catch {
        result.skipped.push(sessionId)
        continue
      }
      const freedBytes = entry.contentBytes
      try {
        await rm(join(baselinesDir, `${sessionId}.snap`), { recursive: true, force: true })
        await rm(join(baselinesDir, `${sessionId}.round.snap`), { recursive: true, force: true })
      } catch (error) {
        result.skipped.push(sessionId)
        logger.warn('baseline quota eviction failed (degraded, non-blocking)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
        continue
      }
      remaining = Math.max(0, remaining - freedBytes)
      result.evicted.push({ sessionId, freedBytes, remainingBytes: remaining })
      logger.info('session baseline evicted (quota)', {
        sessionId,
        freedBytes,
        remainingBytes: remaining,
        quotaBytes
      })
    }
    baselineContentBytesCache.set(baselinesDir, remaining)
    result.afterBytes = remaining
    if (remaining > quotaBytes) {
      // 受保护/活跃会话全部保留导致未达配额——显式不静默
      logger.warn('baseline quota unmet after eviction (protected/active sessions retained)', {
        baselinesDir,
        remainingBytes: remaining,
        quotaBytes,
        skipped: result.skipped.length
      })
    }
    return result
  })
}

/** sessionDiff 前轻量预检：缓存命中且未超阈值 → 直接返回 null（不遍历）。 */
export async function maybeEnforceBaselineQuota(
  baselinesDir: string,
  protectSessionId?: string
): Promise<BaselineQuotaResult | null> {
  const cached = baselineContentBytesCache.get(baselinesDir)
  if (cached !== undefined && cached <= baselineQuotaBytes()) return null
  return enforceBaselineQuota(baselinesDir, protectSessionId)
}

/** 测试隔离用。 */
export function resetBaselineQuotaCacheForTest(): void {
  baselineContentBytesCache.clear()
  baselineQuotaChains.clear()
  activeBaselineReads.clear()
}

// ---- 异步基线捕获调度（F21 R17 lane S：发送入口修复——首发送不再被全量捕获阻塞） ----

/**
 * F21 R17 lane S（2026-10-11，变更档 20261011_模块8_R17发送入口基线异步化.md）：
 * 会话基线捕获的**异步调度器**——wiring handler 以 fire-and-forget 调用，发送链
 * （sendKernelPrompt）不再等待全量捕获（旧版同步 await ~3.6~5.2s = 首发送延迟
 * 92.7%，D3 实证 test_reports/f21/r17/d3/REPORT.md）。
 *
 * 语义（三保证）：
 * - **单飞**：同 (baselinesDir, sessionId) 并发调用共享同一在途 promise（完成后
 *   复用同一 resolved 结果——零 IO 快路径）；
 * - **不 reject**：全部错误内化为 `{ ok:false }` outcome（fire-and-forget 不产生
 *   unhandled rejection；调用方可忽略返回值）；
 * - **失败负缓存**：失败后 `EUREKA_BASELINE_CAPTURE_RETRY_MS`（默认 60s）窗内不
 *   重试（防「每轮 invoke 全量重试失败捕获」风暴——同 R15BC B-1 先例）；过窗由
 *   下一次调用触发重试。
 *
 * 状态机（getBaselineCaptureState）：none → pending → ready | failed（→ 过窗重试）。
 * ready 判定 = 「清单已在盘」（captureBaseline 完成后），轮快照就绪门据此放行。
 */
export type BaselineCaptureOutcome =
  | { ok: true; baselineId: string; fileCount: number }
  | { ok: false; error: string }

export type BaselineCaptureState = 'none' | 'pending' | 'ready' | 'failed'

/** 失败退避窗默认值（ms）；env `EUREKA_BASELINE_CAPTURE_RETRY_MS` 覆盖（测试用）。 */
export const BASELINE_CAPTURE_RETRY_DEFAULT_MS = 60_000

function baselineCaptureRetryBackoffMs(): number {
  const raw = Number(process.env.EUREKA_BASELINE_CAPTURE_RETRY_MS)
  return Number.isFinite(raw) && raw >= 0 ? raw : BASELINE_CAPTURE_RETRY_DEFAULT_MS
}

interface BaselineCaptureRecord {
  state: 'pending' | 'ready' | 'failed'
  promise: Promise<BaselineCaptureOutcome>
  failedAtMs?: number
}

const baselineCaptureRecords = new Map<string, BaselineCaptureRecord>()

function baselineCaptureKey(baselinesDir: string, sessionId: string): string {
  return `${baselinesDir}\u0000${sessionId}`
}

/** 异步确保会话基线捕获（单飞 / 幂等 / 失败负缓存——见区段头注）。 */
export function ensureBaselineCaptured(
  baselinesDir: string,
  root: string,
  sessionId: string
): Promise<BaselineCaptureOutcome> {
  const key = baselineCaptureKey(baselinesDir, sessionId)
  const existing = baselineCaptureRecords.get(key)
  if (existing) {
    if (existing.state !== 'failed') return existing.promise
    if (Date.now() - (existing.failedAtMs ?? 0) < baselineCaptureRetryBackoffMs()) return existing.promise
    // 过窗：fall through 重新启动（覆盖记录；旧 promise 已 settle，无泄漏）
  }
  const record: BaselineCaptureRecord = {
    state: 'pending',
    promise: Promise.resolve({ ok: false, error: 'capture not started' })
  }
  // 先登记后启动：同步窗口内的并发调用共享本记录（单飞）
  baselineCaptureRecords.set(key, record)
  record.promise = (async (): Promise<BaselineCaptureOutcome> => {
    try {
      const { baselineId, fileCount } = await captureBaseline(baselinesDir, root, sessionId)
      record.state = 'ready'
      // 捕获后滚动回收（fire-and-forget；失败降级 warn 不阻断——本会话受保护不淘汰）
      void enforceBaselineQuota(baselinesDir, sessionId).catch((error) => {
        logger.warn('baseline quota enforcement failed (async, degraded, non-blocking)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      })
      return { ok: true, baselineId, fileCount }
    } catch (error) {
      record.state = 'failed'
      record.failedAtMs = Date.now()
      const message = error instanceof Error ? error.message : String(error)
      logger.warn('session baseline capture failed (async, degraded, non-blocking)', { sessionId, error: message })
      return { ok: false, error: message }
    }
  })()
  return record.promise
}

/** 同步状态查询（none/pending/ready/failed）——轮快照就绪门与诊断用。 */
export function getBaselineCaptureState(baselinesDir: string, sessionId: string): BaselineCaptureState {
  return baselineCaptureRecords.get(baselineCaptureKey(baselinesDir, sessionId))?.state ?? 'none'
}

/** 测试隔离用。 */
export function resetBaselineCaptureRecords(): void {
  baselineCaptureRecords.clear()
}

// ---- invoke 前置 hooks（E18 验收①：先落清单再发首指令） ---------------------------

export interface BeforeFirstPromptArgs {
  sessionId: string
  root: string
}

type BeforeFirstPromptHandler = (args: BeforeFirstPromptArgs) => Promise<void>

const beforeFirstPromptHandlers: BeforeFirstPromptHandler[] = []

export function registerBeforeFirstPrompt(handler: BeforeFirstPromptHandler): () => void {
  beforeFirstPromptHandlers.push(handler)
  return () => {
    const idx = beforeFirstPromptHandlers.indexOf(handler)
    if (idx >= 0) beforeFirstPromptHandlers.splice(idx, 1)
  }
}

/** 测试隔离用。 */
export function resetBeforeFirstPromptHandlers(): void {
  beforeFirstPromptHandlers.length = 0
}

/**
 * 依序 await 全部 handler（顺序语义）；单 handler 失败降级 warn 不阻断对话。
 * 调用点 = EurekaAgentService.runInvocation 在 sendKernelPrompt 之前。
 */
export async function runBeforeFirstPrompt(args: BeforeFirstPromptArgs): Promise<void> {
  for (const handler of [...beforeFirstPromptHandlers]) {
    try {
      await handler(args)
    } catch (error) {
      logger.warn('before-first-prompt handler failed (degraded, non-blocking)', {
        sessionId: args.sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }
}

/**
 * 生产接线（EurekaAgentService 底部调用）：基线捕获 + 轮起点快照注册为 invoke 前置 handler。
 * baselinesDir 缺省 = getBaselinesDir()（生产 userData；测试可先 setBaselinesDir）。
 *
 * F21 R14D：handler 每轮 invoke 依序执行「先基线（幂等——首轮落清单）→ 后轮快照（B2）」；
 * 顺序由调用方结构保证（顺序 await——首轮先落基线，轮快照脏集才有参照）。
 *
 * F21 R17 lane S（2026-10-11，变更档 20261011_模块8_R17发送入口基线异步化.md）：handler
 * 重写为**异步形态**——基线 fire-and-forget（发送不等待）+ 轮快照就绪门（基线 ready 才
 * 捕获）。原文保真（被本批更新的旧语义）：「handler 每轮 invoke 依序执行『先基线（幂等
 * ——首轮落清单）→ 后轮快照（B2）』；顺序由调用方结构保证（顺序 await——首轮先落基线，
 * 轮快照脏集才有参照）」——新形态下「先基线后轮快照」保证改为「就绪门」：同一轮内基线
 * 未 ready 不捕获轮快照；ready（首轮后台完成）后每轮恢复（跨轮恢复语义）。
 */
export function idePanelBaselineWiring(baselinesDir?: string): () => void {
  const dir = () => baselinesDir ?? getBaselinesDir()
  return registerBeforeFirstPrompt(async ({ sessionId, root }) => {
    const d = dir()
    // F21 R17 lane S：基线捕获 fire-and-forget（不 await）——发送链不再被全量捕获
    // 阻塞（旧版此处同步 await ~3.6~5.2s = 首发送延迟 92.7%）。单飞/幂等/负缓存见
    // ensureBaselineCaptured；「首改动不漏计」语义 = 捕获即时启动（窄窗见档 §2.3）。
    void ensureBaselineCaptured(d, root, sessionId)
    // 轮快照就绪门：基线未就绪（首轮在途 / 失败退避）→ 本轮跳过（不等待、不阻断
    // 发送）；渲染层走 R14D 既有降级（轮快照缺 → added 停 diff / modified·deleted
    // 回退基线快照）。ready 后每轮恢复捕获。
    const baselineState = getBaselineCaptureState(d, sessionId)
    if (baselineState !== 'ready') {
      logger.debug('round snapshot skipped: baseline capture not ready', {
        sessionId,
        baselineCapture: baselineState
      })
      return
    }
    await captureRoundSnapshot(d, sessionId)
  })
}
