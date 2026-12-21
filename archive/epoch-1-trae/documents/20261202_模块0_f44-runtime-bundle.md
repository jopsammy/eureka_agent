---
timestamp: "2026-12-02 00:00:00"
issue_id: "模块0-20261202-02"
status: "分析中"
related_files:
  - "d:/eureka_agent/.trae/specs/f44-runtime-bundle/spec.md"
  - "d:/eureka_agent/.trae/specs/f44-runtime-bundle/topology.md"
  - "d:/eureka_agent/.trae/specs/f44-runtime-bundle/tasks.md"
  - "d:/eureka_agent/.trae/specs/f44-runtime-bundle/checklist.md"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/EurekaLocalModelService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/Eureka/ModelFallbackBanner.tsx"
  - "d:/eureka_agent/.eureka/skills/**"
affected_modules: ["模块0", "模块i", "模块8", "模块16"]
---

# f44 Runtime Bundle：运行时随包 + 本地降级模型

> 先写后改（rules-6）。上游：人类 2026-12-02 裁决；F702 PKG 1-01a/c；f29 W6；本机 Qwen2.5-0.5B 量化 benchmark。

## 第一章：问题分析

- 新电脑只装安装包时，缺少 Python/Node/Git/核桥运行时；`.eureka` 模板未随包；无 API key 时无可用模型。
- 现有 F702 1-01c 已证明 embeddable CPython 3.13.5 可在无系统 Python 下跑桥 `/healthz` 200；`.nodejs` 已有便携 Node；但未接入产品路径。
- 本机量化实测：Q3_K_M 速度/质量最佳折中（48.8 t/s on Ryzen 4C；PPL +7.9%）；i5/E3 估算 20–25 / 15–18 tps。
- 22 skill 中 4 个含 eureka 仓操作性硬编码（G2/G3/X1/eureka-migration 部分），3 个仅历史示例，7 个需路径约定。

## 第二章：修复方案

- **本地模型**：llama-server + Q3_K_M（sha256 `590D2479…1469D0`，Apache-2.0）；CUDA→Vulkan→CPU 探测；OpenAI 兼容 provider；chatbox/eureka 共用；无网络兜底；降级横幅。
- **降级工具**：全部开放，仅警告 + 审计（人类已接受风险）。
- **运行时**：appRoot/projectRoot/runtimeRoot；bundled/system/hybrid；Runtime Doctor；CPython+模块树、Node、Git、llama.cpp 随包（打包后置）。
- **技能**：22 个全部一般化；X1 任意 AC 项目锚点净化；eureka-migration 任意项目 legacy→.eureka。

## 第三章：实现步骤

- [ ] W1-A 本地模型运行时 + 横幅 + 审计。
- [ ] W1-B 三层根/Resolver/Doctor 设计 + `runtimePaths` 纯函数。
- [ ] W1-C 22 skill 一般化 + 扫描红先证。
- [ ] W2-D 独立验证（通道 A + live）。
- [ ] W3-E 打包设计（defer）。

## 第四章：预期效果 / 回滚

- 预期：新机无 key 也能本地对话；有 GPU 优先；eureka 工具 best-effort；22 skill 可移植；运行时路径不写死平台。
- 回滚：关闭本地降级（A）；删除设计档（B）；逐 skill 反向（C）；打包设计删除（E）。证据保留。

## 第五章：实际结果（2026-12-02）

- **F44-A**：`resources/runtime/**`（Q3_K_M + cpu/cuda/vulkan，≈1.41GB，gitignore）；`EurekaLocalModelService`；CPU/Vulkan 真机 live（health/chat 200；Vulkan `-ngl 99`、`layer 0 assigned to Vulkan0`；CUDA none）；49 tests + FC1/2/3 红先证；无标准 provider 注入 `eureka-local`；`ModelFallbackBanner` 全局；工具 `degraded=true` 审计。
- **F44-A2**：hydration 竞态修复（provider-settled gate；18 tests + 红先证）。
- **F44-B**：`runtime_architecture.md` + `runtime-manifest.example.json` + `runtimePaths.ts`（18 tests + 变异体红先证）。
- **F44-C**：22/22 skill 扫描 PASS（105/105 文件），9 改，13 复核；RED 双跑 + 独立复核。
- **F44-D/D2/D3**：FC1 PASS（CPU/Vulkan/真 dev 服务/chatbox）；FC2 PASS；FC3 PASS（真 eureka `read` 审计，成功/失败两路）；FC4 PASS；FC5 PASS；**FC6 PASS**（全隔离私有核 A→B 热加载 + 逐轮切根 + RED 无 location）；f29 W6 回归 39/39；benchmark 包自测 PASS（CPU 53.14 t/s）。
- **三值**：FC1–FC6 = PASS；**f44 = 程序级闭合（packaging defer）**；不宣称打包/目标机数据完成。
- **残余（accepted）**：F44-E 打包设计 defer；i5/E3 目标机数据；字面 UI `/agents` 点击；X1 T1 有界化；manifest TODO；`.nodejs` 解压不完整；audit 路径打包后 userData；traceAggregator 既有类型错误。
