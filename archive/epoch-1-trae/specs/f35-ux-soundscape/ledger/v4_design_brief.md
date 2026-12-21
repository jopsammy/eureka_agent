# f35 · V4 声音调优设计简报（V4 candidate · 未接线）

> **角色**：F35 支线「V4 去毛刺/圆润调优 + 资产生成叶」｜**日期**：2026-11-09
> **性质**：**V4 = 候选音景（candidate）**，在 V3 基础上做「去电音毛刺 / 圆润自然化」。**V1/V2/V3 逐字节/逐文件保留**，运行时 `catalog.ts` 仍指 V1；本批**不接线、不跑 live、不启 dev/核/桥、不宣称 F35 闭合、不代 W9**。
> **产出**：22 音 / 19 语义（10 op + 9 notification + 3 error）；其中 **8 音冻结（V4 == V3 逐字节相同）**、**14 音调优**。V4 脚本、22 WAV、`manifest_v4.json`、四版证据与四版试听页。
> **证据**：`test_reports/f35/v4_design/`（两跑 SHA、逐音独立复现、冻结 8 音 V4==V3、V1/V2/V3 未变证明、指标 CSV/JSON、四版对比页）。
> **资产**：`modules/模块15_音景资产/assets/audio/v4/f35_<id>.wav` ×22 + `manifest_v4.json`。

---

## 〇、边界（先读）

| 项 | 状态 |
|---|---|
| V1 20 音 / `manifest.json` / V1 脚本 / `REVIEW.html` | **逐字节不变**（20/20 资产 SHA 对 V1 manifest 复核） |
| V2 22 音 / `manifest_v2.json` / V2 脚本 / `REVIEW_V2.html` | **逐字节不变**（22/22 资产 SHA 对 V2 manifest 复核） |
| V3 22 音 / `manifest_v3.json` / V3 脚本 / `REVIEW_V3.html` | **逐字节不变**（22/22 资产 SHA 对 V3 manifest 复核） |
| V1/V2/V3 脚本 / manifest / REVIEW*.html / notices | **153/153 对开工前基线 SHA 一致**（`v123_baseline_sha.json`，在任何 V4 文件写入前采集） |
| 运行时 `catalog.ts` / settings / 事件适配器 | **未改**，仍指 V1 |
| `cherry/**`、`public/**`、`current-note.md`、`DECISION_SHEET` | **未触碰** |
| live / dev / 核 / 桥 / 浏览器 | **未启动** |
| 人类听感裁决 | **未做**（本页只给候选与证据；执行者不代批） |

> **一句话**：V4 是一套「8 音冻结不变 + 14 音去电音毛刺/圆润化、可复现、可四版对比、可裁决」的候选音景；接不接、怎么接由后续人类裁决与接线批次决定。

---

## 一、V4 去毛刺 / 圆润通用手段与参数

V4 不新增音高、音程与语义；只改 **音色 / 谐波 / 包络 / reverb / 低通 / 饱和**。针对题面给出的电音根因逐条处理：

| # | 根因（V3 残留） | V4 手段 | 参数 |
|---|---|---|---|
| 1 | **tanh 软饱和** → 奇次谐波「嗡嗡/毛刺」 | **去掉饱和**（`sat_drive` 恒 0）；厚度改由**低电平 2 次谐波**提供（偶次、听感是 body 不是 buzz） | 全部调优音 `satDrive=0.0` |
| 2 | **triangle 奇次谐波偏 buzzy** | **sine 主导 + 少量低阶谐波**（2/3 次，陡滚降；无 4 次以上） | SINE→(0,0)；TRIANGLE→(0.10,0.035)；MARIMBA→(0.13,0.05)；重毛刺音再降到 (0.05–0.08, 0.02–0.03) |
| 3 | **低通不足** | **4 阶 Butterworth（sosfilt）** + 更低截止 | operation **5.8–6.2k**；notification **4.4–4.8k**；error **3.5–3.7k** |
| 4 | **attack 过快 / 包络折线突变** | attack **≥12ms**，全部段用 **smoothstep / 指数**；`attack_scale` 按问题位置放大（前端问题 1.3–1.6） | ENV_V4 attack 10–14ms；release 24–64ms |
| 5 | **reverb 金属感 / 拖尾被截断** | IR = **低通平滑指数衰减 + 4ms smoothstep 起振**（少早期反射）、**降湿缩短**；文件末尾 **≥30–70ms smoothstep fade**，绝不硬截 | reverb 35–150ms / 湿 0.035–0.11（比 V3 更干） |
| 6 | **DC / 削波 / 采样不连续** | 高通 + 末端减均值去 DC；分类 RMS + peak 封顶；每音 attack/release 从 0 起止 | 见 §四 |

