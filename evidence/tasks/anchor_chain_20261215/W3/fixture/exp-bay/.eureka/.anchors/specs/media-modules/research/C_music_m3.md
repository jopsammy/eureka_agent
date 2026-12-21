# C_music_m3 — MiniMax Music 3 核实 + 12GB 本机可行性调研

> **调研日期**：2026-12-10（当前日期按 2026-12 计）
> **调研方式**：websearch ×8（中英文混合）+ webfetch 官方页
> **目标机器**：Windows / RTX 4070 12GB VRAM / 系统内存 28GB / D 盘剩余 ~177GB
> **写入边界**：本文件是唯一写入物（未改其它文件）
> **证据等级标注**：
> - `[官方]` 官方博客 / 官方 README / 官方文档 / 许可证原文
> - `[官方-第三方库]` HF diffusers 官方文档、ComfyUI 官方文档（权威但非 MiniMax 自述）
> - `[社区实测]` 第三方开发者实测/打包说明（非官方基准）
> - `[推断]` 本调研基于上述数据的推算，未实测
> - `[不确定]` 来源互相冲突或仅有单一低可信度来源
> **信息时效**：已覆盖至 2026-12（文档核验日期见各条；ComfyUI 文档最后更新 2026-11/12；平台文档 2026-12-03/12-10；社区对比文 2026-11-04）

---

## 一、结论速览（TL;DR）

| 问题 | 结论 | 等级 |
|---|---|---|
| 「MiniMax Music 3」是什么 | **真实存在**：MiniMax 于 **2026-08-13** 发布的新一代**开放权重**音乐生成模型（官方名 `MiniMax-Music3` / 宣称 "MiniMax Music 3.0"），一次生成完成作曲+编曲+演唱，最长约 **5 分钟**，**32 kHz / 16-bit 立体声 WAV** | `[官方]` |
| 是否已发布/开放权重 | ✅ 已发布，**开放权重**（HF `MiniMaxAI/MiniMax-Music3`；GitHub `MiniMax-AI/MiniMax-Music3`），源码+权重同日发布 | `[官方]` |
| 参数量 / 仓库体量 | ~**11B**（8B Global LLM + 0.6B Local LLM + 2.4B Flow-Matching + 123M Flow-VAE）；上游 HF 仓库 **~57.4 GB**（含多精度/训练件） | `[官方]` + `[社区实测]` |
| 许可证 / 商用 | **MiniMax-Music3 Community License**：可商用，但商用 UI 必须显著展示 "MiniMax-Music3"；年收入 > 2000 万美元需另行书面授权；附 Acceptable Use Policy | `[官方]`（许可证原文） |
| 本机 12GB 能否跑 | **「能跑，但边缘且慢」**：需 INT8 DiT + pruned INT8 文本编码器 + tiled decode + CPU/逐层卸载；社区在 RTX 4070 Ti 12GB 上实测 INT8 套件 120s 生成占用 **~10–11 GB VRAM**；但**系统内存 28GB 低于社区建议的 ≥32GB 门槛**（`[推断]` 易换页/崩），且 12GB + 卸载下生成耗时长达「分钟到数十分钟」量级（`[推断]`） | `[社区实测]` + `[推断]` |
| 官方对消费级的态度 | 官方自托管文档明确写「**这是面向服务器的自托管部署，不是消费级设备本地运行指南**」；硬件基线只给 **1×H200 参考样例** 与双 GPU 阶段放置；**未公开** Music 3 的峰值显存/最低显存/主机内存/生成耗时 | `[官方]` |
| 替代基座建议 | **首选 ACE-Step 1.5（2B turbo 主力 / XL 4B 升级）**：MIT、10s–10min、50+ 语言、12GB 友好、RTX 4070 12GB 实测 2 分钟歌 ~30s；**质量口碑最高是 YuE2-3B** 但 CC BY-NC（不可免费商用）且 12GB 边缘；人声+商用宽松可看 HeartMuLa-3B（Apache 2.0）；纯器乐 BGM 看 Stable Audio 3 | 见 §五 |

**一句话**：MiniMax Music 3 是真的、开源的、可商用的（带署名+营收门槛），但它是 **11B 级「服务端模型」**；12GB 4070 属于官方不支持、社区靠量化+卸载硬跑的档位，**不建议作为本机主力基座**，建议以 **ACE-Step 1.5** 为基座、MiniMax Music 3 作为「可选高质量长歌支线」。

---

## 二、MiniMax Music 3 身份与状态（核实结果）

### 2.1 基本信息

