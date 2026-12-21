# spec.md · media-modules 定形面（不变量 / 闭合判据 / 接口 / 红线）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "media-modules",
  "claims": [
    {
      "id": "media-modules.doc.spec",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/media-modules/spec.md"
      },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-12-15T15:36:36+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:cdcf47865f53770db9548964676b94eef342725e67e0121d9ac3e3fc05d44119",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/media-modules/spec.md",
          "hash": "sha256:cdcf47865f53770db9548964676b94eef342725e67e0121d9ac3e3fc05d44119"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-15T15:36:36+08:00"
      },
      "valid_until": {
        "dependency": "sha256:cdcf47865f53770db9548964676b94eef342725e67e0121d9ac3e3fc05d44119"
      },
      "provenance": "declared"
    }
  ]
}
```
> **任务**：media-modules ｜ **档**：L2（规划三问结论：Q1=是｜Q2=是｜Q3=是｜定档=L2）
> **状态**：四锚草案 **draft-4**（2026-12-15；draft-1 → R1 → draft-2 → R2 → draft-3 → **R3（0 HARD）→ 人类 [V] 裁决落盘**；写边界 = `.eureka/specs/media-modules/` 五件 + `research/DECISIONS.md`）
> **模板说明**：`.eureka/specs/_template/` 在本仓**不存在**（新仓）→ 按 `X4-kongming-spec-forge/references/四锚规范.md` §七「必备字段」落盘。**人类 [V] 已裁 U-8 = B（2026-12-15）**：认定 D2 §七 必备字段充分、`_template` 缺失不阻断（不补建模板；见 `checklist.md §四-7`）。

---

## 〇、三值状态与三段交接（文首）

**三值状态**：`未闭合`（四锚草案已落盘；自检 → GN-004 独立观察 R1/R2/R3 已过（R3 = 0 HARD）→ **人类 [V] = 批准（2026-12-15）** → **待 Homura 固定**；固定前不得进入执行）

**三段交接**

| 段 | 内容 |
|---|---|
| (1) 工程过程 | 调研阶段 R-A..R-H（[LEDGER.md](research/LEDGER.md) 10 条，全部只读笔记落 `research/`）→ 本规划 P-0：读 X4 规范（SKILL + 四锚规范 / 拆点与拓扑 / 自检视图）+ 读 F/G/H/I/J/A/D/LEDGER 指定节 → 落 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` 五件草案 |
| (2) 交接状态 | 当前处于 **人类 [V] = 批准（2026-12-15）→ 待 Homura 固定**：锚件已落（draft-4：裁决落盘），**未进入执行**；下一步 = **点名 Homura 固定** → 固定后进 B0（[V] 已给；F-1/F-2 待再裁、不影响 B0 之外的排程） |
| (3) 最终结果 | 产出物 = 本目录 5 份 md；未闭合项 = 见 §十 与 `checklist.md §五 待核清单`；接续入口 = `note.md §接续入口` |

---

## 一、目的与价值

**目的**：在本仓（`D:\视频与音乐产出模块`，独立新仓）构筑**生图 / 视频 / 音乐**三个**本地**生成模块，形态对齐 `D:\eureka_agent\宣传模块`（三适配器 + 共享 core + 参数引擎；CLI 一条命令；`--json` 单行契约；退出码 0/2/3/4/5/6/7；`--dry-run` 零成本；`--quiet`；`--async` + `query/list/download/delete`；原子落盘 + sha256 + 默认不覆盖；docs 五件套 + `tests/test_offline.py` + `out/` 证据；根 `README.md` 十节组织，使其他 agent 只读 README 即可调度）。

**价值**：
1. 把「云端 API 调用」换成「本机 RTX 4070 12GB 上跑的开源权重」，能力面（子命令 / 契约字段 / 退出码 / 工程卖点）**保形**，下游调用习惯不变（对照 A §7.1）；
2. 三模块共用**单一 GPU 串行锁 + job 台账**，12GB 单卡不因并发 OOM（H §9.1：单实例单队列串行；多实例不共享权重 → 显存重复占用）；
3. 档位/量化/分辨率/时长**做成参数**，让「能跑 / 跑得稳 / 出质量」三档在同一命令面内可切（人类决策 3/4/5/6）；
4. 复利用量既有 SDXL 资产（只读复制，源 `D:\aki-sd-webui` 不动）。

**与宣传模块的唯一结构差**：基座全在本机（ComfyUI，`127.0.0.1:8188`），无 API key / 无区域 / 无付费；`cost.cny=null`、`family="L"`、`task_id` 语义 = 本地 job id。

---

## 二、闭包判据（C1–C10 + G2）

> 判据↔节点双向映射见 `topology.md §三`；判据→独立证据映射与复算命令见 `checklist.md §一`。
> **C1–C10 通过 + G2 通过 = 全局闭合**；G2 不计入 C1–C10（D2 §七点五）。
> **引用口径（R1 修正）**：本文所有「人类决策 N」= 仓内 `.eureka/specs/media-modules/research/DECISIONS.md` 的 `D-N`（逐字原文）；对照物见 `checklist.md §四`。

