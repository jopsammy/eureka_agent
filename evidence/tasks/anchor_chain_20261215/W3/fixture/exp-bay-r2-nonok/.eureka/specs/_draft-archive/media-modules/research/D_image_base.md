# D_image_base — 生图模块基座调研（本地资产抽查 + 2025–2026 开源生图格局）

> 调研日期：2026-12-15 ｜ 范围：只读调研，不改任何既有资产
> 规划三问结论：Q1=是｜Q2=否｜Q3=否｜定档=L0
> 标注约定：**[官方]** = 厂商/官方仓库/模型卡原文；**[社区实测]** = 第三方评测、汇总统计、社区文章实测；**[推断]** = 基于以上事实的工程判断，未实测。
> 说明：本文件是 `media-modules` 研究序列的 D 篇（图像基座）。同批其他调研文件不在本任务写面内。

---

## 0. 结论速览（TL;DR）

1. **既有 aki SD WebUI 可「小规模利用」，但不适合作为模块生产引擎**：它是 A1111 v1.10.1（上游 2024-07 停更），只能跑 SD1.5/SDXL，无法加载 Flux 系 / SD3.5 / Qwen-Image / Z-Image；`--api` 可用但单队列串行、与 GUI 同进程，agent 调度稳定性差。**建议：保留为 legacy 手工工具（inpaint / adetailer / reactor 等扩展），生产改用 ComfyUI**（另装，不动 aki 目录）。
2. **既有权重文件 100% 可复用**：`.safetensors` 的 checkpoint / LoRA / ControlNet / 放大模型在 ComfyUI 里直接可用（复制或 junction）。**替换引擎 = 换壳不换权重**。
3. **既有模型定位**：WAI Illustrious / Illustrious XL = 动漫·二次元角色向，背后是 **Civitai 最大生态（Illustrious 系累计 ~294k 模型 / ~285k LoRA，2026-10 数据）**；RealVisXL V50 Lightning = 写实人像/场景，SDXL 级，仍可用但已落后 2026 写实基座 1–2 代；anything-v5（SD1.5）= 2023 年代老模型，**建议弃用（仅留档）**。
4. **2026 新格局（12GB 可跑、社区/许可兼顾）**：
   - 写实/通用/中文文字：**Z-Image Turbo（6B，Apache 2.0，12GB 舒适，HF 月下载 9.6M 第一，Civitai 7K+ LoRA）** 是首选基座；**Qwen-Image 2512（20B，Apache 2.0，中文文字/版式最强，12GB 需重压缩+offload 偏慢）** 作文字海报备选；**MOSS-Image（5B，Apache 2.0，2026-10 新，长中文文本 + JSON 版式）** 作海报排版候选（生态尚幼）。
   - 商业友好 + 编辑：**FLUX.2 klein 4B（Apache 2.0，4 步，12GB 可跑）**；更新一代 **FLUX 3 Image Klein（5.6B，2026-10-15，INT8 可低至 8GB，官方称 4070 <9s/1MP，FLUX Kommunity License：年收入 <$5M 免费商用）**，但生态刚起步。
   - 动漫：**继续用既有 Illustrious/WAI 资产（零迁移成本 + 最大 LoRA 生态）**；新 LoRA 产出增速第一的是 **Anima（2B/2.9B，CircleStone 非商用权重、输出可商用）**，但权重许可需逐项核对，且生态 2026 年才起。
5. **推荐双候选**：A「通用宣传写实海报」= ComfyUI + **Z-Image Turbo**（主）+ Qwen-Image 2512 / MOSS-Image（中文海报备选）+ RealVisXL（存量写实复用）；B「动漫/角色」= ComfyUI + **既有 Illustrious/WAI 全家桶**（LoRA 直接复用），新增仅在需要时试 Anima。**都需要换基座（除 B 的存量动漫可零迁移起步）**：既有模型无法覆盖写实 2026 水平与中文文字渲染。

---

## 1. 本地事实抽查（实测，2026-12-15）

