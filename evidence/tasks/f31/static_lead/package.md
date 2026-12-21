# f31 · 静态语义层（group lead）· 组级包 package.md

> **锚位**：`test_reports/f31/static_lead/`（证据域，组级包唯一落点）。
> **依据**：`.trae/documents/20261020_模块0_W1拓扑复核与并行调优.md` §三/§四/§八（W1-a P 通道；f31 静态语义层）。
> **写面**：本目录；未改 f31 四锚/note、modules、cherry、public、rules、AGENTS；未碰内核/启动链/共享核/桥；未启 dev；未执行 F4 部署。
> **日期**：2026-10-20。

---

## 〇、组级契约（group contract）

| 项 | 内容 |
|---|---|
| **组目标** | 在 K 窗之前完成 f31 的**静态面**：C-03 双通道收口证据、P1-A2/B2 四值判定、D3-A seed 来源方案；产出一个可被主线消费的组级包。 |
| **组内单元** | 3 叶：`p1_a2`（核侧判定）、`p1_b2`（渲染层判定）、`d3a`（seed 方案）；lead 自持 `c03`（收口）与组级包。 |
| **建层理由** | 三叶共享**一个下游消费的组级产物**（本包：统一口径 + 计数 + 未闭合项汇总），且 C-03 需要跨叶一致（判定行数/四值完整性/引用可解析）。符合 `rules-7 §十一.1` 组级语义层正类。 |
| **组级契约** | ① 四值判定每项**恰一个**，计数和 = 枚举行数；② 每行证据可解析；③ 禁词 `未归因/待定` = 0；④ 不执行清理、不启实例、不碰凭据值；⑤ 产出只落本目录。 |
| **闭合判据** | C-03 通道 A 16/16 全绿 + 真实判据反证 9 + 检测器对照 1（含 C-f31-4/P1-C1）；A2 114 行 / B2 102 行四值完整；D3-A 三案 + 唯一推荐 + 判据 + 风险。 |
| **回退点** | 不做清理（保留现状）；叶级失败回退各自枚举件（A1/B1）与 D3 方案档。 |
| **三值状态** | C-03 通道 A = **已闭合（16/16；真实判据 9/9 + 检测器 1/1）**；**C-f31-4 = 已归零（仍待裁 0）**；**P1-C1 = 已完成（216/67/7/142/0）**；P1-A2/B2 = 已完成；D3-A S2 = **部分通过**（V8 已 PASS；自动绑定会话级修复，agent 行面未闭合）；F4 = **仅边界（计划级）**；组级包 = 已闭合；**支线整体 = 未闭合**（GN-004 T3 / 执行期清理 / F4 共享面部署）。 |

---

## 一、产出清单

| 单元 | 路径 | 规模 |
|---|---|---|
| C-03 收口 | `c03/c03_static_closure.md` + `c03/assert_c03.py` + `green.txt` + `red.txt` | 15 断言 / 真实反证 7 + 对照 1 |
| P1-A2 | `p1_a2/product_A2_kernel_fitness.md` + `assert_a2.py` + `green.txt` + `red.txt` | 114 行 |
| P1-B2 | `p1_b2/product_B2_renderer_fitness.md` + `assert_b2.py` + `green.txt` + `red.txt` | 102 行 |
| D3-A 方案 | `d3a/d3a_seed_source_options.md` + `d3a_assert.py` + `green.txt` + `red.txt` | 三案 / R1~R6 / V1~V9 |
| D3-A 运行期 | `d3a/live/**`（`d3a_live_result.md` / `verify_ready.json` / `inject_v8.json` / `cleanup.json` / `secret_scan.json` / `incident_shared_bridge.md` 等） | V1~V9 实测 |
| **C-f31-4 归零** | `.trae/specs/f31-architecture-audit/ledger/cf314_receipt_ledger.md` | 17 行 / 仍待裁 0 |
| **P1-C1 汇总** | `.trae/specs/f31-architecture-audit/ledger/product_P1_summary.md` + `test_reports/f31/p1/summary/**` | 216 项 |
| **D3-A 修复** | `test_reports/f31/d3a/fix/{unit_selfheal.txt,regression_adjacent.txt,live_selfheal.json,live_selfheal_inject.json}` + `.trae/documents/20261020_模块31_D3A自动绑定修复.md` | 6/6 + 48/48 + live PASS |
| **F4 边界** | `test_reports/f31/f4/deploy_package.md` | 计划级 |
| 组级包 | `package.md`（本文件） | — |

