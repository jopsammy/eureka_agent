# f38-b · W40-A/B/C · 租约根因证伪 + 驱动修复 + ③ 补采 —— **A 部分坐实；空窗≤30% 未达；B/C 未执行**

> 执行叶：f38-b W40-A/B/C（叶；G0 点名锚定 #1）。run 根：`test_reports/f38/f38b_w40_arms_20261126T142331Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0；producer sha `6b61d411…ab7df`（只读未改）。
> **只设 env**：`EUREKA_LEASE_TTL_MS=300000`（`LEASE_ENV.txt` 登记；**未改 modules/模块i 代码**）。

## 1. 一句话状态

A 证伪：**设 `EUREKA_LEASE_TTL_MS=300000` 后 `lease_expired` 命中 = 0**（tA2，vs 基线报告 lease_expired>0）⇒ **租约 TTL 根因方向坐实**；但 **空窗率 50%（tA2: T=2，1 空=X 拒写轮）、非空窗 1（<2）**，tA1 **TIMEOUT(300s, 无 replay)** ⇒ **空窗≤30% 未达**（样本 T 小/合并主导，非 lease）。按门 **停止，不进 B/C**。S3=14、S2k3=22 未变。

## 2. A 证伪（TTL=300000 vs 基线）

| 样本 | TTL | 结果 | 窗 | 空窗率 | lease_expired 命中 | write_ok 分布 |
|---|---|---|---:|---|---:|---|
| 基线 W38B2(9case) | 30s(默认) | — | 45 | 66.7% | >0（见根因报告 lease 相关） | {0:30,6:10,12:3,18:1,24:1} |
| 基线 W39 cal1 | 30s | PASS | 4 | 75% | >0 | {0:3,6:1} |
| **tA1** | **300000** | **TIMEOUT(300)** | — | — | 无 replay | — |
| **tA2** | **300000** | PASS | 2 | **50%** | **0** | {0:1,6:1} |

- **证据**：`tA2/raw_replay/tA2.jsonl`（`lease_expired` 子串命中 0）；`adapter/tA1b/summary.json`(TIMEOUT)、`adapter/tA2b/summary.json`(PASS)。
- **判读**：lease 过期**已消除**（根因 TTL 坐实，方向明确）；tA2 唯一空窗 = X 拒写轮（设计内）；T=2 说明仍有 **prompt 合并**（另一问题），非 lease。**空窗≤30% 因样本 T=2/X 占比未达标**，不能宣称 A 全达标。

## 3. B（驱动修复+标定）/ C（补采）未执行

- 依门「A 空窗≤30% 未达 ⇒ 停下报告（不白烧）」：**B 未实施、C 未采集（0 case）**。
- B 待做（已设计，采集侧）：① `lease_expired`→重建 session 重发 turn；② 每 turn 2–3 写（避撞 TTL）；③ settle≤2s；④ `single_write_max_bytes` 从 `step_trace` 取真值（修派生 bug）；随后标定 2 case（空窗≤30% & 非空窗≥2）。

## 4. 关键结论与建议（呈裁决）

1. **租约根因坐实**：TTL=300000 后 `lease_expired=0`（直接因果标记消除）。**"模型不写"表述作废**（根因报告已推翻）。
2. **残余空窗主因转为「prompt 合并 / T 过小（T=2）+ X 拒写轮占比高」**，非 lease。要达 empty≤30% 需 B 的驱动节拍修复（2–3 写/turn + 减少合并），并复测。
3. **建议**：批准 **B 驱动修复 + 标定**（不涉产品、仅采集脚本；TTL env 可续用 300000；必要时用已批 8min 豁免做标定）→ 达标再 C 补采 S3/S2k3。**本叶未改产品、未改 V9、未伪报。**

## 5. Provenance + 清理

