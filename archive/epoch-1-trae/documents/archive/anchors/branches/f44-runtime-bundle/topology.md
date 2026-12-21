# f44 · Runtime Bundle · 结构面（topology.md）

## 一、工作图

```mermaid
flowchart TD
  ROOT["f44 root（运行时随包 + 本地降级）"]
  A["F44-A 本地模型运行时/降级 provider/横幅/工具审计"]
  B["F44-B 三层根 + Runtime Resolver/Doctor 设计"]
  C["F44-C 22 skill 一般化 + 红先证"]
  D["F44-D 独立验证（通道 A + live）"]
  E["F44-E 打包（defer，仅设计）"]
  ROOT --> A
  ROOT --> B
  ROOT --> C
  A --> D
  B --> D
  C --> D
  D --> E
```

## 二、工作包（点级矩阵）

| WP | 写面 | 装置 | 依赖 | 独立闭合判据 |
|---|---|---|---|---|
| **F44-A** 本地模型运行时 | `src/main/services/EurekaLocalModelService.ts`（新）、`eurekaLocalModelIpc.ts`（新）、`src/main/index.ts`、`src/preload/index.ts`、渲染层 `ModelFallbackBanner.tsx`/`useLocalModelFallback.ts`、`EurekaAgentService.ts`、`modules/模块i` provider 接线 | 本机 llama-server（CPU/CUDA/Vulkan） | 模型 Q3_K_M、llama.cpp 二进制 | FC1/FC2/FC3 |
| **F44-B** 三层根/Resolver/Doctor | `ledger/runtime_architecture.md`（新）、`src/main/services/runtime/runtimePaths.ts`（新）+ 测试、`runtime-manifest.example.json` | 无（纯设计/纯函数） | F702 1-01a/c、`.nodejs`、`resources` | FC4 |
| **F44-C** 技能一般化 | `.eureka/skills/**`（22 skill）+ 测试 `test_reports/f44/c/**` | 无 | 审计结果 | FC5 |
| **F44-D** 独立验证 | `test_reports/f44/d/**` | 真 llama-server + 真 kernel/bridge + renderer | A/B/C | FC6 |
| **F44-E** 打包（defer） | `ledger/packaging_plan.md`（设计） | 无 | D | 设计档 |

## 三、冲突图 / 独立集

- **F44-A**：Cherry 主进程/preload/渲染层 + kernel provider；**不碰** `.eureka/skills`、`src/main/services/runtime/**`（B 的纯函数路径）。
- **F44-B**：只写 `ledger/**` + `src/main/services/runtime/runtimePaths.ts` + 测试；**不碰** A 的 service/IPC/横幅。
- **F44-C**：只写 `.eureka/skills/**` + 测试；与 A/B 无文件交叠。
- **MIS-1（波 1）**：`{F44-A, F44-B, F44-C}` 三路并行（写面不相交）。
- **MIS-2（波 2）**：`{F44-D}`（独立验证，非实现者）。
- **MIS-3（波 3）**：`{F44-E}`（打包设计，defer）。

## 四、调度

| 共享面 | 涉及 | 调度 |
|---|---|---|
| Cherry 主进程 | A（service/IPC/preload/index/EurekaAgentService）；B（`runtimePaths.ts` 纯函数） | 文件级隔离；A 不得改 `runtimePaths.ts`；B 不得改 A 文件 |
| 渲染层 | A（banner/hook）；f29 W6（MadokaSwitch/init） | 文件级隔离；A 新文件为主 |
| kernel provider | A（`modules/模块i` / `EurekaAgentService`） | 与 f29 W6 的 per-session root 兼容；不重写 prompt_assembly |
| `.eureka/skills` | C | 独占；D 只读 |
| 本机 llama-server | A/D | A 实现；D 独立起停（随机端口，不碰共享核/桥） |

## 五、回退

- A：移除新 service/IPC/banner/provider 接线，恢复“无本地降级”；模型/二进制保留在 `resources` 不生效。
- B：删除设计档与 `runtimePaths.ts`。
- C：逐 skill 反向；保留审计前的副本（`.trae/documents/archive/20261202_skills_pre/`）。
- D：证据保留，不改产品。
- E：设计档删除。
