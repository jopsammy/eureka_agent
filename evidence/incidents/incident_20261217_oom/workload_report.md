# 2026-12-17 23:52 Cherry/Eureka dev-default renderer OOM 崩溃 — 视频工作负载内存只读调查报告

- 调查类型：只读调查（未修改实验仓 `D:\视频与音乐产出模块` 或 `D:\eureka_agent` 任何源码/数据；未启停/杀任何进程；仅新建本报告目录与文件）
- 报告落点：`D:\eureka_agent\test_reports\incident_20261217_oom\workload_report.md`
- 角色纪律：叶节点；已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）并读 `references/leaf.md`
- 分工说明：本任务所有输入均为本地只读文件/日志/Windows 事件，闭合为单一报告产物；直接调查、未派子节点（避免拆分会增加重复读取与共享口径传递成本）
- 本人 task_id：**当前不可判定**（本会话上下文中未出现 task 工具返回的 `task_id`；按 `rules-7-a` 由拉起方从 task 工具结果捕获并逐字回填）；子节点 task_id：无（未向下委派）

---

## 一、结论摘要（先给判定）

1. **直接根因（代码路径）**：ComfyUI v0.49.0 默认启用 DynamicVRAM，但 `ComfyUI-GGUF` 的 `GGUFModelPatcher.clone()` 通过临时改 `__class__` 把 aimdo 的 `ModelPatcherDynamic` 降级回 legacy `ModelPatcher`（`ComfyUI/custom_nodes/ComfyUI-GGUF/nodes.py:35,122-133`；`ComfyUI/main.py:322` 仅在进程启动时把 `CoreModelPatcher` 指到 `ModelPatcherDynamic`）。视频工作流经 `CLIPLoaderGGUF` 加载 **Qwen3VL-32B (11.77 GiB GGUF，50 层截断)** 文本编码器，随后走 legacy `ModelPatcher.load/partially_load` 路径，模型规模（估算 **~12.8 GiB**，含 `token_embd` 反量化后 1.45 GiB）大于 12 GB 显存，触发 OOM/回退；回退路径 `partially_load -> detach -> unpatch_model -> self.model.to(offload_device)`（`comfy/model_patcher.py:1306,1326,1183`）对 GGUF `GGMLTensor` 做 `.to()`（`ComfyUI-GGUF/ops.py:58`）时，叠加 `GGUFModelPatcher.pin_weight_to_device` 的 mmap 释放拷贝（`nodes.py:81-87`，源码显式 `# TODO: possible to OOM`），在系统 commit 接近耗尽时发生 access violation 硬崩溃。
2. **内存量级**：Windows Event 2004 实测 python 进程在两次崩溃时分别占 **18,308,771,840 B（~17.05 GiB，23:46:06，PID 23956）** 与 **17,986,146,304 B（~16.75 GiB，23:52:29，PID 16324）**；同期 `opencode.exe` 21720 占 2.41 GB、`opencode.exe` 7108 占 2.13 GB（本调查会话进程 `OPENCODE_PID=7108` 即在其中）。`Dequantizing token_embd.weight to prevent runtime OOM` 仅把该张量从 Q4_K 417.3 MiB 反量化为 FP16 1.45 GiB（净增 ~1.03 GiB），**不是 18 GB 的主因**，而是压垮 headroom 的边际项之一。
3. **系统性放大/后果**：本机物理内存 28.36 GB、崩溃时用户给出的 commit limit 38.32 GB / committed 38.08 GB；当前实测 commit limit 仅约 35.69 GiB，且 **D:\pagefile.sys 配置了 32768 MB 但 `Win32_PageFileUsage` 只显示 C:\pagefile.sys 8192 MB（D 页面文件当前未生效）**，commit 缓冲远小于 N2 报告时的预期。23:46:41 又并行启动了 `dev-100` 实例（含 23:47:33-47 prebuilt 构建与 23:47:47 Electron 启动）等重负载。系统级内存/提交内存耗尽（Event 2004）后，同一秒 ComfyUI python 硬崩溃，23:52:40 Electron renderer 以 `{"reason":"oom","exitCode":-536870904}` 崩溃（`app-error.2026-12-17.log:4873`）。
4. **Cherry renderer 评估**：blackbox ring 证据显示 renderer 在 23:39:34→23:40:04 出现一次约 +540 MiB 的瞬态放大（WS 512.5→1051.9 MiB，peak 最高 1167.8 MiB），与 23:39:22-31 查看 G-B4/N14 子会话并每 2 s 轮询 `GetHistory` 相关；但 23:49:34 起 WS 回落到 ~499 MiB，崩溃前 23:52:34 仅 **497.3 MiB WS / 462.2 MiB private**（peak 1167.8 MiB 为历史峰值）。**证据不足以认定存在独立的 renderer 内存泄漏/放大缺陷；本次 renderer OOM 更符合系统级 commit 耗尽的后果（标注：当前不可判定其独立贡献）**。
5. **护栏缺口**：`scripts/comfyui_ctl.py start` 无内存 preflight、无等旧进程内存回收、无 RAM/VRAM 预算、无并发锁；`jobs/.gpu.lock` 只串行化 adapter 作业（N14/N15/N16），不覆盖 ComfyUI server 启停/重启；N15 的 `_precheck_*.json` 是 **dry-run 参数预检**，其 `resource.avail_mb` 只是事后快照，不是闸门；`preflight_env.py` 的 `avail_mb >= 6144` 阈值远低于 video 实际需要且未被 `comfyui_ctl.py` 调用。因此 23:52:00 观察到 ~17-18 GB 空闲内存（`ram_free 18219782144` B ≈ 16.97 GiB）时没有任何代码阻止随后的 18 GB 进程启动。

---

## 二、事故时间线（2026-12-17 23:34 — 23:56）

> 标注说明：`[证]` = 本次直接读到的文件/日志/Windows 事件；`[时]` = 任务背景提供的启动/重启时刻（日志无时间戳，无法从文件内独立逐秒复核，但与状态文件/日志块数量一致）。

