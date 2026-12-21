# 开放项清单（OPEN_ITEMS）

> 组级包：`f37/hsg/three_lens` ｜ 生成：T4（scribe）｜ 2026-11-20 由文档整合叶增补「关系回归修复」项｜ 配套：[HUMAN_REVIEW.md](HUMAN_REVIEW.md)
> 说明：本清单只登记**未闭合项与残差**，不代表人类裁决结论；「是否阻断人类签收」为建议判断，最终由人类定。
> 状态口径：`open` 未处理 / `deferred` 已登记延后 / `fixed` 已修复（附独立复核）。

| ID | 事项 | 证据 | 影响 | 建议 owner | 状态 | 是否阻断人类签收 |
|---|---|---|---|---|---|---|
| **OI-1** | 历史死代码仍含旧 `active` 词（非发布链，未加载）：`ui/src/state.js`(1)、`ui/src/scene.js`(1)、`ui/src/dom.js`(6)、`ui/dist/index.js`(21)+3 个 `.d.ts`、`ui/react/**`(10 文件)、`ui/h14_snapshot.py`(8)、`ui/live_snapshot.py`(28)。 | T3 [REPORT.md](VERIFY/REPORT.md) §六；本节点实测 grep（`\bactive\b` / `活跃`）；`ui/index.html` 已重定向到 `constellation.html` | 新快照与发布链干净，但仓库仍存旧词，易被误读为语义复活；清理前需与清理任务区分「发布链 / 死代码」 | 后续清理任务（主线程排期） | **deferred（D-3，本次未修）** | 否（不阻断本次机器/观感签收；阻断"仓库级词表洁净"声明） |
| **OI-2** | `public/schema` 的 `active` 枚举清理 = **s0601 候选**（本包未写 `public/**`）。 | CONTRACT §六；T1 [REPORT.md](PRODUCER/REPORT.md) §七；T2 [REPORT.md](UI/REPORT.md) §八；T3 §八-3 | 契约层枚举与运行期新语义（无 active）存在滞后；直接改 public 违规 | 主线程 → s0601 流程 | **deferred（s0601 候选）** | 否（除非人类另行要求先清契约枚举） |
| **OI-3** | `serve.py` v3 `/api/summary` **仅由 T2 测试证明**（`test_serve_summary.py` 17/17 PASS），未纳入 T3 通道 B 动态路径；T3 只做静态核对。 | T2 [REPORT.md](UI/REPORT.md) §六；T3 [REPORT.md](VERIFY/REPORT.md) §五、§八-4 | 若发布面必须经 8779 `serve.py`，则该路径缺一次独立活测 | 后续 serve 活测任务（另立） | **deferred（另立活测）** | 否（除非人类要求发布面必须经 serve 验证） |
| **OI-4** | 人类观感 / 5 秒三问 / 最终签收**未做**。 | [HUMAN_REVIEW.md](HUMAN_REVIEW.md) §二、§八 | 机器断言不替代人类观感与价值裁决 | 人类 | **open（签收本身）** | **是（签收本身）** |
| **OI-5** | f37 四锚（`spec/topology/tasks/checklist`）与 `current-note.md` **未更新**（不在本包写面；G2 归主线程）。 | T1 [REPORT.md](PRODUCER/REPORT.md) §七 R-6；T3 §八；CONTRACT §六 | 全局状态锚点可能滞后于本包现状 | 主线程（G2 closeout） | **open（G2 前置）** | 否（但为全局闭合前置） |
| **OI-6** | 旧 44 v2 fixture（`PRODUCER/fixture_v2_44.json`）**仅作回归**；后续删除需人类确认。 | T1 [REPORT.md](PRODUCER/REPORT.md) §一/§六；T3 通道 A `fixture_v2_44` 检查 PASS | 保留历史回归资产；误删会失去 v2→v3 对照 | 组级 / 人类 | **open（保留）** | 否 |
| **OI-7** | `asserted_status` 散文中的 `current-note.md` 文件名**保留原样**（契约允许；A7 只拦字段名）。若要求清洗需人类裁定，且不得改动源 claim 数据。 | T1 [REPORT.md](PRODUCER/REPORT.md) §七 R-2；T3 §五；T2 A7 反事实；[RELATIONS_FIX/VERIFY.md](RELATIONS_FIX/VERIFY.md) §六-1 | 「散文保真 vs 词表洁净」取舍已由 D-2 定：**原样保留** | 人类（D-2 已决） | **closed（D-2：原样保留，源数据未改）** | 否 |
| **OI-8** | F701 5 篇全部 `family=other`（无分类表 → 机械映射；`evidence`×4 / `custom`×1），全部落在「其他锚点」view。 | T1 [REPORT.md](PRODUCER/REPORT.md) §七 R-7；T2 [REPORT.md](UI/REPORT.md) §五（global 135=122+5+8） | 产品若希望 F701 单独分类，需新增 family 规则 | 人类 / 后续任务（D-4 已决） | **closed（D-4：接受机械映射）** | 否 |
| **OI-9** | `ui/tests/real_model.test.mjs` 保留 `stateGroup` 兼容测试（**不作为 UI 分组依据**）；是否清理为后续。 | T2 [REPORT.md](UI/REPORT.md) §一、§三 | 兼容测试可能让读者误以为仍存在旧分组语义 | T2 / 后续清理 | **open（后续清理）** | 否 |
| **OI-10** | **文档偏差**：T2 [REPORT.md](UI/REPORT.md) §三 把 `ui/src/{main,state,scene,dom,layout}.js` 一并列为「仍含旧 active」，但实测 `main.js` 与 `layout.js` **0 命中**；真正含旧词的是 `state.js` / `scene.js` / `dom.js`。 | 本节点实测 grep（`\bactive\b` 与 `活跃`）：`main.js=0`、`layout.js=0`、`state.js=1`、`scene.js=1`、`dom.js=6` | 清理任务按文件清单执行时会误扫两个干净文件；不影响产品结论 | 组级 / 后续清理任务 | **open（文档精度）** | 否（文档精度问题） |
| **OI-11** | 随 v2 语义一并移除 **v2 pinned oracle / audit 交叉校验链**（契约 v3 不再输出 `oracle` / `oracle_drift` / `audit_crosscheck`）；旧 44 证据仅保留为 `fixture_v2_44.json` 与历史证据目录。 | T1 [REPORT.md](PRODUCER/REPORT.md) §七 R-5 | 失去对旧 44 快照的默认交叉校验能力；如需审计 v2 历史需单独走历史证据 | 组级 / 人类 | **deferred（历史证据保留）** | 否 |
| **OI-12** | ~~关系回归：v3 快照无 `relations`、页面显示「真实关系 0」、H14 `s3a-power-control` 3 条 `depends_on` 丢失。~~ **已修复**：真实 3（全 `depends_on`、resolved 3）/ demo 10 / 合计 13；三镜可见 全局 3 / 归档 3 / 未闭合 0；root `d7c02b25…25928` 与 `135/116/19/30-18-1/86` 未回归；**不再存在「真实关系 0」**。 | 修复包 [REPORT.md](RELATIONS_FIX/REPORT.md)、[VERIFY.json](RELATIONS_FIX/VERIFY.json)、`RELATIONS_FIX/node_suites.json`、`RELATIONS_FIX/evidence/channel_a_node_120/`、`RELATIONS_FIX/evidence/channel_a_producer/`、`RELATIONS_FIX/evidence/channel_a_producer_suite/`、`RELATIONS_FIX/evidence/channel_b_live2/`、`RELATIONS_FIX/shots/{global,unclosed,archive}.png`；**独立复核** [RELATIONS_FIX/VERIFY.md](RELATIONS_FIX/VERIFY.md)、`RELATIONS_FIX/verify/channel_a_recompute.json`、`RELATIONS_FIX/verify/channel_a_node.json`、`RELATIONS_FIX/verify/channel_b_live.json`、`RELATIONS_FIX/verify/evidence/channel_a_recompute_20261120_105230/`、`RELATIONS_FIX/verify/evidence/channel_a_node_20261120_105238/`、`RELATIONS_FIX/verify/evidence/channel_b_live_20261120_105244/`、`RELATIONS_FIX/verify/shots/{global,unclosed,archive}.png` | 已恢复真实关系并保持 demo 不冒充；不影响三镜计数/root | 修复叶 `ses_e0782beafffeqKL8CnSiG4q3Xz` / 复核叶 `ses_e0770b530fferaJ04swHsd84Hh` | **fixed（独立复核 PASS：A 62+23 checks、B 22 checks，红先证 3+4+3）** | 否 |
| **OI-13** | 关系修复两叶的 `task_id` 未落入 `CONTRACT.md` §九 组级台账（该文件冻结、本包禁写）；已登记于 [HUMAN_REVIEW.md](HUMAN_REVIEW.md) §十 与本文 OI-12。 | CONTRACT §六 / §九；本包写面限制 | 组级台账与叶级台账短期不一致，可能影响追溯 | 组级 owner（three-lens-middle） | **open（组级台账同步）** | 否 |
| **OI-14** | 关系修复观察项：统计面板 `byType` 沿用「真实+样例合并」口径（`depends_on 6`），同屏已标注 `真实 3 / 样例 10`；未改为仅真实。 | [RELATIONS_FIX/REPORT.md](RELATIONS_FIX/REPORT.md) §六；[RELATIONS_FIX/VERIFY.md](RELATIONS_FIX/VERIFY.md) §三 | 若要求 `byType` 仅真实，需另行调整既有合并语义 | 组级 / 后续 | **open（口径未改，已披露）** | 否 |

