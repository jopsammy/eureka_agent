# Homura-s-gun · 全局进展锚点星轨图（真实快照）UI

只读前端：**不接产品运行时、不写公共契约目录与锚点状态目录、不跑 live**。
数据全部来自 producer 生成的 `ui/data/real_snapshot.json`（schema `hsg-real-snapshot/v1`）；
UI 不计算 fold / root / state / view，只按快照原样投影。

> **当前版本：V3.2（2026-11-18）**。V3.2 = 样例关系/画布连线、人类文案（推进中/需要独立考虑进展）、
> 卷宗四区（隐藏声明）、统计样例区分、按钮/线色对齐集群树（inherit + ink/line）。
> **V2b（机械头 `evidence → sources`、`claim_type=evidence → support`、schema v2、
> 44 篇迁移）仍未闭合**。页面只做双读 `sourcesOf = sources ?? evidence` 与显示映射
> `evidence → 支撑`；机械头仍是 v1。V2a（长条 trajectory / 双过滤 / 校验字段）已被人类否决。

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

数据刷新：**重跑 producer → 刷新页面**即可（`serve.py` 已设置 `Cache-Control: no-store`）；
V3 起页面右上提供真实刷新按钮（见 §3.1）。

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

### 3.1 本地端点与启动探测（V3）

| 方法 / 路径 | 行为 |
|---|---|
| `GET /api/summary` | 读取 `ui/data/real_snapshot.json`，投影触发条所需的计数/时点；缺失或坏 → 503。带 `Access-Control-Allow-Origin: *`。 |
| `POST /api/refresh` | **单飞**执行 `python ui/real_snapshot.py --quiet`；202 running / 409 已有任务；Origin 非本机 → 403。 |
| `GET /api/refresh` | 返回当前/最近任务状态；无任务 → 204。 |

- **V3 启动探测**：页面打开时 `GET /api/refresh`（2s 超时）；404 / 网络失败 / `file://`
  → 按钮 `disabled` + 可见「更新未接线：需 serve.py」，**不做看起来可点的假控件**；
  200/204 → 可点。
- 生产者超时 120s → `timeout`；exit 2 → `refused` + 错误码；exit 3 → `failed(SELFCHECK_FAILED)`；
  exit 0 后还要重新读快照校验 schema / `generated_at`，**不因 exit 0 直接报成功**。
- 刷新**不自动 pin oracle**；若基线漂移，如实返回 `failed/refused`，不伪装绿灯。
- 子进程 `CREATE_NO_WINDOW`、输出重定向到临时文件（无 `PIPE`）、只按自身 PID 精确清理。

## 4. 页面语义（V3.1）

- **标题 / 品牌**：`全局进展锚点星轨图`；scope chip 诚实显示 `范围 <scope> · 本批`。
- **4 视图**：`全局 / 状态锚点 / 工艺锚点 / 其他锚点`（无时间、任务、来源、责任视图）。
  `其他 = 总 − 状态 − 工艺`（不硬编码 structural）。视图是**数据子集**，过滤是**状态强调**；
  二者正交，切换视图保留 filter，选中对象不在新视图内则关闭卷宗。
- **三环（唯一几何）**：已闭合 `r=104`、未闭合 `r=166`、不可判定 `r=232`，中心空心 `r=36`
  只写「本批」，环名不带计数；44 个点视觉半径全为 `3.2`，状态由环位置 + 实心/空心虚线承担。
  **不存在长条 trajectory / `.traj-*` / `#trajectory`**。
- **两态密度（同一三环）**：默认展开；收纳隐藏左侧清单、标签、来源辐条与焦点徽标，
  点云与三环保持可见可点，卷宗改为覆盖浮层；Esc 不折叠，折叠只经顶栏按钮。
- **单一过滤**：`all / current / open / unknown / closed`；`现状 = 未闭 ∪ 不可判`。
  非匹配节点与清单行**灰显**（`is-dimmed`），仍存在、仍可点，**不 `display:none`**；
  清单始终列出本视图全部成员（强调在前、灰显在后），`#filterNote` 写「强调 N / 总 M · 其余 K 个灰显」。
  5 个过滤按钮都有 title 说明（「现状 = 未闭 + 不可判；点已选再取消」等）。
- **人类投影（IRPSG 效果，UI 不写 IRPSG 术语）**：卷宗固定**四区**——
  **身份**（subject.id + 所属视图）/ **关联**（对象关系数；由 `objectRelationStats` 现算，
  样例关系明确标注）/ **进展**（已闭合/未闭合/不可判定 + 1 行判断：已完成 / 推进中 /
  需要独立考虑进展）/ **依据**（来源 N 条 + 文档路径 + 阅读卷宗/复制 + 来源折叠）。
  **本轮已隐藏「声明」区**（claim_type 人类名不再显示）。
  **不显示授权、簇归属、S/V/I/C、claim_type 原值、doc_kind、代次、carrier、position_ok、hash**。
