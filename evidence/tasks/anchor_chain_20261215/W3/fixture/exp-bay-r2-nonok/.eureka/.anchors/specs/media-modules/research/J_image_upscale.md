# J_image_upscale — 成品图额外超分（2K / 4K）开源方案调研（2025–2026，RTX 4070 12GB / ComfyUI）

> 调研日期：2026-12-15（`media-modules` 研究序列补充篇；与 H 篇同批）｜范围：只读外部调研（websearch 13 次 + webfetch 2 次），只写本文件，不改其它任何文件
> 规划三问结论：Q1=是｜Q2=否｜Q3=否｜定档=L0
> 标注约定（沿用 H 篇）：**[官方]** = 厂商/官方仓库/官方模板/官方文档；**[社区实测]** = 第三方实机测量；**[社区]** = 社区教程/汇总/经验（非实测原文）；**[推断]** = 基于以上事实的工程判断，未实测；**[不确定]** = 来源冲突或缺失；**`[查不到]`** = 本次检索未找到可用数据（不编造）
> 上游关系：`D_image_base.md`（基座/既有资产）、`H_image_engine_tiers.md`（生图引擎档位 + ESRGAN 实测 + Z-Image 12GB 量化口径）为上游；本文件聚焦**成品图后续超分（post-upscale）**。
> 本机事实：RTX 4070 12GB（Ada sm89，fp8 可用）· 系统内存 28GB · D 盘 177GB · 引擎 = ComfyUI · 既有放大模型 `4x-AnimeSharp.pth`(63.9MB) / `BSRGAN.pth`(63.9MB) / `ESRGAN_4x.pth`(63.8MB) / `RealESRGAN_x4plus.pth`(63.9MB) / `RealESRGAN_x4plus_anime_6B.pth`(17.1MB) / `SwinIR_4x.pth`(135.9MB)（合计 0.40GiB，见 H 篇 §11.5）。
> **所有新模型数字均为公开证据，本机未实装、未实测。**

---

## 0. 结论速览（TL;DR）

1. **「成品额外超分」拆成三档最省**：`fast` = **既有 ESRGAN 家族**（0 新增磁盘、秒级、像素空间不改构图，动漫最稳）；`std` = **SeedVR2 3B INT8/FP8**（Apache 2.0、ComfyUI 原生模板、单图可跑，12GB 需 VAE tiling / BlockSwap）；`hq` = **Z-Image-Turbo 2K 官方模板**（若已装 Z-Image 档位则零额外主模型，或 **HYPIR-SD2** 仅非商用 1GB LoRA，12GB 很宽松）——SUPIR 在 12GB/28GB RAM 上可跑但紧且**非商用许可**。
2. **既有 ESRGAN 家族已足够满足「2K / 4K 成品」**：`RealESRGAN_x4plus` 512→2048 ≈ 1s、1024→4096 ≈ 4s（+3–4GB VRAM；4070 开 tile 512 有 22s 单源，见 H-10）。`RealESRGAN_x4plus_anime_6B`（17MB）是动漫首选；写实优先 `RealESRGAN_x4plus` / `SwinIR_4x`，接受「油画感」则可选 SeedVR2。**4× 模型统一"4× 放大 → Lanczos 回缩到目标"实现 2K/4K/任意目标**。
3. **SeedVR2（ByteDance Seed，arXiv 2506.05301，Apache 2.0）**是 2025–2026 的「保守式扩散超分」主力：一步扩散（单次前向）、支持**单图**（官方模板 `utility_seedvr2_3b_int8_upscale_image` / `..._7b_int8_...`）、3B/7B 全系 fp16/fp8/int8/mxfp8/nvfp4，**12–16GB 官方推荐 FP8 + BlockSwap 或 VAE tiling**。3B int8 3.5GB + VAE 0.5GB = 4.0GB 磁盘；ComfyUI 文档建议**先把输入缩到 0.35MP 再放大**（成品 2K/4K 质检前注意此口径）。
4. **SUPIR 不是 13B 扩散**：扩散主干 = SDXL（+ 可选 LLaVA-13B 做 caption；kijai 包装可不带 LLaVA）——权重 5.33GB ckpt / 2.66GB fp16 剪枝；**非商用**；kijai 实测 fp8 UNet 512→2048 用 <10GB VRAM（10GB 3080 起），但**系统内存 <32GB 可能吃紧**（本机 28GB 处边缘）。
5. **HYPIR（SIGGRAPH 2025，XPixelGroup，2025-07-28 开源）**= SD2.1 + LoRA（~1.0GB），单步对抗训练，官方称单卡 1.7s/1024²、可 8K 级细节、文字保真好；**非商用**；12GB 宽松（patch 512/stride 256 分块）。
6. **AuraSR-v2（fal，Apache 2.0，2024-07）**= GigaGAN 复刻（617.6M，~2.5GB，仅 4×，输入须 64 px 倍数，随机性），轻（~3–5GB），**只适合干净 AI 生成图的快速 4×**，不适合做修复（v1 对 JPEG 极敏感，v2 改善）。
7. **ComfyUI 官方模板 `utility_z_image_turbo_2k_upscaler.app`（标题 "Image Upscale: Z-Image-Turbo 2K"，2026-02-19 加入）** 的核实做法：**RealESRGAN 预放大 → Z-Image-Turbo 以中等 denoise（模板默认 0.33；0.15–0.25 贴近原图，0.25–0.35 补细节，>0.35 易出伪影除非给长 caption）在 2K 重采样**。模板默认加载 `z_image_turbo_bf16` + `qwen_3_4b`（12GB 会 offload/易 OOM，应换 H 篇的 int8_convrot 6.2GB + qwen3-4b fp8 5.63GB）；**官方 4070 显存/耗时 `[查不到]`**。
8. **Qwen-Image / Flux 没有官方「2K 放大」专用模板**：ComfyUI 本地扩散 2K upscaler 官方模板只有 Z-Image-Turbo 2K 一个；Qwen-Image-2.1（2026-09-20）主打**原生 2K 输出**（2048² 直出）+ Image Edit 模板，社区有 Qwen-Image-2.1 Restore LoRA + Tiled Upscale 工作流；Flux 侧为 img2img 低 denoise / 社区 HiFlow、MrFlow、NVIDIA PiD（2K→4K latent 解码器）——**均列可选，不列默认**（12GB 下 20B/12B 级基座本身紧张）。
9. **无参考质量指标可用但不能当保真裁判**：NTIRE 2025 x4 挑战赛与 4KAgent 均用 NIQE↓ / CLIPIQA↑ / MUSIQ↑ / MANIQA↑（另 TOPIQ-NR/NIMA）；研究同时指出 **NR 指标偏好"像细节的幻觉纹理"**、4K 下 MUSIQ 失准（需 512×512 patch 聚合 MUSIQ-P）。成品超分无 GT ⇒ 以**主观盲评 + 谨慎的 NR 指标**为主；**ComfyUI 内置指标节点 `[查不到]`**。
10. **推荐（1 主 1 备）**：主 = **ESRGAN fast 默认 + SeedVR2-3B（std）**；备 = **Z-Image-Turbo 2K 模板（hq，复用 Z-Image 档位）**；HYPIR 仅在非商用前提下作 hq 备选。

---

## 1. 方案总表（12GB 4070 视角）

> 「耗时」列若无 4070 实测，写 `[推断]` 或 `[查不到]`；「体积」是需新增下载的权重；VRAM 峰值均指整卡占用（含 ~1GB 桌面为保守口径）。

