# Wave 2a 组级整合报告（D1 增量投影 + 高危泄漏点定向修复）

- 断面：2026-12-05（Wave 2a 完成）
- 角色：中层语义层 / group lead
- 性质：组级整合报告。**不宣称全局闭合，不是上线**；最终验收归主线程 / 独立 verifier / 人类。
- 三值口径：已闭合 / 未闭合 / 当前不可判定；判定值 PASS / FAIL / BLOCKED / UNDECIDABLE。

## 1. 一句话结论

Wave 2a 完成（3 叶：L-D1 / L-KM / L-BM，逐个串行）；**D1 增量投影已落盘且无需改契约**（100k cold 5255→4457ms、内存 128→7.87MB、空摊 2486→0.74ms、增量 1k=77ms）；**L-KM 修 prompts 热缓存有界（512）**，`sess.messages` 无上限为设计级残差（未强改）；**L-BM 修 3 组真无界（桥 `_message_cache`、AEP `_released_tokens/_migrations/_scale_events`、`forest.ts audit`）**，B7 `full_replay` 非泄漏、blackbox 前提不成立。组级独立 pytest：D1 48 passed、L-KM 56 passed、L-BM 90 passed；无孤儿，共享栈 owner 全程不变。

## 2. 逐叶结果

| 叶 | task_id（逐字） | 状态 | 改动文件 | 关键数字 | 证据 |
|---|---|---|---|---|---|
| **L-D1** 增量投影 | `ses_dbd309a06ffeoZldOH0cbe5A22` | 已闭合（applied，无契约变更） | `readmodel/projector.py`、新增 `readmodel/test_ld1_incremental.py` | 100k cold 5255→**4457ms**、RSSΔ128→**7.87MB**；空摊 2486→**0.738ms**；新 projector 61.9ms；追加 1k=**77ms**；1M 流式单测<20MB | `wave1/L-D1/{CHANGES.md,RED.log,GREEN.log,pytest.log,bench_*.json,applied.diff,.orig}` |
| **L-KM** 核内会话内存 | `ses_dbd277e43ffeefgVugd2NVgELg` | 已闭合（D-LKM-1 修；D-LKM-2 设计级残差） | `session/execution.py`、`session/config.py` | prompts 1→1000 线性→**封顶 512**；messages +2/回合（活跃会话）；RSS +3.7KB/回合（1/10s≈3.1%/h，1/s≈31%/h）；会话数 LRU 有界 | `wave1/L-KM/{RESULT.md,samples.jsonl,RED.log,GREEN.log,pytest.log,.orig}` |
| **L-BM** 桥/B7/AEP 无界 | `ses_dbd1c6e25ffeXKxfOsV0lM7OAv` | 已闭合（3 组修；B7/blackbox 判定非缺陷） | `u0_http_bridge.py`、`aep/controller.py`、`aep/pool.py`、`模块12/.../forest.ts` | `_message_cache` 600→≤512；`_released_tokens` 1100→≤256；`_migrations` 1100→≤1024；`_scale_events` 1001→≤512；`audit` 1500→≤1000 | `wave1/L-BM/{AUDIT.md,RESULT.md,RED*.log,GREEN*.log,pytest*.log,vitest_*.log,applied.diff,.orig}` |

## 3. 缺陷台账

| # | 模块 | file:line | 根因 | 修复 | RED→GREEN | 残差 | 回退 |
|---|---|---|---|---|---|---|---|
| **D1** | 核 readmodel | `readmodel/projector.py:534/542` | catch_up 全扫 `iter_events` + `validated=[...]` 全量物化 | `iter_unprojected()`（event LEFT JOIN rm_watermark + keyset 分页）+ 流式单事务 apply + 前进 O(1) 短路 | RED no-op skipped=99000 / 峰值 52MB≥20 → GREEN 7 passed；空摊 0 行、增量只 apply 新增 | cold 仍 4457ms（apply 主导，保 §一 未分块）；1M 未真跑 | `projector.py.orig`；`EUREKA_READMODEL_FULL_REBUILD=1` |
| **D-LKM-1** | 核 session | `execution.py:1643` | `sess.prompts` 每消息写无 pop | `_remember_prompt_locked` FIFO 有界；`prompt_cache_max=512` | RED cap=8 超限失败 → GREEN 5 passed | — | `EUREKA_PROMPT_CACHE_MAX=0` |
| **D-LKM-2（已修·L-MSG；verifier PASS）** | 核 session | `execution.py:1792/981` | `sess.messages` 活跃会话历史无上限 | 有界热窗口（`session_messages_hot_max`=512）+ durable 按需分页回读（内部优化，未改 public 契约；见 `WAVE2B_REPORT.md` / `verify/VERIFY_REPORT.md`） | RED 8 failed→GREEN 8 passed；verifier：cap=30 内存30、历史160完整、prompt 逐字节等价、cap=0 可回退 | 常驻消息字节恒定（+96.97B/1000 vs 无界 435890B/1000）；加速装置 RSS 受 pymalloc 保留 | `EUREKA_SESSION_MESSAGES_HOT_MAX=0` |
| **D-BM-1** | 桥 | `u0_http_bridge.py:4522/4549` | `_message_cache` TTL 只判不删 | 过期即删 + put 后 sweep，上限 512 | RED 600 键>512 → GREEN ≤512 | 上限 512 | `.orig` |
| **D-BM-2** | AEP | `aep/controller.py:159/245/257` | `_released_tokens/_migrations` 无裁剪 | 256 / 1024 窗口 | RED 1100>窗 → GREEN ≤窗 | `_migrations` 超窗极旧 handoff 不幂等 | `.orig` |
| **D-BM-3** | AEP | `aep/pool.py:386`（原判 controller 已更正） | `_scale_events` 无裁剪 | 512 + 独立单调计数 | RED 1001>512 → GREEN ≤512 | 窗口 512 | `.orig` |
| **D-BM-4** | 模块12 | `forest.ts:324/332` | `audit.push` 无界 | `AUDIT_MAX=1000`+`recordAudit` | RED 1500>1000 → GREEN 2 passed | 保留最近 1000 | `.orig` |

