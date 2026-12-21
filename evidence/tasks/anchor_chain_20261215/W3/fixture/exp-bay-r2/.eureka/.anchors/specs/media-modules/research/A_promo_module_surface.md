# A · 宣传模块（mmx 媒体生成三适配器）接口面勘察笔记

> 任务：只读勘察 `D:\eureka_agent\宣传模块`，为 `D:\视频与音乐产出模块` 的「生图 / 视频 / 音乐」三模块提供形态对照基线。
> 勘察方式：只读（Python 读文件 + AST/argparse 静态内省；未执行任何生成命令、未联网、未改任何被勘对象）。
> 勘察日期：2026-12（以文件内容为准；被勘对象文档自述取证时点 2026-12-09 / 2026-12-11）。
> 关键文件清单：`README.md`（15 KB）、`mmxapi.md`（131 B，**仅密钥载体**）、`adapters/mmx_core.py`（1855 行）、`adapters/mmx_cli.py`（1521 行）、`adapters/mmx_image.py`（1892 行）、`adapters/mmx_video.py`（2749 行）、`adapters/mmx_music.py`（1893 行）、`docs/00_shared.md`、`docs/00_{image,video,music}_spec.md`、`docs/0{1,2,3}_{image,video,music}_adapter.md`、`docs/04_smoke_evidence.md`、`docs/05_independent_review.md`、`docs/_raw/*`（26 份官方原文快照）、`tests/test_offline.py`（1355 行）、`out/**`（真机产物与证据）。
> **安全声明**：`mmxapi.md` 内含明文 API key（本笔记不复制、不落任何真实 key 片段）。

---

## 0 · 一句话定性

宣传模块 = **「MiniMax 开放平台（mmx）图片 / 视频 / 音乐 API」的三个命令行适配器**。每个适配器把能力 API 的**全部请求字段**映射为 CLI flag（数据驱动：`Field` 声明表 → argparse → 嵌套请求体 → 校验），调用一次即完成「提交 →（视频）轮询 → 取产物 → 原子落盘 → 输出可核验证据（路径 + 字节数 + sha256）」。

- 入口三条命令：`python 宣传模块/adapters/mmx_{image,video,music}.py <子命令> [参数] ...`
- 机器接口：`--json`（单行 JSON，稳定契约，add-only 扩展）；退出码 0/2/3/4/5/6/7。
- 人类接口：人类摘要 / `--quiet`（只打产物路径或关键 id）。
- 共享传输底座：`mmx_core.py`；共享参数引擎：`mmx_cli.py`。

---

## 1 · 目录结构与每个文件职责

```
D:\eureka_agent\宣传模块\
├─ README.md                     15 KB  · 面向「人 + LLM agent」的总入口（10 节，见 §6）
├─ mmxapi.md                     131 B  · **只含明文 API key**（`key:` 独占一行 + 下一行 key 值）。
│                                         ← 名字像 API 文档，实为「第 4 优先级密钥文件」；API 事实源不在这里
├─ adapters/
│  ├─ mmx_core.py                1855 行 · 共享传输底座（组级冻结面）：鉴权/区域/传输/两套信封归一/
│  │                                      错误码→退出码/Deadline/落盘原语/成本预估/JSONL日志/输出/run_main
│  ├─ mmx_cli.py                 1521 行 · 参数引擎（纯标准库，不 import requests、不 import mmx_core）：
│  │                                      Field 声明 → argparse → collect_body → 7 类校验 → 逃生口合并 → dry-run 渲染
│  ├─ mmx_image.py               1892 行 · 图片适配器（6 子命令，覆盖 5 端点 / 6 请求 schema / 73 字段行）
│  ├─ mmx_video.py               2749 行 · 视频适配器（6 子命令，覆盖 10 个 method+path 端点 / 64 字段行）
│  └─ mmx_music.py               1893 行 · 音乐适配器（4 子命令，覆盖 3 端点 / 4 用途 / 22 字段行）
├─ docs/
│  ├─ 00_shared.md               34 KB  · 跨能力共享基线：区域/鉴权/两套信封/错误码表/限速/文件链路/超时重试/单价
│  ├─ 00_image_spec.md           10.8 KB· 图片 API 参数全集（表1 端点 / 表2 字段 / 表3 CLI 映射 / 表4 缺口）
│  ├─ 00_video_spec.md           15.0 KB· 视频 API 参数全集（表1 端点 10 / 表2 字段 64 / 表3 查询下载 / 表4 CLI 映射 / 表5 缺口）
│  ├─ 00_music_spec.md           9.0 KB · 音乐 API 参数全集（表1 端点 / 表2 字段 22 / 表3 CLI 映射 / 表4 缺口）
│  ├─ 01_image_adapter.md        25.8 KB· 图片适配器说明书（决策表/参数全集/示例/输出契约/退出码/落盘/失败处置）
│  ├─ 02_video_adapter.md        36.0 KB· 视频适配器说明书（v1/v2 选型/档位表/轮询与时间墙/输出契约/退出码）
│  ├─ 03_music_adapter.md        26.3 KB· 音乐适配器说明书（互斥规则/输出契约/hex vs url 不确定性/停服风险）
│  ├─ 04_smoke_evidence.md       11.6 KB· 真机冒烟取证：成功三态表 / 8 条失败路径 / 成本账 / 可用性结论表
│  ├─ 05_independent_review.md   24.9 KB· 独立核对报告（C1–C7 判据结论 + 4 警示 + 2 提示 + 未核验项）
│  ├─ _probe_image_fields.md     730 B  · 单点探针（v1 ImageGenerationReq 字段清单）
│  └─ _raw/                      26 份  · 官方原文快照（OpenAPI JSON + guide/models/pricing/errorcode/ratelimits 等 md）
└─ tests/
   └─ test_offline.py            1355 行· 离线测试（零网络、零真实密钥；自带 runner，PASS/FAIL 计数 + 退出码）
out/  （产物与证据，见 §5.4）
├─ image/                        · 图片成功产物（h3-generate_20261209_183142.jpg）
├─ video/                        · 视频成功产物（v2-generate_20261209_183233.mp4）
├─ evidence/                     · 失败路径取证（c1…c8 *.raw.txt + batch1/1b/2.json + run_evidence.py + 成功 json 原文 + 音乐 410 原文）
├─ case_girl/                    · 一条「图→视频」样例链产物（图、视频、抽帧 png、ffprobe json、contact sheet、image.json/video.json/video_run.log）
└─ b0_sample/                    · B0 样片验证样本（S1–S13 步骤件 / scripts/ 驱动 / raw / frames / logs / evidence / adapter_evidence）
```

