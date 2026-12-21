# TUI 构建与测试证据（2026-12-18，叶 T）

## 改动文件
- `modules/模块16_TUI终端面/src/bridge/client.rs`（SessionInfo catalog 字段 + catalog 路径/解析/分页拉取 + 测试）
- `modules/模块16_TUI终端面/src/app.rs`（HydrateRows、apply_catalog、refresh/poll 水合回退、列表排序/归档显示/当前标记、switch_session 双 id 映射与拒绝、set_workspace 清 catalog + 测试）
- `modules/模块16_TUI终端面/src/ui/layout.rs`（ViewState.session_catalog: Option<Vec<SessionInfo>>）
- 未改 `src/bridge/event_adapter.rs`（无需改动）
- 未触碰 Cherry/桥代码、public/**、.eureka/**、.trae/rules/**、根 AGENTS.md/current-note.md；未重启/终止任何 live 实例；未 git commit。

## RED（红先证）
- 日志：`evidence/tui_red.log`（UTF-8）
- 步骤：先新增 12 个 tests（client 5 / app 7）引用尚未实现的 catalog API/字段，运行 `cargo test`（workdir = `modules/模块16_TUI终端面`）。
- 结果：编译失败（26 errors），关键缺失：
  - `HydrateRows` / `apply_catalog` / `ViewState.session_catalog` 不存在
  - `SessionInfo` 缺 `catalog_id` / `agent_session_id` / `content_state` / `sort_order`
  - `catalog_path` / `parse_catalog` / `parse_catalog_page` / `list_catalog` 不存在
- 原始结论行：`error: could not compile eureka-tui (bin "eureka-tui" test) due to 26 previous errors`

## GREEN（全量回归）
- 日志：`evidence/tui_test.log`（UTF-8）
- 命令：`cargo test`（workdir = `modules/模块16_TUI终端面`）
- 结果：`test result: ok. 606 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 4.81s`
  - 1 ignored = 既有 `fc_perf_evidence_5k_50k`。
  - 新增 12 个测试全绿：
    - client: `catalog_path_encodes_workspace_and_carries_limit_offset`、`parse_catalog_reads_dual_ids_state_sort_and_missing_fields`、`parse_catalog_handles_all_shapes_and_rejects_bad_payloads`、`parse_catalog_page_exposes_truncated_and_raw_count`、`list_catalog_follows_pagination_and_preserves_directory_order`
    - app: `catalog_rows_preserve_directory_order_not_id_order`、`archived_catalog_row_is_listed_tagged_and_rejected_on_switch`、`catalog_id_switch_maps_to_kernel_session_id`、`available_catalog_row_without_kernel_is_listed_but_not_openable`、`apply_catalog_filters_cross_workspace_and_empty_catalog_is_authoritative`、`catalog_fetch_failure_falls_back_to_legacy_session_list`、`hydrate_catalog_result_applies_directory_order`
- 说明：第一次 GREEN 跑（并行负载）既有性能敏感测试 `app::completion::tests::portsel_query_budget_large_index_red_first` 偶发失败（median 34.04ms > 30ms），立即重跑全量通过（606 passed / 0 failed / 1 ignored）；本叶未改动该测试或 completion 代码。

## Release 构建
- 日志：`evidence/tui_build.log`（UTF-8；PowerShell 控制台对中文路径的编码噪声不影响结论）
- 命令：`cargo build --release`（workdir = `modules/模块16_TUI终端面`）
- 日志结论：`Compiling eureka-tui v0.1.0` → `Finished \`release\` profile [optimized] target(s) in 1m 04s`
- 产物：
  - 路径：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`
  - bytes：`2,905,600`
  - mtime：`2026-12-18 01:29:26`（epoch_ns `1797528566648897100`）
  - 源码最新 mtime：`src/app.rs` `2026-12-18 01:27:48`（所有 `src/**/*.rs` 最大值）
  - exe mtime 晚于源码最新 mtime：`true`

> 精确值（python stat 输出）：
> - EXE `D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe` size=2905600 mtime=2026-12-18 01:29:26 mtime_ns=1797528566648897100
> - SRC latest `src/app.rs` mtime=2026-12-18 01:27:48 mtime_ns=1797528468272095700
> - SRC `src/bridge/client.rs` 2026-12-18 01:27:23 size=134121
> - SRC `src/ui/layout.rs` 2026-12-18 01:27:25 size=173794
> - SRC `src/bridge/event_adapter.rs` 2026-12-17 02:27:08 size=124846（未改动）
