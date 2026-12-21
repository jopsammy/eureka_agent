# H1/H2 人类裁决决策卷宗（S-E2 静态汇编叶）

> **性质**：**静态汇编 / 决策材料**。本卷宗**只汇总待裁项、选项与推荐**，**不替人类裁决、不宣称任何裁决已发生**。所有「推荐」均为**建议**，不是裁定；所有三值/六值均为**引用**各支线包与证据，未重新判定。
> **目标**：把 H1/H2 的全部待裁项合并成一份主线程可直接 `question` 的决策卷宗；H3（V6 / T3 / CP6）只列入口与前置。
> **写面（已守）**：`.trae/specs/s5-finalization/ledger/h1_h2_decision_dossier.md` + `note.md`（append）。**未写** `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md` / `.eureka` 实体。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`.trae/specs/s5-finalization/`，2026-11-07 逐份原文）+ 同族 `note.md`。
> **同读依据**：`topology_opt_proposal.md §16`（落地在 `topology.md §十六`）；`branch_gap_audit.md §四–§六`；各支线包（见 §七）；`current-note.md` 首屏（只读）。
> **A 类不回塞**：本卷宗只做人类裁决材料，不把 H1/H2 重新塞回执行队列。
> **wall**：本叶为静态读取 + 汇编，**未启动测试 / dev / 注入 / 共享面动作**。实际会话 wall **未仪器化**（读取包体量较大，估计超过「静态 ≤5min」目标）；按 §4.13 v46 如实登记为**流程偏差**，不据此判产品红/绿。
> **不宣称**：S5 闭合、任何支线/基线闭合、任何裁决已发生、任何产品 PASS。

---

## 〇、首屏（主线程先看这里）

| 项 | 值 |
|---|---|
| H1 宏观条目 | **9**（V3 / V4 / f26-Q 包 / f28-Q 包 / V-URSL-1 / f38 V1.1 / f39-V1-V2 / f35 D1–D5 / 2G） |
| H2 宏观条目 | **11**（V-GB-2 主卷 / V-GB-1 / V-GB-3 / f37 签收 / f40 签收 / f34 N6·N7·N13·T3-5 / f27 CP-V+B7 / f29 CP4 B-2 / f36 C-f36-1 / D9·D11 / f31 P1 67） |
| 裁决点级（粗计） | **≈120**（V4 12 + f26Q 15 + f28Q 7 + V-URSL 23 + f38 15 + f39 4 + f35 5 + V-GB-2 6 + f37 8 + f40 8 + f34 4 + f29 4 + f36 4 + 其余；权威以各包逐条为准） |
| **真设计分叉（宏观条目级）** | **14**（详见 §一；其余 6 项 = 纯签收/接受/程序门） |
| 打包建议 | **分两次**（§五）：第一批「解锁执行/契约冻结」，第二批「基线收口/签收与重语义冻结」 |
| 最优先 5 项 | **V-GB-2 → V3 → V4 → V-URSL-1 → D9/D11**（§六） |
| 总口径 | **A 类不回塞**；本卷宗不代裁 |

---

## 一、分类口径（真设计分叉 vs 签收/接受）

> 判据：
> - **真设计分叉** = 不同选项会改变产品语义、契约形态、判据文本或不可逆路径，需人类做**取舍**；
> - **验收/签收** = 机器面已就绪，人类只需**确认/接受/关闭**（含条件批准）；
> - **程序/治理门** = 悬空请示关闭、状态归一、授权留痕、范围声明；
> - **资源策略** = 阈值/上限/降级口径的取舍（可影响 CI 与稳定性）。

| 类别 | H1 | H2 | 合计（宏观条目） |
|---|---|---|---:|
| 真设计分叉 | V4、f26-Q（部分）、f28-Q、V-URSL-1、f38 V1.1、f35、2G = **7** | V-GB-2、f37（含 `.anchors` 基线）、f40（O4/O6）、f34、f27 CP-V、f36 C-f36-1、D9/D11 = **7** | **14** |
| 验收/签收 | V3、f39-V1-V2 = **2** | V-GB-1、V-GB-3、f29 CP4 B-2、f31 P1 67 = **4** | **6** |
| 程序/治理门 | （含在上述项内） | （V3 快照、V1/V2 终态等） | — |

> **说明**：f37/f40 同时含「签收」与「策略取舍」，按最重属性归入真设计分叉；f29 CP4 B-2 / f31 P1 67 为纯接受门。

---

## 二、H1 待裁总表（9 项）

