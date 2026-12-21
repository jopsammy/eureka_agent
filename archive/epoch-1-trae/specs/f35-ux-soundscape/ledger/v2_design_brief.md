# f35 · V2 声音设计简报（V2 candidate · 未接线）

> **角色**：F35 支线「V2 声音设计 + 资产生成叶」｜**日期**：2026-11-09
> **性质**：**V2 = 候选音景（candidate）**。V1 逐字节保留、运行时仍指 V1、本批**不接线**；不宣称 F35 闭合、不代 W9 审批。
> **产出**：22 音 / 19 语义 = 20 个既有音全量优化 + 2 个新增语义（`question_asked` / `root_pacing`）。
> **证据**：`test_reports/f35/v2_design/`（两跑 SHA、逐音独立复现、V1 未变证明、客观指标 CSV/JSON、试听页 `audition_v2.html`）。
> **资产**：`modules/模块15_音景资产/assets/audio/v2/f35_<id>.wav` ×22 + `manifest_v2.json`。

---

## 〇、边界（先读）

| 项 | 状态 |
|---|---|
| V1 20 音 / `manifest.json` / V1 脚本 | **逐字节不变**（20/20 SHA 对 V1 manifest 复核通过；见 `v1_unchanged_proof.json`） |
| 运行时 `catalog.ts` / settings / 事件适配器 | **未改**，仍指 V1 |
| `cherry/**`、`public/**`、`current-note.md`、`DECISION_SHEET` | **未触碰** |
| live / dev / 核 / 桥 / 浏览器 | **未启动** |
| 人类听感裁决 | **未做**（本页只给候选与证据；执行者不代批） |

> **一句话**：V2 是一套「可复现、可对比、可裁决」的候选音景；接不接、怎么接由后续人类裁决与接线批次决定。

---

## 一、全局理念强化：自然 / 圆润 / 丰满 / 层次，且长时无压力

人类本轮反馈的核心不是「换几个音高」，而是**音质方向**：现有音「尖锐、生硬、电音感、缺修饰不丰满」。V2 因此把「音色修饰」放在语义之前，四项目标逐项落地：

1. **自然（去合成器锐边）**
   - 起音从 V1 的 ~2ms 抬到 **4–12ms**（按类/音分寸），去掉 click 与「电火花」瞬态；
   - 二阶低通按类切在 **4.4–7.8kHz**，削掉方波/三角/FM 的高频毛刺与齿音区；
   - 每个音符尾部强制 12ms 释放斜坡，避免截断爆音。
2. **圆润（去金属/电音感）**
   - V2 **完全不再使用 FM / 高频 BELL**（V1 的 P-02/P-08/错误音正是 FM 高频铃）；
   - 主音色改为 **SINE / TRIANGLE / MARIMBA** 的暖色组合；
   - `tanh` 软饱和只做「增厚」，不做波形折叠，不产生高频尖刺。
3. **丰满（不是单音 ping）**
   - 引入**分层叠加**（不是 V1 的纯串行）：sub-octave body（操作）、SINE pad（提示）、三度/五度/八度补充（提示长音）；
   - 提示音从「单音/两音」变成「主音 + 和声/尾韵 + 空气感」三层；
   - 短 reverb 给空间，不让声音「贴在脸上」。
4. **层次（三类不同增强方向，不同参数，不同脚感）**
   - 操作＝**质感**（body + 低通 + 极短空间），仍是「轻触」；
   - 提示＝**和声丰满 + 余韵**（pad + 和声 + 180–270ms reverb）；
   - 错误＝**低频重量 + 柔化**（低音区 + tanh + 4.4kHz 低通 + 下解尾音）。

**「长时 harness 无压力」的工程解释**：压力感主要来自三件事——高频能量密度、瞬态峰值、重复音的同质度。V2 对应做了三件事：

- **高频能量密度**：用 spectral centroid 量化。V1 错误音 947–1103Hz、P-02 高达 **6571Hz**；V2 错误音降到 **243–315Hz**、P-02 降到 **730Hz**。这不是「小声」，而是把能量从刺耳区搬到耐听区。
- **瞬态峰值**：V1 错误音 peak 达 **-7.7 ~ -9.6 dBFS**；V2 收到 **-13.8 ~ -14.1 dBFS**，同时 RMS 只从 -18 收到 -20.7 —— **存在感靠低频厚度，不靠峰值惊吓**。
- **同质度**：同一类内用统一的音高族与音色语法，但语义靠「方向/长短/和声」区分，避免每件事都响同一个 ping。

