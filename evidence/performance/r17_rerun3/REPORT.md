# R17-RERUN-3 报告（独立中层）· 2026-11-20

> 角色：R17-RERUN-3 新中层（独立）。本轮任务：先实际 bringup；成功则继续 R17，失败则停手反馈。
> 结论一句话：**bringup 全链 PASS（kernel→bridge→dev→readiness）；R17 采样 BLOCKED(resource_avail_low)（系统 avail 触 6144 硬地板，非产品红/绿）。**

## 1. 固定版本核对（只读，未并发编辑）

| 文件 | SHA256 | mtime | bytes |
|---|---|---|---|
| `start_dev.py` | `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757` | 2026-11-20 13:17:19 | 145102 |
| `test_reports/r17/_harness/launch_dev70_r17.py` | `CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778` | 2026-11-20 13:31:06 | 35242 |

- 两文件 hash 与派单一致；本轮**只读**，无并发编辑。
- 旧 R17 失败点覆盖确认：cache 目标 offset（provision 重写 cache→23410）/ 共用 userData（per-offset userData-77 + junction）/ 23407 外线（本题用 23410，23407 已 FREE 未触碰）。

## 2. 选择 offset 77（空闲核对 + 五口检查）

| 口 | 值 | 状态（claim 时） |
|---|---|---|
| vite | 5250 | FREE / bindable |
| cdp | 9410 | FREE / bindable |
| api | 23410 | FREE / bindable |
| api+1 | 23411 | FREE / bindable |
| bridge | 8788 | FREE / bindable |
| kernel | 23349 | FREE / bindable |
| HSG | 8798 | FREE / bindable |

- 避开 59（5232/9392/23392，owner 5160/22648，未触碰）、70/74/75/76、f17 保留段。
- per-offset userData：`arms/clean/userData-77`；kernel-data：`arms/clean/kernel-data-77`；junction `instances/dev-77/userData → 上述`（verified）。
- OFFSET_REGISTRY 已登记 claim 行（append）。

## 3. 实际 bringup（全链 PASS）

| 阶段 | 结果 | 关键证据 |
|---|---|---|
| `--provision`（clean@77） | **PROVISIONED** | sessions 199→0（clean 清空）；agents=1；cache port 23397→23410；无 blackbox_ring |
| `--start-kernel` | **READY** | pid 21520 / port 23349 / healthz 200 / session_status 200 / provider_key_injected=true；window env lease=180000, depth=3, rounds=12, calls=16 |
| `--start-bridge` | **READY** | pid 22824 / port 8788 / backend=prokaryon / base_url=127.0.0.1:23349 / default_model=deepseek:deepseek-flash |
| `--start-dev` | **READY / PASS** | dev pid 10212（vite）; electron 21028 占 9410/23410; HSG 3944 占 8798→bridge 8788; `reconcile=20000ms/10`（R-PANEL live 必需，满足）; singleton 无冲突 |
| `--readiness` | **ok=true** | cdp_ok / store_ready / route #/agents / input_ok / madoka=eureka（chatbox→eureka, idle）/ model_pinned / agent_api / kernel_session_status 全 true；ownership by self-tree=true |

- 未触碰共享 8770(23188)/23336(10508)、dev-59 5232/9392/23392(5160/22648)、HSG 8779(11108)。
- 证据：`evidence/bringup.json`、`logs/{provision,kernel,bridge,dev_start,readiness}.log`、`arms/clean/gate/*_77.json`、`runtime_ports_dev-77.json`、`instances/dev-77/start_dev_state.json`。

## 4. R17 采样：BLOCKED(resource_avail_low)

- **入口合规**：一律经 `test_reports/_harness/test_entry_adapter.py`（F40）；case≤120s / whole≤300s / step≤30s / stall≤30s。
- 走 `run_r17.run_case`（probe_r17.py 完好路径，tier=long-tail，C2，new root）。

