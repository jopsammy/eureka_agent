# B · 视频生成基座调研：MiniMax H3（Hailuo 3.0）身份核实与 12GB 4070 可行性

> 调研日期：2026-12-11（信息检索覆盖至 2026-12-03 官方文档页 / 2026-11 社区页；**未检索到 2026-12-05 之后的更新**）
> 目标硬件：Windows · RTX 4070 12GB（总 12282MiB，Ada SM 8.9，驱动 610.47 / CUDA 13.3 UMD）· 系统内存 28GB · D 盘剩余 ~177GB
> 检索次数：8 次 websearch（中/英文）+ 1 次官方文档 webfetch
> 置信度标注：`[官方]` = 厂商官方文档/模型卡证实；`[官方-二手]` = 官方页面经搜索摘要转述（未逐字读原页）；`[社区实测]` = 社区/个人实测；`[推断]` = 本笔记的推理；`[不确定]` = 未核实/存在冲突

---

## 0. 结论速览（TL;DR）

| 问题 | 结论 | 置信度 |
|---|---|---|
| MiniMax H3 是什么 | **MiniMax（海螺 Hailuo 的厂商）第 3 代全模态视频生成系统**，别名 **Hailuo 3.0**；2026-07-31 发布 API，2026-08-02/03 开放权重 | `[官方]`+`[官方-二手]` |
| 是否开放权重 | **是（open weights，非 OSI 开源）**：仅 H3-Base（FL2VA + Ref2VA）；H3-Context-IR 与 H3-Regenerate-2K **未开放、仅 API** | `[官方]` |
| 规模 | **33B dense 单流 Omni Transformer**（一次前向同时出视频 + 32kHz 立体声） | `[官方-二手]`（模型卡摘要） |
| 许可 | **MiniMax H3 Community License**（非 Apache/MIT）：非商用免费；年营收 <$20M 可商用；**排除地域 US/EU/UK/KR**（2026-08-26 审阅版）；不得用输出训练其它模型 | `[官方]`+`[官方-二手]` |
| 12GB 4070 能否本地跑 | **能跑（社区已多次实测）**，但需 pruned int8 + NVFP4 文本编码器 + 动态 offload；**系统内存 28GB 是临界瓶颈**（社区门槛 32GB，16GB 档实测退化到 20–29 分钟/5s） | `[社区实测]`+`[推断]` |
| 12GB 典型档位 | 舒适：**864×480 / 1024×576（0.4–0.6MP）· 5s · 6–10 分钟**；极限：1344×768（0.98MP）+ Turbo LoRA · 5s · **10–17 分钟** | `[社区实测]` |
| 官方最低显存 | **未公布**。官方文档只给 8×B200 数据中心参考拓扑，并明确「不是最低硬件声明」 | `[官方]` |
| 是否有音频分支 | **有且原生**（视频+32kHz 立体声同一前向；非可选后置 TTS） | `[官方]` |
| 功能支持 | T2V / I2V（首帧、尾帧、首尾帧）/ R2V（≤9 图 + ≤3 视频 + ≤3 音频）/ V2V（走 Ref2VA） | `[官方]` |
| 能否满足人类指定基座 | **可以达成（须接受 12GB 档位的耗时与质量折损）**，但建议同时备一个轻量替代基座做草稿迭代 | 综合判断 |

---

## 1. MiniMax H3 身份核实

### 1.1 命名族（先消歧）

| 名称 | 关系 | 来源 |
|---|---|---|
| **MiniMax H3** / `MiniMax-H3` | 官方模型名（HF repo `MiniMaxAI/MiniMax-H3`） | `[官方]` platform.minimax.io |
| **Hailuo 3.0 / 海螺 3** | 同模型品牌别名（海螺 AI = Hailuo = MiniMax 消费端品牌） | `[社区]` minimax3.com / HF 量化卡 README 称 "MiniMax H3 (Hailuo 3.0)" |
| **MiniMax-H3-Max** | API 侧另一规格（480P/768P，5–15s），**与本地开放权重无关** | `[官方]` platform.minimax.net.cn 视频生成页 |
| H3-Context-IR / H3-Regenerate-2K | 系统的另两个模块（多模态理解编排 / 2K 重构），**仅 API，不随开权重发布** | `[官方]` local-deploy-h3 |
| Wan / Kling / Seedance / LTX / Hunyuan | **无关的其它厂模型**（不要混淆） | — |

### 1.2 发布方与时间线

- **发布方**：MiniMax（上海稀宇科技；消费端产品 = 海螺 AI / Hailuo）。`[官方]`
- **2026-07-31**：官方博客发布 H3，宣布「计划近日开放权重」。`[官方]` minimax.io/blog/minimax-h3
- **2026-08-02 / 08-03**：权重上 Hugging Face（多数二手源写 8 月 2 日或 8 月 3 日，存在 1 日口径差；**以 HF 仓库 commit 日期为准**）。`[官方-二手]`
- **2026-08-26**：官方 local-deploy 文档审阅版（许可排除地域条款据此版）。`[官方]`
- **2026-08 起**：ComfyUI `0.30.0+` 原生节点与 3 套模板（T2V / I2V / R2V）；Comfy-Org 同日发剪枝量化权重。`[官方]`
- **2026-09 起**：Turbo LoRA（lightx2v / Larryvrh 蒸馏）、Sage Attention、BlockSparseAttention（VSA）等社区加速陆续落地。`[社区实测]`