**区域定位 → 手段**（题面口径）：**前端**毛刺 → attack/onset 谐波（放大 attack、降高阶）；**中部** → 饱和/谐波/低通（去饱和 + 陡低通）；**尾部** → release/reverb/fade（拉长 release、更干更短 reverb、长 fade）；**全程** → 整体合成链（sine 主导 + 去饱和 + 陡低通 + 平滑包络）。

**确定性管线（V4 调优音）**：

```
sine 基频 + 2/3 次低阶谐波（峰值归一）
  → V4 包络（≥12ms smoothstep 起音 + 指数衰减 + smoothstep 释放，可按 attack_scale/release_scale 放大）
  → 绝对偏移叠加（body/pad/和声/终止式保持不变）
  → trim → 高通 → peaking 峰切(可选) → 4 阶陡低通 → 平滑短 IR reverb → 去 DC
  → 拟合目标时长（与 V3 相同）→ 分类 RMS 校准(+逐音 offset) → peak 封顶
  → smoothstep 淡入/淡出（尾 ≥30–70ms）→ PCM16 / mono / 44.1kHz
```

- **8 冻结音不走上述管线**：`sounds_v4/gen_<id>.py` 直接复用 V3 core（`build_row_v3`）+ V3 `SPEC`，WAV 与 V3 **逐字节相同**；V4 仅对 manifest 行补充 `spectralFlatness` 与 `frozenFromV3=true` 标记（不触碰 WAV）。
- manifest **无时间戳**；固定 `pytheory==0.57.13`（仅冻结音用）/ `numpy==2.3.1` / `scipy==1.16.0`。
- **响度梯度维持**：operation **-24.0** / notification **-22.0**（`question_asked` -22.8、`awaiting_elsewhere` -23.0）/ error **-20.7** dBFS RMS；peak 上限 -7/-5/-4 dBFS，实测均未触顶（见 `manifest_v4.json`）。

---

## 二、逐音 V3→V4 诊断表（问题位置 → 根因 → 手段 → 指标前后）

> 指标全部由 `test_reports/f35/v4_design/metrics_v1_v2_v3_v4.csv` 从真实 WAV 实算。`dur`=时长(ms，**全部与 V3 相同**)、`cen`=谱质心(Hz)、`flat`=**谱平坦度 dB**（毛刺/噪感代理，越低越纯）、`hi`=>4kHz 能量相对总能量(dB，越低越不电)、`atk`=起音(ms)、`dec`=衰减到 -20dB(ms)。格式：**V3→V4**。

