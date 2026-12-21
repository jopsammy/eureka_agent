# 检索能力复测报告（Retest · 2026-12-08 19:39–19:42）

> **文档性质**：证据档（主题类）。落点 = 证据域 `test_reports/**`。
> **基线**：`test_reports/search_capability/live_retrieval_20261208/RETRIEVAL_BENCH_20261208.md`（2026-12-08 18:50–18:56，旧代码）
> **本次**：主执行线程调优后同参数复测（新代码）
> **执行者**：主线程 + 2 复测叶（性能对照 / P0 修复与语法矩阵）+ 主线程亲自复验 R1/R2
> **方法学**：M1-popper-sword（先确认就绪假设 → 同参数复测 → 红绿对比 → 归因）

---

## 元数据与时间戳

| 项 | 值（本地时间 ISO 8601 / epoch） |
|---|---|
| 基线实测窗口 | `2026-12-08T18:50:00.864` → `2026-12-08T18:56:48.134` |
| **调优落地时间（文件 mtime，实证）** | `builtin_tools.py` **19:10:49.623**｜`execution.py` **19:18:29.613**｜新增 `test_search_unsupported_pattern.py` **19:11:20.904** |
| 运行期生效确认（P0 探针） | `2026-12-08T19:39:29`（epoch 1796729969.86） |
| 复测叶启动 | `2026-12-08T19:39:51.717` |
| 性能叶收口 | `2026-12-08T19:41:00.806` |
| P0 核验叶收口 | 约 `2026-12-08T19:40:31`（工具墙 ≈40 s） |
| 主线程复验 R1/R2 | `2026-12-08T19:41:33.038` / `19:41:34.136` / `19:41:40.207` |
| 报告落盘 | `2026-12-08T19:43` 前后 |
| 被测 manifest generation | `v2:3:1796729992.6749175`（复测窗口内恒定） |
| `search_manifest.py` mtime | `2026-12-08T16:33:57` —— **本轮未改动** |

**就绪假设验证（关键前置）**：文件改动 ≠ 运行期生效。用一条只读探针确认当前进程跑的是新代码 —— `glob *{会议,纪要}*` 已返回 `error_code=unsupported_pattern`，故**本次复测在新代码上进行，与基线构成有效对比**（若未生效则本次复测无效，会误判「调优无效」）。

---

## 一、总结论

**两件事分开判，结论一好一平：**

| 问题 | 结论 | 一句话 |
|---|---|---|
| **P0（假 ABSENT）是否修好** | ✅ **已关闭（真修复，非表面）** | 原始 fail-open 四字段全部反转，扫描前短路，有红先证测试，字符类/递归/正常模式零回归 |
| **性能是否改善** | ❌ **无可辨识改善（测量分辨率内持平）** | 8 项中 7 项数字变大、1 项取整为 0；但差异幅度（±17–80 ms）与已测抖动同量级，**既不能判为回归，也不能判为提速** |
| **本次调优覆盖范围** | ⚠️ **只覆盖建议 1（P0）** | 建议 2（大范围 grep 前置降级）、建议 3（同义词扩展）、建议 4（完备性判据）**均未落地**（有实证） |

---

## 二、P0 修复验证（已关闭）

### 2.1 原始 fail-open 四字段全部反转

| 查询 | 基线（旧） | 本次（新） |
|---|---|---|
| `*{会议,纪要}*` | `state=ABSENT`<br>`claim=no_match_in_complete_universe`<br>`next_action=trust`<br>无 `error_code` | **`state=INCOMPLETE`**<br>**`claim=no_match_not_proven`**<br>**`next_action=narrow`**<br>**`error_code=unsupported_pattern`**<br>`scanned=0`、`truncate_reason=unsupported_pattern`<br>`message`：「不支持的 pattern 语法…**未执行扫描，不等于『不存在』**」 |
| `*{AGENTS,README}*` | 同上（假 ABSENT） | 同上（正确拒绝） |
| `**/*{会议,纪要}*` | 超预算 INCOMPLETE（碰巧安全） | `unsupported_pattern` **优先于**超预算 —— 原因归因更准确 |
| `*会议*`（对照） | FOUND 1 路径 | **FOUND 1 路径**（未误伤） |
| `*[AR]*.md`（对照） | FOUND | **FOUND**（字符类未误伤） |

