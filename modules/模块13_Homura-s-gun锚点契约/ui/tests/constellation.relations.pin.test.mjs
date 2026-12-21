/**
 * Static pins for the constellation relations projection (node --test).
 *
 * These pin the user-visible copy and wiring that the DOM page owns; pure
 * behaviour of the model itself is covered by real_model*.test.mjs.
 */

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const SOURCE = readFileSync(new URL("../src/constellation.js", import.meta.url), "utf8");

test("constellation keeps the v1 zero-relations copy", () => {
  assert.ok(SOURCE.includes("0 条对象关系（本批尚未记录）"));
});

test("constellation has the v2 zero-relations copy", () => {
  assert.ok(SOURCE.includes("0 条对象关系（v2 未声明关系）"));
});

test("constellation keeps the derived-edge exclusion set intact", () => {
  const block = /const OBJECT_RELATION_EXCLUDED = new Set\(\[([\s\S]*?)\]\);/.exec(SOURCE);
  assert.ok(block, "OBJECT_RELATION_EXCLUDED block not found");
  for (const kind of ["part_of", "at_time", "owned_by", "evidences", "shares_source"]) {
    assert.ok(block[1].includes(`"${kind}"`), `missing excluded kind ${kind}`);
  }
});

test("dossier uses memberRelations for v2 declared relations", () => {
  assert.ok(SOURCE.includes("memberRelations(claim.raw, D)"));
  assert.ok(SOURCE.includes("declaredRelationSummary(D)"));
});

test("statistics pass the snapshot to relationSummary and add the v2 line", () => {
  assert.ok(SOURCE.includes("relationSummary(relationStats, D)"));
  assert.ok(SOURCE.includes("v2DeclaredLine(D)"));
});