| # | 方案 / 发布方 / 日期 / license | 参数量 / 体积 / 精度档 | 12GB 可行性（显存/offload） | 耗时（1MP→4MP / 4MP→8MP 或 1MP 基准） | 质量口碑 / 适用风格 | 放大能力 | ComfyUI 调用形态 |
|---|---|---|---|---|---|---|---|
| 1 | **Real-ESRGAN x4plus / anime_6B**（xinntao，2021，**BSD-3-Clause** [官方/社区汇总]） | x4plus 16.7M / 63.9MB；anime_6B 17.1MB；fp32 权重 | **✓ 无压力**（+3–4GB，峰值 4.3GB 含桌面 [社区实测]；节点内自动 tile 512/OOM 减半） | **512→2048 ≈ 0.95s；1024→4096 ≈ 3.8s**（16GB 卡无 tile）；**4070 tile 512 的 1024→4096 ≈ 22s**（单源，H-10 两口径差 5×） | 写实：通用但皮肤/细纹可能「油画感」；动漫：anime_6B 最稳；GAN 不改构图 | 固定 4×（2× = 4× 后 `ImageScaleBy 0.5`；任意目标 = 4× 后 ImageScale） | `UpscaleModelLoader` → `ImageUpscaleWithModel` → `ImageScaleBy/ImageScale`；模型放 `models/upscale_models/`（既有） |
| 2 | **ESRGAN_4x**（xinntao，2018，Apache-2.0）/ **4x-AnimeSharp** / **BSRGAN**（均社区/早期，既有） | 各 ~63.9MB（ESRGAN 官方 RRDBNet） | ✓ 同 #1 | 同 #1 量级 `[推断]` | ESRGAN_4x 老派锐；4x-AnimeSharp 动漫插画专用（口碑好）；BSRGAN 盲退化通用；license 未逐字核 `[不确定]` | 4× | 同 #1 |
| 3 | **Real-ESRGAN general-x4v3**（xinntao，BSD-3-Clause） | 4.7M（最小）；~5MB 级 | ✓ 极低 | H200 0.02–0.03s/张、CPU 8 核 0.2s [社区实测] | 快、适合 JPEG 重压缩图；照片观感指标非最佳；Upscayl "lite" 同款 | 4× | 同 #1（需另下权重） |
| 4 | **SwinIR_4x**（JingyunLiang，Apache-2.0 [社区汇总]）/ **HAT / Real-HAT**（XPixel，CVPR 2023）/ **Swin2SR**（caidas） | 既有 SwinIR_4x 135.9MB；HAT ~20–40M `[不确定]` | ✓（SwinIR 峰值与 ESRGAN 同量级 `[推断]`） | SwinIR 比 RRDB 慢 **2–4×** [社区汇总]；HAT-L 更慢 `[推断]` | SwinIR：自然纹理/风光好、JPEG 退化照片 LPIPS 最佳（同批 14 模型实测）；HAT：PSNR SOTA；Swin2SR：浏览器 WebGPU 可用 | 4×（Swin2SR 有 2×/4×） | 同 #1（ComfyUI 支持 SwinIR/HAT 作为 upscale model；Swin2SR 需权重转换/节点 `[不确定]`） |
| 5 | **SeedVR2 3B / 7B**（ByteDance Seed，arXiv 2506.05301，2025-06；**Apache 2.0** [官方]） | 3B：fp16 6.8GB / fp8 3.4GB / int8 3.5GB / mxfp8 3.6GB / nvfp4 2.0GB；7B：fp16 16.5GB / fp8 8.2GB / int8 8.3GB / nvfp4 4.8GB；VAE 0.5GB（共享）[官方] | **✓ 3B int8/fp8 + VAE tiling（4K 静帧）/ BlockSwap 按需**；官方口径 12–16GB → FP8 + BlockSwap/VAE tiling；PotionUI：7B fp8 是 12GB 现实选择（紧）；**nvfp4 仅 Blackwell 提速，sm89 无加速** | 4070 实测 `[查不到]`；M2 Ultra MLX：3B 512→2048 25.6s / 512→4096 72.5s / 2048→8192 288s（ComfyUI 约 2× 慢）[第三方蒸馏页]；社区 blog 称 3B fp16 512 tile 峰值 9.2GB、4K 人像 55–95s/4070 `[低置信]` | **保守式**一步扩散：保结构补清晰，写实修复好、动漫也可；官方 ComfyUI 用 "conservative upscaling" 描述；有 INT8+FlashAttention 出黑图报告（关 FA / 换 fp8） | 任意 target（短边/长边像素）；单图原生 | 官方模板 `utility_seedvr2_3b_int8_upscale_image` / `utility_seedvr2_7b_int8_upscale_image`；核心链 `ImageScale → SeedVR2Preprocess → VAEEncodeTiled → SeedVR2Conditioning → KSampler(1 step) → VAEDecodeTiled → SeedVR2PostProcessing`；自定义节点 `numz/ComfyUI-SeedVR2_VideoUpscaler` 带 BlockSwap/GGUF/单图 CLI |
| 6 | **SeedVR2 1.4B 蒸馏**（社区 lvladikov，2026-10，非官方） | 2.69GB fp16（6 blocks，从 7B sharp 蒸馏） | ✓✓ 512→2048 峰值 4.65GB（3B 为 8.30GB） | M2 Ultra MLX：512→2048 20.1s、512→4096 53.9s、2048→8192 204s | 4× 内接近 7B teacher；需 drop-in custom_nodes 补丁才被 ComfyUI 识别 | 2×–4× | 需 `ComfyUI-SeedVR2-1.4B` 支持文件夹 + `seedvr2_distill_..._comfyui.safetensors` |
| 7 | **SUPIR v0Q / v0F**（Fanghua-Yu/XPixel，CVPR 2024，arXiv 2401.13627；**Non-Commercial Use Only** [官方]） | 主干 SDXL（~2.6B）+ 可选 LLaVA-13B captioner；ckpt 5.33GB；Kijai 剪枝 fp16 **2.66GB**；需标准 SDXL ckpt（6.9GB，可复用既有 SDXL 档若为标准 SDXL，非 Turbo/Lightning） | **△ 紧**：kijai 10GB 3080 可 512→1024；fp8 UNet **512→2048 <10GB**；12GB 开 FP8 可 1080p→4K [社区]；**系统内存 <32GB 可能吃紧**（kijai 测 64GB）→ 28GB 边缘；fp8 VAE 有伪影 ⇒ 用 tiled VAE | 4070 实测 `[查不到]`；45 步 + CFG schedule，通常数十秒~分钟 `[推断]` | 修复感强（压缩/噪声/模糊/人脸），但**会改写细节（LLaVA caption 引导语义重绘）**；写实照片强，平图/文字/logo 破坏性 | scale_by 倍率 + 目标 min_size | `kijai/ComfyUI-SUPIR`（已入 ComfyUI 核心）+ `SP_Supir`（SP-Nodes 单节点）；`fp8_unet` / `vae_tile_size` / `sampler_tile_size` |
| 8 | **HYPIR-SD2**（XPixelGroup / 深圳先进院董超组，SIGGRAPH 2025，arXiv 2507.20590，2025-07-28；**Non-Commercial Use Only** [官方]） | SD2.1 基座（~0.9B）+ HYPIR LoRA（`HYPIR_sd2.pth` ~1.04GB，HF 仓库共 1.23GB） | **✓✓ 宽松**（12GB 足够；patch 512 / stride 256 分块，VAE tiled） | 官方：单卡 **1.7s / 1024²**（GPU 型号未注明）；T4 Colab 可跑；4MP/8MP `[查不到]`，按像素线性 `[推断]` 7–15s/4MP | 单步对抗式（非迭代扩散）：修复旧照/胶片扫描/文字保真强，8K 级细节；可控「生成/复原」平衡与文本引导；**非商用** | 1×–8×（社区节点 `upscale` 1–8；`scale_by=factor|longest_side`） | 社区节点 `EricRollei/HYPIR-ComfyUI`（`Hyper Image Restoration/HYPIR` → HYPIR Image Restore）或 `11dogzi/Comfyui-HYPIR`；无官方 ComfyUI 模板 |
| 9 | **AuraSR-v2**（fal，2024-07-29，**Apache 2.0** [官方]） | GigaGAN 复刻 UnetUpsampler，617.6M；权重 ~2.4–2.5GB（fp32 口径 1.2GB 与 2.4GB 冲突 `[不确定]`） | ✓（估 ~3–5GB；1024² 工作内存 5GB [第三方估算]） | `[查不到]` 可靠 GPU 实测；1024²→4096² ≈ 512 个 64² tile 前向 [第三方源码分析]；CSDN 0.8s/张 `[低置信]` | 干净 AI 生成图快速 4×；**不是修复工具**（v1 对任何压缩极敏感，v2 改善）；输出偏 generative（会"发明"纹理）；随机性（每次不同） | 仅 4×（支持重叠棋盘/常数模式，约 2× 耗时） | 社区节点 `alexisrolland/ComfyUI-AuraSR`：`LoadAuraSR` → `RunAuraSR`（mode: 4x / 4x_overlapped_checkboard / 4x_overlapped_constant）；输入须 64 倍数 |
| 10 | **StableSR**（IceClear，2023/2024 IJCV；**S-Lab License 1.0 非商用（含生成图）**） | SD2.1（~0.9B）+ time-aware encoder；权重 ~数 GB `[不确定]` | ✓ 6–10GB（2K 输出）[社区汇总]；8GB+ 推荐 | 多步扩散，慢（`[查不到]` 4070） | 保真偏保守、渐进聚合采样利于大图；写实照片 | 4×（指数/CFW 控制保真-现实权衡） | 社区节点（`pkuliyi2015/sd-webui-stablesr` 为 A1111 扩展；ComfyUI 节点为社区 `[不确定]`） |
| 11 | **DiffBIR v2**（XPixelGroup，arXiv 2308.15070；**代码/权重 Apache-2.0**，基座 SD2.1 openrail++ [第三方许可核查]） | 阶段1 SwinIR + 阶段2 IRControlNet（~860M + 360M） | ✓ 8–14GB（2K 输出）；512²→2048² 8–10GB fp16 [社区汇总] | 多步扩散，慢 `[查不到]` | 盲修复综合（去噪/去模糊/JPEG/人脸）；低 guidance 时幻觉低；平图/logo 仍会改 | 4× | 社区节点 / gradio；`[不确定]` ComfyUI 原生支持度 |
| 12 | **ComfyUI 官方模板 `utility_z_image_turbo_2k_upscaler`**（Comfy-Org，2026-02-19；Z-Image Turbo 开源权重，license 见 H 篇 `[不确定]` 复核） | 模板默认：`z_image_turbo_bf16` + `qwen_3_4b` + `ae` + `RealESRGAN_x4plus`；12GB 应换 `z_image_turbo int8_convrot` 6.2GB + `qwen_3_4b fp8` 5.63GB（H 篇口径） | **△ 默认 bf16 会 offload/易 OOM**；换 int8/fp8 后可跑（与 SDXL 出图同量级 ~10–11GB `[推断]`） | 官方 4070 `[查不到]`；Z-Image 8 步 1024² ≈ 15–30s（H 篇）⇒ 2K（4MP）约 2–4× ≈ 40–120s `[推断]` | 扩散创意式 2K 重采样（RealESRGAN 预放大 → 中 denoise 重建细节）；denoise 0.33 有重释风险；适合"补细节"不适合"改构图"；给长 caption 时 >0.35 也可 | 目标 2K（megapixels/scale_by 参数）；更高需接多轮/tile | 官方模板 "Image Upscale: Z-Image-Turbo 2K"（Template Library 搜索）；节点：`UNETLoader` + `CLIPLoader(qwen_3_4b)` + `VAELoader(ae)` + `UpscaleModelLoader(RealESRGAN)` → `ImageUpscaleWithModel` → 缩放 → `VAEEncode` → `KSampler`(dpmpp_2m_sde/beta, denoise 0.33) → `VAEDecode` |
| 13 | **Qwen-Image 2.1 / Qwen-Image-Edit（2K）**（阿里通义，2026-09-20 开源，研究授权 `[不确定]`） | Qwen-Image-2.1 7B 级视觉生成 + 64ch RGBA VAE；Qwen-Image-2512 为 20B；int8_convrot 档存在 | 20B 在 12GB 必须 GGUF Q3/Q4 + fp8 TE（H 篇）；2.1（7B 级）int8 可跑 `[推断]` | 5 步 1024² ≈ 15–30s（H 篇）；2K 输出 2–3× `[推断]` | 无**专用 upscaler 模板**：官方是 `Qwen-Image-2.1 Text to Image` / `Image Edit`（原生 2048² 直出）；社区 `Qwen-Image-2.1-Restore-LoRA` + "Qwen-Image-2.1 Tiled Upscale"（每轮 ~2MP、8/25 步、tile 到 4/8MP）；Edit 可用于文字/结构保持型修图放大 | 原生 2K 生成；tile 拼 4–8MP | 官方模板（T2I/Edit）；社区恢复/LoRA 工作流 |
| 14 | **Flux 系「2K 放大」**（BFL Flux / 社区） | Flux dev 12B（GGUF Q4–Q8 常用）；FLUX.2 Klein 等 | 12GB：Flux dev Q4–Q8 GGUF 10–14GB 勉强 `[社区汇总]`；2K 扩散重绘更紧 | `[查不到]` | **无官方 2K 放大模板**；路线 = img2img 低 denoise / 社区 **HiFlow（DyPE 包，FLUX/Qwen-Image/Z-Image）** / **MrFlow**（RealESRGAN x2 + 短高分辨率细化，Qwen-Image 端到端 >10× 提速）/ **NVIDIA PiD v1.5**（像素扩散解码器，2k→4k SR4x 4-step 蒸馏，ComfyUI 模板 "PiD Latent Upscale — 4x Latent Upscale Without VAE Decode"） | 2×/4×（HiFlow 以 2× 倍增 stage） | 社区节点 / PiD 模板；**列可选** |
| 15 | **Kandinsky ImageSR 2.0**（2026，Sber/Kandinsky Lab `[不确定]`） | ~5B；int8 权重 ~5GB 级 `[不确定]` | 12GB：int8 1024×4 峰值 7.2GB；balanced 8.4GB（RTX 5090 侧测）[第三方] | `[查不到]` | 2026 新秀，独立质量测试缺失；license `[不确定]` | 任意 target | 节点包 `ComfyUI-KandinskySR` `[不确定]` |

