# F21 R8 收尾批 demo2 复验报告（F1/F2 修复运行期复验）

- **批**：F21 R8 收尾批 · demo2 复验演示（人类第三轮不通过 → R8 修复 → 现场复验）
- **日期**：2026-10-07 06:34–06:47（wall）
- **执行**：复验演示 subagent（popper-sword-coding 显式加载；I7 器械自检 / I8 红先证两跑 / 三值判定 / 零残留）
- **纪律**：只观测 + UI/IPC 触发；零产品码改动；不 reload/导航 baseline；未动 F17/23333；总实 spawn = **2**（B′ self-iteration-20000 + D dev-100；预算 3）
- **结论速览**：**B′ 12/12 全绿（含 F1 seed 核心自证 + F2 空态徽标）· D 6/7 绿（D5 前提失效，另 6 项含 F1 核口对齐铁证）· E 2/2 绿 · 收尾 Z1/Z2 绿（Z3 同 D5）**；baseline 全程存活、零 OOM、零残留、用户进程零伤。

---

## 〇、环境偏离登记（演示前实测；含口径更正）

| # | 事实 | 证据 | 处置 |
|---|------|------|------|
| E0 | **baseline main = 修复前版本**：进程 6436 于 03:46 启动，早于 F1 修改（06:11–06:16）；preview 实证 `kernel=4096`（旧盲目 base）而 `runtime_ports.json` 记录 4097 | `baseline_probe.json`（preview_regular.ports.kernel=4096）；runtime_ports.json asOf 19:46Z | **D/E 改从新实例（磁盘冷加载新 main）发起**；baseline 只做 UI 轨可达性与点火（IPC 等价轨）触发主体 |
| E1 | **F17 支线于 06:34–06:44 间自行收尾退场**（06:34 recon：9333/5175/8776/4096 全 UP；06:44:13 entry：全 DOWN；本批首个操作 06:44:21 spawn 在其后） | `env_recon.json` vs `demo2_result.json:ports_probe_entry`；F17 驱动 `d_d_seq.py`(26364) 同时段消失 | **D5/Z3「F17 连坐」对象消失 → 判「不适用（前提失效）」**（非产品红）；替代连坐见 §五 |
| E2 | 核 4097 / 桥 8770 为 down（懒起未起；bridge 自基线 03:46 后未在） | entry 探针：4097/8770 DOWN | 案 D 的「共享核」验证改为「新解析 4097 的起/复用链」（见 §二） |
| E3 | baseline renderer 的 SelfIterationTrigger 版本（HMR 覆盖与否）不可判定（main 停旧版） | 无特化区分信号 | 点火采用任务授权 **IPC 等价轨**（显式带 seed，与修复后 ignite 行为等价）；UI 轨单独验可达性（B2.1/B2.2） |
| E4 | 自迭代实例首屏**未复现**「偶发失败」（F1 线索项 4）：`[bb-probe] module-top` 06:44:54 正常出现 | `archived/B2/app…tail` | 该线索本窗不触发（零并发编辑窗口）；不升级 |

> 纪律遵守：未 reload/导航 baseline（UI 动作仅：切面板 + 点红按钮开弹层 + 关闭）；未改配置；未杀 baseline / 用户进程 / F17 残留；未动 23333。

---

## 一、案 B′：自迭代「点火即达」（F1 seed 核心自证 + F2 徽标）

### 1.1 逐项断言（I8 红先证两跑 + 绿）

| # | 判据 | RED（反事实→期望 AssertionError） | GREEN（正向） | 三值 |
|---|------|------|------|------|
| B2.1 | 红按钮在场可点（14×14，elementFromPoint=BUTTON） | ✔ | ✔ | 已闭合 |
| B2.2 | 弹层可达（「我意已决，点火」/「饶它一命」在场） | ✔ | ✔ | 已闭合 |
| B2.3 | IPC 等价轨 spawn 成功 + seedFile 非空 | ✔ | ✔ tag=self-iteration-20000 | 已闭合 |
| B2.4 | **seed 落盘**：`.eureka-self-iteration/self-iteration-20000/userData/eureka_config_seed.json`，providers=61（=baseline 源） | ✔ | ✔ | 已闭合 |
| B2.5 | **seed 读后即删**：31.7s 后消失 | ✔ | ✔ | 已闭合 |
| B2.6 | 结构就绪（rp 文件 + vite/api LISTENING） | ✔ | ✔ | 已闭合 |
| **B2.7** | **首启跳过 onboarding**：`localStorage['onboarding-completed']=='true'` | ✔ | ✔ | **已闭合** |
| **B2.8** | **providers 携带**：n=61 / withKey=1 | ✔ | ✔ | **已闭合** |
| B2.9 | 非全新引导（无「跳过」按钮；空态/正文渲染正常） | ✔ | ✔ | 已闭合 |
| **B2.10** | **空态徽标（F2 核心）**：`[data-eureka="instance-badge"]` 命中 1；tone=self-iteration；tag=self-iteration-20000；label=自迭代；dot=rgb(180, 83, 9) | ✔ | ✔ | **已闭合** |
| B2.11 | IDE add root 出现（root=…test_reports/f21 在树） | ✔ | ✔ | 已闭合 |
| B2.12 | watcher 心跳：`[host-hb]`>0、`fork 入口缺失`=0 | ✔ | ✔ | 已闭合 |