| case | variant | tier | wall | 结果 |
|---|---|---|---|---|
| r3lt_c01 | C2 | long-tail | 1.05s | BLOCKED(resource_avail_low)：适配器 preflight avail 6174.8，probe 自检瞬时 <6144 早停 |
| r3lt_c02 | C2 | long-tail | 47.09s | BLOCKED(resource_avail_low)：preflight 6356.6，已进入 `sample_start`(nonce F02LO1795155333_0)，t=46.55s avail 6138.8 触底 6144 → 停 |

- **n_attempted=2；n_valid=0；n_paired=0；D_total=null；A_main/B_render/D_commit/D_DOM=null；<300ms 未达成（UNDECIDABLE，非产品 FAIL）。**
- 归因：系统 `avail` 在 6138–6356 之间摆动，触 6144 硬地板；占用主要来自他路在飞 opencode 会话（~7GB）与本实例必需的 vite node（2158MB）。本节按 §4.16/规则 MDLT 规则停手，不叠加负载、不硬闯。
- **次生阻塞（已定位，未伪造）**：W16 long-window 路径 `stop_pilot_r17.py` 5 个 prompt 函数为 `SOURCE-RESTORED-STUB`（`tree_prompt_longwindow` 抛 RuntimeError）。归档 pyc 为 stub 编译产物（co_consts 仅含 stub 文案）；`.CORRUPT_20261120` 为 utf8-as-gbk 双重编码且有字节丢失（~373 字符不可还原）→ **无法逐字忠实恢复，故不伪造**。本轮改用完好的 `probe_r17.py` 路径（已进入注入）。

## 5. 物理剩余（本轮无可判定样本）

- 本轮 n_valid=0 → `D_total` / `<300ms` 物理剩余 **UNDECIDABLE**（不把历史当本轮）。
- 历史 A3 参考（**仅标注，非本轮测量**）：C2 D_total 757.0 / 638.4ms（A_main 378.6/111.6；B_render 378.4/526.8；D_commit 106.2/148.5；D_DOM 20.3/29.0）；C0 d_total_only 1076.3ms；相对 300ms 物理剩余 ~338–457ms，瓶颈 B_render。

## 6. 合规与清场

- HB-1 污染的 W16 旧样本**未采用**；invalid 不计；未对同号重试（用 idx1/idx2 两个不同号，均 BLOCKED 于测量路径外/初）；未伪造；clean 单臂，无 clean/storm 混跑。
- 清场：`run_r17 --stop` 精确 PID 树（**非按名/端口**）；本实例 5250/9410/23410/8788/23349 全 FREE；`record_only_unchanged` 8770=[23188]/23336=[10508]/8779=[11108]/23333=[]/4096=[] 全 true；dev-59 5232=[5160]/9392=23392=[22648] 未触碰；residue=[]；cleanup verdict=PASS。清场后 avail 9959MB，D free 52311MB。

## 7. 交付物 / task_id

- `test_reports/r17_rerun3/{BLOCKED_RERUN3.json, REPORT.md, evidence/bringup.json, logs/**, measure/**}`
- `test_reports/r17_rerun3/_harness/{batch_driver_r17r3.py, r3_measure.py, consolidate_bringup.py}`（新证据域 harness；未改产品/main/public/桥/核）
- **task_id = null**：single live-device closure（活 CDP/栈 PID 交给新子代理脆弱，且本轮拦截点是资源地板而非并行度）；理由同 R17-RERUN-2。

## 8. 残差

1. R17 采样受系统 avail 6144 地板阻挡（他路 ~7GB）；**re-dispatch 需 avail≥8192MB 稳定**。
2. W16 long-window 路径仍 stub；精确 prompt 无法逐字恢复（pyc 为 stub 构建 / .CORRUPT 有字节丢失）；`probe_r17.py` 为可用替代路径。
3. n≥21 / full pair / <300ms / D_total 本轮均 UNDECIDABLE（无有效样本）。
4. 若续接 offset-77，需重新 `--provision` 再 `--start`（栈已按纪律清理）。
