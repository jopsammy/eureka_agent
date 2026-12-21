# R17-CLEAN2 报告（新中层，独立）· 2026-11-20

> 角色：R17-CLEAN2 新中层（独立；非旧 R17 lead、非 TREE-FIX）。
> 纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证；clean 池独立取证。
> 约束（人类派单）：**产品 UI 不是根因；不改 C2/树算法；只跑干净 R17**；共享不重启；offset-59 不碰；按 PID 清场。
> 一句话结论：**bringup PASS（offset-77 全栈 READY、readiness 8/8）→ 干净 R17 采样得到 9 个 valid（strict，5×C2 + 4×C0，全不变量 PASS），`D_total` p50 ≈ 1002.5ms（min 776.0 / max 1830.0）→ `<300ms` 未达（产品 KPI = FAIL，非 PASS）；B_render 主导，其内部主导量是 t_main→React render_start 的 notify 间隙（p50 ≈ 749ms），实际 React render 仅 p50 ≈ 114ms——佐证「产品 UI 不是根因」。n=9 < 21 目标（受真实模型扇出命中率与单实例降级限制），如实登记。**

## 0. 四锚读取与纪律

- 四锚已读原文（2026-11-20）：`spec.md / topology.md / tasks.md / checklist.md`（`D:\eureka_agent\.trae\specs\r17-dtotal-under-300\`）+ `note.md`。
- 本中层自身加载并逐节点召回：G0（Zero/lelouch）、popper-sword、popper-sword-coding。
- 单装置窗口由本中层持有（唯一重实例，不可并行）；未向下派 live 叶（live PID 移交脆弱，且无组级语义层收益）。

## 1. Bringup（offset-77；严格按 RECIPE）

| 阶段 | 结果 | 证据 |
|---|---|---|
| `--provision` | **PROVISIONED**（wall 2.5s；sessions 199→0 / port_after 23410 / junction verified） | 在 `evidence/bringup_clean2.json` 与 `arms/clean/gate` |
| `--start-kernel` | **READY** pid 34784 / 23349；provider present；lease 180000 / depth 3 / rounds 12 | `evidence/bringup/kernel_launch_77.json` |
| `--start-bridge` | **READY** pid 34012 / 8788；backend prokaryon → http://127.0.0.1:23349；model deepseek:deepseek-flash | bridge healthz |
| `--start-dev` | **READY** dev pid 36332 / electron 29756；5250·9410·23410 全 up；reconcile 20000/10 | `evidence/bringup/launch_dev70_77.json` |
| `--readiness` | **PASS**（8/8：cdp/store/route/input/madoka-eureka/model/kernel/agent-api） | `evidence/bringup/readiness.json` |
| 干净重启（重置会话池） | `--stop` → `--provision`（sessions 199→0）→ `--start`：kernel 38900 / bridge 8252 / dev READY / readiness 8/8 | `evidence/bringup_clean2.json` |

- 器械自检：端口 owner 一致；`ownership.ok=true`、`preflight=PASS`；共享 8770/23336/23333 只读 attach（owner 23188/10508/28632 未变）；offset-59（5232/9392/23392）未触碰。

## 2. 树门（valid 样本逐案满足）

- 全部 9 个 valid 样本：`node_count≥10`（10，个别 11）、`label_count=2`、`root_busy=true`、pause present、`kernel_session_count_at_gate≈11`。
- 稳定门（`R17_GATE_STABLE_POLLS=3` + `R17_SUPPRESS_REFRESH_AFTER_BIG=1`）**live 生效**：gate 只在连续 3 个 wanted poll 稳定成立时触发；未见 `node=1↔10` 振荡导致的无效门（振荡修复 live 首证）。

## 3. 干净采样（C0/C2 同栈交错；n 与分母纪律）

- 口径：clean 池；pre-boot C0=`__eureka_c2='off'`（reload 自检 timeOrigin 变 + nav=reload + flag=off）；C2=产品默认 ON（`--preboot-c2 none`）。
- **attempted = 18（9×C2 + 9×C0）；valid = 9（strict，5×C2 + 4×C0）；invalid = 9**（不计分母，未 retry 同一样本）。
- invalid 分层（clean 代）：`invalid(root_idle_before_gate)` ×2（根未扇出即 idle）、`timing_decomp_total_wall_exceeded_100s` ×2（100s 内树未建完）、`c2_override_not_established` ×2（reload 自检失败）、`capture_install_failed` ×3（实例后段 CDP 降级）。

## 4. `D_total` 与分解（clean valid，n=9，strict）

| 指标 | min | p50 | p95 | max | mean |
|---|---:|---:|---:|---:|---:|
| **`D_total`（全）** | **776.0** | **1002.5** | 1691.7 | 1830.0 | 1155.4 |
| `D_total`（C2 n=5） | 776.0 | 946.4 | 1672.9 | 1830.0 | 1104.4 |
| `D_total`（C0 n=4） | 974.7 | 1209.0 | 1473.9 | 1484.2 | 1219.2 |
| `A_main` | 119.2 | 199.0 | 649.2 | 738.9 | 272.7 |
| `B_render` | 410.5 | 838.0 | 1480.1 | 1679.3 | 882.7 |
| `D_commit`（n=8） | 59.1 | 114.0 | 202.3 | 215.7 | 125.5 |
| `D_DOM`（n=8） | 0.6 | 16.7 | 264.4 | 270.2 | 84.9 |

**`B_render` 内部再分（关键）**：

| 分量 | min | p50 | max | 说明 |
|---|---:|---:|---:|---|
| `notify_gap` = render_start(root) − t_main | 242.4 | **748.9** | 1593.0 | **主导量**（t_main 确认 → 根节点 React render 开始） |
| `render_ms` = t_ui − render_start(root) | −16.9 | **114.3** | 460.8 | 实际 React 渲染到 DOM flip |
| `post_paint` = paint − t_ui（n=7） | 12.0 | 184.6 | 469.9 | flip 后到 paint（机制参考，不入 `D_total`） |

**读数**：`D_total = A_main + B_render`，`B_render = notify_gap + render_ms`。**B_render 的 ~85% 是 `notify_gap`（主进程终态确认 → 渲染启动的调度/通知间隙），真实 React 渲染仅 ~114ms**。这与人类派单「产品 UI 不是根因」一致：瓶颈在主进程→渲染层的通知/调度链，而非渲染实现本身。

## 5. 产品 KPI `<300ms`

- `D_total` p50 = **1002.5ms**；9/9 样本全部 ≥776ms。**`<300ms` = 未达（FAIL，非 PASS）**。
- 正式 C5 判定要求 n≥21；本轮 n=9（<21）——**形式判定残差 = 分母不足（UNDECIDABLE-补齐所需）**，但方向无歧义（全部远超 300）。不把 n<21 写成「已闭合」。

## 6. 物理剩余（如实估计）

- 观测：median `A_main`≈199（best 119）、median `render_ms`≈114（best ≈65）、`notify_gap`≈749（可变量，主进程/桥面）。
- 若 `notify_gap` 被消除（需改主进程/桥的通知-调度链，**本批未授权 → 闸门项**）：`D_total ≈ A_main + render_ms` ≈ **313ms（median）**，best-case ≈ **184ms**。即 `<300` 只在「消除 notify 间隙」后才可能达到，且 median 逼近 313 仍在边界外。
- 这是「物理剩余」的分解式估计，不是实测闭合；未改产品故不作 PASS。

## 7. 正确性不变量（clean valid，9/9 PASS）

| 不变量 | 结果 |
|---|---|
| terminal 事实每样本恰好 1 次 | 9/9（`terminal_count=1`） |
| 器械自检（MO/terminal ingress/process） | 9/9 ok |
| 终态 DOM flip（root）| 9/9 root flip true |
| 无重复节点 | 9/9 `ids_n == ids_unique` |
| exactly-once（commit seq 有值） | 9/9 `commit_seq` 存在 |
| `D_total = A_main + B_render` 恒等式 | 9/9 `identity_ok=true`（abs_err 0） |

## 8. 性能迭代（按派单约束：不改 C2/树算法/产品 UI）

- 本轮**不做产品级性能改动**（派单明示「产品 UI 不是根因；不要改 C2/树算法」）。唯一器械改动是**注入硬化**（见 §11），目的是测量正确性，不是性能。
- 累计性能增益 = **0（有意，受约束）**；本轮产出 = **干净基线 + 分解定位**（notify_gap 主导）。

## 9. 写面 / 清场 / 合规

- 写：`test_reports/r17_clean2/**`；`test_reports/r17/_harness/probe_r17.py`（注入硬化；legacy Enter 成功路径不变）；`.trae/documents/20261120_模块0_R17CLEAN2注入硬化.md`；`test_reports/r17/{REPORT.md,GATE.json}`（CLEAN2 指针）；`.trae/specs/r17-dtotal-under-300/{tasks.md,note.md}`（CLEAN2 段）。
- **未写**：`public/**`、核/桥源码、cherry renderer/main（产品）、`current-note.md`、offset-59、共享核/桥。
- 时间墙：每案经 F40 适配器（case ≤112s / whole 120 / step 30 / stall 30）；批驱动整轮 ≤300s、单案 ≤120s、stall ≤30s；资源门 avail≥6144（实测栈内 7189–8477）与 driver RSS<1GB。
- 清场：`run_r17 --stop` → `verdict=PASS`、`residue=[]`、自起 5250/9410/23410/8788/23349 全 FREE；`record_only_unchanged` 8770/23336/23333/8779/4096 全 true；offset-59 未变。

## 10. 残差（不掩盖）

1. **n=9 < 21**：真实模型扇出命中率 ~50%（`root_idle_before_gate` 2、超时 2）+ 单实例后段 CDP 降级（`capture_install_failed` 3、`c2_override_not_established` 2）。补足 21 需更多尝试与周期性受控重启（每 ~10 案重启一次以消降级）。
2. **`<300ms` 未达**；`notify_gap`（主进程→渲染调度）为主导，属**主进程/桥**面，需人类裁决/闸门包，非本批授权。
3. **单实例稳定性**：长窗重案连续 ~10 案后实例降级（CDP eval 失败）；建议批间受控重启（本中层可执行，需额外时间）。
4. **索引编号笔误**：clean 批 `104` 在 cl2e 与 cl2f 各用一次（`cl2e-104-c0` 与 `cl2f-104-c0` 是不同 case_id，非同一样本 retry），登记备查。
5. **B_render 高方差**（410–1679ms）：受实例状态（累积会话数）与 notify 调度抖动影响；同一干净栈首案最低（776ms）。故 `D_total` 应以「首案/低累积」为干净参考，后段样本偏慢。
6. 本中层 `task_id` = **null**（人类直接派单，非 `task` 工具拉起；无子代理 live 委派）。GN-004 独立观察本轮未发起（非闭合前提）。

## 11. 器械改动（rules-6）

- `probe_r17.inject_robust` 增加 Enter 被吞（pre-boot reload 后 React state 不同步）时的**回退**：原生 value setter 同步 React → 点击真实发送控件（`i.icon-ic_send`）。Enter 成功路径零改动。
- 变更档：`.trae/documents/20261120_模块0_R17CLEAN2注入硬化.md`。
- 分类判据红先证：`evidence/redfirst_classify.json`（`all_pass=true`；8 反事实 RED + 4 正向 GREEN）。

## 12. 闭合口径

- 可宣称：bringup PASS；树门 PASS；clean 池 9 个 valid strict 样本（不变量全 PASS）；`D_total` 干净基线与分解（notify_gap 主导）；器械注入硬化 + 红先证 PASS。
- 不可宣称：`<300ms`（未达）；n≥21（未达）；R17 全量闭合；物理下限已实测达成；全局闭合（G2 归主线程）。