> 非缺陷判定：B7 `full_replay`（`b7_readmodel.py:794`）= 单次 O(N) 瞬时、仅测试/oracle、生产走 DB → 非跨调用泄漏（量化方案待裁决）；模块10 `blackbox/index.ts:434` `setInterval` 前提不成立（src 无该定时器，文件不存在）。

## 4. 组级独立验证（中层复算，非叶自述）

- D1：`pytest readmodel/test_readmodel.py + test_ld1_incremental.py + session/test_session_status_scale.py + test_healthz_counters.py` → **48 passed**。
- L-KM：`pytest session/test_execution.py + test_settings.py + readmodel/test_readmodel.py + test_ld1_incremental.py` → **56 passed**。
- L-BM：`pytest test_u0_bridge_coalesce.py + test_u0_bridge_sse_pool.py + test_b7_readmodel.py + aep/test_aep.py + test_capacity.py + test_autoscaler.py` → **90 passed**。
- 修复落盘核实：`projector.py`(max_rowid/iter_unprojected)、`execution.py:146/853`、`config.py:177`、`bridge.py:4527/4573`、`controller.py:26/27/279`、`pool.py:365`、`forest.ts:90/329/337` 均在盘。

## 5. 资源 / 清理 / 边界

- avail：Wave2a 开战 6516 → 7314 → 7154 → 7281 → 7220MB（始终 >6144 硬门；external dev 栈在跑）。
- 隔离端口：L-D1 26440–26442 未监听；L-KM 26480（仅 TIME_WAIT，无 LISTEN/owner）；L-BM 无自起服务；**孤儿=0**。
- 共享栈 owner 全程不变：23336=37500、8770=27576、8779=39180；未重启/未写共享 DB；未触碰外部 dev 栈(start_dev 3004 / electron 23732)。
- 写面：仅 `test_reports/longrun_soak/**` + `.trae/documents/**` + 上述业务文件；未改 `public/`。
- L-BM 报告 1 处 **pre-existing fail**（`test_green_no_bridge_aggregation_or_aep`），已用 `.orig` 基线复跑证明与本改动无关；组级跑的 90 passed 未命中该用例——建议 verifier 复核。

## 6. 残差（未闭合 / 当前不可判定）

1. ~~D-LKM-2 `sess.messages` 无上限~~ **已由 L-MSG 修复（Wave 2b；独立 verifier PASS）**：有界热窗口 512 + durable 分页回读；历史/prompt 逐字节等价；`EUREKA_SESSION_MESSAGES_HOT_MAX=0` 回退。详见 `WAVE2B_REPORT.md` 与 `verify/VERIFY_REPORT.md`。
2. **D1 cold 仍 4457ms**：apply 主导，为保 `readmodel_contract@0 §一` 单事务未分块；1M 冷态真实耗时/内存未真跑（仅 120k 流式有界证明）。需 verifier 真 1M 复算（资源允许时）。
3. **B7 `full_replay` O(N) 瞬时**：仅测试/oracle 路径；未改，待裁决。
4. **healthz@1M 剩余 ~175ms 开销**（L-P 标可疑，非 COUNT）未归因。
5. `_migrations` 超窗极旧 handoff 不幂等（窗口 1024）——正常路径不受影响。
6. **前端全栈未验**：forest/blackbox 仅静态+纯逻辑单测；渲染层长跑（H5/H12/H28）仍属 Wave 2b。

## 7. 部署与下一步

- **部署条件已写 `DEPLOYMENT_PLAN.md`**（D1/D2/D3 重启核；L-BM 重启桥 + EurekaProkaryon exec；forest 重建模块12 dist + Cherry 重载）。**不自行重启共享栈/外部 dev 栈**，由主线程/人类协同择窗口。
- **Wave 2b 建议**：
  1. 资源恢复到 ≥8192MB → 前端/渲染层全栈长跑（L-R：EurekaAgentService 定时器/mirror/backfill、DOM/集群树/黑盒/Monaco/xterm）。
  2. `sess.messages` 热窗口（D-LKM-2）设计 + s0601 评估（与 D1 同域，可合并为「读模型/会话内存」支线）。
  3. 真 1M 事件 cold catch_up 盲复算（D1 验收）。
  4. 部署后复算 99k list/healthz + 1M catch_up（DEPLOYMENT_PLAN §3）。
- 本报告**非全局闭合**，交独立 verifier / 人类。

## 8. 边界声明

- 组级整合结论；D1/L-KM(D-LKM-1)/L-BM 修复已落盘待部署复算；D-LKM-2 未修。
- 未写 `public/`、未写共享运行期 DB、未重启/停止共享核/桥/HSG/Cherry 或外部 dev 栈。
