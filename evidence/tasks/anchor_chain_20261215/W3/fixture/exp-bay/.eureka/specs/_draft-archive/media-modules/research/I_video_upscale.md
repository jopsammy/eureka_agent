# I_video_upscale — 成品超分（视频/图片）外部调研 · 开源方案全景 · 12GB+28GB 档位 · 音轨/帧率工程细节

> **调研日期**：2026-12-15（检索覆盖至 2026-12-14 页面）
> **调研方式**：websearch ×11（中/英）+ webfetch ×1 成功（docs.comfy.org SeedVR2 官方教程 md）；其余均来自搜索结果摘要与搜索结果内摘录的 GitHub / HF / ComfyUI 文档 / 社区实测
> **目标机器**：Windows · RTX 4070 12GB（Ada SM 8.9，fp8 e4m3 原生，**无 NVFP4 原生加速**）· 系统内存 28GB · D 盘 177GB 剩余 · 引擎 = ComfyUI（portable，将装）
> **被测源**：MiniMax H3-Base 成品（480p 档 864×480 / 576p 档 1024×576 / 768p 档 1280×736–1344×768；5s = 124 帧 @24fps；**原生 32kHz 立体声 AAC 音轨**）
> **写入边界**：仅本文件（`D:\视频与音乐产出模块\.eureka\specs\media-modules\research\I_video_upscale.md`）
> **置信度标注**：`[官方]` 模型方/ComfyUI 官方文档或模板 ｜ `[论文]` 论文/会议表 ｜ `[社区实测]` 第三方带设备/日期实测 ｜ `[社区]` 第三方打包/说明（未独立复现）｜ `[推断]` 本文基于上述数据的推算，**未在本机实测** ｜ `[不确定]` 源冲突或单一低可信源 ｜ `[查不到]` 未检索到
> **口径提示**：文中「每帧耗时」多来自不同分辨率/批大小/显卡，**不可直接横比**；已尽量标注测试条件。

---

## 〇、结论速览（TL;DR）

| 问题 | 结论 | 等级 |
|---|---|---|
| 主推荐 | **FlashVSR v1.1（Tiny Long / fp16 + tiling + sparse-sage）** —— Apache-2.0 可商用；12GB 卡**实测 56s 完成 124 帧 2x（→1664×960）**，含音频透传；时序一致、保真克制，对 H3 这类已较干净、运动幅度中等的 AIGC 480p 成品最适配 | `[社区实测]`+`[官方]` |
| 备选 / 高画质 | **SeedVR2 3B INT8/FP8**（ByteDance，Apache-2.0）——细节重塑更强（对「糊到 480p 且脸部失细节」的片段更优）；12GB 需 VAE tiling + batch 5（可加 BlockSwap），实测 6.3–6.5GB 峰值显存，**2.3s/帧（高端 16GB 卡限 12GB 时）→ 124 帧约 4.8 分钟；4070 推断 6–10 分钟** | `[社区实测]`+`[推断]` |
| 「hq」档 | SeedVR2 **7B FP8（8.2GB）+ BlockSwap(16–20)+VAE tiling**：显存 5.2–10.5GB 但**系统内存要 ~17.9GB**（28GB 可承受但吃紧）；约 3.7s/帧（同测试机）→ 124 帧 ~7.7 分钟（4070 推断 10–15 分钟）。7B FP16（16.5GB）12GB 不可行 | `[社区实测]`+`[推断]` |
| 不可行 / 不选 | **VEnhancer**（单卡 A100 80G 起步、6s 视频 40–50 分钟、无 LICENSE 文件→不可商用）；**Upscale-A-Video**（S-Lab 非商用 license、30 步、峰值 ~18.4GB、0.12fps）；**Real-CUGAN**（bilibili，动漫向，license 不明→商用需核实）；**Topaz**（$299/年，仅作对照）；**SparkVSR 5B / DOVE / STAR / SwiftVR / LiteVSR** 等 2026 新研究件（生态未成熟 / 权重继承 CogVideoX 等许可不确定 / 显存需求未验证） | 见 §二 |
| 最轻量兜底 | **ffmpeg lanczos/zscale**（0 权重、~2–5s）或 **realesrgan-ncnn-vulkan / Video2X 6.x**（BSD-3 / AGPL-3.0，Vulkan，逐帧，权重 ~3–70MB，显存 <1GB，124 帧 2x 推断 20–60s）——但**逐帧独立→闪烁**，只建议做 fast 档或动漫向 | `[社区]`+`[推断]` |
| 音轨保持 | 超分工具只处理画面；**ffmpeg 合流 `-map 0:v:0 -map 1:a:0 -c:v copy -c:a copy`**（H3 音频=32kHz 立体声 AAC，直接 copy 即可；兼容性顾虑可 `-c:a aac -ar 48000`）；详见 §四 | `[社区]` |
| 帧数/帧率 | H3 124 帧 @24fps。**SeedVR2 要求 4n+1 帧**（124 不是：需 pad 到 125 再裁回）；**FlashVSR 需 ≥21 帧输入**，流式分块可任意长；ffmpeg 拆帧用 `-fps_mode passthrough`、合帧写死 `-framerate 24`，最后 `ffprobe` 核 `nb_frames`/`duration` | `[官方]`+`[社区]` |
| 重量级坑 | ① FlashVSR 第三方 ComfyUI 端口若**丢了 LCSA 稀疏注意力**会明显掉画质（官方点名）；② SeedVR2 7B 的 fp8 曾报画质问题（numz 备注）；③ SeedVR2 12GB 上最终瓶颈常是 **CPU 内存/VAE 解码**（BlockSwap 吃 17.9GB RAM）；④ RTX VSR（nvvfx）在 12GB 多帧处理有 OOM 报告 | `[官方]`+`[社区]` |

---

## 一、视频超分方案总表（按定位分三类）

### 1.1 扩散式「原生视频（时序）超分」