### 2.2 修复质量（读码归因，非猜测）

- **短路位置 = 扫描前**：`scanned=0`、`candidates=0`、`elapsed_ms=0`，且代码顺序上校验在 `is_dir()` / walk 之前。**不存在「先烧 20 s 再报错」的浪费**。
- **实现**：`SEARCH_ERROR_UNSUPPORTED_PATTERN`（`builtin_tools.py`:4257）、`_unsupported_pattern_result()`（:4260–4295，docstring 明写「绝不 ABSENT」）、`_glob_unsupported_reason()`（:5647–5667，黑名单遍历，**字符类 `[]` 内部跳过**）、`_glob_validate()`（:5669–5689，畸形另判 `glob_bad_pattern`）。
- **表达力保留**：字面花括号仍可搜（`[{]` / `[{}]` 不被拦截，实测 `*[{]*` 正常接受）→ 取舍是「失败关闭 **+ 换写法可表达**」，不是「牺牲表达力」。
- **红先证测试**：`test_search_unsupported_pattern.py`（11 用例）核心断言 = `ok=False` + `error_code=unsupported_pattern` + `state=INCOMPLETE` + `claim=no_match_not_proven` + `next_action=narrow` + `path_complete/content_complete=False` + `scan_incomplete=True` + `message` 非空；另钉住 `[{}]` 合法与畸形 `glob_bad_pattern` 区分。

> 判定：**P0 已关闭**。这是本次调优的实质成果。

---

## 三、性能复测（同参数对照）

工具自报 `elapsed_ms`；A/B/D/F 为 n=3 取中位，C/E/H/I 为 n=1。

| 项 | 基线 ms | 本次 ms（n=3） | 中位 | 变化 | 结果差异 |
|---|---|---|---|---|---|
| A `list` 根 d=1 | 0（取整） | 0 / 0 / 0 | 0 | 0%（无分辨率） | 76 条目，一致 |
| B `glob **/*会议*` | 41 | 58 / 63 / 104 | **63** | +53.7% | 1 路径、`source=manifest`，未变 |
| C `glob **/*.md` @`.trae/documents` | 49 | 72 | 72 | +46.9% | 200 返截断、manifest，未变 |
| D `grep 文件发现路由` | 1042 | 1193 / 1072 / 1058 | **1072** | +2.9% | `scanned=2632`（基线 2627，+5=新增文件） |
| E `grep 检索` @`.` | 372 | 409 | 409 | +9.9% | **`scanned=490` 完全未变**、`path_complete=false`、`max_results` |
| F `grep WFTS` | 236 | 271 / 265 / 264 | **265** | +12.3% | 8 命中、`scanned=32` |
| G `read` limit=60 | 未上报 | 未上报 | — | 不可比 | 60 行 / `next_offset=60`，一致 |
| H `grep 宣发` @`test_reports` | **20081** | 20101 | 20101 | **+0.1%（未改善）** | 仍 `INCOMPLETE`、仍撞 20 s 墙；`scanned` 12658→11435（−9.7%） |
| I `glob **/*.md` @`.eureka-self-iteration` | 326 | 406 | 406 | +24.5% | 200 返、`source=walk`，未变 |

**合计**：八项 22147 → 22388 ms = **+1.1%**（H 占 90% 权重）；剔除 H 后 2066 → 2287 ms = **+10.7%**。

### 3.1 诚实的判定边界（不把噪声当结论）

- 已测抖动量级：B 三次 58/63/104（末次 1.8×）、基线时 G 项 ±35%。**本次各 delta（+17~+80 ms）全部落在该抖动带内**。
- 因此：**「没有任何一项变快」是事实；但「变慢了」不能断言为回归** —— 需 n≥10 且控温控冷热才能定性。
- **唯一可确定的性能结论**：本次调优**没有带来可测量的提速**。

