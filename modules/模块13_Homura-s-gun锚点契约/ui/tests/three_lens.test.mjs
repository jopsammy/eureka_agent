/**
 * Three-lens UI/model contract tests (node:test, no dependencies).
 *
 * Run through the F40 adapter (see UI/REPORT.md) or directly:
 *   node --test modules/模块13_Homura-s-gun锚点契约/ui/tests/three_lens.test.mjs
 *
 * Truth: `member.status` → `member.lens` (real_model.lensOf). `asserted_status`
 * is prose and must never influence any lens/count.
 */

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  assertRealSnapshot,
  clusterOfMember,
  deriveCounts,
  LENS_KEYS,
  lensCounts,
  lensOf,
  membersInLens,
  viewCountsInLens,
} from "../src/real_model.js";

const REAL_URL = new URL("../data/real_snapshot.json", import.meta.url);
const FIXTURE_URL = new URL(
  "../fixtures/hsg/three_lens/UI/_fixture_v3.json",
  import.meta.url
);
const CONSTELLATION_SOURCE = readFileSync(new URL("../src/constellation.js", import.meta.url), "utf8");
const HTML_SOURCE = readFileSync(new URL("../constellation.html", import.meta.url), "utf8");

const real = JSON.parse(readFileSync(REAL_URL, "utf8"));
const fixture = JSON.parse(readFileSync(FIXTURE_URL, "utf8"));

// The synthetic fixture is deliberately pinned to the 2026-11-20 batch. The
// *real* snapshot is NOT frozen: its counts must be structurally derived from
// `members` (a live anchor status change moves them without refusing refresh).
const FROZEN = {
  global: 135,
  unclosed: 19,
  archive: 116,
  rings: { closed: 30, open: 18, unknown: 1 },
  archive_band: 86,
};

function assertFrozenCounts(snapshot, label) {
  assert.equal(assertRealSnapshot(snapshot), snapshot);
  assert.equal(snapshot.schema, "hsg-real-snapshot/v3", label + ": schema");
  const counts = lensCounts(snapshot);
  assert.equal(counts.global, FROZEN.global, label + ": global");
  assert.equal(counts.unclosed, FROZEN.unclosed, label + ": unclosed");
  assert.equal(counts.archive, FROZEN.archive, label + ": archive");
  assert.deepEqual(counts.rings, FROZEN.rings, label + ": rings");
  assert.equal(counts.archive_band, FROZEN.archive_band, label + ": archive band");
}

function assertStructuralCounts(snapshot, label) {
  assert.equal(assertRealSnapshot(snapshot), snapshot, label + ": snapshot");
  assert.equal(snapshot.schema, "hsg-real-snapshot/v3", label + ": schema");
  const counts = lensCounts(snapshot);
  assert.equal(counts.global, snapshot.members.length, label + ": global == members");
  assert.equal(
    counts.unclosed,
    counts.rings.open + counts.rings.unknown,
    label + ": unclosed == open + unknown"
  );
  assert.equal(
    counts.archive,
    counts.rings.closed + counts.archive_band,
    label + ": archive == closed + band"
  );
  assert.equal(
    counts.rings.closed + counts.rings.open + counts.rings.unknown + counts.archive_band,
    counts.global,
    label + ": rings + band == global"
  );
  snapshot.members.forEach((member) => {
    assert.equal(member.lens, lensOf(member), label + ": " + member.id + " lens/status drift");
  });
}

// ---------------------------------------------------------------------------
// A1-A5: real counts are structural; the synthetic fixture stays frozen
// ---------------------------------------------------------------------------

test("real v3 snapshot: counts are structural (derived from members, not frozen)", () => {
  assertStructuralCounts(real, "real");
});

test("synthetic fixture mirrors the frozen 2026-11-20 counts", () => {
  assertFrozenCounts(fixture, "fixture");
});

test("lensCounts: every member lens is in the frozen key set", () => {
  real.members.forEach((member) => {
    assert.ok(LENS_KEYS.includes(member.lens), member.id + ": " + member.lens);
    assert.equal(member.lens, lensOf(member), member.id + ": lens/status drift");
  });
});

test("legacy corpus never enters the three rings (band only)", () => {
  const counts = lensCounts(real);
  const legacy = real.members.filter((member) => member.corpus === "legacy");
  assert.ok(legacy.length > 0, "legacy corpus present");
  legacy.forEach((member) => assert.equal(member.lens, "archived"));
  assert.equal(
    legacy.length,
    counts.archive_band,
    "legacy archived count == archive band"
  );
  const archiveMembers = membersInLens(real, "archive");
  assert.equal(archiveMembers.length, counts.archive, "archive lens length");
  const ringMembers = archiveMembers.filter((member) => member.lens !== "archived");
  assert.equal(ringMembers.length, counts.rings.closed, "archive ring members == closed ring");
});

test("unclosed lens has no closed/archived members", () => {
  const counts = lensCounts(real);
  const unclosed = membersInLens(real, "unclosed");
  assert.equal(unclosed.length, counts.unclosed);
  unclosed.forEach((member) => assert.ok(["open", "unknown"].includes(member.lens)));
  assert.equal(unclosed.filter((member) => member.lens === "open").length, counts.rings.open);
  assert.equal(unclosed.filter((member) => member.lens === "unknown").length, counts.rings.unknown);
});

