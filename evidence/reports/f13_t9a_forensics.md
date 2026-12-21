# f13 T9-A.1 取证报告：E1 IDE 白屏 / E2 设置页崩溃 —— 探针加固 + 冷/暖对照 + C1 归因

> 日期：2026-09-26 · 执行：T9-A.1 取证 subagent（parallel-sub-agent）
> 纪律：f13 spec §四 I7 器械自检 / I8 红先证；波普尔之剑 coding 域六步。
> 证据根目录：`d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A\`（下称 `EV`）。

## 〇、结论速览

| # | 结论 | 三值 |
|---|------|------|
| 1 | 暖态白屏形态 = **态 (a)**（容器在、monaco 从未创建；有打开文件、无 empty 文案） | 通过（证据闭合） |
| 2 | 当前活跃主因 = **C1（optimizeDeps 缓存未提交 → dep chunk 504）**；C2（fs.allow）与 W4（watcher 宿主）当前均不活跃 | 通过（冷/暖对照闭合） |
| 3 | C1 机制 = **暖会话启动时 config 哈希变化触发「删旧 deps → 重优化」，重优化在运行时动态 import 持续发现新依赖期间陷入 cancel-livelock，从未 commit**；冷启动（无缓存/清 temp）首遍优化正常提交 | 通过（代码级+日志级+mtime 对齐） |
| 4 | **C2 定性须修正**：rolldown-vite 7.3.0 的 `safeModulePaths` 机制使「经模块图解析的仓外文件」豁免 fs.allow——模块8 dist/worker 暖冷均可 200 访问；fs.allow 只拦「未经解析的直访」 | 通过（探针实证） |
| 5 | E2 探针加固（Content-Type + `<!doctype` 签名）红绿自证 PASS；暖态实测抓到 **4 例 200+HTML 冒充 JS**（旧探针会判绿）——盲区真实存在 | 通过 |

## 一、器械自检（I7：观测动作发生性断言）

| 观测 | 发生性证据 | 落盘 |
|------|-----------|------|
| 端口/进程 | 暖态 5173→PID 20744(node, electron-vite dev, 04:36:44)、electron 28636(04:36:50)、opencode 29584、8770→python 21720、9333/23333→28636；冷态 5173→35144、8770→28328、9333/23333→27228 | `EV\env_warm.json`；`test_reports\start_dev_latest.log` |
| CDP DOM | 渲染页 target 存在（`http://127.0.0.1:9333/json` 返回 page 条目）；暖态 `treeNodes=30>0`、`tree_open_file ok=true`、`toolbarPath=d:/eureka_agent/STARTUP.md` 命中 | `EV\b6_probes_warm.json`、`EV\b6_probes_cold.json` |
| HTTP | 原始 status/Content-Type/body 头落盘（importgraph JSON 含每失败项 detail+snippet） | `EV\importgraph_warm.json` / `EV\importgraph_cold.json` |
| 冷注入 | 删除前清单落盘（6 个 deps_temp_* 各仅含 23B `package.json`）；删除后 `.vite` 仅剩 `vitest/`（未动） | `EV\deps_temp_predelete_listing.json` |

## 二、红先证（I8）——探针加固红绿自证

加固内容（`sandbox/f13_e2_settings_importgraph.py`）：JS 模块 URL 的 200 响应必须满足 ① Content-Type 含 javascript/ecmascript；② body lstrip 后不得以 `<!doctype`/`<html` 开头（命中判 `html_masquerade`）。新增 `--selftest`。

自证（暖态 dev 上执行，器械即被测环境的真实行为）：

| 用例 | URL | 期望 | 实测 | 证据 |
|------|-----|------|------|------|
| RED_js | `/f13-t9a-no-such-module.js` | 判败 | 200 + `text/html` + `<!doctype html>` → **判败（html_masquerade）** ✓ | `EV\probe_selftest_warm.json` |
| RED_ts | `/src/f13_t9a_no_such_module.ts` | 判败 | 同上 → **判败** ✓ | 同上 |
| GREEN | `/src/pages/settings/SettingsPage.tsx` | 判通过 | 200 + `text/javascript` → **通过** ✓ | 同上 |

overall = **PASS**（exit 0）。红侧同时实证：vite SPA 兜底「200+HTML 冒充 JS」在本环境真实发生——旧探针（仅看 status）对这类 URL 必假绿。

**复算命令**：`python sandbox/f13_e2_settings_importgraph.py --selftest`

## 三、白屏态判定（暖态 → 态 (a)）

