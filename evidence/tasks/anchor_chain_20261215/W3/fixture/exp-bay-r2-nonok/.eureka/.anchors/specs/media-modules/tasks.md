# tasks.md · media-modules 执行面（批次 / [P] 组 / 三值状态 / 委派台账 / 双通道测试计划）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "media-modules",
  "claims": [
    {
      "id": "media-modules.doc.tasks",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/media-modules/tasks.md"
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
      "body_hash": "sha256:b1367f7965c0cf7ecdcdd1f94b4e0dc8bfd450657911f53ee6869ce92bacb0d5",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/media-modules/tasks.md",
          "hash": "sha256:b1367f7965c0cf7ecdcdd1f94b4e0dc8bfd450657911f53ee6869ce92bacb0d5"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-15T16:02:14+08:00"
      },
      "valid_until": {
        "dependency": "sha256:b1367f7965c0cf7ecdcdd1f94b4e0dc8bfd450657911f53ee6869ce92bacb0d5"
      },
      "provenance": "declared"
    }
  ]
}
```
> **状态**：四锚草案 **draft-4**（2026-12-15；draft-1 → R1 → draft-2 → R2 → draft-3 → **R3（0 HARD）→ 人类 [V] 裁决落盘 → 待 Homura 固定**）｜**三值状态**：`未闭合`（未进入执行；全部点为 `未闭合（未开始）`）
> **读者**：执行者、主线程 ｜ **追加批纪律**：本文件 **append-only**；新批次以新 `B<n>` 入场（自带闭合判据 / owner / 回退点），**不覆写既有闭合**（D2 §六 P4）。

---

## 〇、三段交接（执行面）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | 调研阶段：R-A..R-H 共 10 条（[LEDGER.md](research/LEDGER.md)，全部 `general` 子代理，产物落 `research/`）→ 规划阶段：P-0（本四锚草案）→ **未开始任何执行批次** |
| (2) 交接状态 | 当前处于 **人类 [V] 已给（批准，2026-12-15）→ 待 Homura 固定（T-M3）**：草案 `未闭合`；自检 / GN-004 R1–R3（0 HARD）已完成；**Homura 固定完成 → 才准进 B0** |
| (3) 最终结果 | 待执行批次 = B0 前置与环境 / B1 共享层 / B2 三适配器 / B3 离线测试与文档 / B4 通道 B 冒烟 / B5 收口（含 G2）；**已完成的执行任务 = 0** |

---

## 一、批次总览（**R1 修正：宽度 5 结构 / 4 实际；[P] 组 = 调度窗 [P0]–[P8]**）

> **[P] 组命名（R1 冻结）**：`[P<k>]` = `topology.md §五 5.3 执行窗口 W<k>` 的并行组。最大独立集 = `[P2] ∪ [P3]` 去掉 N6 = `{N3,N4,N5,N7,N8}`（= 5）；实际峰值在 W3（宽 4）。

| 批 | 名称 | 点 | [P] 组 | 装置 | 说明 |
|---|---|---|---|---|---|
| **B0** | 前置与环境 | N1–N5（5） | [P0] [P1] [P2] [P3] | 系统（重启）/ 网络 / 磁盘 | W0 N1 → W1 N2 `[V]`（重启门）→ W2 `{N3,N4,N6}` → W3 `{N4?,N5,N7,N8}` |
| **B1** | 共享层（零 GPU） | N6–N8（3） | [P2] [P3] | CPU | N6 入 W2（跨批同窗，只依赖 N1）；N7∥N8 入 W3（可与 N5 下载并行） |
| **B2** | 三适配器（零 GPU） | N9–N11（3） | [P4] | CPU | 三叶并行（写面互不相交） |
| **B3** | 离线测试与文档 | N12–N13（2） | [P5] | CPU | 通道 A + 文档五件套（可并行） |
| **B4** | 通道 B 机械活测冒烟 | N14–N16（3） | [P6] | **GPU（锁）** | 结构 3 并行，装置收窄为串行（GPU 单卡），每项 ≤5min |
| **B5** | 收口 | N17–N18（2） | [P7] [P8] | CPU | W7 N17 对账 → W8 N18 **G2**（主线程） |

**合计**：18 点（16 执行叶 + 1 收口叶 + 1 G2 主线程）｜4 个中层组 + 3 个直派叶 + 1 主线程自持｜**结构宽度上限 5（= 最大独立集 {N3,N4,N5,N7,N8}，下界反链 + 上界 5 链覆盖证毕）**，**实际执行宽度 4**（W3 峰值；5 − 1 net token 串行化 N3↔N5）（`topology.md §五`）。

> **主线程 A0（T-M0）先行**：B0 之前由主线程创建根 `current-note.md` 七字段骨架（当前不存在）→ N18 更新。

---

## 一.1 人类 [V] 裁决记录（2026-12-15；唯一权威 = 人类本轮裁决原文；本节为本面留痕）

| # | 裁决 | 落点 / 影响的任务 |
|---|---|---|
| **V-1** | **四锚获批**：人类「批准四锚，点名 Homura 固定后进入执行」→ **人类 [V] = 批准（2026-12-15）；待 Homura 固定** | 本文件 §〇 交接状态；`note.md §五 U-2 / §六`；`checklist.md §三 G-2`；门 = **T-M3（Homura 固定）→ 才准进 B0** |
| **V-2** | **F-3 = 不装**：SDXL 引擎档**不下载 `sdxl_vae`**（不开放 `--vae`；用 checkpoint 自带 VAE） | `spec.md §3.3`（新行）+ §7.3 注；`checklist.md §五 T-6`（**关闭**）；`note.md §七 F-3`（已裁）；`topology.md §二 N5` 最小集不变（本就不含 sdxl_vae） |
| **V-3** | **U-8 = B**：认定 D2 §七 必备字段充分、`_template` 缺失不阻断（不补建模板） | `checklist.md §四-7`（已裁：B）+ §四 复算命令固定期望 `False`；`note.md §五 U-8`（已裁：B） |
| **V-4** | **U-10 = 订正确认 4070**：D-6 中「4080 耗时 9–10s」应为「4070」（转述笔误）；原文 D-6 不改 | `research/DECISIONS.md` 追加 **`### D-6a`** + 引用索引行；`note.md §五 U-10`（已裁） |
| **V-5** | **F-1 / F-2 仍待人类裁决**（人类要求「充分解释后再呈裁」）→ **待人类再裁（已提请解释）**；**默认值不改**（仍按建议 A 写为默认）、`[V]` 挂点保留 | `note.md §七` F-1/F-2 标 `[V·待再裁（已提请解释）]`；`checklist.md §三 G-1b` 收窄为只开 F-1、F-2；本节下 **T-M1** 仍开者 = N2 系统改动 / F-1 / F-2 / 交付前批准 |

