# f28「做干净」第二轮（2026-11-04，clean2）

> **性质**：S5 W1 f28 续做干净叶。承接 `clean_20261103/`（C3 compact 200/账本最小落地、C6 fork 去重但 UI 头未取证、C8 通道 B 渲染面缺、C1/C2 残余）。
> **边界**：只改 f28 自有模块（`modules/模块0_核适配层`）+ f28 测试；**未改** `public/`、`opencode/`、`messageThunk.ts`、`useTopic.ts`、`Sessions.tsx`、`modules/模块3` 生产实现；**未重启**共享核 4096（pid 25096）/ 共享桥 8770（pid 14112）/ 人类 Cherry 23333 在本叶测试窗口内未启动（03:39:25 后出现安装版 pid 26436，非本叶启动、未触碰）。
> **不自宣 f28 闭合、不代人类签收。**

## 一、结论摘要（三值）

| 判据 | 三值 | 本轮达成 | 残余 |
|---|---|---|---|
| **C3** 桥层核能力贯通 | **未闭合（机器面达成，待 GN-004 T3）** | 生产桥 `u0_http_bridge` 的 **9 个能力 handler** 现在经 `_build_capability_request` 消费 `u0_session_capability_bridge.CAPABILITY_ROUTES`（唯一路径构造点）；覆盖口径 = 12 能力矩阵 / 9 handler / 11 个有核路径能力 / 10 条唯一 method+path 路由（regenerate/branch 复用、export 本地）；真机 200/403 矩阵 | 账本回放不校验资源存活性（删除 fork child 后同 key 仍回放已删 id）→ 归 C6 追加批；regenerate/branch 为核路由复用（无独立端点），export 为本地能力 |
| **C6** 跨层幂等贯通 | **未闭合（fork 子项达成，限新码桥测试面；部署面 8770 仍旧码）** | dev-26 真实 UI 点击 fork：Fetch 捕获 `X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key`；同 key 两次 → **同一 child**（账本 1 行）；旧共享桥 8770 同请求头两次 → **两个不同 child（两 child 均存在）** | 账本失效边（删除后回放）；跨层其余能力（revert/compact…）重复触发未端到端机判；三处语义一致性仍无全量断言 |
| **C8** 双通道 + 回退 | **未闭合（通道 B 渲染面达成；回退判据未达成）** | 通道 B 渲染面 MDLT：提示词注入 → 真实回合 → UI fork/revert → 桥/核/账本逐环机判；回退演练**修正后** verdict=true（但 C8 回退判据未达成）；双通道聚合见 §三 | 通道 A 全局「全绿」仍被**他车道** `message.subagent` i18n 键序红阻断；`typecheck:web` 2 条既有测试错误；**上一轮回退演练存在假绿**（见 §五） |
| C1 / C2 | 未闭合 | 明确残余清单见 §四 | 见 §四 |
| C7 | 当前不可判定（public 半项） | public 46 文件聚合与 11-03 快照**逐文件一致**；opencode 自 11-01 零修改 | 无 pre-f28 public 基线；git 仓无任何 commit（`public/` 未跟踪）无法取历史基线 |

**f28 整体仍未闭合、不可签收。**

## 二、改动文件（diff 范围）

| 文件 | 变更 | 改前/改后 SHA256 |
|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | import 路由表 + 注册键派生；新增 `_build_capability_request` / `_forward_capability`；9 个能力 handler 改为路由表构造 | `E9F4D09B…3EBF` → `643D92AD…1929` |
| `modules/模块0_核适配层/u0_session_capability_bridge.py` | compact/fork/branch 缺 `message_id` 时用会话级 target `"session"`（不触 `模块3`） | `CE209309…2DF8` → `5D0B826B…D357` |
| `modules/模块0_核适配层/test_f28_route_coverage.py` | **新增**：路由覆盖 + 生产构造一致性 + per-handler 守卫 + 红先证 | 新 `91FB356E…3C4A` |
| `modules/模块0_核适配层/test_f28_capability_ledger.py` | 断言更新：桥消费 `derive_key` + `register_key_deriver` + `_build_capability_request` | `A793B661…6463`（**未做改前快照**，偏差登记见 §六） |