---

## 2. 逐方案要点（只列上表未覆盖的细节）

### 2.1 既有 ESRGAN / Real-ESRGAN 家族（**fast 档主体，默认推荐**）

- **节点链**（官方内置，无需任何自定义节点）：`UpscaleModelLoader`（Load Upscale Model）→ `ImageUpscaleWithModel`（Upscale Image (using Model)）→ `ImageScaleBy`（scale_by）或 `ImageScale`（width/height, crop: disabled / center；upscale_method: lanczos/bicubic…）。模型放 `ComfyUI/models/upscale_models/`（H 篇已确认 6 个文件直接复制，`extra_model_paths.yaml` 可多目录映射）。
- **内存行为（读 ComfyUI 源码）**：`ImageUpscaleWithModel` 内置分块：`tile=512, overlap=32`，遇 OOM 自动 `tile //= 2`，低至 `<128` 才抛错；进节点前 `model_management.free_memory(...)` 会先腾显存。**这就是"零 tile 配置"的原因。**
- **耗时两口径（H-10 未决）**：`vram16`（16GB 卡 fp32 无 tile）512→2048 0.95s / 1024→4096 3.8s / 峰值 4.3GB；`flowpix`（4070，tile 512）1024→4096 ≈ 22s。H 篇已记差异未归因——**本机首测时以实际为准**。
- **质量画像**：
  - `RealESRGAN_x4plus_anime_6B`（17.1MB）：动漫/插画首选，去除噪声块、线条干净、4× 速度最快（512→2048 ≈ 0.49s [社区实测]）。
  - `RealESRGAN_x4plus`（63.9MB）：通用写实；**但它会"造纹理"**——第三方 14 模型实测里，写实照片 PSNR 反而比 bicubic 低 0.97 dB（190 张里 169 张 bicubic 更"数值近"），LPIPS 视觉相近；观感容易"油"。动漫/文字最稳。
  - `4x-AnimeSharp`（63.9MB，社区/OpenModelDB）：动漫插画高口碑（锐度好）；license 未核 `[查不到]`，商用前需确认。
  - `BSRGAN`（63.9MB）：盲退化通用（Blur/Noise/JPEG 都训过）；`ESRGAN_4x`（63.8MB）：老派锐但易过冲。
  - `SwinIR_4x`（135.9MB）：Transformer，自然纹理/风光好；同批实测 JPEG 退化照片 LPIPS 最佳（0.281）；比 RRDB 慢 2–4×。
- **轻量替代**：`realesr-general-x4v3`（4.7M，BSD-3，最快）；`HAT / Real-HAT`（PSNR SOTA，慢）；`Swin2SR`（x2/x4，transformers.js WebGPU 可跑，浏览器仅预览级）。

### 2.2 SeedVR2（**std 档推荐**）

