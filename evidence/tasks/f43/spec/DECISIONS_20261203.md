# f43 · 人类裁决与执行拓扑（2026-12-03）

- 权威：`.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md`；采纳 `test_reports/f43/spec/GUIDE_ADOPTION.md`
- 人类裁决（本轮）：
  1. **人类 bat = 预构建/preview 壳（A）**；dev/agent 保留 dev+HMR。理由：与打包同构，避开 Vite dev 现场转译（62–73s），使 bat 与 packaged Step 1 一致且快。
  2. **现在启动 F44 packaging（补齐打包运行时）**：Python 运行时、`modules/模块0_核适配层`、`modules/模块i_EurekaProkaryon`、sidecar 落点、f44 本地模型 runtime；否则 packaged eureka 预热/点击 = blocked。
  3. dev-306（f34 G6）已 UNDECIDABLE，释放；**dev-307（f34 G6 FINAL B）仍 IN USE（03:10 启动，human-approved 15min），f43 不碰，重测等它结束。**
  4. Step 1 的 95s 是 dev-306/dev-307 争用下上界，不是干净基线；干净 n≥21 待 dev-307 结束后测。
- 当前拓扑：
  - Track S（速度）：bat 预构建/preview + P3 chatbox-only + P0b 首屏（dev 侧 optimizeDeps 作为 B 保留项）
  - Track A（架构）：P1 已完 → P2a kernel provider / P2b bridge provider → P3 三入口+预热 → P4 按钮/动画 → P5 分段测量
  - Track F44（打包）：F7 审计已完成 → 打包运行时治理（P0 设计/配置 → 构建 → packaged 验证）
  - Track V（验证）：每阶段红先证 + 适配器 + 回归；dev-307 结束后的干净窗口测 Step1/Step2
- 写面隔离：
  - `start_dev.py` 单写者（P0b/P3 速度线）
  - `OpenCodeKernelManager.ts`（P2a）/ `BridgeProcessManager.ts`（P2b）
  - `electron-builder.yml` + `scripts/before-pack.js` + runtime resolve（F44）
  - `EurekaRuntimeManager.ts`/`ipc.ts`/`preload`（P1 已完，P3 接线）
  - renderer App/AgentPage/AgentNavbar/blackboxHost/Router/init（P0b）
- 协调：dev-307 在飞，暂停重测量与重构建；只做只读/代码/单元测试。
