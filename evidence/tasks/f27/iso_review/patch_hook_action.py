p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\useClusterTreeActions.ts'
s = open(p, encoding='utf-8').read()
old = """      assertActorSessionId(actorSessionId)
      return resolveStreamApi().clusterTerminateNode(id, scope, actorSessionId)
"""
new = """      assertActorSessionId(actorSessionId)
      const result = await resolveStreamApi().clusterTerminateNode(id, scope, actorSessionId)
      // A+C（2026-10-21）：主进程已确证失败/取消 = 动作收据；经状态机合法路径纠正投影，
      // 防止桥 idle 先结算 succeeded 后 f27 把「被终止」显示成「已完成」。
      if (result.ok && (result.state === 'failed' || result.state === 'cancelled')) {
        subagentStateRegistry.reconcileTerminalFromAction(id, 'human_aborted')
      }
      return result
"""
assert old in s
s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('hook patched')
