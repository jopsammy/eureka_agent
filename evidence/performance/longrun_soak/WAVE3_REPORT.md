# Wave 3 组级整合报告（D-LR-1 修复 + 前端全量 + 剩余模块覆盖）

- 断面：2026-12-05（Wave 3 完成）
- 角色：中层语义层 / group lead
- 性质：组级整合报告。**不宣称全局闭合，不是上线**；最终验收归主线程 / 人类。
- 三值口径：已闭合 / 未闭合 / 当前不可判定；判定值 PASS / FAIL / BLOCKED / UNDECIDABLE。

## 1. 一句话结论

Wave 3 完成（4 叶：L-DLR / L-R2 / L-C1 / L-C2）。**D-LR-1 已修**——根因**不是 lag 而是 ordering loss**（终态 `step.ended` 先于 `text.*` 发，renderer 见终态即 settle，text 命中 `DROPPED(settled)` 静默丢）；修法 = 桥 `_stream_events` 终态暂存、内容先入队再冲刷（≤0.4s 有界兜底）。**L-R2 独立复算：116 回合 ack_live_ratio 1.0、DB 116/116、DROPPED=0**，H5/H12/H15/H28 全 PASS。C1 修 U1 manifest 并发（RLock+唯一 tmp）；C2 修 F34 time-wall not_found 无界审计。**发现 1 个打包高危缺口（给方案，未改）** 与若干 U3/U5p 设计级无界（需人类裁决）。无孤儿，共享栈/外部栈全程未触碰。

## 2. 逐叶结果

| 叶 | task_id（逐字） | 状态 | 关键数字 | 证据 |
|---|---|---|---|---|
| **L-DLR** D-LR-1 | `ses_dbcc36690ffeoK86Km4xHkoBNi` | 已闭合（applied，无契约变更） | RED 3/20（turn listener 0 text.*）→ GREEN 20/20（20/20 text.*）；lag 注入 10/10；卡死注入 watchdog_fired、12.16s 恢复、无死锁；90+46 回合 ratio 0.99–1.0；pytest 108 passed | `wave3/L-DLR/{REPRO.md,LOCALIZE.md,RESULT.md,RED/GREEN.log,applied.diff,.orig}` |
| **L-R2** 前端全量 | `ses_dbc922667ffe5mkn4jqezDGBVY` | 已闭合（measured） | 累计 **116 回合**（单会话 108）；**H15 ack 116/116=1.0**、DB 116/116、DROPPED(settled)=0、sseWriteDrops=0；闲置 8min DOM 0/min、listener 0；reload 2/2；H5/H12/H15/H28 全 PASS | `wave3/L-R2/{RESULT.md,cleanup.json,run_*/samples.jsonl,...}` |
| **L-C1** 治理/事件/镜像 | `ses_dbc73fdfcffefSYDqj1eu12KHP` | 已闭合（1 修 + 设计级残差） | U1 manifest 并发修复（RED 4线程4错+损坏→GREEN 0错）；47 passed + 42 passed；U2 PASS；U3/U5p 设计级 FAIL | `wave3/L-C1/{AUDIT.md,RESULT.md,RED/GREEN.log,pytest_*.log}` |
| **L-C2** F34/多实例/打包/安全 | `ses_dbc73e1fbffe6N2538n3l5qZvy` | 已闭合（1 修 + 打包高危给方案） | F34 not_found 审计无界修复（25 行→断言→1 passed）；F34 110 passed/1 skip；B7 多实例 31 passed（44 disjoint）；安全低危 | `wave3/L-C2/{AUDIT.md,security.md,RED/GREEN.log,pytest.log,orig/}` |

## 3. 缺陷台账