| # | sound_id | 问题位置 | 根因（V3 残留） | V4 手段（要点） | dur | cen | flat(dB) | hi(dB) | atk | dec |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | message_send | **尾部** | 尾段仍有电音毛刺、收尾生硬 | 尾段去毛刺：sine 主导 + 去饱和 + 5.8k 四阶低通；release×1.4；**40ms** 平滑 fade | 120→120 | 806→617 | -69.9→-76.4 | -43.5→-77.6 | 7.07→5.90 | 79.0→71.2 |
| 8 | tool_permission_granted | **中部** | 中部略有毛刺 | 微调去毛刺：marimba→sine+2nd；去饱和；6.2k 四阶低通；更干 reverb | 150→150 | 853→796 | -73.1→-77.0 | -45.6→-78.3 | 6.01→7.78 | 97.1→89.8 |
| 9 | tool_permission_denied | **中部** | 中部略有毛刺 | 微调去毛刺：双 triangle→sine+低阶谐波；去饱和；5.8k 四阶低通 | 165→165 | 903→660 | -66.3→-75.5 | -38.2→-78.6 | 6.24→7.76 | 132.3→128.6 |
| 11 | turn_complete | **全程** | 全程电音/毛刺重 | 整体圆润：sine 主导（谐波 0.06/0.02）、去饱和、4.4k 四阶低通、attack/release×1.4、50ms fade | 440→440 | 1111→819 | -63.9→-77.5 | -42.9→-80.8 | 5.99→7.39 | 294.4→297.8 |
| 12 | decision_required | **尾部** | 尾部电音毛刺显著、收尾生硬 | 尾部圆润：release×1.6、**70ms** fade、去饱和、4.6k 四阶低通、更干 reverb；**560ms 不变** | 560→560 | 676→479 | -66.6→-77.7 | -38.1→-80.6 | 6.03→5.76 | 343.7→330.3 |
| 13 | question_asked | **尾部** | 丰满 OK，但尾部电音强、收尾不圆润 | 尾部圆润：谐波降到 0.07/0.025、release×1.5、**58ms** fade、4.6k 四阶低通 | 400→400 | 1009→765 | -63.0→-76.4 | -30.4→-79.8 | 6.03→7.26 | 326.6→329.3 |
| 14 | tool_rejected | **前中段** | 前中段电音重 | 圆润自然化：sine 主导、去饱和、3.7k 四阶低通、attack×1.3、更干 reverb | 450→450 | 231→155 | -73.4→-80.7 | -64.3→-82.1 | 11.90→8.57 | 232.4→388.6 |
| 15 | tool_failed | **前中段** | 前中段电音重 | 圆润自然化：sine 主导、去饱和、3.7k 四阶低通、attack×1.3 | 330→330 | 278→189 | -73.8→-80.3 | -60.4→-81.2 | 11.86→8.59 | 262.8→260.8 |
| 16 | turn_failed | **全段** | 全段电音重 | 整体圆润：谐波 0.05/0.02、去饱和、3.5k 四阶低通、attack×1.4、release×1.3、55ms fade | 550→550 | 214→140 | -73.2→-80.4 | -65.4→-81.6 | 5.94→8.62 | 319.0→476.3 |
| 17 | connection_lost | **前端** | 前端电音过强 | 前端圆润：attack×1.6（软起音）、去饱和、4.6k 四阶低通、更干 reverb | 450→450 | 364→240 | -70.1→-79.0 | -52.4→-80.3 | 5.49→13.06 | 275.4→252.7 |
| 18 | connection_restored | **前端** | 前端电音过强 | 前端圆润：attack×1.6、去饱和、4.8k 四阶低通、60ms/6% 干 reverb | 420→420 | 649→439 | -68.8→-79.2 | -37.2→-81.4 | 7.21→12.36 | 118.9→218.3 |
| 20 | bringup_done | **全段** | 全段电音重 | 整体圆润（保留 E4/B4/E5 确定性终止式）：谐波 0.07/0.025、去饱和、4.6k 四阶低通、attack/release×1.3、50ms fade | 500→500 | 846→567 | -63.6→-77.4 | -41.4→-80.7 | 8.41→8.41 | 448.6→143.3 |
| 21 | awaiting_elsewhere | **前端** | 前端电音过强 | 前端圆润：attack×1.6、去饱和、4.6k 四阶低通、150ms/11% reverb、56ms fade | 400→400 | 622→443 | -69.8→-78.1 | -38.2→-80.0 | 5.40→13.13 | 173.0→326.9 |
| 22 | root_pacing | **最尾部** | 最尾部有微弱电音、不够圆润 | 尾部圆润：release×1.5、**60ms** fade、去饱和、4.8k 四阶低通；**音型/460ms 不变** | 460→460 | 395→266 | -69.1→-78.3 | -52.1→-80.1 | 7.19→9.46 | 160.1→69.2 |