### 3.2 未落地的优化（实证，非推断）

| 上轮建议 | 预期可观测特征 | 实测 | 判定 |
|---|---|---|---|
| 建议 2：大范围 grep 前置降级（无 `path`/`include` 时先 `narrow`） | E 的 `scanned` 应显著下降或返回 `narrow` | E `scanned=490` **一字节未变**，`next_action=continue` | ❌ **未实现** |
| 建议 2 延伸：排除区需显式授权才扫 | H 应提前降级而非烧 20 s | H 仍 **20101 ms**、仍实际扫 11435 文件 | ❌ **未实现** |
| 建议 4：`coverage` 提为一等消费判据 | 口径统一 | 见 §四 R1（口径互斥仍在） | ⚠️ **字段已存在，一致性未统一** |

**新增字段（本次观测到，均为 add-only）**：`scan_incomplete`、`next_action`、`message`、`claim`、`stop_reason`、`coverage.universe.{base,include,exclude,policy}`、`coverage.skipped.uncertain_encoding`、`generation`（glob/list 有值、grep 恒 null）、`as_of`、`budget.timeout_s`。→ 这些确实是可消费的增益，但见 R1：**新字段之间自相矛盾时会反噬**。

---

## 四、新发现（复测暴露，均经主线程独立复现）

### 🟠 R1 · 同族 fail-open 残余：截断却宣称「扫描完整」并 `trust`

**主线程亲自复现（`19:41:33.038`，generation `v2:3:1796729992.6749175`）**：

```
glob pattern="*[!A]*"  path="."   page_size=3
  has_more      = true
  truncated     = true
  truncate_reason = max_results
  next_cursor   = <非空>
  ── 但 ──
  scan_incomplete = false
  next_action     = "trust"
  message         = "找到匹配（扫描完整）。"
  coverage.path_complete = true
  coverage.content_complete = true
```

**矛盾点**：结果明确被截断（`has_more=true` + 非空 `next_cursor`），却同时宣称「扫描完整」并建议 `trust`。消费者若依 `trust` 停止，会把 3 条（或 200 条）当作全量。

**关键反证（口径互斥）**：同为 `truncate_reason=max_results` + `has_more=true` 的 `*[AR]*.md`，却返回 `scan_incomplete=true` / `next_action=continue` / `path_complete=false`。
→ 同形状两套相反结论 = **分支口径不一致，不是「设计如此」**。

**性质判定**：与 P0 **同族**（完备性 fail-open），但形态不同 —— P0 是「不存在」被判错，R1 是「不完整」被声明成「完整」。**危险度低于 P0（不会让用户误以为某物不存在），但同样会让用户/agent 少拿结果就收工。**

**根因线索**：`page_size=3` 时触发（叶用默认 page_size 也得同结果）。疑似「`has_more` 由分页器置位，而 `scan_incomplete` 由扫描器置位，二者未合并」——**此为推断，未读码确认**。

### 🟠 R2 · grep 的 `{a,b}` 位置：意图偏离 + 完备性措辞误导（**不是假 ABSENT**）

**主线程亲自复现**：

```
grep pattern="{会议,纪要}"  path=".trae/documents"  include="*.md"
  state=ABSENT  claim=no_match_in_complete_universe
  next_action=trust  scanned=2632  path_complete=true  content_complete=true
  message="完整搜索：无匹配（已在当前论域证明不存在）。"

grep pattern="纪要"  path=".trae/documents"  include="*.md"
  state=FOUND  → 3 条命中（.trae/documents/20261008_模块0_并行集群协调实测方案v3.md:203/364/678）
```

