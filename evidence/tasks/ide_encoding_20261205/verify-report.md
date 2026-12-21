# IDE 面板文件编码鲁棒性 —— 独立验证报告

- 验证叶：独立验证叶（另一实现叶修复后核验；只读 + 自建临时对抗测试 + 跑测试；未改业务代码、未改 current-note、未提交 git、未重启 dev）
- 日期：2026-12-05
- 被核验变更档：`.trae/documents/20261205_模块0_IDE面板文件编码鲁棒性.md`
- 被核验实现：`cherry-studio-v1.9/src/main/services/idepanel/{textEncoding.ts,fileFingerprint.ts,idePanelIpc.ts,sessionBaseline.ts,ripgrepSearch.ts}`（+ 测试）
- 需求（人类原话）：IDE 看代码偶有文件（如根下 `启动Eureka座签活测.bat`）乱码；修复并「使 IDE 具鲁棒性，不会出现乱码」。
- 人类补充裁决：保存时保持原编码回写；搜索命中行显示一并覆盖；允许后续重启 dev 做 CDP 活测（本项不归本叶）。

> 四值：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（冻结，不压扁）。本报告不宣称全局闭合。

---

## 一、核验项表

| # | 核验项 | 结果 | 证据文件 | 说明 |
|---|--------|------|----------|------|
| 1 | 探测顺序 / 回退 / 有界性独立判断 | **PASS（主路径）/ FAIL（边界）** | `adversarial-out.txt`、`probe-chardet.txt` | 顺序（BOM→严格 UTF-8→chardet→单字节西文 GB18030 防护→FFFD 兜底）与需求总体一致；主症状（ASCII 充足 GBK）正确。但多字节 CJK 误报未防护、样本 64KB 边界可致乱码（见 §二）。 |
| 2a | 仓库真实 `.bat` 解码正确且非恒真 | **PASS** | `adversarial-out.txt` L6 | `readTextFileDecoded` 含「座签活测一键启动」、无 U+FFFD；同 Buffer `toString('utf-8')` 确含 U+FFFD（用例能红）。实测文件 7430B：gb18030 解出「座签活测一键启动」，utf-8 含 U+FFFD。 |
| 2b | 保存保留原编码（GB18030 / UTF-8 BOM / UTF-8 无 BOM / UTF-16LE BOM） | **PASS** | `adversarial-out.txt` L7-10, L11 | 四种形态均保留；handler 端到端 read→baseHash→save 后磁盘仍 GB18030 且 hash=`md5OfContent(新文本)`。 |
| 2c | 边界：空 / 仅 BOM / 纯 ASCII / 含 NUL 二进制 / CRLF / 超长行 | **PASS（明列项）/ FAIL（2 已知边界）** | `adversarial-out.txt` L12-17 | 空文件、仅 BOM、纯 ASCII、含 NUL 不崩、GB18030 CRLF 字节级回写一致、>64KB UTF-8 单行不截断——均 PASS。另两条「已知边界」（纯中文短 GBK、>64KB 前缀 ASCII）期望失败，已证实缺陷（见 §二）。 |
| 2d | 单字节西文误判防护（GBK 中文不得判 ISO-8859-1） | **PASS** | `adversarial-out.txt` L18 | chardet 报 ISO-8859-1 的 GBK 形态被单字节西文防护纠正为 GB18030。 |
| 2e | 真实 bundled rg `lines.bytes` 解码 + Node 降级 | **PASS** | `adversarial-out.txt` L19-21 | bundled rg 对 GBK 命中行确输出 `lines.bytes`（前置事实，直接跑 rg 证）；`searchWorkspace(rg)` 命中行 text 为正确中文（`rgLineToRawHit`→`resolveRawHits` 路径）；Node 降级读 GBK 中文正确。 |
| 2f | 指纹 hash 一致性 | **PASS** | `adversarial-out.txt` L11, L22 | `fingerprintFile.hash === md5OfContent(归一化文本)`；GB18030 与 UTF-8 同文本同 hash（编码无关）；save 后 baseHash 校验可过。 |
| 3 | 复跑既有套件（textEncoding / idePanelIpc / fileViewGuard / ripgrepSearch / sessionBaseline×6 / readFileBinary / idePanelContract） | **PASS** | `adapter-existing-suite-3/` | 经唯一入口适配器正式跑：**12 文件 / 174 tests 全 PASS**，child RSS max 395.82MB，avail 最低 11713MB（未破 6144 门）。PDF 二进制通道 `readFileBinary` 6/6 PASS（未破坏并发支线）。 |
| 4 | typecheck（tsgo `typecheck:node` ≤300s） | **PASS（本次改动）/ 仓库级 FAIL（无关前置错误）** | `typecheck-node-after-delete.txt` | 改动 5 文件 + `textEncoding.ts` **无新增类型错误**。全仓 node typecheck 仅 1 处错误：`src/main/services/blackbox/__tests__/export.test.ts(137,7)` schemaVersion `'1.9.0'`≠`'1.10.0'`，该文件 mtime 2026-12-04 20:40（他支线，先于本变更），与本编码修复无关。 |
| 5a | 未改 `public/**` | **PASS** | 见 §三 | `public/` 无 2026-12-05 修改（最近为 12-03/12-04 他支线：blackbox/governance）。 |
| 5b | 未新增外部依赖 | **PASS** | 见 §三 | `chardet` / `iconv-lite` 已在 package.json 且已被 `FileStorage.ts`、`utils/file.ts`、`utils/process.ts` 使用（先于本变更）。 |
| 5c | 未改 `IdePanelReadFileResult` 返回结构 | **PASS** | `modules/模块8_IDE协同面/src/types.ts:26-30` | 仍为 `{ content; stat{ mtimeMs,size }; hash }`；preload mtime 01:59（先于本变更），ReadFile handler 仍返回 content/stat/hash(+degraded)。 |
| 5d | **没有把 U+FFFD 静默写盘** | **FAIL** | `fffd-write-probe.txt` | 读取阶段一旦发生有损解码（产生 U+FFFD），`saveFile`（`idePanelIpc.ts:564-568`）无任何 lossy 保护，`encodeTextBuffer` 会把含 U+FFFD 的文本编码回写 → 磁盘持久化替换符、原字节永久丢失。探针以真实模块复刻 saveFile 顺序，需求断言「不得落盘 FFFD」实测失败。 |
| 5e | 无界循环 / 无界读取 | **PASS（有注记）** | `textEncoding.ts:195-204` | `resolveRawHits` 受 maxHits 约束、编码缓存按 path 有界；`readTextSample` 先整文件 `readFile` 再截 64KB（**整文件读入内存**），当前调用方受 2MB 文件上限/5s 总时约束，实际有界，但工具本身非「按需读 64KB」。见残余 R4。 |
| 6 | 独立判断「是否仍可能出现乱码」 | **是（限定边界）** | `probe-chardet.txt`、`fffd-write-probe.txt` | 主症状（7430B、ASCII 充足 GBK `.bat`）已修复；但存在可复现边界仍会乱码/丢数据（见 §二）。 |

