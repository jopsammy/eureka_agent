import type { NormalToolResponse } from '@renderer/types'
import { render, screen } from '@testing-library/react'
import { parse as parsePartialJson } from 'partial-json'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { isValidAgentToolsType, MessageAgentTools } from '../MessageAgentTools'

vi.mock('@renderer/services/AssistantService', () => ({
  getDefaultAssistant: vi.fn(() => ({
    id: 'test-assistant',
    name: 'Test Assistant',
    settings: {}
  })),
  getDefaultTopic: vi.fn(() => ({
    id: 'test-topic',
    assistantId: 'test-assistant',
    createdAt: new Date().toISOString()
  }))
}))

// Mock dependencies
const mockUseAppSelector = vi.fn()
const mockUseTranslation = vi.fn()

vi.mock('@renderer/store', () => ({
  useAppSelector: (selector: any) => mockUseAppSelector(selector),
  useAppDispatch: () => vi.fn()
}))

vi.mock('@renderer/store/toolPermissions', () => ({
  selectPendingPermission: vi.fn()
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => mockUseTranslation(),
  initReactI18next: {
    type: '3rdParty',
    init: vi.fn()
  }
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({
      debug: vi.fn(),
      info: vi.fn(),
      warn: vi.fn(),
      error: vi.fn()
    })
  }
}))

// Mock antd components
vi.mock('antd', async (importOriginal) => {
  const actual = (await importOriginal()) as Record<string, unknown>
  return {
    ...actual,
    Collapse: ({ items, defaultActiveKey, className }: any) => (
      <div data-testid="collapse" className={className} data-active-key={JSON.stringify(defaultActiveKey)}>
        {items?.map((item: any) => (
          <div key={item.key} data-testid={`collapse-item-${item.key}`}>
            <div data-testid={`collapse-header-${item.key}`}>{item.label}</div>
            <div data-testid={`collapse-content-${item.key}`}>{item.children}</div>
          </div>
        ))}
      </div>
    ),
    Spin: ({ size }: any) => <div data-testid="spin" data-size={size} />,
    Skeleton: {
      Input: ({ style }: any) => <span data-testid="skeleton-input" style={style} />
    },
    Tag: ({ children, className }: any) => (
      <span data-testid="tag" className={className}>
        {children}
      </span>
    ),
    Popover: ({ children }: any) => <>{children}</>,
    Card: ({ children, className }: any) => (
      <div data-testid="card" className={className}>
        {children}
      </div>
    ),
    Button: ({ children, onClick, type, size, icon, disabled }: any) => (
      <button
        type="button"
        data-testid="button"
        onClick={onClick}
        data-type={type}
        data-size={size}
        disabled={disabled}>
        {icon}
        {children}
      </button>
    )
  }
})

// Mock lucide-react icons
vi.mock('lucide-react', async (importOriginal) => {
  const actual = (await importOriginal()) as Record<string, unknown>
  return {
    ...actual,
    Loader2: ({ className }: any) => <span data-testid="loader-icon" className={className} />,
    FileText: () => <span data-testid="file-icon" />,
    Terminal: () => <span data-testid="terminal-icon" />,
    ListTodo: () => <span data-testid="list-icon" />,
    Circle: () => <span data-testid="circle-icon" />,
    CheckCircle: () => <span data-testid="check-circle-icon" />,
    Clock: () => <span data-testid="clock-icon" />,
    Check: () => <span data-testid="check-icon" />,
    TriangleAlert: () => <span data-testid="triangle-alert-icon" />,
    X: () => <span data-testid="x-icon" />,
    Wrench: () => <span data-testid="wrench-icon" />,
    ImageIcon: () => <span data-testid="image-icon" />
  }
})

// Mock CodeViewer (used by ReadTool/WriteTool, depends on useSettings and useCodeStyle)
vi.mock('@renderer/components/CodeViewer', () => ({
  default: ({ value }: any) => <pre data-testid="code-viewer">{value}</pre>
}))

// Mock LoadingIcon
vi.mock('@renderer/components/Icons', () => ({
  LoadingIcon: () => <span data-testid="loading-icon" />
}))

// Mock @pierre/diffs（jsdom 无 Web Component/主题 loader 能力——EditToolChildren
// diff 视图在 jsdom 项目不可真渲染；契约断言改钉 parseDiffFromFile 收到的载荷）
const mocksPierre = vi.hoisted(() => ({
  parseDiffFromFile: vi.fn(() => ({ hunks: [] })),
  FileDiff: ({ fileDiff }: any) => <div data-testid="file-diff">{JSON.stringify(fileDiff)}</div>
}))
vi.mock('@pierre/diffs', () => ({
  parseDiffFromFile: mocksPierre.parseDiffFromFile
}))
vi.mock('@pierre/diffs/react', () => ({
  FileDiff: mocksPierre.FileDiff
}))

