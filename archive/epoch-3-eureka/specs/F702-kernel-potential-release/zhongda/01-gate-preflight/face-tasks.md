# 面-A · 门与预置面 · face-tasks（执行面，派生）

> **派生**：派生自 F702 v2.2 tasks §9.1（B0/B1）/ §9.4（外层台账）/ §9.5（迭代模板）/ §9.3（RF-pre）。

## 一、面内批次

| 批 | 成员 | [P] | 装置 | 门关系 |
|---|---|---|---|---|
| **A-B1 门** | 0-01 → 0-02 | 串行 | 共享实例 | 即门 |
| **A-B2 预置** | 1-01 / 1-02 / 1-04 / 1-05 | **面内 P-EF-1** | STATIC/DEV-CLEAN | 不等门 |
| **A-B2b 红队** | 1-03 | 单列（待 1-02 后） | STATIC | 不等门（1-02 后） |
| **A-B3 门前产品例外** | C4a / F3 | [P] | ISO-KB / DEV-SI | 门前提早跑（V9） |

## 二、[P] 组与合法性

- **面内 P-EF-1**：1-01（build）/ 1-02（harness）/ 1-04（findings）/ 1-05（docs）——写面互不相同、无组内严格依赖；**门前均不触产品族**（M4：1-01 门前仅 a/c/e+骨架；b/d 门后）→ 与核心 12 点亦不相交。**1-03（red）依赖 1-02（harness）→ 不并入 P-EF-1，单列于 1-02 之后（A-B2b）。**
- **门前产品例外**：C4a（capacity 单文件，V9 已裁门前提早跑）∥ F3（无产品写面，DEV-SI）。写面互斥。

## 三、三值状态（点级）

| 点 | 点级三值 | 动作态（2026-11-25 对齐） |
|---|---|---|
| 0-01 | **`已闭合`**（program-level，人类 2026-11-25 签收） | `已完成` |
| 0-02 | **`已闭合`**（F701-a 17/17 形式校验） | `已完成` |
| 1-01（门前 a/c/e） | `未闭合` | `a`= 真产物 + 可复现 PASS(结构口径) + 规范门红（他线）；`c`= 运行时冻结 PASS、SSE 待核；`e`= **accepted residual**（OSS 免费签名，发行期） |
| 1-01b / 1-01d | `未闭合` | `未开始`（门后，非面-A 范围） |
| 1-02 / 1-03 / 1-04 | `未闭合` | `已完成 authoring`（36/36 fixtures、50 条红队 36/36、18 队列+8 探针）；live 腿未跑 |
| 1-05 | `未闭合` | `材料齐`（38 待裁 / 114 选项，待人类） |
| C4a | **`已闭合`**（含 residual：真核饱和时点） | `已完成` |
| F3 | **`已闭合`** | `已完成`（6/6 可见） |

> 动作态 ≠ 闭合态；`BLOCKED(execution_gate)` 不得写成 PASS。

## 四、逐次委派台账（actual agent id 由拉起方回填，禁填状态）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| 0-01 | A-B1 | general | R15 收口 | `test_reports/r15/**` | 停在门 | `ses_df22fee36ffe4gNMAcYUD67N6f` | `已完成（program-level 收口记录，待人类签收）` |
| 0-02 | A-B1 | general | F701-a 形式校验 | 校验记录 | 停在门 | `ses_df23042f2ffeYTv4XgZNbKKMDy` | `已完成（INV-GATE-2 = 已闭合 17/17）` |
| 1-01a..h | A-B2/P-EF-1 | general | PKG 8 子点（门前 a/c/e） | `test_reports/f702/pkg/**` | 门后发行 | `ses_df2303179ffecm5ZyT53mdgtI6` | `进行中（1-01a 真产物+可复现 PASS(结构口径)；c/e BLOCKED；b/d/f/g/h 未执行）` |
| 1-02 | A-B2/P-EF-1 | general | 夹具脚本预建 | `_harness/**`+fixtures | 阻塞 live | `ses_df2302092ffesrJWgQw6bFveXR`（中层）/ 子 `ses_df22c8534ffe7qS6Q18vaHjhdC`、`ses_ded613901ffeZVQFjuOpOHezzF` | `已完成（36/36 点 fixture 铺满）` |
| 1-03 | A-B2/P-EF-1 | general | 红队用例集 | `test_reports/f702/red/**` | 降级手测 | `ses_df22c7035ffeVj2C4TKclOTUde`、`ses_ded610ec1ffewvXBHVgh8mj4eC` | `已完成（50 条覆盖 36/36 点）` |
| 1-04 | A-B2/P-EF-1 | general | 冒点前置清扫 | findings/queue | 仅队列 | `ses_df2301439ffe74z56vEQdKNqqC`、`ses_ded60e054ffeHNWETi8La0H58q` | `已完成（18 队列 + 8 转探针）` |
| 1-05 | A-B2/P-EF-1 | general | 人类门决策包 | `05_hgate/**` | 裁决仍人类 | `ses_df23003c9ffeZCFttapyjnFy3S` | `已完成（38 待裁 / 114 选项，待验收）` |
| C4a | A-B3 | general | 容量参数（门前提早跑） | `test_reports/f702/c/c4a/**` | 放宽预算 | `ses_df2287130ffeFsw9UsmSm9BNBP` | `已完成（四优先级 PASS；待门/lead 吸收）` |
| F3 | A-B3 | general | S0 对照 | `test_reports/f702/f/f3/**` | 仅记录 | `ses_dee99f0e2ffewT7X64AqW79B0Y` | `已完成（6/6 可见；仅 OFF 臂）` |