---

## 二、三类分层：不同的增强方式（不是一套参数套三类）

| 维度 | operation（操作） | notification（提示） | error（错误） |
|---|---|---|---|
| 目标 | 轻触确认、不打扰 | 温和引起注意、圆润愉悦 | 明确但不刺耳、不惊吓 |
| 增强方向 | **质感** | **和声丰满 + 余韵** | **低频重量 + 柔化** |
| 音区 | E4–A5（短） | E3–B5（中） | E2–E3（低） |
| 音色 | SINE 主体 / TRIANGLE / MARIMBA 收尾 | SINE pad + MARIMBA 主音 + TRIANGLE 和声 | TRIANGLE + MARIMBA + SINE sub |
| 分层 | 极短 sub-octave body（20–45ms，低增益） | 主音 + 和声/五度 + pad 尾韵 | 低频 body + 主音 + 下解尾音 |
| attack | 4–7ms | 8–12ms（设计值） | 6–10ms（设计值） |
| lowpass | ≈7.4–7.8kHz | ≈5.8–6.2kHz | ≈4.4–4.5kHz |
| reverb | 60–80ms / 湿 7–10% | 190–270ms / 湿 18–25% | 150–170ms / 湿 15–17% |
| saturation | tanh 1.15 | tanh 1.20–1.30 | tanh 1.60–1.65 |
| RMS / peak 上限 | -24 / -7 dBFS | -22 / -5 dBFS | -20.7 / -4 dBFS |

**为什么必须不同**：如果三类都用同一套 reverb/lowpass，只有「音量大小」区分，听感仍会像同一个合成器在响；V2 让三类在**音区、音色、空间、饱和、尾音方向**上都不同，才形成「层次」。

---

## 三、V2 合成管线（确定性）

```
render_note_v2(pytheory 原始波形) → V2 包络(attack 4–12ms + 指数衰减 + 12ms 释放)
  → 按绝对偏移叠加（sub body / pad / 和声，真分层）
  → trim → 高通(45/60/70Hz) → tanh 软饱和 → 二阶低通 → 短 reverb(合成 IR 卷积)
  → 拟合目标时长 → 分类 RMS 校准(+逐音 offset) → peak 封顶 → 淡入/淡出
  → PCM16 / mono / 44.1kHz
```

- **reverb**：确定性合成 IR = 固定种子（`1000 + reverb_ms`）的指数衰减噪声，经 4.2kHz 低通 + 90Hz 高通 + 能量归一；`fftconvolve` 后按干声区 RMS 匹配，再按湿比混合。
- **saturation**：`tanh(x × drive)`；drive 越大越厚，不引入高频折叠。
- **lowpass**：二阶 Butterworth（`scipy.signal.butter/lfilter`）。
- **可复现约束**：固定 `pytheory==0.57.13` / `numpy==2.3.1` / `scipy==1.16.0`；IR 种子由时长确定；manifest **无时间戳**；所有参数在 `sounds_v2/gen_<id>.py` 内固化。
- **证据**：全量两跑 **22/22 SHA 一致**；逐音脚本独立复现 **22/22 SHA 一致**（`two_run_sha_diff.json`、`f40_repro_run1/`、`f40_repro_run2/`）。

---

## 四、响度梯度调整依据

| 类 | V1 RMS | V2 RMS | V1 peak 实测范围 | V2 peak 实测范围 |
|---|---|---|---|---|
| operation | ≈ -24.1 ~ -25.1 | **-24.0** | -13.15 ~ -19.40 | -15.61 ~ -17.08 |
| notification | ≈ -20.4 ~ -21.2 | **-22.0** | -10.28 ~ -12.69 | -12.86 ~ -14.54 |
| error | ≈ -18.1 ~ -19.1 | **-20.7** | -7.70 ~ -9.57 | -13.79 ~ -14.09 |

- 人类反馈「提示/错误再梯度压低，但不得低于操作」：V2 保持 **error > notification > operation**（-20.7 > -22 > -24），但把 V1 的 6dB 级差收窄为 **1.3–2dB 级差**。
- **peak 上限同步收紧**（-7 / -5 / -4 dBFS 封顶；实测峰值远低于上限，未削波）。V2 把「响」从**瞬态峰值**转移到**低频/和声厚度**，因此听起来仍有存在感，却不容易惊吓或疲劳。
- `question_asked` 额外 **-0.8dB**（→ -22.8），`awaiting_elsewhere` 额外 **-1.0dB**（→ -23.0）：两者都属于「轻召唤」，应比常规提示更轻。

