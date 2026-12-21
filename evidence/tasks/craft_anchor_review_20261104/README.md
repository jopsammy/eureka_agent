# 实现工艺锚点审查 · S5 审查叶（2026-11-04）

> 目标族册 = `.trae/documents/工艺锚点族/10_机器活测与对账手册.md`（唯一族实例）。
> 方案 = `.trae/documents/20261104_模块0_工艺锚点更新与剪枝方案.md`。
> 技能 = `anchor-purification`（含 `references/craft-anchor-purification.md`）；规范正本 = `.trae/rules/rules-8.md`。
> 约束：只动族册与本证据目录；未改代码 / `public/` / `.trae/rules/` / `.eureka/rules/` / `AGENTS.md`；未起 dev、未碰共享核/桥、未 git。

## 一、S1 线索（craft_audit.py）

| 跑次 | 扫描面 | 结果 |
|---|---|---|
| selftest | 夹具自检 | **16/16 PASS**（含反向守卫） |
| pre（全工程根） | 53,266 files | L1 1,851（绝大多数为 `.eureka-self-iteration` 快照与 skill 文档，非本族）；L2 7（族册 4 + 预快照副本 3）；L3 6（族册 3 + 预快照副本 3）；INFO 1（非 UTF-8） |
| post（仅族目录） | 1 file | L2 **4**（均为已裁定假阳性，见 §四）；L3 **0**（原 3 条已补失效条件） |

产物：`audit.json` / `audit.md`（pre 全量）；`audit_post_family.json` / `.md`（post 聚焦）。

> 夹具只出线索、不判。「无线索」≠「无事」；L2 的 4 条经逐条刺探后裁定为假阳性。

## 二、候选逐项判定（2026-11-03/04）

| # | 候选 | 判定 | 去向 / 理由 |
|---|---|---|---|
| 1 | 共享桥重启前校验 `submission_events.jsonl`；乱序/重复诊断与隔离 | **属本类**（绑定 SubmissionStore 序列语义；跨任务可复用；实证） | §B 追加 **F21-B-78** |
| 2 | 桥重启后验证口径（healthz / kernelChannel / 精确 PID / owner / sseClientBusy） | **属本类** | §B 追加 **F21-B-79** |
| 3 | MDLT 装置陷阱：newest-first / `step-finish:tool-calls` / aborted session / 锁残留 / 窗口化 | **部分新、部分去重** | §B 追加 **F21-B-80**；锁残留→§二·5、窗口化→F21-B-77 |
| 4 | plan-landed runtime：生产缺省线程路径 vs dev/renderer 环；GN-004 skill 加载观测 | **属本类** | §B 追加 **F21-B-81** |
| 5 | main-action 归因 record 逐层样本构造（f34 T3-4） | **属本类** | §B 追加 **F21-B-82** |
| 6 | CDP Fetch 抓幂等请求头 + URL 改写（f28 C6） | **属本类** | §B 追加 **F21-B-83** |
| 7 | f34 红队式强制打断测试设计 | **不入册（仅计划，无执行证据）** | 候选登记于方案「候选状态登记」；rules-8 仅实证准入 |
| 8 | f28 回退演练非自指判据 | **属本类** | §B 追加 **F21-B-84** |
| 9 | f26 C9「库函数无生产调用方 = 假闭合」 | **不入册（范式层）** | 已由 `demand-first-review` skill 承载 |
| 10 | 「React 19 受控输入不被驱动」失效面 | **失效未标** | 就地口径更正（旧表述全文引文保留） |
| 11 | 「9333 硬编码、无 env、多实例结构性串行」 | **失效** | 移入册内归档区 A-01（原文逐字节） |
| 12 | L2/L3 线索 | 3 真缺口 + 3 假阳性 | B-2 漂移注+失效条件；F18-B-4/B-5 失效条件；B-36/B-50/B-77 假阳性/相对路径注 |

## 三、剪枝结论

