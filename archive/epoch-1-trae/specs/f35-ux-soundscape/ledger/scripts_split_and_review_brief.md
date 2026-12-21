# f35 · W4-P6 脚本拆分与审查 HTML 简报

> **批次**：W4-P6 ｜ **日期**：2026-11-09 ｜ **角色**：F35 支线权威（主线程 / lelouch 点名）
> **授权**：人类 2026-11-09 指令——① 单 py 生成 20 音不符合高内聚低耦合，拆为「每音一对一可复现脚本」；② 撰写单文件 HTML 供人类整体审查（设计理念/细节/构思/场景/试听）。
> **边界**：不改音频语义（逐字节不变）；不跑 live；不写 `public/**` / `current-note.md` / `DECISION_SHEET`；不碰共享核/桥；不代 W9 审批；**不宣称 F35 闭合**。

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 过程 | 读四锚 + module15 + manifest → 派 2 叶（脚本拆分 / 审查 HTML）→ 独立复核叶自行重跑（不采信自述）→ 四锚 append + 变更档。 |
| (2) 状态 | 本批**叶级已闭合**（S/H/V 三叶）；F35 支线整体**未闭合**（双通道/W9/GN-004 未做）。 |
| (3) 结果 | 脚本可独立复现且 SHA 20/20 不变；`REVIEW.html` 自包含、20/20 音频与卡片齐全；独立复核全 PASS。 |

## 一、脚本拆分（W4-P6-S）

### 1.1 新结构（高内聚低耦合）

```
modules/模块15_音景资产/scripts/
├── __init__.py
├── soundscape_core.py        # 唯一合成/后处理逻辑 + 常量（SR/ENV_SHAPE/CLASS_TARGET…）
├── gen_soundscape.py         # 总装配驱动（同名、同 --out），按 O-01..O-09,P-01..P-08
├── verify_repro.py           # 全量 + 逐音独立复现校验
└── sounds/
    ├── __init__.py
    └── gen_<sound_id>.py ×20 # 每音仅持 SOUND_ID/INVENTORY_ID/CLASS/TARGET_MS/NOTES
```

- **高内聚**：每个音的语义/参数只在其自身脚本。
- **低耦合**：合成/后处理只存在 `soundscape_core.py`；per-sound 脚本仅依赖 core。
- 单独复现：`python modules/模块15_音景资产/scripts/sounds/gen_<id>.py --out <dir>`。
- 全量复现：`python modules/模块15_音景资产/scripts/gen_soundscape.py --out <dir>`。

### 1.2 复现环境（构建期，非运行时）

- base python `D:\miniconda3\python.exe` (3.13.5) + `PYTHONPATH=C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site`（pytheory 0.57.13，sounddevice 未加载）；备用 `C:\Users\jopsa\.conda\envs\video\python.exe`。
- 依赖：pytheory==0.57.13 / numpy==2.3.1 / scipy==1.16.0（`requirements.txt`）。

### 1.3 验证

- `verify_repro.py` → `VERDICT: PASS (20/20 full + 20/20 independent)`，rc=0。
- 全量重跑 20/20 SHA == `manifest.json`；重生 manifest 与基线 JSON 相等。
- 磁盘既有 20 WAV 未变（20/20 一致）。

## 二、审查 HTML（W4-P6-H）

- 路径：`modules/模块15_音景资产/REVIEW.html`；大小 730,710 B；单文件自包含。
- 20 个 WAV 以 base64 data URI 内嵌；`<audio>` ×20；零外部 http/script/link → `file://` 双击可试听。
- 章节：① 全局设计理念 ② 设计细节（音色/ADSR/后处理/单点/门控/chatbox/OS 静音/防骚扰）③ 逐音卡片 ×20（构思+使用场景+试听）④ 总览矩阵 + 分类汇总 ⑤ chatbox 两音专区 ⑥ W9 辅助审查区（通过/修改/备注）⑦ 页脚免责。
- 机判：`data-sound-id` 集合 == manifest 20 id；每卡 dur/peak/rms 与 manifest 一致；解码 20 段 SHA 与 manifest 20/20 一致。

## 三、独立复核（W4-P6-V，不复用自述）

独立复核叶 `ses_e424cec7cffewV3n75PwqFr2Bk` 自行重跑：

| 项 | 结论 |
|---|---|
| A 脚本结构 | PASS（20 per-sound；均只 import core；driver 无逐音参数表） |
| B 复现 | PASS（自跑全量 20/20；抽查 5 单音 5/5；磁盘 WAV 20/20 未变） |
| C HTML | PASS（20 data URI；20/20 解码 SHA 一致；id 集合相等；7 章齐；零外部引用） |
| D 边界 | PASS（WAV/manifest 未改） |

> 复核叶自述器械假红一处（把 `sys.path` 脚手架误判为音频参数），已自纠；非产物缺陷。

## 四、委派台账

| 阶段 | subagent_type | task_id | 结果 |
|---|---|---|---|
| W4-P6-S 脚本拆分 | general | `ses_e42503c6affeYbjWvIuMBDOegC` | 完成（叶级） |
| W4-P6-H 审查 HTML | general | `ses_e42502561ffei1kMFLrLjlKu8M` | 完成（叶级） |
| W4-P6-V 独立复核 | general | `ses_e424cec7cffewV3n75PwqFr2Bk` | 全 PASS（独立） |

## 五、证据落点

- `test_reports/f35/scripts_split/**`（verify_repro.log / full_sha_report.json / manifest_diff.txt / assets_unchanged.txt）。
- `test_reports/f35/review_html/**`（generate_review_html.py / verify_review_html.py / verify_result.json / verify_summary.txt）。
- `test_reports/f35/verify_independent/**`（run_verify.py / verify_result.json / SUMMARY.md）。

## 六、未落 / 不宣称

- W4-P4-T 双通道（A1–A10 + B1–B11）、W9 人类逐音审批、GN-004、集成/UI typecheck、残余 live 项（P-01 精确触发 / P-06 聚合 / P-07 演出 / O-09 出口 / D4 baseCallbacks）仍未做。
- **F35 支线未闭合**；本批仅叶级闭合。
