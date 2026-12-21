---
timestamp: "2026-11-18 13:45:00"
issue_id: "模块13-20261118-04"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/constellation.html"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/README.md"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/probe_v1.py"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/result.json"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/evidence_p1fix2_final/**"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/evidence_p1fix2/**"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/rollback/20261118_post_p1fix_pre_focusfix/**"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/04_fix_report.md"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/REPORT.md"
affected_modules: ["模块13"]
---

# 04 · 模块13 锚点星座 V1 · P1 修复报告（P1-1 / P1-2 两轮）

> **性质**：实现叶修复报告。对象 = `03_independent_verification.md` §6 / §10 的 **P1-1（标签遮挡其它宝石点）** 与 **P1-2（选中已闭合对象无焦点身份 / 焦点标签点击误开）**。
> **边界**：未改 `ui/data/real_snapshot.json`、producer、`ui/react/**`、`HsgEntry`/Cherry、`public/`、`.eureka/`、四锚、`styles.css`；未启停 dev / 核 / 桥。**未修改 `03_independent_verification.md`**（保持独立验证方文档的独立性），本轮修复留痕 = 本文 + `REPORT.md` §8/§9。

---

## 0. 结论（最终形态）

- **P1-1 已修复并保持**：标签放置拒绝条件含「标签矩形不得与其它 claim 的 `.star-hit` 命中圈相交」+「标签中心不得落入 `nearestClaim()` 的 16px 半径」。1440 / 1024 / 760 的 label-vs-claim 覆盖对数 = **0 / 0 / 0**，独立验证方同式（`.star` 中心）也 = **0 / 0 / 0**；标签中心点击 **0 次误开**；标签-标签 0 重叠；预算内标签 3 / 3 / 0。
- **P1-2 已修复（第二轮改形态）**：焦点身份**不再放在画布点云上**，改为画布外固定徽标 `#focusBadge[data-label-focus]`（mapwrap 左下角，`pointer-events:none`，文本「焦点 · <subject.id>」）。选中任意 claim（含 closed）恒显示，取消/关闭卷宗消失，折叠态隐藏；不计预算。徽标与**所有** claim 的 16px 命中圈不相交（1440/1024/760 实测 covers = 0/0/0）；点击徽标中心不打开任何对象、不改变选中（1440/1024 实测；760 徽标在既有全屏卷宗之后，`elementFromPoint` 未落在任何画布 claim）。
- **命中半径单一常量**：`CLICK_HIT_RADIUS_PX = 16`（`constellation.js`）同时供 `nearestClaim()` 与标签中心判据使用，并经 `#app[data-click-hit-radius]` 暴露；探针从该属性读取（断言 16），不再写第二份半径。
- **F40**：`probe_v1.py` 经唯一入口 **PASS**（195 断言、0 失败、10 条红先证全红、16.8 s、`orphans=[]`）。
- **残余**：无 P0/P1；760 下全屏卷宗遮住画布徽标（V1 既有 D9 行为，未改），徽标存在性与文本由 DOM 断言保证；身份在 760 由卷宗标题可见。

---

## 1. 修复历史（保留首轮，避免抹掉演进）

| 轮 | P1-2 形态 | 复验结果 | 处置 |
|---|---|---|---|
| 第一轮 | 画布内 SVG 焦点标签（`#labelLayer text[data-label-focus]`）；四槽全冲突时按「覆盖最少」兜底 | 焦点存在且文本正确，但**点击焦点标签中心打开了 `converge-s45-render-alignment`**（中心距 11.2 px < `nearestClaim` 的 16 px） | **已废弃**：不再有 SVG 焦点标签，不再有「覆盖最少」兜底 |
| 第二轮（本轮） | 画布外固定徽标 `#focusBadge`（`pointer-events:none`），不参与点云 | 徽标 covers 0/0/0；徽标中心点击不改选中、不打开对象 | **现行** |

> 首轮缺陷根因（保留原文）：焦点标签放置拒绝半径（约 9.5 px）与点击兜底半径（16 px）不一致，且「覆盖最少」仍允许覆盖可点击点。第二轮用「移到画布外」从结构上消除该不一致，而不是继续调半径。

---

## 2. 改动点

### 2.1 `ui/src/constellation.js`

| 位置 | 改动 |
|---|---|
| 顶部常量 | 新增 `const CLICK_HIT_RADIUS_PX = 16;`；DOM 引用就绪后写 `app.dataset.clickHitRadius = String(CLICK_HIT_RADIUS_PX)`（单一来源，供放置判据与探针读取）。 |
| `pickLabelSlot()` | 拒绝条件新增：**标签矩形中心** 与任一其它 claim 中心的距离必须 ≥ `options.clickRadius`（= 16）。即标签中心绝不落入 `nearestClaim()` 的兜底半径，点击标签中心不会改开邻近对象。原有「矩形（外扩 2 px）不与其他 `.star-hit` 命中圈相交」保留（P1-1）。移除 `strict/relaxed` 双模式与「覆盖最少」分支——所有标签只走同一严格判据，放不下就不显示。 |
| `mountLabel()` | 参数 `isFocus` → `isSelected`：只影响 `is-selected` 样式，**不再写 `data-label-focus`**；画布内不再存在焦点标签。 |
| `placeLabels()` | 只放置预算内「需要看」标签；不再为选中对象追加画布标签、不再改写预算计数。 |
| `renderFocusBadge()`（新增） | 选中 claim（任意状态）且展开态 → `#focusBadge` 显示「焦点 · subject.id」、`data-label-focus="1"`、`data-label-focus-claim=<member id>`、`data-label-focus-shown=1`；否则隐藏并移除标记、`data-label-focus-shown=0`。 |
| `layout()` | 末尾追加 `renderFocusBadge()`（选中/关闭/折叠/缩放均经 `layout()` 更新）。 |
| 空白点击 | `nearestClaim(..., CLICK_HIT_RADIUS_PX)`（常量替换原内联 `16`）。 |

### 2.2 `ui/constellation.html`

- `.overlay` 内新增 `<div class="focus-badge" id="focusBadge" data-label-focus-claim="" hidden></div>`（画布外固定位，位于 mapwrap 左下角、点云之外）。
- 新增 `.focus-badge` 样式：`position:absolute;left:20px;bottom:18px`，琥珀色左边条，`pointer-events:none`，`max-width:min(420px,calc(100% - 40px))`，`[hidden]{display:none}`。
- 未改 `styles.css`（全部样式仍内联在本 HTML 的 `<style>`）。

### 2.3 `ui/README.md`

标签段拆为两条硬事实：①预算标签的拒绝条件（含命中圈 + 16px 中心半径）；②焦点身份 = 画布外 `#focusBadge`，不覆盖命中圈、不计预算、取消后消失。

### 2.4 `probe_v1.py`（探针断言，非产品）

- 新增 `measure_focus(page)`：读 `#app[data-click-hit-radius]`，测 `[data-label-focus]` 数量 / 文本 / pointer-events / 预算计数 / 徽标矩形与**所有 claim 的 16px 圆**相交数 / 徽标中心下的画布 claim。
- 新增 `select_closed(page)`；1440/1024/760 三视口均执行「切全部 → 选任一 closed → 量徽标 → 截图 → 关闭 → 徽标归零」。
- 1440 额外：点击徽标中心 → 选中与卷宗名不变；1024 同样（地图可见）；760 记录 `under=None`（全屏卷宗状态下徽标居中不可落在 claim）。
- 初始态新增 `no_focus_identity_without_selection`、`click_radius_shared_constant`。
- 红先证：RED-D 改为 `[data-label-focus]`；新增 RED-I（徽标覆盖 16px 圆数 = 1 反事实）、RED-J（徽标点击改选中反事实）；原有 RED-C/E/F/G/H 保留。

---

## 3. 修复前后数据

### 3.1 P1-1：label-vs-claim 覆盖对数（保持 0）

| 视口 | 首轮修复前（`03` §6） | 本轮修复后 |
|---|---|---|
| 1440×900 | 4 对 | **0 对**（实际命中半径圆-矩形；`.star` 中心公式同为 0） |
| 1024×768 | 2 对 | **0 对**（两种公式均 0） |
| 760×900 | 0 对 | 0 对（预算 0） |
| 1440 + 卷宗打开（画布变窄） | 未测 | **0 对** |

标签数/预算 = **3/6、3/4、0/0**（未用「减到 0」规避；探针有 ≥1280 时 ≥1 的守卫）。标签中心点击误开 = **0**。

### 3.2 P1-2：焦点身份

| 项 | 首轮（SVG 焦点标签） | 本轮（画布外徽标） |
|---|---|---|
| 形态 | `#labelLayer text[data-label-focus]`（点云内） | `#focusBadge[data-label-focus]`（画布外，mapwrap 左下） |
| 文本 | `converge-s3a-runtime` | `焦点 · converge-s3a-runtime` |
| 与其它 claim 16px 圆相交数 | **可 >0**（兜底覆盖；复验点击误开 `converge-s45-render-alignment`） | **0 / 0 / 0**（1440/1024/760） |
| 点击焦点中心 | **误开 `converge-s45-render-alignment`**（中心距 11.2 px） | **不打开任何对象、选中不变**（1440/1024 实测；760 `under=None`） |
| 预算计数 | 不计入（`shown` 不变） | 不计入（`shown` 3→3；1024 2→2；760 0→0） |
| 取消/关闭后 | 0 | 0；`data-label-focus-shown` 复位 0 |
| 折叠态 | 清空 | `renderFocusBadge` 隐藏（`[data-label-focus]` = 0） |

徽标中心实测：1440 = (380.0, 870.9)，1024 = (334.0, 738.9)；两者 `elementFromPoint` 下均无画布 claim。

---

## 4. 验证

### 4.1 语法

```powershell
python -c "import subprocess,shutil;print(subprocess.run([shutil.which('node'),'--check',r'modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js']).returncode)"
# -> 0
```

### 4.2 F40 唯一入口（最终轮）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/probe_v1.py `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence_p1fix2_final
```

| 项 | 值 |
|---|---|
| adapter 状态 | **PASS**（`counts={'PASS':1}`，rc=0） |
| 总耗时 | 16.84 s（case 120 / whole 120 / step 30 / stall 30；`wall_violation=false`，`natural_exit`） |
| 断言 | **195 条，0 失败** |
| 红先证 | **10 条全部按预期抛 `AssertionError`** |
| console / pageerror | 三视口均 0 |
| 清理 | `orphans: []` |

证据：`evidence_p1fix2_final/**`、`result.json`、`evidence_p1fix2/result_p1fix2.json`（同轮副本）。该 adapter 目录被复跑 3 次（05:35 / 05:37 / 05:42，均 PASS，`adapter.log` 三段）；按 case 的证据文件为最终轮所写。

### 4.3 红先证（本轮）

| id | 反事实断言 | 实测 | 结果 |
|---|---|---|---|
| RED-C | label-vs-claim 覆盖数 = 1 | 0 | AssertionError ✓ |
| RED-D | 无选中时 `[data-label-focus]` = 1 | 0 | AssertionError ✓ |
| RED-E | 标签点击误开数 = 1 | 0 | AssertionError ✓ |
| RED-F | 焦点使预算计数 +1 | 3 → 3 | AssertionError ✓ |
| RED-G | 关闭卷宗后 `[data-label-focus]` = 1 | 0 | AssertionError ✓ |
| RED-H | 1440 标签数 = 0 | 3 | AssertionError ✓ |
| RED-I | 徽标覆盖其它 claim 的 16px 圆数 = 1 | 0 | AssertionError ✓ |
| RED-J | 徽标中心点击改变选中 | 选中不变 | AssertionError ✓ |

（RED-A / RED-B 为既有两条，仍为红。）

### 4.4 截图

固化副本：`evidence_p1fix2/screens/`（hash 见 `evidence_p1fix2/provenance.md`）：
`1440x900.png`、`1024x768.png`、`760x900.png`、`1440x900-dossier.png`、`1440x900-closed-focus.png`、`1024x768-closed-focus.png`、`760x900-closed-focus.png`。

> 760 的 closed-focus 截图即全屏卷宗（`position:fixed;inset:0`，V1 既有 D9），画布徽标在其后方不可见；该视口的徽标由 DOM 断言（count/text/focusShown/covers=0）验证，身份由卷宗标题呈现。

---

## 5. 残余风险 / 未闭合

1. **760 徽标被全屏卷宗遮挡**：`≤900px` 卷宗为 `position:fixed` 全屏覆盖（V1 既有设计，本叶未改）。画布徽标 DOM 正常，但视觉不可见；身份由卷宗标题可见。若人类要求 760 同时看到画布徽标，需要一次窄屏卷宗形态设计裁决。
2. **预算标签矩形仍可能触及 16px 圈（但中心不会）**：把整块矩形限制在 16px 外会使 1024 标签降为 0，属信息退化，故仅对**标签中心**施加 16px（点击实测点），矩形对**实际 `.star-hit` 指针命中圈**施加排除（P1-1 判据）。点击标签边缘仍可能触发 `nearestClaim` 打开邻近对象（残余、未被判据覆盖）；中心点击已保证安全。
3. **标签几何仍是估算式**（宽 `len*6.3+8`、高 16 px）；拒绝时对矩形外扩 2 px 吸收误差。
4. **独立复验未由本叶执行**：`03` 未改；建议验证方复跑其脚本，按 `[data-label-focus]` + 16px 判据重判。

---

## 6. 回滚

新增增量备份（**未覆盖** `20261118_pre_v1/` 与 `20261118_post_v1_pre_fix/`）：

```
test_reports/f37/hsg/constellation_v1/rollback/20261118_post_p1fix_pre_focusfix/
  ├─ constellation.html       (28203 B, sha256 1f6ff498…)
  ├─ src_constellation.js     (61131 B, sha256 653f29d8…)
  ├─ README.md                (10209 B, sha256 2f01caa6…)
  ├─ baseline.sha256
  └─ provenance.json
```

改后指纹：

| 文件 | 大小 | sha256（前 16） |
|---|---|---|
| `ui/constellation.html` | 28737 | `8bd2854a27b17157` |
| `ui/src/constellation.js` | 61707 | `e7a65897fc26eb80` |
| `ui/README.md` | 10415 | `c02df962e836ab68` |

回滚 = 用该目录三文件覆盖回 `ui/`（命令同 `REPORT.md` §6，仅替换 `$b`）。

---

## 7. 三段式交接

1. **工程过程**：读复验结论（P1-1 PASS / P1-2 FAIL，焦点标签中心点击误开）→ 读现有焦点/点击/放置代码 → 增量备份 → 移除 SVG 焦点标签与「覆盖最少」兜底、新增 `CLICK_HIT_RADIUS_PX` 单常量与 `#focusBadge` 画布外焦点位、标签中心加 16px 判据 → 改 `README` → 探针改为徽标 + 16px + 点击不改选中（含 1024/760 视口）→ `node --check` → F40 三轮 PASS（最终 195 断言 / 10 红）→ 固化截图与证据。
2. **交接状态**：**已闭合（修复叶范围内）**。P1-1 保持 0/0/0；P1-2 机验判据全部通过；F40 PASS。独立验证方的最终重判 = 未做（保留其独立性）。
3. **最终结果**：焦点身份 = 画布外徽标；徽标 vs 16px 圆 = 0/0/0；徽标中心点击误开 = **0**（首轮为 1：`converge-s3a-runtime` → 误开 `converge-s45-render-alignment`）；预算计数不变；取消后归零；F40 PASS。
