# W5.1 叶 A —— 入口编译/静态验证报告

- 时间：2026-10-30 22:32:33 +08:00
- 范围：`cherry-studio-v1.9` 渲染层星座视图入口（`AgentChatNavbar/AgentContent.tsx`）
- 约束遵守：未启动 dev / 未碰共享核·桥·b7·`public/`·`.anchors/`、未跑 live、未弹可见窗（全部子进程 `creationflags=0x08000000`）、未提交 git
- 产品代码：**零改动**（`AgentContent.tsx` SHA256 前后一致，见 §五）

---

## 一、AgentContent 静态核对结论

文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentChatNavbar/AgentContent.tsx`（151 行）

| # | 核对项 | 位置 | 结论 |
|---|--------|------|------|
| 1 | `Aperture` import | L13 `import { Aperture, ChevronRight } from 'lucide-react'` | ✅ 存在且命名导入正确，与 `ChevronRight` 合并导入无冲突 |
| 2 | 条件渲染 | L131 `activeAgent.type === 'eureka' && (...)` | ✅ 条件正确；`AgentTypeSchema = z.enum(['code-agent','eureka'])`（`src/renderer/src/types/agent.ts:30`）⇒ 比较双方类型重叠，TS 无 TS2367 报错 |
| 3 | data 属性 | L134 `data-eureka="hsg-constellation-trigger"` | ✅ 落在 `NavbarIcon`（`styled.div`，`src/renderer/src/components/NavbarIcon.tsx`）上，styled-components 透传自定义属性到 DOM ⇒ 可用 `[data-eureka="hsg-constellation-trigger"]` 选择器命中（组件测试实证命中） |
| 4 | 点击目标 | L135 `window.open('http://127.0.0.1:8779/', '_blank', 'width=1440,height=960')` | ✅ 三参数与契约一致（URL 精确 `/` 结尾、`_blank`、尺寸字符串） |
| 5 | 重复声明 | 全文 | ✅ 无重复声明；`window.open` 仅此一处 |
| 6 | import 冲突 | 全文 | ✅ 无冲突。仅一处**风格瑕疵（非阻断）**：L13 与 L14 存在两条 `from 'lucide-react'` 导入语句（`Aperture, ChevronRight` / `Menu, PanelLeftClose, PanelRightClose`），语法合法、编译无碍；`.oxlintrc.json` 未启用 `import/no-duplicates`，CI 的 oxlint/eslint 不因之报错 |
| 7 | 锚点独占性 | 全仓 grep | ✅ `hsg-constellation-trigger` 仅出现在本组件（+ 本报告新增的测试断言），无重复/冲突实现 |

---

## 二、TypeScript / 编译验证（L0-e · `typecheck:web`）

工装：Python `subprocess` 调 `cmd /c pnpm typecheck:web`（失败自动回退为同义直调 `node node_modules/@typescript/native-preview/bin/tsgo.js`），cwd = `D:\eureka_agent\cherry-studio-v1.9`，deadline 300s。

| 尝试 | 命令 | 退出码 | 耗时 | 结果 |
|------|------|--------|------|------|
| 主 | `cmd /c pnpm typecheck:web`（= `tsgo --noEmit -p tsconfig.web.json --composite false`） | **2** | 2.53s | ❌ 见下 |
| 回退 | `node .../native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false` | **2** | 2.07s | ❌ 同源错误（排除 pnpm 干扰） |

错误全文（两次运行完全一致，共 **2 条**）：

```
src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx(17,10):
  error TS2305: Module '"@renderer/services/subagent/clusterIso"' has no exported member 'ISO_DEPTH_FACTOR'.
src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx(17,28):
  error TS2305: Module '"@renderer/services/subagent/clusterIso"' has no exported member 'ISO_SLOT_FACTOR'.
```

关键判读：

- **`AgentContent.tsx` 与本次新增测试文件均零诊断**——全项目 tsgo 仅产出上述 2 条，均不指向本叶产物。
- 该错误**与本叶无关且先于本叶存在**：出错文件 `R2C1DetailSafe.r2c1.test.tsx` 为 **git untracked**（`??`，mtime 2026-10-25 04:28，来自 f27/R2-C1 他支线）；其断言的 `clusterIso` 再导出源 `modules/模块12_集群树可视化/src/domain/clusterIso.ts` 实际只导出 `ISO_LABEL_HEIGHT, baseLForWidth, ClusterIsoLayout, ClusterIsoPoint, layoutClusterIso`，确无 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR`（模块12 侧符号缺失 = 他支线未闭合面）。
- 按任务口径：**未自行修改产品代码**，如实上报为**跨支线阻断项**（对本叶入口不构成编译阻断，但 cherry `typecheck:web` 全量门当前为红）。

> 备注：新增测试文件首轮引入过 1 条本叶自产 TS2322（spy 类型标注），已就地修正为 `MockInstance<typeof window.open>` 后复跑消失（第二次全量 typecheck 只剩上述 2 条他支线错误）。

---

## 三、最小组件测试（已执行 · 绿）