暖态（dev 已运行 13h+）b6 探针组输出（`EV\b6_probes_warm.json`）：

| 判定锚 | 实测 | 排除/指向 |
|--------|------|-----------|
| `editorToolbarPath = d:/eureka_agent/STARTUP.md` | 文件已打开 | 排除 (c) 未打开文件 |
| `editor_state.empty = false` | 无 empty 文案 | 排除 (c)/(d) oversize |
| `editor_state.monaco = false`，`html_len = 0`，`monacoReady = 0` | 容器在、**monaco 从未创建** | **→ 态 (a)** |
| `wh_health.timelineN = 100`（文件系统事件持续流入） | watcher 活着 | 排除 W4 活跃 |
| `mono_import_probe.monoApi = FAIL Failed to resolve module specifier`；`deps_fetch_orig = 504`（`monaco-editor_editor_editor__api__js.js?v=1c07508d`）；`deps_fetch_nov = 404` | monaco dep chunk 不可得 | C1 活跃直接证据 |

## 四、冷/暖对照并排表

冷态注入：杀 dev 进程树 + 8770 → 删 6 个 `deps_temp_*` → `python d:\eureka_agent\start_dev.py` 重启（18:01:17 起，18:01:36 5173 LISTENING）。

| 观测项 | 暖态（改前） | 冷态（清缓存重启后） | 判读 |
|--------|-------------|---------------------|------|
| `.vite/deps` 实体 | **不存在**；6 个空壳 `deps_temp_*`（各仅 23B package.json） | **18:01:57 提交成功**：6262 文件 + `_metadata.json`（hash e2e982f8，optimized 219 项含 monaco/mermaid/shiki 等全部重型包） | C1 直接对照 |
| 白屏态 | **态 (a)**（monacoReady=0） | **编辑器正常**：monacoReady=1、viewLines=6、editorTextLen=125、viewLineSamples = STARTUP.md 真实首行 | E1 现象消除 |
| monaco dep chunk | 带 v= **504** / 无 v= **404** | 无 v= **200 text/javascript**（旧 v=1c07508d 504 属预期——旧代 URL 在新代下过期） | 504 根因消除 |
| importgraph（3000 节点） | failures=**313**：504×302、404×7、html_masquerade×4；ct 分布 `(none)×309, html×5, js×2686` | failures=**7**：404×4 + html_masquerade×3，**504×0**；ct 分布 `js×2993`；残余 7 项为爬取器从 chunk 字符串误解析的假 import（`MyComponent`/`types.js`/`state.js`/`footer.js`/`index.js`），暖态同存在，与 deps 无关 | E2 侧 504 清零 |
| 仓外 worker chunk（`/@fs/.../模块8.../monacoEditorWorker-*.js`） | **import ok**（200） | **import ok**（200） | C2 不活跃（见 §六） |
| watcher | timelineN=100，事件流入 | timelineN=41，事件流入；gate locked=true 系核(4096)未起的 **fail-closed 预期行为**（④-10），编辑器仍可读 | W4 不活跃 |

**对照结论**：同一渲染层代码、同一台机器，唯一变因 = `.vite` 缓存状态（清 temp 重启 → 首遍优化提交成功）。白屏与 504 随缓存提交成功而同时消失 → **C1 为当前活跃主因**（因果链闭合）；C2/W4 不活跃。

**复算命令**：暖态侧已不可复算（会话已按授权重启）；冷态侧 =
`python sandbox/f13_t9a_b6_probes.py cold2 <out_dir>` + `python sandbox/f13_e2_settings_importgraph.py --json <out.json>`。

## 五、C1 机制归因（mtime ↔ 进程生命周期 ↔ 日志 ↔ 代码四级对齐）

### 5.1 时间线（全部本地时间 2026-09-26）

| 时刻 | 事件 | 证据 |
|------|------|------|
| 03:49:05 | 更早会话留下 `deps_temp_ebe400e7` | mtime（`EV\env_warm.json`） |
| 04:36:44 | 暖态 dev 启动（node PID 20744，`electron-vite dev`） | 进程 StartTime |
| 04:36:49 | 日志唯一一条 optimize 生命周期行：`Re-optimizing dependencies because vite config has changed` | `test_reports\dev_relaunch_latest.log:53` |
| 04:47:30~56 | HMR 更新 `/src/App.tsx`、`AgentChat.tsx`（**人类/他agent 在改 src**，解释了 configHash/内容哈希为何失稳） | 同日志 :1777-1961 |
| 05:10:22 / 05:16:05 / 05:55:05 / 06:10:15 / 06:33:21 | 5 个 `deps_temp_*` 在本会话内先后创建，**全部只含 package.json，均未提交** | mtime 对齐 |
| 06:33 之后 ~11.5h | 无新 temp、无 `deps/`、无 optimize 日志；页面持续 504 → 白屏/设置崩 | 日志全量 grep（14.8MB 仅 1 条 optimize 行） |
| 18:01:57 | 冷态首遍优化提交成功（6262 文件） | `EV\vite_watch_cold_start.json` |

