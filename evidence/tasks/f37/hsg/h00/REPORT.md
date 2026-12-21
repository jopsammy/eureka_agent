# H-00 · 模块13 拓扑登记 · 报告（REPORT.md）

> 归属：f37 Homura-s-gun W1 / 叶 H-00；拉起方 = GL-0。**本报告不宣称 H-00 / W1 / F37 闭合**；闭合由 GL-0 裁决 + GN-004。
> 单写面：`.trae/specs/工程目录拓扑.md`（最小编辑）+ `test_reports/f37/hsg/h00/**`。未创建/写入 `modules/模块13_*` 任何文件，未碰 `public/`、`.anchors/`、共享核/桥/b7，未跑 live，未提交 git。

---

## 一、三段交接

### (1) 工程过程

1. 读四锚（spec §九/§十一 C-HSG-18、topology §三、tasks H-00、checklist A-C0-01）+ 拓扑档全文 + AGENTS §4.1/4.2/4.5/4.16。
2. 核对实存模块目录；做改前快照（`baseline/工程目录拓扑.pre-h00.md`，sha256 `c8ead54f…f1122`，255 行）。
3. 对拓扑档做 8 处最小编辑（修订记录 v7 / §一 总数与声明 / §一 树 / §一 模块12 注 / §二 表头行数 / §二 模块13 行 / §三 DAG 注记 v7 / §四 启用行 / §五 生成时机行）。
4. 写机判脚本 `check_topology.py`（8 项断言，支持 `--file`），先做红先证（两跑制），再对真实档跑 GREEN。
5. 落证据：`topology.diff`、`green.json`、`red_first.json`、`tmp/`（RED 副本保留）。

### (2) 交接状态

- **H-00 产物 = 已就位（未闭合）**：拓扑档已登记模块13；机判 GREEN；红先证成立。
- **未闭合**：① GN-004 审查（拓扑 diff 经 GN-004，H-00 闭合判据之一）未执行 → 由 GL-0 发起；② `templates/` 写面 owner 在 f37 topology §三 表中缺行（见 §五 风险 R-1）；③ 模块12 仍仅由 §八 承载（按本任务允许的「声明」路径，未补 §一 树/§二 行 —— 本次选择声明而非复制，见 §三）。
- 三值：**H-00 = 未闭合（产物齐、GN-004 未过）**。

### (3) 最终结果

- 拓扑档：`modules/` 总数 **13 → 15**；模块13 出现在 §一/§二/§四/§五/§三注记；陈旧「13 个模块目录」句已清零；模块12 由 §八 显式声明为权威补充。
- 机判：GREEN（8/8 PASS，exit 0）；红先证：RED-1/RED-2 均 exit 1 且为 `AssertionError`，判据非恒真。
- 无代码、无 live、无迁移、无闭合声明。

---

## 二、改动清单（`.trae/specs/工程目录拓扑.md`）

改前 255 行 / 29,406 B / sha256 `c8ead54f7bb6e642b50cffb7fe4f31866b4a36878568723d2fa167550f4f1122`
改后 274 行 / 33,000 B / sha256 `15c370ac28631873056d4f619a0541e16415cdcc6d3c44b967cb051a9e688b63`
（`git diff --no-index --stat`：`1 file changed, 21 insertions(+), 2 deletions(-)`）

| # | 位置（改后行） | 动作 | 内容摘要 |
|---|---|---|---|
| 1 | L11 | 追加 | `修订记录 v7（2026-10-30）`：f37 新增 `模块13_Homura-s-gun锚点契约`；模块树 14→15；来源 = f37 spec §九 + H-00（H1 / GL-0 批准）；同时声明 §八 为模块12 权威补充 |
| 2 | L17 | 改（旧→新） | `共 **13 个模块目录**` → `共 **15 个模块目录**`；枚举补模块12/模块13；编号说明补 10/12/13 |
| 3 | L19 | 新增 | 「模块12 登记方式（最小改动，v7 起口径）」：§八 为权威补充，§一/§二 不重复登记，仍计入 15 |
| 4 | L72–L78 | 新增 | §一 树新增 `模块13_Homura-s-gun锚点契约/`（core / extractors·adapters / validators / views·signal_api / ui / tests） |
| 5 | L81 | 新增 | §一 树后注：模块12 于 §八 权威补充，计入 15 |
| 6 | L97 | 改（旧→新） | §二 表头 `行数 = 13（…模块11）` → `行数 = 14（…模块11 + 模块13）` + 模块12 见 §八 |
| 7 | L116 | 新增 | §二 新增模块13 行（6 列：模块目录 / Unit / 职责 / 可写范围 / 契约引用 / 禁止依赖方向） |
| 8 | L187 | 新增 | §三 注记 v7：出边 = 对模块0/1/2/3 公开接口的只读依赖；与 U0-U7、模块8/9/10/11/12 无反向依赖边；不写 `.anchors`/共享 b7/核/桥；执行者不写锚点 |
| 9 | L206 | 新增 | §四 启用行：`S5 / f37 W1（2026-10-30 人类批准 H1）` → 模块13 立起（先契约草案与只读迁移；实现 W1→W5 分波） |
| 10 | L229 | 新增 | §五 生成时机：`模块13 | f37 W1 立起时（2026-10-30，由 s0301 生成）` |

> 未重写任何无关段落；2 处 deletion 仅为 L17 与 L97 的整行替换（旧表述见上表「改」行，原文回溯用 `baseline/` 快照）。

