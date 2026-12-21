// 三处空间序一致断言（f9 P2）——T3 闭合判据 ③。
// 链（§4.2）/ 演出项去 DEV（§5.3）/ 面板区 1 前 5 行（§6.3）三处序列相等；
// 只断言空间序（摆位），不断言点亮时间序（§5.3：时间序不预设、不承诺）。
import { describe, it, expect } from 'vitest'
import {
  BRINGUP_ORDER,
  BRINGUP_ORDER_EXCLUDING_DEV,
  CHAIN_ORDER,
  PANEL_AREA1_FIRST5,
  PANEL_AREA1_ORDER,
  chainSegmentOf,
  phaseOf
} from '../spatialOrder'
import { CHAIN_SEGMENTS } from '../probesRegistry'

describe('三处空间序一致（序列相等，与点亮先后无关）', () => {
  it('链序 = 契约 chainSegments 按 position 排序（位置 = 身份）', () => {
    expect(CHAIN_ORDER).toEqual(['APP', 'KRL', 'BRG', 'RND', 'WCH'])
    expect(CHAIN_ORDER).toEqual(
      [...CHAIN_SEGMENTS].sort((a, b) => a.position - b.position).map((s) => s.member)
    )
  })

  it('演出项（去 DEV）序列 = 链序去 WCH（2026-09-20 人类指令：启动演出不含 watcher）', () => {
    expect([...BRINGUP_ORDER_EXCLUDING_DEV]).toEqual(['APP', 'KRL', 'BRG', 'RND'])
    expect([...BRINGUP_ORDER_EXCLUDING_DEV]).toEqual([...CHAIN_ORDER.filter((m) => m !== 'WCH')])
  })

  it('面板区 1 前 5 行序列 = 链序', () => {
    expect([...PANEL_AREA1_FIRST5]).toEqual([...CHAIN_ORDER])
  })

  it('三处序列关系（链 / 演出去 DEV / 面板区1 前5行；2026-09-20 起演出与链序分叉）', () => {
    expect([...BRINGUP_ORDER_EXCLUDING_DEV]).toEqual([...CHAIN_ORDER.filter((m) => m !== 'WCH')])
    expect([...PANEL_AREA1_FIRST5]).toEqual([...CHAIN_ORDER])
  })
})

describe('DEV 位次（§5.3 / §6.3：追加末尾，非链成员、不占链位）', () => {
  it('演出面第 5 位 = DEV（WCH 移出后共 5 项），且仅出现一次', () => {
    expect(BRINGUP_ORDER.length).toBe(5)
    expect(BRINGUP_ORDER[4]).toBe('DEV')
    expect(BRINGUP_ORDER.filter((m) => m === 'DEV').length).toBe(1)
  })

  it('面板区 1 第 6 行 = DEV', () => {
    expect(PANEL_AREA1_ORDER.length).toBe(6)
    expect(PANEL_AREA1_ORDER[5]).toBe('DEV')
  })
})

describe('阶段名与链段映射（§5.2：phase = 契约静态声明，帧源 = 探针就绪帧）', () => {
  it('五链成员 + DEV 的阶段名与契约投影逐字一致', () => {
    expect(phaseOf('APP')).toBe('API LISTENING')
    expect(phaseOf('KRL')).toBe('KERNEL READY')
    expect(phaseOf('BRG')).toBe('BRIDGE REGISTERED')
    expect(phaseOf('RND')).toBe('UI MOUNTED')
    expect(phaseOf('WCH')).toBe('WATCHER ONLINE')
    expect(phaseOf('DEV')).toBe('VITE READY')
  })

  it('链段成员 → 探针回链（每段 admissionBasis 与 probeId 可回链）', () => {
    expect(chainSegmentOf('APP').probeId).toBe('N5')
    expect(chainSegmentOf('KRL').probeId).toBe('KRL-HEALTH')
    expect(chainSegmentOf('BRG').probeId).toBe('N1')
    expect(chainSegmentOf('RND').probeId).toBe('N6')
    expect(chainSegmentOf('WCH').probeId).toBe('WCH-HEARTBEAT')
  })
})
