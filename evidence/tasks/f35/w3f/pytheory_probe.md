# f35 W3-F · pytheory 可用性探针证据（D1 前置）

> **性质**：离线夹具探针（静态设计支撑），**非 live、非产品码、非测试闭合**。
> **日期**：2026-11-08
> **执行者**：W3-F（f35 四锚 + 设计叶）
> **环境**：Windows / Python 3.13.5（D:\miniconda3\python.exe）/ numpy 2.3.1 / scipy 1.16.0
> **写面**：本文件 + `C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\**`（临时目录，不属工程资产）
> **wall**：单次探针 ≤ 60s；总探针 < 2min；未启 dev / 核 / 桥 / 浏览器；未注入任何会话。

---

## 一、包身份（PyPI 元数据）

命令：

```powershell
python -c "import urllib.request,json; d=json.load(urllib.request.urlopen('https://pypi.org/pypi/pytheory/json',timeout=15)); i=d['info']; print(i['name'],i['version'],i.get('license_expression'),i.get('requires_python'),i.get('requires_dist'))"
```

实测输出（摘录）：

| 字段 | 值 |
|---|---|
| name | `pytheory` |
| version | `0.57.13`（最新） |
| license_expression | **MIT** |
| requires_python | `>=3.10` |
| summary | `Music Theory for Humans` |
| author_email | `Kenneth Reitz <me@kennethreitz.org>` |
| project_urls | GitHub `kennethreitz/pytheory`；文档 `pytheory.org` |
| requires_dist | `sounddevice`, `scipy`, `rich>=14.3.3`；extras：`live`→`python-rtmidi`、`link`→`LinkPython-extern`、`diagrams`→`cairosvg` |
| wheel | `pytheory-0.57.13-py3-none-any.whl`（298,536 B，pure-python） |
| license file | wheel 内 `pytheory-0.57.13.dist-info/licenses/LICENSE`（MIT，Copyright (c) 2026 Kenneth Reitz） |

**结论（包身份）**：`pytheory` **不是 JS/TS/npm 包**；npm registry `GET /pytheory` 实测 **HTTP 404**（无同名 npm 包）。它是 **Python 包**，MIT 许可，pure-python wheel，Python ≥3.10。

npm 复核命令与输出：

```powershell
python -c "import urllib.request; urllib.request.urlopen('https://registry.npmjs.org/pytheory', timeout=15)"
# urllib.error.HTTPError: HTTP Error 404: Not Found
```

---

## 二、离线合成能力（不装 sounddevice）

为避免把 `sounddevice`（PortAudio 播放后端）拉进探针，采用：

```powershell
python -m pip install --no-deps --target <tmp>\site pytheory==0.57.13
$env:PYTHONPATH="<tmp>\site"
```

导入与渲染实测：

```python
import pytheory, sys
print(pytheory.__version__)                 # 0.57.13
print('sounddevice loaded:', 'sounddevice' in sys.modules)  # False
from pytheory import Tone
from pytheory.play import save, Synth, Envelope
save(Tone.from_string('A4'), 'test_a4.wav', synth=Synth.SINE, t=180, envelope=Envelope.PIANO)
```

实测结果：

| 项 | 值 |
|---|---|
| 导入 | 成功；`sounddevice` **未加载**（懒导入，仅 `play()` 需要） |
| 输出 | `test_a4.wav`，15,920 B |
| WAV 头 | channels=1 / rate=44100 / width=2（16-bit PCM） / frames=7938 / 时长 180.0ms |
| 峰值 | **-0.1 dBFS**（`save()` 内部归一到 0 dBFS 附近） |
| RMS | **-11.29 dBFS** |
| 结论 | `save()` 可在**无 sounddevice** 的离线环境生成 WAV；但默认电平过高，必须后处理到设计目标（见 §五） |

---

## 三、确定性（I10 可复现资产的硬前提）

两次独立运行、同参数、比 SHA-256：

| 合成器 / 包络 | 参数 | 两跑 SHA-256 | 结论 |
|---|---|---|---|
| `Synth.SINE` / `Envelope.PLUCK` | E5，150ms | `98F2B9B7BFD769143C35B50AAD52B3D2F37D497B6B3E7B47650F634F3406581D` ×2 | **一致** |
| `Synth.PLUCK` / `Envelope.PLUCK` | E5，200ms | `48A3AECB4B7C1AED25154367880BA20C9D7CC479B7EA2BD0237182488DFA3EFE` ×2 | **一致** |
| `Synth.MARIMBA` / `Envelope.MALLET` | A4，300ms | `D09F032185B910741FE04D8092730D845240953D0E3C174E812232A1CECBBB60` ×2 | **一致** |

**依据**：`play.py` 内噪声型合成器的 RNG 以音高确定性播种（`numpy.random.default_rng(int(hz * 100) % 2**31)`），非系统熵；`save()` 本身无时间戳/随机化。**结论**：在**固定 pytheory 版本 + 固定 numpy/scipy 版本 + 固定参数**下，资产可逐字节复现。B2 仍需对 20 个实际参数逐资产做两跑哈希登记。

---

## 四、多音动机渲染（Score / render_score）

