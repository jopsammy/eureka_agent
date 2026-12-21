// 依赖 DAG 双向静态断言（f9 P2；拓扑 v4 §三注记与模块10 AGENTS.md §3.2 的机械化落点）。
// 钉死五条硬边界：
//   ① 正向·shared/ 零 Electron、零 Node 特有 API（三上下文通用）
//   ② 正向·模块10 不 import 任何 modules/模块N 与 cherry 源码、与模块8/9 零依赖边
//   ③ 反向·跨仓扫描（modules/*/src（除模块10）+ cherry-studio-v1.9/src）：
//      allowlist 外出现 '@eureka/blackbox' 引用即违规；allowlist 显式列路径
//   ④ 先红 fixture：临时目录树中 allowlist 外插一行 import 必变红，
//      allowlist 内两处不红；消融后 SHA256 原样还原
//   ⑤ 检测能力自证：正向规则负 fixture 必须命中（断言非虚设）
import { describe, it, expect } from 'vitest'
import * as crypto from 'node:crypto'
import * as fs from 'node:fs'
import * as os from 'node:os'
import * as path from 'node:path'

const SRC_ROOT = path.resolve(__dirname, '..', '..')
const MODULE_ROOT = path.resolve(SRC_ROOT, '..')
const REPO_ROOT = path.resolve(MODULE_ROOT, '..', '..')

