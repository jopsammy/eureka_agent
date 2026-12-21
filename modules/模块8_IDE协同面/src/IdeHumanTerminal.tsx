/**
 * IDE 面板人类终端体（F21 M4-B2，2026-10-09）——可交互终端（xterm stdin 模式）。
 *
 * 变更文档：.trae/documents/20261009_模块8_人类终端实现.md（模块8-20261009-02）；
 * 提案 = 20261008_模块8_人类终端立案与可行性.md §3.3。
 *
 * 与 agent 终端（IdeTerminal，只读）的**并列关系**（E10 口径不推翻）：
 * - 本组件 `disableStdin:false` + `cursorBlink:true`——输入是人类键盘；
 * - `onData → humanTerminalWrite`（**不本地 echo**——PTY 回显是真相源）；
 * - `onResize → humanTerminalResize`（FitAddon fit 后触发；150ms 防抖合并拖拽期）；
 * - 输出按 terminal_id 过滤后落 store 桶 frames（合成 agent 形帧），本组件经
 *   `writeTerminalFrame` 既有管线重放/增量渲染（一帧两态：chunk/exit_code）。
 * - 人类直操面——不经 agent 治理链（提案 §3.6）。
 *
 * 面板收起重开：组件 unmount，桶 frames 仍在 store → 重放恢复（与 agent 桶同语义）。
 * 已退出（finished）：onData 静默丢弃（进程已亡，不产生 GONE reject 噪音）。
 */
import { FitAddon } from '@xterm/addon-fit'
import { Terminal as XTermTerminal } from '@xterm/xterm'
import '@xterm/xterm/css/xterm.css'
import { useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { idePanelApi } from './hostApi'
import { writeTerminalFrame } from './IdeTerminal'
import type { IdePanelTerminalStreamEvent } from './types'

export interface IdeHumanTerminalProps {
  /** 主进程 PTY id（ht- 前缀；写/尺寸/关全部以此寻址）。 */
  terminalId: string
  /** 本桶帧序列（store.terminalBuckets[].frames——event_id 入口已去重）。 */
  frames: IdePanelTerminalStreamEvent[]
  /** 进程是否已自然退出（exit 帧后 true——输入面关闭）。 */
  finished: boolean
}

export function IdeHumanTerminal({ terminalId, frames, finished }: IdeHumanTerminalProps) {
  const { t } = useTranslation()
  const containerRef = useRef<HTMLDivElement>(null)
  const termRef = useRef<XTermTerminal | null>(null)
  const consumedRef = useRef(0)
  const framesRef = useRef(frames)
  framesRef.current = frames
  const finishedRef = useRef(finished)
  finishedRef.current = finished

  useEffect(() => {
    if (!containerRef.current) return
    const term = new XTermTerminal({
      convertEol: true,
      disableStdin: false,
      cursorBlink: true,
      // 与 agent 终端同族视觉（E3 CP2 裁决：12px 精确度量）
      fontSize: 12,
      fontFamily: "'Menlo', 'Monaco', 'Courier New', monospace",
      scrollback: 4000
    })
    term.open(containerRef.current)
    termRef.current = term

    // 输入：按键/粘贴 → PTY write（回显真相源在 PTY——不本地 echo）
    const dataDisposable = term.onData((data) => {
      if (finishedRef.current) return
      void idePanelApi()
        .humanTerminalWrite(terminalId, data)
        .catch(() => undefined)
    })

    // 尺寸：FitAddon 精确 fit（同 agent 终端 E3 先例）；fit 触发的 onResize 防抖上报
    const fitAddon = new FitAddon()
    term.loadAddon(fitAddon)
    fitAddon.fit()
    let resizeTimer: ReturnType<typeof setTimeout> | null = null
    const resizeDisposable = term.onResize(({ cols, rows }) => {
      if (resizeTimer) clearTimeout(resizeTimer)
      resizeTimer = setTimeout(() => {
        void idePanelApi()
          .humanTerminalResize(terminalId, cols, rows)
          .catch(() => undefined)
      }, 150)
    })

    // 容器尺寸变化 → 精确 fit（隐藏/零尺寸容器时静默早退，E3 先例）
    const ro = new ResizeObserver(() => {
      fitAddon.fit()
    })
    ro.observe(containerRef.current)

    // 挂载重放（面板收起重开恢复——桶 frames 重建）
    replayHumanFrames(term, framesRef.current, consumedRef)

    return () => {
      if (resizeTimer) clearTimeout(resizeTimer)
      ro.disconnect()
      dataDisposable.dispose()
      resizeDisposable.dispose()
      term.dispose()
      termRef.current = null
      consumedRef.current = 0
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // 增量帧消费（append-only；序列缩短 = 重置重放——同 IdeTerminal 语义）
  useEffect(() => {
    const term = termRef.current
    if (!term) return
    replayHumanFrames(term, frames, consumedRef)
  }, [frames])

  return (
    <TerminalContainer data-testid="ide-panel-human-terminal" data-terminal-id={terminalId} data-finished={finished ? 'true' : 'false'}>
      <TerminalBody ref={containerRef} />
      {finished && <FinishedBadge data-testid="ide-panel-human-terminal-finished">{t('agent.idePanel.humanTerminalFinished', '已退出')}</FinishedBadge>}
    </TerminalContainer>
  )
}

/** 帧序列增量写入（consumed 游标；序列缩短视为重置——term.reset + 全量重放）。 */
function replayHumanFrames(
  term: XTermTerminal,
  frames: IdePanelTerminalStreamEvent[],
  consumedRef: React.MutableRefObject<number>
): void {
  if (frames.length < consumedRef.current) {
    term.reset()
    consumedRef.current = 0
  }
  for (; consumedRef.current < frames.length; consumedRef.current++) {
    writeTerminalFrame(term, frames[consumedRef.current])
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

const FinishedBadge = styled.span`
  position: absolute;
  top: 2px;
  right: 8px;
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
  background: var(--color-background-soft, var(--color-background));
  border-radius: 4px;
  padding: 0 4px;
`
