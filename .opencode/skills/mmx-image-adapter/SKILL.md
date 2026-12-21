---
name: mmx-image-adapter
description: "当需要真的把一张图生成或改出来并落到本地时使用——用 MiniMax H3-Image / image-01 出图、图生图、改图（参考图给 URL 或本地文件）、或在出图前先把 prompt 做平台侧增强；具体入口是 python 宣传模块/adapters/mmx_image.py 的 6 个子命令（h3-generate / h3-edit / h3-edit-upload / h3-context-ir / generate / subject-ref），交付物是带 path+bytes+sha256 的可核验图片文件。典型触发：给我出张宣传配图、把这张图改成水彩、批量出 4 张季节图、先看看这次出图要花多少钱、dry-run 看请求体对不对。不用于：改适配器代码或改 docs（那是代码修改）；只读查询（看已有产物、读文档、重算 sha256、列目录）；非媒体任务（写文档、规划、审查、测试设计）；视频或音乐素材（各有独立 skill）；只想查 MiniMax 图片 API 规格而不调用（直接读 宣传模块/docs/00_image_spec.md）。Use when actually generating or editing image files onto disk through the mmx image adapter (text-to-image, image edit, image-upload edit, prompt enhancement), or when budgeting/inspecting one text-to-image request. Not for adapter code edits, read-only inspection, non-media tasks, or video/music assets."
---

# mmx-image-adapter

> 目标：**只读本文件就能正确使用图片适配器**，不必读 `mmx_image.py` 源码。
> 适配器脚本：`宣传模块/adapters/mmx_image.py`（冻结底座 `mmx_core.py` / `mmx_cli.py`，**只调用不修改**）。

---

## 1. 定位与边界

**一句话**：把 MiniMax 图片 API 的 73 个请求字段映射成一条命令，调用一次就把图落到本地并给出可核验证据（路径 + 字节数 + sha256）。

```bash
python 宣传模块/adapters/mmx_image.py <子命令> [参数...]
```

**本 skill 允许做的**：调用适配器、读它的 `--json`、落盘产物、按失败码处置。

**本 skill 禁止做的**：

| 禁止 | 原因 |
|---|---|
| 修改 `宣传模块/adapters/*.py` | 底座冻结；改码走代码修改流程，不属于本 skill |
| 修改 `宣传模块/docs/00_*` / `0X_*_adapter.md` | 那是规格真相源，不是 skill 的写面 |
| 在命令或回复里打印密钥 | 密钥已在 `宣传模块/mmxapi.md` 配置好，**命令里不需要也不允许写 key** |
| 把真实 key 写进任何 skill / note / 命令模板 | 同上 |
| 自动重试生成类请求 | 图片域官方不支持幂等，重试 = 重新生成并**再次扣费** |
| 只按 `--json.ok` 就宣布成功 | 必须核 `files[].path/bytes/sha256` 实体证据 |

---

## 2. 能力可用性快照

> 实测时点 2026-12-09（本 key，CN 区）。状态栏里「未定 / 未测」= 不得宣称可用。

| 能力 | 状态 | 证据 |
|---|---|---|
| `h3-generate`（`MiniMax-H3-Image`，1K / n=1） | **可用** | 真机成功 12.5s，产物 sha256 独立复核一致 |
| `h3-edit` / `h3-edit-upload` | **可用**（同族同端点） | 与 `h3-generate` 同模型族，未单独冒烟 |
| `h3-context-ir` | **可用**（不产图，按 token 计费） | 参数面与同族一致；**成本恒 `null`（不可判定）** |
| `generate` / `subject-ref`（v1 `image-01` 族） | **可用性未定** | 官方标为历史接口；本 key 的 M Plan 是否含该族**当前不可判定**，未冒烟 |

> 区域：默认 **CN**（`api.minimaxi.com`）。本 key 在 global（`api.minimax.io`）实测 **401 / api_code 2049** —— 不要用 `--region global`。

