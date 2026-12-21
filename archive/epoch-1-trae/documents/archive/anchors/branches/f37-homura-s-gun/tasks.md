# f37 · Homura-s-gun System · 执行面（tasks.md）

> **状态：设计对齐 v1 + W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过；**2026-11-01 UI 风格批准并冻结（`samples/frozen_new_standard_v2`）；legacy 86 已文档化为 86 个独立锚点文档；新增 H-14 真实 `.trae` 任务锚点整体映射（H-14a 盘点完成 48/48；H-14b/c/d/e/f 未启动）**；F37 未最终闭合。**
> 前身 = `.trae/specs/f37-b7-reconcile-overhaul/`（冻结为 predecessor；其 W1–W7 不再新增）。
> 本文件是任务级清单与委派台账；**W1 四个叶 `actual agent id` 已回填；其余未启动 = 待回填**。

---

## 〇、三段交接

### (1) 工程过程

1. 依据 spec §二~§十与 topology 工作图拆 H-00~H-12。
2. 每任务单一写面、单一 owner、可机判闭合。
3. 标串并行、失败回退、人类门、GN-004 时点。
4. 设计委派台账字段（`task_id` 捕获规则见 §八）。

### (2) 交接状态

- 设计对齐；**W1/W2/W3/W4 已闭合（CAUTION-PASS）**；**W5 机器闭环 + T3 接受（警示放行；G-HSG-W5 r2 P0=0、P1=0；G-HSG-2 r3 P0=0、P1=0）**：H-10/H-11/H-12。
- **2026-11-01**：W6/H-13 风格批准并冻结；legacy 86 文档化完成；**H-14a 盘点完成 48/48；H-14b/c/d/e/f 未启动**。**F37 未最终闭合。**
- 下一接续：H-14a 盘点（48 task）→ H-14b 分类 → H-14c 文档 → H-14d 校验 → H-14e 真实实践 UI；人类签收/活测；CH-HSG-1/2、C-HSG-16 live、真实封存/回滚。

### (3) 最终结果

- 任务清单 + 波次 + 台账 + 失败回退；W1/W2 已闭合；无 live、无 F37 闭合。

---

## 一、委派台账（组级）

| 阶段 | 优先级 | [P]组 | subagent_type | 内容 | 预期产物 | 第二落点 | 组级包/owner | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| GL-0 | — | W0 | `general` | 组级语义层/集成/残差 | 四锚 + 契约口径 + 收口包 | 本目录 | 声明契约/迁移口径 | 回四锚 v1 | `ses_e75f6807cffeJAGiXXsl0O6SnS`（主线程捕获） | W1/W2/W3/W4 闭合；W5 机器闭环 |
| H-00 | P0 | W1 | `general` | 模块13 拓扑登记 | `工程目录拓扑.md` 模块13 行（所有权/依赖/启用） | `test_reports/f37/hsg/h00/**` | topology/1 | 回 GL-0 | `ses_e75f3ebd1ffeKJ5iivQJFw1S6S` | 已完成 |
| H-01 | P0 | W1 | `general` | 声明块 schema/示例 | `anchor/v1` schema 草案 + 正反 fixture | `test_reports/f37/hsg/h01/**` | schema/1 | 回 spec §五 | `ses_e75dfe293ffe4Erlm0IAhDF9Me` | 已完成 |
| H-02 | P0 | W2 | `general` | anchor_validate | 8 规则/批量/必终止 CLI | `test_reports/f37/hsg/h02/**` | validator/1 | 回 H-01 | `ses_e755c51efffeadt2kYFjFtCCnv` | 已完成 |
| H-03a | P1 | W3 | `general` | Homura 规则文本（11 条） | 提示词规则 + 拒绝测试 | `test_reports/f37/hsg/h03a/**` | homura-rules/1 | 回 H-02 | `ses_e74ed11a4ffeN2fa9wTQxboDNc` | 已完成 |
| H-03b | P1 | W3 | `general` | 治理族工具能力恢复（Homura/Geass/GN-004） | 三族 config 审计 + validator 入口 + 直出卡 + 回滚 | `test_reports/f37/hsg/h03b/**` | homura-perm/1 | 恢复旧 config | `ses_e74d62161ffeZrd7YpRKu09p7x` | 已完成 |
| H-04 | P1 | W1 | `general` | scope 注册表 + 文档模板 | `scopes.yaml` + 模板 | `test_reports/f37/hsg/h04/**` | scope/1 | 回 spec §三 | `ses_e75f3d01fffe61KBfHRm95Z6kN` | 已完成 |
| H-05 | P1 | W1 | `general` | legacy 86 分类/隔离 | 分类表 + 只读侧车 + 封存脚本 | `test_reports/f37/hsg/h05/**` | legacy/1 | 只读回退 | `ses_e75f3b07affeUXC9vd176Tw0Zb` | 已完成 |
| H-06 | P1 | W2 | `general` | 提取适配器 L0–L3 | 适配器 + 正反 fixture | `test_reports/f37/hsg/h06/**` | extract/1 | 回 L0/L1 | `ses_e755c3a68ffe3bpvxDWf3l9B8P` | 已完成 |
| H-07 | P2 | W3 | `general` | notary/core（拆 H-07a/H-07b） | 承诺/Merkle DAG/状态向量/令牌 | `test_reports/f37/hsg/h07/**` | notary/1 | 删索引重建 | —（拆叶） | 已完成（H-07 闭合 CAUTION-PASS） |
| H-07a | P2 | W3 | `general` | core：承诺/Merkle DAG/范围偏序/状态向量/快照 | 接口实现 + fold==replay + 红先证 | `test_reports/f37/hsg/h07/a/**` | notary-a/1 | 删索引重建 | `ses_e74ed01afffeu4dLKhAev54BYn` | 已完成 |
| H-07b | P2 | W3 | `general` | core：能力令牌/回滚纪元/valid_until | 令牌/回滚/时效 + 红先证 | `test_reports/f37/hsg/h07/b/**` | notary-b/1 | 删索引重建 | `ses_e74ecf35fffeyvhFFC3JDqufu5` | 已完成 |
| H-08 | P2 | W4 | `general` | 星座折叠 | cluster/delta/hot-cold/关键簇 | `test_reports/f37/hsg/h08/**` | fold/1 | 回 H-07 | `ses_e745bbb36ffeKWk5264hLagJRp` | 闭合（CAUTION-PASS） |
| H-09 | P3 | W4 | `general` | signal_api push/pull | 自描述卡 + 五视图 API | `test_reports/f37/hsg/h09/**` | signal/1 | 回 H-08 | `ses_e74423ca4ffeXTtyWwKC0rcWHQ` | 闭合（CAUTION-PASS） |
| H-10 | P3 | W5 | `general` | UI 宝石星座 + 四视图 | 默认星座/语义缩放/标签 | `test_reports/f37/hsg/h10/**` | ui/1 | 回 H-09 | `ses_e73bbe7a6ffe3Qx6tLg1EfMAE7` | 叶级完成（B-10/错误态已修；56/56） |
| H-11 | P4 | W5 | `general` | 通道 A/B + 红先证 + 自检 | 证据包 | `test_reports/f37/hsg/h11/**` | verify/1 | 回上一绿 | `ses_e73a746d6ffe0ks171QZTDFudI` | 叶级完成（A 67/67+2 declared；B 22/22） |
| H-12 | P4 | W5 | `general` | 迁移演练 + 收口材料 | 收口材料 | `test_reports/f37/hsg/h12/**` | close/1 | 未闭合登记 | `ses_e7381ec6affe5ICK9j0SCxvgS1` | 叶级完成（dry-run；未闭合） |
| CH-HSG-1 | — | CH | Geass + 人类 | `checkpoint_ref` 空值/`ref_kind` + `per_*` 写侧收紧（条件任务） | s0601 草案 + 三端适配 | `test_reports/f37/hsg/ch1/**` | contract/1 | 回只读归因 | 未启动 | 待人类 |
| CH-HSG-2 | — | CH | Geass + 人类 | `anchor/v1` + signal + adapter schema 落 public（条件任务） | s0601 草案 + 契约测试 | `test_reports/f37/hsg/ch2/**` | contract/2 | 回草案 | 未启动 | 待人类 |
| G-HSG-0 | — | W0 | `GN-004` | 四锚设计审查 | BLOCK/CAUTION/PASS | 本目录 | — | 修正后复审 | `ses_e7612d663ffeQGgaHQlobyzP2b` | 警示放行（r4） |
| G-HSG-W1 | — | W1 | `GN-004` | W1 聚焦审查（H-00 diff + H-01/H-04/H-05 产物） | BLOCK/CAUTION-PASS/PASS | `test_reports/f37/hsg/gl0/**` | — | 复审完成（同一 `task_id`） | `ses_e75cc75d8ffeSn6oazaLmQ1y1p` | **W1 闭合（CAUTION-PASS；P0=0、P1=0）**；P2 遗留见 §10.8 |
| G-HSG-W2 | — | W2 | `GN-004` | W2 聚焦审查（P2 清障 + H-02/H-06） | BLOCK/CAUTION-PASS/PASS | `test_reports/f37/hsg/gl0/**` | — | 复审完成（同一 `task_id`） | `ses_e7530160dffev3yebArrVRqZDH` | **W2 闭合（CAUTION-PASS；P0=0、P1=0）**；P2 余项见 §11.5 |
| G-HSG-1 | — | W3 | `GN-004` | 声明/校验/Homura 审查（H-03a/H-03b） | 审查结论 | 本目录 | — | 复审完成 | `ses_e74b38780ffe7vIZzPWxgRaYbo` | **W3 H-03 闭合（CAUTION-PASS；P0=0、P1=0）**：H-03a/H-03b 闭合；C-HSG-4 待最终签收 |
| G-HSG-W3-H07 | — | W3 | `GN-004` | H-07 core 聚焦审查（H-07a/H-07b） | 审查结论 | `test_reports/f37/hsg/gl0/**` | — | 复审完成（同一 `task_id`） | `ses_e74b3789bffeMrlA55x32TAFsr` | **H-07 闭合（CAUTION-PASS；P0=0、P1=0）**；W3 整体待 H-03b |
| G-HSG-W4 | — | W4 | `GN-004` | W4 聚焦审查（H-08/H-09） | BLOCK/CAUTION-PASS/PASS | `test_reports/f37/hsg/gl0/**` | — | 复审完成（同一 `task_id`） | `ses_e742919aaffevgDuAyKXPAdVYK` | **W4 闭合（CAUTION-PASS；r4 P0=0、P1=0）** |
| H-13a | P0 | W6 | `general` | UI 库/外壳/五视图 | `@eureka/hsg-ui` 产品库 | `test_reports/f37/hsg/h13/a/**` | ui-product/1 | 回 H-10 | `ses_e721f201effetkEc06vQeqBT6L` | P0 产品 dev 通过（archive 86；36 tests；dist） |
| H-13b | P0 | W6 | `general` | Cherry 薄挂点 | HsgEntry/hsgHost/alias | `test_reports/f37/hsg/h13/b/**` | ui-host/1 | 回 H-13a | `ses_e71f7b06affe07tOK7h65poUFJ` | P0 产品 dev 通过（入口 trigger=1；12 browser tests） |
| H-13c | P0 | W6 | `general` | 真实快照生产者 | `hsg-ui-snapshot/v1` + 只读 producer | `test_reports/f37/hsg/h13/c/**` | ui-data/1 | 回 H-13d | `ses_e721f11e0ffe0Khq2I2KhwlUpF` | P0 产品 dev 通过（archive 86/五视图/seq 10161） |
| H-13d | P0 | W6 | `general` | UI 验证/MDLT | 组件/browser/真实指针/入口/红先证 | `test_reports/f37/hsg/h13/d/**` | ui-verify/1 | 回 H-13b/c | `ses_e71d70cf9ffeIWM6begiDUnpwM` | P0 产品 dev 通过（86 gems/五视图/焦点；红先证） |
| G-HSG-W5 | — | W5 | `GN-004` | W5 聚焦审查（H-10/H-11） | BLOCK/CAUTION-PASS/PASS | `test_reports/f37/hsg/gl0/**` | — | 复审完成（同一 `task_id`） | `ses_e737801bbffeZZOFa2S9StcNf9` | **W5 机器闭环（CAUTION-PASS；r2 P0=0、P1=0）** |
| G-HSG-2 | — | W5 | `GN-004` | 收口 T3（H-12/全证据） | 接受/警示放行 | 本目录 | — | 复审完成（同一 `task_id`） | `ses_e734bc5eeffe0V0OkBTnhh4Dk1` | **T3 接受（警示放行；r3 P0=0、P1=0、P2=7）** |
| H-14a | P1 | W7 | `general` | 真实 `.trae` 48 task 盘点 | `inventory.json` + 四锚/note/ledger 缺失清单 | `test_reports/f37/hsg/h14/a/**` | task-inventory/1 | 回 H-14 spec | `ses_e6cd173f6ffecuUiY5B2JtwiaC`（lead；4 叶组盘点） | 盘点完成 48/48（H-14 未闭合） |
| H-14b | P1 | W7 | `general` | task 分类与可映射性 | `classification.json` + 不可映射清单 | `test_reports/f37/hsg/h14/b/**` | task-classify/1 | 回 H-14a | 待回填 | 未启动 |
| H-14c | P1 | W8 | `general` | task 锚点文档生成（头部声明 + anchor/v1 单 claim） | 可映射 task 文档 + 逐条 evidence/authority 依据 | `test_reports/f37/hsg/h14/c/**` | task-anchors/1 | 回 H-14b | 待回填 | 未启动 |
| H-14d | P1 | W8 | `general` | H-14 独立校验 | H-01/H-02 分批 + 证据引用 + 0 伪造 status/authority | `test_reports/f37/hsg/h14/d/**` | task-validate/1 | 回 H-14c | 待回填 | 未启动 |
| H-14e | P2 | W8 | `general` | 真实实践 UI 快照 + 样张 | `snapshot.json` + 真实 task UI sample | `test_reports/f37/hsg/h14/e/**` | practice-ui/1 | 回 H-14d | 待回填 | 未启动 |
| H-14f | — | W8 | 人类 | 真实案例审阅（系统/UI 是否符合意图） | 人类审阅记录 + 继续/修正裁决 | `test_reports/f37/hsg/h14/f/**` | human-gate/1 | 回 H-14e | 人类 | 未启动 |
| G-HSG-H14 | — | W8 | `GN-004` | H-14 语料与 UI 独立审查 | BLOCK/CAUTION-PASS/PASS | `test_reports/f37/hsg/h14/gl0/**` | — | 回 H-14e | 待回填 | 未启动 |