| ID | 闭合判据（一句话） | 直接判定节点（承载） | 前置支撑节点 |
|---|---|---|
| **C1** | 环境基线就绪：ComfyUI server 在 `127.0.0.1:8188` 应答 `/system_stats`；启动参数**逐 token** 含 `--disable-auto-launch` 与 `--reserve-vram 1`（非子串匹配）；**行为校验**：启动后引擎未派生浏览器进程（`browser_spawned_by_engine == false`）；页面文件在 D 盘且 ≥32768MB（已生效 + 已留痕）；全部缓存目录在 D；`avail≥6144MB`、`d_free_gb≥144`（建仓期）/ `≥30`（运行期；建成后余 45.4–45.9，见 `topology.md §八 H14` 算式） | N2, N3 | N1（骨架） |
| **C2** | 资产台账对账：既有复制集合计 **25,861,543,697 B / 42 文件**（H §11.6「必需集」）；`assets/models/MANIFEST.json` 逐条（路径/字节/sha256/domain）；新模型 `DOWNLOADS.json` 逐条字节一致；**源目录未变**（复制前后 `{path,bytes,mtime_ns}` 快照相等） | N4, N5 | N1 |
| **C3** | 三适配器 CLI 契约同形（**五子句，逐子句各有断言**，R2 P2-3 修正）：**C3a** `--json` 键集 == `spec.md §6.8` 冻结 27 键（集合相等，缺一/多一均失败）；**C3b** `--json` **单行**（`len(stdout.strip().splitlines())==1`）；**C3c** `--quiet` **只打印产物路径**（stdout 行 == 产物路径列表，无 JSON、无日志行；`--quiet --dry-run` 时 = 单行 `dry-run <endpoint>`）；**C3d** `--dry-run` 零网络零 GPU（假 client 调用计数 0）；**C3e** 失败时 stdout 为空（rc≠0 断言） | N6, N7, N9, N10, N11 | — |
| **C4** | 参数引擎校验全拒非法组合并 rc=2：引擎域 LoRA 跨档、分辨率倍数、时长/档位语义、枚举越界、`--params-file`/`--extra-json` 深合并 | N7, N9, N10, N11, N12 | — |
| **C5** | GPU 串行锁 + job 台账：两并发提交时第二者 `queued`；`--async` 返回 `task_id`；`query/list/download/delete` 全通；deadline 到期 rc=5 且 `task_id` 保留；`jobs/<task_id>/job.json` 含 `task_id` 字段与 `schema` 标识 | N8, N12 | N6 |
| **C6** | 通道 A 离线测试全绿：`python -m unittest discover -s tests` 全通过（≥ 声明用例数），**零网络、零 GPU**（假本地后端） | N12 | N9, N10, N11 |
| **C7** | 通道 B 机械活测冒烟（真机）：image（`sdxl_illustrious` 1024² ×1）、video（H3 `balanced` 864×480/5s/Turbo8）、music（Music3 `balanced` 30s）各产出**非 0 字节**产物 + sha256 + 探针（ffprobe 帧数/时长/音轨；图像尺寸解析）；**每项 ≤5min**；另含 upscale `fast` 至少 2 项（image fast + video fast/remux） | N14, N15, N16, N17 | N9, N10, N11（命令面与 dry-run 契约）+ N12（通道 A 门） |
| **C8** | 文档五件套齐 + 根 `README.md` 十节 + 「只读 README 可调度」可验：README 中每条示例命令 `--dry-run` rc=0、`--json` 可解析 | N13, N17 | N1（README 壳） |
| **C9** | 合规红线落地（**可复算断言**）：`docs/compliance.json` 在场且 `obligations` 集合 == `{H3-LICENSE, MUSIC3-LICENSE, ZIMAGE-APACHE, SEEDVR2-APACHE, FLASHVSR-APACHE, SDXL-LEGACY-PENDING}`；H3 记录含 `excluded_regions == ["US","EU","UK","KR"]`、`ui_display_string == "MiniMax H3"`、`prohibit_train_other_models == true`；Music3 含 `ui_display_string == "MiniMax-Music3"`、`written_authorization_above_usd == 20000000`；README 含由 compliance 生成的展示横幅；`SDXL-LEGACY-PENDING.status == "pending"` 且 `checklist.md §五 T-1` 在案；`scripts/check_compliance.py --json` rc=0 | N13 | N6（`adapters/core.py::COMPLIANCE_BANNER` 常量）+ 人类 `[V]`（T-1 签收） |
| **C10** | 无静默缺能力：`--ctx-ir` / `--regenerate` / `cover` / `preprocess` / `lyrics` / 云端专属子命令 / 非首期引擎 → **显式 rc=2** 且 stderr 说明「本地无对应 / 非首期」 | N9, N10, N11, N12 | — |
| **G2** | 全局锚点同步：主线程 closeout 更新根 `current-note.md` 七字段（子代理只读；note 不替代 current-note；未过 G2 不得宣称全局闭合） | N18 | N17 |

---

## 三、边界

### 3.1 写边界（执行期）

- 本仓**只写** `D:\视频与音乐产出模块\**`；**不得写仓外**（尤其不动 `D:\aki-sd-webui`、不改系统页面前的任何既有文件）。
- 既有资产**只读复制**（`robocopy /COPY:DAT` 或 `shutil.copy2`），**不移动 / 不改名 / 不删除源**；保留中文与空格文件名（H §11.2）。
- 规划期（本任务）**只写** `.eureka/specs/media-modules/{spec,topology,tasks,checklist,note}.md`；`research/` 只读；**不下载、不安装、不运行生成**。
- 执行期变更留痕落 `.eureka/documents/`（rules-6 的 eureka 形态，命名 `YYYYMMDD_模块N_变更简述.md`）；系统级改动（页面文件）**先留痕再改**。
- 契约变更（`--json` 字段 / 退出码 / 子命令面）**只能 add-only**；破坏性改动须回 `[V]`。

### 3.2 首期范围（IN）

- 引擎：**ComfyUI Windows Portable（cu130 / py3.13）** 单实例 + 多 workflow 模板（H §10.1）；`127.0.0.1:8188`；**单队列串行**。
- 视频：**MiniMax H3-Base FL2VA（T2V）** 三档 `safe/balanced/quality`（首期装 `balanced` 权重组；`safe` 与 `quality` 可按 §六 表在首期后追加，见 §3.3）。
- 音乐：**MiniMax Music 3** 三档 `safe/balanced/quality`（首期装 `balanced` 官方 INT8 套 + GGUF Q4_K_M DiT 备选）。
- 生图：`sdxl_illustrious` / `sdxl_wai` / `sdxl_realvis` / `zimage_turbo`（`--engine` 选档）。
- 超分：`media_image.py upscale`（fast/std/hq）+ `media_video.py upscale`（fast/std/hq）。
- 既有 SDXL 资产复制（H §11.6 必需集 25,861,543,697 B）。

### 3.3 非首期 / 按需追加（OUT，明确不做，不得静默）

| 项 | 理由 / 出处 |
|---|---|
| H3 `quality` 档官方 `pruned_int8_convrot` 19.5GB 整套（+34GB 磁盘） | 人类决策 11「按需追加」；28GB 内存必换页（F §4.1） |
| H3 Ref2VA（另 ~20–40GB）、I2V 首帧输入、10s/15s 时长实测 | 人类决策 3（FL2VA 唯一首期基座）；F §3.2 全为 [推断] |
| H3 `--ctx-ir` / `--regenerate`（H3-Context-IR / Regenerate-2K） | **本地确证无对应**（F §5.4）→ 仅 rc=2 |
| 生图 `qwen_image_2512` / `moss_image` | 人类决策 6「可选未装」；H §4 列可选 |
| SDXL ControlNet（`controlnet++_union_sdxl_promax` 已复制）/ inpaint / img2img | 人类决策列表未含 → 资产先入库，命令面非首期（`--cn` 未列） |
| 音乐 `cover` / `preprocess` / `lyrics`（云端能力）、`--output-format wav` | 无本地对应 / 首期仅 mp3（G §5 输出 mp3） |
| 生图 `--output-format jpeg|webp` | 首期仅 png（H §3.3 SaveImage） |
| anything-v5 与 14 个 SD1.5 ControlNet（9.42GiB） | 人类决策 7：留 Aki，不复制 |
| 视频超分 `hq` 实机冒烟（SeedVR2 3B 视频档 6–10min[推断]） | 超单次 ≤5min 冒烟预算；列待核（I §2.1） |
| 视频超分 **SeedVR2 7B FP8 + BlockSwap**（I §2.1 的 `hq`：8.2GB+0.5，RAM ~17.9GB） | **未采纳**：I 篇 `hq`；超 12GB 舒适区 + RAM 吃紧（D-4 的 `hq` = SeedVR2 3B，见 §7.4 注） |
| 多实例 / 并行生成 | 单实例 + 单 GPU 串行（H §9.1） |
| **`sdxl_vae`（SDXL 外挂 VAE，H-18）** | **已裁（F-3 = 不装，2026-12-15 人类 [V]）**：SDXL 引擎档**不下载** `sdxl_vae`（RealVis 已 baked VAE；Illustrious/WAI 用自带 VAE）；现存两只 VAE 均为 SD1.5 专用、不得给 SDXL 用。素材发灰/发糊不进本仓处置（如需 → 新追加批 + 新 `[V]`，不得复用本轮裁决） |

