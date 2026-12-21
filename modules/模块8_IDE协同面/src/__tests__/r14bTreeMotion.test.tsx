/**
 * F21 R14 Lane B —— Tree 关 motion（热点⑤·树重渲面）对抗测试（通道 A）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14B_IDE卡顿性能.md（模块8-20261011-05）。
 *
 * 红先证（两跑制——改前 RED → 修后 GREEN）：
 * - 改前：`IdeFileTree.tsx` TreeWrapper 未传 `motion` → antd 默认折叠动画
 *   （MotionTreeNode 过渡记账，L3 剖面 MotionTreeNode×147/~60ms 随点击同步）；
 *   本文件经 antd 捕获壳断言 `props.motion === false` → 改前 undefined 红。
 * - 修后：`motion={false}` 直通 rc-tree（展开/折叠即时，无过渡节点）。
 * 负向对照：捕获壳代理渲染真实 antd Tree → 树节点照常在场（非恒真：teардown 仍渲染 DOM）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import type { IdePanelTreeNode } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

const captured = vi.hoisted(() => ({ list: [] as Array<Record<string, unknown>> }))

vi.mock('antd', async (importOriginal) => {
  const actual = await importOriginal<typeof import('antd')>()
  const { createElement } = await import('react')
  const CapturingTree = (props: Record<string, unknown>) => {
    captured.list.push(props)
    return createElement(actual.Tree as never, props as never)
  }
  return { ...actual, Tree: CapturingTree }
})

import { IdeFileTree, resetTreeAffectedPathsForTest } from '../IdeFileTree'

const WS = 'D:/ws14b-motion'
const FILE = `${WS}/a.md`

const TABLE: Record<string, IdePanelTreeNode[]> = {
  [WS]: [{ path: FILE, name: 'a.md', type: 'file' }]
}

function installApiMock(): void {
  ;(window as unknown as { api?: unknown }).api = {
    idePanel: {
      listTree: async (root: string, depth?: number) => {
        void depth
        return { tree: (TABLE[root] ?? []).map((k) => ({ ...k })) }
      },
      readFile: async (path: string) => ({ content: `c:${path}`, stat: { mtimeMs: 1, size: 1 }, hash: `h:${path}` }),
      saveFile: async () => ({ hash: 'h' }),
      watchRoots: async () => ({ watching: [] }),
      unwatchRoots: async () => ({ watching: [] }),
      search: async () => ({ hits: [], truncated: false }),
      sessionDiff: async () => ({ changed: [], baselineId: 'b' }),
      reveal: async () => ({ status: 'ok', opened: true }),
      getGateState: async () => ({ locked: false, reason: null }),
      onFsEvent: () => () => undefined,
      onGateChange: () => () => undefined,
      onTraceEvent: () => () => undefined,
      onTerminalEvent: () => () => undefined,
      onWatcherHealth: () => () => undefined,
      onHumanTerminalEvent: () => () => undefined,
      humanTerminalSpawn: async () => ({ terminal_id: 'ht-1', pid: 1, cols: 80, rows: 24, shell: 'sh' }),
      humanTerminalWrite: async () => ({ applied: true }),
      humanTerminalResize: async () => ({ applied: true }),
      humanTerminalKill: async () => ({ killed: true })
    }
  }
}

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined }
  })
})

afterAll(() => {
  resetIdePanelHostForTest()
  delete (window as unknown as { api?: unknown }).api
})

beforeEach(() => {
  installApiMock()
  resetTreeAffectedPathsForTest()
  captured.list.length = 0
})

let container: HTMLDivElement | null = null
let root: Root | null = null

async function flush(rounds = 10): Promise<void> {
  for (let i = 0; i < rounds; i += 1) {
    await act(async () => {
      await Promise.resolve()
    })
  }
}

describe('R14B（热点⑤·树面）：Tree motion=false 直通', () => {
  it('TreeWrapper 向 antd Tree 传递 motion=false（改前红：未关闭动画）且树照常渲染（负向对照）', async () => {
    container = document.createElement('div')
    document.body.appendChild(container)
    root = createRoot(container)
    await act(async () => {
      root!.render(<IdeFileTree roots={[WS]} />)
    })
    await flush(12)

    // 负向对照（非恒真）：代理壳渲染真实 antd Tree → 节点在场（捕获不吞渲染）
    expect(container.querySelector(`[data-path="${FILE}"]`), '树节点照常渲染').not.toBeNull()
    const lastProps = captured.list.at(-1)
    expect(lastProps, '器械自检：antd Tree props 捕获发生').toBeDefined()
    expect(lastProps!.motion, '改前红：未显式关闭 Tree motion（L3 剖面 MotionTreeNode 成本随点击）').toBe(false)

    await act(async () => root!.unmount())
    root = null
    container?.remove()
    container = null
  })
})
