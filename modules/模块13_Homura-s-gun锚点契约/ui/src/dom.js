/**
 * H-10 · DOM adapter.  All values come from `buildScene` (which copies the
 * H-09 snapshot verbatim); this module only creates elements and text nodes.
 */

import { badgeValues, budgetLabel } from "./scene.js";

const SVG_NS = "http://www.w3.org/2000/svg";

export function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function elem(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

export function renderTabs(nav, tabs, onSelect) {
  clear(nav);
  for (const tab of tabs) {
    const button = elem("button", "view-tab" + (tab.active ? " active" : ""));
    button.type = "button";
    button.dataset.view = tab.kind;
    button.setAttribute("aria-pressed", String(tab.active));
    button.title = tab.hint;
    button.append(elem("span", "view-tab-label", tab.label));
    button.append(
      elem("span", "view-tab-count", tab.nodeCount === null || tab.nodeCount === undefined ? "—" : String(tab.nodeCount))
    );
    button.addEventListener("click", () => onSelect(tab.kind));
    nav.append(button);
  }
}

export function renderZoom(container, zoom, onSelect) {
  for (const button of container.querySelectorAll("[data-zoom]")) {
    const active = button.dataset.zoom === zoom;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
    button.onclick = () => onSelect(button.dataset.zoom);
  }
}

export function renderBack(button, enabled) {
  button.disabled = !enabled;
  button.classList.toggle("active", enabled);
}

export function renderBreadcrumb(container, trail, onReset) {
  clear(container);
  const root = elem("button", "crumb crumb-root", "全部");
  root.type = "button";
  root.addEventListener("click", onReset);
  container.append(root);
  for (const entry of trail) {
    container.append(elem("span", "crumb-sep", "›"));
    container.append(elem("span", "crumb", `${entry.label}`));
  }
}

export function renderPush(container, push, onItem) {
  clear(container);
  if (!push) return;
  const critical = push.status === "attention" || push.ok === false;
  container.classList.toggle("attention", critical);
  const head = elem("div", "push-head");
  head.append(elem("strong", "push-status", `闭合前信号 · ${push.status}`));
  head.append(elem("span", "push-note", push.note ?? ""));
  if (push.remaining > 0 && !String(push.note ?? "").includes("还有")) {
    head.append(elem("span", "push-remaining", `还有 ${push.remaining} 个簇未展开`));
  }
  container.append(head);
  const meaning = elem("p", "push-line", push.meaning ?? "");
  const action = elem("p", "push-line push-action", push.action ?? "");
  container.append(meaning, action);
  if (push.root) {
    container.append(elem("div", "push-root", `root ${push.root}`));
  }
  const chips = elem("div", "push-items");
  for (const item of push.items) {
    const chip = elem("button", "push-chip" + (item.critical ? " critical" : ""));
    chip.type = "button";
    chip.dataset.itemKey = item.key;
    chip.title = `${item.meaning}\n${item.action}`;
    chip.append(elem("span", "chip-key", item.key));
    chip.append(elem("span", "chip-condition", item.condition));
    chip.addEventListener("click", () => onItem(item.key));
    chips.append(chip);
  }
  container.append(chips);
}

function edgeLine(edge) {
  const line = document.createElementNS(SVG_NS, "line");
  line.setAttribute("x1", String(edge.x1));
  line.setAttribute("y1", String(edge.y1));
  line.setAttribute("x2", String(edge.x2));
  line.setAttribute("y2", String(edge.y2));
  const classes = ["edge", `edge-${edge.kind}`];
  if (edge.dashed) classes.push("edge-dashed");
  if (edge.highlight) classes.push("edge-highlight");
  line.setAttribute("class", classes.join(" "));
  return line;
}

function gemNode(node, zoom, onNode) {
  const button = elem("button", "gem" + (node.selected ? " selected" : ""));
  button.type = "button";
  button.dataset.nodeId = node.id;
  button.dataset.kind = node.kind;
  button.style.setProperty("--gem-color", node.fill);
  button.style.setProperty("--gem-alpha", String(node.opacity));
  button.style.left = `${node.x}px`;
  button.style.top = `${node.y}px`;
  button.style.width = `${node.r * 2}px`;
  button.style.height = `${node.r * 2}px`;
  if (node.pulse) button.classList.add("pulse");
  if (node.conflict) button.classList.add("conflict");
  if (node.rollback) button.classList.add("rollback");
  if (node.critical) button.classList.add("critical");
  const topLevel = ["cluster", "scope", "owner", "rollback_epoch"].includes(node.kind);
  const showLabel = zoom === "far" ? topLevel : zoom === "mid" ? topLevel || node.kind === "anchor" : true;
  if (showLabel) {
    button.append(elem("span", "gem-label", node.label));
  }
  button.setAttribute("aria-label", `${node.kindLabel} ${node.label}`);
  button.title = `${node.kindLabel} ${node.label}`;
  button.addEventListener("click", () => onNode(node.id));
  button.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onNode(node.id);
    }
  });
  return button;
}