| 项 | **SeedVR2** | **FlashVSR (v1 / v1.1 / +)** | Upscale-A-Video | VEnhancer |
|---|---|---|---|---|
| 发布方 | ByteDance Seed × NTU S-Lab（Wang/Lin/Wei 等） | OpenImagingLab（清华/上海AI Lab/港中文/上交） | NTU S-Lab（sczhou 等） | Vchitect（上海AI Lab/NTU/港中文） |
| 发布日期 | 权重 2025-06；ICLR 2026；ComfyUI 原生集成 PR #14424 2026-07 | v1 2025-10；v1.1 2025-11；CVPR 2026；FlashVSR+ 2026-10 | CVPR 2024 Highlight；推理代码 2024-09 | 2024-07 代码+权重；v2 2024-09 |
| 开放权重 | ✅ HF `ByteDance-Seed/SeedVR2-3B/-7B`；Comfy-Org 重打包 | ✅ HF `JunhaoZhuang/FlashVSR(-v1.1)` | ⚠️ Google Drive（权重 license 未核） | ✅ HF（但无 LICENSE 文件） |
| License | **Apache-2.0（可商用）** | **Apache-2.0（可商用）** | **NTU S-Lab 1.0（非商用）** | **无 LICENSE → 默认全部保留（不可商用）** |
| 参数量 | 3B（3.39B）/ 7B（含 7B-Sharp 变体） | Full 1.78B / Tiny 1.75B（Wan2.1-1.3B + LoRA r384 微调） | SD×4 Upscaler U-Net + 时序层（~1.09B 量级） | 视频 ControlNet（CogVideoX 同级，~10B 量级 [推断]） |
| 权重体积 | 3B：fp16 6.8GB / fp8 3.4 / int8 3.5 / mxfp8 3.6 / nvfp4 2.0（另有 GGUF Q4≈2.0 / Q8≈?[查不到精确值]）；7B：fp16 16.5 / fp8 8.2 / int8 8.3 / nvfp4 4.8 / 7B-sharp 同档；VAE 0.5GB（所有档共用） | 官方全套 6.95GB（DiT 5.68GB fp32 + LQ_proj_in 576MB + TCDecoder 189MB + Wan2.1 VAE 508MB）；ComfyUI fp16 单文件整合包 3.5GB（ausboss）；1038lab ModelScope fp32 5.7GB 等 | [查不到精确体积]（含 text_encoder/uncertain/unet/vae，SD×4 级 ≈ 数 GB） | [查不到精确体积] |
| 量化选项 | fp16 / fp8(e4m3fn) / int8_convrot / mxfp8 / nvfp4 / GGUF(Q4_K_M–Q8_0，numz 节点)；bf16 管道 | fp16 / bf16 / int8_convrot（FlashVSR+ Tiled）；无官方 GGUF | 无官方量化（fp16 [社区]） | fp16（社区 wrapper）/ fp32 |
| 12GB 可行性 | **3B ✅**：VAE tiling + batch 5 → 峰值 6.3–6.5GB；8–12GB 档官方建议 GGUF Q4_K_M 或 FP8+BlockSwap；**7B ⚠️**：仅短裁+激进 offload（BlockSwap 16–20、RAM 17.9GB）；12GB 上 4K/长片易 VAE decode OOM | **✅ 12GB 档位**：tiny/tiny long + tiled_vae + tiled_dit + sparse_sage，chunk ~50；论文峰值显存 Full 18.33GB / **Tiny 11.13GB**；ComfyUI 社区：12GB 用 enable_tiling + tile_size=384；H3-guide 12GB 实测 124 帧 2x 通过 | ❌ 峰值 18.39GB（论文表）+ 30 步，12GB 不可行 | ❌ 单卡 ≥60GB（A100 80G 起步）；24GB 社区称不够（kijai issue） |
| 速度 | 官方：1×H100-80G 可跑 100×720×1280；1080p/2K 需 4 卡 [官方口径]。社区实测（16GB 高端卡限 12GB、480p→1080p、batch5、VAE tiled）：**3B fp8 2.3s/帧；7B fp8+BlockSwap 3.7s/帧**；一分钟 480p 视频→1080p 3B 约 70 分钟；numz 官方 4090 24GB 表：3B fp8 512×768→1080×1620 batch1 0.22fps / 100帧 batch5 322.77s | **论文：A100 768×1408 ~17FPS（Tiny）/ 6.52FPS（Full），比 SeedVR2-3B 快 11.8×、峰值显存 1/5**；**H3-guide 12GB 实测：56s / 124 帧 2x（1664×960）**；另一低显存全解码器（toobusy）12GB "safe" 5s FHD 约 596s、8.69GB 峰（属更慢的完整 decoder 路径） | 0.12fps（811s/片，论文对照表） | A100 单卡 6s 视频 40–50 分钟，60GB 显存 |
| 质量口碑 | 保守修复、**细节重塑最强**；3B vs 7B：干净素材差 5–8%，重糊素材差 15–20%（seedvr2.net 博客）；官方自承对「轻度退化如 720p AIGC」偶有**过度生成/过锐**；batch≥5 才有时间一致性 | 论文 MUSIQ/CLIPIQA/DOVER 全面领先；社区定位「**保真克制型**（时序一致、细节增强自然）」；细节重塑弱于 SeedVR2；**依赖 LCSA 稀疏注意力**（不用会掉画质） | 文本提示引导、时序一致性好（2024 年水准，现已被超越） | 空间+时间（插帧）一体，v2 保纹理更好；2024 年水准，现被超越 |
| 动漫支持 | 通用；非动漫专用（平涂线稿类可能「无中生有」，动漫向建议 Real-CUGAN/animevideov3）[推断] | 通用（同左）[推断] | 通用 | 偏 AIGC 实拍 |
| H3 480p→1080p | 可以（目标短边 `--resolution 1080` / native 模板目标尺寸）；需 2.25x | 可以：2x→1728×960 ≈ 1080p 近似（或 0.5x 下采样再 4x；或 4x 后 downscale 到 1920×1080）；4x 推荐 | 可以但太慢 | 可以但不可行（硬件/许可） |
| 调用形态 | ① ComfyUI core 节点（`comfy_extras/nodes_seedvr2.py`，ComfyUI ≥0.28.0 / 0.34.5 已含）：`SeedVR2Preprocess`/`SeedVR2Conditioning`/`SeedVR2PostProcessing`/`Split SeedVR2 Latent`；模板「SeedVR2 3B Int8: Upscale Video」「3B/7B Int8: Upscale Image」② numz 自定义节点 `ComfyUI-SeedVR2_VideoUpscaler` v2.5.24（BlockSwap/GGUF/CLI：`--dit_model --resolution --batch_size(4n+1) --chunk_size --temporal_overlap --blocks_to_swap --vae_encode_tiled`）③ 官方仓库 CLI / HF Space | ① ComfyUI 自定义节点：`1038lab/ComfyUI-FlashVSR`（`FlashVSR ⚡` / `FlashVSR Advanced ⚡`）、`smthemex/ComfyUI_FlashVSR`、`lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast`（tiled_dit）、`naxci1|Arazuste/ComfyUI-FlashVSR_Stable`、`hdmotionpersonal/ComfyUI-FlashVSR-Plus-Tiled`（**原生 VIDEO + audio preservation + 空间分块 + INT8 ConvRot**）② 官方 CLI（需 Block-Sparse-Attention 编译）→ `FlashVSR-v1.1` HF | Python CLI `inference_upscale_a_video.py -i ... -n 150 -g 6 -s 30` | Python CLI `run_VEnhancer.sh`；社区 `VikramxD/VEnhancer-ComfyUI-Wrapper`（MIT，模型权重另计） |
| tiled / 帧块 | ✅ VAE tiling（768×768/64px）、BlockSwap、temporal chunk（`Split SeedVR2 Latent` / `chunk_size`+`temporal_overlap`）、4n+1 | ✅ 空间 tile（DiT/VAE）、时间分块（streaming / `frame_chunk_size` ≈50）、spatial tiling（FlashVSR+ Tiled） | ✅ patch 分块 | 仅多卡 + tiled VAE（时序解码） |
| 帧率保持 | 是（帧数不变，4n+1 pad 后裁回） | 是 | 是 | 是（可另插帧） |

### 1.2 逐帧图像超分（无时序上下文）

