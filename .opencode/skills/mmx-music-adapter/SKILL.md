---
name: mmx-music-adapter
description: "当需要判断 MiniMax 音乐能力能不能用、怎么调用、不能用怎么办时使用——入口是 python 宣传模块/adapters/mmx_music.py 的 4 个子命令（generate 文本+歌词→歌曲/纯音乐、cover 翻唱一步/两步、preprocess 免费前处理产 cover_feature_id、lyrics 只出歌词不出音频），交付物是带 path+bytes+sha256 的音频文件、cover_feature_id 或歌词 JSON。典型触发：给我出首宣传曲、把这首改成爵士、先看看这次生成要花多少钱、dry-run 看请求体对不对、换 key 后怎么配。何时不用（不用于）：改适配器代码或改 docs（那是代码修改）；只读查询（看已有产物、读文档、重算 sha256、列目录）；非媒体任务（写文档、规划、审查、测试设计）；图片/视频（各有独立 skill）；只查 MiniMax 音乐 API 规格而不调用（读 宣传模块/docs/00_music_spec.md）。已知本 key 不可用（HTTP 410 / api_code 2153），仅在换 key / 换方案时使用。"
---

# mmx-music-adapter

> 目标：**只读本文件就能判断音乐能不能用、不能用怎么办、换 key 后怎么调**，不必读 `mmx_music.py` 源码。
> 适配器脚本：`宣传模块/adapters/mmx_music.py`（冻结底座 `mmx_core.py` / `mmx_cli.py`，**只调用不修改**）。

---

## 1. 定位与边界

**一句话**：把 MiniMax 音乐 API 的**全部 22 个请求字段行**（3 端点 / 4 用途）映射成一条命令，调用一次就把音频落到本地并给出可核验证据（路径 + 字节数 + sha256），或产出结构化结果（`cover_feature_id` / 歌词 JSON）。

```bash
python 宣传模块/adapters/mmx_music.py <子命令> [参数...]
```

**定位（本 key 现状决定）**：音乐对本 key **已知不可用**（见 §2）⇒ 本 skill 不是「日常出曲手册」，而是「**已知不可用 → 仅在换 key / 换方案时使用**」的处置手册 + 调用契约。

**本 skill 允许做的**：调用适配器、读它的 `--json`、落盘产物、按失败码处置、判断该走哪条替代路径。

**本 skill 禁止做的**：

| 禁止 | 原因 |
|---|---|
| 在音乐已知停服时反复真实调用 | HTTP 410 是**永久**语义，重试只浪费时间/额度，不改变结果 |
| 修改 `宣传模块/adapters/*.py` | 底座冻结；改码走代码修改流程，不属于本 skill |
| 修改 `宣传模块/docs/00_*` / `0X_*_adapter.md` | 那是规格真相源，不是 skill 的写面 |
| 在命令或回复里打印密钥 | 密钥已在 `宣传模块/mmxapi.md` 配置好，**命令里不需要也不允许写 key** |
| 把真实 key 写进任何 skill / note / 命令模板 | 同上；输出里只应出现掩码（`sk-cp-…末4位`） |
| 靠 `--retries` 兜底生成类请求 | 四端点无幂等键，重试 = 重新生成并**再次扣费** |
| 只凭 `--json.ok` 或 `--dry-run` rc=0 宣布「音乐可用」 | 成功必须核实体产物；dry-run **不联网、不校验停服** |
| 为「跑通」擅自升档 / 换模型 | 套餐与档位问题（`2061`/`2068`）属人类裁决项 |

---

## 2. 能力可用性快照

> 🔴 **先看这段，再决定要不要动手**：**本 key 的音乐能力不可用**。真实 `generate --model music-3.0` 返回 **HTTP 410 / `api_code=2153`**，`msg`：「This Music API is no longer available to new users.」，**无任何产物**（`out/` 下连 `music/` 目录都没被创建）。
> 归因：**外部停服**——官方自 **2026-08-20** 起付费音乐接口不再面向新用户，`*-free` 免费接口**停止服务**，`models.md` 音乐模型表全部标注「已下线」。**这不是适配器缺陷**，改参数 / 重试 / 换子命令都不会变绿。

