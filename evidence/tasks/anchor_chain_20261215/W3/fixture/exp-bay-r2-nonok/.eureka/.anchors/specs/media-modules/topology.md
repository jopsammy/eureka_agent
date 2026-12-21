# topology.md · media-modules 结构面（工作图 / 点级矩阵 / 冲突图 / 独立集 / 委派 / 调度）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "media-modules",
  "claims": [
    {
      "id": "media-modules.doc.topology",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/media-modules/topology.md"
      },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-12-15T16:02:14+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:bf30c1e931b8314ebbfb5015395121525fd32e4eee3f334dcbe579f9d6d3fd21",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/media-modules/topology.md",
          "hash": "sha256:bf30c1e931b8314ebbfb5015395121525fd32e4eee3f334dcbe579f9d6d3fd21"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-15T16:02:14+08:00"
      },
      "valid_until": {
        "dependency": "sha256:bf30c1e931b8314ebbfb5015395121525fd32e4eee3f334dcbe579f9d6d3fd21"
      },
      "provenance": "declared"
    }
  ]
}
```
> **状态**：四锚草案 **draft-4**（2026-12-15；draft-1 → R1 → draft-2 → R2 → draft-3 → **R3（0 HARD）→ 人类 [V] = 批准 → 待 Homura 固定**）｜**三值状态**：`未闭合`（**待 Homura 固定**；固定完成前不得进入执行）
> **读者**：调度者、审查者 ｜ **可独立复算**（§二 矩阵 → §四 冲突图 → §五 独立集（含逐层上界证明） → §六 委派树 → §七 调度；逐步可验）
> **字段归属**：本文件承载 点级矩阵 / 失败回退点 / 双落点证据 / 假设清单 / 重开条件 / G2 节点；判据→证据映射与对照物清单正本在 `checklist.md`。

---

## 〇、三段交接（结构面）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | P-0：读 X4 规范三件（SKILL / 四锚规范 / 拆点与拓扑）+ research F/G/H/I/J/A/D/LEDGER 指定节 → 从 `spec.md C1–C10 + G2` 反推 18 个工作点（N1–N18）+ 6 批（B0–B5）→ 填六列矩阵 → 边分类 → 独立集 → 委派树 → 调度；**R1 修正**：独立集重算（|S|max = 5，逐层上界 + 链覆盖证明）→ 同步宽度 4、[P] 组、预算门、schema 冻结；**R2 修正**：`custom_nodes/**` 归 N3 单写（消除写面重叠，独立集 5 / 宽度 4 不变）→ 预算 131.3–131.7 + 门 144/30 → 边表补 N1→N13 |
| (2) 交接状态 | 结构面草案 **未闭合**；逐点状态 `未闭合（未开始）`；无点已启动；**GN-004 R3 = 0 HARD；人类 [V] = 批准（2026-12-15）→ 待 Homura 固定**（T-M3）；**F-1/F-2 待人类再裁（已提请解释）**（只阻塞 N3）；**F-3 已裁：不装**（结构无变化：预算/最小集本不含 sdxl_vae） |
| (3) 最终结果 | 18 点 / 6 批 / 4 个中层组 + 3 个直派叶 + 1 个主线程自持（G2）；**最大独立集 = 5**（`{N3,N4,N5,N7,N8}`，逐层上界 + 5 链覆盖 + **写面两两不交（R2 修正后逐对核 10 对 0 交集）**）；**实际执行宽度 = 4**；共享面 8 处全部有调度设计（无减路） |

---

## 一、工作图（批次 → 点）

```
B0 前置与环境 ────────────────────────────────────────────────────────────
   N1 骨架+README十节壳（16 目录）
     └─► N2 [V] 页面文件(D: 32–64GB)+缓存env+preflight脚本 ──(重启屏障)──┐
                                                                            ├─► N3 [V·F-1·F-2] ComfyUI Portable 安装/配置/健康检查（含 custom_nodes 安装）
                                                                            ├─► N4 既有 SDXL 资产复制 + MANIFEST
                                                                            └─► N5 新模型下载（Z-Image / Music3 / H3 balanced / FlashVSR / SeedVR2；
                                                                                    Z-Image 的 TE qwen_3_4b_fp8_mixed 属 Z-Image 家族，非 Qwen-Image 引擎）+ DOWNLOADS
B1 共享层（零 GPU）─────────────────────────────────────────────────────────
   N1 └─► N6 adapters/core.py ──► N7 adapters/cli.py
                                 └─► N8 adapters/jobs.py（GPU 锁 + job 台账）
B2 三适配器（零 GPU）──────────────────────────────────────────────────────
   {N4,N5,N6,N7,N8} ──► N9  image.py + workflows/image
                     ├─► N10 video.py + workflows/video
                     └─► N11 music.py + workflows/music
B3 离线测试与文档 ─────────────────────────────────────────────────────────
   {N9,N10,N11} ──► N12 tests/test_offline.py（通道 A）
                └─► N13 docs 五件套 + README 定稿 + check_readme_examples.py + compliance.json + check_compliance.py
B4 通道 B 机械活测冒烟（GPU 串行，三项 ≤5min）────────────────────────────────
   {N3,N12} ──► N14 image smoke   ┐
              ► N15 video smoke   ├─ GPU 单卡串行（jobs/.gpu.lock）
              ► N16 music smoke   ┘
B5 收口 ──────────────────────────────────────────────────────────────────
   {N13,N14,N15,N16} ──► N17 冒烟证据收口 + 独立核对（docs/04_smoke_evidence.md 填实）
   {N17} + 人类[V] ──► N18 **G2**（主线程 closeout：根 current-note.md 七字段）
```

---

## 二、点级矩阵（六列 + 回退点 + 双落点；**无「待定」**）

> 六列 = 写面 / 装置需求 / 验证批次 / 依赖（严格，传递闭包） / 上下文需求 / 独立闭合判据。
> 双落点：主落点 = 产物；第二落点 = `out/evidence/N<k>_*.json|txt`（每点专属文件，写面不相交；主线程定期汇总进 `note.md`）。
> 状态列：全部 `未闭合（未开始）`（三值）。

| 点 | 写面（文件/目录） | 装置需求 | 验证批次 | 严格依赖 | 上下文需求 | 独立闭合判据（可机判） | 失败回退点 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| **N1** | `README.md`(十节骨架) · `.gitignore` · **16 个目录**（`DIRS_N1`，逐名见 `spec.md §八`：docs / adapters / adapters/workflows / engines / engines/comfyui / assets / assets/models / inputs / outputs / outputs/comfyui / out / out/evidence / out/smoke / jobs / tests / scripts） | CPU | B0-①（文件计数） | — （起点） | 低（目录树 + 十节标题 brief，见 `tasks.md §四.3` N1 brief） | `README.md` 存在且 `^## ` 计数=10；`len(DIRS_N1)==16 and all(os.path.isdir(d))` | 无（起点，失败重跑） | `out/evidence/N1_bootstrap.json` | 未闭合（未开始） |
| **N2** `[V]` | `scripts/preflight_env.py` · `.eureka/documents/20261215_模块0_页面文件与缓存盘前置.md` | 系统（页面文件设置 + **重启**）；无 GPU 计算 | B0-②（重启后一次） | N1 | 低（单脚本 + 系统命令 + 原值记录） | `python scripts/preflight_env.py --json` rc=0 且 `pagefile_drive=="D:" ∧ pagefile_max_mb>=32768 ∧ avail_mb>=6144 ∧ d_free_gb>=144 ∧ caches_on_d==true`；`Win32_PageFileUsage` 原样落证据（`pagefile_raw`）；留痕文档存在 | 页面文件恢复原值（原值记在留痕文档） | `out/evidence/N2_preflight.json` | 未闭合（未开始） |
| **N3** `[V·F-1·F-2]` | `engines/comfyui/**`（**含** `engines/comfyui/ComfyUI/custom_nodes/**`，唯一写者：N3；portable 解压 + `extra_model_paths.yaml` + `user/ temp/ logs/`） · `scripts/comfyui_ctl.py` | 网络（~2–7GB）· 磁盘 ~6GB · GPU（启动探一次） | B0-③（`/system_stats` 200 + 行为校验） | N1, N2 | 中（启动参数真名清单 + 目录映射 + F-1 attention 分叉裁决 + **F-2 loader 选型（custom_nodes 安装）**） | `comfyui_ctl.py start` 后 `GET /system_stats` 200 且含 `comfyui_version`；`cmdline`（argv **数组**）**逐 token** 含 `--disable-auto-launch`、`["--reserve-vram","1"]`、6 个目录参数（非子串匹配）；`extra_model_paths.yaml` 可解析；安装目录在 D 盘；**行为**：`browser_spawned_by_engine == false`（启动前后浏览器 PID 快照差为空；若 portable `.bat` 的 `--windows-standalone-build` 触发 auto-launch → 去掉该 flag 并记录） | 删 `engines/comfyui` 重装（URL/版本/sha256 记 `N3_engine.json` 可复现） | `out/evidence/N3_engine.json` | 未闭合（未开始） |
| **N4** | `assets/models/{checkpoints,loras,vae,controlnet,upscale_models/{esrgan,realesrgan,swinir}}/**` · `assets/models/MANIFEST.json` · `out/evidence/N4_src_before.json` | 磁盘（D→D 只读复制 25.86GB / 24.09GiB） | B0-④（字节对账 + 源未变比对） | N1 | 低（H §11 清单 + 复制纪律） | 复制集字节合计 == **25,861,543,697**、文件数 == **42**（3 ckpt + 2 sidecar + 28 LoRA + 2 VAE + 1 CN + 6 upscale）；`MANIFEST.json` 每条 `{path,bytes,sha256,domain}`；**源未变**：复制前快照 `N4_src_before.json`（`[{path,bytes,mtime_ns}]`）与复制后同式遍历**逐项相等** | 重跑复制（幂等；不删源、不删已成功项） | `out/evidence/N4_manifest.json` | 未闭合（未开始） |
| **N5** | `assets/models/{diffusion_models,text_encoders,unet,audio}/**` · `assets/models/upscale_models/{flashvsr,seedvr2}/**` · `assets/models/DOWNLOADS.json` · `scripts/fetch_models.py`（**不含** `engines/**`：custom_nodes 归 N3 单写） | 网络（~62.6–64.1GB）· 磁盘 | B0-⑤（sha256 校验） | N1, N2 | 中（模型清单 + 体积/许可/节点名；F-2 选型结果由 N3 产出、N5 消费） | `DOWNLOADS.json` 每条 `{name,path,bytes,sha256,source_url,license}` 且磁盘字节一致；最小集 = Z-Image(`int8_convrot` 6.2GB, `qwen_3_4b_fp8_mixed` 5.63GB, `z-image-ae` 0.32GB = 12.15) + Music3(`dit_int8` 2.50, `TE pruned int8` 9.20, `DAV` 0.217, GGUF DiT `Q4_K_M` 1.49 = 13.41) + H3 `balanced`(GGUF DiT Q4_K ~10.64GiB/11.6GB, TE `Q2_K_M` 12.20GiB=13.10GB 或 `DHQ` 12.65GB, video VAE int8 2.62, audio VAE fp32 0.58, Turbo LoRA 1.82 = **29.3–29.7**) + FlashVSR 3.5 + SeedVR2 3B int8 3.5 + VAE 0.5 = **7.5**；**合计 62.4–62.8GB**（12.2+13.4+29.3..29.7+7.5）；缺失 → 不闭合 | 单文件重下（幂等校验）；已成功项保留 | `out/evidence/N5_downloads.json` | 未闭合（未开始） |
| **N6** | `adapters/core.py` | CPU（零 GPU、零网络） | B1-①（自测） | N1 | 中（A §2.1/§4.5/§5.1/§7.2 契约 + 退出码映射） | `import adapters.core` 成功；自测覆盖 atomic_write / unique_path / sha256 / Deadline / redact / emit_result 三态 / classify_error 七值；`--json` 键集 **== `spec §6.8` 冻结 27 键**（集合相等）；`core.COMPLIANCE_BANNER` 常量含 `MiniMax H3` 与 `MiniMax-Music3`（C9 前置） | 重写该文件（无外部依赖） | `out/evidence/N6_core_selftest.txt` | 未闭合（未开始） |
| **N7** | `adapters/cli.py` | CPU（零 GPU、零网络） | B1-②（自测） | N6 | 中（19 通用 flags + 参数引擎字段表 + 校验规则） | 反射：注册通用 flags ≥19（与 `spec §6.1` 逐名对齐）；非法枚举 → rc=2；`--params-file` / `--extra-json` 深合并并可覆盖同名 flag；`--dry-run` 渲染体可 JSON 解析且假 client 调用计数 = 0 | 回到 N6 契约版本重写（不动 core） | `out/evidence/N7_cli_selftest.txt` | 未闭合（未开始） |
| **N8** | `adapters/jobs.py` · `jobs/README.md` | CPU（锁文件 + 假队列） | B1-③（自测） | N6 | 中（job 台账 schema + 锁 stale 阈值） | 假后端下并发两 job：第 2 个 `status=queued`；`.gpu.lock` 独占创建 + stale 120s 回收；`jobs/<id>/job.json` 仅追加状态迁移；`--async` 返回 `task_id`；`query/list/download/delete` 假后端四通；deadline 到期 rc=5 且 `task_id` 保留 | 回 N6；抖动只影响 jobs 自身 | `out/evidence/N8_jobs_selftest.txt` | 未闭合（未开始） |
| **N9** | `adapters/image.py` · `adapters/workflows/image/*.json` | CPU（`/object_info` 干校验，不采样；GPU 留给 B4） | B2-①（dry-run 字段 + 校验拒例） | N4, N5, N6, N7, N8 | 中高（H §2/§3/§4/§6 + `spec §7.3`） | 4 引擎 workflow 模板齐（`sdxl_illustrious` / `sdxl_wai` / `sdxl_realvis` / `zimage_turbo`）；`--dry-run --json` **键集 == `spec §6.8` 冻结 27 键**（集合相等）；引擎域 LoRA 跨档 rc=2；分辨率非 64/16 倍数 rc=2；`--engine qwen_image_2512` rc=2；`zimage_turbo --negative` rc=2；`upscale --tier fast/std/hq --dry-run` 三档可渲染 | 回 N6/N7 契约；workflow JSON 独立可重写 | `out/evidence/N9_image_dryrun.json` | 未闭合（未开始） |
| **N10** | `adapters/video.py` · `adapters/workflows/video/*.json` | CPU（dry-run；GPU 留 B4） | B2-② | N4, N5, N6, N7, N8 | 中高（F §4.1/§5.3 + I §2.1） | 三档 `--dry-run --json` 可渲染（safe/balanced/quality）且渲染体含 DiT/TE/VAE 文件名与 steps/resolution/length；`--resolution 768p` → 1344×768；面积 >1,032,192 rc=2；`--turbo off --steps 4` rc=2；`--ctx-ir` / `--regenerate` rc=2；`upscale --tier fast/std/hq --dry-run` 三档可渲染且 remux 命令含 `-map 0:v:0 -map 1:a:0 -c:v copy -c:a copy` | 同上 | `out/evidence/N10_video_dryrun.json` | 未闭合（未开始） |
| **N11** | `adapters/music.py` · `adapters/workflows/music/*.json` | CPU（dry-run；GPU 留 B4） | B2-③ | N4, N5, N6, N7, N8 | 中高（G §4.1/§5） | 三档 `--dry-run --json` 可渲染（safe/balanced/quality）；`--te-quant bf16` rc=2；`quality --tiled-decode off` rc=2；`safe --duration 120` rc=2；`cover` / `preprocess` / `lyrics` 子命令 rc=2；`--instrumental` 与 `--lyrics-file` 互斥规则可判 | 同上 | `out/evidence/N11_music_dryrun.json` | 未闭合（未开始） |
| **N12** | `tests/test_offline.py` | CPU（stdlib unittest；假后端；零网络零 GPU） | B3-①（`python -m unittest discover -s tests -v`） | N9, N10, N11 | 中（8 组用例矩阵 A–H） | 测试全绿、用例 ≥30、8 组（A 校验 / B 退出码 / C 契约字段 / D dry-run 零调用 / E 落盘 / F 锁与 deadline / G 显式 rc=2 / H 日志遮蔽）每组 ≥3 例；运行时断 socket 未被调用 | 回 N9–N11 修；测试自身缺陷可单点重写 | `out/evidence/N12_unittest.txt` | 未闭合（未开始） |
| **N13** | `docs/00_shared.md` · `docs/00_{image,video,music}_spec.md` · `docs/0{1,2,3}_{image,video,music}_adapter.md` · `docs/04_smoke_evidence.md`（模板占位） · `docs/compliance.json` · `README.md`（定稿） · `scripts/check_readme_examples.py` · `scripts/check_compliance.py` | CPU | B3-②（示例命令 dry-run + 合规断言） | N9, N10, N11（+N1 同文件串行） | 中高（全量 flag 表与档位表） | `python scripts/check_readme_examples.py` 全通过（README 每条示例命令 `--dry-run` rc=0 且 `--json` 可解析）；README `^## ` = 10；docs 8 份 + `docs/compliance.json` 存在；`python scripts/check_compliance.py --json` rc=0（C9 全条款断言，非 grep）；README §6 写明 rc=5 须靠 `api_code` 分辨 | 回 N9–N11 校 flag；文档可重写 | `out/evidence/N13_docs_check.txt` | 未闭合（未开始） |
| **N14** | `out/smoke/image/**` · `out/evidence/N14_image_smoke.json` | **GPU（锁）** · ComfyUI server · 网络无 | B4-①（真机） | N3, N12 | 低（命令 + 判据） | ①`image.py generate --engine sdxl_illustrious --resolution 1024x1024 --seed 42 --json` rc=0、`files[0].bytes>0`、sha256 复算一致、图像尺寸 == 1024×1024、`elapsed_s ≤ 300`；②`image.py upscale --tier fast --scale 2 --input <①产物> --json` rc=0 且输出 = 2048×2048 | 降 `--resolution 832x1216` 重试 1 次；再失败 → 回 N3 查 `/system_stats` 并按 rc=7 归因 VRAM | `out/evidence/N14_image_smoke.json` | 未闭合（未开始） |
| **N15** | `out/smoke/video/**` · `out/evidence/N15_video_smoke.json` | **GPU（锁）** · ComfyUI server | B4-②（真机） | N3, N12 | 低 | `video.py generate --tier balanced --resolution 480p --duration 5 --turbo on --steps 8 --seed 42 --json` rc=0；ffprobe `nb_frames=124`、`r_frame_rate=24/1`、存在 audio stream；`elapsed_s ≤ 300`；`video.py upscale --tier fast --scale 2 --audio copy` rc=0 且输出 ffprobe 仍有 audio stream | 换 `--tier safe`（Q3 DiT）重试 1 次；再失败 → rc=7 归因 + 回 N3 | `out/evidence/N15_video_smoke.json` | 未闭合（未开始） |
| **N16** | `out/smoke/music/**` · `out/evidence/N16_music_smoke.json` | **GPU（锁）** · ComfyUI server | B4-③（真机） | N3, N12 | 低 | `music.py generate --tier balanced --duration 30 --seed 42 --instrumental --json` rc=0；ffprobe `duration ∈ (5,31]`s、`sample_rate ≥ 32000`、`channels == 2`；`elapsed_s ≤ 300` | 换 `--tier safe`（GGUF Q4_K_M DiT + `--duration 30`）重试 1 次；再失败 → 回 N3 | `out/evidence/N16_music_smoke.json` | 未闭合（未开始） |
| **N17** | `docs/04_smoke_evidence.md`（填实） · `out/evidence/reconcile.json` · `scripts/reconcile_smoke.py` | CPU（读证据；ffprobe/ffmpeg CLI） | B5-①（对账） | N13, N14, N15, N16 | 低 | `python scripts/reconcile_smoke.py --json` 全绿：三模块产物 sha256 复算 == 记录、bytes>0、ffprobe 数值 == 声明、`elapsed_s ≤ 300`；`docs/04_smoke_evidence.md` 每项含「判据 / 命令 / 原始输出 / 三值结论」四段 | 回对应 N14/15/16 重跑；文档段回 N13 模板 | `out/evidence/reconcile.json` | 未闭合（未开始） |
| **N18** `G2` | 根 `current-note.md` | CPU | B5-②（G2） | N17 + 人类 [V] | 低（主线程自持） | `current-note.md` 七字段齐（四锚已读记录 / 已闭合 / 未闭合 / 当前不可判定 / 下一步 / 回退点 / 全局状态）；Homura 对齐事务记录存在 | 回 N17 补证据；不得跳 G2 宣称全局闭合 | `current-note.md` 原文 + Homura 事务 | 未闭合（未开始） |

---

## 三、判据 ↔ 节点 双向映射（SP-01；无漏无余；**R1 修正：分「直接判定 / 前置支撑」两列**）

> **口径**：**直接判定** = 该节点的闭合信号本身就是判据的判定证据（证据文件直接支撑判据）；**前置支撑** = 该节点为判据的判定提供必要前置产物（契约/命令面/工具），**不单独构成判据判定**。SP-03 的「偏」由本列消解。

| 判据 | 直接判定节点 | 前置支撑节点 | 节点数（直/前） |
|---|---|---|---|
| C1 | N2, N3 | N1（骨架） | 2 / 1 |
| C2 | N4, N5 | N1 | 2 / 1 |
| C3 | N6, N7, N9, N10, N11 | — | 5 / 0 |
| C4 | N7, N9, N10, N11, N12 | — | 5 / 0 |
| C5 | N8, N12 | N6 | 2 / 1 |
| C6 | N12 | N9, N10, N11（被测对象） | 1 / 3 |
| C7 | N14, N15, N16, N17 | N9, N10, N11（命令面）+ N12（通道 A 门） | 4 / 4 |
| C8 | N13, N17 | N1（README 壳） | 2 / 1 |
| C9 | N13 | N6（`COMPLIANCE_BANNER` 常量）+ 人类 [V]（T-1 签收） | 1 / 1 |
| C10 | N9, N10, N11, N12 | — | 4 / 0 |
| G2 | N18 | N17 | 1 / 1 |

反查（每节点至少一条「直接」或「前置」）：N1→C8(前),C1(前),C2(前)｜N2→C1｜N3→C1｜N4→C2｜N5→C2｜N6→C3,C9(前)｜N7→C3,C4｜N8→C5｜N9→C3,C4,C10,C7(前),C6(前)｜N10→C3,C4,C10,C7(前),C6(前)｜N11→C3,C4,C10,C7(前),C6(前)｜N12→C4,C5,C6,C10,C7(前)｜N13→C8,C9｜N14→C7｜N15→C7｜N16→C7｜N17→C7,C8,G2(前)｜N18→G2。
**错位清单**：空（漏 0 / 余 0 / 偏 0）。每节点至少 1 条（直接或前置），无余节点（无节点不承载任何判据）。

---

## 四、冲突图（边分类 + 依据）

### 4.1 严格依赖边（串行边；阻断性门禁）

| 边 | 若并行具体坏在哪 |
|---|---|
| N1→N2,N3,N4,N5,N6 | 无目录/无 README 壳 → 写入点落空 |
| N2→N3,N4,N5 | N2 含**重启**（页面文件生效）→ 重启会打断任何在跑的复制/下载；且 N3/N5 需页面文件兜底 |
| N6→N7, N8 | 二者 import core 的 `MmxError`/`Deadline`/`emit_result`/`classify_error`；core 未定则签名漂移 |
| N4,N5→N9,N10,N11 | workflow 模板必须引用**已存在**的权重文件（否则模板名不可校验、`--dry-run` 文件名错） |
| N7,N8→N9,N10,N11 | 适配器由参数引擎注册 flag、由 jobs 取锁；契约未定即写 = 返工 |
| N9,N10,N11→N12 | 测试 import 三适配器与 workflow 清单（行动点 = 闭合判据，复合不拆，D1 §二） |
| N9,N10,N11→N13 | 文档的 flag 表 / 档位表必须与实现一致（可 grep 对照） |
| N12→N14,N15,N16 | **闸门策略**：通道 A 全绿才进通道 B（离线优先，`spec §九`） |
| N3→N14,N15,N16 | 无 server 无 live |
| N13→N17 | 同文件 `docs/04_smoke_evidence.md`（N13 建模板 → N17 填实）= 同文件两写者 |
| N14,N15,N16→N17 | 证据是下游输入 |
| N17→N18 | G2 以 C1–C10 证据为前提 |

### 4.2 调度边（共享装置 / 共享目录；**已配调度，不减路**）

| 共享面 | 涉及点 | 调度设计（§七） |
|---|---|---|
| **GPU 单卡 12GB**（+ ComfyUI 单实例） | N3（启动/探一次）、N14、N15、N16、任何临时真机验证 | `jobs/.gpu.lock` 独占锁 + `queued` 等待；单队列串行（H §9.1） |
| **网络带宽** | N3（portable ~2–7GB）、N5（~62.4–62.8GB） | net token 错峰：N3 下载完成 → 放行 N5 下载 |
| **磁盘 D（177.1GB 实测空闲）** | N3,N4,N5 + 运行期产物 | 建仓期门 `d_free_gb ≥ 144`（预算 131.3–131.7GB，§八 H14）；运行期门 ≥ 30（建成后余 45.4–45.9）；写面文件级无交 |
| **`adapters/` 目录** | N6,N7,N8,N9,N10,N11 | 文件级隔离（各写各文件）→ 并行；仅共享目录不构成写面冲突（D1 §三 注） |
| **`assets/models/upscale_models/`** | N4（`esrgan|realesrgan|swinir`）、N5（`flashvsr|seedvr2`） | 子目录隔离 → 并行 |
| **`docs/04_smoke_evidence.md`** | N13 → N17 | 已声明串行边（见 4.1） |
| **`out/evidence/`** | N1..N18 各写专属文件 | 文件名带点号前缀（`N<k>_*`）→ 文件级不相交 |
| **`jobs/` 运行期目录** | N8（`jobs/README.md`）+ 运行期 job | 时序自然（N8 建目录说明 → B4 才产生 job） |

> 未发现「减路回避」项：全部共享面均有调度设计或已声明串行边（C1 自检通过）。
> **单写面声明（R2 P2-1 修正）**：`engines/comfyui/**`（含 `engines/comfyui/ComfyUI/custom_nodes/**`）**只归 N3**；N5 写面不含 `engines/**` → **无共享写面**（本表不需登记，写面两两不交见 §5.2 步骤 3）。

### 4.3 并行边（无关系 → 进独立集）

见 §五。

---

## 五、最大独立集与并行宽度（**R1 重算**：|S|max = 5；逐层上界 + 链覆盖证明）

**独立集定义**（本文件口径，可复算）：集合内逐对满足 ①写面文件级不相交 ②在**严格依赖的传递闭包**上两两不可比 ③装置可共存或已配调度。

### 5.1 严格依赖边表（直接边；复算的全部输入）

| 边（直接） | 依据（矩阵「严格依赖」列） |
|---|---|
| N1 → N2, N6 | N2/N6 依赖列 = N1 |
| N2 → N3, N4, N5 | N3/N4/N5 依赖列 = N1, N2 |
| N6 → N7, N8 | N7/N8 依赖列 = N6 |
| N4, N5, N6, N7, N8 → N9, N10, N11 | N9/N10/N11 依赖列 = N4,N5,N6,N7,N8 |
| N9, N10, N11 → N12, N13 | N12/N13 依赖列 = N9,N10,N11 |
| **N1 → N13**（**R2 S2-10 补**：同文件串行 — `README.md` N1 写壳 → N13 定稿；矩阵 N13 行注「+N1 同文件串行」） | N13 依赖列备注；不影响闭包（N1 已是 N13 的传递祖先：N1→N2→N4→N9→N13） |
| N3, N12 → N14, N15, N16 | N14/N15/N16 依赖列 = N3, N12 |
| N13, N14, N15, N16 → N17 | N17 依赖列 = N13,N14,N15,N16 |
| N17 → N18 | N18 依赖列 = N17 + 人类 [V] |

> **写面唯一性声明（R2 P2-1 修正）**：`engines/comfyui/**`（含 `engines/comfyui/ComfyUI/custom_nodes/**`）**只归 N3 单写**；N5 写面**不含** `engines/**`。故 N3∩N5 = ∅，按定义① 两者写面不相交。

### 5.2 复算步骤（第三方按序执行即得同一数）

**步骤 1 — 传递闭包（祖先集）**

| 点 | 祖先（传递闭包，不含自身） | 秩 r（最长路径，N1=0） |
|---|---|---|
| N1 | ∅ | 0 |
| N2 | {N1} | 1 |
| N3 | {N1,N2} | 2 |
| N4 | {N1,N2} | 2 |
| N5 | {N1,N2} | 2 |
| N6 | {N1} | 1 |
| N7 | {N1,N6} | 2 |
| N8 | {N1,N6} | 2 |
| N9 | {N1,N2,N4,N5,N6,N7,N8} | 3 |
| N10 | {N1,N2,N4,N5,N6,N7,N8} | 3 |
| N11 | {N1,N2,N4,N5,N6,N7,N8} | 3 |
| N12 | {N1,N2,N4,N5,N6,N7,N8,N9,N10,N11} | 4 |
| N13 | {N1,N2,N4,N5,N6,N7,N8,N9,N10,N11} | 4 |
| N14 | {N1,N2,N3,N4,N5,N6,N7,N8,N9,N10,N11,N12} | 5 |
| N15 | 同 N14 | 5 |
| N16 | 同 N14 | 5 |
| N17 | {N1..N16}（全部 16 个） | 6 |
| N18 | {N1..N17} | 7 |

**步骤 2 — 分层（同秩 = 同层；同层两点不可能有路径，因路径使秩严格递增 → 同层必为反链）**

| 层 | 点 | 层大小 |
|---|---|---|
| L0 | {N1} | 1 |
| L1 | {N2, N6} | 2 |
| **L2** | **{N3, N4, N5, N7, N8}** | **5** |
| L3 | {N9, N10, N11} | 3 |
| L4 | {N12, N13} | 2 |
| L5 | {N14, N15, N16} | 3 |
| L6 | {N17} | 1 |
| L7 | {N18} | 1 |

合计 1+2+5+3+2+3+1+1 = **18** ✓。

**步骤 3 — 下界（反链存在性，|S| ≥ 5）**
`S = L2 = {N3, N4, N5, N7, N8}`。逐对核 ②：N3/N4/N5 的祖先 = {N1,N2}（互不含对方）；N7/N8 的祖先 = {N1,N6}；两组祖先互不相交且都不含对方成员 → **5 个点两两不可比** ✓。核 ①写面（**R2 P2-1 修正后的完整枚举**；与 §二 矩阵逐字一致）：
- N3 = `engines/comfyui/**`（含 `engines/comfyui/ComfyUI/custom_nodes/**`） + `scripts/comfyui_ctl.py` + `out/evidence/N3_*`
- N4 = `assets/models/{checkpoints,loras,vae,controlnet,upscale_models/{esrgan,realesrgan,swinir}}/**` + `assets/models/MANIFEST.json` + `out/evidence/N4_*`
- N5 = `assets/models/{diffusion_models,text_encoders,unet,audio}/**` + `assets/models/upscale_models/{flashvsr,seedvr2}/**` + `assets/models/DOWNLOADS.json` + `scripts/fetch_models.py` + `out/evidence/N5_*`（**不含 `engines/**`**）
- N7 = `adapters/cli.py` + `out/evidence/N7_*`
- N8 = `adapters/jobs.py` + `jobs/README.md` + `out/evidence/N8_*`

逐对包含判定（路径前缀）：N3 ⊄ N5（N5 无 `engines/`）／N3 ⊄ N4／N3 ⊄ N7／N3 ⊄ N8／N4 与 N5 子目录分域（`{checkpoints,loras,vae,controlnet,upscale_models/{esrgan,realesrgan,swinir}}` vs `{diffusion_models,text_encoders,unet,audio,upscale_models/{flashvsr,seedvr2}}`）／N7 与 N8 仅共享 `adapters/` 目录、文件级不交 → **两两不交** ✓（10 对逐对核，0 交集）。核 ③装置：N3 网络 + GPU 探一次、N5 网络 → 已配 net token 错峰（S3）；N4 磁盘；N7/N8 CPU → 可共存/已调度 ✓。⇒ **|S| ≥ 5**。

**步骤 4 — 上界（链覆盖存在性，宽度 ≤ 5；Dilworth 对偶：链覆盖数 = 最大反链数）**

| 链 | 成员 | 链长 | 链内可比性依据（逐对相邻边） |
|---|---|---|---|
| C1 | N1 → N2 → N4 → N9 → N12 → N14 → N17 → N18 | 8 | N1→N2 ✓；N2→N4 ✓；N4→N9 ✓；N9→N12 ✓；N12→N14 ✓；N14→N17 ✓；N17→N18 ✓ |
| C2 | N6 → N7 → N10 → N13 | 4 | N6→N7 ✓；N7→N10 ✓；N10→N13 ✓ |
| C3 | N8 → N11 → N15 | 3 | N8→N11 ✓；N11→N15（经 N12）✓ |
| C4 | N5 → N16 | 2 | N5→N16（经 N9→N12）✓ |
| C5 | N3 | 1 | — |

链长合计 8+4+3+2+1 = **18** = 全部点数，且链间两两不交 → **链覆盖数 = 5** ⇒ **宽度 ≤ 5**。
**合并步骤 3 与 4 → 最大反链 = 最大独立集 = 5（恰为 {N3,N4,N5,N7,N8}）**。

### 5.3 结论（声明值 = 复算值）

| 量 | 值 | 说明 |
|---|---|---|
| **最大独立集 \|S\|max** | **5** | 达到者：`{N3, N4, N5, N7, N8}`（= L2 全层）；下界见 §5.2 步骤 3，上界见步骤 4（5 链覆盖） |
| **结构并行宽度上限** | **5** | B4 取最大：未把无冲突点塞进不同批次；无 \|S\| ≥ 6 的集合（§5.2 步骤 4 证） |
| **实际执行宽度** | **4** | = 5 − 1：**net token（S3）把 N3↔N5 串行化**（N3 的 portable 下载与 N5 的 ~63GB 下载不同时占带宽）→ L2 被拆成两个子窗 W2/W3，峰值见下表 |
| 并行度上限声明 | 无固定自限 | 同时活跃子代理数 ≈ 根 1 + 组领 ≤3 + 叶 ≤4；资源门（S6）动态收窄 |

**执行窗口表（实际宽度推导，可复算）**

| 窗 | 点 | 宽 | 触发/约束 |
|---|---|---|---|
| W0 | N1 | 1 | 起点 |
| W1 | N2 | 1 | 重启屏障（S5）：重启打断一切 → 独占 |
| W2 | N3, N4, N6 | 3 | N2 完成后：N3/N4 可开，N6（秩 1，依赖仅 N1）同窗 |
| **W3** | **N4（若未完）, N5, N7, N8** | **≤4** | N6 完成 → N7/N8 开；N3 下载完成 → 放 net token → N5 开 |
| W4 | N9, N10, N11 | 3 | B2 |
| W5 | N12, N13 | 2 | B3 |
| W6 | N14, N15, N16 | 1（排队） | GPU 锁串行（S1）；结构上 3 可并行但装置收窄 |
| W7 | N17 | 1 | 收口 |
| W8 | N18 | 1 | G2（主线程） |

峰值 = **W3 的 4**（`{N4,N5,N7,N8}`）；W2 = 3。故实际宽度 **4**（5 结构机会 − 1 net token 冲突）。

---

## 六、委派树（每层过「闭包 / 接口 / 净收益」三问）

```
根（主线程，集群根；全局调度 + 人类 [V] 唯一出口 + G2 写者）
├─ 中层 G-B0「环境基建组」(general) ── 叶 N2 [V]、N3 [V·F-1·F-2]、N4、N5
│     组级产品：`out/evidence/A_setup_baseline.json`（引擎 base-url + /system_stats 快照 + 模型清单 + 磁盘余量声明）
├─ 中层 G-B1「共享层组」(general) ── 叶 N6、N7、N8
│     组级产品：`out/evidence/A_shared_contract.json`（导出符号 + 错误码七值 + 通用 flags 清单 + job schema）
├─ 中层 G-B2「三适配器组」(general) ── 叶 N9、N10、N11
│     组级产品：`out/evidence/A_adapters_parity.json`（三份 `--dry-run --json` 键集 == `spec §6.8` 冻结 27 键，集合相等；三模块档位/校验矩阵）
├─ 中层 G-B4「冒烟组」(general) ── 叶 N14、N15、N16（GPU 锁串行）
│     组级产品：`out/evidence/A_smoke_bundle.json`（三模块证据索引 + preflight 快照 + 时间窗记账）
├─ 直派叶 N12（tests/test_offline.py）        ← 建层三问后扁平（无组级共享/无共享装置）
├─ 直派叶 N13（docs 五件套 + README 定稿）    ← 同上（写面独立，无共享窗口）
├─ 直派叶 N17（冒烟收口与对账）
└─ 主线程自持 N18（**G2**，closeout）+ T-M0（B0 前创建根 current-note.md 七字段骨架）；[V] 节点（N2 系统改动 / N3 F-1 / N5 F-2 / 交付前）的 question 由根出口执行
```

**逐层准入三问（证据）**

| 拟建层 | ① 闭包证据（独立闭合判据清单） | ② 接口证据（跨界边入接口表） | ③ 净收益（省下的父层注意力 > 管理开销） | 结论 |
|---|---|---|---|---|
| G-B0 | 组级判据 = C1+C2 两判据在本组叶闭合（N2/N3 → C1；N4/N5 → C2） | 消费方 = G-B2（权重文件名清单）、冒烟组（base-url）；共享 = 网络/磁盘 → 入 §七 | 4 叶共享**同一磁盘/网络窗口**（N3↔N5 必须错峰）→ 组内调度优于父层 | **建层** |
| G-B1 | 组级判据 = C3/C4/C5 的契约面（core/cli/jobs 导出与错误码） | 消费方 = G-B2（import 面）、N12 → 入接口表 | 三模块共用同一 core/cli/jobs 契约；一处冻结胜过三处各自演化 | **建层** |
| G-B2 | 组级判据 = 三份 dry-run 键集 == 27 键（**集合相等**）+ 校验矩阵同形 | 消费方 = N12（import）、N13（flag 表）、冒烟组（命令） | 同形性必须被一处对账（否则 docs/tests 三处打架） | **建层** |
| G-B4 | 组级判据 = C7（三模块各一真机产物 + 探针 + ≤5min） | 消费方 = N17（证据） | 3 叶共享**同一 GPU 单卡窗口**（必须串行）→ 组内锁调度 | **建层** |
| （不建层）N12 / N13 / N17 | 无组级产品、无共享装置、写面互不相交 | — | 建层 = 空壳层（纯转发） | **扁平直派** |

**接口表（相邻单元跨界，全部入表）**

| 单元 A → B | 我产出（A 给什么） | 我依赖（B 要什么） | 共享什么 |
|---|---|---|---|
| G-B0 → G-B2 | `A_setup_baseline.json`（server base-url、权重文件名清单、`MANIFEST`/`DOWNLOADS`） | 权重文件名 + engine 目录名 | 磁盘、网络、ComfyUI 进程 |
| G-B1 → G-B2 | `A_shared_contract.json`（core 导出、`classify_error` 七值、19 flags、job schema） | import 名 + flag 名 + 错误枚举 | `adapters/` 目录 |
| G-B2 → N12 | 适配器可导入面 + workflow 清单 | 同上 | — |
| G-B2 → N13 | 真实 flag 面 + 档位表 + 已知坑 | 同上 | README.md（N1→N13 串行写） |
| N12 → G-B4 | 离线测试全绿报告（通道 A 门） | 放行信号 | — |
| N13 → N17 | `docs/04_smoke_evidence.md` 模板段 | 填实 | 同文件（串行） |
| G-B4 → N17 | 三模块证据 JSON + 产物 | `reconcile_smoke.py` 读入 | GPU 锁（组内） |
| 根 → 全部 | 四锚 + `[V]` 裁决 + 闸门包裁决 | — | — |

**树级自检（F 组）**：F1 每层三问在案 ✓｜F2 接口表覆盖所有跨界边（写面/装置/依赖）✓｜F3 叶 = 单点工作包（单写面 / 判据可机判 / brief 可隔离）✓｜F4 无空壳层（N12/N13/N17 已扁平）✓｜F5 每层有净收益说明；深度 2（root→lead→leaf），由结构读出 ✓｜F6 跨簇共享面有调度（§七）✓。

---

## 七、调度设计

| # | 调度项 | 设计 | 落点 |
|---|---|---|---|
| S1 | **GPU 串行锁** | `jobs/.gpu.lock` 独占创建（`O_CREAT|O_EXCL`）；持锁者写 `{pid, task_id, ts}`；拿不到锁 → job `queued` 轮询（不报错，受 `--deadline` 截断）；stale 阈值 120s 回收；释放 = 删除锁 + job 终态 | `adapters/jobs.py`（N8）；N14–16 走它 |
| S2 | **单 ComfyUI 单实例** | `scripts/comfyui_ctl.py`（start/stop/health）为唯一启停口；不允许多实例（H §9.1）；启动参数固定表（`spec §五`）；`--user-directory` 等目录启动前预建 | N3 |
| S3 | **下载错峰** | net token `jobs/.net.token`：N3 下载（portable）持 token → 完成/失败即释放 → N5 下载开始；N4（本地 D→D 复制）不占网络可并行 | G-B0 组内调度 |
| S4 | **离线优先** | B1 / B2 / N12 全零 GPU 零网络（假后端）→ 先全绿才进 B4；真机只做「机器不可替代的端到端行为」 | N12 → N14–16 门 |
| S5 | **重启单点** | N2 系统改动 + 重启是 B0 第一道门（重启后所有点才开跑）→ 避免重启打断并行任务 | topology §一 门 |
| S6 | **资源门（每点 spawn 前）** | `avail ≥ 6144MB`（目标 8192）；`d_free_gb ≥ 144`（建仓期，见 §八 H14）/ `≥ 30`（运行期；建成后余 45.4–45.9，门可满足）；GPU 锁空闲；不满足 → 停手上报（AGENTS §4.16-7）；本仓独立目录、**无跨支线共享面**（AGENTS §4.15 不触发） | `scripts/preflight_env.py`（N2） |
| S7 | **单次 ≤5min 冒烟** | N14/N15/N16 各 `elapsed_s ≤ 300`（硬断言）；长任务用 `--deadline`（视频默认 1800 / 音乐 1200 / 生图 300）属 DUT 工作负载，超时 rc=5 保留 task_id | N14–16 + `adapters/cli.py` |
| S8 | **验证批次合并** | 每点只跑自己的判据命令：B0 一次 preflight、B1 三次自测、B2 三次 dry-run、B3 一次 unittest + 一次 README 示例检查、B4 三次真机、B5 一次对账（不每点跑全量） | 各点验证批次列 |
| S9 | **切档清场协议** | 跨引擎切档（SDXL ↔ Z-Image / H3 / Music3）前：上一 job `succeeded` → 可选 `POST /free {unload_models:true, free_memory:true}` → 轮询 `/system_stats`（≤5s，每 250ms）→ 再提交（H §9.3，`[推断]` 推荐协议） | `adapters/jobs.py` + workflow 提交前钩子 |
| S10 | **错误归因** | rc=7（VRAM/队列）→ 不自动重试、提示人工；rc=5（deadline）→ 保留 task_id 可续查；rc=4（后端 failed）→ 取 `/history/{id}` `status_str=="error"` 详情入 `error.hint` | `adapters/core.py`（N6） |

---

## 八、假设清单（已验证 vs 推断；**推断不得用于合并 / 拆分**）

| # | 假设 | 等级（**三分枚举，R1 统一**） | 影响到的点 | 若不成立 |
|---|---|---|---|---|
| H1 | 本机 `127.0.0.1:8188` 可绑、空闲 | **已验证**（H §9.4 / E 篇） | N3, N14–16 | 换端口（`--port`），改 `--base-url` 默认 |
| H2 | H3 本地无 Context-IR / Regenerate-2K | **已验证**（官方，F §5.4） | N10, N12 | 若未来开放 → 追加批 |
| H3 | ComfyUI 单进程单队列串行；多客户端共享队列 | **已验证**（H §9.1） | N8, S1/S2 | — |
| H4 | 启动 flag 真名（`--base-directory` / `--models-directory` / `--extra-model-paths-config` / `--output-directory` / `--input-directory` / `--temp-directory` / `--user-directory` / `--reserve-vram` / `--disable-auto-launch`） | **已验证**（H §10.2） | N3 | 名字偏差 → 以 `main.py --help` 为准（N3 内落证据） |
| H5 | 必需集 = **25,861,543,697 B / 42 文件** | **已验证**（H §11 实测字节） | N4 | 复算不等 → 逐项核（H §11.1–11.5 有逐文件字节） |
| H6 | 4070 12GB 上 H3 `safe/balanced` 不换页、5s 1.5–3.5min | **推断**（F §4.1，全部 12GB 实测都在 32GB RAM 机） | N15, 重开条件 4 | N15 实测 >5min 或换页 → 默认档改 `safe` |
| H7 | Music3 `safe/balanced` 60/120s 耗时与内存 | **推断**（G §4.1） | N16 | 同 N15 逻辑（降档） |
| H8 | Z-Image int8 8 步 15–30s；SDXL Illustrious 1024² 9–10s | **推断**（社区实测 H §0-4 / §3.2，未本机复现） | N14 | 超 300s → 记待核 |
| H9 | 页面文件 32–64GB 在 D 盘可设且需重启生效 | **推断**（F §4.3 / G §4.3 社区口径 + 推算） | N2 | 失败 → 重开条件 1 |
| H10 | H3 TE 需 H3 专用 GGUF loader（stock `CLIPLoaderGGUF` 对 Qwen3-VL/H3 mmproj 有缺陷） | **待核**（社区 F §6.2，节点名未定） | N5（装节点）, N10 | 需装社区节点（名字未定，F-2 分叉，N5 `[V]`） |
| H11 | `--te-quant int8` 的 H3 TE 文件/体积未在 F 定名 | **待核** | N5, N10 | 该枚举值 → rc=2 或待核后补 |
| H12 | 存量 SDXL / 10 组 LoRA 商用许可 | **待核**（D §4.2） | C9, R1 | 重开条件 5 |
| H13 | 视频超分 `fast`（ffmpeg）与 `std`（FlashVSR 124f≈56s）在 4070 上 ≤5min | **推断**（I §2.1 社区实测 + 4070 推断） | N15 | 超时 → 冒烟只留 fast |
| H14 | 磁盘预算 **131.3–131.7GB**（统一口径见下表；超分只计一次；**R2 P2-2/S2-8 修正**） | **推断**（逐项求和，D-11 的 ~123GB 口径 + F §4.1 上界差） | N2, N5 | 重开条件 2（建仓期门 = `d_free_gb ≥ 144`；运行期门 ≥ 30，见下表） |

**等级计数规则（R1 冻结）**：等级枚举 = {**已验证**, **推断**, **待核**} 三分；凡「社区实测 / 社区 / 推算 / 部分实测」一律归 **推断**（未在本机复现）；凡「无定名 / 无原文 / 未核实」归 **待核**。
→ 已验证 = H1–H5（**5**）｜推断 = H6, H7, H8, H9, H13, H14（**6**）｜待核 = H10, H11, H12（**3**）｜合计 **14** ✓（`spec.md §十` 用同一编号，**已删 A# 编号**）。

**H14 预算明细（统一口径；GN-004 R1 S-1 修正；单位 GB 十进制）**

| 项 | GB | 来源 |
|---|---:|---|
| N4 既有 SDXL 复制（必需集） | 25.9 | 25,861,543,697 B = 24.09 GiB ≈ 25.86 GB；取 25.9 |
| N3 ComfyUI portable（解压后） | 6.0 | H §10.1（解压 2–5GB；D-11 记 6；取保守 6，范围 5–7） |
| N5 · Z-Image（int8 6.2 + TE fp8 5.63 + VAE 0.32） | 12.2 | H §3.1 |
| N5 · Music3（int8 三件套 11.9 + GGUF DiT Q4_K_M 1.49） | 13.4 | G §2.1 / G §4.1 |
| N5 · H3 `balanced`（DiT 11.6 + TE 12.65 或 13.10 + VAE 3.2 + Turbo LoRA 1.82） | **29.3–29.7** | F §4.1；**小计 = 括号内明细之和**：11.6+12.65+3.2+1.82 = 29.27 → 29.3；11.6+13.10+3.2+1.82 = 29.72 → 29.7（R2 S2-8：旧值 29.5–31.0 与明细不符，已改） |
| N5 · 超分件（FlashVSR 3.5 + SeedVR2 3B int8 3.5 + VAE 0.5） | 7.5 | I §2.2（**只在 N5 计一次，不再另加**） |
| 页面文件（D 盘固定） | 32.0 | D-2 / D-11 |
| 运行期预留（outputs/comfyui + out/ + jobs + temp + logs） | 5.0 | 估算 |
| **合计** | **131.3–131.7** | 25.9+6.0+12.2+13.4+(29.3–29.7)+7.5+32.0+5.0 = 131.3（下）／131.7（上）；**精确和（未圆整）= 131.19–131.64** |
| **建仓期门（S6 / N2 / 重开条件 2）** | **`d_free_gb ≥ 144`** | 合计上界 131.7 + 余量 12 = 143.7 → 向上取整 **144** |
| **运行期门（S6 / G-7 / 停手条件 2）** | **`d_free_gb ≥ 30`** | 运行期预留 5 已计入合计；30 = 5 + 25 安全区。**可行性算式**：D 盘实测空闲 **177.1GB**（`E_local_env.md` §1.5 实测）− 预算上界 131.7 = **45.4GB**（下界 131.3 → 45.8GB；精确 177.1−131.64 = 45.46 / 177.1−131.19 = 45.91）→ **45.4 ≥ 30 ✓ 门可满足**（R2 P2-2：旧运行期门 50 > 45.4 恒假，已改 30） |

> **口径统一算式（R2 P2-2 冻结）**：`177.1 − 131.7 = 45.4`（建成后实测余量下界）≥ 运行期门 `30` ✓；`144` 建仓期门 ≤ `177.1` ✓。三处阈值同源（本表）：建仓期 `144` ／ 运行期 `30` ／ 重开条件 2 `< 144`。
> 与 D-11 的差异：D-11 记「~123GB」未计 8GB（Music3 GGUF 备选 1.49 + 运行期预留 5 + H3 上界差 ~4，且未把超分 7.5 单列）；本表按逐项求和取上界 → **建仓期门 144GB**（R1 S-1 + R2 P2-2/S2-8 修正）。`checklist.md §五 T-9` 保有该口径差作为待核。

---

## 九、重开条件（拓扑重排触发）

1. **N2 失败**（页面文件不能设 ≥32GB 或重启后不生效）→ 全盘降档：H3 默认 `safe`；quality 永不启用；重排 B0。
2. **D 盘剩余 < 144GB**（N2 实测；预算上界 131.7GB + 余量 12GB = 143.7 → 144，见 §八 H14）→ 减装：先砍 `SeedVR2 3B`（3.5GB）与 Music3 GGUF 备选（1.49GB）→ 再砍 FlashVSR（3.5GB）；重排 N5 依赖（N10/N15 需降级）。
3. **ComfyUI portable（cu130/py3.13）无法加载 H3 / Music3**（版本门槛 ≥0.33.1 / ≥0.38，H §12）→ 改 manual venv 形态（H §10.1）或降 CUDA；N3 重做。
4. **N15 实测 >5min 或换页** → 默认 tier 改 `safe`；`balanced` 标 `[推断]→未达`。
5. **存量许可核查为不可商用** → 禁用对应引擎档或换基座（`[V]`）。
6. **新增磁盘/权限类共享面**（例如需要第二个 GPU 程序）→ 按 AGENTS §4.15 起跨线协同（本仓当前**无**跨支线共享面）。
7. **`X4` 判据正本变更（SP-01..SP-09）** → 回自检并重审。

---

## 十、G2 节点

| 项 | 内容 |
|---|---|
| 节点 | **N18**（D2 示例名「N15」的等价节点；本任务因点数扩为 18，G2 落 N18） |
| 依赖 | N17（C1–C10 证据齐）+ 人类 [V]（`[V]` 是唯一闸门） |
| 顺序 | 全批结束后，主线程 closeout 执行；**先人类 [V]，再 G2**，然后 Homura 对齐 |
| 写面 | 根 `current-note.md` 七字段（**主线程写，子代理只读**；`note.md` 不替代）。**R1 修正**：该文件当前**不存在**（仓根仅 `.eureka/`）→ 由主线程 **T-M0**（`tasks.md §二 主线程任务`）在 B0 之前创建七字段骨架（状态 `未闭合`），N18 只做更新 |
| 判据 | 见 `checklist.md §一 G2` 行与 `spec §十一` |

---

## 十一、对照物清单（结构面引用；正本在 checklist）

`research/` A–J + `G_music_m3_quant_tiers` + LEDGER + V1 + V2 + **R1_gn004_review** + **`DECISIONS.md`（R1 H-3 新增，人类决策 D-1…D-12 原文）** ｜ X4 `SKILL.md` + `references/四锚规范.md` / `拆点与拓扑.md` / `自检视图.md` ｜ 本目录 5 件 ｜ `.eureka/rules/rules-0..8` ｜ 缺口 1 项：`.eureka/specs/_template/`（`checklist.md §四-7`）

---

## 十二、变更区（append-only）

| # | 日期 | 变更 | 依据 |
|---|---|---|---|
| 1 | 2026-12-15 | draft-1：18 点 / 6 批 / 冲突图 / 独立集 / 委派树 / 调度 / 假设清单 / 重开条件 初版 | spec draft-1 + research |
| 2 | 2026-12-15 | **draft-2（GN-004 R1 修正）**：**H-1** §五 全重写（依赖边表 / 传递闭包 / 分层 / 反链下界 {N3,N4,N5,N7,N8} / 5 链覆盖上界 → \|S\|max=5；实际宽度 3→**4**；执行窗口表 W0–W8；§〇 结论同步）；SOFT：S-1（H14 预算明细 131.5–133.0GB + 门 145）、S-2（工作图去「Qwen-free」+ 注 Z-Image 的 qwen3 TE 属本家族；N5 最小集分家族 GB）、S-3（§三 映射表加「直接判定/前置支撑」两列 + 反查改标）、S-4（N3 cmdline=argv 数组 + browser 行为键；N4 源未变快照 N4_src_before.json；N6 加 COMPLIANCE_BANNER；N13 加 compliance.json/check_compliance.py + rc=5 写明）、S-5（N1 16 目录 DIRS_N1）、S-8（N3 [V·F-1] / N5 [V·F-2]）、S-10（C1 行为校验）、S-12（H 等级统一三分 + 计数规则 + 删 A#）、S-11（§十 G2 写明 current-note 由 T-M0 创建） | `research/R1_gn004_review.md` H-1 + S-1,S-2,S-3,S-4,S-5,S-8,S-10,S-11,S-12 |
| 3 | 2026-12-15 | **draft-3（GN-004 R2 修正）**：**P2-1**（`engines/comfyui/**` 含 `custom_nodes/**` **只归 N3 单写**；N5 写面删 custom_nodes；§5.2 步骤 3 写面完整枚举 + 10 对逐对核；§4.2 加单写面声明；N3 `[V·F-1·F-2]`；独立集 5 / 宽度 4 不变）；**P2-2**（预算 131.3–131.7 + 建仓期门 **144** / 运行期门 **30**；§八 H14 算式 177.1−131.7=45.4≥30；S6/§九 2/§四.2 同步）；SOFT：S2-2（§六/接口表「差集=空」→ 27 键集合相等）、S2-8（H3 小计 29.3–29.7；N5 合计 62.4–62.8）、S2-10（§5.1 补 N1→N13 边）、S2-6（N3/N5 写面与 brief 同步） | `research/R2_gn004_review.md` P2-1 / P2-2 + S2-2,S2-6,S2-8,S2-10 |
| 4 | 2026-12-15 | **draft-4（人类 [V] 裁决落盘；结构无变化）**：文首＋§〇 (2) 交接状态 → 「R3 0 HARD；人类 [V] = 批准（2026-12-15）→ 待 Homura 固定」；记 F-1/F-2 待人类再裁（只阻塞 N3）、F-3 已裁「不装」（结构/预算/最小集本不含 sdxl_vae，点级矩阵与独立集 5 / 宽度 4 不变） | 人类 [V] 2026-12-15（四锚批准 + F-3=不装 + U-8=B + U-10=确认 4070 + F-1/F-2 待再裁） |