| 项 | **Real-ESRGAN**（+ `realesrgan-ncnn-vulkan` + **Video2X 6.x**） | AnimeVideoModels / Real-CUGAN（动漫向） | RTX Video Super Resolution（Comfy-Org NVIDIA VFX Nodes） |
|---|---|---|---|
| 发布方 | Tencent ARC（xinntao）；Video2X k4yt3x | Real-ESRGAN 家族里的 `realesr-animevideov3`（即 AnimeVideoModels）/ bilibili ailab `Real-CUGAN` | NVIDIA（`nvidia-vfx` SDK）+ Comfy-Org 包装（2026-10-13） |
| 发布日期 | 2021–2022（模型冻结）；ncnn-vulkan 便携版；Video2X 6.x（2026 仍在更） | 2022（Real-CUGAN）；Video2X / SVFI 亦内置 | 2026-10-13 |
| 权重/许可 | **BSD-3-Clause**（可商用）；`realesrgan-ncnn-vulkan` 便携版跨平台 Vulkan（Intel/AMD/NVIDIA） | animevideov3：**BSD-3-Clause**（Real-ESRGAN 家族）；Real-CUGAN：**官方仓库无明确 LICENSE → 商用需向 bilibili 核实**（社区说法冲突：有二次分发方改称 MIT，亦有项目因「许可不明」剔除）`[不确定]` | 节点 **Apache-2.0**（可商用）；底层 `nvidia-vfx` 为 NVIDIA 专有许可（免费但闭源）；需 RTX GPU + CUDA/PyTorch cu130+ |
| 权重体积 | x4plus ~64MB、x4plus_anime_6B ~18MB、realesr-animevideov3 ~2.4MB（社区常引值，未逐字节核对）；Video2X 安装包 ~百 MB 级 | Real-CUGAN 每档 .pth ~5.6MB（up2x/3x/4x × conservative/no-denoise/denoise1x–3x，11 款） | 0（模型随节点内置） |
| 量化 | 量化版 `.param/.bin`（fp16）；无 fp8/GGUF 必要 | 同左（ncnn） | 内部 8-bit/10-bit RGB |
| 12GB 可行性 | ✅ 极低（<1GB；4GB 卡都行，tile 可压）；逐帧独立 | ✅ 同左 | ⚠️ 单帧/少量帧可；**12GB 多帧有 OOM/CUDA 崩溃报告（H3-guide 实测后弃用）** `[社区实测]` |
| 速度 | 官方博客口径：1080p→4K 每帧 80–120ms（GTX 1660 Super 基准）；4070 上 480p→1080p 推断 ~50–150ms/帧 → 124 帧推断 10–30s 级（含 I/O） | 动漫 2x/3x/4x 逐帧，显存极低、速度同量级 | 近实时（NVIDIA 宣称远快于其它本地工具） |
| 质量口碑 | 偏「锐/艳/脑补」、易过锐；**逐帧独立 → 闪烁（flicker）」是公认硬伤**；animevideov3 是动漫视频里最稳最快的保守款 | Real-CUGAN 动漫线条保留优于 Real-ESRGAN anime6B；不擅长实拍；逐帧无时序 | 非生成式（「更像 Lanczos」），清压缩块/锐化，**不会补细节**；19 种模式（standard / high-bitrate / streaming / denoise / deblur / bicubic） |
| 动漫 | 通用；animevideov3 专攻动漫视频 | ✅ 专攻动漫（2x/3x/4x） | 否（通用） |
| H3 480p→1080p | 可以（-s 2 或 4 后 lanczos）但闪烁 | 可以（若素材是动漫风） | 可以（4x/目标尺寸），但 12GB 不稳 |
| 调用形态 | `realesrgan-ncnn-vulkan -i frames -o out -n realesrgan-x4plus -s 2`（需自行 ffmpeg 拆帧/合帧）；**Video2X 6.x**（Qt GUI + CLI：`video2x -i in.mp4 -o out.mp4 -p realesrgan -s 2`，**默认复制音轨与字幕轨**，`--no-copy-audio-streams` 可关）；Video2X 许可 **AGPL-3.0**（网络服务有开源义务）；另有 Upscayl（AGPL 桌面应用） | Video2X `-p realcugan`；SVFI 专业版；ComfyUI 自定义节点（`comfyui-realcugan-node` 等） | ComfyUI 节点 `image/upscaling → RTX Video Super Resolution`（IMAGE batch 进出）；长视频用 `tritant/ComfyUI_NVIDIA_RTX_VSR_Long_Video`（磁盘分段、音频保留、NVENC） |
| tiled / 帧块 | ✅ ncnn `-t` 分块；Video2X 流式逐帧 | ✅ tile | 帧级 |
| 帧率保持 | 是（`-framerate` 写死即可） | 是 | 是（官方：帧数与帧率不变） |

### 1.3 2026 新出 / 研究向（了解即可，不进默认档）

| 名称 | 发布/来源 | 要点 | 12GB / 生态 | 许可 | 等级 |
|---|---|---|---|---|---|
| **FlashVSR+**（FlashVSR+ Tiled） | 2026-10 论文「Efficient VSR via Hybrid Attention and Reward-Yield Distribution Matching」；ComfyUI 移植 `hdmotionpersonal/ComfyUI-FlashVSR-Plus-Tiled` | Turbo/Base/V1.1 三档权重 + Tiny/Wan VAE；**空间 tile（输出像素 512 高，重叠 blending）+ 时间流式 + 音频保留 + INT8 ConvRot + 原生 VIDEO**；192 帧 4K 单独约需 **17.8 GiB 主机内存** | 面向「有限显存」设计；12GB+28GB 需控 4K 输出尺寸；成熟度中 | 继承 FlashVSR（Apache-2.0）[推断] | `[社区]` |
| **SparkVSR** | ECCV 2026（arXiv 2603.16864）；2026-03 repo；2026-05 ComfyUI-SparkVSR | 5B，CogVideoX1.5-5B-I2V 基座；**稀疏关键帧传播**（先用任意图像超分模型放大若干关键帧，再传播到全片）——交互式 | 5B；12GB 未验证；基座为 CogVideoX（许可需单独核） | 代码 Apache-2.0 标注 [社区]，但基座权重许可不确定 → **商用存疑** | `[社区]` |
| **DOVE** | 2025（Chen 等） | 5.79B 一步扩散 VSR，Wan 系；论文显存 25.44GB / 1.39 FPS（A100） | 12GB 不现实 | 继承 Wan（Apache-2.0）[推断] | `[论文]` |
| **STAR** | 2025（Xie 等） | 2.49B，CogVideoX 系，多步（15 步）；峰值 24.86GB / 0.15 FPS | 不现实 | CogVideoX 许可（非商用 [不确定]） | `[论文]` |
| **SwiftVR / LiteVSR / InstaVSR / DUO-VSR / PS-SR** | 2026 arXiv/CVPR（Awesome-video-super-resolution-diffusion 日更列表） | 多为 Wan2.2-TI2V-5B / Wan2.1-1.3B / SD2.1 蒸馏的一次性 VSR 研究件 | 无 ComfyUI 成熟节点、无 12GB 实测 | 各继承基座 | `[论文]`，`[查不到]` 12GB 数据 |
| **Topaz Video AI（对照）** | Topaz Labs（商业） | $299/年 或 $59/月；本地 Win/macOS，最高 8K/16K；模型 Proteus/Iris/Starlight Precise 2.5/Astra（AIGC 专用）等 ~19 个；含插帧/去交错/稳定/HDR；**种子限制：云端 Starlight 9,000 帧/任务**。非本地开放权重 | 本地跑依赖显卡；商用许可在低价档有限制（<$1M 营收业务） | 商业订阅 | `[社区]` |

---

## 二、12GB + 28GB 落地档位方案（本机 RTX 4070 12GB / 28GB RAM / D 177GB）

