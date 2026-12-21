/**
 * v2 relations tests for ui/src/real_model.js (node --test, no dependencies).
 *
 * Covers: v1 unchanged, v2 relations block, v2 zero relations, bad block
 * rejection, memberRelations / relationSummary. Constructed snapshots only;
 * independent of the producer (leaf B) landing.
 */

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  assertRealSnapshot,
  memberRelations,
  relationSummary,
  relationsOf,
} from "../src/real_model.js";

const V1 = "hsg-real-snapshot/v1";
const V2 = "hsg-real-snapshot/v2";

function makeMember(id, overrides = {}) {
  return {
    id,
    anchor_id: id,
    generation: 0,
    subject: { kind: "task", id },
    claim_type: "closure",
    family: "state",
    doc_kind: "closure",
    state: { I: "intact", V: "unknown", C: "complete", S: "open(1)" },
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
    schema: V1,
    source: "header",
    generated_at: "2026-11-19T00:00:00Z",
    scope: "f37/homura-s-gun",
    document_root: "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents",
    producer: "modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py",
    counts: { documents: 3, claims: 3, families: { state: 3 }, authority: { human: 3 } },
    state: { I: "intact", V: "unknown", C: "complete", S: "open(1)" },
    state_counts: {
      I: { intact: 3 },
      V: { unknown: 3 },
      C: { complete: 3 },
      S: { open: 3 },
    },
    clusters: [
      {
        key: "f37/homura-s-gun::closure",
        scope: "f37/homura-s-gun",
        claim_type: "closure",
        members: 3,
        state: { I: "intact", V: "unknown", C: "complete", S: "open(1)" },
        critical: false,
        critical_reasons: [],
      },
    ],
    root: "sha256:" + "b".repeat(64),
    members: [makeMember("a1"), makeMember("a2"), makeMember("a3")],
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

function relationsBlock(overrides = {}) {
  return {
    schema: "anchor-relation/v2",
    state: "captured",
    items: [
      {
        anchor_id: "a1",
        claim_id: "a1",
        relations: [
          { type: "supports", target: "a2" },
          { type: "depends_on", target: "zzz", target_generation: 1, unresolved: true },
        ],
      },
      { anchor_id: "a2", claim_id: "a2", relations: [{ type: "refines", target: "a1" }] },
      { anchor_id: "a3", claim_id: "a3", relations: [] },
    ],
    counts: { total: 3, resolved: 2, unresolved: 1, by_type: { supports: 1, depends_on: 1, refines: 1 } },
    ...overrides,
  };
}

// ---------------------------------------------------------------------------
// v1 unchanged
// ---------------------------------------------------------------------------

test("v1 snapshot: relationsOf is explicit none with zero counts", () => {
  const snapshot = makeSnapshot();
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  const rel = relationsOf(snapshot);
  assert.equal(rel.state, "none");
  assert.deepEqual(rel.items, []);
  assert.deepEqual(rel.counts, { total: 0, resolved: 0, unresolved: 0, byType: {} });
  assert.deepEqual(relationSummary(snapshot), {
    total: 0,
    resolved: 0,
    unresolved: 0,
    byType: {},
  });
  assert.deepEqual(memberRelations(snapshot.members[0], snapshot), []);
});

test("v3 real snapshot file: carries the 3 captured H14 relations", () => {
  const path = new URL("../data/real_snapshot.json", import.meta.url);
  const snapshot = JSON.parse(readFileSync(path, "utf8"));
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  assert.equal(snapshot.schema, "hsg-real-snapshot/v3");
  assert.equal(relationsOf(snapshot).state, "captured");
  assert.equal(relationSummary(snapshot).total, 3);
  assert.equal(relationSummary(snapshot).resolved, 3);
  assert.equal(relationSummary(snapshot).unresolved, 0);
});

// ---------------------------------------------------------------------------
// v2 relations block
// ---------------------------------------------------------------------------

test("v2 snapshot with relations passes assertRealSnapshot", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: relationsBlock() });
  assert.equal(assertRealSnapshot(snapshot), snapshot);
});

test("relationsOf reads items and normalizes by_type -> byType", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: relationsBlock() });
  const rel = relationsOf(snapshot);
  assert.equal(rel.state, "captured");
  assert.equal(rel.items.length, 3);
  assert.equal(rel.counts.total, 3);
  assert.equal(rel.counts.resolved, 2);
  assert.equal(rel.counts.unresolved, 1);
  assert.deepEqual(rel.counts.byType, { supports: 1, depends_on: 1, refines: 1 });
});

test("relationSummary counts from the relations block (not demo)", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: relationsBlock() });
  const summary = relationSummary(snapshot);
  assert.equal(summary.total, 3);
  assert.equal(summary.resolved, 2);
  assert.equal(summary.unresolved, 1);
  assert.deepEqual(summary.byType, { supports: 1, depends_on: 1, refines: 1 });
  assert.notEqual(summary.total, 10);
});

