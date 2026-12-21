/**
 * Pure-function tests for ui/src/real_model.js (node --test, no dependencies).
 *
 * Run (via Python subprocess on Windows; see harness):
 *   node --test modules/模块13_Homura-s-gun锚点契约/ui/tests/real_model.test.mjs
 *
 * The v3 grouping truth is `member.lens` derived from `member.status` only.
 * `state.S` grouping (`stateGroup`) is kept as a legacy v1/v2 compatibility
 * surface and is NOT a UI grouping source.
 */

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  assertRealSnapshot,
  claimTypeLabel,
  clusterOfMember,
  deriveCounts,
  documentHref,
  familyOf,
  familyView,
  lensCounts,
  lensGroups,
  lensOf,
  membersInLens,
  sourceRefOf,
  sourceStats,
  sourcesOf,
  stateDetail,
  stateGroup,
  statePill,
  viewCountsInLens,
} from "../src/real_model.js";

const SCHEMA = "hsg-real-snapshot/v1";

function makeMember(id, stateS, overrides = {}) {
  return {
    id,
    anchor_id: id,
    generation: 0,
    subject: { kind: "task", id },
    claim_type: "closure",
    family: "state",
    doc_kind: "closure",
    state: { I: "intact", V: "unknown", C: "complete", S: stateS },
    status: "declared",
    asserted_status: "declared",
    authority: { kind: "human", actor: "test" },
    evidence: [],
    asserted_at: "2026-01-01T00:00:00Z",
    document_ref: `tests/fixtures/docs/${id}.md`,
    carrier: "header",
    position_ok: true,
    ...overrides,
  };
}

function makeSnapshot(overrides = {}) {
  return {
    schema: SCHEMA,
    source: "header",
    generated_at: "2026-11-16T00:00:00Z",
    scope: "f37/homura-s-gun",
    document_root: "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents",
    producer: "modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py",
    counts: {
      documents: 2,
      claims: 2,
      families: { state: 1, craft: 1 },
      authority: { human: 2 },
      evidence_present: 0,
    },
    state: { I: "intact", V: "unknown", C: "complete", S: "open(1)" },
    state_counts: {
      I: { intact: 2 },
      V: { unknown: 2 },
      C: { complete: 2 },
      S: { settled: 1, open: 1 },
    },
    clusters: [
      {
        key: "f37/homura-s-gun::closure",
        scope: "f37/homura-s-gun",
        claim_type: "closure",
        members: 2,
        state: { I: "intact", V: "unknown", C: "complete", S: "open(1)" },
        critical: false,
        critical_reasons: [],
      },
    ],
    root: "sha256:" + "a".repeat(64),
    members: [makeMember("a1", "settled"), makeMember("a2", "open(1)")],
    views: {
      constellation: { view: "constellation", depth: 2, nodes: [], edges: [] },
      task: { view: "task", depth: 2, nodes: [], edges: [] },
      evidence: { view: "evidence", depth: 2, nodes: [], edges: [] },
      time: { view: "time", depth: 2, nodes: [], edges: [] },
      responsibility: { view: "responsibility", depth: 2, nodes: [], edges: [] },
    },
    provenance: { source: "anchor-header" },
    ...overrides,
  };
}

// ---------------------------------------------------------------------------
// assertRealSnapshot
// ---------------------------------------------------------------------------

test("assertRealSnapshot: a valid minimal snapshot passes and is returned", () => {
  const snapshot = makeSnapshot();
  assert.equal(assertRealSnapshot(snapshot), snapshot);
});

test("assertRealSnapshot: missing schema throws", () => {
  const snapshot = makeSnapshot();
  delete snapshot.schema;
  assert.throws(() => assertRealSnapshot(snapshot), Error);
});

test("assertRealSnapshot: wrong schema throws", () => {
  assert.throws(() => assertRealSnapshot(makeSnapshot({ schema: "bogus/v0" })), /schema/);
});

