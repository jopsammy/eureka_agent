# E_local_env — 本机运行时环境与网络可达性事实清单（只读探测）

> 探测时间：2026-12-15 00:35 ~ 00:50（本机时钟，`nvidia-smi` 头部时间戳 `Tue Dec 15 00:35:06 2026`）
> 探测方式：**全程只读**——未安装任何包、未启动任何服务、未改动除本文件外的任何文件；所有子进程均带 `timeout<=30s`；全部经 `bash(script, interpreter=python)` 执行（cmd 会吞多行 `python -c`）。
> 机器：Windows 11 (`Windows-11-10.0.26200-SP0`)，中文系统；用户 `jopsa`，`%USERPROFILE% = C:\Users\jopsa`；会话 cwd `D:\视频与音乐产出模块`。
> 规划三问结论：Q1=是｜Q2=否｜Q3=否｜定档=L0（只读探测，不安装不落业务改动）

---

## 0. 一句话结论

| 项 | 状态 |
|---|---|
| Python | ✅ 系统 `D:\miniconda3\python.exe` 3.13.5 / conda env `video` 3.11.16（**无 torch**） / Aki SD WebUI 内置 python **3.11.9 + torch 2.7.0+cu128（CUDA 可用）** |
| 生图现成底座 | ✅ 已有 `sd-webui-aki-v4.11.1-cu128`（A1111 系，非 ComfyUI），带 diffusers/transformers/xformers/gradio |
| ffmpeg | ✅ **9.0.2 full build**（winget 路径，已在 PATH） |
| git | ✅ 2.52.0.windows.1 |
| node / npm / pnpm | ✅ node v24.18.0 / npm 11.16.0 / pnpm 存在 |
| HF 直连 | ✅ `huggingface.co` 200 OK（经本机 Clash TUN，见 §3）；hf-mirror / modelscope 均可达 |
| HF 缓存 | ⚠️ 目录存在但仅 **2.7 MB**，只有两个评测数据集（gpqa / hle），**无任何模型权重**；ModelScope 缓存**不存在** |
| 端口 | 7860 / 8188 **空闲**；7890 被 Clash 占用（混合代理口） |
| GPU | RTX 4070，**12282 MiB**，当前空闲 **10752 MiB**，计算能力 **8.9（Ada）**，**bf16=true**，torch 有 `float8_e4m3fn` ✅ |

---

## 1. Python 环境

### 1.1 系统 python

| 项 | 值 |
|---|---|
| `where python` | `D:\miniconda3\python.exe` |
| 版本 | **3.13.5** `Anaconda, Inc. build (Jun 12 2025)`，MSC v.1929 64-bit |
| pip | `D:\miniconda3\Scripts\pip.EXE`，**pip 25.1**（python 3.13） |
| `uv` | ❌ 不存在（`where uv` = null） |
| `conda` | `D:\miniconda3\Scripts\conda.EXE` |
| `mamba` | ❌ 不存在 |
| `py` 启动器 | ❌ 不存在 |
| `python3` | `C:\Users\jopsa\AppData\Local\Microsoft\WindowsApps\python3.EXE`（Windows Store 占位） |

**已装包（310 个，节选）**：`fastapi 0.135.1` / `uvicorn 0.41.0` / `httpx 0.28.1` / `huggingface_hub 1.3.1` / `numpy 2.3.1` / `onnxruntime 1.27.0` / `pillow 12.3.0` / `requests 2.32.5` / `httpx-sse 0.4.3`。
**❌ 无 torch / 无 diffusers / 无 transformers / 无 xformers / 无 safetensors / 无 accelerate / 无 gradio**（即系统 base 环境**不是** ML 环境，只有 HTTP/基础库）。

### 1.2 conda 环境（`conda env list`）

```
video                  C:\Users\jopsa\.conda\envs\video
base                   D:\miniconda3
```

- `video` 环境：python **3.11.16**，64 个包，**`has_torch = false`**（`importlib.util.find_spec('torch') is None`，distribution 名单无 torch）。
- 内容画像：**manim 0.21.0**（数学动画）+ `av 18.1.0` / `imageio-ffmpeg 0.6.0` / `pydub 0.25.1` / `sounddevice 0.5.6` / `srt 3.5.3` / `edge-tts 7.3.1` / `pycairo` / `moderngl` / `scipy 1.17.1` / `numpy 2.4.6` / `pillow 12.3.0`。
- ⇒ 这是一个「视频合成/配音字幕」工具环境（无 GPU 栈）。

