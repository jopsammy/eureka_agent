# V2a 实现报告 · 全局进展锚点星轨图

> **日期**：2026-11-18　**角色**：lelouch/Zero 权威支线下的 V2a 实现叶
> **范围**：只做 `05_v2_design.md` / `06_v2_implementation_plan.md` 的 **V2a（S1–S9）**。
> **未做 V2b**：44 篇机械头、`sources` 机械值、`claim_type=support`、schema v2、validator /
> extractor / views.sources 迁移、oracle 重钉、独立审计重生成均未启动。
> **不宣称** V2b 或产品化闭合。

---

## 1. 结论

- **V2a 已实现**；实现方 F40 探针 PASS（185 checks / 9 red-first）。独立复验曾判
  **FAIL（1 P1：折叠态空白点击命中隐藏 claim）**；本报告 §10 记录修复前后证据，修复后
  F40 复跑 PASS，仍需独立复验确认。
- 页面/Runtime 服务/Cherry host 回调/刷新状态机/统计/卷宗/4 视图/折叠轨迹均已落盘。
- `@eureka/hsg-ui` 已重建（`dist/index.js` 673.02 kB），Cherry alias 指向新 dist。
- 模块13 单测 40/40、纯函数测试 45/45、Cherry HsgEntry host 测试 6/6、HsgAlias 6/6。
- **IDE live 跳转仍 `UNDECIDABLE`**（需 Cherry/Electron 真机）；V2a 只验证协议、降级与单测。

---

## 2. 改动文件

| 文件 | 改动 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/constellation.html` | 标题/骨架重写：4 视图、scope chip、折叠轨迹、统计面板、卷宗全中文化；删除族栏/视图栏/真实快照徽标/数据顶层 details/新窗口/44 members 大字。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js` | 4 视图过滤、现状/全部、三段轨道星轨几何、标签继承 V1、焦点来源辐条、折叠轨迹、全中文卷宗、统计、刷新状态机、postMessage 协议、Esc/焦点/无热区。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/src/real_model.js` | `sourcesOf = sources ?? evidence`、`sourceRefOf`、`claimTypeLabel(evidence→支撑)`、`sourceStats`、v1/v2 schema 双读、`sourceViewKey`；删除 `evidenceHref`（保留 `sourceHref` 仅测试/兼容）。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/serve.py` | 新增 `GET /api/summary`、`POST /api/refresh`、`GET /api/refresh`；单飞锁、Origin 校验、120s 墙、`CREATE_NO_WINDOW`、重定向输出文件、按 PID 清理、不自动 pin oracle。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py` | 仅写入方式原子化：同目录临时文件 + `os.replace`；字段/语义不变。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgEntry.tsx` | 删除 40px 深色条/标题/新窗口；overlay 仅 iframe + 角落关闭；`hsg:ready` 6s 兜底；`hsg:open-document` → `onOpenDocument`；6s/收尾清理。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgButton.tsx` | 「星轨」入口 + orbit 图标 + `data-hsg-state`/`data-hsg-attention` + 3 行摘要 tooltip；不可达不打开空白 iframe；不呼吸/不闪。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/types.ts` / `index.ts` | 新增 `HsgSummary` / `HsgTriggerState` / `HsgHostCapabilities` / `HsgOpenDocumentResult` 类型与导出。 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx` | 仅此一个 Cherry 文件：传 `onOpenDocument` → `idePanelStore.isHostActive()` + `requestJump({path,source:'anchor_doc'})`；不修改其他 Cherry 文件。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/dist/**` | `pnpm build` 重建（index.js + d.ts）。 |
| `ui/tests/real_model.test.mjs` | 更新为 V2a 双读：`sourcesOf` / `sourceRefOf` / `claimTypeLabel` / `sourceStats` v1+v2；移除 `evidenceHref` 用例。 |
| `ui/react/src/__tests__/{dom.ui,dist.smoke,redfirst.h13a,selfcheck.h13a}` | 按 V2 合同更新旧 H13a 断言（删除 bar/title/external/新窗口/close 焦点旧断言；新增 unreachable、`hsg:open-document` host 回调、无新窗）。 |
| `ui/README.md` | 增加 V2a 端点/4 视图/折叠/来源/协议/边界与 V2b 未闭合声明。 |
| `test_reports/f37/hsg/constellation_v2/probe_v2.py` | 新增 V2a 探针（三视口、4 视图、折叠、卷宗、统计、标签、无热区、刷新成功/404/refused/timeout、embedded postMessage 降级）。 |
| `test_reports/f37/hsg/constellation_v2/**` | 证据、截图、回滚备份、本报告。 |

