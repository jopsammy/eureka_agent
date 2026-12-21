# f29 WP1 · 通道 B（MDLT）第二轮 · 八环结果

> 时间：2026-11-02 20:12–20:27 · 执行者：S5 W1 P 车道 f29 WP1（受 GL-S5-W1-PLAN 委派）
> 设备：offset 21（vite 5194 / cdp 9354 / api 23354）· 单实例 · 无窗旗标
> **结论：WP1 通道 B = GREEN（八环中 1–6、8 PASS；7 = `当前不可判定`，按委派书允许口径）。本报告不宣称 f29 闭合。**

## 一、实现（写面内）

| 文件 | 变更 | SHA256 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/settings/SettingsPage.tsx` | 仅三处：`Sparkles` 导入 / `EurekaConfigSettings` 导入 / eureka 菜单项 + `<Route path="eureka">` | `42B0464F5D18D78DB500BF6090F4338373A640B2972CFE0DEF5F0591F4275CA3` |
| `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx`（新） | 工程根输入（localStorage `eureka.probe.root` 持久化，默认空）+ 说明 + 非空时渲染 `EurekaProbeButton` | `193415A4E2B468ECDEDF34C2490BD7A7543244958238821282156A4160700A7F` |

- 无 i18n key 新增；无第三方依赖新增；未写 `Sidebar.tsx` / `AgentNavbar.tsx` / alias / `public/` / `opencode/` / `modules/` / `AGENTS.md` / `.trae/rules/` / `.eureka/**`。
- s0401 判定：`s0401_gate_wp1b.md`（ALLOWED）。

## 二、环境与资源门

| 项 | 值 | 证据 |
|---|---|---|
| offset | 21 | `dev21_prelease.json` / `runtime_ports_dev-21.json` |
| 领用前三口 bind（127.0.0.1 + 0.0.0.0） | 5194 / 9354 / 23354 全 `OK` | `dev21_prelease.json` |
| 启动前空闲内存 | 10766 MB（≥ 2960 MB 门） | `dev21_prelease.json` |
| launcher PID | 18916（无窗 `creationflags=0x08000000`） | `start_dev21.py` / `dev21_launcher.pid` |
| vite owner | 21276 | `ring1_machinery.json` |
| cdp / api owner | 2820 / 2820（Electron 主进程） | `ring1_machinery.json` |
| 共享核 4096 | 34132（前后不变） | `ring1_machinery.json` + `dev21_cleanup.json` |
| 共享桥 8770 | 12320（前后不变） | 同上 |

## 三、八环逐环结果

| 环 | 判据 | 结果 | 三值 | 证据 |
|---|---|---|---|---|
| 1 | 器械自检：CDP 9354 + 端口 owner 双栈去重 + reload 时 timeOrigin/nav_type | PASS | **已闭合** | `ring1_machinery.json` |
| 2 | 导航 `#/settings/eureka` → `[data-eureka-probe-trigger]` 命中 > 0 | PASS（命中 1） | **已闭合** | `ring2_nav.json` |
| 3 | root=`D:\eureka_agent` → 点 trigger → `probing`→`ready`；`data-exists="true"` 与磁盘一致 | PASS（states `idle→probing→ready`） | **已闭合** | `ring3_probe.json` |
| 4 | 六对标物 `[data-eureka-pair-<key>]` 与磁盘逐项一致 | PASS（六项全 true、六项全一致） | **已闭合** | `ring4_pairs.json` |
| 5 | 临时空目录批准 init → 8 目录 + `.gitkeep` 落盘 | PASS（`initialized=8`；8/8 dir + 8/8 `.gitkeep`） | **已闭合** | `ring5_init.json` |
| 6 | 另一临时空目录拒绝 → 前后目录清单不变 + declined 标记 | PASS（delta=[]；无 `.eureka`） | **已闭合** | `ring6_decline.json` |
| 7 | degraded 负例：不可读路径 → `data-degraded` 非空且无 init 请示 | 降级行为 PASS；**EACCES 确认不可判定** | **当前不可判定** | `ring7_degraded.json` |
| 8 | 红先证：每条新增判据反事实 AssertionError + 正向两跑 | PASS（18/18 RED=`AssertionError`；18/18 GREEN=PASS） | **已闭合** | `ring8_redgreen.json` |

汇总：`mdlt_summary.json`（`wp1_channel_b = GREEN`，`not_green_rings = []`）。

### 3.1 环 2 说明（设计口径）

- 空 root 时按实现约定**不渲染**探测按钮（`trigger_count_with_empty_root = 0`），但设置路由与输入框可挂载（已记录）。
- 用户配置 root（localStorage `eureka.probe.root = D:\eureka_agent`）后重入路由，`trigger_count = 1`，满足「导航 → trigger 命中 > 0」。

### 3.2 环 5 落盘清单（临时根）

`test_reports/instances/probe-case-202636/.eureka/`：`config`、`schema`、`interface_stub`、`config_template`、`pre_generated_mock`、`global_mock`、`dependencies`、`test_cases` 共 8 目录，各含 `.gitkeep`（共 17 项）。**未使用工程根，未触碰仓库 `.eureka`**。

### 3.3 环 7 口径（诚实边界）

- 用不可达根 `test_reports/instances/probe-degraded-202636-nonexistent` 触发：`state=degraded`、`data-degraded=permission`、无 init 请示面板（`no_confirm_panel=true`），证明 fail-closed 分支生效。
- renderer 通道 `window.api.file.get` 先走 `existsSync`，EACCES 会被坍缩为 `false/ENOENT`；在不改 ACL 的前提下本机无法稳定制造「可区分且进入 throw 分支」的 EACCES。故 **EACCES 确认 = 当前不可判定**（委派书 §3 环 7 允许口径）。

## 四、器械自检（观测动作确实发生）

| 自检项 | 证据 |
|---|---|
| 连本实例 CDP | `http://127.0.0.1:9354/json` → page `http://127.0.0.1:5194/#/settings/eureka` |
| 端口 owner 双栈去重 | `ring1_machinery.json.owners`：vite 5194=[21276] / cdp 9354=[2820] / api 23354=[2820] / 核 4096=[34132] / 桥 8770=[12320] |
| reload 观测 | 两轮 run 间 `timeOrigin` 由 `1793621813382.5` → `1793622387071.7`（Δ≈573.7s），`nav_type=reload`（`dom_inspect.json` + `ring1_machinery.json`）——Vite 依赖优化触发的整页 reload 被忠实记录，未当作产品红/绿 |
| DOM 命中非 0 | 环 2 trigger=1；环 3–6 的 `[data-eureka-probe-state]` / `[data-eureka-probe-result]` / 六对标物锚点均有命中 |
| 输入注入确实生效 | `set_input` 返回值与 React 受控输入一致，随后 trigger 重现、探测结果随 root 改变（环 3 vs 环 5/6/7） |
| 探针自身修改 | 无（未编辑任何产品文件于测试期间） |

## 五、红先证（环 8）

| 项 | 结果 |
|---|---|
| 判据数 | 18（R2 1 条 / R3 4 条 / R4 6 条 / R5 3 条 / R6 2 条 / R7 2 条） |
| RED（反事实，期望 `AssertionError`） | **18/18** |
| GREEN（正向，期望通过） | **18/18** |
| 恒真判据 | 无（`not_red=[]`、`not_green=[]`） |
| 证据 | `ring8_redgreen.json` |

## 六、静态闸（L0 片）

- `typecheck:web`（tsgo `--noEmit -p tsconfig.web.json --composite false`，cwd = cherry）：`RC=2`，总错误 2 条，均为他支线既有红（`R2C1DetailSafe.r2c1.test.tsx` 引用 `clusterIso` 未导出常量）。**本批两产品文件错误数 = 0**。日志：`typecheck_web_wp1b.log`。
- `oxlint`（4 文件：两产品文件 + 既有 probe 两文件）：**0 warnings / 0 errors**。

## 七、未闭合 / 限制

1. 环 7 的 EACCES 确认 = `当前不可判定`（原因见 §3.3）。
2. 测试期间观察到 Vite 依赖优化导致的整页 reload（timeOrigin 变化、`nav_type=reload`）；已用 `ensure_settings` 稳定化处理并在环 1 留证，未误判为产品红。
3. `.eureka/sessions.index.jsonl` mtime 于实例启动时变化（20:16:41），属 `start_dev` 运行期 backfill，非本 WP 写路径；仓库 `.eureka` 结构未变（15 目录，`specs`/`documents` 仍在）。
4. 本报告只代表 **WP1 通道 B**；f29 支线闭合仍以 FC0–FC10 全谱为准。

## 八、下一入口

- GL 合并锚点草稿：`wp1_anchor_update_draft.md`。
- 如需复跑：先确保 dev-21 在跑，然后 `python test_reports/f29/w1/mdlt_eight_rings.py`（单跑 < 5 min）。
