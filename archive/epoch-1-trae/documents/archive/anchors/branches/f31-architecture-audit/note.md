# f31 架构审计与清理 · note（长程接力锚点）

> **锚位**：f31 支线的**长程分析中间锚点**（rules-5 §三）。**外置不占常驻**；仅回溯/续接时读取。
> **四字段强制**：做到哪了 / 为什么 / 未闭合项 / 接续入口（每段必备）。
> **修订记录 v1（2026-10-15）**：初版。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行后就地修正（F1 口径 / F2 实测更正 / F3~F6 观察项），详见 §⑧。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（上游 s5 topology §三/§十/§九；调度 §六 / 冲突图 §四 / 独立集 §五；审查/修正记录内既有指向 topology 的裸节号一并归一）；**本节号同步含他锚引用**（同批改 spec/tasks/checklist 三锚）。
> **修订记录 v4（2026-10-17，B1 审计主体完成登记）**：A-01..A-06 + B-01/B-02 八叶完成（task_id 见 `tasks.md §一/§四`）；②/③/⑤/⑥ 同步；收口级复算 = `test_reports/f31/vb-common/`。仅改本支线目录。
> **修订记录 v5（2026-10-18，C-01 完成登记）**：C-01 完成（39 项裁定 + Q1~Q9 呈裁材料；停 G-f31-2 门）；②/③/⑥ 同步。仅改本支线目录。
> **修订记录 v6（2026-10-18，B2 主体完成登记）**：G-f31-2 回执落账；C-02 完成（58 项 / 执行期待办 9）；Q3/Q9 补解释材料在案（待重呈）；②/③/⑥ 同步。仅改本支线目录。
> **修订记录 v7（2026-10-18，C02-054 说明登记）**：C02-054 专项说明在案（双树复核 113/85/28 + 四选项；待重呈）；③/⑥ 同步。仅改本支线目录。
> **修订记录 v8（2026-10-18，二轮重呈裁定登记）**：Q3/Q9/C02-054 二轮回执入账；T6 核实完成（2.0 确认、切除受阻呈裁）；D1/D2/D3 三项人类反馈登记；②/③/⑥ 同步。仅改本支线目录。
> **修订记录 v9（2026-10-18，B2 执行批完成登记）**：T6 核实（呈裁）/ D2 / D3 / P1 四件在案；CP-f31-2 → 已闭合（意图项全数裁定或已呈）；③/⑥ 同步。仅改本支线目录。
> **修订记录 v10（2026-10-19，D2 执行完成登记）**：Router.tsx 引导门切除（post `8F4B86…`→S1 校正后 `E5C84008…`）；LIVE RED→GREEN + 核侧命中；offset-33 实例释放；**共享桥 8770 曾短 down（≈29s）已由外部恢复**；P1-A1/B1 暂缓另批。③/⑥ 同步。仅改本支线目录。
> **修订记录 v28（2026-10-21，post-closure 结构新增）**：f30 H1 新建 `modules/模块11_品牌资产/` 并更新 `工程目录拓扑.md`（模块 12→13 / 所有权 12→13 / DAG 注记 v5 / 启用表 f30 行 / 生成表模块11）。f31 审计快照仍以 pre-change 为准；**S15 基线重钉 = `A9AD4AAB…` / 28,170B**，C-03 green 已重跑（S15 期望 13/13/12+6/11）；**F24-β 将在分发前重新冻结基线**。仅改本支线目录 + topology 注记。
>
> **修订记录 v27（2026-10-21，人类终裁 · 审计闭合）**：M4 确认（审计闭合 = C-f31-1~8；残余 = 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 已验证 / 3 探针已执行）；D3 最小修复追认（C-f31-6 条件解除）；P1 3 探针执行 3/3 可切 → 216/67/7/142/0（counts.json / summary / S14 同步）；F4 已验证部署（reload 200 / 43040B / 59ms；no restart；exe 01:53）；CP-f31-final → 已闭合（审计范围）。
> **修订记录 v26（2026-10-20，T3 复审 HARD-1 + O1/O7/O6）**：通道 B **按 WP 三分类**写入 spec C-f31-7 / checklist / tasks §3.2 / note（静态=不适用；D3-A live=已执行；P1 3 探针=待执行）；S9 强化为三类+证据路径断言并新增 R8；O1 两跑计数更正 15/6+1；O7 禁词等值登记、P1-C1 已完成、重复 v6→v6b；O6 闸门记录改为 8 文件精确回退。**未宣称闭合**，待 T3 复审。
> **修订记录 v25（2026-10-20，GN-004 T3 阻断修正批）**：T3 首轮阻断（H1/H2/H3 + M1~M5）。修正：S15 新基线哈希+结构复评；R2/R6 真实判据、R7 哈希；通道 B 按 WP、§六 实质来源、S14 源表复算；闸门记录 M1；cleanup FAIL 披露 M2；C-f31-4 第三态 M3；闭合边界挂账 M4；T2/重复 v9/旧命令/§七回指 M5。**未宣称闭合**，待复审。
> **修订记录 v24（2026-10-20，W1 收口批）**：**C-f31-4 = 已归零**（`ledger/cf314_receipt_ledger.md`：Q1~Q9/T6/C02-054/D1-D3/B-00/T8/无法判定 3 共 17 行；已裁/已执行/已登记；仍待裁 0；T6-A 与 D2 已执行、D3 S2 部分通过）；**P1-C1 = 已完成**（`ledger/product_P1_summary.md` + `p1/summary/**`：216 = 64 可切 / 7 需适配 / 142 保留 / 3 不可判定；NEW 208 + REF 8；探针 3）；**C-03 通道 A 16/16 + 真实判据反证 9 + 检测器对照 1**（C-f31-4/P1-C1 并入；S10 改为本组写面边界，多支线并发写入不归因）；**D3-A 会话级自愈修复**（`EurekaAgentService.ensureSessionModel`；单测 6/6、相邻 48/48、typecheck 0；live 复验：首跑被 lease 阻断；lease 恢复后第二跑会话级 PASS（agent 行仍空））；**F4 = 仅边界**（部署包清单 + SI 计划，未部署共享面）；**支线仍未闭合**（GN-004 T3 / 执行期清理 / F4 W1-β）。仅改本支线目录。
> **修订记录 v23（2026-10-20，密钥/凭据落盘面排查 · G-SET-API 衍生）**：只读排查「密钥明文不得落盘/打印/入库」。**结论**：真实密钥落盘面 5 类 + 用户级凭据存储 1 类（P0：仓库明文 provider key 13+5 文件 / 核 DB 完整 key（`cs-sk` 17 part·12 会话；provider key 137 part·68 会话 + 33 part·12 会话）/ 核日志 14 行 / 全局 `opencode.json` 明文；P1：Cherry 启动日志 1,183 行·743 文件 / 49 个 `api-server-config-cache.json`）。**关键口径更正**：`start_dev` 只是 tee 子进程 stdout（`start_dev.py:398-400`），**生成者 = `cherry-studio-v1.9/src/main/index.ts:303-304`** 打印含 `apiKey` 的 config 对象。**全程只读、全量打码、未改产品代码**；`start_dev_dev-12.log:307` 前序已脱敏，本次不再命中（脱敏正控）。全文 = `ledger/secret_persistence_scan.md`。仅改本支线目录。
> **修订记录 v22（2026-10-19，G-SET-API MDLT 已执行）**：offset 12 实例（vite 5185/cdp 9345/api 23345，attach 共享核/桥）执行设置面板 API key MDLT（`ses_eab7b57d4ffef7hXe63t4JBwF2`，主线程拉起，逐字回填）。**结果**：器械自检 ✅ / 红先证 ✅ / **L1 store key+enabled PASS** / **L2 key-only 首轮核同步 FAIL**（no bound model；provider 写 per-instance 死文件 + shared 跳重启）/ **L3 功能 PASS 但归属=全局残留（不可归因）** / UI 绑定模型后 L2（already synced） + L3 PASS / key 覆盖 PASS。**结论：G-SET-API 确认为真缺口**（设置面板 key-only 不驱动核同步；功能靠全局残留掩盖）。**披露**：① 对生成日志 `start_dev_dev-12.log:307` 一行无关 `cs-sk-…` 就地脱敏（越授权写面，登记；根因侧 = start_dev 会把 key 打进日志，可疑密钥落盘面）；② `runtime_ports_dev-12.json` kernel=4097 vs 实际 4096（观测不一致）。实例收尾 CLEAN（三口 closed；共享 4096/8770 未动）。全文 = `ledger/d3_settings_api_mdlt.md §五` + `test_reports/f31/provider/settings_api/**`。仅改本支线目录。
> **修订记录 v23（2026-10-20，D3-A S2 运行期）**：人类裁 S2 + 授权凭据 seed → offset 12 两跑。seed 写入 / 首启消费 / 断言删除 / store provider / 核 provider+model / 端到端 V8 = **true**；**agent 自动绑定 = false**（bootstrap 早于 seed 10s，行以 `model=""` 固化；UI 绑定后 true）。安全：全程未输出凭据值；产品日志 `sk-*` 6 处就地脱敏，复扫 44 文件 = 0。共享桥 17:07–17:23 瞬时过载（673MB 日志）后自愈；共享核 owner 变更 10012（外部重启观测）。**S2 = 部分通过**；未闭合 = 自动绑定缺口（B2 修复或 MDLT 显式 UI 绑定）、runtime_ports 投影 4097 vs 实际 4096。仅改本支线目录。
>
> **修订记录 v22（2026-10-20，W1-a 静态语义层批）**：group lead = `ses_ea8248417ffef8tMSB4EaW6eY1`（三叶：P1-A2 `ses_ea8216f8fffeqIz00rT92CUDYm` / P1-B2 `ses_ea821689bffeM4MjlPSxNschJW` / D3-A `ses_ea8215ce6ffeF54sTd0QIctVA1`）；组级包 = `test_reports/f31/static_lead/package.md`。**C-03 12/12 + 反证 5/5；P1-A2/B2 216 项 = 可切 64 / 需适配 7 / 保留 142 / 不可判定 3；D3-A 推荐 S2 全局配置**。支线 C-03 整体未闭合（GN-004 T2/T3、C-f31-4 人类裁定、P1-C1、64 项可切待执行批、D3-A 运行期未验证、3 处不可判定探针、F4 部署 K 窗）。首次 f31 lead `ses_ea82c8d0effeVaJ6HSgM9Rnpee` 因 provider content filter 失败（仅 `_heads.py`），已重开。仅改本支线目录。
>
> **修订记录 v21（2026-10-19，D3 范围重定向 · 设置面板 API key MDLT）**：人类指令（逐字要点）——「工程根 `deepseekapi.md` 有可用 api key，直接用它模拟；**应 MDLT 模拟在设置面板内确认/更新 key 参数**；**设置面板配置 api 这条路径是一个真缺口，从来没有一次 MDLT 真的测试过其真实实现**」。→ **新登记真缺口 G-SET-API**（设置面板录入 key 的真实用户路径缺端到端机判证据）；D3 范围重定向为「**设置面板 API key 配置 MDLT（通道 B）**」。方案 + 锚点（`ProviderSetting.tsx:521` / 路由 `/settings/provider?id=<id>`）+ 器械自检 + 红先证 + key 不落盘纪律 = `ledger/d3_settings_api_mdlt.md`。证据落点 `test_reports/f31/provider/settings_api/**`。仅改本支线目录。
> **修订记录 v20（2026-10-19，D3-A live 前置侦测）**：**D3-A live 验证受阻（seed 源无 key）**——分离态起基线 dev（offset 0，就绪）→ `seed_instance.py --check-cdp 9333` = `total 61 / enabled 1 / **withKey 0**`；全局核配置 `~/.config/opencode/opencode.json` = `Cherry-deepseek`（**带 apiKey** + 3 models）→ 基线靠全局核配置运行（plan **H4 隐藏路径实机确认**）。⇒ A1「从父 store seed」**取不到带 key 的 provider**；需先裁 seed 的 **key 来源**（S1 元数据取自渲染层+key 取全局/钥匙串 / S2 offset 复用全局核配置〔B1/B3 产品域〕/ S3 keyless 元数据 + env key）。基线已按 §4.16 收尾清除（未起 offset 实例）。证据 = `test_reports/f31/provider/live_probe_20261019.md`。仅改本支线目录。
> **修订记录 v11（2026-10-19，GN-004 处置 + T6-A 登记）**：GN-004 对 D2 = 警示放行（必改 3 已办：静态 S1~S6 补跑〔S4 一处非 D2 归因〕/ incident 时间线更正 / 口径更正；probe 加固）；T6-A 执行完毕（删非 `.git` 内容；v1.9 完好；回退法在案）。仅改本支线目录。

