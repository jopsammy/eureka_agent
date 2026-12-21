# f24 · B4 收口批汇总（A-08 全量补口 + A-07 + R-04/R-05）

> **窗口**：2026-10-21 00:28–01:18（+08:00）｜**装置**：SI 私面（vite 25173 / CDP 29333 / API 43333 / kernel 24096 / bridge 28770）；共享核 4096（PID 14052）仅只读，共享桥 8770 本窗缺席（未触碰）。
> **纪律**：单命令 ≤300s；无窗；资源门 ≥6144MB；超时即拆/停；收尾按自起 PID 树清理。
> **写面**：`test_reports/f24/b4/**`、`closure/**`、`channelA/runbook.md` 追加节、`channelA/known_diffs.md` 追加节、ledger R-04/R-05；未改既有证据原文/specs/modules/public/rules/AGENTS。

## 一、A-08 全量补口

### 1.1 L1-g renderer-browser（81 文件 / 5 组 / BATCH=1）

| 组 | 文件数 | 墙钟 | 结果 |
|---|---:|---:|---|
| 1 | 17 | 103.4s | 17/17 pass |
| 2 | 17 | 100.4s | 17/17 pass |
| 3 | 17 | 116.3s | 17/17 pass |
| 4 | 17 | 106.9s | 17/17 pass |
| 5 | 13 | 72.1s | 12/13 pass（L1-g-79 FV-2 2 failed，by design） |
| **合计** | **81** | **499.1s**（组最大 116.3s） | **80 files pass / 1 file fail；530 tests pass / 2 tests fail** |

- **L1-g-79** = `Fva2B3UnknownRunningEdge.test.ts`，FV-2 契约 `unknown→running` 缺口，P2 活账（A-CG-10；s0601 未授权），**非新增产品红**。
- 每文件均 `Test Files`/`Tests` 计数 >0（81/81 自检成立）；组墙钟均 <300s。
- 证据：`b4/closure/l1g/l1g_summary.json` + `logs/L1-g-01..81.txt`。

### 1.2 m9 拆分全量（32 文件 / 35 命令）

| 项 | 结果 |
|---|---|
| 文件 | 32（`src/host` / `src/host/pipeline` / `src/host/__tests__/stress` / `src/shared`） |
| 命令 | 35（concurrency.6a4 按 `-t "面板开闭"` / `-t "门控求值"` 拆 2；其余单文件） |
| 分片结果 | **0 red**；每命令 ≤300s；总墙钟 476.7s |
| 规范化口径 | **35 命令 0 red；原始 213P+0F+6S**；规范化口径待 B-07b 对账，**不宣称同 205 用例**（分片汇总含 gating 两次复跑与 concurrency 双 `-t` 重复计数） |
| gatingBridgeDead 52 终态 flake | 单案复跑 first=100ms 绿；**全文件连续 2 次**（8.61s / 8.59s）均 **5 passed**；全量 m9 下 first=302.9ms > 260 红 → **判据非恒真（负载敏感）**，非产品不变量失败；建议阈值复核/隔离运行，不得直接白名单 |
| 证据 | `b4/closure/m9/m9_split_summary.json` + `logs/` |

**结论**：m9 分片 35 命令 0 red；此前 312.68s 超限由**整文件累计+负载**导致，拆分后无红；**规范化口径待 B-07b 对账，不宣称同 205 用例**；A-08 全量 runner 应固定使用拆片口径。

### 1.3 L5 SI 私面（替代共享面）

| 片 | SI 命令 | 结果 | 墙钟 |
|---|---|---|---:|
| L5-a | `pytest tests/integration/test_fault_injection.py -v`（SI env，无其它活核） | **2 passed** | 18.87s |
| L5-b | `pytest tests/integration/test_timing_injection.py -v` | **6 passed** | 52.44s |
| L5-c | 自管核 24096 杀→复起；自管桥 28770 杀→PID 变更+health 200 | **kernel: down→health 200；bridge: PID 17584→25176→22080，health 200，2.0s** | ≤90s/步 |

- 关键前提：跑 L5-a/b 时**停止 SI 私有核 24096**（否则 reanchor 会找到它，导致杀私有核后不抛错）；L5-c 再起 24096。**首跑（24096 在位）观察到同族 reanchor 红；停 24096 后复跑绿（green 结果覆盖同名日志）**。
- 共享面：4096 PID 14052 在 SI 窗内不变；8770 本窗缺席；**未杀/未重启共享面**。清理后共享面由他线重启（现 4096=24356 / 8770=25052），**非本批操作**。
- 红先证：L5-c kernel/bridge 均有反事实断言（杀后仍 healthy / owner 不变 → 期望 AssertionError），均 RED-OK；green 断言全过。**桥首次以「端口 down」为判据记录为 GREEN-FAIL（守护 2s 内复起，down 窗口未捕获）；改用「PID 变更 + health 200」判据复跑 → green，原 JSON 保留**。
- 证据：`b4/live_si/{si_l5_ab.json,si_l5_c.json,si_l5_c_bridge.json}`。