---

## 二、逐批任务清单（含三值状态）

### B0 · 前置与环境（N1–N5）

| Task | 名称 | [P]组 | 三值状态 | 承载判据 | 预期产物（主落点） | 失败回退点 |
|---|---|---|---|---|---|---|
| **N1** | 仓库骨架 + README 十节壳 + **16 目录**（`DIRS_N1`，见 `spec.md §八`） | [P0]（单点，起点） | `未闭合（未开始）` | C8（前置）, C1（前置）, C2（前置） | `README.md`(壳) + 16 目录 + `.gitignore` | 无（起点；重跑） |
| **N2** `[V]` | 页面文件 D: 32–64GB + 缓存 env 指 D + `scripts/preflight_env.py`（`d_free_gb ≥ 144` 建仓期门） | [P1]（单点，**重启门**） | `未闭合（未开始）` | C1 | `scripts/preflight_env.py` + `.eureka/documents/20261215_模块0_页面文件与缓存盘前置.md` | 页面文件恢复原值（原值入留痕文档）→ 填 重开条件 1 并请示 `[V]` |
| **N3** `[V·F-1·F-2]` | ComfyUI Portable 安装 + `extra_model_paths.yaml` + 启动/健康检查 + **`custom_nodes/**` 安装（F-2 落点，N3 单写）**（含 attention 参数裁决 F-1 + 行为校验 `browser_spawned_by_engine==false`） | [P2] | `未闭合（未开始）` | C1 | `engines/comfyui/**`（**含** `engines/comfyui/ComfyUI/custom_nodes/**`）+ `scripts/comfyui_ctl.py` + `out/evidence/N3_engine.json` | 删 `engines/comfyui` 重装（URL/版本/sha256 已记 → 可复现） |
| **N4** | 既有 SDXL 资产复制（必需集）+ `MANIFEST.json` + `N4_src_before.json`（源快照） | [P2] | `未闭合（未开始）` | C2 | `assets/models/{checkpoints,loras,vae,controlnet,upscale_models/{esrgan,realesrgan,swinir}}/**` + `MANIFEST.json` + `out/evidence/N4_src_before.json` | 重跑复制（幂等；源只读、不删已成功项） |
| **N5** | 新模型下载（Z-Image / Music3 / H3 balanced / FlashVSR / SeedVR2 3B；**F-2 结果由 N3 产出、N5 消费**；**不写 `engines/**`**）+ `DOWNLOADS.json` | [P3]（带宽令牌后置） | `未闭合（未开始）` | C2 | `assets/models/{diffusion_models,text_encoders,unet,audio,upscale_models/{flashvsr,seedvr2}}/**` + `DOWNLOADS.json` + `scripts/fetch_models.py` | 单文件重下（sha256 幂等校验）；不删已成功项；磁盘门不过 → 重开条件 2 |

> **跨批并行窗口（R1 修正）**：N6（B1，只依赖 N1）入 W2 → 与 `{N3, N4}` 同窗（宽 3）；W3 = `{N4(若未完), N5, N7, N8}`（峰值 **4**）。

### B1 · 共享层（N6–N8）

| Task | 名称 | [P]组 | 三值状态 | 承载判据 | 预期产物 | 失败回退点 |
|---|---|---|---|---|---|---|
| **N6** | `adapters/core.py`（契约 / 落盘 / Deadline / 遮蔽 / 错误→rc / 本地 client / `COMPLIANCE_BANNER`） | [P2]（跨批同窗，只依赖 N1） | `未闭合（未开始）` | C3（直接）, C9（前置） | `adapters/core.py` + `out/evidence/N6_core_selftest.txt` | 重写该文件（无外部依赖） |
| **N7** | `adapters/cli.py`（参数引擎 Field 数据驱动 + 校验 + dry-run 渲染） | [P3] | `未闭合（未开始）` | C3, C4 | `adapters/cli.py` + `N7_cli_selftest.txt` | 回 N6 契约版本重写（不动 core） |
| **N8** | `adapters/jobs.py`（GPU 串行锁 + job 台账 + async/query/list/download/delete） | [P3] | `未闭合（未开始）` | C5 | `adapters/jobs.py` + `jobs/README.md` + `N8_jobs_selftest.txt` | 回 N6；锁逻辑自包含 |

### B2 · 三适配器（N9–N11）

| Task | 名称 | [P]组 | 三值状态 | 承载判据 | 预期产物 | 失败回退点 |
|---|---|---|---|---|---|---|
| **N9** | `adapters/image.py` + `adapters/workflows/image/*.json`（generate + upscale） | [P4] | `未闭合（未开始）` | C3, C4, C10（直接）; C7, C6（前置） | `adapters/image.py` + 4 引擎模板 + upscale 3 档模板 + `N9_image_dryrun.json` | 回 N6/N7 契约；workflow JSON 独立可重写 |
| **N10** | `adapters/video.py` + `adapters/workflows/video/*.json`（generate H3 + upscale） | [P4] | `未闭合（未开始）` | C3, C4, C10（直接）; C7, C6（前置） | `adapters/video.py` + 3 档模板 + upscale 3 档（含 remux 命令） + `N10_video_dryrun.json` | 同上 |
| **N11** | `adapters/music.py` + `adapters/workflows/music/*.json`（generate Music3） | [P4] | `未闭合（未开始）` | C3, C4, C10（直接）; C7, C6（前置） | `adapters/music.py` + 3 档模板 + `N11_music_dryrun.json` | 同上 |

### B3 · 离线测试与文档（N12–N13）

| Task | 名称 | [P]组 | 三值状态 | 承载判据 | 预期产物 | 失败回退点 |
|---|---|---|---|---|---|---|
| **N12** | `tests/test_offline.py`（通道 A，8 组 A–H，≥30 用例；C 组断言 27 键集合相等） | [P5] | `未闭合（未开始）` | C4, C5, C6, C10（直接）; C7（前置） | `tests/test_offline.py` + `N12_unittest.txt` | 回 N9–N11 修；测试缺陷单点重写 |
| **N13** | docs 五件套（`00_shared` + 3 spec + 3 adapter + 04 模板）+ `docs/compliance.json` + README 定稿 + `check_readme_examples.py` + `check_compliance.py` | [P5] | `未闭合（未开始）` | C8, C9（直接） | `docs/*.md`（8 份）+ `docs/compliance.json` + `README.md`（定稿）+ `scripts/check_readme_examples.py` + `scripts/check_compliance.py` + `N13_docs_check.txt` | 回 N9–N11 校 flag；文档可重写 |

### B4 · 通道 B 机械活测冒烟（N14–N16；**GPU 锁串行**）

