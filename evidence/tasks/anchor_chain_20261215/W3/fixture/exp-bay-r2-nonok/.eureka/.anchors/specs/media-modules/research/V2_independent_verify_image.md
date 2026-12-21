# V2 独立复核报告：本地生图选型待核结论 I1–I8（verify-only）

- 复核角色：独立复核者（verify-only），不采信待核结论的转述，全部结论由本人独立发起的 websearch / webfetch 得出
- 复核日期：2026-12-15
- 对象机器假设：RTX 4070 12GB VRAM / 28GB RAM / Windows
- 判定图例：✅ 证实｜⚠️ 部分（写明差异）｜❌ 证伪（给正确值）｜❓ 查不到
- 取证说明：直接 webfetch `raw.githubusercontent.com/...Z-Image/README.md` 在本环境返回 404（抓取 provider 失败），故 GitHub/HF 原文以搜索快照、第三方逐字转载、官方文档镜像交叉核对；关键数字均取至少两个独立来源。search 结果里的 `date` 字段带 UTC 偏移，本文日期按文章正文/官方时区语义写（如 2026-10-15 = 北京时间）。本机是 12GB 卡，下述"12GB 可跑"只按公开证据判断，未经本人实机验证。

---

## 〇、判定汇总表

| 编号 | 判定 | 一句话 |
|---|---|---|
| I1 | ✅ 证实 | Turbo 2025-11-26 / Apache 2.0 / 6B S3-DiT + Qwen3-4B + Flux VAE 全对；Base 2026-01-27（不是"1 月"泛称，精确 01-27）；Edit / Omni-Base 截至 2026-12-10 官方仓库仍标 "To be released"，无公开权重 |
| I2 | ⚠️ 部分 | 12GB 可行 + 4070 18–22s 基本对；两处口径要修：**9.6M 是 Z-Image 家族合计（约 90% 来自 Comfy-Org 重打包）不是官方单仓**；**Civitai 7K+ 偏保守，2026-10 实测约 9.7K LoRA**；Q6_K 在 12GB 属"紧、要 offload" |
| I3 | ✅ 证实（补注） | 2512 20B Apache 2.0（2025-12-31）✅；12GB 需 Q3/Q4 + offload 慢 ✅；Qwen-Image 2.1（2026-09-20，7B 视觉生成组件 + Qwen3-VL 8B，Qwen Research License 非商用）✅；MOSS-Image（2026-10-16，5B，Apache 2.0，长中文）✅ |
| I4 | ⚠️ 部分 | FLUX 3 Image Klein（5.6B，2026-10-15，Kommunity <$5M，INT8 8GB）✅；FLUX.2 [dev] 32B 非商用权重 ✅；**FLUX.2 klein 4B 官方标称约 13GB VRAM，不是"12GB 可跑"的舒适合规值**（12GB 需 FP8/GGUF 或接受 offload；FP8 8GB+） |
| I5 | ✅ 证实（补注） | Anima 2B、CircleStone Labs×Comfy Org、模型/衍生物非商用但出图可商用 ✅；Civitai 新 LoRA 9,239/月（40.2%）✅；补注：基座是 NVIDIA Cosmos-Predict2-2B，NVIDIA OMLA 穿透条款 + Civitai ToS 8.6 |
| I6 | ✅ 证实（附口径） | 294,109 / 284,874（2026-10，Civitai 公开 API 计数）✅；7,695 / 9,239（40.2%）/ Krea 2 3,813 ✅；注：Civitai 自家 ecosystem 页显示 208K+/205K+（不同快照/去重口径） |
| I7 | ⚠️ 部分 | 三模型均可 SDXL 12GB 跑 ✅；**"均为 6.46GB"仅 Civitai/pruned fp16 口径成立（WAI v15 = 6.46GB）**，HF 官方文件 Illustrious-XL-v2.0 与 RealVisXL V5.0 Lightning 均为 **6.94GB**；A1111 发布线停在 v1.10.1（2025-02-09）、master 末次提交 2024-07-27，但 **dev 分支到 2026-03-02 仍有维护提交**（"停更"略绝对） |
| I8 | ✅ 有新变化（不是单一结论） | 截至 2026-12-15：**Ideogram 4.6 Dev（2026-12-09，9.3B，年营收 <$1M 可商用）**、**Ming-Image-0.2-Design（2026-11-25，6B，MIT，Artificial Analysis 开源权重第一）**、**FLUX 3.1 Image（2026-12-03，仅托管 API/无开放权重）**、Krea 2（2026-06，12B，Community License）等；Z-Image Edit/Omni-Base 仍缺位 |

**最重要的差异（按重要度）**

