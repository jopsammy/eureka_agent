# three_lens · T3 独立验证报告（VERIFY）

> 角色：**T3 独立验证叶**（独立验证叶，不得由 T1/T2 自审）
> 强制召回：本节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch，role=leaf）；本节点**未拉起子节点** ⇒ `task_id: none`。
> 输入契约：`test_reports/f37/hsg/three_lens/CONTRACT.md`（**已逐字读原文**；f37 四锚 `spec/topology/tasks/checklist` 经关键字核查**不含 three_lens 判据**，本叶的任务级约束 = CONTRACT + 派发 prompt）。
> 性质：**叶级独立复算，非全局闭合**；不代签人类门、不改 producer / `ui/src/**` / `ui/constellation.html` / `ui/data/**` / CONTRACT / T1/T2 报告。

---

## 一、方法与独立性（相对 T1/T2）

| 维度 | T1/T2 的做法（我不采信其结论） | T3 的独立做法 |
|---|---|---|
| 语料扫描 | `ui/real_snapshot.py` + `extractors.header_declared` | `VERIFY/verify_channel_a.py` **自己**按行解析 `anchor-header` 围栏 + 校验「首个围栏/可选 front matter+至多一个 H1」位置；**不 import** producer / extractor |
| 分类 | producer 的 `status→lens` | 本脚本**独立实现**同一机械映射；分类只读 `status`，`asserted_status` 只作散文携带 |
| Merkle root | `core.merkle` | 本脚本**自实现** RFC6962 `leaf_hash=sha256(0x00‖payload)` / `node_hash=sha256(0x01‖l‖r)` / `MTH`（k=最大 2 的幂）；`core.merkle` 仅作**第二源对照** |
| UI | T2 `probe_three_lens.py` | `VERIFY/verify_channel_b.py` **自己写** Playwright headless 探针；短生命周期 `127.0.0.1:<随机端口>` 静态服务（`finally` 关闭），**不连** 8779 长期实例、不启 dev/桥/核；**不调用** T2 探针 |
| A8 | T2 node 测试 | 自己的 `_a8_lens_check.mjs` 经 Python `subprocess` 调 `node.exe` 独立 `import ui/src/real_model.js` 的 `lensOf` |

**证据边界**：两个通道的正式执行/复跑均经 F40 唯一入口；直跑仅用于调试，不作证据。

---

## 二、独立复算结果（先算再比）

| 指标 | 独立实测 | 结论 |
|---|---:|---|
| global documents/claims | **135** | 成立 |
| rings closed/open/unknown | **30 / 18 / 1** | 成立 |
| archive band（legacy `archived`） | **86** | 成立 |
| archive lens（closed 30 + archived 86） | **116** | 成立 |
| unclosed lens（open 18 + unknown 1） | **19** | 成立 |
| by_status | **closed 30 / declared 18 / archived 86 / unverified 1** | 成立 |
| corpus | **f701 5 / legacy 86 / h14 44** | 成立 |
| legacy 不进三环 | 86 条全部 `status=archived`、`lens=archived` | 成立 |
| root | `sha256:d7c02b2576043edcb97bf2a3ec4a055896f752c55a4efec7be3e808766525928` | 成立（自算 = 快照 = `root.json`） |
| root_leaf_count | **135** | 成立 |
| 第二源 `core.merkle.merkle_root` | 与自算 root 逐字一致 | 成立 |

补充独立核对（全部成立）：
- 快照 `schema=hsg-real-snapshot/v3`、`members=135`；135 个 member 的 `status→lens` 全部与我的独立推导一致；`family/doc_kind` 机械映射一致。
- `PRODUCER/counts.json` 与 `PRODUCER/root.json` 与独立结果一致；`root.json` 顶层键 = `{root, leaf_count, ordering, corpora, members}`，**无 lens 子 root**；135 条 `leaf_hash` 与我的自算逐条一致。
- 旧 `fixture_v2_44.json` 存在：`schema=hsg-real-snapshot/v2`、`members=44`（仅回归）。
- producer 默认：`python ui/real_snapshot.py --no-write --quiet` → `documents=135`、`written=null`、root 同值（默认**不是** 44）。

