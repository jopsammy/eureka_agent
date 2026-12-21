# G_music_m3_quant_matrix — MiniMax Music 3 量化档位 × 时长 × 耗时矩阵（RTX 4070 12GB / 28GB RAM）

> **调研日期**：2026-12-15（外部调研，websearch ×14 中英日 + webfetch ×5；2 次抓取 404/超时，已用等价源补齐）
> **定位**：与同日系前序 `G_music_m3_quant_tiers.md`（2026-12-10，档位全集）互补——**本文主攻「档位 × 时长 → 显存/内存/耗时」矩阵 + 本机（4070 12GB / 28GB）三档建议 + 新增候选（ACE Music v1 Flash / Magenta RealTime 3）+ 页面文件**。口径冲突时以实测量级为准，并在文中标出 `[不确定]`。
> **目标机器**：Windows · RTX 4070 12GB（Ada sm89，fp8 可用，无 NVFP4 硬件加速）· 系统内存 28GB（可用 13–17GB）· D 盘剩 177GB · 引擎 = ComfyUI（将装）· 主基座 = MiniMax Music 3（人类指定）
> **写入边界**：仅本文件（repo-relative `.eureka/specs/media-modules/research/G_music_m3_quant_matrix.md`）
> **证据等级**：`[官方]` MiniMax / ComfyUI 官方文档·PR ｜ `[社区实测]` 第三方带设备与日期的实测 ｜ `[推断]` 本文据上述数据推算，未实测 ｜ `[不确定]` 源冲突 / 单源 / 缺失
> **体积口径**：HF 列文件常用十进制 GB（2.50 GB = 2.33 GiB；9.20 GB = 8.57 GiB；0.217 GB = 0.202 GiB）。**任务中的「2.33GB / 4.58GB / 8.57GB / 217MB」是 GiB 口径，「11.9GB」是 GB 口径——同一套文件**。本文表内统一标「GB（GiB）」。

---

## 一、结论速览

| 问题 | 结论 | 等级 |
|---|---|---|
| 12GB 4070 本机默认用哪档 | **官方 INT8 套件**（`dit_int8_convrot` 2.50 + `text_encoder_pruned_int8_convrot` 9.20 + `dav` 0.217 = **11.9GB 磁盘**）+ `tiled_decode` on + `max_duration ≤ 120s`。估计 60s 歌 **1.6–2.4 分钟**、120s 歌 **3.2–5 分钟**（推断），峰值 VRAM **10.5–11.5GB**（4070 Ti 12GB 实测 10–11GB），系统内存总 **18–23GB**（不超 28GB） | `[推断]` + `[社区实测]` 锚点 |
| 最稳不崩档 | **GGUF DiT Q4_K_M + 官方 int8 TE**（10.9GB 权重，省 ~1GB 溢出）+ `tiled_decode` on + `max_duration ≤ 90s`；或（验证后）molbal **TE Q4_0 5.38GB** + DiT Q4_0 1.39GB = 7.0GB 全驻留。RAM 总 16–20GB，余量足 | `[推断]` |
| 质量档 | 官方 INT8 套件已近无损（172s 长歌词 int8 DiT 与 fp16 DiT 转写逐字相同）；质量档收益主要来自 **不截断（120–300s）+ tiled_decode 不接缝风险 + steps 保 30**，而非换 fp16。fp16 DiT 在 12GB 上多 ~2GB 溢出，耗时 +15–35% | `[社区实测]` + `[推断]` |
| 3-trit MLQT / audiyo / deAPI 值不值得 | **MLQT=不实用**（3060 12GB 实测 60s 歌 AR 27分48秒；且加载还原 dense fp16 → RAM 压力反而最大）；**audiyo=可用但无 MiniMax 计时**（Python 库，独立于 ComfyUI）；**deAPI=与官方 INT8 三件套逐字节相同**，仅多一个「要求 ≥32GB RAM」声明（28GB 本机不占优） | `[社区实测]` / `[社区]` |
| 有没有更小的 8B TE | 官方/audio-cpp 最小只到 Q4_0 6.01GB；ComfyUI 线最小 = molbal `TE pruned Q4_0` **5.38GB**（未实测）；MLQT 3-trit TE **3.56GB**（自定义节点，加载还原 fp16）；**无公开 3bit/2bit GGUF TE** | `[社区]` / `[不确定]` |
| ComfyUI 是否支持纯器乐 / 中文歌词 | **支持**：器乐 = lyrics 只写段落标签（或 `[Instrumental]`）/ lyrics 留空（Prompt LLM 写时）；中文歌词可直接写，Caption 建议英文结构化三段；段落标签**独占一行、每行一个、不会被唱出来** | `[官方]` + `[社区]` |
| 「稳健级」备选模型 | **ACE Music v1 Flash 值得记入备选**（2B，8GB 起，最长 10 分钟，48kHz，可商用带条件，ComfyUI 原生模板，5090 3 分钟歌 ~24s）；**Magenta RealTime 3 不适合**（实时伴奏模型，非文本生成整曲，暂无 ComfyUI 节点，无质量基准） | `[官方]` / `[社区]` |

---

## 二、量化档位全表（组件级）

### 2.1 官方 Comfy-Org 套件（`Comfy-Org/MiniMax-Music-3`，HF 全量 61.8GB / 10 文件）

| 组件 | 文件名 | 体积 | 12GB 可行性 | offload | 系统内存 | 质量口碑 | 等级 |
|---|---|---|---|---|---|---|---|
| DiT | `diffusion_models/minimax_music3_dit_fp32.safetensors` | 9.83 GB | ❌ | 大量 | — | 参考精度 | `[官方]` |
| DiT | `diffusion_models/minimax_music3_dit_fp16.safetensors` | 4.58 GiB（4.91 GB） | ⚠️ 溢出 ~2GB（能跑，慢 15–35%） | 动态换页 | 多 ~2GB | 「tested with good results」[官方] PR；与 int8 转写逐字相同 | `[官方]`+`[社区实测]` |
| DiT | `diffusion_models/minimax_music3_dit_int8_convrot.safetensors` | **2.33 GiB（2.50 GB）** | ✅ 首选（低显存） | 少量 | 基准 | INT8 + ConvRot（每行一 scale，Hadamard 256 组旋转）；「低显存首选」，听感口碑「听不出」 | `[官方]` |
| TE（8B 全局 LLM + 0.6B 局部 LLM + RVQ 深度解码器 + tokenizer 一体） | `text_encoders/minimax_music3_text_encoder_bf16.safetensors` | 18.47 GB（17.2 GiB） | ❌ | 严重 | 溢出 ~3GB 即掉速 5×（16GB 实测 50→10 帧/秒） | 全量词表（未剪枝） | `[官方]`+`[社区实测]` |
| TE | `text_encoders/minimax_music3_text_encoder_pruned_bf16.safetensors` | 16.71 GB（16.7 GB） | ❌ | 严重 | 同上 | 剪枝版；16GB 卡实测 2.5× 慢 | `[社区实测]` |
| TE | `text_encoders/minimax_music3_text_encoder_pruned_int8_convrot.safetensors` | **8.57 GiB（9.20 GB）** | ✅ 模板默认、16GB 实测唯一可行 | 1–2GB 溢出（12GB 卡） | ~12GB 主机副本 | int8 转写不差于 bf16（68–76% vs 86–97% 差来自歌词长度） | `[官方]`+`[社区实测]` |
| VAE（DAV，latents→波形） | `vae/minimax_music3_dav.safetensors` | 206.7 MB（0.217 GB） | ✅ | 否 | <1GB | fp32，无量化版 | `[官方]` |