1. **FLUX.2 klein 4B 的"12GB 可跑"是打了折的**：BFL 官方口径是「4B 模型约 **13GB VRAM**（RTX 3090/4070 及以上）」，InvokeAI 文档写「1024×1024 下 **12GB VRAM + 16GB RAM**，**FP8 版本 8GB+**」。12GB 卡能跑但要靠 FP8/GGUF 或踩线，不能当"舒适"写。
2. **I2 的两个"第一"要标口径**：`9,606,379` 月下载是 **Z-Image 家族合计**（含 Comfy-Org 重打包；官方单仓 Tongyi-MAI/Z-Image-Turbo 约 0.87M/30d，Comfy-Org 重打包约 9.7M/30d），在 HF 全站排 **#25**，不是全站第一；"开源第一"只在**图像模型家族**内成立。Civitai `7K+` 是页面保守值，2026-10 的 Civitai API 计数约 **9.7K LoRA**（Turbo 8,514 + Base 1,156）。
3. **I7 的 6.46GB 是 Civitai 的 pruned fp16 口径**：HF 官方 `Illustrious-XL-v2.0.safetensors` 与 `RealVisXL_V5.0_Lightning_fp16.safetensors` 都是 **6.94GB**；WAI-illustrious-SDXL v15.0 的 6.46GB 对得上。
4. **I7 的 A1111 "停更"略绝对**：master 停在 2024-07-27、最新 tag v1.10.1 发布于 2025-02-09，但 dev 分支 96 个提交延续到 2026-03-02（都是安装修复）；仓库未归档。
5. **I8 的新变化不能漏**：2026-12-09 的 **Ideogram 4.6 Dev**（9.3B、12 步、权重非商用但 <$1M 营收可商用）与 2026-11-25 的 **Ming-Image-0.2-Design**（6B、MIT、开源权重 Elo 第一）比 I3–I6 里多数模型更新；而 **FLUX 3.1 Image（12-03）无开放权重**，本地仍停在 FLUX 3 Image Klein。
6. **许可趋势**：2026 下半年新模型主流已不是 Apache 2.0 —— Kommunity(<$5M)、Krea 2 Community(<$1M/50 席)、Ideogram 4.6(<$1M)、Qwen Research License、Ideogram 4（无门槛非商用）。仍严格宽松的最新件：Z-Image（Apache 2.0）、MOSS-Image（Apache 2.0）、Ming-Image 0.2（MIT）、FLUX.2 klein 4B（Apache 2.0）。

---

## 一、逐条详核

### I1. Z-Image Turbo 家族 — ✅ 证实

| 子项 | 结论 | 证据（URL + 页面日期） |
|---|---|---|
| Turbo 2025-11-26 发布、Apache 2.0 | ✅ | 品玩 2025-11-27（转述通义 11-26 开源，Apache 2.0）— https://www.pingwest.com/w/309413 ；zimage.design 指南 2026-05-08（"Released November 26, 2025"）— https://zimage.design/blog/getting-started-with-z-image/ ；invideo 2026-08-06 — https://invideo.io/blog/z-image-ai-image-generator/ |
| 6B / S3-DiT | ✅（HF 显示 6.2B） | HF Tongyi-MAI 集合页（6B，Updated Jan 30）— https://huggingface.co/collections/Tongyi-MAI/z-image ；Model Pulse 参数标 6.2B — https://modelpulse.ifsp.dev/model/Tongyi-MAI/Z-Image-Turbo |
| 文本编码器 Qwen3-4B | ✅ | Z-Image 遥测移植文档 2026-11（"Qwen3-4B ... hidden_states[-2]"）— https://github.com/audenvenn/h3metal/blob/main/docs/zimage.md ；PotionUI 模型档 — https://raw.githubusercontent.com/PotionUI/PotionUI/refs/tags/v0.3.0/docs/models/z_image.md （"The text encoder is Qwen3-4B, read at the penultimate layer"） |
| VAE = Flux VAE（16 通道 FLUX.1 系） | ✅ | PotionUI 模型档（"Flux-style 2D autoencoder (16-channel)"）同上；nextsycl 移植文档 2026-11-19（"Flux.1's VAE (AutoencoderKL, 16 channels)"）— https://github.com/maxfridbe/nextsycl/blob/main/docs/ports/z-image-turbo.md ；ComfyUI 节点说明 2026-10-07（"Flux-derived VAE, not a Wan VAE"）— https://raw.githubusercontent.com/mg-org-1/comfyui/4c12ef69f0b7affe21ca2860b4716735b8c5e4e0/mg_custom_nodes/fblissjr_ComfyUI-QwenImageWanBridge_20261008/nodes/docs/z_image_encoder.md |
| Base 版 2026-01 | ✅（精确 **2026-01-27**） | Tongyi-MAI GitHub README News：`[2026-01-27] Z-Image is released!` — https://github.com/tongyi-mai/z-image/blob/26f23eda626ffadda020b04ff79488e1d72004cd/README.md ；C114/IT之家 2026-01-28 — https://www.c114.net.cn/industry/55882.html ；GIGAZINE 2026-01-28 — https://gigazine.net/gsc_news/en/20260128-z-image-image-generation-ai/ ；localaimaster 2026-08-23（更新 11-02）指出"Hugging Face 上没有叫 Z-Image-Base 的仓，正式名就是 Tongyi-MAI/Z-Image" — https://localaimaster.com/blog/z-image-base-edit-guide |
| Edit / Omni-Base 截至 2026-11 仍 "to be released"、无公开权重 | ✅（截至 **2026-12-10** 仍成立） | localaimaster 2026-11-02 复核："Z-Image-Edit and Z-Image-Omni-Base are still marked 'to be released' on the official repo as of November 2, 2026 — no public Edit weights exist yet" — https://localaimaster.com/blog/z-image-base-edit-guide ；mold issue #1574（2026-09-10 audit：HF API 对 `Tongyi-MAI/Z-Image-Edit`、`Z-Image-Omni-Base` 均 401）— https://github.com/utensils/mold/issues/1574 ；github.locker（对照 GitHub 2026-12-10 的 README：两仓仍为 to be released）— https://github.locker/Tongyi-MAI/Z-Image/README.md ；invideo 2026-08-06（"Announced, unreleased at last check"）— https://invideo.io/blog/z-image-ai-image-generator/ |