### 1.3 Aki SD WebUI 内置 python（唯一带 CUDA torch 的环境）

- 路径：`D:\aki-sd-webui\sd-webui-aki-v4.11.1-cu128\sd-webui-aki-v4.11.1-cu128\python\python.exe`
  （注意实际目录是**双层嵌套**：`sd-webui-aki-v4.11.1-cu128\sd-webui-aki-v4.11.1-cu128\`；`D:\aki-sd-webui\python\` 不存在）
- python：**3.11.9**
- torch：**`2.7.0+cu128`**，`torch.version.cuda = 12.8`，cuDNN **90701**（9.x），**`torch.cuda.is_available() = True`**
- 关键 ML 包（222 个分布）：
  `diffusers 0.31.0` / `transformers 4.30.2` / `xformers 0.0.30+4cf69f09.d20250606`（另有同名 .whl 留在根目录）/ `accelerate 0.21.0` / `safetensors 0.4.2` / `peft`(无) / `open_clip_torch`(无) / `clip 1.0` / `timm 0.6.7` / `einops 0.4.1` / `opencv-python 4.10.0.84` / `onnxruntime-gpu 1.20.1` / `gradio 3.41.2` / `fastapi 0.94.0` / `uvicorn 0.34.0` / `numpy 1.26.2` / `Pillow 9.5.0` / `scipy 1.14.1`
  **❌ 无 `whisper` / `faster-whisper` / `moviepy` / `soundfile` / `librosa` / `triton` / `bitsandbytes` / `modelscope`**
- 版本偏旧（transformers 4.30.2 / diffusers 0.31.0 / gradio 3.41.2），直接用于 MiniMax 系/新模型（常需新版 diffusers/transformers）大概率需要新建独立 venv（避免污染 A1111 环境）。

---

## 2. 工具链与已装软件

| 工具 | 路径 | 版本 |
|---|---|---|
| ffmpeg | `C:\Users\jopsa\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.EXE` | **9.0.2-full_build-www.gyan.dev**（`--enable-gpl --enable-version3 --enable-static`，gcc 16.2.0） |
| ffprobe | 同目录 | 存在 |
| git | `C:\Program Files\Git\cmd\git.EXE` | **2.52.0.windows.1** |
| node | `C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE` | **v24.18.0** |
| npm | `...\nodejs\npm.CMD` | **11.16.0**（须经 `cmd /c npm`，直接 subprocess 调 `.CMD` 报 `WinError 2`） |
| pnpm | `C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.CMD` | 存在 |
| docker | `C:\Program Files\Docker\Docker\resources\bin\docker.EXE` | 存在（**未验证 daemon 是否运行**） |
| nvidia-smi | `C:\windows\system32\nvidia-smi.EXE` | Driver 610.47 |
| curl | `C:\windows\system32\curl.EXE` | 存在 |
| winget | `...\Microsoft\WindowsApps\winget.EXE` | 存在（后续装软件可走） |
| nvcc | ❌ 不在 PATH | — |
| wget | ❌ | — |

**未装（常见路径 + `where` 双重确认均无）**：

- ❌ **ComfyUI**（`D:\ComfyUI` / `D:\comfyui` / `C:\ComfyUI` 均不存在；`D:\` 顶层 109 个条目按关键词 `comfy/ollama/whisper/stable/diffus/model/lmstudio/sd-/webui/flux/wan/hunyuan/minimax` 扫描，命中仅 `AIPPT`、`BaiduNetdiskDownload`、`aki-sd-webui`）
- ❌ **Ollama**（PATH 无；`D:\ollama`、`%LOCALAPPDATA%\Programs\Ollama`、`%USERPROFILE%\.ollama` 均不存在）
- ❌ **LM Studio**（`%LOCALAPPDATA%\Programs\LM Studio` 不存在；`%LOCALAPPDATA%\Programs` 下只有 `Trae CN / Trae-en / miHoYo / mycard / nodejs / star-rail-tools / Common`）
- ❌ **Whisper**（PATH 无，AKI python 与系统 python 均无 whisper 包）
- ⚠️ **已有替代**：**SD WebUI Aki v4.11.1 (cu128)** 位于 `D:\aki-sd-webui\sd-webui-aki-v4.11.1-cu128\sd-webui-aki-v4.11.1-cu128\`（含 `webui.py` / `models/` / `extensions/` / `.launcher`），可作为生图起点；但其 transformers/diffusers 版本旧。
- 另有 `D:\剪映`、`D:\音乐`、`D:\视频与音乐产出模块`（本仓）等顶层目录。

---

## 3. 网络可达性

### 3.1 代理环境变量

| 变量 | 值 |
|---|---|
| `HTTP_PROXY` / `HTTPS_PROXY` / `ALL_PROXY` | ❌ **未设置** |
| `NO_PROXY` | `*` |
| `GRPC_PROXY` | `http://127.0.0.1:7890` |
| `CHERRY_STUDIO_NODE_PROXY_RULES` | `http://127.0.0.1:7890` |
| `CHERRY_STUDIO_NODE_PROXY_BYPASS_RULES` | `*zhihu.com,*zhimg.com,*jd.com,100ime-iat-api.xfyun.cn,*360buyimg.com,localhost,*.local,127.*,10.*,172.16.*,...` |