test("assertRealSnapshot: missing members throws", () => {
  const snapshot = makeSnapshot();
  delete snapshot.members;
  assert.throws(() => assertRealSnapshot(snapshot), /members/);
});

test("assertRealSnapshot: missing member.state.S throws", () => {
  const snapshot = makeSnapshot();
  delete snapshot.members[0].state.S;
  assert.throws(() => assertRealSnapshot(snapshot), /members\[0\]\.state\.S/);
});

test("assertRealSnapshot: missing views throws", () => {
  const snapshot = makeSnapshot();
  delete snapshot.views;
  assert.throws(() => assertRealSnapshot(snapshot), /views/);
});

test("assertRealSnapshot: non-object input throws", () => {
  assert.throws(() => assertRealSnapshot(null), Error);
  assert.throws(() => assertRealSnapshot("nope"), Error);
});

// ---------------------------------------------------------------------------
// assertRealSnapshot: strengthened fail-closed checks (members/claims, views, ids)
// ---------------------------------------------------------------------------

test("assertRealSnapshot: members.length must equal counts.claims", () => {
  const snapshot = makeSnapshot();
  snapshot.counts.claims = 3;
  assert.throws(() => assertRealSnapshot(snapshot), /members.*counts\.claims/);
});

test("assertRealSnapshot: counts.claims must be a non-negative integer", () => {
  const snapshot = makeSnapshot();
  snapshot.counts.claims = "2";
  assert.throws(() => assertRealSnapshot(snapshot), /counts\.claims/);
});

test("assertRealSnapshot: missing views.time throws", () => {
  const snapshot = makeSnapshot();
  delete snapshot.views.time;
  assert.throws(() => assertRealSnapshot(snapshot), /views\.time/);
});

test("assertRealSnapshot: views.task set to null throws", () => {
  const snapshot = makeSnapshot();
  snapshot.views.task = null;
  assert.throws(() => assertRealSnapshot(snapshot), /views\.task/);
});

test("assertRealSnapshot: member without document_ref throws", () => {
  const snapshot = makeSnapshot();
  delete snapshot.members[0].document_ref;
  assert.throws(() => assertRealSnapshot(snapshot), /members\[0\]\.document_ref/);
});

test("assertRealSnapshot: member without family throws", () => {
  const snapshot = makeSnapshot();
  delete snapshot.members[0].family;
  assert.throws(() => assertRealSnapshot(snapshot), /members\[0\]\.family/);
});

test("assertRealSnapshot: duplicate member id throws", () => {
  const snapshot = makeSnapshot();
  snapshot.members[1].id = snapshot.members[0].id;
  assert.throws(() => assertRealSnapshot(snapshot), /重复/);
});

test("assertRealSnapshot: the real ui/data/real_snapshot.json passes", () => {
  const path = new URL("../data/real_snapshot.json", import.meta.url);
  const snapshot = JSON.parse(readFileSync(path, "utf8"));
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  assert.ok(
    ["hsg-real-snapshot/v1", "hsg-real-snapshot/v2", "hsg-real-snapshot/v3"].includes(snapshot.schema)
  );
  assert.equal(snapshot.members.length, snapshot.counts.claims);
});

// ---------------------------------------------------------------------------
// stateGroup / statePill
// ---------------------------------------------------------------------------

test("stateGroup: settled -> 已闭合", () => {
  assert.equal(stateGroup({ S: "settled" }), "已闭合");
});

test("stateGroup: open(1) -> 未闭合", () => {
  assert.equal(stateGroup({ S: "open(1)" }), "未闭合");
  assert.equal(stateGroup({ state: { S: "open(2)" } }), "未闭合");
});

test("stateGroup: unknown -> 当前不可判定", () => {
  assert.equal(stateGroup({ S: "unknown" }), "当前不可判定");
});

test("stateGroup: conflict(2) -> 当前不可判定", () => {
  assert.equal(stateGroup({ S: "conflict(2)" }), "当前不可判定");
});