- **合计（低显存三件套）**：2.50 + 9.20 + 0.217 = **11.9GB（11.1 GiB）**。repo 内另有 fp32/fp16/bf16 等 7 个文件可忽略（下载整仓 61.8GB 无必要）。
- **未发布**：PR #15570 称 w4a8「短暂试过可运行但结果不稳定」→ 未发布 `[官方]`。

### 2.2 GGUF DiT（ComfyUI-GGUF；仅替换 DiT，仍需官方 TE + VAE）

| 仓库 | 文件 → 体积（实测自仓库列表） | 12GB 可行性 | 备注 | 等级 |
|---|---|---|---|---|
| **Abiray/MiniMax-Music3-GGUF**（2026-08-13） | `F16` 4.98 / `Q8_0` 2.70 / `Q6_K` 2.12 / `Q5_K_M` 1.79 / `Q4_K_M` **1.49** / `Q3_K_M` 1.16 GB | ✅ Q4_K_M（8–10GB 卡推荐）、Q5_K_M 亦可；Q8_0 ≈ 官方 int8 但更大 | 仓库自述：Q8_0 «near-lossless (recommended)»；Q3_K_M «may introduce audible softening»（无独立听测） | `[社区]` |
| molbal/Minimax-Music3-GGUF | DiT `BF16` 4.64 / `Q8_0` 2.52 / `Q8_CR` 2.38 / `Q4_0` **1.39** | ✅ | 配 molbal fork `ComfyUI-GGUF` | `[社区]` |
| ChrisColeTech/minimax-music3-GGUF | DiT Q8_0 2.70 + TE Q8_0 8.88 | ✅ | 5090 32GB 20s 歌 ≈2.3min、峰值 9.7GiB（含首载，AR 反量化开销大） | `[社区实测]` |
| Serveurperso / scragnog（mm3 线，非 ComfyUI） | 13 档 Q2~Q8 + MXFP4/NVFP4；Serveurperso `Q4_K_M` 1.39GB | 另有引擎 | 进 MiniMax Music3 Studio（minimaxmusic.cpp） | `[社区]` |
| audio-cpp（五组件线，非 ComfyUI） | `transformer_q4_k` 1.40 / `transformer_q8_0` 2.61 / `transformer_q4_0` 1.40 GB | 另有引擎 | audio.cpp 推理；ComfyUI 装不进去 | `[社区]` |

- 体积核实：**与任务给出的「Q8_0 / Q5_K_M / Q4_K_M / Q3_K_M」量级一致（2.70 / 1.79 / 1.49 / 1.16 GB）**；其它仓库 Q2_K 量级 0.9–1.0GB（vllm.cpp 调研），但 Q2 无质量数据。
- ComfyUI-GGUF 装载 DiT = `Unet Loader (GGUF)`；旧版 loader 可能需把 `minimax_music3` 加进 `IMG_ARCH_LIST` `[社区]`。

### 2.3 文本编码器（8B 全局 LLM）的量化档位

| 线 | 文件 | 体积 | ComfyUI 可用 | 说明 | 等级 |
|---|---|---|---|---|---|
| 官方 | `te_pruned_int8_convrot` | 8.57 GiB / 9.20 GB | ✅ | 默认 | `[官方]` |
| 官方 | `te_pruned_bf16` | 16.71 GB | ✅（不可行） | 16GB 实测掉速 2.5× | `[社区实测]` |
| **audio-cpp**（五组件线） | `language_model_bf16` 17.2 / `q8_0` **9.89** / `q4_k` **7.18** / `q4_0` **6.01** GB | 见左 | ❌ | `[社区]` |
| audio-cpp 附属 | `rvq_depth_decoder` bf16 1.29 / q8_0 714MB / q4_k 406MB；`condition_encoder` 101MB；`vocoder` ≈217MB | — | ❌ | 条件编码器/声码器是 bf16/fp32 GGUF，**体积与 safetensors 相同（不省）** | `[社区]` |
| Serveurperso（mm3 线） | LM `Q8_0` 9.13 / `Q6_K` 7.05 / BF16 17.17 GB | — | ❌ | Studio 档位：Quality 12.8GB / Balanced 9.8GB / Light 7.7GB / Minimal Q3_K_M 6.5GB | `[社区]` |
| **molbal（ComfyUI 线）** | `TE_pruned_Q8_0` 8.93 / `Q8_CR` 8.49 / **`Q4_0` 5.38 GB** | ✅（需 fork 的 `CLIP Loader (GGUF)`） | 目前唯一公开的 ComfyUI 线 TE GGUF；**无 12GB 实测/质量数据** | `[社区]`/`[不确定]` |
| **3-trit MLQT** | `text_encoder_3trit_0skip_mlqt` **3.56 GB** | 自定义节点 | 加载还原 dense fp16 | `[社区]` |
| deAPI 单包 | int8 三件套 11.9GB（含 TE 9.2） | ✅ | 与官方逐字节相同 | `[社区]` |

- **有没有比 q4_0 更小的（3bit/2bit）？** —— **无公开的 GGUF 3bit/2bit 8B TE**（audio-cpp 止步 Q4_0；Serveurperso/scragnog 的 Q2/Q3 主要覆盖 LM 主档）。已知最小：**MLQT 3-trit 3.56GB**（需自定义节点、还原 fp16）；其次 **molbal Q4_0 5.38GB**（ComfyUI 线、未验证）。`[社区]`
- **deAPI int8 单包**（`deAPI-ai/minimax-music3-11b-int8`，HF 2026-09-22）：TE 9.2 + DiT 2.5 + DAV 0.217 = **11.9GB**，**与 Comfy-Org 三文件逐字节相同（SHA-256 在 MANIFEST）**；声称 pinned host memory 分阶段换入，≤3min 歌峰值 ~8–10 GiB，**要求 ≥32GB RAM** `[社区]` → 28GB 本机不占优（RAM 门槛冲突）。

