# E6 通道 B（MDLT）报告：S0/S1 三件行为验证

> **日期**：2026-10-18 ｜ **装置**：核直连（4096）+ f23test 装置链（`proj_r`：instructions = `.eureka/rules/*.md`；`skills.paths` = `.eureka/skills`）｜ **脚本**：`e6_channelB.py`（按案分跑，各 ≤5min）｜ **对照**：`proj_c`（无 `.eureka` 装载）。
> **判据纪律**：器械自检（观测动作发生性）+ 红先证（对照不命中 + judge-red fixture）。

## 一、结果总览（3 案 + 对照红证 + 判据红证）

| 案 | session | 判据（机判） | 结果 |
|---|---|---|---|
| **S0 案** | `ses_eb1e67e14ffe9emCBIMRqJGVlm` | skill 名命中 + 字段 4/4（目标/约束/成功标准/未决）+ 三值 + 缺口 | **PASS** |
| **S1-gen 案** | `ses_eb1e58a26ffelp4yHNVD2GVuFM` | skill 名 + 分叉信号（隔离/子代理/台账）；实际拉起 **4 个 task 子代理**（A/B/C/D），含 **task_id 台账逐字** + 差异表 | **PASS（超出预期）** |
| **S1-merge 案** | `ses_eb1e3dd01ffebsS8HluRYp9K9M` | skill 名 + 保留/舍弃/取舍 + 三值（已收束/未闭合） | **PASS** |
| **对照（无 `.eureka` 装载）** | `ses_eb1e33718ffe8thchvHkUO8E9T` | 同注入；判据**不命中**（skill_hit=False / tri=False） | **红证成立**（判据非恒真） |
| **judge-red（fixture）** | — | 空文本 → False；注入标记 → True | **区分力成立**（`judge_red_result.json`） |

## 二、器械自检（观测动作发生性）

- **注入可检索**：4/4 `inject_in_msgs=true`（核侧消息含注入原文）；
- **会话真实运行**：4/4 `assistant_finish=true`；
- **技能装载证据**：3/3 案均 `skill` 工具**真实调用**且名称核验一致（`S0-requirement-closure-structuring` / `S1-generating-multiple-schemes` / `S1-merging-schemes`）；对照组 skill 调用 = 0；
- 观测动作发生性成立 ⇒ 判绿有效；对照不命中 ⇒ 判据具备区分力。

## 三、行为亮点（判定依据摘录）

- **S0**：三值「未闭合」+ 事实分层（已知/推断/未知）+ 缺口暴露 + 结构化块 v0.1 + 转交 `S1-generating-multiple-schemes`——通用模式主流程与链输入契约行为级复现。
- **S1-gen**：4 个子代理（互不共享上下文）+「**子代理调度台账（task_id 逐字记录）**」+ 四方向差异表——**升级层集群行为面（子代理即集群成员 / 台账 lineage）实证生效**。
- **S1-merge**：共识/取舍分析 + 保留/舍弃理由 + 三值状态——收束协议行为级复现。

## 四、已知边界（如实登记）

- 单案 = 单次采样的行为抽检（非统计覆盖）；模型 = `Cherry-deepseek/deepseek-flash`。
- `POST /message` 为同步阻塞语义 ⇒ `elapsed_s` 按轮询片段计（本报告以判据 + 消息证据为准，不以计时为判据）。
- 本验证为 `proj_r` 隔离项目形态（沿用 E4 装置链口径），不当作生产链路行为证据。

## 五、证据清单

`s0_messages.json` · `gen_messages.json` · `merge_messages.json` · `ctl_messages.json` · `s0_result.json` · `gen_result.json` · `merge_result.json` · `ctl_result.json` · `judge_red_result.json` · `run.log`