差异 / 注：
- **精确日期**：Turbo = 2025-11-26，Base = **2026-01-27**（中文媒体 01-28 发稿）。
- **易踩的坑**：qwenimages.com（2025-11-25 旧文）与 z-image.me（2025-12-26 / 2026-01-09 文）把 Edit / Omni-Base 写成"2026-01 已发布"，与官方仓库 "To be released" 直接矛盾，勿引用。
- 官方家族共四个变体：Z-Image、Z-Image-Turbo、Z-Image-Omni-Base、Z-Image-Edit；已发布的只有前两个。

---

### I2. Z-Image Turbo 的 12GB 可行性与社区数字 — ⚠️ 部分

| 子项 | 判定 | 证据与数字 |
|---|---|---|
| GGUF Q6/Q5 <12GB | ✅（权重成立；**Q6_K 在 12GB 属"紧/要 offload"**） | unsloth GGUF 仓：`Q5_K_S 5.24GB`、`Q6_K 5.91GB` — https://huggingface.co/unsloth/Z-Image-Turbo-GGUF ；wanvideogenerator 2026-11-03：Q4_K_M 4.98GB 是 12GB 默认档，Q5_K_S 5.19GB「12GB 尚可」，Q6_K 5.91GB「Tight — expect offload — 16GB」，Q8_0 7.22GB「12GB 不 offload 装不下」；并给出账本：UNET + 文本编码器(Q5 ~2.9GB) + VAE(~0.3GB) + 运行时 ~2GB ≈ Q4_K_M 10.2GB / Q8_0 12.4GB — https://wanvideogenerator.com/blog/z-image-turbo-gguf-guide |
| Turbo 8 步 / 4070 约 18–22 秒 | ✅（单源实测表，其他源区间更宽） | zimage 对比文 2026-07-17 表：RTX 4070 Turbo(8步) **~18–22s**（4090 ~8–13s，3060 12GB ~25–35s）— https://zimage.run/blog/zi-143-z-image-base-vs-turbo-en-20260717 ；旁证：felipedpm GGUF 仓 2025-12-01「12GB 每图 15–30 秒，建议 32GB 内存」— https://huggingface.co/felipedpm/z-image-turbo-GGUF-confyui ；wanvideogenerator 2026-11-03「Q4_K_M 约 20 秒」；Cybernews 2025-12-15「3060/4070 Ti 级 9–30 秒」— https://cybernews.com/ai-tools/z-image-ai-image-generator-review/ |
| "HF 月下载量 9.6M 开源第一" | ⚠️ 部分 | Creative AI News 2026-10-06：Z-Image **家族**月下载 **9,606,379**（29 个家族合计的 21.2%，"most downloaded family"；并注明计入官方仓 + Comfy-Org 重打包）— https://www.creativeainews.com/articles/best-open-source-ai-image-models-2026/ ；Model Pulse 快照：官方 `Tongyi-MAI/Z-Image-Turbo` 30 日 **867,741**、全时 10,940,810；`Comfy-Org/Z-Image-Turbo` 30 日 **9,678,379**、全时 57,303,428，**全站月下载排名 #25** — https://modelpulse.ifsp.dev/model/Tongyi-MAI/Z-Image-Turbo 、https://modelpulse.ifsp.dev/model/Comfy-Org/Z-Image-Turbo ；Creative AI News 2026-03-21 榜：Z-Image Turbo **876,154**/月，位于 SDXL Base（2.27M）与 SD v1.5（1.60M）之后 — https://www.creativeainews.com/articles/ai-image-generation-2026-who-leads/ |
| "Civitai Z-Image 系 7K+ LoRA" | ✅（页面值；**实测约 9.7K，偏保守**） | Civitai 生态页："**7K+** Z-Image LoRAs"（同页对比 FLUX.1 39K+ / SDXL 39K+ / Qwen 1K+）— https://www.civitai.work/ecosystems/z-image ；AIオタクLABO 2026-10（Civitai 公开 API 计数）：`ZImageTurbo` 9,170 件（LoRA 8,514 + Checkpoint 171）、`ZImageBase` 1,294 件（LoRA 1,156 + Checkpoint 63）→ 合计约 **9,670 LoRA** — https://ai-otaku-labo.com/image-base-models/ |

差异 / 注：
- **9.6M 的口径必须写清**：它是"Z-Image 家族（官方 + Comfy-Org 重打包）"的月下载，单看官方仓只有 ~0.87M；"开源第一"应限定为"图像模型家族里月下载第一"，不是 HF 全站第一（全站 #25）。
- "Q6/Q5 <12GB"字面成立，但 12GB 的**推荐档是 Q4_K_M / Q5_K_S**；Q6_K 余量很紧，会触发 offload。
- 18–22s 只来自 zimage 一张对比表；其余来源给 15–30s（12GB GGUF）或 9–30s（中端卡）。写"约 15–25 秒"更稳妥。

---

### I3. Qwen-Image 2512 / Qwen-Image 2.1 / MOSS-Image — ✅ 证实（补注）

