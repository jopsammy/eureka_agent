# R1 · GN-004 独立观察与反馈（T1 规划审查）— media-modules 四锚草案 draft-1

> **审查者**：GN-004（独立观察者，无知之幕；非实现线程，未参与规划）
> **触发类型**：T1（四锚草案落盘后、提呈人类 [V] 前）
> **审查仪器**：`G3-gn004-eurekaspec-review`（按名点名加载）+ `references/判据执行卡.md` + `references/探针协议卡.md`
> **审查日期**：2026-12-15
> **本文件是唯一产出**；未修改四锚或任何其它文件（写边界已遵守）。
> **不发放「通过」**：本文件只给观察与反馈；闭合权在人类 [V]，GN-004 反馈仅为输入。

---

## 一、审查对象

| 件 | 路径 | 状态 |
|---|---|---|
| 定形面 | `.eureka/specs/media-modules/spec.md`（366 行） | draft-1 |
| 结构面 | `.eureka/specs/media-modules/topology.md`（280 行） | draft-1 |
| 执行面 | `.eureka/specs/media-modules/tasks.md`（209 行） | draft-1 |
| 证据面 | `.eureka/specs/media-modules/checklist.md`（150 行） | draft-1 |
| 交接件 | `.eureka/specs/media-modules/note.md`（146 行） | draft-1 |
| 背景对照 | `.eureka/specs/media-modules/research/**`（14 件） | — |

---

## 二、读取实体（本审查实际读过的文件；不得以「已读全部」代替）

**四锚 + note（全文逐行）**
- `.eureka/specs/media-modules/spec.md` L1–366
- `.eureka/specs/media-modules/topology.md` L1–280
- `.eureka/specs/media-modules/tasks.md` L1–209
- `.eureka/specs/media-modules/checklist.md` L1–150
- `.eureka/specs/media-modules/note.md` L1–146

**审查仪器 / 规划规范（全文）**
- `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md`（经 `skill` 工具加载）
- `.eureka/skills/G3-gn004-eurekaspec-review/references/判据执行卡.md`（99 行）
- `.eureka/skills/G3-gn004-eurekaspec-review/references/探针协议卡.md`（83 行）
- `.eureka/skills/X4-kongming-spec-forge/SKILL.md`（135 行）
- `.eureka/skills/X4-kongming-spec-forge/references/四锚规范.md`（105 行）
- `.eureka/skills/X4-kongming-spec-forge/references/拆点与拓扑.md`（110 行）
- `.eureka/skills/X4-kongming-spec-forge/references/自检视图.md`（91 行）

**research（按需核对数字）**
- `research/LEDGER.md`（全文 18 行）
- `research/F_video_h3_quant_matrix.md` L1–60、L214–344（§〇 TL;DR、§四 三档、§五 参数、§六 TE）
- `research/G_music_m3_quant_matrix.md` L1–40、L160–265（§一 TL;DR、§四 三档、§五 参数）
- `research/H_image_engine_tiers.md` L1–30、L60–235、L286–455、L453–573（§0/§2–§4/§6/§9/§10/§11）
- `research/I_video_upscale.md` L1–140（§〇、§一、§二、§三）
- `research/J_image_upscale.md` L1–40、L124–174（§0、§3、§4.1–4.2）
- `research/A_promo_module_surface.md` L485–526（§7.3 退出码映射）+ grep 命中若干行

**结构与存在性枚举（工具侧实测）**
- 仓库根 `list`：**只有 `.eureka/`**（无 `current-note.md`）
- `.eureka` `list`（2 层）：`specs/` 下仅 `media-modules/` + `.gitkeep` → **`_template/` 确认不存在**；`documents/` 仅 `.gitkeep`
- `.eureka/specs/media-modules` `list`（2 层）：5 件 md + `research/` 14 件（A–J、G_tiers、LEDGER、V1、V2）

**运行信号**：无（规划产物，本无可运行实体；本审查不产生运行证据）

---

## 三、核心证据（逐判据 + 探针 + 数字对账）

### 3.1 组织审查发现表