- **样例关系（明确标注，不冒充真实）**：`ui/data/relations_demo.json`
  （`hsg-demo-relations/v1`、`demo:true`）用 44 个真实 subject id 写 10 条样例关系
  （`depends_on` 3 / `refines` 3 / `supports` 3 / `implements` 1）。
  - 页面加载 demo；失败/缺失则无关系、不报错。
  - `objectRelationStats(snapshot, demo)` 合并真实 + demo；demo 关系带 `demo:true`。
  - 统计「关联」：`10 条对象关系（样例） · 样例 10 / 真实 0 / 待正式录入 · byType`，
    并有一行「样例关系：真实 0 条，待正式录入」；真实 0 不隐藏。
  - 卷宗「关联」显示该锚点 incident 数：`N 条对象关系（样例） · 样例 X / 真实 Y / 待正式录入`；
    非端点显示 0。
  - **画布连线**：全局绘制 10 条 demo 关系（低对比 `--ink3`，非橙色）；类型线型
    `depends_on` 实线 / `refines` 细虚线 / `supports` 点线 / `implements` 双线；
    `data-relation-demo=true` + `data-relation-type`；选中/悬停节点时高亮 incident 边；
    无图例；收纳态隐藏连线。
- **去校验/去内部账本（UI 文案）**：首屏 / 统计 / 卷宗 chrome 不出现证据、校验、oracle、
  audit、sha256、root、一致性、完整性、授权等字样；删除卷宗与统计的技术细节面板。
  **卷宗「正文摘录」是文档正文**，不按词过滤：正文里出现这些词属于原文内容，不是 UI 文案。
- **按钮/线色（对齐集群树语言）**：Cherry 入口 = 透明 orbit 图标 + 待看数，`color: inherit`
  （在浅色/深色顶栏都可见）、icon/数字/边框同 currentColor；hover 用
  `background/border-color: color-mix(in srgb, currentColor …)`（有 rgba fallback）；
  tooltip 用浅色 paper/ink（`--color-background-soft` / `--color-text-1`），不是深色药丸；
  页面 topbar/filter/view/关系线用 `--ink2`/`--ink3`，**不以橙/琥珀作主色**
  （状态点与 open pill 仍保留小面积状态色）。
- **无独立帮助入口**：`#helpBtn` / 帮助模态已删除；解释改到 filter / 收纳 / 统计 / 刷新 /
  阅读卷宗的 `title` 与 `aria-label`。
- **卷宗正文摘录（Markdown）**：只剥离文档 `# 标题` 与顶部唯一 `anchor-header` 块（含围栏），
  随后从下一个非空行起取**连续 18 个物理行**（blockquote、元数据 bullet、正文标题都保留），
  可再读 18 行、最多 72 行；用**安全的轻量 Markdown 渲染**（标题/段落/无序与有序列表/
  blockquote/代码块/行内 code/粗体/斜体/链接），所有 HTML 先转义、禁止 raw HTML/脚本，
  链接只允许 http(s)/相对/# 且同页打开。**不再显示行号/机械头 meta**，只保留「正文摘录」标题。
- **阅读卷宗**：嵌入式经 `hsg:open-document` → 宿主 `requestJump`，成功由宿主收起整个
  overlay；standalone（无宿主能力）按钮 `disabled`，原因只在 `title`/`aria-label`
  （「需在 Cherry IDE 中打开」），**页面不再显示「当前为独立页面」之类句子**；
  复制路径只是次要按钮。**不以复制路径冒充成功，不新窗、不交系统默认程序打开。**
- **统计（人类/项目全貌）**：项目进展（44 总 / 32 完成 / 11 未完成 / 1 待定 / 12 待看）、
  项目结构（36 状态 / 5 工艺 / 3 其他 / 2 任务族）、关联（`objectRelationStats(snapshot, demo)`
  现算；0 →「0 条对象关系（本批尚未记录）」；有样例 →「N 条对象关系（样例）· 样例 N / 真实 M / 待正式录入 · byType」）、
  来源（184 引用 / 55 个不同来源）、关键缺口（`clusters.filter(critical)` 现算；本批 1 支撑组）。
  **不出现授权/校验/oracle/audit/sha256/root、不出现声明区。**
- **对象关系口径**：只统计 anchor↔anchor 的语义关系；**严格 node-set**——两端都必须出现在
  某个 `views[].nodes` 且 `kind=anchor`，ghost/未解析边只记 `unresolved` 不计数；
  self-loop（source=target）不计数、不重复累加 `byAnchor`；排除 `part_of`（归属簇/范围）、
  `at_time`（时间链）、`owned_by`（授权者）、`evidences`（来源引用）、`shares_source`；
  `refines` 只在两端都是 anchor 时计入。跨 view / 真实与 demo 的同一
  `(kind, source, target)` 去重，每条边对每个端点各加 1。
  demo 关系必须 `demo:true` 且经过 subject→anchor 映射；非法/ghost demo 进 `rejected`/`unresolved`。
