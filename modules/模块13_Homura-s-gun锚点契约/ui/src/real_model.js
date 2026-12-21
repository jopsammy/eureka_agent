/**
 * Real snapshot model for the anchor constellation page.
 *
 * Pure functions only: no DOM, no fetch, no timers.  Every input is treated as
 * read-only — nothing here mutates the snapshot or its members.
 *
 * Two generations are supported side by side:
 *
 * - v3 (`hsg-real-snapshot/v3`): the lens truth is `member.lens`, derived
 *   strictly from `member.status` by `lensOf`.  `asserted_status` is prose and
 *   is never consulted for classification, ring position or counting.
 * - v1 / v2 (`hsg-real-snapshot/v1|v2`): legacy `member.state.S` grouping kept
 *   for regression only (`stateGroup`).
 *
 * The page defaults to v3; legacy `stateGroup` is not a UI grouping source.
 */

const SCHEMA = "hsg-real-snapshot/v1";
const SCHEMA_V3 = "hsg-real-snapshot/v3";
const ACCEPTED_SCHEMAS = ["hsg-real-snapshot/v1", "hsg-real-snapshot/v2", SCHEMA_V3];

const REQUIRED_TOP_LEVEL_V3 = [
  "schema",
  "source",
  "generated_at",
  "scope",
  "document_root",
  "counts",
  "lens",
  "root",
  "members",
  "producer",
  "provenance",
];

const REQUIRED_TOP_LEVEL = [
  "schema",
  "source",
  "generated_at",
  "scope",
  "document_root",
  "counts",
  "state",
  "state_counts",
  "clusters",
  "root",
  "members",
  "views",
  "producer",
  "provenance",
];

const STATE_KEYS = ["I", "V", "C", "S"];

/**
 * V2a dual-read: the four structural views are always required; the source
 * view is `sources` (V2b) or `evidence` (V1). Exactly one of the two must exist.
 */
const REQUIRED_VIEW_KEYS = ["constellation", "task", "time", "responsibility"];

function sourceViewKey(views) {
  if (!isPlainObject(views)) return null;
  if (isPlainObject(views.sources)) return "sources";
  if (isPlainObject(views.evidence)) return "evidence";
  return null;
}

const GROUP_CLOSED = "已闭合";
const GROUP_OPEN = "未闭合";
const GROUP_UNDECIDABLE = "当前不可判定";

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function parseComponent(raw) {
  if (typeof raw !== "string") return { base: "", count: 0 };
  const match = /^([a-z_]+)(?:\((\d+)\))?$/.exec(raw.trim());
  if (!match) return { base: raw.trim(), count: 0 };
  return { base: match[1], count: match[2] === undefined ? 0 : Number(match[2]) };
}

function vectorOf(memberOrState) {
  if (!isPlainObject(memberOrState)) return {};
  if (isPlainObject(memberOrState.state)) return memberOrState.state;
  return memberOrState;
}

function encodeRepoRef(ref) {
  return String(ref)
    .replace(/\\/g, "/")
    .replace(/^\/+/, "")
    .split("/")
    .map((segment) => encodeURIComponent(segment))
    .join("/");
}

/** Reference string of a source/evidence entry (`string | {ref} | {path}`). */
export function sourceRefOf(entry) {
  if (!entry) return null;
  if (typeof entry === "string") return entry;
  if (isPlainObject(entry) && typeof entry.ref === "string" && entry.ref) return entry.ref;
  if (isPlainObject(entry) && typeof entry.path === "string" && entry.path) return entry.path;
  return null;
}

/**
 * V2a compatibility read. `sources` is the V2b field; `evidence` is the V1
 * field. The page never displays the raw field name.
 */
export function sourcesOf(member) {
  if (!isPlainObject(member)) return [];
  if (Array.isArray(member.sources)) return member.sources;
  if (Array.isArray(member.evidence)) return member.evidence;
  return [];
}

/** Human label for a declaration type. V2a maps `evidence`/`support` -> 支撑. */
export function claimTypeLabel(value) {
  if (value === "support" || value === "evidence") return "支撑";
  if (value === "closure") return "闭合";
  if (value === "coverage") return "覆盖";
  if (value === "counter") return "反例";
  if (value === "craft") return "工艺";
  return "其他";
}

/** Source totals for the statistics panel (dual-read v1/v2). */
export function sourceStats(snapshot) {
  const source = isPlainObject(snapshot) ? snapshot : {};
  const members = Array.isArray(source.members) ? source.members : [];
  const counts = isPlainObject(source.counts) ? source.counts : {};
  // v3 has no `views` block; never read it on that path (members carry evidence).
  const views = source.schema === SCHEMA_V3 ? {} : isPlainObject(source.views) ? source.views : {};
  const graph = isPlainObject(views.sources) ? views.sources : views.evidence;
  let refs = 0;
  const unique = new Set();
  const edges = Array.isArray(graph && graph.edges) ? graph.edges : [];
  const nodes = Array.isArray(graph && graph.nodes) ? graph.nodes : [];
  edges.forEach((edge) => {
    if (edge && (edge.kind === "sources_of" || edge.kind === "evidences")) refs += 1;
  });
  nodes.forEach((node) => {
    if (!node || (node.kind !== "source" && node.kind !== "evidence")) return;
    const ref =
      (isPlainObject(node.attributes) && (node.attributes.ref || node.attributes.evidence_ref)) ||
      sourceRefOf(node.label) ||
      node.id;
    unique.add(String(ref).replace(/^source:/, "").replace(/^evidence:/, ""));
  });
  if (!edges.length) {
    members.forEach((member) => {
      sourcesOf(member).forEach((entry) => refs += 1);
    });
  }
  if (!unique.size) {
    members.forEach((member) => {
      sourcesOf(member).forEach((entry) => {
        const ref = sourceRefOf(entry);
        if (ref) unique.add(String(ref));
      });
    });
  }
  const presentFallback = members.filter((member) => sourcesOf(member).length > 0).length;
  return {
    refs,
    unique: unique.size,
    present: numericOr(counts.sources_present, numericOr(counts.evidence_present, presentFallback)),
    total: numericOr(counts.claims, members.length),
  };
}

