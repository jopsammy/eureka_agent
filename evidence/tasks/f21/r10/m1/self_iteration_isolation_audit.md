# F21 M1 批 · 自指迭代模式（self-iteration）隔离审计报告

- 日期：2026-10-08（M1 批 subagent，F21 支线）
- 范围：self-iteration 深隔离——渲染层 / 桥 / 核 / 共享边界覆盖 / 遗留例外
- 方法：代码实读（file:line）+ 活体只读实证（运行中的 SI 实例 `self-iteration-20000`；本批只读、未触碰）
- 总判定：**五面主体隔离成立（活体全链路证据）；无阻断级问题。** 发现 1 项未登记共享面（`.anchors/`，中低）+ 2 项代码级缺口（env-only 半隔离 / packaged KERNEL_CONFIG_PATH，中）+ 若干低优先登记项。

## 0. 活体样本与证据源

运行中 SI 实例（他人批次 19:11 启动，本批只读观测）：

| 组件 | PID | 端口 / 落点 | 证据 |
|---|---|---|---|
| electron（main） | 7812 | cmdline `...\out-offset-20000\main\index.js`；持 CDP/API | `Get-CimInstance Win32_Process` |
| vite（dev server） | 25512（→ electron 父链） | 25173 | netstat owner |
| CDP / API | 7812 | 29333 / 43333 | netstat owner |
| 桥（python） | 24944 | 28770；sidecar=`.eureka-self-iteration\self-iteration-20000\logs\bridge_instance.json` | sidecar + `/healthz` |
| 核（opencode） | 25080 | `serve --port 24096`（父=7812） | `Get-CimInstance` |

关键文件：
- `test_reports/runtime_ports_self-iteration-20000.json`（asOf 2026-10-08 19:12:06，ports={vite:25173, cdp:29333, api:43333, kernel:24096, bridge:28770}）
- `test_reports/start_dev_self-iteration-20000.log`（19:11:49 起始）
- `.eureka-self-iteration\self-iteration-20000\`（userData / opencode-{data,cache,config,state} / events.jsonl / logs）
- 旁证（env-only 混合态）：同日志 19:06:30–19:07:05 段（见 §e-1）

## 1. 分面结论

### a) 渲染层 — 隔离成立（活体）

| 项 | 设计 | 活体实证 |
|---|---|---|
| vite/cdp/api 端口 | 全员 +20000（25173/29333/43333） | 三端 LISTENING（netstat owner 校验）；runtime 文件与启动日志一致（`端口谱：vite=25173 cdp=29333 api=43333 ...`） |
| userData | `<base>/userData` | `.eureka-self-iteration\...\userData\`（lockfile 19:12:05；Local Storage/IndexedDB/Data/logs 均在此） |
| 四 XDG 根 | data/cache/config/state 全 per-instance | `opencode-data\opencode\opencode-dev.db`（249856B，19:18:28）· `opencode-cache\opencode` · `opencode-config\opencode\opencode.json` · `opencode-state\opencode` 全部物化于实例 base |

代码锚：offset 计算 `port_spectrum.json:6-10` + `test_reports/lib/runtime_ports.py:54-68`；注入 `start_dev.py:408-410`（SI 分支）；vite 口 `electron.vite.config.ts:127`；CDP `index.ts:123-132`；API `apiServer/config.ts:14`；userData `config.ts:7-17`；XDG 四根 `start_dev.py:509-519` + `portSpectrum.ts:304-338`。

### b) 桥 — 隔离成立（活体）

- **独占桥 28770**（pid 24944），非共享 8770：SI 分支不进入 shared/attach 路径（`start_dev.py:586-587`），绑定口取 `EUREKA_BRIDGE_PORT`（`u0_http_bridge.py:2281-2283`）；`EUREKA_BRIDGE_BIND_MODE=strict` 仅 shared 注入（`start_dev.py:434-443`）⇒ SI 保留 scan+offset（`u0_http_bridge.py:2209-2263`）。
- **桥→核指向自迭代核**：sidecar `"kernelBaseUrl": "http://127.0.0.1:24096"`；`GET :28770/healthz` 实测 `"kernelChannel":"up","kernelBaseUrl":"http://127.0.0.1:24096"`。链：`start_dev.py:460` 注入 `EUREKA_KERNEL_BASE_URL` → `u0_kernel_adapter.py:157` `KERNEL_BASE_URL`。
- **sidecar 每实例独立**：`start_dev.py:523`；`u0_http_bridge.py:2314-2327`；`portSpectrum.ts:387-393`。

### c) 核 — 隔离成立（活体）

- 核口 24096 = base+offset（4096+20000；free_scan 族 24096..24115：`u0_kernel_adapter.py:270-296`；TS 侧 SI 走 `resolveServicePort` 不读共享：`portSpectrum.ts:231-234`）。
- DB 独立：SI `opencode-dev.db` 249856B vs 全局 `~/.local/share/opencode/opencode-dev.db` 210698240B（互不同源、不同 mtime）。
- **与共享 4096 无共享面泄漏（逐路径核查）**：
  - TS 核管家：SI 不进共享守卫（`OpenCodeKernelManager.ts:559-561` `isSharedOffsetInstance` 仅 shared；共享 kill/attach 守卫 `:521-556/:577-586`）。
  - SI 桥 runtime 核口解析显式排除 dev-default 文件（`u0_kernel_adapter.py:299-320`，`_runtime_kernel_port` 的 SI 过滤）。
  - start_dev 共享核解析函数仅在 shared 分支调用（`start_dev.py:444-454`）；SI 分支端口 = base+offset。
  - sidecar 指向 24096（见 b）；无任何 4096 指向。
- 已知兜底（非泄漏，登记）：`KERNEL_BASE_URL` env 缺省兜底 `http://localhost:4096`（`u0_kernel_adapter.py:157`）——仅当编排未注入 env 时理论可达；start_dev SI 恒注入。

