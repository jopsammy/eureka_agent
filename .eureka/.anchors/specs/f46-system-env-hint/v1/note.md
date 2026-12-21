# f46-system-env-hint · note（三段交接）

> **锚位**：跨断面状态接力锚点（与四锚并列的交接件）。
> **性质**：承载工程过程 / 交接状态 / 最终结果三段；**不作规范性判据**（判据见 `spec.md §三`）。
> **纪律**：外置不占常驻；审查记录只追加不修改。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. **召回与加载**：显式加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch），按主线程执行；加载 `X4-kongming-spec-forge`（kongming）进入规划态；读四锚模板（`spec/topology/tasks/checklist/note`）。
2. **刺探（只读）**：
   - 读 `modules/模块i_EurekaProkaryon/session/prompt_assembly.py`：确认 `build_system_text()` 是每轮模型 system 文本装配点；顺序 = 治理前缀 → instructions/rules → 档位段 → skill 索引 → 自定义 agent prompt；有输入源指纹缓存。
   - 读 `modules/模块i_EurekaProkaryon/session/execution.py:2220-2232`：`_run_turn_model_inner` 每轮调用 `build_system_text(sess, config)`，非空则 `messages = [{"role":"system","content":system_text}] + messages`；system 不写 durable。
   - 读 `session/config.py`：`ExecConfig` / `from_env` 的字段与 env 解析模式，确认可追加 `system_hint_*` 字段。
   - 读 `session/server.py`：`build_runtime` 是启动装配入口；`eureka.kernel` logger 可用。
   - 读 `session/test_prompt_assembly_suffix.py` / `test_prompt_assembly_cache.py`：f45 顺序/缓存回归基线；测试可构造 `ExecConfig` 直调 `build_system_text`。
3. **定档**：Q1 关键输入不可折叠（启动检测、每请求装配、缓存、测试）；Q2 多个独立闭包（P1–P6）；Q3 共享写面（`prompt_assembly.py`/`config.py`/`server.py`）与共享装置（真实 kernel）→ **L2**。
4. **拆点与拓扑**：P0 接口冻结；P1 检测器 / P2 配置 / P3 装配 / P4 启动日志 / P5 测试证据 / P6 收口；B1={P1,P2}、B2={P3,P4} 两波；P5/P6 串行。
5. **落盘**：写 `.eureka/specs/f46-system-env-hint/{spec,topology,tasks,checklist,note}.md`。
6. **人类 [V]**：2026-12-03 裁决 V1–V5：V1 `eureka+subagents`（治理三族不注入，`all` 留扩展）、V2 默认 on、V3 两者未知不注入、V4 仅启动日志、V5 接受残余 + 后续真机批。已回填四锚。
7. **GN-004**：旧版返回 **HARD_BLOCK**（H1 门序 / H2 MIS 四元子图不可复算 + 5 SOFT）；已修 H1/H2/S1–S5/O1–O4，待最终版重审。

**过程纪律**：先取证再判；未 spawn 实现叶；规划态只写 `.eureka/specs/f46-system-env-hint/`。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：f46 规划草案已落盘，**未进入执行**；人类 [V] 已裁；GN-004 旧版 HARD_BLOCK 已修，待最终版重审 → Homura 固定 → 实现。
- **三值状态**：
  - 四锚草案 = **`未闭合`**
  - P1–P6 = `未开始`
  - V1–V5 = `已裁（2026-12-03）`
  - GN-004 = `第三轮 CAUTION（无 HARD）；S1–S3 已修`（第一轮 governance `ses_nxpxpnd766rmiu735elmhvmt`；第二轮 task `ses_dc6e4a240ffej4ZH5fPvXRu58e`；第三轮 task `ses_dc6d8e7d6ffe07DYD4q7QPschi`）
  - 人类 [V] = `已裁（2026-12-03）`
  - Homura 固定 = `未开始`
