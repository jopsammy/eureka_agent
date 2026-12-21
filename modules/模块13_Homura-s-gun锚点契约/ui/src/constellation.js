/**
 * Anchor constellation page — DOM adapter (V3 three-lens).
 *
 * The only data source is `./data/real_snapshot.json` (produced by
 * `ui/real_snapshot.py`, schema `hsg-real-snapshot/v3`).  Ring position and
 * every count come from `member.lens` via `real_model.lensOf`; `status` is the
 * only input to that map and declared prose is never consulted for
 * classification.  `state.S` / `clusters` / `views` are not read on the v3
 * path (legacy `stateGroup` remains available for v1/v2 regression tests only).
 *
 * Three lenses on ONE canvas. Every count is derived from `member.lens` on the
 * live scan and is never frozen to a batch timestamp — at the 2026-11-20
 * cut-over the snapshot was global 135 / unclosed 19 / archive 116, and later
 * anchor status changes move those numbers without refusing the refresh.
 *   global   → rings closed + open + unknown + archive band
 *   unclosed → open / unknown rings only
 *   archive  → closed ring + archive band
 * The archive band is an outer band (r > 232), never a fourth ring, and is
 * excluded from ring counts.  Node coordinates are deterministic per member
 * and never move on lens/view change (visibility/emphasis only).
 */

import {
  adaptProkaryonSnapshot,
  assertRealSnapshot,
  claimTypeLabel,
  clusterKeyOfMember,
  clusterOfMember,
  deriveCounts,
  familyOf,
  familyView,
  lensCounts,
  lensOf,
  memberRelations,
  relationEdges,
  relationSummary as declaredRelationSummary,
  sourceRefOf,
  sourceStats,
  sourcesOf,
} from "./real_model.js";

const NS = "http://www.w3.org/2000/svg";
// Default stays the static snapshot; the live bridge is opt-in via
// `?source=prokaryon` and proxied by serve.py.
const SNAPSHOT_URL = "./data/real_snapshot.json";
const PROKARYON_URL = "/api/hsg/snapshot";
const DEMO_RELATIONS_URL = "./data/relations_demo.json";
const URL_PARAMS = new URLSearchParams(window.location.search);
const SOURCE_PARAM = URL_PARAMS.get("source");
const USE_PROKARYON = SOURCE_PARAM === "prokaryon";
const SESSION_PARAM = URL_PARAMS.get("session_id");
const REPO_PARAM = (URL_PARAMS.get("repo") || "").trim();
const HAS_REPO = Boolean(REPO_PARAM);

function withRepoQuery(url) {
  if (!HAS_REPO) return url;
  const separator = url.indexOf("?") >= 0 ? "&" : "?";
  return `${url}${separator}repo=${encodeURIComponent(REPO_PARAM)}`;
}

const REPO_SNAPSHOT_URL = withRepoQuery("/api/snapshot");
const REPO_FILE_URL = "/api/repo-file";
const PRODUCER_CMD = "python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py";
const REFRESH_URL = withRepoQuery("/api/refresh");
const REPO_ROOT_URL = withRepoQuery("/api/hsg/repo-root");
const HOST_PROTOCOL_V = 1;
const CLICK_HIT_RADIUS_PX = 16;

const LENS_LABELS = {
  closed: "已闭合",
  open: "未闭合",
  unknown: "不可判定",
  archived: "归档",
};

const VIEW_KEYS = ["global", "state", "craft", "other"];
const VIEW_LABELS = {
  global: "全局",
  state: "状态锚点",
  craft: "工艺锚点",
  other: "其他锚点",
};
const RING_KEYS = ["closed", "open", "unknown"];
const TRACK_RADIUS = { closed: 104, open: 166, unknown: 232 };
const ARCHIVE_BAND_RADIUS = 262;
const ARCHIVE_BAND_LABEL_RADIUS = 288;
const CORE_RADIUS = 36;
const NODE_RADIUS = 3.2;
const BAND_NODE_RADIUS = 2.4;
const HIT_RADIUS = 10;
const CLUSTER_RADIUS = 16;
// Keep badges clear of member tracks and the archive band. Dense snapshots
// share one scale across these existing-chart orbits.
const CLUSTER_ORBITS = [70, 135, 198, 316];
const CLUSTER_MARKER_GAP = CLUSTER_RADIUS * 2 * Math.SQRT2;
const CLUSTER_LABEL_ZONES = [
  { x: 500, y: 468, halfWidth: 18, halfHeight: 8 },
  { x: 343.25, y: 440.5, halfWidth: 18, halfHeight: 8 },
  { x: 714, y: 473.5, halfWidth: 24, halfHeight: 8 },
  { x: 500, y: 638, halfWidth: 21, halfHeight: 8 },
];
const CLUSTER_LABEL_CLEARANCE = 3;

const LENSES = ["global", "unclosed", "archive"];
const LENS_COUNT_LABELS = {
  global: "全局",
  unclosed: "未闭合",
  archive: "归档",
};
const LENS_VISIBLE = {
  global: ["closed", "open", "unknown", "archived"],
  unclosed: ["open", "unknown"],
  archive: ["closed", "archived"],
};

const PREVIEW_LINES = 18;
const PREVIEW_MAX = 72;

const app = document.getElementById("app");
const svg = document.getElementById("map");
const mapwrap = document.getElementById("mapwrap");
const ringLayer = document.getElementById("ringLayer");
const edgeLayer = document.getElementById("edgeLayer");
const clusterLinkLayer = document.getElementById("clusterLinkLayer");
const expandedLayer = document.getElementById("expandedLayer");
const relationLayer = document.getElementById("relationLayer");
const clusterLayer = document.getElementById("clusterLayer");
const labelLayer = document.getElementById("labelLayer");
const scene = document.getElementById("clusterScene");
const overview = document.getElementById("overview");
const warn = document.getElementById("datawarn");
const tip = document.getElementById("tip");
const srStatus = document.getElementById("srStatus");
const rosterList = document.getElementById("rosterList");
const rosterNote = document.getElementById("rosterNote");
const rosterCount = document.getElementById("rosterCount");
const filterNote = document.getElementById("filterNote");
const emptyFamily = document.getElementById("emptyFamily");
const emptyFamilySub = document.getElementById("emptyFamilySub");
const loading = document.getElementById("loading");
const loadError = document.getElementById("loadError");
const loadErrorMsg = document.getElementById("loadErrorMsg");
const viewsNav = document.getElementById("views");
const statsSheet = document.getElementById("stats");
const statsBody = document.getElementById("statsBody");
const statsBtn = document.getElementById("statsBtn");
const refreshBtn = document.getElementById("refreshBtn");
const refreshLabel = document.getElementById("refreshLabel");
const refreshHint = document.getElementById("refreshHint");
const exitBtn = document.getElementById("exitBtn");
const focusBadge = document.getElementById("focusBadge");
const relationDemoBadge = document.getElementById("relationDemoBadge");
const sourceBadge = document.getElementById("sourceBadge");
const edgeDemoHint = document.getElementById("edgeDemoHint");

app.dataset.clickHitRadius = String(CLICK_HIT_RADIUS_PX);

let D = null;
let claims = [];
let claimById = {};
let counts = null;
let currentLens = "global";
let currentView = "global";
let lastTrigger = null;
let eventsBound = false;
let hostBound = false;
let firstRender = true;
let subjectToClaim = {};
let hoverClaimId = "";
let demoRelationData = { demo: false, relations: [], rejected: [], note: "" };
let sourceMode = USE_PROKARYON ? "prokaryon" : "static";
let sourceNotice = null;

const claimEls = {};
const claimXY = {};
const rowEls = {};
const labelIds = {};
const clusterState = new Map();
const clusterCounts = {};
const clusterCenters = {};
const clusterMarkerEls = {};
const rosterClusterEls = {};
let clusterGroups = [];

const isEmbedded = window.self !== window.top;
let hostOrigin = null;
let hostCapabilities = null;
let hostAvailable = false;
let hostFallbackTimer = null;
let pendingDoc = null;
let docState = "idle";

let refreshState = "idle";
let refreshProbed = false;
let refreshStartedAt = 0;
let refreshLastState = "";
let refreshLastChangeAt = 0;
let refreshPollTimer = null;
let refreshIdleTimer = null;

const previewCache = new Map();
let previewAbort = null;
let repoRoot = REPO_PARAM;
let preview = {
  claimId: "",
  source: [],
  lines: [],
  next: 0,
  start: 0,
  total: 0,
};

/* ------------------------------------------------------------------ boot */

function boot() {
  loadRepoRoot();
  Promise.all([loadSnapshot(), loadDemoRelations()])
    .then(([loaded, demoPayload]) => {
      sourceMode = loaded.mode;
      sourceNotice = loaded.notice;
      demoRelationData = normalizeDemoRelations(demoPayload, loaded.data);
      start(loaded.data);
    })
    .catch((error) => {
      showFatal(error);
    });
}

function loadRepoRoot() {
  fetch(REPO_ROOT_URL, { cache: "no-store" })
    .then((response) => (response.ok ? response.json() : null))
    .then((data) => {
      if (data && typeof data.repo_root === "string") repoRoot = data.repo_root;
    })
    .catch(() => {
      repoRoot = "";
    });
}

function loadDemoRelations() {
  if (USE_PROKARYON || HAS_REPO) {
    // Demo relations belong to the static H-14 image; never mix them into live/repo data.
    return Promise.resolve(null);
  }
  return fetch(DEMO_RELATIONS_URL, { cache: "no-store" })
    .then((response) => (response.ok ? response.json() : null))
    .catch(() => null);
}

function fetchStaticSnapshot() {
  const url = HAS_REPO ? REPO_SNAPSHOT_URL : SNAPSHOT_URL;
  return fetch(url, { cache: "no-store" }).then((response) => {
    if (!response.ok) {
      throw new Error(`fetch ${url} -> HTTP ${response.status}`);
    }
    return response.json().then((data) => {
      assertRealSnapshot(data);
      return data;
    });
  });
}

function loadSnapshot() {
  if (USE_PROKARYON) return loadProkaryonSnapshot();
  return fetchStaticSnapshot().then((data) => ({ data, mode: "static", notice: null }));
}

function prokaryonRequestUrl() {
  if (!SESSION_PARAM) return PROKARYON_URL;
  return `${PROKARYON_URL}?session_id=${encodeURIComponent(SESSION_PARAM)}`;
}

function diagnosticCode(text) {
  const match = /"code"\s*:\s*"([^"]+)"/.exec(String(text || ""));
  return match ? `（${match[1]}）` : "";
}

/**
 * Live path: `?source=prokaryon`.  Three explicit outcomes:
 * - v1 200 non-empty -> project to the UI model (live);
 * - v1 200 confirmed_empty -> empty view with an explicit "确认空（0）" label,
 *   never a silent fallback to the H-14 snapshot;
 * - 503 / network / schema error -> explicit error + static B1 labelled
 *   `static fallback` (never presented as live).
 */
function loadProkaryonSnapshot() {
  return fetch(prokaryonRequestUrl(), { cache: "no-store" })
    .then((response) => {
      if (!response.ok) {
        return response.text().then((text) => {
          throw new Error(`生产 snapshot HTTP ${response.status}${diagnosticCode(text)}`);
        });
      }
      return response.json();
    })
    .then((payload) => {
      if (!payload || payload.schema !== "hsg-snapshot/v1") {
        throw new Error(`生产 snapshot schema 非 hsg-snapshot/v1（${payload && payload.schema}）`);
      }
      const data = adaptProkaryonSnapshot(payload);
      assertRealSnapshot(data);
      const empty = Array.isArray(payload.anchors) && payload.anchors.length === 0;
      let notice = null;
      if (empty) {
        notice =
          payload.confirmed_empty === true
            ? { kind: "empty", confirmed: true, text: "生产 snapshot 确认空（0）" }
            : { kind: "empty", confirmed: false, text: "生产 snapshot 返回空（0，未确认）" };
      }
      return { data, mode: "prokaryon", notice };
    })
    .catch((error) =>
      loadStaticFallback(error && error.message ? error.message : String(error))
    );
}

function loadStaticFallback(reason) {
  return fetchStaticSnapshot().then((data) => ({
    data,
    mode: "static-fallback",
    notice: {
      kind: "error",
      text: `生产 snapshot 不可用：${reason} · 已回退静态 B1（static fallback，非 live；as-of ${data.generated_at}）`,
    },
  }));
}

ensureHostListener();
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", boot);
} else {
  boot();
}

function showFatal(error) {
  const message = error && error.message ? error.message : String(error);
  app.setAttribute("data-load-state", "error");
  app.setAttribute("aria-busy", "false");
  if (loading) loading.hidden = true;
  warn.hidden = false;
  warn.textContent = USE_PROKARYON
    ? `数据加载失败：${message}。生产 snapshot（/api/hsg/snapshot）与静态 B1（${SNAPSHOT_URL}）均不可用。`
    : `数据加载失败：${message}。请先运行 producer 生成 ./data/real_snapshot.json，再刷新页面。`;
  if (loadError) loadError.hidden = false;
  if (loadErrorMsg) {
    loadErrorMsg.textContent = USE_PROKARYON
      ? `${message}  （生产源经 serve.py 代理 /api/hsg/snapshot；静态回退为 ${SNAPSHOT_URL}）`
      : `${message}  （页面需要 ${SNAPSHOT_URL}；serve.py 从仓库根提供，已设置 no-store）`;
  }
  announce("数据加载失败：" + message);
}

function start(snapshot) {
  const selectedBefore = app.dataset.selectedClaim || "";
  const viewBefore = currentView;
  const lensBefore = app.dataset.lens || "global";

  D = snapshot;
  app.setAttribute("data-load-state", "ready");
  app.setAttribute("aria-busy", "false");
  if (loadError) loadError.hidden = true;
  if (warn) warn.hidden = true;

  counts = deriveCounts(D);
  claims = D.members.map(adaptMember);
  claimById = {};
  subjectToClaim = {};
  claims.forEach((claim) => {
    claimById[claim.id] = claim;
    subjectToClaim[claim.subject.id] = claim.id;
  });
  buildClusterGroups();
  currentView = VIEW_KEYS.indexOf(viewBefore) >= 0 ? viewBefore : "global";
  currentLens = LENSES.indexOf(lensBefore) >= 0 ? lensBefore : "global";
  app.dataset.view = currentView;
  app.dataset.lens = currentLens;
  app.dataset.selectedClaim = selectedBefore;

  renderChrome();
  renderViews();
  buildGlyph();
  applyLens();
  renderOverview();
  renderStats();

  if (!eventsBound) {
    bindEvents();
    eventsBound = true;
  }
  setupHostProtocol();
  ensureRefreshProbe();

  if (firstRender) {
    firstRender = false;
    setFold("expanded", { force: true });
  } else {
    setFold(app.dataset.foldState === "collapsed" ? "collapsed" : "expanded", {
      force: true,
    });
  }
  applyLens();

  if (selectedBefore && claimById[selectedBefore] && claimInView(claimById[selectedBefore])) {
    openDossier(selectedBefore, claimEls[selectedBefore] || null, { silent: true });
  } else {
    closeDossier({ silent: true });
  }

  if (loading) loading.hidden = true;
  postToHost({
    v: HOST_PROTOCOL_V,
    type: "hsg:ready",
    summary: summaryOf(),
  });
}

