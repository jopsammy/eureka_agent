# f24 · 可复用探针资产索引（reuse_index.md）

> **锚位**：f24 支线 ledger 面 · 叶工作包 **R-02** 交付物（[tasks.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/tasks.md) L3-R-02；批次 B0）。
> **定位**：盘点 `test_reports/**` 既有探针资产，逐条登记 {来源支线 / 路径 / 用途 / 触发方式 / 判据口径 / 可复用性评级 / 备注}；供 **f24 通道 B 触发路径（B-00 输入）+ 后续各支线复用（C-f24-5 / L-I6 复用而不重写）**。
> **上级契约**：[spec.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/spec.md) §五 产出 5、§二 L-I6；产出消费方 = 其余支线（f23 基座对齐；f25~f31 消费）。
> **与族手册关系**：`AGENTS.md §4.13` 所指族手册 [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) §一「既有探针资产（test_reports/，复用勿重写）」为**原始权威清单**（bb_* 早期族）；本索引**承接并扩展**（补齐 f13~f23 各族与换代资产），冲突时以手册 §一 原文为准。
> **生命周期**：滚动；新资产以**追加**方式登记（append-only，对齐 §四追加批）。

---

## 〇、盘点口径（覆盖边界声明）

**方法**：① `test_reports/` 全树一级枚举（1,116 项）；② 主要支线子目录递归枚举（`.py/.md/.mjs/.js`，排除 `__pycache__`）；③ **读脚本头**（docstring / usage / 常量）约 120 个代表性文件，用途与判据以 docstring 与命名推定；④ **未执行任何探针**（纯只读，列目录 + 读脚本头）。

**覆盖域**：`test_reports/**` 下的**探针脚本 / 装置 / 跑批器 / 共享库**（即「可被后续同类任务复用的行动载体」）。

**未覆盖（不逐条盘点）**：① 取证数据产物（`*.json`/`*.txt` 证据、`pack_*` 黑盒导出包、`start_dev_*`/`dev_*`/`kernel_*`/`bridge_*` 日志）；② `__pycache__`、`f21/e3/sandbox/node_modules`（第三方沙箱）；③ 前态快照归档内部逐文件（`f23/snapshots/**`、`f21/r9/**/presnap*`）；④ `.trae/documents/**/evidence/**` 案卷（f13 案卷经 f13 spec 台账引用，不在本索引范围）；⑤ `popper_backfill/`、`skill_cross_branch/` 内部逐件（仅列家族级）；⑥ 时间窗 = 截至 **2026-10-17**。

**评级口径（可复用性）**：
- **A** = 可直接复用（底座/参数化/低耦合，或几无环境依赖）；
- **B** = 需小改复用（硬编码端口、单实例形态、或需接 offset/自检改造）；
- **C** = 仅参考（一次性形态、强绑定当时世界线，或只作方法参照）；
- **D** = 归档（不建议复跑，仅作历史）。
- 列 **备注** 中带 **`f24-B ✔`** 标记者 = 建议供 f24 通道 B（B-00 触发路径清单 / B-01~B-05 组）优先复用。

**复用纪律（f24 复跑前置核对，写在最前）**：

1. **端口硬编码（最大整改点）**：多数旧探针硬编码 CDP `9333` / 核 `4096` / 桥 `8770` / api `23333`（单实例时代）——f24 复跑统一经 `lib/runtime_ports.py` + offset 口径（`§4.15`），或**固定在 offset 0 基线实例**复跑并在案登记（`instances/OFFSET_REGISTRY.md`）。
2. **装置禁可见窗**：复用前检查 spawn 子进程是否带 `windowsHide` / `CREATE_NO_WINDOW`（历史弹窗风暴前科）；f20/f21 后期批次多数已带。
3. **≤5min / deadline**：老探针窗口常为 150~300s；f24 复跑须按 `§4.16 v32` 拆片或核对单轮时限。
4. **启动前置**：全新 userData 须过 onboarding 处置（`lib/onboarding.py`）；渲染面活测前核 `ensureReady`、桥在守。
5. **不重写**（L-I6）：优先原样调度 + 参数化；新增仅补缺口并登记（入 §四追加批）。

---

## 一、通用底座与共享库（跨支线）

| 来源支线 | 路径（test_reports/ 相对） | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| F14d/SB8(E59) | `lib/runtime_ports.py` | 端口/落点自动发现：读 `runtime_ports*.json`（环境 `EUREKA_RUNTIME_PORTS_FILE`），谱 base+offset 回退 | `from lib import runtime_ports as _rp` | 解析出本实例实际端口/落点 | A | `f24-B ✔` 多开探针**必用底座** |
| SB8 w8 | `lib/onboarding.py` | 渲染面首启屏障处置 `ensure_onboarded()`（localStorage 置标 + reload） | import 调用 | reload 发生性（timeOrigin 变） | A | `f24-B ✔` 全新 userData 渲染面活测必过 |
| F21 W7-1 | `instances/OFFSET_REGISTRY.md` | 多开 offset 领用登记（计划面，append） | 阅读理解 / 追加行 | 与 `runtime_ports_dev-*.json` 事实面互核 | A | 运行期事实面优先 |
| F21/F20 | `runtime_ports*.json`（根级全谱） | 主进程落盘的运行期实际端口 | 直接读 | 实时监听口 | A | 核口漂移场景的唯一权威 |
| F16 | `f16_live/pw_probe/pw_lib.py` | playwright 连接/CDP 锁/trust 探针 JS | import | 连接+trust 摘要 | A | `f24-B ✔` 输入主轨底座 |
| F16 | `f16_live/pw_probe/pw_e2lib.py` | 人类输入原语：`type_into_textarea`/`press_enter`/`click_selector`/`wait_for`/`cdp_lock` | import | UI 事件链 | A | `f24-B ✔` trusted 输入主轨 |
| F16 | `f16_live/e1_cdp_lib.py` | CDP 连接 + `connect_page` + Tracing 通道 | import | 连接往返 | A | f17 已复用先例 |
| F21 R9 | `f21/r9/unified/u_lib.py` | 综合活测共享库：CDP 动态端点探针 + 可见窗口枚举器（ctypes）+ 资源采样 + 红绿断言 | import | 端口/进程/资源 | A- | `f24-B ✔` |
| F20 | `f20_live/wave/wlib.py` | 活测波次共享库：案卷记录器 / 红先证两跑 / 三方证据通道 / 桥上交 | import | I7 不成立即「当前不可判定」 | A- | `f24-B ✔` |