**四层文档分工（README §3 原话）**：
- `SKILL.md`（在 `D:\eureka_agent\.opencode\skills\mmx-*-adapter\`，本次未读）= 教「该不该做、怎么做」；
- `docs/0X_*_adapter.md` = 「参数怎么填」；
- `docs/00_*_spec.md` = 「API 到底允许什么」（**参数唯一真相源**）；
- `docs/04_smoke_evidence.md` = 「实际发生了什么」（**可用性唯一真相源**）。

---

## 2 · 适配器对外接口面

### 2.1 统一调用约定（三适配器完全一致）

- 入口：`python <adapter>.py <subcommand> [flags]`；`main()` = `run_main(_dispatch)` → `sys.exit(main())`。
- 通用面（`mmx_cli._register_common`，19 个 flag；三适配器一致；子命令 parser 自动注册且默认值 `SUPPRESS`，防止写在子命令之前的通用面参数被覆盖）：

| flag | 语义 |
|---|---|
| `--model/-m` | 模型名（API 字段 `model`），取值随能力/子命令枚举校验 |
| `--out PATH` / `--out-dir DIR` | 单文件落盘路径 / 目录自动命名（默认目录：`宣传模块/out/{image,video,music}/`） |
| `--json` | 单行 JSON 输出（稳定契约，密钥掩码） |
| `--quiet/-q` | 只打印产物路径（或关键 id：`task_id` / `cover_feature_id` / 歌词 JSON 路径） |
| `--dry-run` | 不解析密钥、不联网：打印端点 + 真实请求体 + `compute_cost` 预估（可配 `--json`） |
| `--timeout SEC` | 单请求超时（默认 60；图片 H3 子命令 600 / v1 120；视频 60；音乐 300） |
| `--retries N` | 重试次数（默认 `None`→ 各适配器语义：图片 0 / 视频生成 0（轮询下载恢复 2）/ 音乐 0） |
| `--region {auto,cn,global}` | 区域（默认 auto） |
| `--base-url URL` | 覆盖基址（最高优先级） |
| `--api-key KEY` | 显式 key（最高优先级；不进日志） |
| `--params-file PATH` | JSON 参数文件，深合并进请求体（覆盖同名 flag） |
| `--extra-json JSON` | 内联 JSON，深合并进请求体（逃生口，覆盖同名 flag） |
| `--verbose/-v` / `--log-file PATH` | 详细日志到 stderr / JSONL 日志落盘（追加，递归遮蔽） |
| `--overwrite` | 允许覆盖同名产物（默认不覆盖，`unique_path` 递增 `-1/-2`） |
| `--poll-interval SEC` | 轮询间隔（视频默认 10，下限 2） |
| `--deadline SEC` | 代码级时间墙（默认 900，音乐 600） |
| `--print-endpoint` | 只打印 `METHOD path` + 完整 URL，不发送 |

- 适配器附加通用面包：`--out-prefix PREFIX`（三适配器都有）；音乐独有 `--no-warn`（关闭停服风险提示）。
- **三态输出**（`mmx_core.emit_result`）：
  - `--json` → 单行 JSON（递归遮蔽 key）；轮询进度行在 stderr（不污染 stdout）；
  - `--quiet` → 逐行打印产物路径（`_iter_paths` 取 `path/file/dest/output` 与 `paths/artifacts/files/outputs/products/downloads` 列）；
  - 默认 → 人类摘要（模型 / task_id / 产物 / 字节 / sha256 / 成本 / 说明）。
- **失败输出**：异常由 `run_main` 统一捕获 → **stderr** 打印 `[ERROR] …` + 尾行 `exit_code=… http=… api_code=… family=… request_id=…`；**stdout 为空**（`--json` 失败时不产出 JSON 到 stdout；rc≠0 即失败判据）。
- **退出码（7 值冻结）**：`0` 成功 ｜ `2` 参数/用法 ｜ `3` 认证/权限 ｜ `4` API 业务失败 ｜ `5` 网络/超时（含 deadline）｜ `6` 落盘/下载失败 ｜ `7` 配额/资源受限。`KeyboardInterrupt` → 130。

### 2.2 图片适配器 `mmx_image.py`（6 子命令）

| 子命令 | 端点 | 信封 | 关键专有 flag（除通用面外） |
|---|---|---|---|
| `generate` | `POST /v1/image_generation`（v1 文生图） | A | `--prompt/-p --style --style-style-type --style-style-weight --aspect-ratio --width --height --response-format {url,base64} --seed --n --prompt-optimizer/--no-… --aigc-watermark/--no-…` |
| `subject-ref` | `POST /v1/image_generation`（v1 图生图） | A | 同 `generate` + `--subject-reference --subject-reference-type --subject-reference-image-file` |
| `h3-generate` | `POST /v1/images/generations`（H3 文生图） | B | `--prompt --disable-prompt-enhanced --n --size --aspect-ratio --area {1K,2K,4K} --output-format {png,jpeg,jpg,webp} --response-format {url,b64_json} --stream --output-compression --aigc-watermark` |
| `h3-edit` | `POST /v1/images/edits`（JSON） | B | `--prompt --images --images-image-url --n --size --aspect-ratio --area --output-format --response-format --stream --output-compression --aigc-watermark` |
| `h3-edit-upload` | `POST /v1/images/edits`（multipart） | B | 同 `h3-edit` 但 `--image FILE`（多文件按顺序编号，multipart 上传，`_OpenedUploads` 管文件句柄） |
| `h3-context-ir` | `POST /v1/h3_image_context_ir`（Prompt 增强，**不产图**） | B | `--prompt --images --images-image-url --size --aspect-ratio --area` |

- 模型枚举：v1 `image-01 / image-01-live`；H3 `MiniMax-H3-Image / MiniMax-H3-Image-Highspeed`；ctxir 仅 `MiniMax-H3-Image`。
- 语义校验（`validate_semantics`）：`size` 与 `aspect_ratio/area` 互斥、面积 655360–20000000、比例 1:3–3:1、边长 1–300、宽高 8 倍数、v1 `n` 1–9 / H3 `n` 1–10、prompt 长度（v1 ≤1500，H3 ≤32000）、`response_format` 跨族枚举隔离、本地媒体→data URL（图片 ≤30MB，嗅探格式；`http(s)://` 与 `mm_file://` 直通）。
- 时间墙：`DEFAULT_DEADLINE_S=900`；`V1_TIMEOUT_S=120` / `H3_TIMEOUT_S=600`；`DEFAULT_RETRIES=0`（**图片域硬禁自动重试**——官方明示不支持幂等）；`MAX_MEDIA_BYTES=64MiB`；请求体 ≤64MiB。
- **部分成功**（H3）：任一图成功即 `ok=true` + `partial=true`，失败项在 `failures[]`（`{index, code, message}`），只有全部失败才整体失败（退出码 4）。
- 输出 `--json` 稳定契约（示例字段）：
  `ok, partial, capability="image", command, endpoint, model, family, http_status, api_code, request_id, cost{cny,basis}, elapsed_s, retries, files[{path,bytes,sha256,url}], failures[], raw_keys[]`。

### 2.3 视频适配器 `mmx_video.py`（6 子命令，覆盖 10 个 method+path）

| 子命令 | 端点 | 信封 | 关键专有 flag |
|---|---|---|---|
| `generate` | `POST /v1/video_generation`（v1 四场景：t2v / i2v / fl2v / s2v，由 flag 组合判定） | A | `--prompt --prompt-optimizer --fast-pretreatment --duration --resolution --callback-url --aigc-watermark --first-frame-image --last-frame-image --subject-reference --subject-type --subject-image --async` |
| `v2-generate` | `POST /v2/video_generation`；`--ctx-ir` → `POST /v2/h3_context_ir`；`--regenerate` → `POST /v2/video_regeneration` | B | `--content-json --content-type --prompt --role --first-frame --last-frame --ref-image --ref-video --ref-audio --base-video --resolution --duration --ratio --prompt-expansion-mode --generate-audio --callback-url --aigc-watermark --response-format {task,flat} --source-task-id --async --ctx-ir --regenerate` |
| `query` | `GET /v2/query/video_generation/{task_id}`（`--v1` → `GET /v1/query/video_generation` 取 `file_id`） | B（`--v1`=A） | `--task-id --v1` |
| `list` | `GET /v2/query/video_generation`（分页 + filter，近 7 天） | B | `--page-num --page-size --filter-status --filter-task-ids --filter-model --filter-task-type` |
| `download` | `content.url` 直下 / `--file-id` → `GET /v1/files/retrieve` → `download_url`（失败回落 `/v1/files/retrieve_content`） | B / A | `--task-id --file-id --url` |
| `delete` | `DELETE /v2/video_generation/{task_id}`（执行前本地状态预检） | B | `--task-id --skip-precheck` |

- 模型/参数约束（`validate_v1_semantics` / `validate_v2_semantics`，违反 rc=2）：
  - v2：`MiniMax-H3`(768P/2K) / `Highspeed`(480P/768P) / `Lite`(480P/768P，**不支持 ratio=adaptive**) / `Max`(480P/768P，**时长 5–15，不支持 4s**)；duration 4–15；ratio 7 值；`--ctx-ir`/`--regenerate` 互斥且 model 只能 `MiniMax-H3`；regenerate `resolution` 只能 `2K` 且两形态二选一（`--source-task-id` ⊕ `--base-video`）；字段裁剪规则 `_prune_unsupported`（该端点 schema 没有的字段→报错，不静默剔除）。
  - v1：四场景模型表（t2v/i2v/fl2v/s2v）；场景由 flag 组合判定；帧族与主体参考族互斥；模型×分辨率校验（部分只告警）。
- 异步轮询（`poll_task`）：`DEFAULT_POLL_INTERVAL_S=10`、下限 2、`MAX_POLLS=10000`、`DEFAULT_DEADLINE_S=900`；每轮打印进度行到 stderr（`--quiet` 抑制；`--json` 走 stderr）；到期 → 退出码 5 **并保留 `task_id`**（续查凭据）；**绝不报成功**。
- 幂等边界：生成 POST `idempotent=False` 且 `--retries` 默认 0；拿到 `task_id` 后绝不重提；轮询/下载/delete 为幂等（内部 `DEFAULT_IDEMPOTENT_RETRIES=2`）。
- `--async`：只提交返回 `ok=true` + `task_id` + `status`（通常 `queued`），不轮询；后续用 `query` / `download` 续。
- 落盘：默认 `out/video/`；`unique_path` 递增；`--overwrite` 才覆盖；v1 用 `file.bytes` 与本地字节数互校，不一致删文件 + rc=6；0 字节产物删文件 + rc=6。
- 输出 `--json` 稳定契约：
  `ok, capability="video", command, endpoint, model, family, task_id, status, http_status, api_code, cost{cny,basis}, elapsed_s, files[{path,bytes,sha256,url}], task{id,status,resolution,duration,ratio,created_at,updated_at}, usage{…}, error{exit_code,message,api_code,http_status}|null, raw_keys[]`；add-only：`mode, scenario, items, total, content_url, file_id, next_step, enhanced_prompt, action, precheck_skipped, warnings, request_params`。

### 2.4 音乐适配器 `mmx_music.py`（4 子命令，全部 Family A）