| 能力 | 状态 | 证据 |
|---|---|---|
| `generate`（音乐生成，`music-3.0` / `music-2.6`） | **不可用（永久）** | 真机 1 次：HTTP 410 / `api_code=2153`；无产物；规格预期错误码（`2068`/`2061`/`2022`/`2049`）均未命中，实测为规格未列的 `2153` |
| `cover`（翻唱，`music-cover`） | **不可用（同族同端点）** | 与 `generate` 共用 `POST /v1/music_generation`，未单独冒烟；停服为端点级 |
| `preprocess`（翻唱前处理） | **不可用（同属 Music API）** | 独立端点 `POST /v1/music_cover_preprocess`，同属已停服的 Music API 族；**免费**但不代表可用 |
| `lyrics`（歌词生成 / 编辑） | **不可用（同属 Music API）** | `POST /v1/lyrics_generation`，属官方公告中一并停用的「歌词生成」 |
| 是否实际扣费 | **当前不可判定** | 410 响应无 `usage` / 计费字段；按 410 Gone 语义**推断**未进入生成，但推断不是凭据（需控制台额度前后快照） |

> 区域：默认 **CN**（`api.minimaxi.com`）。本 key 在 global（`api.minimax.io`）实测 **401 / api_code 2049** —— 不要用 `--region global`。
> 密钥：**已在 `宣传模块/mmxapi.md` 配置**；解析优先级 `--api-key` > `MINIMAX_API_KEY` > `宣传模块/.mmx_key` > `宣传模块/mmxapi.md` 的 `key:` 行。命令里不需要也不允许写 key。

### 2.1 替代路径（4 类，各带代价）

| # | 路径 | 怎么做 | 代价 / 注意 |
|---|---|---|---|
| 1 | **换 key**（最省事） | 换一个**非新用户** MiniMax key（老账号 / 已开通音乐权限）→ **命令模板完全不变**，仍先 `--dry-run` 再真跑 | 成本 = 换 key 的组织成本；技术改动 **0**；新 key 仍需自行验证 `--json.ok` + 实体产物 |
| 2 | **换 provider** | 音乐在 MiniMax 以外开，改走其他音频供应商（本 skill **不覆盖**） | 需重新评估单价、接入方式、鉴权与产物落盘契约；不属于本适配器范围 |
| 3 | **换能力** | 要「有声宣发素材」→ 用视频：`宣传模块/adapters/mmx_video.py v2-generate ... --generate-audio`（H3 出有声视频，见 `mmx-video-adapter` skill）；只要「文字歌词」→ **人工撰写**，别指望 `lyrics`（同属已停服 Music API） | 视频路径**会真实扣费**（按秒计），须走成本门；人工撰写 = 人力成本，但 ¥0 且立即可得 |
| 4 | **降级** | 无音频 → 图片出图（`mmx-image-adapter`，¥0.143/张）+ 文案 | 交付形态改变；成本最低、可用性最高 |

**必先 `--dry-run`**：不花钱、不解析密钥、不联网，打印端点 + 请求体 + 成本预估。
**但 `--dry-run` 返回 rc=0 绝不代表音乐可用**——dry-run 只校验参数形状，**不联网、不校验停服**。这一点是本 skill 最容易被误读的地方。

> 📌 **口径沿革（不删史）**：原规格记「音乐可用性 **当前不可判定**」（`宣传模块/docs/00_music_spec.md` 表4 第1条原文保留）→ **2026-12-09 实测已定性为不可用（HTTP 410 / `api_code=2153`，永久）**。历史留痕：`--dry-run` 的 `cost.basis` 尾句仍写着「可用性 当前不可判定」（适配器文案未随实测更新，实测 dry-run 原文可见该句）。**以本 §2 的实测定性为准 = 不可用（永久）**；「当前不可判定」只剩「是否实际扣费」一项（见上表末行）。

---

## 3. Action Flow（6 步，不可跳步）

### 步骤 1 · 判断能力与参数（先选子命令，再定歌词来源）

**子命令决策表**