## 二、通道 B（MDLT）探针资产

### 2.1 早期 blackbox 族（2026-09-21/22；族手册 §一 原始登记地）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| blackbox 批 | `bb_fire_session_20260921.py` | 填框+Enter 发消息+分帧抓事件流行数 | python（dev 9333 在位） | 行数/计数 | B | `f24-B ✔` **注入母本**；手册收录 |
| blackbox 批 | `bb_verify_batch3_20260921.py` | 等就绪→点链面开面板→发消息→DOM/snapshot 双抓 | python | 双源计数 | B | 手册收录 |
| blackbox 批 | `bb_verify_fix2_20260921.py` | 渲染层修复必须数 DOM（getSnapshot 只证数据层） | python | DOM 行数 | B | 手册收录 |
| blackbox 批 | `bb_open_panel_20260921.py` | 导航+等挂载+开面板（不发消息，留人类体验） | python | 面板在位 | B | 手册收录 |
| blackbox 批 | `bb_evidence_20260921.py` | 双帧 3s 间隔取证落盘 JSON | python | 快照结构 | B | 手册收录 |
| blackbox 批 | `bb_frame_budget_measure_20260921.py` | snapshot 分项字节数测量（哨兵值底数） | python | 字节数 | B | 手册收录 |
| blackbox 批 | `bb_verify_batch4_green_20260921.py` / `bb_verify_batch4_stale_20260921.py` | 批4 裁剪层逐层定位 / 待裁决口径探针 | python | `#seq` 反查层级 / 双侧机判 | C | 手册收录 |
| blackbox 批 | `bb_verify_batch5_20260921.py` | 批5 事件流 v2 解批复验 | python | type 分布/状态带值/环空 ID | C | 手册收录 |
| blackbox 批 | `bb6_recon_20260922.py` / `bb6_recon2_20260922.py` | UI 结构勘察（title 按钮/会话条目/委派区锚点发现） | python | 锚点清单 | B | 手册收录 |
| blackbox 批 | `bb6_live{,2,3,4,5}_20260922.py` | UI 级四项活测（IDE 开关 diff / 会话序对账 / 委派区 / 子会话进出返回） | python | 三重判据/单调性 | B | 手册收录；**live5 为防御式终版（复跑首选）** |
| blackbox 批 | `bb_verify_wording*_20260922.py`（+json/png） | 文案修正复验 / 行级断言 / 截图基线 | python | DOM 行/截图 | C | 2026-09-22 |
| blackbox 批 | `bb_verify_eventflow_zh_20260922.py` | 事件流中文化复验 | python | DOM | C | — |
| blackbox 批 | `bb_chain_dom_probe.py` / `bb_page_state_quick.py` / `bb_n7_verify_probe.py` / `bb_live_verify_20260921.py` / `bb_symptom_round4_20260921.py` | 链面 DOM / 页面状态快查 / N7 复验 / 症状轮 | python | 各自 | C | — |
| blackbox 批 | `bb5_db_probe_20260921.py` / `bb5_schema_probe_20260921.py` | DB / schema 弹窗探查 | python | SQL 只读 | C | — |
| blackbox 批 | `bb_debug_*`（noise 家族 / phase1-4 / tile 候选 / peak_freeze / glow / page_census / arm_recorder / frames_capture） | 调试批器械（噪音/冻结/瓦片等专项） | python | 各自 | D | 一次性；不宜作 f24 基线 |