| 子命令 | 端点 | 用途 | 关键专有 flag |
|---|---|---|---|
| `generate` | `POST /v1/music_generation` | 音乐生成（`music-3.0/2.6/-free`） | `--prompt --lyrics --stream --output-format {url,hex} --sample-rate --bitrate --format --aigc-watermark --lyrics-optimizer --is-instrumental/--instrumental --no-warn` |
| `cover` | `POST /v1/music_generation` | 翻唱（`music-cover/-free`；一步 `--audio-url` / `--audio-base64`，两步 `--cover-feature-id`） | 同 `generate`（不含 optimizer/instrumental？实际 flag 表含但校验拒绝）+ `--audio-url --audio-base64 --cover-feature-id` |
| `preprocess` | `POST /v1/music_cover_preprocess` | 翻唱前处理 → `cover_feature_id`（免费，24h 有效） | `--model`（仅 `music-cover`）、`--audio-url --audio-base64` |
| `lyrics` | `POST /v1/lyrics_generation` | 歌词生成 / 编辑续写（`--mode write_full_song|edit`） | `--mode --prompt --lyrics --title` |

- 语义校验（`validate_semantics`，rc=2）：`audio_url` ⊕ `audio_base64` ⊕ `cover_feature_id` 三选一；`cover_feature_id` 出现时 `lyrics` 必填 [10,1000]；`is_instrumental` ⊕ 手写 `lyrics`；`lyrics_optimizer` ⊕ 手写 `lyrics`；`--stream` 仅支持 `--output-format hex`；cover 族拒绝 generate 专属字段；preprocess model 枚举仅 `music-cover`。
- 同步语义：无任务查询端点、不轮询、不自动重试；`data.status` `1`=合成中 / `2`=已完成，`status==1` 且无 audio → rc=4。
- 落盘两态：`output_format=hex` → `save_hex_audio`（16 进制→二进制，校验长度/字符合法，非法 rc=6）；`output_format=url` → 三级策略（递归找 http 链接→下载；找不到按 hex 兜底解析；仍失败 → 显式报「url 形态响应字段名不可判定」rc=4 并保留 `raw_response`）；`preprocess`/`lyrics` 落 `<prefix>.json`（`save_json_sidecar`，音频大串脱敏占位）。
- 停服风险：每次真实调用前 stderr 打一行停服提示（`--no-warn` 关闭）；实测本 key `music-3.0` → HTTP 410 / `api_code=2153`（永久不可用）。
- 输出 `--json` 稳定契约：
  `ok, capability="music", command, endpoint, model, family="A", http_status, api_code, cost, elapsed_s, files[{path,bytes,sha256,source}], data{status}, cover_feature_id, lyrics, trace_id, raw_keys[]（含 base_resp）`；add-only：`retries, warnings, extra_info, audio_source, title, error, raw_response`。
- 时间墙：`DEFAULT_DEADLINE_S=600`，`DEFAULT_TIMEOUT_S=300`，`DEFAULT_RETRIES=0`，`MAX_AUDIO_BYTES=256MiB`。

### 2.5 Python 函数面（可复用签名；公开符号见各模块 docstring）

**`mmx_core.py`（传输底座，公开符号冻结）**
```
EXIT_OK=0 EXIT_USAGE=2 EXIT_AUTH=3 EXIT_API=4 EXIT_NET=5 EXIT_IO=6 EXIT_QUOTA=7
DEFAULT_BASE_URL='https://api.minimaxi.com' CN_ALT_BASE_URL='https://api.minimax.cn'
GLOBAL_BASE_URL='https://api.minimax.io' ENV_API_KEY='MINIMAX_API_KEY'
mask_key(key) -> str
class MmxError(Exception): __init__(exit_code, message, *, http_status, api_code, family, request_id, payload, retryable); to_dict() -> dict
class Deadline(total_s): elapsed() / remaining() / expired() / check(what) / sleep(s)
resolve_api_key(explicit=None) -> str
resolve_base_url(region='auto', base_url=None) -> str
normalize_response(http_status, body, family='auto', path='') -> {ok, family, api_code, api_msg, request_id, payload}
atomic_write_bytes(path, data) -> {path,bytes,sha256}
atomic_write_text(path, text, encoding='utf-8') -> dict
unique_path(dir_, stem, ext) -> Path
file_sha256(path) -> str
save_base64_media(b64, dest) -> dict
save_hex_audio(hexstr, dest) -> dict
compute_cost(capability, model, **kw) -> {"cny": float|None, "basis": str} | None
class JsonlLogger(path=None): log(level, event, **fields)
class Client(api_key, base_url, *, timeout=60.0, retries=2, deadline=None, verbose=False, log_path=None, region='auto', base_url_explicit=False)
    .request(method, path, *, json_body=None, params=None, files=None, family='auto', idempotent=False, stream_to=None) -> dict
    .request_with_region_fallback(method, path, **kw) -> dict
    .download(url, dest, *, max_bytes=None, chunk=1<<20) -> dict
make_client(api_key=None, *, region='auto', base_url=None, timeout=60.0, retries=2, deadline=None, verbose=False, log_path=None) -> Client
emit_result(result, *, as_json, quiet, human_lines=None) -> None
run_main(fn) -> int
```

**`mmx_cli.py`（参数引擎，纯标准库）**
```
KINDS: str/int/float/bool/choice/json/csv/path 等
CONTENT_TYPES=("text","image_url","video_url","audio_url")
CONTENT_ROLES=("first_frame","last_frame","reference_image","reference_video","reference_audio","base_video")
FRAME_ROLES / REFERENCE_ROLES
@dataclass(frozen=True) class Field(body, flag, kind, choices=(), default=None, required=False, min=None, max=None,
                                    multiple_of=None, help="", group=None, allow_negate=False, env=None, aliases=(), metavar=None)
build_parser(prog, description, fields, *, epilog=None, add_common=True, subparsers=False) -> ArgumentParser
register_fields(parser, fields) / add_common_args(parser)
collect_body(args, fields) -> dict（嵌套请求体）
validate_fields(body, fields, *, mutex=(), requires=()) -> None | raise ValueError
deep_merge(base, patch) -> dict ; merge_params_file(body, path) ; merge_extra_json(body, text)
shape_content(items) -> list[dict] ; build_content_from_flags(*, prompt, first_frame, last_frame, ref_images, ref_videos, ref_audio, base_video, extra_items) -> list[dict]
render_dry_run(*, capability, endpoint, base_url, method='POST', body, cost, notes=()) -> str
emit_usage_error(msg) -> int(2) ; split_csv(text) -> list[str]
```

**三适配器关键内部函数（非公共契约，可借鉴结构）**
- `mmx_image`: `validate_semantics(command, body)` / `build_request(command, args)` / `estimate_cost(command, body)` / `resolve_out_targets(args)` / `target_path(base_dir, prefix, index, ext, *, overwrite, explicit=None)` / `extract_images(bodies)` / `load_stream_bodies(path)` / `_local_media_to_data_url(value, *, kind, label)` / `_dry_run_payload(...)` / `_dispatch()`。
- `mmx_video`: `validate_v1_semantics(body, scenario, fields)` / `validate_v2_semantics(body, mode, fields, args)` / `build_request(command, args)` / `poll_task(fetch, *, task_id, interval, deadline, sleep, on_tick)` / `_task_id_of/_status_of/_content_url/_usage_of/_error_of/_file_id_of` / `_v1_download` / `_handle_{generate,v2_generate,query,list,download,delete}` / `ENDPOINTS`（端点元数据 dict：method/path/family）/ `_dispatch()`。
- `mmx_music`: `validate_semantics(command, body)` / `resolve_audio_source(payload, fmt)` / `redact_payload(obj)` / `load_sse_frames(text)` / `stream_outcome(frames)` / `save_json_sidecar(args, data)` / `augment_service_hint(exc)` / `_handle(command, args)` / `_dispatch()`。

### 2.6 输出文件命名与落盘规则（统一表）

| 项 | 规则 |
|---|---|
| 默认 out-dir | `宣传模块/out/image/` ｜ `宣传模块/out/video/` ｜ `宣传模块/out/music/` |
| 命名 | `<prefix>.<ext>`；`prefix` = `--out-prefix` ＞ `<子命令>_<YYYYMMDD_HHMMSS>` |
| 多张/多件 | `<prefix>.<ext>`、`<prefix>-1.<ext>`、`<prefix>-2.<ext>`…（`unique_path`） |
| `--out PATH` | 第 1 件写 `<path>`（无扩展名按产物补齐）；第 2 件起同目录 `<stem>-1.<ext>` |
| 覆盖 | 默认**不覆盖**（存在即递增）；仅 `--overwrite` 覆盖 |
| 扩展名 | 图片：`--output-format` / 响应 `output_format` ＞ URL 后缀 ＞ 魔数嗅探 ＞ `.bin`；视频：URL 后缀 ＞ `.mp4`；音乐：`--format`/`audio_setting.format` ＞ `.mp3/.wav/.pcm`；JSON sidecar：`.json` |
| 原子性 | 临时文件 + `os.replace`；失败清半成品；url 下载失败删半成品；0 字节删文件报错 |
| 内容证据 | 每个产物回写 `path`（字符串）+ `bytes` + `sha256`（+ 源 `url` 或 `source`） |
| 完整性互校 | 视频 v1：官方 `file.bytes` ≠ 本地字节 → 删文件 rc=6 |

