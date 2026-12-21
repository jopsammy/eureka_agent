---
name: mmx-video-adapter
description: "当需要真的把一段视频做出来、取回来或取消掉并落到本地时使用——用 MiniMax H3 族（v2，默认）或 Hailuo 族（v1，历史）做文生视频 / 图生视频（首帧、尾帧、首尾帧）/ 参考图·参考视频·参考音频驱动 / 提示词增强（--ctx-ir，不产视频）/ 768P→2K 再生成（--regenerate），以及任务查询、任务列表、产物下载、取消删除；具体入口是 python 宣传模块/adapters/mmx_video.py 的 6 个子命令（generate / v2-generate / query / list / download / delete），交付物是带 path+bytes+sha256 的可核验 mp4。典型触发：给我生成一段 6 秒产品宣传短片、把这张首帧图做成视频、先 dry-run 看看这条要花多少钱、查一下那个 task_id 跑完没有、把已成功的任务下载下来、把排队中的任务取消。不用于：改适配器代码或改 宣传模块/docs（那是代码/文档修改）；不调用 API 的只读查询（看已有产物、读文档、重算 sha256、列目录）；非视频任务（写文档、规划、审查、测试设计、闲聊）；图片或音乐素材（各有独立 skill：mmx-image-adapter / mmx-music-adapter）；只想查 MiniMax 视频 API 规格而不调用（直接读 宣传模块/docs/00_video_spec.md）。Use when actually producing, fetching or cancelling a video file through the mmx video adapter (t2v / i2v / fl2v / s2v / v2 content-based create / ctx-ir / regenerate / query / list / download / delete), or when budgeting one video request. Not for adapter code or docs edits, read-only inspection, non-video tasks, image or music assets, or pure API-spec reading."
---

# mmx-video-adapter

> 目标：**只读本文件就能正确使用视频适配器**，不必读 `mmx_video.py` 源码。
> 适配器脚本：`宣传模块/adapters/mmx_video.py`（冻结底座 `mmx_core.py` / `mmx_cli.py`，**只调用不修改**）。
> 参数真相源：`宣传模块/docs/00_video_spec.md`（10 端点 / 64 请求字段行）。

---

## 1. 定位与边界

**一句话**：把 MiniMax 视频 API 的 10 个端点、64 个请求字段行映射成一条命令——提交 → **轮询到终态** → 取产物落盘，并给出可核验证据（路径 + 字节数 + sha256）。

```bash
python 宣传模块/adapters/mmx_video.py <子命令> [参数...]
```

**本 skill 允许做的**：调用适配器、读它的 `--json`、落盘产物、按失败码处置。

**本 skill 禁止做的**：

| 禁止 | 原因 |
|---|---|
| 修改 `宣传模块/adapters/*.py` | 底座冻结；改码走代码修改流程，不属于本 skill |
| 修改 `宣传模块/docs/00_*` / `0X_*_adapter.md` | 那是规格真相源，不是 skill 的写面 |
| 在命令 / 回复 / skill / note 里打印或写入真实 key | 密钥已在 `宣传模块/mmxapi.md` 配置好，**命令里不需要也不允许写 key**；输出里只会出现掩码（前 6 位 + … + 末 4 位） |
| 自动重提生成类请求 | 「失败是否退还额度」= **当前不可判定** ⇒ 重提可能**重复扣额度** |
| 用 `--region global` | CN key 打 `api.minimax.io` 实测 **401 / api_code 2049** |
| 只按 `--json.ok` 就宣布成功 | 必须核 `files[].path/bytes/sha256` 实体证据 |
| 把超时（rc 5）写成成功或空值 | 超时 = 任务仍在服务端跑，`task_id` 保留可续查 |

---

## 2. 能力可用性快照

实测口径：`宣传模块/docs/04_smoke_evidence.md`（2026-12-09）。**视频冒烟上限 = 1 次**，因此「未测 ≠ 可用」。