---

## 四、红线（R1–R14，违反即不合规）

| # | 红线 |
|---|---|
| R1 | **许可义务**（人类决策 9）：H3 Community License（年营收 <$20M 可商用；**排除 US/EU/UK/KR**；商用 UI 须展示 `MiniMax H3`；**禁拿输出训其它模型**）；Music3 Community License（可商用；商用 UI 必须展示 `MiniMax-Music3`；>$20M 需书面授权）；Z-Image / Wan / ACE-Step 系 Apache/MIT（Z-Image Apache 2.0，H §4）；SeedVR2 / FlashVSR = Apache-2.0（I §1.1）；**存量 SDXL checkpoint 与 10 组 LoRA 商用许可 = 待核项**（D §4.2），未核前**不得**对外商用分发 |
| R2 | **不动 Aki**：`D:\aki-sd-webui` 只读；不移动/不改名/不删除；不装进 Aki 的 Python 环境（H §10.1） |
| R3 | **不写仓外**；系统改动（页面文件）须先留痕 + 人类授权（人类决策 2）；`.eureka/rules/**` 不改 |
| R4 | **单 GPU 串行**：三模块共用一把 GPU 锁；不得同卡并存第二个推理栈（H §9.2）；生成 POST **禁自动重试**（A §7.2） |
| R5 | **单次测试 ≤5min**（AGENTS §4.16；首期冒烟必须选 ≤5min 配置：视频 864×480/5s/Turbo 4–8 步、音乐 30s、生图 1 张）；长任务属 DUT 工作负载，用 `--deadline`（超时 rc=5，**保留 task_id**） |
| R6 | **spawn 前资源门**：`avail ≥ 6144MB`（目标 8192）；本仓独立目录、无跨支线共享面（AGENTS §4.15 不触发；写明） |
| R7 | **不静默缺能力**：不支持的参数/端点/子命令/引擎 → rc=2 + stderr 说明；**禁「静默剔除参数」姿态**（A §8.9） |
| R8 | **`--json` 单行稳定契约**：字段 add-only；失败时 stdout 为空（rc≠0 即失败判据）；日志/密钥遮蔽（`--log-file` JSONL） |
| R9 | **原子落盘 + sha256 + 默认不覆盖**（存在即递增 `-1/-2`；仅 `--overwrite` 覆盖）；0 字节 = 失败（rc=4 并删文件） |
| R10 | **`--dry-run` 永远零成本**：不连 ComfyUI、不占 GPU、不解析任何密钥；打印端点 + 真实参数体 + 预估算力口径 |
| R11 | **`--tier quality` / 换页属例外态**：启用前须满足页面文件 64GB + 关浏览器；不得把 quality 档当默认 |
| R12 | 输出元数据不写 prompt 元数据到图像（`--disable-metadata` 可选项，H §10.2）；不得把 key/路径敏感信息写入日志 |
| R13 | **推断不冒充事实**：所有 `[推断]` 的数字（耗时/内存）须在 docs 标 `[推断]` 并列重开条件；未实测不得写成「已达」 |
| R14 | **不假闭合**：判据无独立证据 = 未定义；状态只用三值（已闭合 / 未闭合 / 当前不可判定） |

---

## 五、系统架构（文字图）

```
                          [人类 / 其他 agent]
                                  │ 一条命令（--json / --quiet / --dry-run / --async）
   ┌──────────────────────────────┼──────────────────────────────┐
   │ adapters/image.py  adapters/video.py  adapters/music.py     │   ← 三适配器（子命令面同形）
   │   └ 共用：adapters/cli.py（参数引擎 Field 数据驱动 + 校验 + dry-run 渲染）
   │   └ 共用：adapters/core.py（契约 emit_result / 原子落盘 / sha256 / unique_path /
   │             Deadline / JSONL 日志遮蔽 / 本地后端 client / 错误→退出码）
   │   └ 共用：adapters/jobs.py（**单一 GPU 串行锁** + job 台账 = task_id 语义）
   └──────────────────────────────┼──────────────────────────────┘
                                  │ HTTP 127.0.0.1:8188：POST /prompt → GET /history/{id} → GET /view
                                  │ （+ /queue /interrupt /system_stats /free）
                 ┌────────────────┴────────────────┐
                 │  engines/comfyui/  （单实例 · 单队列串行）│
                 │  Portable cu130/py3.13            │
                 │  --listen 127.0.0.1 --port 8188    │
                 │  --disable-auto-launch             │
                 │  --reserve-vram 1                  │
                 │  --models-directory assets/models  │
                 │  --output-directory outputs/comfyui│
                 │  --input-directory inputs          │
                 │  --user-directory  engines/comfyui/user
                 │  --temp-directory  engines/comfyui/temp
                 │  --extra-model-paths-config extra_model_paths.yaml
                 └────────────────┬────────────────┘
                                  │ 只读
                 ┌────────────────┴────────────────┐
                 │ assets/models/（checkpoints/loras/vae/controlnet/
                 │ upscale_models/diffusion_models/unet/text_encoders/audio）
                 │ MANIFEST.json（既有）· DOWNLOADS.json（新）
                 └─────────────────────────────────┘

  产物链：outputs/comfyui/（引擎原始）→ 适配器复制/转码 → out/{image,video,music}/
         证据链：out/evidence/*.json + out/smoke/** → docs/04_smoke_evidence.md
  台账：jobs/<task_id>/job.json（append-only 状态迁移）+ jobs/.gpu.lock
```

**关键机制（来源）**：
- 单实例单队列串行：H §9.1（`PromptExecutor` 单线程；多客户端共享队列）。
- 队列/结果 API：`POST /prompt` → `prompt_id`；`GET /history/{id}`（**先看 `status_str=="error"` 再看 `completed`**）；`GET /view`；`POST /interrupt`；`POST /free`（异步，下一轮生效）；`GET /system_stats`（H §9.3/§9.4）。
- 模型路径：`--models-directory` + `extra_model_paths.yaml`（推荐 A/B 组合：程序与 custom_nodes 留 `engines/comfyui/`，模型/输出/输入/用户目录分参数指仓库，H §10.3）。
- `--lowvram` 在动态 VRAM 启用时**无效果**（H §9.3）→ 不叠用；以 `--reserve-vram 1` 为准（F §4.2）。
- Z-Image **禁 `--use-sage-attention`**（出黑图/乱码，H §3.3）→ 全局默认 `--use-pytorch-cross-attention`（**新分叉点 F-1，见 note.md**）。
- `--user-directory` 必须**已存在可读**（H §10.2）→ 启动脚本先建目录。

---

## 六、三模块接口面

### 6.1 通用面（三适配器一致，保留宣传模块 19 flags 语义）