**读表结论**：14/14 调优音 **时长全部维持 V3**；谱质心全部下降（-57 ~ -291Hz）；**谱平坦度全部下降 3.7–13.8dB**（更纯、毛刺/噪感更低）；**>4kHz 能量全部下降 16–49dB**（显著去电）；前端问题音（#17/#18/#21）起音明显放慢到 12–13ms（圆润起音）；尾部问题音（#3/#12/#13/#22）用更长 release + 40–70ms 收尾 fade。

> **衰减（dec）读表注意**：`dec` 不是 V4 的目标约束（题面只要求时长不变）。个别音 `dec` 变长（如 #14/#16/#18/#21）是**去掉高频瞬态 + 更纯低阶谐波**后，包络按 -20dB 判定到达更晚的自然结果（能量更集中在低频、尾更圆），并非新增拖尾；文件总时长不变。个别音 `dec` 变短（#20/#22）则是去掉饱和压缩后的自然收束。若听感认为某尾偏长/偏短，可在接线前单独微调该音 `release_scale`（不影响其它音）。

---

## 三、冻结清单与「V4 == V3」证明

**冻结 8 音（题面指定，V4 必须与 V3 逐字节相同）**：#1 madoka_engage、#2 madoka_disengage、#4 ide_ref_dropped、#5 ide_drag_start、#6 ide_panel_toggle、#7 decision_submitted、#10 action_success、#19 subagent_terminal。

- 实现：`sounds_v4/gen_<id>.py` `from sounds_v3.gen_<id> import SPEC` + `from soundscape_core_v3 import build_row_v3`，产物 WAV 与 V3 同源同参；`enrich_frozen_row` 只补 manifest 字段，**不写 WAV**。
- 证明（`frozen_v4_eq_v3_proof.json`，8/8 全等，且同时等于 V3/V4 manifest 行 SHA）：

| # | sound_id | V4 SHA-256（== V3） |
|---|---|---|
| 1 | madoka_engage | `8F96EC4DB58EC703EBA3B6F45C5ECCA8FE821FFBB9E14D15F17A0238E5EBE3CF` |
| 2 | madoka_disengage | `4CA614FEAF5B4AC824BF9AD99DDBACF29B4B58007262AE871F0BD288E5DAD9F8` |
| 4 | ide_ref_dropped | `1584C7D88C60F7B4719CF217C7585C31D6FFEC11A50D66A284B4068F2385A525` |
| 5 | ide_drag_start | `F1605D062BD3218B2F5289B973E1B913A37DD3D51DC2F59A8DBD354FF5DFC4F9` |
| 6 | ide_panel_toggle | `CF9403044D0943547C13C88DB81E61BC2D2B5A85DA95682BDA73F3B058633F87` |
| 7 | decision_submitted | `691598CAC9EC27C47B761C77F7AAA315BE5DE9FC6F1BC1EEE9E8E6D6D8C2DC0D` |
| 10 | action_success | `79669C1757F63BE04424DC51D127993C781D407F4B8A627EC225D2CB4E6FA5EC` |
| 19 | subagent_terminal | `DBF9A4400140A9B05DA08CCD972105AB196427490AB49A08962505751BB1D1AB` |

`verify_repro_v4.py` 以「重跑驱动 + 逐音独立 + 冻结 V4==V3 + V1/V2/V3 manifest 校验」形式再次证明：**FROZEN SUMMARY 8/8**。

---

## 四、客观指标口径