| 项 | 事实 | 证据 |
|---|---|---|
| 官方名称 | `MiniMax-Music3`（博客称 "MiniMax Music 3.0"；不是 Music 2.5 的小版本，是**新一代**） | `[官方]` 博客 + HF/GitHub 仓库名 |
| 发布时间 | **2026-08-13**（官方博客发布时间戳 2026-08-12T16:00Z = 北京时间 8/13） | `[官方]` minimax.cn / minimax.io 博客 |
| 发布形态 | **开放权重（Open Weights）**，权重 + 推理代码 + 提示词工具同日发布；ComfyUI 当日原生支持（v0.33.1） | `[官方]` 博客；`[社区]` freakyjolly 2026-11-04 |
| 权重地址 | HF：`https://huggingface.co/MiniMaxAI/MiniMax-Music3`（固定 revision `fbdf52fbaaca799592917417eb05f1899f1255ec`） | `[官方]` 平台文档 |
| 代码地址 | GitHub：`https://github.com/MiniMax-AI/MiniMax-Music3`（最后提交 2026-10-26） | `[官方]` |
| HF Space 演示 | `https://huggingface.co/spaces/MiniMaxAI/MiniMax-Music3`（modular diffusers pipeline + AoTI） | `[官方]` |
| ModelScope | **不确定**：MiniMax 平台文档（核验日期 2026-08-26）称「截至文档核验日期，Music 3 模型卡没有链接 MiniMax 官方 ModelScope 镜像」；但有第三方文档称「HF 与 ModelScope 双源发布（模型库 MiniMax-Music3）」。**Comfy-Org 的 ComfyUI 重打包**确有 ModelScope 镜像（`modelscope.cn/models/Comfy-Org/MiniMax-Music3`） | `[官方]` vs `[社区]` 冲突 → `[不确定]` |
| 仓库体量 | 上游 HF 仓库 **~57.4 GB**（含多精度/多组件；另需预留 Python 环境/元数据/临时文件） | `[官方]` 平台文档 |
| 参数量 | 组件：**8B Global LLM**（Qwen3 系初始化）+ **0.6B Local LLM** + **2.4B Flow-Matching** + **123M Flow-VAE**（≈11.1B）；社区打包标 "11B"（deAPI-ai 计 ≈**10.9B**：RVQ depth decoder 0.62B + DiT 2.46B + DAV 0.05B + 文本/AR 侧） | `[官方]` 博客/README；`[社区实测]` deAPI-ai model card |
| 许可证 | **MiniMax-Music3 Community License**（Last revised: August 6, 2026） | `[官方]` LICENSE 原文 |
| 商用条款 | ① 允许商用（使用/复制/修改/分发）；② **商用产品 UI 必须显著展示 "MiniMax-Music3"**；③ 你及关联方年收入合计 **超过 2000 万美元** 须联系 `api@minimax.io` 取得**事先书面授权**（邮件主题固定）；④ 向第三方提供生成服务须落实技术+组织层防滥用措施；⑤ 遵守 Exhibit A Acceptable Use Policy；⑥ 不得侵犯第三方知识产权 | `[官方]` LICENSE 原文（HF 镜像可读） |

### 2.2 技术架构（官方 README / 博客）

- **Hybrid-LM（层级自回归）**：Global LLM（8B）逐帧预测 **第 1 层 RVQ 语义码本**（16,384 项），建模长程结构与和声走向；Local LLM（0.6B）在帧内沿深度轴预测其余 **7 层声学码本**（各 1,024 项）。
- **Hidden-State Fusion → Flow Matching（2.4B）→ Flow-VAE（123M）**：推理时**不加载**离散 tokenizer 解码器，而是融合 Global/Local LLM 末若干层连续 hidden states 作为条件，经 Flow Matching 生成 Flow-VAE 潜变量，再由 Flow-VAE 解码为 32 kHz 立体声波形。
- 训练侧 8 层 RVQ、分阶段训练（先语义码本，后联合）。
- **帧率**：25 帧/秒（`max_new_tokens=750` ≈ 30 s；`7,500` ≈ 5 min；SGLang-Omni 上限 `9,000` = 6 min 请求上限，但官方仅公开验证到 30 s 片段的参考音频）。
- **小冲突**：官方中文博客写 Global LLM「基于 **Qwen3.5-8B** 初始化」；GitHub README 与英文博客写「initialized from **Qwen3-8B**」。`[不确定]`（不影响本机可行性判断）。

### 2.3 支持能力（官方口径）

| 能力 | 结论 | 等级 |
|---|---|---|
| 完整歌曲（含人声演唱） | ✅ 歌词（`input`）+ 音乐描述（`instructions`）→ 一次生成含人声+伴奏的完整歌曲 | `[官方]` |
| 纯器乐 | ✅ 可（`[Instrumental]`/`[Solo]` 段落标签，或空歌词）——官方未单独强调，属于「生成控制非严格保证」 | `[官方]` + `[社区]` |
| 歌词与结构标签 | ✅ `[Intro]` `[Verse]` `[Pre-Chorus]` `[Chorus]` `[Post-Chorus]` `[Bridge]` `[Instrumental]` `[Solo]` `[Outro]`；**标签必须独占一行**（与歌词写同一行会被规范化静默删掉该行歌词） | `[官方]` 平台文档 |
| 风格控制 | ✅ **结构化 Caption 三段**：Global Metadata（流派/子流派/BPM/调式/情绪走向/听感场景/制作风格）、Vocal Details（人声性别/音色/唱法/和声/伴唱/人声效果）、Arrangement（主次乐器/分段演进/律动/贝斯/打击乐/织体/空间效果）；官方附 `music-caption-rewriter` skill 自动扩写 | `[官方]` GitHub README |
| 时长 | 原生 **最长约 5 分钟**（9000 帧硬上限 = 6 min；官方建议 ≤7500 帧） | `[官方]` |
| 采样率/格式 | **32 kHz、16-bit 立体声 WAV**（`channels=2, sample_rate=32000, sample_width_bytes=2`） | `[官方]` 平台文档 |
| 语言 | **中文 + 英文**（官方平台文档给出**中文歌词示例**；英文博客/README 为英文示例）。官方未列「支持语言清单」 | `[官方]` 示例；语言覆盖范围 `[不确定]` |
| 音色选择 / 克隆 | ❌ 当前协议不支持（`voice`、参考音频字段会被拒绝） | `[官方]` |
| 流式 | ❌ 不支持（`stream` 必须为 `false`） | `[官方]` |
| 文本提示长度 | 分词后 ≤ **5,000 token**（歌词+描述合计） | `[官方]` |
| 严格保证 | ❌ 精确 BPM/调性/乐器/歌词/结构是「生成控制」非符号级保证 | `[官方]` |
| 可复现性 | 同环境 + 同歌词/描述/seed/长度 → **字节级一致**（SGLang-Omni 声明；跨 revision/框架/硬件不保证） | `[官方]` |

### 2.4 服务形态变化（重要背景）

- **2026-08-20 起**：付费 API（Music Generation / Lyrics Generation）**不再向新用户开放**；免费音乐 API（Music-3.0-free / Music-2.6-free / music-cover-free）**下线**；官方指引转向 **MiniMax Audio 平台** 或 **HF 上的开源 MiniMax Music 3**。（`[官方]` platform.minimax.io models-intro；`[社区]` minimax-docs.pages.dev 2026-10-08）
- 含义：对本机自建而言，「官方在线 API 兜底」这条退路对**新用户已关闭**，要么自己部署开源权重，要么用 MiniMax Audio 平台，要么换开源基座。