**关键事实**：本机 **127.0.0.1:7890 有 Clash（PID 25548）在监听**，且所有域名 DNS 解析结果均为 **`198.18.0.x`（Clash TUN fake-IP 段）**——即**流量走系统级 TUN 透明代理**，因此未设 `HTTP_PROXY` 也能访问境外站点。子进程若带 `NO_PROXY=*` 也不影响 TUN（TUN 在网络层）。

### 3.2 连通性探测（Python socket + TLS + 原始 HTTP/1.1 GET，单次超时 6–8s，6 线程并发）

| 目标 | DNS 解析 | TCP | HTTP 状态 | 耗时(总) |
|---|---|---|---|---|
| `https://huggingface.co/` | 198.18.0.114 | 29 ms | **200 OK** | 340 ms |
| `https://huggingface.co/api/models?limit=1` | — | — | **200 OK** | 407 ms |
| `https://hf-mirror.com/` | 198.18.0.115 | 29 ms | **200 OK** | 749 ms |
| `https://hf-mirror.com/api/models?limit=1` | — | — | **308 Permanent Redirect** | 637 ms |
| `https://modelscope.cn/` | 198.18.0.117 | 29 ms | **200 OK** | 534 ms |
| `https://modelscope.cn/api/v1/models?PageSize=1` | — | — | 404（路径不存在，非网络问题） | 213 ms |
| `https://github.com/` | 198.18.0.112 | 29 ms | **200 OK** | 317 ms |
| `https://pypi.org/simple/` | 198.18.0.113 | 2 ms | **200 OK** | 299 ms |
| `https://pypi.tuna.tsinghua.edu.cn/simple/` | 198.18.0.116 | 28 ms | 403（UA 被拦） → 带浏览器 UA 重试 `/simple/pip/` **200 OK** | 338 / 237 ms |
| `https://mirrors.aliyun.com/pypi/simple/pip/` | — | — | **200 OK** | 77 ms |

⇒ **结论：HF 官方直连可用（经 Clash TUN），未借助 hf-mirror；GitHub / PyPI / 清华 / 阿里镜像 / ModelScope 全部可达。** 未做**实际权重文件下载**验证（只读约束 + 避免占带宽），大文件下载速率未测。

### 3.3 pip / conda 镜像配置

- `pip config list` → **空**（无 `pip.ini`：`C:\Users\jopsa\pip\pip.ini`、`...\AppData\Roaming\pip\pip.ini` 均不存在）⇒ pip 默认走官方 `pypi.org`（当前经 TUN 可达）。
- `.condarc` 存在，`conda config --show channels` → `channels: [defaults]`（无国内镜像）。

### 3.4 HF / ModelScope 缓存