| 时间 | 事件 | 证据 |
|---|---|---|
| 23:34:33 | dev-default 上轮启动后运行中；ring 记录 RND WS=274.5 MB | `blackbox_ring/ring_1797521673959.json` [证] |
| 23:35:03–23:39:04 | RND WS 基线约 425–512 MB（23:35:03 为 500.3 MB） | ring 0.5 min 序列 [证] |
| 23:39:17 | N14 image generate 作业开始（mm_image_20261217_233917_39c3） | `jobs/.../job.json` [证] |
| 23:39:22 | 渲染层切到 G-B4 子会话（`session_1797521757376_6i9btz7a7`，kernel `ses_4m77drppdgiec7jclyb3lzdt`）：`[DBG-U6] ipc subscribe`；`F19 R4a: view delegation restore emitted`（children=1） | `app.2026-12-17.1.log:32038-32118` [证] |
| 23:39:25 / 27 / 29 | 每 2 s 对 G-B4 与 N14 叶子会话各调用一次 `GetHistory`（共 6 次/6 s，消息数均 2） | app log GetHistory 统计 [证] |
| 23:39:31 | 渲染层切回主会话 `session_1797491930006_22ecwt7mt`（kernel `ses_k2wqv4ykh6vmzbqhfwrs57py`），`F19 R4a ... children=8` | app log:32178-32191 [证] |
| 23:39:34 | RND WS=512.5 MB；下一采样 23:40:04 跃升至 1051.9 MB（+539.4 MB，peak 1109.1 MB） | ring 0.5 min 序列 [证] |
| 23:39:35 | N14 image generate 成功（18.216 s，产物 png 1,343,961 B） | job.json / N14 evidence [证] |
| 23:39:44 | N14 upscale 失败 rc=2 LOCAL_BAD_PARAM（HTTP 400 validation） | job.json / N14 evidence [证] |
| 23:40–23:49:04 | RND WS 持续约 1.0–1.14 GB（peak 稳定在 1167.8 MB），longTask 累计 16→50；treeNodesLoaded 136→138，editorOpenCount=1 | ring 序列 / ring_1797522514167.json [证] |
| 23:44:11 `[时]` | G-B4 启动 ComfyUI `--profile video`（video 日志第 3 个就绪启动块 lines 130-196；`Using sage attention`；`Enabled pinned memory 11342.0`） | `comfyui_video.log:130-196`；启动时刻 [时] |
| 23:45:26 | N15 precheck dry-run 产物写出（`_precheck_generate.json` / `_precheck_upscale.json`，无 RAM 闸门） | 文件 mtime [证] |
| 23:45:40 | N15 真跑 1：`mm_video_20261217_234540_b47d`（balanced，864x480，length=124，8 steps，seed 42）开始；`jobs/.gpu.lock` 由该 job 持有 | `jobs/mm_video_20261217_234540_b47d/job.json`、N15 evidence [证] |
| 23:45:41 左右 | ComfyUI `got prompt`：载入 audio VAE(fp32 0.56 GiB 文件)、video VAE(int8 2.62 GiB 文件)；TE GGUF qtypes `F32(201), Q4_K(90), Q5_K(43), Q3_K(216), Q6_K(2), F16(351)`；`Dequantizing token_embd.weight to prevent runtime OOM.`；`Model storage policy: fast_disk=False`；`CLIP/text encoder model load device: cuda:0, offload device: cpu, current: cpu, dtype: torch.float16`；`Requested to load MiniMaxH3TEModel_` | `comfyui_video.log:197-207` [证] |
| 23:46:06 | **Event 2004**：python.exe (23956) 占 18,308,771,840 B；opencode.exe (21720) 2,410,672,128 B；opencode.exe (7108) 2,122,186,752 B；同秒日志 `Windows fatal exception: access violation`，栈顶 `ComfyUI-GGUF/ops.py:58 in to` → `_tensor.py __torch_function__` → `model_patcher.py:1183 unpatch_model` → `model_patcher.py:1326 detach` → `model_patcher.py:1306 partially_load` → `model_management.py:847 model_use_more_vram` → `sd.py:482 load_model` → `nodes_minimax_h3.py:174 execute` | System Event 2004；`comfyui_video.log:207-248` [证] |
| 23:46:21 | Application Error：python.exe，faulting module `c10.dll`，exception 0xc0000005 | Application Event 1000 [证] |
| 23:46:41 | N15 job1 以 rc=3 LOCAL_BACKEND_UNREACHABLE 结束（wall 60.7 s；/history 轮询连接被拒） | job.json / N15 evidence [证] |
| 23:46:41 | 同时段启动 `dev-100` 实例（23:47:02 baselines 自清理、23:47:12 桥守护、23:47:33-47 prebuilt 构建 14.1 s、23:47:47 Electron app 启动）；强化内存竞争 | `test_reports/start_dev_dev-100.log` [证]；启动来源 [时] |
| 23:48:34 | RND WS=1016.9 MB（peak 1167.8 MB）；ring 中 G-B4 与 N14 仍为活跃/已成功，N15 新会话 `ses_q32nmfigzpus673uojvaqt2b` 运行中 | ring_1797522514167.json [证] |
| 23:48:52 / 23:49:02 | app log `stream chunk dropped: no subscriber`（N15 会话 / G-B4 会话） | app log:36674 附近 [证] |
| 23:49:04→23:49:34 | RND WS 从 1043.2 MB 降到 510.9 MB（peak 仍 1167.8 MB；未重启 renderer，同一 uptime） | ring_1797522544185 / ring_1797522574205 [证] |
| 23:49:59 `[时]` | G-B4 启动 video profile #2（`comfyui_video.log:320-322 Starting server`；期间无 prompt） | video log 启动块 + [时] |
| 23:50:59 `[时]` | G-B4 再次启动 video profile #3（`comfyui_video.log:394-396 Starting server`） | video log 启动块 + [时] |
| 23:52:00 | N15 安全重试前 health 200；上下文给出 `ram_free 18219782144`（≈16.97 GiB），服务端 PID wrapper 10916 / python 16324；无内存 preflight 拦截 | N15 evidence `precondition_health_before_run`；ram_free 来自任务背景 [证/时] |
| 23:52:05 | `_precheck_safe.json` / `_precheck_safe_meta.json` 写出（tier=safe，但 template 仍引用同一 TE 与同一 Q4_K DiT） | 文件 [证]；N15 evidence [证] |
| 23:52:09 | N15 真跑 2（safe 回退）：`mm_video_20261217_235209_79bf` 开始 | job.json / N15 evidence [证] |
| 23:52:10 左右 | 再次 `got prompt`：VAE 加载两条 → TE qtypes（同 903 张量统计）→ `Dequantizing token_embd.weight...` → `fast_disk=False` → `Requested to load MiniMaxH3TEModel_` | `comfyui_video.log:397-407` [证] |
| 23:52:29 | **Event 2004**：python.exe (16324) 占 17,986,146,304 B；opencode.exe (21720) 2,412,957,696 B；opencode.exe (7108) 2,128,973,824 B；同秒 `Windows fatal exception: access violation`（同一栈，`comfyui_video.log:408-448`）；video 日志 mtime 23:52:29、大小 60,820 B | System Event 2004；comfyui_video.log [证] |
| 23:52:34 | 最后一份 ring（`ring_1797522754220.json`）：RND WS=509,268 KB（497.3 MiB）、private=473,340 KB（462.2 MiB）、peak=1,195,844 KB（1167.8 MiB） | ring_1797522754220.json [证] |
| 23:52:39-40 | `app.2026-12-17.1.log`：`Streaming client disconnected` / `Eureka invocation aborted by client`；`F20 R1-F1 cancelled-turn mapping persisted`；`Renderer process crashed with: {"reason":"oom","exitCode":-536870904}`（module WindowService, process main）；Crashpad reports 生成 23:52:39（1.6 MB）与 23:52:40（35.8 MB） | app.2026-12-17.1.log:37491-37494；app-error.2026-12-17.log:4873；Crashpad [证] |
| 23:52:44 | Application Error：python.exe，faulting module `VCRUNTIME140.dll`，exception 0xc0000005（PID 16324 对应 ComfyUI） | Application Event 1000 [证] |
| 23:52:59 | N15 安全重试以 rc=3 LOCAL_BACKEND_UNREACHABLE 结束（wall 50.1 s；server gone） | job.json / N15 evidence [证] |
| 23:53:25 | N15 evidence 落盘（verdict 未闭合；T-3 确认） | `out/evidence/N15_video_smoke.json` [证] |
| 23:53:52 `[时]` / 23:53:56 | G-B4 切 zimage profile 启动（`comfyui_state.json` pid 13080 profile=zimage started_at 23:53:56；`_ctl_last_spawn.json` 23:53:55；`comfyui_zimage.log` 最后一个启动块 lines 581-615） | state / spawn / zimage log [证]；启动时刻 [时] |
| 23:55:10–23:55:59 | N16 music balanced 在 zimage profile 成功（48.12 s；Music3 TE 8,758 MB Staged + DiT 2,385 MB；`Prompt executed in 48.12 seconds`）；说明非 GGUF 的 dynamic 路径可正常回收/加载 | `comfyui_zimage.log:618-841`、N16 evidence、job.json [证] |
| 23:56:33 | N16 evidence 落盘 | `out/evidence/N16_music_smoke.json` [证] |

