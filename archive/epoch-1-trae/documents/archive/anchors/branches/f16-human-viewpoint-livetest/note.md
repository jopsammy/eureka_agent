# F16 note —— 活测手法与观测面重建（唯一进度源）

> 支线：F16（全局前置门）；spec 三件套：本目录 `spec.md` / `tasks.md` / `checklist.md`。
> 主控登记：`.trae/specs/converge-s45-render-alignment/spec.md` §三；主干 `current-note.md` 路由行。
> 写法遵循 AC note 元原则：每轮须含「做到哪了 / 为什么 / 未闭合项 / 接续入口」；三值状态（已闭合 / 未闭合 / 当前不可判定）。

---

## 一、七字段（现状）

1. **做到哪里**：**F16 已闭合（2026-10-05 人类复呈终审批准）**。终审否决点（E2 未用 playwright）已修正：playwright 攻坚**打通 attach 配方**（根因 = 空 URL page target 挂死 CRPage 初始化 → prewarm 解），E2 重建为**真实输入主轨**，A/B/C 全绿（trusted 输入 + 四路径 + deepseek 链路）；手册二次追加（§B-增补5 总计 16 条 + 陷阱 ⑳~㉒）。
2. **为什么**：人类 2026-10-04 指令「活测手法本质性反思」→ 升级为全局前置门。无送显帧真值 ⇒ 下游渲染判据不可信（E51「机测闭合≠人类所见」实证）。
3. **已闭合**：E1/E3/E4/E5/E6 执行侧（见下方 GN-004 审查记录与证据目录）；**E2 人类操作模拟（playwright 真实输入主轨）已重建闭合**——attach 配方全版本可用（python 1.55 / node 1.57/1.55/1.53）+ trusted 输入实证（isTrusted 对照）+ 四路径（委派点击 / 子视图进出+死按钮红证 / 展开折叠 / 终止）+ deepseek 注入链路全绿；原 JS/CDP 轨降为辅助（保留）。
4. **未闭合**：**无**——F16 于 2026-10-05 复呈终审批准正式闭合（主控登记已落）；留待项（不阻塞）：E4 判据机械化 / 校准层实测 / E6 候选 (b)（启动须 s0601）/ §C 四候选 k3 终裁 / F21 IDE 域路径。
5. **当前不可判定**：人类主观评分校准实验（未设计）；E6 树外核 id skip 边界；E2 IDE 域 4 条未覆盖（F21 域）。
6. **下一步**：**等待人类指示**（明确「不要直接启动阶段 2」）；获令后启动 F17∥F21∥F18/F19/F20 非依赖部分。「F16 闭合 ⇒ F17~F21 渲染判据可用」已随终审宣告生效（附 GN-004 三随附条件）。
7. **失败回退点**：本支线启动点（批准态）；E6 改前快照 = `test_reports/f16_live/e6_presnap/`；手册注入为纯追加（删除追加块即回退）。

---

## 二、认知层分区

### 阅读记录（原始材料摘要，不判断）