| Task | 名称 | [P]组 | 三值状态 | 承载判据 | 预期产物 | 失败回退点 |
|---|---|---|---|---|---|---|
| **N14** | image 真机冒烟：`sdxl_illustrious` 1024² ×1 + `upscale fast` ×1 | [P6]（同组，GPU 锁 → 实际串行） | `未闭合（未开始）` | C7 | `out/smoke/image/**` + `N14_image_smoke.json` | 降 `--resolution 832x1216` 重试 1 次；再失败 → 回 N3 + rc=7 归因 |
| **N15** | video 真机冒烟：H3 `balanced` 864×480/5s/Turbo8 + `upscale fast`（含音轨 remux） | [P6] | `未闭合（未开始）` | C7 | `out/smoke/video/**` + `N15_video_smoke.json` | 换 `--tier safe` 重试 1 次；再失败 → rc=7 归因 + 回 N3 |
| **N16** | music 真机冒烟：Music3 `balanced` 30s `--instrumental` | [P6] | `未闭合（未开始）` | C7 | `out/smoke/music/**` + `N16_music_smoke.json` | 换 `--tier safe` 重试 1 次；再失败 → 回 N3 |

### B5 · 收口（N17–N18）

| Task | 名称 | [P]组 | 三值状态 | 承载判据 | 预期产物 | 失败回退点 |
|---|---|---|---|---|---|---|
| **N17** | 冒烟证据收口 + 独立核对（`reconcile_smoke.py`） | [P7] | `未闭合（未开始）` | C7, C8（直接）; G2（前置） | `docs/04_smoke_evidence.md`（填实）+ `out/evidence/reconcile.json` + `scripts/reconcile_smoke.py` | 回对应 N14/15/16 重跑；文档段回 N13 模板 |
| **N18** | **G2 全局锚点同步（主线程 closeout）** | [P8]（**主线程，不委派**） | `未闭合（未开始）` | G2 | 根 `current-note.md`（七字段，更新 T-M0 建的骨架） | 回 N17 补证据；**不得跳 G2 宣称全局闭合** |

### 主线程任务（非 subagent，必列）

| Task | 名称 | 触发 | 三值状态 | 说明 |
|---|---|---|---|---|
| **T-M0** | 创建根 `current-note.md` 七字段骨架（**当前不存在**，R1 S-11 补） | B0 之前（规划闸门后立即） | `未闭合（未开始）` | 主线程写；内容 = 七字段占位 + 「media-modules 四锚 draft-2 已落、未闭合、待 [V]」；N18 只做更新 |
| **T-M1** | `[V]` 人类裁决出口（**仍开**：N2 系统改动；**N3 的 F-1 attention 与 F-2 loader 选型**（**待人类再裁（已提请解释）**）；交付前最终批准）——**已裁项移除**：F-3 `sdxl_vae` = 不装、S-9 `_template` = B、U-10 = 确认 4070（见 §一.1 V-2..V-4） | N2 进入前；**N3 进入前（F-1·F-2 同点）**；C1–C10 全绿后 | `未闭合（未开始）` | 唯一 `question` 出口（子代理只返回闸门包）；形态 = 选择题 2–4 项 + 附证据；末问固定「还有没有需要补充？」；**四锚本体已获 [V] 批准（V-1）**，本任务只承接运行期剩余的 `[V]` 点 |
| **T-M2** | GN-004 独立观察提呈（四锚草案；R1 已修正 → 提呈 **R2 复审**） | 四锚落盘 + 自检后 | `未闭合（未开始）` | 强制工序；有 HARD → 修正后完整重审；无 HARD 才可提呈人类 |
| **T-M3** | 点名 **Homura** 固定锚点（`.eureka/specs/media-modules/` → `.eureka/.anchors/specs/media-modules/`） | **人类 [V] 已给（批准，2026-12-15）→ 触发已满足；待执行** | `未闭合（未开始）` | 固定完成前不得进入执行；固定对象 = draft-4（含 [V] 裁决落盘） |
| **T-M4** | **G2 closeout = N18** | N17 完成 + 人类 [V] 后 | `未闭合（未开始）` | 更新根 `current-note.md` 七字段 + 调度 Homura 对齐 |
| **T-M5** | 回填 P-0 行 `actual agent id`（R1 S-13） | 本子代理结束后 | `未闭合（未开始）` | 从 `task` 工具返回的 `task_id` **逐字**填入 `§三.2` P-0 行 + `note.md §一` 表头（`rules-7-a §四`：由拉起方回填） |

---

## 三、subagent 执行台账表

### 3.1 调研阶段（据 [LEDGER.md](research/LEDGER.md) 回填；actual agent id 逐字抄录）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| R-A | [P1] | general | 宣传模块接口面勘察 | `ses_vswig42othbz7wrsytij3ikn` | `.eureka/specs/media-modules/research/A_promo_module_surface.md` | — | 重新勘察 | 已闭合（据 LEDGER） |
| R-B | [P1] | general | MiniMax H3 身份与 12GB 可行性 | `ses_f5zd3hia4xe67g4qvima6q2y` | `research/B_video_h3.md` | — | 重新调研 | 已闭合（据 LEDGER） |
| R-C | [P1] | general | MiniMax Music 3 核实与可行性 | `ses_4fusdakncebahx7kuq7z3v5n` | `research/C_music_m3.md`（+ `G_music_m3_quant_tiers.md`） | — | 重新调研 | 已闭合（据 LEDGER） |
| R-D | [P1] | general | 生图基座调研与既有资产利用 | `ses_xwq7wvq6kzrnkvdl3pi25ciz` | `research/D_image_base.md` | — | 重新调研 | 已闭合（据 LEDGER） |
| R-E | [P1] | general | 本机环境与网络只读探测 | `ses_gw3qvah6wxmjndqtpdudzned` | `research/E_local_env.md` | — | 重新探测 | 已闭合（据 LEDGER） |
| R-V1 | [P2] | general | 视频/音乐调研独立复核 | `ses_343bq3zswy66i6iwztfi26fe` | `research/V1_independent_verify_av.md` | — | 重新复核 | 已闭合（据 LEDGER） |
| R-V2 | [P2] | general | 生图调研独立复核 | `ses_5daqrncft3xcgx23ibfk52cq` | `research/V2_independent_verify_image.md` | — | 重新复核 | 已闭合（据 LEDGER） |
| R-F | [P3] | general | H3 量化档位矩阵 + 稳健三档 | `ses_iya5sc64xogfvkhhjghq62vb` | `research/F_video_h3_quant_matrix.md` | — | 重新调研 | 已闭合（据 LEDGER） |
| R-G | [P3] | general | Music3 量化档位 × 时长 × 耗时矩阵 | `ses_nry3jgmt3asjqjtxoblbukwe` | `research/G_music_m3_quant_matrix.md` | — | 重新调研 | 已闭合（据 LEDGER） |
| R-H | [P3] | general | 生图引擎档位 + Z-Image 资源 + 复制清单 + ComfyUI 安装 | `ses_uewhcq545upsfxx4dbhbil5y` | `research/H_image_engine_tiers.md` | — | 重新调研 | 已闭合（据 LEDGER） |
| R-I | [P4] | general | 视频超分组件调研 | `ses_3nasme3zxb2b7zjt26jyobf3` | `research/I_video_upscale.md` | — | 重新调研 | 已闭合（调研产物） |
| R-J | [P4] | general | 图片超分组件扩展调研 | `ses_ugz5imq62y7gbbiqe2kg3jzw` | `research/J_image_upscale.md` | — | 重新调研 | 已闭合（调研产物） |
| R-GN004（R1） | — | GN-004 | 四锚独立观察 R1 | `ses_gkogpg7cogk57lv6oq4d4kye` | `research/R1_gn004_review.md` | — | 重审 | 已闭合（报告：3 HARD） |
| R-GN004（R2） | — | GN-004 | 四锚独立观察 R2（完整重审） | `ses_gkogpg7cogk57lv6oq4d4kye`（同会话续接） | `research/R2_gn004_review.md` | — | 重审 | 已闭合（报告：3 HARD） |
| R-GN004（R3） | — | GN-004 | 四锚独立观察 R3（完整重审） | `ses_gkogpg7cogk57lv6oq4d4kye`（同会话续接） | `research/R3_gn004_review.md` | — | 重审 | 已闭合（报告：0 HARD / 13 SOFT → 可提呈人类 [V]） |

