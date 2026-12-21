# G_music_m3_quant_tiers — MiniMax Music 3 量化档位全集 · ComfyUI 参数名 · 12GB+28GB 稳健档

> **调研日期**：2026-12-10（检索覆盖至 2026-12-06 页面；与前序 `C_music_m3.md` 同日，本文为其「量化/参数/稳健档」深化，不重复基础身份核实）
> **调研方式**：websearch ×9（中英日）+ webfetch ×2（ComfyUI PR #15570、vram16 实测页）；4 次抓取（模板 JSON / docs mdx / molbal README）被 provider 404，已用等价二手源补齐并在文中标注
> **目标机器**：Windows / RTX 4070 12GB（Ada sm89，支持 fp8 per-tensor；**不支持 NVFP4/MXFP4 硬件加速**）/ 系统内存 28GB / D 盘 177GB / 无 ComfyUI（将装）
> **写入边界**：仅本文件
> **证据等级**：`[官方]` MiniMax 官方 / ComfyUI 官方 PR·文档 / NVIDIA 文档 ｜ `[社区实测]` 第三方实测或打包说明（带设备与日期）｜ `[推断]` 本文基于上述数据的推算，未实测 ｜ `[不确定]` 源冲突或单一低可信源
> **体积口径**：多数社区源用十进制 GB（2.50 = 2.33 GiB；9.20 = 8.57 GiB；0.217 = 0.202 GiB）。C_music_m3 的「11.1GB」= GiB 口径，「11.9GB」= GB 口径，**是同一套文件**。

---

## 一、结论速览（TL;DR）

| 问题 | 结论 | 等级 |
|---|---|---|
| 12GB 4070 能跑吗 | **能，且比 C_music_m3 当时估计的快**：int8 套件在 12GB 卡上溢出仅 ~1–2GB（ComfyUI 动态显存按层换页），4070 估计 60s 歌 **1.5–2 分钟**、120s 歌 **3–4.5 分钟**（推自 ComfyUI PR #15570 的 3060 12GB 实测与 5070Ti 限显存实测） | `[社区实测]`+`[推断]` |
| 官方量化档全集 | ① safetensors INT8_ConvRot（DiT + pruned TE）② fp16/fp32 DiT + bf16/pruned bf16 TE（无量化）③ **GGUF**（ComfyUI 线：DiT Q4/Q6/Q8 + **TE pruned Q4_0 5.38GB**）④ **FP8 e4m3fn**（社区）⑤ **3-trit MLQT 4.43GB** ⑥ **deAPI int8 单包 11.9GB** ⑦ diffusers group/sequential offload ⑧ minimaxmusic.cpp 5 档（含 NVFP4/MXFP4，**仅 Blackwell 受益**）⑨ W4A8（试过未发布） | 见 §二 |
| 有没有更小的 TE | **有**：ComfyUI 可用 `minimax_music3_text_encoder_pruned_Q4_0.gguf` **5.38GB**（molbal，配 molbal/ComfyUI-GGUF）；audio-cpp 的 `q4_k 7.18GB` 是 **audio.cpp 五组件线，ComfyUI 不能直接用**；FP8 TE 8.48GB 无内存优势；bf16 TE 16.7GB 在 ≤16GB 卡上实测掉速 2.5×（不可取） | `[社区]`+`[社区实测]` |
| 能否用 GGUF TE 避免 CPU 卸载 | **原理上可以把常驻权重压到 ~6.8GB（TE Q4_0 5.38 + DiT Q4_0 1.39）完全驻留 12GB**；但 AR 逐 token dequant-on-the-fly 的耗时与 TE Q4_0 的咬字质量**均无公开实测**，且需 ComfyUI-GGUF 分支（molbal / ChrisColeTech）冒烟验证 → 只作 `safe` 回退档，不作默认 | `[不确定]` |
| 28GB 内存选哪档最稳 | **默认 `std`（int8 套件 + tiled_decode on + ≤120s）**，运行前关浏览器：int8 套件主机侧约 12GB 副本 + torch/CUDA ~2GB + Windows ~5GB ≈ 20–22GB < 28GB，`[推断]` 不换页。若同机还要开浏览器/跑别的模型 → 降 `safe`（GGUF Q4_0）或 std 限 60s。**任何档都不要用 bf16 TE** | `[推断]` |
| 有没有 fp8 / nvfp4 | **fp8**：有社区包（modulsx Turbo-FP8，4090 实测 190s 歌 895s→315s→全栈 245s，VRAM ~11–11.5GB）；4070 Ada 支持 `fp8_e4m3fn`（sm89，`torch._scaled_mm`），但质量/校准 WIP `[不确定]`。**NVFP4/MXFP4**：存在（scragnog，mm3/audio.cpp 线，非 ComfyUI），**硬件加速仅 RTX 50 系 Blackwell**，4070 吃不到，不建议 | `[社区]` |

---

## 二、量化档位全集（按可落地方案分）

### 2.1 ComfyUI 原生 safetensors（官方唯一「验证过」的线）

| 组件 | 文件 | 体积 | 说明 | 等级 |
|---|---|---|---|---|
| DiT | `minimax_music3_dit_fp32.safetensors` | 9.83 GB | 原版精度 | `[官方]` Comfy-Org 仓库列表 |
| DiT | `minimax_music3_dit_fp16.safetensors` | 4.58–4.91 GB | PR 称「fp16 tested with good results」 | `[官方]` PR #15570（2026-08-13） |
| DiT | `minimax_music3_dit_int8_convrot.safetensors` | 2.33 GiB / 2.50 GB | 低显存首选；PR 称 tested with good results | 同上 |
| TE（AR 8B 规划器） | `minimax_music3_text_encoder_bf16.safetensors` | 18.47 GB | 未剪枝 | `[社区]` localaimaster（2026-09-13） |
| TE | `minimax_music3_text_encoder_pruned_bf16.safetensors` | 16.71 GB | 剪枝 bf16；16GB 卡实测溢出、AR 掉到 ~10 帧/秒（1/5 速） | `[社区实测]` vram16（2026-11-18，RTX 5080 16GB） |
| TE | `minimax_music3_text_encoder_pruned_int8_convrot.safetensors` | 8.57 GiB / 9.20 GB | **模板默认**；16GB 实测为唯一可行选择 | 同上 |
| VAE | `minimax_music3_dav.safetensors` | 0.202 GiB / 0.217 GB | 无量化版 | `[官方]` |
| （未发布）| W4A8 | — | PR 原话：「w4a8 短暂试过可运行但结果不稳定（未发布）」 | `[官方]` PR #15570 |