export function renderStage(svg, stage, scene, onNode) {
  clear(svg);
  svg.setAttribute("viewBox", `0 0 ${scene.size.width} ${scene.size.height}`);
  const old = stage.querySelectorAll(".gem");
  old.forEach((node) => node.remove());
  const fragment = document.createDocumentFragment();
  for (const edge of scene.edges) fragment.append(edgeLine(edge));
  svg.append(fragment);
  const layer = document.createDocumentFragment();
  for (const node of scene.nodes) layer.append(gemNode(node, scene.zoom, onNode));
  stage.append(layer);
  stage.classList.toggle("is-empty", scene.empty.is);
}

export function renderEmpty(container, empty) {
  container.hidden = !empty.is;
  container.textContent = empty.text || "当前无簇";
}

export function renderViewError(container, error) {
  container.hidden = !error;
  clear(container);
  if (!error) return;
  container.append(elem("strong", "view-error-title", error.message));
  container.append(
    elem(
      "span",
      "view-error-hint",
      "该视图未提供或数据结构异常。请切换到其它可用视图恢复；界面不会保留旧视图。"
    )
  );
  if (error.detail) {
    container.append(elem("code", "view-error-detail", String(error.detail)));
  }
}

function chipNodes(labels) {
  return labels.map((label) => elem("span", "chip", label));
}

export function renderDetail(elements, detail) {
  if (!detail) {
    elements.title.textContent = "未选择节点";
    elements.kind.textContent = "";
    elements.state.textContent = "";
    elements.claim.textContent = "—";
    elements.evidence.textContent = "—";
    elements.root.textContent = "—";
    elements.labels.replaceChildren();
    elements.members.replaceChildren();
    elements.meaning.textContent = "";
    elements.action.textContent = "";
    elements.hint.hidden = false;
    return;
  }
  elements.hint.hidden = true;
  elements.title.textContent = detail.label;
  elements.kind.textContent = `${detail.kindLabel} · ${detail.kind}`;
  const state = detail.state
    ? `I=${detail.state.I} V=${detail.state.V} C=${detail.state.C} S=${detail.state.S}`
    : "无状态字段";
  elements.state.textContent = state;
  elements.claim.textContent = detail.claim ?? "—";
  elements.evidence.textContent =
    detail.evidence.length ? detail.evidence.join("\n") : "—";
  elements.root.textContent = detail.root ?? "—";
  elements.labels.replaceChildren(
    ...chipNodes([...detail.labels, ...(detail.conflict ? ["conflict"] : [])])
  );
  elements.members.replaceChildren(
    ...detail.members.map((member) => elem("li", "member", `${member.kind} · ${member.label}`))
  );
  elements.meaning.textContent = detail.meaning ? `meaning: ${detail.meaning}` : "";
  elements.action.textContent = detail.action ? `action: ${detail.action}` : "";
}

export function renderBadge(container, scene) {
  clear(container);
  const values = badgeValues(scene);
  const badge = elem("div", "badges" + (values.unknown ? " unknown" : ""));
  badge.append(elem("span", "badge critical", `关键簇 ${values.critical}`));
  badge.append(elem("span", "badge conflict", `冲突 ${values.conflict}`));
  badge.append(elem("span", "badge rollback", `回滚 ${values.rollback}`));
  badge.append(elem("span", "badge views", `视图 ${values.views}`));
  container.append(badge);
}

export function renderBudget(container, budget) {
  container.textContent = budgetLabel(budget);
  container.classList.toggle("over-budget", budget?.over === true);
  container.classList.toggle("unknown", budget?.unknown === true);
}

export function renderStatus(container, scene) {
  container.textContent = scene.statusLine;
}

export function renderLegend(container) {
  clear(container);
  const items = [
    ["ok", "ok · 可支持"],
    ["warn", "warn · 未验证/未闭合"],
    ["critical", "critical · 关键/受损/冲突"],
    ["unknown", "unknown · 未知"],
  ];
  for (const [kind, label] of items) {
    const item = elem("span", `legend-item legend-${kind}`);
    item.append(elem("span", "legend-dot"));
    item.append(elem("span", "legend-text", label));
    container.append(item);
  }
  container.append(
    elem("span", "legend-item", "大小=影响 · 亮度=覆盖 · 脉冲=变化 · 虚线=缺失/过期")
  );
  const gestures = elem("span", "legend-item legend-gestures", "1–5 切视图 · +/− 缩放 · Esc 返回");
  container.append(gestures);
}
