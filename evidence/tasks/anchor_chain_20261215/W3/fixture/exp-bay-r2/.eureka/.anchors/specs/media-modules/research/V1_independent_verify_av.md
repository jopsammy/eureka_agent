# V1 独立复核报告：MiniMax H3 / MiniMax Music 3 及 12GB 本地可跑性（verify-only）

- 复核角色：独立复核者（verify-only），不采信待核结论的转述，全部结论由本人独立发起的 websearch / webfetch 得出
- 复核日期：2026-12-15
- 对象机器假设：RTX 4070 12GB VRAM / 28GB RAM / Windows
- 判定图例：✅ 证实｜⚠️ 部分（写明差异）｜❌ 证伪（给正确值）｜❓ 查不到
- 取证说明：直接 webfetch `huggingface.co` 原文在本环境返回 404（抓取 provider 失败），故 HF 原文以搜索快照 / 第三方逐字转载 / 官方文档镜像交叉核对；关键数字均取至少两个独立来源。search 结果里的 `date` 字段带 UTC 偏移，本文日期按文章正文/官方时区语义写（如 2026-07-31 = 北京时间）。

---

## 〇、判定汇总表

| 编号 | 判定 | 一句话 |
|---|---|---|
| V1 | ✅ 证实 | 2026-07-31 API、2026-08-03 开放权重；HF `MiniMaxAI/MiniMax-H3`；33B dense 单流、视频+32kHz 立体声同一次前向；开放仅 FL2VA / Ref2VA，Context-IR 与 Regenerate-2K 仅 API（"Hailuo 3.0" 别名成立，Hailuo 03 / 海螺 3.0 同义） |
| V2 | ✅ 证实（补 2 条遗漏义务） | 许可文本逐条对上：非商用免费（限适用地域）、<$20M 可商用、排除 US/EU/UK/KR、§V.3 禁止用 Works/Outputs 改进其他 AI 模型；**遗漏**：§IV.2 商用 UI 须显著展示 "MiniMax H3"；§V.4 地域排除连"输出"一并受限（排除地域连非商用也不授权）；另有 AUP 机器生成内容披露义务 |
| V3 | ⚠️ 部分 | 配置与门槛全对（21GB pruned int8 / 15.7GB nvfp4 TE / fp16 video VAE / 32GB 内存门槛 / 16GB 内存退化）；小差异：RTX 4070 实测 864×480 20 步 warm 为 **5 分 12 秒**（落在 6–10 分钟区间下沿之外）；"1280×736 7–17 分钟（Turbo+EasyCache）"里的 17 分钟是**未加速 20 步**（Turbo4+EasyCache 约 7 分钟） |
| V4 | ✅ 证实 | `Comfy-Org/MiniMax-H3` 存在（官方文档直链）；ComfyUI **0.30.0 及以上**原生提供 T2V/I2V/R2V 模板 |
| V5 | ✅ 证实（加 2 条注） | Wan2.2 TI2V-5B Apache-2.0（2025-07-28）✅；4070 SUPER 12G 576×1024/81f/6 步 Turbo 56–86 s ✅；HunyuanVideo 1.5 8.3B 官方最低 14GB（启用 offload）✅；Wan 2.5/2.6/2.7 与 3.0 无公开权重 ✅。注：HunyuanVideo 1.5 是腾讯社区许可（非 Apache，排除 EU/UK/KR）；Wan 仍在更新的 Apache-2.0 件只有 2.2 的衍生（Wan-Dancer-14B / Wan2.2-Animate-2） |
| M1 | ✅ 证实 | HF `MiniMaxAI/MiniMax-Music3`（repo createdAt 2026-08-07，2026-08-13 公布权重）、GitHub `MiniMax-AI/MiniMax-Music3`；8B + 0.6B + 2.4B + 123M ≈ 11.1B；上游仓库 ~57.4GB（官方文档原文） |
| M2 | ✅ 证实 | 许可文本对上：可商用、商用 UI 须显著展示 "MiniMax-Music3"、年营收（含关联方）>$20M 须事先书面授权；Music3 许可**无** H3 式地域排除 |
| M3 | ⚠️ 部分 | SGLang-Omni 1×H200/双卡参考部署、"非消费级指南" ✅；diffusers 全量 ~23GB、group-offload 8GB ✅；12GB 卡 ~10–11GB 峰值（4070 Ti 实测 120 s 生成）✅；主机内存 ≥32GB ✅；文件体积 2.33GB / 8.57GB / 217MB ✅。**错 2 处**：①"Comfy-Org 重打包 INT8 套件约 15.5–16GB"❌——INT8 三件合计 **≈11.1GB**（HF 十进制 11.9GB）；15.4–15.5GB 是 16GB 卡实测**显存峰值**（fp16 DiT + int8 TE），不是磁盘；②"ComfyUI v0.33.1+ 原生"⚠️——原生节点 **v0.33.0（2026-08-13 tag）** 即已内置，v0.33.1 只是修了非 dynamic-VRAM 下的 bug |
| M4 | ⚠️ 部分 | ACE-Step 1.5（2B turbo / MIT / <4GB 官方口径 / 10s–10min / ComfyUI 原生 / 4070 12GB 2 分钟歌 ~30 秒）✅；XL 4B ≥12GB 需 CPU offload + INT8 ✅（官方卡原文）；Stable Audio 3 纯器乐 ✅。**差异**：YuE2-3B 权重 CC BY-NC 4.0 属实，但许可（2026-09-16 更新）**豁免个人创作者**免费商用其产出，企业需商用授权——"不可免费商用"过于绝对 |
| M5 | ✅ 证实 | 官方 API 文档原文：自 2026-08-20 起付费接口（音乐生成、歌词生成）不再面向新用户，历史付费用户可续用；免费接口 Music-3.0-free / Music-2.6-free / music-cover-free 停服 |