/* ------------------------------------------------------------------ relations */

const RELATION_SCHEMA = "anchor-relation/v2";
const RELATION_STATES = ["captured", "none"];

function emptyRelations() {
  return {
    state: "none",
    items: [],
    counts: { total: 0, resolved: 0, unresolved: 0, byType: {} },
  };
}

function relationIdsOf(value) {
  const ids = [];
  if (typeof value === "string" && value) ids.push(value);
  return ids;
}

/**
 * V2 relations block, tolerant read. v1 / missing block => explicit `none`
 * with zero counts (never fabricated as `captured`).
 */
export function relationsOf(snapshot) {
  const source = isPlainObject(snapshot) ? snapshot : {};
  const block = source.relations;
  if (!isPlainObject(block)) return emptyRelations();
  const items = Array.isArray(block.items) ? block.items : [];
  const rawCounts = isPlainObject(block.counts) ? block.counts : {};
  const byTypeSource = isPlainObject(rawCounts.by_type)
    ? rawCounts.by_type
    : isPlainObject(rawCounts.byType)
      ? rawCounts.byType
      : {};
  return {
    state: block.state === "captured" ? "captured" : "none",
    items,
    counts: {
      total: numericOr(rawCounts.total, 0),
      resolved: numericOr(rawCounts.resolved, 0),
      unresolved: numericOr(rawCounts.unresolved, 0),
      byType: { ...byTypeSource },
    },
  };
}

/**
 * Declared relations of one member (v2 only). Matched by claim id / anchor id:
 * a member matches an item when any of its ids equals `item.anchor_id` or
 * `item.claim_id`. v1 / missing block => [].
 */
export function memberRelations(member, snapshot) {
  if (!isPlainObject(member)) return [];
  const memberIds = new Set([
    ...relationIdsOf(member.id),
    ...relationIdsOf(member.claim_id),
    ...relationIdsOf(member.anchor_id),
  ]);
  if (!memberIds.size) return [];
  const found = [];
  relationsOf(snapshot).items.forEach((item) => {
    if (!isPlainObject(item)) return;
    const itemIds = [...relationIdsOf(item.anchor_id), ...relationIdsOf(item.claim_id)];
    if (!itemIds.some((id) => memberIds.has(id))) return;
    const list = Array.isArray(item.relations) ? item.relations : [];
    list.forEach((relation) => {
      if (isPlainObject(relation)) found.push({ ...relation });
    });
  });
  return found;
}

/**
 * Flat, read-only relation edges from the snapshot relation block.
 *
 * Supports the frozen v2 nested shape (`items[].relations[]`) and the additive
 * flat fields used by the v3 producer (`source` / `source_generation` /
 * `target_generation`). A target absent from `members` is `unresolved`; it is
 * never dropped silently and never fabricated as resolved.
 */
export function relationEdges(snapshot) {
  const source = isPlainObject(snapshot) ? snapshot : {};
  const block = isPlainObject(source.relations) ? source.relations : null;
  if (!block || !Array.isArray(block.items)) return [];
  const members = Array.isArray(source.members) ? source.members : [];
  const byId = new Map();
  members.forEach((member) => {
    if (!isPlainObject(member)) return;
    [member.anchor_id, member.id, member.claim_id].forEach((id) => {
      if (typeof id === "string" && id && !byId.has(id)) byId.set(id, member);
    });
  });
  const edges = [];
  block.items.forEach((item) => {
    if (!isPlainObject(item)) return;
    const sourceId =
      typeof item.anchor_id === "string" && item.anchor_id
        ? item.anchor_id
        : typeof item.claim_id === "string"
          ? item.claim_id
          : "";
    if (!sourceId) return;
    const sourceMember = byId.get(sourceId) || null;
    const sourceGeneration =
      item.generation !== undefined && item.generation !== null
        ? item.generation
        : sourceMember
          ? sourceMember.generation
          : null;
    const list = Array.isArray(item.relations) ? item.relations : [];
    list.forEach((relation) => {
      if (!isPlainObject(relation)) return;
      const type = typeof relation.type === "string" ? relation.type : "";
      const target = typeof relation.target === "string" ? relation.target : "";
      if (!type || !target) return;
      const targetMember = byId.get(target) || null;
      const targetGeneration =
        relation.target_generation !== undefined && relation.target_generation !== null
          ? relation.target_generation
          : targetMember
            ? targetMember.generation
            : null;
      edges.push({
        source: typeof relation.source === "string" && relation.source ? relation.source : sourceId,
        source_generation:
          relation.source_generation !== undefined && relation.source_generation !== null
            ? relation.source_generation
            : sourceGeneration,
        target,
        target_generation: targetGeneration,
        type,
        unresolved: relation.unresolved === true || !targetMember,
      });
    });
  });
  return edges;
}

/**
 * Relation totals taken from the v2 relations block (never from the demo file).
 * Falls back to deriving from `items` only when the block omits valid counts.
 */