| # | 项 | 问题 | 现状（引用） | 选项 | 推荐（非裁决） | 影响 | 不裁后果 | 证据路径 |
|---|---|---|---|---|---|---|---|---|
| **H1-01** | **V3** f26 U7 契约签发终态 | 是否确认 V3「签发终态」并关闭 2 条 `awaiting_human` 快照？ | 实体已落 1.1.0（schema + pyi）+ presets 1.0.0，38 项自校验 PASS；两快照仍 `awaiting_human`；s5 spec 仍记「未签发」 | A 确认签发 + 关闭快照；B 确认签发但保留快照；C 不认，重开显式 `[V] V3` | **A** | W1-MODE 门、f26 live/签收①、f28 顺延解除 | f26 不能判闭合，C5/签收①无法收口 | `f26-mode-switch-system/ledger/s_c2_package.md §二`；`test_reports/f26/wp0_contract/**` |
| **H1-02** | **V4** 产品侧规划体系语义冻结 | 是否按「语义先冻 + 行为后补」两阶段冻结 f25 规划体系（12 语义点）？ | 8 项输入现状可核；C4 未跑、H3 新会话未复证、P2↔C1 同文件 HARD、状态源互打 | A 两阶段（语义先冻）；B 一次性全冻；C 等全部 live 再冻 | **A** | f25 定稿、f29 WP7/WP9、`.eureka` 六目录约定、C4 | f25 C4 无冻结依据；f29 WP7/WP9 不得消费未冻骨架；W2/W3 停滞 | `f25-eureka-planning-system/ledger/s_c1_package.md §三（V4-0..V4-11）` |
| **H1-03** | **f26 Q1–Q15** | 疯狂/指挥档、WP7 范围、C9 行为 live、C7 双通道、品牌归属等 15 项如何裁？ | 机器面多已绿；C3/C9 行为级 live 未闭；WP7 30/43 open；C2 chat provider 401；Q1–Q15 未裁 | A 现在逐条裁（含改判据文本）；B 等 W2-GATE 统一裁 | **A**（C3/WP7/WP9 是 f26 闭合前置） | C5/CP4/坐签①、f26 整支 | f26 无法签收；六组合通道 B 设计无法定稿 | `f26-mode-switch-system/ledger/s_c2_package.md §三` |
| **H1-04** | **f28 Q1–Q7** | C2/C3/C4/C5/C6 范围口径、C7 无基线、C8 typecheck/回退如何收？ | Q1 已按 A 执行；Q2–Q7 部分已执行但**终审未落**；C7 当前不可判定；C8 PROD MDLT BLOCKED(resource) | A 确认既有执行 + 补口径；B 重跑/扩大；C 维持未闭合 | **A（Q1–Q5）+ Q6 二选一 + Q7-A（C7 授权台账 / C8 接受）** | C10/f28 签收、f27 合并坐签 | f28 不可签收；C10 无法收口；8770 部署口径不定 | `f28-capability-fusion/ledger/s_c3_package.md §三（Q1–Q7）` |
| **H1-05** | **V-URSL-1** 撤销语义冻结 + C-01~C-03 状态归一 | V1–V14 / N1–N9 是否确认？三处状态冲突（批准/待裁/已裁）如何归一？ | 实现在盘（P1/P2a/P2b/P2c/P3.2/P4.1 执行态）；note 记「已批准」，四锚/审计记「待呈递」；桥缺 `/undo` `/recovery` | A 先归一状态 + 一次裁决批（V1–V14 确认、N1–N9 选 A/B）；B 分项裁；C 维持不可判定 | **A** | URSL 全部 U2–U12、public 暴露（V-URSL-2）、传输（V-URSL-3） | V-URSL-1 永远 `当前不可判定`；URSL live/P5 无法开工 | `ursl-undo-semantics/ledger/s_d2_package.md §一.2/§四` |
| **H1-06** | **f38 V1.1** | 统一底座/扩展 spec 冻结：D-01～D-15 逐项选 A/B/C？ | V1（2026-11-03）已批准；V1.1 待裁；runner `--list=102（A=77/B=25）`；external 未接线 → 带 external 的 case 一律 UNDECIDABLE；FC27 RTO/SA 未实测 | 逐项 A/B/C（D-01 范围是总门） | **D-01=A（V1 只做抗灾最小安全网）**；其余见 §2.2 | f38 Track A/B、oracle 接线、550k、RTO/SA、V2–V4 | f38 无法实现；S5 相关支线残余长期悬空 | `f38-cui-panguan-system/ledger/s_d1_package.md §一` |
| **H1-07** | **f39-V1/V2** | 契约 2.0.0 与核授权 `awaiting_human` 是否确认终态？V2-1/V2-2 承载形状是否确认？ | public 契约已落（cluster 2.0.0 / root 2.0.0 / state 1.2.0 / tree 1.0.0），Geass 校验 75/75；V2 advisory 仍 `awaiting_human`；W1 代码已落但缺 rules-6 变更档 | A 确认 V1/V2 终态 + 补变更档；B 重开审查；C 维持待裁 | **A** | f39 W1/W2/W3 收口、f27 契约投影、f34 root record | f39 只能「实现证据」不能「契约闭合」；f27 2.0.0 锚点漂移持续 | `f39-unified-termination/ledger/s_d3_package.md §〇/§一.4` |
| **H1-08** | **f35 D1–D5** | UX 音景的 5 个选型：播放器 / 默认态 / MVP 范围 / OS 通知音关系 / 启闭联动与焦点？ | B0 设计完成；未实现；D1–D5 未裁；四锚不齐（缺 topology/checklist） | 逐项 A/B/C/D（见 §2.2） | **D1=A / D2=B / D3=A / D4=B / D5=B** | f35 B1–B3；不影响 C1–C12 | f35 不能启动 B2 实现；B0 设计长期搁置 | `test_reports/f35/b0/package.md §十一` |
| **H1-09** | **2G** 资源上限 | typecheck web 冷构建超 1536，是否申请/批准 2GB 例外？ | 冷构建最好 1537.9MB > 1536；暖增量 1056–1269MB PASS；2G **未批未用**；GN-004 当前不同意永久 2G；人类只批过 1536 | A 暖 cache 为主 + 冷构建 BLOCKED 残余（不申 2G）；B 批永久 2G；C 一次性 2G 诊断；D 分段 typecheck | **A（+ 需要时 C 一次性诊断）** | CI 冷验证、VGB2-02、typecheck 门 | 冷构建口径悬空；A1「静态全绿」不能宣称 | `test_reports/f24gb/channelA/static/final/vgb2_dossier_20261107.md §二`；`f24-golden-baseline/ledger/resource_opt_brief.md` |