`--model/-m`（本地 = engine 别名，与 `--engine` 冲突 rc=2）｜`--out PATH`｜`--out-dir DIR`（默认 `out/{image,video,music}/`）｜`--out-prefix PREFIX`｜`--json`｜`--quiet/-q`｜`--dry-run`｜`--async`｜`--timeout SEC`（默认 60）｜`--retries N`（**生成 0**；查询/下载 2）｜`--region`（仅 `local`，其它 rc=2）｜`--base-url URL`（默认 `http://127.0.0.1:8188`）｜`--api-key`（保留位、可空、本地不校验，输出掩码）｜`--params-file PATH`｜`--extra-json JSON`｜`--verbose/-v`｜`--log-file PATH`（JSONL、追加、递归遮蔽）｜`--overwrite`｜`--poll-interval SEC`（默认 1.5，下限 0.2）｜`--deadline SEC`｜`--print-endpoint`｜`--output-format`（按模块裁剪）｜`--seed`

**三态输出（冻结，R2 P2-3 补）**：
- `--json`：**恰好一行**（`len(stdout.strip().splitlines()) == 1`），进程进度行走 stderr，不污染 stdout；
- `--quiet`：**只打印产物路径**——每产物一行 `abs/rel path`（`stdout.splitlines() == [f["path"] for f in files]`），**无 JSON、无日志行、无摘要**；与 `--dry-run` 并用时打印单行 `dry-run <endpoint>`；
- 默认：人类摘要（模型 / task_id / 产物 / 字节 / sha256 / 成本说明）；
- 失败：stdout **为空**（rc≠0 即失败判据），`[ERROR] …` 走 stderr。

### 6.2 子命令面

| 适配器 | 子命令 | 说明 |
|---|---|---|
| `adapters/image.py` | `generate` / `upscale` / `query` / `list` / `download` / `delete` | 云端专属子命令 `subject-ref` / `h3-generate` / `h3-edit` / `h3-edit-upload` / `h3-context-ir` → **rc=2** |
| `adapters/video.py` | `generate` / `upscale` / `query` / `list` / `download` / `delete` | `--ctx-ir` / `--regenerate` → **rc=2**；`v1`（Hailuo）族 → rc=2 |
| `adapters/music.py` | `generate` / `query` / `list` / `download` / `delete` | `cover` / `preprocess` / `lyrics` 子命令 → **rc=2**（本地无云端对应） |

### 6.3 `image generate` 关键 flag

`--engine {sdxl_illustrious,sdxl_wai,sdxl_realvis,zimage_turbo}`（`qwen_image_2512`/`moss_image` → rc=2「非首期未安装」）｜`--quant`（引擎内枚举：`sdxl_*` = `fp16`；`zimage_turbo` = `int8`(默认) / `bf16` / `gguf_q5` / `gguf_q4`）｜`--resolution`（预设 + 自定义 `WxH`）｜`--hires {none,1.5x,2x,esrgan_x4}`｜`--lora name:weight`（repeatable；**引擎域校验**）｜`--prompt/-p`｜`--negative`（`zimage_turbo` 下 rc=2：cfg=1 无负向有效）｜`--steps`｜`--cfg`｜`--sampler`｜`--scheduler`｜`--shift`｜`--batch`

### 6.4 `image upscale` 关键 flag

`--tier {fast,std,hq}`｜`--scale {2,4}` 或 `--target-long-edge N`（二选一，同给 rc=2）｜`--input FILE`｜`--out PATH`｜`--upscale-model {anime6b,anime_sharp,x4plus,swinir,esrgan_4x}`（fast 档）｜`--denoise`（hq 档，默认 0.33）｜`--tile`（默认 512）

### 6.5 `video generate` 关键 flag

`--tier {safe,balanced,quality}`（默认 `balanced`）｜`--dit-quant {q3,q4,int8,fp8}`｜`--te-quant {q2k,dhq,nvfp4,int8}`｜`--resolution {480p,576p,768p,WxH}`｜`--duration {5,10,15}`｜`--steps {4,8,20}`｜`--turbo on|off`｜`--easycache on|off`｜`--seed`｜`--prompt/-p`

### 6.6 `video upscale` 关键 flag

`--tier {fast,std,hq}`｜`--scale {2,4}` 或 `--target-long-edge N`｜`--input FILE`｜`--out PATH`｜`--fps`（默认继承源 fps，H3 输出 24）｜`--vsr-batch {5,9}`（SeedVR2 4n+1，默认 5）｜`--audio {copy,resample48k}`（默认 `copy`）
**音轨纪律**（I §4.1）：超分只出画面 → `ffmpeg -map 0:v:0 -map 1:a:0 -c:v copy -c:a copy` remux；**不用 `-shortest` 盲截**（H3 音频可能正好 5.000s → 丢帧）；先 `ffprobe` 比对 duration，再 `ffprobe -show_entries stream=nb_frames,duration,r_frame_rate` 对账。
**帧数纪律**（I §零/§三）：SeedVR2 4n+1（124 → pad 125 → 裁回；用 `SeedVR2Preprocess`/`PostProcessing` 或自实现等价的末帧重复 + 裁回）；FlashVSR 输入 ≥21 帧；合帧 `-framerate 24`。

### 6.7 `music generate` 关键 flag

`--tier {safe,balanced,quality}`（默认 `balanced`）｜`--quant {int8,gguf_q4,fp16}`｜`--te-quant {int8,bf16}`（**bf16 → rc=2**：16.7GB TE 溢出 12GB + 挤爆 28GB RAM，G §4.2-2）｜`--duration {30,60,120,300}`｜`--tiled-decode on|off`｜`--steps`（默认 30）｜`--cfg`（默认 1.7）｜`--ar-cfg`（默认 1.5；模板 1.7）｜`--top-k`（默认 50）｜`--seed`｜`--instrumental`｜`--lyrics-file`｜`--caption`

### 6.8 `--json` 稳定契约字段（**冻结 27 键**，键集相等断言；add-only；失败时 stdout 为空）

> **冻结口径（GN-004 R1 H-2 修正）**：以下 **27 个顶层键**即「字段全集」；证据命令用**集合相等**断言（`set(d) == EXPECTED_27`），**多、少均失败**。字段语义见右列。
> **add-only 的准确含义（R2 S2-11 澄清）**：add-only = **契约版本化递增**——新增键必须同时（a）升 `contract_version`、（b）更新 `EXPECTED_27` 清单与三处证据命令（`spec §6.8` 表 / `EXPECTED_27` 数组 / `checklist §一 C3` 的 `E`）、（c）在 `.eureka/documents/` 留变更档；**不是「免改断言」**（集合相等始终成立）。破坏性删键/改名须回 `[V]`。