test("stateGroup negative: open(1) must never be reported as 已闭合", () => {
  // Explicit red-first pin: this is the exact leak the audit guards against.
  assert.notStrictEqual(stateGroup({ S: "open(1)" }), "已闭合");
});

test("stateGroup ignores member.status (state.S is the only truth)", () => {
  assert.equal(stateGroup({ S: "open(1)", status: "closed" }), "未闭合");
  assert.equal(stateGroup({ S: "settled", status: "declared" }), "已闭合");
});

test("statePill: carries the S count and mirrors the group", () => {
  assert.equal(statePill({ S: "open(1)" }), "未闭合 (1)");
  assert.equal(statePill({ S: "settled" }), "已闭合");
  assert.equal(statePill({ S: "conflict(2)" }), "当前不可判定 (2)");
  assert.equal(statePill({ S: "unknown" }), "当前不可判定");
});

// ---------------------------------------------------------------------------
// stateDetail
// ---------------------------------------------------------------------------

test("stateDetail: V=unknown is labelled 未验证 and keeps the raw value", () => {
  const detail = stateDetail({ I: "intact", V: "unknown", C: "complete", S: "open(1)" });
  const vRow = detail.rows.find((row) => row.key === "V");
  assert.equal(vRow.label, "未验证");
  assert.equal(vRow.unknown, true);
  assert.equal(detail.V, "unknown");
  assert.equal(detail.S, "open(1)");
  assert.equal(detail.rows.length, 4);
});

test("stateDetail: V=suspect(1) is preserved verbatim and still 未验证", () => {
  const detail = stateDetail({ I: "intact", V: "suspect(1)", C: "complete", S: "open(1)" });
  const vRow = detail.rows.find((row) => row.key === "V");
  assert.equal(vRow.value, "suspect(1)");
  assert.equal(vRow.label, "未验证");
  assert.equal(detail.V, "suspect(1)");
});

test("stateDetail: only a real V=valid is not marked 未验证", () => {
  const detail = stateDetail({ I: "intact", V: "valid", C: "complete", S: "settled" });
  const vRow = detail.rows.find((row) => row.key === "V");
  assert.equal(vRow.label, "验证");
  assert.equal(vRow.unknown, false);
});

test("stateDetail: unknown I is flagged while C=complete is not", () => {
  const detail = stateDetail({ I: "unknown", V: "valid", C: "complete", S: "settled" });
  const rows = Object.fromEntries(detail.rows.map((row) => [row.key, row]));
  assert.equal(rows.I.unknown, true);
  assert.equal(rows.C.unknown, false);
});

// ---------------------------------------------------------------------------
// deriveCounts
// ---------------------------------------------------------------------------

test("deriveCounts: groups come from members; families/authority come from input", () => {
  const counts = deriveCounts(makeSnapshot());
  assert.equal(counts.groups.closed, 1);
  assert.equal(counts.groups.open, 1);
  assert.equal(counts.groups.undecidable, 0);
  assert.deepEqual(counts.families, { state: 1, craft: 1 });
  assert.deepEqual(counts.authority, { human: 2 });
  assert.equal(counts.documents, 2);
  assert.equal(counts.claims, 2);
  assert.equal(counts.clusters, 1);
  assert.equal(counts.views, 5);
});

test("deriveCounts hard counter: flipping a member S to settled changes the group counts", () => {
  const snapshot = makeSnapshot();
  const before = deriveCounts(snapshot);
  const flipped = structuredClone(snapshot);
  flipped.members[1].state.S = "settled";
  const after = deriveCounts(flipped);
  assert.equal(after.groups.closed, 2);
  assert.equal(after.groups.open, 0);
  assert.notEqual(after.groups.closed, before.groups.closed);
  assert.notEqual(after.groups.open, before.groups.open);
});

test("deriveCounts: changed families/authority numbers propagate", () => {
  const snapshot = makeSnapshot();
  snapshot.counts.families = { craft: 9 };
  snapshot.counts.authority = { gn004: 7 };
  const counts = deriveCounts(snapshot);
  assert.deepEqual(counts.families, { craft: 9 });
  assert.deepEqual(counts.authority, { gn004: 7 });
});

