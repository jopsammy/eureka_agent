from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\messageStreaming\callbacks\__tests__\SubagentBlockPersistIdempotency.test.ts')
s = p.read_text(encoding='utf-8')
start = s.index("  it('1.1.0")
end = s.index("  it('C（2026-10-21）", start)
new = '''  it('1.1.0：晚到 cancelReason correction 可把 DONE 纠正为 FAILED，并落 cancel_reason 证据', async () => {
    const ctx = setup()
    const { subagentStateRegistry } = await import('@renderer/services/subagent/subagentState')
    subagentStateRegistry.clear()
    ctx.callbacks.onRawData({
      ...startEvent(),
      childSessionId: 'child-correction-1',
      parentSessionId: 'parent-1'
    })
    await flush()
    const created = ctx.handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    const blockId = created.id

    ctx.callbacks.onRawData({ type: 'subagent-finish', ref: REF, status: 'completed' })
    await flush()
    expect(fake.read(blockId)?.status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project('child-correction-1').state).toBe('succeeded')

    ctx.callbacks.onRawData({
      type: 'subagent-finish',
      ref: REF,
      status: 'failed',
      correction: true,
      cause: { reason: 'interrupted', source: 'arbiter', sessionId: 'child-correction-1' }
    })
    await flush()
    expect(fake.read(blockId)?.status).toBe(MessageBlockStatus.FAILED)
    const rec = subagentStateRegistry.get('child-correction-1')
    expect(rec.state).toBe('failed')
    expect(rec.lastEvidence).toMatchObject({ kind: 'cancel_reason', priorState: 'succeeded' })
  })

'''
s = s[:start] + new + s[end:]
p.write_text(s, encoding='utf-8')
print('callbacks test rewritten')