| 子项 | 结论 | 证据（URL + 日期） |
|---|---|---|
| Qwen-Image-2512：20B、Apache 2.0、中文文字/版式强 | ✅（发布 **2025-12-31**） | OrcaRouter 2026-10-12（"Qwen-Image-2512 — 31 December 2025, 20B, Apache 2.0"，许可标签按 2026-10-13 读取）— https://www.orcarouter.ai/zh-CN/blog/qwen-image ；OpenSourceForU 2026-01-01 — https://www.opensourceforu.com/2026/01/alibaba-launches-open-source-qwen-image-2512-as-a-serious-alternative-to-googles-image-ai/ ；invideo 2026-08-06（"Dec 31, 2025 Qwen-Image-2512 ... better text"）— https://invideo.io/blog/qwen-image-ai-generator/ ；HF 镜 NOTICE（Apache 2.0）— https://huggingface.co/api/resolve-cache/models/unsloth/Qwen-Image-2512/b96dde7fa56044ec6892801be5a37540a253717e/NOTICE |
| 12GB 需 Q3/Q4 + offload 较慢 | ✅ | InvokeAI 文档（lastUpdated 2026-11-10）：Q4_K_M **~13GB**、Q2_K ~7.5GB；Qwen2.5-VL 编码器另需 **~9.4GB**（fp8）；"If your GPU cannot hold both, enable Low-VRAM mode" — https://invoke.ai/users-guide/models/local-models/qwen-image/ ；ByteShape GGUF 仓：Q4_K_M 11.35GB、TE ~5.1GB，"ComfyUI offloads whatever does not fit to system RAM, so smaller cards still work; they just run slower" — https://huggingface.co/byteshape/Qwen-Image-2512-GGUF ；Unsloth 文档 2026-01-14（Q4_K_M 13.1GB，总内存需 >13.2GB；40 步约 1 分钟、20 步约 30 秒）— https://unsloth.ai/docs/zh/mo-xing/tutorials/qwen-image-2512 ；CSDN 2026-01-24（RTX 3060 12G 实测：Q4_K_M 显存降至 3.8GB）— https://blog.csdn.net/weixin_42509720/article/details/157353126 |
| Qwen-Image 2.1：2026-09、7B、Qwen Research License 非商用 | ✅（**2026-09-20**；7B 是视觉生成组件） | Qwen 官方 LICENSE（"Release Date: September 20, 2026"，§2 仅非商用，商用需另取授权）— https://huggingface.co/Qwen/Qwen-Image-2.1/blob/0c8d8fa0c3b0c8a2b718957fc9d818879b8b91c8/LICENSE 、https://github.com/QwenLM/Qwen-Image-2.1/blob/main/LICENSE ；qwenimages 2026-09-20（7B 视觉生成 + Qwen3-VL 8B 编码器；Turbo 权重 10-09）— https://qwenimages.com/blog/qwen-image-2-1-release ；阿里云开发者社区 2026-12-05 — https://developer.aliyun.com/article/1794180 |
| MOSS-Image：5B、2026-10、Apache 2.0、长中文文本、生态很新 | ✅（**2026-10-16**） | OpenMOSS 官方博客 2026-10-28 — https://openmoss.ai/blog/cn/moss-image/ ；MossImage 指南（核实 2026-10-20：5B 单流 DiT + Qwen3.5-9B 编码器 + FLUX.2 VAE，4,096 token，Apache-2.0，LLTB 96.3 / 英 97.1 / 中 92.4，纯文生图不支持编辑）— https://mossimage.pro/moss-image ；mossimage.org（3060 12GB 实测：INT8 峰值 9.7GB，1MP/50 步约 137s；ComfyUI Day-0）— https://mossimage.org/ ；C114 2026-10-29 — https://www.c114.net.cn/ainews/139454.html |

差异 / 注：
- Qwen-Image 2512 的 12GB 路径比"Q3/Q4"更严格：**Q4_K_M 本身 ~13GB（含 TE 更超）**，12GB 必须 Q3/Q4 + offload，或换用带 Lightning LoRA 的 4/8 步路线。
- Qwen-Image 2.1 的 "7B" 只算视觉生成组件（32 层单流 DiT），总工作流另带 Qwen3-VL 8B——写"7B"时最好带这一注。另 Qwen-Image 2.0（2026-02-10，7B）是 **API-only**，与 2.1 的开放权重不是一回事。
- 旁链：Qwen-Image 2512/Edit 2511 仍是 Apache 2.0，是这一族里最后一个宽松许可检查点（OrcaRouter 2026-10-12）。
- MOSS-Image 生态确实很新：2026-10 发布，HF 仓为 `OpenMOSS-Team`（不是 `OpenMOSS`），ComfyUI/SGLang/vLLM-Omni Day-0。

---

### I4. FLUX 系（FLUX.2 klein 4B / FLUX 3 Image Klein / FLUX.2 [dev]）— ⚠️ 部分