| # | 键 | 类型 / 取值 | 说明 |
|---|---|---|---|
| 1 | `ok` | bool | 成功判据 = `ok==true ∧ status=="succeeded"`（失败时 rc≠0 且 stdout 空，故不会出现 `ok:false` 的 JSON） |
| 2 | `capability` | str | `image.generate` / `image.upscale` / `video.generate` / `video.upscale` / `music.generate` / `job.query` / `job.list` / `job.download` / `job.delete` |
| 3 | `command` | str | 子命令名 |
| 4 | `endpoint` | str | 本地端点 / 子命令标识（审计回溯用，如 `POST http://127.0.0.1:8188/prompt`） |
| 5 | `model` | str | 本地模型/引擎 id（如 `sdxl_illustrious` / `minimax-h3:balanced` / `minimax-music3:balanced`） |
| 6 | `family` | `"L"` | 本地族（固定） |
| 7 | `http_status` | null \| int | 本地 HTTP 状态码（无则 null） |
| 8 | `api_code` | null \| str | 本地错误码枚举（`LOCAL_*`，成功时 null） |
| 9 | `cost` | `{cny:null, basis:"本机推理：无 API 费用"}` | 禁编价 |
| 10 | `elapsed_s` | float | 墙钟秒 |
| 11 | `files` | `[{path, bytes, sha256}]` | 产物证据（路径为仓库相对或绝对；bytes>0） |
| 12 | `failures` | array | 部分失败项（空数组 = 无） |
| 13 | `task_id` | null \| str | 本地 job id（`mm_<module>_<ts>_<rand4>`） |
| 14 | `status` | `queued`\|`running`\|`succeeded`\|`failed`\|`cancelled`\|null | 任务状态枚举 |
| 15 | `task` | object | 任务投影（`{task_id, module, tier, progress{pct,step,eta_s}}`） |
| 16 | `usage` | object | `{total_seconds, gpu_seconds, frames?, audio_seconds?}` |
| 17 | `error` | null \| `{code,message,hint}` | 失败必带可行动 hint |
| 18 | `raw_keys` | array | 后端原始响应键（调试） |
| 19 | `partial` | bool | 是否部分交付 |
| 20 | `retries` | int | 生成恒 0（禁自动重试）；查询/下载可 >0 |
| 21 | `gpu_seconds` | float \| null | add-only 本地成本量 |
| 22 | `vram_peak_mb` | int \| null | add-only |
| 23 | `device` | str \| null | add-only（如 `cuda:0 RTX 4070 12GB`） |
| 24 | `tier` | str \| null | 生效档位（`safe`/`balanced`/`quality` 等） |
| 25 | `preset` | object | 生效参数快照（steps/cfg/sampler/resolution/duration/…） |
| 26 | `dry_run` | bool | `--dry-run` 时为 true（且无 files） |
| 27 | `job_dir` | str \| null | `jobs/<task_id>/` 相对路径 |

**EXPECTED_27（复算用，逐字）**：
`["api_code","capability","command","cost","device","dry_run","elapsed_s","endpoint","error","failures","family","files","gpu_seconds","http_status","job_dir","model","ok","partial","preset","raw_keys","retries","status","task","task_id","tier","usage","vram_peak_mb"]`

### 6.9 退出码（7 值冻结）+ 本地错误映射

| 本地事件 | rc | api_code |
|---|---|---|
| 成功（`status=succeeded` 且产物存在、非 0 字节、sha256 可算） | **0** | — |
| 参数/枚举/分辨率倍数/时长/引擎域 LoRA 越界；`--engine` 与 `--model` 冲突 | **2** | `LOCAL_BAD_PARAM` |
| 本地无对应能力（ctx-ir / regenerate / cover / preprocess / lyrics / 云端专属子命令 / 非首期引擎 / `--region!=local` / wav 输出） | **2** | `LOCAL_UNSUPPORTED_CAPABILITY` |
| 后端不可达（ComfyUI 未启动 / 连接被拒 / 端口不可用） | **3** | `LOCAL_BACKEND_UNREACHABLE` |
| 后端崩溃 / 任务 `failed` / `cancelled` / 产物缺失 / **0 字节** | **4** | `LOCAL_BACKEND_FAILED` |
| 超时 / `--deadline` 到期 / 进程被信号杀（**保留 task_id**） | **5** | `LOCAL_DEADLINE_EXCEEDED` |
| 写盘失败 / 复制失败 / 编码非法 / 目标不可写 | **6** | `LOCAL_WRITE_FAILED` |
| VRAM 不足 / 显存 OOM / 队列已满 / 并发超限 / GPU 忙 | **7** | `LOCAL_RESOURCE_LIMIT` |
| `KeyboardInterrupt` | **130** | — |
| 未预期异常 | **5** | `LOCAL_UNEXPECTED` |

> 说明：0 字节按人类决策 8（`DECISIONS.md` D-8）归 **4**（产品态失败）；6 只承担落盘 IO 侧失败。**rc=5 承载两义**（`LOCAL_DEADLINE_EXCEEDED` / `LOCAL_UNEXPECTED`）→ 调用方须读 `api_code` 分辨；README §6 必须写明（N13 判据）。

### 6.10 GPU 串行锁 + job 台账（`adapters/jobs.py`）

- `task_id` = job id，形如 `mm_<module>_<YYYYMMDD_HHMMSS>_<rand4>`；`jobs/<task_id>/job.json` append-only 记 `{schema:"media-job/1", task_id, created_at, module, cmd, argv_hash, tier, state[], gpu_seconds, vram_peak_mb, files[]}`（**含 `task_id` 字段**；目录名 == 该字段值）。
- 锁：`jobs/.gpu.lock`（独占创建 + `{pid, task_id, ts}`；stale 阈值 120s；被占时新任务 `queued`，**不报错**，轮询等待直至 deadline）。
- `--async`：提交（入台账 + 拿锁或排队）→ 立即打印 `{ok:true, task_id, status:"queued"}`。
- `query`（读 job.json 投影）｜`list`（扫 `jobs/`）｜`download`（从 `out/`/`outputs/comfyui/` 复制/转码到 `--out`，仍做 sha256/字节/0 字节检查）｜`delete`（置 `cancelled`；若 running → `POST /interrupt`）。
- 状态枚举（保留云端同形）：`queued / running / succeeded / failed / cancelled`；**`state[]` 元素形状冻结为 `{ts, state}`**（`state` ∈ 上述五枚举；R2 S2-5）；add-only `progress{pct, step, eta_s}`。

### 6.11 证据 / 台账 JSON 最小 schema（**冻结**，R1 S-4 + **R2 S2-5 补冻结**）

> 所有证据文件与台账文件**顶层带 `schema` 标识**；checklist 的复算命令只依赖下表的键（**冻结**，新增键 add-only）。

| 文件 | schema | 必含键（冻结） |
|---|---|---|
| `out/evidence/N<k>_*.json` | `media-evidence/1` | `schema`, `node`（如 `"N3"`）, `ts`, `command`, `rc`, `result`（对象，`ok` 必含） |
| `out/evidence/N3_engine.json` | `media-engine/1` | `schema`, `engine_dir`, `base_url`, `cmdline`（**argv 数组**，非拼接串）, `comfyui_version`, `system_stats`（对象，含 `system.comfyui_version`）, `browser_spawned_by_engine`（bool）, `new_browser_pids`（数组）, `custom_nodes_installed`（数组，F-2 落点） |
| `out/evidence/N2_preflight.json` | `media-preflight/1` | `schema`, `pagefile_drive`, `pagefile_max_mb`, `avail_mb`, `d_free_gb`, `caches_on_d`（bool）, `pagefile_raw`（`Win32_PageFileUsage` 原样） |
| `assets/models/MANIFEST.json` | `media-models-manifest/1` | `schema`, `files[]`（每项 `path`, `bytes`, `sha256`, `domain`） |
| `assets/models/DOWNLOADS.json` | `media-models-downloads/1` | `schema`, `files[]`（每项 `name`, `path`, `bytes`, `sha256`, `source_url`, `license`） |
| `out/evidence/N4_src_before.json` | `media-src-snapshot/1` | `schema`, `files[]`（每项 `path`, `bytes`, `mtime_ns`）——复制**前**快照，供源未变比对 |
| `jobs/<task_id>/job.json` | `media-job/1` | `schema`, `task_id`, `created_at`, `module`, `cmd`, `argv_hash`, `tier`, **`state[]`（元素 = `{ts, state}`，`state` ∈ 五枚举）**, `gpu_seconds`, `vram_peak_mb`, `files[]` |
| `docs/compliance.json` | `media-compliance/1` | `schema`, `ui_display_impl`（str，记录展示实现位置）, `obligations[]`（每项 **`id`, `license`, `status`**，另按类型：`excluded_regions`(数组)、`ui_display_string`、`prohibit_train_other_models`(bool)、`written_authorization_above_usd`(int)） |

