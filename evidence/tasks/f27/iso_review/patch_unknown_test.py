from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\messageStreaming\callbacks\__tests__\SubagentBlockPersistIdempotency.test.ts')
s = p.read_text(encoding='utf-8')
add = '''  it('1.1.0: normal finish can settle a restored UNKNOWN block to DONE (unknown is reversible)', async () => {
    const ctx = setup()
    const { subagentStateRegistry } = await import('@renderer/services/subagent/subagentState')
    subagentStateRegistry.clear()
    ctx.callbacks.onRawData({
      ...startEvent(),
      restored: true,
      childSessionId: 'child-unknown-finish',
      parentSessionId: 'parent-1'
    })
    await flush()
    const created = ctx.handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.status).toBe(MessageBlockStatus.UNKNOWN)
    expect(subagentStateRegistry.project('child-unknown-finish').state).toBe('unknown')

    ctx.callbacks.onRawData({ type: 'subagent-finish', ref: REF, status: 'completed' })
    await flush()
    expect(fake.read(created.id)?.status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project('child-unknown-finish').state).toBe('succeeded')
  })

'''
idx = s.index("  it('C")
s = s[:idx] + add + s[idx:]
p.write_text(s, encoding='utf-8')
print('unknown finish test added')
