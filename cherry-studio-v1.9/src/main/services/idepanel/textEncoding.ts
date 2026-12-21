/**
 * IDE 面板文件编码探测 / 解码 / 编码（2026-12-05）。
 *
 * 变更档：.trae/documents/20261205_模块0_IDE面板文件编码鲁棒性.md。
 *
 * 背景：主进程 IDE 读取链路原以 `readFile(path, 'utf-8')` 解码，GBK/GB18030 等
 * 非 UTF-8 文件的非法字节被替换为 U+FFFD，信息永久丢失（打开 `启动Eureka座签活测.bat`
 * 乱码）。本模块提供按文件样本探测编码 + 解码 + 按原编码回写的局部轻量工具。
 *
 * round2（独立验证叶 F1/F2）：纯中文短 GBK 被 chardet 误判 Big5/Shift_JIS 会「干净错字」；
 * >64KB 前缀纯 ASCII 的文件仅校验样本会误判 UTF-8。修复 = GB2312 一级常用字覆盖率做
 * GB18030 可信判别 + 全量 UTF-8 校验 + 头尾多点采样。保存侧另加 lossy 守卫（F3）。
 *
 * 隔离纪律：**不 import electron / @main/utils**（idepanel 单测须避免静态拉入主进程
 * 依赖图，先例见 ripgrepSearch.ts resolveRgPath 注释）；核心依赖只用 node:fs/promises、
 * chardet、iconv-lite 与全局 TextDecoder。日志走统一 LoggerService（@logger，测试经别名
 * 替身——与同目录模块一致）。
 */
import { open, readFile, stat } from 'node:fs/promises'

import { loggerService } from '@logger'
import chardet from 'chardet'
import iconv from 'iconv-lite'

const logger = loggerService.withContext('IdePanelTextEncoding')

/** 文件单侧探测样本上限（多点采样头/尾各 64KB）。 */
export const TEXT_ENCODING_SAMPLE_BYTES = 64 * 1024

/** detectFileEncoding 全量读取上限（超过则头尾样本保守判定）。 */
export const TEXT_ENCODING_FULL_READ_MAX_BYTES = 16 * 1024 * 1024

export type TextEncodingBom = 'utf-8' | 'utf-16le' | 'utf-16be' | null

export interface TextEncodingInfo {
  /** iconv 可用的编码名（如 UTF-8 / GB18030 / UTF-16LE）。 */
  encoding: string
  /** 原文件 BOM 形态（回写时保留）；无 BOM 为 null。 */
  bom: TextEncodingBom
}

/** 解码结果 + 探测信息 + 是否发生有损解码（含 U+FFFD）。 */
export interface TextDecodeResult {
  text: string
  info: TextEncodingInfo
  lossy: boolean
}

/** 文件编码探测结果（供 saveFile 决定是否可安全回写）。 */
export interface FileEncodingDetection {
  info: TextEncodingInfo
  /** 按 info 解码完整文件是否含 U+FFFD（有损 → 不可安全回写）。 */
  lossy: boolean
}

const BOM_BYTES: Record<Exclude<TextEncodingBom, null>, Buffer> = {
  'utf-8': Buffer.from([0xef, 0xbb, 0xbf]),
  'utf-16le': Buffer.from([0xff, 0xfe]),
  'utf-16be': Buffer.from([0xfe, 0xff])
}

/** chardet 标签 → iconv 可用名的少量别名（大部分标签 iconv 直接支持）。 */
const LABEL_ALIASES: Record<string, string> = {
  ASCII: 'ascii',
  'US-ASCII': 'ascii',
  MACROMAN: 'MacRoman',
  'UTF-8': 'UTF-8',
  UTF8: 'UTF-8'
}

// ---- GB2312 一级常用字（round2：CJK 误报判别） --------------------------------------
//
// 中文 Windows ANSI（GBK/GB18030）被 chardet 误报为 Big5/Shift_JIS/EUC 时，用 GB18030
// 解码往往「干净」但文字错误（无 U+FFFD）。以「GB2312 一级常用字覆盖率」区分：真 GBK
// 内容几乎全是一级常用字（ratio≈1）；真 Big5/Shift-JIS 被 GB18030 误解码后比率显著偏低。

let gb2312Level1Cache: Set<string> | null = null

