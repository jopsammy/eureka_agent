# Tasks —— F20 停止语义与子代理工具面

> 支线内部任务明细。依赖：`→`；并行：`[P]`；价值判断：`[V]`。机械活测 API：`d:/eureka_agent/deepseekapi.md`。
> 进度/交接写 `note.md`（本目录）。内核 `opencode/**` 零改动、`public/**` 零擅动。
> **分两组**：**A 组 = 非 F16 依赖部分**；**B 组 = F16 就绪后二次深化（F16 已于 2026-10-05 闭合 ⇒ 渲染类判据升级为 spec §5.1 P1'/P2'，按四步闸门求证；未过格回「当前不可判定」）**。
> **首轮起点 R1 不得模糊**：见 Task 0。

---

## Task 0（R1）: 停止链路全链路对账 + 故障注入（**首轮可执行起点**）`[P]`

> 目标：**不修复，先钉真值**。产出「停止链路分段表 + 每段真值 + 五注入点红先证清单」。

- SubTask 0.1~0.7 明细（逐条 [x]）→ 归档 13 §B3.1

**R1 闭合判据**：分段表六段真值齐 + 五注入点红/绿已判 + 主进程级联面日志已落盘。R1 不含人类可见面。

---

## A 组（非 F16 依赖部分，可先做）

### Task 1（E1 核侧/主进程侧）: 停止级联（主 abort → 子会话）`[P]` `→ Task 0`

> 〔R1 更正 2026-10-05〕核原生 **task 子树级联已实证**（FI-3 绿，`cancel×4/15ms`）——修复面收窄为：核 task 树**之外**的子会话 + 主 idle 补停 + 登记链（R1-F1）；原「级联面改造」按此重定。

- SubTask 1.1~1.6 明细（逐条 [x]）→ 归档 13 §B3.2

### Task 2（E2 核侧/主进程侧）: 子会话 abort 确认收敛 `→ Task 1`

- SubTask 2.1~2.10 明细（逐条 [x]）→ 归档 13 §B3.3

### Task 3（E3）: 治理族能力矩阵全平齐（原「subagent `task` 工具暴露策略」深化）`[P]` `→ Task 0`

> 裁决已闭合（2026-10-05 人类批准「全平齐」）；本 task = 四落点落地 + 三层对账。矩阵定义与依据 → `evidence/e3_matrix_decision.md`、`e3_theory_check.md`；spec §四 E3。
> 〔原文保真 · 前态〕原 Task 3 候选口径（摘除机制对账 / 宿主-role 现状 / depth 核对 / 四候选 [V] / 落地 / 红先证）→ 归档 13 §B3.5。

- SubTask 3.1~3.9 明细（逐条 [x]）→ 归档 13 §B3.4

---

## B 组（F16 已就绪〔2026-10-05 闭合〕⇒ 二次深化执行；渲染类判据按 spec §5.1 P1'/P2' 四步闸门求证，未过格回「当前不可判定」）

### Task 4（E1/E2 人类可见面 + 跃迁）`→ Task 1,2,3 + F16就绪`

- SubTask 4.1~4.3 明细（逐条 [x]）→ 归档 13 §B3.6
- [ ] SubTask 4.4: 闭合 GAP-1（停止人类可见收敛）/ GAP-2（主/子双面一致）/ GAP-4（机测可信度）——**部分达成（2026-10-06 终波）**：GAP-2/GAP-4 已绿（G4=T）；GAP-1 判红（strict 12.329s）⇒ 归 B6
- [ ] SubTask 4.5: **CP-F20-3 控制面跃迁判据**：多 subagent 并发下终止即停且主/子双面收敛一致（送显帧证明 UI 收敛 + 核端全 idle + 事务全 human_aborted）——**2026-10-06 复跑 = 3/4**（G2/G3/G4 绿、G1 红）⇒ 未达；G1 归 B6
- SubTask 4.6 明细（[x]）→ 归档 13 §B3.7

---

## Task 5: 收口 `→ Task 1~4,6,7`