**最重要的差异（按重要度）**
1. **M3 "INT8 套件约 15.5–16GB" 数字错**：实际磁盘 ≈11.1GB（2.33+8.57+0.21）；15.5GB 是 16GB 卡上的实测 VRAM 峰值 / bf16 文本编码器加载值，别拿它估下载体积。
2. **V2 许可只说了一半**：漏了商用 UI 必须展示 "MiniMax H3"（§IV.2）与地域排除延伸到输出（§V.4）——后者意味着排除地域连"非商用本地跑 + 分发产出"都不在授权范围。
3. **M4 YuE2 的 NC 表述不准确**：个人可免费商用产出；企业才需授权。
4. **M3 ComfyUI 最低版本是 0.33.0，不是 0.33.1**（0.33.1 是修 bug 版）。
5. **V3 两个耗时的括注不够严谨**：5 分 12 秒的 4070 实测略低于"6–10 分钟"；17 分钟是未加速 20 步的结果，Turbo+EasyCache 是 ~7 分钟。

---

## 一、视频类逐条详核

### V1. MiniMax H3（Hailuo 3.0）发布 / 开放权重 / 架构 / 开放范围 — ✅ 证实

主张拆解与证据：

| 子项 | 结论 | 证据（URL + 页面日期） |
|---|---|---|
| 2026-07-31 发布 API | ✅ | Reuters《China's MiniMax releases H3 video model》2026-07-31 — https://www.reuters.com/5f374b32b07b/world/china/chinas-minimax-releases-h3-video-model-2026-07-31/ ；上海证券报 2026-07-31 — https://m.cnstock.com/commonDetail/753355 ；新浪财经 2026-07-31 — http://finance.sina.com.cn/jjxw/2026-07-31/doc-inikstfi4461276.shtml （"7月31日，MiniMax 发布……并宣布近期开源"） |
| 2026-08 开放权重 | ✅（精确到 **2026-08-03**） | 证券时报 2026-08-03《MiniMax H3 正式开源》— https://stcn.com/article/detail/4054884.html ；中国新闻周刊/搜狐 2026-08-03 — https://www.sohu.com/a/1058238948_220095 ；MiniMax 官方新闻页（2026-08-02 起）— https://www.minimax.io/news/minimax-h3-open-source ；第三方时间线 2026-08-05 — https://minimax3.com/blog/minimax-h3-open-weights （"2 Aug license / 3 Aug weights on HF"） |
| 别名 Hailuo 3.0 | ✅ | HF blog 2026-08-01《What Is MiniMax H3 (Hailuo 3.0)?》— https://huggingface.co/blog/ResterChed/minimax-h3-hailuo-3-0 ；Kapwing 2026-08-31 — https://www.kapwing.com/resources/how-to-prompt-minimax-h3-hailuo-3-0-a-guide-for-ai-video-creators/ （"Hailuo 3.0 / Hailuo H3 / Hailuo 03" 同义） |
| HF 仓库 `MiniMaxAI/MiniMax-H3` | ✅ | 官方部署文档（最后审阅 2026-08-26）— https://platform.minimax.io/docs/guides/local-deploy-h3 ："Model: MiniMaxAI/MiniMax-H3, revision 42ed227e…"；minimaxh3.co.kr 2026-08-06 实测 HF API — https://minimaxh3.co.kr/en/blog/minimax-h3-download （全仓 498.5GB，未 gated） |
| 33B dense 全模态，视频 + 32kHz 立体声同一前向 | ✅ | 官方文档/模型卡口径转述：minimaxh3.app 2026-09-02/09-06 — https://minimaxh3.app/zh/posts/minimax-h3-local-comfyui 、https://minimaxh3.app/zh/posts/minimax-h3-vram-requirements （"33B 参数的稠密单流 Transformer，一次前向同时生成视频和 32 kHz 立体声音频，24 FPS，4–15 秒"）；ComfyUI Day-0 公告转述（33.12B → 剪枝 ~20.11B）— https://www.orcarouter.ai/zh-CN/blog/how-to-use-minimax-h3 2026-08-04 |
| 开放权重仅 FL2VA + Ref2VA；Context-IR / Regenerate-2K 仅 API | ✅ | 官方文档（2026-08-26）— https://platform.minimax.io/docs/guides/local-deploy-h3 ："The open release contains H3-Base FL2VA and Ref2VA. It does not contain H3-Context-IR or H3-Regenerate-2K."；中文同文 — https://platform.minimax.cn/docs/guides/local-deploy-h3 |

差异 / 注：
- "2026-08 开放权重"无误，精确日期 = **2026-08-03**（许可文本日期 2026-08-02）。
- 本地 H3-Base 输出面向 **768p 基础画布**（16:9 约 768×1344，短边 768，32 的倍数），2K 属托管 Regenerate-2K 工作流——不要理解成 12GB 本地能出 2K。

---

### V2. 许可 = MiniMax H3 Community License — ✅ 证实（有 2 条遗漏义务）

| 子项 | 结论 | 证据（URL + 页面日期） |
|---|---|---|
| 非商用免费 | ✅（限适用地域） | 许可原文（镜像逐字）— https://huggingface.co/xtanqn/MiniMax-H3-fl2va-ref2va-b25-49-r1024-r0/blob/871f7efbbed98cd918d5f3c9865ef5955e4f8ba7/LICENSE （页日期 2026-09-06；"MiniMax H3 release date/License date: August 2, 2026"） |
| 年营收 <$20M 可商用 | ✅ | 同上 §IV.1；中文转述 — https://minimaxh3.studio/blog/minimax-h3-commercial-license （2026-10-05） |
| 排除地域 US/EU/UK/KR | ✅ | 同上 §I.3/§I.5："Excluded Territories means the European Union, the United Kingdom, the Republic of Korea and the United States of America"；韩文逐条解读 — https://minimaxh3.co.kr/blog/minimax-h3-open-source （2026-08-05） |
| 禁止用输出训练其他模型 | ✅ | 同上 §V.3："You may not use the MiniMax H3 Works or any of their Outputs or results to improve any other artificial intelligence model (other than MiniMax H3 or its Model Derivatives)"；Sceneworks 合规注记 2026-11-22 — https://github.com/sceneworks/sceneworks/blob/7bf521b5…/docs/minimax-h3-use-restriction-safeguards.md |