export function relationSummary(snapshot) {
  const rel = relationsOf(snapshot);
  const source = isPlainObject(snapshot) ? snapshot : {};
  const rawCounts =
    isPlainObject(source.relations) && isPlainObject(source.relations.counts)
      ? source.relations.counts
      : null;
  const items = rel.items;
  let derivedTotal = 0;
  let derivedResolved = 0;
  let derivedUnresolved = 0;
  const derivedByType = {};
  items.forEach((item) => {
    if (!isPlainObject(item)) return;
    const list = Array.isArray(item.relations) ? item.relations : [];
    list.forEach((relation) => {
      if (!isPlainObject(relation)) return;
      derivedTotal += 1;
      if (relation.unresolved === true) derivedUnresolved += 1;
      else derivedResolved += 1;
      const type = typeof relation.type === "string" && relation.type ? relation.type : "unknown";
      derivedByType[type] = (derivedByType[type] || 0) + 1;
    });
  });
  const hasTotal = !!rawCounts && Number.isInteger(rawCounts.total) && rawCounts.total >= 0;
  const hasResolved =
    !!rawCounts && Number.isInteger(rawCounts.resolved) && rawCounts.resolved >= 0;
  const hasUnresolved =
    !!rawCounts && Number.isInteger(rawCounts.unresolved) && rawCounts.unresolved >= 0;
  const byType =
    Object.keys(rel.counts.byType).length > 0
      ? { ...rel.counts.byType }
      : { ...derivedByType };
  return {
    total: hasTotal ? rawCounts.total : derivedTotal,
    resolved: hasResolved ? rawCounts.resolved : derivedResolved,
    unresolved: hasUnresolved ? rawCounts.unresolved : derivedUnresolved,
    byType,
  };
}

/* ------------------------------------------------------------------- lenses */

export const LENS_KEYS = ["closed", "open", "unknown", "archived"];

export const LENS_VIEWS = ["global", "unclosed", "archive"];

/** Mechanical status → lens map. Anything else is rejected (never guessed). */
const STATUS_LENS = {
  closed: "closed",
  declared: "open",
  reopened: "open",
  unverified: "unknown",
  archived: "archived",
};

/**
 * Lens of one member. The ONLY truth is `member.status`; `asserted_status` is
 * prose and must never reach this function.
 *
 * @throws {Error} `STATUS_UNSUPPORTED` for any status outside the frozen map.
 */
export function lensOf(member) {
  const status = isPlainObject(member) ? member.status : undefined;
  if (typeof status === "string" && Object.prototype.hasOwnProperty.call(STATUS_LENS, status)) {
    return STATUS_LENS[status];
  }
  throw new Error(`STATUS_UNSUPPORTED: ${JSON.stringify(status)}`);
}

/** Canonical family view (global / state / craft / other) of one member. */
export function familyView(member) {
  const family = isPlainObject(member) && typeof member.family === "string" ? member.family : "";
  if (family === "state") return "state";
  if (family === "craft") return "craft";
  return "other";
}

function membersArray(snapshotOrMembers) {
  if (Array.isArray(snapshotOrMembers)) return snapshotOrMembers;
  return isPlainObject(snapshotOrMembers) && Array.isArray(snapshotOrMembers.members)
    ? snapshotOrMembers.members
    : [];
}

/** Members visible under a lens; archive = closed + archived, unclosed = open + unknown. */
export function membersInLens(snapshotOrMembers, lens) {
  const members = membersArray(snapshotOrMembers);
  if (LENS_VIEWS.indexOf(lens) < 0) return [];
  if (lens === "global") return members.filter((member) => isPlainObject(member));
  if (lens === "unclosed") {
    return members.filter((member) => {
      const value = lensOf(member);
      return value === "open" || value === "unknown";
    });
  }
  return members.filter((member) => {
    const value = lensOf(member);
    return value === "closed" || value === "archived";
  });
}

/**
 * Frozen lens counts derived from members only.
 * `rings` never contains archived; `archive_band` is not a fourth ring.
 */
export function lensCounts(snapshotOrMembers) {
  const members = membersArray(snapshotOrMembers);
  const rings = { closed: 0, open: 0, unknown: 0 };
  let archived = 0;
  members.forEach((member) => {
    const lens = lensOf(member);
    if (lens === "archived") archived += 1;
    else rings[lens] += 1;
  });
  return {
    global: members.length,
    unclosed: rings.open + rings.unknown,
    archive: rings.closed + archived,
    rings,
    archive_band: archived,
  };
}

/** Per-view counts inside the current lens (global/state/craft/other). */
export function viewCountsInLens(snapshotOrMembers, lens) {
  const members = membersInLens(snapshotOrMembers, lens);
  const views = { global: members.length, state: 0, craft: 0, other: 0 };
  members.forEach((member) => {
    views[familyView(member)] += 1;
  });
  return views;
}

const FORBIDDEN_MEMBER_FIELDS = ["active", "current", "fixed"];

function assertNoForbiddenFields(container, where) {
  FORBIDDEN_MEMBER_FIELDS.forEach((field) => {
    if (Object.prototype.hasOwnProperty.call(container, field)) {
      throw new Error(`${where}: 禁止字段 ${field}（active/current/fixed 已删除）`);
    }
  });
}