---

## 3 · 「完备的所有端口能力」是什么 —— API 端口/能力点清单与覆盖对照

> 注意：`mmxapi.md` 只是密钥文件，**不是** API 清单。API 事实源 = `docs/00_shared.md`（跨能力）+ `docs/00_{image,video,music}_spec.md`（逐能力端点/字段）+ `docs/_raw/*`（官方原文快照：OpenAPI JSON + guide/errorcode/models/pricing/ratelimits 等）。
> 「完备」在适配器层的定义 = **该能力规格表1 列出的全部 `method + path` 端点 + 表2 列出的全部请求字段行都有对应 CLI 承载，不裁字段、不静默缺失**（图片 73 字段行 / 视频 64 字段行 / 音乐 22 字段行；05 独立核对 C1 判「官方 117 条请求字段路径 vs 适配器：真实缺字段 0」）。

### 3.1 图片能力（5 端点 / 6 请求 schema / 73 字段行）

| # | method + path | 用途 | 信封 | 适配器覆盖 |
|---|---|---|---|---|
| 1 | `POST /v1/image_generation` | v1 文生图（`ImageGenerationReq`） | A | ✅ `generate` |
| 2 | `POST /v1/image_generation` | v1 图生图（同 schema + `subject_reference[]`） | A | ✅ `subject-ref` |
| 3 | `POST /v1/images/generations` | H3 文生图（`H3ImageGenerationReq`，可 `stream` SSE） | B | ✅ `h3-generate` |
| 4 | `POST /v1/images/edits` | H3 编辑 JSON（`images[]` 1–16，URL/`mm_file://`/data URI） | B | ✅ `h3-edit` |
| 5 | `POST /v1/images/edits` | H3 编辑 multipart（`image` 文件） | B | ✅ `h3-edit-upload` |
| 6 | `POST /v1/h3_image_context_ir` | Prompt 增强（不产图） | B | ✅ `h3-context-ir` |

### 3.2 视频能力（10 个 method+path / 64 字段行）

| # | method + path | 用途 | 信封 | 适配器覆盖 |
|---|---|---|---|---|
| 1 | `POST /v1/video_generation` | v1 文生 / 图生 / 首尾帧 / 主体参考（4 场景同 schema） | A | ✅ `generate`（`--async` 可只提交） |
| 2 | `POST /v2/video_generation` | v2 创建（`content[]` 多模态） | B | ✅ `v2-generate` |
| 3 | `POST /v2/h3_context_ir` | v2 提示词增强（不产视频） | B | ✅ `v2-generate --ctx-ir` |
| 4 | `POST /v2/video_regeneration` | v2 再生成（768P→2K，`oneOf` 两形态） | B | ✅ `v2-generate --regenerate` |
| 5 | `GET /v2/query/video_generation/{task_id}` | 查询单任务 | B | ✅ `query` |
| 6 | `GET /v2/query/video_generation` | 任务列表（分页 + filter） | B | ✅ `list` |
| 7 | `DELETE /v2/video_generation/{task_id}` | 取消 / 删除（本地预检） | B | ✅ `delete` |
| 8 | `GET /v1/query/video_generation` | v1 查询（返回 `file_id`；**schema 未取证**，按惯例实现） | A | ✅ `query --v1` |
| 9 | `GET /v1/files/retrieve` | `file_id` → `download_url` | A | ✅ `download --file-id` |
| 10 | `GET /v1/files/retrieve_content` | 二进制流直下（`download_url` 失败回落） | A | ✅ `download --file-id`（回落） |
| （非平台端点） | `content.url` 第三方直链 | 视频产物直下 | — | ✅ `download --url` / 自动下载 |

### 3.3 音乐能力（3 端点 / 4 用途 / 22 字段行）

| # | method + path | 用途 | 信封 | 适配器覆盖 |
|---|---|---|---|---|
| 1 | `POST /v1/music_generation` | 音乐生成（`music-3.0/2.6/-free`） | A | ✅ `generate` |
| 2 | `POST /v1/music_generation` | 翻唱（`music-cover/-free`，一步/两步） | A | ✅ `cover` |
| 3 | `POST /v1/music_cover_preprocess` | 翻唱前处理 → `cover_feature_id`（免费） | A | ✅ `preprocess` |
| 4 | `POST /v1/lyrics_generation` | 歌词生成 / 编辑续写（`mode` 二分） | A | ✅ `lyrics` |

### 3.4 共享文件管理端点（`docs/_raw/file_openapi.json` 存在，但**不属于**三份能力规格表1，适配器未做成子命令）

| method + path | 用途 | 覆盖状态 |
|---|---|---|
| `POST /v1/files/upload` | 上传素材（multipart，`purpose` + `file`，6 值枚举 purpose） | ❌ 无独立子命令（仅 `h3-edit-upload` 走 `/v1/images/edits` multipart；`mm_file://` 直通但无上传工具） |
| `GET /v1/files/list` | 文件列表（5 值 purpose 枚举） | ❌ 未覆盖 |
| `POST /v1/files/delete` | 删除文件（7 值 purpose 枚举） | ❌ 未覆盖 |
| `GET /v1/files/retrieve` / `retrieve_content` | 取文件 / 直下 | ✅（仅经视频 `download --file-id` 暴露） |

> 三处 `purpose` 枚举不一致（upload 6 / list 5 / delete 7）是官方现状，`00_shared.md §5.3` 明示不得统一成一个枚举。

### 3.5 「能力点」清单（除端点外的跨能力语义点）

| 能力点 | 语义 | 覆盖 |
|---|---|---|
| 两套响应信封 | Family A（`base_resp.status_code==0` 才成功）｜Family B（真实 HTTP 码 + `error.message` 尾 `(NNNN)`）；**不按路径判族**（H3 图片走 `/v1/*` 却属 B） | ✅ core `normalize_response` + 各端点元数据声明 |
| 7 类退出码 | 0/2/3/4/5/6/7（见 §2.1） | ✅ core `_classify` 单点 |
| 密钥四途径 + 掩码 | `--api-key` ＞ env `MINIMAX_API_KEY` ＞ `.mmx_key` ＞ `mmxapi.md`；掩码前 6 + … + 末 4 | ✅ |
| 区域策略 | `auto`（失败回退 `api.minimax.cn` 一次）/ `cn` / `global` / `--base-url` 最高 | ✅ |
| 错误码表 → 处置 | 认证 1004/2049/2057；参数 2013/2014/1026/1027/1042/1046/2022/2061/2069；配额 2056/2062/2067/1008/2053/2068；限流 1002/1039/2045/2046/2047/1041/1045；服务端 1000/1001/1024/1033/2064/2066；HTTP 400/401/402/408/429/5xx | ✅ 常量集合 + `_HINTS` 中文处置 |
| 限速口径 | 视频 v1 RPM20、v2 RPM300/inflight30；图片 IPM1000 / ctxir RPM200 / v1 RPM10·TPM60；音乐 RPM120 | 文档登记（实现靠串行 + 退避，不做并发提交） |
| 异步任务与终态 | v2 `queued/running/succeeded/failed/cancelled`；v1 `processing/success/failed`；7 天查询窗口 | ✅ `poll_task` |
| 产物获取两路 | A：`content.url` 限时直链（过期重新 query）；B：`file_id` → `retrieve` → `download_url`（9h 保守）/ `retrieve_content` | ✅ |
| 代码级时间墙 | `Deadline`（单调时钟）+ 最大轮询数 + `sleep` 截断 | ✅ |
| 幂等/重试边界 | 生成 POST 禁自动重试（拿到响应即不重提）；GET/下载/DELETE 幂等可重试 | ✅ `idempotent` 参数 |
| 原子落盘 + 唯一路径 | 临时文件 + `os.replace`、`unique_path`、`--overwrite` | ✅ |
| 成本预估 | 按量计费**等值**（非 M Plan 实扣），未知一律 `null` 禁编价 | ✅ `compute_cost` |
| 部分成功（图片） | `data[].error` 失败项进 `failures[]` + `partial: true` | ✅ |
| SSE 流式 | 图片 H3 `--stream`；音乐 `--stream`（仅 hex）；music `load_sse_frames` | ✅（图片流式落临时文件后解析） |
| 本地素材内联 | 本地图片/视频文件 → `data:…;base64,…`（魔数/扩展名嗅探、大小上限、请求体上限） | ✅ `_local_media_to_data_url` |
| 逃生口 | `--params-file` / `--extra-json`（深合并，覆盖同名 flag）；视频 `--content-json` | ✅ |
| 可观测 | `--verbose`、`--log-file`（JSONL，递归遮蔽）、进度行 stderr | ✅ |
| 降本/降险开关 | `--dry-run`（不联网不读 key）、`--print-endpoint`、成本门（文档纪律）、`--async` | ✅ |

### 3.6 未覆盖 / 不可判定（如实登记，来自 README §8 L1–L10 与 05 报告）

