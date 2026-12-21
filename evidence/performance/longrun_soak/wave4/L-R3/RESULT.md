# L-R3 · RESULT — Wave4 前端专项长跑（Monaco / 治理卡·三族 / 集群树·黑盒·xterm）

- 断面：2026-12-05；叶：**L-R3（前端专项）**；角色：**叶**（不宣称全局闭合）。
- 授权：`approval_ref=human-20261205-longrun-soak`；stub provider（无真实模型、无密钥）。
- 隔离：`EUREKA_ISOLATION=full` + `EUREKA_SPECTRUM_OFFSET=343`，tag=`dev-343`。
- 端口（官方 offset 谱）：vite **5516** / cdp **9676** / api **23676**(+1 23677) / kernel **23679** / bridge **9113** / hsg **9122**；stub **26995**（spawn 前 127.0.0.1 bind 全 FREE 实测）。
- **新码加载**：dev 栈从源码起；模块8 经 cherry vite alias 加载 `modules/模块8_IDE协同面/dist/index.js`（该 dist 于 2026-12-05 11:15:47 由本次 bring-up 触发重建，见 `dist` 内文件 mtime），模块12 `@eureka/cluster-tree` 经 alias 直取 src。本叶验证的是隔离栈上的真实运行行为。

## 一、判定总表

| 项 | 判据 | 结论 |
|---|---|---|
| **Monaco**（打开/切换/关闭、模型 dispose） | N 次切换后 model 数不增长、关闭后回落、DOM/listener 不随次数增长 | **PASS** |
| **治理卡·三族**（GovernanceDock / Geass·Homura·GN-004 反复开关） | 开关后 DOM/listener 回落、无累积、三族面板渲染 | **PASS**（三族面板/开关）；**U6 治理请示卡 = UNDECIDABLE**（未触发） |
| **集群树 · 黑盒 · xterm**（new dist 后回归） | 集群树/黑盒/终端均渲染、节点/实例计数可采样 | **PASS** |
| **长跑**（面板打开闲置） | 暖机后 renderer DOM/listener/Monaco/xterm 斜率≈0 | **结构项 PASS**；renderer **native RSS = UNDECIDABLE/残差**（见 §五） |

> 三值口径：Monaco / 三族面板 / 集群·黑盒·xterm / 结构长跑 = 叶内已闭合；U6 请示卡与 renderer native RSS = 当前不可判定（非红）。**不宣称全局闭合**；最终验收归中层 / 主线程 / 人类。

## 二、Monaco（核心补测，L-R2 未物化项已物化）

驱动：打开 IDE 面板 → 点击文件树 `.ant-tree-title` 打开**代码文件**（L-R2 失败根因 = 点到了行容器而非 antd 内容 wrapper，且 md 走预览不挂 Monaco）→ 循环切换 4 个代码文件 30 次 → 关闭面板 → 重开。

| 指标 | 结果 |
|---|---|
| 切换次数 / 文件 | **30 次**，distinct files = `start_dev.py / bridge_guardian.py / run_pnpm.py / case_result.json` |
| `monaco.editor.getModels().length` 序列 | **30/30 = 1**（min=1, max=1, last=1）——**无模型泄漏** |
| 关闭 IDE 面板后 models / `.monaco-editor` | **0 / 0**——editor + model 全 dispose |
| 重开 + 再开文件后 models / `.monaco-editor` | **1 / 1**——无累积 |
| DOM nodes（切换期） | ~2290–2297 稳定；`docL/winL` = 0 |

**取 `getModels()` 的方法（器械要点）**：monaco 经 cherry `optimizeDeps` 预打包，页面内 `window.monaco` 为 undefined。经读 dev-server 依赖 shim 定位真实实例 URL：`/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-343/deps/monaco-editor_editor_editor__api__js.js`，页面内 `await import(该URL)` 返回**与 App 同源的同一个 monaco 模块实例**，`editor.getModels()` 直接读到 live 注册表（首次读到 1 = 已打开文件的模型，证明命中）。

⇒ **Monaco PASS**：切换不泄漏、关闭即 dispose、重建为 1，无模型未 dispose。

## 三、治理卡 · 三族（Geass / Homura / GN-004）

驱动：打开 IDE + 集群树（Mount `ClusterTreePanel` 的 `GovernanceDockView`）→ 点击 `[data-gov-dock-toggle]` chip 反复开关 20 次。

