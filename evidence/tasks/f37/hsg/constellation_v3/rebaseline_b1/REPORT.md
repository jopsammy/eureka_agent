# probe_v3 B1 重基线 — REPORT

> 角色：`probe_v3` 重基线叶（lelouch/Zero 下；逐字召回 `G0-zero-mask-meta-discipline-ritual`）。
> 边界：只改测试与其直属期望辅助；**未改** UI 产品代码 / H14 文档 / public / current-note / f37 四锚。
> 结论：**测试重基线完成，F40 GREEN 全 PASS**。10 条旧 FAIL 全部是 B1 发布前旧预期（D-T5），不是产品红。

## 1. 判定

| 项 | 结果 |
|---|---|
| `probe_v3.py` 与 B1 真相一致 | **是** |
| F40 GREEN | **PASS / 467 checks / 0 failed / 33 red-first / 0 failed** |
| 旧 10 FAIL | **10/10 已按 B1 真相重基线并通过** |
| 红先证 | **离线 7/7 RED_CONFIRMED** + **in-probe RED-R22..R27 全红证成立** |
| 产品改动 | **无（否）** |
| 残余 | H-14f 人类签收仍未发生（不属本叶范围）；未把任何产品红改写成 PASS |

## 2. 消费的 B1 真相

来源：`test_reports/f37/hsg/migration_v2/b1/B1_PUBLISH_REPORT.md` §9、`b1/publish/adapter_runs/probe_v3/probe_v3_result.json`、B1 snapshot。

- 44 篇 v2 已发布：`closed=30 / declared=13 / unverified=1`。
- v2 声明关系 **3 条**（仅 `s3a-power-control` → `s1-activation` / `s2-b-delegation` / `s2-continuity`，全 `depends_on`、全已解析）。
- 其余 43 篇 `relations=[]`；**demo 仍 10 条**（`relations_demo.json` 未变）。
- `f37-homura-s-gun` 状态纠正 `open→declared` → 属 open 组 → verdict `推进中`（**不是** closed/已完成）。

运行时快照与产物（本次 GREEN 的 preflight 与实际文件一致）：

| 项 | SHA-256 |
|---|---|
| `ui/data/real_snapshot.json` | `7cc6824bf8dcbc6e13ae27f90e35ddfec7c467a6c6857c3731c2eafbdd38d45d` |
| `ui/dist/index.js` | `3c467125f1e33cdd00c33acc1114306e11652154e5e3d308412be3c42cfb1d9d` |

## 3. 改动清单（仅测试）

文件：`test_reports/f37/hsg/constellation_v3/probe_v3.py`
新增离线红先证夹具：`test_reports/f37/hsg/constellation_v3/rebaseline_b1/redfirst_rebaseline.py`

新增/更新期望辅助（镜像页面纯逻辑，独立实现以防双源漂移）：

- `is_v2_snapshot` / `declared_relation_summary` / `v2_declared_line`：镜像 `real_model.js` 的 v2 relations 块读取。
- `member_declared_relations`：镜像 `real_model.js` 的 `memberRelations`（按 id / claim_id / anchor_id 匹配）。
- `dossier_relation_text`：镜像 `constellation.js#paintDossier` 的关联文案（v2 分支）。
- `relation_summary(stats, snapshot)`：镜像 `constellation.js#relationSummary` 的 stats 主行（v2 无关系时落到 `v2DeclaredLine`）。
- `load_expected` 增加 `declared` 摘要；GREEN 结果 `expected.declared = {total:3, resolved:3, unresolved:0, byType:{depends_on:3}}`。

新增断言（4 条）：

- `1440x900.verdict_demo_endpoint_declared_open`（`S=open(1)`，证明 verdict 变化的真相基础）
- `1440x900.stats_relations_declared`（`3 条声明关系（v2） · 已解析 3 / 未解析 0`）
- `demo_missing.real_declared_kept`（demo 缺失后 `declared=3 / real=3`）
- `relations.fixture_baseline`（real=3 declared、demo=10）

## 4. 旧 10 FAIL → 新预期映射

| # | check id | 旧预期（B1 前） | 新预期（B1 真相） | 依据 |
|---|---|---|---|---|
| 1 | `1440x900.relation_from_snapshot` | `5 条对象关系（样例） · 样例 5 / 真实 0 / 待正式录入` | `5 条对象关系（样例） · 样例 5 / 真实 0 / v2 声明 0 条` | 页面 v2 分支 `hasV2Declarations` 真→附加 `v2 声明 N 条` |
| 2 | `1440x900.verdict_demo_endpoint` | `已完成` | `推进中` | `f37-homura-s-gun` declared→open 组 |
| 3 | `1440x900.demo_nonendpoint_zero` | `0 条对象关系（本批尚未记录）` | `0 条对象关系（v2 未声明关系）` | v2 快照且该成员无声明关系 |
| 4 | `1440x900.stats_no_claim` | 全 `statsBody` 禁 `声明` | 仅允许合法行 `3 条声明关系（v2） · 已解析 3 / 未解析 0`；其余仍禁 `声明` | 法条收窄，不放宽其他禁用词 |
| 5 | `demo_missing.badge_real_zero` | `真实关系 0 · 暂无对象关系` | `真实关系 3` | demo 缺失不清零真实/v2 声明关系 |
| 6 | `demo_missing.zero_relation` | `0 条对象关系（本批尚未记录）` | `3 条对象关系（跨 4 个锚点） · depends_on 3` | 同上 |
| 7 | `relations.fixture_model` | real baseline=0，count=1 | baseline real=3 declared（demo 仍 10），夹具 +1 → count=4 / depends_on 4 | 保留 real/demo 分列 |
| 8 | `relations.fixture_dossier_…converge-s45-unified` | `0 条对象关系（本批尚未记录）` | `0 条对象关系（v2 未声明关系）` | 同上 v2 分支 |
| 9 | `relations.boundary_model` | baseline=0，count=2 | count=5 / depends_on 4 + refines 1（baseline 3 + 注入 2；ghost 仍 unresolved，self-loop 不计，跨视图去重） | 同上 |
| 10 | `relations.boundary_dossier_…f10-website-progress-tree` | `0 条对象关系（本批尚未记录）` | `0 条对象关系（v2 未声明关系）` | 同上 v2 分支 |

