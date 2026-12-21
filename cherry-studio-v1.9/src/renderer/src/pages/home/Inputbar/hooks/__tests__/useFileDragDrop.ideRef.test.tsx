/**
 * E13 IDE 拖拽幂等修复 · 通道 A 红先证与永久回归资产（T9-F.3，批5b）。
 *
 * 权威源：f13-infra-sweep/ledger/33 §二 E13 + §五 E13；变更档 = .trae/documents/20260928_模块0_E13拖拽幂等.md。
 *
 * 断链（已坐实）：外层 AgentSessionInputbar.tsx:568 InputbarShell onDrop=handleIdeRefDrop（模块8 dist，
 * 解析 application/x-ide-ref → addRefs）；内层 InputbarCore.tsx:637-641 Container onDrop=useDrag.handleDrop；
 * useDrag.ts:34-35 handleDrop 首行无条件 preventDefault+stopPropagation → drop 永远冒泡不到外层；
 * useFileDragDrop 只认 text/plain 与 OS 文件 → 三不管（静默吞事件 = fail-open 变体）。
 *
 * 不变量（三选一分支 (c) 对账收口）：注入 x-ide-ref drop 后，事件必须到达外层 handler 且载荷可解析
 * 为 {path, type}（与加号路径同入 addRefs 的契约载荷）；内层静默吞掉 = FAIL。
 *
 * 注入设计：确定性事件注入（构造 DragEvent，dataTransfer 含 x-ide-ref 契约载荷，注入内层容器）。
 * 探头 = 外层 onDrop spy + dataTransfer 载荷断言 + 内层 setFiles/onTextDropped spy；
 * 基线 = ① 改前行为快照（外层零调用，RED）② 对照通道（text/plain 旧行为改前改后一致）。
 *
 * 判据：
 * - J1 双层到达性（主判据）：x-ide-ref drop → 外层 spy 1 次 + 载荷契约可解析；内层零消费。
 * - J2 hook 级直通（归因锚定 useDrag）：x-ide-ref 命中时 preventDefault/stopPropagation/onDrop 三间谍全零调用；
 *   J2b 向后兼容：无 options 时旧行为保持（TranslatePage 等既有使用者零劣化）。
 * - J3 对照通道：text/plain drop → 内层 onTextDropped 被调、外层零调用（内层拦截行为不被本修复改变）。
 *
 * 窗口常量：无（同步事件链，标定纪律不适用）。
 */
