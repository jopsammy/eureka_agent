import { MessageBlockStatus } from '@renderer/types/newMessage'
import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import CodeBlock from '../CodeBlock'

// Hoisted mocks
const mocks = vi.hoisted(() => ({
  EventEmitter: {
    emit: vi.fn()
  },
  getCodeBlockId: vi.fn(),
  isOpenFenceBlock: vi.fn(),
  selectById: vi.fn(),
  useSettings: vi.fn().mockReturnValue({ codeFancyBlock: true }),
  isWin: false,
  CodeBlockView: vi.fn(({ onSave, children }) => (
    <div>
      <code>{children}</code>
      <button type="button" onClick={() => onSave('new code content')}>
        Save
      </button>
    </div>
  )),
  HtmlArtifactsCard: vi.fn(({ onSave, html }) => (
    <div>
      <div>{html}</div>
      <button type="button" onClick={() => onSave('new html content')}>
        Save HTML
      </button>
    </div>
  ))
}))

// Mock modules
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { EDIT_CODE_BLOCK: 'EDIT_CODE_BLOCK' },
  EventEmitter: mocks.EventEmitter
}))

vi.mock('@renderer/utils/markdown', () => ({
  getCodeBlockId: mocks.getCodeBlockId,
  isOpenFenceBlock: mocks.isOpenFenceBlock
}))

vi.mock('@renderer/store', () => ({
  default: {
    getState: vi.fn(() => ({})) // Mock store, state doesn't matter here
  }
}))

vi.mock('@renderer/store/messageBlock', () => ({
  messageBlocksSelectors: {
    selectById: mocks.selectById
  }
}))

vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => mocks.useSettings()
}))

vi.mock('@renderer/components/CodeBlockView', () => ({
  CodeBlockView: mocks.CodeBlockView,
  HtmlArtifactsCard: mocks.HtmlArtifactsCard
}))

vi.mock('@renderer/config/constant', () => ({
  get isWin() {
    return mocks.isWin
  }
}))

// Mock ClickableFilePath
vi.mock('@renderer/pages/home/Messages/Tools/MessageAgentTools/ClickableFilePath', () => ({
  ClickableFilePath: ({ path }: { path: string }) => <span data-testid="clickable-file-path">{path}</span>
}))