### 1.3 是否开放权重 / 仓库地址

**是 open weights（开放权重），不是 OSI 开源**——二手源与官方措辞一致强调：可下载、可本地跑，但许可带条件。

| 载体 | 地址 | 内容 |
|---|---|---|
| Hugging Face（官方首发） | `https://huggingface.co/MiniMaxAI/MiniMax-H3` | 原版 checkpoint（`FL2VA/`、`Ref2VA/`）+ diffusers 格式并置；固定 revision `42ed227ee7df40d41602854ae760620d6eb651fe` |
| ModelScope（国内镜像） | `https://modelscope.cn/models/MiniMax/MiniMax-H3`（镜像 id `MiniMax/MiniMax-H3`） | 权重同版；CDN 国内优化（官方文档注明：revision 与 HF 固定 commit 的一致性**未文档化**） |
| GitHub | `https://github.com/MiniMax-AI/MiniMax-H3` | 推理代码 / 文档 / prompt 指南 |
| Comfy-Org（剪枝量化，ComfyUI 用） | `https://huggingface.co/Comfy-Org/MiniMax-H3` | `minimax_h3_{fl2va,ref2va}_pruned_int8_convrot.safetensors`、`qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`、video/audio VAE |
| 社区 GGUF / 量化 | HF 社区（如 `Abiray/Minimax-H3-nvfp4-INT4-INT8-Convrot`、`shiqikuangsan31/MiniMax-H3-12GB-ComfyUI-Guide`、`wildminder/awesome-minimax-H3`） | Q2–Q5 GGUF、INT4 剪枝、12GB 部署指南 |

### 1.4 权重规模 / 文件大小

| 形态 | 规模 | 来源 |
|---|---|---|
| 参数 | **33B（dense 单流）**；ComfyUI 剪枝后 ~20.11B（约 40% AdaLN modulation 参数可换成查找表） | `[官方-二手]` 模型卡 / `[社区]` ComfyUI 公告 |
| 全精度仓库 | ~**498 GB**（HF 仓库整体，含 FL2VA+Ref2VA+diffusers 双份） | `[社区]` minimax3.com |
| 官方混合 BF16/FP32 单 checkpoint | 上游 cookbook 报 **~108 GB 权重** | `[官方]` local-deploy-h3 |
| Comfy-Org 剪枝 int8 全套（默认 ComfyUI 路径） | 磁盘 **~42.5 GB**（其中 FL2VA int8 convrot 扩散模型 ~21 GB、文本编码器 nvfp4 15.69 GB、video VAE fp16、audio VAE fp32） | `[社区实测]` awesome-minimax-H3 / 12GB 指南 |
| 文本编码器 | **Qwen3-VL 32B**（nvfp4 AWQ 版 15.69 GB；int8 版 ~26.4 GB） | `[官方]` 文件名 / `[社区]` |
| 全精度推理总占用 | **123.6 GB**（剪枝+int8+offload 压到 42.5 GB） | `[社区]` ComfyUI 公告转述 |
| 组件结构 | `processor/ tokenizer/ text_encoder/ transformer/ visual_vae/ audio_vae/`（每个 checkpoint 自包含） | `[官方]` |

### 1.5 许可证（商用判断要点）

**MiniMax H3 Community License Agreement**（`LICENSE` 在 HF 仓库根）：

- 非商用：免费（个人/研究）。`[官方-二手]`
- 商用：**年营收 < 2000 万美元**的实体可商用；≥ 2000 万美元需事先授权/商业协议。`[官方-二手]`
- **排除地域（Excluded Territories，2026-08-26 审阅版）：美国、欧盟、英国、韩国**——这些地域内的主体需另行取得许可。`[官方]` local-deploy-h3
- 不可用 H3 输出训练其它模型（llm-stats 摘要）。`[社区-二手]`
- 修改 / 微调允许；须署名；有用途限制。`[官方-二手]`
- **对中国大陆主体**：不在排除地域内 → 本地下载/推理合规面主要是营收门槛与用途条款；**商用/对外提供服务前必须让人类读 `LICENSE` 原文**（本笔记不构成法律意见）。`[推断]`

---

## 2. 本地推理方案（官方 + 社区）

### 2.1 官方给出的两条路径（`[官方]` local-deploy-h3）

| 路径 | 适用 | 权重 | 边界 |
|---|---|---|---|
| **ComfyUI 本地工作流**（推荐给本机） | 交互创作、提示词迭代、关键帧/参考 | Comfy-Org 剪枝量化（含 INT8/NVFP4 组件） | **与官方 BF16/FP32 数值基线不同**（质量/显存/可复现性可能不同，不可混比耗时） |
| **SGLang 自托管 API**（预览态） | 可复现服务器部署、应用集成 | 官方混合 BF16/FP32 | 官方参考拓扑 = **1 节点 8×B200**（Ulysses 8）；SGLang v0.5.17+；上游 cookbook 报 8×B300 单次 1344×768/124 帧/50 步 19.04s、每卡峰值 **83.6 GB**（BF16）/ 51.9 GB（FP8）；4×H200 峰值 94 GB/卡，4×H100 峰值 50–66 GB/卡。**均为数据中心多卡，非消费级** |

