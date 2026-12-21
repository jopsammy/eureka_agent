# F17 极端 clump 复现刺探轮 —— 检查点 D_STATUS（2026-10-06 · 终态）

> 执行：F17 clump 刺探轮（独立 subagent，2026-10-06）。第二落点：`.trae/documents/20261006_模块0_F17极端clump复现刺探.md`（**已写**；s0401 = 工程交接锚点 ALLOWED）。
> 纪律：探针/脚本只落 `test_reports/f17_r4/d/**`；零产品码改动；不写 note/tasks/spec/current-note。
> 桥口：动态选空闲（8772~8779，8771 归他支线）；共享栈 5173/9333/23334/8770/4096 零触碰（I7 全等）。

## 做到哪了（终态）

| 项 | 状态 | 证据 |
|---|---|---|
| Skill `popper-sword-coding` + 写前 `s0401` | 完成 | 本轮开头 / 写报告前显式调用 |
| 既有数据深勘（阶段1） | 完成 | `d_dive_existing.json`：YG1-r1（100/5, .05）+ YOFF-r1（104/5, .048）双例；黑盒时间线佐证 kernel 侧快吐 |
| 器械复用改造（d/ 副本） | 完成 | `d_d_run_arm.py`（fire 锚修复 `__f17fire` + `uob` 提交序列 + `reads` chunk 记录 + dump 增列）；`d_d_seq.py`（动态桥/vite 口）；`d_d_launch.py`；`d_d_i7check.py`；`d_d_analyze_burst.py`；`d_d_report_stats.py` |
| 判据红先证（两跑制） | 完成 4/4 | `_burst_redfirst.json`：RED 反事实 ×3 触发 AssertionError；GREEN 4 参考例区分正确；合成反例 ✓ |
| live 批（6 run） | 完成 | 见下表 |
| 聚合统计（31 轮） | 完成 | `_burst_all.json` / `_burst_all.txt` |
| 波普尔分析 + 攻坚 task 定义 | 完成（未实施） | 第二落点 §4.3 / §4.4 |
| I7 收尾 | 完成 | prelaunch(15:27:55) 与 post_all(16:36:32) shared pids 全等；自有口全回收 |

## live 批结果（复现结论）

| run | tag | 状态 | 关键数字 |
|---|---|---|---|
| 0 | YG1 / YOFF（c/ 既有引证） | — | r1 双 clump（100/5、104/5）；YG1-r6 洪峰但帧连续（fpd 1.05）|
| 1 | YD1 | 完成 rc=0（三发：5174 EACCES → origin 隔离 provider → 修复通过） | 慢速 run，0 clump（全轮 max600ms ≤11）；uob/reads 探针在场 |
| 2 | YD2 | 完成 rc=0 | **r1 clump：65 段/327ms，uob=2，reads=3 chunk（max 5.0KB），帧 3，fpd .046** |
| 3 | YD3OFF | 部分（r1 慢速；r2 空回复；r3 提交锁中止） | 1 轮有效，0 clump（噪声登记） |
| 4 | YD4OFF | 完成 rc=0（6/6） | **r1 clump：101 段/983ms，uob=2，reads=3 chunk（max 7.5KB），帧 3，fpd .034** |

## 最终结算

- **复现成立：4/31 轮 clump600（12.9%）；首轮 4/6（67%）；非委派 4/16；委派轮 0/15**；洪峰（≥50/600ms）5/31。
- 根因链（仪器化）：大 chunk 批量到达（H1）→ 单任务内 F2 rAF cancel-reschedule 抵消 ⇒ 提交塌缩至 2 次（H2）→ 帧 2~3（H3）；fpd 指标另有合成器混淆（H4，建议 commit_fpd）。
- **F2 ON/OFF 无差**（2 例对 2 例；commit=2 同）⇒ F2 对洪峰不承重。
- 未闭合：H1 上游定位（provider vs 内核转发）/ 首轮相关性 n=6 / YG1-r6 帧膨胀歧义 / YD3OFF 噪声 / **价值裁决（是否开 R6、选向 A/B/C）**。

## 接续入口（若中断）

