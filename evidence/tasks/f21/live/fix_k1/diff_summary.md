# F21-K1 mermaid 永久转圈修复——diff 摘要与证据索引

## 修复 diff（2 文件，上游外科最小改动；E1 薄封装零改动）

### 1. `cherry-studio-v1.9/src/renderer/src/components/Preview/hooks/useDebouncedRender.ts`
**位置**：wrappedRenderFunction 早退分支（原 :67-69）
- 修复前：`if ((shouldRender && !shouldRender()) || !content) { return }` ——早退不清 isLoading。
- 修复后：早退分支补 `setIsLoading(false)`（triggerRender 已置位的 loading 不得泄漏；模块加载期 Spin 由组件侧 isLoadingMermaid 承载）。

### 2. `cherry-studio-v1.9/src/renderer/src/components/Preview/MermaidPreview.tsx`
- 组件头新增 `layoutEpoch` state + `layoutPositiveRef`（:24-33 注释块）。
- `renderMermaid` useCallback deps 追加 `layoutEpoch`（身份链驱动 re-trigger）。
- 新增 ResizeObserver 自愈 effect：容器「尺寸非正→正」转变时 `setIsVisible(true)` + `setLayoutEpoch(n+1)`；仅转变时触发（常态 resize 零重渲染——聊天路径零行为变化）；`typeof ResizeObserver === 'undefined'` 守卫（jsdom 安全退化）。

### 3. 测试资产
- **新增** `src/renderer/src/components/Preview/__tests__/MermaidPreview.f21k1.test.tsx`（案1 布局生长自愈 / 案2 泄漏复位 / 案3 常态零回归）。
- **新增** `.../MermaidPreview.f21k1.real.test.tsx`（真链：真 Spin + 真 PreviewContainer，svg>1KB + Spin 停转）。
- **修正** `.../idepanel/__tests__/MarkdownPreview.f21e1.test.tsx`（假绿断言收紧 + 尺寸上下文注入；连带论证见变更档第二章）。
- `vitest.config.ts` renderer-browser include 登记 ×2。

## 根因链（证据编号 → 本目录文件）

1. **挂载期容器零尺寸 ⇒ isVisible 闩死 false**：`probe_c.txt`（C1 裸 render 复刻既有测试上下文也挂：host h=0 + fiber hooks 原始值 `[false,null,1,...,false(isVisible),...,true(isRendering 卡死)]`）。
2. **自愈通道失效**：MutationObserver 只监听祖先 class/style 属性（MermaidPreview.tsx:104-106），布局长出尺寸不触发重查（`probe_d4.txt` D4a/D4b 双案全挂证伪 import 因子；`probe_d3.txt` 无 shadow 无 svg）。
3. **loading 泄漏**：`useDebouncedRender.ts` 早退不清 isLoading ⇒ Spin 永转（活体 B1 三窗红证 + `probe_c.txt` fiber）。
4. **既有测试假绿**：`expect(shadowRoot?.querySelector('svg')).not.toBeNull()` 对 undefined 恒过（`probe_d2.txt`：svgEl=undefined 铁证；`probe_d.txt` 假"svg-ok t+19ms"悖论实录）。
5. **主线程预判证伪登记**：「零尺寸 → isVisible=false」方向正确但「测试环境恰好给了尺寸」被证伪——测试环境同样零尺寸，全靠断言空转假绿；fiber 序列化误读（isVisible=true）被通道 A 原始 dump 纠正。

## 红绿对照（通道 A）

| 判据 | 修复前（红） | 修复后（绿） |
|---|---|---|
| 案1 布局生长自愈 | `probe_c/d3/d4` 永挂起 + `red_ablation.txt`（消融复红：2 failed） | `green_k1_v3.txt` 3/3 |
| 案2 泄漏复位 | `red_ablation.txt` data-loading 恒 true | green（6s 窗口复位） |
| 真链 Spin 停转 | B1 活测三窗永转 | green（svg 11792B 量级 + 停转） |
| f21e1 收紧后 | （原断言空转恒绿=无区分力） | 4/4 真绿 |

## 回归

- renderer-browser 全项目：**274/275**（`regress_browser_full.txt`；唯一失败 IdePanel:475 + AgentChat collect 失败均经 stash 对照证明**预存**：`regress_prefix_check.txt` 同签名复现）。
- Preview 域 jsdom：预存环境级失败（React19 双实例，`regress_preview_jsdom_prefix.txt` stash 对照同签名；AGENTS.md §4.8 已知问题域禁再投入）。
- typecheck web：**exit 0**（`typecheck_web.txt`）。
- 消融红绿对照（修复承重证明）：`red_ablation.txt`。

## 通道 B 活体复验 —— **达成**（b2_k1fix_result.json）

- **执行形态**：browser 级 CDP 握手瘫痪（90s×2 超时）⇒ 改道 **page 级 WS 原始 CDP**（Runtime.evaluate / Input.dispatchMouseEvent 受信点击 / Page.captureScreenshot）；零 reload（窗口生于修复落盘之后，修复在场性由 fiber 直探承载）。
- **I7 全过 8/8**：修复在场性（**运行中组件源码** `fiber.type.toString()` 含 `layoutEpoch`+`ResizeObserver`，srcLen 5631；v1 fetch 探针拿到 SPA 回退页 = 器械缺陷已登记换 v2）/ 面板·预览体·mermaid host 锚点 / h1 / 帧非空白 / 样张在盘。
- **GREEN 全过**：mermaidish=1（shadow svg **15702B**、4 子节点、可见矩形 201×46）+ **spinner=0**（Spin 停转）+ 预览/源码帧像素差（changed_ratio=0.1488）+ table 在场（markdown 半场不回退）。
- **I8 红先证 ×3 全红**：断言无 svg / 断言 Spin 在转 / 断言帧零差异 —— 均如期 AssertionError（判据有区分力）。
- **活体转变实录**：poll 样本 t=0.9s spinner=1/mermaidish=0 → t=4.2s **mermaidish=1/spinner=0**（转圈→渲染全程捕获）；fiber 原始值 `[5]=true(isVisible)、[6]=1(layoutEpoch 已自举)、[13]=false(isRendering)` —— 与修复前 B1 实况（isVisible 闩死/isRendering 恒 true）完全对极。
- **帧证据**：`b2_frame_load.png` / `b2_frame_svg.png` / `b2_frame_source.png`。
- **降级路径（可选加分项）**：`当前不可判定（环境性）`——新写 bad-mermaid 样张经折叠/重展开后树快照仍未刷新（bad_node_visible=false，watcher→树数据链未及回填）；该路径由通道 A 钉死（f21e1 案 3 收紧断言 4/4 绿：非法源 → PreviewError 上屏）。
- **环境事件登记（如实）**：19:26 CDP 9333 与核 4096 双下线、electron 19:26–19:30 及 ~20:57 反复重生（非本人进程操作；全程零重启/零 23333/零 start_dev.py）；browser 级 CDP 瘫痪改道 page 级 WS；树展开重操作忙碌窗 ×2（耐心重试化解，与 B1 登记同族）。

## 结论

**K1 mermaid 半场：产品红 → 绿**（通道 A 红绿对照 + 消融承重 + 通道 B 活体复验三重闭合；markdown 半场无回退）。