补充故障前史（与重启循环相关）：
- `comfyui_video.log` 共 4 个 `Starting server` 块（lines 120, 194, 320, 394）：120 为更早的 N3 video profile 验证；194/320/394 对应 23:44:11、23:49:59、23:50:59 三次启动（与任务背景 `[时]` 吻合）。
- `comfyui_video.log` 只有两次 `got prompt`（197、397），两次均在 ~20 s 内崩溃于同一位置，说明不是档位参数差异，而是同一 TE 加载路径必现。
- 23:53:52 之后切到 zimage profile 的 Music3 成功，反证「机器完全无法跑 ComfyUI」不成立，问题集中在 video profile 的 H3 GGUF TE 加载路径。

---

## 三、视频工作负载内存行为与根因

### 3.1 模型/权重规模（只读解析证据）

| 文件 | 大小（文件/张量） | 关键事实 |
|---|---|---|
| `assets/models/text_encoders/MiniMax-H3-TextEncoder-Qwen3VL-32B-11.5G_vis.gguf` | 12,648,274,624 B（11.78 GiB 文件；GGUFReader 903 tensors 合计 **11.77 GiB**） | `general.architecture` = `qwen3vl`（raw bytes `113 119 101 110 51 118 108`）；qtypes：Q3_K×216 = 8.26 GiB、Q4_K×90 = 2.20 GiB、F16×351 = 1.11 GiB、Q5_K×43 = 0.19 GiB、Q6_K×2 = 0.01 GiB、F32×201 ≈ 2.1 MB；逻辑 fp16 等效约 **47.97 GiB**（量化前原模型体量） |
| └ `token_embd.weight` | Q4_K，raw data shape (151936, 2880) uint8，437,575,680 B（417.3 MiB），逻辑 shape [5120,151936]，n_elements 777,912,320 | `loader.py:482-493` 因 `arch=qwen3vl` 且 `shape[0] >= 64*1024` 触发 `Dequantizing token_embd.weight to prevent runtime OOM.`，反量化为 **torch.float16 → 1,555,824,640 B（1.45 GiB）**；净增 **+1.03 GiB** |
| `assets/models/unet/minimax_h3_fl2va_pruned-Q4_K.gguf`（DiT） | 11,420,663,904 B（10.64 GiB tensors；Q4_K×208 = 10.50 GiB） | **崩溃前未加载**：两次崩溃日志均无 DiT 的 `gguf qtypes` 或 `prepared for dynamic VRAM loading`（该日志仅来自 TE 加载的 903 张量统计 lines 203/403） |
| `assets/models/audio/minimax_h3_audio_vae_fp32.safetensors` | 605,254,808 B（0.56 GiB；F32×917） | 崩溃前已加载（`fast_disk=True`；`VAE load device: cuda:0, offload device: cpu, dtype: torch.float32`） |
| `assets/models/audio/minimax_h3_video_vae_int8_convrot.safetensors` | 2,811,065,184 B（2.62 GiB；F32×527/F16×35/I8×144/U8×144） | 崩溃前已加载（`fast_disk=True`；`VAE load device: cuda:0, offload device: cpu, dtype: torch.float16`；`Found quantization metadata version 1`） |
| `loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors` | 1,956,119,360 B（1.82 GiB；BF16×416/F32×208） | 崩溃前未加载（仅 DiT 分支需要） |

### 3.2 代码加载路径还原（核心）

1. **工作流**：`adapters/workflows/video/generate_balanced.json` / `generate_safe.json` 均使用：
   - node 2 `CLIPLoaderGGUF`：`clip_name=MiniMax-H3-TextEncoder-Qwen3VL-32B-11.5G_vis.gguf`，`type=minimax`；
   - node 1 `UnetLoaderGGUF`：`minimax_h3_fl2va_pruned-Q4_K.gguf`；
   - node 3/4 `VAELoader`：video VAE int8 + audio VAE fp32。
   `safe` 档仅在 precheck 中声明 `dit_quant=q3` / `easycache=false`，但模板**复引同一 Q4_K DiT 与同一 TE**（`_precheck_safe.json` 的 `missing_weights` 明确写出），因此 safe 重试与 balanced 完全同源。
2. **TE GGUF 加载**：`CLIPLoaderGGUF.load_data()` → `gguf_clip_loader()`（`ComfyUI-GGUF/loader.py:470-506`）：
   - 逐张量用 `torch.from_numpy(tensor.data)` 包成 `GGMLTensor`（mmap 视图，`loader.py:118-139`）；
   - `qwen3vl` 分支对 `token_embd.weight` 调用 `dequantize_tensor(..., dtype=torch.float16)`（`loader.py:492-493`）——产生 1.45 GiB 的普通 fp16 张量，直接增加常驻私有内存；
   - 反量化后 TE state_dict 估算 `model_size = 11.77 GiB - 0.417 GiB + 1.45 GiB ≈ 12.80 GiB`（`model_management.module_size` 对 `GGMLTensor` 取 raw `nbytes`，`model_management.py:646-652`；`GGMLTensor.shape` 覆盖为逻辑 shape 仅影响部分估算）。
3. **DynamicVRAM 被 GGUF clone 降级**：
   - 启动时 `main.py:295-324` 在 aimdo 可用时执行 `comfy.model_patcher.CoreModelPatcher = comfy.model_patcher.ModelPatcherDynamic`、`comfy.memory_management.aimdo_enabled = True`，日志 `DynamicVRAM support detected and enabled`（video 日志 line 98/172/298/372）。
   - `comfy/sd.py:283-284` 的 `CLIP` 构造本应使用 `CoreModelPatcher`（即 Dynamic）；
   - 但 `ComfyUI-GGUF/nodes.py:245` 随后执行 `clip.patcher = GGUFModelPatcher.clone(clip.patcher)`；
   - `GGUFModelPatcher.clone`（`nodes.py:122-133`）：
     ```python
     src_cls = self.__class__
     self.__class__ = GGUFModelPatcher
     n = super().clone(*args, **kwargs)   # ModelPatcher.clone → class_ = self.__class__ = GGUFModelPatcher
     n.__class__ = GGUFModelPatcher
     self.__class__ = src_cls
     ```
     `GGUFModelPatcher` 直接继承 legacy `ModelPatcher`（`nodes.py:35`），`is_dynamic()` 返回 False。于是 clone 出来的 TE patcher 是 **legacy `ModelPatcher`**，DynamicVRAM 的 vbar/hostbuf/磁盘回写体系对被 GGUF 包装的模型失效。
   - 对比：N16 Music3 TE（`minimax_music3_text_encoder_pruned_int8_convrot.safetensors`，非 GGUF）走 `ModelPatcherDynamic`，日志出现 `Model MiniMaxMusic3TEModel prepared for dynamic VRAM loading. 8758MB Staged.`（zimage 日志 line 625）并成功；H3 GGUF TE 日志始终没有 `prepared for dynamic VRAM loading`，直接卡在 `Requested to load MiniMaxH3TEModel_` 后崩溃。
