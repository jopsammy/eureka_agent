# F20 note —— 停止语义与子代理工具面（唯一进度源）

> **F20 支线主线程 session = `ses_eee72c49affeC15IV0QnNp87NG`（2026-10-07 登记）。**
> 支线：F20；spec 三件套：本目录 `spec.md` / `tasks.md` / `checklist.md`。
> 主控登记：`.trae/specs/converge-s45-render-alignment/spec.md` §三（F20 映射行）；主干 `current-note.md` 路由行。
> 写法遵循 AC note 元原则：每轮须含「做到哪了 / 为什么 / 未闭合项 / 接续入口」。
> 机械活测 API：`d:/eureka_agent/deepseekapi.md`。
> **依赖 F16（硬）**：凡人类可见类判据现一律「当前不可判定」，见七字段第 5 项与 GAP 清单。

---

## 一、七字段（现状）
> **现状快照（2026-10-09，权威 · 对齐磁盘实证）**：
> - **功能相 = 全闭合**（E1/E2/E3 + 批2/3/4 + B6-1~B6-6 + C1/C2 + 批C；通道 A 全绿 + 双通道验证）。
> - **唯一未闭合 = G1（t_conv ≤2s）**：实测 p50 2.65 / p95 3.23（探针标签偏早 ~0.4s ⇒ 真实更高）。
> - **已进入并收束跨支线协同**（F14/F19/F17/F18/F21 → 「F20 侧取量」；协同锚点 `20261009_模块0_F20停止链性能_跨支线协同.md` v4）；**O12 已立项**（人类 2026-10-09）。
> - **波次**：W0 器械校准 → W1 ② O1+O3 → W2 ④ O11(i) → W3 O12（⑤ 分解→定刀）→ W4 联合复验 → W5 收口（详见 §7.19/§7.22/§7.26）。
> - **⚠️ 协同提示义务**：凡后续**需 F17 / F18（及 F14/F19/F21）进入其对应支线工作**（改其资产 / 借其写面 / 需其执行）⇒ **必须显式提示人类发起跨支线协同**（不得自行唤起/借写；I-4/I-7）。
> - **接续**：待人类放行 **W0**（免裁·F20 侧）。
> - （下列 §一 逐条为**历史断面**，原文保真；最新现状以本快照 + §7.1~§7.26 为准。）


1. **做到哪里**：**批 5 前置全就绪 + 追加批 F20-B6 开启（2026-10-06 夜）**——批 2 全闭合 + 批 3 代码相闭合 + **批 3 通道 B 干净复跑：L-1/L-2/L-3/L-4/L-5 全绿**〔L-1 c2 恢复 3/3；L-3b succeeded 竞态 b2/b3=False 残留登记〕+ **批 4 P1'/P2'/CP-F20-3（修正探针后复跑）= G2/G3/G4 绿、G1 红**〔G4=P2' 首次成立：子视图终态徽章「已中止」+ 三面（主 A/B + 子视图）上屏证明全 ok；G1 红 = 委派区组头「N 运行中」计数 **12.329s** 才归零，>2s；spec 字面子集 0.741s，被人类裁为不足以判绿〕+ **GN-004 CP-F20-2 = 警示放行（已闭合）**。**人类 2026-10-06 夜裁决**：① **P1' 判红**；② 1~2s 延迟可接受，深嵌套可给「正在整体终止集群/终止命令传递中」文案，**太长绝对 = bug**；③ 直接追加批攻坚；④ 深度定位（波普尔之剑）；⑤ 立「终止 / 终止态 / 半终止态（终止传递中未完成）」三态设计框架议题（衔接后期「允许局部终止」）。**〔2026-10-07 更新〕**B6-1 已完成（根因 = 15s 反查冷却窗；见审查记录）；**B6-2 修复方向 = C（架构解：事件驱动终止传播），分相 C1 立即 / C2 待 F19 批落地后**〔2026-10-07 共识更新：C2 改列独立批，见本项末规划定稿段〕；**F19 已由人类叫停（2026-10-07）**（两线协同由人类主持）。**〔2026-10-07 协同更新〕F19 线回应已收（协同 MD §九：确认 6 / 修正 3 / 建议 7 / 问 4）；F20 共识回应已发（§十）：R1 写者分权表 / R2 发射点单点收敛 / R3 1c 轮询 `getGovernanceChildStatus`——修正全采纳、建议全采纳，两线共识达成**；待人类裁定 = Q1~Q4 口径 + 停留下限判（建议初值 5s）+ 主进程装载窗口（重启授权）。**〔2026-10-07 规划定稿〕F19 线共识确认已收（协同 MD §十一：共识达成·无讨论级遗留项）+ 人类裁定（§10.5：口径终稿「完整口径」采纳 + 受控重启授权）+ B6 计划定稿（tasks Task 6 重构定稿〔6.2.0~6.2.7〕+ Task 7 C2 独立批 + 台账三计划行；留痕 `.trae/documents/20261007_模块0_F20B6工程规划定稿.md`）；开工前置 = 人类 Q1/Q3/Q4 定稿 + 开工指示——〔2026-10-07 人类开工指令已下：门闩解除、B6-2 开工（四线 subagent 调度见审查记录）〕**。〔原文保真〕前态：「批 2 全闭合 + 批 3 代码相闭合（2026-10-06）」。**〔2026-10-07 晚更新〕B6-2 四线全闭合（a 分析/b 渲染/c 停链压缩/d 通道 A 终验——全绿 + 器械假绿更正）+ GN-004 代码批预审 = 警示放行**；B6-3 复跑 G1 红 → B6-3b 排他被 F21 击穿（不可判定）→ B6-3c 归因钉死（onError 无守卫 / confirmed-empty / restored 覆盖活体 / 终态回退 re-put）→ **B6-3d 修复双批落地（通道 A 全绿；C1-3 确认尾 2076→150ms）** + B6-4 三态框架报告完成（D-1~D-4 呈裁点）；**环境事故三起已恢复（含主账本 f20w3b 僵尸行修复）。待办 = 受控重载（在跑实例 16:29 构建 < B6-3d-B 终稿 16:32:39）+ 排他终验复跑（G1 终判）+ B6-5 收口——阻塞于 F21 环境反复重建（16:37~17:08 仍进行）**。 **〔2026-10-08 凌晨状态对齐〕**B6-3 排他终验复跑两轮完成（首轮 = 不可判定〔R1/R2 前置未恢复 + R3 点击落空，窗口几何已修〕→ 第 2 轮 = **首次全程有效观测·G1 判红**：t_conv 3.412s (R1) / 未收敛 (R2) / 3.804s (R3)，MB-1 3/3 达标〔best 30.1ms〕；**R2 根因 = 治理子新建竞态下两停连接级失败无兜底**〔桥 accept 瞬时饱和；`F20-E1 session-stream interrupt failed`〕）→ 归因完成（F1/F2/F5 候选 + 段账）→ **B6-6（F1+F5）代码完成** + **Task 7 / C2 代码完成**（双批待装载）→ **装载战役待 F21 静默窗**（runbook = `test_reports/f20_live/env/load_verify_runbook.md`）。
2. **为什么**：主控 S4.5 收敛逐条反馈 → F20 承接「终止无效」与「subagent 无 task 工具」；E3 全平齐经三层对账 + F-1 补齐达到全链一致；E1/E2 按 R1 更正后的收窄面修复；**本轮批 4 活测把「停止语义全绿但委派呈现滞后 12.3s」立为新的攻坚面（人类裁决判红）**。
3. **已闭合**：CP-F20-0/0b + 二次规划 + R1 + E3 裁决（人类 2026-10-05「全平齐」）+ 批 2-A 四落点 + L1 + L2 + **批 2-B L3 矩阵 + F-1 补齐** + **批 3 代码相（E1/E2/R1-F1/R1-F3）** + **GN-004 CP-F20-2（警示放行，`ses_ef2894eb7ffeBFoE8XDhaTrHEg`）** + **批 3 通道 B（L-1~L-5 绿）** + **批 4 P2'/G4 产品缺口修复（子视图终态徽章）+ 修正探针复跑（G2/G3/G4 绿）** + 器械假红翻案登记。 **（2026-10-08 增量）** B6-6（F1+F5）代码相（RED 5→GREEN 8/8；受面 97/97；tsgo node 0）+ Task 7/C2 代码相（main 11/11、renderer 18/18、受面 86/86+45/45、tsgo node 0）+ 环境链路修复（F21 恢复线产物经本线五口/桥→核/SSE 深验证全绿）+ 账本 f20b63 双写竞态修复（模块3-20261007-02）。
4. **未闭合**：**追加批 F20-B6（人类 2026-10-06 裁决新开）**：B6-1 深度定位（**已完成**＝15s 反查冷却窗拦收口链）；B6-2 修复（**方向 C＝架构解：事件驱动终止传播；分相 C1 立即 / C2 待 F19 批落地后**〔2026-10-07 共识更新：C2 改列独立批；开工门闩见下〕——人类 2026-10-07 裁决）；B6-3 红先证 + w6 复跑 → G1 绿（CP-F20-3 四要件齐）；B6-4 三态框架（终止/终止态/半终止态）设计分析与裁决；B6-5 收口（P1~P7 逐条 + GN-004 + 主控登记 + craft 呈报）。**残留登记**：L-3b succeeded 竞态 b2/b3=False（succeeded 变体构造受模型周配额阻断）。**B6-2 开工前置（2026-10-07 规划定稿更新）**：口径终稿已裁定（完整口径采纳）+ 受控重启已授权 + **F19 确认共识已达成（§十一）⇒ Q1/Q3/Q4 两线共识确认、呈人类定稿（呈报中）**；**B6-2〔2026-10-07 已开工：人类开工指令（Q1/Q3/Q4 共识视为定稿、门闩解除；四线 subagent 调度见审查记录）〕**。**〔2026-10-07 晚〕B6-2 全闭合；未闭合收敛为：排他终验复跑（G1 终判，前置 = 受控重载 + F21 收官）→ B6-5 收口（checklist/tasks 同步〔GN-004 O-1〕+ GN-004 终审 + 主控登记 + craft 呈报 + current-note + D-1~D-4 呈裁）→ Task 7（C2 独立批）→ 收官。**〔原文保真〕旧表述：「Q1/Q3/Q4 待 F19 确认共识（人类指示先停手）——B6-2 未动工，等人类指示」。 **〔2026-10-08 凌晨对齐〕未闭合收敛为**：装载战役（受控重载 · B6-6+C2 入构建 → 7.6 验收〔MB-2 ≤2s 稳定 + MB-3 帧计数 + 双通道〕+ G1 重判〔P1' v3〕）→ B6-5 收口（P1~P7 逐条 + GN-004 终审 + 主控登记 + craft 呈报〔含报告更新〕+ current-note + D-1~D-4 呈裁）→ Task 5 全支线收口；**F2（桥饱和硬化）** = 独立批建议（登记待定）；残留：L-3b succeeded 竞态（配额阻断）；旁证待查：mirror birth registration failed / I18N missing key / gov 块 success vs lifecycle running /「文件静默≠同核会话静默」覆盖缺口。
5. **当前不可判定**：L-3b 的 succeeded 自然沉降形态（模型周配额阻断——succeeded 变体构造不可达）；w6 Run A 的 tracingComplete 60s 超时（基建偶发，Run B 正常）。 **（2026-10-08 增量）**fetch failed 确切拒绝机制（cause 已落盘，待复跑取证）；R2 cancel 批触发源（不可排他直证）；busy=2 第二源细分；桥-核滞后占比；C6 可行性。
6. **下一步（接续入口）**：B6-1 已完成 → **B6-2 修复（方向 C：C1 立即〔半终止态呈现 + 停止确认即收口 + 停链压缩〕/ C2 独立批〔停止完成推终态帧；复用 bus/IPC/dirty/幂等原语——不走 turn 发射器〕）**〔原文保真·旧表述〕「C2 待 F19 批落地后〔停止完成推终态帧，复用 F19 R4c 发射器底座〕」 → B6-3 复跑 w6（G1 绿）→ B6-4 三态框架呈裁 → B6-5 收口。**F19 已由人类叫停（2026-10-07）；两线协同分析由人类主持**；跨支线协同 MD = `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md`（**§九 F19 回应 + §十 F20 共识回应已在案：R1 分权表 / R2 发射单点 / R3 1c 轮询对象——C1 落笔按修订版清单**）。**B6-2 开工前置 = 人类 Q1/Q3/Q4 定稿 + 开工指示（口径/装载已裁定；F19 共识已达成 §十一；**〔2026-10-07 人类开工指令：门闩解除，B6-2 开工〕**）。**计划定稿 = tasks Task 6 重构（6.2.0~6.2.7）+ Task 7（C2 独立批，`→ Task 6.3`）**；subagent 调度：B6-2 / B6-3 / C2 台账计划行已立（general；待启动）；主线程合成与裁决。**〔2026-10-07 21:2x~21:4x 主线程 · 环境链路断与受控重载备妥〕**停波后环境核实体态 = **桥→核断链**（桥 8770 pid 4232 死指 4096；核 4097 孤口；healthz 200 假健康，`/api/event` 500 / `/api/session/status` 502）⇒ **B6-3 复跑（Task 6.3）在此环境不可运行**；F21 unified_w3 phase1g 判红同源（其归因 = 4096/4097 双源漂移）。**受控重载脚本已备**：`test_reports/f20_live/env/f20_env_rebuild.py`（dry-run 通过：精确目标 11 条、零误纳；禁树杀；排除 self-iteration/offset 域）+ **变更档** `.trae/documents/20261007_模块0_F20受控重载与环境链路修复.md`（先写后改）。**执行门闩 = F21 静默窗口**（其活动文件 ≥10min 静默且排除 `f21/r9/console/*` 被动监视日志；执行瞬间二次确认）。执行链路 = kill（精确目标）→ dev 重拉（launch_dev_detached 同法分离进程）→ CDP `ensureReady` 拉核（预期归位 4096）→ 桥按**实际核口**动态重拉 → 五口 + **桥→核实链**（`/api/session/status` 200，不采信 healthz）+ SSE 验证 ⇒ 交付 B6-3 复跑。 **〔2026-10-08 凌晨接续〕**装载战役（等 F21 静默窗；重载 = `f20_env_rebuild.py`〔门已放宽：4096 属 baseline 域可重载〕→ 验收复跑 b63c + MB-3 帧计数）→ 收口链。**用户指令（2026-10-08 凌晨）：更新锚点对齐现状后，暂停待指示**——本批锚点对齐即此指令执行。
7. **失败回退点**：CP-F20-0/0b（SHA256 快照）+ R1 完成态 + E3 裁决态 + 批 2-B F-1 完成态（config `DC8302EF…`）+ 批 3 代码相完成态 + **批 4/修正探针复跑完成态**（`w6_p1p2_fixed_2315.json` SHA256 `805C5552…74C7A`）+ GN-004 CP-F20-2 报告 + **B6-1 定位完成态**（`b6_1_localization.md` + `b6_1_redfirst.json`）。**环境重载（本批）回退** = 重跑 `test_reports/f20_live/env/f20_env_rebuild.py`（幂等：杀+拉全流程可重复）或手工分步（`launch_dev_detached.py` + ensureReady + `launch_bridge_detached.py` 改口）；**改前证据** = `rebuild_report.json` `.preflight` 段（端口/pids）；留痕 = `.trae/documents/20261007_模块0_F20受控重载与环境链路修复.md`。 **B6-6 完成态** = `EurekaAgentService.ts` SHA256 改后 `0F80C4E1957B6B0A…`（改前 `17D2928E770903B4…`）+ 变更档 `20261008_模块0_F20B6治理停重试与cause落盘.md`；**Task 7/C2 完成态** = 变更档 `20261008_模块0_F20C2终态帧发射与收帧.md` + `test_reports/f20_live/b6/task7/**`；**复跑证据** = `b63c_20261008_003129.json` + r1/r2/r3 + `b6_3_final_rerun_summary.md`（首轮 = `b63c_20261007_235025.json`）；**账本修复回退** = `submission_events.jsonl.bak-20261007-f20b63`（改前 SHA `7205B106…`）。

---

## 二、认知层分区

### 阅读记录（原始材料摘要，不判断）
- `20260828_模块0_GN004权限探针红线实证与停止链路立项.md`：主线程「暂停」只 abort 主会话 invocation；主会话 idle（异步等回传）时不级联治理子会话；停止链路代码链完整但运行时断点不可观测，故立项 P1/P2/P3 主进程插桩；**渲染层 info/warn 不落盘**是归因失败主因。
- `20260829_模块0_停止链路id错配与假闭合实证.md`：F-A 停止链路 session id 错配（Cherry id vs 核 `ses_`；`getStatus` 对未注册 key 返回默认 `idle`，「查无此 key」被伪装成正常；interrupt 失败落 `unknown` 终态后 `isTerminal` 短路）；F-D 停止失败静默（`{ok:false}` 零处理）+ `unknown` 毒化；F-B 假闭合（SSE 兜底结算不读消息，`execution_succeeded` + 空证据）。
- `20260923_模块0_嵌套委派永久启用配置.md`：`subagent_depth` 由默认 1 解封为 `1000000`；`eureka` 加 `task:{"*":"ask"}` 豁免内核 blanket-deny；GN-004 显式 deny、Geass/Homura 无显式规则（维持 blanket-deny）。
- `20260924_模块0_子代理待办放开与会话隔离.md`：内核 `task.ts` childToolDenies 与 `subagent-permissions.ts` 注入机制；治理路径不走注入、task 路径走注入（注入项决定工具面）。
- 本轮为只读代码深挖定位（六环节 + 工具面）+ 初版 spec 深化，**零产品代码改动、零契约改动**。

### 诊断草稿（分析判断，可修改）
- **〔R1 实测注入 2026-10-05 晚〕**级联机制真值：核原生 task 子树 cancel（cancel×4 within 15ms，含 bg 子）；cherry 侧零子向 interrupt；parentID 树（API 建）不级联（FI-5 红）。治理 interrupt 通道=上交记录门（task 子会话不可用）。abort 后登记链全灭（agents.db 零行——「出生-登记分叉」活体，E1/E2 修复目标）。abort 主 abort 首跳存在桥外直连（早桥 0.5s，file:line 待钉）。`/session/status` abort 后条目消失（absence≠idle 观测陷阱）。
- **〔执行环境事故记录〕**本轮三次网络中断杀栈（桥僵死占口/半死 Electron/楔死 vite 各一次）+ 手工起核漏 bg env 造成一轮假红（R1-F2，器械性环境缺陷已修正）+ start_dev.py GBK 打印崩溃一次。全部登记于 `test_reports/f20_live/r1/**` 与本行；不掩盖、不归因产品。
- **〔E3 理论核查 + 全平齐裁决 2026-10-05 · 人类已批准〕**核读结论：理论（黑圣杯 `07_eukaryon_extensions.tex:27-30` 命题 + `02_answers.tex:140` 决策框架）明确「**不应约束子 Agent 的任何能力和深度；约束应施于模型底层/治理层接收验证/规划层分解**」——「用限制工具和深度应对信任不足」被列为反面；我此前「判断不可外包」框架**已撤回**（`e3_theory_check.md` §二）。**终版裁决 = 全平齐**：三族与主线程/普通 subagent 能力平齐（无信任性削减）+ 三个 additions（Geass→public 写独占 / Homura→anchors 写独占 / GN-004→审查身份与方法论）+ 全体共守红线；task 六类型显式 allow、depth 定格 1000000；基线修正（sandbox 是允许区：`* run sandbox/**` 收窄、run 拦截属主例外）。残余风险（GN-004 可写被审物）登记于接收/审计层。终版矩阵 = `e3_matrix_decision.md`。
- 停止语义三个断点：**级联缺失**（E1）、**确认收敛**（E2：六环节 + id/`ok`/树级/background）、**工具面策略**（E3）。
- 内核基线零改动 ⇒ E2 树级递归、E3 blanket-deny 只能**宿主侧补偿**或**显式登记**，不得改 `opencode/**`。
- **F17 类对齐**：R1 首步不得模糊（六环节分段表 + 五注入点红先证 + 每段真值三值）。
- **F18 类对齐**：F20 硬依赖 F16；停止的「人类可见收敛」判据现在先证不了（GAP-1），必须等 F16。
- 易翻车点（供每轮自检）：HTTP 200 当证据、双层轮询叠加、假停（事务结算≠核真停）、`getStatus` idle 陷阱、级联面误用委派块枚举、actor 越权拒绝、blanket-deny「无规则≠设计禁止」。

