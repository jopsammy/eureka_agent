# tasks.md — 执行面（批次 / [P] 组 / 三值状态 / 台账 / 回退点）

## 1. 批次与 [P] 组

| 批次 | 内容 | [P] 组 | 三值状态 |
|---|---|---|---|
| W1 | 规格基线（P1–P4） | [P-W1-{shared,image,video,music}] | **已闭合**（4 份规格落盘 + 独立复核字段 0 缺） |
| W2 | core + 三适配器 + 冒烟 + 离线测试（P5–P8、C2/C3/C4） | [P-W2-{image,video,music}] | **已闭合（含 1 项如实降级）**：core/cli/三适配器落盘；离线 31/31 绿；图片/视频真机产物齐；**音乐 C3 = 外部停服（410/2153），非缺陷** |
| W3 | 三 skill（P10） | [P-W3-{image,video,music}] | **已闭合**（3 skill 结构同序 + flag missing 全空） |
| W4 | 独立核对 + G2（P11–P12） | — | **已闭合**（C1/C2/C4/C6 通过；C3 见降级说明；G2 已同步 current-note） |

## 2. subagent 调度台账

> `actual agent id` = task 工具返回的 `child_session_id`（`ses_...`）。超时未返回 id 的条目如实标「缺失（超时）」。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| W1-lead（首派） | — | general | 汇总索引 + 共享约定 | **缺失（task_timeout 600s）** | `docs/00_shared.md`（部分产出已落盘并被后继复用） | 组级包=规格基线 | 改派三能力叶直取 | 失败→改派 |
| W1-probe-key | — | general | 密钥文件可读性探测 | `ses_6if54wvybxws2wcvonqbbup2` | — | — | — | 已完成 |
| W1-image | P-W1-image | general | `00_image_spec.md` | `ses_gh6oexfjym2rab4l5uiocgqs` | `宣传模块/docs/` | 规格基线 | 重派 | 已完成 |
| W1-video | P-W1-video | general | `00_video_spec.md` | `ses_udagejtibsaolgliggtc5c2y` | `宣传模块/docs/` | 规格基线 | 重派 | 已完成 |
| W1-music | P-W1-music | general | `00_music_spec.md` | `ses_3rodlro6aeuiz4gphxo3jvxc` | `宣传模块/docs/` | 规格基线 | 重派 | 已完成 |
| W2-core | — | general | `mmx_core.py` | `ses_cmtcwf2ken4feo57pvbdcsa3` | `宣传模块/adapters/` | core 冻结面 | 重派 | 已完成 |
| W2-cli | — | general | `mmx_cli.py` | **缺失（task_timeout 600s）** | `宣传模块/adapters/`（产物已落盘且自检绿，主线程独立复跑确认） | core 冻结面 | 重派 | 已完成（id 缺失） |
| W2-image | P-W2-image | general | `mmx_image.py` + `docs/01_*` | `ses_cp6bixjnxnkbwhw7rvug4oye` | 同 | 适配器组 | 重派 | 已完成 |
| W2-video | P-W2-video | general | `mmx_video.py` + `docs/02_*` | `ses_2lxjgvx2dbqjdklnl7rctucr` | 同 | 适配器组 | 重派 | 已完成 |
| W2-music | P-W2-music | general | `mmx_music.py` + `docs/03_*` | `ses_numxucib34u3h5spf6tom4rn` | 同 | 适配器组 | 重派 | 已完成 |
| W2-fix-key | — | general | `_read_key_file` 换行取值修复 | `ses_axfsw4temk4wzf4y7lqml3ll` | `mmx_core.py` | core 冻结面 | 主线程亲修 | 已完成 |
| W2-evidence | — | general | `docs/04_smoke_evidence.md` | `ses_bfqdc2fiaoau7hcf547o33hn` | `out/evidence/` | 适配器组 | 重派 | 已完成 |
| W2-offline | — | general | `tests/test_offline.py` | `ses_qspicjvd5y3ti36vfshlhea6` | `宣传模块/tests/` | 适配器组 | 重派 | 已完成 |
| W2-fix-2153 | — | general | 2153 归因 + 音乐定性落档 | `ses_mg5fdgbtz7eincgjkxowkwsy` | `mmx_music.py` + 3 文档 | 适配器组 | 重派 | 已完成 |
| W3-lead | — | general | 三 skill + 索引 | `ses_pw57s6apv2lq2r7ppcnv4bt5` | `.opencode/skills/` | skill 触发边界规范 | W2 文档 | 已完成 |
| W3-video-leaf | P-W3-video | general | `mmx-video-adapter/SKILL.md` | `ses_m45y5xns4o7hasvtmxac5rzs` | 同 | 同上 | W3-lead | 已完成 |
| W3-music-leaf | P-W3-music | general | `mmx-music-adapter/SKILL.md` | 首派 `model_stream_stalled`（无 id）→ 重派 `ses_kk3xtk6mj5xrutksukq4y62t` | 同 | 同上 | W3-lead | 已完成 |
| W2-README | — | general | `README.md` + music skill 文案修正 | `ses_td7ya4gcqja3dk7dupm22wcg` | `宣传模块/README.md` | — | 重派 | 已完成 |
| W4-verify | — | general（非实现者） | `docs/05_independent_review.md` | `ses_slncyg5a6lqkpkwmumla4udh` | 同 | — | 回对应波次 | 已完成 |
| W4-fix6 | — | general | 4 警示 + 2 提示处置 | `ses_bnn5tnw4hburkqmdh4ovtjji` | `mmx_video.py` + 4 文档 + evidence | — | 回 W4 | 已完成 |
| W5-case | — | general | 本地图→data URL 修复 + 少女图→10s 电影级视频真机验证 | `ses_7twusixqewqnzjnddhofu2vg` | `out/case_girl/`（jpg + mp4 + 2 json + contact sheet） | — | 回 W2 适配器 | 已完成（¥5.143，未降级；主线程独立核验 corr=0.9999） |
| G2 | — | 主线程（非subagent） | current-note 七字段 + 变更档 | — | `current-note.md`、`.trae/documents/20261209_宣传模块_mmx媒体生成三适配器.md` | — | — | 已完成 |