| # | 模块 | file:line | 根因 | 修复 | RED→GREEN | 残差 | 回退 |
|---|---|---|---|---|---|---|---|
| **D-LR-1** | 桥 | `u0_http_bridge.py::_stream_events` | `message.assistant`(全文) 先于 `part.text` → adapter 先发终态 `step.ended` → renderer settle 后 `text.*` 命中 `DROPPED(settled)` **静默丢** | 终态暂存 `held_terminal`；同会话内容先入队再冲刷；≤0.4s 有界兜底 + 流结束/重连冲刷（仅调顺序，终态必发） | RED 3/20 → GREEN 20/20；lag 注入 10/10；卡死 12.16s 恢复 | 单轮 100+ 受 5min 墙截断（本叶 90，L-R2 累计 116）；永久 provider 不返回的同会话后续阻塞未跑到终态 reject | `.orig` / `git apply -R` + 重启桥 |
| **C1-U1m** | 模块1 | `u1_ledger_manifest.py` | manifest 同进程并发读写损坏 | RLock + 唯一 tmp | RED 4 线程 4 错+损坏 → GREEN 0 错 | — | `.orig` |
| **C2-F34** | 模块0 | `time_wall_grant.py:320` / `builtin_tools.py:1776` | 每条 bash 无 grant 也写 `consume not_found` 审计 → JSONL 无界 | not_found 不落审计（保留 expired/already_consumed） | RED 25 行→断言失败 → GREEN 1 passed | JSONL 轮转（低危） | `.orig` |
| **PACK-HR（未修·高危）** | 打包 | `cherry-studio-v1.9/.../before-pack.js:172-183` | `RUNTIME_MODULES` 缺 `模块5_独立评测调度`，而 `u0_http_bridge.py:11166` 在 `run_bridge()` **裸导入** → 打包必 `ModuleNotFoundError` 崩桥 | 方案：加一行 `'模块5_独立评测调度'`（属打包批 F44-E / cherry 受控写面，**本叶未改**） | 静态 | 打包模式桥启动崩 | 待 F44-E |

## 4. C1 设计级残差（FAIL，需人类裁决，未改）

| 项 | file:line | 现象 | 建议 |
|---|---|---|---|
| **U1 多进程同写** | `u1_governance_ledger.py:_append` | 无进程锁；6 进程×150 丢 74–147/900（win32 追加非原子） | 支持拓扑=每实例独立账本单写者（`start_dev.py:3539`）；如需共享追加→进程间文件锁（设计级） |
| **U3 submission 无保留期** | `submission_store.py:97,272,540,602` | `_projection` 300/300 全留；真实 1023 常驻；`_durable_tail` 每次全扫 | 加终态淘汰/保留期 |
| **U3 awaiting_human 无超时** | `submission_store.py:56,307` | recover_unconfirmed 移除 0、仍留 100；真实 ~165 未决 | 加超时清理/告警 |
| **U5p 子会话无淘汰** | `u0_subagent_state.py:327,452,562` | 2000 终态全留；`reconcile_stale`/`forget_session` 生产**无调用点** | 接周期清扫 |

## 5. C2 打包/安全结论

- **PACK-HR（高危）**：打包缺 `模块5_独立评测调度` → 打包桥裸导入崩（见 §3）。**发布前必修**，属 F44-E 打包批。
- **多实例 B7/HSG/CUI/DB**：PASS（共享模式=单共享栈，预期；44 disjoint + B7 31 passed）。
- **安全（脱敏）**：llama-server 无 auth 但回环 + 临时端口 → 低危；未见路径穿越/secret 明文泄漏（仅判风险，未打印值）。

## 6. 资源 / 清理 / 边界

- avail：开战 10950 → L-DLR 9807 → **L-R2 运行期 turn 段瞬态下探 5643–5774MB（<6144 硬门，无崩溃/假死）** → 收尾 8138 → C1/C2 8903。**资源纪律登记**：L-R2 turn 段曾越 6144 硬门（未停手，如实登记为违规观察项）。
- 隔离端口：L-DLR offset 341（5514/9674/23674）FREE；L-R2 offset 342（5515/9675/23675）FREE；孤儿=0。
- 共享栈 owner 全程不变：23336=37500 / 8770=27576 / 8779=39180；外部 dev 栈(start_dev 3004 / electron 23732)前后存活；未写共享 DB；未改 `public/`。
- 组级独立 pytest：L-DLR 120 passed；C1/C2 12 passed（子集）。

## 7. 残差汇总（未闭合 / 当前不可判定）