---

## 五、逐音 V1→V2 设计对比

> 音高记号：`音名[音色/包络]`；`+` 表示同时叠加的分层。V1 参数取自 `assets/audio/manifest.json`；V2 参数取自 `sounds_v2/gen_<id>.py`。

| # | sound_id | 清单 | 类 | V1 音高 / 音色 | V2 音高 / 音色 / 分层 | 改进点与理由 |
|---|---|---|---|---|---|---|
| 1 | madoka_engage | O-01 | operation | E4 SINE→A4 SINE→E5 TRIANGLE | E3 body + E4/A4 TRIANGLE + E5 MARIMBA | 保留上行母题；body 给实体感，marimba 收尾去锐边，短空间 |
| 2 | madoka_disengage | O-02 | operation | E5→A4→E4 TRIANGLE | E3 body + E5/A4 TRIANGLE + E4 MARIMBA | 保留下行逆行；低频 body + 木质感让「退出」不冰冷 |
| 3 | message_send | O-03 | operation | E5 SINE STACCATO | E4 body + E5 SINE | 最轻一触；body 让短音有「落点」，attack 5ms 去 click |
| 4 | ide_ref_dropped | O-04 | operation | A4→E5 MARIMBA | A3 body + A4/E5 MARIMBA | 木质保留；body 强化「放置」的触感 |
| 5 | ide_drag_start | O-05 | operation | E5 SINE STACCATO | E4 body + E5 SINE | 极短轻触；只确认「起手」不抢注意力 |
| 6 | ide_panel_toggle | O-06 | operation | A4 TRIANGLE STACCATO | A3 body + A4 TRIANGLE | 圆润三角波 + 低频底，像「坐实」而非「滴」 |
| 7 | decision_submitted | O-07 | operation | E5→A5 MARIMBA | E4 body + E5/A5 MARIMBA | 保留上行「提交」；加底与短尾，仍属操作级 |
| 8 | tool_permission_granted | O-08a | operation | E5 MARIMBA MALLET | E4 body + E5 MARIMBA | 单个暖木「yes」；低频底给肯定感 |
| 9 | tool_permission_denied | O-08b | operation | E5→C5 TRIANGLE | E4 body + E5/C5 TRIANGLE | 下行「不是这个」保留；圆润化后是礼貌拒绝而非硬 beep |
| 10 | action_success | O-09 | operation | **E6** SINE BELL | E4 body + E5/A5 MARIMBA | **降八度**：V1 的 E6 是全组最亮操作音；V2 用暖木上行，成功但不电音 |
| 11 | turn_complete | P-01 | notification | E5→A5 MARIMBA | E4 pad + E5/A5 MARIMBA + B5 五度 | 和声丰满：主音 + 五度 + pad 尾韵，完成感更圆 |
| 12 | **decision_required** | P-02 | notification | **A5→E6 FM BELL** | E4 pad + E5 MARIMBA → **A4** MARIMBA + E4 settle | **重做**：去 FM 高铃；同族 E5 根音但**下行陈述**，沉稳温和（详见 §六） |
| 13 | **question_asked（新）** | P-02Q | notification | —（V1 无） | E4 pad + E5 MARIMBA → **A5** TRIANGLE | **新增**：与 P-02 同族；**上行发问**、更短更轻（详见 §七） |
| 14 | tool_rejected | P-03a | error | A3→E3 FM MALLET | E2 body + E3 TRIANGLE → A2 MARIMBA | 去 FM；低音区 + tanh + 4.5k 低通；下行解决，重量在低频 |
| 15 | tool_failed | P-03b | error | E3 FM PLUCK | E2 body + E3 TRIANGLE + D3 MARIMBA | 去高频刺点；小二度下解尾音表达「不对」，但很轻 |
| 16 | turn_failed | P-04 | error | E3→A3→E3 FM MALLET | E2 body + E3 TRIANGLE → A2 MARIMBA → E2 TRIANGLE | 最低音区；主音 + 下解 + 尾音，严肃但不惊吓 |
| 17 | connection_lost | P-05a | notification | E4→A3→E3 TRIANGLE | E3 pad + E4/A3 TRIANGLE → E3 MARIMBA | 下行保留；pad 托底，像「连接滑落」而非报警 |
| 18 | connection_restored | P-05b | notification | A3→E4→A4 TRIANGLE | A3 pad + A3/E4 TRIANGLE → A4 MARIMBA | 上行保留；与 root_pacing 区分（无心跳双击、三音上行） |
| 19 | subagent_terminal | P-06 | notification | E5→A5 MARIMBA | E4 pad + E5/A5 MARIMBA + B5 五度 | 与 turn_complete 同族但更短；五度补丰满 |
| 20 | bringup_done | P-07 | notification | E4→A4→E5 SINE PAD | E3 pad + E4 SINE + A4 TRIANGLE + E5 MARIMBA | 启动演出层叠渐强；600ms 长尾，「舞台就绪」 |
| 21 | **awaiting_elsewhere** | P-08 | notification | A4→E5 FM BELL | E3 pad + E4 TRIANGLE → **A4** MARIMBA（更宽空间） | **重诠释**：「别处需要你」的柔和召唤（详见 §八） |
| 22 | **root_pacing（新）** | P-12 | notification | —（V1 无） | E3 SINE 双击 → A3 TRIANGLE → E4 MARIMBA | **新增**：心跳恢复/继续；非告警（详见 §七） |

