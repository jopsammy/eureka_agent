# Wave 5 组级整合报告（治理硬化 U1 / U3 / U5p）

- 断面：2026-12-05（人类裁决「U3/U5p/U1 现在全面修」）
- 角色：中层语义层 / group lead
- 性质：组级整合报告。**不宣称全局闭合，不是上线**；最终验收归主线程 / 人类。
- 边界：未改 `public/`、未写共享 DB、**未重启共享栈**、未按名杀；无窗；按 PID 精确清理。
- 状态观察（只读）：共享栈 owner 本回合测得 23336=23220 / 8770=15436 / 8779=5972（与主线程所述 17016/26520 不同，疑又一次重启；本波未触碰）。

## 1. 一句话结论

**治理策略已冻结**（`GOVERNANCE_POLICY.md`）；**三叶全部 applied、无需闸门包**；**独立 verifier 全 PASS**（U1 900/900 丢行=0；U3 durable 恒等+TTL 不自动拒绝+尾读 ratio 1.01；U5p 终态 2000 有界+tombstone 不复活）；写面完整性 PASS（`public/` 窗口内 0 改动）；回归 52 passed。**未重启共享栈**，待协调部署窗口生效。

## 2. 逐叶结果

| 叶 | task_id（逐字） | 状态 | 改动文件 | 关键数字 | 证据 |
|---|---|---|---|---|---|
| **L-U1** 共享账本锁 | `ses_dbaf165c8ffe3oLdQ0zXQP3NjQ` | 已闭合（applied） | `模块1_治理事件日志/u1_governance_ledger.py`（+测试）；manifest 未改（C1 RLock 保留） | 6×150=900：RED 丢 12/9 → GREEN **0 丢**、manifest 一致；锁超时 0.306s 显式错误；崩溃 0.003s 释放；52 passed | `wave5/L-U1/{RED.log,GREEN.log,pytest.log,samples.jsonl,applied.diff,.orig}` + 变更档 |
| **L-U3** 保留/超时/尾读 | `ses_dbaf1470fffeU1592B2a0vALpQ` | 已闭合（applied） | `模块3_控制面闸门/submission_store.py`（+测试） | 300→100/3000→2000（evict 200/1000）；durable 字节恒等 2570010；淘汰后 get→真实 `rejected v3`；awaiting TTL 标记 1 **仍 awaiting_human、decide→decision_approved**；尾读 ratio **1.01 vs 8.00**（364B vs 731022B）；45 passed + 消费侧 64/7/11 | `wave5/L-U3/{RED.log,GREEN.log,pytest.log,bench.json,applied.diff,.orig}` + 变更档 |
| **L-U5p** 子会话淘汰 | `ses_dbaf129c3ffeR9H7QwXMQ5SKTX` | 已闭合（technical） | `模块0_核适配层/u0_subagent_state.py`、`u0_http_bridge.py`（本轮独占）+ 测试 | 2050→**2000**；tombstone `unknown/archived/priorState=succeeded` **非 requested（不复活）**；非终态 10/10 保留；periodic `swept=1`；1 reconciler 线程/0 Timer；异常有界；RED 11 failed→GREEN 11 passed；回归 178 passed；集群树 96 passed | `wave5/L-U5p/{RED.log,GREEN.log,pytest.log,samples.jsonl,applied.diff,.orig}` + 变更档 |
| **verifier** 盲复算 | `ses_dbae11173ffeNljpJ5DkNS2fVV` | 已闭合（只读） | 无（只读） | 全 PASS；写面完整性 PASS；回归 52 passed；**无 DISCREPANCY** | `verify_wave5/VERIFY_REPORT.md`、`pytest_verify.log`、`cleanup.json` |

## 3. 策略默认值与回退开关（冻结）