| 能力 | 状态 | 证据 |
|---|---|---|
| `v2-generate` + `MiniMax-H3-Lite`（480P / 4s / 16:9） | **可用** | 真机成功 **33.7s**（task `472102821290621`，4 次轮询 `running→succeeded`），产物 sha256 独立复核一致（04 §2/§5） |
| v2 `MiniMax-H3`（768P / 2K）、`Highspeed`、`Max` | **未测**（非不可判定） | 冒烟上限 1 次，本次只用最省档跑 1 次 ⇒ **不得宣称可用** |
| `--ctx-ir`（`/v2/h3_context_ir`）/ `--regenerate`（`/v2/video_regeneration`） | **均未测**（仅离线校验端点与参数面；regen 形态一另需**白名单**） | 02 §1.4 / §2.7 / §9；无真机证据 |
| v1 `generate`（Hailuo 族 4 场景） | **可用性未定**；是否含在 M Plan 订阅内 = **当前不可判定** | 未冒烟；04 §5.1 / §6 U3（M Plan 可用视频模型只列 H3） |
| `query` / `list` / `download` / `delete` | **可用**（只读面已实测） | 04 §3 C8：`list` rc 0、`cost.cny=0.0`、`items`/`total` 正常 |

> **区域**：默认 **CN**（`api.minimaxi.com`）。该 key 在 global（`api.minimax.io`）**无效（401 / api_code 2049）** —— 不要用 `--region global`。

---

## 3. Action Flow（6 步，不可跳步）

### 步骤 1 · 判断能力与参数（先选族 / 子命令，再定四个形状参数）

**子命令决策表**

| 需求 | 子命令 | 关键 flag | 信封 |
|---|---|---|---|
| 文本 → 视频（**默认走这条**） | `v2-generate` | `-p` + `--resolution` `--duration` `--ratio` | B |
| 图 → 视频（首帧 / 尾帧 / 首尾帧） | `v2-generate` | `--first-frame` / `--last-frame`（**不可与参考族混用**） | B |
| 参考图 / 参考视频 / 参考音频驱动 | `v2-generate` | `--ref-image`（≤9 张）/ `--ref-video`（≤3 段）/ `--ref-audio`（≤3 段） | B |
| 只想要平台扩写后的提示词（**不产视频**） | `v2-generate --ctx-ir` | 端点变 `/v2/h3_context_ir` | B |
| 768P → 2K 再生成 | `v2-generate --regenerate` | `--source-task-id`（形态一）或 `--base-video`（形态二，二选一） | B |
| 轮询超时后查状态 / 取产物 / 取消 | `query` / `download` / `delete` | `--task-id` | B |
| 看最近 7 天有哪些任务 | `list` | `--filter-status` `--page-size` | B |
| 人明确要 Hailuo 风格 / 历史模型 | `generate` | `--first-frame-image` / `--last-frame-image` / `--subject-type`+`--subject-image` | A |

> **信封不按路径猜**：`generate` 全部 **A**（HTTP 200 也要看 `base_resp.status_code`）；`v2-generate` / `query` / `list` / `delete` 全部 **B**（真实 HTTP 码）。看 `--json.family` 即可。

**模型档位表**

| 模型 | 可用分辨率 | 时长 | 单价（输出，按秒） | 何时用 |
|---|---|---|---|---|
| **`MiniMax-H3-Lite`** | 480P / 768P | 4–15 | **¥0.16** / ¥0.26 | **最省档，冒烟/试探首选**；**不支持 `ratio=adaptive`** |
| `MiniMax-H3`（官方默认） | 768P / **2K** | 4–15 | ¥0.50 / ¥0.80 | 主推档 |
| `MiniMax-H3-Highspeed` | 480P / 768P | 4–15 | ¥0.40（两档同价，偏高上限） | 极速档 |
| `MiniMax-H3-Max` | 480P / 768P | **5–15（不支持 4s）** | ¥0.33 / ¥0.50（+输入视频加价） | 需 `extra.prompt_expansion_mode` |
| v1 `MiniMax-Hailuo-02` | 512P / 768P / 1080P | **仅 6 / 10** | **¥0.60/条（512P·6s，v1 最省）** | 历史模型、fl2v 唯一 |
| v1 `MiniMax-Hailuo-2.3` | 768P / 1080P | 仅 6 / 10 | ¥2.00 / 条（768P·6s）、¥3.50（1080P·6s） | 人点名 Hailuo 风格 |