describe('CodeBlock', () => {
  const defaultProps = {
    blockId: 'test-msg-block-id',
    node: {
      position: {
        start: { line: 1, column: 1, offset: 0 },
        end: { line: 2, column: 1, offset: 2 },
        value: 'console.log("hello world")'
      }
    },
    children: 'console.log("hello world")',
    className: 'language-javascript'
  }

  beforeEach(() => {
    vi.clearAllMocks()
    mocks.isWin = false
    // Default mock return values
    mocks.getCodeBlockId.mockReturnValue('test-code-block-id')
    mocks.isOpenFenceBlock.mockReturnValue(false)
    mocks.selectById.mockReturnValue({
      id: 'test-msg-block-id',
      status: MessageBlockStatus.SUCCESS
    })
  })

  describe('rendering', () => {
    it('should render a snapshot', () => {
      const { container } = render(<CodeBlock {...defaultProps} />)
      expect(container).toMatchSnapshot()
    })

    it('should render inline code when no language match is found', () => {
      const inlineProps = {
        ...defaultProps,
        className: undefined,
        children: 'inline code'
      }
      render(<CodeBlock {...inlineProps} />)

      const codeElement = screen.getByText('inline code')
      expect(codeElement.tagName).toBe('CODE')
      expect(mocks.CodeBlockView).not.toHaveBeenCalled()
    })

    it('should render ClickableFilePath for absolute file paths', () => {
      const pathProps = {
        ...defaultProps,
        className: undefined,
        children: '/Users/foo/bar.tsx'
      }
      render(<CodeBlock {...pathProps} />)

      expect(screen.getByTestId('clickable-file-path')).toBeInTheDocument()
      expect(screen.getByText('/Users/foo/bar.tsx')).toBeInTheDocument()
    })

    it.each(['/home/user/project/src/index.ts', '/tmp/test.log', '/var/log/app.log', '/etc/nginx/nginx.conf'])(
      'should detect %s as a file path',
      (path) => {
        render(<CodeBlock {...defaultProps} className={undefined} children={path} />)
        expect(screen.getByTestId('clickable-file-path')).toBeInTheDocument()
      }
    )

    it.each(['inline code', '/single-segment', '//comment style', 'not/absolute/path', '/path with spaces/file.ts'])(
      'should NOT detect %s as a file path',
      (text) => {
        render(<CodeBlock {...defaultProps} className={undefined} children={text} />)
        expect(screen.queryByTestId('clickable-file-path')).not.toBeInTheDocument()
      }
    )

    it.each(['/home/user/project/src/index.ts', '/tmp/test.log', '/var/log/app.log', '/etc/nginx/nginx.conf'])(
      'should NOT detect %s as a file path on Windows',
      (path) => {
        mocks.isWin = true
        render(<CodeBlock {...defaultProps} className={undefined} children={path} />)
        expect(screen.queryByTestId('clickable-file-path')).not.toBeInTheDocument()
      }
    )

    // f13 D-B6-A 红锚（2026-09-24）：Windows 本地路径形态（d:/... 盘符开头）此前
    // 无检测分支（CodeBlock.tsx !isWin 前置只豁免 Unix 形态）→ 正文 inline 路径
    // 在 Windows 零渲染（evidence/B6/case40_chat_jump/）。修复=新增 Windows 盘符
    // 路径检测分支。以下前两用例在修复前红；后两用例锁定不误检边界。
    it.each([
      'd:/eureka_agent/sandbox/b6_case39_lineref.txt',
      'D:\\eureka_agent\\sandbox\\b6_case39_lineref.txt',
      'd:/eureka_agent/STARTUP.md'
    ])('D-B6-A: should detect Windows local path %s as clickable on Windows', (path) => {
      mocks.isWin = true
      render(<CodeBlock {...defaultProps} className={undefined} children={path} />)
      expect(screen.getByTestId('clickable-file-path')).toBeInTheDocument()
    })

    it.each(['c:/single.txt', 'd:no-slash/x.txt'])(
      'D-B6-A: should NOT detect %s as a file path on Windows (malformed)',
      (text) => {
        mocks.isWin = true
        render(<CodeBlock {...defaultProps} className={undefined} children={text} />)
        expect(screen.queryByTestId('clickable-file-path')).not.toBeInTheDocument()
      }
    )

    it('D-B6-A: Windows local path should not be detected as clickable on non-Windows (cross-platform form guard)', () => {
      mocks.isWin = false
      render(<CodeBlock {...defaultProps} className={undefined} children="d:/eureka_agent/sandbox/x.txt" />)
      // 非 Windows 上盘符路径非本地合法路径——与 Unix 分支的 !isWin 豁免语义对齐
      expect(screen.queryByTestId('clickable-file-path')).not.toBeInTheDocument()
    })

    // F21 R11 #5 附带（G-B1，2026-10-10）：CJK 盘符路径盲区修复——原 [\w.-] 段字符
    // 不含 CJK/Unicode 字母 → `D:\中文\file.md` 修前零渲染（不可点）。修复 = 段字符
    // 扩 Unicode 属性类（\p{L}\p{N}，u flag）。红锚：下列正/负用例修前分别红/绿
    // 转置锁定（含空格不误检边界不变——/path with spaces 先例）。
    it.each([
      'D:\\中文目录\\文件.md',
      'd:/eureka_agent/模块8_IDE协同面/src/index.ts',
      'E:\\工作目录\\子目录\\report-v2.final.md'
    ])('R11: should detect CJK Windows local path %s as clickable (red anchor: blind spot before fix)', (path) => {
      mocks.isWin = true
      render(<CodeBlock {...defaultProps} className={undefined} children={path} />)
      expect(screen.getByTestId('clickable-file-path')).toBeInTheDocument()
    })

    it('R11: should detect CJK Unix path as clickable on non-Windows', () => {
      mocks.isWin = false
      render(<CodeBlock {...defaultProps} className={undefined} children="/中文/项目/说明.md" />)
      expect(screen.getByTestId('clickable-file-path')).toBeInTheDocument()
    })

    it('R11: should NOT detect CJK path with spaces (boundary unchanged, Windows)', () => {
      mocks.isWin = true
      render(<CodeBlock {...defaultProps} className={undefined} children="D:\\中文 目录\\含空格.md" />)
      expect(screen.queryByTestId('clickable-file-path')).not.toBeInTheDocument()
    })

    it('R11: should NOT detect CJK path with spaces (boundary unchanged, Unix)', () => {
      mocks.isWin = false
      render(<CodeBlock {...defaultProps} className={undefined} children="/中文/含 空格/a.md" />)
      expect(screen.queryByTestId('clickable-file-path')).not.toBeInTheDocument()
    })

    // 工作区根相对路径（反引号包裹、含目录与扩展名）→ 可点击，交由模块8 requestJump 解析相对→绝对。
    it.each([
      '.trae/documents/x.md',
      '模块8_IDE协同面/src/idePanelStore.ts',
      'test_reports/a/REPORT.md',
      './src/index.ts',
      '../docs/readme.md'
    ])('should detect workspace-root relative path %s as clickable', (path) => {
      render(<CodeBlock {...defaultProps} className={undefined} children={path} />)
      expect(screen.getByTestId('clickable-file-path')).toBeInTheDocument()
    })

    it.each(['foo', 'a/b', 'https://a/b.md'])(
      'should NOT detect %s as a workspace-root relative path',
      (text) => {
        render(<CodeBlock {...defaultProps} className={undefined} children={text} />)
        expect(screen.queryByTestId('clickable-file-path')).not.toBeInTheDocument()
      }
    )
  })

  describe('save', () => {
    it('should call EventEmitter with correct payload when saving a standard code block', () => {
      render(<CodeBlock {...defaultProps} />)

      // Simulate clicking the save button inside the mocked CodeBlockView
      const saveButton = screen.getByText('Save')
      fireEvent.click(saveButton)

      // Verify getCodeBlockId was called
      expect(mocks.getCodeBlockId).toHaveBeenCalledWith(defaultProps.node.position.start)

      // Verify EventEmitter.emit was called
      expect(mocks.EventEmitter.emit).toHaveBeenCalledOnce()
      expect(mocks.EventEmitter.emit).toHaveBeenCalledWith('EDIT_CODE_BLOCK', {
        msgBlockId: 'test-msg-block-id',
        codeBlockId: 'test-code-block-id',
        newContent: 'new code content'
      })
    })

    it('should call EventEmitter with correct payload when saving an HTML block', () => {
      const htmlProps = {
        ...defaultProps,
        className: 'language-html',
        children: '<h1>Hello</h1>'
      }
      render(<CodeBlock {...htmlProps} />)

      // Simulate clicking the save button inside the mocked HtmlArtifactsCard
      const saveButton = screen.getByText('Save HTML')
      fireEvent.click(saveButton)

      // Verify getCodeBlockId was called
      expect(mocks.getCodeBlockId).toHaveBeenCalledWith(htmlProps.node.position.start)

      // Verify EventEmitter.emit was called
      expect(mocks.EventEmitter.emit).toHaveBeenCalledOnce()
      expect(mocks.EventEmitter.emit).toHaveBeenCalledWith('EDIT_CODE_BLOCK', {
        msgBlockId: 'test-msg-block-id',
        codeBlockId: 'test-code-block-id',
        newContent: 'new html content'
      })
    })
  })
})