### 审查记录（只追加）
- **CP-F20-2 GN-004（2026-10-06，agent id `ses_ef2894eb7ffeBFoE8XDhaTrHEg`）= 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]）**。四判据全过（裁决合法性/四落点实体性/P7 三层有效性/F-1 处置正确性）；独立复算 = L1 332 passed + L2 抽验 23/23 + 声明层 AST 清点 26 条 + 提示词削减条款 0 命中（TS 源 + 运行态）+ F20 内核改动 0 + 陈旧键 0 残留。**观察项处置（2026-10-06 主线程）**：O-CP2-1 勾选已回填；O-CP2-2（宿主 fallback 削减态）已修（三族 bash/task/webfetch/websearch 四键矩阵对齐，tsgo EXIT 0，待 dev 重启装载）；O-CP2-3 note 第 5 项时效已更正（prompt 运行态实测干净）；O-CP2-4（内核 edit.ts 历史插桩）+ O-CP2-5（wildcard 复刻 win32 大小写）呈人类/收口批登记。报告 = `evidence/gn004_cp_f20_2.md`。
- **批 3 通道 B 干净复跑（2026-10-06 夜，subagent `ses_eee656193ffeacGrtAh9oczUSl`，popper-sword-coding 显式）= L-1/L-2/L-3/L-4/L-5 全绿**；L-1 c2 恢复 3/3（前跑 2/3 未复现）；L-3b succeeded 竞态 b1=T/b2=F/b3=F 复现（残留登记）。报告 = `test_reports/f20_live/wave/rerun_summary.md` §一。
- **批 4 修正探针复跑（2026-10-06 23:15）**：主线程修复 w6 两处探针缺陷（① G4 接线：osV 改用 obs_main ∪ sub_element_entries 合并缓冲；② P1 计数校准：strict = stop+deleg+（N>0 运行中），「0 运行中」不计；I8 改合成两跑；verdict 分流红/不可判定）。复跑 = **G1=F G2=T G3=T G4=T**；P2' 首次绿（子视图「已中止」徽章 + 三面上屏证明 ok 33.3ms）；P1' = strict 12.329s（红）/ spec 子集 0.741s；`t_running_zero=12.329`（时间线 0.741~10.1s 保持 3 → 10.7→2 → 11.1→1 → 12.329→0）。证据 = `w6_p1p2_fixed_2315.json`（SHA256 `805C5552…74C7A`）。
- **B6-1 深度定位（2026-10-06 夜，subagent `ses_eee28eac9ffejF3Q2hzZtgQR8M`，popper-sword-coding 显式）= 完成**。**根因**：停止后「3 运行中」12.3s 归零 = 渲染层委派块收口的**唯一**写入链 `AgentChat.runHygienePass` 被**每块 15s 反查冷却窗**（`SELF_HEAL_LOOKUP_COOLDOWN_MS`）拦住——点击时三块恰在冷却相位中段，最早到点也要等 ~10.0s；到点后查询链仅 0.19~0.95s 即收口（协调器早已 failed，纯本地读）。**定性 = 不是查不到，是不让查**。消耗段：`AgentChat.tsx:91` + `:244-248`（冷却检查）→ `:252-253`（反查）→ `:286-293`（收口写 FAILED）；停链 3.4~4.3s（`EurekaAgentService.ts:3314-3365`/`:3449-3553` + `ChildSessionCoordinator.ts:187-221`）与冷却等待**串行叠加**。六锚实证：点击前后查间隔 14.95~15.66s。**修面**：候选 1 = F20 写面新文件 `renderer/src/services/delegationAbort.ts`（与 F19 在飞文件不重叠）；候选 2 = task 类直走会话流端点（停链 3.4→~1.5s）；候选 3 = 停止完成推终态帧（架构解，复用 F19 R4c 发射器底座）。**与 F19 关系**：R4c 已闭合（非同源：R4c=出生/登记，本案=终止收口）；**串行警示**：F19 观察项 #4 修复批疑似在飞（`f19-e9r4b-live-dedup`），实测一块收口后 dt22.9s 被改回 writing（restore 补产 fail-open 重建）——「停止收口后不得被 restore 打回」需与 F19 对齐。报告 = `test_reports/f20_live/b6/b6_1_localization.md`；红先证 J1/J2/J3 有效（`b6_1_redfirst.json`）。**待裁决**：B6-2 修复选 1+1c（最小，预期 ~4-5s）vs 候选 3（架构，预期更近 ≤2s）；三态框架（终止/半终止/终止态）建框架时机。
- **人类裁决（2026-10-06 夜）**：① **P1' 判红**（12.3s 太长 = bug）；② 1~2s 延迟可接受；深嵌套/多 subagent 可给「正在整体终止集群 / 终止命令传递中」文案；**太长绝对 = bug**；③ **直接追加批 F20-B6 攻坚**；④ 深度定位 + 波普尔之剑；⑤ 立「**终止 / 终止态 / 半终止态（终止传递中未完成）**」三态设计框架议题（衔接后期统一集群运行态的「允许局部终止」——考虑是否现在建框架或后续追加）。
- **人类裁决（2026-10-07，经 B/C 讨论）**：**B6-2 修复方向 = C（架构解：事件驱动终止传播）**，执行分相 **C1 立即 / C2 待 F19 批落地后**；**F19 已由人类叫停（2026-10-07）**——两线（F20×F19）协同分析由人类主持；**跨支线协同 MD = `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md`**（并行 subagent 产出；本 note 只挂指针）。
- **F19 线回应 + F20 共识回应（2026-10-07，跨支线协同，两线共识达成）**：F19 主线程在协同 MD 追加 §九（确认 6 / 修正 3 / 建议 7 / 问 4；姿态 = F19 冻结态、机制资产在线；F19 剩余批只涉证据/文档/craft、无产品代码 ⇒ C1/C2 与 F19 **无文件级等待**）。**F20 主线程回应（§十）= 修正全采纳 + 建议全采纳**：R1 **写者分权表**（restore/直播帧：UNKNOWN+legacy 可覆盖、禁 DONE/FAILED/WRITING；确证级终态写入者：WRITING/UNKNOWN/legacy 可覆盖、禁 DONE/FAILED——防 C2 自我锁死；已修订 MD §3.4.1-2/§6.2-1）；R2 **发射点收敛单点**（主线程核验：`stopGovernanceChild` = 全场景共用确证原语〔IPC `sessionStreamIpc.ts:126` / 级联 registry 腿 `:3515`〕；kernel-only 腿独立确证 `:3530-3536` 单发、子集不相交 `:3499`；发射端同子同终态幂等 Set；级联循环不另发——已修订 §4.2 C2-1）；R3 **1c 轮询对象 = `getGovernanceChildStatus`**（含核真相腿 `:2985`；T-13 保留——已修订 §4.1 C1-2）。§9.4 建议 1~7 全采纳（C2-2/S2 后置演进项、停留下限判、MB-2 双计数器、组头计数统一〔C1-1d〕、封装层钉死〔C2-5〕、探针复用、装载窗口呈人类）。跨线不变量：终止确证后 30s 零回退纳入 C2 专项。**待人类裁定**：Q1~Q4 + 停留下限判初值（建议 5s）+ 主进程装载窗口（重启授权）。
- **人类裁定（2026-10-07 晚）**：① **P1' 判据口径终稿 = 完整口径采纳**（感知≤300ms / 终态≤2s〔C2 达标线〕/「终止中」不计滞留 / **停留下限判：零进展超 5s（初值）判红告警**）；② **主进程装载窗口 = 授权主线程受控重启**（B6-2 代码完成时执行一次 + 环境验证）；③ **Q1/Q3/Q4 = 先停手，待 F19 线确认共识后再定**——**F20 侧停手等待，B6-2 未动工**；呈 F19 确认请求已落协同 MD §10.5。
- **F19 共识确认 + B6 计划定稿批（2026-10-07，subagent `ses_eedc08d31ffeqbL27GC1tms3tz`）= 已完成（本批）**：协同 MD §十一（F19 共识确认：**共识达成·无讨论级遗留项**；3 登记级同步项随 B6-2/B6-3 落笔同步）+ 人类裁定（§10.5）落痕；**B6 计划定稿**（tasks Task 6 重构定稿〔6.2 = B6-2/C1 拆 6.2.0~6.2.7；6.3 = B6-3；6.4 = B6-4；6.5 = B6-5〕+ **新增 Task 7 = C2 独立批**〔7.1~7.7，`→ Task 6.3`〕+ 台账三计划行 B6-2/B6-3/C2 + 开工门闩）；spec §5.1 P1' v3 终稿 / §一.2 GAP-1 / §八 CP-F20-3 / §十四 14.4；checklist §四 P1' v3 注记 + 四·B6 定稿勾选项；变更档 `.trae/documents/20261007_模块0_F20B6工程规划定稿.md`。**GN-004 计划审查随本批（由主线程后补；本批不预填审查结果）**。
- **GN-004 计划审查（2026-10-07，subagent `ses_eedaef67affe9VGHy68M42KeP2`）= 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]，无阻断项）**：独立全文读取（spec 422 行 / tasks 167 / checklist 114 / note / 协同 MD 795 / 留痕档 73+81 / B6-1 报告 / rerun_summary / w6 JSON 现算 SHA256 `805C5552…74C7A`）；E1 三件套自洽（Task 6.2.0~6.2.7 / Task 7.1~7.7 / 依赖段 + 台账 8 列 + 门闩 + 第二落点全行齐）；E2 人类裁定五处一致 + 受控重启落 6.2.7；E3 协同 MD 八项全落 + F19 §11.2 三条已处置；E4 假闭合扫描通过（GN-004 结果未预填 / 勾选纪律 / 批窗口产品文件零修改）；E5 零契约零内核声明核验（`opencode/` 全仓零修改）；E6 数字链现算一致。**观察项处置**：O-1（spec L7/L389 独立批注记）与 O-2（B6-3 判绿归属两分支口径：C1 ≤2s ⇒ 可判绿；2~3s ⇒ 呈报观测值、G1 绿以 C2 后复验为准）**已随本批补注**；O-3（checklist L54 勾选口径）B6-5 收口时明示；O-4（spec #21/§一.3 残留旧行号 = 历史叙述）不动；O-5（current-note 路由行未含本批）待合流同步、登记备查。**放行意见 = 本批产出可作为 B6 开工的计划基线；审查不解除开工门闩（人类 Q1/Q3/Q4 定稿 + 开工指示）。**
- **人类开工指令与 B6-2 开工（2026-10-07）**：人类裁「检查进度，继续 F20；逐项攻坚；注意 subagent 调度策略与恰当的波普尔之剑显式调用策略；直至 F20 完全闭合；除非设计意图分叉无需额外请示」⇒ **Q1/Q3/Q4 共识（协同 MD §十一）视为定稿；B6-2 开工门闩解除**。**B6-2 四线 subagent 调度（主线程定，2026-10-07）**：**B6-2a** 6.2.0 第一停副作用重叠分析（显式 `popper-sword-coding`；证据优先 = 既有探针/日志挖掘，新探针仅补充）∥ **B6-2b** C1-1/1b/1c/1d 半终止态 + C1-2 确证级收口（渲染实施批 + C1-T 渲染测试·红先证）→ **B6-2c** C1-3 停链压缩（随 B6-2a 结论）→ **B6-2d** 通道 A 全绿 + tsgo 双 0 验收 → 主线程 6.2.7 受控重启装载与环境验证 → B6-3 复跑批（显式 `popper-sword-coding`）。**波普尔之剑显式调用策略**：分析/复跑/探针类显式调用 skill；实施类以红先证纪律内化（新判据两跑制）。**环境事实（2026-10-07 主线程核查）**：dev 运行例在线（CDP 9333 owner PID 22836）；CDP 锁空闲（`cdp_run.lock` 不存在）。
- **B6-2a 6.2.0 副作用重叠分析（2026-10-07，subagent `ses_eed9082ddffe9QZsf6Gd21aTIo`，popper-sword-coding 显式）= 完成**：两停核侧副作用 = 同一操作（`interrupt_session` → 核 abort；第一停=桥治理包装〔abort+轮询+结算〕/第二停=桥会话流包装〔纯 abort〕）；**核 abort 结构性幂等**（每子 3 次 cancel 仅 1 条 `error=Aborted`；Run B 1ms 间隔双 cancel 第二条无副作用；全 200 OK、全收敛 failed/human_aborted）；**C1-3 建议 = 短路 + task 类判定护栏（仅「真无记录」短路、不确定回退原两停 fail-safe）+ 会话流端点确认 + 可选单发重试 250ms（待标定）**；预计停链 3.4~4.3s → ~1.0~1.5s。附带发现：核内原生传播 = 第三 abort 来源（重复 abort 已属常态）；case1 5 次瞬时 fetch failed（桥 16 workers/backlog 5）形态登记。报告 = `test_reports/f20_live/b6/b6_2_0_sideeffect_overlap.md` + `b6_2_0_redfirst.json`（J1~J4 两跑有效）；**零新探针、零进程操作**。
- **B6-2b C1 渲染实施（2026-10-07，subagent `ses_eed904cb1ffeAZisD12QKpq5JV`）= 完成**：新 `store/subagentStopIntent.ts`（151 行；TTL 30s + 终态即清、不写状态机/块 status）+ Inputbar `:403-427` / AgentChat `:599-622` 登记 intent + SubagentBlock 文案「终止命令传递中」+ `data-subagent-stopping` + DelegationGroup 组头「M 终止中」+ `data-delegation-stopping`（值=计数；口径统一状态机派生；废 `:29-31`）+ `delegationAbort.ts` 确证写 `FAILED + decision`（分权表）+ unknown 1c 轮询 `getGovernanceChildStatus`（500ms×10、fail-soft、unknown 不写 FAILED）+ 三语 i18n。测试：**RED 8 真 AssertionError / GREEN 24/24**；全量浏览器 45 文件 **304/306**（3 失败 = 既有登记：AgentChat TDZ / IdePanel ×2，solo 复跑同签名）；tsgo web EXIT 0 + oxlint 0/0。证据 = `test_reports/f20_live/b6/c1t_*`；变更档 = `.trae/documents/20261007_模块8_F20B6C1半终止态与收口.md`。
- **B6-2c C1-3 停链压缩（2026-10-07，subagent `ses_eed786a22ffeiBaUzvZT6aqrQI`）= 完成**：`EurekaAgentService.ts` +106 行（开关 `EUREKA_STOP_TASK_SHORTCIRCUIT` 默认开 + 重试常量 `EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS`=250ms 标定；`readChildOriginKind` L3340 + `shouldShortCircuitTaskStop` L3369 + `stopGovernanceChild` 首停短路分支 L3417-3446）；**选型 = 三腿结构化判据（零 message 匹配）**：①登记来源 `configuration.kind`（治理镜像判 governance ⇒ 弃权）②桥 `data.ok` ③核真相对账可达——任一不确定 ⇒ 原两停（fail-safe）；`ChildSessionCoordinator.ts` 零改动（复用 `stop(options)` 原语）。测试：**RED 4 真 AssertionError → GREEN 8/8**；受面套件 73/73；目录全量 **269/270**（1 既有基线红 `SessionMessageService.e1e2abort`，R8/F19R2/F19R4 登记、solo 复现）；tsgo node EXIT 0 + 负控命中。证据 = `test_reports/f20_live/b6/c1_3_*`；变更档 = `.trae/documents/20261007_模块0_F20B6C1停链压缩.md`。**遗留**：实机 ≤1.8s 数字 = 6.2.7 受控重启后通道 B 验（本批零进程操作）；短路主日志锚 `F20 C1-3 stop short-circuit …` 已备。
- **B6-2d 通道 A 终验（2026-10-07，subagent `ses_eed60bfeaffeXiGoRihS7uoJ5b`）= 通过**：renderer-browser 46 文件/314 用例/309 通过/5 失败（3 既有 TDZ/IdePanel/IdePanelBatch3 + `DelegationGroup.f18a5` 3 红 = 既有登记〔最早 10-05 16:23，先于本批 ~34h，与 C1 变更面不相交〕）；main 151 文件/1687 用例/1676 通过/3 失败（e1e2abort + providersReadFailure + idePanelBridge flake，均既有登记）；**F18 受面基线 39/39 全绿**；tsgo web+node 双 EXIT 0（node 首跑瞬态 EXIT 2 = F21 R8-6 在飞批红先证窗口，落位后复跑 0）。**结论 = 无本批因果新增失败**。**器械假绿更正**：B 批 bare `node vitest.mjs` 跑法致 `vi.mock` 拦截失效——`DelegationGroup.f18a5` 当时「绿」为假绿（正确跑法 1/4），已更正 B 档 §5.2。终验报告 = `test_reports/f20_live/b6/c1_final_acceptance/SUMMARY.md`。
- **环境恢复 + 主账本修复（2026-10-07，主线程）**：① **主账本 f20w3b-7b8m9u 僵尸行修复**（issue_id 模块3-20261007-01）：双写竞态（P4-2 重启收口 seq6/7 失败关闭 vs 僵尸观察器 seq6 迟到成功）致**任何全新载入必炸**（主桥启动即崩）——L1366 逐字隔离（quarantine 档）+ 整档备份 + 复载验证（304 提交全载、`execution_failed` v7）；变更档 `.trae/documents/20261007_模块3_账本f20w3b双写竞态修复.md`（含遗留登记：`_append` 无跨进程版本守卫，建议后续治理层批次硬化）。② **受控重启/环境恢复**：主栈曾全倒（dev/桥/核，F17 栈亦灭）——dev 经授权通道 `launch_dev_detached.py` 重启（PID 6436）；核经 CDP `window.api.kernel.ensureReady()` 拉起（**口 4097**，dev free-scan 定口）；主桥重启（PID 18604，口 8770，`EUREKA_KERNEL_BASE_URL=4097`）。**现拓扑 = vite 5173 / CDP 9334（9333 空）/ API 23334 / 核 4097 / 桥 8770**；mirror 注册正常（100 会话可列）。**B6-3 探针须按此参数化**（CDP 9334、核 4097——以 `test_reports/runtime_ports.json` 为准；wlib `CORE`/探针 CDP 常量需改）。
- **环境二次变动 + B6-3 首派中断（2026-10-07 13:2x~13:57，主线程）**：① 我方 dev（6436，CDP 9334/核 4097）于 ~13:26 死亡（核 4097 先亡 → mirror fetch failed 连发后进程消失）；**13:27 外部（start_dev.py PID 26740，含桥守护）拉起新 dev（PID 23196）= 回基口**：CDP **9333** / API 23334 / 核 **4096**（owner 8412，health 200）/ vite 5173。② 我方桥（18604，指向 4097）成错配 → 杀掉后由 start_dev 桥守护按共享语义自动重起（新 owner 3160，13:57:11，指向 4096 ✓，Homura/blackbox 正常；canonical bridge.log 证 4096 流量）。③ **B6-3 首次派发遭网络中断（零痕迹：无锁/无新文件/探针未改）→ 重派**。现拓扑 = wlib 默认口（CORE 4096 / CDP 9333）重新正确；**B6-3 仍须开跑前按 runtime_ports.json + 实探自检端口（当日已三次变动）**。
- **B6-3 复跑（再派 2026-10-07，subagent `ses_eeb0ead49ffewf6rM0bwmcor3H`，popper-sword-coding 显式）= G1 红**：MB-2 三轮 8.812s / 5.743s / 未收敛（15s 窗）——全部 >3s ⇒ 红；MB-1 350/228/44.7ms（2/3 达标）；停留下限 R1=7.56s / R3=14.99s 触发；C1-3 短路锚在场（2/3/1 次）但 P1 行 1/2/1（≠3）、P1 elapsed 4~7s、click→failed 5.7~8.8s、R3 零核 cancel（全链失败四子全 unknown）；MB-4 仅 R2 绿；MB-6 R3 30 连续回退（writing+stopping 卡死）；G4 绿（子视图「已中止」徽章）。**红先证 4/4 RED 侧全过 + I7 全过**（观测真实发生）。**归因三层**：① **C1-3 结构性**——短路预检三腿 1~4s/子 + 确认轮询尾 1.2~2.9s ⇒ 结构性超 1.8s 窗；② **呈现层真实红候选**——bg task 子块在 kernel-busy 期间提前 error/unknown（三轮一致）⇒ runningChildren 缺员 ⇒ stopping 只标 1、P1 行缺、failureReason 不回填；③ **外源污染（重大）——F21 探针全程并发**（`f21\r9\inv\h3_inject.py` 14:53:23；每窗 7~12 活跃会话仅 3~4 属本探针；R3 窗 invalid-session 风暴 80+76/分）——R3 全链失败不能单独定罪 C1、也不能豁免。**接续（主线程定）**：B6-3b 排他窗口复验（F21 静默后；当前 dev 已载 C1-3 无需再装载）∥ B6-3c 块退化只读归因 ∥ B6-4 三态框架报告；C1-3 性能迭代（三腿并行化/存在性缓存）视 B6-3b 干净归因后再定。证据 = `test_reports/f20_live/b6/b6_3_rerun_summary.md` + `wave/w6_p1p2_b63_20261007_143625.json` + 逐轮 r1/r2/r3。
- **B6-4 三态框架定稿报告（2026-10-07，subagent `ses_eead28514ffeKDMFKUaBm9TNhV`）= 完成**：`.trae/documents/20261007_模块0_F20三态框架定稿呈裁.md`（issue_id 模块0-20261007-04）——**零契约变更定稿**：propagating 由既有 settling 基态承载 + stopIntent 呈现上下文（Q1=A，协调器 stopping→settling 映射 `subagentState.ts:219` 已在位）；「允许局部终止」按 Q4 分层预留（scope/reasonText/partial 随 C2 帧 add-only；partial.ref 用稳定身份）；F15 边界表；C1 = propagating 第一实例（MB-1 实测回填）。**残余呈裁点 D-1~D-4**（Q1/Q4 终裁确认、终止被拒回滚推荐不预留、F15 启动触发）随收口批复，不单独阻塞。
- **B6-3c 块退化归因（2026-10-07，subagent `ses_eead267ccfferjozRkLfvs7osF`，popper-sword-coding 显式）= 完成（只读）**：**error 块唯一代码写者 = `baseCallbacks.onError`（baseCallbacks.ts:179+188，`findBlockIdForCompletion` 无类型守卫 ⇒ SUBAGENT 块被命中）**；触发腿 = D_div 回合收敛哨兵（turnConvergenceSentinel.ts:288-298，15s 静默 + 父核 idle 误收敛——gov 派发交换结构性必中；R1 Δ24.4s→error vs R2 Δ3.3s→writing 天然对照）或频道 error；store-only 写（Dexie WAL 铁证：error 块仅 writing 版）。**unknown 块 = restored 帧 re-put**（subagentCallbacks.ts:342-349，confirmed-empty 误判 → REPLACE 清 store → 重挂载三波补产 → R4a 去重失效覆盖）。**新发现：终态回退 re-put**（WAL 实证 failed→writing / done→writing——B6-1 §八-4 同族）。因果分层：产品结构性缺陷**确证**（D_div 委派陷阱 / onError 无守卫 / store-only 断裂 / restored 覆盖活体 / 停止面豁免）；F21 风暴 = R3 直接外因 + R1/R2 放大器**确证**；4 项当前不可判定（渲染层 info/debug 不落盘）。**6 条排他窗可证伪预测 + 9 条修复候选**（F-1 onError 类型守卫 / F-2 D_div 会话树 busy / F-3 补产活体豁免 / F-5 confirmed-empty 修正…，只列未实施）。报告 = `test_reports/f20_live/b6/b6_3_block_degradation_analysis.md`。**接续 = B6-3b 排他复验（15:32 排他窗已确认：F21 ≥36min 静默 + 核 busy=0）→ 视干净归因定修复批（B6-3d：F-1/F-5/F-3 等 + C1-3 三腿并行化）→ 装载 → 终验复跑。**
- **B6-3b 排他复验（2026-10-07，subagent `ses_eeab7f9b1ffeK09JGolm9wMLab`，popper-sword-coding 显式）= G1 当前不可判定**：开跑前三度复验排他性成立，但 **15:43:52 F21 r9/fix 批复活**（R1 点击后 63s）——R1 污染轮（外来 busy×1）+ R2/R3 等 600s×2 未恢复作废（0/3 干净轮）；16:06 起 F21 拆环境（bridge_restart_pre.json；16:08 vite/api/核拒连 + CDP 超时，仅桥 200）。**污染轮新实证**：点击后 **0.8s confirmed-empty REPLACE 清 3 块**（B6-3c §五-4 链当场复现）⇒ 停止面**全空转**（runningChildren 空 → 停止循环 no-op——比 B6-3 部分缺员更深）；C1-3 全静默（锚 0 条）；P3 方向性支持「task 块提前 error = 风暴/负载致」；P6 直接实证（WAL：gov error 块仅 1 版 writing，error 未落盘）。**复验前置（已列于其报告）= F21 ≥10min 静默 ∧ busy=0 ∧ dev 重建五口对账（pid 已变）∧ 锁空闲——探针可直接复用**。证据 = `test_reports/f20_live/b6/b6_3b_exclusive_rerun.md` + `wave/b63b_*_20261007_154049.json`。**决策（主线程）**：产品缺陷修复不等排他窗——**B6-3d 双批并行启动**（A 渲染回调：F-1 onError 类型守卫 + F-3 补产活体豁免 + 终态回退 re-put 守卫；B 主进程：F-5 confirmed-empty 保守化 + C1-3 三腿并行化/多子并行/轮询尾压缩），通道 A 离线可验；终验复跑待 F21 收官 + 装载后。
- **B6-3d 修复批（2026-10-07，A `ses_eea929313ffeYiomvL0HfJK5Vo` ∥ B `ses_eea926800ffeq6e0YPk2K8SJ1b`）= 双批完成（通道 A 全绿）**：**A 渲染回调**——F-1 onError SUBAGENT 类型守卫（baseCallbacks +46/−15；D_div 误收敛不再命中委派块）+ **F-3/I-3 re-put 双守卫**（subagentCallbacks +~75：终态∧非终态入参→I-3 跳过、writing∧unknown→F-3 跳过）；新增 10 用例红绿全过；受面 14 文件/111 全绿；browser 全量 47 文件/320 用例**零新增红**（4 失败 ⊂ 基线 5）；tsgo web 0 + oxlint 0/0；**subagentCallbacks.ts F19 共域共修已登记**（变更档 `20261007_模块8_F20B63d渲染回调修复.md`；F19 叫停无在飞批）。**B 主进程**——**F-5 confirmed-empty 保守化**（活跃证据在场 ⇒ withheld 不 REPLACE——阻断 0.8s 清块源头）+ **C1-3 并行化**（腿②③ 156→0ms；超时弃权上界 77/64ms；级联 spread 187→0ms；确认尾 2076ms/11 拍→**150ms/6 拍**；红线逐字保留 + 4 常量 env 可覆盖）；RED 7→GREEN 24/24；受面 89/89；全量 277/278（1 既有基线红 e1e2abort）；tsgo node 0。**遗留登记**：onComplete 腿守卫（F-2 候选）+ upsertManyBlocks 腿未钉 + F-5 证据面为内存态（重启后限制）+ 新测试走 jsdom project（F19 e7b 先例）。证据 = `test_reports/f20_live/b6/b6_3d_a/**` + `c1_3d_*`；变更档 ×2。**接续 = F21 收官确认 → 受控装载（含 B6-3d）→ 排他终验复跑（G1 终判）→ B6-5 收口（GN-004 + 主控 + craft + 呈裁 D-1~D-4）。**
- **B6 代码批 GN-004 预审（2026-10-07，subagent `ses_eea7950ccffe1hR036TS0sfchP`）= 警示放行（无 [SOFT_BLOCK]，无阻断）**：五档 s302 合规 + 先写后改时间线核验（档先于码）；写者分权表/T-13/R2 守卫与协同 MD 权威表逐字一致；开关回退完整性（B6-3d-B 对照 B6-2c 逐字）；`public/schema` 九态冻结实文核对零触碰；`opencode/**` 零改动（git 归属核验）；RED 真实性 5 处抽查全真 AssertionError + 数字逐一复算吻合 + tsgo 双侧负控成立；B6-4 零契约变更声明属实 + 呈裁形态无越权；假闭合扫描通过（三值如实）。**观察项 O-1~O-5（不阻断）**：O-1 tasks 复选框滞后收口同步；O-2 opencode 工作树残留 08-16 调试插桩（非 B6 因果）呈主线程登记；O-3 B6-2b tsgo web 证据空文件以终验覆盖；O-4 腿③措辞收口补注；O-5 数字双口径已解释、合流按终验。报告 = `evidence/gn004_b6_code.md`。**放行意见 = 可继续受控装载 → 排他终验复跑；不解除门闩。**
- **环境链路断诊断与受控重载备妥（2026-10-07 21:2x~21:4x，主线程；s0401 闸门 = 工程交接锚点/格式校验后放行）**：F20 停波期间实测环境实体态 = **桥→核断链**（桥 8770 pid 4232 [16:07 起孤儿桥] 死指 4096；核实体 = 4097 pid 33752 [18:06:45 free-scan]；`healthz` 200 假健康、`/api/event` 500、`/api/session/status` 502；桥日志 `核不可达 All connection attempts failed` 连发）。**同源交叉**：F21 unified_w3 phase1g「真回合」判红（needle 未达核）；其归因登记 = **双源漂移**（`port_spectrum.json kernel.base=4096` vs `runtime_ports.json kernel=4097`）。**⇒ B6-3 复跑（Task 6.3）在断链环境不可运行；修复 = 受控重载（Task 6.2.7 授权通道）**。**产出**：① `test_reports/f20_live/env/f20_env_rebuild.py`（dry-run 通过：kill 清单 11 目标、零误纳 self-iteration/offset 域；**禁树杀**〔吸取 F21 21:26 `taskkill /T` 误杀 dev-100 事故〕；门闩 = F21 静默 ≥10min 且排除 `f21/r9/console/*` 被动监视日志，另附人工复核）；② 变更档 `.trae/documents/20261007_模块0_F20受控重载与环境链路修复.md`（先写后改，含根因时间线/替代方案否决/回滚）。**执行门闩 = F21 静默窗口；执行时点 = 待命**。
- **受控重载首试（2026-10-07 22:10:40~22:14:16）= 未成（零破坏）**：闸门全绿后执行——kill 12 目标全落（**禁树杀**；F17 域零触碰）→ start_dev --no-kill 拉起（pid 35424）→ **其桥 spawn 失败（pid 28796 静默 exit 1）→ start_dev fail-loud 退出 → dev 未拉起**（dev wait TIMEOUT；baseline 保持死亡态，无新污染）。**随后 22:13:32 F17 下一批 ZB32 抢跑**（占 CDP 9333 / kernel 4096）⇒ 本窗口关闭。**根因（22:15 复现定位）**：默认台账 `submission_events.jsonl` (id,seq) 重复（`f20b63-gov-1yoe3h` seq6×2 双写竞态——B6-3 波污染期遗留坏态，**早于本次重载**）⇒ `SubmissionStore._load` 严格重放硬错误 ⇒ 任何新桥加载默认台账即崩。**修复（22:17~22:19）**：整档备份 + 该行按设计序重建（seq 6→7）+ 复载验证 + 桥复测 40s+ 存活；变更档 `.trae/documents/20261007_模块3_账本f20b63双写竞态修复.md`（改前/改后 SHA256 `7205B106…`/`59E1AFC8…`；与 03:56 f20w3b 案同族第二起，`_append` 无跨进程版本守卫缺口二次登记）。**重载执行 = 待下一窗口重试**（闸门 = f21 静默 ∧ f17 静默 ∧ 4096 空闲；桥启动阻塞已解除）。
- **craft 候选报告（2026-10-07，subagent `ses_ee96d3294ffe7uecBtnr51tiWc`）= 完成**：`test_reports/f20_live/b6/craft_candidates_b6.md`（372 行）——**18 条候选**（§B 17 + §A 1；拟编号 `F20-B-1`~`F20-B-17`，拟入新节 `§B-增补11 · F20 B6 批`）；**未采纳 14 项**（含已覆盖项：器械假绿更正→`A-1` 追加案例 / CDP 锁协议→F16-E2-6+F18-B-5 / 受控重载杀清单→F19-B-9+F21-B-44+F21-B-43；设计裁决/进度/流程域不入册）。**两项待裁（随 GN-004/人类批准）**：① 节号与 F21 同日草案（其 craft_candidates_r9.md 同拟 §B-增补11）共用——按实际入册顺序裁定，本批或顺延 §B-增补12；② 手册 §B-增补10 头注「再拆预案」（同域新增 ≥8 条 ⇒ 三册切分 + AGENTS.md 路由补丁同批）可能被本批触发。**状态 = 报告完成·未入册**（§11.3 通道：报告 → GN-004 → H4）。**B6-3d-B 装载性核证**（本批附带）：`out/main/index.js`（baseline，mtime 20:18）与 `out-offset-100`（18:06 构建）均含 B6-3d-B 标记（`EUREKA_STOP_TASK_SHORTCIRCUIT` / `withheld` / `F20 C1-3 stop short-circuit`）⇒ 18:05 重启用源（16:32:39 冻结）构建，**在跑 baseline 已含 B6-3d-B**；受控重载后以新构建再证（重建 = 强制从源构建）。

