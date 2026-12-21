# f13 T9-A.2 报告：C1 主因修复（optimizeDeps.include 预打包 + fs.allow 纵深防御）

- 日期：2026-09-26
- 支线：f13-infra-sweep / T9-A.2（通道 A：构建/契约/静态侧过饱和机械化测试）
- 修复对象：E1（IDE 白屏）/ E2（设置页崩溃）同源主因 C1——optimizeDeps 预打包 cancel-livelock 致 dep chunk 504
- 改动文件（唯一）：`d:\eureka_agent\cherry-studio-v1.9\electron.vite.config.ts`（renderer 段，2 处）
- 改前快照（已存在且与改前文件逐行一致，比对确认）：`d:\eureka_agent\.trae\documents\archive\assets\20260926_f13T9批1_改前快照\electron.vite.config.ts`

## 一、工程过程（三段交接 1/3）

| # | 步骤 | 结果 |
|---|------|------|
| 1 | 读取受保护上下文：改前快照、冷基线 importgraph_cold.json、暖态 RED 基线 warm_504_chunks.txt（302 项） | 通过 |
| 2 | 11 项 include 键名核对：node_modules 存在性 + 导出名（exports/main/module）+ 冷态 metadata 219 项 optimized 键名交叉 | 11/11 真实存在，键名与 metadata 逐字一致 |
| 3 | 单点修改 config（include 预登记 + fs.allow 增列） | 完成，diff 22 行 |
| 4 | run1：杀 dev → 删 `.vite/deps*` → 冷启动 → deps 提交 → 采 metadata 命中表 → 探针复跑 | 转绿（11/11 命中，504=0，failures=7=基线） |
| 5 | run2：再删 deps* → 二次冷启动 → 复采 metadata + 探针 + selftest | 稳定复现绿（hash 与 run1 逐字一致） |

### run1 执行插曲（如实记录，不影响证据有效性）

- 18:53:44 第一次冷启动（deps 已删）成功提交 deps（hash=4f6cf22d，11/11 命中，18:55:46 采集）；18:55:46 前后因 AI 终端复用机制将新命令调度到托管 start_dev.py 的同一终端，后台进程被 KeyboardInterrupt 杀死（exit 1），5173 中断。
- 19:00:55 重启再次被同机制杀死。
- 19:04:12 起改用 `Start-Process` 脱离 AI 终端托管（run1 探针在此会话上跑通）；run2（19:07:11）同法冷启动。
- **基建教训（登记）**：后台长驻进程不得与后续命令共用 AI 终端，须以 Start-Process 脱离终端生命周期。run1 的 metadata 命中证据采自真正冷启动提交（deps 删除后首遍优化），探针 HTTP 层证据采自同一份已提交 deps 的服务进程，证据链完整可复算。

## 二、改动内容（diff 摘要，全量见 `evidence\T9A\a2_config_diff.txt`）

### 改动 1（主因修复）：renderer.optimizeDeps.include 预登记

实证依据：暖态 504 chunk 去重名单 `evidence\T9A\warm_504_chunks.txt`（302 项）与冷态 metadata 219 项 optimized 交叉。302 项 504 chunk 中绝大多数为 mermaid/shiki 按需语言/主题 chunk（abap-*.js、classDiagram-*.js 等），它们的父级入口正是以下 11 个运行时动态 import 的重型包——include 化把动态发现前移为首遍优化即覆盖（holdUntilCrawlEnd 正常提交路径），消除 cancel-livelock 触发源。

```ts
optimizeDeps: {
  exclude: ['pyodide'],
  include: [
    'mermaid',
    'shiki',
    '@shikijs/markdown-it/core',
    '@uiw/codemirror-extensions-langs',
    '@codemirror/lang-json',
    '@viz-js/lang-dot',
    '@viz-js/viz',
    'codemirror-lang-mermaid',
    'qrcode.react',
    'lucide-react/dynamic',
    'monaco-editor/editor/editor.api.js'
  ],
  esbuildOptions: { target: 'esnext' }
}
```