test("v3 model path: clusters/views/state are absent and never required", () => {
  assert.equal("clusters" in real, false);
  assert.equal("views" in real, false);
  assert.equal("state" in real, false);
  const counts = deriveCounts(real);
  assert.equal(counts.clusters, 0);
  assert.equal(counts.views, 0);
  real.members.forEach((member) => {
    assert.equal(clusterOfMember(real, member), null);
  });
});

// ---------------------------------------------------------------------------
// A8: asserted_status is not an input
// ---------------------------------------------------------------------------

test("asserted_status counterfactual: rewriting prose never changes any lens count", () => {
  const before = lensCounts(real);
  const mutated = JSON.parse(JSON.stringify(real));
  mutated.members.forEach((member) => {
    member.asserted_status = "closed";
  });
  assert.deepEqual(lensCounts(mutated), before);
  mutated.members.forEach((member) => {
    member.asserted_status = "archived";
  });
  assert.deepEqual(lensCounts(mutated), before);
});

test("status counterfactual: flipping one archived member to closed moves ring +1 / band -1", () => {
  const before = lensCounts(real);
  const mutated = JSON.parse(JSON.stringify(real));
  const target = mutated.members.find((member) => member.lens === "archived");
  assert.ok(target);
  target.status = "closed";
  target.lens = "closed";
  const after = lensCounts(mutated);
  assert.equal(after.rings.closed, before.rings.closed + 1);
  assert.equal(after.archive_band, before.archive_band - 1);
  assert.equal(after.global, before.global);
});

// ---------------------------------------------------------------------------
// A9 (model side): four views counted inside the current lens
// ---------------------------------------------------------------------------

test("four views: counts are per-lens and sum to the lens total", () => {
  ["global", "unclosed", "archive"].forEach((lens) => {
    const views = viewCountsInLens(real, lens);
    assert.deepEqual(Object.keys(views).sort(), ["craft", "global", "other", "state"]);
    assert.equal(views.global, lensCounts(real)[lens] ?? lensCounts(real).global);
    assert.equal(views.state + views.craft + views.other, views.global, lens + ": view sum");
  });
});

// ---------------------------------------------------------------------------
// A7: no active / current / fixed filter semantics in the UI surface
// ---------------------------------------------------------------------------

test("UI source: no FILTERS / data-filter / status_group / state.S grouping", () => {
  assert.equal(CONSTELLATION_SOURCE.includes("FILTERS"), false, "FILTERS constant");
  assert.equal(CONSTELLATION_SOURCE.includes("data-filter"), false, "data-filter");
  assert.equal(CONSTELLATION_SOURCE.includes("data-filter-count"), false, "data-filter-count");
  assert.equal(CONSTELLATION_SOURCE.includes("status_group"), false, "status_group");
  assert.equal(CONSTELLATION_SOURCE.includes("data-state-group"), false, "data-state-group");
  assert.equal(CONSTELLATION_SOURCE.includes("stateGroup("), false, "stateGroup call");
  assert.equal(CONSTELLATION_SOURCE.includes("asserted_status"), false, "asserted_status read");
});

test("UI source: no active/current label; the only fixed token is CSS position", () => {
  assert.equal(/\bactive\b/i.test(CONSTELLATION_SOURCE), false, "active token");
  assert.equal(/\bcurrent\b/i.test(CONSTELLATION_SOURCE), false, "current token");
  const fixedHits = CONSTELLATION_SOURCE.match(/\bfixed\b/g) || [];
  assert.equal(fixedHits.length, 1, "fixed token count");
  assert.match(CONSTELLATION_SOURCE, /position\s*=\s*"fixed"/);
});

test("UI HTML: three lens buttons, four view tabs, no filter buttons / old copy", () => {
  assert.equal((HTML_SOURCE.match(/<button[^>]*data-lens="/g) || []).length, 3);
  assert.equal((HTML_SOURCE.match(/<button[^>]*data-view="/g) || []).length, 4);
  assert.equal(HTML_SOURCE.includes("data-filter"), false);
  assert.equal(HTML_SOURCE.includes("现状"), false);
  assert.equal(HTML_SOURCE.includes("活跃 44"), false);
  assert.equal(/\bactive\b/i.test(HTML_SOURCE), false);
  assert.equal(/\bcurrent\b/i.test(HTML_SOURCE), false);
  const fixedHits = HTML_SOURCE.match(/\bfixed\b/g) || [];
  assert.ok(fixedHits.length > 0);
  HTML_SOURCE.split("\n").forEach((line) => {
    if (/\bfixed\b/.test(line)) assert.match(line, /position:\s*fixed/, "unexpected fixed: " + line.slice(0, 80));
  });
});

test("UI writes both lens values and archive band markers, never a fourth ring", () => {
  assert.equal(CONSTELLATION_SOURCE.includes('"archive-band"'), true);
  assert.equal(CONSTELLATION_SOURCE.includes("ARCHIVE_BAND_RADIUS"), true);
  assert.match(CONSTELLATION_SOURCE, /data-lane/);
  // The archive band must not be emitted as a data-ring key.
  assert.equal(CONSTELLATION_SOURCE.includes('"data-ring": "archived"'), false);
  assert.equal(CONSTELLATION_SOURCE.includes('"data-ring": "archive"'), false);
});