---

## 二、独立发现的问题（含 file:line）

### F1（中）纯中文短 GBK 文件被误判 Big5 / Shift_JIS →「干净乱码」（无 U+FFFD，难察觉）

- 现象：`iconv.encode('第一行座签\r\n第二行活测\r\n','GB18030')` 经 `detectTextEncoding` 判为 **Big5**；`'座签活测一键启动'` 判为 **Shift_JIS**。Big5 对这批 GBK 字节「干净解码」为其它汉字，`isClean()`（仅查 U+FFFD）认为合法，于是显示为错字（乱码但不含替换符）。
- 定位：`textEncoding.ts:127-142`（`detectTextEncoding`）——单字节西文误报防护 `isSingleByteWestern()`（`:64-76`, `:131-133`）**只覆盖单字节西文**；多字节 CJK 误报（Big5/Shift_JIS/EUC）未被纠偏，直接采信 chardet。
- 证据：`probe-chardet.txt`（chardet 实测 Big5 / Shift_JIS）；`adversarial-out.txt` L15「[已知边界] 纯中文短 GBK」期望失败。
- 影响：无任何 ASCII 撑量的纯中文 GBK 文本（如纯中文 `.txt`/`.md`）仍显示错字；且保存时按 Big5 回写，原 GBK 字节被替换为错字的 Big5 编码（数据损坏）。

