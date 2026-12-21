/**
 * H-10 · Pure scene builder (UI consumes the H-09 projection verbatim).
 *
 * `buildScene` never folds, hashes, re-clusters or generates meaning/action.
 * It reads `snapshot.views[kind]` (ViewGraph.to_dict) and `snapshot.push`
 * (PushCard.to_dict) as-is and decides only *what is visible at this zoom*.
 */

import { VIEW_META, ZOOM_META, breadcrumb, depthForZoom } from "./state.js";
import { isTopLevel, layoutGraph } from "./layout.js";

export const COLOR_HEX = {
  ok: "#4ade80",
  warn: "#fbbf24",
  critical: "#f87171",
  unknown: "#94a3b8",
};

export const KIND_LABEL = {
  cluster: "星团",
  anchor: "宝石",
  owner: "责任域",
  scope: "范围",
  evidence: "证据",
  evidence_missing: "缺失证据",
  rollback_epoch: "回滚纪元",
  anchor_ref: "未解析锚点",
};

const VIEW_LABELS = Object.fromEntries(VIEW_META.map((item) => [item.kind, item.label]));
const ZOOM_LABELS = Object.fromEntries(ZOOM_META.map((item) => [item.level, item.label]));

/**
 * Badge values for the error/unknown state.  A missing or broken view is
 * "undecidable", not "0 critical / 0 conflict / 0 rollback".
 */
export function badgeValues(scene) {
  const unknown = scene?.error != null || scene?.budget?.unknown === true;
  const show = (value) =>
    unknown || value === null || value === undefined ? "—" : String(value);
  return {
    unknown,
    critical: show(scene?.budget?.criticalCount),
    conflict: show(scene?.budget?.conflictCount),
    rollback: show(scene?.budget?.rollbackCount),
    views: Number.isFinite(scene?.tabs?.length) ? String(scene.tabs.length) : "—",
  };
}

/**
 * Budget/omitted line.  Unknown budget must never render the "all expanded"
 * pseudo-success message.
 */
export function budgetLabel(budget) {
  if (!budget || budget.unknown === true || budget.budget === null || budget.omitted === null) {
    return "预算 — · 已省略 — · 不可判定";
  }
  const parts = [
    `预算 ${budget.budget}`,
    `已省略 ${budget.omitted}`,
    budget.text || "全部对象已展开",
  ];
  return parts.filter(Boolean).join(" · ");
}

export function getViewGraph(snapshot, state) {
  const graph = snapshot?.views?.[state.view];
  if (!graph) {
    throw new Error(`snapshot has no view '${state.view}'`);
  }
  return graph;
}

export function isConflictNode(node) {
  const labels = node.labels ?? [];
  if (node.attributes?.conflict === true) return true;
  if (labels.includes("conflict")) return true;
  return String(node.state?.S ?? "").startsWith("conflict");
}

export function isRollbackNode(node) {
  return (
    node.kind === "rollback_epoch" ||
    node.kind === "anchor_ref" ||
    (node.labels ?? []).includes("rollback")
  );
}

function isAnomalous(node) {
  return (
    node.pulse === true ||
    node.color === "critical" ||
    isConflictNode(node) ||
    isRollbackNode(node)
  );
}

function focusIdFor(graph, state, depth) {
  if (state.selectedId) return state.selectedId;
  if (depth < 2) return null;
  const nodes = graph.nodes ?? [];
  const anchor = nodes.find((node) => node.kind === "anchor");
  return (anchor ?? nodes[0])?.id ?? null;
}

/**
 * Zoom visibility is presentation filtering over an already-projected graph.
 * far  -> top-level objects (clusters / scopes / owners / epochs)
 * mid  -> top-level + hot/anomalous/conflict/rollback members
 * near -> one focused gem + its direct graph neighbours + its card
 */
export function visibleNodes(graph, zoom, selectedId = null) {
  const depth = depthForZoom(zoom);
  const nodes = graph.nodes ?? [];
  const ids = new Set(nodes.map((node) => node.id));
  let keep;
  if (depth === 0) {
    keep = new Set(nodes.filter(isTopLevel).map((node) => node.id));
  } else if (depth === 1) {
    keep = new Set(
      nodes.filter((node) => isTopLevel(node) || isAnomalous(node)).map((node) => node.id)
    );
  } else {
    const focusId = focusIdFor(graph, { selectedId }, depth);
    keep = new Set(focusId ? [focusId] : []);
    for (const edge of graph.edges ?? []) {
      if (!ids.has(edge.source) || !ids.has(edge.target)) continue;
      if (edge.source === focusId) keep.add(edge.target);
      if (edge.target === focusId) keep.add(edge.source);
    }
  }
  if (selectedId && ids.has(selectedId)) {
    keep.add(selectedId);
    // Expanding a selected object is presentation, not re-derivation: the
    // members/neighbours are the edges H-09 already returned.
    if (depth === 1) {
      for (const edge of graph.edges ?? []) {
        if (!ids.has(edge.source) || !ids.has(edge.target)) continue;
        if (edge.source === selectedId) keep.add(edge.target);
        if (edge.target === selectedId) keep.add(edge.source);
      }
    }
  }
  return nodes.filter((node) => keep.has(node.id));
}

