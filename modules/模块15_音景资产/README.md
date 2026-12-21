# 模块15 · 音景资产（Eureka Soundscape Assets）

> 定位：Eureka 反馈音景的**唯一权威资产模块**。20 个合成原创 WAV、生成脚本、manifest、许可与设计理念。
> 归属：`modules/模块15_音景资产/`（独立模块，不依赖 cherry/opencode）。
> 状态：**资产与实现已交付；人类逐音听感审批（W9）未做**——本模块不自称听感通过。

## 1. 结构

```
modules/模块15_音景资产/
├── README.md                  # 本文件（用途 / 资产清单 / 复现 / 接线）
├── DESIGN_PHILOSOPHY.md       # 声音设计理念
├── THIRD_PARTY_NOTICES.md     # 许可（pytheory MIT；无第三方采样）
├── requirements.txt           # 构建期依赖（非运行时）
├── manifest.json              # 20 音参数 + SHA-256 + 时长/峰值/RMS 证据
├── scripts/
│   ├── gen_soundscape.py      # 总装配驱动（按序调用 20 音，写 manifest + notices）
│   ├── soundscape_core.py     # 共享音频原语与分类目标（唯一合成逻辑）
│   ├── verify_repro.py        # 复现校验（全量 + 逐音独立，SHA 比对）
│   ├── __init__.py
│   └── sounds/
│       ├── __init__.py
│       └── gen_<sound_id>.py  # 20 个逐音脚本（每音参数只在其自身脚本）
└── assets/
    └── audio/
        ├── f35_*.wav          # 20 个成品（PCM16 / 单声道 / 44.1kHz）
        └── manifest.json      # 同 manifest.json（随资产同目录，便于核对）
```

> 说明：为便于资产目录自洽，`manifest.json` 在模块根与 `assets/audio/` 各存一份（内容一致）；
> 以 `assets/audio/manifest.json` 为随资产核对副本。

## 2. 资产清单（20 音 / 17 语义）

- 格式：WAV / PCM 16-bit / 单声道 / 44.1kHz。
- 类别与响度目标（RMS）：操作 **-24 dBFS**（10 音）/ 提示 **-20 dBFS**（7 音）/ 错误 **-18 dBFS**（3 音）。
- 全部由 pytheory 0.57.13（MIT）合成，**无第三方采样**；pytheory 代码不分发。

| sound_id | 清单 | 类 | dur(ms) | peak(dBFS) | RMS(dBFS) | 文件 |
|---|---|---|---|---|---|---|
| `madoka_engage` | O-01 | operation | 320 | -15.63 | -24.39 | `f35_madoka_engage.wav` |
| `madoka_disengage` | O-02 | operation | 300 | -14.75 | -24.12 | `f35_madoka_disengage.wav` |
| `message_send` | O-03 | operation | 80 | -14.62 | -24.12 | `f35_message_send.wav` |
| `ide_ref_dropped` | O-04 | operation | 120 | -17.48 | -24.48 | `f35_ide_ref_dropped.wav` |
| `ide_drag_start` | O-05 | operation | 60 | -16.43 | -25.10 | `f35_ide_drag_start.wav` |
| `ide_panel_toggle` | O-06 | operation | 90 | -13.15 | -24.62 | `f35_ide_panel_toggle.wav` |
| `decision_submitted` | O-07 | operation | 180 | -17.09 | -24.52 | `f35_decision_submitted.wav` |
| `tool_permission_granted` | O-08 | operation | 120 | -16.28 | -24.24 | `f35_tool_permission_granted.wav` |
| `tool_permission_denied` | O-08 | operation | 140 | -15.83 | -24.29 | `f35_tool_permission_denied.wav` |
| `action_success` | O-09 | operation | 90 | -19.40 | -24.53 | `f35_action_success.wav` |
| `turn_complete` | P-01 | notification | 400 | -11.17 | -20.78 | `f35_turn_complete.wav` |
| `decision_required` | P-02 | notification | 500 | -11.55 | -20.84 | `f35_decision_required.wav` |
| `tool_rejected` | P-03 | error | 350 | -9.57 | -19.09 | `f35_tool_rejected.wav` |
| `tool_failed` | P-03 | error | 200 | -7.70 | -18.52 | `f35_tool_failed.wav` |
| `turn_failed` | P-04 | error | 500 | -8.67 | -18.08 | `f35_turn_failed.wav` |
| `connection_lost` | P-05 | notification | 450 | -10.28 | -21.09 | `f35_connection_lost.wav` |
| `connection_restored` | P-05 | notification | 450 | -10.50 | -21.10 | `f35_connection_restored.wav` |
| `subagent_terminal` | P-06 | notification | 250 | -12.44 | -21.18 | `f35_subagent_terminal.wav` |
| `bringup_done` | P-07 | notification | 600 | -12.05 | -20.43 | `f35_bringup_done.wav` |
| `awaiting_elsewhere` | P-08 | notification | 350 | -12.69 | -20.81 | `f35_awaiting_elsewhere.wav` |

