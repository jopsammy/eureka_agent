# F_video_h3_quant_matrix — MiniMax H3 · ComfyUI 量化档位全集 · 12GB+28GB 档位-分辨率-时长-耗时矩阵 · 稳健三档

> **调研日期**：2026-12-15（检索覆盖至 2026-12-13 页面；前序 `B_video_h3.md` 同日系「身份核实」，本文为其「量化/矩阵/稳健档/节点参数」深化，不重复基础身份）
> **调研方式**：websearch ×17（中/英/日）+ webfetch ×6（4 成功：shiqikuangsan 12GB 指南、ComfyUI 官方中文教程、minimaxh3.app VRAM 篇、awesome-minimax-H3 performance 篇；2 失败：raw.githubusercontent 404 / docs.comfy native 页超时，已用等价源补齐）
> **目标机器**：Windows · RTX 4070 12GB（Ada SM 8.9，fp8 e4m3 原生，**无 NVFP4 原生加速**）· 系统内存 28GB（通常可用 13–17GB）· D 盘 177GB 剩余 · ComfyUI（将装）
> **写入边界**：仅本文件（`D:\视频与音乐产出模块\.eureka\specs\media-modules\research\F_video_h3_quant_matrix.md`）
> **置信度标注**：`[官方]` 厂商/ComfyUI 官方文档或模板 JSON ｜ `[社区实测]` 第三方设备+日期实测 ｜ `[社区]` 第三方打包/说明（未独立复现）｜ `[推断]` 本文基于上述数据的推算，未实测 ｜ `[不确定]` 源冲突或单一低可信源
> **体积口径**：源数据 GB/GiB 混用（如 `pruned_int8_convrot` 19.53 GB vs 20.97 GB、`nvfp4_awq` 14.61 vs 15.69 GB 是同一套文件的 GB/GiB 或 repack 口径差，见 §7）；本文尽量沿用源标口径并标注。

---

## 〇、结论速览（TL;DR）

| 问题 | 结论 | 等级 |
|---|---|---|
| 12GB 能跑 H3 吗 | **能，但全程 offload**（19.5–21GB 的 pruned int8 DiT 塞不进 12GB；激活还需 ~2–4GB）；「驻留」只能在 24GB+ 实现 | `[社区实测]`+`[官方]` |
| 28GB 内存是瓶颈吗 | **是**。所有 12GB 实测记录均配 32GB RAM（RTX 4070 20 步 864×480 可用 RAM 谷底仅 1.9GB / 608×352 仅 0.78GB）；GenVidKit 的 3060 12GB 实录 system RAM 峰值 **43.6GB**（committed）。**28GB 直接跑官方 int8 全套=大概率换页/1455/MemoryError**，必须降 DiT 量化 + 降 TE 体积 + 设页面文件 | `[社区实测]`+`[推断]` |
| 官方量化档全集 | Comfy-Org：`bf16` / `pruned_bf16` / `int8_convrot` / `pruned_int8_convrot` / `pruned_fp8_scaled`（FL2VA、Ref2VA 同尺寸）；GGUF：unsloth pruned Q2_K→Q8_0（6.26–19.96 GiB）、Abiray pruned（8.9–21.6 GB）与 unpruned（15.6–36 GB）、realrebelai/leejet/molbal/MarxistLeninist(IQ1 3.78GiB) 等；INT4/W4A8/混合：~11.3–15.7 GB；NVFP4：12.5 GB（**仅 Blackwell 原生**，4070 模拟无提速）；蒸馏：FastH3 4步/8步V2、lightx2v/larryvrh/VDN/TaoMate Turbo LoRA、Singularity 社区微调。**未检索到 H3-Tiny** | 见 §二 |
| NVFP4 能不能用 | **DiT NVFP4 不能吃到硬件红利**（SM 8.9 无 NVFP4 → 模拟运行，仅保留「12.5GB 小体积」这一优点，且作者自承可见质量损失）；**文本编码器 NVFP4/AWQ（14.61GB）可加载且官方 README 明言不需要 Blackwell** | `[官方]`+`[社区]` |
| 文本编码器能换小吗 | **能**：Qwen3-VL-32B 的 50 层截断 GGUF/量化已有 **11.5G_vis 12.65GB（DHQ）**、**Q2_K_M 12.20 GiB（unsloth）**、Q4_K_M 13.58GB（Abiray）、int4_convrot 13.93GB；但 **stock `CLIPLoaderGGUF` 对 Qwen3-VL/H3 的 mmproj 合并有缺陷**，需 H3 专用 loader（见 §六）。降到 Qwen3-VL-4B/8B 需投影器（社区节点，画质未验证）——不进默认档 | `[社区]`+`[不确定]` |
| 28GB 内存最稳组合 | **GGUF Q4_K（10.6–11.6GB）+ TE 12.2–12.65GB + int8 视频 VAE 2.62GB + 音频 0.58GB + Turbo 4步 LoRA**（权重合计 ~27–28GB 磁盘，常驻侧 ~24–26GB）→ 864×480/5s/Turbo 4–8 步，[推断] 显存 ~11GB、**不换页、1.5–3 分钟**；或保守到 **Q3_K_M 8.9GB + Q2_K_M TE 12.2GB**（常驻 ~22–23GB） | `[推断]` |
| 官方 int8 官方套在 28GB 上 | 864×480/5s/20 步 在 32GB 机器实测 5m12、可用 RAM 1.9GB → **28GB 处于临界/会换页**；1280×736/5s/Turbo4+EasyCache 420s（7 min）、20 步 1006s（16.8 min）（32GB 机器，`--lowvram --disable-mmap`） | `[社区实测]` |
| `--ctx-ir` / `--regenerate` | **本地确认不存在**：官方开放权重仅 H3-Base FL2VA / Ref2VA；H3-Context-IR 与 H3-Regenerate-2K 未开放、仅托管 API；ComfyUI 无这俩参数，2K 只能生成后单独放大 | `[官方]` |
| 稳定「默认档」 | **均衡档 = GGUF Q4_K_M(pruned) + TE DHQ/Q2_K_M 或官方 nvfp4_awq + 864×480 · 5s · Turbo 8 步**；保守档 = 同套降 Q3/降 6 步/10s→5s；质量档 = 官方 int8 pruned + 1280×736/1344×768 · 5s · Turbo4+EasyCache 或 20 步（必须配 32–64GB 页面文件） | §四 |

---

## 一、先厘清两个正交维度（避免选错文件）

1. **量化档 vs 打包方式（pruned / 非 pruned）是两回事**：`pruned` 把约 40% 参数（AdaLN modulation，~13B）压成 rank-8 共享曲线表 `adaln_t_table`，省 ~40% 体积/空间，**不是阉割**；`bf16` / `int8_convrot` / `fp8_scaled` 是精度档。质量序 `bf16 > int8_convrot > pruned_int8_convrot`（量化不改变计算，只是权重表示；rotation-based `convrot` 比裸 int8 更保质量）`[官方][社区]`。
2. **GB/GiB 口径混乱**：同一文件常见 19.53 / 20.97 / 21 GB 三种写法；TE nvfp4_awq 14.61 / 15.69 GB；GGUF 的 "Q4_K_M" 在不同仓库可差 1–8GB（起点是 pruned 还是 full）——**按文件大小选，不按后缀** `[社区]`。
3. **H3 去噪器隐藏维 2688 不能被 256 整除** → 标称 `Q4_K_M` 的 DiT 文件内部多为 Q4_0/Q4_1；**文本编码器才有真 K-quant** `[社区]`（minimaxh3.app）。
4. **LoRA 与构建系列匹配**：完整构建上蒸馏的 LoRA 含 adaln 张量，pruned 无对应（形状不匹配被跳过）；**Turbo LoRA 无 adaln，两种构建都能加载** `[官方]`（ComfyUI 教程）。
5. **模板围绕 `pruned_int8_convrot` 调优**；`fp8_scaled` 只在用不了 int8_convrot（缺 cu130/kernel）时才用 `[官方]`（Comfy-Org README）。

---

## 二、量化档位全集（文件 / 来源 / 体积 / 质量口碑 / 12GB 可行性 / 后端要求）

### 2.1 Comfy-Org 官方 safetensors（`Comfy-Org/MiniMax-H3`，FL2VA 与 Ref2VA 同尺寸）

| 文件（`models/diffusion_models/`） | 体积 | 质量口碑 | 12GB 可行性 | 后端要求 | 等级 |
|---|---|---|---|---|---|
| `minimax_h3_{fl2va,ref2va}_bf16.safetensors` | 61.73 GB（另有 66.3 GB 口径） | 参考质量（非消费级路径） | ❌ 不可用；需 80GB 级/多卡 | 通用 | `[官方]`+`[社区]` |
| `…_pruned_bf16.safetensors` | 37.46 GB（另 40.2 GB 口径） | 全精度（pruned）；仅两段式下可行 | ❌ 单段 28GB RAM 装不下；需 ~48GB 级 | 通用 | `[社区实测]` |
| `…_int8_convrot.safetensors`（完整非 pruned） | 34.04 GB（另 31.70 GB 口径） | 与 pruned_int8 权重相同、纯浪费 12GB | ❌ 不必要 | **建议 PyTorch cu130**（激活硬件反量化；cu128 静默退化慢 3× 单例） | `[官方]`+`[社区实测]` |
| `…_pruned_int8_convrot.safetensors` | **19.53 GB**（另 20.97 / 21 GB 口径） | **官方模板默认**；社区事实基准；int8 质量肉眼近 BF16 | ⚠️ **需 offload**（无法驻留；12GB 上每步搬运 ~21GB）；32GB RAM 为社区门槛，28GB 临界 | cu130 建议；**Comfy Kitchen attention 不支持 int8_convrot**（issue #15529），要用就换 bf16 构建 | `[官方]`+`[社区实测]` |
| `…_pruned_fp8_scaled.safetensors` | 19.52 GB（另 20.96 GB 口径） | 与 pruned int8 同体积；社区对比**比 pruned int8 慢 8–30%**，属兼容性选项 | ⚠️ 同 int8 需 offload；4070S 实测收益 <15% | fp8 原生（Ada/Blackwell）；缺 int8 kernel 时用 | `[社区]` |
| `vae/minimax_h3_video_vae_fp16.safetensors` | 5.21 GB（另 4.85 GB 口径） | 模板备选 | 与 DiT 分阶段加载 | 通用 | `[官方]` |
| `vae/minimax_h3_video_vae_int8_convrot.safetensors` | **2.62 GB** | 模板默认；**ComfyUI 0.36.0+ 解码快约 2×** | ✅ 推荐替代 fp16 VAE（省 ~2.6GB RAM/显存） | cu130 | `[官方]` |
| `vae/minimax_h3_audio_vae_fp32.safetensors` | 0.577 GB（另 0.56/0.61 GB） | 音频必须 fp32（否则音画不同步） | ✅ | — | `[官方]`+`[社区]` |