> 统一假设：H3 成品 5s = 124 帧 @24fps，带 32kHz 立体声 AAC 音轨；目标 480p(864×480)→1080p(1920×1080)、576p(1024×576)→1440p(2560×1440)。
> **串行**运行：超分与 H3 生成不同时占用显存/内存；`avail ≥ 6144MB` 门（AGENTS §4.16）照常。

### 2.1 三档总表

| 档位 | 引擎与配置 | 权重体积（磁盘） | 峰值显存 | 系统内存 | 124 帧耗时（480p→1080p） | 124 帧耗时（576p→1440p） | 质量定位 | 等级 |
|---|---|---|---|---|---|---|---|---|
| **fast** | ① ffmpeg `lanczos`/`zscale` 直接放大（可选 `unsharp` 轻锐化） | 0 | ~0.2GB | <1GB | **~2–5 s** | ~3–8 s | 无细节增强；不发明、不闪烁；仅插值 | `[推断]` |
| **fast+**（动漫向/兜底） | ② `realesrgan-ncnn-vulkan`（2x `realesrgan-x2plus` 或 `realesr-animevideov3`）→ ffmpeg 收尾到目标尺寸；或 Video2X 6.x 一条龙（含音轨复制） | ~0.07–0.3GB（x2plus ~64MB / animevideov3 ~2.4MB；Video2X 程序另计） | <1–2GB | 1–2GB | 推断 **20–60 s**（逐帧 0.15–0.5s/帧 + 编解码） | 推断 30–90 s（更吃编解码） | 锐、可能过锐；**有闪烁风险**（见 §5.4） | `[社区]`+`[推断]` |
| **std（主推）** | **FlashVSR v1.1**：1038lab `ComfyUI-FlashVSR` 或 `FlashVSR-Plus-Tiled`；`model_version=Tiny Long`（或 Advanced: Tiny）、`scale=2`、`enable_tiling=true`、`tile_size=384`、`tiled_vae=true`、`chunk≈50`、`bf16/fp16`、`sparse_sage`/SageAttention（+20–30%） | 3.5GB（ComfyUI 整合 fp16 包）～6.95GB（官方全套 fp32）；+ 模型/节点缓存 ≈ 1–2GB | **~9–11GB**（论文 Tiny 11.13GB；社区 12GB 档 tiny+tiled） | ~6–12GB（含帧缓存；`frame_chunk_size` 控） | **实测 56 s**（12GB 卡，2x→1664×960，音频透传）→ 再用 ffmpeg 补放大到 1920×1080 约 +2s；或 0.5x 预处理+4x 一次到位（更慢，~2–3×） | 2x→2048×1152，再 lanczos 到 2560×1440（~+2s）；**耗时推断 70–120 s**（像素 1.78×） | 保真克制、时序一致；细节重塑中等 | `[社区实测]`+`[推断]` |
| **std-HQ** | **SeedVR2 3B INT8（3.5GB）或 FP8（3.4GB）**：ComfyUI core 模板「SeedVR2 3B Int8: Upscale Video」或 numz 自定义节点；VAE tiling（768×768/64px）、`batch_size=5`（4n+1）、按需 `blocks_to_swap` 8–16、`preserve_vram`（<24GB 建议开） | 3.4–3.5GB + VAE 0.5GB = ~4GB（另 GGUF Q4≈2.0GB 可选） | **6.3–6.5GB**（VAE tiled+batch5 实测） | **6.6GB** | **~4.8 分钟**（16GB 高端卡限 12GB 实测 2.3s/帧）→ **4070 推断 6–10 分钟** | 推断 8–15 分钟（每帧像素 1.78×；`--resolution 1440`） | 细节重塑更强（3B 对重糊脸略软 vs 7B） | `[社区实测]`+`[推断]` |
| **hq（可做但吃紧）** | **SeedVR2 7B FP8（8.2GB，或 7B-sharp FP8）** + **BlockSwap 16–20** + VAE tiling + `batch_size=5`、`preserve_vram`；或 **3B FP16（6.8GB）** 无 BlockSwap 试跑 | 8.2GB + 0.5GB ≈ 8.7GB | **5.2–10.5GB**（FP8+BlockSwap 5.2GB / FP8 无 BlockSwap 10.5GB） | **~17.9GB**（BlockSwap 时；28GB 可容但别开浏览器/其它重进程） | **~7.7 分钟**（同测试机 3.7s/帧）→ **4070 推断 10–15 分钟** | 推断 15–25 分钟（并可能 OOM，需降 batch 或接受 swap） | 最细纹理/皮肤/布料/小字；7B-sharp 更锐 | `[社区实测]`+`[推断]` |
| ❌ 不可行 | VEnhancer（60GB VRAM）/ Upscale-A-Video（18.4GB+非商用）/ 7B FP16（16.5GB）/ 4K 输出（12GB 上 3B 长片会 VAE decode OOM） | — | — | — | — | — | — | `[官方]`+`[论文]` |

### 2.2 磁盘成本

| 项 | 体积 | 备注 |
|---|---|---|
| FlashVSR（ComfyUI fp16 整合包） | ~3.5GB | 官方 fp32 全套 6.95GB（精度更高、速度慢）|
| SeedVR2 3B int8/fp8 + VAE | ~4.0GB | 若同时留 fp16 再加 6.8GB |
| SeedVR2 7B fp8 + VAE | ~8.7GB | 7B-sharp fp8 同 8.2GB |
| Real-ESRGAN 权重（x2plus + animevideov3） | <0.1GB | ncnn-vulkan 便携版 ~数十 MB |
| 全部留档合计（fast+ / std / std-HQ / hq 都在盘上） | **~17–20GB** | D 盘 177GB 无压力；建议预算 ≤30GB |
| 单次运行临时帧（PNG 序列） | 1080p：~2–3MB×124 ≈ 0.3–0.4GB；1440p：~0.6–0.8GB | 走 ComfyUI 内存张量则只吃 RAM；走 CLI 逐帧才落盘 |
| 单次成品输出（h264 crf 16–18） | 1080p 5s：~10–25MB；1440p 5s：~25–50MB | 源 H3 480p 5s 约 3–8MB |

### 2.3 档位选择建议（决策树）

- **日常成品 / 大量批量 / 要快** → `fast`（lanczos）先出片；对画质有要求且时间宽松一点 → **std（FlashVSR 2x）**。
- **关键镜头（人脸特写、需要「造细节」）** → std-HQ（SeedVR2 3B）；预算允许（10–15 分钟/条）→ hq（SeedVR2 7B FP8+BlockSwap）。
- **动漫/二次元风** → fast+（`realesr-animevideov3` 或 Real-CUGAN 若确认许可）优于扩散式；慢速动漫精修再考虑 SeedVR2。
- **图片成品超分**（追加需求里的「图片成品」）：SeedVR2 3B int8 单图在 12GB 上「无需强制 BlockSwap」即可跑 2K–4K 级静图 `[社区]`；轻量用 Real-ESRGAN x4plus。

---

## 三、12GB 显存 / 28GB 内存工程要点（写进实现前先看）

