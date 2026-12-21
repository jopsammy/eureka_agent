# T18.1 W6 · modules 套件分批亲跑汇总（2026-10-13）

- **执行体**：W6（general subagent；本批 = S4.5 T18.1 回归对账之「二次审查归集 F」）
- **目标**：modules 全量 pytest 亲跑——覆盖全部 `test_*.py`，共 **51 个文件**（模块0 ×26 / 模块1 ×1 / 模块2 ×5 / 模块3 ×13 / 模块4 ×1 / 模块5 ×4 / 模块6 ×1）
- **命令口径出处**：T11/B7 档 `test_reports/t11_regression_20260902_0136/summary.md` §四：
  `$env:PYTHONPATH='D:\eureka_agent\modules'; python -m pytest modules -q`
- **分批纪律**（§4.16 v32「单次测试运行 ≤5min」）：共 8 批，每批内建 **300s 硬超时**；§4.16 v35 禁无界循环；子进程 creationflags=0x08000000（无窗）。
- **模块3 运行约定**：从其目录内跑（20260824 档既有 sys.path 约定：「全量从工程根跑有 test_provider_mapper.py 收集错误……从其模块目录内运行正常」）。
- **环境**：Python 3.13.5 / pytest 9.0.2（`D:\miniconda3\python.exe`）；跑批期间 5173-5180/23334/4096/8770/9333 全空闲、无 dev/核/桥实例（停电后环境，见 `pre_run_env.txt`）。

## 一、批次表（命令原文见各批次日志 `### cmd=` 行）

| 批 | 范围（文件数） | 结果 | 测试耗时 | 进程耗时 | 日志 |
|---|---------------|------|---------|---------|------|
| 1 | 模块0-A 核/子会话/黑盒 13 文件 | **1 failed, 259 passed, 14 subtests** | 11.06s | 12.86s | `modules_batch_1.txt` |
| 2 | 模块0-B 桥系 7 文件 | 59 passed | 61.44s | 62.55s | `modules_batch_2.txt` |
| 3 | 模块0-C 桥重件 4 文件 | 101 passed | 66.18s | 67.41s | `modules_batch_3.txt` |
| 4 | 模块0-D http_bridge 1 文件 | 55 passed | 60.05s | **216.31s**⚠ | `modules_batch_4.txt` |
| 5 | 模块0-E timing 1 文件 | **1 failed, 15 passed** | 1.04s | 2.23s | `modules_batch_5.txt` |
| 6 | 模块1+2 共 6 文件 | 162 passed | 0.65s | 1.81s | `modules_batch_6.txt` |
| 7 | 模块3（目录内跑）13 文件 | 332 passed | 1.40s | 2.78s | `modules_batch_7.txt` |
| 8 | 模块4+5+6 共 6 文件 | **7 failed, 202 passed** | 1.85s | 3.26s | `modules_batch_8.txt` |

⚠ 批4 进程 216.31s vs 测试 60.05s——**W10-2 已登记的同形态指纹**（reconcile 线程 join / 非 daemon 收尾延迟，见 20261008 桥容量参数化增强档 §4；非本批引入、非产品语义）。

## 二、总计与对账

| 口径 | 值 |
|---|---|
| **基线**（2026-09-02 B7/T11） | **874 passed + 14 subtests + 0 failed**（112.38s） |
| **本次**（2026-10-13，8 批合计，51/51 文件全覆盖） | **1185 passed + 14 subtests + 9 failed**（1194 用例） |
| 差值 | **+311 passed**（2026-09-02 以来各支线新增用例：F13 扩展 / F19 / F20 / F21 桥容量·SSE 池·子会话·spawn 预算等）；**+9 failed**（明细与归因见下） |
| subtests | 14 → 14（精确一致） |

## 三、9 个失败明细与归因（全部 = 测试资产与产品/机制演进不同步；未发现产品劣化证据）

### F1（批1）`test_u0_blackbox.py::TestN1Healthz::test_healthz_returns_contract_fields`

- **失败形态**：断言 healthz `data.keys()` 精确集合 == {pid, uptimeMs, version, startedAt}；实际多出 `kernelChannel / kernelCheckedAtMs / bridgeCounters / kernelBaseUrl`。
- **归因（确定性）**：产品 healthz 为 **add-only 演进**——F21 Wave3/F1（2026-10-07）增 `kernelChannel/kernelBaseUrl/kernelCheckedAtMs`；W10-5（2026-10-08）增 `bridgeCounters`。测试精确集合断言未同步。
- **已登记铁证**（3 处）：
  - `20261008_模块0_桥SSE池缺陷修复.md` L74：「既有陈旧断言（登记，不代改）……Wave3 F1（2026-10-07）起 /healthz 已 7 字段……预存在，建议 W7 收口批补正」；
  - `20261008_模块0_桥容量参数化增强.md` L140：「契约断言陈旧（W8 §六 已登记、不代改）」；
  - `20261011_模块0_R17桥槽位解耦实施.md` L138：「stale exact-key 断言（W10-5 旧口径）——建议锚点批统一对齐」。