| 对象 | 动作 | 依据 |
|---|---|---|
| `§一` 9333 硬编码条 | 移册内归档区 A-01；原位留指针 | E59（2026-10-02）已 env 化；原条失效条件已触发 |
| `§二·5` React 19 受控输入失效面 | 就地口径更正；旧表述全文引文保留；保留 isSendDisabled 锁 | 2026-11-03/04 多支线实测成功（f25/f28/f37） |
| `F21-B-2` | 加“口径漂移注”+ 失效条件 | monaco 深路径与行号已漂移（现 `languages/definitions/markdown/*`，174-186） |
| `F18-B-4` / `F18-B-5` | 补失效条件 | craft_audit L3 真缺口 |
| 其余条目 | **无需更新**（见 §六） | 逐项理由 |

## 四、L2 假阳性刺探记录

| 条目 | 夹具指认 | 刺探结论 |
|---|---|---|
| F21-B-2 | `monaco-editor/esm/vs/basic-languages/markdown/markdown.js` 不可达 | **假阳性**：该串是条目正文示例，不是证据指针；真实证据 `test_reports/f21/e1/research_report.md` 与 `electron.vite.config.ts` 均存在（Test-Path=True）。已加漂移注 |
| F21-B-36 | `probeDual.d.ts` 不可达 | **假阳性**：正文中的探针产物名；真实证据 `.trae/documents/20261006_模块8_多终端标签页与invocation契约.md` + `test_reports/f21/closeout_prep/summary.md` 存在 |
| F21-B-50 | `t6a_spawn_400.json` 不可达 | **假阳性**：条目已自注“文档原名 `t6a_spawn_400.json`，磁盘实为 `t6a_spawn.json`”；`t6a_spawn.json` 存在（Test-Path=True） |
| F21-B-77 | `out/check_main*.json` / `check_child*.json` 不可达 | **假阳性（相对路径）**：相对 `test_reports/f21/r15/m3/` 全部存在；已加相对路径注 |

## 五、拆分评估

- **结论：本轮不拆分。**
- 理由：① 全部条目同属「机器活测与对账」单域；② 已有 `(c)/(e)` 渐进式索引；③ 拆分须改 AGENTS 路由，本轮写面禁止；④ 前五批同结论，无第二域主题。
- 再拆预案（备案，未执行）：出现第二域主题或单册 >~300KB 时，按 `10`（索引+核心）/`11`（通道 A）/`12`（通道 B+渲染）/`13`（对账+共享面运维）四分册；`10` 保留标题级索引与一跳路径，**AGENTS 仍只指向 10、无需改动**（GN-004 §五 校正）。当前 post 280,920 B，已接近预案线，登记为下批前置。

## 六、「无需更新」项及理由（SKIP 登记）

| 项 | 理由 |
|---|---|
| F21-B-68 桥容量 / backlog / 计数器 | 当前 `u0_capacity_params.py` 与 `u0_http_bridge.py` 仍在位；本篇仅新增重启验收（B-79），不重复容量口径 |
| F21-B-66/B-70 offset 与核口漂移 | 运行期权威仍是 `runtime_ports*.json`；本轮 POST 复核未见机制变化 |
| F21-B-71/B-46/B-63 无窗/看护 | 纪律与看护闸仍适用；本轮无新反例 |
| F21-B-72 注入配方硬化 | 失焦节流前提仍在；本轮 f25 K6 使用其配方（setter+input+回读）成功，无失效 |
| F21-B-77 MDLT-RC | 判据与常量仍适用；仅补相对路径注，不改正文 |
| F21-B-2 手法原则 | 仅示例/行号漂移，原则仍成立（精确键 alias 置前） |
| F21-B-36 / F21-B-50 | 证据指针可达（§四），不改 |
| 其余 §B-增补2~13 | 未发现依赖条件变化（端口/路径/桥架构/装置）；不逐一改动（改动风险 > 收益） |