- [ ] SubTask 5.1: P1~P7 判据逐条对账
- [ ] SubTask 5.2: GN-004 独立审查（含 `[V]` 裁决留痕）
- [ ] SubTask 5.3: note 更新 + 主控登记（`converge-s45-render-alignment` spec §三）

---

## 追加批 F20-B6（人类 2026-10-06 夜裁决新开）`→ Task 4`

> **〔追加批 F20-B6 前言（2026-10-06 夜 / 2026-10-07）〕**：裁决依据 = 批 4 复跑 G2/G3/G4 绿、**G1 红**（委派区「N 运行中」**12.329s** 才归零 >2s；人类裁定「太长绝对 = bug」，1~2s 可接受）；修复方向 = **C（架构解：事件驱动终止传播）**，分相 **C1 立即 / C2 独立批**（Q3=B）；人类裁定 §10.5 = P1' 口径终稿（a~d）+ 主进程受控重启授权。**全文（裁决依据 / 共识链 / 计划定稿 / 开工门闩 / 主线程 session）→ 归档 13 §B1。**

### Task 6（B6）: 委派区计数滞后深度定位 + 修复 + 三态框架（**2026-10-07 计划定稿**）

> 〔重构登记〕原 Task 6 子项 6.2「修复」/ 6.3「红先证 + w6 复跑」/ 6.4「三态框架设计」/ 6.5「批 6 收口」覆盖为下表 6.2（拆 6.2.0~6.2.7）/ 6.3~6.5（对齐 B6-2~B6-5 命名）；**重构前子项原文** → 归档 13 §B2。

- [x] SubTask 6.1 深度定位 = 已完成（根因 = 15s 反查冷却窗拦委派块收口链 + 停链 3.4~4.3s 串行叠加；红先证 J1/J2/J3 有效）→ 归档 13 §B3.8
- [ ] SubTask 6.2: **B6-2（C1 实施——半终止态 + 停止确认即收口 + 停链压缩 + 轮询兜底）**——在 F20 写面内（`cherry-studio-v1.9/src/renderer/src/**`、`EurekaAgentService`/`ChildSessionCoordinator`）；若判归 F18/F19 写面则显式移交并双向登记（同文件按文件级串行）；按协同 MD §4.1（修订版）逐文件清单执行，拆子任务：
  - 6.2.0~6.2.6 明细（逐条 [x]）→ 归档 13 §B3.9
  - [ ] 6.2.7: 通道 A 全绿 + tsgo 双 0 + **受控重启装载与环境验证**（人类授权 §10.5；沿用 `launch_dev_detached.py` 通道，「只启动不杀」纪律）。
- [ ] SubTask 6.3: **B6-3 复跑 → G1 绿**（CP-F20-3 四要件齐）——w6 探针修订：**MB-1 半终止态上屏 ≤300ms**（`data-delegation-stopping`/`data-subagent-stopping` 锚 + 文案在场）/ **MB-2 双计数器**（running==0 ∧ stopping==0 ∧ 块全终态）/ **停留下限判 5s 初值**（零终态进展 >5s ⇒ 判红/告警；上限随实测标定、算式记变更档）；**红先证两跑全案** + **器械自检（I7）**；探针复用（`f19_live/e9_nest2_*` + `b6_1_redfirst.py` + `w6_p1p2.py`）；**CDP 锁（`cdp_run.lock`）与 F21 排程登记**；双通道全绿。**〔GN-004 O-2 补注〕判绿归属：C1 复跑 ≤2s ⇒ G1 可判绿；落 2~3s ⇒ 呈报观测值（G1 绿以 C2 后 7.6「MB-2 ≤2s 稳定」复验为准）。**
  > 〔2026-10-08 对齐〕B6-3 两轮复跑已执行：首轮不可判定（窗口/点击，已修）；第 2 轮 G1 判红（3.412/未收敛/3.804s）；B6-6+C2 装载后重判。
- [ ] SubTask 6.4: **B6-4 三态框架定稿与登记**（终止 action / 终止态 terminal / 半终止态 propagating；「允许局部终止」兼容点；与 F15 边界）——分析报告 → 呈人类裁决 → 定稿登记（素材 = 协同 MD §3.2/§3.5）。
- [ ] SubTask 6.5: **B6-5 收口**——P1~P7 逐条 + GN-004 + 主控登记 + craft 呈报。