### 3.2 规划阶段

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| P-0（四锚草案 draft-1） | — | general | `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` | `ses_txhvbmko33scvcu7qo35eycf`（主线程 T-M5 回填，2026-12-15；`task` 工具返回逐字） | `.eureka/specs/media-modules/` | — | 重跑规划（读 research + 规范） | `未闭合`（草案已落，待 GN-004 R3 已过 → [V] / Homura） |
| P-1（R1 修正 · draft-2） | — | general | 上述 5 件 + `research/DECISIONS.md`（新增） | `ses_txhvbmko33scvcu7qo35eycf`（同会话续接 = 同一 `task_id`） | `.eureka/specs/media-modules/` + `research/DECISIONS.md` | — | 回 draft-1 原文（5 件变更区保留原行） | `未闭合`（draft-2 已过 R1；待 R2 → 已被 R2 打回，draft-3 已修） |
| P-2（R2 修正 · draft-3） | — | general | 上述 5 件（P2-1/P2-2/P2-3 修正） | `ses_txhvbmko33scvcu7qo35eycf`（同会话续接） | `.eureka/specs/media-modules/` | — | 回 draft-2 原文（变更区保留原行） | `未闭合`（GN-004 R3 = 0 HARD，13 SOFT 残留；待人类 [V] / Homura） |

### 3.3 执行阶段（**待启动**；actual agent id 一律「待回填（启动后填入真实拉起ID）」）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| G-B0（中层 · 环境基建组） | — | general | `out/evidence/A_setup_baseline.json`（引擎 base-url + `/system_stats` 快照 + 模型清单 + 磁盘余量） | 待回填（启动后填入真实拉起ID） | `out/evidence/A_setup_baseline.json` | 组级包 = `A_setup_baseline.json`；owner = G-B0 | 回 N1 重来 | 未闭合（未开始） |
| N2 `[V]` | [P1] | general | `scripts/preflight_env.py` + 留痕文档 | 待回填（启动后填入真实拉起ID） | `out/evidence/N2_preflight.json` | 组级包 = G-B0 / A_setup_baseline.json | 页面文件还原 + 请示 | 未闭合（未开始） |
| N3 `[V·F-1·F-2]` | [P2] | general | `engines/comfyui/**`（含 `ComfyUI/custom_nodes/**`）+ `scripts/comfyui_ctl.py` | 待回填（启动后填入真实拉起ID） | `out/evidence/N3_engine.json` | 同上 | 删目录重装 | 未闭合（未开始） |
| N4 | [P2] | general | 复制资产 + `MANIFEST.json` | 待回填（启动后填入真实拉起ID） | `out/evidence/N4_manifest.json` | 同上 | 重跑复制（幂等） | 未闭合（未开始） |
| N5 | [P3] | general | 新模型 + `DOWNLOADS.json` + `scripts/fetch_models.py` | 待回填（启动后填入真实拉起ID） | `out/evidence/N5_downloads.json` | 同上 | 单文件重下 | 未闭合（未开始） |
| N1 | [P0] | general | 骨架 + `README.md`(壳) | 待回填（启动后填入真实拉起ID） | `out/evidence/N1_bootstrap.json` | 组级包 = G-B0 | 重跑 | 未闭合（未开始） |
| G-B1（中层 · 共享层组） | — | general | `out/evidence/A_shared_contract.json`（导出符号 + 错误码 + flags + job schema） | 待回填（启动后填入真实拉起ID） | `out/evidence/A_shared_contract.json` | 组级包 = `A_shared_contract.json`；owner = G-B1 | 回 N6 接口冻结 | 未闭合（未开始） |
| N6 | [P2] | general | `adapters/core.py` | 待回填（启动后填入真实拉起ID） | `out/evidence/N6_core_selftest.txt` | 组级包 = G-B1 | 重写 core | 未闭合（未开始） |
| N7 | [P3] | general | `adapters/cli.py` | 待回填（启动后填入真实拉起ID） | `out/evidence/N7_cli_selftest.txt` | 同上 | 回 N6 版本 | 未闭合（未开始） |
| N8 | [P3] | general | `adapters/jobs.py` + `jobs/README.md` | 待回填（启动后填入真实拉起ID） | `out/evidence/N8_jobs_selftest.txt` | 同上 | 回 N6 | 未闭合（未开始） |
| G-B2（中层 · 三适配器组） | — | general | `out/evidence/A_adapters_parity.json`（三份 dry-run 键集 == `spec §6.8` 27 键，**集合相等**；三模块档位/校验矩阵） | 待回填（启动后填入真实拉起ID） | `out/evidence/A_adapters_parity.json` | 组级包 = `A_adapters_parity.json`；owner = G-B2 | 回 N6/N7/N8 契约 | 未闭合（未开始） |
| N9 | [P4] | general | `adapters/image.py` + `workflows/image/*.json` | 待回填（启动后填入真实拉起ID） | `out/evidence/N9_image_dryrun.json` | 组级包 = G-B2 | 回契约；模板可重写 | 未闭合（未开始） |
| N10 | [P4] | general | `adapters/video.py` + `workflows/video/*.json` | 待回填（启动后填入真实拉起ID） | `out/evidence/N10_video_dryrun.json` | 同上 | 同上 | 未闭合（未开始） |
| N11 | [P4] | general | `adapters/music.py` + `workflows/music/*.json` | 待回填（启动后填入真实拉起ID） | `out/evidence/N11_music_dryrun.json` | 同上 | 同上 | 未闭合（未开始） |
| N12（直派叶） | [P5] | general | `tests/test_offline.py` | 待回填（启动后填入真实拉起ID） | `out/evidence/N12_unittest.txt` | —（无组级层） | 回 N9–N11 | 未闭合（未开始） |
| N13（直派叶） | [P5] | general | docs 8 份 + `README.md`(定稿) + `scripts/check_readme_examples.py` | 待回填（启动后填入真实拉起ID） | `out/evidence/N13_docs_check.txt` | —（无组级层） | 回 N9–N11 校 flag | 未闭合（未开始） |
| G-B4（中层 · 冒烟组） | — | general | `out/evidence/A_smoke_bundle.json`（三模块证据索引 + preflight + 窗记账） | 待回填（启动后填入真实拉起ID） | `out/evidence/A_smoke_bundle.json` | 组级包 = `A_smoke_bundle.json`；owner = G-B4 | 回 N3 / 降档 | 未闭合（未开始） |
| N14 | [P6] | general | `out/smoke/image/**` + 证据 | 待回填（启动后填入真实拉起ID） | `out/evidence/N14_image_smoke.json` | 组级包 = G-B4 | 降分辨率重试 1 次 → rc=7 归因 | 未闭合（未开始） |
| N15 | [P6] | general | `out/smoke/video/**` + 证据 | 待回填（启动后填入真实拉起ID） | `out/evidence/N15_video_smoke.json` | 同上 | 换 safe 重试 1 次 | 未闭合（未开始） |
| N16 | [P6] | general | `out/smoke/music/**` + 证据 | 待回填（启动后填入真实拉起ID） | `out/evidence/N16_music_smoke.json` | 同上 | 换 safe 重试 1 次 | 未闭合（未开始） |
| N17（直派叶） | [P7] | general | `docs/04_smoke_evidence.md`(填实) + `reconcile.json` + `scripts/reconcile_smoke.py` | 待回填（启动后填入真实拉起ID） | `out/evidence/reconcile.json` | —（无组级层） | 回 N14–16 重跑 | 未闭合（未开始） |
| N18（**G2**） | [P8] | **主线程（非 subagent）** | 根 `current-note.md` 七字段 | 主线程（非 subagent） | `current-note.md` | — | 回 N17 补证据 | 未闭合（未开始） |