**必须在步骤 1 就定下来的四个参数**

| 参数 | 纪律 |
|---|---|
| `--model` | 默认走 v2；最省 = `MiniMax-H3-Lite`。v1 只在人明确要 Hailuo、或 v2 报 `2068` 且 v1 恰好可用（**需实测，不预设**）时走 |
| `--resolution` | v2 创建/再生成**必填**；与模型不匹配（`H3`+`480P`、`Lite`+`2K`）→ rc 2 |
| `--duration` | v2 连续 4–15（Max 5–15）；v1 **仅 6 / 10**（`--duration 3` → rc 2） |
| `--ratio` | **Lite 必须显式给**（如 `--ratio 16:9`）：Lite 不支持 `adaptive`，不给只会告警、服务端按默认值可能报错 |

> v2 **没有** `prompt_optimizer` 入参；增强走独立 `--ctx-ir` 任务。`--ctx-ir` / `--regenerate` **互斥**。

### 步骤 2 · `--dry-run` 预算与预检（**必做，第 1 条命令永远是它**）

`--dry-run` 不联网、不解析密钥、不花钱，打印端点 + 真实请求体 + 成本预估。

```bash
python 宣传模块/adapters/mmx_video.py v2-generate -p "一只橘猫坐在窗台上，镜头缓慢推进" \
    --model MiniMax-H3-Lite --resolution 480P --duration 4 --ratio 16:9 --dry-run --json
```

**在 `--dry-run --json` 输出里逐项确认**：

1. `endpoint` 是你想要的端点（`--ctx-ir` / `--regenerate` 会反映真实端点，不是 `/v2/video_generation`）；
2. `request_body` 里的 `model` / `resolution` / `duration` / `ratio` / `content[]` 与意图一致（`content[]` 顺序 = `text → first_frame → last_frame → reference_image → reference_video → reference_audio → base_video`）；
3. `cost.cny` 是数字：`null` 表示**当前不可判定**（`--ctx-ir` / `--regenerate` / 部分 v1 组合），按步骤 3 第一行处理；**禁止自己编价**；
4. `warnings` 为空、stderr 没有 `[警告]` / `[参数错误]`（有则先改参数，别硬跑）。

### 步骤 3 · 成本 / 配额门（先算，再决定要不要问人类）

以步骤 2 的 `cost.cny` 为准（`cost.cny` 是**按量计费等值**，不是 M Plan 实扣；M Plan 扣的是额度，数值不可判定）：

| 单次预估 `cost.cny` | 动作 |
|---|---|
| `null`（不可判定） | 按该子命令**最贵档当量**估算（视频：`MiniMax-H3` 2K ¥0.80/秒 × 时长），写进汇报；超过下表任一行阈值就按该行请示 |
| ≤ ¥1.00 | **直接执行**，无需请示 |
| ¥1.00 < x ≤ ¥5.00 | **直接执行**，但必须在回合汇报里登记「本次花费 + 本回合累计」 |
| ¥5.00 < x ≤ ¥20.00 | 执行前用 `question` 请示（选项：按此执行 / 换更省档 / 取消），附 `--dry-run` 输出 |
| > ¥20.00 | **禁止直接执行**：必须请示并给出降档方案（换 `H3-Lite` 480P、缩 `--duration`、拆批） |
| **本回合累计 > ¥20.00** | 停手，汇报人类（不论单次多少） |