function adaptMember(member) {
  const lens = lensOf(member);
  return {
    raw: member,
    id: member.id,
    subject:
      member.subject && typeof member.subject.id === "string" && member.subject.id
        ? member.subject
        : { kind: "unknown", id: member.id },
    claim_type: member.claim_type || "",
    family: familyOf(member),
    doc_kind: member.doc_kind || "",
    status: member.status,
    lens,
    display_status: LENS_LABELS[lens],
    authority: member.authority || { kind: "none" },
    authority_class:
      member.authority && typeof member.authority.kind === "string"
        ? member.authority.kind
        : "none",
    sources: sourcesOf(member),
    document_ref: member.document_ref || "",
    cluster_key: clusterKeyOfMember(member),
    cluster: isV3Snapshot(D) ? null : clusterOfMember(D, member),
  };
}

/* --------------------------------------------------------------- helpers */

function baseComponent(raw) {
  return String(raw || "").split("(")[0];
}

function familyViewKey(claim) {
  return familyView(claim);
}

function claimInView(claim) {
  return currentView === "global" || familyViewKey(claim) === currentView;
}

function claimInLens(claim) {
  return LENS_VISIBLE[currentLens].indexOf(claim.lens) >= 0;
}

function viewClaims() {
  return claims.filter(claimInView);
}

function lensClaims() {
  return claims.filter(claimInLens);
}

function lensCountsOf(list) {
  const result = { closed: 0, open: 0, unknown: 0, archived: 0 };
  list.forEach((claim) => {
    result[claim.lens] += 1;
  });
  return result;
}

function viewCounts() {
  const members = lensClaims();
  return {
    global: members.length,
    state: members.filter((claim) => familyViewKey(claim) === "state").length,
    craft: members.filter((claim) => familyViewKey(claim) === "craft").length,
    other: members.filter((claim) => familyViewKey(claim) === "other").length,
  };
}

function relativeAge(generatedAt) {
  const stamp = Date.parse(generatedAt);
  if (!stamp || Number.isNaN(stamp)) return "";
  const delta = Date.now() - stamp;
  if (delta < 0) return "刚刚";
  const hours = delta / 3600000;
  if (hours < 1) return "刚刚";
  if (hours < 48) return `${Math.max(1, Math.round(hours))} 小时前`;
  return `${Math.max(1, Math.floor(hours / 24))} 天前`;
}

function pad(value) {
  return String(value).padStart(2, "0");
}