---

## 三、本地推理路径与资源需求（全部路径汇总）

### 3.1 官方/权威推理路径

| 路径 | 说明 | 显存/资源 | 来源 |
|---|---|---|---|
| **① SGLang-Omni 0.1.3**（官方参考） | `sgl-omni serve --model-path ... --model-name MiniMaxAI/MiniMax-Music3`；HTTP `POST /v1/audio/speech`；固定 CUDA 13 运行时 + PyTorch 2.11.0 + SGLang 0.5.16；Python 3.10–3.12；**clean Linux 环境** | 官方硬件基线：**1×H200**（AR 与声学阶段同卡）或 **2×CUDA GPU**（AR 在 GPU0，DiT+解码在 GPU1）；**峰值显存/最低显存/主机内存/耗时/RTF 均「未公开」**；明确声明「非消费级本地运行指南」 | `[官方]` platform.minimaxi.com/docs/guides/local-deploy-music-3（核验 2026-08-26，页面更新 2026-12-03） |
| **② diffusers ModularPipeline** | `ModularPipeline.from_pretrained("MiniMaxAI/MiniMax-Music3")`；需 diffusers ≥ PR #14456 | **bf16 全流程 ~23 GB VRAM**；开**自动 CPU 卸载** ≈ **22 GB 空闲显存**；再对 **language_model 做 group-offload（`leaf_level` + `use_stream=True`）可塞进 8 GB**（官方注：更慢） | `[官方-第三方库]` diffusers docs `api/pipelines/minimax_music3.md`（2026-10-05）；`[官方]` HF model card "Low VRAM" 段 |
| **③ ComfyUI 原生节点** | ComfyUI **v0.33.1+**（v0.37.0 修复 CUDA graphs 下噪声输出）；模板库 `Audio > MiniMax Music 3 Text to Music`；节点 `MiniMaxMusic3TextEncode` + `EmptyMiniMaxMusic3LatentAudio`；参数 `max_duration`（默认 60/120，上限 ~300/360）、`seed`、`tiled_decode`（分块解 VAE，降显存，略有接缝风险） | 模型文件（Comfy-Org/MiniMax-Music-3 重打包）：`dit_fp16` **4.58 GB**（一说 4.91）/ `dit_int8_convrot` **2.33 GB**（一说 2.5）/ `text_encoder_pruned_int8_convrot` **8.57 GB**（一说 9.2）/ `dav` VAE **~217 MB**；合计约 **15.5–16 GB 下载** | `[官方]` ComfyUI docs `tutorials/audio/minimax/minimax-music-3`（更新 2026-11-12）；`[官方]` Comfy-Org 模板 JSON；`[社区]` promptif 2026-10-11 |

### 3.2 GGUF / 量化 / 社区打包

| 包 | 内容（体积） | 说明 | 来源 |
|---|---|---|---|
| `audio-cpp/MiniMax-Music3-GGUF`（audio.cpp） | 仓库 58.1 GB，含多档：LM `q4_0` 6.01 GB / `q4_k` 7.18 GB / `q8_0` 9.89 GB / `bf16` 17.2 GB；DiT(`transformer`) `q4_0`/`q4_k` 1.4 GB / `q8_0` 2.61 GB / `bf16` 9.73 GB；rvq_depth_decoder `q4_k` 0.41 GB / `q8_0` 0.71 GB / `bf16` 1.29 GB；vocoder 217 MB；condition_encoder 101 MB | GGUF 打包（约 2026-08-28 提交，10 次提交），面向 `audio.cpp` 推理 | `[社区实测]` HF `audio-cpp/MiniMax-Music3-GGUF` |
| `Abiray/MiniMax-Music3-GGUF`（ComfyUI-GGUF 用 DiT） | DiT：`Q8_0` 2.70 GB / `Q5_K_M` 1.79 GB / `Q4_K_M` 1.49 GB | 放 `models/diffusion_models/`，配官方 text encoder + VAE；面向 8–12 GB 卡 | `[社区]` freakyjolly 2026-11-04 |
| `TeamAudiyo/Minimax-Music3-GGUF`（`audiyo` 库） | DiT `q4_k_m` 1.49 GB（另有 q3_k_m/q5_k_m/q6_k/q8_0/f16）；**sequential offloading 下峰值 VRAM < 4.5 GB**；官方 bf16 全量 ~20.6 GB（sequential）/ LLM 8-bit 时 ~10.3 GB | Python 库 `audiyo`（兼支持 Stable Audio Open 与 LoRA 微调），`memory_mode` 预设 | `[社区实测]` PyPI `audiyo 0.3.2`（2026-09-10） |
| `deAPI-ai/minimax-music3-11b-int8`（ComfyUI 布局单包） | ~**11.9 GB**（vs 上游 ~57 GB）：text encoder pruned INT8+ConvRot **9.2 GB** + DiT INT8+ConvRot **2.5 GB** + DAV **217 MB**；tokenizer 内嵌 | 声称：分阶段经 pinned host memory 换入换出，≤3 分钟歌曲峰值 **~8–10 GiB VRAM**；**主机需 ≥32 GB 系统内存**；声称输出 44.1 kHz 立体声（**与官方 32 kHz 冲突**，疑为后处理/重采样，`[不确定]`） | `[社区]` HF model card（2026-09-22） |
| `jayPark777/MiniMax-Music-3-3Trit-MLQT`（3-trit 三值量化 + 0-SKIP） | 总权重 **4.43 GB**（DiT 0.67 GB + TE/AR 3.56 GB + VAE 0.20 GB），配自研 ComfyUI 节点 `ComfyUI-MiniMaxMusic3-MLQT` | **RTX 3060 12GB + 低显存卸载**：60 s 歌 = AR ≈**27 分 48 秒** + DiT 25 步 ≈2 分 30 秒 + VAE 解码（2026-08-26 实测） | `[社区实测]` HF model card |
| `AEmotionStudio/minimax-music-3-models`（MAESTRO 镜像） | diffusers 布局子集：`shared/`+`quality/` = **22.0 GB**（DiT 由 fp32 9.7 GB 转 bf16；LM 四片 bf16）；house int8 W8A8 因「长自回归崩坏」**未发布** | 提到「在 12 GB 卡上配合 shared offload planner 放置语言模型」 | `[社区实测]` HF mirror README（2026-09-06） |
| `mlx-community/MiniMax-Music3-bf16` | Apple MLX 版 bf16 | 仅记录，Windows/CUDA 不适用 | `[社区]` HF commit（2026-08-15） |