### 1.2 链上铁证（日志原文）

- **seed 导入（新实例主进程）**：`{"file":"…\\.eureka-self-iteration\\self-iteration-20000\\userData\\eureka_config_seed.json","message":"配置 seed 已读取并删除（单向一次性导入）","timestamp":"2026-10-07 06:44:54"}`（`archived/B2/app.2026-10-07.log.self-iteration-20000.tail`）
- **首屏正常**：`[bb-probe] module-top {"path":"/"}` 06:44:54；`Spectrum instance first boot: seeded apiServer defaults` 06:44:57。
- **空态 + 徽标同屏（F2）**：P1.bodySnip = `首页 智能体 Eureka Agent 智能体 自迭代 · self-iteration-20000 还没有 Agent 创建一个 Agent…添加 Agent`（`demo2_progress_b2.json:B2.P1`）。
- **watcher 活体**：`[host-hb] ts=…22:45:11Z dir=out ackSeq=0 rttMs=1`（含 `fingerprint-mirror … roots=2` 持续心跳，seq≥34）。

### 1.3 帧（人类可截取）

| 帧 | 内容 |
|----|------|
| `B2_badge_empty.png` / `B2_badge_empty_zoom.png` | **★ 核心帧：空态实例徽标「自迭代 · self-iteration-20000」（琥珀点）** |
| `B2_ide_tree.png` | IDE 面板 + 树含 `d:/eureka_agent/test_reports/f21` |
| `B2_ui_panel_red_button.png` / `B2_ui_modal.png` | 藏式暗红按钮（面板右下角）+ 确认弹层 |

### 1.4 IDE 入口路径说明（本批实证）

空态导航条（F2 后）仅挂 `InstanceBadge`——**IDE 入口（IdePanelDock）在 AgentChat，仅非空态可达**。本批以 UI 驱动创建 Eureka Agent（3.3s 成功）→ 非空态 → `ide-panel-toggle` 可达 → add root 成功。**「空态是否应挂 IDE 入口」列入待裁决（§七-N3）**。

---

## 二、案 D：shared 核口对齐实际基线（F1）

### 2.1 逐项断言

| # | 判据 | RED | GREEN | 三值 |
|---|------|-----|-------|------|
| **D1** | **preview.kernel == baseline 实际核口**（runtime_ports.json kernel=4097，非盲目 base 4096） | ✔（反事实=4096） | ✔ **4097** | **已闭合** |
| D2 | regular spawn 成功（dev-100，从 B′ 实例=新 main 发起） | ✔ | ✔ | 已闭合 |
| **D3** | **rp.kernel == 4097**（runtime_ports_dev-100.json 归档核对） | ✔（反事实=4096） | ✔ **4097** | **已闭合** |
| D4 | spawn 窗口无新增核进程（懒起；Δ=0） | ✔ | ✔ | 已闭合 |
| D5 | F17 共享核 4096 存活 | 反事实未抛（对象缺席） | ✘ | **不适用（E1 前提失效）** |
| D6 | ensureReady 绑定 4097（核在场 + health 200） | ✔ | ✔ | 已闭合 |
| D7 | 二次 ensureReady 复用（pid 稳定 15972，restarted=false） | ✔ | ✔ | 已闭合 |

### 2.2 **F1 运行期铁证**（regular 实例自身起核链，归档日志原文）

`archived/D2/start_dev_dev-100.log.tail`：

```
06:46:03 [dev] [OpenCodeKernelManager] shared 实例：共享核口空闲——本实例首起共享核 { port: 4097 }
06:46:03 [dev] [OpenCodeKernelManager] Spawning opencode serve { port: 4097 }
06:46:04 [dev] [kernel] opencode server listening on http://127.0.0.1:4097
06:46:04 [dev] [OpenCodeKernelManager] opencode serve healthy { port: 4097 }
```

- **判定**：regular（shared）实例核口解析 = **4097**（dev-default 实际核口，运行时权威）；修复前行为应写 `port: 4096`。**此为 R8-2c 在新 main 上的直接运行期证据**（起核者为实例自身启动链 06:46:03，早于 D6 06:46:07；D6/D7 为复用验证）。
- 配套：`runtime_ports_dev-100.json` 归档 `kernel: 4097`（D3）；spawn 窗口 Δ=0 新核（D4，懒起语义）；seed 链同 B′（06:45:56 读取删除 + module-top 06:45:56）。

