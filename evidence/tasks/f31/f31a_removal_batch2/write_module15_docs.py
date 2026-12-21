# -*- coding: utf-8 -*-
"""Generate modules/模块15_音景资产 README.md + DESIGN_PHILOSOPHY.md from manifest (data-driven)."""
import io
import json
import os

MOD = r"D:\eureka_agent\modules\模块15_音景资产"
MANIFEST = os.path.join(MOD, "assets", "audio", "manifest.json")


def w(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    m = json.load(io.open(MANIFEST, encoding="utf-8"))
    rows = []
    for s in m["sounds"]:
        rows.append(
            "| `{id}` | {inv} | {cls} | {dur:.0f} | {peak:.2f} | {rms:.2f} | `{asset}` |".format(
                id=s["id"], inv=s["inventoryId"], cls=s["class"], dur=s["durationMs"],
                peak=s["peakDbfs"], rms=s["rmsDbfs"], asset=s["asset"]
            )
        )
    table = "\n".join(rows)

    readme = """# 模块15 · 音景资产（Eureka Soundscape Assets）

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
│   └── gen_soundscape.py      # py 可复现生成脚本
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
""" + table + """

> 精确 SHA-256 与逐音 note 参数见 `assets/audio/manifest.json`（`manifest.schema = f35-soundscape-manifest/1`，`count = __COUNT__`）。

## 3. 复现（构建期）

依赖（见 `requirements.txt`，**非运行时**）：

```
pytheory==0.57.13
numpy==2.3.1
scipy==1.16.0
```

安装注意：pytheory 以 `--no-deps` 安装，避免拉入 sounddevice/rich 等运行期无关依赖。

生成：

```
python modules/模块15_音景资产/scripts/gen_soundscape.py \\
  --out modules/模块15_音景资产/assets/audio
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
""".replace("__COUNT__", str(m["count"]))
    w(os.path.join(MOD, "README.md"), readme)

    philosophy = """# 声音设计理念 · Eureka 音景（模块15）

## 1. 目标：功能反馈，不是音乐

Eureka 音景不是"配乐"，而是**低干扰的操作/状态反馈层**。判断标准是"听者能否在不看屏幕时
辨认发生了什么"，不是"好听"。因此：
- 短（60–600ms）、单声道、44.1kHz，尽量不占注意力；
- 语义可辨（操作 / 提示 / 错误三类在音色与响度上分层）；
- 可被设置面板逐项关闭/调音量，默认全开仅在人类批准后成立。

## 2. 三类分层（响度即重要性）

| 类 | RMS 目标 | 语义 | 设计意图 |
|---|---|---|---|
| operation | -24 dBFS | 用户动作确认（发送/拖拽/权限/成功…） | 最轻，避免连续操作时吵 |
| notification | -20 dBFS | 需要留意但不紧急（回合完成/裁决到达/连接变化…） | 明显但不刺耳 |
| error | -18 dBFS | 失败/拒绝/异常 | 最响且音色更"硬"，提示需要处理 |

响度先按分类 RMS 校准，再以分类峰值上限封顶，保证"同类一致、异类可分"。

## 3. 音色与包络

- 音高/音色由 pytheory（SINE / TRIANGLE / MARIMBA / FM）提供，构建期一次性生成；
- 包络用**项目自有 ADSR / 指数衰减**：pytheory 的 BELL/PLUCK 对短音会退化为仅 attack 瞬态，
  故改用 `Envelope.NONE` + 自有包络，使每个音的起音与尾音可控、可复现；
- 2ms 淡入 / 10–30ms 淡出 + 80Hz 高通：防爆音、去直流与低频轰鸣。

## 4. 可复现即资产可信

20 音全部由 `scripts/gen_soundscape.py` 依固定参数生成；两跑 SHA-256 20/20 一致。
`manifest.json` 记录每音的 note 参数、时长、峰值、RMS 与 SHA，任何"听起来变了"都可先对哈希，
排除"文件被替换"再讨论听感。

## 5. 防骚扰是设计的一部分（实现侧）

音景的"好用"很大程度取决于**不响**：同 dedupeKey 2s、同 ID 800ms、分类冷却（op 120ms /
notification 300ms / error 1500ms）、全局最小间隔 100ms、最大并发 3。资产设计（短、低响度）
与播放策略（去重/冷却）共同构成"反馈而不打扰"。

## 6. 不改语义的边界

本轮只把资产从 cherry 资产目录迁入独立模块并保持音频字节与语义不变；任何音高/时长/响度变更
都应视为**新的声音设计**，需重新生成、对哈希、并走人类听感审批（W9），不得以"搬迁"为名偷改。
"""
    w(os.path.join(MOD, "DESIGN_PHILOSOPHY.md"), philosophy)
    print("wrote README.md + DESIGN_PHILOSOPHY.md; sounds=%d" % m["count"])


if __name__ == "__main__":
    main()
