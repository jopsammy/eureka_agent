# TUI 渲染错位与历史/工具顺序修复 — 证据索引（2026-12-18）

- 变更档：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md`
- 组级冻结：`PLAN_FREEZE.md`（K1/K2 契约 + 写面隔离 + task_id 台账）
- Cherry 写面登记：`.trae/specs/s5-finalization/cherry-write-surface.md` §BL

## 叶证据

| 叶 | 目录 | 摘要 |
|---|---|---|
| R（模块16 Rust 渲染） | `evidence_R/` | 基线 606 passed；RED 607 passed/10 failed；GREEN 622 passed/0 failed/1 ignored；覆盖 grapheme-safe 折行/截断、width-aware 逻辑行、scroll clamp、resize |
| X（Cherry xterm provider） | `evidence_X/` | RED 1 failed/1 passed（22 处宽度不一致）；GREEN 37 passed；跨语言 40 语料 mismatches=0；宽度表由 Rust unicode-width 0.2.3 生成 |
| K（readmodel/桥顺序） | `evidence_K/` | part 顺序 RED 4 failed→GREEN 5 passed；桥 tie-break RED 2 failed→GREEN 2 passed；readmodel 全量 129 passed；桥相关 30 passed |
| O（模块16 历史/身份） | `evidence_O/` | RED 625 passed/10 failed/1 ignored（exit 101）；GREEN 635 passed/0 failed/1 ignored；覆盖初始多页、LoadMore 不 prepend、`(message_id,part_id)` 去重、tool 归属、part_index 作用域、长会话集成模拟 |

## 第二轮收口（主线程复核残余）

- 续接叶 R（task_id `ses_d7aac5460ffe254W4V8FozXa3l`）：`cluster_tree.rs` 私有 `truncate_display` grapheme-safe（改 `cjk::truncate_display`）、`layout.rs`/`app.rs` `short_id` grapheme-safe；RED cluster_tree 12 passed/2 failed、short_id 0 passed/2 failed → GREEN **638 passed / 0 failed / 1 ignored**（日志 `evidence_R/30_*`..`34_*`）。
- 续接叶 O（task_id `ses_d7aa1d9e1ffefYGDFyBTpaM0aN`）：`event_adapter.rs` 两处 `child.chars().take(12)` fallback 标签改 `child_fallback_label`（grapheme-safe）+ 3 测试；RED 638 passed/3 failed/1 ignored → GREEN **641 passed / 0 failed / 1 ignored**（日志 `evidence_O/round2_*`）。
- 组级 lead 复跑 `cargo test --offline`：**641 passed / 0 failed / 1 ignored**（4.59s，`build/group_cargo_test_round3.log`）。

## 组级 lead 整合复跑

- `cargo test --offline`（模块16，首轮）：**635 passed / 0 failed / 1 ignored**（4.64s）→ 见 `build/group_cargo_test.log`
- `python -m pytest modules/模块i_EurekaProkaryon/readmodel/test_part_order.py modules/模块0_核适配层/test_20261218_compat_order_tiebreak.py -q`：**7 passed** → 见 `build/group_pytest.log`

## 构建

- TUI release：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`，2,930,176 bytes，mtime `2026-12-18 03:20:56`（第二轮收口后重建；`build/tui_build_round2.log` rc=0）。
- Cherry `out/` 重建：
  - 备份：`build/out_backup_pre_tui_fix/`（124,351,982 bytes / 3064 files）
  - 日志：`build/cherry_build.log`（`EXIT_CODE = 0`，19.9s）
  - 产物：`out/main/index.js` mtime `2026-12-18T03:11:33.8147195+08:00`，size 27,255,708，SHA256 `a25f9e47224a3673ccc360bd980e32754a188a9a829f8d32de62b5569cefdfda`；`out/renderer/assets/tuiTerminal-DgtEBYVZ.js`（含 `convertEol: false` / `allowProposedApi: true` / `createEurekaUnicodeWidthProvider`）。

## 复跑注记

- 一次并行复跑（cargo test 与 pytest 同时执行）时既有 perf 测试 `portsel_query_budget_large_index_red_first` 抖动失败一次（median 30.5124ms > 30ms，634 passed/1 failed）；随后单独复跑全量绿（635 passed / 0 failed / 1 ignored，4.60s），已记录日志。

## 第二轮（独立复核 verify_REND FAIL 后修复，2026-12-18）