- **磁盘合计（int8 套件）**：2.50 + 9.20 + 0.217 = **11.9 GB**（= 11.1 GiB）。
- **PR 备注**：Comfy 重打包删掉了 lm_head 死行（**−1.6GB**），并把文本/音频 embedding 拆开——大文本 embedding 只在 prefill 用，「显存吃紧时最先换出」`[官方]` PR #15570。这也是 12GB 卡能「呼吸」的机制来源。
- **峰值 VRAM**：RTX 4070 Ti 12GB 实测 120s 生成 **~10–11 GB**（airadio PyPI，2026-08-21）`[社区实测]`；16GB 5080 上整套 14.4–15.5GB（含桌面 1.6–2.8GB）（vram16，2026-11-18）。
- **系统内存**：16GB 卡全驻留时 RAM 仅增 2–5GB（vram16）；12GB 卡需把 TE 溢出的 ~1–2GB + 主机副本放 RAM（`[推断]` 主机侧 ~12GB 副本）。
- **质量口碑**：int8 DiT vs fp16 同一歌词转写准确率相同（vram16：172s 长歌词 int8 与 fp16 转写结果逐字相同）；int8 TE 转写不差于 bf16（68–76% vs 86–97% 的差距来自歌词长度而非精度）。社区口径：「INT8 音质有损但绝大多数人听不出来」「别在歌词链路上省（指 4bit）」`[社区]` gitcode（2026-10-23）。

### 2.2 FP8（社区，4070 Ada 可用）

| 项 | 内容 | 等级 |
|---|---|---|
| 包 | `modulsx/MiniMax-Music-3-Turbo-FP8`（另镜像 `guillaume127/...`）：`text_encoder_fp8_e4m3fn` **8.48GB** + `dit_fp8_e4m3fn` **2.46GB** + `turbo_lora_8step` 180MB | `[社区]` HF（2026-08-21，v1.0 WIP 自述「experimental calibration」） |
| 磁盘 | 10.94 GB（+LoRA 0.18） | 同上 |
| 实测（RTX 4090，190s 歌） | INT8 基线 ~895s / ~16GB → FP8 TE+DiT ~315s / **~11GB** → FP8+8步LoRA+SageAttention **~234–245s / ~11.5GB** | `[社区实测]`（单源，未独立复现） |
| 推荐参数 | KSampler steps 8、cfg 1.5–1.7、euler/simple；Text Encode cfg_scale 1.5；LoRA strength 0.85（modulsx）/1.00（guillaume127 版） | 同上 |
| 4070 可用性 | Ada sm89 原生支持 FP8 per-tensor（`torch._scaled_mm`；ComfyUI 自 v0.2.4 起对 40 系/Ada 支持 scaled fp8 matmul，ComfyUI `--fast` 起 4000 系可开 fp8 矩阵乘） | `[官方]` NVIDIA TE support matrix；ComfyUI commit 9953f22 / release v0.2.4 |
| 风险 | ① 8 步蒸馏 + FP8 的**质量未经独立评审**（官方 recipe 是 30 步；社区称压步数「是实打实的质量下降」）② FP8 主收益是「11GB 全驻留」而非纯算力（int8 套件 11.9GB 只多 1GB）③ 单源基准，含「基线 int8 很慢」的归因偏差嫌疑 | `[不确定]` |
| 结论 | 可作 `turbo` 实验档（需 A/B 质检后启用），**不进稳健档默认** | — |

**NVFP4 / MXFP4**：存在 `scragnog/MiniMax-Music3-GGUF`（mm3 二文件线，13 档：`mm3-lm-NVFP4` 5.66GB / `mm3-dit-NVFP4` 1.38GB / `mm3-depth-NVFP4` 0.40GB 等；`[社区]` HF 2026-08-13~09-02）。**仅 RTX 50 系（Blackwell）有硬件加速**，非 50 系「可加载但无红利」（gitcode 2026-11-11）；vllm.cpp 规范也注明 NVFP4 非标准 GGML 类型、未实现 `[社区]`。**4070 不可用（硬件不支持 NVFP4/MXFP4，NVIDIA TE 支持矩阵 8.9 行：FP8 per-tensor=Yes，MXFP8=No，NVFP4=No）** `[官方]`。

### 2.3 GGUF 路线（三条互不兼容的「血统」，务必区分）

> vllm.cpp 的实测规范（2026-07）把 MiniMax Music 3 的 GGUF 分成三条互不兼容的线，`general.architecture` 区分不了：`audio-cpp`（audiocpp 五组件）、`mm3`（scragnog，自描述二文件）、`ComfyUI 线`（含 `diffusion_transformer.` + `latent_conditioners.` 前缀）。**ComfyUI GGUF 只含 DiT + condition encoder，不能独立出音频** `[社区]`（vllm.cpp spec）。