| 想做什么 | 子命令 | 端点 | 默认模型 | 计费 |
|---|---|---|---|---|
| 文本 + 歌词 → 歌曲（或纯音乐） | `generate` | `POST /v1/music_generation` | `music-3.0` | ≈¥1.00/首 |
| 拿现成音频改风格（**一步**：直接给参考音频） | `cover` | `POST /v1/music_generation` | `music-cover` | ≈¥1.00/首（同 generate 口径，推断） |
| 同上但**先换 `cover_feature_id`**（两步，可复用参考音频 + 显式歌词） | `preprocess` → `cover` | `/v1/music_cover_preprocess` → `/v1/music_generation` | `music-cover` | 前处理 **¥0** + ≈¥1.00/首 |
| 只写 / 改歌词（**不出音频**） | `lyrics` | `POST /v1/lyrics_generation` | —（无 model 概念） | ¥0.05/次 |

**模型选择**

| 模型 | 用于 | 单价（按量等值） |
|---|---|---|
| `music-3.0`（默认）/ `music-2.6` | `generate` 主力 | **≈¥1.00 / 首** |
| `music-cover` | `cover` / `preprocess` | ≈¥1.00 / 首（官方**未单列**，按 generate 口径**推断**，`cost.basis` 写明推断来源） |
| `music-3.0-free` / `music-2.6-free` / `music-cover-free` | 仅参数完整性保留 | ¥0 / 首，但**已停止服务**（真实调用几乎必然失败） |
| `music-2.0`（历史，不在当前 enum） | 仅备查 | ¥0.25 / 首 |
| 其它未知模型 | — | `cost.cny = null`（**禁止编价**） |

**必须在步骤 1 就定死的参数**

| 参数 | 纪律 |
|---|---|
| `--output-format` | **一律显式 `--output-format hex`**。`hex` 是当前**唯一可保证解析**的形态（官方字段 `data.audio` 已证实）；`url` 形态响应字段名官方未给 = 不可判定。不指定时官方默认 `hex`，但显式写最安全 |
| 歌词来源（`generate`） | 四选一且**必须能确定**：`--lyrics`（[1,3500]）／ `--lyrics-optimizer --prompt`／ `--is-instrumental --prompt`（纯音乐，与手写歌词互斥）。都给不出 ⇒ rc 2 |
| 参考音频（`cover` / `preprocess`） | `cover`：`--audio-url` / `--audio-base64` / `--cover-feature-id` **三选一必填其一**；`preprocess`：`--audio-url` / `--audio-base64` **二选一** |

**互斥 / 依赖（违反即 rc 2，中文可行动）**

| # | 规则 |
|---|---|
| R1 | `cover` 的 `--audio-url` ⊕ `--audio-base64` ⊕ `--cover-feature-id` 三选一，两两互斥 |
| R2 | `cover` 给 `--cover-feature-id` ⇒ **`--lyrics` 必填**（[10,1000]） |
| R3 | `generate` 的 `--is-instrumental` ⊕ 手写 `--lyrics`；且 `--is-instrumental` 时 `--prompt` 必填 |
| R4 | `--stream` ⇒ `--output-format` 只能 `hex` |
| R5 | `cover` 族**不接受** `--lyrics-optimizer` / `--is-instrumental`（传即报错） |
| R6 | `generate` 必须能确定歌词来源（见上表） |
| R7 | `preprocess` 必须 `--audio-url` 或 `--audio-base64` 二选一 |

### 步骤 2 · `--dry-run` 预算与预检（**必做，第 1 条命令永远是它**）

`--dry-run` 不联网、不解析密钥、不花钱，打印端点 + 真实请求体 + 成本预估。

```bash
python 宣传模块/adapters/mmx_music.py generate --prompt "轻快电子流行，女声" \
    --lyrics-optimizer --output-format hex --dry-run --json
```

**在 `--dry-run --json` 输出里逐项确认**：