### 2.2 H1 重项明细（每条 1 行，供直接构筑选项）

#### V4（12 语义点；推荐均为 A，硬阻塞 = V4-1/2/9/11）

| # | 语义点 | 推荐 | 最小确认句 |
|---|---|---|---|
| V4-0 | 冻结粒度与时机 | A 两阶段 | 是否语义先冻、行为后补？ |
| V4-1 | K1 canonical 名与别名 | A `X4-kongming-spec-forge` + 短名只读别名 | 确认 canonical 并修 H2 三语注入？ |
| V4-2 | K5 名与「无 description」 | A `G3-gn004-eurekaspec-review`；`"-"` 作空描述哨兵 | 接受哨兵，还是授权删字段？ |
| V4-3 | 四锚 / note / 草案-固定权威 | A「四锚 + note（非第五锚）」；草案 `.eureka/specs/`、固定 `.eureka/.anchors/specs/` | 确认术语与权威路径？ |
| V4-4 | 三问钩子 + 入口单通道 | A 冻结结论行格式 + H1/H2 同源 | 确认格式并修 H2？ |
| V4-5 | K6 条件加载（按审查对象） | A 冻结 2026-11-03 裁决 + 补 O1 显式句 | 授权补 O1（仅 `words.md §6.1`）？ |
| V4-6 | K6 runtime 触发 | A `EV-PLAN-LANDED` 唯一自动触发；手工=过渡降级 | 确认手工不冒充 C4 闭合？ |
| V4-7 | J8 写边界与发生性 | A 语义先冻、发生性后补（两级 J8） | 接受两级 J8？ |
| V4-8 | J9 判据镜像 | A 冻结现状（一份正本、两投影、差异清单空） | 确认？ |
| V4-9 | C1 装配语义与 P2↔C1 HARD | A 冻结装配语义 + **先拆 P2/C1 同文件**（或串行边） | 拆文件还是串行边？ |
| V4-10 | K7/H3 对齐语义与 G7 | A 冻结固定 prompt + Homura 子会话 + 三件事；`execution_failed` 归 G7 另案 | 接受 G7 不阻塞语义冻结？ |
| V4-11 | 状态权威单源 | A note 最新段 = 任务现状；current-note = 全局现状 | 确认状态层级？ |

#### f26 Q1–Q15（推荐摘要；逐条原文见包 §三）

| # | 待决 | 推荐 |
|---|---|---|
| Q1 | C3「狂奔下 GN-004 在岗」闭合口径 | A1：接受 skip 自动批准链 + 登记「人类批准路径未覆盖」残余 |
| Q2 | WP7 30 项 open | B：只补用户可见面，能力面登记 + 改 C5 文本 |
| Q3 | WP9/C9 行为层取证 | A：追加注入活测（指挥+疯狂，红先证+自检） |
| Q4 | C7 双通道全绿条件 | A：A 面全绿 + 全仓既有红单列；B 面 C2/C4/C5+C3+WP7 用户可见面+WP9+C9 |
| Q5a | f30 U15 ⑨ 品牌残留归属 | B：归 f31 另批 |
| Q5b | f30 U15 ⑪ 载波名/接口差异 | A：坐签前小批只读校验 |
| Q6 | `f26-s-cluster-generalization` 空目录 | A：删除留痕 |
| Q7a | Q1–Q15 裁决时机 | A：现在裁 |
| Q7b | 坐签① 时机 | A：C1–C9 全满足 + GN-004 T3 后 |
| Q8 | C5 口径 | A：承认 UI/用户可见面，能力面归 WP7 单列（改 C5 文本） |
| Q9 | V3 两条 `awaiting_human` 快照 | A：人类关闭/拒绝，执行者登记终态（= H1-01） |
| Q10 | 是否允许「分段呈签」 | A：允许，仅进度确认；不得称「f26 已签收」 |
| Q11 | WP4「叶交付 vs 组级闭合」 | A：组级未闭合（不放宽判据） |
| Q12 | C4「人类裁口径 A」来源追认 | A：确认曾裁 A（补留痕）；不能确认则 B（下调未闭合） |
| Q13 | C2 chat 子句 / provider 401 | A1：接受「治理子句成立 + provider 前置 BLOCKED」并登记 |
| Q14 | `auto_continue` 运行时消费方 | A：接受 S3 缺口（S5 不补）登记残余 |
| Q15 | `current-note.md:536-542` 损坏段 | A：不修（保留原文） |

#### f28 Q1–Q7（推荐摘要；逐条原文见包 §三）