**`obligations[]` 六项冻结字段实例（R2 S2-5；C9 命令逐项断言）**：
| id | license | 附加字段 |
|---|---|---|
| `H3-LICENSE` | `"MiniMax H3 Community License"` | `excluded_regions: ["US","EU","UK","KR"]`；`ui_display_string: "MiniMax H3"`；`prohibit_train_other_models: true`；`status: "active"` |
| `MUSIC3-LICENSE` | `"MiniMax Music3 Community License"` | `ui_display_string: "MiniMax-Music3"`；`written_authorization_above_usd: 20000000`；`status: "active"` |
| `ZIMAGE-APACHE` | `"Apache-2.0"` | `status: "active"` |
| `SEEDVR2-APACHE` | `"Apache-2.0"` | `status: "active"` |
| `FLASHVSR-APACHE` | `"Apache-2.0"` | `status: "active"` |
| `SDXL-LEGACY-PENDING` | `"pending-review"` | `status: "pending"`（→ 待核 T-1） |

---

## 七、档位表

### 7.1 视频（MiniMax H3-Base FL2VA · 三档）

| 档 | DiT | TE | VAE | steps | 分辨率 | 时长 | 预期内存 | 预期耗时(5s) | 磁盘 |
|---|---|---|---|---|---|---|---|---|---|
| `safe` | GGUF `Q3_K`/`Q3_K_M` 8.2–8.9GB | `Q2_K_M` 12.20GiB 或 `DHQ-11.5G_vis` 12.65GB | video int8 2.62 + audio fp32 0.58 | Turbo 8（可退 6） | 864×480 | 5s（124f） | ~22–24GB（不换页） | ~2–3.5min `[推断]` | ~26–28GB |
| `balanced`（默认） | GGUF `Q4_K`/`Q4_K_M` 10.6–11.6GB | 同上（12.2–12.65GB） | 同上 | Turbo 8 | 864×480（定稿 1024×576） | 5s | ~24–26GB | ~1.5–3min `[推断]` | ~31–34GB |
| `quality` | 官方 `pruned_int8_convrot` 19.5GB | `nvfp4_awq` 14.61GB | 同上 | Turbo 4 + EasyCache（或 20） | 1280×736 / 1344×768 | 5s | 28GB **必换页** | 7min（Turbo4+EC）/ 16.8–18.7min（20步）`[社区实测·32GB机]` | ~40–42GB |

来源：F §4.1。**档名映射（R1 修正）**：本仓 `safe` = F §4.1「保守档」｜`balanced` = 「均衡档」｜`quality` = 「质量档」。映射：`480p→864×480`，`576p→1024×576`，`768p→1344×768`（0.98MP）；约束 w,h 为 32 倍数且面积 ≤ 1,032,192（超 → rc=2，F §5.3）。`--duration` 5→124f / 10→243f / 15→362f；`quality` 档 duration 仅 5（15s 仅 Turbo 4 步+续接）。`--turbo off` → steps 默认 20 且与 `--steps 4|8` 冲突 rc=2。`--easycache` 默认 on（quality）/ off（safe/balanced）。

### 7.2 音乐（MiniMax Music 3 · 三档）

| 档 | 权重 | 时长上限 | 预期 VRAM | 预期内存 | 预期耗时 | 磁盘 |
|---|---|---|---|---|---|---|
| `safe` | GGUF DiT `Q4_K_M` 1.49 + 官方 pruned int8 TE 9.20 + DAV 0.217 = 10.9GB | ≤90s（enum 内 {30,60}） | 9.5–10.8GB | 16–20GB | 60s ≈ 1.8–2.6min `[推断]` | 10.9GB |
| `balanced`（默认） | 官方 INT8 三件套 11.9GB + `tiled_decode on` | ≤120s（{30,60,120}） | 10.5–11.5GB | 18–23GB | 60s ≈1.6–2.4min；120s ≈3.2–5min `[推断]` | 11.9GB |
| `quality` | INT8 套 + 长歌 120–300s（tiled **必开**） | {120,300} | 11–12GB | 21–26GB | 300s ≈ 9–15min `[推断]` | 11.9GB |

来源：G §4.1 / §5。**档名映射（R1 修正）**：本仓 `safe` = G §4.1「保守档 `safe`」｜`balanced` = 「均衡档 `std`」｜`quality` = 「质量档 `hq`/`max`」的 **max 长歌口径**（120–300s；G 的 `hq`=短歌+tiled off ≤60s 口径**未采纳**，因为 `--tiled-decode off` 在本仓一律不开放）。未采纳：`--te-quant bf16`（本机禁用 rc=2）、`--quant fp16` 不默认（可选，提示同 G 注）。固定：sampler `euler` / scheduler `simple` / denoise 1.0 / steps 30 / cfg 1.7；`--tiled-decode off` 在 `quality` 档 rc=2（强制 on）。`--quant fp16`（DiT 4.58GB）允许但显式提示「多 ~2GB 溢出、+15–35% 耗时，转写与 int8 逐字同」（G §4.1 注）。

### 7.3 生图（`--engine` 引擎档；每档 = workflow 模板 + 权重组 + 默认参数 + 兼容域）

| 引擎 | 默认 quant（可选） | 默认参数 | 分辨率惯例 | 预估 VRAM | 预估耗时(4070) |
|---|---|---|---|---|---|
| `sdxl_illustrious` | `fp16`（唯一，不量化） | 28 步 / cfg 5 / `euler_ancestral` + `normal` | 1024×1024（832×1216 等）；hires 1.5× / 2× | 1024² ~10GB；hires ~11.3GB | 1024² 9–10s；hires 1.5× 29s；2× 46s `[社区实测]` |
| `sdxl_wai` | `fp16` | 同 Illustrious（仅换 ckpt） | 同上 | 同上 | 同上 |
| `sdxl_realvis` | `fp16` | 6 步（4–8）/ cfg 1.5（1–2）/ `dpmpp_sde` + `karras` | 1024×1024 / 832×1216；hires denoise 0.35–0.5 | ~10GB | 3–4s `[推断]` |
| `zimage_turbo` | `int8`（默认：`int8_convrot` 6.2GB + `qwen_3_4b_fp8_mixed` 5.63GB + VAE 0.32GB）/ `bf16` / `gguf_q5` / `gguf_q4` | 8 步 / cfg 1.0 / `res_multistep` + `simple` / shift 3（2K→7） | 1024² 默认；≤1152²；SDXL 须 64 倍数、Z-Image 须 16 倍数 | 8–11GB | 15–30s `[社区实测]`；GGUF Q4 单源 38s |