| 判据号 | 发现 | 分级 | 证据 | 建议 |
|---|---|---|---|---|
| **SP-01** | 判据↔节点双向映射**无漏无余**。逐条反查：C1→N2,N3｜C2→N4,N5｜C3→N6,N7,N9,N10,N11｜C4→N7,N9,N10,N11,N12｜C5→N8,N12｜C6→N12｜C7→N9,N10,N11,N14,N15,N16,N17｜C8→N1,N13,N17｜C9→N6,N13｜C10→N9,N10,N11,N12｜G2→N18；18 个节点每点 ≥1 条，tasks.md §二「承载判据」列与之一致 | 通过 | `topology.md:78-95`、`tasks.md:37-83`、`spec.md:42-54` | — |
| **SP-02** | 18 点均有可机判闭合信号；未见「无法独立判定」的假点。N5（5 个模型家族 ~62GB 下载）偏粗，但自成一叶且判据可机判 | 通过（观察：N5 过粗） | `topology.md:55-74`、`checklist.md:38-57` | 若 N5 首次下载出现多次重试，可拆家族子点（追加批） |
| **SP-03** | 三向映射（判据 / 任务 / 节点）一致，无漏。**偏（承载语义）2 处**：C7→N9,N10,N11（其实 N9–N11 的闭合信号只到 dry-run，不含真机冒烟，C7 的判定证据在 N14–N17）；C9→N6（N6 闭合信号不含任何许可文本，「输出侧展示字符串」落在 core 与否未声明） | **偏 → SOFT（S-3）** | `topology.md:88,90`、`topology.md:62,65-67`、`checklist.md:45,48-50` | 映射表加「直接判定 / 前置支撑」列；或在 N6/N9–N11 闭合信号中补上对应条文 |
| **SP-03（附）** | **C3 引用不存在的章节**：`spec.md:46` 写「字段全集 = §五.3 声明字段」，但 `spec.md` 无 §五.3（§五 是系统架构文字图）；字段定义实在 §6.8（`spec.md:200-210`）。同文件 `topology.md:62` 已正确引 §6.8 → 两处不一致 | **HARD（H-2）** | `spec.md:46`、`spec.md:200-210`、`topology.md:62` | C3 改引 §6.8（见 H-2 的完整修正） |
| **SP-04** | **PR-01 抽样重入：绿**。以无上下文新会话（`ses_e3rh6ipduoue7375bacbahny`，首轮输入仅含「你是新会话 + 5 件路径 + 三问」，未带任何原上下文）抽 N2 / N5 / N12 / N15 / N17 / N18（6/18 = 33% ≥ 30%，含全部高风险点 [V]/下载/通道 A 门/真机/收口/G2）逐点问三问：6 点三问**全部答出**，且答案与锚点一致（状态=未闭合（未开始）；接续入口=note §六 + 各自行；依据引到 C 判据 / 依赖边 / 调度 S 号 / D-xx） | **通过**（红先证未证，见探针表） | 探针记录见 §3.2 | — |
| **SP-05** | 11 条判据（C1–C10 + G2）**均挂了证据形态 + 落点 + 复算命令**，无「执行者声明」充当证据。**但 C3 的复算命令只验 §6.8 的 19 个字段名中的 19 个自选子集**：`checklist.md:24` 的 `need` 集缺 `task / usage / partial / retries / tier / preset / dry_run / job_dir`（§6.8 共 26 项）；缺这 8 项时代码仍打印 `[]` → 判据条文「缺一不得」不被证据约束 | **HARD（H-2）** | `checklist.md:24` vs `spec.md:203-209` | 见 H-2 |
| **SP-05（附）** | 多条复算命令以**未冻结的 JSON 形状**为前提：`checklist.md:22` 假设 `N3_engine.json` 有 `cmdline` / `system_stats.system.comfyui_version` 键；`:23` 假设 `MANIFEST.json` / `DOWNLOADS.json` 顶层键为 `files`；`:26` 假设 `job.json` 有 `task_id` 键——而 `spec.md:231` 的 job.json 字段表**没有** `task_id`（目录名才是 task_id） | **SOFT（S-4）** | `checklist.md:22,23,26`、`spec.md:231` | 冻结最小 schema 样例，或改命令（如 `os.path.basename(os.path.dirname(x))`） |
| **SP-06** | 假设清单区分「已验证 / 推断 / 待核」（H1–H14），重开条件 6+7 条在案且可触发；**未发现推断参与合并/拆分**（H6/H7/H13/H14 只进默认档与重开条件；拆分依据是交付物与写面，非推断）。**小瑕**：`tasks.md:189` 记「已验证 5 / 推断 6 / 待核 3」，实际 H8「部分社区实测」、H9「社区+推断」、H13「社区实测+推断」、H14「推算」等级字样不齐，6/3 的算法不可复算；spec §十 另用 A1–A12 编号（合并中省略 H13/H14） | **SOFT（S-12）**（缺重开条件才 SOFT，本条为计数口径，不阻断） | `topology.md:227-242`、`spec.md:325-338`、`tasks.md:189` | 统一等级枚举（已验证/推断/待核）并给出计数规则；说明 A# = H# 摘要别名 |
| **SP-07** | 三值状态**未二值化**：tasks/checklist 逐点 `未闭合（未开始）` / `未闭合（无证据）`；note §四 自检留了 2 条 `当前不可判定`（SP-04 / SP-09）；[V] 节点已标（N2、交付前 G-2、T-M1）且写双重闸门（G-1/G-2：人类 question 为唯一决定 + GN-004 反馈只是输入）。**F-1 / F-2 / F-3 三个新分叉**（note §七）未在 tasks/topology 标 [V]、未指定承接门 | **通过（SOFT S-8：分叉未标 [V]）** | `tasks.md:37-93`、`checklist.md:65-66`、`note.md:117-123` | 在 N3 / N5 行标 [V]，或注明「在 N2 [V] 一并裁」 |
| **SP-07（附）** | note §四 自检 ③ 断言「最大独立集 = 4（两处达到最大；无 |S|≥5）✓」与独立复算矛盾（见 PR-03 / H-1）→ 该自检结论不可复现 | 归入 **H-1** | `note.md:83` | 随 H-1 修正后重跑自检 |
| **SP-08** | 共享面 8 处（GPU 锁、网络 token、磁盘门、adapters 目录、upscale_models 子目录、docs/04 同文件、out/evidence 命名、jobs 目录）全部有调度或显式串行边；**无减路回避**（点未因冲突被砍或合并） | 通过 | `topology.md:118-131`、`topology.md:208-221` | — |
| **SP-09** | 治理密度与风险**基本匹配**：18 点 / 4 中层组 + 3 直派叶 + 1 主线程 G2；[V]×2（系统改动 + 交付前）；GN-004×1；硬闸门 8 条；待核 11 条。本任务触及系统改动（页面文件 + 重启）、~86GB 下载、商用许可义务、12GB 显存边界 → 高密度有依据；未见过度仪式（无空壳层，N12/N13/N17 已扁平，三问证据在案）。**观察**：C 判据扩到 10 条（+G2）而非 D2 的 C0–C7——note D-18 已说明理由 | 通过（观察） | `topology.md:163-204`、`checklist.md:61-72` | — |

