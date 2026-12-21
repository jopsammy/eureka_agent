/**
 * v3 real-relations regression tests (node --test, no dependencies).
 *
 * The shipped v3 snapshot must expose the three H14 `s3a-power-control`
 * `depends_on` relations that were lost after the three-lens cut-over. Real
 * relations come only from `data/real_snapshot.json`; the ten demo edges in
 * `data/relations_demo.json` stay separate and are never counted as real.
 */

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  assertRealSnapshot,
  lensCounts,
  memberRelations,
  relationEdges,
  relationSummary,
  relationsOf,
} from "../src/real_model.js";

const SNAPSHOT_URL = new URL("../data/real_snapshot.json", import.meta.url);
const DEMO_URL = new URL("../data/relations_demo.json", import.meta.url);
const snapshot = JSON.parse(readFileSync(SNAPSHOT_URL, "utf8"));
const demo = JSON.parse(readFileSync(DEMO_URL, "utf8"));

const S3A = "h14.task.s3a-power-control";
const EXPECTED = [
  [S3A, "h14.task.s1-activation", "depends_on"],
  [S3A, "h14.task.s2-b-delegation", "depends_on"],
  [S3A, "h14.task.s2-continuity", "depends_on"],
];

function edgeKey(edge) {
  return [edge.source, edge.target, edge.type].join("\u0000");
}

test("v3 snapshot validates and its counts are structural (not frozen)", () => {
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  const counts = lensCounts(snapshot);
  assert.equal(counts.global, snapshot.members.length);
  assert.equal(counts.unclosed, counts.rings.open + counts.rings.unknown);
  assert.equal(counts.archive, counts.rings.closed + counts.archive_band);
  assert.equal(
    counts.rings.closed + counts.rings.open + counts.rings.unknown + counts.archive_band,
    counts.global
  );
  assert.match(snapshot.root, /^sha256:[0-9a-f]{64}$/);
  assert.equal(snapshot.root_leaf_count, snapshot.members.length);
});

test("relations block is captured, v2-compatible and carries only the 3 real edges", () => {
  const block = relationsOf(snapshot);
  assert.equal(block.state, "captured");
  assert.equal(block.counts.total, 3);
  assert.equal(block.counts.resolved, 3);
  assert.equal(block.counts.unresolved, 0);
  assert.deepEqual(block.counts.byType, { depends_on: 3 });
  assert.equal(snapshot.relations.schema, "anchor-relation/v2");
});

test("relationEdges exposes source/target/type/generations/unresolved for all 3", () => {
  const edges = relationEdges(snapshot);
  assert.equal(edges.length, 3);
  const keys = edges.map(edgeKey).sort();
  assert.deepEqual(keys, EXPECTED.map(([s, t, k]) => [s, t, k].join("\u0000")).sort());
  edges.forEach((edge) => {
    assert.equal(edge.source_generation, 1);
    assert.equal(edge.target_generation, 1);
    assert.equal(edge.unresolved, false);
  });
  assert.ok(edges.every((edge) => typeof edge.source === "string" && edge.source));
  assert.ok(edges.every((edge) => typeof edge.target === "string" && edge.target));
  assert.ok(edges.every((edge) => edge.type === "depends_on"));
});

test("relationSummary and memberRelations both report the 3 real relations", () => {
  const summary = relationSummary(snapshot);
  assert.equal(summary.total, 3);
  assert.equal(summary.resolved, 3);
  assert.equal(summary.unresolved, 0);
  const member = snapshot.members.find((item) => item.id === S3A);
  assert.ok(member, "s3a-power-control member missing");
  const declared = memberRelations(member, snapshot);
  assert.equal(declared.length, 3);
  assert.deepEqual(
    declared.map((relation) => relation.type),
    ["depends_on", "depends_on", "depends_on"]
  );
  assert.deepEqual(
    declared.map((relation) => relation.target).sort(),
    ["h14.task.s1-activation", "h14.task.s2-b-delegation", "h14.task.s2-continuity"]
  );
});

test("demo relations stay 10, demo:true, and never counted as real", () => {
  assert.equal(demo.schema, "hsg-demo-relations/v1");
  assert.equal(demo.demo, true);
  assert.equal(demo.relations.length, 10);
  demo.relations.forEach((relation) => assert.equal(relation.demo, true));
  const realKeys = new Set(relationEdges(snapshot).map(edgeKey));
  demo.relations.forEach((relation) => {
    const key = [relation.source, relation.target, relation.type].join("\u0000");
    assert.equal(realKeys.has(key), false, "demo relation leaked into real edges: " + key);
  });
  assert.equal(relationEdges(snapshot).length, 3);
});

test("relations block has no active/current/fixed field name", () => {
  const forbidden = new Set(["active", "current", "fixed"]);
  const walk = (value) => {
    if (Array.isArray(value)) {
      value.forEach(walk);
      return;
    }
    if (value && typeof value === "object") {
      Object.keys(value).forEach((key) => {
        assert.equal(forbidden.has(key), false, "forbidden field name: " + key);
        walk(value[key]);
      });
    }
  };
  walk(snapshot.relations);
});