| 指标 | 结果 |
|---|---|
| 开关次数 | **20** |
| dock 打开命中 | **20/20**（`data-gov-dock=true`, `data-gov-open=true`） |
| dock 关闭命中 | **20/20**（`data-gov-dock` 卸载，nodes 2298→2258 回落） |
| 三族面板渲染 | **geass / homura / gn004 / unknown** 四族均在（本会话 0 委派 → 各 0 成员，`data-gov-empty` × 4） |
| listener | `docL/winL` 全程 0；DOM 每次开关回落到同一基线（2298↔2258） |

DOM 文本证据（`evidence_dom.json`）：`治理 | 0 成员 | … | Geass | 0 | 无成员 | Homura | 0 | 无成员 | GN-004 | 0 | 无成员 | 未知 | 0 | 无成员 | 主树 1 节点 · 治理已分列`。

⇒ **三族面板 + 反复开关 = PASS**（无 DOM/listener 累积；开关对称回落）。

**U6 治理请示卡（`[data-testid=u6-question-card]`）= UNDECIDABLE（未触发，非红）**：本会话无真实治理 EC-7 信号；stub 仅驱动文本回合，未注入合成治理事件（避免在活动会话内伪造治理请求带来误判/回路风险）。`u6Cards` 全程 0。若需覆盖，应经隔离桥/内核的既有治理提交端点注入一条受控 EC-7 信号（建议由中层以专门 recipe 立项，不在本叶盲目注入）。

## 四、集群树 · 黑盒 · xterm 回归（new dist 后）

| 面 | 证据 |
|---|---|
| 集群树 | `[data-cluster-panel*]`=3、`[data-cluster-panel-root]`=1；HUD「Eukaryon Control」渲染、`data-cluster-node-count=1`、`治理 0` chip 可点 |
| 黑盒 | `[data-blackbox]`=1（`data-blackbox=chain`）常驻 |
| xterm | IDE 面板 `[data-testid=ide-panel-terminal]` / `.xterm`=1；`ideTree`（role=treeitem/.monaco-list-row）=69 |

⇒ **集群树/黑盒/xterm = PASS**（三个面均正常渲染、可采样）。

## 五、长跑（面板打开闲置；暖机后斜率）

运行 `run_idle240`：IDE（Monaco 文件）+ 集群树 + 治理 dock 常开，每 5s 采样，共 **38 采样 / 186.2s**（被资源硬门提前终止，见 §六）。

| 指标（暖机后，稳态段） | 首→末 | 斜率 | 判读 |
|---|---|---|---|
| DOM nodes | 2398→2398 | **0.0**/min | 平台化，不增长 |
| msgLike | 23→23 | **0.0** | 不增长 |
| document / window listeners | 0→0 / 0→0 | **0.0 / 0.0** | 无监听器泄漏 |
| Monaco models | 1→1 | **0.0** | 无模型累积 |
| `.monaco-editor` / `.xterm` / cluster | 1 / 1 / 3 | **0.0** | 稳定 |
| JS heap | ~355MB 全程 | ≈0（略降） | **JS 对象不增长** |
| renderer **native RSS**（求和） | 1591→1749MB | +82MB/min（带 GC 锯齿） | **见下：UNDECIDABLE/残差** |

**renderer native RSS 残差归因（不假绿）**：
1. 该窗口起始 RSS 已达 **1591MB**——这是此前一次页面 **reload** 造成的渲染进程膨胀（L-R2 亦记录 reload 期 renderer 峰值 >1GB；本叶 `probe_13` 的 clean reload 后 renderer 由 ~904MB 抬到 ~1.5GB），**非面板操作累积**。
2. **对照**：reload 前的 `run_monaco30`，renderer RSS 仅 904→909MB（≈ +12.6MB/min，38s 窗口，近平），DOM 平——即 **Monaco 反复切换本身不抬 RSS**。
3. 该窗口恰逢**全机级外部内存塌陷**：`avail` 在同一 3 分钟内由 7.8GB 崩到 1.6GB（见 §六），renderer RSS 增长与 **JS heap 持平/DOM 持平**不同源，指向**原生/图形内存**（非 JS 对象/模型/DOM 泄漏）。属**观测残差**，需在**稳定宿主**上做 native-memory 分域 bisect（IDE-only vs cluster-only）才能定论。
4. DOM/listener/Monaco/xterm 全部斜率=0 ⇒ **UI 结构泄漏项 PASS**；native RSS 单列 **UNDECIDABLE**。

## 六、资源与硬门（诚实记录，不越门）

