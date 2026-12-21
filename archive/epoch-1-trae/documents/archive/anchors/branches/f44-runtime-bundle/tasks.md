# f44 · Runtime Bundle · 执行面（tasks.md）

## 一、波次

| 波次 | [P]组 | 成员 | 装置/约束 |
|---|---|---|---|
| W1 | B1（3 路） | F44-A 本地模型运行时 / F44-B 三层根设计 / F44-C 技能一般化 | A 本机 llama-server；B 纯设计/纯函数；C 纯文本；写面不相交 |
| W2 | B2（1 路） | F44-D 独立验证 | 真 llama-server + 真 kernel/bridge + renderer；非实现者 |
| W3 | B3（1 路） | F44-A2 竞态修复 / F44-D2/D3 补口 / F44-E 打包设计 | 补口与设计档；不执行安装包 |

## 二、任务清单

- [x] **F44-A**：`EurekaLocalModelService`（Q3_K_M、CUDA/Vulkan/CPU 探测、`llama-server` 生命周期、OpenAI 兼容 provider）；`ModelFallbackBanner`（chatbox+eureka）；eureka 工具全开 + 警告 + 审计；单测/红先证。
- [x] **F44-B**：`appRoot/projectRoot/runtimeRoot` 契约；`RuntimeResolver` 模式 `bundled/system/hybrid`；`runtime-manifest.example.json`；`Runtime Doctor` 契约；`runtimePaths.ts` 纯函数 + 测试。
- [x] **F44-C**：22 skill 一般化；X1 任意 AC 项目锚点净化；eureka-migration 任意项目迁移；`test_generality` 红先证。
- [x] **F44-D**：通道 A 汇总 + live（本地模型 CPU/GPU、横幅、工具审计、热加载）；f29 W6 回归；i5/E3 benchmark 包；四值结论。
- [x] **F44-E**：打包设计（defer）：`runtime/manifest.json`、`extraResources` 布局、CUDA/Vulkan/CPU/Node/Git/Python 清单；不执行完整安装包。

## 三、双通道计划

| WP | 通道 A | 通道 B/live |
|---|---|---|
| A | backend 选择/端口/健康/模型路径/banner/provider 单测 + 红先证 | 真 `llama-server` `/v1/chat/completions`；chatbox/eureka 各一条；GPU 若可用 |
| B | `runtimePaths` 纯函数单测 + 红先证 | 设计档对照 F702 1-01c/`.nodejs`/`resources` |
| C | 22 skill 扫描测试 green+red | 抽样 skill 在临时工程仓可读/可执行 |
| D | 汇总 + 过饱和审计 | 真环境逐项；i5/E3 benchmark 包 |

## 四、委派台账

| 阶段 | [P]组 | subagent_type | 任务包 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| F44-A | B1 | `general` | 本地模型运行时 | 代码 + 单测 + live | `test_reports/f44/a/` | `ses_dca2a2d32ffeDDSC4rzRK7056f`（父）；A1=`ses_dca24e54cffeN38tzhaNsHQzFI` / A2=`ses_dca1890e4ffeD6cdx9h4zGoa8W` / A3=`ses_dca24aaadffeTB9vI1Wdo1U57z` / A4=`ses_dca0c62d3ffec4D0wMmJye5wzv` | **实现完成；FC1/FC2/FC3 A 面 PASS；端到端 F44-D** |
| F44-B | B1 | `general` | 三层根/Resolver 设计 | 设计档 + 纯函数 + 测试 | `test_reports/f44/b/` | 缺失/当前不可判定（单闭包未下拉） | **实现完成；FC4 局部达成（18 测试 + 红先证）；全局待 D** |
| F44-C | B1 | `general` | 22 skill 一般化 | 改写 + 扫描测试 | `test_reports/f44/c/` | `ses_dca29d54fffenZYdhZ0z1Q30bf`（父）；叶1=`ses_dca25789dffePl5C4fyoE3NOP4` / 叶2=`ses_dca256107ffehaIN5e3YG5Xzpw` / 叶3=`ses_dca254482ffe9HpkQUKggXKZ7s` / 叶4=`ses_dca2524a2ffeQYgIIWFqNV5RQf` / 复核=`ses_dca1c3e65ffe3b8akODXzgu6A0` | **实现完成；FC5 22/22 PASS + 红先证** |
| F44-D | B2 | `general` | 独立验证 | 证据 + 报告 | `test_reports/f44/d/` | `ses_dc9fd0b69ffebslkVv24gAzwKA` | **已完成：FC1–FC6 PASS（W3；D2/D3 补口）** |
| F44-E | B3 | `general` | 打包设计 | 设计档 | `test_reports/f44/e/` | 主线程（非subagent） | **设计完成（`ledger/packaging_plan.md`）；执行 defer** |

### W2 执行记录（F44-D 独立验证，2026-12-02，append-only）

