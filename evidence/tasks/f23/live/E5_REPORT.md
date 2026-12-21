# f23 · E5 执行报告（人类审查 35 条响应 · 收口）

> **日期**：2026-10-16/17 ｜ **依据**：`ledger/human_review_20261016b.md`（35 条原文）+ 人类问答决议（4 项结构决策）｜ **方案留痕**：`ledger/e5_response_plan.md`
> **三值**：**已闭合**（35 条全响应；GN-004 T3 审查结论见 §五——**待补**）

---

## 一、验证实证（4/6/8/17 条）

| # | 实证 | 证据 |
|---|---|---|
| 4 | 核 question 工具 `multiple`✓/`custom`✓；**字段漂移缺陷实锤**（核发 `multiple` vs 渲染层必填 `multiSelect` → parse 必失败）；U6 卡缺补充位；末问纪律缺失 | 会话 `ses_eba4ecf9dffeZ2JebcY2wwZoPD`（`f23_evidence/QPROBE/`） |
| 6 | **治理 subagent 可被拉起全通**（f23test→Geass `ses_eba52d438ffeeqNAUmAOy3f2hj` / →Homura `ses_eba52a96dffeJJQq6LdmHGgB25` / GN-004→Homura `ses_eba5285baffeTb160SEbMjsZVp`）；Geass 有 skill 工具（GT4 加载成功） | `f23_evidence/GTS/` |
| 8 | 机制在 rules-7 §〇/§七（f23 新增）；rules-0 §四-4 原则层缺口 → 已补「委派倾向（默认下沉）」 | 文稿 diff |
| 17 | 平台零缺陷；rules-7 §一/§七-6/§八「不得直拉」单边表述 → 修正为完整口径（治理通道对任意执行者开放） | 文稿 diff |

## 二、35 条响应矩阵（终态）

| 条 | 处置 | 落地 |
|---|---|---|
| 1/2/3/5/7/9/10/11/12/13/14/15/16/17a/18/19 | v7 化清扫 + 语义改写 | **V7a 批**：rules 九本残留=0（v6/继承自/notify_user/解锁/暂名/表C/plan/双文档）；rules-0 public 段直写化、§四-6 无状态裁决、§7.3 提呈末问纪律；rules-5 人机双向可读 + §6.2 调用指引；rules-8 结构重写 |
| 4 | 协议层 + 渲染层修复 | rules-0 §7.3；`types.ts` 字段兼容 + U6 卡补充位——**红先证**（7 败）→ 修复后 17 绿 + 回归 71 绿 + typecheck 0（`v7d_red.log`/`v7d_green.log`） |
| 6/17 | 验证 + 描述修正 | GT 矩阵（3/3 拉起成功）；rules-7 修正落地 |
| 8 | 补委派倾向 | rules-0 §四-4（+ rules-7 机制指针） |
| 20 | 锚点落点重构 | `.eureka/.anchors/` 主收纳建立（specs/documents/state/craft/.anchor-drafts + README 路由）；rules-0/5/6/7/8 落点更新；开发侧不跟（另批） |
| 21/23 | 七原则删除 | V7b（Geass 83→72 / Homura 126→140） |
| 22 | 可读性裁定 | V7b Homura 新增节（人机双向可读 vs 机读优先，指针 rules-5 §5.1） |
| 24 | 三族精炼化重写 | V7b（对照 GN-004 协议式；MD5 双落点全等） |
| 25 | GN-004 点名强化 | V7b GN-004 §6.1（spec 套件→必须先点名加载 `gn004-eurekaspec-review`；含未落位降级） |
| 26 | 锚点净化职责 | V7b Homura 新节（沉重提醒不阻断 + 任务即净化→先点名加载 `X1-anchor-purification`） |
| 27 | TSL 定名 | `M4-tenstoneheartslaws`（石心十人之律/TSL）；尾部元污染迁 HISTORY |
| 28 | M4/X1 元污染清扫 | V7c-2（版本标/来源/修订记录 → HISTORY；保留项逐条登记） |
| 29 | 编号重组 | 四系（S/G/M/X）14 件改名 + 196 处引用同步 + `renumber_map.md`（含不对称项） |
| 30/31/32/33/35 | 融合归档 | s0201→G1 生成卡（§E）；s0301→G2 模板宏骨架卡（§E）；两原件 `.eureka/archive/skills/` |
| 34 | S5 description 重写 | V7c-2（354 字符，交付/规划召回式） |

## 三、V7 批证据索引