- spawn 前 `avail≈9224MB`（≥8192 目标，OK）。
- 运行期观测到**反复的全机级 avail 剧烈震荡**（外部并行负载）：`9224→3552→10082→3471→7889→1686→6071→…`。**多次瞬时下探 <6144 硬门**，且属**外部并行支线/系统活动**所致（L-R3 自身栈 RSS 稳定：main ~0.41GB + renderer ~0.9–1.5GB + kernel 40MB + bridge 61MB + hsg 44MB + stub 24MB）。
- `run_idle240` 在 186s 处触发本叶内置**持续低内存护栏**（连续 2 采样 avail<6144，最低 **1686MB**）→ **按 §4.16 立即停手落 partial，未越门**。idle 窗口因此为 186s（非目标 5–8min）。
- 清理后 avail 回升 **11544MB**。
- **不宣称**本叶造成了该内存塌陷；但按纪律如实登记：本波 L-R3 **曾观测到 avail<6144 的瞬态**（外部归因，非本叶自负载超门），已停手并落 partial，未用凑测方式越门。

## 七、器械自检（实例确由本叶拉起，操作确实发生）

- **实例归属**：`bringup_meta.json` → `start_dev_rc=0`、`cdp_json` Chrome/**146.0.7680.188**（Electron/**41.2.1**）、页面 target `Eureka Agent @ http://127.0.0.1:5516/`、`own_listeners` 覆盖 5516/9676/23676/23679/9113/9122/26995 全部命中；`timeOrigin` 存在；madoka 切 eureka（`data-madoka-state=eureka`）。
- **Monaco 操作确实发生**：`getModels()` 由 0→1（开文件）、30 次切换维持 1、关闭→0、重开→1（非空跑）。
- **治理操作确实发生**：`data-gov-dock` 出现/消失 20/20、四族 `data-gov-family` 命中、`data-gov-empty`×4。
- **采样行数**：monaco30 8 行 + gov20 5 行 + panels2 2 行 + **idle240 38 行**（>预期）；switches.jsonl（monaco 30 行 / gov 20 行）。
- **共享栈/外部栈零触碰**：`cleanup.json` 中 `shared_before == shared_after`（23333:10292 / 8770:26520 / 23336:17016 / 8779:39180）；`external_before/after` 均空（未触碰 3004/23732）。

## 八、清理（`cleanup.json`）

- `start_dev --stop --json`（full isolation offset 343）**rc0**、`ports_released=true`；killed start_dev child **30436** / dev **27204**；`guard_stops` kernel/bridge rc0。
- stub provider **38136** 精确终止（`stub_after=null`）。
- 自有 7 端口 5516/9676/23676/23677/23679/9113/9122 + stub 26995 **全部 FREE**；`orphans=[]`；`all_own_ports_free=true`。
- **shared_zero_touch=PASS**；**external_untouched=PASS**。
- offset 343 已 append RELEASED 至 `test_reports/instances/OFFSET_REGISTRY.md`。
- 结论：**未发现前端代码缺陷 ⇒ 无代码修改、无 RED/GREEN、无 `.orig`、无变更档**。

## 九、复算命令（≤300s/段，代码级 deadline + watchdog + avail 护栏）

```powershell
python test_reports\longrun_soak\wave4\L-R3\bringup.py
python test_reports\longrun_soak\wave4\L-R3\soak.py --phase panels --run-id panels2 --deadline 90
python test_reports\longrun_soak\wave4\L-R3\soak.py --phase monaco --run-id monaco30 --switch-count 30 --deadline 220
python test_reports\longrun_soak\wave4\L-R3\soak.py --phase gov    --run-id gov20    --switch-count 20 --deadline 160
python test_reports\longrun_soak\wave4\L-R3\soak.py --phase idle   --run-id idle240  --idle 240 --deadline 285
python test_reports\longrun_soak\wave4\L-R3\probe_18_evidence.py   # 截图+DOM 证据
python test_reports\longrun_soak\wave4\L-R3\analyze.py             # 斜率/合计 -> analysis.json
python test_reports\longrun_soak\wave4\L-R3\cleanup.py             # 精确清理
```

## 十、产物

- 驱动：`bringup.py / soak.py / ui.py / drive.py / cdp.py / stub_provider.py / analyze.py / cleanup.py`；探针 `probe_*.py`。
- 证据：`run_{panels2,monaco30,gov20,idle240}/{samples.jsonl,switches.jsonl,result.json,checkpoint_*.json}`；`analysis.json`；`evidence_dom.json`；`evidence_panels.png`；`bringup_meta.json`；`cleanup.json`。
- 注：`run_gov15 / run_gov15b` 为早期定位失误的废弃试跑（toggle 目标误中 home HUD、cluster 被误关），**不计入判定**；有效治理运行 = `run_gov20`。

> 性质声明：本文件为**叶内结果**，非 MDLT 正式证据，不宣称全局闭合；最终验收归中层 / 主线程 / 人类。