- **身份**：ByteDance Seed，arXiv 2506.05301，2025-06；**Apache 2.0**（3B 与 7B 均同）；ComfyUI 原生支持 PR #14424。
- **架构**：一步扩散（one-step，单次前向，固定 timestep），带对抗训练的真实数据恢复；**支持单图**（不只是视频）。
- **权重档（Comfy-Org/SeedVR2 仓库）**：3B：fp16 6.8GB / fp8_e4m3fn 3.4GB / int8_convrot 3.5GB（3B 模板默认）/ mxfp8 3.6GB / nvfp4 2.0GB；7B：fp16 16.5GB / fp8 8.2GB / int8 8.3GB / mxfp8 8.6GB / nvfp4 4.8GB（另有 sharp 变体系列）；VAE `seedvr2_ema_vae_fp16.safetensors` 0.5GB。**注意**：ByteDance 2025-06 替换过 3B 权重，`seedvr2_3b_old_int8_convrot.safetensors` 是旧版权重（更平滑）——比对质量时先对齐权重版本。
- **12GB 口径**：ComfyUI-SeedVR2 README：≤8GB → GGUF Q4_K_M + BlockSwap + VAE tiling；12–16GB → **FP8 + 按需 BlockSwap 或 VAE tiling**；≥24GB → FP16 无优化。PotionUI 文档：7B fp8 是 12GB 的现实选择；12GB RTX 4070 Ti 在视频多帧 batch 曾 OOM（单图无此问题）。nvfp4 在 sm89（4070）只能跑、无 FP4 加速 [官方表述]。
- **黑图排障 [官方]**：INT8 量化 + FlashAttention 在 3090 上会全黑 → 先关 FlashAttention，再换 fp8/fp16 同尺寸文件，再验文件完整性/关实时预览。
- **官方建议**：ComfyUI 文档 tips —— **先用 `ImageScaleToTotalPixels` 把输入降到 0.35MP 再 SeedVR2**（质量更好）。对"成品图超分"来说这意味着：SeedVR2 预期是**以中低分辨率料片为输入重建到 2K/4K**；若原图已是 2K 成品，直接当输入也应可用，但官方更推荐 0.35MP 级输入。
- **单图用法**：官方模板 `utility_seedvr2_3b_int8_upscale_image`（搜索 "SeedVR2 3B Int8: Upscale Image"）与 `utility_seedvr2_7b_int8_upscale_image`；核心节点链见总表 #5；社区节点 `numz/ComfyUI-SeedVR2_VideoUpscaler` 提供 4 节点（外加 BlockSwap 配置节点、VAE Tiling、GGUF 支持、`preserve_vram`），CLI 已支持**单图直接放大（Single Image Support）**。
- **耗时（诚实边界）**：4070 官方实测 `[查不到]`。可引用参照：M2 Ultra MLX 3B 512→2048 25.6s / 512→4096 72.5s / 2048→8192 288s，且同机 ComfyUI 比 MLX 慢约 2×（44.8s vs 20–22.5s）；4070 CUDA 应快于 M2 Ultra，估 **512→2048 ≈ 5–15s、1024→2048/2048→4096 ≈ 15–60s**（`[推断]`，低置信）。社区 blog（plainupscaler 2026-12-01）给 3B FP16 512 tile/64 overlap、峰值 9.2GB、4K 人像 55–95s/4070——来源是内容站，低置信。

### 2.3 SUPIR（**不建议作为 12GB/28GB 默认**；非商用）

- **身份澄清**：论文 2024 CVPR（arXiv 2401.13627）。「13B 级」说法来自 **LLaVA-13B caption 模型**（原版需要，26.2GB tar）；扩散主干是 SDXL（~2.6B）+ 定制 VAE 编码器。kijai 的 ComfyUI-SUPIR **不包含 LLaVA**：可传入任意 caption 或完全不传（"不使用也能工作良好"）。
- **权重**：`SUPIR-v0Q.ckpt` / `SUPIR-v0F.ckpt` 5.33GB（个别镜像 6.85GB）；Kijai 剪枝 fp16 safetensors **2.66GB**；另需一个标准 SDXL checkpoint（6.9GB 原版；本机既有 Illustrious/WAI/RealVis 属 SDXL 血统，但**注意 SUPIR 只支持标准 SDXL，不支持 Turbo/Lightning 变体** [社区]；RealVis Lightning 可能不兼容）。
- **12GB 实测口径 [官方 README]**：10GB 3080 跑 512→1024；**fp8 UNet 512p→2048 用 <10GB VRAM**；24GB 可到 3072²；**系统内存 <32GB 可能出问题**（作者测于 64GB）→ 本机 28GB 属风险区；**VAE 用 fp8 会出伪影，推荐 tiled_vae**。vramdb 标注 12GB 兼容（低 VRAM 模式，估计置信度 MEDIUM）。
- **质量**：修复式重绘，人脸/严重退化老照片强；但**会改内容**（caption 语义引导），对 logo/文字/扁平插画破坏性大（第三方汇总明确列入 avoid）。
- **调用**：`kijai/ComfyUI-SUPIR`（ComfyUI 核心已并入 SUPIR 支持 PR）；节点参数 `fp8_unet`、`vae_tile_size`、`sampler_tile_size`（0=关，>0 步进 64）、`scale_by`（只缩放输入，可留 1.0 用别的节点定尺寸）、`steps`（默认 45）、`cfg_scale_start/end`（默认 4）；`SP_Supir`（SP-Nodes）是单节点封装。

### 2.4 HYPIR（**hq 档（非商用）推荐**）

- **身份**：XPixelGroup（中科院深圳先进院董超组），SIGGRAPH 2025，arXiv 2507.20590；2025-07-28 开源；Colab 免费 T4 可跑。**Non-Commercial Use Only**（代码与权重均声明）。
- **做法**：用预训练扩散模型（开源版 = **Stable Diffusion 2.1**）初始化恢复网络 + LoRA 微调，单步对抗训练（非迭代扩散、非蒸馏、无 ControlNet 适配器）；支持文本提示引导、生成/复原平衡与细节程度调节；官方 gallery 输出全部 >2K。
- **权重/磁盘**：`HYPIR_sd2.pth` ~1.04GB（HF 仓库 `lxq007/HYPIR` 共 1.23GB）；另需 SD2.1 diffusers（`stabilityai/stable-diffusion-2-1-base` 512px 或 `-2-1` 768px 更锐；原 repo 已被 SAI 下架，社区镜像 `EricRollei/SAI-SD2.1-for-HYPIR`，license creativeml-openrail-m）→ 新增约 **6GB** 磁盘（LoRA + SD2.1 diffusers 全套）。
- **12GB**：SD2.1 体量小，**12GB 很宽松**；社区 ComfyUI 节点参数 `patch_size`（默认 512）/ `stride`（默认 256）/ `upscale`（1–8，默认 4）/ `scale_by` = `factor` 或 `longest_side`（配 `target_longest_side` 给任意目标）；OOM 时降 `patch_size` 到 256–512；`model_t` 默认 200（更强恢复 200–500）。
- **速度**：官方「单卡 1.7s / 1024²」（未注明 GPU）；4MP 估 7–15s `[推断]`。
- **调用**：`EricRollei/HYPIR-ComfyUI`（ComfyUI Manager 搜 "HYPIR"，节点 `Hyper Image Restoration/HYPIR` → `HYPIR Image Restore`）、`11dogzi/Comfyui-HYPIR`；ComfyUI 官方模板/文档未收录（ComfyUI 官方 upscaling 指南未列 SUPIR/HYPIR [社区观察]）。

### 2.5 AuraSR

- **身份**：fal，`fal/AuraSR-v2`（2024-07-29；v1 2024 年中），**Apache 2.0**；GigaGAN（UnetUpsampler）复刻（基于 lucidrains/gigagan-pytorch）。
- **规格**：617.6M 参数；权重 ~2.4–2.5GB safetensors（第三方口径 1.2GB fp32 与 2.4GB 冲突 `[不确定]`）；**仅 4×**；输入边长须 64 倍数（内部 64px tile）；随机（style vector + noise）；`4x_overlapped_checkboard` / `4x_overlapped_constant` 约 2× 耗时。
- **12GB**：轻松（估权重 + 工作内存 ~5GB 级；corehu 估 3GB；axforge 估 1024² 工作内存 5GB）。**速度 `[查不到]` 可靠 GPU 实测**（1024²→4096² 要 512 个 64² tile 前向）。
- **质量**：v2 修了 v1 的「对压缩极敏感」问题；干净 AI 生成图 4× 可用、比 ESRGAN 更敢造细节；**不是修复模型**（对退化/噪点图明显劣于 SeedVR2/SUPIR 类）。
- **调用**：`alexisrolland/ComfyUI-AuraSR`（`LoadAuraSR` → `RunAuraSR`），权重放 `ComfyUI/models/upscale_models/`（`aurasr.safetensors` / `aurasr_v2.safetensors`）。