### 2.4 3-trit MLQT（`jayPark777/MiniMax-Music-3-3Trit-MLQT` v1.1a，2026-08-26）

| 项 | 内容 |
|---|---|
| 体积 | **4.43 GB**：DiT 0.67（原 4.58 的 14.7%）+ TE 3.56（原 8.57 的 41.6%）+ VAE 0.20 无损 `[社区]` |
| 方式 | 3 值 {−1,0,+1}、2-bit 打包×4/字节 + 每块 F16 scale；Dual-Block 路由：BLK32（音频/attention 路径，精细）+ BLK64（FFN/MLP 大矩阵，超轻）；norm/bias/embed/head/tokenizer 原 dtype 保留 |
| 关键陷阱 | 自定义节点 `ComfyUI-MiniMaxMusic3-MLQT` **加载时还原为 dense fp16** 走既有推理路径 → 显存/内存占用≠4.43GB，省的是**磁盘**；低显存仍需 offload |
| 实测 | RTX 3060 12GB + 低显存 offload：60s 歌 **AR ≈27分48秒** + DiT 25 步 ≈2分30秒 + VAE（作者自述「空闲 VRAM ≥11GB 会显著缩短」，未给数） |
| 质量 | 第三方工具审计：tokenizer dtype 保留 PASS、int8 反量化 cosine 0.999956、打包字节数学 PASS；**无听感/转写对比** |
| 12GB 结论 | ❌ 不实用（磁盘最小档 4.43GB 可选，但不作稳健档/质量档） |

### 2.5 audiyo（Python 库，非 ComfyUI）

| 项 | 内容 | 等级 |
|---|---|---|
| checkpoint | `TeamAudiyo/Minimax-Music3-GGUF`（仅 **DiT** 为 GGUF 量化，默认 `q4_k_m` 1.49GB；可选 `q3_k_m / q4_k_m / q5_k_m / q6_k / q8_0 / f16`）；另可载 `MiniMaxAI/MiniMax-Music3` 全 bf16（~20.6GB sequential / LLM 8-bit 时 ~10.3GB） | `[社区]` |
| 默认内存口径 | 「**约 9–10 GB 空闲 VRAM + 14–16 GB 系统内存**（15GB 卡可跑）」；「8B LLM、DiT、vocoder **顺序换入换出**，6GB 卡可跑默认 q4_k_m」 | `[社区]` |
| memory_mode 4 档 | `performance`（不 offload / 全 attention / 不切 VAE）· `balanced`（模型 CPU offload，默认）· `low`（顺序 offload + VAE slicing）· `minimal`（+ attention slicing + VAE slicing/tiling） | `[社区]` |
| 公开 VRAM 表 | **只有 Stable Audio Open（T4）表**：balanced 5.86 / low 4.20 / minimal 3.10 GB —— **不是 MiniMax 的数** | `[社区]` |
| 「sequential offload 峰值 <4.5GB」 | **官方 README 未见此数**（应为社区另一口径/推断）→ `[不确定]`；可确认的是「6GB 卡可跑 q4_k_m」 | `[不确定]` |
| 耗时 | **无 MiniMax 计时公开** | `[不确定]` |

### 2.6 diffusers（官方 ModularPipeline）offload 三档

| 档 | 显存 | 做法 | 备注 | 等级 |
|---|---|---|---|---|
| 全量 bf16 | **< 24 GB** | 单卡常驻 | diffusers 布局 28.5GB 磁盘（language_model 17.17 / transformer 9.73 F32 / rvq 1.29 / vocoder 0.217 / cond 0.101） | `[官方]` |
| 自动 CPU offload | **~22 GB** | `ComponentsManager.enable_auto_cpu_offload` | 官方 low-VRAM 示例 1 | `[官方]` |
| **group offloading** | **8 GB** | `apply_group_offloading(pipe.language_model, onload_device=cuda, offload_type="leaf_level", use_stream=True)` | 官方 low-VRAM 示例 2；**慢** | `[官方]` |

- **性能坑（重要）**：diffusers issue #14486 实测指出「**对 AR LLM 做 per-layer group offload 每帧要重新流式读 16.4GB**」；且 AR 阶段本身是内存带宽瓶颈（~23GB 权重读/帧）。所以 8GB group-offload 路线是「能跑 ≠ 能用」。`[社区实测]`
- 同 issue：4090 20s 歌 warm bf16 参考 50.5s/首 → 优化后 17.7s/首（批处理 CFG、lm_head 切片等 quality-neutral 改动）；DiT 按固定 200 帧 chunk 窗口运算（per-step 形状与时长无关，60s 参考 denoise 29.36s ≈ 3.12× 的 20s 9.41s → 纯 chunk 数线性）。`[社区实测]`
- 另有实测：3060 12GB + auto CPU offload + leaf_level stream → 显存 ~4.9GB，**10 秒音频 ≈ 9 分钟**（冷加载 ~6min + offload 配置 4–9min CPU 阶段）`[社区实测]`。

### 2.7 其它路线（对照，不入矩阵主档）

| 路线 | 磁盘 | 备注 | 等级 |
|---|---|---|---|
| modulsx Turbo-FP8（社区） | TE fp8 8.48 + DiT fp8 2.46 + 8-step LoRA 0.18 GB | 自报 4090 190s 歌：INT8 基线 ~895s/16GB → FP8 315s/11GB → 全栈 233–245s/11.5GB；**基线数远差于 16GB/5080 实测（172s 歌 195s），归因偏差嫌疑大、校准 WIP** → 仅 A/B 质检后实验用 | `[不确定]` |
| minimaxmusic.cpp / Studio（5 档） | Full 28.6 / Q8 12.8 / Balanced 9.8 / Light 7.7 / Minimal 6.5 GB | 12GB 卡 3min 歌 ≈15min（30 天装机均值）；YuE2-Studio 实测 Minimal 档峰值 VRAM 8.8–9.3GB、内存 4.4–4.7GB（3.2s 短文） | `[社区实测]` |
| llama.cpp（ggml-org，2026-11-17） | Q8_0 9.1GB + mmproj 6.6GB | 未测；llama-tts 第二条运行时，不进 ComfyUI | `[社区]` |
| audio.cpp（五组件） | 默认 Q4/Q8/Q4 组合 8.45GB | RTX 5090 实测（30s 歌 / 30 步）：默认组合 **RTF 0.738（1.35× 实时）峰值 9.8 GiB**；全 Q8 **RTF 0.832 峰值 13.4 GiB** | `[社区实测]` |

### 2.8 「pruned」到底是什么剪枝

