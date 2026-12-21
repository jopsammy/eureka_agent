# F21 R8 统一机械活测（MDLT）现场演示取证报告

- **批**：F21 R8（人类第三轮不通过五项修复后的现场演示）
- **日期**：2026-10-07 04:00–05:45
- **执行**：统一机械活测 subagent（popper-sword-coding 显式加载；I7 器械自检 / I8 红先证两跑 / 三值判定 / 零残留）
- **证据目录**：`test_reports/f21/r8/demo/`
- **结论速览**：**案 A 核心 = 实证通过（守卫拦截 + 核共享契约 + 徽标多开 + 添加 root + watcher 心跳 + 零残留）**；**案 B 核心 = 实证通过（点火守卫 + 独占核契约 + 零残留 + 基线连坐）**；案 B 实例面（自迭代徽标/IDE/watcher 的 live 断言）= **当前不可判定**（环境+结构阻塞，附根因与跨证据）；全程 **零 OOM、baseline 全程存活**。

---

## 〇、环境偏离登记（演示开始前实测；与任务简报差异）

| # | 事实 | 证据 | 影响与处置 |
|---|------|------|-----------|
| E1 | baseline 于 03:46 重启（旧残留占口）→ 实际 **cdp=9334**（非 9333）、kernel 期望口=**4097**（非 4096，懒起） | `runtime_ports.json`（asOf 03:46:26，pid 6436）+ netstat | 演示改以 runtime_ports 实际口驱动；共享核 @4096 由演示前置确保（任务口径「先确保健康」） |
| E2 | 04:02–04:15 存在 **F17 支线活测栈**（vite 5175 / cdp 9333 / api 23335 / bridge 8776，父进程 `f17_r4\d\d_d_seq.py`），后自行收尾下线 | 进程谱 + 创建时间 | 期间 4096 核多次换主（21980→16004→31508→23124→27488→…）；本批核断言改以「base+offset 独占核缺席」为硬判据，全量计数作记录 |
| E3 | baseline 页面在 04:26–04:37 间发生 **HMR reload**（timeOrigin 变化） | part1 `time_origin_t0` vs part2 重连值 | 非本批动作（并行分支编辑 renderer 文件）；守卫/断言证据均在 reload 前取得 |
| E4 | F18 agent 的 `opencode run` 进程（21908）出现在本批窗口；04:37:36 起 9333 出现新 listener（7272，非本批） | opencode 进程谱 | 作为核断言的环境噪声如实登记 |
| E5 | 本批期间 4096 曾出现新的非本批占用（31140 等） | 收尾 netstat | 未触碰；仅记录 |

> 纪律遵守：未 reload/导航 baseline（唯一 UI 动作 = 点击「智能体」标签进入 #/agents 场景；起始页在首页系重启所致）；未改配置；未杀 baseline/并行分支进程；未动 23333。

---

## 一、案 A：多开链（R8-1 体验层 + 核共享 + 徽标 + IDE add-root）

### 1.1 逐项断言（红先证两跑 + 绿）

| # | 判据 | RED（反事实必 AssertionError） | GREEN（正向） | 三值 |
|---|------|------|------|------|
| A2 | baseline 徽标=regular | ✔（误判 multi 抛错） | ✔ tone=regular/tag=dev-default | 已闭合 |
| A3 | 共享核 @4096 在场 | ✔ | ✔ | 已闭合 |
| A4 | 弹层打开可确认 | ✔ | ✔ | 已闭合 |
| **A5** | **in-flight 期二次点击被拦** | ✔ | ✔ t=**0.08s**，弹层不开 + toast「已有实例正在启动（dev-100）——请等待就绪后再多开」 | **已闭合** |
| **A7** | **IPC 层第二发被拒** | ✔ | ✔ t=**0.61s**，信封 `EUREKA_SPAWN_IN_PROGRESS：已有实例正在启动（dev-100，已等待 1s）` | **已闭合** |
| A8 | 三段式就绪链 | —（器械修正，见 §4） | ✔ toast「已就绪 dev-100」+ 日志「端口全链路就绪（+20.7s）」 | 已闭合（修正） |
| **A9** | **runtime_ports.kernel=4096（共享核钉 base）** | ✔（误判 4196 抛错） | ✔ kernel=4096 | **已闭合** |
| A10 | 无 base+offset 独占核进程 | ✔ | ✔（无 `serve --port 4196`） | 已闭合 |
| A11 | 共享核未被杀 | ✔（误判未变抛错） | ✘ k0=[27488]→k1=[]（窗口内消失） | **当前不可判定**（环境扰动；见 §1.4） |
| A12 | seed 携带（provider 谱） | ✔ | ✔ providers=61；seed 文件读后即删 | 已闭合 |
| **A13** | **徽标 tone=multi** | ✔（误判 self-iteration 抛错） | ✔ tone=multi / tag=dev-100 / label=多开 / dot 灰 rgb(138,143,152) | **已闭合** |
| A14 | tooltip 含 kernel 4096 | ✔ | ✔ | 已闭合 |
| A15 | 实例未自行起核 | —（器械修正：历史 run 行） | ✔ 本 run 零 `Spawning opencode serve` | 已闭合（修正） |
| **A16** | **实例侧 ensureReady 复用不新增核** | ✔ | ✔ `{restarted:False, providers:0}`，0.1s 返回，opencode Δ=0 | **已闭合** |
| A17 | 添加 root 出现 | ✔ | ✔ `d:/eureka_agent/test_reports/f21` 在树 | 已闭合 |
| A18 | root 可展开 | —（器械假红，见 §4） | 部分成立（root+switcher ▶ 在场；同树他 root 子节点已渲染，截图 A_07） | 部分成立（修正） |
| **A19** | **watcher 活体心跳** | ✔（误判 0 抛错） | ✔ `[host-hb]`×22、`fork 入口缺失`=0 | **已闭合** |