---

## ① 工程过程（已完成，按顺序）

1. 读上游 S5 四锚（`s5-finalization/`：spec/topology/tasks/checklist）——定位 f31 行（覆盖备忘 18/19）、§三写面/装置/依赖/闭合判据、§十回退（不做清理）、§九接口（f23→f31）、tasks §三 f31 行（**通道 B 原判"不适用"；现行按 WP 三分类，见 §④**）。
2. 读教训 `03_S5规划优质实践记录.md`：§六「落地深化标准」（工作包级六列/冲突图/独立集/逐工作包 brief/逐次委派台账/判据双向覆盖）、§七「整体方案与 spec 层级」（判为**中层语义级**）。
3. 读方法论 `02_S5_Spec方法论建设总纲.md`：§4.6 拆点四步（从交付物反推）、§4.7 自检 A–E、§4.8 树级 F 组。
4. 读 `AGENTS.md`：§4.2 参考资产边界（cherry/核隔离）、§4.3 锚点体系、§4.5 契约变更、§4.10/§4.13 双通道、§4.15 多开纪律、§4.16 资源护栏。
5. 读 `.trae/specs/工程目录拓扑.md`（落位对账基准：模块树 12 目录 / 所有权表 / DAG / 启用表 / 生成时机 / 参考仓隔离 / 并行组）+ `s0602` skill（扫描与分级入口，禁扫描期删除）。
6. 读备忘 18/19（无用功能清点 + 文件落位审计；"宁愿请示加/开模块"）。
7. **从交付物反推** 13 工作包（Route A 落位审计 7 / Route B 无用功能清点 3 / Route C 汇总裁定 3）→ 六列矩阵 → 冲突图 E1–E10 → 最大独立集 |α|=8 → 调度设计（单点文档 append 分时 / GN-004 分批 / 脚本单点复用）→ 逐工作包 brief。
8. 落盘：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`。
9. **B1 执行（2026-10-17）**：A-00/B-00 前置 → A-01..A-06 六域落位审计 + B-01/B-02 债扫描八叶完成（task_id 见 `tasks.md §一/§四`）；单点工具 `test_reports/f31/tools/f31_tools.py`（E12）；各叶红先证两跑 + 器械自检 → `test_reports/f31/`。

## ② 交接状态（三值）

- **四锚 + note：已闭合（审计范围；2026-10-21 人类终裁）**；GN-004 T3 = 警示放行；M4 确认；P1 3 探针已执行；F4 已验证。
- **工作包**：A-00..A-06 = **已完成**；B-00..B-02 = **已完成**；C-01 = **已完成**（39 项）；C-02 = **已完成**（58 项）；**C-03 = 已闭合（审计范围）**（通道 A 16/16 + 真实判据反证 9 + 检测器对照 1；C-f31-4 归零、P1-C1 完成 216/67/7/142/0；GN-004 T3 警示放行、M4 人类确认）。
- **收口批新增**：`cf314_receipt_ledger.md`（17 行、仍待裁 0）、`product_P1_summary.md`（216/64/7/142/3）、`d3a/fix/**`（单测 6/6 + 相邻 48/48 + typecheck 0）、`f4/deploy_package.md`（计划级）。
- **未执行**：清理动作（27 项处置）；F4 共享面部署（W1-β/T2）；D3 余项（agent 行/UI 门）。
- **M4 闭合边界（需人类最终确认）**：f31 审计闭合 = **C-f31-1~8**；D3 agent 行/UI 门、F4 共享面部署、P1 64 项执行、P1 3 项探针 = **收口后残余/转交**，不并入审计闭合（spec §8.1）。
- 逐工作包/检查点状态以 `checklist.md §四/§九` 为准（**CP-f31-final 已闭合（审计范围）**）。

## ③ 做到哪了

支线 spec 已成型（工作包级）；三路结构（A 落位审计 / B 无用功能清点 / C 汇总裁定）、冲突图、独立集（8）、调度、逐工作包 brief、双通道测试计划（通道 A + 通道 B 按 WP 三分类）、判据双向覆盖**均已就位**。**B1 审计主体批已完成（2026-10-17）**：Route A 六域分册（`loc_A01..A06`）+ Route B 两扫描分册（`debt_B01/B02`）全数落盘；各叶含通道 A 断言 + 红先证两跑 + 器械自检记录（`test_reports/f31/`）；收口级复算 = `test_reports/f31/vb-common/`（RED/GREEN 两跑在案）。**C-01 完成（2026-10-18）**：`reconcile_C01.md`（39 项逐条裁定 + 呈裁题 Q1~Q9 + 无法判定补证路径；独立核验 41/41 + 断言六检查 + RED×3/GREEN，`test_reports/f31/c01/`）。**G-f31-2 回执已落账（2026-10-18）**：Q1/Q2/Q4/Q7/Q8 批准、Q5 暂缓、Q6 全保留+分发指示、**Q3/Q9 待补解释重裁**；**C-02 完成**（`cleanup_list.md`：58 项 = 39 C01 + 18 B + 1 指示；闸门分布 G1=21/G3=21/G4=14/G2=4/N-A=24；执行期待办 T1~T9）+ **Q3/Q9/C02-054 补解释材料在案**（`clarify_Q3.md` / `clarify_Q9.md` / `clarify_C02-054.md`，三件齐）。**二轮重呈裁定（2026-10-18）**：Q3 = 采纳三项建议 + 附加指示（上游技能清收另立支线，f31 登记）；Q9 = T1~T5/T7 保守档定稿、**T6 核实完成 → 切除呈裁**（2.0 路线确认，但 `cherry-studio/` 是 v1.9 的 git 宿主，直接删除会摧毁 v1.9 git 根基 → `ledger/exec_t6_cherry_route.md` 呈 A/B/C 三案）；C02-054 = **a 维持双树**（纪律成文登记）。人类另指出 **F31 视角缺口 D1**（产品级可切视角缺失 → **追加批 P1 立案**）并下达 **D2 引导切除** / **D3 MDLT provider 注入修复** 两项指令（方案档在案，执行批待放行）。**本批产出（2026-10-18）**：`exec_t6_cherry_route.md`（T6 核实 = 2.0 确认；但 `cherry-studio/` 为 v1.9 git 宿主 → **切除受阻、呈 A/B/C 三案**）、`plan_cherry_guide_cut.md`（引导 = `OnboardingPage` + `Router.tsx:79-81` 门控 → 推荐方案 b〔单文件〕；「不碍 MDLT」判据在案）、`plan_mdlt_provider_fix.md`（根因 = 新实例 userData 分置致 provider store 空 + MDLT 无 provider 前置；修复 A/B 两档）、`append_P1_product_plan.md`（**P1 立案**：缺口属实〔B 路 OUT 声明为决定性佐证〕；分批 A1/B1→A2/B2→C1）。CP-f31-2 → **已闭合**（意图项全数裁定或已呈）。**D2 执行完成（2026-10-19）**：引导门切除落地（`Router.tsx`：删两 imports/hook/早退门；post-SHA256 `8F4B86…`；D5b 守卫未触）；**LIVE RED**（旧码 fresh：onboarding/textarea=0/NO_TEXTAREA）→ **GREEN**（新码：mainUi/textarea×2/FILLED+ENTER_SENT/键仍 null）→ **核侧命中**（session `ses_eaf1c6fa1ffehrK0nVaxM48BVh`）；offset-33 实例已受控释放。**收尾新发现：共享桥 8770 DOWN**（按 §4.15 未自行重启，已上报协调）。

**W1 收口批（2026-10-20）**：① **C-f31-4 归零**（`cf314_receipt_ledger.md`：17 行；Q1~Q9/T6/C02-054/D1-D3/B-00/T8/无法判定 3 全部已裁/已执行/已登记；**仍待裁 0**；T6-A 已执行、D2 已执行、D3 S2 部分通过）；② **P1-C1 完成**（`product_P1_summary.md` + `p1/summary/**`：216 = 64/7/142/3；去重 NEW 208 + REF 8；3 探针计划）；③ **C-03** 16/16 断言 + 真实反证 9 + 检测器对照 1（原记 14/14 + 6/6，已作废；S13/S14/S15/S16 新增；S10 改为本组写面边界，多支线并发写入不归因）；④ **D3-A 修复**：`EurekaAgentService.ensureSessionModel`（会话级空绑定自愈；单测 6/6、相邻 48/48、typecheck 0）；**live 复验：首跑被 lease 阻断；lease 恢复后第二跑会话级 PASS（agent 行仍空）**；⑤ **F4 边界**：仅部署包清单 + SI 计划（`test_reports/f31/f4/deploy_package.md`），未重启共享面。

## ④ 为什么（关键决策与理由）

- **为什么判「中层语义级」**：f31 = 一条「整体方案」——**落位审计（镜头①）与无用功能清点（镜头②）同源**，对同一批对象交叉取证、整体裁定；依 §七 不得拆为多条支线 → 内部下探工作包级。
- **为什么 13 点（Route A 7 / B 3 / C 3）**：A 路按**落位域**拆（核侧/表现层/modules/public/`.trae`+`.opencode`/根级游离）——每域可独立对账、独立闭合；B 路按**扫描类**拆（intake + 冗余/重复 + 失效/入口）；C 路串行收口（汇总→清单→证据）。
- **为什么不设独立中层**：三路已天然分段，工作包簇结构弱、接口窄 → 扁平成立，建层 = 空壳层（F4）。
- **为什么独立集 = 8（非全并行）**：A-01..A-06 与 B-01/B-02 共 8 点两两可并行（只读、写面不相交）；但被排除者 A-00/B-00（前置）、C-01/C-02/C-03（收口）有**真实严格依赖**（E1–E5），故非"写面自独占⇒全并行"。
- **为什么 f31 通道 B 按 WP 三分类**：静态 A/B/C-01/C-02 不驱动 agent 行为链 → **不适用**；**D3-A live = 已执行**（会话级 PASS，agent 行残余）；**P1 3 探针 = 已执行 3/3 → 可切**（原待执行终结）。全域「不适用」与 D3-A live/P1 探针自相矛盾，已废止。
- **为什么执行期闸门（非 [V]）**：上游 topology §九/坐签规则——**审计类不单独坐签**；但清理**执行**的破坏性操作按 `ec7_action_gate` **逐项**人类选择题处置（G-f31-1），并叠 G-f31-2 意图裁定 / G-f31-3 跨支线协调 / G-f31-4 受保护资产授权。
- **为什么强调"不误删他支线在产文件"**：f31 属 W1，与 f24/f27/f30 同波，f25/f26/f28/f29 在后续——清理面可能与之相交 → E9 协调边 + 保守处理（相交面一律登记不触）。

## ⑤ 未闭合项（显式，非沉默）

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U1 | GN-004 T1 **已执行 = 警示放行**（F1 传递闭包口径已清） | 流程（**已完成**） | 记录见 §审查记录（T1） |
| U2 | 六域对账**已做**（A-01..A-06 完成） | **已完成**（叶级） | 分册在 `ledger/`；GN-004 T2 待主线程 |
| U3 | 无用功能清点**已做**（B-01/B-02 完成） | **已完成**（叶级） | 分册在 `ledger/`；GN-004 T2 待主线程 |
| U4 | 架构意图不符候选项**已在案**（A/B 分册：游离对象群/空壳/双族/生成物等） | 材料齐 | C-01 汇总裁定 →（如需）G-f31-2 |
| U5 | 根级游离对象**已逐条取证登记**（A-06 9 项偏差候补 + B-01 登记；`deepseekapi*.md` 为授权在案件〔凭证载体〕） | **已完成**（取证） | 定性/处置归 C-01/C-02（T5 禁判删） |
| U6 | `cherry-studio/`（非 v1.9）**已取证**（A-02 判定：在册·功能宿主；零 eureka 痕迹） | **已完成**（取证） | 复核归 C-01 |
| U7 | `evidence/` vs `test_reports/` **已对账**（A-06 §五 EV-01~04） | **已完成**（对账） | 归并/处置归 C-02 信息面 |
| U8 | 各支线在产写面清单**完整度未知**（跨支线协调边界原料） | 滚动 | C-02 时保守处理（相交面登记不触） |
| U9 | f23 落位/退役判定在 W1 时**是否就绪未知** | 依赖 | A-00 时核验；未就绪则相关项延后 |

> 依 rules-5 §2.4：同一未闭合项连续 2 检查点仍「当前不可判定」时，须升级 L3 请示。当前均为**首断面**，未触发。

## ⑥ 接续入口

- **第一入口**：本目录 `spec.md §十一 交接状态` + `topology.md §六 排程`（从 `B0 前置`〔A-00/B-00〕接起）。
- **若要继续**：**B2 主体已完成（2026-10-18）**；**从 G-f31-2 重呈接起**（重呈材料三件 = `clarify_Q3.md` / `clarify_Q9.md` / `clarify_C02-054.md`；重呈后裁定回流 → append 更新 `cleanup_list.md` + `reconcile_C01.md §九`）→ **C-03**（双通道 + 收口）；执行期清理动作按 `cleanup_list.md` §四 待办（逐项 G-f31-1~4）另批执行。GN-004 T2/T3 由主线程拉起。
- **二轮裁定后的接续（2026-10-18 / 更新 10-19）**：① **T6 = 已执行（T6-A，10-19）**（删非 `.git` 内容；v1.9 完好；`exec_t6_cherry_route.md §六`）② **D2 = 已完成 + GN-004 检查点审 = 警示放行（必改已办）**（Router.tsx 引导门已切；RED→GREEN+核侧命中；静态 S1~S6 补跑；`test_reports/f31/d2/**`）③ **P1-A1/B1 深审**（起批中）④ **共享桥 8770**：曾短 down（≈29s）已由外部恢复（恢复方待协调面核对；`incident_bridge_8770.md`）⑤ **D3-A 执行（起批中）**⑥ **C-03 收口**；GN-004 T2/T3 由主线程拉起。
- **收口批接续（2026-10-20）**：① **C-03** 已并入 C-f31-4/P1-C1（`c03_static_closure.md`；**16/16 + 真实反证 9 + 对照 1**；原记 14/14 + 6/6 已作废）→ **GN-004 T3 由主线程拉起**；② **P1 执行批**取 `product_P1_summary.md §三 64 项候选`（逐项 G-f31-1/2/4）；③ **D3-A 余项** = agent 行/UI 门（需 AgentService/Bootstrap 授权面）+ live 会话级已 PASS（agent 行面待授权）；④ **F4** = W1-β/T2 协同窗（`f4/deploy_package.md`）。
- **若要执行清理**：取 `C-02 cleanup_list.md` 逐项 → tasks §五 流程（快照 → G-f31-1~4 闸门 → 执行 → 复算 → 登记）。
- **若 f23 判定未就绪**：相关审计项标注"依赖 f23"并延后，不阻断 A/B 其余域。

## ⑦ 终态处理

- [ ] 未到终态。交付前（C-f31-1~8 满足）在此标注：吸收完毕 / 可删除 / 移交。

## ⑧ v2 修正记录（GN-004 T1 警示放行后 · 2026-10-15）

> 触发：GN-004 T1 = **警示放行**，其中 **F1 存在"严格字面复算口径 = HARD"边界风险**。就地修正（**只改本目录四锚 + note；不触 core；保留已达标内容**）。

| 档 | 问题 | 处置 | 落点 |
|---|---|---|---|
| **F1（须闭合）** | §四 声明"冲突边 = E1~E5（严格依赖）"，按**直接边**字面复算 `\|α\|≥9`（`{A-01..A-06, B-01, B-02, C-02}` 独立）与声明 8 矛盾 | **采用最小修法**：§四 明定"**冲突边 = 严格依赖边的传递闭包（不可同批）**"——8 成立、复算闭合；§十一 D1 自检补"前提说明" | topology §四 + §十一 |
| **F2（SOFT）** | 称"`modules/模块8_IDE协同面/` 仅 `.gitignore`"（旧观测） | **v2 实测更正**：模块8 **已填充**（`src/` + `dist/` + `package.json` + `pnpm-lock.yaml`/`tsconfig.json`/`vite.config.ts`/`vitest.config.ts` + `run_tests.py` + `AGENTS.md` + `.gitignore`）；模块7 空壳（仅 `.gitkeep`）成立 | topology §十二 + 本 note 阅读记录 |
| **F3（观察）** | C-f31-5/G-f31-3/E9 依赖"各支线在产写面清单"（当前不存在） | 记入重开条件：**执行期 C-02 前先落写面清单**，否则清理项将大片落到"不触" | topology §十三 + checklist §六 |
| **F4（观察）** | 共享装置边（对账脚本/引用扫描脚本）未入 §四 冲突图 | 补调度边 **E11/E12**（共享装置，**非串行**，防第二套实现） | topology §四 + §五 |
| **F5（观察）** | checklist 复算命令标"示例" | 注"**执行期固化**为正式命令，固化前不得作为闭合证据" | checklist §二/§三 |
| **F6（观察）** | 根级游离候选清单不全（漏 `debug-u6-question-card-lost.md`、`debug-blackbox-bringup-flash.md`） | 补录两文件；A-06 判据注"**须全枚举根级文件**" | topology §十二 + checklist §二 |
| **F7（观察·登记知悉）** | f31 声明写面 `工程目录拓扑.md` 为**只读对账**（较 S5 上游收紧） | **登记知悉，无需改**——I4 已声明只读对账；收紧方向不违背上游（上游=对账基准，非写面） | 本 note（知悉项，无动作） |

**闭合状态更新**：F1 已闭合（口径明定）；F2/F3/F4/F5/F6 已落实；F7 知悉登记。**未触 core**；四锚已达标内容（判据双向覆盖 / 台账字段 / 通道 A 设计 / 回退锚点）**全部保留**。

---

## 认知层分区

### 阅读记录（事实摘录，不做判断）
- 上游 f31（S5 topology §三）：写面=`.trae/specs/工程目录拓扑.md` 对账 + 各层无用功能；装置=—；依赖=f23；上下文=可隔离；闭合判据=落位审计报告 + s0602 清理清单；回退=不做清理。
- 上游 tasks §三 f31 行：通道 A=落位对账 + 无用功能引用扫描；**通道 B 原判"不适用"+理由**（静态审计；**现行按 WP 三分类：静态不适用 / D3-A live = 已执行 / P1 探针待执行**）。
- `工程目录拓扑.md`：模块树 **12 目录**（U0-U7 + U5' + 模块8/9/10）+ 所有权表 + DAG + 启用表 + 生成时机 + 参考仓隔离（`opencode/` 零改动 + 授权两文件；`cherry-studio-v1.9/` 本体零改动 + 授权改造清单）。
- `s0602`：扫描与分级入口；**绝对禁止在扫描阶段执行任何删除/修改/重构/归档**；三值状态；EC-3 每项须实体证据。
- 根级实测（本 spec 撰写时 → v2 更正）：游离对象候选 `1759600000000`、`dummy`、`seq_X1.log`/`seq_X1_err.log`/`seq_X2.log`/`seq_X2_err.log`、`deepseekapi.md`/`deepseekapi-oc.md`、`资本论_读书笔记.md`、`不要阅读的人类备忘.md`、`debug-u6-question-card-lost.md`/`debug-blackbox-bringup-flash.md`（**v2 补录**）；并存目录 `cherry-studio/`（非 `cherry-studio-v1.9/`）、`evidence/`、`.anchors/`、`.eureka/`、`.dbg/`、`skill_tune_env/`。`modules/模块7` 仅 `.gitkeep`（**空壳成立**）；`modules/模块8` **已填充**（`src/` + `dist/` + `package.json` + `pnpm-lock.yaml`/`tsconfig.json`/`vite.config.ts`/`vitest.config.ts` + `run_tests.py` + `AGENTS.md` + `.gitignore`）——**v2/F2 实测更正**（初版"仅 `.gitignore`"为旧观测，已过时）。

### 诊断草稿（分析判断，可修改；= EC-6 Level 1 静默记录层）
- 备忘 18（无用清点）与 19（落位审计）**同源** → 合为一条支线（Route A 落位镜头 + Route B 有用性镜头，C 路交叉裁定）。
- f31 = **静态审计类** → 规划期只出报告/清单/证据；**清理执行独立断面 + 逐项闸门**（避免"边扫边删"，对齐 s0602 §Context 与 S5 的"删除动作须登记执行期闸门"）。
- "零引用"只是**候选信号**，不是结论；`public/` 永久禁删（I3）。根级游离对象均为观测，**性质待取证**（U5）。
- f31 属 W1、与 f24/f27/f30 同波 → 清理面须与全支线写面协调（E9）。

### 审查记录（T1）
- **GN-004 T1（f31 支线 spec 组织审查）= 已执行 = 警示放行**（主线程拉起，日期 2026-10-15）；对照物 = 本支线四锚 + note。
- **主要发现/处置**：F1（须闭合，§四"冲突边 = 严格依赖边的传递闭包"口径明定 → |α|=8 复算闭合）、F2（SOFT，模块8 实测更正）、F3/F4/F5/F6（观察）+ F7（登记知悉）——**F1 已闭合、F2/F3/F4/F5/F6 已落实、F7 知悉登记**（见 §⑧）。**无遗留 HARD**。

### 终态处理
- 见 ⑦。

---

## ⑨ F4 核运行时 reload 实现记录（D3-B · 2026-10-19）

> 依据：人类 2026-10-19 授权 F4（改 `opencode` 核支持运行时配置 reload）；协同锚点 = `.trae/documents/20261019_模块0_共享核运行时reload协同.md`。本轮**不构建 exe、不部署共享核**（仅源码 + typecheck + 测试），部署另裁。

### 9.1 改动文件与关键行

| 文件 | 关键行 | 内容 |
|---|---|---|
| `opencode/packages/opencode/src/config/config.ts` | L131 / L641-647 / L679 | `Interface.reload: () => Effect<Info>`；实现 = `invalidateGlobal` + `InstanceState.invalidate(state)` + 重新读取并返回新 config |
| `opencode/packages/opencode/src/provider/provider.ts` | L1164 / L1991-1993 | `Interface.invalidate`；实现 = `InstanceState.invalidate(state)`（provider/model/sdk 缓存整体失效） |
| `opencode/packages/opencode/src/agent/agent.ts` | L80 / L369-371 | `Interface.invalidate`；实现 = `InstanceState.invalidate(state)`；`State` 改为 `Omit<Interface, "generate" \| "invalidate">` |
| `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/config.ts` | L48-59 | 新增端点声明 `POST /config/reload` |
| `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/config.ts` | L12 / L34-43 | 编排：Config.reload → Provider.invalidate → Agent.invalidate → 返回新 config |
| `opencode/packages/opencode/test/server/httpapi-config.test.ts` | L111-190 | 新增 reload 端到端测试（含红先证断言） |
| `opencode/packages/opencode/test/fake/provider.ts`、`test/fixture/config.ts` | 各 1 行 | 测试替身补齐新接口 |

### 9.2 reload 语义

- **失效的态**：① Config 进程级 global 缓存（`invalidateGlobal`，共享核读 `~/.config/opencode/opencode.json` 的入口）；② Config 实例态（`InstanceState`，下一次 `config.get()` 重新读取磁盘）；③ Provider 实例态（providers/models/sdk/vars 缓存）；④ Agent 实例态（含 `config.agent` 派生的 agent 与 permission 映射——**重新由配置派生，未改权限求值语义**）。
- **不失效的态**：Session / SessionRunState / SessionStatus / Permission / MCP / LSP / Plugin / Command / Skill / Format / ToolRegistry 等实例态——reload 只重读配置链，不做整实例处置。
- **在飞会话**：**不中断**。使用轻量 `InstanceState.invalidate`，未调用 `markInstanceForDisposal`；测试以 `server.instance.disposed` 监听器断言 reload 后实例未处置。
- **未覆盖边界（登记）**：配置中 `plugin` / `mcp` / `lsp` / `command` / `skill` / `format` 等其它 config 消费者仍缓存旧值，需实例处置或重启才生效。取舍理由：这些状态持有活动连接（MCP/LSP）或大型注册表，盲目失效会中断在飞工具链，超出 F4（provider/model/agent）最小面。若后续需全量 reload，应单项评估并补 `invalidate`。

### 9.3 端点签名

```
POST /config/reload
  query: WorkspaceRoutingQuery（与 GET /config 一致，可选 workspace 路由）
  success: ConfigV1.Info（reload 后重新读取的有效配置）
  middleware: InstanceContextMiddleware / WorkspaceRoutingMiddleware / Authorization（沿用 config group）
```

### 9.4 验证命令与结果

| 命令（均从 `opencode/packages/opencode`） | 结果 |
|---|---|
| `bun typecheck` | 通过（`tsgo --noEmit`，无输出） |
| `bun test test/server/httpapi-config.test.ts` | **3 pass / 0 fail**（新增 reload 案通过） |
| `bun test test/config/config.test.ts test/server/httpapi-provider.test.ts test/agent/agent.test.ts` | **144 pass / 1 skip / 0 fail** |

**红先证（嵌入测试的两跑制）**：改盘后、reload 前断言 `GET /config` 仍为 `before` 且 `GET /config/providers` **不含** `reload-provider-2`（证明缓存确实陈旧、判据有区分力）；reload 后同一判据翻转为 `after` / 含 `reload-provider-2`，`GET /agent` 的 `reload-agent.description` 由 `before` 变 `after`。若 reload 为 no-op，后半断言必红。

**client 生成**：`bun run generate`（`packages/client`）已执行；该生成契约源自 `@opencode-ai/protocol` 的 `makeDefaultApi`，`ConfigApi` 属服务端内部 `InstanceHttpApi`，不在生成契约内，故 `src/generated*` **无内容变化**（git 仅 CRLF 状态噪声）。未手改生成文件。

### 9.5 未决项 / 风险

1. **共享核部署未做**：本轮产物未投放到共享核 4096；需协同锚点 #5 的人类放行 + 各 attach 支线确认窗口。
2. **Cherry 触发未接**：`OpenCodeKernelManager` 在 config 变更后调用 `POST /config/reload`（协同 #2）尚未实现——本任务范围仅核侧；D3-B 端到端闭合依赖该项。
3. **并发语义**：reload 与在飞 provider 初始化的竞态未做专门压力测试；ScopedCache invalidate 会终止该目录旧缓存作用域，已读出的 model 对象仍可继续使用（无会话级 finalizer）。
4. **未全量失效 config 消费者**：见 9.2 边界；若 D3-B 之外出现「plugin/mcp/lsp 配置热更」需求，另立最小集评估。

---

## ⑩ 密钥/凭据落盘面排查（G-SET-API / D3-B 披露衍生 · 2026-10-20）

> 全文与复算命令 = `ledger/secret_persistence_scan.md`。**只读排查，未改产品代码 / 未删文件 / 未输出完整密钥。**

### 10.1 做到哪了

- 已扫：`test_reports/**/*.log`（7,883 文件 / 13.6GB）、`runtime_ports*.json`（1,506）、具名配置（230）、instances 缓存/LevelDB（121,986）、`modules/**`（338）、仓库非参考区（68,253）、核 sqlite（3 库）、核日志（230MB）、进程命令行、用户级配置。
- 已产出：`ledger/secret_persistence_scan.md`（命中清单 + 根因 + 修复建议 + 未决项 + 器械自检）。

### 10.2 为什么（关键判断）

- **已登记口径需更正**：`start_dev` 不是生成者，只是 tee（`start_dev.py:398-400`）；生成者 = Cherry `index.ts:303-304` 的 `logger.info('API server config:', config)`。
- **两类密钥分开定级**：`sk-75c8…` / `sk-gnbA…` = 外部 provider key（P0，可计费）；`cs-sk-…` = 本地 API server token（P1，仅 localhost 鉴权，但仍属密钥）。
- **`deepseekapi*.md` 是授权载体**（A-06 / 人类 2026-10-19 明示），本次只登记暴露面、不判定删除。
- **git 现状缓解**：仓库 0 commits，未进入历史；但磁盘明文仍在。

### 10.3 未闭合项

| # | 项 | 性质 | 处置入口 |
|---|---|---|---|
| S1 | 真实 provider key 明文 5 类落盘面（仓库 / DB / 核日志 / 全局配置 / 日志） | P0 | 人类裁决轮换 + sink 修复（报告 §五） |
| S2 | `cs-sk-…` 日志 1,183 行 + 49 缓存文件 | P1 | Cherry 日志/缓存脱敏 |
| S3 | 核 `permission/index.ts:74` 记录命令原文 | 需人类裁决（核基线零改动） | 报告 §四-S5 |
| S4 | 本子代理 `task_id` 无法自取 | 台账 | `tasks.md §四` 记「当前不可判定，由拉起方回填」 |

### 10.4 接续入口

1. 先读 `ledger/secret_persistence_scan.md` §一（摘要）/ §三（命中）/ §五（修复）。
2. P0-1 轮换 → P0-2/P0-3 sink 修复 → P0-4/P0-5 测试与仓库清理 → 重跑扫描作闭合证据。
3. 若需改核，先走人类裁决 + 协同（核为共享面）。

---

## ⑪ W3-G · f31 P1 67 调查（2026-11-08，S5_REPLAN_v2 W3-G）

### 11.1 做到哪了

- 逐项核验 **67 项可切候选**：核 `opencode/**` 54（K-CUT-1 43 + K-CUT-2 11）+ 渲染 `cherry-studio-v1.9/src/renderer/src/**` 13（路由 4 / 入口 5 / 组件 4）。**67/67 在盘**（无一被历史删除）。
- 四类归属：**真问题 1 / 历史残留 56 / 重复过期 2 / 需设计裁决 8**。
- 产出：`ledger/w3g_p1_67_triage.md`（67 行矩阵 + 统计 + 已修/待修/呈裁）；`ledger/second_decision_f31.md`（SD-1）；`test_reports/f31/w3g/**`（静态核验 GREEN 5/5 + RED 4/4，经 F40 适配器）。

### 11.2 为什么（关键判断）

- **「可切」≠「可删」**：eureka 运行时内核 = **编译二进制** `opencode/packages/opencode/dist/opencode-windows-x64/bin/opencode.exe`（`kernel_guardian.DEFAULT_KERNEL_BIN`），不是源码树。故 `K-CUT-1「分发不携带」` 只表示"不单独分发源码目录"，**不表示可从构建移除**（`§4.2` 核基线零改动 + K-CUT-3=0）。
- **构建输入纠正**：`build.ts` 的 `createEmbeddedWebUIBundle()` 把 `packages/app` **嵌入二进制**；`packages/opencode` 依赖 `@opencode-ai/tui` 并在 `src/cli/**` 等直接 import；`src/tool/code-mode.ts` 直接 import codemode ⇒ **A-065(app)/A-094(tui) 不可删；A-068(codemode) 不可删源码**。
- **唯一真问题 = B-091**：`CodeToolsPage` 仍暴露 claude-code 选项、`CodeToolsService.ts` 仍含安装/运行分支，与 `§4.2` claudecode 彻底铲除裁决冲突（`run()` L950 **禁止触碰**，只能在选项层/随 code 簇处置）。
- **code/openclaw 两簇 = 架构级取舍**：`§4.4` CLI spawn 歧路 + `§5.4`「核为唯一 runtime」；且多数文件未列入 `cherry-write-surface.md`（f31 无写权）⇒ 不能就地机械修复，独立呈裁 SD-1。
- **就地修复边界**：67 项均在核零改动基线 / cherry 未授权写面，f31 **无物理写权** ⇒ 对象实体修复 = 0（**不伪造已修**）；本批"就地"动作仅为**判定/文档更正 3 项**。

### 11.3 未闭合项

| # | 项 | 性质 | 处置入口 |
|---|---|---|---|
| W1 | 5 项执行批移除未执行（A-020/B-082 归 C-02；B-086/B-089/B-098 组件） | 未执行 | 执行批 + cherry 授权 + G-f31-1 快照 |
| W2 | B-091 契约残留未修 | 未执行 | SD-1 裁决（移除 code 簇）或单独移除选项 |
| W3 | code/openclaw 8 项待人类裁决 | 呈裁 | `ledger/second_decision_f31.md`（SD-1）；§4.11 |
| W4 | 分发打包形态未静态核验（承 U4） | 口径风险 | C02-058；按"源码=构建输入 / 运行时=二进制"对账 |
| W5 | `tasks.md` W3-G 台账 `task_id` 待回填 | 流程项 | 由拉起方从 task 工具结果逐字捕获 |

### 11.4 接续入口

1. 读 `ledger/w3g_p1_67_triage.md §二`（67 行）+ `§五`（3 处更正）。
2. 人类裁 `second_decision_f31.md`（SD-1：A 移除 / B 保留并 eureka 化 / C 隐藏）。
3. 执行批：A-020/B-082 → C-02；B-086/B-089/B-098 → f30/f26 组件移除；B-091 → 随 SD-1。
4. 分发打包（C02-058）时按"源码只作构建输入、运行时用二进制"对账。
5. **不宣称闭合**；接受 ≠ 闭合。

---

## ⑫ F31-A · SD-1=A 移除 code/openclaw 两簇（2026-11-08，执行叶）

### 12.1 做到哪了

- **裁决**：人类二次裁决 SD-1 = **A（移除两簇）**（`ledger/second_decision_f31.md`）。
- **改前快照**：`test_reports/f31/snapshots/20261108_code_openclaw/`（17 文件 + `SHA256_MANIFEST.json`）。
- **删除**：`pages/code/**`、`pages/openclaw/**`（含测试）；`Router.tsx` `/code`+`/openclaw` 路由/import；`Sidebar.tsx` code_tools/openclaw 入口+映射；`LaunchpadPage.tsx` 两卡片；`store/codeTools.ts` `claude-code` 选项。
- **修改**：`utils/__tests__/lazyWithReload.test.ts` Router 契约 12→10。
- **验证**：`tsgo typecheck:web` EXIT_CODE 0；入口 grep 0；两目录不存在；测试引用 0；未跑 live。

### 12.2 为什么（关键判断）

- 两簇属 Cherry 上游外部 agent 形态（外部 CLI / 第三方 gateway），与 `§4.4`（CLI spawn = 歧路）、`§4.2`（claudecode 铲除）、"核为唯一 runtime / Madoka 治理一切"冲突；人类选 A（彻底移除）。
- **不触 `CodeToolsService.run()`（L950）与 claudecode 服务本体**：任务红线；`@shared/config/constant` 的 `codeTools.claudeCode` 枚举保留（服务消费），仅移除渲染层选项。
- 写面 = F31-A 任务包逐文件列名的一次性授权；s0401 = ALLOWED。未列名 cherry 文件一律不写。

### 12.3 未闭合项（残余，另批）

| # | 项 | 性质 | 入口 |
|---|---|---|---|
| R1 | `CodeToolsService`（`run()` 禁触） | 孤儿服务 | 另批（不得改 run） |
| R2 | `OpenClawService` + IPC handlers | 孤儿主进程服务 | 另批（供应链/安全收敛） |
| R3 | `store/openclaw.ts` + `store/index.ts` reducer | 孤儿 reducer | 另批（连带 migrate） |
| R4 | `hooks/useCodeTools.ts` + `store/codeTools.ts` | 孤儿 hook/reducer | 另批判定 |
| R5 | config/sidebar、types、i18n/label、TabContainer、SidebarIconsManager、migrate 死映射/死类型 | 死配置 | 另批（各自写面授权） |
| R6 | `NavigateTool.tsx` `ROUTE_LABELS['/code'|'/openclaw']` | 导航标签（非入口） | 另批 |
| R7 | `SVGIcon.tsx` OpenClaw 图标 | R5/R6 后成孤儿 | 随 R5/R6 |
| R8 | `aiCore/AiProvider.ts` claudeCode 系统消息、`config/providers.ts` 注释 | **非 claudecode CLI** | 不处置 |

### 12.4 接续入口

1. 读 `ledger/f31_a_removal_brief.md`（删除/修改/验证/残余）+ `test_reports/f31/f31a_removal/{verify_grep.txt,verify_residual.txt,summary.json}`。
2. 残余处置（R1–R8）另立追加批，逐项过 G-f31-1/授权。
3. 若需回退：从 `test_reports/f31/snapshots/20261108_code_openclaw/` 恢复。
4. **不宣称** f31 / CP6 / P1 67 整体闭合；接受 ≠ 闭合。

---

## ⑬ F31-REM · 剩余项复算与处置（2026-11-08，执行叶）

### 13.1 做到哪了

- **四锚已读（2026-11-08 09:20 +08:00；原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`.trae/specs/f31-architecture-audit/`）+ `note.md`；另读 `ledger/w3g_p1_67_triage.md`、`ledger/second_decision_f31.md`、`ledger/f31_a_removal_brief.md`、`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md` f31 P1 67 段。
- 以 `w3g_p1_67_triage.md`（67 = 真问题 1 / 历史残留 56 / 重复过期 2 / 需设计裁决 8）+ `f31_a_removal_brief.md`（SD-1=A 已移除 code/openclaw 两簇 8 项）为基，只读复核当前盘面并复算：
  - **已消解 8**：B-011/012/016/025/037/039/056/057（路由 0、入口 0、页面目录不存在）。
  - **剩余 59** = 54 核侧 + 5 渲染侧；四类 = **真问题 1（B-091 残余）/ 历史残留 56 / 重复过期 2（A-020、B-082）/ 需架构裁决 0（原 67 内）**。
- 逐项评估「可就地机械修复」：**结论 0**（核侧触 `opencode/**`；B-082/086/089/098 触 G-f31-1 + 未列 cherry 写面 + 跨支线；B-091 触 `run()` L950 永久红线）。
- **条件升 R = 已触发**：SD-2 草案 `ledger/second_decision_f31_rem.md`（B-091 契约残余 + R1–R8 孤儿服务/死映射/preload 暴露面）。
- F40 静态两跑：GREEN 6/6 PASS（1.071s）/ RED 4/4（0.542s）；证据 `test_reports/f31/f31rem/**`。

### 13.2 为什么（关键判断）

- **为什么是 59**：B-091 只**部分消解**（`CodeToolsPage` + store `claude-code` 键已删，但 `CodeToolsService` claude 分支仍在）；A-020 复核仍在盘（`opencode/dist_backup_20260925/edit.ts.debugstub.bak`）。故 67 − 8 = 59，而非 57/58。
- **为什么已修 = 0**：剩余项四条件（明确 / 低风险 / 有写面授权 / 非破坏性）**无一同时满足**；按「拿不准是否越界 → 不修，登记」与「不伪造已修」处置。
- **为什么升 R 而不是自裁**：孤儿服务/IPC/preload 属架构/安全取舍（`§4.11`），且多数文件未在 `cherry-write-surface.md` 列名；`run()` 为永久禁触。故写 SD-2 呈裁，停止该点。

### 13.3 未闭合项（残余）

| # | 项 | 性质 | 入口 |
|---|---|---|---|
| U1 | 剩余 59 项未「关闭或人类显式接受」 | CP6 前置 | `f31_rem_brief.md §三/§五` |
| U2 | 执行批 5（A-020/B-082/B-086/B-089/B-098）未执行 | 执行态 | G-f31-1 快照 + 写面授权 + G-f31-3 |
| U3 | B-091 + R1–R8 孤儿面 | 架构/契约裁 | `second_decision_f31_rem.md`（SD-2） |
| U4 | W3-G / F31-A / F31-REM 台账 task_id | 流程 | 拉起方逐字回填 |
| U5 | `spec.md`/`topology.md` 本批未 append | 写面边界 | 本批写面仅列 ledger/tasks/note/checklist；需主线程另行授权 |

### 13.4 接续入口

1. 读 `ledger/f31_rem_brief.md`（59 总表 + 已消解 + 保留/升 R + CP6 缺口）与 `ledger/second_decision_f31_rem.md`（SD-2）。
2. 人类裁 SD-2（B 接受残余 / C 分阶段清死映射 / A 继续退役 / D 解红线彻底删）。
3. 若执行批：逐项 G-f31-1 快照 + 写面授权 + G-f31-3 协调（f30/f26/f25）。
4. **不宣称** f31 / CP6 / P1 67 整体闭合；接受 ≠ 闭合。

---

## ⑭ CP6 残余 59 项静态复核（2026-11-12，叶）

### 14.1 做到哪了

- **四锚已读（2026-11-12，逐份原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（本文件）；另读 `ledger/f31_rem_brief.md`、`ledger/second_decision_f31_rem.md`、`ledger/f31_a_removal_batch2_brief.md`、`ledger/w3g_p1_67_triage.md`、`ledger/f31_a_removal_brief.md`、`test_reports/f31/cp6_static_20261110/**`。
- 以 `f31_rem_brief.md` §3.1/3.2/3.3 的 59 行为基（54 核侧 + 5 渲染侧；1 real / 56 residue / 2 dup / 0 sd），逐项做**当前盘面**静态核验并分类：
  - **可静态关闭 53 / 需 live 0 / 需人类 5 / 已失效 1 = 59**。
  - **现盘 58**（缺 `P1-B-082`：`pages/settings/SkillsSettings/` 目录不存在；2026-11-08 W3-G=存在 → 现盘 absent，**无删除留痕**）。
  - 8 项已消解仍成立（`pages/code`、`pages/openclaw` 不存在；Router/Sidebar/Launchpad 命中 0）。
- 证据：`test_reports/f31/cp6_residual_20261112/{REPORT.md,res59.json,verify_res59.py,runs/{green,red}/**}`。

### 14.2 为什么（关键判断）

- **分类判据（四条，逐项 basis 见报告 §三）**：`void` = 对象不在盘；`human` = 处置涉删除授权/永久红线段/架构契约取舍；`live` = 判定依赖运行期行为；`static` = 终态处置可由静态证据唯一确定（保留/无动作/不可删），无 live、无新裁决待办。
- **需 live = 0 的论证**：59 项命题全部是存在性 / 静态可达性 / 通道暴露 / 构建输入 / 所有权落位——源文本即可判定，不是提示词注入驱动的行为链。**但**（横切、**不计入 59**）：2026-11-09 batch2（注销 IPC / 收窄 preload / 删 store reducer / migrate no-op）只做过 `typecheck:web`+`typecheck:node`，**未做运行期冒烟**；该项应归 **CP6 的 live 门**单列，不冲抵任何 59 项。
- **需人类 5 项**（机器面已判完，待决的是取舍/授权）：`P1-A-020`（opencode 备份目录删/留，§4.2 写权）、`P1-B-086`/`P1-B-089`/`P1-B-098`（死组件删/留，G-f31-1 + cherry 逐文件写面 + G-f31-3）、`P1-B-091`（SD-2 终裁：接受 R1 保留 / 解 `run()` 红线 / 分阶段）。
- **本批复核出的盘面事实（对分类有影响者）**：
  - batch2 后 `ipc.ts` `CodeTools_`/`OpenClaw_` = **0/0**；`preload/index.ts` `codeTools`/`openclaw` = **0/0**；`main/index.ts` 对两服务引用 = **0** ⇒ B-091 的"通道仍开"已不成立，只剩文件本体（`58474B` / `1499` 行 / `claude` cs 33 ci 44 / `async run(` 在盘，红线未触）。
  - 构建输入复核通过：`script/build.ts` `createEmbeddedWebUIBundle` 嵌入 `packages/app`（L26-30）⇒ A-065 不可删；`package.json` `@opencode-ai/tui: workspace:*` + `@opencode-ai/tui/logo` import ⇒ A-094 不可删；`src/tool/code-mode.ts` import `@opencode-ai/codemode` ⇒ A-068 不可删源码。
  - **账本口径偏差（保留旧值引文，不静默改写）**：`f31_rem_brief.md` 记 `CodeToolsService.ts`「1332 行 / claude 41 命中」；现测 1499 行 / 33（cs），字节数 58474B 与 2026-11-10 相同 ⇒ 属旧记录计数口径偏差，不影响"残余仍在"结论。
- **不伪造**：本批**已修对象实体 = 0**，产品代码改动 = 0；`P1-B-082` 的"消失"只记为 `void`（归因未留痕，属记录项，**不等于**由本批消解）。

### 14.3 未闭合项

| # | 项 | 性质 | 接续入口 |
|---|---|---|---|
| N1 | 53 项可静态关闭**尚未人类聚合接受** | CP6 G2 | `cp6_residual_20261112/REPORT.md §3.1` + `res59.json.items` |
| N2 | 5 项需人类（H1–H4 删除授权 / H5 SD-2 终裁） | 裁决/授权 | `REPORT.md §四` |
| N3 | `P1-B-082` 消失归因无留痕 | 记录项（非裁决） | 主线程确认是否记为"已消解" |
| N4 | batch2 运行期冒烟未做 | **非 59 项**，CP6 live 门 | CP6 主线程 live 批次单列 |
| N5 | 本叶 task_id | 流程项 | 由拉起方从 task 工具结果逐字回填 |

### 14.4 接续入口

1. 读 `test_reports/f31/cp6_residual_20261112/REPORT.md`（§一 结论 / §三 59 项逐项 / §四 5 项选择题 / §五 live 论证 / §六 盘面事实）。
2. 人类：① 聚合接受 53 项（G2）；② 裁 H1–H5（§四）；③ 确认 B-082 归因。
3. CP6 主线程：batch2 运行期冒烟单列 live 门（非 59 项）。
4. **不宣称** f31 / CP6 / P1 67 整体闭合；**可静态关闭 ≠ 签收**；**接受 ≠ 闭合**。


<!-- S5-GLOBAL-20261113 -->
## CP6 53 条静态候选登记（append-only，2026-11-13）

- 叶 task_id：`ses_e2ea3e143ffeMRXfPSICbPAA4m`
- 结果：**53/53 `candidate_static`**（0 needs_human / 0 invalid）；范围外 5 human + 1 void 保持原状。
- 53 项全部位于 `opencode/**` 禁写面 → 处置 = **登记无动作/保留**；技术可关 ≠ CP6 已关。
- 计数三源一致（59=53+5+1）；3 处口径/路径差异已登记不改数。
- F40 GREEN 5/5（1.076s）/ RED 4/4（0.542s）；0 写操作。
- 证据：`test_reports/s5_global_20261113/f31_cp6_static_candidates/**`；组账 `§五`。
- 三值：CP6 / f31 **未闭合**；不接受人类签收（接受 ≠ 闭合）。

<!-- S5-PARALLEL-20261113 -->
## CP6 53 条收口材料（append-only，2026-11-13）

- 叶 task_id：`ses_e2dd209afffe5eG1cJzuD1vFa2`（S5-PARALLEL E3；组 `test_reports/s5_parallel_20261113/**`）。
- 53/53 可寻址；53/53 位于 `opencode/**` 禁写面（逐路径独立核验）；处置 = `register_no_action` 53。
- 计数三源一致：59=53+5+1；54 核侧+5 渲染侧；brief 43+11=54；53=54−1；3 处口径差异已登记不改数。
- **技术可关 ≠ CP6 已关**：G1/G2 人类「关闭或显式接受」未发生；本叶**不签收、不宣称 CP6/f31 闭合**。
- `opencode/**` 写操作 0（53 对象 mtime + 递归指纹 + git status 摘要 T0→T1 无变化）。
- 人类门：A-020/B-086/B-089/B-098（保留 vs 删除）、B-091（SD-2 A/B/C/D）、B-082 void 确认、53 项 G2 聚合接受。
- 证据：`test_reports/s5_parallel_20261113/f31_closeout/**`；组账 `LEDGER.md §四`。
- 三值：CP6 / f31 **未闭合**；不接受人类签收（接受 ≠ 闭合）。

<!-- F31-CP6-CLOSEOUT-20261116 -->
## ⑮ CP6 残余收口决策包（append-only，2026-11-16，叶）

### 15.1 做到哪了

- **四锚已读（2026-11-16，逐份原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；另读 `ledger/f31_rem_brief.md`、`ledger/second_decision_f31_rem.md`、`ledger/f31_a_removal_brief.md`、`ledger/w3g_p1_67_triage.md`、`test_reports/f31/cp6_residual_20261112/{REPORT.md,res59.json}`、`test_reports/s5_global_20261113/f31_cp6_static_candidates/**`、`test_reports/s5_parallel_20261113/f31_closeout/**`。
- 以上游 59 行（res59）为基，逐项复核并产出**决策材料**（不做清理、不跑 live）：
  - **53 项登记包**：逐条 `case_id → path → 证据 → disposition=register_no_action → 理由`（判据组 BI 4 / NE 16 / BL 33）；53/53 位于 `opencode/**` 禁写面；含 G2 聚合接受模板（一次性勾选）。
  - **5 项人类选择题**：H1 `P1-A-020`（2 选项）、H2 `B-086`（2）、H3 `B-089`（2）、H4 `B-098`（2）、H5 `B-091`（SD-2 四选项 A/B/C/D）；每项含影响面/前置/风险/回退/默认建议（建议 ≠ 裁决）。
  - **`P1-B-082` void 归因**：3 选项（记 void / 记已消解 / 继续挂起；默认建议 V-1）。
  - **授权矩阵**：可立即执行 **0** / 需逐文件授权（cherry 未列名）**3** / 永久禁触（`opencode/**` + `run()` L950）**55** / void 1；合计 59。
  - **无写入取证**：53 对象 T0→T1 `changed=0`，git 摘要（root 51 行 / opencode 39 行）同一，`opencode_write_ops=0`。
  - **batch2 live 冒烟**：**未执行**（待 CP6 live 门；不冲抵 59）。
- 计数三源一致：**59 = 53 + 5 + 1**（res59 59 / brief 43+11+5 / matrix 53+5+1）；3 处旧口径差异不改数。

### 15.2 为什么（关键判断）

- **53 项只能 register_no_action**：全部落在 `opencode/**`（AGENTS §4.2 基线零改动 + spec I3 禁写）；本叶无写权，任何删除/修改都属越界。技术命题（存在性/静态可达性/通道暴露/构建输入/落位）静态即可唯一确定 ⇒ **不需 live、不需逐项裁决**，但 CP6 G1/G2 的「关闭或人类显式接受」**只能由人类完成**（技术可关 ≠ 已关）。
- **H1–H4 不进 53**：处置含删除授权（G-f31-1）+ `opencode/**` 或 cherry 未列名写面 + 跨支线协调 ⇒ 必须人类。
- **H5 单独成题**：`CodeToolsService.run()` L950 为永久红线；A/D 实质等于解红线，B 为零写面选项（SD-2 推荐，未裁）。
- **`P1-B-082` 只记 void**：对象不在盘且**无删除留痕**，不得写成「已消解」（防假消解）。
- **batch2 live 不并入 59**：它只做过 typecheck，属应用启动回归，归 CP6 live 门单列。

### 15.3 未闭合项

| # | 项 | 性质 | 接续入口 |
|---|---|---|---|
| N1 | 53 项 G2 聚合接受未发生 | CP6 签收 | `cp6_closeout_20261116/DECISION_PACKAGE.md §2.1` + `matrix.json#items` |
| N2 | H1–H5 五项未裁 | 裁决/授权 | 同 §三 |
| N3 | `P1-B-082` 归因未确认 | 记录项 | 同 §四 |
| N4 | batch2 运行期冒烟未做 | 非 59，CP6 live 门 | 同 §七 |
| N5 | 跨支线协调（f30/f26/f25）未发起 | 执行前置 | 选需授权项时另批 |
| N6 | 本叶 `task_id` | 流程项 | 由拉起方从 task 工具结果逐字回填 |

### 15.4 接续入口

1. 读 `test_reports/f31/cp6_closeout_20261116/DECISION_PACKAGE.md`（§一 结论 / §二 53 项 / §三 5 项选择题 / §四 void / §五 授权矩阵 / §六 取证 / §七 live）。
2. 人类：① G2 聚合接受 53 项；② 裁 H1–H5；③ 确认 B-082 归因。
3. CP6 主线程：batch2 运行期冒烟单列 live 门。
4. **不宣称** f31 / CP6 / P1 67 整体闭合；**可静态关闭 ≠ 签收**；**接受 ≠ 闭合**。

### 15.5 写面（实际）与墙

- 写：`test_reports/f31/cp6_closeout_20261116/**`（`DECISION_PACKAGE.md` / `matrix.json` / `no_write_verify.json` / `snapshot_t0.json` / `snapshot_t1.json` / `build_package.py` / `verify_decision_package.py` / `runs/{green,red}/**`）+ 本 `note.md` + `tasks.md`（append）。
- 未写：`opencode/**`、`cherry-studio-v1.9/**`、`modules/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`；**未删除任何文件**；未启 dev / live，未碰核/桥。
- 墙：F40 唯一入口；单案 120s / 整轮 300s（`--approved-overrun` + 委派 time_wall 引用）/ stall 30s；GREEN **PASS 9/9（1.066s）**、RED **PASS 6/6（0.545s）**；`orphans=[]`；avail ≈11357MB。

<!-- F31-CP6-D7-20261116 -->
## ⑯ D7=A 聚合接受 53 项（append-only，2026-11-16，叶）

### 16.1 做到哪了

- **四锚已读**：沿用本批 §⑮ 原文读取记录（`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note，2026-11-16 逐份原文）；本节点无新增上游输入。
- **人类裁决 D7 = A**：聚合接受 53 项 `candidate_static`（保留 / 无动作 / 不可删）。已落到 `matrix.json`：
  - 53/53 `disposition = human_accepted_no_action`；`decided_by = "human"`；`decision_ref = "2026-11-16 D7=A"`；
  - **保留原 `register_no_action` 证据字段**：`prior_disposition = "register_no_action"`、`evidence` / `evidence_refs` 不变；`options[0].key = G2_ACCEPTED`；
  - 顶层新增 `decisions[]`（D7=A：scope / semantics / state=已采纳 / `not_decided = [D8, D9]`）；`counts.human_accepted_no_action = 53`。
- **`DECISION_PACKAGE.md §2.1`**：勾选 ①，写明「**53 项已聚合接受；不构成删除授权；CP6 未闭合**」；§一/§八同步 D7=A 与 D8/D9 待裁（230 行 ≤ 250）。
- **核验器扩展**：新增 `check_d7`（53/53 状态 + `decided_by=human` + `decision_ref` 一致 + `decisions.D7.decision=A` + `not_decided` 含 D8/D9 + 无 deleted/removed/closed 处置），`check_static_surface` 改为断言 `human_accepted_no_action` 且 `prior_disposition=register_no_action` 证据保留；`check_package` 增加 D7 文本断言。
- **F40 重跑**：GREEN **PASS 10/10**（`runs/green_d7`，1.078s）；RED **PASS 9/9**（`runs/red_d7`，0.541s；新增 `d7_decided_by_not_human` / `d7_decision_ref_mismatch` / `d7_deletion_executed` 三条反事实）。
- **无写入取证**：53 对象 `changed=0`；git 摘要（root / `opencode/`）T0==T1；`opencode_write_ops=0`；`no_write_verify.json.conclusion=PASS`。本批**未删除任何文件**、**未处置 H1–H5 / B-082**。

### 16.2 为什么（关键判断）

- **D7=A 是签收动作，不是删除授权**：53 项仍在 `opencode/**` 禁写面（§4.2 基线零改动），接受只把「保留 / 无动作 / 不可删」登记为人类已接受；任何删除仍须 §4.2 授权 + G-f31-1。
- **保留 `register_no_action` 证据链**：`prior_disposition` + `evidence` 双留，避免「改状态即抹历史」；审计可回看接受前口径。
- **不处置 H1–H5 / B-082**：D8/D9 未裁；本批只落 D7，H5（SD-2）与 4 项删/留、B-082 归因均保持 `pending_*`。
- **batch2 live 仍不并入**：与 59 项无关，继续归 CP6 live 门。

### 16.3 未闭合项

| # | 项 | 性质 | 接续入口 |
|---|---|---|---|
| N1 | D8 / D9 未裁 | 裁决 | 本 note §⑮ N2（H1–H5）/ N3（B-082） |
| N2 | H1–H5（`A-020` / `B-086` / `B-089` / `B-098` / `B-091`）本批不处置 | 裁决/授权 | `DECISION_PACKAGE.md §三` |
| N3 | `P1-B-082` 归因未确认（仍 `void`） | 记录项 | `DECISION_PACKAGE.md §四` |
| N4 | batch2 运行期冒烟未做 | 非 59，CP6 live 门 | `DECISION_PACKAGE.md §七` |
| N5 | 本批 `task_id` | 流程项 | 由拉起方从 task 工具结果逐字回填 |

### 16.4 接续入口

1. 读 `matrix.json#decisions[D7]` + `#items`（53 项 `human_accepted_no_action`）。
2. 人类：裁 D8/D9（H1–H5、B-082）；CP6 主线程单列 batch2 live。
3. **不宣称** CP6 / f31 闭合；**接受 ≠ 闭合**；**聚合接受 ≠ 删除授权**。

### 16.5 写面（实际）与墙

- 写：`test_reports/f31/cp6_closeout_20261116/**`（`matrix.json` / `DECISION_PACKAGE.md` / `apply_d7.py` / `verify_decision_package.py` / `no_write_verify.json` / `snapshot_t1.json` / `runs/{green_d7,red_d7}/**`）+ 本 `note.md` + `tasks.md`（append）。
- 未写：`opencode/**`、`cherry-studio-v1.9/**`、`modules/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`；未删除任何文件；未启 dev / live；未碰核/桥。
- 墙：F40 唯一入口；单案 120s / 整轮 300s（`--approved-overrun` + 委派 time_wall）/ stall 30s；GREEN 1.078s、RED 0.541s；`orphans=[]`。

---

## ⑰ CP6 残余 H1–H5 删除 + D9 追溯（2026-11-17，执行单元 lead + 2 叶）

<!-- F31-CP6-H1H5-20261117 -->
### 17.1 做到哪了

- **四锚已读**：沿用本 note §⑮ 的原文读取记录（`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + note，2026-11-16 逐份原文）；本节点新增上游输入 = 人类裁决「**2026-11-16 H1–H5=切干净**」+ 本批任务指令（含 D9 口径）。
- **前置核（删除前）**：6/6 在盘；sha256 与预期逐一相符；真实 import 全为 0（仅注释/反向断言提及）。
  - `CodeToolsService`/`codeToolsService`：cherry `src/**` + `packages/**` 真实 import **0**（仅自身 + 自身测试 + `migrate.ts:3347` 注释）。
  - `PermissionModeDisplay` 0（`permissionModeTool.tsx:7` 注释）；`UpdateAppButton` 0（`blackboxHost.ts:330` 注释）。
  - `EurekaQuickStartButton` 0（`TabContainer.tsx:361` / `useAgents.ts:47` / `useEurekaEngage.ts:2` 注释；`madokaStatic.test.ts:38/39` 为 `not.toContain` 反向断言）。
  - `opencode/dist_backup_20260925` 目录内**仅 1 个文件**（`edit.ts.debugstub.bak`），`dist_backup_20260925` / `debugstub` 全仓 0 命中。
- **快照**：`test_reports/f31/deletions_20261116/snapshots/**`（保留相对路径）+ `manifest.json`（6/6 `snapshotted`、`mismatch=0`、复制后 sha256 复核）。
- **删除（2 叶串行，逐文件列名）**：H1 = `opencode/dist_backup_20260925/edit.ts.debugstub.bak`（删除后目录为空 → 一并删空目录）；H2–H5 = cherry 4 文件 + `__tests__/CodeToolsService.test.ts`。
  - 删除后 `Test-Path` 7/7 = False（含空目录）；`MadokaSwitch.tsx` 等邻居、`services/` 目录均在。
- **D9 追溯（`P1-B-082`）**：`git`（cwd = `cherry-studio-v1.9`，根仓**无 commit**）→ 对象在 **HEAD `da22fb7973`（v1.9.13）** 受跟踪；`git status` 为未提交删除（` D`）；`--diff-filter=D` 唯一命中 `53a3577389`（上游 renderer flatten，与 HEAD 互不为祖先）；工作区 **153 条未提交删除**，无批次归属 → 记 **`resolved_deleted_unattributed`（已删干净（归因未留痕））**。
- **验证**：
  - 残留真实引用 **0**（注释/反向断言单独列出，不计 import）。
  - `typecheck:web` = exit 0（5.585s）/ `typecheck:node` = exit 0（3.068s）；经 Python `subprocess` 调 `pnpm.cmd`，非 PowerShell 直调 node。
  - **器械自检**：`--listFiles` 真实覆盖（web 7378 files / 1729 `src/renderer` / 216 `pages/home`；node 5198 files / 551 `src/main`；删除对象均**不在** program 中）；tsgo 红先证（故意类型错误 → exit 2；修正后 → exit 0）= 判别力成立。
    - ⚠️ 陷阱留痕：PowerShell `>` 重定向写 UTF-16LE，按 UTF-8 读会得到交错 NUL → 路径匹配恒 0（**器械假红**形态）；须按 UTF-16 读或改用 Python 重定向。
  - **受影响测试**（经 F40 适配器，`renderer` project 2 文件）：**12 passed / 2 failed**，两处失败均为**前置 stale 断言**，与本次删除无关：
    - `madokaStatic.test.ts > migrate.ts 含 210 迁移且 store version=210`（`migrate.ts` 现无 `version: 210`）。
    - `permissionModeTool.tier.test.ts > 过渡与失败回滚…`（源码已为 `applyTierViaBridge(bridgeBaseURL ?? '', tierNext)`，测试仍断言旧形）。
  - **非干扰对照实验**：把 5 个 cherry 文件从快照临时恢复（sha256 逐字相符）→ 同 2 条失败**逐字相同** → 复删（哈希校验后删除）→ 7/7 absent。⇒ 失败属 `D-T5` 测试漂移，**不是本次删除造成**。
- **矩阵/文档**：`matrix.json` H1–H5 → `deleted`（`deleted_at` / `decision_ref` / `snapshot_ref`）、`P1-B-082` → `resolved_deleted_unattributed`（`trace_ref`），`counts` = 53 + 5 + 1 = 59，`prior_counts` / `prior_authorization_counts` 留原值，`decisions[]` 追加 `D8+D9`；`DECISION_PACKAGE.md` §三/§四/§五/§八 同步。

### 17.2 为什么（关键判断）

- **H5 删除 = 解红线**：`AGENTS §4.2 / §4.2.1 禁止项-1` 载明 `CodeToolsService.ts` `run()`（L950）**永久禁止触碰**；本次删除**等价于**决策包 H5 选项 D。人类 2026-11-16 裁决**直接覆盖**该条 → 记录为「人类解除」，并**不自行修订** rules/AGENTS（本叶无该写面），列为追认项。
- **不按模式删**：只删 6 个列名对象；`dist_backup_20260925/` 目录仅在其**变空**时删除（删除前已核实目录内只有 1 个列名文件）。
- **D9 不写「已消解」**：`git` 只能证明「对象曾在 v1.9.13 受跟踪、现为未提交删除」，不能证明「由哪批删除」；无批次证据即写 `resolved_deleted_unattributed`，防假消解。
- **测试失败不得写成产品红**：2 条失败经对照实验证明与删除无关，登记为 `D-T5` 测试缺陷（另批），不作为本批 FAIL。

### 17.3 未闭合项

| # | 项 | 性质 | 接续入口 |
|---|---|---|---|
| M1 | `AGENTS.md §4.2 / §4.2.1` 与 `cherry-write-surface.md` 中 `CodeToolsService.run()` 条款已成历史 | **待人类追认 + 条款修订** | 本 note §17.2；`.trae/documents/20261116_模块0_f31残余H1-H5清除.md` §2.3 |
| M2 | CP6 live 门（batch2 运行期冒烟）**未执行** | 非 59，live 门 | `DECISION_PACKAGE.md §七` |
| M3 | 2 条前置 stale 测试失败（`madokaStatic` / `permissionModeTool.tier`） | 测试缺陷 `D-T5` | 另批；本批对照实验证据 `runs/{affected_tests_r2,control_restored}/**` |
| M4 | 跨支线协商（f30/f26/f25）**未发起**（删除依据为人类直接裁决 + 0 挂载） | 执行前置（低风险：0 引用/0 挂载） | `DECISION_PACKAGE.md §八 U5` |
| M5 | 旧核验器 `verify_decision_package.py` 断言 D8/D9 前状态（已过时） | 证据脚本陈旧 | 本批 oracle = `deletions_20261116/verify_h1h5.py` |

### 17.4 接续入口

1. 读 `test_reports/f31/deletions_20261116/{manifest.json,d9_trace.json,leaf1_delete.json,leaf2_delete.json,instrument_selfcheck.json}`。
2. 人类：追认 H5 解红线（修订 `AGENTS §4.2.1` 禁止项-1 + `cherry-write-surface.md` 第 40 行条目）。
3. CP6 主线程：batch2 运行期冒烟（live 门）。
4. **不宣称** CP6 / f31 闭合：静态残余归零 ≠ live 门过 ≠ 签收。

### 17.5 写面（实际）与墙

- 写：6 个列名删除对象（删除）+ `test_reports/f31/deletions_20261116/**`（快照/清单/证据/脚本/运行证据）+ `test_reports/f31/cp6_closeout_20261116/{matrix.json,DECISION_PACKAGE.md}` + `.trae/documents/20261116_模块0_f31残余H1-H5清除.md` + 本 `note.md` / `tasks.md`（append）。
- 未写：`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`、`modules/**`、cherry/opencode 其他文件；未启 dev / live；未碰核/桥/23333。
- 副作用（如实登记）：`cherry-studio-v1.9/.tsbuildinfo/*`（typecheck 增量缓存，已被 `.gitignore:72` 忽略，非源码，`LastWriteTime` 更新）；`src/**` 40 分钟内**无**任何文件被改写。
- 墙：F40 唯一入口（受影响测试 GREEN/对照两次）；单案 120s / 整轮 300s（`--approved-overrun --approval-ref`）/ stall 30s；`rss-limit 1536`（AGENTS §4.13 重载运行器例外，`child_rss_max=1269MB`、`avail_min=10146MB`）；`orphans=[]`。
- **task_id**：H1 叶 `ses_e18f31e7bffeqYJoUy2nTIEH28`；H2–H5 叶 `ses_e18f0fd8effeWW4NaXuvyxD1BM`（由 lead 从 task 工具结果逐字捕获）。