**严格分级（不夸大）**：Python `re` 中 `{会议,纪要}` 的 `{` 非法量词 → 按**字面量**处理，故它匹配的是字面串 `{会议,纪要}`，该串确实不存在 → **返回 ABSENT 在 regex 语义上是正确的**。
所以 R2 **不是**假 ABSENT（与 P0 有本质区别，glob 侧是「语法不被支持」，grep 侧是「语法被支持但语义非用户所期」）。

**但危害真实**：用户/agent 想找「会议 or 纪要」时，收到「已在当前论域证明不存在」+ `trust`，会直接得出错误结论（而内容真实存在）。**误导发生在措辞层，不在判定层。**

**非对称守卫（已读码）**：`_run_grep` 对 `include` 调了 `_glob_unsupported_reason`（花括号 include 会被拒），但 **`pattern` 侧只做 `_search_pattern_too_complex` + `re.compile` 合法性检查** —— 无任何「你可能想用 `(a|b)`」提示。

**建议（最小改动）**：grep `pattern` 同时含 `{` 与 `,` 且结果为 0 命中时，附 `message` hint：「regex 中 `{a,b}` 是量词语法而非集合；如需交替请用 `(a|b)`」。**不加 hint 也可以说是正确的**，但「已在当前论域证明不存在」这句措辞在这种情况下偏强。

### 🟡 R3 · `_class_match_dp` 只认 `!` 否定，`^` 当字面成员（读码潜在风险）

`_glob_to_regex` 正确把 `[!..]`→`[^..]`，但 `_class_match_dp`（≈`builtin_tools.py`:5771）只识别 `!`。若 manifest 父层**目录剪枝**走该 DP，`[^..]` 段理论上可能误剪目录。
**本次实测未观测到实体后果**（`*[^A]*`、`*[^z]*` 取反结果均正确）→ **潜在风险，非实测缺陷**。

### 🟡 R4 · 单元素花括号被过度拒绝

`*{会议}*` 也返回 `unsupported_pattern`（bash 下 `{会议}` 不展开，等价 `会议`）。方向 fail-closed（安全），代价 = 损失表达力 + 多一次往返。**低危**。

### 🟡 R5 · 大小写敏感语义在 Windows 上易被误读

`AGENTS.MD` → `ABSENT/complete`（正确，语义敏感）；但不敏感 FS 上的用户易误判为缺陷。**极低危**，只需文档说明。

---

## 五、基线未闭合项的当前状态

| 基线未闭合项 | 本次状态 |
|---|---|
| `glob` 花括号假 ABSENT | ✅ **已关闭** |
| `grep` 侧是否有同类静默缺陷 | ⚠️ **已测明**：无「静默当字面量」型假 ABSENT（regex `{}` 合法），**但有 R2 意图偏离型误导** |
| 其他静默不支持语法（`!`/`^`/大小写/`**` 层级） | ⚠️ **部分测明**：`[]`/`[!]`/`[^]`/`**`/`?` 均工作；**但发现 R1 完备性口径互斥与 R3 潜在剪枝风险** |
| 排除区内「宣发调研」内容 | 仍 **当前不可判定（INCOMPLETE）**（本轮未重测，非本次范围） |
| 无内容索引（设计边界） | 状态未变（`search_manifest.py` 本轮未改动） |
| P5 大结果传输归因 | 未重测 |

---

## 六、对调优的整体评价

**做对的部分（质量高）**：

- P0 修得**干净**：扫描前短路、失败关闭、保留表达力（`[{]` 可搜）、红先证测试钉住「不得构造 ABSENT」、`message` 是中文可行动的（明确写「不等于『不存在』，next_action=narrow」）。
- 未误伤：字符类、递归、正常 pattern、`list`/`read` 行为零回归。
- 原因归因优先级正确：花括号原因**优先于**超预算，不再被「超预算」掩盖真实原因。

**不足的部分（需如实指出）**：

