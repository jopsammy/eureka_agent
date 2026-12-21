# f13 T9-A.4 修复报告：E2 结构因 b「懒加载零自愈」—— lazyWithReload 一次性自动 reload

> 日期：2026-09-26 · 执行：T9-A.4 修复 subagent（parallel-sub-agent）· 纪律：popper-sword-coding 六步骨架，I7 器械自检 / I8 先红后绿。
> 证据根：`d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A\`（下称 `EV`）。

## 〇、结论速览

| 项 | 结果 |
|----|------|
| 修复 | `lazyWithReload` 新工具 + Router.tsx 12 个懒加载点全量接入（最小改动） |
| 红→绿单测 | RED（改前 EXIT=1，模块缺失+裸 lazy 契约失败）→ GREEN（改后 7/7 passed，EXIT=0） |
| MDLT（真实 dev 5173/CDP 9333） | **overall_pass=true**：场景一自愈闭环全环 PASS；场景二二次失败落可读错误面全环 PASS |
| 通道 A（renderer vitest 全量） | **零劣化**：失败文件集 146==146 完全重合，新增 1 文件/7 测试全过 |
| 未闭合项 | 见 §六（rules-6 正式登记位受白名单限制待主线程转置；GN-004 待主线程拉起） |

## 一、改动清单（diff 摘要）

1. **新建** `cherry-studio-v1.9/src/renderer/src/utils/lazyWithReload.ts`（94 行）：
   - `createReloadableFactory(factory, key, reload?)`：失败且 `sessionStorage['lazy-reload:<key>']` 未置 → 置标记 + `window.location.reload()` + factory promise 保持 pending（等页面卸载，避免 ErrorBoundary 闪现）；标记已在 → 抛可读错误 `页面「<key>」加载失败：已自动刷新一次仍未恢复（<原始原因>）。请检查网络连接，或重启应用后再试。`（挂 `cause`）；成功 → 清标记。sessionStorage 不可用时静默降级为直接抛错。
   - `lazyWithReload(factory, key)` = `lazy(createReloadableFactory(...))`。
2. **改** `cherry-studio-v1.9/src/renderer/src/Router.tsx`：12 个懒加载点（CodeTools/Files/Knowledge/Launchpad/MinApp/MinApps/Notes/OpenClaw/Paintings/Settings/AssistantPresets/Translate）`lazy` → `lazyWithReload`（key 与路由一一对应）；移除未用 `lazy` 导入；加 F13 注释行。其余逻辑零改动。
3. **新建** `cherry-studio-v1.9/src/renderer/src/utils/__tests__/lazyWithReload.test.ts`：6 行为用例 + 1 Router 源码契约用例。

无新 npm 依赖；白名单外零写入。

## 二、红绿链（I8）

- **红侧**：`EV\a4_red_vitest.txt`（改前，EXIT=1）——`Failed to resolve import "../lazyWithReload"` 收集期 FAIL；红归因锚三件套 `EV\a4_red_anchor.md`（缺陷栈指向 Router.tsx:22-33 裸 lazy×12；含归因二次验证与复算命令）。
- **绿侧**：`EV\a4_green_vitest.txt`（改后，EXIT=0）——7/7 passed：
  首次失败→恰好一次 reload+置标记+pending；二次失败→不再 reload+可读错误；防死循环（两次失败 reload 总数=1）；成功清标记；路由标记隔离；Router 契约（裸 lazy=0、lazyWithReload=12）。
- 窗口常量标定：测试不含拍脑袋超时（pending 反向断言用 20ms 宏任务底噪×10，注释内标定）；MDLT 窗口标定见案卷 §3。

## 三、MDLT 逐环结果（案卷 `EV\a4_mdlt_case.md`，结果 `EV\a4_mdlt_result.json`）

器械自检（I7）：CDP eval 通路 ✓、Fetch 域启用 ✓、dev 伺服源码已含 lazyWithReload（HMR 生效）✓。
注入方式：CDP Fetch 域拦截 `*/src/pages/settings/SettingsPage.tsx` → `failRequest(Failed)`（场景一 fail-once / 场景二 fail-always），驱动 `location.hash='#/settings'`（等价点击「设置」）。

### 场景一 s1_selfheal（pass=true，13.6s）

| 环 | 判据 | 实测 |
|----|------|------|
| R1 | 失败注入发生 | failRequest(SettingsPage.tsx) ×1 ✓ |
| R2a | reload commit 后标记='1' | ✓ |
| R2b | 恰好一次整页 reload | frameNavigated=1（失败后 45ms 触发）✓ |
| R3a | 恢复渲染（设置页特征锚点、无错误面） | ✓（reload 后 5.6s continueRequest 重试成功） |
| R3b | 成功后标记清除 | ✓ |

### 场景二 s2_failclosed（pass=true，20.6s）

| 环 | 判据 | 实测 |
|----|------|------|
| R1 | 两次尝试均被注入失败 | fail_count=2（reload 前 + reload 后重试，实证重试真实发生而非缓存 reject）✓ |
| R2 | 不循环 | 12s 静默窗内 frameNavigated 保持=1 ✓ |
| R3 | 可读错误面 | ErrorBoundary Alert 实测文案：「页面『settings』加载失败：已自动刷新一次仍未恢复（Failed to fetch dynamically imported module: http://127.0.0.1:5173/src/pages/settings/SettingsPage.tsx）。请检查网…」✓ |
| — | 标记保持='1' | ✓ |

执行后已清理（Fetch.disable、清标记、回 `#/`）。

