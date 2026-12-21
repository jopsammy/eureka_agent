p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeIso.tsx'
s = open(p, encoding='utf-8').read()
s = s.replace('    const leftSide = false\n', '')
s = s.replace(
    "        <Label\n            $left={leftSide}\n            $width={node.depth === 1 ? 120 : 168}\n            $terminated={node.terminated}",
    "        <Label\n            $leftOffset={point.labelX - point.x}\n            $topOffset={point.labelY - point.y}\n            $width={point.labelWidth}\n            $terminated={node.terminated}",
)
s = s.replace(
    "const Label = styled.div<{ $left: boolean; $width: number; $terminated: boolean }>`",
    "const Label = styled.div<{ $leftOffset: number; $topOffset: number; $width: number; $terminated: boolean }>`",
)
s = s.replace(
    "  top: -13px;\n  ${(p) => (p.$left ? 'right: 18px;' : 'left: 18px;')}\n  width: ${(p) => p.$width}px;",
    "  top: ${(p) => p.$topOffset}px;\n  left: ${(p) => p.$leftOffset}px;\n  width: ${(p) => p.$width}px;",
)
s = s.replace(
    "  text-align: ${(p) => (p.$left ? 'right' : 'left')};",
    "  text-align: left;",
)
open(p, 'w', encoding='utf-8').write(s)
print('component labels patched')
