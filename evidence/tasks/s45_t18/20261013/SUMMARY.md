# T18.1 回归对账「modules / integration 两套件亲跑」总汇（W6 · 2026-10-13）

> 本批 = S4.5 T18.1 回归总对账之「二次审查归集 F」（W6 执行体）。**只跑测试 + 落证据；零锚点/零产品代码改动；零 dev/核/桥启停、零进程终止**（冷启动用例按自身设计起停 dev 属测试内容，其 taskkill 仅针对自起 PID 树）。
> 命令口径来源 = T11/B7 档（`test_reports/t11_regression_20260902_0136/summary.md` §四）。分批/超时纪律 = §4.16 v32（单次 ≤5min）。

## ① 状态

**完成（含 1 项预期内超时截断、2 项失败、1 项 skip——全部如实取证；未修复、未绕过）**：

- **modules**：8 批（每批 ≤300s 内建硬超时）**51/51 文件全覆盖** —— **1185 passed + 14 subtests + 9 failed**（1194 用例）。基线 874P+14st+0F；差 = +311P（用例增长）+9F（测试资产未同步，逐条归因见 `modules_summary.md` §三）。
- **integration**：1 轮全量（330s 硬超时→**超时截断**）+ 4 个补充轮 —— 16 用例全部经执行；去重后 **12 passed / 2 failed / 1 skipped / 1 未收口**。轮内均 ≤330s。
- 遗留：1 个核子进程（PID 22872，round1 超时截断所致，按指令**未杀**，见 ⑥）。

## ② 命令原文

```powershell
# modules（工程根；PYTHONPATH 前置 modules/；逐批文件清单见分日志 ### cmd= 行）
$env:PYTHONPATH='D:\eureka_agent\modules'; python -m pytest <批内文件...> -q        # 8 批，各批 300s 内建超时
# 模块3 批：cwd=modules/模块3_控制面闸门；python -m pytest . -q                     # 目录内跑（20260824 档约定）

# integration（工程根；conftest 自动注入 modules/）
python -m pytest tests/integration -v --durations=15                               # round1 全量（330s 硬超时→截断）
python -m pytest tests/integration/test_fault_injection.py tests/integration/test_timing_injection.py -v --durations=15   # round2a
python -m pytest tests/integration/test_fault_injection.py -v --durations=15       # round2b（复现诊断）
python -m pytest tests/integration/test_dev_coldstart.py -v --durations=15         # round3
python -m pytest tests/integration/test_gn004_chain.py tests/integration/test_session_semantics.py -v --durations=15      # round4
```

（实际执行经 runner：`run_modules_batches.py` / `run_integration.py`，含 `-X utf8` + PYTHONIOENCODING=utf-8 + creationflags=0x08000000 + subprocess timeout。）

## ③ 对账表（基线 vs 本次）

### modules

| 口径 | 基线（2026-09-02 B7/T11） | 本次（2026-10-13） | 差值 |
|---|---|---|---|
| passed / subtests / failed | 874 / 14 / 0（112.38s） | **1185 / 14 / 9**（8 批合计；最长批 216.31s） | +311P / ±0 / **+9F** |
| 文件覆盖 | 全量 | 51/51（含模块3 目录内跑 332 passed） | — |

### integration

| 口径 | 值 |
|---|---|
| spec 冻结基线 | 12 passed + 1 skipped |
| B7 实测（2026-09-02） | 12 passed（300.29s，0 skip——coldstart 全真跑） |
| T8 recon（2026-09-26） | 13 passed + 2 failed + 1 skipped（298s；2F = `geass_dispatch` / `gn004_chain`，同根因 target 域拒收） |
| f7_g7a（2026-09-13） | 11 passed + 1 failed（272.8s；1F = coldstart ports） |
| **本次（2026-10-13，跨 5 轮，单轮硬限 330s）** | **12 passed + 2 failed + 1 skipped + 1 未收口（16 用例全经执行）** |

**本次 16 用例逐条**（去重合并各轮）：

