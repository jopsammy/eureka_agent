p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeIso.tsx'
s = open(p, encoding='utf-8').read()
s = s.replace(
    "import { layoutClusterIso, type ClusterIsoLayout, type ClusterIsoPoint } from '@renderer/services/subagent/clusterIso'",
    "import { layoutClusterIso, type ClusterIsoPoint } from '@renderer/services/subagent/clusterIso'",
)
s = s.replace('  const half = size / 2\n', '')
s = s.replace('            state: node.state\n', '            bucket: bucketOfState(node.state)\n')
s = s.replace(
    "data-cluster-rail-state={rail.state} className={rail.state === 'terminated' ? 'dead' : rail.state === 'running' ? 'hot' : ''}",
    "data-cluster-rail-state={rail.bucket} className={rail.bucket === 'terminated' ? 'dead' : rail.bucket === 'running' ? 'hot' : ''}",
)
open(p, 'w', encoding='utf-8').write(s)

p2 = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreePanel.tsx'
s2 = open(p2, encoding='utf-8').read()
s2 = s2.replace(
    '  return <ClusterTreeIso vm={vm} layout={layout} actions={actions} onNavigate={handleActivate} />',
    '  const handleNavigate = useCallback(\n'
    '    (id: string) => {\n'
    '      const node = vm.nodes[id]\n'
    '      if (node) handleActivate(node)\n'
    '    },\n'
    '    [handleActivate, vm.nodes]\n'
    '  )\n\n'
    '  return <ClusterTreeIso vm={vm} layout={layout} actions={actions} onNavigate={handleNavigate} />',
)
open(p2, 'w', encoding='utf-8').write(s2)
print('fixed')