test("deriveCounts: family/authority fall back to members when counts omit them", () => {
  const snapshot = makeSnapshot();
  delete snapshot.counts.families;
  delete snapshot.counts.authority;
  const counts = deriveCounts(snapshot);
  assert.deepEqual(counts.families, { state: 2 });
  assert.deepEqual(counts.authority, { human: 2 });
});

test("deriveCounts: documents/claims fall back to members when counts omit them", () => {
  const snapshot = makeSnapshot();
  delete snapshot.counts.documents;
  delete snapshot.counts.claims;
  const counts = deriveCounts(snapshot);
  assert.equal(counts.documents, 2);
  assert.equal(counts.claims, 2);
});

// ---------------------------------------------------------------------------
// lensGroups
// ---------------------------------------------------------------------------

test("lensGroups: groups nodes/edges by kind from the ViewGraph only", () => {
  const graph = {
    nodes: [
      { id: "n2", kind: "b" },
      { id: "n1", kind: "a" },
      { id: "n3", kind: "a" },
    ],
    edges: [
      { source: "n1", target: "n2", kind: "e1" },
      { source: "n2", target: "n3", kind: "e2" },
      { source: "n1", target: "n3", kind: "e1" },
    ],
    legend: { color: "x" },
    classification: { state: 36, craft: 5 },
  };
  const lens = lensGroups(graph);
  assert.deepEqual(Object.keys(lens.byKind).sort(), ["a", "b"]);
  assert.equal(lens.byKind.a.length, 2);
  assert.deepEqual(
    lens.byKind.a.map((node) => node.id),
    ["n1", "n3"]
  );
  assert.equal(lens.edgesByKind.e1.length, 2);
  assert.equal(lens.edgesByKind.e2.length, 1);
  assert.deepEqual(lens.legend, { color: "x" });
  assert.equal(JSON.stringify(lens.byKind).includes("classification"), false);
});

test("lensGroups: missing/empty graph yields empty groups", () => {
  const lens = lensGroups({});
  assert.deepEqual(lens.byKind, {});
  assert.deepEqual(lens.edgesByKind, {});
  assert.deepEqual(lens.nodes, []);
  assert.deepEqual(lens.edges, []);
});

// ---------------------------------------------------------------------------
// sourcesOf / sourceRefOf / claimTypeLabel / sourceStats (V2a dual-read)
// ---------------------------------------------------------------------------

test("sourcesOf: reads sources first, then legacy evidence, else []", () => {
  assert.deepEqual(sourcesOf({ sources: [{ ref: "a" }], evidence: [{ ref: "b" }] }), [
    { ref: "a" }
  ]);
  assert.deepEqual(sourcesOf({ evidence: [{ ref: "b" }] }), [{ ref: "b" }]);
  assert.deepEqual(sourcesOf({}), []);
  assert.deepEqual(sourcesOf(null), []);
});

test("sourceRefOf: string, ref and path entries", () => {
  assert.equal(sourceRefOf("docs/a.md"), "docs/a.md");
  assert.equal(sourceRefOf({ ref: "docs/b.md" }), "docs/b.md");
  assert.equal(sourceRefOf({ path: "docs/c.md" }), "docs/c.md");
  assert.equal(sourceRefOf({}), null);
  assert.equal(sourceRefOf(null), null);
});

test("claimTypeLabel: evidence and support both display 支撑 (V2a mapping)", () => {
  assert.equal(claimTypeLabel("evidence"), "支撑");
  assert.equal(claimTypeLabel("support"), "支撑");
  assert.equal(claimTypeLabel("closure"), "闭合");
  assert.equal(claimTypeLabel("craft"), "工艺");
  assert.equal(claimTypeLabel("something-else"), "其他");
  assert.notEqual(claimTypeLabel("evidence"), "evidence");
});