function shortTime(raw) {
  const stamp = Date.parse(raw);
  if (!stamp || Number.isNaN(stamp)) return String(raw || "—");
  const date = new Date(stamp);
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function criticalClusters() {
  if (isV3Snapshot(D)) return [];
  const list = Array.isArray(D && D.clusters) ? D.clusters : [];
  return list.filter((cluster) => cluster && cluster.critical === true);
}

function clusterLabel(cluster) {
  if (!cluster) return "—";
  return claimTypeLabel(cluster.claim_type) + "组";
}

function summaryOf() {
  const byLens = lensCountsOf(claims);
  return {
    claims: claims.length,
    open: byLens.open,
    unknown: byLens.unknown,
    closed: byLens.closed,
    archived: byLens.archived,
    generated_at: D ? D.generated_at : null,
    scope: D ? D.scope : null,
    view: viewCounts(),
    lens: currentLens,
  };
}

/* ----------------------------------------------------------------- chrome */

function renderChrome() {
  const scopeChip = document.getElementById("scopeChip");
  if (scopeChip) scopeChip.textContent = `范围 ${D.scope || "—"} · 本批`;

  app.setAttribute("data-scope", D.scope);
  app.setAttribute("data-generated-at", D.generated_at);

  const byLens = lensCountsOf(claims);
  scene.setAttribute("data-cluster", String(D.scope));
  scene.setAttribute("data-cluster-count", String(claims.length));
  scene.setAttribute("data-clusters", String(counts.clusters));
  scene.setAttribute(
    "data-family-clusters",
    String(clusterGroups.filter((group) => group.count >= 2).length)
  );
  scene.setAttribute("data-sources", `${counts.sourcesPresent}/${claims.length}`);
  scene.setAttribute("data-family-count", String(viewCounts().state));
  scene.setAttribute("data-visible-claims", String(claims.length));
  scene.setAttribute("data-ring-closed", String(byLens.closed));
  scene.setAttribute("data-ring-open", String(byLens.open));
  scene.setAttribute("data-ring-unknown", String(byLens.unknown));
  scene.setAttribute("data-archive-band", String(byLens.archived));
  scene.setAttribute("data-lens-global", String(byLens.closed + byLens.open + byLens.unknown + byLens.archived));
  scene.setAttribute("data-lens-unclosed", String(byLens.open + byLens.unknown));
  scene.setAttribute("data-lens-archive", String(byLens.closed + byLens.archived));
  renderRelationDemoChrome();
  renderSourceBadge();
}

function renderSourceBadge() {
  if (!sourceBadge) return;
  app.dataset.sourceMode = sourceMode;
  if (sourceMode === "static") {
    sourceBadge.hidden = true;
    sourceBadge.textContent = "";
    sourceBadge.removeAttribute("data-source-mode");
    return;
  }
  sourceBadge.hidden = false;
  sourceBadge.setAttribute("data-source-mode", sourceMode);
  const asOf = D && D.generated_at ? shortTime(D.generated_at) : "—";
  if (sourceMode === "prokaryon") {
    if (sourceNotice && sourceNotice.kind === "empty") {
      sourceBadge.textContent = `${sourceNotice.text} · as-of ${asOf}`;
    } else {
      const upstream =
        D && D.provenance && D.provenance.bridge_source
          ? ` · ${D.provenance.bridge_source}`
          : "";
      const relUnavailable =
        D && D.provenance && D.provenance.relations_state === "unavailable"
          ? " · 关系源不可用"
          : "";
      sourceBadge.textContent = `生产 snapshot（live）${upstream}${relUnavailable} · as-of ${asOf}`;
    }
    sourceBadge.title = `数据源 GET /api/hsg/snapshot · 生成时间 ${D ? D.generated_at : "—"}`;
  } else {
    sourceBadge.textContent = sourceNotice
      ? sourceNotice.text
      : `static fallback（非 live）· as-of ${asOf}`;
    sourceBadge.title = "生产 snapshot 不可用；当前为静态 B1 快照（static fallback，非 live）";
  }
}

function relationBadgeText(stats) {
  if (stats.demo.count > 0) {
    return `样例关系 ${stats.demo.count} · 真实 ${stats.real.count} · 待正式录入`;
  }
  if (stats.real.count > 0) return `真实关系 ${stats.real.count}`;
  return "真实关系 0 · 暂无对象关系";
}

function renderRelationDemoChrome() {
  if (!D) return;
  const stats = objectRelationStats(D, demoRelationData.relations);
  const hasDemo = stats.demo.count > 0;
  if (relationDemoBadge) {
    relationDemoBadge.textContent = relationBadgeText(stats);
    relationDemoBadge.title = hasDemo
      ? "样例仅用于展示连线效果；真实关系来自快照 relations（H14 depends_on）"
      : "当前没有对象关系；真实关系来自快照 relations";
    relationDemoBadge.hidden = false;
  }
  if (edgeLayer) {
    edgeLayer.setAttribute("data-demo", hasDemo ? "true" : "false");
    edgeLayer.setAttribute("data-real-relation-count", String(stats.real.count));
    edgeLayer.setAttribute("data-demo-relation-count", String(stats.demo.count));
  }
  if (edgeDemoHint) {
    edgeDemoHint.hidden = !hasDemo;
    edgeDemoHint.title = hasDemo ? "样例仅用于展示连线效果" : "";
  }
}

function renderViews() {
  const countsByView = viewCounts();
  viewsNav.querySelectorAll("[data-view]").forEach((button) => {
    const key = button.getAttribute("data-view");
    button.setAttribute("aria-selected", String(key === currentView));
    const value = button.querySelector("[data-view-count]");
    if (value) value.textContent = String(countsByView[key] || 0);
  });
}

function renderOverview() {
  const byLens = lensCountsOf(claims);
  const inLens = lensClaims();
  const shownClaims = inLens.filter(claimInView);
  const setText = (selector, value) => {
    const node = document.querySelector(selector);
    if (node) node.textContent = value;
  };
  setText('[data-lens-count="global"]', String(byLens.closed + byLens.open + byLens.unknown + byLens.archived));
  setText('[data-lens-count="unclosed"]', String(byLens.open + byLens.unknown));
  setText('[data-lens-count="archive"]', String(byLens.closed + byLens.archived));
  setText('[data-ring-count="closed"]', String(byLens.closed));
  setText('[data-ring-count="open"]', String(byLens.open));
  setText('[data-ring-count="unknown"]', String(byLens.unknown));
  setText("[data-archive-band-count]", String(byLens.archived));

  overview.querySelectorAll("button[data-lens]").forEach((button) => {
    const key = button.getAttribute("data-lens");
    button.setAttribute("aria-pressed", String(key === currentLens));
  });

  const critical = criticalClusters();
  const criticalNode = document.querySelector("[data-ov-critical]");
  if (criticalNode) {
    criticalNode.textContent = critical.length
      ? `关键缺口 ${critical.length} · ${critical.map((cluster) => clusterLabel(cluster)).join(" · ")}`
      : "无关键缺口";
    criticalNode.title = critical.map((cluster) => cluster.key).join(" · ");
  }

  const asOf = document.querySelector("[data-ov-asof]");
  if (asOf) {
    const age = relativeAge(D.generated_at);
    asOf.textContent = `轨迹追踪时点 ${shortTime(D.generated_at)}${age ? `（${age}）` : ""}`;
    asOf.title = `快照生成时间 ${D.generated_at}`;
  }

  if (filterNote) {
    filterNote.textContent =
      `镜 ${LENS_COUNT_LABELS[currentLens]} · 视图 ${VIEW_LABELS[currentView]} · ` +
      `显示 ${shownClaims.length} / 当前镜 ${inLens.length} · 全部 ${claims.length}`;
  }
}

/* --------------------------------------------------------------- geometry */

function el(name, attrs, parent) {
  const node = document.createElementNS(NS, name);
  if (attrs) {
    Object.keys(attrs).forEach((key) => node.setAttribute(key, attrs[key]));
  }
  if (parent) parent.appendChild(node);
  return node;
}

function polar(radius, degrees) {
  const angle = (degrees * Math.PI) / 180;
  return { x: 500 + radius * Math.cos(angle), y: 350 + radius * Math.sin(angle) };
}

function clusterCoversLabel(point, radius) {
  return CLUSTER_LABEL_ZONES.some((zone) => {
    const nearestX = Math.max(zone.x - zone.halfWidth, Math.min(point.x, zone.x + zone.halfWidth));
    const nearestY = Math.max(zone.y - zone.halfHeight, Math.min(point.y, zone.y + zone.halfHeight));
    const dx = point.x - nearestX;
    const dy = point.y - nearestY;
    const safeRadius = radius + CLUSTER_LABEL_CLEARANCE;
    return dx * dx + dy * dy <= safeRadius * safeRadius;
  });
}

function clusterOrbitAngles(radius, count, markerRadius = CLUSTER_RADIUS, slots = count) {
  // Filter evenly spaced candidates against stationary ring-label rectangles.
  const angles = [];
  for (let index = 0; index < slots; index += 1) {
    const angle = -90 + (360 * index) / slots;
    if (!clusterCoversLabel(polar(radius, angle), markerRadius)) angles.push(angle);
  }
  return angles.slice(0, count);
}

function clusterOrbitCapacity(radius, scale) {
  const chord = CLUSTER_MARKER_GAP * scale;
  if (chord >= radius * 2) return 1;
  // Round down with a small margin for SVG-to-CSS coordinate rounding.
  return Math.max(1, Math.floor(Math.PI / Math.asin(chord / (radius * 2))) - 1);
}

function clusterTrackSlots(scale) {
  return CLUSTER_ORBITS.map((radius) => {
    const capacity = clusterOrbitCapacity(radius, scale);
    return clusterOrbitAngles(radius, capacity, CLUSTER_RADIUS * scale);
  });
}

function riskScore(claim) {
  let score = 0;
  if (claim.lens === "unknown") score += 400;
  else if (claim.lens === "open") score += 300;
  else if (claim.lens === "archived") score += 100;
  if (claim.authority_class === "none") score += 200;
  if (claim.cluster && claim.cluster.critical === true) score += 100;
  return score;
}

function byAttention(left, right) {
  const delta = riskScore(right) - riskScore(left);
  if (delta !== 0) return delta;
  const leftId = left.subject.id;
  const rightId = right.subject.id;
  return leftId < rightId ? -1 : leftId > rightId ? 1 : 0;
}

function byId(left, right) {
  const leftId = left.subject.id;
  const rightId = right.subject.id;
  return leftId < rightId ? -1 : leftId > rightId ? 1 : 0;
}

function shortStatus(claim) {
  if (claim.lens === "open") return "未闭";
  if (claim.lens === "unknown") return "不可判";
  if (claim.lens === "archived") return "归档";
  return "已闭";
}

function byGroupOrder(key) {
  if (key === "closed") return 0;
  if (key === "open") return 1;
  if (key === "unknown") return 2;
  return 3;
}

function sortedGroup(key, members) {
  return members
    .slice()
    .sort((left, right) => byGroupOrder(left.lens) - byGroupOrder(right.lens) || byId(left, right));
}

/* --------------------------------------------------------- same-family fold */

function buildClusterGroups() {
  clusterGroups = [];
  Object.keys(clusterCounts).forEach((key) => delete clusterCounts[key]);
  Object.keys(clusterCenters).forEach((key) => delete clusterCenters[key]);
  clusterState.clear();
  const byKey = new Map();
  claims.forEach((claim) => {
    const key = claim.cluster_key || clusterKeyOfMember(claim.raw);
    if (!byKey.has(key)) byKey.set(key, []);
    byKey.get(key).push(claim);
  });
  clusterGroups = Array.from(byKey.entries())
    .map(([key, members]) => ({ key, members, count: members.length }))
    .sort((left, right) => (left.key < right.key ? -1 : left.key > right.key ? 1 : 0));
  clusterGroups.forEach((group) => {
    clusterCounts[group.key] = group.count;
    clusterState.set(group.key, group.count < 2);
  });
  const foldable = clusterGroups.filter((group) => group.count >= 2);
  if (foldable.length <= 4) {
    const radius = 190;
    const angles = foldable.length === 4
      ? [-90, 0, 90, 180]
      : clusterOrbitAngles(radius, foldable.length, CLUSTER_RADIUS, foldable.length + 4);
    foldable.forEach((group, index) => {
      clusterCenters[group.key] = { ...polar(radius, angles[index] ?? -90), scale: 1 };
    });
    return;
  }

  // Use circumference-based capacity and one shared scale. The bounded
  // adjustment accounts for integer slot rounding at the requested density.
  let scale = 1;
  let tracks = clusterTrackSlots(scale);
  for (let attempt = 0; attempt < 16 && tracks.reduce((sum, slots) => sum + slots.length, 0) < foldable.length; attempt += 1) {
    const capacity = tracks.reduce((sum, slots) => sum + slots.length, 0);
    if (capacity === 0) scale *= 0.5;
    else scale *= Math.min(0.9, capacity / foldable.length);
    tracks = clusterTrackSlots(scale);
  }
  if (tracks.reduce((sum, slots) => sum + slots.length, 0) < foldable.length) {
    scale = 0.01;
    tracks = clusterTrackSlots(scale);
  }

  let next = 0;
  CLUSTER_ORBITS.forEach((radius, orbitIndex) => {
    const remaining = foldable.length - next;
    if (!remaining) return;
    const slots = tracks[orbitIndex];
    const plannedCount = Math.min(remaining, slots.length);
    if (!plannedCount) return;
    for (let index = 0; index < plannedCount; index += 1) {
      clusterCenters[foldable[next].key] = { ...polar(radius, slots[index]), scale };
      next += 1;
    }
  });

  if (next < foldable.length) {
    // Keep every key represented for unusually large snapshots.
    const radius = CLUSTER_ORBITS[CLUSTER_ORBITS.length - 1];
    const remaining = foldable.length - next;
    for (let index = 0; index < remaining; index += 1) {
      const angle = -90 + (360 * index) / remaining;
      clusterCenters[foldable[next].key] = { ...polar(radius, angle), scale };
      next += 1;
    }
  }
}

function isClusterFoldable(key) {
  return (clusterCounts[key] || 0) >= 2;
}

function isClusterExpanded(key) {
  if (!isClusterFoldable(key)) return true;
  return clusterState.get(key) === true;
}

function claimHiddenByCluster(claim) {
  if (!claim || !claim.cluster_key) return false;
  return isClusterFoldable(claim.cluster_key) && !isClusterExpanded(claim.cluster_key);
}

function renderClusterMarkers() {
  if (clusterLayer) clusterLayer.textContent = "";
  if (clusterLinkLayer) clusterLinkLayer.textContent = "";
  Object.keys(clusterMarkerEls).forEach((key) => delete clusterMarkerEls[key]);
  if (!clusterLayer) return;
  clusterGroups.forEach((group) => {
    if (group.count < 2) return;
    const center = clusterCenters[group.key];
    const node = el(
      "g",
      {
        class: "cluster-marker",
        "data-cluster-toggle": group.key,
        "data-cluster-key": group.key,
        "data-cluster-count": String(group.count),
        "data-hit-target": "cluster",
        role: "button",
        tabindex: "0",
        transform: `translate(${center.x.toFixed(1)} ${center.y.toFixed(1)}) scale(${center.scale})`,
      },
      clusterLayer
    );
    const title = el("title", {}, node);
    el("circle", { class: "cluster-orbit", r: CLUSTER_RADIUS }, node);
    el("circle", { class: "cluster-satellite", cx: 11.3, cy: -11.3, r: 2.6 }, node);
    const text = el("text", { class: "cluster-label", "text-anchor": "middle", y: 4 }, node);
    text.textContent = String(group.count);
    if (group.count >= 1000) {
      text.setAttribute("textLength", "23");
      text.setAttribute("lengthAdjust", "spacingAndGlyphs");
    }
    clusterMarkerEls[group.key] = { node, title };
  });
  syncClusterMarkers();
  drawClusterLinks();
}

function syncClusterMarkers() {
  clusterGroups.forEach((group) => {
    const marker = clusterMarkerEls[group.key];
    if (!marker) return;
    const expanded = isClusterExpanded(group.key);
    const visible = group.members.some((claim) => claimInLens(claim));
    const match = group.members.some((claim) => claimInLens(claim) && claimInView(claim));
    marker.node.setAttribute("data-cluster-state", expanded ? "expanded" : "collapsed");
    marker.node.setAttribute("aria-expanded", String(expanded));
    marker.node.setAttribute("data-lens-visible", visible ? "1" : "0");
    marker.node.setAttribute("data-emphasis", visible && match ? "match" : "dim");
    marker.node.classList.toggle("is-lens-hidden", !visible);
    marker.node.classList.toggle("is-dimmed", visible && !match);
    const title = expanded
      ? `同族折叠：收起 ${group.key}（${group.count} 个锚点）`
      : `展开同族：${group.key}（${group.count} 个锚点）`;
    marker.node.setAttribute("aria-label", `${expanded ? "同族折叠" : "展开同族"} ${group.key} ×${group.count}`);
    marker.node.setAttribute("title", title);
    marker.title.textContent = title;
  });
}

function applyClusterVisibilityToClaims() {
  claims.forEach((claim) => {
    const node = claimEls[claim.id];
    if (!node) return;
    const hidden = claimHiddenByCluster(claim);
    node.classList.toggle("is-cluster-hidden", hidden);
    node.setAttribute("data-cluster-collapsed", hidden ? "1" : "0");
    if (hidden) {
      node.setAttribute("tabindex", "-1");
      node.classList.remove("is-selected");
    }
  });
}

function drawClusterLinks() {
  if (!clusterLinkLayer || !D) return;
  clusterLinkLayer.textContent = "";
  let count = 0;
  clusterGroups.forEach((group) => {
    if (group.count < 2 || !isClusterExpanded(group.key)) return;
    const center = clusterCenters[group.key];
    if (!center) return;
    group.members.forEach((claim) => {
      if (!claimInLens(claim)) return;
      const point = claimXY[claim.id];
      if (!point) return;
      el(
        "line",
        {
          x1: center.x.toFixed(1),
          y1: center.y.toFixed(1),
          x2: point.x.toFixed(1),
          y2: point.y.toFixed(1),
          class: "cluster-link",
          "data-cluster-link": "true",
          "data-cluster-key": group.key,
          "data-cluster-member": claim.id,
        },
        clusterLinkLayer
      );
      count += 1;
    });
  });
  clusterLinkLayer.setAttribute("data-cluster-link-count", String(count));
}

function toggleCluster(key) {
  if (!isClusterFoldable(key)) return;
  const next = !isClusterExpanded(key);
  clusterState.set(key, next);
  if (!next) {
    const selected = app.dataset.selectedClaim;
    if (selected && claimById[selected] && claimById[selected].cluster_key === key) {
      closeDossier({ silent: true });
    }
  }
  applyClusterVisibilityToClaims();
  syncClusterMarkers();
  syncRosterClusters();
  drawClusterLinks();
  updateRoving();
  placeLabels();
  renderFocusBadge();
  drawLeadersSafe();
  announce(next ? `已展开同族 ${key}` : `已同族折叠 ${key}`);
}

function syncRosterClusters() {
  Object.keys(rosterClusterEls).forEach((key) => {
    const entry = rosterClusterEls[key];
    if (!entry) return;
    const expanded = isClusterExpanded(key);
    const total = entry.totalCount || entry.memberRows.length;
    entry.header.setAttribute("data-cluster-state", expanded ? "expanded" : "collapsed");
    entry.button.setAttribute("aria-expanded", String(expanded));
    entry.button.setAttribute(
      "title",
      expanded
        ? `同族折叠：收起 ${key}（${total} 个锚点）`
        : `展开同族：${key}（${total} 个锚点）`
    );
    entry.button.setAttribute(
      "aria-label",
      `${expanded ? "同族折叠" : "展开同族"} ${key} ×${total}`
    );
    if (entry.caret) entry.caret.textContent = expanded ? "▾" : "▸";
    entry.memberRows.forEach((row) => {
      row.classList.toggle("is-cluster-hidden", !expanded);
      row.setAttribute("data-cluster-collapsed", expanded ? "0" : "1");
    });
  });
}

function buildGlyph() {
  ringLayer.textContent = "";
  edgeLayer.textContent = "";
  expandedLayer.textContent = "";
  relationLayer.textContent = "";
  Object.keys(claimEls).forEach((key) => delete claimEls[key]);
  Object.keys(claimXY).forEach((key) => delete claimXY[key]);

  const ringGeometry = [
    { key: "closed", radius: TRACK_RADIUS.closed, labelAngle: 90, labelRadius: 118, name: "已闭合" },
    { key: "open", radius: TRACK_RADIUS.open, labelAngle: 150, labelRadius: 181, name: "未闭合" },
    { key: "unknown", radius: TRACK_RADIUS.unknown, labelAngle: 30, labelRadius: 247, name: "不可判定" },
  ];

  ringGeometry.forEach((ring) => {
    el("circle", { cx: 500, cy: 350, r: ring.radius, class: "ring", "data-ring": ring.key }, ringLayer);
  });
  el("circle", { cx: 500, cy: 350, r: CORE_RADIUS, class: "core", "data-core": "1" }, ringLayer);
  el("text", { x: 500, y: 354, "text-anchor": "middle", class: "core-label", "data-core-label": "1" }, ringLayer).textContent = "本批";

  ringGeometry.forEach((ring) => {
    const point = polar(ring.labelRadius, ring.labelAngle);
    el(
      "text",
      {
        x: point.x.toFixed(2),
        y: point.y.toFixed(2),
        "text-anchor": "middle",
        class: "ring-label",
        "data-ring": ring.key,
      },
      ringLayer
    ).textContent = ring.name;
  });

  const bandPoint = polar(ARCHIVE_BAND_LABEL_RADIUS, 90);
  el(
    "text",
    {
      x: bandPoint.x.toFixed(2),
      y: bandPoint.y.toFixed(2),
      "text-anchor": "middle",
      class: "ring-label band-label",
      "data-archive-band-label": "1",
    },
    ringLayer
  ).textContent = "归档带";

  // One node per member. Angles are derived from the FULL lane (never from the
  // currently visible subset), so lens/view switches cannot move any node.
  const byLens = { closed: [], open: [], unknown: [], archived: [] };
  claims.forEach((claim) => byLens[claim.lens].push(claim));

  const starGroup = el("g", { class: "stars" }, expandedLayer);
  RING_KEYS.forEach((key) => {
    const members = sortedGroup(key, byLens[key]);
    const n = members.length;
    const radius = TRACK_RADIUS[key];
    members.forEach((claim, index) => {
      const angle = n === 1 ? -90 : -90 + 180 / n + (360 * index) / n;
      const point = polar(radius, angle);
      addClaim(starGroup, claim, point.x, point.y, NODE_RADIUS, "ring");
    });
  });

  const band = sortedGroup("archived", byLens.archived);
  const bandCount = band.length;
  band.forEach((claim, index) => {
    const angle = bandCount === 1 ? -90 : -90 + 180 / bandCount + (360 * index) / bandCount;
    const point = polar(ARCHIVE_BAND_RADIUS, angle);
    addClaim(starGroup, claim, point.x, point.y, BAND_NODE_RADIUS, "archive-band");
  });

  renderClusterMarkers();
  applyLens();
  drawDemoEdges();
  updateRoving();
}

function addClaim(parent, claim, x, y, nodeRadius, lane) {
  const critical = Boolean(claim.cluster && claim.cluster.critical === true);
  const group = el(
    "g",
    {
      class: "claim",
      "data-claim": claim.id,
      "data-claim-id": claim.id,
      "data-lens": claim.lens,
      "data-lane": lane,
      "data-family": claim.family,
      "data-status": claim.status,
      "data-authority": claim.authority_class,
      "data-sources": String(claim.sources.length),
      "data-source-count": String(claim.sources.length),
      "data-document-ref": claim.document_ref,
      "data-emphasis": "match",
      "data-hit-target": "claim",
      "data-critical": String(critical),
      role: "button",
      tabindex: "-1",
      "aria-label":
        `${claim.subject.id}，${claim.display_status}，来源 ${claim.sources.length} 条` +
        (critical ? "（关键缺口）" : "") +
        "，点击看卷宗",
    },
    parent
  );
  group.setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)})`);
  el("circle", { r: HIT_RADIUS, class: "star-hit" }, group);
  el("circle", { r: nodeRadius, class: "star" }, group);
  el("circle", { r: 6.4, class: "sel" }, group);
  el("circle", { r: 9.2, class: "fr" }, group);
  claimEls[claim.id] = group;
  claimXY[claim.id] = { x, y };
}

/* ----------------------------------------------------------------- labels */

function labelBudget() {
  const width = window.innerWidth;
  if (width >= 1280) return 6;
  if (width >= 900) return 4;
  return 0;
}

function labelText(id) {
  const value = String(id || "");
  return value.length > 18 ? value.slice(0, 17) + "…" : value;
}

function fromScreen(sx, sy) {
  const matrix = svg.getScreenCTM();
  if (!matrix) return { x: 0, y: 0 };
  const point = new DOMPoint(sx, sy).matrixTransform(matrix.inverse());
  return { x: point.x, y: point.y };
}

function rectsOverlap(left, right) {
  return !(
    left.right + 2 < right.left ||
    right.right + 2 < left.left ||
    left.bottom + 2 < right.top ||
    right.bottom + 2 < left.top
  );
}

function claimHitCircles() {
  const matrix = svg.getScreenCTM();
  const scale = matrix && Math.abs(matrix.a) > 0 ? Math.abs(matrix.a) : 1;
  const circles = {};
  Object.keys(claimEls).forEach((id) => {
    const node = claimEls[id];
    const point = claimXY[id];
    if (!node || !point) return;
    const hit = node.querySelector(".star-hit");
    let radius = hit ? parseFloat(hit.getAttribute("r")) : HIT_RADIUS;
    if (!Number.isFinite(radius) || radius <= 0) radius = HIT_RADIUS;
    const centre = toScreen(point.x, point.y);
    circles[id] = { x: centre.x, y: centre.y, r: Math.max(2, radius * scale) };
  });
  return circles;
}

function circleHitsRect(circle, rect) {
  const dx = Math.max(rect.left - circle.x, 0, circle.x - rect.right);
  const dy = Math.max(rect.top - circle.y, 0, circle.y - rect.bottom);
  return Math.hypot(dx, dy) <= circle.r;
}

function pickLabelSlot(claim, options) {
  const point = claimXY[claim.id];
  if (!point) return null;
  const centre = toScreen(point.x, point.y);
  const text = labelText(claim.subject.id);
  const width = Math.max(24, text.length * 6.3 + 8);
  const height = 16;
  const slots = [
    { dx: 14, dy: 0, anchor: "start" },
    { dx: -14, dy: 0, anchor: "end" },
    { dx: 0, dy: -18, anchor: "middle" },
    { dx: 0, dy: 18, anchor: "middle" },
  ];
  for (const slot of slots) {
    const ax = centre.x + slot.dx;
    const ay = centre.y + slot.dy;
    let left = ax;
    if (slot.anchor === "end") left = ax - width;
    else if (slot.anchor === "middle") left = ax - width / 2;
    const candidate = {
      claimId: claim.id,
      text,
      left,
      right: left + width,
      top: ay - height / 2,
      bottom: ay + height / 2,
      ax,
      ay,
      anchor: slot.anchor,
    };
    if (candidate.left < 8 || candidate.top < 8) continue;
    if (candidate.right > options.box.width - 8 || candidate.bottom > options.box.height - 8) continue;
    if (Math.hypot(candidate.ax - centre.x, candidate.ay - centre.y) > 140) continue;
    if (options.placed.some((rect) => rectsOverlap(rect, candidate))) continue;
    const labelCentreX = (candidate.left + candidate.right) / 2;
    const labelCentreY = (candidate.top + candidate.bottom) / 2;
    const tooNear = Object.keys(options.circles).some(
      (id) =>
        id !== claim.id &&
        Math.hypot(options.circles[id].x - labelCentreX, options.circles[id].y - labelCentreY) <
          options.clickRadius
    );
    if (tooNear) continue;
    const inflated = {
      left: candidate.left - 2,
      right: candidate.right + 2,
      top: candidate.top - 2,
      bottom: candidate.bottom + 2,
    };
    const covered = Object.keys(options.circles).some(
      (id) => id !== claim.id && circleHitsRect(options.circles[id], inflated)
    );
    if (covered) continue;
    return candidate;
  }
  return null;
}

function mountLabel(claim, candidate, isSelected, box) {
  const world = fromScreen(candidate.ax + box.left, candidate.ay + box.top);
  const node = el(
    "text",
    {
      x: world.x.toFixed(2),
      y: (world.y + 3.5).toFixed(2),
      "text-anchor": candidate.anchor,
      class: "claim-label" + (isSelected ? " is-selected" : ""),
      "data-label-claim": claim.id,
    },
    labelLayer
  );
  node.textContent = candidate.text;
  el("title", {}, node).textContent = claim.subject.id;
  labelIds[claim.id] = node;
  return node;
}

function placeLabels() {
  if (!labelLayer) return;
  labelLayer.textContent = "";
  Object.keys(labelIds).forEach((key) => delete labelIds[key]);
  const budget = labelBudget();
  app.dataset.labelBudget = String(budget);
  if (app.dataset.foldState !== "expanded") {
    app.dataset.labelShown = "0";
    return;
  }
  const box = mapwrap.getBoundingClientRect();
  if (box.width <= 0 || box.height <= 0) {
    app.dataset.labelShown = "0";
    return;
  }
  const selected = app.dataset.selectedClaim || "";
  const circles = claimHitCircles();
  const placed = [];
  let shown = 0;
  emphasizedClaims()
    .filter((claim) => !claimHiddenByCluster(claim))
    .slice()
    .sort(byAttention)
    .forEach((claim, index) => {
      if (index >= budget) return;
      const chosen = pickLabelSlot(claim, {
        box,
        placed,
        circles,
        clickRadius: CLICK_HIT_RADIUS_PX,
      });
      if (!chosen) return;
      placed.push(chosen);
      mountLabel(claim, chosen, claim.id === selected, box);
      shown += 1;
    });
  app.dataset.labelShown = String(shown);
  drawLeadersSafe();
}

/* ---------------------------------------------------------------- status */

function announce(text) {
  srStatus.textContent = text;
}

function shown(node) {
  if (!node) return false;
  let cursor = node;
  while (cursor && cursor.nodeType === 1) {
    const style = getComputedStyle(cursor);
    if (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0) {
      return false;
    }
    cursor = cursor.parentElement;
  }
  return true;
}

function claimVisible(id) {
  if (!D || app.dataset.foldState !== "expanded") return false;
  if (Number(app.getAttribute("data-visible-claims") || 0) <= 0) return false;
  const claim = claimById[id];
  const node = claimEls[id];
  if (!claim || !node) return false;
  if (claimHiddenByCluster(claim)) return false;
  if (!claimInView(claim)) return false;
  return shown(node);
}

function emphasizedIds() {
  return emphasizedClaims()
    .filter((claim) => !claimHiddenByCluster(claim))
    .map((claim) => claim.id)
    .filter((id) => claimEls[id]);
}

function updateRoving() {
  const expanded = app.dataset.foldState === "expanded";
  const list = Array.prototype.slice
    .call(expandedLayer.querySelectorAll(".claim"))
    .filter((node) => node.getAttribute("data-cluster-collapsed") !== "1");
  const selected = app.dataset.selectedClaim;
  let candidates = list.filter((node) => node.getAttribute("data-emphasis") === "match");
  if (!candidates.length) {
    const selectedNode = list.filter((node) => node.getAttribute("data-claim") === selected)[0];
    candidates = selectedNode ? [selectedNode] : list.slice(0, 1);
  }
  const target =
    candidates.filter((node) => node.getAttribute("data-claim") === selected)[0] || candidates[0] || null;
  list.forEach((node) => {
    const on = expanded && node === target;
    node.setAttribute("tabindex", on ? "0" : "-1");
    if (expanded && node.getAttribute("data-claim") === selected) node.setAttribute("aria-pressed", "true");
    else node.removeAttribute("aria-pressed");
  });
}

function syncHover(id, on) {
  const claimNode = claimEls[id];
  if (claimNode) claimNode.classList.toggle("is-hover", on);
  const row = rowEls[id];
  if (row) row.classList.toggle("is-hover", on);
  if (on) hoverClaimId = id;
  else if (hoverClaimId === id) hoverClaimId = "";
  updateDemoEdgeHighlight();
}

function nearestClaim(clientX, clientY, radius) {
  if (app.dataset.foldState !== "expanded") return null;
  const box = mapwrap.getBoundingClientRect();
  const x = clientX - box.left;
  const y = clientY - box.top;
  let best = null;
  let bestDistance = radius;
  claims.forEach((claim) => {
    const point = claimXY[claim.id];
    if (!point || !claimVisible(claim.id)) return;
    const screen = toScreen(point.x, point.y);
    const distance = Math.hypot(screen.x - x, screen.y - y);
    if (distance <= bestDistance) {
      bestDistance = distance;
      best = claim;
    }
  });
  return best;
}

function toScreen(x, y) {
  const matrix = svg.getScreenCTM();
  if (!matrix) return { x: 0, y: 0 };
  const point = new DOMPoint(x, y).matrixTransform(matrix);
  const rect = mapwrap.getBoundingClientRect();
  return { x: point.x - rect.left, y: point.y - rect.top };
}

function drawLeaders() {
  const leaders = document.getElementById("leaders");
  const rect = mapwrap.getBoundingClientRect();
  leaders.setAttribute("viewBox", `0 0 ${Math.max(1, rect.width)} ${Math.max(1, rect.height)}`);
  leaders.textContent = "";
  if (rect.width === 0) return;
  if (app.dataset.foldState !== "expanded") return;
  if (!labelLayer) return;
  labelLayer.querySelectorAll("[data-label-claim]").forEach((node) => {
    const id = node.getAttribute("data-label-claim");
    const point = claimXY[id];
    if (!point) return;
    const start = toScreen(point.x, point.y);
    const box = node.getBoundingClientRect();
    const left = box.left - rect.left;
    const right = box.right - rect.left;
    const top = box.top - rect.top;
    const bottom = box.bottom - rect.top;
    const midY = (top + bottom) / 2;
    let x2 = left;
    let y2 = midY;
    if (start.x >= right) x2 = right;
    else if (start.x <= left) x2 = left;
    else {
      x2 = (left + right) / 2;
      y2 = start.y < top ? top : bottom;
    }
    const line = document.createElementNS(NS, "line");
    line.setAttribute("x1", start.x.toFixed(1));
    line.setAttribute("y1", start.y.toFixed(1));
    line.setAttribute("x2", x2.toFixed(1));
    line.setAttribute("y2", y2.toFixed(1));
    leaders.appendChild(line);
  });
}

function drawLeadersSafe() {
  try {
    drawLeaders();
  } catch (error) {
    /* transient layout during fold/detail transitions */
  }
}

function updateHitRadii() {
  const matrix = svg.getScreenCTM();
  let scale = matrix ? Math.abs(matrix.a) : 1;
  if (!scale) scale = 1;
  const radius = Math.max(10, 9.5 / scale);
  document.querySelectorAll(".star-hit").forEach((node) => {
    node.setAttribute("r", radius.toFixed(2));
  });
}

function layout() {
  updateHitRadii();
  placeLabels();
  renderFocusBadge();
}

/* ------------------------------------------------------------------ lenses */

function emphasizedClaims() {
  return lensClaims().filter(claimInView);
}

function dimmedClaims() {
  return lensClaims().filter((claim) => !claimInView(claim));
}

function setLens(next) {
  if (!D || LENSES.indexOf(next) < 0 || next === currentLens) return;
  currentLens = next;
  app.dataset.lens = currentLens;
  applyLens();
  renderViews();
  renderOverview();
  announce(
    `切换到${LENS_COUNT_LABELS[currentLens]}镜 · 显示 ${emphasizedClaims().length} / ${lensClaims().length}`
  );
}

function ringVisibleInLens(key) {
  if (currentLens === "unclosed") return key !== "closed";
  if (currentLens === "archive") return key === "closed";
  return true;
}

function bandVisibleInLens() {
  return currentLens !== "unclosed";
}

function applyLens() {
  const inLens = lensClaims();
  claims.forEach((claim) => {
    const node = claimEls[claim.id];
    if (!node) return;
    const lensMatch = claimInLens(claim);
    const match = lensMatch && claimInView(claim);
    node.classList.toggle("is-lens-hidden", !lensMatch);
    node.setAttribute("data-lens-visible", lensMatch ? "1" : "0");
    node.classList.toggle("is-dimmed", lensMatch && !match);
    node.setAttribute("data-emphasis", match ? "match" : "dim");
  });
  applyClusterVisibilityToClaims();
  syncClusterMarkers();
  drawClusterLinks();

  RING_KEYS.forEach((key) => {
    const visible = ringVisibleInLens(key) ? "1" : "0";
    ringLayer.querySelectorAll(`[data-ring="${key}"]`).forEach((node) => {
      node.setAttribute("data-ring-visible", visible);
    });
  });
  ringLayer.querySelectorAll("[data-archive-band-label]").forEach((node) => {
    node.setAttribute("data-ring-visible", bandVisibleInLens() ? "1" : "0");
  });

  const shown = emphasizedClaims();
  app.setAttribute("data-visible-claims", String(shown.length));
  scene.setAttribute("data-visible-claims", String(shown.length));
  app.setAttribute("data-emphasized-claims", String(shown.length));
  app.setAttribute("data-dimmed-claims", String(inLens.length - shown.length));
  app.setAttribute("data-lens", currentLens);

  const viewEmpty = inLens.length === 0;
  emptyFamily.hidden = !viewEmpty;
  if (!emptyFamily.hidden) {
    emptyFamilySub.textContent =
      sourceNotice && sourceNotice.kind === "empty"
        ? sourceNotice.text
        : `${LENS_COUNT_LABELS[currentLens]} · 0`;
  }

  updateRoving();
  renderRoster();
  drawFocusSources();
  drawDemoEdges();
  placeLabels();
  renderFocusBadge();
}



/* --------------------------------------------------------------- focus */

function renderFocusBadge() {
  if (!focusBadge) return;
  const selected = app.dataset.selectedClaim || "";
  const claim = selected ? claimById[selected] : null;
  const visible = Boolean(claim) && app.dataset.foldState === "expanded";
  if (!visible) {
    focusBadge.hidden = true;
    focusBadge.textContent = "";
    focusBadge.removeAttribute("data-label-focus");
    focusBadge.removeAttribute("data-label-focus-claim");
    app.dataset.labelFocusShown = "0";
    return;
  }
  const total = claim.sources.length;
  focusBadge.textContent = `焦点 · ${claim.subject.id} · ` + (total ? `来源 ${total} 条` : "无来源记录");
  focusBadge.setAttribute("data-label-focus", "1");
  focusBadge.setAttribute("data-label-focus-claim", claim.id);
  focusBadge.setAttribute("data-source-count", String(total));
  focusBadge.hidden = false;
  app.dataset.labelFocusShown = "1";
}

function sourceKindLabel(kind) {
  if (kind === "file") return "文件";
  if (kind === "report") return "报告";
  if (kind === "event") return "事件";
  if (kind === "test") return "测试";
  if (kind === "decision") return "决策";
  return "其他";
}

function drawFocusSources() {
  relationLayer.textContent = "";
  relationLayer.setAttribute("data-relation-count", "0");
  relationLayer.setAttribute("data-source-count", "0");
  relationLayer.setAttribute("aria-hidden", "true");
  const id = app.dataset.selectedClaim;
  if (!id || app.dataset.foldState !== "expanded") return;
  const claim = claimById[id];
  const point = claimXY[id];
  if (!claim || !point) return;

  const slots = [
    { dx: 76, dy: -52 },
    { dx: 80, dy: 54 },
    { dx: -10, dy: -82 },
    { dx: -86, dy: -54 },
    { dx: -88, dy: 56 },
    { dx: -12, dy: 84 },
  ];
  const list = claim.sources;
  const shownCount = list.length > 6 ? 5 : list.length;
  for (let index = 0; index < shownCount; index += 1) {
    const entry = list[index];
    const ref = sourceRefOf(entry) || "（无引用）";
    const slot = slots[index];
    const end = {
      x: Math.min(972, Math.max(28, point.x + slot.dx)),
      y: Math.min(672, Math.max(28, point.y + slot.dy)),
    };
    el(
      "line",
      {
        x1: point.x.toFixed(1),
        y1: point.y.toFixed(1),
        x2: end.x.toFixed(1),
        y2: end.y.toFixed(1),
        class: "focus-source" + (entry && entry.dashed === true ? " dashed" : ""),
        "data-source-line": String(index),
      },
      relationLayer
    );
    el(
      "rect",
      {
        x: (end.x - 3.5).toFixed(1),
        y: (end.y - 3.5).toFixed(1),
        width: 7,
        height: 7,
        class: "source-node",
        "data-source-node": String(index),
        "data-source-ref": ref,
        "data-hit-target": "source",
      },
      relationLayer
    );
    el("title", {}, relationLayer.lastChild).textContent = `来源 · ${ref}`;
    if (index === 0) {
      el(
        "text",
        {
          x: (end.x + 8).toFixed(1),
          y: (end.y + 3).toFixed(1),
          class: "source-text",
        },
        relationLayer
      ).textContent = "来源";
    }
  }

  relationLayer.setAttribute("data-relation-count", String(shownCount));
  relationLayer.setAttribute("data-source-count", String(shownCount));
  relationLayer.setAttribute("aria-hidden", "false");
}

function drawRealEdges() {
  if (!edgeLayer || !D || !isV3Snapshot(D)) return;
  v3RelationNodes(D, relationEdges(D)).forEach((edge, index) => {
    if (!edge.sourceNode || !edge.targetNode || edge.unresolved === true) return;
    const source = claimXY[edge.source];
    const target = claimXY[edge.target];
    if (!source || !target) return;
    const sourceClaim = claimById[edge.source];
    const targetClaim = claimById[edge.target];
    if (!sourceClaim || !targetClaim) return;
    if (!claimInLens(sourceClaim) || !claimInLens(targetClaim)) return;
    el(
      "line",
      {
        x1: source.x.toFixed(1),
        y1: source.y.toFixed(1),
        x2: target.x.toFixed(1),
        y2: target.y.toFixed(1),
        class: "real-edge",
        "data-relation-real": "true",
        "data-relation-type": edge.type,
        "data-edge-source": edge.source,
        "data-edge-target": edge.target,
        "data-edge-index": String(index),
      },
      edgeLayer
    );
  });
}

function drawDemoEdges() {
  if (!edgeLayer) return;
  edgeLayer.textContent = "";
  drawRealEdges();
  if (!D || !demoRelationData.demo) {
    updateDemoEdgeHighlight();
    return;
  }
  demoRelationData.relations.forEach((relation, index) => {
    const sourceId = subjectToClaim[relation.sourceSubject];
    const targetId = subjectToClaim[relation.targetSubject];
    const source = claimXY[sourceId];
    const target = claimXY[targetId];
    if (!source || !target) return;
    const base = {
      class: "demo-edge",
      "data-relation-demo": "true",
      "data-relation-type": relation.kind,
      "data-edge-source": sourceId,
      "data-edge-target": targetId,
      "data-edge-index": String(index),
    };
    if (relation.kind === "implements") {
      const dx = target.x - source.x;
      const dy = target.y - source.y;
      const length = Math.hypot(dx, dy) || 1;
      const ox = (-dy / length) * 1.8;
      const oy = (dx / length) * 1.8;
      [1, -1].forEach((side) => {
        el(
          "line",
          {
            ...base,
            x1: (source.x + ox * side).toFixed(1),
            y1: (source.y + oy * side).toFixed(1),
            x2: (target.x + ox * side).toFixed(1),
            y2: (target.y + oy * side).toFixed(1),
          },
          edgeLayer
        );
      });
    } else {
      el(
        "line",
        {
          ...base,
          x1: source.x.toFixed(1),
          y1: source.y.toFixed(1),
          x2: target.x.toFixed(1),
          y2: target.y.toFixed(1),
        },
        edgeLayer
      );
    }
  });
  updateDemoEdgeHighlight();
}

function updateDemoEdgeHighlight() {
  if (!edgeLayer) return;
  const selected = app.dataset.selectedClaim || "";
  edgeLayer.querySelectorAll(".demo-edge, .real-edge").forEach((line) => {
    const source = line.getAttribute("data-edge-source");
    const target = line.getAttribute("data-edge-target");
    const incident =
      (selected && (source === selected || target === selected)) ||
      (hoverClaimId && (source === hoverClaimId || target === hoverClaimId));
    line.classList.toggle("is-incident", Boolean(incident));
  });
}

/* ----------------------------------------------------------------- roster */

function rosterSort(partition) {
  if (currentLens === "archive") return partition.slice().sort(byId);
  return partition.slice().sort(byAttention);
}

function renderRoster() {
  if (!D) return;
  rosterList.textContent = "";
  Object.keys(rowEls).forEach((key) => delete rowEls[key]);
  Object.keys(rosterClusterEls).forEach((key) => delete rosterClusterEls[key]);
  const list = lensClaims();
  const emphasized = rosterSort(emphasizedClaims());
  const dimmed = rosterSort(dimmedClaims());
  const ordered = emphasized.concat(dimmed);

  rosterCount.textContent = `镜 ${LENS_COUNT_LABELS[currentLens]} · 显示 ${emphasized.length} / ${list.length}`;
  rosterNote.textContent = "同族折叠：≥2 成员的族默认折叠，点击族名展开；灰显仍可点开卷宗";

  if (!ordered.length) {
    const empty = document.createElement("div");
    empty.className = "roster-row empty";
    const rid = document.createElement("span");
    rid.className = "rid";
    rid.textContent = "该镜暂无锚点";
    empty.appendChild(rid);
    rosterList.appendChild(empty);
    return;
  }

  const frag = document.createDocumentFragment();

  const createRow = (claim) => {
    const match = claimInView(claim);
    const row = document.createElement("div");
    row.className = "roster-row" + (match ? "" : " is-dimmed");
    row.setAttribute("data-roster-claim", claim.id);
    row.setAttribute("data-roster-lens", claim.lens);
    row.setAttribute("data-family", claim.family);
    row.setAttribute("data-emphasis", match ? "match" : "dim");
    row.setAttribute("role", "button");
    row.setAttribute("tabindex", "0");
    row.setAttribute("aria-label", `打开 ${claim.subject.id} 卷宗`);
    const idNode = document.createElement("span");
    idNode.className = "rid";
    idNode.textContent = claim.subject.id;
    idNode.title = claim.id;
    const status = document.createElement("span");
    status.className = "rst";
    status.textContent = shortStatus(claim);
    row.appendChild(idNode);
    row.appendChild(status);
    if (app.dataset.selectedClaim === claim.id) row.classList.add("is-selected");
    row.addEventListener("mouseenter", () => syncHover(claim.id, true));
    row.addEventListener("mouseleave", () => syncHover(claim.id, false));
    rowEls[claim.id] = row;
    return row;
  };

  const blocks = [];
  const clusterBlocks = new Map();
  ordered.forEach((claim, index) => {
    const key = claim.cluster_key || "";
    if (isClusterFoldable(key)) {
      if (!clusterBlocks.has(key)) {
        const block = { type: "cluster", key, claims: [], firstIndex: index };
        clusterBlocks.set(key, block);
        blocks.push(block);
      }
      clusterBlocks.get(key).claims.push(claim);
    } else {
      blocks.push({ type: "claim", claim, firstIndex: index });
    }
  });
  blocks.sort((left, right) => left.firstIndex - right.firstIndex);

  blocks.forEach((block) => {
    if (block.type === "claim") {
      frag.appendChild(createRow(block.claim));
      return;
    }
    const expanded = isClusterExpanded(block.key);
    const total = clusterCounts[block.key] || block.claims.length;
    const header = document.createElement("div");
    header.className = "roster-cluster";
    header.setAttribute("data-cluster-header", block.key);
    header.setAttribute("data-cluster-state", expanded ? "expanded" : "collapsed");
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "roster-cluster-toggle";
    toggle.setAttribute("data-cluster-toggle", block.key);
    toggle.setAttribute("aria-expanded", String(expanded));
    toggle.setAttribute(
      "title",
      expanded
        ? `同族折叠：收起 ${block.key}（${total} 个锚点）`
        : `展开同族：${block.key}（${total} 个锚点）`
    );
    toggle.setAttribute(
      "aria-label",
      `${expanded ? "同族折叠" : "展开同族"} ${block.key} ×${total}`
    );
    const caret = document.createElement("span");
    caret.className = "rct-caret";
    caret.setAttribute("aria-hidden", "true");
    caret.textContent = expanded ? "▾" : "▸";
    const keyNode = document.createElement("span");
    keyNode.className = "rct-key";
    keyNode.textContent = block.key;
    const countNode = document.createElement("span");
    countNode.className = "rct-count";
    countNode.textContent = `×${total}`;
    toggle.appendChild(caret);
    toggle.appendChild(keyNode);
    toggle.appendChild(countNode);
    header.appendChild(toggle);
    frag.appendChild(header);
    const memberRows = block.claims.map((claim) => {
      const row = createRow(claim);
      row.classList.toggle("is-cluster-hidden", !expanded);
      row.setAttribute("data-cluster-collapsed", expanded ? "0" : "1");
      frag.appendChild(row);
      return row;
    });
    rosterClusterEls[block.key] = {
      header,
      button: toggle,
      caret,
      keyNode,
      countNode,
      memberRows,
      totalCount: total,
    };
  });

  rosterList.appendChild(frag);
  syncRosterSelection();
}

function syncRosterSelection(scroll) {
  const selected = app.dataset.selectedClaim || "";
  Object.keys(rowEls).forEach((id) => {
    const row = rowEls[id];
    if (!row) return;
    const on = id === selected;
    row.classList.toggle("is-selected", on);
    if (on) row.setAttribute("aria-pressed", "true");
    else row.removeAttribute("aria-pressed");
  });
  if (scroll !== false && selected && rowEls[selected]) {
    rowEls[selected].scrollIntoView({ block: "nearest" });
  }
}

/* ------------------------------------------------------------------- fold */

function setFold(next, options) {
  if (!D) return;
  const force = Boolean(options && options.force);
  if (!force && app.dataset.foldState === next) return;
  const expanded = next === "expanded";
  app.dataset.foldState = next;
  const foldBtn = document.getElementById("foldBtn");
  const foldLabel = document.getElementById("foldLabel");
  const foldIcon = document.getElementById("foldIcon");
  if (foldBtn) {
    if (foldLabel) foldLabel.textContent = expanded ? "收纳" : "展开";
    if (foldIcon) {
      foldIcon.innerHTML = expanded
        ? '<path d="M4 14h6v6"/><path d="M20 10h-6V4"/><path d="M14 10l7-7"/><path d="M3 21l7-7"/>'
        : '<path d="M15 3h6v6"/><path d="M9 21H3v-6"/><path d="M21 3l-7 7"/><path d="M3 21l7-7"/>';
    }
    foldBtn.setAttribute("aria-expanded", String(expanded));
    foldBtn.title = "收纳/展开只改密度，不动筛选与视图";
  }
  expandedLayer.setAttribute("aria-hidden", expanded ? "false" : "true");
  if (labelLayer) labelLayer.style.opacity = expanded ? "1" : "0";
  if (!expanded) {
    labelLayer.textContent = "";
    relationLayer.textContent = "";
    relationLayer.setAttribute("data-relation-count", "0");
    if (focusBadge) {
      focusBadge.hidden = true;
      focusBadge.textContent = "";
    }
    closeDossier({ silent: true });
  }
  updateRoving();
  renderFocusBadge();
  if (expanded) {
    layout();
    drawFocusSources();
  }
  window.setTimeout(() => {
    layout();
    drawLeadersSafe();
  }, 60);
  applyLens();
  announce(
    expanded
      ? "已展开：三环、清单与标签"
      : "已收纳：保留三环与点云，清单、标签与来源辐条隐藏"
  );
}

/* ---------------------------------------------------------------- dossier */

function verdictText(claim) {
  if (claim.lens === "closed") return "已完成";
  if (claim.lens === "open") return "推进中";
  if (claim.lens === "unknown") return "需要独立考虑进展";
  return "已归档";
}

function sourceListOf(claim) {
  return claim.sources.map((entry) => {
    const ref = sourceRefOf(entry) || "";
    return {
      ref,
      kind: entry && typeof entry === "object" ? entry.kind || "" : "",
      dashed: entry && entry.dashed === true,
    };
  });
}

function basename(path) {
  const value = String(path || "");
  const index = value.lastIndexOf("/");
  return index >= 0 ? value.slice(index + 1) : value;
}

/* ---------------------------------------------------------- preview read */

function validDocumentRef(claim) {
  const ref = claim.document_ref;
  const root = D && typeof D.document_root === "string" ? D.document_root : "";
  if (typeof ref !== "string" || !ref || ref.length > 1000) return null;
  if (ref.indexOf("\\") >= 0) return null;
  if (/^[a-z][a-z0-9+.-]*:/i.test(ref)) return null;
  if (ref.charAt(0) === "/") return null;
  if (ref.split("/").indexOf("..") >= 0) return null;
  if (!HAS_REPO && (!root || ref.indexOf(root + "/") !== 0)) return null;
  if (HAS_REPO ? !/\.(md|json)$/i.test(ref) : !/\.md$/i.test(ref)) return null;
  return ref;
}

function encodeRepoPath(ref) {
  return (
    "/" +
    String(ref)
      .split("/")
      .map((segment) => encodeURIComponent(segment))
      .join("/")
  );
}

function stripMechanicalHeader(lines) {
  let index = 0;
  if (lines.length && /^#\s+/.test(lines[0])) index = 1;

  let probe = index;
  while (probe < lines.length && !lines[probe].trim()) probe += 1;
  if (probe < lines.length && /^```anchor-header\s*$/.test(lines[probe])) {
    let fenceEnd = -1;
    for (let cursor = probe + 1; cursor < lines.length; cursor += 1) {
      if (/^```\s*$/.test(lines[cursor])) {
        fenceEnd = cursor;
        break;
      }
    }
    if (fenceEnd >= 0) index = fenceEnd + 1;
  }

  while (index < lines.length && !lines[index].trim()) index += 1;
  return index;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (ch) => {
    if (ch === "&") return "&amp;";
    if (ch === "<") return "&lt;";
    if (ch === ">") return "&gt;";
    if (ch === '"') return "&quot;";
    return "&#39;";
  });
}

function safeHref(url) {
  return /^(https?:\/\/|\/(?!\/)|\.{1,2}\/|#)/i.test(url) ? url : null;
}

function renderInlineMarkdown(text) {
  let safe = escapeHtml(text);
  const codes = [];
  safe = safe.replace(/`([^`]+)`/g, (match, code) => {
    codes.push(code);
    return `\u0000C${codes.length - 1}\u0000`;
  });
  safe = safe.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (match, label, href) => {
    const target = safeHref(href);
    if (!target) return label;
    return `<a href="${target}" rel="noopener noreferrer">${label}</a>`;
  });
  safe = safe.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  safe = safe.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  safe = safe.replace(/(^|[^\w])_([^_\n]+)_/g, "$1<em>$2</em>");
  safe = safe.replace(/\u0000C(\d+)\u0000/g, (match, index) => `<code>${codes[Number(index)]}</code>`);
  return safe;
}

function appendInlineMarkdown(parent, text) {
  const html = renderInlineMarkdown(text);
  if (!html) return;
  const holder = document.createElement("span");
  holder.innerHTML = html;
  while (holder.firstChild) parent.appendChild(holder.firstChild);
}

function markdownFragment(lines) {
  const frag = document.createDocumentFragment();
  let index = 0;
  const blockStart = (line) =>
    /^```/.test(line) ||
    /^(#{1,6})\s+/.test(line) ||
    /^\s*>/.test(line) ||
    /^\s*[-*+]\s+/.test(line) ||
    /^\s*\d+[.)]\s+/.test(line);

  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) {
      index += 1;
      continue;
    }

    if (/^```/.test(line)) {
      index += 1;
      const codeLines = [];
      while (index < lines.length && !/^```\s*$/.test(lines[index])) {
        codeLines.push(lines[index]);
        index += 1;
      }
      if (index < lines.length) index += 1;
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      code.textContent = codeLines.join("\n");
      pre.appendChild(code);
      frag.appendChild(pre);
      continue;
    }

    const heading = /^(#{1,6})\s+(.*)$/.exec(line);
    if (heading) {
      const node = document.createElement("h" + heading[1].length);
      appendInlineMarkdown(node, heading[2].trim());
      frag.appendChild(node);
      index += 1;
      continue;
    }

    if (/^\s*>/.test(line)) {
      const quoteLines = [];
      while (index < lines.length && /^\s*>/.test(lines[index])) {
        quoteLines.push(lines[index].replace(/^\s*>\s?/, ""));
        index += 1;
      }
      const quote = document.createElement("blockquote");
      let paragraph = [];
      quoteLines.forEach((quoteLine) => {
        if (!quoteLine.trim()) {
          if (paragraph.length) {
            const p = document.createElement("p");
            appendInlineMarkdown(p, paragraph.join(" "));
            quote.appendChild(p);
            paragraph = [];
          }
        } else {
          paragraph.push(quoteLine);
        }
      });
      if (paragraph.length) {
        const p = document.createElement("p");
        appendInlineMarkdown(p, paragraph.join(" "));
        quote.appendChild(p);
      }
      frag.appendChild(quote);
      continue;
    }

    if (/^\s*[-*+]\s+/.test(line)) {
      const list = document.createElement("ul");
      while (index < lines.length && /^\s*[-*+]\s+/.test(lines[index])) {
        const item = document.createElement("li");
        appendInlineMarkdown(item, lines[index].replace(/^\s*[-*+]\s+/, ""));
        list.appendChild(item);
        index += 1;
      }
      frag.appendChild(list);
      continue;
    }

    if (/^\s*\d+[.)]\s+/.test(line)) {
      const list = document.createElement("ol");
      while (index < lines.length && /^\s*\d+[.)]\s+/.test(lines[index])) {
        const item = document.createElement("li");
        appendInlineMarkdown(item, lines[index].replace(/^\s*\d+[.)]\s+/, ""));
        list.appendChild(item);
        index += 1;
      }
      frag.appendChild(list);
      continue;
    }

    const paragraph = [];
    while (index < lines.length && lines[index].trim() && !blockStart(lines[index])) {
      paragraph.push(lines[index]);
      index += 1;
    }
    if (paragraph.length) {
      const p = document.createElement("p");
      paragraph.forEach((textLine, offset) => {
        if (offset) p.appendChild(document.createElement("br"));
        appendInlineMarkdown(p, textLine);
      });
      frag.appendChild(p);
    } else {
      index += 1;
    }
  }

  return frag;
}

function clearPreviewTrace(body) {
  if (!body) return;
  body.removeAttribute("data-preview-start");
  body.removeAttribute("data-preview-end");
  body.removeAttribute("data-preview-lines");
}

function previewUnavailable() {
  const body = document.getElementById("dosPreviewBody");
  if (!body) return;
  body.dataset.previewState = "unavailable";
  body.textContent = "正文摘录需本地服务，当前不可读取";
  clearPreviewTrace(body);
  const more = document.getElementById("dosPreviewMore");
  if (more) more.hidden = true;
}

function renderPreview(claim, append) {
  const body = document.getElementById("dosPreviewBody");
  const more = document.getElementById("dosPreviewMore");
  if (!body) return;
  if (preview.claimId !== claim.id) return;

  if (!append) {
    preview.lines = [];
    preview.next = preview.start;
    body.textContent = "";
  }

  const end = Math.min(preview.source.length, preview.next + PREVIEW_LINES);
  const chunk = preview.source.slice(preview.next, end);
  preview.next = end;
  preview.lines = preview.lines.concat(chunk);

  body.dataset.previewState = "ready";
  if (!preview.lines.length) {
    body.textContent = "正文为空";
    clearPreviewTrace(body);
    if (more) more.hidden = true;
    return;
  }

  body.textContent = "";
  body.appendChild(markdownFragment(preview.lines));
  body.dataset.previewStart = String(preview.start + 1);
  body.dataset.previewEnd = String(preview.next);
  body.dataset.previewLines = String(preview.lines.length);

  const reachedEnd = preview.next >= preview.source.length;
  const hitMax = preview.lines.length >= PREVIEW_MAX;
  if (more) more.hidden = reachedEnd || hitMax;
}

function loadPreview(claim) {
  previewAbort?.abort();
  previewAbort = null;
  preview = {
    claimId: claim.id,
    source: [],
    lines: [],
    next: 0,
    start: 0,
    total: 0,
  };
  const body = document.getElementById("dosPreviewBody");
  const more = document.getElementById("dosPreviewMore");
  if (more) more.hidden = true;
  if (body) {
    body.dataset.previewState = "loading";
    body.textContent = "正在读取原文…";
    clearPreviewTrace(body);
  }
  if (!D || typeof D.generated_at !== "string") {
    previewUnavailable();
    return;
  }
  const key = previewKey(claim);
  const cached = previewCache.get(key);
  if (cached) {
    preview.source = cached.source;
    preview.start = cached.start;
    preview.total = cached.source.length;
    renderPreview(claim, false);
    return;
  }
  const ref = validDocumentRef(claim);
  if (!ref) {
    previewUnavailable();
    return;
  }
  if (location.protocol !== "http:" && location.protocol !== "https:") {
    previewUnavailable();
    return;
  }
  const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
  previewAbort = controller;
  const timer = controller ? window.setTimeout(() => controller.abort(), 5000) : null;
  const previewUrl = HAS_REPO
    ? `${REPO_FILE_URL}?repo=${encodeURIComponent(REPO_PARAM)}&path=${encodeURIComponent(ref)}`
    : encodeRepoPath(ref);
  fetch(previewUrl, { cache: "no-store", signal: controller ? controller.signal : undefined })
    .then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.text();
    })
    .then((text) => {
      window.clearTimeout(timer);
      const clean = text.replace(/^\uFEFF/, "");
      const lines = clean.replace(/\r\n?/g, "\n").split("\n");
      if (lines.length > 1 && lines[lines.length - 1] === "") lines.pop();
      const start = stripMechanicalHeader(lines);
      previewCache.set(key, { source: lines, start });
      if (preview.claimId !== claim.id) return;
      preview.source = lines;
      preview.start = start;
      preview.total = lines.length;
      renderPreview(claim, false);
    })
    .catch(() => {
      window.clearTimeout(timer);
      if (preview.claimId !== claim.id) return;
      previewUnavailable();
    });
}

function previewKey(claim) {
  return `${REPO_PARAM}@${claim.id}@${D ? D.generated_at : ""}`;
}

/* -------------------------------------------------------------- dossier */

function hostAllowsOpenDocument() {
  if (!isEmbedded) return false;
  if (
    hostCapabilities &&
    typeof hostCapabilities === "object" &&
    hostCapabilities.openDocument === false
  ) {
    return false;
  }
  return true;
}

function paintDocButton(claim) {
  const button = document.getElementById("dosDocLink");
  const note = document.getElementById("dosDocNote");
  if (!button) return;
  const hasDoc = Boolean(claim && claim.document_ref);
  const canOpen = hostAllowsOpenDocument();
  button.textContent = "阅读卷宗";
  button.disabled = !hasDoc || !canOpen;
  button.setAttribute("aria-disabled", String(button.disabled));
  button.setAttribute(
    "data-document-ref",
    claim && claim.document_ref ? claim.document_ref : ""
  );
  button.setAttribute(
    "aria-label",
    hasDoc && !canOpen ? "阅读卷宗（需在 Cherry IDE 中打开）" : "阅读卷宗"
  );
  button.title = !hasDoc
    ? "该锚点没有文档路径"
    : canOpen
      ? `在 IDE 中打开 ${claim.document_ref}`
      : "需在 Cherry IDE 中打开";

  if (!note) return;
  let text = "";
  if (hasDoc && docState === "pending") text = "正在打开…";
  else if (hasDoc && docState === "failed") text = "IDE 未能定位，已复制路径并保留页面";
  else if (hasDoc && docState === "ok") text = "已交给 IDE";
  note.textContent = text;
  note.hidden = !text;
}

const OBJECT_RELATION_EXCLUDED = new Set([
  "part_of",
  "at_time",
  "owned_by",
  "evidences",
  "shares_source",
]);

function anchorNodeSet(snapshot) {
  const nodes = new Set();
  if (isV3Snapshot(snapshot)) {
    (Array.isArray(snapshot.members) ? snapshot.members : []).forEach((member) => {
      if (member && typeof member === "object") nodes.add(anchorNodeId({ raw: member }));
    });
    return nodes;
  }
  const views = snapshot && typeof snapshot.views === "object" && snapshot.views ? snapshot.views : {};
  Object.keys(views).forEach((key) => {
    const view = views[key];
    if (!view || !Array.isArray(view.nodes)) return;
    view.nodes.forEach((node) => {
      if (node && node.kind === "anchor" && typeof node.id === "string") nodes.add(node.id);
    });
  });
  return nodes;
}

function normalizeDemoRelations(payload, snapshot) {
  const empty = { demo: false, relations: [], rejected: [], note: "" };
  if (
    !payload ||
    typeof payload !== "object" ||
    payload.schema !== "hsg-demo-relations/v1" ||
    payload.demo !== true
  ) {
    return empty;
  }
  const anchorNodes = anchorNodeSet(snapshot);
  const bySubject = new Map();
  (snapshot.members || []).forEach((member) => {
    const subject = member.subject && member.subject.id ? member.subject.id : member.id;
    bySubject.set(subject, { claimId: member.id, node: anchorNodeId({ raw: member }) });
  });
  const relations = [];
  const rejected = [];
  const seen = new Set();
  (payload.relations || []).forEach((relation) => {
    if (!relation || relation.demo !== true) return;
    const source = bySubject.get(relation.source);
    const target = bySubject.get(relation.target);
    const kind =
      typeof relation.type === "string"
        ? relation.type
        : typeof relation.kind === "string"
          ? relation.kind
          : "";
    if (
      !source ||
      !target ||
      !kind ||
      source.node === target.node ||
      !anchorNodes.has(source.node) ||
      !anchorNodes.has(target.node)
    ) {
      rejected.push(relation);
      return;
    }
    const key = `${kind}\u0000${source.node}\u0000${target.node}`;
    if (seen.has(key)) return;
    seen.add(key);
    relations.push({
      demo: true,
      kind,
      source: source.node,
      target: target.node,
      sourceSubject: relation.source,
      targetSubject: relation.target,
      sourceClaim: source.claimId,
      targetClaim: target.claimId,
    });
  });
  return {
    demo: true,
    note: typeof payload.note === "string" ? payload.note : "",
    relations,
    rejected,
  };
}

/**
 * Pure: count anchor↔anchor semantic object relations from every view graph,
 * plus optional demo relations marked `demo:true`.
 * Strict node-set: both endpoints must be declared as `kind=anchor` nodes in
 * one of `views[].nodes`; prefix-only ghost edges are unresolved, not counted.
 * Structural/derived/source/authority edges and self-loops are excluded.
 * `refines` counts only when both endpoints are anchors. Duplicates across
 * views and between real/demo are counted once; each edge adds 1 per endpoint.
 */
function v3RelationNodes(snapshot, edges) {
  const nodeById = new Map();
  (Array.isArray(snapshot.members) ? snapshot.members : []).forEach((member) => {
    if (!member || typeof member !== "object") return;
    const node = anchorNodeId({ raw: member });
    [member.anchor_id, member.id, member.claim_id].forEach((id) => {
      if (typeof id === "string" && id && !nodeById.has(id)) nodeById.set(id, node);
    });
  });
  return edges.map((edge) => ({
    ...edge,
    sourceNode: nodeById.get(edge.source) || "",
    targetNode: nodeById.get(edge.target) || "",
  }));
}

function objectRelationStats(snapshot, demoRelations) {
  const anchorNodes = anchorNodeSet(snapshot);

  const seen = new Set();
  const byType = {};
  const byAnchor = {};
  let count = 0;
  let unresolved = 0;
  let selfLoops = 0;

  if (isV3Snapshot(snapshot)) {
    v3RelationNodes(snapshot, relationEdges(snapshot)).forEach((edge) => {
      const kind = typeof edge.type === "string" ? edge.type : "";
      if (!kind || OBJECT_RELATION_EXCLUDED.has(kind)) return;
      const dedupeKey = `${kind}\u0000${edge.sourceNode}\u0000${edge.targetNode}`;
      if (seen.has(dedupeKey)) return;
      seen.add(dedupeKey);
      if (!edge.sourceNode || !edge.targetNode) {
        unresolved += 1;
        return;
      }
      if (edge.sourceNode === edge.targetNode) {
        selfLoops += 1;
        return;
      }
      if (edge.unresolved === true) {
        unresolved += 1;
        return;
      }
      count += 1;
      byType[kind] = (byType[kind] || 0) + 1;
      byAnchor[edge.sourceNode] = (byAnchor[edge.sourceNode] || 0) + 1;
      byAnchor[edge.targetNode] = (byAnchor[edge.targetNode] || 0) + 1;
    });
  } else {
    const views = snapshot && typeof snapshot.views === "object" && snapshot.views ? snapshot.views : {};
    Object.keys(views).forEach((key) => {
      const view = views[key];
      if (!view || !Array.isArray(view.edges)) return;
      view.edges.forEach((edge) => {
        if (!edge || typeof edge.source !== "string" || typeof edge.target !== "string") return;
        const kind = typeof edge.kind === "string" ? edge.kind : "";
        if (!kind || OBJECT_RELATION_EXCLUDED.has(kind)) return;
        const dedupeKey = `${kind}\u0000${edge.source}\u0000${edge.target}`;
        if (seen.has(dedupeKey)) return;
        seen.add(dedupeKey);
        if (edge.source === edge.target) {
          selfLoops += 1;
          return;
        }
        if (!anchorNodes.has(edge.source) || !anchorNodes.has(edge.target)) {
          unresolved += 1;
          return;
        }
        count += 1;
        byType[kind] = (byType[kind] || 0) + 1;
        byAnchor[edge.source] = (byAnchor[edge.source] || 0) + 1;
        byAnchor[edge.target] = (byAnchor[edge.target] || 0) + 1;
      });
    });
  }

  const real = {
    count,
    byType: { ...byType },
    byAnchor: { ...byAnchor },
    unresolved,
    selfLoops,
  };
  const demo = { count: 0, byType: {}, byAnchor: {}, unresolved: 0, selfLoops: 0, duplicates: 0 };
  const demoSeen = new Set();
  (Array.isArray(demoRelations) ? demoRelations : []).forEach((relation) => {
    if (!relation || relation.demo !== true) return;
    if (!anchorNodes.has(relation.source) || !anchorNodes.has(relation.target)) {
      demo.unresolved += 1;
      return;
    }
    if (relation.source === relation.target) {
      demo.selfLoops += 1;
      return;
    }
    const dedupeKey = `${relation.kind}\u0000${relation.source}\u0000${relation.target}`;
    if (seen.has(dedupeKey) || demoSeen.has(dedupeKey)) {
      demo.duplicates += 1;
      return;
    }
    demoSeen.add(dedupeKey);
    demo.count += 1;
    demo.byType[relation.kind] = (demo.byType[relation.kind] || 0) + 1;
    demo.byAnchor[relation.source] = (demo.byAnchor[relation.source] || 0) + 1;
    demo.byAnchor[relation.target] = (demo.byAnchor[relation.target] || 0) + 1;
  });

  const totalByType = { ...byType };
  Object.keys(demo.byType).forEach((kind) => {
    totalByType[kind] = (totalByType[kind] || 0) + demo.byType[kind];
  });
  const totalByAnchor = { ...byAnchor };
  Object.keys(demo.byAnchor).forEach((anchor) => {
    totalByAnchor[anchor] = (totalByAnchor[anchor] || 0) + demo.byAnchor[anchor];
  });

  return {
    count: real.count + demo.count,
    byType: totalByType,
    byAnchor: totalByAnchor,
    unresolved: real.unresolved + demo.unresolved,
    selfLoops: real.selfLoops + demo.selfLoops,
    real,
    demo,
  };
}

function isV2Snapshot(snapshot) {
  return !!snapshot && snapshot.schema === "hsg-real-snapshot/v2";
}

function isV3Snapshot(snapshot) {
  return !!snapshot && snapshot.schema === "hsg-real-snapshot/v3";
}

function v2DeclaredLine(snapshot) {
  const summary = declaredRelationSummary(snapshot);
  if (!summary.total) return "0 条对象关系（v2 未声明关系）";
  return `${summary.total} 条声明关系（v2） · 已解析 ${summary.resolved} / 未解析 ${summary.unresolved}`;
}

function relationSummary(stats, snapshot) {
  if (!stats || !stats.count) {
    if (isV2Snapshot(snapshot)) return v2DeclaredLine(snapshot);
    return "0 条对象关系（本批尚未记录）";
  }
  const demoCount = stats.demo ? stats.demo.count : 0;
  const realCount = stats.real ? stats.real.count : stats.count;
  const head =
    demoCount > 0
      ? `${stats.count} 条对象关系（样例）`
      : `${stats.count} 条对象关系（跨 ${Object.keys(stats.byAnchor).length} 个锚点）`;
  const split = demoCount > 0 ? ` · 样例 ${demoCount} / 真实 ${realCount} / 待正式录入` : "";
  const types = Object.keys(stats.byType)
    .sort()
    .map((kind) => `${kind} ${stats.byType[kind]}`)
    .join(" · ");
  return `${head}${split}${types ? ` · ${types}` : ""}`;
}

function anchorNodeId(claim) {
  const raw = claim && claim.raw ? claim.raw : {};
  const anchor = raw.anchor_id || raw.id || (claim && claim.id) || "";
  if (raw.generation === undefined || raw.generation === null) return `anchor:${anchor}`;
  return `anchor:${anchor}@${raw.generation}`;
}

function paintDossier(claim) {
  const name = String(claim.subject.id || claim.id);
  const nameNode = document.getElementById("dosName");
  nameNode.textContent = name;
  nameNode.title = claim.id;

  document.getElementById("dosIdentityId").textContent = claim.subject.id || claim.id;
  document.getElementById("dosIdentityView").textContent = VIEW_LABELS[familyView(claim)];

  const relationIndex = objectRelationStats(D, demoRelationData.relations);
  const anchorKey = anchorNodeId(claim);
  const relations = relationIndex.byAnchor[anchorKey] || 0;
  const demoRelations = relationIndex.demo.byAnchor[anchorKey] || 0;
  const realRelations = relationIndex.real.byAnchor[anchorKey] || 0;
  const isV2 = isV2Snapshot(D);
  const memberDeclared = isV2 ? memberRelations(claim.raw, D) : [];
  const hasV2Declarations = declaredRelationSummary(D).total > 0;
  let relationText;
  if (!relations) {
    if (!isV2) {
      relationText = "0 条对象关系（本批尚未记录）";
    } else if (memberDeclared.length > 0) {
      relationText = `${memberDeclared.length} 条声明关系（v2） · 快照视图未生成边`;
    } else {
      relationText = "0 条对象关系（v2 未声明关系）";
    }
  } else if (demoRelations > 0) {
    relationText = isV2
      ? `${relations} 条对象关系（样例） · 样例 ${demoRelations} / 真实 ${realRelations}${
          hasV2Declarations ? ` / v2 声明 ${memberDeclared.length} 条` : " · 0 条对象关系（v2 未声明关系）"
        }`
      : `${relations} 条对象关系（样例） · 样例 ${demoRelations} / 真实 ${realRelations} / 待正式录入`;
  } else {
    relationText = `${relations} 条对象关系 · 真实 ${realRelations}`;
  }
  document.getElementById("dosRelation").textContent = relationText;

  const pill = document.getElementById("dosPill");
  pill.textContent = claim.display_status;
  pill.className = "pill " + claim.lens;
  document.getElementById("dosVerdict").textContent = verdictText(claim);

  const docPath = document.getElementById("dosDocPath");
  docPath.textContent = claim.document_ref ? basename(claim.document_ref) : "无文档";
  docPath.title = claim.document_ref || "";

  const list = sourceListOf(claim);
  const countNode = document.getElementById("dosSourcesCount");
  if (countNode) countNode.textContent = String(list.length);
  const box = document.getElementById("dosSources");
  if (box) box.textContent = "";
  const details = document.getElementById("dosSourcesDetails");
  if (details) details.open = false;

  docState = "idle";
  paintDocButton(claim);

  document.querySelector("[data-dos-action='copy']").setAttribute("data-copy-value", claim.id);
  const copyPath = document.querySelector("[data-dos-action='copy-path']");
  if (copyPath) copyPath.setAttribute("data-copy-value", claim.document_ref);
  document.getElementById("dossier").setAttribute("data-claim", claim.id);

  loadPreview(claim);
}

function renderSources(claim) {
  const box = document.getElementById("dosSources");
  if (!box) return;
  box.textContent = "";
  const list = sourceListOf(claim);
  if (!list.length) {
    const empty = document.createElement("div");
    empty.className = "dos-source-row";
    const note = document.createElement("span");
    note.className = "dos-source-ref";
    note.textContent = "无来源记录";
    empty.appendChild(note);
    box.appendChild(empty);
    return;
  }
  list.forEach((item) => {
    const row = document.createElement("div");
    row.className = "dos-source-row";
    const kind = document.createElement("span");
    kind.className = "dos-source-kind";
    kind.textContent = sourceKindLabel(item.kind);
    const ref = document.createElement("span");
    ref.className = "dos-source-ref";
    ref.textContent = item.ref || "（无引用）";
    ref.title = item.ref || "";
    const copy = document.createElement("button");
    copy.type = "button";
    copy.setAttribute("data-dos-action", "copy-source");
    copy.setAttribute("data-copy-value", item.ref || "");
    copy.textContent = "复制";
    row.appendChild(kind);
    row.appendChild(ref);
    row.appendChild(copy);
    box.appendChild(row);
  });
}

function openDossier(id, trigger, options) {
  const claim = claimById[id];
  if (!claim) return;
  if (!claimInView(claim)) return;
  lastTrigger = trigger || claimEls[id] || null;
  app.setAttribute("data-selected-claim", id);
  Object.keys(claimEls).forEach((key) => {
    claimEls[key].classList.toggle("is-selected", key === id);
  });
  paintDossier(claim);
  drawFocusSources();
  updateDemoEdgeHighlight();
  const dossier = document.getElementById("dossier");
  dossier.hidden = false;
  app.classList.add("detail-open");
  updateRoving();
  syncRosterSelection();
  layout();
  window.setTimeout(() => {
    layout();
    drawLeadersSafe();
  }, 60);
  if (!(options && options.silent)) {
    document.getElementById("dosName").focus();
    announce("已打开卷宗 " + claim.subject.id);
  }
}

function closeDossier(options) {
  const dossier = document.getElementById("dossier");
  if (!dossier || dossier.hidden) return;
  dossier.hidden = true;
  app.classList.remove("detail-open");
  app.setAttribute("data-selected-claim", "");
  updateDemoEdgeHighlight();
  relationLayer.textContent = "";
  relationLayer.setAttribute("data-relation-count", "0");
  relationLayer.setAttribute("data-source-count", "0");
  relationLayer.setAttribute("aria-hidden", "true");
  Object.keys(claimEls).forEach((key) => {
    claimEls[key].classList.remove("is-selected");
  });
  if (previewAbort) {
    previewAbort.abort();
    previewAbort = null;
  }
  docState = "idle";
  pendingDoc = null;
  syncRosterSelection(false);
  const foldBtn = document.getElementById("foldBtn");
  const target =
    lastTrigger && document.contains(lastTrigger) && shown(lastTrigger) ? lastTrigger : foldBtn;
  updateRoving();
  renderFocusBadge();
  layout();
  window.setTimeout(() => {
    layout();
    if (target && target.focus) target.focus();
  }, 60);
  if (!(options && options.silent)) announce("已关闭卷宗");
}

/* ------------------------------------------------------------------ stats */

function statsLine(text, stat) {
  const line = document.createElement("div");
  line.className = "stats-line";
  if (stat) line.setAttribute("data-stat", stat);
  line.textContent = text;
  return line;
}

function statsSection(title, children) {
  const section = document.createElement("div");
  section.className = "stats-section";
  const heading = document.createElement("h3");
  heading.textContent = title;
  section.appendChild(heading);
  children.forEach((child) => section.appendChild(child));
  return section;
}

function renderStats() {
  if (!D || !statsBody) return;
  statsBody.textContent = "";
  const byLens = lensCountsOf(claims);
  const views = viewCounts();
  const source = sourceStats(D);
  const relationStats = objectRelationStats(D, demoRelationData.relations);
  const critical = criticalClusters();
  const criticalText = critical.length
    ? `${critical.length}（${critical.map((cluster) => clusterLabel(cluster)).join(" · ")}）`
    : "0";

  statsBody.appendChild(
    statsSection("项目进展", [
      statsLine(
        `${claims.length} 总 · 已闭 ${byLens.closed} · 未闭 ${byLens.open} · 不可判 ${byLens.unknown} · 归档带 ${byLens.archived}`,
        "progress"
      ),
      statsLine(
        `全局 ${claims.length} · 未闭合镜 ${byLens.open + byLens.unknown} · 归档镜 ${byLens.closed + byLens.archived}`,
        "lens"
      ),
    ])
  );
  statsBody.appendChild(
    statsSection("项目结构", [
      statsLine(
        `${views.state} 状态锚点 · ${views.craft} 工艺锚点 · ${views.other} 其他锚点 · 当前视图 ${views.global}`,
        "structure"
      ),
    ])
  );
  const relationChildren = [statsLine(relationSummary(relationStats, D), "relations")];
  if (relationStats.demo.count > 0) {
    relationChildren.push(
      statsLine(
        `样例关系：真实 ${relationStats.real.count} 条，待正式录入`,
        "relations-note"
      )
    );
  }
  if (isV2Snapshot(D)) {
    relationChildren.push(statsLine(v2DeclaredLine(D), "relations-declared"));
  }
  statsBody.appendChild(statsSection("关联", relationChildren));
  statsBody.appendChild(
    statsSection("来源", [
      statsLine(`引用 ${source.refs} 条 · ${source.unique} 个不同来源`, "sources"),
    ])
  );
  statsBody.appendChild(
    statsSection("关键缺口", [statsLine(criticalText, "critical")])
  );
}

function openStats() {
  if (!statsSheet) return;
  renderStats();
  statsSheet.hidden = false;
  statsBtn.setAttribute("aria-expanded", "true");
  const close = document.getElementById("statsClose");
  if (close) close.focus();
}

function closeStats() {
  if (!statsSheet || statsSheet.hidden) return;
  statsSheet.hidden = true;
  statsBtn.setAttribute("aria-expanded", "false");
  statsBtn.focus();
}

/* ------------------------------------------------------------------ views */

function setView(view) {
  if (!D || VIEW_KEYS.indexOf(view) < 0 || view === currentView) return;
  currentView = view;
  app.dataset.view = view;
  renderViews();
  const selected = app.dataset.selectedClaim;
  if (selected && claimById[selected] && !claimInView(claimById[selected])) {
    closeDossier();
  }
  applyLens();
  renderOverview();
  announce(`切换到${VIEW_LABELS[view]}视图`);
}

/* ---------------------------------------------------------------- refresh */

function refreshLabelText(state) {
  if (state === "probing") return "锚点轨迹更新";
  if (state === "running") return "更新中…";
  if (state === "ok") return `已更新 · ${shortTime(D ? D.generated_at : "")}`;
  if (state === "refused") return "更新被拒绝";
  if (state === "timeout") return "更新超时";
  if (state === "failed") return "更新失败";
  return "锚点轨迹更新";
}

function refreshIssueText(state, code) {
  const prefix = state === "refused" ? "更新被拒绝" : state === "timeout" ? "更新超时" : "更新失败";
  const detail = code ? String(code) : "";
  return detail ? `${prefix}：${detail}` : prefix;
}

function setRefreshState(state, hint) {
  refreshState = state;
  if (!refreshBtn) return;
  refreshBtn.setAttribute("data-refresh-state", state);
  if (refreshLabel) refreshLabel.textContent = refreshLabelText(state);
  else refreshBtn.textContent = refreshLabelText(state);
  const blocked = state === "running" || state === "unavailable" || state === "probing";
  refreshBtn.disabled = blocked;
  refreshBtn.setAttribute("aria-disabled", String(blocked));
  refreshBtn.setAttribute("aria-busy", state === "running" || state === "probing" ? "true" : "false");
  const issueStates = ["refused", "failed", "timeout"];
  const showHint = state === "unavailable" || issueStates.indexOf(state) >= 0;
  const defaultTitle = "重新扫描当前批并重算派生快照";
  let issueText = "";
  if (state === "unavailable") issueText = hint || "更新未接线：需 serve.py";
  else if (issueStates.indexOf(state) >= 0) issueText = refreshIssueText(state, hint);
  if (refreshHint) {
    refreshHint.hidden = !showHint;
    if (showHint) refreshHint.textContent = issueText;
  }
  refreshBtn.title = showHint ? issueText : defaultTitle;
}

function probeRefreshEndpoint() {
  if (location.protocol !== "http:" && location.protocol !== "https:") return Promise.resolve("unavailable");
  const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
  const timer = controller ? window.setTimeout(() => controller.abort(), 2000) : null;
  return fetch(REFRESH_URL, { cache: "no-store", signal: controller ? controller.signal : undefined })
    .then((response) => {
      window.clearTimeout(timer);
      return response.status === 404 ? "unavailable" : "idle";
    })
    .catch(() => {
      window.clearTimeout(timer);
      return "unavailable";
    });
}

function ensureRefreshProbe() {
  if (refreshProbed) return;
  refreshProbed = true;
  if (USE_PROKARYON) {
    // The bridge snapshot is read-only; POST /api/refresh would rebuild the
    // static H-14 image and would be a fake "system updated" signal.
    setRefreshState("unavailable", "生产 snapshot 为只读；不触发静态重建");
    return;
  }
  setRefreshState("probing");
  probeRefreshEndpoint().then((result) => {
    if (result === "unavailable") {
      setRefreshState("unavailable", "更新未接线：需 serve.py");
    } else if (refreshState === "probing") {
      setRefreshState("idle");
    }
  });
}

function resetRefreshIdleLater() {
  window.clearTimeout(refreshIdleTimer);
  refreshIdleTimer = window.setTimeout(() => {
    if (refreshState === "ok") setRefreshState("idle");
  }, 8000);
}

function refreshSnapshot() {
  if (refreshState === "running" || refreshState === "unavailable" || refreshState === "probing") return;
  window.clearTimeout(refreshIdleTimer);
  const protocol = location.protocol;
  if (protocol !== "http:" && protocol !== "https:") {
    setRefreshState("unavailable", "更新未接线：需 serve.py");
    announce("更新不可用：需要通过本地服务打开页面");
    return;
  }
  refreshStartedAt = Date.now();
  refreshLastState = "running";
  refreshLastChangeAt = Date.now();
  setRefreshState("running");

  fetch(REFRESH_URL, { method: "POST", cache: "no-store" })
    .then((response) => {
      if (response.status === 404) {
        setRefreshState("unavailable", "更新未接线：需 serve.py");
        return null;
      }
      if (response.status === 403) {
        setRefreshState("failed", "HTTP_403");
        return null;
      }
      if (response.status === 202 || response.status === 409 || response.status === 200) {
        return response.json().then((job) => {
          refreshLastState = job && job.state ? job.state : "running";
          refreshLastChangeAt = Date.now();
          schedulePoll(800);
          return job;
        });
      }
      setRefreshState("failed", "HTTP_" + response.status);
      return null;
    })
    .catch(() => {
      setRefreshState("failed", "NETWORK");
    });
}

function schedulePoll(delay) {
  window.clearTimeout(refreshPollTimer);
  refreshPollTimer = window.setTimeout(pollRefresh, delay);
}

function pollRefresh() {
  if (refreshState !== "running") return;
  if (Date.now() - refreshStartedAt > 120000) {
    setRefreshState("timeout");
    announce("更新超时，未确认结果");
    return;
  }
  const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
  const timer = controller ? window.setTimeout(() => controller.abort(), 4000) : null;
  fetch(REFRESH_URL, { cache: "no-store", signal: controller ? controller.signal : undefined })
    .then((response) => {
      if (response.status === 204) {
        setRefreshState("failed", "NO_JOB");
        return null;
      }
      return response.json();
    })
    .then((job) => {
      window.clearTimeout(timer);
      if (!job) return;
      const state = job.state || "running";
      if (state !== refreshLastState) {
        refreshLastState = state;
        refreshLastChangeAt = Date.now();
      }
      if (state === "running") {
        schedulePoll(800);
        return;
      }
      if (state === "ok") {
        previewCache.clear();
        loadSnapshot()
          .then((loaded) => {
            sourceMode = loaded.mode;
            sourceNotice = loaded.notice;
            start(loaded.data);
            setRefreshState("ok");
            postToHost({
              v: HOST_PROTOCOL_V,
              type: "hsg:refreshed",
              generated_at: loaded.data.generated_at,
              counts: summaryOf(),
            });
            resetRefreshIdleLater();
          })
          .catch(() => {
            setRefreshState("failed");
          });
        return;
      }
      if (state === "refused") {
        setRefreshState("refused", job.error_code);
        return;
      }
      if (state === "timeout") {
        setRefreshState("timeout", job.error_code);
        return;
      }
      setRefreshState("failed", job.error_code);
    })
    .catch(() => {
      window.clearTimeout(timer);
      schedulePoll(800);
    });
}

/* ------------------------------------------------------------- host bridge */

function postToHost(message) {
  if (!isEmbedded) return;
  try {
    window.parent.postMessage(message, hostOrigin || "*");
  } catch (error) {
    /* parent can be unavailable during teardown */
  }
}

function validRepoPath(path) {
  if (typeof path !== "string" || !path || path.length > 1000) return false;
  if (path.indexOf("\\") >= 0) return false;
  if (/^[a-z][a-z0-9+.-]*:/i.test(path)) return false;
  if (path.charAt(0) === "/") return false;
  if (path.split("/").indexOf("..") >= 0) return false;
  return true;
}

function copyPathWithHint(path) {
  if (!path) return;
  copyText(path, null);
  announce("路径已复制");
}

function requestOpenDocument(path, anchorId) {
  if (!validRepoPath(path)) {
    announce("文档路径不合法，已拒绝");
    return;
  }
  if (!hostAllowsOpenDocument()) return;
  pendingDoc = { path, anchorId };
  docState = "pending";
  const claim = claimById[app.dataset.selectedClaim];
  if (claim) paintDocButton(claim);
  postToHost({
    v: HOST_PROTOCOL_V,
    type: "hsg:open-document",
    path,
    anchor_id: anchorId || "",
    repo_root: repoRoot || "",
  });
  window.clearTimeout(hostFallbackTimer);
  hostFallbackTimer = window.setTimeout(() => {
    if (pendingDoc && pendingDoc.path === path) {
      pendingDoc = null;
      docState = "failed";
      const previewClaim = claimById[app.dataset.selectedClaim];
      if (previewClaim) paintDocButton(previewClaim);
      copyText(path, null);
      announce("IDE 未响应，已复制路径并保留页面");
    }
  }, 8000);
}

function ensureHostListener() {
  if (!isEmbedded || hostBound) return;
  hostBound = true;
  try {
    if (document.referrer && !hostOrigin) hostOrigin = new URL(document.referrer).origin;
  } catch (error) {
    hostOrigin = null;
  }
  window.addEventListener("message", onHostMessage);
}

function setupHostProtocol() {
  if (exitBtn) exitBtn.hidden = !isEmbedded;
  ensureHostListener();
  window.clearTimeout(hostFallbackTimer);
  hostFallbackTimer = window.setTimeout(() => {
    if (!hostCapabilities) {
      hostAvailable = false;
      const selected = app.dataset.selectedClaim;
      if (selected && claimById[selected]) paintDocButton(claimById[selected]);
    }
  }, 600);
}

function onHostMessage(event) {
  if (!isEmbedded || event.source !== window.parent) return;
  if (hostOrigin && event.origin !== hostOrigin) return;
  const data = event.data;
  if (!data || typeof data !== "object" || data.v !== HOST_PROTOCOL_V) return;
  if (!hostOrigin && typeof event.origin === "string" && event.origin.indexOf("http") === 0) {
    hostOrigin = event.origin;
  }
  if (data.type === "hsg:host") {
    hostCapabilities = data.capabilities || {};
    hostAvailable = Boolean(hostCapabilities.openDocument);
    window.clearTimeout(hostFallbackTimer);
    const selected = app.dataset.selectedClaim;
    if (selected && claimById[selected]) paintDocButton(claimById[selected]);
    return;
  }
  if (data.type === "hsg:open-document-result") {
    window.clearTimeout(hostFallbackTimer);
    const failedPath = pendingDoc ? pendingDoc.path : typeof data.path === "string" ? data.path : "";
    pendingDoc = null;
    docState = data.ok === false ? "failed" : "ok";
    const selected = app.dataset.selectedClaim;
    if (selected && claimById[selected]) paintDocButton(claimById[selected]);
    if (data.ok === false) {
      if (failedPath) copyText(failedPath, null);
      announce("IDE 未能定位，已复制路径并保留页面");
    } else {
      announce("已交给 IDE");
    }
  }
}

/* --------------------------------------------------------------- clipboard */

function copyText(text, button) {
  const done = () => {
    if (!button) return;
    const old = button.textContent;
    button.textContent = "已复制";
    window.setTimeout(() => {
      button.textContent = old;
    }, 1200);
  };
  const legacy = () => {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try {
      ok = document.execCommand("copy");
    } catch (error) {
      ok = false;
    }
    document.body.removeChild(area);
    return ok;
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(done, () => {
      if (legacy()) done();
    });
  } else if (legacy()) {
    done();
  }
}

/* ---------------------------------------------------------------- tooltip */

let tipTimer = null;
let hideTimer = null;
let tipTarget = null;
let lastPointer = { x: 0, y: 0 };

function tipContent(node) {
  if (!D) return null;
  const claimNode = node.closest("[data-claim]");
  if (!claimNode) return null;
  const claim = claimById[claimNode.getAttribute("data-claim")];
  if (!claim) return null;
  const critical = claim.cluster && claim.cluster.critical === true;
  return {
    title: claim.subject.id,
    meta:
      `${claim.display_status} · 来源 ${claim.sources.length} 条` +
      (critical ? " · 关键缺口" : ""),
    hint: "点击看卷宗",
  };
}

function placeTip(x, y) {
  if (tip.hidden) return;
  const rect = tip.getBoundingClientRect();
  let left = x + 16;
  let top = y + 16;
  if (left + rect.width > window.innerWidth - 8) left = x - rect.width - 16;
  if (top + rect.height > window.innerHeight - 8) top = y - rect.height - 16;
  tip.style.left = Math.max(6, left).toFixed(1) + "px";
  tip.style.top = Math.max(6, top).toFixed(1) + "px";
}

function hideTipNow() {
  window.clearTimeout(tipTimer);
  window.clearTimeout(hideTimer);
  tipTimer = hideTimer = null;
  tipTarget = null;
  tip.setAttribute("data-visible", "false");
  tip.hidden = true;
  tip.setAttribute("aria-hidden", "true");
}

function scheduleHide() {
  window.clearTimeout(tipTimer);
  tipTimer = null;
  window.clearTimeout(hideTimer);
  hideTimer = window.setTimeout(hideTipNow, 150);
}

function scheduleShow(node) {
  const data = tipContent(node);
  if (!data) return;
  tipTarget = node;
  window.clearTimeout(tipTimer);
  window.clearTimeout(hideTimer);
  tipTimer = window.setTimeout(() => {
    tip.textContent = "";
    const title = document.createElement("b");
    title.textContent = data.title;
    const meta = document.createElement("span");
    meta.textContent = data.meta;
    const hint = document.createElement("span");
    hint.textContent = data.hint;
    tip.appendChild(title);
    tip.appendChild(meta);
    tip.appendChild(hint);
    tip.hidden = false;
    tip.setAttribute("aria-hidden", "false");
    placeTip(lastPointer.x, lastPointer.y);
    tip.setAttribute("data-visible", "true");
  }, 90);
}

/* ----------------------------------------------------------------- events */

function bindEvents() {
  document.addEventListener("click", (event) => {
    const target = event.target;
    if (!target || !target.closest) return;

    if (target.closest("#statsClose")) {
      closeStats();
      return;
    }
    if (target.closest("#statsBtn")) {
      if (statsSheet.hidden) openStats();
      else closeStats();
      return;
    }
    if (target.closest("#refreshBtn")) {
      refreshSnapshot();
      return;
    }
    if (target.closest("#exitBtn")) {
      postToHost({ v: HOST_PROTOCOL_V, type: "hsg:close" });
      return;
    }
    if (target.closest("#dosPreviewMore")) {
      const claim = claimById[app.dataset.selectedClaim];
      if (claim && preview.claimId === claim.id) renderPreview(claim, true);
      return;
    }
    const viewButton = target.closest("[data-view]");
    if (viewButton && viewButton.getAttribute("role") === "tab") {
      setView(viewButton.getAttribute("data-view"));
      return;
    }
    const lensButton = target.closest("button[data-lens]");
    if (lensButton && overview.contains(lensButton)) {
      setLens(lensButton.getAttribute("data-lens"));
      return;
    }
    const clusterToggle = target.closest("[data-cluster-toggle]");
    if (clusterToggle) {
      event.preventDefault();
      toggleCluster(clusterToggle.getAttribute("data-cluster-toggle"));
      return;
    }
    const sourceCopy = target.closest("[data-dos-action='copy-source']");
    if (sourceCopy) {
      copyText(sourceCopy.getAttribute("data-copy-value") || "", sourceCopy);
      return;
    }
    const action = target.closest("[data-dos-action]");
    if (action) {
      const kind = action.getAttribute("data-dos-action");
      const id = app.getAttribute("data-selected-claim");
      const claim = claimById[id];
      if (kind === "close") {
        closeDossier();
        return;
      }
      if (kind === "copy" && claim) {
        copyText(claim.id, action);
        return;
      }
      if (kind === "copy-path" && claim) {
        copyPathWithHint(claim.document_ref);
        return;
      }
      if (kind === "document" && claim) {
        if (!claim.document_ref) return;
        requestOpenDocument(claim.document_ref, claim.id);
        return;
      }
      return;
    }
    const claimNode = target.closest("[data-claim]");
    if (claimNode && claimNode.getAttribute("data-claim")) {
      openDossier(claimNode.getAttribute("data-claim"), claimNode);
      return;
    }
    const rosterRow = target.closest("[data-roster-claim]");
    if (rosterRow) {
      openDossier(rosterRow.getAttribute("data-roster-claim"), rosterRow);
      return;
    }
    const fold = target.closest("[data-fold-toggle]");
    if (fold) {
      setFold(app.dataset.foldState === "expanded" ? "collapsed" : "expanded");
      return;
    }
    if (mapwrap.contains(target) && !target.closest("button,a,[data-claim],[data-source-node]")) {
      if (app.dataset.foldState !== "expanded") return;
      const hit = nearestClaim(event.clientX, event.clientY, CLICK_HIT_RADIUS_PX);
      if (hit && claimVisible(hit.id)) openDossier(hit.id, claimEls[hit.id]);
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      if (statsSheet && !statsSheet.hidden) {
        closeStats();
        return;
      }
      const dossier = document.getElementById("dossier");
      if (dossier && !dossier.hidden) {
        closeDossier();
        return;
      }
      if (currentLens !== "global") {
        setLens("global");
        return;
      }
      if (isEmbedded) {
        postToHost({ v: HOST_PROTOCOL_V, type: "hsg:close" });
        return;
      }
      announce("已在总览");
      return;
    }
    const target = event.target;
    if (!target || !target.closest) return;
    const claim = target.closest(".claim");
    const keys = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"];
    if (claim && app.dataset.foldState === "expanded" && keys.indexOf(event.key) >= 0) {
      const id = claim.getAttribute("data-claim");
      const cursorPoint = claimXY[id];
      if (!cursorPoint) return;
      const ids = emphasizedIds();
      if (!ids.length) return;
      let best = null;
      let bestDistance = Infinity;
      if (event.key === "Home" || event.key === "End") {
        const sorted = ids
          .slice()
          .sort((left, right) => claimXY[left].x - claimXY[right].x || claimXY[left].y - claimXY[right].y);
        best = event.key === "Home" ? sorted[0] : sorted[sorted.length - 1];
      } else {
        ids.forEach((key) => {
          if (key === id) return;
          const point = claimXY[key];
          if (!point) return;
          const dx = point.x - cursorPoint.x;
          const dy = point.y - cursorPoint.y;
          const valid =
            (event.key === "ArrowLeft" && dx < -2) ||
            (event.key === "ArrowRight" && dx > 2) ||
            (event.key === "ArrowUp" && dy < -2) ||
            (event.key === "ArrowDown" && dy > 2);
          if (!valid) return;
          const distance = dx * dx + dy * dy;
          if (distance < bestDistance) {
            bestDistance = distance;
            best = key;
          }
        });
      }
      if (best && claimEls[best]) {
        event.preventDefault();
        claimEls[best].focus();
      }
      return;
    }
    if (claim && (event.key === "Enter" || event.key === " " || event.key === "Spacebar")) {
      event.preventDefault();
      openDossier(claim.getAttribute("data-claim"), claim);
      return;
    }
    const row = target.closest("[data-roster-claim]");
    if (row && (event.key === "Enter" || event.key === " " || event.key === "Spacebar")) {
      event.preventDefault();
      openDossier(row.getAttribute("data-roster-claim"), row);
      return;
    }
    const viewTab = target.closest("[data-view]");
    if (viewTab && viewsNav && viewsNav.contains(viewTab)) {
      const tabKeys = ["ArrowLeft", "ArrowRight", "Home", "End"];
      if (tabKeys.indexOf(event.key) >= 0) {
        event.preventDefault();
        const index = VIEW_KEYS.indexOf(currentView);
        let next = index;
        if (event.key === "ArrowLeft") next = (index + VIEW_KEYS.length - 1) % VIEW_KEYS.length;
        if (event.key === "ArrowRight") next = (index + 1) % VIEW_KEYS.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = VIEW_KEYS.length - 1;
        setView(VIEW_KEYS[next]);
        const button = viewsNav.querySelector(`[data-view="${VIEW_KEYS[next]}"]`);
        if (button) button.focus();
      }
      return;
    }
    if (target.closest("button,a")) return;
    const node = target.closest("[data-fold-toggle],[data-lens],[data-cluster-toggle]");
    if (!node) return;
    if (event.key === "Enter" || event.key === " " || event.key === "Spacebar") {
      event.preventDefault();
      node.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
    }
  });

  mapwrap.addEventListener("pointerover", (event) => {
    const node = event.target.closest && event.target.closest("[data-hit-target]");
    if (!node) return;
    if (event.relatedTarget && node.contains(event.relatedTarget)) return;
    const claimNode = node.closest("[data-claim]");
    if (claimNode) syncHover(claimNode.getAttribute("data-claim"), true);
    scheduleShow(node);
  });
  mapwrap.addEventListener("pointerout", (event) => {
    const node = event.target.closest && event.target.closest("[data-hit-target]");
    if (!node) return;
    if (event.relatedTarget && node.contains(event.relatedTarget)) return;
    const claimNode = node.closest("[data-claim]");
    if (claimNode) syncHover(claimNode.getAttribute("data-claim"), false);
    scheduleHide();
  });
  mapwrap.addEventListener("pointermove", (event) => {
    lastPointer = { x: event.clientX, y: event.clientY };
    if (!tip.hidden && tipTarget) placeTip(event.clientX, event.clientY);
  });
  mapwrap.addEventListener("pointerdown", () => {
    hideTipNow();
  });

  const sourcesDetails = document.getElementById("dosSourcesDetails");
  if (sourcesDetails) {
    sourcesDetails.addEventListener("toggle", () => {
      const id = app.dataset.selectedClaim;
      const claim = id ? claimById[id] : null;
      if (sourcesDetails.open && claim) renderSources(claim);
    });
  }

  window.addEventListener("resize", () => {
    if (D) renderRoster();
    layout();
    drawLeadersSafe();
  });
  window.addEventListener("load", () => {
    layout();
    drawLeadersSafe();
  });
}
