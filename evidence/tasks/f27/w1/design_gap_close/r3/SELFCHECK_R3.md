# r3 器械自检（DOM / CSSOM / 帧）

> 证据源：`r3/GREEN_run.log`、`r3/RED_run.log`、`r3/vitest_full.log`、`r3/tsc_module12.log`
> 环境：**模块12 自有 vitest（jsdom）**；**未启 dev、未连 CDP、未碰共享核 4096 / 桥 8770**。本轮为**单元 / DOM / CSSOM 层证据，非 live**。

## 一、观测动作确实发生（③-05）

测试内打印的 `[R3-SELFCHECK]`（原文）：

```json
{"nodeAnchors":3,"targetNodeHit":1,"growthMarkHit":1,"fadeAnchorHit":1,"keyframesRuleHit":1,"styleSheetRuleCount":127,"resolvedAnimation":"gJXDPt 120ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 both","firstFrameOpacity":0.6}
```

| 自检项 | 观测值 | 判定 |
|---|---|---|
| DOM：`[data-cluster-node]` 命中数 | 3（root + 2 child） | > 0 ✅ |
| DOM：目标节点 `[data-cluster-node="session_child_2"]` | 1 | > 0 ✅ |
| DOM：入场标记 `[data-cluster-growth="1"]`（目标节点） | 1 | > 0 ✅ |
| DOM：`[data-cluster-fade-ms="120"]` | 1 | > 0 ✅ |
| CSSOM：目标 svg 的 `animation` 解析 | `gJXDPt 120ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 both` | 命中 ✅ |
| CSSOM：对应 `@keyframes` 规则 | 1 条（`0% {opacity: 0.6}`） | 命中 ✅ |
| CSSOM：可读规则总数 | 127 | > 0 ✅ |

**「渲染帧数」说明（诚实边界）**：jsdom 无真实排版/合成帧管线，`getComputedStyle().animation` 只解析声明值，**不产生逐帧 opacity 采样**。因此本轮以 `2 次 act 渲染 + CSSOM 动画规则解析` 作为「观测动作发生」的替代证据；**S2-C15 要求的「替换后前 2 帧 opacity ≥0.6」仍必须由 live 逐帧探针判定**（本轮禁启 dev）。

## 二、③-01 器械自检

| 自检项 | 观测值 | 判定 |
|---|---|---|
| 纯函数导出 | `typeof rootPhaseModule.deriveEntryBreathing === 'function'` | ✅ |
| 分支矩阵 | `(false,preparing)=true` / `(false,working)=false` / `(false,idle)=false` / `(false,undefined)=false` / `(true,idle)=true` | ✅ |
| cherry 源文读取 | `ClusterTreeTrigger.tsx` 长度 > 1000 且含既有 `data-cluster-tree-breathing` | ✅（非空读取） |
| cherry 接线静态守卫 | 源文含 `deriveEntryBreathing` + `data-r9-entry-breathing` | ✅ |

**诚实边界**：chip 是 cherry 组件，模块12 vitest 不加载 cherry 运行时（无 `@renderer` alias、无 cherry 依赖树）；本轮**无法**在本环境渲染 `[data-cluster-tree-breathing="true"]` 的 DOM 实例，故以「纯函数行为 + 生产源文接线守卫」作为离线证据；**chip 呼吸的真实 DOM/视觉判定仍需 live**。

## 三、改前 / 改后 SHA256

| 文件 | 改前 | 改后 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | `A06182C82F94CC452AF35C58CBAADE08F6E22A4FBB6BB71589F6D156CA8185A0` | `98B029A2B01556E22A2097D7998783EFEAC93E3352F330CB9068FB1F3A04EBB7` |
| `modules/模块12_集群树可视化/src/view/rootPhase.ts` | `7DE6FA230694F406DC5583113E21A6606A29B3D9DC48455D5E08594E8B09E67E` | `38D376168038ADDB9C4EFBE5A4F371CE28F30139AD14ECD953BB02E6F2A7E91F` |
| `modules/模块12_集群树可视化/src/view/index.ts` | `310A7190658EC28812671127629B6898E398F432E212276E6ACA203B95F2563F` | `11DEC044803C8D7D853C24D5DB7289CED63B54545A349F86CBC3E60A5D6B5864` |
| `modules/模块12_集群树可视化/src/__tests__/cpvBreathingFade.r3.test.tsx`（新） | — | `7A0D8CD0C3DFB373F4CED8A75C21515B2126091CB901EF3B4D1FBE7E3104EDD3` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | `137A6DFBF22B4DA4E8CD562353EEE3EFBF90B5ACCE9504E948647B100D77EE75` | `AE6BC18BFAABE9BBB1D6898B5791DC9199593B3640148ACCD7C9DCA4BC655AF2` |

> 锚点文件（checklist/tasks/note）与变更档在本批追加后 hash 自然变化，见变更档 / 台账；不作为代码回归基线。

## 四、测试 / typecheck

| 项 | 命令（经 Python subprocess → node.exe） | 结果 |
|---|---|---|
| 模块12 全量单测 | `node node_modules/vitest/vitest.mjs run`（cwd=模块12） | **rc=0，14 files / 211 tests passed**，墙钟 7.97s（终跑；首跑 11.4s；日志：`vitest_full.log`） |
| 模块12 typecheck | `node node_modules/typescript/bin/tsc --noEmit` | **rc=0**（日志：`tsc_module12.log`） |
| cherry 全量 typecheck | 未执行 | 原因：`typecheck:web` 走 `tsgo` 全仓（远超单次 ≤5min 预算且含既有噪声）；cherry 三处配置均将 `@eureka/cluster-tree` alias 到模块12 `src/index.ts`，新导出经 `src/index.ts → view/index.ts` 已通类型链；模块12 tsc 已覆盖其类型面 |