function assertRealSnapshotV3(snapshot) {
  assertNoForbiddenFields(snapshot, "snapshot");
  for (const key of REQUIRED_TOP_LEVEL_V3) {
    if (!(key in snapshot) || snapshot[key] === undefined) {
      throw new Error(`缺少顶层字段: ${key}`);
    }
  }
  if (!Array.isArray(snapshot.members)) {
    throw new Error("members: 必须是数组");
  }
  if (!isPlainObject(snapshot.counts)) {
    throw new Error("counts: 必须是对象");
  }
  if (!Number.isInteger(snapshot.counts.claims) || snapshot.counts.claims < 0) {
    throw new Error(
      `counts.claims: 必须是非负整数，实际 ${JSON.stringify(snapshot.counts.claims)}`
    );
  }
  if (snapshot.members.length !== snapshot.counts.claims) {
    throw new Error(
      `members: 长度必须等于 counts.claims（members ${snapshot.members.length} !== claims ${snapshot.counts.claims}）`
    );
  }
  const seenMemberIds = new Set();
  snapshot.members.forEach((member, index) => {
    if (!isPlainObject(member)) {
      throw new Error(`members[${index}]: 必须是对象`);
    }
    assertNoForbiddenFields(member, `members[${index}]`);
    if (typeof member.id !== "string" || !member.id) {
      throw new Error(`members[${index}].id: 必须是非空字符串`);
    }
    if (seenMemberIds.has(member.id)) {
      throw new Error(`members[${index}].id: 重复的 id ${JSON.stringify(member.id)}`);
    }
    seenMemberIds.add(member.id);
    if (typeof member.document_ref !== "string" || !member.document_ref.trim()) {
      throw new Error(`members[${index}].document_ref: 必须是非空字符串`);
    }
    if (typeof member.family !== "string" || !member.family.trim()) {
      throw new Error(`members[${index}].family: 必须是非空字符串`);
    }
    const derived = lensOf(member);
    if (LENS_KEYS.indexOf(member.lens) < 0) {
      throw new Error(
        `members[${index}].lens: 期望 ${JSON.stringify(LENS_KEYS)} 之一，实际 ${JSON.stringify(member.lens)}`
      );
    }
    if (member.lens !== derived) {
      throw new Error(
        `members[${index}].lens: 与 status 推导不一致（lens ${JSON.stringify(member.lens)} !== ${JSON.stringify(derived)}）`
      );
    }
  });
  if (!isPlainObject(snapshot.lens)) {
    throw new Error("lens: 必须是对象");
  }
  const derived = lensCounts(snapshot);
  if (snapshot.lens.global !== derived.global) {
    throw new Error(`lens.global: 与 members 不一致（${snapshot.lens.global} !== ${derived.global}）`);
  }
  if (snapshot.lens.unclosed !== derived.unclosed) {
    throw new Error(`lens.unclosed: 与 members 不一致（${snapshot.lens.unclosed} !== ${derived.unclosed}）`);
  }
  if (snapshot.lens.archive !== derived.archive) {
    throw new Error(`lens.archive: 与 members 不一致（${snapshot.lens.archive} !== ${derived.archive}）`);
  }
  if (snapshot.lens.archive_band !== derived.archive_band) {
    throw new Error(
      `lens.archive_band: 与 members 不一致（${snapshot.lens.archive_band} !== ${derived.archive_band}）`
    );
  }
  if (!isPlainObject(snapshot.lens.rings)) {
    throw new Error("lens.rings: 必须是对象");
  }
  ["closed", "open", "unknown"].forEach((ring) => {
    if (snapshot.lens.rings[ring] !== derived.rings[ring]) {
      throw new Error(
        `lens.rings.${ring}: 与 members 不一致（${snapshot.lens.rings[ring]} !== ${derived.rings[ring]}）`
      );
    }
  });
  if (typeof snapshot.root !== "string" || !snapshot.root) {
    throw new Error("root: 必须是非空字符串");
  }
  if (snapshot.root_leaf_count !== undefined && snapshot.root_leaf_count !== snapshot.members.length) {
    throw new Error(
      `root_leaf_count: 必须等于 members 长度（${snapshot.root_leaf_count} !== ${snapshot.members.length}）`
    );
  }
  if (typeof snapshot.generated_at !== "string") {
    throw new Error("generated_at: 必须是字符串");
  }
  if (typeof snapshot.scope !== "string") {
    throw new Error("scope: 必须是字符串");
  }
  if (typeof snapshot.document_root !== "string") {
    throw new Error("document_root: 必须是字符串");
  }
  if (snapshot.relations !== undefined) {
    assertRelationsBlock(snapshot.relations);
  }
  return snapshot;
}

function assertRelationsBlock(relations) {
  if (!isPlainObject(relations)) {
    throw new Error("relations: 必须是对象");
  }
  if (relations.schema !== RELATION_SCHEMA) {
    throw new Error(
      `relations.schema: 期望 ${JSON.stringify(RELATION_SCHEMA)}，实际 ${JSON.stringify(relations.schema)}`
    );
  }
  if (RELATION_STATES.indexOf(relations.state) < 0) {
    throw new Error(
      `relations.state: 期望 ${JSON.stringify(RELATION_STATES)} 之一，实际 ${JSON.stringify(relations.state)}`
    );
  }
  if (!Array.isArray(relations.items)) {
    throw new Error("relations.items: 必须是数组");
  }
  if (!isPlainObject(relations.counts)) {
    throw new Error("relations.counts: 必须是对象");
  }
  if (!Number.isInteger(relations.counts.total) || relations.counts.total < 0) {
    throw new Error(
      `relations.counts.total: 必须是非负整数，实际 ${JSON.stringify(relations.counts.total)}`
    );
  }
}

/**
 * Validate a snapshot produced by the real-snapshot producer.
 * Throws an Error whose message names the offending field.
 *
 * v3 deliberately does NOT require `state` / `state_counts` / `clusters` /
 * `views`: those depended on the removed `active` support set.
 */
