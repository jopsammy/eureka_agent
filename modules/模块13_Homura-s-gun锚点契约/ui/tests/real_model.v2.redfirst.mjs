/**
 * Red-first counterfactual probe for the v2 relations model (node, no deps).
 *
 * Each item is an assertion of the WRONG expectation. Every one MUST throw
 * `AssertionError`; if any counterfactual passes, the oracle is not
 * discriminating and this script exits 1.
 *
 * Run: node tests/real_model.v2.redfirst.mjs
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  assertRealSnapshot,
  relationSummary,
  relationsOf,
} from "../src/real_model.js";

const constellationSource = readFileSync(
  new URL("../src/constellation.js", import.meta.url),
  "utf8"
);

const v1 = {
  schema: "hsg-real-snapshot/v1",
  relations: undefined,
};

const v2Zero = {
  relations: {
    schema: "anchor-relation/v2",
    state: "none",
    items: [],
    counts: { total: 0, resolved: 0, unresolved: 0, by_type: {} },
  },
};

const v2Bad = {
  schema: "hsg-real-snapshot/v2",
  source: "header",
  generated_at: "2026-11-19T00:00:00Z",
  scope: "f37/homura-s-gun",
  document_root: "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents",
  producer: "probe",
  counts: { documents: 0, claims: 0 },
  state: { I: "intact", V: "unknown", C: "complete", S: "unknown" },
  state_counts: {},
  clusters: [],
  root: "sha256:" + "c".repeat(64),
  members: [],
  views: {
    constellation: {},
    task: {},
    evidence: {},
    time: {},
    responsibility: {},
  },
  provenance: {},
  relations: {
    schema: "anchor-relation/v2",
    state: "captured",
    items: "not-an-array",
    counts: { total: 0 },
  },
};

const cases = [
  [
    "v1 must not be reported as captured",
    () => assert.equal(relationsOf(v1).state, "captured"),
  ],
  [
    "v2 zero relations must not sum to 3",
    () => assert.equal(relationSummary(v2Zero).total, 3),
  ],
  [
    "bad relations block must not pass assertRealSnapshot",
    () => assert.doesNotThrow(() => assertRealSnapshot(v2Bad)),
  ],
  [
    "v2 zero-relations copy must not be missing from the page",
    () => assert.ok(!constellationSource.includes("0 条对象关系（v2 未声明关系）")),
  ],
];

const unexpectedlyPassed = [];
for (const [name, run] of cases) {
  try {
    run();
    unexpectedlyPassed.push(name);
  } catch (error) {
    if (!(error instanceof assert.AssertionError)) {
      console.error(`RED-FIRST ERROR: ${name}: ${error && error.message}`);
      process.exit(2);
    }
  }
}

if (unexpectedlyPassed.length) {
  console.error(`RED-FIRST FAILED: counterfactual(s) unexpectedly passed: ${unexpectedlyPassed.join(" | ")}`);
  process.exit(1);
}

console.log(`RED-FIRST OK: ${cases.length} counterfactual assertions failed as expected`);