| 批 | agent id | 证据 |
|---|---|---|
| V7a-r1/2 | `ses_eba43b1a1fferVA116AaZEq09p` | HISTORY §五 + `snapshots/V7a_pre_rules1-2/` |
| V7a-r3/4/6 | `ses_eba43af21ffek2fp5KJuZrhE6L` | HISTORY §五 + `snapshots/V7a_pre_rules3-4-6/` |
| V7a-r5 | `ses_eba43ab12ffe8PhiB8NjMJ1Jlh` | HISTORY §五 |
| V7b | `ses_eba2be441ffe0viuU5oYOQEfHr` | `snapshots/V7b_pre/` + 双落点 MD5 |
| V7c-1 | `ses_eba2bf53cffexCY4RNgGAjJVwT` | `snapshots/V7c1_pre/` + 196 处清单 |
| V7c-2 | `ses_eba19a79fffekZ5fiSfbp7B3e3` | `snapshots/V7c2_pre/` + HISTORY §五 |
| V7c-t（模块3 测试） | `ses_eba19a3b0ffebkUa3wj0cpzLJk` | `snapshots/V7c-tests_pre/`（54/54 绿） |
| V7d（question 卡） | `ses_eba010817ffeo9hKx93sBFA5ag` | `snapshots/V7d_pre/` + 变更档 |
| 模块3 测试断言对齐 | （同 V7c-t） | `pytest_pre_change.txt` / `post` |

## 四、残留与转入后续批次

- **4c**：核原生 question 桥接渲染出口——**实证**：外部可见面（HTTP 列表 / DB / SSE）均无 pending 寻址途径（见 §五）；eureka 主链现状 = 观察 / 记录；渲染出口设计 = **待议项**（呈人类）。
- **E4 未覆盖 3 项**（G2b/G3a/G3c——装置限制，见 E4_REPORT §五）不变。
- **f25 待落件**：`gn004-eurekaspec-review` / `kongming-spec-forge`（暂名）、`s0101-03`、`eureka-migration`——映射表 §三 不对称项已登记。
- **开发侧重排**（锚点落点跟随）：独立迁移批另议（人类裁决③）。

## 五、GN-004 T3 独立审查结论（会话 `ses_eb7f2e6e4ffemd5vMrtKP2v4rw`）

**结论：警示放行（CAUTION-PASS）**——无 SOFT_BLOCK。核心抽查全过：① rules 九本残留=0（**含器械自检：正对照证明判据非恒真**——编码问题首轮不采信、UTF-8 复算）② 双落点 MD5 三对全等（**含非自比证明**：改前副本比对）③ 14+2 目录与映射表逐项一致 ④ `.anchors` 结构齐备（内容空=预期态判定）⑤ 变更档齐备（**红/绿/回归日志数字逐项独立复算一致**；产品实体在场核验）。

**观察项（已全部修正，2026-10-16）**：A 基线状态过期 → `e5_response_plan` 状态列终态化 + 标注权威指向 `tasks.md`；B V7a 主线程 4 本（rules-0/5/7/8）无改前快照 → 回滚口径登记（HISTORY 为准）；C HISTORY `trae` 口径 → 补「`.trae/` 路径引用豁免」句；D `.anchors` 骨架 → README 状态注 + plan §五 V7e 标注。

**未独立验证项（登记）**：① 三族 prompt 内容逐字质量（GN-004 仅做 MD5）② prompt 运行时 wiring ③ archive sha256 复算 ④ 通道 B（见下）⑤ 35 条逐条映射复算 ⑥ tasks.md 全文交叉 ⑦ GT 会话 db 深查。

**GN-004 建议 5（通道 B 补跑）执行记录**：API 面补证完成——核 question 调用实锤（tool part `multiple:true`，二次证据），**但** HTTP 列表端点（`/question`、`/api/session/{id}/question`）为空、DB event 表无 question 事件、SSE 订阅（180s）未见 `question.asked`——**核原生 question 的 pending 在外部可见面「寻址不可得」** → 即 **4c 缺口的实证**（eureka 主链对核原生 question 现为观察/记录态；渲染出口需设计）。UI 级端到端（渲染+交互+回传）依赖 Cherry 运行时 → 列**人类活测指引**：起 Cherry dev →（普通会话）令核 agent 使用 question 工具提问 → 查看提问卡渲染（多选 Checkbox）/自定义输入/提交；治理请示类 → U6 卡「补充说明」输入位。组件级渲染正确性已由 V7d 测试锁定（真实核格式 input → 渲染断言）。

## 六、三值总结

- E5 响应执行：**已闭合**（35/35 落地；证据链齐备：快照 + HISTORY 登记 + 红先证/对照 + 测试全绿）。
- f23 支线：**未闭合**（E5 执行线与审查线均完成；**待人类最终审查**——含：① 三族提示词呈审〔`.eureka/agents/{Geass,Homura,GN-004}/prompt.md`，V7b 变更点见 §二〕② 4c 待议 ③ 残留清单确认）。