### d) shared_boundary 覆盖 — 5 面登记 + 1 面未登记

登记面（`port_spectrum.json:14-30`）：`kernel:4096` / `bridge:8770` / `opencode_config` / `opencode_data` / `governance_ledgers`；`shared_only_when="instances_not_in_self_iteration_mode"`。
SI 实测：五面**全部不共享**（24096 / 28770 / 四 XDG / 自有 DB / 自有 `EUREKA_LEDGER_PATH` + 提交账本 = `<base>/events.jsonl`、`<base>/submission_events.jsonl`）。

**未登记共享面：`.anchors/`（治理锚点目录）— 中低严重度**

- 活体证据（`test_reports/start_dev_self-iteration-20000.log`，2026-10-08 19:11:52）：
  `治理消费者已接线：ledger=module anchors_dir=d:\eureka_agent\.anchors stage=S2`
- 代码链：`u0_http_bridge.py:2489` 读 `EUREKA_BRIDGE_ANCHORS_DIR`（可空）→ `u0_governance_consumer.py:198` 默认 `<projectRoot>/.anchors`。
- **注入链缺口**：全仓（modules + cherry src）该 env 仅上述两处**读**、无任何**写**（start_dev.py / portSpectrum.ts / port_spectrum.json 均无该键）⇒ SI 桥与基线桥**双写共享 `.anchors/`**；同名 checkpoint_ref 的锚点文件可互覆。
- 影响：不破坏端口/数据隔离；破坏「完整两套」在治理锚点层的表述；并发同名写存在互覆可能（浅隔离下因共享单桥为单写者，此问题为 **SI 模式特有**）。

其他共享面（设计性、非缺陷登记）：`sandbox/`、`public/`、`test_reports/`、仓库工作树（SI 核 cwd=工程根 = 共享工作区）——属「工作区共享」，非运行期数据。

### e) 遗留 / 例外

1. **【中】env-only 半隔离（start_dev 路径）**：仅 env `EUREKA_SELF_ITERATION=1`、不带 `--self-iteration` flag 时，得到「混合态」：端口偏移 +20000 生效、tag=self-iteration-N、userData/账本落 `test_reports/instances/self-iteration-N/`，但**桥/核走 shared（attach 8770/4096）、四 XDG 不注入**。
   - 活体实证（同一日志 19:06:30 段）：`共享模式：检测到已健康桥（口 8770）→ attach 复用` + `端口谱：... kernel=4096 bridge=8770` + `[shared-guardian] sidecar_corrected ... test_reports\instances\self-iteration-20000\logs\bridge_instance.json`。
   - 根因：`bridge_mode` 仅由 argparse flag 判定（`start_dev.py:412`、`:271-276`），offset/tag 由 env 推导（`runtime_ports.py:54-85`）——两入口判据不一致。
   - 对照文档：E61 将 env 与 flag 并列为形态入口（`20261002_模块0_多开浅隔离与自迭代模式E60E61.md` §2.1-4）；STARTUP.md 同述（见 B 审计）。