- **未闭合项（显式列举）**：
  1. **GN-004 最终版重审未做**：旧版 HARD（H1 门序 / H2 MIS 不可复算）已修，必须按最终版完整重审；无 HARD 后才能 Homura 固定。
  2. **Homura 固定未做**：GN-004 无 HARD 后点名 Homura；固定完成前不得执行。
  3. **macOS/Linux 真实机器未验**：本轮只有 Windows 本机；mac/linux 仅 mock/override；V5 已裁“接受残余 + 后续真机批”。
  4. **真实 runtime capture/live 未跑**：P5 通道 B 需在实现后执行；预实验是 mini-harness，不等同产品路径。
  5. **真实工具描述冗余风险**：本会话 `bash` 工具描述已写 “Windows PowerShell (5.1)”；若产品工具描述已含 OS，系统提示增量可能小于预实验 5pp；需真实 runtime capture/live 判断。
- **未决风险**：`prompt_assembly.py` 与 f45 共享；P3 必须保持顺序/缓存语义，否则回归红。治理三族默认不注入（V1=eureka+subagents），若扩展 `all` 需 owner 回归。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**：
  - `.eureka/specs/f46-system-env-hint/spec.md`（定形面；含 §1.1 预实验/20B/人类实践/动机）
  - `.eureka/specs/f46-system-env-hint/topology.md`（结构面；P0–P6、MIS、调度、回退）
  - `.eureka/specs/f46-system-env-hint/tasks.md`（执行面；批次 A–E、双通道、台账）
  - `.eureka/specs/f46-system-env-hint/checklist.md`（证据面；FC1–FC13 映射）
  - `.eureka/specs/f46-system-env-hint/note.md`（本文件）
- **验证结论（已完成部分）**：规划产物齐备；choke point 已由源码确认；预实验/20B 外推已写入 spec §1.1；V1–V5 已由人类裁决并回填；GN-004 旧版 HARD_BLOCK 的 H1/H2 与 5 SOFT 已修；尚未执行实现/测试。
- **接续入口**：
  1. 先做 `checklist.md §五` 对照物自检 + `spec.md §三` 双向覆盖核对（FC1–FC13）。
  2. 提交 GN-004 最终版（`eureka+subagents` 作用域、两波 MIS、A0 off 基线）完整重审；迭代至无 HARD。
  3. 人类 [V] 已裁；点名 Homura 固定。
  4. 固定后从 `tasks.md` 批次 A0（接口冻结）进入 B1/B2。

## 四、认知分区

- **阅读记录（事实摘录）**：
  - `prompt_assembly.py`：`build_system_text(sess, config)` 在 `session/prompt_assembly.py:388`；`_build_system_text_uncached` 在 354；顺序 1–5；`_fingerprint` 在 306；`_CACHE` 在 46。
  - `execution.py`：`_run_turn_model_inner` 在 2220；`build_system_text` 调用在 2230；system 注入在 2232；注释明确“system 永不落盘”。
  - `config.py`：`ExecConfig` 在 86；`from_env` 在 150；`_as_bool` 在 24；`_pick` 在 30。
  - `server.py`：`build_runtime` 在 114；`setup_kernel_logging` 在 74；`eureka.kernel` logger 可用。
  - f45 测试：`test_prompt_assembly_suffix.py` 覆盖末尾追加/去重/治理前缀/缓存/off 回退；`test_prompt_assembly_cache.py` 覆盖指纹缓存。
- **诊断草稿**：
  - **单点 choke point 成立**：不需要改 `execution.py`；在 `build_system_text` 末尾加 section 6 即覆盖每轮请求。`execution.py:2230` 是唯一调用点（模型请求），且 system 不落 durable，符合 J1。
  - **缓存**：提示文本必须进 `_fingerprint`，否则 override 变化后缓存仍旧；这是最容易假闭合的点。
  - **测试基线**：现有 f45 单测直调 `ExecConfig` 且断言精确 system 文本；若默认 on，会全红。解决 = `session/conftest.py`/测试基线设 `EUREKA_SYSTEM_HINT=off`，新测试显式 on；生产默认 on。`EUREKA_SYSTEM_HINT` 需在 `build_system_text` 读取为运行时 override，才能覆盖直调 `ExecConfig` 的测试。
  - **作用域**：默认 `eureka+subagents`（eureka + 所有非治理 agent；治理三族不注入）；`all` 仅扩展时用。
  - **未知回退**：两者未知不注入，避免错误声明；单侧未知只写已知侧。V3 裁。
  - **检测**：Windows 用 `GetSystemDefaultUILanguage`/`GetUserDefaultUILanguage` + `GetLocaleInfoW(LOCALE_SISO639LANGNAME)`；macOS 用 `AppleLocale`/env/locale；Linux 用 `LANG/LC_ALL/LC_MESSAGES`/`/etc/locale.conf`/locale；全部失败 → unknown。检测一次，缓存。
  - **20B 动机**：预实验是 mini-harness，产品收益需真实 runtime capture/live；不要把 5pp 直接写成产品已兑现；真实工具描述可能冗余。