| 路径 | 存在 | 大小 | 内容 |
|---|---|---|---|
| `C:\Users\jopsa\.cache\huggingface` | ✅ | **2.7 MB**（15 文件） | 子目录 `datasets/` `hub/` `xet/`；仅 `datasets--Idavidrein--gpqa`（gpqa_diamond.arrow 1.43MB）与 `datasets--cais--hle` 的 README/元数据；**无任何模型权重 blob** |
| `C:\Users\jopsa\.cache\modelscope` | ❌ 不存在 | — | — |
| `C:\Users\jopsa\.modelscope` | ❌ 不存在 | — | — |
| `HF_HOME` / `HUGGINGFACE_HUB_CACHE` 环境变量 | ❌ 未设置 | — | 默认缓存目录即 `~\.cache\huggingface`（在 **C 盘**，剩余仅 20.6 GB ⇒ **装大模型前必须改到 D 盘**） |
| `C:\Users\jopsa\.cache\torch` | ❌ 不存在 | — | — |
| `D:\huggingface` | ❌ 不存在 | — | — |
| `C:\Users\jopsa\AppData\Local\pip\cache` | ✅ 存在（未量测大小，节省时间） | — | — |

---

## 4. 磁盘分布

| 盘 | 总容量 | 已用 | 剩余 |
|---|---|---|---|
| `C:\` | 300.0 GB | 279.4 GB | **20.6 GB**（紧张） |
| `D:\` | 652.9 GB | 475.8 GB | **177.1 GB** |

- `%USERPROFILE%` = `C:\Users\jopsa` → **在 C 盘**；默认 HF 缓存也在 C 盘。
- ⇒ 模型权重（HF cache / ComfyUI models / venv）**必须落到 D 盘**（`HF_HOME=D:\...`）。

---

## 5. 端口占用快照（`netstat -ano` LISTENING，共 39 个端口）

**目标端口状态**：

| 端口 | 用途 | 状态 |
|---|---|---|
| **7860** | ComfyUI / SD WebUI (Gradio) | ✅ **空闲（未监听）** |
| **8188** | ComfyUI 默认 API | ✅ **空闲（未监听）** |
| 8000 / 8080 / 3000 / 5000 | 自建服务常用 | ✅ 空闲 |

**已占用（仅列非系统 ephemeral 的关键项）**：

| 端口 | 地址 | PID | 推测 |
|---|---|---|---|
| 7890 | 127.0.0.1 | 25548 | **Clash 混合代理口** |
| 7874 | 127.0.0.1 | 25548 | Clash 辅助 |
| 12372 | 198.18.0.1 | 25548 | Clash TUN |
| 1027 / 1030 | 0.0.0.0 | 1608 / 7144 | — |
| 2911 | 127.0.0.1 | 1224 | — |
| 3217 / 3652 / 3670 / 12329 / 12330 | 127.0.0.1 | 29308 | — |
| 5040 | 0.0.0.0 | 10436 | — |
| 8770 / 8779 | 127.0.0.1 | 41264 / 16464 | — |
| 10709 / 12261 / 23336 | 127.0.0.1 | 26208 | Eureka Prokaryon/dev（23336） |
| 12269 | 127.0.0.1 | 40912 | — |
| 13508 | 127.0.0.1 | 4 | — |
| 14013 / 14016 / 14019 / 14022 / 14023 | 127.0.0.1 | 26324 | Weixin |
| 14334 / 23333 | 127.0.0.1 | 30780 | Eureka 桥 (23333) |
| 21118 | 0.0.0.0 | 7424 | — |
| 38227 / 38230 | 0.0.0.0 | 28940 | — |
| 47890 | 127.0.0.1 | 5696 | — |
| 135/139/445/5357/49664-49668 | 系统 | — | Windows 系统服务 |

（另有若干 `4966x` SMB/RPC 端口属于系统；完整快照可由 `netstat -ano | findstr LISTENING` 复现。）

---

## 6. GPU 附加信息

| 项 | 值 | 来源 |
|---|---|---|
| 型号 | **NVIDIA GeForce RTX 4070** | `nvidia-smi --query-gpu` |
| 显存 总/已用/空闲 | **12282 / 1259 / 10752 MiB** | 同上 |
| 驱动 / CUDA UMD | **610.47 / CUDA UMD 13.3** | `nvidia-smi` 头 |
| 计算能力 | **8.9（Ada Lovelace）** | `compute_cap`；torch `get_device_capability` = (8, 9) |
| 温度 / 功耗 / 利用率 | 43 °C / 7.19 W / 41 %（探测瞬间） | 同上 |
| 当前占用 GPU 的进程 | 主要为桌面/浏览器/终端/Electron（Chrome、Weixin、Trae CN、WindowsTerminal、NVIDIA Overlay 等，显存多为 `N/A` 不足权限）；**无 Python/推理服务占卡** | `--query-compute-apps` |
| torch 可用性 | `torch.cuda.is_available() = True`，device_count = 1（仅 AKI python 的 torch 2.7.0+cu128） | torch 实跑 |
| **bf16** | ✅ `torch.cuda.is_bf16_supported() = True` | torch 实跑 |
| **fp8** | ✅ `torch.float8_e4m3fn` 存在（torch 2.7 + Ada sm89 支持 fp8 计算；xformers 0.0.30 也在） | torch 实跑 |
| CUDA toolkit (`nvcc`) | ❌ 未装 / 不在 PATH（但 wheel 自带 CUDA 12.8 runtime，够用） | `where nvcc` |
| 内存 | 总 **27.7 GB**，**当前可用 17.3 GB**（load 37%） | `GlobalMemoryStatusEx` |

> 与题给背景的差异：题给「内存 28GB / 可用约 13GB」；本次实测 **27.7 GB / 可用 17.3 GB**（瞬时值，随桌面负载波动）。

---

## 7. 对三个自建模块的环境含义（事实推断，非决策）

1. **生图**：已有 A1111 系 SD WebUI（torch 2.7.0+cu128 / diffusers 0.31.0），但**不是 ComfyUI**，且其 env 版本偏旧、且是 A1111 自带 python（改它风险高）。新建独立 venv（建议放 D 盘、复用或新建 torch cu128）更干净；7860/8188 目前空闲。
2. **视频 / 音乐**：**无任何已装视频/音频生成栈**（无 ComfyUI、无 whisper、无 torch 的主 base；conda `video` 只有 manim 工具链）。需要从零建环境 + 下权重（D 盘 177 GB）。
3. **网络**：HF 官方直连 OK（经 Clash TUN，fake-IP 198.18.0.x），hf-mirror / ModelScope / GitHub / PyPI / 清华 / 阿里镜像均 200；**pip 无镜像配置**；**HF 缓存指向 C 盘（仅剩 20.6 GB）→ 开工前先设 `HF_HOME` / `HF_HUB_CACHE` 到 D 盘**。
4. **ffmpeg 9.0.2 full / git 2.52 / node 24 / docker / winget** 就绪，音视频后处理与仓库拉取无阻碍。
5. **权限/风险备注**：下载权重是写操作（未做）；大文件速率/断点续传未测；Docker daemon 未验活；Clash 关闭则境外直连可能退化（届时可用 hf-mirror / ModelScope）。

---

## 8. 本次未覆盖 / 待确认项

- 实际权重下载吞吐（HF 直连 vs hf-mirror vs ModelScope 的 MB/s）——未测，需另批（写操作）。
- `docker info` 是否 daemon 就绪——未验。
- `pip cache` 目录大小——未量测。
- ComfyUI 是否在 E/F 盘（本机仅 C/D 两盘，已穷举顶层）——已排除。
- 视频/音乐目标模型（MiniMaxH3 / MiniMax Music3）的本地可跑性与显存需求，需在后续调研档中结合 12GB 显存评估。

---

## 附：本次探测所用命令（可复现，均 <=30s 超时）

```text
python: sys.version / shutil.which(<20 个工具名>) / os.environ 代理变量
os.listdir / os.path.exists 遍历候选路径；shutil.disk_usage('C:\\','D:\\')
subprocess: pip list --format=freeze | pip --version | git --version | ffmpeg -version
             node --version | cmd /c npm --version | conda env list | nvidia-smi
subprocess: [conda video python.exe] -c "importlib.util.find_spec('torch') + importlib.metadata"
subprocess: [aki python.exe] -c "import torch; torch.cuda.is_available(); get_device_capability; is_bf16_supported; float8_e4m3fn + importlib.metadata 包筛"
subprocess: netstat -ano 正则筛 LISTENING
socket+ssl 并发 6 线程：6 主机 TLS 握手 + 原始 GET 状态码/耗时；二次 GET：tuna/aliyun/HF API/hf-mirror API/modelscope API
ctypes GlobalMemoryStatusEx：物理内存总量/可用
```

> 本文件为**只读探测事实清单**，不含安装/部署决策；后续任何写操作（建 venv、下权重、启服务）须另行授权。
