# f27 R5 / R1 — Domain migration to module12 (owner: domain only)

- Date: 2026-10-25
- Scope: pure cluster-tree domain migration + port-ization; **no view/Card/HUD behaviour change**.
- Module: `modules/模块12_集群树可视化/`
- Cherry: `cherry-studio-v1.9/src/renderer/src/services/subagent/`
- Discipline: no dev start, no visible window, no `public/` change, no current-note update.

## 1. Migration set

Moved (domain source now lives only in module12; cherry originals are re-export shims):

| File | module12 target | Notes |
|---|---|---|
| clusterTree.ts | `src/domain/clusterTree.ts` | imports rewired to local ports |
| clusterIso.ts | `src/domain/clusterIso.ts` | pure barrel |
| clusterIsoGeometry.ts | `src/domain/clusterIsoGeometry.ts` | pure |
| clusterIsoLayout.ts | `src/domain/clusterIsoLayout.ts` | pure |
| labelSolver.ts | `src/domain/labelSolver.ts` | pure |
| turnArchive.ts | `src/domain/turnArchive.ts` | pure |
| governanceGroup.ts | `src/domain/governanceGroup.ts` | imports rewired to local ports |
| rootInput.ts | `src/domain/rootInput.ts` | pure |

Port/helper files created in module12 (pure, local):

| File | Source of behaviour | Decision |
|---|---|---|
| `src/domain/state.ts` | subset of cherry `subagentState.ts` | local 9-state type + `deriveProjections` + `coerceLegacyState` + block-status map (exact vocabulary) |
| `src/domain/identity.ts` | read path of cherry `subagentSpec.ts` | local `safeResolve` / `isGovernanceRole` / `normalizeAgentKey` + frozen role/legal tables |
| `src/domain/forest.ts` | byte-identical copy of cherry `subagentTree.ts` | `SubagentForest` / `TreeNode` / invariants moved as pure code |
| `src/domain/arbitration.ts` | `ArbitrationOverlay` shape | local structural type only |
| `src/domain/index.ts` | — | domain public barrel |

Retained in cherry (not moved): `subagentState.ts`, `subagentSpec.ts`, `arbitrationState.ts` (global state machine / spec / arbitration store).
`subagentTree.ts` **implementation stays in cherry**; only its `SubagentTreeError` class is now imported from module12 (see §3) so `instanceof` survives the boundary.

## 2. Cherry shims / import surface

All eight cherry paths are now `export * from ...` shims:

`../../../../../../modules/模块12_集群树可视化/src/domain/<file>`

(relative specifier used because the existing `@eureka/cluster-tree` alias maps only the exact package root, not deep subpaths).

`src/index.ts` of module12 now exports `./domain`, so `@eureka/cluster-tree` exposes the full migrated domain face. `CLUSTER_TREE_MODULE_VERSION` / `CLUSTER_TREE_MODULE_STATUS` kept unchanged (`0.1.0` / `skeleton`) to avoid breaking the R0 alias smoke test.

## 3. Port decisions / signature impact

- No public export renamed. No required signature changed. No cherry consumer file edited.
- `clusterTree.ts` only changed import specifiers:
  - `./arbitrationState` -> `./arbitration`
  - `./subagentSpec` -> `./identity`
  - `./subagentState` -> `./state`
  - `./subagentTree` -> `./forest`
- `governanceGroup.ts` only changed import specifiers (same mapping).
- Error identity: `buildClusterTree` throws `SubagentTreeError`. To keep `instanceof` true for cherry tests/consumers, cherry `subagentTree.ts` imports and re-exports `SubagentTreeError` from `module12/src/domain/forest` (class body removed there). `SubagentForest` logic itself remains in cherry.
- `safeResolve` returns a local `SafeSpec` with the same fields used by cluster tree (`role`, `meta.displayName`, axes); structurally compatible with cherry `SafeSpec`.
- `SubagentState` / `ArbitrationOverlay` are structural local types with identical literal/shape definitions; cherry values remain assignable across the boundary.

## 4. Tests (all via Python subprocess -> node.exe, creationflags=0x08000000, <=240s)

