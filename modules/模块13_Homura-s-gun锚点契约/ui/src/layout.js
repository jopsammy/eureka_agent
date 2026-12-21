/**
 * H-10 · Deterministic, dependency-free layout.
 *
 * Layout is presentation only: it places the nodes the H-09 projection already
 * returned.  It does not add/remove nodes, merge clusters or reinterpret edges.
 * Top-level objects (cluster/scope/owner/rollback epoch) sit on one ellipse;
 * member objects orbit the object that already owns them in the graph.
 */

export const TOP_LEVEL_KINDS = new Set([
  "cluster",
  "scope",
  "owner",
  "rollback_epoch",
]);

export function isTopLevel(node) {
  return TOP_LEVEL_KINDS.has(node?.kind);
}

function clamp(value, low, high) {
  return Math.max(low, Math.min(high, value));
}

function ellipsePoint(cx, cy, rx, ry, index, total) {
  if (total <= 1) return { x: cx, y: cy };
  const angle = -Math.PI / 2 + (index * 2 * Math.PI) / total;
  return { x: cx + rx * Math.cos(angle), y: cy + ry * Math.sin(angle) };
}

function parentMap(edges, nodeIds, topIds) {
  const parent = new Map();
  for (const edge of edges) {
    if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) continue;
    if (edge.kind === "part_of" && topIds.has(edge.target) && !parent.has(edge.source)) {
      parent.set(edge.source, edge.target);
    }
  }
  // Evidence gems orbit their anchor; a rollback edge's target orbits the
  // rollback epoch when the target is an unresolved anchor reference.  These
  // never override an existing membership (top-level owner stays authoritative).
  for (const edge of edges) {
    if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) continue;
    if (topIds.has(edge.target)) continue;
    if (parent.has(edge.target)) continue;
    if (edge.kind === "evidences" || edge.kind === "rollback") {
      parent.set(edge.target, edge.source);
    }
  }
  return parent;
}

/**
 * @param {object} graph  H-09 ViewGraph.to_dict()
 * @param {Array}  nodes  nodes to place (already filtered by the zoom scene)
 * @param {{width?:number,height?:number,padding?:number}} options
 * @returns {Map<string,{x:number,y:number}>}
 */
export function layoutGraph(graph, nodes, options = {}) {
  const width = Math.max(320, Number(options.width) || 1000);
  const height = Math.max(240, Number(options.height) || 620);
  const padding = Math.max(24, Number(options.padding) || 56);
  const cx = width / 2;
  const cy = height / 2;
  const positions = new Map();

  const nodeIds = new Set(nodes.map((node) => node.id));
  const tops = nodes.filter(isTopLevel);
  const topIds = new Set(tops.map((node) => node.id));
  const rx = Math.max(60, width / 2 - padding - 30);
  const ry = Math.max(50, height / 2 - padding - 20);

  tops.forEach((node, index) => {
    const point = ellipsePoint(cx, cy, rx, ry, index, tops.length);
    positions.set(node.id, {
      x: clamp(point.x, padding, width - padding),
      y: clamp(point.y, padding, height - padding),
    });
  });

  const parent = parentMap(graph.edges ?? [], nodeIds, topIds);
  const children = nodes.filter((node) => !isTopLevel(node));
  const siblings = new Map();
  for (const child of children) {
    const key = parent.get(child.id) ?? "__free__";
    if (!siblings.has(key)) siblings.set(key, []);
    siblings.get(key).push(child.id);
  }
  const siblingIndex = new Map();
  for (const ids of siblings.values()) {
    ids.forEach((id, index) => siblingIndex.set(id, { index, total: ids.length }));
  }

  // Place in dependency order; bounded by node count (never an unbounded loop).
  const unplaced = new Set(children.map((node) => node.id));
  for (let round = 0; round < children.length + 1 && unplaced.size; round += 1) {
    let placedThisRound = 0;
    for (const id of [...unplaced]) {
      const parentId = parent.get(id);
      if (parentId && !positions.has(parentId)) continue;
      const { index, total } = siblingIndex.get(id) ?? { index: 0, total: 1 };
      if (parentId) {
        const origin = positions.get(parentId);
        const radius = 64 + 26 * Math.floor(index / 8);
        const angle = -Math.PI / 2 + (index * 2 * Math.PI) / Math.max(1, Math.min(total, 8));
        positions.set(id, {
          x: clamp(origin.x + radius * Math.cos(angle), padding, width - padding),
          y: clamp(origin.y + radius * Math.sin(angle), padding, height - padding),
        });
      } else {
        const point = ellipsePoint(cx, cy, width * 0.44, height * 0.42, index, total);
        positions.set(id, {
          x: clamp(point.x, padding, width - padding),
          y: clamp(point.y, padding, height - padding),
        });
      }
      unplaced.delete(id);
      placedThisRound += 1;
    }
    if (!placedThisRound) break;
  }
  for (const id of unplaced) {
    positions.set(id, { x: cx, y: cy });
  }
  return positions;
}
