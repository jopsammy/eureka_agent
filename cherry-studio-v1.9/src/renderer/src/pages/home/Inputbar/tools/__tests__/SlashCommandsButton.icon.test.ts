/**
 * 2026-12-01 · 斜杠命令按钮图标去重（问题 3b）静态断言（jsdom project，不渲染 React）。
 *
 * 覆盖：斜杠命令按钮与顶栏「拉起 TUI」按钮图标撞脸（均原用 lucide `Terminal`）。
 * 修复：斜杠按钮改用 `SquareSlash`（贴合斜杠命令语义，与 Terminal 不冲突）。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

const SLASH = 'src/renderer/src/pages/home/Inputbar/tools/components/SlashCommandsButton.tsx'
const TUI = 'src/renderer/src/pages/agents/components/LaunchTuiButton.tsx'

describe('问题 3b · 斜杠命令按钮图标非 Terminal', () => {
  it('斜杠按钮使用 SquareSlash，且不再引用 Terminal', () => {
    const src = read(SLASH)
    expect(src).toContain('SquareSlash')
    expect(src).not.toContain('Terminal')
  })

  it('顶栏 TUI 按钮仍持 Terminal（斜杠按钮与之区分，图标不再撞脸）', () => {
    const src = read(TUI)
    expect(src).toContain('Terminal')
  })
})