- producer sha `6b61d411…`（只读未改）；kernel 以 `EUREKA_LEASE_TTL_MS=300000` 启动（`logs/` 留存）。
- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md --approved-overrun --approval-ref f38b-W40-tA`；tA2 PASS、tA1 TIMEOUT。
- 清理：kernel 树(38020,30288,28896,4764,5748,27660)、bridge 树(28360,37692,25768,32648) 精确 kill；24814/24815 FREE；23333 pid32644 未动；默认 off/S0；avail 12360。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 证伪（TTL env）：M4=叶｜TSL#I-7｜lelouch#只设 env 不改模块i、单一变量对照。
- 判定/停：M4=叶｜TSL#I-7｜lelouch#lease=0 坐实方向、空窗未达标即停不白烧、四值不压扁。
- 收尾/报告：M4=叶产物=本报告+证据｜TSL#（呈报）｜lelouch#不自闭合、返回闸门包（需裁决进 B 修复+标定）。

---

## §B/C（W40b）：驱动修复 + 标定达标 + ③ 补采

> run 根：`test_reports/f38/f38b_w40b_arms_20261126T143105Z/`。**TTL env 保持 `EUREKA_LEASE_TTL_MS=300000`（仅 env，未改模块i 代码；`LEASE_ENV.txt`）**。
> 驱动修复（采集侧 `w40b_driver.py`）：① 每 turn **3 写**（避撞 TTL）；② turn settle **2s**；③ W-turn `write_ok delta==0` **重试 1 次**（lease 感知，`lease_expired` 检测标记）；④ 不依赖 summary 的 single_write 字段。

### B 标定（2 case，S2 dense，8min 墙 + human-approved）
| case | 窗 | 空窗率 | 非空窗(≥3写) | lease_expired | 墙 |
|---|---:|---|---:|---:|---:|
| tB1b | 4 | **25%** | 3 | **0** | 362s |
| tB2b | 4 | **25%** | 3 | **0** | 303s |
⇒ **达标**（empty≤30%、非空≥2 每窗≥3写、lease=0、wall≤480）。**根因（lease TTL）与修复均坐实**。

### C 补采（S3×4 + S2k3×3；有效 5，排除 2）
| 臂 | case | 窗 | 灾点 | step≤counter | 连续 | 四值 |
|---|---|---:|---:|---|---|---|
| S3 | c3a | 5 | 3 | ✅ | ✅ | PASS |
| S3 | c3b | 5 | 5 | ✅ | ✅ | PASS |
| S3 | c3c | 3 | 11 | ✅ | ✅ | PASS |
| S3 | c3d | 3 | 6 | ❌(step_wi4>3) | ❌ | **FAIL 排除** |
| S2k3 | c2a | — | — | — | — | TIMEOUT/NO_SUMMARY 排除 |
| S2k3 | c2b | 6 | 5 | ✅ | ✅ | PASS |
| S2k3 | c2c | 4 | 6 | ✅ | ✅ | PASS |

**V9 归属（selfcheck_equal=true）**：新窗 S3 empty3/nonempty10；S2k3 empty3/nonempty7。
- **S3 V9-holdout 灾点 14 → 26（+12，差 −4，未达 30）**。
- **S2k3 22 → 28（+6，差 −2，未达 30）**。

**资源曲线**：avail 14.0–17.7GB（全程 ≥7000，安全；并行≤2）。**lease_expired 每 case=0（器械自检通过）**。

**剩余**：S3 差 −4、S2k3 差 −2（均小额）⇒ 再 1 小批（S3×1–2、S2k3×1）即可达 30；本波 case 数 2 标定+4 S3+3 S2k3 = 9（≤12 豁免内）。

- 清理：kernel/bridge 树精确 kill；24814/24815 FREE；23333 未动；默认 off/S0。

---

## §C2（W40-C2）：补齐尝试 —— BLOCKED（资源门，非产品）

> run 根：`test_reports/f38/f38b_w40c2_arms_20261126T151408Z/`。TTL env=300000（env-only，`LEASE_ENV.txt`）；W40-B 已修驱动（3写/turn、settle 2s、lease 重试）；豁免 ref=human-2026-11-26-w39-cui-s3-s2k3-backfill（8min 墙）。真核+真 provider+真写。

**结果：0 有效 case —— 两跑均 `BLOCKED(resource_avail_low)`（非产品红/绿）**
| case | 臂 | 进度 | 中止原因 | 四值 |
|---|---|---|---|---|
| d3a | S3 k3 | 跑在 turn3（dw=3写），avail 跌 5950 | adapter 资源门确认低（streak3，floor 6144） | **BLOCKED(resource_avail_low)** |
| d3b | S3 k3 | 跑在 turn2（dw=6写），avail 跌 5948 | 同上 | **BLOCKED(resource_avail_low)** |

- **器械自检**：preflight PASS（avail 9892/9918）；合流期 avail 漂至 ~5950 → adapter 明确资源停手（**未进被测路径完整段**，非产品结论）；两跑均无 summary、无窗口计入。
- **资源根因（外部负载，非本波）**：本机 avail≈6.1GB（总 28GB），主耗为**他方**进程：`node`×2（1928+1749MB）、opencode 会话×4（≈4.2GB）、electron×3 等；**本波自栈仅 ~155MB（kernel 40 + guard 44 + bridge 71）**。并行 2 致写入期 avail 跌穿 6144；即便串行亦仅余 ~6.0–6.2GB，贴门不稳。
- **结论**：在 ≤12 case 豁免与 ≥6144 运行门双重约束下，**本轮无法安全补齐**；按四值**如实记 BLOCKED**，不回填、不伪填、不计入 S3/S2k3 灾点。
- **累积维持**：**S3 V9-holdout 灾点 = 26（差 −4，未达 30）；S2k3 = 28（差 −2，未达 30）**（§B/C 值不变）。
- **豁免用量**：2 标定 + 4 S3 + 3 S2k3 = **9 有效**；+2 资源 BLOCKED（C2）= 11 跑 ≤12。余 1 槽——但资源门不允许，**保留**给下一窗 avail 恢复后单发 1 case（建议串行、非并行）。
- **清理**：kernel/bridge 树精确 kill；24814/24815 FREE；23333 未动（pid32644 为他方）；默认 off/S0。
- **下一步（供 group lead）**：待外部负载下降使 avail≥7000 且稳定，**串行单发 1 S3 k3 case**（优先补 S3 的 −4）；S2k3 的 −2 视剩余槽位/资源另定；不得并行以免再跌穿门。

---

## §C3（W40-C3）：清自栈 + 串行收口 —— S2k3 达标 32，S3 维持 26

> run 根：`test_reports/f38/f38b_w40c3_arms_20261126T152220Z/`。TTL env=300000（env-only）；W40-B 已修驱动；**串行**（parallel=1）；豁免 ref=human-2026-11-26-w39-cui-s3-s2k3-backfill；真核+deepseek-flash+真写。

**自栈清理**：C2 后我的 kernel 16196 树已 kill；本轮核查 `aep.shard_worker` 均属**他方 kernel（父 39092 等）非我 PID 树 → 未动**；24814/24815 FREE；avail 稳定 9611–9700 才起栈。`selfstack_cleanup.txt`。

**采集（1 有效；S2k3 优先）**
| 臂 | case | 窗 | 灾点 | step_wi | 连续 | V9-holdout | lease_expired | avail_min | 墙时 | 四值 |
|---|---|---:|---:|---|---|---|---|---:|---:|---|
| S2k3 | d2a | 4 | 7 | [2,3,4] | ✅ | 窗3(4灾点) | **False** | ≥6144(起 9528→10155) | 375s | **PASS** |

器械插曲（均器械侧、非产品）：① 首跑 `--arm S2k3` 被 argparse 拒（choices S0/S2/S3），改 `--arm S2 --k 3`；② 复用 evidence 目录被 `evidence_dir_not_unique` 拦，改 d2a_r2 新目录。两插曲 wall≈0，未产产品值。

**V9 归属复算自证**（salt=`SPLIT_V9_SALT_f38b_20261126`；arm=S2）：新窗 4（empty=窗1 N1→holdout 0；nonempty=窗2/3/4 N3→holdout 1=窗3，h=5dec08d289 最小）。窗3 灾点 4 → **holdout +4**。`selfcheck_equal=true`（window_keys/new_split_assignment/aggregate.json）。

**累积（终态）**
- **S2k3：28 → 32 ✅ 达 ≥30**（+4）。
- **S3：维持 26 ❌ 差 −4**（豁免 12 次墙时跑已用满：B/C 9 + C2 2(214s×2) + C3 1(375s)=12；无余槽补 S3）。
- **产物**：`window_keys.jsonl`(4)、`new_split_assignment.jsonl`(4)、`aggregate.json`(selfcheck_equal=true)、`LEASE_ENV.txt`、`EXEMPTION.txt`、`selfstack_cleanup.txt`、`d2a\{arm_step_summary.json,step_trace.jsonl}`、`adapter\d2a_r2\*`。

**清理**：kernel 38744/guard 39740/bridge 35968 树精确 kill；24814/24815 FREE；23333 pid32644 未动；avail_final=10953；默认 off/S0。

- **剩余**：**S3 −4**（需 ≥1 个 S3 k3 case 且其 V9-holdout 累计 ≥4 灾点）；建议**新豁免窗口**或**下一波**单发 1–2 S3 case 补齐；S2k3 已达标不再加。