- **B6-3 首轮复跑（2026-10-07 23:50~10-08 00:20，subagent `ses_ee8f36c16ffedaHZD373WRkEmw`，popper-sword-coding 显式）= 当前不可判定（器械+环境）**：R1/R2 = 前置未恢复（F21 复活，f21_new 4→18 / 21→5，600s 窗耗尽跳过）；R3 = 获窗（00:03~00:16 静默）但**点击落空**——dev 窗口视口 963×602 CSS，inputbar 壳 y=589..694 溢出视口 ~92px（文档不可滚动、`click_rect_of` raw 坐标路径无滚动保障）⇒ elementFromPoint=null、四通道零痕迹 = 观测动作未发生（器械纪律 → 不可判定，非产品红/绿）。**修正（00:2x）**：① **窗口几何**——实测窗口未最大化（outer 977×609 vs 可用屏 1440×852）→ 已 SW_MAXIMIZE（视口增至 1440×852，按钮入视口；留痕 `test_reports/f20_live/env/` 相关脚本）；② **b63c 补丁回归**——`excl-f21-quiet-10min` 注册行被补丁正则吞掉（函数在、注册丢；I8 仅 5 对）→ 已修复并静态校验 **6/6 注册齐**。**旁证登记**：同核 F21 GN-004 会话在 R3 窗内活动（「文件静默 ≠ 同核会话静默」覆盖缺口）；2 条产品日志异常（`kernel mirror birth registration failed` / I18N missing key）+ gov 块 success vs lifecycle running 不一致——均待查。摘要 = `test_reports/f20_live/b6/b6_3_final_rerun_summary.md`；证据 = `b63c_console_20261007_235024.log` + `b63c_20261007_235025.json` + `b63c_r{1,2,3}_20261007_235025.json`。**接续 = 修正后重跑（窗口已修 + 注册已修；等下一 F21 静默窗）**。

- **B6-3 复跑·第 2 轮（修正后重跑，2026-10-08 00:31~00:40，subagent `ses_ee8cc1bcfffeCKTPYAGDu1p6kI`，popper-sword-coding 显式）= 完成·首次全程有效观测 ⇒ G1 判红**：三轮全干净有效（无污染轮）、点击全命中、观测全发生；窗口修正（inner 1440×852）与 I8=6 对（`excl-f21-quiet-10min` 红/绿双过有效）均核实。**数字**：MB-1 3/3 达标（best=30.1ms）；**t_conv = 3.412s (R1) / 未收敛 (R2) / 3.804s (R3)**（≤2s 达标 0/3、≤3s 0/3；O-2「>3s ⇒ 红」）；停留下限 worst=8.514s（R2，>5s 判红/告警）；G1 红 / G2 红 / G3 红 / G4 绿；MB-5 未达；MB-6 红（R2 27 坏样本）。**R2 根因链（产品级新缺陷，证据齐）**：点击时治理（GN-004）子会话仅创建 2.4s（在飞）→ `stopGovernanceChild` 已发起，但 **`F20-E1 session-stream interrupt failed (fetch failed)`×2** → 治理子无 cancel、未被中止（治理快照 error=「目标文件不存在：」，对照 R1/R3=「人类中止」）→ 核会话续跑至点击后 ~4min → 未收敛 + 残余 busy 阻塞 R3 前门 ~3.5min。**旁证**：C1-3 短路锚全在（R1 4/3/3/7、R2/R3 3/3/3/7；P1 行全达）；kernel cancel 记录 R1/R3 在场（R2 gov 无）；WAL 全轮 `error_on_disk=false`；R1 record cascade=false 系增量读取竞态（产品日志实证 4/4 failed/human_aborted）。**登记待判**：① session-stream interrupt failed（fetch failed）——治理子新建竞态下中断不生效且无兜底；② R1 cascade 读取竞态；③ gov 失败信息「目标文件不存在：」后半空。摘要 = `b6_3_final_rerun_summary.md`；证据 = `b63c_20261008_003129.json` + `b63c_r{1,2,3}_20261008_003129.json` + `b63c_console2_20261008_003128.log`；治理快照 = `f20b63b-gov-{xa0jjh,2oo8a9,4o8zvl}`。**接续 = 缺陷归因与收敛耗时分解（下一批），随后按 Q3=B 入 C2 或补丁批**。

- **R2 缺陷 + 收敛耗时归因（2026-10-08 00:4x~00:5x，subagent `ses_ee8bd4aeeffeSbSnXn9DwlQcEU`，popper-sword-coding 显式，只读）= 完成**：报告 `test_reports/f20_live/b6/b6_3c_defect_and_latency_analysis.md`。**A 根因**：`F20-E1 session-stream interrupt failed` 发射位 `EurekaAgentService.ts:3350-3356`（E1 catch）+ `:3215-3220`（两处仅落 error.message、`.cause` 未落盘）；调用链 = 渲染 IPC（`sessionStreamIpc.ts:118-134`）→ `stopGovernanceChild`（`:3495`；gov 不短路 `:3460`）→ 首停 `interruptGovernanceChildConfirmed`（`:3550-3556`）→ unknown 回退`interruptKernelSessionById`（`:3565-3579`）→ `eurekaBridgeRequest`（`:345-382`，底 8770）→ 桥 `POST …/interrupt`→ 核 abort。**机制**：R2 两停 4 发**全在 ms 级被连接级拒绝**（桥对该 sid 零入站 POST；同秒对他人 200）——**桥 accept 队列瞬时饱和**；**与子会话年龄无因果**（R1 gov 首轮同样双失败、靠 cascade 重入 +1.5s 救回——原摘要「R1×1」勘误）；gov 路径无兜底（C1 的 250ms 重试只覆盖短路分支 `:3533-3537`）⇒ 未中止。**修复候选**：**F1** = 治理两停补 250ms 单发重试（最小面 ~20 行、幂等已证、低风险）+ **F5** = cause/计数器落盘（必带）；**F2** = 桥 accept 容量硬化（根因，独立批）；F3 协调器级重试 / F4 渲染层延迟再入（备选）。**B 段账**：R1 3.412s = front 1.697s（预检腿 0.7~1.4s〔风暴 RTT 膨胀〕+ 会话流 POST 0.6~0.9s）+ tail 1.715s（confirm 轮询每拍一次桥 GET + 渲染采样 ~0.32s）；R3 3.804s = front 2.503s + tail 1.301s；R3 免预检快路径参照 gov cancel +0.869s；**压缩候选排序 = C3 桥饱和硬化 > C1 busy 轮询 coalescing/TTL > C2 预检去重 > C4 观测 push 化**（单点小改难达 ≤2s）。**批次建议** = 批 A 缺陷（F1+F5，先行）｜批 B 桥饱和硬化（独立）｜批 C C2 压缩（独立实验批；改语义项 C5/C6 须人类裁决）。**不可判定登记**：① fetch failed 确切拒绝机制（cause 未落盘）② R2 cancel 批触发源不可排他直证 ③ busy=2 第二源细分 ④ 桥-核滞后占比 ⑤ C6 可行性。**〔批注册〕新增 B6-6 = 缺陷修复批 A（F1+F5）**（本批启动）；**B6-7 = 桥饱和硬化（F2）待定**；Task 7（C2 独立批）不变。

- **B6-6 缺陷修复批（F1 治理停重试 + F5 cause/计数落盘，2026-10-08 01:0x，subagent `ses_ee8b0f50effejhKhxYEYEQ7UdH`）= 完成**：变更档 `20261008_模块0_F20B6治理停重试与cause落盘.md`（issue_id 模块0-20261008-01；s0401 ALLOWED）。**代码**（`EurekaAgentService.ts` 4743→4881，净 +138；SHA 改前 `17D2928E…`→改后 `0F80C4E1…`）：F1 = 传输级谓词 `isTransportLevelSendFailure` + `tryGovernanceChildInterruptOnce` / `tryKernelSessionInterruptOnce` + `interruptKernelSessionByIdWithRetry`；**两停路径均覆盖**（首停 `interruptGovernanceChildConfirmed` 重写 + unknown 回退闭包改用 WithRetry）；单发恰一次退避重试（`EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS`）；返回契约不变、短路/级联调用点零改动。F5 = 两处 warn 增 cause 链 + `interrupt_send_fail_n`/`interrupt_retry_n`/`interrupt_retry_recovered_n` 计数。**红先证两跑**：RED 5 failed/3 passed（无重试 `expected 1 to be 2` 等红锚）→ GREEN 新文件 8/8（B6-6-1 实等 139ms 退避确实发生）；受面 7 文件 97/97；目录全量 288 绿 + 1 既有基线红（e1e2abort，登记在案）；tsgo node EXIT 0。**遗留**：级联 kernel 腿（:3756）未纳入重试（范围外，失败即 unknown 无 4min 后果）；cause 谓词依赖 undici message 形态（Node 升级需复核）。**建议**：F2 桥 accept 饱和硬化 = 独立批（本批仅一次兜底；饱和窗内重试仍可能双败落 unknown）。证据 = `test_reports/f20_live/b6/b6_6/**`（red_pre/green_new/green_affected/green_regression/tsgo_node/oxlint/b6_6_redfirst.md）。**装载 = 待受控窗口**；通道 B 机判锚就绪（warn 计数 + retry recovered info 行）。**接续 = Task 7 / C2 独立批**。