- **审查记录（只追加不修改）**：`2026-12-03` 主线程完成四锚草案；`2026-12-03` 已提交 GN-004 独立观察（submission `f46-system-env-hint-gn004-20261203-01`；child `ses_nxpxpnd766rmiu735elmhvmt`；parent `ses_dc827247fffekCVwPBfYJh19Zd`）；`2026-12-03` 人类 [V] 裁决 V1–V5（eureka+subagents / 默认 on / 未知不注入 / 仅启动日志 / 接受残余 + 后续真机批）；`2026-12-03` GN-004 第一轮 **HARD_BLOCK**：H1 门序 + H2 MIS 四元子图不可复算；5 SOFT + O1–O4；已修。`2026-12-03` 第二轮（task `ses_dc6e4a240ffej4ZH5fPvXRu58e`）仍 **HARD_BLOCK**：H1 门序残留 + H2 图例四叶并行；已修。`2026-12-03` 第三轮（task `ses_dc6d8e7d6ffe07DYD4q7QPschi`）= **CAUTION（无 HARD）**：H1/H2 已真正修好；S1 conftest 单写者残留、S2 `.eureka/documents` 路径残留、S3 组级 owner/执行者归属混用已修；O1/O3 顺手修。可进入 Homura 固定。
- **终态处理**：规划态收口；等待 Homura 固定后进入 B1/B2 实现。

## 五、降级声明（如有）

- 若 GN-004 工具位不可用：按 skill 的降级路径登记 `当前不可判定`，不得跳过；由主线程向人类报告。
- 若 mac/linux 真实机器不可用：用 mock/override 矩阵 + V5 裁决；不得把 mock 写成 live。
- 若真实 kernel capture 不可用：通道 B 登记 `BLOCKED`，不得用单测冒充端到端；交付前必须补跑或人类裁决接受残余。

## 六、失败回退点

| 触发 | 回退到 |
|---|---|
| 四锚自检/双向覆盖不通过 | 修改四锚，不进入 GN-004 |
| GN-004 有 HARD | 修正后完整重审；不得只审修正点 |
| 人类 [V] 否决作用域/默认开关 | 回 V1/V2 选项，改规格后重审 |
| P1 检测误判 | 关闭开关；修 detector；重跑矩阵 |
| P3 破坏 f45 顺序/缓存 | 回退 `prompt_assembly.py`；重跑 f45 回归 |
| P4 日志污染/泄露 | 删除启动日志调用；改为单测/健康检查 |
| P5 capture 不显示提示 | 回退 P3/P4；修装配点/缓存后重跑 |
| 公开面/契约影响 | 停止执行，按 s0601/接口评审重开 |

## 七、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 四锚草案 | `.eureka/specs/f46-system-env-hint/**` | 本文件 §三 |
| 预实验 | `.trae/documents/20261203_模块0_Windows提示词消融实验.md` | `test_reports/wcea_20261203/analysis/INDEPENDENT_VERIFY.md` |
| 20B 外推 | `.trae/documents/20261203_模块0_Windows提示词消融实验.md §12.10` | `spec.md §1.1` |
| 执行证据（未来） | `test_reports/f46/**` | `checklist.md §八` |
| GN-004/人类 [V]/Homura（未来） | `note.md §四` 审查记录 | `checklist.md §三` |

## 八、四锚读取记录

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-12-03，规划草案初版）。
- 读取方式：本主线程直接撰写并逐份回读；执行叶启动前须再次逐份读原文。
- 当前状态：四锚草案 = `未闭合`；未进入执行。