- **不是神经元剪枝，是词表/输出层行剪枝（无损）**：Comfy 重打包把 embedding 与 lm_head 里「只给文本 prefill 用的、甚至永远用不到」的行裁掉，**−1.6GB**；并把纯文本 embedding（`embed_tokens_prefill` [151675, 4096]）与音频码 embedding（`embed_tokens_audio` [16384, 4096]）**拆成两个独立张量**，让显存管理器能在 prompt 处理完后立刻换出大文本表。`lm_head_pruned` 只保留 `[AUDIO_END] + 16384 码行`（[16385, 4096]）。
- **质量影响 = 无**（只删未用行）；「pruned 文件是更好的文件」`[社区]`（instasd 2026-08）+ Comfy-Org 张量头核对 `[官方]`。

---

## 三、12GB 显存 + 28GB 内存 的「档位 × 时长 × 耗时」矩阵

### 3.1 实测锚点（矩阵推算的全部依据）

| # | 设备 / 配置 | 结果 | 来源·日期·等级 |
|---|---|---|---|
| A1 | RTX 5080 **16GB** / 64GB / ComfyUI 0.38 / fp16 DiT + int8 TE / 30 步 / tiled | 60s cap（截 60s 歌）**75.0s**；120s cap 短歌词（~41–45s 歌）**58.2s**；300s cap 长歌词（~172–177s 歌）**199.2s**；峰值 VRAM 15.4–15.5GB（含桌面 1.6–2.8GB）；**RAM 只增 2–5GB** | vram16，2026-11-18 `[社区实测]` |
| A2 | 同上 / **int8 DiT** + int8 TE / 30 步 | ~45s 歌 **49.3s**；~172s 歌 **194.7s**；15 步 41.3s（−16%）；峰值 14.4–15.4GB；分阶段：AR ≈ 50 帧/秒（≈0.5× 实时），DiT ≈ 0.5–0.6× 实时 | 同上 `[社区实测]` |
| A3 | 同上 / fp16 DiT + **bf16 TE（15.9GB 溢出）** | ~47s 歌 **143.4s**（首跑 231.6s）；AR 掉到 ~10 帧/秒（1/5 速）→ 证明「溢出即 2.5× 慢」 | 同上 `[社区实测]` |
| A4 | RTX 5070 Ti 16GB，`--reserve-vram` 限可用显存 / int8 + tiled / 60s 歌 | **11GB 可用 → 66s**；8GB → ~3min；6.5GB → ~4min；**三档输出逐字节一致** | Music3-Presets，2026-08-15 `[社区实测]` |
| A5 | RTX 4070 Ti **12GB** / int8 套件 / 120s 歌 | 峰值 **~10–11GB VRAM**（时间未单列） | airadio，2026-08-21 `[社区实测]` |
| A6 | RTX 3060 **12GB** / int8 / CUDA graphs on / 120s 歌 | 总 **538.8s** = AR 142.7 + DiT 143.6 + **DAV 251.9（作者注 3060 上 DAV 异常，排查中）**；去 DAV 异常约 296s | ComfyUI PR #15570，2026-08-13 `[官方]`（*同源 tiers note 引用*） |
| A7 | RTX 5060 **8GB** / int8 / 120s | **1096.2s**（AR 913.3 = 严重换页）→ 8GB 不推荐 | 同上 `[官方]` |
| A8 | RTX 5090 32GB / int8 / 120s | 87.7s（Linux） / 137.0s（Windows） | 同上 `[官方]` |
| A9 | RTX 4090 24GB / fp16 DiT 4.91 + pruned int8 TE 9.2 + DAV / 100s cap（86s 歌→54.5s 歌）/ 30 步 1.7 euler-simple | 首跑 **182.9s**（含 U 盘 44MB/s 慢加载）峰值 **20.4GB**；驻留后 **52.2s** 峰值 **16.9GB** | promptif.fr，2026-10-11 `[社区实测]` |
| A10 | RTX 3060 12GB / 3-trit MLQT + 低显存 offload | 60s 歌：AR ≈27:48 + DiT 25 步 ≈2:30 + VAE | jayPark777，2026-08-26 `[社区实测]` |
| A11 | RTX 3060 12GB / diffusers auto CPU offload + leaf_level stream | 显存 ~4.9GB；**10s 音频 ≈9 分钟** | masterball-w，2026-08-16 `[社区实测]` |
| A12 | 多机 / minimaxmusic.cpp 12GB 档 | 3 分钟歌 ≈15 分钟（30 天装机均值） | MiniMax Music3 Studio，2026-11-15 `[社区实测]` |

**推断规则**（用于矩阵中标「推断」的格）：4070（504 GB/s，~29 TFLOPS fp16）≈ 5080（960 GB/s）的 0.52–0.58×，≈ 3060（360 GB/s）的 1.4×，≈ 5070 Ti（896 GB/s）的 0.6×；12GB 卡相对 16GB 多 ~1–2GB 溢出（按 A3 的「溢出即掉速」做 1.1–1.3× 惩罚）。**4070（非 Ti）12GB 无任何公开实测 → 所有含 4070 的格都是推断**。

### 3.2 矩阵（格式：峰值 VRAM ｜ 系统内存总值 ｜ 耗时(分钟) ｜ 依据）

> 时长 = **成曲目标时长**。重要口径：`max_duration` 只是**上限**，实际长度由 AR 按歌词长度/早停决定（短歌词 + 120s cap → 实测只出 41–45s；长歌词 30 行 + 300s cap → 172–177s）`[社区实测]` vram16。因此「300s」= 长歌词撑满上限；若歌词短，请按实际输出时长折算。