差异 / 遗漏（主张未写但成立）：
1. **§IV.2 商用 UI 展示义务**："You shall prominently display 'MiniMax H3' on the user interface of commercial product or service"（见 https://github.com/LynnReal-AI/LynnReal-Omni/blob/main/LICENSE 2026-09-12 逐字）。
2. **§V.4 地域排除延伸到输出**："不得在适用地域之外使用、重制、修改、散布或展示 MiniMax H3 作品或其任何产出"（解读见 https://minimax-h3ai.video/zh-hant/blog/minimax-h3-open-weights 2026-08-11）。含义：排除地域里**连非商用本地推理也不在授权范围**，且"在新加坡合法生成、投放到柏林"同样越界——主张的"非商用免费 + 排除地域"写法容易让人误以为排除地域仍可非商用。
3. Exhibit A（AUP）另有机器生成内容披露、选举/未成年人/军事等禁止用途（The Batch 中文 2026-08-19 — http://mp.weixin.qq.com/s?__biz=MzIxNzI0ODE4Nw==&mid=2247498768… ）。

---

### V3. 12GB RTX 4070 可跑（配置 / 耗时 / 内存门槛） — ⚠️ 部分

| 子项 | 判定 | 证据与数字 |
|---|---|---|
| 12GB 可跑（4070 + 32GB RAM，Windows 11，ComfyUI 0.33.1） | ✅ | Zenn 实测 2026-08-19 — https://zenn.dev/nekod/articles/c557520d347256 （"RTX 4070 (VRAM 12GB) / RAM 32GB / Windows 11 / ComfyUI 0.33.1 / 公式最小構成 int8 pruned 21GB + nvfp4 テキストエンコーダ 15.7GB 他・計 42.5GB"；"Blackwell でなくても動く（RTX 4070 で確認）"） |
| Comfy-Org 剪枝 int8 FL2VA ~21GB | ✅ | 12GB 部署指南 2026-08-11 — https://github.com/shiqikuangsan31/MiniMax-H3-12GB-ComfyUI-Guide/blob/main/README.md ：`minimax_h3_fl2va_pruned_int8_convrot.safetensors` = **20.97GB**；minimaxh3.app 2026-09-06 表："pruned int8（21 GB 文件）" |
| Qwen3-VL-32B nvfp4 文本编码器 15.7GB，需卸载到系统内存 | ✅ | Zenn 2026-08-19（15.7GB）；minimaxh3.app 表为 **14.6GB（GiB）**——14.6 GiB × 1.0737 ≈ 15.7 GB，同一文件两种单位；文件名 `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`（官方文档 2026-08-26） |
| video VAE fp16 + audio VAE | ✅ | minimax3.com 2026-08-05 — https://minimax3.com/blog/minimax-h3-open-weights ：`minimax_h3_video_vae_fp16`（4.9GB）；`minimax_h3_audio_vae_fp32`（0.6GB）——注意 audio VAE 是 **fp32**（主张未写精度） |
| 864×480 / 5s / 20 步 ≈ 6–10 分钟 | ⚠️ | Zenn（4070/32GB，warm，124 帧/20 步/res_multistep/simple）：**5 分 12 秒**（11–16 s/it），608×352 冷启 2 分 53 秒；社区汇总（3060+32GB）"6–10 分钟" — https://minimaxh3.app/zh/posts/minimax-h3-vram-requirements （2026-09-06）；OrcaRouter 2026-08-04 转述 3060+32GB "<9 分钟" — https://www.orcarouter.ai/zh-CN/blog/how-to-use-minimax-h3 。→ 4070 实测低于"6–10 分钟"下沿，区间应写作 **约 5–10 分钟**（取决于卡和内存） |
| 1280×736 / 5s ≈ 7–17 分钟（Turbo LoRA + EasyCache） | ⚠️ | 12GB 指南（12GB 卡实测 2026-08-11）：20 步官方无加速 = **1006 s（16.8 分钟）**；Turbo 4 步 + EasyCache = **420 s（7 分钟）**；Turbo 8 步未完成 ≥650 s；8 步无 LoRA ≥844 s 未完成。→ 区间本身对，但 **17 分钟那次不是 Turbo+EasyCache**（是 20 步无加速）；"Turbo LoRA + EasyCache"对应约 7 分钟 |
| 系统内存门槛社区说 32GB；16GB 退化到 20–29 分钟 | ✅（但有离散报数） | minimaxh3.app 2026-09-06："只有 16 GB 内存时 20–29 分钟"、"同一张卡换 32 GB 内存，耗时从 25 分钟降到 6–10 分钟"；另有 2026-09-15 汇总称同卡 32GB <9 分钟 vs 16GB **51 分钟** — https://minimax-h3ai.video/minimax-h3-vram ；SGLang cookbook（consumer GPU tuning，2026-08-21）实测 12GB VRAM + 32GB host：864×480/124f/20 NFE 去噪 16.8–18.7 s/it，整请求 318.9–356.4 s — https://docs.sglang.io/cookbook/diffusion/MiniMax/MiniMax-H3.md 。→ "32GB 建议、16GB 显著退化"方向正确；"20–29 分钟"只是某一家汇总口径，别当定值 |

