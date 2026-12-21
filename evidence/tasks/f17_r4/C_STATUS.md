# F17 R4 Batch C —— 检查点 STATUS（live 对抗验证 · 中断韧性接口）

> 执行：R4-C（2026-10-06）。第二落点：`.trae/documents/20261006_模块0_F17R4C_live验证.md`（待写）。
> 任务清单 = 变更档 `20261006_模块0_F17R4超时收敛与帧预算哨兵.md` §七（C1~C7）。

## 做到哪了（截至 05:0x）

| 项 | 状态 | 证据 |
|---|---|---|
| 器械搭建 | 完成 | `f17_r4c_seq.py` / `f17_r4c_run_arm.py`（R3 基座 + 收敛检测/仪器/消融/DOM/主日志扩展），桥钉口 8776；`_make_r4c.py` + `_fix_v2~v7.py` 补丁留档 |
| RED 先证（判据两跑制） | 完成 7/7 ok | `_redfirst_r4c.json`（X1/X2 判红 + C2 差分 + C3/C4 区分力 + 反事实） |
| C7 零产品改动 | 完成 | 8 文件 sha256 == Batch B `_final_sha256.json` 全等 |
| C1 注入复测（mode A） | **绿（核心）** | XG1：r4 D_div@fire+45.99s（respawn+3.3s）→ error 终态 + 收敛文案 DOM 在场 + 无谎报 success；`_c1_XG1.json` |
| C1 重试可用（DOM） | **红（产品缺口）** | SESSION scope 菜单无 regenerate（registry 源码）+ 收敛态无重试钮（DOM 计数）——**请示候选** |
| C2 消融回红 | 首次未命中（XA1 mode B/miss）→ **XA2 复跑中** | XA1 注入未命中（turn 于 kill 前 4.3s 收口）；已调 kill 提前至 ~8s 复跑 |
| C5 收敛帧送显 | 绿 | `_c5_XG1.json`（conv→首帧 时延，口径注记） |
| C6 主进程细勘 + V-2 | 完成（核心） | XG1：watchdog fire@fire+130.1s → reconcile completed → POST 完结（134.2s）；sentinel 早 84.4s；**V-2 根因更正 = 器械读取口径伪影（驱动端注入窗内 sleep，无观测动作）+ down 窗 939 帧证明浏览器存活** |
| C3/C4（F1/F2 live） | 待 YG1 | Y 臂 run（sub 3,4,5）+ instrument_dump |
| s0402 live 补全 | 待（run 后） | 计划 `c/s0402_gate_live/summary.json` + 抽样复跑 |

## 关键数字（XG1，mode A 绿样本）

- 注入：kill@fire+11.6s / down 31.1s / respawn healthz OK；桥恢复→收敛 = **3.3s**（阈值界 25s = T_DIV 15 + POLL 5 + ε 5）
- 哨兵触发 = **D_div**（文案「内核已收口但渲染侧未收到终态」）；终态 error；r4 全程 0 次 success 采样
- 桥探针 5s 节拍在桥日志可见（10 条）；模块在场自检 sentinelModule=true / T_DIV=15000 / bridgeBaseURL=8776 ✓
- 主进程：watchdog fire/reconcile/stream-finished 齐备（04:14:29.5/.7），POST duration 134.2s，均在 sentinel 收敛后 84.4s
- 场景二分：XG1=命中悬挂（绿）；XG2/XA1=注入未命中（turn 于 kill 前 3.0/4.3s 收口，非修复失败）；R3 X1/X2=命中（pre-fix 红 256.7/256.9s 悬挂）

## 未闭合项

1. C2 回红 live（XA2 复跑中——kill 提前 ~8s 保命中）。
2. C3/C4（YG1 待跑）；F1 阈值微调（如证据要求）未决。
3. C1「重试可用」产品缺口（agent session 无重试入口）——请示候选（选项：SESSION 菜单加回 assistant-regenerate / 接受手动重发 / 移交 F19）。
4. V-2 更正登记（R3 报告口径）需回写 note（主线程单 writer——本报告只呈）。
5. XG2/XA1 的 new-session 未成功告警（沿用种子会话）如实登记（XG1/XG2 fresh；XA1 seeded n=62）。

## 接续入口（若中断）

- 复算：`python f17_r4c_analyze.py redfirst | xrun <tag> | yrun <tag>`（需 run json 在 c/）。
- 续跑：`python _launch.py run_seqN <tags...>`（X 臂 kill 已调 2.5；Y 臂 sub 3,4,5）。
- 判读：C1 = judge_injection（自检门）· C2 = judge_ablation · C3/C4 = analyze_y（需 instrument_dump）· C5 = analyze_c5。
- 收尾清理：seq 自回收 dev node 树 + 桥 8776；I7 复核 `f17_r4c_i7check.py post_*`；确认 5174/9334/23335/4097/8776 全 free。

- @05:40 全部收口：YOFF=对照不显著（fpd 表在 _c34_YOFF.json）；I7 post_all 全 GREEN；第二落点已写（.trae/documents/20261006_模块0_F17R4C_live验证.md）；s0402 live 四件在 c/s0402_gate_live/。