4. **legacy `ModelPatcher` 加载与回退**：
   - `CLIP.load_model`（`sd.py:478-483`）→ `load_models_gpu`（`model_management.py:942-1042`）→ `LoadedModel.model_load`（`model_load` 设 `use_more_vram` 为 `lowvram_model_memory` 或 1e32，`model_management.py:811-819`）→ `model_use_more_vram` → `partially_load`；
   - `partially_load`（`model_patcher.py:1283-1309`）调用 legacy `load()`（`model_patcher.py:1009-1135`）：对 `comfy_cast_weights` 模块按 `module_mem`/`module_offload_mem` 分配预算；`module_offload_mem` 对量化张量还会估算 `weight.numel() * model_dtype.itemsize`（`model_patcher.py:988-997`），使得相对 12 GB 显存/预留 1 GB，大量模块被判定放不下；
   - 放不下的模块走 `offloaded` 分支，末尾 `pin_weight_to_device`（`model_patcher.py:1112-1116`）；`GGUFModelPatcher.pin_weight_to_device`（`nodes.py:81-87`）：
     ```python
     # TODO: possible to OOM, find better way to detach
     self.named_modules_to_munmap[op_key].to(self.load_device).to(self.offload_device)
     ```
     为了释放 mmap，把模块先搬到 GPU 再搬回 CPU，将原本 file-backed mmap 的量化权重物化为**私有 CPU 内存副本**，并产生 GPU 瞬时占用；
   - 任一异常（如显存不足/`to()` 失败）触发 `partially_load` 的 `except: self.detach()`（`model_patcher.py:1303-1307`）：
     - `detach()`（`model_patcher.py:1322-1329`）先 `model_patches_to(offload_device)`，再 `unpatch_model(offload_device, unpatch_weights=True)`；
     - `unpatch_model` 末尾 `if device_to is not None: self.model.to(device_to)`（`model_patcher.py:1182-1184`），对全部参数（含 `GGMLTensor`）执行 `.to(cpu)`；对已搬到 GPU 的模块需重新分配私有 CPU 内存，与 `pin_weight_to_device` 已物化的 CPU 副本、原始 mmap 页、`token_embd` fp16、VAE 与 PyTorch/CUDA 基线叠加；
   - 最终在 `GGMLTensor.to`（`ComfyUI-GGUF/ops.py:57-62`）内部 `super().to(*args, **kwargs)` 处触发 `Windows fatal exception: access violation`（stack：`ops.py:58 to` → `torch/_tensor.py:1540 __torch_function__` → `nn/module.py` `_apply/convert` → `model_patcher.py:1183 unpatch_model` → `1326 detach` → `1306 partially_load` → `model_management.py:847 model_use_more_vram`）。

### 3.3 内存测算表

> 说明：「实测」来自日志/Event/blackbox ring；「文件/张量」来自只读解析；「推算」是由代码路径与规模所得，无法从现有证据逐字节归因的部分标注为「当前不可判定」。

| 项 | 数值 | 类别 | 证据/说明 |
|---|---|---|---|
| 物理内存总量 | 28,357 MB（27.69 GiB） | 实测 | ComfyUI 日志 `total RAM 28357 MB`；`GlobalMemoryStatusEx` 27.69 GiB |
| GPU 显存 | 12,282 MB（RTX 4070） | 实测 | 日志 `Total VRAM 12282 MB`；`--reserve-vram 1` |
| 崩溃时 commit limit / committed | 38.32 GB / 38.08 GB | 背景提供 | 任务背景；当前实测 commit limit 35.69 GiB（见下） |
| 当前 commit 配置实测 | totalPageFile 35.69 GiB；`Win32_PageFileUsage` 仅 `C:\pagefile.sys 8192 MB`；`Win32_PageFileSetting` 有 `D:\pagefile.sys 32768–65536 MB` 但 **D 页面文件未生效** | 实测 | 2026-12-18 查询；N2 证据（18:04）曾显示 D 分配 32768 MB，说明 23:32 重启后 D 页面文件未随系统生效 |
| 系统 avail 参考 | 崩溃前 N15：`ram_free 18219782144` B ≈ 16.97 GiB；23:53:25 evidence avail_mb=19627（≈19.2 GB，事后快照） | 背景/实测 | 任务背景 + N15 evidence |
| TE GGUF 张量总量 | 11.77 GiB（903 tensors） | 文件/张量 | GGUFReader 只读解析 |
| `token_embd.weight` | Q4_K 417.3 MiB → fp16 1.45 GiB（+1.03 GiB） | 文件/张量 | `loader.py:492-493`；N15 日志 line 204/404 |
| TE state_dict/model_size（含反量化） | ≈ 12.80 GiB（13.74 GB） | 推算 | 11.77 − 0.417 + 1.45 |
| DiT GGUF（未加载即崩） | 10.64 GiB tensors / 11.42 GB 文件 | 文件/张量 | 两次崩溃日志均无其加载记录；若继续到 DiT，压力更大 |
| 已加载 VAEs | audio 0.56 GiB 文件（fp32）；video 2.62 GiB 文件（int8/convrot） | 文件 | 日志 lines 198-202 / 398-402；运行期摊还/量化形态另计 |
| ComfyUI 进程观测峰值 | **18,308,771,840 B（23:46:06，PID 23956）**；**17,986,146,304 B（23:52:29，PID 16324）** | 实测 | System Event 2004（Microsoft-Windows-Resource-Exhaustion-Detector） |
| `opencode.exe` ×2 | 2,412,957,696 B / 2,128,973,824 B（23:52:29） | 实测 | Event 2004；其中 `OPENCODE_PID=7108` 即 2.13 GB 进程（本调查会话进程） |
| Cherry renderer (RND) 崩溃前 | WS 509,268 KB（497.3 MiB）/ private 473,340 KB（462.2 MiB）；历史 peak 1,195,844 KB（1167.8 MiB） | 实测 | blackbox ring 23:52:34；peak 最高在 23:45–23:49 |
| 其他并发消费者 | dev-100 Electron/Node/prebuilt build、dev-default Electron、其他 Node/OS 等，具体数值未逐进程采集 | 当前不可判定 | `start_dev_dev-100.log`（23:46:41 起）；Event 只列前三名 |
| 18 GB 进程内部分项 | 12.8 GiB 模型规模 + 回退/物化 CPU 副本（`pin_weight_to_device` `.to(load).to(offload)` + `detach` `model.to(cpu)`）+ token_embd fp16 1.45 GiB + 已加载 VAE + Python/torch/CUDA/aimdo 基线（含 `Enabled pinned memory 11342.0` 上限） | 推算+部分不可判定 | 精确拆分缺采样点；但代码路径与观测峰值量级一致 |

### 3.4 根因链（三段论）

