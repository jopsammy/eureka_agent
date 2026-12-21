p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeIso.tsx'
s = open(p, encoding='utf-8').read()
s = s.replace("            data-left={leftSide ? 'true' : 'false'}\n", '')
open(p, 'w', encoding='utf-8').write(s)

p2 = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\clusterIso.ts'
s2 = open(p2, encoding='utf-8').read()
s2 = s2.replace("  const nodes: ClusterIsoPoint[] = ordered.map((id) => {", "  const placed: ClusterIsoPoint[] = []\n  const nodes: ClusterIsoPoint[] = ordered.map((id) => {")
s2 = s2.replace("      return { ...point, labelX: point.x, labelY: point.y, labelWidth: 0 }", "      const rootNode = { ...point, labelX: point.x, labelY: point.y, labelWidth: 0 }\n      placed.push(rootNode)\n      return rootNode")
s2 = s2.replace("      if (nodes.some((node) => node.labelWidth > 0 && overlaps(box, { x: node.labelX, y: node.labelY, w: node.labelWidth, h: ISO_LABEL_HEIGHT }))) continue", "      if (placed.some((node) => node.labelWidth > 0 && overlaps(box, { x: node.labelX, y: node.labelY, w: node.labelWidth, h: ISO_LABEL_HEIGHT }))) continue")
s2 = s2.replace("          nodes.some((node) => node.labelWidth > 0 && overlaps(box, { x: node.labelX, y: node.labelY, w: node.labelWidth, h: ISO_LABEL_HEIGHT }))", "          placed.some((node) => node.labelWidth > 0 && overlaps(box, { x: node.labelX, y: node.labelY, w: node.labelWidth, h: ISO_LABEL_HEIGHT }))")
s2 = s2.replace("    return { ...point, labelX, labelY, labelWidth }", "    const placedNode = { ...point, labelX, labelY, labelWidth }\n    placed.push(placedNode)\n    return placedNode")
open(p2, 'w', encoding='utf-8').write(s2)
print('fixed tdz')
