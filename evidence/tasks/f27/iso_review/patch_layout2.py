p = r'D:\eureka_agent\test_reports\f27\iso_review\index.html'
s = open(p, encoding='utf-8').read()
s = s.replace(
    "  const leafGap = 31, depthGap = 68, top = 32, left = 28;",
    "  const leafGap = 31, depthGap = 68, top = 64, left = 28;",
)
s = s.replace(
    "  place(root);\n  const maxDepth",
    "  place(root);\n  pos.get(root.id).y = 0; // solver apex: root sits above the fan, never over a branch label\n  const maxDepth",
)
s = s.replace(
    '  const solver = el("g", { "data-cluster-solver": "true" });',
    '  const solver = el("g", { "data-cluster-solver": "true", "data-cluster-node": root.id, "data-cluster-state": root.state, "data-cluster-depth": 0 });',
)
s = s.replace(
    '  const solverTag = el("text", { x: rp.x - 18, y: rp.y - 34, class: "solver-tag" });\n  solverTag.textContent = "SOLVER / 主会话";',
    '  const solverTag = el("text", { x: 6, y: 44, class: "solver-tag" });\n  solverTag.textContent = "SOLVER / 主会话";',
)
open(p, 'w', encoding='utf-8').write(s)
print('updated2')