可补的实操要点（证据同上）：
- 12GB 下社区加速里只有"最少步数（Turbo 4 步）+ 缓存跳步（EasyCache）"有效；SageAttention 在 12GB offload 场景反而慢 2.5–3 倍（12GB 指南 2026-08-11）。
- Comfy-Org 同仓提供官方 Turbo LoRA：`minimax_h3_fl2v_turbo_8step_v1.0`（FL2VA，20→8 步）与 `minimax_h3_ref2v_turbo_4step_v0.1`（Ref2VA，20→4 步）— minimaxh3.app 2026-09-02。
- 4070 为 Ada（非 Blackwell），nvfp4 文本编码器走模拟路径仍可用（Zenn 2026-08-19 已证实）。

---

### V4. Comfy-Org HF 仓库存在；ComfyUI 0.30+ 原生支持 — ✅ 证实

| 子项 | 证据（URL + 页面日期） |
|---|---|
| `Comfy-Org/MiniMax-H3` 存在 | 官方文档直链（2026-08-26 审阅）— https://platform.minimax.io/docs/guides/local-deploy-h3 、中文 — https://platform.minimax.cn/docs/guides/local-deploy-h3 ；仓库 revision `4cc1d817…`；另有社区 GGUF 镜像（Abiray/MiniMax-H3-GGUF、realrebelai/MiniMax-H3_GGUFs，2026-08-03/05） |
| ComfyUI 0.30+ 原生 | 官方文档表："ComfyUI 支持：ComfyUI `0.30.0` 及以上版本原生提供 T2V、I2V 和 R2V 模板"（同上）；minimaxh3.app 2026-09-02 复核同口径；ComfyUI 需放置的文件：`minimax_h3_fl2va_pruned_int8_convrot.safetensors` / `minimax_h3_ref2va_pruned_int8_convrot.safetensors` / `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` / video VAE / audio VAE |

注：官方文档 2026-11-17 版本补充"R2V 使用独立的可选 4-step Turbo LoRA；不要在未记录的情况下将 FL2VA 替换为 Ref2VA，或启用会改变质量的 Turbo LoRA"。

---

### V5. 替代方案（Wan 2.2 / HunyuanVideo 1.5 / Wan 2.5+ 闭源） — ✅ 证实（两条补注）

| 子项 | 判定 | 证据（URL + 页面日期） |
|---|---|---|
| Wan 2.2 TI2V-5B，Apache 2.0，2025-07 | ✅（2025-07-28） | Wan2.2 模型卡转载："Jul 28, 2025: released the inference code and model weights of Wan2.2"；`license: apache-2.0` — https://huggingface.co/buckets/RobinsAIWorld/Wan2.2-TI2V-5B-bucket/tree/README.md ；InvokeAI 文档 2026-11-01 — https://invoke.ai/users-guide/video-generation/wan-22/ （T2V-A14B / I2V-A14B / TI2V-5B 与 Lightning LoRA 均 Apache 2.0） |
| 4070 12GB：576×1024 / 81 帧 / 6 步 Turbo ≈ 56–86 秒 | ✅ | 腾讯云开发者社区 2026-11-26（RTX 4070 SUPER 12G，fp8_e4m3fn，Wan2.2-TI2V-5B + Turbo 蒸馏，euler/simple、6 步、cfg 1.0）：576×1024/81 帧 **56–86 秒**（峰值显存 8.4–9.0G）；未蒸馏 25 步 704×1280/121 帧 1542 秒；冷启首条 130 秒 — https://cloud.tencent.com.cn/developer/article/2794069 |
| HunyuanVideo 1.5：8.3B，官方 14GB 最低（offload） | ✅ | 官方 README（GitHub main 2025-11-19；HF 2025-12-24）— https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5/blob/main/README_CN.md ："最低 GPU 显存：14 GB（启用模型卸载时）"；发布日 2025-11-21（CGWORLD 2025-11-30 — https://cgworld.jp/flashnews/01-202512-HunyuanVideo15.html ；智东西 2025-11-21 称 720p 峰值显存 13.6GB — https://zhidx.com/p/516667.html） |
| Wan 2.5 / 2.7 / 3.0 不开源 | ✅ | reAPI 2026-11-04 — https://reapi.ai/zh/resources/wan-video-versions-compared （2.5/2.6/2.7 无公开权重仓库；3.0 API-only）；framesurfer 2026-09-23 — http://framesurfer.com/blogs/wan-ai-video-generator ；nemo 2026-10-27 — https://www.nemovideo.com/blog/ai-video-models/wan-3-0-open-source ；Wan 3.0 API 上线 2026-08-06/08-24（seedance25api 2026-09-10 — https://seedance25api.com/blog/seedance-vs-wan-3 ） |

补注（主张未提，对选型有影响）：
1. **HunyuanVideo 1.5 不是 Apache**：采用 TENCENT HUNYUAN COMMUNITY LICENSE，原则上可商用，但 EU/UK/KR 不适用（CGWORLD 2025-11-30）。
2. Wan 开源线止于 2.2（截至 2026-11 复核）；2026 年仍在更新的 Apache-2.0 件只有 **Wan-Dancer-14B** 与 **Wan2.2-Animate-2**（2026-07，2.2 衍生，非通用 T2V；framesurfer 2026-09-23、seedance25api 2026-09-10）。注意个别聚合站（如 oneinfer.ai 2026-08-26）写"Wan 2.7 开放权重"是错的。
3. Wan 2.2 官方口径 720P（1280×704/121f）要 24GB 卡（Wan README / WorldFoundry 2026-07-08）；12GB 跑 576p/81f 属社区量化（fp8/Turbo）路径。

---

## 二、音乐类逐条详核

### M1. MiniMax Music 3：发布 / 架构 / 仓库体积 — ✅ 证实