### 2.2 GGUF（`models/diffusion_models/` 或 `unet/`；**FL2VA / Ref2VA 同档同尺寸**）

| 仓库 | 档位 → 体积 | 说明 / 质量口碑 | 12GB 可行性 | 等级 |
|---|---|---|---|---|
| **unsloth/MiniMax-H3-GGUF**（pruned；curve-form AdaLN） | Q2_K **6.26 / 6.22 GiB** · UD-Q2_K_XL **7.51** · Q3_K **8.16 / 8.12** · UD-Q3_K_XL **8.90** · Q4_K **10.64 / 10.60** · Q5_0 **12.97 / 12.93** · Q6_K **15.45 / 15.42** · Q8_0 **19.96 / 19.94**（FL2VA/Ref2VA） | 官方 demo 用最小档 UD-Q2_K_XL @960×544/124f/8 步；unsloth 建议：8–12GB→Q2_K/UD-Q2_K_XL，12–16GB→Q3_K/UD-Q3_K_XL/Q4_K | Q3/Q4 需 offload 但文件小、搬运量减半；Q2 仅「验证能跑」 | `[社区]` ComfyUI Wiki 2026-08-10 / HF 2026-12-04 |
| **Abiray/MiniMax-H3-Pruned-GGUF** | Q3_K_M **8.9** · Q4_K_S **11.6** · Q4_K_M **11.6** · Q5_K_S **14.1** · Q5_K_M **14.1** · Q6_K **16.7** · Q8_0 **21.6** GB | 面向消费卡；社区广泛引用 | Q3/Q4 是 12GB 推荐区 | `[社区]` HF 2026-08-06 |
| **Abiray/MiniMax-H3-GGUF**（unpruned/full，dense AdaLN） | Q3_K_M 15.6 · Q4_0 18.6 · Q4_K_M 19.9 · Q5_0 22.8 · Q5_K_M 23.9 · Q6_K 28.2 · Q8_0 36 GB | dense 比 pruned 大 ~8GB，无优势 | ❌ 12GB 不推荐（等同官方 int8 重量级） | `[社区]` HF 2026-08-05 |
| **realrebelai/MiniMax-H3_GGUFs** | pruned Q3_K_M 8.9 / Q4_K_M 11.6 GB；TE Q2_K **7.91 GiB**、Q4_K_M | 另有 TE 量化 | 同上 | `[社区]` awesome-minimax-H3 |
| **leejet/MiniMax-H3-GGUF** | pruned FL2VA Q2_K、Q4_K_M；含 curve-form 与 dense | sd.cpp 线 | 同上 | `[社区]` H3cApp GGUF 文档 |
| **vantagewithai/MiniMax-H3-comfyUI-GGUF** | full FL2VA/Ref2VA Q3_K_M→Q8_0 | ComfyUI 版 | — | `[社区]` |
| **molbal/MiniMax-H3-GGUF** | pruned Ref2VA 含手调 mixed 布局 | 混合布局 | — | `[社区]` |
| **MarxistLeninist/MiniMax-H3-FL2VA-Pruned-IQ1-GGUF** | IQ1_S **3.78 GiB**、IQ1_M | **IQ 类型不被 ComfyUI-GGUF/h3capp 支持**（明确 Unsupported） | 仅实验/非 ComfyUI | `[社区]` |
| **joeygambino/MiniMax-H3-curve-GGUF** | pruned FL2VA+Ref2VA Q4_0 / Q5_1 / Q8_0 | 需 H3-Multishot 补丁 | — | `[社区]` |
| **Abiray/MiniMax-H3-Singularity(-V2)-Pruned-GGUF**（社区微调，非官方） | Q3_K_M 8.9 · Q4_K_M 11.6 · Q5_K_M 14.1 · Q6_K 16.7 GB | Singularity = 社区微调（增强 HDR/远景人脸/动作/VFX），**不是 H3-Tiny** | 同 Abiray pruned | `[社区]` HF 2026-09-19 / 2026-10-21 |

- **GGUF 质量口碑**：位数越低越先损失**运动连贯与细节**；Q2 只用于验证能跑；**没有任何 MiniMax / Comfy 官方或量化的 H3 质量基准发布**（teskor-hub 明确指出）`[社区]`。另：**GGUF 计算时反量化**，在装得下 int8 的卡上每步通常更慢；它的价值是"塞进 8–16GB / 减少 12GB offload 的每步搬运量"`[社区]`。
- **GGUF 加载器坑**：GenVidKit（2026-10-09 读 header）称 city96 的 `ComfyUI-GGUF` 自 2026-01-12 无提交、**无 MiniMax H3 架构**，只有 header 写 `wan` 的能过检查，H3 需要 fork/patch（如 ChrisColeTech `ComfyUI-GGUF-Loader`、`ComfyUI-H3-Multishot`）；而 ComfyUI Wiki / unsloth 说"用标准 GGUF 加载节点即可"——**两者冲突，装好先冒烟** `[不确定]`。另 ChrisColeTech fork 注明 H3 的 `adaln_t_table` 必须 float32，存 F16 会首步崩 `[社区]`。

### 2.3 INT4 / W4A8 / 混合 / NVFP4（社区）

| 类别 | 代表文件 / 仓库 | 体积 | 质量口碑 | 12GB / 后端 | 等级 |
|---|---|---|---|---|---|
| **INT4 ConvRot（pruned）** | Abiray `Minimax-H3-nvfp4-INT4-INT8-Convrot`（`*_pruned_int4_convrot`）；rockerBOO `minimax_h3_*_pruned_int4_convrot_simple` | **~11.3 GB**（Abiray/minimaxh3.app 口径）；rockerBOO simple 列 15.67 GB（口径冲突） | 「细节比 int8 软」「4bit 版会损失运动细节」 | ✅ 16GB 档为目标；12GB 需 offload 但搬运量小；**无需特殊 GPU**（convrot 是旋转 int8/int4，SM89 可用） | `[社区]` |
| **W4A8 ConvRot** | AX1Y2JP `MiniMax-H3-W4A8-ConvRot`、Kijai `MiniMax-H3-experimental`、Winnougan `…INT4_Convrot_ComfyUI` | **11.68 GB** | 同上；社区称 12GB 可用（需 ComfyUI ≥0.31.0 支持 W4A8） | ✅ | `[社区]` |
| **混合 INT4/INT8 ConvRot** | Abiray `*_pruned_mixed_int4_int8_convrot`（14.06–14.81 GB）、tsolful INT4BQ 14.06 / INT4Q 17.18、rockerBOO mixed 18.92 | 14–18.9 GB（「约 15.5 GB」） | 敏感层保 int8 → 比纯 int4 好，仍不如 int8 | ⚠️ 需 15GB+ | `[社区]` |
| 层混合精度包（taxexempt） | `bf16_w4a8_int8_convrot_mix` 12.5 / `10Eros_Max…` 15.6 GB 等 | 12.5–15.6 GB | 后训练 PTQ，无重训；需 comfy-kitchen 量化支持 | 部分 NVFP4/MXFP8 变体仅 Blackwell | `[社区]` |
| **NVFP4（DiT）** | `lilcheaty/MiniMax-H3-NVFP4`：`*_pruned_nvfp4` **12.5 GB**（staged VRAM 11.9 GB，1.90 s/it vs int8 20.0GB / 2.17 s/it）；非 pruned 18.7 / 24.4 GB；rockerBOO nvfp4+int8 20.1 GB；Abiray nvfp4 11.67 GiB | 12.5 GB（pruned） | 作者自承「4-bit 权重相对 int8_convrot 有可见运动质量损失」 | **NVFP4 必须 Blackwell（RTX 50 / PRO 6000 / B200）；Ada/Hopper 为模拟路径——无提速，质量损失照旧** → 4070 不选 | `[社区]` HF 2026-08-04 |
| **No-token-refiner 派生** | `isichan-ai/MiniMax-H3-FL2VA-norefiner`（删 16 个 token_refiner 张量 1.44 GiB，保留 final_norm） | −1.44 GiB | 同 seed/提示词无明显差（非逐位一致） | 直接替换 UNETLoader | `[社区]` |

### 2.4 蒸馏版 / 加速 LoRA / 微调（不是新基座，是挂在 H3 上的件）