| # | 待决 | 推荐 |
|---|---|---|
| Q1 | C1 WP0 收口与 `w0/` 等价证据 | A：确认 + 补 R1 路由字面 / R4 契约演进 |
| Q2 | C2 机制层范围 | A：机制语义 12/12 + 只读生产消费者 + 运行时幂等由 C6 承接 |
| Q3 | C3 桥层贯通 / `map_error` | A：接受 `map_error` test-only + 修 R1 字面 + 部署验证 |
| Q4 | C4 菜单判据（收窄 vs 宽口径） | A：确认收窄 + f29 ack + URSL overlay 另算 |
| Q5 | C5 会话栏整体 | A：确认闭合 + 登记缓存生命周期边界 |
| Q6 | C6 跨层幂等（O3/跨进程） | A：接受为已知边界（须在签收材料明示）或 B：投资修键/锁（二选一） |
| Q7 | C7 无基线 / C8 typecheck·回退 | C7-A：无字节基线 + 授权台账；C8-A：资源窗跑 PROD MDLT + 人类接受基线/沙箱回退 |

#### V-URSL-1（真分叉摘要；完整 V1–V14 / N1–N9 见包 §四）

| 组 | 需确认/取舍 | 推荐 |
|---|---|---|
| C-01~C-03 | V-URSL-1 / H-3~H-6 / V-URSL-3 是否「已批准」 | **先一句归一**；未归一前记 `当前不可判定` |
| V1–V13 | DTO/三值、OUT_OF_SCOPE 白名单、编译器落位、scope、τ、幂等键、mode、能力映射、DR 分离、residual、supersede、retention | 全部 **A（确认现状）** |
| V14 | 传输：in-process / IPC-HTTP / 混合 | note 记人类 2026-11-05 裁 **C 混合**；需确认有效 |
| N1 | 取消同 `request_intent_key` 的 noop | **B**：取消不进入幂等索引，允许重试 |
| N2–N5 | preempted 口径 / verify 是否升字段 / 非法 legs / DR marker | **A / A / A / A**（先维持，避免契约膨胀） |
| N6–N9 | UI 延迟 / 压缩归类 / 跨会话审批 / 是否自动写锚点 | **A / A / A / A** |

#### f38 V1.1（D-01～D-15；推荐均为 A，除非另注）

| # | 裁决点 | 推荐 | 最小确认句 |
|---|---|---|---|
| D-01 | V1 / V1.1 范围与阶段化 | A：V1 只做抗灾最小安全网（WP7+WP8+WP9(opencode)+WP14）；其余后置 | 是否按此冻结范围？ |
| D-02 | FC22 拆分 | A：FC22a 为 V1 门；FC22b native 后置 | 是否正式拆 a/b？ |
| D-03 | root 身份与后端 | A：分层 Merkle 唯一 root；git tree OID 不作 root | 确认？ |
| D-04 | shard / proof 的 V1 范围 | A：V1 `shard_count=1`；split/merge 显式拒绝；proof 后置 | 确认收窄？ |
| D-05 | Git 适配器范围 | A：只读 export、默认关闭、非 root 权威、实现可后置 | 确认？ |
| D-06 | 550k 硬门与授权 | A：V1 ≤600s/≤150MB/≤1GB；单轮/分片 ≤300s；超 300s 逐轮授权 | 确认门槛？ |
| D-07 | RTO/SA 未实测 | A：V1 `[V]` 前必须实测（RTO n≥20、SA R2≥0.99、root 对账） | 是否作为 V1 硬前置？ |
| D-08 | 性能阈值单点 | A：10/50/300ms 为门；20/100/500 仅告警 | 确认？ |
| D-09 | DE 校正口径 | A：corrected≤0.05 主判据；18.55% 标 `[未复现]/[推导]` | 确认？ |
| D-10 | 9.9 定位 | A：`NINE_NINE=9.912` 口径命名常数；未测 `α_ret` 前不谈恒等式 | 确认？ |
| D-11 | 跨域 ECE 0.061 | A：阈值不放宽；held-out 重测；仍 >0.06 该域 UNDECIDABLE | 确认？ |
| D-12 | external oracle 接线 | A：先 19 个 A 核心，再 29 红队，再 B live | 确认分阶段？ |
| D-13 | Track A/B 术语 | A：冻结为历史；活性只写 `cui.core` + 双适配 | 确认？ |
| D-14 | V1.1 证据等级 | A：只认执行级证据；文档齐备不算闭合 | 确认？ |
| D-15 | 模块14 / 相邻面边界 | A：产品码只落模块14；f28/模块8/U6 只经接口 | 确认？ |

#### f35 D1–D5

| # | 议题 | 推荐 |
|---|---|---|
| D1 | 播放器与依赖 | A：Web Audio + 自合成 WAV（零依赖） |
| D2 | 默认态与音量 | B：总开 30%、仅提示音默认开 |
| D3 | MVP 范围 | A：9 项（P-03 音色是否区分另定） |
| D4 | 与 OS 通知音关系 | B：保留系统音、f35 仅聚焦时播（零主进程改动） |
| D5 | 启闭联动与焦点 | B：静默但设置入口常驻；`focusPolicy` 另定 |

---

## 三、H2 待裁总表（11 项）