### 2.6 StableSR / DiffBIR（SD 系，旧但可用；列为参考）

- **StableSR**（IceClear，arXiv 2305.07015，IJCV 2024）：SD2.1 + time-aware encoder + CFW；**S-Lab License 1.0**：商用需许可，且**生成图同样限制商用**；6–10GB（2K 输出）[社区汇总]；保真偏向、适合忠实 4× 照片放大。ComfyUI 侧以社区节点/扩展为主 `[不确定]`。
- **DiffBIR v2**（XPixelGroup，arXiv 2308.15070）：**代码与 HF 权重（lxq007/DiffBIR-v2）均 Apache-2.0**（第三方许可核查），基座 SD2.1 openrail++；两阶段（SwinIR 去退化 → IRControlNet 重绘）；8–14GB（2K 输出），512²→2048² 8–10GB fp16；幻觉低（低 guidance），但多步扩散慢，12GB 需分块。ComfyUI 原生节点 `[不确定]`。
- 结论：**两者在 2026 已被 SeedVR2 / HYPIR / Z-Image 路线覆盖**，不作为默认；DiffBIR 因 Apache 许可可在商用场景作为备选研究。

### 2.7 ComfyUI 官方模板 `utility_z_image_turbo_2k_upscaler`（**已核实**）

- **来源核实 [官方 docs + workflow_templates 仓库 + HF Comfy-Org/Z-Image-Turbo]**：模板名 `utility_z_image_turbo_2k_upscaler.app`，标题 **"Image Upscale: Z-Image-Turbo 2K"**，加入日期 **2026-02-19**；Template Library 搜索 "Image Upscale: Z-Image-Turbo 2K" 或下载 `https://github.com/Comfy-Org/workflow_templates/blob/main/templates/utility_z_image_turbo_2k_upscaler.app.json`。
- **做法 [官方 docs/tutorials/utility/image-upscale]**：本地扩散式 2K 放大 = **RealESRGAN 预放大 → Z-Image-Turbo 中等 denoise 重采样重建 2K 细节**。`denoise` 口径：0.15–0.25 贴近原图；0.25–0.35 通过再解释补更多细节；**>0.35 易引入伪影，除非给详细 caption 而不是短 tag 列表**。**模板出厂 denoise = 0.33**。
- **模板内参数（社区抓取模板 schema，`[社区]`）**：`unet_name=z_image_turbo_bf16.safetensors`、`clip_name=qwen_3_4b.safetensors`、`vae_name=ae.safetensors`、`model_name=RealESRGAN_x4plus.safetensors`、采样 `dpmpp_2m_sde` + `beta`、参数位有 `megapixels` / `scale_by` / `denoise` / `steps` / `cfg` / `shift`（Z-Image 节点族参数，`type=lumina2`）。
- **显存需求核实**：ComfyUI 官方页**未给出 12GB/4070 的峰值或耗时数字**（`[查不到]`）。按 H 篇口径：模板默认的 bf16 UNet（11.5–12.3GB）+ qwen_3_4b（7.5–8.0GB）在 12GB 上**必然动态 offload、易 OOM**；应把 unet 换成 `z_image_turbo_int8_convrot`（6.2GB）、CLIP 换 `qwen_3_4b_fp8_scaled`（5.63GB）——这正是 H 篇给 Z-Image 档位的 12GB 生产配置；预计 2K 采样峰值 ~10–11GB（与 SDXL 1024²/1536² 同级）[推断]。
- **耗时**：`[查不到]` 官方 4070 数据；按 Z-Image Turbo 8 步 1024² ∈ 15–30s（H 篇）推 4MP（2K）约 40–120s `[推断]`；若走 offload 会更慢。

### 2.8 Qwen-Image / Flux 系“2K 放大”工作流

- **Qwen-Image**：
  - 官方模板（ComfyUI 文档 Qwen 分组）为 `Qwen-Image-2.1 Text to Image` / `Qwen-Image-2.1 Image Edit` / `Remove Background`——**不是专用 upscaler 模板**；Qwen-Image-2.1（2026-09-20 开源，7B 级视觉生成 + 64 通道 RGBA VAE）宣称为**原生 2K 输出**（最高 2048×2048 直出）。
  - 社区：`ausboss/Qwen-Image-2.1-Restore-LoRA` + 工作流 `qwen-image-2.1-restore.json`（约 2MP 单轮、8 步 Viggle Turbo / 25 步），配套 "Qwen Image 2.1 Tiled Upscale"（分块到 4/8MP，每轮保持 ~2MP）；Qwen-Image-Edit 可做指令式修图（含放大/恢复）。
  - 12GB：Qwen-Image-2512（20B）需 GGUF Q3/Q4 + fp8 TE（H 篇已判"可跑但慢，可选档"）；2.1（7B 级）int8 可跑 `[推断]`。
- **Flux**：**无官方 2K 放大模板**。可走：(a) Flux img2img 低 denoise（12GB 上 Flux dev GGUF Q4–Q8 10–14GB 偏紧）；(b) 社区 **HiFlow**（DyPE 包，flow 模型：FLUX/Qwen-Image/Krea-2/Z-Image；以 2× 倍增 stage，每 stage 在 4× 像素上做扩散，显存代价高 [社区节点说明]）；(c) **MrFlow**（2026-07，Real-ESRGAN x2 像素放大 + 低强度噪声注入 + 短高分辨率细化；Qwen-Image 端到端 >10× 提速，可迁移 FLUX.1-dev / FLUX.2 Klein / Z-Image）；(d) **NVIDIA PiD v1.5**（2026-07，像素扩散解码器，把 VAE decode+upscale 合为一步；`2kto4k_v1pt5` 变体面向 FLUX / FLUX.2 / Qwen-Image，4 步蒸馏；ComfyUI 官方模板 "PiD Latent Upscale — 4x Latent Upscale Without VAE Decode"，需 `ComfyUI-PiD` 节点）。
- **结论**：这类是「用生成基座重绘式放大」，范式上与 Z-Image-Turbo 2K 模板同族；12GB 下**优先复用已装的 Z-Image 档位**，Qwen/Flux 只在已有对应基座时选。

---

## 3. 「12GB 下怎么落地」——三档方案

> 口径：磁盘 = 需新增下载（不含 ComfyUI 本体）；VRAM = 整卡峰值（含 ~1GB 桌面）；耗时 = 4070 目标分辨率 1MP→4MP（1024²→2048²）与 4MP→8MP（2048²→4096²），无实测标注 `[推断]`。

| 档 | 组成 | 新增磁盘 | VRAM 峰值 | 耗时（1MP→4MP / 4MP→8MP） | 质量取向 / 适用 |
|---|---|---|---|---|---|
| **fast**（默认） | 既有 ESRGAN 家族：动漫 `RealESRGAN_x4plus_anime_6B` 或 `4x-AnimeSharp`；写实 `RealESRGAN_x4plus` / `SwinIR_4x`（可选加 `realesr-general-x4v3`） | **0**（既有 0.40GiB 全复用） | **~3–4.3GB**（无 tile 实测口径）；开 tile 512 更低 | 1MP→4MP ≈ **1–4s**（无 tile）/ 最高 ~22s（4070 tile 512 单源）；4MP→8MP ≈ 4–20s `[推断]` | 像素空间 GAN，不改构图、可复现；动漫最稳，写实略"油画感"；**任何场景的秒级兜底** |
| **std**（主推升级） | **SeedVR2 3B INT8/FP8**（`seedvr2_3b_int8_convrot` 3.5GB 或 `fp8_e4m3fn` 3.4GB + `seedvr2_ema_vae_fp16` 0.5GB）+ VAE tiling（必要时 BlockSwap） | **4.0GB**（fp8 3.9GB） | **~9–11GB**（VAE tiled；社区 blog 9.2GB 低置信） | 1MP→4MP ≈ 10–30s `[推断，低置信]`；4MP→8MP ≈ 40–90s `[推断，低置信]`；官方建议输入先降到 0.35MP | 一步扩散**保守式**：保结构、补清晰、细纹理更实；写实/动漫均可用；单图官方模板直接跑；**Apache 2.0** |
| **hq**（可选） | **A｜Z-Image-Turbo 2K 官方模板**（若已按 H 篇装 Z-Image 档位：int8 6.2GB + qwen3-4b fp8 5.63GB + VAE，**复用 = 0 新增**；单独装 ≈ 12GB）<br>**B｜HYPIR-SD2**（LoRA 1.0GB + SD2.1 diffusers ≈ 5GB，**非商用**） | A：0（复用）或 ~12GB；B：~6GB | A：~10–11GB；B：~6–8GB | A：40–120s `[推断]`；B：1MP ≈ 1.7s（官方，GPU 未注明）→ 4MP ≈ 7–15s `[推断]` | A：扩散创意式 2K 重采样（denoise 0.15–0.33），细节多但可能重释内容；B：单步对抗修复，旧照/文字保真强（**非商用**；商用可换 DiffBIR Apache-2.0 但更重） |