1. **只修了 5 条建议中的 1 条**。P1（全仓 grep 结构不可完整，4/4 叶都踩）**仍在**：E 的 `scanned=490` 一字节未变、H 仍烧 20 s。
2. **未带来性能改善**：无一项变快；在测量分辨率内持平。
3. **修复自身留下同族残余 R1**：把「不存在」的 fail-open 修掉后，「不完整」的 fail-open 还在，且与 `*[AR]*.md` 的分支口径互斥 —— 说明**完备性判定有两套来源（分页器 vs 扫描器）未合并**。
4. **测试矩阵有缺口**：11 用例覆盖了「FOUND 无 cursor→narrow」「FOUND 完备→trust」，**恰好没覆盖「FOUND + has_more + cursor 仍宣称完整」**（= R1 那条分支）。

---

## 七、建议（按 ROI 排序）

1. **【最高】修 R1：`scan_incomplete` 与 `has_more` 合并** —— 凡 `has_more=true` 或 `next_cursor` 非空，**必须** `scan_incomplete=true` + `next_action=continue`，禁止 `trust`。这是 P0 同族残余，一处改动即可，且应立即补一条「同形状口径一致」的测试（`*[AR]*.md` 与 `*[!A]*` 必须同判）。
2. **【高】落实基线建议 2：大范围 grep 前置降级** —— 无 `path`/`include` 时先 `narrow` + 目录清单，别先烧 20 s。这是 4/4 叶都踩的最高频浪费，本轮未做。
3. **【中】R2 加 hint**：grep `pattern` 含 `{`+`,` 且 0 命中时提示「regex 用 `(a|b)` 交替」。成本一行，消掉一个高频误解。
4. **【低】R3 读码确认** `_class_match_dp` 的 `^` 支持；**R4/R5** 仅需文档说明。

---

## 八、三段交接

**(1) 工程过程**：确认调优落地（mtime）→ 验证运行期生效（P0 探针）→ 2 复测叶并行（同参数性能 9 项 + P0 修复/语法矩阵/grep 侧/代码归因）→ 主线程亲自复验 R1（`*[!A]*`）与 R2（`{会议,纪要}` vs `纪要`）→ 落盘本文档。

**(2) 交接状态**：**未闭合**。
- 已闭合：P0 修复验证（已关闭）、性能同参数复测（9 项）、R1/R2 独立复现、R3–R5 分级。
- 未闭合：R1 修复、建议 2 落地、R2 hint 决策、R3 代码确认、排除区内容（基线遗留）。

**(3) 最终结果**：**P0 真修好了；性能没有变好（也无证据变坏）；调优只覆盖 1/5 建议；修复同族还漏了 R1（完备性 fail-open，与既有分支口径互斥），建议优先补。** 产出物 = 本报告。

---

## 九、可复现命令（P0 与 R1/R2 三条即可）

```
# P0 已修复：应从 ABSENT/trust 反转为 INCOMPLETE/narrow
glob pattern="*{会议,纪要}*"      path="."

# R1 未闭合：has_more=true 却宣称 scan_incomplete=false + trust
glob pattern="*[!A]*"            path="."

# R2 意图偏离：0 命中 + 「已证明不存在」，而「纪要」真实存在
grep pattern="{会议,纪要}"        path=".trae/documents" include="*.md"
grep pattern="纪要"               path=".trae/documents" include="*.md"
```

---

**30 秒复述版**：**P0 修好了，性能没变好。** `glob` 花括号现在返回 `INCOMPLETE + unsupported_pattern + narrow`，扫描前短路、有红先证测试、零回归 —— 这是干净的修复。但性能 9 项**没有一项变快**（剔除 20 s 的 H 项后整体 +10.7%，幅度仍在 ±35% 抖动带内，不能称回归）；上轮 5 条建议**只落地了第 1 条**，最痛的「全仓 grep 前置降级」没做（E 的 `scanned=490` 一字节未变、H 仍烧 20 s）。**复测还揪出同族残余 R1**：`glob *[!A]*` 明明 `has_more=true` 却宣称「扫描完整」并建议 `trust`，且与 `*[AR]*.md` 的 `continue` 口径互斥 —— 这条建议优先补。
