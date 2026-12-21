/**
 * Red-first counterfactuals for the v3 real-relations regression (node, no deps).
 *
 * Every case asserts the WRONG expectation and MUST throw `AssertionError`.
 * If any counterfactual passes, the oracle cannot distinguish the regression,
 * and this script exits 1.
 *
 * Run: node tests/relations.v3.redfirst.mjs
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import { relationEdges, relationSummary, relationsOf } from "../src/real_model.js";

const snapshot = JSON.parse(
  readFileSync(new URL("../data/real_snapshot.json", import.meta.url), "utf8")
);
const demo = JSON.parse(
  readFileSync(new URL("../data/relations_demo.json", import.meta.url), "utf8")
);
const constellationSource = readFileSync(
  new URL("../src/constellation.js", import.meta.url),
  "utf8"
);

const withoutRelations = JSON.parse(JSON.stringify(snapshot));
withoutRelations.relations = { ...withoutRelations.relations, items: [] };

const cases = [
  [
    "dropping the captured relations must not still report 3 real edges",
    () => assert.equal(relationEdges(withoutRelations).length, 3),
  ],
  [
    "demo relations must not be added into the real edge count",
    () => assert.equal(relationEdges(snapshot).length, 3 + demo.relations.length),
  ],
  [
    "the v3 relations block must not be reported as none",
    () => assert.equal(relationsOf(snapshot).state, "none"),
  ],
  [
    "relationSummary must not collapse the 3 real relations to zero",
    () => assert.equal(relationSummary(snapshot).total, 0),
  ],
  [
    "the v3 empty-relation early return must not survive in the page",
    () => assert.equal(constellationSource.includes("return emptyRelationStats();"), true),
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
  console.error(
    `RED-FIRST FAILED: counterfactual(s) unexpectedly passed: ${unexpectedlyPassed.join(" | ")}`
  );
  process.exit(1);
}

console.log(`RED-FIRST OK: ${cases.length} counterfactual assertions failed as expected`);
