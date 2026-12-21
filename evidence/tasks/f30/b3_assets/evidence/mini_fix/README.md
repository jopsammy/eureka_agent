# f30 mini_fix — 托盘 tooltip + 资产命名补全（波 2 即时残留修复）

> **背景**：波 2 合并 dev 批发现两项可即修残留——① 托盘 tooltip 身份串（`TrayService.ts:55` 仍为 'Cherry Studio'）；② cherry 命名资产（`cherry-text-logo.svg`）。授权范围：C-B「托盘」身份面 + V5 身份全谱；B3 命名面补全 + `src/renderer/src/**` 品牌视觉写面。
> **状态（2026-10-18/19）**：**已修复**——改动 2 文件 + 1 重命名；静态断言红绿 + typecheck 全绿。**未做 dev 实机运行**（归合并 dev 批复测）。

---

## 一、改动（diff）

| # | 文件 | 改动 | 统计 |
|---|---|---|---|
| 1 | `src/main/services/TrayService.ts` | L55 `setToolTip('Cherry Studio')` → `setToolTip('Eureka Agent')`；**改动前通读全文**：无其他 cherry 串（菜单文案来自 locale 表，不在本文件） | ±1 行 |
| 2 | `src/renderer/src/pages/settings/MCPSettings/NpxSearch.tsx` | L3 import 路径 `cherry-text-logo.svg` → `eureka-text-logo.svg`（唯一消费方） | ±1 行 |
| 3 | `src/renderer/src/assets/images/cherry-text-logo.svg` → `eureka-text-logo.svg` | 文件重命名（**内容不变**——仍是 B3 置换的 Ember 版，sha256 `3B1C76511D65…` 不变） | rename |

diff 全文：`diff_summary.txt`。git 对账（只读参照）：两文件 = `M`、旧名 = `D`、新名 = `??`（untracked），无其它文件漂移。

## 二、快照（回退点）

`pre_change/`：`TrayService.ts` + `NpxSearch.tsx` 字节级副本 + `SNAPSHOT_MANIFEST.txt`（sha256：TrayService `59C998BDD2E1CD9F…` / NpxSearch `1FCB2386CBC33FC5…`）。还原 = 按 manifest 复制回原位 + 反向 rename。

## 三、静态断言（红先证两跑制，`assert_mini.py`）

- **RED 3/3 PASS**（对 `pre_change/` 快照跑 → 每项按预期抛 `AssertionError`）：① 快照 tray 检查必失败（旧 tooltip 命中）；② 快照 legacy 引用必被检出；③ 快照 import 未迁移必失败。⇒ 三条判据均**有区分力（非恒真）**。
- **GREEN ALL PASS**（实况）：
  - ① `TrayService.ts` 无 cherry 模式命中（`-i: cherry studio|cherrystudio|cherryhq|cherry-ai|kangfenmao`）且 tooltip == `'Eureka Agent'`；
  - ② 全仓（排除 node_modules/.git/out/dist 等）`cherry-text-logo` 引用 = **0**；`eureka-text-logo` 引用 = 1（`NpxSearch.tsx:3`）；
  - ③ `eureka-text-logo.svg` 存在、旧名不存在、import 指向新名。
- 证据：`red_run.txt` / `green_run.txt`。

## 四、typecheck（tsgo，经 Python subprocess 调 node；无窗旗标；单步 ≤240s）

| 配置 | 结果 | 耗时 | 输出 |
|---|---|---|---|
| `tsconfig.node.json`（TrayService 所属） | **PASS**（exit 0） | 2.2s | `typecheck_node.txt` |
| `tsconfig.web.json`（NpxSearch 所属） | **PASS**（exit 0） | 3.2s | `typecheck_web.txt` |

复算：`python run_typecheck.py`。

## 五、对 B3 置换面的补充说明

- 本批属 **B3 命名面补全**：B3 主批按最小改动口径保留了原文件名；本批按身份全谱补齐命名（rename + 唯一消费方 import 同步）。**资产内容 zero-change**（Ember 版原样，sha256 不变），B3 的 `hash_map.json` 对该文件记录的新 hash 继续有效。
- **托盘面**：tooltip 属主进程身份串（B1/D3 谱系遗漏残点），本批补齐；托盘图标资产面（B3 已置换）不受影响。`TrayService.ts` 其余逻辑（图标选择 `:31`、template 处理 `:39`）未触碰。
- **波 2 观测项继续有效**（托盘实机截图 / dev 加载路径复核）——dev 实测时同时覆盖本批两处：托盘 tooltip 显示、NpxSearch 空态图片加载（新文件名路径）。

## 六、未闭合项

| # | 项 | 说明 |
|---|---|---|
| 1 | dev 实机复测 | tooltip 显示与 NpxSearch 空态（新文件名）的实机验证归合并 dev 批（本批仅静态断言 + typecheck） |
| 2 | — | 写面 = 2 文件 + 1 重命名 + `b3_assets/**`；未触其它；git 只读（未提交） |

复算命令：

```powershell
cd D:\eureka_agent\test_reports\f30\b3_assets\evidence\mini_fix
python assert_mini.py --mode red
python assert_mini.py --mode green
python run_typecheck.py
```