**未改**：`public/**`、`.eureka/**`、四锚、44 篇 h14 机械头、`classification.json`、schema/validator/extractor/views、其他 Cherry 文件、`ui/data/real_snapshot.json` 手工内容。

---

## 3. S1–S9 状态

| 步骤 | 状态 | 说明 |
|---|---|---|
| S1 `serve.py` API | ✅ 完成 | summary / refresh / 状态查询；单飞、409、403、120s、无窗、无 PIPE。 |
| S1b 原子写 | ✅ 完成 | 临时文件 + `os.replace`；producer `--selfcheck` 未改动。 |
| S2 页面骨架/CSS | ✅ 完成 | 标题、4 视图、去族栏/视图栏/真实快照/新窗口/count86。 |
| S3 数据适配/词汇 | ✅ 完成 | `sourcesOf` 双读、`evidence→支撑`、`sourceStats`、v1/v2 schema 接受。 |
| S4 4 视图 + 现状/全部 | ✅ 完成 | 视图过滤、切视图关不在视图内卷宗、`现状 N` / `全部`。 |
| S5 星轨几何/状态/标签/来源 | ✅ 完成 | 同半径 3.2、三段同心轨道、单状态通道、focus 来源辐条 + 授权 1 条、删除伪关系图。 |
| S6 折叠轨迹条 | ✅ 完成 | 3 段比例 + 现状 ticks + 时点 + 关键缺口；只经按钮；Esc 不折叠；无 44 members 大字。 |
| S7 卷宗/帮助/统计 | ✅ 完成 | 全中文卷宗、来源列表、技术细节懒加载、统计面板、一事实一处。 |
| S8 刷新状态机 | ✅ 完成 | idle/running/ok/refused/failed/timeout/unavailable；成功后重拉并保留视图/筛选。 |
| S9 IDE 跳转 | ✅ 页面/库完成；**live UNDECIDABLE** | postMessage 协议 + HsgEntry 回调 + Cherry `requestJump`；真机跳转未测。 |

---

## 4. 验证证据

### 4.1 语法/构建

| 命令 | 结果 |
|---|---|
| `node --check ui/src/constellation.js`（经 Python subprocess 调 node.exe） | OK |
| `node --check ui/src/real_model.js` | OK |
| `python -m py_compile ui/serve.py ui/real_snapshot.py` | OK |
| `pnpm build`（ui） | OK；`dist/index.js` 673.02 kB |
| `pnpm typecheck`（ui） | OK |

### 4.2 单元/契约

| 套件 | 结果 |
|---|---|
| `node --test ui/tests/real_model.test.mjs` | **45/45 pass** |
| `pnpm test`（ui，vitest 5 files） | **40/40 pass** |
| Cherry `renderer-browser` HsgEntry.h13b | **6/6 pass** |
| Cherry HsgAlias.h13b | **6/6 pass** |
| F40 运行 ui 单测 | `BLOCKED(resource_rss_high)`（vitest 进程树 >1024MB；直接运行通过，见上） |

### 4.3 F40 V2a 探针

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/constellation_v2/probe_v2.py \
  --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports/f37/hsg/constellation_v2/evidence
