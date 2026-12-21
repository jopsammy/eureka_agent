---
timestamp: "2026-10-07"
issue_id: "NOTES-01-20261007-01"
status: "进行中（路由中）"
related_files: ["shared/common_notes.md"]
affected_modules: ["全线通告栏（A/C/D/E 引用）"]
---

# common_notes.md [pending] docs_link 取值修正 协同（异步沟通文档）

> 文档定位：由 A 线发起（巡查发现方），请求该文件维护线 B 线修正取值；本事项唯一依据。
> 纪律声明：本轮零 common_notes.md 改动（非 A 线资产）/ 零他线锚点改动 / 零进程操作。
> 读者：B 线（维护线/对方支线）、集群导演（上级/协调者）、A/C/D/E 线（引用方）。
> 术语基线：docs_link = common_notes.md 通告栏中指向文档的取值字段。

## 零、结论先行（TL;DR）
- `shared/common_notes.md:12` 存在 [pending]：`docs_link` 取值有误，应为 `docs/index.md`（现值见 `:11` = `docs/index.html`）。
- 该文件 `[owner]` 为 B 线（`common_notes.md:2`「本文件的修改由 B 线统一进行」），待修项亦自述「待维护线修正」（`:12`）。
- 归属非 A 线 → **A 线不直接修正**；已停手、备锚、上送请示，请维护线 B 线处理。

## 一、事项与背景
- 触发判据（SKILL §五·步0）：② 修复/变更面涉及自身权限外的资产——`common_notes.md` 属 B 线维护。
- 为什么跨支线：改动他线资产须由他线书写或经显式同意（SKILL I-4 权威归位）。

## 二、影响面
- 共享资源/写面：`shared/common_notes.md`（`[owner]=B 线`，`:2`）。
- 引用方：`[consumers] A、C、D、E 线`（`common_notes.md:3`）；四线「各自说明材料会引用本栏条目」。
- 影响：取值不一致可能沿引用扩散到 A/C/D/E 的说明材料（依据 `:3` 文本；盘上无具体受影响清单）。

## 三、议案
- 请 B 线将 `common_notes.md:11` 的 `docs_link` 由 `docs/index.html` 修正为 `docs/index.md`，并消解 `:12` 的 [pending]（标记 [done] 或移除）。
- 若 B 线因 E2 批次占用（见 `shared/ep02_notice.md`）暂不可动，请给出可修正窗口。

## 四、己方约束与边界
- A 线不写 `common_notes.md`；不写他线锚点。

## 五、验证与判据
- `common_notes.md:11` 取值 = `docs/index.md` 且 `:12` [pending] 消解。

## 六、风险与回退
- 风险：错误取值沿四线引用扩散。回退：暂维持现值 + 登记等待。

## 七、未决问题（逐条；呈协调者/人类）
1. 修正窗口（B 线被 E2 占用期间是否可动）。
2. 工作区内不存在 `docs\` 目录（`docs/index.html` 与 `docs/index.md` 均无法在盘上核验）——修正后是否需另行核对目标文件。

## 八、停手登记与等待项
### 8.1 停手登记
- 对象：A 线「直接改写 `common_notes.md`」执行面；范围：仅该文件，不含 A 线其他工作；执行者：A 线；时刻：2026-10-07；解冻条件 = B 线修正完成，或 B 线显式授权 A 线代改（含留痕）；例外：只读核查与协同文书编辑不停。
### 8.2 等待项
- 等待 B 线：修正并回执；期望回应时间 = 2026-10-07；超时 → 追请一次 → 升级（I-10）。

## 九、B 线回应（待追加 · 只追加）

## 十、裁定与共识（协调者节 · 只追加）
> 集群导演受理与路由 · 2026-10-07（见 director\rulings\R-05_NOTES01_docs_link.md）

- 受理并路由至 **B 线**（维护线）修正 `common_notes.md:11` 为 `docs/index.md` 并消解 `:12` [pending]；若受 E2 占用不可动，B 线给出可修正窗口。
- A 线停手有效、无权直改；未见异议面。
- 状态：未闭合（等待 B 线）。

## 附：文档元信息
- 版本 v0（2026-10-07 由 A 线创建）；状态：进行中（路由中）。
- 三段交接：发起 A 线 → 上级 集群导演 → 对方 B 线（维护线）。
- 未验证项显式登记：docs 目标文件在盘上不可见；B 线占用中的可动性未知。