来源：H §4 + §6 + §2.2 / §3.3。LoRA 域：SDXL 档只收 SDXL/Illustrious LoRA；`zimage_turbo` 只收 Z-Image LoRA；跨域 rc=2（H §6）。`zimage_turbo` 禁 `--use-sage-attention`。**F-3 已裁（2026-12-15 人类 [V]）= 不装 `sdxl_vae`**：SDXL 三档使用 checkpoint 自带 VAE（RealVis baked）；`--vae` flag 不开放；不加 `assets/models/vae/sdxl_vae.safetensors`。

### 7.4 超分（视频 / 图片各三档）

| 面 | `fast` | `std`（主推） | `hq` |
|---|---|---|---|
| 视频 | ffmpeg `lanczos`/`zscale`（0 权重，124f ≈2–5s `[推断]`） | **FlashVSR v1.1**（Apache-2.0，~3.5GB；Tiny Long fp16 + tiling tile 384 + tiled_vae/dit + chunk≈50；12GB 实测 124 帧 2x ≈ **56s**） | **SeedVR2 3B INT8/FP8**（Apache-2.0，~4.0GB；ComfyUI 原生；VAE tiling + batch 5 + 4n+1；124f 6–10min `[推断]`） |
| 图片 | 既有 ESRGAN 家族（`RealESRGAN_x4plus_anime_6B` / `4x-AnimeSharp` / `RealESRGAN_x4plus` / `SwinIR_4x` / `ESRGAN_4x`，**0 新增磁盘**） | **SeedVR2 3B INT8/FP8**（4.0GB） | **Z-Image-Turbo 2K upscaler**（官方模板：RealESRGAN 预放大 → Z-Image denoise 0.33 重采样；**复用 zimage 档权重 = 0 新增**） |

来源：I §2.1 / §2.2 / §零；J §0 / §3。**档名映射（R1 修正）**：视频 `fast` = I「fast」（ffmpeg）｜`std` = I「std」（FlashVSR v1.1）｜**`hq` = I「std-HQ」（SeedVR2 3B INT8/FP8）**；I 篇的 `hq`（SeedVR2 7B FP8 + BlockSwap）**未采纳**（列 §3.3 非首期）。图片 `fast` = J「fast」｜`std` = J「std」｜`hq` = J「hq-A」（Z-Image-Turbo 2K 模板，复用 zimage 档权重 = 0 新增）；J 的 `hq-B`（HYPIR，**非商用**）与 SUPIR（**非商用**）**未采纳**。目标尺寸表达：`--scale` 或 `--target-long-edge`（单一标量 s 保比例；`align=64` 向上取整，最后 lanczos 精确收到目标；4× 固定模型 = 4× 放大 → 缩回目标，J §4.1）。

---

## 八、文档与目录规划（首批创建任务：N1；根 `current-note.md` 骨架由主线程 T-M0 在 B0 前创建）

**N1 首批创建的 16 个目录（R1 修正：逐名列出，供复算）**：
`docs/` · `adapters/` · `adapters/workflows/` · `engines/` · `engines/comfyui/` · `assets/` · `assets/models/` · `inputs/` · `outputs/` · `outputs/comfyui/` · `out/` · `out/evidence/` · `out/smoke/` · `jobs/` · `tests/` · `scripts/`
（复算常量：`DIRS_N1 = ["docs","adapters","adapters/workflows","engines","engines/comfyui","assets","assets/models","inputs","outputs","outputs/comfyui","out","out/evidence","out/smoke","jobs","tests","scripts"]`，`len == 16`；`out/{image,video,music}` 由适配器运行时自建，不计入 N1。）

```
D:\视频与音乐产出模块\
├─ README.md                      # 十节：①能力快照 ②决策表 ③dry-run ④真跑 ⑤--json 判读
│                                 #        ⑥退出码 ⑦档位/资源表 ⑧目录与资产 ⑨许可与合规 ⑩未闭合/待核
├─ current-note.md                # 根级全局锚点（**主线程 T-M0 创建七字段骨架**；G2=N18 更新）
├─ docs/00_shared.md              # 跨模块契约（--json / 退出码 / 通用 flags / GPU 锁 / 资源门 / 合规）
├─ docs/00_{image,video,music}_spec.md      # 模型侧规格（档位/参数/节点映射/约束）
├─ docs/0{1,2,3}_{image,video,music}_adapter.md   # CLI 全量 flag 表 + 映射 + 示例 + 已知坑
├─ docs/04_smoke_evidence.md      # 通道 B 冒烟证据（判据→命令→输出→sha256/ffprobe）
├─ docs/compliance.json           # 许可义务结构化表（C9 的机判载体，schema media-compliance/1）
├─ adapters/{core,cli,jobs,image,video,music}.py
├─ adapters/workflows/{image,video,music}/*.json
├─ engines/comfyui/               # Portable + python_embeded + extra_model_paths.yaml + user/ temp/ logs/
├─ assets/models/{checkpoints,loras,vae,controlnet,upscale_models,diffusion_models,unet,text_encoders,audio}/
├─ assets/models/{MANIFEST.json, DOWNLOADS.json}
├─ inputs/                        # ComfyUI --input-directory
├─ outputs/comfyui/               # ComfyUI --output-directory（引擎原始输出）
├─ out/{image,video,music,smoke,evidence}/
├─ jobs/                          # job 台账 + .gpu.lock
├─ tests/test_offline.py          # 通道 A（stdlib unittest，零网络零 GPU）
├─ scripts/{preflight_env.py, comfyui_ctl.py, check_readme_examples.py, check_compliance.py, reconcile_smoke.py, fetch_models.py}
└─ .eureka/documents/             # 变更留痕（rules-6）
```

---

## 九、双通道测试计划（概要）

| 通道 | 内容 | 闸门 |
|---|---|---|
| **A · 过饱和离线单元** | `tests/test_offline.py`（stdlib unittest；假本地后端 = 假 HTTP client + 假队列 + 假 job 台账）：A 参数校验/枚举/引擎域/倍数/时长；B 退出码 0/2/3/4/5/6/7 全覆盖；C `--json` 字段全集与 add-only；D `--dry-run` 零调用断言；E 原子落盘/sha256/不覆盖/0 字节删文件；F GPU 锁排队 + deadline 保留 task_id；G 显式 rc=2 能力缺失；H 日志遮蔽 | 通道 A 全绿 → 才准进通道 B |
| **B · 机械活测（MDLT）** | 真机驱动：① preflight（`/system_stats` + `avail` + 盘）→ ② image `sdxl_illustrious` 1024² 1 张 → ③ video `balanced` 864×480 5s Turbo8（ffprobe 帧数=124 / 24fps / 有音轨）→ ④ music `balanced` 30s（ffprobe 时长/采样率/声道）→ ⑤ upscale fast（image fast + video fast remux）→ ⑥ 独立核对（sha256 + 尺寸/帧数解析 + 字节对账）；**每项 ≤5min** | 通道 B 全绿 → 才准提呈人类活测 |