---

## 3. Action Flow（6 步，不可跳步）

### 步骤 1 · 判断能力与参数（先选族，再选子命令）

**子命令决策表**

| 需求 | 子命令 | 参考图怎么给 | 信封 |
|---|---|---|---|
| 文本 → 图（**默认走这条**） | `h3-generate` | 无 | B |
| 改图（参考图已有公网 URL / `mm_file://` / data URI） | `h3-edit` | `--images-image-url <URL>`（最多 16 张） | B |
| 改图（参考图在本机磁盘） | `h3-edit-upload` | `--image a.png --image b.png`（上传顺序即编号） | B |
| 只想要平台扩写后的 prompt（**不产图**） | `h3-context-ir` | 可选 `--images-image-url` | B |
| 极便宜出图（历史模型，量小） | `generate` | 无 | A |
| 历史模型「人物主体参考」图生图 | `subject-ref` | `--subject-reference-image-file <URL>` | A |

> 信封不按路径判族：`h3-*` 虽在 `/v1/*` 路径但属 **B**（真实 HTTP 码）；`generate`/`subject-ref` 属 **A**（HTTP 200 也要看 `base_resp.status_code`）。别自己判族，看 `--json.family`。

**模型选择表**

| 模型 | 何时用 | 1K 单价（按量等值） |
|---|---|---|
| `MiniMax-H3-Image`（默认） | 默认选择 | **¥0.143 / 张** |
| `MiniMax-H3-Image-Highspeed` | 只要速度、可接受 +62% 成本；且需 Explore 及以上档位 | ¥0.2319 / 张 |
| `image-01` / `image-01-live`（v1） | 只想要便宜且量极小 | ¥0.0250 / 张（**限速 RPM 10 / TPM 60，批量立刻撞限流**） |

**必须在步骤 1 就决定的两个参数**

| 参数 | 纪律 |
|---|---|
| `--area` | **必须显式写 `1K`**。不写 = 服务端默认 **4K**，单价从 ¥0.143 涨到 ¥0.2261（**+58%**） |
| `--n` | 明确张数。冒烟/试探一律 `--n 1` |

### 步骤 2 · `--dry-run` 预算与预检（**必做，第 1 条命令永远是它**）

`--dry-run` 不联网、不解析密钥、不花钱，打印端点 + 真实请求体 + 成本预估。

```bash
python 宣传模块/adapters/mmx_image.py h3-generate -p "一只橘猫坐在窗台上" --area 1K --n 1 --dry-run --json
```

**在 `--dry-run --json` 输出里逐项确认**：

1. `endpoint` 是你想要的端点；
2. `request_body` 里的 `model` / `area` / `n` / `prompt` 与意图一致（**`area` 缺失就是 4K，立刻补 `--area 1K`**）；
3. `cost.cny` 是数字：`null` 表示**当前不可判定**（如 `h3-context-ir`、编辑 2K/4K），此时按步骤 3 的「不可判定」行处理；
4. 没有 `[警告]` / `[参数错误]` 落到 stderr（有则先改参数，别硬跑）。

### 步骤 3 · 成本 / 配额门（先算，再决定要不要问人类）

以步骤 2 的 `cost.cny` 为准（`cost.cny` 是**按量计费等值**，不是 M Plan 实扣；M Plan 扣的是周额度，具体数值不可判定）：

| 单次预估 `cost.cny` | 动作 |
|---|---|
| `null`（不可判定） | 按该子命令**最贵档当量**估算（图片：编辑类取 ¥0.35/张 × `n`），写进汇报；超过下表任一行阈值就按该行请示 |
| ≤ ¥1.00 | **直接执行**，无需请示 |
| ¥1.00 < x ≤ ¥5.00 | **直接执行**，但必须在回合汇报里登记「本次花费 + 本回合累计」 |
| ¥5.00 < x ≤ ¥20.00 | 执行前用 `question` 请示（选项：按此执行 / 换更省档 / 取消），附 `--dry-run` 输出 |
| > ¥20.00 | **禁止直接执行**：必须请示并给出降档方案（`--area 1K`、`--n` 拆批、换 `image-01`） |
| **本回合累计 > ¥20.00** | 停手，汇报人类（不论单次多少） |

