/**
 * IDE 面板终端区（S4.5 T14 Batch 3 · 裁决-3：终端载体 = xterm.js——R8 裁决
 * 原文点名；agent bash 输出含 ANSI 转义序列，TerminalOutput 纯文本渲染会漏色/
 * 漏控制符，T13 复用形态退役）。
 *
 * 设计书出处：E6.1 终端区（命令回显 + stdout/stderr 输出流增量滚动 + 退出码
 * 摘要条目）；E6.2 三态帧（chunk 缺省=开始 / 带 chunk=增量 / 带 exit_code=
 * 结束——schema oneOf 互斥钉死）；auto-scroll 仅当用户停在该区底部（E6.2）；
 * append-only（E6.4-②）。只读呈现（无 PTY 交互——E10 直发不做）。
 */
import { FitAddon } from '@xterm/addon-fit'
import { Terminal as XTermTerminal } from '@xterm/xterm'
import '@xterm/xterm/css/xterm.css'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import type { IdePanelTerminalStreamEvent } from './types'

export interface IdeTerminalProps {
  /** 终端帧序列（idePanelStore.terminalFrames——入口已 event_id 去重）。 */
  frames: IdePanelTerminalStreamEvent[]
}

/** 帧写入 xterm（三态：开始=命令回显 / 增量=chunk 保真写入 / 结束=退出码行）。 */
export function writeTerminalFrame(term: XTermTerminal, frame: IdePanelTerminalStreamEvent): void {
  if (typeof frame.exit_code === 'number') {
    const color = frame.exit_code === 0 ? '\u001b[32m' : '\u001b[31m'
    term.writeln(`${color}[exit ${frame.exit_code}]\u001b[0m`)
    return
  }
  if (typeof frame.chunk === 'string' && frame.chunk.length > 0) {
    // ANSI 保真：chunk 原样写入（色彩/控制序列由 xterm 渲染）
    term.write(frame.chunk)
    return
  }
  // 开始帧：命令回显（agent 名标签——E6.1「每条目带 agent 名标签」）
  term.writeln(`\u001b[32m$\u001b[0m \u001b[1m${frame.command}\u001b[0m \u001b[90m(${frame.agent})\u001b[0m`)
}

export function IdeTerminal({ frames }: IdeTerminalProps) {
  const { t } = useTranslation()
  const containerRef = useRef<HTMLDivElement>(null)
  const termRef = useRef<XTermTerminal | null>(null)
  const atBottomRef = useRef(true)
  const consumedRef = useRef(0)
  const framesRef = useRef(frames)
  framesRef.current = frames
  const [lastExit, setLastExit] = useState<{ code: number; command: string } | null>(null)

  useEffect(() => {
    if (!containerRef.current) return
    const term = new XTermTerminal({
      convertEol: true,
      disableStdin: true,
      // F21 E3（CP2 样张裁决）：字号 11→12——12px 即「近似度量 7.2/14 的设计点」，
      // 升 12px 不改 grid 密度、提升可读性（13px 骤降 11 列，调研表 B 不取）
      fontSize: 12,
      fontFamily: "'Menlo', 'Monaco', 'Courier New', monospace",
      scrollback: 4000,
      cursorBlink: false
    })
    term.open(containerRef.current)
    termRef.current = term

    // F21 E3：FitAddon 精确 fit（按真实字符度量求 cols/rows），替代近似度量
    // width/7.2、height/14——该除数系 12px 标定值，与 11px 配置错位 ⇒ 每行少
    // 5~11 列（调研 §4）；最小列/行下限由 FitAddon MINIMUM_COLS/ROWS 承接
    const fitAddon = new FitAddon()
    term.loadAddon(fitAddon)
    fitAddon.fit()

    // auto-scroll 仅底部停留（E6.2）：viewport 滚动位置跟踪
    const viewport = term.element?.querySelector('.xterm-viewport') as HTMLElement | null
    const onScroll = () => {
      if (!viewport) return
      atBottomRef.current = viewport.scrollTop + viewport.clientHeight >= viewport.scrollHeight - 4
    }
    viewport?.addEventListener('scroll', onScroll)

    // 容器尺寸变化 → 精确 fit（F21 E3：FitAddon 真实字符度量；隐藏/零尺寸容器
    // 时 proposeDimensions 按设计返回 undefined 静默早退，不炸）
    const ro = new ResizeObserver(() => {
      fitAddon.fit()
    })
    ro.observe(containerRef.current)

    // 挂载时重放既有帧（E12 磁盘/账本重建语义——面板重开回放）
    replayFrames(term, framesRef.current, consumedRef, setLastExit)

    return () => {
      ro.disconnect()
      viewport?.removeEventListener('scroll', onScroll)
      term.dispose()
      termRef.current = null
      consumedRef.current = 0
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // 增量帧消费（append-only；序列缩短=重置重放）
  useEffect(() => {
    const term = termRef.current
    if (!term) return
    replayFrames(term, frames, consumedRef, setLastExit)
    if (atBottomRef.current) term.scrollToBottom()
  }, [frames])

  // 容器结构恒定（不因空态切换子树——分支替换会令 xterm 容器 ref 挂载时序断裂：
  // mount 时 effect([]) 在 Empty 分支下拿不到 containerRef 且不再重跑）
  return (
    <TerminalContainer data-testid="ide-panel-terminal">
      <TerminalBody ref={containerRef} />
      {frames.length === 0 && (
        <EmptyOverlay data-testid="ide-panel-terminal-empty">{t('agent.idePanel.terminalEmpty')}</EmptyOverlay>
      )}
      {lastExit && (
        <ExitBadge data-testid="ide-panel-terminal-exit" data-exit={lastExit.code} $ok={lastExit.code === 0}>
          {t('agent.idePanel.exitCode', { code: lastExit.code })}
        </ExitBadge>
      )}
    </TerminalContainer>
  )
}

/** 帧序列增量写入（consumed 游标；序列缩短视为重置——term.reset + 全量重放）。 */
function replayFrames(
  term: XTermTerminal,
  frames: IdePanelTerminalStreamEvent[],
  consumedRef: React.MutableRefObject<number>,
  setLastExit: (value: { code: number; command: string } | null) => void
): void {
  if (frames.length < consumedRef.current) {
    term.reset()
    consumedRef.current = 0
    setLastExit(null)
  }
  for (; consumedRef.current < frames.length; consumedRef.current++) {
    const frame = frames[consumedRef.current]
    writeTerminalFrame(term, frame)
    if (typeof frame.exit_code === 'number') {
      setLastExit({ code: frame.exit_code, command: frame.command })
    }
  }
}

const TerminalContainer = styled.div`
  position: relative;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 80px;
  padding: 4px 6px 0;
`

const TerminalBody = styled.div`
  flex: 1;
  min-height: 0;
  overflow: hidden;
`

/** 空态覆盖层（容器结构恒定原则下的空态呈现）。 */
const EmptyOverlay = styled.div`
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-3, var(--color-text-2));
  font-size: 12px;
  pointer-events: none;
`

const ExitBadge = styled.span<{ $ok: boolean }>`
  position: absolute;
  top: 2px;
  right: 8px;
  font-size: 10px;
  color: ${(props) => (props.$ok ? '#52c41a' : '#ff4d4f')};
  background: var(--color-background-soft, var(--color-background));
  border-radius: 4px;
  padding: 0 4px;
`