1. `endpoint` 是你想要的端点（`generate`/`cover` 都应是 `POST /v1/music_generation`）；
2. `request_body` 里的 `model` / `prompt` / `lyrics` / `output_format` 与意图一致；`family` 恒 `"A"`；
3. `cost.cny` 是数字或 `null`（`null` = **当前不可判定**，按步骤 3 的「不可判定」行处理，**禁止自己编价**）；
4. 没有 `[参数错误]` / `[ERROR]` 落到 stderr（有则先改参数，别硬跑）。

> ⚠️ 本步通过 **≠ 能力可用**。dry-run 不联网，**看不到 410 / 2153**。所以步骤 3 之后还有一个「是否值得真跑」的判断（先看 §2）。

### 步骤 3 · 成本 / 配额门（先算，再决定要不要问人类）

以步骤 2 的 `cost.cny` 为准（`cost.cny` 是**按量计费等值**，不是 M Plan 实扣；M Plan 扣的是额度，且**音乐模型未列入 M Plan 可用模型表**）：

| 单次预估 `cost.cny` | 动作 |
|---|---|
| `null`（不可判定） | 按该子命令**最贵档当量**估算（音乐：¥1.00/首 × 首数），写进汇报；超过下表任一行阈值就按该行请示 |
| ≤ ¥1.00 | **直接执行**，无需请示 |
| ¥1.00 < x ≤ ¥5.00 | **直接执行**，但必须在回合汇报里登记「本次花费 + 本回合累计」 |
| ¥5.00 < x ≤ ¥20.00 | 执行前用 `question` 请示（选项：按此执行 / 换更省档 / 取消），附 `--dry-run` 输出 |
| > ¥20.00 | **禁止直接执行**：必须请示并给出降档方案（缩首数、先 `preprocess` 免费试、换方案） |
| **本回合累计 > ¥20.00** | 停手，汇报人类（不论单次多少） |

**成本口径提醒**：单价单位是「元/首」，与时长 / 采样率 / 比特率**无关**。`preprocess` **免费不计费**（可先试）；`lyrics` ¥0.05/次；先 `lyrics` 再 `generate` ⇒ ≈¥1.05。
**配额 vs 成本不可混谈**：音乐未列入 M Plan 可用模型表 ⇒ **无法声明剩余额度**，只能按调用次数控制成本。

### 步骤 4 · 真实执行（可直接复制；**先确认 §2：本 key 该步会拿 410**）

> 下面是**换到可用 key 之后**的模板形状。**不要在本 key 上直接跑**——除非人类明确要求复现停服证据。

```bash
# ① 最省 generate：歌词由 optimizer 按 prompt 自动生成（≈¥1.00/首）
python 宣传模块/adapters/mmx_music.py generate --prompt "轻快电子流行，女声" \
    --lyrics-optimizer --output-format hex --out-dir 宣传模块/out/music --json
```

```bash
# ② 纯音乐（无人声）：--is-instrumental 时 --prompt 必填；--lyrics 必须不传
python 宣传模块/adapters/mmx_music.py generate --is-instrumental \
    --prompt "钢琴独奏，温暖安静" --output-format hex --out-dir 宣传模块/out/music --json
```

```bash
# ③ 手写歌词（结构标签各占一行，`\n` 分隔）
python 宣传模块/adapters/mmx_music.py generate --prompt "民谣，木吉他" \
    --lyrics "[verse]\n街灯微亮，风把影子拉长\n[chorus]\n我还在等一场雨" \
    --output-format hex --out-dir 宣传模块/out/music --json
```

```bash
# ④ cover 一步（参考音频 URL；不传 --lyrics = 按参考音频 ASR 自动提取）
python 宣传模块/adapters/mmx_music.py cover --audio-url "https://example.com/a.mp3" \
    --prompt "改成爵士风格，节奏放慢" --output-format hex --out-dir 宣传模块/out/music --json
```

```bash
# ⑤ cover 两步：先 preprocess（免费，产 cover_feature_id，有效期 24h；--quiet 只打印该 id）
python 宣传模块/adapters/mmx_music.py preprocess --audio-url "https://example.com/a.mp3" --quiet
# → 拿到 ID 后再带歌词翻唱（两步：--cover-feature-id 出现 ⇒ --lyrics 必填）
python 宣传模块/adapters/mmx_music.py cover --cover-feature-id "<上一步的 ID>" \
    --prompt "改成爵士风格，节奏放慢" \
    --lyrics "[verse]\n街灯微亮，风把影子拉长" \
    --output-format hex --out-dir 宣传模块/out/music --json
```