1. **SeedVR2 的显存开关**（numz 节点）：`blocks_to_swap`（3B 0–32 / 7B 0–36，0=禁用最快；>0 需 offload_device=cpu）、`swap_io_components`、`vae_encode_tiled/vae_decode_tiled`、`--chunk_size` + `--temporal_overlap`（流式分块，长片不涨显存）、`preserve_vram`（<24GB 建议开，慢但能跑）、`cache_model`。
2. **batch_size 必须是 4n+1（1,5,9,13,…）且 ≥5 才启用时间一致性**；batch=1 会闪烁。显存不够时优先**降输出分辨率/加 tiling**，别降到 batch<5。
3. **SeedVR2 帧数 pad**：124 帧不是 4n+1 → ComfyUI core 的 `SeedVR2Preprocess` 会自动**重复末帧 pad 到 125**，`SeedVR2PostProcessing` 再裁回并做颜色校正（lab / wavelet / adain / none）；核心会按输出裁回参考尺寸。若自己写管线须同样处理（否则 shape error 或末帧重复）。
4. **进程卫生**：12GB 边界上浏览器硬件加速 / OBS / Resolve 会偷 1–2GB 显存 → 跑 hq/std-HQ 前关掉；建议设 32–64GB 页面文件（28GB 物理内存下 7B BlockSwap 需要 ~18GB 连续可用）。
5. **FlashVSR 的 12GB 开关**：`enable_tiling=true` + `tile_size=384`；`model_version=Tiny Long`（长片低显存）；`tiled_vae/tiled_dit`；`unload_dit`（解码前卸 DiT）；`chunk≈50` 帧；SageAttention ~+20–30%；**注意节点是否真用稀疏注意力（LCSA）**——官方警告「丢 LCSA、退回 dense attention 会明显降质，高分辨率尤甚」。
6. **FlashVSR 输入 ≥21 帧**（部分节点硬要求）；2x 与 4x 都支持，官方推荐 4x；输出尺寸大时用「先下采样 0.5x 再 4x」换净 2x（省显存、少 artifacts）。
7. **帧内存**：视频在 ComfyUI 里是 IMAGE batch（T×H×W×3 float32）——1080p 124 帧 ≈ 124×1920×1080×3×4B ≈ **3.1GB**（在 RAM 里；进显存会分块），1440p 124 帧 ≈ 5.5GB；**28GB 内存下大帧数要配合分块（`frame_chunk_size` / 流式）**，不要一次把整片全放进节点图。
8. **超分模块的输入尺寸/时长限制**：扩散式（FlashVSR 流式 / SeedVR2 temporal chunk）**时长不是硬限**，显存随「输出分辨率×批大小/块」而非总长；官方参考值：SeedVR2「1×H100-80G 跑 100 帧 720p；1080p/2K 要 4×H100-80G」；VEnhancer 单 A100 仅 6s；Upscale-A-Video 默认 `-n 150` 帧窗。**实测 12GB 上限区间**：SeedVR2 3B 5–9 帧 1080p 批次「舒适」，4K/7B 长片「会崩」（VAE decode 阶段）。
9. **帧率/时长一致性**：H3 5s=124 帧 → 124/24 = 5.167s。**ffmpeg 合帧必须 `-framerate 24`（与源一致）**；有音频时别用 `-shortest` 盲目截断到音频长度（H3 音频可能正好 5.000s → 会丢最后一两帧！先 `ffprobe` 比对 `duration`，宁可让视频全留、音频稍短或用 `-t` 对齐到相同值）。合完再 `ffprobe -show_entries stream=nb_frames,duration,r_frame_rate` 对账。

---

## 四、ffmpeg 音轨保留 / 封装实操要点（H3 带 32kHz 立体声 AAC）

### 4.1 推荐路径 A：超分工具输出「无声视频」→ 用原片做音轨源 remux

```bash
# 0) 探源（记 fps/帧数/时长/音频参数）
ffprobe -v error -show_entries stream=index,codec_type,codec_name,r_frame_rate,nb_frames,duration,sample_rate,channels -of default=nw=1 orig_h3.mp4

# 1) 超分后得到 silent_1080p.mp4（若超分工具已输出含音轨的成品，本步可跳过，直接 4.3 校验）

# 2) remux：画面取超分文件、音轨取原片，视频/音频全部 stream copy（零重编码）
ffmpeg -y -i silent_1080p.mp4 -i orig_h3.mp4 \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a copy \
  -movflags +faststart out_1080p.mp4

# 3) 若播发端对 32kHz AAC 兼容性有顾虑，可改音频重采样 48kHz（仅音频重编码）
#   -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -ar 48000 -b:a 192k
# 4) 不想出现「视频比音频长」的截断 → 不要 -shortest；要精确对齐用 -t <期望秒数>
```
- 要点：`-map 0:v:0 -map 1:a:0` **显式映射**，别靠自动选流（多音轨/无音轨时会错）；`-c:a copy` 保证 32kHz 音频零损失（CSDN 社区实践同样口径：`-map 0:v -map 1:a -c:a copy`）。
- 若超分工具会把容器元数据/色彩标记丢掉：remux 后 `ffprobe` 复核 `pix_fmt`（yuv420p）、`color_*`、`r_frame_rate=24/1`、`nb_frames=124`。

### 4.2 路径 B：逐帧（Real-ESRGAN / 视频帧目录）拆帧→超分→合帧+合音轨

```bash
# 拆帧（命名必须等宽补零，否则排序乱序；passthrough 不补帧不丢帧）
ffmpeg -y -i orig_h3.mp4 -fps_mode passthrough frames/frame_%06d.png
# 超分（ncnn-vulkan；-s 2 或 4；动漫向换 -n realesr-animevideov3）
realesrgan-ncnn-vulkan -i frames -o up -n realesrgan-x2plus -s 2 -t 256
# 合帧 + 合音轨（帧率写死 24，与源一致；音频直接 copy）
ffmpeg -y -framerate 24 -i up/frame_%06d.png -i orig_h3.mp4 \
  -map 0:v:0 -map 1:a:0 -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p \
  -c:a copy -movflags +faststart out_1080p.mp4
```
- 若 2x 输出 1728×960 要升到 1920×1080：在超分步骤后用 `-vf scale=1920:1080:flags=lanczos` 补一次细放大（或在超分前先 `scale=960:540` 再 2x 到 1920×1080，更省事）。
- Video2X 6.x 一条龙：`video2x -i orig_h3.mp4 -o out.mp4 -p realesrgan -s 2` 会**默认复制音轨/字幕轨并重算 PTS**（`--no-copy-audio-streams` 可关）——省掉手工 remux，但许可 AGPL-3.0 需留意。
- 合成时帧率写错 = 音画越走越偏（社区排查表第一因）；源若 VFR 先 `-fps_mode cfr -r 24` 归一。

### 4.3 合流后对账清单（每次成品必做）

- [ ] `nb_frames == 124`（或按源帧数）；`r_frame_rate == 24/1`
- [ ] `duration` 与音轨 `duration` 差值 ≤ 1 帧（1/24 ≈ 41.7ms）
- [ ] 音频 `codec_name=aac`、`sample_rate=32000`（或 48000 若重采样）、`channels=2`
- [ ] `pix_fmt=yuv420p`
- [ ] 抽首/中/末帧与源对比：无黑帧、无末帧重复（SeedVR2 pad 未裁回时会出现）
- [ ] 抽取音频流 `ffmpeg -i out.mp4 -vn -c:a copy check.m4a` 与源音频逐字节/时长对比

---

## 五、关键机理差异与已知坑（回答需求第 3 条）

### 5.1 ComfyUI「图像模型 + 批处理帧」vs「原生视频 VAE」的本质差异