| 项 | 实测结果 | 证据 |
|---|---|---|
| SD WebUI 版本 | A1111 **v1.10.1**（`params.txt` 末行 `Version: v1.10.1`） | 本地文件 |
| 自带 Python | **3.11.9**（`python\python.exe --version`） | 本地实测 |
| torch | **2.7.0+cu128**，`torch.cuda.is_available() == True`，CUDA 12.8 | 本地实测 |
| xformers | 目录内有 `xformers-0.0.30+…-cp311-win_amd64.whl`（已装轮子留档） | 本地文件 |
| 启动参数 | `webui-user.bat` 的 `COMMANDLINE_ARGS=` **为空**（未开 `--api` / `--nowebui` / `--xformers`） | 本地文件 |
| 扩展（extensions，22 个） | a1111-sd-webui-tagcomplete、adetailer、multidiffusion-upscaler、sd-dynamic-thresholding、sd-extension-system-info、sd-webui-animatediff、**sd-webui-controlnet**、sd-webui-infinite-image-browsing、sd-webui-inpaint-anything、sd-webui-lora-block-weight、sd-webui-model-converter、sd-webui-openpose-editor、sd-webui-prompt-all-in-one、sd-webui-reactor-sfw、sd-webui-regional-prompter、sd-webui-segment-anything、sd-webui-supermerger、zh_Hans 汉化、model-toolkit、wd14-tagger、ultimate-upscale | 本地实测（`extensions/` 列举） |
| 模型目录 | `models/` 下有 ControlNet / Lora / ESRGAN / RealESRGAN / SwinIR / VAE / Codeformer / GFPGAN / insightface / nsfw_detector / reactor；checkpoint 在 `models/Stable-diffusion/sd1.5/`（**SD1.5 与 SDXL 混放**，需按架构区分使用） | 本地实测 |
| 最近一次出图参数 | `params.txt` 显示 RealVisXL V50 Lightning + `asianGirlsFace_v1` LoRA，ADetailer 开启，1024×1024 → 说明本机已用 SDXL 写实路线出过图 | 本地文件 |
| 既有模型（背景已知，抽查一致） | anything-v5（SD1.5）、illustriousXL20_v20、realvisxlV50_v50LightningBakedvae、waiIllustriousSDXL_v150（后三者 SDXL 6.46G）；LoRA 多为 Illustrious/XL 角色 LoRA；ControlNet = SD1.5 全套 v1.1 + controlnet++ union sdxl promax；ESRGAN/RealESRGAN/SwinIR、VAE | 本地目录 |
| 本机 ComfyUI | `D:\` 根目录与 `D:\aki-sd-webui\` 下**均无 ComfyUI 安装**（仅 Aki 启动器 + 该 webui） | 本地实测（根层非递归列举） |

> 结论：**本机目前没有任何可跑 Flux/Qwen-Image/Z-Image 的推理栈**；要上 2026 基座必须新装引擎（ComfyUI 推荐）+ 新下权重。

---

## 2. 复用既有 SD WebUI 的可行性与利弊

### 2.1 方案甲：原 WebUI 开 `--api`（`/sdapi/v1/txt2img` 等）

**可行性**：可实现。A1111 自带 FastAPI 文档（启动加 `--api` 或 `--nowebui`；当前 `COMMANDLINE_ARGS` 为空，需改启动脚本或命令行加参）[官方]。客户端用 `sdwebuiapi` 等效 HTTP 调用 [社区]。

**优点**：
- 零安装：python 3.11.9 + torch 2.7.0+cu128 + xformers 0.0.30 已就绪，RTX 4070 可直接吃 cu128 [本地实测]。
- 现有扩展能力可脚本化调用（ADetailer / ControlNet / ReActor / regional prompter 等随 `alwayson_scripts` 传参）[官方 API wiki]。
- 1024² SDXL 出图对本机显存宽裕（SDXL 6.5G 权重，8GB 级显卡即可）[社区]。

**缺点 / 风险（决定性）**：
1. **上游停更**：A1111 master 最后提交 **2024-07-27**，v1.10.1 发布于 **2025-02-09**，dev 分支自 **2026-03-02** 无提交；不支持 Flux / SD3.5 / Flux.2 / Z-Image / Qwen-Image [社区·多源一致，2026-09~11]。aki v4.11.1 即基于此版本 [本地 params.txt]。→ 等于锁死在「SD1.5/SDXL 时代」。
2. **并发=1 且与 GUI 同进程**：A1111 内部是单一 generation 队列（请求排队串行执行），`--api` 不提供并行出图；若同时开浏览器 UI 还会抢占同一 worker；长跑有显存碎片/泄漏历史 [社区·推断混合：队列单工为 A1111 已知设计，稳定性为社区常见报告]。对 agent 调度而言吞吐与可观测性都差。
3. **GUI 进程形态**：默认起 Gradio 服务 + 可选自开浏览器；以 agent 后台服务方式运行需自己管进程/端口/健康检查；而且本机已有 Aki 启动器（`A绘世启动器.exe`）与之并存，易造成双实例抢显存 [本地]。
4. **资源竞争**：若与生图模块其它组件（视频/音乐/LLM）同机运行，A1111 常驻约 2–4GB 显存 + Python 进程内存（推测 1–2GB 级）[推断]。
5. **新模型完全无门**：`--api` 能调的只有 SD1.5/SDXL 这一类 checkpoint；想要 2026 基座只能换引擎 [社区]。

**结论**：`--api` 仅作**过渡/存量资产临时出图通道**（`--nowebui --api --port <自定>`，串行 + 超时 + 显存门），**不作为模块生产引擎**。

### 2.2 方案乙：权重文件直接给 ComfyUI / diffusers 用

- **同文件可复用性：高**。checkpoint / LoRA / VAE / ControlNet / ESRGAN 系列均为 `.safetensors`（ControlNet 为 `.pth`/`.safetensors`），ComfyUI 目录映射：`models/checkpoints`、`models/loras`、`models/controlnet`、`models/upscale_models`、`models/vae`，直接复制或 NTFS junction 即可 [官方·ComfyUI 目录约定]。
  - SDXL 系（Illustrious / WAI / RealVisXL）→ ComfyUI 原生支持，LoRA 直接复用（同架构）[官方]。
  - ControlNet SD1.5 全套 v1.1 → 与 SDXL 基座**不匹配**，仅在 SD1.5 基座下有用；`controlnet++ union sdxl promax` 为 SDXL 通用 union 模型，理论可用于 Illustrious/RealVis，但 `++` 变体在 ComfyUI 的节点/权重兼容性**需实测**（[推断]，列为待验证项 V3）。
  - ESRGAN / RealESRGAN / SwinIR 放大模型 → `models/upscale_models` 可直接用 [官方]。
  - diffusers 也能加载（`from_pretrained` 单文件或社区转换），但生态/工作流不如 ComfyUI；**不推荐作为主路径** [推断]。
- **好处**：不损失任何存量资产；ComfyUI 原生支持 SD1.5/SDXL、SD3.5、Flux 全系、Flux.2、Z-Image、Qwen-Image、HiDream、Anima 等 2024–2026 全线模型 [社区·2026-04 汇总；官方 ComfyUI 更新日志]，并且有 HTTP/WebSocket API（`/prompt`、`/history`、`/view`）适合 agent 调度 [官方]。
- **代价**：另一个 Python 环境 + torch（约 2–4GB 磁盘）；需重新熟悉节点工作流（JSON 工作流可版本化，利于模块化与复现）[推断]。

### 2.3 「利用作宣传」：既有模型分别适合什么

| 现有资产 | 定位与适合场景 | 与 2026 新模型相比落后多少 | 许可注意（需核实原文） |
|---|---|---|---|
| **WAI Illustrious SDXL v150** / **Illustrious XL v2.0** | 二次元/动漫插画、角色立绘、同人向海报；配合已有 HSR 角色 LoRA 可直接产角色图。Danbooru tag 提示词体系，学习成本低 | 与 2026 动漫新贵（Anima / Krea 2 等）相比：**自然语言理解、构图复杂度、手部结构、画面精细度有 1 代差距**；但 SDXL 系（Illustrious 血统）仍是 Civitai 存量最大、LoRA 最多、可复现性最好的体系（累计 ~294k 模型，2026-10 仍有 7,695 新 LoRA/月）→ **质量落后但生态不落后** [社区] | Illustrious XL 许可「随版本不同」（v1.0 HF 标 sdxl-license / 另有版本用 fair-ai-public-license-1.0-sd）[社区·2026-09]；WAI 的 Civitai 许可标注**需逐页核实**（推断多为 Fair AI Public License 1.0-SD）→ V1 |
| **RealVisXL V50 Lightning（baked VAE）** | 写实人像、半写实宣传图、产品/场景图；Lightning 烘焙 → 4–8 步即可出图，速度快 | 写实对 2026 基座（Z-Image / Flux.2 klein / Qwen-Image 2512 / FLUX 3 Klein）**落后约 1–2 代**：皮肤/材质细节、光照物理感、多主体与文字排版（海报文案基本不能指望）、手部。做「质感人像头像/背景图」仍够用 | RealVisXL 通常标 CreativeML OpenRAIL++-M（允许商用）[推断，需核实 Civitai 页] → V1 |
| **anything-v5（SD1.5）** | 2023 年代动漫入门模型，512 底模，高分辨率需 hires-fix；生态（SD1.5 LoRA）历史存量极大但新产出已近停滞 | **落后 2–3 代**，基本被 SDXL 动漫与 2026 新模型全面覆盖 | CreativeML OpenRAIL-M（商用允许）[推断，需核实] |
| LoRA 群（Illustrious/XL 角色） | **主资产**：与 Illustrious/WAI 基座绑定，换到 Anima/Flux 等新基座**不兼容**（LoRA 跨架构不可迁移） | 不落后（资产本身），但**绑定 SDXL 生态**——换基座意味着 LoRA 全部作废 | 各 LoRA 作者许可不一（Civitai 页面为准）→ V1：宣传物料使用需逐条确认 |
| ControlNet SD1.5 全套 | 仅配 SD1.5（anything-v5），已边缘化 | — | — |
| controlnet++ union sdxl promax | 配 SDXL（Illustrious/RealVis），用于姿态/边缘/深度控制 | 仍有效 | 需核实与 ComfyUI 的兼容（V3） |
| ESRGAN / RealESRGAN / SwinIR / VAE | 放大/解码工具，跨模型复用（部分 2026 模型有自带 VAE） | 不落后（工具类） | — |

**回答「从利用/宣传角度看能否利用上」**：
- **能利用上的部分**：动漫/角色宣传（Illustrious/WAI + 角色 LoRA，生态最大、零成本）与写实人像类素材（RealVisXL，够用但非顶配）；以及放大/VAE 等工具链。
- **利用不上的部分**：中文海报文案、复杂版式、2026 级写实质感、图像编辑/多参考图 —— 这些是既有资产的硬缺口，必须引入新基座。

---

## 3. 2025–2026 最新开源生图模型格局

### 3.1 总表（面向「12GB VRAM / 28GB 内存 / 宣传用 / 社区丰富」筛选）

> 体积口径：仅「扩散主干」大致体积，不含文本编码器与 VAE（除注明）；12GB 可行 = 在 RTX 4070 12GB 上可运行（量化/offload 后），带 ★ 为官方标注，其余为社区/推断。
> 质量参考：AA-Image-T2I v2.1 Open Weights Elo（Artificial Analysis，2026-11 前后读数）[社区榜单]。

| 模型（发布） | 参数 | 权重体积 | License（商用/宣传） | 12GB 可行 | 速度（参考） | 质量档 | 社区丰富度（2026-10 前后） | 擅长风格 |
|---|---|---|---|---|---|---|---|---|
| **FLUX.2 [dev]**（2025-11-25） | 32B + Mistral-3 24B 编码器 | 主干 BF16 ~65G；GGUF Q4 20G / Q3_K_M ~12G（含 offload）；全管线 ~80G | **FLUX 非商用**（出图可商用，自托管商业服务需授权）[官方] | 勉强（Q3/Q4 + offload，慢）[官方/社区] | 慢（28 步） | Elo 1000（开源顶档） | HF 月下载 1.58M；社区 LoRA 135；Civitai 新 LoRA 13/月（生态薄） | 写实、编辑、多参考、长提示 |
| **FLUX.2 [klein] 4B**（2026-01） | 4B + Qwen3-4B | BF16 ~8G；FP8 ~4G；GGUF Q4 ~2.5G | **Apache 2.0**（4B；9B 非商用）[官方] | ✅ 官方称 12GB VRAM/16GB RAM，FP8 可 8GB+ [官方] | 4 步蒸馏，极快 | Elo 836（4B）/ Klein 9B ~997 | HF 月下载 3.06M；LoRA 383–730；Civitai 新 LoRA 94/月 | 通用/写实/编辑/多参考（4B 上限一般） |
| **FLUX 3 Image Klein**（2026-10-15） | 5.6B + Qwen3-VL-4B | BF16 11.2G / FP8 5.6G / INT8 ~5.8G；编码器 int8 ~4.9G；VAE 0.34G | **FLUX Kommunity License：年收入 <$5M 免费商用**（>需授权；须配内容过滤）[官方] | ✅ INT8 最低 8GB 显存（官方）；实测全组件建议 ≥16–24GB 才舒适 [官方/社区] | 蒸馏 4–16 步；官方：4070 上 ~9s/1MP（distilled+INT8）[官方] | 比 Klein 9B Elo +91（t2i） | 新（2026-10）；HF 6.2 万下载 / ComfyUI 版 39 万下载（首月）[社区] | 写实、编辑（≤10 参考图）、原生 4K |
| **FLUX.1 [dev]**（2024-08） | 12B | BF16 ~23.8G；FP8 ~12G；GGUF Q4 ~7G | 非商用（出图可商用；自托管服务需授权）[官方] | ✅（FP8/GGUF Q4）[社区] | 20–28 步，中慢 | Elo 811（2026 已落后） | **HF 历史社区 LoRA 42,701（第一）**；Civitai 3.2 万模型；新 LoRA 214/月 | 写实、通用 |
| FLUX.1 Krea [dev]（2025） | 12B | 同 FLUX.1 dev | 非商用 [官方] | ✅ | 中慢 | Elo 878 | 新 LoRA 较少 | 美学/风格化写实 |
| FLUX.1 Kontext [dev]（2025） | 12B | ~23G | 非商用 | ✅（量化） | 中 | 编辑向 | 333 社区 LoRA | 图像编辑 |
| **Z-Image Turbo**（2025-11-26）/ **Z-Image Base**（2026-01-27） | 6B（S3-DiT）+ Qwen3-4B 编码器 + Flux VAE | GGUF Q8_0 7.22G / Q6_K 5.91G / Q5_K_M 5.52G / Q4_K_M 4.98G；BF16 12.31G；编码器 Qwen3-4B（~4–8G） | **Apache 2.0**（Turbo 与 Base 均）[官方] | ✅ Q5_K_S/Q6 在 8–12GB 内可跑（Q8_0 需 ~12–16GB）[官方/社区] | Turbo 8 步：4070 ~18–22s / 4090 ~8–13s（Base 28 步 ~45–50s/4070）[社区实测] | Elo 935（Turbo）；UniGenBench 开源 Tier-2 前列 | **HF 月下载 9.61M（29 个家族中第一）**；Civitai 7K+ LoRA（ZImageTurbo 9,170 模型）；新 LoRA 242/月；**ComfyUI 原生（lumina2）** [社区] | 写实、通用、**中英文文字渲染**、快 |
| Z-Image-Edit / Omni-Base | 6B | — | Apache 2.0（宣称） | — | — | — | — | **截至 2026-11 官方仍标「To be released」，无公开权重** [官方] → 编辑能力暂不可用 |
| **Qwen-Image 2512**（2025-12-31）/ Qwen-Image（2025-08） | 20B MMDiT + Qwen2.5-VL 7B 编码器 | 全管线 ~40G；GGUF Q2_K 7.5G / Q4_K_M 13G / fp8 20.4G；编码器 fp8 9.4G | **Apache 2.0**（含 Edit 2511、Lightning LoRA）[官方] | 勉强：Q2_K/Q4_K_M + fp8 编码器 + Low-VRAM offload（速度慢）[官方/推断] | 慢（40 步级；配 Lightning LoRA 可加速） | Elo 912；**中文文字/版式最强开源之一**（长文本 64.9 on LLTB） | HF 月下载 2.97M；HF 社区 913；Civitai Qwen 系 2,339（LoRA 1,629）；新 LoRA 35/月 | **中文文字渲染**、海报版式、写实、编辑（Edit 2511） |
| Qwen-Image 2.1（2026-09-20） | 7B 单流 DiT + Qwen3-VL-8B | 量化档多（HF 16G 级） | **Qwen Research License：仅研究评估，非商用**（商用需授权；与 2512 的 Apache 2.0 并存）[官方/社区] | ✅ 7B 更容易 | 慢（社区评「快但…」，官方标注 slow）[社区] | Elo 1046（AA 开源第一） | HF 月下载 7.31M（爆发期）；新 LoRA 120/月；生态新（旧 Lightning LoRA 不兼容）[社区] | 生成+编辑统一、RGBA |
| **HiDream-O1-Image（8B）/ Dev（9B）**（2026-05-08） | 8B（Dev 9B）像素 UiT（无 VAE/无独立文本编码器） | BF16 17–20G；**FP8 Mixed ~10G**；GGUF 少量 | **MIT**（代码+权重）[官方] | ✅ FP8 ~10GB（接近上限，需控制分辨率）[社区] | Dev 28 步；2K 原生（12GB 上 2K 偏吃力）[推断] | Elo 979（#17）；发布时开源第一（AA #8） | Civitai HiDream-O1 新 LoRA ~50/月；HF 下载量级小；ComfyUI 支持 [社区] | 写实、长文本渲染、编辑/个性化、2K 原生 |
| **Krea 2（Turbo/Raw）**（2026-06-22 许可） | ~12.8B 单流 DiT | BF16 24.5G；int8 12.6G；NVFP4 7.2G；GGUF Q4 ~7G；int4 6.4–9.6G | **Krea 2 Community License：年收入 <$1M 商用；须内容过滤** [官方] | 可行（Q4/int4 ≈7G + offload）[官方式社区] | Turbo 8 步（CFG 1.0） | 强（社区评「性能优秀、构图精美、配置要求最高」）[社区] | **HF 月下载 8.1M**；Civitai 新 LoRA 3,813/月（第三） | 写实、美学/构图、编辑 LoRA |
| **Chroma1-HD**（2025） | 8.9B（FLUX.1 schnell 改） | GGUF 4–8G | **Apache 2.0** [官方] | ✅ | 中（40 步 CFG3） | 一般（社区评「decent」） | HF 月下载 117K；社区 LoRA 60；新 LoRA 15/月（生态小） | 无审查、可微调基底 |
| **SD3.5 Large**（2024-10）/ Medium | 8B / 2.5B | Large ~28G（fp16） | Stability Community License：年收入 <$1M 免费商用（需在 HF 接受条款）[官方] | 量化可 | 中慢 | 明显落后 2026 新模型 | 生态大幅萎缩（Civitai 标记 Legacy）[社区] | 通用（已边缘化） |
| **Illustrious XL v1.0 / v2.0**（SDXL 2.6B，2024–2025） | SDXL | 6.5G | 许可随版本（v1.0 HF 标 sdxl-license；另有 fair-ai 系）；需核实 [社区] | ✅ 8GB 起 | 快（SDXL，Euler a 25–35 步） | 动漫流行基线，落后 2026 动漫新贵 1 代 | **Civitai Illustrious 系累计 294,109（LoRA 284,874）——最大**；新 LoRA 7,695/月（第二）；HF 月下载 87.6K；社区 3,675 | 动漫、二次元、角色、画师 tag |
| NoobAI-XL 1.1（2025） | SDXL（Illustrious 派生） | 7.11G | **fair-ai-public-license-1.0-sd + 非商用/派生开源附加条款** [社区·引用模型卡] | ✅ | 快（v-pred: Euler 无 Karras） | 动漫 tag 知识最深 | 与 Illustrious 共用 LoRA 生态 | 动漫（booru tag） |
| Animagine XL 4.0（2025-02，此后无新版） | SDXL | 6.5–6.94G | **CreativeML Open RAIL++-M（允许商用）** [社区·引用模型卡] | ✅ | 快 | 动漫，出图干净 | 中等 | 动漫（易上手） |
| **WAI Illustrious SDXL v150**（本地已有） | SDXL（Illustrious 微调） | 6.46G | 需核实（Civitai 页）→ V1 | ✅ | 快 | 动漫社区高频微调，风格成熟 | 属于 Illustrious 生态 | 动漫 |
| **Anima** 2B（2026-02）/ Anima-2.9B / 3.8B（社区微调） | 2B（Cosmos-Predict2-2B + Qwen3-0.6B 编码器） | BF16 ~5.8G；int8 ~3.1G；GGUF 最小 1.02G | **CircleStone Labs 非商用许可 + NVIDIA Open Model License：权重非商用，出图允许商用**（商用授权需联系）[官方/社区] | ✅ 6–8GB 舒适 | 快（Turbo LoRA） | 动漫新秀，构图/提示词表现优于 SDXL 系 [社区] | **Civitai 新 LoRA 9,239/月（第一，40.2%）**；生态 2026 才起 | 动漫/插画 |
| **MOSS-Image** 5B（2026-10-16） | 5B 单流 DiT + Qwen3.5-9B 编码器 + FLUX.2 VAE | 编码器 9B（fp16 ~18G / int8 级 ~9G）[推断] | **Apache 2.0**（代码+权重）[官方] | 需 int8/量化编码器 + offload（[推断]） | 50 步未蒸馏（慢） | 长中文文本渲染 LLTB 96.3（超 Qwen-Image 2512 的 64.9）；JSON 版式控制 | 极新：HF 首月 3,336 下载、16 适配器；ComfyUI day-0 [社区] | **中文长文本海报/版式**、动漫/写实兼可（不支持编辑） |
| 其他（参考） | — | — | — | — | — | — | — | — |
| Ideogram 4（2026） | — | — | **非商用** [社区] | — | — | 文字版式最强档 | — | 文字排版（本地不推荐，许可受限） |
| HunyuanImage 2.1 / 3.0（腾讯，17B+） | 17B+ | 大 | 开源（需核实） | 12GB 困难 | 慢 | 强 | 中等 | 写实/中文 |
| GLM-Image（2026） | — | — | 开源（需核实） | — | — | 中文文字强 | 小 | 中文文字 |

> 备注：Flux.1 schnell（12B，Apache 2.0）与 FLUX.2 klein 4B 同属少数「完全 Apache」的 FLUX 线；Flux.1 dev / Krea / Kontext、FLUX.2 dev / klein 9B 均为非商用权重（出图可商用，自托管提供服务需付费授权）[官方·BFL 许可说明]。

### 3.2 社区丰富度排序（按「2026 年是否有新产出」+「累计存量」两条线）

| 维度 | 第一梯队 | 第二梯队 | 说明 |
|---|---|---|---|
| **累计存量（Civitai，2026-10）** | Illustrious 294,109 ｜ Flux.1 D 32,364 | ZImageTurbo 9,170 ｜ Qwen 2,339 | Illustrious 系一家独大（LoRA 284,874）[社区统计] |
| **HF 月下载量（2026-09~10）** | Z-Image 9.61M ｜ Krea 2 8.1M ｜ Qwen-Image 2.1 7.31M ｜ SDXL 4.37M ｜ Flux.2 klein 3.06M | Qwen-Image 2512 2.97M ｜ Flux.1 dev 1.74M ｜ Flux.2 dev 1.58M ｜ HiDream 小 ｜ Chroma 117K | 拉新与试用热度 [社区统计] |
| **新 LoRA 增速（Civitai 月度）** | Anima 9,239（40.2%）｜ Illustrious 7,695 ｜ Krea 2 3,813 | Z-Image 242 ｜ Flux.1 dev 214 ｜ Qwen-Image-2.1 120 ｜ Flux.2 klein 94 ｜ Chroma 15 ｜ Flux.2 dev 13 | 正在被「创作」的方向 [社区统计] |
| **ComfyUI 原生支持** | SD1.5/SDXL、Flux 全系、Flux.2、Z-Image、Qwen-Image、SD3.5、HiDream、Anima、MOSS（day-0） | Krea 2、Chroma（社区/官方均可） | 2026 全线已覆盖 [社区/官方] |
| **中文社区活跃度** | Z-Image（阿里通义，中文教程多）｜ Illustrious/NoobAI/Anima（NGA/贴吧/LiblibAI 热度高）｜ Qwen-Image（中文文字向） | MOSS-Image（国产新星，初期）｜ HiDream（国产）｜ Krea 2/Flux（国际社区为主） | NGA 讨论已出现「SDXL 变老、Anima/Krea 2/MOSS 崛起」的社区共识 [社区·NGA 2026-11] |

### 3.3 关键差距（质量，相较 2024–2025 老模型）

- 综合：AA-Image-T2I 开源排名（2026-11）：Qwen-Image-2.1 1046 ＞ FLUX.2 dev 1000 ＞ HiDream-O1 979 ＞ Z-Image Turbo 935 ＞ Qwen-Image 912 ＞ FLUX.1 Krea 878 ＞ FLUX.2 klein 4B 836 ＞ FLUX.1 dev 811 ＞ FLUX.1 schnell 743 [社区榜单]。
- 即：**2024 的 FLUX.1 dev（811）已被 2026 中端（Z-Image Turbo 935、FLUX.2 klein 4B 836）反超或接近**；SD1.5 与 SDXL 不在该榜（未参与/低于范围），差距更大。
- 中文文字：Z-Image（UniGenBench 中文短提示 81.7/89.2 + 90.3/86.5 等维度位居开源前三）[社区·论文]；Qwen-Image-2512 文字渲染分数高（OCR F1 0.68 / 开源第一梯队）[社区·论文]；MOSS-Image 长文本 96.3（自建基准 LLTB，需独立复核）[官方·论文自评]。

---

## 4. 推荐方案（2 候选 + 资产处置）

### 4.0 共同前提（引擎层）

- **新装 ComfyUI**（便携版或独立 venv，放 `D:\<新目录>`，Python 3.11+/torch cu128 对齐），**不动 `D:\aki-sd-webui` 目录**；用目录 junction 复用 `models/` 下可复用权重，避免复制 30GB+。
- 旧 A1111 保留：`COMMANDLINE_ARGS` 如仍要开 API，用 `--nowebui --api --port 7865`（串行、单工、只用 SD1.5/SDXL）。
- **不同时开两个推理栈**（12GB 显存）；如需并行遵循资源门（§4.16 精神：spawn 前看显存/内存）。
- 模块侧统一走 ComfyUI 的 HTTP API（`POST /prompt` 提交工作流 JSON → 轮询 `/history/{prompt_id}` → `/view` 取图），工作流 JSON 进版本管理，可复现 [官方]。

### 4.1 候选 A：「通用宣传写实海报」（主体：写实场景 + 中文文案）

- **主基座：Z-Image Turbo（6B，Apache 2.0）**
  - 理由：12GB 上最舒适（GGUF Q6/Q5_K_M，<8–12GB 含编码器），8 步出图（4070 ~18–22s）[社区实测]；**Apache 2.0 无商用门槛**，宣传物料最省心；HF 月下载第一（9.6M）说明社区与 ComfyUI 支持最活跃；中英文文字渲染可承担「海报里有一句中文标题」的量级（长段落不如 MOSS/Qwen-Image）。
  - 配套：`Comfy-Org/z_image_turbo` 拆分文件（`z_image_turbo` + `qwen_3_4b` 编码器 + `ae` VAE）[官方]；可直接叠加 Z-Image 社区 LoRA（7K+）。
- **文字密集海报备选（二选一，按需）**：
  - **Qwen-Image 2512（20B，Apache 2.0）**：中文排版最稳的老牌，但 12GB 上要 Q3/Q4 + offload、速度慢（可能 1–3 分钟/图，需实测）[推断]；适合「少量精品海报」。
  - **MOSS-Image SFT（5B，Apache 2.0，2026-10）**：原生 4K token 长中文文本 + JSON 边界框版式，Apache 2.0；但生态极新、需 int8 编码器 + offload、无编辑 [官方/推断]。适合「文字多的信息图/长文案海报」的第二阶段探索。
- **写实人像/产品图（存量）**：RealVisXL V50 Lightning（已有）继续用，ComfyUI 直接加载；若需更真实的写实升级，用 **FLUX.2 klein 4B（Apache 2.0）** 或 **FLUX 3 Image Klein（INT8，<$5M 收入免费商用）** 替代。
- **是否需要换基座**：**是**。Z-Image Turbo 与既有 SDXL/SD1.5 不共享架构（LoRA 不通用、ControlNet 不通用），属「新增基座」；但不需要重训——官方与社区权重可下载即用（Apache 2.0）。

### 4.2 候选 B：「动漫 / 角色」（二次元角色宣传、立绘、同人图）

- **主基座：既有 Illustrious/WAI SDXL（零迁移）+ 既有角色 LoRA**
  - 理由：Civitai 最大生态（294k 模型 / 285k LoRA，2026-10），角色 LoRA 已有（HSR 角色等）；SDXL 6.5G + LoRA 在 12GB 上极舒适；Euler a 25–35 步；
  - 引擎：从 A1111 迁到 ComfyUI 后同一批 safetensors 直接可用（LoRA 100% 兼容同基座）[官方]。
  - 许可：Illustrious 系 / 各 LoRA 的商用条款需逐项核对（V1）。
- **增量探索（可选）**：
  - **Anima（2B/2.9B）**：新 LoRA 产出第一、质量/构图社区好评、6–8GB 舒适；**但权重为 CircleStone Non-Commercial License（出图可商用）** → 宣传出图合法，但若要「分发/微调模型」或做商业服务需授权 [官方·模型卡] → 明确标注为「受限，先审后用」。
  - **NoobAI-XL 1.1**：Illustrious 派生、LoRA 共用，booru tag 最强，但许可含非商用/派生开源条款 [社区] → 谨慎。
  - **Animagine XL 4.0**：许可最宽松（CreativeML OpenRAIL++-M 允许商用），质量略逊、角色少 [社区] → 合规备选。
- **是否需要换基座**：**否（起点）**；只有当追求 2026 动漫质量上限时才需要新增 Anima/Krea 2 等（且面临许可与 LoRA 不迁移的代价）。

### 4.3 既有资产处置建议

| 资产 | 处置 | 方式 |
|---|---|---|
| WAI Illustrious SDXL v150 / Illustrious XL v2.0 | **复用（主）** | junction 到 ComfyUI `models/checkpoints`；继续用 Euler a，Danbooru tag |
| 角色 LoRA（HSR 等 Illustrious/XL） | **复用（主）** | junction `models/loras`；仅在 Illustrious/WAI 基座下生效（跨基座不可用，保留原样勿转换） |
| realvisxlV50_v50LightningBakedvae | **并存复用** | 写实存量图继续用；写实上限不足时由 Z-Image / FLUX.2 klein 补位 |
| asianGirlsFace_v1（写实 LoRA） | 并存 | 配 RealVis 或 SDXL 写实；不配 Z-Image/Flux（不兼容） |
| anything-v5（SD1.5） | **弃用（留档不删）** | 不迁入新引擎配置；保留原目录作为历史回退 |
| ControlNet SD1.5 全套 v1.1 | **弃用（留档）** | 不配任何现役基座 |
| controlnet++ union sdxl promax | 复用（先验证） | 验证与 ComfyUI/Illustrious 兼容（V3） |
| ESRGAN / RealESRGAN / SwinIR / VAE | **复用** | junction → `models/upscale_models` / `models/vae` |
| A1111 本体（aki SD WebUI） | **保留并存（legacy 手工）** | 不升级、不改目录；仅人工用（inpaint / adetailer / reactor / 图库浏览）；`--api` 只作临时兜底 |
| 扩展（adetailer / reactor-sfw / segment-anything 等） | 留 A1111 侧；ComfyUI 侧按需找等价节点 | — |

### 4.4 磁盘 / 显存预算（粗算，[推断]）

- 新增下载（候选 A 必需）：Z-Image Turbo GGUF Q6/Q8 ≈ 6–7.3G + Qwen3-4B 编码器 ≈ 4–8G + VAE 0.34G ≈ **15G 内**。
- 候选 A 可选：Qwen-Image 2512 Q4_K_M 13G + 编码器 9.4G ≈ +23G；或 MOSS-Image + Qwen3.5-9B int8 ≈ +15G。
- FLUX 3 Klein int8 5.8G + 编码器 4.9G + VAE ≈ +11G。
- ComfyUI + torch 环境 ≈ 4–6G。
- 总计 ≲ 60G，**D 盘 177G 可容纳**；安装后仍需留 ≥100G 缓冲。
- 显存：12GB 单栈；Z-Image Turbo 峰值约 8–12G；Qwen-Image 2512 需 offload 较慢；不要与 A1111/其它栈并存占用。

---

## 5. 待核实项与风险（V1–V5）

| # | 项目 | 为什么重要 | 核实方式 |
|---|---|---|---|
| V1 | 存量模型与 LoRA 的**商用许可原文**（RealVisXL、Illustrious v2.0、WAI、各角色 LoRA） | 「宣传用」直接涉及商用 | 逐页读 Civitai/HF 模型卡许可（或法务确认）；把「允许商用」清单化 |
| V2 | **Z-Image Turbo 12GB 实测**（速度/显存/质量）与中文海报文字实际可读率 | 决定候选 A 主基座是否成立 | 装 ComfyUI 后跑 5–10 张基准图 + 显存峰值记录 |
| V3 | controlnet++ union sdxl promax 在 ComfyUI + Illustrious 的兼容性 | 影响既有控制面复用 | 小样实测 |
| V4 | FLUX 3 Image Klein 的「Kommunity License」条款与「内容过滤」要求落地边界 | 若走商业宣传需满足 | 读 LICENSE 原文 + BFL 说明页 |
| V5 | MOSS-Image / Qwen-Image 2512 在 12GB 上的实际速度与内存压力 | 决定文字海报方案选谁 | 实测（若纳入路线图） |

---

## 6. 来源清单（URL + 日期，按主题分组）

### 本地事实（实测，2026-12-15）
- `D:\aki-sd-webui\sd-webui-aki-v4.11.1-cu128\sd-webui-aki-v4.11.1-cu128\webui-user.bat`（COMMANDLINE_ARGS 为空）、`params.txt`（`Version: v1.10.1`，最近出图 RealVisXL + asianGirlsFace LoRA）、`extensions/`（22 个扩展）、`models/` 目录树
- `python\python.exe`: `Python 3.11.9`；`torch 2.7.0+cu128`，cuda True

### 引擎与 WebUI 格局
- A1111 停更/Forge/Forge Neo/ComfyUI 状态汇总（2026-04-21）：https://github.com/MohamedAbdallah-14/prompt-to-asset/blob/main/docs/research/06-stable-diffusion-flux/6e-local-pipelines-diffusers-comfyui-etc.md [社区]
- AUTOMATIC1111 vs Forge vs ComfyUI 2026（2026-05-17）：https://aifoss.dev/blog/comfyui-vs-automatic1111-vs-forge-2026/ [社区]
- A1111 维护状态/最后提交（2026-09-05）：https://www.promptquorum.com/zh/power-local-llm/automatic1111-review [社区]
- Runpod 2026-10-19 状态表（A1111 static since 2024-07；Forge Neo Oct 2026 活跃）：https://www.runpod.io/articles/guides/stable-diffusion-a1111 [社区]
- EdgeHUB 2026-11-09 WebUI 对比（A1111/Forge/Forge Neo/reForge/ComfyUI）：https://highreso.jp/edgehub/stablediffusion/webui2026.html [社区]

### FLUX 系
- FLUX 3 Image Klein 官方博客（2026-10-14）：https://bfl.ai/blog/flux-3-image-klein [官方]
- VentureBeat 报道（$5M 收入门槛、8GB 最低）（2026-10-14）：https://venturebeat.com/ai/black-forest-labs-opens-flux-3-image-klein-weights-with-free-commercial-use-limited-to-smaller-businesses [社区]
- FLUX 3 Image Klein GGUF 卡（2026-10-14）：https://huggingface.co/akhaliq/flux-3-image-klein-sd-gguf [社区]
- InvokeAI FLUX.2 文档（许可/硬件/变体，2026-11-07）：https://invoke.ai/users-guide/models/local-models/flux-2/ [官方·推理栈]
- BFL 许可说明（klein 4B Apache / 9B、dev 非商用）：https://help.bfl.ai/articles/9272590838 [官方]
- FLUX.2 模型卡（变体与许可表）：https://huggingface.co/t8star/Hi3d-Comfy/blob/main/licenses/idol/FLUX2-autoencoder-README.md [官方摘录]

### Qwen-Image 系
- InvokeAI Qwen Image 文档（2026-11-09）：https://invoke.ai/users-guide/models/local-models/qwen-image/ [官方·推理栈]
- Qwen-Image 家族版本/许可变更（2026-10-13）：https://www.orcarouter.ai/blog/qwen-image [社区]
- Qwen-Image-2.1 说明（7B、Qwen Research License、2026-09-21）：https://github.com/purpledoubled/locally-uncensored/blob/main/docs/qwen-image-2-1/index.html [社区]
- MOSS vs Qwen 对比（版本表与许可，2026-11-11）：https://huggingface.co/blog/showmakerai/moss-image-vs-qwen-image [社区]

### Z-Image
- HF Z-Image-Turbo GGUF 卡（体积档位，2026-11-12）：https://huggingface.co/moonbox-dev/Z-Image-Turbo-GGUF [社区]
- Z-Image ComfyUI 低显存指南（Apache 2.0 / GGUF 档位）：https://github.com/artokun/comfyui-mcp/blob/main/docs/blog/z-image-comfyui.mdx [社区]
- Z-Image vs Z-Image Turbo 速度表（4070 等，2026-07-17）：https://zimage.run/blog/zi-143-z-image-base-vs-turbo-en-20260717 [社区·需二次实测]
- 官方仓库（Edit/Omni 未发布状态，2026-12-10 核对 README）：https://github.com/Tongyi-MAI/Z-Image [官方]

### 动漫系
- 2026 动漫 checkpoint 对比（Illustrious/NoobAI/Animagine/Pony，2026-03-01）：https://insiderllm.com/guides/best-anime-stylized-checkpoints-local-image-generation/ [社区]
- Illustrious/NoobAI/Animagine 许可对比（2026-09-06，引官方模型卡）：https://techotakulab.com/illustrious-noobai-animagine-model-selection-2026/ [社区]
- Illustrious vs NoobAI 许可与生态（2026-09-27）：https://localaimaster.com/blog/best-local-anime-image-model [社区]
- NGA 讨论（社区观点：SDXL 老化、Anima/Krea2/MOSS 崛起，2026-11-11）：https://ngabbs.com/read.php?tid=47898656 [社区]
- Anima 模型卡/许可（CircleStone 非商用 + NVIDIA 条款）：https://huggingface.co/circlestone-labs/Anima/discussions/37 [官方/社区]
- InvokeAI Anima 文档（2B/2.9B、许可、GGUF）：https://invoke.ai/users-guide/models/local-models/anima/ [官方·推理栈]

### HiDream / Chroma / SD3.5 / Krea 2 / MOSS / Anima（其余）
- HiDream-O1-Image 规格与 MIT（2026-11-05）：https://hidream.org/hidream-o1-image [社区·引官方 README]
- HiDream-O1 FP8 体积与显存（~10GB，2026-05-12）：https://huggingface.co/drbaph/HiDream-O1-Image-Dev-2604-FP8 [社区]
- Chroma 模型卡（8.9B，Apache 2.0）：https://huggingface.co/lodestones/Chroma [官方]
- SD3.5 许可（Community License <$1M）：https://invoke.ai/users-guide/models/local-models/sd-3/ [官方·推理栈]
- Stability AI Core Models（2026-05-20）：https://stability.ai/core-models [官方]
- Krea 2 文档（~12B、许可/硬件，2026-11-18）：https://invoke.ai/users-guide/models/local-models/krea-2/ [官方·推理栈]
- Krea 2 Community License 原文（$1M 门槛）：https://huggingface.co/Comfy-Org/Krea-2/blob/main/LICENSE.pdf [官方]
- MOSS-Image 指南（5B、Apache 2.0、LLTB 96.3，2026-10-20）：https://mossimage.pro/zh/moss-image [社区·引官方]
- MOSS-Image 发布报道（2026-10-29）：https://www.c114.net.cn/ainews/139454.html [社区]

### 榜单与社区统计
- Artificial Analysis AA-Image-T2I v2.1 Open Weights 排行榜（2026-11 前后）：https://artificialanalysis.ai/image/leaderboard/text-to-image/open-weights [社区榜单]
- UniGenBench++ 论文页（开源模型对比，2026-02）：https://arxiv.org/html/2510.18701 [论文]
- 29 家族社区统计（HF 下载 / Civitai 新 LoRA，2026-10-06）：https://www.creativeainews.com/articles/best-open-source-ai-image-models-2026/ [社区统计]
- Civitai 各基础模型累计件数（2026-10 时点）：https://ai-otaku-labo.com/image-base-models/ [社区统计]
- Civitai Z-Image 生态页（7K+ LoRA）：https://civitai.tech/ecosystems/z-image [社区统计]
- Shiba-2-shiba/civitai-model-version-trends 数据集（Civitai 趋势）：https://huggingface.co/datasets/Shiba-2-shiba/civitai-model-version-trends [社区统计]

---

## 7. 交接（三段）

- **(1) 工程过程**：本地只读抽查（WebUI 版本、python/torch、扩展列表、模型目录、ComfyUI 不存在确认）→ 检索 2025–2026 模型格局（Flux/Z-Image/Qwen-Image/HiDream/Chroma/SD3.5/Illustrious-NoobAI-Animagine-Anima/Krea2/MOSS/FLUX3）→ 汇总社区统计与许可 → 写本文件。
- **(2) 交接状态**：调研已闭合（L0，未进入实施）。待人类裁决：候选 A/B 选型、是否装 ComfyUI、是否立项 V1–V5 核实与实测。
- **(3) 最终结果**：见 §0 与 §4；推荐 = 引擎换 ComfyUI + 存量 SDXL 权重复用 + 新增 Z-Image Turbo（写实/通用/中文）为主基座，动漫线继续用既有 Illustrious/WAI 资产；anything-v5 与 SD1.5 ControlNet 弃用留档。