**备注：**
- SUPIR（fp8 + tiled VAE，2.66GB + 复用 SDXL ckpt）可作 hq 第四选项——**非商用 + 28GB RAM 边缘 + "会改内容"**，只建议在"老照片重度修复"场景人工按次使用，不进默认档位。
- 三档共用同一管线壳：`LoadImage → [fast: UpscaleModelLoader+ImageUpscaleWithModel | std: SeedVR2 原生链 | hq: Z-Image 模板缺省] → 目标尺寸收口（ImageScale lanczos）→ SaveImage`。
- **磁盘总账（增量最小路径）**：fast 0 + std 4.0GB = **+4.0GB**；若 Z-Image 档位已在 H 篇计划内，则 hq 复用 0 新增。D 盘 177GB 无压力。

---

## 4. 工程细节

### 4.1 目标分辨率怎么表达（scale 2×/4× 与 target 宽高二选一；保持比例；两侧对齐）

建议适配器对外只收**一种**目标表达（内部换算），推荐参数形状：

```yaml
upscale:
  target: {kind: "long_edge" | "short_edge" | "megapixels" | "scale", value: 4096 | 2.0}   # 四选一
  align: 64             # 输出边长对齐粒度（见下）
  exact_resize: true    # 模型输出后再用 lanczos 精确收到目标尺寸（可选）
  engine: "esrgan" | "seedvr2" | "zimage2k" | "hypir"
```

- **换算**：`kind=long_edge` → `s = value / max(w,h)`；`short_edge` → `s = value / min(w,h)`；`megapixels` → `s = sqrt(value*1e6 / (w*h))`；`scale` → 直接 `s`。输出 `W' = round(w*s)`, `H' = round(h*s)`——**比例由单一标量 s 保持，永不独立改宽高**（避免拉伸）。
- **4× 固定模型 → 任意目标**：ESRGAN/SwinIR 只能 4×，所以 `4× 放大 → ImageScaleBy(scale_by=目标/4)`（例如净 2× 用 0.5）或 `ImageScale(width,height, upscale_method=lanczos, crop=disabled)`。Z-Image 2K 模板与 SeedVR2 支持直接给目标尺寸（SeedVR2 用短边 `new_resolution` 或 `ImageScale` 先缩到目标再一步恢复；Qwen/PiD 用 megapixels/latent upscale）。
- **两侧对齐（align）**：
  - AuraSR：输入边长**必须 64 倍数**（内部 64 tile）。
  - SD/SDXL 系扩散（SUPIR/HYPIR/SD2.1、Z-Image 16 倍数、Qwen 32 倍数 [Eric 节点说明]、SDXL 64 倍数惯例）：对齐 **8 或 64**；ComfyUI 的 `ImageScale`/`ImageScaleToTotalPixels` 有 `resolution_steps`（64）参数可直接利用。
  - ESRGAN / SwinIR / SeedVR2：无硬约束（ImageUpscaleWithModel 对任意尺寸分块；SeedVR2 视频路径的 padding 节点可对齐到 2 的倍数）；但为 tile 边界整齐，**统一 `align=64`** 最省心。
  - 做法：先按 align 向上取整生成（`ceil(w*s/align)*align`），如要求精确尺寸且 `exact_resize=true`，最后一步 `ImageScale` 用 lanczos 收到精确 W×H（误差 <1 像素级），并在输出元数据同时记 `requested` 与 `actual`。
- **超 4×**：链式（2×→4×）或 4× 后二次 2×；SeedVR2 原生可任意 target；不要一步 8×+（AuraSR/ESRGAN 无 8× 权重）。

### 4.2 动漫 vs 写实分别用哪个

| 输入素材 | fast（秒级） | std | hq（可选） | 避免 |
|---|---|---|---|---|
| **动漫 / 插画 / 平涂线稿** | **`RealESRGAN_x4plus_anime_6B`**（首选）/ `4x-AnimeSharp`（更锐） | SeedVR2 3B（保守，保线条；官方口径 conservative） | Z-Image-Turbo 2K（denoise 0.15–0.25 贴原图；>0.25 可能引入非原始细节） | `RealESRGAN_x4plus`（在动漫上易出噪点/过锐）；SUPIR（caption 重绘会改画风）；StableSR/扩散高 denoise（丢风格） |
| **写实照片 / 写实 AI 图** | `RealESRGAN_x4plus`（通用，注意"油画感"）/ `SwinIR_4x`（自然纹理更好）/ `BSRGAN`（退化图） | **SeedVR2 3B**（补皮肤/纹理更实，保守） | HYPIR-SD2（旧照/去噪/文字，非商用）；SUPIR（重度退化人脸，非商用） | `anime_6B` / `4x-AnimeSharp`（动漫专用，写实会塑料） |
| **AI 生成但已有轻微伪影的图** | ESRGAN 系（不会修伪影，只放大） | SeedVR2（可轻微重释伪影） | Z-Image 2K（denoise 0.25–0.33 可重释；>0.35 风险） | 指望超分修手指/结构错误（官方文档明确：先用修图模型修，再超分） |
| **干净 AI 生成图（要快 4×）** | ESRGAN 系 | **AuraSR-v2**（轻量 4×，64 倍数；仅生成图） | — | 用 AuraSR 处理 JPEG/旧照（v1 极敏感；v2 也不作修复） |
| **文字 / logo / 产品图** | 保守：`RealESRGAN_x4plus` / `BSRGAN` / `SwinIR_4x`（不动语义） | SeedVR2（保守） | HYPIR（文字保真强，非商用）；DiffBIR 低 guidance（Apache） | SUPIR / 任何高 denoise 生成式（会改写文字） |

### 4.3 放大后是否要 `tile`、tile 尺寸建议（防 OOM）

- **像素空间模型（fast 档，ComfyUI 内置）**：**不需要手动设**——`ImageUpscaleWithModel` 内置 `tile=512, overlap=32`，OOM 自动折半到 128 再抛错；用 WAS 节点可手控 `tile_size=512`（大图快但吃显存，OOM 就降 256）/ `overlap=32`（提高减接缝）/ `upscale_factor` 1–16。
- **SeedVR2（std）**：单图 4K 输出开 **VAE tiling**（官方：12GB 级 4K 静帧开）；tile 参考：**1024 px + 128 overlap**（seedvr2.net 指南口径）或 **512 px + 64 overlap**（4K 人像保守口径，`[社区]`）；PotionUI 默认 `tile 2048 / overlap 256` 是上限（VAE 会按实时空闲 VRAM 自己收小）；BlockSwap 仅在确实 OOM 时轻量启用（`blocks_to_swap` 3B 0–32 / 7B 0–36；越大越省显存越慢）。
- **SUPIR**：`vae_tile_size` / `sampler_tile_size` 置 >0（64 的倍数，常用 512）；**VAE 不要用 fp8**（伪影），用 tiled VAE。
- **HYPIR**：`patch_size=512 / stride=256` 为默认；OOM 降 `patch_size` 到 256（stride 相应减半保持约 50% 重叠）。
- **Z-Image / Qwen 2K 扩散**：VAE 用 tiled decode（`VAEDecodeTiled`）或 Ultimate SD Upscale 分块；2K 单张一般一档过；4MP→8MP 优先分块重绘（每块 ~2MP）而非整图硬扩。
- **通用判据**：显存余量 <1.5GB 或目标 >4MP 就上 tile；tile 过小会掉质量/出接缝（overlap 需 ≥ 32–64 或 12.5% tile）。**放大后（生成式）才会引入 tile 接缝**；GAN 像素路径的接缝风险低得多。

### 4.4 结果质量指标（无参考指标？还是主观）