> 官方明确：**「8×B200 拓扑是参考配置，不是最低硬件声明」**；当前模型卡只演示 4 卡 SGLang 命令，且**未公布 GPU 型号 / 峰值显存 / 主机内存 / 时延**。→ **不存在官方最低显存数字**。
> 官方另指出：vLLM / diffusers 亦被列为首发支持的框架（`[官方-二手]` 智东西 / awesome 列表）；SGLang 上游 issue #34227（2026-08-26 审阅）报 `--use-fsdp-inference true` 可能静默产出损坏音视频 → 避开 FSDP。
> 官方承认 **首版仅提供 full attention 推理，原生 sparse attention 未随首发发布**（计划后续）。`[官方-二手]`

### 2.2 12GB 档实际可用的社区组合（`[社区实测]`，多为 2026-08 ~ 10）

| 档位 | 组成 | 说明 |
|---|---|---|
| 扩散模型 | `minimax_h3_fl2va_pruned_int8_convrot.safetensors`（~21 GB）或 **GGUF Q3_K（8.8 GB）/ Q4_K_M（11.4 GB）** | 12GB 首选 pruned int8 + offload；GGUF 更小但质量折损 |
| 文本编码器 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`（15.69 GB，**卸载到系统内存**） | **必须 safetensors**；NVFP4 在 40 系（Ada）**无原生加速**（仅 Blackwell SM10.0 原生）——但可作小体积存储用 |
| VAE | `minimax_h3_video_vae_fp16.safetensors` + `minimax_h3_audio_vae_fp32.safetensors` | 视频 VAE 解码是峰值杀手（社区：81 帧 576×1024 一次解码吃满 11.8GB）；可 `--cpu-vae`/tiled |
| 加速 | **Turbo LoRA**（FL2V 8 步 / Ref2V 4 步，官方模板可选；社区 Larryvrh v4 step600 / lightx2v 4 步）+ **EasyCache**（内置） | 官方示例 FL2VA 默认 20 步 |
| 注意力 | BlockSparseAttention（VSA 后端，ComfyUI 官方模板在调度 20% 处开启，keep_percent 10）；SageAttention（12GB offload 下**实测可能反而慢 2.5–3 倍**——4090/3060 报告分歧） | `[社区实测]` 分歧 |
| ComfyUI 启动 | `--lowvram`（或 `--medvram`）、`--reserve-vram`、`--disable-pinned-memory`、`--disable-smart-memory`、`--cache-none`（**逐个加，勿叠**） | `[社区实测]` |
| 其他 | `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`；sol-attn（无损，MD5 一致验证）；FFN 分块/BlockSwap 卸载 | `[社区实测]` |

### 2.3 显存估算（拆项，`[推断]` + 社区数字校准）

```
FL2VA 扩散模型 33B dense
  BF16 权重            ≈ 66 GB
  剪枝 40% → 20.11B    ≈ 40 GB (bf16) / ≈ 20–21 GB (int8 convrot)
  GGUF 量化             Q8≈21 / Q5≈13 / Q4≈11.4 / Q3≈8.8 GB
文本编码器 Qwen3-VL 32B
  BF16 ≈ 64 GB → nvfp4 AWQ 15.69 GB / int8 26.4 GB
VAE  video fp16（~几 GB，解码峰值大）+ audio fp32
  → 全精度合计 ≈ 123.6 GB（ComfyUI 公告口径）
  → Comfy-Org 剪枝 int8 全套磁盘 ≈ 42.5 GB
12GB 卡：
  常驻 ≈ 6–10.6 GB（社区实测峰值 10.6 GiB @576×832 / 11 GiB 上下 @1344×768）
  剩余权重（~19–21 GB）逐步 offload 到系统内存/NVMe，每步搬运
  ⇒ 峰值显存不是唯一变量：**系统内存容量 + NVMe 带宽 = 决定"几分钟"还是"几小时"**