### 2.2 f13-infra-sweep 族（f13；覆盖矩阵 189 格 + case1~67 的通道 B 承载）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| f13 B0 | `f13_run_suite.py` | 基线复跑 runner（vitest `--project main` / 模块目录；python→pnpm 纪律） | `python f13_run_suite.py vitest --project main` | 尾部摘要/数字链 | B | 通道 A 参考 |
| f13 B0 | `f13_run_integration.py` | pytest `tests/integration` 基线复跑（落盘避管道吞输出） | python | exit/末 30 行 | B | L3 层 |
| f13 B2 | `f13_b2_batch_run.py` | renderer-browser 逐文件分批对账（0 passed 挂死处置） | python | 数字累加对账 | B | 单文件独立进程口径 |
| f13 B3 | `f13_b3_lib.py` | B3 共享：CDP 注入母本 / 核 4096 会话定位（t0 差分）/ 完成等待 | import | 时间窗差分 | A- | `f24-B ✔` **注入基座** |
| f13 B3 | `f13_b3_case1..14_*.py`（+`_v3` 复验 + `d3a_reverify`/`recheck`/`recon`） | CS 语义案例：todo / 多轮 / 工具 / 组合 / GN-004 / 历史召回 / 三方 diff / 导出 / 黄金路径 / 长会话 / edit / applypatch / webfetch | `python f13_b3_caseX_v3.py run1\|run2` | 八类判据 | B | `f24-B ✔` 黄金路径与工具面 |
| f13 B4 | `f13_b4_lib.py` | B4 共享：U1 / 账本 / 核日志 / 核 DB 四源差分 + 目录指纹 + 治理上交与 reply | import | 四源差分 | A- | `f24-B ✔` 治理链 |
| f13 B4 | `f13_b4b_lib.py` | B4 案组B 器械：治理信封 submit/reply、桥接 prompt 通路 `fire_prompt_bridge`、active eureka 会话 | import | OB-8 注入纪律 | A- | `f24-B ✔` |
| f13 B4 | `f13_b4_case15..24_*.py`（+recalc/recheck/`f13_b4b_redline_final.py`） | 治理链案例：public 清单 / 锚点 / 4c4d / ask / approve / 三型 / reject / Homura / GN-004 / Geass | python | 判据八类 | B | `f24-B ✔` |
| f13 B5 | `f13_b5_lib.py` | B5 共享：核日志 ask 抓取 / 核 permission reply / 委派三方对账（核∪DB∪DOM）/ 委派区 DOM | import | 差分口径 | A- | `f24-B ✔` 委派/并发 |
| f13 B5 | `f13_b5c_lib.py` | B5c 共享：直投 / v3 reload / `brg_create_session` / `dexie_sub_count` / `fire_prompt_async` / `marker_hit` | import | — | A- | `f24-B ✔` |
| f13 B5 | `f13_b5_case25..37_*.py` + `f13_b5_d_b5_1_probe_*`（~30 支）+ `f13_b5_redline*.py` | 委派 / 并发 / 滚动修复案（含 D-B5-1 器械假红案） | python | 三方对账 | B | 器械自检纪律来源案卷之一 |
| f13 B6 | `f13_b6_lib.py` | B6 共享：IDE 面板五区锚点全谱 / `panel_snap`/`toast_snap`/`save` | import | 锚点命中 | A- | `f24-B ✔` IDE 面 |
| f13 B6 | `f13_b6a_lib.py` | B6α 故障注入共享：杀核/杀桥（端口 owner 精确圈杀）/ 规程复起 / 三方幂等对账 / 活性三态 | import | 恢复全绿自检 | A- | `f24-B ✔` L5 故障注入 |
| f13 B6 | `f13_b6_case38..44_*.py` / `f13_b6c_case45..49_*.py` / `f13_b6a_case50..55*.py` | IDE 呈现 / CS-18 / 故障注入案例 | python | 结构/计数 | B | — |
| f13 B6 | `f13_b6ef_*.py`（editor / monaco / nav / restart_convergence / busy / unlock_window 等） | 编辑器 / 终端 / 忙态 / 解锁窗口采样 | python | 专项 | C+ | — |
| f13 B7 | `f13_b7_lib.py` + `f13_b7_case56..67_*.py` + `casegroupC_diffattr`/`closeout` | X-1~X-8 组合与边缘案（治理×委派 / 黑盒×故障 等） | python | 八类判据 | B | `f24-B ✔` 边缘组 |
| f13 B8(D1) | `f13_b8_d1_*.py`（env_doctor / face2~5 / k2c_probe / migrate / step6 / summary / dk_probe） | D1 登记与对账批：K2C 逐条归因 / 环境医生 / 数据面 | python | 对账/K2C | B | `f24-B ✔` 幂等对账 |
| f13 T9-A | `f13_t9a4_mdlt.py`（+`f13_t9a4_run/wait.py`） | lazyWithReload MDLT（CDP Fetch 拦截 fail-once/always） | python | reload 生效自检 | B | — |
| f13 T9-H | `f13_t9h_probe.py` / `f13_t9h_b1_run.py` / `f13_t9h_b2_load.py`（+归因脚本） | 桥守护：kill 桥→guardian 自愈闭环 / 洪峰压测 | `python f13_t9h_b1_run.py --phase main` | 窗口化 15s / 120s | B | `f24-B ✔` 桥类故障 |
| f13 T9-I | `f13_t9i_probe_structure.py` / `f13_t9i_*.py` / `f13_t9i2_runner.py` | 桥消息结构探明 / E18 投影层同物归并 | python / runner `<label>` | 结构 shape | B | — |
| f13 T9-J | `f13_t9j_bridge_probe.py` / `f13_t9j_db_probe.py` / `f13_t9j_dom_probe{,2..8}.py` + `f13_t9j_e21_runner.py`（+`t9j3` jsdom runner / `t9j4` dist 指纹） | 自指帧 / 左栏渲染×DB 对账 / 投影批 | python | 结构/等值 | B | 器械纪律：python→pnpm 包装 |
| f13 T9-K | `f13_t9k_live_b1.py` + `f13_t9k_pytest_runner.py` / `f13_t9k_vitest_runner.py` / `f13_t9k_schema_selfcheck.py` | E22 advisory 真链路三类呈现 + 域内套件 | python | `data-submission-kind` 三类 | B | `f24-B ✔` 治理链 |
| f13 T9-M | `f13_t9m_runner.py` / `f13_t9mdlt_*`（launch_dev / dist_build / dist_fingerprint / e18 家族 / e19 家族 / e21 家族） | 统一 MDLT 批：E18 子会话视图 / E19 委派区 / E21 投影 / skill 分支 | python | 案卷 JSON | B | `f24-B ✔`（e18/e19 触发路径） |
| f13 T9-N | `f13_t9n_*`（e23 banner / e25 文件链接 / e26 呈现 / e27 模型工具链 / e28 补发 / e29a·e29b 导出 / e30 五腿一致性 / n6b·n6c·n6d 导出真值） | 渲染 / 导出 / 工具链 / 名一致性族 | python（部分带 phase 参数） | 逐环机判 | B+ | `f24-B ✔` 黄金路径+导出对账 |
| f13 T9-OB | `f13_t9ob28_recon.py` / `f13_t9ob28_r3.py` / `readout` | OB-28 树回缩 / 非预期 watcher 勘察 | python | 变因对照 | C | — |
| f13 T9-P | `f13_t9p1_run.py`（+profile） | 统一命令执行器（`pnpm.cmd exec <args>` 包装） | `python f13_t9p1_run.py <cwd> <args...>` | 原样输出/exit | B | 通用 runner |
| f13 T7.5/D | `t75_d4_live_probe.py` / `t75_d5_livetest.py` / `f13_d9_*.py` | 域外信封拒收 / 滚轮回看分页 / 旗标前置勘察 | python | 结构/行为 | B | — |
| f13 D 批 | `f13_d4b_live.py` / `f13_d4b_regress.py` / `f13_d8_allow.py` / `f13_e31_live.py` | 修复复验：badge 消散 / todowrite 放行 / promptSubmit 三值（Fetch 401 注入） | python | 窗口化 | B | — |
| f13 B1 | `f13_b1_redproof.py` | 三格对抗验证（红先证两跑制） | python | 期望 AssertionError→绿 | B+ | f24 红先证范式参照 |
| f13 T0 | `f13_evidence_selfcheck.py` | 六类证据通道自检采集 | python | 通道连通 | B | 取证底座 |
| f13 T0 | `f13_kernel_ensure.py`（+`_kernel_ensure.js`） | 经 CDP 9333 → `window.api.kernel.ensureReady()` 起核 | python | 核健康 | A- | `f24-B ✔` 核拉起 |
| f13 基建 | `f13_ab_inline.py` / `f13_dump_transform.py` / `f13_guard_verify.txt` | A/B 实验 / 转换器探查 | python | 回归 | C | — |
| f13 诊断 | `f13_diag_*.txt` / `f13_*_stdout.log` 等 | 诊断输出归档 | — | — | D | 非探针（证据） |

