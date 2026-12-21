# W2 · stream_sync 波次收口（2026-11-26）

> 角色：W2 stream_sync 波次中层（新开）。职责 = 补全该域 MDLT 剧本 → 跑 → 原地修 → 复跑，直到该域 P0 正常（Phase2 依赖允许 BLOCKED 但写明）。
> 写面：`modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 变更档；未改 `opencode/**` / `public/**` / `.eureka/**` / cherry / 其他 modules / `current-note.md`；未 git；`Cargo.toml` / `main.rs` 冻结；未新增 crate。
> 正式证据根：`test_reports/f42/mdlt/runs/w2_stream_sync_adapter_20261126_222216/stream_sync`（最终；含 SS-044 行为断言）
> 正式入口：`test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`（manifest `f42_tui_stream_sync` v1.0.0）。

## 一、四值（修复前 / 修复后）

| 阶段 | 案数 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---|---|---|---|
| 修复前（W0 stream_sync 基线） | 3 | 2 | 0 | 1 | 0 |
| **修复后（W2 正式 adapter）** | **28** | **26** | **0** | **2** | **0** |

- BLOCKED×2 = `ss.phase2_permission_blocked` / `ss.phase2_question_blocked`（Phase2：prokaryon 后端 permission/question 生产者 501，无 UI 面可驱动 → 按预期 BLOCKED，**未伪绿**）。
- 28 案 = 3 条 live 回归（`ss.connected` / `ss.stream_feedback` / `ss.phase2_permission_blocked`，`recipes/stream_sync.yaml`）+ 25 条 W2 新案（`recipes/stream_sync_w2.yaml`：确定性回放 + P1 + question Phase2）。

## 二、覆盖（该域）

- **P0：17/22 → 实为 15 PASS + 2 BLOCKED（SS-053/055，Phase2）**（`COVERAGE.md` §二 stream-sync 逐项）。
  - 新覆盖：SS-011/015/016/028/032/033/034/042/043/044/045/048/049（并沿用 SS-001/003/053/055）。
  - 口径诚实：COVERAGE 为 semantic_ids 成员式计数；SS-003（指数退避）/SS-016（compacting）/SS-049（Retry Error 弹窗）的区别性子行为未实现，已在 §六 披露；SS-044 原为成员式挂名，经独立复核指出后**已补为行为级断言**（首次 Esc 后 `observe armed` 命中「再按 Esc 中断」）。
- **P0 剩余 5 项（均为"未实现特性"，非 Phase2，显式 backlog，未伪造 PASS）**：SS-006（两阶段引导）、SS-013（进入会话拉全量历史）、SS-021/022/023（历史水合去重 / 空不覆盖 / 实时增量优先）。
- **P1：35 项中 33 项为 `缺失`（未实现）**，显式列为 backlog（V2 投影、历史裁剪、agent/model 选择、权限模式等）；**2 项可实现的已建案**：SS-036（同消息多 part 有序）→ `ss.part_multi_order`，SS-010（session.updated 就地刷新）→ `ss.session_updated`。
- 每项语义均落 ≥1 案；P0 关键簇（SS-028/032/033/034/042/043/044/045/001/003/011/015/016）均 ≥2 案（见 `COVERAGE.md` 逐项 → case 列表）。

## 三、方法与基建（W2 新增）

- `harness/replay_server.py`：进程内确定性 SSE 回放桥（`/healthz`、`GET /api/session`、`POST /api/session`、`POST /api/session/:id/prompt` 开闸、`GET /api/event` 逐帧回放 + keepalive）。绑定 `127.0.0.1:0`（临时口），**不碰共享核/桥**；客户端断开重置已静默（`_QuietThreadingHTTPServer`）。
- `harness/runner.py`：**增量接线**——case 带 `replay:` 时启动回放源并把 bridge 指向它，case 结束精确 `stop()`；无 `replay` 的 case 行为完全不变（W0/W1 零回归）。
- `recipes/scenarios/*.json`（含 `_gen_scenarios.py` 生成器，可复算）：cumulative/incremental 增量、settle 幂等、重复帧、乱序短帧、tool/error、reasoning、会话隔离/切换、error、interrupt、status/retry、session.deleted、200 行长流、连接态、多 part、session.updated。
- 断言用 harness 的 `sampled_change`（运动帧）、`ordered`（tool/text 交错顺序）、`contains_count`（不重复）、`line_regex`（streaming/idle/连接态）——**不只看文本存在**。

## 四、逐缺陷根因 + 修法 + 红先证

### D1 `ss.duplicate_seq_dedup`（SS-033/032）

- 现象：同一 `delta` 帧（同帧 id）重复送达时被追加两次（增量 delta 非幂等）。
- 根因（修前）：`apply_event` 无帧身份概念，`append_delta` 逐帧执行；cumulative 帧因 `settle` 覆盖而自然幂等，问题只在**纯增量 delta**。
- 修法：`event_adapter.rs:59-73` 帧级幂等（`frame_key` 取顶层 `id`/`seq`/`event_id`，最近 512 个有界）+ `event_adapter.rs:340` `frame_key()`。
- 红先证：`cargo test duplicate_frame_id_is_deduplicated` — `F42_DEDUP_RED=1` → 反事实断言 `DUPXDUPX` 失败（证明判据非恒真）；GREEN 通过。
- 证据：`.../w2_stream_sync_adapter_20261126_222216/stream_sync/ss.duplicate_seq_dedup/screen`（PASS 3/3，`DUPXDUPY`，DUPX/DUPY 各 1）。

### D2 `ss.out_of_order_stale`（SS-033/034）

- 现象：乱序 / 迟到的**较短 cumulative** 帧把已渲染更长的 part 缩短（结构被破坏）。
- 根因（修前）：cumulative 分支无条件 `settle_part`，较短快照覆盖较长文本。
- 修法：`event_adapter.rs:266-289` 单调守卫（`Transcript::part_text`，`transcript.rs:269` 只读查询），仅当新文本不短于现有文本才 settle。
- 红先证：`cargo test stale_cumulative_does_not_shrink_part` — `F42_STALE_RED=1` → `left: ABCDEF right: AB` 失败；GREEN 通过。
- 证据：`.../ss.out_of_order_stale/screen`（PASS 3/3，最终 `ABCDEF` 唯一）。

### D3 `ss.interrupt_stream_stop`（SS-043/044/045）

- 现象：中断后旧流后续帧仍追加到助手消息。
- 根因（修前）：`request_interrupt` 只置 `busy=false` + 标记 interrupted；`apply_event` 继续折叠同会话后续内容帧。
- 修法：`app.rs:458-470` 中断置 `view.stream_suppressed`；`app.rs:627-631` 新 prompt 复位；`event_adapter.rs:113-133` 抑制期间丢弃内容帧，用户新回合（`message.user`）复位。
- 红先证：`cargo test post_interrupt_suppresses_old_stream` — `F42_SUPPRESS_RED=1` → "RED: post-interrupt stream must append" 失败；GREEN 通过。
- 证据：`.../ss.interrupt_esc/screen`（PASS 6/6：首次 Esc `armed` 屏命中「再按 Esc 中断」（SS-044）；`STREAMX` 在、`interrupted` 在、`STREAMY/STREAMZ` 不在）；`.../ss.interrupt_ctrlc/screen`（PASS 3/3）。

### D4（非产品缺陷）live `ss.connected` 抖动

- 现象：正式复跑一次 `ss.connected` FAIL（`● 连接` 未命中）。
- 归因：宿主高负载下 SSE 握手 >1200ms，原用例**固定 1200ms**等待 → 误判；当时桥 `/healthz`=200，屏仍"加载中…"。
- 处置：用例改为有界 `wait until ● 连接 (8000ms)`，**非语义变更**；复跑 PASS。

## 五、`cargo test` 与回归

- 修前：**186 passed / 0 failed**（W2 开始基线）。
- 修后：**189 passed / 0 failed**（+3 新单测：D1/D2/D3），`cargo build --release` 成功。
- 红先证三跑（D1/D2/D3）分别按预期失败（反事实），GREEN 全通过。
- W1 prompt 域未回归（本轮未触 prompt 代码路径）。

## 六、剩余项（诚实边界）

1. **Phase2 数据面**：permission/question 生产者 501 → `ss.phase2_permission_blocked` / `ss.phase2_question_blocked` = BLOCKED（2 案），不得判 PASS。
2. **stream-sync P0 未实现 5 项**：SS-006/013/021/022/023（两阶段引导 + 历史水合）。属功能未实现（非 Phase2），本轮未实现、未闭合，显式 backlog。
3. **stream-sync P1 未实现 33 项**：多为 V2 数据投影、历史裁剪、agent/model 选择、权限模式等；显式 backlog（`COVERAGE.md`）。
4. **平台限制**：`SS-003` 指数退避未实现（当前固定 200ms 重连）；`SS-016` compacting 展示态未实现；`SS-049` Retry Error 弹窗未实现（仅 streaming 反馈）。
5. **回放 vs 真实**：回放确保可复算与确定性；真实桥 live 只保留 `ss.connected` / `ss.stream_feedback` 两条回归。真实 provider 固定 `deepseek-flash`，未换模型。

## 七、下游 task_id（逐字）

| 节点 | 角色 | task_id | 产物 |
|---|---|---|---|
| W2 stream_sync（本节点） | 波次中层 | —（本层执行） | harness/replay + recipes + 3 修复 + 本报告 |
| 独立复核叶 | general（只读复算） | `ses_de7c8577fffe1J3M9alwigm2nv` | 6 案复跑全 PASS；3 组红先证 RED 失败/GREEN 通过；`cargo test` 189/0；adapter JSON↔证据 28/28 一致；指出 SS-044 覆盖虚高 → 已修并复核 6/6 通过 |

## 八、复算命令

```powershell
# 正式（整轮，经 adapter；需 avail>=6144MB）
python test_reports\f42\mdlt\w2_stream_sync_adapter.py

# 单案（调试，非正式证据）
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
python test_reports\f42\mdlt\harness\runner.py --cases test_reports\f42\mdlt\recipes\stream_sync_w2.yaml `
  --case-id ss.interrupt_esc --out test_reports\f42\mdlt\runs\dbg_interrupt --deadline-s 60

# 红先证（各跑一次 RED，应失败）
$env:F42_DEDUP_RED='1';    cargo test duplicate_frame_id_is_deduplicated
$env:F42_STALE_RED='1';    cargo test stale_cumulative_does_not_shrink_part
$env:F42_SUPPRESS_RED='1'; cargo test post_interrupt_suppresses_old_stream
```