- `pre/` = 前两个 py 的改前字节备份；`post_manifest.json` + `diff.patch` 见同目录。
- 复算：`python test_reports/f28/w1/clean2_20261103/make_diff.py`。

## 三、双通道聚合（机制 → 桥 → 渲染 → 核）

| 层 | 通道 A（机械化） | 通道 B（机器活测） | 证据 |
|---|---|---|---|
| 机制（键派生） | `test_f28_route_coverage` / `test_u0_session_capability_bridge` / `test_f28_capability_ledger` / `test_u0_bridge_f26_f28_routes`：**39 passed / 5 skipped / 67 subtests**；红先证 3 AssertionError（含旁路 handler） | 键出现在账本与 UI 请求头（canonical 形式一致） | `pytest_green.txt` / `pytest_red_first.txt` |
| 桥（路由/幂等） | `test_u0_http_bridge.py`：首次 **71 passed**；复跑 **68 passed / 3 failed**（治理 submission 账本污染，非 f28）；排除 EC7 class = **65 passed**；生产 handler 源码断言 + per-handler 守卫（含 RED）消费 `_build_capability_request` | 生产码桥 28770（同一 `u0_http_bridge` 模块）：compact 403（贤者）→200（指挥）；revert/unrevert/fork/title/session.delete/message.delete/part.delete/part.update 全 200；fork 同 key 同 child；旧桥 8770 两 child | `c3_routes_live.json` / `c3_parts_live.json` / `route_coverage.json` |
| 渲染（fork 头） | 既有 f28 renderer vitest 10 passed（上一轮） | **dev-26 真实 UI**：`Fetch.requestPaused` 捕获 fork 头 2 次（值完全一致）；同 key 两次 → 账本 1 行 → 同一 child `ses_e5d222c0…`；revert 头为空（设计） | `mdlt_dev26.json` |
| 核（零改动） | `opencode/**` 自 11-01 零修改（6123 文件，newest 10-24） | 提示词 needle 在核消息可检索；revert 后核 session `revert.messageID` 存在；unrevert 后恢复 null | `c7_fingerprint.json` / `mdlt_dev26.json` |

> **`test_u0_http_bridge.py` 回归口径**：首次运行为 **71 passed**；复跑转为 **68 passed / 3 failed**（`TestBridgeEc7AskGate` 三条，报 `SubmissionStoreError: 事件序列不连续 k6b-pos-…`）。失败源于**共享治理 submission 账本被前次/并行车道写入**（事件序列连续性），与本轮 f28 改动无关；排除该 class 后 **65 passed / 6 deselected**。产物：`pytest_u0_http_bridge.txt` / `pytest_u0_http_bridge_excluding_ec7.txt`。**不把 71 passed 当作唯一证据**。

### 3.1 红先证 / 器械自检

- **红先证（路由表）**：`F28_ROUTE_RED=1` → 3 个 `AssertionError`（compact 路径 / export 无核路由 / 旁路 handler）。
- **红先证（幂等旧行为）**：旧共享桥 8770 + 相同请求头两次 fork → `ses_e5d20e68…` / `ses_e5d20e63…`，`kernel GET` 均 200，`same_child=false`。
- **器械自检（渲染面 MDLT）**：textarea 注入长度 45；DOM `.message` 5；needle 在 DOM 与核消息均可检索；menubar.show=1；捕获能力请求 3 条（fork/fork/revert）；账本 fork 行 1。
- **UI 证据链**：`Fetch` 拦截把 UI 对 8770 的能力请求（仅 fork/revert 等）**改写到 28770**，其余请求不拦截；改写记录见 `mdlt_dev26.json.rewrite`。

### 3.2 资源