```bash
# ⑥ lyrics edit：现有歌词 + 编辑方向 + 固定歌名（产物 = 歌词 JSON，不是音频）
python 宣传模块/adapters/mmx_music.py lyrics --mode edit \
    --lyrics "[verse]\n街灯微亮，风把影子拉长" --prompt "改得更温柔一些" --title "夜行" --json
```

**真实调用前会自动打印一行「停服风险」到 stderr**（`--no-warn` 关闭；`--dry-run` 不打印）。**不要**用 `--no-warn` 把这条风险提示静音掉——它是唯一的调用前提醒。

**agent 专用纪律**：长任务用 `--deadline` 收紧总墙（默认 600s）；**不要**靠 `--retries` 兜底（默认 0，改大 = 接受重复扣费）。

### 步骤 5 · 解析产物（别只看 `ok`）

`--json` 单行输出，按子命令取证据：

| 子命令 | 必取 | 用法 |
|---|---|---|
| `generate` / `cover` | `files[].path` + `files[].bytes` + `files[].sha256` | 交付路径（绝对）+ 可核验证据；报人类时**必须带** bytes 与 sha256 |
| `preprocess` | `cover_feature_id` | 两步翻唱入参；**有效期 24h**，过期须重新 preprocess（免费） |
| `lyrics` | `files[].path`（歌词 JSON）+ `lyrics` 字段 | 只出歌词，**没有音频** |
| 全部 | `data.status` | `2` = 已完成；`1` = 合成中（见步骤 6） |

- `ok: true` 但无任何实体产物（`files` 空 / 无 `cover_feature_id` / 无歌词）→ **本适配器定义上不可能成立**，视为异常。
- `cost.cny: null` → 报「成本不可判定」，**禁止编价**。
- 想知道平台实际返回了什么 → 看 `raw_keys`。**本适配器 `raw_keys` 保留 `base_resp`**（与图片 / 视频不同），可直接看到 `api_code` 的来源。
- `--quiet`：音频子命令 → 音频路径；`preprocess` → `cover_feature_id`；`lyrics` → 歌词 JSON 路径。**agent 优先用 `--json`** 解析产物路径（`--quiet` 拿不到 sha256）。

### 步骤 6 · 失败处置表（rc + api_code → 动作）

先记住唯一成功判据：**4 端点全部 Family A** ⇒ **HTTP 200 且 `base_resp.status_code == 0`**。HTTP 200 但 `status_code != 0` **一律判失败**。

