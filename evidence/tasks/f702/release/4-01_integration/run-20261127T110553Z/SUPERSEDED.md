# SUPERSEDED — 本 run 被 `run-20261127T111230Z` 取代

- **原因**：本轮 `run_vitest.py` 汇总行解析正则对 `Tests  21 passed (21)` 用了负向前瞻 `(?!\s*\()`，导致绿案 `D-render-green`（rc=0、2 files/21 tests 实际全绿）被误解析为 `tests_passed=0` → 判 `UNDECIDABLE`。
- **处置**：修正解析（改为 `Test Files`/`Tests` 前缀 + `A failed | B passed` / `B passed` 两式），另起 `run-20261127T111230Z` 全量重跑。
- **权威**：结果以 `../run-20261127T111230Z/SUBSET_SUMMARY.md` + `SUBSET_RESULT.json` 为准。
- **本 run 其余 9 案**结论与权威轮一致（差异仅在 D-render-green 的误判）；保留本目录仅作可追溯，不作证据。