### 2.3 f16_live（渲染面活测 + playwright 轨；§B-增补5 工艺来源）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| F16 E1 | `f16_live/e1_tracing_frames.py` / `e1_screencast.py` / `e1_refreshrate.py` / `e1_observer_effect.py` / `e1_perception_window.py` | 送显帧真值（presented frame）/ 录屏 / 刷新率（120Hz 标定）/ 观测者效应量化 | python | 帧率/带宽/节律差 | A- | `f24-B ✔` 渲染判据底座 |
| F16 E1/E3/E6 | `f16_live/e1_i7_selfcheck.py` / `e1_i8_redgreen.py` / `e3_i7_selfcheck.py` / `e3_i8_redgreen.py` / `e6_i8_redgreen.md` | 器械自检 + 红先证两跑制**模板** | python | 发生性+红绿 | A- | `f24-B ✔` 纪律样板 |
| F16 E2 | `f16_live/e2_human_input.py` / `e2_send_message_ui.py` / `e2_base_selftest.py` / `e2_recon.py` / `e2_probe_{anchor,db,runtime,state}.py` | 人类输入模拟 / 发送 / 勘察 / 状态探针 | python | UI 事件链 | B | — |
| F16 E2 | `f16_live/e2_replay_{delegation_click,expand_collapse,stop_button,subview_enter_return}.py` + `e2_pw_replay_*`（playwright 主轨同名 4 件） | 人类路径复现脚本库（JS/CDP 轨 + playwright 主轨双轨） | python | 行为链 | B+ | `f24-B ✔` |
| F16 E3 | `f16_live/e3_lock.py` / `e3_onscreen_criterion.py` / `e3_render_probes.py` / `e3_et_crossframe_probe.py` | 锁检测 / 上屏判据 / 渲染探针 / 跨帧 | python | — | B | — |
| F16 E5 | `f16_live/e5_case_{dead_button,duplicate,empty_session,fracture,swallowed}.py` + `e5_case_lib.py` + `e5_final_check.py` | 对抗用例集（缺陷注入 5 类） | python caseX | 红绿对照 | B+ | `f24-B ✔` 对抗用例 |
| F16 E6 | `f16_live/e6_realpkg_replay.mjs` | 真包回放 | node | 行为 | C+ | — |
| F16 | `f16_live/e4_*`（calibration_design / credibility_criteria / redfirst_proof 等 .md） | 可信度判据文档 | — | — | D | 非探针（文档） |
| F16 | `f16_live/craft/*.md` | craft 候选报告 | — | — | D | 非探针 |

### 2.4 f17（送显真值化 + 兜底对抗；连续测量族）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| F17 R1 | `f17_r1/f17_r1_run_arm.py`（+trace/seq/diag/verdict/redfirst + `pack_*` 导出包） | 送显真值化 A/B 复测（T4′ 事件级送显 / jank ratio / 8.33ms 刷新预算 / longtask） | python | 分位/占比 | B+ | `f24-B ✔` 渲染性能判据（基座=e51b） |
| F17 R2 | `f17_r2/f17_r2_jank.py` / `f17_r2_pair.py` / `f17_r2_segc.py` | jank 分段 / 配对比较 / 分段定序 | python | — | B | — |
| F17 R3 | `f17_r3/f17_r3_run_arm.py` / `f17_r3_detector.py`（X 臂 kill 注入自管桥 8775 / Y 臂翻涌） | 兜底对抗注入 | python | 收敛/悬挂 | B | 复用注意：自管桥端口 8775，零触共享桥 |
| F17 R4 | `f17_r4/f17_r4_vitest_runner.py` + `f17_r4/c/*`（run_arm/analyze/i7check） | 回归跑批 / 修复复验 | python | — | B | — |
| F17 R5 | `f17_r5/f17_r5_run_arm.py` + `probe_{adapter_stream,event_location,ownership,path}.py` + `xr6_bridge_proxy.py` + `run_*` runners | xterm 事件归属 / 桥代理 | python | — | B+ | — |
| F17 U1 | `f17_u1/f17_u1_run_arm.py` / `monitor` / `offline` / `hotpatch_sse`（+analyze） | SSE 热补丁 / 离线复算 | python | — | C+ | — |
| F17 E3 | `f17_e3/f17_e3_recompute.py`（+out.json/_tables.md） | spawnLatency「慢」根因分段定谳复算（黑盒源码逐字对齐口径） | python | p50/p95 分位对账 | B+ | `f24-B ✔` 分位对账样例 |

### 2.5 f19（委派状态 + 嵌套 + 环境安全；§B-增补8 来源）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| F19 | `f19_live/f19_case1..4_*.py` + `e8nest` 线 | 委派四案例：假失败 / 悬置 delegating / 重复渲染 / 空会话 | python | 三值 + 核态覆盖 | B+ | `f24-B ✔` |
| F19 E1 | `f19_live/e1_live_green_construct.py` | 重启回灌 → 第三态观测构造 | python | S1~S6 器械自检 | B | — |
| F19 E2~E9 | `f19_live/e2_r2_ablation_runner.py` / `e3_run_vitest.py` / `e4_vitest_runner.py` / `e5_typecheck_runner.py` | 消融 / vitest / typecheck runner | python | — | B | — |
| F19 E8 | `f19_live/e8nest_construct.py`（+diag/supp/faces） | 深度 2 嵌套委派构造（主→L1→L2 needle 链） | python | parentID 链/needle | B+ | `f24-B ✔` 嵌套委派 |
| F19 E6b/E6c | `f19_live/e6b_*`（instance/window/spectrum/freshness/f17alive）/ `e6c_*`（dom_scope/frames/ta/dedup/blocks） | 实例 / 窗口 / 配置谱 / DOM 域 / 终端 tab | python | — | B | — |
| F19 E9 | `f19_live/e9_*`（nest live / panel / sidebar / quick_store） / `e9r3*`（db deep / o3 red runner / selfcheck） / `e9r4b_*` | 嵌套现场批 / 深查批 / 复验批 | python | — | C+ | — |