- **Task 7 / C2 独立批开发（2026-10-08 01:1x~01:3x，subagent `ses_ee8a7eae9ffemjVT0cT11SlAeL`）= 代码完成**：变更档 `.trae/documents/20261008_模块0_F20C2终态帧发射与收帧.md`（issue_id 模块0-20261008-02）。**主进程**（`EurekaAgentService.ts` +~210）：`SubagentTerminalRawValue` 字面表 + `emitChildTerminalFrame`（同子同终态幂等 Set / 呈现父频道 + 回退 / `sessionStreamBus.publish` + dirty 兜底 / `F20 terminal frame emitted` 每子一行）+ `stopGovernanceChild` 收口单一出口（终态才发、含 succeeded 竞态、unknown 不发、第一停不发）+ `stopSessionCascade` kernel-only 腿独立确证点单发（`kernelOnlyIds` 过滤保证子集不相交、`cause=cascade-complete`）+ 开关 `EUREKA_TERMINAL_FRAME=off|0|false`。**渲染层**：新文件 `services/subagent/subagentTerminal.ts`（215 行：帧型镜像 + fail-closed 校验 + 禁降级 {DONE,FAILED} + 动态导入 persist 防 Dexie 图拖入）+ `AgentSessionMessages.tsx` onChunk 特判（+13 行，位序 = 会话过滤后/mayConsumeChunk 前，信封 `chunk.rawValue`）。**测试**：main 新 11 案 RED 9 failed→GREEN 11/11；renderer 新 18 案 RED（collect 级）→GREEN 18/18；受面 86/86 + 45/45；main 全量 299/300、renderer-browser 338/342（红均既有基线、零新增）；tsgo node 0（web 1 条 = F21 在飞 `idePanelHost.ts`，非本批写面）。**红先证**：对实施前代码 9 条真实 AssertionError + 用例内联 3 处反事实红锚（KA-1a/KA-3/KA-4b）。**遗留**：① 通道 B 验收（7.6：MB-2 ≤2s 稳定 + MB-3 帧计数 + MB-4~6 + 摘帧反事实）待装载后复跑；② 偏差登记（行号漂移按语义、幂等键 `child\0terminal`、KB-3 分层、C2 保护集 literal、persist 动态导入）见 `task7/redfirst.md` §四。**接续 = 装载战役（受控窗口）：Reload（B6-6 + C2 入构建）→ b63c 复跑（MB-2/G1 重判）→ MB-3 帧计数核验 → 收口链**。

### 终态处理
- （未到）

---

## 三、轮次台账

| 轮次 | 内容 | 触发 | 产物 | 状态 |
|---|---|---|---|---|
| R0 | 主控立项 + 六路代码只读深挖 + 初版 spec 三件套 | 主控 S4.5 立项 | 初版 spec/tasks/checklist/note（被人类判「规划了等于没规划」） | 已完成（初版） |
| R0.5 | 深化轮（依赖 F16 + 二次规划协议 + R1 + 逐 E 深化）→ 人类 [V] 批准 → **开工登记 + CP-F20-0 快照 + 二次规划落地** | 人类 2026-10-05 开工指令 | spec 增量 + `evidence/cp0_presnap_sha256.json` + 变更档 `20261005_模块0_F20支线开工与二次规划.md` | 已完成 |
| R1 | 停止链路全链路对账 + 五注入点红先证（**首轮可执行起点**；playwright 主轨复现 `r1_abort_replay.py`） | 开工（批 1） | 分段表 + 每段真值 + 红先证清单 + 主进程级联面日志 | **已完成（2026-10-05 晚）**——三次环境中断 + 配额三连拒后主线程内联完成；调度史：①`ses_ef5a1741dffecHFaLCAbLyeUTf`（配额拒）②孤儿（网络中断杀，task_id 丢失；其脚本遗产被 v3 继承）③`ses_ef4d5158ffferBTM8tTAjV50Jo`（配额拒）④**主线程内联（非 subagent，配额阻塞降级，已报人类知悉）** |
| R2 | E1/E2 核侧/主进程侧修复（级联面/id/ok/树级/background） | R1 完成 | 红绿对照 + 回归数字 | **代码相已完成（2026-10-06 批 3，E1/E2 执行者）**——A/B/C/D/F 全落地：E2-① fail-close 翻转（P0-3 阶段 2）、E1 `stopSessionCascade`（registry/kernel 双腿 + 主 idle 补停 + S4 观测面 + L-4 核真相腿回收）、E2-② ok 扩「已确证终态」、R1-F1 abort 路径登记链、R1-F3 首跳裁定（无桥外直连）；红先证两跑全录（`evidence/e1e2_batch3_redfirst.md` §二~§六）；回归 = services/__tests__ 28 文件/253 用例全绿 + tsgo 双配置零错误（`test_reports/f20_live/batch3/**`）；变更档 `20261005_模块0_F20E1E2停止链路修复.md` 已更新（含历史档回链 §八）。活测验证属批 4（本波禁活测） |
| R3 | E3 治理族能力矩阵全平齐（原 task 面策略）：静态对账 → 理论核查 → 人类裁决 → 四落点落地 + 三层对账 | 批 1（`[P]`）；裁决 = 2026-10-05 人类批准 | 静态证据（`e3_static_recon.md`）+ `e3_theory_check.md` + `e3_matrix_decision.md` + 变更档 + CP-F20-0b 快照 + 批 2-A 变更档（四落点+L1+L2）+ **L3 报告（`e3_batch2_L3_report.md`）+ F-1 补齐变更档（`20261006_模块3_F20E3bash变体键补齐.md`）** | **三层对账 + F-1 全闭合（2026-10-06）**；GN-004（CP-F20-2）待拉起 |
| R4 | B 组二次深化（人类可见面 P1'/P2' + CP-F20-3 跃迁） | ~~F16 就绪~~（已就绪）→ Task 1/2/3 完成 | 人类可见收敛判据 + 跃迁证据 | **已并入 R5 执行**（判据/脚本于 2026-10-05 落地；活测随 R5 终波 2026-10-06） |
| R5 | 终波活测（批 3 通道 B 干净复跑 + 批 4 P1'/P2'/CP-F20-3） | 人类 2026-10-06 授权「只启动不杀 dev」+ 复跑 | L-1~L-5 全绿 + w6 修正探针复跑（G2/G3/G4 绿、G1 红 12.329s）→ **人类裁决：P1' 判红 + 追加批 B6** | **已完成（2026-10-06 夜）** |
| R6 | **追加批 F20-B6**（12.3s 滞后深度定位/修复 + 三态框架 + 收口） | 人类 2026-10-06 夜裁决（判红 + 追加批攻坚 + 波普尔之剑 + 三态设计议题） | B6-1 定位报告（file:line + 根因）→ B6-2 修复 → B6-3 G1 绿 → B6-4 三态框架呈裁 → B6-5 收口 | **开启（2026-10-06 夜）** |
| R7 | B6-3 排他终验复跑两轮（首轮不可判定〔窗口/点击〕→ 第 2 轮首次全程有效观测·G1 判红）+ R2 缺陷/耗时归因 + **B6-6（F1+F5）** + **Task 7/C2** 开发（2026-10-07 夜~10-08 凌晨；含环境链路修复与账本双写修复） | 人类 2026-10-07 开工指令「逐项攻坚直至闭合」 | b63c 两轮证据 + 归因报告 + B6-6/Task7 双批次（代码+测试+变更档） | **编码完成·待装载战役**（G1 重判 + 7.6 验收） |

### 批 3 执行记录（2026-10-06，subagent `ses_ef2ac61e0ffeXCj8Z7WJ76xWQv`，代码相）

- **A（E2-①）**：pnpm exec 红跑重钉现行真值 = **透传发 POST**（R1「已失败关闭」观测 = IPC 上游短路）；落地 fail-close 分支（`stopGovernanceChild` 头部）+ timing:581-601 改钉 + T-13 更名 + actorGate d3 映射三处连带（Guardrail ⑥ 论证）；8/8 绿。
- **B（E2-②）**：前提更正——human_aborted 到达形态 = `{state:'failed', reason:'human_aborted'}`，修前 ok 已 true；实际扩面 = `succeeded` 竞态（修前误报「停止失败」）。新导出 `isGovernanceStopConfirmedState` + sessionStreamIpc:77 接线。
- **C（E1）**：`stopSessionCascade`（registry 森林腿 ∪ kernel parentID 树腿 + busy 过滤 + 在途去重 + actor 严格祖先 + 越权 refused 登记）；挂点 ×2（`runInvocation` isAborted catch + `AgentSessionStream_Abort`）；渲染层 Inputbar 一行触发；S4 观测面落盘。RED = task 子会话首停终局 unknown（L-4 缺口实锤）→ GREEN = `failed(human_aborted)`。
- **D（R1-F1）**：`ensureSessionRowForAbortPersistence` + cancelled 事件/cancel 回调两路径；幂等钉定。
- **R1-F3 定案**：无桥外直连——0.5s = 核「收到 abort 即记」vs 桥「收到核 200 才记」口径差；cherry 唯一核直连 = KERNEL_MIRROR 只读 GET（`EurekaAgentService.ts:3801/:3813`）；级联收口点 = `runInvocation` isAborted catch。
- **通道 A**：目录全量 28 文件/253 用例全绿（timing 32/32、actorGate 16/16、f19e2 9/9 基线维持）；tsgo node+web 双 0。

---

## 四、批次台账（证据落点）

| 批次 | E | 状态 | 证据落点 |
|---|---|---|---|
| 批 1 | R1（对账）+ E3 静态/裁决 | **已完成**（R1 三件 + E3 静态/理论核查/裁决） | `evidence/r1_*.md` + `test_reports/f20_live/r1/**` + `e3_static_recon.md` + `e3_theory_check.md` + `e3_matrix_decision.md` |
| 批 2 | E3 落地（四落点）+ 三层对账 | **已完成**（2026-10-06：批 2-A 四落点+L1 326+L2 32/32；批 2-B L3 12 案 11 绿+0 红+2 观察项 + F-1 补齐三层闭环+属主非回归 + @logger 键序修正） | 批 2-A 变更档 `20261005_模块3_F20E3能力平齐四落点落地.md` + `e3_batch2_L2_config.md` + **`e3_batch2_L3_report.md` + `test_reports/f20_live/l3/**` + `20261006_模块3_F20E3bash变体键补齐.md` + `evidence/f1_kernel_respawn.log`** |
| 批 3 | E1→E2（核侧/主进程侧修复） | **代码相已完成**（2026-10-06 SubB；253 用例全绿 + tsgo 双 0）；**通道 B 活测待活测波次** | `20261005_模块0_F20E1E2停止链路修复.md`（§五~§八）+ `evidence/e1e2_batch3_redfirst.md` + `test_reports/f20_live/batch3/**` |
| 批 4 | B 组（人类可见面/跃迁） | **已执行（2026-10-06 终波，与批 3 通道 B 合并波次）：G2/G3/G4 绿、G1 红（12.329s）；P2' 首绿；CP-F20-3 = 3/4** | `test_reports/f20_live/wave/rerun_summary.md` + `w6_p1p2_fixed_2315.json` + `20261006_模块8_F20子视图终态呈现补齐.md`(已完成) |
| 批 5 | 收口（GN-004 + 主控登记） | 待启动（CP-F20-2 GN-004 已先行完成=警示放行） | `note.md` + GN-004 记录 |
| 批 6 | **追加批 F20-B6**（人类 2026-10-06 夜裁决）：委派区计数 12.3s 滞后深度定位（波普尔之剑）→ 修复 → G1 复跑绿 → 三态框架 → 收口 | **开启** | `note.md` + `test_reports/f20_live/wave/**` + `.trae/documents/20261006_模块0_F20B6*.md` |

---

## 五、依赖 F16 / 二次规划（GAP 待补清单）

| 编号 | 待补判据/脚本 | 现状态（2026-10-05 迁移） | 依赖 F16 的哪项 |
|---|---|---|---|
| GAP-1 | 停止后**人类可见收敛** | **判据已升级 = spec §5.1 P1' · 待 Task 4 验证** | F16 E1+E3（已就绪） |
| GAP-2 | **主/子双面收敛一致** | **判据已升级 = spec §5.1 P2' · 待 Task 4 验证** | F16 E1+E2（已就绪） |
| GAP-3 | 终止点击**复现脚本** | **已脚本化 = playwright 主轨 `r1_abort_replay.py` · 随 R1 实证** | F16 E2（已就绪） |
| GAP-4 | 机测与人类所见一致性 | **判据已建立 = F16-E4-1 第④步，并入 P2' · 待 Task 4 验证** | F16 E4（已就绪） |

- **二次规划触发条件**：F16 E1/E3/E4 通过 + 手法写回工艺锚点族 + rules-8。**已于 2026-10-05 满足并触发落地**（F16 人类复呈终审批准闭合；手册 §B-增补5 十六件注入；rules-8 按 F16 执行策略保持不动、范式级候选登记手册 §C 待人类终裁）。触发后动作（重写 P1/P2 人类可见面判据、R1 复现脚本、CP-F20-3 跃迁判据）已完成 = 本次 spec 增量。

---

## 六、三段交接

- **(1) 工程过程**：主控 S4.5 立项 → 六路代码只读深挖（六环节 + 工具面）→ 初版 spec → 人类判「规划了等于没规划」→ 深化轮（依赖 F16 + 二次规划 + R1 + 逐 E 深化）→ 开工（CP-F20-0）→ R1 对账完成 → E3 静态对账 → 理论核查 → 全平齐裁决（人类 2026-10-05）→ 批 2（四落点 + 三层对账 + F-1）→ GN-004 CP-F20-2（警示放行）→ 批 3 代码相（E1/E2）→ **终波活测（批 3 通道 B 干净复跑 + 批 4 修正探针复跑；人类 2026-10-06 授权「只启动不杀 dev」）→ 人类裁决 P1' 判红 + 追加批 B6**。
- **(2) 交接状态**：**未闭合（执行中）**——批 1/2/3 代码相/CP-F20-2 全闭合；**批 3 通道 B（L-1~L-5）全绿**；**批 4 = G2/G3/G4 绿、G1 红（人类裁 P1' 判红）**；**批 6（追加批 F20-B6）执行中——B6-1 定位已完成（15s 冷却窗根因）；B6-2 修复（方向 C 分相 C1 立即 / C2 待 F19 批落地后〔2026-10-07 共识更新：C2 改列独立批〕）→ B6-3 G1 复跑绿 → B6-4 三态框架呈裁 → B6-5 收口；F19 已由人类叫停（2026-10-07），两线协同由人类主持；**F19 线回应已收（协同 MD §九）+ F20 共识回应已发（§十；R1~R3 修正全采纳）——人类已裁定口径终稿（完整口径）+ 授权受控重启**；**〔2026-10-07 规划定稿〕F19 §十一 共识确认（共识达成·无讨论级遗留项）+ 人类裁定（§10.5）落痕 + B6 计划定稿（tasks Task 6/7）已落；开工前置 = 人类 Q1/Q3/Q4 定稿 + 开工指示（B6-2 未动工）；GN-004 计划审查随本批（结果由主线程后补，不预填）**。**〔原文保真〕** 前态：「批 2 = E3 四落点落地 + 三层对账 待启动；批 3 = E1→E2 修复代码相已完成；批 4 = B 组；批 5 = 收口。」
- **(3) 最终结果**：R1 证据三件 + E3 裁决案 + 变更档 + CP-F20-0b 快照 + GN-004 CP-F20-2 报告（警示放行）+ **终波活测证据（`test_reports/f20_live/wave/rerun_summary.md` + `w6_p1p2_fixed_2315.json`）**；关键证据 = 分段表与红先证 `evidence/r1_*.md` + 批 2/3 变更档 + 批 4 P2' 修复档 `20261006_模块8_F20子视图终态呈现补齐.md`（§五 待填）。

---

## 七、协同与进展登记（2026-10-08 晚，主线程）

### 7.1 B6-3 终验两轮实测（批C 前后）
- **b63d（批C 前）**：探针 t_conv = 2.823 / 2.976 / 4.21s；G1 = 红（探针口径；帧口径 2.48~2.82 呈报）；帧计数达标（R1=4/R2=3/R3=4）。证据 = `test_reports/f20_live/b6/b6_3_final_rerun_summary.md` §⑩。
- **b63e（批C 装载后；最小重载只重启 F20 electron、保留共享桥/核）**：探针 t_conv = ∈(2.115,3.402] / 2.814 / 3.861s；帧驱动末次终态 = 2.475 / 2.703 / 2.822s；批C 收益边际（探针 -0.16~-0.35s，帧口径 R3 -1.12s）；**两口径均无 ≤2s**。证据同摘要 §⑪。器械修边：`wlib.i7_process_check` 核口改按运行时 `CORE` 取（`wlib.py:319-322`，旧硬编码 4096 保留引文）。
- **段账**（`test_reports/f20_live/b6/b63d_segmentation.md`）：**tail 主导**（1.79~2.13s，占 59~71%）。
- **批C（B6-8）**：`EurekaAgentService.ts` C1 busy 轮询 coalescing（`EUREKA_STOP_BUSY_COALESCE_MS`=120ms）+ C2 预检去重（`EUREKA_STOP_PRECHECK_DEDUP_MS`=1500ms）；变更档 `.trae/documents/20261008_模块0_F20B8收敛压缩.md`；红先证 RED 4 失败/GREEN 6 过、受面 107/107、tsgo 双 0。

### 7.2 跨支线协同（F20×F21 桥容量）——发起方已备锚 + 己方停手
- **触发**（skill 卡 1 清单②③）：F20 G1 剩余大头 = 停止链桥/核 RTT（= **F2 域**）；F21 R10 在飞（W8 已改桥 `u0_http_bridge.py`；**W10-2 桥 workers/pool 容量**）⇒ 共享桥写面交叠。
- **协同锚点** = `.trae/documents/20261008_模块0_F20F21_桥容量与停止链收敛协同.md`（v0；含停手登记 §8.1 / 等待项 §8.2 / 未决 §七）。
- **己方停手登记**：F20 **不修改 `u0_http_bridge.py`**（F2 候选整体让位 F21 桥容量域）；本地复跑（只读驱动、不改桥）不属涉争面，可继续。
- **请求 F21 线**：确认 **W10-2 是否覆盖 listen backlog（`request_queue_size`，默认 5）**；F20 待其落地后复跑 b63e 取净收益，按 P1' v3 + O-2 重判 G1。
- **等待项**：F21 线回应（人类转达 / 同纪律信号触发）。

### 7.3 协同共识达成（2026-10-08，F20×F21）
- **共识成立**（episode B §11.1 = **7/7 ✅**）：① 装置无窗旗标 · ② 清场纪律 · ③ 桥生命周期 (b) · ④ offset 登记 · ⑤ 预算门 · ⑥ v28 知会 · ⑦ **backlog + 计数器（F21 采纳 → 新 W10-5）**。
- **F20 承诺**：装置补 `creationflags=0x08000000`；清场仅本栈 PID 族 + 跨线通告；桥生命周期倾向 (b)、重载前通告；offset 0 登记；预算门互认。
- **F2/backlog 归属 = F21 W10-5**（桥 backlog / 计数器 / 独立看护）；F20 **不实施桥改动**（承诺继续有效）。
- **F20 停手解冻**：双条件 ✓（共识 + 锚点调整）⇒ 解冻。
- **F20 待办（共识后）**：待 **W10-5 桥重载**（含 backlog）→ **b63e 复跑净收益** → P1' v3 + O-2 重判 G1（目标 ≤2s）→ B6-5 收口。
- **呈人类（待）**：Episode A 未决 #4（G1 若仍 >2s 的 C4/C5/C6 语义杠杆）；offset 登记落点备案。
- **锚点** = episode B `20261008_模块0_F21F20_多开共存与清场纪律协同.md`（§9~§12）+ episode A `20261008_模块0_F20F21_桥容量与停止链收敛协同.md`（§9/§11 收束）。