### F2（中低）采样固定前 64KB：前 64KB 纯 ASCII、中文在 64KB 之后 → 误判 UTF-8 → U+FFFD

- 现象：`>64KB` 文件若前 64KB 全 ASCII，`TextDecoder('utf-8',{fatal:true})` 对样本通过 → 判 UTF-8；全量解码时 64KB 后的 GBK 中文变 U+FFFD。
- 定位：`textEncoding.ts:120-125`（严格 UTF-8 只校验样本）+ `:189-190`（`readTextFileDecoded` 用前 64KB 探测）。样本上限 `TEXT_ENCODING_SAMPLE_BYTES=64*1024`（`:24`）。
- 证据：`adversarial-out.txt` L17「[已知边界] >64KB 前 64KB 纯 ASCII」期望失败。
- 影响：大体积、ASCII 前置的 GBK 文本仍乱码。

### F3（中，数据丢失）读取有损后保存把 U+FFFD 静默写盘

- 现象：F2（或其它有损解码场景）读取得到含 U+FFFD 的文本；用户不编辑直接保存时，`saveFile` 按探测编码把含 U+FFFD 的文本编码回写。GB18030 可编码 U+FFFD，UTF-8 亦编码为 `EF BF BD`，原字节永久丢失。
- 定位：`idePanelIpc.ts:564-568`（saveFile 读样本→`detectTextEncoding`→`encodeTextBuffer(content)`，**未检测内容/源是否有损**）；`encodeTextBuffer`（`textEncoding.ts:163-184`）的 roundtrip 只保证「新文本可编码可逆」，不感知源读取是否 lossy。
- 证据：`fffd-write-probe.txt`（需求断言「不得落盘 FFFD」实测失败，收到 `true`）。
- 影响：一旦发生误判/未知编码，保存即造成不可逆数据丢失；且此路径「静默」——无 U+FFFD 落盘拦截、无 warn。

> 说明：F1/F2/F3 均为「宽泛鲁棒性（不会乱码）」目标的真实缺口；**不否定**用户报告的具体 `.bat` 已修复（见 §一 2a）。三者互相关联：检测误判（F1/F2）→ 有损文本（F3 落盘）。

---

## 三、安全 / 边界审计细节

- `public/**`：`Get-ChildItem public -Recurse` 中 2026-12-05 无任何修改；最近改动 12-03（governance schema）/12-04（blackbox schema），属他支线。本变更未触 `public/`。
- 外部依赖：`package.json` 已有 `chardet@^2.1.0`(L290)、`iconv-lite@^0.6.3`(L346)；两库另被 `FileStorage.ts`、`utils/file.ts`、`utils/process.ts` 使用 → 非本次引入。
- 返回结构：`IdePanelReadFileResult = { content, stat:{mtimeMs,size}, hash }`（`modules/模块8_IDE协同面/src/types.ts:26-30`）未变；本变更仅改变 `content` 的解码语义（lossy→探测编码），结构不变。
- 并发支线隔离：`readFileBinary`（PDF）通道测试 6/6 PASS；未修改该通道代码。
- 静态隔离：`textEncoding.ts` 未 import `electron` / `@main/utils`（仅 `node:fs/promises`、`@logger`、`chardet`、`iconv-lite`、全局 `TextDecoder`）——与注释一致，未污染单测依赖图。