### 3.3 依赖的编码器/解码器显存占用（小结）

| 组件 | 作用 | 体积（bf16/fp 原版） | 量化后 | 备注 |
|---|---|---|---|---|
| Global LLM（8B，Qwen3 系） | 音频语义 token 逐帧自回归（**最慢最重的一步**） | ~16–17 GB（bf16）；GGUF q4_k 7.18 GB | INT8 pruned ≈**8.57–9.2 GB**（与 RVQ depth decoder 同包） | ComfyUI 里叫 "text encoder"，但**不是 CLIP 类编码器**，是**自回归作曲规划器**——mid-range GPU 上它比扩散步骤更慢（comfy.icu 节点说明） |
| Local LLM（0.6B）+ RVQ depth decoder | 帧内 7 层声学码本 | ~1.2 GB（bf16） | 0.41–0.71 GB（q4/q8） | 通常与 Global LLM 打包为一个 "text encoder" 文件 |
| Flow-Matching DiT（2.4B） | 渲染声学 latent | 9.7 GB（fp32）/ 4.58–4.91 GB（fp16） | 2.33–2.5 GB（INT8+ConvRot）；GGUF Q4_K_M 1.49 GB | ComfyUI 的 `diffusion_models` |
| Flow-VAE / DAV decoder（123M/50M） | latent → 32 kHz 波形 | ~217 MB（fp32） | 0.20 GB | 长歌解码时显存峰值高 → `tiled_decode` |
| （无独立 T5/CLAP 文本编码器） | — | — | — | ⚠️ 与 ACE-Step/YuE 不同，Music 3 **没有独立 T5/CLAP**；"text encoder" 实际是 8B AR 规划器 |

---

## 四、12GB RTX 4070 可行性估算（本机：12GB VRAM + 28GB RAM + ~177GB D 盘）

### 4.1 显存：**技术上可行（边缘），但官方不背书**

| 档位 | 需要的显存 | 12GB 4070 适配性 | 等级 |
|---|---|---|---|
| bf16 全流程（diffusers） | ~23 GB | ❌ | `[官方-第三方库]` |
| 自动 CPU 卸载 | ~22 GB 空闲 | ❌ | `[官方-第三方库]` |
| group-offload `language_model`（leaf_level + stream） | 可塞进 **8 GB**（更慢） | ⚠️ 可行但极慢 | `[官方]` model card |
| ComfyUI + INT8 DiT + pruned INT8 TE + `tiled_decode` | 社区实测：**RTX 4070 Ti 12GB 上 120 s 生成 ~10–11 GB VRAM**（INT8 套件约 11 GB 磁盘） | ✅/⚠️ 边缘可行（12GB 卡扣除 Windows 桌面占用后可用 ~11GB，几乎顶格） | `[社区实测]` airadio PyPI（0.2.0 / 0.3.2，2026-08-21） |
| GGUF DiT Q4_K_M + 官方 TE + VAE（ComfyUI-GGUF） | 「8–10 GB 可用」（社区口径）；`audiyo` 报 sequential offload 峰值 <4.5 GB | ⚠️ 可行（慢） | `[社区]` freakyjolly；`[社区实测]` audiyo |
| 3-trit MLQT + offload | 4.43 GB 权重 | ⚠️ 可行（极慢：3060 12GB 60s 歌 ~30 min） | `[社区实测]` |

**关键风险——系统内存 28GB 偏紧**：
- `deAPI-ai` INT8 单包模型卡：**主机需 ≥32 GB 系统内存**（`[社区实测]`）。
- freakyjolly（2026-11-04）：「卸载 4B DiT 或 MiniMax 的 8B 规划器，**至少 32 GB 系统内存，64 GB 更舒服**；ComfyUI 在加载歌曲模型时掉到 "Reconnecting" 基本都是 RAM 耗尽」（`[社区]`）。
- 本机 28GB 低于该门槛 → `[推断]` 卸载/换页更频繁、OOM 风险升高（尤其 ComfyUI + 浏览器 + 系统常驻占用之后）。

**盘**：上游 57.4 GB 直接下载太重；要落 12GB 级别。

### 4.2 单首生成耗时量级

| 环境 | 时长/耗时 | 等级 |
|---|---|---|
| RTX 4090 24GB，fp16 DiT + pruned INT8 TE，目标 100 s | 15 次迭代：首次 **182.9 s**（含从 USB 外置盘冷加载）、模型驻留后 **52.2 s**；峰值 VRAM **20.4 GB → 16.9 GB** | `[社区实测]` promptif（2026-10-11） |
| 24GB 全精度（中文博客口径） | 60 s 歌 ≈ **20 s**；4–5 min 歌 ≈ **1–2 min** | `[社区]` aibang.help（2026-08-20） |
| RTX 3060 12GB + 3-trit MLQT + 低显存卸载 | **60 s 歌 ≈ 30 分钟**（AR 27:48 + DiT 2:30 + VAE） | `[社区实测]` jayPark777（2026-08-26） |
| RTX 4070 12GB（INT8 + 卸载） | **未找到公开实测耗时**；按 3060→4070 的带宽/算力比（~1.4–1.7×）推算：60 s 歌约 **10–20 分钟**；3 min 歌可能 **30–60 分钟+**（且随 `max_duration` 线性上升） | `[推断]` |
| ComfyUI 官方提示 | `max_duration` 越长越吃时间与显存；`tiled_decode` 略慢；INT8 text encoder 那一步在中等 GPU 上可能**比扩散步更慢**，"看着像卡住"是正常 | `[官方]` ComfyUI docs + comfy.icu 节点说明 |

