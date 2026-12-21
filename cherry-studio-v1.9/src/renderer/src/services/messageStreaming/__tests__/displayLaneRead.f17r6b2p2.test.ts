// F17 R6-B2-P2：II 类消费者「读取前 flush」核心件单测。
// 红先证：本文件先于 displayLaneRead 模块存在——首跑 RED（模块解析失败）；实现后 GREEN。
// 纪律：真实 store（renderer 项目内置）+ 真实 fastLane；不 mock store/reducer。
import store from '@renderer/store'
import { upsertOneBlock } from '@renderer/store/messageBlock'
import { type Message,MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { beforeEach, describe, expect, it } from 'vitest'

import { flushFastLaneBlock, getMainTextContentFlushed } from '../displayLaneRead'
import { __resetFastLaneForTest, fastLane } from '../fastLane'

const makeBlock = (id: string, content: string, type = MessageBlockType.MAIN_TEXT): any => ({
  id,
  messageId: 'msg-lane-read',
  type,
  status: MessageBlockStatus.STREAMING,
  content,
  createdAt: new Date().toISOString()
})

describe('F17 R6-B2-P2 displayLaneRead（读取前 flush）', () => {
  beforeEach(() => {
    __resetFastLaneForTest()
    store.dispatch(upsertOneBlock(makeBlock('blk-read-1', 'Hello')))
  })

  it('R1 显示道领先 ⇒ flush 把显示侧最新写入 store（读取者随后读到全文）', () => {
    fastLane.publish('blk-read-1', 'Hello World') // 显示道领先（未投递也可）
    const flushed = flushFastLaneBlock('blk-read-1')
    expect(flushed).toBe(true)
    expect((store.getState().messageBlocks.entities['blk-read-1'] as any).content).toBe('Hello World')
  })

  it('R2 getMainTextContentFlushed：对消息的所有块先 flush 再读（读到显示侧全文）', () => {
    fastLane.publish('blk-read-1', 'Hello World!')
    const message = { id: 'msg-lane-read', role: 'assistant', blocks: ['blk-read-1'] } as unknown as Message
    expect(getMainTextContentFlushed(message)).toBe('Hello World!')
  })

  it('R3 显示道不领先（等长/更短）⇒ flush 不动作（不降级 store 内容）', () => {
    fastLane.publish('blk-read-1', 'Hi')
    expect(flushFastLaneBlock('blk-read-1')).toBe(false)
    expect((store.getState().messageBlocks.entities['blk-read-1'] as any).content).toBe('Hello')
  })

  it('R4 非 MAIN_TEXT / 无显示道条目 ⇒ 恒等（返回 false）', () => {
    store.dispatch(upsertOneBlock(makeBlock('blk-tool-1', 'tool', MessageBlockType.TOOL)))
    fastLane.publish('blk-tool-1', 'tooltool')
    expect(flushFastLaneBlock('blk-tool-1')).toBe(false)
    expect(flushFastLaneBlock('blk-nonexistent')).toBe(false)
  })
})
