# R1 同族残余修复验证报告（Verify · 2026-12-08 20:11–20:16）

> **文档性质**：证据档（主题类）。落点 = 证据域 `test_reports/**`。
> **验证对象**：隔壁线程声称「已修复 R1 同族残余（完备性 fail-open）」
> **方法学**：M1-popper-sword —— 「自我声明不可采信」+ 就绪假设验证 + 红绿对比 + 归因锚
> **前置基线**：`RETRIEVAL_BENCH_20261208.md`（18:50 原始发现）、`RETRIEVAL_BENCH_20261208_RETEST.md`（19:39 复测发现 R1）

---

## 元数据与时间戳

| 项 | 值（本地时间 ISO 8601） |
|---|---|
| 验证开工 | `2026-12-08T20:11:12.017052`（首次探针） |
| 修复文件 mtime（实证） | `builtin_tools.py` **`2026-12-08T19:49:38.337643`**（320,313 → 321,001 字节，+688）<br>`test_search_claim_completeness.py` **`2026-12-08T19:49:49.678013`**（新增，6,478 字节） |
| 未改动文件（实证） | `execution.py` `19:18:29.613`｜`search_manifest.py` `16:33:56.721` |
| **核进程启动时刻（实证）** | **PID 18724，`2026-12-08T19:30:36.480430`**<br>`D:\miniconda3\python.exe ...\session\server.py --host 127.0.0.1 --port 23336` |
| **关键时间差** | 修复文件比核进程**晚 19 分 02 秒** |
| 2 验证叶启动/收口 | `20:11:34.031` → `20:12:29`（55 s）｜读码叶 ≈`20:11:29` → `20:12:23` |
| pytest 执行 | `20:13` 前后（22 passed in 0.89 s） |
| 独立进程真实调用验证 | `20:13`–`20:16` |
| 报告落盘 | `2026-12-08T20:17` 前后 |

---

## 〇、一句话结论（三值分开说）

| 层面 | 判定 | 说明 |
|---|---|---|
| **代码是否正确修好** | ✅ **是，真修（根治合并，非补丁）** | 22 测试全绿；独立进程真实调用 manifest 路径已 `continue`；反向无过度修复 |
| **运行期是否生效** | ❌ **否** | 核进程 PID 18724 启动于 `19:30:36`，**早于修复文件 19 分 02 秒**；Python 模块 import 期固化、无热重载 → 跑的仍是旧代码 |
| **「已修复」的声明是否成立** | ⚠️ **一半成立** | **代码写对了，但没有部署**。运行中的 agent 若现在检索，仍会遇到原来的 fail-open |

> **这就是问题所在**：隔壁线程完成了「改代码 + 写测试」，但**漏了「重启核让修复加载」这一步**，而它汇报的是「已修复」。按本工程自己的口径，这属于**假闭合**（代码绿 ≠ 运行绿）。

---

## 一、决定性证据：修复未装载

三条独立证据，互不依赖：

| # | 证据 | 内容 |
|---|---|---|
| **E1** | 进程启动时刻 | PID 18724 `create_time = 2026-12-08T19:30:36.480430`，监听 23336（Prokaryon 核） |
| **E2** | 文件 mtime | `builtin_tools.py = 19:49:38.338` → **晚于进程启动 19 分 02 秒**；Python 源码在首次 `import` 时编译进内存，运行中进程不会自动重载 |
| **E3** | 代码级反证（不依赖时间戳） | 磁盘版 `_apply_claim`（`builtin_tools.py:4233-4235`）已含 `has_more or truncated`；若运行该版，`has_more=true` **必然**输出 `scan_incomplete=true` + `continue` + 「结果被分页/截断」文案。**但运行期实测输出 `trust` + 「扫描完整」** ⇒ 运行的不是这一版 |

### 1.1 我必须披露自己的一个假绿陷阱

**我在 `20:11:12` 的探针得到了 `scan_incomplete=true` / `next_action=continue`，差点误判「已修复」。**

真相：当时返回 `stale: true` → `path_complete: false` → **旧逻辑**（`scan_incomplete = !path_complete || !content_complete || state==INCOMPLETE`）同样会输出 `continue`。
**修复的证据必须是「`path_complete=true` 且 `has_more=true` 时仍 continue」，而不是任何 `continue`。**

这正是 Popper 强调的「单通道只见动作，双通道才见差」—— 只看 `next_action` 会被假绿骗，必须看 `path_complete` 与 `has_more` 的组合。

---

## 二、代码层验证：R1 真的修好了

### 2.1 单元测试（磁盘新代码）

```
python -m pytest test_search_claim_completeness.py test_search_unsupported_pattern.py -q
→ 22 passed in 0.89s
```

### 2.2 独立进程真实调用（不依赖核重启，绕过运行期进程）

在**新进程**中 `import builtin_tools`（加载磁盘新代码），用与核完全相同的 `dispatch_tool` 入口、真实仓根、真实 manifest：