| # | 项 | 问题 | 现状（引用） | 选项 | 推荐（非裁决） | 影响 | 不裁后果 | 证据路径 |
|---|---|---|---|---|---|---|---|---|
| **H2-01** | **V-GB-2** A1 残余逐条 | A1 静态残余 6 条（VGB2-01..06）逐条「接受/修复/暂缓」？ | A1 = 32 PASS / 2 intentional FAIL / 0 BLOCKED；B2/RT2 未闭合；冷构建 BLOCKED；复用门约 14:16 过期 | 逐条接受 / 修复 / 暂缓 | **VGB2-01 接受 known-red + 启 s0601；02 暖 cache + 冷残余接受；03 接受 135 口径；04 接受+下一波重跑门；05/06 接受登记** | f24-golden-baseline → f24-β → 人类活测 | GB2 无法启动；A1 不能宣称静态处置完成 | `test_reports/f24gb/channelA/static/final/vgb2_dossier_20261107.md §六` |
| **H2-02** | **V-GB-1** 基线可信度定义 | 是否接受 R-GB 作为基线冻结（GN-004 T3 + 人类）？ | 未裁决；须在 GB3 收口后 / GB4 前 | A 接受（GN-004 T3 + 人类批准）；B 先补证据 | **A（但须 V-GB-2 先裁）** | 基线冻结资格、后续变更门 | 基线不可信；C2b/f24-β 无冻结依据 | `f24-golden-baseline/spec.md §V-GB-1`；`test_reports/f24gb/freeze/` |
| **H2-03** | **V-GB-3** 分发前接受 | 是否批准分发前放行？ | 未裁决；须在 GB4 末 | A 批准；B 暂不（列残余） | **A（在 V-GB-1/2 后）** | 分发基线、S5 收口 | 不得收口；分发门悬空 | `test_reports/f24gb/freeze/` |
| **H2-04** | **f37 签收** | H-14f 审阅、C-HSG-6 分类批准、C-HSG-12 最终签收、legacy 86 封存窗口、`.anchors` 基线、扁平契约去留 | H-14f 未审；legacy 62/12/12=86 未批；C-HSG-12 仅 dry-run；`.anchors` 94（86 legacy + 8 非 legacy）；根级扁平 `governance_event_log` 1.0.0 双源 | H-14f A 3 条 / B 12 条 / C 44 条；C-HSG-6 A/B/C；C-HSG-12 A/B/C；封存窗口 授权/暂缓 | **H-14f=A；C-HSG-6=A（86 id 集）；C-HSG-12=A；封存授权；`.anchors` 以 86 legacy 为封存基线；扁平契约接受登记** | f37 终闭、S5 C7/C8、f24-β 前置 | f37 不得宣称闭合；legacy 封存/归档不执行 | `f37-homura-s-gun/ledger/s_b1_h14f_package.md §二/§四/§六` |
| **H2-05** | **f40 签收** | 全局闭合、AGENTS 全局强制、O4/O6、迁移批、非 Windows、O8 | self-test 15/15、trial 4/4、GN-004 三次警示放行；**唯一硬阻断 = 人类签收（G7）**；CI/迁移/非 Windows 未开始 | H-1 接受 G1–G6 + 签收 G7；H-3 O4 A/B/C/D；H-4 O6 A/B/C/D；H-5 迁移批；H-6 非 Windows；H-7 O8 | **H-1 接受+签收；H-3=B+C（默认关 + 闭合套件严格门）；H-4=开发 C / CI 与闭合门 B；H-5 先批 B0+B1；H-6 N0 立即；H-7 接受 R2 结论；H-8 主线程统一更新** | F40 全局强制、CI 拦截、跨平台 | F40 不能称闭合；唯一入口纪律缺正式签收 | `f40-test-entry-adapter/ledger/s_b3_closeout_package.md §五` |
| **H2-06** | **f34 N6/N7/N13/T3-5** | T3-5 node-scope 判据、node 终止是否补后代投影、判据时间窗 vs 投影收敛 | T3-5 guard subtree 已闭；node-scope `当前不可判定`；N13 观察到 DOM 滞后于核终止 2–3min | N6 1a/1b；N7 转 f27/不转；N13 终止记录为准 + 结算窗 | **N6=1a；N7 转 f27/cherry（不作 f34 门）；N13 以终止记录为准 + 定义结算窗**；三项**一并裁** | CP-f34-2、f27 投影、f34 final `[V]` | f34 不可闭合；T3-5 口径自相矛盾风险 | `f34-subagent-hang-guard/ledger/s_b2_package.md §三` |
| **H2-07** | **f27 CP-V / B7 A/B/C** | B7 前置是否接受「共享 3/5 + 私面 5/5」等效证据？ | 共享 8770 严格 5/5 未满足（B7-3/4 当前不可判定，2 个被动 SSE 客户端）；私面 5/5 已证；f27 CP1–CP4 未重签 | A 人类等效接受组合证据；B 协同 0 客户端窗口复跑 shared 5/5；C 维持未满足 | **A（成本最低）；严格证据要求则 B** | f27 CP-V-Value → C9 → CP5 坐签③ | f27 不能进 CP-V-Value；C9/CP5 延后 | `f27-agent-cluster-tree/ledger/s_b5_package.md §五/§六` |
| **H2-08** | **f29 CP4 B-2** | CP4 是否收口？W-2/W-3/W-4 边界、SB-B、H-3 性质如何知悉/裁量？ | 证据侧已齐（V2b + WP5/FC5 + WP4/FC4 + GN-004 两轮 CAUTION-PASS）；唯一门 = `H-CP4-1` 人类收口 | H-CP4-1 A 收口 / B 补材料 / C 暂不；H-CP4-2/3/4 知悉或补证 | **H-CP4-1=A；2=A；3=A；4=A（认可 H-3=A 为推论并五处标注）** | CP4 → f29 CP6/C11；不等于 CP2/CP3/CP6 闭合 | f29 CP4 永久未闭；C11 无法收口 | `f29-runtime-config/ledger/s_c4_package.md §二.1`；`test_reports/f29/cp4_signoff_sheet.md §四` |
| **H2-09** | **f36 C-f36-1** | 是否按「有条件通过」批准独立看护机制？ | 机制已实现（guard 拥有核、实例 attach-only、lease 单源）；判据未闭（RED 对象替换 P1-5，W6 未覆盖共享 4096）；B7 稳定门 0/5 | A 分层条件批准（绑定 W6 窗口 + T3）；B 要求 RED 全量重做；C 维持未闭合；D 推迟到 W1-β 联合收口 | **A + D** | f36 W6/W7、W1-β 联合收口 | f36 无法排期 W6；独立性只能停在「机制已实现」 | `f36-kernel-independence/ledger/s_b4_w7_package.md §四` |
| **H2-10** | **D9/D11** f24-β 范围 | f24-β 的「S5 全部支线」是否含 f33–f37？ | 未裁；未裁前按「含 f33–f37 的 S5 相关支线」从严理解，不得静默缩窄 | A 含 f33–f37（从严）；B 仅 f23–f31；C 另定清单 | **A（从严）** | C2b / f24-β 触发、分发基线 | f24-β 范围不定；C2b 无法执行 | `s5-finalization/tasks.md:234`；`branch_gap_audit.md §3.8`；`spec.md C2b` |
| **H2-11** | **f31 P1 67** | 执行期清理 67 项：CP6 前关闭还是人类显式接受？ | f31 审计闭合；P1 67 项列为执行残余；未并入 C12 | A CP6 前关闭；B 人类显式接受；C 分项（关闭高优先，其余接受） | **C（分项：高优先关闭，其余接受并登记 owner/失效条件）** | C12 / CP6 / V6 | f31 残余无处置；CP6 材料不完整 | `branch_gap_audit.md §二 #11 / §四 C12` |