---

## 统计

- 共 **14** 项（OI-1 … OI-14）。
- **fixed**：OI-12（关系回归修复，独立复核 PASS）。
- **closed（人类决定）**：OI-7（D-2 原样保留）、OI-8（D-4 接受机械映射）。
- **deferred**：OI-1（D-3 死代码）、OI-2（s0601 枚举）、OI-3（serve 动态活测）、OI-11（v2 oracle 链）。
- **open**：OI-4（人类签收本身）、OI-5（G2 前置）、OI-6、OI-9、OI-10（文档精度）、OI-13（组级台账同步）、OI-14（byType 口径已披露）。
- **是否阻断本次人类签收**：**OI-1 / OI-2 / OI-3 均不阻断**（除人类另行要求）——OI-1 仅阻断"仓库级词表洁净"声明，OI-2 为契约层滞后（须走 s0601），OI-3 仅在人类要求"发布面必须经 serve 验证"时升级。**不隐藏**：三者保持显式登记与「未做」事实。
- 唯一**必然阻断**项 = **OI-4（人类签收本身，未发生）**；OI-5 为全局闭合前置（不阻断本次包级签收）。
- 机器侧无 `BLOCKED` / `UNDECIDABLE`（见 [VERIFY/REPORT.md](VERIFY/REPORT.md) §七、[RELATIONS_FIX/VERIFY.md](RELATIONS_FIX/VERIFY.md) §四）；本清单项均属**未做 / 待裁决 / 文档精度 / 已披露观察**，不改变机器结论。