### 2.6 f20_live（停止链 + 渲染 + 桥故障；wave × rt × env）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| F20 | `f20_live/wave/w1_*.py`~`w8_*.py`（l1 cascade / l2 failclose / l3 govstop / l3b redo / l4 taskstop / l5 abortpersist / terminal shortcircuit / SSE watch / preflight / e2e） | **停止语义全谱**（L1~L5 级联） | python | 状态机/持久化 | B+ | `f24-B ✔` 停止/故障 |
| F20 | `f20_live/wave/f20_b3_*`（桥 RTT/分解/红先证） / `f20_seg_*`（分段归因） / `f20_o9_*`（判别） / `f20_frames_dump.py` | 归因探针（桥/分段/渲染帧） | python | 分位/计数 | B | — |
| F20 | `f20_live/wave/w6_p1p2*.py`（多轮迭代） / `wdiag1..25.py` / `wcleanup.py` / `wrestore_model.py` | 归因链 / 清理 / 模型还原 | python | — | C | 按需查 |
| F20 | `f20_live/rt/w3/run_w3.py` | **离线全量验收跑批器**（main/renderer/renderer-browser/typecheck 分片；deadline ≤290s） | `python run_w3.py <tag> <project> [filters]` | 数字链 | A- | `f24-B ✔` 通道 A 跑批器 |
| F20 | `f20_live/rt/w3b/*`（run_w3b / stack_probe / start_new_stack / stop_old_stack / load_verify） | 双栈切换 / 桥对比 | python | — | B | 多开纪律前史 |
| F20 | `f20_live/rt/w3_live/*`（census_chat / db_mapping / db_timing / dom_census / kernel_pull） | 现场普查 | python | — | B | — |
| F20 | `f20_live/rt/{b3,b4,base,base2}/*`（w_childdeleg / w_falsify） | 证伪批 | python | — | C+ | — |
| F20 | `f20_live/b6/w4prime/`（wp_run / w4prime_lib / boot / STRESS / CORE） | 场景构造器（E1~E4 类型 / n-busy / n-flood / depth） | `python wp_run.py --kind E2 --n-busy 6` | 场景波形 | B | 压力场景生成 |
| F20 | `f20_live/b6/w4b|w4c|w4d/*`（busypoll / idle_probe / sse_watch / census / probe_abort / delay） | 桥/SSE 观测 | python | — | B | — |
| F20 | `f20_live/b6/b8/run_b8.py`（+redfirst.md） | 收敛压缩批 runner（green/red/affected/tsgo） | `python run_b8.py green` | 数字链 | B | — |
| F20 | `f20_live/b6/{b6_1,b6_2,b6_3}*`（本地化 / 侧效重叠 / 劣化分析） | 分析脚本 | python | — | C | — |
| F20 | `f20_live/env/f20_env_watch.py` | 环境健康 + 静默监视（READY/TIMEOUT，60s 行；ENV_OK 四口） | python | env_ok ∧ 双流静默 | B+ | 多开协调辅助 |
| F20 | `f20_live/env/{f20_kernel_up,f20_env_rebuild,f20_ledger_repair,f20_nowin_selfcheck,f20_geom_probe,f20_cleanup_redfirst}.py` | 环境运维批 | python | — | B | 无窗自检可复用 |
| F20 | `f20_live/l3/l3_probe.py` / `f20_live/r1/probe_ui_*.py` | L3 探针 / UI 控制台 | python | — | C+ | — |
| F20 | `f20_live/{r1_abort_replay,fi2_v2,scratch_*}.py` | 中止回放 / 暂存探针 | python | — | C | — |

### 2.7 f21（收口活测族 + R8~R18 修复批 + W10 多开；量最大）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| F21 收口 | `f21/live/**`（b1 / b2 / b2final / b2retest / b2fix / d1live / dbfix / apifix / fix_k1 / r3 / r4seed / r5 / rverify / rverifyB） | 收口活测族（各面验证与返工） | python（各批自含 runner） | 案卷 JSON | B | `f24-B ✔` 其中 rverify 系 |
| F21 rverifyB | `f21/live/rverifyB/rb_common.py` + `r1b_inject.py` / `r1b_case.py` / `r1b_poll.py` | **多终端标签页 obs⑩ 端到端**（trusted 键入、两次独立 bash 调用、逐 tab buffer、最大化幂等、红先证） | python 分阶段 | 逐环机判 + 自检 5 项 | A- | `f24-B ✔` 最新范式强复用 |
| F21 R9 | `f21/r9/unified/u_lib.py` + `f21/r9/unified_w3/*`（phase0~2 / diag / fix） | 综合活测（badge/gate/blackbox/panel/store/terminal tabs + 窗口枚举 + 资源采样） | import + phase 脚本 | 红绿断言 | A- | `f24-B ✔` |
| F21 R9 | `f21/r9/console/`（`audit_spawn_r96.py` 全仓调用点扫描 / `browser_trap.py` Chrome 历史增量 / `t5_*`/`t6*` 系列 / `apply|restore_nofw_r96.py` / `baseline_refresh*`） | 弹窗全歼（调用点目录 + 历史增量取证 + 无窗修复验证） | python | 增量=0 / 进程计数 | B+ | 装置无窗纪律来源 |
| F21 R9 | `f21/r9/{inv,fixf,si_cfg,sidecar,badge,gatepos,redcopy,blackbox-id,health_snapshot}/**` | 各面修复探针批（注入-观测-SSE 对比 / 自迭代配置 / 侧车刷新等） | python | — | B- | 按需查 |
| F21 R10 | `f21/r10/w10_3/scripts/*`（`turn_probe` / `port_owner_check` / `kill_tree` / `launch_instance` / `wait_ready` / `snapshot` / `ps_tree`） | **多开运行底座**（浅隔离实例起停 + 端口 owner 对账） | python | 端口 owner / 就绪 | A- | `f24-B ✔` 多开 |
| F21 R10 | `f21/r10/w10_5/scripts/*`（`probe_backlog_saturation` / `probe_client_diff` / `counterfactual` / `demo_bridge_counters`） | 桥 backlog 饱和 / 客户端分型 / 反事实 | python | 拒连分型/计数 | B+ | `f24-B ✔` 桥容量类 |
| F21 R10 | `f21/r10/w10_1/scripts/*`（`measure_220` / `snapshot` / `summarize_snaps`） | 资源预算测量（N 实例内存） | python | ≤N 预算 | B | — |
| F21 R10 | `f21/r10/ps_burst_guard.py` | 蓝窗风暴应急看护闸（SW_HIDE，窄签名） | `pythonw` | 隐藏事件=证据 | C | **仅兜底**；不替代源侧无窗旗标 |
| F21 R10 | `f21/r10/{w1..w9}/{m1..m4}/**`（含 `m1_spawn_dev300` / `m3_c` / `m4_c` live / `w2_render` / `w3_terminal` / `w5_search` / `w6_delegation` / `w7_1` / `w8_bridge`） | 修复 / 复验批次（渲染/终端/搜索/委派/桥/模型） | python | — | B- | 按需查 |
| F21 R15 | `f21/r15/m3/{m3_lib,m3_run,m3_view,m3_redproof}.py` + `MECHANISM.md` + `out/redproof.json` | **MDLT-RC 渲染正确性对账**（核 DB→store→DOM 三层 × 六族断言 + 自检 5 项 + 窗口化 + 归因三分；红先证基线在案） | `python m3_run.py --tag main --enter-cherry <sid> --expect-kernel <kid>` | 逐层对账/六族 | A | `f24-B ✔` **最强复用**（机制正本+基线） |
| F21 R15 | `f21/r15/{m1,m2,m4,m5,v,b1,r}/**`（REPORT.md + 脚本） | 调查批次（真实缺陷 / 实现证据 / 冷开 / 需求） | python | — | B | m3 的前置调查 |
| F21 R15 | `f21/r15/r/run_r15r.py` | 全量回归跑批器（cherry main/renderer/browser + m8 + tsgo；≤290s） | `python run_r15r.py cherry <project> <out>` | 数字链 | A- | `f24-B ✔` |
| F21 R8 | `f21/r8/{impl,demo,demo2}/**`（f1/f2/watcher-path/badge + demo_lib / pa_demo 等） | 修复批与演示（含 r8-5 size_eval 留痕） | python | — | C+ | — |
| F21 R11~R17 | `f21/r11`~`f21/r17/**`（probe/dexie / perf/u6 / dom/live / 性能 L3 / 内核窗口与工具矩阵 / v1-v3·d1-d5·j1·k 批） | 修复族探针 | python | — | B- | 按需查 |
| F21 试用 | `f21/trial/{spawn_trial,ensure_kernel,verify_trial,baseline_prep}.py` | 自迭代实例试用（9433/5273 offset 形态） | python | — | B | — |
| F21 通道A | `f21/b1` / `f21/e1`~`f21/e5` / `f21/d1fix` | 修复批证据（vitest/tsgo 输出文本） | — | — | C | 证据非探针 |

