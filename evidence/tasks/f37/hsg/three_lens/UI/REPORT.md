# three_lens · T2 UI REPORT

> 角色：T2（叶，UI 子节点）｜组级契约：[../CONTRACT.md](../CONTRACT.md)（只读，未改）
> 强制召回：本节点已加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）｜task_id: none（未拉起子节点）
> 结论：**UI 层 DOM 机测 PASS**。不宣称全局闭合，不代签人类门。

---

## 一、数据与产物

- 真实快照：`modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json`
  - `schema = hsg-real-snapshot/v3`，`claims = 135`，`generated_at = 2026-11-20T10:04:13Z`
  - sha256 = `0f35104f7083febb02c3324f1cbc55a345ca94ba139d97852c526455af6af9a4`
  - T1 已落地，**截图全部来自该真实快照**；`_fixture_v3.json` 仅用于 node 测试，不充当证据。
- 截图（1440×900，真实 v3）：
  - [`shots/global.png`](shots/global.png)
  - [`shots/unclosed.png`](shots/unclosed.png)
  - [`shots/archive.png`](shots/archive.png)

### 实际改动文件

| 文件 | 改动 |
|---|---|
| `ui/src/real_model.js` | 新增 v3 lens：`lensOf`（status→closed/open/unknown/archived，越界抛 `STATUS_UNSUPPORTED`）、`lensCounts`、`membersInLens`、`familyView`、`viewCountsInLens`；`assertRealSnapshot` 接受 v3 且不再要求 `state/state_counts/clusters/views`，硬校验 `member.lens == lensOf(status)`、`lens.* == 成员重算`、`root_leaf_count == 135`、禁止 `active/current/fixed` 字段；`deriveCounts` v3 走 lens |
| `ui/src/constellation.js` | 同一画布三镜（`global/unclosed/archive`）；删除 `FILTERS`/`current`/`data-filter`/`status_group`/`state.S` 分组；环由 `member.lens` 决定；归档带 `r=262`（>232，非第四环）；节点坐标按“全 lane + id 排序”一次定位，切镜/切视图只改显隐/强调；4 views 计数按当前镜 |
| `ui/constellation.html` | `filterbar` → `lensbar`（3 镜按钮），新增 `data-ring-count` / `data-archive-band-count` 读数；CSS 改为 `data-lens` / `data-ring-visible`；删除「现状」 |
| `ui/serve.py` | v3 接入：`ALLOWED_SNAPSHOT_SCHEMAS` 加 `hsg-real-snapshot/v3`；`_snapshot_payload` v3 只校验 `counts/lens/members`；`/api/summary` v3 分支只读 `counts/lens/members`，输出 `claims/global/unclosed/archive/rings/archive_band`（+ `closed/open/unknown` 消费兼容别名），不输出 `active/settled/conflict`、不读 `state_counts/clusters`；v1/v2 旧分支原样保留 |
| `ui/README.md` | 重写为 v3 / 135 / 三镜 / 4 views / 无 active/current/fixed；旧 44 明确标为回归 fixture |
| `ui/tests/real_model.test.mjs` | 改为 lens 为主语义；保留 `stateGroup` 兼容测试（不作 UI 分组依据）；新增 11 项 v3 lens 测试 |
| `ui/tests/three_lens.test.mjs` | 新增 13 项：冻结计数、legacy 不进三环、asserted_status 反事实、4 views、A7 grep |
| `ui/tests/three_lens.redfirst.mjs` | 新增 6 对 RED/GREEN |
| `test_reports/f37/hsg/three_lens/UI/probe_three_lens.py` | 新增 F40 入口 DOM 探针（短生命周期静态 server + Playwright，finally 关闭） |
| `test_reports/f37/hsg/three_lens/UI/run_node_tests.py` | 新增 F40 入口 node 测试包装（node 经 Python subprocess） |
| `test_reports/f37/hsg/three_lens/UI/test_serve_summary.py` | 新增 F40 入口 serve 测试：真实 `/api/summary`（v3）+ v1/v2 回归 + `state_counts/clusters` 投毒反证 |
| `test_reports/f37/hsg/three_lens/UI/make_fixture_v3.py`、`UI/_fixture_v3.json` | 合成 fixture（标注 `provenance.fixture=true`，仅供测试） |
| `test_reports/f37/hsg/three_lens/UI/REPORT.md`、`UI/shots/*`、`UI/evidence/*` | 本报告与证据 |

未写：`ui/real_snapshot.py`、`ui/data/real_snapshot.json`、`public/**`、`current-note.md`、f37 spec/tasks、documents、`.anchors/**`。

---

## 二、A1–A5：135 / 116 / 19 / 30·18·1 / 86（DOM 实读）

来源：`UI/evidence/run9/01_probe_three_lens.py/case_result.json`，39/39 checks PASS。