> **清单编号说明**：`P-02Q` 是 V2 为「提问」新增的**家族内变体标记**（依附 P-02 家族，不改 V1 清单）；`P-12` 是 V2 新增的独立清单号（避开 V1 已声明不适用的 P-09/P-10/P-11）。两者均为 **V2 本地候选语义**，接入前需在 catalog/types 中正式登记（属后续接线批次）。

---

## 六、逐音客观指标对比（V1 / V2）

> 指标定义：duration=文件时长(ms)；peak/RMS=dBFS（全文件）；centroid=谱质心(Hz，Hanning + rFFT)；attack=首瞬态 10%→90% 上升(ms，Hilbert 包络 + 5ms 平滑 + 取首个≥50% 窗峰值的局部峰)；decay=包络峰值到 -20dB(ms)。
> 数据源：`test_reports/f35/v2_design/metrics_v1_v2.csv`（脚本实算，非手填）。V1 的 peak/RMS 与 V1 manifest 一致。

| sound_id | 类 | V1 dur | V1 peak | V1 RMS | V1 centroid | V1 attack | V1 decay | V2 dur | V2 peak | V2 RMS | V2 centroid | V2 attack | V2 decay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| madoka_engage | op | 320.0 | -15.63 | -24.39 | 1291.2 | 3.45 | 220.1 | 360.0 | -15.92 | -24.00 | 1008.0 | 6.28 | 180.2 |
| madoka_disengage | op | 300.0 | -14.75 | -24.12 | 1062.9 | 3.42 | 279.9 | 340.0 | -15.61 | -24.00 | 685.9 | 5.76 | 158.5 |
| message_send | op | 80.0 | -14.62 | -24.12 | 1240.5 | 3.27 | 63.5 | 130.0 | -16.46 | -24.00 | 890.3 | 5.12 | 82.2 |
| ide_ref_dropped | op | 120.0 | -17.48 | -24.48 | 1029.1 | 3.49 | 61.6 | 170.0 | -17.08 | -24.00 | 1040.5 | 5.74 | 69.8 |
| ide_drag_start | op | 60.0 | -16.43 | -25.10 | 1237.9 | 3.27 | 40.9 | 100.0 | -15.80 | -24.00 | 920.6 | 4.97 | 64.0 |
| ide_panel_toggle | op | 90.0 | -13.15 | -24.62 | 1090.6 | 3.33 | 63.2 | 130.0 | -15.73 | -24.00 | 760.8 | 6.01 | 84.7 |
| decision_submitted | op | 180.0 | -17.09 | -24.52 | 1336.8 | 3.38 | 90.8 | 210.0 | -16.51 | -24.00 | 1349.1 | 5.96 | 109.7 |
| tool_permission_granted | op | 120.0 | -16.28 | -24.24 | 905.0 | 3.38 | 111.3 | 160.0 | -16.51 | -24.00 | 848.7 | 6.21 | 104.3 |
| tool_permission_denied | op | 140.0 | -15.83 | -24.29 | 1426.4 | 3.42 | 127.9 | 170.0 | -17.02 | -24.00 | 945.6 | 4.83 | 139.8 |
| action_success | op | 90.0 | -19.40 | -24.53 | 1861.0 | 3.11 | 82.7 | 180.0 | -16.66 | -24.00 | 1317.8 | 6.24 | 150.9 |
| turn_complete | nt | 400.0 | -11.17 | -20.78 | 1323.4 | 3.38 | 206.3 | 460.0 | -13.19 | -22.00 | 1302.3 | 4.40 | 252.2 |
| **decision_required** | nt | 500.0 | -11.55 | -20.84 | **6571.1** | 2.93 | 406.3 | 560.0 | -13.76 | -22.00 | **730.4** | 6.73 | 328.7 |
| **question_asked** | nt | — | — | — | — | — | — | 380.0 | -14.15 | -22.81 | 1111.2 | 6.73 | 341.3 |
| tool_rejected | er | 350.0 | -9.57 | -19.09 | 1029.1 | 3.45 | 266.7 | 470.0 | -14.07 | -20.70 | 243.1 | 6.42 | 240.7 |
| tool_failed | er | 200.0 | -7.70 | -18.52 | 947.3 | 3.45 | 164.2 | 370.0 | -14.09 | -20.74 | 314.5 | 6.62 | 325.1 |
| turn_failed | er | 500.0 | -8.67 | -18.08 | 1102.9 | 3.45 | 481.4 | 560.0 | -13.79 | -20.70 | 248.6 | 6.42 | 318.9 |
| connection_lost | nt | 450.0 | -10.28 | -21.09 | 602.6 | 3.61 | 340.8 | 520.0 | -13.23 | -22.00 | 392.6 | 6.87 | 300.9 |
| connection_restored | nt | 450.0 | -10.50 | -21.10 | 998.5 | 3.70 | 108.3 | 520.0 | -14.15 | -22.00 | 680.6 | 9.46 | 181.4 |
| subagent_terminal | nt | 250.0 | -12.44 | -21.18 | 1343.1 | 3.38 | 110.2 | 320.0 | -13.89 | -22.00 | 1303.2 | 6.69 | 163.4 |
| bringup_done | nt | 600.0 | -12.05 | -20.43 | 1283.2 | 37.71 | 188.3 | 600.0 | -14.54 | -22.00 | 901.0 | 9.61 | 377.5 |
| **awaiting_elsewhere** | nt | 350.0 | -12.69 | -20.81 | **3317.1** | 3.08 | 170.2 | 390.0 | -12.86 | -23.01 | **713.5** | 6.73 | 189.7 |
| **root_pacing** | nt | — | — | — | — | — | — | 600.0 | -14.47 | -22.02 | 420.5 | 7.98 | 297.6 |