export function assertRealSnapshot(snapshot) {
  if (!isPlainObject(snapshot)) {
    throw new Error("snapshot: 必须是对象");
  }
  if (ACCEPTED_SCHEMAS.indexOf(snapshot.schema) < 0) {
    throw new Error(
      `schema: 期望 ${JSON.stringify(ACCEPTED_SCHEMAS)} 之一，实际 ${JSON.stringify(snapshot.schema)}`
    );
  }
  if (snapshot.schema === SCHEMA_V3) {
    return assertRealSnapshotV3(snapshot);
  }
  for (const key of REQUIRED_TOP_LEVEL) {
    if (!(key in snapshot) || snapshot[key] === undefined) {
      throw new Error(`缺少顶层字段: ${key}`);
    }
  }
  if (!isPlainObject(snapshot.state)) {
    throw new Error("state: 必须是对象");
  }
  for (const key of STATE_KEYS) {
    if (typeof snapshot.state[key] !== "string") {
      throw new Error(`state.${key}: 必须是字符串`);
    }
  }
  if (!isPlainObject(snapshot.state_counts)) {
    throw new Error("state_counts: 必须是对象");
  }
  if (!Array.isArray(snapshot.members)) {
    throw new Error("members: 必须是数组");
  }
  const seenMemberIds = new Set();
  snapshot.members.forEach((member, index) => {
    if (!isPlainObject(member)) {
      throw new Error(`members[${index}]: 必须是对象`);
    }
    if (typeof member.id !== "string" || !member.id) {
      throw new Error(`members[${index}].id: 必须是非空字符串`);
    }
    if (seenMemberIds.has(member.id)) {
      throw new Error(`members[${index}].id: 重复的 id ${JSON.stringify(member.id)}`);
    }
    seenMemberIds.add(member.id);
    if (typeof member.document_ref !== "string" || !member.document_ref.trim()) {
      throw new Error(`members[${index}].document_ref: 必须是非空字符串`);
    }
    if (typeof member.family !== "string" || !member.family.trim()) {
      throw new Error(`members[${index}].family: 必须是非空字符串`);
    }
    if (!isPlainObject(member.state)) {
      throw new Error(`members[${index}].state: 必须是对象`);
    }
    for (const key of STATE_KEYS) {
      if (typeof member.state[key] !== "string") {
        throw new Error(`members[${index}].state.${key}: 必须是字符串`);
      }
    }
  });
  if (!Array.isArray(snapshot.clusters)) {
    throw new Error("clusters: 必须是数组");
  }
  if (!isPlainObject(snapshot.views)) {
    throw new Error("views: 必须是对象");
  }
  for (const kind of REQUIRED_VIEW_KEYS) {
    if (!isPlainObject(snapshot.views[kind])) {
      throw new Error(`views.${kind}: 必须是对象`);
    }
  }
  if (sourceViewKey(snapshot.views) === null) {
    throw new Error("views.sources: 必须存在（或兼容的 views.evidence）");
  }
  if (!isPlainObject(snapshot.counts)) {
    throw new Error("counts: 必须是对象");
  }
  if (!Number.isInteger(snapshot.counts.claims) || snapshot.counts.claims < 0) {
    throw new Error(
      `counts.claims: 必须是非负整数，实际 ${JSON.stringify(snapshot.counts.claims)}`
    );
  }
  if (snapshot.members.length !== snapshot.counts.claims) {
    throw new Error(
      `members: 长度必须等于 counts.claims（members ${snapshot.members.length} !== claims ${snapshot.counts.claims}）`
    );
  }
  if ("relations" in snapshot && snapshot.relations !== undefined) {
    const relations = snapshot.relations;
    if (!isPlainObject(relations)) {
      throw new Error("relations: 必须是对象");
    }
    if (relations.schema !== RELATION_SCHEMA) {
      throw new Error(
        `relations.schema: 期望 ${JSON.stringify(RELATION_SCHEMA)}，实际 ${JSON.stringify(relations.schema)}`
      );
    }
    if (RELATION_STATES.indexOf(relations.state) < 0) {
      throw new Error(
        `relations.state: 期望 ${JSON.stringify(RELATION_STATES)} 之一，实际 ${JSON.stringify(relations.state)}`
      );
    }
    if (!Array.isArray(relations.items)) {
      throw new Error("relations.items: 必须是数组");
    }
    if (!isPlainObject(relations.counts)) {
      throw new Error("relations.counts: 必须是对象");
    }
    if (
      !Number.isInteger(relations.counts.total) ||
      relations.counts.total < 0
    ) {
      throw new Error(
        `relations.counts.total: 必须是非负整数，实际 ${JSON.stringify(relations.counts.total)}`
      );
    }
  }
  if (typeof snapshot.root !== "string" || !snapshot.root) {
    throw new Error("root: 必须是非空字符串");
  }
  if (typeof snapshot.generated_at !== "string") {
    throw new Error("generated_at: 必须是字符串");
  }
  if (typeof snapshot.scope !== "string") {
    throw new Error("scope: 必须是字符串");
  }
  if (typeof snapshot.document_root !== "string") {
    throw new Error("document_root: 必须是字符串");
  }
  return snapshot;
}

/** Group strictly by `state.S`: settled → 已闭合, open → 未闭合, else 当前不可判定. */
export function stateGroup(memberOrState) {
  const vector = vectorOf(memberOrState);
  const { base } = parseComponent(vector.S);
  if (base === "settled") return GROUP_CLOSED;
  if (base === "open") return GROUP_OPEN;
  return GROUP_UNDECIDABLE;
}

/** Short pill label consistent with `stateGroup`, optionally carrying the S count. */
export function statePill(memberOrState) {
  const vector = vectorOf(memberOrState);
  const { count } = parseComponent(vector.S);
  const group = stateGroup(memberOrState);
  return count > 0 ? `${group} (${count})` : group;
}

/**
 * Full I/V/C/S detail for dossier + tooltip.
 * `V` that is not `valid` is labelled 未验证 (the raw value is preserved).
 */
export function stateDetail(state) {
  const vector = vectorOf(state);
  const labels = { I: "完整性", V: "验证", C: "完备性", S: "闭合" };
  const rows = STATE_KEYS.map((key) => {
    const raw = typeof vector[key] === "string" ? vector[key] : "unknown";
    const { base } = parseComponent(raw);
    let label = labels[key];
    if (key === "V" && base !== "valid") label = "未验证";
    const unknown =
      base === "unknown" ||
      base === "conflict" ||
      (key === "V" && base !== "valid");
    return { key, label, value: raw, unknown };
  });
  const byKey = {};
  rows.forEach((row) => {
    byKey[row.key] = row.value;
  });
  return { I: byKey.I, V: byKey.V, C: byKey.C, S: byKey.S, rows };
}