- **焦点来源**：选中节点只画真实来源辐条（≤6，>6 时前 5 + 计数）；不再画授权者辐条；
  不画 `part_of` / `at_time` / 不存在的 `refines`。
- **标签 / 无热区 / Esc / 焦点**：继承 V1 修复（近场四槽、预算 6/4/0、≤140px、
  无标签压点、无隐形热区、空白点击无副作用、Esc 阶梯、焦点回触发元素）。

## 4.1 iframe ↔ 宿主协议（沿用 V2a，V3 未改协议）

```json
iframe -> parent: {"v":1,"type":"hsg:ready","summary":{...}}
                  {"v":1,"type":"hsg:close"}
                  {"v":1,"type":"hsg:open-document","path":"...","anchor_id":"..."}
                  {"v":1,"type":"hsg:refreshed","generated_at":"...","counts":{...}}
parent -> iframe: {"v":1,"type":"hsg:host","capabilities":{"openDocument":true,"close":true}}
                  {"v":1,"type":"hsg:open-document-result","ok":false,"reason":"ide_unavailable"}
```

- 父窗口只接受 `event.source === iframe.contentWindow` 且 origin 为页面 origin；
  子窗口只接受 `event.source === window.parent`。
- `path` 只允许仓库相对路径（拒绝绝对路径、`..`、反斜杠、scheme、长度 >1000）。
- 宿主回调 = Cherry `HsgEntry` → `idePanelStore.isHostActive()` + `requestJump({path,source:'anchor_doc'})`；
  成功后由 `HsgEntry` 卸载 overlay 并把焦点还给 trigger。
- **该协议当前只在模块内**（`ui/README.md` + 代码）；未落 `public/schema/`，属 V2a 例外，
  V2b/后续需按 AGENTS §4.12 决定是否 s0601 提升为公共契约。

## 5. 未知态与来源边界

- `V=unknown` = 未验证，不等于失效，也不等于通过；`unknown / open` 绝不伪装成 `closed`。
- `craft` 只是文档分类，不决定闭合；闭合只看 `state.S`。
- 来源统一入口：`sourcesOf(member)`（`sources` 优先，旧 `evidence` 兼容）；
  `sourceRefOf(entry)` 取 `string | {ref} | {path}`；页面显示映射 `evidence/support → 支撑`。
- `documentHref(member)` 仅保留给测试/兼容；页面文档按钮走 `postMessage`，不再新窗。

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

- 视图选 `状态锚点`：可同时看到 `f37` 与 `f27`（state 族共 36）；选 `工艺锚点`：看到
  `popper-sword`（craft 族共 5）。
- 在 roster 中按 claim id 定位；点开卷宗（dossier）可打开锚点文档（`document_ref`）。
- 卷宗来源列表取该成员 `sourcesOf(member)`（V2a 兼容旧 `evidence`）。

H-10 的历史生成/测试脚本仍留在 `test_reports/f37/hsg/h10/tools/`（`export_snapshot.py` /
`run_h10.py`），但产品页与入口不再引用它们。

## 7. 边界与未闭合项

- 只读：不写锚点状态目录 / 公共契约目录 / 产品运行时，不跑 live / dev / Electron / Cherry；
  V3 探针（`test_reports/f37/hsg/constellation_v3/probe_v3.py`）只在本地 Playwright headless
  中读取页面，不点真实 refresh（不重写快照）；404 分支用 route mock。
- **V3.2 探针与组件测试**：`probe_v3.py` 覆盖样例关系/画布连线/四区/Markdown/统计/入口 + 红先证，经 F40 执行；
  `tests/hsg_button_v3.v3.test.mjs`（`tests/vitest.v3.config.mjs`）直接消费 `dist/index.js`
  验证入口的透明底 / 待看数 / 四行 tooltip。
- 不改 `core/**`、`views/**`、`extractors/**`、`validators/**`、44 篇机械头。
- **V2b 未闭合**：`anchor-header/v2`、`sources`、`claim_type=support`、schema/validator/extractor
  双版本、44 篇迁移、独立审计重生成、oracle 重钉均未做；页面机械头仍为 v1。
- **IDE live 跳转 UNDECIDABLE**：V3 只验证协议、按钮语义与降级路径；Cherry/Electron 真机
  跳转需人类活测签收。
- **生产端口发现 / 打包内页面未做**：仍固定 `http://127.0.0.1:8779/`；打包后的原文预览需要
  宿主读取能力（V3 不做）。
- 不宣称 F37 / W5 / 产品化闭合；闭合由组 lead 收口。