| 现象 / `api_code` | rc | 动作 |
|---|---|---|
| **`2153` + HTTP 410** | **4** | **本 key 实测命中项**：新用户停服、**永久**、**重试无用**。按 §2.1 走替代路径；**登记不可判定并回报人类**，不要换子命令再试 |
| `2022`（模型不存在 / 无权使用） | 2 | 音乐域全部模型标「已下线」——最可能出现的码。**不重试** |
| `2061`（套餐不含该模型） | 2 | 疑套餐不含音乐。**不要为了跑通擅自升档**；登记不可判定上报 |
| `2068`（档位不足） | 7 | M Plan 档位不足 → **人类裁决**，不自动重试（重试只烧额度） |
| `2069`（模型已下线） | 2 | 音乐域无可替换的在售模型；登记不可判定并回报 |
| `401` / `2049` / `1004` / `2057` | 3 | 先确认**没加 `--region global`**（CN key 打 global 必报 2049）；仍失败 → 报人类换 key（勿在命令里贴 key 明文） |
| `1026` 输入涉敏 / `1027` 输出涉敏 | 2 | 改 `--prompt` / `--lyrics` / 参考音频方向；**同输入重试无效** |
| `2013` / `2014`（参数错 / 输入为空） | 2 | 核对长度区间（`generate` lyrics [1,3500] vs `cover` lyrics [10,1000]；`cover` prompt [10,300]） |
| `1002` / `1039` / `429` 限流 | 4 | 串行 + 拉长间隔；**不要**加 `--retries`（重复扣费）。共享 key 也可能是别的适配器把 RPM 占了 |
| `2067` / `2056` / `2062` / `1008` / `2053` / HTTP 402 | 7 | 额度 / 余额 / 积分 / 速率受限 → **停手报人类**；重试只会继续消耗 |
| **`data.status == 1`（合成中）且无音频** | 4 | 判**未完成**：音乐是**同步**接口、**无任务查询端点** ⇒ **不轮询、不自动重试**。稍后重跑会再计费 |
| **`url 形态响应字段名不可判定`** | 4 | 改 `--output-format hex` 重跑（会再扣费），或把 `raw_response` 回报人类 |
| **hex 非法**（奇数长度 / 非十六进制） | 6 | 已删半成品；报具体非法字符，不要手工拼字节 |
| 下载 / 落盘失败 | 6 | 已删半成品；查磁盘 / 目录可写；`url` 形态 24h 后过期需重跑 |
| `--deadline` 用尽 | 5 | **服务端可能已生成并计费**；先确认额度再决定是否重跑，不要默认重试 |
| 互斥 / 依赖冲突（§3 步骤 1 的 R1–R7） | 2 | 按报错里的具体规则改参数；不要用 `--extra-json` 绕过校验 |
| 退出码在表外或语义不明 | — | 报「未归类失败」+ 完整 `--json` + stderr，**不要**自行判成功 |

---

## 4. 参数速查表（最常用；全集见 §8 指针）

| 子命令 | 常用 flag | 说明 |
|---|---|---|
| `generate` | `-p/--prompt` `--lyrics` `--lyrics-optimizer` `--is-instrumental` `-m/--model` `--output-format hex` `--out-dir` `--out-prefix` | 出曲主力。歌词来源三选一必须确定；`--instrumental` 是 `--is-instrumental` 别名 |
| `cover` | `-p/--prompt`（必填 [10,300]） `--lyrics` `--audio-url` `--audio-base64` `--cover-feature-id` `--output-format hex` `--out-dir` | 三选一给参考音频；走 `--cover-feature-id` 时 `--lyrics` 必填 |
| `preprocess` | `--audio-url` `--audio-base64` `-m/--model music-cover`（唯一） | **免费**；产物 `cover_feature_id`（24h）；**不收** `--cover-feature-id` |
| `lyrics` | `--mode {write_full_song,edit}`（必填） `-p/--prompt` `--lyrics`（仅 edit 有效） `--title` | **不产音频**；产物是歌词 JSON |
| 通用 · 音频设置 | `--sample-rate {16000,24000,32000,44100}` `--bitrate {32000,64000,128000,256000}` `--format {mp3,wav,pcm}` | 三者官方仅 description 列举，与模型/格式的耦合限制不可判定；`--format` 决定落盘扩展名 |
| 通用 · 输出形态 | `--stream` `--output-format {url,hex}` `--aigc-watermark` | `--stream` 只能配 `hex`；水印仅 `stream=false` 生效 |
| **通用面（全子命令）** | `--json` `--quiet/-q` `--dry-run` `--print-endpoint` `--out` `--out-dir` `--out-prefix` `--overwrite` `--deadline` `--timeout` `--retries` `--region {auto,cn,global}` `--no-warn` `--extra-json` `--params-file` | agent 默认 `--json`；`--dry-run`/`--print-endpoint` 不联网、不解析密钥 |

**逃生口**：`--extra-json '<json>'` / `--params-file <path>` 深度合并进请求体（覆盖同名 flag）。
- `audio_setting` 整对象行的唯一承载方式就是 `--extra-json '{"audio_setting":{…}}'`，可与扁平 flag 叠加。
- **超长 base64 一律走 `--params-file`**（Windows 命令行上限约 32767 字符）。
- 只在适配器还没映射新字段时用，**不要**用它绕过参数校验。

---

## 5. 输出契约与退出码

**`--json` 稳定契约**（add-only 扩展）：