- **未覆盖端点**：`/v1/files/upload`、`/v1/files/list`、`/v1/files/delete`（共享文件管理，非三能力规格表1 范围）。
- **规格未取证**：视频 v1 查询端点 path/schema（适配器按惯例实现 `GET /v1/query/video_generation`）；v2 `content.url` 具体过期秒数；音乐 `output_format=url` 响应字段名（三级兜底 + 显式报错）；音乐 410 是否扣费。
- **可用性不可判定/未测**：`image-01/-live` 是否在 M Plan 内；Hailuo v1 是否含订阅；视频 H3 其余档位（768P/2K、Highspeed、Max）未测；M Plan 具体档位/额度数值；官方用量/余额查询端点。
- **已知实现缺口（05 报告）**：W-4 `--base-video` / `--role base_video` 在 create 端点未前置报错（应仅 `--regenerate` 可用）；P-1 not-exist 处置文案误导；P-2 README ②③ 是可花钱命令与 ① 紧邻；W-1/W-3 证据落盘缺口（后续已补 `image_success.json`/`video_success.json`/`music_410_2153.txt`）。

---

## 4 · 共享层机制（`mmx_core.py` + `mmx_cli.py` + 测试面）

### 4.1 鉴权与区域
- `resolve_api_key(explicit)`：`--api-key` ＞ `MINIMAX_API_KEY` ＞ `<工程根>/宣传模块/.mmx_key` ＞ `<工程根>/宣传模块/mmxapi.md`（解析 `key:`/`key=` 行；**同行无值时定向换行兜底**：向下取第一个非空非注释行，撞到下一个 `key:` 标记行即放弃；非 Markdown 文件退化为首个非空非注释行）。四途径全失败 → `MmxError(EXIT_USAGE)` 中文列四途径。
- `resolve_base_url(region, base_url)`：`base_url` ＞ env `MINIMAX_BASE_URL` ＞ region 默认（`auto/cn` → `api.minimaxi.com`；`global` → `api.minimax.io`）。
- `request_with_region_fallback`：仅当**未显式给 base_url** 且 `region=="auto"`、且收到 `EXIT_AUTH` 时，回退 `api.minimax.cn` **重试一次**；绝不自动切 global；成功后固化 base_url；两侧皆败则还原并拼接「已在 CN 备用域名复验一次，仍失败」。
- 掩码：`mask_key`（≥12 字符：前 6 + `…` + 末 4；6–11：前 2 + … + 末 2）；`_scrub_text` 正则兜底 `sk-…` 与 `Bearer …`；`_mask_obj` 递归遮蔽任何含 key/authorization/token/secret 语义的字段（深度 >10 截断）。

### 4.2 两套信封归一（`normalize_response`）
- 返回 `{ok, family, api_code, api_msg, request_id, payload}`。
- `family="auto"` 推断：body 含 `base_resp` → A；含 `error` / `type=="error"` 或 http ≥400 → B；2xx 无 base_resp 的业务对象 → B。
- A：`ok = (http==200 and base_resp.status_code==0)`；缺 `base_resp` → 失败（「A 族信封不可判成功」）；`api_code=base_resp.status_code`、`api_msg=status_msg`、`request_id=trace_id/request_id`。
- B：`ok = (200<=http<300 and "error" not in body)`；**部分成功例外**：2xx 且 `data[]` 非空且 `usage.generated_images>=1` → `ok=true`；`api_code` = `error.message` 尾 `(NNNN)` 提取（取不到回退 `error.code`）；`request_id` 取 body，缺失时从响应头（`x-request-id`/`request-id`/`x-trace-id`/`trace-id`/`x-amzn-requestid`）尽力补。

### 4.3 错误码 → 退出码（`_classify`，错误码优先于 HTTP 状态码）
- 码集合（core 常量）：`AUTH_CODES={1004,2049,2057}`、`RETRYABLE_THROTTLE_CODES={1002,1039,2045,2046,2047,1041,1045}`、`RETRYABLE_SERVER_CODES={1000,1001,1024,1033,2064,2066}`、`QUOTA_CODES={2056,2062,2067,1008,2053,2068}`、`USAGE_CODES={2013,2014,1026,1027,1042,1046,2022,2061,2069}`。
- 无平台码时按 HTTP：401/403→3；402→7；429→4(retryable)；500/502/503/504/529→4(retryable)；408→5(retryable)；400/404/405/409/413/422→2；其他 5xx→4(retryable)；其余→4。
- `MmxError` 消息 = `原因 | HTTP … | api_code=… | msg=… | request_id=… | 处置：<中文 hint>`；`to_dict()` 递归遮蔽。
- 关键口径：`invalid task_id` / 2013 → **2**（2026-12-09 人类裁决更正，原文写 4 已作废）；任务 `failed/cancelled` → 4。

### 4.4 传输 / 重试 / 幂等 / 时间墙（`Client`）
- 构造：`Client(api_key, base_url, *, timeout=60, retries=2, deadline=None, verbose, log_path, region='auto', base_url_explicit)`；`make_client(...)` 便捷工厂（内部解析 key/base_url 并建 `Deadline`）。
- `request(method, path, *, json_body, params, files, family, idempotent=False, stream_to=None)`：
  - 每次尝试前 `deadline.check`；`requests.Session.request`（multipart 走 `data=_form_fields(json_body)` + `files`）；
  - **无响应异常**（连接/读超时）：允许重试（请求可能未送达）；
  - 收到响应后：`normalize_response` → 成功返回原始 body（dict）；
  - 失败：仅当 `http_status ∈ {429,500,502,503,504}` 且 `idempotent=True` 才重试；**非幂等（生成 POST）收到响应即不重提**；
  - 重试退避：`BACKOFF_BASE_S=0.5`、`BACKOFF_CAP_S=30`、`BACKOFF_JITTER_RATIO=0.25`（指数 + 抖动），经 `deadline.sleep` 截断；
  - 网络失败耗尽 → `EXIT_NET`。
- `stream_to`：流式落盘（`_stream_to_file`，带 `max_bytes`、sha256 边写边算），错误响应按信封归一报错。
- `download(url, dest, *, max_bytes, chunk=1MiB)`：下载幂等可重试；不留半成品。
- `Deadline`：单调时钟；`check` 过期 → `MmxError(EXIT_NET)`；`sleep` 截断到剩余时间、耗尽即抛（禁止无界循环）。

### 4.5 落盘原语（core）
`atomic_write_bytes` / `atomic_write_text`（同目录临时文件 + `os.replace`；返回 `{path,bytes,sha256}`）；`unique_path(dir_, stem, ext)`（不覆盖递增 `-1/-2`）；`file_sha256`；`save_base64_media`（解码 → 嗅探扩展 → 原子改名）；`save_hex_audio`（奇偶/字符校验 → 二进制写）。

### 4.6 成本（`compute_cost`）
- 入参 `capability ∈ {image, video, music, lyrics}` + `model` + 能力专属 `kw`（image: `mode/area/n/tokens`；video: `resolution/duration/count`；music: `count`；lyrics: `count`）。
- 返回 `{"cny": float, "basis": str}` 或 `None`；**未知一律 `None`/`null`，禁编价**；`basis` 含单价、算式与出处（文档表号）。
- 已覆盖：图片 H3 标准/极速（各档 area）、编辑 1K、image-01 ¥0.025、ctxir token；视频 H3 四档多分辨率（¥/秒）、v1 Hailuo 组合（¥/条）；音乐 music-3.0/2.6/2.5(+)/2.0 及 -free（¥/首）、lyrics ¥0.05。
- 文档另立纪律：`area` 不传默认 4K（比 1K 贵 58%）；成本门（≤¥1 直跑 / ¥1–5 登记 / >¥20 请示）；M Plan 扣的是额度非现金；一次只跑一条。

### 4.7 日志与输出
- `JsonlLogger(path=None)`：单行 JSON `{ts, level, event, …}`，字段递归遮蔽；`path=None` 写 stderr（不污染 `--json`）；日志失败不影响主流程。
- `emit_result`：见 §2.1（json / quiet / human 三态，全部先遮蔽）。
- `run_main(fn)`：`MmxError` → 打印并返回 `exit_code`；`KeyboardInterrupt`→130；`SystemExit`→透传；`OSError`→6；其他异常→5（`MMX_VERBOSE` 控制栈）；返回 int 则作为退出码。