| 模块 | 默认值 | 回退开关 |
|---|---|---|
| U1 | `EUREKA_LEDGER_SHARED_WRITE=1`（开）；`EUREKA_LEDGER_LOCK_WAIT_S=10`；锁文件 `<ledger>.lock` 同目录（可 `EUREKA_LEDGER_LOCK_PATH`） | `EUREKA_LEDGER_SHARED_WRITE=0` → 逐字节旧行为 |
| U3 | `EUREKA_SUBMISSION_RETENTION=1`；`EUREKA_SUBMISSION_TERMINAL_MAX=2000`；`EUREKA_SUBMISSION_TERMINAL_TTL_S=604800`(7d)；`EUREKA_AWAITING_HUMAN_TTL_S=86400`(24h)；`EUREKA_DURABLE_TAIL_INCREMENTAL=1` | `..._RETENTION=0` / `..._AWAITING_HUMAN_TTL_S=0` / `..._DURABLE_TAIL_INCREMENTAL=0` |
| U5p | `EUREKA_SUBAGENT_EVICTION=1`；`EUREKA_SUBAGENT_TERMINAL_MAX=2000`；`EUREKA_SUBAGENT_TERMINAL_TTL_S=86400`(24h) | `EUREKA_SUBAGENT_EVICTION=0` → 旧行为 |

语义要点：U1 append+manifest 同临界区、超时显式错误不静默丢；U3 淘汰只弹内存/durable 保留、awaiting 到期**不自动拒绝**（内部标记+告警）、尾读增量；U5p 非终态不淘汰、tombstone 不复活。

## 4. 独立 verifier 结论

- **U1 PASS**：900/900 lost=0；RED(=0) lost 6/8/6；超时显式、崩溃释放；锁同目录非 public。
- **U3 PASS**：双上限生效；durable 字节恒等；淘汰后 durable 可读（非伪造）；awaiting TTL 不自动拒绝；尾读 ratio 1.01 vs 全扫 8.00；三回退逐项旧行为。
- **U5p PASS**：2000 有界；tombstone 不复活；非终态保留；周期清理接入既有 reconciler（无新定时器）；异常有界。
- **写面完整性 PASS**：仅 7 个声明 .py，`public/` 窗口内 0 改动；`u1_ledger_manifest.py` 未改。
- **回归 PASS**：52 passed/0 failed。
- **无 DISCREPANCY**；仅预期波动（RED 丢行竞态 6–8、尾读时序微差）。
- **UNDECIDABLE（装置）**：集群树 TS 运行时消费侧未跑 node/vitest（本机拦截+非 U5p 写面）；替代证据：tombstone=既有 `unknown` 枚举、`public/` 零改动、消费侧只读 state。

## 5. 装置卫生（重要，非产品缺陷）

- `test_u1_shared_write.py` import 时向 `sys.modules` 注入 `模块0_核适配层` 桩，**同进程合并跑**会使 U0 套件 `ModuleNotFoundError`（PowerShell 显示为 CJK mojibake）；**必须按模块分进程**跑（分进程后 52 passed）。已记入 DEPLOYMENT_PLAN §4g。

## 6. 残差 / 未闭合

1. **U5p UI 标签**：集群树「已归档」字面标签需改 `模块12`（本波写面外，follow-up；后端 tombstone=既有 `unknown`，不阻塞语义）。
2. **部署未生效**：U1/U3/U5p 需协调 deploy 窗口（U1 写账本进程、U3 控制面进程、U5p 桥）后加载；本波未重启。
3. **跨主机共享 FS 锁**语义不在支持范围（U1）；锁粒度=每账本一把（高并发共享写串行，正确性优先）。
4. **集群树 TS 运行时**未跑（UNDECIDABLE，替代证据见 §4）。

## 7. 部署计划更新与下一步

- `DEPLOYMENT_PLAN.md` 已补 **§4g**：U1/U3/U5p 修复→文件→需重启进程→回退 env→复算→验收。仍**不执行重启**，与既有 D1/D2/D3/L-KM/L-MSG/D-LR-1/L-BM/C2 一并纳入**一次协调部署窗口**（与外部 dev 栈协同）。
- **下一步**：①协调部署窗口后按 §3 复算 U1/U3/U5p + 既有项；②模块12「已归档」标签 follow-up；③末端独立 verifier 盲复算全战役部署后状态。

## 8. 边界声明

- 组级整合结论；U1/U3/U5p 已落盘 + verifier PASS，**待部署复算**；未改 `public/`、未写共享 DB、未重启共享栈。