> **H-14 边界**：一级单位 = `.trae/specs/<task-slug>/` 的 48 个 task 锚点；`.trae/documents/**` 的 1,619 个 md 只作证据，不逐文件变成 claim；`.trae` 现有 fenced `anchor` 块 = 0（2026-11-01 盘点）。H-14 不替代 legacy 86，也不把 legacy 86 冒充真实实践案例。

> G-HSG-0 审查链（rules-7 回填）：r1 `ses_e7649128cffepag5UMq80k0l0j` = BLOCK（4 P0）；r2 `ses_e762eb236ffeRm5R71SiZOy45s` = BLOCK（P0-A/P0-B + P0-2 残留）；r3 `ses_e761cc457ffenlgdTWFSxBM805` = BLOCK（3 P1）；r4 `ses_e7612d663ffeQGgaHQlobyzP2b` = **CAUTION-PASS（P0=0）**；r4 的 P1/P2 已修。**人类门 H1 已于 2026-10-30 批准。**

> 「优先级」= P0–P4；「[P]组」= W0–W5/CH（并行组）；两者分列，遵守 rules-0 台账字段。H-12 只做 `general` 收口；GN-004 独立审查由 G-HSG-2 承载。
>
> **W1 状态说明（2026-10-30）**：W1 已闭合（CAUTION-PASS 级；P0=0、P1=0，见 §10.8）；仅指 W1 波次闭合，不等于 F37 闭合。GL-0 不越级宣称 F37 闭合。

---

## 二、任务清单

### H-00 模块13 拓扑登记

- **写面**：`.trae/specs/工程目录拓扑.md`（仅 GL-0 许可的追加）；`test_reports/f37/hsg/h00/**`。
- **交付**：模块13 所有权表、禁止依赖、分阶段启用；与 spec §九一致。
- **闭合判据**：拓扑档 diff 经 GN-004；模块13 无未登记写面；**总模块数 = 15（含登记后的模块13）**，并订正拓扑档陈旧“13 个模块目录”；**模块12 补入 §一/§二，或显式声明 §八 为权威补充**。
- **回退**：回 GL-0。

### H-01 声明块 schema / 示例