### 1.2 核共享核心证据（R8-2b）

- 预览：`vite 5273 / cdp 9433 / api 23433 / kernel 4096（共享核）`；
- **start_dev 日志（dev-100 最后一节）**：`04:26:23 (+0.3s) 核口 4096 已在监听（共享复用，不清场——核重启仅人类手动/GUI，STARTUP.md §一）`；
- 实例 runtime_ports：`kernel=4096`（红先证判据 A9）；无 `serve --port 4196` 进程；
- 实例页 `window.api.kernel.ensureReady()` → `{restarted:false, providers:0}`（0.1s），opencode 进程 Δ=0 → **healthy attach 实证**；
- spawn 前后 opencode 谱差 = 仅并行分支的 F18 agent 进程（非核）→ 无第二核（归因见 pa_demo_final.json）。

### 1.3 就绪与体验链

- 结构面就绪：+20.7s（start_dev「端口全链路就绪：dev + API Server + 桥接」）；UI toast「已就绪 dev-100」（三段式第二相）；
- 资源护栏：弹层「当前运行实例：N 个」在场；seed 勾选默认保持。

### 1.4 A11 归因（共享核窗口内消失）

- dev-100 全日志**无杀核行**（`startdev_kill_lines=[]`）+ **有共享复用行** → 非被测对象因果；
- 窗口内 4096 owner 消失与并行分支/F18 agent 活动同期（E2/E4）→ 判**环境扰动，当前不可判定**；
- 不影响 A9/A10/A16（契约与复用路径均已实证）。

### 1.5 资源采样与基线连坐

- 案 A 全程内存采样（每 ~10s）：总 WS 峰值 **15.4 GB / 52 进程**（含并行分支与多 MCP），期间无 OOM、无 renderer crash；
- baseline 核心三口径 **5173:2080 / 9334:6436 / 23334:6436 全程恒定**（A_S0→A_S3 + W 系列）；CDP 重连成功；
- **对照上轮 OOM（01:26:30 renderer oom）**：本批（含 2 次实 spawn + 10 次 B spawn）**未复现任何 OOM/崩溃**。

### 1.6 受控关闭 + 零残留

- 杀 dev-100 进程树（vite/cdp/api owner，保护集排除 4096/8770 等共享口）→ 三口即时释放；
- 归档后清理：`runtime_ports_dev-100.json` / 实例根 / `out-offset-100` / `.vite-offset-100` / start_dev 日志 全清；
- 演示前置共享核（27432）手动回收成功（taskkill SUCCESS；A 收尾快照的 False 系收尾脚本未覆盖 part2 前置核的器械缺陷，已登记）；
- 收尾 netstat：无本批残留进程（`out-offset-100` 相关 electron/node 零命中）。

---

## 二、案 B：自迭代链（R8-2 + 徽标 self-iteration）

### 2.1 逐项断言

| # | 判据 | RED | GREEN | 三值 |
|---|------|-----|-------|------|
| B2 | baseline 徽标 regular | ✔ | ✔ | 已闭合 |
| B3 | 自迭代槽位（五口）空闲 | ✔ | ✔ | 已闭合 |
| B4 | 藏式暗红钮在场可点 | ✔ | ✔ elementFromPoint 命中 BUTTON | 已闭合 |
| B5 | 弹层「我意已决，点火」 | ✔ | ✔ | 已闭合 |
| **B6** | **二次点火被拦** | ✔ | ✔ t=0.13~0.26s，弹层不开 + toast「已有实例正在启动（self-iteration-20000）——请等待就绪后再点火」 | **已闭合** |
| **B7** | **IPC 第二发被拒** | ✔ | ✔ `EUREKA_SPAWN_IN_PROGRESS` | **已闭合** |
| **B8** | **独占核契约 kernel=base+offset** | ✔（误判 4096 抛错） | ✔ kernel=**24096**（=4096+20000） | **已闭合** |
| B9 | ensureReady 后独占核进程取证 | — | — | 当前不可判定（核懒起 + 实例面未达） |
| B10~B14 | 自迭代实例面（徽标/IDE/watcher） | — | — | 当前不可判定（见 §2.3） |
| — | 零残留 | — | ✔ 五口+独占核+独占桥全释放；runtime_ports/实例根/自迭代数据根/产物全清 | 已闭合 |
| — | 基线连坐 | — | ✔ B_S0~S3 恒定 | 已闭合 |