> lineage：同阶段重开时新 `actual agent id` 保留前驱为 `previous_task_id`，并追加 `retry_count` / `failure_reason`（`rules-7-a §六`）。台账每行第二落点 = 该点 `out/evidence/N<k>_*`（另有主产物，双落点）。

---

## 四、双通道测试计划

### 4.1 通道 A · 过饱和离线单元（`tests/test_offline.py`；stdlib unittest；零网络零 GPU）

| 组 | 内容 | 最少用例 | 挂判据 |
|---|---|---|---|
| **A** 参数校验 | 枚举越界 / 引擎域 LoRA 跨档 / 分辨率 64·16 倍数 / 时长-档位语义（`safe --duration 120` 音乐 rc=2；`quality --tiled-decode off` rc=2；`--turbo off --steps 4` rc=2）/ `--engine`+`--model` 冲突 | ≥5 | C4 |
| **B** 退出码 | 0/2/3/4/5/6/7 各至少 1 例（假后端制造 unreachable / failed / deadline / write-fail / resource-limit） | ≥7 | C3 |
| **C** 契约字段（**五子句，R2 P2-3 改**） | **C3a** 键集 == 27 键（集合相等）；**C3b** `--json` **恰一行**（`len(stdout.strip().splitlines())==1`）；**C3c** `--quiet` **只打印产物路径**（`stdout.splitlines()==[f["path"] ...]`，无 `{`、无日志；`--quiet --dry-run` = 单行 `dry-run <endpoint>`）；**C3d** `--dry-run` 假 client 调用计数 0；**C3e** 失败时 stdout 为空 | ≥5 | C3 |
| **D** dry-run 零调用 | 假 client 调用计数 == 0；覆盖三模块 generate/upscale | ≥3 | C3 |
| **E** 落盘原语 | 原子写 / `unique_path` 递增 / `--overwrite` / 0 字节删文件 rc=4 / sha256 复算 | ≥4 | C3, C9 |
| **F** 锁与 deadline | 并发第二 job `queued`；stale 回收；deadline 到期 rc=5 且 `task_id` 保留；`query/list/download/delete` | ≥4 | C5 |
| **G** 显式 rc=2 能力缺失 | `--ctx-ir` / `--regenerate` / `cover` / `preprocess` / `lyrics` / 云端专属 image 子命令 / `qwen_image_2512` / `moss_image` | ≥4 | C10 |
| **H** 日志遮蔽 | `--log-file` JSONL 追加；key 递归遮蔽；不含绝对用户路径（可配） | ≥3 | C3, C9 |

**运行**：`python -m unittest discover -s tests -v`（全绿 + 用例 ≥30 + 8 组齐）。

### 4.2 通道 B · 机械活测（MDLT；真机 127.0.0.1:8188）

| 步 | 动作 | 判据 | 预算 |
|---|---|---|---|
| B-0 | preflight：`python scripts/preflight_env.py --json` + `GET /system_stats` | `avail≥6144`、`d_free_gb≥30`（运行期门；建仓期门 ≥ 144；建成后余 45.4–45.9）、`/system_stats` 200 | <30s |
| B-1 | `image.py generate --engine sdxl_illustrious --resolution 1024x1024 --seed 42 --json` | rc=0、非 0 字节、sha256 可复算、尺寸 1024×1024、`elapsed_s ≤ 300` | ≤300s |
| B-2 | `video.py generate --tier balanced --resolution 480p --duration 5 --turbo on --steps 8 --seed 42 --json` | rc=0、ffprobe `nb_frames=124` / `r_frame_rate=24/1` / 有 audio stream、`elapsed_s ≤ 300` | ≤300s |
| B-3 | `music.py generate --tier balanced --duration 30 --seed 42 --instrumental --json` | rc=0、ffprobe `duration ∈ (5,31]` / `sample_rate≥32000` / `channels=2`、`elapsed_s ≤ 300` | ≤300s |
| B-4 | `image.py upscale --tier fast --scale 2 --input <B-1 产物>` + `video.py upscale --tier fast --scale 2 --audio copy --input <B-2 产物>` | rc=0、尺寸 2×、音轨仍在（ffprobe 有 audio stream） | ≤120s |
| B-5 | `python scripts/reconcile_smoke.py --json` + 填 `docs/04_smoke_evidence.md` | 全绿；每项「判据/命令/原始输出/三值结论」四段齐 | <60s |