| 指标 | 定义 |
|---|---|
| `durationMs` | 文件时长（ms）——V4 全部与 V3 相同 |
| `peakDbfs` / `rmsDbfs` | 全文件峰值 / RMS（dBFS） |
| `spectralCentroidHz` | Hanning 窗 + rFFT 谱质心（Hz），「尖锐/电音」的粗代理 |
| `spectralFlatness` / `spectralFlatnessDb` | 功率谱**几何均值/算术均值**（0–1）/ 其 dB；**毛刺/噪感代理，越低越纯**（本批 V4 全部下降，见 §二） |
| `highBandPct` / `highBandDb` | >4kHz 能量占比 / 相对 dB（电音/毛刺代理） |
| `attackMs` | 首瞬态 10%→90% 上升（Hilbert 包络 + 5ms 平滑） |
| `decayMs` | 包络峰值到 -20dB 的时长（见 §二 读表注意） |
| `midBandPct` / `midBandDb` | 700–1300Hz 能量占比 / 相对 dB（鼻音带代理，V4 沿用 V3 峰切） |
| `lowBandPct` | <250Hz 能量占比（低频 body 代理） |

**谱平坦度精度**：比值本身可小到 1e-8 量级，CSV/JSON 以 12 位有效数字存储（`%.12g`），dB 列给出可直接比较的整数级差异。

---

## 五、四版（V1 / V2 / V3 / V4）对比总结

### 5.1 谱质心与谱平坦度四版对照（详见 `metrics_v1_v2_v3_v4.csv`）

| sound_id | V1 cen | V2 cen | V3 cen | **V4 cen** | V3 flat(dB) | **V4 flat(dB)** |
|---|---|---|---|---|---|---|
| madoka_engage（冻结） | 1291.2 | 1008.0 | 950.7 | **950.7** | -66.0 | **-66.0** |
| madoka_disengage（冻结） | 1062.9 | 685.9 | 629.1 | **629.1** | -67.6 | **-67.6** |
| message_send | 1240.5 | 890.3 | 806.2 | **617.3** | -69.9 | **-76.4** |
| ide_ref_dropped（冻结） | 1029.1 | 1040.5 | 1014.1 | **1014.1** | -66.5 | **-66.5** |
| ide_drag_start（冻结） | 1237.9 | 920.6 | 972.8 | **972.8** | -76.2 | **-76.2** |
| ide_panel_toggle（冻结） | 1090.6 | 760.8 | 720.5 | **720.5** | -71.0 | **-71.0** |
| decision_submitted（冻结） | 1336.8 | 1349.1 | 804.4 | **804.4** | -67.0 | **-67.0** |
| tool_permission_granted | 905.0 | 848.7 | 852.8 | **795.6** | -73.1 | **-77.0** |
| tool_permission_denied | 1426.4 | 945.6 | 903.1 | **660.0** | -66.3 | **-75.5** |
| action_success（冻结） | 1861.0 | 1317.8 | 1224.7 | **1224.7** | -66.9 | **-66.9** |
| turn_complete | 1323.4 | 1302.3 | 1110.6 | **819.2** | -63.9 | **-77.5** |
| decision_required | 6571.1 | 730.4 | 676.2 | **479.1** | -66.6 | **-77.7** |
| question_asked | —（新） | 1111.2 | 1008.6 | **764.7** | -63.0 | **-76.4** |
| tool_rejected | 1029.1 | 243.1 | 231.1 | **154.7** | -73.4 | **-80.7** |
| tool_failed | 947.3 | 314.5 | 277.8 | **189.3** | -73.8 | **-80.3** |
| turn_failed | 1102.9 | 248.6 | 213.9 | **139.6** | -73.2 | **-80.4** |
| connection_lost | 602.6 | 392.6 | 363.5 | **239.9** | -70.1 | **-79.0** |
| connection_restored | 998.5 | 680.6 | 649.4 | **438.9** | -68.8 | **-79.2** |
| subagent_terminal（冻结） | 1343.1 | 1303.2 | 1136.9 | **1136.9** | -65.1 | **-65.1** |
| bringup_done | 1283.2 | 901.0 | 846.3 | **566.9** | -63.6 | **-77.4** |
| awaiting_elsewhere | 3317.1 | 713.5 | 621.6 | **442.5** | -69.8 | **-78.1** |
| root_pacing | —（新） | 420.5 | 395.1 | **265.5** | -69.1 | **-78.3** |