```

- 修复前 run_id：`20261118T105411Z_18668`；PASS 22.56s / 177 checks / 8 red-first。
  **该 PASS 为假绿**：缺少折叠态空白点击判据（见 §10.5）。
- 修复后 run_id：`20261118T113404Z_29456`；**PASS**，26.77s，**185 checks / 9 red-first**
  （新增 `RED-hidden-hotspot.change_expected` 与 collapsed/expanded 隐藏点 no-op 判据）。
- 三视口：1440x900 / 1024x768 / 760x900；无 console/pageerror（仅 404 分支的预期诊断已标注并排除）。
- 覆盖：标题、无「证据」、4 视图及计数、现状/全部、星轨同半径、折叠三段/ticks/时点、卷宗来源/技术细节懒加载/复制、统计、标签预算/不重叠/≤140px、无热区/空白点击、折叠态隐藏点 no-op、展开态筛选隐藏点 no-op、无新窗、真实刷新、404/refused/timeout、embedded postMessage 降级。
- 证据：`evidence_foldfix/summary.json`、`evidence_foldfix/01_probe_v2.py/**`、`result.json`、
  `redfirst.json`、`screens/*.png`；修前红证 `evidence_pre_fix/pre_fix_red.json`。

### 4.4 刷新端点实测（serve.py，真实 producer）

| 项 | 结果 |
|---|---|
| `GET /api/summary` | 200；open=11 |
| `POST /api/refresh` | 202 running |
| 并发第二个 POST | **409 running**（同 job_id） |
| `Origin: http://evil.example` | **403** |
| `POST /api/nope` | 405 |
| 轮询 | running → ok，exit 0 |
| 快照变化 | `generated_at` 2026-11-16T14:57:13Z → 2026-11-18T10:47:55Z；mtime/sha256 变化 |
| 探针内真实刷新 | 2026-11-18T10:53:55Z → 10:54:23Z；按钮「已更新 · 11-18 18:54」 |

---

## 5. 截图

`test_reports/f37/hsg/constellation_v2/screens/`

- `1440-default.png`
- `1440-collapsed.png`
- `1440-dossier.png`
- `1440-stats.png`
- `1440-refresh-ok.png`
- `1440-refresh-timeout.png`
- `1440-embedded-mock.png`
- `1024x768.png`
- `760x900.png`

---

## 6. 回滚

- 备份：`test_reports/f37/hsg/constellation_v2/rollback/20261118_pre_v2a/`
  - `constellation.html` / `src_constellation.js` / `src_real_model.js` / `serve.py` / `README.md`
  - `react_src_components_HsgEntry.tsx` / `react_src_components_HsgButton.tsx` / `cherry_HsgEntry.tsx`
  - `ui_dist_index.js`（改前 dist） / `baseline.sha256` / `git_status.txt`
- 回滚动作：覆盖上述文件 → `pnpm build` 重建 dist → 重启 8779 serve.py（只按自身 PID）→ 页面
  `data-load-state=ready`；`real_snapshot.json` 可保留（producer 幂等）。
- 无 git 提交可依赖（仓库无提交）；备份是唯一回滚源。

---

## 7. 偏差与已知边界

1. **标签截断更短**：为满足 ≤140px，`labelText` 从 26 字符截断降到 18 字符（19 字符含省略号）；
   预算/近场/碰撞/引线规则不变。
2. **HsgEntry 焦点顺序**：打开时先聚焦角落关闭按钮（键盘出口），`hsg:ready` 后交 iframe；
   与「打开即 iframe 焦点」有一步差异，但保留 Esc/焦点归还并兼容既有 Cherry host 单测。
3. **旧 H13a 测试更新**：V2 删除 bar/title/external/新窗口，旧断言按新合同更新；这是
   `06` S9.7 明示的测试更新，不是放宽 oracle。
4. **host 协议未落 `public/schema/`**：按 V2a 边界写在 `ui/README.md` + 代码；是否 s0601 提升
   留给 V2b/人类裁决（Gate G-B 未决）。
5. **F40 单测资源门**：ui vitest 进程树 RSS >1024MB，经 F40 被 `BLOCKED(resource_rss_high)`；
   直接运行 40/40 通过。未以 `--rss-limit-mb 2048` 绕过（该例外只批给 Cherry 重载运行器）。
6. **760 卷宗遮挡焦点徽标**：V1 已知 P2 残留，V2a 不承诺修复。

---

## 8. V2b 未闭合项（显式）

- `anchor-header/v2` schema、`anchor_source.schema.json`、adapter MINOR。
- 44 篇机械头 `evidence → sources`、`claim_type=evidence → support`、`generation+1`、
  `supersedes=self`、`asserted_at` 统一。
- `classification.json` 14 条 `kind/claim_type → support`。
- extractor / validator / core / views / producer / u0 双版本与 `sources` 语义。
- 独立审计 `state44.json` 重生成器（**缺失**，仓内无生成器）。
- `oracle_frozen.json` 显式重钉 + `--selfcheck`。
- 模板 / Homura prompt / validators README / core INTERFACES 同步。
- UI 主读 `sources`（V2a 仍是双读 + 显示映射）。

> **结论**：V2a 完成；V2b 未启动，机械头仍是 v1，不宣称产品化完成。

---

## 9. 残余风险（按优先级）

1. **IDE 真机跳转未验证**（UNDECIDABLE）：协议、降级、单元链路成立，但 `requestJump` 在真实
   Cherry/Electron 中的定位与 overlay 收起需人类活测签收。
2. **host 协议合规债**：模块内协议未落 `public/schema/`；若 V2b/后续要求合规，需 s0601 决策。
3. **刷新超时只验映射**：探针用路由 mock 验证 `timeout` 文案，未真跑 130s 硬上限（受 120s 墙约束）；
   服务端 120s 超时逻辑已实现但未做真实长任务注入。
4. **F40 单测资源门**：1024MB 对 vitest 进程树偏紧；当前以直接运行作工程证据，未获 2048 例外授权。

---

## 10. P1 修复：折叠态隐藏热区（2026-11-18）

### 10.1 失败事实（独立复验）

`08_independent_verification.md` P1-A17：折叠态 `data-fold-state="collapsed"` 下，在轨迹条
上方的空白点点击，会命中**已隐藏但保留旧坐标**的 claim 并打开卷宗。复验点
`x=862.49, y=371.07` 对应 `h14.task.converge-s3a-runtime`；点击后
`selected` 从 `""` 变为该 id、卷宗打开。

根因：
- `constellation.js` 的 mapwrap 空白点击分支无条件调用 `nearestClaim(...)`；
- `nearestClaim()` 只跳过 `.filtered-out`，未检查 `foldState` 与真实可见性；
- 折叠只是 CSS opacity=0，隐藏节点仍保留 `claimXY`。

### 10.2 修复前红证

`test_reports/f37/hsg/constellation_v2/evidence_pre_fix/pre_fix_red.json`（直接诊断，非闭合证据）：

- 折叠态对 3 个隐藏 claim 旧坐标点击：**3/3 均改变** `sel` 并打开卷宗（`changed=true`）。
- 点：`converge-s3a-runtime` / `converge-s45-render-alignment` / `converge-s45-unified`。
- 这证明修复前「隐藏点点击 no-op」断言会失败，新回归判据有区分力。

### 10.3 修复

- 新增统一判据 `claimVisible(id)`：同时检查 `foldState === expanded`、`data-visible-claims > 0`、
  `claimInView`、status filter、`.filtered-out` / `data-filtered-out`、`shown(node)`（祖先 opacity）。
- `nearestClaim()` 首行：`if (app.dataset.foldState !== "expanded") return null;`，循环内改用
  `claimVisible(claim.id)`，不再只看 `.filtered-out`。
- mapwrap 空白点击分支增加 `if (app.dataset.foldState !== "expanded") return;`，并只对
  `hit && claimVisible(hit.id)` 打开卷宗。
- 未改数据、V2b、Cherry、其他页面行为。

### 10.4 回归探针（F40）

`probe_v2.py` 新增 `check_hidden_hotspots()`：

- 折叠态选 3 个**非交互**隐藏 claim 旧屏幕坐标，逐点点击；断言
  `fold/filter/view/selected/dossierClosed` 前后全等（3/3 no-op）。
- 红先证：`RED-hidden-hotspot.change_expected` 断言「点击应改变 selected」；修复后不改变 →
  `AssertionError` → RED 成立。
- 展开态再以状态筛选「已闭合」隐藏 3 个 open/unknown claim，点击其旧坐标；断言 no-op
  （距离所有可见闭环节点 >16px）。
- 截图：`screens/1440-collapsed-blank.png`。

```
run_id=20261118T113404Z_29456
status=PASS  checks=185  red-first=9  wall=26.77s
evidence=test_reports/f37/hsg/constellation_v2/evidence_foldfix/**
screens=test_reports/f37/hsg/constellation_v2/screens/**
```

### 10.5 器械覆盖缺口（不掩盖）

实现方原 `probe_v2.py` 的 `check_blank_click()` **只在展开态**测一次空白点击，
`check_roster_and_fold()` 的 Esp 检查也未覆盖折叠态空白点击。因此原 `177 checks / 8 red-first
PASS` 属**假绿**：缺少 collapsed blank-click 判据（`D-T1` 判据覆盖缺口 + `D-T3` 场景状态缺口）。
本次新增判据 + 修前红证，补上该分支；V2a 由独立复验 FAIL 转为「修复后 F40 PASS，待独立复验」。

### 10.6 回滚

`test_reports/f37/hsg/constellation_v2/rollback/20261118_v2a_foldfix_pre/`：
`constellation.html` / `src_constellation.js` / `probe_v2.py` + `baseline.sha256`。
