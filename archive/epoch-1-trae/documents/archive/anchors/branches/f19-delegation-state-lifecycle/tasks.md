# Tasks —— F19 委派状态与子会话生命周期（深化版）

> 支线内部任务明细。依赖：`→`；并行：`[P]`；价值判断：`[V]`（触发 GN-004 + AskUserQuestion 双重闸门）。机械活测 API：`d:/eureka_agent/deepseekapi.md`。
> 进度/交接写本目录 `note.md`。渲染类判据 = F16 真值证据采集（F16 已就绪 2026-10-05；资产见 spec §1.3 补齐登记；未采集前不得机测顶替闭合）。
> 批次编排依 spec §五；判据 V/R、E51-c 约束 C1~C5、待补项 P-1~P-8 依 spec §一/§四。
> **子任务分组标注**：`[非F16]` = 机测可先行部分；`[F16真值]` = 须接 F16 资产采集真值证据（已就绪）。
> **〔2026-10-05 重建登记〕**：本文件曾因主线程 PowerShell 编码事故（GBK 读写）损坏、按已知终态重建（原文 + 已落 edits + Task 0/1 回填）；教训已登记 note.md（原文 → 归档 12 §B1）。

---

## 一、非 F16 依赖部分（可先做，不等 F16）

- [x] **Task 0（基线）: 证据复核与口径基线** `→` 无 —— **已闭合（2026-10-05）**（CP0 三项判据达成：N-1=红（结构性缺口存在）/ N-2=绿（有界滞留≤30min，非永久）；四脚本骨架 py_compile 全过；E51-c 评估初稿落盘；主线程已核验产出）
  - SubTask 0.1~0.4 明细（逐条 [x]）→ 归档 12 §B2.1

- [x] **Task 1（E3）: 状态词表三源统一 + id 空间归一（支线基线·先行）** `→ Task 0` —— **已闭合（2026-10-05）**（V3.1~V3.3 全绿；CP1 口径统一跃迁达成；V3.4/R3 按拆批归 Task 2 回填）
  - SubTask 1.1~1.6 明细（逐条 [x]）→ 归档 12 §B2.2

- [x] **Task 2（E1）: 委派失败误显修复** `[P]` `→ Task 1` —— **已闭合（2026-10-05）**（SubTask 2.1~2.8 全绿；R1~R4 消融回红齐全；C1~C5 逐条通过；第三态 token = `MessageBlockStatus.UNKNOWN`；V1.1/V1.2 上屏部分待 Task 6 采集）
  - SubTask 2.1~2.8 明细（逐条 [x]）→ 归档 12 §B2.3

---

## 二、F16 就绪后二次深化部分（F16 已就绪 2026-10-05）

- [x] **Task 3（E2）: 滞留「正在委派」收敛** `[P]` `→ Task 2` —— **已闭合（2026-10-05）**（SubTask 3.1~3.5 全绿；R1~R3 齐全含真实拆缝消融；G1 守护扩展=运行证据门；V2.1/V2.4 上屏待 Task 6 采集）
  - SubTask 3.1~3.5 明细（逐条 [x]）→ 归档 12 §B2.4

- [x] **Task 4（E4）: 子会话视图重复渲染消除** `[P]` `→ Task 2` —— **已闭合（2026-10-05）**（SubTask 4.1~4.6 全绿；R1~R3 齐全；SB5 回归基线绿；V4.1/V4.2/V4.3 上屏部分待 Task 6 采集）
  - SubTask 4.1~4.6 明细（逐条 [x]）→ 归档 12 §B2.5

- [x] **Task 5（E5）: 空白会话消除** `[P]` `→ Task 2` —— **已闭合（2026-10-05）**（SubTask 5.1~5.5 全绿；新建路径改「首内容帧物化」零内容回合零足迹；V5.1 Δ 触发侧/V5.4 整体待 Task 6 采集）
  - SubTask 5.1~5.5 明细（逐条 [x]）→ 归档 12 §B2.6