- **学术/竞赛常用无参考指标**（NTIRE 2025 x4 挑战赛 + 4KAgent 等 2025–2026 工作）：**NIQE ↓、CLIPIQA ↑、MUSIQ ↑、MANIQA ↑**（另有 TOPIQ-NR / TOPIQ-IAA / NIMA）。NTIRE 2025 同时用全参考 PSNR/SSIM/LPIPS/DISTS（仅在有 GT 的 bicubic 降采样合成集上可算）。
- **重要警告（别把它当裁判）**：
  - 4KAgent（arXiv 2507.07105，2025-07）明确指出：**4K 以上时现有 NR 指标与人类判断可能失配**，MUSIQ 因多尺度结构对超高分不敏感 → 提出 **MUSIQ-P（512×512 非重叠 patch 取均值）**；评测高分辨率应做 **patch-based** 统计。
  - F2IDiff 论文（2025-12）指出：NR-IQA 指标（NIQE/CLIPIQA/MUSIQ/MANIQA）会**偏好带幻觉纹理的图**而不利保真图——OSEDiff 的 NR 分数更好但出现"鸟的幻觉"。
  - ⇒ 对"成品图超分"，**无 GT 场景主判据 = 人工主观盲评（A/B 排列、裁切 100% 对照）**；NR 指标只作辅助趋势（同模型不同 tile 的回归监测），**不设通过阈值**。
- **落地建议**：① 建固定 3–5 张基准图（动漫 1 / 写实人像 1 / 写实风景 1 / 文字 logo 1），每 engine 固定参数出图，记 `engine/参数/耗时/峰值 VRAM`；② 主观盲评 + 可选 NR 指标（patch 化）做回归；③ 具体「什么分数算合格」**无权威阈值 `[查不到]`**。
- 常用实现库：`pyiqa` / `IQA-PyTorch`（NIQE、CLIPIQA、MUSIQ、MANIQA 均有实现）——**本次未直接检索核对** `[不确定]`；ComfyUI 是否有现成指标节点 **`[查不到]`**（大概率无内置，需自定义节点/离线 python 算）。

---

## 5. 推荐（1 主 1 备）与不确定项

### 5.1 推荐

- **主推**：**fast（既有 ESRGAN 家族）作默认 + std（SeedVR2 3B INT8/FP8）作质量升级**。
  - 理由：fast 零成本零风险秒级兜底（动漫 `anime_6B`/`AnimeSharp`、写实 `x4plus`/`SwinIR_4x`）；std 是 2025–2026 里**官方 ComfyUI 原生单图模板 + Apache 2.0 可商用 + 12GB 官方档位明确（FP8 + VAE tiling）**的最稳选择；合计新增磁盘仅 **4.0GB**（SeedVR2 3B int8 + VAE）。
  - 管线：`fast 先出 4× → 必要时 SeedVR2 在 0.35–1MP 料片上做保守恢复 → ImageScale 收到目标`。
- **备选**：**hq = Z-Image-Turbo 2K 官方模板**（若 H 篇的 Z-Image 档位已装，则**零额外磁盘**；denoise 0.15–0.25 保守、0.25–0.33 补细节；需把模板 bf16 换成 int8_convrot + qwen3-4b fp8）。若仅做旧照/文字修复且**非商用**，用 **HYPIR-SD2**（+6GB，12GB 宽松，1.7s/1MP 官方口径）替代 hq。
- **不推荐进默认档**：SUPIR（非商用 + RAM 边缘 + 改写内容）、StableSR（非商用 + 老）、AuraSR（只适合干净生成图且缺可靠速度数据）、Qwen/Flux 2K（12GB 基座太紧、无专用模板）。

### 5.2 不确定项

| # | 项 | 现状 | 处置 |
|---|---|---|---|
| J-1 | SeedVR2 3B 在 4070 上的实测耗时/峰值 | 官方文档无 4070 数字；community blog 9.2GB/55–95s 低置信 | 首装后实测 0.35MP→2K、1MP→2K、2K→4K 三点回填 |
| J-2 | ESRGAN 1024→4096 两口径差 5×（3.8s vs 22s，H-10） | 未归因（tile/精度/整卡口径） | 本机实测 + 记 tile 是否触发 |
| J-3 | HYPIR「1.7s/1024²」的 GPU 型号 | 官方新闻未注明 | 本机实测 4MP 耗时 |
| J-4 | SUPIR 在 28GB 系统内存是否稳定 | kijai：<32GB 可能有问题（测于 64GB） | 若启用，先跑 512→2048 观察换页；否则不用 |
| J-5 | AuraSR-v2 权重体积/速度 | 1.2GB(fp32 估算) vs 2.4–2.5GB(safetensors) 冲突；GPU 速度无可靠源 | 需用时以实际文件为准并实测 |
| J-6 | 4x-AnimeSharp / BSRGAN / SwinIR / HAT / Swin2SR 逐字 license | 本次未逐一打开 LICENSE；社区汇总称 SwinIR/HAT 为 Apache-2.0、Real-ESRGAN 为 BSD-3 | 商用前逐仓库核 LICENSE |
| J-7 | Z-Image Turbo 2K 模板在 12GB（换 int8+fp8 后）的峰值/耗时 | 模板默认 bf16 在 12GB 会 offload；换档后数字未实测 | 首测抓 `system_stats` vram_free + 单图耗时 |
| J-8 | Qwen-Image-2.1 / Flux 系无官方 upscaler 模板 | 只有原生 2K 生成 + 社区 restore/tiled/HiFlow/MrFlow/PiD | 仅在已装对应基座时作为实验路径 |
| J-9 | 质量指标口径 | NR 指标非保真裁判（幻觉偏好/4K 失配）；无阈值标准；ComfyUI 无内置节点（`[查不到]`） | 主观盲评为主，NR patch 统计为辅，不设阈值 |
| J-10 | Z-Image Turbo / PiD / Kandinsky SR 2.0 的 license | 本次未核 | 商用前核 LICENSE |

---

## 6. 来源（URL + 日期 + 置信度）

