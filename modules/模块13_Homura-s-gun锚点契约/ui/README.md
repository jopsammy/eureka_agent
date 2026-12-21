# Homura-s-gun · 全局进展锚点星轨图（v3 · 计数随扫描推导）

只读前端：**不接产品运行时、不写公共契约目录与锚点状态目录、不跑 live**。
数据全部来自 producer 生成的 `ui/data/real_snapshot.json`（schema
`hsg-real-snapshot/v3`）。UI 不计算 fold / root / lens，只按快照原样投影。

> **当前版本：v3 三镜（2026-11-20）**。语义权威 = `test_reports/f37/hsg/three_lens/CONTRACT.md`。
> 旧的 44 篇 v2 快照只作回归 fixture（`test_reports/f37/hsg/three_lens/PRODUCER/fixture_v2_44.json`），
> 页面默认数据 = 三语料全量扫描的 v3 快照（篇数随扫描推导；2026-11-20 批次为 135）。

## 1. 数据源（唯一）

| 项 | 值 |
|---|---|
| 文件 | `modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json` |
| schema | `hsg-real-snapshot/v3` |
| 默认规模 | 全量三语料扫描（`documents = claims = len(members)`；2026-11-20 批次为 135） |
| 写者 | **只有** producer `ui/real_snapshot.py`（UI 只读） |
| 读取 | `fetch('./data/real_snapshot.json', {cache:'no-store'})` |

三语料（`f701 5 / legacy 86 / h14 44`）。`lens` 由 `status` **唯一**推导：

| status | lens | 位置 |
|---|---|---|
| `closed` | `closed` | 闭合环 `r=104` |
| `declared` / `reopened` | `open` | 未闭合环 `r=166` |
| `unverified` | `unknown` | 不可判定环 `r=232` |
| `archived` | `archived` | 归档带（`r>232`，**不是第四环**） |
| 其他 | — | 整轮拒绝（`STATUS_UNSUPPORTED`），不猜测 |

计数口径：**由当前扫描的机械头机械推导**，不在 producer 里冻结：
`global = closed + open + unknown + archived`；`archive lens = closed + archived`；`unclosed lens = open + unknown`。

> 历史交付证据（2026-11-20 批次）：`global 135 = closed 30 / open 18 / unknown 1 / archived 86`、
> `archive lens 116`、`unclosed lens 19`。这是**批次证据，不是 live 刷新门**——锚点 `status` 变化
> 会移动这些数字而**不拒绝刷新**（2026-12-10 解耦，见 `CONTRACT.md §十`）。

- **`active` / `current` / `fixed` 已永久删除**：快照、UI、summary 均无此三类镜/过滤/计数/文案。
- **`asserted_status` 只是散文**：可原样展示，但**不参与**分类、环位置、计数（UI 当前不读取）。
- v3 **不提供** `state / state_counts / clusters / views`；UI 与 `/api/summary` 都不依赖它们。
  （`state.S` 的 `stateGroup` 仅保留为 v1/v2 回归测试兼容，不是 UI 分组依据。）

## 2. 页面语义

- **同一画布三镜**（切换只改显隐/强调，不换图）：
  - 全局：三环（`closed / open / unknown`）+ 归档带
  - 未闭合：只显示 `open / unknown` 环
  - 归档：闭合环 + 归档带（具体数值由当前扫描成员的 `lens` 推导）
- **4 个 family 视图**：`全局 / 状态锚点 / 工艺锚点 / 其他锚点`；视图计数按当前镜统计，
  切视图只改 emphasis（`is-dimmed`），不删除节点、不改坐标。
- **坐标不重排**：每个 member 在所属 lane 内的角度/半径由全量成员 + id 排序确定性固定；
  切镜/切视图只改变 `data-lens-visible` / `data-emphasis`。
- **归档带**：外圈 `archived` 成员逐个 `data-lane="archive-band"` 标记（半径 `262`），不计入三环。
- 中心文案固定「本批」；环名不带计数。
- 状态展示只用 `member.lens` / `member.status`；不允许用 `asserted_status` 反推。
- 保留：卷宗（身份/关联/进展/依据）、正文摘录、收纳/展开、iframe ↔ 宿主协议、
  `sourcesOf` 双读、Markdown 安全渲染。关系图仅作展示，不参与分组。