### 3.2 H2 明细（每条 1 行）

#### V-GB-2（6 条；逐条裁决，不接受整组打包）

| # | 条目 | 现六值 | 推荐 |
|---|---|---|---|
| VGB2-01 | intentional-red 2（Fva2B3 `FV-2a/FV-2b`，缺 `unknown→running`） | FAIL（known/intentional） | 接受带入 + 启 s0601 修复 |
| VGB2-02 | typecheck web 冷构建 BLOCKED（暖 PASS） | BLOCKED（冷）/ PASS（暖） | 暖 cache 主路径 + 冷残余接受；不申 2G（= H1-09） |
| VGB2-03 | L1-g 135 未全量重跑（129 复用 + 2 重跑 + 4 R9） | FAIL 1 / 全覆盖 | 接受 135 全覆盖口径；资源足时可全量诊断 |
| VGB2-04 | 复用门 26/26 + 时间戳门（约 14:16 过期） | PASS（生成时） | 接受门判；下一波 / V-GB-1 前重跑门判 |
| VGB2-05 | adapter exit / STALL 口径（L1-a-3/5/6/7/8） | 测试装置残余 | 接受（非产品红） |
| VGB2-06 | D-T3/D-T4 卫生（f24 txt 污染 / pyguards flake） | 卫生残余 | 接受登记；runner 增 `--outdir` + tempdir 加固 |

#### f37 签收（8 个签收/选择项）

| # | 项 | 推荐 |
|---|---|---|
| 1 | H-14f 真实 task 锚点审阅 | A 3 条最短路径 |
| 2 | C-HSG-6 legacy 86 分类批准 | A 批准 86 id 集（8 非 legacy 显式排除） |
| 3 | C-HSG-12 H2 最终签收 | A 接受 G-HSG-2 T3 警示放行 + 窗口后 H2 签收 |
| 4 | 真实封存/回滚窗口 | 授权（给 `HW-YYYYMMDD-XXXXXX`） |
| 5 | 根级扁平 `governance_event_log` 1.0.0 | 接受登记（删除需单独 public 授权） |
| 6 | `.anchors` 94 vs snapshot 86 | 以 legacy 86 为封存基线，94 为新现状 |
| 7 | 真实活跃 `anchor/v1` = 0 | 知悉 |
| 8 | f37 `note.md` 缺失 | 主线程补建或明确以 current-note 替代 |

#### f40 签收（H-1～H-8）

| # | 项 | 推荐 |
|---|---|---|
| H-1 | 接受 G1–G6 + 签收 G7 | 接受 + 签收 |
| H-2 | AGENTS 全局强制正式化 | 签收即生效 |
| H-3 | O4（自然退出后后代清扫） | B（默认关清扫）+ C（CI/闭合套件严格门），先红先证 |
| H-4 | O6（avail 未知 fail-open） | 开发 C；CI/闭合门 B；随非 Windows N3 |
| H-5 | 迁移批授权 | 先批 B0+B1（16 个 P0） |
| H-6 | 非 Windows 优先级 | N0 立即；N1/N2/N3 后 |
| H-7 | O8 mtime 归因 | 接受 R2「非 F40」结论；如需追查另立 |
| H-8 | 文档更新（最新 self-test / 8.635s） | 主线程 closeout 统一更新 |

#### f34 T3-5 域

