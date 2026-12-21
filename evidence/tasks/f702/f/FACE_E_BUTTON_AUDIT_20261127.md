# 面-E · GUI/TUI 真机逐按钮审计汇总（2026-11-27）

> 触发：人类反馈「一天前看到按钮不符合意图 / 无法点击 / 无效」。目标：在**真实运行 UI**里机器逐个驱动 GUI 按钮与 TUI 命令/键位，验「可点 / 意图符合 / 真生效 / 有证据」四值，输出坏按钮清单。**不伪造 PASS**：点不动/无生效即如实判 FAIL/BLOCKED/UNDECIDABLE。
> 装置：隔离实例 **dev-80**（`EUREKA_ISOLATION=full`，自有核 `23416` / 桥 `8850` / HSG `8859`，自有 truth DB）。CDP `9413` / vite `5253` / api `23413`。共享面 `5173/5184/9333/9344/23333/23336/23344/8770/8779` 全程 UNTOUCHED。

## 一、总览

| 面 | 语义总条 | 实机驱动 | PASS | FAIL | BLOCKED | UNDECIDABLE | 说明 |
|---|---|---|---|---|---|---|---|
| GUI（sem_GUI.md，176） | 176 | 176（全条逐个对账） | 59 | **3** | 113 | 1 | 真实 CDP 点击；会改变产品态的真条目驱动，需前置/模型回合/待决事件/委派数据者的条目如实 BLOCKED |
| TUI（sem_TUI.md，193） | 193 | 63 探针（覆盖 53 个唯一语义 id） | 60 | **1** | 2 | 0 | 真实 ConPTY 逐键/slash/CLI/渲染驱动；140 条非「按钮/命令/键位」条目按类 BLOCKED（见 §四） |

## 二、坏按钮清单（逐条）

### GUI（真实 CDP 点击）
| id | 入口 | 现象 | 四值 | 证据 |
|---|---|---|---|---|
| **GUI-003** | `EurekaToggle` 键盘 Space 激活档位 | 点得动但**无生效**：`sage→sage`；IPC `eureka:apply-tier` 抛 `EurekaModeControlError: HTTP 500` → 回滚 | **FAIL** | `button-audit-GUI-20261127T095228Z/evidence/items/GUI-003.json`；dev-80 `detached_child.out.log` 实测 3 次 `apply-tier … HTTP 500`（独立复核） |
| **GUI-004** | 输入栏 `permissionModeTool` 三态档位按钮 | 点得动但**无生效**：点击后 `sage→sage`，同因 HTTP 500 回滚 | **FAIL** | `.../items/GUI-004.json` |
| **GUI-116** | IDE 面板「会话改动」diff | 点得动但**无生效**：`diffNodes=0`、无弹层、DOM 无变化 | **FAIL** | `.../items/GUI-116.json` |
| **GUI-082** | MessageMenubar「复制」 | 菜单 hover 显现，CDP hover 未使其显形，未进入命中 → 观测未发生 | **UNDECIDABLE** | `.../items/GUI-082.json` |

> 根因（GUI-003/004/070 同族）：`eurekaApplyTier` → 模块7 返回 **HTTP 500**，正是「点得动却无效」的真机实证（非单测可覆盖）。

### TUI（真实 ConPTY 键入）
| id | 入口 | 现象 | 四值 | 证据 |
|---|---|---|---|---|
| **TUI-001b** | `/help` 的别名 `?` | 输入 `?` + Enter **被当作普通提示词发给模型**（进入 `streaming/生成中`，拉起真实回合），**未弹帮助** | **FAIL** | `button-audit-TUI-20261127T103234Z/screens/TUI-001b.txt` |
| TUI-020 | leader `e`（加载更多历史） | 无选中会话（屏显「未选择会话」），加载更多前置不成立 | BLOCKED | `.../screens/TUI-020.txt` |
| TUI-123 | `EUREKA_SURFACE_PARENT/ID/ORIGIN` env 兜底 | 现役 PTY 驱动不向子进程转发自定义 env，无法在该器械下驱动 | BLOCKED | `report.json` |

