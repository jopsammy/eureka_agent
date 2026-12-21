# Homura-s-gun · 锚点星座（真实快照）UI

只读前端：**不接产品运行时、不写公共契约目录与锚点状态目录、不跑 live**。
数据全部来自 producer 生成的 `ui/data/real_snapshot.json`（schema `hsg-real-snapshot/v1`）；
UI 不计算 fold / root / state / view，只按快照原样投影。

- **产品页入口**：`ui/constellation.html`（冻结样张 `test_reports/f37/hsg/h14/e/sample/index.html` 的产品化移植）
- **旧 `ui/index.html`**：已改为**跳转真实管线**（不再渲染旧 H-10 星座）；文件路径保留，
  旧书签 / iframe 打开时由 `serve.py` 302 或页面 meta refresh 跳到 `constellation.html`

## 1. 数据源（唯一）

| 项 | 值 |
|---|---|
| 文件 | `modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json` |
| schema | `hsg-real-snapshot/v1` |
| 写者 | **只有** producer `ui/real_snapshot.py`（UI 只读） |
| 读取 | `fetch('./data/real_snapshot.json', {cache:'no-store'})` |

禁止引用：任何旧样张快照脚本、H-14 中间快照、锚点状态目录、另一套 snapshot 构建脚本、
旧 anchor 版本路径。

顶层字段（组级契约 §1.1）：`schema / source / generated_at / scope / document_root /
producer / counts / state / state_counts / clusters / root / members / views / provenance`。

## 2. producer 用法

```powershell
python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py
```

- **默认**：扫描仓库内 `anchor-header` 文档，跑
  `extract_declared → AnchorLeaf → StateVectorFolder.from_leaves → fold_constellation/build_view`，
  写入 `ui/data/real_snapshot.json`。producer 是唯一写者。
- **oracle（双源）**：默认读 pinned `test_reports/f37/hsg/h14/g/oracle_frozen.json`
  （schema `hsg-oracle/v1`，`--oracle` 可改）+ 交叉核对独立扫描产物
  `test_reports/f37/anchor_audit/full44/state44.json`（`--audit` 可改，逐篇
  `status / state_vector / document_bytes_sha256 / generation`）；快照写
  `oracle`（合并 diff，`source: pinned|state44`）、`oracle_drift`（兼容旧字段）与
  `audit_crosscheck`。**drift 非 0 即失败**，禁止静默。
- **`--selfcheck`**：硬断言 live 结构不变量 + **强制 `oracle.status=="match"` 且
  `audit_crosscheck` diff 为空**（任一项 drift → 断言失败，退出 3）。
- **`--pin-oracle <path>`**：**唯一**更新 pin 的入口（显式一次）。生成前先与
  `state44.json` 交叉核对（documents==files、counts.status、state、归一化 state_counts、
  逐篇 status/state/generation/bytes hash）；任一不符 → `ORACLE_INVALID` 并列出 diff，
  **拒绝写 pin**（不拿 live 掩盖问题）。普通运行 / `--selfcheck` 永不改写 pin。
- **`--expect <oracle.json>`**：严格全等断言（供外部 oracle 复跑）。
- **拒绝码**（不跳过、不伪装，任一篇不合格即整轮非零退出）：
  `LEGACY_CARRIER` / `HEADER_POSITION_INVALID` / `HEADER_SCHEMA_INVALID` /
  `HEADER_NO_CLAIM`（header 未声明 claim）/ `HEADER_CLAIM_COUNT`
  （header 声明 &gt;1 claim；本批一篇一 claim → 整轮拒绝，不静默丢弃）/
  `ORACLE_INVALID`（pin / audit 缺失、损坏、schema 不符或 pin 交叉核对失败）。

**红先证**：producer 的拒绝码与 `--selfcheck` 断言必须先证明“能红”（反事实输入返回
对应错误码 / 断言失败），再证明正常输入通过；红先证记录随测试证据落盘（见
`test_reports/f37/hsg/h14/g/`）。UI 侧纯函数（`src/real_model.js`）由独立 node 测试覆盖。