未放宽项：`relations.fixture_model` / `relations.boundary_model` 的 anchor 计数、ghost=0、self-loop=1、跨视图去重、`unresolved` 增量均保留并加强（新增 baseline delta 断言）。`stats_no_claim` 仅豁免 product 合法行，其余 `声明` 仍为红。

## 5. 红先证

### 5.1 离线两跑制（反事实 → 正向）

脚本：`rebaseline_b1/redfirst_rebaseline.py` → `redfirst_rebaseline_result.json`

结果：**RED_CONFIRMED，7/7**（每条：旧预期抛 `AssertionError`，新预期通过）。

| 用例 | RED | GREEN |
|---|---|---|
| `relation_from_snapshot.demo_endpoint` | ✅ 旧 v1 文案断言抛错 | ✅ 新 v2 文案 |
| `verdict.demo_endpoint.declared` | ✅ 旧 `已完成` 抛错 | ✅ 新 `推进中` |
| `demo_missing.badge_real_zero` | ✅ 旧 `真实关系 0` 抛错 | ✅ `真实关系 3` |
| `demo_missing.zero_relation` | ✅ 旧 `0 条…` 抛错 | ✅ `3 条对象关系…` |
| `demo_nonendpoint_zero.v2_copy` | ✅ 旧文案抛错 | ✅ v2 文案 |
| `relations.fixture_model.baseline_real` | ✅ 旧 `real=1` 抛错 | ✅ `real=3 / depends_on 3 / demo 10` |
| `stats_no_claim.narrowed` | ✅ 旧全禁 `声明` 抛错 | ✅ 收窄后通过 |

### 5.2 in-probe 红先证（真实 DOM 运行内）

GREEN 运行同轮内置 33 条 red-first，全部 `red as expected (AssertionError)`，其中本次变更直接相关：

- `RED-R22.stale_standalone_relation_copy`
- `RED-R23.v2_declared_suffix_missing`
- `RED-R24.demo_endpoint_still_closed`
- `RED-R25.demo_missing_zeroes_real_badge`
- `RED-R26.demo_missing_zeroes_real_relations`
- `RED-R27.stale_claim_word_ban`

## 6. F40 run

命令（唯一入口）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v3/probe_v3.py `
  --case-timeout-s 120 --whole-timeout-s 300 `
  --approved-overrun --approval-ref "f37/probe_v3-rebaseline-b1/leaf-dispatch" `
  --evidence-dir test_reports/f37/hsg/constellation_v3/evidence/rebaseline_b1
```

> `--approved-overrun` 是适配器对 `whole_timeout=300s (>120s)` 的既定审批门参数（派单已指定 300s 墙）；未改变 `case=120s`。

| 项 | 值 |
|---|---|
| run id | **`20261119T095313Z_13140`** |
| adapter counts | `PASS=1 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| wall | case 47.96s / whole 47.98s（≤120 / ≤300） |
| probe checks | **467 / 0 failed** |
| probe red-first | **33 / 0 failed** |
| resources | avail min 12869.8MB；child RSS max 445.6MB（≤1024）；adapter RSS max 28.6MB |
| orphans | `[]` |
| 脚本自墙 | page 10s / step 30s / whole 110s（未触发） |

证据：`evidence/rebaseline_b1/01_probe_v3.py/{result,time_wall,preflight,cmd,stdout.log,stderr.log,progress.txt,resources.json,orphans.json}`；探针自身 `probe_result_green.json` / `probe_redfirst_green.json`（从 `constellation_v3/result.json` / `redfirst.json` 复制留存）。

## 7. 是否动产品

**否。** 本叶只写：`probe_v3.py`、`rebaseline_b1/*`（报告/红先证/证据副本）。未改 `modules/`、`public/`、`.eureka/`、`current-note.md`、f37 四锚。
旁证：GREEN 运行时 `real_snapshot.json` 与 `dist/index.js` 的 SHA 与当前文件仍一致（见 §2），说明被测产物未变。
（注：并行 R17 臂在 `ui/src/*` 有较晚 mtime；本叶未写入，且页面加载的 `dist/index.js` 与运行时刻哈希一致。）

## 8. 未闭合 / 限制

1. **H-14f 人类签收未发生** → 不宣称 H-14 闭合（承接 B1 §1）。
2. 本叶仅重基线测试；未做 B2/B3 迁移、未做 43 篇 relation curation。
3. 8779 静态服务由本叶自起、按自身 PID 树精确关闭（`taskkill /PID 22048 /T /F`），端口已释放；未触碰 8781 的 R17 臂。
4. `src/*` 的并行臂活动不在本叶范围；若后续重建 `dist/index.js`，需以新 dist 复跑 GREEN（本次证据对应 `3c4671…`）。
