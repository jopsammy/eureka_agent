# DECISIONS.md · media-modules 人类冻结决策清单（D-1 … D-12）

> **性质**：仓内**可引用的决策原文留痕**（对照物）。四锚中「人类决策 N」一律指本文件 `D-N`。
> **日期**：2026-12-15 ｜ **来源**：人类在本任务（media-modules 规划）下达的「已冻结的人类决策（必须照此写，不要重新讨论）」12 条；由主线程转述、规划子代理抄录。
> **可靠性声明（R2 S2-9 补）**：本文件是**主线程转述件**（人类原始文本不在仓内）→ 「逐字」**仅指与主线程转述一致**，不能独立验证与人类原话逐字相同；四锚引用属「基于转述件」。人类可在 `[V]` 时核对/订正（订正 = 追加 `D-Na` 行，不覆写原文）。
> **边界**：本文件**只**承载决策原文与引用索引；**不是**规划结论，**不改**任何 research 其它文件；追加-only（修订 = 新增 `D-Na` 行，不覆盖原文）。
> **复算**：`python -c "t=open('.eureka/specs/media-modules/research/DECISIONS.md',encoding='utf-8').read();print(sum(1 for l in t.splitlines() if l.startswith('### D-')))"` → 期望 `12`。
> **审议状态**：冻结（人类已下）；本文件不发放闭合。

---

## 一、决策原文（主线程转述件；与转述一致，D-1 … D-12）

### D-1
1. **目标**：本仓构筑 生图/视频/音乐 三个本地生成模块，形态对齐 `D:\eureka_agent\宣传模块`：`adapters/` 三适配器 + 共享 core + 参数引擎；CLI 一条命令；`--json` 单行契约；退出码 0/2/3/4/5/6/7；`--dry-run` 零成本；`--quiet`；`--async` + `query/list/download/delete`；原子落盘 + sha256 + 默认不覆盖；docs 五件套 + `tests/test_offline.py` + `out/` 证据；仓库根 `README.md`（按宣传模块 README 的 10 节组织方式，让其他 agent 只读 README 即可调度）。区别：基座全在本机 RTX 4070 12GB 上跑（Windows，28GB RAM，D 盘 177GB，C 盘仅 20.6GB）。

### D-2
2. **引擎**：ComfyUI Windows Portable（cu130/py3.13）装在本仓（如 `engines/comfyui/`）——唯一 GPU 引擎；单实例 + 多 workflow（不建多实例）；单队列串行；`127.0.0.1:8188`；`--disable-auto-launch`、`--reserve-vram 1`；模型/输出/临时目录指到本仓（`--base-directory` / `--extra-model-paths-config` / `--output-directory` / `--upload`? 以 H 篇 §10.2 核实的参数名为准）。**所有缓存（HF_HOME 等）与 Windows 页面文件都放 D 盘**（人类已授权：页面文件 D 盘固定 32–64GB 作为前置步骤，属系统改动、需留痕）。旧 `D:\aki-sd-webui` 目录保留不动；其既有资产**复制**进本仓（见 6）。

### D-3
3. **视频：MiniMax H3-Base FL2VA（开放权重）为唯一首期基座**（Wan 2.2 等不进首期）。三档（人类要求量化/分辨率做成参数）：
   - `safe`：DiT GGUF Q3_K/Q3_K_M（8.2–8.9GB）+ TE Q2_K_M 12.2GiB 或 DHQ-11.5G_vis 12.65GB + video VAE int8 2.62GB + audio VAE fp32 0.58GB + Turbo 8步；864×480 · 5s；预期内存 ~22–24GB，不换页，~2–3.5min（推断）
   - `balanced`（默认）：DiT GGUF Q4_K / Q4_K_M（10.6–11.6GB）+ 小 TE（12.2–12.65GB，同上）+ 同 VAE + Turbo 8步；864×480（定稿 1024×576）· 5s；内存 ~24–26GB，~1.5–3min（推断）
   - `quality`：官方 pruned int8_convrot 19.5GB + nvfp4_awq TE 14.6GB + 同 VAE + Turbo 4步+EasyCache（或 20 步）；1280×736 / 1344×768 · 5s；32GB 机实测 7min（Turbo4+EC）/16.8–18.7min（20步）；28GB 必换页（需页面文件 + 关浏览器 + `--lowvram` 或 `--reserve-vram`）
   - 参数：`--tier {safe,balanced,quality}`（预设）+ 细调 `--dit-quant {q3,q4,int8,fp8}` + `--te-quant {q2k,dhq,nvfp4,int8}` + `--resolution {480p,576p,768p,WxH}`（480p→864×480、576p→1024×576、768p→1344×768/1280×736）+ `--duration {5,10,15}` + `--steps {4,8,20}` + `--turbo on|off` + `--easycache on|off` + `--seed`
   - **本地不存在**（仅 API）：H3-Context-IR、Regenerate-2K → 适配器若被请求须显式 rc=2 报错，不静默缺。Ref2VA 为可选未装（另 ~20–40GB）。本地 H3 原生带 32kHz 立体声音频（不可关闭）。