### 2.8 f23（AC 迁移验证；W0 已闭合）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| f23 E4 | `f23/live/scripts/g1b.py` | GN-004 审查行为 + **识破假闭合**（对抗） | `python -u .../g1b.py` | 名册机判 | B+ | `f24-B ✔` 假闭合对抗 |
| f23 E4 | `f23/live/scripts/g23_batch.py` / `r23_batch.py` / `gts_matrix.py` | Geass 越界 + Homura 无下发不写 / 检查点秩序 + 集群调度 / **治理 subagent 拉起矩阵** | python -u | 机判 | B+ | `f24-B ✔` |
| f23 E4 | `f23/live/scripts/{r1_ctl,r1_exp,r1_probe,r1_probe2,r23_ctl}.py` | 对照组 / 实验（无挂载 RED 材料） | python | 红材料 | B | — |
| f23 E4 | `f23/live/scripts/{v1_probe,v2_probe,v3_probe,v3_inject,s12_batch,q_probe,q_diag,ctl_path_test,fix_env}.py` | skill 清单复述 / 点名召回（笔误对抗）/ 版本特征装载 / question 链 | python | 名单机判 | B | — |
| f23 E5b3 | `f23/live/e5b3/mdlt_question_chain.py`（+`wake_timing_probe.py` + REPORT） | **核原生 question 全链可达**（SSE question.asked → parts callID 等值 → 新桥 reply/reject；旧桥红对照） | python（核直连 API 级） | 逐环机判 + 红参照 | A- | `f24-B ✔` 治理 question 链最新 |
| f23 | `f23/snapshots/**`（closure_pre / E3_pre / E5c_pre / V7*-pre / L-A_pre + MANIFEST） | **前态快照对照物**（非探针） | 读取比对 | 差异比较 | B | 红先证对照物；随支线演进可能失效 |
| f23 E5b3 | `f23/live/e5b3_ab_tmp` / `e5b3_baseline_check` / `e5b3_pyi_proposed` | E5b-3 批工作目录 | — | — | C | 工作态 |

## 三、环境与实例运维器械（起停/端口/进程）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| DK 批 | `_dev_relaunch.py` | detached 起 dev（DETACHED_PROCESS + NEW_PROCESS_GROUP） | `python _dev_relaunch.py` | pid + 日志 | A- | `f24-B ✔` 起 dev 范例 |
| f13 T9 | `f13_t9mdlt_launch_dev.py` | `start_dev.py` 包装启动（pid JSON 落盘） | python | — | B+ | — |
| E51b | `e51b_live/{e51b_launch_dev,e51b_wait_ports,e51b_shutdown_own}.py` | 起 dev / 等端口 / **只停自起组件** | python | 端口就绪 | B+ | 环境安全纪律来源 |
| F20 | `f20_live/env/f20_kernel_up.py` | 核拉起 | python | healthy | B | — |
| F21 trial | `f21/trial/{ensure_kernel,spawn_trial}.py` | 核/实例拉起 | python | — | B | — |
| SB8 | `sb8_l3_e2e/start_dev_proc.py` + `cdp_eval.mjs` | 实例启动 + CDP eval（node helper） | python / node | — | B+ | — |
| F14d | `start_dev_fix_selftest.py` | start_dev 弹窗修复自检（J1~J3 零子进程/无窗） | python | 进程增量=0 | B | — |
| F14 | `dev_slow_probe.py` | dev 启动慢速归因（毫秒时间戳代理） | python | 逐行时间戳 | C+ | — |
| 早期 | `_bringup_geom.js` / `_bringup_timeline.js` / `_chain_probe.js` / `_kernel_ensure.js` / `_probe_expr.js` | bringup / CDP 小工具 | node | — | C | 被 f13_kernel_ensure 复用 |
| F21 R10 | `runtime_ports_dev-*.json` + `instances/dev-*/` | 实例运行期事实面 | 读取 | 与登记表互核 | A | 事实面优先 |

## 四、早期支线与基建器械（F7~F14 / T14~T18 / SB8 / E5x）