## 四、通道 A 对账（过饱和机械化）

`test_reports\f13_t9a4_channelA_baseline.txt`（改前）vs `f13_t9a4_channelA_postfix.txt`（改后），差分 `f13_t9a4_channelA_diff.txt`：

| 口径 | 改前 | 改后 | 差 |
|------|------|------|----|
| Test Files | 146 failed / 61 passed (207) | 146 failed / 62 passed (208) | +1 文件 = 新测试文件，全过 |
| Tests | 178 failed / 1025 passed (1203) | 178 failed / 1032 passed (1210) | +7 测试 = 新用例，全过 |
| 失败文件集 | — | — | **新增 0、消失 0（完全重合，零劣化）** |

说明：146 个失败文件为 renderer jsdom 项目**既有红**（如 antd mock 缺 Modal 导出等，改前基线即在），与本改动无关且集合不变。

## 五、基建观察（与产品缺陷分离登记）

1. 本会话 PowerShell 直拉 `node.exe` 报「Access is denied」（python subprocess 中转正常）——已绕开，登记为终端基建异常。
2. 长跑前台命令两次被外部 KeyboardInterrupt（~4 分钟窗口）——改 Start-Process 分离 + 增量落盘后稳定。
3. 对同一文件并行 SearchReplace 发生写覆盖丢失（两次踩中）——已串行重做并复核。

## 六、未闭合项

1. **rules-6 正式登记位**：变更文档已按 rules-6 模板写于 `EV\a4_change_doc.md`（本 subagent 写白名单不含 `.trae/documents/` 根，无法落 `20260926_模块N_*.md` 规范位）——请主线程转置登记。
2. **GN-004 未执行**：本 subagent 不得自行拉起 GN-004——请主线程对本任务产出（源码 diff、`EV\a4_*` 证据、本报告）执行独立核验 + 批收口 GN-004 审查。
3. 场景一 R2a 标记采样依赖「reload commit → 模块重试成功」窗口（实测 5.6s，充裕）；若未来 dev 引导极快存在采样错过风险，判据已设计为采样失败即该环 False 而非放行，无假绿风险。
4. 既有 146 个 renderer jsdom 失败文件为仓内既有债（非本任务范围），建议主线程登记。

## 七、复算命令

```powershell
# 单测（绿侧，当前工作区直接可复算）
python test_reports\f13_t9a4_run.py <out.txt> src/renderer/src/utils/__tests__/lazyWithReload.test.ts
# 通道 A 对账
python test_reports\f13_t9a4_run.py <out.txt>   # 全量 renderer
python test_reports\f13_t9a4_compare.py
# MDLT（需 dev@5173 + CDP@9333 在线）
python test_reports\f13_t9a4_mdlt.py
```
