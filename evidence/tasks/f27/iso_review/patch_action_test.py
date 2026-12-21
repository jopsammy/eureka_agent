p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\__tests__\useClusterTreeActions.test.tsx'
s = open(p, encoding='utf-8').read()
s = s.replace(
    "import { useClusterTreeActions } from '../useClusterTreeActions'",
    "import { projectSubagentState, subagentStateRegistry } from '@renderer/services/subagent/subagentState'\n\nimport { useClusterTreeActions } from '../useClusterTreeActions'",
)
add = """
  it('A+C：主进程终止失败收据 → registry 纠正为 failed（非显示层覆盖）', async () => {
    const child = 'child-correct-a'
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    expect(projectSubagentState(child).state).toBe('running')
    const { result } = renderHook(() => useClusterTreeActions('session-main'))
    const terminated = await result.current.terminateNode(child, 'node')
    expect(terminated.ok).toBe(true)
    expect(terminated.state).toBe('failed')
    expect(projectSubagentState(child).state).toBe('failed')
  })
"""
marker = "  it('RED 反事实（actor 随行）"
assert marker in s
s = s.replace(marker, add + "\n" + marker)
open(p, 'w', encoding='utf-8').write(s)
print('test added')