---

### Task 7: C2 独立批（架构解主体——停止完成推终态帧）`→ Task 6.3`

> 依据：协同 MD §4.2（修订版）逐文件清单 + §10.1-2 发射点单点收敛 + §11.1-2 F19 独立复核；**Q3=B 分相**（C1 先行 → 复跑 → C2 独立批；两线共识确认 §十一，呈人类定稿）。C2 **复用 F19 R4a/R4c 帧底座之 bus/IPC/dirty/幂等原语，不造第二套**；**不走 turn 发射器**（随 turn 生命周期回收——协同 MD §3.3.2/§8.1-2）。C2-2（S2 统一化源）已后置为**演进项**（F15 统一化时评估，§10.1-4）。

- SubTask 7.1~7.5 明细（逐条 [x]）→ 归档 13 §B3.10
- [ ] SubTask 7.6: **验收 = MB-2 ≤2s 稳定 + MB-3 帧计数 + 双通道全绿**——MB-3（主日志 `F20 terminal frame emitted` 每子一行；帧数==子数；帧内 `atMs` 与块翻转时差 ≤500ms）+ MB-4/MB-5/MB-6（三面一致 / 3 轮稳定 / 版本序 30s 零回退）；**红先证两跑**（含「摘帧」反事实：证明帧是承重路径）。
- [x] SubTask 7.7: **回退开关** `EUREKA_TERMINAL_FRAME=off`（发射点直返 → 系统回 C1+兜底）；开关行为测试 + 变更档登记。
  > 〔2026-10-08 对齐〕7.1~7.5/7.7 = 代码完成（测试/红先证在案，见审查记录）；7.6 验收 = 待装载战役。

---

## Task Dependencies

- **Task 0（R1）无前置**，须先做（串行起点）——**已完成（2026-10-05）**。
- **A 组**：Task 1 `→ Task 0`；Task 2 `→ Task 1`；Task 3 `[P]` 独立（可与 Task 1/2 并行）——**裁决已闭合（2026-10-05）；批 2 已落地 + 三层对账已闭合（2026-10-06：L1 332 / L2 32+39 / L3 12 案 + F-1）**。
- **B 组**：Task 4 `→ Task 1,2,3` + **F16 已就绪**（2026-10-05 闭合 ⇒ 判据升级为 §5.1 P1'/P2'，按四步闸门求证）。
- **追加批 B6（`→ Task 4`）内部顺序与门闩**：Task 6.1（已完成）→ **6.2（B6-2/C1 实施）〔开工门闩 = 人类 Q1/Q3/Q4 定稿 + 开工指示〕** → 6.3（B6-3 复跑 → G1 绿）→ **Task 7（C2 独立批）`→ Task 6.3`**（Q3=B：C1 先行 → 复跑 → C2）→ 6.4（B6-4 三态框架定稿）→ 6.5（B6-5 收口）。
- Task 5 `→ Task 1~4,6,7`。
- **`[P]` 组 P-1**：`Task 3（E3 能力矩阵全平齐）` ∥ `Task 1/2（E1/E2 停止链路）`。

---

## subagent 执行台账（rules-0 §四-11）