| 子项 | 判定 | 证据与数字 |
|---|---|---|
| FLUX.2 klein 4B：Apache 2.0、4 步 | ✅（发布 2026-01-15） | BFL 官方博客（"Apache 2.0 on 4B models"，4 steps step-distilled）— https://bfl.ai/blog/flux2-klein-towards-interactive-visual-intelligence ；BFL 文档 — https://docs.bfl.ai/llms-full.txt ；JarvisLabs（"released January 15, 2026"，4B distilled ~13GB，4 steps）— https://docs.jarvislabs.ai/tutorials/running-flux2-klein |
| "12GB 可跑" | ⚠️ 官方 ~13GB | BFL 官方："The 4B model fits in **~13GB VRAM** (RTX 3090/4070 and above)" 同上；InvokeAI 文档（lastUpdated 2026-11-07）："Klein 4B — **12 GB VRAM and 16 GB RAM** at 1024×1024; the **FP8 build works with 8 GB+**" — https://raw.githubusercontent.com/invoke-ai/InvokeAI/1c325b229fc6be49847109e4e32fd67b0c46a3f2/docs/src/content/docs/Users%20Guide/03.Models/Local%20Models/flux-2.mdx ；InvokeAI 站点同文 2026-11-06 — https://invoke.ai/users-guide/models/local-models/flux-2/ |
| FLUX 3 Image Klein：5.6B、2026-10-15、FLUX Kommunity License（年收入 <$5M 免费商用）、INT8 8GB | ✅（5.55B；10-14/15） | BFL 官方博客（"5.6B parameter open weights"，"FLUX Kommunity License"；BF16 11.2GB / FP8 5.6GB；INT8 8GB VRAM；RTX 4070 <9s 1MP）— https://bfl.ai/blog/flux-3-image-klein ；VentureBeat 2026-10-14（<$5M revenue 免费商用）— https://venturebeat.com/ai/black-forest-labs-opens-flux-3-image-klein-weights-with-free-commercial-use-limited-to-smaller-businesses ；OrcaRouter 2026-10-15（许可措辞对比 + 禁止用输出训竞品）— https://www.orcarouter.ai/zh-TW/blog/flux-3-image-klein-launch ；HF 参数 5,548,681,984 — https://huggingface.co/roman220220/FLUX.3-Image-Klein-GGUF/resolve/main/README.md （2026-11-29；提及 Qwen3-VL-4B 文本编码器） |
| FLUX.2 [dev] 32B 非商用 | ✅（补注：限"权重/服务"，出图可商用） | HF 模型卡（"32 billion parameter rectified flow transformer"，FLUX [dev] Non-Commercial License）— https://huggingface.co/black-forest-labs/FLUX.2-dev ；Together AI（2025-11-22，32B，非商用许可）— https://www.together.ai/models/flux-2-dev ；BFL 许可页（Revised 2025-11-25）— https://bfl.ai/legal/non-commercial-license-terms ；BFL 帮助页（"FLUX Non-Commercial: commercial license required"）— https://help.bfl.ai/articles/9272590838 |

差异 / 注：
- **FLUX.2 klein 4B 的 VRAM 口径**：官方 ~13GB；12GB 属"压线"（InvokeAI 说 12GB+16GB RAM 可跑 1024²，FP8 8GB+），如果选型结论写"12GB 舒舒适适"，需改写成"12GB 可跑（FP8/GGUF 更稳）"。
- **FLUX 3 Image Klein 的许可不是 Apache 2.0**：它允许"年营收（含关联方）< $5M"的合格用户把**输出**商用，≥$5M 需向 BFL 取自托管许可或走 API；另禁止用模型/输出改进竞品模型，生产环境需内容过滤；微调/再分发权利需看许可全文。称"免费商用"要带 <$5M 门槛。
- FLUX.2 klein **9B** 是 FLUX Non-Commercial License（非 Apache），4B 才 Apache 2.0 —— 别把两者混成同一许可。

---

### I5. Anima（2B）— ✅ 证实（补注）

| 子项 | 结论 | 证据（URL + 日期） |
|---|---|---|
| 2B、CircleStone Labs、动漫向 | ✅（与 Comfy Org 合作，2026-05 正式版） | Anima 模型卡（"2 billion parameter text-to-image model created via a collaboration between CircleStone Labs and Comfy Org"，动漫/非写实）— https://huggingface.co/cyanelis/VRChat2176/commit/8b2c20b8263e4036e2b30ded454c4c3b93f6c6e1 （2026-06-24 转载）；KOBO Lab 2026-10-27（"Anima の正式版が出たのは2026年5月"）— https://localai-kobo.com/anima-vs-illustrious/ |
| 权重许可非商用、出图可商用 | ✅ | HF 讨论区 2026-02-04（CircleStone 作者逐条解释：模型本身不可商用；Outputs 可商用：卖图、约稿、游戏/视觉小说素材、广告等）— https://huggingface.co/circlestone-labs/Anima/discussions/37 ；ModelScope 模型卡 — https://modelscope.cn/api/v1/models/circlestone-labs/Anima/repo?FilePath=README.md |
| Civitai 新 LoRA 增速第一（2026 年 9,239/月） | ✅ | Creative AI News 2026-10-06（统计窗口 09-07~10-07：Anima **9,239** 条新 LoRA，占 40.2%，第一；Illustrious 7,695；Krea 2 3,813；全站合计 22,959）— https://www.creativeainews.com/articles/best-open-source-ai-image-models-2026/ ；旁证 KOBO Lab 2026-10-27 快照：近 30 日 Anima 9,406 vs Illustrious 7,536 — https://localai-kobo.com/anima-vs-illustrious/ |

差异 / 注：
- 许可还带一层 **NVIDIA Cosmos 穿透**：Anima 是 `nvidia/Cosmos-Predict2-2B-Text2Image` 的衍生模型，受 NVIDIA Open Model License 约束；Civitai ToS §8.6 自 2026-06 起单列 "Anima Model and NVIDIA Cosmos Flow-Through Terms"（不得用输出训练竞品、不得去除安全机制等）— https://civitai.com/articles/31597/civitai-terms-of-service-changes-from-20260615-to-20260618 （2026-06-19）。
- "增速第一"只对**新增 LoRA**成立；存量规模仍是 Illustrious 系（见 I6）。