| 判据 | 期望 | DOM 实测 |
|---|---:|---:|
| A1 global | 135 | `data-lens-global=135`；`.claim` 节点 135 |
| A2 archive lens | 116 | `data-lens-archive=116`；archive 镜 `data-lens-visible=1` 计数 = `{closed:30, archived:86}` |
| A3 unclosed lens | 19 | `data-lens-unclosed=19`；`{open:18, unknown:1}` |
| A4 rings | 30 / 18 / 1 | `data-ring-closed=30 / data-ring-open=18 / data-ring-unknown=1`；顶栏读数同值 |
| A5 band | 86 | `data-archive-band=86`；`data-lane=archive-band` 节点 86；节点半径 `min=261.996 > 232`，三环 `max=232` → 带不在环内 |

其它 DOM 断言：中心文案 `本批`；三环成员 49 + 带 86 = 135；环半径 104/166/232。

---

## 三、A7：无 `active` / `current` / `fixed`

**发布面**（`constellation.html` 加载的唯一脚本链 = `src/constellation.js` + `src/real_model.js`）：

```text
grep -nE '\bactive\b|\bcurrent\b|\bfixed\b' ui/src/constellation.js
  → 2698:    area.style.position = "fixed";        # CSS 定位，非筛选取值
grep -nE '\bactive\b|\bcurrent\b|\bfixed\b|data-filter|现状' ui/constellation.html
  → 5 行，全部为 CSS `position:fixed`；无 现状
grep -nE 'FILTERS|data-filter|status_group|asserted_status|\.state\.S|stateGroup' ui/src/constellation.js
  → 仅第 9 行注释：legacy stateGroup 保留给 v1/v2 回归，不是 UI 分组
```

- 镜值只允许 `closed/open/unknown/archived` 与 `global/unclosed/archive`；DOM 中 `data-lens` 无 `active/current/fixed`。
- `data-filter` / `data-filter-count` / `FILTERS` / `status_group` / `data-state-group` 均为 0 命中（`UI/tests/three_lens.test.mjs` 断言失败即红）。
- **历史死代码说明**：`ui/src/main.js / state.js / scene.js / dom.js / layout.js` 属旧 H-10 页，`index.html` 已重定向到 `constellation.html`，发布链不加载；其中 `active` 是旧视图 tab 状态，非新 UI 的镜/过滤语义。`real_model.js` 中 `active/current/fixed` 仅出现在**拒绝字段守卫**（`FORBIDDEN_MEMBER_FIELDS`）与历史说明。

---

## 四、A8：`asserted_status` 不参与分类/环/计数

- 代码：`lensOf()` 只读 `member.status`；`assertRealSnapshot` v3 用 `lensOf` 校验 `member.lens`；UI 不再读取 `asserted_status`。
- 反事实（`three_lens.test.mjs`）：把真实快照全部 `asserted_status` 改成 `closed`，再改成 `archived`——`lensCounts` 两次均与改前 deepEqual。
- 反事实（`three_lens.redfirst.mjs` R4）：`lensOf({status:"archived", asserted_status:"closed"})` 错期望 `closed` → `AssertionError`。
- 正灵敏度：把 1 个 archived 成员的 `status` 改 closed → closed 环 +1、band −1、global 不变。

---

## 五、A9：三镜切换 / 4 views / 坐标不重排 / 归档带非环

| 断言 | 实测 |
|---|---|
| 镜按钮 | `[global, unclosed, archive]`，`aria-pressed` 单值；计数 135/19/116 |
| 未闭合镜 | 可见 19；`closed/archived` 可见数 = 0；`closed` 圆轨 `display:none`，`open/unknown` 可见 |
| 归档镜 | 可见 116；`open/unknown` 可见数 = 0；`closed` 圆轨可见，`open/unknown` 隐藏 |
| 坐标不重排 | 135 个 `transform` 在 global→unclosed→archive→global 后逐字相等 |
| 4 views | `全局/状态锚点/工艺锚点/其他锚点`；每 tab 计数按当前镜（global 135 = 122+5+8；unclosed 19 = 12+2+5，Python 从真实成员重算对比） |
| view 只改强调 | 选中 view 后 `emphasis=match` 数 = 该 view 计数，`match+dim = 135`（无删除） |
| 归档带非环 | 86 节点 `data-lane=archive-band`，半径 261.996…；环轨仅 104/166/232 三条 `circle.ring` |

---

## 六、测试与红先证

### A11 红先证（10 条 RED 全部 `AssertionError`）

node（`three_lens.redfirst.mjs`，6 对）：

1. R1 archived 计入 closed 环 → RED 失败 / GREEN `closed == 30`
2. R2 `FILTERS`/`current` 仍存在 → RED 失败 / GREEN 不存在
3. R3 archive 与 global 相等 → RED 失败 / GREEN `archive == 116`
4. R4 `asserted_status` 决定 lens → RED 失败 / GREEN lens 只随 status
5. R5 未支持 status 被静默猜测 → RED 失败 / GREEN 抛 `STATUS_UNSUPPORTED`
6. R6 归档带当第四环 → RED 失败 / GREEN `rings.archived === undefined`

DOM（`probe_three_lens.py`，4 条）：

