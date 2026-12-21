# f27 r5 V10.3 visual fix — group contract (lead-held)

Owner: group lead. Consumers: L1 `camera-canvas`, L2 `labels`, L3 `cube-parity`, L4 `card-flow`.

## 1. Write surfaces (single writer)

| Leaf | Files |
|---|---|
| L0 lead (done first) | `ClusterTreeTrigger.tsx`, `ClusterTreeIso.tsx`, `ClusterTreeHud.tsx` |
| L1 | `ClusterTreeCanvas.tsx` |
| L2 | `LabelLayer.tsx`, `services/subagent/labelSolver.ts` |
| L3 | `CubeNode.tsx` |
| L4 | `ClusterTreeCard.tsx` |

No leaf may edit another leaf's files. `public/**`, `.trae/**`, `AGENTS.md`, `current-note.md`, `modules/**`, `opencode/**`, `vitest.config.ts` are forbidden.

## 2. Chrome contract (L0 → L1/L2)

Exported from `ClusterTreeHud.tsx`:

- `CLUSTER_INSET_TOP = 64`, `CLUSTER_INSET_BOTTOM = 72`.
- Fullscreen store moved to Hud; Canvas re-exports for compatibility:
  `clusterFsSnapshot`, `subscribeClusterFs`, `toggleClusterFs`, `setClusterFs`.
- Camera store (Canvas publishes, Hud subscribes):
  ```ts
  interface ClusterCanvasCamState { k: number; tx: number; ty: number; selectedId: string | null; selectedName: string | null }
  clusterCamSnapshot(): ClusterCanvasCamState
  subscribeClusterCam(fn: () => void): () => void
  publishClusterCam(state: ClusterCanvasCamState): void   // Canvas calls on every camera/selection change
  registerClusterCamCommands(cmds: { zoomBy(f: number): void; fit(): void } | null): void
  zoomClusterCamBy(factor: number): void                   // Hud bottom-bar −/+ 
  fitClusterCam(): void                                    // Hud bottom-bar 适配
  ```
- Hud owns the single `[data-cluster-fs-toggle]` (top bar). Canvas must NOT render another.
- Canvas stage root carries `data-stage-inset-top="64"` / `data-stage-inset-bottom="72"`; World carries
  `data-camera-k` / `data-camera-tx` / `data-camera-ty` (existing `data-camera-k` stays).
- Canvas must publish camera state in a layout effect after each camera/selection change.

## 3. Cube contract (L1 ↔ L3)

- `Cube` accepts optional `g3?: boolean` (L3 adds; true for depth 0/1). L3 renders G3 slot + soil +
  two root hairs inside the cube SVG when `g3`, before the contact shadow.
- `SolverRing` is removed: L1 deletes its call/import, L3 deletes the export.

## 4. Labels contract (L2)

- Keep `[data-label]`, `[data-label-tier]`, `[data-follow-*]`, `[data-label-pinned]`, `[data-label-forced]`,
  `[data-hover-card]`, `[data-hover-field]`.
- Publish `body.dataset.labelOverflow` (total anomalies that did not get a label) so Hud renders `异常 +N`.

## 5. Invariants (do not regress)

- R1 state truth, R2 atomic termination, R3 turn/governance, M13 `TerminalRecord`, zero-parent user message,
  governance classification only via `identityOf`.
- Geometry constants (`ISO_SLOT_FACTOR`, `ISO_DEPTH_FACTOR`, `worldL`, `betaFor`, fit `.88/pad/maxK`),
  G4_TOKENS, 9-state grammar, 20 bg cubes + 3 contour lines, 320ms focus curve.
- Card opens on the same tick as click (`R0RED-C6-02` / R4-2-01 existing assertion). Do not delay it.
