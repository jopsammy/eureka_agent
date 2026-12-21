# H_image_engine_tiers — 生图「引擎档位」设计与 12GB 资源评估（SDXL 系 / Z-Image Turbo / 可选档）

> 调研日期：2026-12-15 ｜ 范围：只读调研（websearch 10 次），只写本文件，不改其它任何文件
> 规划三问结论：Q1=是｜Q2=否｜Q3=否｜定档=L0
> 标注约定：**[官方]** = 厂商/官方仓库/官方模板/官方文档；**[社区实测]** = 第三方实机测量；**[社区]** = 社区教程/汇总/经验（非实测原文）；**[推断]** = 基于以上事实的工程判断，未实测；**[不确定]** = 来源冲突或缺失。
> 上游关系：本文件是 `media-modules` 研究序列的 H 篇；基座格局见 `D_image_base.md`，独立复核见 `V2_independent_verify_image.md`。本机事实：RTX 4070 12GB（Ada sm89，fp8 可用）· 系统内存 28GB · D 盘 177GB · 既有 SDXL 家底（Illustrious XL v2.0 / WAI Illustrious SDXL v150 / RealVisXL V50 Lightning，各 6.46GB 剪枝 fp16）+ 角色 LoRA + controlnet++ union sdxl promax（2.34GB）+ ESRGAN 系列 + VAE；生图引擎选定 **ComfyUI**（将装，另装不动 `D:\aki-sd-webui\`，权重**复制**进来）。
> **所有数字均为公开证据，本机未实装、未实测。**
> **补录（2026-12-15 第二轮，本文件内 §9–§12）**：新增 ① ComfyUI 内存管理/档位切换约束（§9）② ComfyUI 安装形态与经核实的启动参数（§10）③ `D:\aki-sd-webui\...\models\` 逐文件字节清单（本地只读实测，§11）④ 新增来源（§12）。已有 §0–§8 数字保留，冲突处在该节内以「补录」标注。

---

## 0. 结论速览（TL;DR）

1. **「Illustrious 系 + LoRA」完全适合作为一个「引擎档位」**。档位不是「一种引擎」，而是「**同一 ComfyUI 引擎下的一套 workflow 模板 + 权重组 + 默认参数 + 兼容域（LoRA/ControlNet/分辨率/量化值域）**」的命名组合。Illustrious / WAI / RealVis 三档共享同一套 SDXL 节点图，只是 checkpoint、默认步数/CFG、LoRA 触发词不同；Z-Image Turbo 是第二套节点图（不同 loader/采样设置）；Qwen-Image 2512 / MOSS-Image 是可选档。
2. **SDXL 系在 12GB 上不需要任何量化**：6.46GB fp16 checkpoint 全驻留，1024² 出图整卡峰值约 10–11GB 量级，1536² / hires 2× 峰值约 11.3GB 仍不 OOM（[社区实测]，4070）。档位默认量化档 = **fp16（none）**，无第二量化档。
3. **Z-Image Turbo 在 12GB 上「能跑 bf16 但会 offload；生产默认应量化/降精度」**——不是「必须 GGUF」：官方给了 `int8_convrot`（6.2GB）、`qwen_3_4b_fp8_mixed`（5.63GB）这类为 12GB 准备的 NVIDIA 友好档；社区 GGUF（Q5_K_S 5.24GB / Q4_K_M 4.98GB）是 8GB 卡路线，在 12GB 上用来「留显存给 LoRA/ControlNet」或做备选。bf16 全量（UNet 11.5–12.3GB + TE 7.5–8.0GB）在 12GB 上必然走 ComfyUI 动态 offload、首 token 编码阶段易 OOM（bf16 TE 必须换 fp8 或卸载到 CPU）。
4. **4070 级耗时（公开实测）**：Illustrious XL 1024² 28 步 ≈ **9–10s**、1536² ≈ 23s、hires 1.5× ≈ 29s、hires 2×（latent）≈ 46s；Z-Image Turbo 8 步 1024² ≈ **15–30s**（GGUF Q4 在 4070 上有 38s 单源）。RealESRGAN x4plus 放大 512→2048 ≈ 1s、1024→4096 ≈ 4s（+3–4GB VRAM；4070 上开 tile 512 有 22s 实测，差异大见 §7）。
5. **Qwen-Image 2512（20B）**：12GB 能跑但必须 GGUF Q3/Q4（Q4_K_M ≈13GB > 12GB → offload）+ fp8 文本编码器（5–9GB）+ Lightning LoRA 降步，慢，**列为可选档、不列默认**。**MOSS-Image（5B）**：官方 12GB 路线存在（int8 5.41GB + w4a8 编码器 7.34GB + VAE 0.25GB），3060 12GB 实测 9.7GB 峰值 / ~137s@1MP·50 步，**可跑但生态幼，列可选、不列默认**。
6. **适配器 `--engine` + `--quant` + `--resolution` 可行**：三者正交——`--engine` 选 workflow 模板 + 默认参数；`--quant` 是**引擎内枚举**（不同 engine 合法值不同，须做 (engine, quant) 校验）；`--resolution` 是预设枚举 + 自定义 `WxH`（SDXL 64 倍数、Z-Image 16 倍数），并联动 shift / hires / tile 等派生参数。值域见 §6。

---

## 1. 本机资源基线（约束）

| 项 | 值 | 对档位的影响 |
|---|---|---|
| GPU | RTX 4070 12GB，Ada sm89，fp8（e4m3）可用 | SDXL fp16 舒适；Z-Image 可选 int8/fp8 档；**nvfp4（4.5GB）面向 Blackwell（sm100+），sm89 不适用** [推断] |
| RAM | 28GB | ComfyUI offload 的「书架子」：ComfyUI 动态 VRAM 会把装不下的权重放系统内存（[社区实测] 4070 跑 2026 大模型主内存用到 ~8.4–9.9GB（SDXL 系）以上；Z-Image 社区建议 32GB）。28GB 够用但同机不要并存第二个推理栈 |
| 磁盘 | D 盘 177GB | SDXL 家底复用 ≈0 新增；Z-Image 全组件 ~25GB（bf16）或 ~13GB（int8+fp8 TE）；Qwen 2512 ~20GB+；MOSS ~13GB |
| 既有权重 | SDXL 系 3 个 6.46GB + LoRA + union promax 2.34GB + ESRGAN/SwinIR + VAE | 复制进 `ComfyUI/models/{checkpoints,loras,controlnet,upscale_models,vae}` 即可直接用（[官方] 目录约定；`D_image_base.md §2.2`） |

---

## 2. 档位 A：Illustrious / WAI / RealVis（SDXL 系）

### 2.1 精度与量化：不需要量化

- SDXL UNet 6.46GB（剪枝 fp16）在 12GB 卡上**全量驻留 VRAM**；RTP 实测 Illustrious XL v2.0 在 4070 12GB 上 1024² 28 步整卡峰值约 11.3GB、1536²/1248×1824 也未 OOM（最大 ~11.3GB）[社区实测，rikei-life 2026-11-01]。独立复核侧参考：Illustrious-XL-v2.0 约 10.9GB GPU 内存 [社区，gridpup，经 V2 引]；最低 8GB 可跑 [社区，insiderllm 2026-02-28，经 V2 引]。
- **默认精度 = fp16（ComfyUI `CheckpointLoaderSimple` 原生加载，无需任何精度插件/GGUF 节点）**。SDXL 的 GGUF/fp8 量化社区确实有，但需求来自 6–8GB 卡；12GB 上没有理由用（量化只换显存余量，不换速度；还多一层节点与精度损失）[推断]。
- 精度相关注意：ComfyUI 对 fp16 checkpoint 自动处理 VAE（`--fp16-vae` / 自动 cast）；如遇 VAE 黑图用 fp32 VAE（`--fp32-vae`）或 tiled decode [推断/常识]。
- LoRA 不改变权重精度，运行时合并/旁路；多个 LoRA 叠加时显存略增（可忽略，<0.5GB 量级）[推断]。

### 2.2 典型参数（ComfyUI，4070 实机验证口径）

| 参数 | Illustrious XL v2.0 / WAI v150（动漫） | RealVisXL V50 Lightning（写实） |
|---|---|---|
| 节点图 | `CheckpointLoaderSimple` → `LoraLoader` → `CLIPTextEncode`(pos/neg) → `EmptyLatentImage` → `KSampler` → `VAEDecode` → `SaveImage` | 同左 |
| steps | **28**（赶量 20） [社区实测] | **4–8**（Lightning 蒸馏）[社区/推断] |
| cfg | **5** [社区实测] | **1–2** [社区/推断] |
| sampler / scheduler | `euler_ancestral` / `normal` | `dpmpp_sde` 或 `euler_ancestral` / `karras`（Lightning 常用）[社区] |
| 分辨率 | **1024×1024**（竖图 832×1216；官方支持 512²–1536² 与 1248×1824）[社区实测/官方 v1.0 说明] | 1024×1024 / 832×1216 [社区] |
| 提示词 | 句首加质量 tag `masterpiece, best quality`；Danbooru tag 体系 [社区实测] | 自然语言；配 `asianGirlsFace_v1` 等写实 LoRA |
| 负面 | 常规负面（lowres, bad anatomy…）；CFG 5 下有效 | CFG 1–2 下负面几乎无效 |
| 耗时 | 1024²：12 步 4.4s / 20 步 7.1s / **28 步 9–10s**；1536² 23s；1248×1824 24s；首图含加载 ~113s（HDD） | 1024² 8 步约 3–4s [推断，按步数比例] |

> WAI v150 与 Illustrious 同源（SDXL/Illustrious 血统），未见 WAI 专属 4070 实测；参数直接沿用 Illustrious 惯例 [推断]。

### 2.3 Hires fix（ComfyUI 两条路，4070 实测）

来源：[社区实测] rikei-life 2026-11-01（ComfyUI 0.43；latent 路用 0.30 测）。

| 路线 | 节点链 | 1024² → 2048² 总耗时 | 备注 |
|---|---|---|---|
| **latent（推荐做默认）** | `LatentUpscaleBy`(scale 1.5 或 2.0, `nearest-exact`/`bilinear`) → 第二 `KSampler`(denoise **0.4–0.55**, steps 20–28 或减半) → `VAEDecode` | 1.5×→1536²：**~29s**；2.0×→2048²：**~46s** | 快；denoise 过高会改构图 |
| **pixel（细节优先）** | `VAEDecode` → `UpscaleModelLoader`(RealESRGAN_x4plus_anime_6B) → `ImageUpscaleWithModel` → `ImageScaleBy`(scale_by 0.5，4× 模型→净 2×) → `VAEEncode` → `KSampler`(denoise 0.4–0.55) → `VAEDecode` | 2.0×→2048²：**~60s** | 先用放大模型补纹理再低 denoise 重绘 |
| 直接 1536×1536 直出 | `EmptyLatentImage` 1536×1536，单次采样 | ~23s（28 步） | 能做，但 SDXL 在 1024² 训练，过大可能出现「人物分裂/多头」[社区实测+社区]；Illustrious 有官方支持 1536² 的说法，**默认仍建议 1024²→hires** |
| 2048² 直出 / 4096² 重绘 | — | — | 12GB 在 2048² 重绘已用满（余量 ~1GB），4096² 直绘「很难」→ 用 Ultimate SD Upscale 分块 [社区实测] |

- VRAM：以上各路径峰值均 **~11.0–11.3GB**（整卡），余量约 1GB → 跑图时关浏览器/其它 GPU 程序 [社区实测]。
- **HyperTile**（ComfyUI 内置节点）是 SDXL 高分辨率省显存的备选（切分 attention tile），1536²/2048² 逼近 OOM 时可用，轻损质量 [官方 Comfy-Org 节点页 2026-07]。

### 2.4 LoRA（节点与权重）

- 节点：`LoraLoader`（同时 patch MODEL 与 CLIP：`strength_model` / `strength_clip`）或 `LoraLoaderModelOnly`（仅 UNet）；文件放 `models/loras/`。
- 权重：角色/概念 LoRA 常用 0.6–1.0（0.7–0.85 为稳）；触发词从 Civitai 页面抄；quality tag 保留。
- 生态：Illustrious 系是 Civitai 最大生态（~294k 模型 / ~285k LoRA，2026-10；月新增 Illustrious LoRA 7,695）[社区，D 篇]。既有星铁角色 LoRA、AnbyDemara、onlyfans makeup XL 等**直接复用**（同架构）；`asianGirlsFace_v1` 配 RealVisXL。
- LoRA 与基座绑定（跨架构不通用）：Illustrious LoRA 只能配 SDXL 档，**不能**配 Z-Image [官方/社区]。

### 2.5 ControlNet（既有 controlnet++ union sdxl promax 2.34GB）

- 文件落点：`ComfyUI/models/controlnet/controlnet-union-sdxl-1.0-promax.safetensors`。
- 两套节点方案：
  - **Advanced-ControlNet 插件（推荐，union 专用）**：`ACN_ControlNet++LoaderSingle`（选中 union 模型 + 控制类型）→ `ACN_AdvancedControlNetApply`（weight 0.9，start 0%，end 80%）；预处理用 `comfyui_controlnet_aux` 的 AIO Aux Preprocessor [社区，comfyui.org 2025-04-28；公众号 Union 文章 2025-10-13]。
  - **核心节点（简版）**：`ControlNetLoader` → `ControlNetApplyAdvanced`（strength / start_percent / end_percent）[社区教程]。
  - 传统路径：`ControlNetLoader` 加载 union + 额外「设置 union ControlNet 类型」节点选控制类型；**预处理节点不可省**（不加预处理时工作流能跑但 ControlNet 不生效）[社区]。
- 控制类型（union promax，12 类控制 + 自动）：openpose / depth / canny / lineart / scribble / soft edge / normal / seg / tile / inpaint / …（union 自动识别亦可）[社区]。
- **显存**：SDXL + 1 个 ControlNet 在 1024² 总占用 **10–14GB**（base 8–10GB + CN 2–4GB）[社区，insiderllm 2026-02-06] → 12GB 卡上 **ControlNet 与 hires 不要叠**（1024² 单次采样 + CN 可，再 hires 大概率 OOM [推断]）；CN 与 LoRA 可叠（LoRA 开销小）。
- 注意：union 模型**只支持 SDXL**（配 SD1.5 会报模型不匹配）[社区]。

### 2.6 Inpaint（SDXL，非 inpaint 专用 checkpoint）

- 核心链路：`LoadImage`（+ `MaskEditor` 涂抹）→ `VAEEncodeForInpaint`(`grow_mask_by` 6–8) 或 `SetLatentNoiseMask` → `KSampler`(denoise **0.6–0.85**, steps 20–28) → `VAEDecode` → `SaveImage`。
- 若用 inpaint 专用模型（9 通道）→ `InpaintModelConditioning`（image + mask + vae + pos/neg）→ `KSampler`。
- 社区工作流常用 `only-masked inpaint`（mask 内裁切重绘，等价 A1111 only masked）与 `ComfyUI-Inpaint-CropAndStitch`（推荐，省显存）；ADetailer 对应物 = Impact Pack 的 `FaceDetailer` [社区]。
- 说明：控制类型里也有 inpaint（union promax 的 controlnet-inpaint），可与 ControlNet 叠（但不建议同时叠 ControlNet + ControlNet Inpaint [社区]）。

### 2.7 AI 放大（ESRGAN 系列）

- 节点：`UpscaleModelLoader`（Load Upscale Model）→ `ImageUpscaleWithModel`（Upscale Image (using Model)）→ 可选 `ImageScaleBy` 缩放；模型放 `models/upscale_models/`（既有 ESRGAN/RealESRGAN/SwinIR 直接复制）。
- 耗时与显存（公开实测）：
  - RealESRGAN_x4plus，512→2048 ≈ **0.95s**，峰值 4.3GB（整卡，含 ~1GB 桌面）；1024→4096 ≈ **3.8s**；`RealESRGAN_x4plus_anime_6B` 512→2048 ≈ 0.49s；**+3–4GB VRAM**（16GB 卡 fp32 测）[社区实测，vram16 2026-10-29]。
  - 4070 + x4plus + tile 512，1024→4096 ≈ **22s** [社区实测，flowpix 2026-10-23]。两者差 5×，推测差异来自 tiling/精度/是否含首次加载 [不确定]。
  - 4096² 大图建议设 `tile_size`（节点没有 tile 参数时用 Ultimate SD Upscale 分块）；4GB 卡 2048² 输入可能 OOM [社区]。
- 备注：Real-ESRGAN 是 GAN 超分「补纹理不动构图」；写实人像皮肤/衣物细纹可能「油画感」，动漫/文字最稳；追求「重绘式放大」用 hires / SeedVR2 等 [社区实测 vram16 + 社区]。

---

## 3. 档位 B：Z-Image Turbo（6B，S3-DiT，Apache 2.0）

### 3.1 模型文件（Comfy-Org 拆分文件，官方）

| 组件 | 文件（`Comfy-Org/z_image_turbo` split_files） | 大小 | ComfyUI 目录 | 加载节点 |
|---|---|---|---|---|
| 扩散模型 bf16 | `z_image_turbo_bf16.safetensors` | **12.31GB**（HF 页）/ 11.46GB（官方模板 model link 标）[不确定，同文件两口径] | `models/diffusion_models/` | `UNETLoader`（Load Diffusion Model） |
| 扩散模型 int8 | `z_image_turbo_int8_convrot.safetensors` | **6.2GB** | 同上 | 同上 |
| 扩散模型 nvfp4 | `z_image_turbo_nvfp4.safetensors` | 4.5GB | 同上 | 同上（**sm89 不适用** [推断]） |
| 文本编码器 bf16 | `qwen_3_4b.safetensors` | **7.49GB**（模板）/ 8.04GB（社区汇总） | `models/text_encoders/` | `CLIPLoader`（模板 widget：type `lumina2`；社区文档亦写 `qwen_image` [不确定]） |
| 文本编码器 fp8 | `qwen_3_4b_fp8_mixed.safetensors` | **5.63GB** | 同上 | 同上 |
| 文本编码器 fp4 | `qwen_3_4b_fp4_mixed.safetensors` | 3.48GB | 同上 | 同上 |
| VAE | `ae.safetensors`（`z-image-ae`） | **319.8MB** | `models/vae/` | `VAELoader` |

> 来源：[官方] docs.comfy.org Z-Image-Turbo 教程、Comfy-Org workflow_templates `image_z_image_turbo.json`；[社区] lvladikov README（2026-10-18）、zimageturbo.ai（2026-11 更新）。
> ⚠️ VAE 与 Flux 的 `ae.safetensors` **同构不同权重**——必须单独放置/改名 `z-image-ae.safetensors`，别覆盖 Flux VAE [社区，artokun skill 2026-07]。

### 3.2 是否必须量化？——「bf16 能跑但会 offload；生产默认降精度」

显存账本（社区汇总，wanvideogenerator 2026-11-03）：UNet + TE（Q5 GGUF ~2.9GB）+ VAE 0.3GB + 运行时 ~2.0GB（1024²）→ **Q4_K_M 约 10.2GB（余 ~1.8GB）/ Q8_0 约 12.4GB（装不下，每步付 offload）**。

| 档位 | 磁盘（UNet / TE） | 12GB 上峰值 VRAM | 4070 级耗时（1024², 8步） | 质量 | 定位 |
|---|---|---|---|---|---|
| **bf16 + bf16 TE** | 12.3 / 8.0 GB | 装不下（合计 ~20GB）→ ComfyUI 动态 offload；**TE 在 prompt 编码阶段易 OOM**（社区提示 bf16 Qwen3-4B 可把 12GB 打爆） | 首图慢（权重大量换入换出）；有源称「12GB 能跑 full bf16（自动 offload）」「≥12GB 用标准 bf16 工作流」 | 100% | 仅当「离线批量、可等」；默认不选 |
| **int8_convrot + qwen_3_4b_fp8_mixed**（推荐默认） | 6.2 / 5.63 GB | 约 8–11GB [推断：6.2+~2.9 活跃+VAE+runtime] | **15–30s** [社区实测区间] | 官方称 int8 为 Apple Silicon 也用；视觉近无损 [官方/推断] | **12GB 默认档** |
| **bf16 UNet + fp8 TE** | 12.3 / 5.63 GB | UNet 仍超 → offload，慢 | 20–40s+ [推断] | ~bf16 | 不推荐（不如 int8 常驻） |
| **GGUF Q8_0** | 7.22GB | 12.4GB（含 TE）→ 装不下 | 「能跑但慢到不可用」（12GB 论坛口径）[社区] | ~无损 | 16GB+ 卡用 |
| **GGUF Q6_K** | 5.91GB | 紧，可能触发 offload [V2] | — | 近无损 | 12GB 边缘 |
| **GGUF Q5_K_S** | 5.24GB | 可常驻 [V2] | ~15–25s | 很好 | 12GB 备选 |
| **GGUF Q4_K_M** | 4.98GB | ~10.2GB 预算；**实测 1024² 10.2GB / 38s**（4070 单源）；1152² 11.8GB 可、1280² 12.5GB OOM；batch 2 可（11.2GB），batch 4 OOM [社区实测，CSDN] | 15–38s | 「95%+」类 | 要留显存给 LoRA/ControlNet 时用；8GB 卡默认 |
| nvfp4 4.5GB | 4.5GB | — | — | — | **Blackwell 专用**，4070 不列 |

- 来源：[官方] Comfy-Org 拆分文件清单（int8 6.2GB / nvfp4 4.5GB / fp8 TE 5.63GB）；[社区实测] 4070 Turbo 8 步 ~18–22s（zimage.run 2026-07-17）、12GB GGUF 15–30s（felipedpm HF 2025-12-01；zimageturbo 2026）；CSDN 2026-03-31（Q4_K_M，4070 38s / 峰值 10.2GB）；[社区] wanvideogenerator 2026-11-03（Q4_K_M 12GB 默认 / Q8_0 不 offload 装不下）；V2 复核（Q6_K 紧、Q5_K_S 5.24GB、Q6_K 5.91GB，unsloth 仓）。
- ⚠️ CSDN 同文另给「steps 20–30、CFG 7–10」的建议，与官方 Turbo 参数（8 步、CFG 1）**直接冲突**（疑似把 Turbo 当 Base/普通模型），该文只取其显存/分辨率数字，参数不采信。
- **结论**：**不是「必须 GGUF」**；12GB 上「**可以不量化，但代价是 offload 慢 + TE OOM 风险**」→ 默认用官方 `int8_convrot` + `qwen_3_4b_fp8_mixed`；想省磁盘/留余量走 GGUF `Q5_K_S`/`Q4_K_M`（需装 `ComfyUI-GGUF`，节点 `UnetLoaderGGUF` + `CLIPLoaderGGUF`）；GGUF 用 `qwen_3_4b_Q4_K_M.gguf` 等量化版或 fp8 TE，**不要 bf16 TE**。

### 3.3 参数（官方模板 + 社区共识）

| 参数 | 值 | 来源 |
|---|---|---|
| 节点链 | `UNETLoader` + `CLIPLoader`(type 见 §3.1) + `VAELoader` → `ModelSamplingAuraFlow`(shift **3**) → `KSampler` + `EmptySD3LatentImage`(1024×1024, batch 1) → `VAEDecode` → `SaveImage` | [官方] workflow 模板 [社区] freakyjolly 2026-12-02 |
| steps | **8**（8–10 可小幅加细节；>10–12 起过熟：蜡质皮肤/色斑/对比过曝） | [官方] / [社区实测] |
| cfg | **1.0**（蒸馏固化，负面提示词基本无效；cfg>1 每步多跑一遍负面，耗时约 2×） | [官方模板] / [社区] |
| sampler / scheduler | **`res_multistep` + `simple`**（官方）；备选 `euler` / `euler_ancestral` + `beta`（肤质/时尚）、`dpmpp_sde` + `beta`（最锐）、`euler` + `sgm_uniform`（低步数降噪） | [官方模板] + [社区] |
| shift | **3**（1024 级）；**7**（2K 级）；范围 1.0–4.0 | [官方/社区] |
| 分辨率 | **1024×1024** 默认；1280×720 / 720×1280 / 1152×896 / 896×1152；社区称 1328×1328 构图质量更好；两侧须 16 倍数；不要直接 4K（先 2K 再放大） | [官方模板/AMD 文档/社区] |
| 负面提示词 | 无效（CFG 1）→ 把「不想要的东西」写进正向（如 `clean background, no text`） | [社区] |
| 启动参数禁忌 | `--use-sage-attention` 下 Z-Image 出黑图/乱码 → 用 `--use-pytorch-cross-attention` | [社区，artokun skill] |
| 备注 | ComfyUI ≥0.38 原生支持；模板在「Workflow Templates → Z-Image-Turbo」（子图 `Text to Image (Z-Image-Turbo)`） | [官方] |

### 3.4 LoRA / ControlNet / img2img / inpaint（Z-Image Edit 未发布）

- **LoRA**：ComfyUI 原生 `LoraLoaderModelOnly`（或 `LoraLoader`），文件 `models/loras/`；**只能用 Z-Image 系 LoRA**（Flux/Qwen-Image LoRA 不兼容）[官方 nunchaku 文档]；权重 0.6–1.0 [社区]；生态：Civitai `ZImageTurbo` 约 9.7K LoRA（2026-10，V2 复核）。另有「步数 LoRA」（2-step / 4-step / 8-step LoRA，给 Base 用；Turbo 默认不启用）与「Extra LoRA」（任何步数都生效）[社区 lvladikov README]。
- **ControlNet**：官方 `alibaba-pai/Z-Image-Turbo-Fun-Controlnet-Union-2.1`（与 1.0），单文件 **6.25GB**，放 `models/model_patches/`（不是 `models/controlnet/`）；节点：`ComfyUI-nunchaku` 的 `nunchaku-z-image-turbo-controlnet` 工作流、或社区 `ComfyUI-Z-Image-SDNQ` / ComfyUI 内置实验节点 `ZImageFunControlnet`（输入：model / model_patch / vae / image / inpaint_image / mask；strength 0.65–0.80）[社区，2026-01~10]。**12GB 上 6.25GB patch + 6.2GB int8 UNet + TE 会紧 → 需 offload，未有 4070 实测** [不确定]。
- **img2img**：标准 `LoadImage` → `VAEEncode` → `KSampler`(denoise 0.3–0.7，Turbo 蒸馏模型 denoise 宜低)；工作流模板（Civitai DA_z-image_turbo_controlnet_v6，2026-11-04）提供 txt2img / img2img / inpaint / outpaint / only-masked inpaint / ControlNet / LoRA manager / SeedVR2 放大，作者标 **12GiB VRAM** [社区]。
- **inpaint**：**Z-Image Edit / Omni-Base 截至 2026-12-10 仍「to be released」、无公开权重**（V2 已独立复核）→ 无官方编辑模型。社区替代：① Fun-ControlNet-Union 2.1 的 `inpaint_image`/`mask` 输入（ControlNet inpaint 模式）；② 通用 `SetLatentNoiseMask` / `VAEEncodeForInpaint` + 低 denoise 重绘（Turbo 下 denoise 0.5–0.75）；③ `ComfyUI-Z-Image-SDNQ` 节点自带 inpaint/i2i/ControlNet/LoRA；④ 真要做高质量编辑，换 Qwen-Image-Edit-2511（20B）或 FLUX.2 klein（编辑向）[社区]。
- **hires / 放大**：① 1024²/1MP 生成 → `UpscaleModelLoader`(RealESRGAN_x4plus / anime_6B) → `ImageUpscaleWithModel` → `ImageScaleBy`(0.5) → 可选 `VAEEncode` → `KSampler`(denoise 0.4–0.6) [社区 v2.0 工作流]；② 直接 2K 生成（shift 7），耗时约 1MP 的 2–3 倍 [推断/社区]；③ SeedVR2 / 扩散放大（社区工作流已集成）。

---

## 4. 生图引擎档位建议表（3–5 档 + 2 可选）

> 档位定义：**ComfyUI 引擎下的「workflow 模板 + 权重文件组 + 默认参数 + 兼容域」命名预设**；`--engine` 即选档。

| 档位 | 适用场景 | 默认量化档 | 可用量化档选项 | 分辨率惯例 | 预估 VRAM（整卡峰值） | 预估耗时（4070 12GB） | 质量与生态备注 |
|---|---|---|---|---|---|---|---|
| **`sdxl_illustrious`** | 动漫角色 / 插画 / 角色 LoRA 主战场 | **fp16**（不量化） | `none/fp16`（唯一） | 1024×1024（832×1216、1216×832；上限 1248×1824）；hires 1.5× → 1536²；2× → 2048² | 1024² ~10GB；1536²/hires ~11.3GB | 1024² 28 步 **9–10s**；1536² 直出 23s；hires 1.5× 29s；hires 2× 46s（pixel 路 60s） | 生态最大（Illustrious 月新 LoRA 7.7k）；落后 2026 动漫新贵约 1 代；提示词句首 `masterpiece, best quality` |
| **`sdxl_wai`** | 动漫（WAI 风味 / 与既有角色 LoRA 触发词匹配） | **fp16** | 同 Illustrious | 同 Illustrious | 同 Illustrious | 同 Illustrious | 与 Illustrious 同参数同节点图，仅换 checkpoint；收益=既有 WAI 向 LoRA 适配 |
| **`sdxl_realvis`** | 写实人像 / 质感头像 / 场景（存量） | **fp16** | `none/fp16` | 1024×1024 / 832×1216；hires 1.5× denoise 0.35–0.5 | ~10GB | 1024² 4–8 步约 3–4s [推断] | Lightning 4–8 步 CFG 1–2；baked VAE；写实落后 2026 基座 1–2 代；配 `asianGirlsFace_v1` 等；海报文字别指望 |
| **`zimage_turbo`** | 写实 / 通用 / 中文短标题（2026 主基座） | **int8_convrot（6.2GB）+ qwen_3_4b_fp8_mixed（5.63GB）** | `int8`（默认）· `bf16`（offload，TE 须 fp8）· `gguf_q5_k_s`（5.24GB）· `gguf_q4_k_m`（4.98GB）· `gguf_q6_k`（边缘）；`nvfp4` 不适用 | 1024×1024 默认；1152×896 / 896×1152 / 1280×720；1328×1328（社区）；2K 需 shift=7；**≤1152²（GGUF Q4 实测 1280² OOM）** | **8–11GB**（Q4_K_M 预算 10.2GB） | **15–30s**（8 步；GGUF Q4 单源 38s） | Apache 2.0；~9.7K LoRA（Z-Image 专用）；ControlNet Union 2.1（6.25GB patch，12GB 待实测）；无官方 Edit（inpaint 靠 mask/ControlNet/社区节点）；禁 `--use-sage-attention` |
| **`qwen_image_2512`**（可选） | 中文长文字 / 版式海报（少量精品） | **GGUF Q4_K_M（13.1GB）+ 文本编码器 fp8/Q4（5–9GB）**，配 Lightning LoRA | `gguf_q3`（7.8–8.8GB）· `gguf_q4`（默认）· `gguf_q5/fp8`（更强但更慢） | 1024×1024 默认（1328×1328 原生但耗时 +50%） | **超 12GB → 必须 offload**（低显存模式） | **推断 1–3 min/图**（GGUF；Lightning LoRA 8 步可显著降；5090 约 1.2s/步参考） | 中文文字/版式最强开源之一；Apache 2.0；只做「备选」不做默认 |
| `moss_image`（可选，暂不列默认） | 长中文文字 + JSON 版式（海报排版） | int8_convrot 5.41GB + qwen3.5_9b_w4a8 7.34GB + flux2-vae 0.25GB | `int8`（12GB 路由）· `int4`/`gguf_q4_k_s`（8GB 路由，需实验节点）· `gguf_q3_k_m` | 1MP 级 | 3060 12GB 实测 9.7GB | 3060：~137s@1MP·50 步；4070 推断 ~80–110s；有 8 步 turbo LoRA | 2026-10 新，Apache 2.0；生态很幼；ComfyUI 原生节点（Comfy-Org 单文件） |

**推荐默认组合**（4 默认档 + 1 可选）：`sdxl_illustrious` / `sdxl_wai` / `sdxl_realvis` / `zimage_turbo`（+ `qwen_image_2512` 可选）。
**磁盘预算**：SDXL 三档复用既有权重（0 新增，复制）+ Z-Image int8 档 ~12.5GB（+GGUF 备选 ~5GB）+ Qwen 可选 ~20GB。

---

## 5. 额外：Qwen-Image 2512 / MOSS-Image 在 12GB 上是否真可跑

- **Qwen-Image 2512（20B）**：**可跑但吃力**——GGUF Q4_K_M 本身 ~13GB（超 12GB 卡）+ Qwen2.5-VL 文本编码器 fp8 ~9.4GB（不卸载放不下）→ 必须靠 ComfyUI offload / Low-VRAM 模式；Unsloth 明确「RAM+VRAM 总可用内存须 > GGUF 体积」，默认 40 步、1024²，Lightning LoRA 可降到 8/4 步；4070 无公开实测，推断 1–3 min/图 → **列可选档，不列默认**。来源：[官方 Unsloth 2026-01-14]、[社区 byteshape GGUF]、V2 I3。
- **MOSS-Image（5B）**：**可跑**——官方 12GB 路线 = `moss_image_sft_int8_convrot` 5.41GB + `qwen3.5_9b_w4a8_gptq` 7.34GB + `flux2-vae_small` 0.25GB（下载 13.0GB，正是 ComfyUI MOSS 模板文件）；3060 12GB 实测峰值 9.7GB、1MP/50 步 ~137s；有 8 步加速版与 turbo LoRA → 4070 推断 ~80–110s；但生态很新（2026-10），**列可选、不列默认**。来源：[社区 mossimage.org 2026-10]、[社区 InvokeAI 文档 2026-11-13]。

---

## 6. 适配器参数化设计（`--engine` + `--quant` + `--resolution` 可行性）

**结论：可行**，且三者天然正交：

```text
--engine      → 选 workflow 模板（节点图）+ 权重组 + 默认 steps/cfg/sampler/scheduler/shift + 兼容域
--quant       → 引擎内枚举（决定用哪个权重文件 + 哪个 loader 节点）；须按 engine 校验
--resolution  → 预设枚举或 WxH（决定 EmptyLatent 尺寸 + 派生：shift / hires 路径 / tiled VAE）
```

| 参数 | 值域（per engine） | 说明 |
|---|---|---|
| `--engine` | `sdxl_illustrious` \| `sdxl_wai` \| `sdxl_realvis` \| `zimage_turbo` \| `qwen_image_2512`（可选）\| `moss_image`（可选） | 每个 engine 对应一个 workflow JSON 模板 + 权重清单 + 默认参数 |
| `--quant` | `sdxl_*`：`fp16`（默认，等价 `none`）<br>`zimage_turbo`：`int8`（默认）· `bf16` · `gguf_q8` · `gguf_q6` · `gguf_q5` · `gguf_q4`<br>`qwen_image_2512`：`gguf_q4`（默认）· `gguf_q3` · `gguf_q5` / `fp8`<br>`moss_image`：`int8`（默认）· `int4` · `gguf_q4` | **引擎内枚举**，非法组合（如 `sdxl_illustrious` + `gguf_q4`）直接报错；`nvfp4` 不开放（sm89 不适用） |
| `--resolution` | 预设：`1024x1024`（全档默认）、`832x1216`、`1216x832`、`1248x1824`、`1152x896`、`896x1152`、`1280x720`、`720x1280`、`1328x1328`、`1536x1536`、`2048x2048`；自定义 `WxH` | 受限规则：SDXL 须 64 倍数、Z-Image/Qwen/MOSS 须 16 倍数；SDXL 直接 >1536² 建议改走 hires；Z-Image 1024² 外自动切 shift（2K→7） |
| `--hires`（建议加） | `none`（默认）\| `1.5x` \| `2x` \| `esrgan_x4` | SDXL：`LatentUpscaleBy` + 二段 KSampler(denoise 0.4–0.55)；Z-Image：ESRGAN→scale_by→可选低 denoise 重绘 |
| `--lora` | 引擎域：SDXL 档 = SDXL/Illustrious LoRA 列表；Z-Image 档 = Z-Image LoRA；**跨档在校验期拒绝** | 每 LoRA 带 `strength_model` / `strength_clip` |
| 覆盖项 | `--steps` `--cfg` `--shift` `--sampler` `--scheduler` `--seed` `--batch` | 缺省取档位默认（见 §2.2 / §3.3） |

**档位默认参数表（供适配器内置）**：

| engine | steps | cfg | sampler / scheduler | shift | 其它 |
|---|---|---|---|---|---|
| sdxl_illustrious / sdxl_wai | 28 | 5 | euler_ancestral / normal | — | quality tag 自动前缀（可关） |
| sdxl_realvis | 6（4–8） | 1.5（1–2） | dpmpp_sde / karras | — | — |
| zimage_turbo | 8 | 1.0 | res_multistep / simple | 3（2K→7） | 负面词置空 |
| qwen_image_2512 | 40（Lightning 8） | 2.5–4（按官方卡） | 待官方模板确认 [不确定] | — | — |
| moss_image | 50（turbo 8） | 3 | — | 5 | 默认 50 步 |

**显存/资源门（适配器侧建议）**：同一时刻只允许 1 个生图任务（12GB 单卡，SDXL+CN/hires 峰值 ~11GB）；任务前查 `avail ≥ 6144MB`（AGENTS §4.16 精神）；单次 ≤5min（Qwen 2512 首跑可能触线 → 需拆或豁免流程）。

---

## 7. 不确定项 / 待实测（V 清单）

| # | 项 | 现状 | 处置 |
|---|---|---|---|
| H-1 | **本机全部未实测** | 所有 VRAM/耗时均为公开证据 | 首装后用固定 seed 跑一轮基准（SDXL 1024²/1536²/hires、Z-Image int8/Q4、ESRGAN）回填本文件 |
| H-2 | Z-Image **bf16 在 12GB 能否稳跑** | 来源冲突：freakyjolly（2026-12）「12GB runs full bf16 with auto offloading」vs aifoss（2026-10）「bf16 Qwen3-4B 编码器在 12GB 会 OOM，需 fp8 TE 或 CPU」vs 微信指南「≥12GB 可直接 bf16」 | 实测对比 bf16 / int8 / Q4；默认先 int8 |
| H-3 | Z-Image `int8_convrot` vs GGUF 在 4070 上的速度 | 无直接对比实测；CSDN 的 38s/10.2GB 单源且其参数建议可疑 | 实测 |
| H-4 | Z-Image CLIPLoader `type` | 官方模板 widget 为 `lumina2`；artokun 文档写 `qwen_image` | 以安装后 ComfyUI 模板 JSON 为准 |
| H-5 | Z-Image ControlNet Union 2.1（6.25GB patch）在 12GB 可跑性 | 无 4070 实测；社区工作流标 12GiB（估） | 实测；不成就用 inpaint mask 通用路径 |
| H-6 | Z-Image VAE 文件名 | 官方 `ae.safetensors` 与 Flux VAE 同名但权重不同 → 必须另存 `z-image-ae.safetensors` | 安装时防覆盖 |
| H-7 | `nvfp4`（4.5GB）在 sm89 | 推断仅 Blackwell 支持 | 不开放该档 |
| H-8 | RealVisXL V50 Lightning 的步数/CFG | 采用社区惯例（4–8 步、CFG 1–2、dpmpp_sde/karras）；本机 aki `params.txt` 有历史参数但未在本任务核读 | 首次用 aki 历史参数或 Civitai 页对照 |
| H-9 | Hugging Face 上 `z_image_turbo_bf16.safetensors` 体积 | 12.31GB（HF 页/社区汇总）vs 11.46GB（官方模板 model link） | 下载以 HF 实际为准 |
| H-10 | ESRGAN 1024→4096 耗时两口径差 5× | 3.8s（vram16，16GB 卡 fp32 无 tile）vs 22s（flowpix，4070 tile 512） | 实测本机 + 既有 RealESRGAN/SwinIR 模型 |
| H-11 | Qwen-Image 2512 在 4070 的实测耗时 | 无公开 4070 数据；5090 GGUF ~1.2s/步为参考；推断 1–3min | 若启用可选档，先跑 1 张计时 |
| H-12 | Qwen-Image 2512 采样默认（steps/CFG/shift/sampler） | 本次未单搜到官方模板值（Unsloth 提 40 步、1024² 默认、Lightning 8/4 步） | 以 ComfyUI 官方模板 JSON 为准 |
| H-13 | MOSS-Image 4070 耗时 | 只有 3060 12GB 实测（137s@50 步） | 若启用，实测 |
| H-14 | WAI v150 专属实测 | 无（沿用 Illustrious 参数） | 实测确认 CFG/步数 |

---

## 8. 关键数字来源索引（URL + 日期 + 类型）

**SDXL 系**
- Illustrious XL 参数/耗时/VRAM 实测：https://rikei-life.com/illustrious-settings/ （2026-11-01，RTX 4070 12GB，ComfyUI 0.43.0）[社区实测]
- ComfyUI Hires.fix 实测（latent/pixel 路，RealESRGAN_x4plus_anime_6B）：https://rikei-life.com/comfyui-hires-fix/ （2026-11-01）[社区实测]
- 4070 跑 6 个 2026 模型（含 Illustrious XL v2.0，1024²/1536² 均完成，主内存 8.4–9.9GB）：https://rikei-life.com/rtx4070-image-models/ （2026-10-31）[社区实测]
- SDXL + ControlNet 显存账本（1024² 总 10–14GB；CN 2–4GB）：https://insiderllm.com/pdfs/controlnet-guide-beginners.pdf （2026-02-06）[社区]
- ControlNet union 节点（ACN_ControlNet++LoaderSingle → ACN_AdvancedControlNetApply，weight 0.9 / start 0% / end 80%；模型 controlnet-union-sdxl-1.0-promax）：https://comfyui.org/en/day-to-night-transformation-post-production （2025-04-28）[社区]；中文 Union 用法/踩坑：http://mp.weixin.qq.com/s?__biz=MzkzNjY2NDM0Mw==&mid=2247485090&idx=1&sn=f17f612f4486c610fd5c7feabe583c0f （2025-10-13）[社区]；xinsir6/ControlNetPlus：https://github.com/xinsir6/ControlNetPlus [官方]
- HyperTile（SDXL 高分辨率省显存，tile_size 256 / swap_size 2）：https://comfy.icu/node/HyperTile （2026-07-17）[官方 Comfy-Org 节点]
- RealESRGAN 实测（x4plus 512→2048 0.95s / 1024→4096 3.8s / +3–4GB；anime_6B 0.49s）：https://vram16.ullu-egg.com/en/models/real-esrgan/ （2026-10-29）[社区实测]
- 4070 RealESRGAN x4plus tile 512 1024→4096 22s：https://flowpixai.com/ai-art/aihuihushengge-9c6f4b.html （2026-10-23）[社区实测]

**Z-Image Turbo**
- 官方教程（8 步、16GB、拆分文件、模板链接）：https://docs.comfy.org/tutorials/image/z-image/z-image-turbo.md [官方]
- 官方 workflow 模板 JSON（文件体积、CLIPLoader type、节点链）：https://raw.githubusercontent.com/Comfy-Org/workflow_templates/refs/heads/main/templates/image_z_image_turbo.json [官方]
- 官方设置汇总 + 12GB 跑 bf16（auto offload）、8GB 用 INT8/GGUF、模板节点值：https://freakyjolly.com/comfyui-z-image-turbo-guide/ （2026-12-02）[社区]
- 拆分文件体积 + int8_convrot/nvfp4/fp8_mixed/fp4_mixed + step LoRA 逻辑 + CFG>1 耗时 2×：https://huggingface.co/lvladikov/ComfyUI-Nodes-and-Workflows/blob/main/Z-Image/README.md （2026-10-18）[社区]
- 文件体积汇总（bf16 12.31GB / qwen 8.04GB / fp8 5.63 / fp4 3.48）：https://zimageturbo.ai/fr/z-image-turbo-comfyui-workflow （2026-11 更新）[社区]
- GGUF 档位与 12GB 账本（Q4_K_M 4.98GB 默认 / Q8_0 7.22GB 装不下 / 10.2GB vs 12.4GB）：https://wanvideogenerator.com/blog/z-image-turbo-gguf-guide （2026-11-03）[社区]
- 12GB 兼容结论（bf16 ~16GB 含 TE offload；8–10GB FP8/GGUF；4070→FP8/GGUF Q8；TE 易 OOM）：https://aifoss.dev/blog/z-image-turbo-self-hosting-comfyui-setup-2026/ （2026-10-16）[社区]
- 4070 速度表（Turbo 8 步 ~18–22s；Base 28 步 ~45–50s）：https://zimage.run/blog/zi-143-z-image-base-vs-turbo-en-20260717 （2026-07-17）[社区]
- 4070 Q4_K_M 显存/分辨率/批量极限（10.2GB/38s；1152² 11.8GB；1280² OOM；batch 3 边缘；**其步数/CFG 建议与官方冲突，不采信**）：https://blog.csdn.net/weixin_31486261/article/details/157498718 （2026-03-31）[社区实测·低可信]
- 12GB 最低要求/15–30s/32GB RAM 建议：https://huggingface.co/felipedpm/z-image-turbo-GGUF-confyui （2025-12-01）[社区]
- 零基础指南（steps 8–9 / CFG 1.0 / euler / sgm_uniform / shift 3 / 2K 7；≥12GB 可 bf16；未量化 qwen_3_4b >6GB）：http://mp.weixin.qq.com/s?__biz=MzkxMTYyMTAzNA==&mid=2247498939&idx=1&sn=1e149e96e383a0f381f86cb9e6ce74de （2025-12-02）[社区]
- AMD 教程（steps 4–10 / cfg 1.0–2.0 / euler、res_multistep / normal、simple / shift 1–4 默认 3.0 / 最长边 ≤1024）：https://developer.amd.com/playbooks/zh-CN/comfyui-image-gen/ [官方·AMD]
- 社区 skill（禁 `--use-sage-attention`→`--use-pytorch-cross-attention`；VAE 须独立文件；1328×1328；ControlNet 强度 0.65–0.80；LoRA 0.6–1.0；负面无效）：https://github.com/artokun/comfyui-mcp/blob/main/plugin/skills/z-image-txt2img/SKILL.md （2026-07-31）[社区]
- nunchaku Z-Image 文档（LoRA 必须 Z-Image 兼容；controlnet 放 `models/model_patches`；官方 ControlNet 仓）：https://raw.githubusercontent.com/nunchux-ai/ComfyUI-nunchaku/d4a9c9c921e962b14e3e9d11a41f2fde1c0a8cc4/docs/source/workflows/zimage.rst [官方·nunchaku]
- Z-Image SDNQ 节点（t2i/i2i/inpaint/ControlNet/LoRA，q8/q4；ControlNet 文件名 Union-2.1-8steps）：https://github.com/ComfyNodePRs/PR-comfyui-zimage-sdnq-c1cce1a3 （2026-01-03）[社区]
- Z-Image 全能工作流（txt2img/img2img/inpaint/outpaint/only-masked/ControlNet/LoRA/SeedVR2，估 12GiB，ControlNet patch 6.25GB）：https://sweettea.co/resources/z-image-turbo-txt2img-img2img-inpaint-outpaint-onlymasked-inpaint-controlnet-lora-manager-caption-adetailer-seedvr2-v6-0-civitai-workflow-2221604-release-3047642 （2026-11-04）[社区]
- Z-Image-Edit / Omni-Base 仍未发布（截至 2026-12-10）：见 `V2_independent_verify_image.md` I1 行（localaimaster 2026-11-02 等）

**Qwen-Image 2512 / MOSS-Image**
- Unsloth Qwen-Image-2512 教程（Q4_K_M ~13.1GB；总内存 > GGUF；1024²/1328²；40 步；Lightning 8/4 步）：https://unsloth.ai/docs/models/tutorials/qwen-image-2512.md （2026-01-14）[官方·Unsloth]
- ByteShape GGUF（7.77–16.87GB；TE ~5.1GB + VAE 0.25GB；5090 GGUF ~1.2s/步；量化换显存不换吞吐）：https://huggingface.co/byteshape/Qwen-Image-2512-GGUF [社区量化]
- InvokeAI Qwen-Image 文档（Q4_K_M ~13GB + TE fp8 9.4GB；Low-VRAM）经 V2 I3 引 [社区·官方文档]
- MOSS-Image 12GB 文件路线与 3060 12GB 实测（9.7GB / ~137s@50 步；默认 50 步 CFG3 shift5；8 步版）：https://mossimage.org/ [社区汇总]
- MOSS-Image 实测参考（RTX 4090 bf16：transformer 10.2GB / Qwen3.5 9B TE 16.8GB；32GB RAM）：https://invoke.ai/users-guide/models/local-models/moss-image/ （2026-11-13）[官方·InvokeAI]
- MOSS GGUF（Q8_0 5.314GiB / Q4_K_S 3.226GiB；需 ComfyUI-MOSS-GGUF）：https://huggingface.co/axiomofmind/Moss-Image-base-GGUF （2026-10-15）[社区]

---

## 9. ComfyUI 内存管理与「引擎档位」切换约束（补录 · 2026-12-15）

> 来源以 [官方] docs.comfy.org 启动参数页（2026-12 抓取）+ ComfyUI 源码片段（model_management.py / server.py，2026-06~09 版本）+ ComfyUI 官方博客 Dynamic VRAM（2026-03-25）为主；社区实测另注。

### 9.1 执行模型：单进程 = 单队列 = 串行

- **一个 ComfyUI 进程同一时刻只执行一个 workflow/prompt**（`execution.py` 的 `PromptExecutor`，单线程执行队列）（[官方] comms_routes 2026-11；GitHub discussion #4185 / #5941）。
- 多客户端可以同时连，但**共享同一队列**，按提交顺序串行；`POST /prompt` 立即返回 `prompt_id` + `number`（队列位置），后续用 `/history/{prompt_id}` 或 `/ws` 取结果。
- 结论：**一个实例可以同时「服务」全部引擎档位**（每个档位是一份不同的 workflow JSON），只是**不并发**——第 2 个请求会排队。12GB 单卡档位切换场景下**推荐「一个实例 + 多 workflow 模板」**，不推荐多实例：
  - 同卡多实例不会共享已驻留权重，每个实例各自加载 → 显存重复占用 / OOM（discussion #5941 实证：3 实例各自重载模型，显存浪费 + GPU 过载）；ComfyUI 核心**不做 VRAM 池化**。
  - 多实例只在**多 GPU**（每实例绑 `--cuda-device` / `CUDA_VISIBLE_DEVICES`）或明确要并发隔离时才有意义。
  - 唯一要注意的是「并发防重」：业务侧适配器须**串行提交**（同一 RTX 4070 同时跑 SDXL 1536² 与 Z-Image 会 OOM）。

### 9.2 自动换入换出：真实机制（三层）

| 层 | 事实 | 来源 |
|---|---|---|
| **经典装载/卸载** | `load_models_gpu()` 在装载前调用 `free_memory(memory_required)`：按 `current_loaded_models` 的引用计数/卸载代价排序，卸载**不再被当前图引用**的模型；`DISABLE_SMART_MEMORY` 打开时改为「先尽量腾空再装」 | [官方源码] `comfy/model_management.py` free_memory/load_models_gpu（2025-06~2026-09 多版本一致） |
| **Dynamic VRAM（aimdo，2026-03 起）** | 自定义 PyTorch 分配器：模型权重只占**虚拟地址（VBAR，0 物理显存）**，张量首次被用到时才「fault in」到物理显存；显存吃紧时按优先级逐出、需要时再从 RAM/磁盘流式取回。官方称「由权重卸载不足导致的 OOM 基本消除」「不依赖慢速页面文件即可跑超过物理 RAM 的模型」。**NVIDIA Windows/Linux 默认自动启用**（ROCm 7.14+ 自动）。`--disable-dynamic-vram` 退回旧的估算式装载 | [官方] ComfyUI Blog 2026-03-25；[官方] startup-flags VRAM & Memory 段（2026-12） |
| **异步权重卸载 / pinned memory / fast-disk** | `--async-offload [NUM_STREAMS]`（NVIDIA/AMD **默认开**，2 stream）；`--disable-pinned-memory` 关 pinned memory（8GB 卡 Zenodo 案例：pinned memory 抬高峰值、诱发 Windows error 1455）；`--fast-disk` / 自动检测：全部模型在高速盘上时走**磁盘直读**（绕过未固定 RAM） | [官方] startup-flags；[社区案例] Zenodo 18202652（2026-01-09） |

**所以「切换 SDXL ↔ Z-Image 会不会 OOM？」的准确回答**：
- **不会因为「缓存了旧模型」而 OOM**——ComfyUI 在装新模型前会自动卸载不再被引用的旧模型；开 Dynamic VRAM 后更不会因算错显存而崩。
- **真正的压力在系统 RAM / Windows commit**：Dynamic VRAM 把装不下的权重悬在系统内存/高速盘上。本机 **系统内存 28GB**，跑 SDXL 档时实测主存可到 ~8–10GB，Z-Image int8/fp8 或 bf16 offload 时会更高；同机**不要**再并存第二个推理栈（Aki WebUI / 另一个 ComfyUI 实例）或大浏览器。社区对 Z-Image GGUF 低显存路线的建议是 **32GB RAM**（本机 28GB 属「够用但紧」，见 §12 H-15）。
- **会 OOM 的情形**：① 同一张图里同时放两套大模型（不是切档，是拼图）；② 开 `--highvram` / `--gpu-only`（强制留 VRAM，不卸载）；③ 同卡多实例 / 他程序占卡（浏览器 GPU 加速、游戏）。

### 9.3 控制「同一时刻只驻留一个模型」的官方手段（flag 真名已核）

| 手段 | 真实名称（`comfy/cli_args.py`, docs 2026-12） | 语义 / 用途 | 备注 |
|---|---|---|---|
| 尽量卸载到 RAM | `--disable-smart-memory` | "Aggressively offload to RAM instead of keeping models in VRAM" | 最接近「不常驻」的启动参数；代价是切回时重载 |
| 预留显存 | `--reserve-vram GB` / `--vram-headroom GB` | 给 OS/其他程序留 VRAM / 给动态 VRAM 多留 headroom | 12GB 卡建议 `--reserve-vram 1`（留 ~1GB 给桌面，与本篇 §2.3 实测余量一致）[推断] |
| 低显存模式 | `--lowvram` / `--novram` / `--highvram` / `--gpu-only` / `--cpu`（互斥） | `--lowvram`：**动态 VRAM 启用时无效果**；否则把文本编码器放 CPU。`--novram`：lowvram 不够时用 | **12GB + 动态 VRAM 下不要再加 `--lowvram`**（官方明示无效果） |
| 节点缓存 | `--cache-none` / `--cache-classic` / `--cache-ram [GB] [GB]` / `--cache-lru N` / `--high-ram`（互斥） | `--cache-none`：禁用节点结果缓存（省 RAM/VRAM，代价是每次重跑全部节点） | **注意**：`--cache-none` 管的是「节点输出缓存」，**不是**模型驻留策略；它不替代卸载 |
| 显存压力信号 | `--disable-nvml-pressure` | 用 CUDA 而非 NVML 报告动态 VRAM 压力 | 默认 NVML |
| 手动清场 | **HTTP `POST /free`**，body `{"unload_models": true, "free_memory": true}` | 卸载全部模型 + 重置执行器缓存 + gc + soft_empty_cache | **异步**：只设 flag，由队列 worker 在**当前 job 结束后**的下一轮才执行；200 不代表已释放（PR #2146 引 server.py/main.py 源码，2026-09-01） |

**推荐档位切换协议（适配器侧，[推断]）**：
```
提交档位 A 的 workflow → 轮询 /history/{prompt_id} 至 status_str=="success" → 取 /view 结果
（可选）POST /free {"unload_models":true,"free_memory":true} → 轮询 GET /system_stats 看 vram_free 回升（≤5s 内每 250ms 一次）
提交档位 B 的 workflow
```
- 开 Dynamic VRAM 时 `/free` 不是必需（需要时会自动逐出/重载），但它能让「切档瞬间」的显存/内存压力确定地清空，减少跨档（SDXL ↔ Z-Image）的残留抖动。
- 若确认要「任何时刻只驻留一个模型」：启动参数加 `--disable-smart-memory`（更激进 offload）+ 切档前 `/free`；代价是每次切档多一次权重装载。12GB 上 SDXL（6.46GiB fp16）与 Z-Image int8（6.2GB）本来也塞不进同一张卡，所以**默认不开** `--disable-smart-memory`，仅靠自动换入换出即可 [推断]。
- Z-Image 的 TE 与 UNet **天然是分阶段装载**的（ComfyUI 先加载 CLIP 编码提示词，再加载 UNet 采样；社区 mold 实现的 drop-and-reload 实证：编码器编完即释放，阈值从 22GB 降到 10.2GB）→ 12GB 上「Qwen3-4B bf16 (8GB) 与 UNet (6.2GB) 不必同时驻留」是常态 [社区，mold commit 2026-03-11]。

### 9.4 队列 / 中断 / 结果查询 API（官方 route 表，2026-12）

| 端点 | 方法 | 语义 |
|---|---|---|
| `/prompt` | POST | 提交 workflow（body：`{"prompt": <API-format graph>, "client_id": <uuid>}`）；返回 `{"prompt_id": "<uuid>", "number": <queue pos>, "node_errors": {...}}`；校验失败返回 `error`/`node_errors`（HTTP 400） |
| `/prompt` | GET | 当前队列状态 / 执行信息（旧接口） |
| `/queue` | GET | 详细队列：`{"queue_running": [...], "queue_pending": [...]}` |
| `/queue` | POST | 管理队列（清空 pending / 删指定项；body 如 `{"clear": true}` 或 `{"delete": [id...]}`） |
| `/interrupt` | POST | 停止**当前正在执行**的 workflow（`{"prompt_id": ...}` 可指定，缺省打断当前） |
| `/history` | GET | 全部历史；`/history/{prompt_id}` 取单条（`outputs` + `status{status_str:"success"\|"error", completed, messages}`）——**先看 `status_str=="error"` 再看 `completed`**（失败时两者可同时为真） |
| `/history` | POST | 清除 / 删除历史项 |
| `/ws` | WebSocket | 实时事件（`status`/`execution_start`/`execution_cached`/`executing`/`progress`/`executed`/`execution_error`） |
| `/view` | GET | 取输出图片（`filename`/`subfolder`/`type`） |
| `/upload/image`、`/upload/mask` | POST | 上传输入图 / mask（img2img、inpaint 用） |
| `/system_stats` | GET | python 版本、设备、`vram_free/vram_total`、`ram_free/ram_total`、`comfyui_version`（用于资源门与 `/free` 后确认） |
| `/free` | POST | 见 §9.3 |
| `/object_info`（可选 `/{node_class}`）、`/models`、`/models/{folder}`、`/embeddings` | GET | 节点/模型清单（workflow 校验与 UI 下拉用） |

- 说明：默认无鉴权、绑 `127.0.0.1:8188`；本机 8188 当前空闲（E 篇实测）。队列/历史是**进程内**状态，重启即清空。

---

## 10. ComfyUI 安装形态与启动参数（补录 · 2026-12-15）

### 10.1 三种官方形态 + 本机适配

| 形态 | 内容 | 磁盘量级 | 与本机的关系 |
|---|---|---|---|
| **Windows Portable**（官方 7z） | `ComfyUI/` + `python_embeded/`（独立 Python）+ `run_nvidia_gpu.bat` + `update/` + `advanced/` | 下载包 ~2–7GB（来源冲突，见 H-16），解压后 ~2–5GB + 模型另计 | **推荐**：解压即用、不碰系统 Python / conda / Aki；放 D 盘（如 `D:\视频与音乐产出模块\engines\comfyui\` 或 `D:\ComfyUI_portable\`） |
| **Manual（git + venv）** | `git clone` → venv → `pip install torch ...` → `pip install -r requirements.txt` | 环境 ~5–8GB（torch cu128/cu130 wheel 单个 ~2.5GB+） | 可行，用本机 python 3.13.5（`D:\miniconda3\python.exe`）或 conda `video` 3.11.16 新建独立 venv（两者当前都**无 torch**）。**不要**把 ComfyUI 装进 Aki 的 `python\`（3.11.9 + torch 2.7.0+cu128）→ 会污染 `D:\aki-sd-webui`，违反「互不干扰」 |
| **Comfy Desktop**（安装器） | 安装器 + 自管 venv，首次下载约 15GB，数据落 `%APPDATA%\ComfyUI`（**C 盘**） | ~15GB | **不推荐**（C 盘仅 20.6GB，且 Desktop 数据默认在 C 盘） |
| `comfy-cli` | `pip install comfy-cli` → `comfy install --nvidia [--cuda-version 12.8/13.0]` / `comfy launch -- ...` | 同 manual | 可选；但对「固定落点 + 显式参数」不如 portable/venv 透明 |

**官方 portable 现行版本（docs 2026-12 核实）**：
- `ComfyUI_windows_portable_nvidia.7z` = **CUDA 13.0 + Python 3.13**（现代 RTX 系，「Standard portable」）
- `ComfyUI_windows_portable_nvidia_cu126.7z` = **CUDA 12.6 + Python 3.12**（10 系及更老）
- `ComfyUI_windows_portable_nvidia_arm64.7z` = Python 3.14（ARM）
- ⇒ 问的「python 3.12/3.13 + torch cu128?」：**现行官方便携包是 cu130/py3.13（旧卡是 cu126/py3.12），不是 cu128**。RTX 4070（Ada, sm89）两者都支持；cu130 需较新驱动（社区称 580 系+，见 H-17）。
- 便携包启动入口：`run_nvidia_gpu.bat`（新包中 `run_cpu.bat` 等挪到 `advanced\`）。可编辑 `.bat` 追加启动参数（官方文档明示）。

### 10.2 启动参数（经核实的真实名称，docs.comfy.org/development/comfyui-server/startup-flags，2026-12）

```powershell
# Portable 形态：编辑 run_nvidia_gpu.bat，或在命令行：
.\python_embeded\python.exe -s ComfyUI\main.py --listen 127.0.0.1 --port 8188 --disable-auto-launch --windows-standalone-build
```

| 类别 | 参数（真名） | 说明 |
|---|---|---|
| 网络 | `--listen [IP]`（缺省 127.0.0.1；不带值 = 0.0.0.0,::）、`--port`（缺省 8188）、`--enable-cors-header [ORIGIN]`、`--max-upload-size MB`（缺省 100） | 本机只用 `--listen 127.0.0.1 --port 8188`（不需要局域网） |
| **目录**（核实存在） | `--base-directory PATH`（**模型/自定义节点/input/output/temp/user 的统一基目录**）、`--models-directory PATH`、`--extra-model-paths-config PATH`（可多次；读 `extra_model_paths.yaml`）、`--output-directory PATH`、`--input-directory PATH`、`--temp-directory PATH`、`--user-directory PATH`（**绝对路径，且须已存在可读**）、`--previews-directory PATH` | 全部「覆盖 `--base-directory`」；`--user-directory` 是唯一在文档里额外要求「must exist」的 |
| 启动 | `--disable-auto-launch`（不自动开浏览器）、`--auto-launch`、`--windows-standalone-build`（= auto_launch + assets 系统，便携包 .bat 自带） | 服务化建议 `--disable-auto-launch` |
| VRAM/内存 | 见 §9.3（`--lowvram` `--novram` `--highvram` `--gpu-only` `--cpu` `--reserve-vram` `--vram-headroom` `--disable-smart-memory` `--disable-pinned-memory` `--disable-dynamic-vram` `--async-offload` `--disable-nvml-pressure` `--fast-disk` `--disable-fast-disk`） | |
| 精度 | `--force-fp16` `--force-fp32` `--fp8_e4m3fn-unet` `--fp8_e4m3fn-text-enc` `--fp16-text-enc` `--fp32-vae` `--fp16-vae` 等 | 组内互斥；**一般无需手动开**，权重文件自身精度优先 |
| 缓存 | `--cache-none` `--cache-lru N` `--cache-ram [GB] [GB]`（默认） `--cache-classic` `--high-ram` | 互斥 |
| 注意力 | `--use-pytorch-cross-attention` `--use-sage-attention` `--use-flash-attention` `--use-split-cross-attention` `--use-quad-cross-attention` `--disable-xformers` … | Z-Image：**禁 `--use-sage-attention` → 用 `--use-pytorch-cross-attention`**（§3.3 已记） |
| 其他 | `--offline`（禁网+CSP，禁 Partner Nodes）、`--disable-all-custom-nodes`、`--whitelist-custom-nodes FOLDER...`、`--disable-metadata`、`--verbose [LEVEL] [FILE]` | `--disable-metadata` 可避免输出 PNG 写 prompt 元数据 |

### 10.3 「把模型与输出放到本仓」的两种落地方式（都可行，推荐 A）

**A. `extra_model_paths.yaml`（推荐：引擎本体与仓库资产解耦）**
```yaml
# engines/comfyui/ComfyUI/extra_model_paths.yaml（或 --extra-model-paths-config 指向它）
eureka_repo:
    base_path: D:/视频与音乐产出模块/assets/models
    checkpoints: checkpoints
    diffusion_models: diffusion_models
    text_encoders: text_encoders
    vae: vae
    loras: loras
    controlnet: controlnet
    upscale_models: |        # 多目录映射（官方 a111 示例同款写法）
        upscale_models/esrgan
        upscale_models/realesrgan
        upscale_models/swinir
    model_patches: model_patches   # Z-Image Fun ControlNet Union 落这里