### 7.4 履约批完成 + 系统重启事件（2026-10-08）
- **系统重启**：2026-10-08 **17:14:25 机器 reboot**（续接通话中异常中断）。**反思**：疑多线叠加内存压力（W10-1 已预警：单实例 ≈2.6GB / 安全 N=3~4；本线全程挂 F20 dev + F21 多实例 + 长阻塞监听循环）⇒ 系统崩溃清空全部栈；**无单点泄露确证**。**教训**：① 监听改**短周期单发**、不挂长 sleep 循环；② 实例用完即清；③ 内联 python 引号易炸 → 一律脚本文件 + 先验语法。
- **F21 W10-5**：崩溃前 17:02 仅落 pre-snapshot；**17:19+ F21 已自行续做**（`probe_backlog_saturation.py` 17:24 + `green_backlog_run1.txt` 17:26）——桥 backlog 参数化进行中。
- **F20 履约批完成**（协同承诺 §9.2）：① **装置无窗旗标**——21 文件补 `creationflags`（`subprocess.run`→NO_WINDOW；分离 Popen→DETACHED|NO_WINDOW）；自检 AST **40 spawn 点 40/40 合规**（`env/f20_nowin_selfcheck.json`）；② **清场纪律**——`f20_env_rebuild.py::discover()` 改 **PID 族白名单**（删 cmdline 名匹配 #4/#6；新增 PID 登记 API + `--adopt`）；**红先证**（`env/f20_cleanup_redfirst.json`：旧名匹配误纳 F21 PID=RED / 新 PID 族不纳=GREEN，`criterion_valid=true`）。变更档 `.trae/documents/20261008_模块0_F20履约批装置无窗与清场纪律.md`。
- **残留登记**：110s 长轮询 = ad-hoc bash（无落盘脚本，已注释登记）；`f20_reload_min_apply.py` 全仓不存在（名实差异，实际唯一 discover 调用点 = `f20_env_rebuild.py`）；`gate_4096_baseline_only` 名匹配残留（只读门闩、不杀进程）。
- **F20 等待项 / 待办**：F21 **W10-5（桥 backlog + 计数器）落地 → 独立看护过渡 + 一次受控桥重载** ⇒ F20 按错峰次序（重载 → b63e → F21 W7 live）跑 **b63e** → P1' v3 + O-2 重判 G1（目标 ≤2s）→ B6-5 收口。

### 7.5 W10-5 通道 A 完成 + 待过渡通告（2026-10-08 晚）
- **F21 W10-5（桥 backlog 与独立看护收敛）通道 A 完成**：BRIDGE_LISTEN_BACKLOG=128（env 可调 /=5 回退）+ /healthz ridgeCounters（accepted/rejected/queueDepth…）+ 独立桥看护 launcher u0_bridge_standalone.py（(b) 方案）；RED/GREEN + 反事实 6/6；**通道 B（live 过渡）延协同窗口**（	est_reports/f21/r10/w10_5/runbook_transition.md：通告 → attach 起看护 → 精确杀旧桥 PID → 拉新桥 → 各栈重连验证）。
- **F22 FA-3**：跨支线协同纪律升 **v1.2**，新增 **I-11 主动监听**（链上各相关方按节奏主动重读锚点；默认每 2 分钟；阻塞性/异步两模式；共识/升级/超时三出口）——F20 现处「等待 F21 过渡通告」的监听态。
- **F20 待办**：等 F21 **过渡通告（重载窗口）** → 按错峰次序跑 **b63e** → P1' v3 + O-2 重判 G1（目标 ≤2s）→ B6-5 收口。

### 7.6 b63f（桥 backlog 后终验）——桥达标 / t_conv 当前不可判定（2026-10-08 晚）
- **F20 自起环境**（整机重启后；人类裁决「F20 自起环境跑 b63e(最快)」）：dev default + **桥 8770 = F21 W10-5 硬化**（/healthz.bridgeCounters：listenBacklog=**128**、workerCapacity=24）+ 核 4096；out/main 18:23:10 重建含 B6-6+C2+批C。
- **b63f 结果**：**桥机判达标（F2 根因收敛 ✓）**——ridgeCounters Δaccepted=**+4481** / **Δrejected=0** / ΔqueueDepthMax=0 ⇒ 全窗**零连接级拒连**；但 **t_conv = 当前不可判定**（整机污染：CPU 100% / FreeMem 5.7GB / **F21 r10/w7_1 在飞** ⇒ R1/R2 未收敛、R3 未起；R1 停留下限 14.0s / R2 13.2s）。非桥有害。
- **MB-3**：仅 R2 出帧（+4）；R1/R3 零帧（stop 未确认 / 未启动）。
- **证据**：wave/b63d_20261008_182838.json + r1/r2/r3；摘要 §⑫。
- **待办（接续）**：待**机器负载回落**（CPU 低 + F21 w7_1 结束）→ **错峰净跑 b63f** → P1' v3 + O-2 重判 G1（目标 ≤2s）；错峰次序（共识）= 重载 → F20 先 → F21 W7 live（本轮 F21 先跑 w7_1，未错峰，登记）。

### 7.7 b63f 净跑（CPU 13% 窗，2026-10-08 晚）——仍污染 / 桥达标 / G1 当前不可判定
- 探针 w6_p1p2_b63d.py 原样（18:54:49–19:00:14）；桥 ridgeCounters Δaccepted +1313 / **Δrejected=0** / ΔqueueDepthMax=0 ⇒ **backlog 目标持续达标 ✓**。
- **仍未净**：F21 
10/w7_1 在飞（f21_new 27/29/31）+ F17 B3 并行 + **共享核 4096 中途重启**（8892 死→15064，18:55:31，恰落 I7 与 R1 之间）。
- t_conv：R1 ∈(2.679,3.664] / R2 **7.867s** / R3 4.165s（探针红）；G2/G3/G4 绿；MB-3 12 帧（各轮 4）。
- **结论**：桥 backlog 净收益 Δs 与 G1 ≤2s = **当前不可判定**（不可归因桥；同窗多重污染）。
- **接续（待人类裁决）**：需**真正独占窗**（F21+F17 静默 + 无核 config 重启）方得可比净收益；备选 = **self-iteration 全隔离实例**（自带核/bridge，避共享搅动）——见下。

### 7.8 资源护栏落 AGENTS.md v30 §4.16 + 两次崩溃反思（2026-10-08 晚）
- **两次整机崩溃重启**：`17:14:25` / `~20:14:01`（均我执行 F20 重操作时）。**根因反思**：我并存 **2 套 dev + 2 核 + 2 桥 + ~10 subagent（各 = 独立 opencode 会话 ≈0.9GB）+ playwright 浏览器 + 长阻塞监听循环**，无资源预算 → 28GB 机器耗尽 → 内核崩 → 重启；且未清即叠、playwright 悬挂泄漏。
- **护栏落**：AGENTS.md **§4.16「实验/活测资源护栏」**（**v30**；七条 = 单一重栈 / spawn 资源门【≥6144MB + 无其它重实例】/ subagent 预算【≤2、优先 resume、只读轻量】/ 禁长阻塞循环【短周期单发】/ 收尾即清【PID 精确、禁树杀】/ playwright 卫生【超时即放弃】/ 崩溃即停上报）。改前 SHA256 `87325040187FA8A84689E657F1B6DD3A5E6A99180E882B243BD6DBF67F9FE42C` → 改后 `0A4EF47D622AE246E8BAFB58760946B9C92081EC46F10DAC2C0511348488093D`；快照 `.trae/documents/archive/assets/entry/20261008_v30前快照/AGENTS.md`；留痕 `.trae/documents/20261008_模块0_AGENTS_v30资源护栏.md`。
- **F20 承诺**：此后**单一重栈**（不并存 default+SI）、subagent ≤2、短周期单发、收尾即清、崩溃即停。
- **SI 任务暂停**（2 栈并存 = 事故源）；如仍需隔离测量 → **先停 default 再单起 SI**（或改走协调共享窗）。

### 7.9 B6-3 G1 干净实测 + 器械修订 + 规则边界（2026-10-08 晚）
- **干净环境自起**（fresh boot 后 F20 单栈）：核因 CDP「空 url page target」未 spawn renderer 致 playwright `connect_over_cdp` 恒超时（「agent 呆住」根因）——**修复 = 先 `pw_prewarm.prewarm()`**（唤醒空页）再 connect；新增 `test_reports/f20_live/env/f20_kernel_up.py`（prewarm 内建 + ensureReady，补 `f20_env_rebuild.py::ensure_kernel` 漏 prewarm 的缺陷）。环境对齐：vite 5173 / CDP 9333 / 核 4096 / 桥 8770（backlog 128、rejected=0）/ runtime_ports 一致。
- **G1 干净实测（当前代码）**：t_conv = **1.814s（b63d R3，绿）/ 2.166s / 2.336s（b63d R1 原始）/ 2.653s（b63h R1/R2）** ⇒ n=4，**p50≈2.25s，p95≈2.6s**（样本少，p95≈max）；**典型 ~2.2~2.6s，非稳定 ≤2s**。MB-3 帧计数 293/223（绿）；G4 绿；I7 器械自检过。证据 = `wave/b63d_20261008_203302.json` + `wave/b63h_20261008_204927.json`。
- **器械缺陷 4 项已修**（subagent `ses_ee473fa0cffeaUjSXPp87C0sBU`；新探针 `w6_p1p2_b63h.py`，b63d 保留）：H1 MB-2 早退 vs 连拍（改持续至 streak≥2/15s deadline）；H2 C1-3 id 空间错配（cherry↔核映射）；H3 MB-3 帧计数并入；H4 R2 场景鲁棒性。红先证 RED+GREEN 全过。
- **规则边界（人类 2026-10-08 裁决）**：**§4.16 v31** = 补「适用范围」澄清——本节只约束**测试装置自身的监视/轮询循环**，**被测 DUT 场景工作负载**（如探针让子代理跑 `sleep 600` 模拟长任务）**不在限**（修「规则自锁测试场景」致子代理拒答）；**§4.16 v32** = 补「单次测试时限」硬上限——**单次测试/复跑 ≤5min；超 5min 无论何因一律禁；确需 >5min 须显式向人类澄清必要性 + 请示授权豁免该特定轮次**。变更档 `.trae/documents/20261008_模块0_AGENTS_v31范围澄清.md` + `20261008_模块0_AGENTS_v32单次测试时限.md`。

### 7.10 人类决策（2026-10-08 晚）+ 接续
- **决策1 = A**（§4.16 只约束测试装置，不管 DUT 场景）→ 已落 v31。
- **决策2 = 先不做**：**先扩样本看 p50/p95 水平 → 完事后追加插桩归因（贡献占比）→ 分析优化空间及代价 → 再决策**。
- **新纪律**：单次测试 ≤5min（v32）——后续扩样本/归因探针须内建时限（缩短单轮/减少轮数/拆分）。
- **接续**：① 扩样本（b63h 探针，≤5min/次，累计 n≥9~12）→ p50/p95；② 插桩归因（停止链分段计时）→ 贡献占比 + 优化空间 + 代价评估 → 呈人类决策2。

### 7.11 场景自锁修复 + 扩样本 p50/p95（2026-10-08，人类裁「先扩样本」）
- **环境恢复**（主线程前置准备）：F17 闭合后单栈自起——期间遇 `start_dev` 因生产版 `Cherry Studio.exe` 占 23333 而 `--no-kill` 退出 ⇒ 以 `EUREKA_API_PORT=23334`（`runtime_ports.base()` 支持 env 优先）避开；补 `f20_env_rebuild.py::ensure_kernel` 漏 prewarm 的缺陷（新增 prewarm 前置）+ 新增 `env/f20_kernel_up.py`。
- **场景自锁修复**（subagent `ses_edfbbe5dbffexugRX8221aclsj`）：根因双因 = §4.16 v32「单次 ≤5min」（sleep 600=2×）+ 第 4 条「禁长阻塞」。修复 = 子提示词**逐字引述 §4.16 v31 真实豁免条款**（锚在规则既有豁免，非自授权）+ `sleep 600→240`；**18/18 轮场景就绪**（tail 全 busy=3/blocks=3）。新探针 `w6_p1p2_b63k.py`（`97B7A8FD…`）/ `w6_p1p2_b63k2.py`（`D2EBC2D8…`）；判据函数 diff 核证**零改动**。
- **扩样本 n=9（18/18 轮零污染；foreign_busy=[]/f21_new=0/桥 rejected=0）**：
  - **b63k2（采样开销最小化 → 更贴近真实「点停止→界面收敛」）**：`[3.313,2.590,3.095,1.725,2.930,2.648,2.231,2.234,2.781]` ⇒ **p50=2.648s / p95=3.226s**；mean 2.616；≤2s 1/9、≤3s 7/9。
  - **b63k（同口径对照）**：`[3.324,4.499,2.677,3.081,3.183,2.603,4.039,2.387,3.529]` ⇒ p50=3.183 / p95=4.315；≤2s 0/9。
  - ⇒ **当前代码 t_conv 典型 ~2.6~3.2s（p50 2.65 / p95 3.23）——非稳定 ≤2s，G1 未达**；采样观测开销贡献 ~0.6s（均值 3.26→2.62）。
  - 单次调用 75.7~131.7s（≤5min ✓，v32）；avail 5967~7427MB（一次瞬态 <6144 随即回升）。证据 = `wave/b63k_samples_summary.json` + `b63k_scenario_fix_evidence.md` + `b63k_reslog.jsonl`。
- **接续**：按人类定序 → **追加插桩归因（贡献占比）→ 优化空间 + 代价评估 → 呈人类决策 2**。

### 7.12 t_conv 插桩归因 + 优化空间/代价（2026-10-08，人类定序第二步）
- subagent `ses_edf96040efferNIiBs1CMvXgVC`。**分段（n=10 干净，和闭合残差≈0）**：
  - ① dispatch（click→IPC）0.038s / **1.4%**
  - ② preflight（短路三腿 `shouldShortCircuitTaskStop`）0.858s / **32.0%**
  - ③ interrupt（→核 cancel→桥→核 abort）0.301s / 11.2%
  - ④ confirm（cancel→C2 终态帧；核 idle 结算 + 确认轮询 RTT）1.200s / **44.8%**
  - ⑤ render（→DOM 收敛 + 采样量化）0.280s / 10.5%
  - front(①②③)≈1.20s(44.7%)｜tail(④⑤)≈1.48s(55.3%)。最大贡献 = **④confirm + ②preflight**。临界子 10/10 = task 子（非 gov）。
- **优化表（O1~O9，详见报告）**：O1 preflight 去重扩围 −0.2~−0.4s（低/无需裁）· O2 腿③ coalesce −0.1~−0.3s（近不变语义/**需裁**）· O3 腿②③合并一次往返 −0.1~−0.2s（中）· **O4 桥 accept 容量硬化 F2 −0.3~−0.8s 跨段（中高/**共享面·需裁**）** · O5 coalesce TTL 调参 ±≤0.1s · O6 confirm 50→25ms ≤0.05s · O7 乐观帧（大但违 T-13，不建议）· O8 收敛观测 push 化(C4) ≤0.3s（观测）· **O9 分离 confirm 内「核 abort→idle 结算」vs「轮询 RTT/陈旧」（0 收益·定因·决策前置）**。
- **结论**：距 ≤2s 需在临界路径压 ≥0.68s。**乐观**（④ 主体=RTT 膨胀、F2 生效）⇒ O1+O2+O3+O4 组合 −0.6~−1.3s ⇒ ~1.5-1.9s（**可达 ≤2s**）；**保守**（④ 主体=核 abort 结算延迟、cherry 侧不可压）⇒ 上限 ~2.2-2.5s（**难达**）⇒ **先做 O9 判别实验**再投 O4/O5。
- 器械自检 + 红先证 5/5 有效；报告 = `test_reports/f20_live/b6/b63k3_seg_attribution_report.md`（`A20998DC…`）。
- **接续**：呈人类决策 2（推荐先 O9 低代价判别 → 再定 O1~O4 组合）。

### 7.13 现状锚点（关键信息·权威）：t_conv 分段表 + 优化表（2026-10-08，人类认可为关键信息）
> 该二表 = F20 性能面**决策依据现状锚点**；O9 结果回填后更新本二表（表内标「O9 后」）。

**表 A：t_conv 分段分解（当前代码，n=10 干净样本，和闭合残差≈0；主口径 = 逐子临界路径）**

| 段 | 含义（锚点） | 均值s | 中位s | 占比 |
|---|---|---|---|---|
| ① dispatch | click → `P2 stopGovernanceChild invoked`（IPC） | 0.038 | 0.034 | 1.4% |
| ② **preflight** | → `F20 C1-3 stop short-circuit`（`shouldShortCircuitTaskStop` 三腿：本地DB + 桥 gov-status GET + 全新鲜核 busy GET） | 0.858 | 0.863 | **32.0%** |
| ③ interrupt | → 核 `cancel`（`/api/session/:id/interrupt` → 桥 → 核 abort） | 0.301 | 0.349 | 11.2% |
| ④ **confirm** | → `F20 terminal frame emitted`（C2 帧；核 abort→idle 结算 + 确认轮询 RTT/陈旧） | 1.200 | 1.019 | **44.8%** |
| ├ ④a 核 abort→idle 结算〔O9 后〕 | 核首受 abort → 会话退出 busy（核 `/session/status`） | **≈0.001** | ≈0.002 | **≈0%（≤0.1%）** |
| └ ④b 检测（cherry 可压）〔O9 后〕 | 核 idle → C2 帧 | ≈1.634 | — | **≈100%** |
|   ├ ④b-1 编排 | 核首 cancel → coordinator abort 达核（preflight 尾 + 逐块停链 + 中断请求） | ≈0.904 | — | ≈55% |
|   └ ④b-2 confirm 环 | abort 达核 → 帧（interrupt 应答 + 桥往返 + 1~2 拍轮询 + 发帧） | ≈0.731 | — | ≈45% |
| ⑤ render | → t_conv（DOM 收敛 + 采样量化） | 0.280 | 0.307 | 10.5% |

- front(①②③)≈1.20s(44.7%) ｜ tail(④⑤)≈1.48s(55.3%)；**最大贡献 = ④confirm + ②preflight**；临界子 10/10 = task 子。
- 汇总：t_conv n=9（b63k2）**p50=2.648s / p95=3.226s**；n=10 p50=2.781 / mean=2.677；≤2s 1/10。

**表 B：优化空间 + 代价（离 ≤2s 需在临界路径压 ≥0.68s）**

| # | 段 | 动作 | 预计收益 | 代价/风险 | 触语义 | 需人类裁决 | 可行性 |
|---|---|---|---|---|---|---|---|
| O1 | ② | preflight 去重扩围（TTL 1500ms→覆盖级联轮/按停止周期键） | −0.2~−0.4s | 低（只复用只读判定，fail-safe 不变） | 否 | 否 | 高 |
| O2 | ② | 腿③ 改走 coalesce 快照（现全新鲜） | −0.1~−0.3s | 中（涉 f19e2 反激护栏） | 近不变 | **是** | 中 |
| O3 | ②③ | 腿②③ 合并一次桥往返 | −0.1~−0.2s | 中（改编排，护栏保留） | 否 | 否 | 中 |
| O4 | ④(+根因) | 桥 accept 容量硬化 F2 | **前提未成立〔O9 后〕**：6/6 窗 rejected=0 / queueDepthMax=1 / workerBusy≤3/24 / LB=128（W10-5 已硬化）⇒ 收益 **downgrade ~0~低** | 中-高（**共享面**） | 否 | 是 | 低 |
| O5 | ④ | coalesce TTL 调参（120ms） | **〔O9 后〕** confirm 环仅 1~2 拍 ⇒ 上限 ~0.1~0.2s（低） | 低 | 否 | 否 | 中 |
| O6 | ④ | confirm 间隔 50→25ms | ≤0.05s | 低（请求翻倍） | 否 | 否 | 低 |
| O7 | ④ | 提前发乐观帧 | 大 | 高（违 T-13 确证口径） | **是** | **是** | 低（不建议） |
| O8 | ⑤ | 收敛观测 push 化（C4） | ≤0.3s（观测量化，非产品） | 低-中（触 F18/F16） | 否 | 否 | 中 |
| **O9** | ④ | 分离「核结算」vs「检测」 | **已办〔O9 后〕**：④a 核结算 ≈0.001s(≈0%) / ④b 检测 ≈1.63s(≈100%)——**主导在检测侧·cherry 可压** | 极低 | 否 | 否 | **已完成** |

- **可达性判定（O9 前）**：乐观（④ 主体=RTT 膨胀、F2 生效）⇒ O1+O2+O3+O4 ⇒ ~1.5-1.9s（**可达 ≤2s**）；保守（④ 主体=核 abort 结算延迟、cherry 侧不可压）⇒ 上限 ~2.2-2.5s（**难达**）⇒ **先 O9 判别**。
- **可达性判定（O9 后）**：**乐观路径成立、保守路径证伪**——④ 非核结算锁定（≈0），**全部 cherry 侧 ⇒ 原理上可压**；但压缩**不靠 O4/O5**（O4 前提未成立·O5 低收益），须靠 **O1+O2+O3（②preflight，与 ④b-1≈0.90s 重叠）+ 压 interrupt 往返/停链串行（④b-2≈0.73s）**；**多杠杆组合、无单点银弹**（同 b6_3c §B.4）。
- **新增杠杆行（O9 后建议）**：**O10 = 压缩 ④b-1 编排**（核首 cancel→coordinator abort 达核 ≈0.90s；含 preflight 尾 + 逐块停链 + 中断请求——与 O1/O2/O3 重叠）｜**O11 = 压缩 ④b-2 confirm 环**（abort 达核→帧 ≈0.73s；interrupt 应答 + 桥往返 + 1~2 拍轮询——压中断往返/停链串行）。

### 7.14 人类批准（2026-10-08）：O9 定因专项
- **批准 O9 定因**，委派 subagent 专项打枪，**要求显式调用波普尔之剑（popper-sword-coding）**。
- 完事后**回填 §7.13 两表**（标「O9 后」）并呈报人类。

### 7.15 O9 定因完成（2026-10-08，人类批准）——§7.13 两表已回填（标「O9 后」）
- subagent `ses_edf7cc3a8ffeztk1dBR2sti56M`；n=6 干净轮；**红先证 6/6**；器械自检过。双时间轴可观测化：**核直连 `/session/status` 采样**（`http.client` 持久连接，~12–19ms 分辨率，**不经桥** ⇒ 不被 120ms coalesce 遮蔽）+ dev stdout 帧锚 + 核 `opencode.log` cancel 行 + 桥 `bridge.log` 出站。
- **结论：④ confirm = 100% cherry 侧可压**——
  - **④a 核 abort→idle 结算 ≈ 0.001s（≈0%，≤0.1%）**；
  - **④b 检测 ≈ 1.634s（≈100%）**；**保守路径（④=核结算不可压）证伪**。
  - 机制：点停止 → 主会话 abort（**桥外直连**）→ 核原生级联 `cancel×4` 使目标子会话 `busy→absent` **原子消失**（t_idle≈t_cancel）；coordinator 会话流中断（`u0_http_bridge.py:1373` 仅 `await interrupt_session` 无轮询）后到、核已 idle ⇒ **幂等 no-op**、confirm 首拍即见 idle。
- **④b 细分**：**④b-1 编排 ≈0.90s（55%）**（核首 cancel→coordinator abort 达核：preflight 尾 + 逐块停链 + 中断请求）｜**④b-2 confirm 环 ≈0.73s（45%）**（abort 达核→帧）。
- **表 B 更新（O9 后）**：**O9 = 已完成**；**O4 前提未成立**（6/6 窗 `rejected=0` / `queueDepthMax=1` / `workerBusy≤3/24` / `LB=128`，W10-5 已硬化）⇒ 收益 **downgrade ~0**；O5 上限 ~0.1-0.2s；**新增 O10/O11**（压 ④b-1 / ④b-2）。
- **≤2s 可达性（O9 后）**：**乐观成立、保守证伪** ⇒ ④ 原理上可压；但**无单点银弹**，须 **O1+O2+O3（②preflight，与 ④b-1 重叠）+ 压 interrupt 往返/停链串行（④b-2）** 组合。
- 报告 = `test_reports/f20_live/b6/b63k4_o9_discriminant_report.md`（`06A9C27A045EF366BEFD8C0D073D8077B5D797E233A05CCA20FE4FE6B1C9039D`）。
- **待办（主线程）**：O9 判据/脚本（K1~K6）= 新工具 ⇒ 按 rules-6 写变更档 + 拉 GN-004 独立审查（本 subagent 未自行闭合）。

### 7.16 人类部分裁决（2026-10-08）+ O10/O11 归属分析
- **裁决**：**O1 认可** · **O2 认可（做，语义基本不变）** · **O4 表格留痕（不动桥）** · **O7 表格留痕、不做**。
- **代码归属定性（供 O10/O11）**：
  - **② preflight** = `shouldShortCircuitTaskStop`（`EurekaAgentService.ts:3653`）——**eureka 自建**（F20 B6-2c/C1-3，2026-10-07；为跳过「注定 {ok:false} 的治理首停」，三腿：本地注册来源 + 桥治理记录 GET + 核真相对账）。
  - **④ confirm** = `ChildSessionCoordinator.stop()` 的 `interrupt → pollBusy` 确认闭环（`channels/ChildSessionCoordinator.ts:166-223`）——**eureka 自建**（F14/SB2「方案C」+ F19；为实现 **T-13「HTTP 200 不是证据、须确认核 idle」**）。
  - ⇒ **两者均为我方工程逻辑，非 cherry 原生**（cherry 原生 agent 已整体替换为 opencode 核 + 自建治理/协调层）。
- **O10 = ②preflight + ④b-1 编排的聚合**（O9 证两者重叠同一区域）⇒ **做 O1/O2/O3 即落地 O10，无需二次设计/刺探**。
- **O11 = ④b-2 confirm 环**（coordinator session-stream interrupt 往返 + 首拍 poll）⇒ **需二次设计 + 刺探**：分辨 0.73s 内「interrupt 请求往返」vs「poll/发帧」占比；且 **O9 已发现「核原生级联先 abort、我方 interrupt 后到且冗余」** ⇒ 设计空间 = 依赖核原生级联 / 缩短或并行冗余 interrupt / push 化确证（须与 T-13 证据链兼容）。

### 7.17 进入支线间协同（2026-10-09，人类指令「从全局考虑」）
- **人类裁决**：不许简单直修（O1/O2/O3 直改）；**奠基阶段须全局视野**——停止链卡点疑与 **F14（会话抽象统一）/ F19（委派生命周期）/ F17（渲染幂等一致加速）** 等核心支线意图/构建交错；**进入支线间协同**；准备异步协同规划后呈人类（人类主持唤起各支线负责）；并二次检查卡点间交叉问题（防打地鼠）。
- **二次刺探**（subagent `ses_edf3f2ecfffeEZJgHtWJpte2CP`，popper-sword-coding）= 完成。**交错图结论**：**② preflight = F20 局部**（「双停」是 Eureka 自有停止链结构，非 F19 设计）；**④ confirm = F14（协调器/T-13 证据链）× F19（生命周期/settleFromEvidence）共享面**；**⑤ render = F18（呈现）× F17（幂等/收敛）共享面**；**③ interrupt 受 F21 桥制约**；**12.3s 历史红根因 = F19-E2 的 15s 反查冷却（`SELF_HEAL_LOOKUP_COOLDOWN_MS`，`AgentChat.tsx`）**——F20 C2 仅绕过未删。
- **分类**：F20 局部可修 = ① / **② O1+O3** / ③ / C1-3 / C2 帧；跨支线须协同 = **② 腿③（O2，F19-E2 护栏）** / **④ confirm（F14×F19）** / **⑤ render（F18×F17）**；附属卡点（15s 冷却 / confirmed-empty REPLACE / task 子 early error / 终态回退 re-put）均属他线构建、F20 已局部止血/绕过。
- **交叉问题（防打地鼠）**：④ O11（push 化确证）会改 F14 T-13 证据链而 F19 押同链 ⇒ **三线各改各的必互相打回**；② 腿③ 与 F19-E2 同源（O2 削弱护栏）；⑤ 与 F17-B3 订阅面直接耦合；写者分权须重议；③/④ 经桥属 F21 域。
- **协同锚点（发起方备锚 v0）** = `.trae/documents/20261009_模块0_F20停止链性能_跨支线协同.md`——含交错图/分类/交叉问题/涉事全集/**冻结面**/未决/停手登记/等待项/各签名节。
- **涉事支线全集** = **F14 / F19 / F17 / F18 / F21**（+ F20 发起方）。
- **F20 停手登记**：④ confirm / ⑤ render / ② 腿③（O2）/ O11 的 **F20 侧改动已停**（解冻条件 = 共识成立 + 本线锚点调整）；**例外** = ② O1/O3（F20 局部）+ 只读刺探。
- **等待**：人类主持跨支线协同（唤起各支线负责）→ 待各线回应 → 发起方逐条答复 → 共识/呈裁 → 各自调整 → 双条件解冻。

