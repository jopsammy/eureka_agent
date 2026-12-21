# spec.md — mmx（MiniMax）媒体生成适配器三件套

> 定形面（不变量 / 闭合判据 / 接口 / 红线）。基线少变；变更须留痕。
> 任务档：**L2**（Q1=否：多闭包；Q2=是：3 适配器并行 + 共享 core；Q3=是：外部付费/配额 API + 真实密钥）。

## 1. 目的

在 `宣传模块/` 下建立**图片 / 视频 / 音乐**三个适配器脚本，使 LLM（或人）通过「运行一个脚本 + 追加参数」即可调用 mmx（MiniMax）API 生成媒体；三个适配器**完整映射**对应 API 的全部可调参数（模型、参考、提示词、尺寸、时长、输出格式、水印等），并为每个适配器制作配套 skill，使后续 agent 无需读源码即可正确使用。

## 2. 事实基线（已取证，不可凭推断覆盖）

| # | 事实 | 证据 |
|---|---|---|
| F1 | `mmx` = MiniMax 开放平台；三种生成能力 = 视频 / 图片 / 音乐 | `platform.minimaxi.com/docs/llms.txt` |
| F2 | 密钥 = `sk-cp-…`（M Plan **订阅 Key**），区域 = **CN** | 探测：`api.minimaxi.com` 认证通过（返回 2013 invalid task_id）；`api.minimax.io` 返回 2049 invalid api key |
| F3 | 本机**无** `mmx-cli`；有 Python 3.13.5 + requests 2.32.5 | 环境探测 |
| F4 | 官方提供 OpenAPI 规格（图片/视频/音乐/文件管理），可作为参数全集真相源 | llms.txt「OpenAPI Specs」段 |
| F5 | 密钥既有落点 `宣传模块/mmxapi.md`（人类所有，逐行 `key:`） | 文件实际内容 |

## 3. 交付物（D 列表）

| ID | 交付物 | 落点 |
|---|---|---|
| D1 | 统一 API 规格基线（三能力全集 + 共享约定） | `宣传模块/docs/00_*.md` |
| D2 | 共享核心（鉴权/区域/重试/超时/错误映射/下载/日志/成本预估/输出目录） | `宣传模块/adapters/mmx_core.py` |
| D3 | 图片适配器 | `宣传模块/adapters/mmx_image.py` |
| D4 | 视频适配器 | `宣传模块/adapters/mmx_video.py` |
| D5 | 音乐适配器 | `宣传模块/adapters/mmx_music.py` |
| D6 | 各适配器说明文档（参数全集表 + 例） | `宣传模块/docs/01_image_adapter.md` / `02_video_adapter.md` / `03_music_adapter.md` |
| D7 | 配套 skill ×3（经 X2-acp-skill-creator 工艺） | `.opencode/skills/mmx-image-adapter/` / `mmx-video-adapter/` / `mmx-music-adapter/` |
| D8 | 冒烟与离线测试证据 | `宣传模块/tests/` + `宣传模块/docs/04_smoke_evidence.md` |
| D9 | 模块总说明与成本/安全须知 | `宣传模块/README.md` |

## 4. 不变量（任一破坏即不合规）

1. **参数完整性**：适配器必须覆盖对应 API 端点 OpenAPI 规格中的**全部请求字段**（含嵌套 `audio_setting` / content 数组角色），且每个字段有 CLI 映射；对未列名/未来新增字段提供 `--params-file` / `--extra-json` 透传逃生口。字段名以官方规格为准，不得自造。
2. **单一契约面**：三个适配器共享同一套通用参数语义（`--api-key/--region/--base-url/--out/--json/--quiet/--dry-run/--timeout/--retries`）与同一错误/退出码约定；三者的差异只在能力专属参数。
3. **密钥不落日志**：任何输出、日志、异常、`--json` 结果中都不得出现完整 key（最多前 6 位 + `…` + 末 4 位）。密钥解析顺序：`--api-key` > `MINIMAX_API_KEY` > `宣传模块/.mmx_key` > `宣传模块/mmxapi.md`（解析 `key:` 行）。
4. **不静默成功**：任何“成功”必须伴随可核验实体产物（落盘文件 + 字节数/哈希）或结构化响应；HTTP 200 但 `base_resp.status_code != 0` 一律判失败。
5. **代码级时间墙**：轮询/下载循环必须有 deadline + 最大迭代 + 可中断；禁止无界循环（AGENTS §4.16）。视频轮询默认总墙 ≤ 900s（可配）；测试脚本一律 ≤5min。
6. **幂等与重试边界**：生成类 POST 仅在**请求未送达/无响应**或 **429/5xx** 时重试；已受理（返回 task_id / trace_id）不得重复提交（避免重复扣费）。下载可重试。
7. **不写 `public/`、不改 rules 正本**：本任务不触碰契约区与规则正本。