### 2.3 D5 口径更正登记

D5/Z3 原判据「F17 4096 核在批次全程存活」——**F17 支线于本批任何操作前（≤06:44:13）已自行收尾退场**（其活测任务结束），测试对象不存在。**该两条改判「不适用（前提失效）」**，不得读作产品红；替代连坐证据见 §五。**原文保真**（更正前判据书写）：「D5_f17_kernel_survives / Z3_f17_survived：F17 4096 核 pid 与 9333/5176 口 owner 全程存活」。

---

## 三、案 E：awaitReady 后置（F1/R8-1c）

| # | 判据 | RED | GREEN | 三值 |
|---|------|-----|-------|------|
| E1 | 早期后置调用（regular 页对自己 tag，entry=null）→ **ready**（非恒 timeout，0.2s 返回） | ✔ | ✔ | 已闭合（**限制**见下） |
| **E2** | 完成态后置调用 → **ready** | ✔ | ✔ | **已闭合** |

- **限制（如实登记）**：E1 调用时 `rp.api=23433` **已回填**（`rp_api_before=23433`，note 留存）——未捕获「rp.api=null + 期望口 LISTENING」的兜底特化窗口（页面 CDP 连接耗时 ~39s，多轮 prewarm 失败；rp 回填在连接成功前）。⇒ 本批证明「后置调用处理已完成实例 → ready」（任务判据原文达标），**未**为 R8-1c 兜底分支提供新旧代码可区分的特化证据（该分工属于「rp 初写瞬间调用」的竞速探针，见 §七-N2）。

---

## 四、器械自检（I7）与红先证（I8）过程资产

- **I7 全程**：五口/owner 记录（entry + 8 采样点，`ports_probe_entry`/`samples`）；baseline timeOrigin 记录；新实例 timeOrigin（P1）；**观测动作发生性**：badge `querySelector` 命中 1（B2.10）、rp 文件实读（D3 + 归档）、seed 文件实读（B2.4）、awaitReady/ensureReady 信封实返（E/D6）。
- **I8**：全批 **24 组两跑**（22 组全绿：RED 反事实均 `raised=True` + GREEN 通过；2 组= D5/Z3 同一前提项失效：反事实未抛→如实标「不适用」）。≥2/案 超额覆盖。
- **器械缺陷登记（续上轮 M1–M7）**：

| # | 缺陷 | 发现方式 | 处置 |
|---|------|---------|------|
| M8 | `phase_de` 的 out 未回填 R → `demo2_progress_de.json` 缺 D/E 明细（断言结果与 note 在主 JSON，明细在 stdout/归档） | 收尾对账 | 已用 stdout 全量 + `archived/` 日志 + redgreen note 复原关键证据；**报告复算命令含复原路径** |
| M9 | 树杀连带（**工艺知识**）：regular 由 B′ 页发起 spawn ⇒ regular 全链是 B′ 进程树后代 ⇒ 杀 B′（electron-vite dev 7724 /T）连带回收 regular 链 + 4097 核。故 `reg_kill`/`k4097` 步骤均为 no-op | 收尾输出（taskkill 名单含 31400/17140/28836/25984/6540） | **效果=本批资源整体回收（零残留达成，无外部误伤）**；机制登记为工艺知识候选（「spawn 上游实例的树杀会整体回收其 spawn 的下游实例」） |
| M10 | PowerShell `Where-Object { $_.Name -eq 'opencode.exe' }` 查询返回空（假读数），复核 `Get-Process`/netstat 后确认 5 个用户 opencode 进程**均存活** | 收尾对账 | 器械查询器弃用；复核口径 = `procs_snapshot`/`Get-Process` |
| M11 | E1 窗口错失（CDP 连接 ~39s：prewarm 连续 3 次 ok=False） | E1 note | 登记；改进方向 = rp 初写轮询与 CDP 连接并行 + 更早 attach（§七-N2） |

---

## 五、资源 / 连坐 / 零残留

- **资源采样**（6 点）：S0 7260MB/24proc → B2 后 11823MB/37 → D 后峰值 **15501MB/49** → 收尾回落 **7451MB/25**。**全程零 OOM、零渲染层崩溃**。
- **baseline 连坐**：8 采样点 5173:2080 / 9334:6436 / 23334:6436 **全恒定**（Z2 绿）；baseline CDP 重连成功。
- **F17 替代连坐**：F17 于批次前自行退场（E1）⇒ 本批对其**零操作**（kill 目标白名单仅本批 4 pid + 黑名单含 f17 过滤）；**用户全局 opencode 进程 5 个全程存活**（7636/10140/19796/20008/27020；M10 复核）。
- **零残留（Z1 全绿）**：si/reg 的 rp 文件、实例目录、自迭代数据根、构建产物（out-offset/.vite-offset）全清；4097 核回收（连带）；收尾后 4097/8770 恢复 down 原状，baseline 三口 UP。