### 5.2 代码级机制（rolldown-vite 7.3.0，`node_modules/.pnpm/rolldown-vite@7.3.0_*/node_modules/rolldown-vite/dist/node/chunks/node.js`）

1. **启动删旧**：`loadCachedDepOptimizationMetadata`（:30971-30996）——缓存 metadata 存在但 configHash 失配 → 打「Re-optimizing…config has changed」日志后 **`await fsp.rm(depsCacheDir, {recursive, force})` 删掉整个 `deps/`**。暖会话 04:36:49 即此路径：旧 deps 被删，等待重优化回填。
2. **每 run 先建 temp**：`runOptimizeDeps`（:31034-31040）——`processingCacheDir = deps + "_temp_" + hash(pid:ts:rand)`（:31283-31287），**run 一开始**就 mkdir + 写 `{"type":"module"}` package.json。**空壳 = 走到了这里而没走到 commit**。
3. **cancel-livelock**：运行时动态 import 命中未优化包 → `registerMissingImport`（:33575-33585）→ `debouncedProcessing`（debounceMs=**100ms**，:33333）。每个 run 完成时若 `needsReload && newDepsDiscovered`（打包期间又有新发现）→ **走 :33530-33532 `processingResult.cancel()` 不提交**，仅 debug 级日志（默认不可见）。重型包（mermaid/shiki/@uiw/codemirror-extensions-langs/@viz-js 等，`useMermaid.ts:18`、`utils/shiki.ts:17,162`、`CodeEditor/hooks.ts:17,28,33,57`）在用户导航期间持续被发现 → **每个 run 完成瞬间新发现已置位 → 取消 → 不提交 → 下一个 run**。
4. **取消清理静默失败**：cancel→`cleanUp`→`fs.rmSync(processingCacheDir)`（:31046-31056），**`catch {}` 吞咽一切错误**——Windows 上 rolldown 原生侧句柄未释放时 rmSync EPERM → 空壳残留（5 个空壳 = 5 次取消的物证）。
5. **终态**：06:33 最后一次 run 后用户停止触发重页面 → 无新 `registerMissingImport` → **不会再有新 run** → `deps/` 永远缺失、metadata 停留内存态 → 所有 dep chunk URL 504（`ERR_OUTDATED_OPTIMIZED_DEP → 504 "Outdated Optimize Dep"`，:25531-25537）→ E1 白屏（monaco chunk 504）+ E2 设置页崩（懒加载图 dep chunk 504）。
6. **冷启动为何成功**：无缓存 → `!cachedMetadata` 路径（:33397-33443）→ scan + `holdUntilCrawlEnd` → crawl 结束后一次性提交（:33608+ `onCrawlEnd`）；冷态 crawl 窗口内发现的重型包全部并入首遍（optimized 219 项实测含 mermaid/shiki/monaco 等）→ 18:01:57 提交成功。

### 5.3 归因论证（防误报复核）

- 四级证据互洽：磁盘（空壳 ×6、无 deps）↔ 日志（仅启动 1 条 Re-optimizing，零提交/零错误日志——cancel 路径 debug 不可见与之吻合）↔ mtime（5 次会话内 run）↔ 代码（cancel-livelock + rmSync 吞咽路径确实存在）。
- 排除测试自身缺陷：冷态对照同代码同机器，唯一变因是缓存态；探针红先证 PASS。
- 残余不可判定项：**最后一次 run（06:33）是「完成即取消」还是「rolldown build 悬挂」**，现有证据无法区分（两者都留空壳、都无日志）——但两种情形下对外的终态与修复方向相同（include 预登记 + 取消路径可见化），不影响主因定论。登记为「当前不可判定（微观分支）」。

## 六、C2 定性修正（新发现，影响 A.2 修复优先级）

