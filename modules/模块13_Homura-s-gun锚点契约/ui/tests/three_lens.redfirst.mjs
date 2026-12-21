/**
 * Red-first pairs for the three-lens contract (node, no dependencies).
 *
 * Every RED item asserts the WRONG expectation and MUST throw `AssertionError`;
 * every GREEN item asserts the correct expectation and MUST pass. If any RED
 * passes, the oracle is not discriminating (exit 1).
 *
 * Run: node tests/three_lens.redfirst.mjs
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import { lensCounts, lensOf } from "../src/real_model.js";

const REAL_URL = new URL("../data/real_snapshot.json", import.meta.url);
const source = readFileSync(new URL("../src/constellation.js", import.meta.url), "utf8");
const snapshot = JSON.parse(readFileSync(REAL_URL, "utf8"));
const counts = lensCounts(snapshot);

const pairs = [
  [
    "R1 archived member must NOT be counted into the closed ring",
    () => assert.equal(counts.rings.closed, counts.archive),
    () => assert.notEqual(counts.rings.closed, counts.archive),
  ],
  [
    "R2 the removed `current` filter must NOT survive in the UI source",
    () => assert.equal(source.includes("FILTERS"), true),
    () => assert.equal(source.includes("FILTERS"), false),
  ],
  [
    "R3 the three-lens counts must NOT collapse archive into global",
    () => assert.equal(counts.archive, counts.global),
    () => assert.notEqual(counts.archive, counts.global),
  ],
  [
    "R4 asserted_status must NOT drive the lens",
    () => assert.equal(lensOf({ status: "archived", asserted_status: "closed" }), "closed"),
    () => assert.equal(lensOf({ status: "archived", asserted_status: "closed" }), "archived"),
  ],
  [
    "R5 an unsupported status must NOT be silently guessed",
    () => assert.doesNotThrow(() => lensOf({ status: "active" })),
    () => assert.throws(() => lensOf({ status: "active" }), /STATUS_UNSUPPORTED/),
  ],
  [
    "R6 the archive band must NOT be exposed as a fourth ring",
    () => assert.equal(counts.rings.archived, 86),
    () => assert.equal(counts.rings.archived, undefined),
  ],
];

const failures = [];
pairs.forEach(([name, red, green]) => {
  try {
    red();
    failures.push(name + " (RED unexpectedly passed)");
  } catch (error) {
    if (!(error instanceof assert.AssertionError)) {
      failures.push(name + " (RED threw non-AssertionError: " + (error && error.message) + ")");
      return;
    }
  }
  try {
    green();
  } catch (error) {
    failures.push(name + " (GREEN failed: " + (error && error.message) + ")");
  }
});

if (failures.length) {
  console.error("RED-FIRST FAILED");
  failures.forEach((line) => console.error(" - " + line));
  process.exit(1);
}

console.log("RED-FIRST OK: " + pairs.length + " RED AssertionError + " + pairs.length + " GREEN pass");