test("sourceStats on the real snapshot matches its schema era", () => {
  const path = new URL("../data/real_snapshot.json", import.meta.url);
  const snapshot = JSON.parse(readFileSync(path, "utf8"));
  const stats = sourceStats(snapshot);
  if (snapshot.schema === "hsg-real-snapshot/v3") {
    // Derive the expected source stats from members (never a frozen timestamp).
    let expectedRefs = 0;
    const expectedUnique = new Set();
    snapshot.members.forEach((member) => {
      sourcesOf(member).forEach((entry) => {
        expectedRefs += 1;
        const ref = sourceRefOf(entry);
        if (ref) expectedUnique.add(String(ref));
      });
    });
    assert.equal(stats.total, snapshot.members.length);
    assert.equal(stats.present, snapshot.members.length);
    assert.equal(stats.refs, expectedRefs);
    assert.equal(stats.unique, expectedUnique.size);
    assert.ok(stats.refs >= stats.present, "refs >= present");
    return;
  }
  assert.equal(stats.refs, 184);
  assert.equal(stats.unique, 55);
  assert.equal(stats.present, 44);
  assert.equal(stats.total, 44);
});

test("sourceStats on a constructed v2 snapshot reads sources / sources_of / source", () => {
  const snapshot = makeSnapshot({
    members: [
      makeMember("a1", "settled", {
        evidence: undefined,
        sources: [{ kind: "file", ref: "docs/a.md" }],
      }),
      makeMember("a2", "open(1)", {
        evidence: undefined,
        sources: [{ kind: "report", ref: "docs/b.md" }],
      }),
    ],
    counts: { documents: 2, claims: 2, sources_present: 2 },
    views: {
      constellation: { view: "constellation", nodes: [], edges: [] },
      task: { view: "task", nodes: [], edges: [] },
      sources: {
        view: "sources",
        nodes: [
          { id: "source:docs/a.md", kind: "source", label: "docs/a.md" },
          { id: "source:docs/b.md", kind: "source", label: "docs/b.md" },
        ],
        edges: [
          { source: "a1", target: "source:docs/a.md", kind: "sources_of" },
          { source: "a2", target: "source:docs/b.md", kind: "sources_of" },
        ],
      },
      time: { view: "time", nodes: [], edges: [] },
      responsibility: { view: "responsibility", nodes: [], edges: [] },
    },
    schema: "hsg-real-snapshot/v2",
  });
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  const stats = sourceStats(snapshot);
  assert.equal(stats.refs, 2);
  assert.equal(stats.unique, 2);
  assert.equal(stats.present, 2);
  assert.deepEqual(sourcesOf(snapshot.members[0]), [{ kind: "file", ref: "docs/a.md" }]);
});

// ---------------------------------------------------------------------------
// documentHref
// ---------------------------------------------------------------------------

test("documentHref: repo-relative link, URI-encoded, backslashes normalized", () => {
  assert.equal(
    documentHref({ document_ref: "tests/fixtures/a b/x.md" }),
    "/tests/fixtures/a%20b/x.md"
  );
  assert.equal(documentHref({ document_ref: "a\\b\\c.md" }), "/a/b/c.md");
});

test("documentHref: missing/empty ref returns null", () => {
  assert.equal(documentHref({}), null);
  assert.equal(documentHref({ document_ref: "" }), null);
  assert.equal(documentHref({ document_ref: "   " }), null);
  assert.equal(documentHref(null), null);
});

test("sourcesOf: first ref comes from object or string entries", () => {
  assert.equal(sourceRefOf(sourcesOf({ sources: [{ ref: "docs/e.md" }] })[0]), "docs/e.md");
  assert.equal(sourceRefOf(sourcesOf({ evidence: ["docs/str.md"] })[0]), "docs/str.md");
  assert.equal(sourceRefOf(sourcesOf({ sources: [{ path: "docs/p.md" }] })[0]), "docs/p.md");
});

test("sourcesOf: no sources returns []", () => {
  assert.deepEqual(sourcesOf({ sources: [] }), []);
  assert.deepEqual(sourcesOf({}), []);
  assert.deepEqual(sourcesOf(null), []);
});