> 链式：若某支线再分拆子节点，每级 `task_id` 由其拉起方捕获并逐字上交，沿拉起链登记。

## 五、微断面台账（仅 F3 轻迭代）

| 轮 | 预注册版本 | 实施 | 反馈证据 | 判定∈{达/未达/改预注册/预算耗尽} |
|---|---|---|---|---|
| F3-r1 | （待执行期填） | （对照样本采集） | （对照表） | （待判定） |

> 预算：F3 只作对照不判缺陷；样本按装置窗；达「对照组齐」或预算耗尽即停。

## 六、三段交接（强制）

- **(1) 工程过程**：派生自 tasks §9.1/9.3/9.4/9.5。
- **(2) 交接状态**：`未闭合`（**门已 OPEN 2026-11-25**；0-01/0-02/C4a/F3 已闭合；1-01a/c 部分达、1-01e accepted residual、1-02/1-03/1-04 authoring 完成、1-05 待裁）。
- **(3) 最终结果**：批次 + [P] 合法性 + 三值 + 台账 + F3 微断面模板在案。

## 七、变更区（append-only）

> v0（2026-11-24）：派生首版。
>
> **v1（2026-11-24，Wave A-1 执行留痕）**：
> 1. **人类裁决（2026-11-24）**：①本轮范围 = **B（门前全速 + 授予面-A R15 逐文件写权）**；②「启动面-A」按 **F702 v2.2 人类终审通过** 处置（CP0b 的 `[V]` 部分）。留痕指针 = 本会话人类答复；Homura 固定提交 `F702-A-v2.2-human-final-review-20261124` 首次 = `BLOCKED(governance_unreachable)`，待重试。
> 2. **R15 授予写面（逐文件，不泛化）**：`EurekaAgentService.ts` mirror `3970-4200` + stop 确认/120ms 缓存邻域（≈8850）；`ChildSessionCoordinator.ts` poll `233-252`；`__tests__/EurekaAgentService.w2BusyPush.test.ts`；`cherry-write-surface.md` 新增 R15 行（append-only）；`test_reports/f702/r15/**`。
> 3. **Wave A-1 六支线**：0-01（R15）停手返闸门包；0-02 `INV-GATE-2=已闭合(17/17)`；1-01a/c/e 骨架 + 3×BLOCKED；1-02→1-03 authoring（36 manifest/probe、34 红队用例）；1-04 队列 18 条；1-05 决策包 38/114。
> 4. **未变**：门仍 `未过`（INV-GATE-1/3 未闭合）；面-B/C/D/E 仍 `BLOCKED`；各工作点三值仍 `未闭合`（动作态 ≠ 闭合态）。
>
> **v2（2026-11-24，Wave A-2 裁决留痕）**：
> 1. **人类裁决 ①**：**维持原门**（门 = R15 收口 + F701-a 形式校验，不改 v2.2 定义）+ **R15 性能全做路线**：`Q-A=A`（`session.idle` 只当唤醒、不作证据）+ `Q-B=A`（F1+F2+F3 全做）+ `Q-C=A`（四臂消融→定位 T3→修→R16）。
> 2. **人类裁决 ②**：**PKG 授权一轮超墙 build window**（>300s，仅限本轮，跑前授权已取得）+ **签名证书后续提供**（1-01e 维持 `BLOCKED(cert_human_external)`，仅准备证书到位后的一键校验）。
> 3. **GN-004 Wave A-1 观察**：`CAUTION-PASS / HARD 0 / SOFT_BLOCK 0`，4 观察项已采纳（字段路径 `red_first.red.expect`；R15 停手措辞应区分「产品实现不可推进」与「A-4 机测可排期」）。
> 4. **外部门状态**：Homura 固定通道两次 `BLOCKED(governance_unreachable)`，CP0b 的「固定」未完成（终审 `[V]` 已留痕）。
>
> **v3（2026-11-24，Wave A-2 结果 + leader 两处裁定）**：
> 1. **R15（round2）**：预注册 `已闭合`（`prereg` 15:46 < 首采样 15:47 UTC，G1 门成立）；F1+F2 实现并 RED→GREEN，回归 7 files / 59 tests PASS；**四臂消融 / A-1 机测 / A-2·A-3 复测 / R16 均 `BLOCKED`（等窗口）**。**待裁**：①main vitest `--rss-limit-mb 2048` 器械例外追认（瞬态 1247MB、avail≈17GB）；②**N1 负向契约（首拍零 fresh）与 F1 默认开启互斥**——不改 N1 则 A-3 结构上不可达。
> 2. **PKG（build01）**：1-01a 真产物已出（`out/` 3001 文件 114.9MB；`dist/win-unpacked/` 267 文件 764.0MB；`Eureka Agent.exe` sha `d6b7a237…`；`app.asar` sha `9f5748f2…`），`electron-builder --dir -c.npmRebuild=false` rc=0 / 158.7s / RSS 913MB；**规范门 `npm run build:unpack` FAILED**（`typecheck:web` 模块12 `ClusterTreeNode.tsx:41 TS6133`）。可复现性 = `PENDING(second_build_authorization)`。
> 3. **leader 裁定 ①（openapi 重生成关闭）**：`generate:openapi` 重写的 `cherry-studio-v1.9/src/main/apiServer/generated/openapi-spec.json` 与既有副本 `test_reports/f21/live/b2fix/sandbox/openapi-spec.json` sha256 **逐字节一致**（`4EFD52F4…`，90317B）⇒ **无内容漂移**，不回滚，登记关闭（仅 mtime 变更）。
> 4. **leader 裁定 ②（TS6133 归因）**：`modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx` mtime `2026-11-18 12:31`、`:41` 导入 `canTerminateLifecycle` 未使用 ⇒ **pre-existing、非本轮引入**；归属模块12 owner（W1-β/f27 线），按 §4.15 走协同，不在面-A 写面。
>
> **v4（2026-11-25，门记录与 R15 收口主张）**：
> 1. **R15**：A-1 送达 **24/24**（`truth.terminal` + live frame）、A-2 **24/24**（`fresh-confirm ∧ result=false` + 红先证两跑）、A-3 **p50 31.0 / p95 57.35 / max 60.0**（strict6 n=24）、R16 **4×exactly 6 = 24 + 风暴臂 n=6 + HTML + seq/attr 分写**。→ `test_reports/f702/r15/CLOSURE_RECORD.md`（**program-level 候选，待人类签收**）。
> 2. **两次 GN-004 SOFT_BLOCK 均已整改并复验**：①`≤6` 子门（inst1 实 16 例）→ 如实更正 + strict6 重跑；②A-2 `fallback=0` 断言 → 撤销 + 改口径 + 补红先证。
> 3. **残差 R-1..R-5 显式登记**：run 级 live 复用 `UNDECIDABLE`（`run_start_seq` 恒 0）、MDLT 正式凭据缺口（`gate=off`）、`seq` 全 null、userData 共享（clean = kernel 会话面）、A-3 窄口径。
> 4. **门记录**：`test_reports/f702/gate/GATE_RECORD.md`——INV-GATE-1（program-level 收口记录）/ INV-GATE-2（17/17）/ INV-GATE-3（C4a）三判据结构性齐备，**正式开门待人类签收**。
> 5. **跨支线纪律事件（如实）**：R15 支线在 round5 清理时误 kill 一个 `u0_bridge_standalone --port 24815`（归属未确认）；已整改为**白名单 PID + 前后快照**，后续各轮复验 `8772(6184)/23333/23336/8770/4096` 零触碰。登记为纪律偏离。
>
> **v5（2026-11-25，门开 + 锚点固定 + 预置补齐）**：
> 1. **人类 2026-11-25 签收 R15 program-level 收口** → INV-GATE-1 成立 → **执行门 = OPEN**（`test_reports/f702/gate/GATE_RECORD.md`）。
> 2. **锚点固定 v2.2 / gen2**：`.eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json`（6/6 sha 字节一致、`execution_gate.passed=true`、`anchor_validate` rc=0、仅 `AH-MISSING`×6 warn / block=0）。**执行方式**：人类授权「homura 授权，直接做」；治理通道 4 次 `BLOCKED(governance_unreachable)`，授权依据已写入 FIXED.json `authorization` 块。
> 3. **1-01c 运行时冻结 PASS**：embeddable CPython 3.13.5 + `pip --target` cp313 wheels；payload 598 文件 / 40,948,085 B；**无系统 python 下 `/healthz` 200**（`python_on_path=false`）；SSE `BLOCKED(kernel_absent)`（核未运行，属 1-01b/1-01g 域）。**1-01c 总判 = `未闭合`**（SSE 绿侧 + 干净机未做）。
> 4. **1-01e** 维持 `BLOCKED(cert_human_external)`；已产人类三项清单（C1 证书路径 / C2+C3 密钥容器与 CSP / C5 授权口径）与实跑结果（`ready=False, missing=[C1,C2,C3]`）。
> 5. **1-02 fixtures 36/36 点铺满**（prompt_sets + assertion_templates + manifest 接线）；**1-03 红队 50 条覆盖 36/36 点**（旧 34 条逐字保序）；**1-04 8 条转探针骨架**（10 条留队列）。三件仍 `未闭合`（authoring only，live 未跑）。
> 6. **模块12 TS6133 协同通告已发**：`test_reports/f702/pkg/20261125T_faceA_101c/COORDINATION_notice_module12_ts6133.md`（请求 owner 清理未使用导入；不代写、不越界）。
>
> **v6（2026-11-25，1-01e 定论 + E1 公共面落盘）**：
> 1. **1-01e 签名 = accepted residual（人类裁定）**：工程计划**完全开源上传 GitHub**，故签名改走**开源免费通道**（SignPath Foundation / Certum OSS，CI 内签名、私钥在对方 HSM），**不在开发期采购证书**。1-01e 保持 `BLOCKED(cert_human_external)` → 改记 `accepted residual（发行期 4-02 处理）`；不宣称技术全绿。
> 2. **开源前置三提醒（已呈人类）**：①排除第三方参考资产（`opencode/`、`cherry-studio-v1.9/`、`vscode/` 不得随项目公开）；②密钥扫描 + **DeepSeek key 轮换**（current-note D1 记录曾泄露）；③选用 OSI 许可证（建议 Apache-2.0）。本仓 `V=0`（无 commit）⇒ 可建干净公开仓库，无历史泄露。
> 3. **E1 公共契约面已由 Geass 落盘**（人类 2026-11-25 直接授权；治理通道不可达）：`public/schema/prokaryon/event_envelope.schema.json` **1.1.0（MINOR）** + 族/根 CHANGELOG + 变更档 `.trae/documents/20261125_模块0_F702E1契约delta解钉.md`；红先证两跑（RED 3 例 REJECT / GREEN 7 例 PASS + 4 例非法 REJECT）。**发现**：该公共 schema 此前从未物理落盘（仅模块内提案），本批按「基线同批落盘 + 1.1.0 MINOR」处理并已在 CHANGELOG 声明。
> 4. **E1 下游同步清单 16 项（S1–S16）**交面-B 执行者（`contracts/architecture_contract@1.json`、`session/test_a1_model.py`、`session/execution.py`、`readmodel/projector.py`、`u0_http_bridge.py`、`EurekaAgentService.ts`、compat 提案等）；**Geass 未越界代写**。