### 改动 2（纵深防御，非主因修复）：renderer.server.fs.allow 增列

```ts
server: {
  host: '127.0.0.1',
  fs: { allow: [__dirname, resolve('../modules')] }
}
```

定位说明：T9-A.1 已证 rolldown-vite 7.3.0 的 safeModulePaths 使经 alias 解析的仓外文件豁免 fs.strict 拦截（`fsallow_cold.json`），此项仅作后续版本行为回退兜底。注意自定义 allow 会整体替换默认 workspace root 推导，故同时显式保留 `__dirname`。

### include 键名存在性核对（改前核对，禁止照抄声明的实证）

| include 项 | node_modules 存在 | 导出名核对 | 冷态 metadata optimized 键名一致 |
|---|---|---|---|
| mermaid | ✔ | main/exports ✔ | ✔ |
| shiki | ✔ | main/exports ✔ | ✔ |
| @shikijs/markdown-it/core | ✔ | exports "./core" ✔ | ✔ |
| @uiw/codemirror-extensions-langs | ✔ | main/exports ✔ | ✔ |
| @codemirror/lang-json | ✔ | main/exports ✔ | ✔ |
| @viz-js/lang-dot | ✔ | main/exports ✔ | ✔ |
| @viz-js/viz | ✔ | main/module/exports ✔ | ✔ |
| codemirror-lang-mermaid | ✔ | main/exports ✔ | ✔ |
| qrcode.react | ✔ | main/exports ✔ | ✔ |
| lucide-react/dynamic | ✔ | 0.525.0 无 exports 字段，包根 `dynamic.mjs` 实体文件解析 ✔ | ✔ |
| monaco-editor/editor/editor.api.js | cherry 仓已移除（✘，预期内） | 经 renderer alias 钉到模块8 副本 `modules\模块8_IDE协同面\node_modules\monaco-editor\esm\vs\editor\editor.api.js`（存在 ✔） | ✔ |

结论：11 项全部真实可用，无需剔除项。

## 三、红→绿证据链（三段交接 3/3 之验证结论）

### RED（改动前已坐实，T9-A.1 取证，本任务未复造）

- 暖态基线 `evidence\T9A\importgraph_warm.json`：504×302（去重名单 `warm_504_chunks.txt`）。
- 冷态基线 `evidence\T9A\importgraph_cold.json`：failures=7（404×4 + html_masquerade×3，504×0，均为爬虫假 import：MyComponent/types.js/state.js/footer.js/index.js）。

### GREEN（本任务产出，全部落盘 `evidence\T9A\a2_*.json`）

| 判据 | run1 | run2（二次冷启动） |
|---|---|---|
| 冷启动 deps 提交成功 | ✔（hash=4f6cf22d, configHash=8d9bab20, optimized=219） | ✔（hash/configHash/optimized 与 run1 逐字一致，deps 文件数 6262，无 deps_temp_* 残留） |
| metadata.optimized 覆盖 11 项 include | 11/11 hit（`a2_metadata_include_hits_run1.json`） | 11/11 hit（`a2_metadata_include_hits_run2.json`） |
| importgraph 504 数 | 0 | 0 |
| importgraph failures | 7（与冷基线逐 URL 相同：404×4 + html_masquerade×3） | 7（同左，无 html_masquerade 新增） |
| 探针 --selftest | overall=PASS（exit=0，RED×2 + GREEN×1 全 ok，`a2_probe_selftest.json`） | 同一份 selftest 结果（探针红绿自证与运行序无关） |
| dev 日志 optimize 生命周期 | 无 Re-optimizing / new dependencies / Forced re-optimization / cancel 行（`a2_dev_log_optimize_lines.txt`） | 同左（`a2_dev_log_run2_lifecycle.txt`；仅有的 deps 目录警告 = 4 条爬虫假 import 的 404 提示，与基线同构） |