### 4.8 参数引擎（`mmx_cli.py`）——「字段即数据」
- `Field(body, flag, kind, choices, default, required, min, max, multiple_of, help, group, allow_negate, env, aliases, metavar)`：`body` 点号表达嵌套（`style.style_type`、`audio_setting.format`、`images[].image_url`），`flag` 可异名扁平化（`audio_setting.format` ↔ `--format`）。
- `build_parser` 自动生成 argparse（通用面先注册、同名 flag 不重复注册；`_SubcommandParser` 默认值 `SUPPRESS`）；`collect_body` 只把「出现过的字段」写入嵌套请求体；**7 类校验**（`validate_fields` + `_check_value`）：必填 / 枚举 / 范围（数值）/ 长度（字符串）/ 条数（数组）/ `multiple_of` / 互斥 `mutex` + 依赖 `requires`（外加字段路径冲突检查）；失败 → `ValueError` → 适配器转 `[参数错误]` rc=2。
- 逃生口：`merge_params_file` / `merge_extra_json` → `deep_merge`（覆盖同名 flag）；`BINDS` 三态布尔（`--stream/--no-stream`）；csv append。
- `shape_content` / `build_content_from_flags`：v2 有序 `content[]` 由扁平 flag 构造（帧族与 reference 族互斥在构造处拦）。
- `render_dry_run`：人类可读 dry-run 报告（能力 / 请求 / 服务地址 / 请求体 / 成本预估 / 备注）。
- **依赖约束**：纯标准库；不 import requests、不 import mmx_core（与 core 互不依赖）。

### 4.9 测试面
- **离线测试** `tests/test_offline.py`（唯一入口；自带 unittest runner，PASS/FAIL 计数 + 退出码；`-v` 明细）：
  - 硬约束：零网络（`_FakeSession` 假 HTTP；子进程只跑 `--dry-run`）、零真实密钥（`sk-cp-TEST…` 假值；密钥类用例在临时目录假工程根）、不改被测代码（发现缺陷只记 `KNOWN_ISSUES`）、每例 `timeout=60`、整轮 <120s。
  - 覆盖矩阵 A–H 共 30 例（文档自述）：A 密钥与区域（5）/ B 信封归一（4）/ C 错误码→退出码（2）/ D 重试与幂等（5）/ E 落盘与产物（4）/ F CLI 引擎（4）/ G 三适配器 CLI 面（5，含**字段全集回归**）/ H 安全（源码与 `--help` 不含真实 key）；代码另有 `TestWBaseVideoScope` / `TestXLocalMediaDataUrl` 两个扩展类（`def test_` 共 37 个，与 README 的「30 项」口径差 = 后续追加）。
  - 跑法：`python 宣传模块/tests/test_offline.py [-v]`；退出码 0/1。
- **core/cli 自带自检**：`python mmx_core.py` / `python mmx_cli.py` 各含 `_self_check()`（不联网、不读真实密钥）。
- **在线冒烟**：`out/evidence/run_evidence.py` + `docs/04_smoke_evidence.md`（8 条失败路径 + 成功三态 + 成本账 + 可用性结论）；**独立核对** `docs/05_independent_review.md`（C1 参数完整性/C2 离线/C3 真机/C4 失败路径/C6 文档；零网络器械自检；产物 sha256 与魔数核验；视频产物 ↔ 服务端原件 sha256 绑定）。

---

## 5 · 数据契约 / 产物形状

### 5.1 稳定契约（`--json`，add-only 扩展）
- 三适配器共享骨架字段：`ok`（进程级成功，且必须有实体产物）；`capability`（`image|video|music`）；`command`（子命令）；`endpoint`（`METHOD path`，`--ctx-ir`/`--regenerate` 反映真实端点）；`model`；`family`（`A|B`）；`http_status`；`api_code`（A 族 `base_resp.status_code`、B 族 `error.message` 尾码，取不到 `null`）；`cost {cny: float|null, basis: str}`；`elapsed_s`；`files[]`（`{path, bytes, sha256}` + 图片/视频有 `url`，音乐有 `source`）；`raw_keys[]`（响应顶层键，供发现未预期字段；音乐保留 `base_resp`，图片/视频已去）。
- 图片特有：`partial`、`failures[]`、`request_id`、`retries`。
- 视频特有：`task_id`（**超时/失败也保留**）、`status`、`task{}`、`usage{}`、`error{}|null` + add-only（`mode/scenario/items/total/content_url/file_id/next_step/enhanced_prompt/action/precheck_skipped/warnings`）。
- 音乐特有：`data{status}`、`cover_feature_id`、`lyrics`、`trace_id` + add-only（`retries/warnings/extra_info/audio_source/title/error/raw_response`）。
- 失败形态：**stdout 空**、stderr `[ERROR] …` + 尾行键值（`exit_code=http=api_code=family=request_id=`）；`--dry-run --json` 输出 `{ok:true, dry_run:true, capability, command, endpoint, url, model, family, request_body, multipart_files, cost, warnings?}`。

### 5.2 `--quiet` / 人类摘要
- `--quiet`：每行一个产物路径；视频无产物时打 `task_id`；音乐 `preprocess` 打 `cover_feature_id`、`lyrics` 打歌词 JSON 路径。
- 人类摘要：`[OK]/[FAIL]` + 模型/子命令/request_id/task_id/status + 产物列表 + 字节 + sha256 + 成本（按量等值）+ 说明。

### 5.3 文件与证据落盘形状
- 产物：`out/{image,video,music}/<prefix>.<ext>`；样本：`out/image/h3-generate_20261209_183142.jpg`（257,775 B，sha256 `5fad83…`）、`out/video/v2-generate_20261209_183233.mp4`（225,631 B，sha256 `57156f…`）。
- 日志：`--log-file` JSONL（`{ts, level, event, …}`，遮蔽）。
- **无独立 manifest 文件**：本模块的「可核验证据」= `--json`（含 `files[].path/bytes/sha256`）+ `--log-file` JSONL + `out/` 目录内的证据件；下游样例 `out/case_girl/{image.json, video.json, video_run.log, video_ffprobe.json, frame_*.png, preview_contact_sheet.*}` 与 `out/b0_sample/{raw/b0_s8.json（三段 --json 原文聚合）, logs/b0_run_summary.json, frames/*.sha256.txt, evidence/<case>/case_result.json, S*_adapter.json}` 是调用方自行组织的聚合/取证件（`b0_sample` 的 `S*_adapter.json` 与 `evidence/<case>/*` 来自 MDLT `test_entry_adapter` 外壳：`cmd.json/phases.jsonl/preflight.json/resources.json/time_wall.json/progress.txt/stdout.log/stderr.log/orphans.json/case_result.json`，**不是**适配器自身产物）。

### 5.4 `out/` 目录形态（样本）
```
out/                              # 5 项：b0_sample, case_girl, evidence, image, video
├─ image/                         # 1 张成功图
├─ video/                         # 1 条成功视频
├─ evidence/                      # 16 项：batch1.json/batch1b.json/batch2.json、c1…c8 *.raw.txt、run_evidence.py、
│                                 #        image_success.json、video_success.json、music_410_2153.txt
├─ case_girl/                     # 12 项：1 图 + 1 视频 + 4 抽帧 png + 2 contact sheet + image.json/video.json/video_ffprobe.json/video_run.log
└─ b0_sample/                     # 25 项顶 + 5 子目录：S1~S13 步骤件、scripts/(b0_driver.py, b0_driver_v2.py, b0_finalize.py,
                                  #        b0_frame_analyze.py, b0_frame_analyze_v2.py, b0_glyph_crops.py)、
                                  #        raw/(b0_s8*.json/.mp4/.txt/provenance)、frames/(8 png + sha256)、
                                  #        logs/(run_summary、frames_analysis*.json、glyph_crops、*stderr)、
                                  #        evidence/<13 个 case 目录>、adapter_evidence/
```

---

## 6 · 如何让「其他 agent 读 README 就能调度」—— README 的信息组织方式

`README.md` 的组织法（可直接借鉴的模板）：

1. **首屏一句话 + 读者声明**：一句话说清「把 API 压成一条命令 + 一组参数，调用一次落盘并给可核验证据」；明确两类读者（LLM agent：读 skill → 拼命令 → 解析 `--json`；人：照抄命令），并声明「不需要读源码、不需要碰 API 细节」。
2. **§1 30 秒上手（三条可复制命令）**：先给**零成本的 `--dry-run`**，再给真跑命令（带 ⚠️ 计费警告 + 价格），紧随「`--json` 是给 agent 用的（列出关键字段）」「退出码一行表」「必须显式 `--area 1K` 否则按 4K 计费」；并声明「本文所有 flag 均经 `--help`/`--dry-run` 实测」。
3. **§2 能力可用性快照（先看这张表再决定要不要花钱）**：4 行表（能力 / 状态 ✅⚠️❌ / 证据）+ 读表须知（「可用」= 真机成功 + 产物独立核验；「不可用」是外部停服非适配器缺陷；¥ 是按量等值非 M Plan 实扣）+ 证据源指针。
4. **§3 文件地图**：表格「路径 / 是什么 / 谁该读」，末尾一句话分工（`SKILL.md` 教该不该做；`docs/0X_*_adapter` 参数怎么填；`docs/00_*_spec` API 允许什么；`04_smoke_evidence` 实际发生了什么），并点明 agent 应先读的 `SKILL.md`。
5. **§4 密钥与区域**：密钥四途径优先级表 + 掩码规则 + 「不得写进代码/测试/docs/对话」；区域表（默认/备用/global/base-url）+ 一句口诀（看到 2049/1004 先查 `--region global`）。
6. **§5 成本与配额纪律**：计价口径表（最省配置 + 预估）+ 四条纪律（默认 4K 陷阱、成本门、M Plan 扣额度非现金、一次只跑一条）。
7. **§6 稳定性与安全设计**：7 条「工程卖点」（两套信封不静默成功 / 部分成功显式列出 / 生成 POST 禁自动重试 / 代码级时间墙保留 task_id 可续查续取 / 原子落盘 / 密钥掩码日志遮蔽 / 失败必带可行动理由）。
8. **§7 怎么测**：一行离线测试命令（零网络、零密钥）+ 覆盖点列表 + 「改完先跑它」。
9. **§8 已知限制 / 当前不可判定**：L1–L10 编号表（项 / 状态 / 影响），「如实登记，不得据推断填」。
10. **§9 待人类裁决项**：D1/D2 表（事项 / 现状 / 建议）——把需要人类决策的事情显式摊出。
11. **§10 验证记录（README 自证）**：每节命令/结论的验证方式与结果；末尾声明「README 只描述与指向，不复制规格正文：参数唯一真相源 = `docs/00_*_spec.md`，可用性唯一真相源 = `docs/04_smoke_evidence.md`」。
12. **可调度性要素**：单行 JSON + 固定退出码 + `--dry-run` 零成本预检 + `--quiet` 机器友好 + 产物 `sha256` 自证 + 能力快照表先行 + 文件地图给出「谁该读」。agent 的调用决策链 = 能力快照（能不能用）→ 决策表（选哪个子命令）→ `--dry-run`（验证请求体/成本）→ 真跑 `--json` → 用 `ok/files/exit_code` 判读。

