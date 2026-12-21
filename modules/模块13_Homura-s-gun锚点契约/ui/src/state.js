/**
 * H-10 · Pure UI state machine (no DOM, no data derivation).
 *
 * The state only records *what the human is looking at*: active view, semantic
 * zoom level, selected node and the drill-down trail.  It never folds, hashes,
 * derives roots/states or builds meaning — those fields are copied verbatim
 * from the H-09 snapshot by `scene.js`.
 */

export const VIEW_KINDS = [
  "constellation",
  "task",
  "evidence",
  "time",
  "responsibility",
];

export const VIEW_META = [
  { kind: "constellation", label: "星座", hint: "簇=星团 · 锚点=宝石" },
  { kind: "task", label: "任务", hint: "范围 DAG / roll-up" },
  { kind: "evidence", label: "证据", hint: "锚点—证据连线 · 虚线=缺失/过期" },
  { kind: "time", label: "时间", hint: "时间轴 + 回滚纪元" },
  { kind: "responsibility", label: "责任", hint: "owner/authority 分组 · 冲突高亮" },
];

export const ZOOM_LEVELS = ["far", "mid", "near"];

export const ZOOM_META = [
  { level: "far", label: "远", hint: "簇 / 星团" },
  { level: "mid", label: "中", hint: "热锚点 / 异常" },
  { level: "near", label: "近", hint: "单宝石 + 卡 + 证明" },
];

export const DEFAULT_VIEW = "constellation";
export const DEFAULT_ZOOM = "far";

function assertView(kind) {
  if (!VIEW_KINDS.includes(kind)) {
    throw new Error(`unknown view '${kind}'; allowed=${VIEW_KINDS.join(",")}`);
  }
  return kind;
}

function assertZoom(level) {
  if (!ZOOM_LEVELS.includes(level)) {
    throw new Error(`unknown zoom '${level}'; allowed=${ZOOM_LEVELS.join(",")}`);
  }
  return level;
}

export function createUiState(init = {}) {
  return {
    view: assertView(init.view ?? DEFAULT_VIEW),
    zoom: assertZoom(init.zoom ?? DEFAULT_ZOOM),
    selectedId: init.selectedId ?? null,
    trail: Array.isArray(init.trail) ? init.trail.slice() : [],
  };
}

export function setView(state, kind) {
  assertView(kind);
  return { ...state, view: kind, selectedId: null, trail: [] };
}

export function setZoom(state, level) {
  assertZoom(level);
  return { ...state, zoom: level };
}

export function depthForZoom(level) {
  assertZoom(level);
  return ZOOM_LEVELS.indexOf(level);
}

export function zoomForDepth(depth) {
  if (![0, 1, 2].includes(depth)) {
    throw new Error(`unknown depth '${depth}'; allowed=0,1,2`);
  }
  return ZOOM_LEVELS[depth];
}

/** Move one step towards `step` (+1 in / -1 out); clamps at both ends. */
export function zoomBy(state, step) {
  const index = ZOOM_LEVELS.indexOf(state.zoom);
  const next = Math.max(0, Math.min(ZOOM_LEVELS.length - 1, index + step));
  return { ...state, zoom: ZOOM_LEVELS[next] };
}

function topLevelNode(node) {
  const kind = node?.kind;
  return (
    kind === "cluster" ||
    kind === "owner" ||
    kind === "scope" ||
    kind === "rollback_epoch"
  );
}

/**
 * Click-to-drill: cluster/owner/scope -> expand members (mid), any member ->
 * near (single gem + card + proof).  Labels are kept for the breadcrumb only.
 */
export function drillDown(state, node) {
  if (!node || typeof node.id !== "string" || !node.id) {
    throw new Error("drillDown requires a node with an id");
  }
  const entry = { id: node.id, label: node.label ?? node.id, kind: node.kind ?? "node" };
  const trail = [...state.trail, entry];
  const zoom = topLevelNode(node) ? "mid" : "near";
  return { ...state, selectedId: node.id, trail, zoom };
}

export function selectNode(state, nodeId) {
  if (typeof nodeId !== "string" && nodeId !== null) {
    throw new Error("selectNode requires a string id or null");
  }
  return { ...state, selectedId: nodeId };
}

export function goBack(state) {
  if (!state.trail.length) {
    return { ...state, selectedId: null, zoom: "far" };
  }
  const trail = state.trail.slice(0, -1);
  const depth = Math.min(trail.length, 2);
  return {
    ...state,
    trail,
    selectedId: trail.length ? trail[trail.length - 1].id : null,
    zoom: ZOOM_LEVELS[depth],
  };
}

export function breadcrumb(state) {
  return state.trail.map((entry) => ({ id: entry.id, label: entry.label, kind: entry.kind }));
}