| 时点 | avail |
|---|---|
| pre_dev | 10810 MB |
| live（03:26） | 11697 MB |
| post_cleanup（03:27） | 13025 MB |

最低 10.8 GB（> 6144 硬门）；无双实例并存；结束按 PID 精确清理（`dev26_cleanup.json`，verdict=PASS），5199/9359/23359/28770 全 FREE；共享 4096=25096 / 8770=14112 前后不变。

## 四、C1 / C2 明确残余（不假闭合）

| 项 | 缺什么 | 谁补 | 何时 |
|---|---|---|---|
| C1 WP0 正式收口 | 能力矩阵穷尽机判（核能力项 ↔ 矩阵行双向）；用户意图对齐设计冻结；`wp0_design/` 等价证据认定 | f28 规划叶 / 人类裁 Q1 | f28 下一批（需人类 Q1 裁决） |
| C1 契约判定 | 「未发现必需新契约」仍为初步；若需 public 契约走 s0601 | f28 + Geass | WP0 收口时 |
| C2 能力语义落运行时 | `模块3` 仍只有键派生纯函数，无 `capability_semantics*`；**f26→f28 令牌未正式释放** | f28（令牌内） | 令牌释放后追加批 |
| C2 运行时重复触发幂等 | 现只测同输入同键；能力副作用收敛（重复 revert/compact）未 live | f28 | 同上 |
| C2 语义↔矩阵一致性 | 无机判 | f28 | WP0 冻结后 |
| C3 异常映射 / I4 跨模块 import | `map_error` 仍仅测试消费（生产 `_dispatch` 用既有 error_status）；`u0_capability_ledger` 直接 import `模块3.capability_keys`（I4/红线 5），无 public 契约/人工例外 | f28 + 人类/Geass | 追加批（需人类裁例外或改注入式） |
| C3 覆盖口径 | 生产消费仅 9 handler；regenerate/branch 为复用、export 本地；不是「12 能力全量生产消费」 | f28 | 口径更正已登记 |
| C4/C5 | 按 rev.2 残余（C4-e 归 f29；C5 项集合/reload 持久化/f29 对账） | f28 + f29 | 追加批 |
| C6 账本失效边 | 删除 fork child 后，同 key 仍回放已删 child id（账本无失效/复活策略） | f28 | 追加批 |
| C6 跨层其余能力 | revert/compact 等重复触发的端到端幂等未机判 | f28 | 追加批 |

## 五、C7 窗口冲突 + 回退演练修正

- **public**：46 文件聚合 `CACF582F…7830`，与 2026-11-03 快照逐文件一致（0 mismatch）。
- **public 窗口内他车道 mtime**（自 11-01）：`config_template/*` + `interface_stub/U7_*`（f26）、`schema/anchor/*` + `governance_event_log` + `CHANGELOG`（f25/f37）——f28 写面从未包含 `public/`。
- **无 pre-f28 baseline**：`git log` 报 `current branch 'main' does not have any commits yet`，`git status -- public` = `?? public/`（未跟踪）→ **无法从 git 取得历史基线**；登记为 C7 public 半项残余（当前不可判定）。
- **触核**：`opencode/packages/**` 6123 文件，newest mtime `2026-10-24 12:06:46`，自 11-01 零修改；仍按弱闭合登记（全树哈希无 pre-f28 基线）。
- **回退演练修正（重要）**：上一轮 `rollback_drill.py` 的 `routes_removed` 用 `"f28 WP2 能力端点" not in text` 判定，而生产注释是 `f28 WP2：核能力端点`（无「能力端点」四字连写），**切割从未发生却判定 True = 假绿**。本批 `rollback_drill2.py` 改为「pre 字节恢复 + SHA256 相等 + py_compile + `rollback_changes_file`（当前≠pre）」的严格判定，`verdict=true`（`rollback_drill.json`；drill 范围 = clean2 增量 + 桥特性禁用；**C8 回退判据未达成**：渲染层 2/6 文件 pre==current、无回退后能力冒烟）。