**闸门**：通道 A 全绿（N12）→ 才准进 B；通道 B 全绿（N17）→ 才准提呈人类活测。

### 4.3 逐点委派就绪 brief（**R1 S-14 新增**；派发前逐字附入子代理 prompt；对应 GN-004 PR-06 #13）

> 每份 brief 四段：**输入**（读什么）/ **产出**（写什么）/ **验收**（闭合判据用哪条命令）/ **禁写面**（不得碰什么）。**brief 覆盖 = 18/18 点（N1–N18，R2 S2-6 补齐）**；brief 缺一不得派发。

| 点 | 输入 | 产出 | 验收（闭合判据命令） | 禁写面 |
|---|---|---|---|---|
| **N1** | `spec.md §八`（DIRS_N1 16 项 + README 十节标题）；`§六.8` | `README.md`（十节骨架，每节标题+一行占位）、`DIRS_N1` 16 目录、`.gitignore`、`out/evidence/N1_bootstrap.json` | `python -c "import re,os;t=open('README.md',encoding='utf-8').read();D=['docs','adapters','adapters/workflows','engines','engines/comfyui','assets','assets/models','inputs','outputs','outputs/comfyui','out','out/evidence','out/smoke','jobs','tests','scripts'];print(len(re.findall(r'^## ',t,re.M))==10, len(D)==16, all(os.path.isdir(d) for d in D))"` → `True True True` | 任何 `adapters/*.py`、`docs/*.md` 内容、`research/`、仓外、`current-note.md`（主线程 T-M0） |
| **N2** `[V]` | `F §4.3` / `G §4.3`（页面文件 32–64GB）、`topology.md §八 H14`（建仓期门 **144GB**）、`DECISIONS.md D-2` | `scripts/preflight_env.py`、`.eureka/documents/20261215_模块0_页面文件与缓存盘前置.md`、`out/evidence/N2_preflight.json`（schema `media-preflight/1`） | `python scripts/preflight_env.py --json` rc=0 且 `pagefile_drive=="D:" and pagefile_max_mb>=32768 and avail_mb>=6144 and d_free_gb>=144 and caches_on_d` 为真；`pagefile_raw` 含 `Win32_PageFileUsage` 原样；留痕文档记改前原值 | 不写 `engines/`、`assets/`、`adapters/`；不改 Aki；不改 `.eureka/rules/**`；**先 `[V]` 请示（T-M1）后再动系统设置** |
| **N3** `[V·F-1·F-2]` | `spec.md §五`（架构图 + 启动参数表）、`spec.md §6.11`（`N3_engine.json` 必含键含 `custom_nodes_installed`）、`H §9/§10`、`F §6.2`（F-2 loader 背景）、`DECISIONS.md D-2` | `engines/comfyui/**`（portable + `extra_model_paths.yaml` + `user/ temp/ logs/` + **`ComfyUI/custom_nodes/**`**）、`scripts/comfyui_ctl.py`、`out/evidence/N3_engine.json`（`media-engine/1`） | `python comfyui_ctl.py start` 后 `/system_stats` 200；`cmdline` 为 argv 数组且逐 token 含 `--disable-auto-launch`、`--reserve-vram 1`、6 个目录参数；`browser_spawned_by_engine == False`；`comfyui_version` 非空；`custom_nodes_installed` 列表 = F-2 裁决所选 | **不写 `assets/models/**`（N4/N5 写面）、不写 `adapters/**`、`docs/**`**；不改 Aki；不改 `.eureka/rules/**`；**先 `[V]` 请示（F-1 / F-2）后再装** |
| **N5** | `spec.md §7.1/§7.2/§7.3/§7.4`（最小集与家族 GB）、`topology.md §八 H14` 预算表、`DECISIONS.md D-3/D-5/D-6`、F/G/H/I/J 相关节、N3 产出的 F-2 裁决 | `assets/models/{diffusion_models,text_encoders,unet,audio}/**`、`assets/models/upscale_models/{flashvsr,seedvr2}/**`、`DOWNLOADS.json`（schema `media-models-downloads/1`）、`scripts/fetch_models.py`、`out/evidence/N5_downloads.json` | `python -c "import json,os,hashlib;d=json.load(open('assets/models/DOWNLOADS.json'));print(d['schema']=='media-models-downloads/1', all(os.path.getsize(f['path'])==f['bytes'] and hashlib.sha256(open(f['path'],'rb').read()).hexdigest()==f['sha256'] and f.get('source_url') and f.get('license') for f in d['files']))"` → `True True` | 不写 `checkpoints/loras/vae/controlnet/upscale_models/{esrgan,realesrgan,swinir}`（N4 写面）；**不写 `engines/**`（custom_nodes 归 N3 单写）**；不写 `adapters/`、`docs/`；不写仓外 |
| **N9** | `spec.md §6.3/§6.4/§6.8/§7.3/§7.4`、`H §2.2/§3.3/§4/§6`、`J §3` | `adapters/image.py`、`adapters/workflows/image/*.json`（4 引擎 + upscale 3 档）、`out/evidence/N9_image_dryrun.json` | `python adapters/image.py generate --engine sdxl_illustrious --dry-run --json` rc=0 且键集 == 27 键（`spec §6.8` EXPECTED_27）**且 stdout 恰一行**（C3b）；`--quiet --dry-run` = 单行 `dry-run <endpoint>`（C3c）；非法组合矩阵 rc=2 列表全命中 | 不写 `adapters/core.py|cli.py|jobs.py`（N6–N8 写面）、不写 `adapters/video.py|music.py`、不写 `docs/` |
| **N10** | `spec.md §6.5/§6.6/§6.8/§7.1/§7.4`、`F §4.1/§5.3`、`I §2.1/§3/§4.1` | `adapters/video.py`、`adapters/workflows/video/*.json`（3 档 + upscale 3 档含 remux 命令）、`out/evidence/N10_video_dryrun.json` | `python adapters/video.py generate --tier balanced --dry-run --json` rc=0 且 27 键且 stdout 恰一行（C3b）；`--quiet --dry-run` 单行（C3c）；`--resolution 768p` 渲染体 `width==1344 and height==768`；`--ctx-ir` rc=2 | 同上（不写 image/music 适配器、不写 core/cli/jobs、不写 docs） |
| **N11** | `spec.md §6.7/§6.8/§7.2`、`G §4.1/§5` | `adapters/music.py`、`adapters/workflows/music/*.json`（3 档）、`out/evidence/N11_music_dryrun.json` | `python adapters/music.py generate --tier balanced --dry-run --json` rc=0 且 27 键且 stdout 恰一行（C3b）；`--quiet --dry-run` 单行（C3c）；`--te-quant bf16` rc=2；`quality --tiled-decode off` rc=2 | 同上 |
| **N14** | `spec.md §7.3/§7.4`、`H §2.2`、`J §3`、`tasks.md §4.2 B-1/B-4` | `out/smoke/image/**`、`out/evidence/N14_image_smoke.json`（`media-evidence/1`） | `image.py generate --engine sdxl_illustrious --resolution 1024x1024 --seed 42 --json` rc=0、`bytes>0`、sha256 复算一致、PNG 尺寸 1024×1024、`elapsed_s≤300`；`image.py upscale --tier fast --scale 2` 输出 2048×2048 | 不写 `adapters/`、`docs/`、`tests/`；**GPU 串行（先拿锁）**；不改 `assets/`、不改 `engines/` 启动参数 |
| **N15** | `spec.md §6.5/§6.6/§7.1`、`F §4.1/§5.3`、`I §4.1` | `out/smoke/video/**`、`out/evidence/N15_video_smoke.json` | `video.py generate --tier balanced --resolution 480p --duration 5 --turbo on --steps 8 --seed 42 --json` rc=0；ffprobe `nb_frames==124`、`r_frame_rate=="24/1"`、存在 audio stream；`elapsed_s≤300`；upscale fast 后仍有 audio stream | 同上；**不跑 quality 档**；不改启动参数 |
| **N16** | `spec.md §6.7/§7.2`、`G §4.1/§5` | `out/smoke/music/**`、`out/evidence/N16_music_smoke.json` | `music.py generate --tier balanced --duration 30 --seed 42 --instrumental --json` rc=0；ffprobe `5<duration<=31`、`sample_rate>=32000`、`channels==2`；`elapsed_s≤300` | 同上；不写 `docs/`、不改 `assets/` |
| **N4** | `H §11.1–11.6`（逐文件字节 + 必需集 25,861,543,697 B / 42 文件）、`DECISIONS.md D-7`、`spec.md §6.11`（`MANIFEST.json` / `N4_src_before.json` schema） | `assets/models/{checkpoints,loras,vae,controlnet,upscale_models/{esrgan,realesrgan,swinir}}/**`（保留中文/空格原名 + sidecar）、`MANIFEST.json`（`media-models-manifest/1`）、`out/evidence/N4_src_before.json`（`media-src-snapshot/1`）、`out/evidence/N4_manifest.json` | `python -c "import json;m=json.load(open('assets/models/MANIFEST.json'));print(len(m['files'])==42, sum(f['bytes'] for f in m['files'])==25861543697)"` → `True True`；源未变：复制后源遍历 42 条 `(path,bytes,mtime_ns)` == `N4_src_before.json` | 不写 `assets/models/{diffusion_models,text_encoders,unet,audio}`、`upscale_models/{flashvsr,seedvr2}`（N5）；不改/不移/不删源 `D:\aki-sd-webui`；不复制 anything-v5 与 14 个 SD1.5 ControlNet |
| **N6** | `A §2.1/§4.5/§5.1/§7.2/§7.3`（契约字段 / 落盘原语 / 退出码映射）、`spec.md §6.8`（27 键）/ §6.9（rc 表）/ §6.11（schema 表） | `adapters/core.py`（含 `COMPLIANCE_BANNER` 常量）、`out/evidence/N6_core_selftest.txt` | `python -c "import sys;sys.path.insert(0,'.');import adapters.core as c;print('MiniMax H3' in c.COMPLIANCE_BANNER and 'MiniMax-Music3' in c.COMPLIANCE_BANNER)"` → `True`；自测：atomic_write / unique_path / sha256 / Deadline / redact / emit_result 三态 / classify_error 七值 | 不写 `adapters/cli.py|jobs.py|image.py|video.py|music.py`（N7–N11 写面）、不写 `docs/`；不联网、不占 GPU |
| **N7** | `spec.md §6.1`（19 通用 flags + 三态输出 + quiet 规则）、`§6.8`、`§6.9`、`A §2.1` | `adapters/cli.py`（Field 数据驱动参数引擎 + 7 类校验 + `--dry-run` 渲染 + `--params-file`/`--extra-json` 深合并）、`out/evidence/N7_cli_selftest.txt` | 反射：注册通用 flags ≥ 19（与 `spec §6.1` 逐名对齐）；非法枚举 → rc=2（`LOCAL_BAD_PARAM`）；`--dry-run` 渲染体 JSON 可解析且假 client 调用计数 == 0 | 不写 `adapters/core.py`（N6 已冻结）、不写三适配器文件、不写 `docs/`；不联网、不占 GPU |
| **N8** | `spec.md §6.10`（`job.json` / `task_id` / 锁 / `state[]` 元素 `{ts,state}`）、`§6.11`（`media-job/1`）、`topology.md §七 S1/S9` | `adapters/jobs.py`、`jobs/README.md`、`out/evidence/N8_jobs_selftest.txt` | 假后端并发两 job → 第 2 个 `state[-1]['state']=='queued'`；`.gpu.lock` 独占 + stale 120s 回收；`--async` 返回 `task_id`；`query/list/download/delete` 四通；deadline 到期 rc=5 且 `task_id` 保留 | 不写 `adapters/core.py|cli.py`（N6/N7 写面）、不写三适配器、不写 `docs/`；不占 GPU |
| **N12** | `tasks.md §4.1`（A–H 8 组矩阵，C 组五子句）、`spec.md §6.8` 27 键与 `EXPECTED_27`、`§6.9` 退出码表 | `tests/test_offline.py`（stdlib unittest，零网络零 GPU，假本地后端）、`out/evidence/N12_unittest.txt` | `python -m unittest discover -s tests -v` 全绿；`Ran N tests` 中 N ≥ 30；8 组（A–H）各 ≥ 3 例（C 组含 C3b 单行 / C3c quiet 断言） | 不写 `adapters/**`（N6–N11 写面）、不写 `docs/`、不写 `out/smoke/**`；不联网、不占 GPU |
| **N13** | `A §2.1/§2.6/§6`（README 十节模板 + 落盘命名）、`spec.md §八`（文档目录树 + `DIRS_N1`）、`§二 C8/C9`、`§6.11`（`compliance.json` 字段实例） | `docs/00_shared.md`、`docs/00_{image,video,music}_spec.md`、`docs/0{1,2,3}_{image,video,music}_adapter.md`、`docs/04_smoke_evidence.md`（模板占位）、`docs/compliance.json`（`media-compliance/1`）、`README.md`（定稿，十节）、`scripts/check_readme_examples.py`、`scripts/check_compliance.py`、`out/evidence/N13_docs_check.txt` | `python scripts/check_readme_examples.py` rc=0；`python scripts/check_compliance.py --json` rc=0；`README.md` `^## ` == 10；8 份 docs + compliance.json 存在；README §6 写明 rc=5 两义（`api_code` 分辨） | 不写 `adapters/**`（N6–N11）、不写 `out/smoke/**`（N14–16）、不写 `tests/**`（N12）；**不改 `research/**`** |
| **N17** | `tasks.md §4.2 B-5`、`docs/04_smoke_evidence.md` 模板段、`out/evidence/N14/N15/N16_*.json`、`checklist.md §一 C7` | `docs/04_smoke_evidence.md`（填实：每项「判据/命令/原始输出/三值结论」四段）、`out/evidence/reconcile.json`、`scripts/reconcile_smoke.py` | `python scripts/reconcile_smoke.py --json` 全绿：三模块产物 sha256 复算 == 记录、`bytes>0`、ffprobe 数值 == 声明、`elapsed_s ≤ 300` | 不写 `adapters/**`、不写 `out/smoke/**` 产物、不改 `asset/models/**`；不重跑生成（只读证据 + ffprobe/ffmpeg CLI） |
| **N18**（G2） | `checklist.md §一 G2` 行 + `§四`（对照物）+ `tasks.md §二 T-M0`（current-note 骨架）、`current-note.md` 七字段 | 根 `current-note.md`（七字段更新：四锚已读 / 已闭合 / 未闭合 / 当前不可判定 / 下一步 / 回退点 / 全局状态）、Homura 对齐事务记录 | `python -c "import re;t=open('current-note.md',encoding='utf-8').read();print(len(re.findall(r'^#{2,3} ',t,re.M))>=7 and all(s in t for s in ['已闭合','未闭合','当前不可判定','下一步','回退点','四锚已读']))"` → `True`；Homura 事务 id 在案 | **主线程自持**（非 subagent）；不写 `adapters/**`、`docs/**`、`out/**`；不改四锚原文 |