| 件 | 来源 / 文件 | 体积 | 说明（步数 / shift / 质量） | 等级 |
|---|---|---|---|---|
| **LightX2V Turbo LoRA 8-step v1.0（544p）** | `lightx2v/Minimax-h3-Turbo`；Comfy 版 `minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors` | 1.82 GB（另有 1.96 GB 口径；Diffusers 版 ~1.4 GB） | T2VA/FL2VA；544p 混合比例、shift 12/3；建议 8 或 4 NFE；ModelTC 示例默认 | `[社区]` |
| **LightX2V Turbo 4-step v1.0（768p）** | `minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors`（Comfy-Org `loras/`） | 1.82 GB | 1344×768 训练、shift 6/3；turbo_steps=4 | `[官方]` ComfyUI 教程 |
| **LightX2V Ref2V turbo 4-step v0.1** | `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` | 1.82 GB | R2V 专用；`ref2v v0.1 ↔ ref2va base`（shift 12/3） | `[官方]` |
| **larryvrh / drbaph v4_step600_ema** | `MiniMaxH3TurboLoRA` 节点（larryvrh `ComfyUI-MiniMax-H3-Turbo`）；`minimax_h3_turbo_v4_step600_ema.safetensors` | **780 MB** | 6–8 步最佳（作者：4 步明显差、>8 过锐）；`low_vram=true`（≤12GB） | `[社区实测]` |
| **TaoMate 3步 EMA / VDN-H3 8步 / DMD 8步 提取** | `drbaph/MiniMax-H3-Turbo-Lora-ComfyUI` `experimental/` | 数百 MB–1GB 级 | 实验性（DMD lcm+simple、shift 12/2） | `[社区]` |
| **FastH3 Preview v1 / v0.2（4 步，DMD2，T2VA only）** | `FastVideo/FastVideo-FastH3-4-step-Preview-v1-VSA-DataFree`、`…Preview-v0.2` | LoRA 抽取 1.49 GB；v0.2 = bf16 学生 transformer | 4 前向（阶梯 999/749/500/250，shift 12）；Preview v1 仅 T2VA；VSA 再砍 ~90% 注意力；质量仍在"成型期"（高运动细节） | `[社区]` |
| **FastH3 8-Step V2（ComfyUI 官方模板线）** | `Comfy-Org/FastVideo-FastH3`：`fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors` | **~20.61 GB** | 固定 8 步（改步数掉画质）；80% VSA 训练；延续 768 短边；shift 10/3；模板在调度 20% 处开 BlockSparseAttention VSA keep_percent 10；ComfyUI 0.36+ | `[官方]` ComfyUI 教程 / `[社区]` |
| **FastH3 Omni（Ref2VA，8步 PDD）** | `FastVideo/FastVideo-FastH3-Omni-8-Step-V1` | 同量级 | 仅 ref2va；ComfyUI 0.43+ FastH3 OmniRef 模板；VSA-H3 | `[官方]`+`[社区]` |
| **Turbo-SLA（lightx2v）** | `lightx2v/Minimax-h3-Turbo-SLA` | — | 4 步 + SLA 85% 稀疏；依赖 `sage2` 稀疏算子（5090 ~2.5×）；sm80 不可用，4070 可用性未实证 | `[不确定]` |
| **H3-Anti-Burn-LoRA** | 官方教程提及（续接链防烧片） | — | strength_model ~0.5（续接上下文） | `[官方]` |
| **Singularity / Singularity V2（社区微调，非蒸馏）** | `WarmBloodAban/Minimax-h3_Singularity`（GGUF 由 Abiray 量化） | 8.9–21.6 GB（GGUF） | 增强视觉保真（HDR/远景人脸/皮肤/动作/VFX）；V2 改动作覆盖与音频参考条件 | `[社区]` |
| **H3-Tiny / 更小参数基座** | — | — | **未检索到任何可信的 "H3-Tiny"**；用户所说 "FreeVideo" 按语境 = FastVideo/FastH3（见上） | `[不确定]` |

**Turbo 步数共识**（多处一致）：4 步是下限（静态镜头/慢摇/半身说话够用；快动作拖影、细节偏软、音频先坏）；**6–8 步是锐度与音质舒适区**；8 步上沿后开始过锐；20 步是质量参考。R2V 的 4 步 turbo 参考贴合弱（姿态/面部漂移），要紧贴参考→关 turbo 或提到 ~25 步 `[官方]`+`[社区]`。

### 2.5 文本编码器 Qwen3-VL-32B（H3 用前 50 层、无 final norm、无 lm_head；`models/text_encoders/`）

| 文件 / 来源 | 体积 | 12GB 可行性 | 备注 | 等级 |
|---|---|---|---|---|
| `qwen3vl_32b_minimax_h3_bf16.safetensors`（Comfy-Org） | 47.97 GB | ❌ | — | `[社区]` L-Trunks |
| `qwen3vl_32b_minimax_h3_int8_convrot.safetensors`（Comfy-Org） | **25.28 GB**（另 27.14 GB 口径） | ⚠️ 只能靠 RAM offload；28GB 机器放不下 + DiT | 官方参考档（非模板默认） | `[官方]` |
| `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`（Comfy-Org） | **14.61 GB**（另 15.69 GB 口径） | ⚠️ 编码阶段占满显存/RAM，随后卸载；32GB RAM 可行 | **模板默认**；**README 明言"此 nvfp4 文本编码器不需要 Blackwell GPU"**（AWQ 校准、官方支持；比社区 GGUF 仅大 ~1GB） | `[官方]` |
| `qwen3vl_32b_minimax_h3-Q4_K_M.gguf`（Abiray） | 13.58 GB（H3cApp 文档另写 18.2 GB） | ⚠️ 需 H3 专用 GGUF loader | 30 层截断+视觉塔？见 §七 | `[社区]` |
| `qwen3vl_32b_minimax_h3_int4_convrot.safetensors`（Abiray） | 13.93 GB | ⚠️ 同上 | int4 版 TE | `[社区]` |
| `qwen3vl_32b_minimax_h3-Q2_K_M.gguf`（unsloth） | **12.20 GiB** | ✅ 12GB+28GB 首选小 TE（配 Q2/Q3 DiT） | 50 层；与 Q4_K_M（16.97 GiB）同仓 | `[社区]` HF |
| `MiniMax-H3-TextEncoder-Qwen3VL-32B-DHQ-11.5G_vis.gguf`（pottokao，**官方权重非 abliterated**，DHQ=DiT-aware 逐张量敏感度量化） | **12.65 GB**（含 F16 视觉塔；纯文本版 11.46 GB） | ✅ **最小的带视觉塔官方权重 TE** | ComfyUI 须用 `_vis` 文件（靠 `visual.deepstack_merger_list.*` + `model.layers.49.*` 识别）；有实测质量表（FL2VA/Ref2VA 两列，未抄入） | `[社区]` HF |
| `MiniMax-H3-encoder-Q4_K_M.gguf` / Q5_K_M（joeygambino）+ `-mmproj-F16.gguf`（~1.2GB） | 19.8 GB（~16.5 GB 常驻）/ 23.2 GB | ⚠️ 太大 | 需 `H3ClipLoaderAny`（ComfyUI-H3-Multishot）或 CCTech fork；stock `CLIPLoaderGGUF` 不合并 qwen3vl mmproj → state_dict mismatch | `[社区]` HF |
| `Qwen/Qwen3-VL-32B-Instruct-GGUF`（官方，64 层，含 mmproj） | Q8_0 34.8 GB 等 | ⚠️ | 导入时截 50 层（~27GB 落盘）；无视觉塔则外挂 mmproj | `[社区]` |
| **P-H3-Image 文本编码器（Qwen3-VL-4B + connector）** | ~5 GB（INT8 ConvRot） | ✅ | **仅用于 MiniMax-H3-Image**（ComfyUI 已接受；sd.cpp PR #2337）；**H3 视频线未验证** | `[不确定]` |
| **Plato's Key（ComfyUI-H3-Text-Encoders）/ ComfyUI-GGUF-Loader「Text Encoder + ClipProj」** | Qwen3-VL-4B/8B + 投影器 ≈ 5 GB | ✅ 体积 | 社区节点，把 4B/8B 投影到 5120 维条件空间；**画质无公开评测**，不进默认档 | `[不确定]` |
| **能否换更小 TE？** | — | — | **技术上能**（上两行）；**但 H3 提示词/多模态理解基线按 32B 训练，换小=画质与指令遵循风险**；默认档只建议"32B 的量化版"，不建议换架构 | `[推断]` |

### 2.6 加速件与低显存件（不是模型，但决定 12GB 能不能用）

| 件 | 作用 / 收益 | 12GB 实测结论 | 等级 |
|---|---|---|---|
| **Turbo LoRA（4/8 步）** | 步数蒸馏；20→8 约 2.5×、20→4 约 3.4–4×；峰值 VRAM 几乎不变 | ✅ 最大收益项；**唯一能显著压 12GB 时间的加速** | `[社区实测]` |
| **EasyCache（ComfyUI 内置）** | 跳步缓存 | 12GB `--lowvram` 实测：**仅 4 步 Turbo 下有效（420s vs 427s）**；20 步下慢 3 倍。社区另一说「不能与 Turbo LoRA 并用」→ **冲突，需自测** | `[社区实测]`+`[不确定]` |
| **SageAttention（KJNodes `Patch Sage Attention KJ` auto / `--use-sage-attention`）** | 通用 1.3–2×；压低注意力显存峰值 | **冲突**：12GB 指南实测"慢 2.5–3 倍（额外显存→加重 offload）"；minimaxh3.app 写"12GB 报告约省 30%"。取决于是否已 offload→显存吃紧者慎用 | `[不确定]` |
| **Sol-Attn（`ComfyUI-SolAttn_triton` / `SolAttnMiniMaxH3`；ComfyUI 核心 Model Sparse Attention 的 sol 后端）** | 比 Sage 再快 1.14–1.44×；**MD5 逐位一致（无损）**；FeedForward 分块可降 37% MLP 峰值显存；SM86–SM121、Triton 3.6+；新 token 数首次自动调优 | ✅ 12GB 指南验证无损；基座 H3 默认 sol 后端；`dense_first_percent=0`（默认 0.2 等于没开） | `[社区实测]`+`[官方]` |
| **BlockSparseAttention / VSA（ComfyUI 核心 `Model Sparse Attention`，0.35+，PR #16072/#15861；comfy-kitchen 0.2.33 + comfy-aimdo 0.5.2）** | 三后端：sol-attn 自适应 / SLA top-k / VSA；VSA 绑定 FastH3 权重（`to_gate_compress` 层）；tau 1.3 默认（1.0≈16% 精确块，2.0≈2.7%）；start 0.2 / end 1.0（可 0.4–0.9）；min_tokens 12288；sink_conditioning 保 `exact_kv_and_rows` | 基座 H3 模板不含此节点；短于 min_tokens 收益小；verbose 默认关；**FastH3 模板**在 20% 处开 VSA keep_percent 10；取消时崩可 `--disable-comfy-compiler` | `[官方]` |
| **KJNodes `MiniMax H3 Low VRAM Attention`（head_chunks）+ `MiniMax H3 Chunk FeedForward`（chunks=2 / seq_threshold=4096）** | packed token 轴分块；**逐 token 激活量化 → 与不分块输出一致**；实测 10.8 万 token 单层 FFN 4 块：额外峰值 8.36→3.23 GiB；7900XTX 15s：低显存注意力 12.75 GiB/36m52s vs FFN 分块 10.81 GiB/36m33s | ✅ 12–16GB 先试这两个再降量化（minimaxh3.app 推荐） | `[官方源码]`+`[社区实测]` |
| **T8mars 独立低显存节点（EXP）/ Star7 激活分块（QKV/RoPE/MLP 独立）** | 同上思路的独立实现；Star7 支持 W4A8 布局与 attention 后端选择 | 备选 | `[社区]` |
| **BlockSwap / H3 Streamed Blocks / Streaming Loader + BlockSwap** | 层块换入换出；**解决容量瓶颈，不解决带宽瓶颈** | 7900XTX 15s：H3 Streamed Blocks 峰值 ~6.98GiB、~50min；Streaming+BlockSwap ~9.75GiB、采样 6min 但 CPU VAE 解码 >75min | `[社区实测]` |
| **TE-Speed** | 文本编码缓存 | 小步数下不触发；组合 OOM（10.4>12GB）；patch 曾崩 720p | `[社区实测]` |
| **Spectrum** | 轨迹预测加速 | **有损**（非逐位一致）；不建议质量档 | `[社区实测]` |
| **FP8/NVFP4 DiT** | 12GB 上 FP8 同体积、offload 瓶颈不变（收益 <15%）；NVFP4 在 Ada 模拟无提速 | ❌ 不推荐 | `[社区实测]` |