function deriveFamilies(members) {
  const families = {};
  members.forEach((member) => {
    const family = familyOf(member);
    families[family] = (families[family] || 0) + 1;
  });
  return families;
}

function deriveAuthority(members) {
  const authority = {};
  members.forEach((member) => {
    const kind =
      member && isPlainObject(member.authority) && typeof member.authority.kind === "string"
        ? member.authority.kind
        : "none";
    authority[kind] = (authority[kind] || 0) + 1;
  });
  return authority;
}

function numericOr(value, fallback) {
  return value === undefined || value === null || value === "" || Number.isNaN(Number(value))
    ? fallback
    : Number(value);
}

/** Derive every headline count from the snapshot (never from literals). */
export function deriveCounts(snapshot) {
  const source = isPlainObject(snapshot) ? snapshot : {};
  const members = Array.isArray(source.members) ? source.members : [];
  const counts = isPlainObject(source.counts) ? source.counts : {};
  const isV3 = source.schema === SCHEMA_V3;

  let groups;
  let lenses = null;
  if (isV3) {
    lenses = lensCounts(source);
    groups = {
      closed: lenses.rings.closed,
      open: lenses.rings.open,
      undecidable: lenses.rings.unknown,
      archived: lenses.archive_band,
    };
  } else {
    groups = { closed: 0, open: 0, undecidable: 0, archived: 0 };
    members.forEach((member) => {
      const group = stateGroup(member);
      if (group === GROUP_CLOSED) groups.closed += 1;
      else if (group === GROUP_OPEN) groups.open += 1;
      else groups.undecidable += 1;
    });
  }

  const families = isPlainObject(counts.families)
    ? { ...counts.families }
    : deriveFamilies(members);
  const authority = isPlainObject(counts.authority)
    ? { ...counts.authority }
    : deriveAuthority(members);

  const sourcesFallback = members.filter((member) => sourcesOf(member).length > 0).length;
  const documentsFallback = new Set(
    members.map((member) => member.document_ref).filter(Boolean)
  ).size;

  return {
    documents: numericOr(counts.documents, documentsFallback),
    claims: numericOr(counts.claims, members.length),
    families,
    groups,
    lenses,
    authority,
    sourcesPresent: numericOr(
      counts.sources_present,
      numericOr(counts.evidence_present, sourcesFallback)
    ),
    clusters: isV3 ? 0 : Array.isArray(source.clusters) ? source.clusters.length : 0,
    views: isV3 ? 0 : isPlainObject(source.views) ? Object.keys(source.views).length : 0,
  };
}

/** Family is a classification only; it never decides closure. */
export function familyOf(member) {
  if (isPlainObject(member) && typeof member.family === "string" && member.family) {
    return member.family;
  }
  return "state";
}

/**
 * Derive lens groups from a ViewGraph dictionary only:
 * nodes grouped by `node.kind`, edges grouped by `edge.kind`.
 * The classification table is never read here.
 */
export function lensGroups(viewGraph) {
  const graph = isPlainObject(viewGraph) ? viewGraph : {};
  const nodes = Array.isArray(graph.nodes) ? graph.nodes.slice() : [];
  const edges = Array.isArray(graph.edges) ? graph.edges.slice() : [];
  const byKind = {};
  const edgesByKind = {};

  const ordered = nodes.slice().sort((left, right) => {
    const leftKind = String((left && left.kind) || "unknown");
    const rightKind = String((right && right.kind) || "unknown");
    if (leftKind !== rightKind) return leftKind < rightKind ? -1 : 1;
    const leftId = String((left && left.id) || "");
    const rightId = String((right && right.id) || "");
    if (leftId === rightId) return 0;
    return leftId < rightId ? -1 : 1;
  });

  ordered.forEach((node) => {
    const kind = String((node && node.kind) || "unknown");
    if (!byKind[kind]) byKind[kind] = [];
    byKind[kind].push(node);
  });
  edges.forEach((edge) => {
    const kind = String((edge && edge.kind) || "unknown");
    if (!edgesByKind[kind]) edgesByKind[kind] = [];
    edgesByKind[kind].push(edge);
  });

  return {
    byKind,
    edgesByKind,
    nodes,
    edges,
    legend: isPlainObject(graph.legend) ? { ...graph.legend } : {},
  };
}

/** Repo-relative document link; the page is served from the repo root. */
export function documentHref(member) {
  if (!isPlainObject(member)) return null;
  const ref = member.document_ref;
  if (typeof ref !== "string" || !ref.trim()) return null;
  return `/${encodeRepoRef(ref)}`;
}

/** Repo-relative first-source link; kept for tests/compat, never used by the UI. */
export function sourceHref(member) {
  const list = sourcesOf(member);
  for (const entry of list) {
    const ref = sourceRefOf(entry);
    if (ref) return `/${encodeRepoRef(ref)}`;
  }
  return null;
}

/** Cluster for a member, matched by (scope, claim_type); null when absent. */
export function clusterOfMember(snapshot, member) {
  if (!isPlainObject(snapshot) || !isPlainObject(member)) return null;
  if (snapshot.schema === SCHEMA_V3) return null;
  const clusters = Array.isArray(snapshot.clusters) ? snapshot.clusters : [];
  const scope = typeof snapshot.scope === "string" ? snapshot.scope : null;
  const claimType = typeof member.claim_type === "string" ? member.claim_type : null;
  for (const cluster of clusters) {
    if (!isPlainObject(cluster)) continue;
    if (scope !== null && typeof cluster.scope === "string" && cluster.scope !== scope) {
      continue;
    }
    if (claimType !== null) {
      if (typeof cluster.claim_type === "string" && cluster.claim_type !== claimType) {
        continue;
      }
      if (
        typeof cluster.key === "string" &&
        cluster.key !== `${scope}::${claimType}` &&
        typeof cluster.claim_type !== "string"
      ) {
        continue;
      }
    }
    return cluster;
  }
  return null;
}