- **定性**：预存在、已登记的测试陈旧项。**处置 = 待人工裁定（收口批统一对齐）**。

### F2（批5）`test_u0_timing.py::TestT17BridgeSseReconnect::test_stream_reconnects_after_kernel_eof`

- **失败形态**：`AttributeError: '_SseFlowHandler' object has no attribute 'server'` @ `u0_http_bridge.py:2186`（`metrics=getattr(self.server, "_metrics", None)`）。
- **归因**：C′（2026-10-10，EP-F20F21 §8.3 流式写路径合并泵）引入 `self.server` 直接访问；测试 fake handler（绕过 `__init__` 构造）无 `server` 属性。**同函数前文已有 `server = getattr(self, "server", None)` 防御获取——两处风格不一致**。
- **定性**：测试与产品不同步（或产品防御风格不统一）。修复方向（测试 fake 补 `server` 属性 vs 产品侧改用已取 `server` 变量）**待人工裁定**。稳定红。

### F3-F5（批8）`test_gn004_config.py` ×3（TestKernelAgentEntry::test_kernel_permission_three_families / TestKernelRuntimeLastMatchSemantics::test_catchall_deny_precedes_sandbox_allow / ::test_runtime_semantics_non_sandbox_write_deny）

- **失败形态**：测试读全局核配置 `~/.config/opencode/opencode.json` 的 `agent.GN-004.permission`，期待旧口径（`read.** = allow` / `write.** = deny` 兜底存在 / 非 sandbox 写末条命中 deny）；**实际核配置已是 F20 E3 平齐后形态**：`read.*`、`write` 无 `**` 键（具体红线 deny + `sandbox/** allow`）、`bash.*` 等（磁盘 dump 已核）。
- **归因**：F20 E3「治理族能力平齐」（2026-10-05/06）改声明层与编译产物后，模块5 侧测试未同步（同批更新的是模块3 侧 test_a3/test_madoka_compiler/test_s3a_e2e_gates）。
- **定性**：测试资产未同步。**处置 = 待人工裁定（按 E3 终态口径同步模块5 测试）**。

### F6-F8（批8）`test_gn004_permissions.py` ×3（TestKernelGn004PermissionInjection::test_read_and_bash_allow / TestDeclarationLayerCrossCheck::test_gn004_declaration_order_star_deny_before_sandbox_allow / ::test_gn004_write_star_deny_read_star_allow）

- **失败形态**：查找旧串 `{"agent": "GN-004", "action": "write", "resource": "*", "effect": "deny"}`（a3_declaration.py 声明层）与 `bash:{'**':'allow'}`（编译模板）——均不存在。
- **归因**：同 F3-F5——F20 E3 已删 `GN-004 write * deny` 兜底并收窄 bash 口径；测试未同步。
- **定性**：同上，**待人工裁定**。

### F9（批8）`test_s3b_e2e.py::TestNoMechanicalBehavior::test_consumer_source_has_no_mechanical_tokens`

- **失败形态**：机械词黑名单含 `escalat`；`u0_governance_consumer.py:1170` 注释出现 `escalate_root`（I6.1「L3 ⇒ escalate_root（authority 未知亦强制穿透至根）」）。
- **归因**：`escalate_root` = F14 E58「子会话协同协议·请示路由与穿透」机制正名（2026-10-01 落地 / F19 R3b 2026-10-06 深化）。黑名单子串匹配撞机制正名（注释，非机械行为代码）。
- **定性**：测试黑名单精度问题。**处置 = 待人工裁定（黑名单豁免/精度化）**。

> **注**：批8 另有 `test_s3b_e2e` 其余用例与 `test_u5/u4/u6` 等全部通过；批8 失败数 = 7（F3-F9）。

## 四、其他登记

- 批4（http_bridge）55 passed 全绿——2026-10-08 批曾登记的「F20 live 内核在场致 kernel_unreachable 类 2 项失败」**本次未复现**（环境干净，符合「环境条件行为」定性）。
- 批7（模块3）332 passed——与 2026-10-06 F20E3 批「模块3 全量 332 passed」一致（零漂移）。
- 全批零文件泄漏、零进程残留；每批独立内建超时、串行执行。
