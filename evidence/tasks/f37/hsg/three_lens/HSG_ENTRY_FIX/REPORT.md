# HsgEntry 默认入口修复 · 报告（HSG_ENTRY_FIX）

> 角色：HsgEntry 空页修复叶。**不宣称全局闭合 / 人类签收；不代签。**
> 冻结语义未改：静态默认三镜 135（global 135 / unclosed 19 / archive 116；rings 30/18/1；
> archive band 86）；live `?source=prokaryon` 空态语义保留（显式 badge，不伪装成有数据）；
> 无 active / current / fixed；未改三镜、root、snapshot、serve.py 数据语义。

## 1. 根因与修复

- 根因：`HsgEntry` 的 iframe `REAL_PAGE_URL` 固定为
  `http://127.0.0.1:8779/?source=prokaryon`（live 诊断通道）。当前桥返回
  `confirmed_empty: true` / `anchors: []`，页面按语义显示空态 → 点开即空。
- 修复：默认改为 `http://127.0.0.1:8779/`（静态页，v3 135）。live 通道保留，只能手动
  加 `?source=prokaryon` 做显式诊断。
- 未改：`serve.py`、`ui/src/**`、`ui/data/**`、三镜语义、public/、cherry 主壳。

## 2. 改动文件

| 文件 | 改动 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgEntry.tsx` | `REAL_PAGE_URL` → `http://127.0.0.1:8779/`；头部注释改为「默认静态 135，live 手动诊断」 |
| `.../ui/react/src/__tests__/dom.ui.test.tsx` | pinned `REAL_PAGE` → `8779/` |
| `.../ui/react/src/__tests__/dist.smoke.test.tsx` | pinned `REAL_PAGE` → `8779/` |
| `.../ui/react/src/__tests__/redfirst.h13a.test.tsx` | `entry_iframe_targets_8779`：RED = 旧 live URL（必红），GREEN = 新静态 URL |
| `.../ui/react/src/__tests__/selfcheck.h13a.test.tsx` | 已断言 `8779/`（无改动） |
| `.../ui/dist/**` | 用现有 vite 构建链重建（非手改） |

## 3. 构建

- 入口：`ui/package.json` → `vite build`；`ui/react/src` 是真实源码入口，
  cherry 经 alias 消费 `ui/dist/index.js`（`electron.vite.config.ts` / `vitest.config.ts` /
  `tsconfig.web.json`）。
- 命令：Python subprocess 调 `node.exe` → `node_modules/vite/bin/vite.js build`（cwd = `.../ui`），
  rc=0（F40 run `20261121T085338Z_448` case `build` PASS，5.242s）。
- 产物：`ui/dist/index.js`，**673522 B**，SHA256
  `3c467125f1e33cdd00c33acc1114306e11652154e5e3d308412be3c42cfb1d9d`。
- 产物断言：旧串 `8779/?source=prokaryon` **不存在**；`"http://127.0.0.1:8779/"` 存在；
  `data-hsg-frame` / `data-hsg-close` 存在（证据：`evidence/build.json` + 本报告复核）。

## 4. 测试（全部经 F40 适配器）

| 通道/用例 | run_id | 结果 |
|---|---|---|
| build | `20261121T085338Z_448` | PASS 1/1（5.242s） |
| typecheck（`tsc --noEmit`） | `20261121T085338Z_448` | PASS 1/1（3.688s） |
| vitest（5 files / 40 tests，`--no-file-parallelism`） | `20261121T085236Z_21552` | PASS 1/1（11.528s；child RSS max 389.59MB） |
| Playwright 8779 探针 | `20261121T085100Z_40432` | PASS 1/1（3.715s；checks 19/19，red-first 2/2） |

- vitest 覆盖：`dom.ui`（24）、`dist.smoke`（1，消费真实 dist）、`redfirst.h13a`（两跑）、
  `selfcheck.h13a`、`pure.logic`；合计 **40/40 passed**，5/5 files passed。
