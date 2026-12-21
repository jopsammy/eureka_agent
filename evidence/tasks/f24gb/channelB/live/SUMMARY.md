# GB-B2 · L-1 live window (offset 47) · SUMMARY

> 2026-11-07 · 叶 = L-1（GB-B2 live 窗口叶）· **不宣称 B2 / GB1 闭合**。
> 入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；单案 ≤120s；shard whole ≤250s（`--approved-overrun`）；step/stall 30s。

## 1. 前置门

- `launch_instance.py --offset 47` → launcher_pid = **31164**；实例 pid = **23848**。
- `preflight_offset.py --offset 47` = **PASS**（14/14）；端口 vite 5220 / cdp 9380 / api 23380；共享核 4096(pid 3300) / 桥 8770(pid 11180) 只读；人类 Cherry 23333(pid 16492) 未触碰。
- preflight 证据：`preflight_47_round3.json`（avail 10928MB，实例 RSS 473.7MB）。

## 2. 本轮新增六值（路径级）

| 路径 | 六值 | 说明 |
|---|---|---|
| B01-G01 | **PASS** | G2 R3 修复后重跑：ring6 panel_present（panel_title OR key_hits+TodoWrite excluded），panel red-first pair_ok |
| B01-G02 | — | 单轮子路径 PASS 保留；多轮/长会话未执行 |
| B01-G03 | **PASS** | 4 工具集合超集 + bash echo 等值 + UI tool cards |
| B01-G04 | TIMEOUT | edit/reload >120s |
| B01-G05 | **PASS** | K2C=0 / coverage=1.000（D1 终态） |
| B01-G06 | TIMEOUT | golden v3 >120s |
| B01-G07 | UNDECIDABLE | e29a 导出包 ok，但无可机判二元 oracle |
| B01-G08 | — | 三方对账未执行 |
| B02-V02 | FAIL | probe verdict=失败（c1=False） |
| B02-V03 | FAIL | stale 硬编码 SUB_ID（c1/c4 fail） |
| B02-V04 | TIMEOUT | 三类型治理流 >120s |
| B02-V05 | **PASS** | reject 等价 + 账本 clean |
| B02-V06 | TIMEOUT | Homura 多轮 >120s |
| B02-V07 | **PASS** | GN-004 hard-spawn 通过 |
| B02-V08 | TIMEOUT | Geass dispatch >120s |
| B02-V09 | FAIL | B1_PASS=false（dom_kinds_distinct=false） |
| B02-V10 | BLOCKED | 探针硬编码人类 Cherry API 23333；一次 403、未建会话；不重跑 |
| B02-V14 | TIMEOUT | d8 allow/ask >120s |
| B03-D01 | TIMEOUT | delegation >120s |
| B03-D02 | TIMEOUT | delegation >120s |
| B03-D03 | UNDECIDABLE | case27（3 脚本之一）无二元 verdict；部分覆盖 |
| B03-D04 | **PASS** | concurrent delegation（r1.json） |
| B03-D05 | TIMEOUT | two-task >120s |
| B03-D07 | UNDECIDABLE | e18 仅观测 JSON；e19 未跑 |
| B03-D10 | BLOCKED | e28 硬编码 23333；未跑 |
| B04-F14 | UNDECIDABLE | k2c_n=0 观测到，但无二元 verdict |
| B04-F15 | UNDECIDABLE | case40 verdict_entry=红 写 legacy EV root；选择器/抽取未核（D-T2） |
| B05-E01 | TIMEOUT | gov delegation >120s |
| B05-E02 | TIMEOUT | nested recall >120s |
| B05-E04 | TIMEOUT | replay combo >120s |
| B05-E06 | TIMEOUT | t9ob28 recon >120s |
| B05-E08 | **PASS** | i7_channel_alive=true / post_release health 200 |
| B05-E09 | TIMEOUT | long session >120s |
| B05-E11 | BLOCKED | 探针写共享 test_reports 路径 + 共享桥压测；未 origin 安全化，不跑 |

## 3. 计数（折叠后）

- 路径 65：PASS **7** / FAIL **3** / UNDECIDABLE **5** / TIMEOUT **14** / BLOCKED **25** / — **11**。
- 覆盖点 136：PASS **25** / FAIL **6** / UNDECIDABLE **16** / BLOCKED **78** / — **11**。
- 本轮尝试路径：**32**（19 round2 + 12 S-A1 + G2 重跑）；新增 PASS 7。

