# F701-a-IS · N 浏览器 runner 策略叶（无 live）报告 — 2026-11-16

> 叶：N 浏览器 runner 策略叶（无 live）→ 向 F701-a-PL 汇报。
> 召回（每节点显式）：**G0-zero-mask-meta-discipline-ritual（Zero/lelouch）** → **popper-sword** → **popper-sword-coding**。
> 写面：`test_reports/f701a/is/n_fix/runner_20261116/**`；`.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。
> 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；时间墙 `case 120 / whole 300 / step 30 / stall 30`；
> 资源门 **`--rss-limit-mb 1800 --approval-ref human-20261116-f701a-n-browser-1800`**（**未用 2048**；**未降墙/改判据**）。

## 0. 结论（一句话）

- **native runner 在 1800 门下仍不可跑**：本叶 s10 复测峰值 **2099.9MB**，与上一轮 10/10 `BLOCKED(resource_rss_high)` 一致。
- **瓶颈归因（新证据）**：Node 进程 RSS 增长到 1.8–2.1GB，但 **V8 heapUsed 仅约 196MB**（heapTotal 274MB，external 13MB）；Chromium `chrome-headless-shell` 稳定约 **239MB**。⇒ 内存是 **Vite/Rolldown 依赖优化器的 off-heap/native 内存**，不是 V8 heap、也不是 Chromium。
- **`--max-old-space-size` 无效**；**Chromium launch args 无效**（chrome 稳定 239MB）；`--single-process` 未采用（瓶颈不在 chrome）。
- **`noDiscovery` 可把峰值压到 1555–1711MB（<1800）并进入用例阶段**，但会破坏 CJS 互操作：`shallowequal` / `aria-query` / `react-is` 均报 `does not provide an export named ...`；root/project `include` 覆盖未能让浏览器侧命中优化产物。⇒ **FAIL(runner_semantics)，不可作为 browser 证据**。
- **1 片自检未通过**（0 passed / 0 failed；未进入用例执行）。**未跑其余 9 片**（按任务纪律，1 片不通过不扩片）。
- **`U-23` = `仍 BLOCKED`**；**N 修正 = `未闭合`**；**IS 子支线 = `未闭合`**。

## 1. 调查结论（只读，file:line）

| 项 | 位置 | 结论 |
|---|---|---|
| renderer-browser project | `cherry-studio-v1.9/vitest.config.ts:149-157` | `browser: { enabled, provider:'playwright', headless:true, instances:[{browser:'chromium'}] }`；**无 launchOptions** |
| 优化器 include | `cherry-studio-v1.9/vitest.config.ts:122-148` | 12 项显式 include（含 `monaco-editor/editor/editor.api.js`）；renderer 侧另有 14 项重包 include（`electron.vite.config.ts` renderer.optimizeDeps） |
| 浏览器启动参数注入点 | `@vitest/browser/dist/webdriver-KA1WiV0q.js:57-80` | `launchOptions = { ...this.options?.launch, headless }` → `playwright.chromium.launch(...)` |
| instances 覆盖规则 | `vitest/dist/chunks/cli-api.BkDphVBG.js:7540` | **存在 `browser.instances` 时，`browser.providerOptions` 被忽略**；必须把 `launch` 放在 instance 上 |
| 运行配方 | 本叶 `run_browser_runner.py` / `vitest.runner.config.ts` | 外部 `--config` + instance.launch + 可选 optimizeDeps 旋钮；**不改仓库配置/产品源码** |

### 1.1 不改变测试语义的候选（本叶实测）

| 候选 | 是否改变语义 | 实测 |
|---|---|---|
| Chromium args：`--no-first-run,--no-default-browser-check,--disable-background-networking,--disable-extensions` | 否（渲染/DOM 语义不变） | 通过 instance.launch 生效（CHROME_CMDLINE 含 marker；见 §6）；但**不解决 Node 峰值** |
| `--disable-gpu` / `--disable-dev-shm-usage` | 基本不改 DOM；GPU 对视觉截图可能有影响 | 未采用（chrome 仅 239MB，非瓶颈） |
| `--js-flags=--max-old-space-size=...` / `NODE_OPTIONS=--max-old-space-size=1152` | 否（仅 GC 阈值） | **实测无效**：heapUsed≈196MB，RSS 仍 1.8–2.1GB（native off-heap） |
| `--single-process` / `--renderer-process-limit=1` | Chromium 进程模型变化，风险高 | 未采用（非瓶颈） |
| `optimizeDeps.noDiscovery=true` | 打包/预构建策略变化，理论上不改测试语义 | **实测破坏 CJS 互操作**（见 §3） |
| 关闭 source map / 线程池 | 理论上不改语义 | 未获正收益证据，未采用 |

## 2. 归因证据（off-heap，不是 V8 heap）

`attr_debug`（native 配置 + 全局 memory probe + `DEBUG=vite:*`）实际采样：

```
GLOBAL_NODE_MEM t=0.6 heapUsed=136.8 heapTotal=214.2 external=8.0 rss=345.6
GLOBAL_NODE_MEM t=3.2 heapUsed=184.4 heapTotal=267.0 external=14.8 rss=683.5
GLOBAL_NODE_MEM t=6.2 heapUsed=171.0 heapTotal=268.2 external=13.7 rss=1111.7
GLOBAL_NODE_MEM t=8.8 heapUsed=196.0 heapTotal=274.0 external=13.0 rss=1448.3
GLOBAL_NODE_MEM t=9.3 heapUsed=150.0 heapTotal=277.0 external=13.0 rss=1748.7
```

- heapUsed ≈ **150–196MB**，heapTotal ≈ **274MB**，external ≈ **13MB**；RSS 从 345MB 涨到 **1.8GB+**。
- per-process：`node.exe` 从 3MB → 2032MB；`chrome-headless-shell.exe` 稳定 **237–239MB**（5 进程）。
- Vite debug 显示依赖优化器在解析 `monaco-editor` CSS、`@lezer/*`、`@codemirror` 等大图；每次冷启动创建新的 `deps_temp_*`（当前 `node_modules/.vite/vitest/<hash>` 下累计 47+ 个），说明**优化器未提交/反复失效**。
- 对照：2026-11-15 15:07 的 browser PASS（R3TruncationOrphan 24/24，wall 3.53s）峰值仅 **698MB** —— 与「暖缓存」形态一致，支持「冷缓存导致 native 峰值爆炸」的判断。

## 3. 候选矩阵（全部 s10；F40 唯一入口；每片 1 次；`rss_limit=1800`）

| # | 候选 | 峰值 child | 峰值 total | 六值 | 是否进入用例 | 备注 |
|---|---|---|---|---|---|---|
| 0 | `attr_baseline`（native） | 2072.8 | **2099.9** | **BLOCKED(resource)** | 否 | 复现 1800 轮底座 |
| 1 | `attr_debug`（native + probe/debug） | 1901.1 | 1928.5 | **BLOCKED(resource)** | 否 | 归因证据（§2） |
| 2 | `attr_heap`（heap cap 1152） | 1833.1 | 1860.6 | **BLOCKED(resource)** | 否 | heap cap 无效 |
| 3 | `candidate1`（native + chromium args + heap 1152） | 2068.1 | 2095.4 | **BLOCKED(resource)** | 否 | chrome args 不解决 |
| 4 | `candidate2`（`noDiscovery`） | 1711.3 | 1738.5 | **FAIL** | 否（import 失败） | `shallowequal` default 缺失 |
| 5 | `candidate2b`（`noDiscovery` + verbose） | 1619.0 | 1646.6 | **FAIL** | 否 | 同上 |
| 6 | `candidate2c`（`noDiscovery` + include `shallowequal`） | 1647.3 | 1674.8 | **FAIL** | 否 | include 未命中浏览器侧 |
| 7 | `candidate3`（scoped discovery entries） | 1800.5 | 1827.8 | **BLOCKED(resource)** | 否 | entries 被 Vitest 覆盖 |
| 8 | `candidate4`（drop monaco include） | 2193.6 | 2221.1 | **BLOCKED(resource)** | 否 | 不是 monaco 单点 |
| 9 | `candidate5b`（single include + drop monaco） | 2083.4 | 2110.7 | **BLOCKED(resource)** | 否 | test.include 不限制优化器扫描 |
| 10 | `candidate7`（`noDiscovery` + 最小 include） | 714.3 | 741.9 | **FAIL** | 否 | setup 阶段 `aria-query` 缺失 |
| 11 | `candidate7b`（+aria-query/@testing-library） | 1666.3 | 1693.8 | **FAIL** | 否 | `react-is` 缺失 |
| 12 | `candidate7c`（+react-is 等） | 1638.4 | 1666.0 | **FAIL** | 否 | `react-is` 仍 raw |
| 13 | `candidate8`（root+project include/noDiscovery） | 1555.6 | **1583.2** | **FAIL** | 否 | root include 仍未命中浏览器侧 |

- 所有 run：`rss_limit_mb=1800.0`（15/15 个 `resources.json`，`values_observed=[1800.0]`，**无 2048**）；`orphans=[]`。
- **没有任何候选达到 `passed>0`**；`covered_files/total_files = 0/1`（单文件自检口径）。
- 最小资源候选 `candidate8` 总峰值 **1583.2MB < 1800**，但 `react-is` CJS 互操作失败 → **不能算通过**。

## 4. 1 片自检结果（task 要求项）

| 项 | 值 |
|---|---|
| 目标片 | `s10_sessions_r14e` = `src/renderer/src/pages/agents/components/__tests__/Sessions.r14e.test.tsx`（最轻） |
| 结果 | **未通过**；`total=0, passed=0, failed=0`（未进入用例执行） |
| runner 参数（最终候选） | `--config test_reports/f701a/is/n_fix/runner_20261116/vitest.runner.config.ts`；`N_RUNNER_NO_DISCOVERY=1`；`N_RUNNER_INCLUDE_OVERRIDE=...`；`N_RUNNER_CHROMIUM_ARGS=--no-first-run,...`；`rss_limit_mb=1800` |
| 峰值 | child `1555.6MB` / total `1583.2MB`（candidate8） |
| 墙 | candidate8 `18.174s`；native baseline `12.789s` |
| 是否扩片 | **否**（1 片未通过；按任务不跑其余 9 片） |

## 5. 覆盖 / `U-23`

- **`covered_files / total_files = 0 / 1`**（本轮 1 片自检）。
- **PASS = 0；FAIL = 0（产品断言层面）；BLOCKED(resource) = 7 次；FAIL(runner_semantics) = 8 次**（其中 1 次 `candidate5` 为 runner include 路径误配、未进入用例；其余为 CJS 互操作失败）；未跑 = 0（s10 已尝试不同 runner 配置）。
- **`U-23` = `仍 BLOCKED`**：native runner 的 s10 total 峰值 **2099.9MB > 1800**；不是「部分解除」。
- **N 修正 = `未闭合`**；**IS 子支线 = `未闭合`**。

## 6. 器械自检 / 红先证（actual run；F40）

| # | 检查 | 脚本/参数 | 实际结果 | 证据 |
|---|---|---|---|---|
| ① | 资源门能红 | `browser_1800_20261116/probes/probe_hold_exit0.py` `--rss-limit-mb 1` | **BLOCKED(resource_rss_high)**（total 36.215 > 1） | `browser_1800_20261116/selfcheck/sc_resource_red/`（复用，同适配器） |
| ② | 资源门能绿（同脚本反向） | 同上 `--rss-limit-mb 1024` | **PASS**（total 46.805 < 1024） | `browser_1800_20261116/selfcheck/sc_resource_green/`（复用） |
| ③ | 失败不误记 PASS | `probe_exit7.py` `--rss-limit-mb 1024` | **FAIL**（exit_code=7） | `browser_1800_20261116/selfcheck/sc_fail_mapping/`（复用） |
| ④ | 自然红/绿区分（本轮） | 同一 adapter/同一 1800 门：native vs candidate8 | native **BLOCKED**（2099.9）/ candidate8 **不触发资源门**（1583.2） | `runs/attr_baseline/`、`runs/candidate8_s10/` |
| ⑤ | 未用 2048 | 15 个 `resources.json` | `rss_limit_mb_values=[1800.0]`；`has_2048=false` | `runs/**/resources.json` |
| ⑥ | runner 注入真实发生 | CHROME_CMDLINE 含 marker `--n-runner-marker-20261116` | **True**（instance.launch 生效） | `runs/candidate1_s10/adapter/.../stdout.log` |

- ④ 是**本轮新增**的自然区分力证据：同一适配器、同一 1800 门，native 被拦、candidate8 未被拦 → 资源门非恒红。
- ①–③ 为上一轮 actual run 的复用（任务书允许「器械自检可复用」）；适配器版本未变。
- 无 `orphans`；所有 run 结束后无本叶 chromium/electron 残留。

## 7. 下一策略建议（1 片仍不可跑）

> **不得用 2048**、**不得用 Node 替代 browser**、**不得降墙/改判据** 的前提不变。

1. **一次性授权暖缓存（首选）**：以一次**受控的**更高上限（如 2560MB，需 PL/人类单独授权）运行 native 配置，让 Vite/Rolldown 依赖优化器**完整提交** `node_modules/.vite/vitest/<hash>/_metadata.json`；随后 10 片在 **1800** 门下应回到 ~700MB（证据：2026-11-15 15:07 PASS 698MB）。该更高上限只用于**暖缓存构建步**，不用于正式 browser 证据 run。
2. **修复缓存反复失效**：当前同 hash 目录 47+ 个 `deps_temp_*`、无 `_metadata.json`，且日志有 `Re-optimizing dependencies because vite config has changed`；需定位 config hash/`cacheDir` 稳定性（是否被其他支线/实例共享写面打断提交协议），否则暖缓存也留不住。
3. **预构建 dep cache 产物**：把 optimizeDeps 缓存作为独立构建步产出并只读挂载给 10 片；仍走真实 Chromium，不替代 browser。
4. **独立 Chromium/Playwright 通道**：绕开 Vitest 的 client/test 双 server 优化器，自建 browser harness + 预构建 dep cache；必须保留真实 Chromium 与现有测试语义。
5. **测试分层**：纯逻辑断言迁 Node；**仅** UI/布局/浏览器语义保留 browser；但 **Node 证据不得替代 browser 证据**，且 N-surface 组件测试多数依赖真实 React 19 浏览器环境，预计覆盖有限。
6. **不建议继续的路径**：`--max-old-space-size`（heap 非瓶颈）、`--disable-gpu`/`--single-process`（chrome 仅 239MB）、单点 drop monaco（峰值 2221MB）、`test.include` 收窄（优化器仍扫描）。

## 8. task_id 链

- 本叶自身 `task_id`：**`当前不可判定`**（由拉起方 F701-a-PL 从 task 工具结果逐字捕获并登记；本叶不可见）。
- 本叶**未向下拉起子代理** ⇒ 无下级 `task_id` 链。

## 9. 三值 / 边界

| 项 | 三值 |
|---|---|
| N 修正 | **`未闭合`** |
| `U-23` | **`仍 BLOCKED`** |
| IS 子支线 | **`未闭合`** |

- **未起 live；未改产品/契约/public/`.anchors`/current-note/主锚；未改判据；未降墙；未用 2048；未用 Node 替代 browser；未跑 N=200；F701-a 未闭合；R14 未跑；BLOCKED/FAIL 不得写 PASS。**
- 共享 `4096/8770/23333` 未触碰；未起 dev；清理仅按适配器记录的本 PID 树；`orphans=[]`。
- 唯一写入的仓库外产物：本目录 + `.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）；其余只读。

## 10. 证据索引

- 报告：本文件；runner：`run_browser_runner.py`；候选配置：`vitest.runner.config.ts`；内存探针：`mem_probe_global.ts`。
- 逐 run：`runs/<label>/adapter/<case>/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json` + `runs/<label>/work/{audit_step.json,vitest.json,stdout.log,stderr.log}`。
- 归因：`runs/attr_debug/work/stderr.log`（GLOBAL_NODE_MEM / vite:resolve）；per-process：`runs/attr_baseline/adapter/.../stdout.log`（MEM/CHROME_CMDLINE）。
- 自检复用：`../browser_1800_20261116/selfcheck/**`。