function getGb2312Level1(): Set<string> {
  if (gb2312Level1Cache) return gb2312Level1Cache
  const set = new Set<string>()
  for (let hi = 0xb0; hi <= 0xd7; hi++) {
    const loMax = hi === 0xd7 ? 0xf9 : 0xfe
    for (let lo = 0xa1; lo <= loMax; lo++) {
      try {
        const ch = iconv.decode(Buffer.from([hi, lo]), 'gb2312')
        if (ch.length === 1 && ch !== '\uFFFD') set.add(ch)
      } catch {
        /* 非法一级字节——跳过 */
      }
    }
  }
  gb2312Level1Cache = set
  return set
}

/** GB2312 一级常用字覆盖率：CJK Unified 字符中属于一级常用字的比例（CJK=0 时 ratio=1）。 */
export function gb18030Plausibility(text: string): { count: number; ratio: number } {
  const level1 = getGb2312Level1()
  let count = 0
  let inLevel1 = 0
  for (const ch of text) {
    const code = ch.codePointAt(0) ?? 0
    if (code >= 0x4e00 && code <= 0x9fff) {
      count += 1
      if (level1.has(ch)) inLevel1 += 1
    }
  }
  return { count, ratio: count === 0 ? 1 : inLevel1 / count }
}

/** 文本作为 GB18030 是否可信：无 U+FFFD 且（CJK>0 时一级常用字覆盖率 ≥0.85）。 */
function gb18030TextCredible(text: string | null): text is string {
  if (text === null || text.includes('\uFFFD')) return false
  const { count, ratio } = gb18030Plausibility(text)
  return count === 0 || ratio >= 0.85
}

function detectBom(buf: Buffer): TextEncodingInfo | null {
  if (buf.length >= 3 && buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf) {
    return { encoding: 'UTF-8', bom: 'utf-8' }
  }
  if (buf.length >= 2 && buf[0] === 0xff && buf[1] === 0xfe) {
    return { encoding: 'UTF-16LE', bom: 'utf-16le' }
  }
  if (buf.length >= 2 && buf[0] === 0xfe && buf[1] === 0xff) {
    return { encoding: 'UTF-16BE', bom: 'utf-16be' }
  }
  return null
}

/** 单字节西文标签（ISO-8859-* / windows-125* / US-ASCII / MacRoman / KOI8 等）。 */
function isSingleByteWestern(label: string): boolean {
  const l = label.trim().toUpperCase()
  return (
    l.startsWith('ISO-8859') ||
    l.startsWith('WINDOWS-125') ||
    l.startsWith('CP125') ||
    l.startsWith('KOI8') ||
    l.startsWith('IBM') ||
    l === 'US-ASCII' ||
    l === 'ASCII' ||
    l === 'MACROMAN'
  )
}

/** 多字节 CJK 非 GB18030 标签（Big5 / Shift_JIS / EUC-JP / EUC-KR / ISO-2022-*）。 */
function isMultiByteCjkNonGb(label: string): boolean {
  const l = label.trim().toUpperCase()
  return (
    l.startsWith('BIG5') ||
    l.startsWith('SHIFT_JIS') ||
    l.startsWith('SHIFT-JIS') ||
    l.startsWith('SJIS') ||
    l.startsWith('EUC-JP') ||
    l.startsWith('EUC-KR') ||
    l.startsWith('EUC-TW') ||
    l.startsWith('ISO-2022-JP') ||
    l.startsWith('ISO-2022-KR') ||
    l.startsWith('ISO-2022-CN')
  )
}

/** chardet 标签归一化为 iconv 可用名（不可用 → UTF-8）。 */
function normalizeToIconv(label: string): string {
  const trimmed = label.trim()
  if (iconv.encodingExists(trimmed)) return trimmed
  const alias = LABEL_ALIASES[trimmed.toUpperCase()]
  if (alias && iconv.encodingExists(alias)) return alias
  const lower = trimmed.toLowerCase()
  if (iconv.encodingExists(lower)) return lower
  return 'UTF-8'
}

/** 按编码解码，返回 null 表示编码不可用 / 解码抛错。 */
function tryDecode(buf: Buffer, encoding: string): string | null {
  if (!iconv.encodingExists(encoding)) return null
  try {
    return iconv.decode(buf, encoding)
  } catch {
    return null
  }
}

/** 解码结果是否「干净」（无 U+FFFD 替换符）。 */
function isClean(text: string | null): text is string {
  return text !== null && !text.includes('\uFFFD')
}

function stripBomChar(text: string): string {
  return text.charCodeAt(0) === 0xfeff ? text.slice(1) : text
}