| 维度 | 图像模型 + 批处理帧（Real-ESRGAN / UltimateSDUpscale / RTX VSR node） | 原生视频 VAE（SeedVR2 / FlashVSR） |
|---|---|---|
| 时序上下文 | **无**：每帧独立前向，帧与帧之间不共享信息 → 同一纹理逐帧微变 → **闪烁/抖动（flicker / fizzle）** | **有**：3D/因果时序 VAE（SeedVR2 的 VAE 时间维下采样 4× → 要求 4n+1 帧；FlashVSR 走 Wan2.1 VAE 流式 + 时序注意力）→ 帧间一致 |
| 显存随什么涨 | 随**帧数×分辨率**涨（IMAGE batch 全在显存/RAM 里）| 随**单个时间块×输出分辨率**涨（`batch_size`/`chunk` 封顶）；总长靠 chunk 流式不涨显存 |
| 失真来源 | 过锐、脑补纹理但不连贯、振铃/锯齿；GAN 输出有随机性 | 扩散「重绘」幻觉：可能改写细节/人脸身份（SeedVR2 对干净 AIGC 有过度生成提示）、分块接缝、色彩漂移（FlashVSR 分块 color_fix / SeedVR2 post 颜色校正处理） |
| 4n+1 / 对齐 | 无约束 | 有（SeedVR2 4n+1；FlashVSR 需 ≥21 帧） |
| 画质上限 | 锐但脆 | 结构+纹理重塑更强、更稳 |

### 5.2 逐帧路径的「社恐点」与缓解办法

- **社恐点**：静帧看很锐，一播就「呼吸/线条抖动/纹理沸」（temporal flicker）；快速运动处出现拖影、贴图；逐帧 GAN 的随机性让相邻帧细节不一样；源越糊越明显。
- **缓解（按推荐序）**：
  1. **首选换时序模型**（FlashVSR / SeedVR2）——别用逐帧硬救；社区共识（Selur 论坛：强烈滤镜下与其单帧不如换时序模型）。
  2. **后处理时域稳定**：VapourSynth 滤镜 **`vs_temporalfix`**（pifroggi）——专门给 AI 逐帧超分结果加时域一致性（`strength 0–3`，可 TensorRT/CUDA 加速，tile 降显存；对 2D 动画老版 Classic 更灵）；或 Selur 的 `Vapoursynth → Frame → Stabilize`。
  3. **降低「每帧差异」**：源先在原分辨率做轻度时域降噪（`hqdn3d`/TemporalDegrain 类，社区提示「在超分前的原分辨率处理更容易」）；关掉 GAN 随机性/TTA；优先选保守权重（`realesr-animevideov3` 比 `x4plus` 稳）。
  4. 编码侧：固定 CRF、不要开随机 AQ 之类；检查 pix_fmt 转换（部分闪烁源自 RGB↔YUV 矩阵/`--pix-fmt` 不匹配，Video2X RIFE issue 见过类似）。
  5. 实在只能逐帧：接受它，做 fast 档并明确告知人类「fast 档不保证时序一致」。

### 5.3 其它坑

- **FlashVSR 端口质量**：官方 README 点名「早期 ComfyUI 版缺 LCSA 稀疏注意力 → 在高分辨率下明显降质」；选 `smthemex/ComfyUI_FlashVSR` 或 1038lab 新版等带 Sparse/SageAttention 的实现。
- **SeedVR2 int8 全黑**：ComfyUI 官方 troubleshooting——INT8 模板在启用 FlashAttention 时可能全黑，先关 FlashAttention / 换 FP8 或 FP16 同尺寸文件 / 查下载完整 / 关 live preview。
- **SeedVR2 7B fp8 画质瑕疵**：numz README 曾标「7B FP8 似乎有画质问题，建议 7B FP16（若 FP8 不 OOM 则 FP16 也能装）」；后期版本加了 mixed fp8 修复——12GB 上 7B FP16 摆不下，选 7B-sharp fp8 / int8 并实测。
- **SeedVR2 VAE 是瓶颈**：官方/作者都说 VAE encode/decode 慢（torch.compile +15–25% VAE；DiT +20–40%）；12GB 上「pre-decode 崩溃」常见（diffusion 跑完 100% 后 VAE 解码爆显存 → 必须开 VAE decode tiling）。
- **RTX VSR（nvvfx）**：ComfyUI 节点需 PyTorch cu130+；12GB 多帧有 OOM 报告；非生成式，对「糊到没有细节」的 480p 提升有限。
- **许可红线**：Upscale-A-Video = 非商用；VEnhancer = 无 LICENSE（默认不可用）；Real-CUGAN = 许可不明（商用须核实）；SparkVSR/STAR = 继承 CogVideoX 许可需核；Video2X = AGPL-3.0（若对外提供网络服务需开源义务）；**SeedVR2 / FlashVSR / Real-ESRGAN / RTX VSR 节点 = 可商用（Apache-2.0 / BSD-3 / Apache-2.0）**。

---

## 六、推荐组件（1 主 1 备）

### 主：FlashVSR v1.1（ComfyUI 节点：`1038lab/ComfyUI-FlashVSR` 或 `hdmotionpersonal/ComfyUI-FlashVSR-Plus-Tiled`；模型 Tiny Long / fp16；`scale=2` 或下采样后 `4x`）
- 理由：Apache-2.0 可商用；**唯一在 12GB 上有的「H3 124 帧 2x」实测数字：56 秒**；论文 SOTA 感知指标 + 时序一致；生态成熟（多套 ComfyUI 节点/模板）；流式天然支持长片与任意长度。
- 置信度：**高**（许可/显存档/实测均有独立源）；不确定项：① 56s 那条来自社区 H3 指南（未注明具体 4070 型号/精度），本机需自测；② 4x / 1440p 输出在 12GB 上耗时未实测（推断 2–3×）；③ 不同节点包对 LCSA 的支持差异。

### 备：SeedVR2 3B（ComfyUI core 内建 WAN 模板「SeedVR2 3B Int8: Upscale Video」或 numz 节点，INT8/FP8 + VAE tiling + batch 5，按需 BlockSwap）
- 理由：Apache-2.0；细节重塑最强（对「糊脸/小字/布料」更优）；有官方 ComfyUI 原生节点 + 模板（安装最省事）；12GB 峰值 6.3–6.5GB 已实测；同一套还能做**图片成品超分**。耗时 4.8–10 分钟/124 帧，适合做「hq」第二档。
- 置信度：**中高**（12GB 峰值/每帧耗时有社区实测；4070 具体耗时是推断）；不确定项：① 4070 vs 测试用 16GB 高端卡的倍率（推断 1.3–2×）；② 28GB RAM 下 7B BlockSwap 的余量（17.9GB 用量）；③ ComfyUI 版本对 SeedVR2 原生节点的最低版本（0.28.0 / 0.34.5 两种口径）。

### 附：fast 兜底
- `ffmpeg lanczos`（零依赖、零权重）；动漫/无时序需求可加 `realesrgan-ncnn-vulkan`（BSD-3）或 Video2X（AGPL）。
- 置信度：高（机制简单，标准工具链）。

---

## 七、来源清单（URL · 日期 · 置信度）