### 3.2 探针执行记录表

| 探针号 | 输入 | 结果 | 红先证状态 | 器械自检 | 备注 |
|---|---|---|---|---|---|
| **PR-01 抽样重入** | 6 点（N2/N5/N12/N15/N17/N18，33%）+ 5 件锚点；新会话 `ses_e3rh6ipduoue7375bacbahny` | **绿**（三问全答且与锚点一致） | **未证**（未做「预删接续入口字段」的反事实跑——本审查写边界禁止改锚点） | **成立**（新会话 id 在案；首轮 prompt 未含原上下文） | 严格按探针卡「两跑制」口径，仅记「绿（有限）」 |
| **PR-03 拓扑复算** | `topology.md §二` 矩阵（18 行写面/依赖）+ §四 冲突图 + §五 独立集 | **红**（见 H-1：独立复算 |S|=5 > 声明 4） | 未做脚本两跑；以**构造性反例集**替代（逐对核验见 H-1） | 成立（枚举了 18 点写面与传递闭包） | 复算步骤见 H-1 |
| **PR-06 对照物完整性** | G3 `SKILL.md §二` 14 项对照物 | **绿（14/14 在案）**；其中 #13「逐点委派就绪 brief」**降格承载**（由拓扑「上下文需求 + 独立闭合判据」两列承载，无独立 brief 块）→ SOFT S-14；#7（独立集）内容复算失败另记 H-1 | 未证（未预删对照物） | **成立**（实际枚举：根目录仅 `.eureka/`；`specs/` 下仅 `media-modules/` + `.gitkeep`；research 14 件命中 14） | `.eureka/specs/_template/` 确认缺失（见 §五 专项判断） |
| PR-02 / PR-04 / PR-05 | — | 未执行（选做，本轮不做） | — | — | 记录为「未观测」 |

**PR-06 逐项在案表（14 项）**：① spec ✓｜② topology ✓｜③ tasks ✓｜④ checklist ✓｜⑤ note ✓｜⑥ 点级矩阵六列 ✓（`topology.md:55-74`，无「待定」）｜⑦ 冲突图 + 最大独立集 ✓（存在，但内容复算失败 → H-1）｜⑧ 调度设计 ✓（S1–S10）｜⑨ 逐次委派台账 ✓（`tasks.md:96-146`）｜⑩ 双通道测试计划 ✓（`tasks.md:150-178` + `spec.md:310-317`）｜⑪ 假设清单（已验证 vs 推断）✓（H1–H14）｜⑫ 回退点清单 ✓（`topology.md:55-74` 回退列 + `tasks.md:37-83`）｜⑬ 逐点委派就绪 brief △ 降格（S-14）｜⑭ 变更记录 ✓（四锚 + note 各自「变更区 append-only」；`.eureka/documents/` 目录存在、当前仅 `.gitkeep`——规划期无变更档，N2 起才写）