## 六、偏差 / 边界登记

1. **改前备份偏差**：`test_f28_capability_ledger.py` 的断言更新**未先做 pre 快照**（两处生产 py 已做）。该改动仅替换 3 行断言为 5 行断言，无生产行为；登记为流程偏差，不掩盖。
2. **UI 能力请求改写**：仅测试装置用 CDP `Fetch` 把渲染层能力请求从 8770 改写到 28770（新码桥）；生产配置未改、未落盘。
3. **共享核健康**：本轮在共享核 4096 上跑了 1 次真实短回合（needle 命中），未触发 guardian respawn（本轮 4096 owner 全程 25096）。
4. **对测试会话的副作用**：MDLT 在既有 f34 测试会话 `ses_e5dbcc9a…` 追加 1 轮 user/assistant 并执行 revert→已 unrevert 恢复；未删除其历史消息。

## 七、复算命令

```powershell
# 通道 A（模块0）
python -m pytest modules/模块0_核适配层/test_f28_route_coverage.py modules/模块0_核适配层/test_u0_session_capability_bridge.py modules/模块0_核适配层/test_f28_capability_ledger.py modules/模块0_核适配层/test_u0_bridge_f26_f28_routes.py -q
python -m pytest modules/模块0_核适配层/test_u0_http_bridge.py -q
$env:F28_ROUTE_RED="1"; python -m pytest modules/模块0_核适配层/test_f28_route_coverage.py -q -k red_first -vv
# 生产码桥（28770）+ C3 矩阵
python test_reports/f28/w1/clean2_20261103/launch_prod_bridge.py
python test_reports/f28/w1/clean2_20261103/probe_c3_routes.py
python test_reports/f28/w1/clean2_20261103/probe_c3_parts.py
python test_reports/f28/w1/clean2_20261103/build_route_coverage.py
# dev-26 + 渲染面 MDLT
python test_reports/f28/w1/clean2_20261103/launch_dev26.py
python test_reports/f28/w1/clean2_20261103/dev26_engage.py
python test_reports/f28/w1/clean2_20261103/mdlt_dev26.py
python test_reports/f28/w1/clean2_20261103/mdlt_finalize.py
# 回退 / C7
python test_reports/f28/w1/clean2_20261103/rollback_drill2.py
python test_reports/f28/w1/clean2_20261103/c7_fingerprint.py
```

## 八、未闭合项

- C1 / C2 / C4 / C5 / C6（跨层其余）/ C7（public 无 pre 基线）残余，f28 整体未闭合。
- 通道 A 全局「全绿」仍受他车道 `message.subagent` i18n 键序红影响（f28 自身已清零）。
- 上一轮回退演练假绿已在本批修正并登记。


## 九、GN-004 复核（clean2 首轮）

- `task_id` = ses_e5d1b2d6cffeWZa2rRWbE2Bwp0（subagent_type='GN-004'，真实拉起）。
- 结论：**阻断**；同时确认「C3/C6/C8 的实质代码与 MDLT 证据真实、边界未越权、f28 不可签收」。
- 处置：