| # | Run | Project | Result | Log |
|---|---|---|---|---|
| 1 | cherry targeted: clusterIso, clusterTree, R3TurnOrigin, R3GovernanceGroup, R3TruncationOrphan | renderer | exit 1; 106 tests, **105 pass / 1 fail** (clusterIso, pre-existing) | `test_reports/f27/r5/r1_domain/logs/r1_renderer_domain2.log` |
| 2 | cherry clusterIso only (cross-check environment) | renderer-browser | exit 1; 3 tests, 2 pass / 1 fail (same assertion) | `test_reports/f27/r5/r1_domain/logs/r1_browser_clusterIso.log` |
| 3 | R4ArchiveGovernance | renderer-browser | **exit 0; 16/16 pass** | `test_reports/f27/r5/r1_domain/logs/r1_browser_R4ArchiveGovernance.log` |
| 4 | subagentTree regression (error-class patch) | renderer | **exit 0; 5/5 pass** | `test_reports/f27/r5/r1_domain/logs/r1_renderer_subagentTree.log` |
| 5 | `typecheck:web` (cherry tsconfig) | tsgo | **exit 0** | `test_reports/f27/r5/r1_domain/logs/r1_typecheck_web.log` |
| 6 | module12 self tests (copy set + parity) | vitest via cherry toolchain | exit 1; 69 tests, **68 pass / 1 fail** (same clusterIso) | `test_reports/f27/r5/r1_domain/logs/r1_module12_self_final.log` |
| 7 | module12 source typecheck (evidence tsconfig, cherry tsgo) | tsgo | **exit 0** | `test_reports/f27/r5/r1_domain/logs/r1_typecheck_module12.log` |
| 8 | forbidden-import scan (`@renderer` / `@main` / cherry-studio) over module12 `src` | python | **NONE** | `tools/scan_forbidden.py` |

Per-file counts (run 1): clusterIso 3 (1 fail), clusterTree 35, R3TurnOrigin 25, R3GovernanceGroup 23, R3TruncationOrphan 20.
Module12 self (run 6): clusterTree 35, R3GovernanceGroup 23, parity 8, clusterIso 3 (1 fail).

### 4.1 clusterIso 红已修（2026-10-25 主线程）

原断言 `label w1a left: expected -240.72 to be >= -197.236` 是真实缺陷：`clusterIsoLayout.bounds` 只含立方体，标签可被 fit 相机裁切。修复 = bounds union 标签盒（`labelX/labelY/labelWidth/ISO_LABEL_HEIGHT`），不是放宽测试。复跑 `r1_module12_self_final2.log` **rc=0 / 69 tests**，cherry 定向 `r1_renderer_domain3.log` **rc=0（106 tests）**，typecheck web **0**。原文保留如下供回溯。

Assertion: `label w1a left: expected -240.72 to be >= -197.236`.

Evidence it pre-dates R1:

1. `clusterIsoLayout.ts` (copied unchanged) defines `bounds` over **cube boxes only**; its header documents the R5 fix ("bounds only contains cube bbox, not label boxes") in 2026-10-24 evening.
2. `clusterIso.test.ts` mtime = 2026-10-24 15:11, while the last green merged log for this file is 2026-10-24 13:05 — i.e. the assertion was added after the last green run.
3. A hand-built **literal `ClusterTreeVM`** (no `buildClusterTree`, no cherry code) reproduces the exact same numbers `-240.72` vs `-197.236` (`test_reports/f27/r5/r1_domain/logs/r1_evidence_manualvm.log`, temp test removed after run).

Conclusion: the failure is a stale test-vs-frozen-bounds contract mismatch. R1 did not change geometry, label placement, or bounds. Fixing it requires a product decision (relax test expectation vs include labels in fit bounds); both are outside R1's behaviour-neutral scope.

## 5. Unresolved / undecidable

1. **Standalone module12 gates**: module12 has no own `node_modules`; `npm --prefix modules/模块12_集群树可视化 run typecheck|test` is **current-undecidable**. We ran equivalent source typecheck and tests with cherry's installed tsgo/vitest through evidence-side configs (runs 6/7). True standalone build gate remains for R3 (`dist` switch).
2. **clusterIso stale red** (see §4.1): needs human/GN-004 decision; not fixed here.
3. **Duplicate pure tables** (`state.ts` / `identity.ts` are local copies of cherry subsets). Drift is possible if cherry state machine/spec tables change; current parity is covered indirectly by cherry tests through shims + module12 parity test, but there is no automated cross-module equality assertion yet.
4. Cherry `subagentTree.ts` now imports module12 `forest` only for the error class; if R3 switches module12 to `dist`, this relative source import must be updated to the dist alias.

## 6. Risks

- **Type duality**: cherry `SubagentState` and module12 `SubagentState` are structurally identical but nominally separate. No runtime issue today; future cherry enum change must be mirrored (or replaced by a host port).
- **Shim path coupling**: relative `../../../../../../modules/...` is valid but brittle under directory moves; R3 dist alias removes it.
- **ClusterIso red may mask future geometry regressions** in aggregate counts until the test contract is re-decided.

## 7. Next steps

1. Human/GN-004 decision on clusterIso test vs bounds contract.
2. R2: host port (`ClusterTreeHostPort`) + view migration; keep domain untouched.
3. R3: switch cherry alias to module12 `dist`; make module12 standalone typecheck/build/test gate real.
4. Optional: add a mechanical parity assertion (cherry table vs module12 table) before R2 closes.