| 来源支线 | 路径 | 用途 | 触发方式 | 判据口径 | 评级 | 备注 |
|---|---|---|---|---|---|---|
| F7 B-1 | `f7_baseline_20260911/verify_table.py`（+baseline_table） | 基线表复算（分位数 type-7 口径） | python | 数字对账 | B | watcher 基线 |
| F7 G-6b | `f7_b6_20260912/run_g0g5.py` / `verify_b6.py` | G0~G5 断言集编排 / 红绿总表复算 | python | EXIT 对账 | B | — |
| F7 G-7a | `f7_g7a_20260913/run_g7a.py` + `run_gn004fix{,2,3}.py` + `scan_applog.py` | G7a 回归 / GN-004 修复复跑 | python | codes 统计 | C+ | — |
| F7 压测 | `f7_stress_20260912/**`（fault_injection 脚本 / storm / gating / mirror / pathological） | watcher 压力与故障注入（含孤儿平台诊断） | python/报告 | JSON 对照 | C+ | 历史参考 |
| T14/T15/G7a/f8O4 | `frontend_gate_*/run_gate.py` + `summary.json` + 三测输出 | 前端三重闸门历史证据 | python | 三测全绿 | B+ | 与 s0402 路线衔接 |
| T14/T8 | `t14_batch3_renderer/*.txt` / `t8_recon/*.txt` | 复跑产物（非探针） | — | — | C | 证据 |
| SB8 L3 | `sb8_l3_e2e/e2e_probe.py` | **双实例端到端**（`snapshots\|aliveness\|portmatrix\|chat\|delegation\|killB\|recheck` 子命令） | `python e2e_probe.py <子命令>` | 端口/SSE/netstat + I7 | A- | `f24-B ✔` 多开 + 故障（killB） |
| SB8 L3 | `sb8_l3/crosstalk_probe.py` / `live_addressing_probe.py` | 跨实例串扰 / 寻址不串 | python | instanceTag/端口 | B+ | `f24-B ✔` |
| SB8 L1 | `sb8_l1/redgreen_dataroots.py` / `sb8_l1_e59_f1/{probe_batch3_d4,probe_batch4,probe_u4}.py` | 数据落点红绿 / 桥 host 探针 | python | — | B | — |
| E51b | `e51b_live/e51b_run_arm.py`（+`e51b2_run_arm.py` + sequence + `e51c_rerun*`） | 双臂对照 / 长会话（onboarding 处置来源；f17 R1 基座） | `python e51b_run_arm.py --arm A --run 1 --tag A1` | 轮级 longTask/时序 | B+ | 预算耗尽史在案 |
| E51 分析 | `e51b_analysis_20261003/*recompute*.py` | 被动复算 | python | — | C+ | — |
| E57 | `e57_tree_consistency.py` / `e57_read_runtime_tree.py` | 导出 tree vs 运行时树逐节点一致性（五字段） | python | 节点一致 | B | 对账样例 |
| E51 | `e51_blackbox_cross.py` / `e51_scan_keys.py` | 导出包横向对比 / 键扫描 | python | — | C+ | — |
| OOM 批 | `oom_watch_20260913/*`（cdp_heapsnapshot / alloc_probe / eval / gc / ipc / tree / probe / `win_memmap.py`） | OOM 归因（堆快照/分配剖析） | python | 堆分析 | B- | 内存故障参考 |
| OOM 批 | `oom_watch_20260914/*`（cdp_cpu_probe / metrics / mutation / native + js_* + `proc_mem_sampler.py` + green_verify） | CPU / 渲染率采样 | python/js | 采样 | B- | — |
| U4b | `u4b_batch1/batch1_controller.py`（red/green/ablate_lock/ablate_restart/brain_split/sidecar） | **桥生命周期受控控制器**（不启 dev；真桥真核真请求） | `python batch1_controller.py <scenario>` | raw JSON 断言 | B+ | `f24-B ✔` 桥类 |
| U4b | `u4b_batch2/3/4/*` + `u4b_probe_20261003/*` | 桥探针 / UI 探针 | python | — | B- | — |
| S4.5 T18 | `s45_t18/20261013/{run_integration.py,run_modules_batches.py}` | T18 回归总对账跑批（integration 四轮 + modules 8 批） | python | 数字链 | A- | `f24-B ✔` 收口跑批先例 |
| GN-004 批 | `gn004_fix2_verify.py` / `gn004_batch34_recalc.py` / `gn004_*probe*.py` | 审查复跑器 / 复算 / 探针 | python | — | C+ | — |
| F12+ | `popper_backfill/**`（method_mapping / proposal_notes / smoke / reviews） | popper-sword 回填资料 | — | — | C | 非探针（分析资产） |
| F12+ | `skill_cross_branch/**`（trigger / rolewalk / smoke / stress / traces / dist_repro） | 跨支线协同 skill 压测资产 | 多形态 | — | C+ | skill 验证用 |

## 五、f24 通道 B 触发路径映射建议（供 B-00 清单与 B-01~B-05 执行）

> 对应 spec §6.3 五组；「首选」= 直取资产，「备份/补充」= 缺口补充或次优路径。B-00（通道 B runbook）应以此表为输入，逐条落「触发命令 + 机判判据 + 陷阱规避」。

| f24-B 组 | 建议触发路径（首选） | 备份 / 补充 |
|---|---|---|
| **B-01 黄金路径**（CS-01/02/03/19） | `bb_fire_session` 注入母本 + `f13_b3_lib` → `f13_b3_case1/2/3/9_v3`（todo/多轮/工具/黄金）→ `f13_t9n_e29a/e29b`（导出对账）→ `f21/r15/m3`（六族渲染对账） | `e51b_run_arm`（长会话）；`f23/live/e5b3`（核直连兜底） |
| **B-02 治理链**（CS-04~11） | `f13_b4b_lib.fire_prompt_bridge` + `f13_b4_case18/19/21/22/23/24`（ask/approve/reject/Homura/GN-004/Geass）→ `f13_t9k_live_b1`（E22 三类呈现）→ `f13_t9n_e27`（模型工具链）→ `f23 g1b/g23/r23`（对抗） | `f13_b7_case56`（治理×委派）；`f13_d8_allow`（放行面） |
| **B-03 并发/委派**（CS-12~16 + 19-a） | `f13_b5_lib` 三方对账 + `f13_b5_case25/33/34` → `f19_live/e8nest_construct`（嵌套）→ `f13_t9n_e28`（补发）→ `f21/live/rverifyB`（多 tab 连续调用） | `f20 rt/w3_live`（多会话并发现场）；`f13_b5_case35..37` |
| **B-04 故障/破坏**（CS-18 + 注入 + 对账） | `f13_b6a_case50/51/52/53`（杀核/杀桥）→ `f13_t9h_b1_run`（guardian 自愈）→ `f17_r3` X 臂（kill 注入）→ `f20 wave w1~w8`（停止链）→ `sb8_l3_e2e killB` | `f21/r10/w10_5`（backlog 饱和）；`f13_b8_d1`（K2C 幂等对账）；`u4b_batch1`（桥生命周期） |
| **B-05 边缘/组合**（X-1~8 + 深度/长会话/大文件/风暴/账本） | `f13_b7_case56~67`（组合/边缘）→ `f13_t9ob28`（树/watcher）→ `f17_r2`（jank 分段）→ `f13_b6_case40`（断链降级）→ `f13_e31_live`（三值真值） | `f13_b3_case10`（长会话）；`f7_stress`（历史压力）；`f19_live/f19_case*` |
| **全局复跑 B-07**（分片 ≤5min/片） | `f20_live/rt/w3/run_w3.py` + `f21/r15/r/run_r15r.py`（通道 A 数字链）+ `s45_t18` 两 runner（收口先例）+ 通道 B 各组触发路径分片 | `f13_run_suite.py` / `f13_run_integration.py`（L0~L3 基线） |