- `.trae/documents/20261004_模块0_E8与E51渲染测量观测对齐.md`：观测链 `到达→GES→store→DOM→绘制/合成→上屏呈现→眼/感知`；E8 停在 DOM/rAF（差约 3 段），E51 只看主线程 longtask（差约 4–5 段）；对齐方法 A1-A5（paint/element-timing/LCP；LoAF；Tracing/startScreencast；jank=送显帧间隔 vs 刷新预算；感知聚合）；B 校准层（送显帧遥测 ↔ 人类主观打分）。未闭合项：Tracing/startScreencast 可行性未实测；jank 阈值未标定（刷新率未知）；校准实验未设计；rendererProbe 扩面须 s0601。
- `f14/evidence/SB7+/e51/00_勘察报告.md`：longtask 为负载代理；`blackboxHost.ts:214-224` → `rendererReporter.ts:101-133`；假设一证伪（无虚拟化列表）。
- `f14/evidence/SB7+/e51/01_对照实验报告.md` §五：A/B 对照 n=3/臂，方差 2.26×；唯一分离信号 1/3 不足定谳；锁载体公式 `isSendDisabled = noContent || isLoading || searching`（`InputbarCore.tsx:192`）；残留 WRITING 块疾病链；T1-T6 阈值。
- `blackbox_20261004_231408/anomalies.json`：32 条 `unauthorized_parent_claim`（同一 `detectedAtMs`）；`README.txt` 共 35 异常（3 `unknown_form` + 32 越权）；spawnLatency n=7 p50=325ms p95=241749ms；rendererProbe longTask 累计 2/最长 270ms；watcher aggregated 42289；WCH 就绪 164961ms。
- `README.txt:95`：`session_1791116959527_62lccs2jc 核=ses_ef9190258ffeg4URzpCAn0vMOz`（claim 父核 id ↔ 结构父行的映射证据）。
- `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts`：`:471-488` 越权检出器；`:477` 比较行 `childNode.parentId !== c.parentSessionId`；`:338` `parentId: r.parentSessionId`（行 id）；`:374` `byKernelId`；`:956-957` claimsRing 取 `f.parentSessionId` 原值（无空间归一）。
- `modules/模块10_黑盒真相感知/src/shared/eventPolicy.ts:96-101`：`parentSessionId` 文档称「cherry 行 id，session_* 形态」；`childSessionId` 核 id（`ses_*`）。
- `modules/模块10_黑盒真相感知/src/collector/__tests__/e57.test.ts:296-309`：越权单测 claim 用 `session_evil`/`session_main`（行空间）。
- `.trae/documents/工艺锚点族/10_机器活测与对账手册.md`：族实例体例（§A/§B/§C 分区、§B-增补2/3/4 批流程、C-2-1 器械自检、C-2-2 红先证两跑+承重四步、B-T9-1 先修测量方法、E52-4 多开单点、E52-5 I9 矩阵）；上方 (c)(e) 双区索引与增强入口索引。
- `.trae/rules/rules-8.md`：§5.6 写入纪律六条；§3.2 三刻面；§七 晋升（k3）；§六 四类场景路由；§四 效力五要素。

### 诊断草稿（分析判断，可修改）

- 核心缺口 = 缺「人类视角送显帧真值」（L1），次缺 = 人类输入/点击模拟（L2）。
- **checkpoint 应作跃迁点**：E1=送显帧真值（L1）、E2=人类模拟（L2）、E3=渲染成功探针（L3）、E4=人机一致（L4）、E5+收口=对抗化+永久化（L5）、E6=仪器可信底座（L0.5）。
- **E6 根因（已坐实）**：`orchestrator.ts:477` 以行 id（`:338`）比较 claim 的核 id（`:956-957` 无归一）→ 恒不等 → 32 条恒误报；`eventPolicy.ts:96-100` 字段文档（行 id）与运行期实际（核 id）背离；`e57.test.ts:296-309` 两侧同行空间掩盖；`README.txt:95` 证 claim 核 id 恰为结构父行核 id。修复首选 (a) 检出器侧空间归一（零契约改动）。
- **F16 命门 = 闭环永久化**：每 checkpoint 通过即把手法注入手册 §B-增补5（+ §A/§二/索引）+ 范式级者登记 §C / `rules-8`；未注入即未闭合。
- **playwright 攻坚根因（已坐实，2026-10-05）**：`connect_over_cdp` 恒超时的真因 = dev 实例存在**空 URL page target**（renderer 未 spawn）⇒ playwright `_waitForAllPagesToBeInitialized()` 永挂（与版本无关）；解法 = connect 前 `Page.navigate(about:blank)` 预唤醒（`pw_prewarm.py`，幂等）。唤醒后全版本可连；trusted 输入证据（playwright isTrusted=true vs JS 派发 false）；原 SB4b「受控输入不被驱动」失效面在真实逐键键入下**不成立**。
- 串并行：CDP 观测面单点（9333 硬编码）⇒ E1/E3/E2 的 run 结构性串行；E6 无 CDP 可真正并行。
- **事故登记（2026-10-05 ~02:40）**：网络中断期间 dev 实例死亡（5173/9333/4096 全掉；8770 桥幸存 PID 2692）。主线程按 STARTUP.md 手工分步重启：**未用 `start_dev.py` 默认清场**（其 kill 列表含 api 候选口 23333，而 23333 被人类正式版 Cherry 测试服 PID 24988 占用——默认清场会误杀人类应用；已识别并规避）——手工 python 代理起 dev（API 顺延 23334）+ 手动起核 4096（PID 29020）+ 复用幸存桥。全链路恢复：5173/9333/23334/8770/4096 均 LISTENING/healthy。日志 `test_reports/dev_restart_f16.log`、`kernel_restart_f16.log`。
- **执行策略（2026-10-05 开工定调）**：① 每 E 委派 `general` subagent 执行（主线程只做编排/收口/GN-004）；② E1/E3/E5/E6 subagent 被指令**显式调用 `popper-sword-coding` skill**（确定性机制对端）；③ GN-004 集中于批 D 收口由主线程拉起（含闭环判据核查）；④ **E6 修复候选直接走 (a) 检出器侧空间归一**（spec §三.E6 已定 (a) 为首选零契约改动，不构成设计分叉；仅当 (a) 实证不可行才升级 [V]）；⑤ 工艺锚点注入 = 各 subagent 产出 craft 候选报告 → 批 D 主线程统一经 s0401 闸门追加手册 §B-增补5（人类开工指令「直至完全闭合、无需额外请示」覆盖此流程中的人类批准点；rules-8 不动，范式级候选只登记手册 §C 待人类终裁）；⑥ `public/**` 零擅动红线不变，触及即停并请示。