### 3.3 数字与调研笔记对账（逐项复算）

**一致（✓）**
- 既有资产必需集：字节 **25,861,543,697**、文件 **42** —— 我按 H §11 逐项重算：3 ckpt（20,814,146,480）+ realvis sidecar 2（2,789,877）+ LoRA 10 组 28 文件（945,381,023）+ 2 VAE（1,157,443,993）+ 1 CN（2,513,342,408）+ 6 upscale（428,439,916）= **25,861,543,697** ✓；文件 3+2+28+2+1+6 = **42** ✓（`spec.md:45`、`topology.md:60`）
- H3 三档：`safe` Q3 8.16–8.9 / `balanced` Q4 10.64–11.6 / `quality` 19.53 + TE 12.20GiB–12.65 或 14.61 / VAE 2.62+0.58 / 时长 5→124f、10→243f、15→362f / 面积上限 1,032,192（1344×768）/ 磁盘 26–28、31–34、40–42GB / 耗时 2–3.5min、1.5–3min、7min 或 16.8–18.7min —— 与 F §4.1 一致 ✓
- Music3 三档：safe 10.9GB（1.49+9.20+0.217）/ std 11.9GB / max 120–300s、300s≈9–15min、内存 21–26GB / TE bf16 16.7GB 不可用 —— 与 G §4.1 + §4.2 一致 ✓（档名映射见 S-2）
- 生图：SDXL 三档默认参数（28/5/euler_ancestral+normal；realvis 6/1.5/dpmpp_sde+karras）/ Z-Image int8 6.2+5.63+0.32、8 步 cfg1 shift 3(2K→7)、≤1152²、禁 sage / 耗时 9–10s、29s、46s、15–30s（GGUF Q4 38s）/ SDXL 64 倍数、Z-Image 16 倍数 —— 与 H §0/§3.2/§3.3/§4/§6 一致 ✓
- 超分：视频 fast（ffmpeg 0 权重 2–5s）/ FlashVSR 3.5GB 56s@124f、tile 384、chunk≈50 / SeedVR2 3B 4.0GB（3.5+0.5）6–10min[推断]；图片 fast = 既有 ESRGAN 族 0 新增 / std SeedVR2 3B 4.0GB / hq Z-Image 2K 模板复用 0 新增（denoise 0.33）—— 与 I §2.1/§2.2、J §0/§3 一致 ✓
- 退出码映射（0 字节→4、未预期→5、OSError→6、不可达→3、资源→7）与 `A:486-496` §7.3 一致 ✓（0 字节与 A 正文 v1 段的 rc=6 有差异，note D-09 已按人类决策 8 显式收口 ✓）
- 启动 flag 真名（`--models-directory` / `--output-directory` / `--input-directory` / `--user-directory`（须已存在）/ `--temp-directory` / `--extra-model-paths-config` / `--disable-auto-launch` / `--reserve-vram`）与 H §10.2 一致 ✓；`--lowvram` 在动态 VRAM 下无效果 ✓ H §9.3

**冲突 / 不一致（→ 见 HARD/SOFT）**
1. **磁盘预算三方口径不一致 + 疑似重复计入超分**（SOFT S-1）：`spec.md:342`「首期 84 + 超分 7.5 + 页面 32 = ~123GB」；`topology.md:242`「~127–130GB（N4 24.09 + N5 ~65–68 + ComfyUI ~6 + 超分 7.5 + 页面 32）」——**按其自身明细求和 = 134.6–137.6GB**，与声明的 127–130 不等；且 `topology.md:61` 的 N5 最小集**已含** FlashVSR 3.5 + SeedVR2 3.5 + VAE 0.5 = 7.5GB → 「+ 超分 7.5」疑似重复计入。后果：`d_free_gb ≥ 140` 门（`topology.md:58,217`）声称「留 10GB 余量」（`note.md:64` D-22），按明细只剩 2–5GB。
2. **视频超分档名与 I 篇错位**（SOFT S-2）：`spec.md:276` 的 `hq` = SeedVR2 3B（= I §2.1 的 `std-HQ`）；I 的 `hq` 是 SeedVR2 7B FP8（8.2GB+0.5），四锚全文未提 7B、亦未声明弃用。`spec.md:89` 又把「SeedVR2 3B 视频档」称 hq。
3. **音乐档名未标映射**（SOFT S-2）：`spec.md:251` 用 `safe/balanced/quality`，G §4.1 用 `safe/std/hq|max`；映射只在 `note.md:17` 的一句「safe/std/max→本仓 safe/balanced/quality」，spec 本体未标。
4. **「Qwen-free」措辞与 N5 自身内容矛盾**（SOFT S-2）：`topology.md:27` 写「新模型下载(Qwen-free: Z-Image/…)」，而 `topology.md:61` 的 N5 最小集含 `qwen_3_4b_fp8_mixed 5.63GB`（Z-Image 的 TE）。
5. **`（人类决策 N）` 引用源不在仓内**（→ HARD H-3）：见下。

