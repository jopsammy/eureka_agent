import type { Plugin } from 'unified'

/**
 * 把「工作区根相对文件路径」的纯文本转成 inlineCode 节点，
 * 交由下游 CodeBlock 渲染为可点击的 ClickableFilePath。
 *
 * 设计边界（与 CodeBlock 的 RELATIVE_PATH_RE 语义对齐、零新依赖、手写遍历）：
 * - 命中判据：≥1 个 `/` 分隔符 + 白名单文件扩展名；可选 `./` / `../` 前缀。
 * - 段字符：`[\w\u4e00-\u9fff.-]`（不含空格/中文标点，避免吞掉上下文）。
 * - 排除 URL：负向后行断言要求路径起点前不是 `/ . - word`；且整串不含 `://`。
 * - 不处理反斜杠绝对路径（`D:\x\y.md`）——本插件面向 `/` 分隔的相对路径。
 */

export type FilePathSegment = { type: 'text'; value: string } | { type: 'path'; value: string }

/** 路径段字符：ASCII 词字符 + CJK + 点 + 横线。 */
const SEG = '[\\w\\u4e00-\\u9fff.-]'

/** 扩展名白名单（长优先，降低回溯并杜绝 `json` 吞掉 `jsonc` 等前缀歧义）。 */
const EXT =
  'markdown|jsonc|jpeg|scss|yaml|json|html|java|swift|webp|toml|yml|tsx|jsx|cpp|hpp|pdf|png|jpg|gif|svg|csv|xml|ini|cfg|bat|ps1|log|md|py|txt|rs|go|ts|js|cc|kt|htm|css|sh|c|h'

/** 路径起点前不得是 `/`、`.`、`-`、词字符或 CJK（排除 URL 的 `//a/b.md` 等）。 */
const LOOKBEHIND = '(?<![\\/\\w.\\u4e00-\\u9fff-])'
/** 可选 `./` / `../` 前缀。 */
const PREFIX = '(?:\\.{1,2}\\/)?'
/** ≥1 个 `/` 分隔符的相对路径主体。 */
const BODY = `${SEG}+(?:\\/${SEG}+)+`
const EXT_GROUP = `\\.(?:${EXT})`
/** 扩展名后若紧跟词字符 / CJK 则不命中（`.`、标点、空格允许，保留为文本）。 */
const TAIL = '(?![\\w\\u4e00-\\u9fff])'

const PATH_SOURCE = `${LOOKBEHIND}${PREFIX}${BODY}${EXT_GROUP}${TAIL}`

/** 整串锚定版本——用于「围栏代码块恰好只有一行路径」的安全判定。 */
const FULL_PATH_RE = new RegExp(`^${PREFIX}${BODY}${EXT_GROUP}$`, 'iu')

/**
 * 把一段文本切成 text / path 分段序列。
 * 无命中时返回单 text 段；命中路径的相邻文本不会被丢弃（引号/标点/空格外壳保留）。
 */
export function splitFilePathsInText(text: string): FilePathSegment[] {
  if (typeof text !== 'string' || text.length === 0) {
    return [{ type: 'text', value: typeof text === 'string' ? text : '' }]
  }
  const re = new RegExp(PATH_SOURCE, 'giu')
  const out: FilePathSegment[] = []
  let lastIndex = 0
  let match: RegExpExecArray | null
  while ((match = re.exec(text)) !== null) {
    const value = match[0]
    if (value.length === 0) {
      re.lastIndex += 1
      continue
    }
    const start = match.index
    if (start > lastIndex) out.push({ type: 'text', value: text.slice(lastIndex, start) })
    out.push({ type: 'path', value })
    lastIndex = start + value.length
  }
  if (lastIndex < text.length) out.push({ type: 'text', value: text.slice(lastIndex) })
  if (out.length === 0) return [{ type: 'text', value: text }]
  return out
}

/** 最小 mdast 结构（避免引入 mdast 深类型）。 */
interface MdastNode {
  type: string
  value?: string
  children?: MdastNode[]
}

/** 这些节点的子节点不包裹文本转换（链接/图片/行内代码/代码/HTML/定义）。 */
const SKIP_CHILD_TYPES = new Set(['link', 'image', 'inlineCode', 'code', 'html', 'definition'])

/** 围栏代码块：仅当 trim 后为单行且整串命中路径判据时，转成 paragraph > inlineCode。 */
function transformCodeNode(node: MdastNode): MdastNode | null {
  const value = node.value
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  if (trimmed.length === 0 || trimmed.includes('\n')) return null
  if (!FULL_PATH_RE.test(trimmed)) return null
  return { type: 'paragraph', children: [{ type: 'inlineCode', value: trimmed }] }
}

function walk(node: MdastNode): void {
  if (!Array.isArray(node.children)) return
  const nextChildren: MdastNode[] = []
  for (const child of node.children) {
    if (child.type === 'text') {
      const parts = splitFilePathsInText(child.value ?? '')
      const hasPath = parts.some((part) => part.type === 'path')
      if (!hasPath) {
        nextChildren.push(child)
        continue
      }
      for (const part of parts) {
        if (part.type === 'text') {
          if (part.value.length > 0) nextChildren.push({ type: 'text', value: part.value })
        } else {
          nextChildren.push({ type: 'inlineCode', value: part.value })
        }
      }
    } else if (child.type === 'code') {
      nextChildren.push(transformCodeNode(child) ?? child)
    } else if (SKIP_CHILD_TYPES.has(child.type)) {
      nextChildren.push(child)
    } else {
      walk(child)
      nextChildren.push(child)
    }
  }
  node.children = nextChildren
}

/**
 * remark 插件：遍历 mdast，把文本节点里的相对路径替换为 inlineCode 序列；
 * 顺带处理「围栏代码块恰好只有一行路径」的安全情形。幂等（已是 inlineCode 不再处理）。
 */
const remarkClickableFilePaths: Plugin<[], any, any> = () => (tree) => {
  walk(tree as MdastNode)
}

export default remarkClickableFilePaths