export function visibleEdges(graph, nodeIds) {
  return (graph.edges ?? []).filter(
    (edge) => nodeIds.has(edge.source) && nodeIds.has(edge.target)
  );
}

function tabsFor(snapshot, state) {
  return VIEW_META.map((meta) => {
    const graph = snapshot?.views?.[meta.kind];
    return {
      kind: meta.kind,
      label: meta.label,
      hint: meta.hint,
      active: meta.kind === state.view,
      nodeCount: graph?.node_count ?? null,
      omitted: graph?.omitted ?? null,
    };
  });
}

function presentNode(node, position, selectedId) {
  const labels = node.labels ?? [];
  const impact = Number.isFinite(Number(node.impact)) ? Number(node.impact) : 1;
  const brightness =
    node.brightness === null || node.brightness === undefined
      ? 0.55
      : Math.max(0, Math.min(1, Number(node.brightness)));
  const conflict = isConflictNode(node);
  const rollback = isRollbackNode(node);
  return {
    id: node.id,
    kind: node.kind,
    kindLabel: KIND_LABEL[node.kind] ?? node.kind,
    label: node.label,
    labels,
    state: node.state ?? null,
    owner: node.owner ?? null,
    timestamp: node.timestamp ?? null,
    x: position.x,
    y: position.y,
    r: 7 + Math.min(impact, 12) * 1.7,
    fill: COLOR_HEX[node.color] ?? COLOR_HEX.unknown,
    opacity: 0.35 + 0.65 * brightness,
    pulse: node.pulse === true,
    conflict,
    rollback,
    critical: node.attributes?.critical === true,
    selected: node.id === selectedId,
    proof: {
      claim: node.proof?.claim ?? null,
      evidence: [...(node.proof?.evidence ?? [])],
      root: node.proof?.root ?? null,
    },
  };
}

function memberLabels(graph, nodeId) {
  const byId = new Map((graph.nodes ?? []).map((node) => [node.id, node]));
  const members = [];
  for (const edge of graph.edges ?? []) {
    if (edge.kind !== "part_of") continue;
    if (edge.target !== nodeId) continue;
    const member = byId.get(edge.source);
    if (member) members.push({ id: member.id, label: member.label, kind: member.kind });
  }
  return members;
}

function pushItemFor(snapshot, node) {
  const items = snapshot?.push?.items ?? [];
  return items.find((item) => item.key === node.label) ?? null;
}

function detailFor(snapshot, graph, nodeId) {
  if (!nodeId) return null;
  const node = (graph.nodes ?? []).find((item) => item.id === nodeId);
  if (!node) return null;
  const item = node.kind === "cluster" ? pushItemFor(snapshot, node) : null;
  return {
    id: node.id,
    kind: node.kind,
    kindLabel: KIND_LABEL[node.kind] ?? node.kind,
    label: node.label,
    state: node.state ?? null,
    labels: [...(node.labels ?? [])],
    owner: node.owner ?? null,
    timestamp: node.timestamp ?? null,
    attributes: { ...(node.attributes ?? {}) },
    claim: node.proof?.claim ?? null,
    evidence: [...(node.proof?.evidence ?? [])],
    root: node.proof?.root ?? null,
    members: memberLabels(graph, node.id),
    conflict: isConflictNode(node),
    rollback: isRollbackNode(node),
    meaning: item?.meaning ?? null,
    action: item?.action ?? null,
  };
}

function pushSummary(snapshot) {
  const push = snapshot?.push;
  if (!push) return null;
  return {
    boundary: push.boundary,
    status: push.status,
    ok: push.ok,
    note: push.note,
    meaning: push.meaning,
    action: push.action,
    root: push.root,
    remaining: push.remaining,
    lineCount: push.line_count,
    overExpected: push.over_expected,
    overReason: push.over_reason,
    items: (push.items ?? []).map((item) => ({
      key: item.key,
      condition: item.condition,
      critical: item.critical,
      hot: item.hot,
      meaning: item.meaning,
      action: item.action,
    })),
  };
}

/**
 * @param {object} snapshot  ui/data/snapshot.json
 * @param {object} state     createUiState() / setView() / drillDown() result
 * @param {{width?:number,height?:number}} options
 */
function sceneSize(options) {
  return {
    width: Math.max(320, Number(options.width) || 1000),
    height: Math.max(240, Number(options.height) || 620),
  };
}