### 7.18 跨支线协同：五线回应 + 发起方逐条答复（2026-10-09）
- **五线全部回应**（协同锚点 §九 9.1~9.5；F14/F19/F17/F18/F21）：
  - **F14**：口径修正「**状态权威 ≠ 证据通道**」（协调器持状态机；证据经注入通道 `interrupt`/`pollBusy`）；**O11 分两层**——(i) 证据通道 push 化（**F14 零改动**、F20 侧）/(ii) 确证闭环 push 化（触 F14 资产）；**建议优先 (i)**；T-13 与 push 兼容、**O7 否决维持**。
  - **F19**：**15s 冷却保留原值作兜底、不改**；**② 腿③ coalesce 判定等价、但收口路径必须全新鲜**（可调用点参数化/薄封装，**否决改共享函数默认**）；**建议优先 O3**（自然消解腿③）；R2 **无新增写入者**；p95 不表态（人类）。
  - **F17**：**⑤ 成本修正为 ~10ms/块（修复后）、非旧 ~40ms**；⑤ 含产品翻转 ~0.1s + 观测量化；提**联合复验提案**；O8 须澄清「观测 vs 产品」。
  - **F18**：**⑤ 真实渲染翻转 ~0.1s**（主体属观测量化）；**MB-2 判据锚语义固化**（不得单方改）；**禁「强制重渲」反模式**；O8 须分离观测/产品口径。
  - **F21**：**桥非已知瓶颈**（healthz rejected=0/queueDepthMax=1/LB=128）；**量测先于归因**；③/④ 跨桥段属 F21 管理面。
- **F20 逐条答复**（协同锚点 §十）：**全采纳**；澄清 O8=观测侧（非产品第二通道）、「强制重渲」所指（= C2 帧经 `updateOneBlock` 正常订阅重渲，非 bypass）。
- **收敛方向（§10.6）**：**F20 侧可在不触他线资产下取量** = **O1 去重扩围 + O3 腿②③合并一次往返（自然消解 O2）+ O11(i) 证据通道 push 化（最大杠杆，F14 零改动）**；⑤ 产品空间 ~0.1s（F17-B3 已优化）；**不改 F14/F19/F17/F18/F21 资产**。
- **协同锚点** = `.trae/documents/20261009_模块0_F20停止链性能_跨支线协同.md`（**v1**）。
- **待**：协调者收束共识 + 呈人类未决（p95 口径 / O11(i) 源选型 / ③ 桥内占比实测 / F14-问 6d）。

### 7.19 协同后全局规划（2026-10-09，人类批准解冻）——表 A/B 协同后更新 + 规划 + 串并行
**表 A/B 协同后更新（v1 后）**：
- **表 A**：④ 归因按「**证据通道**」（F14「状态权威 ≠ 证据通道」）；⑤ 拆「**真实产品翻转 ~0.1s**」+「**观测口径量化**（F17 ~10ms/块 · F18 ~0.1s）」。
- **表 B**：**O2 降级**（F19：腿③ coalesce 判定等价、收口须全新鲜；**建议优先 O3 自然消解**）；**O3 提升为首选**；**O4 确认死**（F21：桥非瓶颈 rejected=0/LB=128）；**O8 澄清 = 观测侧**（非产品）；**O11 拆 O11(i) 证据通道 push 化（F14 零改动·最大杠杆）/ O11(ii) 确证闭环 push 化（触 F14·备选）**；O5/O6 维持低收益。
**规划（分阶段）**：
- **P1**：F20 局部 ②=**O1 去重扩围 + O3 腿②③合并一次往返**（同文件同区，一批；红先证 + 测试）。
- **P2**：**O11(i) 证据通道 push 化**（先**设计刺探**选源 → 实施；EurekaAgentService 侧接线，F14 协调器零改动）。
- **P3**：**联合复验**（F20 探针 + F17 B3-P3 同窗共载，§4.15 协调窗）→ G1 终判（P1' v3）。
- **P4**：B6-5 收口（GN-004 + 主控 + craft + current-note + D-1~D-4 呈裁）。
**串并行策略**：
- **串行**：W1（② O1+O3）→ W2（④ O11(i)）——同文件 `EurekaAgentService.ts`，避免写冲突。
- **并行**：W1 ∥ W3（W3 = 只读刺探：O11(i) 源选型 + ⑤ 构成分解 + ③ 桥内占比）。
- **门**：§4.16（≤2 subagent 并发 · 单栈 · ≤5min/次 · 收尾即清）。
- **需再二次刺探 = 是**：O11(i) 源选型（核原生事件 / 桥 SSE / 周期核查询）+ ⑤ 构成分解 + ③ 桥内占比。

### 7.20 人类裁定（2026-10-09，协同收束前）——刺探先行 + 深度设计
- **批准解冻 F20 局部面**（O1 / O3 / O11(i)）；他线资产面保持冻结。
- **微调两条**：① **刺探先行 + 深度设计好，再整体规划修复波次**（不「一边做一边刺探/规划」），避免低概率打地鼠风险；② 先更新锚点对齐现状 → 委派**专项刺探**（必要时**波普尔之剑**）→ 完成后**整体考虑串并行波次策略** → **再更好锚点** → 汇报。
- **协同锚点 §十一**：共识草表 C1~C9 已达成；未决 U1~U4 = p95 口径（人类）/ O11(i) 源选型 / ③ 桥内占比 / F14-问 6d。
- **当前策略**：不实施，先刺探（三项：O11(i) 源选型+深度设计 / ⑤ 构成分解 / ③ 桥内占比）。

### 7.21 专项刺探完成（2026-10-09）——O11(i) 设计 + ⑤/③ 实测
**刺探 A（O11(i) 源选型 + 深度设计）** = subagent `ses_edf0c64e9ffe2WEOCr61e9GdRG`（popper-sword）：
- **推荐源 = 核原生事件流 `session.status/idle`**（cherry 侧 **in-process busy mirror**，经既有 `GlobalEventStream.tap()`；零改 GlobalEventStream）；回退 = coalesced 查询；桥 healthz/SSE 排除（healthz 无 per-session busy；新建桥 push 触 F21）。
- **设计 = F20 侧**（`EurekaAgentService.ts`，~40–80 LOC）：`kernelBusyMirror` + `probeKernelBusyNearRealTime`（三态 `true|false|'unknown'` 不变）+ seed（连接时快照）+ 喂两处 `pollBusy` 闭包 + env 开关 `EUREKA_STOP_BUSY_PUSH`；**F14 `ChildSessionCoordinator` 零改动**（证据通道本就是注入点）。
- **④b-2 预估 0.731s → ~0.08–0.25s（省 ~0.45–0.65s）**（只触轮询腿；④b-1 编排 ≈0.90s 不动）。
- **F14-问 6d 表态**：不改协调器 `:290-304`；push idle 证据经 `pollBusy` 进入、结算仍走协调器单点（不新增第二写者）。
- **不确定（实现前须闭合）**：abort 场景 `session.status{idle}` 必达 cherry（静态强支持、live 未验）；④b-2 应答腿 vs 轮询腿实测占比；seed × SSE 重连窗竞态；`retry` 语义按 busy。

**刺探 B（⑤ 分解 + ③ 桥占比）** = subagent `ses_edf0c57f3ffeXPi9eOTtIP2WYg`（popper-sword）：
- **⑤ 真实产品帧翻转（C2 帧→DOM 实际翻转）≈ 0.47~0.66s（均 0.54s）**——**显著大于 F17/F18 回应的 ~0.1s**（F17「~10ms/块」= B3-P2 后**单块重渲工作量**，**非**「帧→DOM 收敛链端到端」）。⇒ **⑧ 有真实产品空间**（重开协调点：F17/F18）。
- **探针 t_conv 标签系统性偏早 ~0.32~0.46s**（`dt` 先记、`await ev(MB_JS)` 在渲染提交期被拖）⇒ **实测 t_conv 低估真实收敛 ~0.4s** ⇒ **判据须器械校准**。
- **③**：桥 interrupt 端点固定开销 **~174.5ms/请求**（核直连仅 2.5~12.5ms）；③_total median 0.302s；**桥 interrupt 完成晚于核 cancel ~0.5s** ⇒ **③ = 残余间隙、对 cancel 的桥内占比 ≈0**；但**桥 ~150ms/请求固定开销**是桥驱动腿（②预检 / ④轮询 / interrupt 确认）的真实放大器 → **F21 关注（非容量瓶颈）**。
- 红先证 5/5（`f20_b3_redfirst_out.json`）；报告 `b6_waveB_probe_report.md`（`3943129A…`）。

### 7.22 波次规划（串并行策略 · 待人类裁）
- **W0 器械校准（前置·可并行）**：修正探针 t_conv 标签早期偏差（~0.4s，CDP eval 提交期拖时）→ 得**真实** t_conv 判据；⑤ 产品翻转单列。
- **W1 ②（F20 局部）**：**O1 去重扩围 + O3 腿②③合并一次往返**（同文件同区，一批）。
- **W2 ④（F20 侧）**：**O11(i) 证据通道 push 化**（mirror + pollBusy；F14 零改动；需先 W0 校准 + 先 Live 验 abort-idle 必达）。
- **W3 ⑤（重开协调点）**：F17/F18 对「真实产品翻转 ~0.5s」重新表态 → 是否立 **O12（⑧ 产品侧杠杆）**。
- **W4 联合复验**：F20 探针 + F17 B3-P3 同窗共载（§4.15）→ G1 终判（P1' v3）。
- **W5 收口**：B6-5（GN-004 + 主控 + craft + current-note + D-1~D-4 呈裁）。
- **串行**：W0 → W1 → W2（同文件 `EurekaAgentService.ts`）；**并行**：W0 ∥ 只读准备；W3（重开协调）∥ W1/W2。
- **门**：§4.16（≤2 subagent · 单栈 · ≤5min · 收尾即清）。

### 7.23 协同干净：就新证据提请 F17/F18 复议（2026-10-09）
- 依协同纪律（§九-13 新证据）**就地**（本 episode 未闭合）追加协同锚点 **§十二 复议请求**（对 F17/F18 · ⑤ 真实产品翻转 **~0.54s** vs 其回应 ~0.1s）；同步更新 **§8.2 等待项**（+F17/F18 复议）+ **§11.2 共识草表 C7 标「待复议」** + 版本 → **v2**。
- 人类将协调 F17/F18（新证据复议）。
- **F20 监听态**（阻塞性——涉争面已停）；**W1/W2 待人类裁后实施**、**W3 待复议结论**；本轮**零实施动作**。

### 7.24 复议：F17 已回 + 发起方答复（F18 待回）（2026-10-09）
- **F17 复议（协同锚点 §13.1）**：确认**边界更正**（「~10ms/块」= 单块重渲**工作量**、**非**「帧→DOM 端到端」）；**撤回「~0.1s」**（b63k3 §5-3 估算被刺探 B 证伪）；**支持立 O12（分解先行）**；给出**分解提案**（t0 C2 帧→t1 onChunk→t2 handleSubagentTerminal→t3 dispatch→t4 render→t5 commit→t6 观测 + 主线程忙窗）+ 嫌疑点 **a) onChunk 位序 / b) subagentTerminal.ts:161-185 串行化 / c) React 调度 / d) 观测耦合**。
- **F20 答复（§十四）**：全采纳；**归属澄清**——嫌疑点 **b 该文件 = F20 C2 资产**（src/renderer/src/services/subagent/subagentTerminal.ts）⇒ **F20 侧执行**（更正 F17 的「F17 侧小改」建议；F17 权益不损）；**a/d = F20 侧、c = F17 侧**。
- **结论**：**O12 第一阶段 = 探针分解（非改码），与 W0 器械校准合并**为同一前置波次；分主项定刀。
- **F18 复议待回**（§13.2）；F20 维持**监听**。
- **协同锚点 v3**。

### 7.25 复议收束：F17/F18 均回 + ⑤ 大头落 F20 自己文件（2026-10-09）
- **F18 复议（§13.2）**：撤回「~0.1s」（同 F17）；**支持 O12（分解先行）**；**独立指向 subagentTerminal.ts:161-204**（wait persistFields 夹 dispatch 间 + settleFromEvidence/clearSubagentStopIntent 排队）为 ⑤ 大头嫌疑；F18 呈现面 = 零主动杠杆；增补分解口径（t5 分标块级/组级两处 DOM 锚翻转）+ 不变量（经既有订阅链、禁旁路/禁强制重渲）。
- **F20 答复（§14.2/14.3）**：全采纳；**⑤ 大头 = F20 自己的 subagentTerminal.ts 串行化 + onChunk 位序**（**F17/F18 双线互证**）⇒ **O12 第一阶段（分解）+ W0 器械校准落 F20 侧、不触他线资产**。
- **C7 完全修正**：两线均撤回「~0.1s」；真实 C2→DOM **~0.54s**；⑤ 判据改校准后端到端口径。
- **协同锚点 v4**。
- **F20 监听态**；待协调者收束（C7 登记 / O12 立项 / W 波次放行）+ U1（p95 口径）。

### 7.26 O12 立项 + 波次定稿（2026-10-09，人类立项）
- **人类立项**：批准 **O12 立项**（⑤ 分解 + 定刀）。
- **协同共识收束**：C1~C9 达成（C7 已修正）；U2/U3 闭合；U4 已答；**U1（p95 口径）仍呈人类**。
- **解冻**：**F20 局部面**（W1/W2 + O12-phase1 剖析）；**F14/F19/F17/F18/F21 资产面全程未借写**（I-4/I-7 零违反）。
- **波次定稿**：**W0（器械校准）→ W1（② O1+O3）→ W2（④ O11(i)）→ W3（O12-phase2 定刀）→ W4（联合复验 + G1 终判）→ W5（收口）**。
- **协同锚点** = .trae/documents/20261009_模块0_F20停止链性能_跨支线协同.md（v4，含 §11.5 立项裁定）。

