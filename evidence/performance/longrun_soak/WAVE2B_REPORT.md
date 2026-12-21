# Wave 2b 组级整合报告（D-LKM-2 修复 + 独立 verifier + 前端长跑）

- 断面：2026-12-05（Wave 2b 完成）
- 角色：中层语义层 / group lead
- 性质：组级整合报告。**不宣称全局闭合，不是上线**；最终验收归主线程 / 人类。
- 三值口径：已闭合 / 未闭合 / 当前不可判定；判定值 PASS / FAIL / BLOCKED / UNDECIDABLE。

## 1. 一句话结论

Wave 2b 完成（3 叶：L-MSG / 独立 verifier / L-R，逐个串行）。**D-LKM-2 单会话消息线性无上限已修**（有界热窗口 512 + durable 分页回读，内部优化、未改 public 契约），**独立 verifier 全 6 项 PASS + 真 1M 复算成功（88.3s / 峰值 RSS 28.75MB / applied 1,001,000，旧码 950MB abort）**；**前端 L-R：H12/H28/H5 PASS，H15 UNDECIDABLE**（候选 D-LR-1：Eureka assistant 直播多回合不回显，根因指向**上游 B7 relay lag≈104s**，跨层，未改码）。无孤儿，共享栈/外部 dev 栈全程未触碰。

## 2. 逐叶结果

| 叶 | task_id（逐字） | 状态 | 关键数字 | 证据 |
|---|---|---|---|---|
| **L-MSG** D-LKM-2 | `ses_dbd0faeb9ffee5Kd5IgNW0Q7l2` | 已闭合（applied，无契约变更） | 常驻消息字节有界 **+96.97B/1000** vs 无界 +435890.9B/1000；10000 条仍 get_history/模型回放=10000；history/model digest 逐字节等价；回读 p95 热 0.09–0.12ms / 冷旧页 31–37ms；RED 8 failed→GREEN 8 passed，定向回归 165 passed | `wave1/L-MSG/{CONSUMER_MAP.md,RESULT.md,RED.log,GREEN.log,pytest.log,applied.diff,.orig}` |
| **verifier** 盲复算 | `ses_dbcf10965ffeVq0tnPHdS71h0i` | 已闭合（只读） | D2/D3/D1/L-KM/L-MSG/L-BM **全 PASS**；独立 pytest **172 passed**；**真 1M：88.3s / 28.75MB / 1,001,000 / WAL 0** | `verify/{VERIFY_REPORT.md,bench_verify.json,million_verify.json,pytest_verify.log,cleanup.json}` |
| **L-R** 前端长跑 | `ses_dbce40ac0ffek2vQDpmiaFqyVB` | 部分（measured） | H12/H28/H5 PASS、H15 UNDECIDABLE；72 回合；reload 3/3 recovered；renderer RSS −85MB（GC）、DOM 882→882 idle、listener 0；B7 lagMs≈104.5s / inconsistent=19 | `wave2/L-R/{RESULT.md,cleanup.json,run_full*/samples.jsonl,...}` |

## 3. D-LKM-2 修复台账（L-MSG）

| 项 | 内容 |
|---|---|
| 根因 | `session/execution.py:1792/981` `sess.messages` 活跃会话历史随回合线性（+2/回合、+3.7KB/回合），仅整会话 LRU 淘汰释放 |
| 消费者映射 | 模型回放 `_model_messages`（需全量）/ `messages()` 读面（热窗+durable 旧页）/ adopt+rebuild（需全量）/ 当前回合 M2/M3/M5/M6/M7（仅当前回合）；`router.py` 读面走 readmodel/durable 绕开 `sess.messages`；`prompt_assembly.py` 不读历史 |
| 修复 | `_enforce_message_window_locked`（热窗 512）+ `_messages_page_from_durable`（O(limit) 分页）+ `_full_history_nodes`（durable+热窗合并）+ `_model_messages` 淘汰重建；`config.py:session_messages_hot_max=512`（env `EUREKA_SESSION_MESSAGES_HOT_MAX`，0=旧行为）；新增 `test_lmsg_message_hot_window.py` |
| 契约 | 内部优化、外部行为不变；`/message` 公开契约无 part_id/next_cursor，**无 s0601** |
| 验证（verifier 独立） | cap=30/80 回合 → 内存 30、evicted 323；分页 160 条 user/assistant 完整、与旁路 durable 投影逐节点相等；模型回放 bounded vs unbounded 逐字节等价；cap=0 → 80/evicted=-1 回退成立 |
| 回退 | `EUREKA_SESSION_MESSAGES_HOT_MAX=0`；`.orig` 备份 |
| 残差 | 加速零延迟装置下进程 RSS 斜率受 pymalloc 保留偏高（常驻消息字节恒定，runner=none 旁证趋平）——非 D-LKM-2 常驻增长 |

## 4. 独立 verifier 结论（PASS/FAIL）