## 4. 资源 / 墙

- 适配器 run：23；case：38；累计 case wall ≈ **2051.7s**。
- 资源峰值：avail_min **7859.2MB**（≥6144）；adapter RSS max **27.7MB**；child RSS max **295.7MB**（<1GB）。
- 无 orphan（各 case `orphans.json` = []）。

## 5. 器械修正（D-T1~D-T5）

- D-T2：b3 注入选择器（placeholder/enabled，替代 `querySelector('textarea')` 首元素）。
- D-T2：`sys.modules` 别名，令 `import f13_b3_lib` 命中已 patch 模块。
- D-T2：override relay 增加 heartbeat + stdout tee（修 STALL / 捕获 verdict）。
- D-T3：override verdict 读取限定声明 case dir + `since=run start`，剔除 cross-case stale。

## 6. 事故 / 残余

- e27/e28 硬编码 `http://127.0.0.1:23333`（人类 Cherry）；e27 发出一次 403 请求（未建会话）；两条标记 BLOCKED，未重跑。
- case40/56/57/62 的 b6/b7 `save()` 仍写 legacy `.trae` 证据根（run_f13_offset 未 patch b6/b7）；已登记，未重跑。
- 仍 BLOCKED：B02-V01(resource)、B02-V10、B03-D10、B03-D11、B04-F01..F08、B04-F10/F11、B04-F12/F13、B04-F16、B05-E01.. 等长窗/共享面/缺失探针（见 `path_status.json`）。
- 待执行：B01-G02 多轮/长会话、B01-G08 三方对账、长窗 12 shard、缺失探针 3。
- **不宣称 B2/GB1/136 闭合。**

---

## 7. L-1b 复核 / 止损（2026-11-07，offset 47）

> append；详情 = `ledger/l1_b2_triage_brief.md`。**不宣称 B2/GB1 闭合。**

- 前置：launcher_pid 3868 / 实例 pid 32468；preflight PASS 14/14（`preflight_47_l1b.json`）；端口 5220/9380/23380；共享核/桥只读；人类 Cherry 未触碰。
- 越界封堵：b6/b7 EV_ROOT 重定向 + legacy fail-closed（case40 重跑落 `B_47/B6`，legacy `r1_entry_scan.json` MD5 `9235D6…` 未变）；e27/e28 `23333→23380` + per-offset AGENT_ID + 双重 fail-closed（无 403）。
- 重跑：**B02-V09 PASS**（D-T2 幂等开面板）；**B02-V10 PASS**（offset API/AGENT_ID + D-T2；D-T4 A 抖动 caveat）；**B03-D10 TIMEOUT**（边界止血，结构长窗）。
- FAIL 归因：B02-V02 = D-T3 非法契约 target（治理正确拒绝，非产品红）；B02-V03 = D-T5 stale SUB_ID（非产品红）。**均保留 FAIL。**
- TIMEOUT 14 条 = D-T4 结构长窗（不在 long_shards）；**消除 0**。UNDECIDABLE 5 条保持（B04-F15 legacy 已修但前置不满足；B03-D07 e19 补跑 B1 PASS/B2 未到达；B04-F14 弱 oracle）。
- **六值（路径 65）**：PASS 9 / FAIL 2 / UNDECIDABLE 5 / TIMEOUT 15 / BLOCKED 23 / — 11（前 7/3/5/14/25/11）。
- **六值（点 136）**：PASS 26 / FAIL 5 / UNDECIDABLE 16 / BLOCKED 78 / — 11（前 25/6/16/78/11）。
- 资源：adapter run 10 / case wall ≈204.8s；avail_min 8542.6MB；adapter RSS max 27.6MB；child RSS max 51.6MB；无 orphan。
- 重算：`python -X utf8 test_reports/f24gb/channelB/live/update_l1b_results.py`。**B2/GB1/136 未闭合。**

---

## 8. L-1c 长窗 shard（2026-11-07，offset 47）

> append；详情 = `ledger/l1_b2_shard_brief.md`。**不宣称 B2/GB1/136 闭合。**

