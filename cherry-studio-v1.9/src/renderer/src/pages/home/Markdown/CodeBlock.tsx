import { CodeBlockView, HtmlArtifactsCard } from '@renderer/components/CodeBlockView'
import { isWin } from '@renderer/config/constant'
import { useSettings } from '@renderer/hooks/useSettings'
import { ClickableFilePath } from '@renderer/pages/home/Messages/Tools/MessageAgentTools/ClickableFilePath'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import store from '@renderer/store'
import { messageBlocksSelectors } from '@renderer/store/messageBlock'
import { MessageBlockStatus } from '@renderer/types/newMessage'
import { getCodeBlockId, isOpenFenceBlock } from '@renderer/utils/markdown'
import type { Node } from 'mdast'
import React, { memo, useCallback, useMemo } from 'react'

interface Props {
  children: string
  className?: string
  node?: Omit<Node, 'type'>
  blockId: string // Message block id
  [key: string]: any
}

/** 绝对路径段字符（模块级单点）：Unicode 字母/数字 + 下划线/点/横线（R11 CJK 修复）。 */
const PATH_SEG = String.raw`[\w.\p{L}\p{N}-]+`
/** inline 绝对路径整串校验（≥2 段；模块级单点）。 */
const UNIX_ABS_PATH_RE = new RegExp(`^/${PATH_SEG}(?:/${PATH_SEG})+$`, 'u')
const WIN_ABS_PATH_RE = new RegExp(String.raw`^[a-zA-Z]:[\\/]${PATH_SEG}(?:[\\/]${PATH_SEG})+$`, 'u')
/** 工作区根相对路径整串校验：可选 `./`/`../` 前缀 + ≥1 目录分隔符 + 带扩展名文件名。 */
const RELATIVE_PATH_RE = new RegExp(String.raw`^(?:\.{0,2}[\\/])?${PATH_SEG}(?:[\\/]${PATH_SEG})+\.[A-Za-z0-9]+$`, 'u')
const WIN_DRIVE_PREFIX_RE = /^[A-Za-z]:/

const CodeBlock: React.FC<Props> = ({ children, className, node, blockId }) => {
  const languageMatch = /language-([\w-+]+)/.exec(className || '')
  const isMultiline = children?.includes('\n')
  const detectedLanguage = languageMatch?.[1] ?? (isMultiline ? 'text' : null)
  const language = useMemo(() => {
    return detectedLanguage !== 'xml'
      ? detectedLanguage
      : /^\s*(?:<\?xml[\s\S]*?\?>\s*)?<svg[\s>]/i.test(children)
        ? 'svg'
        : detectedLanguage
  }, [children, detectedLanguage])
  const { codeFancyBlock } = useSettings()

  // 代码块 id
  const id = useMemo(() => getCodeBlockId(node?.position?.start), [node?.position?.start])

  // 消息块
  const msgBlock = messageBlocksSelectors.selectById(store.getState(), blockId)
  const isStreaming = useMemo(() => msgBlock?.status === MessageBlockStatus.STREAMING, [msgBlock?.status])

  const handleSave = useCallback(
    (newContent: string) => {
      if (id !== undefined) {
        void EventEmitter.emit(EVENT_NAMES.EDIT_CODE_BLOCK, {
          msgBlockId: blockId,
          codeBlockId: id,
          newContent
        })
      }
    },
    [blockId, id]
  )

  if (language !== null) {
    // Fancy code block
    if (codeFancyBlock) {
      if (language === 'html') {
        const isOpenFence = isOpenFenceBlock(children?.length, languageMatch?.[1]?.length, node?.position)
        return <HtmlArtifactsCard html={children} onSave={handleSave} isStreaming={isStreaming && isOpenFence} />
      }
    }

    return (
      <CodeBlockView language={language} onSave={handleSave}>
        {children}
      </CodeBlockView>
    )
  }

  // Detect inline code that looks like an absolute file path (e.g. /Users/foo/bar.tsx)
  // On Windows, Unix-style paths are not valid local paths, so skip detection there.
  // D-B6-A：Windows 本地路径形态（d:/foo/bar.tsx、D:\foo\bar.tsx）此前无检测分支
  // → Windows 正文 inline 路径零渲染（对话流→IDE 跳转次入口断裂）；与 Unix 分支
  // 的「平台本地形态才检测」语义对齐，仅在本平台为 Windows 时检测盘符形态。
  // F21 R11 #5（2026-10-10）：CJK 盘符路径盲区修复——原 [\w.-] 段字符不含
  // CJK/Unicode 字母 → `D:\中文\file.md` 零渲染。段字符扩 Unicode 属性类
  // （\p{L}\p{N}，u flag）；含空格路径仍不检（边界不变，/path with spaces 先例）。
  const isUnixAbsPath = !isWin && typeof children === 'string' && UNIX_ABS_PATH_RE.test(children)
  const isWinAbsPath = isWin && typeof children === 'string' && WIN_ABS_PATH_RE.test(children)
  // 工作区根相对路径（如 `模块8_IDE协同面/src/idePanelStore.ts`、`.trae/documents/x.md`）：
  // 与平台无关，交由模块8 requestJump 解析相对→绝对。排除 URL / 盘符绝对 / Unix 绝对。
  const isRelativeWorkspacePath =
    typeof children === 'string' &&
    !children.includes('://') &&
    !children.startsWith('/') &&
    !WIN_DRIVE_PREFIX_RE.test(children) &&
    RELATIVE_PATH_RE.test(children)
  if (isUnixAbsPath || isWinAbsPath || isRelativeWorkspacePath) {
    return (
      <code className={className} style={{ textWrap: 'wrap', fontSize: '95%', padding: '2px 4px' }}>
        <ClickableFilePath path={children} />
      </code>
    )
  }

  return (
    <code className={className} style={{ textWrap: 'wrap', fontSize: '95%', padding: '2px 4px' }}>
      {children}
    </code>
  )
}

export default memo(CodeBlock)