- `round2/corpus.tsv`：231 条共享语料（verify_REND 225 + 6 补充；26 realistic）。
- 叶 X（续接 `ses_d7aac2ed3ffecFeBjsLf9kaZPt`）：provider 状态机 14 态对齐 unicode-width 0.2.3；RED 12 failed/40 passed (52) → GREEN **52 passed**；raw nominal 41→5、cursor 51→16、per-grapheme 52→18；realistic raw nominal 0 / cursor 1（仅 VS15 raw）；emitted nominal/cursor **5**（U+17D8×4 + `😀‍☀`×1）、realistic **0/0**、`cjk` vs ratatui **0**。证据 `round2/`。
- 叶 R（续接 `ses_d7aac5460ffe254W4V8FozXa3l`）：`cjk::grapheme_width` 加 ratatui FF9E/FF9F +1；`normalize_visible` 剥离 FE00..FE0E、剥离肤色前 FE0F、半角假名合成全角、孤立标记安全化；TestBackend 宽 3 `ｶﾞX` 不丢 X。RED 650 passed/12 failed/1 ignored → GREEN **664 passed/0 failed/1 ignored**；corpus raw `cjk_vs_ratatui=0`、emitted mismatch 0、realistic 0。证据 `evidence_R/round2/` + `round2/rust_emitted.json`。
- 叶 O（续接 `ses_d7aa1d9e1ffefYGDFyBTpaM0aN`）：delta 帧 append 语义（text+reasoning）、settle 边界、hydrate 防重、`navigate_session` 清工具计数。RED 641 passed/7 failed/1 ignored → GREEN **648 passed**（R 合入后全量 664）。证据 `evidence_O/round2/`。
- 组级 lead 复跑：`cargo test --offline` **664 passed / 0 failed / 1 ignored**（`build/group_cargo_test_round4.log`）；vitest **52 passed**（`build/group_vitest_round2.log`）。
- 构建：TUI `eureka-tui.exe` 2,937,856 bytes，mtime `2026-12-18 03:59:01`（`build/tui_build_round3.log`）；Cherry `out/` 重建 rc=0（`build/cherry_build_round2.log`），`out/main/index.js` mtime `2026-12-18T03:59:14.5026449+08:00` size 27,255,656 SHA256 `f0807e88…`；新资产 `tuiTerminal-CogJeKV5.js` size 29,802 mtime `03:59:22.1227140` SHA256 `57ee44a6…`；既有备份 `build/out_backup_pre_tui_fix/` 保留。
- 残余：emitted 5 条（U+17D8×4、`😀‍☀`×1，均论证）；raw VS15 shrink 11 条（emitted 由规范化消除）；跨 grapheme 连字 15 事件非可见错位；详见变更档 §7.5。

## 第三轮（verify_ORDER_round2 FAIL 后修复，2026-12-18）

- 叶 O（续接 `ses_d7aa1d9e1ffefYGDFyBTpaM0aN`）：`event_adapter.rs::apply_stream_frame` 删除三类内容猜测启发式（hydrated 前后缀丢弃、前缀剥离、无 key `cur==d` no-op）；保留 delta append、legacy cumulative settle、stale ignore、无 delta settle+never-shrink；稳定 frame_key 去重由 `recent_frame_ids` 承担。
- RED `K2_STREAM_DELTA_RED=1`：**658 passed / 8 failed / 1 ignored**（exit 101）→ GREEN 全量 **666 passed / 0 failed / 1 ignored**；组级复跑 **666 passed**（`build/group_cargo_test_round5.log`）。证据 `round3/`。
- 构建：TUI `eureka-tui.exe` **2,937,344 bytes**，mtime `2026-12-18 04:11:40`（`build/tui_build_round4.log`）；Cherry `out/` 未改动无需重建（`tuiTerminal-CogJeKV5.js` SHA256 `57ee44a6…` 未变）。
- 残余：无稳定 key 路径重放可能重复追加（不再内容猜测）；`part.text/part.reasoning` 单事件三派生帧共享 id 既有交互；工具 `text.contains` 启发式；详见变更档 §8.5。

## 未做 / 残余（详见变更档 §5.5 / §7.5 / §8.5）

- 未重启共享核/桥/Cherry/TUI；未做真实屏幕手工活测；未做独立复核（由主线程安排）。
- X、R、K、O 的残余条目见变更档 §5.5。