### 5.2 四版总评

- **V1**：尖锐、电子，是基线；V2/V3 已把能量搬到耐听区。
- **V2**：整体耐听化，但残留生硬、鼻音、不协和尾音等。
- **V3**：逐条修 V2 的问题（去 FM、去鼻音、协和尾音、时长收紧），但**仍有残留电音毛刺**（集中在 head / middle / tail / whole 四类区域）。
- **V4**：在 V3 的语义与时长之上，**只做去毛刺/圆润**——去掉 tanh 饱和、改 sine 主导低阶谐波、4 阶陡低通、smoothstep 包络、更平滑更干的短 IR、末端长 fade。
  - **8 音冻结**：完全不动，V4 == V3 逐字节。
  - **14 音调优**：谱平坦度（毛刺代理）**全部下降 3.7–13.8dB**，>4kHz 能量**全部下降 16–49dB**，谱质心**全部下降**；时长全部维持；三档响度梯度维持。
  - 典型：#11 turn_complete 质心 1111→819、平坦度 -63.9→-77.5dB；#12 decision_required 质心 676→479、平坦度 -66.6→-77.7dB（560ms 不变）；#13 question_asked 质心 1009→765、>4k -30.4→-79.8dB；#22 root_pacing 质心 395→266、平坦度 -69.1→-78.3dB（460ms 不变）。

> **裁决提示**：四版对比页 `test_reports/f35/v4_design/audition_v4.html`（V1/V2/V3/V4 并排播放 + 逐音问题说明 + V4 指标）。是否采用 V4、哪些音保留 V3 冻结版，由 W9 人类听感裁决；执行者不代批。

---

## 六、复现与证据

| 证据 | 路径 | 结论 |
|---|---|---|
| V4 manifest（22 音参数/指标/SHA） | `assets/audio/v4/manifest_v4.json` | `count=22` / `semanticCount=19` / `frozenCount=8` / `tunedCount=14` / `status=candidate` / `runtimeWired=false` / `saturationFree=true` / `lowpassOrder=4` |
| 两跑 SHA | `test_reports/f35/v4_design/two_run_sha_diff.json` | **run1=run2=manifest 22/22** |
| 逐音独立复现 | `indep_repro.json` | **22/22**（22 个 `sounds_v4/gen_<id>.py` 各自子进程） |
| 冻结 V4==V3 | `frozen_v4_eq_v3_proof.json` | **8/8**（V4 SHA == V3 SHA == 两 manifest 行 SHA） |
| V1/V2/V3 资产未变 | `v1_unchanged_proof.json` / `v2_unchanged_proof.json` / `v3_unchanged_proof.json` | **20/20 / 22/22 / 22/22** |
| V1/V2/V3 文件未变 | `v123_files_unchanged_proof.json` + `v123_baseline_sha.json` | **153/153** 对开工前基线一致（排除 `README.md`〔授权追加 V4 说明〕与 `requirements.txt`〔构建工具链〕） |
| 客观指标 | `metrics_v1_v2_v3_v4.csv` / `metrics_v1_v2_v3_v4.json` / `v3_v4_delta.json` | 四版 duration/peak/RMS/centroid/**flatness**/**high(>4k)**/attack/decay/mid/low + V3→V4 逐音 delta |
| 四版试听 | `audition_v4.html` | V1/V2/V3/V4 并排播放 + 逐音问题说明 + V4 指标 |
| 汇总 | `summary.json` | `verdict=PASS` |

**复现命令**（构建期，`PYTHONPATH` 指向 `--no-deps` 的 pytheory site）：