**第一段：什么代码/配置 →**
- 配置：video profile 的 H3 工作流用 `CLIPLoaderGGUF` 加载 32B 级 Qwen3VL-32B TE（11.77 GiB GGUF）；balanced 与 safe 复引同一 TE；`comfyui_ctl.py start --profile video` 只传 `--use-sage-attention`、`--reserve-vram 1`，无任何内存预算/保护。
- 代码：ComfyUI 0.49 默认 DynamicVRAM（`main.py:322`），但 `ComfyUI-GGUF` 的 `GGUFModelPatcher`（继承 legacy `ModelPatcher`）通过 `GGUFModelPatcher.clone()` 把动态 patcher 替换为 legacy patcher（`nodes.py:35,122-133,245`）；legacy `load/partially_load` 在 12 GB 显存下无法容纳 12.8 GiB TE，触发 offload→`pin_weight_to_device` 的 `.to(load).to(offload)` 物化拷贝（`nodes.py:81-87`，含作者 `# TODO: possible to OOM`），失败回退 `detach() -> unpatch_model -> self.model.to(cpu)`（`model_patcher.py:1306,1326,1183`）。
- 叠加项：`gguf_clip_loader` 把 `token_embd.weight` 反量化为 fp16（+1.03 GiB，`loader.py:492-493`）；已加载两份 VAE；系统 commit 缓冲因 `D:\pagefile.sys` 未生效而仅约 8 GB（总 commit ≈35.7 GiB 实测）远低于 N2 配置预期；同时存在两条 `opencode.exe`（2.41+2.13 GB）、renderer 0.5–1.17 GiB、23:46:41 新起的 `dev-100` Electron/prebuilt 构建等重负载。

**第二段：多少内存 →**
- TE 模型规模约 12.8 GiB（量化存储 11.77 GiB − token_embd Q4 0.417 GiB + fp16 1.45 GiB），超过 RTX 4070 12 GB 显存；
- legacy 加载/回退路径在 `pin_weight_to_device`（mmap→GPU→CPU 复制）与 `detach`/`model.to(cpu)`（大量参数再次物化/搬运）中累积 CPU 私有内存，叠加 token_embd fp16、VAE、PyTorch/CUDA/pinned 缓冲，使 ComfyUI python 实测 commit/占用达到 **18.31 GB / 17.99 GB**（已达 28.36 GB 物理 RAM 的 63–65%，且与同机其他进程合计超过约 38 GB commit limit）；
- 两次运行（balanced 与 safe）在 ~20 s 内重复达到 18 GB 级并同秒触发 Event 2004，证明可重复。

**第三段：系统/渲染器后果 →**
- Windows 在 23:46:06 与 23:52:29 记录 Event 2004（低虚拟内存/提交内存耗尽）；ComfyUI python 随即在 `GGMLTensor.to` 处发生 access violation 硬崩溃（23:46:21 `c10.dll` / 23:52:44 `VCRUNTIME140.dll`，0xc0000005），ComfyUI server 死亡；
- N15 两次均以 `LOCAL_BACKEND_UNREACHABLE`（rc=3）结束；G-B4 期间多次重启 video server 并最终切 zimage 跑通 N16（Music3 走动态 patcher 成功）；
- 23:52:40 同机 Cherry dev-default Electron renderer 以 `reason:"oom", exitCode:-536870904` 崩溃，正在飞的主会话（kernel `ses_k2wqv4ykh6vmzbqhfwrs57py` / Cherry `session_1797491930006_22ecwt7mt`）流中断；该 renderer 崩溃时自身内存仅 ~497 MiB WS，因此是系统级内存耗尽的**后果**而非 18 GB 进程的来源。

### 3.5 为什么 “Dequantizing token_embd.weight…” 会误导

- 该警告来自 `gguf_clip_loader` 对 `qwen3vl`（shape[0]≥64K）的 `token_embd.weight` 做一次性反量化到 fp16，目的是避免推理时每次前向动态反量化导致运行时 OOM（`loader.py:478-493` 注释：`TODO: dequantizing token embed here is janky but otherwise we OOM due to tensor being massive`）。
- 实测该张量 Q4_K 417.3 MiB → fp16 1.45 GiB，**净增仅 ~1.03 GiB**，相对 18 GB 总占用不是主因；真正放大来自 **GGUF patcher 被降级为 legacy 后的全量/部分加载、mmap 释放拷贝与回退 `model.to(cpu)`**。把该警告当作根因会误诊；把 TE 换成同一模型的另一量化档（仍 ~11-12 GiB）也不能解决 legacy 路径的 12 GB 显存/回退问题。
- 该崩溃是「代码路径缺陷（GGUF×DynamicVRAM 不兼容 + legacy 回退物化） × 模型配置（32B 级 TE 12.8 GiB > 12 GB 显存） × 系统 headroom 不足（D 页面文件未生效 + 并发重负载）」三者叠加；**不是纯粹的“模型必然大于机器”**（N16 Music3 9.2 GB TE 走 dynamic 成功即反例；DiT 尚未加载即崩），但在当前配置+headroom 下由 legacy 路径触发的 18 GB 占用**几乎必然超过承载**。

---

## 四、重试/重启循环与资源护栏核查

### 4.1 `scripts/comfyui_ctl.py` 现状

- **无内存 preflight**：`cmd_start` 仅检查 profile 合法、state 中 pid 存活、8188 `/system_stats` 是否已有未知服务、关键文件是否存在（`comfyui_ctl.py:254-277`）；随后 `wmi_spawn` 直接起进程（284）。没有读取可用物理内存 / commit / VRAM，也没有对 `--profile video` 与 `--profile zimage` 分档设阈值。
- **无等待旧进程内存释放**：`cmd_start` 在 state pid 死掉后立即允许启动（261-269），不检查 Windows 是否已完成内存回收；`cmd_stop` 只等待 `pid_alive` 变 false（371-374，上限 15 s），不等待系统 avail 回升。崩溃后旧进程已死，`start` 立刻可用，没有冷却窗口或崩溃签名记忆（`comfyui_state.json` 每次启动被整体覆盖，`_ctl_last_spawn.json` 只保留最后一次 spawn 命令行）。
- **无 RAM/VRAM 预算**：固定 argv 仅含 `--reserve-vram 1`、`--use-sage-attention`/`--use-pytorch-cross-attention`（`build_argv` 198-213）；不传 `--disable-pinned-memory`/`--disable-async-offload`/`--disable-dynamic-vram`，也不评估模型权重规模（video TE 12.8 GiB）与本机 12 GB VRAM / 28 GB RAM 的差距。
- **无并发锁**：ctl 不读写 `jobs/.gpu.lock`；server 是常驻进程，其启动/重启与 adapter 作业彻底解耦；同机另一套 dev 实例/Electron/prebuilt 构建也不受任何互斥约束。
- **日志无时间戳**：`comfyui_*.log` 由 `cmd /s /c "... >> log 2>&1"` 追加，没有时间戳，事故时刻只能靠文件 mtime/Event/job 状态/证据侧记录对齐；`start --wait 120` 只等 `/system_stats`，没有运行期内存看门狗。

### 4.2 `jobs/.gpu.lock` 的真实作用域

