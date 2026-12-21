/**
 * H-10 · Browser entry.  Loads the exported snapshot once and renders the
 * current view/zoom/selection.  No business semantics live here.
 */

import {
  createUiState,
  drillDown,
  goBack,
  setView,
  setZoom,
  zoomBy,
  VIEW_KINDS,
} from "./state.js";
import { buildSceneSafe } from "./scene.js";
import {
  renderBack,
  renderBadge,
  renderBreadcrumb,
  renderBudget,
  renderDetail,
  renderEmpty,
  renderLegend,
  renderPush,
  renderStage,
  renderStatus,
  renderTabs,
  renderViewError,
  renderZoom,
} from "./dom.js";

const elements = {
  tabs: document.querySelector("#view-tabs"),
  zoomControls: document.querySelector("#zoom-controls"),
  back: document.querySelector("#back-button"),
  push: document.querySelector("#push-banner"),
  breadcrumb: document.querySelector("#breadcrumb"),
  status: document.querySelector("#status-line"),
  viewError: document.querySelector("#view-error"),
  stage: document.querySelector("#stage"),
  svg: document.querySelector("#edge-layer"),
  emptyInline: document.querySelector("#stage-empty"),
  empty: document.querySelector("#empty-state"),
  budget: document.querySelector("#budget-note"),
  badge: document.querySelector("#critical-badge"),
  legend: document.querySelector("#legend"),
  detail: {
    title: document.querySelector("#detail-title"),
    kind: document.querySelector("#detail-kind"),
    state: document.querySelector("#detail-state"),
    claim: document.querySelector("#detail-claim"),
    evidence: document.querySelector("#detail-evidence"),
    root: document.querySelector("#detail-root"),
    labels: document.querySelector("#detail-labels"),
    members: document.querySelector("#detail-members"),
    meaning: document.querySelector("#detail-meaning"),
    action: document.querySelector("#detail-action"),
    hint: document.querySelector("#detail-hint"),
  },
};

let snapshot = null;
let state = createUiState();
let raf = 0;

function nodeById(view, nodeId) {
  const graph = snapshot?.views?.[view];
  const nodes = Array.isArray(graph?.nodes) ? graph.nodes : [];
  return nodes.find((node) => node.id === nodeId) ?? null;
}

function showLoadError(message) {
  elements.empty.hidden = false;
  elements.empty.textContent = message;
  elements.status.textContent = "snapshot 未加载";
}

function render() {
  if (!snapshot) return;
  const rect = elements.stage.getBoundingClientRect();
  const width = Math.max(640, Math.round(rect.width || 1000));
  const height = Math.max(420, Math.round(rect.height || 620));
  const scene = buildSceneSafe(snapshot, state, { width, height });

  renderTabs(elements.tabs, scene.tabs, (kind) => {
    state = setView(state, kind);
    render();
  });
  renderZoom(elements.zoomControls, state.zoom, (level) => {
    state = setZoom(state, level);
    render();
  });
  renderBack(elements.back, state.trail.length > 0 || state.selectedId !== null);
  renderBreadcrumb(elements.breadcrumb, scene.breadcrumb, () => {
    state = { ...state, selectedId: null, trail: [], zoom: "far" };
    render();
  });
  renderPush(elements.push, scene.push, (key) => {
    const target = state.view === "constellation" ? state : setView(state, "constellation");
    const node = nodeById(target.view, `cluster:${key}`);
    state = node ? drillDown(target, node) : target;
    render();
  });
  renderStage(elements.svg, elements.stage, scene, (nodeId) => {
    const node = nodeById(state.view, nodeId);
    if (node) state = drillDown(state, node);
    render();
  });
  renderViewError(elements.viewError, scene.error ?? null);
  renderDetail(elements.detail, scene.detail);
  renderBadge(elements.badge, scene);
  renderBudget(elements.budget, scene.budget);
  renderStatus(elements.status, scene);
  renderEmpty(elements.empty, scene.empty);
  elements.emptyInline.hidden = true;
}

function rerenderSoon() {
  cancelAnimationFrame(raf);
  raf = requestAnimationFrame(render);
}

elements.back.addEventListener("click", () => {
  state = goBack(state);
  render();
});

window.addEventListener("resize", rerenderSoon);
window.addEventListener("keydown", (event) => {
  if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) return;
  const index = Number(event.key) - 1;
  if (index >= 0 && index < VIEW_KINDS.length) {
    state = setView(state, VIEW_KINDS[index]);
    render();
    return;
  }
  if (event.key === "+" || event.key === "=") {
    state = zoomBy(state, 1);
    render();
  } else if (event.key === "-" || event.key === "_") {
    state = zoomBy(state, -1);
    render();
  } else if (event.key === "Escape") {
    state = goBack(state);
    render();
  } else if (event.key === "0") {
    state = { ...state, selectedId: null, trail: [], zoom: "far" };
    render();
  }
});

async function load() {
  renderLegend(elements.legend);
  try {
    const response = await fetch("./data/snapshot.json", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    snapshot = await response.json();
    render();
  } catch (error) {
    showLoadError(`无法读取 data/snapshot.json（${error.message}）。请用本地静态服务器打开，见 README。`);
  }
}

load();