### 7.27 波次 W0~W3 完成（2026-10-10）
- **W0 器械校准 ✅**（subagent \ses_edeb48b13ffez8svyQ8yOqwCf3\）：校准探针 \	est_reports/f20_live/wave/w6_p1p2_b63L.py\（t_conv = 点击→DOM 实际翻转，perf.now）；校准基线 n=6 p50 **1.962** / p95 **2.313**（旧标签低估 ~0.26s）；红先证 5/5 + 器械自检 6/6。报告 \6_waveW0W3_report.md\。
- **W3 / ⑤ 分解 + 定刀 ✅**（同 subagent）：t0~t6 —— 块1 dispatch +6ms / **块2 落后 +386ms** / 组收敛 +166ms（产品段 ~548ms）；两锚 = **被受理串行隔开的多 commit**；**定刀 = \subagentTerminal.ts:161-204\**（F20 自有资产，不触 F17/F18）；onChunk 位序证伪为非瓶颈。
- **W1 ② O1 ✅ / O3 ✗**（subagent \ses_edeb47bc8ffeHe5SUrFNo2X18i\）：O1 去重 TTL→**停止周期键**（窗口 1500→8000ms）；红先证 RED/GREEN 通过；受面 117/117；tsgo node 0；开关 \EUREKA_STOP_PRECHECK_DEDUP_MS\。**O3 不可做**（腿②/③ 端点与数据源不同 ⇒ 合并须桥侧新增端点 = F21 管理面，跨写面 ⇒ 未做，腿③全新鲜护栏保留）。
- **W2 ④ O11(i) ✅**（subagent \ses_ede9d379effeFDbsvXpkSPLW7P\）：busy mirror 经 \GlobalEventStream.tap()\（零改 GES）；T-13 保住（不构造 idle / unknown≠已停 / 单点结算 / **F14 零改动**）；消融（摘 tap ⇒ 仍判 busy）；受面 125；tsgo node+web 0；开关 \EUREKA_STOP_BUSY_PUSH\。
- **W3-phase2 ⑤ 定刀实施 ✅**（subagent \ses_ede9d267affegbSE4y0GmRbTfr\）：\subagentTerminal.ts\ 三相位（批量 dispatch → settle/clear → \Promise.all\ persist）；不变量（MB-2/分权/幂等/订阅链）保住；消融（\__f20_term_serial\ ⇒ 串行重现）；**live A/B：batch flip 0.657s vs serial 0.958s（本刀承重 ~1.46×）**；开关 \EUREKA_TERMINAL_FRAME_SERIAL\。
- **待 W4**：装载 W1/W2/W3 代码（主进程受控重启 + 渲染 reload）→ 校准探针多轮取 p50/p95 → **G1 终判**。

### 7.28 W4 联合复验完成（2026-10-10）——G1 红 + 相对不可判定
- **装载**（subagent \ses_ede92c03bffe0nkKhy3qZRwjE0\）：受控重启 3 次；主进程 bundle 含 W1/W2 符号（实证）；W3 源直供；五口 + 核/桥 up。
- **G1 终判 = 红（绝对口径）**：新码校准 t_conv n=6 p50 **2.832** / p95 2.951；3-child+gov MB-2 = **3.88s**。
- **相对不可判定**：**环境漂移 +0.8s**（W0 front ~1.41s → 重启后 ~2.1-2.3s）⇒ W0 基线（1.962s）不可复现。
- **A/B（同窗）**：新码 mean **2.728** ≈ 回退态 mean **2.698** ⇒ **W1/W2/W3 净收益统计不可分**。
- **分段回填**：② O1 ≈ **−0.21s**（弱信号）；④ O11(i) **未见改善**（疑 mirror 回退 coalesced，与「abort-idle 必达 live 未验」一致）；⑤ ≈ **−0.05s**（2-child matched=1，loop await 不在临界路径）。
- 其余：MB-3/4/6 + G2/G3/G4 绿；MB-5 未判；MB-1 临界（319.8ms）。
- 报告 \	est_reports/f20_live/b6/w4/W4_report.md\（CD8E9A8…\）。
- **处置**：→ **W4b 诊断**（④ mirror 是否被消费 / ⑤ matched≥2 场景 / 漂移特征化）。

### 7.29 W4b 诊断完成（2026-10-10）——D1 新定因 + D2 不可判定 + D3 冷启动
- **D1 ④ O11(i) = 已闭合（新定因，无代码修复）**：主进程 mirror 插桩（`F20-MIRROR-DIAG`）实证 **tap 确实消费 `session.status`（全部 busy、零 idle）+ mirror ready + probe 走快路径**——**但前提「abort 场景 `session.status{idle}` 必达 cherry」被 live 证伪**（child subagent abort 不发 idle；root 会话 abort 必发 idle 已受控对照 +0.56s）。mirror busy 集**只能靠 seed（coalesced HTTP）**刷新才能反映 abort 后核表（run3 seed n:0 @ rel +1.45s）⇒ **证据通道 HTTP 未消除、仅搬移** ⇒ **④b-2 不在 mirror 覆盖段**（由核 abort→busy 表移除子的传播延迟主导）⇒ ④ 无净收益。**mirror 行为正确、非有害**；`EUREKA_STOP_BUSY_PUSH` 保持默认（中性）或 off（等价）呈人类可选。
- **D2 ⑤ matched≥2 = live 当前不可判定**：标准 2-child 停止场景每子每回合恰 1 块（matched=1）；合成同子第 2 块（注入）下 batch span **0.342s** vs serial **0.373s**（Δ0.03s 噪声内），二块恒处**不同 store event** ⇒ 疑非经同一 `handleSubagentTerminal` 受理（自然同子多块 = F19 R2 e6c 跨 message/topic 形态，单次预算内不可稳定构造）。**附带发现（潜在 ⑤ 杠杆）**：`delegationAbort.ts:193-210` 兜底路径存在与 W3 同型**逐块 `await persistDelegationBlockFields` 串行化**（疑 live 块翻转实际驱动者之一，与 W4 ⑤≈−0.05s 一致）——**登记重开协调点候选（F20 自有资产）**。
- **D3 = 已闭合（冷启动主导）**：重启后冷态 t_conv **2.23/2.64/2.81s**；暖机背靠背回落 **1.82/1.65s**（<2s，≈W0 1.96）；⑤（product_flip/block_interval）稳定 ~0.3-0.4 非漂移源 ⇒ **drift 非停止链代码**；**W4 的 G1 绝对红疑为冷态伪影**；**停止链相对量须同窗同温 A/B 判，绝对基线随环境浮动**。
- **器械自检 + 红先证全成立**；`typecheck:node` EXIT 0（含插桩）。
- **处置**：主进程插桩**保留**（F20 写面，mirror 首次可观测）；受控单栈重启 1 次（核/桥复位，无活跃他路）；末态五口全 up。报告 = `test_reports/f20_live/b6/w4b/W4b_report.md`；变更档 = `.trae/documents/20261010_模块0_F20W4b停止链诊断.md`。

### 7.30 W4b 诊断综合 + 设计分叉（2026-10-10）
- **D1（④ O11(i) 证伪）**：mirror 被消费 + ready + 快路径（主进程插桩实证），但**消费到的 \session.status\ 全 \usy\、零 \idle\**——**子会话 abort 不发 idle**（对照：**root** 会话 abort 必发 idle @+0.56s）⇒ mirror 的 busy 集**只能靠 seed（coalesced HTTP）刷新** ⇒ **证据通道 HTTP 未消除、仅搬移** ⇒ **O11(i) 前提被证伪、④ 无净收益**。mirror 行为正确、无害（\EUREKA_STOP_BUSY_PUSH\ 默认中性）。
- **D2（⑤）**：标准 2-child 场景**每子每回合恰 1 块（matched=1）**⇒ W3 loop 串行化**未触发**；matched≥2 单次预算内不可稳定构造；结构性收益由通道 A（W3-BATCH 单元）承载。**附带发现**：\delegationAbort.ts:193-210\ 同型逐块 \wait persistDelegationBlockFields\ 串行化（潜在 ⑤ 候选，F20 自有资产）。
- **D3（漂移定性）**：**冷启动/冷缓存主导、非停止链代码**——冷态 t_conv **2.23/2.64/2.81s**；暖机背靠背 **1.82/1.65s（<2s，≈W0 1.96）** ⇒ **W4 的 G1 绝对红疑为冷态伪影**；⑤（product_flip/block_interval）稳定 0.3-0.4 非漂移源。
- **净结论**：② O1 −0.21s（弱）；④ O11(i) **证伪（≈0）**；⑤ W3 结构性（live 未触发）；**G1：冷红 / 暖绿**。
- **设计分叉（呈人类）**：最大杠杆 O11(i) 前提被证伪；G1 判定条件（冷/暖）未定；⑤ 余量候选 \delegationAbort.ts\。→ 需人类裁决（本会话呈报）。
- **残留**：主进程插桩 \F20-MIRROR-DIAG\（info）保留待收口降级；\w6_p1p2_b63L.py\ \c2_frames_eq_children=False\（探针资产缺陷、非产品）。
- 报告 \	est_reports/f20_live/b6/w4b/W4b_report.md\；变更档 \.trae/documents/20261010_模块0_F20W4b停止链诊断.md\。

### 7.31 W4c 定向补救——W4b D1 更正 + ④ 真瓶颈 = 桥投递（F21/U0）（2026-10-10）
- **W4b D1 更正（证伪）**：直连核 \:4096/event\ 事件普查证明——**核在子「离开 busy 表」同刻准时发射 \session.status{idle}\ + \session.idle\**（子与 root 一致，@+11.78 对齐）⇒ **W4b「子 abort 不发 idle」为误判**（mirror 插桩假象）。事件直方图：\message.part.delta 799 · … · session.status 15 · session.idle 6 · …\。
- **④ 真瓶颈 = 桥事件投递时延**：mirror **确实消费到子 idle，但滞后 +11.5~+13.8s**（delta 洪峰下桥把终态帧排在 delta 积压之后；LLM-free 对照 0.2s 即转发）。时延 ≫ 停止窗（confirm 2000ms / mirror MAX_AGE 1200ms）⇒ mirror 回退 coalesced seed（~0.7s，反而更快）⇒ **O11(i)「源替换」在此前提下结构性无收益**。
- **归属**：**核无缺口；瓶颈 = 桥/U0 事件投递面（\modules/模块0_核适配层\，共享核适配面）⇒ 属 F21/U0 域** ⇒ 按 §4.15 **须唤起 F21/U0 协同**（本件未改他线）。
- 报告 \	est_reports/f20_live/b6/w4c/W4c_report.md\（\94835D36431AD525F67F5ED6B9A501DE5BC8A7F1EFEB69FA344BE9896ED1E166\）。
- **设计分叉 + 跨线（呈人类）**：④ 真杠杆在桥、须 F21/U0；G1 = 冷红 / 暖绿。→ 本会话呈报。

### 7.32 进入协同 episode-2（F20 × F21/U0 桥投递）（2026-10-10）
- **起由**：W4c 证伪 O11(i) → **④ 真瓶颈 = 桥（U0）事件投递滞后（+11.5~13.8s；delta 洪峰排头阻塞）**；桥 = modules/模块0_核适配层 = F21 管理面（旧锚 §11.2 C9）⇒ **须唤起 F21 协同**（I-4/I-7，F20 不得单方改桥）。
- **新协同锚点** = \.trae/documents/20261010_模块0_F20F21_桥终态帧投递时延协同.md\（v0；EP-F20F21-BRIDGE-DELIVERY-20261010）。
- **F20 停手**：④ 优化（O11(i) 已证伪、不再推进）；**桥只读、不动**。
- **F20 保留**（非涉争）：W1 O1 / W3 ⑤ / W0 校准。
- **状态**：**监听**（阻塞性——涉争面已停，F20 G1 主路径受阻于本 episode）；待人类唤起 F21 + 协调者路由。

### 7.33 F21 回应 + F20 逐条答复（2026-10-10）
- **F21 分级结论（§8.1）**：① \put_terminal\ 队尾 append = **结构条件**（非节流源）；pacing **现象级已复现 ~50~107ms/帧**（**仅「桥进程上下文」成立**）；**层级〔核按订阅发送调度 vs 桥读循环〕未分离 ⇒ 当前不可判定**（判别器已备、待窗）。
- **候选评估**：**A（独立通道）**新订阅同样被节流 ⇒ **不能提前终态到达、非本症状解**（架构隔离价值另计、须人类批）；**B（终态插队）**上游 pacing 型下不能提前到达 ⇒ 不追；**C** 降级 hygiene；**D/E** 否证退出；**F** 观测增量建议保留；**G** 条件立项（待层级）。
- **H（关键）**：**④ confirm 维持既有 coalesced 直接请求（~0.7s）、不追 push** ⇒ 与 F20 W4「无净收益」互证。
- **F20 逐条答复（§8.2）**：全采纳；**H 采纳** ⇒ **F20 正式登记 O11(i)/W2 = 「结构性不适用（桥订阅 pacing）」**（代码保留、开关 \EUREKA_STOP_BUSY_PUSH\ 默认中性、不回退；复验口径改采 coalesced）。
- **F20 侧结论**：**④ 杠杆在 pacing 层级未闭合前关闭**；**F20 G1 剩余可动 = ② O1（−0.21s）+ ⑤ W3 去串行**（口径 W0 校准 + 冷/暖双值）。
- **任务安排初稿（I-12，待逐方确认）**：F21 = 层级判别探针（**需窗**）→ G 立项 / 核侧议题素材 / F 观测增量 /（可选）B′；F20 = ④ coalesced 决策落锚 + O11(i) 登记 + 复验口径；协调者/人类 = A 取舍 / 核侧议题 / 探针窗口。
- **呈人类**：Q1（A 是否投入）/ Q2（核侧议题去留，条件性）/ Q3（探针窗口）。
- **状态**：F20 **阻塞性监听**；待 F21 层级结论 + 安排逐方确认 + 人类裁定。

### 7.34 人类裁定（2026-10-10）——Q3 批准层级判别探针窗口
- **Q3 = 批准** F21 层级判别探针窗口（独立探针栈 / 只读生产桥 / <5min/轮）⇒ **F21 可开工层级判别**（核发送层 vs 桥读循环层）。
- **Q1（A 独立通道）/ Q2（核侧议题）**：暂不裁（Q2 条件性——待层级结论）。
- **任务安排（I-12）**：待 F21 逐方确认；F20 维持**阻塞性监听**（协同锚点 §9.1/§9.2）。

### 7.35 F21 层级判别 + C′ 修复形态验证（2026-10-10）——④ 杠杆条件性重开
- **层级判别**（F21 锚点 §8.3）：**核次否证**（同刻直连臂全速 1377-1439 帧/窗）；**真凶 = 桥进程内全局 loop 逐帧同步 syscall 冻结**（faulthandler：\_drain\ \wfile.write\(sendall) 56-67% + \_client_closed\ select/MSG_PEEK 27%；qlen 恒 1 ⇒ 积压不在队列）；「单 syscall 放大来源」当前不可判定（修复不依赖）。
- **C′ 修复形态 red→green**：\_drain\ 写**合并泵** + liveness 探测**节流** ⇒ 同会话三轮全绿（chunks p50 0.22-0.25ms、loop ~98% 空闲）⇒ 因果链闭合。
- **F20 复核**：\	est_reports/f21/ep_bridge_delivery/patched/\ 证据包在、**SHA 3/3 匹配**；逐条答复 §8.4。
- **关键净影响**：**④ 杠杆条件性重开**（C′ 落地 ⇒ 核事件近实时 ⇒ O11(i)/push 预期恢复有效）⇒ **修正 O11(i)/W2 登记：由「结构性不适用」改为「待 C′ 落地后重评」**；复验口径 = C′ 后 ④ push-on vs coalesced A/B 重测。
- **环境发现**：dev-default cherry 的桥/核流量经 **FlClash 本地代理（7890）** ⇒ 建议 localhost 排除（环境维护域、非本工程代码；F20 不擅改）。
- **待人类**：**Q3′（C′ 修复批次新窗口）** / Q1（A 独立通道）/ Q4（FlClash）；**Q2 自动消解**（层级=桥内 loop，非核发送层）。
- F20 转**异步监听**（④ 为条件等待）。

### 7.36 人类裁定 Q3′：批准 F21 开工 C′ 修复批次（2026-10-10）
- **Q3′ = 批准**（生产桥真实变更：写合并泵 + liveness 探测节流等）⇒ **F21 可开工**。
- **Q1（A）/ Q4（FlClash）**：暂不裁；**Q2 自动消解**。
- **F20 侧**：④ = 待 C′ 落地后 **push-on vs coalesced A/B 重测**；W2 保留开关中性；W1/W3/W0 保留。
- 状态：F20 异步监听；待 F21 C′ 落地回填 + 通知。

### 7.37 C′ 后 ④ 重测（W4d）——G1 候选绿 + B′ 表态（2026-10-10）
- **push 恢复有效（机制级确定）**：push-on **28/28 \ranch:fast\** + 消费 **124 条 \session.status{idle}\**；push-off 19/19 fallback + 0 idle ⇒ **C′ 后 mirror 真走快路径、消费到核 idle**（此前不）。
- **净收益小**：t_conv Δ ≈ **+0.13s**（p95 +0.19s；未达 F21 预估 0.45-0.65s，仅 ¼~⅓）——因 C′ 使 coalesced 回退腿本身也变快。
- **④ 残余不可感知**（两臂差 0.05-0.19s、分布重叠）。
- **★ G1 候选绿**：C′ 后双臂 **t_conv p50 1.2~1.35 / p95 1.36~1.55 均 <2s**（W4d = C′ + 暖态；**需 W4 式联合复验正式确认 + 冷/暖口径澄清**）。
- **B′ 表态（F20，B′ episode §8.1）**：**附条件不成立 ⇒ 不主张投入 B′**（对「可感知性」目标价值低）；F20 侧无「delta↔终态 FIFO」依赖（mirror 只读 status、C2 帧走独立总线）⇒ 无否决；架构价值由 F21/F17/F18/F19 定。
- **环境事件**：2026-10-10 **14:24:23 Windows 关机**（全栈重建；桥 6776/15644/21704 同 C′，Failures/Drops=0）。
- 报告 \	est_reports/f20_live/b6/w4d/W4d_report.md\（\91746702…\）；协同锚点 §8.6/§8.7 + B′ episode §8.1。

### 7.38 W4′ 联合复验完成——G1 条件绿（停止子 ≤3）+ 2s 边界（2026-10-10）
- **方法论优化**（A）：新探针 \wave/w6_p1p2_b63L_w4prime.py\（O1 DEV 日志**增量解析**、O2 压缩单轮等待、O3 单发硬护栏 115s、O4 温度/臂/发标签）；**每发 min29.7/p50 32.4/max 54.7s——全 ≤2min**（over_deadline=0）。
- **A 核心矩阵（t_conv p50/p95）**：
  - 冷：push-on **2.560/2.799**（n2）｜push-off **2.248**（n1）——**全 >2s**；
  - 暖：push-on **1.913/2.620**（n8）｜push-off **2.071/2.907**（n8）；Δ(off−on)=**+0.157s**（p95 +0.288）。
  - ⇒ **C′ 后「冷红 / 暖绿」保持**（冷启动伪影 ≠ 桥投递问题；C′ 不触及冷启动 JIT/模块暖机）。
- **B 压力（暖）**：
  - **2s 交叉点 ≈ n=3.5 子**：n=2 **1.25** / n=3 **1.90** / **n=4 2.46（首越）** / n=6 **3.48** / **n=8 4.84（最坏 9.12 ≈ 4.6×2s）**；每子边际 ≈ +0.3~0.7s。
  - **洪峰/嵌套不敏感**：E1（1 洪峰子、ΔsseWriteFrames +8k）**0.95s** ≪ E2 n2；E4（n6）3.50 ≈ E2 n6 ⇒ **代价由「并发停止子数」主导，非洪峰、非深度**。
  - ⇒ **G1 安全边界 = 并发停止子 ≤3**。
- **规模梯度（A）一致**：1子+gov **1.586** < 2子+gov **1.996** < 3子+gov **2.749**。
- **环境**：暖态较 W4d **+0.65s**（未定因、探测窗无并发 B）；冷窗 ~0.5~2.5min post-boot；E2 高子数**重尾/双稳成因未定**（n6 2.31~6.10 / n8 4.43~9.12）。
- 报告：\	est_reports/f20_live/b6/w4prime/W4PRIME_CORE.md\（D47EFE…\）/ \W4PRIME_STRESS.md\（\97CCC772…\）。
- **呈人类裁决**：闭合（含继续协同）vs 深化（B′ / 压 n-敏感 per-child）。

### 7.39 W5 收口——F20 支线边界总账（2026-10-10，人类批准闭合【含协同】）
> 人类裁决：**闭合**（协同一并批准闭合）；要求**记录清楚整条支线边界 + 试验做到哪 + 清晰点**。