---

## 三、12GB 显存 + 28GB 内存 · 档位 × 分辨率 × 时长 × 耗时矩阵

### 3.0 实测基准（先看口径——所有 12GB 实测均为 32GB RAM 机器！）

| 代号 | 机器 | 套件 / 参数 | 实测 | 来源（日期） |
|---|---|---|---|---|
| **R1** | RTX 4070 12GB + 32GB RAM + Win11 + ComfyUI 0.33.1 | 官方最小套：pruned int8 21GB + nvfp4 TE 15.7GB + 双 VAE（42.5GB）；124f、20 步、res_multistep/simple | 608×352：冷 2m53 / 暖 2m32（4.3–4.5 s/it），VRAM 峰 11.5GB，可用 RAM 最低 0.78–1.97GB；**864×480：暖 5m12**（11–16 s/it，VRAM 11.5，可用 RAM 1.89GB）；**1344×768：暖 18m43**（46.8 s/it，VRAM 11.5，可用 RAM 1.07GB）；1600×896（超限）：43m05，11.6GB | Zenn nekod 2026-08-18 `[社区实测]` |
| **R2** | RTX 4070 12GB（RAM 未报） | 576×832（竖屏 0.48MP）·124f·euler/beta | 20 步 **272.97s**；8 步 Larry v4 **130.30s**；8 步 LightX2V **131.02s**；4 步（8步 LoRA）**79.36s**（3.44×）；峰值专用 VRAM **10.66 GiB**（全部配置几乎不变） | sepiablue-ai 2026-08 `[社区实测]` |
| **R3** | RTX 4070 SUPER 12GB + 32GB RAM + Win11，`--lowvram --disable-mmap` | pruned int8 20.97GB + nvfp4_awq 15.69GB + video VAE fp16 5.21 + audio 0.61；1280×736（0.94MP）·5s(124f) | 20 步官方 **1006s（16.8 min）**；**Turbo 4 步 + EasyCache 420s（7 min）**；Turbo 8 步 ~650s+ 未完（每步 +30–47s 开销）；8 步无 LoRA 844s+ 未完 | shiqikuangsan31 2026-08-11 `[社区实测]` |
| **R4** | RTX 4070 Ti 12GB + 32GB RAM + Win11，2026-08-05 | 官方 DiT pruned_int8 + GGUF TE 13.58（或官方 14.61）；0.4MP | 单镜 **443s**；**内存峰值 31.7 / 31.8 GB（余量 0.1GB！）** | L-Trunks `[社区实测]` |
| **R5** | RTX 3060 12GB + 32GB RAM + NVMe | 8bit 量化 | 832×480·124f **8–10 min**；另有「5 秒 480p 20 步接近 5 分钟」口径 | ai-indeed 2026-08-06 / HelloGen `[社区实测]` |
| **R6** | RTX 3060 12GB + ? RAM | 模板 int8 19.53GiB | 峰值 VRAM **11,649 MiB**，system RAM 峰值 **43,587 MiB**（committed） | GenVidKit 2026-10-08 `[社区实测]`（单例，口径疑含 cache/commit） |
| **R7** | RTX 4090 48GB（全驻留参考，用于比例外推） | 4090 48GB，I2V 124f | 832×480·4 步 54.0s；1024×576·4 步 84.1s；1024×576·6 步 117.1s；1344×768·6 步 243.1s；峰值 48.1–48.5GB。比例：0.4→0.98MP 像素 ×2.4 → 每步 ×4.6；步数近线性 | zhenhanchen1-cyber 2026-10-13 `[社区实测]` |
| **R8** | 二手汇总 | — | 12GB 档：0.4MP/15 步 + 32GB RAM ≈ 6 min；1344×768 R2V + Turbo ≈ 10 min；16GB RAM → 20–29 min。3060 1344×768 124f：20 步 2175s → 4 步 529s | minimaxh3.app 2026-09-05 `[社区]` |
| **R9** | Tela v0.5.1（**非 ComfyUI**，备选引擎）RTX 4070 12GB + 32GB RAM，INT4 W4A8 + `--vram-budget 6gb` | 5s=104.5s（DiT 88.2/编码 2.8/解码 11.4）；15s=344.3s；峰值 ~11.5GB（5s）/ 8.3GB（15s，flat-VRAM 窗） | lcz.me 2026-12-07 `[社区实测]` |

> **口径注**：R1–R4 的"耗时"含加载/编码/采样/解码整体端到端（R1 标注暖/冷）；R2 为固定基准 124f；帧数网格 `17k+5`：5s→124f（5.17s）、10s→243f（10.13s）、15s→362f（15.08s），训练范围 ~124–362f `[官方]`。**时间随 RAM/磁盘/ComfyUI 版本波动极大**（同卡 16GB RAM 可 20–29 分钟 vs 32GB 6–10 分钟）`[社区]`。

### 3.1 5s（124 帧）矩阵 — 12GB 显存

> 列 A = **官方 int8 pruned 套**（19.5–21GB DiT + nvfp4_awq TE；32GB RAM 实测值，**28GB 判读见 §3.3**）；列 B = **GGUF Q4_K_M/Q4_K pruned（~11GB）+ 小 TE（12.2–13.6GB）**（无公开同条件实测，`[推断]`）。

| 分辨率档 | 步数 | A：int8 pruned 官方套（VRAM 峰值 / 内存 / 耗时） | B：GGUF Q4 + 小 TE（VRAM / 内存 / 耗时）`[推断]` |
|---|---|---|---|
| **608×352**（0.21MP，草稿） | 20 | 11.5GB / 32GB 机谷底 0.78GB→**28GB 换页** / 2m32（暖） | ~9–10GB / ~23–24GB（紧）/ 1.5–2.5 min |
| | Turbo 8 | — / 同上 / ~1m15（÷2.08） | ~1–1.5 min |
| | Turbo 4 | — / 同上 / ~44s（÷3.44） | ~40–60s |
| **832×480**（0.40MP，模板默认区） | 20 | 10.66 GiB（R2）/ — / **4m33（R2）**–9 min（R5） | ~9–10GB / ~23–25GB / ~2–3 min |
| | Turbo 8 | 10.66 GiB / — / **2m10–2m11** | ~1.5–2 min |
| | Turbo 4 | 10.66 GiB / — / **1m19** | ~50–70s |
| **864×480**（0.41MP，模板默认 0.4MP） | 20 | 11.5GB / 32GB 机可用 RAM **1.89GB**→**28GB 临界/换页** / **5m12**（R1）；15 步 ≈4–4.5 min（R8） | ~9–10.5GB / ~23–25GB / ~2.5–3.5 min |
| | Turbo 8 | — / — / ~2m30（÷2.08 `[推断]`） | ~1.5–2 min |
| | Turbo 4 | — / — / ~1m30（÷3.44 `[推断]`） | ~1–1.5 min |
| **1024×576**（0.59MP，576p） | 20 | 11.5GB / 32GB 机可用 RAM ~1.5GB（线性插值）→**28GB 换页** / **~7.5–9 min** `[推断]`（像素 ×1.42） | ~10–11GB / ~24–26GB / ~4–5.5 min |
| | Turbo 8 | — / — / ~3.5–4 min `[推断]` | ~2–3 min |
| | Turbo 4 | — / — / ~2.2–2.7 min `[推断]` | ~1.5–2 min |
| **1280×736**（0.94MP，720p 类，H3 原生网格） | 20 | 11.5–12GB / 32GB 机靠 `--lowvram` 防峰值溢出→**28GB 必换页** / **16.8 min（1006s）**（R3） | ~11GB / ~25–27GB / ~8–12 min |
| | Turbo 8 | — / — / **>650s 未完（LoRA 每步 +30–47s 开销）**（R3） | ~4–6 min |
| | Turbo 4 + EasyCache | — / — / **420s（7 min）**（R3，最快可用） | ~2.5–3.5 min |
| **1344×768**（0.98MP，768p 原生上限） | 20 | 11.5GB / 可用 RAM **1.07GB**→**28GB 换页** / **18m43**（R1） | ~11GB / ~26–28GB / ~10–14 min |
| | Turbo 8 | — / — / ~9 min（÷2.08 `[推断]`） | ~4.5–6 min |
| | Turbo 4 | — / — / **~5.4 min**（R8：3060 20步 2175s→4步 529s=8.8min 可对照） | ~3–4 min |

> **显存行为（所有档位）**：峰值 VRAM 几乎恒定在 **11.5GB 左右（头打墙）**，落不下的进 RAM——"不掉，只是慢"（R1）；R2 峰值 10.6GiB。**没有"常驻"档**：12GB 卡上 `pruned_int8` 20GB 必然 offload；只有 GGUF Q2（6.3GB）+ 无激活时可谈"部分驻留"，但激活/VAE 仍需 ~3–4GB。