| 线 | 仓库 | 内容与体积 | ComfyUI 可用？ | 备注/来源 |
|---|---|---|---|---|
| **ComfyUI 线·DiT** | `Abiray/MiniMax-Music3-GGUF` | F16 4.98 / Q8_0 2.70 / Q6_K 2.12 / Q5_K_M 1.79 / Q4_K_M 1.49 / Q3_K_M 1.16 GB | ✅ 配 `Unet Loader (GGUF)`；旧版 loader 需手改 `IMG_ARCH_LIST` 加 `minimax_music3` | `[社区]` HF（2026-08-13）；讨论区确认报错 `Unexpected architecture type: 'minimax_music3'` 的手改（2026-08-22） |
| **ComfyUI 线·DiT** | `molbal/Minimax-Music3-GGUF` | DiT：BF16 4.64 / Q8_0 2.52 / **Q8_CR 2.38** / **Q4_0 1.39**；**TE pruned：Q8_0 8.93 / Q8_CR 8.49 / Q4_0 5.38** | ✅ 配 `molbal/ComfyUI-GGUF`（registry: comfyui-gguf-reboot）——**目前唯一公开的 ComfyUI 线 TE GGUF** | `[社区]` HF（2026-08-12） |
| **ComfyUI 线·DiT+TE** | `ChrisColeTech/minimax-music3-GGUF` + `ComfyUI-GGUF-Loader` | TE Q8_0 8.88 + DiT Q8_0 2.70；Lo-fi 0:20（500 帧）RTX 5090 32GB **≈2.3 min、峰值 9.7 GiB** | ✅（`CLIP Loader (GGUF)`，.gguf 或 safetensors 单编码器） | `[社区实测]` HF/CCTech（2026-08-13）；comfy.icu（更新 2026-12-06）称 `MiniMaxMusic3ModelsLoader` 的 text_encoder 支持「prepared GGUF」，GGUF 权重「保持打包、op 内即时反量化」 |
| audio.cpp 线（**非 ComfyUI**） | `audio-cpp/MiniMax-Music3-GGUF` | 五组件全套：LM `q4_0` 6.01 / **`q4_k` 7.18** / `q8_0` 9.89 / bf16 17.2；DiT `q4_k` 1.40 / `q8_0` 2.61；RVQ depth decoder `q4_k` 0.41；vocoder 0.217；cond 0.101 GB | ❌（vllm.cpp：ComfyUI GGUF 只有 DiT+cond；audio-cpp 是 audio.cpp 五组件线） | `[社区]` HF；`[社区]` vllm.cpp spec |
| mm3 线（**非 ComfyUI**） | `scragnog/MiniMax-Music3-GGUF` + `Serveurperso/...` | 五组件分件，13 档 Q2~Q8 + MXFP4/NVFP4；被打包进 **MiniMax Music3 Studio**（minimaxmusic.cpp，Windows 桌面）5 档：Full Native 28.6GB / Q8 Quality 12.8GB / Balanced 9.8GB(≥11.5GB 卡) / Light 7.7GB(≥9.5GB) / Minimal Q3 6.5GB(8GB 卡) | ❌（独立 C++ 引擎，非 ComfyUI） | `[社区]` HF + GitHub Studio（2026-11-15）；`[社区实测]` Studio 30 天装机均值：**3 分钟歌：24GB≈7min / 16GB≈8min / 12GB≈15min / 8GB≈45min**；4090 Q8_0 30s 歌 33s（热 28s） |

**GGUF 路线在 ComfyUI 的 VRAM / 内存 / 耗时**：
- 权重驻留：DiT Q4 (1.39) + TE Q4_0 (5.38) + VAE (0.22) = **~7.0GB** → 12GB 卡可全驻留（`[推断]`，需留 ~2–3GB 给激活/prefill 峰值）。
- 耗时：**无 12GB 公开实测**。ChrisColeTech 的 5090 数据（20s 歌 2.3 min）含首载且远慢于同卡 int8（5090 int8 120s 歌 87.7s `[官方]` PR），提示 GGUF 的 AR dequant 开销显著；`[不确定]` `[推断]` 12GB 卡上 60s 歌可能 4–15 分钟量级，**明显慢于 int8 套装**。
- 质量：DiT Q8_0 自称「near-lossless」、Q3_K_M「may introduce audible softening」（Abiray 自述，无独立听测）`[不确定]`；**TE Q4_0 5.38GB 无任何质量/速度公开数据** `[不确定]`；社区提醒「4bit 最影响歌词咬字」`[社区]` gitcode。
- TE 输出采样率：官方 README/文档写 32 kHz，但 ComfyUI / 第三方实测反复报 **44.1 kHz**（vram16 的「44.1kHz stereo」、deAPI、ChrisColeTech 节点描述、mana、blueprint 注释）→ `[不确定]` 以实测 44.1k 为准、契约按「≥32k 立体声」设计。

### 2.4 3-trit MLQT（`jayPark777/MiniMax-Music-3-3Trit-MLQT` v1.1a）

| 项 | 内容 |
|---|---|
| 体积 | **4.43 GB**：DiT 0.67（原 4.58 的 14.7%）+ TE/AR 3.56（原 8.57 的 41.6%）+ VAE 0.20 无损 |
| 方式 | 3-trit 三值 {−1,0,+1} + 0-SKIP 稀疏 + 双块(BLK32/64)路由；敏感张量(norm/bias/embed/head/tokenizer_json)原 dtype 保留；加载时**还原为 dense fp16** 走既有推理路径（即非实时量化推理） |
| 接入 | `ComfyUI-MiniMaxMusic3-MLQT` 自定义节点（MLQT Direct Loader） |
| 实测 | **RTX 3060 12GB + 低显存 offload**：60s 歌 **AR ≈27分48秒** + DiT 25 步 ≈2分30秒 + VAE（2026-08-26）→ 比 int8 慢一个量级；作者注「若空闲 VRAM ≥11GB 可显著缩短」 |
| 质量 | 第三方工具审计：tokenizer dtype 保留 PASS；int8 反量化 cosine 0.999956；60s 样例无削波、静音比 0.14%（**未做听感/转写对比**）`[不确定]` |
| 结论 | 12GB 上**不实用**（只为「4.43GB 最小磁盘」场景），可作 `minimal-disk` 可选档，不进稳健档 |

### 2.5 deAPI-ai int8 单包 · audiyo sequential offload · diffusers group-offload（非 ComfyUI 引擎）