**配额口径（不可与成本混谈）**：本 key 为 M Plan 订阅 Key，图片只耗**周额度**、不耗 5 小时额度；官方未公开具体额度 → **只能按调用次数上限控制成本，不能声明剩余额度**。

**限速**：H3 文生图/编辑 **IPM 1000**（按 `n` 计入请求张数）；`h3-context-ir` RPM 200；v1 仅 **RPM 10 / TPM 60**。批量一律串行，不要一开始就并发。

### 步骤 4 · 真实执行（可直接复制）

```bash
# ① 最省默认路径：H3 文生图 1K，出 1 张（≈¥0.143）
python 宣传模块/adapters/mmx_image.py h3-generate -p "一只橘猫坐在窗台上" \
    --area 1K --n 1 --out-dir 宣传模块/out/image --json
```

```bash
# ② 批量 4 张：只取路径给 shell / agent 用（--quiet 每行一个绝对路径）
python 宣传模块/adapters/mmx_image.py h3-generate -p "同一棵树的春夏秋冬" \
    --area 1K --n 4 --out-dir 宣传模块/out/image --out-prefix seasons --quiet
```

```bash
# ③ 改图（参考图在本地磁盘，走 multipart；多文件按顺序编号）
python 宣传模块/adapters/mmx_image.py h3-edit-upload -p "改成水彩风格，保留构图" \
    --image a.png --image b.png --area 1K --out-dir 宣传模块/out/image --json
```

```bash
# ④ 改图（参考图已有公网 URL，走 JSON 端点，无需上传）
python 宣传模块/adapters/mmx_image.py h3-edit -p "改成水彩风格" \
    --images-image-url "https://example.com/ref.png" --area 1K --json
```

**agent 专用纪律**：长任务/网络抖动时用 `--deadline` 收紧总墙（默认 900s）；**不要**靠 `--retries` 兜底（默认 0，改大 = 接受重复扣费）。

### 步骤 5 · 解析产物（别只看 `ok`）

`--json` 单行输出，取这三样就是证据：

| 取什么 | 怎么用 |
|---|---|
| `files[].path` | 交付路径（绝对路径）；`--quiet` 模式下 stdout 每行一个路径 |
| `files[].bytes` + `files[].sha256` | 可核验证据：报给人类时**必须带**（空文件/半成品都会被 sha 暴露） |
| `partial` + `failures[]` | `partial: true` = 部分成功（`files` 非空 **且** `failures` 非空）。**失败项永远不会被静默丢弃**，按 `failures[].code` 逐个归因 |

- `ok: true` 但 `files: []` → **不可能成立**，视为异常（`ok` 的定义就是「至少 1 张落盘」）。
- `cost.cny: null` → 报「成本不可判定」，**禁止自己编一个数**。
- 需要复核平台实际返回了什么 → 看 `raw_keys`（响应顶层键，已去 `base_resp`）。

### 步骤 6 · 失败处置表（rc + api_code → 动作）