- 分析：`python d_d_analyze_burst.py scan <run_json...>`；聚合：`python d_d_report_stats.py`；红先证：`python d_d_analyze_burst.py redfirst`
- 复跑：`python d_d_launch.py runD<k> Y<tag> Y<tag>...`（d/ 目录内；动态口自选）
- 收尾纪律：I7 复核 `python d_d_i7check.py post_all`；确认 5175/9334/23335/8776/4098 全 free

## seq 追加日志（终态）

- 15:28:31 / 15:31:23 [seq] 序列启动 tags=YD1 ×2（首发因 5174 EACCES 失败；二发 origin 隔离 provider 失败）
- 15:45:16 / 15:59:12 [seq] run YD1 完成 rc=0（15:45 为二发失败样本；15:59 为三发成功 4/6）
- 16:13:39 [seq] run YD2 完成 rc=0 rounds=4/6
- 16:19:06 [seq] run YD3OFF 完成 rc=0 rounds=2/6 (aborted: r3-locked)
- 16:32:44 [seq] run YD4OFF 完成 rc=0 rounds=6/6
- 2026-10-07 03:35:57 [seq] 序列启动 tags=YR6A YR6OFF bridge=FAILED node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 03:35:58 [seq] 序列中止：桥不可用（A0x8 加硬——不进注定失败的 run）
- 2026-10-07 03:37:40 [seq] 序列启动 tags=YR6A YR6OFF bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 03:37:40 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 03:42:11 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=1/6 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 03:42:47 [seq] run YR6OFF 开始（reset 种子 + launch）
- 2026-10-07 03:50:53 [seq] run YR6OFF 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=1
- 2026-10-07 03:51:31 [seq] 序列完毕：{'YR6A': 0, 'YR6OFF': 0}
- 2026-10-07 03:53:57 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 03:53:57 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 03:57:55 [seq] run YR6A 完成 rc=1 I7[0/0/0/0] rounds=? raf=None anomalies=1 FATAL
- 2026-10-07 03:58:32 [seq] 序列完毕：{'YR6A': 1}
- 2026-10-07 04:02:03 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 04:02:03 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 04:16:23 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=5/6 raf=True anomalies=2
- 2026-10-07 04:17:00 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 04:19:38 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 04:19:38 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 04:29:02 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=2
- 2026-10-07 04:29:41 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 04:37:25 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 04:37:25 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 04:48:13 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 04:48:13 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 04:52:31 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=1/6 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 04:53:08 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 04:58:42 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 04:58:42 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 05:06:59 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=2
- 2026-10-07 05:07:37 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 05:42:35 [seq] 序列启动 tags=YR6A YR6OFF bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 05:42:35 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 05:49:58 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=1
- 2026-10-07 05:50:34 [seq] run YR6OFF 开始（reset 种子 + launch）
- 2026-10-07 05:57:45 [seq] run YR6OFF 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=0
- 2026-10-07 05:58:22 [seq] 序列完毕：{'YR6A': 0, 'YR6OFF': 0}
- 2026-10-07 06:00:22 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 06:00:22 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 06:04:42 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=1/6 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 06:05:19 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 06:10:00 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 06:10:00 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 06:14:26 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=1/6 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 06:15:03 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 06:19:44 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 06:19:44 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 06:24:04 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=1/6 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 06:24:42 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 06:28:59 [seq] 序列启动 tags=YR6A bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 06:28:59 [seq] run YR6A 开始（reset 种子 + launch）
- 2026-10-07 06:35:38 [seq] run YR6A 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=1
- 2026-10-07 06:36:16 [seq] 序列完毕：{'YR6A': 0}
- 2026-10-07 14:32:21 [seq] 序列启动 tags=YR6S1 YR6S2 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 14:32:21 [seq] run YR6S1 开始（reset 种子 + launch）
- 2026-10-07 14:45:03 [seq] run YR6S1 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=1
- 2026-10-07 14:45:40 [seq] run YR6S2 开始（reset 种子 + launch）
- 2026-10-07 14:51:48 [seq] run YR6S2 完成 rc=0 I7[1/1/1/1] rounds=0/6 (aborted: r1-locked) raf=True anomalies=3
- 2026-10-07 14:52:28 [seq] 序列完毕：{'YR6S1': 0, 'YR6S2': 0}
- 2026-10-07 14:56:14 [seq] 序列启动 tags=YR6S3 YR6S4 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 14:56:14 [seq] run YR6S3 开始（reset 种子 + launch）
- 2026-10-07 15:06:55 [seq] run YR6S3 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=2
- 2026-10-07 15:07:32 [seq] run YR6S4 开始（reset 种子 + launch）
- 2026-10-07 15:16:41 [seq] run YR6S4 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=1
- 2026-10-07 15:17:21 [seq] 序列完毕：{'YR6S3': 0, 'YR6S4': 0}
- 2026-10-07 15:20:25 [seq] 序列启动 tags=YR6S5 YR6S6 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 15:20:25 [seq] run YR6S5 开始（reset 种子 + launch）
- 2026-10-07 15:32:59 [seq] run YR6S5 完成 rc=0 I7[1/1/1/1] rounds=4/6 (aborted: r6-locked) raf=True anomalies=3
- 2026-10-07 15:33:35 [seq] run YR6S6 开始（reset 种子 + launch）
- 2026-10-07 15:44:42 [seq] run YR6S6 完成 rc=3221225786 json=MISSING
- 2026-10-07 15:45:20 [seq] 序列完毕：{'YR6S5': 0, 'YR6S6': 3221225786}
- 2026-10-07 15:55:09 [seq] 序列启动 tags=ZB1 ZB2 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 15:55:09 [seq] run ZB1 开始（reset 种子 + launch）
- 2026-10-07 16:00:32 [seq] run ZB1 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 16:01:09 [seq] run ZB2 开始（reset 种子 + launch）
- 2026-10-07 16:05:50 [seq] run ZB2 完成 rc=0 I7[1/1/1/1] rounds=1/3 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 16:06:27 [seq] 序列完毕：{'ZB1': 0, 'ZB2': 0}
- 2026-10-07 16:08:38 [seq] 序列启动 tags=ZB3 ZB4 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 16:08:38 [seq] run ZB3 开始（reset 种子 + launch）
- 2026-10-07 16:14:02 [seq] run ZB3 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 16:14:39 [seq] run ZB4 开始（reset 种子 + launch）
- 2026-10-07 16:19:57 [seq] run ZB4 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 16:20:35 [seq] 序列完毕：{'ZB3': 0, 'ZB4': 0}
- 2026-10-07 16:23:04 [seq] 序列启动 tags=ZB5 ZB6 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 16:23:04 [seq] run ZB5 开始（reset 种子 + launch）
- 2026-10-07 16:29:44 [seq] run ZB5 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=4
- 2026-10-07 16:30:21 [seq] run ZB6 开始（reset 种子 + launch）
- 2026-10-07 16:36:15 [seq] run ZB6 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=2
- 2026-10-07 16:36:53 [seq] 序列完毕：{'ZB5': 0, 'ZB6': 0}
- 2026-10-07 16:39:50 [seq] 序列启动 tags=ZB7 ZB8 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 16:39:50 [seq] run ZB7 开始（reset 种子 + launch）
- 2026-10-07 16:45:58 [seq] run ZB7 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 16:46:34 [seq] run ZB8 开始（reset 种子 + launch）
- 2026-10-07 16:52:56 [seq] run ZB8 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 16:53:34 [seq] 序列完毕：{'ZB7': 0, 'ZB8': 0}
- 2026-10-07 16:54:30 [seq] 序列启动 tags=ZB9 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 16:54:30 [seq] run ZB9 开始（reset 种子 + launch）
- 2026-10-07 16:58:53 [seq] run ZB9 完成 rc=0 I7[1/1/1/1] rounds=1/1 raf=True anomalies=2
- 2026-10-07 16:59:31 [seq] 序列完毕：{'ZB9': 0}
- 2026-10-07 17:02:10 [seq] 序列启动 tags=ZB10 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 17:02:10 [seq] run ZB10 开始（reset 种子 + launch）
- 2026-10-07 17:07:05 [seq] run ZB10 完成 rc=0 I7[1/1/1/1] rounds=2/2 raf=True anomalies=1
- 2026-10-07 17:07:43 [seq] 序列完毕：{'ZB10': 0}
- 2026-10-07 17:25:39 [seq] 序列启动 tags=ZB11 ZB12 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 17:25:39 [seq] run ZB11 开始（reset 种子 + launch）
- 2026-10-07 17:31:51 [seq] run ZB11 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 17:32:28 [seq] run ZB12 开始（reset 种子 + launch）
- 2026-10-07 17:38:20 [seq] run ZB12 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 17:38:58 [seq] 序列完毕：{'ZB11': 0, 'ZB12': 0}
- 2026-10-07 17:43:09 [seq] 序列启动 tags=ZB13 ZB14 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 17:43:09 [seq] run ZB13 开始（reset 种子 + launch）
- 2026-10-07 17:50:27 [seq] run ZB13 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=3
- 2026-10-07 17:51:04 [seq] run ZB14 开始（reset 种子 + launch）
- 2026-10-07 17:58:40 [seq] run ZB14 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=False anomalies=3
- 2026-10-07 17:59:18 [seq] 序列完毕：{'ZB13': 0, 'ZB14': 0}
- 2026-10-07 18:00:53 [seq] 序列启动 tags=ZB15 ZB16 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 18:00:53 [seq] run ZB15 开始（reset 种子 + launch）
- 2026-10-07 18:10:24 [seq] run ZB15 完成 rc=1 I7[1/0/0/0] rounds=? raf=None anomalies=1 FATAL
- 2026-10-07 18:11:00 [seq] run ZB16 开始（reset 种子 + launch）
- 2026-10-07 18:16:47 [seq] run ZB16 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 18:17:24 [seq] 序列完毕：{'ZB15': 1, 'ZB16': 0}
- 2026-10-07 18:21:50 [seq] 序列启动 tags=ZB17 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 18:21:50 [seq] run ZB17 开始（reset 种子 + launch）
- 2026-10-07 18:27:07 [seq] run ZB17 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 18:27:44 [seq] 序列完毕：{'ZB17': 0}
- 2026-10-07 18:32:56 [seq] 序列启动 tags=ZB18 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 18:32:56 [seq] run ZB18 开始（reset 种子 + launch）
- 2026-10-07 18:39:09 [seq] run ZB18 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=2
- 2026-10-07 18:39:46 [seq] 序列完毕：{'ZB18': 0}
- 2026-10-07 18:47:41 [seq] 序列启动 tags=ZB19 ZB20 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 18:47:41 [seq] run ZB19 开始（reset 种子 + launch）
- 2026-10-07 18:53:06 [seq] run ZB19 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 18:53:42 [seq] run ZB20 开始（reset 种子 + launch）
- 2026-10-07 19:00:08 [seq] run ZB20 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=2
- 2026-10-07 19:00:45 [seq] 序列完毕：{'ZB19': 0, 'ZB20': 0}
- 2026-10-07 19:04:48 [seq] 序列启动 tags=ZB21 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 19:04:48 [seq] run ZB21 开始（reset 种子 + launch）
- 2026-10-07 19:10:03 [seq] run ZB21 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 19:10:40 [seq] 序列完毕：{'ZB21': 0}
- 2026-10-07 19:19:13 [seq] 序列启动 tags=ZB22 ZB23 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 19:19:13 [seq] run ZB22 开始（reset 种子 + launch）
- 2026-10-07 19:25:32 [seq] run ZB22 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=2
- 2026-10-07 19:26:09 [seq] run ZB23 开始（reset 种子 + launch）
- 2026-10-07 19:31:00 [seq] run ZB23 完成 rc=0 I7[1/1/1/1] rounds=1/3 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 19:31:37 [seq] 序列完毕：{'ZB22': 0, 'ZB23': 0}
- 2026-10-07 19:34:55 [seq] 序列启动 tags=ZB24 ZB25 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 19:34:55 [seq] run ZB24 开始（reset 种子 + launch）
- 2026-10-07 19:40:20 [seq] run ZB24 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 19:40:57 [seq] run ZB25 开始（reset 种子 + launch）
- 2026-10-07 19:46:26 [seq] run ZB25 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 19:47:03 [seq] 序列完毕：{'ZB24': 0, 'ZB25': 0}
- 2026-10-07 19:54:19 [seq] 序列启动 tags=ZB26 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 19:54:19 [seq] run ZB26 开始（reset 种子 + launch）
- 2026-10-07 19:59:42 [seq] run ZB26 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 20:00:19 [seq] 序列完毕：{'ZB26': 0}
- 2026-10-07 20:06:17 [seq] 序列启动 tags=ZB27 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 20:06:17 [seq] run ZB27 开始（reset 种子 + launch）
- 2026-10-07 20:11:36 [seq] run ZB27 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 20:12:13 [seq] 序列完毕：{'ZB27': 0}
- 2026-10-07 20:12:40 [seq] 序列启动 tags=ZB28 ZB29 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 20:12:40 [seq] run ZB28 开始（reset 种子 + launch）
- 2026-10-07 20:18:04 [seq] run ZB28 完成 rc=0 I7[1/1/1/1] rounds=3/3 raf=True anomalies=1
- 2026-10-07 20:18:40 [seq] run ZB29 开始（reset 种子 + launch）
- 2026-10-07 20:23:29 [seq] run ZB29 完成 rc=0 I7[1/1/1/1] rounds=1/3 (aborted: r2-locked) raf=True anomalies=1
- 2026-10-07 20:24:06 [seq] 序列完毕：{'ZB28': 0, 'ZB29': 0}
- 2026-10-07 21:42:16 [seq] 序列启动 tags=ZB30 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 21:42:16 [seq] run ZB30 开始（reset 种子 + launch）
- 2026-10-07 21:49:59 [seq] run ZB30 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=2
- 2026-10-07 21:50:36 [seq] 序列完毕：{'ZB30': 0}
- 2026-10-07 21:54:16 [seq] 序列启动 tags=ZB31OFF bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 21:54:16 [seq] run ZB31OFF 开始（reset 种子 + launch）
- 2026-10-07 22:00:23 [seq] run ZB31OFF 完成 rc=0 I7[1/1/1/1] rounds=4/6 (aborted: r5-locked) raf=True anomalies=2
- 2026-10-07 22:01:00 [seq] 序列完毕：{'ZB31OFF': 0}
- 2026-10-07 22:13:36 [seq] 序列启动 tags=ZB32 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 22:13:36 [seq] run ZB32 开始（reset 种子 + launch）
- 2026-10-07 22:21:19 [seq] run ZB32 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=2
- 2026-10-07 22:21:57 [seq] 序列完毕：{'ZB32': 0}
- 2026-10-07 22:31:06 [seq] 序列启动 tags=ZBAON bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 22:31:06 [seq] run ZBAON 开始（reset 种子 + launch）
- 2026-10-07 22:34:56 [seq] run ZBAON 完成 rc=1 I7[0/0/0/0] rounds=? raf=None anomalies=0 FATAL
- 2026-10-07 22:35:34 [seq] 序列完毕：{'ZBAON': 1}
- 2026-10-07 22:39:42 [seq] 序列启动 tags=ZB33AON bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 22:39:42 [seq] run ZB33AON 开始（reset 种子 + launch）
- 2026-10-07 22:52:54 [seq] run ZB33AON 完成 rc=0 I7[1/1/1/1] rounds=5/6 raf=True anomalies=3
- 2026-10-07 22:53:32 [seq] 序列完毕：{'ZB33AON': 0}
- 2026-10-07 22:56:21 [seq] 序列启动 tags=ZB34 bridge=OK node=C:\Program Files\nodejs api_pin=23335
- 2026-10-07 22:56:21 [seq] run ZB34 开始（reset 种子 + launch）
- 2026-10-07 23:02:55 [seq] run ZB34 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=1
- 2026-10-07 23:03:33 [seq] 序列完毕：{'ZB34': 0}