| # | 级别 | 发现 | 处置 |
|---|---|---|---|
| H-1 | HARD | C8 回退 drill 只回退 clean2 增量；渲染/i18n 判定自指；旧 manifest 仍引用假绿 | **已修**：
ollback_drill2.py 重写（增量 + 桥特性禁用 + i18n 仅 f28 key + RED）；erdict=true 但 **c8_rollback_criterion_met=false**；README/checklist 降级为「回退判据未达成」；
ollback_manifest.md 重写并更正旧假绿 |
| H-2 | HARD | C3「已闭合（机器面）」越级；「12 全量」不成立；覆盖表 consumer 行错；异常映射无生产消费者 | **已修**：C3 改「未闭合（机器面达成，待 T3）」；覆盖表改 12 矩阵 / 9 handler / 11 有核路径 / 10 唯一 method+path；map_error 明示 test-only 残余 |
| H-3 | HARD | 71 passed 无产物；测试不钉 handler | **已修**：新增 per-handler 守卫 + RED（旁路 handler 会被判红）；保存 pytest_green.txt / pytest_red_first.txt / pytest_u0_http_bridge*.txt；复跑 3 条治理用例受共享 submission 账本污染失败，已如实登记，不把 71 当唯一证据 |
| H-4 | HARD | 模块0 → 模块3 直接 import（I4 / 红线 5） | **登记待裁**：u0_capability_ledger import 模块3.capability_keys 为既有最小实现；需人类/Geass 例外或改 public 契约/注入式；本轮不擅自改架构 |
| S-1 | SOFT | tasks WP2/WP5 与 note 仍写旧状态 | **已修**：tasks WP2/WP5 更新；note §二十二 追加 |
| S-3 | SOFT | 红先证 verified 字段无脚本 | **已修**：probe_red_first_verified.py + 
ed_first_verified.json |
| S-5 | SOFT | mode_restore 传错 preset 500 | **已修**：probe 改用 u7.default_mode_name()；probe_c3_parts 已 200 恢复 |
| S-6 | SOFT | pre_dev avail 无快照 | 已在 §3.2 标注来源（启动前 shell 检查 10810356 KB）；不影响资源门结论 |
| S-7 | SOFT | unrevert 引用不精确 | 已在 §3.1 / mdlt_dev26 记录：probe 于 03:26 调 unrevert 200，核 
evert 现为 null |
| S-8 | SOFT | f34 测试会话副作用 | 已在 §六 登记；建议通知 f34 归属方 |

> 首轮阻断后的修正已完成 H-1/H-2/H-3 + S-1/S-3/S-5；H-4 作为待裁残余。**f28 仍不可签收**；可提交 GN-004 复审。


### 9.1 GN-004 复审（第二次，同一 task_id）

- 结论：**仍阻断**，但阻断点已缩小为**锚点/决策面文本一致性** 3 项（H-1R / H-2R / H-4R），不涉及证据重做。
- 处置：
  - **H-1R**：current-note / spec §十四 / 	asks v6+clean2 行 / gate G-4 的「C8 回退达成」全部改为「通道 B 渲染面达成；回退判据未达成」；与 
ollback_drill.json:c8_rollback_criterion_met=false 对齐。
  - **H-2R**：checklist §二十一 / 	asks v6 / gate G-1 / current-note / spec §十四 的「全量 / 12 / 11 核路由」统一为 **12 矩阵 / 9 handler / 11 有核路径 / 10 唯一 method+path**；C6 行加「限新码桥测试面；部署面 8770 仍旧码」。
  - **H-4R**：gate G-2 增列 I4/红线 5 + map_error test-only；G-3 增 Q7（A 人类/Geass 例外 / B 改 public 契约或注入式 / C 维持未闭合）；checklist §二十一 增 C3 架构残余行。
  - 非阻断项：RED 文案 2→3；README §3.1 / §3 表测试口径更新为 39 passed / 5 skipped / 67 subtests；pytest_u0_http_bridge 68/3 与 excluding 65/6 已如实保留。
- 复审口径：f28 **仍不可签收**；修正后可由「阻断」调整为「警示放行（H-4 待人类/Geass）」。


### 9.2 GN-004 第三轮（收口）

- 结论：**警示放行（H-4 待人类/Geass）**（同一 	ask_id = ses_e5d1b2d6cffeWZa2rRWbE2Bwp0）。
- 复核：H-1R **已修**；H-4R **已修**；H-2R **主体已修**（C6 部署限定语与 tasks clean2 行任务描述为非阻断文本项，已在交付前补齐）。
- 剩余 HARD：**无证据级/红线级**。**警示放行 ≠ f28 闭合 ≠ 人类签收**；f28 仍不可签收。