/**
 * Scope of a v3 member used by the derived same-family fold layer.
 *
 * `member.scope` (header scope, projected add-only by the producer) wins.
 * When it is absent the value degrades without throwing: an
 * `.eureka/.anchors/specs/<task>/...` document_ref maps to `<task>`, else the
 * member `corpus` is used. `""` means no derivation input at all.
 */
export function scopeOfMember(member) {
  if (!isPlainObject(member)) return "";
  if (typeof member.scope === "string" && member.scope.trim()) return member.scope.trim();
  const ref =
    typeof member.document_ref === "string"
      ? member.document_ref.replace(/\\/g, "/")
      : "";
  const taskMatch = /(?:^|\/)\.?eureka\/\.anchors\/specs\/([^/]+)(?:\/|$)/.exec(ref);
  if (taskMatch && taskMatch[1]) return taskMatch[1];
  if (typeof member.corpus === "string" && member.corpus.trim()) return member.corpus.trim();
  return "";
}

/**
 * Same-family fold key (H-04): `scope::claim_type`. Pure, never throws.
 * Missing scope/claim_type fall back to `unknown` so grouping stays total.
 */
export function clusterKeyOfMember(member) {
  if (!isPlainObject(member)) return "";
  const scope = scopeOfMember(member) || "unknown";
  const claimType =
    typeof member.claim_type === "string" && member.claim_type.trim()
      ? member.claim_type.trim()
      : "unknown";
  return `${scope}::${claimType}`;
}

/**
 * Group members by the derived same-family fold key. Returns deterministic
 * `{key, count, members}` groups sorted by key; input is treated read-only.
 */
export function clusterGroupsOf(members) {
  const list = membersArray(members);
  const groups = new Map();
  list.forEach((member) => {
    if (!isPlainObject(member)) return;
    const key = clusterKeyOfMember(member);
    if (!groups.has(key)) groups.set(key, { key, count: 0, members: [] });
    const group = groups.get(key);
    group.members.push(member);
    group.count += 1;
  });
  return Array.from(groups.values()).sort((left, right) =>
    left.key < right.key ? -1 : left.key > right.key ? 1 : 0
  );
}

/* ------------------------------------------------ prokaryon snapshot adapter */

/**
 * Live/prokaryon snapshot schema produced by the bridge
 * (`GET /api/hsg/snapshot`, `u0_http_bridge.hsg_snapshot_payload`).
 *
 * The UI model below consumes `hsg-real-snapshot/v2`; this adapter is a
 * *conservative* projection for the `?source=prokaryon` path only.  It never
 * invents closure, authority or sources: I/V/C stay `unknown`, `S` comes from
 * the anchor `status`, and a missing relation block is not fabricated as
 * "no relations" (`provenance.relations_state` stays explicit).
 */
export const PROKARYON_SNAPSHOT_SCHEMA = "hsg-snapshot/v1";

function prokaryonAnchorNodeId(anchorId, generation) {
  const id = String(anchorId || "");
  if (generation === undefined || generation === null) return `anchor:${id}`;
  return `anchor:${id}@${generation}`;
}

/** Only `closed`/`settled` and `open` map to a group; everything else is unknown. */
function prokaryonStateOf(status) {
  const value = String(status || "").trim();
  if (value === "closed" || value === "settled" || value === "已闭合") return "settled";
  if (value === "open" || value === "未闭合") return "open";
  return "unknown";
}

function prokaryonFamilyOf(claimType) {
  if (claimType === "closure") return "state";
  if (claimType === "craft") return "craft";
  return "other";
}

function prokaryonScopeOf(anchors) {
  const scopes = [];
  anchors.forEach((anchor) => {
    if (isPlainObject(anchor) && typeof anchor.scope === "string" && anchor.scope) {
      if (scopes.indexOf(anchor.scope) < 0) scopes.push(anchor.scope);
    }
  });
  if (scopes.length === 1) return scopes[0];
  return "prokaryon";
}

function prokaryonEmptyViews() {
  return {
    constellation: { nodes: [], edges: [], legend: {} },
    task: { nodes: [], edges: [], legend: {} },
    time: { nodes: [], edges: [], legend: {} },
    responsibility: { nodes: [], edges: [], legend: {} },
    sources: { nodes: [], edges: [], legend: {} },
  };
}

/**
 * Project a `hsg-snapshot/v1` payload into the UI's `hsg-real-snapshot/v2`
 * shape.  Throws on any other schema; callers must fall back explicitly (the
 * static H-14 snapshot is a separate, clearly labelled fallback).
 */
