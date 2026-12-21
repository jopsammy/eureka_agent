p = r'D:\eureka_agent\test_reports\f27\iso_review\index.html'
s = open(p, encoding='utf-8').read()
s = s.replace(
    "  .lbl .t { fill: #e8e4dc; font-size: 10.5px; font-weight: 600; }\n  .lbl .s { fill: #8a857c; font-size: 8.5px; }\n",
    "  .lbl .t { fill: #e8e4dc; font-size: 10.5px; font-weight: 600; }\n  .lbl .s { fill: #8a857c; font-size: 8.5px; }\n  .lbl.left .t, .lbl.left .s { text-anchor: end; }\n  .solver-tag { fill: #8a857c; font-size: 8px; letter-spacing: .14em; }\n",
)
s = s.replace(
    "  const leafGap = 31, depthGap = 47, top = 30, left = 26;",
    "  const leafGap = 31, depthGap = 68, top = 32, left = 28;",
)
s = s.replace(
    "    const sx = left + depth * depthGap + y * 0.045;\n    const sy = top + y - depth * 9;",
    "    const sx = left + depth * depthGap;\n    const sy = top + y - depth * 8;",
)
old = """  function label(n, x, y) {
    const isRoot = !n.parent;
    const w = isRoot ? 146 : (n.depth === 1 ? 104 : 90);
    const h = isRoot ? 34 : 25;
    const lx = x + (isRoot ? 22 : 17);
    const ly = y - (isRoot ? 17 : 12);
    const g = el("g", { class: "lbl" + (isRoot ? " rootlbl" : ""), "data-cluster-node": n.id, "data-cluster-state": n.state, "data-cluster-depth": n.depth });
    g.appendChild(el("rect", { x: lx, y: ly, width: w, height: h, rx: 2, class: "plate" }));
    // connector tick from cube to plate
    g.appendChild(el("path", { d: `M${x + 12} ${y} H${lx}`, class: "tick" }));
    const t = el("text", { x: lx + 7, y: ly + (isRoot ? 14 : 11), class: "t" });
    t.textContent = n.label;
    g.appendChild(t);
    const s = el("text", { x: lx + 7, y: ly + (isRoot ? 27 : 21), class: "s" });
    s.textContent = n.sub;
    g.appendChild(s);
    return g;
  }
"""
new = """  function label(n, x, y) {
    const depth = pos.get(n.id).depth;
    const leftSide = depth === 1;
    const w = leftSide ? 74 : 168;
    const h = 26;
    const lx = leftSide ? x - 19 - w : x + 19;
    const ly = y - 13;
    const g = el("g", {
      class: "lbl" + (leftSide ? " left" : ""),
      "data-cluster-node": n.id,
      "data-cluster-state": n.state,
      "data-cluster-depth": depth
    });
    g.appendChild(el("rect", { x: lx, y: ly, width: w, height: h, rx: 2, class: "plate" }));
    const anchorX = leftSide ? lx + w - 7 : lx + 7;
    g.appendChild(el("path", { d: `M${leftSide ? lx + w : lx} ${y} H${leftSide ? x - 7 : x + 7}`, class: "tick" }));
    const t = el("text", { x: anchorX, y: ly + 11, class: "t" });
    t.textContent = n.label;
    g.appendChild(t);
    const s = el("text", { x: anchorX, y: ly + 21, class: "s" });
    s.textContent = n.sub;
    g.appendChild(s);
    return g;
  }
"""
assert old in s
s = s.replace(old, new)
old2 = """  // root label last (above)
  const rootLab = label(root, rp.x + 7, rp.y);
  rootLab.addEventListener("mouseenter", (ev) => showTip(ev, root));
  rootLab.addEventListener("mousemove", moveTip);
  rootLab.addEventListener("mouseleave", hideTip);
  nodeLayer.appendChild(rootLab);
"""
new2 = """  // root: solver tag above the core; no label plate competing with branches
  const solverTag = el("text", { x: rp.x - 18, y: rp.y - 34, class: "solver-tag" });
  solverTag.textContent = "SOLVER / 主会话";
  nodeLayer.appendChild(solverTag);
"""
assert old2 in s
s = s.replace(old2, new2)
s = s.replace(
    '    g.setAttribute("data-cluster-node", n.id);\n    g.setAttribute("data-cluster-state", n.state);\n    g.setAttribute("data-cluster-depth", p.depth);\n',
    '    g.setAttribute("data-cluster-state", n.state);\n    g.setAttribute("data-cluster-depth", p.depth);\n',
)
open(p, 'w', encoding='utf-8').write(s)
print('updated')