---

## 五、必备字段块（本面）

| 字段 | 内容 |
|---|---|
| **三值状态** | 逐 task 见 §二（全 `未闭合（未开始）`）；台账逐行见 §三；**无「已闭合」误标** |
| **证据落点** | 每 task 第二落点 = `out/evidence/N<k>_*`；主落点见 §二「预期产物」；对账键 = 证据文件 ↔ `checklist.md §一` |
| **失败回退点** | 逐 task 见 §二末列 + §三台账「失败回退点」列 |
| **假设清单** | 正本 `topology.md §八`（H1–H14，统一三分枚举：**已验证 5** = H1–H5 / **推断 6** = H6–H9,H13,H14 / **待核 3** = H10–H12；`spec.md §十` 同编号，A# 已删）；**推断未参与任何合并或拆分** |
| **重开条件** | 正本 `topology.md §九`（1–7；预算门 144GB 建仓期 / 30 运行期）；追加批纪律见文首 |
| **对照物清单** | 正本 `checklist.md §四`（本文引用不复制） |
| **G2** | 见 §二 B5 的 **N18** + §三台账末行；主线程 T-M4 执行 |

---

## 六、追加批纪律（append-only）

1. 新工作**只能以新批次 `B6, B7, …`** 入场，自带：闭合判据（挂 C 或新 C<n>）/ owner（组领或叶）/ 回退点 / 第二落点证据路径；
2. **不覆写**既有批次的闭合记录；既有行只允许「状态列追加迁移」（未开始 → 进行中 → 已闭合 / 未闭合 / 当前不可判定）并在 `变更区` 记账；
3. 追加批若引入新共享面 → 必须先入 `topology.md §四 冲突图` 并配调度（不得减路回避）；
4. 追加批若触碰红线（R1–R14）或不可逆面 → 走 `[V]` + 重开规划（不得以追加批名义绕过）。