---

## 四、残余风险 / 登记

| # | 风险 | 来源 | 建议 |
|---|------|------|------|
| R1 | 纯中文短文件误判 Big5/Shift_JIS → 乱码（无 FFFD） | F1 | 对 chardet 多字节 CJK 标签加交叉校验（如候选编码 round-trip + 中文合理性/GB18030 优先策略，或 BOM/系统 ANSI 码页 936 优先） |
| R2 | >64KB 前缀纯 ASCII 文件误判 UTF-8 | F2 | 采样应含尾部/多点取样，或对全量做严格 UTF-8 校验（而非仅样本） |
| R3 | 读取有损后保存把 U+FFFD 写盘（数据丢失） | F3 | 读取侧标记 lossy（info 增 lossy 位）；saveFile 对 lossy 源拒绝静默覆盖或显式 warn/请示 |
| R4 | `readTextSample` 整文件读入再截 64KB | 5e | 改为 `open`+`read` 仅读 maxBytes（当前有 2MB/5s 边界，非紧急） |
| R5 | 存量基线 hash 对非 UTF-8 文件首 diff 一次性 modified（变更档已登记） | 变更档 | 知悉即可 |
| R6 | 真单字节西文（ISO-8859-1 等）可能被判 GB18030（变更档已登记） | 变更档 | 知悉即可 |
| R7 | 非 ASCII pattern 搜 GBK 内容「搜不到」（rg 不按 gb18030 解码搜索，仅命中行显示已修） | 变更档 | 本批范围外，已登记 |

---

## 五、独立判断：是否仍可能出现乱码

**会，但限定边界。** 分三档：

1. **用户报告的具体症状（`启动Eureka座签活测.bat`，7430B、GB18030、ASCII 充足）**：**已修复**——读取/显示正确，保存保原编码，搜索命中行正确中文。`PASS`。
2. **仍会乱码的边界**（可复现）：
   - 纯中文短 GBK 文件 → 判 Big5/Shift_JIS → 干净错字（F1）；
   - `>64KB` 且前 64KB 纯 ASCII、中文在后 → 判 UTF-8 → U+FFFD（F2）；
   - 真单字节西文 → 判 GB18030（变更档已登记）。
3. **数据安全边界**：上述误判一旦进入保存，当前实现会**把 U+FFFD（或有损文本）静默写盘**，造成不可逆丢失（F3）。

⇒ 对「修复该昵称文件乱码」= 通过；对「IDE 具鲁棒性、不会出现乱码（全称）」= **未完全达成**，存在非阻断但真实的残余缺陷，尤其 F3 具数据丢失性质建议优先处理。

---

## 六、证据清单（本目录）

| 文件 | 内容 |
|------|------|
| `adversarial-out.txt` | 自建独立对抗测试（18 用例：16 PASS + 2 已知边界期望失败）完整输出。临时测试 `encodingAdversarial.verify.test.ts` 运行后已删除。 |
| `fffd-write-probe.txt` | U+FFFD 静默写盘缺陷探针（需求断言失败 = 缺陷证实）。临时测试已删除。 |
| `probe-chardet.txt` | chardet 对 GBK 短样本的误判实测（Big5 / Shift_JIS / ISO-8859-1）。 |
| `adapter-existing-suite-3/` | **正式取证**：既有套件经唯一入口适配器，12 文件 174 tests 全 PASS（rc=0），含 resources/stdout/result。 |
| `adapter-existing-suite/` | 第 1 次适配器尝试：`BLOCKED(resource_rss_high)`——默认并行下 vitest fork 树峰值 1157.8MB>1024 门被拦（过程态，非产品结论）。 |
| `adapter-existing-suite-2/` | 第 2 次尝试：`STALL(stall_no_heartbeat:30s)`——vitest 输出缓冲不产生适配器心跳（过程态）。 |
| `typecheck-node.txt` | typecheck 首跑（含临时测试未用导入 + 他支线 blackbox 错误）。 |
| `typecheck-node-after-delete.txt` | 删除临时测试后 typecheck：仅剩他支线 `blackbox/export.test.ts` 1 处无关错误。 |

