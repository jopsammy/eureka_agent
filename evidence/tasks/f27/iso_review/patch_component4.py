p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\clusterIso.ts'
s = open(p, encoding='utf-8').read()
s = s.replace('export const DEFAULT_ISO_LEAF_GAP = 27', 'export const DEFAULT_ISO_LEAF_GAP = 38')
s = s.replace('export const DEFAULT_ISO_DEPTH_GAP = 68', 'export const DEFAULT_ISO_DEPTH_GAP = 74')
s = s.replace('export const DEFAULT_ISO_LEFT = 28', 'export const DEFAULT_ISO_LEFT = 36')
open(p, 'w', encoding='utf-8').write(s)

p2 = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeIso.tsx'
s2 = open(p2, encoding='utf-8').read()
s2 = s2.replace('    const leftSide = node.depth === 1\n', '    const leftSide = false\n')
s2 = s2.replace(
    '        <Label\n            $left={leftSide}\n            $terminated={node.terminated}',
    '        <Label\n            $left={leftSide}\n            $width={node.depth === 1 ? 120 : 168}\n            $terminated={node.terminated}',
)
s2 = s2.replace(
    'const Label = styled.div<{ $left: boolean; $terminated: boolean }>`',
    'const Label = styled.div<{ $left: boolean; $width: number; $terminated: boolean }>`',
)
s2 = s2.replace(
    "  width: ${(p) => (p.$left ? '74px' : '168px')};",
    '  width: ${(p) => p.$width}px;',
)
open(p2, 'w', encoding='utf-8').write(s2)
print('layout patched')