---

### I6. Illustrious 存量生态 / 新 LoRA / Anima / Krea 2 — ✅ 证实（附口径）

| 子项 | 结论 | 证据（URL + 日期） |
|---|---|---|
| Illustrious 累计 ~294k 模型 / ~285k LoRA（2026-10） | ✅（精确 294,109 / 284,874） | AIオタクLABO 2026-10（Civitai 公开 API 计数）：Illustrious 294,109 件，其中 LoRA **284,874**、Checkpoint 3,075、无商用标注 2,575 — https://ai-otaku-labo.com/image-base-models/ |
| 新 LoRA 7,695/月（Illustrious） | ✅（33.5%） | Creative AI News 2026-10-06（同上）— https://www.creativeainews.com/articles/best-open-source-ai-image-models-2026/ |
| Anima 9,239/月（40.2%） | ✅ | 同上（"Anima drew 9,239 new Civitai LoRAs, the most of any model ... 40.2% of all new LoRAs, followed by Illustrious XL with 7,695 and Krea 2 with 3,813"） |
| Krea 2 3,813/月 | ✅ | 同上 |

差异 / 注：
- **计数口径差**：Civitai 自家生态页写 "208K+ Illustrious models / **205K+** Illustrious LoRAs"（并对比 Pony 102K+、SDXL 39K+、NoobAI 8K+、FLUX.1 39K+、Qwen 1K+）— https://civitai.com/ecosystems/illustrious 。294k/285k 来自 2026-10 的 API 全量计数（含多 base 重复登记），引用时注明"公开 API 计数、含重复登记"即可。
- 另一份 2026-10-31 采样：Illustrious 占当月生成图 61.9%、新 LoRA 26.8% — https://civitaiarchive.com/articles/37827/what-civitai-publishes-vs-what-people-actually-use （2026-10-31）。

---

### I7. 既有模型（Illustrious XL 2.0 / WAI Illustrious SDXL 150 / RealVisXL V50 Lightning）+ SDXL 12GB + 引擎迁移 + A1111 — ⚠️ 部分

| 子项 | 判定 | 证据与数字 |
|---|---|---|
| Illustrious XL 2.0 = SDXL、6.46GB | ⚠️ 文件 **6.94GB**（HF 官方）；Civitai/pruned fp16 6.46GB | HF `OnomaAIResearch/Illustrious-XL-v2.0`：`Illustrious-XL-v2.0.safetensors` **6.94 GB** — https://huggingface.co/OnomaAIResearch/Illustrious-XL-v2.0/tree/e3416d5af8ee1f64de2c522856fd334604f200f3 ；Civitai 镜像 6.46GB（pruned fp16）— https://miyukiai.com/model/cmgtaddj70001l5047vcmuh60 ；insiderllm 2026-03-01（"6.46 GB (pruned fp16)"）— https://insiderllm.com/guides/best-anime-stylized-checkpoints-local-image-generation/ |
| WAI Illustrious SDXL 150 = SDXL、6.46GB | ✅（正式名 `WAI-illustrious-SDXL v15.0`） | sweettea 模型档（2026-10-22 更新：checkpoint **6.46 GB**）— https://sweettea.co/resources/model-file-7e87327f89ef1952bef655b9 ；CivArchive v15.0 页 — https://civarchive.com/models/827184?modelVersionId=2167369 |
| RealVisXL V50 Lightning = SDXL、6.46GB | ⚠️ Civitai 6.46GB；HF fp16 **6.94GB** | Civitai 镜像（"RealVisXL_V5.0_Lightning_fp16.safetensors ... 6.46 GB"）— https://civitai.tech/models/139562/realvisxl-v50 ；HF `SG161222/RealVisXL_V5.0_Lightning` fp16 **6.94GB** — https://huggingface.co/SG161222/RealVisXL_V5.0_Lightning/blob/main/RealVisXL_V5.0_Lightning_fp16.safetensors |
| SDXL 系在 12GB 很舒适 | ✅（1024² 舒适；1536² 稍紧） | NexGPU：SDXL practical floor **12GB** — https://nexgpu.net/en/models/automatic1111/ ；gridpup：Illustrious-XL-v2.0 约 **10.9GB** GPU 内存 — https://gridpup.com/models/Jommarn/Illustrious-XL-v2.0 ；insiderllm 2026-02-28：Illustrious XL v2.0 最低 8GB — https://insiderllm.com/guides/best-anime-stylized-checkpoints-local-image-generation/ |
| ComfyUI 可直载 safetensors + 同基座 LoRA、权重不损失 | ✅（同基座前提下） | InvokeAI 文档："Illustrious XL loads anywhere SDXL does, since it shares the architecture" — https://www.creativeainews.com/articles/best-open-source-ai-image-models-2026/ ；注：跨版本 LoRA 会不兼容（CivArchive 评论："Now 0.1 loras dont work on 1.0 based models"）— https://civitaiarchive.com/models/1232765?modelVersionId=1389133 （2026-12-09 更新） |
| A1111 上游 2024-07 停更（v1.10.1 2025-02） | ⚠️ 发布线对；dev 分支到 2026-03-02 仍有维护提交 | forgepc 2026-11-23："v1.10.1, 9 February 2025；latest commit on master July 2024" — https://forgepc.co.uk/versus/comfyui-vs-automatic1111 ；troiana 2026-11-05："master 27 July 2024；dev 2 March 2026（96 commits ahead；最新 release v1.10.1，2025-02-09）" — https://troiana.net/guides/automatic/ ；highreso 2026-11-09（A1111 停在 2024-07；Forge 停在 2025-06）— https://highreso.jp/edgehub/stablediffusion/webui2026.html ；AI Wiki（v1.10.0 2024-07-27 / v1.10.1 2025-02-09）— https://aiwiki.ai/wiki/automatic1111/edit |