// Mock ToolPermissionRequestCard
vi.mock('../ToolPermissionRequestCard', () => ({
  default: () => <div data-testid="permission-card">Permission Required</div>
}))

describe('MessageAgentTools', () => {
  // Mock translations for tools
  const mockTranslations: Record<string, string> = {
    'message.tools.labels.bash': 'Bash',
    'message.tools.labels.powerShell': 'PowerShell',
    'message.tools.labels.readFile': 'Read File',
    'message.tools.labels.todoWrite': 'Todo Write',
    'message.tools.labels.edit': 'Edit',
    'message.tools.labels.write': 'Write',
    'message.tools.labels.grep': 'Grep',
    'message.tools.labels.glob': 'Glob',
    'message.tools.labels.webSearch': 'Web Search',
    'message.tools.labels.webFetch': 'Web Fetch',
    'message.tools.labels.skill': 'Skill',
    'message.tools.labels.task': 'Task',
    'message.tools.labels.search': 'Search',
    'message.tools.labels.exitPlanMode': 'ExitPlanMode',
    'message.tools.labels.multiEdit': 'MultiEdit',
    'message.tools.labels.notebookEdit': 'NotebookEdit',
    'message.tools.labels.mcpServerTool': 'MCP Server Tool',
    'message.tools.labels.tool': 'Tool',
    'message.tools.sections.command': 'Command',
    'message.tools.sections.output': 'Output',
    'message.tools.sections.prompt': 'Prompt',
    'message.tools.sections.input': 'Input',
    'message.tools.truncated': 'Output truncated',
    'message.tools.status.done': 'Done',
    'message.tools.units.item_one': '{{count}} item',
    'message.tools.units.item_other': '{{count}} items',
    'message.tools.units.line_one': '{{count}} line',
    'message.tools.units.line_other': '{{count}} lines',
    'message.tools.units.file_one': '{{count}} file',
    'message.tools.units.file_other': '{{count}} files',
    'message.tools.units.result_one': '{{count}} result',
    'message.tools.units.result_other': '{{count}} results'
  }

  beforeEach(() => {
    mockUseAppSelector.mockReturnValue(null) // No pending permission
    mockUseTranslation.mockReturnValue({
      t: (key: string, options?: string | { count?: number }) => {
        // Handle plural keys with count option
        if (typeof options === 'object' && options.count !== undefined) {
          const pluralKey = options.count === 1 ? `${key}_one` : `${key}_other`
          const template = mockTranslations[pluralKey] ?? mockTranslations[key] ?? key
          return template.replace('{{count}}', String(options.count))
        }
        return mockTranslations[key] ?? (typeof options === 'string' ? options : key)
      }
    })
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  // Helper to create tool response
  const createToolResponse = (overrides: Partial<NormalToolResponse> = {}): NormalToolResponse => ({
    id: 'test-tool-1',
    tool: {
      id: 'Read',
      name: 'Read',
      description: 'Read a file',
      type: 'provider'
    },
    arguments: undefined,
    status: 'pending',
    toolCallId: 'call-123',
    ...overrides
  })

  describe('isValidAgentToolsType', () => {
    it('should return true for valid tool types', () => {
      expect(isValidAgentToolsType('Read')).toBe(true)
      expect(isValidAgentToolsType('Bash')).toBe(true)
      expect(isValidAgentToolsType('PowerShell')).toBe(true)
    })

    it('should return false for invalid tool types', () => {
      expect(isValidAgentToolsType('InvalidTool')).toBe(false)
      expect(isValidAgentToolsType('')).toBe(false)
      expect(isValidAgentToolsType(null)).toBe(false)
      expect(isValidAgentToolsType(undefined)).toBe(false)
    })
  })

  describe('partial-json parsing', () => {
    it('should parse partial JSON correctly', () => {
      // Test partial-json library behavior
      const partialJson = '{"file_path": "/test.ts"'
      const parsed = parsePartialJson(partialJson)
      expect(parsed).toEqual({ file_path: '/test.ts' })
    })

    it('should parse nested partial JSON', () => {
      const partialJson = '{"todos": [{"content": "Task 1", "status": "pending"'
      const parsed = parsePartialJson(partialJson)
      expect(parsed).toEqual({
        todos: [{ content: 'Task 1', status: 'pending' }]
      })
    })

    it('should handle empty partial JSON', () => {
      const partialJson = '{'
      const parsed = parsePartialJson(partialJson)
      expect(parsed).toEqual({})
    })
  })

  describe('streaming tool rendering', () => {
    it('should render dedicated tool renderer with partial arguments during streaming', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'streaming',
        partialArguments: '{"file_path": "/test.ts"'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      // Should render the DEDICATED ReadTool component, not StreamingToolContent
      // ReadTool uses 'Read File' as label, not just 'Read'
      expect(screen.getByText('Read File')).toBeInTheDocument()
      // Should show the filename from partial args
      expect(screen.getByText('test.ts')).toBeInTheDocument()
    })

    it('should pass parsed partial arguments to dedicated tool renderer', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'streaming',
        partialArguments: '{"file_path": "/path/to/myfile.ts", "offset": 10'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      // Should use dedicated ReadTool renderer
      expect(screen.getByText('Read File')).toBeInTheDocument()
      // Should show the filename extracted by ReadTool
      expect(screen.getByText('myfile.ts')).toBeInTheDocument()
    })

    it('should update dedicated renderer as more arguments stream in', () => {
      const initialResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'streaming',
        partialArguments: '{"file_path": "/test/partial'
      })

      const { rerender } = render(<MessageAgentTools toolResponse={initialResponse} />)

      // Should use dedicated renderer even with partial path
      expect(screen.getByText('Read File')).toBeInTheDocument()

      // Update with status changed to pending when arguments complete
      const updatedResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'pending',
        partialArguments: '{"file_path": "/test/complete.ts", "limit": 100}'
      })

      rerender(<MessageAgentTools toolResponse={updatedResponse} />)

      // When pending with no permission, shows ToolStatusIndicator with loading icon
      expect(screen.getByTestId('loading-icon')).toBeInTheDocument()
    })
  })

  describe('completed tool rendering', () => {
    it('should render tool with full arguments when done', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'done',
        arguments: { file_path: '/test.ts', limit: 100 },
        response: 'file content here'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      // Should render the complete tool with output
      expect(screen.getByText('Read File')).toBeInTheDocument()
    })

    it('should render error state correctly', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'error',
        arguments: { file_path: '/nonexistent.ts' },
        response: 'File not found'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      // Should still render the tool component
      expect(screen.getByText('Read File')).toBeInTheDocument()
    })
  })

  describe('pending without streaming', () => {
    it('should show permission card when pending permission exists', () => {
      mockUseAppSelector.mockReturnValue({ toolCallId: 'call-123' }) // Has pending permission

      const toolResponse = createToolResponse({
        status: 'pending',
        partialArguments: undefined
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByTestId('permission-card')).toBeInTheDocument()
    })

    it('should show pending indicator when no streaming and no permission', () => {
      const toolResponse = createToolResponse({
        status: 'pending',
        partialArguments: undefined
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      // Should show the ToolStatusIndicator with loading icon
      expect(screen.getByTestId('loading-icon')).toBeInTheDocument()
    })
  })

  describe('Bash streaming', () => {
    it('should render Bash dedicated renderer with partial command during streaming', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Bash', name: 'Bash', description: 'Execute command', type: 'provider' },
        status: 'streaming',
        partialArguments: '{"command": "npm install",'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      // Should render the DEDICATED BashTool component
      expect(screen.getByText('Bash')).toBeInTheDocument()
      // Command should be visible in the dedicated renderer (ANSI colorizer splits tokens across spans)
      const container = screen.getByTestId('collapse-content-Bash')
      expect(container.textContent).toContain('npm install')
    })

    it('should preserve Bash command, output, and truncation behavior', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Bash', name: 'Bash', description: 'Execute command', type: 'provider' },
        status: 'done',
        arguments: { command: 'pnpm test', description: 'Run tests' },
        response: `${'x'.repeat(50000)}TAIL`
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      const container = screen.getByTestId('collapse-content-Bash')
      expect(container.textContent).toContain('pnpm test')
      expect(container.textContent).not.toContain('TAIL')
      expect(screen.getByText('Output truncated')).toBeInTheDocument()
    })
  })

  describe('PowerShell rendering', () => {
    it('should render the dedicated terminal card with command, output, label, and icon', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'PowerShell', name: 'PowerShell', description: 'Execute command', type: 'provider' },
        status: 'done',
        arguments: { command: 'Get-ChildItem', description: 'List files' },
        response: 'Directory: C:\\workspace'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('PowerShell')).toBeInTheDocument()
      expect(screen.getByTestId('terminal-icon')).toBeInTheDocument()
      const container = screen.getByTestId('collapse-content-PowerShell')
      expect(container.textContent).toContain('Get-ChildItem')
      expect(container.textContent).toContain('Directory: C:\\workspace')
    })
  })

  describe('unknown provider rendering', () => {
    it('should use the generic renderer for an unknown future provider tool', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'FutureTool', name: 'FutureTool', description: 'Future provider tool', type: 'provider' },
        status: 'done',
        arguments: { query: 'future input' },
        response: 'future output'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('FutureTool')).toBeInTheDocument()
      expect(screen.getByTestId('wrench-icon')).toBeInTheDocument()
      expect(screen.getByText('future input')).toBeInTheDocument()
      expect(screen.getByText('future output')).toBeInTheDocument()
    })
  })

  // f13 D-B6-A 红锚（2026-09-24）：核运行时（opencode）工具入参 camelCase（实证
  // evidence/B4/case15_a3_public/run3.json：read={filePath,limit}、edit={filePath,
  // oldString,newString}）↔ 渲染层 snake_case 读取失配 → 路径 chip 零渲染、对话流
  // →IDE 跳转入口生产不可达（evidence/B6/case40_chat_jump/）。修复=消费侧双形态
  // 兼容（file_path ?? filePath）。以下用例在归一修复前红。
  describe('D-B6-A kernel camelCase tool input compatibility', () => {
    it('read input={filePath} (kernel opencode form) → path chip still renders with filename', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'done',
        arguments: { filePath: 'd:/eureka_agent/sandbox/b6_case39_lineref.txt', limit: 10 },
        response: 'file content'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('Read File')).toBeInTheDocument()
      expect(screen.getByText('b6_case39_lineref.txt')).toBeInTheDocument()
    })

    it('edit input={filePath,oldString,newString} (kernel form) → path chip renders and diff payload carries both texts', () => {
      mocksPierre.parseDiffFromFile.mockClear()
      const toolResponse = createToolResponse({
        tool: { id: 'Edit', name: 'Edit', description: 'Edit a file', type: 'provider' },
        status: 'done',
        arguments: {
          filePath: 'd:/eureka_agent/sandbox/b6_edit_target.txt',
          oldString: 'B6A-OLD-TOKEN',
          newString: 'B6A-NEW-TOKEN'
        },
        response: 'ok'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('b6_edit_target.txt')).toBeInTheDocument()
      // 契约断言：EditTool 归一后传给 diff 解析器的载荷（fileName/old/new 内容对）
      expect(mocksPierre.parseDiffFromFile).toHaveBeenCalledWith(
        { name: 'd:/eureka_agent/sandbox/b6_edit_target.txt', contents: 'B6A-OLD-TOKEN' },
        { name: 'd:/eureka_agent/sandbox/b6_edit_target.txt', contents: 'B6A-NEW-TOKEN' }
      )
    })

    it('write input={filePath,content} (kernel form) → path chip renders with filename', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Write', name: 'Write', description: 'Write a file', type: 'provider' },
        status: 'done',
        arguments: { filePath: 'd:/eureka_agent/sandbox/b6_write_target.txt', content: 'x' },
        response: 'ok'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('b6_write_target.txt')).toBeInTheDocument()
    })

    it('existing snake_case form is not regressed (both forms coexist)', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Read', name: 'Read', description: 'Read a file', type: 'provider' },
        status: 'done',
        arguments: { file_path: '/legacy/snake_case.ts', limit: 100 },
        response: 'content'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('snake_case.ts')).toBeInTheDocument()
    })
  })

  // Edit 工具卡展开崩溃回归（2026-12-08）：核 edit 工具返回结构化 content
  // {path,replacements,bytes,encoding}，旧 EditTool 第 44 行 `{output}` 直接当 React
  // child → React #31「Objects are not valid as a React child」。修复前本 describe 首例红。
  describe('Edit tool block rendering (object output + path input)', () => {
    it('structured object output {path,replacements,bytes} does not throw (was React #31)', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'Edit', name: 'Edit', description: 'Edit a file', type: 'provider' },
        status: 'done',
        arguments: { path: 'src/demo.ts', oldString: 'OLD_TOKEN', newString: 'NEW_TOKEN' },
        response: { path: 'src/demo.ts', replacements: 1, bytes: 42 } as unknown as string
      })

      // 修复前这一行抛 React #31
      render(<MessageAgentTools toolResponse={toolResponse} />)

      // 展开区存在且显示可读文本（对象经 truncateOutput 归一为 JSON 字符串）
      const container = screen.getByTestId('collapse-content-Edit')
      expect(container).toBeInTheDocument()
      expect(container.textContent).toBeTruthy()
      expect(screen.getByText(/src\/demo\.ts/)).toBeInTheDocument()
    })

    it('path input (kernel edit form) → filename chip renders and diff payload carries both texts', () => {
      mocksPierre.parseDiffFromFile.mockClear()
      const toolResponse = createToolResponse({
        tool: { id: 'Edit', name: 'Edit', description: 'Edit a file', type: 'provider' },
        status: 'done',
        arguments: {
          path: 'd:/eureka_agent/sandbox/prokaryon_edit_target.txt',
          oldString: 'A',
          newString: 'B'
        },
        response: 'ok'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('prokaryon_edit_target.txt')).toBeInTheDocument()
      expect(mocksPierre.parseDiffFromFile).toHaveBeenCalledWith(
        { name: 'd:/eureka_agent/sandbox/prokaryon_edit_target.txt', contents: 'A' },
        { name: 'd:/eureka_agent/sandbox/prokaryon_edit_target.txt', contents: 'B' }
      )
    })
  })

  // Tool render isomorphism（2026-12-08）：核 Prokaryon 工具返回结构化对象 / 使用
  // path/name 字段，而渲染层按旧字符串 / 旧字段名消费 → 崩溃或内容不显示。以下用例
  // 在对应修复前红。antd Collapse mock 急切渲染 children，正好复现展开即消费。
  describe('Tool render isomorphism (kernel structured input/output)', () => {
    it('read structured output {path,text,lines_total} → filename chip + text content render', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'read', name: 'read', description: 'Read a file', type: 'provider' },
        status: 'done',
        arguments: { path: 'src/read_target.ts' },
        response: { path: 'src/read_target.ts', text: 'LINE_A\nLINE_B', lines_total: 2 }
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('read_target.ts')).toBeInTheDocument()
      expect(screen.getByTestId('code-viewer').textContent).toContain('LINE_A')
    })

    it('write path input {path,content} → filename chip renders', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'write', name: 'write', description: 'Write a file', type: 'provider' },
        status: 'done',
        arguments: { path: 'src/write_target.ts', content: 'X' },
        response: { path: 'src/write_target.ts', bytes: 1 }
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('write_target.ts')).toBeInTheDocument()
    })

    it('task structured output {text,child_session_id} → child answer renders', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'task', name: 'task', description: 'Run subtask', type: 'provider' },
        status: 'done',
        arguments: { description: 'sub', prompt: 'do it' },
        response: { text: 'CHILD_ANSWER_TOKEN', child_session_id: 'ses_x' }
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('CHILD_ANSWER_TOKEN')).toBeInTheDocument()
    })

    it('skill name input {name} + structured output → label + content render', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'skill', name: 'skill', description: 'Load a skill', type: 'provider' },
        status: 'done',
        arguments: { name: 'mdlt-machinery' },
        response: { name: 'mdlt-machinery', base_dir: 'D:/x', content: 'SKILL_BODY_TOKEN', files: [] }
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      expect(screen.getByText('mdlt-machinery')).toBeInTheDocument()
      expect(screen.getByText('SKILL_BODY_TOKEN')).toBeInTheDocument()
    })

    it('bash script input {script,interpreter} → command area renders', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'bash', name: 'bash', description: 'Run script', type: 'provider' },
        status: 'done',
        arguments: { script: 'echo HI_FROM_SCRIPT', interpreter: 'sh' },
        response: 'HI_FROM_SCRIPT'
      })

      render(<MessageAgentTools toolResponse={toolResponse} />)

      const container = screen.getByTestId('collapse-content-Bash')
      expect(container.textContent).toContain('echo HI_FROM_SCRIPT')
    })

    it('bashoutput structured object output does not throw and renders output token', () => {
      const toolResponse = createToolResponse({
        tool: { id: 'bashoutput', name: 'bashoutput', description: 'Read shell output', type: 'provider' },
        status: 'done',
        arguments: { bash_id: 'b1' },
        response: { exit_code: 0, output: 'STDOUT_TOKEN' }
      })

      // 修复前这里抛 `output.includes is not a function`
      render(<MessageAgentTools toolResponse={toolResponse} />)

      const container = screen.getByTestId('collapse-content-BashOutput')
      expect(container).toBeInTheDocument()
      expect(container.textContent).toContain('STDOUT_TOKEN')
    })
  })
})