| 现象 / `api_code` | rc | 动作 |
|---|---|---|
| 参数越界 / 互斥 / 缺必填（`--n 99`、`--area 8K`、`size`+`area` 同给、缺 `--prompt`） | 2 | 按报错文案改参数；**不要**用 `--extra-json` 绕过适配器校验 |
| `401` / `2049` / `1004` | 3 | 确认没加 `--region global`（CN key 打 global 必报 2049）；**不要**换 key（已在 `宣传模块/mmxapi.md` 配好）；仍失败 → 报人类 |
| `1026` 输入涉敏 / `1027` 输出涉敏 | 2 | 改 prompt 或参考图方向；**同输入重试无效** |
| `1002` / `1039` / `429` 限流 | 4 | 串行 + 拉长间隔；**不要**加 `--retries`（会重复扣费） |
| `2061` / `2068`（套餐/档位不支持） | 2 / 7 | 换 `MiniMax-H3-Image`；**不要为了跑通擅自升档** |
| `2067` / `1008` / `2053` / HTTP 402（额度/余额/积分） | 7 | **停手报人类**；重试只会继续消耗 |
| 全部图片失败（`generated_images = 0`） | 4 | 报每个 `failures[].code/message` + `raw_keys`，按上面各行处置 |
| 部分成功（HTTP 200 + 个别 `data[].error`） | **0** | 成功图已落盘；把 `failures[]` 一并报给人类，**重跑失败项会产生新费用** → 先问 |
| `--deadline` 用尽 / 600s 超时 | 5 | **服务端可能已生成并计费**；先确认额度再决定是否重跑，不要默认重试 |
| 下载/落盘失败 | 6 | 已删半成品；检查磁盘/权限与目录可写；`url` 24h 后过期需重跑（会再计费） |
| 退出码在表外或语义不明 | — | 报「未归类失败」+ 完整 `--json` + stderr，**不要**自行判成功 |

---

## 4. 参数速查表（最常用；全集见 §8 指针）

| 子命令 | 常用 flag | 说明 |
|---|---|---|
| `h3-generate` | `-p/--prompt` `--area 1K` `--n` `--model` `--size` `--aspect-ratio` `--output-format` `--out-dir` `--out-prefix` | 出图主力。`--area` **必写**；`--size 宽x高` 与 `--aspect-ratio` 互斥 |
| `h3-edit` | `-p` `--images-image-url` `--images` `--area` `--n` `--out-dir` | 参考图是 URL / `mm_file://` / data URI 时用 |
| `h3-edit-upload` | `-p` `--image`（可重复） `--area` `--n` `--out-dir` | 参考图在本机磁盘时用；1–16 个，≤64MiB/个 |
| `h3-context-ir` | `-p` `--model MiniMax-H3-Image`（唯一） `--images-image-url` `--size` `--aspect-ratio` | **不产图**；产物是增强后的 prompt；成本恒 `null` |
| `generate`（v1） | `-p` `--model image-01` `--aspect-ratio` `--n` `--response-format` `--seed` `--no-prompt-optimizer` | 历史模型；RPM 10 |
| `subject-ref`（v1） | `-p` `--subject-reference-type character` `--subject-reference-image-file` `--aspect-ratio` | 历史模型图生图 |
| **通用面（全子命令）** | `--json` `--quiet/-q` `--dry-run` `--print-endpoint` `--out-dir` `--out-prefix` `--deadline` `--timeout` `--region cn` `--extra-json` `--params-file` | agent 默认 `--json`；人类阅读默认摘要 |

**逃生口**：`--extra-json '<json>'` / `--params-file <path>` 深度合并进请求体（覆盖同名 flag）——仅在适配器还没映射新字段时用，不要用它绕过参数校验。

---

## 5. 输出契约与退出码

**`--json` 稳定契约**（add-only 扩展）：

```json
{"ok": true, "partial": false, "capability": "image", "command": "h3-generate",
 "endpoint": "POST /v1/images/generations", "model": "MiniMax-H3-Image", "family": "B",
 "http_status": 200, "api_code": 0, "request_id": "…",
 "cost": {"cny": 0.143, "basis": "MiniMax-H3-Image t2i area=1K ¥0.1430/张 × 1 张"},
 "elapsed_s": 12.3, "retries": 0,
 "files": [{"path": "D:\\eureka_agent\\宣传模块\\out\\image\\x.jpg", "bytes": 257775, "sha256": "…", "url": "https://…"}],
 "failures": [], "raw_keys": ["id", "data", "usage"]}
```