### D-4
4. **视频超分（新增能力）**：`media_video.py upscale` 子命令。三档：`fast`=ffmpeg lanczos；`std`（主推）=FlashVSR v1.1（Apache-2.0，~3.5GB，12GB 实测 124帧 2x≈56s）；`hq`=SeedVR2 3B INT8/FP8（Apache-2.0，ComfyUI 原生）。参数 `--tier fast|std|hq`、`--scale 2|4` 或 `--target-long-edge N`、`--input FILE`、`--out`；H3 输出带音频 → 用 ffmpeg remux 保留原音轨（`-map 0:v:0 -map 1:a:0 -c:v copy -c:a copy`）；注意 SeedVR2 帧数 4n+1（124→pad→裁回）、FlashVSR ≥21 帧、fps 24。

### D-5
5. **音乐：MiniMax Music 3（开放权重，人类指定）**；三档：
   - `safe`：GGUF DiT Q4_K_M 1.49GB + 官方 pruned int8 TE 9.2GB + DAV 0.217GB；≤90s；内存 16–20GB；60s≈1.8–2.6min（推断）
   - `balanced`（默认）：官方 INT8 三件套 11.9GB + tiled_decode on；≤120s；内存 18–23GB；60s≈1.6–2.4min、120s≈3.2–5min（推断）
   - `quality`：INT8 套 + 长歌 120–300s（tiled 必开）；内存 21–26GB；300s≈9–15min（推断）
   - 参数：`--quant {int8,gguf_q4,fp16}`、`--te-quant {int8,bf16}`、`--duration {30,60,120,300}`、`--tiled-decode on|off`、`--steps 30`、`--cfg 1.7`、`--ar-cfg`、`--top-k`、`--seed`、`--instrumental`、`--lyrics-file`、`--caption`
   - 本地无云端 `cover/preprocess/lyrics` 对应 → 显式 rc=2

### D-6
6. **生图「引擎档位」**（`--engine` 选档；每档=workflow 模板+权重组+默认参数+兼容域）：
   - `sdxl_illustrious` / `sdxl_wai` / `sdxl_realvis`：**fp16 不量化**；参数 28步/cfg5/euler_ancestral 或 RealVis 6步/cfg1.5/dpmpp_sde/karras；1024×1024；4080 耗时 9–10s / 3–4s `[疑笔误：本机为 RTX 4070；四锚按 4070 读——H §0-4 的 9–10s 实测即 4070 口径；原文保留不改]`
   - `zimage_turbo`：默认 `int8_convrot` 6.2GB + `qwen_3_4b_fp8_mixed` 5.63GB + VAE 0.32GB；量化选项 `int8`(默认) / `bf16` / `gguf_q5` / `gguf_q4`；8步/cfg1.0/res_multistep+simple/shift3/1024²；15–30s；禁 `--use-sage-attention`
   - `--resolution` 预设 + 自定义 `WxH`；`--hires {none,1.5x,2x,esrgan_x4}`；`--lora name:weight`（repeatable，引擎域校验：SDXL LoRA ↔ SDXL 引擎，Z-Image LoRA ↔ zimage_turbo）
   - 可选未装（写进 spec 的「非首期」）：qwen_image_2512、moss_image
   - 图片超分 `media_image.py upscale`：`fast`=既有 ESRGAN 家族（4x-AnimeSharp/ESRGAN_4x/RealESRGAN_x4plus/anime_6B/SwinIR_4x，0 新增磁盘）；`std`=SeedVR2 3B INT8/FP8（4.0GB）；`hq`=Z-Image-Turbo 2K upscaler（RealESRGAN 预放大 + Z-Image denoise 0.33）；参数 `--tier` `--scale` `--target-long-edge` `--input`