> TUI 其余可驱动项全 **PASS**：9 条 canonical slash（`help/quit/clear/mode/retarget/new/sessions/switch/theme`）+ 别名（`cls/ls/?` 中 `?` 失败）+ 裸词退出（`exit/quit/:q` 均触发退出）+ 主要键位（leader/palette/Ctrl-J/A/E/U/K/W/C/theme/sidebar/Left/Right/Delete/Backspace/paste/resize/slash-补全）+ CLI（`--version`/`--surface-parent`/`--surface-origin`）+ 渲染子面（home/composer/hint/status/spinner/which-key/palette/modal/CJK/theme）。

## 三、GUI 未驱动（113 BLOCKED）类别（诚实边界，不伪判 PASS）
- 需真实模型回合：GUI-076/077/083-087/069-073。
- 需待决事件卡（无 live pending）：GUI-088-101/110。
- 需工具调用消息：GUI-102-109/081。
- 需委派/集群数据：GUI-052/053/064/071/145-158/167-173/175-176。
- 需连接/服务故障态：GUI-056/057/060/080/068/123/127/145。
- 需可见窗口外动作（按护栏未执行）：GUI-027/035/046/073。
- 未挂载/空态前置：GUI-002/008/030/031/033/034/041/049/051/066/067/125/129-136/138。
详见 `button-audit-GUI-20261127T095228Z/BAD_BUTTONS.md`。

## 四、TUI 未驱动（140）分桶（诚实边界）
| 桶 | 条数 | 原因 |
|---|---|---|
| surface 后端口协议帧/op（TUI-096..116） | 21 | 进程内协议，非 UI 按钮/命令/键位；协议/单测覆盖 |
| spec 工作包里程碑（TUI-177..193） | 17 | 非可交互入口（Phase2 gated / 主线程 G2） |
| 桥 SSE 事件帧（TUI-128..152） | 25 | 需真实模型产出帧；空会话无帧可观测（TUI-127 health 已测） |
| 决策模式纯逻辑（TUI-083..095） | 13 | 需上游 pending permission 生产者（R4 缺），非逐按钮 |
| 内容/转写依赖键位与渲染（余） | 64 | Up/Down/PgUp/滚动/历史/IME/markdown/代码折叠/diff/集群树/深链等需转写内容或父子会话数据 |

## 五、取证与合规
- **唯一入口**：TUI 正式执行经 `test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate off`，`tui_audit_all`，natural exit rc=0，wall **128.8s ≤ 280s（approved-overrun）**，avail 11616MB）。适配器四值 = **UNDECIDABLE（verdict_conflict：adapter_status=PASS 过程完成 vs case_verdict=FAIL 产品有 1 坏按钮）**——如实反映「过程跑通、产品有缺陷」，未伪绿。产品结论以 `report.json` 为准（runbook B-106）。
- GUI 由子代理经 adapter 分段 A–E 驱动（各段 case_result PASS=执行健康度，非产品绿；产品结论在 report.json）。
- 装置自起自清：`start_dev --stop --offset 80` 精确按自身 PID 树（child 20152 / dev 22848 / hsg 41356 + guard_stops kernel/bridge rc0）；7 口 `5253/9413/23413/23414/23416/8850/8859` 实测 FREE；共享面前后不变；`OFFSET_REGISTRY.md` 已 append 领用+释放行。
- 输出键 0 落盘（provider key 未打印/未写入证据）。

## 六、三段交接
- (1) 工程过程：读 sem_GUI/sem_TUI → 起 dev-80 隔离实例 → GUI 子代理 CDP 全 176 对账 → 本叶 ConPTY 驱 TUI 63 探针 → 独立复核 apply-tier HTTP500（dev-80 日志）→ 收口清理。
- (2) 交接状态：**本审计闭环**（GUI/TUI 均出坏按钮清单与证据）。产品缺陷（GUI-003/004 tier HTTP500、GUI-116 diff no-op、TUI `?` 别名失效）**待对应面修复**；面-E 只审计不改产品。
- (3) 最终结果：GUI PASS59/FAIL3/BLOCKED113/UNDEC1；TUI PASS60/FAIL1/BLOCKED2（另 140 条按类 BLOCKED 已列）。证据目录见 §一。

## 七、run 目录
- GUI：`test_reports/f702/f/button-audit-GUI-20261127T095228Z/`（report.json 176 条 + evidence/items/ + BAD_BUTTONS.md + adapter/）
- TUI：`test_reports/f702/f/button-audit-TUI-20261127T103234Z/`（report.json + screens/63 + BAD_BUTTONS.md + adapter2/ 唯一入口证据 + tui_audit.py 可复算）