| 路线 | 磁盘 | 峰值 VRAM | 系统内存 | 耗时 | 来源/等级 |
|---|---|---|---|---|---|
| `deAPI-ai/minimax-music3-11b-int8`（HF 单包，ComfyUI 同布局：TE 9.2 + DiT 2.5 + DAV 0.217 = 11.9GB） | 11.9GB | 声称 ≤3min 歌 **~8–10 GiB**（pinned host memory 分阶段换入） | **要求 ≥32GB RAM** | 未公开 | `[社区]` HF（2026-09-22） |
| `audiyo`（TeamAudiyo GGUF DiT q4_k_m 1.49 + 官方 TE/VAE；memory_mode：performance/balanced/low/minimal） | ~11GB | balanced（DiT q4_k_m + 官方 TE）**~9–10GB 空闲 VRAM**；**low/minimal 顺序卸载 <4.5GB**（`[社区实测]` 另一口径） | 14–16GB | 未公开；官方 bf16 全量 sequential ~20.6GB / LLM 8bit ~10.3GB | `[社区]` PyPI audiyo（2026-09-21） |
| diffusers ModularPipeline（官方） | ~57GB 原仓 / 28.5GB diffusers 布局 | bf16 全流程 ~23GB；自动 CPU offload ~22GB；`language_model` group-offload（leaf_level + use_stream）**8GB**（更慢） | 32GB 推荐 | 未公开 | `[官方]` model card / diffusers docs（2026-10-05） |
| `minimaxmusic.cpp` Studio（见 §2.3） | 6.5–28.6GB | **实测：Minimal 档峰值 8.8–9.3GB，内存峰值 4.4–4.7GB**（3.2s 短文，YuE2-Studio 实测表 2026-11-20） | 同上 | 12GB 卡 3min 歌 ~15min | `[社区实测]` |
| `masterball-w/minimax-music3-workspace`（diffusers workbench，低显存=auto_cpu_offload + leaf_level stream） | 26.5GB | 显存约 **4.9GB**（3060 12GB 实测） | 未列 | 3060 12GB：10s 音频 **≈9 分钟**；冷加载 ~6min + offload 配置 4–9min | `[社区实测]` GitHub（2026-08-16） |

### 2.6 2026-09 之后的新增/更新（时间线）

| 日期 | 事项 | 等级 |
|---|---|---|
| 2026-08-11/13 | ComfyUI v0.33.1 合入 PR #15570：原生 MiniMax Music 3 + **CUDA Graphs**（5090 120s 歌 287.5→87.7s；Windows 562→137s；3060 700.6→538.8s）；`--disable-cuda-graphs` 可关 | `[官方]` PR |
| 2026-08-13~15 | Abiray / molbal / ChrisColeTech GGUF 出现；MLQT 节点；FL LoRA 训练节点（`ComfyUI-FL-MiniMaxMusic3`） | `[社区]` |
| 2026-08-21 | modulsx Turbo-FP8 + 8-step LoRA；airadio 0.2.0（4070 Ti 12GB 实测） | `[社区]` |
| 2026-08-26 | MLQT v1.1a（4.43GB，3060 12GB 实测） | `[社区实测]` |
| 2026-09-22 | deAPI int8 单包（8–10GiB / 32GB RAM） | `[社区]` |
| 2026-10~11 | 官方模板更新：`tiled_decode` 开关 + `VAEDecodeAudioTiled`(1536/64)；ComfyUI 0.37.0 修 CUDA-graph 噪声输出；0.38.0 稳定 | `[官方]` docs + `[社区]` freakyjolly 2026-11-04 |
| **2026-11-15/20** | MiniMax Music3 Studio（minimaxmusic.cpp）5 档 + 12GB 均值 15min/3min 歌；YuE2 Studio 合并 | `[社区实测]` |
| **2026-11-17** | llama.cpp（ggml-org）发布 Music 3 GGUF：Q8_0 9.1GB + mmproj 6.6GB（vram16 标注「未测」） | `[社区]` |
| **2026-11-18** | vram16 16GB（5080）完整分阶段实测（含 RAM/温度/转写） | `[社区实测]` |
| **2026-11~12** | `ComfyUI-GGUF-Loader`（ChrisColeTech）含 MiniMax Music 3 模型加载节点（GGUF DiT+TE 均可）；molbal `ComfyUI-GGUF` fork + Q8_CR | `[社区]` |

---

## 三、ComfyUI 工作流节点与参数名（官方模板 `audio_minimax_music_3`）

> 来源：ComfyUI PR #15570 源码/蓝图注释（2026-08-13）、Comfy-Org/workflow_templates 模板（搜索预览 2026-12）、ComfyUI docs `tutorials/audio/minimax/minimax-music-3`（2026-11-21 更新）、vram16 实测 JSON（2026-11-18）、juejin 5060Ti 教程（2026-08-15）。**模板 JSON 与 docs raw 抓取失败，以下以多源交叉为准。**

**节点链**（`Text to Music (MiniMax Music 3)` 子图内部）：

```
CLIPLoader(clip_name, type="minimax", device=default|cpu)
  └→ MiniMaxMusic3TextEncode(clip, caption, lyrics, seed, max_duration, cfg_scale, top_k)
        ├─ [0] conditioning → KSampler.positive（负向 = ConditioningZeroOut(conditioning)）
        └─ [1] seconds（AR 实际决定时长，可早停）→ EmptyMiniMaxMusic3LatentAudio.seconds
UNETLoader(unet_name, weight_dtype) ─→ KSampler(model, seed, steps, cfg, sampler_name, scheduler, denoise)
VAELoader(vae_name) ─→ VAEDecodeAudio | VAEDecodeAudioTiled(samples, vae, tile_size, overlap) ─→ SaveAudio/Preview
ComfySwitchNode(switch="tiled_decode" BOOLEAN)
```