**读表要点**：

- **谱质心是「尖锐感」最直接的可计算代理**：P-02 从 6571Hz → 730Hz（-89%），P-08 从 3317Hz → 713Hz（-78%），错误音从 947–1103Hz → 243–315Hz（约 -73%）。这不是变小，而是把能量从刺耳区搬到耐听区。
- **attack 从 ~3.4ms → 5–10ms**：去 click；V1 `bringup_done` 的 37.71ms 是长 pad 造成的度量例外，V2 用分层在 9.61ms 内建立。
- **peak 明显收敛、RMS 仍在类目标**：错误音 peak -7.7~-9.6 → -13.8~-14.1，RMS -18.1~-19.1 → -20.7；提示 peak -10.3~-12.7 → -12.9~-14.5，RMS -20.4~-21.2 → -22。
- **时长**：操作仍短（100–360ms），提示 320–600ms；V2 为容纳短 reverb 尾略增 20–60ms。**与 V1 spec 时长带的偏差已逐项登记**（见 §十三 D10：O-01 360ms、O-02 340ms、O-07 210ms、`turn_failed` 560ms 略超 V1 的 320/180/500ms 带；V2 未接线，不构成契约变更）。`root_pacing` 600ms 为新增语义，取提示上限。

---

## 七、新增语义一：`question_asked`（提问）——与裁决同源可分

### 7.1 设计家族关系

`decision_required`（裁决到达）与 `question_asked`（提问）**同属一个设计家族**：

| 共享 | decision_required | question_asked |
|---|---|---|
| 根音 | E5 | E5 |
| 音色 | SINE pad + MARIMBA | SINE pad + MARIMBA |
| 空间 | reverb 240ms / 湿 22% | reverb 200ms / 湿 20% |
| 低通 | 5.8kHz | 6.2kHz |
| **手势** | **E5 → A4 下行陈述** | **E5 → A5 上行发问** |
| 时长 | 560ms | 380ms |
| 响度 | -22.0 dBFS | -22.8 dBFS（更轻） |

**一听同源**：同根音、同音色家族、同空间感。**再听可分**：裁决是**下行、较长、较稳**（「事情定了，需要你定夺」）；提问是**上行、较短、更轻**（「有一个问题问你」）。二者并听时，方向与长短是第一区分线索，音色与空间是「同族」线索。