> 适配器三连：前两次为环境/器械过程态（`BLOCKED`/`STALL`，按 MDLT 不作产品红绿），第三次以 `--maxWorkers=1 --no-file-parallelism --stall-s 0` 取得正式 `PASS`（child RSS 峰值 395.82MB，avail 最低 11713MB）。

---

## 七、最终声明

- 未修改业务代码、未改 `current-note.md`、未提交 git、未重启 dev。
- 临时对抗测试与缺陷探针均运行后删除，未污染工作区。
- 本报告不宣称全局闭合；上述 FAIL 项（F1/F2/F3 及 5d）交由主线程与人类裁决。

---

# round2 复验（2026-12-05 第二轮；实现叶续修 F1/F2/F3 后）

- 复验叶：同一独立验证叶；沿用 round1 自建探针方法论，**不复用实现叶用例**；只读 + 临时对抗测试（运行后删除）；未改业务代码、未改 current-note、未提交 git、未重启 dev。
- 复验对象（round2）：`textEncoding.ts`（GB2312 一级字覆盖率判别 `gb18030Plausibility`、`decodeBufferSmart` 全量 UTF-8 + 头尾多点采样 + 全量 GB18030 复核、`readTextFileDecoded` 返回 `lossy`、`detectFileEncoding`、`readTextSample` 改 open+read 头尾各半）；`idePanelIpc.ts` saveFile 写前 `detectFileEncoding`，`lossy` → IO_ERROR 零写盘。
- 四值：`PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE`。本段不宣称全局闭合。

## 一、round2 核验项表