### 3.2 10s（243 帧，约 5s×1.96 帧）矩阵 — 12GB 显存

> 帧数 ×1.96，注意力随序列超线性 → 取 2.0–2.4× 5s 耗时 `[推断]`。

| 分辨率档 | 步数 | A：int8 pruned 官方套（VRAM / 内存 / 耗时） | B：GGUF Q4 + 小 TE（VRAM / 内存 / 耗时）`[推断]` |
|---|---|---|---|
| **864×480** | 20 | 11.5GB / 28GB 换页 / **~11–13 min** | ~10GB / ~23–25GB / ~5–7 min |
| | Turbo 8 | — / — / ~5–6 min | ~3–4 min |
| | Turbo 4 | — / — / ~3–3.5 min | ~2–3 min |
| **1024×576** | 20 | 11.5GB / 28GB 换页 / **~15–20 min** | ~10–11GB / ~24–26GB / ~8–13 min |
| | Turbo 8 | — / — / ~7–9 min | ~4–6 min |
| | Turbo 4 | — / — / ~4.5–5.5 min | ~3–4 min |
| **1280×736** | 20 | 11.5–12GB / 28GB 必换页 / **~33–40 min** | ~11GB / ~25–27GB / ~18–25 min |
| | Turbo 8 | — / — / ~13–18 min | ~8–12 min |
| | Turbo 4 (+EasyCache) | — / — / **~15–17 min** | ~6–8 min |
| **1344×768** | 20 | 11.5GB / 28GB 换页 / **~38–45 min** | ~11GB / ~26–28GB / ~20–28 min |
| | Turbo 8 | — / — / ~18–21 min | ~9–14 min |
| | Turbo 4 | — / — / **~11–13 min** | ~6–8 min |

- **15s（362f，训练上限）**：仅有二手 12GB 记录「1344×768 R2V + Turbo ≈ 10 min」（R8，配 32GB RAM）；**28GB 内存下 15s 属高风险区**（时间/内存峰都在长板），建议用 I2V 续接（`video_minimax_h3_i2v_continuation`）拼段而非单次 15s `[官方]`。
- **4090 48GB 对照**（全驻留）：1344×768 6 步 243s（R7）；同条件 12GB offload 下 6 步约需 3–4× 时间。

### 3.3 显存 / 内存行为判读（针对 28GB 内存）

1. **显存不是"能不能"，是"慢多少"**：12GB 下 VRAM 峰 ~11.5GB 恒定；offload 每步搬运 ~21GB（int8）/ ~11.6GB（GGUF Q4）——**这正是 GGUF 在 12GB 上的真实价值：把每步搬运量砍 ~45%** `[推断]`（社区也指出 W4A8/Q4 可减少流式搬运 `[社区]`）。
2. **28GB 内存是临界**：
   - R1 在 32GB 机器上「可用 RAM 谷底」0.78–1.97GB → 对应峰值占用 ~30–31GB（含 Windows+ComfyUI 基线）。
   - R4 在 32GB 机器上峰值 31.7/31.8GB（余量 0.1GB）。
   - R6 的 3060 12GB 记录 system RAM 峰 **43.6GB**（口径未明，疑含 committed/cache）→ 无论如何远超 28GB。
   - **结论**：28GB 下跑官方 int8 全套 → 要么换页（D 盘页面文件，速度崩），要么 os error 1455 / MemoryError。**不是"绝对跑不了"，而是"必然进入换页区，且每次跑都赌"** `[推断]`。
3. **`--disable-mmap` 会让内存峰更高**：Windows 上 >10GB safetensors 走 mmap 会 access violation（issue #15424），补丁 PR #15438 后 `--disable-mmap` = 普通 read 完整读入 RAM（troubleshooting：no_mmap 读取 = 完整读入 RAM，TE 15.7 + VAE 5.8 + DiT 20.97 峰值 >32GB → 必须 `--lowvram` 按需释放）`[社区实测]`。→ **28GB 机器更应走 GGUF（可 mmap，或按块加载）**。
4. **文本编码器编码完即释放**（`--lowvram` 行为）；若 TE 与 DiT 同驻（如 Q2 档 30.9GB 组合），内存峰 = 两者之和（R4/L-Trunks：30.94GB 组合 → 峰 31.7GB）。
5. **300s 时间墙提醒**：按上述矩阵，**10s / 720p / 20 步在 12GB 上都会超过 5 分钟（单次测试时限）**——这与工程侧 §4.16 无关（外部调研），但若将来落为自动化冒烟，需拆短（5s / 480p / Turbo 4 步 ≤2–3 min 才安全）。

---

## 四、「进一步量化到 28GB RAM + 12GB VRAM 稳健级」——方案与三档建议

### 4.1 什么样的组合最稳（不换页、不 OOM）

**核心原则**：28GB 物理内存下，**常驻权重之和必须 ≤ ~22–24GB**（给 Windows/ComfyUI/torch/激活留 4–6GB）。
- 官方 int8 DiT（19.5–21）+ 官方 TE（14.6–15.7）+ VAE（3.2）= 37–40GB → **不可能不换页**。
- **GGUF Q4_K（10.6–11.6）+ 小 TE（12.2–12.65）+ VAE（3.2）= 26–27.4GB** → 常驻侧 ~24–26GB（含激活）→ **紧但可运行**（需 32GB 页面文件兜底）。
- **GGUF Q3_K_M（8.9）+ 小 TE（12.2）+ VAE（3.2）= 24.3GB** → **最稳**（常驻 ~22–23GB）。
- 进一步：Q2_K（6.26）+ Q2_K_M TE（12.2）+ VAE（3.2）= 21.7GB → 只用于验证能跑（Q2 质量差）。

**三档建议（默认机器：RTX 4070 12GB + 28GB RAM + D 盘 177GB）**：

| 档位 | 量化/文件 | 分辨率 | 时长 | 步数 | 预期 VRAM 峰 | 预期内存峰 | 预期耗时（5s） | 磁盘（套件合计） | 等级 |
|---|---|---|---|---|---|---|---|---|---|
| **保守档（稳到可当默认）** | DiT **unsloth Q3_K（8.16 GiB）/ Abiray Q3_K_M（8.9GB）**（或 Q4_K 10.64 GiB 更保画质但内存 +2GB）；TE **unsloth Q2_K_M 12.20 GiB** 或 **DHQ-11.5G_vis 12.65GB**；video VAE **int8_convrot 2.62GB**；audio VAE fp32 0.58GB；Turbo LoRA 4-step/8-step 1.82GB | **864×480**（0.4MP，16:9 模板默认） | **5s（124f）** | **Turbo 8 步**（保守可退 6 步；4 步打样） | ~10.5–11.5GB | **~22–24GB**（不换页；页面文件 32GB 兜底） | **~2–3.5 min** `[推断]` | **~26–28GB** | `[推断]` |
| **均衡档（推荐日常）** | DiT **unsloth Q4_K 10.64 GiB / Abiray Q4_K_M 11.6GB**；TE **nvfp4_awq 14.61GB（官方，兼容 CLIPLoader）** 或 **Q2_K_M 12.20 GiB**；VAE int8 2.62 + audio 0.58；**Turbo 8-step LoRA**（544p）或 4-step 768p | **864×480**（草稿/迭代）；定稿可 **1024×576** | **5s**（10s 时降到 4–6 步） | **Turbo 8 步**（8 步=甜点）；质量重跑用 20 步 | ~11–11.5GB | 配 Q2_K_M TE：~24–26GB（紧）；配官方 TE：~25–27GB（临界，需页面文件 + 关浏览器） | 864×480：Turbo8 ~2–3 min / 20 步 ~5 min `[推断]`；1024×576：Turbo8 ~3.5–4 min | **~31–34GB** | `[推断]` |
| **质量档（谨慎，慢）** | DiT **官方 pruned_int8_convrot 19.53GB**（或 **pruned_fp8_scaled** 19.52）；TE **nvfp4_awq 14.61GB**；VAE int8 2.62（或 fp16 5.21）+ audio 0.58；**Turbo 4-step v1.0 768p LoRA** 或 8-step | **1280×736** 或 **1344×768**（0.94–0.98MP，H3 原生） | **5s**（15s 仅 Turbo 4 步 + 续接） | **Turbo 4 步 + EasyCache**（7 min，最快可用）或 **20 步**（16.8–18.7 min） | 11.5–12GB | 32GB 机已临界（可用 RAM 0.1–1.1GB）→ **28GB 必换页**；页面文件 32–64GB 必须、关一切后台、`--lowvram --disable-mmap --disable-pinned-memory` | 1280×736：Turbo4+EC **~7 min**；20 步 **~17 min**；1344×768 20 步 ~18.7 min；Turbo8 >10 min | **~40–42GB** | `[社区实测]`+`[推断]` |

**磁盘预算（D 盘 177GB）**：官方 int8 套 ~39–42GB（FL2VA）+ Ref2VA 另 ~20GB；GGUF 套 ~26–34GB；LoRA/VAE 计入上表。177GB 足够放 **官方 int8 + GGUF Q3/Q4 两套 + 双 TE**（约 70–90GB），留足页面文件 64GB。

**默认档一句话**：**均衡档＝GGUF Q4_K（pruned）+ TE Q2_K_M 双 GGUF + int8 视频 VAE + Turbo 8 步 + 864×480 · 5s**（若 32GB 页面文件 + 关浏览器后仍稳，可把 TE 换回官方 nvfp4_awq 14.61GB，挂载更省心）；**质量档只在"能接受换页/等 17 分钟"时启用**。

### 4.2 社区已知的「28GB 内存也稳」的招