| 项 | 判定 | 独立数字 |
|---|---|---|
| D2 healthz 缓存计数 | PASS | append/terminal/dedupe 各步 cache==独立 COUNT；healthz 20 次 `count_events` 调用=0 |
| D3 账本签名门 | PASS | 账本不变 40 次 list：catch_up=0、handler p95 0.74ms、HTTP list warm p95 2.54ms；+1 事件→1 次 |
| D1 增量投影 | PASS | 100k cold 4286.9ms/RSSΔ7.86MB；空摊 0.60ms；增量 1k=71.6ms；**真 1M 88.3s/28.75MB/1,001,000** |
| L-KM D-LKM-1 | PASS | 默认 cap 512；cap=0 旧行为；env 边界正确 |
| L-MSG D-LKM-2 | PASS | 见 §3（历史完整/prompt 等价/回退） |
| L-BM | PASS | 桥 600→512、过期即删；controller 1100→256/1024；pool→512；forest 2500→1000 |

- **DISCREPANCY 已更正**：`WAVE2A_REPORT.md` 原把 D-LKM-2 记为「未修」，本报告 + 已更正为「L-MSG 已修 + verifier PASS」。
- verifier 独立 pytest **172 passed / 0 failed**；共享栈零触碰、孤儿 0。

## 5. 前端 L-R 发现（H12/H28/H5 PASS；H15 UNDECIDABLE）

- **H12 渲染层**：idle 暖机后 DOM 882→882、msgLike 65→65、listener 0→0、threads/handles 恒定；renderer RSS −85MB（GC 回落）→ **无 DOM/监听器泄漏**。长对话 DOM ~+6.3/回合、heap ~+0.33MB/回合（阈值内）。
- **H28 reload/恢复**：3/3 reload recovered，complete 3.7–4.3s，acks 回填。
- **H5 EurekaAgentService**：静态确认无问题（`subscribeTurn` 三路 settle 均 clearWatchdog/abort `{once}`+removeEventListener/unsubscribeGlobal/markTurnInactive；watchdog 单例）。
- **H15 UNDECIDABLE / D-LR-1（候选）**：Eureka 模式 assistant 直播多回合不回显（ack_live_ratio 0.077/0.174），**内核 DB 已含 assistant，reload 才回填**；1 次 `TurnConvergenceError`（内核已收口、渲染侧 15s 未收终态）。根因指向**上游 B7 relay lag≈104.5s / persistentInconsistencies=19**（非渲染层 DOM 泄漏）。**未改码**（跨层/奠基性，按 §4.11 交修复支线）。
- 残差：72 回合（未达 100+）、未切旧会话、Monaco/xterm/集群树/黑盒面板未展开。

## 6. 资源 / 清理 / 边界

- avail：Wave2b 开战 7619 → verifier 14842 → L-R 恢复 10791MB；全程关键跑 >6144；1M 单跑峰值 RSS 28.75MB（<400 门）。
- L-R 隔离 offset 340（vite 5513 / cdp 9673 / api 23673）已释放，端口全 FREE；`start_dev --stop` rc0 + stub 精确终止；**孤儿=0**。
- 共享栈 owner 全程不变：23336=37500、8770=27576、8779=39180；外部 dev 栈 start_dev 3004 / electron 23732 前后存活；未写共享 DB；未改 `public/`。
- verifier 临时库（0.23/51.39/72.96/533.73MB）已按自建路径删除。

## 7. 残差（未闭合 / 当前不可判定）

1. **D-LR-1（H15，跨层）**：Eureka assistant 直播多回合不回显，根因指向 B7 relay lag≈104s + `persistentInconsistencies=19`；reload 可回填。需修复支线（L4/B7 → renderer）：复核 full 隔离 B7 配置、lag↔终态时延对账、watchdog 区分 lag vs 丢失。**这是长程"等待"体验的核心隐患。**
2. **D1 1M cold 88.3s**：内存已从 950MB 降到 28.75MB 且可完成，但一次性冷投影仍耗时（apply 主导，保 §一 单事务）；稳态增量快（空摊 0.6ms、增量 1k=71.6ms）。
3. **L-R 覆盖未满**：72 回合（非 100+）、未切旧会话、Monaco/xterm/集群树/黑盒面板 DOM 斜率未取证。
4. `_migrations` 超窗极旧 handoff 不幂等（窗口 1024，正常路径不受影响）。
5. healthz@1M 剩余 ~175ms 非 COUNT 开销（L-P 标可疑）未归因。

## 8. 部署与下一步

- **部署条件见 `DEPLOYMENT_PLAN.md`**（含 L-MSG）：D1/D2/D3/L-KM/L-MSG 需重启**核**；L-BM 需重启**桥 + EurekaProkaryon exec**；forest 需模块12 dist + Cherry 重载。**不自行重启共享栈/外部 dev 栈**，由主线程/人类协同择窗口。
- **Wave 3 建议**：
  1. **修 D-LR-1**（B7 relay lag → live echo）：独立叶，跨层对账 + watchdog 区分 lag/丢失；高价值。
  2. L-R 补满：100+ 回合、旧会话切换、Monaco/xterm/集群树/黑盒面板 DOM 斜率。
  3. 一次部署窗口（核+桥+exec+dist）后，按 `DEPLOYMENT_PLAN.md §3` 复算 99k list/healthz、1M catch_up、D-LKM-2 历史完整性。
  4. 打包静态审计（H27）/ 安全只读审计（H30）可低资源并入。

## 9. 边界声明

- 组级整合结论；D-LKM-2 / D1 / D2 / D3 / L-KM / L-BM 修复已落盘 + verifier PASS，**待一次部署复算**；D-LR-1 待修复支线。
- 未写 `public/`、未写共享运行期 DB、未重启/停止共享核/桥/HSG/Cherry 或外部 dev 栈。
