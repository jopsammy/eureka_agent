p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\clusterIso.ts'
s = open(p, encoding='utf-8').read()
s = s.replace('export const DEFAULT_ISO_LEAF_GAP = 38', 'export const DEFAULT_ISO_LEAF_GAP = 44')
s = s.replace('export const DEFAULT_ISO_LEFT_LABEL_WIDTH = 120', 'export const DEFAULT_ISO_LEFT_LABEL_WIDTH = 88')
s = s.replace('export const ISO_LABEL_HEIGHT = 30', 'export const ISO_LABEL_HEIGHT = 40')
s = s.replace("    const y = id === vm.rootId ? 0 : (tidyY.get(id) ?? 0)", "    const y = id === vm.rootId ? -34 : (tidyY.get(id) ?? 0)")
open(p, 'w', encoding='utf-8').write(s)

p2 = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeIso.tsx'
s2 = open(p2, encoding='utf-8').read()
s2 = s2.replace('        <HeaderSub>SOLVER FIELD / 等轴测</HeaderSub>', '        <HeaderSub>SOLVER FIELD · 主会话根 / 等轴测</HeaderSub>')
s2 = s2.replace("        {isRoot ? <SolverTag>SOLVER / 主会话</SolverTag> : null}\n", '')
s2 = s2.replace("              {node.role !== 'unknown' ? <RoleTag>{node.role}</RoleTag> : null}", "              {node.role !== 'unknown' && node.depth > 1 ? <RoleTag>{node.role}</RoleTag> : null}")
s2 = s2.replace("const SolverTag = styled.span`\n  position: absolute;\n  left: -28px;\n  top: -44px;\n  color: #8a857c;\n  font-size: 8px;\n  letter-spacing: 0.12em;\n  white-space: nowrap;\n`\n\n", '')
open(p2, 'w', encoding='utf-8').write(s2)
print('patched labels/root')