| 档位（磁盘） | 30s | 60s | 120s | 300s（长歌词） |
|---|---|---|---|---|
| **① 官方 INT8 套件**<br>int8 DiT 2.50 + pruned int8 TE 9.20 + DAV 0.217（11.9GB）<br>tiled_decode **on** | 10.5–11.2G｜17–20G｜**1.0–1.6**｜推断（5070Ti@11G：60s≈66s ÷2） | 10.5–11.5G｜18–21G｜**1.6–2.4**｜推断（A1/A2×1.8 ×1.1–1.3 溢出；A5 峰值实测） | 10.8–11.5G｜19–23G｜**3.2–5.0**｜推断（A6 去 DAV ≈296s ÷1.4 ≈211s；A2 125s×1.8） | 11.2–11.8G｜21–26G（**逼近上限**）｜**9–15**｜推断（~2.5×实时@3060 ÷1.4 + 长歌内存压力；tiled on 必开） |
| **② GGUF DiT Q4_K_M + 官方 TE**<br>DiT 1.49 + int8 TE 9.20 + DAV（10.9GB） | 9.8–10.8G｜16–19G｜**1.1–1.7**｜推断（比①少 ~1GB 溢出，DiT GGUF 逐层反量化略慢 → 总差 ≤±10%） | 9.8–10.8G｜17–20G｜**1.8–2.6**｜推断 | 10.2–11.2G｜18–22G｜**3.4–5.2**｜推断 | 10.8–11.5G｜20–25G｜**10–16**｜推断 |
| **③ GGUF DiT Q8_0 + 官方 TE**<br>DiT 2.70 + int8 TE 9.20 + DAV（12.1GB，>①） | 11.0–11.8G｜18–21G｜**1.3–2.1**｜推断（溢出比①多 ~0.2GB，反量化无 ConvRot 快路径 → 不划算） | 11.0–11.8G｜19–22G｜**2.1–3.1**｜推断 | 11.2–12.0G｜20–24G｜**4.0–6.0**｜推断 | 11.5–12.0G｜22–27G（**边缘**）｜**11–18**｜推断 |
| **④ 3-trit MLQT**（4.43GB；含 TE 3.56）<br>自定义节点，**加载还原 dense fp16**，offload 开 | 4.9–10.5G｜22–26G｜**10–16**｜推断（A10 线性缩放） | 4.9–11G｜23–27G（**边缘**）｜**20–30**｜**实测 A10**（AR 27:48 + DiT 2:30） | 5–11G｜24–28G+（**超 28 风险高**）｜**40–60**｜推断 | 5–11G｜25–28G+（**易超**）｜**100–150**｜推断 |
| **⑤ deAPI int8 单包**<br>11.9GB（与①**逐字节相同**） | 同①，但 **RAM 要求 ≥32GB（28GB 不满足）** → 需页面文件兜底/不推荐 | 同①｜RAM 超限风险 | 同①｜RAM 超限风险 | 同①｜不建议 |
| **⑥ audiyo q4**（Python 库）<br>默认 balanced：8-bit LLM + q4_k_m DiT；可选 low/minimal 顺序卸载 | 9–10G（low/minimal 5–6G）｜16–21G｜**1.3–2.5**｜推断（无 MiniMax 计时） | 9–10G（5–6G）｜16–21G｜**2.2–4**｜推断 | 9–10G（5–6G）｜17–22G｜**4.2–7.5**｜推断 | 9–10G（5–6G）｜17–22G｜**12–22**｜推断 |

**矩阵备注**
- ④ 的括号内 VRAM 是「低显存 offload 开（~4.9GB）/ 空闲 VRAM 足（~11GB）」两端；作者称 ≥11GB 空闲会显著缩短，但 AR 仍是瓶颈，且解包后 RAM 峰值最高 → 28GB 机上是**最不适合**的一档。
- ③ GGUF Q8_0 的「near-lossless」无独立听测；在 12GB 上它比官方 int8_convrot **更大更慢**（ConvRot int8 无逐层反量化开销）→ 不建议。
- ② 的 GGUF Q4_K_M 是否真的比①快/慢无 12GB 实测；tiers note 提醒「4bit 落在 DiT 体量小、风险主要在 TE（歌词咬字）」→ 这里 TE 仍用官方 int8，风险可控。
- ⑤ 的 11.9GB 与①是同一套文件（MANIFEST SHA-256 对齐），差异只在换入策略与 RAM 声明 → 矩阵里不必重复计性能。
- 所有含 300s 的格：**tiled_decode 必须 on**；无 tiled 的 300s VAE decode 在 12GB 会 OOM（社区 7 报错帖明确「最后解码崩」）`[社区]`。

---

## 四、稳健级三档 + 降内存手段 + 页面文件

### 4.1 三档建议（RTX 4070 12GB / 28GB RAM / D 盘 177GB）

| 档 | 量化方案 | 时长上限 | 预期峰值 VRAM | 预期系统内存（总） | 预期耗时 | 磁盘 | 纪律 |
|---|---|---|---|---|---|---|---|
| **保守档 `safe`**（最稳不换页） | **GGUF DiT Q4_K_M 1.49 + 官方 pruned int8 TE 9.20 + DAV 0.217**（10.9GB）；若愿意冒烟验证，可换 **molbal TE Q4_0 5.38 + DiT Q4_0 1.39 = 7.0GB 全驻留** | **≤ 90s**（推荐 30–60s 起步） | 9.5–10.8GB（全驻留方案 ~8–9GB） | 16–20GB | 60s ≈ 1.8–2.6min；30s ≈ 1.1–1.7min | 10.9GB（或 7.0GB） | tiled on；关浏览器；单任务 |
| **均衡档 `std`（推荐默认）** | **官方 INT8 套件**（int8 DiT 2.50 + pruned int8 TE 9.20 + DAV 0.217 = 11.9GB） | **≤ 120s**（激进 180s） | 10.5–11.5GB | 18–23GB | 60s ≈ 1.6–2.4min；120s ≈ 3.2–5min | 11.9GB | tiled on；关浏览器；先 30s 冒烟再上 120s |
| **质量档 `hq` / `max`** | `hq`：官方 INT8 套件 + **tiled off（≤60s）** 或 DiT 换 fp16（4.58，≤90s）；`max`：官方 INT8 套件 + 长歌 | `hq` ≤ 90s；`max` **120–300s**（长歌词） | 11–12GB（紧）/ 11.5–11.8GB | `hq` 20–25GB；`max` **21–26GB** | `hq` 比 std +15–35%；`max` 300s ≈ 9–15min | 13.5–14GB（fp16 DiT） | `max`：页面文件 32–64GB + 关浏览器 + 单任务；`hq` 的 fp16 DiT 收益有限（int8 转写逐字同） |

> 为什么「质量档」不主推 fp16 DiT：vram16 实测 172s 长歌词下 fp16 与 int8 DiT **转写结果逐字相同**，int8 DiT 反而让出声阶段快 20–30%；12GB 上换 fp16 多 ~2GB 溢出，只会更慢。

### 4.2 降内存/降 VRAM 手段清单

1. **`tiled_decode` 开**（`VAEDecodeAudioTiled`，`tile_size=1536` / `overlap=64`）：官方模板 `ComfySwitchNode(switch="tiled_decode")`；**长歌必开**；代价 = 略慢 + 边界接缝极小风险 `[官方]`。
2. **别用 bf16 TE**：16.7GB 在 16GB 卡实测溢出即掉到 10 帧/秒（2.5× 慢）；12GB 会更糟且挤爆 28GB RAM `[社区实测]`。
3. **压缩 8B TE（要先把关）**：
   - ComfyUI 线：molbal `TE pruned Q4_0` **5.38GB**（+ DiT Q4_0 1.39 → 权重 7.0GB 可全驻留 12GB；**AR 逐 token 反量化速度与 4bit 咬字质量零公开数据**，只能当 `safe` 回退档、需 30s A/B 听感）`[社区]`/`[不确定]`；
   - 注意：**audio-cpp 的 `language_model_q4_k` 7.18GB 装不进 ComfyUI**（五组件线，独立运行时）；
   - MLQT TE 3.56GB 虽小，但还原 fp16、实测慢一个量级 → 不选。