| # | 用例 | 结果 | 轮次 | 备注 |
|---|---|---|---|---|
| 1 | test_contract_chain_geass_dispatch | PASSED | round1 | **T8 红已修复**（target 域拒收问题不再复现） |
| 2 | test_anchor_chain_homura_anchors_written | PASSED | round1 | — |
| 3 | test_dual_submissions_no_crosstalk | **未收口** | round1 | 330s 硬超时截断：GN-004 子会话 13:11:55 创建 → **13:14:54 正常完成**（仅比超时点晚 30s；已完成产出「独立验证结论」9 条消息）。等待窗设计 420s（TERMINAL_TIMEOUT）> 本任务 330s 硬限 |
| 4 | test_build_smoke | PASSED（26.4s） | round3 | 构建管线 OK |
| 5 | test_dev_cold_start_log_healthy | PASSED（24.4s） | round3 | dev 冷启动日志健康 OK（自起自清） |
| 6 | test_dev_cold_start_ports | **SKIPPED**（16.1s） | round3 | 端口占用检测命中（前序用例 dev 清理窗口内）→ 按设计 skip |
| 7 | test_kernel_kill_and_restart_recovers | PASSED（10.0s） | round2a | — |
| 8 | test_bridge_restart_rebuilds_projection_from_ledger | **FAILED（稳定 2/2）** | round2a/2b | `DID NOT RAISE` @ `test_fault_injection.py:150`——见 ④ |
| 9 | test_gn004_chain_and_permission_probes | **FAILED** | round4 | 等「execution 终态」300s 超时（投影停 `executing`，GN-004 子会话真实执行 >300s）。**前置链全通**（受理/批准/派发均成立）——T8 的 target 域拒收红已不复现 |
| 10 | test_two_round_session_semantics | PASSED（14.1s） | round4 | — |
| 11-16 | test_i01 ~ test_i06（timing_injection ×6） | PASSED | round2a | 注入式，全绿 |

## ④ 失败 / skip 明细（共 9 + 2 + 1）

**modules 9 项**（逐条归因见 `modules_summary.md` §三；一句话版）：

| # | 项 | 定性 |
|---|---|---|
| F1 | blackbox healthz 契约字段（4 字段→实际 8 字段） | **预存在·已登记陈旧断言**（3 处档证）→ 建议收口批统一对齐 |
| F2 | timing SSE reconnect（fake 缺 `server` 属性） | C′（2026-10-10）引入 `self.server` 访问 vs 测试 fake 不同步；同函数防御风格不一致 → 待裁定 |
| F3-F5 | gn004_config ×3（核配置旧口径期待） | F20 E3 平齐后新形态（`read.*`/无 `**` 兜底/`bash.*`）vs 模块5 测试未同步 → 待裁定 |
| F6-F8 | gn004_permissions ×3（旧声明串/旧 bash 形） | 同 F3-F5（E3 已删 `write * deny`）→ 待裁定 |
| F9 | s3b_e2e 机械词「escalat」撞 `escalate_root` 注释 | E58 协同协议机制正名 vs 黑名单精度 → 待裁定 |

**integration 2 failed + 1 skipped + 1 未收口**：

- **bridge_restart 红（稳定 2/2）**：R17-B1 [γ]（2026-10-11）回落 keep-alive（`u0_http_bridge.py:1420-1434`：`_keepalive_enabled` 时升级 HTTP/1.1）后，已建立的 keep-alive 连接在 `shutdown()+server_close()`（daemon_threads 不 join）后仍被存活 handler 线程响应 → 测试「关闭后请求必被拒」原假设失效（`client.get` 复用旧连接得到 200）。归因 = **测试假设与产品 keep-alive 行为不同步**（同类于 F2/F3-F8）。处置方向（测试改用新连接断言 vs 产品 shutdown 主动关连接）**待人工裁定**。
- **gn004_chain 红**：终态等待 300s 超时（GN-004 子会话真实模型执行 >300s；环境/口径类，非产品劣化——前置链全通、dual 实证同类 GN-004 3min 可完成）。
- **coldstart ports skip**：设计行为（端口占用检测）——与 B7「空闲真跑」、T8「dev 在跑 skip」、2026-09-13「真跑 fail」并列，属条件性口径，非劣化。
- **dual 未收口**：330s 硬限截断（GN-004 实际 13:14:54 完成，超时点 13:14:24）——**产品链路正常，是本任务单轮硬限与 420s 用例等待窗的口径冲突**。