| # | 核验项 | 结果 | 证据 | 实测 |
|---|--------|------|------|------|
| R2-1 | **F1 正向**：中文短 GBK（两行 / 7 字 / 2 字）判 GB18030 且逐字正确 | **PASS** | `round2-verify-probe.txt` L7-9 | 三例 info=GB18030、`text===body`、无 U+FFFD |
| R2-2 | **F1 反向**：真 Big5（`繁體中文測試文本`/`這是一段繁體中文測試`）不得被改判 GB18030 | **PASS** | `round2-verify-probe.txt` L12-13 | 均 info=**ISO-8859-1**（未判 GB18030；符合「允许 chardet 误判 latin，但不得被 GB18030 覆盖」）。注：真 Big5 仍会按 ISO-8859-1 显示为乱码（见残余 N3）。 |
| R2-3 | **F1 反向**：真 Shift_JIS（`これは日本語の文章です`）不得被改判 GB18030 | **PASS** | `round2-verify-probe.txt` L16 | info=**Shift_JIS**（正确判为 SJIS，未改判 GB18030） |
| R2-4 | **F2**：200KB ASCII 前缀 + GBK 尾巴 → GB18030、无 U+FFFD、lossy=false | **PASS** | `round2-verify-probe.txt` L19 | info=GB18030 lossy=false hasFFFD=false，`text===body` |
| R2-5 | **F2 变体**：中文在中段（头尾均 ASCII）是否仍残 | **PASS（常见字）** | `round2-verify-probe.txt` L25 | 常见字（座签活测一键启动）：info=GB18030 lossy=false exact=true（全量 GB 复核补齐）。**rare 字变体仍残** → 见 N2。 |
| R2-6 | **F3**：读取必有损（合法 UTF-8 夹非法 0xFF）→ saveFile 抛 IO_ERROR 且磁盘字节完全不变 | **PASS** | `round2-verify-probe.txt` L28、L35 | detect lossy=true；saveFile 抛 `IDE_PANEL_IO_ERROR`；写前写后 `Buffer.equals===true`（零写盘） |
| R2-7 | **F3**：正常 GB18030 保存成功并保留原编码 | **PASS** | `round2-verify-probe.txt` L36 | 磁盘仍 GBK 字节、`hash=md5OfContent(新文本)` |
| R2-8 | **F3**：正常 UTF-8 BOM 保存保留 BOM | **PASS** | `round2-verify-probe.txt` L37 | 首 3 字节 `EF BB BF` 保留 |
| R2-9 | **新风险**：>16MB 合法 UTF-8（中文跨 64KB 样本边界）→ detectFileEncoding 是否误判 GB18030？ | **FAIL（非 GB18030，但误判 Shift_JIS）** | `round2-verify-probe.txt` L31 | info=**Shift_JIS**（非 GB18030，故「误判 GB18030」这一判据未触发）；但大 UTF-8 文件被样本边界切断后**误判为非 UTF-8 多字节编码**，lossy=false。属新发现 N1（低危、编辑器不可达：readFile 2MB 上限使 >16MB 文件无法经 IDE 打开/保存）。 |
| R2-10 | **新风险**：>128KB UTF-8（中文在 64KB 边界）→ 全量严格 UTF-8 生效，不误判 | **PASS** | `round2-verify-probe.txt` L39 | readTextFileDecoded info=UTF-8 lossy=false exact=true |
| R2-11 | **新风险**：readTextSample 只读 maxBytes（大文件+1024 → 返回 1024） | **PASS** | `round2-verify-probe.txt` L43 | 1MB 文件 maxBytes=1024 → 返回 1024（头 512+尾 512），实现用 open+read |
| R2-12 | 回归：既有套件（textEncoding / idePanelIpc / fileViewGuard / ripgrepSearch / sessionBaseline×6 / readFileBinary / idePanelContract） | **PASS** | `adapter-round2/` | 唯一入口适配器正式跑：**12 文件 / 181 tests 全 PASS**（rc=0）；PDF `readFileBinary` 6/6 仍绿；child RSS max 404.09MB，avail 最低 9650MB |
| R2-13 | typecheck | **PASS（改动）/ 仓库级仅他支线既有错误** | `round2-typecheck-node.txt` | 仅 `blackbox/__tests__/export.test.ts(137,7)`（与 round1 登记同一处，他支线 12-04，无关） |

## 二、round2 新发现

- **N1（低，休眠）**：`detectFileEncoding` 对 **>16MB** 文件走「头 64KB + 尾 64KB 拼接样本」，若 UTF-8 多字节字符正好跨 65536 边界被切断，拼接样本不再是合法 UTF-8 → 走 chardet，实测被误判为 **Shift_JIS**（构造：65535 个 `A` 后接 `座…`）。未误判 GB18030（判据未触发），但确属「大 UTF-8 被样本误判」。
  - 危害上限：saveFile 会按误判编码回写；`encodeTextBuffer` roundtrip 对中文不可用 Shift_JIS → 回退 UTF-8，故中文内容实际仍写 UTF-8；**但若误判落在 GB18030，则中文可 roundtrip、会被静默转成 GBK**（本构造未触发，属布局相关的潜在风险）。
  - 可达性：IDE `readFile` 上限 2MB（`READ_FILE_MAX_BYTES`），>16MB 文件无法经 IDE 打开/编辑 → saveFile 实际不可达。**读路径**（`readTextFileDecoded` 全量严格 UTF-8）对 >16MB UTF-8 正确（`round2-verify-edge.txt`：BIG-read info=UTF-8 lossy=false exact=true）。