差异 / 注：
- **"均为 6.46GB"只在 Civitai 的 fp16/pruned 口径成立**；HF 官方文件是 6.94GB（6.94 GB 十进制 ≈ 6.46 GiB——部分站点的 6.46 其实是 GiB 换算/剪枝后的数，引用时写清单位）。
- "迁移引擎不损失权重"：把同一 safetensors 直接放到 ComfyUI 加载确实零损失；但**同基座 LoRA 才有兼容性**（Illustrious 0.1 的 LoRA 不适用于 1.0 之后的模型）。
- A1111 "停更"要写"稳定发布线停更"：master 2024-07-27 冻结，dev 分支到 2026-03-02 仅有安装类修复；仓库未归档。Forge 末次提交 2025-06-26（部分来源 2025-07-31）。
- 旁支：Forge Neo（Haoming02）2026-11-06 仍有提交 — https://highreso.jp/edgehub/stablediffusion/webui2026.html 。

---

### I8. 截至 2026-12 的最新变化（比 I1–I7 更新 / 更适合 12GB 的件）— 有新变化

**结论：有，而且不少。** 按"对 12GB 本地宣传生图的相关性"排序：

| 新件 | 发布 | 规格 / 许可 | 12GB 适配 | 证据 |
|---|---|---|---|---|
| **Ideogram 4.6 Dev** | **2026-12-09**（ComfyUI Day-0） | 9.3B flow-matching Transformer（34 层），Qwen3-VL-8B-Instruct 编码器 + flux2-vae，12 步；最高 4096²；bf16 38GB / fp8 21GB / nf4 14GB；**Ideogram 4.6 Non-Commercial Model Agreement**（年营收 <$1M 可商用；≥需另议；代码 Apache-2.0） | 需 24GB 卡（fp8/nf4）；创作者报告 **2×RTX 3060 12GB 做 1024²/12 步约 59 秒** → 单张 12GB 不舒适 | GIGAZINE 2026-12-10 — https://gigazine.net/gsc_news/en/20261210-ideogram-4-6-dev/ ；AI/TLDR — https://ai-tldr.dev/releases/ideogram-4-6-dev/ ；OrcaRouter 2026-12-09 — https://www.orcarouter.ai/zh-CN/blog/ideogram-4-6-dev-open-weights-tenstorrent |
| **Ming-Image-0.2-Design**（蚂蚁 inclusionAI） | **2026-11-25** | 6B DiT（30 层 dim 3840）+ Ling-mini-2.0 MoE 文本编码器（BF16 ~34GB）+ VAE；**MIT**；12 步 CG1.0；默认 2048²；Artificial Analysis 开源权重 **Elo 1094/1095 第一** | 参考实现验证在 80GiB 单卡；ComfyUI GGUF 4.1–5.5GB DiT + TE 9.4–12GB（需 offload）→ 12GB 可用但 TE 很重 | ComfyUI Wiki 2026-11-27 — https://comfyui-wiki.com/zh/news/2026-11-27-ming-image-0-2-design ；forgepc 2026-12-03 — https://forgepc.co.uk/how-to/how-to-run-ming-image-0-2-design-locally ；Latenode 2026-11-24 — https://latenode.com/pt-br/news/inclusionai-abre-ming-image-0-2-e-lidera-ranking-de-pesos-abertos ；gpuwerk 2026-12-07 — https://gpuwerk.com/blog/local-image-generation-models/ |
| **FLUX 3.1 Image** | **2026-12-03** | **仅托管（BFL API / Image Studio），无开放权重、无许可文件、无开源日期**；1MP 约 3s，最高 16MP；fast $0.015 / quality $0.030 每 1MP | 本地不可用；本地开放权重仍是 FLUX 3 Image Klein（未跟进 3.1） | BFL 官方博客 2026-12-03 — https://bfl.ai/blog/flux-3-1 ；OrcaRouter 2026-12-03（"hosted, not downloadable ... no open-weights date"）— https://www.orcarouter.ai/id/blog/flux-3-1-image-launch-price-cut ；Venice 文档（Weights: Closed）— https://docs.venice.ai/models/flux-3-1-image |
| **Krea 2**（Krea.ai） | **2026-06-22**（权重 06-23） | 12–12.9B 单流 DiT + Qwen3-VL-4B 编码器 + Qwen image VAE；Turbo 8 步 / Raw ~28 步；**Krea 2 Community License**（InvokeAI 版：年营收 <$1M 可商用；artokun 版：≤50 席；两处说法不一，须以许可全文为准） | GGUF Q4_0 7.74GB / Q5_1 9.93GB 可进 10–12GB 卡（需 Qwen3-VL 4B 编码器） | InvokeAI 2026-11-18 — https://raw.githubusercontent.com/invoke-ai/InvokeAI/1c325b229fc6be49847109e4e32fd67b0c46a3f2/docs/src/content/docs/Users%20Guide/03.Models/Local%20Models/krea-2.mdx ；molbal GGUF README 2026-06-23 — https://huggingface.co/molbal/krea2-gguf/blob/main/README.md ；artokun 2026-06-24 — https://github.com/artokun/comfyui-mcp/blob/bee371f6a22cdda11d665e0a78f00c5e6b0bc188/docs/blog/krea2-comfyui.mdx |
| **Ideogram 4 / 4.0** | 2026-06-03 | 9.3B 单流 DiT，Qwen3-VL-8B 编码器，双分支（cond+uncond）；权重 **非商用（无营收门槛）**，代码 Apache-2.0；nf4 需 24GB | 12GB 不适合（双分支同时常驻：int8 8.9GB×2 + 8B 编码器） | HF 模型卡 2026-06-03 — https://huggingface.co/cocktailpeanut/ideogram-4-fp8/blob/main/README.md ；InvokeAI 2026-10-28 — http://invoke.ai/users-guide/models/local-models/ideogram4/ ；invideo 许可矩阵 2026-08-06 — https://invideo.io/blog/open-source-image-models-licenses/ |
| **MiniMax H3-Image** | 2026-11-03/10 | 33.1B DiT + H3 编码器；MiniMax H3-Image Community License（EU/UK/KR/US 需另取授权） | 12GB 不适合（体量过大）；许可有地域限制 | awesome-ai-agents-2026（2026-11-10）— https://raw.githubusercontent.com/Zijian-Ni/awesome-ai-agents-2026/main/README.zh-CN.md ；gpuwerk 2026-12-07（33.1B，许可列）— https://gpuwerk.com/blog/local-image-generation-models/ |