## 5. 闭合判据（全部满足才可宣称闭合）

| # | 判据 | 判据形态 |
|---|---|---|
| C1 | 三适配器 + core 落盘，`--help` 可跑，全部字段映射表在文档中可逐条对照 OpenAPI | 文件存在 + `--help` 输出 + 对照表 |
| C2 | 离线测试（无网络、假 key）全部通过：参数构造 / 校验 / 重试边界 / 错误映射 / 密钥遮蔽 / 输出落盘 | 测试输出 |
| C3 | **真机冒烟**（真实 key，省配额）：图片 ≥1 张落盘、视频 ≥1 条落盘（最省配置）、音乐 ≥1 条落盘 | 产物文件 + `--json` 记录 + 字节数 |
| C4 | 失败路径可观测：无效 key / 非法参数 / 任务失败 三类均有非 0 退出码 + 明确中文错误 + 不改写成功 | 冒烟记录 |
| C5 | 三 skill 存在且通过 X2-acp-skill-creator 自检（description 触发边界、Action Flow 可执行、指向真实脚本路径） | skill 文件 + 自检记录 |
| C6 | 文档（README + 三适配器说明 + API 基线 + 冒烟证据）齐备，人能照着跑 | 人工/独立审查抽样 |
| C7 | 独立核对（非同实现者）对 C1/C3/C4 复算通过 | 独立审查记录 |

## 6. 红线

- 不打印/落盘完整密钥；不把 key 写进代码、测试、docs、skill 正文。
- 不篡改 `宣传模块/mmxapi.md`（人类所有）。
- 不因「省事」裁掉参数（例如省略 `--aigc-watermark`/`--duration`/`--resolution`）；无法支持的参数必须显式标注原因（当前不可判定），不得静默缺失。
- 冒烟成本上限：图片 ≤1 次调用、音乐 ≤1 次、视频 ≤1 次（最省模型/最短时长）；超限须上报人类。
- 不使用 `mmx-cli` 作为实现依赖（本机无该 CLI；且 CLI 参数面窄于 HTTP API）。

## 7. 接口约定（三适配器统一）

```
python 宣传模块/adapters/mmx_image.py <sub> [opts]   # generate | edit | (context-ir 若 API 提供)
python 宣传模块/adapters/mmx_video.py <sub> [opts]   # generate | v2-generate | query | list | download | delete
python 宣传模块/adapters/mmx_music.py <sub> [opts]   # generate | cover | preprocess | lyrics(若 API 提供)
```

通用选项：`--prompt/-p` `--model/-m` `--out` `--out-dir` `--json` `--quiet/-q` `--dry-run` `--timeout` `--retries` `--region {auto,cn,global}` `--base-url` `--api-key` `--params-file` `--extra-json` `--verbose/-v` `--log-file`

退出码：`0` 成功｜`2` 参数错误｜`3` 认证/权限｜`4` API 业务失败｜`5` 网络/超时｜`6` 产物下载或落盘失败｜`7` 资源/配额受限。

## 8. 三值状态

当前状态：`已闭合`（旧表述引文：初始化：全部 `未闭合`；2026-12-19 人类指令对齐）。见 `tasks.md` 台账与 `note.md`。