**自己算等值的口径**：`输出秒 × 单价/秒`（如 `H3-Lite` 480P 4s = 0.16 × 4 = ¥0.64，**最省冒烟**）；v1 按条（`Hailuo-02` 512P/6s = ¥0.60/条）。

**配额口径（不可与成本混谈）**：官方未公开 M Plan 视频额度 ⇒ **只能按调用次数上限控制，不能声明剩余额度**。本 key 的 M Plan 档位（Go/Explore/Build/Scale）**当前不可判定**；`Go` 档无视频模型。

**限速**：v2 **RPM 300 / inflight 30**；v1 **RPM 20**。批量一律串行提交，不要一开始就并发。

### 步骤 4 · 真实执行（可直接复制）

```bash
# ① 最省默认路径：v2 文生视频 H3-Lite 480P 4s（≈¥0.64），阻塞轮询到落盘
python 宣传模块/adapters/mmx_video.py v2-generate -p "一只橘猫坐在窗台上，镜头缓慢推进" \
    --model MiniMax-H3-Lite --resolution 480P --duration 4 --ratio 16:9 \
    --out-dir 宣传模块/out/video --out-prefix promo_t2v --deadline 900 --json
```

```bash
# ② 图生视频（首帧 + 有声输出，H3 768P 6s ≈ ¥3.00）
python 宣传模块/adapters/mmx_video.py v2-generate -p "镜头缓慢推进，光斑摇曳" \
    --first-frame "https://example.com/first.png" \
    --model MiniMax-H3 --resolution 768P --duration 6 --generate-audio \
    --out-dir 宣传模块/out/video --out-prefix promo_i2v --deadline 900 --json
```

```bash
# ③ 异步提交 → 续查 → 续取（网络抖动 / 长任务 / 逼近时间墙时的标准姿势）
python 宣传模块/adapters/mmx_video.py v2-generate -p "一段城市夜景延时摄影" \
    --model MiniMax-H3-Lite --resolution 480P --duration 4 --ratio 16:9 \
    --async --deadline 120 --json                                    # 只拿 task_id，rc 0
python 宣传模块/adapters/mmx_video.py query  --task-id <TASK_ID> --json              # 看 status
python 宣传模块/adapters/mmx_video.py download --task-id <TASK_ID> \
    --out-dir 宣传模块/out/video --deadline 300                      # 取产物（幂等可重试）
```

**agent 专用纪律**：长任务用 `--deadline` 收紧总墙（默认 900s 代码级墙）；**不要**靠 `--retries` 兜底（生成类默认 0，改大 = 接受重复扣额度）。**单次执行时长按测试纪律 ≤5min**，更长请走 `--async` + 分次续查，而不是把墙调大。

### 步骤 5 · 解析产物（别只看 `ok`）

`--json` 单行输出，取这三样就是证据：

| 取什么 | 怎么用 |
|---|---|
| `files[].path` + `files[].bytes` + `files[].sha256` | 交付证据；报给人类时**必须带齐三样**（0 字节 / 半成品会被 sha 与 bytes 暴露）。`--quiet` 模式下 stdout 每行一个路径 |
| `task_id` + `status` | **超时 / 失败也保留**；这是 `query` / `download` 续接的唯一凭据 |
| `error{exit_code,message,api_code,http_status}` + `raw_keys` | 失败归因；`raw_keys` 用于发现未预期字段 |

- `ok: true` 但 `files: []` → **不可能成立**，视为异常（`ok` 的定义就是「任务 `succeeded` 且至少 1 个产物落盘」）。
- `--async` / 超时下**没有产物**：`--quiet` 打印的是 **`task_id`**（不是路径，别当文件用）。
- `cost.cny: null` → 报「成本不可判定」，**禁止编价**。
- `--json` 下轮询进度行走 **stderr**，不污染 stdout。

### 步骤 6 · 失败处置表（rc + api_code → 动作）