| 项 | 选项 | 推荐 |
|---|---|---|
| N6 T3-5 判据改判 | 1a guard 驱动 / 1b 保留 UI node 驱动 | 1a |
| N7 node 终止补后代投影 | 转 f27/cherry / 不作 f34 门 | 转 f27，不作 f34 门 |
| N13 时间窗 vs 投影收敛 | 终止记录为准 + 结算窗 / DOM 即时态为准 | 终止记录为准；DOM 收敛归 f27 |

#### f29 CP4 B-2

| 项 | 选项 | 推荐 |
|---|---|---|
| H-CP4-1 收口 | A 批准 / B 补材料 / C 暂不 | A |
| H-CP4-2 边界强度 | A 接受 W-2/W-3/W-4 / B 补证 | A |
| H-CP4-3 SB-B 登记 | A 接受修正 / B 另立复核 | A |
| H-CP4-4 H-3 性质 | A 认可为对齐推论并五处标注 / B 补逐字裁决 | A |

#### f36 C-f36-1

| 选项 | 内容 | 推荐 |
|---|---|---|
| A | 分层条件批准，判据闭合绑定 W6 合规窗口 + T3 | **推荐** |
| B | 要求 RED 全量重做（共享 4096） | 不推荐（成本高、重引入已删耦合） |
| C | 维持未闭合 | 备选 |
| D | 推迟到 W1-β 联合收口一次裁 | 与 A 组合 |

---

## 四、H3（只列入口与前置，不展开）

| # | 项 | 入口 | 前置（未满足则不得进入） |
|---|---|---|---|
| H3-01 | **V6** S5 收尾总门批准（发布版验收） | `spec.md §二.2 V6`；`checklist.md CP6`；末尾总签 | C1–C12 全满足 + C2b（f24-β）+ C8（GN-004 T3 通过/警示放行）+ CP6b 处置登记 + f34/f36 三值登记或人类显式豁免 |
| H3-02 | **T3** S5 交付前 GN-004 独立审查 | `checklist.md §一 C8`；`spec.md §十 T3` | W3 顺序：F37-SYS 软门 → f24-β → T3 → V6；须提供四锚全文 + `.trae/documents/` + note，不得限读范围；无 `[SOFT_BLOCK]` |
| H3-03 | **CP6** 交付前 T3 + 人类坐签（末尾总签） | `checklist.md CP6 / §二.1` | C1–C12 + C2b + C8 人类批准 + CP6b 处置已登记；坐签①–⑤ 已完成；主线程 G2（current-note 七字段）已同步 |

> H3 不进入本卷宗逐项裁决；只作为 H1/H2 收口后的**终门入口**。

---

## 五、合并重复项与打包建议

### 5.1 重复项合并（同一裁决，多处引用）

| 重复项 | 出现位置 | 合并口径 |
|---|---|---|
| **V3** | H1-01；f26 Q9；`f26/spec §四` 陈旧文本；`s5/spec:165`；f39? 无 | **一处裁（H1-01）**；Q9 是执行动作，随 H1-01 一并关闭；spec 文本由主线程 append 回执 |
| **2G** | H1-09；VGB2-02 | **一处裁（H1-09）**；VGB2-02 引用该结论，不重复裁 |
| **V4-1/V4-2** | H1-02；f25 C4 前置（H2 名/描述修正） | 随 V4 一并裁；C4 执行前按 V4-1/2 修 H2/G3，不另立裁决 |
| **f39 V1/V2** | H1-07；f27 契约 2.0.0 投影；f34 root_terminal_record 2.0.0 | **一处裁终态（H1-07）**；f27/f34 只做消费侧 ERRATA 登记，不重复裁契约 |
| **V-GB-1 / V-GB-3** | H2-02 / H2-03 | 可**同一批**放在 V-GB-2 之后连续裁；不得先于 V-GB-2 |
| **f34 N6/N7/N13** | H2-06 | **三项一并裁**（包 §三明确要求，避免 1a 通过但 N13 用 DOM 又判红） |
| **f37 签收 8 项** | H2-04 | 可**同一批**；封存窗口可延后执行，但批准先行 |
| **支线收口验收** | H2-07 f27 CP-V；H2-08 f29 CP4；H2-09 f36 C-f36-1 | 可**同批**（均为「证据强度/条件批准」类），但各自独立判据 |
| **Q 包** | H1-03 f26 Q1–Q15；H1-04 f28 Q1–Q7 | 分开裁（不同支线、不同判据），不合并 |

### 5.2 打包建议：**分两次**（不推荐一次性全裁）

**第一批「解锁执行 / 契约冻结」**（建议先裁；多为 H1 + 少数 H2 程序项）：

1. **V3**（H1-01）— 解锁 f26 W1-MODE / C5。
2. **V4**（H1-02）— 解锁 f25 C4 / f29 WP7·WP9。
3. **f26 Q1–Q15**（H1-03）— 解锁 f26 签收①。
4. **f28 Q1–Q7**（H1-04）— 解锁 C10 / f28 签收（Q6/Q7 可留第二批）。
5. **V-URSL-1 状态归一 + 语义冻结**（H1-05）— 解锁 URSL P5/live。
6. **2G**（H1-09）— 与 VGB2-02 联动，先定资源口径。
7. **f35 D1–D5**（H1-08）— 低风险、可快速裁。
8. **D9/D11**（H2-10）— f24-β 范围，属关键路径前置。
9. **f34 N6/N7/N13**（H2-06）、**f31 P1 67**（H2-11）— 低成本、可顺带裁。