### 7.2 构思

- 上行二度/五度是跨文化的「疑问」语调（语调上扬）；下行是「陈述/落定」语调。
- 提问不应像错误，也不应像完成；因此保持在 notification 音区（E5–A5），不上错误低频，也不加错误饱和。
- 用 `rms_offset_db = -0.8` 让提问永远比裁决轻一档；这是「同族里的轻声」。

### 7.3 场景

人类 / 治理层向 agent 发出一个**待回答的问题**（permission ask、澄清问题、非裁决型请示）时播放：**「有人在问你」**，而不是「裁决到了、必须定夺」。

### 7.4 触发方案（本批不接线）

- 建议机制：按 `question_card.source` 分流——
  - `governance_submission` → `decision_required`（裁决到达，沿用 P-02 触发）；
  - `permission_ask` → `question_asked`（提问）。
- 现有 W4-P4 适配器在 `u6Signal.questionCards` 新增 `signal_id` 时触发 P-02（见 `w4p4_impl_brief.md` §三）；V2 接线时应**在同一只读订阅内读取 `question_card.source` 再路由**，不新建第二套入口。
- **接入前必核**：`question_card.source` 的真实字段名/取值/是否已存在于 U6 契约；若字段缺失，需先补契约或适配器映射（属后续接线批次，不得在本批臆造字段）。
- **防骚扰**：沿用 `dedupeKey = question:{signal_id}`（或 `question_id`）与 2s 去重；同一 signal 只响一次。

---

## 八、新增语义二：`root_pacing`（主线程起搏）——"已恢复、继续"

### 8.1 语义与场景

对应 F34 `root_repacing`：**主线程卡死/停滞 → 自动终止 → 起搏恢复/续跑**。声音要表达的不是「出事了」，而是**「心跳回来了，继续」**。

- 场景：主线程长时间无进展被看护机制判定停滞，执行受控终止并重新起搏后续跑；此时给人类一个**低压力、可忽略**的恢复提示。
- 它属于 **notification**，不是 error：恢复本身是好事，不应惊吓。

### 8.2 构思与声音

- **两个低温暖脉冲**：E3 SINE 双击（0ms / 140ms），像心跳恢复；
- **温和上行解决**：A3 TRIANGLE → E4 MARIMBA（270ms / 400ms），像「重新接上、继续」；
- reverb 210ms / 湿 20%，lowpass 6kHz，无告警性高频，无错误低频压迫；
- 与 `connection_restored` 的区分：
  - `connection_restored` = 网络恢复，**A3 → E4 → A4 三音上行**，较亮、无心跳脉冲；
  - `root_pacing` = 主线程起搏，**E3 双击 + A3 → E4**，较低、有「心跳」节奏，收在 E4（不上 A4）。

### 8.3 触发方案（本批不接线）

- 当前渲染层**无 F34 `root_repacing` 事件源**；本批只交付声音设计 + 触发计划，**不做运行时接线**。
- 计划：待 F34 暴露「起搏/续跑」终态事件（或既有 run-state 事件中的对应状态）后，以**只读订阅**接入；建议 `dedupeKey = root-pacing:{turnSeq}`（同一回合只响一次），并与 `turn_complete`/`connection_restored` 做 1.5–2s 重叠抑制，避免双响。
- **接入前必核**：F34 事件的真实名称、载荷与生命周期；不得在本批猜测或直改 F34 代码。

---

## 九、`#12 decision_required` 尖锐感根因与重做

### 9.1 根因（可计算）

V1 `decision_required` = **A5 → E6，FM 合成器，BELL 包络**：

- **音区过高**：A5=880Hz、E6=1318.5Hz，基频已在高敏感区；
- **FM + BELL**：FM 产生密集非谐波边带，BELL 长尾把高频能量拖长；
- **attack ≈ 2.9ms**：瞬态陡，click 明显；
- **谱质心实测 6571Hz**（全 20 音最高），是「尖锐」的直接证据；
- RMS -20.84 / peak -11.55，在高频高能量的组合下更显刺耳。

### 9.2 重做

- **彻底移除 FM / 高频 BELL**；
- 音区下移：**E5（659Hz）→ A4（440Hz）**，整体比 V1 低一个八度以上；
- 音色改为 **SINE pad + MARIMBA**（暖木 + 低频托底）；
- attack 6.73ms、lowpass 5.8kHz、tanh 1.30、reverb 240ms/22%；
- 手势改为**下行陈述**（E5 → A4 + E4 settle），表达「已到，请定夺」，沉稳温和；
- 结果：谱质心 **730Hz**（V1 6571Hz），peak -13.76（V1 -11.55），没有高频刺点，但仍有清晰的存在感。