```python
from pytheory import Score, Duration
from pytheory.play import render_score
s = Score('4/4', bpm=120)
p = s.part('lead', synth='sine', envelope='pluck')
p.add('E5', Duration.EIGHTH)
p.add('A5', Duration.EIGHTH)
b = render_score(s)   # float32 stereo
```

实测：`buf (22050, 2) float32`，peak `0.8333`（≈ -1.58 dBFS），时长 0.5s；经 `mean(axis=1)` 下混单声道 + 16-bit 写出成功（44,144 B）。

**结论**：单音用 `save()`、多音动机用 `Score` + `render_score()` 两条公开路径均可用；噪声型合成器确定性成立。

---

## 五、发现的风险 / 约束（必须写入设计）

| # | 事实 | 影响 | 处置 |
|---|---|---|---|
| R1 | `pytheory` 是 **Python** 包，非 JS/TS | 不能进 Electron 渲染层/主进程运行时 | **仅资产生成期使用**；产物 WAV 随产品打包，运行时零 pytheory 依赖 |
| R2 | `pytheory` 依赖 `sounddevice` / `scipy` / `rich`；`scipy` 体积大 | 若整包装入会污染构建环境 | 资产批用 **`--no-deps` + 显式 numpy/scipy**；`sounddevice` 不需要；`rich` 源码内**无 top-level import**（仅 CLI/REPL 入口使用，grep 证据见 §五.1）；生成器先不装 rich，导入失败再补；记录 `requirements-f35.txt` 并锁版本 |
| R3 | `play.py` 顶层 `import numpy`，但 `numpy` **未在 Requires-Dist 直接声明**（靠 scipy/sounddevice 传递） | 仅 `--no-deps` 安装时可能缺 numpy | 生成器 requirements **显式钉 numpy**；CI 资产检查不依赖 pytheory |
| R4 | `save()` 输出峰值 ≈ 0 dBFS，RMS ≈ -11 dBFS | 直接使用会偏响/削波 | 生成管线强制后处理：去首尾静音、短淡入淡出、峰值/响度归一、16-bit 写出 |
| R5 | 包 classifier = `Development Status :: 3 - Alpha`；0.57.x 版本密集 | API 可能漂移 | **钉死 `pytheory==0.57.13`**；manifest 记录生成器版本；B2 逐资产哈希锁定 |
| R6 | 确定性已验证 SINE/PLUCK/MARIMBA，FM/NOISE/SUPERSAW 未逐一验证 | 若选未验证合成器，复现性未知 | B2 对**实际使用的每个** synth/envelope 组合做两跑哈希；不通过则该音改用已验证合成器 |
| R7 | MIT 许可 | 若分发 pytheory 代码需附许可 | **不分发 pytheory 代码**；仅在 `THIRD_PARTY_NOTICES.md` 记录“资产由 pytheory 0.57.13（MIT）生成”+ 许可文本；音频产物为项目原创合成 |

---

### 五.1 `rich` 依赖的源码证据

命令（对整个 wheel 解包目录）：

```powershell
Select-String -Path "<extract>\pytheory\*.py" -Pattern "^(from|import) rich|rich\."
```

实测：**无命中**。`__init__.py` 只导入 `tones/systems/scales/ragas/maqam/chords/charts/serialism/rhythm/play`；`rich` 出现在 `cli.py` / `repl.py` / `live_tui.py`（未被 `__init__` 导入）。**结论**：`save()` / `render_score()` 不依赖 rich；生成器可先不装 rich（B2 若导入失败再补）。

---

## 六、许可与归属结论

- `pytheory`：**MIT**，可用于闭源/商业项目的构建期工具；不修改其源码。
- 生成音频：由项目自有脚本 + 项目指定参数合成，**不含第三方采样**；按项目自有资产管理。
- 交付包内**不包含** pytheory wheel / 源码 / 运行时依赖；仅含生成的 WAV + manifest + 生成脚本 + `THIRD_PARTY_NOTICES.md`（构建期工具归属）。

---

## 七、替代方案（若 B2 复核推翻 pytheory）

| 方案 | 说明 | 何时启用 |
|---|---|---|
| **A. 纯 numpy/scipy 自写合成器** | 正弦/三角/FM + ADSR + 包络，脚本 <150 行；音高关系用常量表或 `music21`（不必要） | pytheory 安装/许可/复现任一不成立 |
| **B. Node/Chromium `OfflineAudioContext` 生成** | 用 Chromium 离线渲染 WAV，零 Python | 需要与渲染层 Web Audio 完全同源时 |
| **C. 手写 WAV（numpy 直接写 PCM）** | 最简，但音色表现力弱 | 仅作兜底 |

> 三方案均**不改变**本设计的 17 项语义、settings 契约、门控与测试计划；仅改变资产生成器。按 f35-D1 备注，若替代改变设计语义才条件升 R；当前替代**不改变语义**，登记即可。

---

## 八、探针边界声明

- 本探针**未**启动 dev 实例、**未**连接核/桥、**未**注入任何会话、**未**写产品码、**未**改 `public/` / rules / AGENTS / current-note / DECISION_SHEET。
- 本探针**不是**通道 A/B 测试，不构成任何闭合证据；只回答“pytheory 能否在离线资产生成期使用”。
- 临时文件位于 `C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\`，可随时清理，不属工程资产。