> 结论：在 12GB 4070 上，MiniMax Music 3 适合「**短歌（30–60 s）+ 低并发 + 离线批量跑**」；不适合交互式迭代。想跑 3–5 分钟完整歌 → 强烈建议 16GB+（更稳 24GB）与 32GB+ 系统内存。

### 4.3 其他官方限制（与硬件无关，但影响模块设计）

- 官方 README `Limitations`：**推理需要两张 CUDA GPU**（指 SGLang-Omni 参考路径）；**只支持非流式**；文本 ≤5,000 token；音频 ≤9,000 帧；段落标签/描述是生成控制非严格保证。
- 官方硬件基线只有 1×H200 单卡参考与双卡阶段放置；**官方从未公布 Music 3 的最低显存/耗时/RTF**，并明说「单 GPU 命令不代表任意 CUDA GPU 都具备足够显存」。
- 平台文档强调：**社区量化/转换权重和其他推理框架不在官方验证范围**（除非模型页明确列出）。

---

## 五、开源替代候选（能在 12GB 4070 本机跑，2025–2026 最新优先）

> 选取口径：**能出人声+歌词的完整歌曲** 为主（与基座语义对齐），并补 2 个纯器乐/BGM 备选。所有数据均标等级；「VRAM」列区分官方口径与社区实测。

### 5.1 候选总表

| 模型 | 发布 | 参数 | 显存需求（含量化） | 人声+歌词 | 时长上限 | 采样率 | 质量口碑 | 社区生态 | 许可证 | 推理耗时 | 12GB 4070 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **ACE-Step 1.5 (2B)** | 2026-01-28 | 2B DiT + 0.6B/1.7B/4B LM（可关） | 官方：**<4GB VRAM 可跑**（关 LM）；≤6GB 用 2B turbo 无 LM；6–8GB 加 0.6B LM；8–16GB 用 2B turbo/sft + 0.6B/1.7B LM | ✅（50+ 语言，含中英） | **10 s–10 min（600 s）** | — | 自评「Suno v4.5 与 v5 之间」`[VENDOR]` | **ComfyUI 原生**（AIO 格式 + 拆分格式）；官方 Gradio/API；LoRA（8 首歌、3090 12GB 1 小时） | **MIT**（模型+产物可商用；称训练数据已授权/免版税/合成） | 官方：A100 全曲 <2 s、3090 <10 s；**RTX 4070 12GB 实测 2 分钟歌 ≈30 s**（週刊アスキー 2026-02-19） | ✅ **首选** |
| **ACE-Step 1.5 XL (4B DiT)** | 2026-04-02 | 4B DiT | 官方：**≥12GB（offload + 量化）**，≥20GB 不 offload；16GB offload；12GB = offload+INT8 | ✅ | 10 min | — | 更好人声与混音（社区） | 同上，ComfyUI 原生 | **MIT** | 8 步 turbo（xl-turbo） | ✅ 边缘可行（offload+INT8） |
| **YuE2-3B**（M-A-P） | 2026-09-11~15 | ~3B（官方架构 ~3.58B） | 官方：**24GB BF16 NVIDIA GPU + 24GB 系统内存**（不量化）；官方 4090 实测 **峰值 11.18 GiB**（最大上下文 14.08 GiB）；Comfy-Org **INT8 ckpt 3.96 GB** → 12–16GB 卡「可行」`[推断]`；社区节点：12GB「very tight，短歌+offload 可能，预期 OOM」；另一节点称分阶段 offload **~4.4 GiB** | ✅（官方英/中，实测可扩展至法/葡/德等） | 官方 demo 3.6 min；ComfyUI 允许 **900 s** | **48 kHz** 立体声 | **WildSongBench best-of-8 6.9632 vs Suno v5 6.8721**（作者自测 `[VENDOR]`）；独立测试称编曲有说服力但人声略合成感 | **ComfyUI 原生 v0.36.0+**（v0.38.0 加速 AR 阶段）；GitHub 12.6k★ 活跃；可编辑 ABC 乐谱（独有） | **CC BY-NC 4.0**（+ 个人创作者可变现的额外许可；**公司商用需谈授权**）；代码 Apache-2.0 | 官方：4090 3.6 min 歌 **71 s**（AR/合成合计 71.04 s / 音频 214.85 s）；4060Ti 16GB 实测 90 s 歌 49 s（社区） | ⚠️ 边缘（INT8 3.96GB 可试 / 短歌） |
| **HeartMuLa-oss-3B** | 2026-01~02（MuLaCover 2026-09-16） | 3B + HeartCodec | 官方**未给 VRAM**（建议 `--lazy_load true` 单卡；双卡可拆 `--mula_device`/`--codec_device`）`[推断]` 12–16GB | ✅（号称几乎全语言） | 「数分钟」`[不确定]` | **48 kHz** 立体声 | 「内部 7B 版可比 Suno，只公开 3B」`[VENDOR]` | 社区 ComfyUI 节点（`benjiyaya/HeartMuLa_ComfyUI`）；无官方节点 | **Apache 2.0**（2026-01 起，模型+代码） | 未公开 | ⚠️ 待实测（`[推断]` 12–16GB 可用） |
| **DiffRhythm 2**（ASLP Lab，西工大） | 2025-10-30 | 未公开（ONNX int8 DiT 1.08 GB / int4 0.69 GB + decoder 0.13–0.26 GB） | 社区：~16GB VRAM 推理（freeapihub `[社区]`）；ONNX int8/int4 + CUDA RTF 0.95/0.66（消费卡可跑） | ✅（中英） | 完整歌曲（block flow matching） | **24 kHz**（BigVGAN 类解码） | 速度+宽松许可强，质量**落后 ACE-Step 1.5 XL**（社区） | 社区 ComfyUI 节点（`DiffRhythm2Node`）；ONNX（CPU/CUDA/DirectML） | **权重/代码 Apache-2.0**，但 ⚠️ VAE 微调自 Stable Audio Open → **Stability AI Community License**；风格编码器 MuQ-MuLan → **CC-BY-NC-4.0**（商用需另找风格 embedding 来源） | ONNX int8 CUDA RTF 0.95（≈实时）；int4 0.66 | ✅ 可行（许可有坑） |
| **DiffRhythm v1.2** | 2025-05-09 | — | **base 最低 8GB**（需 `--chunked`；关 chunked 更高） | ✅ | v1.2-base **1m35s** / v1.2-full **4m45s** | — | v1.2 大幅缓解重复/漏词，质量显著提升（官方） | GitHub 较活跃 | 代码+DiT Apache-2.0；VAE 同上 Stability 许可 | 官方称「Blazingly fast」 | ✅ 可行（许可有坑） |
| **Stable Audio 3 (Small 433M / Medium 1.4B)** | 2026 | 433M / 1.4B | **峰值 2.4 GB / 6.5 GB**（社区整理表） | ❌ 纯器乐（BGM/音效） | 120 s / 380 s | 44.1 kHz 立体声 | 纯器乐「成品感」最佳（社区推荐）；称训练数据全授权 | ComfyUI 原生模板 `audio_stable_audio_3_medium` | **Stability AI Community License**（年收入 <$100 万可商用，超则需 Enterprise） | 快（交互级） | ✅（但非歌曲/无人声） |
| **Stable Audio Open 1.0** | 2024-06 | 1.1B | ~12 GB fp16（社区 approx）；ComfyUI ckpt 4.52 GB | ❌ 纯器乐 | 47 s | 44.1 kHz 立体声 | 2024 时代质量，已落后 Stable Audio 3 | ComfyUI 原生模板 | Stability AI Community License（<$1M 商用） | — | ✅ 边缘（旧） |
| **MusicGen (small/medium/large)** | 2023 | 300M / 1.5B / 3.3B | `[推断]` small ~4GB / medium ~8GB / large ~12–16GB | ❌ | **30 s**（训练窗口） | 32 kHz **mono** | 2023 年强，>30 s 结构崩 | 无原生节点（社区节点 11★） | 代码 MIT，**权重 CC BY-NC 4.0**（不可商用） | — | ⚠️ 可跑但过时/不可商用 |
| **TangoFlux** | 2025 | 515M | 24GB 内宽裕；无原生节点 | ❌ | **30 s** | 44.1 kHz 立体声 | 「最快的 44.1kHz 生成器之一」 | 无原生节点（sidecar） | **仅研究**（Stability Community + WavCaps 学术条款；商用需单独授权） | A40 上 30 s ≈3 s | ⚠️ 可跑但许可/时长受限 |
| **LeVo 2（腾讯 SongGeneration v2）** | v2-large 2026-03 | ~4B | 10 / 22 / 28 GB 三档 | ✅ | 完整歌曲 | — | 人声强（社区） | 社区节点 | **非商用**（学术/研究/教育） | — | ⚠️ 10GB 档可试；不可商用 |
| **SongGen** | 2025 | — | 本轮未核实 | （据称需参考音频） | — | — | — | — | — | — | `[不确定]` 本轮未覆盖 |

