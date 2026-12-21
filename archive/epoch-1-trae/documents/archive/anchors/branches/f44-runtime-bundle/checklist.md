# f44 · Runtime Bundle · 证据面（checklist.md）

## 〇、现行总判（W3，2026-12-02）

- **FC1–FC6 = PASS**；**f44 = program-level closed（packaging defer）**；F44-E 设计完成、执行 defer。
- 本文件 §四/§五 为 W1/W2 历史批次；现行以 §六/§七为准。

## 一、判据 → 证据映射

| 判据 | WP | 独立证据 | 复算方式 |
|---|---|---|---|
| FC1 本地模型运行时 | A | 服务单测 + live `/v1/chat/completions` + 进程/端口/健康 | 起 `llama-server`，curl `/health`、`/v1/chat/completions`；GPU 可用则 `--list-devices` |
| FC2 降级默认与横幅 | A | 组件单测 + live DOM | 无标准 provider → banner 可见；配置后消失 |
| FC3 降级工具 best-effort | A | kernel 单测 + 审计事件 | 触发工具调用；检查 `degraded=true` 审计；失败 typed error |
| FC4 三层根/Resolver | B | 纯函数单测 + 设计档 + manifest | `runtimePaths` 单测；对照 F702 1-01a/c |
| FC5 技能一般化 | C | 22/22 扫描 green + 红先证 | 扫描 `SKILL.md`/`references`/`scripts`（排除 HISTORY）；植入硬编码 → FAIL |
| FC6 验证 | D | 通道 A 汇总 + live + benchmark | 适配器/脚本；四值结论；无 FAIL |

## 二、红先证

- FC1：模型路径缺失 → 明确错误/回落；GPU 启动失败 → CPU 成功；反事实“GPU 失败仍报 GPU”必须被拒。
- FC2：无标准 provider 但 banner 不显示 → RED；配置后 banner 不消失 → RED。
- FC3：工具调用失败仍报成功 → RED；审计缺失 → RED。
- FC4：`projectRoot` 被解析成 `appRoot` → RED；`system` 模式覆盖无效 → RED。
- FC5：植入 `D:\eureka_agent\modules` 到 SKILL.md → 扫描 FAIL；移除后 PASS。

## 三、器械自检

- 进程：`llama-server` PID/端口 owner 一致；退出后无残留。
- DOM：banner 锚点命中 >0。
- 注入：eureka session system 可检索本地模型标识/降级标志。
- 资源：avail ≥6144MB；RSS ≤1GB（模型服务另计，记录实际）；单次 ≤5min。

## 四、W1 执行结果（2026-12-02）

| 判据 | W1 结果 | 证据 |
|---|---|---|
| FC1 本地模型运行时 | **A 面 PASS** | `test_reports/f44/a/logs/live-{cpu,vulkan}.json`：CPU `/health` 200 + chat 200；Vulkan `-ngl 99` + `layer 0 assigned to Vulkan0`；CUDA `--list-devices=none`；49 测试 + 红先证 |
| FC2 降级默认与横幅 | **A 面 PASS** | `test_reports/f44/a/redfirst/fc2.ts`；`ModelFallbackBanner` 3 绿；无 provider 可见/配置后消失 |
| FC3 降级工具审计 | **A 面 PASS** | `eurekaDegradedToolAudit` 6 绿；JSONL `degraded:true, ok:false, kind:failed`；红先证 |
| FC4 三层根/Resolver | **局部达成** | `test_reports/f44/b/{green,red}_runtimePaths.txt`：18 绿 / 变异体 2 failed；设计档 + manifest 示例 |
| FC5 技能一般化 | **PASS** | `test_reports/f44/c/evidence/{green_full,red_injected,red_removed_green}.txt`；22/22 + 105/105 文件；独立复核 |
| FC6 验证 | **未闭合** | 待 F44-D 端到端（真核/桥/渲染层 + benchmark） |

- 三值：FC1/FC2/FC3（A 面）/FC5 = 达成；FC4 = 局部；FC6 = 未闭合；f44 = 未闭合。
- 不宣称 f44 闭合，直到 D 全绿 + E 设计档落盘。

## 五、W2 独立验证结果（F44-D，2026-12-02）

| 判据 | 四值 | 关键证据 |
|---|---|---|
| FC1 | **PASS** | 49 + 18 独立复跑；CPU/Vulkan live；真 dev-250 主进程 `running vulkan@11822`；默认 `eureka-local` + 端点 200 中文；**UI 回合 UNDECIDABLE** |
| FC2 | **PASS** | live DOM 双态互逆（banner 可见/消失） |
| FC3 | **PASS（单元+代码）/ live BLOCKED** | 6 测试 + 代码核对；真 eureka 工具审计链未驱动 |
| FC4 | **PASS** | 18/18 + 变异体 2 failed/16；设计档/manifest |
| FC5 | **PASS** | 22/22 + 5 pytest + 独立 RED |
| FC6 | **BLOCKED** | FC3 live + 热加载 live 未全绿；f29 W6 回归 39/39；benchmark 自测 PASS |
| f44 | **未闭合** | 不越级宣称 |

**残余**：R5 hydration 竞态（A2 修）；R1 FC3 live；R2 UI chatbox/eureka 回合；R3 热加载 live；R4 目标机 benchmark 数据；R6 manifest TODO；R7 `.nodejs` 解压不完整；R8 traceAggregator 既有类型错误。

## 六、W3 补口结果（2026-12-02）

| 判据 | 四值 | 证据 |
|---|---|---|
| FC1 | **PASS** | D + D2：CPU/Vulkan live、真 dev 服务、chatbox 真回复、eureka 后端本地；字面 `/agents` 点击 UNDECIDABLE |
| FC2 | **PASS** | D：live DOM 双态互逆 |
| FC3 | **PASS** | D2：真 eureka `read` 成功/失败两路，审计 `degraded=true`、失败不阻断 |
| FC4 | **PASS** | B/D：18 + 红先证 |
| FC5 | **PASS** | C/D：22/22 + 独立 RED |
| FC6 | **PASS** | D3：私有核 A→B 热加载 + 逐轮切根 + RED 无 location；f29 W6 回归 39/39；benchmark 自测 |
| f44 | **程序级闭合（packaging defer）** | 残余见 tasks W3 / note |

**残余（accepted）**：F44-E 打包设计 defer；i5/E3 目标机数据；字面 UI `/agents` 点击；X1 T1 有界化；manifest TODO；`.nodejs` 解压；audit 路径；traceAggregator 既有类型错误。

## 七、F44-E 打包设计（defer）

- 设计档：`.trae/specs/f44-runtime-bundle/ledger/packaging_plan.md`。
- 内容：packaged 目录布局、`extraResources` 逐项、before-pack 九步、三层根/进程接线、平台矩阵、干净机验收、残余/风险。
- 状态：**设计完成；不执行安装包/签名**（人类 2026-12-02：打包后置，考虑到位即可）。