```

> 社区实测：3060 12GB 显存只用到 4.7–4.8 GB，但 16 GB 内存导致**每步从 NVMe 重读 21 GB 权重**（25 min）；同卡换 32 GB 内存 → 6–10 min。`[社区实测]`

### 2.4 12GB 4070 上的分辨率 / 时长 / 耗时（社区实测汇总）

**输出规格（模型硬约束）**：短边固定 768 像素并可下采样（社区用 0.4–0.6MP 画布），宽高对齐 32 的倍数；**原生 16:9 画布 = 1344×768（0.98MP）**；**禁止 1.0MP 档（1376×768 超 768×1344 面积上限）**；时长对齐 **17k+5 帧网格 @24fps**（5s→124 帧，10s→243 帧）；**4–15 秒**；音频 32kHz 立体声。`[官方]`

| 配置 | 分辨率 | 时长 | 步数 | 耗时 | 来源/置信 |
|---|---|---|---|---|---|
| 社区 12GB 基线 | 864×480（0.4MP） | 124 帧 ≈5.17s | 20 | **<9 分钟**（3060 12GB + 32GB RAM + NVMe） | `[社区实测]` |
| 12GB 推荐 | 0.4–0.6MP | 5s | 8（Turbo）+ Sage/EasyCache | **3–6 分钟**（4070 12GB + 64GB RAM） | `[社区实测]` |
| 12GB 草稿 | 0.2–0.4MP | 5s | — | 10–50 分钟（<12GB 档，极低配） | `[社区实测]` |
| 12GB 质量 | 1280×736（0.94MP） | 5s | 20（无加速） | **1006 s ≈16.8 分钟** | `[社区实测]` shiqikuangsan 2026-08-11 |
| 12GB 质量+加速 | 1280×736 | 5s | Turbo 4 步 + EasyCache | **420 s = 7 分钟**（该文最快实测） | `[社区实测]` 同上 |
| 12GB 极限 | 1344×768 | 124 帧 | Turbo 4 步 | ≈9 分钟（3060 12GB）；原生 20 步 ≈36 分钟 | `[社区实测]` minimaxh3.app |
| 4070 12GB 基准 | 576×832 | 124 帧 | 4（LightX2V） | 基准网格（峰值 ~10.6 GiB，加速 3.44×） | `[社区实测]` sepiablue-ai 基准 |
| 12GB 长片 | 0.4MP | 10s（243 帧） | — | 约为 5s 的 2 倍以上（帧数是最大乘数） | `[推断]` |
| 对照：5090 32GB | 1344×768 | 56 帧 | — | 48 s（4 步 16 s） | `[社区实测]` |

**12GB 上的现实上限判断（`[推断]`）**：
- **时长**：5 s 是舒适区；10 s 可试（需 Turbo + 降分辨率）；15 s 在 12GB 上属实验级（社区无稳定报告）。
- **分辨率**：**864×480（0.4MP）为稳定档**；**1024×576（0.6MP）为日常档**；**1344×768（0.98MP）必须 Turbo LoRA + offload，~7–17 min/5s**。
- 4070 相对 3060 优势：实测数据多来自 3060 12GB；4070（Ada，SM 8.9）算力约为 3060 的 2 倍、无 NVFP4 原生加速（NVFP4 是 Blackwell-only；40 系可跑 FP8 e4m3）。

### 2.5 功能支持矩阵（`[官方]`）

| 能力 | 承载 | 12GB 备注 |
|---|---|---|
| 文生视频 | FL2VA，`task: t2va` | ✅ |
| 首帧 / 尾帧 / 首尾帧 | FL2VA，`task: fl2va`（1–2 张 `role: keyframe`） | ✅ |
| 参考生成（R2V） | **Ref2VA 独立 checkpoint**（≤9 图、≤3 视频 2–15s、≤3 音频；混合 ≤12 文件），标签 `<Picture 1>/<Video 1>/<Audio 1>` | 需另下 `minimax_h3_ref2va_pruned_int8_convrot`（再 +~21 GB 盘）；两模型**不可互换** |
| 视频到视频（Motion Transfer） | Ref2VA 的参考输入形态（非独立 task 值） | 同上 |
| **原生音频** | **与视频同一前向生成**，32kHz 立体声，24fps | **无法关闭**（本地 H3-Base 是音视频联合；API 侧有 `generate_audio` 开关）→ 音频分支不需要另接 TTS |
| 多镜头 / 对白 / 11 语言 | 官方声称稳定支持 11 种对白语言 | — |
| 任意帧锚点 / 局部重绘 / 扩展 | ComfyUI 高级工作流：`MiniMaxH3AddGuide`、prompt embedding、latent noise mask | 显存更紧，12GB 上未验证 `[不确定]` |
| 2K 输出 | **仅 H3-Regenerate-2K（API）**；本地 H3-Base 上限 768 短边 | ❌ 本地不可达 |
| 复杂多模态指令理解 | **仅 H3-Context-IR（API）** | ❌ 本地需自写 prompt 编排 |

> 本地 H3-Base 完整 2K 工作流 = 本地 H3-Base 出 768p + 官方 API 的 H3-Regenerate-2K（**混合本地/云端**，官方文档明确）。`[官方]`

### 2.6 本机（4070 12GB + 28GB RAM + 177GB D 盘）的逐项判定

| 项 | 判定 | 依据 |
|---|---|---|
| 磁盘空间 | ✅ 172 GB 够（Comfy-Org 全套 ~42.5 GB + GGUF 另存 ~10–25 GB；FL2VA+Ref2VA 各 ~21 GB 需 ~85 GB） | `[推断]` |
| 显存 12GB | ✅ 可行（pruned int8 + nvfp4 TE 卸载；峰值 10.6–11 GB 报告） | `[社区实测]` |
| **系统内存 28GB** | ⚠️ **临界**：社区最低报告 32 GB（16 GB 档退化 20–29 分钟）；28 GB 处于两者之间。教训：内存不足 → 每步从 NVMe 读 21 GB | `[社区实测]`+`[推断]` |
| 驱动 / CUDA | ✅ CUDA 13.3 UMD / 驱动 610.47 满足 PyTorch cu12x/cu13x；**NVFP4 原生加速不可用**（Ada SM8.9），PRUNED INT8 convrot 正常 | `[推断]` |
| Windows | ⚠️ 官方 SGLang 路径是 Linux+Python3.12；**本地只走 ComfyUI Windows 路径**；官方 HunyuanVideo 等也标 Linux（Windows 需社区/ComfyUI 路径） | `[官方]` |
| 使用形态 | 「**能出片但非迭代级**」：5s@0.4–0.6MP 约 6–10 分钟；建议 0.4MP 草稿 → 768p 定稿的两段式 | `[社区实测]` |

---

## 3. 替代 / 并行基座候选（同世代 · 12GB 可跑，按发布时间最新优先）

> 说明：**Wan 2.5 / 2.6 / 2.7 / 3.0 均为闭源 API-only**（HF `Wan-AI` 组织与 GitHub `Wan-Video` 最高仅 2.2，多个源 2026-08/09/10 实测核对）→ **「开源 Wan」的最后一代是 2.2（2025-07-28，Apache 2.0）**，网上称 Wan 2.5/2.7 开源的站点为误传。`[社区-多源一致]`

### 3.1 LTX-2.5（Lightricks/LTX，**2026-08-11**，最新）

| 项 | 内容 | 置信 |
|---|---|---|
| 参数 | **22B** 非对称双流 DiT + 音视频同步（Gemma 4 12B TE + DiffVAE + audio VAE） | `[官方]`/`[官方-二手]` |
| 权重 | HF `Lightricks/LTX-2.5`（分组件 Comfy 对齐包：distilled / dev / fp8-int8 convrot / nvfp4） | `[官方]` |
| 许可 | **LTX-2.x Community License**（非 Apache）：<$10M 年营收免费商用；超过需付费；微调转移可能需付费 | `[官方]` |
| 显存 | 官方 FAQ：full dev 需 80GB+；**distilled / fp8 量化版 32GB，且「可低至 12GB VRAM」**（官方口径，未给具体分辨率/时长） | `[官方]` |
| 12GB 实测 | **暂无可靠 12GB 实测**（LTX-2 一代 12GB 实测为 512×288~512×320 / 4–5s / 3060 2–3 min；LTX-2.3 GGUF Q4_K_S <12GB 社区口径） | `[不确定]` |
| 生态 | ComfyUI 原生（distilled 8 步 CFG=1）；GGUF（vantagewithai/LTX-2-GGUF）；Diffusers；IC-LoRA | `[社区]` |
| 功能 | T2V/I2V + 同步音频 + 多镜头 + 参考 | `[官方-二手]` |

### 3.2 LTX-2 / LTX-2.3（Lightricks，2026-01-05 CES 开放权重 / 2026 年中 2.3）

| 项 | 内容 | 置信 |
|---|---|---|
| LTX-2 | 19B DiT（`ltx-2-19b-distilled.safetensors` 41GB bf16）+ Gemma 3 12B TE；8 步蒸馏；4K/50fps/20s 极限规格 | `[社区]`+`[官方]`(NVIDIA) |
| 12GB 实测 | **512×288~512×320，4–5s，动作保守**；3060 12GB 512×320/4s/20 步 ~2–3 分钟；官方 NVIDIA 指南：8–16GB 用 **540p24 / 4s / 20 步** | `[官方]`(NVIDIA)+`[社区实测]` |
| LTX-2.3 | 22B DiT；官方 fp8 ~23GB；GGUF `Q4_K_S <12GB` / `Q5_K_S 12–16GB` / `Q8_0 24GB+` | `[社区]` comfyui-mcp skill 文档 |
| 许可 | LTX-2.x Community License | `[官方]` |
| 生态 | ComfyUI 原生（Day-0）、GGUF、Diffusers、LoRA/IC-LoRA | `[社区]` |
| 注意 | 官方 ComfyUI 包当前列 **32GB+ 推荐配置**；「12GB 可跑」是社区/量化路径，非官方保障 | `[官方]`+`[社区]` |

### 3.3 HunyuanVideo 1.5（腾讯，**2025-11-20 开源**）

| 项 | 内容 | 置信 |
|---|---|---|
| 参数 | **8.3B DiT + 3D causal VAE**（空间 16×、时间 4× 压缩）+ SSTA 稀疏注意力 | `[官方]` |
| 输出 | 480p / 720p，**5–10 秒**，可用 SR 到 1080p；**无音频** | `[官方]` |
| 官方显存 | **最低 14 GB（开启 model offload 时）**；4090 单卡 75 秒；8/12 步蒸馏模型 480p I2V 提速最高 75% | `[官方]` |
| 12GB 路径 | 官方 14GB 门槛 → 12GB 需社区路线：**Wan2GP（官方 README 引用，HunyuanVideo 1.5 最低 6GB）**；社区分档（distilled + tiling）：480p T2V 6–8GB / I2V 10–12GB with tiling | `[官方]`+`[社区]` |
| 720p on 12GB | distilled + tiling **12–14GB** → **临界/不可靠**；480p 稳 | `[社区]` |
| 许可 | Tencent Hunyuan Community License（商用允许，EU/UK/KR 除外） | `[官方-二手]` |
| 生态 | ComfyUI 原生 ✅、LightX2V ✅、Wan2GP ✅、Diffusers 计划中 | `[官方]` |

### 3.4 Wan 2.2（阿里，**2025-07-28**，Apache 2.0，生态最成熟）

| 变体 | 参数 | 分辨率/时长 | 12GB 显存 | 许可 |
|---|---|---|---|---|
| **TI2V-5B**（T2V+I2V 一体） | 5B dense | **720p @24fps，约 5s**（81 帧=3.4s / 121 帧=5s） | **8–12GB**（ComfyUI 原生 offload 可 8GB；fp8 峰值 8.4–9.0GB；16GB fp16 22–28GB 不推荐） | Apache 2.0 |
| **T2V-A14B / I2V-A14B** | 27B 总 / 14B active（MoE 双模型） | 480p/720p，16–24fps | 需 fp8 + T5 offload（~14–16GB@720p）；**12GB 仅 Q4 GGUF 勉强**（画质明显降、易崩） | Apache 2.0 |
| S2V-14B / Animate-2（2026-08-07）/ Dancer-14B | 衍生 | 音频驱动 / 角色动画 | 同 14B 级 | Apache 2.0 |

**4070 12GB 实测（社区，2026-11-25）**：Wan2.2-TI2V-5B + Turbo 蒸馏，fp8_e4m3fn，576×1024 / 81 帧 / 6 步 → **56–86 秒**（冷启动 130 s）；480×832 → 30–40 s；704×1280 → 110–150 s；1080×1920 不可；未蒸馏 25 步 / 704×1280 / 121 帧 = 1542 s。**VAE 解码是显存杀手**（81 帧 576×1024 峰值吃满 11.8GB）。`[社区实测]`

**生态**：ComfyUI 原生模板（T2V/I2V/首尾帧/5B 原生）；LightX2V Wan2.2-Lightning / Distill LoRA（4 步、CFG 1、约 20×）；LoRA 生态最丰富；模型下载量/教程量社区最大。`[社区-多源]`

### 3.5 其它（备查）

| 模型 | 参数 | 12GB 可行性 | 许可 | 备注 |
|---|---|---|---|---|
| **CogVideoX1.5-5B**（zai-org，2025） | 5B | 官方 diffusers：10GB BF16 / 7GB INT8；1360×768 5s/10s；速度慢 | CogVideoX License（非 Apache） | 生态老、无音频 |
| **CogVideoX-2B** | 2B | 最小 ~4GB（diffusers FP16 优化）/ ~8GB FP8；480p 6s | **Apache 2.0** | 最低硬件门槛 |
| **Mochi 1 preview**（Genmo，2024-10） | 10B | FP8 ~20GB；BF16 diffusers 22GB / 参考 60GB → **12GB 不舒适** | Apache 2.0 | 运动流畅、官方 LoRA 训练器；480p |
| Wan 2.1 1.3B | 1.3B | GGUF 4–6GB | Apache 2.0 | 极低配试水 |
| Kandinsky 5.0 Video Lite | 未核实 | 未核实 | 未核实 | `[不确定]`，仅见于 2026 视频模型清单 |

---

## 4. 结论与建议（供主线程决策，非决定）

### 4.1 明确结论

1. **MiniMax H3 是开放权重（H3-Base FL2VA/Ref2VA，33B dense），不是闭源 API 模型**；但 **Context-IR 与 2K 重构仅 API** → 本地无法复现 2K 与完整编排工作流。
2. **人类指定基座可在本机达成**：12GB 4070 已被社区证实可跑（864×480/5s 约 6–10 分钟；1280×736/5s 约 7–17 分钟），前提 = ComfyUI 0.30.0+ / Comfy-Org 剪枝 int8 / TE 卸载 / Turbo LoRA。
3. **本机 28GB 系统内存低于社区推荐 32GB** → 建议：先按 0.4–0.6MP 档跑通并记录实际耗时；若慢于 15 分钟/5s，优先加内存到 64GB（比换显卡便宜且是社区公认根治项），或改走 GGUF Q3/Q4（更小、更快、画质降）。
4. **许可风险需人类确认**：Community License 排除 US/EU/UK/KR 地域、$20M 营收门槛、禁止用输出训练其它模型；中国大陆主体不在排除区，但**商用/对外服务前须读 LICENSE 原文**。

### 4.2 基座建议（分层）

| 优先级 | 建议 | 理由 |
|---|---|---|
| **主基座（保留人类指定）** | **MiniMax H3-Base FL2VA**（Comfy-Org pruned int8 + Turbo LoRA） | 唯一「音视频同步 + 首尾帧 + 参考图」原生一体的本地开放权重；12GB 可行 |
| **并行/草稿基座** | **Wan 2.2 TI2V-5B**（Apache 2.0） | 12GB 最舒适（56–86 s/5s@576×1024 带 Turbo 蒸馏）、生态最成熟、无许可地域限制；无音频（需另配音频） |
| **画质备选** | **HunyuanVideo 1.5**（8.3B，480p 稳 / 720p 临界）或 **LTX-2.5**（音视频同步、最新，12GB 官方口径「可低至 12GB」但缺实测） | 若 H3 在 28GB RAM 上过慢，或需要 720p |
| **不推荐** | Wan 14B（12GB 勉强）、Mochi 1（20GB+）、CogVideoX1.5-5B（慢）、任何称「Wan 2.5/2.7/3.0 开源权重」的下载站 | — |

### 4.3 待补的验证（下一步，属 `[不确定]` 项）

- [ ] 本机 4070 12GB + 28GB RAM 实测：864×480 / 124 帧 / 20 步 与 Turbo 8 步 的实际耗时、峰值显存、是否触发分页（`--lowvram` + `--disable-pinned-memory`）。
- [ ] Comfy-Org `MiniMax-H3` 当前 revision 与官方文档固定 revision 的一致性（官方文档固定 Comfy-Org rev `4cc1d817`）。
- [ ] LTX-2.5 的 12GB 量化实测（官方声明无分辨率/时长细节）。
- [ ] MiniMax H3 Community License 原文（`LICENSE`）逐条核对（营收/地域/输出用途/署名）。
- [ ] 是否需要 H3-Context-IR 的替代（本地无；需自行用 LLM 做 prompt 编排）。

---

## 5. 事实来源表（URL + 日期 + 置信）

| # | 来源 | URL | 日期 | 用于 | 置信 |
|---|---|---|---|---|---|
| 1 | 官方 · 本地部署文档 | https://platform.minimax.io/docs/guides/local-deploy-h3 | 2026-12-03 更新（页内审阅 2026-08-26） | 许可地域、两条路径、文件清单、分辨率/帧网格、8×B200/8×B300 参考、SGLang 预览 | `[官方]` |
| 2 | 官方 · 中文本地部署 | https://platform.minimaxi.com/docs/guides/local-deploy-h3 | 2026-12-03 | 同上（中文版） | `[官方]` |
| 3 | 官方 · 开源公告 | https://www.minimax.io/news/minimax-h3-open-source | 2026-08-02 | 规格表（4–15s、768 短边、24fps、32kHz、11 语言、FL2VA/Ref2VA 输入规格） | `[官方]` |
| 4 | 官方 · 研究博客 | https://www.minimax.io/blog/minimax-h3 | 2026-07-31 | 发布日、系统组成（Context-IR / H3-Base / Regenerate-2K）、Contextual Omni Representation、2K 定价 | `[官方]` |
| 5 | 官方 · 视频生成 API 文档 | https://platform.minimax.io/docs/guides/video-generation | 2026-12-03 | 768P/2K、4–15s、`generate_audio`、输入上限、MiniMax-H3-Max 规格（net.cn） | `[官方]` |
| 6 | HF 官方模型卡 | https://huggingface.co/MiniMaxAI/MiniMax-H3 | 2026-08-08（抓取） | 33B dense、FL2VA/Ref2VA、许可 `minimax-h3-community-license-agreement`、diffusers 格式、仓库结构 | `[官方]` |
| 7 | GitHub 官方仓库 | https://github.com/MiniMax-AI/MiniMax-H3 | 2026-08-06 引用 | 推理代码 / prompt 指南 | `[官方-二手]` |
| 8 | Comfy-Org 权重 | https://huggingface.co/Comfy-Org/MiniMax-H3 | 2026-08-03 起 | 剪枝 int8/nvfp4 文件清单、rev 4cc1d817 | `[官方]`(文档引用) |
| 9 | HF 社区量化卡 | https://huggingface.co/Abiray/Minimax-H3-nvfp4-INT4-INT8-Convrot | 2026-08-10 | 16GB→INT4/MIXED、24GB→INT8、NVFP4 仅 Blackwell | `[社区]` |
| 10 | 12GB ComfyUI 指南（实测） | https://github.com/shiqikuangsan31/MiniMax-H3-12GB-ComfyUI-Guide | 2026-08-10/11 | 12GB 实测：1280×736 20 步 1006s、Turbo 4 步+EasyCache 420s、加速方案实测结论 | `[社区实测]` |
| 11 | 社区性能总表 | https://github.com/wildminder/awesome-minimax-H3/blob/main/guides/minimax-h3-performance.md | 2026-08-03 | 分档配置/速度、sepiablue RTX 4070 12GB 基准（576×832/124 帧/峰值 10.6GiB） | `[社区实测]` |
| 12 | H3 显存需求指南 | https://minimaxh3.app/zh/posts/minimax-h3-vram-requirements | 2026-09-06 | 分档耗时、RAM 32GB 门槛、16GB 内存退化 20–29 分钟、GGUF/量化取舍 | `[社区-汇总]` |
| 13 | Turbo LoRA 指南 | https://minimaxh3.app/zh/posts/minimax-h3-turbo-lora-speed | 2026-09-05 | 3060 12GB：1344×768 20 步 ~36min / Turbo 4 步 ~9min；5090 数据 | `[社区-汇总]` |
| 14 | 12GB 全流程解读 | https://www.orcarouter.ai/zh-CN/blog/how-to-use-minimax-h3 | 2026-08-04 | 42.5GB 是磁盘非显存；123.6GB 全精度；3060 12GB <9min；4090 laptop 960×540/5s/20 步 182s | `[社区]` |
| 15 | 开源权重指南 | https://minimax3.com/zh/blog/minimax-h3-open-weights | 2026-08-05 | HF 498GB、许可要点（<$20M、排除 4 地区）、ModelScope 镜像 | `[社区-汇总]` |
| 16 | LLM-Stats 发布页 | https://llm-stats.com/blog/research/minimax-h3-launch | 2026-07-31 | 时间线、定价（768P $0.08/s、2K $0.13/s）、许可 caveats | `[社区-汇总]` |
| 17 | 智东西（中文报道） | https://m.163.com/dy/article/L3EMEAD9051180F7.html | 2026-08-03 | 发布日、SGLang/vLLM/diffusers/ComfyUI 支持、16 家生态、本地 768p / 2K 需 API | `[社区]` |
| 18 | 技术解读（微信公号） | http://mp.weixin.qq.com/s?__biz=MzA4NTM5NTYzOA==&mid=2659182343&idx=1&sn=38b4e72ece4818ab9348b93380fc4801 | 2026-08-12 | 首版仅 full attention、稀疏注意力后续；分层开放 | `[社区]` |
| 19 | HunyuanVideo 1.5 官方 README（HF） | https://huggingface.co/tencent/HunyuanVideo-1.5 | 2025-11-20/24 | 8.3B、14GB 最低（offload）、480p/720p 5–10s、Wan2GP 6GB、许可 EU/UK/KR 除外 | `[官方]` |
| 20 | HunyuanVideo 1.5 分档显存（社区） | https://github.com/mg-org-1/comfyui/blob/4c12ef69.../hunyuanvideo_15_resolution_frame_guide.md | 2026-10-07 | 480p/720p T2V/I2V 分档显存、蒸馏 6–8GB@480p | `[社区]` |
| 21 | Wan 2.2 12GB 实测 | https://cloud.tencent.com.cn/developer/article/2794069 | 2026-11-25 | 4070 SUPER 12GB：TI2V-5B+Turbo fp8 576×1024 81 帧 56–86s；VAE 峰值 11.8GB | `[社区实测]` |
| 22 | Wan 2.2 显存/耗时分档 | https://discuss.huggingface.co/t/nvidia-geforce-rtx-5060-ti-and-wan2-2-model/170645 | 2025-12-15 | 12GB 档：480p 舒适、720p 脆 | `[社区]` |
| 23 | Wan 2.2 变体对比 | https://damodev.csdn.net/6aa3cfa8caa31c02abbf0185.html | 2026-07-14 | TI2V-5B ~8–13GB FP16；A14B 24–30GB；12GB 参数建议 | `[社区]` |
| 24 | Wan 开源线止于 2.2 | https://www.atlascloud.ai/hi/blog/tips/is-wan-3.0-open-source | 2026-08-25 | Wan 2.5/2.6/2.7/3.0 API-only；Wan-Animate-2（2026-08-07）Apache 2.0 | `[社区-多源一致]` |
| 25 | LTX-2.5 官方信息 | https://ltx.io/llm-info | 2026-11-02 | 22B、2026-08-11、LTX Model License（<$10M 免费）、full dev 80GB+、distilled/fp8 32GB、可低至 12GB | `[官方-二手]` |
| 26 | LTX-2.5 HF 模型卡 | https://huggingface.co/Lightricks/LTX-2.5/blob/main/README.md | 2026-10-10 | 权重文件表（distilled/dev/int8-convrot/nvfp4）、许可 | `[官方]` |
| 27 | NVIDIA LTX-2 快速上手 | https://www.nvidia.com/es-la/geforce/news/rtx-ai-video-generation-guide/ | 2026-01-05 | 8–16GB → 540p24/4s/20 步；24GB+ → 720p24/4s；NVFP8 | `[官方]`(NVIDIA) |
| 28 | LTX-2 12GB 实测 | https://wavespeed.ai/blog/zh-CN/posts/blog-ltx-2-comfyui-quickstart/ | 2026-01-11 | 12GB：512×288~512×320 4–5s；3060 12GB 512×320/4s 2–3min | `[社区实测]` |
| 29 | LTX 消费级分档 | https://ltx.io/blog/how-to-run-ltx-2-on-consumer-gpus | 2026-02-02 | <16GB 官方「not officially supported」 | `[官方]` |
| 30 | LTX-2.3 GGUF 分档 | https://github.com/artokun/comfyui-mcp/blob/6ad6fc02.../plugin/skills/ltxv2-video/SKILL.md | 2026-09-30 | LTX-2.3 22B：Q4_K_S <12GB、Q5_K_S 12–16GB、Q8_0 24GB+ | `[社区]` |
| 31 | CogVideoX/Mochi 对比 | https://reapi.ai/zh/blog/best-open-source-ai-video-models-local-gpu-2026 | 2026-07-29/30 | CogVideoX1.5-5B 10GB/7GB、1360×768 5–10s；Mochi 22GB/60GB、480p | `[社区]` |
| 32 | 2026 视频模型 VRAM 总览 | https://willitrunai.com/blog/video-generation-gpu-guide-2026 | 2026-04-01 | CogVideoX 2B ~8GB FP8；Mochi ~20GB FP8 | `[社区]` |
| 33 | 2026-12 月开源视频模型清单 | https://lifrell-tech.com/3051/ | 2026-11-29 / 12-08 | 8 系统（Wan 2.2/2.1、LTX-2.5、HunyuanVideo 1.5、MiniMax H3、Kandinsky 5.0 Lite、Mochi、CogVideoX）官方数字对照 | `[社区-汇总]` |
| 34 | 开源视频模型 2026 全览 | https://www.thundercompute.com/blog/best-open-source-ai-video-generation-models | 2026-08-17 | CogVideoX 2B 4GB；Mochi FP8 20GB；H3 原生 ~124GB | `[社区-汇总]` |

---

## 6. 术语与口径说明（防误读）

- **「开放权重（open weights）」≠「开源（OSI open source）」**：H3 属前者（许可带条件），二手源与官方措辞一致。`[官方]`
- **「123.6 GB 才能跑」与「6 GB 能跑」都对**：前者 = 全精度总占用（ComfyUI 公告口径），后者 = 剪枝+量化+磁盘流式卸载的非官方路径；**本地实际可落地的 12GB 档 = pruned int8（~21GB 盘）+ 卸载**。
- **「42.5 GB」是磁盘占用，不是显存**（官方文档 + 社区反复纠正）。`[官方]`/`[社区]`
- **耗时不可跨路径比较**：ComfyUI 模板（剪枝量化）与 SGLang 基线（官方 BF16/FP32）是不同数值基线，官方明确「不要混比基准数据」。`[官方]`
- **帧网格 17k+5**：请求 5s → 实际 124 帧（5.17s）；请求 10s → 243 帧（10.125s）。`[官方]`
- **NVFP4 在 4070（Ada SM 8.9）无原生加速**（Blackwell SM10.0 专属）；FP8 e4m3 在 Ada 可用。`[社区]`
- 本笔记所有耗时数字均为社区单机、非受控观察，**仅作量级参考**，不得当验收依据。`[社区实测]`