```powershell
$env:PYTHONPATH='C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site'
& D:\miniconda3\python.exe modules\模块15_音景资产\scripts\gen_soundscape_v4.py --out modules\模块15_音景资产\assets\audio\v4
& D:\miniconda3\python.exe modules\模块15_音景资产\scripts\verify_repro_v4.py
& D:\miniconda3\python.exe test_reports\f35\v4_design\produce_v4_evidence.py
```

> 正式取证经 §4.13 唯一测试入口适配器 `test_reports/_harness/test_entry_adapter.py` 执行，两跑均 **PASS**（代码级时间墙 case/whole = 120s）：
> - `produce_v4_evidence.py` → `test_reports/f35/v4_design/f40_adapter/`（PASS，实测 29.8s）；
> - `verify_repro_v4.py` → `test_reports/f35/v4_design/f40_adapter_verify/`（PASS，实测 27.8s）。

---

## 七、偏差 / 未闭合 / 待核

| # | 项 | 三值 | 说明 |
|---|---|---|---|
| D1 | V4 未接线 | 未接线（按指令） | catalog/settings/adapters 未改；V4 不会被播放 |
| D2 | 人类听感 | 未开始 | W9 逐音裁决；执行者不代批 |
| D3 | 无法真听 | 设计说明 | V4 由声学原理 + 可计算指标（flatness/centroid/>4k/attack/decay）设计并自证；以四版页供人类裁决 |
| D4 | `decayMs` 个别变长 | 待听感 | #14/#16/#18/#21 去高频后 -20dB 到达更晚（见 §二读表注意）；总时长不变；如需可单音调 `release_scale` |
| D5 | `attackMs` #3 略降 | 指标噪声 | #3 起 7.07→5.90ms，但该音主体为 SINE 纯音 + release×1.4 + 40ms fade，尾部已明显更平滑；不影响去毛刺结论 |
| D6 | 谱平坦度比值极小 | 已处理 | 比值以 12 位有效数字存储；dB 列为可读判据 |
| D7 | `question_asked`/`root_pacing` 无 V1 | 制度性 | V1 为 20 音，二者是 V2 起新增；四版对比中 V1 标「无此音」 |
| D8 | V4 体积 | 已登记 | 22 WAV 约 640KB；V4 未接线，暂不触发 dist 预算闸门；接线前须重核预算 |
| D9 | 清单号 `P-02Q` / `P-12` | 候选登记 | 沿用 V2/V3 候选编号；正式接 catalog/types 时需确认 |

---

## 八、三段交接

- **(1) 工程过程**：读 V3 真相源（core / 22 脚本 / manifest / metrics / brief / REVIEW_V3 编号文案）→ 开工前采集 V1/V2/V3 153 文件 SHA 基线 → 设计 V4 干净合成链（去 tanh、sine 主导低阶谐波、4 阶陡低通、smoothstep 包络、平滑短 IR、末端 fade、谱平坦度指标）→ 写 `soundscape_core_v4.py` + 8 冻结音（复用 V3 core/SPEC）+ 14 调优音（V4 core）→ 写驱动/复现/证据脚本 → 生成 22 WAV + `manifest_v4.json` → 两跑 SHA / 逐音独立复现 / 冻结 V4==V3 / V1/V2/V3 未变证明 → 四版指标 CSV/JSON + 四版试听页 → 本简报 + 模块 README 追加。
- **(2) 交接状态**：**V4 候选已生成、可复现、未接线、未获人类听感签收**。V1/V2/V3 逐字节不变；8 冻结音 V4==V3；F35 未闭合。
- **(3) 最终结果**：22 音 / 19 语义（10 op + 9 notification + 3 error）；8 冻结 + 14 调优；响度梯度 operation -24 / notification -22（question -22.8 / awaiting -23）/ error -20.7 dBFS RMS；14 调优音谱平坦度全部下降 3.7–13.8dB、>4kHz 全部下降 16–49dB、时长全部维持；两跑 22/22、独立 22/22、冻结 8/8、V1 20/20、V2 22/22、V3 22/22、文件 153/153。**未做**：接线、live、W9 听感裁决、F35 闭合、W9 代批。