| 招 | 做法 | 依据 / 注意 | 等级 |
|---|---|---|---|
| **页面文件（Windows 虚拟内存）** | 取消自动管理 → D 盘（NVMe）设**自定义固定大小**：建议 **初始 32768MB / 最大 65536MB**（28GB 内存 → commit limit 60–92GB）。不要放 C 盘；改完重启生效，用 `Perfmon /res` 核对提交限制 | 1455 根因：pagefile 10.5GB → CommitLimit ~42GB 装不下 15.7+5.8+20.97；R4 机器 32GB 仅余 0.1GB 也靠它活；通用建议 16–32GB 内存设 16–32GB、视频工作流取上限 32–64GB | `[社区实测]`+`[社区]` |
| **`--lowvram`（不是 `--medvram`）** | 12GB 必带；按需加载/卸载，TE 编码完即释放 | 12GB 指南两参数缺一不可：`--lowvram --disable-mmap`；troubleshooting：MemoryError 修复=加 `--lowvram` | `[社区实测]` |
| **`--disable-mmap`（仅限官方 safetensors 套）** | 绕 Windows >10GB safetensors mmap access violation（issue #15424，需 PR #15438 补丁 / ComfyUI ≥0.31） | ⚠️ 代价：完整读入 RAM（峰值升高）→ 28GB 机器只在必须时用；GGUF 可不用 | `[社区实测]` |
| **`--disable-pinned-memory`** | 关页锁内存（pinning 占真实 RAM，RAM 压力下 pin 路径失败/级联 OOM） | 社区常见「Wan / H3 加载期崩溃」修复；先关浏览器再考虑 | `[社区]` |
| **`--reserve-vram 1.0`（或 0.8–1.2）** | 给桌面/驱动留 1GB；避免 95% 占用导致驱动降级（同任务 27min→3h 的"抽奖"） | joeygambino keepout 1GB；minimaxh3.app：别盲目叠加，遇 OOM 再逐个加 | `[社区]` |
| **`--cache-none`** | 不缓存节点输出（缓存占 RAM/VRAM） | 只在输出缓存吃内存时用；⚠️ SGLang 实验室单例：`--novram --cache-none --disable-pinned-memory` 三连叠加在 60GB 主机上「严格更糟（69.1GiB anonymous，750s）」，自适应默认才是对的 | `[社区]`+`[不确定]` |
| **`--disable-smart-memory`** | 更激进释放/卸载 | 边界型 VRAM/RAM 机器；同样别三连叠 | `[社区]` |
| **`--disable-async-offload`**（必要时） | 部分长视频/双模型场景减少异步缓冲 | 7900XTX 案例用过 `--novram --disable-async-offload --use-ck-attention` | `[社区]` |
| **环境变量** | `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True,max_split_size_mb:128` | 减少显存碎片（低配必开） | `[社区]` |
| **关浏览器/其他 GPU 程序 + 只跑单个 ComfyUI 进程** | 浏览器 1–3GB RAM 直接顶掉余量；每次测试前重启 ComfyUI（残留模型缓存占内存） | troubleshooting 明写；12GB 指南"关其他程序" | `[社区实测]` |
| **`--temp-dir D:\comfyui_temp` / 输出到 D** | 防 C 盘爆、页面文件放 D | 通用 | `[社区]` |
| **分块/低显存节点** | KJNodes `MiniMax H3 Low VRAM Attention`（head_chunks=4）+ `Chunk FeedForward`（chunks=2/4, seq_threshold=4096）；sol-attn（无损）；tiled VAE decode | 12–16GB 先试这两个再降量化；FFN 4 块 MLP 峰 8.36→3.23GiB | `[官方源码]`+`[社区实测]` |
| **文本编码器卸载/CPU** | `H3RelayTextMemory` / `H3ConditionMemoryBarrier`（采样前 offload，keep_model 保留 DiT）/ loader 设 `device=cpu` / `offload_to_cpu` / `unload_after_encode` / 远端 TE | 见 §六 | `[社区]` |
| **降分辨率优先于降帧数？不——先降时长** | minimaxh3.app："先缩时长再降分辨率"（时长按 17k+5 网格）；R1：480p 前近线性、768p 超线性 → 想快先降分辨率、想稳先缩时长 | 两者场景不同 | `[社区]` |
| **cu130 PyTorch / 依赖钉版** | `comfy-kitchen==0.2.28`、`safetensors==0.7.0`；cu128 下 int8 kernel 静默退化慢 3×（单例） | 12GB 指南 / R4 踩坑 | `[社区实测]` |
| **不要做的事** | 别用 `--highvram` / `--normalvram` 强驻留；别在 28GB 上跑官方 int8+官方 TE+fp16 VAE 单段；别把 `--disable-mmap` 与官方 int8 套叠在没页面文件的 28GB 机上 | `[推断]` |

### 4.3 页面文件推荐（28GB 内存专用）

- 位置：**D 盘**（NVMe，177GB 空闲），C 盘设「无分页文件」或极小。
- 大小：**初始 32768 MB / 最大 65536 MB**（固定 32GB 起步；跑质量档/长视频取上限 64GB）。
- 验证：`Get-CimInstance Win32_PageFileUsage`；或 `Perfmon /res` 看「提交限制」≈ 物理内存 + pagefile。
- 理由：28GB 物理 − Windows/桌面 ~5GB − ComfyUI+tortch ~2GB − 权重常驻 ~22–26GB = 物理内存必满；页面文件是唯一的"安全气囊"（R4 32GB 机剩 0.1GB 仍跑完 443s）。
- 额外：任务管理器「内存 → 已提交（Committed）」盯 X/Y；若 X 逼近 Y 然后进程死 = commit-limit kill（加页面文件/降权重）`[社区]`。

---

## 五、ComfyUI 节点 / 工作流 / 必填参数 + `--ctx-ir` / `--regenerate` 核实

### 5.1 官方模板名（Template Library > Video）

| 模板 | 系列 | 原生节点 | 备注 | 等级 |
|---|---|---|---|---|
| **MiniMax H3 T2V**（`video_minimax_h3_t2v.json`） | FL2VA | 不接关键帧的 `MiniMaxH3ImageToVideo` | 20 步默认 | `[官方]` |
| **MiniMax H3 I2V**（`video_minimax_h3_i2v.json`） | FL2VA | `MiniMaxH3ImageToVideo`（首帧/可选尾帧） | 默认 0.4MP 1:1=640×640（I2V 默认） | `[官方]` |
| **MiniMax H3 R2V**（`video_minimax_h3_r2v.json`） | Ref2VA | `MiniMaxH3ReferenceToVideo` | 参考标签 `<Picture 1>` `<Video 1>` `<Audio 1>`；4 步 turbo | `[官方]` |
| `video_minimax_h3_i2v_continuation` | FL2VA | 续接变体（空提示词） | 长片拼段 | `[官方]` |
| 多帧参考（0.34+）、Fun ControlNet Union（0.35+）、稀疏注意力/Model Attention Backend（0.35+）、FastH3（0.36+）、FastH3 OmniRef（0.43+） | — | — | 版本门槛 | `[官方]` |

### 5.2 节点名（核心）

`ResolutionSelector`（aspect / megapixels / multiple=32 → width,height）· `CLIPLoader`（type=`minimax`）· `VAELoader`（video / audio）· `UNETLoader` 或 GGUF Unet Loader · `LoraLoaderModelOnly` + `ComfySwitchNode`（turbo_mode 切换）· `MiniMaxH3ImageToVideo`（prompt / width / height / length / 可选首尾帧）· `MiniMaxH3ReferenceToVideo`（参考；ref_image_size = match/max）· `MiniMaxH3AddGuide`（任意帧锚点）· `ModelSamplingMiniMaxH3`（shift_video / shift_audio）· `KSamplerSelect` + `BasicScheduler`（res_multistep / simple）· `BasicGuider` · `EasyCache` · `Model Sparse Attention`（sol/sla/vsa）· `Model Attention Backend`（comfy kitchen attention）· `Patch Sage Attention KJ` · `CreateVideo`（fps=24）· `SaveVideo`（**codec: "auto" 0.31 必填**）· `VAEDecodeAudio`/`SaveAudioAdvanced` · 社区节点：`MiniMaxH3TurboLoRA`（larryvrh，low_vram=true）、`MiniMaxH3LatentUpscaler`（非官方，3D scale 1–4 默认 2）、`MiniMaxH3LowVRAMAttention` / `MiniMaxChunkFeedForward`（KJNodes）、`SolAttnMiniMaxH3`（ComfyUI-SolAttn_triton）、`H3ClipLoaderAny`（ComfyUI-H3-Multishot）。

### 5.3 必填/关键参数

| 参数 | 取值 / 约束 | 等级 |
|---|---|---|
| **prompt** | 文本（R2V 用 `<Picture 1>` 等标签按连接顺序引用） | `[官方]` |
| **width / height** | 32 的倍数（上限单边 16384）；**训练域 ≈1MP、短边 768、面积上限 768×1344**；超限更慢不加细节；**0.98MP→1344×768；不要选 1.0MP（=1376×768 超上限）** | `[官方]` |
| **ResolutionSelector** | megapixels 默认 **0.4** → 16:9 **864×480**；0.98 → 1344×768；aspect 16:9/9:16/1:1/21:9…；multiple 保 32 | `[官方]` |
| **duration / length** | 秒→帧：`max(5, round(s×24))` 再向上取整到 **17k+5** 网格；**5s→124f、10s→243f、15s→362f**；训练范围 ~124–362f（min 5 / max 3600 只是不报错）；模板默认 5s | `[官方]` |
| **steps** | 默认 **20**（关 Lightning/Turbo）；**turbo 开：T2V/I2V（含续接）8 步；R2V / 多帧 / Fun ControlNet 4 步**；4-step fl2va 文件 `turbo_steps=4`；可提 turbo_steps 并降 strength（如 4 步文件用 6–8 步、强度 ~0.8）；语音/音色建议 12+ 步；高频细节可到 ~50；>50 收益很小 | `[官方]` |
| **turbo_mode / turbo_steps / turbo_model_strength** | T2V/I2V 子图内；strength 1.0（最快）/ 0.75（更稳语音口音） | `[官方]`+`[社区]` |
| **cfg** | **1.0**（guidance-distilled，无负向提示） | `[社区]` |
| **sampler / scheduler** | 模板 `res_multistep + simple`（二阶多步，别拆两段）；turbo 评测常用 `euler + beta` / `euler + simple`；DMAD 4-step 用 `lcm + simple` | `[官方]`+`[社区实测]` |
| **shift** | 默认 **video 12 / audio 3**（模型定义）；FastH3 V2 模板 `shift_video 10 / shift_audio 3`；FastH3 OmniRef 12/3；4-step 768p LoRA 训练 shift 6/3；544p 8-step 训练 12/3；错配 → 网格伪影/结构崩（4 步 LoRA 配错 shift 曾出竖条纹+音频破音） | `[官方]`+`[社区实测]` |
| **seed** | 固定种子后再叠风格 LoRA 测试 | `[官方]` |
| **ref_image_size**（R2V） | `match`（OOM 时先设 match）/ `max`（短边 2048） | `[官方]` |
| **Sparse Attention** | start_percent 0.2 / end_percent 1.0（可 0.4–0.9）；tau 1.3；min_tokens 12288；sink_conditioning=`exact_kv_and_rows`；VSA keep_percent 10（FastH3） | `[官方]` |
| **VAE** | video：`int8_convrot`（快 2×，0.36+）或 fp16；audio：**必须 fp32** | `[官方]` |
| **fps / codec** | CreateVideo fps=24；SaveVideo codec `"auto"`（0.31 必填） | `[官方]`+`[社区]` |
| 进阶 | latent 放大（denoise 0.1–0.5 精修；先解音频再拼回）；2K = 原生生成后单独放大 | `[官方]` |