// ---------------------------------------------------------------------------
// clusterOfMember / familyOf
// ---------------------------------------------------------------------------

test("clusterOfMember: hit by (scope, claim_type)", () => {
  const snapshot = makeSnapshot();
  const hit = clusterOfMember(snapshot, snapshot.members[0]);
  assert.ok(hit);
  assert.equal(hit.key, "f37/homura-s-gun::closure");
});

test("clusterOfMember: miss returns null", () => {
  const snapshot = makeSnapshot();
  assert.equal(clusterOfMember(snapshot, { claim_type: "evidence" }), null);
  assert.equal(clusterOfMember(snapshot, null), null);
  assert.equal(clusterOfMember(null, snapshot.members[0]), null);
});

test("familyOf: classification is only a label, defaults to state", () => {
  assert.equal(familyOf({ family: "craft" }), "craft");
  assert.equal(familyOf({}), "state");
  assert.equal(familyOf({ family: "" }), "state");
});

// ---------------------------------------------------------------------------
// v3 lenses: lensOf / lensCounts / membersInLens / familyView / viewCountsInLens
// ---------------------------------------------------------------------------

function makeV3Member(id, status, family = "state", overrides = {}) {
  const lens =
    status === "closed"
      ? "closed"
      : status === "declared" || status === "reopened"
        ? "open"
        : status === "unverified"
          ? "unknown"
          : "archived";
  return {
    id,
    anchor_id: id,
    generation: 1,
    subject: { kind: "task", id },
    claim_type: "closure",
    family,
    doc_kind: "closure",
    status,
    asserted_status: "closed",
    authority: { kind: "human", actor: "test" },
    evidence: [],
    asserted_at: "2026-01-01T00:00:00Z",
    document_ref: `tests/fixtures/docs/${id}.md`,
    corpus: "h14",
    lens,
    carrier: "header",
    position_ok: true,
    ...overrides,
  };
}

function makeV3Snapshot(members) {
  const rings = { closed: 0, open: 0, unknown: 0 };
  let archived = 0;
  members.forEach((member) => {
    if (member.lens === "archived") archived += 1;
    else rings[member.lens] += 1;
  });
  return {
    schema: "hsg-real-snapshot/v3",
    source: "header",
    generated_at: "2026-11-20T00:00:00Z",
    scope: "f37/homura-s-gun+legacy+f701",
    document_root: "multi-root:f701|legacy|h14",
    producer: "test",
    counts: { documents: members.length, claims: members.length },
    lens: {
      global: members.length,
      unclosed: rings.open + rings.unknown,
      archive: rings.closed + archived,
      rings,
      archive_band: archived,
    },
    root: "sha256:" + "d".repeat(64),
    root_leaf_count: members.length,
    members,
    provenance: { source: "header" },
  };
}

test("lensOf: strict status -> lens map", () => {
  assert.equal(lensOf({ status: "closed" }), "closed");
  assert.equal(lensOf({ status: "declared" }), "open");
  assert.equal(lensOf({ status: "reopened" }), "open");
  assert.equal(lensOf({ status: "unverified" }), "unknown");
  assert.equal(lensOf({ status: "archived" }), "archived");
});

test("lensOf: unsupported status is rejected, never guessed", () => {
  assert.throws(() => lensOf({ status: "active" }), /STATUS_UNSUPPORTED/);
  assert.throws(() => lensOf({ status: "fixed" }), /STATUS_UNSUPPORTED/);
  assert.throws(() => lensOf({}), /STATUS_UNSUPPORTED/);
});

test("lensOf: asserted_status is ignored", () => {
  assert.equal(lensOf({ status: "archived", asserted_status: "closed" }), "archived");
  assert.equal(lensOf({ status: "closed", asserted_status: "archived" }), "closed");
  assert.throws(() => lensOf({ asserted_status: "closed" }), /STATUS_UNSUPPORTED/);
});

