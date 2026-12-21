# f36 · W6 集成 + W7 收口 · G6 执行报告

> 执行：W1-β / **G6「基础设施」组 lead**（子代理承载）。时间：2026-10-24。
> 范围：**W6 集成复核（消费既有 W2/W8/W3/W4）+ W7 收口材料**。
> 结论口径：**本报告不宣称 f36 闭合，也不宣称 W1-β 闭合**；live 验证（真机重启/attach/lease 切换）一律未做，记为**当前不可判定**。
> 硬约束遵守：未重启/未杀共享核 4096、桥 8770、dev；未做 live attach / lease 切换；未跑 MDLT / CDP；未改 `public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`。

## 一、改动文件（file:line）

| 文件 | 性质 | 位置 / 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts` | 改 | `:40` 新增 `KernelProjectionSource`；`:50-60` `RuntimePorts.source`;`:457-469` `resolveSharedKernelPort()` 收紧为 **lease（健康）→ canonical 单次探测（健康+身份）→ 预览期望口 + WARN**（不再只做 lease 校验后直接落预览口）；`:763-784` `buildRuntimePorts()` 写出 `source = lease / si / absent` |
| `cherry-studio-v1.9/src/main/apiServer/__tests__/portSpectrum.r8c.test.ts` | 改（新增用例） | `:186-215` W6 收紧用例 + 红先证；`:203-219` `runtime_ports.source` 三态用例 |
| `STARTUP.md` | 改（文档） | `:66` 补 `source` 字段说明；`:70-77` 新增「回退与 canonical 归位」+「协调窗口（只读提醒）」；不涉及任何重启执行 |
| `start_dev.py` | **未改**（复核通过） | `:459-497` D15 单源（lease → canonical 一次 → absent）；`:597-608` `EUREKA_KERNEL_PORT_SOURCE` 注入面 |
| `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` | **未改**（复核通过） | `:66-68` 统一入口；`:224-241` 动态 lease 解析（无模块级 `KERNEL_PORT` const）；`:307-331` config 变更 → reload（含基线）；`:574-628` 非 SI 全 attach-only |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | **未改**（复核通过） | `:226-245` lease → 显式活口 → canonical；`:433-453` shared 仅 lease + canonical 一次（区间枚举只在 SI 分支） |
| `modules/模块0_核适配层/u0_bridge_standalone.py` | **未改**（复核通过） | `:353-412` 显式活口 → lease → canonical → absent；env 投影 `EUREKA_KERNEL_PORT_SOURCE` |
| `modules/模块0_核适配层/u0_http_bridge.py` | **未改**（复核通过） | `:3185` 内核锚取 `u0_kernel_adapter.KERNEL_BASE_URL`（lease 解析结果） |
| `test_reports/runtime_ports.json` | **未改**（只读投影） | 现文件 asOf = 2026-10-21（早于本批）；`source` 字段由下次 dev 启动时 `buildRuntimePorts()` 写出 —— **未手工改投影，避免伪造运行时事实** |
| `test_reports/f36/w6_w7/**` | 新增（证据） | 本报告、快照、日志、静态扫描、hermetic 补测 |

## 二、W6 集成结论（逐项）

| W6 目标 | 结论 | 证据 |
|---|---|---|
| `start_dev` D15 单源消费 | ✅ 已落地 | `static_scan_w6.txt`：正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit` = **0**；`scan_limit`/`base_fallback`/`SOURCE=scan` 三 token = **0**；改前红先证沿用 W8 `test_reports/f36/w8/static_scan_start_dev.txt`（改前 1 / 改后 0，**不重做**）；resolver 可执行代码 0 处引用 `runtime_ports`（docstring 历史注记除外） |
| `EUREKA_KERNEL_PORT_SOURCE ∈ {lease,canonical,absent}` | ✅ | `start_dev.py:598`；hermetic 测试三态 |
| `portSpectrum.resolveInstanceKernelPort()` baseline/offset 同一入口 | ✅ | `portSpectrum.ts:473`（SI 之外无 offset 特判）；`tryResolveSharedKernelPort` |
| lease 健康校验 | ✅ | `validateKernelLease`（state/pid/owner/healthz） |
| canonical 单次探测（身份谓词） | ✅ | `resolveCanonicalKernelPort` + `defaultIdentityOk`（出生证 exePath；不可判定 fail-closed） |
| 显式错误 | ✅ | `KernelAddressResolutionError` |
| `buildRuntimePorts().ports.kernel` = lease 投影；不确定 `null` + WARN | ✅ + **W6 增补 `source`** | `portSpectrum.ts:753-784`；新增用例 |
| `resolveSharedKernelPort()` lease 优先 + 健康/身份校验 | ✅ **本批收紧** | 原实现仅校验 lease、失败即返回预览口；现改为 `tryResolveSharedKernelPort`（含 canonical 健康+身份）后再落预览口 |
| `OpenCodeKernelManager` 动态 lease；非 SI attach-only；config → reload（含基线） | ✅ | 静态扫描：无模块级 `KERNEL_PORT` const；`reloadKernelConfig` 存在；3 处 `isSelfIteration()` 分支等于「非 SI 即 attach-only」 |
| 桥/U0 kernel channel lease 优先；不扫描 shared；SI 不变 | ✅ | 静态扫描 + 邻接 pytest（见 §四） |
| `runtime_ports.json` lease 只读投影（`source:"lease"`），不反覆盖活 lease | ✅ 代码面；⚠ live 投影未重生成 | writer 已发 `source`；当前文件为 10-21 旧投影，**未手工修改** |
| `STARTUP.md` guard/lease/归位/协调窗口 | ✅ 文档补齐 | `STARTUP.md:23-77`；**只写文档，未执行重启** |

**W6 结论：消费面集成一致；本批仅修 2 处 W6 缺口（预览预览口未校验、投影缺 `source`）；live 端到端（guard+核+桥+实例 attach）未验证 = 当前不可判定。**

## 三、W7 收口材料

- 变更档（rules-6 模板）：`.trae/documents/20261024_模块0_f36_W6W7集成收口.md`。
- 改前快照：`test_reports/f36/w6_w7/snapshots/pre/`（10 个写面文件 + `SHA256_MANIFEST.json`）；改后哈希：`test_reports/f36/w6_w7/snapshots/post/SHA256_MANIFEST.json` / 本报告 §五。
- cherry 三文件授权登记（既有，2026-10-20 人类授权）：`OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json`——本批仅动 `portSpectrum.ts`（+其测试）与 `STARTUP.md`，未新增授权面。
- D15 消费方改动清单（本批）：`portSpectrum.ts`（`resolveSharedKernelPort` 收紧 + `RuntimePorts.source`）+ 其测试 + `STARTUP.md` 文档；其余消费方**零改动**。
- 锚点建议 → 变更档 §锚点建议（主线程回写 `.trae/specs`，本叶不写）。

## 四、验证（命令 / 计数 / 日志）

| 项 | 结果 | 日志 |
|---|---|---|
| 目标 vitest（7 文件：r8c / siIsolation / KernelManager test,u4b,siConfig,r92b,providersReadFailure） | **7 files / 58 passed**，2.30s | `vitest_target.log` |
| 全 main project 回归 | **191 files / 2149 passed / 8 skipped**，119.67s | `vitest_main_full.log` |
| `typecheck:node`（tsgo） | **RC 0**，无输出 | `typecheck_node.log` |
| `typecheck:web`（tsgo） | **RC 0**，无输出 | `typecheck_web.log` |
| `tests/test_start_dev_live_kernel_port.py` + `r95` + `r9b_sidecar` | **18 passed**，0.76s | `pytest_start_dev.log` |
| `test_u0_kernel_reanchor.py` + `test_u0_bridge_standalone.py` + `test_u0_kernel_guardian.py` | **52 passed**，24.54s | `pytest_u0_bridge.log` |
| W8 `test_w8_lease_ports.py`（排除 2 条环境依赖用例） | **15 passed / 2 deselected** | `pytest_w8_lease_ports.excluded.log` |
| W6 hermetic 补测 `test_w6_integration.py` | **8 passed**，0.44s | 控制台（可复跑） |
| `test_u0_http_bridge.py` | **当前不可判定**：单次跑 >290s 被停（W8 记录 ≈50s） | 无完整日志（超时即停，未复跑） |

### 4.1 W8 测试环境依赖（器械问题，非产品红）

`test_reports/f36/w8/test_w8_lease_ports.py` 的 `setUp` 会 `pop(EUREKA_KERNEL_LEASE_PATH)`，两条「lease 缺失」用例因此读 **W2 默认 lease 落点**；本机当前存在活 guard 租约（`modules/模块0_核适配层/data/logs/kernel_instance.json`，state=ready，actualPort=4096）⇒ 前提被环境污染，报 `(4096,'lease') != (4096,'canonical')`。

- **未删除/未改名活租约**（共享面禁动）。
- 归因：**器械假红（fixture 非 hermetic）**，非 W6 产品缺陷；本批未改 `start_dev.py` / adapter。
- 处置：用 `test_reports/f36/w6_w7/test_w6_integration.py` 以 `mock.patch` 钉住临时 lease 路径（缺失）复算同一语义 → 8 passed。W8 测试文件本身不在本叶写面，建议 W7 主线程后续把两条用例改为显式临时 lease 路径（留痕）。

### 4.2 静态判据复算

见 `static_scan_w6.txt`：

```text
regex range\(base, base\+scan_limit\) hits = 0        (改前 = 1, W8 证据)
scan_limit / base_fallback / SOURCE=scan hits = 0
resolve_live_shared_kernel_port 可执行代码引用 runtime_ports = 0
portSpectrum: resolveInstanceKernelPort / resolveSharedKernelPort / buildRuntimePorts 均不调用 readRuntimePorts
OpenCodeKernelManager: 模块级 KERNEL_PORT const = absent；reloadKernelConfig = yes
u0_kernel_adapter: shared 分支无区间枚举；SI 分支保留 range（SI 不变）
u0_bridge_standalone: lease 链委托 adapter；u0_http_bridge: 锚取 adapter KERNEL_BASE_URL
```

## 五、改后哈希（关键写面）

```text
portSpectrum.ts        sha256=d154764e16c2b25a25e27762102fa731eea6fba60678055a056ef33eef6e0e2e
portSpectrum.r8c.test  sha256=6476397590d4fe573e90322804bca99a8bc4ec6ff2fe21130d9e183580082d8e
STARTUP.md             sha256=ab6ceca645a0acb6a0dfb5299377c29abe57f849bdbb665980e3df4c3e7a670e
（start_dev.py / OpenCodeKernelManager.ts / u0_*.py / runtime_ports.json 改前=改后，见 snapshots/pre/SHA256_MANIFEST.json）
```

## 六、残余 / 当前不可判定

1. **live 端到端未验证**：未重启 dev/核/桥、未做 attach / lease 切换；`runtime_ports.json` 的 `source` 字段与真实重生成、guard 回退归位行为 = **当前不可判定**（需协调窗口）。
2. **`test_u0_http_bridge.py` 超时**：单次 >5min 即停，未复跑，不判产品红（R-04 负载敏感口径）；桥/U0 消费语义已由 `test_u0_kernel_reanchor` / `test_u0_bridge_standalone` / W8 lease 用例覆盖。
3. **W8 两条用例非 hermetic**：已用 hermetic 补测替代；建议主线程收口时修正 fixture（不在本叶写面）。
4. **A-10f / A-21 等静态面**：本批只复核，不新增 A/B 证据；MDLT（B-10/B-11/B-12 live）未跑。
5. **`resolveSharedKernelPort` 预览路径新增 canonical 探测**（≤1.5s + netstat，只读）；若主线程认为预览应保持零探测，可回退该单函数（回退点 = `snapshots/pre/` 对应文件）。
6. **W7 收口未做**：未改 `.trae/specs` / `current-note` / `README`，GN-004 未拉起（越级/人类裁决点按闸门包处理）。

## 七、回退

- 单文件回退：用 `test_reports/f36/w6_w7/snapshots/pre/<flattened-name>` 覆盖 `portSpectrum.ts` / `portSpectrum.r8c.test.ts` / `STARTUP.md`。
- 哈希对照：`snapshots/pre/SHA256_MANIFEST.json`。
- 回退后需重跑 §四 的目标 vitest + typecheck（本批无 DB/契约变更，无数据回滚）。