| 现象 / `api_code` | rc | 动作 |
|---|---|---|
| 枚举越界 / 区间越界 / 模型×参数不匹配 / 缺必填 / 互斥（`--ctx-ir`+`--regenerate`、帧族+参考族、regen 两形态同给）/ `--poll-interval 1` / `--deadline 0`；`api_code 2013`（官方「参数错误」，查不存在的 `task_id` 也归此类） | 2 | 按报错文案改参数；**不要**用 `--extra-json` 绕过适配器校验 |
| `1004` / `2049` / HTTP 401 | 3 | 先确认**没有** `--region global`（CN key 打 global 必报 2049）；key 已在 `宣传模块/mmxapi.md` 配好，**不要**换 key；仍失败 → 报人类 |
| `2068`（档位不足，如 Go 无视频） | 7 | 换 `MiniMax-H3-Lite` 或降档需求；**不要为了跑通擅自升档** |
| `2061` / `2022`（套餐不支持 / 模型不可用） | 2 | 换模型；v1 历史模型可能不在订阅内（**当前不可判定**）→ 改走 v2 |
| `1045`（并发超限，v2 inflight 30） | 4 | 等排队任务结束再提交；串行化 |
| `1002` / `1039` / `429` 限流 | 4 | 底座指数退避（受 `--deadline` 截断）；因生成类 `retries=0`，需显式 `--retries 2` 并接受重复扣额度风险 |
| `1026`（输入涉敏）/ `1027`（输出涉敏） | 2 | 改 prompt / 素材方向；**同输入重试无效** |
| `2067` / `1008` / `2053` / `2056` / `2062` / HTTP 402 | 7 | **停手报人类**；重试只会继续消耗 |
| 任务 `status=failed`（带 `error.code`） | 4 | 任务已受理后失败；**失败是否退额不可判定 ⇒ 不自动重提**，看 `error.message` + `usage` 后由人类决定是否改 prompt 重跑 |
| 任务 `status=cancelled` | 4 | 已取消；重提 = 新任务、新计费 |
| 任务 `succeeded` 但 `content.url` 为空 | 4 | URL 已过期 → 重新 `query` 取新 URL 再 `download` |
| `download` 报「下载不完整」/ 0 字节 | 6 | `file.bytes` 与本地不一致，已删不完整文件；重跑 `download`（幂等） |
| `delete` 报「任务正在运行」 | 4 | 仅 `queued` 可 cancel、`succeeded`/`failed` 可 delete；`running`/`cancelled` 等结束再来 |
| `--deadline` 用尽 / 网络超时 | 5 | **不是失败**：任务仍在跑 → `query --task-id <ID>` 续查、`download --task-id <ID>` 续取 |
| 退出码在表外或语义不明 | — | 报「未归类失败」+ 完整 `--json` + stderr，**不要**自行判成功 |

---

## 4. 参数速查表（最常用；全集见 §8 指针）

| 子命令 | 常用 flag | 说明 |
|---|---|---|
| `v2-generate` | `-p/--prompt` `--model` `--resolution` `--duration` `--ratio` `--first-frame` `--ref-image` `--generate-audio` `--async` `--ctx-ir/--regenerate` | **主力**。四个形状参数（model/resolution/duration/ratio）必须齐；`--ctx-ir` 与 `--regenerate` 互斥 |
| `generate`（v1） | `-p` `--model` `--duration {6,10}` `--resolution` `--first-frame-image` `--last-frame-image` `--subject-type/--subject-image` `--prompt-optimizer` `--json` | 历史模型，按条计费；场景由 flag 组合判定。**s2v 给 `--duration`/`--resolution` → rc 2** |
| `query` | `--task-id` `--v1` `--json` `--quiet` `--deadline` | 查单任务；`--v1` 走 v1 查询取 `file_id`（path/schema **当前不可判定**，02 §8 U1） |
| `list` | `--filter-status`（可重复） `--filter-task-type` `--filter-model` `--filter-task-ids` `--page-size` `--page-num` `--quiet` | 仅近 **7 天**；不计费 |
| `download` | `--task-id` `--file-id` `--url` `--out` `--out-dir` `--overwrite` | `--task-id` = v2（query→`content.url` 直下）；`--file-id` = v1（`/v1/files/retrieve`）；`--url` 过期即失败 |
| `delete` | `--task-id` `--skip-precheck` `--json` | 执行前本地状态预检；`--skip-precheck` 交服务端裁决 |
| **通用面（全子命令）** | `--json` `--quiet/-q` `--dry-run` `--print-endpoint` `--out` `--out-dir` `--out-prefix` `--overwrite` `--deadline` `--timeout` `--poll-interval` `--region cn` `--extra-json` `--params-file` | agent 默认 `--json`；人类阅读默认摘要 |