### 审查记录（只追加）

- **2026-10-05 人类终审 = 不通过**：否决点 = E2 人类操作模拟未使用 playwright（现状 = 裸 CDP `Input` 域 + JS 合成事件；`e2_human_input.py` 实测无 playwright），与人类既有表态「playwright 低效但可接受」不符。人类指令：「委派 subagent 刺探测试。本机 playwright 肯定是可用的。搞通这个活测手法再说。这是核心中的核心」。**处置**：F16 状态回「未闭合（执行侧修正中）」；E1/E3/E4/E5/E6 不受影响（其判据与证据已过 GN-004，保留）；E2 重建 = playwright 真实输入轨为主（原轨降辅助、不删除）；修正后复呈审。
- **2026-10-05 GN-004 E2 增量复核（`ses_ef5cd8d69ffeQ4NOXiLcQlw9LR`）= 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]）**：独立复算 A（prewarm 幂等 no-op + connect 1.22s 成功）/ B（delegation 路径重放 6.2s 绿，trusted 2/2 + diff 非空；重放后现场已恢复）/ C（isTrusted 双向对照在案；核 4096 直查 needle 独立留存）/ D（零 kill、23333 未触、browser.close 断开非杀）；文档核验 = 手册二次追加纯追加式、旧文未删、实点 16 条。观察项：O-1 spec §十一段滞后（**已修正**）、O-2 (e)「×12」（**已修正为 ×13**）、O-3 note 三段（**本轮已补**）、O-4 覆盖登记（复算覆盖 `pw_prewarm.result.json` / `e2_pw_replay_delegation_click.json` 及 1 截图，原关键字段覆盖前已抄录、语义一致；新增 `pw_py_gn004_recheck.result.json`——供追溯）。未独立验证项：攻坚 task_id 真实性（主线程项）/ 唤醒前超时现场重演（空页不可复位，依赖同 session 逐命令自证）/ prewarm 全链（待 dev 重启首跑）。
- **2026-10-05 GN-004 收口审查（`ses_ef7807c2bffevKzluc0hSWK9cG`）= 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]）**：J1~J6 全有实体支撑（E1 帧序列独立逐点验序、E6 独立重跑 409/409、快照 diff 与变更档精确吻合）；闭环注入真实（§B-增补5 13 条逐条 grep 核实、rules-8 未动、public 零擅动）；红线 7 条全过。**观察项 ×3（已全部处置）**：① 计数标签 12→13（手册头部/(c) 索引/变更档已更正，(c) 索引补 F16-E2-3 主题词）；② E4/E5 台账 subagent_type 残留标签 `parallel-sub-agent`→`general` + id 回填（tasks.md 已更正）；③ note/勾选滞后（7.5 已重写）。**未独立验证项登记**：E2/E5 运行期行为（基于产物证据链核验）/ screencast 备径逐帧验序 / e6 历史日志原文 / ses_ id 与核 sqlite 反查。**GN-004 对「F17~F21 渲染判据可用」宣告的独立判断 = 成立，附三个随附条件**（① E-a 人类真实格仍须人类终验不豁免；② 已登记缺口限定适用范围——IDE 域/D4D5×P2P3/校准层未验证；③ 判据体系为文档级，应用依赖执行纪律）。**注：该审查早于人类终审否决**——其结论对 E1/E3/E4/E5/E6 继续有效；E2 以 playwright 重建后须补审（至少 GN-004 复核 E2 部分）。
- **2026-10-05 人类复呈终审 = 批准**：原话「批准。更新锚点，对齐现状。然后等我指示，不要直接启动阶段2」⇒ **F16 正式闭合**；阶段 2 保持未启动（待人类指示）。

