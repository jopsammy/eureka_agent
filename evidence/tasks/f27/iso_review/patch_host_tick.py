p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeTrigger.tsx'
s = open(p, encoding='utf-8').read()
old = """  const { delegatedSessions } = useDelegatedSessions(agentId)
  const actions = useClusterTreeActions(rootSessionId ?? '')
"""
new = """  const { delegatedSessions } = useDelegatedSessions(agentId)
  const actions = useClusterTreeActions(rootSessionId ?? '')
  // f27 A+C（2026-10-21）：动作收据纠正 registry 后触发 VM 重建（不再依赖偶发事件）。
  const [stateTick, setStateTick] = useState(0)
  useEffect(() => subscribeSubagentState(() => setStateTick((v) => v + 1)), [])
"""
assert old in s
s = s.replace(old, new)
s = s.replace('  }, [delegatedSessions, rootSessionId])', '  }, [delegatedSessions, rootSessionId, stateTick])')
open(p, 'w', encoding='utf-8').write(s)
print('host patched')
