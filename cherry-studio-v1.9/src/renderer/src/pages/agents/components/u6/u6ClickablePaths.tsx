/**
 * U6 裁决文案路径可点（F21 R11 #5，2026-10-10 人类裁决：明确指向文件的路径
 * 应像主线程一样可点 → IDE 弹出供人类审阅）。
 *
 * 变更文档：.trae/documents/20261010_模块8_R11裁决中心收纳与路径可点.md。
 *
 * 方案 = 轻量分割器 + 复用 ClickableFilePath（不复制点击逻辑）——点击行为
 * 自动继承完整主链：isHostActive（agents 工作台恒真）→ requestJump → 面板
 * 自动展开 + reveal/readFile + Monaco 打开；home 场景降级 OS 打开。
 *
 * 识别口径（本批显式边界，见 r11_u6_report.md §2.3 [V]-5）：
 * - 仅绝对路径：盘符形态（X:\ 或 X:/）与 Unix 形态（/ 开头），均需 ≥2 段；
 * - 反引号/引号包裹优先（剥壳取内文，内含空格的绝对路径可命中）；
 * - 相对路径（public/schema/xxx.json 等）不识别——requestJump 会 reveal
 *   missing，需经 roots 解析，列后续项；
 * - 段字符白名单（Unicode 字母/数字 + _ . -）：CJK 标点/空格天然截断，
 *   防「D:\a\b.md，请审阅」把中文逗号吸入路径（与 CodeBlock.tsx 修复后口径
 *   同源——Unicode 属性类 \p{L}\p{N}）。
 */
import { useMemo } from 'react'

import { ClickableFilePath } from '@renderer/pages/home/Messages/Tools/MessageAgentTools/ClickableFilePath'

/** 路径段字符：Unicode 字母/数字 + 下划线/点/横线（空白与标点截断）。 */
const PATH_SEG = String.raw`[\w.\p{L}\p{N}-]+`
/** 整串校验（fullmatch 语义——裸 token 兜底判定用）：盘符形态，≥2 段。 */
const WIN_ABS_FULL = new RegExp(String.raw`^[A-Za-z]:[\\/]${PATH_SEG}(?:[\\/]${PATH_SEG})+$`, 'u')
/** 整串校验：Unix 形态，≥2 段。 */
const UNIX_ABS_FULL = new RegExp(`^/${PATH_SEG}(?:/${PATH_SEG})+$`, 'u')
/** 包裹形态信任口径：剥壳内文以盘符或 / 开头即命中（引号已界定边界，允许空格）。 */
const WRAPPED_ABS_HEAD = /^[A-Za-z]:[\\/].+|^\/.+/
/** 扫描 token：组1 = 包裹（反引号/双引号/单引号），组2 = 裸绝对路径。
 *  裸分支带负向后行断言（路径起点前不能是段字符）——防相对路径内嵌子串误命中
 *  （如 `public/schema/a.json` 中的 `/schema/a.json`；CodeBlock 是整串锚定校验，
 *  分割器是子串扫描，须显式左边界）。
 *  （反引号非正则特殊字符不需转义；构造用普通字符串拼接——String.raw 会把
 *  反引号转义保留为「\`」导致 Invalid escape。） */
const TOKEN_SCAN = new RegExp(
  '(`[^`]+`|"[^"]+"|\'[^\']+\')|((?<![\\w.\\p{L}\\p{N}-])[A-Za-z]:[\\\\/]' +
    PATH_SEG +
    '(?:[\\\\/]' +
    PATH_SEG +
    ')+|(?<![\\w.\\p{L}\\p{N}-])/' +
    PATH_SEG +
    '(?:/' +
    PATH_SEG +
    ')+)',
  'gu'
)

export type PathTextSegment = { type: 'text'; value: string } | { type: 'path'; value: string }

/** 整串是否为绝对路径形态（≥2 段；fullmatch）。 */
export function isAbsolutePathLike(s: string): boolean {
  return WIN_ABS_FULL.test(s) || UNIX_ABS_FULL.test(s)
}

/**
 * 分割自由文本为「文本段 / 路径段」序列。
 * - 包裹形态（组1）：剥壳 trim 后按包裹信任口径判定（允许内含空格）；
 * - 裸形态（组2）：白名单段字符直接截取（CJK 标点/空格天然断开）；
 * - 包裹内文不是路径 → 整体（含包裹符）留在文本段，不降级为裸扫描
 *   （裸形态正则本就不含引号/反引号字符，无重扫歧义）。
 */
export function splitFilePaths(text: string): PathTextSegment[] {
  const out: PathTextSegment[] = []
  let last = 0
  for (const m of text.matchAll(TOKEN_SCAN)) {
    const idx = m.index ?? 0
    const raw = m[0]
    let path: string | null = null
    if (m[1] !== undefined) {
      const inner = raw.slice(1, -1).trim()
      if (WRAPPED_ABS_HEAD.test(inner)) path = inner
    } else if (m[2] !== undefined) {
      path = raw
    }
    if (path === null) continue
    if (idx > last) out.push({ type: 'text', value: text.slice(last, idx) })
    out.push({ type: 'path', value: path })
    last = idx + raw.length
  }
  if (last < text.length) out.push({ type: 'text', value: text.slice(last) })
  return out
}

/**
 * 路径可点文本渲染（U6QuestionCard contextSummary 专用面）：
 * 文本段原样、路径段渲染 ClickableFilePath（点击链复用主链，见文件头）。
 * 纯文本整体保持单节点（不引入额外包裹——既有 getByText 断言兼容）。
 */
export function ClickablePathText({ text }: { text: string }) {
  const segments = useMemo(() => splitFilePaths(text), [text])
  if (segments.length === 1 && segments[0].type === 'text') return <>{segments[0].value}</>
  return (
    <>
      {segments.map((seg, i) =>
        seg.type === 'path' ? (
          <ClickableFilePath key={i} path={seg.value} />
        ) : (
          <span key={i}>{seg.value}</span>
        )
      )}
    </>
  )
}