---

## 四、结论等级：**阻断（HARD × 3）**

有 HARD → 必须修正并**完整重审**；修正至无 HARD 前**不得提呈人类 [V]**（X4 第 9 步 / G3 §八「人类门前置」）。本文件不发放「通过」，GN-004 反馈仅为输入。

### HARD（必须修正才可提呈人类）

**H-1｜PR-03 拓扑复算失败：声明的最大独立集 4 与「无 |S|≥5」为假（拓扑与矩阵矛盾）**
- 位置：`topology.md:150`（「上界检验（无 5）」）、`topology.md:156`（|S|max=4）、`topology.md:15`、`tasks.md:29`、`note.md:50`（D-08）、`note.md:83`（自检 ③「最大独立集 = 4 ✓」）
- 独立复算（按 `topology.md:141` 自己写的三条定义）：
  - 取 **S = {N3, N4, N5, N7, N8}**（|S| = 5）
  - ① 写面：N3 = `engines/comfyui/**` + `scripts/comfyui_ctl.py`；N4 = `assets/models/{checkpoints,loras,vae,controlnet,upscale_models/{esrgan,realesrgan,swinir}}` + `MANIFEST.json`；N5 = `assets/models/{diffusion_models,text_encoders,unet,audio,upscale_models/{flashvsr,seedvr2}}` + `DOWNLOADS.json` + `scripts/fetch_models.py`；N7 = `adapters/cli.py`；N8 = `adapters/jobs.py` + `jobs/README.md` → **两两不交** ✓
  - ② 传递闭包：N3/N4/N5 ← {N1,N2}；N7/N8 ← {N6} ← {N1}；`topology.md:103-116` 的严格依赖边中**不存在** N3/N4/N5 与 N7/N8 之间的任何路径 → **两两不可比** ✓
  - ③ 装置：N3 网络 + GPU 探一次、N5 网络 → 已配 net token（S3，`topology.md:214`）；N4 磁盘；N7/N8 CPU → **可共存/已调度** ✓
  - ⇒ 按自身定义，|S| ≥ 5。故「|S|max = 4」「不存在 |S| ≥ 5」不成立；`topology.md:150` 同时声称「N1/N2 在 N3..N6 之前（可比）」，与矩阵 `topology.md:62`（N6 严格依赖 = 仅 N1，无 N2）矛盾。
- 为什么是 HARD：G3 §五「拓扑与矩阵矛盾（复算失败）= HARD（不可复算 = 声明不可信）」。这不是意见分歧——给出反例集即可否证；且「独立集取最大（B4）」在自检中被标 ✓，说明自检未穷举上界。
- 建议修正方向：重算 §五（|S|max = 5；列出最大集或给出反链最大性证明；「实际宽度 3」作为工程收窄继续成立，但需写明收窄理由与结构机会的差）；同步 `topology.md:15,156`、`tasks.md:29`、`note.md:50,83` 五处的 4→5 与自检断言；把「上界检验」改成逐层枚举（L0 {N1} / L1 {N2,N6} / L2 {N3,N4,N5,N7,N8} / L3 {N9,N10,N11} / L4 {N12,N13} / L5 {N14,N15,N16} + {N17} 等）并给出每层最大性论证。