function errorScene(snapshot, state, kind, detail, options) {
  const { width, height } = sceneSize(options);
  const view = state?.view ?? "unknown";
  const zoom = state?.zoom ?? "far";
  let depth = 0;
  try {
    depth = depthForZoom(zoom);
  } catch {
    depth = 0;
  }
  const message =
    kind === "view_missing"
      ? `视图不可用：${view}`
      : `视图不可用：${view}（视图数据结构异常）`;
  return {
    view,
    zoom,
    depth,
    size: { width, height },
    viewLabel: VIEW_LABELS[view] ?? view,
    zoomLabel: ZOOM_LABELS[zoom] ?? zoom,
    root: null,
    note: "",
    tabs: tabsFor(snapshot, state ?? { view }),
    breadcrumb: Array.isArray(state?.trail) ? breadcrumb(state) : [],
    nodes: [],
    edges: [],
    focusId: null,
    selectedId: null,
    detail: null,
    push: pushSummary(snapshot),
    budget: {
      unknown: true,
      budget: null,
      omitted: null,
      over: null,
      text: "不可判定",
      criticalCount: null,
      conflictCount: null,
      rollbackCount: null,
    },
    empty: { is: false, text: "" },
    statusLine: message,
    error: { kind, view, message, detail: detail ? String(detail) : null },
  };
}

/**
 * UI-safe entry: never throws for a missing/broken view.  It returns an
 * explicit error scene with zero nodes so the renderer can clear the stale
 * canvas and show "视图不可用：<kind>" instead of keeping the previous view.
 */
export function buildSceneSafe(snapshot, state, options = {}) {
  const graph = snapshot?.views?.[state?.view];
  if (!graph) {
    return errorScene(
      snapshot,
      state,
      "view_missing",
      "snapshot.views 中没有该 kind",
      options
    );
  }
  if (!Array.isArray(graph.nodes) || !Array.isArray(graph.edges)) {
    return errorScene(
      snapshot,
      state,
      "view_broken",
      "graph.nodes / graph.edges 不是数组",
      options
    );
  }
  try {
    return buildScene(snapshot, state, options);
  } catch (error) {
    return errorScene(
      snapshot,
      state,
      "view_broken",
      error?.message ?? error,
      options
    );
  }
}

/**
 * @param {object} snapshot  ui/data/snapshot.json
 * @param {object} state     createUiState() / setView() / drillDown() result
 * @param {{width?:number,height?:number}} options
 */
export function buildScene(snapshot, state, options = {}) {
  const graph = getViewGraph(snapshot, state);
  const depth = depthForZoom(state.zoom);
  const { width, height } = sceneSize(options);
  const fullNodes = graph.nodes ?? [];
  const nodes = visibleNodes(graph, state.zoom, state.selectedId);
  const positions = layoutGraph(graph, nodes, { ...options, width, height });
  const sceneNodes = nodes.map((node) =>
    presentNode(node, positions.get(node.id) ?? { x: 0, y: 0 }, state.selectedId)
  );
  const sceneNodeIds = new Set(sceneNodes.map((node) => node.id));
  const edges = visibleEdges(graph, sceneNodeIds).map((edge) => {
    const source = positions.get(edge.source);
    const target = positions.get(edge.target);
    if (!source || !target) return null;
    return {
      id: `${edge.kind}:${edge.source}->${edge.target}`,
      source: edge.source,
      target: edge.target,
      kind: edge.kind,
      dashed: edge.dashed === true,
      highlight:
        edge.kind === "rollback" ||
        edge.attributes?.conflict === true ||
        edge.attributes?.expired === true,
      x1: source.x,
      y1: source.y,
      x2: target.x,
      y2: target.y,
    };
  }).filter(Boolean);

  const focusId = depth === 2 ? focusIdFor(graph, state, depth) : state.selectedId;
  const criticalCount = fullNodes.filter(
    (node) => node.kind === "cluster" && node.attributes?.critical === true
  ).length;
  const conflictCount = fullNodes.filter(isConflictNode).length;
  const rollbackCount = fullNodes.filter(isRollbackNode).length;
  const omitted = Number(graph.omitted) || 0;
  const empty = fullNodes.length === 0;
  const viewLabel = VIEW_LABELS[state.view] ?? state.view;
  const zoomLabel = ZOOM_LABELS[state.zoom] ?? state.zoom;

  return {
    view: state.view,
    zoom: state.zoom,
    depth,
    size: { width, height },
    viewLabel,
    zoomLabel,
    root: graph.root ?? null,
    note: graph.note ?? "",
    tabs: tabsFor(snapshot, state),
    breadcrumb: breadcrumb(state),
    nodes: sceneNodes,
    edges,
    focusId,
    selectedId: state.selectedId,
    detail: detailFor(snapshot, graph, focusId),
    push: pushSummary(snapshot),
    budget: {
      budget: graph.budget,
      omitted,
      over: omitted > 0,
      text: graph.note ?? "",
      criticalCount,
      conflictCount,
      rollbackCount,
    },
    empty: {
      is: empty,
      text: empty ? graph.note || "当前无簇" : "",
    },
    statusLine: `${viewLabel} · ${zoomLabel} · 可见 ${sceneNodes.length}/${fullNodes.length} 节点 · ${edges.length} 边`,
  };
}