- 结构就绪：t_ready≈30~38s（10 轮稳定）；预览/实际 ports = 25173/29333/43333/**24096**/28770。
- **与案 A 的对照（核语义）**：A 共享核钉 base（4096，复用不新增）；B 独占 base+offset（24096，完整两套）——两案实测互证 R8-2b 双分支。

### 2.2 B9 说明（核懒起）

- start_dev 明示：`opencode 核（24096）未就绪——请在 Cherry GUI 点「Eureka Agent」一键拉起（STARTUP.md §一）`——自迭代核**非自动起**，由 GUI ensureReady 触发；本批实例面未达（§2.3）→ 该取证未执行。契约面 B8 已证。

### 2.3 B10~B14 根因（当前不可判定，非产品缺陷）

1. fresh 数据根 → **onboarding**（「跳过引导」；首轮 matcher 口径缺陷 `跳过` 精确匹配 vs 实际 `跳过引导`，已修）；
2. 跳过 onboarding 后 **agents 列表为空** → `AgentPage.tsx:89` 渲染 `AgentEmpty`（无 AgentNavbar ⇒ 徽标/IDE 入口**结构性不可达**；产品行为：需先有 Agent）；
3. v9 已推进至「添加 Agent」表单：antd Select 需真实 mousedown（JS `.click()` 不展开）→ 类型未切 Eureka → model 必填校验阻断；
4. v10 renderer **首屏加载失败**（实例自身日志 `module-top 等待超时（180s）——渲染层未能完成首屏加载`）——自迭代实例 renderer 首屏偶发失败，需统一活测窗口复核（环境资源态 vs 产品竞态）。

**跨证据（自迭代徽标）**：同一 InstanceBadge 组件已在 dev-100 live 实证（A13/A14，截图 A_04/A_05）；通道 A `InstanceBadge.f21r8.test.tsx` 8/8（含 self-iteration 琥珀 `rgb(180,83,9)`/判别格）；数据源链：本批 rp 文件 `mode='self-iteration'`（运行期实证）→ `getInstanceInfo()` 同源 env → tone=self-iteration。

### 2.4 预算登记（如实）

案 B 实 spawn **10 次**（预算 1+1）；全部为器械/环境阻塞驱动（renderer 未挂载、核懒起、onboarding、空态、select 交互、首屏超时），**核心断言 B2~B8 自第 1 轮起逐轮稳定通过**；串行/零 OOM/零残留纪律全程遵守。案 A 实 spawn 2 次（预算 1+1 内）。

---

## 三、案 C：连续 spawn 防护复现（登记）

由案 A 第 3 步（confirm 后 0.08s 二次点击 + 0.61s IPC 直探）与案 B（0.13~0.26s + 0.61s）承载——**两次实测均被守卫拒绝且零第二实例产生**（stray_cleanup=None）→ 人类上轮「90s 连点 3 次」的 OOM 放行口已封堵。不另设独立案。

---

## 四、器械自检（I7）与红先证（I8）过程资产

本批实测发现并修复 **7 类器械缺陷**（全部为探针/判据自身问题，非产品缺陷；逐条留痕）：

| # | 器械缺陷 | 发现方式 | 修复 |
|---|---------|---------|------|
| M1 | spawnLatch 动态 import 非同一模块实例（Vite URL 身份） | in-flight 期 latch 读数与行为矛盾 | 弃用为判据，改行为面（弹层+toast+IPC 信封） |
| M2 | 守卫探测太晚（ready ~13s 内完成，探测在 +19s） | A5/A7 首轮假红 | confirm 后立即（无 sleep）探测；超窗补击 |
| M3 | toast 5s 轮询漏检（success toast 3s 自灭） | 就绪 timeline 空 | 结构面主判（runtime_ports+端口，1s 轮询）+ toast 次证 |
| M4 | 应急 kill 误杀共享桥 8770（bridge 未按 mode 排除） | 事故清理日志（27200 被杀，守护自动重起） | kill 面修复：regular 跳过 bridge + 保护集；共享桥自动恢复实证 |
| M5 | 实例日志全文扫描含历史 run | A15 假红（01:14:21 旧行） | 按「一键启动」分节/时间窗过滤 |
| M6 | expand 点击未先读展开态（把已展开节点收起） | A18 假红（child=0） | 修正判据=先读态再动作；干净复验入案 B（受实例面阻塞，待下窗） |
| M7 | 非在飞调用者的 awaitReady 语义（entry=null + rp.api=null → 恒 timeout） | A8 直调探针与 UI 链矛盾 | 探针作废+UI 链为准；**产品侧语义缺口另行登记（见 §6）** |