- `adapters/jobs.py:319-502` 实现 `GpuLock`（`jobs/.gpu.lock`，`O_CREAT|O_EXCL`，含 `{pid,task_id,ts}`，stale=120 s + pid 存活校验），由 `JobManager` 在 `run_job` 内获取/释放（`jobs.py:743-751,1045-1085`）。
- 它只 serialize **adapter job 命令**（N14 → N15 → N16 等），**不覆盖**：
  - ComfyUI server 的 start/stop/重启（G-B4 在 23:44/23:49/23:50/23:53 的多次 start 均不在锁内）；
  - precheck dry-run（零 GPU 但产生文件/对话）；
  - server 常驻期的模型加载（一次 job 期间加载 18 GB 是锁内，但锁不提供任何内存闸门）；
  - 其他 dev 实例/comfyui 外的重负载（dev-100 启动、prebuilt 构建、opencode、Electron renderer）。
- 事故窗口内 adapter 作业本身确实串行（N14 23:39:17-44 → N15 23:45:40-46:41 与 23:52:09-52:59 → N16 23:55:10-55:59），但**同机并发重负载仍存在**：dev-100 在 23:46:41 启动（紧接第一次崩溃后），23:47:33-47 做 electron-vite prebuilt 构建并 23:47:47 启动 Electron；两条 `opencode.exe`（2.41/2.13 GB）常驻；renderer 峰值 1.17 GiB；N15 自身 18 GB 进程与另一 `opencode`/renderer/dev 实例叠加即击穿 commit。

### 4.3 N15 preflight 为什么没有拦住 18 GB 启动

- `_precheck_generate.json` / `_precheck_safe.json` / `_precheck_safe_meta.json` 是 `adapters/video.py --dry-run` 的**参数/模板预检**：只验证 argv/27 键返回/请求体、`missing_weights`、模板与 preset，不检查也读不到内存（`video.py` 的 live 路径 `_run_live_workflow` 直接 `jobs.run_job` → `Client.submit_prompt`；`video.py:689-740` 无 RAM gate）。
- 23:52:00 的 `ram_free 18219782144` 是任务背景记录的当时空闲量（≈16.97 GiB），N15 evidence 的 `resource.avail_mb=19627` 是 23:53:25 事后快照；两者都只是观测/记录，不是门禁。
- 唯一带内存项的是 `scripts/preflight_env.py`：`MIN_AVAIL_MB = 6144`（且是建仓/环境前置脚本，`checks` 里 `avail_mb_ge_6144`），它**没有被 `comfyui_ctl.py start` 或 `adapters/video.py` 调用**；即便调用，6 GB 阈值也会放行 17–19 GB 空闲、但远不足以承受 18 GB 峰值 + 并发进程的场景。
- 结论：N15 能起 18 GB 进程不是 preflight 失效，而是**根本不存在可拦截它的 preflight**。

---

## 五、Cherry renderer 内存峰值评估

### 5.1 证据序列（blackbox ring `ring_*.json` 中 `processBus[member=RND].detail.memoryKB`）

| 时间 | workingSetSizeKB | peakWorkingSetSizeKB | privateBytesKB | 备注 |
|---|---|---|---|---|
| 23:34:33 | 274.5 MB | 352.5 MB | 210.0 MB | 启动/会话切换前 |
| 23:35:03 | 500.3 MB | 524.9 MB | 459.5 MB | 基线抬升（首屏/历史 hydrate） |
| 23:35:33–23:39:34 | 425–512 MB | 524.9 MB | 384–472 MB | 稳定基线；23:39:34=512.5 MB |
| 23:40:04 | **1051.9 MB** | 1109.1 MB | 1015.8 MB | 23:39:22-31 查看 G-B4/N14 + 2 s GetHistory 轮询后跃升 +539 MB |
| 23:41:04–23:48:34 | 1000–1138 MB | 1109→1167.8 MB | 962–1105 MB | 持续高位（peak 最高 1167.8 MB） |
| 23:49:04 | 1018.7 MB | 1167.8 MB | 983.1 MB | 仍高位 |
| 23:49:34 | **498.9 MB** | 1167.8 MB | 463.8 MB | 6 秒窗口内回落约 520 MB（renderer 未重启） |
| 23:50:04–23:52:34 | 488–508 MB | 1167.8 MB | 452–472 MB | 崩溃前 23:52:34 = **497.3 MiB WS / 462.2 MiB private** |

### 5.2 与 GetHistory / 会话切换的关联

- `app.2026-12-17.1.log` 统计：全文件 `GetHistory called` 共 1200 次；23:39 分钟 26 次（G-B4 12 + N14 12 + 主会话 2），23:40 52 次（G-B4 25 + N14 25 + 主 2），23:41 27 次，23:43 29 次（G-B4 27），23:44 59 次（G-B4 55），23:45 75 次（G-B4 45 + N15 30），23:46 26 次；23:39:25/27/29 对两个子会话各 1 次/2 s（即每 2 s 两路并行），23:39:31 切回主会话（`F19 R4a ... children=8`）。
- RND 的内存阶跃（512→1052 MB）正好发生在 23:39:34→23:40:04 采样之间，对应上述子会话查看/轮询窗口，之后直到 23:49:34 才回落；`rendererProbe` 同时显示 `treeNodesLoaded=136→138`、`editorOpenCount=1`、`longTaskCount` 从 16 升至 50（`longTaskMaxMs=751`），表明渲染层在加载集群树/历史/编辑器内容。
- 但 `ring` 也显示 23:49:34 后内存自行回落、`activeSessionId` 始终为主会话；**没有连续单调增长**，且 23:52:34 崩溃前 RND 仅 ~497 MiB，远低于其 1167.8 MiB 峰值（历史峰值也没有增长到 GB 级别以上）。

### 5.3 判定与最小建议

- **主判定**：renderer 崩溃（`reason:"oom"`）与系统级 commit 耗尽时间上紧邻（Event 2004 23:52:29 → renderer crash 23:52:40），且崩溃时 renderer 自身内存不高；因此 **renderer 是系统内存耗尽的受害者/后果，而非本次事故的根因**。
- **独立放大问题**：**存在可观测的瞬态放大**（查看子会话 + 2 s GetHistory 轮询期间 +~0.54–0.65 GB WS，持续约 9 分钟），但：
  - 未能证明是泄漏（能回落且未重启）；
  - 未能证明该放大对系统 commit 耗尽的独立贡献（未超过 ~1.2 GB，而主触发是 18 GB python）；
  - 结论标注：**当前不可判定是否为独立 Eureka/Cherry renderer 内存放大缺陷**（可确定的是“存在与子会话历史轮询相关的瞬态内存放大”）。
- **最小修复建议（仅报告）**：排查并合并重复的 `GetHistory` 定时轮询（同一 session 每 2 s 多路调用、视图隐藏/切回后是否取消订阅），对长历史做分页/虚拟化并释放不可见子会话的缓存消息/树状态；以 renderer 侧内存 trace 复测（记录 WS/private 在切换子会话与切回后是否回落）。风险：改轮询可能影响子会话实时刷新与状态及时性，需保留主会话推送并验证无回归。

---

## 六、精准、可落地的最小修复建议（只报告，不改码）

> 排序按「先止血/先防系统崩溃 → 再修根因 → 再做长期治理」。每条附证据、预期效果、风险。