```json
{"ok": true, "capability": "music", "command": "generate",
 "endpoint": "POST /v1/music_generation", "model": "music-3.0", "family": "A",
 "http_status": 200, "api_code": 0,
 "cost": {"cny": 1.0, "basis": "music-3.0 ¥1.00/首 × 1 首（按量等值）"},
 "elapsed_s": 45.2,
 "files": [{"path": "宣传模块\\out\\music\\generate_20261208_120000.mp3",
            "bytes": 6291456, "sha256": "…", "source": "hex"}],
 "data": {"status": 2}, "cover_feature_id": null, "lyrics": null,
 "trace_id": "…", "raw_keys": ["data", "trace_id", "extra_info", "base_resp"]}
```

| 字段 | 含义 |
|---|---|
| `ok` | 是否成功（**唯一判据 = Family A 信封 + 实体产物**；无产物一律 `false`） |
| `command` / `endpoint` / `model` / `family` | 子命令 / `METHOD path` / 模型 / 信封族（恒 `"A"`） |
| `http_status` / `api_code` | HTTP 状态码 / `base_resp.status_code` |
| `cost` | `{cny: float\|null, basis: str}`；未知一律 `null`（**禁止编价**） |
| `elapsed_s` | 本次耗时（秒） |
| `files[]` | 实体产物：`{path, bytes, sha256, source}`；`source` ∈ `hex` / `url`（音频）或 JSON sidecar（`preprocess` / `lyrics`） |
| `data` | `{status: 1\|2}`（`1` 合成中 / `2` 已完成；缺失为 `null`） |
| `cover_feature_id` | `preprocess` 返回的 id；`cover` 回显入参 id；其余 `null` |
| `lyrics` | `lyrics` 子命令返回的歌词全文；其余 `null` |
| `trace_id` | 响应 `trace_id`（取不到回退 `request_id`） |
| `raw_keys` | 响应顶层键全集（保序，**含 `base_resp`**）——据此发现未预期字段 |

**add-only 扩展**（不破坏上述契约）：`retries`、`warnings[]`、`extra_info`（如 `music_duration`）、`audio_source`、`title`、`error{exit_code,message}`、`raw_response`（失败时保留原始响应，音频串已替换为长度占位符）。

**三态输出**：默认（人类）= 摘要；`--quiet` = 只打印产物；`--json` = 单行 JSON（密钥一律遮蔽）。

**退出码**：

| 码 | 含义（音乐域实例） |
|---|---|
| `0` | 成功（**必须有实体产物**：音频文件 / `cover_feature_id` / 歌词 JSON） |
| `2` | 参数 / 用法错误（互斥、缺依赖、枚举非法；`2013`/`2014`/`1026`/`1027`/`2022`/`2061`/`2069`） |
| `3` | 认证 / 权限（`1004`/`2049`/`2057`/HTTP 401） |
| `4` | API 业务失败（**`2153`+410**、`data.status=1` 未完成、无产物、url 字段名不可判定、限流退避耗尽、服务端错误） |
| `5` | 网络 / 超时（含 `--deadline` 用尽） |
| `6` | IO：产物下载 / 落盘失败（**含 hex 非法**） |
| `7` | 资源 / 配额受限（`2068`/`2056`/`2062`/`2067`/`1008`/`2053`/HTTP 402） |

> 注：`2153` 映射 **rc 4**（不映射 7）——7 的语义是「充值 / 提档可解」，而 2153 是**永久停用**，映射到 7 会把上层引向错误处置。

---

## 6. 重试 / 时间墙纪律

| 项 | 默认 | 纪律 |
|---|---|---|
| `--retries` | **0** | 四端点无幂等键（幂等**不可判定**）：重试 = 重新生成并**再次扣费**。`2153`/`2022`/`2061` 等**强制不可重试**；**不要**为提高成功率调大 |
| `--timeout` | **300s**（非底座通用 60s） | 音乐是长文本同步生成，官方未给典型耗时（不可判定）⇒ 取保守值 |
| `--deadline` | **600s**（代码级时间墙） | 覆盖单请求 + 下载；用尽 → rc 5，**服务端可能已生成并计费**，重跑前先确认额度 |
| `--poll-interval` | 3（**不适用**） | 音乐同步、**无任务查询端点** ⇒ 本适配器**不轮询** |
| 认证回退 | `--region auto` | 仅在未显式给 `--base-url` 时对 CN 备用域名复验**一次**；**绝不**自动切 global |
| 单次测试 / 单命令时长 | ≤5min | 更长请拆批或请示，不要靠把墙调大 |