---

## 7 · 换成「本机基座（本地模型）」要保留什么、改写什么 —— 对照表

> 目标形态：本仓内放三个适配器（生图 / 视频 / 音乐），对外保持「一条命令 + `--json` 契约 + 可核验产物」；对内把「HTTP 到 MiniMax 云平台」换成「本机 4070 12GB 本地模型」（视频 = MiniMaxH3、音乐 = MiniMax Music3、生图待调研）的进程/队列调用。

### 7.1 分层保留 vs 改写（架构面）

| 层 | 处理 | 说明 |
|---|---|---|
| CLI 表面（子命令名 / flag 语义 / 通用面 19 flags / `--dry-run` / `--quiet` / `--json`） | **保留** | 下游 agent 的调用习惯与脚本不变；flag 名尽量与云端版同形（`--prompt --duration --resolution --ratio --n --area --output-format --seed --overwrite --deadline --poll-interval --out-dir --out-prefix`） |
| 退出码体系 0/2/3/4/5/6/7 | **保留** | 语义改为本地映射（见 §7.3） |
| `--json` 稳定契约字段名 | **保留**（add-only 扩展） | `ok/capability/command/endpoint/model/cost/elapsed_s/files[]/failures[]/task_id/status/error/raw_keys`；`family/http_status/api_code` 可保留为 `family:"L"`/`null` 或改写为本地字段（见 §7.3） |
| 参数引擎 `mmx_cli.py`（Field 数据驱动 + 7 类校验 + 逃生口 + dry-run 渲染） | **保留** | 与传输无关，可直接复用；本机约束（VRAM/时长/分辨率）写进 `validate_semantics` |
| 传输底座 `mmx_core.py` | **改写** | 鉴权/区域/两套信封/重试 → 本地后端客户端（HTTP localhost 或直接进程/队列调用）；保留 `MmxError`、`Deadline`、原子落盘原语（`atomic_write_*`/`unique_path`/`sha256`）、`emit_result`、`run_main`、日志遮蔽 |
| 轮询 `poll_task` | **保留骨架，改数据源** | `fetch(task_id)` → 查本地队列/进程状态（或本地 HTTP `GET /jobs/{id}`） |
| 产物获取 `download`/`file_id` | **改写** | 本地产物直接落盘/从任务输出目录搬迁；仍做 sha256/字节数/0 字节检查 |
| 文档体系（README / 00_shared / 00_*_spec / 0X_adapter / smoke_evidence） | **保留结构，重写内容** | 参数真相源 = 本地基座规格；可用性快照 = 本机实测（VRAM/耗时/质量）；成本 = GPU 秒/显存峰值 |

### 7.2 字段级对照表（`task_id` 轮询 → 本地进程/队列）

| 云端字段 / 机制 | 本机基座对应 | 处理 |
|---|---|---|
| `base_url`（`api.minimaxi.com`）+ `--region` + CN 回退 | 本地基座地址（如 `http://127.0.0.1:<port>`）或直接进程调用；无区域概念 | 保留 `--base-url` 指向本地；`--region` 保留但仅 `local` 或有值即忽略/报错；删除区域回退 |
| `--api-key` / `MINIMAX_API_KEY` / `.mmx_key` / `mmxapi.md` | 无鉴权（本机）或本地 token（可选） | 保留 `--api-key` 位以兼容脚本，改为可空；不再需要 key 文件；输出掩码逻辑保留 |
| `family` A/B + `normalize_response` | 本地后端响应（如 `{ok, result}` 或 `{error:{code,message}}`） | 归一化保留为单点函数，输出 `family:"L"`（或保留 `"B"` 形式 + 注明）；成功判据 = 「任务成功 **且** 产物存在且非 0 字节且 sha256 可算」 |
| `http_status` | 本地 HTTP 状态码（若走 HTTP）或 `null`（进程直调） | 保留字段，可为 `null` |
| `api_code` | 本地错误码（OOM/VRAM不足/模型未加载/队列满/参数错/后端崩溃/超时） | 映射到同一退出码分类（见 §7.3）；保留字段名，值域改本地枚举 |
| `request_id` / `trace_id` | 本地 `job_id` / `run_id` | 保留字段名或 add-only `run_id`；`request_id` 可置 `null` |
| `task_id`（云异步任务 id） | 本地 `job_id`（队列条目 id / 进程 pid+启动时间 / 输出目录名） | **字段名保留 `task_id`**（下游兼容），语义 = 本地任务 id；`--async` 提交后返回该 id，`query`/`download`/`delete` 用它续查续取 |
| 任务状态枚举 `queued/running/succeeded/failed/cancelled`（v1 `processing/success/failed`） | 本地队列/进程状态投影：`queued`（排队）/`running`（GPU 占用中）/`succeeded`/`failed`（OOM、崩溃）/`cancelled`（用户 kill） | **保留同一枚举**（映射本地状态机）；进度可用 add-only `progress{pct, step, eta_s}` |
| `--poll-interval`（默认 10s） | 本机轮询间隔（建议默认 1–2s；下限 0.2–0.5s） | flag 名保留，默认值改小；仍由 `Deadline` 截断 |
| `--deadline`（900s） | 本机时间墙（按 4070 12GB 耗时标定；视频 4s 片段可能需数分钟） | flag 保留，默认值按本机实测标定；到期 rc=5 **保留 `task_id`/`job_id`** |
| `POST /v2/video_generation` / `POST /v1/images/generations` / `POST /v1/music_generation` | 本地任务提交（`submit`） | `endpoint` 字段保留为字符串（值为本地端点/子命令），供审计回溯 |
| `GET /v2/query/video_generation/{task_id}` | 本地任务查询（`status`） | `query` 子命令保留 |
| `GET /v2/query/video_generation`（list） | 本地任务台账查询（扫描 `jobs/` 目录或 sqlite） | `list` 子命令保留 |
| `DELETE /v2/video_generation/{task_id}` | 取消/终止本地进程 + 清理队列条目 | `delete` 子命令保留（本地预检仍可用） |
| `content.url`（限时直链） | 本地产物文件路径（后端已落盘） | `files[].path` 直接指向；`files[].url` 置 `null` 或 `file://`；不再有 URL 过期问题 |
| `file_id` + `/v1/files/retrieve` + `download_url` + `retrieve_content` | 本地任务输出路径 / 备份路径 | `download` 子命令保留（= 从任务输出复制/转码到 `--out`）；`--file-id` 语义改为 `--task-id`/job id 或保留别名 |
| `response_format`（`task`/`flat`、`url`/`b64_json`/`base64`） | 本机无此概念（产物一定落盘） | 保留 flag 以兼容，本地忽略或仅支持 `url` 形态（产物路径）；`b64_json` 可支持（返回 JSON 内嵌 base64） |
| `output_format`（png/jpeg/webp；mp3/wav/pcm）/ `audio_setting.{sample_rate,bitrate,format}` | 本地模型支持的输出格式/采样率 | 保留 flag；按本地模型实际能力裁剪 choices 并在帮助里注明「本机支持 …」 |
| `--stream`（SSE） | 本地无 SSE（或改为 stderr 进度行） | 保留 flag 但本地可报「不支持」或映射为进度输出；不要静默忽略 |
| `cost {cny, basis}`（按量计费等值） | **无现金计费** | `cost.cny` 置 `null`（禁止编价），`basis` 写明「本机推理：无 API 费用」；**add-only** 增加 `gpu_seconds`、`vram_peak_mb`、`device` 作为本地成本量 |
| `usage {total_seconds, input_seconds, output_seconds, …}` | 本机实测（推理秒数、帧数、显存） | 保留 `usage` 结构或 add-only；`total_seconds` 语义改为「GPU 推理秒」 |
| `raw_keys[]` | 本地后端原始响应键 | 保留（调试用） |
| 模型名（`MiniMax-H3-Lite` 等） | 本地模型 id（如 `MiniMax-H3` 本地权重 / 量化档 `q4_k_m` / `MiniMax-Music3` 本地权重 / 生图模型待定） | `--model` 保留 + choices 换本地；`model` 字段回显本地 id；建议加 `--quant`/`--device` 等本地专属 flag（add-only） |
| 档位校验（H3 各档分辨率/时长表） | 本地 VRAM 约束表（如 480P/768P、4–6s、批 1） | 保留 `validate_semantics` 层，把「云端档位表」换成「本机可跑表」；越界 rc=2 且提示本机上限 |
| `--extra-json` / `--params-file` | 保留 | 本地专属参数（采样器、步数、guidance、seed、量化）可走这里或新增 flag |
| 429/限速/退避 | 本地无，但有「队列满 / GPU 忙 / 显存不足」 | 队列满/显存不足 → 退出码 7（资源受限，不自动重试）；单任务串行（默认并发 1） |
| 生成 POST 禁自动重试 | 本机同样禁自动重提（本地也会重复占 GPU/覆盖产物） | 保留 `idempotent=False` 姿态 + `--async` 返回 job id 作为唯一凭据 |
| 密钥/区域/计费/限速 文档章节 | **重写**为本地资源纪律（VRAM 预算、显存峰值、并发 1、量化档、耗时基准、OOM 处置） | README 信息组织方式保留（§6 模板） |
| 离线测试（假 session、零网络） | **改写**为「假本地后端」（假 client / 假队列 / 假进程），仍保持零网络、零真实模型调用 | 保留 A–H 覆盖矩阵思路；新增「VRAM 不足」「任务崩溃」「0 字节产物」用例 |
| 在线冒烟（真机 + 独立核验 sha256/magic） | 保留：本机真跑一次 + 产物 sha256 + 抽帧/ffprobe + 独立核对 | 证据目录形态保留（`out/evidence`、`out/case_*`、`out/b0_sample` 模板） |
| 音乐停服风险提示（`--no-warn`） | **删除/替换**为本地音乐模型加载状态提示（如「首次运行需加载权重/显存占用 X GB」） | 本地基座解决停服问题；音乐 `output_format=url` 不可判定问题在本机消失（直接给文件路径） |
| 视频 `v1`（Hailuo）历史族 | 本机无 v1/v2 之分 | 建议只保留 `v2-generate` 语义单一族（或保留 `generate` 作别名并注明本机不支持 Hailuo）；`--ctx-ir`/`--regenerate` 视本地模型是否支持（不支持则显式 rc=2 说明） |
| 图片 `v1`（image-01）历史族 | 本机生图待调研 | 保留 `h3-generate` / `h3-edit` / `h3-edit-upload` / `h3-context-ir` 结构；`generate`/`subject-ref` 视生图模型能力决定（不支持则显式报错，不静默缺） |
| `mmxapi.md`（明文 key 文件） | **不需要** | 不复制该文件进本仓 |