### 5.2 候选横向结论

1. **ACE-Step 1.5 是 12GB 4070 上唯一「官方明确支持 + 许可最宽松（MIT） + 速度最快 + 原生 ComfyUI」的完整歌曲模型**；2B turbo 是稳妥主力，XL(4B) 是质量升级（需 offload+INT8，刚好卡在 12GB 线上）。
2. **质量口碑第一梯队是 YuE2-3B 与 MiniMax Music 3**（两者都被拿来对标 Suno v5）；YuE2 的硬伤是 **CC BY-NC（不可免费商用）** 与 **官方 24GB 要求**；MiniMax Music 3 的硬伤是 **11B 体量 + 无官方消费级路径 + 需 32GB+ 内存**。
3. **商用宽松且能出人声的还有 HeartMuLa-3B（Apache 2.0，48kHz）** 与 **DiffRhythm 2 / v1.2（Apache 2.0，但 VAE/风格编码器有附加许可）**。
4. **纯器乐/BGM** 首选 Stable Audio 3（2.4–6.5GB 峰值，$1M 营收以下可商用，44.1kHz、120–380 s），但**无人声**，与「音乐生成模块」若需人声歌曲不同赛道。
5. MusicGen / TangoFlux 属遗留：时长 30 s、许可阻塞（NC/研究），不建议纳入基座候选。

---

## 六、给「音乐生成模块」的建议（本机 12GB 约束下）

| 方案 | 配置 | 预期 | 说明 |
|---|---|---|---|
| **基座（推荐）** | **ACE-Step 1.5 2B turbo（+ 0.6B/1.7B LM）**，官方 Gradio 或 ComfyUI 原生 | 4–8GB VRAM、2 分钟歌 ~30s（4070 实测）、10s–10min、50+ 语言、MIT | 唯一无明显短板的 12GB 本机基座；XL 4B 作为可选质量档（offload+INT8，≥12GB） |
| **质量升级支线** | **YuE2-3B（Comfy-Org INT8 ckpt 3.96GB）** | 12GB 边缘、短歌可试；非商用许可 | 仅当「质量优先且非商用」时启用；商用需授权 |
| **MiniMax Music 3（按人类指定）** | ComfyUI + INT8 DiT(2.33GB) + pruned INT8 TE(8.57GB) + DAV(217MB) + `tiled_decode` + `max_duration` 30–60 s | ~10–11GB VRAM；`[推断]` 60 s 歌约 10–20 分钟；28GB 内存偏紧（社区建议 ≥32GB） | 可作为「高质量长歌可选支线」做限时冒烟；**不建议作为主力**；要跑 3–5 min 歌建议换 16–24GB GPU + 32GB+ RAM |
| **纯器乐 BGM** | Stable Audio 3 Small/Medium | 2.4/6.5GB 峰值、44.1kHz、120/380 s、<$1M 可商用 | 若模块需要「无歌词背景音乐」，叠加此项最省 |

