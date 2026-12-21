import { resolve } from 'path'
import { defineConfig } from 'vitest/config'

import electronViteConfig from './electron.vite.config'

const mainConfig = (electronViteConfig as any).main
const rendererConfig = (electronViteConfig as any).renderer

// 主进程 alias 数组化（F20 批 3）：对象形式无法表达「精确锚定」键——字符串键在
// rollup alias 语义下同时吞掉子路径（'@main/apiServer/utils/mcp' 被误钉替身）。
// 数组 + 锚定正则保证只截精确模块，子路径照常落到真实文件。
const mainAliasEntries: any[] = Array.isArray(mainConfig.resolve.alias)
  ? mainConfig.resolve.alias
  : Object.entries(mainConfig.resolve.alias ?? {}).map(([find, replacement]) => ({ find, replacement }))

// F17 R5 B1（2026-10-06，变更档 20261006_模块0_F17R5B1终态合成修复.md）：主进程测试缝。
// rolldown-vite 下本地模块 vi.mock 拦截失效（vitest 3.2.4 探针实测），且 alias 仅作用于
// 非相对 specifier（同探针实测），故以 resolveId 插件按「导入方 + specifier」双锚定把
// SessionMessageService.ts 的 './EurekaAgentService' 钉到替身出口（透明默认=真实实现，
// 见 tests/__mocks__/EurekaAgentService.ts；测试经 globalThis.__F17_M7_EUREKA_CTOR__ 注入替身）。
// 影响面 = 全仓唯一使用方 SessionMessageService.ts（其余文件不经此 specifier）。
const f17R5M7TestSeam = {
  name: 'f17-r5-m7-test-seam',
  enforce: 'pre' as const,
  resolveId(source: string, importer?: string) {
    if (
      source === './EurekaAgentService' &&
      typeof importer === 'string' &&
      importer.replace(/\\/g, '/').endsWith('/services/SessionMessageService.ts')
    ) {
      return resolve('tests/__mocks__/EurekaAgentService.ts')
    }
    return null
  }
}

