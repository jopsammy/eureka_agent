# F21 R8-4 证据包 —— IDE 添加 root 可达性修复（ide-root）

- **批**：F21 R8-4（人类 2026-10-07 活测反馈：「ide内明显不能添加其他的root；这导致我也无法实际试用」）
- **变更档**：`.trae/documents/20261007_模块8_IDE添加root可达性修复.md`（模块8-20261007-01）
- **纪律**：零重启 / 零 spawn（环境已下线；活体验证归统一演示批）；与 R8-1/2/3 零文件交叠
- **时间**：2026-10-07 02:45–03:30

## 根因证据（人类实例实测，可复算）

**核心缺陷**：`IdePanel.handleAddRoot`（改前 :372-382）以 `watchRoots` 为硬闸门（成功才 addRoot）；
人类试用实例 dev-100 的 watcher 宿主 fork 入口缺失（F21 K5 多开 out-offset-100 构建 →
`app.getAppPath()` 漂移 → `hostLifecycle.resolveHostEntryPath` dev 形态解析到不存在的
`out-offset-100/modules/模块9_IDE监视宿主/dist/host/watcherHost.js`）→ `watchRoots` IPC 全败 →
**人类三次尝试添加 root 全部失败**（通用文案「root 不可用（路径不存在或不可枚举）」误导）。

复算命令：

```powershell
# ① 人类三次添加尝试的失败（watch-roots handler 报错）
Select-String -Path "d:\eureka_agent\test_reports\start_dev_dev-100.log" -Pattern "handler for 'ide-panel:watch-roots'" | Select-Object -First 6

# ② 同实例 listTree 却降级为可读（E48）——不对称缺陷直接证据
Select-String -Path "d:\eureka_agent\test_reports\instances\dev-100\userData\logs\app.2026-10-07.log" -Pattern "listTree degraded" | Select-Object -First 6

# ③ 宿主侧解析缺陷位置（fork 入口解析 = dev 形态 join(appPath,'..','modules',...)）
#    证据：cherry-studio-v1.9/src/main/services/idepanel/watcher/client/hostLifecycle.ts:95-96
```

## 通道 A 证据清单

| 文件 | 内容 | 数字/判定 |
|---|---|---|
| `baseline_module8_full.txt` | 改前全量基线（PowerShell Tee 原始，已转 UTF-8；中文测试名有控制台编码噪，**计数为准**） | 24 文件 / 202 全绿 |
| `red_prefix_run.txt` | 新套件 `r8AddRootAvailability.test.tsx` 对**改前**实现跑红（红先证 RED） | **8 failed / 2 passed** |
| `green_ta.txt` | 新套件对**改后**实现跑绿（GREEN） | **10/10 passed** |
| `red_counterfactual.txt` | 反事实红先证（临时文件 `r8cfTmp.test.tsx`，跑完即删）：故意倒置断言必须 AssertionError | **3 failed（全 AssertionError）** |
| `regression_module8_full.txt` | 改后 module8 全量回归 | **25 文件 / 212 全绿**（基线 +1 文件 +10 用例） |
| `typecheck_module8.txt` | `tsc --noEmit`（module8） | exit 0 |
| `cherry_idepanelbatch3.txt` | cherry 消费方单文件（renderer-browser/chromium）：E14 add-root 用例 | **12/13**——E14 ✅；唯一红 = E6 terminal（**改前 02:23 同败已登记在飞支线**，零新增红） |
| `dist_build.txt` | module8 dist 重建（供演示批消费） | exit 0；index.js 486.65 kB；25 件 |
| `dist_sha256_r8_4.json` | dist 25 件 SHA256 | index.js = `3d786cf5…92602d1a` |

## 复算命令（通道 A）

```powershell
# 新套件（单文件）
python "d:\eureka_agent\modules\模块8_IDE协同面\run_tests.py" run src/__tests__/r8AddRootAvailability.test.tsx

# 全量回归
python "d:\eureka_agent\modules\模块8_IDE协同面\run_tests.py" run
# （须从模块8 目录运行；run_tests.py 内 realpath 盘符护栏）
```

> 注：RED/GREEN 原文含 jsdom 噪声（`Not implemented: window.getComputedStyle(elt, pseudoElt)`——
> antd Modal 打开时 rc-util measureScrollbarSize 触发，虚拟控制台告警，不影响用例判定；
> 既有模块8 套件无 Modal 打开用例故此前不出现）。断言判定以 `Test Files / Tests` 计数为准。

## 新锚（统一演示批用）

- `ide-panel-tree-header`（树区头部容器）· `ide-panel-add-root`（入口，有 root=头部 / 空态=CTA）
- `ide-panel-add-root-browse`（浏览…）· `ide-panel-add-root-error`（内联错误）
- `ide-panel-tree-degraded`（E48 降级条——watch 不可用时可见）

## 未闭合（登记）

1. 通道 B 活体（添加 root → 树可见 → 可移除）= 统一演示批；
2. cherry `hostLifecycle` dev 形态入口解析缺陷（影响所有 offset 实例 watcher 面）→ 建议另案；
3. i18n 缺键（treeDegraded 等）→ 待批量 i18n 同步（需 12 locale 文件全键一致）；
4. cherry E6 terminal 单红（改前既有，在飞支线）。
