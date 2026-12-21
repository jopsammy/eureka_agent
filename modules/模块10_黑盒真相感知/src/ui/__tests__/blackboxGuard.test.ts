/**
 * BlackboxGuard 测试（f9 T8 / checklist M11：blackbox 自身抛异常 → 显式 OFFLINE 徽记，
 * 不得静默消失；2026-09-19 人类裁决设计 = 黑盒永不自证，每层由上一层转译）。
 *
 * 测试形态说明：模块10 无 jsdom/react-dom 测试环境（纪律 7：jsdom 数字不作闸门证据），
 * 故采用「不挂载直接调 render」的纯描述对象断言（React element = {type, props} 纯数据）
 * + 宿主装配静态断言；ErrorBoundary 的捕获机制本身由 React 框架保证（机制级原语）。
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'
import { createElement, isValidElement } from 'react'
import type { ReactElement } from 'react'

import { BlackboxGuard } from '../BlackboxGuard'

const UI_ROOT = path.resolve(__dirname, '..')
const REPO_ROOT = path.resolve(UI_ROOT, '..', '..', '..', '..')
const CHERRY_HOST = path.join(REPO_ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'pages', 'agents', 'blackboxHost.ts')

function guardWith(variant: 'chain' | 'panel', error: Error | null, onClosePanel?: () => void): BlackboxGuard {
  const g = new BlackboxGuard({ variant, onClosePanel, children: createElement('i', null, 'child') })
  g.state = { error } // 直接置态（不挂载；render 是纯投影）
  return g
}

describe('BlackboxGuard —— 两级 ErrorBoundary（M11）', () => {
  it('无捕获 → 透传 children（正常期零介入）', () => {
    const g = guardWith('chain', null)
    const out = g.render() as ReactElement<any>
    expect(isValidElement(out)).toBe(true)
    expect(out.type).toBe('i')
    expect(out.props.children).toBe('child')
  })

  it('getDerivedStateFromError：捕获即置错（React 机制接口签名正确）', () => {
    const err = new Error('boom')
    expect(BlackboxGuard.getDerivedStateFromError(err)).toEqual({ error: err })
  })

  it('chain 级捕获 → 链原位静态墓碑：OFFLINE + data-blackbox=chain + 点击复活接线 + tooltip 携带真实 message', () => {
    const g = guardWith('chain', new Error('chain exploded'))
    const el = g.render() as ReactElement<any>
    expect(el.type).toBe('span')
    expect(el.props['data-blackbox']).toBe('chain')
    expect(el.props.children).toBe('OFFLINE')
    expect(typeof el.props.onClick).toBe('function') // 点击 = reset 重挂载（复活路径）
    expect(el.props.title).toContain('chain exploded') // I1：墓碑内容回链真实捕获事件
  })

  it('panel 级捕获 → 面板锚定位墓碑：OFFLINE 文案 + [关闭] 接 onClosePanel（卸载即复活路径）', () => {
    let closed = 0
    const g = guardWith('panel', new Error('panel exploded'), () => {
      closed++
    })
    const el = g.render() as ReactElement<any>
    expect(el.type).toBe('div')
    expect(el.props['data-blackbox']).toBe('panel')
    const [label, btn] = el.props.children as ReactElement<any>[]
    expect(label.props.children).toBe('BLACKBOX OFFLINE · 面板已崩溃')
    expect(label.props.title).toBe('panel exploded')
    btn.props.onClick()
    expect(closed).toBe(1) // 关闭 = 卸载 → 状态清零 → 链上重开 = 全新实例
  })

  it('词表纪律：OFFLINE 是「黑盒自身确证死亡」标记，与五态词表（被观测对象）不混写', () => {
    const src = fs.readFileSync(path.join(UI_ROOT, 'BlackboxGuard.tsx'), 'utf8')
    // 墓碑不消费五态词作自身呈现（五态只属于被观测对象）
    for (const s of ['ACTIVE', 'IDLE', 'ABSENT', 'UNKNOWN', 'FAILED']) {
      expect(src.includes(`'${s}'`)).toBe(false)
    }
    // 色纪律：墓碑不用赤（Q8：#B0362F 仅链节点 FAILED）
    expect(src.includes('COLOR_FAILED')).toBe(false)
    expect(src.toLowerCase().includes('#b0362f')).toBe(false)
  })

  it('宿主装配静态断言：blackboxHost 两级 Guard 包裹（外级 chain 包整树 / 内级 panel 包面板）', () => {
    const host = fs.readFileSync(CHERRY_HOST, 'utf8')
    // 外级：BlackboxCornerMount = Guard(chain) 包 BlackboxHostRoot
    expect(host).toContain("variant: 'chain'")
    expect(host).toContain('createElement(BlackboxGuard')
    // 内级：面板经 Guard(panel) + onClosePanel 包裹（与 BlackboxPanel 同段）
    expect(host).toContain("variant: 'panel'")
    expect(host).toContain('onClosePanel')
    // 面板 Guard 在 open 条件分支内（open=false → Guard 卸载 = 状态清零）
    const openIdx = host.indexOf('open\n')
    const panelGuardIdx = host.indexOf("variant: 'panel'")
    expect(openIdx).toBeGreaterThanOrEqual(0)
    expect(panelGuardIdx).toBeGreaterThan(openIdx)
  })
})