4. **`max_duration` 限死 + 歌词别写太长**：实际长度由歌词与 AR 早停决定；短歌词 + 60s cap 是最省时的「健壮默认」。
5. **ComfyUI 启动参数**：`--lowvram` / `--novram`（极端）/ `--reserve-vram N`（给 Windows 桌面留 VRAM，防 TDR/驱动重置；5070 Ti 限显存实验就是用这个做的）；**保持 CUDA graphs 开**（关掉 5090 120s 歌 87.7→287.5s，Windows 137→562s）`[官方]`。
6. **steps 30 → 15**：vram16 实测总耗时 −16%（41.3s vs 49.3s），转写匹配相近；**听感未评** → 仅作速度应急，不进默认 `[社区实测]`/`[不确定]`。
7. **turbo 8-step LoRA / FP8（社区）**：校准 WIP、单源基准、基线归因可疑 → 仅 A/B 后实验用。
8. **进程卫生**：跑前关浏览器（Chrome 多标签常吃 3–6GB，是唯一能把 std 推过 28GB 的常见因素）、关其它 GPU 应用；模型放 NVMe/SSD；每次只跑单任务（vram16 记录到同机并发训练把 RAM 拉高 ~17GB）。
9. **别在跑歌时并发别的模型/训练**；若出现 ComfyUI「Reconnecting」或系统呆滞 → 立即停手降档（社区共识「卸载 8B 规划器建议 ≥32GB RAM」，28GB 低于保守线，但 16GB 卡全驻留实测 RAM 只增 2–5GB → 28GB 可行但无余量）`[社区实测]`。

### 4.3 Windows 页面文件（建议）

- **建议**：在 D 盘（177GB 空闲、SSD）设**固定 32768–65536 MB**（或「系统管理」，确保提交上限 ≥ 40GB）；不要留在 C 盘默认小值。**系统内存 28GB + 12GB 卡必有 1–2GB 权重溢出**，长歌阶段 RAM 可能摸到 26GB+，页面文件是防「硬 OOM / CUDA OOM / ComfyUI 被杀」的最后一道兜底（有页面文件 ≠ 应该换页：若频繁换页仍要降档）。
- **等级**：`[推断]` 工程建议（无官方 MiniMax/ComfyUI 页面文件口径）；依据来自 vram16 记录的 RAM 峰值（该机 64GB，基线 27–30GB，含并发任务最高 36.8GB）与社区「≥32GB RAM」共识。

---

## 五、ComfyUI MiniMax Music 3 节点与参数（核实）

> 来源：ComfyUI docs `tutorials/audio/minimax/minimax-music-3`（页面更新 2026-11-13，webfetch 成功）+ Comfy-Org/workflow_templates `audio_minimax_music_3.json` 模型表 + 模板/蓝图解析（ComfyUI-Agent-Kit audio.md、Keys-Wasserman PR #45）+ vram16 实测 JSON。

**节点链**（官方模板子图 `Text to Music (MiniMax Music 3)`）：

```
CLIPLoader(type="minimax") ─→ MiniMaxMusic3TextEncode(clip, caption, lyrics, seed, max_duration, cfg_scale, top_k)
     ├─[0] CONDITIONING → KSampler.positive ；同条件 → ConditioningZeroOut → KSampler.negative
     └─[1] FLOAT seconds → EmptyMiniMaxMusic3LatentAudio(seconds, batch_size=1)
UNETLoader ─→ KSampler(seed, steps=30, cfg=1.7, sampler_name="euler", scheduler="simple", denoise=1.0)
VAELoader(dav) ─→ VAEDecodeAudio ｜ VAEDecodeAudioTiled(tile_size=1536, overlap=64) ─→ ComfySwitchNode(switch=tiled_decode) ─→ SaveAudioAdvanced(mp3, V0)
```

| 节点 / 参数 | 实际名 / 默认值 | 说明 | 等级 |
|---|---|---|---|
| 文本编码节点 | **`MiniMaxMusic3TextEncode`** | 输入：`clip` `caption` `lyrics` `seed` `max_duration` `cfg_scale` `top_k`；输出：`conditioning` + `seconds`（AR 早停后的真实秒数） | `[官方]` |
| 空 latent 节点 | **`EmptyMiniMaxMusic3LatentAudio`**（`seconds` `batch_size`） | `seconds` 必须接编码器的 `[1]`；**手填 widget 无效**（被连线覆盖） | `[官方]` |
| `max_duration` | 模板 **60s**；节点/模型上限 **约 300s**（docs「about 300 seconds / 5 minutes」）；蓝图/App 实测**硬上限 360s（9000 帧 @ 25fps）**，截图范围 10–360s | 只是上限，实际时长由 AR 决定 | `[官方]`（300 vs 360 为口径差 `[不确定]`） |
| `seed` | 模板用单 Seed 节点同时喂 TextEncode 与 KSampler | 固定 seed 可整曲复现（同 seed 同长度） | `[官方]` |
| `cfg_scale` / `top_k`（编码器） | 代码默认 **1.5 / 50**；模板与 vram16 实测用 **1.7 / 50** | AR 阶段拨盘；与 KSampler.cfg 是两个独立 dial（模板恰好都 1.7） | `[官方]`+`[不确定]` 默认值 |
| `steps` | **30** | <20 明显掉质量；>40 收益递减；15 步实测 −16% 总耗时 | `[官方]`+`[社区实测]` |
| `cfg`（KSampler） | **1.7** | **必须保持低值**（画图那套 7–10 会炸音）；两处 cfg 保持一致 | `[官方]`+`[社区]` |
| `sampler` / `scheduler` / `denoise` | `euler` / `simple` / `1.0` | 文生音乐固定 | `[官方]` |
| `tiled_decode` | docs 作为工作流控制项；模板实现 = `ComfySwitchNode` 在 `VAEDecodeAudio` 与 `VAEDecodeAudioTiled` 间切；tiled 参数 **1536 / 64** | 低显存 / 长歌必开；高显存关掉质量最佳 | `[官方]` |
| 模型加载器 | `UNETLoader`（Load Diffusion Model）、`CLIPLoader`（`type="minimax"`，可选 `device=cpu`）、`VAELoader`；GGUF 用 `Unet Loader (GGUF)` / `CLIPLoader (GGUF)` | 文件名不要改（节点按名索引） | `[官方]`/`[社区]` |
| 版本要求 | ComfyUI **≥ 0.33.1**（原生节点 + CUDA graphs；部分教程写 0.31/0.33.0 起）；实测稳定 0.38+ | 模板库 Audio → MiniMax Music 3 | `[官方]` |
| 输出 | `output/audio/audio_minimax_music3.mp3` | 实测多为 44.1kHz（官方文档写 32kHz）`[不确定]`；契约按「≥32kHz 立体声」留余量 | `[官方]`+`[社区]` |