> 精确 SHA-256 与逐音 note 参数见 `assets/audio/manifest.json`（`manifest.schema = f35-soundscape-manifest/1`，`count = 20`）。

## 3. 复现（构建期）

依赖（见 `requirements.txt`，**非运行时**）：

```
pytheory==0.57.13
numpy==2.3.1
scipy==1.16.0
```

安装注意：pytheory 以 `--no-deps` 安装，避免拉入 sounddevice/rich 等运行期无关依赖。

结构：`scripts/soundscape_core.py` 承载共享合成原语与分类目标；每个音的参数（音高/时长/增益/音色/包络、
目标时长、清单号、类别）**只在其自身的** `scripts/sounds/gen_<sound_id>.py` 中；`scripts/gen_soundscape.py`
按 O-01..O-09、P-01..P-08 顺序装配 20 音并写 manifest 与 notices。

生成（全量）：

```
python modules/模块15_音景资产/scripts/gen_soundscape.py \
  --out modules/模块15_音景资产/assets/audio
```

单独复现某个音（逐音脚本仅依赖 soundscape_core）：

```
python modules/模块15_音景资产/scripts/sounds/gen_<sound_id>.py \
  --out <dir>
```

复现校验（全量重跑 + 逐音独立重跑，20/20 SHA 比对 manifest）：

```
python modules/模块15_音景资产/scripts/verify_repro.py
```

生成契约（脚本内固化，改参数会改变 SHA）：
1. 去首尾静音（< -60 dBFS），保留 2ms pre-roll / 10ms tail；
2. 2ms 淡入 / 10–30ms 淡出（防爆音）；
3. 二阶 80Hz 高通（去直流/低频轰鸣）；
4. 按分类 RMS 目标校准，再以分类峰值上限封顶；
5. 输出 16-bit PCM 单声道 44.1kHz；
6. 写 manifest（SHA-256 / 时长 / peak / RMS）。

> 实现口径：pytheory 的短音包络会退化为"仅 attack 瞬态"，故生成器改用 `Envelope.NONE` 原始波形 +
> 项目自有 ADSR/指数衰减（`ENV_SHAPE`）；pytheory 仍只提供音高与音色。此为实现口径，不改 20 音语义。

## 4. 接线（性能优先）

- 运行时消费者：`cherry-studio-v1.9/src/renderer/src/services/soundscape/catalog.ts`。
- 接线方式：**Vite `?url` 静态导入**（构建期发射到 dist；**零运行时网络请求**），指向本模块
  `assets/audio/f35_*.wav`。
- 为什么这样性能好：
  - 静态导入在构建期即被 Rollup 打包/哈希，运行时直接命中已加载资源，无额外 fetch 往返；
  - 仍是单声道短音（总 ≈480KB），解码与并发成本低；
  - cherry renderer 的 `server.fs.allow` 已包含 `resolve('../modules')`（模块8/9/10/12/13 同构先例），
    本模块路径在允许范围内，**无需新增构建面授权**。
- 单真相源：音频文件只在本模块存在；cherry 不再保留副本，避免双源漂移。

## 5. 许可

见 `THIRD_PARTY_NOTICES.md`。资产由 pytheory（MIT, Copyright (c) 2026 Kenneth Reitz）在构建期生成，
参数为项目自有；不含第三方音频采样；不随产品分发 pytheory 源码或运行期依赖。

## 6. 人类审批（W9，不代批）

逐音听感 / 默认 100% 是否过响 / chatbox 两音是否品牌泄漏 等，仍需人类在 W9 逐条给出
"通过 / 修改 / 备注"。**执行者不代批**；本模块交付资产与证据，不宣称听感通过。

## 7. V2 候选音景（candidate，未接线）

- **V1 为现行**：上文 §一~§六 的 20 音 / 17 语义、`assets/audio/f35_*.wav`、`assets/audio/manifest.json`
  与 `scripts/{soundscape_core,gen_soundscape,verify_repro}.py` **保持逐字节不变**；运行时
  `catalog.ts` 仍指向 V1，本批**不接线**。
- **V2 = 候选重设计**（2026-11-09，人类听感待裁决）：22 音 / 19 语义 = 20 音全量优化 +
  新增 `question_asked`（提问，P-02Q）与 `root_pacing`（主线程起搏，P-12）。
  资产在 `assets/audio/v2/f35_*.wav` + `assets/audio/v2/manifest_v2.json`（`status=candidate`,
  `runtimeWired=false`）；脚本在 `scripts/soundscape_core_v2.py`、`scripts/sounds_v2/gen_<id>.py`、
  `scripts/gen_soundscape_v2.py`、`scripts/verify_repro_v2.py`。
- **V2 声音方向**：短 reverb（合成 IR 卷积）+ `tanh` 软饱和 + 低通去毛刺 + sub-octave body；
  三类差异化增强（操作＝质感 / 提示＝和声丰满+余韵 / 错误＝低频重量+柔化）；响度梯度收窄为
  操作 -24 / 提示 -22 / 错误 -20.7 dBFS RMS。