**H-2｜C3 的字段集指不到（§五.3 不存在）且其证据命令只验子集 → 判据无有效独立证据**
- 位置：`spec.md:46`（C3 条文「字段全集 = §五.3 声明字段」——spec 无 §五.3，字段在 `spec.md:200-210` §6.8）；`checklist.md:24`（`need` 集 19 项，缺 `task / usage / partial / retries / tier / preset / dry_run / job_dir` 共 8 项）
- 为什么是 HARD：SP-05「判据无证据 = HARD」。C3 条文不可判定（字段表指针悬空）；且复算命令在 8 个声明字段缺失时仍打印 `[]` 并「通过」——**假通过窗口**存在，正是 C3 想要的「缺一不得」失效。同文件 `topology.md:62` 引 §6.8 是对的，说明这是单点笔误 + 证据集不完整。
- 建议修正方向：C3 改引 §6.8；`checklist.md:24` 的 `need` 集补齐 §6.8 全部 26 个字段（或把 add-only 8 字段另立 C3b 并各给命令）；再补一条「视频/音乐 同式各跑一次 + 失败时 stdout 为空」的机判。

**H-3｜对照物缺项：多处判据/决策依据「人类决策 N」，但该清单不在本仓、也未进对照物清单**
- 位置：引用面 `spec.md:30,81,82,84,88,100`、`checklist.md:102`（T-9）、`note.md:51,53,61,63,64`（D-09/D-11/D-19/D-21/D-22）；对照物清单 `checklist.md:78-86`（7 项，无人类决策清单）；实测：仓库根**只有 `.eureka/`**，`.eureka/documents/` 仅 `.gitkeep`，research 14 件中无决策清单
- 为什么是 HARD：G3 §五「缺对照物（无法评）= HARD」，且 checklist §四 自述「缺任一 = 组织不可评定，GN-004 直接阻断」。C9 的许可义务、C1 的页面文件门、`d_free_gb ≥ 140`、退出码 0 字节归 4、首期范围……都挂在「人类决策 N」上；审查者/后续接续者**无法在仓内回溯该原文**（复算断链），也无法验证决策 9/11 的原文是否被四锚忠实转述。
- 建议修正方向：在 `.eureka/specs/media-modules/` 增补 `decisions.md`（逐条抄录人类决策 1–12 原文 + 时间 + 来源），并列入 `checklist.md §四` 对照物（同时顺带把 S-1 的磁盘预算口径与决策 11 对齐）；或在四锚相关行内摘录所引决策原文（留痕）。

### SOFT（建议；不阻断，但请一并处置）

- **S-1 磁盘预算三方口径不一致 + 疑似重复计入超分 7.5**（`spec.md:342` / `topology.md:242` / `note.md:64` D-22）→ 把 N5 拆成逐家族 GB 表并统一口径；重算 `d_free_gb ≥ 140` 门与「留 10GB 余量」的说法。
- **S-2 档名映射未在 spec 标注**（视频 `hq`=I 的 `std-HQ`、未提 7B；音乐 `safe/balanced/quality` vs G 的 `safe/std/max`；「Qwen-free」与 qwen_3_4b_fp8_mixed 矛盾，`topology.md:27`/`:61`）→ 在 `spec.md §7.4`、`§7.2` 加一行「对应调研表档名」与「未采纳项」。
- **S-3 承载语义偏移 2 处**（C7→N9/N10/N11、C9→N6，`topology.md:88,90`）→ 映射表加「直接判定 / 前置支撑」列。
- **S-4 证据文件 schema 未冻结**（`checklist.md:22,23,26`；`spec.md:231` 的 job.json 无 `task_id`）→ 冻结最小 schema 或改命令。
- **S-5 N1「11 个目录占位」未逐名列出、写面文字粘连**（`topology.md:57`「outputs out/jobs」）→ 列 11 个目录清单，使「目录全部存在」可复算。
- **S-6 N4「源目录 mtime/文件名未变（只读）」无复算命令**（`topology.md:60`、`checklist.md:23`）→ 补命令（源 ckpt size/sha256 前快照比对或只读属性）。
- **S-7 C9 证据只 grep 4 个字符串**（`checklist.md:30`），未验义务实质（排除 US/EU/UK/KR、禁拿输出训其它模型、>$20M 书面授权、展示字符串出现在商用 UI 而非仅文档）→ 增条文级检查或人类签收点。
- **S-8 F-1 / F-2 / F-3 新分叉未标 [V]**（`note.md:117-123`）→ 在 N3 / N5 行标 [V] 或注明由 N2 [V] 一并裁。
- **S-9 `_template` 缺失的规范冲突**：X4 `SKILL.md §五` 有「不得跳过模板自造四锚 → GN-004 对照物判据直接判红」的文字，而 D2 §七 允许按必备字段落盘 → 请人类裁定「追加批补建 `_template/`」或「认定 D2 §七 充分」；裁定结论写入 `checklist.md §四-7`。
- **S-10 C1 只验 cmdline 字符串，不验行为**：H §10.2 记便携 .bat 自带 `--windows-standalone-build`（= auto_launch）；与 `--disable-auto-launch` 并存时实际会不会弹浏览器未在调研中验证 → N3 实测并加可观测判据（进程树无浏览器 / 去掉 standalone-build）。
- **S-11 根 `current-note.md` 当前不存在**（根目录仅 `.eureka/`）；G2 的复算命令（`checklist.md:32`）以读该文件为前提 → N18（或主线程 G2 前）先创建并写七字段。
- **S-12 假设清单双编号 + 计数口径**（`spec.md:325-338` A1–A12 vs `topology.md:227-242` H1–H14；`tasks.md:189`「已验证 5 / 推断 6 / 待核 3」中 H8/H9/H13/H14 等级字样不齐）→ 统一等级枚举与计数规则，注明 A# 为摘要别名。
- **S-13 台账 P-0 行 actual agent id「待回填」**（`tasks.md:117`）：按 `rules-7-a §四` 须由拉起方逐字回填 → 主线程回填。
- **S-14 逐点委派就绪 brief 无独立块**（PR-06 #13 降格）→ 派发前为 N2/N5/N9–N11/N14–N16 每点补 3–5 行 brief（输入 / 产出 / 验收 / 禁写面）。