- [x] **Task 6: F16 复核与二次规划** `→ Task 2,3,4,5` `[F16真值]` `[V]` —— **采集全达成（2026-10-05，前批+e6b+e6c 三批）**（V1.1 live+restored/V1.2/V2.1/V2.4/V4.1/V4.2/V4.3/V5.1/V5.4 全绿或达成；case2 标定 94s 落地；S8 帧轴绿；产品级发现 3 条登记归 Task 7 呈人类）
  - SubTask 6.1~6.5 明细（逐条 [x]）→ 归档 12 §B2.7

- [x] **Task 9: 追修二批（人类 2026-10-06 终裁复呈裁决）** `[P]` `→ Task 8` —— 裁决原文「F19 维持不闭合，继续追修」（2026-10-06 时点；后经收口修正批〔Task 10〕+ 收口登记/终裁复呈〔Task 11〕→ **人类 2026-10-07 终裁「批准闭合」**，本链全闭合）
  - SubTask 9.1~9.5 明细（逐条 [x]）→ 归档 12 §B2.8

  - [ ] SubTask 9.6: 收口修正批（重派；**口径更正 2026-10-07：范围 = O2/O3/O4/O5/O7 五项**）→ 收口登记 → **复呈 F19 终裁**（含 P2c s0601 授权请求 + craft H4）——**已转正式规划 = Task 10~12（见 §四）**

- [x] **Task 8: 追修批（人类 2026-10-06 授权）** `[P]` `→ Task 7` —— **R1/R2 已闭合（2026-10-06）**
  - SubTask 8.1~8.3 明细（逐条 [x]）→ 归档 12 §B2.9

---

## 三、收口

- [x] **Task 7: 收口** `→ Task 0~6` —— **执行毕（2026-10-05；终裁 = 批准闭合〔2026-10-07〕）**
  - SubTask 7.1~7.3 明细（逐条 [x]）→ 归档 12 §B2.10

---

## 四、协同后收口规划（2026-10-07；F20×F19 协同共识落地）

> 依据：`.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md` §九~§十一（两线共识达成，无讨论级遗留项）。本节为规划落盘（零产品代码、零进程操作）；**执行已完成 = 2026-10-07（Task 10 已闭合；Task 11 执行面完成 = 含 craft 批2 通道审查；终裁复呈已呈报 → 人类终裁 = 批准闭合〔2026-10-07〕）**。

- [x] **Task 10: 收口修正批（GN-004 观察项 O2/O3/O4/O5/O7 处置）** `→ Task 9` —— 证据/文档/craft 级（零产品代码）— **已闭合（2026-10-07；subagent ×4 [P] + 主线程 O2）**
  - SubTask 10.1~10.5 明细（逐条 [x]）→ 归档 12 §B2.11

  - （O1/O6 已处置：台账补行 + checklist §十 补录）
  - （GN-004 规划审查观察项并入：O-2 口径统一〔五项〕/ O-3 首跑叙事如实化 / O-4 留痕登记 / O-5 checklist 补齐——2026-10-07 已处置；O-1 见 10.2 修订）
- [x] **Task 11: 收口登记 + F19 终裁复呈** `→ Task 10` — **已执行（2026-10-07）**
  - SubTask 11.1~11.4 明细（逐条 [x]）→ 归档 12 §B2.12

  - [x] 终裁结果：**人类 2026-10-07「批准闭合」⇒ F19 主线闭合**（闭合登记 = note §六 + `.trae/documents/20261007_模块0_F19闭合登记.md`；挂起 = P2c / craft H4 / 呈裁项）
- [ ] **Task 12（条件批）: P2c 实施（question 穿透设计增量）** `→ s0601 + 人类授权` —— **未授权不启动**；触 `public/**`（U6 第三 source + U0 拦截挂 E58 + 四轴寻址 + 答复回传路由；设计报告 = `20261006_模块0_F19R3b能力穿透放开.md` §P2c）
- [x] **协同登记（F20×F19，2026-10-07）**：共识达成（F20 采纳修正 3 + 建议 7）；跨线不变量（写者分权 / 30s 零回退 / R4a 受 R2 原守卫）；零文件级等待；唯一未来串行点 = P2c。详见 spec §十 + note 协同记录。

---

## Task Dependencies

