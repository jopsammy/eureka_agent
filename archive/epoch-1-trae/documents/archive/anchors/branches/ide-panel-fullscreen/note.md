# note · IDE 面板编辑器/终端全屏按钮（fs1）

> 组级中层交接锚点（三段交接 + 七字段）。子代理只读本 note；组 lead 写。
> 不改根 `current-note.md`（主线程 G2 写权）。

## 一、做到哪了

- 2026-12-04 组 lead 建组：读 spec 输入 + 源码勘察（IdePanel.tsx / IdeEditorPane.tsx / m4a 测试模板 / mdlt-machinery SKILL + manifest 样例）。
- 已写四锚：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`。
- W1：叶 A（实现+通道A）∥ 叶 C（MDLT 装置）完成。
- W2：叶 B 独立验收 PASS；叶 D MDLT 执行（首跑 BLOCKED 共享桥 → Option B full 隔离 → C 修装置 → 正式跑主 case PASS）。
- W3：组 lead 收口：变更档 + MDLT 案卷 + 残差 + 回传主线程（本文件）。

## 二、为什么（关键决策）

- 设计基线由主线程冻结，本中层不擅改；全屏=应用内 overlay，非 OS 原生全屏。
- 拓扑 4 叶：[A 实现+通道A] ∥ [C MDLT 装置] → [B 独立验收（依赖A）] ∥ [D MDLT 执行（依赖A+C）]；深度 0（无下级中层），宽度 2（W1）。理由：4 叶独立闭包，共享仅为冻结基线。
- A/C 无写面重叠可并行；B/D 无写面重叠可并行；D 不得改 C 的 driver。
- MemoEditorPane=memo(IdeEditorPane)（IdePanel.tsx:73），新增 props 需稳定引用透传（C 项纪律）。
- 编辑器全屏沿用 editorMaximized 既有「独占+树卸载+终端/diff卸载」；终端全屏沿用 terminalMaximized 既有「编辑器 CSS 藏保挂载+树卸载+tabs保留」。全屏仅叠加 PanelContainer fixed 覆盖 + 隐藏 PanelHeader/ToolbarRow/ChipLegend。

## 三、未闭合项

- 叶 A：已闭合（自测 + B 独立验收）。
- 叶 C：已闭合（装置 + 缺陷修复自检红→绿）。
- 叶 B：已闭合（PASS）。
- 叶 D：已闭合（MDLT 主 case PASS）。
- 残留：MDLT 独立 red-control case 的 selfcheck 模式 artifact（非产品红，建议 C 后续模式感知）；cherry prebuilt renderer 未重建（经 `start_dev.py` chatbox+prebuilt 下次重启会重建 out/renderer 并从当前模块8 dist 打包；直接启动 Electron 不自动重建）；共享桥 8770 可达（healthz 200）但 kernelChannel=down、共享核 23336 absent（预存外部状态，非本任务；MDLT 用 full 隔离绕开，上报主线程）。

## 八、最终结果（组级收口）

- **组级结论：已闭合（组级，不宣称全局闭合）**。全局闭合/人类签收归主线程。
- 通道 A：PASS（新测试 15/15、关键回归 44/44 + 全量 356 passed、typecheck 零错、build 成功且独立重建逐字节一致；叶 B 独立 PASS）。
- 通道 B（MDLT）：主 case PASS（P0 6/6、六环全过、trusted 15、rect 覆盖 962×601、fixed/z1200、red_ok+green_ok、orphans=0、owner 未变）。独立 red-control = UNDECIDABLE（装置 selfcheck 模式 artifact，非产品红）。
- dist：`dist/index.js` sha256 `E9B7DC6981C34D08BE1E5F2FA8ECAD20BA9D0227AFE984CFB6DB10B510295233`，size 532253，mtime 2026-12-04T23:59:33+08:00。
- 变更档：`.trae/documents/20261204_模块8_编辑器终端全屏按钮.md`；MDLT 案卷：`.trae/documents/20261204_模块8_全屏按钮MDLT.md`。
- 证据根：`test_reports/ide_panel_fullscreen/`（A / red_first / verify_B / mdlt/scripts / mdlt/runs/20261204T163758Z_main / mdlt/runs/20261204T163822Z_red / mdlt/bringup）。

### task_id 台账（逐字）

| 节点 | task_id（逐字） | 状态 |
|---|---|---|
| 组 lead（本任务） | `ses_dbe42b8c6ffeCe04cubdcMpkbf` | 已完成（组级收口 + 文档/台账校正） |
| 叶 A | `ses_dbe3ff0f0ffeam4z5oedDc1Zec` | 已完成 |
| 叶 C | `ses_dbe3fa097ffe59aImeCp2LE4Mb` | 已完成（含装置修复续接） |
| 叶 B | `ses_dbe304e10ffeaIkyUPbwHiZrcy` | 已完成（PASS） |
| 叶 D | `ses_dbe2fff36ffeKTgYPlE0Utxb1W` | 已完成（首跑 BLOCKED → 正式 PASS） |

## 四、接续入口

- W1 派发叶 A、叶 C（prompt 带逐字召回块）。
- 派发后立即在 `tasks.md` 台账回填 `task_id`。

## 五、四锚读取记录

- 四锚已读（自建）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（2026-12-04，组 lead 建组时写入）。

## 六、task_id 台账（逐字）

| 节点 | task_id | 状态 |
|---|---|---|
| 组 lead（本任务，原 group lead 子代理） | `ses_dbe42b8c6ffeCe04cubdcMpkbf` | 已完成 |
| 叶 A | `ses_dbe3ff0f0ffeam4z5oedDc1Zec` | 已完成 |
| 叶 C | `ses_dbe3fa097ffe59aImeCp2LE4Mb` | 已完成 |
| 叶 B | `ses_dbe304e10ffeaIkyUPbwHiZrcy` | 已完成（PASS） |
| 叶 D | `ses_dbe2fff36ffeKTgYPlE0Utxb1W` | 已完成（主 case PASS） |

## 七、诊断草稿

- 风险点：全屏 fixed 受祖先 transform/containing block 影响——D 必须 live 用 rect 验证；叶 A 可在样式上先做 fixed 覆盖，若 live 不覆盖由 A 在有证据时做偏移补偿（不重建 monaco/xterm）。
- 风险点：生成器/styled-components 的 data 属性透传——`PanelContainer`/`BodySplit` 是 styled 组件，data-* 会落到 DOM。
- 回看入口：`spec.md §三` 设计基线；`test_reports/ide_panel_fullscreen/**` 证据；变更档 `.trae/documents/20261204_模块8_*`。

### 组 lead 决策记录（2026-12-05）

- **叶 B 通道 A 独立验收 = PASS**：新测试 15/15、关键回归 44/44、typecheck 零错、独立重建与 live dist 逐字节一致（sha256 E9B7DC…95233）、RED 时间序可归因、语义逐项符合 spec §三。
- **叶 D 首跑 = BLOCKED(shared_bridge_unreachable)**：共享桥 8770 进程活 + socket LISTEN 但 raw TCP 6/6 拒连（预存故障，非本任务引入；未重启）。隔离实例 shared attach 无法拉起，未进入被测路径，如实 BLOCKED，未伪造证据。
- **组 lead 裁决：采用 Option B（EUREKA_ISOLATION=full 私有核/桥）续跑叶 D**。理由：① 不触碰共享核 23336 / 共享桥 8770 / dev-default，符合主线程资源红线；② 产品判据（UI 全屏 rect/fixed/data/互斥）与核/桥 attach 模式无关，full 隔离仍为真实 eureka 实例 + 真实 provider + 真实 CDP；③ Option A（重启共享桥）属跨支线共享面动作，须 TSL 协同 + 人类批准，本中层不单方执行。此为**测试环境适配**（非产品设计分叉），记录为组级口径变更；共享桥故障本身作为跨支线残差上报主线程。
- 复跑要求：driver/manifest/recipe 一字不改；offset 322（或顺延空闲）；provider 真实 `deepseek-flash`（密钥只读不落盘）；起后确认 `runtime_ports_dev-<offset>.json`；经 adapter/runner 执行主 case + red-control；清理核对共享 23336/8770 owner 不变。
- **叶 D 第二跑（full 隔离）= UNDECIDABLE（装置缺陷）**：C driver `__init__` 设 `self.preflight=None`（line 360）遮蔽 `async def preflight`（line 517）→ `run()` line 922 `TypeError: 'NoneType' object is not callable`，观测未发生。full 隔离 + 真实 provider（`deepseek:deepseek-flash`）+ UI + 路由健康（driver P0 5/6 过，仅运行期 avail 5460<6144 资源门）。red-control 同一入口同崩，无正式证据。**回派叶 C 修装置**（删遮蔽/改名 + selfcheck 增加 run()-path 冒烟 + 资源门口径改为「spawn 前 baseline」记录运行期 avail）。

### 主线程复核补注（2026-12-05）

- 主线程独立实测：共享桥 8770 `GET /healthz`=**200**（pid=34824）、`kernelChannel=down`、`kernelBaseUrl=http://127.0.0.1:23336`；共享核 23336 当前 **absent（无监听/连接失败）**。
- 因此上文「共享桥 8770 进程活+socket LISTEN 但 raw TCP 6/6 拒连」「8770 仍挂死」等措辞**不准确**，已按实测口径修正为「8770 可达但 kernelChannel=down；23336 absent」。
- 该状态为**预存外部状态，非本任务造成**；本任务 MDLT 全程 full 隔离（私有核 23658 / 桥 9092），未触碰共享面。
- 通道 A PASS 与 MDLT 主 case PASS **结论不变**；cherry prebuilt 激活口径已按 start_dev.py 约 7016-7213 行精确化（start_dev chatbox+prebuilt 重启会重建 out/renderer）。