| pattern | page_size | source | has_more | next_cursor | **scan_incomplete** | **next_action** | path_complete | 判定 |
|---|---|---|---|---|---|---|---|---|
| `*[!A]*` | 3 | manifest | true | 非空 | **true** | **continue** | false | ✅ **已修** |
| `*[!A]*` | 200 | manifest | true | 非空 | **true** | **continue** | false | ✅ 已修（默认页也修好） |
| `*[AR]*.md` | 3 | manifest | true | 非空 | **true** | **continue** | false | ✅ **与 `[!A]` 同判**（口径互斥消失） |

文案同步正确：「找到部分匹配，但结果被分页/截断（还有 next_cursor / 未取完），**不是完整结果**」。

### 2.3 反向验证：无过度修复（关键）

「修 fail-open 最容易修成反面」——所有结果都变 `continue`，消费者永远不知道结果完整。逐项验证**未发生**：

| 用例 | 结果 | 判定 |
|---|---|---|
| `glob *.md` @`.eureka/documents`（小目录完备） | FOUND / `scan_incomplete=false` / **trust** / path_complete=true | ✅ 诚实 |
| `glob *.md` @`test_reports/search_capability` | FOUND / false / **trust** / true | ✅ 诚实 |
| `glob *no_such_name_xyz*` @`.eureka/documents` | **ABSENT** / `no_match_in_complete_universe` / **trust** | ✅ 诚实 |
| `list` @`.eureka/documents` | FOUND / false / **trust** / true | ✅ 诚实 |
| `glob *{会议,纪要}*`（不支持语法） | INCOMPLETE / `unsupported_pattern` / **narrow** | ✅ 未回归 |

**结论：修复是条件化的（`has_more || truncated || !path_complete || ...` → 不完备），不是一刀切。** 全仓查询出现 `INCOMPLETE/narrow` 是因为全仓**本来就不可能扫完**（真实不完备），不是误判。

### 2.4 修复性质（读码归因）

**是「根治合并」，不是「逐分支补丁」**：

- **唯一合并点** = `_apply_claim`（`builtin_tools.py:4217-4263`），修复行 `:4230-4235`，注释 `:4232` 明写「has_more / truncated 也是『不完备』」。
- **三个工具全部经此收口**：glob `:5996`、grep `:5608`、list `:6076`。
- **无绕过路径**：manifest 快路、walk 慢路、stale 快照、rg/parallel 快路、list 三条分页路 —— 逐条核对**全部**汇入 `:4230-4235`。
- 唯一绕过点是 `_unsupported_pattern_result`（`:4269-4300`），但它自构 `INCOMPLETE + narrow + scan_incomplete=True`（方向保守，**不 fail-open**）。

**但边界需诚实**：合并的是「判定」，不是「产生」——`has_more` 仍由三处独立生产（grep `:5579`、glob `:5966`、list `:6130/:6183`）。**产生侧漂移风险未消除**，合并点无法自动发现上游错位。

### 2.5 归因更正（影响后续测试方向）

原 RETEST 报告把「口径互斥」归为 `[!A]` vs `[AR]` 语法差异。**本轮修正为：根因是 manifest 快路 vs walk 慢路的引擎差异** —— 旧逻辑下 fresh manifest 得 `path_complete=true` → `trust`；walk 未扫完得 `path_complete=false` → `continue`。
**意义**：修复后针对 `source=manifest` 必须单独断言（只测 walk 会漏掉主路径 —— 这是最容易漏的测试陷阱）。

---

## 三、仍存在的问题

### 🔴 P0-a · 修复未部署（阻塞级）

**必须重启 Prokaryon 核（23336）后再复测**。在此之前，运行中的 agent 检索仍会得到旧的 fail-open 结果。
复测通过判据（重启后逐条跑）：`*[!A]*` p=1/2/3/10/200/默认 全部 `scan_incomplete=true` + `continue`；`*[AR]*.md` 同判；小目录 FOUND/ABSENT 仍 `trust`。

> ⚠️ **重启共享核 = 影响全部支线**（GEASS §4.15：全机共享 1 核 1 桥，重启=他路会话面重置）⇒ **需协调 + 人类裁决**，我不擅自执行。

### 🟠 R1-a · `path_complete` 与 `scan_incomplete` 可同时为 true

manifest 分页场景：`path_complete=true`（论域完备）+ `scan_incomplete=true`（本页不完备）。语义成立，但**只读 `path_complete` 判完备的消费方仍会误读**。建议消费侧只认 `scan_incomplete`/`next_action`，或将 `page_complete` 拆为独立字段。

### 🟠 R1-b · 测试覆盖缺口 (c) 全缺

全仓搜索 `\[!A\]` 等形态 → **无任何测试断言**。现有测试只覆盖 `*[AR]*.md`，**没覆盖 `[!...]` / `[^...]`**。这正是最初缺陷的形状 —— 缺口对着缺陷，属「测了邻居没测本体」。

### 🟡 R1-c · 其他缺口