| 子项 | 判定 | 证据（URL + 页面日期） |
|---|---|---|
| HF `MiniMaxAI/MiniMax-Music3`、GitHub `MiniMax-AI/MiniMax-Music3` | ✅ | 官方 research blog 2026-08-12（美西）/08-13（北京）— https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model ；HF 模型卡 revision `fbdf52f` — https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/README.md ；GitHub — https://github.com/Minimax-AI/MiniMax-Music3/blob/main/README.md |
| 2026-08-13 发布、开放权重 | ✅（附带日期细节） | GIGAZINE 2026-08-14（日本时间，文中引官方 8/13 推文）— https://gigazine.net/gsc_news/en/20260814-minimax-music3 ；OrcaRouter 2026-08-12："open-weights release … landed on Hugging Face on 2026-08-13"（并区分 2026-07-16 的托管 API `music-3.0`）— https://www.orcarouter.ai/blog/minimax-music3-open-weights ；HF 仓库 createdAt = 2026-08-07T12:23:29Z（GitHub 镜像取证 2026-10-26 — https://github.com/wsxiaoys/omsi/blob/master/sources/huggingface.co/minimax-music-3-model-card/2026-10-26.md ）；GitHub 仓库 created 2026-08-11（QuRiosity 摘录 2026-08-15） |
| ~11B = 8B + 0.6B + 2.4B + 123M | ✅（合计 11.123B） | 官方 README："8B Global LLM（initialized from Qwen3-8B）+ 0.6B Local LLM + Flow Matching (2.4B) + Flow-VAE Decoder (123M)" — https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/README.md ；官方 blog 2026-08-12（同口径）— https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model ；ComfyUI blog 2026-08-12 — https://blog.comfy.org/p/minimax-music-3-state-of-the-art |
| 上游 HF 仓库 ~57.4GB | ✅ | 官方自托管部署文档（2026-11-12/12-10 复核页）："The model repository currently reports approximately 57.4 GB of files" — https://platform.minimax.io/docs/guides/local-deploy-music-3 ；日文整理 2026-08-19 同数 — https://www.oflight.co.jp/en/columns/minimax-music3-requirements-local-2026 |

注：别名写作 "MiniMax Music 3"（官方）/ "MiniMax-Music3"（许可与仓库名）/ "Music 3.0"（API 模型名 `music-3.0`，2026-07-16 先上线托管 API，2026-08-13 才放权重）。

---

### M2. 许可 = MiniMax-Music3 Community License — ✅ 证实（且无 H3 式地域排除）

| 子项 | 判定 | 证据（URL + 页面日期） |
|---|---|---|
| 可商用 | ✅ | 许可逐字（镜像 commit）— https://huggingface.co/mlx-community/MiniMax-Music3-4bit/commit/5f0d9e767f9f8c7d37bb02c9e227c513de939d2f （2026-08-15）："Permission is hereby granted, free of charge … to use, copy, modify, merge, publish, distribute, sublicense"；允许清单整理 — https://orcarouter.ai/blog/minimax-music3-open-weights （2026-08-12） |
| 商用 UI 必须展示 "MiniMax-Music3" | ✅ | 同上 §3.1："You shall prominently display 'MiniMax-Music3' on the user interface of commercial product or service that uses the Software"；AEmotionStudio 镜像 2026-09-06 — https://huggingface.co/AEmotionStudio/minimax-music-3-models ；Licenseware 规则库 2026-11-04 — https://wiki.licenseware.io/catalog/rules/minimax-minimax-music-3-requires-authorisation-above-20-million-us-dollars-of-aggregate-revenue/ |
| 年收入 >$20M 需书面授权 | ✅ | 同上 §3.2："if the aggregate yearly revenue generated from such products and services provided by you and/or any of your affiliates exceeds 20 million US dollars … prior written authorization from MiniMax (api@minimax.io)" |
| （核对项）无地域排除 | ✅（与 H3 不同） | 许可文本（同上）只列 Copyright + AUP + 商用条款，**未见** Excluded Territory 定义；对比 H3 许可 §I.5。若在 US/EU/UK/KR，Music3 权重按文本无地域限制（与 H3 不同口径，值得在选型时分开记录） |

注：许可另要求：提供第三方托管生成服务须部署滥用防护/举报/处置机制；AUP 含机器生成内容披露（OrcaRouter 2026-08-12；Licenseware 2026-11-04）。

---

### M3. 部署路径 / 显存 / Comfy-Org INT8 套件 — ⚠️ 部分（2 处需更正）