// ---------- 正向规则（沿用模块9 depDag 先例扫自身 SRC_ROOT） ----------
const FORBIDDEN_IN_SHARED: Array<{ name: string; re: RegExp }> = [
  { name: 'electron', re: /\belectron\b/ },
  { name: 'node-builtin-import', re: /(?:import|from|require\()\s*['"]node:/ },
  { name: 'bare-builtin-import', re: /(?:import|from|require\()\s*['"](?:fs|path|os|child_process|worker_threads|process)['"]/ },
  { name: 'process-usage', re: /\bprocess\s*\./ },
  { name: 'Buffer-usage', re: /\bBuffer\b/ },
  { name: '__dirname', re: /__dirname/ },
  { name: 'require-call', re: /\brequire\s*\(/ }
]

const FORBIDDEN_CROSS_MODULE: Array<{ name: string; re: RegExp }> = [
  { name: 'import-cherry', re: /cherry-studio/ },
  { name: 'import-other-module', re: /from\s+['"][^'"]*modules[\\/]模块/ },
  { name: 'import-eureka-sibling', re: /['"]@eureka\/(?:ide-panel|watcher-host)/ },
  { name: 'escape-module-root', re: /from\s+['"](?:\.\.[\\/]){3,}/ }
]

export interface Violation { file: string; line: number; rule: string; text: string }

export function scanContent(file: string, content: string, rules: Array<{ name: string; re: RegExp }>): Violation[] {
  const out: Violation[] = []
  const lines = content.split(/\r?\n/)
  lines.forEach((text, i) => {
    const trimmed = text.trim()
    if (trimmed.startsWith('//') || trimmed.startsWith('*')) return // 注释行放行
    for (const rule of rules) {
      if (rule.re.test(text)) out.push({ file, line: i + 1, rule: rule.name, text: trimmed })
    }
  })
  return out
}

function listTsFiles(dir: string): string[] {
  if (!fs.existsSync(dir)) return []
  const out: string[] = []
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      if (entry.name === '__tests__' || entry.name === 'node_modules') continue
      out.push(...listTsFiles(full))
    } else if (/\.tsx?$/.test(entry.name)) {
      out.push(full)
    }
  }
  return out
}

function scanDir(dir: string, rules: Array<{ name: string; re: RegExp }>): Violation[] {
  return listTsFiles(dir).flatMap((f) => scanContent(f, fs.readFileSync(f, 'utf8'), rules))
}

// ---------- 反向规则（新建跨仓扫描；拓扑 v4 §三注记） ----------

/** 反向 allowlist——显式列路径（不得只写"仅两处"）。
 * T4 定稿回填（2026-09-18）：preload type-only 消费列入（融合稿 §3.3 预留条款落地）。 */
export const REVERSE_ALLOWLIST: readonly string[] = [
  'cherry-studio-v1.9/src/main/services/blackbox/',
  'cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts',
  'cherry-studio-v1.9/src/preload/index.ts'
]

// O1-1 收紧（2026-09-18，T8 人类裁决）：除包名引用外，相对路径直引模块10 目录同样违规
// （目录名字面量匹配覆盖 `../../模块10_黑盒真相感知/...` 与 `.../modules/模块10_黑盒真相感知/...` 两形态）。
const BLACKBOX_REF: Array<{ name: string; re: RegExp }> = [
  { name: 'references-@eureka/blackbox', re: /['"]@eureka\/blackbox/ },
  { name: 'references-module10-path', re: /['"][^'"]*模块10_黑盒真相感知[\\/]/ }
]

function toRel(repoRoot: string, abs: string): string {
  return path.relative(repoRoot, abs).split(path.sep).join('/')
}

function isAllowlisted(rel: string): boolean {
  return REVERSE_ALLOWLIST.some((entry) =>
    entry.endsWith('/') ? rel.startsWith(entry) : rel === entry
  )
}

/** 反向扫描器：扫 repoRoot 下 modules/*​/src（除模块10自身）与 cherry-studio-v1.9/src，
 * 任何 allowlist 外的 '@eureka/blackbox' 引用即违规。fixture 树与真实树共用同一函数。 */
export function scanReverseImports(repoRoot: string): Violation[] {
  const roots: string[] = []
  const modulesDir = path.join(repoRoot, 'modules')
  if (fs.existsSync(modulesDir)) {
    for (const entry of fs.readdirSync(modulesDir, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue
      if (entry.name === '模块10_黑盒真相感知') continue // 自身不在反向扫描范围
      roots.push(path.join(modulesDir, entry.name, 'src'))
    }
  }
  roots.push(path.join(repoRoot, 'cherry-studio-v1.9', 'src'))

  return roots
    .flatMap((root) => scanDir(root, BLACKBOX_REF))
    .filter((v) => !isAllowlisted(toRel(repoRoot, v.file)))
}

function sha256(content: string): string {
  return crypto.createHash('sha256').update(content, 'utf8').digest('hex')
}

// ---------- 断言 ----------
describe('依赖 DAG 双向静态断言（拓扑 v4 §三注记）', () => {
  it('① 正向·shared/ 零 Electron、零 Node 特有 API', () => {
    const violations = scanDir(path.join(SRC_ROOT, 'shared'), FORBIDDEN_IN_SHARED)
    expect(violations).toEqual([])
  })

  it('② 正向·全模块零跨模块导入边（cherry/其他模块/模块8/9 包名/逃逸模块根）', () => {
    const violations = scanDir(SRC_ROOT, FORBIDDEN_CROSS_MODULE)
    expect(violations).toEqual([])
  })

  it('③ 反向·真实树跨仓扫描：allowlist 外零 @eureka/blackbox 引用', () => {
    const violations = scanReverseImports(REPO_ROOT)
    expect(violations).toEqual([])
  })

  it('④ 先红 fixture：allowlist 外插一行 import 必变红；消融后 SHA256 原样还原', () => {
    const fixtureRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'bb-depdag-red-'))
    try {
      // 构造仿真仓树：两处 allowlist 内引用 + 两处 allowlist 外引用位
      const allowA = path.join(fixtureRoot, 'cherry-studio-v1.9', 'src', 'main', 'services', 'blackbox', 'probe.ts')
      const allowB = path.join(fixtureRoot, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'pages', 'agents', 'blackboxHost.ts')
      const evilA = path.join(fixtureRoot, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'pages', 'agents', 'evilConsumer.ts')
      const evilB = path.join(fixtureRoot, 'modules', '模块8_IDE协同面', 'src', 'evilConsumer.ts')
      const clean = '// fixture: clean file, no blackbox reference\nexport {}\n'
      const tainted = `import { compress } from '@eureka/blackbox'\nexport { compress }\n`
      // O1-1：相对路径直引形态（evilB 自 模块8/src 上两级进模块10 dist）
      const taintedRel = `import { compress } from '../../模块10_黑盒真相感知/dist/index.js'\nexport { compress }\n`

      // 先落全净树并记录 SHA256 基线（含 allowlist 内两文件的合法引用形态）
      for (const f of [allowA, allowB, evilA, evilB]) {
        fs.mkdirSync(path.dirname(f), { recursive: true })
        fs.writeFileSync(f, clean, 'utf8')
      }
      const baseline = new Map([[allowA, sha256(clean)], [allowB, sha256(clean)], [evilA, sha256(clean)], [evilB, sha256(clean)]])
      // 净树（无引用）必须为绿
      expect(scanReverseImports(fixtureRoot)).toEqual([])

      // 注入：allowlist 内两处合法引用 + allowlist 外两处各插一行 import
      fs.writeFileSync(allowA, `import { PROBES } from '@eureka/blackbox'\nexport { PROBES }\n`, 'utf8')
      fs.writeFileSync(allowB, `import type { FiveState } from '@eureka/blackbox'\nexport type { FiveState }\n`, 'utf8')
      fs.writeFileSync(evilA, tainted, 'utf8')
      fs.writeFileSync(evilB, taintedRel, 'utf8') // O1-1：相对路径形态同样必红

      // 先红：恰好两处违规，且均为 allowlist 外文件
      const red = scanReverseImports(fixtureRoot)
      expect(red.length).toBe(2)
      const redRels = red.map((v) => toRel(fixtureRoot, v.file)).sort()
      expect(redRels).toEqual([
        'cherry-studio-v1.9/src/renderer/src/pages/agents/evilConsumer.ts',
        'modules/模块8_IDE协同面/src/evilConsumer.ts'
      ].sort())
      // O1-1：两条规则各自命中其一（包名 × 相对路径，检测面非虚设）
      expect(red.map((v) => v.rule).sort()).toEqual(['references-@eureka/blackbox', 'references-module10-path'].sort())

      // 消融：还原四文件原始内容
      for (const f of [allowA, allowB, evilA, evilB]) fs.writeFileSync(f, clean, 'utf8')
      // 后绿：违规归零
      expect(scanReverseImports(fixtureRoot)).toEqual([])
      // SHA256 自证还原（逐文件与基线一致）
      for (const [f, hash] of baseline) {
        expect(sha256(fs.readFileSync(f, 'utf8'))).toBe(hash)
      }
    } finally {
      fs.rmSync(fixtureRoot, { recursive: true, force: true })
    }
  })

  it('⑤ 检测能力自证：正向规则负 fixture 必须命中（断言非虚设）', () => {
    const evil = [
      `import { app } from 'electron';`,
      `import * as fs from 'node:fs';`,
      `const p = process.pid;`,
      `import x from '../../../escape';`,
      `import { x } from 'cherry-studio-v1.9/src/x';`,
      `import { y } from '@eureka/ide-panel';`
    ].join('\n')
    expect(scanContent('evil.ts', evil, FORBIDDEN_IN_SHARED).length).toBeGreaterThanOrEqual(3)
    expect(scanContent('evil.ts', evil, FORBIDDEN_CROSS_MODULE).length).toBeGreaterThanOrEqual(3)
  })
})