## 3. 双通道测试计划（本任务实际执行方式）

- **通道 A（机械化）**：`宣传模块/tests/test_offline.py` —— **31 项**，零网络（独立核对用 socket 阻断器 3/3 生效验证）、零真实密钥、零花钱。覆盖：密钥四途径+换行格式回归 / 信封 A·B 归一 / 部分成功 / 错误码→退出码 / 重试幂等边界 / Deadline / base64+hex 落盘 / 原子写+unique / 下载 max_bytes 无半成品 / CLI 引擎校验 / 三适配器 16 子命令 dry-run / 非法参数 / **字段全集硬回归** / 源码无真实 key。
- **通道 B（机器活测）**：真机脚本调用 + 产物核验（magic bytes + sha256 + 字节数 + 服务端 OSS 原件绑定）。
  - 图片 ✅、视频 ✅、音乐 ❌（外部 410/2153）。
  - **置换说明**：`test_reports/_harness/test_entry_adapter.py` 是 eureka **产品测试资产**的正式入口；本任务是 `宣传模块/` 的宣发工具（非产品 runtime），故以「真实脚本调用 + 产物独立核验 + `out/evidence/` 原文留档」作为通道 B 实证，并在 note 显式记录该置换理由。
- 本任务不涉 UI/渲染 → 不适用前端三重闸门；不涉 dev 栈/核/桥 → 不触发多开并行资源门。

## 4. 回退点

- 任一子代理失败：同 `task_id` 续接；同类失败两次 → 换手重派（本轮 `mmx_cli` 与 W1-lead 均超时，产物经主线程独立复跑确认可用，未重派）。
- 规格与实现冲突：以**官方 OpenAPI 原文**为准（`docs/_raw/` 留档可复算）。
- 冒烟失败归因：区分「适配器缺陷」与「API/配额不可用」；后者标 `当前不可判定`/`已证实不可用` 并上报，**不得改写为成功**（音乐即此例）。
- 回滚：三适配器 + 两底座 + 文档 + 测试 + 3 skill 均为**新增**，删除即回滚；未改既有文件（`宣传模块/` 原只有 `mmxapi.md`）。