test("memberRelations matches by claim id and by anchor id", () => {
  const snapshot = makeSnapshot({
    schema: V2,
    members: [
      makeMember("a1"),
      makeMember("m2", { anchor_id: "anchor:raw-b" }),
      makeMember("a3"),
    ],
    relations: relationsBlock({
      items: [
        {
          anchor_id: "a1",
          claim_id: "a1",
          relations: [
            { type: "supports", target: "a2" },
            { type: "depends_on", target: "zzz", unresolved: true },
          ],
        },
        {
          anchor_id: "anchor:raw-b",
          claim_id: "m2",
          relations: [{ type: "refines", target: "a1" }],
        },
      ],
    }),
  });
  assert.deepEqual(
    memberRelations(snapshot.members[0], snapshot).map((r) => r.type),
    ["supports", "depends_on"]
  );
  assert.deepEqual(
    memberRelations(snapshot.members[1], snapshot).map((r) => r.type),
    ["refines"]
  );
  assert.deepEqual(memberRelations(snapshot.members[2], snapshot), []);
  assert.deepEqual(memberRelations(null, snapshot), []);
});

test("memberRelations returns copies (no mutation of the snapshot block)", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: relationsBlock() });
  const first = memberRelations(snapshot.members[0], snapshot);
  first[0].type = "mutated";
  assert.equal(snapshot.relations.items[0].relations[0].type, "supports");
});

// ---------------------------------------------------------------------------
// v2 zero relations
// ---------------------------------------------------------------------------

test("v2 zero relations: explicit none and zero summary", () => {
  const snapshot = makeSnapshot({
    schema: V2,
    relations: {
      schema: "anchor-relation/v2",
      state: "none",
      items: [],
      counts: { total: 0, resolved: 0, unresolved: 0, by_type: {} },
    },
  });
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  assert.equal(relationsOf(snapshot).state, "none");
  assert.deepEqual(relationSummary(snapshot), {
    total: 0,
    resolved: 0,
    unresolved: 0,
    byType: {},
  });
});

test("v2 missing relations block is tolerated as none (no fabrication)", () => {
  const snapshot = makeSnapshot({ schema: V2 });
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  assert.equal(relationsOf(snapshot).state, "none");
  assert.equal(relationsOf(snapshot).counts.total, 0);
});

test("relationSummary derives from items when counts are absent (read-only path)", () => {
  const rel = relationsOf({
    relations: {
      schema: "anchor-relation/v2",
      state: "captured",
      items: [
        { anchor_id: "a1", claim_id: "a1", relations: [{ type: "supports", target: "a2" }] },
        { anchor_id: "a2", claim_id: "a2", relations: [{ type: "depends_on", target: "zzz", unresolved: true }] },
      ],
    },
  });
  assert.equal(rel.counts.total, 0);
  const summary = relationSummary({
    relations: {
      schema: "anchor-relation/v2",
      state: "captured",
      items: [
        { anchor_id: "a1", claim_id: "a1", relations: [{ type: "supports", target: "a2" }] },
        { anchor_id: "a2", claim_id: "a2", relations: [{ type: "depends_on", target: "zzz", unresolved: true }] },
      ],
    },
  });
  assert.equal(summary.total, 2);
  assert.equal(summary.resolved, 1);
  assert.equal(summary.unresolved, 1);
  assert.deepEqual(summary.byType, { supports: 1, depends_on: 1 });
});

// ---------------------------------------------------------------------------
// bad relations blocks are rejected
// ---------------------------------------------------------------------------

test("assertRealSnapshot rejects relations.schema mismatch", () => {
  const snapshot = makeSnapshot({
    schema: V2,
    relations: relationsBlock({ schema: "anchor-relation/v1" }),
  });
  assert.throws(() => assertRealSnapshot(snapshot), /relations\.schema/);
});

test("assertRealSnapshot rejects relations.state outside captured/none", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: relationsBlock({ state: "unknown" }) });
  assert.throws(() => assertRealSnapshot(snapshot), /relations\.state/);
});

test("assertRealSnapshot rejects non-array relations.items", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: relationsBlock({ items: {} }) });
  assert.throws(() => assertRealSnapshot(snapshot), /relations\.items/);
});

test("assertRealSnapshot rejects non-object relations.counts", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: relationsBlock({ counts: [] }) });
  assert.throws(() => assertRealSnapshot(snapshot), /relations\.counts/);
});

test("assertRealSnapshot rejects non-integer relations.counts.total", () => {
  const snapshot = makeSnapshot({
    schema: V2,
    relations: relationsBlock({ counts: { total: "3", resolved: 2, unresolved: 1 } }),
  });
  assert.throws(() => assertRealSnapshot(snapshot), /relations\.counts\.total/);
});

test("assertRealSnapshot rejects a non-object relations block", () => {
  const snapshot = makeSnapshot({ schema: V2, relations: [] });
  assert.throws(() => assertRealSnapshot(snapshot), /relations/);
});