| # | 来源 | 日期 | 置信 | 用于 |
|---|---|---|---|---|
| 1 | ComfyUI Docs — Image Upscaling in ComfyUI（`https://docs.comfy.org/tutorials/utility/image-upscale`） | 2026-11-11 改 | 高 [官方] | Z-Image-Turbo 2K 模板做法/denoise 口径/SeedVR2 0.35MP 提示/ESRGAN 用途表/1K→4K 联盟节点耗时 |
| 2 | ComfyUI Docs — SeedVR2（`https://docs.comfy.org/tutorials/utility/seedvr2`） | 2026-12-01 改 | 高 [官方] | 3B/7B 文件清单与体积/单图模板名/Apache 2.0/黑图排障 |
| 3 | Comfy-Org/Z-Image-Turbo HF + workflow_templates（`https://huggingface.co/Comfy-Org/Z-Image-Turbo`；`.../templates/utility_z_image_turbo_2k_upscaler.app.json`） | — | 高 [官方] | 模板名/存在性（2026-02-19） |
| 4 | ComfyUI Docs — Z-Image catalog（`https://docs.comfy.org/catalog/models/alibaba/z-image`） | 2026-12 | 高 [官方] | 模板列表与加入日期 |
| 5 | numz/ComfyUI-SeedVR2_VideoUpscaler README（`https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler`；HF 镜像 `numz/SeedVR2_comfyUI`） | 2025-07~2026-08 | 高 [官方] | 12–16GB→FP8+BlockSwap/VAE tiling；8GB→GGUF Q4；BlockSwap 范围；单图 CLI |
| 6 | lvladikov/SeedVR2-1.4B（`https://huggingface.co/lvladikov/SeedVR2-1.4B`） | 2026-10 | 中 [社区实测] | 蒸馏 1.4B 体积/峰值/MLX 耗时/ComfyUI ~2× 口径 |
| 7 | PotionUI docs — seedvr2（`https://raw.githubusercontent.com/PotionUI/PotionUI/refs/tags/v0.3.0/docs/models/seedvr2.md`） | — | 中 [社区] | 7B fp8 是 12GB 现实选择；tile 2048/overlap 256 上限；12GB 4070 Ti 多帧 OOM |
| 8 | plainupscaler — SeedVR2 12GB workflow（`https://plainupscaler.com/blog/best-seedvr2-face-upscale-workflow-12gb-vram-2026`） | 2026-12-01 | 低 [社区 blog] | 3B FP16 512 tile/64 overlap、9.2GB、4K 人像 55–95s/4070（仅参照） |
| 9 | seedvr2.net — tiled 8K guide（`https://seedvr2.net/blog/tutorials/seedvr2-ttp-tiled-8k-upscale-no-vram-crash-2026`） | 2026-07/08 | 低-中 [社区] | 12GB 档位表（3B FP8/GGUF、VAE tiling 1024/128、BlockSwap 轻量） |
| 10 | kijai/ComfyUI-SUPIR README（`https://github.com/kijai/ComfyUI-SUPIR`；PR 镜像） | 2025-10~2026 | 高 [官方封装] | 10GB 3080 512→1024；fp8 512→2048 <10GB；RAM <32GB 警告；VAE fp8 伪影；不支持 Turbo/Lightning；非商用声明 |
| 11 | Kijai/SUPIR_pruned HF（`https://huggingface.co/Kijai/SUPIR_pruned`）；camenduru/SUPIR（`.../camenduru/SUPIR`） | 2024–2026 | 中 [社区] | 2.66GB fp16 剪枝；5.33GB ckpt；LLaVA-13B 26.2GB |
| 12 | RunningHub — SUPIR 显存表（`https://www.runninghub.cn/post/1902001768077926402`） | 2025-03-18 | 中 [社区实测] | 12G 开 FP8 可 1080×1920→2160×3840；10GB 512→1024 |
| 13 | comfy.icu — SP_Supir / SUPIR Upscale（`https://comfy.icu/node/SP_Supir`；`.../Replicate_cjwbw_supir`） | 2025–2026 | 中 [社区] | 12GB 最低、fp8/tile 建议、非商用 |
| 14 | XPixelGroup/HYPIR README（`https://github.com/XPixelGroup/HYPIR`）+ 中科院深圳先进院/科技日报 | 2025-07-28 | 高 [官方] | SIGGRAPH 2025；SD2.1 开源版；1.7s/1024²；8K 细节；Non-Commercial 声明；T4 Colab |
| 15 | HYPIR HF（`https://huggingface.co/lxq007/HYPIR`；镜像 `ngoctham/HYPIR`） | 2025-07~2026-08 | 中 [社区] | HYPIR_sd2.pth ~1.04GB；仓库 1.23GB |
| 16 | EricRollei/HYPIR-ComfyUI（`https://github.com/EricRollei/HYPIR-ComfyUI`）；11dogzi/Comfyui-HYPIR；SAI-SD2.1-for-HYPIR（`https://huggingface.co/EricRollei/SAI-SD2.1-for-HYPIR`） | 2025-10~2026-10 | 中 [社区] | 节点名/参数 patch_size 512 stride 256 / upscale 1–8 / longest_side；SD2.1 原 repo 下架与镜像 |
| 17 | fal/AuraSR-v2 HF（`https://huggingface.co/fal/AuraSR-v2`）；axforge catalog；comfy.icu AuraSR nodes（`.../AuraSR-AuraSRUpscaler`、`LoadAuraSR`）；sceneworks 源码分析（GitHub） | 2024-07~2026-11 | 中 [官方+社区] | 617.6M/Apache 2.0/4× only/64 倍数/v1 压缩敏感 v2 修复/2.4GB/模式/512 tile 前向 |
| 18 | ai-media.co.jp 14 模型实测（`https://ai-media.co.jp/upscale-benchmark/`） | 2026-11-09 | 中 [社区实测] | realesr-general-x4v3 H200 0.02s/CPU 0.2s/BSD-3；RealESRGAN x4plus 照片 PSNR 低于 bicubic；SwinIR-L JPEG 照片 LPIPS 最佳；SUPIR/StableSR 非商用 |
| 19 | MohamedAbdallah-14/prompt-to-asset 17a/17b/SYNTHESIS（GitHub） | 2026-04-19 | 中 [社区汇总] | ESRGAN/SwinIR/HAT 家族特性/SwinIR 慢 2–4×/DiffBIR 8–14GB 2K/StableSR 6–10GB/许可矩阵 |
| 20 | redlamp H2/B-super-resolution（GitHub） | 2026-09-30 | 中 [第三方许可核查] | DiffBIR Apache-2.0；StableSR S-Lab NC；SUPIR/HYPIR SupPixel NC；ESRGAN Apache-2.0；Real-ESRGAN BSD |
| 21 | DeepWiki — sd-webui-stablesr licensing（`https://deepwiki.com/pkuliyi2015/sd-webui-stablesr/1.3-licensing-information`） | 2025-04 | 中 [社区] | S-Lab 1.0：生成图亦禁商用 |
| 22 | ComfyUI 源码 nodes_upscale_model.py（GitHub/HF 镜像） | 2024–2026 | 高 [官方源码] | tile 512 / overlap 32 / OOM 折半至 128；memory_required 估算；WAS 节点 tile 512/overlap 32 |
| 23 | arXiv 2507.07105 4KAgent（`https://arxiv.org/html/2507.07105`） | 2025-07-09 | 高 [论文] | NR 指标（NIQE/CLIPIQA/MUSIQ/MANIQA）；4K 失配；MUSIQ-P patch 法 |
| 24 | NTIRE 2025 x4 挑战赛报告（CVF Open Access） | 2025 | 高 [论文] | 指标集合 PSNR/SSIM/LPIPS/DISTS/NIQE/MANIQA/MUSIQ/CLIP-IQA；restoration vs perceptual 双赛道 |
| 25 | F2IDiff arXiv 2512.24473 | 2025-12-29 | 中 [论文] | NR-IQA 偏好幻觉、不适合判保真 |
| 26 | OrcaRouter — Qwen-Image-2.1 workflow 解析；EricRollei Eric_Qwen_Edit_ExperimentsREADME；ausboss/Qwen-Image-2.1-Restore-LoRA | 2026-03~2026-10 | 中 [社区] | Qwen-Image-2.1 原生 2K 输出、7B 级、int8_convrot、模板只有 T2I/Edit、Restore LoRA + Tiled Upscale |
| 27 | comfy.icu HiFlow；GitHub ttulttul/ComfyUI-FlowMatching-Upscaler；wildminder/ComfyUI-DyPE；Xingyu-Zheng/MrFlow；NVIDIA PiD v1.5（ComfyUI Wiki） | 2025-10~2026-12 | 中 [社区/新闻] | Flux/Qwen/Z-Image 2K 放大路线（HiFlow 2× 倍增、MrFlow RealESRGAN x2+细化、PiD 2kto4k 4-step） |
| 28 | Tokenstrom — Kandinsky SR 2.0 vs SeedVR2 vs SUPIR vs Real-ESRGAN | 2026-11-27 | 中 [社区汇总] | Kandinsky ImageSR 2.0 ~5B int8 7.2GB@1024×4；SeedVR2 int8 3.46GB / 7B 8.33GB / FP16 16.5GB |
| 29 | GitHub dsh-short-video-studio docs/video-upscale.md | 2026-09-24 | 中 [社区实测] | SeedVR2 原生链节点序（SeedVR2Preprocess→VAEEncodeTiled→SeedVR2Conditioning→KSampler(1 step)→VAEDecodeTiled→SeedVR2PostProcessing）；视频场景 7× 慢于像素链路 |
| 30 | GitHub ethanfel/ComfyUI-SeedVR2_VideoPathUpscaler README | 2026-08-20 | 中 [社区] | SeedVR2 单图支持 / "divisible by 2 with lossless padding" 对齐口径 |

---

## 7. 交接状态（三段结构）

- **(1) 工程过程**：完成外部调研（13 次 websearch + 2 次官方 docs webfetch），核实 15 个候选方案（既有 ESRGAN 家族 / SeedVR2（含 1.4B 蒸馏）/ SUPIR / HYPIR / AuraSR / StableSR / DiffBIR / Z-Image-Turbo 2K 官方模板 / Qwen-Image & Flux 2K 路线 / 轻量替代 / Kandinsky SR 2.0），顺带核对 H 篇 ESRGAN 两口径与 H 篇 Z-Image 12GB 口径的承接关系。
- **(2) 交接状态**：**已闭合（调研笔记）**；本机实测未做（本任务范围 = 外部调研 + 只写 1 个笔记文件）；上游四锚规划未进入。
- **(3) 最终结果**：本文件 `J_image_upscale.md`（方案总表 §1、12GB 三档 §3、参数/模型选择/tile/指标 §4、推荐与不确定项 §5、来源 §6）。下一步（待主线程/规划）：把 §4.1 目标分辨率参数形状纳入超分适配器设计；首装后回填 J-1/J-2/J-7 三项实测。