**映射纪律**：① 触发路径**优先复用**（L-I6），新增仅补缺口并登记；② 每条落地须附**器械自检**（观测量发生性）+ **红先证**（两跑制）；③ 多开场景按 `§4.15` offset 领用，探针端口经 `lib/runtime_ports.py` 换算。

---

## 五之二、M-05 复用说明与引用段（定稿 · 2026-10-20）

> 本段由 **M-05 追加**（append-only）；R-02 既有登记不改写。消费方 = 其余支线（f25~f31 等）与 GN-004。

### 5b.1 消费入口（一跳可达）

| 交付物 | 路径 | 用途 |
|---|---|---|
| 全工程语义映射表 | `.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md` | **规格源**：153 条目（语义 21 / 坑 61 / 动作 71），每条挂通道/判据/复算/基线 |
| 表内覆盖断言 | 同文件 §七 | 四要素 153/153；来源 19→21 / 61→61 / 71→71 全对齐；issues=[] |
| 通道 B 触发路径 | 本册 §五 | 65 路径 = 63 复用 + 2 新增（B-00 runbook） |
| 通道 A runbook | `test_reports/f24/channelA/runbook.md` | L0–L5 分层 + 分片（≤5min） |
| 改前基线 | `test_reports/f24/baseline/`（R-00） | 零劣化对照物（V-f24-4 待裁（CP-f24-0）；不得写已冻结） |
| 复跑入口 | `test_reports/f24/runbook.md`（R-01） | full / incremental 两档 + 三值状态表 |
| M-04 审计器 | `test_reports/f24/m04/m04_audit.py` | `--selftest` 红先证 / 默认审计 / `--fill` 基线回填 |

### 5b.2 复用契约（C-f24-5 / L-I3）

1. **表是规格源，套件是投影**：其余支线复用本表与本册，**不得各自复制第二份映射表**（防双源漂移）。
2. **零劣化判据**：复跑对照 **R-00 §2.1 + §2.2** 数字链；新差异须逐项归因（未被 T18.1/f13 登记者 = 劣化信号）。
3. **局部验证仍归各支线**（L-I3）：f24 只做**全局**套装 + 基线，不替代各支线自带局部验证。
4. **不重写**（L-I6）：探针优先原样调度 + 参数化；新增仅补缺口，登记入本册追加批 / semantic_map §八。
5. **追加只走追加批**：人类反馈 / 修正 / 局部功能追加 → `semantic_map.md §八` + 本册追加行；不覆写既有基线。

### 5b.3 已知边界（显式，不虚报）

- **套件侧双向覆盖**（136 条行为类 ↔ 通道 B 触发路径；通道 A/B 用例 ↔ 表）**A-07/B-06 已执行：设计面 136/136、执行面 28/136（15 完整 + 13 部分）**（E3/E4）——M-05 只保证表侧完整与源计数对齐。
- 规则类条目依赖 **f23**（`semantic_map` U-04）；f23 已闭合，回填随追加批。
- 本册盘点时间窗截至 2026-10-17（R-02 口径）；之后新增资产以追加行登记。

### 5b.4 引用声明

> 任何支线在验收中引用 f24 时，须同时引用：`semantic_map.md §七`（表侧覆盖）+ `test_reports/f24/runbook.md`（复跑入口）+ `baseline/`（零劣化对照）；缺一即视为引用不完整。

---

## 六、未覆盖声明（补充 §〇）

- **证据数据**：`submit_exec` 输出、案卷 JSON、`pack_*` 导出包、`start_dev_*`/`dev_*`/`kernel_*`/`bridge_*` 日志、`f13_diag_*` 等一律未逐条登记（属证据域，不属探针资产）。
- **快照归档**：`f23/snapshots/**`（约 200+ 文件）、`f21/r9/**/presnap*`、`f21/r18/craft/pre_snapshot` 仅列家族级（对照物，逐文件盘点价值低）。
- **第三方沙箱**：`f21/e3/sandbox/node_modules/**`（xterm/opentype 等）排除。
- **非探针文档**：`craft/*.md`、REPORT 类、方法论文档归文档域。
- **本索引不是合规判据**：评级为盘点建议，不构成「必须复用/禁止新写」的规范约束；实际复用决策在 B-00 定稿时结合陷阱与窗口标定复核。

---

## 七、三段交接（rules-5 §二）

- **(1) 工程过程**：读 spec §五 产出 5 / tasks L3-R-02 行 / 族手册 §一 → `test_reports/` 全树一级枚举（1,116 项）→ 关键子目录递归枚举（f13 / f16_live / f17_* / f19_live / f20_live / f21 / f23 / f7_* / sb8_* / e51b_* / u4b_* / s45_t18 / frontend_gate_* / oom_watch_* / instances / lib）→ 两批共约 120 个代表脚本读头（docstring/usage/常量）→ 按来源支线归并 → 产出本索引。
- **(2) 交接状态**：**已闭合**（R-02 叶交付 = 本文件；只读盘点，未执行/未移动任何探针；未触碰 `test_reports/**` 以外任何文件）。三值 = **已闭合**。
- **(3) 最终结果**：本索引共登记 **约 110 条**资产条目（覆盖 **14+ 来源支线/批次群**：blackbox 早期族、f13、f16、f17、f19、f20、f21、f23、f7、SB8、E51b/E57、U4b、T18、OOM、T14/T15 gate 等），含 §五 **f24 通道 B 五组触发路径映射**（B-00 直用输入）；覆盖边界与未覆盖项见 §〇/§六；复用纪律前置核对项 5 条在案。**消费入口**：f24 B-00（触发路径清单）与 M-05（复用说明引用段，E14）；后续各支线以本索引 + 族手册 §一 为复用检索面。