> 字段不可删减：`阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态`。
> `actual agent id` 必须填入真实拉起标识，**禁止填状态描述**；未启动 = `待回填（启动后填入真实拉起ID）`。
> lineage：同阶段重开须保留前驱 ID 作 `previous_id` + 追加 `retry_count` / `failure_reason`。降级：指定 `subagent_type` 不可用须记录降级路径。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| R1（停止链路对账） | [P] | general | 停止链路分段表 + 每段真值 + 五注入点红先证清单 | 试1 `ses_ef5a1741dffecHFaLCAbLyeUTf`（配额拒）→ 试2 孤儿（网络中断杀，task_id 丢失；脚本遗产被继承）→ 试3 `ses_ef4d5158ffferBTM8tTAjV50Jo`（配额拒）→ 终 **主线程内联（非 subagent·配额阻塞降级，已报人类知悉）** | `note.md` + `evidence/r1_segment_table.md` + `evidence/r1_fi_redfirst.md` + `test_reports/f20_live/r1/**` | CP-F20-0（支线启动点） | **已完成**（S1/S2/S3/S5/S6 accepted；S4 unknown；FI-1 绿/FI-2 部分钉死/FI-3 绿+机制更正/FI-4 对象不存在/FI-5 红） |
| E1（级联） | — | general | 级联语义修复 + 核端 busy→idle 红绿证据 | **批 3 = `ses_ef2ac61e0ffeXCj8Z7WJ76xWQv`（2026-10-06：stopSessionCascade 双腿级联 + 主 idle 补停 + S4 观测面；通道 A 253 全绿）** | `note.md` + `.trae/documents/20261005_模块0_F20E1E2停止链路修复.md` + `evidence/e1e2_batch3_redfirst.md` + `test_reports/f20_live/batch3/**` | R1 完成点（CP-F20-1 前置） | **代码相已闭合**；活测（通道 B）已随终波完成（L-1~L-5 全绿，见 B 组行） |
| E2（确认收敛） | — | general | 六环节收敛 + id/ok/树级/background 修复红绿 | **批 3 = 同 `ses_ef2ac61e0ffeXCj8Z7WJ76xWQv`（E2-① fail-close 翻转 + E2-② succeeded 竞态扩面〔human_aborted 前提更正登记〕+ R1-F1 登记链 + R1-F3 首跳定案=无桥外直连）** | 同上 | E1 完成点 | **代码相已闭合**；活测已随终波完成（L-2/L-3/L-4/L-5 全绿） |
| E3（能力矩阵全平齐） | [P] | general | 四落点落地（声明层/编译器/提示词/配置）+ 三层对账 | 静态对账 = `ses_ef5a104eeffeuuBehHwHfnkfIe`（已完成）；理论核查/裁决案 = 主线程（非 subagent；配额阻塞期内联）；批 2-A 四落点+L1+L2 = 主线程内联（并行会话，2026-10-06 00:03 完）；**L3 探针矩阵 = `ses_ef2cdc3c5ffeUuHk6STEHXAx9N`（2026-10-06，11 绿+0 红+2 观察项+产品级发现 F-1）** | `note.md` + `evidence/e3_matrix_decision.md` + `.trae/documents/` + `evidence/e3_batch2_L3_report.md` + `test_reports/f20_live/l3/**` | CP-F20-0（E3 独立） | 三层对账已闭合；**F-1 已补齐三层闭环**（`20261006_模块3_F20E3bash变体键补齐.md`）；**GN-004 CP-F20-2 = 警示放行（见下行）** |
| E3 [V] 裁决 | — | GN-004 | 独立审查记录（全平齐裁决独立核验） | **`ses_ef2894eb7ffeBFoE8XDhaTrHEg`（CP-F20-2，2026-10-06 = 警示放行）** | `note.md` + `evidence/gn004_cp_f20_2.md` | E3 落地完成点 | 已完成（警示放行；人类半边 2026-10-05 已闭合） |
| B 组（人类可见面/跃迁） | — | general | 人类可见收敛判据 + CP-F20-3 跃迁证据 | **终波 = `ses_eee656193ffeacGrtAh9oczUSl`（含修正批续接；批 3 通道 B 干净复跑 L-1~L-5 全绿 + w6 修正探针复跑 G2/G3/G4 绿、G1 红）** | `note.md` + `test_reports/f20_live/wave/rerun_summary.md` + `w6_p1p2_fixed_2315.json` | CP-F20-1 | **已完成（2026-10-06 夜）** |
| B6-1（深度定位 12.3s 滞后） | — | general | 更新链 file:line + 根因 + 修复候选 + 三态素材 | `ses_eee28eac9ffejF3Q2hzZtgQR8M`（popper-sword-coding 显式） | `test_reports/f20_live/b6/b6_1_localization.md` + `b6_1_redfirst.json` | CP-F20-3（批 4 复跑完成态） | **已完成（2026-10-06 夜）** |
| B6 规划定稿（锚点更新） | — | general | tasks/spec/checklist/note 更新 + 规划定稿档 | **`ses_eedc08d31ffeqbL27GC1tms3tz`**（2026-10-07 01:25 拉起；网络中断 → 原会话续接） | `.trae/documents/20261007_模块0_F20B6工程规划定稿.md` + `note.md` | 无（规划批；可重派） | **已完成（2026-10-07）** |
| B6 计划审查（GN-004） | — | GN-004 | 计划审查报告（三件套自洽 + 人类裁定落实 + 假闭合扫描） | **`ses_eedaef67affe9VGHy68M42KeP2`（2026-10-07 = 警示放行，无 [SOFT_BLOCK]）** | `note.md` 审查记录 + 本报告（note 内载） | 无 | **已完成（警示放行；O-1/O-2 已补注，O-3/O-5 登记）** |
| B6-2a（6.2.0 副作用分析） | — | general（显式 popper-sword-coding） | 第一停/第二停副作用重叠分析（探针实证）+ C1-3 实施建议 | **`ses_eed9082ddffe9QZsf6Gd21aTIo`**（2026-10-07；零新探针 = 证据挖掘优先） | `test_reports/f20_live/b6/b6_2_0_sideeffect_overlap.md` + `note.md` | 无（分析可重派） | **已完成（2026-10-07；结论 = 核 abort 幂等、短路安全 + 护栏）** |
| B6-2b（C1 渲染实施） | — | general | C1-1/1b/1c/1d 半终止态 + C1-2 确证级收口 + C1-T 渲染测试（红先证） | **`ses_eed904cb1ffeAZisD12QKpq5JV`**（2026-10-07） | `.trae/documents/20261007_模块8_F20B6C1半终止态与收口.md` + `test_reports/f20_live/b6/**` | CP-F20-0b 快照（`805C5552…74C7A`） | **已完成（2026-10-07；两跑 24/24；全量 304/306，3 失败 = 既有登记）** |
| B6-2c（C1-3 停链压缩） | — | general | 停链压缩（task 类直走会话流端点 + busy 确认；开关回退） | **`ses_eed786a22ffeiBaUzvZT6aqrQI`**（2026-10-07） | `.trae/documents/20261007_模块0_F20B6C1停链压缩.md` + `note.md` | B6-2a 结论（已落定）+ B6-2b 完成态 | **已完成（2026-10-07；RED 4 真红 → GREEN 8/8；受面 73/73；目录 269/270 含 1 既有基线红；tsgo node 0）** |
| B6-2d（通道 A 验收） | — | general | 全量 253 用例回归 + tsgo 双 0 + F18 受面基线 | **`ses_eed60bfeaffeXiGoRihS7uoJ5b`**（2026-10-07） | `note.md` + `test_reports/f20_live/b6/c1_final_acceptance/**` | B6-2b + B6-2c 完成态 | **已完成（2026-10-07；无本批因果新增失败；F18 受面 39/39；tsgo 双 0；器械假绿已更正）** |
| B6-3（复跑） | — | general（显式 popper-sword-coding） | w6 修订复跑（MB-1 ≤300ms / MB-2 双计数器 / 停留下限判 5s）+ 红先证两跑 + 器械自检 → G1 判定 | **`ses_eeb0ead49ffewf6rM0bwmcor3H`**（首派网络中断零痕迹；再派 2026-10-07 完成） | `note.md` + `test_reports/f20_live/wave/**` + `test_reports/f20_live/b6/b6_3_rerun_summary.md` | B6-2 完成态（装载已验：CDP 9333 / 核 4096 / 桥 8770） | **批完成·G1 红（MB-2 三轮 8.8/5.7/未收敛；红先证+I7 全过；归因三层）→ B6-3b 排他复验** |
| B6-3b（排他窗口复验） | — | general（显式 popper-sword-coding） | F21 静默后排他复跑三轮（同判据）——分离负载 vs 结构贡献 + 验证 6 条可证伪预测 | **`ses_eeab7f9b1ffeK09JGolm9wMLab`**（2026-10-07） | `test_reports/f20_live/b6/b6_3b_exclusive_rerun.md` + `note.md` | F21 静默（开跑时成立，15:43 被复活击穿） | **批完成·G1 当前不可判定**（0/3 干净轮：R1 污染〔外来 busy×1〕+ R2/R3 作废；**污染轮实证 confirmed-empty REPLACE 0.8s 清 3 块 → 停止面全空转**；P3/P6 方向性支持风暴因；复验前置已列） |
| B6-3d-A（渲染回调修复） | — | general | F-1 onError 类型守卫 + F-3 补产活体豁免 + 终态回退 re-put 守卫（红先证 + 受面回归） | **`ses_eea929313ffeYiomvL0HfJK5Vo`**（2026-10-07） | `.trae/documents/20261007_模块8_F20B63d渲染回调修复.md` + `note.md` | B6-3c 归因完成态 | **已完成（RED→GREEN 10 用例；受面 111 绿；全量 320 零新增红；tsgo web 0；F19 共域共修登记）** |
| B6-3d-B（主进程修复） | — | general | F-5 confirmed-empty 保守化 + C1-3 三腿并行化/多子并行/轮询尾压缩（红先证 + 计时套件） | **`ses_eea926800ffeq6e0YPk2K8SJ1b`**（2026-10-07） | `.trae/documents/20261007_模块0_F20B63d主进程修复.md` + `note.md` | B6-3c/B6-3b 实证完成态 | **已完成（F-5 withheld；预检 156→0ms、确认尾 2076→150ms；RED 7→GREEN 24/24；受面 89/89；tsgo node 0）** |
| B6-3c（块退化归因·只读） | — | general（显式 popper-sword-coding） | 提前 error/unknown 写者定位（既有证据 + 代码，零新跑） | **`ses_eead267ccfferjozRkLfvs7osF`**（2026-10-07） | `test_reports/f20_live/b6/b6_3_block_degradation_analysis.md` + `note.md` | B6-3 证据完成态 | **已完成（error=onError 无守卫+D_div；unknown=restored re-put；终态回退 re-put 新发现；6 预测 + 9 修复候选）** |
| B6-4（三态框架报告） | — | general | 终止/终止态/半终止态框架定稿呈裁报告（素材 MD §3.2/§3.5 + Q4 分层预留） | **`ses_eead28514ffeKDMFKUaBm9TNhV`**（2026-10-07） | `.trae/documents/20261007_模块0_F20三态框架定稿呈裁.md` + `note.md` | 协同 MD §十/§十一 完成态 | **已完成（零契约变更定稿 + D-1~D-4 呈裁点随收口批复）** |
| C2（独立批） | — | general | 终态帧发射单点 + 收帧处理器（`subagentTerminal.ts`）+ 封装钉死 + C2-T/KB 套件 + 帧链路验证 | 待回填（启动后填入真实拉起ID） | `note.md` + `.trae/documents/` + `test_reports/f20_live/**` | Task 6.3 完成态（C1 完成态） | 待启动（门闩 = B6-3 复跑完成〔C1 先行，Q3=B〕） |
| B6-5 / 支线收口 | — | GN-004 | 独立审查记录 | 待回填（启动后填入真实拉起ID） | `note.md` + `.trae/documents/` | 全支线完成点 | 待启动 |
| B6 代码批 GN-004 预审 | — | GN-004 | 终验装载前代码批全量审查（B6-2b/2c/3d-A/3d-B + B6-4 报告） | **`ses_eea7950ccffe1hR036TS0sfchP`**（2026-10-07 = **警示放行，无 [SOFT_BLOCK]，无阻断**） | `evidence/gn004_b6_code.md` + `note.md` | 无 | **已完成（O-1~O-5 观察项随收口处置；不解除门闩）** |
| craft 候选报告（B6 可复用知识） | — | general | F20-B6 craft 候选报告（候选清单 + 证据 + 去向建议；只读收集） | **`ses_ee96d3294ffe7uecBtnr51tiWc`**（2026-10-07） | `test_reports/f20_live/b6/craft_candidates_b6.md` + `note.md` | 无（只读收集；可重派） | **已完成（18 条候选〔§B 17+§A 1〕；未采纳 14；两项节号/拆册待裁随 B6-5）** |
| B6-3 复跑（第 1 轮，窗口修正前） | — | general（显式 popper-sword-coding） | G1 终判（b63c 探针） | **`ses_ee8f36c16ffedaHZD373WRkEmw`**（2026-10-07 23:50~10-08 00:20） | `test_reports/f20_live/b6/b6_3_final_rerun_summary.md` + `b63c_20261007_235025.json` + `b63c_r{1,2,3}_20261007_235025.json` | B6-3d 修复完成态 | **当前不可判定**（R1/R2 前置未恢复〔F21 复活〕；R3 点击落空〔窗口几何溢出，已修〕；b63c 注册回归已修）→ 修正后重跑 |
| B6-3 复跑（第 2 轮，修正后重跑） | — | general（显式 popper-sword-coding） | G1 终判（b63c 探针） | **`ses_ee8cc1bcfffeCKTPYAGDu1p6kI`**（2026-10-08 00:31~00:40） | `test_reports/f20_live/b6/b6_3_final_rerun_summary.md` + `b63c_20261008_003129.json` + `b63c_r{1,2,3}_20261008_003129.json` | B6-3 首轮（不可判定）修正态 | **已完成·G1 判红**（t_conv 3.412/未收敛/3.804s；R2 治理子新建竞态 `session-stream interrupt failed`）→ 缺陷归因批 |
| B6-3 归因（R2 缺陷 + 耗时分解） | — | general（显式 popper-sword-coding，只读） | file:line 根因链 + 修复候选 + 段账 | **`ses_ee8bd4aeeffeSbSnXn9DwlQcEU`**（2026-10-08） | `test_reports/f20_live/b6/b6_3c_defect_and_latency_analysis.md` + `note.md` | 无（只读分析；可重派） | **已完成（F1+F5 最小修复面；F2 独立批；段账与压缩候选排序在案）** |
| B6-6 缺陷修复批（F1+F5） | — | general | 治理两停 250ms 单发重试 + cause/计数落盘（红先证 + 受面回归） | **`ses_ee8b0f50effejhKhxYEYEQ7UdH`**（2026-10-08） | `.trae/documents/20261008_模块0_F20B6治理停重试与cause落盘.md` + `test_reports/f20_live/b6/b6_6/**` | B6-3 归因完成态 | **代码完成**（RED 5→GREEN 8/8；受面 97/97；tsgo 0；待装载） |
| Task 7 / C2 独立批（开发） | — | general | 终态帧发射单点 + 收帧处理器 + 帧契约钉死 + KA/KB/KC 套件 + 开关 | **`ses_ee8a7eae9ffemjVT0cT11SlAeL`**（2026-10-08） | `.trae/documents/20261008_模块0_F20C2终态帧发射与收帧.md` + `test_reports/f20_live/b6/task7/**` | B6-6 完成态 | **代码完成**（RED 9/failed→GREEN 11/11；renderer 18/18；受面全绿；tsgo node 0；待装载验收 7.6） |

> **双落点**：台账行 + `note.md`（第二落点为 `.trae/documents/` / `test_reports/**` 对应锚点）。
> **降级**：若 `parallel-sub-agent` 不可用，记降级路径（如主线程内联）并保持台账可追溯，`subagent_type` 栏注明降级后实际类型。
> **第二落点缺失**：无第二落点的台账行视为不合规。

---

## F20 支线闭合登记（2026-10-10）

- **F20 = 已闭合**（2026-10-10 人类批准闭合〔含协同〕）。唯一进度源 = F20 note §7.39（边界总账）+ §7.40（GN-004 收口）。
- **G1（t_conv ≤2s）= 条件绿**：达标域 = 暖态 ∧ push-on ∧ p50 ∧ 停止子≤3；边界 = 冷态/n≥4/环境漂移。**主修复 = C′（桥，F21）**。功能相全闭合。
- **GN-004 B6-5 = 警示放行（无 [SOFT_BLOCK]）**。协同（桥 episode §9.5 + B′ episode §九）= 已收束闭合。
