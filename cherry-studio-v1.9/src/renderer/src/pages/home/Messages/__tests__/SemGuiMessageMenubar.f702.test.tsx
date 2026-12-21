/**
 * S1-GUI 补测叶 · GUI-082..087 MessageMenubar 消息菜单族（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义（真实交互路径：点击按钮 / 打开 more 菜单 / hover 子菜单）：
 * - GUI-082 复制：点击复制按钮 -> navigator.clipboard.writeText(当前消息文本) + toast。
 * - GUI-083 重新生成：点击 regenerate -> useMessageOperations().regenerateAssistantMessage(message, assistant)。
 * - GUI-084 新分支：more 菜单 new-branch -> EventEmitter.emit(NEW_BRANCH, index)。
 * - GUI-085 多选：more 菜单 multi-select -> useChatContext().toggleMultiSelectMode(true)。
 * - GUI-086 保存：more 菜单 save.file -> window.api.file.save；save.knowledge -> SaveToKnowledgePopup。
 * - GUI-087 导出：more 菜单 export.plain_text -> copyMessageAsPlainText。
 *
 * mock 纪律（AGENTS §4.8）：全部 `@renderer/...` 别名 mock，完整导出面；用真实 redux store
 * (Provider) 承载 useSelector（exportMenuOptions 默认全开）；相对导入不 mock。
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { Modal } from 'antd'
import i18n from 'i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  regenerateAssistantMessage: vi.fn(),
  deleteMessage: vi.fn(),
  resendMessage: vi.fn(),
  getTranslationUpdater: vi.fn(),
  appendAssistantResponse: vi.fn(),
  removeMessageBlock: vi.fn(),
  toggleMultiSelectMode: vi.fn(),
  startEditing: vi.fn(),
  emit: vi.fn(),
  copyMessageAsPlainText: vi.fn(),
  exportMessageAsMarkdown: vi.fn(),
  saveForMessage: vi.fn(),
  fileSave: vi.fn(),
  rewind: vi.fn()
}))

vi.mock('@renderer/hooks/useMessageOperations', () => ({
  useMessageOperations: () => ({
    deleteMessage: h.deleteMessage,
    resendMessage: h.resendMessage,
    regenerateAssistantMessage: h.regenerateAssistantMessage,
    getTranslationUpdater: h.getTranslationUpdater,
    appendAssistantResponse: h.appendAssistantResponse,
    removeMessageBlock: h.removeMessageBlock
  }),
  useEurekaCapabilityActions: () => ({ revert: vi.fn(), compact: vi.fn(), fork: vi.fn() }),
  // 2026-12-11（叶 G）：MessageMenubar 经 compaction 链导入该 hook（AGENTS §4.8 导出面须覆盖）。
  useEurekaSessionId: () => '',
  useUrslUndoActions: () => ({ undo: vi.fn(), redo: vi.fn(), recovery: vi.fn(), rewind: h.rewind, lastReceipt: null }),
  humanTurnUndoOptions: vi.fn(() => ({ scope: { kind: 'turn', ref: null, paths: null }, allowPartial: true })),
  humanCheckpointUndoOptions: vi.fn(() => ({ scope: { kind: 'checkpoint', ref: null, paths: null }, allowPartial: true })),
  toKernelMessageId: (id: string) => id
}))
vi.mock('@renderer/hooks/useChatContext', () => ({ useChatContext: () => ({ toggleMultiSelectMode: h.toggleMultiSelectMode }) }))
vi.mock('@renderer/context/MessageEditingContext', () => ({ useMessageEditing: () => ({ startEditing: h.startEditing }) }))
vi.mock('@renderer/hooks/useNotesSettings', () => ({ useNotesSettings: () => ({ notesPath: '/notes' }) }))
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ confirmDeleteMessage: false, confirmRegenerateMessage: false }),
  useMessageStyle: () => ({ isBubbleStyle: false }),
  useEnableDeveloperMode: () => ({ enableDeveloperMode: false }),
  getStoreSetting: () => ({}),
  getEnableDeveloperMode: () => false,
  useNavbarPosition: () => ({ position: 'left', isLeft: true, isRight: false })
}))
vi.mock('@renderer/hooks/useTranslate', () => ({ default: () => ({ translateLanguages: [] }) }))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NEW_BRANCH: 'NEW_BRANCH', LOCATE_MESSAGE: 'LOCATE_MESSAGE' },
  EventEmitter: { emit: h.emit }
}))
vi.mock('@renderer/services/MessagesService', () => ({
  filterAfterContextClearMessages: (m: any[]) => m,
  filterEmptyMessages: (m: any[]) => m,
  filterErrorOnlyMessagesWithRelated: (m: any[]) => m,
  filterMessages: (m: any[]) => m,
  filterUsefulMessages: (m: any[]) => m,
  filterUserRoleStartMessages: (m: any[]) => m,
  getGroupedMessages: (m: any[]) => m,
  getContextCount: () => ({ current: 0, max: 0 }),
  deleteMessageFiles: vi.fn(),
  safeDeleteFiles: vi.fn(),
  isGenerating: () => false,
  locateToMessage: vi.fn(),
  getUserMessage: vi.fn(),
  getAssistantMessage: vi.fn(),
  getMessageModelId: () => 'm',
  resetAssistantMessage: (m: any) => m,
  getMessageTitle: async () => 'title',
  checkRateLimit: () => true
}))
vi.mock('@renderer/services/ApiService', () => ({ fetchMessagesSummary: vi.fn(async () => ({}) ) }))
vi.mock('@renderer/services/AssistantService', () => ({
  DEFAULT_ASSISTANT_SETTINGS: {},
  getDefaultAssistant: () => ({}),
  getDefaultTranslateAssistant: () => ({}),
  getDefaultAssistantSettings: () => ({}),
  getDefaultTopic: () => ({}),
  getDefaultProvider: () => ({}),
  getDefaultModel: () => ({}),
  getQuickModel: () => ({}),
  getTranslateModel: () => ({}),
  getAssistantProvider: () => ({}),
  getProviderByModel: () => ({}),
  getProviderByModelId: () => ({}),
  getAssistantSettings: () => ({}),
  getAssistantById: () => undefined,
  createAssistantFromAgent: vi.fn(async () => ({}))
}))
vi.mock('@renderer/services/messageStreaming/displayLaneRead', () => ({
  getMainTextContentFlushed: () => 'COPY_TEXT',
  flushFastLaneBlock: () => true
}))
vi.mock('@renderer/services/TranslateService', () => ({
  translateText: vi.fn(),
  addCustomLanguage: vi.fn(),
  deleteCustomLanguage: vi.fn(),
  updateCustomLanguage: vi.fn(),
  getAllCustomLanguages: vi.fn(async () => []),
  saveTranslateHistory: vi.fn(),
  updateTranslateHistory: vi.fn(),
  deleteHistory: vi.fn(),
  clearHistory: vi.fn()
}))
vi.mock('@renderer/config/agent', () => ({ loadEurekaTier: () => 'sage', isCompactionMenuVisible: () => false }))
vi.mock('@renderer/utils/copy', () => ({
  copyMessageAsPlainText: h.copyMessageAsPlainText,
  copyTopicAsMarkdown: vi.fn(),
  copyTopicAsPlainText: vi.fn()
}))
vi.mock('@renderer/utils/export', () => ({
  getTitleFromString: () => 'title',
  exportMarkdownToJoplin: vi.fn(),
  exportMarkdownToSiyuan: vi.fn(),
  exportMarkdownToYuque: vi.fn(),
  exportMessageAsMarkdown: h.exportMessageAsMarkdown,
  exportMessageToNotes: vi.fn(),
  exportMessageToNotion: vi.fn(),
  messageToMarkdown: () => '# md'
}))
vi.mock('@renderer/components/Popups/SaveToKnowledgePopup', () => ({
  default: { showForMessage: h.saveForMessage }
}))
vi.mock('@renderer/components/Popups/InspectMessagePopup', () => ({ default: { show: vi.fn() } }))
vi.mock('@renderer/components/Popups/ObsidianExportPopup', () => ({ default: { show: vi.fn() } }))
vi.mock('@renderer/components/Popups/SelectModelPopup', () => ({
  SelectChatModelPopup: { show: vi.fn() },
  SelectAgentModelPopup: { show: vi.fn() }
}))

vi.mock('react-redux', () => {
  const exportMenuOptions = {
    image: true,
    markdown: true,
    markdown_reason: true,
    notion: true,
    yuque: true,
    joplin: true,
    obsidian: true,
    siyuan: true,
    docx: true,
    plain_text: true,
    notes: true
  }
  const state = {
    settings: { exportMenuOptions },
    runtime: { bridgeBaseURL: 'http://127.0.0.1:8770' },
    messages: { entities: {}, messageIdsByTopic: {} },
    messageBlocks: { entities: {}, ids: [] }
  }
  return {
    useSelector: (selector: (s: unknown) => unknown) => selector(state),
    useDispatch: () => (action: unknown) => action,
    Provider: ({ children }: { children: unknown }) => children
  }
})

vi.mock('@renderer/store', () => {
  const exportMenuOptions = {
    image: true,
    markdown: true,
    markdown_reason: true,
    notion: true,
    yuque: true,
    joplin: true,
    obsidian: true,
    siyuan: true,
    docx: true,
    plain_text: true,
    notes: true
  }
  const state = {
    settings: { exportMenuOptions },
    runtime: { bridgeBaseURL: 'http://127.0.0.1:8770' },
    messages: { entities: {}, messageIdsByTopic: {} },
    messageBlocks: { entities: {}, ids: [] }
  }
  const listeners = new Set<() => void>()
  return {
    default: { getState: () => state },
    useAppDispatch: () => (action: unknown) => action,
    useAppSelector: (selector: (s: unknown) => unknown) => selector(state),
    useAppStore: () => ({ getState: () => state, subscribe: (l: () => void) => { listeners.add(l); return () => listeners.delete(l) } }),
    persistor: {},
    handleSaveData: vi.fn()
  }
})
vi.mock('@renderer/store/thunk/messageThunk', () => ({
  isActiveAssistantStatus: () => false,
  rememberKernelIdHint: vi.fn(),
  resolveKernelIdHint: () => undefined,
  __clearKernelIdHintsForTest: vi.fn(),
  __setInflightSendForTest: vi.fn(),
  __getInflightSendsForTest: () => new Set(),
  __clearInflightSendsForTest: vi.fn(),
  __setLoadingGuardConfigForTest: vi.fn(),
  __disposeLoadingGuardsForTest: vi.fn(),
  probeSessionBusyViaBridge: vi.fn(),
  renameAgentSessionIfNeeded: vi.fn(),
  throttledBlockUpdate: vi.fn(),
  cancelThrottledBlockUpdate: vi.fn(),
  cleanupMultipleBlocks: vi.fn(),
  withUpcIdentityObservation: vi.fn(),
  withSupersedeGate: vi.fn(),
  sendMessage: vi.fn(() => () => {}),
  loadAgentSessionMessagesThunk: vi.fn(() => () => {}),
  deleteSingleMessageThunk: vi.fn(() => () => {}),
  deleteMessageGroupThunk: vi.fn(() => () => {}),
  clearTopicMessagesThunk: vi.fn(() => () => {}),
  resendMessageThunk: vi.fn(() => () => {}),
  resendUserMessageWithEditThunk: vi.fn(() => () => {}),
  regenerateAssistantResponseThunk: vi.fn(() => () => {}),
  initiateTranslationThunk: vi.fn(() => () => {}),
  updateTranslationBlockThunk: vi.fn(() => () => {}),
  appendAssistantResponseThunk: vi.fn(() => () => {}),
  cloneMessagesToNewTopicThunk: vi.fn(() => () => {}),
  updateMessageAndBlocksThunk: vi.fn(() => () => {}),
  removeBlocksThunk: vi.fn(() => () => {}),
  loadTopicMessagesThunk: vi.fn(() => () => {}),
  getRawTopic: vi.fn(),
  updateFileCount: vi.fn(),
  deleteMessageFromDB: vi.fn(),
  deleteMessagesFromDB: vi.fn(),
  clearMessagesFromDB: vi.fn(),
  saveMessageAndBlocksToDB: vi.fn(),
  updateMessage: vi.fn(),
  updateSingleBlock: vi.fn(),
  bulkAddBlocks: vi.fn(),
  updateBlocks: vi.fn(),
  CHANNEL_REPLAY_PRESENTATION_SETTLE_MS: 750,
  addChannelUserMessage: vi.fn(),
  setupChannelStream: vi.fn()
}))

import MessageMenubar from '../MessageMenubar'

const clipboardWrite = vi.fn()
const toast = { success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn() }

beforeAll(async () => {
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

beforeEach(() => {
  Object.values(h).forEach((fn) => typeof fn === 'function' && (fn as any).mockReset?.())
  clipboardWrite.mockReset()
  toast.success.mockReset()
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: { writeText: clipboardWrite, write: vi.fn() }
  })
  vi.stubGlobal('toast', toast)
  vi.stubGlobal('api', {
    file: { save: h.fileSave, saveImage: vi.fn(), selectFolder: vi.fn() },
    export: { toWord: vi.fn() },
    trace: { openWindow: vi.fn() }
  })
})

afterEach(() => cleanup())

const model = {
  id: 'deepseek-flash',
  name: 'DeepSeek',
  provider: 'deepseek',
  pricing: { input_per_million_tokens: 0, output_per_million_tokens: 0 }
} as any
const assistant = { id: 'a1', name: 'Agent', model } as any

function makeMessage(role: 'assistant' | 'user' = 'assistant') {
  return {
    id: 'm1',
    role,
    topicId: 't1',
    blocks: [],
    createdAt: Date.now(),
    updatedAt: Date.now(),
    model,
    useful: false
  } as any
}

function renderMenubar(message: any, topicType: 'chat' | 'session' = 'chat') {
  const messageContainerRef = { current: document.createElement('div') }
  const topic = { id: 't1', type: topicType, name: 'T' } as any
  const utils = render(
    <MessageMenubar
      message={message}
      assistant={assistant}
      topic={topic}
      model={model}
      index={3}
      isLastMessage
      isAssistantMessage={message.role === 'assistant'}
      messageContainerRef={messageContainerRef as any}
      setModel={vi.fn()}
    />
  )
  return utils
}

async function openMore() {
  const buttons = document.querySelectorAll('.message-action-button')
  fireEvent.click(buttons[buttons.length - 1])
  await waitFor(() => expect(document.querySelector('.ant-dropdown')).toBeTruthy())
}

describe('GUI-082 MessageMenubar 复制', () => {
  it('点击复制按钮 -> clipboard.writeText(当前文本) + toast', async () => {
    renderMenubar(makeMessage('assistant'))
    const buttons = document.querySelectorAll('.message-action-button')
    fireEvent.click(buttons[0])
    await waitFor(() => expect(clipboardWrite).toHaveBeenCalledWith('COPY_TEXT'))
    expect(toast.success).toHaveBeenCalled()
  })
})

describe('GUI-083 MessageMenubar 重新生成', () => {
  it('点击 regenerate -> regenerateAssistantMessage(message, assistant)', () => {
    const message = makeMessage('assistant')
    renderMenubar(message)
    const buttons = document.querySelectorAll('.message-action-button')
    fireEvent.click(buttons[1])
    expect(h.regenerateAssistantMessage).toHaveBeenCalledWith(message, assistant)
  })
})

describe('GUI-084/085 MessageMenubar more 菜单（新分支 / 多选）', () => {
  it('new-branch -> EventEmitter.emit(NEW_BRANCH, index)', async () => {
    renderMenubar(makeMessage('assistant'))
    await openMore()
    fireEvent.click(screen.getByText('chat.message.new.branch.label'))
    await waitFor(() => expect(h.emit).toHaveBeenCalledWith('NEW_BRANCH', 3))
    expect(toast.success).toHaveBeenCalled()
  })

  it('multi-select -> toggleMultiSelectMode(true)', async () => {
    renderMenubar(makeMessage('assistant'))
    await openMore()
    fireEvent.click(screen.getByText('chat.multiple.select.label'))
    await waitFor(() => expect(h.toggleMultiSelectMode).toHaveBeenCalledWith(true))
  })
})

describe('GUI-086 MessageMenubar 保存到文件 / 知识库', () => {
  it('save.file -> window.api.file.save(YYYYMMDDHHmm.md, content)', async () => {
    renderMenubar(makeMessage('assistant'))
    await openMore()
    fireEvent.mouseEnter(screen.getByText('chat.save.label'))
    const fileItem = await screen.findByText('chat.save.file.title')
    fireEvent.click(fileItem)
    await waitFor(() => expect(h.fileSave).toHaveBeenCalledTimes(1))
    const [name] = h.fileSave.mock.calls[0]
    expect(String(name)).toMatch(/^\d{12}\.md$/)
  })

  it('save.knowledge -> SaveToKnowledgePopup.showForMessage(message)', async () => {
    const message = makeMessage('assistant')
    renderMenubar(message)
    await openMore()
    fireEvent.mouseEnter(screen.getByText('chat.save.label'))
    const knowledgeItem = await screen.findByText('chat.save.knowledge.title')
    fireEvent.click(knowledgeItem)
    await waitFor(() => expect(h.saveForMessage).toHaveBeenCalledWith(message))
  })
})

describe('GUI-087 MessageMenubar 导出', () => {
  it('export.plain_text -> copyMessageAsPlainText(message)', async () => {
    const message = makeMessage('assistant')
    renderMenubar(message)
    await openMore()
    fireEvent.mouseEnter(screen.getByText('chat.topics.export.title'))
    const plain = await screen.findByText('chat.topics.copy.plain_text')
    fireEvent.click(plain)
    await waitFor(() => expect(h.copyMessageAsPlainText).toHaveBeenCalledWith(message))
  })

  it('export.markdown -> exportMessageAsMarkdown(message)', async () => {
    const message = makeMessage('assistant')
    renderMenubar(message)
    await openMore()
    fireEvent.mouseEnter(screen.getByText('chat.topics.export.title'))
    const md = await screen.findByText('chat.topics.export.md.label')
    fireEvent.click(md)
    await waitFor(() => expect(h.exportMessageAsMarkdown).toHaveBeenCalledWith(message))
  })
})

// ==== AM 用户消息撤回（W3 渲染层）：user-only 内联撤销按钮 + confirm + rewind ====
describe('AM user-undo 内联撤销按钮（Session scope）', () => {
  const userMsg = () => ({ ...makeMessage('user'), id: 'msg_abc123' })

  it('Session scope 的 user 消息显示内联撤销按钮', () => {
    renderMenubar(userMsg(), 'session')
    const btn = document.querySelector('[data-eureka-undo="inline"]')
    expect(btn).toBeTruthy()
    expect(btn?.getAttribute('data-eureka-undo-scope')).toBe('turn')
  })

  it('Session scope 的 assistant 消息不显示撤销按钮（user-only）', () => {
    renderMenubar({ ...makeMessage('assistant'), id: 'msg_assistant1' }, 'session')
    expect(document.querySelector('[data-eureka-undo="inline"]')).toBeNull()
  })

  it('实时首见 uuid（内核 msg* 未同步）→ 按钮 disabled，点击不触发 rewind', () => {
    renderMenubar({ ...makeMessage('user'), id: 'uuid-first-seen' }, 'session')
    const btn = document.querySelector('[data-eureka-undo="inline"]') as HTMLElement
    expect(btn).toBeTruthy()
    expect(btn.getAttribute('data-eureka-undo-disabled')).toBe('1')
    fireEvent.click(btn)
    expect(h.rewind).not.toHaveBeenCalled()
  })

  it('点击 → Modal.confirm → 确认后 rewind(内核 msg*)', async () => {
    h.rewind.mockResolvedValue({ ok: true, status: 200, view: null, blocked: null })
    renderMenubar(userMsg(), 'session')
    const btn = document.querySelector('[data-eureka-undo="inline"]') as HTMLElement
    expect(btn).toBeTruthy()

    const confirmSpy = vi.spyOn(Modal, 'confirm').mockImplementation(((cfg: any) => {
      void cfg?.onOk?.()
      return { destroy: vi.fn(), update: vi.fn() } as any
    }) as any)

    fireEvent.click(btn)
    await waitFor(() => expect(confirmSpy).toHaveBeenCalledTimes(1))
    await waitFor(() => expect(h.rewind).toHaveBeenCalledWith('msg_abc123'))
    confirmSpy.mockRestore()
  })
})