---

## 三、通道 A（机械化，独立）— `PASS`

- 脚本：`test_reports/f37/hsg/three_lens/VERIFY/verify_channel_a.py`
- 结果：`VERIFY/channel_a.json` — **38/38 checks PASS，overall=`PASS`**
- 正式执行（F40 唯一入口，`--mdlt-gate off`，120s/120s，`--no-window`）：
  - `VERIFY/evidence/run_channel_a_20261120_181624/summary.json`
  - `exit=0`、`counts={PASS:1,FAIL:0,BLOCKED:0,UNDECIDABLE:0}`、`total_wall=1.667s`、`verdict_conflicts=0`

关键判据：
- **A1–A5 / A6**：135 / 116 / 19 / 30·18·1 / 86、root、`root_leaf_count=135` 全部由独立扫描与独立 MTH 复算成立。
- **A7**：快照 JSON 任意深度字段名无 `active*`/`current`/`fixed`；发布链模块图恰为 `{constellation.js, real_model.js}`；`data-filter`=0、`data-lens(-count)` 无 `active/current/fixed`；`LENS_VIEWS` 与 `LENSES` 恰为 `global/unclosed/archive`。
- **A8**（node 独立 import `lensOf`）：
  - `{status:'archived', asserted_status:'closed'}` → `archived`
  - `{status:'declared', asserted_status:'closed'}` → `open`
  - `{status:'unverified', asserted_status:'已闭合'}` → `unknown`
  - 反事实 `{status:'active'}` → 抛错（`STATUS_UNSUPPORTED`，不猜测）
- **RED（反事实至少 2 条）**：
  - `RED_archived_counted_as_closed`：归档计入闭合环 → rings 变为 `{closed:116,...}`，检测器判红（`detected=true`）。
  - `RED_asserted_status_classification`：改用 `asserted_status` 分类 → 至少 1 个 archived 成员被错误移出，检测器判红（`detected=true`）。

---

## 四、通道 B（真实静态 UI DOM，独立）— `PASS`

- 脚本：`test_reports/f37/hsg/three_lens/VERIFY/verify_channel_b.py`
- 结果：`VERIFY/channel_b.json` — **35/35 checks PASS，overall=`PASS`**；阶段 `P0/P1/P2/P3` 均 `done`
- 正式执行（F40 唯一入口）：
  - `VERIFY/evidence/run_channel_b_20261120_181631/summary.json`
  - `exit=0`、`counts={PASS:1,FAIL:0,BLOCKED:0,UNDECIDABLE:0}`、`total_wall=16.172s`；`child_rss_mb_max=385.672 < 1024`；`avail_mb_min=13724.4 > 6144`
- 截图：`VERIFY/shots/global.png`、`unclosed.png`、`archive.png`（真实 `ui/data/real_snapshot.json`）

关键判据（真实 DOM 实读）：
- 镜按钮恰为 `global/unclosed/archive`；计数 **135 / 19 / 116**。
- 全局 `data-ring-closed/open/unknown = 30/18/1`、`data-archive-band=86`；DOM 实抓 135 个 claim，`{closed:30,open:18,unknown:1,archived:86}`。
- 三环半径 **104 / 166 / 232**；归档带节点 86 条 `data-lane=archive-band`，带标签半径 **288 > 232**；环轨只有 3 条 `circle[data-ring]` 且 `r≤232` ⇒ **归档带不是第四环**。
- 未闭合镜：可见 `{open:18, unknown:1}`、总计 **19**；`closed` 环与归档带隐藏。
- 归档镜：可见 `{closed:30, archived:86}`、总计 **116**；`open/unknown` 环隐藏。
- 坐标不重排：135 个 `transform` 在 global→unclosed→archive 三态**逐字相同**（报告样本 10 个）。
- 4 个 family view 存在：`global/state/craft/other`；无 `active/current/fixed` 控件、无 `data-filter`、页面文本无「活跃」。
- `asserted_status` 不参与环定位：`constellation.js` 无 `asserted_status` 引用；135 个节点的 `status→lens` 与「半径桶（closed≈104/open≈166/unknown≈232/archived≈262）」全部一致。
- **器械自检**：reload 后 `performance.timeOrigin` 改变（PASS）；DOM 锚点 138 个 > 0（PASS）；静态 server 在 `finally` 关闭、线程退出（PASS）。