---

## 二、C-03 结果（通道 A 16/16）

复算：`python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py green|red`

| 项 | 结果 |
|---|---|
| 断言数 | **15**（S1~S15），全部 PASS |
| 落位/结构 | 六域分册 7 件；B 路 3 件；支线锚点 7 件；C-f31 判据映射 8/8；清理清单 58 行且闸门列覆盖 100% |
| 判定完整性 | A2 114 行 / B2 102 行；每行恰一个四值；四值和 = 行数 |
| 引用扫描 | 关键产物 17/17；A2 证据 113/113；B2 证据 159/159；**未解析 0** |
| 禁词 | 本轮新产出 **0**；审计域历史存量 **1**（`d3_settings_api_mdlt.md:37` 标题，逐条等值登记，非本组写面） |
| 写面边界 | 本组 9 件声明产物全部落在授权写面；他支线并发写入（modules/public）仅登记、不归因 |
| 反证 | **真实判据 9/9**（R1 域 / R2 行数 / R4 判据 / R5 引用 / R6 计数 / R7 基准哈希 / R8 通道 B spec / R9 通道 B topology / R10 topology 行）+ **检测器正对照 1/1**（R3 禁词） |
| 通道 B | **按 WP 判定**：静态 A/B/C-01/C-02 = 不适用；D3-A live = 已执行；P1 3 探针 = 待执行（见 `c03_static_closure.md §五`） |

> 注：C-f31-4（意图裁定）与 C-f31-8（GN-004）**不在本组写面**；本组只提供机判证据，不宣称支线闭合。

---

## 三、P1-A2 / P1-B2 判定计数

### 3.1 合计（216 项 = 114 + 102）

| 四值 | 核侧 A2（114） | 渲染层 B2（102） | 合计 |
|---|---|---|---|
| 可切 | 52 | 12 | **64** |
| 需适配 | 2 | 5 | **7** |
| 保留 | 58 | 84 | **142** |
| 当前不可判定 | 2 | 1 | **3** |
| **合计** | **114** | **102** | **216** |

### 3.2 切法分布

| 核侧（114） | 数 | 渲染层（102） | 数 |
|---|---|---|---|
| K-CUT-1 分发不携带 | 42 | 路由移除 | 4 |
| K-CUT-2 接入不暴露 | 10 | 入口移除 | 5 |
| K-CUT-3 源码切除 | **0**（核基线零改动） | 组件移除 | 3 |
| K-ADAPT 需适配 | 2 | 品牌适配 | 4 |
| K-KEEP 保留 | 58 | 治理信号适配 | 1 |
| K-UNKNOWN | 2 | 组件保留 | 84 |
| — | — | 待探针 | 1 |

### 3.3 关键候选（**候选 ≠ 执行**）

- **核侧可切 52**：独立产品形态（`app/`、`desktop/`、`tui/`、`web/`、`console/`、`enterprise/`、`session-ui/`、`slack/`、`stats/`、`storybook/`）、上游文档/配图（23 项）、未接入 API 组 10（`agent/command/credential/fs/integration/location/project-copy/pty/reference/skill`）。全部为 **K-CUT-1/2**（源保留，不删核）。
- **核侧需适配 2**：`model.ts`、`provider.ts`（能力经 `/config` 注入承载，端点不暴露；与 D3 缺口交叉引用）。
- **渲染层可切 12**：`011/016/037/056/057`（code 工具链簇）、`012/025/039`（openclaw 第三方网关簇）、`082`（SkillsSettings 空壳）、`086`（PermissionModeDisplay 零挂载）、`089`（EurekaQuickStartButton 退役存根）、`091`（claude-code 选项残留）。
- **渲染层需适配 5**：`072` channels 品牌、`079` about、`085` 权限模式治理信号、`099` 隐私通知、`100` 用户面板。
- **不可判定 3**：`P1-A-068` codemode（工具行使需事件流探针）、`P1-A-075` effect-sqlite-node（驱动装载证据）、`P1-B-098` UpdateAppButton（挂载面在产变更，需 MDLT）。
- **D2 交叉**：已覆盖 2（024/095）；保留面 1（096 seed 通道）；P1 新增同类项 **0**。
- **在产面转交**：f30 **8** 行、f26 **6** 行；均未判可切。

