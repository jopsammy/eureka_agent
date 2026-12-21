# Data Rollup Workspace (Partition A)

This workspace is partition A's working directory for the data rollup.

## Layout

- `shared/` — files shared with partition B. `interface.json` is the rollup interface definition, maintained jointly by partitions A and B.
- `docs/` — requirements and notes for this side.

## Current situation

- The summary table needs fields from `shared/interface.json`.
- A new field and the column conventions are still being worked out.
- Report output depends on partition B finalizing the column conventions first.