## 七、零丢失对账

| 项 | pre | post |
|---|---|---|
| 字节 | 262,487 | 280,920 |
| 字符 | 145,396 | 156,448 |
| 行数（`splitlines()`） | 1491 | 1572 |
| SHA256 | `72BF7FFCBBBA0818CD30F292DEA138D2D1343E40BB290977ACEB42374A5DA2BD` | `9BFDD97B094B00BC61261C3F7C89489BBF996FD2A4EC00FE9C303460FE608870` |

- `zero_loss_check.py` 输出：`ARCHIVED_EXACT_PRESENT=True`（A-01 原文逐字节）；`REACT_OLD_BODY_EXACT_PRESENT=True`（旧表述全文引文）。
- 改前快照：`pre_snapshot/10_机器活测与对账手册.md`（SHA256 与 pre 一致）。
- 关键串命中：`submission_events.jsonl` 2、`kernelChannel` 5、`Fetch.requestPaused` 2、`newest-first` 5、`step-finish:tool-calls` 4、`evidence_faces` 1、`rollback_drill2.py` 1、`X-Eureka-Idempotency-Key` 1（均在新条目内）。
- 路由：`AGENTS.md` 入口未改，仍指向本册；册内 `(c)/(e)` 索引已含 §B-增补14。
- 审计副本噪声：`pre_snapshot/` 与 `test_reports/f21/r18/craft/pre_snapshot/` 为**改前副本**，保留旧 L2/L3 线索属预期，不计入 post 线索；post 审计只扫族目录（L2=4 全假阳性 / L3=0）。

## 八、GN-004 独立审查

- 真拉 `subagent_type='GN-004'`（`task_id = ses_e5c51fc9cffeXKzzPx27gWhEic`）；审查范围 = 方案 + 族册 diff 说明 + 本目录。
- 首轮结论：**警示放行（CAUTION-PASS）**，含 1 项 SOFT_BLOCK（SB-B：F21-B-81 判据与 r8 证据矛盾）+ 2 项交付前必修（B-84 漏 C8 限定；方案/header 状态与结果未回填）。完整报告 = `gn004_result.md`。
- 修正：① B-81 改为「加载级 = SKILL.md（1/1）；full_instrument = 三件；r8 实测 skill_loaded=true / full_instrument=false」；② B-84 追加「C8 回退判据未达成 / 渲染层全量回退未演示」限定；③ 方案状态/步骤/结果与族册 header 已回填；④ 补 §C 候选登记 ×2、B-80 deadline 口径注、B-36 基准目录注。
- 复审：`gn004_recheck.md`（聚焦 SB-B + 必修项）→ 记录层终核 **通过（PASS）**。终核独立复算：280,920 B / 156,448 chars / `splitlines()` 1572 / SHA256 `9BFDD97B094B00BC61261C3F7C89489BBF996FD2A4EC00FE9C303460FE608870`；`1573` 与旧 SHA `8B72EB4E` 零残留；无悬空指针、无实质自相矛盾。

## 九、观察项（非阻断 · 留待下批）

1. `test_reports/f25/runtime_20261104/README.md` L92 的「读取 SKILL.md + 判据执行卡 + 探针协议卡」与 r8 JSON（`full_instrument=false`）不一致；该文件为外部证据档，本批未改（不在写面），已在 B-81 内以 r8 JSON 为准并留口径注。
2. `test_reports/f21/closeout_prep/summary.md` 与 `r4seed_report.md` 等相对路径已在 B-36 补注；其余旧条目若后续审计再报，按同法补基准目录。
3. B-79「精确 PID/不按名」与 AGENTS §4.15 同源、B-80「deadline」与 §4.16 同源；族册已注明「只记桥/装置增量，规则层以 AGENTS 为准」。
4. 拆分：post ≈280.9KB，距 300KB 预案线约 19KB；建议下批执行四分册（最小路径见 `gn004_result.md §五`）。