- 「翻到末页 → trust」的端到端断言缺（`test_search_pagination.py:108-113` 只断言 `next_cursor=None`，未断言 `next_action=="trust"`）。
- grep / list 的分页→`continue` **无 e2e 断言**（`next_action` e2e 仅 glob 存在）。
- `next_action` 有**两套词表**：搜索 claim 用 `trust/continue/narrow`；bash 递归用 `use_glob_or_list`（`:4008`）。同名字段不同值域。
- `EUREKA_SEARCH_CLAIM=0` 回滚口完全绕过合并点（`:4225-4226`）→ 此时 `scan_incomplete` **字段缺失**（不是 false），只读该字段的消费方会读不到。

### 🟡 R3 · 未修（且发现更值得记的匹配器分歧）

`_class_match_dp`（`:5781-5796`）只认 `!` 否定，`^` 被当**字面成员**；而 `_glob_to_regex`（`:5614-5653`，docstring 明示 `[..]` 透传给 `re`）中 `[^A]` 是**否定**。
⇒ **`[!A]` 与 `[^A]` 在两套匹配器间语义相反**，同形状可能产出不同命中集。本轮实测取反结果均正确（未观测实体后果），但**这是真实分歧，不是推测**。

### 🟡 R2 · 已顺带处理（描述层），语义按预期不变

grep 的 `{a,b}` 仍是 `ABSENT`（regex 语义正确），但工具描述已加 regex/`(a|b)` 提示（测试 `test_grep_description_has_regex_not_glob_note` 钉住）。**这是措辞层改善，不是判定层修复 —— 符合我上轮建议的定位。**

---

## 四、验证自身的方法学局限（诚实披露）

| # | 局限 |
|---|---|
| M1 | **我的 20:11 探针一度假绿**（stale→path_complete=false→旧逻辑也 continue）。已披露并改用「path_complete=true + has_more=true」判据 |
| M2 | 独立进程验证**改写了 `REPO_ROOT`/cwd**，与核进程的 manifest 生命周期不同 → **manifest 新鲜度不具可比性**，只用于验证代码逻辑 |
| M3 | **未重启核**，故**运行期真实行为仍未验证**（当前不可判定，非「未修复」） |
| M4 | 叶A 的行为矩阵全部在旧代码上跑，其「R1 未关闭」在运行期正确、在代码层不成立 —— 两叶结论已在本文调和 |
| M5 | 仓库 `main` 无任何 commit（`git log` fatal），故**无 VCS diff** 可逐行比对 +688 字节的精确改动范围 |

---

## 五、未闭合项（三值）

- **运行期是否真修好** = **当前不可判定**（代码已证正确，但未重启，无法观测）。
- **`stale=true` 与 `next_action` 的交互** = **当前不可判定**（本轮未能构造可控 stale 场景）。
- **R3 匹配器分歧的实体后果** = **当前不可判定**（取反测得正确，但未构造目录剪枝场景）。
- **R1-b 覆盖缺口** = 未补。
- 排除区内「宣发调研」内容 = 仍 INCOMPLETE（不在本轮范围）。

---

## 六、建议

1. **【阻塞】重启核并复测** —— 不重启，修复等于没做。因涉共享面，需人类裁决 + 跨支线协调。
2. **【高】补覆盖缺口 (c)**：加 `*[!A]*` / `*[^A]*` 的 `scan_incomplete/next_action` 断言，并加 `source=="manifest"` 显式断言（防止只测 walk）。
3. **【中】消费侧改判据**：只认 `scan_incomplete` + `next_action`，不认单独 `path_complete`（R1-a）。
4. **【中】统一 `next_action` 词表**（R1-c）。
5. **【低】修 R3**：`_class_match_dp` 补 `^` 否定支持，消除与 `_glob_to_regex` 的语义分歧。

---

## 七、三段交接

**(1) 工程过程**：探针初测（发现假绿）→ 核实进程启动时刻（判定未装载）→ 2 叶并行（行为矩阵 / 读码归因）→ 主线程跑 pytest（22 passed）→ 独立进程真实调用（验证 manifest 路径 + 反向防过度修复）→ 落盘。

**(2) 交接状态**：**未闭合**。已闭合：代码正确性（测试 + 独立进程 + 读码三重证据）、反向无过度修复、归因更正。未闭合：运行期验证（需重启）、覆盖缺口 (c)、R3、R1-a/b。

**(3) 最终结果**：**「已修复」的代码是真的；「已修复」的部署是假的。** 修复性质 = `_apply_claim` 唯一合并点根治（非补丁），globs/grep/list 三路收口，无绕过路径；反向验证无过度修复。**当前运行中的 agent 仍会踩原缺陷，因为核没重启。**

---

**30 秒复述版**：隔壁线程的代码**确实修对了** —— `has_more/truncated` 已并入 `_apply_claim` 唯一合并点，22 个测试绿，我用独立进程真实调用也确认 manifest 路径已从 `trust` 变成 `continue`，且小目录完备查询仍正确 `trust`（**没有矫枉过正**）。**但它没重启核**：PID 18724 启动于 `19:30:36`，修复文件写于 `19:49:38`，晚 19 分钟，Python 不热重载 —— 所以现在跑的还是旧代码，「已修复」目前只是磁盘上的事实，不是运行期的事实。**需要重启 23336 核（影响共享面，等你裁决）后再复测一次才算真闭合。**