### 观察项（无对应条件映射）

- `rc=5` 同时承担「deadline」与「未预期异常」（`spec.md:221,225`）——与 `A:496` 一致，非冲突；但调用方只能靠 `api_code` 分辨，建议 README 写明。
- `note.md §四` 把自检已过项记为「已闭合（自检口径）」——D3 允许，但与任务级 `未闭合` 并读时需读者自己区分。

---

## 五、专项判断：`.eureka/specs/_template/` 缺失是否构成硬阻断？

**结论：不构成硬阻断**（已实测确认其不存在：`.eureka/specs/` 下仅 `media-modules/` 与 `.gitkeep`）。理由四条：
1. X4 `SKILL.md §五` 的「不得跳过模板自造四锚」所禁的是**有模板却跳过**；本仓模板本体不存在，且 J8 写边界禁止规划态写 `_template/`（「运行时产出不得写 `_template/`」）→ 执行者**无从补救**，非「跳过」。
2. D2 §七「必备字段」8 项（三值状态 / 三段交接 / 失败回退点 / 证据落点 / 假设清单 / 重开条件 / 对照物清单 / 变更区）逐项在五件中**均在案**（已逐项核：见 §3.1 SP-06/SP-07 与 PR-06 表）。
3. G3 的 14 项对照物清单与 D3「自检清单」**均不含 `_template`**；因此不触发 PR-06 的「缺任一 → 阻断」。
4. 缺口已被执行者**显式登记**而非沉默：`checklist.md:86`（§四-7 缺失对照物）、`note.md:25`、`note.md:97`（U-5）。

**但请一并处置（S-9）**：两份规范在本仓构成文字冲突（X4 §五 vs D2 §七），请人类裁定是否追加批补建 `_template/`，并把裁定结论写进 `checklist.md §四-7`，避免后续对本仓做出「判红」的误读。

---

## 六、我实际看到的（对执行者自述的逐条核对）

1. **四锚 5 件齐全**：spec / topology / tasks / checklist / note 均在（字节 33,343 / 32,442 / 22,581 / 18,000 / 15,722），非空壳。✓
2. **三值状态未二值化**：tasks 18 点 + 4 主线程任务、checklist 11 条判据 + 18 点闭合信号，全部三值写法；note 自检留 2 条 `当前不可判定`（SP-04/SP-09）。✓
3. **判据↔证据映射可复算**：11 条判据均挂证据形态 + 落点 + 复算命令；**但** C3 的复算命令只验子集且引用悬空（H-2）、3 处命令以未冻结 schema 为前提（S-4）。部分可复算。
4. **假设清单标注已验证 vs 推断**：H1–H14 三分（已验证 5：H1–H5；推断/社区混合：H6–H9、H13、H14；待核：H10–H12）；未见推断参与合并/拆分。✓（计数口径小瑕 S-12）
5. **G2 有落点**：`spec.md:54,353-358`（N18、非 N/A、主线程写）｜`topology.md:74,258-266`（G2 节点表，顺序 = [V]→G2→Homura）｜`tasks.md:83,92`（N18 + T-M4）｜`checklist.md:32,57`（G2 判据 + N18 行）✓。**提示**：根 `current-note.md` 目前不存在（S-11）。
6. **台账有调研阶段真实 task_id**：`tasks.md:100-111` 10 行 `ses_...` 与 `research/LEDGER.md` **逐字一致**（抽核 R-A/R-B/R-H ✓）；P-0 规划行「待回填」（S-13），执行阶段 23 行「待回填（启动后填入真实拉起ID）」——如实，未伪造。task_id 的来源真实性本审查无法独立验证（见 §七）。
7. **是否假闭合**：**未发现任务级假闭合**——checklist 全部判据/点均 `未闭合（无证据 / 未开始）`，无「未做写成已闭合」；调研 10 行「已闭合（据 LEDGER）」有实体文件支撑（14 件存在于 `research/`）。**但**自检 ③ 的「最大独立集 = 4 ✓」是可被否证的错误断言（H-1）——属自检结论不实，不是任务假闭合。
8. **数字与调研笔记冲突**：3 项（§3.3 冲突 1–4，含 1 项为 H-3 的引用源缺失）。其余逐项复算一致（资产字节/文件数、H3/Music3/生图/超分档位与耗时、帧数、面积上限、退出码映射、启动 flag 真名）。