**旁路命令（不计费 / 历史模型，可直接复制）**

```bash
# v1 最省：Hailuo-02 512P 6s = ¥0.60/条（历史模型，订阅内是否含 = 当前不可判定）
python 宣传模块/adapters/mmx_video.py generate -p "镜头缓推" \
    --first-frame-image "https://example.com/a.png" \
    --model MiniMax-Hailuo-02 --resolution 512P --duration 6 --json

# 列最近 7 天成功任务（只取 ID 给 shell / agent 用） / 取消排队中的任务
python 宣传模块/adapters/mmx_video.py list --filter-status succeeded --page-size 20 --quiet
python 宣传模块/adapters/mmx_video.py delete --task-id <TASK_ID>
```

**逃生口**：`--extra-json '<json>'` / `--params-file <path>` 深度合并进请求体（覆盖同名 flag）；`--content-json <json>` 原样透传整个 `content[]`（给了它则忽略 `--prompt` 与各素材 flag）。仅在适配器还没映射新字段时用，不要用来绕过参数校验。

---

## 5. 输出契约与退出码

**`--json` 稳定契约**（add-only 扩展）：

```json
{"ok": true, "capability": "video", "command": "v2-generate", "endpoint": "POST /v2/video_generation",
 "model": "MiniMax-H3-Lite", "family": "B", "task_id": "472102821290621", "status": "succeeded",
 "http_status": 200, "api_code": null, "cost": {"cny": 0.64, "basis": "MiniMax-H3-Lite 480P ¥0.16/秒 × 4s 输出…"},
 "elapsed_s": 33.7,
 "files": [{"path": "D:\\…\\宣传模块\\out\\video\\promo_t2v.mp4", "bytes": 225631, "sha256": "…", "url": "https://…"}],
 "task": {"id": "472102821290621", "status": "succeeded", "resolution": "480P", "duration": 4, "ratio": "16:9"},
 "usage": {"total_seconds": 4, "output_seconds": 4}, "error": null, "raw_keys": ["task", "content", "usage"]}
```

- **纯查询类**（`query` / `list` / `download` / `delete`）`cost.cny = 0.0`（`basis` 写「查询接口不计费」）。
- **`--ctx-ir` / `--regenerate`**：`cost.cny = null`（不可判定），另有 `enhanced_prompt`（ctx-ir）/ `mode`（create/ctx-ir/regenerate）。
- **`--quiet`**：只逐行打印 `files[].path`；**无产物时（`--async` / 超时）打印 `task_id`**；失败仍走 stderr + 非 0 退出码。
- **落盘默认**：`宣传模块/out/video/`；默认**不覆盖**（同名自动 `-1/-2` 递增），只有 `--overwrite` 才覆盖。

**退出码**：