import { useDrag } from '@renderer/hooks/useDrag'
import { act, fireEvent, render, renderHook, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { useFileDragDrop } from '../useFileDragDrop'

// 与测试无关的重依赖替身（filterSupportedFiles 本组用例不触发）；非被测实现镜像
vi.mock('@renderer/utils', () => ({
  filterSupportedFiles: vi.fn(async (files: unknown[]) => files)
}))

/** 权威源 = 模块8 IdeFileTree.tsx:46 IDE_REF_DRAG_MIME（cherry 侧契约值只读引用，先例 AgentSessionInputbar.tsx:572） */
const IDE_REF_MIME = 'application/x-ide-ref'

/** x-ide-ref 契约载荷（拖出端 IdeFileTree.tsx:57-58 写入格式：{path, type} JSON） */
const IDE_REF_PAYLOAD = JSON.stringify({ path: '/repo/src/a.ts', type: 'file' })

function makeIdeRefDataTransfer() {
  return {
    types: [IDE_REF_MIME],
    getData: (t: string) => (t === IDE_REF_MIME ? IDE_REF_PAYLOAD : ''),
    setData: vi.fn(),
    files: [] as unknown as FileList,
    items: [] as unknown as DataTransferItemList,
    effectAllowed: 'copy'
  }
}

function makeTextDataTransfer(text: string) {
  return {
    types: ['text/plain'],
    getData: (t: string) => (t === 'text' || t === 'text/plain' ? text : ''),
    setData: vi.fn(),
    files: [] as unknown as FileList,
    items: [] as unknown as DataTransferItemList
  }
}

interface HarnessProps {
  onOuterDrop: (e: React.DragEvent) => void
  onTextDropped: (text: string) => void
  setFiles: (updater: (prev: unknown[]) => unknown[]) => void
}

/** 双层容器：外层 = InputbarShell 角色（onDrop spy），内层 = InputbarCore Container 角色（真 useFileDragDrop handlers） */
function Harness({ onOuterDrop, onTextDropped, setFiles }: HarnessProps) {
  const dragDrop = useFileDragDrop({
    supportedExts: ['.ts'],
    setFiles: setFiles as never,
    onTextDropped,
    enabled: true,
    t: ((k: string) => k) as never
  })
  return (
    <div data-testid="outer" onDrop={onOuterDrop}>
      <div
        data-testid="inner"
        onDragEnter={dragDrop.handleDragEnter}
        onDragLeave={dragDrop.handleDragLeave}
        onDragOver={dragDrop.handleDragOver}
        onDrop={dragDrop.handleDrop}
      />
    </div>
  )
}

describe('E13 IDE 拖拽幂等（x-ide-ref 内层放行）', () => {
  it('J1 双层到达性：x-ide-ref drop 到达外层 handler 且载荷契约可解析，内层零消费', async () => {
    const outerSpy = vi.fn()
    const textSpy = vi.fn()
    const filesSpy = vi.fn()
    render(<Harness onOuterDrop={outerSpy} onTextDropped={textSpy} setFiles={filesSpy} />)

    await act(async () => {
      fireEvent.drop(screen.getByTestId('inner'), { dataTransfer: makeIdeRefDataTransfer() })
    })

    // 主判据：外层收到 drop（改前：useDrag.ts:35 stopPropagation 吞掉 → 0 次 = RED）
    await waitFor(() => expect(outerSpy).toHaveBeenCalledTimes(1))

    // 载荷契约断言（钉消费方契约：path/type 可解析，与加号路径同入 addRefs 的入参形态）
    const event = outerSpy.mock.calls[0][0] as React.DragEvent
    const parsed = JSON.parse(event.dataTransfer.getData(IDE_REF_MIME)) as { path?: unknown; type?: unknown }
    expect(parsed.path).toBe('/repo/src/a.ts')
    expect(parsed.type).toBe('file')

    // 内层零消费：x-ide-ref 不得落入 OS 文件/文本通道
    expect(textSpy).not.toHaveBeenCalled()
    expect(filesSpy).not.toHaveBeenCalled()
  })

  it('J2 hook 级直通：useDrag 命中 passthroughMimeTypes 时不拦截、不消费（归因锚定 useDrag.handleDrop）', async () => {
    const onDropSpy = vi.fn()
    const { result } = renderHook(() => useDrag<HTMLDivElement>(onDropSpy, { passthroughMimeTypes: [IDE_REF_MIME] }))

    const mockEvent = {
      preventDefault: vi.fn(),
      stopPropagation: vi.fn(),
      dataTransfer: { types: [IDE_REF_MIME] }
    } as unknown as React.DragEvent<HTMLDivElement>

    await act(async () => {
      await result.current.handleDrop(mockEvent)
    })

    // 改前 RED：useDrag.ts:34-35 无条件拦截 → preventDefault/stopPropagation 被调、onDrop 被调
    expect(mockEvent.preventDefault).not.toHaveBeenCalled()
    expect(mockEvent.stopPropagation).not.toHaveBeenCalled()
    expect(onDropSpy).not.toHaveBeenCalled()
  })

  it('J2b 向后兼容：useDrag 无 options 时旧行为保持（TranslatePage 等既有使用者零劣化）', async () => {
    const onDropSpy = vi.fn()
    const { result } = renderHook(() => useDrag<HTMLDivElement>(onDropSpy))

    const mockEvent = {
      preventDefault: vi.fn(),
      stopPropagation: vi.fn(),
      dataTransfer: { types: [IDE_REF_MIME] }
    } as unknown as React.DragEvent<HTMLDivElement>

    await act(async () => {
      await result.current.handleDrop(mockEvent)
    })

    // 缺省行为不变：拦截 + 消费（改前改后均应 PASS = 基线波形）
    expect(mockEvent.preventDefault).toHaveBeenCalledTimes(1)
    expect(mockEvent.stopPropagation).toHaveBeenCalledTimes(1)
    expect(onDropSpy).toHaveBeenCalledTimes(1)
  })

  it('J3 对照通道：text/plain drop 仍由内层消费且不外泄（内层拦截行为不被本修复改变）', async () => {
    const outerSpy = vi.fn()
    const textSpy = vi.fn()
    const filesSpy = vi.fn()
    render(<Harness onOuterDrop={outerSpy} onTextDropped={textSpy} setFiles={filesSpy} />)

    await act(async () => {
      fireEvent.drop(screen.getByTestId('inner'), { dataTransfer: makeTextDataTransfer('hello world') })
    })

    await waitFor(() => expect(textSpy).toHaveBeenCalledWith('hello world'))
    // 内层 stopPropagation 保持：文本 drop 不冒泡到外层（改前改后均应 PASS = 基线波形）
    expect(outerSpy).not.toHaveBeenCalled()
  })
})