**适配器参数映射（人类要求的「是否量化 / 档位 / 时长」做成参数）**：

```
--quant {int8 | gguf-q4 | gguf-q8 | fp16 | fp8 | mlqt}  → 三件套文件路径 + loader 节点（UNETLoader / Unet Loader (GGUF) / MLQT Direct Loader）
--duration <10..360>  → MiniMaxMusic3TextEncode.max_duration（>360 上层拒绝）
--seed <int>          → TextEncode.seed + KSampler.seed（同源）
--steps <int>         → KSampler.steps（默认 30）
--cfg <float>         → KSampler.cfg（默认 1.7）；--ar-cfg → TextEncode.cfg_scale（默认 1.5，模板 1.7）；--top-k（默认 50）
--tiled-decode {on|off} → ComfySwitchNode.switch（长歌/低显存强制 on）
--te-device {gpu|cpu} → CLIPLoader.device（内存紧张时 cpu）
```

**纯器乐（instrumental）**：✅ 支持。
- 方式 A：lyrics 只写段落标签、不写歌词行（如 `[Intro]\n[Verse]\n[Chorus]\n[Outro]` 或 `[Instrumental]`）→ 器乐；`[Instrumental]`/`[Solo]` 是官方列出的结构标签 `[官方]`。
- 方式 B：caption 的 **Vocal Details 写「Instrumental; no vocals.」/「No vocals」**（官方补全 skill 的器乐写法）；lyrics 留空在「Prompt LLM 补全」模式下会被写成器乐（Prompt enhancement Off 且 lyrics 空 → 器乐）`[社区]`。
- 器乐也要写「发展过程」（情绪/乐器进入/起伏/收尾），不要只写「氛围纯音乐」`[社区]`。

**中文歌词注意点**：
- 中文歌词**可以直接写**（社区预设包实测「中文演唱效果很好」；日文 vram16 转写 68–97% 匹配）`[社区]`；Caption 仍建议英文结构化三段（Global Metadata / Vocal Details / Arrangement）`[社区]`+`[不确定]`（是否「只认英文」无官方声明）。
- **段落标签独占一行、每行一个、只写方括号标签**（`[Intro] [Verse] [Pre-Chorus] [Chorus] [Post-Chorus] [Bridge] [Instrumental] [Solo] [Outro]`）；**模型不会把标签唱出来**；歌词正文只传情绪，结构全靠标签 `[官方]`+`[社区]`。
- 想重复副歌就**把副歌内容再写一遍**（只重复 `[chorus]` 标签不够）；**结尾写 `[Outro]` + 一行可唱的歌词**，让歌曲能自己收束；一行别写成散文长句，按可演唱短语拆行 `[社区]`。
- 音色/混音/乐器职责写在 Caption，不写进歌词框 `[社区]`。

---

## 六、新增候选：ACE Music v1 Flash / Magenta RealTime 3（是否值得写进笔记）

| 项 | **ACE Music v1 Flash**（2026-12-11） | **Magenta RealTime 3**（2026-12-07/08） |
|---|---|---|
| 是什么 | 2B 循环 Transformer（Qwen3.5-2B 改造）+ 2B DiT + 音频解码器，文本（+可选歌词）→ 整曲 | 2.3B 全双工 **音频→伴奏** 模型（实时跟随演奏/哼唱），**不是**文本生成整曲 |
| 时长/规格 | 单次最长 **10 分钟**，48kHz 立体声，30 种语言，可器乐（歌词空） | 40ms 帧、25Hz、48kHz 立体声；320ms 前瞻；离线用 `duration_sec`（默认 10s，掩码输入） |
| 本地/ComfyUI | ✅ ComfyUI 原生（PR 18379，模板 `audio_ace_music_flash.json`，Comfy-Org `ace_music_v1_flash_int8_convrot.safetensors` **6.92GB** 放 checkpoints）；独立 app 约 13GB 磁盘，8GB 显存起（INT4 LM） | ❌ 暂无 ComfyUI 节点；Apple Silicon MLX 引擎实时 / audio.cpp GGUF（F16 & Q8_0）离线；9.5GB safetensors |
| 许可 | 代码 Apache-2.0；权重 **ACE Music v1 Flash Community License**：**允许商用**，年收入 > 50 万美元 30 天内书面告知；作为对外音乐生成服务提供需另行许可 | 权重 **CC BY 4.0**（商用允许，署名）；代码 Apache 2.0 |
| 速度/质量 | 官方：5090 3 分钟歌 ≈24s（3:40 歌 55s，首音 4.4s）；5060 8GB 笔记本 3 分钟歌 ≈103s；ComfyUI 模板 CFG1/15 步：约 15s 计算 / 31s 音频；WildSongBench 总分 83.28（>YuE2 81.19、Suno v6 82.54，仅次 Mureka 9 83.94）；AA 人声榜云端 v1 第一（Elo 1158） | **无音乐质量基准**（技术报告未发）；只有定位性声明「首批低延迟实时伴随开放权重之一」；实时路径仅 Apple Silicon |
| 是否写进备选 | **值得**：作为「量化到稳健级也可退」的**主备选**（2B / 8GB 起 / 10min / 30 语言 / 快 / 商用带条件 / ComfyUI 原生），但**须经本机 A/B 才能替换主基座**；人类已指定 MiniMax Music 3 为主基座 → ACE 只记备选，不改主线 | **仅作「另一类模型」备注**：用途不同（实时伴奏），不能替代整曲生成；不进备选 |

---

## 七、来源清单（URL + 日期 + 置信度）