---

## 七、变更区（append-only）

| # | 日期 | 变更 | 依据 |
|---|---|---|---|
| 1 | 2026-12-15 | draft-1 初版：批次 B0–B5 / 18 点 / 台账（调研 10 行 + 规划 1 行 + 执行 23 行）/ 双通道计划 | spec / topology draft-1 |
| 2 | 2026-12-15 | **draft-2（GN-004 R1 修正）**：H-1（宽度 5 结构/4 实际；[P] 组重命名为 [P0]–[P8] = 窗口 W0–W8；§一 总览重写；N6 入 [P2]、N7/N8/N5 入 [P3]）；S-13（P-0 行 task_id 由主线程回填 + 新增 P-1 行）；S-14（新增 §4.3 逐点 brief 9 份：N1/N2/N5/N9/N10/N11/N14/N15/N16）；S-8（N3 [V·F-1] / N5 [V·F-2]）；S-12（假设清单行统一 H 编号三分计数）；S-11（新增主线程 T-M0 创建 current-note 骨架）；T-M1 补 F-1/F-2/F-3/S-9 裁决；T-M5 回填 task_id；通道 A C 组改 27 键集合相等；B-0 门改运行期 ≥50 | `research/R1_gn004_review.md` H-1 + S-8,S-11,S-12,S-13,S-14 |
| 3 | 2026-12-15 | **draft-3（GN-004 R2 修正）**：**P2-1**（N3 写面含 `ComfyUI/custom_nodes/**` 且 `[V·F-1·F-2]`；N5 删 custom_nodes 与 `[V·F-2]` 并注「不写 engines/**」；台账行同步）；**P2-2**（N2 门 144；B-0 运行期门 30；重开条件行 144/30）；**P2-3**（§4.1 C 组改五子句 C3a–C3e、最少 ≥5 例；N9–N11 brief 增单行/quiet 断言）；SOFT：S2-6（§4.3 brief 补齐 **18/18**：新增 N3/N4/N6/N7/N8/N12/N13/N17/N18 九份；N5 brief 同步）、S2-7（N1 承载判据改「C8（前置）, C1（前置）, C2（前置）」）、S2-2（G-B2 行「差集=空」→ 27 键集合相等）、S2-8（T-M1 F-2 挂点改 N3） | `research/R2_gn004_review.md` P2-1 / P2-2 / P2-3 + S2-2,S2-6,S2-7,S2-8 |
| 4 | 2026-12-15 | **draft-4（人类 [V] 裁决落盘）**：新增 **§一.1 人类 [V] 裁决记录**（V-1 四锚获批 → 待 Homura 固定 / V-2 F-3=不装 / V-3 U-8=B / V-4 U-10=确认 4070 / V-5 F-1·F-2 待人类再裁（已提请解释）、默认值不改、[V] 挂点保留）；T-M1 移除已裁项（F-3 / S-9 / U-10）、保留 N2 系统改动 / F-1 / F-2 / 交付前批准；T-M3 触发已满足「待执行」；§〇 交接状态 →「人类 [V] 已给 → 待 Homura 固定」；文首 draft-4 | 人类 [V] 2026-12-15 |