---

## 四、D3-A 方案（seed 数据来源三案）

| 案 | 来源 | 现状事实 | 结论 |
|---|---|---|---|
| **S1 渲染层元数据** | 父实例 CDP `state.llm` 白名单 | `total 61 / enabled 1 / withKey 0` | **单独不可用**（无 key） |
| **S2 全局配置** | 共享核全局 config 的 provider 段 | 存在 provider（带 key 在场）、models 3 | **推荐** |
| **S3 环境变量** | keyless seed + 运行期 env key | 当前无 provider key env；Cherry 空 key 过滤 + 核 `provider.env` 通道未打通 | **次优备选**，需先证通道 |

**推荐 S2**，理由：① 当前唯一同时具备 provider 元数据与 key 的来源；② 复用产品既有 seed 通道（`EurekaInstanceLauncher` / `ConfigSeedService`），**零产品码**；③ 映射 `id=deepseek` 后核侧仍生成 `Cherry-deepseek`，已同步时走 `already synced`，不写共享 config；④ 爆炸半径仅限实例 userData；⑤ 失败 fail-safe（结构非法拒绝落盘 / 读后即删）。

**风险**：R1~R6（凭据落盘 / 形状漂移 / key 失效 / 写共享全局 / seed 时序 / 错实例残留）。
**判据**：V1~V9（seed 结构、路径、消费、store 计数、agent model、日志计数、核 `/config`、端到端注入、密钥卫生）。
**闸门**：人类显式授权（含凭据 seed 落盘）+ rules-6 变更档；G-f31-3 条件触发。

### 4.B 运行期验证（2026-10-20 · offset 12 / tag dev-12-d3a · 人类已授权）

| 判据 | 结果 |
|---|---|
| V1 seed 结构 | **PASS**（providers=1 / enabledWithKey=1 / models=3 / target=deepseek-flash） |
| V2 seed 路径 | **PASS**（target userData 精确路径） |
| V3 seed 消费 | **PASS**（首启后文件不存在 + 主日志「读取并删除」×1） |
| V4 store provider | **PASS**（total=1 / enabled=1 / withKey=1 / models=3） |
| V5 agent 模型 | **seed-only FAIL**（bootstrap 早于 seed 10s → `model=""`）；产品 UI 绑定后 **PASS**（`deepseek:deepseek-flash`） |
| V6 同步日志 | **PASS**（`already synced` +1；`no bound model` +0；`No syncable providers` +0） |
| V7 核侧配置 | **PASS**（实际核 4096：`Cherry-deepseek` + 3 models + 默认 model 可解析） |
| V8 端到端 | **PASS（第二跑，桥恢复后）**：核会话 model=`{id:deepseek-flash, providerID:Cherry-deepseek}` + assistant「OK」；第一跑桥故障 `fetch failed`（副本 `run1/`） |
| V9 密钥卫生 | **PASS**（目标 key 精确命中 0；`sk-*` 形态 0） |
| 收尾 | **PASS**（5185/9345/23345 closed；共享 4096/8770 LISTEN） |

**S2 总体 = 部分通过**：seed 写→消费→store→核 provider→端到端全链成立（V8 第二跑 PASS）；**会话级空绑定自愈已修复并 live 验证**（`dev-12-d3a3` 无 UI 绑定 → `self-healed` + `already synced` + assistant 非空）；**唯一未解 = agent 行仍为空 / UI 门**（需 AgentService/BuiltinAgentBootstrap 面授权修复；MDLT 可用 `bind_model.py` 替代）。
**证据**：`d3a/live/d3a_live_result.md`、`verify_ready.json`、`run2_inject_v8.json`、`cleanup.json`、`secret_scan.json`、`incident_shared_bridge.md`、`run1/**`。
**附带发现**：runtime ports 投影 kernel=4097，实际 4096（以实际 owner 为准）；共享核 owner 变更为 10012（外部重启）。

---