| # | 来源 | 日期 | 等级/置信 |
|---|---|---|---|
| 1 | https://docs.comfy.org/tutorials/audio/minimax/minimax-music-3 （webfetch 成功） | 更新 2026-11-13 | 高（官方） |
| 2 | https://github.com/Comfy-Org/workflow_templates/blob/main/templates/audio_minimax_music_3.json（检索预览） | 2026-08 起 | 高（官方） |
| 3 | https://huggingface.co/Comfy-Org/MiniMax-Music-3（tree + 文件头；pruned 张量形状） | 2026-08-11 起 | 高（官方） |
| 4 | https://github.com/Comfy-Org/ComfyUI/pull/15570（3060/5060/5090 实测、w4a8、CUDA graphs、−1.6GB） | 2026-08-13 | 高（官方，经 tiers note 转引） |
| 5 | https://vram16.ullu-egg.com/en/models/minimax-music3/ （webfetch 成功：7 组 benchmark、分阶段、RAM 峰、转写） | 2026-11-18 | 高（社区实测，单机） |
| 6 | https://pypi.org/project/airadio/0.2.0/ 与 /0.3.2/（4070 Ti 12GB 10–11GB） | 2026-08-21 | 中高（社区实测，单源） |
| 7 | https://promptif.fr/minimax-music-3-comfyui-licence-prix/（4090 182.9s/52.2s、20.4/16.9GB） | 2026-10-11 | 中高（社区实测，单机） |
| 8 | https://github.com/wwzhifeng/ComfyUI-Music3-Presets（5070Ti 限显存 11G/8G/6.5G 曲线；中文歌词/结构标记） | 2026-08-15 | 中高（社区实测，模拟限显存） |
| 9 | https://huggingface.co/Abiray/MiniMax-Music3-GGUF | 2026-08-13 | 中（社区，无实测） |
| 10 | https://huggingface.co/audio-cpp/MiniMax-Music3-GGUF（LM 4 档 / transformer 3 档 / rvq / cond / voc） | 2026-08-17 | 中（社区） |
| 11 | https://huggingface.co/jayPark777/MiniMax-Music-3-3Trit-MLQT（4.43GB、3060 27:48、审计表） | 2026-08-26 | 中（作者实测+第三方工具审计） |
| 12 | https://pypi.org/project/audiyo/ 与 https://github.com/TeamAudiyo/Audiyo | 2026-09-21 / 09-10 | 中（社区；发布数无 MiniMax 计时） |
| 13 | https://huggingface.co/deAPI-ai/minimax-music3-11b-int8（11.9GB、逐字节、≥32GB RAM） | 2026-09-22 | 中（社区） |
| 14 | https://github.com/huggingface/diffusers/issues/14486（AR group offload 每帧 16.4GB；4090 50.5→17.7s；chunk 线性） | 2026-08-14 | 中高（社区实测，单机） |
| 15 | https://github.com/masterball-w/minimax-music3-workspace-zhCN（3060 12GB：4.9GB、10s≈9min、leaf_level+stream） | 2026-08-16 | 中（社区实测） |
| 16 | https://github.com/timoncool/MiniMax-Music3-Studio 与 https://timoncool.github.io/YuE2-Studio/ （5 档 profile、12GB 3min≈15min、Minimal 8.8–9.3GB/4.4–4.7GB） | 2026-11-15 / 11-20 | 中（社区实测） |
| 17 | https://blog.gitcode.com/619ad855e59f66dbd6f3cd7e8be383d3.html（GGUF 组合/24GB 表、depth q8_0 底线）；/57f373ba…（12GB 报错与三分块解码） | 2026-11-11 / 10-22 | 中低（社区汇总） |
| 18 | https://huggingface.co/modulsx/MiniMax-Music-3-Turbo-FP8（FP8 文件与 4090 基准） | 2026-08-21 | 低中（单源、基线可疑） |
| 19 | https://github.com/slavasexton/comfyui-agent-kit/.../audio.md + https://github.com/Keys-Wasserman/.../pull/45/files（节点名/参数/30-1.7-euler/1536-64/360s） | 2026-10-15 / 11-01 | 中（模板解析二手） |
| 20 | https://comfyui-wiki.com/en/news/2026-12-11-ace-music-v1-flash + https://docs.comfy.org/tutorials/audio/ace-music/ace-music-v1-flash + https://github.com/ACE-Music/ACE-Music-V1-Flash + https://pc.watch.impress.co.jp/docs/news/2164501.html | 2026-12-11~14 | 高（官方 + 媒体） |
| 21 | https://comfyui-wiki.com/en/news/2026-12-08-magenta-realtime-3 + https://magenta.withgoogle.com/magenta-realtime-3 + https://github.com/0xshug0/audio.cpp/.../magenta_realtime_3.md | 2026-12-07~10 | 中高（官方 + 社区） |
| 22 | https://huggingface.co/lvladikov/.../Minimax-Music3/README.md（器乐=只写标签、标签独占一行、[outro] 收束） | 2026-10-07 | 中（社区 README） |
| 23 | https://www.instasd.com/post/minimax-music-3-comfyui-guide（pruned 说明 −1.6GB、三件套体积） | 2026-08 | 中（社区） |
| 24 | G_music_m3_quant_tiers.md（本目录，前序笔记：molbal TE GGUF、PR #15570 细表、tiers 结论） | 2026-12-10 | 参考（同工程内） |

---

## 八、不确定项 / 待本机实测清单

1. **RTX 4070（非 Ti）12GB 无任何公开实测**：矩阵中所有含 4070 的耗时格均为 `[推断]`（由 5080/5070Ti 限显存/3060/4070Ti 锚点折算），误差估计 ±40%。
2. **3060 12GB 的 DAV 251.9s 异常**（PR #15570 作者注「排查中」）：可能让 120s/300s 档的 VAE 解码耗时有数量级波动 → 本机需实测 tiled_decode 的 decode 时间。
3. **GGUF DiT Q4_K_M / Q8_0 与官方 int8_convrot 的相对速度**：无 12GB 同机对照；Q4_K_M 是否真的换页更少、总耗时相当，待测。
4. **molbal TE Q4_0（5.38GB）**：ComfyUI 加载是否成功、AR 反量化速降多少、4bit 咬字质量 → 零公开实测，只能冒烟 + A/B。
5. **MLQT 的「≥11GB 空闲可显著加速」**：无具体数字；解包后 RAM 峰值（约 20GB fp16 权重）在 28GB 机上是否会硬 OOM 未测。
6. **audiyo 的 MiniMax 耗时** 与「sequential offload 峰值 <4.5GB」：均无官方文档支撑。
7. **deAPI「≥32GB RAM」** 与 28GB 机是否真会 OOM（有页面文件时可能可跑）。
8. **输出采样率 32kHz（官方）vs 44.1kHz（多源实测）**：契约按「≥32kHz 立体声」留余量。
9. **中文歌词质量**：仅社区预设包主观「很好」+ 日文转写数据；无中文系统评测。Caption 是否「只认英文」无官方声明。
10. **ACE Music v1 Flash 在 4070 12GB 的实际耗时/显存**：官方只给 5090 / 5060 8GB 数字；6.92GB int8 checkpoint 的 ComfyUI 模板耗时未在 12GB 卡上验证。
11. **FP8 / turbo LoRA 社区基准** 与 16GB 实测互相矛盾，不采信。
12. **静态工作流默认值**：`max_duration` 60（vram16/0.38.0）vs 120（模板参数表）；`cfg_scale` 1.5（代码默认）vs 1.7（模板）→ 适配器一律显式覆写，不依赖默认。