| # | 来源 | 日期 | 置信度 | 关键取数 |
|---|---|---|---|---|
| 1 | https://docs.comfy.org/tutorials/utility/seedvr2.md （ComfyUI 官方教程，webfetch 全文） | 更新至 ~2026-11-30 | `[官方]` | SeedVR2 原生节点 PR #14424；3B/7B 各量化文件体积表；模板名；Apache-2.0；troubleshooting（INT8 全黑） |
| 2 | https://github.com/ByteDance-Seed/SeedVR ；https://github.com/IceClear/SeedVR2 ；https://huggingface.co/ByteDance-Seed/SeedVR2-7B | 2025-06 起；ICLR 2026 | `[官方]` | SeedVR2 身份、Apache-2.0、1×H100 100×720×1280、4×H100 1080p/2K |
| 3 | https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler （README，含 4090 基准表）；https://huggingface.co/numz/SeedVR2_comfyUI | 节点 2025-12-24（v2.5.24）；README 基准 2025-07 | `[官方]`+`[社区]` | BlockSwap/vae tiling/offload 参数；batch 4n+1 且≥5 时间一致性；4090 24GB 基准（3B fp8 5帧 14.66–22.52s / 100帧 322.77s）；「3B 也至少需 18GB」（旧口径）|
| 4 | https://4kvideoupscaler.com/zh/guides/seedvr2 （16GB 卡限 12GB 实测表） | 2026-10-26 | `[社区实测]` | 3B fp8：480p→1080p batch5+VAE tiled 峰值 6.5GB；限 12GB 时 3B 6.3GB VRAM/6.6GB RAM/2.3s 每帧；7B fp8+BlockSwap 5.2GB VRAM/17.9GB RAM/3.7s 每帧；1 分钟 3B 约 70 分钟 |
| 5 | https://seedvr2.net/seedvr2-12gb-vram ；https://seedvr2.net/zh/blog/seedvr2-7b-model-guide-2026 ；https://seedvr2.net/zh/blog/seedvr2-3b-vs-7b-vs-v25-model-guide | 2026-10~12 | `[社区]`（云服务商站，有软广，数字取保守） | 12GB 档：3B int8/fp8 舒适（5–9 帧 1080p）；7B「12GB 仅短裁+激进 offload」；VAE tiling 768×768/64px；BlockSwap 12–20；3B vs 7B 差距 5–8% / 15–20% |
| 6 | https://github.com/open-compliance-labs/awesome-seedvr2-ai-video-upscalers-and-4k-restoration-2026 | 2026-11-30 | `[社区]` | 12GB safe preset、本地 SeedVR2 vs Topaz 耗时区间（1080p→4K 30s：12–45 分钟 block swap）|
| 7 | https://github.com/OpenImagingLab/FlashVSR （README）；https://huggingface.co/JunhaoZhuang/FlashVSR(-v1.1) | v1 2025-10；v1.1 2025-11；README 页 2026 | `[官方]` | Apache-2.0、模型结构、17FPS@768×1408@A100、News、第三方端口警告（缺 LCSA 降质）、ComfyUI 端口清单 |
| 8 | https://openaccess.thecvf.com/content/CVPR2026/papers/Zhuang_FlashVSR_Towards_Real-time_Diffusion-Based_Streaming_Video_Super_Resolution_CVPR_2026_paper.pdf | CVPR 2026 | `[论文]` | 峰值显存表：UAV 18.39 / STAR 24.86 / DOVE 25.44 / SeedVR2-3B 52.88 / FlashVSR-Full 18.33 / Tiny 11.13 GB；runtime 811.71s/682.48s/72.76s/70.58s/15.5s/5.97s；参数量 1.78B/1.75B；Wan2.1-1.3B+LoRA r384 |
| 9 | https://github.com/juemin4-source/minimax-h3-guide/blob/main/docs/upscale.md | 2026-08-03 | `[社区实测]`（H3 语境，最贴近本机） | 12GB 卡：FlashVSR ✅ 56s / 124 帧 2x（1664×960）音频透传；RTX VSR(nvvfx) ❌ OOM 弃用；SeedVR2「细节重塑更强但慢（3B fp8 起步）」；参数 enable_tiling+tile_size=384、sageattention |
| 10 | https://github.com/1038lab/ComfyUI-FlashVSR （README_ZH）；https://github.com/lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast ；https://github.com/Arazuste/ComfyUI-FlashVSR_Stable ；https://github.com/hdmotionpersonal/ComfyUI-FlashVSR-Plus-Tiled | 2025-10~2026-10 | `[社区]` | 节点名/参数（Tiny/Tiny Long/Full、enable_tiling、speed_optimization、SageAttention +20–30%、≥21 帧输入）；12GB 档 tiny+tiled_vae+tiled_dit+chunk~50；FlashVSR+ Tiled（INT8 ConvRot、音频保留、192 帧 4K 需 ~17.8GiB RAM）|
| 11 | https://huggingface.co/JunhaoZhuang/FlashVSR/tree/... （文件树）；https://huggingface.co/ausboss/FlashVSR-v1.1-ComfyUI ；https://modelscope.cn/models/1038lab/FlashVSR | 2025-10~2026-11 | `[社区]` | 权重文件与体积：DiT 5.68GB、LQ_proj_in 576MB、TCDecoder 189MB、VAE 508MB（合计 6.95GB）；fp16 整合单文件 3.5GB |
| 12 | https://github.com/sczhou/Upscale-A-Video ；https://raw.githubusercontent.com/sczhou/Upscale-A-Video/master/README.md ；https://wikillm.com/papers/2312.06640 | CVPR 2024；页 2026-11 | `[官方]`+`[社区]` | NTU S-Lab License 1.0 非商用；30 步；权重 Google Drive；≥1280px 会先降采样 4×（隐含行为）|
| 13 | https://github.com/Vchitect/VEnhancer ；https://huggingface.co/VanessaHu/26CVPR-baseline/blob/main/tools/venhancer/README.md ；https://github.com/kijai/ComfyUI-VEnhancer/issues/7 | 2024-07~09；issue 2024-09 | `[官方]`+`[社区]` | 单卡 A100 80G 起；6s 视频 60GB VRAM/40–50 分钟；目标 ≤2K；v1/v2 权重；24GB 不够（fp32 42–52GB）|
| 14 | https://github.com/theairankings.com/best-ai-video-upscalers/ （The AI Rankings）；https://www.videoupscalerai.io/ja/blog/best-open-source-video-upscaler | 2026-09 / 2026-10 | `[社区]` | 许可对照表：SeedVR2 Apache-2.0 可商用 / UpScale-A-Video S-Lab 非商用 / VEnhancer 无 LICENSE；FlashVSR Star/DOVE 继承 CogVideoX |
| 15 | https://reapi.ai/blog/open-source-video-upscaler ；https://github.com/k4yt3x/video2x ；https://www.greptile.com/grepository/k4yt3x/video2x/docs/media-io-and-conversions | 2026-08 / 2026-11 | `[社区]` | Video2X 6.x（AGPL-3.0，20,913★）内置 Real-ESRGAN/Real-CUGAN/RIFE/Anime4K；默认复制音轨字幕、重算 PTS；Real-ESRGAN BSD-3-Clause、ncnn-vulkan 跨厂商 |
| 16 | https://blog.hotdry.top/posts/2026/01/26/video2x-video-super-resolution-frame-interpolation/ ；https://aireiter.com/zh/blog/real-esrgan-guide-download-gui ；https://www.glidevideo.com/local-ai-video-enhancement | 2026-01~08 | `[社区]` | Real-ESRGAN 逐帧闪电脑补；1080p→4K 80–120ms/帧（1660S 基准）；权重档位；ffmpeg 管线范式 |
| 17 | https://github.com/bilibili/ailab/tree/main/Real-CUGAN ；https://mp.weixin.qq.com/s?...（B站开源文）；https://github.com/AlLHHH/ALH-Pro/commit/51d3811... | 2022 起；commit 2026-08 | `[社区]`/`[不确定]` | Real-CUGAN 动漫专用 2/3/4x；速度约 2.2× Real-ESRGAN（V100 ~6.3fps）；许可不明争议 |
| 18 | https://github.com/pifroggi/vs_temporalfix ；https://forum.selur.net/thread-4459 | 2024-08 起（PyPI 2026-07） | `[社区]` | 逐帧超分后时域稳定滤镜（strength 0–3，TensorRT/CUDA，tile）|
| 19 | https://blog.csdn.net/weixin_29053073/article/details/169861858 | 2026-11 | `[社区]` | ffmpeg 拆帧/合帧/音轨 copy/帧率一致性排查表（`-map 0:v -map 1:a -c:a copy`、`-fps_mode passthrough`、`-shortest` 坑）|
| 20 | https://github.com/Comfy-Org/ComfyUI_Nvidia_VFX_Nodes ；https://blog.comfy.org/p/nvidia-vfx-nodes-for-video-upscaling ；https://comfy.org/zh-CN/nvidia-vfx ；https://github.com/tritant/ComfyUI_NVIDIA_RTX_VSR_Long_Video | 2026-10-13 | `[官方]` | RTX VSR 节点：4x/8192px、19 模式、帧数帧率不变、Apache-2.0 节点+专有 nvidia-vfx、需 cu130+ PyTorch；长视频版保留音频 |
| 21 | https://seedvr2.net/pt/topaz-video-ai-alternative ；https://theairankings.com/best-ai-video-upscalers/ ；https://wavespeed.ai/blog/posts/seedvr2-vs-topaz/ | 2026-03~09 | `[社区]` | Topaz $299/年 / $59/月，最高 8K/16K；SeedVR2 vs Topaz 质量观感 |
| 22 | https://github.com/yjsunnn/Awesome-video-super-resolution-diffusion ；https://huggingface.co/JiongzeYu/SparkVSR ；https://paperswithcode.co/benchmark/youhq40 ；https://openaccess.thecvf.com/.../FlashVSR...pdf（FlashVSR+ 引用）| 2026 全年 | `[论文]`/`[社区]` | 2026 新件清单（SparkVSR 5B ECCV2026、DOVE 5.79B、STAR 2.49B、SwiftVR/LiteVSR/InstaVSR/DUO-VSR/PS-SR、FlashVSR+）|
| 23 | https://www.videoproc.com/video-editor/open-source-video-upscaler.htm ；https://doc.svfi.group/zh/pages/sr-models/ | 2026-01 / 2026-09 | `[社区]` | Real-CUGAN 特性；SVFI 动漫/实拍模型标签与推荐（Real-CUGAN ★★★★★ / animevideov3 保守快 / x4plus 易过锐）|
| 24 | https://github.com/Comfy-Org/ComfyUI/pull/14424 ；https://comfy.icu/node/SeedVR2Preprocess ；https://comfy.icu/node/SeedVR2PostProcessing | 2026-06~08 | `[官方]`/`[社区]` | 原生 SeedVR2 节点细节：4n+1 pad 重复末帧、16 倍数零填充、去 alpha、颜色校正（lab/wavelet/adain/none）|