---

## 十、`#20 awaiting_elsewhere` 场景重诠释与重做

### 10.1 旧场景的问题

V1 语义写作「跨会话挂起/治理等待横幅」，声音是 **A4 → E5 FM BELL**。问题不只是音色（谱质心 3317Hz），而是**场景本身不清楚**：听者不知道「跨会话挂起」到底要我做什么，声音也没有传达「哪里需要我」。

### 10.2 新场景解读

V2 把该语义重诠释为：**「别处需要你」——另一个会话/另一条线程在等你**。

- 它不是错误，也不是完成，而是一个**柔和召唤**；
- 声音应让人「愿意过去看一眼」，而不是「被警报拽过去」；
- 因此：**低力度、轻上扬、略多空间/尾韵**，暗示「在那边」。

### 10.3 重做

- **E4 TRIANGLE → A4 MARIMBA** 的轻上扬（不是 V1 的 FM 铃）；
- E3 SINE pad 托底，reverb **270ms / 湿 25%**（全组最宽），lowpass 6.2kHz；
- `rms_offset_db = -1.0`（→ -23.0 dBFS），比常规提示更轻；
- 结果：谱质心 **713.5Hz**（V1 3317Hz），时长 390ms，peak -12.86；听感是「远处有人轻轻叫你」，不是「系统告警」。

> **是否合并/退役**：V2 判定**保留为独立语义**，理由是它对应真实的人类注意力切换（从当前会话到另一会话），与 `decision_required`（当前会话需要裁决）和 `question_asked`（当前会话有提问）语义不同。若人类在 W9 认为「另一会话等待」不值得单独出声，可再讨论合并；本批按人类默认要求重做为柔和召唤。

---

## 十一、试听对比说明（建议 A/B 顺序）

试听页：`test_reports/f35/v2_design/audition_v2.html`（相对路径引用真实 WAV；V1↔V2 并排）。

**建议先听这 6 组**（预期差异最大、最能验证方向）：

| A/B 对 | 预期差异（先听什么） |
|---|---|
| **V1 decision_required vs V2** | V1 是高而尖的 FM 铃（6571Hz）且长尾；V2 明显下沉、圆润、下行陈述（730Hz）。这是「尖锐感是否消除」的核心裁决点 |
| **V2 decision_required vs V2 question_asked** | 同根音/同音色；裁决**下行、长、稳**，提问**上行、短、轻**。判断「同源可分」 |
| **V1 awaiting_elsewhere vs V2** | V1 是高位 FM 铃、场景不明；V2 是低位轻上扬 + 宽空间，像「别处叫你」 |
| **V1 tool_rejected / tool_failed / turn_failed vs V2** | V1 高频 FM、峰值 -7.7~-9.6；V2 低频暖厚、峰值 -14 左右。判断「明确但不刺耳」 |
| **V2 root_pacing vs connection_restored** | 起搏＝E3 双击 + A3→E4（心跳感）；连接恢复＝A3→E4→A4（三音上行、较亮）。判断是否易混 |
| **V1 action_success vs V2** | V1 是 E6 高铃（1861Hz）；V2 降八度到暖木上行（1318Hz）。判断「成功音是否仍过于电子」 |

**其余 16 音**按类听：

- 操作 10 音：重点听「是否仍轻、是否拖手感、body 是否给到实体感而不变重」；
- 提示 9 音：重点听「和声是否自然、尾韵是否过长、是否腻」；
- 错误 3 音：重点听「低频是否有重量、是否闷、是否够明确」。

**听感判据建议**（不代批，仅给观察维度）：自然/圆润/丰满/层次、长时连听压力、语义可辨、与相邻语义可区分、默认 100% 是否过响、是否惊吓。

---

## 十二、复现与证据