- Task 0 无前置（先做）；Task 1（E3 口径基线）先于 Task 2/3。
- 串行链：`Task0 → E3(Task1) → E1(Task2) → E2(Task3)`。
- [P] 组（依 spec §五批次）：
  - 批次2 [P]：Task 2（E1）∥ Task 4（E4）——文件级不相交。
  - 批次3 [P]：Task 3（E2）∥ Task 5（E5）——共享文件均落在不同批次（跨批文件级串行）。
- Task 6 依赖 Task 2~5，且需 F16 就绪（✅ 已就绪）；Task 7 依赖全部。
- 收口尾部（2026-10-07 协同后）：`Task 9 → Task 10（证据/文档/craft）= 已闭合（2026-10-07）→ Task 11（登记 + GN-004 收口批 + 复呈 + craft 通道审查）= 已闭合（2026-10-07）→ 人类终裁 = 批准闭合 →（条件）Task 12（P2c，待 s0601 + 授权）`。
- ~~单批并行上限 2（`rules-0 §四-4`）~~（2026-10-05 人类授权解锁并行上限；仍按批次编排执行）。

---

## subagent 执行台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| Task 0 基线 | — | general | N-1/N-2 复核结论 + 四类复现脚本骨架 + E51-c 回归评估初稿 | `ses_ef5a9f1f4ffe5k4OH7A6Q23bff` | `note.md` + `.trae/documents/20261005_模块0_E1委派误显与E51c回归.md` + `test_reports/f19_live/` | 本支线启动点 | 已完成 |
| Task 1（E3） | P1 | general | 词表三源一致 + id 空间归一 + V3.4 拆批结构 + V3.1~V3.3 判据 | `ses_ef56c03adffeVmmEnlIPWC6QzE`（previous_id=`ses_ef58c101effe4Im7siTai38R65`；retry_count=1；failure_reason=网络异常中断且残留半成品，重拉时红复现确证后续做） | `note.md` + `.trae/documents/20261005_模块0_F19E3状态词表三源统一.md` + `test_reports/f19_live/e3_*` | Task 0 完成点 | 已完成 |
| Task 2（E1） | P2 | general | 显式第三态 + 核态覆盖 + 幂等 + C1~C5 回归 + V1.1~V1.5 + V3.4 回填 | `ses_ef4e25ed1ffe3dcQWKDlqLc8Ub`（收尾核验；previous_id=丢失〔批次2首发 subagent 会话中断失联，ID 未捕获〕；retry_count=1；failure_reason=首发会话中断，收尾核验 subagent 先盘点后续做补齐） | `note.md` + `.trae/documents/20261005_模块0_E1委派误显与E51c回归.md` + `.trae/documents/20261005_模块0_F19E1委派误显第三态.md` | Task 1 完成点 | 已完成 |
| Task 4（E4） | P2 | general | 数据层去重 + 首挂载幂等 + 视图 key 收敛 + V4.1~V4.4 | `ses_ef4e1f179ffeyOil2ZRhwj04VY`（收尾核验；previous_id=丢失〔同上〕；retry_count=1；failure_reason=同上） | `note.md` + `.trae/documents/20261005_模块0_F19E4子会话重复渲染.md` | Task 1 完成点 | 已完成 |
| Task 3（E2） | P3 | general | 四子因收敛 + 误清回归 + V2.1~V2.4 | `ses_ef4a1f720ffezbjDnXRqOkx2yX`（previous_id=`ses_ef4bdf2c7ffeyRdu9g5rtHfUjT`；retry_count=1；failure_reason=配额限制启动即失败，零执行无残留） | `note.md` + `.trae/documents/20261005_模块0_F19E2滞留正在委派收敛.md` | Task 2 完成点 | 已完成 |
| Task 5（E5） | P3 | general | 落库层空 assistant 消除 + 消息级抑制 + V5.1~V5.4 | `ses_ef4a1cac1ffeF02zgNL4mx50AP`（previous_id=`ses_ef4bd72c0ffepciso7eCsV8xLP`；retry_count=1；failure_reason=同上） | `note.md` + `.trae/documents/20261005_模块0_F19E5空白会话消除.md` | Task 2 完成点 | 已完成 |
| Task 6 F16 复核 | — | general（采集批 ×3） | 真值证据汇总对账 + 采集结论（前批+e6b+e6c 全达成） | e6b=`ses_ef3dd700cffejQ9ju4VVipHAMx`；e6c=`ses_ef35dc9daffetv3v3sDSS4qJ9U`（前批 id 丢失〔主线程会话中断〕） | `note.md` + `.trae/documents/20261005_模块0_F19E6真值采集与对账.md` + `test_reports/f19_live/{e6_*,e6b_*,e6c_*}` | Task 2~5 完成点 | 已完成 |
| Task 7 收口 | — | GN-004 | 交付前审查结论 + L1~L6 对账 + CP0~CP5 达成 | `ses_ef2ec1a07ffewZTmRS0U9V6Bnc`（交付前审查；L1~L6 对账与 N/O 处置由主线程执行毕） | `note.md` + `主控 spec §三` | 全量完成点 | 已完成（终裁 = 批准闭合 2026-10-07） |
| CP2 前置审查（E1+E4） | — | GN-004 | CP2 审查结论（警示放行，O1~O4 归 Task 7） | `ses_ef4ca8f7cffelAMuOFrf2LqnjT` | `note.md` 审查记录 | 批次2 完成点 | 已完成 |
| CP3 前置审查（E2+E5+整体〔O3〕） | — | GN-004 | CP3 审查结论（警示放行，N1~N6 归 Task 7） | `ses_ef3047985ffe3UJvgB22NcTH7z` | `note.md` 审查记录 | 批次3 完成点 | 已完成 |
| Task 8 R1 去重胜者 | P4 | general | 胜者策略最新终态优先 + 红先证 + 基线复跑 | `ses_ef01351b4ffe0GvvPbchBnApE6` | `20261006_模块0_F19R1去重胜者最新终态优先.md` + `test_reports/f19_live/e7a_*` | Task 7 呈报点 | 已完成 |
| Task 8 R2 覆盖竞态 | P4 | general | 覆盖全量迭代 + Dexie 写通 + 红先证 + 基线复跑 | `ses_ef0131d16ffe2k7We15FJp9W3G` | `20261006_模块0_F19R2覆盖竞态与状态分叉.md` + `test_reports/f19_live/e7b_*` | Task 7 呈报点 | 已完成 |
| Task 8.3 追修审查 | — | GN-004 | 追修批 + craft 报告审查结论 | `ses_eeff21616ffezTWCAmnfpcn4zK` | `note.md` 审查记录 + 手册 §B-增补8 | R1/R2 完成点 | 已完成（警示放行） |
| Task 9 R3 能力对齐 | P5 | general | todowrite 全类型 + 注入面穷举 + 三链验证 | `ses_eef54a6aeffeGJvhHV7CCp48KL`（配额中断后续接闭合） | `20261006_模块0_F19R3全类型能力对齐.md` + `test_reports/f19_live/e9r3_*` | Task 8 完成点 | 已完成 |
| Task 9 R4 嵌套呈现 | P5 | general | 三缺口修复 + live 复证 | `ses_eef546c9effeyHdU5VUpxiOQ1Z`（配额中断后续接闭合） | `20261006_模块0_F19R4嵌套呈现三缺口.md` + `test_reports/f19_live/e9_*` | Task 8 完成点 | R4b 已完成（live PASS）；R4a/R4c live 闭环已补（见下行） |
| Task 9 R4 live 闭环 | P6 | general | R4a/R4c 主进程路径 live 闭环 + 器械自检 | `ses_eee64ac0affeDWgxdTK7h3AuW9` | `20261006_模块0_F19R4嵌套呈现三缺口.md` §5.5b + `test_reports/f19_live/e9_nest2_live_closure2_20261006_230325.json` | Task 9 R4 修复点 | 已完成（R4a/R4c PASS：登记 0.80/0.41s、L1 块 1.81s、L2 块三面齐产）；附带观察项 #4 另起修复批 |
| Task 9 R3b 能力穿透 | P6 | general | P1 explore 全功能化 + P2 question 穿透勘定（P2c 设计） | `ses_eee649d23ffewXcWSCRo5Xym0X` | `20261006_模块0_F19R3b能力穿透放开.md` + `test_reports/f19_live/e9r3b_*` | Task 9 R3 完成点 | 已完成（P1 完成〔红先证+红线探针全绿〕；P2 = 缺口，P2c 设计报告待 s0601 授权） |
| Task 9 obs#4 修复 | P6 | general | reload-restore 重复落库收口 + 红先证/消融/基线/live | `ses_eee323836ffeVWm71Fa2a05tTI` | `20261006_模块0_F19R4嵌套呈现三缺口.md` §5.6-5 + `test_reports/f19_live/e9r4b_*` | Task 9 R4 live 完成点 | 已完成 |
| Task 9.3 追修二批审查 | — | GN-004 | 追修二批独立审查结论（R3+R3b+R4+obs#4） | `ses_eee04ae5effe83baQBmaodBPYd` | `note.md` 审查记录 + 本台账 | Task 9 全执行点 | 已完成（警示放行） |
| 规划审查（协同后批） | — | GN-004 | F19 锚点更新与收口规划独立审查（警示放行；O-1~O-5） | `ses_eedb52200ffeP8fZgTtDhfls54` | `note.md` 审查记录 + 本台账 | 规划落盘点 | 已完成（警示放行） |
| Task 10 收口修正批（O2） | — | —（主线程） | O2 哈希独立复算（`append_LF MATCH`）+ R3/R3b 档注记 | 主线程（非subagent） | R3/R3b 变更档注记 + 本台账 | Task 10 规划点 | 已完成 |
| Task 10 收口修正批（O3/O4/O5/O7） | P10 | general ×4 | O3 核验（采信）/ O4 互注（两件均真）/ O5 归属（F17 R5）/ O7 craft 立单（18 条） | O3=`ses_eed9b3cb2ffezsTD43Dp25GuUt`／O4=`ses_eed9ae25dffeNKKeJqEL2WY2q6`／O5=`ses_eed9af9d3ffei6FpFeqdHXgTQO`／O7=`ses_eed9acd75ffe3EEF1JInJiUzV6` | `test_reports/f19_live/{e9r3_o3_verify_report.md,e9_nest2_o4_crosscheck.md,e9r3_o3_o5_attribution_report.md}` + `craft_candidates.md` | Task 10 规划点 | 已完成（全处置） |
| Task 10 首跑（历史） | — | general | 收口修正批首跑（O3 红侧跑 + O5 扫描半程；O7 未动） | `ses_eedf8cf3dffeI9B7KnzAIGdo77`（00:23:41 派发） | `test_reports/f19_live/e9r3_o3_*` | Task 9.3 审查点 | 已中断（Tool execution aborted；证据族保留并经 10.2 采信） |
| Task 11.2 GN-004 收口批 | — | GN-004 | 交付前收口批独立审查（警示放行；观察项 ×4 全低） | `ses_eed880732ffeQc0ed57YcGAd4W` | `note.md` 审查记录 + 本台账 | Task 10 闭合点 | 已完成（警示放行） |
| Task 11.4 craft 批2 通道审查 | — | GN-004 | 工艺增补通道第②步：18 条入册资格审查（值得更新 18/18；警示放行；观察项 ×6 全低） | `ses_eed48dda8ffePHH1pucmujzTnN` | `craft_candidates.md` §四 + note 审查记录 | Task 11.2 闭合点 | 已完成（值得更新） |
| 闭合登记核验（终裁后，2026-10-07） | — | GN-004 | F19 闭合登记六类落点独立核验（警示放行；SB-B×1 = 留痕档待补〔本批时序产物〕；观察项低 ×5） | `ses_eeb0f52ddffeAb6uEgfTOcS7ZD`（含 SB-B 解除复审续接） | note 审查记录 + `.trae/documents/20261007_模块0_F19闭合登记.md` | 闭合登记点 | 已完成（警示放行；SB-B 经人类批准修正 → 已补写；**已解除**〔复审确认 2026-10-07〕） |
| 环境归属调查（低-5，人类指定） | — | general | bridge 8770 活动归属取证（结论 = ② 其他支线动作；F19 零因果） | `ses_eeafcea61ffekvi7VGZUW9EIZW` | `test_reports/f19_live/f19_closure_env_attribution.md` | 闭合登记核验点 | 已完成 |

> `actual agent id` 须在拉起后立即回填真实 ses_ 标识，不得以状态描述替代；lineage 重开时保留前驱 ID 为 `previous_id` 并追加 `retry_count` / `failure_reason`。