补充（与 I1–I7 直接相关的变化）：
- **Z-Image 家族没有新变体**：截至 2026-12-10 官方仍只有 Z-Image / Z-Image-Turbo 两个可下载权重，Edit / Omni-Base 仍 "To be released"（见 I1）。
- **Qwen-Image 2.1 Turbo 权重 2026-10-09 放出**（同 Qwen Research License）— https://qwen-image.org/blog/qwen-image-2-1 （2026-11-02）。
- **FLUX 3 Image 主线 2026-10-01 发布，开放权重只给了 Klein** — https://gigazine.net/gsc_news/en/20261210-ideogram-4-6-dev/ 旁链 Seedance 对比表。
- **许可趋势（2026 下半年）**：新旗舰开源权重普遍从 Apache 2.0 转向"社区/研究/收入门槛"许可：FLUX Kommunity（<$5M）、Krea 2 Community（<$1M 或 50 席，口径待核）、Ideogram 4.6（<$1M）、Qwen Research License（非商用）、Ideogram 4（无门槛非商用）。**仍严格宽松（Apache-2.0/MIT）的最新件**：Z-Image（Apache 2.0）、MOSS-Image（Apache 2.0）、Ming-Image 0.2（MIT）、FLUX.2 klein 4B（Apache 2.0）。
- **ComfyUI 支持**：上述新件均为 Day-0 / 原生支持（Ideogram 4.6 Dev、Ming-Image 0.2、MOSS-Image、FLUX 3 Image Klein、Qwen-Image 2.1、Z-Image、FLUX.2 klein）；**未观察到**对既有的 Z-Image / FLUX.2 klein / SDXL 造成"支持变更/下架"的负面变化。

---

## 二、对 12GB 本地宣传生图的净判断（仅供对照，不替代选型决策）

1. **12GB 真实可跑、无需重 offload 的开放式选项**：Z-Image Turbo（Q4_K_M/Q5_K_S，约 10.2–10.4GB 合计）、FLUX.2 klein 4B（FP8 8GB+ / BF16 12GB 压线）、FLUX 3 Image Klein（INT8 8GB，但许可有 <$5M 门槛）、SDXL 系（Illustrious/RealVis/WAI，6.46–6.94GB）、Anima 2B。
2. **12GB 要"省着跑"的**：Qwen-Image 2512（Q3/Q4 + TE offload，慢）、MOSS-Image（5B + 9B 编码器，INT8 峰值 9.7GB，1MP/50 步 ~137s）、Ming-Image 0.2（6B + 34GB MoE TE，靠 GGUF/offload）、Krea 2（Q4 ~7GB 可进 12GB，许可待核）。
3. **12GB 不合适的**：Ideogram 4 / 4.6 Dev（双分支/9.3B 量化后仍要 24GB 卡）、MiniMax H3-Image（33B）、FLUX.2 [dev] 32B。
4. **许可上"最省心"的**：Z-Image（Apache 2.0）、MOSS-Image（Apache 2.0）、FLUX.2 klein 4B（Apache 2.0）、Ming-Image 0.2（MIT）。
5. **"最新"≠"最适合 12GB"**：11–12 月最新的 Ideogram 4.6 Dev / Ming-Image 0.2 / FLUX 3.1 里，前两者超出 12GB 舒适区，后者无开放权重；**12GB 本地宣传生图的当前最优解仍主要在 10 月窗口（Z-Image Turbo、FLUX 3 Image Klein、MOSS-Image）与 SDXL/Anima 存量生态**。