| # | 建议 | 证据 | 预期效果 | 风险/注意 |
|---|---|---|---|---|
| **1** | **立即止血：暂停 `--profile video` 真跑，直到根因修复/替代 TE 就绪；同时在 `comfyui_ctl.py start --profile video` 增加内存 preflight（未达标返回 BLOCKED，不 spawn）**。建议阈值：`avail_phys ≥ 16 GiB` 且 `commit_headroom ≥ 24 GiB`（或按实测 18 GB python + opencode 等常驻预留），并检查 `SystemCommitLimit - SystemCommitted`；输出具体缺口数字。 | Event 2004 python 17.99/18.31 GB；同机 opencode 4.5 GB；N15 `ram_free` ≈16.97 GiB 仍启动；`comfyui_ctl.py:254-284` 无内存检查；当前 commitAvail ≈11.7 GiB | 直接阻止 18 GB 进程再次把系统/渲染器拖死；把“为什么不能跑”变成显式 `BLOCKED` | 28 GB 机器上可能频繁拒绝 video，这是预期保护；阈值需按实测校准；不解决根因 |
| **2** | **根因修复（优先）：消除 GGUF×DynamicVRAM 降级 / 避免 12.8 GiB TE 走 legacy 路径**：(a) 短期最省代码：H3 视频冒烟改用**非 GGUF 的 H3 TE**（如可获得的 int8/fp8/safetensors 等价权重）或更小/预量化 TE；若没有兼容权重，将 T-3 标为阻断，不跑该 workflow；(b) 中期修 `ComfyUI-GGUF`：让 `GGUFModelPatcher` 保留 `ModelPatcherDynamic`（不要用 class-swap clone 成 legacy），或为 GGUF 实现动态/磁盘回写；至少避免 `pin_weight_to_device` 的 `.to(load_device).to(offload_device)` mmap 释放拷贝（该处已有 `# TODO: possible to OOM`）。 | `main.py:322`（Core→Dynamic）；`ComfyUI-GGUF/nodes.py:35,81-87,122-133,245`；`model_patcher.py:1306,1326,1183`；`ops.py:58`；video 日志 4 个启动块仅 2 次 prompt 均同栈崩；N16 Music3 非 GGUF dynamic 成功（zimage log:625,841） | 从源头去掉 12 GB 显存全量/部分硬搬与回退到 CPU 的内存放大；TE 可像 Music3 一样分阶段 staging/offload，峰值预计从 18 GB 显著下降 | (a) 需下载/校验兼容 TE 权重并重跑 N15；可能有精度/许可证/下载成本；(b) 改 custom node 代码风险高，需对 DiT/TE/loRA 做回归与隔离活测；需上游兼容性验证 |
| **3** | **修复系统 commit 缓冲：确认 `D:\pagefile.sys` 在重启后真正生效（当前 `Win32_PageFileSetting` 配置 32768 MB 但 `Win32_PageFileUsage` 只有 C: 8192 MB，commit limit ≈35.69 GiB）**；排查为何 23:32 重启后 D 页面文件未创建（磁盘/权限/启动时序/被清理），并在 `preflight_env.py`/启动脚本中加入 `Get-CimInstance Win32_PageFileUsage` 实际分配校验（不只看 Setting）。 | 当前实测 `Win32_PageFileUsage` 仅 C 8 GB；N2 18:04 曾有 D 32768 MB；事故时 commit limit 38.32 GB 远低于 28.36 GB 物理 + 32 GB 页面的理论值 | 增加约 30 GB 级 commit 缓冲，降低瞬时 18 GB 峰值的系统性杀伤力（仍不应依赖它兜底） | D 盘空间（N15 时 90.9 GB 空闲）可容纳；页面文件在 D 盘 I/O 可能拖慢内存换页；需人类确认页面文件策略与盘符健康 |
| **4** | **给 ComfyUI server 生命周期加重护栏**：`comfyui_ctl start/stop` 与 `jobs/.gpu.lock` 统一（或在 server 启停外再取系统级 heavy-load 互斥锁）；`start` 前等待旧 pid 退出**且**系统可用 commit/物理内存回升到阈值；记录上次非正常退出（日志尾含 `fatal exception`/`access violation` 或 `stopped_at` 缺失）并在同 profile 无配置变更时拒绝立即重启；`stop` 增加内存回收等待。 | `comfyui_ctl.py:261-269,371-381`；G-B4 在 23:44/23:49/23:50/23:53 多次重启；`jobs/.gpu.lock` 只包 job；两次崩溃后 10 分钟内再次启动同配置 | 防止「崩溃→立刻重启→再次 OOM」循环；给系统留回收窗口；异常可审计 | 启动可能被延迟；崩溃记忆需人工/配置清除接口；并发互斥需避免误伤其他支线（跨支线协同纪律） |
| **5** | **重试/回退改成配置等价感知**：N15 的 balanced/safe 回退在 TE 与 DiT 模板相同（`_precheck_safe.json` 显示同 TE、复引 Q4_K DiT）时，不应自动二次真跑；适配器/组级应在提交前比对 `weights.te/dit` 与 `te_loader` 等字段，等价则 fail-fast 输出 T-3 阻断并保留首次证据。 | N15 两次崩溃栈逐帧相同；`missing_weights` 自述模板复引 Q4_K；`video.py:689-740` 无崩溃签名/circuit breaker | 省掉无效重试与第二次 18 GB 冲击，避免证据噪声 | 若后续 safe 真换权重，需确保比较字段能识别差异；简化重试需保留人类手工重试入口 |
| **6** | **收敛并发重负载/资源治理**：在启动 video profile 或任何单进程 >8 GB 的作业前，检查并提示/拒绝同机新起 dev 实例、electron-vite 构建等重负载；把 dev-100 这类启动与重计算错开（例如时间窗口/互斥锚点）；在资源充足前不并行跑 GPU 重活。 | 23:46:41 dev-100 启动、23:47:33-47 prebuilt 构建 + Electron 启动（`start_dev_dev-100.log`）；Event 2004 opencode 2.41+2.13 GB；RND 峰值 1.17 GiB | 减少 commit 竞争，降低系统级 OOM 与 renderer 连坐 | 影响并行开发进度；需要跨支线协调（`cross-branch-coordination`）；阈值需避免误锁正常开发 |
| **7** | **降低 TE/常驻占用（辅助/需实验验证）**：a) 评估 `--disable-pinned-memory`（及 `--disable-async-offload`）对 video profile 的 host pin 峰值影响（当前 `Enabled pinned memory 11342.0`，对应 `model_management.py:1703-1718` 的 40% RAM 上限与 pinned hostbuf 预算）；b) 长期用更小/更高压缩 TE 或预计算文本条件；c) 不要把 `--reserve-vram` 增大误当作 RAM 修复（它只调显存预留，无法解决 18 GB CPU 侧占用）。 | video 日志 line 91/165/291/365 `Enabled pinned memory 11342.0`；`model_management.py:1703-1718`、`comfy/pinned_memory.py`；`token_embd` +1.03 GiB | 可能削减 1–数 GB host pin/拷贝缓冲，为真正修复争取余量 | 关闭 pinned memory/async offload 会降低 offload/加载性能；对 legacy GGUF 路径可能只缓解不根治；需在隔离窗口实测 RSS/WS 与耗时，可能仍触发 OOM；`--reserve-vram` 单独无效 |
| **8** | **`opencode.exe` / 会话资源收敛**：在重负载 video 作业前限制并发 kernel 会话/worker 或安排错峰；保留关键会话但避免多条 2 GB 级 opencode 常驻。 | Event 2004：21720 2.41 GB + 7108 2.13 GB（后者即本调查会话）；前后还有多个 dev 实例 | 降低 4–5 GB 常驻竞争，增加 commit 余量 | 可能影响并行 agent 进度与人类正在使用的会话；需人类协调，不宜自动杀进程 |
| **9** | **Renderer 侧优化（低优先级）**：合并/去重 child session 的 `GetHistory` 2 s 定时轮询，视图不可见时取消订阅，虚拟化/分页长历史并释放不可见缓存。 | app log 1200 次 GetHistory（23:40 52 次/分钟，两子会话每 2 s 各 1 次）；RND WS 512→1052→回落 499 MB；ring `treeNodesLoaded 136→138`、`editorOpenCount=1` | 消除 ~0.5–0.65 GB 瞬态放大与不必要 IPC/CPU 开销 | 可能影响子会话实时刷新体验；需验证主会话推送/状态同步无回归；非本次崩溃主因，勿挤占 1–2 优先级 |