数据刷新：**重跑 producer → 刷新页面**即可（`serve.py` 已设置 `Cache-Control: no-store`）。

## 3. 启动

```powershell
python modules/模块13_Homura-s-gun锚点契约/ui/serve.py
# 打开 http://127.0.0.1:8779/
```

`serve.py` 服务**仓库根**（因此文档/证据链接是仓库相对路径 `/...`），只监听
`127.0.0.1`，默认端口 `8779`（`--port` 可改；`--host` 默认 `127.0.0.1`），无外部依赖。

- `GET /` → 302 到 `/modules/<URL 编码的模块目录名>/ui/constellation.html`
- `GET|HEAD /modules/<URL 编码的模块目录名>/ui/index.html` → **同样 302** 到真实入口
  （`serve.py` 按 `urlsplit(self.path).path` 精确匹配，只命中这两条路径，其它静态路径
  照常服务：`constellation.html`、`data/real_snapshot.json`、`src/*.js` 等）
- 启动输出提示真实入口，并说明旧 `index.html` 已 302

## 4. 页面语义（与冻结样张一致）

- **状态分组只按 `member.state.S`**：`settled → 已闭合`、`open → 未闭合`、
  `unknown / conflict → 当前不可判定`。`status` / `asserted_status` / classification
  **不参与分组**（`asserted_status` 仅在卷宗里作为“声明状态（仅记录）”展示）。
- **完整 I/V/C/S**：卷宗显示四个分量；画布 tooltip 只显示三态 · `S`（关键簇成员另标「关键簇」）；
  `V=unknown` 显式显示“未验证”；`V=suspect(k)` / `V=invalid(k)` / `S=open(k)` 原样显示。
- **不伪造推断性通过标签**：只有真实 `V=valid` 才显示 `valid`；`V` 的其他取值一律如实
  标注“未验证”（`unknown` / `suspect(k)` / `invalid(k)` 原样保留）。
- **族筛选**来自 `counts.families`；所有计数（总数 / 族 / 状态 / authority / evidence）
  由快照动态注入，不硬编码。族只是分类，不决定闭合。
- **视图（V1）**：**仅星座主视图**。任务 / 证据 / 时间 / 责任四个视图**不再以 tab 出现**，
  视图栏只保留一行静态标注「原型未接线：任务 / 证据 / 时间 / 责任」——不伪造未兑现的功能。
  `views.<kind>`（`ViewGraph.to_dict()`）数据仍在快照中，后续按视图逐个补语义后再放回。
- **首屏总览**：`#overview` 回答总量 / 未闭 / 不可判 / 已闭 / `V 可疑 N` / `oracle` /
  关键簇（含 `critical_reasons`）/ as-of（相对年龄）；`generated_at` / `document_root` /
  `root`（完整 sha256）/ `source` 收进顶栏「数据」details。
- **需要看清单**：桌面常驻 12 条（`state.S !== settled`），按风险启发式排序
  （`unknown > authority 不足 > 关键簇 > V 非 valid`，**仅展示排序，不参与判定**）；
  首行通常为唯一 unknown。可与画布双向高亮（悬停行 ↔ 画布外环），可切换「全部 44」。
  行内不再内嵌文档链接（文档 / 证据链接只在卷宗）。
- **画布标签**：只给「需要看」对象，按视口预算（≥1280 → 6 / ≥900 → 4 / 更窄 → 0）与
  近场四槽位放置；拒绝条件 = 标签-标签重叠、越界、引线过长、**标签矩形与任一其它
  claim 的屏幕命中圈相交**（用 claim 实际屏幕坐标与 `.star-hit` 命中半径，不只查标签）、
  以及**标签中心落在 `nearestClaim()` 的 16px 半径内**（`#app[data-click-hit-radius]` 单点常量）；
  放不下的身份由常驻清单兜底。