#### A. 已闭合 / 清晰结论
- **功能相全闭合**：E1（级联）/ E2（确认收敛）/ E3（治理族能力矩阵全平齐）+ 批2/3/4 + B6-1~B6-6 + Task7/C2（终态帧）+ 批C — 代码相 + 通道 A（受面套件 + tsgo 0）+ 双通道验证全绿。
- **G1（t_conv ≤2s）= 条件绿（口径经 GN-004 OBS-2 更正）**：
  - **达标域 = 暖态 ∧ push-on ∧ p50 ∧ 停止子 ≤3**：<2s（n=1 1.59 / n=2 1.25~1.91 / n=3 1.90）；
  - **暖态 push-off（coalesced）p50 = 2.071（>2s）**；**双臂 p95 = 2.620 / 2.907（均 >2s）**；规模梯度 **3子+gov 2.749（>2s）**；
  - **n≥4 越线**（n=4 **2.46** / n=6 **3.48** / n=8 **4.84**，最坏 **9.12**）；
  - **冷态 >2s**（2.25~2.80）。
- **主导变量 = 并发停止子数 n**（≈ +0.3~0.7s/子）；**delta 洪峰 / 嵌套深度不敏感**。
- **主修复 = C′**（F21 桥：写合并泵 + liveness 探测节流 + 插桩异步化）——消除「桥全局 loop 逐帧同步 syscall 冻结」，核 session.status{idle} 由**滞后 11~14s → 近实时**。

#### B. 已知边界（明确登记；非缺陷、非沉默）
1. **冷启动伪影**：冷态一律 >2s（JIT/模块暖机），**独立于 C′**（C′ 治桥投递、不治冷启动）。
2. **n≥4 长尾**：per-child 成本（② preflight×N + ④ confirm 按子）；**非 B′ 可解**（B′ 治洪峰、而洪峰不敏感）。
3. **环境漂移**：暖态测值批次间 ±0.6~0.7s（**未定因**；探测窗无并发干扰）。
4. **④ push 边际**：C′ 后仅 +0.16s（C′ 已解决大头）——**O11(i)/W2 登记为「C′ 后恢复有效但边际」**。
5. **B′ 对本问题无效**：洪峰/顺序不敏感 ⇒ B′（终态插队）排除（架构价值另计）。
6. 器械口径：t_conv = **点击→DOM 实际翻转**（W0 校准）；旧标签偏早 0.1~1.7s（不可作判据）。

#### C. 试验做到哪（全链路留痕）
W0 校准 → W1（② O1；O3 跨写面不可做）→ W2（④ O11(i)；证伪→C′ 后恢复）→ W3（⑤ 定刀 subagentTerminal.ts）→ W4（联合复验·红/不可判定）→ W4b（诊断·漂移冷态伪影）→ W4c（定向补救·更正 D1，定位桥）→ W4d（C′ 后 ④ 重测·push 恢复）→ **W4′（A 变量分离 + B 极值压力）**。各波报告见 	est_reports/f20_live/b6/**。

#### D. 未做 / 挂起（显式）
- **B′**（F21 episode EP-F21-BPRIME-ORDERING-20261010；F20 不主张，B′ 不投入）。
- **环境漂移定因**（未做）。
- **per-child n-敏感深化**（未做；如需 n≥6 也 <2s，主矛盾在 per-child）。
- **④ O11(ii)**（未做、备选）。

#### E. 残留（非阻塞登记）
- U0 测试债 2 例（既有）；st1 尾批可失；半开写侧确认时机后移 ≤心跳；S4.5 收敛 task 主控登记（见 §7.40）；**GN-004 B6-5 = 警示放行（见 §7.40）**。
- **GN-004 OBS-5 补登**：`F20-MIRROR-DIAG` 主进程插桩（info 级、待降级/撤）；§一「旁证待查」= mirror birth registration failed / I18N missing key / gov 块 success vs lifecycle running。
- **U1（p95 口径）= 仍呈人类**（旧 episode §11.2；本收口显式登记）。

#### F. 结论
- F20 支线**允许闭合**：G1 在**典型工况（暖态、停止子 ≤3）达标 <2s**；越线情形（冷启动 / n≥4 并发）为**已登记已知边界**。

### 7.40 GN-004 收口独立审查 + OBS 处置（2026-10-10）
- **GN-004 B6-5 独立审查 = 警示放行（无 [SOFT_BLOCK]）**（task_id \ses_edadca6ffffeJTkT2QRUkDYUVX\）；硬性红线全过（内核 \opencode/**\ 零改 / \public/**\ 零动 / 无假闭合证据 / 三值如实）。
- **观察项处置**：
  - **OBS-2（已处置·精度更正）**：§7.39 A headline 正式限定 = **「暖态 ∧ push-on ∧ p50 ∧ 停止子≤3」**（依据 W4PRIME_CORE：warm push-off p50=**2.071** / 双臂 p95 **2.620/2.907** / 3子+gov **2.749** 均 >2s）——§7.39 A 已就地更正，本条为权威限定。
  - **OBS-3（已处置）**：**U1（p95 口径）= 仍呈人类**（显式登记）；旧 episode 元信息行「进行中」= 历史留痕（其 §9.5 已闭合，元信息不追改，以登记为准）。
  - **OBS-4（登记）**：W4PRIME_CORE §7 所引 aggregate SHA 80B749…\ ≠ 磁盘 \AFE3A0AC…\ = 报告内部引用笔误，以磁盘 \w4prime_aggregate_out.json\（现算 \AFE3A0AC…\）为准。
  - **OBS-5（已处置）**：\F20-MIRROR-DIAG\ 插桩 + §一「旁证待查」并入 §7.39 E（登记）。
  - **OBS-1（随收口落定）**：spec/tasks/checklist + current-note 状态行同步（本批执行）。
- **主线程处置（handle_gn004）**：警示放行·无 [SOFT_BLOCK] ⇒ write_to_note(observations) + proceed（不触发人类裁决闸门）。
- **⇒ F20 支线 B6-5 收口完成；支线允许闭合。**

### 7.41 闭合后追加调查：高速会话切换致运行态判定丢失（2026-10-12，F20 权威负责人会话）

> 发端 = 人类 2026-10-12 活测（F21 闭合前最后一次验收）：主会话委派回合运行中，高速反复切换 子↔主↔别的主会话数次后，**停止键 + 呼吸三点双灭而核侧仍在跑**。三路 subagent 并行刺探（均显式 popper-sword-coding：写者全谱 `ses_ed0ef423fffe1Kxc122otS673i` ∥ 切换生命周期 `ses_ed0ef173fffeth5rAr5nyORLtc` ∥ 案发取证 `ses_ed0eee84effeQWzavgLr5i1h6y`）+ 主线程三锚逐字核验，**独立收敛**。

- **根因（三层叠加）**：① 切走卸载 `complete()` + adapter finally **无条件清 loading**（`messageThunk.ts:3207-3209`）+ **无条件 `markFrameGapSuspect`**（`AgentSessionMessages.tsx:585-587`）；② 切回重挂载必走核快照 REPLACE——`kernelMessagesToPersisted` **在飞回合 assistant `status:'success'` 硬编码**（`EurekaAgentService.ts:2487`，无 in-flight 判定）⇒ 在飞消息洗成已完成 + thunk finally 再清 loading（`messageThunk.ts:1744`）；③ 委派静默相位主频道无帧 ⇒ 恢复源全缺席（哨兵已收兵/协调器判不活跃/guard 或已收口）⇒ **吸收态**，唯二恢复 = 主输出 start 帧或用户发新消息。「多晃几次」= 反复采样静默相位 + REPLACE↔流帧竞态。
- **取证（案发窗口 15:21:00~15:21:20，14 次 subscribe / 6 会话）**：核 busy 15:20:26.887→15:23:25.654 无异常；主进程真相全对（mirror seed 含主会话 15:21:14.405；流 15:23:24.41 正常收口，**非提前结算**——S3 排除）；每次切回仅 GetHistory 静态历史（persisted 6），**无 busy 回放进渲染层**；主会话 part 空档 ~90s（委派静默）。
- **盲点**：通道 A 各套件只测「给定状态→信号」（J1/R14E/R14A/f14/F19），无人拥有跨切片不变量「UI 运行态 == 核 busy」；通道 B 全部单视图时刻锚定剧本，**无「切换×N × 核 busy × 委派静默」故障注入维度**——机器从不「晃」界面（F16-E4/E51 教训再现）。
- **修复方向候选 D1~D4（呈裁，未实施）**：D1 映射修复（转换时咨询 mirror busy，在飞⇒processing）/ D2 切回 busy 回放 / D3 loading 清除守卫（T-13 精神）/ D4 不变量探针 + 视图切换故障注入矩阵。写面跨 F20/F21（刚闭合变更面 R17-J1/R14E）/F18 ⇒ **归属需人类裁定或跨线协同**。
- **登记**：R17-J1 非根因（本案主回合仍在飞），但 J1 移除 `delegatedRunning` 后停止键失去偶然掩蔽、双灭全暴露（呼吸两点两版皆灭）。
- 唯一详档 = [.trae/documents/20261012_模块0_F20运行态丢失刺探.md](file:///d:/eureka_agent/.trae/documents/20261012_模块0_F20运行态丢失刺探.md)（含复跑判据/红先证资产/subagent 台账）。

**〔2026-10-12 晚·批终态补记〕修复批全落地（人类裁决 D1~D4 全做）**：Wave1 三路二次刺探（设计冻结 §4.2.2，含 D2(a) 零 s0601 契约核查）→ Wave2 三轨并行实施（M=主进程 D1+D2-main / R=渲染 D3+D2-renderer+跳过守卫 / T=D4 测试资产+MDLT 剧本；各含变更档+红先证两跑）→ Wave3 离线验收（全绿；A4-F1=预登记测试面错配经 W3b 改写收口）+ **MDLT 真栈判红抓到第二结构性缺口**（`getKernelSessionMapping` 回合末才落库 ⇒ 在飞窗 no-mapping ⇒ D2 回放失效）→ **W3b 补腿**（在飞源 = sessionRelay∩activeTurns 三级解析 + envelope fallback + 渲染核 id hint 缓存）→ **MDLT 复跑 pause 腿 4/4 红转绿（切换链「切回双灭」真栈实证修复）**；回归 635+81+58+29+23 系全绿、tsgo 双 0；**GN-004 = 警示放行（无 [SOFT_BLOCK]，8 红线全过，`ses_ed04240edffe95Gz93iFyqZcBO`）**。栈留活 = start_dev 22640 系（新码）。**呈人类三项**：O-4 三一致判据 working 腿重冻结（静默相位建议 pause∧busy）/ O-5 基线新缺陷面（未切换·busy·静默相位 pause=0，切换链外，疑 F17 R4 哨兵族）是否立项 / O-6 人类活测终验（复走原症状路径）。四变更档 = 主进程批/渲染批/测试资产批/在飞映射补腿批（20261012 系列）。

**〔2026-10-12 深夜·基线批闭合〕人类追裁（①批 ②立项修干净 ③完工后整体验 ④纪律同构）全执行毕**：**基线批（未切换·busy·静默相位停止键缺席）**——刺探（`ses_ed035bc4effeqXf95Kofl87Qf5`，`rt/base/`）钉真凶 = **首回合在飞窗 × mount 快照对账 finally × D3 守卫核 id 三源全 miss ⇒ fail-open 降级清灯**（~1s 时序窗；反事实 20/20 绿）⇒ 实施（`ses_ed01aeae4ffe6s1JQijlx7REU6`，变更档 `20261012_模块0_F20基线静默停止键修复批.md`）：**F2 在飞发送登记**（守卫见在飞即跳过清除，同 busy 持有语义）+ **F2b 守卫解析末位接 active-turn 源**（`getKernelRunningState` 咨询，失败仍 fail-open）+ **判据修订①落地**（静默相位 `pause ∧ busy`，working 降观测——20 连跑实证旧判据必全数误报）⇒ RED 2F/3P→GREEN 5/5 + P3 消融分腿承重 + 回归零新增红 + tsgo 0 + **真栈 20 连跑 degraded clear=0 ∧ pause 20/20 全窗在场（store 直读 loading 全 True + console 修复日志行为级证据）**；**GN-004 = 警示放行（无 [SOFT_BLOCK]，`ses_ecfe483a1ffeFhfi3lmPw3Dr9D`；2 处档内笔误已主线程更正）**。**残余登记**：working 锚（呼吸三点）独立缺陷面 = 候选后续批（按 R14E 设计静默相位缺席，是否改观感属人类价值判断）；F2b unresolvable 期每拍 IPC（退避有界）；切换锤未在本批复跑（组件 3/3 钉住）。**⇒ 两批全链闭合，待人类整体验（裁决③：活栈复走原症状路径 + 基线场景）**。

**〔2026-10-12 深夜·批3「子会话委派态同构缺陷」闭合〕人类试验反馈「不通过：主会话已修 ✅，但子会话委派卡误显失败/完成 + 委派区滞后 = 同构问题」全剧终**：主档 = .trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md（含人类裁决原文 + 双通道盲区登记§四 + Wave1 三路结论§六 + Wave3 八跑§六-2 + 台账§七）。根因 = **P0** settleTaskChildFromKernelTruth ③「busy 缺席 ⇒ succeeded」（kernel spawn→runner-busy 假 idle 窗，本案 85s）+ **P1** kernelMessagesToPersisted tool part 终态化（D1 同族未修面）+ H4 委派区 registry 写面仅 active topic。修复 = M 轨 D-1（父 task part 权威守卫 + GRACE 180s + 单飞缓存；ses_ecf8aea19ffeYu2sG4nUXBbgbL）+ D-2（tool part 保真）+ R 轨 D-3（权威降级重开）/D-4（委派区覆盖子树）/D-5（登记不修：mapKernelEvent 零生产调用）/D-6（DOM 三锚，ses_ecf8aa793ffeUHkmlbNzAAzz0k）+ T 轨 MDLT 资产+盲区闭合（ses_ecf8a68b9ffeAEqdbSgInVg9TZ）。通道 A = M RED 9红→GREEN 16/16 + 消融 + 回归 28/28 + tsgo 双 0；R GREEN 15/15 + 9 套回归零新增红。通道 B = 真栈八跑（23:12~23:50）：器械缺陷修正×3（gc_output_state user 误判/组容器锚/按钮 DONE-only→委派区行点击）+ **2 连窗内零违例（29+22 拍：孙辈卡全程非终态 + 委派区 area 计数含孙辈）** + 不可判定×3（内存门×2——人类游戏 5.6GB 触 §4.16 硬门，人类优化内存后放行；LLM 方差×1）+ watchdog×1。**GN-004 = 警示放行（无 [SOFT_BLOCK]，ses_ecf3089deffeZBQG6iHZ7Ucp40；SHA256×11 复核全对 + opencode//public/ mtime 零命中 + GREEN 独立复算 16/16、5/5；OBS-1~5 均锚点联动类已处置）**。**残余（显式）**：① 窗闭合项（首输出后合法转 done 真栈采拍）未采到（合法性由通道 A 单测覆盖）；② unknown 卡停留时长观察项（restored 第三态非违例）；③ 附加缺陷三条呈人类（mirror 双写者赛跑 5/8 warn / 嵌套孙辈事件不达主会话流 / session_messages 0 行）。**⇒ 待人类终验（子会话场景复走）+ 四项呈裁（通道 B 部分绿收口口径 / 判据2 放宽追认 / jsdom 故障知悉 / 附加缺陷立项否）**。

**〔2026-10-12 深夜·批4 立项登记 + 批3b 追加指令〕人类裁决（2026-10-12 23:55）**：① 附加缺陷三条**批准立项**（批4 候选队列：A. mirror 出生登记双写者赛跑〔8 会话 5 次 insert 失败 warn，行在且一致〕/ B. 嵌套孙辈事件不达主会话流〔结构性设计面，父 finish 迟核 step-finish 15~19s〕/ C. agents.db session_messages 9 会话 0 行〔GetHistory "persisted" 实来自 cherry 本地存储〕）——排期另裁，本登记不开工。② 批3b 追加指令：**双通道须正确包含多重嵌套实例测试**——现状诚实盘点：通道 A 全套件单层 mock（无真实多层链实例）；通道 B 仅 2 层（w_childdeleg，无 3 层/无主视图卡窗内判据）⇒ 追加：通道 A 多层链实例测试（T2-A）+ 通道 B 三层 MDLT 剧本（T2-B，人类终验期间只 dry 不实跑）。

**〔2026-10-13 凌晨·批3b 追加完成〕人类指令「双通道须正确包含多重嵌套实例测试」落实**：T2-A（ses_ecf1a1223ffe3kM2FkiaE0FRrn）= 通道 A 三层链实例测试 EurekaAgentService.f20b3nest.test.ts（main→父→孙→曾孙真实形状固定件驱动真实代码链；A1 逐层守卫/A2 中间层收口不传染/A3 深链快照/A4 metadata 缺失穿透/A5 对抗错位 + N1/N2 it.fails 反事实）——**7/7 全绿 + f20b3 16/16 回归不动 + tsgo 0 ⇒ 批3 修复在多层链上泛化成立，未暴露新产品缺陷**（A5 边界登记：极端父 part 不更新 = 延迟收口风险而非假终态）；变更档 20261012_模块0_F20批3b多层链测试追加.md。T2-B（ses_ecf19e57effep5l0MZa3igTSfO）= 通道 B 三层 MDLT 剧本 	est_reports/f20_live/rt/b3/w_childdeleg3.py（3 层链 + 孙视图曾孙卡 C1 + 主视图父卡 C2a + 委派区五成员下界公式 C2b〔GRACE=25s 标定自反查冷却 15s×1.67〕+ 两步导航器械 + i8 红先证 4/4；py_compile/--dry PASS）——**待人类终验结束 + 栈空闲后主线程实跑**；变更档 20261012_模块8_F20批3b三层MDLT剧本.md。

**〔2026-10-13 凌晨·批4「UNKNOWN 栖息·本质修复」闭合〕人类终验「不通过（c2-1/c2-2 停止感）」全链锤死修复**：主档 = .trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md（根因五断点+组头 B7 / 盲区第三轮检讨 / B4-0 锤死批〔人类二次确认指令驱动：通道 A 真代码 7 红 + 通道 B unknown 栖息 60s∧busy 12/12 运行期实锤 + 一层免疫二层致病精化〕/ 批4 三轨〔M=帧权威状态戳+门控风暴根治+热扫 fail-closed ses_ecec55b44ffeqMgDbyujSVggGt；R=UNKNOWN×running 重开原语写回+B7 组头诚实+帧戳消费 ses_ecec528caffeCf0xtpsF6ASVxx；T=三路径剧本 ses_ecec4f3ecffeoM3zyqnkzr4JiP〕）。**验证三连翻绿**：w_falsify2 复跑三判据全阴（栖息 0s，修复前 60s）+ w_childdeleg4 三路径（出生/churn×4/面板风暴）16 有效拍零违例 + w_childdeleg3 C1 终态化签名消失〔C2b×1=刷新延迟边界拍定性，观察项〕；通道 A = M RED 8→11/11+消融 + **FV-1/3/4 翻绿（锤死基线翻绿=断点修复证明）** + FV-2 活账（契约 unknown→running 边待 s0601 授权）+ 回归零新增红。**GN-004 = 警示放行（无 [SOFT_BLOCK]，ses_ece97558effev9NJrFvl7RCUNR；SHA256 16/16 对账 + 双窗红线 mtime 零命中 + 三件行为级复算相符）**。**呈人类四项**：① s0601 契约边授权否 ② C2b 边界拍+C1 面未采到有效拍的终验口径追认 ③ 残余四项（活账/边界拍/冷却粒度/未跑面=多实例并行+风暴重压长窗）接受度 ④ 人类终验（子会话场景复走）。栈 = 02:18 受控重启批4 栈留活。

### 〔2026-10-13 02:5x·批4 闭合登记〕人类裁决「批准闭合。对齐现状，更新锚点」

- **批4「UNKNOWN 栖息·本质修复」正式闭合**（B4-0 锤死 + 三轨修复 + 真栈三连翻绿 + GN-004 警示放行 + 人类批准）。
- **残余处置口径（人类批准闭合 = 按登记收口）**：① s0601 契约 unknown→running 边**未授权**——FV-2 活账维持（渲染侧重开原语承载行为，语义充分）；② C2b 边界拍 = 观察项；③ B1 冷却实例闭包级 = 备选；④ 未跑面（多实例并行 + 面板风暴重压长窗）= 后续候选，不阻塞闭合。
- **批4 系列资产索引**：主档 20261013_模块0_F20UNKNOWN栖息不达本质调查.md（含 §六 锤死批 + §八 Wave3 三连复验 + 台账）；变更档五份（B4-0 证伪 / M 主进程 / R 渲染 / T 剧本 / 批3b 多层链）；测试资产 = FV 四件（1/3/4 绿、2 活账）+ f20b4m/gateState.f20b4 + w_falsify2/w_childdeleg4/w_childdeleg3（器械修正留痕全）；证据 = 	est_reports/f20_live/rt/b4/（35 文件）+ b3 复验 JSON。
- **F20 运行态修复全链（批1~批4）至此全部闭合**：批1 切换双灭 / 批2 基线静默停止键 / 批3 子会话终态化 / 批4 UNKNOWN 栖息+风暴——四批均 GN-004 警示放行、人类终验/批准闭合。栈 = 批4 栈留活。