1. D1 归档带落入环内（r ≤ 232）→ RED 失败
2. D2 切镜后坐标改变 → RED 失败
3. D3 未闭合镜 = 全局 135 → RED 失败
4. D4 `data-filter` 仍存在 → RED 失败

serve（`test_serve_summary.py`，3 条）：

1. S1 `global == 44` → RED 失败 / GREEN `135`
2. S2 summary 含 `active` → RED 失败 / GREEN 不存在
3. S3 closed 环 == archive 镜 116 → RED 失败 / GREEN `30`

### serve `/api/summary`（v3 + v1/v2 回归）

- 真实 v3 HTTP：`http://127.0.0.1:<ephemeral>/api/summary` → 200；
  `claims 135 / global 135 / unclosed 19 / archive 116 / rings {closed:30, open:18, unknown:1} / archive_band 86`；
  无 `active/settled/conflict`；`critical_clusters=[]`。
- 反证：把临时副本注入 `state_counts.S.settled=999` 与 critical `clusters` → 输出仍 135、clusters 仍 `[]`、无 `settled`
  （证明 v3 分支不读 `state_counts/clusters`）。
- v1/v2 回归：临时 v2 快照 → 旧结构 `settled/open/unknown/conflict` + critical clusters 不变，且无 v3 字段。

### 命令与结果（均经 F40 唯一入口）

```powershell
# node 套件（node 经 Python subprocess）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/three_lens/UI/run_node_tests.py `
  --evidence-dir test_reports/f37/hsg/three_lens/UI/evidence/run_node5 `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off `
  --json-out test_reports/f37/hsg/three_lens/UI/evidence/run_node5/summary.json
# → PASS；real_model 56/56、three_lens 13/13、redfirst 6 RED + 6 GREEN

# DOM 套件（短生命周期静态 server + Playwright，finally 关闭）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/three_lens/UI/probe_three_lens.py `
  --evidence-dir test_reports/f37/hsg/three_lens/UI/evidence/run9 `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off `
  --json-out test_reports/f37/hsg/three_lens/UI/evidence/run9/summary.json
# → PASS；39/39 checks，4/4 DOM RED

# serve /api/summary（v3 + v1/v2 回归）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/three_lens/UI/test_serve_summary.py `
  --evidence-dir test_reports/f37/hsg/three_lens/UI/evidence/run_serve1 `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off
# → PASS；17/17 checks，3/3 serve RED

# 既有组件级 vitest（未改 dist 契约，回归）
node ui/node_modules/vitest/vitest.mjs run --config ui/tests/vitest.v3.config.mjs
# → 2 files / 6 tests PASS
```

> `--whole-timeout-s 120`（非 300）：F40 对 >120s 需 `--approved-overrun`；本单案实测 ≈3.7s，120s 足以覆盖 ≤120s 纪律。

---

## 七、证据与哈希

- DOM 结论：`UI/evidence/run9/01_probe_three_lens.py/case_result.json`（39 checks + 4 redfirst）
- node 结论：`UI/evidence/node_suites.json`（rc 0 × 3）
- serve 结论：`UI/evidence/serve_summary.json`（17 checks + 3 redfirst）
- 适配器汇总：`UI/evidence/run9/summary.json`、`UI/evidence/run_node5/summary.json`、`UI/evidence/run_serve1/summary.json`
- 快照 / 发布面 sha256（全文）：
  - `real_snapshot.json` = `0f35104f7083febb02c3324f1cbc55a345ca94ba139d97852c526455af6af9a4`
  - `constellation.js` = `11c042bef0af30c28740b884fa944c8360b06bb2fa5c2e522aa62138fb7dc9d6`
  - `real_model.js` = `9f018823bf5005a0076426fef67a2073d7dbe42a4f16187104578aef05748d9b`
  - `constellation.html` = `1336a70a07934909ab7eb2a7726996b9e3c415b0a93e53eb0b52dacf9cdd31d6`
  - `serve.py` = `be974edea72da5e95be88b9d98fde420a96f1fdfad128d178fb24ec3530dec3a`
  - `README.md` = `05efeb81a18f65abdcad8d8999119baaf58b0ffcf67b0b592514d953c77c040a`

---

## 八、未闭合 / 阻塞 / 回退

- 未闭合：T3 独立复算（本报告不自审）；人类观感与最终签收；A6/root 属 T1 判据（本 UI 只消费）。
- 阻塞：无。
- 回退点：改动集中在 `ui/src/constellation.js`、`ui/src/real_model.js`、`ui/constellation.html`、`ui/serve.py`、`ui/README.md`、`ui/tests/**`；若不接受 v3 语义，回退这些文件即可（快照/生产者为 T1 写面，未动）。
- 本轮未改 producer / snapshot / public / current-note / .anchors。
- 残差：旧死代码 `ui/src/{main,state,scene,dom,layout}.js` 仍含旧视图 `active`（未被发布链加载）；`public/schema` 的 `active` 枚举清理仍是 s0601 候选，未改。
- 说明：`_fixture_v3.json` 为合成测试件（`provenance.fixture=true`），不得当真实快照或人类证据使用。