| 码 | 含义 |
|---|---|
| `0` | 成功（任务 `succeeded` 且至少 1 个产物落盘；`--async` 提交成功；查询/下载/删除成功） |
| `2` | 参数 / 用法错误（枚举越界、区间越界、模型×参数不匹配、缺必填、互斥冲突、`--poll-interval < 2`、`api_code 2013`） |
| `3` | 认证 / 权限（`1004` / `2049` / `2057` / HTTP 401，多为区域错） |
| `4` | API 业务失败（任务 `failed` / `cancelled`、限流耗尽、无 `task_id`、成功但无 `content.url`、`delete` 预检拒绝） |
| `5` | 网络 / 超时（含 `--deadline` 用尽，**`task_id` 保留**） |
| `6` | 产物下载或落盘失败（不留半成品；bytes 不一致即删） |
| `7` | 资源 / 配额受限（`2068` / `2067` / `1008` / `2053` / `2056` / `2062` / HTTP 402） |

---

## 6. 重试 / 时间墙纪律

| 项 | 默认 | 纪律 |
|---|---|---|
| **生成类 POST**（v1/v2 创建、`--ctx-ir`、`--regenerate`） | **`--retries 0`，禁自动重提** | 规格明确「失败是否退还额度 = 当前不可判定」⇒ 自动重提可能**重复扣额度**；只在「未收到任何响应」（DNS/连接失败）时才由底座重试，一旦拿到 `task_id` 立即停止 |
| **轮询 GET / 下载 / retrieve / DELETE** | **2**（`--retries` 可改） | 幂等可重试；退避 `min(0.5·2ⁿ, 30)s` + 抖动，受 `--deadline` 截断 |
| 认证 / 参数 / 涉敏 / 额度 / 模型不可用 | ❌ 不重试 | 重试无意义，直接映射退出码 |
| `--poll-interval` | **10s**（视频；**硬下限 2s**，`<2` → rc 2） | 首轮**立即**执行（不等 10s）；轮询次数上限 10000 |
| `--timeout` / `--deadline` | 60s / **900s**（**代码级**墙，单调时钟） | `--timeout` 是单请求超时，与 `--deadline` 独立；用尽 → rc 5 + `task_id` 保留，**超时不是失败也不是成功** ⇒ `query` 续查 / `download` 续取 |
| 单次执行时长 | ≤5min | 更长请 `--async` + 分次续查，**不要**把墙调大 |
| 显式 `--retries N`（N>0） | — | 会**同时**影响生成与轮询（N>0 即接受「生成可能重复提交」的风险） |

**时效边界（缺一不可，且不许缓存 URL）**

| 对象 | 时效 |
|---|---|
| 任务本身可查询窗口 | **最近 7 天**（`[T-7天, T)`）；超窗报 `invalid task_id` |
| `content.url`（v2 产物直链） | **限时**（具体秒数不可判定）；过期即重新 `query` 取新 URL |
| v1 `download_url` | 按 **9h 保守**；过期重新 `retrieve` |
| 上传素材 `file_id` | **7 天**；过期报 `file expired`，需重新上传 |

---

## 7. 陷阱速查（标题索引）