---

## 八、不确定项 / 需本机实测项

1. **4070 上的真实耗时**：所有 SeedVR2 每帧数字来自「16GB 高端卡限 12GB」或「RTX 4090 24GB」；4070（非 Ti/S）算力约为 4090 的 0.35–0.4×，本笔记的 6–10 分钟 / 10–15 分钟是**推断**，需 L1 冒烟实测（先 5 帧，乘 24.8 得 124 帧估算）。
2. **FlashVSR 在 4070 上的实际值**：56s/124 帧那条来自 12GB 卡社区实测但未注明显卡型号/精度（是否 fp16 Tiny Long、tile 384）；4x 路径与 1440p 目标未实测。
3. **FlashVSR 官方 fp32 全套（6.95GB）vs ComfyUI fp16 整合（3.5GB）画质差**：未找到对比。
4. **SeedVR2 7B FP8 画质问题**是否在 v1.1/新增 mixed fp8 后已修：numz README 备注与后续 update log 冲突 `[不确定]`。
5. **SeedVR2 GGUF 各项精确体积**：只查到 3B Q4_K_M ≈ 2.0GB（4kvideoupscaler 文）；Q8_0 等未取数 `[查不到]`。
6. **Real-ESRGAN 权重精确字节数**（64/18/2.4MB）为社区常引值，未逐字节核对。
7. **Real-CUGAN license**：官方仓库未见明确 LICENSE；二次分发社区出现「许可不明」与「MIT」两种说法 → **任何商用/宣传用前需向 bilibili 核实或改用 BSD-3 的 animevideov3** `[不确定]`。
8. **VEnhancer / Upscale-A-Video 权重体积** 未取到精确值 `[查不到]`。
9. **SparkVSR / STAR 权重许可**：CogVideoX 基座许可需单独核（「Apache-2.0 包装不等于权重 Apache-2.0」）。
10. **ComfyUI 版本线**：SeedVR2 原生节点「≥0.28.0」（quantacloud）vs「0.34.5 已含」（语雀）两种口径；装好后以「模板库里能否搜到 SeedVR2 3B Int8: Upscale Video」为准。
11. **H3 音频精确时长**（是否 5.000s vs 视频 5.167s）未核实 → 合流时先 `ffprobe`，决定是否 `-t` 对齐。
12. **`-shortest` 行为**：若音频短于视频会截掉尾帧——本笔记建议不用，改用 `-t` 精确裁齐（社区另一种口径用 `-shortest` 防尾黑，二选一须先看实测时长）。

---

## 九、三段交接（research 笔记口径）

- **(1) 工程过程**：websearch ×11 + webfetch ×1（ComfyUI 官方 SeedVR2 教程全文）；按「扩散式 / 逐帧 / 2026 新件」三类整理方案总表 → 12GB 三档方案 → 音轨/帧率/显存工程细节 → 1 主 1 备推荐 → 来源与不确定项。
- **(2) 交接状态**：调研笔记已完成（未进入四锚规划；未改任何其它文件）。待主线程把本笔记并入 `LEDGER.md`（I 行）并决定是否进入「超分模块」规划态。
- **(3) 最终结果**：主推荐 FlashVSR v1.1（12GB 实测 56s/124 帧 2x）；备选 SeedVR2 3B INT8/FP8（4.8–10 分钟/124 帧）；hq 档 SeedVR2 7B FP8+BlockSwap（7.7–15 分钟，需 ~18GB RAM）；fast 档 ffmpeg lanczos / realesrgan-ncnn；VEnhancer、Upscale-A-Video、Real-CUGAN（商用）、Topaz 不入默认；音轨用 ffmpeg remux `-map 0:v:0 -map 1:a:0 -c:v copy -c:a copy` 保留 32kHz AAC；帧数 124 需注意 SeedVR2 的 4n+1（pad→125→裁回）与 FlashVSR ≥21 帧；逐帧路径闪烁用 vs_temporalfix 或换时序模型缓解。