| 子项 | 判定 | 证据与数字 |
|---|---|---|
| 官方只有 SGLang-Omni 参考部署（1×H200 / 双卡，明言非消费级指南） | ✅ | 官方文档（审阅日 2026-08-26）— https://platform.minimax.io/docs/guides/local-deploy-music-3 ："this is a self-hosted server deployment, not a consumer-device local-running guide"；硬件基线表：1 × NVIDIA H200（AR 与声学阶段共置，5 段 ≤30s 参考）；2 × NVIDIA GPU 为"Placement supported; capacity not validated"；框架 `sglang-omni==0.1.3`（PyTorch 2.11.0 / SGLang 0.5.16 / CUDA 13 运行时） |
| diffusers 全量 ~23GB、group-offload 可 8GB | ✅ | diffusers 文档 — https://github.com/huggingface/diffusers/blob/086bf9578c0f4acbc66e48cd1e7cc26befd9e10f/docs/source/en/api/pipelines/minimax_music3.md （2026-10-05）："The full pipeline needs ~23 GB of VRAM in bfloat16. With automatic CPU offloading a generation runs in ~22 GB of free VRAM, and additionally group-offloading the language model fits in 8 GB."；模型卡同口径 — https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/1b525cc…/README.md |
| ComfyUI v0.33.1+ 原生 | ⚠️ | 实际：Comfy-Org 2026-08-13 合并原生支持并**同日打 tag v0.33.0**（模板同发）；官方微博/公告："请更新 ComfyUI 到 0.33.0 以上" — https://m.weibo.cn/status/5331936831872812 ；https://www.instasd.com/post/minimax-music-3-comfyui-guide ；v0.33.1 是修复"非 dynamic VRAM 下不工作"（PR 15588）— https://github.com/slavasexton/comfyui-agent-kit/blob/0d25905…/KNOWN_ISSUES.md 。→ 最低 **0.33.0**，推荐 0.33.1+ |
| Comfy-Org 重打包 INT8 套件约 15.5–16GB | ❌ | 三个 INT8 文件的真实体积（ComfyUI 官方模板内注 — https://raw.githubusercontent.com/Comfy-Org/workflow_templates/main/templates/audio_minimax_music_3.json ；ComfyUI Wiki 2026-08-13 — https://comfyui-wiki.com/en/news/2026-08-13-minimax-music3 ）：DiT int8 **2.33GB** + text encoder pruned int8 **8.57GB** + DAV VAE **206.7MB** ≈ **11.1GB**（HF 十进制报法 2.5 + 9.2 + 0.2 ≈ **11.9GB**）。15.5–16GB 的来源最可能是：16GB 卡实测**峰值 VRAM 15.4–15.5GB**（fp16 DiT + int8 TE，见 https://vram16.ullu-egg.com/en/models/minimax-music3/ 2026-11-18）或 pruned bf16 文本编码器加载后 **15.9GB**；整个 Comfy-Org 仓库才是 61.8GB（10 个文件，掘金 2026-08-15） |
| DiT int8 2.33GB / text encoder pruned int8 8.57GB / VAE 217MB | ✅ | Comfy 模板：2.33GB / 8.57GB / 206.7MB；ComfyUI Wiki：2.5GB / 9.2GB / 217MB（十进制与 GiB 之差，同一文件） |
| 12GB 卡 ~10–11GB 峰值（4070 Ti 实测 120s 生成） | ✅ | airadio PyPI 0.2.0（2026-08-21）— https://pypi.org/project/airadio/0.2.0/ ："Tested on NVIDIA GeForce RTX 4070 Ti (12 GB VRAM) … INT8-quantized MiniMax Music 3 weights (~11 GB on disk; ~10–11 GB VRAM during a 120s generation)" |
| 主机内存建议 ≥32GB | ✅ | deAPI-ai 镜像模型卡（2026-09-22）— https://huggingface.co/deAPI-ai/minimax-music3-11b-int8 ："generation peaks around 8–10 GiB VRAM for songs up to 3 minutes, and the host needs ≥ 32 GB of system RAM" |

补充实测（供 12GB 判断）：
- 16GB 卡（RTX 5080）实测：fp16 DiT + int8 TE 峰值 15.4–15.5GB；int8 DiT + int8 TE 峰值 14.0–14.4GB；约 3 分钟歌 ~3 分 20 秒 —— https://vram16.ullu-egg.com/en/models/minimax-music3/ （2026-11-18）。→ 12GB 卡走 int8 DiT + int8 TE + tiled decode 可行但余量小。
- 小显存分档（RTX 5070 Ti 16GB 用 `--reserve-vram` 模拟，60 秒歌）：11GB 可用 ≈66 秒、8GB ≈3 分钟、6.5GB ≈4 分钟 — https://github.com/wwzhifeng/ComfyUI-Music3-Presets （2026-08-15）。

---

### M4. 替代（ACE-Step 1.5 / XL / YuE2 / Stable Audio 3） — ⚠️ 部分

| 子项 | 判定 | 证据与数字 |
|---|---|---|
| ACE-Step 1.5：2B turbo、MIT、<8GB VRAM、10s–10min、ComfyUI 原生 | ✅ | 官方 Space 模型卡（2026-02-17）— https://huggingface.co/spaces/ACE-Step/Ace-Step-v1.5/blob/0bd5b081…/README.md ："Optimized for local deployment (<4GB VRAM)"、"Supports 10 seconds to 10 minutes (600s)"、"This project is licensed under MIT"；发布日期 2026-02-03（GIGAZINE 2026-02-04 — https://gigazine.net/news/20260204-ace-step-music-generation/ ）；ComfyUI 原生（同日，Comfy 官方） |
| RTX 4070 12GB：2 分钟歌 ~30 秒 | ✅ | 週刊 ASCII 2026-02-20 — https://weekly.ascii.jp/elem/000/004/374/4374045/ ："筆者のRTX 4070（12GB）環境では、2分の楽曲が約30秒で生成された"；官方口径 A100 <2 秒 / RTX 3090 <10 秒 |
| ACE-Step 1.5 XL 4B 需 ≥12GB offload + INT8 | ✅（官方另标注 12GB 为边缘） | XL 模型卡 — https://huggingface.co/ACE-Step/acestep-v15-xl-base ："≥12 GB: With CPU offload + INT8 quantization / ≥16 GB: With CPU offload / ≥20 GB: Without offload / ≥24 GB: Full quality (XL + 4B LM)"；官方 GPU 兼容表 — https://raw.githubusercontent.com/ace-step/ACE-Step-1.5/main/docs/zh/GPU_COMPATIBILITY.md ：8-12GB 档 XL=❌；12-16GB 档 ⚠️"需卸载 + 量化，可激进卸载运行"；XL 权重 ~9GB（2B ~4.7GB） |
| YuE2-3B 为 CC BY-NC（不可免费商用） | ⚠️ | 权重确为 `cc-by-nc-4.0`（HF API — https://huggingface.co/api/models/m-a-p/YuE2-3B ；lastModified 2026-10-06）；但 **MODEL_LICENSE（2026-09-16 更新）** 写明："Individual creators and output monetization … grant personal users, content creators and musicians acting in an individual capacity permission to use the model weights free of charge to generate outputs, and to publish, distribute, sell, license or otherwise monetize those outputs … waive the NonCommercial restriction" — https://raw.githubusercontent.com/multimodal-art-projection/YuE/main/MODEL_LICENSE 。→ 个人可免费商用产出；**企业/机构**才需向 M·A·P 谈商用授权（另见 https://yue2music.com/zh/license 2026-09-19）。且官方要求 24GB 卡（BF16 不量化） |
| Stable Audio 3 为纯器乐 | ✅ | Stability 官方 explainer 2026-12-01 — https://stability.ai/explainers/generate-loops-stems-samples-stable-audio ："Output is instrumental, since Stable Audio 3.0 is not designed for speech or voice generation."；发布 2026-05-20（ai-revolution 2026-11-10 — https://ai-revolution.co.jp/media/what-is-stable-audio-3/ ；arXiv 2605.17991 提交 2026-05-18）；开放权重 Small / Small-SFX / Medium（433M–1.4B），Large 2.7B API-only；Stability AI Community License（<$1M 营收商用，免费注册；>=$1M 另谈）且禁训练竞品（Stability 2026-11-19 — https://stability.ai/explainers/best-ai-music-generators-for-film-tv-ad-production ） |

