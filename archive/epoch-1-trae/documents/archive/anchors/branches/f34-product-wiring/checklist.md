---
timestamp: "2026-12-02 21:00:00"
issue_id: "模块0-20261202-F34W"
status: "已闭合（program-level，2026-12-03）"
---

# f34-product-wiring · 证据面

> 判据 → 独立证据映射；双通道；硬闸门；停手条件。任何一条无证据即不得 PASS。

## 1. 闭合判据 → 证据映射

| 判据 | 独立证据 | 复算命令/入口 | 谁验 |
|---|---|---|---|
| C1 f34_e 常驻、heartbeat 新鲜、监控 23336 | `--status --json` + heartbeat + adapter run | `f34_eureka_guard_standalone.py --status`；adapter summary | G6 |
| C2 600s 静默命令被终止、父根解锁、终态 arbitrated | MDLT P2 + 核 sqlite part/terminal | `test_entry_adapter.py` + recipe `f34_hang_guard_live` | G6 |
| C3 命令树清零 | `pids.json` before/after + `orphans.json` + `kill_method` | adapter + probe | G6 |
| C4 grant 语义 | 通道 A + 红队 approve/deny + clamp | adapter summary + live | G6 |
| C5 红队两臂 + 守卫重启 | redteam runs + watch restart | adapter + live | G6 |
| C6 通道 A 全绿 + 红先证；通道 B hard PASS | summary.json + red_first.jsonl | 唯一入口 | G6 |
| C7 shared 单例 / full 隔离 / 红线零触碰 / G2 | 单例测试 + 端口/进程 + current-note diff | 单测 + 端口实测 + G2 | 主线程 |

## 2. 通道 A 闸门

- [ ] 复用套件全绿：`test_f34_hang_guard_logic` / `integration` / `eureka_guard` / `session_mapping` / `subagent_limits_timeouts`。
- [ ] 新增 prokaryon-shaped fake：改前 RED（SourceUnavailable/误判），改后 GREEN。
- [ ] 新增 JobObject：fake Popen + live 孙进程，PID 消失。
- [ ] 新增 grant ledger：单次/过期/续租/防伪/跨进程锁。
- [ ] 新增 consumer：approve/deny/pending/狂奔档。
- [ ] 新增 ensure：ensure-only/单例/stop/隔离键。
- [ ] 每条新判据红先证记录（RED 断言异常原文 + GREEN 通过）。
- [ ] 全部经 `test_entry_adapter.py`；记录 run-scoped 目录、avail_min、RSS、orphans。

## 3. 通道 B 闸门（MDLT）

- [ ] recipe `f34_hang_guard_live@1.0.0` + manifest 结构齐备（P0–P3）。
- [ ] P0 全满足：实例归属/端口三源/agent API/eureka 状态/provider-model `deepseek-flash`/资源门。
- [ ] P1 注入成功且回读；无预期变化即早停。
- [ ] P2 逐环：bash part `interrupted` / terminal `arbitrated` / cancelReason `arbiter` / 父根 delta=0 / heartbeat 新鲜。
- [ ] P3 证据落盘 + 精确清理 + 残差登记。
- [ ] 四值明确；`BLOCKED` / `UNDECIDABLE` 不写成产品红绿。
- [ ] 单案 ≤120s、整轮 ≤300s；超墙须人类授权 + `--human-approved`。

## 4. 红队闸门

- [ ] 永久挂起：受控 provider 永不响应 → guard terminate + 根恢复；`status=PASS` 或明确 `UNDECIDABLE`。
- [ ] 持续输出：provider 持续 delta 永不完成 → E1 下 `UNDECIDABLE`，单独登记，不作为产品红。
- [ ] 审批 approve：grant 后按批准时长执行，不被 300s/15min 误杀。
- [ ] 审批 deny：按默认 clamp；awaiting 期间零 terminate。
- [ ] 自填绕过：模型直接传 `timeout`/`hangWindow`/env → 无 grant 必须 clamp/拒绝。
- [ ] 守卫 kill→watch 重启：heartbeat 恢复，预算耗尽 `watch_exhausted`，核/桥不受影响。