**落到「音乐生成模块」的产品设计建议**（`[推断]`）：
- 基座抽象层应做成「可插拔 backend」（ACE-Step 1.5 / YuE2 / MiniMax Music 3 三选一），把**时长、采样率、许可、是否需署名**作为 backend 元数据暴露给上层；
- 若最终采用 MiniMax Music 3：UI 必须展示 "MiniMax-Music3"（License 强制）；年收入 >$20M 需书面授权；对外提供生成服务需落实防滥用措施；
- 12GB 档位的统一策略：**INT8/量化 + tiled/chunked 解码 + 时长上限 + 串行单任务 + 后台离线队列**（不要流式/并发）。

---

## 七、来源清单（URL + 日期 + 等级）

### 官方（MiniMax）
| # | 来源 | 日期 | 等级 |
|---|---|---|---|
| 1 | https://minimax.cn/blog/minimax-music-3-0-cn （中文发布博客，8/13 发布） | 2026-08-12T16:00Z | `[官方]` |
| 2 | https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model | 2026-08-12T16:00Z | `[官方]` |
| 3 | https://github.com/MiniMax-AI/MiniMax-Music3 （README：架构/限制/用法；最后提交 2026-10-26） | 访问 2026-12 | `[官方]` |
| 4 | https://huggingface.co/MiniMaxAI/MiniMax-Music3 （revision `fbdf52f…`；model card "Low VRAM" 段） | 2026-08-13 起 | `[官方]` |
| 5 | https://platform.minimaxi.com/docs/guides/local-deploy-music-3 （自托管部署：硬件基线/限制/请求协议；文档核验 2026-08-26，页面更新 2026-12-03） | 2026-12-03 | `[官方]` |
| 6 | https://platform.minimax.io/docs/guides/local-deploy-music-3 （英文版） | 2026-12-10 | `[官方]` |
| 7 | https://platform.minimax.io/docs/guides/models-intro （API 停服公告：8/20 起付费 API 不再对新用户开放，免费音乐 API 下线） | 2026-11-12 | `[官方]` |
| 8 | https://huggingface.co/scragnog/MiniMax-Music3-GGUF/blob/main/LICENSE （LICENSE 原文镜像：Community License 条款） | 2026-08-12 | `[官方]`（原文） |
| 9 | https://www.opensourceforu.com/2026/08/minimax-releases-minimax-music3/ （第三方报道，佐证许可） | 2026-08-17 | `[社区]` |

### 权威第三方库（diffusers / ComfyUI）
| # | 来源 | 日期 | 等级 |
|---|---|---|---|
| 10 | https://github.com/huggingface/diffusers/blob/main/docs/source/en/api/pipelines/minimax_music3.md （~23GB / 22GB / 8GB 显存阶梯） | 2026-10-05 | `[官方-第三方库]` |
| 11 | https://docs.comfy.org/tutorials/audio/minimax/minimax-music-3 （ComfyUI 原生教程：节点、max_duration、tiled_decode） | 2026-11-12 | `[官方-第三方库]` |
| 12 | https://raw.githubusercontent.com/Comfy-Org/workflow_templates/main/templates/audio_minimax_music_3.json （模板：文件体积 2.33/4.58/8.57/0.217 GB、ModelScope 镜像） | 访问 2026-12 | `[官方-第三方库]` |
| 13 | https://comfy.icu/node/MiniMaxMusic3TextEncode （节点说明：8B AR 规划器是慢重一步；max_duration 默认 120、硬上限 360） | 2026-08-16 | `[社区]` |