### 5.4 `--ctx-ir` / `--regenerate`：**本地确证无对应**

- 官方文档（local-deploy-h3，审阅 2026-08-26；中英页一致）：**「开放发布包含 H3-Base FL2VA 与 Ref2VA，不包含 H3-Context-IR 和 H3-Regenerate-2K。因此自托管 H3-Base 不能复现 MiniMax 平台完整的 Context-IR 与 2K 工作流。」** `[官方]`
- H3-Context-IR = 把自由形式多模态上下文转结构化表达（托管/API）；H3-Regenerate-2K = 用 768p 输出+原上下文再生成 2K（未开源）`[官方]`。
- ComfyUI 侧：无任何 `--ctx-ir` / `--regenerate` 参数、节点或模板；模型卡「2K」指托管步骤，不是本地 checkpoint 开关；ComfyUI 的 2K = 自行放大（latent upscaler 或外部超分）`[官方]`。**结论：本地不存在，不要再找。**

---

## 六、文本编码器：能不能「换小的」或「只加载一次常驻」？

### 6.1 ComfyUI 里 TE 是常驻还是换入换出？

- **加载一次、进程内缓存**：ComfyUI 的 `CLIPLoader` 加载后，模型对象由 model management 管理；Dynamic VRAM（stable 已上，Windows/Linux）会尽量把权重缓存在 RAM（不推入页面文件，别人要内存就立即卸载）`[官方]` ComfyUI blog（2026-03-25）。
- **但编码是每提示词一次，编码完可以/应该卸载**：默认驻留策略会"乐意"把 15GB+ 的编码器继续焐在内存/显存里 → 与 DiT 争内存；`--lowvram` 下 TE 编码完即释放（12GB 指南 troubleshooting）；`H3RelayTextMemory` 节点描述：32B TE 与 33B DiT 同时在场，默认策略不会主动卸载，「在 24GB 卡上跑不跑得完就取决于这一步交接」`[社区]`。
- **每步采样不需要 TE**：采样只吃 DiT + 条件 embedding；所以"只加载一次常驻"在技术上可行（队列里连续多条提示词时省去重载 ~30–60s+），但**代价是 RAM 常驻 12–15GB**。在 28GB 内存下：**不建议 TE 常驻**（除非走 Q2_K_M/DHQ 12GB + Q3 DiT 8.9GB = 21GB 常驻仍可行）`[推断]`。
- **TE 必须走 safetensors/GUF 专用 loader，不是普通 CLIP**：`CLIPLoader` type=`minimax`（官方）或 GGUF 的 H3 专用 loader。

### 6.2 社区做法（换小 / 卸载 / CPU / 远端）

| 做法 | 节点 / 文件 | 说明 | 等级 |
|---|---|---|---|
| **换小 TE（32B 的量化版）** | DHQ-11.5G_vis 12.65GB（官方权重、带视觉塔、有质量表）；unsloth Q2_K_M 12.20 GiB；Abiray Q4_K_M 13.58GB / int4_convrot 13.93GB | 最稳妥的"换小"——不换架构只重量化；需 H3-aware GGUF loader | `[社区]` |
| **换小架构（4B/8B）+ 投影** | `ComfyUI-GGUF-Loader`（CCTech）「Text Encoder + ClipProj Loader」：Qwen3-VL-4B/8B 投影到 5120 维（15.7GB→~5GB）；`Plato's Key`（ComfyUI-H3-Text-Encoders）任意 HF 模型 + 可选投影 | 社区节点，**画质/指令遵循无公开评测**；不进默认档 | `[不确定]` |
| **TE 跑 CPU** | `VelvetViceMiniMaxH3CLIPLoader`（device: default/cpu）；Plato's Key `encoder_device=cpu`；`offload_to_cpu=true` 默认 | 省 VRAM 但"慢得像坏了"；H3 DiT 巨大、TE 相对小 → CPU TE 是合法 VRAM 交换 | `[社区]` |
| **编码后立即卸载** | `H3RelayTextMemory`（CLIPLoader 与 text encode 之间：编码前 unload_all，编码后再 unload 含 Qwen 自身）；`H3ConditionMemoryBarrier`（采样前屏障，`keep_model` 保留 DiT） | 24GB 卡实测"无此交接会首步 OOM"；代价 unload/reload | `[社区]` |
| **远端 TE（第二台机器）** | `H3 Remote Text Encoder`（MiniMax-H3-Multishot，默认关） | 提示词送第二台 ComfyUI 编码，本机渲染卡保住内存；重复文本走本地缓存 | `[社区]` |
| **TE-Speed 缓存** | `TE-Speed-MiniMaxH3-OSS` | 小步数下不触发；组合 OOM；patch 曾崩 720p | `[社区实测]` |
| **精简 TE 文件** | Abiray `int4_convrot` 13.93GB / `nvfp4` 25.28??（Abiray 列的 nvfp4 25.28GB 疑为 int8 错标）| 按体积选 | `[不确定]` |

### 6.3 结论

1. **不能"免费"换小**：32B 是 H3 条件空间基线；能安全做的是 **32B 的重量化**（12.2–13.9GB 替代 14.6–27GB），而不是换 4B/8B。
2. **只加载一次常驻可行，但 28GB 下不建议**：常驻 TE（12–15GB）+ DiT（8.9–19.5GB）→ 只有在 **Q3 DiT + Q2_K_M TE（~21GB）** 时才放得下；否则让它在编码后卸载（`--lowvram` 或 `H3RelayTextMemory`）。
3. **不必每次生成都换入换出**：同一 ComfyUI 进程队列连续任务时，权重会缓存；只有内存压力/`--lowvram` 才会卸载。**TE 的"每提示词编码一次" vs "权重每任务重载一次"是两件事**——前者必要，后者可用缓存/常驻避免（代价 RAM）。

---

## 七、来源清单（URL + 日期 + 置信度）