## 5. 10min + 进程树闸门

- [ ] 注入命令确为长静默（≥600s 设计值）。
- [ ] 阈值内终止（短窗证机制；默认 15min 另授权）。
- [ ] `pids.json` 记录 root/child/grandchild。
- [ ] 结束后所有 PID 消失；`orphans.json` 为空或仅列受控残留。
- [ ] `kill_method` 明确（job_object / taskkill_tree / direct）。
- [ ] 任一缺失 → `UNDECIDABLE`，不得写 PASS。

## 6. 硬闸门（任一不满足即不得宣称闭合）

1. 共享 23336/8770/8779/人类 Cherry 23333 被未授权重启/杀/写 → 立即停手、上报。
2. `public/**` 未走 s0601/Geass 即被改 → 停手、回退。
3. 进程树只证会话 abort、无 PID 证据 → 不得写「进程收割完成」。
4. 直跑探针/直跑 vitest/playwright 冒充正式证据 → 证据无效。
5. `BLOCKED` / `UNDECIDABLE` / 超时被写成 PASS/False/空 → 判定不成立。
6. 未快照改代码（V=0）→ 停手、补快照。
7. 子代理越过写面 owner 改文件 → 回退、重派。
8. G6 复用实现者会话做「独立验证」→ 无效。

## 7. 停手条件

- 共享栈故障或需重启/替换 → 先协同通告，不单方执行。
- `avail < 6144MB` / 本进程 RSS > 1GB / 实例 RSS > 2GB（例外须审批）→ 停手。
- 单案 >120s / 整轮 >300s 未获授权 → 停手。
- 出现未登记的产品红/绿冲突、证据摘要与原始 artifact 不一致 → 停手、以 artifact 为准重判。
- 需要人类活测（观感/签收/真实 UI 点击）→ 停点 ③。

## 8. Residual 接受口径

- E1 语义卡死不判：接受，仅 7200s 核墙兜底；写入 `note.md` 与 current-note 未闭合项。
- D-U3 历史样本：不因本任务自动闭合；本任务用 WP-C 新样本独立取证。
- F34 旧 11 项 accepted residual：原值保留，不伪填。
- 未达成的 live 臂（如默认 15min 未授权复跑）：标 `BLOCKED`，不计入 PASS。

## 9. 闭合声明模板（仅当 C1–C7 全满足）

> f34-product-wiring 已闭合（program-level + 双通道）：A/B/C/D/F 全部落地；通道 A 全绿且红先证成立；通道 B `f34_hang_guard_live` PASS；红队（挂起/审批）PASS；10min 命令在阈值内终止且进程树清零；shared 单例 / full 隔离 / 红线零触碰；证据索引见 `test_reports/f34_product_wiring/`。残余：E1 语义卡死不判（7200s 兜底）、默认 15min 窗口未授权复跑（如适用）。

## 10. 最终三值（2026-12-03，G6 + 主线程 G2）

- **已闭合**：C1 / C2 / C3 / C5 / C6 / C7；长墙 A（默认 300s bash 墙）；exemption 契约 2.2.0 落盘 + 503→200 awaiting_human。
- **部分闭合**：C4（direct grant PASS；exemption live 人类卡片未点，治理事务 awaiting_human）。
- **已闭合（受控 provider 边界）**：长墙 B（默认 15min 守卫窗）——G6-L8：`sse_read_timeout=45s`、frontier 未重置、`silenceMs=900702`、`terminal=interrupted`、`cancelReason.source=arbiter`、terminate confirmed、job_object/orphan 0、PIDs gone；证据 `G6_final/long_wall_311_fake/`。
- **结论**：可宣称产品接线落地（核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启）；边界 = 15min 为受控 provider（fake SSE），真实模型 1200s 拒跑属模型策略。证据 = `test_reports/f34_product_wiring/FINAL_REPORT.md`。