## 3. producer 用法

```powershell
python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py
```

- 默认扫描三语料（`f701` / `legacy` / `h14`）全部 `.md`，篇数由扫描推导；链：
  `extractors.header_declared.extract_declared → core.api.AnchorLeaf →
   core.merkle.merkle_root(sorted(leaves, key=(anchor_id, generation))) → ui/data/real_snapshot.json`。
- `root` 覆盖全部成员（含 archived），`root_leaf_count == len(members)`；三镜不各自求 root。
- 退出码：`0` 成功；`2` 整轮拒绝（结构化错误码，如 `STATUS_UNSUPPORTED`）；
  `3` selfcheck / 红先证断言失败。**不产生部分输出。**
- 测试/回归细节与拒绝码沿用 producer 自身文档；UI 侧不重复实现。

## 4. 启动与本地端点

```powershell
python modules/模块13_Homura-s-gun锚点契约/ui/serve.py
# http://127.0.0.1:8779/  -> 302 到产品页
```

`serve.py` 服务**仓库根**（文档/证据链接为仓库相对路径），只监听 `127.0.0.1`，默认端口 `8779`
（`--port` / `--host` 可改），无外部依赖。

| 方法 / 路径 | 行为 |
|---|---|
| `GET /api/summary` | 按快照 schema 投影；缺失/损坏 → 503；带 `Access-Control-Allow-Origin: *` |
| `POST /api/refresh` | **单飞**执行 `python ui/real_snapshot.py --quiet`；202 running / 409 已有任务；非本机 Origin → 403 |
| `GET /api/refresh` | 当前/最近任务状态；无任务 → 204 |
| `GET /api/hsg/snapshot` | 只读代理桥的 live snapshot（`?source=prokaryon` 时使用） |

**v3 `/api/summary` 输出**（只读 `counts` / `lens` / `members`）。以下为**示例**
（数值取自 2026-11-20 批次；live 值随当前扫描变化，**不得当作刷新门**）：

```json
{
  "schema": "hsg-summary/v1",
  "scope": "f37/homura-s-gun+legacy+f701",
  "generated_at": "<ISO8601>",
  "claims": 135,
  "global": 135,
  "unclosed": 19,
  "archive": 116,
  "rings": {"closed": 30, "open": 18, "unknown": 1},
  "archive_band": 86,
  "critical_clusters": []
}
```

- 不输出 `active` / `settled` / `conflict`，不读 `state_counts` / `clusters`。
- 附带 `closed/open/unknown` 三个**消费兼容别名**（= rings 同值），供既有
  `HsgEntry/HsgButton` 触发条读取，不是旧 `settled` 语义。
- **v1/v2 旧分支保持不变**（`settled/open/unknown/conflict` + `clusters` 投影），供旧快照回归。

## 5. 测试与证据

正式执行一律经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`（本机 node 经
Python `subprocess` 调用）。

```powershell
# 纯函数 + 契约测试（node:test）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/three_lens/UI/run_node_tests.py `
  --evidence-dir test_reports/f37/hsg/three_lens/UI/evidence/run_node5 `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off

# 真实 v3 快照 DOM 三镜断言 + 截图
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/three_lens/UI/probe_three_lens.py `
  --evidence-dir test_reports/f37/hsg/three_lens/UI/evidence/run9 `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off

# /api/summary v3 + v1/v2 回归
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/three_lens/UI/test_serve_summary.py `
  --evidence-dir test_reports/f37/hsg/three_lens/UI/evidence/run_serve1 `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off
```

组件级回归：`node ui/node_modules/vitest/vitest.mjs run --config ui/tests/vitest.v3.config.mjs`
（`dist/index.js` 的 HsgButton，不涉及页面语义）。

## 6. 边界与未闭合项

- 只读：不写锚点状态目录 / 公共契约目录 / 产品运行时，不跑 live / dev / Electron / Cherry。
- 不改 `core/**`、`views/**`、`extractors/**`、`validators/**`；不改 producer 与快照。
- 归档带是视觉带，不是第四环；`archived` 永不进入三环计数。
- `public/` 契约变更（如 `active` 枚举清理）只登记 s0601 候选，不由本 UI 直接改写。
- **不宣称 F37 / W5 / 产品化闭合**；组内闭合由组 lead 收口，人类裁决独立存在。