## ⑤ 日志路径清单（`D:\eureka_agent\test_reports\s45_t18\20261013\`）

| 文件 | 内容 |
|---|---|
| `modules_summary.md` | modules 批次表 + 总计 + 9 失败归因 |
| `modules_batch_1.txt` … `modules_batch_8.txt` | 各批命令原文 + 完整 pytest 输出（含失败 traceback） |
| `integration.txt` | round1 全量（330s 硬超时截断；卡点 dual）/ 超时输出 |
| `integration_round2_fault_timing.txt` | round2a：fault+timing = 7P+1F（55.3s） |
| `integration_round2b_fault_rerun.txt` | round2b：fault 复跑（稳定红复现，12.2s） |
| `integration_round3_coldstart.txt` | round3：coldstart = 2P+1S（67.1s） |
| `integration_round4_gn004_session.txt` | round4：gn004=1F（300s 超时）+ session=1P（317.8s） |
| `integration_timeout_snapshot.txt` | round1 超时即时快照（端口/进程） |
| `pre_run_env.txt` / `post_run_env.txt` / `post_run_round4_env.txt` | 运行前/中/后环境快照 |
| `run_modules_batches.py` / `run_integration.py` | 执行器械（可复算；硬超时内建） |

## ⑥ 阻断 / 不确定项（待人工裁定清单）

1. **测试资产同步批清单（合计 11 项：modules 9 + integration 1〔bridge_restart〕+ dual 归口说明 1）**——全部为「测试与产品/机制演进不同步」，**无产品劣化锚点**。其中 F1 已多处登记（建议收口批对齐）；F2-F9 + bridge_restart 的处置方向待裁定：
   - 建议方向 A（测试侧）：F1（契约字段集合改含新字段）、F2（fake 补 `server`）、F3-F8（按 E3 终态口径重写）、F9（黑名单精度/豁免）、bridge_restart（新连接断言）。
   - 建议方向 B（产品侧·仅 F2 候选）：`u0_http_bridge.py:2186` 改用前文已取的 `server` 变量（防御风格统一）。
2. **GN-004 真模型链耗时（环境/口径）**：单 GN-004 子会话 ≈3-5min；本任务 330s 单轮硬限下，`dual`（等待窗 420s）与 `gn004_chain`（等待窗 300s，实测未完成）无法收口/超时。**是否批准「integration 分轮或单轮豁免」以完成全量对账 = 待人工裁定**（本批未擅自扩窗）。
3. **遗留核子进程 PID 22872**（`opencode serve --port 8498`，创建 13:08:55）：round1 330s 超时强杀 pytest 所致（fixture teardown 未执行）。按任务指令「不杀任何进程」**未处理**——请人类/主线程裁决清理（另有执行前既有 PID 7312〔11:57〕/24348〔12:13〕，非本批产生，未触碰）。
4. **coldstart ports skip 机制细节**：16.1s call 时长 ≈ 全端口双栈探测超时累计——「端口占用检测命中」为最可能解释（前序 dev 清理窗口），未做补充实验（避免额外轮次）；如需要可单案复证。

## ⑦ 嵌套委派情况

**无**（本执行体未下派任何 subagent；全部测试亲跑）。

## 附：器械与合规自检

- 单次测试运行 ≤5min：modules 8 批最长 216.31s（进程）/60.05s（测试）；integration 5 轮均 ≤330s（含 1 次硬超时截断）✓
- 无界循环/无 deadline 挂跑：全部 subprocess 内建 timeout；无循环装置 ✓
- 不启动/停止/重启 dev/核/桥、不杀进程：零主动启停/零 kill；coldstart 用例自起自清（两次 dev 启动，终态端口全 free）✓
- 无窗：所有子进程 creationflags=0x08000000 ✓
- 失败/超时未修复（原始输出落盘）✓；关键归因均附磁盘证据（源码 file:line / 变更档 / 核 API 实况）✓