| # | 来源 | 日期 | 置信度 | 用于 |
|---|---|---|---|---|
| 1 | platform.minimaxi.com / platform.minimax.cn `/docs/guides/local-deploy-h3`（及 `llms-full.txt`） | 审阅 2026-08-26；页 2026-11-17/12-13 | `[官方]` | 模板/文件/分辨率/Turbo/无 Context-IR·2K 声明 |
| 2 | docs.comfy.org/zh/tutorials/video/minimax/minimax-h3 | 2026-12-01 | `[官方]` | 精度选择/pruned/LoRA/分辨率/时长/步数/采样器/Sage/稀疏注意力/版本门槛 |
| 3 | huggingface.co/Comfy-Org/MiniMax-H3 README（rev edc77b0）+ workflow_templates r2v/i2v JSON（2026-11-21） | 2026-08-13 | `[官方]` | 文件清单、体积、nvfp4 TE 不需要 Blackwell、LoRA 体积 |
| 4 | github.com/Comfy-Org/workflow_templates `video_minimax_h3_{t2v,i2v,r2v}.json` | 2026-11-21 | `[官方]` | 节点/连线/模型链接 |
| 5 | comfyui-wiki.com/zh/news/2026-08-10-unsloth-minimax-h3-gguf | 2026-08-10 | `[社区]` | unsloth GGUF 各档体积 |
| 6 | huggingface.co/unsloth/MiniMax-H3-GGUF | 2026-12-04 | `[社区]` | 尺寸/UD 档/TE Q2_K_M·Q4_K_M/推荐 rung |
| 7 | huggingface.co/Abiray/MiniMax-H3-Pruned-GGUF（2026-08-06）；Abiray/MiniMax-H3-GGUF（2026-08-05）；ModelScope README | 2026-08 | `[社区]` | pruned/unpruned GGUF 表 |
| 8 | huggingface.co/Abiray/MiniMax-H3-Singularity(-V2)-GGUF | 2026-09-19 / 2026-10-21 | `[社区]` | Singularity 档位与微调说明 |
| 9 | github.com/shiqikuangsan31/MiniMax-H3-12GB-ComfyUI-Guide（README + docs/troubleshooting.md） | 2026-08-10 / 实测 08-11 | `[社区实测]` | 12GB 实测表/启动参数/加速结论/1455·mmap·MemoryError 根因 |
| 10 | github.com/L-Trunks/ai-film-skills `docs/minimax-h3-local-deploy.md` | 2026-08-05 | `[社区实测]` | 12GB 443s、内存 31.7/31.8GB、内存账、帧网格源码 |
| 11 | zenn.dev/nekod/articles/c557520d347256 | 2026-08-18 | `[社区实测]` | RTX 4070 12GB 各分辨率/时间/VRAM/RAM 谷底 |
| 12 | github.com/sepiablue-ai/minimax-h3-turbo-lora-benchmark | 2026-08 | `[社区实测]` | RTX 4070 576×832 124f：20/8/4 步、10.6GiB |
| 13 | github.com/wildminder/awesome-minimax-H3（`guides/minimax-h3-performance.md` + README quants） | 2026-08-03 起 | `[社区]` | 汇总性能/档案/量化表/INT4·W4A8 体积 |
| 14 | minimaxh3.app/zh/posts/minimax-h3-vram-requirements（2026-09-05）、minimax-h3-turbo-lora-speed（2026-09-05/09-18）、minimax-h3-local-comfyui（2026-08-02） | 2026-09 | `[社区]` | 显存档位/量化选择/加速手段/磁盘 |
| 15 | huggingface.co/lilcheaty/MiniMax-H3-NVFP4 README | 2026-08-04 | `[社区]` | NVFP4 12.5GB/11.9GB staged/1.90 s/it/Blackwell 声明 |
| 16 | huggingface.co/joeygambino/MiniMax-H3-encoder-GGUF + MiniMax-H3-Multishot-Workflow（2026-08-26） | 2026-08 | `[社区]` | TE GGUF mmproj/H3 loader 缺陷/卸载代码/H3ConditionMemoryBarrier 等 |
| 17 | huggingface.co/pottokao/MiniMax-H3-TextEncoder-16GB-GGUF（DHQ 11.5G_vis 12.65GB） | 2026-12（?) | `[社区]` | 最小带视觉塔 TE、_vis 文件要求 |
| 18 | genvidkit.com/blog/minimax-h3-gguf（2026-10-08；HF API 2026-10-09） | 2026-10 | `[社区]` | city96 loader 缺 H3 架构、3060 12GB 峰 11,649MiB VRAM + 43,587MiB RAM |
| 19 | minimax3.com/zh/blog/minimax-h3-turbo-steps（2026-08-14）；drbaph/MiniMax-H3-Turbo-Lora-ComfyUI（2026-09-12） | 2026-08/09 | `[社区]` | 4/6/8 步共识、LoRA 强度/调度器 |
| 20 | huggingface.co/FastVideo/* + hao-ai-lab/FastVideo（README 2026-09-15）+ github.com/xm6018924/BSAI-ComfyUI-FastH3 | 2026-08-27 ~ 12-01 | `[社区]` | FastH3 4步/8步V2/Omni、体积、shift、VSA |
| 21 | docs.sglang.io/cookbook/diffusion/MiniMax/MiniMax-H3 | 2026-11-21 | `[社区]` | 12GB 路径说明、`--novram --cache-none --disable-pinned-memory` 叠加拿反效果 |
| 22 | github.com/kijai/ComfyUI-KJNodes `nodes/minimax_nodes.py`（2026-09-05）+ T8mars H3_MEMORY_NODES_EXP（2026-08-04）+ star7code chunk（2026-06-13）+ lcz.me/topic/2920（2026-11-07） | 2026 | `[社区]`/`[源码]` | Low VRAM Attention/Chunk FFN、FFN 峰 8.36→3.23GiB、7900XTX 实测 |
| 23 | comfy.icu 节点页：H3RelayTextMemory（2026-10-17）、H3ConditionMemoryBarrier（2026-09-22）、VelvetViceMiniMaxH3CLIPLoader（2026-09-05）、PlatosKeyHFTextEncoderLoader（2026-12-06）、JR_H3_UnifiedAccelerationV2（2026-12-08） | 2026 | `[社区]` | TE 卸载/CPU/远端、统一加速顺序（KJ Sage→LowVRAMAttn→ChunkFFN→Sol） |
| 24 | huggingface.co/joeygambino/MiniMax-H3-Multishot-Workflow（commit 2026-08-15/26） | 2026-08 | `[社区]` | low_ram_master、driver headroom 1GB keepout、长链内存 |
| 25 | blog.comfy.org/p/dynamic-vram-in-comfyui-saving-local（2026-03-25）；renderbob.ai/why-comfyui-runs-out-of-memory（2026-08-20） | 2026 | `[官方]`/`[社区]` | Dynamic VRAM 缓存/不页面化；pinned memory 崩溃修复 |
| 26 | 页面文件类：CSDN 166978509（2026-09-30）、php.cn/faq/3350507（2026-10-28）、developer.aliyun.com/article/1772206（2026-10-18）、HF John6666/forum3 comfyui_ksampler_crash_1 | 2025-12 ~ 2026-10 | `[社区]` | Windows commit limit、pagefile 大小、BlockSwap 需 32–64GB 页面文件 |
| 27 | github.com/neng320/minimax-h3-local-deployment（2026-08-07） | 2026-08-07 | `[社区]` | 16GB 手册、cu130 收益、TE 选 nvfp4 理由 |
| 28 | github.com/zhenhanchen1-cyber/minimax-h3-nvidia-uncensored（2026-10-13 4090 48GB 实测） | 2026-10-13 | `[社区实测]` | 4090 48GB 各分辨率 4/6 步耗时（比例外推） |
| 29 | github.com/fengyungithub/dsh-short-video-studio `docs/minimax-h3-acceleration-lora.md`（2026-08-24） | 2026-08-24 | `[社区]` | LoRA 硬约束（shift/步数/采样器）、sm80 判定、RTX 4070 基准复述 |
| 30 | lcz.me/topic/3675（Tela v0.5.1，2026-12-07） | 2026-12-07 | `[社区实测]` | 非 ComfyUI 备选引擎：RTX 4070 12GB INT4 W4A8 5s=104.5s / 15s=344.3s |
| 31 | ai-indeed.com/encyclopedia/29228（2026-08-06）；hellogen.ai（2026-09-19）；artokun/comfyui-mcp commit（节点图+T2V 子图） | 2026 | `[社区]` | 3060 12GB 8–10min、节点图 |
| 32 | 官方 issue 引用：Comfy-Org/ComfyUI #15424（mmap）、PR #15438、#15529（Comfy Kitchen int8）、#15665（0.32→0.33 性能回退） | 2026 | `[官方-二手]` | 踩坑根因 |

---

## 八、不确定项 / 冲突项（实施前必须自测核对）

1. **28GB RAM 无直接实测**：所有 12GB 记录的 RAM 都是 32GB（或未报）；28GB 的"临界/换页"是 `[推断]`。首跑务必开任务管理器看「已提交（Committed）X/Y」与磁盘换页。
2. **耗时冲突**：864×480/5s/20 步：R1=5m12（4070 暖）vs R5「3060 接近 5 分钟」vs「3060 832×480 8–10 分钟」；1280×736：R3 20 步 16.8min vs R1 1344×768 18.7min（同量级）。差主要来自 RAM/磁盘/ComfyUI 版本/是否暖机/是否 `--lowvram`。
3. **SageAttention 在 12GB 上到底是快还是慢**：R3 实测慢 2.5–3×（额外显存→加重 offload）vs minimaxh3.app「12GB 约省 30%」——**冲突**；minimaxh3.app 又说 30 系上 Sage 失败改用 SDPA（单例）。12GB 上建议先不装 Sage，改试 sol-attn（无损）。
4. **EasyCache × Turbo LoRA 能否并用**：R3 用「Turbo 4 + EasyCache = 420s」vs awesome「Cannot combine with Turbo LoRAs（skipped steps）」——冲突；R3 明确是实测。
5. **GGUF 加载器**：GenVidKit 称 city96 ComfyUI-GGUF 无 H3 架构（需 fork/patch）；ComfyUI Wiki/unsloth/Abiray 说标准加载器可。**装好后先跑一次 GGUF 冒烟**（看是否报 `Unexpected architecture type` / adaln dtype 崩）。
6. **GEMM 文本编码器 GGUF**：中文仓库（2026-10-13 真机）称「GGUF TE 全部缺 mmproj 视觉塔，`ClipLoaderGGUF` 即崩」；joeygambino/pottokao 称带 mmproj sidecar + H3 专用 loader 可用——**取决于 loader 与文件版本**；I2V/R2V 需要视觉塔（文本-only 会忽略参考图）。
7. **体积口径**：19.53 vs 20.97/21 GB（pruned int8）、14.61 vs 15.69（nvfp4_awq）、4.85 vs 5.21（video VAE fp16）、13.58 vs 18.2（TE Q4_K_M）、int4_convrot 11.3 vs 15.67——GB/GiB/repack/不同仓库起点（pruned vs full）所致，按 HF API 实际字节为准。
8. **质量基准空白**：MiniMax / Comfy 未发布任何 H3 量化质量基准；"Q4 细节软、Q2 崩运动、NVFP4 有可见损失、4 步音质差"均来自作者自述/社区主观；DHQ 有 FL2VA/Ref2VA 两列量化损伤表（未抄入，实施前可读 pottokao 页）。
9. **未证实/未找到**：H3-Tiny 不存在；"FreeVideo" = FastVideo/FastH3（语境推断）；Plato's Key / ClipProj 的 4B/8B 替换画质无评测；P-H3-Image 4B TE 仅 H3-Image 线；Turbo-SLA 在 SM89（4070）上的可用性未实证。
10. **模板/版本漂移**：ComfyUI 0.30→0.43 迭代快（0.30 T2V/I2V/R2V、0.31 codec auto、0.34 多帧、0.35 稀疏/注意力后端、0.36 FastH3 + int8 VAE 2× 解码、0.43 FastH3 OmniRef）；issue #15665：v0.32→0.33.1 在 5070 Ti 1280×736 上曾慢 4 倍（26min→2h）——**装最新稳定版并核对是否回落**。
11. **`--disable-mmap` 与 GGUF**：GGUF 走 gguf 库加载（是否 mmap 未核实）；若 28GB + 官方 int8 套，`--disable-mmap` 会把 20GB 完整读入 RAM → 无 32GB 页面文件必 1455。
12. **28GB 机器首次落地建议**：先跑 **保守档（Q3_K_M + Q2_K_M TE + 864×480·5s·Turbo 8 步）**，记录 `nvidia-smi` 峰值、任务管理器 committed 峰、耗时；稳了再逐项升（Q4 → Q4+官方 TE → int8 官方套 → 1024×576/720p）。每次只改一个变量。

---

*文末：本笔记为外部调研汇总（只读检索 + 单文件写入），所有耗时均来自第三方设备与日期，未见本机实测；`[推断]` 部分不得作为验收判据，需按 §八-12 逐项自测。*