- **复现（构建期）**：

  ```
  python modules/模块15_音景资产/scripts/gen_soundscape_v2.py \
    --out modules/模块15_音景资产/assets/audio/v2
  python modules/模块15_音景资产/scripts/verify_repro_v2.py
  ```

  设计说明见 `.trae/specs/f35-ux-soundscape/ledger/v2_design_brief.md`；证据见
  `test_reports/f35/v2_design/`（两跑 SHA、逐音独立复现、V1 未变证明、客观指标、试听页）。
- **三值**：V2 = 候选已生成、可复现；**未接线、未获人类听感签收、不宣称 F35 闭合**。

## 8. V3 候选音景（candidate，未接线）

- **V1/V2 保持逐字节不变**：V1（20 音 / `assets/audio/f35_*.wav` / `manifest.json`）、
  V2（22 音 / `assets/audio/v2/` / `manifest_v2.json`）及其脚本、`REVIEW.html` /
  `REVIEW_V2.html` 均未改动；运行时 `catalog.ts` 仍指向 V1，本批**不接线**。
- **V3 = 基于 V2 的候选调优**（2026-11-09，人类听感待裁决）：22 音 / 19 语义，逐条落实
  人类反馈。资产在 `assets/audio/v3/f35_*.wav` + `assets/audio/v3/manifest_v3.json`
  （`status=candidate`, `runtimeWired=false`, `fmFree=true`）；脚本在
  `scripts/soundscape_core_v3.py`、`scripts/sounds_v3/gen_<id>.py`、
  `scripts/gen_soundscape_v3.py`、`scripts/verify_repro_v3.py`。
- **V3 声音方向**：**FM-free**（仅 SINE/TRIANGLE/MARIMBA）+ 8–12ms 余弦起音与 25–60ms
  平滑释放 + **700–1300Hz 温和峰切**（去鼻音）+ 更干短 reverb + `tanh` 低驱动软饱和；
  `turn_complete`/`subagent_terminal` 尾音只用协和音程（八度/纯四/纯五）；#6/#18/#22
  收紧时长；#11/#19 去不协和 B5。响度梯度维持操作 -24 / 提示 -22 / 错误 -20.7 dBFS RMS。
- **复现（构建期）**：
  ```
  python modules/模块15_音景资产/scripts/gen_soundscape_v3.py \
    --out modules/模块15_音景资产/assets/audio/v3
  python modules/模块15_音景资产/scripts/verify_repro_v3.py
  ```
  设计说明见 `.trae/specs/f35-ux-soundscape/ledger/v3_design_brief.md`；证据见
  `test_reports/f35/v3_design/`（两跑 SHA、逐音独立复现、V1/V2 未变证明、指标、
  `audition_v3.html` 三版对比）。
- **三值**：V3 = 候选已生成、可复现；**未接线、未获人类听感签收、不宣称 F35 闭合**。

## 9. V4 候选音景（candidate，未接线）

- **V1/V2/V3 保持逐字节不变**：三版资产、manifest、脚本、`REVIEW*.html` 均未改动（153/153 文件对
  开工前 SHA 基线一致）；运行时 `catalog.ts` 仍指向 V1，本批**不接线**。
- **V4 = 基于 V3 的去电音毛刺/圆润调优**（2026-11-09，人类听感待裁决）：22 音 / 19 语义，其中
  **8 音冻结（V4 == V3 逐字节相同）**、**14 音调优**。资产在 `assets/audio/v4/f35_*.wav` +
  `assets/audio/v4/manifest_v4.json`（`status=candidate`, `runtimeWired=false`,
  `saturationFree=true`, `lowpassOrder=4`）；脚本在 `scripts/soundscape_core_v4.py`、
  `scripts/sounds_v4/gen_<id>.py`、`scripts/gen_soundscape_v4.py`、`scripts/verify_repro_v4.py`。
- **V4 声音方向**：去掉 `tanh` 饱和；14 调优音改 **sine 主导 + 低阶谐波**（陡滚降）+ **4 阶陡低通**
  （操作 ~6k / 提示 ~4.5–4.8k / 错误 ~3.5–3.7k）+ **smoothstep 包络** + 更平滑更干的短 IR reverb +
  **末端 30–70ms 平滑 fade**；8 冻结音复用 V3 core/参数，WAV 与 V3 一致。响度梯度维持
  操作 -24 / 提示 -22 / 错误 -20.7 dBFS RMS。
- **复现（构建期）**：
  ```
  python modules/模块15_音景资产/scripts/gen_soundscape_v4.py \
    --out modules/模块15_音景资产/assets/audio/v4
  python modules/模块15_音景资产/scripts/verify_repro_v4.py
  ```
  设计说明见 `.trae/specs/f35-ux-soundscape/ledger/v4_design_brief.md`；证据见
  `test_reports/f35/v4_design/`（两跑 SHA、逐音独立复现、**冻结 8 音 V4==V3**、V1/V2/V3 未变证明、
  指标含 spectral flatness / >4kHz、`audition_v4.html` 四版对比）。
- **三值**：V4 = 候选已生成、可复现；**未接线、未获人类听感签收、不宣称 F35 闭合**。