---

## 五、与 T1/T2 的差异 / 交叉核对

**结论层面无差异**：T1 报告的 135/116/19/30·18·1/86 与 root、T2 报告的 DOM 结论（39/39 PASS）均被我独立复算/实读成立。

- **构建物哈希（我独立重算，与 T2 §七 逐字一致 ⇒ 无漂移）**：
  - `real_snapshot.json` `0f35104f…af9a4`；`constellation.js` `11c042be…7dc9d6`；`real_model.js` `9f018823…5748d9b`；`constellation.html` `1336a70a…9cdd31d6`；`serve.py` `be974ede…30dec3a`；`README.md` `05efeb81…7c040a`。
- **T1 遗留项已由 T2 化解**：T1 R-1（`real_model.js` 只认 v1/v2）与 R-3（`serve.py` 拒绝 v3）在现行文件中均已修复（`ACCEPTED_SCHEMAS` 含 v3；`ALLOWED_SNAPSHOT_SCHEMAS` 含 `hsg-real-snapshot/v3`）。我的通道 B 走的是 `constellation.html + constellation.js + real_model.js` 静态发布链，**不经过 `serve.py`**；`serve.py` 的 v3 能力我只做了静态核对，未在本次通道 B 的动态路径中行使。
- **T1 R-2（文本层 `current`）**：我的 A7 判据与契约一致，**只拦字段名**；快照内 `asserted_status` 散文中的 `current-note.md` 属允许原样投影，未判红。
- **粒度差异（非结论差异）**：T2 探针 39 checks、截图 1440×900；T3 探针 35 checks、截图 1280×800。两边对同一语义（三镜计数/半径/坐标/无 active）独立得出一致结果。
- **不可判定项：无**。BLOCKED：无。

---

## 六、`active` / `current` / `fixed` 结论（新快照/发布链 vs 历史死代码）

**新数据与新发布链 = 干净**：
- 新快照 `ui/data/real_snapshot.json`：任意深度**字段名** 0 个 `active*`/`current`/`fixed`；member 的 `lens/status/family/corpus/doc_kind` 无禁用标签。
- 发布链（`constellation.html` 唯一 `<script type="module">` → `src/constellation.js` → `src/real_model.js`）：无 `active/current/fixed` 镜 / 过滤 / 计数 / label；`data-filter`=0；`data-lens` 取值域仅 `global/unclosed/archive` 与 `closed/open/unknown/archived`。
- 发布链中仅存的字面命中均为**非语义**：CSS `position:fixed`（html 5 处 / constellation.js 1 处）、`real_model.js` 的 `FORBIDDEN_MEMBER_FIELDS=["active","current","fixed"]` **拒绝字段守卫**与「已删除」注释。

**历史死代码 / 非发布链（仍含旧词，未被新链路加载，不清算、如实登记）**：
- `ui/src/dom.js / scene.js / state.js / main.js`（旧 H-10 页，发布链不 import）；`ui/index.html`（重定向页）。
- `ui/dist/**`（旧构建产物，含 `active`/`活跃` 文本）、`ui/react/**`（旧 React 投影）。
- `ui/h14_snapshot.py`、`ui/live_snapshot.py`（旧 v1/v2 producer 语义，默认链不走）。
- `ui/serve.py`：仅注释/变量名命中（`current`），v3 分支不输出 `active/settled/conflict`。
- `ui/real_snapshot.py`：命中为禁止字段守卫、注释与 red-first 的 `status="active"` 注入；不是输出语义。
- `ui/tests/**`：测试内对禁用词的断言/反事实。