---

## 六、新发现 / 待人类裁决项

- **N1｜D5/Z3 不适用**：F17 连坐对象自行退场。替代证据（baseline 恒定 + 用户进程零伤 + kill 白名单落痕）是否接受为充分？若需严格 F17 连坐，需 F17 在场窗口重跑（预算 ±1 spawn，仅 D 段）。
- **N2｜E1 兜底特化**：是否需要竞速探针（rp 初写 <1s 内调用 awaitReady）以取得「api=null + 就绪」铁证？本轮判据（ready 非 timeout）已达标。
- **N3｜空态 IDE 入口**：空态导航条（F2）仅挂徽标；IDE 入口需先有 Agent（本批 UI 创建成功）。是否维持现状（与 F2 人类裁决「空态也挂 InstanceBadge」的边界一致）？
- **N4｜自迭代实例 IdePanelGate fail-closed**：24096 核懒起未触发时，日志 `kernel busy status unreachable, failing closed`——预期行为（含登记）。
- **N5｜baseline 版本现状**：baseline main 仍为修复前版本（03:46 启动）——如需以 baseline UI 直接体验修复后行为（核口解析/兜底），建议按 STARTUP.md 重启 dev 后复验（本批以新实例+IPC 等价轨规避）。
- **N6｜M9 工艺知识**（spawn 链父子耦合一树杀连带）建议按 §4.3 第四级收纳流程评估（族实例候选）。

---

## 七、复算命令

```powershell
# 主驱动（重跑；先确保无 self-iteration-20000/dev-100 残留）
python -u test_reports/f21/r8/demo2/demo2_main.py 2>&1 | Tee-Object test_reports/f21/r8/demo2/demo2_stdout.txt
# 断言总表复算
python -c "import json; d=json.load(open(r'test_reports/f21/r8/demo2/demo2_result.json',encoding='utf-8')); print({k:v['pair_ok'] for k,v in d['redgreen'].items()})"
# F1 核口铁证（4097 起核四行）
Select-String -Path "test_reports/f21/r8/demo2/archived/D2/start_dev_dev-100.log.tail" -Pattern "4097|共享核"
# seed 链铁证（读取即删）
Select-String -Path "test_reports/f21/r8/demo2/archived/B2/app.2026-10-07.log.self-iteration-20000.tail" -Pattern "seed"
# 基线探针（main 版本标定：preview kernel=4096 旧行为）
python test_reports/f21/r8/demo2/baseline_probe.py
```

---

## 八、三值总表

| 案 | 已闭合 | 不适用/限制 | 未闭合 |
|----|--------|-------------|--------|
| B′（点火即达 / seed / F2 徽标 / IDE / watcher） | **12/12** | — | — |
| D（核口对齐 / 无新核 / 绑定与复用） | D1/D2/D3/D4/D6/D7 | D5（F17 前提失效） | — |
| E（awaitReady 后置） | E1/E2 | E1 兜底特化窗口未捕（判据达标） | — |
| 收尾（零残留 / 连坐 / 资源） | Z1/Z2 | Z3（同 D5） | — |

---

## 九、给人类的一页演示摘要（帧清单 + 导航）

1. **点火即达（F2 核心帧）**：`B2_badge_empty.png` + `B2_badge_empty_zoom.png` —— 自迭代实例空态页面右上「自迭代 · self-iteration-20000」（琥珀点）+「还没有 Agent」；证明**点火后立即可辨实例身份（有区别）**。
2. **F1 seed 自证**：JSON/日志（B2.7/B2.8 + `archived/B2/app…tail` 06:44:54「配置 seed 已读取并删除」）——首启**跳过 onboarding**、providers=61 携带。
3. **红按钮入口**：`B2_ui_panel_red_button.png`（面板右下暗红钮）→ `B2_ui_modal.png`（「都说了不要点。」/「我意已决，点火」）。
4. **IDE 加 root**：`B2_ide_tree.png`（树含 `d:/eureka_agent/test_reports/f21`）。
5. **多开链（F1 核口对齐）**：日志帧（`archived/D2/start_dev…tail`：「shared 实例：共享核口空闲——本实例首起共享核 { port: 4097 }」）+ D1/D3 断言——regular 实例核口**对齐基线实际口 4097**（非盲目 4096）。

> 人类反馈三点对照：**多开** = D 全链（功能 + 核口对齐；限制：由新 main 实例发起，见 N5）；**红按钮** = B2.1/B2.2 + IPC 轨真点火全链；**无区别** = 帧 1（空态徽标自辨）+ F1 seed 链（点火即达非空白）。