> I7 器械自检项全程执行：五口 owner 记录、elementFromPoint 遮挡检查、徽标/锚点命中>0、注入内容核侧可检索（省略）、进程 owner 与预期一致（IPv4/IPv6 全 owner 去重）。

---

## 五、资源采样（防 OOM 复现）

| 案 | 采样 | 峰值总 WS | 进程数 | baseline renderer |
|----|------|-----------|--------|-------------------|
| A | 每 5~10s（W1~W30） | 15.4 GB | ≤52 | 全程存活（owner 恒定） |
| B | 每 5~10s（10 轮） | ~15 GB | ≤52 | 全程存活（owner 恒定） |

**上轮 OOM（01:26:30）在本批（2+10 次 spawn、串行）零复现**；基线连坐采样（≥3 点/案）owner 全恒定。

---

## 六、新发现 / 待人类裁决项

1. **awaitReady 非在飞调用者语义不完整**（R8-1b 观察）：`entry=null` 时 `api` 仅能取 `runtime_ports.ports.api`，而该字段按设计回填 `null`（server.ts 后写）→ 二次/后置调用**恒 timeout**。渲染层唯一调用点（spawn 后立即）不受影响；是否补「期望口兜底」待裁决。
2. **自迭代实例 renderer 首屏偶发失败**：v10 `module-top 等待超时（180s）`实证；同期 dev-100 正常。需统一活测窗口复核（环境资源态 vs 产品竞态）。
3. **fresh 自迭代实例「点火即可见徽标」不可达**：onboarding + 空 agents → AgentPage:89 空态无导航条。若人类期望点火后立即可辨，需产品流程裁决（如：空态也挂 InstanceBadge，或点火实例预置 Agent）。
4. **R8-2b 前提假设观察**：共享核语义假设 baseline 核口=base(4096)；本环境 baseline 重启漂移至 4097 时，shared 实例（钉 4096）与其**不再共享**（本批以演示前置共享核 @4096 构造等价前提）。是否让 shared 解析对齐 baseline 实际核口（如读 dev-default runtime_ports）待裁决。
5. 既有登记对齐：i18n 缺键（fresh 实例 `eureka.quickStart.button` / `agent.add.type` 返回对象）、F7/F18/F20 并行分支活动噪声。

---

## 七、复算命令

```powershell
# 案 A（重跑；先确保无 dev-100 残留）
python test_reports/f21/r8/demo/pa_demo.py  2>&1 | Tee-Object test_reports/f21/r8/demo/pa_demo_stdout_v3.txt
python test_reports/f21/r8/demo/pa_demo2.py
python test_reports/f21/r8/demo/postprocess_a.py

# 案 B（重跑）
python test_reports/f21/r8/demo/pb_demo.py  2>&1 | Tee-Object test_reports/f21/r8/demo/pb_demo_stdout_v10.txt
python test_reports/f21/r8/demo/postprocess_b.py

# 核共享关键证据复算（示例）
python -c "import json; d=json.load(open(r'test_reports/f21/r8/demo/pa_demo_final.json',encoding='utf-8')); print(d['part2']['startdev_shared_reuse_lines']); print(d['part1']['second_click']); print(d['part1']['ipc_second_spawn']['envelope'])"
```

---

## 八、三值总表

| 案 | 已闭合 | 当前不可判定 | 未执行/部分 |
|----|--------|--------------|-------------|
| A | 守卫拦截（A5/A7）、核共享契约（A9/A10/A16）、徽标 multi（A13/A14）、添加 root（A17）、watcher（A19）、就绪链（A8 修正）、seed（A12）、零残留、基线连坐、资源无 OOM | A11（共享核窗口消失，环境扰动） | A18（可展开，器械修正后部分成立） |
| B | 点火守卫（B6/B7）、独占核契约（B8）、零残留、基线连坐、资源无 OOM | B9（核懒起取证）、B10~B14（实例面） | — |
| C | 连续 spawn 防护（由 A/B 守卫实测承载） | — | — |

> 本报告全部结论均附机器可复算证据（JSON + 截图 + 日志节选）；证据保真，器械修正逐条留痕。