- 前置：launcher_pid 6176 / 实例 pid 24012；preflight PASS 14/14（`preflight_47_l1c.json`）；端口 5220/9380/23380；共享核 4096(9892) / 桥 8770(11180) / 人类 Cherry 23333(16492) 只读，owner 前后不变。
- 新增 `run_shard_offset.py`（一 shard = 一 adapter case；原探针零修改；终局执行原 assert/reload 块）。
- **TIMEOUT 消除 4 / 14**：
  - **B05-E09 PASS**（20 轮 5×4 + live/assert；20+20、marks 20/20、首屏 5/5、UI⊆核）。
  - **B01-G06 PASS**（3 轮 1+2 + 原 reload/join；join_four_faces=true）。
  - **B02-V04 UNDECIDABLE（D-T3）**：6 轮独立 shard；4 合法轮通过，2 contract 轮 target 域外被受理口正确拒收。
  - **B02-V08 UNDECIDABLE（D-T3）**：2 contract 轮 target 域外，Geass 结构性不可达。
  - 其余 10 条保持 TIMEOUT + D-T4，`chains/path_status.json` 逐案 `l1c_shard_feasibility`。
- **六值（路径 65）**：PASS **11** / FAIL **2** / UNDECIDABLE **7** / TIMEOUT **11** / BLOCKED **23** / — **11**（前 9/2/5/15/23/11）。
- **六值（点 136）**：PASS **32** / FAIL **5** / UNDECIDABLE **22** / BLOCKED **68** / — **9**（前 26/5/16/78/11）。
- 有效链路 run 19 / case wall ≈950.7s；2 个 approved-overrun shard（149.5s / 154.2s，case 240，<300s）；avail_min 8305.7MB；adapter RSS 27.6MB；child RSS 61.1MB；无 orphan。
- 清理：`taskkill /PID 6176 /T /F`；5220/9380/23380 已关闭；未写 legacy `.trae` 证据、未碰 offset 45/48。
- 重算：`python -X utf8 test_reports/f24gb/channelB/live/update_l1c_results.py`（先 L-1b 再 L-1c）。**B2/GB1/136 未闭合。**

---

## 9. L-1d 可 shard 续跑（2026-11-07，offset 47）

> append；详情 = `ledger/l1_b2_shard2_brief.md`。**不宣称 B2/GB1/136 闭合。**

- 前置：offset 47 起始 FREE（offset 45 在跑，隔离未碰）；`launch_instance.py` → launcher 34976 / 实例 3376；preflight PASS 14/14（`preflight_47_l1d.json`）；端口 5220/9380/23380；共享核 4096(9892) / 桥 8770(11180) / 人类 Cherry 23333(16492) 只读，owner 前后不变。
- `run_shard_offset.py` 新增 7 案 **act/settle**：act 注入+持久化 identity 后退出；settle 跳注入、固定 identity、**逐字执行原 waits/asserts**。
- **TIMEOUT 消除 7 / 7（6 PASS + 1 FAIL）**：
  - **B01-G04 PASS**（edit completed + 文件指纹 + 首屏 2/2；settle 170.2s overrun）。
  - **B02-V14 PASS**（9/9 D8：todowrite allow + 子域隔离）。
  - **B03-D01 PASS**（五项①-④全真；ask N/A D-T5）。
  - **B03-D05 PASS**（①②③全真；D-T2 part-time 修复 + 基线持久化）。
  - **B05-E01 PASS**（9/9 X-1：child 归属链 + 零串扰）。
  - **B05-E02 PASS**（6/6 X-4：嵌套反查 + GN-004 对照）。
  - **B02-V06 FAIL**（c1 锚点 PASS；c2 U1=0；c3 Homura children 4>2；非 shard 造成）。
- **六值（路径 65）**：PASS **17** / FAIL **3** / UNDECIDABLE **7** / TIMEOUT **4** / BLOCKED **23** / — **11**（前 11/2/7/11/23/11）。
- **六值（点 136）**：PASS **52** / FAIL **8** / UNDECIDABLE **21** / BLOCKED **47** / — **8**（前 32/5/22/68/9）。
- adapter run 20（有效 14 + trial 6）/ case wall ≈650.4s；唯一 >120s = B01-G04/settle 170.164s（--approved-overrun <300s）；avail_min 8409.4MB；adapter RSS 27.6MB；child RSS 54.7MB；无 orphan；无 legacy `.trae` 写；未碰 offset 45/48。
- 清理：`taskkill /PID 34976 /T /F`；5220/9380/23380 已关闭。
- 重算：`python -X utf8 test_reports/f24gb/channelB/live/update_l1d_results.py`（先 L-1b、L-1c，再 L-1d）。**B2/GB1/136 未闭合。**