### D-7
7. **既有 SDXL 资产复制入仓**（不 junction、不移动源）：按 H 篇 §11.6「必需集」= 25,861,543,697 B（24.09 GiB）复制（3 个 SDXL ckpt + sidecar + 10 组 LoRA 含 json/png + 2 个 SD1.5 VAE + controlnet++ union sdxl promax + 6 个放大模型），保留原名与中文/空格；不复制 anything-v5 与 14 个 SD1.5 ControlNet（9.42GiB，留 Aki）；生成 `MANIFEST.json`（路径/字节/sha256）。

### D-8
8. **适配器契约**：沿用宣传模块 `--json` 稳定契约字段（`ok/capability/command/endpoint/model/cost/elapsed_s/files[{path,bytes,sha256}]/task_id/status/error/raw_keys` + add-only `gpu_seconds/vram_peak_mb/device`）；`cost.cny=null`、`basis="本机推理：无 API 费用"`；`family` 本地为 `"L"`；退出码 0/2/3/4/5/6/7 本地映射（参数越界=2、后端崩溃/任务 failed/0字节=4、超时=5、写盘失败=6、VRAM不足/队列满/并发超限=7）；生成 POST 禁自动重试；`task_id` 保留但语义=本地 job id；**跨三模块单一 GPU 串行锁 + job 台账**（防并发 OOM）；`--poll-interval` 默认 1–2s；`--deadline` 按档位标定；`--dry-run` 零成本；`--params-file`/`--extra-json`；`--log-file` JSONL（遮蔽）。

### D-9
9. **法律/许可义务写进红线**：H3 Community License（年营收 <$20M 可商用；排除 US/EU/UK/KR；商用 UI 须展示 "MiniMax H3"；禁拿输出训其它模型）；Music3 Community License（可商用；商用 UI 必须展示 "MiniMax-Music3"；>$20M 需书面授权）；Z-Image / Wan / ACE-Step 等 Apache/MIT；存量 SDXL 与 LoRA 的商用许可是待核项（写入 checklist 重开条件/待核清单）。

### D-10
10. **资源与纪律**：spawn 前 `avail ≥ 6144MB`（目标 8192）；单任务串行；`≤5min 单次测试` 硬上限——所以**首期冒烟必须选能 ≤5min 的配置**（视频 864×480 5s Turbo 4–8 步 / 音乐 30s / 生图 1 张）；长任务属 DUT 工作负载用 `--deadline`（默认视频如 1800s、音乐 1200s，由 planner 定），超时 rc=5 保留 job id。多开/共享面按 AGENTS §4.15（本仓为独立目录，无跨支线共享面，写明）。

### D-11
11. **磁盘预算**：首期基线 ~84GB（SDXL 复制 24 + Z-Image 12 + Music3 12 + H3 均衡 28–30 + ComfyUI 6）+ 超分件（FlashVSR ~3.5 + SeedVR2 3B ~4）+ 页面文件 32GB → ~123GB / 177GB；质量档 H3 官方 int8 套（+34GB）与 Ref2VA、Qwen 等列为「按需追加」。

### D-12
12. **文档落点**：仓库根 `README.md`、`docs/00_shared.md`、`docs/00_{image,video,music}_spec.md`、`docs/0{1,2,3}_{image,video,music}_adapter.md`、`docs/04_smoke_evidence.md`、`tests/test_offline.py`、`out/`、`adapters/`、`engines/`、`assets/models/`。这些目录目前都不存在——规划里要列为首批创建任务。

---

## 二、引用索引（四锚 → D-N 落点）