| 证据 | 路径 | 结论 |
|---|---|---|
| V2 manifest（22 音参数/指标/SHA） | `modules/模块15_音景资产/assets/audio/v2/manifest_v2.json` | `count=22` / `semanticCount=19` / `status=candidate` / `runtimeWired=false` |
| 全量 + 逐音独立复现 | `test_reports/f35/v2_design/f40_repro_run1/`、`f40_repro_run2/` | 两跑均 **PASS**（F40 适配器，case 120s / whole 120s；实测 28.8s / 27.8s） |
| 两跑 SHA 对比 | `two_run_sha_diff.json` | FULL **22/22** 一致；INDEP **22/22** 一致 |
| V1 未变证明 | `v1_unchanged_proof.json` | **20/20** SHA 与 V1 manifest 一致；`allUnchanged=true` |
| 客观指标 | `metrics_v1_v2.csv` / `metrics_v1_v2.json` | 脚本实算（duration/peak/RMS/centroid/attack/decay） |
| 试听页 | `audition_v2.html` | V1↔V2 并排，供人类 W9 裁决 |

**复现命令**：

```powershell
$env:PYTHONPATH='C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site'
& D:\miniconda3\python.exe modules\模块15_音景资产\scripts\gen_soundscape_v2.py --out modules\模块15_音景资产\assets\audio\v2
& D:\miniconda3\python.exe modules\模块15_音景资产\scripts\verify_repro_v2.py
& D:\miniconda3\python.exe test_reports\f35\v2_design\collect_metrics.py --out-dir test_reports\f35\v2_design
```

---

## 十三、偏差 / 未闭合 / 待核

| # | 项 | 三值 | 说明 |
|---|---|---|---|
| D1 | V2 未接线 | 未接线（按指令） | catalog/settings/adapters 未改；V2 资产不会被播放 |
| D2 | `question_card.source` 字段 | 待核 | 接线前须核对真实字段名/取值；本批不臆造 |
| D3 | F34 `root_repacing` 事件源 | 待核 | 渲染层当前无该事件；本批只做设计与触发计划 |
| D4 | 人类听感 | 未开始 | W9 逐音裁决；执行者不代批 |
| D5 | V2 清单号 `P-02Q` / `P-12` | 候选登记 | 正式接 catalog/types 时需确认编号不与后续清单冲突 |
| D6 | V1 `REVIEW.html` | 未改（按范围） | 人类试听 V2 用 `test_reports/f35/v2_design/audition_v2.html`；未改 V1 审查物 |
| D7 | `bringup_done` 的 V1 attack=37.71ms | 度量口径 | V1 长 pad 导致首峰后移；V2 用分层在 9.61ms 内建立，指标为同一口径 |
| D8 | 错误音谱质心较低（243–315Hz） | 待听感 | 低频重量是设计目标；若 W9 认为「太闷」，可上调 lowpass/加中频谐波而不是恢复高频刺点 |
| D9 | V2 体积超出 V1 预算 | 已登记 | 22 WAV ≈ **680,108 B（≈664KB）**，V1 spec 的 20 音预算为 ≈490KB / 上限 ≤600KB。原因：22 音 + 短 reverb 尾使部分时长 +20–60ms。V2 未接线，暂不触发预算闸门；**若未来接线，须重新核定 dist 预算或压缩时长/格式**（如 Opus/WebM），不得直接套用 V1 600KB 结论 |
| D10 | V2 部分时长略超 V1 spec 带 | 已登记 | V1 spec：瞬时操作 60–180ms、启闭母题 300–320ms、错误 180–500ms。V2 实测：O-01 **360ms**、O-02 **340ms**（母题 + 短尾）、O-07 **210ms**、`turn_failed` **560ms**（多音下行 + 尾）。其余在带内。V2 未接线、未改契约；若 W9/接线要求严格带宽，可减 reverb 尾或 target_ms 重新生成（会改变 SHA，需重新复现） |

---

## 十四、三段交接

- **(1) 工程过程**：读 V1 脚本/manifest/README/DESIGN_PHILOSOPHY/REVIEW + f35 四锚 + `w4p4_impl_brief.md` §三 + `catalog.ts` → 设计 V2 声学管线（reverb/saturation/lowpass/body）→ 写 `soundscape_core_v2.py` + 22 个 `sounds_v2/gen_<id>.py` + 驱动/复现脚本 → 生成 22 WAV + `manifest_v2.json` → 两跑 F40 复现（22/22 FULL + 22/22 INDEP）→ 独立指标采集 + V1 未变证明 + 试听页 → 本简报 + README 追加。
- **(2) 交接状态**：**V2 候选已生成、可复现、未接线、未获人类听感签收**。V1 逐字节不变；F35 未闭合。
- **(3) 最终结果**：22 音 / 19 语义（10 op + 9 notification + 3 error）；响度梯度 -24 / -22 / -20.7；两新语义 `question_asked` / `root_pacing` 设计与触发方案；证据齐全。**未做**：接线、live、W9 听感裁决、F35 闭合、W9 代批。