- **FC1 PASS**：A 面 49 + FC4 18 独立复跑；CPU/Vulkan live（health/chat 200，Vulkan `-ngl 99`、`layer 0 assigned to Vulkan0`；CUDA none）；真 dev-250 主进程服务 `running vulkan@11822 pid29624`；无标准 provider → 默认 `eureka-local`、端点 200 中文。**UI chatbox/eureka 实际回合 = UNDECIDABLE**（dev-250 assistant-model 绑定错误）。
- **FC2 PASS**：live DOM 双态互逆（无标准 → banner 可见 `mode=vulkan` + 配置按钮；配标准 → 消失）。
- **FC3 PASS（单元+代码）/ live BLOCKED**：真 eureka 会话工具调用→审计落盘未驱动（需隔离无标准 provider + eureka 回合 + 工具调用）。
- **FC4 PASS**：18/18 + 变异体 2 failed/16 passed；设计档/manifest 核对。
- **FC5 PASS**：22/22 扫描 + 5 pytest；独立 RED 植入 `D:\eureka_agent\modules` → FAIL、移除 → PASS。
- **f29 W6 回归 39/39 PASS**；**benchmark 包自测 PASS**（CPU 53.14 t/s，`test_reports/f44/d/benchmark_package/`）。
- **W2 三值（历史）**：FC6 = BLOCKED（复合未全绿：FC3 live + 热加载 live）；f44 未闭合（后由 W3 补口升 PASS）。
- **观察（R5）**：标准 provider 在场时本地 llama 仍被起（hydration 竞态，`useLocalModelFallback.ts:97-126`）→ 派 F44-A2 修。
- 安全：共享核 23336 / 桥 8770 / 人类 Cherry 23333 未触；dev-250 已 stop；无 llama 残留。

### W3 补口记录（F44-A2 + D2 + D3，2026-12-02，append-only）

- **F44-A2（R5 修复）**：`useLocalModelFallback.ts` 增 provider-settled gate（宽限 1000ms / seed 事件后 150ms），标准 provider 在场绝不启动本地 llama；18 tests（新增 7 + 旧 11）+ 红先证（宽限置 0 → 3 failed）。task_id `ses_dc9e59fe0ffeg0Vuprxho18vcJ`。证据 `test_reports/f44/a/hydration_race/**`。
- **F44-D2（补口）**：隔离 dev-251（fresh、`--allow-no-provider`）真 eureka 回合经 apiServer→EurekaAgentService→桥 8770→核 23336 触发 `read`：审计 `degraded=true`、成功/失败两路、失败不阻断；**FC3 live = PASS**。UI chatbox 真回复「我是Qwen…」= PASS；UI eureka 后端等价 PASS（字面 `/agents` 点击 route guard 未驱动 = UNDECIDABLE）。**R5 = PASS**。热加载 live 因共享核旧代码 = UNDECIDABLE（非产品红）。证据 `test_reports/f44/d2/**`。
- **F44-D3（热加载全隔离）**：全隔离私有核（新代码、随机端口、fake 上游抓 system）：`location=A` → system 含 A 标记；A→B 改盘 → 第二轮 system 含 B、不含 A；同会话 `location=B` → system 换 B 仓；**RED 不传 location** → 用主仓、三标记全无。**热加载 live = PASS；逐轮切根 PASS；per-session 根读面 `metadata.workspace_root=A`**。D2 根因确认 = 共享核 23336 未加载 W6-A2 新代码，非产品缺陷。证据 `test_reports/f44/d3/**`。
- **FC6 升级 = PASS**：FC1/FC2/FC3/FC4/FC5/FC6 全绿；f29 W6 回归 39/39；benchmark 包自测 PASS。
- **f44 程序级闭合（packaging defer）**：残余 = F44-E 打包设计（defer）、i5/E3 目标机真机数据、字面 UI `/agents` 点击入口未驱动、X1 T1 有界化、manifest TODO、`.nodejs` 解压不完整、audit 路径打包后 userData、traceAggregator 既有类型错误。
- **安全**：共享核 23336 / 桥 8770 / 人类 Cherry 23333 全程未重启；dev-251 stop；无 llama 残留；D3 私有核按自 PID 清理（`e2e_harness.stop_exec` 未 pool.stop 的既有观察已登记）。

### W1 执行记录（2026-12-02，append-only）

- **F44-A**：本地模型 CPU/Vulkan 真机 live（`/health` 200、`/v1/chat/completions` 200；Vulkan `-ngl 99`、`layer 0 assigned to Vulkan0`；CUDA `--list-devices=none`）；49 测试全绿 + FC1/2/3 红先证；`resources/runtime/**`（模型 + cpu/cuda/vulkan 三后端，≈1.41GB，已 gitignore）；无标准 provider 注入 `eureka-local`、横幅全局、工具 `degraded=true` 审计。残余：端到端（真核/桥/渲染层）归 D；审计路径打包后建议 userData；prokaryon 不读 legacy config。
- **F44-B**：`ledger/runtime_architecture.md` + `runtime-manifest.example.json` + `runtimePaths.ts` + 18 测试（红先证 2 failed→18 passed）；事实登记：`.nodejs/...-win-x64/` 解压目录不完整（无 node.exe），完整源为 zip；`start_dev.py:96` 硬编码本机 node 属 dev-only。
- **F44-C**：22/22 skill 扫描 PASS（105/105 文本文件），9 改（G2/G3/X1/eureka-migration/M4-ring/M4-ten/S5/X2/X4），13 复核未改；RED 双跑成立；独立复核 4 缺口已修；残余 X1 selftest T1 全仓 >5min（有界 `--root` 23 组/135 断言/0 失败，待 T1 有界化）。
- **W1 三值（历史）**：FC1/FC2/FC3（A 面）/FC4（局部）/FC5 = 达成；FC6 = 未闭合（待 D）；f44 = 未闭合。

**现行三值（W3）**：FC1–FC6 = **PASS**；f44 = **program-level closed（packaging defer）**；W1/W2 记录为历史批次。残余见 W3 / note。

## 五、门与回退

- 门：F44-A 的 GPU 路径须先探测再启动；失败回落 CPU 并记录，不得伪造 GPU 成功。
- 门：F44-C 的 22/22 全绿才可宣称技能一般化；任一硬编码操作性路径 = 未闭合。
- 回退：见 topology §五；A 可单独关闭本地降级，不影响 f29 W6。
