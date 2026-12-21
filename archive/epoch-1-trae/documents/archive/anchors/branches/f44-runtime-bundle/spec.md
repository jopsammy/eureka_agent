# f44 · Runtime Bundle（运行时随包 + 本地降级模型）· 定形面（spec.md）

> **锚位**：四锚之定形面；结构=`topology.md` / 执行=`tasks.md` / 证据=`checklist.md`；同目录 `note.md`。
> **上游**：人类 2026-12-02 裁决（Q3_K_M 焊入、仅本地无网络兜底、GPU 优先 CUDA→Vulkan→CPU、eureka 工具 best-effort 全开仅警告、打包后置、22 skill 全一般化）；F702 PKG 1-01a/1-01c 证据；f29 W6 工程仓初始化/热加载。
> **定位**：产品化运行时层与本地降级模型；不是完整安装包批次（打包/签名/体积后置）。

## 〇、Why

目标：非 IT 用户双击安装后，无需自装 Python/Node/Git，即可运行 eureka；无 API key 时自动使用本地 Q3_K_M 降级对话；有 GPU 优先 GPU，无 GPU 回落 CPU；同时不阻碍专业用户替换运行时。

## 一、不变量

| # | 不变量 |
|---|---|
| J1 | **三层根**：`appRoot`（代码/运行时/模板，只读）、`projectRoot`（用户工程仓，可写）、`runtimeRoot`（`resources/runtime`）。不得把应用根当工程根。 |
| J2 | **默认 bundled**：Python/Node/Git/llama.cpp 随包；专业用户可 `system` / `hybrid` 覆盖；**只注入 agent 子进程 / 服务 spawn env，不改全局 PATH**。 |
| J3 | **仅本地降级**：Q3_K_M（sha256 `590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0`，Apache-2.0）；**不做网络兜底**。 |
| J4 | **GPU 优先**：`CUDA → Vulkan → CPU` 三后端随包；有 GPU 优先 `-ngl` 卸载，失败/无 GPU 回落 CPU；统一使用 Q3_K_M。 |
| J5 | **降级工具 best-effort**：eureka 工具全部开放，仅警告 + 审计；不静默隐藏工具；0.5B 误操作风险由人类接受。 |
| J6 | **技能一般化**：`.eureka/skills` 22 个全部通过“无硬编码 eureka 仓操作性路径”测试；X1=任意 AC 项目锚点净化；eureka-migration=任意项目 legacy→.eureka。 |
| J7 | **平台不写死**：Windows x64 设计优先，但路径/二进制/manifest 用 `path.join` + 平台键；macOS/Linux 后置不返工。 |
| J8 | **双通道**：任何行为面变更须通道 A（机械化）+ 通道 B（MDLT/live）；红先证两跑；打包/签名后置。 |

## 二、组件

| 代号 | 组件 | 落点（planned） |
|---|---|---|
| **F44-R** | Runtime Resolver / Runtime Doctor（bundled/system/hybrid、路径解析、manifest） | 主进程 + 设置 UI（设计先行） |
| **F44-M** | 本地模型运行时（llama-server 三后端、Q3_K_M、OpenAI 兼容 provider、生命周期） | 主进程 + preload + kernel provider |
| **F44-B** | 降级横幅（chatbox + eureka，持续提醒 + 去配置） | 渲染层全局 |
| **F44-A** | 降级工具审计（工具全开 + 警告 + 审计） | kernel / 主进程 |
| **F44-S** | 技能一般化（22 个 + 红先证测试） | `.eureka/skills/**` |
| **F44-O** | 首启 onboarding（工程仓/初始化/模型选择/Runtime Doctor；承接 f29 W6 + FC13 UI） | 渲染层 + 主进程 |
| **F44-P** | 打包（defer；仅设计 manifest/路径） | electron-builder（后置） |

## 三、闭合判据

| # | 判据 | 证据 |
|---|---|---|
| **FC1** | **本地模型运行时**：Q3_K_M 可由 `llama-server` 启动；探测 CUDA→Vulkan→CPU；OpenAI 兼容 `/v1/chat/completions` 可用；chatbox 与 eureka 都能走同一本地服务；服务崩溃可重启/回落 CPU。 | 单测 + live（CPU 必测；GPU 若可用则测）+ 进程/端口/健康证据 |
| **FC2** | **降级默认与横幅**：无标准 provider 时自动本地降级；chatbox 与 eureka 均显示持续横幅（模式 GPU/CPU + “去配置标准模型”按钮）；配置标准模型后横幅消失。 | 组件单测 + live DOM + 状态机证据 |
| **FC3** | **降级工具 best-effort**：eureka 工具全部可用；每次工具调用有 `degraded=true` 审计；失败只返回 typed error，不静默；警告可见。 | kernel 单测 + live 工具调用 + 审计事件 |
| **FC4** | **运行时三层根/Resolver**：`appRoot/projectRoot/runtimeRoot` 解析正确；`bundled/system/hybrid` 可切；不修改全局 PATH；Runtime Doctor 契约/manifest 落盘。 | 纯函数单测 + 设计档 + 红先证 |
| **FC5** | **技能一般化**：22/22 通过“无硬编码 eureka 仓操作性路径”测试；X1/eureka-migration 语义正确；红先证（故意植入硬编码 → FAIL）。 | 扫描测试 green+red + 抽样读证 |
| **FC6** | **验证**：通道 A 全绿 + 通道 B/live（本地模型对话、热加载、初始化、降级横幅、工具审计）；i5-8265U/E3-1230 v3 benchmark 包可复现；无 FAIL。 | `test_reports/f44/**` |

## 四、接口（planned）

- **本地模型服务**：`http://127.0.0.1:<port>/v1`，model id `qwen2.5-0.5b-instruct-q3_k_m`；状态 `{running, backend, port, model, pid, degraded}`。
- **preload**：`window.api.eurekaLocalModel.{status,ensure,stop,restart,probe}`（内部 IPC，字面量通道）。
- **kernel**：`EUREKA_MODEL_REF` / provider base URL 指向本地服务；degraded 标志随 session metadata / 事件传递。
- **runtime manifest**：`runtime/manifest.json`（组件、版本、sha256、license、平台键）。

## 五、红线

- 不写 `public/`、不直接改 `.trae/rules`、不在本批做完整安装包/签名。
- 不改全局 PATH；不杀共享核/桥/他路进程；测试无可见窗口、≤5min、无无界循环。
- 0.5B 工具全开是**人类已接受风险**；只警告 + 审计，不静默阻断、不伪造成功。
- 技能改写不得破坏 `.opencode/skills` 源副本语义（本批只改 `.eureka/skills`；镜像另登记）。

## 六、风险

| 风险 | 缓解 |
|---|---|
| 0.5B 工具误操作 | 审计 + 警告 + typed error；人类已接受 |
| E3-1230 v3 达不到 20 tps | Q3_K_M 估算 15–18；真机 benchmark 包；按“可用降级”而非 20 tps 承诺 |
| CUDA/Vulkan/CPU 三后端包体/测试矩阵 | Runtime Doctor 选择 + 回落；manifest 固定版本/sha |
| 无网络兜底 | 横幅明确“本地降级”；失败只引导配置标准模型 |
| 打包后置导致路径返工 | J7：设计阶段即用平台键/`path.join`/manifest，不写死绝对路径 |