function isStrictUtf8(buf: Buffer): boolean {
  try {
    new TextDecoder('utf-8', { fatal: true }).decode(buf)
    return true
  } catch {
    return false
  }
}

/**
 * 头尾多点采样（文本判别用）：文件 ≤128KB 用全量，否则头 64KB + 尾 64KB。
 * 仅用于「非 UTF-8」判别场景（UTF-8 判定须对完整 Buffer 做严格校验，见 decodeBufferSmart）。
 */
function multiPointSample(buf: Buffer): Buffer {
  const side = TEXT_ENCODING_SAMPLE_BYTES
  if (buf.length <= side * 2) return buf
  return Buffer.concat([buf.subarray(0, side), buf.subarray(buf.length - side)])
}

/**
 * 探测文件样本编码（按文件样本而非单行——chardet 对单行/极短样本易误报）。
 *
 * 顺序：
 * 1) BOM 优先（EF BB BF / FF FE / FE FF）；
 * 2) 严格 UTF-8 校验成立 → UTF-8；
 * 3) 否则 chardet.detect(sample) 并归一化标签；
 * 4) 单字节西文 / 多字节 CJK 非 GB18030 标签：若 GB18030 解码干净且中文为 GB2312
 *    一级常用字（覆盖率 ≥0.85）→ 判 GB18030（中文 Windows ANSI 优先），否则保留探测值；
 * 5) 探测值解码含 U+FFFD → 依次试 GB18030（可信）→ UTF-8 兜底；空 buffer → UTF-8。
 */
export function detectTextEncoding(sample: Buffer): TextEncodingInfo {
  if (!sample || sample.length === 0) return { encoding: 'UTF-8', bom: null }

  const bom = detectBom(sample)
  if (bom) return bom

  if (isStrictUtf8(sample)) return { encoding: 'UTF-8', bom: null }

  const detected = chardet.detect(sample)
  const encoding = detected ? normalizeToIconv(detected) : 'UTF-8'

  // CJK / 单字节西文误报防护（round2：覆盖 Big5/Shift_JIS/EUC 等多字节 CJK）
  if (detected && (isSingleByteWestern(detected) || isMultiByteCjkNonGb(detected))) {
    if (gb18030TextCredible(tryDecode(sample, 'GB18030'))) return { encoding: 'GB18030', bom: null }
  }

  if (!isClean(tryDecode(sample, encoding))) {
    if (encoding !== 'GB18030' && gb18030TextCredible(tryDecode(sample, 'GB18030'))) {
      return { encoding: 'GB18030', bom: null }
    }
    return { encoding: 'UTF-8', bom: null }
  }

  return { encoding, bom: null }
}

/**
 * 解码 Buffer（info 缺省时先探测）。解码后去掉开头 BOM 字符（U+FEFF），但
 * info.bom 保留供回写还原。
 */
export function decodeTextBuffer(buf: Buffer, info?: TextEncodingInfo): { text: string; info: TextEncodingInfo } {
  const resolved: TextEncodingInfo =
    info && iconv.encodingExists(info.encoding) ? info : { encoding: 'UTF-8', bom: info?.bom ?? null }
  let text: string
  try {
    text = iconv.decode(buf, resolved.encoding)
  } catch {
    text = iconv.decode(buf, 'UTF-8')
  }
  return { text: stripBomChar(text), info: resolved }
}

/** 按 info.encoding 编码并按 info.bom 前置 BOM；roundtrip 校验失败回退 UTF-8 无 BOM。 */
export function encodeTextBuffer(text: string, info: TextEncodingInfo): Buffer {
  const encoding = iconv.encodingExists(info.encoding) ? info.encoding : 'UTF-8'
  let body: Buffer
  try {
    body = iconv.encode(text, encoding)
    const roundtrip = iconv.decode(body, encoding)
    const normalized = stripBomChar(roundtrip)
    if (normalized !== text) {
      // 禁止静默用 '?' 丢字：可逆性不成立即回退 UTF-8 无 BOM
      logger.warn('encode roundtrip mismatch, falling back to UTF-8 without BOM', { encoding })
      return iconv.encode(text, 'UTF-8')
    }
  } catch (error) {
    logger.warn('encode failed, falling back to UTF-8 without BOM', {
      encoding,
      error: error instanceof Error ? error.message : String(error)
    })
    return iconv.encode(text, 'UTF-8')
  }
  const bom = info.bom ? BOM_BYTES[info.bom] : null
  return bom ? Buffer.concat([bom, body]) : body
}