- **N2（中低，残余）**：头尾 ASCII、**中段为 GB2312 二级（rare）字** 的合法 GBK 文件，仍判不出 GB18030（一级字覆盖率<0.85 → 全量 GB 复核不通过）→ `readTextFileDecoded` 返回 `lossy=true` 且含 U+FFFD（显示仍乱码）。**但 F3 守卫生效**：lossy=true → saveFile 拒绝保存，**不丢数据**。证据：`round2-verify-edge.txt`（RARE-mid info=UTF-8 lossy=true hasFFFD=true）。常见字中段已修复（R2-5），仅 rare 字变体残留。
- **N3（既有，已登记）**：真 Big5 被 chardet 报 ISO-8859-1 → 显示仍乱码（未被 GB18030 覆盖，符合反向用例要求）；真 Shift_JIS 判正确（Shift_JIS）。属变更档残余 R2，非回退。

## 三、更新后的独立判断：是否仍可能乱码 / 丢数据

- **丢数据（round1 F3）**：**已消除**。读取有损（lossy=true）→ saveFile 抛 IO_ERROR 零写盘；正常编码保存保留编码。R2-6/7/8 证实。
- **乱码**：主症状（ASCII 充足 GBK `.bat`）、**纯中文短 GBK（round1 F1）**、**>64KB ASCII 前缀/常见字中段 GBK（round1 F2）** 均已修复（R2-1/4/5）。
- **仍会乱码的边界（收窄）**：
  1. 真 Big5 / 其它非 GB 的 CJK 编码文件（chardet 误判 latin 等）——显示乱码；不得改判 GB18030（已守）。
  2. GBK 文件中段为 GB2312 **二级/生僻字**、且头尾样本为 ASCII 时——显示 U+FFFD（N2），但**不会写盘丢数据**（lossy 守卫拒绝保存）。
  3. >16MB UTF-8 的**保存守卫**可能误判编码（N1，Shift_JIS；布局相关可能 GB18030）——但 IDE 2MB 读上限使该保存路径实际不可达；**读路径正确**。
- 结论：**「不会丢数据」已达成；「全称不会乱码」在高鲁棒性主路径达成，仅在上述三类窄边界残留（均不导致静默丢数据）**。

## 四、round2 证据清单（本目录新增）

| 文件 | 内容 |
|------|------|
| `round2-verify-probe.txt` | round2 独立对抗探针（11 用例全 PASS）完整输出，含 F1 正/反向、F2 尾/中段、F3 拒绝+正常保存、>16MB/>128KB/readTextSample 日志。临时测试 `encodingRound2.verify.test.ts` 已删除。 |
| `round2-verify-edge.txt` | 补充探针（中段 rare-GBK 残余 + >16MB 读路径）输出。临时测试 `encodingEdge.verify.test.ts` 已删除。 |
| `adapter-round2/` | 唯一入口适配器正式回归：12 文件 / 181 tests 全 PASS（rc=0），含 resources/stdout/result。 |
| `round2-typecheck-node.txt` | typecheck：仅他支线 `blackbox/export.test.ts` 1 处既有错误。 |

## 五、对主线程的建议

- **建议进入 CDP 活测（人类/真实渲染层）**：round2 在机械化层面已把 F1/F2/F3 修复并用独立探针+唯一入口回归证实（181 tests 绿、PDF 支线未破、typecheck 干净）；乱码的最终观感与真实 UI 渲染链路（`refChip`/`IdeEditorPane`/`IdeFileTree` 消费 readFile content）需真实 CDP 注入确认，符合「机器可验证部分先闭合，人类做观感/终验」分工。
- 活测重点：① 打开根下 `启动Eureka座签活测.bat` 观感无乱码；② 打开一纯中文短 GBK `.txt`（F1 回归）；③ 打开一个大 ASCII 前缀 GBK `.bat`（F2 回归）；④ 对含非法字节文件点保存应收到 IO_ERROR 拒绝且文件不变（F3）；⑤ 搜索 GBK 命中行显示中文。
- 不宣称全局闭合；round2 新增 N1/N2 交主线程与人类裁决（N2 已由 lossy 守卫兜住数据安全）。