export function adaptProkaryonSnapshot(payload) {
  if (!isPlainObject(payload)) {
    throw new Error("prokaryon snapshot: 必须是对象");
  }
  if (payload.schema !== PROKARYON_SNAPSHOT_SCHEMA) {
    throw new Error(
      `prokaryon schema: 期望 ${JSON.stringify(PROKARYON_SNAPSHOT_SCHEMA)}，实际 ${JSON.stringify(payload.schema)}`
    );
  }
  const rawAnchors = Array.isArray(payload.anchors) ? payload.anchors : [];
  const anchors = rawAnchors.filter((anchor) => isPlainObject(anchor));
  const scope = prokaryonScopeOf(anchors);
  const seen = new Set();
  const members = anchors.map((anchor, index) => {
    let anchorId = String(anchor.anchor_id || anchor.id || anchor.path || `anchor-${index}`);
    let id = anchorId;
    if (seen.has(id)) id = `${anchorId}#${index}`;
    seen.add(id);
    const path = typeof anchor.path === "string" ? anchor.path : "";
    const claimType = typeof anchor.claim_type === "string" ? anchor.claim_type : "";
    const status = typeof anchor.status === "string" ? anchor.status : "";
    return {
      id,
      anchor_id: anchorId,
      generation: anchor.generation === undefined ? null : anchor.generation,
      subject: { kind: path ? "document" : "anchor", id: path || id },
      claim_type: claimType,
      family: prokaryonFamilyOf(claimType),
      doc_kind: "",
      state: { I: "unknown", V: "unknown", C: "unknown", S: prokaryonStateOf(status) },
      status,
      asserted_status: status,
      authority: { kind: "none" },
      sources: [],
      evidence: [],
      asserted_at: typeof anchor.asserted_at === "string" ? anchor.asserted_at : "",
      document_ref: path || id,
      origin: typeof anchor.origin === "string" ? anchor.origin : "",
      source_state: typeof anchor.source_state === "string" ? anchor.source_state : "",
    };
  });

  const nodeByAnchor = new Map();
  const anchorNodes = [];
  members.forEach((member) => {
    const node = prokaryonAnchorNodeId(member.anchor_id, member.generation);
    nodeByAnchor.set(String(member.anchor_id), node);
    nodeByAnchor.set(String(member.id), node);
    anchorNodes.push({
      id: node,
      kind: "anchor",
      label: member.document_ref,
      attributes: { anchor_id: member.anchor_id, status: member.status },
    });
  });

  const relationBlock = isPlainObject(payload.relations) ? payload.relations : null;
  const rawRelationItems =
    relationBlock && Array.isArray(relationBlock.items)
      ? relationBlock.items.filter((item) => isPlainObject(item))
      : [];
  const edges = [];
  let resolvedRelations = 0;
  let unresolvedRelations = 0;
  rawRelationItems.forEach((item) => {
    const sourceKey = String(item.anchor_id || item.claim_id || "");
    const sourceNode =
      nodeByAnchor.get(sourceKey) || prokaryonAnchorNodeId(sourceKey, item.generation);
    const list = Array.isArray(item.relations) ? item.relations : [];
    list.forEach((relation) => {
      if (!isPlainObject(relation) || !relation.type) return;
      const targetKey = String(relation.target || "");
      const knownTarget = nodeByAnchor.get(targetKey);
      const targetNode = knownTarget || prokaryonAnchorNodeId(targetKey, undefined);
      edges.push({ kind: String(relation.type), source: sourceNode, target: targetNode });
      if (relation.unresolved === true || !knownTarget) unresolvedRelations += 1;
      else resolvedRelations += 1;
    });
  });

  const stateCounts = {
    I: { unknown: members.length },
    V: { unknown: members.length },
    C: { unknown: members.length },
    S: {},
  };
  const familyCounts = {};
  const authorityCounts = {};
  const documentRefs = new Set();
  members.forEach((member) => {
    const group = member.state.S;
    stateCounts.S[group] = (stateCounts.S[group] || 0) + 1;
    familyCounts[member.family] = (familyCounts[member.family] || 0) + 1;
    authorityCounts[member.authority.kind] = (authorityCounts[member.authority.kind] || 0) + 1;
    documentRefs.add(member.document_ref);
  });

  const clusterTypes = [];
  members.forEach((member) => {
    if (member.claim_type && clusterTypes.indexOf(member.claim_type) < 0) {
      clusterTypes.push(member.claim_type);
    }
  });
  const clusters = clusterTypes.map((claimType) => ({
    key: `${scope}::${claimType}`,
    scope,
    claim_type: claimType,
    critical: false,
    critical_reasons: [],
  }));

  const views = prokaryonEmptyViews();
  views.constellation.nodes = anchorNodes;
  views.constellation.edges = edges;

  const data = {
    schema: "hsg-real-snapshot/v2",
    source: "prokaryon",
    generated_at: typeof payload.generated_at === "string" ? payload.generated_at : "",
    scope,
    document_root: "",
    producer: "u0_http_bridge.hsg_snapshot_payload",
    counts: {
      documents: documentRefs.size,
      claims: members.length,
      families: familyCounts,
      authority: authorityCounts,
      sources_present: 0,
    },
    state: { I: "unknown", V: "unknown", C: "unknown", S: "unknown" },
    state_counts: stateCounts,
    clusters,
    root: "prokaryon",
    members,
    views,
    provenance: {
      bridge_schema: payload.schema,
      bridge_source: payload.source || "unknown",
      session_id: payload.session_id || "",
      confirmed_empty: payload.confirmed_empty === true,
      status: isPlainObject(payload.status) ? { ...payload.status } : {},
      coverage: isPlainObject(payload.coverage) ? { ...payload.coverage } : {},
      relations_state:
        relationBlock && typeof relationBlock.state === "string"
          ? relationBlock.state
          : "unavailable",
    },
  };

  const relationState =
    relationBlock && relationBlock.state === "captured"
      ? "captured"
      : relationBlock && relationBlock.state === "none"
        ? "none"
        : null;
  if (relationState !== null) {
    const byType = {};
    edges.forEach((edge) => {
      byType[edge.kind] = (byType[edge.kind] || 0) + 1;
    });
    data.relations = {
      schema: "anchor-relation/v2",
      state: relationState,
      items: rawRelationItems.map((item) => ({ ...item })),
      counts: {
        total: edges.length,
        resolved: resolvedRelations,
        unresolved: unresolvedRelations,
        by_type: byType,
      },
    };
  }

  return data;
}