- 文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentChatNavbar/__tests__/AgentContent.hsg.test.tsx`（新增，仅测试面；产品行为零改动）
- 落位依据：同目录已有针对性组件测试基础设施（`SessionWorkspaceMeta.test.tsx` 等），沿用 `renderer`（jsdom）project 既有模式；**未**改 `vitest.config.ts`（renderer-browser 显式 include 属主线程单点登记面，叶不触碰）
- 命令：`cmd /c pnpm exec vitest run --project renderer src/renderer/src/pages/agents/components/AgentChatNavbar/__tests__/AgentContent.hsg.test.tsx`
- 结果：**exit 0 / 4 passed (4) / 1.76s 测试时长（wall 3.8s）**

| 用例 | 断言 | 结果 |
|------|------|------|
| ① eureka 会话渲染入口 | `querySelector('[data-eureka="hsg-constellation-trigger"]') !== null` | ✅ |
| ② 非 eureka 会话不渲染 | 同上 `=== null` | ✅ |
| ③ 点击 → `window.open` | spy 被调用 1 次，参数严格 = `('http://127.0.0.1:8779/', '_blank', 'width=1440,height=960')` | ✅ |
| ④ 红先证（内嵌反事实） | 非 eureka 场景下「锚点存在」的反事实断言必须抛 `AssertionError` | ✅（证明判据有区分力，非恒真） |

### 红先证两跑（RED 侧，独立实跑，非纸面）

- 工装：`run_red_probe.py` —— 由绿测文件派生**反事实副本**（eureka 改断言「不存在」+ 目标 URL 改错端口 9999），跑完即删（脚本 `finally` 清理，已核验残留 `False`），绿测文件本身未被改写
- 结果：**exit 1 / 2 failed | 2 passed**，`AssertionError` 存在，`red_confirmed: true`
  - `× eureka 会话渲染星座视图入口锚点 → expected <div …(3)>…(1)</div> to be null`（实际渲染出锚点 ⇒ 观测动作确实发生）
  - `× 点击入口 → expected "bound " to be called with ['http://127.0.0.1:9999/', …]; Received: 'http://127.0.0.1:8779/'`（实测调用参数与产品一致）

---

## 四、器械自检（AGENTS §4.13）

| 自检项 | 证据 |
|--------|------|
| 命令确实执行 | 每次均记录 `argv` + `cwd` + `exit_code` + `elapsed_s`（`typecheck.json` / `agentcontent_hsg.json` / `red_probe.json`） |
| 观测动作发生（DOM 锚点） | RED 用例失败输出打印了真实渲染树 `<div …(3)>…(1)</div>` ⇒ 组件真渲染、选择器真求值；GREEN 同选择器返回非 null |
| 观测动作发生（点击） | RED 侧 spy 实测记录 `Received: ['http://127.0.0.1:8779/', '_blank', 'width=1440,height=960']` ⇒ 点击事件真触发、`window.open` 真被调用 |
| 判据非恒真 | 独立 RED 跑 2 failed；绿测内嵌反事实用例通过 |
| 环境可用性先验 | `infra_probe`（同目录既有 `SessionWorkspaceMeta.test.tsx`）先行跑通：exit 0 / 4 passed ⇒ renderer jsdom 工装在本机成立，非环境假红 |
| 临时产物清理 | 反事实测试文件已删除（`Test-Path` = False，脚本记录 `tmp_file_removed: true`） |
| 产品代码未改 | `AgentContent.tsx` SHA256 = `45A9A10B…FF0DB3`，与任务开始前一致 |

---

## 五、产物与哈希（SHA256）

| 文件 | 哈希 |
|------|------|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentChatNavbar/AgentContent.tsx`（未改） | `45A9A10B9C911AF8A2BCE6470FFE4594C8F9C7F5FE110B72D747880F91FF0DB3` |
| `…/AgentChatNavbar/__tests__/AgentContent.hsg.test.tsx`（新增） | `2EDA30F284CEE90D0955ABC5AC98610DA0DE6FF88A6D96D25FC3994C6B47EE45` |
| `test_reports/f37/hsg/h10/entry/typecheck.log` | `FA6F788A584D454E40462E815C13B3AA142AC837410B3D0CF37BA061AF866644` |
| `test_reports/f37/hsg/h10/entry/agentcontent_hsg.log` | `877E78B8A788494069E9FC44FC8FCA0E1C9C4558DA8F73A9C69B01A054541AE2` |
| `test_reports/f37/hsg/h10/entry/red_probe.log` | `337E98FDD35AD2D85047C7306ECF055EADA52379ADCBB57CE697C25DB5A8B3D1` |

证据目录 `test_reports/f37/hsg/h10/entry/`：
`REPORT.md`（本文件）· `typecheck.log|json` · `agentcontent_hsg.log|json` · `red_probe.log|json` · `infra_probe.log|json` · `run_typecheck_web.py` · `run_vitest.py` · `run_red_probe.py` · `_summary.txt`（绿跑摘要）· `_red_summary.txt`（红跑摘要）· `_tc_summary2.txt`（最终 typecheck 摘要）

---

## 六、阻断 / 未判定项

1. **[阻断·跨支线，非本叶]** cherry `typecheck:web` 全量红：`R2C1DetailSafe.r2c1.test.tsx:17` TS2305 ×2（`ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR` 在 `clusterIso` → 模块12 `domain/clusterIso.ts` 均不存在）。归属 f27/R2-C1 支线（文件 untracked，mtime 2026-10-25），需对应支线补齐符号或修正测试导入；**本叶未改任何产品代码**。
2. **[未判定]** 未跑 `typecheck:node`（不在本叶任务范围）；未跑 lint / 全量 renderer 套件（任务仅要求 typecheck + 最小测试）。
3. **[提示·非阻断]** `AgentContent.tsx` L13/L14 双 `lucide-react` 导入语句可合并（纯风格，不影响编译与 CI）。
4. **[范围声明]** 本叶只做静态/编译/组件级验证，**不含** live 行为、端口 8779 页面可达性、治理链验证（属活测/其他叶）。