---

## 七、未独立验证项（仅基于声明，或本审查未覆盖）

1. **外部数字的原始来源**：F/G/H/I/J/A 中的公开证据（社区实测、官方文档 URL）本审查**未上网复算**，只做了「四锚 vs 调研笔记」的一致性对账。
2. **B / C / D / E / V1 / V2 六篇调研未读** → 其中涉及 Music3 身份核实、本机环境探测（`avail`、端口空闲、D 盘 177GB）、独立复核结论，均基于执行者声明。
3. **LEDGER 的 10 个 `task_id` 来源真实性**：与 `tasks.md` 文本一致，但未查会话台账/工具日志确证其为 `task` 工具返回值。
4. **PR-01 红先证未跑**（未做预删「接续入口」字段的反事实跑——本审查写边界禁止改锚点）；按探针卡「两跑制」，结论记「绿（有限）」。
5. **PR-02 / PR-04 / PR-05 未执行**（选做）。
6. **`spec.md:168` 的「19 flags」未与 `A §2.1` 逐名对账**；`spec.md:25` 的「退出码 0/2/3/4/5/6/7」与 `A:100` 一致，但「`--async`/`query/list/download/delete` 的本地语义」未逐条对 A 复核。
7. **`research/` 14 件内容质量**：仅验证「存在 + 非空」，未逐份审内容正确性（只抽查了对账用到的篇段）。
8. **无运行信号**：规划产物无可运行实体；一切闭合判定「当前不可判定」属正常（草案期）。

---

## 八、后续动作

**执行者（规划线程）必须修正（HARD）**
1. H-1：重算 `topology.md §五` 与上界检验（|S|max = 5，给出最大集或最大性证明），同步 `topology.md:15,156`、`tasks.md:29`、`note.md:50,83` 的 4→5 与自检断言 （注：**「实际宽度 3」不受影响**，可保留）。
2. H-2：`spec.md:46` C3 改引 §6.8；`checklist.md:24` need 集补齐 §6.8 全部 26 字段（或拆 C3b），并补「失败时 stdout 为空」机判。
3. H-3：补 `decisions.md`（人类决策 1–12 原文 + 时间）并列入 `checklist.md §四` 对照物；顺带对齐决策 11 与 S-1 的磁盘预算口径。

**建议一并修正（SOFT）**：S-1 … S-14（其中 S-1/S-2/S-4 会直接影响后续复算与预算判断，建议不推迟）。

**复审要求**
- 修正后**完整重审**（非只审修正点）；复审将重点复算：独立集上界（逐层）、C3 的 need 集 vs §6.8、decisions.md 在案、磁盘预算明细和与 `d_free_gb ≥ 140` 的余量、以及 S-4 的 job.json schema。
- 无 HARD 后才可提呈人类 [V]（本文件**不是**「通过」，**不是**闭合凭据）。

**人类（[V] 时请一并裁定）**
- S-9：`_template/` 缺失的规范冲突（补建模板 vs 认定 D2 §七 充分）。
- F-1（全局 attention 参数）/ F-2（H3 GGUF TE loader）/ F-3（是否需要 sdxl_vae）三条新分叉。
- 待核 11 条中 human-owned 项：T-1（存量 SDXL/LoRA 商用许可原**文**）、T-8（attention 互斥）。

---

> **落到审查纪律**：本文件只追加，不改四锚；结论 = **阻断（HARD × 3 / SOFT × 14 / 观察 × 2）**。GN-004 不发放「通过」；闭合与验收权在人类。
