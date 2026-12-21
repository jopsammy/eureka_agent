# f43 · EXECUTION_GUIDE 采纳与执行线程登记（2026-12-02）

> 权威来源：`.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md`（le louch-a / schneizel-b 四轮协商收敛稿，人类 2026-12-02 指定「根据指导文档继续任务」）。**本文件是执行线程的采纳登记，不替代指导文档。**

## 一、人类四条意图（最高优先级，逐字）

1. 分裂开两步测量启动时间，但仍无所不用其极优化启动速度。
2. 启动后（打包/py/bat）均开始预热。
3. 左上角按钮完整承担包括核桥唤起的语义。
4. 启动演出动画按人类意图顺延适配。

不可让渡：不得用窗口出现/进程存在/动画结束/RC=0/phase=idle 冒充 `eureka_ready`；不得藏等待冒充消除；未测前不写 chatbox 20s / packaged cold 结论。

## 二、F7 打包运行时审计（执行线程第一步；最高风险）

- 审计对象：`cherry-studio-v1.9/electron-builder.yml`、`package.json`、`f44-runtime-bundle` 产物、`modules/模块0_核适配层`、`modules/模块i_EurekaProkaryon`、sidecar 路径、Python 运行时。
- **当前结论（已核）**：`electron-builder.yml` 的 `extraResources` **未**包含 Python 运行时、`modules/模块0_核适配层` 模块树、`modules/模块i_EurekaProkaryon`、sidecar 路径；文件内注释明确「桥为 Python 进程，模块树与 Python 运行时随包布局尚未定档——属打包设计分叉，须人类打包批确认后追加 extraResources；本节不自行改」。`cherry-studio-v1.9` 树内未发现 `python(.exe)` 随包资产。
- **判定**：**packaged prewarm = `blocked`（打包运行时缺失）**；不得假装成功。dev / py / bat 路径可继续；packaged 预热待 F44 packaging 落地后重判。
- 需在 P0 报告中逐项列出「应随包文件清单 / 当前是否在包 / 缺口」，并给出补齐建议（不自行改 electron-builder.yml）。

## 三、执行线程采纳的 [V] 默认（指导文档建议；如出现新分叉再呈裁）

| [V] | 采纳 |
|---|---|
| 1 新主进程 `EurekaRuntimeManager` + IPC | 采纳（指导文档核心；按 §5 接口/§4.2 事件） |
| 2 自动预热默认 | ≥16GB 默认开；低内存 deferred/询问；`EUREKA_PREWARM=0` 可关 |
| 3 dev 桥 ownership 切换 | 采纳 on-demand；`EUREKA_BRIDGE_ON_DEMAND=0` 回退旧行为；共享桥只 attach |
| 4 packaged 运行时打包 | **F7 已判缺失 → packaged prewarm=blocked**；补齐走 F44 packaging 批（需人类另立/授权） |
| 5 MadokaPhase/动画 | 3.15s 从 `eureka_ready` 起算；prewarm indicator 独立；不改 MadokaPhase |
| 6 点击 SLA | 候选：Step 1 chatbox dev ≤20s（优先压）、Step 2 warm click 功能 ≤3s、cold click 15–40s；实测 n≥21，尾部 n≥100 后续 |
| 7 IPC/schema 公共契约 | 先 dev 侧；成公共契约再走 s0601，不直改 public/ |

## 四、执行顺序（指导文档 §10.2）

```
P0 埋点 + F7 + chatbox-only 基线（串行，先做；不改行为）
  → P1 EurekaRuntimeManager 接口/单飞/IPC/事件（串行）
      → P2a kernel provider（并行）
      → P2b bridge provider（并行）
          → P3 三入口 chatbox-only + 预热触发（依赖 P1/P2）
          → P4 按钮/动画适配（依赖 P1；与 P3 可并行）
              → P5 分段测量/回归/验收
```

## 五、写面

以指导文档 §10.1 为准；超出需 [V]。禁写：`public/**`（除非 s0601）、`.eureka/rules/**`、`AGENTS.md`、`current-note.md`（主线程写）、未列名 cherry 文件。

## 六、回滚开关

`EUREKA_LAZY_RUNTIME=0` / `EUREKA_PREWARM=0` / `EUREKA_BRIDGE_ON_DEMAND=0` / `EUREKA_KERNEL_ON_DEMAND=0` / `EUREKA_TARGET=chatbox|eureka|full`。

## 七、当前断面

- 旧 f43 的端口鲁棒性 / 启动窗口 / bringup 事件 / S1-S5 性能工作保留为底座与证据；**新架构以本指导文档为准**，两步测量替代旧的单一 warm/cold 口径。
- 下一步：P0（F7 + F1-F8 核对 + 事件契约 + chatbox_ready 埋点 + chatbox-only Step 1 基线）。