### 终态处理

- **已闭合（2026-10-05 人类复呈终审批准）**；本 note 转维护态（后续 F17~F21 引用联动按需追加）。

---

## 三、批次台账

| 批次 | E | 组 | 状态 | 证据落点 |
|---|---|---|---|---|
| 批 A | E1 送显帧真值 ∥ E6 仪器修复 | `[P]` | **已闭合**（2026-10-05） | `test_reports/f16_live/**` + `modules/模块10/**` + 手册 §B-增补5 |
| 批 B | E3 渲染成功探针 ‖ E2 人类模拟 | `→E1`/`[P]` | **已闭合**（2026-10-05） | `test_reports/f16_live/**` + 手册 §B-增补5 |
| 批 C | E4 可信度判据 ‖ E5 对抗用例集 | `→E1,E2,E3` | **已闭合**（2026-10-05） | `test_reports/f16_live/**` + 手册 §B-增补5 |
| 批 D | 收口（闭环永久化 + GN-004） | `→E1~E6` | **已闭合**（2026-10-05；GN-004 警示放行无 [SOFT_BLOCK]） | 手册 §B-增补5/§A/§二/(c)(e) + `.trae/documents/` ×2 + 本目录 |
| 修正 | playwright 攻坚（E2 重建，人类终审否决后） | — | **已闭合**（2026-10-05；A/B/C 全绿；待 GN-004 复核） | `test_reports/f16_live/pw_probe/**` + `e2_pw_*` + 手册 F16-E2-7/8/9 + 陷阱 ⑳~㉒ + 变更档补记 |

> 台账明细（8 字段）见 `tasks.md`「subagent 执行台账」；`actual agent id` 均已回填真实 ses_ 标识（批 D 收口行 = 主线程非 subagent）。

---

## 四、三段交接

- **(1) 工程过程**：主控立项（人类 2026-10-04 活测反馈）→ 人类指令 F16 升为全局前置门、先做 → 初版三件套 → 人类批评「粗浅/无串并行/checkpoint 无跃迁」→ spec 深化 → **2026-10-05 人类开工指令「启动 F16·逐项攻坚·直至完全闭合」** → 批 A（E1∥E6，subagent ×2）→ 网络中断 dev 死亡事故 + 主线程手工重启（规避 start_dev.py 清场误杀 23333 人类正式版）→ 批 B（E3∥E2，CDP 文件锁串行）→ 批 C（E4∥E5）→ 批 D（craft×6 合并 → s0401 闸门 → 手册 §B-增补5 注入 → 变更档 ×2 → GN-004 警示放行 → 观察项 ×3 处置 → 本 note 重写）。
- **(2) 交接状态**：**已闭合（2026-10-05 人类复呈终审批准）**——J1~J6 全过、闭环注入完成（§B-增补5 16 条）、GN-004 收口警示放行 + **E2 增量复核警示放行（`ses_ef5cd8d69ffeQ4NOXiLcQlw9LR`，独立复算：connect 1.22s / 路径重放 6.2s 绿 / 核侧 needle 独立留存）**；**2026-10-05 人类复呈终审批准 ⇒ 已闭合**；阶段 2 待人类指示（不得直接启动）。
- **(3) 最终结果**：E1~E6 判据全过（证据 `test_reports/f16_live/`）；手册 §B-增补5（16 条）+ §A + 陷阱 ⑦~㉒ + §C 候选 ×4 注入；E6 修复（orchestrator +11 行、真实包 32→0）；变更档 `20261005_模块10_blackbox越权检测器跨空间误报修复.md` + `20261005_模块0_F16手法注入工艺锚点.md`；GN-004 报告（警示放行，「F17~F21 渲染判据可用」宣告成立附三条件）。**F16 闭合 ⇒ F17~F21 渲染类判据的验证前置就位**。