export default defineConfig({
  test: {
    projects: [
      // 主进程单元测试配置
      {
        extends: true,
        plugins: [...mainConfig.plugins, f17R5M7TestSeam],
        resolve: {
          alias: [
            // 同法（§4.9，F20 批 3 实证）：vi.mock('@main/apiServer/utils') 别名拦截失效，
            // 真实 utils 经 providerConfig→ReduxService→WindowService→ThemeService→ConfigManager
            // 链入图即炸。锚定正则只截精确模块，子路径（utils/mcp 等）不受影响。
            { find: /^@main\/apiServer\/utils$/, replacement: resolve('tests/__mocks__/apiServerUtils.ts') },
            // rolldown-vite 下 vi.mock('@logger') 拦截失效，改用 alias 直钉替身（AGENTS.md §4.9）。
            // ⚠️ 键序（F20 批 2-B 修正 2026-10-06）：数组形 first-match-wins——mock 替身键必须
            // 排在 mainAliasEntries（含 '@logger'→真身键）**之前**，否则被真身吞并（对象形时代
            // 靠后键覆盖，数组形语义反转——修正前 @logger 实际钉到真身，靠 setup 级 winston
            // vi.mock 兜底才未炸）。
            { find: '@logger', replacement: resolve('tests/__mocks__/LoggerService.ts') },
            ...mainAliasEntries
          ]
        },
        test: {
          name: 'main',
          environment: 'node',
          setupFiles: ['tests/main.setup.ts'],
          // F7 G-5（D3）：生产缺省 host 已切 UtilityProcessHost；主进程单测环境无
          // utilityProcess（全局 electron mock）→ 钉 kill-switch 过渡形态，既有测试
          // 继续以 InProcessHost 运行（零劣化）；生产真身由 G-6a/G-7b 真机验证。
          env: { WATCHER_HOST_CLIENT: 'inprocess' },
          include: ['src/main/**/*.{test,spec}.{ts,tsx}', 'src/main/**/__tests__/**/*.{test,spec}.{ts,tsx}'],
          // pool=forks：threads 池下 rolldown 原生线程池在 ~22/67 文件处持续崩溃
          // （0xC0000005，3/3 持续）；forks 隔离进程后 3/3 稳定全绿（899 passed/8 skipped/0 failed）
          pool: 'forks',
          // 2026-09-23 f13-B0：rolldown-vite 下源码模块对 externalized 依赖的传递导入走
          // 原生 import，绕过 vi.mock 拦截 → 真 electron（CJS 路径串）被静态链接 →
          // 「Named export 'BrowserWindow' not found」收集期炸 + getAppPath 运行期炸。
          // inline 钉回 transform 管线恢复拦截（红锚守卫 = src/main/__tests__/transitiveElectronMockGuard.test.ts；
          // 变更档 = .trae/documents/20260923_模块0_vitest传递导入electron拦截失效修复.md）
          server: { deps: { inline: ['electron', '@electron-toolkit/utils'] } },
          benchmark: {
            include: ['src/main/**/*.bench.{ts,tsx}', 'src/main/**/__tests__/**/*.bench.{ts,tsx}']
          }
        }
      },
      // 渲染进程单元测试配置
      {
        extends: true,
        plugins: rendererConfig.plugins.filter((plugin: any) => plugin.name !== 'tailwindcss'),
        resolve: {
          alias: {
            ...(rendererConfig.resolve.alias as Record<string, string>),
            '@eureka/cluster-tree': resolve('../modules/模块12_集群树可视化/src/index.ts'),
            '@eureka/session-status': resolve('../modules/模块12_集群树可视化/src/sessionStatus.ts'),
            '@eureka/hsg-ui': resolve('../modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js')
          }
        },
        test: {
          name: 'renderer',
          environment: 'jsdom',
          setupFiles: ['@vitest/web-worker', 'tests/renderer.setup.ts'],
          include: ['src/renderer/**/*.{test,spec}.{ts,tsx}', 'src/renderer/**/__tests__/**/*.{test,spec}.{ts,tsx}'],
          // pool=forks（2026-08-27 O-4 修复，与 main 项目同源）：threads 池下 rolldown
          // 原生线程池在并发负载下崩溃（exit 3221225477，GN-004 实测 1 次）；forks 进程隔离消除
          pool: 'forks',
          benchmark: {
            include: ['src/renderer/**/*.bench.{ts,tsx}', 'src/renderer/**/__tests__/**/*.bench.{ts,tsx}']
          }
        }
      },
      // 渲染进程浏览器模式测试配置（Vitest Browser Mode）
      // 目的：绕过 Node 24 ESM/CJS 边界导致的 React 双实例问题（jsdom 项目下
      // `import React` 与 `require('react')` 返回不同模块实例，Hook dispatcher 错乱）。
      // 真实浏览器无 require/CJS 概念，React 天然单实例。
      // 2026-08-26：AgentChat 冒烟通过后续扩 §7.4 五场景映射测试（写新测试前必读
      // AGENTS.md §4.8 渲染层测试方法论：mock 导出面完整 / vi.mock 用 alias 形式 / TDZ 环切断）。
      {
        extends: true,
        plugins: [
          ...rendererConfig.plugins.filter((plugin: any) => plugin.name !== 'tailwindcss'),
          // 2026-12-05 模块8 PDF 浏览（主线程追加授权）：放行 modules/模块8 目录，使
          // renderer-browser 能 import 其测试与依赖（pdfjs 副本亦在模块8 node_modules）。
          // 用 config hook 返回 server.fs.allow（Vite 数组合并语义 = 追加到既有默认项：
          // cherry 根 + node_modules/vitest + @vitest/browser dist，不覆盖）；其它 project 零变化。
          {
            name: 'eureka-pdf-browser-fs-allow',
            config() {
              return {
                server: {
                  fs: {
                    allow: [resolve('.'), resolve('node_modules'), resolve('../modules')]
                  }
                }
              }
            }
          }
        ],
        resolve: {
          alias: {
            ...(rendererConfig.resolve.alias as Record<string, string>),
            '@eureka/cluster-tree': resolve('../modules/模块12_集群树可视化/src/index.ts'),
            '@eureka/session-status': resolve('../modules/模块12_集群树可视化/src/sessionStatus.ts'),
            '@eureka/hsg-ui': resolve('../modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js')
          }
        },
        optimizeDeps: {
          // 预打包 setup 依赖，消除 "optimized dependencies changed. reloading" 中途刷新竞态
          include: [
            '@testing-library/jest-dom/vitest',
            'jest-styled-components/serializer',
            // T14 Batch 3：Monaco 最小面入口（依赖扫描不解析裸包深路径 exports 映射——预打包固定）
            'monaco-editor/editor/editor.api.js',
            // 2026-10-05 F18 A3：动态发现竞态 + react 双实例修复（对齐 f13 T9-A.2 预登记先例）。
            // 现象：新增测试文件触发 dep 全量重扫（holdUntilCrawlEnd），framer-motion/@testing-library/react
            // 等被动态预打包并内联出 react 哈希块（react-DNsxUF3X.js），与 canonical deps/react.js 分裂
            // ⇒ React 19 双实例（Sessions.tsx:43 exports.useRef 崩，7/7 红）。钉 react 作 canonical 入口
            // + 预登记全部动态发现裸包（实测发现清单见 test_reports/f18_a3_red.txt），首轮优化即覆盖。
            'react',
            'react-dom',
            'react-dom/client',
            '@testing-library/react',
            'framer-motion',
            'i18next',
            'react-i18next',
            'uuid',
            'axios',
            // 2026-10-05 F19 E4：AgentChat.test 新增 digest 用例触发 dep 动态发现
            // （react-infinite-scroll-component）→ 全量重扫 reload 断连（F18 A3 同族）；
            // 预登记固定，首轮优化即覆盖。
            'react-infinite-scroll-component'
          ]
        },
        // 2026-12-05 模块8 PDF 浏览（主线程追加授权）：放行 modules/模块8 目录，使
        // renderer-browser 能 import 其测试与依赖（pdfjs 副本亦在模块8 node_modules）。
        // 只追加/保留既有可服务面：cherry 根覆盖既有 node_modules/vitest 默认项，
        // ../modules 覆盖模块8 测试与被 import 的源码/依赖。其它 project 零变化。
        test: {
          name: 'renderer-browser',
          browser: {
            enabled: true,
            provider: 'playwright',
            headless: true,
            instances: [{ browser: 'chromium' }]
          },
          setupFiles: ['tests/renderer.browser.setup.ts'],
          include: [
            'src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/Sessions.test.tsx',
            // 2026-10-05 F18 A7：侧栏 50px 恒裁（AgentSidePanel 高度链布局级，J1 根因层）
            'src/renderer/src/pages/agents/__tests__/AgentSidePanel.f18a7.test.tsx',
            // 2026-10-05 F18 A2/E1：委派区吞行 J1-DOM 布局级（有界滚动保真 mock + 几何探针）
            'src/renderer/src/pages/agents/components/__tests__/Sessions.f18a2.test.tsx',
            // 2026-10-05 F18 A3/E3：左栏接线统一数据源（J3-DOM 三源一致，S_bar ⊆ S_left + 无重复）
            'src/renderer/src/pages/agents/components/__tests__/Sessions.f18a3.test.tsx',
            // 2026-10-05 F18 A5/E4：左栏按类型归类收纳接线（J4a/J4b/J4c 折叠 + omitted 显式）
            'src/renderer/src/pages/agents/components/__tests__/Sessions.f18a5.test.tsx',
            // 2026-10-08 F21 R10/W6：委派区 #6 展开内联（DFS 紧邻父后）+ #7 导航链 payload（先红后绿资产）
            'src/renderer/src/pages/agents/components/__tests__/Sessions.f21w6.test.tsx',
            // 2026-10-05 F18 A5/E4：消息流委派组归类收纳（组头 omitted 显式 + 展开直达全部 + I5 保留）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/DelegationGroup.f18a5.test.tsx',
            // 2026-09-05 F5：useChildSessions 委派区 reload 时序回归（SUBAGENT_MANIFESTED 订阅）
            'src/renderer/src/hooks/agents/__tests__/useChildSessions.test.tsx',
            // 2026-10-25 R7：终态后陈旧块不得复活主会话委派运行态。
            'src/renderer/src/hooks/agents/__tests__/useSubagentRunning.r7.test.tsx',
            // 2026-10-05 F18 A3.2：统一委派视图（DB 直接子 ∪ block 面，childSessionId 去重）红先证
            'src/renderer/src/hooks/agents/__tests__/useDelegatedSessions.test.tsx',
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/SubagentBlock.test.tsx',
            // 2026-10-25 R7：cancelled 块在主会话显示「已终止」。
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/SubagentBlockCancelled.r7.test.tsx',
            // 2026-09-14 模块8：折叠组吞委派块红锚（groupCompletedExecutionBlocks 不得吸收 SUBAGENT）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/ExecutionGroupSubagentVisibility.test.tsx',
            // 2026-09-14 f8-T5：委派 N 层×M 并行对抗用例（I1/I3/I4/I5 永久回归资产）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/DelegationNxMAdversarial.test.tsx',
            // 2026-09-14 f8 支线：人类中止副标（UI 呈现 + 生产者写入，I4 失败显式）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/DelegationAbortBadge.test.tsx',
            // 2026-10-07 F20 B6-2b C1：半终止态 intent + 投影 + 组头计数统一（先红后绿资产）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/F20B6C1StopIntent.test.tsx',
            // 2026-10-08 F20 C2（Task 7）：子会话终态帧收帧处理器（KA-1~4/KB-3R/ENV-1，先红后绿）
            'src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts',
            // 2026-10-09 F20 W3-phase2：受理去串行（批量 dispatch 先行 + settle/clear 同 tick，红先证 + 消融）
            'src/renderer/src/services/subagent/__tests__/subagentTerminal.serialization.test.ts',
            // 2026-09-14 f8 收口：块写入字段级幂等（不覆盖他人字段 + 重复写同值无副作用）
            'src/renderer/src/services/__tests__/BlockFieldLevelIdempotency.test.ts',
            // 2026-09-14 f8 收口（三）：委派流程"处处幂等"——① 建块/收口字段级（finish 字段级 + start put）
            'src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentBlockPersistIdempotency.test.ts',
            // 2026-09-14 f8 收口（三）：委派流程"处处幂等"——② 启动期重指字段级（只写 metadata）
            'src/renderer/src/hooks/agents/__tests__/SessionMergeMapReconcileIdempotency.test.ts',
            // 2026-09-14 f8-T5：委派真实下钻端到端（真 AgentChat→真 AgentSessionMessages→递归渲染，I2）
            'src/renderer/src/pages/agents/__tests__/DelegationDrilldownE2E.test.tsx',
            // 2026-09-14 f8-T2：委派块归属键贯通（有归属/无归属两路，childSessionId/parentSessionId 契约）
            'src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentOwnershipKeys.test.ts',
            // 2026-10-12 F21 R18 J2：委派卡丢帧链修复——孤儿 finish 缓冲 + 核 id 配对（先红后绿资产）
            'src/renderer/src/services/messageStreaming/callbacks/__tests__/R18J2OrphanFinishBuffer.test.ts',
            // S4.5 T7：U6 请示卡 + F-H 裁决中心（antd/styled-components 真渲染）
            'src/renderer/src/pages/agents/components/u6/__tests__/U6QuestionCard.test.tsx',
            // 2026-10-17 f23 E5b-1：U6 决策 comment（填空/补充）穿透——三消费端红先证
            //（变更档 .trae/documents/20261017_模块6_U6填空通道修复.md）
            'src/renderer/src/pages/agents/components/u6/__tests__/U6CommentPassthrough.e5b1.test.tsx',
            // 2026-10-17 f23 V7d：question 渲染对齐（核 multiple 字段兼容 → 多选控件；
            // 先红后绿资产 = 变更档 .trae/documents/20261017_模块6_question渲染对齐.md）
            'src/renderer/src/pages/home/Messages/Tools/__tests__/AskUserQuestionCard.v7d.test.tsx',
            // 2026-10-17 f23 E5b-3：核原生 question 卡接通 4c（B1 路线——分派 + 双出口 + string[][] 载荷；
            // 变更档 .trae/documents/20261017_模块0_U0契约回传载荷扩展.md）
            'src/renderer/src/pages/home/Messages/Tools/__tests__/KernelQuestionCard.e5b3.test.tsx',
            'src/renderer/src/pages/agents/components/u6/__tests__/U6AdjudicationCenter.test.tsx',
            // S4.5 T8：awaiting_human 常驻条呈现（styled-components 真渲染）
            'src/renderer/src/pages/agents/components/u6/__tests__/U6SignalPresenter.test.tsx',
            // 2026-09-24 f13 T7.5/D6 裁决：awaiting 状态条 reload 重建（D-B5-2 账本反查）
            'src/renderer/src/pages/agents/components/u6/__tests__/U6AwaitingRecovery.test.tsx',
            // 2026-09-24 f13 T7.5/D6 裁决：裁决中心「已忽略」第三态 UI
            'src/renderer/src/pages/agents/components/u6/__tests__/U6AdjudicationIgnore.test.tsx',
            // S4.5 T9：P3 F-N 快照回填自激循环（真 newMessage reducer 订阅语义）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.snapshotLoop.test.tsx',
            // 2026-12-10 第二通道 H2：冷启动首挂载 + 回合进行中 ⇒ add-only 合并、不 REPLACE、保留乐观回合
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.optimisticProtect.test.tsx',
            // f14 SB5 / E39+E40：子会话只读通路 + 流幂等（重挂载不新建 assistant 消息）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.sb5Idempotency.test.tsx',
            // 2026-10-05 F19 E4：子会话视图重复渲染消除（卸载语义折中 + 首挂载模块级同步幂等）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.f19e4.test.tsx',
            // 2026-10-05 F19 E5：空泡抑制消息级 + 核自主回合编排（jsdom 组件级挂起 ⇒ 仅 browser，E4 同口径）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.f19e5.test.tsx',
            // 2026-09-24 f13 T7.5/D5 裁决：会话历史分页三重死锁红锚（滚轮/scroll事件/autoLoad）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.historyPaging.test.tsx',
            // S4.5 T10：B6 重喂 UX 显式标记（前会话阻塞横幅，真 u6Signal reducer 组合测试 store）
            'src/renderer/src/pages/agents/components/u6/__tests__/AwaitingElsewhereBanner.test.tsx',
            // S4.5 T13：C1 IDE 面板（四要素同屏 + EC-7 内容相关性 + 截图证据）
            'src/renderer/src/pages/agents/components/idepanel/__tests__/IdePanel.test.tsx',
            // S4.5 T14 Batch 3：C2 交互面（E5 三态/E6 时间线+xterm+流式/E17 锁态/E19 搜索/E14 多 root/E3 chip）
            'src/renderer/src/pages/agents/components/idepanel/__tests__/IdePanelBatch3.test.tsx',
            // 2026-10-05 F21-E1：cherry 侧 markdown 预览薄封装（react-markdown + MermaidPreview 复用）
            'src/renderer/src/pages/agents/components/idepanel/__tests__/MarkdownPreview.f21e1.test.tsx',
            // 2026-10-05 F21-K1：MermaidPreview 挂起缺陷回归（布局自愈/泄漏复位/常态）+ 真链（真 Spin）
            'src/renderer/src/components/Preview/__tests__/MermaidPreview.f21k1.test.tsx',
            'src/renderer/src/components/Preview/__tests__/MermaidPreview.f21k1.real.test.tsx',
            // 2026-10-05 F21-E4：多开产品内入口按钮（spawn IPC 面消费 + 二次确认 + dev-only 门控）
            'src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21e4.test.tsx',
            // 2026-10-06 F21-R4B：多开弹层「携带配置」勾选框（seed 两态 payload 判别）
            'src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx',
            // 2026-10-05 F21-E5：自迭代藏式入口（Blackbox 面板暗红钮 + 二次确认警告梗 + spawn IPC 面）
            'src/renderer/src/pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx',
            // 2026-10-07 F21-R8-3：顶栏实例徽标（常规/多开/自迭代形态判读 + getInfo 失败关闭 + dev 门控）
            'src/renderer/src/pages/agents/components/__tests__/InstanceBadge.f21r8.test.tsx',
            // 2026-10-07 F21-R8 收尾 F2：AgentPage 空态/特殊态徽标可达（三空态分支 + top 模式 NavbarHeader）
            'src/renderer/src/pages/agents/__tests__/AgentPage.f21r8f2.test.tsx',
            // S4.5 T14 Batch 4：E7 对抗（编辑中锁切换 UI 防线 + trace/terminal 重放单次渲染 + 截图证据）
            'src/renderer/src/pages/agents/components/idepanel/__tests__/E7AdversarialBrowser.test.tsx',
            // S4.5 T15：治理渲染视觉区隔（治理块 vs 工作区同屏 computed 色域断言 + 截图证据）
            'src/renderer/src/pages/agents/components/u6/__tests__/GovernanceVisualSeparation.test.tsx',
            // 2026-09-04 F1：U6 请示卡会话过滤（跨会话驻留缺陷回归，antd 真渲染）
            'src/renderer/src/pages/agents/components/u6/__tests__/U6QuestionCardList.test.tsx',
            // 2026-09-29 f13 T9-K/E22：裁决中心三类呈现区分（advisory 悬空/绑定/普通，D12 判据⑥）
            'src/renderer/src/pages/agents/components/u6/__tests__/E22AdvisoryPresentation.test.tsx',
            // 2026-09-23 f13 B2/D-B2-2：CS-03 待办清单消费链（selectActiveTodoInfo 数据链 + PinnedTodoPanel 渲染）
            'src/renderer/src/pages/home/Inputbar/components/__tests__/PinnedTodoPanel.test.tsx',
            // 2026-09-23 f13 B2/D-B2-1：CS-02 工具族分发消费链（八核心族映射 + TodoWrite 消费语义 + 透传）
            'src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/__tests__/ToolDispatch.test.tsx',
            // 2026-10-06 F17 R5 B4/B5：连接恢复条（D4 人类可见/可打断；真协调器单例驱动视图）
            'src/renderer/src/pages/agents/components/__tests__/ConnectionRecoveryBar.f17r5b4b5.test.tsx',
            // 2026-10-10 F21 R11 G-B2：近空 reasoning part 隐藏（ThinkingBlock 渲染点红先证）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/ThinkingBlock.nearEmpty.f21r11.test.tsx',
            // 2026-10-11 F21 R14 Lane C 案4：吸底自动跟随 useStickToBottom（真布局/RO/wheel/
            // pointer 事件链——jsdom 无布局语义；红先证两跑）
            'src/renderer/src/hooks/__tests__/useStickToBottom.f21r14c.test.tsx',
            // 2026-10-11 F21 R14 Lane C 案4：接线集成（SEND_MESSAGE / 子会话新流边沿两个
            // 恢复条件的事件面 + 释放红对照；与 hook 单测互补）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.f21r14cStick.test.tsx',
            // 2026-10-11 F21 R14 Lane E 案2：工作态演出（空白期锚 + 文案轮播 + reduced-motion；红先证两跑）
            'src/renderer/src/pages/agents/components/__tests__/AgentWorkingIndicator.r14e.test.tsx',
            // 2026-10-11 F21 R14 Lane E 案2：接线（settled/pending/首帧撤/error/user+loading 六态）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.r14e.test.tsx',
            // 2026-10-11 F21 R14 Lane E 案6：SubagentBlock 锚 + DelegationGroup 组头 + RunningPulse（红先证）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/R14ESubagentRunning.test.tsx',
            // 2026-10-11 F21 R14 Lane E 案6①：左栏委派条目运行标识（状态机投影 fail-closed + 反事实红锚）
            'src/renderer/src/pages/agents/components/__tests__/Sessions.r14e.test.tsx',
            // 2026-10-11 F21 R14 Lane B 案3：MarkdownPreview memo + 内容键缓存（父重渲不重解析；红先证两跑）
            'src/renderer/src/pages/agents/components/idepanel/__tests__/MarkdownPreview.r14b.test.tsx',
            // 2026-10-11 F21 R15 Lane A：md 首开解析延后（idle 中间态先行 + 流式保旧 + 滚动锚点；红先证两跑）
            'src/renderer/src/pages/agents/components/idepanel/__tests__/MarkdownPreview.r15a.test.tsx',
            // 2026-10-11 F21 R15 Lane F：渲染层两链修复（重入解冻/白名单/丢帧疑云回补；红先证两跑）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.r15f.test.tsx',
            // 2026-10-11 F21 R15 Lane E：子会话首击加载演出（锚/轮播/降级；红先证两跑）
            'src/renderer/src/pages/agents/components/__tests__/SubagentLoadingIndicator.r15e.test.tsx',
            // 2026-10-11 F21 R15 Lane E：首击加载接线（演出起止 + 先画本地/对账条；红先证两跑）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.r15e.test.tsx',
            // 2026-10-11 F21 R17 Lane D5：冷挂载核快照拉取断链修复（未拉先标/取消吞噬；红先证两跑）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.r17d5.test.tsx',
            // 2026-10-11 F21 R17 Lane D5：列表刷新链（workspaceKey 键对齐 + 列表变更事件订阅；红先证两跑）
            'src/renderer/src/hooks/agents/__tests__/useSessions.r17d5.test.tsx',
            // 2026-10-11 F21 R17 Lane J1：活动位（暂停/停止钮）解除改挂核回合完成
            // （治理委派链不参与；红先证两跑）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionInputbar.r17j1.test.tsx',
            // 2026-10-12 F20 RT Track T（Wave 2）：D4 快速切换信号丢失——A3/A6 组件故障注入
            // （先红后绿资产：改前红证据 = test_reports/f20_live/rt/t/red_*.txt；GREEN 留 Wave 3）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.d4fastswitch.test.tsx',
            // 2026-10-12 F20 RT Track T（Wave 2）：A4 canAbort 投影（真 store 桥三 fixture 对）
            'src/renderer/src/pages/agents/components/__tests__/AgentSessionInputbar.d4canAbort.test.tsx',
            // 2026-10-12 F20 批3 Track R：D-3 权威降级重开 + D-4b 子树刷新事件（红先证两跑）
            'src/renderer/src/pages/agents/__tests__/AgentChat.f20b3authority.test.tsx',
            // 2026-10-12 F20 批3 Track R：D-4 委派区权威反查写面 + D-6 区域运行计数锚（红先证两跑）
            'src/renderer/src/pages/agents/components/__tests__/Sessions.f20b3delegationArea.test.tsx',
            // 2026-10-12 F20 批3 Track R：D-6 委派卡/委派组状态锚（红先证两跑）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/SubagentBlock.f20b3anchor.test.tsx',
            // 2026-10-13 F20 批4-0 通道 A：UNKNOWN 栖息五断点证伪记录（B1/B3/B2+B4/B5；
            // 先红资产——只加测试不改产品码，批4 修复〔刀1〕落地后应翻绿；
            // 变更档 = .trae/documents/20261013_模块0_F20批4_0通道A证伪测试.md）
            'src/renderer/src/services/messageStreaming/callbacks/__tests__/Fva1B1ReconcileUnknown.test.ts',
            'src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts',
            'src/renderer/src/pages/agents/__tests__/AgentChat.f20b40fva.test.tsx',
            'src/renderer/src/hooks/agents/__tests__/Fva4B5UnknownRowIngest.test.tsx',
            // 2026-10-13 F20 批4 Track R：B7 组头聚合计数修正 + 刀1① 帧状态戳消费
            //（先红后绿两跑：改前红证据 = test_reports/f20_live/rt/b4/r2b7_red.txt /
            //  r3stamp_red.txt；变更档 = .trae/documents/20261013_模块8_F20批4渲染层修复批.md）
            'src/renderer/src/pages/home/Messages/Blocks/__tests__/DelegationGroup.f20b4.test.tsx',
            'src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentCallbacks.f20b4framestamp.test.ts',
            // 2026-10-17 f27 WP-D：集群树终止+上级留言动作 hook（C3 契约；二态+I6 路由+越权 fail-loud；
            // 红先证两跑；变更档 = .trae/documents/20261017_模块0_f27WP-D终止与上级留言.md）
            'src/renderer/src/pages/agents/hooks/__tests__/useClusterTreeActions.test.tsx',
            // 2026-10-20 f27 WP-E（B2/IS2）集群树窗口容器（虚拟化）：大 N DOM ≤ 窗上限 + 滚动窗口推进 +
            // omitted 显式 + 空树/单节点边界；性能阈值未标定，仅记录实测（不作通过判定）。
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeViewport.f27e.test.tsx',
            // 2026-10-20 f27 WP-C：集群树入口按钮+呼吸态+面板外壳（C2 契约；灰/呼吸 data-attr +
            // 开关 + 阈值边界；红先证两跑；变更档 = .trae/documents/20261020_模块0_f27WP-C入口呼吸态与面板外壳.md）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx',
            // 2026-10-27 R9 T2 P-4：intent 桥 / 根相位 / ghost chip 接线（通道 A）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx',
            // 2026-10-27 R9 T3 H：根相位真实活跃源（topic loading）+ 历史 running 不钉 working（通道 A）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx',
            // 2026-10-27 R9 T3 H：跨回合 usage 装配纯函数（task block task_id 双形态 / origin / HUD 区间）
            'src/renderer/src/pages/agents/components/__tests__/ClusterUsageInstances.r9.test.ts',
            // 2026-10-27 R9 T3 H：真实活跃源 hook（不 mock store；loadingByTopic → isTopicRunning）
            'src/renderer/src/pages/agents/components/__tests__/ClusterRootTurnActive.r9.test.tsx',
            // 2026-10-27 R9 G-GATE（A+）：GUI 路径端到端契约（真实 store + 真实 root/ghost hooks →
            // loading/preparing → intent 揭示 working → start ghost→real → 文本进展 → 子节点终态 idle）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9e2e.test.tsx',
            // 2026-10-27 R9 G2-FIX：跨回合复用 usage 真实组件路径（真实 store/hooks/Panel/Canvas；
            // 块只有 metadata.rawMcpToolResponse 参数 ⇒ late fill 反应式 + 旧 created_at child 注入 + 归档不抛）
            'src/renderer/src/pages/agents/components/__tests__/ClusterUsageReuse.r9e2e.test.tsx',
            // 2026-10-20 f27 WP-B：集群树可视面板（F1 整树渲染 + 统计行 / F2 点进 navChain 完整）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreePanel.f27b1.test.tsx',
        'src/renderer/src/services/subagent/__tests__/clusterIso.test.ts',
            // 2026-10-21 f27 技术收尾：节点动作按钮接入（F3/F4 终止 + 上级留言 UI 二态/错误反馈；
            // 变更档 = .trae/documents/20261021_模块0_f27技术收尾节点动作与基准.md）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeActions.f27f.test.tsx',
            // 2026-10-22 f27 B6：F34 subagent.arbitration 叠加态徽标（不改 state / 6 桶）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeArbitration.f27b6.test.tsx',
            // 2026-10-22 f27 F6 Panel 全路径（真实 Panel → Iso → Viewport）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreePanelF6.f27f6.test.tsx',
            // 2026-10-23 f27 W1-β R0-2 红基线（V10.3 + H1~H4 契约必红；只新增测试，不改生产）
            // 契约来源 = test_reports/f27/v10_3_contract/{contract.md,fixtures.json,dom_anchors.json}
            'src/renderer/src/services/subagent/__tests__/R0RedH3Origin.r0red.test.ts',
            'src/renderer/src/pages/agents/hooks/__tests__/R0RedH2Terminate.r0red.test.tsx',
            'src/renderer/src/services/messageStreaming/callbacks/__tests__/R0RedF1Finish.r0red.test.ts',
            'src/renderer/src/pages/agents/components/__tests__/R0RedF2ClickV103.r0red.test.tsx',
            'src/renderer/src/services/subagent/__tests__/R0RedF4ParentSurface.r0red.test.ts',
            // 2026-10-23 f27 W1-β G0-r2 R0-2M 红基线（M13 共享终止记录，按 15 字段冻结集）
            // 契约来源 = test_reports/f27/v10_3_contract/m13/{contract.md,fixtures.json}
            'src/renderer/src/pages/agents/hooks/__tests__/R0M13TerminateRecord.r0m13.test.tsx',
            // 2026-10-23 f27 W1-β G1（状态真相组）预登记：R1-2 finish 证据门 / R1-4 状态集成
            // 证据域 = test_reports/f27/r1/**（G1 lead 单点登记；叶不得改本文件）
            'src/renderer/src/services/messageStreaming/callbacks/__tests__/R1FinishEvidence.r1.test.ts',
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeStateIntegration.r1.test.tsx',
            // 2026-10-24 f27 W1-β G2∥G3 预登记（主线程单点；组不得改本文件）
            // 证据域 = test_reports/f27/r2r3/**；计划 = 20261024_模块0_R2R3终止与回合治理批.md
            'src/renderer/src/pages/agents/components/__tests__/R2TerminationAtomic.r2.test.tsx',
            // 2026-10-25 R7：终止回执摘要 + TTL 自动消失。
            'src/renderer/src/pages/agents/components/__tests__/ReceiptAutoDismiss.r7.test.tsx',
            // 2026-10-25 R7：详情长文本折叠 / 展开全文。
            'src/renderer/src/pages/agents/components/__tests__/ReviewDrawerOverflow.r7.test.tsx',
            // 2026-10-25 R7：终止理由 / note 不覆盖真实汇报。
            'src/renderer/src/pages/agents/components/__tests__/NodeDetailTerminationReport.r7.test.tsx',
            // 2026-10-25 R7：真实 block decision vs 终止摘要来源标签。
            'src/renderer/src/pages/agents/components/__tests__/NodeDetailReportSource.r7.test.tsx',
            'src/renderer/src/pages/agents/hooks/__tests__/R2TerminateAction.r2.test.tsx',
            // 2026-10-25 R7：终止 record 同帧收敛父 SUBAGENT 块。
            'src/renderer/src/pages/agents/hooks/__tests__/R7TerminalBlockSync.test.tsx',
            // 2026-10-26 R8：terminal fact run 有效性 + live start replay 判定。
            'src/renderer/src/services/subagent/__tests__/terminalFacts.r8e4.test.ts',
            // 2026-11-20 R17-A3 W11：终态 commit 只读 mark（applied≤committed / commit_seq / 零副作用）
            'src/renderer/src/services/subagent/__tests__/commitMark.r17w11.test.tsx',
            'src/renderer/src/services/subagent/__tests__/R3TurnOrigin.r3.test.ts',
            'src/renderer/src/services/subagent/__tests__/R3GovernanceGroup.r3.test.ts',
            'src/renderer/src/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts',
            // 2026-10-24 f27 W1-β G4（视觉系统）预登记（主线程单点；组不得改本文件）
            'src/renderer/src/pages/agents/components/__tests__/R4CubeGrammar.r4.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R4CameraLayout.r4.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R4LabelMotion.r4.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R4CardJump.r4.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R4ArchiveGovernance.r4.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R4Hud.r4.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R4Integration.r4.test.tsx',
            // 2026-10-24 R5 视觉还原（人类裁决：全屏/尺寸/轴向必须几何可验）
            'src/renderer/src/pages/agents/components/__tests__/R5VisualFidelity.r5.test.tsx',
            // 2026-10-24 f27 R5 第二批（详情 / HUD / 标签 / 终止 / 背景）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeTurnMeta.r5b.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeDetail.r5b.test.tsx',
            // 2026-11-22 P5 renderer 收口叶 F：F02 detail_update 只读 mark（默认 OFF）
            'src/renderer/src/pages/agents/components/__tests__/detailUpdateMarks.f02.test.ts',
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeReuse.r5b.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R5bChrome.r5b.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R5bTerminationPortal.r5b.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/R5bBackground.r5b.test.tsx',
            // 2026-10-24 f27 R5 第三批 2B：回合回放（真历史生产 + 同面板只读回放）/
            // 浮窗拖拽·z 序·崩溃 Guard（主线程单点登记）
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeReplay.r5b2.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/ClusterTreeDragGuard.r5b2.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/Module12Alias.r0.test.ts',
            // f37 H-13b（2026-10-31）：Homura-s-gun 薄挂点（真实 Chromium）+ alias 守卫
            'src/renderer/src/pages/agents/components/__tests__/HsgEntry.h13b.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/HsgAlias.h13b.test.ts',
            'src/renderer/src/pages/agents/components/__tests__/R5GovernanceActions.r5e.test.tsx',
            // 2026-11-27 S1-GUI 补测叶（f702/f 未测 30 条补测；只加测试，不改产品语义）
            'src/renderer/src/pages/agents/components/__tests__/SemGuiBrandLaunch.f702.test.tsx',
            'src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/__tests__/SemGuiToolsRenderer.f702.test.tsx',
            'src/renderer/src/pages/home/Messages/__tests__/SemGuiMessageSelect.f702.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/SemGuiNavbarMeta.f702.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/SemGuiAgentStatus.f702.test.tsx',
            'src/renderer/src/pages/home/Inputbar/tools/__tests__/SemGuiInputbarTools.f702.test.tsx',
            'src/renderer/src/pages/home/Messages/__tests__/SemGuiMessageMenubar.f702.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/SemGuiBrandMark.f702.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/SemGuiSettingsButton.f702.test.tsx',
            'src/renderer/src/components/app/__tests__/SemGuiSidebar.f702.test.tsx',
            // 2026-11-27 S1-GUI app-shell 补测（GUI-039/040/041/051/074 AgentNavbar 隔离渲染；只加测试）
            'src/renderer/src/pages/agents/__tests__/SemGuiAgentNavbar.f702.test.tsx',
            // 2026-11-27 S2-GUI 补测叶（f702/f 黄 21 条补测；只加测试，不改产品语义）
            'src/renderer/src/components/Eureka/__tests__/SemGuiEurekaProbe.f702.test.tsx',
            'src/renderer/src/components/Eureka/__tests__/SemGuiEurekaMigrationDialog.f702.test.tsx',
            // 2026-12-02 f44 F44-A3：本地降级模型横幅（无标准 provider 可见 / 有则消失；红先证）
            'src/renderer/src/components/Eureka/__tests__/ModelFallbackBanner.test.tsx',
            // 2026-12-14 初始化白屏修复 + 真实进度演出（真 Chromium 渲染，红先证→绿）
            'src/renderer/src/components/Eureka/__tests__/EurekaProjectInitPerformance.browser.test.tsx',
            'src/renderer/src/pages/settings/__tests__/SemGuiEurekaConfigSettings.f702.test.tsx',
            'src/renderer/src/pages/settings/__tests__/SemGuiProkaryonSettings.f702.test.tsx',
            // 2026-12-05 模块8 PDF 浏览：真实 Chromium 渲染（module8/browser-tests 暂存件；
            // 非 .test/.spec 后缀 → 不进 module8 jsdom glob；经 server.fs.allow 放行后纳入本 project）
            '../modules/模块8_IDE协同面/browser-tests/pdfBrowser.live.tsx',
            // 2026-12-08 模块8 AI 头像兜底（人类授权追加）：avatar 渲染测试合规迁入 renderer-browser
            //（§4.8 jsdom 环境级不可用于渲染组件）；同族补修 MessageAnchorLine 迷你头像兜底。
            'src/renderer/src/pages/home/Messages/__tests__/MessageHeader.avatar.test.tsx',
            'src/renderer/src/pages/home/Messages/__tests__/MessageAnchorLine.avatar.test.tsx',
            'src/renderer/src/pages/agents/components/__tests__/ContextUsageCup.browser.tsx',
          ]
        }
      },
      // 脚本单元测试配置
      {
        extends: true,
        test: {
          name: 'scripts',
          environment: 'node',
          include: ['scripts/**/*.{test,spec}.{ts,tsx}', 'scripts/**/__tests__/**/*.{test,spec}.{ts,tsx}'],
          benchmark: {
            include: ['scripts/**/*.bench.{ts,tsx}', 'scripts/**/__tests__/**/*.bench.{ts,tsx}']
          }
        }
      },
      // aiCore 包单元测试配置
      {
        extends: 'packages/aiCore/vitest.config.ts',
        test: {
          name: 'aiCore',
          environment: 'node',
          include: [
            'packages/aiCore/**/*.{test,spec}.{ts,tsx}',
            'packages/aiCore/**/__tests__/**/*.{test,spec}.{ts,tsx}'
          ],
          benchmark: {
            include: ['packages/aiCore/**/*.bench.{ts,tsx}', 'packages/aiCore/**/__tests__/**/*.bench.{ts,tsx}']
          }
        }
      },
      // shared 包单元测试配置
      {
        extends: true,
        resolve: {
          alias: {
            '@shared': resolve('packages/shared')
          }
        },
        test: {
          name: 'shared',
          environment: 'node',
          include: [
            'packages/shared/**/*.{test,spec}.{ts,tsx}',
            'packages/shared/**/__tests__/**/*.{test,spec}.{ts,tsx}'
          ],
          benchmark: {
            include: ['packages/shared/**/*.bench.{ts,tsx}', 'packages/shared/**/__tests__/**/*.bench.{ts,tsx}']
          }
        }
      }
    ],
    // 全局共享配置
    globals: true,
    setupFiles: [],
    exclude: ['**/node_modules/**', '**/dist/**', '**/out/**', '**/build/**'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html', 'lcov', 'text-summary'],
      exclude: [
        '**/node_modules/**',
        '**/dist/**',
        '**/out/**',
        '**/build/**',
        '**/coverage/**',
        '**/tests/**',
        '**/.yarn/**',
        '**/.cursor/**',
        '**/.vscode/**',
        '**/.github/**',
        '**/.husky/**',
        '**/*.d.ts',
        '**/types/**',
        '**/__tests__/**',
        '**/*.{test,spec}.{ts,tsx}',
        '**/*.config.{js,ts}'
      ]
    },
    testTimeout: 20000,
    pool: 'threads',
    poolOptions: {
      threads: {
        singleThread: false
      }
    }
  }
})