| 节点 | 输入参数 | 默认 / 实测值 | 备注 |
|---|---|---|---|
| `UNETLoader`（Load Diffusion Model） | `unet_name` | `minimax_music3_dit_fp16.safetensors`（模板）/ `..._int8_convrot.safetensors`（低显存） | 也可 `minimax_music3_dit_fp32` |
| `CLIPLoader` | `clip_name` / `type` / `device` | `type="minimax"`；`device="default"`（或 `cpu`） | TE 文件 = 剪枝 int8/bf16 或 GGUF（GGUF 用 `CLIPLoader (GGUF)`） |
| `VAELoader` | `vae_name` | `minimax_music3_dav.safetensors` | decode-only VAE |
| `MiniMaxMusic3TextEncode` | `clip` `caption` `lyrics` `seed` **`max_duration`** `cfg_scale` `top_k` | `max_duration`：模板 60s（0.38.0，vram16）或 120s（模板说明表）`[不确定]`，上限 **360s（9000 帧 ÷ 25fps）**；`cfg_scale` = 1.5（PR 注释「encoder 自身默认」）或 1.7（vram16 实测值）`[不确定]`；`top_k` = **50** | 输出 `[0] conditioning`、`[1] seconds`（AR 早停后的真实秒数） |
| `EmptyMiniMaxMusic3LatentAudio` | `seconds`（连线）、`batch_size` | `seconds` = TextEncode 的 `[1]`；`batch_size=1` | 不要手填秒数 |
| `ConditioningZeroOut` | `conditioning` | — | 负向 conditioning |
| `KSampler` | `seed` `steps` `cfg` `sampler_name` `scheduler` `denoise` | `steps=30` `cfg=1.7` `sampler_name="euler"` `scheduler="simple"` `denoise=1.0` | 画图那套 cfg 7–10 出噪声；压步数 = 质量下降 |
| `VAEDecodeAudio` / `VAEDecodeAudioTiled` | `samples` `vae` `tile_size` `overlap` | `tile_size=1536` `overlap=64` | 分块 decode 略慢、边界可能轻微接缝；高显存可关 |
| `ComfySwitchNode` | `switch`（布尔，标签 `tiled_decode`） | 官方模板默认关/按卡开 | 低显存/长歌**必开**；docs 明确「>约 300s 不建议」「长歌低显存几乎必开」 |
| 启动参数（ComfyUI） | `--disable-cuda-graphs` / `--reserve-vram N` | CUDA graphs 默认**开**（v0.33.1+） | 关掉后 5090 120s 歌 87.7→287.5s（Windows 137→562s）；`--reserve-vram` 用于把可用 VRAM 压到目标档做限测 |
| 输出 | 保存为 MP3（`output/audio/`）或 flac/opus | — | 实际采样率多为 44.1kHz（与官方 32kHz 文档冲突）`[不确定]` |

**用于适配器的 flag 映射（建议）**：

```
--quant {int8|fp16|fp32|gguf-q8|gguf-q4|fp8|mlqt}   → 三件套文件路径 + loader 节点（UNETLoader / UnetLoaderGGUF / CLIPLoader(GGUF) / MLQT Direct Loader）
--duration <sec: 10..360>                            → MiniMaxMusic3TextEncode.max_duration（上限 360，超过需上层拒绝）
--seed <int>                                         → TextEncode.seed 与 KSampler.seed（同 seed 驱动 AR+DiT；固定可复现）
--steps <int>                                        → KSampler.steps（默认 30；<30 仅 turbo 实验档用 8）
--cfg <float>                                        → KSampler.cfg（默认 1.7）
--ar-cfg / --text-cfg <float>                        → MiniMaxMusic3TextEncode.cfg_scale（默认 1.5）
--top-k <int>                                        → TextEncode.top_k（默认 50）
--tiled-decode {auto|on|off}                         → ComfySwitchNode.switch + VAEDecodeAudioTiled.tile_size=1536 / overlap=64
--te-device {gpu|cpu}                                → CLIPLoader.device（低内存时 cpu）
--sampler euler --scheduler simple                   （固定默认）
--reserve-vram / --disable-cuda-graphs               → 启动参数（不进单次请求）
```

**分段生成**：未发现官方或社区的「分段/续写」节点或协议；模型硬上限 9000 帧（360s，25fps），ComfyUI 节点 `max_duration` 上限 360，**无原生 chunk/overlap 长歌**。要 >360s 只能外部多段生成后拼接（超出模型能力，不在本次范围）。

---

## 四、12GB VRAM + 28GB RAM 稳健档建议（本机 RTX 4070）

### 4.1 估算锚点（全部公开实测）

| 来源 | 设备/配置 | 结果 |
|---|---|---|
| ComfyUI PR #15570（`[官方]`） | RTX 3060 **12GB** / 48GB RAM / Windows / int8 套件 / CUDA graphs on / 120s 生成 | 总 **538.8s** = AR 142.7 + DiT 143.6 + **DAV 251.9（作者注：3060 上 DAV 异常，调查中）**；关图 700.6s |
| 同上 | RTX 5060 **8GB** / 48GB RAM / Windows / int8 / 120s | **1096.2s**（AR 913.3 = 严重换页）→ 8GB 不推荐 |
| 同上 | RTX 5090 / 96GB / Linux / Windows / int8 / 120s | 87.7s / 137.0s（Linux 关图 287.5s） |
| vram16（`[社区实测]`） | RTX 5080 **16GB** / int8 TE + int8 DiT / 45s 歌 / 172s 歌 | 49.3s（15 步 41.3s）/ 194.7–199.2s；峰值 VRAM 14.4–15.5GB；**RAM 只增 2–5GB**（全驻留时） |
| Music3-Presets（`[社区实测]`） | RTX 5070 Ti **16GB** + `--reserve-vram` 限可用显存、int8 + tiled、60s 歌 | 可用 11GB→**66s**；8GB→**~3min**；6.5GB→**~4min**（低显存不影响输出，逐字节一致） |
| airadio（`[社区实测]`） | RTX 4070 Ti **12GB** / int8 套件 / 120s 歌 | 峰值 **~10–11GB VRAM**；背景循环 ~2–3min/首（含播放间隔） |
| Studio 30 天均值（`[社区实测]`，非 ComfyUI） | 12GB 卡 / 3 分钟歌 | **≈15 分钟**（0.2× 实时） |

### 4.2 四档 + 一实验档（4070 12GB / 28GB RAM）