---

## 七、未闭合 / 当前不可判定项

1. **18 GB 进程内精确分项**：现有证据没有运行期逐时刻 RSS/私有字节采样（只有 Event 2004 的两个总量峰值与日志/代码路径），无法逐字节拆分 `model.to(cpu)` 回退副本 vs `pin_weight_to_device` 物化副本 vs VAE/Python/CUDA 基线；可判定的是总量实测与代码路径/量级一致。**当前不可判定精确分项。**
2. **access violation 的独立缺陷属性**：栈顶为 `GGUF ops.py:58 .to()`，紧邻同秒 Event 2004（commit 耗尽）；无法排除 `GGMLTensor.to` 本身在异常状态下另有内存安全缺陷。需在充足 headroom（隔离窗口、非只读任务）用最小复现（仅加载同一 TE，`--lowvram`/非 lowvram 对照、监控 RSS）判定是「纯 OOM 次生」还是「GGUF bug」；**当前不可判定**。调查纪律要求不得在此只读任务中启停/复现。
3. **D:\pagefile.sys 未生效的成因**：可确认当前 `Win32_PageFileUsage` 仅 C:\pagefile.sys 8192 MB，而 Setting 有 D: 32768–65536 MB；为何 23:32 重启后未创建（盘符就绪时序/页面文件被清理/策略变化）及事故时点（23:52）D 页面文件是否已部分生效，无法从现有只读证据确认。**当前不可判定成因**；需要查启动后 pagefile 事件或磁盘状态。
4. **dev-100 / 其他进程在事故时的精确内存数值**：Event 2004 只列前三进程；dev-100 Electron/Node 与 OS 等的具体 commit 数值未采集，`start_dev_dev-100.log` 仅证明其 23:46:41 启动并做 prebuilt 构建/Electron 启动。**当前不可判定精确贡献**。
5. **Cherry renderer 是否存在独立内存放大缺陷**：存在可观测瞬态放大（+~0.54–0.65 GB WS，23:39:34→23:49:34 可回落），但无法确认是缓存策略预期行为、轮询未取消还是一次性历史加载；且崩溃前 RND 仅 497 MiB WS，不能归因为 renderer 自身 OOM 触发。**当前不可判定（标注为与事件相关的瞬态放大，非主因证据）**。
6. **video 日志无时间戳**：`comfyui_video.log`/`comfyui_zimage.log` 无行时间戳；23:44:11/23:49:59/23:50:59 的启动时刻依赖任务背景 `[时]` 与启动块数量/文件 mtime/state/job 时间合并推断；日志块 194/320/394 与三次启动的对应关系合理但非逐秒独立证明。**部分时间戳当前不可判定**。
7. **本报告 task_id**：本会话未获得 task 工具返回的 `task_id` 明文（见文首），需由拉起方回填；无子节点 task_id。

---

## 八、证据源清单（可复核路径）

- 实验仓只读文件：`D:\视频与音乐产出模块\scripts\comfyui_ctl.py`、`adapters\video.py`、`adapters\jobs.py`、`scripts\preflight_env.py`、`adapters\workflows\video\generate_{safe,balanced,quality}.json`
- 运行产物：`engines\comfyui\logs\comfyui_video.log`（含 lines 130-448 启动/崩溃）、`comfyui_zimage.log`（lines 581-841 zimage 成功）、`comfyui_state.json`、`logs\_ctl_last_spawn.json`、`engines\comfyui\extra_model_paths.yaml`
- 证据/作业：`out\evidence\N14_image_smoke.json`、`N15_video_smoke.json`、`N16_music_smoke.json`、`out\smoke\video\_precheck_*.json`、`_run_generate*_raw.json`、`jobs\mm_{image,video,music}_*\job.json`、`engines\comfyui\logs\start_zimage_last.json`
- 模型/引擎源码：`assets\models\**`（只读尺寸/GGUFReader/safetensors 头）、`ComfyUI\main.py:280-326`、`custom_nodes\ComfyUI-GGUF\{loader,nodes,ops,dequant}.py`、`comfy\model_patcher.py:1009-1135,1157-1200,1283-1329,433-448,1778-1827,1935-2120,2229-2255`、`comfy\model_management.py:646-652,811-847,1224-1249,1703-1718`、`comfy\sd.py:251-316,478-483`、`comfy\sd1_clip.py`、`comfy\model_management.py`、`comfy\storage.py`
- 系统事件/应用日志：System Event 2004（23:46:06、23:52:29）、Application Event 1000（23:46:21 c10.dll、23:52:44 VCRUNTIME140.dll）、`C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-17.1.log`（23:39/23:49/23:52 片段）、`app-error.2026-12-17.log:4873`（renderer oom）、`Crashpad\reports\*.dmp`（23:52:39/40）
- Ring：`C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_*.json`（23:34:33–23:52:34 RND memoryKB、sessionRing/tree、rendererProbe）
- 实例/启动日志：`D:\eureka_agent\test_reports\start_dev_dev-100.log`（23:46:41 起）、`start_dev_latest.log`、`instances\dev-default\*`、`runtime_ports_dev-100.json`
- 系统内存/页面文件只读查询：`GlobalMemoryStatusEx`（2026-12-18：totalPhys 27.69 GiB / availPhys 14.32 GiB / totalPageFile 35.69 GiB / availPageFile 11.73 GiB）、`Win32_PageFileUsage`（仅 C:\pagefile.sys 8192 MB）、`Win32_PageFileSetting`（C 8192/8192；D 32768/65536）

---

## 九、Task ID 明文登记

- 本人（本次叶调查）：**task_id = 当前不可判定**（本会话上下文未出现 task 工具返回；按 `rules-7-a §二/§三/§四` 应由拉起方从 task 工具结果捕获完整 `ses_...` 并逐字写入 documents/tasks.md 等落点，不得以正文标签/自述替代）。
- 子节点：无（未派发；无子节点 task_id）。
- 备注：调查过程中读到的相关历史会话标识（仅证据引用，非本节点 ID）：主会话 kernel `ses_k2wqv4ykh6vmzbqhfwrs57py` / Cherry `session_1797491930006_22ecwt7mt`；G-B4 中层 `ses_4m77drppdgiec7jclyb3lzdt` / `session_1797521757376_6i9btz7a7`；N14 `ses_2kkt4uug24glg3utoyqgebj3`；N15 `ses_q32nmfigzpus673uojvaqt2b`。