### 社区实测 / 量化包
| # | 来源 | 日期 | 等级 |
|---|---|---|---|
| 14 | https://pypi.org/project/airadio/0.2.0/ （RTX 4070 Ti 12GB 实测 INT8：120s 生成 ~10–11GB VRAM；8GB 紧/16GB 高质量） | 2026-08-21 | `[社区实测]` |
| 15 | https://pypi.org/project/airadio/0.3.2/ | 2026-08-21 | `[社区实测]` |
| 16 | https://huggingface.co/deAPI-ai/minimax-music3-11b-int8 （11.9GB 单包；≤3min 峰值 8–10GiB；主机 ≥32GB RAM；称 44.1kHz 与官方 32kHz 冲突） | 2026-09-22 | `[社区实测]` |
| 17 | https://huggingface.co/jayPark777/MiniMax-Music-3-3Trit-MLQT （RTX 3060 12GB 60s 歌 ≈30 min 实测） | 2026-08-26 | `[社区实测]` |
| 18 | https://huggingface.co/audio-cpp/MiniMax-Music3-GGUF （GGUF 各档体积：LM q4_k 7.18GB / DiT q4 1.4GB 等） | 2026-08-28 起 | `[社区实测]` |
| 19 | https://pypi.org/project/audiyo/0.3.2/ （TeamAudiyo GGUF DiT q4_k_m 1.49GB；sequential offload 峰值 <4.5GB；bf16 全量 ~20.6GB） | 2026-09-10 | `[社区实测]` |
| 20 | https://huggingface.co/AEmotionStudio/minimax-music-3-models （MAESTRO 镜像：shared+quality 22GB；int8 W8A8 因长自回归崩坏未发布；12GB 卡 offload planner） | 2026-09-06 | `[社区实测]` |
| 21 | https://promptif.fr/minimax-music-3-comfyui-licence-prix/ （RTX 4090：100s 目标，首次 182.9s / 驻留后 52.2s；峰值 20.4→16.9GB；ACE-Step 1.5 95s 音频 8s、13–14GB） | 2026-10-11 | `[社区实测]` |
| 22 | https://blog.gitcode.com/57f373ba36f7266fafa7924b2d83e04f.html 与 https://blog.gitcode.com/60f2db8264cbc8f28d46d2513be2852d.html （中文踩坑实录：24G 建议、INT8 DiT 2.33GB、tiled_decode、3–5 分钟歌可能十几分钟） | 2026-10-22 / 2026-10-08 | `[社区]` |
| 23 | https://aibang.help/reviews/minimax-music-3-review-2026/ （24G：60s 歌 ~20s，4–5min ~1–2min；满血约 22GB 起；Int8+逐层加载最低 8GB） | 2026-08-20 | `[社区]` |
| 24 | https://freakyjolly.com/best-local-text-to-song-ai-models/ （2026-11 横向对比：YuE2 / MiniMax Music 3 / ACE-Step 1.5 XL / HeartMuLa / LeVo 2 / DiffRhythm 2；许可与 VRAM；32GB RAM 建议） | 2026-11-04 | `[社区]` |
| 25 | https://github.com/ace-music/ace-step-1.5/blob/main/README.md （ACE-Step 1.5：<4GB VRAM、10s–10min、50+ 语言、XL ≥12GB offload） | 2026-05-17 访问 | `[官方]`（ACE-Step） |
| 26 | https://weekly.ascii.jp/elem/000/004/374/4374045/ （週刊アスキー：RTX 4070 12GB 2 分钟歌 ≈30 秒；MIT） | 2026-02-19 | `[社区实测]` |
| 27 | https://huggingface.co/t8star/YuE2-Comfy … 及 https://github.com/o-l-l-i/ComfyUI-Olm-YuE2 （YuE2 12GB「very tight」；16GB plausible） | 2026-09 | `[社区]` |
| 28 | https://github.com/pytraveler/YuE2-ComfyUI … （YuE2 分阶段 offload ~4.4 GiB / low_vram ~3.1 GiB） | 2026-09-17 | `[社区]` |
| 29 | https://huggingface.co/t8star/YuE2-Comfy/blob/main/YuE2-3B/README.md （官方数字：4090 3.6min 歌 71s、峰值 11.18GiB、最大上下文 14.08GiB、24GB GPU + 24GB RAM） | 2026-09-09 | `[官方]`（YuE2） |
| 30 | https://github.com/multimodal-art-projection/YuE … （YuE2 权重 CC BY-NC 4.0 + 个人创作者额外许可；公司需商业许可） | 2026-10-06 | `[官方]`（YuE2） |
| 31 | https://github.com/ASLP-lab/DiffRhythm （DiffRhythm：base 最低 8GB（`--chunked`）；v1.2 1m35s/4m45s；Apache 2.0） | 2025-11-26 | `[官方]`（ASLP） |
| 32 | https://huggingface.co/moonbox-dev/DiffRhythm2-ONNX （DiffRhythm2：ONNX int8/int4 体积；VAE Stability 许可 + 风格编码器 CC-BY-NC-4.0；RTF 0.95/0.66） | 2026-11-19 | `[社区实测]` |
| 33 | https://github.com/fengyungithub/dsh-short-video-studio/blob/main/docs/research/music-generation-models.md （Stable Audio 3 / SAO 1.0 / MusicGen / TangoFlux / MusicGen 许可与 VRAM 汇总） | 2026-10-23 | `[社区]` |

---

## 八、未闭合 / 不确定项（显式登记，不沉默）

1. **ModelScope 官方镜像**：官方平台文档（2026-08-26）说模型卡未链接官方 ModelScope 镜像；第三方说双源。`[不确定]` — 需实际访问 `modelscope.cn` 核实（本轮 webfetch 对 HF/MS 均 404，未能直读模型卡原文）。
2. **Global LLM 初始化基座**：官方中文博客 = Qwen3.5-8B，GitHub README/英文博客 = Qwen3-8B。`[不确定]` — 不影响本机可行性。
3. **deAPI-ai 单包声称 44.1 kHz 立体声** 与官方 32 kHz 冲突。`[不确定]` — 疑为后处理重采样或 model card 笔误。
4. **RTX 4070 12GB 上的真实生成耗时**：无公开实测；§4.2 的「10–20 分钟/60s 歌」为 `[推断]`（基于 RTX 3060 12GB 实测 × 算力比）。需要本机冒烟才能真正定档。
5. **28GB 系统内存在卸载场景下的实际表现**：社区建议 ≥32GB（deAPI / freakyjolly）；本机 28GB 是否必然 OOM 为 `[推断]`，需实测（可尝试 `audiyo` 的 memory_mode / 降低并发 / 关闭浏览器）。
6. **MiniMax Music 3 的中文歌词质量**：官方仅提供中文歌词**示例**，未给中文评测；中文效果口碑 `[不确定]`。
7. **SongGen / YuE v1 / LeVo 2 细节**：本轮未逐一核实官方 model card（仅从社区汇总表获得 LeVo 2 规模/显存档/许可）；标记 `[不确定]`，若要纳入候选需补一轮核实。
8. **Stable Audio 3 的发布日期与参数量**：来自社区汇总表（433M/1.4B、2.4/6.5GB、120/380 s），未直读官方 model card。`[社区]` 级。

---

## 九、检索记录（websearch ×8）

1. `MiniMax Music 3 released open weights` — 命中官方博客/HF/GitHub（中英文）
2. `"MiniMax Music" 开源 权重 huggingface 本地部署` — 命中平台文档/GGUF/社区包
3. `MiniMax Music 3 12GB VRAM ComfyUI int8 generation time RTX 4070` — 命中 airadio 12GB 实测、中文踩坑、promptif 4090 实测
4. `ACE-Step 1.5 VRAM 12GB lyrics song generation 2026` — 命中 ACE-Step 官方 README、週刊アスキー 4070 实测
5. `YuE2 3B music generation VRAM 12GB license ComfyUI September 2026` — 命中 YuE2 官方数据与社区 12GB 口径
6. `MiniMax-Music3 Community License terms commercial $20M attribution` — 命中 LICENSE 原文
7. `docs.comfy.org MiniMax Music 3 tutorial VRAM low vram tiled decode workflow` — 命中 ComfyUI 官方教程 + 模板 JSON（文件体积/ModelScope）
8. `DiffRhythm 2 VRAM song generation Apache license 2025 2026` + `MiniMaxAI MiniMax-Music3 model card 11B parameters diffusers low VRAM offload leaf_level` + `Stable Audio Open 1.1 MusicGen SongGen TangoFlux VRAM 12GB instrumental comparison 2026`（共 10 次检索；其中后三为补充轮）