### 模块12 处理选择（二选一说明）

选 **「§八 权威补充声明」**（不补 §一 树 / §二 行）：理由 = 最小改动 + §八 已含模块12 完整登记（域/所有权/依赖/契约/测试/阶段/回退），复制进 §一/§二 会形成三处双源，违背单一真相源纪律。声明落在 L19 + L81，满足 C-HSG-18 与 A-C0-01 的「有 §二 行**或** §八 权威补充声明」。

---

## 三、核对数字

| 项 | 值 | 依据 |
|---|---|---|
| 改前实存模块目录（读档时刻） | **14** | `modules/*` 中 `模块*` 前缀目录；`.pytest_cache` 不计 |
| 档内登记模块总数 | **15** | §一 L17（改后） |
| 改后复核实存模块目录 | **15** | 复跑时刻已存在 `modules/模块13_Homura-s-gun锚点契约/`（`core/` + `templates/`，目录时间 2026-10-30 07:49:38）——**由并行叶（H-04 侧）创建，非本叶写入** |
| 差 | 14→15 | 本叶只改档，不建目录；目录由并行叶落地 |

> 器械自检（文件/解析类）：`check_topology.py` 打印解析到的 `doc_total=15`、`actual_module_dirs`、命中锚点文本，非零断言即 exit 1——本次 GREEN 8/8 PASS，观测动作确实发生（`green.json`）。

---

## 四、模块13 写面映射（对 f37 topology §三）

| 模块13 子目录 | owner（f37 topology §三） | 备注 |
|---|---|---|
| `core/**`（排除 `core/fold*`、`core/scopes.yaml`） | **H-07** | notary/承诺/状态向量/令牌 |
| `core/fold*` | **H-08** | 星座折叠（唯一 owner） |
| `core/scopes.yaml` | **H-04** | scope 注册表（唯一 owner） |
| `extractors/**`、`adapters/**` | **H-06** | L0–L3 提取 + 类型适配 |
| `validators/**` | **H-02** | anchor_validate + fixture |
| `views/**`、`signal_api/**` | **H-09** | 五视图投影 + push/pull API |
| `ui/**` | **H-10** | 宝石星座 + 四视图 |
| `tests/**` | **H-11** | 通道 A/B 测试资产 |
| `templates/**`（实存） | **H-04**（tasks.md「+ 文档模板」） | **f37 topology §三 无独立行** → 风险 R-1 |

结论：8 个登记面（H-02/04/06/07/08/09/10/11）**无遗漏、无双 owner**；`templates/` 是拓扑表未列面（在其上由 tasks.md 隐含归 H-04），本叶无权改 f37 topology，登记为未闭合项交 GL-0。

---

## 五、未闭合项 / 风险

| # | 项 | 三值 | 说明 / 建议 |
|---|---|---|---|
| U-1 | GN-004 审查 | **未闭合** | H-00 闭合判据含「拓扑 diff 经 GN-004」。本叶不越级自称闭合，交 GL-0 发起；审查对象 = `topology.diff` + 本报告 |
| R-1 | `templates/` 无 §三 写面行 | **未闭合** | 实存目录 `modules/模块13.../templates/` 在 topology §三 无 owner 行；建议 GL-0 在 §三 增行 `templates/** | H-04`（或确认并入 `core/scopes.yaml` 行口径），否则「无未登记写面」在严格口径下不成立 |
| R-2 | 模块12 仍无 §一 树节点 | 已知悉 | 按本任务允许的「声明」路径处理（L19/L81 + §八）；若后续要求 §一 树可视化完整，另开最小编辑 |
| R-3 | 目录实存时间差 | 已知悉 | 读档时刻 14，复跑时刻 15（并行叶建目录）。本叶未写 `modules/模块13_*`；如审计需确认，可核 `modules/模块13.../` 内文件 mtime 与 owner 叶 |
| R-4 | 拓扑档未纳入 git | 已知悉 | `git status` = `??`（untracked），故字面 `git diff` 为空；实际改动以 `topology.diff` §2 的 `--no-index` 基线对比为准 |

---

## 六、证据索引（本目录）

| 文件 | 内容 |
|---|---|
| `REPORT.md` | 本报告（三段交接 / 改动清单 / 数字 / 写面映射 / 风险） |
| `topology.diff` | ① 字面 `git diff -- .trae/specs/工程目录拓扑.md`（空 + untracked 说明）② `git diff --no-index -U0 baseline current`（实际改动，含行号）③ stat |
| `check_topology.py` | 机判脚本（8 断言；`--file` / `--modules-dir` / `--json-out`；时间预算 20s、文件上限 4MB、无子进程/无网络） |
| `green.json` | GREEN 机判原始结果（verdict=GREEN，8/8 PASS，exit 0） |
| `red_first.py` / `red_first.json` | 红先证两跑：RED-1（删模块13 行）、RED-2（总数改回 13）均 exit 1 + `AssertionError`；GREEN exit 0 → `verdict=PASS`、`red_nonvacuous=true` |
| `baseline/工程目录拓扑.pre-h00.md` | 改前快照（可回溯旧表述） |
| `tmp/red1_no_module13_row.md`、`tmp/red2_total_13.md`、`tmp/summary.json` | RED 反事实副本 + 三次跑的关键输出摘要（保留为证据） |

复算命令：

```powershell
python D:\eureka_agent\test_reports\f37\hsg\h00\check_topology.py
python D:\eureka_agent\test_reports\f37\hsg\h00\red_first.py
```