> 通道 B 的三项主冒烟共用 GPU（串行，`topology.md` 冒烟组 + GPU 锁）；顺序任意，先 `image`（最短）做通路验证。

---

## 十、假设清单 / 重开条件 / 对照物清单（摘要；正本在 topology / checklist）

**假设清单（统一编号 H1–H14，正本 = `topology.md §八`；本表为摘要，**不再使用 A# 编号**）**

> 等级枚举冻结为三分：**已验证**（有本地实测或官方确证）｜**推断**（含社区实测/推算，未在本机复现）｜**待核**（无定名/无原文/未核实）。
> 计数：已验证 = H1–H5（5）；推断 = H6, H7, H8, H9, H13, H14（6）；待核 = H10, H11, H12（3）；合计 14。

| # | 假设（摘要） | 等级 |
|---|---|---|
| H1–H5 | 8188 空闲；H3 本地无 Context-IR/Regenerate-2K；单进程单队列串行；启动 flag 真名；必需集 25,861,543,697 B / 42 文件 | 已验证 |
| H6–H9 | H3 safe/balanced 耗时与内存；Music3 60/120s；Z-Image/SDXL 耗时；页面文件 32–64GB 生效 | 推断 |
| H13–H14 | 视频超分 fast/std ≤5min；磁盘预算（统一口径见 `topology.md §八 H14`） | 推断 |
| H10–H12 | H3 专用 GGUF loader；`--te-quant int8` 文件未定名；存量 SDXL/LoRA 商用许可 | 待核 |

**重开条件（任一命中 → 重排 topological / 重开规划；正本 `topology.md §九`）**
1. 页面文件不能在 D 盘设 ≥32GB（或需重启失败）→ 降档计划（无 quality、H3 safe 优先）。
2. D 盘剩余 **< 144GB**（建仓期门；统一预算 131.3–131.7GB + 余量 12GB = 143.7 → 144，明细与算式见 `topology.md §八 H14`；运行期门 ≥ 30，建成后余 45.4–45.9）→ 减装项（先砍 SeedVR2 3B 3.5GB / Music3 GGUF 备选 1.49GB / FlashVSR 3.5GB）。
3. ComfyUI portable 无法在 cu130/py3.13 下加载 H3 / Music3（版本门槛不满足，H §12）→ 改 manual venv 形态（H §10.1）或降 CUDA。
4. 4070 上 H3 `balanced` 实测 >5min 或换页 → 默认档改 `safe`。
5. 存量权重许可核查为「不可商用」→ 禁用对应引擎档或换基座（`[V]`）。
6. `--tier quality` 需启用（人类要）→ 追加批（磁盘 +34GB + 页面 64GB）。

**对照物清单**（缺任一 = 组织不可评定，GN-004 阻断；正本 `checklist.md §四`）
`research/` **18 件**（A–J / `G_music_m3_quant_tiers` / LEDGER / V1 / V2 / R1 / R2 / **R3_gn004_review**）＋ **`research/DECISIONS.md`（人类冻结决策 D-1…D-12 + D-6a，共 13 条）**｜`X4 SKILL.md` + `references/{四锚规范,拆点与拓扑,自检视图}.md`｜`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`｜`.eureka/rules/` 现行 rules（0–8）｜**缺口 1 项**：`.eureka/specs/_template/`（**人类 [V] 已裁 U-8 = B：D2 §七 充分、缺失不阻断、不补建**，见 `checklist.md §四-7`）

---

## 十一、G2 全局锚点同步

- **G2 节点 = N18**（`topology.md §二` 节点表、`tasks.md` 主线程 closeout 任务、`checklist.md §一` G2 判据）。
- 写者 = **主线程**（子代理只读）；落点 = 根 `current-note.md` 七字段；触发 = 人类 [V] 之后 / 交付之后。
- **N/A 判定**：本任务**非 N/A**（会改变全局现状：新增三本地模块 + 环境改动 + 磁盘占用）→ G2 必须执行。
- 「C1–C10 通过 + G2 通过 = 全局闭合」；未过 G2 不得宣称全局闭合。`note.md` 不替代 `current-note.md`。

---

## 十二、变更区（append-only）

| # | 日期 | 变更 | 依据 |
|---|---|---|---|
| 1 | 2026-12-15 | draft-1 初版落盘（五件） | 人类决策 1–12 + research 笔记 |
| 2 | 2026-12-15 | **draft-2（GN-004 R1 修正）**：H-2（C3 改引 §6.8 并冻结 27 键列表 + EXPECTED_27；C1 加逐 token + 行为校验；C7/C9 加「直接判定/前置支撑」两列与 C9 可复算断言）；H-3（引用口径改为仓内 `research/DECISIONS.md` D-N，并入对照物）；SOFT：S-1（重开条件 2 与预算门 145GB）、S-2（§7.1/§7.2/§7.4 档名映射与未采纳项；§3.3 增 SeedVR2 7B 行）、S-4（新增 §6.11 冻结 JSON schema）、S-10（C1 行为校验）、S-12（删 A# 编号，统一 H1–H14 + 等级枚举/计数规则）、S-7（C9）、S-5（§八 16 目录逐名 + DIRS_N1）、S-11（current-note 由 T-M0 创建）、观察（§6.9 rc=5 两义须 README 写明） | `research/R1_gn004_review.md` H-2 / H-3 / S-1,S-2,S-4,S-5,S-7,S-10,S-11,S-12 + 观察 |
| 3 | 2026-12-15 | **draft-3（GN-004 R2 修正）**：**P2-2**（C1 门改 建仓期 `≥144` / 运行期 `≥30`，算式 177.1−131.7=45.4≥30；§十 重开 2 改 144）；**P2-3**（C3 拆五子句 C3a–C3e 各有断言；§6.1 冻结三态输出：`--json` 恰一行 / `--quiet` 只打印产物路径 / dry-run+quiet 单行 `dry-run <endpoint>` / 失败 stdout 空）；SOFT：S2-5（§6.10 `state[]` 元素 `{ts,state}`；§6.11 `obligations[]` 六项字段实例 + N3_engine.json 加 `custom_nodes_installed`）、S2-8（H3 小计 → 预算 131.3–131.7，见 topology §八 H14）、S2-11（§6.8 add-only 含义澄清）；S2-2/S2-6/S2-7/S2-10/S2-13 在 topology/tasks/checklist | `research/R2_gn004_review.md` P2-2 / P2-3 + S2-5,S2-8,S2-11 |
| 4 | 2026-12-15 | **draft-4（人类 [V] 裁决落盘）**：文首三值状态 → 「人类 [V] = 批准（2026-12-15）→ 待 Homura 固定」；§〇 交接状态同步；§3.3 新增 `sdxl_vae` 行（**F-3 = 不装**）；§7.3 注 F-3 已裁（SDXL 用自带 VAE、不开放 `--vae`、不下载 sdxl_vae）；模板说明记 **U-8 = B**（认定 D2 §七 充分、缺失不阻断） | 人类 [V] 2026-12-15（四锚获批 + F-3=不装 + U-8=B + U-10=确认 4070） |