## 二、A-07 三缺口 / F-01 / F-02

| 项 | 结果 | 证据 |
|---|---|---|
| OB-22/OB-24 | **L0-e typecheck** web/node 两腿 rc=0（15.38s / 2.67s） | `closure/l0e/l0e_results.json`；runbook §十一 |
| OB-15 | 只读日志帧噪声计数：基线 29023 行 / 4 帧 / ratio 0.000138；RED 2/2 | `closure/ob15/ob15_result.json` |
| A 覆盖 | 原 A-07 **63/66** → 补口后 **66/66**（原文件不改，addendum 生效） | `closure/a07_gap_closure.md` |
| F-01 | f24 侧使用实算 `189；✅49/⛔42/➖97/➠1`；源表声明 68/32/89 不可引用；源表维护归 f13，**不改原表** | `closure/a07_gap_closure.md`；`known_diffs §十` |
| F-02 | `19-c × K5` 按 case63 已绿归 **✅**；f24 侧 addendum `✅50/⛔42/➖97`；**不改 f13 原表** | 同上 |

## 三、B-07a 残余

| 项 | 结论 |
|---|---|
| E2 | **保持 undecidable**；M2 达 / M3 风暴窗未达核（草稿保留）/ 空闲补发送达；机制特征化 + 第二手段（E2-resubmit + E3 召回）正式登记；未设计/未执行风暴窗双送达受控变体 |
| G2 | 核侧 PASS；UI 环 **待核**（PinnedTodoPanel 0 命中）；只读源码复核根因候选 = UI 判定 `TodoWrite` vs 核 `todowrite` 大小写不一致；**不判产品红** |
| 证据 | `closure/e2_g2_conclusion.md`；`live/golden/g2_panel_finding.md`（只读） |

## 四、R-04 / R-05

| 项 | 路径 | 结论 |
|---|---|---|
| R-04 | `.trae/specs/f24-dual-channel-suite/ledger/agents_change_request.md` | 7 条请求（L0-e / 压力文件拆片 / L1-g 分组 / 离轨注入归因 / reload 空草稿 / SI 替代 / 负载敏感判据）；**待 s0401 + 人类** |
| R-05 | `.trae/specs/f24-dual-channel-suite/ledger/final_check.md` | **条件通过，未闭合**；f24 总体**未闭合**（C-f24-3 条件闭合 T-2；T3 警示放行/第二轮修正中；R-04 待批） |

## 五、实例清理回执

| 阶段 | 24096 | 28770 | 29333 | 25173 | 43333 | 4096（共享） | 8770（共享） |
|---|---|---|---|---|---|---|---|
| 清理前 | 7556 | 22080 | 9020 | 16632 | 9020 | **14052** | 缺席 |
| 清理后 | **关闭** | **关闭** | **关闭** | **关闭** | **关闭** | **14052 LISTENING** | **缺席（未触碰）** |

- 方式：`taskkill /PID 19704 /T /F`（SI 树）+ `/PID 16632 /T /F`（vite/Electron 树）+ `/PID 7556 /F`（SI 核）；未按名清场。
- 结果：SI 端口全关；共享 4096 PID 不变；无自起残留。
- 证据：`b4/live_si/cleanup_receipt.json`。

## 六、仍不可判定 / 未闭合

1. **C-f24-3 条件闭合（T-2 口径）**：执行面 **28/136 无红（15 完整 + 13 部分）**；**E2 当前不可判定**；**未执行面 108 条三值登记（102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path）**（B-07b 独立）。
2. **C-f24-2 条件闭合**：A 侧 66/66；L5 由 SI 替代绿；FV-2 = P2 活账例外。
3. **G2 UI 环待核**；**L3-c 全量 runner 应固定拆片**（geass/homura/dual）。
4. **GN-004 T3** 待主线程；**R-04** 待 s0401+人类。
5. 共享面 8770 本窗缺席（非本批操作），共享核 4096 仅只读；未重启/未杀。

*文件：`test_reports/f24/b4/closure/summary.md`｜2026-10-21｜状态：A-08 全量补口完成；A-07 3 缺口补口；R-05 条件通过；f24 总体未闭合*