> 耗时 = `[推断]`（以 3060 12GB 实测 ×4070 算力/带宽 ~1.4–1.8× 折算，并以 5070Ti 11GB-可用实测校准；首跑另加 ~15–40s 模型加载）。RAM = `[推断]`（ComfyUI 进程 RSS ≈ 三件套主机副本 + torch/CUDA ~2GB + 激活 ~1–2GB，再加 Windows ~5GB）。

| 档 | 模型组合（磁盘） | `max_duration` 上限 | `tiled_decode` | 预估峰值 VRAM | 预估系统内存（增量/总） | 30s 歌 | 60s 歌 | 120s 歌 | 质量 |
|---|---|---|---|---|---|---|---|---|---|
| **`safe`**（最稳，牺牲速度/质量风险） | DiT GGUF **Q4_0 1.39** + TE GGUF **Q4_0 5.38** + DAV 0.22（**~7.0GB**）〔molbal/ComfyUI-GGUF 或 CCTech〕 | 90s | **on** | ~9–10GB（全驻留） | 增 ~7–9GB / 总 ~14–16GB | ~2–5min `[不确定]` | ~4–10min `[不确定]` | ~8–20min `[不确定]` | TE 4bit 咬字**未验证**；DiT Q4 口碑「低显存可用」无听测 |
| **`std`**（**默认推荐**） | DiT **int8_convrot 2.50** + TE **pruned int8_convrot 9.20** + DAV 0.22（**11.9GB**）〔Comfy-Org〕 | **120s**（激进可 180s） | **on** | **~10.5–11GB**（溢出 1–2GB 由动态显存按层换页） | 增 ~12–15GB / **总 ~19–22GB** | ~50–80s | ~90–130s（1.5–2min） | **~3–4.5min** | 官方 PR 验证集；int8 与 fp16 转写一致；社区「听不出」 |
| **`hq`**（质量优先，短歌） | DiT **fp16 4.58** + TE **pruned int8 9.20** + DAV 0.22（**14.0GB**） | 90s | **off**（≤60s）/ on（>60s） | ~10.5–11GB（DiT 换入换出更多） | 增 ~15–18GB / 总 ~22–25GB | ~60–100s | ~2–3min | ~4–6.5min | DiT 参考精度（PR tested good）；无分块接缝风险 |
| **`max`**（长歌上限） | DiT **fp16 4.58** + TE **pruned int8 9.20** + DAV 0.22 | **300s**（硬上限 360s） | **on** | ~10.5–11GB | 增 ~16–20GB / 总 ~23–27GB（**逼近 28GB**） | ~60–110s | ~2–3.5min | ~4–7min；**300s ~10–15min** | 同 `hq`；长歌尾段稳定性最吃显存/内存 |
| *`turbo`*（实验，不进默认） | modulsx **FP8** TE 8.48 + DiT 2.46 + 8-step LoRA 0.18（**11.1GB**） | 120s | on | ~11–11.5GB | 增 ~12–15GB | `[不确定]` 预计与 std 同量级 | `[不确定]` | `[不确定]` | 8 步蒸馏 + FP8，**未独立质检**；仅 A/B 通过后启用 |

> 备注：`hq`/`max` 的 fp16 DiT 在 16GB 上比 int8 DiT 的「出声阶段」慢 20–30%（vram16：45s 歌 DiT 20s→26s），在 12GB 上因多 ~2GB 换页负载，总耗时预期比 `std` 再高 15–35%。若实测 OOM，降 `std` 或把 `max_duration` 砍到 90–120s。

### 4.3 直接回答两个问题

**Q1：28GB 内存下选哪档最不容易崩 / 换页？**
- **最稳（只按内存算）= `safe`（GGUF Q4_0 套件 ~7GB）**：主机侧副本 + torch/CUDA + Windows ≈ 14–16GB，余量 >12GB，几乎不可能换页；代价是速度与 TE 质量未验证。
- **推荐默认 = `std`**：总占用 `[推断]` 19–22GB < 28GB，**只要运行前关掉浏览器/其他大内存程序**（Chrome 多标签常吃 3–6GB，是唯一能把 std 推过 28GB 的常见因素）。理由：官方验证过的权重、质量口碑稳定、耗时比 safe 可控。
- **不要做**：① bf16 TE（16.7GB，16GB 卡已实测掉速 2.5×，12GB 会更糟且 RAM 被挤爆）；② 在 28GB 机上并发其他模型/训练（vram16 页也记录到并发任务会把 RAM 拉高 ~17GB）；③ 300s 长歌（`max` 档已逼近 28GB）。
- 如遇 ComfyUI 掉线「Reconnecting」/系统卡死：按社区结论「卸载 8B 规划器至少 32GB RAM，64GB 更舒服」——**28GB 低于社区保守线**，因此 std 必须配「单任务 + 关浏览器 + 先 30/60s 冒烟」的纪律，验证后才能上 120s。

**Q2：能否用 GGUF TE（q4_k 7.18GB）把 TE 压到 12GB 内、避免 CPU 卸载？**
- 先纠正：**7.18GB 的 `q4_k` 是 audio-cpp 线（audio.cpp 五组件 LM），不是 ComfyUI 可加载的 TE**；ComfyUI 线目前只有 molbal 的 `text_encoder_pruned_Q4_0.gguf` **5.38GB**（Q8_0 8.93 / Q8_CR 8.49）。
- 用 molbal **TE Q4_0 5.38 + DiT Q4_0 1.39 + VAE 0.22 = 7.0GB**：**是，可以把全部权重压进 12GB 并基本消除 TE 的 VRAM 换页**（留 ~3–5GB 给 prefill/激活/桌面）。但三个未决：① GGUF 分支对 `type=minimax` 的 CLIP 加载需冒烟（`ComfyUI-GGUF` molbal / `ComfyUI-GGUF-Loader` CCTech 均声称支持，**无 12GB 实测**）；② AR 逐 token 反量化的速度代价（5090 上 20s 歌 2.3min 的公开数据暗示很慢，`[不确定]`）；③ 4bit 落在歌词/AR 链路，存在咬字质量风险（社区经验「别在歌词链路省」）。
- 结论：**可行但只作 `safe` 回退档**；先用 `std`，只有实测 28GB 内存吃紧/换页严重时才切 `safe`，且必须做 30s A/B 听感对比。