- **写面**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`（草案，**不写 public**）；spec 示例区（**经 GL-0 提案**，叶不直写四锚）。
- **交付**：`anchor/v1` schema（含 `claims[]`、`asserted_by/authority`、`body_hash`、`generation/supersedes`、`valid_until`、`provenance`）；正/反 fixture；文档级唯一块示例。
- **闭合判据**：schema 合法；合法 fixture 双通过、非法双拒绝；`body_hash` 剔除块规则可复算；GN-004 审。
- **回退**：回 spec §五；无产品改动。

### H-02 anchor_validate

- **写面**：`modules/模块13.../validators/**`。
- **交付**：L-01~L-08；批量（多文件/4 条同夹）；输出 `path/pointer/rule/severity/message/fix`；硬超时；批上限；必终止。
- **闭合判据**：非法 fixture 精确 rule+pointer；4 条同夹；<100ms/批；无网络/无 LLM；重复运行结果稳定；红先证。
- **回退**：回 H-01。

### H-03a Homura 规则文本（11 条）

- **写面**：`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`。
- **交付**：11 条硬规则原文；写后强制 `anchor_validate`；agent 起草 → Homura 审/修正/正式化；其他 AI 未写 → Homura 补写；`block` 回滚/隔离。
- **闭合判据**：11 条逐条可检索；非法写入测试被拒绝；补写流程测试。
- **回退**：回 H-02。

### H-03b 治理族工具能力恢复与校验入口（Homura/Geass/GN-004）

- **写面**：`modules/模块2.../agent_config/Homura/Homura_config.json`、`modules/模块3.../agent_config/Geass/Geass_config.json`、`modules/模块5.../agent_config/GN-004/**`（若存在 config）；**W3 P1 清障扩展（2026-10-30 人类授权）**：`modules/模块3.../agent_config/Geass/Geass_prompt.md`、`modules/模块3.../test_geass_agent_config.py`；`test_reports/f37/hsg/h03b/**`。
- **交付**：三族工具能力审计（Write/exec/时间查询/校验器入口）；**恢复为完整工具能力**（已裁：全部权限，不以白名单削权）；`anchor_validate` CLI/工具入口；角色隔离规则（执行者不写锚点；Homura 维护；GN-004 审锚点）；档 A 单 scope 直出卡；写事件/diff 审计。
- **闭合判据**：三族工具齐全（含 exec/时间）；写后校验可执行；GN-004 能审锚点；非法锚点被 validator 拒绝；GN-004 + 人类双门；无“因缺工具而无法维护锚点”的漂移。
- **回退**：恢复旧 config；不影响执行者。

### H-04 scope 注册表 + 模板

- **写面**：`modules/模块13.../core/scopes.yaml`（或等价）+ 文档模板。
- **交付**：稳定 scope 字符串；路径派生规则；未知 scope 拒绝/隔离；跨 scope claim 覆盖规则。
- **闭合判据**：正/反 fixture；与 H-01/H-02 联动；无碎片化。
- **回退**：回 spec §三。

### H-05 legacy 分类/隔离

- **写面**：只读迁移脚本 + `test_reports/f37/hsg/h05/**`；不写 `.anchors`。
- **交付**：**互斥三桶** 62 placeholder + 12 unbacked + 12 legacy_open(8+4) = 86；分类取数源（嵌套 `content_fingerprint` / `id ∩ ref`）；一份 legacy 文档级块；`.anchors` 归档方案 + **封存执行脚本（人类窗口单次写）**。
- **闭合判据**：三桶并集 = 86 且与 status 74/8/4 相容；可复算；人类复核；账本不变；封存可恢复。
- **回退**：只读，无产品改动。

### H-06 提取适配器 L0–L3

- **写面**：`modules/模块13.../extractors/**`、`adapters/**`。
- **交付**：L0 声明块；L1 表格/JSON/checklist；L2 正则；L3 LLM 提案；统一 ClaimRecord；provenance。
- **闭合判据**：正/反 fixture；L2/L3 不产生 `SUPPORTED`；无 scope/证据 → 不影响闭合；红先证。
- **回退**：回 L0/L1。

### H-07 notary/core

- **写面**：`modules/模块13.../core/**`，**排除 `core/fold*`**（归 H-08）。
- **交付**：承诺、Merkle DAG、范围偏序、状态向量；稳定快照；seq 水位；无自指；`valid_until` 求值器；回滚纪元；**能力令牌（委托/撤销/quorum）**。
- **闭合判据**：差分 fold==replay（≥50 组）；自指排除；坏输入 fail-closed；无共享写；I6 唯一性检查；能力令牌委托/撤销/quorum 用例。
- **回退**：删索引重建。

### H-08 星座折叠

- **写面**：`modules/模块13.../core/fold*`（唯一 owner）。
- **交付**：`scope × claim_type` 聚类；delta/epoch；hot/cold；关键簇谓词；超预算明说。
- **闭合判据**：簇数由簇键全集推导（不是写死 5–8）；关键簇不丢；超预算不静默；红先证。
- **回退**：回 H-07。

### H-09 signal_api

- **写面**：`modules/模块13.../signal_api/**`、`views/**`。
- **交付**：push（边界时刻）、pull（constellation/task/evidence/time/responsibility/depth）；自描述 meaning/action；证明引用。
- **闭合判据**：无猜语义；关键簇保留；**工程验收期望：热卡通常 ≤10 行（实测记录，不写死为系统约束）**；正/反 fixture。
- **回退**：回 H-08。

### H-10 UI

- **写面**：`modules/模块13.../ui/**`。
- **交付**：宝石星座默认；语义缩放；四视图标签；点击下钻；冲突/回滚高亮。
- **闭合判据**：数据模型图就绪；默认星座；四视图可切换；不一次性铺开；前端测试。
- **回退**：回 H-09。

### H-11 通道 A/B

- **写面**：`test_reports/f37/hsg/h11/**`。
- **交付**：通道 A（单测/契约/对抗/故障/性能）+ 通道 B（提示词注入/真实视图/可复跑）；红先证 + 器械自检。
- **闭合判据**：两通道全绿；红先证两跑；自检成立；无静默假绿。
- **回退**：回上一绿。

### H-12 收口

- **写面**：`test_reports/f37/hsg/h12/**`（只追加）；四锚改动一律经 GL-0。
- **交付**：迁移演练（legacy 分类/归档/回滚）、证据包、GN-004 T3、人类签收。
- **闭合判据**：**所选档对应 C-HSG 子集全覆盖**；GN-004 接受/警示放行；人类签收。
- **回退**：未闭合项显式登记。

### CH-HSG-1 `checkpoint_ref` / `per_*` 写侧收紧（条件任务，未启动）

- **前提**：人类裁定 C（保持合法空值 / 走 s0601 收紧）。
- **写面**：`public/schema/governance_event_log.schema.json` 草案 + `modules/模块3_控制面闸门/**`（获批后）。
- **交付**：语义变更说明（空值允许→禁止或 `ref_kind` 推导）；`per_*` 不再写入 `checkpoint_ref`；s0601；Geass 写入；三端适配（U1/U3/U2）。
- **闭合判据**：契约测试双通过/双拒绝；旧数据只读兼容；GN-004 + 人类。
- **未批前**：只做只读归因，**不得宣称 940/995 已治愈**。

### CH-HSG-2 `anchor/v1` + signal + adapter schema 落 public（条件任务，未启动）

- **前提**：人类批准 public 落位；s0601 + Geass。
- **写面**：`public/schema/anchor.schema.json`、`anchor_evidence.schema.json`、`anchor_scope.schema.json`、`inconsistency.schema.json`、`signal.schema.json`、`anchor_adapter.interface.json`（草案 → 正式）。
- **交付**：契约测试（合法/非法双通过/双拒绝）；版本号 + CHANGELOG；适配包。
- **闭合判据**：GN-004 + 人类；H-01 草案与正式契约一致。
- **未批前**：只保留 `test_reports/.../draft` 草案，不写 public。

---

## 三、依赖

- H-00 → H-01（模块13 登记先于目录实现）。
- H-01 → H-02 → H-03a → H-03b（H-03b 需 GN-004 + 人类）。
- H-04/H-05 可与 H-01 并行；H-05 只读。
- H-06 依赖 H-01/H-04。
- H-07 依赖 H-00/H-01/H-02/H-04/H-06。
- H-08 依赖 H-07。
- H-09 依赖 H-08。
- H-10 依赖 H-09（数据模型可提前）。
- H-11 依赖 H-01~H-10。
- H-12 依赖 H-11 + GN-004 + 人类。

---

## 四、波次

| 波 | 任务 | 门 |
|---|---|---|
| W0 | G-HSG-0 四锚审查 + 人类批准 | 无实现 |
| W1 | H-00 → H-01；H-04 + H-05（并行；H-05 只读） | schema/scope 口径 |
| W2 | H-02 + H-06（H-02 依赖 H-01；H-06 依赖 H-01/H-04） | 校验/提取基线 |
| W3 | H-03a → H-03b + H-07 | Homura 规则/权限；notary 基线 |
| W4 | H-08 → H-09 | fold/信号契约 |
| W5 | H-10 + H-11 → H-12 | UI/双通道/收口 |

---

## 五、闭合判据（任务级最低）

- 每任务：产物存在 + 正反 fixture/测试 + 红先证（如适用）+ 器械自检 + 第二落点证据。
- 契约类：schema/签名/字段一致；无放宽既有断言。
- 性能类：实测数字 + 负载敏感标注。
- 迁移类：分类守恒 + 人类复核；不重写账本。
- 治理类：GN-004 独立读取原文；不得只接收摘要。

---

## 六、失败回退

- 通用：回上一绿 + 关闭开关 + 删索引重建 + legacy 归档恢复；账本永不回写。
- H-02/H-03a/H-03b：校验器可独立回退；Homura 规则/权限变更走变更档。
- H-07/H-08：notary 可删索引；fold 可回全量求值。
- H-09/H-10：API/UI 可关；core 保留。
- H-11/H-12：未闭合项登记；不宣称闭合。

---

## 七、停止条件

单测 >5min、无界循环、可见窗、avail <6144MB、RSS >1GB、双写/双活、账本指纹异常、契约未批先改 public、校验器自身死循环 → 立即停手上报。

---

## 八、task_id 捕获与回填（rules-7）

1. 每级 `task_id` 由拉起方从 `task` 工具结果逐字捕获；未看到写「当前不可判定」。
2. 首次看到 → 立即回填本表 + 第二落点（`test_reports/f37/hsg/**/LEDGER.md`）。
3. 续接用同一 `task_id`；不得新建“回忆上一次”。
4. 子代理不得越级宣称闭合；越级/人类裁决点返回闸门包 → 上级 → 同一 `task_id` 续接。
5. GL-0 可在自身委派范围内再拆叶并自行发起 GN-004；不得越级闭合。

---

## 九、修订记录（append-only）

- **v1（2026-10-30）**：Homura-s-gun System 执行面首版。H-00~H-12、台账、依赖、波次、闭合、回退、task_id 规则。**未实现、未派 subagent、未宣称闭合。**
- **v1.1（2026-10-30）**：W1 执行记录（H-00/H-01/H-04/H-05 叶级完成 + GL-0 集成 + G-HSG-W1 审查行）；§〇 交接状态、§一 台账、§十 执行记录同步。**（当时 W1 未闭合；后续闭合见 v1.2）**
- **v1.2（2026-10-30）**：W1 P1 清障（P1-1~P1-5）+ G-HSG-W1 同会话复审（P0=0、P1=0）→ **W1 闭合（CAUTION-PASS 级）**；§10.8 闭合登记、§〇/§一/§10.5 同步。**F37 未闭合；W2/W3 未启动（历史；W3 已闭合见 §12）。**

---

## 十、W1 执行记录（2026-10-30；append-only）

### 10.1 委派与 `task_id`（逐字回填）

| 叶 | `task_id` | 状态 |
|---|---|---|
| H-00 | `ses_e75f3ebd1ffeKJ5iivQJFw1S6S` | 叶级完成；G-HSG-W1 已审（警示放行） |
| H-01 | `ses_e75dfe293ffe4Erlm0IAhDF9Me` | 叶级完成；G-HSG-W1 已审（警示放行） |
| H-04 | `ses_e75f3d01fffe61KBfHRm95Z6kN`（含 R-1′ 同 ID 续接） | 叶级完成；G-HSG-W1 已审（警示放行） |
| H-05 | `ses_e75f3b07affeUXC9vd176Tw0Zb` | 叶级完成；G-HSG-W1 已审（警示放行） |
| GL-0 | `ses_e75f6807cffeJAGiXXsl0O6SnS`（主线程捕获；本 GL-0 未观察到 `task` 工具原始返回，标记待核） | W1 闭合；W2 集成完成；待 G-HSG-W2 |
| G-HSG-W1 | `ses_e75cc75d8ffeSn6oazaLmQ1y1p` | CAUTION-PASS（警示放行，P0=0） |

第二落点：各叶 `test_reports/f37/hsg/hXX/LEDGER.md`。

### 10.2 产物

- H-00：`.trae/specs/工程目录拓扑.md`（模块13 登记；总数 13→15；模块12 以 §八 为权威补充）+ `test_reports/f37/hsg/h00/**`。
- H-01：`test_reports/f37/hsg/h01/draft/anchor.schema.json` + `examples/valid_document.md` + 3 正 / 15 反 fixture + `tools/check_h01.py` + `PROPOSAL.md`。
- H-04：`modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`（14 scope / 37 派生规则）+ `templates/anchor_doc_template.md` + `test_reports/f37/hsg/h04/**`。
- H-05：`test_reports/f37/hsg/h05/**`（分类表、legacy 文档级块草案、归档方案、封存脚本未执行、完整性前后哈希、红先证）。

### 10.3 集成核对（GL-0 复跑）

- H-00 `check_topology.py`：GREEN，exit 0；模块13 在 §一/§二；总数 15；实存模块目录 15、未登记 0；模块12 以 §八 声明路径通过。
- H-01 `check_h01.py`（默认注册表）：合法 3/3 PASS；非法 15/15 精确拒绝（rule+pointer）；`body_hash` 两跑（改正文变 / 改块不变）；exit 0。
- H-04 `validate_scopes.py --registry ... --positive ... --negative ...`：positive 28/28、negative 13/13，RESULT PASS，exit 0。
- H-05 `classify_legacy.py`：62 + 12 + 12 = 86；status 74/8/4；交叉属性 66/20/74 一致；`integrity_unchanged=true`；exit 0。

### 10.4 集成修正与登记

- **R-1（H-00 提出）**：`modules/模块13.../templates/**` 原未在 f37 `topology.md` §三 登记 → GL-0 追加 owner 行（H-04）。已落。
- **R-1′（H-01 提出）**：H-04 模板顶层 `schema_path` 与 `anchor/v1` schema `additionalProperties:false` 冲突 → H-04 同 `task_id` 续接修正；实例化文档经 `check_h01.py` PASS，反证注回 `schema_path` 得 `L-01@/schema_path` FAIL。已落。
- **H-01 提案（未改 spec）**：P-2 spec §5.2 必填清单漏 `supersedes/status/body_hash`；P-3 实体 `asserted_at/basis_key` 与 schema 不一致；P-4 `authority.kind=none` 的 actor/decided_at 约定；P-5 L-05 与 L-01 重叠措辞。全文 = `test_reports/f37/hsg/h01/PROPOSAL.md`；**交 G-HSG-W1/人类裁决，W1 不擅改 spec**。
- **H-05 差异（如实登记，不凑数）**：legacy 注记复算 6,498 行（6,486 “永久不一致” + 12 B7 行），与 spec “约 6,480” 差 +6（append-only 追加）；写侧 `CH-HSG-1` 未批，940/995 仅只读归因，**不宣称治愈**。

### 10.5 三值状态

| 项 | 状态 |
|---|---|
| W1（H-00/H-01/H-04/H-05） | **已闭合（CAUTION-PASS 级；P0=0、P1=0）**——P1-1~P1-5 清障 + G-HSG-W1 同会话复审确认；**不等于 F37 闭合** |
| W2 / W3（W1 时点；W2 见 §11，W3 见 §12） | **W2/W3 均已闭合（CAUTION-PASS）** |
| F37 | **未闭合**（不得宣称） |
| legacy 86 | 分类只读完成；封存未执行（需人类窗口） |
| `.anchors` / 账本 | 未写入（完整性前后一致） |

### 10.6 G-HSG-W1 审查结论（独立审查，2026-10-30）

- **task_id**：`ses_e75cc75d8ffeSn6oazaLmQ1y1p`；**结论 = CAUTION-PASS（警示放行）**；P0 = 0；无 `[SOFT_BLOCK]`。
- **独立复跑**：H-00 check GREEN 8/8（总数 15 / 未登记 0）；H-01 2/2 + 11/11（body_hash 两跑）；H-04 28/28 + 13/13（3 个 RED）；H-05 62/12/12、74/8/4、940=205/394/1/340、1,032=995+37、6,498（6,486+12 B7）、完整性前后一致。
- **P1（未闭合项，须在 H-02/H-12 前处置）**：
  - P1-1 legacy 草案 scope `f37/b7-legacy` 未在 H-04 注册表（应归 `f37/b7` 或补登记）。
  - P1-2 legacy 草案与 `anchor/v1` 不兼容（缺 `status`、claim 级 `scope`/`legacy`/`note`、`evidence.kind=legacy_ref`、`authority.actor=null`、`pending` 哈希）；`validate_draft.py` 必填表漏 `status`。
  - P1-3 L-08 将 `.anchors/` legacy 证据一律判自指，与 legacy 归档证据模型冲突；需 legacy 例外或口径。
  - P1-4 L-07 `PLACEHOLDER` 子串误报合法值 `legacy_placeholder`；需词边界/合法词表。
  - P1-5 spec 与 schema 字段集分歧（§5.2 漏 `status/supersedes/body_hash`；§4.1 含 `asserted_at/basis_key`）未裁；**裁前 H-01 schema 不得称契约基线冻结**。
- **P2（一致性/器械稳健性，已在 gl0 汇总登记或已修）**：P2-1/P2-2 H-04 误判/过期表述（gl0 更正）；P2-3 checklist 状态（已更新）；P2-4 spec/tasks 头部（tasks 已更新；spec 正文未改，按令留待人类）；P2-5 H-00 自述差异（登记）；P2-6 §二 表格断行（GL-0 已修）；P2-7 H-05 `integrity_unchanged` 含 `taken_at`（登记）；P2-8 GL-0 状态（已统一）；P2-9 H-05 措辞（登记）。
- **明确回答（首轮口径，历史）**：W1 可进入 GL-0 汇总（带 P1 未闭合项）；**W2 不是自动解锁**——GN-004 建议 H-06 可在人类裁决后启动，H-02 待 P1-3/P1-4/P1-5 处置后再编码；P1-1/P1-2 须在 H-12 前闭环。**本 GL-0 不启动 W2/W3；W1 闭合见 §10.8，F37 不闭合。**

### 10.7 P1 清障执行（2026-10-30，人类已裁；同 task_id 续接）

- **spec v2**：§4.1 声明字段 vs notary 派生字段；§5.2 必填集补 `asserted_at/status/supersedes/body_hash`；§6 L-04/L-08 归档豁免（显式谓词、活跃 claim 不放宽）；§13.2 登记 P1-5=A / legacy=B / P1-1 / P1-4。
- **H-01**（`ses_e75dfe293ffe4Erlm0IAhDF9Me` 同 ID）：schema claim required 14 项（+`asserted_at`）；notary 字段 L-01 拒收；L-07 词边界 + 合法词表；L-04/L-08 `is_archived_legacy` 豁免；valid 3/3、invalid 15/15、红先证与 body_hash 两跑保持；H-05 86-claim 合成探针 0 violations。
- **H-04**（`ses_e75f3d01fffe61KBfHRm95Z6kN` 同 ID）：模板补 `asserted_at`（14 字段）、无 `schema_path`；实例 `violations=0`；反证 `L-01@/schema_path`、`L-01@/claims/0/asserted_at`；scopes 仍 14/37（未新增 `f37/b7-legacy`）。
- **H-05**（`ses_e75f3b07affeUXC9vd176Tw0Zb` 同 ID）：legacy 86 草案改为合法 `anchor/v1`：`scope=f37/b7`、`status=archived`、`provenance=structured`、`evidence.kind=file`、`authority=none/none/decided_at=asserted_at`、真实 sha256、`valid_until.dependency=evidence.hash`、无 claim 级 `scope/legacy/note`；`check_h01 --files legacy-86.anchor.draft.md` = 0 violations；`validate_draft.py` = PASS（86/86、无 pending）；三桶 62/12/12、status 74/8/4、完整性不变。
- **结论**：P1-1~P1-5 处置完成，交 G-HSG-W1 同会话复审；复审结果见 §10.8（P0/P1 已清零）。

### 10.8 W1 闭合登记（2026-10-30，G-HSG-W1 同会话复审）

- **复审 `task_id`**：`ses_e75cc75d8ffeSn6oazaLmQ1y1p`（同会话续接，未新建）。
- **复审首轮**：P1-1~P1-4 清零；P1-5 残留 2 处 spec 旧字段载体（§5.1 示例缺 `asserted_at`；§6.4 规则 1 旧字段集）。
- **残留修复**：§5.1 示例补 `asserted_at`；§6.4 规则 1 改为「文档级 scope + claim 必填 14 项」并注明 notary 字段不写。
- **最终确认**：**P0 = 0、P1 = 0**；未引入新 P0/P1；复跑 `check_h01.py` = valid 3/3、invalid 15/15、exit 0；legacy 草案 = 0 violations。
- **闭合结论（原文）**：**W1 可判闭合（CAUTION-PASS 级；P0=0、P1=0）**；仅指 W1 波次闭合，**不等于 F37 闭合**；C-HSG-2/5/6/17/18 当前仅为证据具备，C-HSG-1~19 最终闭合仍须 GN-004 与人类后续签收。
- **P2 遗留（不阻断 W1，须在 H-02/H-03a/CH-HSG-2 前处置）**：
  - P2-1 L-04/L-08 豁免的 `claim_type` 门需明确（当前谓词未检查 claim_type；archived craft/coverage 也放行）。
  - P2-2 L-07 词边界对 `_` 连接 token（`TODO_value` 等）不过窄/过宽口径需定；补 fixture。
  - P2-3 H-01 `valid_03` 的 evidence ref 为合成/不存在路径；H-02 接 L-03 前须改真实文件或标注不适用。
  - P2-4 checklist 文件头/§〇 与 §一/§五 状态一致性（本轮已部分更新，其余随 H-02 前清理）。
  - P2-5/P2-6 叶 REPORT/W1_SUMMARY 的历史数字与最终数字并存（本文件 §10.2/§10.3 已更正；汇总 §十二 指针）。
  - P2-7 H-04 REPORT 历史小节残留旧结论（§8.7/§9 已更正）。
  - P2-8 H-01 REPORT “13 份 fixture” 已过期（实际 18 份）。
  - P2-9 H-05 REPORT “已闭合（本叶证据级）” 措辞需改为“证据具备”。
  - P2-10 spec 文件头/§〇 状态行已随本轮更新（见 spec）。
- **W2 状态**：**人类已于 2026-10-30 授权继续推进（“一路做下去”）**；W2 先处置 P2-1/P2-2/P2-3，再并行 H-02/H-06；无设计分叉不额外请示。

---

## 十一、W2 执行记录（2026-10-30；append-only）

### 11.1 前置 P2 清障

| P2 | 结果 | 证据 |
|---|---|---|
| P2-1 claim_type 门 | **已清零** | H-01 `is_archived_legacy` 增加 `claim_type ∈ {closure,evidence}`；archived craft → 仍 L-08；spec §6.2 同步 |
| P2-2 L-07 `_` 分隔符 | **已清零** | `TODO_value` / `foo_PLACEHOLDER` / `my_TBD_here` → L-07；`legacy_placeholder` PASS；H-01/H-02 同口径 |
| P2-3 valid_03 真实 ref | **已清零** | valid_03 改真实 `.anchors/E28_r2_webfetch-repro.json` / `b8_d1_step6.json`；真实 sha256；H-02 L-03 可复算 |
| P2-4~P2-9 文档一致性 | **已清理** | tasks/checklist/summary/H-01/H-04/H-05 过期计数与措辞更正；历史原文保留 + 指针 |

补充：H-01 `valid_01/02` 的 evidence 改为稳定 `fixtures/evidence_payload_a/b.json`（真实 hash），H-02 严格 `--hash-scope all` 下 valid_01/02/03 + legacy 86 = **4 files / 92 claims / 0 violations**。

### 11.2 H-02（anchor_validate）

- `task_id`：`ses_e755c51efffeadt2kYFjFtCCnv`（新叶；同 ID 续接未发生）。
- 写面：`modules/模块13_Homura-s-gun锚点契约/validators/**`；`test_reports/f37/hsg/h02/**`。
- 覆盖：L-01（复用 H-01 schema）、L-02（读 H-04 registry，30 名）、L-03 真实哈希、L-04/L-05、L-06 generation/supersedes、L-07 `_` 分隔 + 跨文档指纹、L-08 origin=b7/自指/archived 豁免（claim_type 门）。
- 结果：H-01 复用 valid 3/3、invalid 20/20；新增 13/13 + 跨文档 2/2；4 文件批、重复运行稳定；红先证 4 条精确 pointer；legacy 86 = 0 violations；p95（in-process）4 文件 10.2ms / legacy 61.7ms；CLI wall 含解释器启动 ≈107ms（负载敏感，已标注）。

### 11.3 H-06（提取适配器 L0–L3）

- `task_id`：`ses_e755c3a68ffe3bpvxDWf3l9B8P`（新叶）。
- 写面：`modules/模块13_Homura-s-gun锚点契约/extractors/**`、`adapters/**`；`test_reports/f37/hsg/h06/**`。
- 覆盖：L0 文档级唯一块（示例 2 claims / legacy 86 claims）、L1 table/JSON/checklist、L2 正则提案、L3 注入候选/stub（无真实 LLM）；统一 ClaimRecord；L2/L3 `proposal_only=true` 且**永不 SUPPORTED**；未知 scope/无证据不改变闭合。
- 结果：L0 4/4、L1 5/5、L2 3/3、L3 3/3；SUPPORTED 机判 []/[]；红先证 5 项按预期失败；L0/L1 性能 <3ms。

### 11.4 状态

| 项 | 状态 |
|---|---|
| W2（P2 + H-02 + H-06） | **已闭合（CAUTION-PASS 级；P0=0、P1=0）** |
| W3/W4 | **未启动** |
| F37 | **未闭合** |

- G-HSG-W2：`ses_e7530160dffev3yebArrVRqZDH`（新会话；复审同 ID）；首轮 P1=2（L-08 误判 / 四锚状态面），修复后 P0=0、P1=0 → W2 闭合。
- 边界：未写 `public/`、`.anchors/`、共享核/桥/b7；未跑 live；未弹可见窗；未提交 git。

### 11.5 W2 闭合登记与 P2 余项

- **闭合结论（GN-004 原文）**：**W2 可判闭合（CAUTION-PASS 级；G-HSG-W2 同会话复审 P0=0、P1=0；P2 余项见复审报告）**。仅指 W2 波次闭合，**不等于 F37 闭合**；C-HSG-3/7/15 等仍为「证据具备、待 GN-004/人类最终签收」；C-HSG-4/8~12/16/19 未执行；W3/W4 未启动（历史；W3 已闭合见 §12，W4 仍未启动）。
- **P2 余项（不阻断 W2；建议 W3 前置小修）**：
  - H-01 `self_ref_reason` 未含 `doc_abs`，绝对路径自指漏报；H-02 正确报 L-08；建议 H-01 补一行对齐。
  - `tasks §10.5` 历史区（W1 三值）已加指向 §11 的指针（本轮已补）。
  - H-02 REPORT:18 旧计数（3/20）为修复前流程描述；当前 4/22 已在 §33 更正。
  - H-02 `fixtures/selfprobe/REPORT.md` 注释乱码（载荷合法、哈希自洽）。
  - H-06 L0 legacy 记录层 declared / claim 级 structured 双口径保留，待 H-07 前裁决。
- **W3 建议**：人类裁决后可启动；H-03a/H-03b/H-07 依赖 H-02/H-06；建议先并入上述 P2 小修。

---

## 十二、W3 执行记录（2026-10-30；append-only）

### 12.1 前置 P2 小修

- H-01 绝对路径自指漏报：已补 `doc_abs` 归一化 + 动态反例；默认 4 正 / 22 反；legacy 0 violations。
- H-02 REPORT 旧计数/selfprobe 注释：已更正；strict all 6 files / 94 claims / 0 violations。
- H-06 legacy provenance 双口径：已裁“不合并”；来源层 `declared` + claim 级 `structured` 原样保留，H-07 接口说明已写入。

### 12.2 委派与产物

| 叶 | task_id | 状态 | 产物 |
|---|---|---|---|
| H-03a | `ses_e74ed11a4ffeN2fa9wTQxboDNc` | 闭合（CAUTION-PASS） | Homura prompt 追加 11 条硬规则（逐字）；h03a 非法写入/补写/红先证 |
| H-03b | `ses_e74d62161ffeZrd7YpRKu09p7x` | 闭合（CAUTION-PASS；P1 已清） | 三族 config 审计/恢复；Geass prompt/test；validator 入口；直出卡；写事件/diff；82/0 |
| H-07a | `ses_e74ed01afffeu4dLKhAev54BYn` | 闭合（CAUTION-PASS） | commitment/Merkle/scope_order/state_vector/snapshot；fold==replay 60/60 |
| H-07b | `ses_e74ecf35fffeyvhFFC3JDqufu5` | 闭合（CAUTION-PASS） | tokens/rollback/valid_until；H-07a content_hash 单源；令牌/回滚/时效用例 |
| G-HSG-1 | `ses_e74b38780ffe7vIZzPWxgRaYbo` | 终审 P0=0、P1=0 | 审查报告 |
| G-HSG-W3-H07 | `ses_e74b3789bffeMrlA55x32TAFsr` | 复审 P0=0、P1=0 | 审查报告 |

### 12.3 测试/红先证摘要

- H-03a：11/11 规则逐字；6 fixture 精确拒绝；draft FAIL→formalized PASS→control FAIL；3 RED。
- H-03b：三族 tools 9/9/9；角色隔离 26/26；validator 合法 0 / `system_auto` L-04 / 缺 authority L-01；直出卡 meaning/action；3 RED。
- H-07a：fold==replay 60/60；Merkle 错根/错证/篡改失败；自指/I6 排除；quarantined 修复后 V≠valid/I6 不计；红先证。
- H-07b：令牌 14/14、回滚 8/8、valid_until 24/24；H-07a 单源 7 样本；红先证 10/10。

### 12.4 未闭合项与状态

- **H-03a：叶级闭合**；**H-03b：闭合（CAUTION-PASS）**——Geass prompt/旧白名单测试 P1 已清，82/0；**H-07：闭合（CAUTION-PASS）**。
- **W3 = 已闭合（CAUTION-PASS；P0=0、P1=0）**；**（历史）W4/W5 当时未启动；后续见 §13/§14**；F37 未闭合。
- 变更档：`.trae/documents/20261030_模块2_Homura规则与治理族工具恢复.md`（rules-6 P1-4 已补）。
- 边界：未写 `public/`、`.anchors/`、共享核/桥/b7；未跑 live；未弹可见窗；未提交 git。

### 12.5 H-07 闭合登记（2026-10-30）

- G-HSG-W3-H07 首轮 P1-1（quarantined fail-open/I8）、P1-2（四锚状态/W3 记录）已修；复审：**P0=0、P1=0**；`run_h07a.py` 106/106、`check_h07b.py` 全 PASS、独立探针 47/47。
- **H-07 = 可判闭合（CAUTION-PASS 级）**：commitment/Merkle/scope_order/state_vector/snapshot + tokens/rollback/valid_until；fold==replay 60/60；H-07a content_hash 单源。
- 限定：H-07 ≠ W3/F37 闭合；W3 后续由 G-HSG-1 终审闭合；**（历史）W4/W5 当时未启动，后续见 §13/§14**。
- H-07 遗留 P2：P2-2 恒真自检、P2-15 status 大小写不对称、P2-16 TIMESTAMP_KEYS 死别名；H-08 准入前置 = P2-6 root 口径 / P2-7 from_leaves 输入口径。

### 12.6 W3 闸门包处置（2026-10-30；已清零）

- **P1-① Geass prompt 能力性禁令**：已删除“不执行终端命令”“唯一写权限 public/**”；改为“完整工具能力（含终端/Write/exec/时间）+ `public/**` 写入仍须 s0601 + 人类授权”；EC-7/角色边界保留。变更档 = `.trae/documents/20261030_模块3_治理族工具能力恢复.md`。
- **P1-② 3 个旧白名单断言**：按 I13/E3 更新（Geass 含 `RunCommand`/Write；public 仍须 s0601/人类；角色隔离保留）；`test_geass_agent_config.py` = 20 passed/0 failed；四文件聚合 = **82 passed / 0 failed，exit 0**。
- **P2（不阻断 W3，随 W4/W5/H-11/H-12 处置）**：四层残余（modules config deny vs a3 透传；内核 fallback；Geass catch-all 写/删保留）；spec §6.3 validator 工具通道形态；per-family validator 证据；直出卡未接写流程；写后 block 回滚闭环未 live 实测；AGENTS.md 写权 prompt/config 表述差异；Geass `run *` 与 a3 `run public/**` 词法层残余。

### 12.7 W3 闭合登记（2026-10-30）

- G-HSG-1 终审：**P0=0、P1=0**；H-03a/H-03b 闭合（CAUTION-PASS）。
- G-HSG-W3-H07 复审：**P0=0、P1=0**；H-07 闭合（CAUTION-PASS）。
- **W3 = 已闭合（CAUTION-PASS 级；P0=0、P1=0）**：H-03a 11/11 + 拒绝/补写/红先证；H-03b 三族工具 9/9/9 + 角色隔离 26/26 + 82/0；H-07 fold==replay 60/60 + 令牌/回滚/时效。
- 限定：**W3 ≠ F37 闭合**；C-HSG-1~19 仍待 GN-004/人类最终签收；**（历史）W4/W5 当时未启动，后续见 §13/§14**。
- W4 建议：人类裁决后可启动；H-08 准入前置 = H-07 P2-6（root 口径）/ P2-7（from_leaves 输入口径）；先过资源门。

---

## 十三、W4 执行记录（2026-10-30；append-only）

### 13.1 前置 P2 口径（GL-0 定，已写入 `core/INTERFACES.md` W4 addendum）

- **P2-6 Merkle root**：`anchor root` = 叶子 `(content_hash, generation, scope, status)` 的 Merkle 根；H-08/H-09 只复用 H-07a `MerkleDAG`，不得另立根算法。
- **P2-7 from_leaves**：只传活跃叶子集（当前世代；旧世代 superseded/archived），I6 仅在 S 应用；不传已折叠状态/全量历史。
- **P2-4 signal 权限**：`check` 必须走 `check_with_evidence`；`quorum_ok` 必须绑定 capability/scope 域（读注册副本过滤）。

### 13.2 委派与产物

| 叶 | task_id | 状态 | 产物 |
|---|---|---|---|
| H-08 | `ses_e745bbb36ffeKWk5264hLagJRp` | 闭合（CAUTION-PASS；P1-1/P2-2/P2-4 已修） | `core/fold.py`、`core/fold_epoch.py`；h08 131/131、fold_replay 60/60、red_first 15/15 |
| H-09 | `ses_e74423ca4ffeXTtyWwKC0rcWHQ` | 闭合（CAUTION-PASS；P2-1/P2-3/P1-1/P1-2/P1-3 已修） | `signal_api/**`、`views/**`；h09 119/119、push 4 边界、pull 五视图、red_first 16/16、2520 组合 0 例外 |
| G-HSG-W4 | `ses_e742919aaffevgDuAyKXPAdVYK` | r4 P0=0、P1=0；W4 闭合 | 审查报告 |

### 13.3 测试/红先证摘要

- H-08：簇键 11 实际键→11 簇（非 5–8）；fold==replay 60/60；关键簇全部保留，超预算“还有 K”；authority `none/system_auto/rule_engine` closure/evidence → `authority:insufficient` critical，不落 OK；registry 不可读 → `scope:registry_unavailable`；hot_count 一致；131/131。
- H-09：push 4 边界（start/resume/pre_closure/pre_high_risk）；无热簇 1 行 OK；热卡 9 行、关键超预算 12 行（明说）；pull 5 kind×depth 15/15；root=H-07a；`check_with_evidence`；`quorum_ok_for` 注册副本过滤（伪造/跨域拒绝）；119/119；红先证 16/16；2520 组合 0 例外（含 critical+state_unknown 出卡）。
- 集成：H-08 `card.status/critical` → H-09 push 不落 OK；H-09 不重算 fold/root；H-02 对 authority-insufficient 输入仍 L-04（上游写侧）。

### 13.4 未闭合项与状态

- G-HSG-W4 首轮 P1-1（authority 信任门）、P1-2（四锚/W4 记录）已修；P2-1/P2-2/P2-3/P2-4 已修；待同会话复审。
- **（历史）W4 当时未闭合（待 r4），闭合见 §13.6；W5 当时未启动，后续见 §14**；F37 未闭合。
- 变更档：`.trae/documents/20261030_模块13_星座折叠与信号API.md`。
- 边界：未写 `public/`、`.anchors/`、共享核/桥/b7；未跑 live；未提交 git。

### 13.5 G-HSG-W4 复审轨迹

- **r1**：CAUTION-PASS，P0=0、P1=2（authority 信任门 / 四锚记录）。
- **r2**：CAUTION-PASS，P0=0、P1=3（四锚残留 / push 多原因抛错 / registry_unavailable 渲染 nominal）。
- **r3**：CAUTION-PASS，P0=0、P1=1（`critical + state_unknown` 抛错；r2 两项已清）。
- **r3 修复**：push 守卫收窄为 `condition == "nominal"`；补 `critical_state_unknown_raises` + 2520 组合不变式（0 例外）；h09 119/119、red 16/16。
- **r4**：P0=0、P1=0；W4 闭合（见 §13.6）。

### 13.6 W4 闭合登记（2026-10-30，G-HSG-W4 r4）

- r4 复审：**P0=0、P1=0**；H-08 131/131、H-09 119/119、fold==replay 60/60、red-first 15/15 + 16/16、独立 2520 组合 0 例外。
- **W4 = 已闭合（CAUTION-PASS 级）**：H-08 星座折叠（簇数推导、关键簇、预算“还有 K”、authority/registry 门、root 单源）+ H-09 signal_api/views（push 4 边界、pull 五视图、meaning/action、check_with_evidence、注册副本 quorum）。
- 限定：**W4 ≠ F37 闭合**；C-HSG-8/9/16 仍为证据具备、待 GN-004 T3 + 人类最终签收；C-HSG-16 live 边界归 H-11；**（历史）W5 当时未启动，后续见 §14**。
- P2 余项：H-07 P2-2/P2-15/P2-16；四层工具残余；spec §6.3 工具通道形态；历史标签/数字已同步。
- W5 建议：人类裁决后可启动 H-10；H-11/H-12 依序；先过资源门。

---

## 十四、W5 执行记录（2026-10-30；append-only）

### 14.1 委派与产物

| 叶 | task_id | 状态 | 产物 |
|---|---|---|---|
| H-10 | `ses_e73bbe7a6ffe3Qx6tLg1EfMAE7` | 叶级完成（B-10/错误态已修） | `ui/**`；`h10/` 56/56、node 27/27、red 27/27 |
| H-11 | `ses_e73a746d6ffe0ks171QZTDFudI` | 叶级完成 | 通道 A 67/67 + 2 declared-only；B 22/22、DOM 13/13；B-10 PASS |
| H-12 | `ses_e7381ec6affe5ICK9j0SCxvgS1` | 叶级完成（dry-run；未闭合） | `h12/` 迁移 dry-run、C-HSG 矩阵、人类活测清单 |
| G-HSG-W5 | `ses_e737801bbffeZZOFa2S9StcNf9` | r2 CAUTION-PASS（P0=0、P1=0）；W5 机器闭环 | 审查报告（`gl0/G-HSG-W5_r2.md`） |

### 14.2 测试/证据摘要

- H-10：默认星座、语义缩放、五标签、下钻、冲突/回滚、空态/预算/关键簇；snapshot 只消费 H-09；不重算 root（哨兵根）；`run_h10.py` 56/56。
- H-11：通道 A 源一致性/对抗/故障/性能/红先证/自检；通道 B Playwright headless 本地 harness；B-10 修复复验；真实 67/67 + 2 declared-only、22/22。
- H-12：dry-run 86（62/12/12；74/8/4）；86 tombstone + 86 reopen（gen2）；字节恢复、账本不变、`.anchors` 未写；C-HSG 矩阵 14 通过/1 部分/1 未执行/3 未闭合；C-HSG-16 live 未执行。
- 变更档：`.trae/documents/20261030_模块13_宝石星座UI.md`。

### 14.3 未闭合项与状态

- **W5 机器闭环（G-HSG-W5 r2 P0=0、P1=0）**；**G-HSG-2 T3 接受（警示放行；r3 P0=0、P1=0、P2=7）**；W5 未最终闭合；F37 未最终闭合。
- 未执行/待人类：C-HSG-16 live、C-HSG-10 产品面观感、C-HSG-6 分类表复核、C-HSG-12 真实迁移/封存、CH-HSG-1/2、H2 最终签收；R9 L2-LIVE 暂停。
- 边界：未写 `public/`、`.anchors/`、共享核/桥/b7；未跑 live；未提交 git。
### 14.4 W5 / T3 闭合登记（2026-10-30）

- **G-HSG-W5 r2 = CAUTION-PASS（P0=0、P1=0）**：H-10/H-11 机器闭环；记录 gl0/G-HSG-W5_r2.md + gl0/GN004_REVIEW_RECORDS.md。
- **G-HSG-2 T3 r3 = 接受（警示放行；P0=0、P1=0、P2=7）**：H-12 dry-run（86/62-12-12/74-8-4；字节恢复；账本/.anchors 不变；seal 未 apply）；C-HSG 矩阵 14 通过/1 部分/1 未执行/3 未闭合；checklist 对齐 19/19、0 差异；matrix_red_first 5/5。
- **W5 机器闭环成立**；**W5 ≠ F37 最终闭合**。C-HSG-16 live、C-HSG-10 产品面、C-HSG-6 人类复核、C-HSG-12 真实迁移/签收、CH-HSG-1/2、H2 仍显式未闭合。
- 下一步：人类签收/活测；R9 L2-LIVE 仍暂停。

### 14.5 W5.1 小批（入口按钮 + MDLT 速度对比，2026-10-30）

- **叶 A（入口编译/静态）**：`ses_e72d2ca14ffefyt6bE5xqOQUXw`；`AgentContent.tsx` 静态核对通过；最小组件测试 `AgentContent.hsg.test.tsx` **4 passed / exit 0**；红先证 2 failed / exit 1；全量 `typecheck:web` **exit 2**，仅 2 条错误在他支线 untracked `R2C1DetailSafe.r2c1.test.tsx`（`clusterIso` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`），`AgentContent.tsx` 零诊断。
- **叶 B（MDLT 速度）**：`ses_e72d2bdd9ffeTXt0Pbd4EV5aZm`；真实 headless Chromium 140，7 轮；旧平铺 86 行 vs 新星座：p50 **98.542 vs 154.317ms**（1.566x）、p95 **118.634 vs 183.690ms**（1.548x）、DOM **714 vs 129**（−82%）、首屏文本字节 **2,703 vs 1,329**（−51%）、总传输 **30,646 vs 200,179B**（6.532x）；红先证 3/3、自检 16/16。
- **结论**：入口组件级可编译/可点击；全量 typecheck 受跨支线阻断（不得称全量绿）；MDLT 已执行并给出对比表。**未启动 dev、未跑产品 live、未触共享核/桥/b7；F37 未最终闭合。**
- 证据：`test_reports/f37/hsg/h10/entry/**`、`test_reports/f37/hsg/h11/mdlt_entry_speed.{md,json}`、`h11/tools/**`；变更档第四章已更新。

---

## 十五、W6 / H-13 UI 产品化记录（2026-10-30）

- **H-13a** ses_e721f201effetkEc06vQeqBT6L：@eureka/hsg-ui 库（dist）；HsgEntry/HsgOverlay/HsgButton；五视图 orbit/layered/bipartite/timeline/grouped；30 tests、12/12 红先证；HUD/loading/error/empty/真实指针。
- **H-13b** ses_e71f7b06affe07tOK7h65poUFJ：全局 AgentNavbar 常驻 HsgEntry；旧 AgentContent 入口移除；alias @eureka/hsg-ui；12 browser tests；未重启 dev。
- **H-13c** ses_e721f11e0ffe0Khq2I2KhwlUpF：真实 hsg-ui-snapshot/v1（archive、seq 10160、active 0、archived 86、五视图空/诚实、push OK）；.anchors/账本前后不变。
- **H-13d** ses_e71d70cf9ffeIWM6begiDUnpwM：产品 dev 只读 UI 活测通过——`data-hsg-trigger=1`、overlay=1、archive 86（86 gems/1 cluster/87 nodes）、五视图 87/88/173/87/88、详情/关闭焦点；红先证/自检成立；截图 13 张。产品 dev 未跑真实回合。
- **W6 P0 产品 dev 验证通过（archive 86 可见，非空壳）；W6 未闭合；F37 未最终闭合；待人类观感/签收。**
- **2026-11-01 追加**：人类批准 UI 风格并冻结 `samples/frozen_new_standard_v2`；legacy 86 改为 86 个独立锚点文档（头部声明 + 唯一 anchor 块），归档副本 86/86；`samples/new_standard_v2` 140/140、红先证 4/4。**H-14a 盘点完成 48/48；H-14b/c/d/e/f 未启动。**

---

## 十六、H-14 · 真实 `.trae` 任务锚点整体映射（2026-11-01 登记；H-14a 完成）

### 16.1 盘点事实（2026-11-01，只读）

| 项 | 数量 |
|---|---|
| `.trae/specs` task 目录 | **48** |
| `.trae/specs/**/*.md` | **295** |
| `note.md` | **23** |
| `.trae/documents/**/*.md` | **1,619** |
| `.trae` 内现成 fenced `anchor` 块 | **0** |

### 16.2 映射单位

- 一级单位 = **48 个 `.trae/specs/<task-slug>/` task 锚点**；每 task 映射四锚 + 可用 note/ledger 证据。
- `.trae/documents/**` 1,619 md 只作证据引用，不逐文件变成 claim；`.trae/specs/**` 的 295 个文档按 task 归并。
- 规则、skills、历史归档不进入 H-14；另立 corpus。

### 16.3 批次与串并行（计划）

| 批次 | 内容 | 并行 | 依赖 |
|---|---|---|---|
| H-14a | 48 task 盘点（四锚/状态/权威/证据/缺失） | 4 组 × 12 task，`general` 叶；lead 归并 | 无 |
| H-14b | 分类（state/craft/structural/other）与可映射性 | 2 叶（分类 / 不可判定复核） | H-14a |
| H-14c | task 锚点文档生成（头部声明 + anchor/v1 单 claim） | 4 组 × 可映射 task；每叶独立写面 | H-14b |
| H-14d | 独立校验 H-01/H-02 + 证据引用 + 0 伪造 | 2 叶并行 + GN-004 抽样 | H-14c |
| H-14e | 真实实践 UI 快照/样张 | 1 builder + 1 verifier | H-14d |
| H-14f | 人类审阅 | 人类门 | H-14e |

### 16.4 闭合判据（H-14 自身）

- 48/48 task 盘点；每 task 四锚存在/缺失显式。
- 每条 claim 的 status/authority 有文档依据；0 伪造 human/GN-004；0 无依据 closure。
- 可映射 task 文档 1 claim/1 block、逐文档 body_hash、H-01/H-02 0 violations。
- UI 快照只消费 H-14 真实 task 锚点；legacy 86 不冒充真实实践。
- 人类能从真实 task 锚点打开四锚/证据并说明可信/不可信。

### 16.5 当前状态

**H-14a 盘点完成（2026-11-01）；H-14b/c/d/e/f 未启动。**

- 48/48 task 覆盖；四锚完整 **16/48**；缺 topology 32、checklist 6、tasks 5、spec 4（4 个空目录：f23-rules / f24-ac-skill / f25-prompt / f26-s-cluster）。
- status_raw 分布：已闭合（含条件）27 / 部分待签 3 / 终态处置 3 / 未闭合 10 / 预留未启动 1 / 空目录 4；`unknown=0`。
- authority_raw：human+gn004 22 / human 13 / gn004 8 / none 5；机器绿未计 human。
- mapping_feasibility：closure 30 / evidence 13 / craft 0 / unmappable 5（4 空目录 + f24-beta 占位）。
- 证据：`test_reports/f37/hsg/h14/a/{inventory.json,INVENTORY.md,REPORT.md,ledger.md}` + g1..g4。
- 下一步 = H-14b 分类/可映射性复核 → H-14c 文档生成；不得先做 UI 再补数据。

---

## 十七、F37-SYS 软门检查点（2026-11-01 人类裁决 D5=A）

> F37 拆为 **F37-SYS**（系统运行正确性）与 **F37-UI**（UI 建设完成）。本节只落 S5 集成门；不替代 F37 自身闭合。

### 17.1 任务

| 任务 | 内容 | 输入 | 闭合判据 | 写面 |
|---|---|---|---|---|
| **CP-F37-SYS** | **W3 第一项**（f24-β 与 S5 T3 之前）机判检查点 | CH-HSG-2（public 契约）+ H-14b/c/d + H-14e 真实快照（机器部分） | **44 文档（30 closure + 13 evidence + 1 deferred）** / 0 violations / **coverage ≥43/44 且每 family ≥1** / 0 伪 SUPPORTED / 0 伪造 authority / fold==replay；**须含反事实红先证 + 器械自检** | `test_reports/f37/hsg/h14/e/checkpoint/**` |

### 17.2 门禁语义

- **软门**：绿 ⇒ C7/C8 可引用；红/不可判 ⇒ S5 仍可闭，但 C7/C8 **必须显式登记“anchor 运行正确性当前不可判定”**并作为分发前残余；**不得以 F37-UI 完成代替 F37-SYS**。
- `CH-HSG-2` 走自身 s0601 队列（Geass+人类），**不进入 S5 关键契约批**；`CH-HSG-1` 为次波。
- `G-3`（f23 三族 prompt 双落点漂移）登记为本车道对账叶，不阻塞 S5 W2。

### 17.3 当前状态

**未启动**（依赖 H-14b/c/d + CH-HSG-2）；F37 未最终闭合。**2026-11-01 W1-F37 派发因网络中断返回 `Task cancelled`（无 `task_id`/无结果）；续接时重新派发。**

---

## 十八、W7 · H-14c/d/e 执行与 D4=A 落裁（2026-11-02，append-only）

> 本节只追加，不修改 §十六/§十七 既有登记。**H-14 未闭合、F37 未最终闭合**。

### 18.1 人类裁决（逐字）

> **「D4=A：R-1/R-2 终态处置视同 closure 并补口径说明；R-3 authority 接受文件级」**（2026-11-02）

- **物证不变**：44 篇文档的 `status` / `authority` / `claim_type` 数值零改动；计数仍为 closure **30** / evidence **13** / deferred **1**。
- **落点**：`test_reports/f37/hsg/h14/d/REPORT.md §五·§九`、`h14/e/checkpoint/{machine_inputs.json,CP-F37-SYS.md}`、本节。

### 18.2 完成项（三值）

| 子任务 | 状态 | 证据 |
|---|---|---|
| H-14c 44 篇真实 task 锚点文档（staging） | **已闭合** | `h14/documents/`（44）+ `h14/c/{REPORT.md,merge_audit.json,h01_all.json,h02_all.json}` |
| H-14d 独立校验（2 叶差分实现） | 机械 **已闭合**；语义 **已裁（文件级依据）** | `h14/d/REPORT.md`、`h14/d/d1/**`、`h14/d/d2/**`、`h14/d/recheck_after_ruling.json` |
| H-14e 真实实践快照/样张 | **机器面已闭合** | `h14/e/{snapshot.json,sample/index.html,shots/*.png}`、`h14/e/verify/**` |
| H-14f 人类审阅包 | **已交付（审阅未发生）** | `h14/f/{REVIEW_PACKAGE.md,selfcheck.json,red_first.json}` |
| CP-F37-SYS 软门 | **绿**（机器 15/15 + 语义已裁） | `h14/e/checkpoint/CP-F37-SYS.md` |

### 18.3 落裁后复算（as-of `2026-11-02T20:13:46+08:00`）

44/44 文档（聚合 `sha256:8ef609e5…`）；证据漂移 **0**（140 refs / 54 unique）；H-01 **0 violations**；H-02 **0 violations**（140 次哈希重算）；coverage **44/44**（每 family ≥1）；伪 SUPPORTED **0**；伪造 authority **0**；fold==replay 口径 A/B **均 true**；复算红先证 RED-1（正文变异→`H01-BODYHASH`）/ RED-2（证据哈希变异→漂移 1 条）**均成立**；`verdict=PASS`（`h14/d/recheck_after_ruling.json`、`h14/d/recheck_red_first.json`）。

### 18.4 CP-F37-SYS 引用边界（三条，引用时必须同时写明）

1. **0 violations 仅对 `test_reports/f37/hsg/h01/draft/anchor.schema.json`（draft 夹具）成立**；**CH-HSG-2 未落 `public/`**，公共契约终判另批（Geass + s0601 + 人类）。
2. **as-of 绑定**：`2026-11-02T20:13:46+08:00`；`.trae/specs/**` 存在并行写入，证据哈希可能漂移，分发前须复跑 `h14/d/tools/recheck_after_ruling.py --refresh-on-drift`。
3. **H-14f 人类审阅未发生**；CP 绿 ≠ H-14 / F37 闭合，也不得用 UI 完成代替系统正确。

### 18.5 子代理 `task_id`（逐字）

| 子任务 | 角色 | `task_id` |
|---|---|---|
| H-14c g1 | 文档生成叶 | `ses_e68cbc554ffeNcvhbG3Jg1XG32` |
| H-14c g2 | 文档生成叶 | `ses_e68cbb478ffeaRBgUsUSDRH2rd` |
| H-14c g3 | 文档生成叶 | `ses_e68cba404ffexuM6rKONjKFwtZ` |
| H-14c g4 | 文档生成叶 | `ses_e68cb938affeh69pLDXBRnJf1Y` |
| H-14d d1 | 独立机械+依据核验 | `ses_e6838c0c8ffeV3NEoPB5owmNkz` |
| H-14d d2 | 对抗红先证+fold+抽样 | `ses_e68389e49ffevszogKN6A4i4T7` |
| H-14e builder | 快照/样张/截图 | `ses_e6722807effeyx1qVu9mRXccdQ` |
| H-14e verifier | 独立核验+CP 机器输入 | `ses_e66cc8808ffemHLQxIpyXHZgXa` |

> 落裁轮（本轮）由 GL-S5-W1-F37 直做，未新拉子代理。

### 18.6 未闭合 / 下一步

- **未闭合**：H-14f 人类审阅；H-14 整体；F37 最终闭合；CH-HSG-2（契约落 public）；G-3（对账叶，不阻塞 W2）。
- **下一步**：① 人类按 `h14/f/REVIEW_PACKAGE.md` 审阅 12 条抽查集并填写判定；② CH-HSG-2 走 s0601 队列；③ 分发前复跑复算脚本（绑 as-of）。

### 18.7 后续两批登记（2026-11-02 23:05，append-only）

**A. CH-HSG-2 送审包（未落 public）**

- 产物：`test_reports/f37/hsg/ch2/submission/**` —— 6 个 schema（`anchor/v1`、`anchor_evidence/v1`、`scope/v1`、`inconsistency/v1`、`signal/v1`、`anchor_adapter/v1`，均 1.0.0）+ 24 fixture + `manifest.json` / `validation.json` / `red_first.json` / `SUBMISSION.md` / `BOUNDARY.md` / `CHANGELOG_ENTRY.md` / `ROLLBACK.md` / `ACCEPTANCE.md`。
- 判词：**PASS**（6/6 schema 自校验；合法 12/12、非法 12/12 精确 pointer；h09 push/pull + live `scopes.yaml` 回放 3/3；与 H-01 draft 结构等价；红先证 3/3）。
- **未做**：未写 `public/` 任何字节、未改 `CHANGELOG.md`、未签契约；`contract` 型禁止免裁决。
- 待裁：落位路径（家族子目录 `public/schema/anchor/` 推荐 vs `tasks.md §二` 扁平原案）与 `.interface.json` 后缀约定。

**B. F37-UI 离线推进（host 未写）**

- 产物：`test_reports/f37/hsg/ui/**` —— `snapshots/h14_live_snapshot.json`（`hsg-ui-snapshot/v1`、`source=live`、counts 44/0/44、五视图 284 nodes / 318 edges、无 legacy id）+ 镜像校验 `verify/mirror_check.json`（PASS，红先证 3/3）+ `ASSESSMENT.md`（含闸门包 G-1~G-5 / 选项 A~D）。
- **闸门包**：`hsgHost.ts` / `HsgEntry.tsx` / `AgentContent.tsx`（f37 组 E 只读）+ alias token（集成叶单写）+ 模块13 生产者（G-5）——本车道未写，待裁。
- 残余：镜像 ≠ 真实渲染（R-UI-1）；产品 host 未消费 h14 语料（R-UI-2）；`hsg-ui-snapshot/v1` 未契约化（R-UI-3）。

**C. CP-F37-SYS as-of 刷新**

- `2026-11-02T23:01:13` 检出 **7 条 evidence 漂移**（2 条自致：本节所在的 f37 `spec.md`/`tasks.md` append；5 条外部：f27/f29/f34/f36）。
- 刷新后：`drift=0`、H-01 0、H-02 0（140 次重算）、coverage 44/44、伪 0、伪造 0、fold A/B true、`verdict=PASS`；文档聚合 `sha256:194c3a9d…`；**claim 数值与 30/13/1 计数不变**。
- 留痕：`h14/d/refresh_after_drift.json`；CP：`h14/e/checkpoint/CP-F37-SYS.md §七`。
- **结构性提示**：f37 两篇 task 锚点引用 f37 四锚自身为证据 → 任何四锚 append 都会自致漂移（缓解三选项见 CP §七）。

---

## 十九、f37 MDLT 补齐批（2026-11-04，append-only）

> 触发：人类 2026-11-03「f37 若过饱和机械化与 MDLT 未都通过，就做干净；若只剩人类座签，登记到集中活测表」。
> 本批由主线程直做（未新拉子代理；`task_id` = 当前不可判定，按 rules-7 不臆造）。证据 = `test_reports/f37/hsg/mdlt_20261103/`。

| 项 | 三值 | 证据 |
|---|---|---|
| H-13d live（真实产品回合） | **已闭合（机器面）** | `h13d_live.json`（sent=1 / turns=1 / 核侧 nonce+assistant+read / archive 86 / 五视图 / 受保护面不变） |
| C-HSG-16 S1 真实锚点登记 | **已闭合** | 92 current（86 legacy + 6 新）；三桶 62/12/12；status 74/8/4；账本 10,357 行 |
| C-HSG-16 S2 真实信号链四边界 | **已闭合** | 四边界各 1 次 push；卡含 meaning/action |
| C-HSG-16 S3 非 OK 卡 | **已闭合** | 真实锚点内容 + temp active 投影；items/meaning/action 齐全 |
| C-HSG-16 S4 零上下文模型 | **已闭合** | `general` 子代理 `ses_e5d3f0267ffecM4hXuRSdSTFE1` → 「补齐 f37/b7::closure」 |
| C-HSG-16 S5 产品自动接线 | **模块0 已接线（2026-11-04，§二十）；cherry 未写** | 详见 `test_reports/f37/hsg/s5_wiring/`；§十六历史扫描已由 §二十更新 |
| H-11 B 本地 harness | **不再是唯一证据** | 由 H-13d live + C-HSG-16 live 取代；本地 harness 仅保留回归 |

- **红先证/自检**：10/10 RED + 10/10 GREEN；`selfcheck.ok=true`。
- **as-of 漂移**：producer 期望 86、当前 92 → fail-closed；H-05 baseline 8 文件 hash 漂移 + draft evidence 漂移。分发前复跑。
- **未闭合/接续**：S5 产品接线（机器缺口）；H-14f 人类审阅；C-HSG-6 人类复核；C-HSG-12 真实迁移；F37 最终闭合。**H-13d 只剩人类座签；C-HSG-16 判据子项已绿但产品自动接线不是人类活测。**
- **资源/清理**：12.71 → 最低 10.64 → 12.99GB；dev-25 精确 PID 清理（5198/9358/23358 closed；4096=25096 / 8770=14112 owner 不变）。

---

## 二十、f37 S5 模块0 四边界接线（2026-11-04，append-only）

> 触发：人类 2026-11-03/04「f37 S5 模块0 + cherry 均接线」；cherry 逐文件核对 `AGENTS.md §4.2.1`，本批不写 cherry。
> 变更档：`.trae/documents/20261104_模块0_HSG四边界信号接线.md`；证据：`test_reports/f37/hsg/s5_wiring/`。

### 20.1 子代理台账（rules-7-a §四）

| description | subagent_type | actual_agent_id | 第二落点 | status |
|---|---|---|---|---|
| 星座 UI 只读查证 | `general` | `ses_e5abf50a6ffeR1UxvGaQxA7Fo7` | `test_reports/f37/hsg/ui_audit/REPORT.md` | 已完成（只读） |

### 20.2 任务结果

| 项 | 三值 | 证据 |
|---|---|---|
| 模块0 `session_start` 接线 | **已接线（机器面）** | create_session + `session.created`；去重/子会话过滤 |
| 模块0 `session_resume` 接线 | **已接线（机器面）** | 进程内首次向非本进程创建会话发 prompt |
| 模块0 `pre_closure` 接线 | **已接线（机器面）** | `GN-004` / `anchor.handover_status=已闭合`；卡片随提交结果回传 |
| 模块0 `pre_high_risk` 接线 | **已接线（机器面）** | `contract` / 破坏性 tool 权限询问；权限事件入下一轮 prompt |
| 单元 + 契约测试 | **12/12 通过** | `junit_u0_hsg_signal.xml`、`mechanism.json` |
| 红先证 / 器械自检 | **6/6 RED + 6/6 GREEN；instrument_ok=true** | `redfirst_selfcheck.json` |
| 生产调用方 | **1**（`u0_hsg_signal.py`） | `production_callers.json` |
| 真实桥 + mock 核集成 | **通过** | `POST /api/session` → `/api/hsg/signal/log` 含 `session_start` |
| cherry 接线 | **未写（返回闸门包）** | 模块0 已满足四边界；E/A 组授权未满足 |
| 星座 UI | **部分** | `test_reports/f37/hsg/ui_audit/REPORT.md` |
| live | **未跑** | 未走 live，故无 MDLT v2 前置门/offset/清理项；残余登记 |

### 20.3 未闭合 / 闸门包

1. **cherry live UI loader / 冻结 `new_standard_v2` 风格**：需 E 组（HsgEntry/hsgHost/AgentContent）写权 + A 组集成叶 token；`src/renderer/src/assets/**` 未列名。
2. **agent 实时可见性**：`pre_high_risk` 权限事件当前只记录 + 入下一轮 prompt；实时注入需核/桥契约面变更（未授权）。
3. **真实活跃 anchor/v1 集 = 0**：非 OK 卡的产品可见效果待真实活跃集或人类窗口；不影响四边界触发判据。
4. **F37 最终闭合**：仍需 H-14f / C-HSG-6 / C-HSG-12 / 人类签收。
5. **共享桥 8770 未重启**：本批按人类约束不重启共享核 4096 / 桥 8770；当前共享桥进程仍跑旧码，**新接线在下次受控重启后才在生产进程生效**（机器证据来自私有桥 + mock 核，不代表共享桥已加载）。
6. **GN-004 独立审查**：本批未跑（非 [V] 节点；如上级要求交付前审查，需单独拉起）。

---

## 二十一、f37 HSG 四边界 live + H-13d v2 复跑（2026-11-04，append-only）

> 共享桥 8770 新码 PID 23416（16:26 受控重启）已加载模块0 接线；本叶 offset 37 真实 dev live。
> 证据：`test_reports/f37/hsg/live_20261104/`；变更档：`.trae/documents/20261104_模块0_HSG四边界live验证.md`。

### 21.1 任务结果

| 项 | 三值 | 证据 |
|---|---|---|
| 四边界 live（模块0 接线生效） | **已闭合（机器面）** | `hsg_live_v2.json.boundary_log_delta`（session_start / session_resume / pre_closure / pre_high_risk 各 1）+ `boundary_cards`（meaning/action 齐全） |
| H-13d v2（真实产品回合） | **已闭合（机器面）** | 核 `ses_e5a2295f2ffeQOmqjd9aEFyfl9`：user nonce + assistant + `read probe_input.txt`；archive 86；五视图 87/88/173/87/88；受保护面本回合不变 |
| 红先证 / 器械自检 | **11/11 RED + 11/11 GREEN；instrument_ok=true** | `redfirst_selfcheck.json` |
| 星座 UI | **部分** | `ui_check.json`（基础组件/挂载/alias 已实现；冻结风格/live/真实语料未产品化；未写 cherry） |
| 清理 | **PASS** | `cleanup.json`：5210/9370/23370 FREE；4096=25096 / 8770=23416 / 23333=26436 不变；offset 36 未触 |

### 21.2 四边界逐条

| 边界 | 触发方式 | 会话交叉 | 卡片 |
|---|---|---|---|
| session_start | 真实产品建会话（bridge POST /api/session） | H-13d 会话 | ok/nominal + meaning/action |
| session_resume | 产品桥向既有真实 eureka 会话首轮 prompt（模型回显 nonce） | `ses_e5ccc149dffeKiglk4dBxhruPr` | ok/nominal + meaning/action |
| pre_closure | 真实治理 submit（GN-004，observer 校验前） | 真实产品会话 | ok/nominal + meaning/action |
| pre_high_risk | 真实治理 submit（contract，observer 校验前） | 真实产品会话 | ok/nominal + meaning/action |

### 21.3 未闭合 / 边界

1. `pre_closure` / `pre_high_risk` 为最小测试信封触发（observer 后 governance 校验拒绝，零账本副作用）；非人类裁决链完整回合。
2. 真实活跃 `anchor/v1`=0，四卡为 OK 空态；非 OK 卡产品可见效果待真实活跃集。
3. 权限 `permission.asked` 路径未自然触发（当前权限配置默认放行）。
4. cherry 未写（E 组只读避让 / A 组集成叶 token / `assets/**` 未列名）；产品 UI 未消费模块0 端点。
5. F37 最终闭合仍待 H-14f / C-HSG-6 / C-HSG-12 / 人类签收。
6. `.anchors` 当前 94（bundled snapshot archive 86，漂移如实登记）；并行 f25/f26 在更早窗口有写入，最终运行窗口 delta 为空。

---

## 二十二、2026-11-08 W3-H 裁决落账与 W7-1 排期（F37-2..F37-8；append-only）

> **性质**：执行面登记。**不跑 live / 不跑 T3 / 不写 `.anchors` / 不代签人类**。口径定形见 `spec.md §二十`；结构见 `topology.md §十九`；证据映射见 `checklist.md §十二`。

### 22.1 逐项落账

| ID | 人类裁决 | 本批动作 | 三值 | 证据 / 入口 |
|---|---|---|---|---|
| **F37-2** | A（86 id 集） | 锁定 86 + 8 排除（as-of 94；实测 99/13，新增非 legacy 不进封存）+ as-of；不改分类 | 已落账 / 人类复核未发生 | `h05/legacy_classification.json`；`ledger/s_b1_h14f_package §五.3` |
| **F37-3** | **B（重跑 T3）** | **排 W7-1**；不伪跑 T3 / H2 | **已排期 / 未执行** | `h12/**`、`live_20261104/**`、`s5_wiring/**`、`ch1/**`、`ch2/**` |
| **F37-4** | 授权 | 封存/回滚**窗口提案**；不真删/不移/不覆盖 | 授权在案 / 窗口未开 | `h05/ARCHIVE_PLAN.md`、`seal_anchors.py`、`h12/migration_dryrun.json` |
| **F37-5** | 接受 | 根级扁平 1.0.0 与目录 1.1.0 并存登记；删除另授权 | 已接受登记 / 无删除 | CP-F37-SYS §九 残余 |
| **F37-6** | 94 新基线 | **94 裁决基线 / 86 封存对象双列**；封存对象=86；**实测 99（+5 漂移）** | 已落口径 / 待重绑 as-of | `volume_04 §二 F37-6`；`s_b1 §五.3`；本叶只读 `.anchors` 计数 |
| **F37-7** | X（活跃集窗口 + 活性样例） | **设计**；未造窗/未跑 | 设计就绪 / 未执行 | `topology.md §19.2` |
| **F37-8** | X（补建 note） | 确认 note 落盘 + 补建者登记 | **已确认** | `note.md`（追加前 10350B，2026-11-07 10:48，S-E1 补建） |

### 22.2 F37-3 · W7-1 排期（唯一执行口径）

```
W7-1（f37 终闭）
  前置：F37-4 W-seal 真实窗口（或证据冻结+token）
      + C-HSG-6 人类复核 86 id 集
      + 后续证据清单（C-HSG-16 live / S5 模块0 / CH-HSG-1/2）
  执行：新 T3（GN-004；四锚全文 + documents + note 不限读；P0/P1/P2）
  收口：H2 人类签收（人类发生，agent 不代签）
```

- **不得**用旧 T3（2026-10-30）代新证据；**不得**在本静态叶宣称 T3 已跑或 H2 已签。
- **停止/回退**：前置不满足 → 不进入 W-t3；登记「当前不可判定」，不压 V6。

### 22.3 F37-6 双列（执行口径）

- 文档/汇报一律并列写：**「94 裁决基线 / 86 封存对象」**；**2026-11-08 实测 = 99 JSON（+5 漂移），作为漂移事实登记，不作封存数**。
- 封存脚本/窗口**只对 86 legacy id 集**操作；13 非 legacy（含新增 5）显式排除。
- 任何把**封存对象**改为 94/99 的动议 → **条件升 R**（不可逆归档范围）；本叶不触发。
- F37-4/F37-7 窗口前须**重绑 as-of 基线**（不改变封存对象 86）。

### 22.4 F37-7 活性样例（设计摘要）

- 见 `topology.md §19.2`；执行前置 = 窗口 token + Homura 写权 + 基线快照 + 与 W-seal 排序。
- 判据：活跃数 >0 / validate / readback·fold==replay / UI 五视图 / 受保护面无漂移 / 清理；每判据红先证。
- **未执行**。

### 22.5 F37-8 note（确认）

- `note.md` 存在（**追加前** 10350 B，2026-11-07 10:48；本节追加后 mtime 2026-11-08）；补建者 = 2026-11-07 S-E1 静态记账叶；含三段交接 + 五字段。
- 不以 `current-note.md` 替代；本叶未写 current-note。

### 22.6 未落 / 待人类

1. F37-3 T3 重跑 + H2 签收（W7-1）；
2. F37-4 真实封存（窗口 token + U1 + 分类批准）；
3. F37-7 活跃集窗口（Homura 写权窗口）；
4. C-HSG-6 人类复核 / H-14f 人类审阅 / F37 最终签收。

### 22.7 不宣称

接受 ≠ 闭合；授权 ≠ 执行；提案 ≠ 已落锚；排期 ≠ 已完成。**H-14f / C-HSG-6 / C-HSG-12 / F37 最终闭合均未发生。**

---

## 二十三、2026-11-19 B1 台账（append-only）

> **本条覆盖旧状态（仅追加）**：§二十二 止于 2026-11-08 W3-H；2026-11-19 实际批次为 `full_authorization`（`contract_v2`/`geass_landing`/`prompt_v2`/`w1`/`v2_chain`）与 `migration_v2/{b0,b1}`。task_id 逐字来自 task 工具返回（拉起方捕获）；未捕获即写「当前不可判定」。
> 本 scribe 只写四锚+note；未写产品码 / `public/` / `.anchors/**` / `current-note.md`。

### 23.1 执行台账

| # | 批次 / 节点 | subagent_type | actual_agent_id（逐字） | 交付物 | 三值 | 证据 / 备注 |
|---:|---|---|---|---|---|---|
| 1 | `geass_landing`（contract v2 落盘） | Geass（治理族） | `ses_e0e10b839ffeouQwKbURA6gZ00` | public 3 件 v2 + CHANGELOG | **已闭合（契约落盘级）** | `full_authorization/geass_landing/REPORT.md`；60/60 绿 + 60/60 红；≠ 产品闭合 |
| 2 | `prompt_v2`（三份落盘） | general（叶） | `ses_e0decfed8ffelMRUEtiMYg46hY` | Homura prompt v2 ×3 | **磁盘=已闭合；运行时=已确认 v2（post-restart）** | `prompt_v2/LANDING_REPORT.md`；hash `bc52c625…6141`；Homura 本体报告九节结构 |
| 3 | `w1`（生产接线组） | general（中层） | `ses_e0e64d5a6ffe3zsp1uiKvanNKP` | 接线代码 + 组内测试 | **代码/组测=已闭合（边界内）；生产加载=已加载（post-restart）** | `w1/REPORT.md`；桥 PID 29264 / `prokaryon_tool.enabled=true` / `leaf_provider=wired`；live/model 未证 |
| 4 | `w1` 独立验证 | general（独立叶） | `ses_e0e304650ffeG6g6r3cebXnUip` | `INDEPENDENT_VERIFY.md` | **PASS（边界内）；契约 gate 结论=已被覆盖** | 验证窗 11:19–11:45 早于 Geass 落盘 |
| 5 | `v2_chain`（双读链） | general（中层） | `ses_e0dd22d58ffeQKmdPtCCljNlQn` | 双读端到端证据 | **证据齐备 / 待人类裁决=未闭合** | `v2_chain/REPORT.md`；GN-004 CAUTION-PASS；UI 四区 DOM 未执行 |
| 6 | `migration_v2/b0` writer | general（叶） | `ses_e0d7d0471ffecQ6wWdZj1Me5Lm` | builder/check/redgreen + staging 3 篇 | **已闭合（pilot 级）** | `b0/B0_REPORT.md`；64 checks / 6 red；源 SHA 3/3 不变 |
| 7 | `migration_v2/b0` Homura 审查 | Homura（治理族） | `ses_e0d6f5922ffefn7pvYXYVcno0p` | 只读正式化审查 | **ACCEPT_FOR_PUBLISH（附条件）→ 条件已在 B1 执行；`.anchors` 未写** | `B1_PUBLISH_REPORT.md §2` |
| 8 | `migration_v2/b1` 发布 | general（中层，发布组） | `ses_e0d230309ffeK8BrL8xoDRzGl3` | 44 篇 v2 header + 证据 | **发布完成（发布级）；H-14=未闭合** | `b1/B1_PUBLISH_REPORT.md` |
| 9 | `migration_v2/b1` 独立复核 | general（独立叶） | `ses_e0d13aa88ffeJI6B0jG820DjDj` | `B1_INDEPENDENT_PUBLISH.json` / `state44_independent_v2.json` | **PASS（diff=0）** | §8；oracle 复核 APPROVE |

### 23.2 三值小结

- **已闭合（批次级，绝非 H-14/F37 闭合）**：contract v2 落盘、prompt 磁盘落盘、W1 代码/组测、B0 pilot、B1 发布与独立复核。
- **未闭合**：H-14f 签收、B2/B3 迁移、生产 UI 数据源、`probe_v3` 重基线、W1 live/model 三方对账、`v2_chain` 人类裁决。
- **当前不可判定**：W1 live/model 三方对账未跑（运行期加载已确认）。

### 23.3 未闭合项（显式）

1. **H-14f 人类签收未发生** → 不宣称 H-14 / F37 闭合。
2. **B2 / B3 未迁**；生产 UI 数据源未接。
3. `probe_v3` FAIL 10/463 全为旧预期（D-T5），待重基线。
4. f31 owner 未确认；`V=unknown` 44 为 assert_status 原文结果。
5. W1 运行期已加载（post-restart）→ 新路由 / flag / 身份探测按已加载判定；live/model 三方对账仍未证。
6. prompt v2 运行时已确认 v2（Homura 本体报告九节结构；文件 hash 一致）。
7. `v2_chain` UI 四区 DOM 未执行（禁 dev/live）。

### 23.4 不宣称

发布 ≠ H-14 闭合；契约落盘 ≠ 生产生效；prompt 落盘 ≠ 运行时生效；代码/组测收口 ≠ live 证明；独立复核 PASS ≠ 人类签收。

## 补正（2026-11-19 post-restart）

> 仅修正 §二十三 台账/小结中的 W1、prompt 运行期陈旧句；B1 44/44 与 root `3af74ba9…`、counts、0 violations 未改。
> 旧→新：W1「生产加载=当前不可判定 / `UNDECIDABLE(not_loaded)`」 → **已加载（post-restart）**（桥 PID 29264；`prokaryon_tool.enabled=true`、`leaf_provider=wired`、`hsg.snapshot`/`pending` 200）；prompt「运行时=未闭合 / hash 未验证」 → **运行时 v2 已确认**（九节）。
> 未改历史段：§二十/§二十一（2026-11-04 共享桥 8770 未重启）、§二十二（2026-11-08 W3-H）原文保留。
> 残余：W1 live/model 三方对账未跑；H-14f / B2 / B3 / 生产 UI / `probe_v3` / f31 owner / `v2_chain`。