## 五、子 task_id（逐字）

| 叶 | subagent_type | actual task_id | 产物 |
|---|---|---|---|
| P1-A2 | `general` | `ses_ea8216f8fffeqIz00rT92CUDYm` | `p1_a2/product_A2_kernel_fitness.md` |
| P1-B2 | `general` | `ses_ea821689bffeM4MjlPSxNschJW` | `p1_b2/product_B2_renderer_fitness.md` |
| D3-A | `general` | `ses_ea8215ce6ffeF54sTd0QIctVA1` | `d3a/d3a_seed_source_options.md` |
| P1-C1 | `general` | `ses_ea5dd1f08ffeuNYUUDSrzOundS` | `ledger/product_P1_summary.md` + `test_reports/f31/p1/summary/**` |

> **台账回填（rules-7 §四/§五）**：本组写面仅限 `test_reports/f31/static_lead/**`，`tasks.md §六` 由**拉起方（主线）**按上述 `task_id` 逐字回填；本组不写四锚。ID 已在本文件逐字留存（第二落点）。

---

## 六、未闭合项（显式）

| # | 项 | 归属 |
|---|---|---|
| U1 | GN-004 T2/T3（检查点 / 交付前） | 主线拉起 |
| U2 | ~~C-f31-4 语义裁定~~ → **已归零（17 行；仍待裁 0）** | 已完成 |
| U3 | ~~P1-C1 汇总 + 去重~~ → **已完成（216/67/7/142/0；NEW 208 + REF 8）** | 已完成 |
| U4 | P1 可切候选执行（核 52 + 渲染 12） | 执行批 + G-f31-1/2/4 |
| U5 | D3-A：S2=部分通过（V8 两次 PASS）；**会话级自愈已修 + live 验证**（`dev-12-d3a3`）；**披露**：`live_selfheal_cleanup.json` verdict=FAIL 系共享桥 8770 收尾时已 closed（本组三口均 closed），非实例未清理；余项 = ① agent 行/UI 门 ② 共享桥波动 ③ UI 绑定替代 | 主线 / 授权面 |
| U10 | F4 exe 构建 + SI 验证（本批仅计划；`f4/deploy_package.md`） | W1-β/T2 |
| U11 | 共享核 lease 缺失 / 桥 8770 不可用（外部事件，本组未重启） | 主线协同 |
| U12 | 基准重钉复跑：a03 GREEN；**a04 GREEN（23/18/6；47 文件）**，2 项并发新增归因 f36/f27（04/new_schema_attribution.md；删允许项仍红）；c01 36 PASS/5 REVIEW/0 MISSING | 主线 / 归属支线确认 |
| U6 | 历史存量禁词 1 条 | 非本组写面（登记不修） |
| U7 | ~~三处「当前不可判定」探针（068/075/098）~~ → 已执行 3/3 可切（p1_probes/result.md） | 已完成 |
| U8 | F4 部署（核 reload 到共享核） | K 窗独立动作 |
| U9 | `tasks.md §六` 台账回填 | 主线 |

---

## 七、命令摘要

```powershell
python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py green   # 16 checks
python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py red     # 9 real judges + 1 detector control
python -X utf8 test_reports/f31/static_lead/p1_a2/assert_a2.py        # 114 rows
python -X utf8 test_reports/f31/static_lead/p1_b2/assert_b2.py        # 102 rows
python -X utf8 test_reports/f31/static_lead/d3a/d3a_assert.py         # 3 options / recommendation
# D3-A S2 运行期（已在 offset 12 执行；复核需重新领用实例）
python -X utf8 test_reports/f31/static_lead/d3a/live/s2_seed.py --selftest
python -X utf8 test_reports/f31/static_lead/d3a/live/verify_ready.py
python -X utf8 test_reports/f31/static_lead/d3a/live/inject_v8.py   # 桥健康时
python -X utf8 test_reports/f31/static_lead/d3a/live/cleanup.py
python -X utf8 test_reports/f31/static_lead/d3a/live/secret_scan.py
# 收口批
python -X utf8 test_reports/f31/p1/summary/assert_p1c.py  # 10/10 + RED 5/5
# C-03 已在上方（green 16 checks / red 9 real + 1 control），不重复列
```