```
官方 `extra_model_paths.yaml.example` 自带 `a111` 模板（`checkpoints: models/Stable-diffusion` / `loras: models/Lora` / `upscale_models: models/ESRGAN|RealESRGAN|SwinIR` / `controlnet: models/ControlNet` / `vae: models/VAE`）——正是 Aki 的目录形状，机器可读地证明了「Aki 复制 → 本仓模型库」的目录映射一一对应。改完需重启 ComfyUI。

**B. `--base-directory` / 分目录参数（推荐搭配 A 的互补做法）**
```bat
.\python_embeded\python.exe -s ComfyUI\main.py ^
  --listen 127.0.0.1 --port 8188 --disable-auto-launch --windows-standalone-build ^
  --models-directory D:\视频与音乐产出模块\assets\models ^
  --output-directory D:\视频与音乐产出模块\outputs\image ^
  --input-directory  D:\视频与音乐产出模块\inputs ^
  --user-directory   D:\视频与音乐产出模块\engines\comfyui\user ^
  --temp-directory   D:\视频与音乐产出模块\engines\comfyui\temp ^
  --extra-model-paths-config D:\视频与音乐产出模块\engines\comfyui\extra_model_paths.yaml ^
  --disable-smart-memory --reserve-vram 1
```
- 注意：`--base-directory` 会把 **custom_nodes** 也一起挪走（自定义节点如 ComfyUI-GGUF 要装在 `base/custom_nodes`），把 base 指到仓库里会让「引擎代码」与「自定义节点」分散；因此更推荐：**ComfyUI 程序 + custom_nodes 留在 `engines/comfyui/`，模型/输出/输入/用户目录分参数指向仓库根下的 `assets/`、`outputs/`、`inputs/`**，或干脆只用 `--models-directory` + `extra_model_paths.yaml`（官方 `--models-directory` 语义 =「覆盖 base-directory 的 models 文件夹」）。
- `--user-directory` 必须**已存在且可读**（官方文档），启动前先建目录。
- `--output-directory` / `--input-directory` / `--temp-directory` 不要求绝对路径「必须存在」的说明，但推荐绝对路径 + 预建。

### 10.4 建议目录结构（本仓落点）

```
D:\视频与音乐产出模块\
├─ engines\comfyui\                 # 引擎本体（portable 解压或 venv + git clone）
│    ├─ ComfyUI\                    #   main.py / comfy / custom_nodes / extra_model_paths.yaml
│    ├─ python_embeded\            #   （portable 自带）
│    └─ user\  temp\  logs\         #   user / temp / 日志
├─ assets\models\                   # 模型库（唯一权威落点；从 Aki 只读复制而来）
│    ├─ checkpoints\                #   SDXL 系 4 个 checkpoint（+ realvis sidecar）
│    ├─ loras\                      #   10 组角色 LoRA（含 .json/.png sidecar）
│    ├─ vae\                        #   SDXL / SD1.5 VAE（+ Z-Image 的 z-image-ae.safetensors）
│    ├─ controlnet\                 #   controlnet++_union_sdxl_promax.safetensors（SDXL）
│    ├─ upscale_models\esrgan\ realesrgan\ swinir\
│    ├─ diffusion_models\           #   Z-Image（按 §3.1 放，safetensors）
│    ├─ unet\                       #   Z-Image GGUF（UnetLoaderGGUF 默认搜 models/unet 或 diffusion_models）
│    ├─ text_encoders\              #   qwen_3_4b*
│    └─ model_patches\              #   Z-Image Fun ControlNet Union（§3.4）
├─ outputs\image\                   # --output-directory
└─ inputs\                          # --input-directory（img2img / inpaint 输入）
```

---

## 11. 既有 SDXL 资产复制清单（本地只读实测 · 2026-12-15）

> 来源：`bash(script, interpreter=python)` 对 `D:\aki-sd-webui\sd-webui-aki-v4.11.1-cu128\sd-webui-aki-v4.11.1-cu128\models\` 的 `os.walk` 只读列举（未写/未移任何仓外文件）。
> **源目录根**：`D:\aki-sd-webui\sd-webui-aki-v4.11.1-cu128\sd-webui-aki-v4.11.1-cu128\models`（注意双层嵌套，见 E 篇 §1.3）。
> 字节为 `os.path.getsize` 实测；GiB = bytes / 1024³。

### 11.1 Stable-diffusion/sd1.5（checkpoint）

| 文件 | 字节 | GiB | 类型 | 建议 |
|---|---:|---:|---|---|
| `anything-v5.safetensors` | 2,132,626,102 | 1.99 | SD1.5 动漫 | **可选**（需配 SD1.5 VAE + SD1.5 CN；不属两大档） |
| `illustriousXL20_v20.safetensors` | 6,938,040,286 | 6.46 | SDXL / Illustrious | **必复制**（档位 `sdxl_illustrious`） |
| `realvisxlV50_v50LightningBakedvae.safetensors` | 6,938,065,512 | 6.46 | SDXL / 写实 Lightning | **必复制**（档位 `sdxl_realvis`） |
| `realvisxlV50_v50LightningBakedvae.json` | 61 | — | sidecar（元数据） | 随附复制 |
| `realvisxlV50_v50LightningBakedvae.png` | 2,789,816 | 0.003 | sidecar（预览） | 随附复制 |
| `waiIllustriousSDXL_v150.safetensors` | 6,938,040,682 | 6.46 | SDXL / WAI Illustrious | **必复制**（档位 `sdxl_wai`） |

小计：4 个 ckpt = **22,946,772,582 B（21.37 GiB）**；sidecar = 2,789,877 B。目录内另有 `Put Stable Diffusion checkpoints here.txt`（0 B，占位，不复制）。

### 11.2 Lora（10 组 = 28 个文件）

| 组（/.safetensors 名） | .safetensors 字节 | .json 字节 | .png 字节 |
|---|---:|---:|---:|
| `AnbyDemara` | 114,437,396 | 275 | 1,547,777 |
| `Char-ZZZ-AnbyDemara-V2-IL` | 119,949,448 | 280 | 1,409,184 |
| `asianGirlsFace_v1` | 151,108,831 | 364 | 2,937,268 |
| `c_aglaea (honkai star rail)_nbe11_xl` | 42,861,468 | 798 | 1,160,011 |
| `c_anby demara (silver soldier)_nbe11_xl` | 42,861,476 | 179 | 1,572,195 |
| `c_cyrene (ripples of past_reverie) (honkai star rail)_ilv1.0-xl` | 42,861,500 | 583 | 1,241,319 |
| `onlyfans makeup XL` | 340,813,444 | — | — |
| `大丹恒_Illustrious` | 25,637,908 | 848 | 1,573,309 |
| `海瑟音 v1.1-Illustrious` | 25,641,396 | 614 | 1,323,823 |
| `长夜月-000018` | 25,640,116 | 922 | 798,291 |

小计：safetensors **931,812,983 B** + json **4,863 B** + png **13,563,177 B** = **945,381,023 B（0.88 GiB）**。
- **sidecar 建议：保留**。`.json` 只有几百字节，是 LoRA 元数据（触发词 / 推荐权重 / base model）；`.png` 是预览（Civitai/WebUI 用，单张 0.8–2.9MB，总计 13.6MB 可忽略）。ComfyUI 自己不用 `.json`，但若以后要回灌 A1111 / civitai 工具链或让人类在资源管理器里认人，二者有价值 → **整组 `*.*` 一并复制**。
- 文件名含空格与中文（`c_aglaea (honkai star rail)_nbe11_xl`、`海瑟音 v1.1-Illustrious` 等）→ 复制脚本与后续 workflow 的 `LoraLoader.lora_name` 必须**原样保留**（改名会破坏已有 prompt/工作流的引用）。

### 11.3 VAE

| 文件 | 字节 | GiB | 备注 |
|---|---:|---:|---|
| `VAE/sd1.5/animevae.pt` | 822,802,803 | 0.77 | SD1.5 动漫 VAE；**配 anything-v5 才用**（SDXL 不适用） |
| `VAE/sd1.5/vae-ft-mse-840000-ema-pruned.safetensors` | 334,641,190 | 0.31 | SD1.5 通用 VAE；**同上，SDXL 不使用** |

小计：**1,157,443,993 B（1.08 GiB）**。
- ⚠️ **SDXL 系 checkpoint（Illustrious/WAI）是否需要外挂 VAE**：本篇 §2.2 未定论；RealVisXL 文件名已标 `Bakedvae`（内置 VAE）。这两只 VAE 都是 **SD1.5 专用**，**不要**给 SDXL 档套用。SDXL 若要换 VAE 应另下 `sdxl_vae.safetensors`（本机没有）。→ 列 H-18。
- `VAE-approx/`（`model.pt` 213,777 / `vaeapprox-sd3.pt` 233,022 / `vaeapprox-sdxl.pt` 213,777）是 WebUI 专用近似 VAE，**ComfyUI 不需要，不复制**。
- `VAE/Put VAE here.txt`（0 B 占位）不复制。

### 11.4 ControlNet（15 文件）

| 文件 | 字节 | GiB | 架构 | 建议 |
|---|---:|---:|---|---|
| `controlnet++_union_sdxl_promax.safetensors` | 2,513,342,408 | 2.34 | **SDXL union** | **必复制**（档位 A 可用，§2.5） |
| `control_v11e_sd15_ip2p_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选（仅 anything-v5 档） |
| `control_v11e_sd15_shuffle_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11f1e_sd15_tile_fp16.safetensors` | 722,601,104 | 0.67 | SD1.5 | 可选 |
| `control_v11f1p_sd15_depth_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_canny_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_inpaint_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_lineart_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_mlsd_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_normalbae_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_openpose_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_scribble_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_seg_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15_softedge_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |
| `control_v11p_sd15s2_lineart_anime_fp16.safetensors` | 722,601,100 | 0.67 | SD1.5 | 可选 |

小计：SDXL union **2,513,342,408 B（2.34 GiB）**；SD1.5 共 14 个 = **10,116,415,404 B（9.42 GiB）**。
- **注：14 个 `control_v11*_sd15_*` 全部是 SD1.5 专用**——配 SDXL（Illustrious / WAI / RealVis）**会报模型不匹配、不可用**；配 Z-Image 更不适用（Z-Image 用 `Z-Image-Turbo-Fun-Controlnet-Union-2.1`，放 `models/model_patches/`，§3.4）。**默认不复制**，除非要启用「SD1.5 动漫档（anything-v5 + animevae + 这批 CN）」。

### 11.5 放大模型（ESRGAN / RealESRGAN / SwinIR）

| 文件 | 字节 | MiB | 来源子目录 |
|---|---:|---:|---|
| `4x-AnimeSharp.pth` | 67,010,245 | 63.9 | ESRGAN |
| `BSRGAN.pth` | 67,046,751 | 63.9 | ESRGAN |
| `ESRGAN_4x.pth` | 66,929,193 | 63.8 | ESRGAN |
| `RealESRGAN_x4plus.pth` | 67,040,989 | 63.9 | RealESRGAN |
| `RealESRGAN_x4plus_anime_6B.pth` | 17,938,799 | 17.1 | RealESRGAN |
| `SwinIR_4x.pth` | 142,473,939 | 135.9 | SwinIR |

小计：**428,439,916 B（0.40 GiB）**。全部复制。ComfyUI 侧统一落 `assets/models/upscale_models/`（可平铺或分子目录，经 `extra_model_paths.yaml` 的 `upscale_models:` 多行映射），节点 `UpscaleModelLoader` → `ImageUpscaleWithModel`。

### 11.6 汇总（实测字节）

| 范围 | 字节 | GiB | 说明 |
|---|---:|---:|---|
| **必需集（两档默认）**：3 个 SDXL ckpt + realvis sidecar + 10 组 LoRA + 2 个 VAE + union SDXL + 6 个放大 | 25,861,543,697 | **24.09** | 刚好是「Illustrious / WAI / RealVis + LoRA + SDXL CN + 放大 + VAE」 |
| + anything-v5（SD1.5） | 27,994,169,799 | **26.07** | 加 SD1.5 起点 checkpoint（不含 SD1.5 CN） |
| + 14 个 SD1.5 ControlNet | 38,110,585,203 | **35.49** | 全量（不含占位/VAE-approx/karlo） |
| models 目录全量（含 VAE-approx 660,576 + karlo 7,079 + 4 个 0B 占位） | 38,111,252,858 | 35.49 | 与 `TOTAL_BYTES` 校验一致 |

**校验**：22,946,772,582 + 2,789,877 + 945,381,023 + 1,157,443,993 + 2,513,342,408 + 10,116,415,404 + 428,439,916 + 660,576 + 7,079 = **38,111,252,858** ✓（与遍历总和逐字节相符）。

**复制纪律**（人工/脚本执行时）：
- 只读 `复制`（`robocopy /COPY:DAT /DCOPY:T` 或 `shutil.copy2`），**绝不移动/改名/删除**源目录；源在 D 盘、目标也在 D 盘（177GB 空闲），全量 35.5GiB 足够（默认集 24.1GiB）。
- 保留 sidecar 与中文/空格文件名原样。
- 复制后建议记录一份 `assets/models/MANIFEST.json`（路径 + 字节 + sha256 可选），供档位校验与对账（本任务只读，未落）。
- 复制完先核对 §11.6 的字节合计（防半截拷贝）。

---

## 12. 补录来源与新增不确定项（2026-12-15）

### 12.1 新增来源索引

- **[官方]** ComfyUI Startup Flags 全表（`--base-directory`/`--models-directory`/`--extra-model-paths-config`/`--output-directory`/`--input-directory`/`--temp-directory`/`--user-directory`/`--previews-directory`、VRAM 段、cache 段、精度段）：https://docs.comfy.org/development/comfyui-server/startup-flags.md （2026-12 抓取）
- **[官方]** ComfyUI Server Routes（`/prompt` `/queue` `/history` `/interrupt` `/free` `/system_stats` `/ws`）：https://docs.comfy.org/development/comfyui-server/comms_routes.md （2026-11/12）
- **[官方]** ComfyUI Portable for Windows（现行包 = cu130+py3.13 / cu126+py3.12 / arm64 py3.14；`extra_model_paths.yaml.example` 的 a111 映射；bat 追加参数）：https://docs.comfy.org/installation/comfyui_portable_windows.md （2026-12）
- **[官方]** ComfyUI Z-Image 目录页（模板清单：`image_z_image_turbo` 2025-11-27、`image_z_image_turbo_int8` 2026-07-04、`image_z_image_turbo_fun_union_controlnet` 2025-12-02、`utility_z_image_turbo_2k_upscaler` 2026-02-19、`image_z_image` / `image_z_image_int8`）：https://docs.comfy.org/catalog/models/alibaba/z-image （2026-12）
- **[官方]** ComfyUI Z-Image-Turbo 教程（16GB 消费级卡 / 8 NFE 原文）：https://docs.comfy.org/tutorials/image/z-image/z-image-turbo
- **[官方]** ComfyUI Blog「Dynamic VRAM in ComfyUI」（aimdo / VBAR / fault / 2026-03-25）：https://blog.comfy.org/p/dynamic-vram-in-comfyui-saving-local ；中文镜像 https://comfyui.org/zh/dynamic-vram-in-comfyui-saving-local
- **[官方源码]** `comfy/model_management.py`（free_memory / load_models_gpu / DISABLE_SMART_MEMORY / 动态权重装载）：https://github.com/Comfy-Org/ComfyUI/blob/e7051b03/comfy/model_management.py 等（2026-06~09 片段）
- **[官方源码/PR]** `/free` 异步语义（设 flag，worker 下一轮才卸载）：https://github.com/artokun/comfyui-mcp-panel/pull/2146 （2026-09-01，引 server.py + main.py）
- **[社区]** 清 VRAM 的 `/free` 用法（`{"unload_models":true,"free_memory":true}`）：https://www.aquanode.io/blog/how-to-clear-vram-in-comfyui （2026-11-13）
- **[社区]** `--lowvram`/`--novram`/`--highvram` 语义逐条（引 cli_args.py）：https://www.aquanode.io/blog/comfyui-low-vram-mode （2026-11-13）
- **[社区/论坛汇总]** 单进程单队列、多实例并发、多 GPU 路：https://huggingface.co/datasets/John6666/forum2/blob/main/comfyui_server_multi_user_1.md （2025-11-11）；GitHub discussion #4185 / #5941
- **[社区]** ComfyUI 多工作流并发（仅限 async 节点 yield 窗口，执行仍单线程）：https://github.com/Comfy-Org/ComfyUI/pull/17488 （2026-11）
- **[社区]** Windows 8GB 卡 offload/pinned memory/commit 案例（error 1455、`--disable-pinned-memory`）：https://www.zenodo.org/records/18202652 （2026-01-09）
- **[社区]** 安装形态对比（portable/desktop/manual，磁盘 ~5GB/15GB，cu130+py3.13）：https://freakyjolly.com/how-to-install-comfyui/ （2026-11-07）；https://promptowy.com/instalacja-comfyui-windows/ （2026-11-14）
- **[社区]** Unsloth GGUF 量化体积（Q8_0 7.22 / Q6_K 5.91 / Q5_K_M 5.57 / Q5_K_S 5.24 / Q4_K_M 5.02 GB）：https://huggingface.co/lilithveil/Z-Image-Turbo-GGUF/tree/main （镜像自 unsloth，2026-04）；AaryanK 镜像 Q4_K_M 4.98 / Q5_K_M 5.52 / Q3_K_M 4.12 （2025-12）
- **[社区]** 12GB 逐档结论（Q4_K_M 默认 / Q5_K_S 5.19 / Q5_K_M 5.52 / Q6_K 紧 / Q8_0 不行；账本 = UNet + TE 2.9 + VAE 0.3 + ~2.0）：https://wanvideogenerator.com/blog/z-image-turbo-gguf-guide （2026-11-03）
- **[社区]** 8GB 卡三档实测（BF16 offload 35–50s / FP8 5–8s ~8GB / GGUF Q8 6–9s / Q4 5–7s ~6GB；「16GB 是 BF16 的诚实说法」）：https://wanvideogenerator.com/blog/z-image-turbo-fp8-local-guide （2026-10-01）
- **[社区]** Turbo 8 步速度表（4070 ~18–22s；4090 ~8–13s；Base 28–50 步）：https://zimage.run/blog/zi-143-z-image-base-vs-turbo-en-20260717 （2026-07-17）
- **[官方/第三方]** InvokeAI int8 Compute 基准（4090 全驻留 int8_convrot 8 步：1024² 5.04s→2.93s；1536² 12.78→8.95s；2048² 26.62→20.71s；流式 3GB cache 1024² 34.43→9.04s）：https://invoke.ai/configuration/optimization/int8-compute/ （2026-11-18）
- **[社区/厂商文档]** InvokeAI Z-Image（Q4_K GGUF ~8GB VRAM；Q8/BF16 需 16GB+；Qwen3 fp8 ~4.4GB）：https://invoke.ai/users-guide/models/local-models/z-image/index.md
- **[社区]** Qwen3-4B（Z-Image 文本编码器）量化体积：bf16 7.5GB / fp8 4.1GB / nvfp4 2.6GB；GGUF Q8 ~4.28GB / Q6 ~3.31GB / Q5_K_M ~2.7GB / Q4_K_M ~2.3GB：https://huggingface.co/DreamFast/qwen3-4b-heretic/blob/main/README.md （2026-08-09）；https://huggingface.co/pottokao/Qwen3-4B-Text-Encoder-DHQ-GGUF （2026-09-27）；worstplayer 变体 Q8 4.28 / Q6 3.31 / IQ4 2.27 / Q3 2.08（经 mold PR 引，2026-03）
- **[社区]** Qwen3 编码器「编完即卸载（drop-and-reload）」：https://github.com/utensils/mold/commit/16c597f02b8e4af3728a5aa0b3832e08a43ddb24 （2026-03-11）
- **[社区]** 本地只读实测：`D:\aki-sd-webui\...\models\` 遍历（本任务，2026-12-15）

### 12.2 新增不确定项（续 H 编号）

| # | 项 | 现状 | 处置 |
|---|---|---|---|
| H-15 | 本机 28GB 系统内存在 Z-Image（int8/fp8 或 bf16 offload）下够不够 | 社区建议 GGUF 低显存路线 32GB；本机 28GB（略低） | 首测看 `avail` 与页文件；必要时开 `--disable-pinned-memory`，避免同机并存第二推理栈 |
| H-16 | Portable 解压后真实磁盘占用 | 来源冲突：~500MB 包/2–3GB 解压（微信）vs ~5GB（freakyjolly）vs 包 ~7G（微信另一文）；Desktop 约 15GB | 落盘后 `du` 实测回填（D 盘 177GB 足够） |
| H-17 | 本机 NVIDIA 驱动是否满足 cu130 portable（社区称需 580 系+） | 未核（ak i内 torch 2.7.0+cu128 可用说明 ≥cu128 驱动；cu130 不保证） | 装前 `nvidia-smi`；不满足就选 manual venv + `pip install torch --index-url .../cu128`（与 Aki 同 CUDA 线）或 cu126 portable |
| H-18 | SDXL 档是否需要外挂 SDXL VAE | 本机 VAE 只有 SD1.5 两只（animevae / vae-ft-mse）+ RealVis baked；Illustrious/WAI 是否自带 VAE 未实测 | 首图若发灰/糊 → 另下官方 `sdxl_vae.safetensors`；不要拿 SD1.5 VAE 配 SDXL |
| H-19 | `--lowvram` 在本机 Dynamic VRAM 下的实际行为 | 官方文档：动态 VRAM 启用时**无效果**；若驱动/平台未启用动态 VRAM，则 TE 跑 CPU | 首启看日志是否打印 dynamic VRAM 启用；默认**不加** `--lowvram` |
| H-20 | Z-Image GGUF 在 4070 的「未 offload 常驻」阈值 | 账本估算 Q4_K_M/Q5_K_S ~9.6–10.0GB（+LoRA ~0.1–0.3 + 分辨率放大）可留 2GB 余量；1152² 以上未实测 | 首测抓 `system_stats` vram_free + 单图耗时；≥1280² 若掉速即回落 1024² |
| H-21 | 官方 `image_z_image_turbo_int8` 模板（2026-07-04）在 12GB 上的 4070 实测 | 只有 4090 基准（InvokeAI 5.04s）；无 4070 实测 | 首装后跑该模板 + 固定 seed 计时，与本篇 §3.2 的 int8 默认档交叉验证 |
| H-22 | `--user-directory` 目标目录必须预先存在 | 官方：「Path must exist and be readable」 | 启动脚本里先 `mkdir -p` 再启 |
| H-23 | ComfyUI 输出 PNG 默认内嵌 prompt 元数据 | 官方有 `--disable-metadata` | 若对外分发输出，考虑开该开关 |

### 12.3 变更记录

- 2026-12-15 第一轮：§0–§8（生图档位设计、Z-Image 资源/参数/LoRA/ControlNet、Qwen/MOSS 可选档、适配器参数化、来源索引）。
- 2026-12-15 第二轮（本补录）：增 §9 内存管理与切档约束、§10 安装形态与核实过的启动参数、§11 本地资产逐字节清单、§12 来源与 H-15~H-23；头部补录索引。只追加，不改写第一轮结论。