- `/@fs/d:/eureka_agent/STARTUP.md` → **403「outside of Vite serving allow list」**（`EV\fsallow_cold.json`）：fs.allow 严格生效，allow=[cherry 仓根（pnpm-workspace.yaml 标记）+ CLIENT_DIR]（node.js:26657, 22341-22376）。
- 但模块8 dist 与 worker chunk（仓外 `../modules`）暖冷两侧均 **200/import ok**（CDP 证据 `EV\b6_probes_*.json`）。
- 机制：rolldown-vite **import-analysis 把每个经解析的模块 URL 加入 `config.safeModulePaths`**（node.js:28138），`isFileLoadingAllowed` 对集合成员**直接放行**（:20783）——**经模块图解析的仓外文件豁免于 fs.allow**。
- 含义：ledger/33 E1-C2「fs.allow 未覆盖 ../modules → 回落 /@fs/ 被拒」在 rolldown-vite 7.3.0 下**不成立为活跃断点**（9/14 旧日志的 outside-allow-list 属旧世界线/直访场景）。`fs.allow` 增列 `resolve('../modules')` 仍建议作为**低成本纵深防御**（覆盖「未经解析的直访」与 worker 非 import 加载场景），但**不应再作为 E1 主修理由**。

## 七、给 T9-A.2（config 修复）的具体输入

1. **`optimizeDeps.include` 预登记清单（renderer 段）**——实证依据 = 暖态 504 chunk 去重名单 `EV\warm_504_chunks.txt`（302 项）与 E2 变更档清单交叉，重型运行时动态发现包逐项在列：
   `mermaid`、`shiki`、`@shikijs/markdown-it/core`、`@uiw/codemirror-extensions-langs`、`@codemirror/lang-json`、`@viz-js/lang-dot`、`@viz-js/viz`、`codemirror-lang-mermaid`、`qrcode.react`、`lucide-react/dynamic`、`monaco-editor/editor/editor.api.js`。
   机制价值：include 项在**首遍优化即覆盖**（不经运行时发现的 100ms debounce 循环）→ 消除 cancel-livelock 的触发源；冷态 metadata 实测这 11 项全部可被扫描/发现覆盖（219 项 optimized 内），include 化是把「运行时才发现」前移为「启动即优化」。
2. **`server.fs.allow` 增列 `[resolve('../modules')]`（renderer 段）**——降级为纵深防御（§六），低成本，建议保留但标注非主因修复。
3. **附带建议（非 config）**：E1 变更档 step3 的 monacoLoader 错误面（C3）优先级**上调**——本次归因证明 dev 期 optimizeDeps 腐化可长时间静默（11.5h 零日志），loader 可诊断化是用户侧唯一可见告警面。

## 八、证据清单（可独立复算）

| 文件 | 内容 |
|------|------|
| `EV\env_warm.json` | 暖态端口/进程/.vite/CDP 快照 |
| `EV\deps_temp_predelete_listing.json` | 删除前 6 空壳清单（23B package.json ×6） |
| `EV\probe_selftest_warm.json` | 探针红绿自证（I8） |
| `EV\importgraph_warm.json` / `_stdout.txt` | 暖态导入图：313 败（504×302） |
| `EV\importgraph_cold.json` / `_stdout.txt` | 冷态导入图：7 败（504×0） |
| `EV\b6_probes_warm.json` / `b6_probes_cold.json` | b6 探针组冷暖全量输出 |
| `EV\vite_watch_cold_start.json` / `vite_after_cold_importgraph.json` | 冷启动 deps 提交观测（18:01:57，6262 文件） |
| `EV\fsallow_cold.json` | fs.allow 边界探针（STARTUP.md 403 / cherry 仓内 200） |
| `EV\warm_504_chunks.txt` | 暖态 504 chunk 去重名单（302 项，A.2 include 实证输入） |
| `test_reports\dev_relaunch_latest.log` | 暖态 dev 终端日志（:53 Re-optimizing；:1777+ HMR） |
| `test_reports\start_dev_latest.log` | 冷启动日志 |

## 九、未闭合项

1. 最后一次 run（06:33）的「取消 vs 悬挂」微观分支不可判定（§5.3），不影响主因定论与修复方向。
2. 冷态 dev 当前运行中（5173/8770/9333/23333 LISTENING），**opencode 核 4096 未起**（需在 Cherry GUI 点「Eureka Agent」）——本取证不依赖核；主线程若后续活测需核，请人工点击或按 STARTUP.md §四 应急拉起。
3. 渲染层当前处于冷态健康形态（IDE 编辑器可用）——A.2 改 config 后须重启 dev 生效，重启前建议保留当前 `deps/` 作对照基线。
4. 暖态 dev 的启动方式非 start_dev.py（日志在 `dev_relaunch_latest.log`），其 04:36 前的 config 变更内容未考证（与 HMR 改动同源推测，不影响归因）。