- 说明：首次整包 vitest 在适配器下 child RSS 峰值 999MB → 被 1024MB 门判
  `BLOCKED(resource_rss_high)`；改为 `--no-file-parallelism` 后峰值 389.59MB、PASS。
  该调整只降测试并发，不改产品行为。
- 资源波动记录（如实保留）：`evidence/f40_checks_20261121/` 与
  `evidence/f40_checks_final_20261121/` 中个别 case 因瞬时 `avail < 6144MB` 判 `BLOCKED`；
  最终有效证据为上方三次全 PASS 的 run。

## 5. 默认 135 证据（`http://127.0.0.1:8779/`）

页面真实 DOM（headless Chromium，现有 8779，未启新服务）：

| 项 | 值 |
|---|---|
| `#app[data-load-state]` | ready |
| `#expandedLayer .claim` | **135** |
| `data-lens-global` | **135** |
| `data-lens-unclosed` | **19** |
| `data-lens-archive` | **116** |
| rings closed/open/unknown | **30 / 18 / 1** |
| `data-archive-band` | **86** |
| forbidden lens（active/current/fixed） | `[]` |
| live badge | hidden（静态模式正常） |
| `/api/summary` | claims 135 / global 135 / unclosed 19 / archive 116 / rings 30·18·1 / band 86 |

截图：`shots/entry_default_static_135.png`。

## 6. live 空态保留证据（`?source=prokaryon`）

仅用于显式诊断；未被伪装成有数据：

| 项 | 值 |
|---|---|
| `#expandedLayer .claim` | **0** |
| `data-source-mode` | `prokaryon` |
| `#sourceBadge` | 可见，文本 `生产 snapshot 确认空（0） · as-of 11-21 16:51` |
| `#emptyFamily` | 可见，文本含 `生产 snapshot 确认空（0）` |
| forbidden lens | `[]` |

截图：`shots/entry_live_empty.png`。

## 7. 红先证（旧 URL 红 / 新 URL 绿）

- 单测：`redfirst.h13a.test.tsx` → `entry_iframe_targets_8779`
  RED 断言旧 `?source=prokaryon`（当前实现下抛 `AssertionError`）；
  GREEN 断言 `http://127.0.0.1:8779/`。两跑成立（红先证 harness 全绿）。
- 活测探针：
  - `RF1.old_live_url_empty_is_red`：RED AssertionError ——
    `old live URL yields 0 claims, not 135`；
  - `RF2.new_static_url_135_green`：GREEN passed。
- 器械自检：两次真实导航 `timeOrigin` 不同；静态 DOM 命中 135；无 page error。

## 8. 残余 / 未闭合

1. `8779` 仍是硬依赖（不常驻则入口白屏）；本轮未启/未停任何 server、未碰核与桥。
2. live 空态是当前桥的真实状态，本轮**保留**；若希望入口默认展示 live 数据，需另行修
   bridge 数据面，不能在本层伪装。
3. 静态页「生产 snapshot 为只读；不触发静态重建」是 refresh 正常提示，非空页根因，未改。
4. H13a 的既有测试仍写固定证据路径（`test_reports/f37/hsg/h13/a/*.json|html`），
   本轮运行按测试设计覆盖更新；不改其历史语义。
5. 未验证 Electron 打包态、跨机、离线；未做人类签收。
6. 未修改 `current-note.md`、f37 四锚、H14 文档、`public/`。
7. `evidence/f40_probe_20261121/` 是一次审批门 `BLOCKED` 尝试（whole 300s > 120s 未带
   `--approved-overrun`），未进入被测路径；有效探针证据为 `f40_probe_20261121b/`。

## 9. 证据路径

- 探针与结果：`probe_hsg_entry_8779.py`、`probe_result.json`、`shots/*.png`
- 构建/测试脚本：`run_hsg_entry_checks.py`
- F40 证据：
  - `evidence/f40_build_typecheck_20261121/**`
  - `evidence/f40_vitest_20261121/**`
  - `evidence/f40_probe_20261121b/**`
  - （资源波动留档：`evidence/f40_checks_20261121/**`、`evidence/f40_checks_final_20261121/**`）