---

### M5. 2026-08-20 起音乐 API 调整 — ✅ 证实

| 子项 | 证据（URL + 页面日期） |
|---|---|
| 付费音乐 API 不再对新用户开放 | 官方 API 文档 — https://platform.minimax.io/docs/api-reference/music-generation （2026-12-10 快照）："Starting August 20, 2026, the paid APIs (Music Generation and Lyrics Generation) will no longer be available to new users; existing paying users can continue to use the current API services."；中文 — https://platform.minimaxi.com/docs/api-reference/music-generation （2026-09-10）："自 2026 年 8 月 20 日起，付费接口（音乐生成、歌词生成）不再面向新用户提供服务，历史付费用户可继续使用现有 API 服务" |
| 免费音乐 API 下线 | 同上："The free music generation APIs (Music-3.0-free, Music-2.6-free, music-cover-free) will be discontinued."；模型列表页（2026-12-03）标注 music-3.0 / music-cover / music-3.0-free / music-2.6-free / music-cover-free 均为"已下线" — https://platform.minimaxi.com/docs/faq/models |

注：措辞上"付费音乐 API"实际是"音乐生成 + 歌词生成"两个接口；现有付费用户不受影响。

---

## 三、额外回答：截至 2026-12，有没有比上述更新的、12GB 可跑的开放权重视频/音乐模型？

### 视频（按"是否 12GB 能跑 + 开放权重 + 晚于 2026-08-03"筛）

| 模型 | 日期 | 许可 | 12GB 可跑性 | 来源 |
|---|---|---|---|---|
| **LTX-2.5**（Lightricks/LTX，22B DiT + Gemma 4 12B TE，音视频同步 + 原生多镜头 + 4K，开放权重 `Lightricks/LTX-2.5`） | 2026-08-11 | LTX-2.x Community（<$10M ARR 免费，之上商用授权；非 Apache） | ⚠️ 有争议：官方 FAQ 称"distilled + 量化 fp8 变体可低至 12GB VRAM 单卡"，但官方系统要求 32GB+ VRAM / 32GB RAM；INT8 transformer 21.5GB + INT8 TE 15.37GB = 38.7GB，12GB 只能靠极端 offload（社区实验级，非官方最低） | https://ltx.io/llm-info （2026-10 更新）；https://willitrunai.com/blog/ltx-2-5-vram-requirements （2026-10-28）；https://github.com/mainza-ai/milimovideo/blob/main/Milimo%20Video/research/model-landscape-2026-11.md （2026-11-17） |
| **Vidu S3**（生数科技，Avatar / Editing / Game，Pro MoE 132.8B/125.0B + Mini Dense 19.2B/12.8B，实时 1080p） | arXiv 2026-12-03；权重 2026-12-07（`GensPI/Vidu-S3`，代码 `shengshu-ai/Vidu-S3`） | CC BY 4.0（多方报道）/ 社区许可含排除地域（OrcaRouter 解读） | ❌ 非 12GB：官方 Studio 配置 8×GPU（每卡 ≥32GB 显存），离线 CLI 4×GPU；vLLM-Omni 配方 Mini INT8 单张 32GB 卡 | https://arxiv.org/abs/2612.05429 ；https://github.com/shengshu-ai/Vidu-S3 ；https://news.qiniu.com/articles/vidu-s3-8-gpu-1080p-real-time-digital-human-deploy （2026-12-08）；https://github.com/vllm-project/vllm-omni/commit/2ac2793 |
| **MiniMax H3 的 12GB 化衍生物（非新基座，但更晚且真正 8–12GB 可跑）**：H3-Tiny（14B OKD / 17B FewStep / 17B Pruned FL2VA，INT8 15.1–18.1GB）；FastH3 8-step V2（2026-09-15）、FastH3 Trim（2026-10-06，4.2× 更小，8GB 可跑）、FastH3 Omni（2026-10-21）；FreeVideo（2026-10-02 开源，H3 在 8GB VRAM + 16GB RAM 可跑，v0.5.0 2026-11-10 加 H3 Image）；h3-ncnn-vulkan（2026-12-01，Apache-2.0 Vulkan 运行时，RTX 3060 实测） | 2026-08 ~ 2026-12 | 随 H3 Community License（含地域限制）或各自开源许可 | ✅ 8–12GB 档可行（H3-Tiny 17B FewStep INT8 在 RTX 4060 Ti 8GB 实测出片；FreeVideo 8GB/16GB RAM） | https://minimax3.com/blog/minimax-h3-open-weights （H3-Tiny 表）；https://haoailab.com/FastVideo/news （2026-10-06/10-21）；https://github.com/flashml-org/freevideo ；https://github.com/nihui/h3-ncnn-vulkan （2026-12-01） |
| **Wan-Dancer-14B / Wan2.2-Animate-2**（阿里，2.2 衍生：舞蹈/角色动画，非通用 T2V） | 2026-07 | Apache 2.0 | 14B 需量化/offload（未达"12GB 原生可跑"） | https://framesurfer.com/blogs/wan-ai-video-generator （2026-09-23）；https://seedance25api.com/blog/seedance-vs-wan-3 （2026-09-10） |
| （参考）MiniMax-H3-Image：2026-12 基于 H3 去掉音频流的文生图/图像编辑模型（33B 同构 DiT） | 2026-12 | MiniMax-H3-Image Community License（>$1M 或对外托管须授权；排除 US/EU/UK/KR） | 图片非视频 | https://github.com/zhongkaifu/tensorsharp/blob/94e7ffdc…/docs/models/minimax-h3-image.md （2026-12-12） |