**`--quiet`**：只逐行打印 `files[].path`（失败仍走 stderr + 非 0 退出码）。

**退出码**：

| 码 | 含义 |
|---|---|
| `0` | 成功（**含部分成功**；至少 1 张落盘） |
| `2` | 参数 / 用法错误 |
| `3` | 认证 / 权限（多为区域错：CN key 打 global） |
| `4` | API 业务失败（限流耗尽 / 服务端 / 全部图片失败 / 无可落盘产物） |
| `5` | 网络 / 超时（含 `--deadline` 用尽） |
| `6` | 产物下载或落盘失败 |
| `7` | 资源 / 配额受限（档位 / 额度 / 余额 / 积分 / HTTP 402） |

**落盘默认**：`宣传模块/out/image/`；默认不覆盖（同名自动 `-1/-2` 递增），只有 `--overwrite` 才覆盖。

---

## 6. 重试 / 时间墙纪律

| 项 | 默认 | 纪律 |
|---|---|---|
| `--retries` | **0** | 图片官方不支持幂等：重试 = 重新生成并**再次扣费**。**不要**为提高成功率调大 |
| `--timeout` | H3 子命令 **600s** / v1 **120s** | 与 `--deadline` 独立 |
| `--deadline` | **900s**（代码级墙） | 用尽 → rc 5；服务端可能已生成并计费，重跑前先确认额度 |
| 认证回退 | `--region auto` | 仅在「未显式给 `--base-url`」时对 CN 备用域名复验**一次**；**绝不**自动切 global |
| 单次测试 / 单命令时长 | ≤5min | 更长请拆批或请示，不要靠把墙调大 |

---

## 7. 陷阱速查（标题索引）

1. **不传 `--area` 就是 4K** —— 贵 58%（¥0.2261 vs ¥0.1430）。`--dry-run` 的 `cost` 会按 4K 暴露它。
2. **`--n` 会乘成本** —— `--n 10` 不是「试试」，是 10 次出图费用。
3. **`h3-context-ir` 不产图** —— 它只返回增强 prompt；把它当出图命令会以为「失败」。
4. **`--stream` 只能配 `--response-format url`** —— 配 `b64_json` 会被前置拦（rc 2）。
5. **`size` 与 `area` 互斥** —— `--size 1024x1024` 时再给 `--area` 会被拒。
6. **`--disable-prompt-enhanced` 必须同时给尺寸** —— 否则 400（适配器前置拦，rc 2）。
7. **`url` 24h 过期** —— 过期即需重跑（会重新计费）；不要缓存 URL 当长期资产。
8. **`--quiet` 在部分成功时只打印成功路径** —— 失败项要回 `--json.failures` 看，别以为全成。
9. **`cost.cny: null` 不等于免费** —— 是「当前不可判定」，禁止编价。
10. **v1 限速 RPM 10** —— 批量场景用 v1 会立刻撞限流，不是适配器问题。

---

## 8. 深入（渐进式披露）

| 想知道 | 读这里 |
|---|---|
| 73 个字段逐字段取值/默认/约束 | `宣传模块/docs/01_image_adapter.md` §2 |
| 请求 schema 真相源 | `宣传模块/docs/00_image_spec.md` |
| 区域 / 两套信封 / 错误码 / 超时重试 / 成本口径 | `宣传模块/docs/00_shared.md` |
| 6 子命令完整可复制示例 | `宣传模块/docs/01_image_adapter.md` §3 |
| 本 key 实测证据（能力可用性 / 成本账） | `宣传模块/docs/04_smoke_evidence.md` |
| 当前不可判定项（不得据推断填充） | `宣传模块/docs/01_image_adapter.md` §7 |
| 脚本自带的 flag 全集 | `python 宣传模块/adapters/mmx_image.py <子命令> --help` |