### 复算命令

```powershell
# 1) metadata 命中表复算
$m='d:\eureka_agent\cherry-studio-v1.9\node_modules\.vite\deps\_metadata.json'
$j = Get-Content $m -Raw | ConvertFrom-Json
$inc = @('mermaid','shiki','@shikijs/markdown-it/core','@uiw/codemirror-extensions-langs','@codemirror/lang-json','@viz-js/lang-dot','@viz-js/viz','codemirror-lang-mermaid','qrcode.react','lucide-react/dynamic','monaco-editor/editor/editor.api.js')
$opt = $j.optimized.PSObject.Properties.Name
$inc | ForEach-Object { "{0} => {1}" -f $_, ($opt -contains $_) }

# 2) importgraph 探针复跑（failures≤7 且 504=0 即绿）
python d:\eureka_agent\sandbox\f13_e2_settings_importgraph.py --json <out.json>

# 3) 探针红绿自证
python d:\eureka_agent\sandbox\f13_e2_settings_importgraph.py --selftest --json <out.json>  # overall=PASS

# 4) 冷启动复现（删 deps* → 重启 → 5173 LISTENING 且 _metadata.json 存在即提交成功）
```

### 证据文件清单

- `a2_config_diff.txt`（config 改前→改后 diff，22 行）
- `a2_deps_predelete_listing_run1.json` / `a2_deps_deleted_run1.json` / `a2_deps_deleted_run2.json`
- `a2_dev_launch_run1.json` / `a2_dev_launch_run2.json`（脱离终端启动记录）
- `a2_metadata_include_hits_run1.json` / `a2_metadata_include_hits_run2.json`（11/11 hit）
- `a2_importgraph_run1.json` / `a2_importgraph_run2.json`（+ `_stdout.txt`）
- `a2_probe_selftest.json` / `a2_probe_selftest_stdout.txt`（overall=PASS）
- `a2_dev_log_optimize_lines.txt` / `a2_dev_log_run2_lifecycle.txt`

## 四、交接状态（三段交接 2/3）

- 本任务（T9-A.2，通道 A）：**已闭合**——六步骨架走完，红归因锚齐备（RED=T9-A.1 坐证的 504×302 + 本任务同注入下 GREEN 对照），二次冷启动复跑稳定，证据全落盘。
- 注意：探针进程退出码为 1 是既有语义（存在基线 7 项假 import failures 时非零退出，T9-A.1 冷基线同此），判定口径以 failures≤7 且 504=0 为准，不是本次回归。
- 探针运行期间 dev 日志出现的 `The file does not exist at .../deps/{MyComponent,types.js,state.js,footer.js}` 警告 = 爬虫假 import 的服务器侧同构日志，与基线一致，非新缺陷。

## 五、未闭合项（显式列出，非沉默）

1. **通道 B（UI 行为侧）不在本任务范围**：E1 白屏 / E2 设置页崩溃的实机 UI 验证由 T9-A.3~A.5 承担，本报告不宣告 E1/E2 闭合，仅宣告其同源主因 C1 在通道 A（构建/HTTP 层）已闭合。
2. include 11 项未触发任何构建/启动报错，无剔除项、无静默跳过。
3. 基建教训登记：AI 终端复用机制会杀死托管在同一终端的后台长驻进程（两次实测，KeyboardInterrupt）；后续任务拉 dev 须用 `Start-Process` 脱离终端。

## 六、待主线程动作

本任务产出**待主线程独立核验 + 批收口 GN-004**。本 subagent 上下文无权自行拉起 GN-004，特此显式提醒主线程在合适时机对本任务产出执行 GN-004 审查（重点核查项：红→绿对照的真实性、11 项命中表与 metadata 原文一致性、run1 插曲对证据链的影响评估）。