**视频结论**：截至 2026-12，**没有**一个"新的基座级开放权重视频模型"能像 Wan2.2-5B / H3 那样在 12GB 上实用地跑——LTX-2.5（2026-08-11）更晚但官方最低 32GB、12GB 属社区极端 offload；Vidu S3（2026-12-07）是 4–8 卡级。12GB 的现实选择仍是 Wan 2.2 TI2V-5B（Apache，最省心）与 H3 的社区蒸馏/运行时（H3-Tiny、FastH3、FreeVideo、h3-ncnn-vulkan，注意 H3 系许可的地域排除）。

### 音乐（晚于 2026-08-13 且 12GB 可跑）

| 模型 | 日期 | 许可 | 12GB 可跑性 | 来源 |
|---|---|---|---|---|
| **ACE Music v1 Flash**（ACE Music / TimeDomain；2B 循环 Transformer LM 基于 Qwen3.5-2B + 2B DiT + 音频解码器；最长 10 分钟、48 kHz 立体声、30 种语言、可纯音乐、可流式"边写边播"、ABC 记谱可编辑） | 2026-12-11（GitHub + HF 权重） | 代码 Apache-2.0；权重 `ACE Music v1 Flash Community License`（royalty-free、原则可商用；年营收 >$0.5M 须 30 天内书面通知并另签；以音乐生成为主营的服务不论营收须另签） | ✅ 最低 **8GB** 显存笔记本 GPU，约 13GB 磁盘；RTX 5090 首段 4.4 s、3 分 40 秒歌 55 s；支持 Apple Silicon / NVIDIA / AMD / Vulkan / CPU | https://www.ithome.com/1/040/982.htm （2026-12-12）；https://pc.watch.impress.co.jp/docs/news/2164501.html （2026-12-14）；https://hol.org/blog/ace-music-v1-flash ；https://i10x.ai/news/ace-music-v1-flash-open-source-local-music-model-license |
| **Magenta RealTime 3**（Google；2.3B 编码器-解码器，实时"全双工伴奏"——听你演奏并补 bass/drums/other 声部，非整歌生成；`google/magenta-realtime-3`） | HF 仓库 2026-12-07，公告 2026-12-08 | 权重 CC BY 4.0；代码 Apache 2.0 | ✅ 面向本机实时（Apple Silicon MLX 流式引擎；Python 包支持 Apple Silicon / NVIDIA）；2.3B + 8-bit 量化 | https://www.orcarouter.ai/zh-CN/blog/magenta-realtime-3-release （2026-12-08） |
| （同代补位）ACE-Step 1.5 XL 4B | 2026（XL 变体，早于 12 月） | MIT | ⚠️ ≥12GB 需 CPU offload + INT8（官方标 12GB 为边缘档） | https://huggingface.co/ACE-Step/acestep-v15-xl-base |
| （参考，晚于 8-13 但不适合 12GB）YuE2-3B | 2026-09（HF 2026-09-09 创建） | 权重 CC BY-NC 4.0 + 个人创作者豁免 | ❌ 官方 24GB | https://huggingface.co/api/models/m-a-p/YuE2-3B ；https://raw.githubusercontent.com/multimodal-art-projection/YuE/main/MODEL_LICENSE |
| （参考，早于 8-13）Stable Audio 3 | 2026-05-20 | Stability AI Community License（<$1M） | ✅ Medium 1.4B 在 12GB（实测 3060 12GB 峰值 ~5.3GB VRAM）；但**纯器乐/音效，无人声** | https://pypi.org/project/audio-studio-mcp/1.3.0/ ；https://raw.githubusercontent.com/Stability-AI/stable-audio-3/main/README.md |

**音乐结论**：截至 2026-12，**比 MiniMax Music 3 更新且 12GB 可跑**的开放权重音乐模型 = **ACE Music v1 Flash（2026-12-11，8GB 起，整歌带人声，权重社区许可有 $0.5M 营收门槛）**；另有 **Magenta RealTime 3（2026-12-07/08，CC BY 4.0）** 但定位是实时伴奏而非整歌生成。ACE-Step 1.5（2B，MIT）仍是"最宽松许可 + 最省显存"的老牌基线，XL 4B 在 12GB 上是边缘档。

---

## 四、复核过程留痕

- 检索面：中/英/日文；官方口径优先（minimax.io / platform.minimax.io / platform.minimaxi.com / docs.comfy.org / ComfyUI 模板 / GitHub 官方 README / Hugging Face 模型卡与 LICENSE 逐字镜像 / diffusers 文档 / SGLang cookbook / Stability 官方 explainer / ltx.io / arXiv）。
- 局限：
  1. 本环境 webfetch `huggingface.co` 原文返回 404（抓取 provider 失败），HF 原文均以搜索快照 + 第三方逐字转载 + 官方文档镜像交叉核对；许可条文在 ≥3 个独立镜像中逐字一致。
  2. 耗时为社区/个人实测（样本量小、设置各异），属"量级参考"而非受控基准；同一硬件不同设置可差 2–5 倍（尤其内存 16GB vs 32GB）。
  3. 日期：部分站点标注的是 UTC 或当地日期（如 MiniMax Music 3 在北京时间 2026-08-13、日本时间 2026-08-14 报道），本文按"官宣/权重公开日"口径统一。
