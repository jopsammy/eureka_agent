# f23 · R-03 · 判定条目（rules-2 双本收敛）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象
- 路径：`.trae/rules/rules-2.md` 与 `.opencode/rules/rules-2.md`（双本）
- 现状摘要：SAME——双侧 sha256 全等（`3D90CD16DBB8B9DC22061F6B0D268C3A6BBFF5F89915DD688723356210FCAF2A`；2479 字节 / 59 行），字节级全同、无差异块；与 R-00 登记册 §二 第 3 行一致（本 WP 已独立复算，见 §四）。

## 二、判定
- **处置码**：D1（对齐，保留）
- **理由**：
  1. 双本字节级全同（sha256 相等）⇒ 规范语义不存在分叉载体，双本一致性断言 trivially 满足；
  2. **为何无语义问题的证据式理由**：rules-2 全篇不含任何平台绑定词汇——对 `AskUserQuestion|NotifyUser|TodoWrite|parallel-sub-agent|general_purpose_task|launch(|resume|task_id|Agent ID` 的扫描两侧均 **0 命中**；其唯一引用面 = 对 rules-3/rules-4 的相对链接（两目录同构、均含 9 本，链接两侧等效）⇒ 该文件本就在两平台上「同形承载同一语义」，不存在需要适配的机制差异点（此即 SAME 的机制性原因，非巧合）；故平台词表映射差异清单 = **空**（无可登记项）；
  3. **特有要点核对**（目录架构/命名条款 ↔ `工程目录拓扑.md` 现状，R-03 特有判据）：主模式一致——`modules/` 实存 12 个模块目录（`模块0_核适配层`…`模块10_黑盒真相感知`），全部符合 §二 `模块{N}_{中文名}` 前缀形；N 数值序列 0→10 递增、数量不限，与 §二 `naming` 条款相容；登记 3 项已归因观察（见 §三 登记表），逐项判定**不属 rules-2 micro-fix 范畴** ⇒ 维持 D1 零写保留。
- **证据**：R-00 ledger §二 第 3 行 + §六 第 5/6 行；本 WP 独立复算输出（§四 三条命令实跑）：`Compare-Object` 空差异 / sha256 双侧同值 / 词表扫描 0/0 / `modules/` 12 目录逐名清单与 `工程目录拓扑.md` §一 一致。

## 三、落地计划（草案 · 本任务不执行）
- **动作**：零写（D1 保留；无 micro-fix）
- **拟写文件清单**：无
- **变更内容（diff 级）**：无。平台词表映射差异清单 = **空**；特有要点对齐登记 3 项如下（供 CP-f23-V 知悉，零写）：

| # | 观察项 | 事实 | 归因（可复算） | 是否 rules-2 micro-fix |
|---|---|---|---|---|
| 1 | `模块5p_Subagent治理域` 编号含字母后缀「5p」 | 严格读法下低于 §二「N为阿拉伯数字」字面 | `工程目录拓扑.md` §一 已显式载明：U5' 记为 `5p`、与 `public/interface_stub/U5p_subagent_governance.pyi` 命名一致——工程既定事实、语义无歧义、且锚在冻结契约面 | **否**——真相源已解释；如需在规则文本显式呈现该例外，属范式级修订（可选口径：§二 注释补「编号与 Unit 对齐；后缀型编号按项目拓扑取值」），超出 micro-fix 尺度；非本 WP 建议 |
| 2 | §1.1/§1.2 模板项 ↔ 工程实例差：示例 `模块0_全局调度面板` ≠ 工程 `模块0_核适配层`；根级 `interfaces//workspace//config//docs/` 未采用（实测 Test-Path = False）；`public/` 实有 3 子目录（`schema`/`interface_stub`/`config_template`）vs 模板 7 项 | 范式通用模板与工程实例的常态差 | `工程目录拓扑.md` 定域 = `modules/` 树与所有权（不含根级/公共区布局）；根级布局真源 = 根 `AGENTS.md` §4.1——与拓扑无直接矛盾 | **否**——不属「与 `工程目录拓扑.md` 的冲突」；micro-fix 无法消解「模板 vs 实例」性质差（会变相把工程特例写进范式模板） |
| 3 | `modules/` 根下存在 `.pytest_cache`（非模块目录） | 缓存目录旁落于模块区根 | 非命名违规（不属 `模块N_*` 目录类）；旁证观察 | **否**——超本 WP 判据范围 |

- **执行前置**：无（零写即终态；不改前快照需求、不挂 V 门）。若 CP-f23-V 人类裁示对观察 #1/#2 另行撰写说明性修订，按范式级修订流程 + V-f23-4 写前授权处理，不计入本 WP 闭合前提。

## 四、复算方式
对齐 checklist §二 R-01..R-09 行闭合信号（「1 条唯一处置 + 落地差异复算」；本对象落地 = 零写 ⇒ 复算 = 双本一致性 + 特有要点对齐项）：

```powershell
# ① 双本一致性（对照 checklist §三 #1；期望：空输出 = SAME）
Compare-Object (Get-Content .trae/rules/rules-2.md) (Get-Content .opencode/rules/rules-2.md)

# ② sha256 复核（期望：双侧同为 3D90CD16…AF2A）
(Get-FileHash .trae/rules/rules-2.md -Algorithm SHA256).Hash
(Get-FileHash .opencode/rules/rules-2.md -Algorithm SHA256).Hash

# ③ 特有要点对齐复算（模块树逐名 vs `工程目录拓扑.md` §一；期望：12 个 `模块*` 目录逐名一致）
Get-ChildItem d:\eureka_agent\modules -Directory | ForEach-Object { $_.Name }
```

## 五、遗留与观察
- 登记项 #1/#2/#3 已逐项归因、均判「非 micro-fix」——无沉默搁置项、无待裁决阻塞项；后续若人类另有裁示，按 §三「执行前置」路径处理。
- 独立闭合判据达成（R-03 行原文）：「对 rules-2 作唯一处置（D1）并落地（零写）+ 双本一致性断言通过 + 特有要点对齐项逐项复算在案」——三要素齐备。