---

## 五、与已知数字的差异 / 冲突标注

| 项 | 已知（前一轮/C_music_m3） | 本轮核实 | 处理 |
|---|---|---|---|
| 套件体积 11.1GB vs 11.9GB | 11.1GB（2.33+8.57+0.217） | 11.9GB（2.50+9.20+0.217） | **同一套文件**：GiB vs GB，量纲换算（×1.0737） |
| 4070 12GB 耗时（此前推断 60s 歌 10–20min） | `[推断]` 极慢 | **PR #15570 的 3060 12GB 实测 120s 歌 538.8s（含异常 DAV 251.9s；去掉 DAV 异常 ≈287s）+ 5070Ti 限 11GB 可用 60s 歌 66s** | **上修**：60s 歌 ~1.5–2min、120s 歌 ~3–4.5min（`[推断]`）；原「10–20min/60s」是套用了 3060 上 MLQT/diffusers 逐层卸载的耗时，对 ComfyUI int8 不成立 |
| TE 默认值 | — | 官方模板 `max_duration` 既见 60s（vram16/0.38.0）也见 120s（模板参数表）；`cfg_scale` 既见 1.5（PR 注释）也见 1.7（vram16 实测） | `[不确定]`，适配器显式传参，不依赖默认 |
| 输出采样率 | 官方 32 kHz | ComfyUI / 多源实测 44.1 kHz | `[不确定]`，按实测 44.1k 记录 |
| 16GB INT8 是否更快 | 社区「INT8 更省显存」 | vram16：int8 DiT 使出声阶段快 20–30%、整曲 +15%（45s 歌）；但 mana（RTX 3090 24GB）称全驻留时 int8 TE 反而比 bf16 慢（15s 片段 37s vs 115s） | `[不确定]`（单源/未复现）；对 12GB 结论不变：**int8 是唯一可行** |
| 24GB 3090 实测 | — | 3 分钟歌 ≈219s（中文头条 2026-08-15）；4090 100s 歌驻留后 52.2s（promptif 2026-10-11） | 仅作缩放参照 |
| 系统内存门槛 32GB | deAPI/freakyjolly 建议 ≥32GB | vram16 的 16GB 卡全驻留时 RAM 仅增 2–5GB；12GB 卡才需把 TE 溢出放 RAM（`[推断]` ~12GB 主机副本） | 28GB 可行但无余量；「≥32GB」是保守建议非硬门槛 |

---

## 六、不确定项 / 待本机实测清单

1. **4070 12GB + 28GB RAM 实机的 std 档耗时/RAM 峰值**（无公开同配置实测；本文全部耗时是折算）。
2. 官方模板 `audio_minimax_music_3.json` 的 `max_duration` / `cfg_scale` / `tiled_decode` 默认值（模板 JSON 抓取 404，以版本为准，适配器应显式覆写）。
3. **TE GGUF Q4_0（molbal 5.38GB）**：ComfyUI 加载是否成功（`CLIPLoader (GGUF)` 对 `type=minimax`）、速度、咬字质量——零公开实测。
4. **TF Q4_0 + DiT Q4 在 12GB 上的实际耗时**（是否真的慢于 int8 套装、慢多少）。
5. **FP8（modulsx）** 在 Ada 4070 上 `fp8_e4m3fn` 对 AR 阶段是否有原生计算加速（CUDA graphs 下 fp8 支持）、8 步 LoRA 听感。
6. **MLQT** 在 4070 + 空闲 VRAM 下的 AR 加速比（作者称 ≥11GB 空闲会显著缩短，但未给数）。
7. 44.1kHz vs 32kHz 的真实输出格式（契约按「≥32kHz 立体声」留余量）。
8. ComfyUI 版本：需 ≥0.33.1（原生 + CUDA graphs），建议 ≥0.37.0（修 CUDA-graph 噪声输出），0.38.0 起模板实测稳定。

---

## 七、来源清单（URL + 日期 + 等级）