### 7.3 本地错误 → 退出码映射建议

| 本地事件 | 退出码 | 说明 |
|---|---|---|
| 参数/枚举/VRAM 约束越界/模型名错 | 2 | 复用 `validate_semantics`，文案给本机上限 |
| 本地后端不可达/鉴权（若设 token） | 3 | 极少数场景复用 |
| 后端崩溃、任务 `failed`、产物缺失/0 字节（业务态） | 4 | 保留「任务 failed/cancelled → 4」 |
| 超时 / deadline / 进程被信号杀 | 5 | 保留 `task_id`/`job_id` 供续查 |
| 写盘失败、下载/复制失败、hex/编码非法 | 6 | 同现有语义 |
| VRAM 不足 / 显存 OOM / 队列已满 / 并发超限 | 7 | 对应云端「配额/资源受限」，不自动重试、提示人工处置 |
| 未预期异常 | 5 | 同 `run_main` 兜底 |

---

## 8 · 落地本仓的要点清单（建议保留的「形状」）

1. **三适配器 + 一共享 core + 一参数引擎** 的目录形态：`adapters/{core,cli,image,video,music}.py`（+ `docs/` 五类文档 + `tests/` + `out/` 证据目录）。
2. **CLI 表面完全保留**：子命令命名（图片 `generate/subject-ref/h3-generate/h3-edit/h3-edit-upload/h3-context-ir`；视频 `generate/v2-generate/query/list/download/delete`；音乐 `generate/cover/preprocess/lyrics`）与通用 19 flags；`--dry-run` 永远零成本、`--json` 单行、`--quiet` 路径行。
3. **契约字段完全保留**（`ok/capability/command/endpoint/model/family/http_status/api_code/cost/elapsed_s/files[{path,bytes,sha256}]/failures/task_id/status/task/usage/error/raw_keys/partial/retries`），`family` 可改 `"L"` 或保留 A/B 形态。
4. **退出码 7 值保留**（0/2/3/4/5/6/7），本地错误按 §7.3 映射。
5. **代码级 Deadline + 幂等边界 + 原子落盘 + sha256 + 不覆盖 + 键掩码 + 失败可行动理由** 全部保留（这些是「工程卖点」，与 provider 无关）。
6. **文档组织按 README 十节模板**（能让人/agent 只读 README 就调度：能力快照 → 决策表 → dry-run → 真跑 → `--json` 判读）。
7. **测试按离线 A–H 矩阵 + 在线冒烟 + 独立核对**三件套；离线测试的「假 HTTP session」换「假本地后端」。
8. **待调研/未定项显式登记**：生图模型选型（4070 12GB）、本地视频/音乐模型的 VRAM/时长/分辨率上限、量化档、并发（建议 1）、质量基准；`--ctx-ir`/`--regenerate`/`v1` 族/`subject-ref` 是否保留由本地模型能力决定。
9. **注意两个已知坑（从云端版继承）**：
   - 「参数不完整则静默剔除」是错姿态（视频版显式报错并说明「静默剔除会让你为没生效的参数付费」）——本机同理，端点/模型不支持的字段应报错；
   - `--role base_video` 只在 regenerate 端点合法（云端版此处放行是已知 W-4 缺口），本机实现应前置拦截。
10. **`mmxapi.md` 不要带**：云版 `mmxapi.md` 是明文 key 载体（README §9 D1 列为待裁决项）；本机无 key，不建立此类文件。

---

## 9 · 本笔记的边界与未读项

- 已读：`README.md`、`mmxapi.md`（仅确认其为 key 载体，未复制 key）、`adapters/*.py`（AST 全量轮廓 + 关键函数源码 + argparse 子命令/flag 内省）、`docs/00_shared.md`、`docs/00_{image,video,music}_spec.md`、`docs/01/02/03_*_adapter.md`（选型/输出契约/退出码关键段）、`docs/04_smoke_evidence.md`、`docs/05_independent_review.md`（判据结论/警示/提示/未核验）、`docs/_probe_image_fields.md`、`tests/test_offline.py`（docstring + AST 类/函数清单）、`out/` 目录形态与代表样本（`case_girl/*.json`、`evidence/batch*.json`、`evidence/*.txt`、`b0_sample` 的 `S1_preflight_notes.md`/`S4_submit_adapter.json`/`S6_download_adapter.json`/`raw/b0_s8.json`/`logs/b0_run_summary.json`/`evidence/submit/case_result.json`、`scripts/` 头部）。
- 未读（不影响本笔记结论）：
  - `docs/01/02/03_*_adapter.md` 的参数全集表逐行（与 `00_*_spec.md` 表3 CLI 映射表同源，已读 spec 全集 + argparse 实际 flag 面）；
  - `docs/_raw/*` 26 份官方原文（已通过 `00_shared.md` / `00_*_spec.md` 的表与出处转引；`_raw` 为官方快照原件）；
  - `D:\eureka_agent\.opencode\skills\mmx-*-adapter\SKILL.md`（README 指路的 agent 入口；不属于 `宣传模块` 目录，任务限定不读 `D:\eureka_agent` 其它目录）；
  - `out/b0_sample/scripts/*.py` 全量源码（仅读头部 docstring 与职责说明）；`out/case_girl` 的二进制产物内容（仅文件名/大小）。
- 数字口径提醒：README §7 写「30 项离线测试」；`tests/test_offline.py` 代码中 `def test_` 共 37 个（A–H 30 例 + 后续追加的 `TestWBaseVideoScope` / `TestXLocalMediaDataUrl` 两组）——以代码为准、文档口径滞后。
- 三值状态：本笔记为**只读勘察产出**，不含任何闭合宣称；所列「未覆盖/不可判定/实现缺口」照抄自被勘对象文档（README L1–L10、D1–D2、05 报告 W-1..W-4/P-1..P-2），未做独立复测。