test("lensCounts: archive = closed + archived; band excludes rings", () => {
  const snapshot = makeV3Snapshot([
    makeV3Member("c", "closed"),
    makeV3Member("d", "declared"),
    makeV3Member("u", "unverified"),
    makeV3Member("a1", "archived"),
    makeV3Member("a2", "archived"),
  ]);
  const counts = lensCounts(snapshot);
  assert.deepEqual(counts.rings, { closed: 1, open: 1, unknown: 1 });
  assert.equal(counts.global, 5);
  assert.equal(counts.unclosed, 2);
  assert.equal(counts.archive, 3);
  assert.equal(counts.archive_band, 2);
});

test("membersInLens: unclosed excludes closed + archived; archive excludes open + unknown", () => {
  const snapshot = makeV3Snapshot([
    makeV3Member("c", "closed"),
    makeV3Member("d", "declared"),
    makeV3Member("u", "unverified"),
    makeV3Member("a", "archived"),
  ]);
  assert.deepEqual(membersInLens(snapshot, "global").map((m) => m.id).sort(), ["a", "c", "d", "u"]);
  assert.deepEqual(membersInLens(snapshot, "unclosed").map((m) => m.id).sort(), ["d", "u"]);
  assert.deepEqual(membersInLens(snapshot, "archive").map((m) => m.id).sort(), ["a", "c"]);
});

test("familyView: state / craft / other (unknown family falls to other)", () => {
  assert.equal(familyView({ family: "state" }), "state");
  assert.equal(familyView({ family: "craft" }), "craft");
  assert.equal(familyView({ family: "other" }), "other");
  assert.equal(familyView({ family: "misc" }), "other");
  assert.equal(familyView({}), "other");
});

test("viewCountsInLens: four views counted inside the current lens", () => {
  const snapshot = makeV3Snapshot([
    makeV3Member("c", "closed", "state"),
    makeV3Member("d", "declared", "craft"),
    makeV3Member("u", "unverified", "other"),
    makeV3Member("a", "archived", "state"),
  ]);
  assert.deepEqual(viewCountsInLens(snapshot, "global"), { global: 4, state: 2, craft: 1, other: 1 });
  assert.deepEqual(viewCountsInLens(snapshot, "unclosed"), { global: 2, state: 0, craft: 1, other: 1 });
  assert.deepEqual(viewCountsInLens(snapshot, "archive"), { global: 2, state: 2, craft: 0, other: 0 });
});

test("assertRealSnapshot v3: no state/state_counts/clusters/views required", () => {
  const snapshot = makeV3Snapshot([makeV3Member("c", "closed")]);
  assert.equal("state" in snapshot, false);
  assert.equal(assertRealSnapshot(snapshot), snapshot);
});

test("assertRealSnapshot v3: lens/status mismatch throws", () => {
  const snapshot = makeV3Snapshot([makeV3Member("c", "closed")]);
  snapshot.members[0].lens = "archived";
  assert.throws(() => assertRealSnapshot(snapshot), /lens/);
});

test("assertRealSnapshot v3: forbidden active/current/fixed fields throw", () => {
  const banned = makeV3Snapshot([makeV3Member("c", "closed")]);
  banned.members[0].active = true;
  assert.throws(() => assertRealSnapshot(banned), /active/);
  const bannedTop = makeV3Snapshot([makeV3Member("c", "closed")]);
  bannedTop.current = "x";
  assert.throws(() => assertRealSnapshot(bannedTop), /current/);
});

test("deriveCounts v3: groups are lens counts, not state.S", () => {
  const snapshot = makeV3Snapshot([
    makeV3Member("c", "closed"),
    makeV3Member("d", "declared"),
    makeV3Member("u", "unverified"),
    makeV3Member("a", "archived"),
  ]);
  const counts = deriveCounts(snapshot);
  assert.deepEqual(counts.groups, { closed: 1, open: 1, undecidable: 1, archived: 1 });
  assert.deepEqual(counts.lenses.rings, { closed: 1, open: 1, unknown: 1 });
});
