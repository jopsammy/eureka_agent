/**
 * Same-family fold (derived layer) + dossier button pins (node:test, no deps).
 *
 * Run through Python subprocess (`node --test tests/family_fold.test.mjs`).
 * The fold key is the H-04 formula `scope::claim_type`; it never changes
 * v3 lens/ring/archive counts or the root.
 */

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  clusterGroupsOf,
  clusterKeyOfMember,
  lensCounts,
  scopeOfMember,
} from "../src/real_model.js";

const real = JSON.parse(
  readFileSync(new URL("../data/real_snapshot.json", import.meta.url), "utf8")
);
const constellationSource = readFileSync(
  new URL("../src/constellation.js", import.meta.url),
  "utf8"
);
const htmlSource = readFileSync(new URL("../constellation.html", import.meta.url), "utf8");

/* ----------------------------------------------------- derived fold model */

test("scopeOfMember: explicit scope wins over document_ref / corpus", () => {
  assert.equal(
    scopeOfMember({
      scope: "media-modules",
      corpus: "legacy",
      document_ref: ".eureka/.anchors/specs/Other/tasks.md",
    }),
    "media-modules"
  );
  assert.equal(scopeOfMember({ document_ref: ".eureka/.anchors/specs/F701_eureka-prokaryon/checklist.md" }), "F701_eureka-prokaryon");
  assert.equal(scopeOfMember({ document_ref: "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents/a.md", corpus: "h14" }), "h14");
  assert.equal(scopeOfMember({ corpus: "legacy" }), "legacy");
  assert.equal(scopeOfMember({}), "");
  assert.equal(scopeOfMember(null), "");
});

test("clusterKeyOfMember: H-04 scope::claim_type with safe fallbacks", () => {
  const key = clusterKeyOfMember({
    scope: "media-modules",
    claim_type: "evidence",
  });
  assert.equal(key, "media-modules::evidence");
  assert.equal(
    clusterKeyOfMember({ document_ref: ".eureka/.anchors/specs/F701_eureka-prokaryon/spec.md", claim_type: "closure" }),
    "F701_eureka-prokaryon::closure"
  );
  assert.equal(clusterKeyOfMember({ corpus: "h14", claim_type: "evidence" }), "h14::evidence");
  assert.equal(clusterKeyOfMember({}), "unknown::unknown");
  assert.equal(clusterKeyOfMember(null), "");
});

test("clusterGroupsOf: real v3 snapshot (no member.scope) degrades to document_ref / corpus without throwing", () => {
  assert.equal(real.members.some((member) => "scope" in member), false);
  const groups = clusterGroupsOf(real.members);
  const summary = Object.fromEntries(groups.map((group) => [group.key, group.count]));
  assert.deepEqual(summary, {
    "F701_eureka-prokaryon::closure": 1,
    "F701_eureka-prokaryon::evidence": 4,
    "h14::closure": 30,
    "h14::evidence": 14,
    "legacy::closure": 86,
  });
  assert.equal(
    groups.reduce((total, group) => total + group.count, 0),
    real.members.length
  );
});

test("clusterGroupsOf: explicit scope groups by scope::claim_type deterministically", () => {
  const members = [
    { id: "a", scope: "media-modules", claim_type: "evidence" },
    { id: "b", scope: "media-modules", claim_type: "evidence" },
    { id: "c", scope: "media-modules", claim_type: "closure" },
    { id: "d", scope: "other", claim_type: "evidence" },
  ];
  const groups = clusterGroupsOf(members);
  assert.deepEqual(
    groups.map((group) => [group.key, group.count]),
    [
      ["media-modules::closure", 1],
      ["media-modules::evidence", 2],
      ["other::evidence", 1],
    ]
  );
  // input is treated read-only
  assert.deepEqual(members.map((member) => member.id), ["a", "b", "c", "d"]);
});

test("derived fold layer does not change v3 lens counts", () => {
  const before = lensCounts(real);
  clusterGroupsOf(real.members);
  assert.deepEqual(lensCounts(real), before);
});

/* ------------------------------------------------------ UI source pins */

test("constellation.js: fold layer is derived and never touches relation counters", () => {
  assert.ok(constellationSource.includes("data-cluster-toggle"));
  assert.ok(constellationSource.includes('"data-cluster-link": "true"'));
  assert.ok(constellationSource.includes("data-cluster-link-count"));
  assert.ok(constellationSource.includes("同族折叠"));
  assert.ok(constellationSource.includes("展开同族"));
  assert.ok(constellationSource.includes("aria-expanded"));
  assert.ok(constellationSource.includes("clusterState.set(group.key, group.count < 2)"));
  assert.ok(constellationSource.includes("clusterLayer"));
  assert.ok(constellationSource.includes("clusterLinkLayer"));
  // cluster links are not semantic relations
  assert.equal(constellationSource.includes("data-relation-real"), true);
  assert.equal(constellationSource.includes('"data-cluster-link": "true"'), true);
});

test("constellation.js: dossier button availability is embedded-based, not hostAvailable-gated", () => {
  assert.ok(constellationSource.includes("function hostAllowsOpenDocument()"));
  assert.ok(constellationSource.includes("if (!isEmbedded) return false;"));
  assert.ok(constellationSource.includes("hostCapabilities.openDocument === false"));
  const paintBlock = /function paintDocButton\([\s\S]*?\n}\n/.exec(constellationSource);
  assert.ok(paintBlock, "paintDocButton block present");
  assert.equal(paintBlock[0].includes("hostAvailable"), false);
  const openBlock = /function requestOpenDocument\([\s\S]*?\n}\n/.exec(constellationSource);
  assert.ok(openBlock, "requestOpenDocument block present");
  assert.equal(openBlock[0].includes("hostAvailable"), false);
  assert.ok(openBlock[0].includes("hostAllowsOpenDocument()"));
  assert.ok(openBlock[0].includes("copyText(path, null)"));
  assert.ok(constellationSource.includes("function ensureHostListener()"));
});

test("constellation.html: cluster layers and hidden-member visibility styles exist", () => {
  assert.ok(htmlSource.includes('id="clusterLayer"'));
  assert.ok(htmlSource.includes('id="clusterLinkLayer"'));
  assert.ok(htmlSource.includes(".claim.is-cluster-hidden{visibility:hidden;opacity:0;pointer-events:none}"));
  assert.ok(htmlSource.includes(".cluster-marker"));
  assert.ok(htmlSource.includes(".roster-cluster-toggle"));
  // hidden members keep their box (display stays) so existing display probes stay valid
  assert.equal(/\.claim\.is-cluster-hidden\{[^}]*display\s*:\s*none/.test(htmlSource), false);
});