> 判读：**A7 的「无 active/current/fixed」在新快照与发布链上成立**；历史死代码中的命中属**待清理的旧资产**，不是本次三镜语义的复活。若组级要求清理死代码或把 `public/schema` 的 `active` 枚举一并处理，应另立清理任务（`public/schema` 变更须走 s0601，不在本叶写面）。

---

## 七、四值结论

| 通道 | 判定 | 依据 |
|---|---|---|
| A（过饱和机械化，独立） | **PASS** | 38/38 checks；独立扫描 + 独立 RFC6962 root + 快照/counts/root.json 全等 + A7/A8 + 2 条 RED |
| B（MDLT 静态 UI DOM，独立） | **PASS** | 35/35 checks；真实快照 + 三镜/半径/归档带/坐标/4 views + 器械自检 + server 清理 |
| BLOCKED | **无** | 前置/资源/实例均满足 |
| UNDECIDABLE | **无** | 判据均可观测 |

**本结论仅为叶级独立验证，不构成全局闭合，不代签人类门。**

---

## 八、未完成 / 残差 / 回退

1. **未做（越界）**：未改动 producer、`ui/**`、快照、CONTRACT、T1/T2 报告；未启动 dev/桥/核；未连 8779 实例。
2. **历史死代码**：`ui/src/{main,state,scene,dom}.js`、`ui/react/**`、`ui/dist/**`、`ui/h14_snapshot.py`、`ui/live_snapshot.py` 仍含旧 `active`（非发布链）。清理归后续任务。
3. **`public/schema` 的 `active` 枚举清理**：仅登记 s0601 候选，未写。
4. **`serve.py` 路径**：本次仅静态核对 v3 接入；动态 `/api/summary` 未在本叶通道 B 中行使（T2 已另证）。若要求发布面必须经 `serve.py`，可另立一条 serve 活测。
5. **人类观感 / 最终签收**：未做（机器不可替代）。
6. **回退点**：本叶只新增 `VERIFY/**`，无产品代码可回退；如需复跑，删除 `VERIFY/evidence/<run>` 后重经 F40 即可（脚本幂等，不改快照）。

---

## 九、三段交接

- **工程过程**：读 CONTRACT → 独立实现 header 解析 / RFC6962 / 分组 → 调试直跑 → 通道 A 经 F40 正式跑（38/38 PASS）→ 独立 Playwright 探针 → 通道 B 经 F40 正式跑（35/35 PASS）→ 与 T1/T2 交叉核对（编号/哈希/残差）→ 落 `REPORT.md`。
- **交接状态**：T3 交付物已落盘并自证；**本叶范围 `已闭合`**；全局闭合、人类签收、死代码清理、s0601 枚举清理 = 未闭合（显式登记，不沉默）。
- **最终结果**：135 / 116 / 19 / 30·18·1 / 86、root `d7c02b25…525928`、`root_leaf_count=135` 逐项成立；通道 A `PASS`、通道 B `PASS`；无 BLOCKED / UNDECIDABLE。

### 交付物索引

```text
test_reports/f37/hsg/three_lens/VERIFY/
  REPORT.md                 ← 本文件
  verify_channel_a.py       ← 通道 A 独立脚本（自实现 header/MTH）
  _a8_lens_check.mjs        ← A8 独立 node 探针
  channel_a.json            ← 38 checks（overall PASS）
  verify_channel_b.py       ← 通道 B 独立 Playwright 探针
  channel_b.json            ← 35 checks + P0–P3（overall PASS）
  shots/{global,unclosed,archive}.png
  evidence/run_channel_a_20261120_181624/**
  evidence/run_channel_b_20261120_181631/**
```