| D | 被引用于（四锚/note） | 备注（执行期口径） |
|---|---|---|
| D-1 | `spec.md §一`、`§六`、`§八` | 形态对齐宣传模块；`--json`/退出码/`--async` 面 |
| D-2 | `spec.md §五`、`§3.1`、`§3.3`（R2）、`tasks.md` N2/N3 | flag 名以 H §10.2 核实为准（`--upload` 项由 H §10.2 真名替代：`--input-directory` / `--models-directory` 等） |
| D-3 | `spec.md §7.1`、`§六.5`、`§3.3` | H3 三档与参数；`quality` 按需追加 |
| D-4 | `spec.md §7.4`、`§六.6`、`§3.3` | 视频超分三档；**D-4 的 `hq` = SeedVR2 3B（I 篇的 `std-HQ`）**；I 篇的 `hq`（SeedVR2 7B FP8）未采纳（见 `spec.md §7.4` 注） |
| D-5 | `spec.md §7.2`、`§六.7` | 音乐三档；`--te-quant bf16` 本机禁用（G §4.2-2）；G 篇 `safe/std/hq|max` → 本仓 `safe/balanced/quality` |
| D-6 | `spec.md §7.3`、`§六.3`、`§六.4` | 引擎档 + 图片超分三档（**含 4080 笔误 → 见 D-6a**） |
| **D-6a** | `spec.md §7.3`、`note.md §五 U-10`、`checklist.md §四 #8` | **D-6 订正**：经人类 2026-12-15 确认，D-6 中「4080 耗时 9–10s」应为「**4070**」（转述笔误）；**原文 D-6 不改**；`### D-` 计数 = 13 |
| D-7 | `spec.md §二 C2`、`tasks.md` N4 | 必需集 25,861,543,697 B / 42 文件 |
| D-8 | `spec.md §6.8`、`§6.9`、`§6.10` | 契约字段 / 退出码 / GPU 锁 + job 台账 |
| D-9 | `spec.md R1`、`checklist.md §一 C9`、`§五 T-1` | 许可义务可复算断言落 `docs/compliance.json` + `scripts/check_compliance.py`（N13） |
| D-10 | `spec.md R5/R6`、`topology.md §七 S6/S7` | 资源门 / ≤5min / `--deadline` 默认值（视频 1800、音乐 1200、生图 300） |
| D-11 | `spec.md §十 重开条件 2`、`topology.md §八 H14`、`§九`、`checklist.md §五 T-9` | 预算口径按 `topology.md §八 H14` 统一（含超分只计一次）；`d_free_gb ≥ 145` |
| D-12 | `spec.md §八`、`tasks.md` N1/N13 | 文档落点 + 首批创建任务 |

---

## 三、变更区（append-only）

| # | 日期 | 变更 | 依据 |
|---|---|---|---|
| 1 | 2026-12-15 | 新建：抄录人类冻结决策 D-1…D-12 原文 + 引用索引（GN-004 R1 H-3 修正） | `research/R1_gn004_review.md` H-3；人类决策原文（主线程转述） |
| 2 | 2026-12-15 | **draft-3（GN-004 R2 S2-9）**：首部加「可靠性声明：主线程转述件」；D-6 的「4080」原文保留 + 加 `[疑笔误：本机 RTX 4070]` 标注；其余原文未动；条目数仍 12 | `research/R2_gn004_review.md` S2-9 |

---

## 四、D-6a 订正条目（append-only；2026-12-15 人类 [V]）

### D-6a

经人类 2026-12-15 确认：**D-6 中「4080 耗时 9–10s / 3–4s」应为「4070」**（RTX 4070 12GB），属主线程转述笔误。

- **原文 D-6 不改**（append-only 留痕；其行内 `[疑笔误：本机 RTX 4070]` 标注保留）。
- 四锚一律按 **4070** 读（与 H §0-4 的 4070 实测 9–10s 同口径）。
- 本订正**不改变** D-6 其余内容（引擎档/参数/量化/超分参数均不变）。
- 复算：`### D-` 行计数 = **13**（D-1..D-12 + D-6a）。
| 3 | 2026-12-15 | **D-6a 追加（人类 [V] U-10 = 订正确认 4070）**：文末新增 `## 四、D-6a 订正条目` + `### D-6a`（D-6 的「4080」应为「4070」，属转述笔误；原文 D-6 不改）；引用索引增 D-6a 行；`### D-` 计数 12 → **13** | 人类 [V] 2026-12-15（U-10 已裁：确认 4070） |