- **焦点身份**：选中对象（含已闭合）不在画布点云上放标签，而由画布外固定徽标
  `#focusBadge[data-label-focus]` 显示「焦点 · <subject.id>」；`pointer-events:none`，
  不覆盖任何 claim 的 16px 命中圈、不计入 `data-label-shown` 预算计数；取消选中 / 关闭卷宗后消失，
  折叠态隐藏。
- 保留样张视觉/交互：宝石星座 SVG、展开/折叠（**仅顶栏按钮**）、族筛选、状态筛选（总览条
  三个可见按钮，可与族组合）、常驻「需要看」清单、卷宗 dossier、help、键盘操作、tooltip、
  窄屏适配、`data-*` 状态属性。**无整画布折叠热区、无隐形状态带、无拖拽、无 grab 光标**。
- **加载失败 / schema 不符**：页首红色告警 + 画布内错误卡（含 producer 命令），不白屏。

## 5. 未知态与边界

- `V=unknown` = 未验证，不等于失效，也不等于通过；`unknown / open` 绝不伪装成 `closed`。
- `craft` 只是文档分类，不决定闭合；闭合只看 `state.S`。
- 文档链接：`documentHref(member)` → `/` + `member.document_ref`（仓库相对路径）；
  证据链接：`evidenceHref(member)` → 第一条 evidence ref（无证据时禁用并显示“无证据”）。

## 6. 入口迁移与 3 个样本 claim

旧 `ui/index.html` 原为 H-10 宝石星座 + 四视图页面（`styles.css` + `src/main.js` 等），
现**已改为入口跳转页**：不再加载旧脚本、不再读旧快照，只跳到 `constellation.html`。
`serve.py` 对 `/` 与 `/modules/<模块>/ui/index.html` 均返回 302，旧书签会被直接带到真实管线。

3 个样本 claim 的真实位置与 family（以快照 `members[]` / `classification.json` 实测为准）：

| claim id | 文档（`document_ref`） | family | status / state |
|---|---|---|---|
| `h14.task.f37-homura-s-gun` | `test_reports/f37/hsg/h14/documents/f37-homura-s-gun.md` | **state** | `closed`（`V=valid` / `S=settled`） |
| `h14.task.f27-agent-cluster-tree` | `test_reports/f37/hsg/h14/documents/f27-agent-cluster-tree.md` | **state** | `declared`（`V=suspect(1)` / `S=open(1)`） |
| `h14.task.popper-sword` | `test_reports/f37/hsg/h14/documents/popper-sword.md` | **craft** | `closed`（`V=valid` / `S=settled`） |

> 数据事实：`f27-agent-cluster-tree` 的 family 是 **state，不是 structural**（快照与
> `b/classification.json` 一致）；任务原文里「structural=f27」与数据不符，以本表为准。

如何看到这 3 个：

- 族筛选选 `state`：可同时看到 `f37` 与 `f27`（state 族共 36）；选 `craft`：看到
  `popper-sword`（craft 族共 5）。
- 在 roster 中按 claim id 定位；点开卷宗（dossier）可打开文档链接（`document_ref`）。
- 证据链接取该成员 `evidence[0]`（第一条 evidence ref；无证据时禁用并显示“无证据”）。

H-10 的历史生成/测试脚本仍留在 `test_reports/f37/hsg/h10/tools/`（`export_snapshot.py` /
`run_h10.py`），但产品页与入口不再引用它们。

## 7. 边界

- 只读：不写锚点状态目录 / 公共契约目录 / 产品运行时，不跑 live / dev / Electron / Cherry /
  真实浏览器 / playwright，不装依赖、不建 vite。
- 不改 `core/**`、`views/**`、`extractors/**`、`validators/**`。
- 不宣称 F37 / W5 闭合；闭合由组 lead 收口。