---

## 7. 陷阱速查（标题索引）

1. **`--dry-run` rc=0 ≠ 音乐可用** —— dry-run 不联网、不校验停服；真实调用仍会拿 410 / 2153。
2. **410 是永久语义** —— 重试、换子命令、换模型都不会变绿；只有换 key / 换方案。
3. **`-free` 模型名还在 enum 里但已停止服务** —— 参数完整性保留，真实调用几乎必然失败，别把它当省钱路径。
4. **`cover` / `preprocess` 都会 410** —— 停服是 Music API 族级的，不是 `generate` 一个端点的问题。
5. **`lyrics` 不是「本地写歌词」** —— 它调 `POST /v1/lyrics_generation`，同属停服族；要歌词就用人工撰写。
6. **`--lyrics-optimizer` / `--is-instrumental` 传给 `cover` 会报错** —— 这两个字段仅 `generate` 族支持（R5）。
7. **`--cover-feature-id` 一旦出现，`--lyrics` 就必填** —— 两步翻唱不是「可省歌词」（R2）。
8. **`cover_feature_id` 24h 过期** —— 过期即需重新 `preprocess`（免费）；不要缓存当长期资产。
9. **`cover` 的 prompt 区间是 [10,300]，不是 generate 的 [1,2000]** —— 同一个 `-p` 换了子命令就换区间，长度不足直接被拒（rc 2）。
10. **`--stream` 只能配 `--output-format hex`** —— 配 `url` 会被前置拦（rc 2）。
11. **`output_format=url` 的响应字段名不可判定** —— 可能落 rc 4；一律显式 `hex` 才是可解析形态。
12. **`raw_keys` 保留 `base_resp`（与图片/视频不同）** —— 别以为它被去掉了，`api_code` 的来源就在里面。
13. **`cost.cny: null` 不等于免费** —— 是「当前不可判定」，禁止编价。
14. **`--no-warn` 只是关掉 stderr 提示行，不改可用性** —— 静音风险提示是最糟的省事。
15. **`music_duration` 是产物音频时长（ms），不是生成耗时** —— 别拿它当性能数据。

---

## 8. 深入（渐进式披露）

| 想知道 | 读这里 |
|---|---|
| 22 字段逐字段取值 / 默认 / 约束（含 34 行按子命令展开） | `宣传模块/docs/03_music_adapter.md` §2 |
| 参数真相源（3 端点 / 4 用途 / 3 请求 schema / 表3 CLI 映射 / 表4 缺口） | `宣传模块/docs/00_music_spec.md` |
| 区域 / 两套信封（音乐全 A 族）/ 错误码 / 限速 / 超时重试 / 成本口径 | `宣传模块/docs/00_shared.md` |
| 6 条完整可复制示例 + 互斥报错原文 | `宣传模块/docs/03_music_adapter.md` §3 / §4 |
| hex vs url 三级兜底策略 | `宣传模块/docs/03_music_adapter.md` §6 |
| 本 key 实测证据（音乐 410 / 2153 / 成本账 / 扣费不可判定） | `宣传模块/docs/04_smoke_evidence.md` §2 / §4 / §5 / §6 |
| 当前不可判定项（不得据推断填充） | `宣传模块/docs/03_music_adapter.md` §9（表4 六项 + A1–A4） |
| 脚本自带的 flag 全集 | `python 宣传模块/adapters/mmx_music.py <子命令> --help` |
| 要有声视频替代路径 | `mmx-video-adapter` skill（`宣传模块/adapters/mmx_video.py v2-generate ... --generate-audio`） |
| 要图片降级路径 | `mmx-image-adapter` skill（`宣传模块/adapters/mmx_image.py h3-generate`） |
