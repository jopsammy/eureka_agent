# f44 · Runtime Bundle · note（三段交接）

## 一、工程过程

1. 人类 2026-12-02 裁决：Q3_K_M 焊入、仅本地无网络兜底、GPU 优先 CUDA→Vulkan→CPU、eureka 工具 best-effort 全开仅警告、打包后置、22 skill 全一般化、新支线 f44。
2. 本机 benchmark：Qwen2.5-0.5B 各量化；Q3_K_M 48.8 t/s（Ryzen 4C）、PPL +7.9%；i5/E3 估算 20–25 / 15–18。
3. 落四锚 + 变更档；W1 三叶并行（A/B/C）。

## 二、交接状态（W1 回填）

| 项 | 三值 | 依据 |
|---|---|---|
| F44-A 本地模型运行时 | 实现完成；A 面 PASS | `test_reports/f44/a/REPORT.md`；CPU/Vulkan live；49 测试 + 红先证 |
| F44-B 三层根/Resolver | 实现完成；FC4 局部 | `test_reports/f44/b/REPORT.md`；18 测试 + 变异体红先证 |
| F44-C 技能一般化 | 实现完成；FC5 PASS | `test_reports/f44/c/REPORT.md`；22/22 + 红先证 + 独立复核 |
| F44-D/D2/D3 独立验证 | 已完成 | D2/D3 补口后 FC1–FC6 PASS（见下两行；`f44/d`、`d2`、`d3`） |
| F44-A2 R5 修复 | 已完成 | `test_reports/f44/a/hydration_race/**`；18 tests + 红先证 |
| F44-D2 补口 | 已完成 | `test_reports/f44/d2/**`；FC3 live PASS、chatbox PASS、R5 PASS |
| F44-D3 热加载 | 已完成 | `test_reports/f44/d3/**`；私有核 A→B 热加载 + 逐轮切根 + RED |
| F44-E 打包设计 | 设计完成（执行 defer） | `ledger/packaging_plan.md` |
| FC1/FC2/FC3/FC4/FC5/FC6 | **PASS** | D/D2/D3 |
| f44 | **程序级闭合（packaging defer）** | 接受残余；不宣称打包/目标机数据完成 |

### W2 残余（已处置/保留）
- R5 hydration 竞态：标准 provider 在场仍可能启动本地 llama（`useLocalModelFallback.ts:97-126`）→ **已修（A2）**。
- R1 FC3 live / R2 UI 回合 / R3 热加载 live → **已补（D2/D3；热加载 PASS）**。
- R4 目标机 benchmark 数据待 i5/E3 真机。
- R6 manifest TODO；R7 `.nodejs` 解压不完整；R8 traceAggregator 既有类型错误。
- `.opencode/skills` 镜像未同步（本批只改 `.eureka/skills`；双本一致另批）。

### W1 残余（已处置/保留）
- 端到端（真核/桥/渲染层 chatbox+eureka 路由、live DOM 横幅、真实工具审计链）**已由 D/D2/D3 处置**（见上）。
- 审计路径打包后建议 `app.getPath('userData')`（现有 env 覆盖）。
- `.nodejs/...-win-x64/` 解压目录不完整（无 node.exe），打包从 zip 重建。
- X1 selftest T1 全仓 >5min（有界 `--root` 已 23 组/135 断言/0 失败，待 T1 有界化）。

## 三、接续入口 / 回退

- 接续：F44-O 首启 onboarding（工程仓选择/初始化/模型选择/Runtime Doctor，承接 f29 W6 FC13）；F44-E 打包执行（待人类确认签名/体积/窗口）；i5/E3 目标机 benchmark。
- 回退：见 topology §五。
- **f44 program-level 闭合（packaging defer）**；不宣称打包/目标机数据完成。