**第二批「基线收口 / 签收与重语义冻结」**（依赖第一批与 live 证据）：

1. **f38 V1.1**（H1-06，D-01～D-15）— 体量最大、外部依赖最多，独立裁。
2. **V-GB-2**（H2-01）+ **V-GB-1**（H2-02）+ **V-GB-3**（H2-03）— 必须按顺序，且 V-GB-1/3 依赖 V-GB-2。
3. **f39-V1/V2**（H1-07）— 治理终态 + 变更档。
4. **f37 签收**（H2-04）、**f40 签收**（H2-05）— 签收批。
5. **f27 CP-V / f29 CP4 B-2 / f36 C-f36-1**（H2-07/08/09）— 支线收口验收批。

> **若人类坚持一次性打包**：可以，但须接受两个后果——① f38 重项会拖慢其余解锁项；② V-GB-1/3 / f27 CP-V / CP6 依赖前置未满足，早期裁决只能给「条件通过」，不能给终态。

---

## 六、最优先 5 项（按关键路径）

| 序 | 项 | 理由 |
|---:|---|---|
| 1 | **V-GB-2**（H2-01） | 直接阻塞 GB2/A2/B2/RT2 → C2/C2b → 人类活测；不裁则基线不可信 |
| 2 | **V3**（H1-01） | 阻塞 f26 W1-MODE / C5 / 签收①；实体已就绪，只差终态 |
| 3 | **V4**（H1-02） | 阻塞 f25 C4 与 f29 WP7/WP9；语义冻结是 W2/W3 的入口 |
| 4 | **V-URSL-1**（H1-05） | 阻塞 URSL 全部 U2–U12 与 P5/live；状态口径冲突必须先归一 |
| 5 | **D9/D11**（H2-10） | 决定 f24-β 范围 → C2b → 分发基线；低成本、关键路径 |

> 次优先：**f38 V1.1**（最大外部依赖，但不在 S5 C1–C12 主链）、**f34 N6/N7/N13**（低成本，可顺带）、**f31 P1 67**（CP6 材料）。

---

## 七、证据索引（本卷宗引用的包/证据）

| 主题 | 路径 |
|---|---|
| f25 C4/H3/V4 | `.trae/specs/f25-eureka-planning-system/ledger/s_c1_package.md` |
| f26 V3/Q1–Q15/六组合 | `.trae/specs/f26-mode-switch-system/ledger/s_c2_package.md` |
| f27 CP-V/B7/R1–R5/2.0.0 | `.trae/specs/f27-agent-cluster-tree/ledger/s_b5_package.md` |
| f28 Q1–Q7/C7/C8/8770 | `.trae/specs/f28-capability-fusion/ledger/s_c3_package.md` |
| f29 WP7/8/9 + CP4 B-2 | `.trae/specs/f29-runtime-config/ledger/s_c4_package.md` |
| f34 CP-f34-2 / N6·N7·N13 | `.trae/specs/f34-subagent-hang-guard/ledger/s_b2_package.md` |
| f36 W6/W7/C-f36-1 | `.trae/specs/f36-kernel-independence/ledger/s_b4_w7_package.md` |
| f37 H-14f/legacy 86/C-HSG | `.trae/specs/f37-homura-s-gun/ledger/s_b1_h14f_package.md` |
| f38 V1.1 D-01–D-15 | `.trae/specs/f38-cui-panguan-system/ledger/s_d1_package.md` |
| f39 W1/V1/V2/T10/T11 | `.trae/specs/f39-unified-termination/ledger/s_d3_package.md` |
| f40 签收/H-1–H-8 | `.trae/specs/f40-test-entry-adapter/ledger/s_b3_closeout_package.md` |
| URSL V-URSL-1/P1–P5 | `.trae/specs/ursl-undo-semantics/ledger/s_d2_package.md` |
| V-GB-2 卷宗 | `test_reports/f24gb/channelA/static/final/vgb2_dossier_20261107.md` |
| B1 映射复核 | `.trae/specs/f24-golden-baseline/ledger/s_a2_brief.md` |
| RT2 红队 | `.trae/specs/f24-golden-baseline/ledger/rt2_brief.md` |
| B2 triage | `test_reports/f24gb/channelB/live/ledger/l1_b2_triage_brief.md` |
| f35 D1–D5 | `test_reports/f35/b0/package.md §十一` |
| 全局缺口审计 | `.trae/specs/s5-finalization/ledger/branch_gap_audit.md §四–§六` |
| 拓扑优化 | `.trae/specs/s5-finalization/topology.md §十六`；`ledger/topology_opt_proposal.md §16` |
| 全局现状（只读） | `current-note.md` 七字段 |

---

## 八、不宣称 / 停手声明

- **不宣称**：任何裁决已发生；任何 H1/H2/H3 项已闭合；S5 / 支线 / 基线 / 产品 PASS 闭合。
- **未做**：live / dev / 注入 / 共享核桥动作 / 产品码 / `public/**` / rules / 根 AGENTS / `current-note`。
- **未代裁**：所有「推荐」均为建议；最终由人类逐项裁决（选择题），主线程负责 `question`。
- **停手条件**：若被要求把「推荐」写成「已批准/已裁决」，停手并返回本卷宗 §〇 与各包原文。
- **流程偏差**：本叶静态读取 + 汇编，实际 wall 未仪器化且估计超过「静态 ≤5min」；如实登记，不据此判产品红/绿。