| # | 来源 | 日期 | 等级 | 用于 |
|---|---|---|---|---|
| 1 | https://github.com/Comfy-Org/ComfyUI/pull/15570 | 2026-08-13 | 官方 | PR 量化测试集、CUDA graphs 基准表（3060/5060/5090）、w4a8 未发布、-1.6GB lm_head 重打包 |
| 2 | https://comfy-org.github.io/docs（comfy-org/docs `tutorials/audio/minimax/minimax-music-3.mdx`，检索片段） | 2026-11-21 | 官方 | 官方模板、`tiled_decode` 说明、重打包文件来源 |
| 3 | https://raw.githubusercontent.com/Comfy-Org/workflow_templates/main/templates/audio_minimax_music_3.json（检索预览） | 2026-12 | 官方 | `tiled_decode` 开关、`max_duration`=120 参数表、模型下载链接与体积 |
| 4 | https://comfy.icu/node/MiniMaxMusic3ModelsLoader | 更新 2026-12-06 | 社区 | CCTech Loader 三下拉支持 fp16/bf16/GGUF DiT + GGUF TE |
| 5 | https://huggingface.co/molbal/Minimax-Music3-GGUF（+ d6ab7b8 README 检索片段） | 2026-08-12 | 社区 | DiT GGUF 4 档 + TE pruned GGUF 3 档体积；molbal/ComfyUI-GGUF 要求 |
| 6 | https://raw.githubusercontent.com/molbal/ComfyUI-GGUF/main/README.md | — | 社区 | GGUF CLIPLoader 支持、Q8_CR |
| 7 | https://huggingface.co/Abiray/MiniMax-Music3-GGUF（+ discussions/2） | 2026-08-13 / 08-22 | 社区 | DiT GGUF 6 档；loader `IMG_ARCH_LIST` 手改 |
| 8 | https://huggingface.co/ChrisColeTech/minimax-music3-GGUF + https://github.com/ChrisColeTech/ComfyUI-GGUF-Loader | 2026-08-11/13 | 社区实测 | 5090 20s 歌 2.3min / 峰值 9.7GiB；CLIP Loader (GGUF) |
| 9 | https://huggingface.co/deAPI-ai/minimax-music3-11b-int8 | 2026-09-22 | 社区 | 11.9GB 单包、8–10GiB 峰值、≥32GB RAM |
| 10 | https://pypi.org/project/airadio/0.2.0/ | 2026-08-21 | 社区实测 | 4070 Ti 12GB 120s 歌 ~10–11GB VRAM；8GB 最低档 |
| 11 | https://pypi.org/project/audiyo/ | 2026-09-21 | 社区 | memory_mode 4 档；DiT q4_k_m 9–10GB / sequential <4.5GB |
| 12 | https://vram16.ullu-egg.com/en/models/minimax-music3/ | 2026-11-18 | 社区实测 | 5080 16GB 全表（int8/bf16/int8 DiT/15 步）、分阶段耗时、RAM 增量、转写对比、llama.cpp 2026-11-17 |
| 13 | https://github.com/wwzhifeng/ComfyUI-Music3-Presets | 2026-08-15 | 社区实测 | 5070Ti 限显存曲线（11GB 66s / 8GB ~3min / 6.5GB ~4min，逐字节一致） |
| 14 | https://huggingface.co/modulsx/MiniMax-Music-3-Turbo-FP8（+ guillaume127 镜像） | 2026-08-21 | 社区 | FP8 文件体积、4090 基准、8 步 LoRA 参数 |
| 15 | https://huggingface.co/jayPark777/MiniMax-Music-3-3Trit-MLQT | 2026-08-26 | 社区实测 | MLQT 4.43GB 组成、3060 12GB 60s AR 27:48、审计表 |
| 16 | https://huggingface.co/scragnog/MiniMax-Music3-GGUF（tree） | 2026-08-13~09-02 | 社区 | NVFP4/MXFP4 分件体积、mm3 线 |
| 17 | https://github.com/timoncool/MiniMax-Music3-Studio + https://timoncool.github.io/MiniMax-Music3-Studio/（中/日/俄/英） | 2026-11-15 | 社区实测 | 5 档 profile、12GB 3min≈15min、4090 Q8_0 30s=33s、scragnog/Serveurperso 来源 |
| 18 | https://timoncool.github.io/YuE2-Studio/zh.html | 2026-11-20 | 社区实测 | Minimal 档峰值 VRAM 8.8–9.3GB / 内存峰值 4.4–4.7GB |
| 19 | https://github.com/masterball-w/minimax-music3-workspace-zhCN | 2026-08-16 | 社区实测 | 3060 12GB leaf_level 低显存：10s 音频 ≈9 分钟、显存 4.9GB |
| 20 | https://blog.gitcode.com/77e3f12042329e2c3e37615081edafe8.html / 57f373ba36f7266fafa7924b2d83e04f.html | 2026-10-22/23 | 社区 | 降显存五步路线、精度口碑、cfg/步数别照搬画图 |
| 21 | https://blog.gitcode.com/619ad855e59f66dbd6f3cd7e8be383d3.html | 2026-11-11 | 社区 | 12GB→24GB 组合表（Balanced≈12GB）、NVFP4 仅 50 系、depth q8_0 质量底线 |
| 22 | https://raw.githubusercontent.com/localai-org/vllm.cpp/.../docs/models/minimax-music3.md + `.agents/specs/minimax-music3.md` | 2026-07 | 社区 | GGUF 三血统、ComfyUI 线只含 DiT+cond、NVFP4/MXFP4/FP8/INT8 无 arm |
| 23 | https://www.instasd.com/post/minimax-music-3-comfyui-guide | 2026-08 | 社区 | CUDA graphs 基准摘要、w4a8 未发布、文件体积 |
| 24 | http://mp.weixin.qq.com/s?__biz=MzAwMjk4NzkyOA==&mid=2247485238&idx=2&sn=79e958dae61013b68deb4e7af271c158 | 2026-08-19 | 社区 | CUDA graphs 加速比表（5090 Linux/Win、3060） |
| 25 | https://github.com/Keys-Wasserman/.../pull/45/files + https://github.com/drowzeys/.../spark_generate.py | 2026-10-15/20 | 社区 | 官方 blueprint 节点参数（TextEncode 输入、KSampler 30/1.7/euler、Tiled 1536/64、360s 上限） |
| 26 | https://comfy.icu/node/FL_MiniMaxMusic3Loader | 2026-08-24 | 社区 | 加载器 `weight_dtype` fp8_e4m3fn/_fast/fp8_e5m2、`clip_device=cpu` |
| 27 | https://docs.nvidia.com/deeplearning/transformer-engine/support_matrix.html | — | 官方 | Ada sm89：FP8 per-tensor=Yes；MXFP8/NVFP4=No |
| 28 | https://github.com/Comfy-Org/ComfyUI/commit/9953f22 + newreleases v0.2.4 | 2024 | 官方 | fp8 矩阵乘 40 系/Ada 支持（`supports_fp8_compute` minor≥9） |
| 29 | https://www.toutiao.com/article/7674520705911865891/ | 2026-08-15 | 社区（低可信） | 3060Ti 8GB 118s 歌 ≈15.5min；3090 3min 歌 ≈219s；建议 32GB 内存 |
| 30 | https://juejin.cn/post/7673940698534789120 | 2026-08-15 | 社区 | 5060Ti 16G 教程：改 unet_name + tiled_decode；节点来自 comfy-core 0.31+（与 0.33.1 口径有出入，`[不确定]`） |
| 31 | https://freesongmaker.com/ru/minimax-music-3-comfyui-guide | 2026-08-13 | 社区 | 三档体积表（11.9 / 21.8 / 28.5 GB）核对 |
| 32 | https://www.oflight.co.jp/en/columns/minimax-music3-requirements-local-2026 | 2026-08-18 | 社区 | 官方三档 VRAM 口径、最长 300s、输出到 output/audio |