2. **【中】packaged 路径 KERNEL_CONFIG_PATH 未同步 fixf**：`portSpectrum.ts:310` `ensureSelfIterationEnv` 仍置 `EUREKA_KERNEL_CONFIG_PATH=<base>/opencode.json`；而 fixf 后核实际读 `<base>/opencode-config/opencode/opencode.json`（`start_dev.py:486-488` 修复仅覆盖 start_dev 路径；幂等保护使 dev 路径无碍）。纯 packaged（仅 env 启动）路径将复现「核读不到 provider/agent ⇒ 回合必败」的 fixf 原症状。
3. **【低】旧路径遗物**：`.eureka-self-iteration\self-iteration-20000\opencode.json`（10-07 13:59，旧世代）仍在盘；现行核使用 `opencode-config\opencode\opencode.json`（19:18:28）。
4. **【低】runtime_ports.appVersion 语义**：offset/SI 实例（K5 `out-offset-N` 构建形态）为 `41.2.1`（electron 版本），dev-default 为 `1.9.13`——「记录点」字段为 electron 版本而非产品版本（既有形态，登记）。
5. **【例行】** checkpoint 桥口兜底在 sidecar 缺席时回退期望口并显式 WARN（`OpenCodeKernelManager.ts:69-77`）——不静默，合规。

## 2. 缺口清单

| # | 缺口 | 位置 | 严重度 | 影响 | 建议（不代改） |
|---|---|---|---|---|---|
| A-1 | `.anchors/` 未登记共享面（SI 与基线双桥同写） | `u0_http_bridge.py:2489` / `u0_governance_consumer.py:198` | 中低 | 同名锚点互覆；「完整两套」治理层不成立 | 二选一：① start_dev SI 分支注入 `EUREKA_BRIDGE_ANCHORS_DIR=<base>/anchors`；② 在 `shared_boundary` 显式登记 `.anchors` 为共享面（并列明语义） |
| A-2 | env-only 半隔离（flag 缺失时桥/核不隔离） | `start_dev.py:408-412` | 中 | 混合态实例（活体已发生一次） | start_dev 改判 `self_iteration = args.self_iteration or os.environ.get('EUREKA_SELF_ITERATION')=='1'`，或文档限定 env-only 仅适用 packaged 路径 |
| A-3 | packaged 路径 KERNEL_CONFIG_PATH 未对齐 fixf | `portSpectrum.ts:310` | 中 | packaged SI 回合必败复发 | 与 `start_dev.py:486-488` 对齐为 `<base>/opencode-config/opencode/opencode.json` |
| A-4 | 旧路径遗物文件 | `.eureka-self-iteration/.../opencode.json` | 低 | 混淆诊断 | 后续清理（本批不碰他人实例目录） |
| A-5 | appVersion 记录点语义（electron 版本） | K5 out-offset-N 形态 | 低 | 记录点可读性 | 登记；后续批次评估 |

## 3. 验证 / 复现命令

```powershell
# 端口族（SI 实例）
netstat -ano | Select-String "LISTENING" | Select-String ":(25173|29333|43333|24096|28770)\s"
# sidecar + 健康（SI 桥 → 核指向）
Get-Content "d:\eureka_agent\.eureka-self-iteration\self-iteration-20000\logs\bridge_instance.json" -Raw
(Invoke-WebRequest "http://127.0.0.1:28770/healthz" -UseBasicParsing).Content
# 锚点目录共享证据（SI 桥日志）
Select-String -Path "d:\eureka_agent\test_reports\start_dev_self-iteration-20000.log" -Pattern "治理消费者已接线" | Select-Object -Last 2
# 注入链缺口（应只见 u0 读方，无写方）
Get-ChildItem "d:\eureka_agent\modules","d:\eureka_agent\cherry-studio-v1.9\src" -Recurse -Include *.py,*.ts |
  Select-String "EUREKA_BRIDGE_ANCHORS_DIR"
# DB 分置
Get-Item "$env:USERPROFILE\.local\share\opencode\opencode-dev.db",
  "d:\eureka_agent\.eureka-self-iteration\self-iteration-20000\opencode-data\opencode\opencode-dev.db" |
  Select-Object FullName, Length
# env-only 混合态旁证
Select-String -Path "d:\eureka_agent\test_reports\start_dev_self-iteration-20000.log" -Pattern "19:06:30" 
```

## 4. 判定

- **A 检查判定：无阻断级问题。** 五面（渲染层/桥/核/共享边界/遗留）逐面核查 + 活体全链路实证：SI 端口、数据、账本、核 DB、桥→核指向全部与基线不相交；发现缺口均属「增强型」（A-1/A-2/A-3），不满足阻断条件（不破坏正确路径、无数据损坏、无跨实例互杀实证），建议列入 F21 处置清单。