/**
 * 对完整 Buffer 做智能解码（round2 F2）：
 * 1) BOM 优先；
 * 2) **完整 Buffer** 严格 UTF-8 校验通过 → UTF-8（不再只看前 64KB）；
 * 3) 头尾多点样本探测编码 → 用该编码解码**完整 Buffer**；
 * 4) 若含 U+FFFD，再试 GB18030 全量解码（可信则切换）；
 * 5) 仍含 U+FFFD → lossy=true 兜底（供 saveFile 拒绝危险回写）。
 */
function decodeBufferSmart(buf: Buffer): TextDecodeResult {
  const bom = detectBom(buf)
  if (bom) {
    const { text } = decodeTextBuffer(buf, bom)
    return { text, info: bom, lossy: false }
  }

  if (isStrictUtf8(buf)) {
    return { text: stripBomChar(buf.toString('utf-8')), info: { encoding: 'UTF-8', bom: null }, lossy: false }
  }

  const sample = multiPointSample(buf)
  const info = detectTextEncoding(sample)
  const text = decodeTextBuffer(buf, info).text
  if (!text.includes('\uFFFD')) return { text, info, lossy: false }

  // 全量 GB18030 复核（样本边界 / 误判兜底）
  if (info.encoding !== 'GB18030') {
    const gb = tryDecode(buf, 'GB18030')
    if (gb18030TextCredible(gb)) {
      return { text: stripBomChar(gb), info: { encoding: 'GB18030', bom: null }, lossy: false }
    }
  }
  return { text, info, lossy: true }
}

/** 读文件并按探测编码解码（完整 Buffer 严格 UTF-8 + 头尾多点采样；返回 lossy 标记）。 */
export async function readTextFileDecoded(filePath: string): Promise<TextDecodeResult> {
  const buf = await readFile(filePath)
  return decodeBufferSmart(buf)
}

/**
 * 探测文件编码并判断按该编码解码是否有损（供 saveFile 守卫；round2 F3）。
 * - 文件不存在 → null；
 * - ≤16MB：读完整 Buffer 判定；>16MB：头尾样本保守判定。
 */
export async function detectFileEncoding(filePath: string): Promise<FileEncodingDetection | null> {
  let size: number
  try {
    size = (await stat(filePath)).size
  } catch (error) {
    if ((error as NodeJS.ErrnoException)?.code === 'ENOENT') return null
    throw error
  }

  if (size > TEXT_ENCODING_FULL_READ_MAX_BYTES) {
    const sample = await readTextSample(filePath, TEXT_ENCODING_SAMPLE_BYTES * 2)
    if (!sample) return { info: { encoding: 'UTF-8', bom: null }, lossy: false }
    const bom = detectBom(sample)
    if (bom) return { info: bom, lossy: false }
    if (isStrictUtf8(sample)) return { info: { encoding: 'UTF-8', bom: null }, lossy: false }
    const info = detectTextEncoding(sample)
    const decoded = tryDecode(sample, info.encoding)
    return { info, lossy: decoded === null || decoded.includes('\uFFFD') }
  }

  const buf = await readFile(filePath)
  const { info, lossy } = decodeBufferSmart(buf)
  return { info, lossy }
}

/**
 * 读取文件头尾样本（默认总 64KB：头一半 + 尾一半），用于非 UTF-8 编码判别。
 * 采用 open+read 仅读取所需字节，不整文件读入（round2 R4）。
 * 注意：两段拼接可能切断多字节字符，只用于「非 UTF-8」判别，不据此否定完整文件 UTF-8。
 * 失败返回 null。
 */
export async function readTextSample(
  filePath: string,
  maxBytes: number = TEXT_ENCODING_SAMPLE_BYTES
): Promise<Buffer | null> {
  let handle: Awaited<ReturnType<typeof open>> | undefined
  try {
    handle = await open(filePath, 'r')
    const { size } = await handle.stat()
    if (size <= maxBytes) {
      const whole = Buffer.alloc(size)
      if (size > 0) await handle.read(whole, 0, size, 0)
      return whole
    }
    const headLen = Math.floor(maxBytes / 2)
    const tailLen = maxBytes - headLen
    const head = Buffer.alloc(headLen)
    const tail = Buffer.alloc(tailLen)
    await handle.read(head, 0, headLen, 0)
    await handle.read(tail, 0, tailLen, size - tailLen)
    return Buffer.concat([head, tail])
  } catch {
    return null
  } finally {
    if (handle) await handle.close().catch(() => undefined)
  }
}