1. **`--help` 里 `--poll-interval` 写「默认 3」是通行文案，不是视频默认** —— 视频实际 **10s**（源码 `DEFAULT_POLL_INTERVAL_S = 10.0` / `MIN_POLL_INTERVAL_S = 2.0`，见 `mmx_video.py:120-122` 与 02 §5.2）。按 3s 估算等待会严重低估。
2. **`--async` 只属于 `generate` / `v2-generate`** —— 给 `query` / `list` / `download` / `delete` 就是 rc 2。
3. **Lite + 不给 `--ratio` 不报错但危险** —— Lite 不支持 `adaptive`，未给只告警，服务端可能按默认 `adaptive` 报错。最省冒烟**必须显式 `--ratio 16:9`**。
4. **超时（rc 5）既不是成功也不是失败** —— `task_id` 保留、任务仍在服务端跑；写成空值或「完成」都是假闭合。
5. **`retries=0` 是刻意的** —— 「失败是否退额不可判定」，自动重提 = 可能白扣一次额度。调大 `--retries` 等于自己承担重复扣费。
6. **`cost.cny: null` 不等于免费** —— `--ctx-ir` / `--regenerate` / 部分 v1 组合没有已取证单价；按最贵档当量估并在汇报里写明，**禁止编价**。
7. **`--ctx-ir` 不产视频** —— 它返回增强后的提示词；把它当生成命令会误判为「失败」。
8. **`--regenerate` 形状被钉死** —— `model` 只能是 `MiniMax-H3`、`resolution` 恒 `2K`（未给自动补）；两形态（`--source-task-id` / `--base-video`）**二选一**且形态一需**白名单**。
9. **帧族与参考族互斥** —— `first_frame`/`last_frame` 与 `reference_*` 混用会在构造期被拦（rc 2）；别指望服务端裁决。
10. **7 天窗口 + 限时 URL 是两把不同的刀** —— 任务超 7 天查不到；`content.url` 几小时内就可能过期。**不缓存 URL**，失败即回 `query`。
11. **`--quiet` 无产物时打印的是 `task_id`** —— `--async` / 超时场景下把它当路径用会得到「文件不存在」。
12. **v1 场景由 flag 组合判定，模型必须配场景** —— `--last-frame-image` 只配 `MiniMax-Hailuo-02`；`s2v` 给 `--duration` / `--resolution` 直接 rc 2（这两项决定计费/形状）。
13. **单次视频冒烟上限 = 1 次** —— 别用「多跑几次试试」代替 `--dry-run`。`H3` 768P/2K、`Highspeed`、`Max`、v1 Hailuo **均未测**，不得据 dry-run 推断可用。

---

## 8. 深入（渐进式披露）

| 想知道 | 读这里 |
|---|---|
| 64 个字段逐字段取值 / 默认 / 约束（含 v1 四场景、v2 三形态） | `宣传模块/docs/02_video_adapter.md` §2 |
| 请求 schema 真相源（10 端点 / 表2 / 表3 / 表4 / 表5） | `宣传模块/docs/00_video_spec.md` |
| 区域 / 两套信封 / 错误码 / 超时重试 / 成本口径 / 文件链路 | `宣传模块/docs/00_shared.md` |
| 6 子命令完整可复制示例 + 字段裁剪规则 | `宣传模块/docs/02_video_adapter.md` §3 / §2.9 |
| 轮询与时间墙（状态枚举、续查姿势、幂等边界） | `宣传模块/docs/02_video_adapter.md` §5 |
| 本 key 实测证据（能力可用性 / 成本账 / 失败路径） | `宣传模块/docs/04_smoke_evidence.md` |
| 当前不可判定项（U1–U12，**不得据推断填充**） | `宣传模块/docs/02_video_adapter.md` §8 |
| 脚本自带的 flag 全集 | `python 宣传模块/adapters/mmx_video.py <子命令> --help` |

**当前不可判定（本 skill 不替你裁决，遇到就登记）：**

| # | 项 | 状态 |
|---|---|---|
| 1 | v1 查询端点 path / schema（`query --v1`、`generate` 轮询链路） | 当前不可判定（02 §8 U1） |
| 2 | `content.url` 具体过期秒数 / 单条视频实测耗时量级 | 当前不可判定 ⇒ **不缓存 URL**；`--deadline 900s` 是经验上界，超时属正常分支（02 §8 U2 / U10） |
| 3 | 任务失败是否退还额度 | 当前不可判定（02 §8 U3）⇒ `retries=0` |
| 4 | `H3-Highspeed` 480P 单价（0.26 vs 0.40 口径冲突） | 部分可判定；本适配器取 0.40 = **偏高上限估算**，不可用于精确对账（02 §8 U6） |
| 6 | v1 Hailuo 是否含在 M Plan 订阅内 / 本 key 所属 M Plan 档位 | 当前不可判定（04 §6 U3 未冒烟；档位 = 02 §8 U12，**直接决定视频能否调用**） |