1. **PACK-HR 打包高危（未修，F44-E）**：缺 `模块5` → 打包桥崩。发布阻断项。
2. **U3 submission/awaiting_human、U5p 子会话、U1 多进程**：设计级无界/无清理（需人类裁决）。
3. **D-LR-1 覆盖**：单轮 100+ 受 5min 墙截断（跨叶累计 116 已 >100）；永久 provider 不返回的"同会话后续阻塞"未跑到终态 reject。
4. L-R2 残差：Monaco 未物化、治理卡/三族未触发（UNDECIDABLE，非红）；reload 期 renderer RSS 瞬态 594→1373MB 后回落（非泄漏）；turn 段 avail 越 6144 硬门（登记）。
5. D1 1M cold 88.3s（内存已降到 28.75MB，可完成）；healthz@1M 剩余 ~175ms 非 COUNT 开销未归因。
6. `_migrations` 超窗极旧 handoff 不幂等（窗口 1024，正常路径不受影响）。

## 8. 部署与下一步（交主线程/人类）

- **部署（一次窗口，见 DEPLOYMENT_PLAN.md）**：核（D1/D2/D3/L-KM/L-MSG）；桥（D-LR-1、L-BM、C2 time_wall）；EurekaProkaryon exec（L-BM aep）；模块12 dist + Cherry 重载（forest）；模块1 manifest（C1，下次写入生效）。**不自行重启共享栈/外部 dev 栈。**
- **Wave 4 建议**：
  1. **修 PACK-HR**（before-pack 加 `模块5_独立评测调度`）——属 F44-E/cherry 受控写面，需授权；发布阻断。
  2. U3/U5p/U1 多进程设计级治理（人类裁决后立项）。
  3. 部署后按 DEPLOYMENT_PLAN §3 复算（99k list/healthz、1M catch_up、D-LKM-2 历史完整性、D-LR-1 直播回显）。
  4. L-R2 补 Monaco/治理卡触发 + 旧会话切换；完整 100+ 单会话（绕 5min 墙用 resume）。
  5. 末端独立 verifier 盲复算 Wave 3 全部修复。

## 9. 边界声明

- 组级整合结论；D-LR-1/C1-U1m/C2-F34 已落盘待部署复算；PACK-HR 与 U3/U5p/U1 多进程未修（需授权/裁决）。
- 未写 `public/`、未写共享运行期 DB、未重启/停止共享核/桥/HSG/Cherry 或外部 dev 栈。

## 10. 末端 verifier 更正与资源违规登记（V7 补，不掩盖）

1. **部署计划不完整（V7）→ 已重写** `DEPLOYMENT_PLAN.md`：统一「修复→文件→需重启进程→回退→复算→健康→失败回退点」表；更正旧版「仅核」矛盾（补桥 / 模块12 dist+Cherry / AEP 在核）；补全复算项；补部署顺序/执行者/停机预期/回滚命令/验收判据。
2. **PACK-HR 发布阻断（未修，等授权）**：`before-pack.js` `RUNTIME_MODULES` 缺 `模块5_独立评测调度`，`u0_http_bridge.py:11166` 裸导入 → 打包桥 `ModuleNotFoundError`。**未修则不得打包发布**（见 DEPLOYMENT_PLAN §2）。
3. **Wave 3 资源违规（如实登记）**：L-R2 前端全栈 turn 段 **avail 瞬态下探 5643.3MB < 6144MB 硬门**（未崩溃）。**后续不得在低资源窗口重复全栈 soak**；spawn 前 avail≥8192、运行期监控、跌破 6144 立即停手落 partial（见 DEPLOYMENT_PLAN §6-5）。
4. **C1 多进程共享账本限制**：`u1_governance_ledger._append` 无进程锁，6 进程同写丢行；支持拓扑=每实例独立账本单写者；共享账本多进程写入**不支持**（设计级）。
5. **隔离残留清理**：`modules/模块0_核适配层/data/b7-dev-340/341/342/` 经确认（startedAt 06:15/07:29/07:44 local 对齐 L-R/L-DLR/L-R2；lagMs 81104 & persistentInconsistencies=19 对齐 L-R；无活进程/无 cmdline 引用；stale PID 17460/33040/5908/25480 全 dead）为本战役隔离测试派生，**已删除**（3 目录共 645,652 bytes）；真实 `data/b7` 未触碰。记录见 `cleanup_b7_residue.md`。
6. **仍待授权项**：PACK-HR 修复、共享重启窗口、U3/U5p/U1 设计级治理、Monaco/治理卡覆盖（L-R2 残差）。
