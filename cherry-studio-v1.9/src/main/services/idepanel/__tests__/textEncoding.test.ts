/**
 * IDE 面板文件编码探测 / 解码 / 编码单元测试（2026-12-05，变更档
 * .trae/documents/20261205_模块0_IDE面板文件编码鲁棒性.md）。
 *
 * 红先证用例：GB18030 命中文本、rg bytes 解码、GBK 指纹一致性在旧实现上失败，
 * 修复后通过。夹具一律用 OS 临时目录 + iconv-lite 生成，不依赖仓库根 .bat。
 */
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

import iconv from 'iconv-lite'
import { afterEach, describe, expect, it } from 'vitest'

import {
  decodeTextBuffer,
  detectFileEncoding,
  detectTextEncoding,
  encodeTextBuffer,
  readTextFileDecoded,
  readTextSample,
  type TextEncodingInfo
} from '../textEncoding'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

/** 真实批量脚本形态（含大量 ASCII + 中文）——chardet 整文件样本可判 GB18030。 */
function batchLikeContent(): string {
  const lines: string[] = ['@echo off', 'chcp 936 >nul', 'REM 座签活测一键启动', 'setlocal enabledelayedexpansion']
  for (let i = 0; i < 40; i++) lines.push(`set VAR${i}=D:\\\\eureka_agent\\\\sandbox\\\\probe${i}`)
  lines.push('echo 正在启动 Eureka 座签活测...', 'echo 完成')
  return `${lines.join('\r\n')}\r\n`
}

describe('detectTextEncoding / decodeTextBuffer / encodeTextBuffer', () => {
  let dir: string | undefined
  afterEach(async () => {
    if (dir) await rm(dir, { recursive: true, force: true })
    dir = undefined
  })

  it('UTF-8 ASCII → UTF-8，text 原样', () => {
    const buf = Buffer.from('hello panel\n', 'utf-8')
    const info = detectTextEncoding(buf)
    expect(info).toEqual({ encoding: 'UTF-8', bom: null })
    expect(decodeTextBuffer(buf, info).text).toBe('hello panel\n')
  })

  it('UTF-8 中文 → UTF-8，text 原样无替换符', () => {
    const buf = Buffer.from('座签活测一键启动\n', 'utf-8')
    const info = detectTextEncoding(buf)
    expect(info.encoding).toBe('UTF-8')
    const { text } = decodeTextBuffer(buf, info)
    expect(text).toBe('座签活测一键启动\n')
    expect(text.includes('\uFFFD')).toBe(false)
  })

  it('UTF-8 BOM：解码去掉 BOM 字符，回写还原 BOM', () => {
    const body = '座签活测一键启动\n'
    const buf = Buffer.concat([Buffer.from([0xef, 0xbb, 0xbf]), Buffer.from(body, 'utf-8')])
    const info = detectTextEncoding(buf)
    expect(info).toEqual({ encoding: 'UTF-8', bom: 'utf-8' })
    const { text } = decodeTextBuffer(buf, info)
    expect(text).toBe(body) // 开头 BOM 字符已去掉
    const encoded = encodeTextBuffer(text, info)
    expect([...encoded.subarray(0, 3)]).toEqual([0xef, 0xbb, 0xbf])
    expect(iconv.decode(encoded.subarray(3), 'UTF-8')).toBe(body)
  })

  it('GB18030 中文：探测为 GB18030，解码无替换符、文本正确', () => {
    const body = batchLikeContent()
    const buf = iconv.encode(body, 'GB18030')
    const info = detectTextEncoding(buf)
    expect(info.encoding).toBe('GB18030')
    const { text } = decodeTextBuffer(buf, info)
    expect(text).toBe(body)
    expect(text.includes('\uFFFD')).toBe(false)
    expect(text).toContain('座签活测一键启动')
  })

  it('UTF-16LE BOM：探测为 UTF-16LE，解码正确', () => {
    const body = '座签活测一键启动'
    const buf = Buffer.concat([Buffer.from([0xff, 0xfe]), iconv.encode(body, 'utf-16le')])
    const info = detectTextEncoding(buf)
    expect(info).toEqual({ encoding: 'UTF-16LE', bom: 'utf-16le' })
    expect(decodeTextBuffer(buf, info).text).toBe(body)
  })

  it('ISO-8859-1 误报防护：GBK 内容因单字节西文误报仍判 GB18030', () => {
    // 大量 ASCII + 中文，chardet 实测返回 ISO-8859-1（单字节西文标签）
    const body = `${'key=value\n'.repeat(30)}座签活测一键启动\n`
    const buf = iconv.encode(body, 'GB18030')
    const info = detectTextEncoding(buf)
    expect(info.encoding).toBe('GB18030')
    const { text } = decodeTextBuffer(buf, info)
    expect(text.includes('\uFFFD')).toBe(false)
    expect(text).toContain('座签活测一键启动')
  })

  it('空 buffer → UTF-8，空文本', () => {
    const info = detectTextEncoding(Buffer.alloc(0))
    expect(info).toEqual({ encoding: 'UTF-8', bom: null })
    expect(decodeTextBuffer(Buffer.alloc(0), info).text).toBe('')
  })

  it('纯二进制（含 NUL / 高位字节）不 crash', () => {
    const buf = Buffer.from([0x00, 0x01, 0x80, 0xff, 0xfe, 0x00, 0x81, 0x82])
    const info = detectTextEncoding(buf)
    const { text } = decodeTextBuffer(buf, info)
    expect(typeof text).toBe('string')
  })

  it('encodeTextBuffer roundtrip（GB18030 / UTF-8 无 BOM / UTF-8 BOM）', () => {
    const body = '座签活测一键启动 abc\n'
    const gbkInfo: TextEncodingInfo = { encoding: 'GB18030', bom: null }
    const gbk = encodeTextBuffer(body, gbkInfo)
    expect(iconv.decode(gbk, 'GB18030')).toBe(body)

    const utf8Info: TextEncodingInfo = { encoding: 'UTF-8', bom: null }
    const utf8 = encodeTextBuffer(body, utf8Info)
    expect([...utf8.subarray(0, 3)]).not.toEqual([0xef, 0xbb, 0xbf])
    expect(utf8.toString('utf-8')).toBe(body)

    const utf8BomInfo: TextEncodingInfo = { encoding: 'UTF-8', bom: 'utf-8' }
    const withBom = encodeTextBuffer(body, utf8BomInfo)
    expect([...withBom.subarray(0, 3)]).toEqual([0xef, 0xbb, 0xbf])
    expect(iconv.decode(withBom.subarray(3), 'UTF-8')).toBe(body)
  })
})

describe('readTextFileDecoded / readTextSample', () => {
  let dir: string | undefined
  afterEach(async () => {
    if (dir) await rm(dir, { recursive: true, force: true })
    dir = undefined
  })

  it('读 GB18030 文件 → 正确文本 + 探测信息', async () => {
    dir = await mkdtemp(join(tmpRoot, 'enc-read-'))
    const body = batchLikeContent()
    const file = join(dir, 'launcher.bat')
    await writeFile(file, iconv.encode(body, 'GB18030'))
    const { text, info } = await readTextFileDecoded(file)
    expect(info.encoding).toBe('GB18030')
    expect(text).toBe(body)
    expect(text.includes('\uFFFD')).toBe(false)
  })

  it('readTextSample 默认按 64KB 截断；失败返回 null', async () => {
    dir = await mkdtemp(join(tmpRoot, 'enc-sample-'))
    const file = join(dir, 'big.txt')
    await writeFile(file, 'a'.repeat(70 * 1024), 'utf-8')
    const sample = await readTextSample(file)
    expect(sample?.length).toBe(64 * 1024)
    const small = await readTextSample(file, 1024)
    expect(small?.length).toBe(1024)
    expect(await readTextSample(join(dir, 'ghost.txt'))).toBeNull()
  })
})

// ---------------------------------------------------------------------------
// round2（独立验证叶 F1/F2）：多字节 CJK 误报判别（GB2312 一级字覆盖率）、
// 全量 UTF-8 校验、头尾采样。红先证：这些用例在 round1 实现上失败。
// ---------------------------------------------------------------------------
describe('round2：CJK 误报判别 / 全量 UTF-8 / 头尾采样', () => {
  let dir: string | undefined
  afterEach(async () => {
    if (dir) await rm(dir, { recursive: true, force: true })
    dir = undefined
  })

  it('F1 纯中文短 GBK（chardet 误报 Big5/Shift_JIS）→ 判 GB18030 且文本正确', () => {
    for (const text of ['第一行座签\r\n第二行活测\r\n', '座签活测一键启动', '中文']) {
      const buf = iconv.encode(text, 'GB18030')
      const info = detectTextEncoding(buf)
      expect(info.encoding).toBe('GB18030')
      const { text: decoded } = decodeTextBuffer(buf, info)
      expect(decoded).toBe(text)
      expect(decoded.includes('\uFFFD')).toBe(false)
    }
  })

  it('反向：真 Big5 不得被改判 GB18030', () => {
    // 短样本 chardet 可能报 ISO-8859-1；要求只做「不改判 GB18030」的弱断言。
    const short = iconv.encode('繁體中文測試文本', 'big5')
    expect(detectTextEncoding(short).encoding).not.toBe('GB18030')
    // 较长样本 chardet 报 Big5，应保留并解码正确。
    const longerText = '繁體中文測試文本內容段落'
    const longer = iconv.encode(longerText, 'big5')
    const info = detectTextEncoding(longer)
    expect(info.encoding).not.toBe('GB18030')
    expect(decodeTextBuffer(longer, info).text).toBe(longerText)
  })

  it('反向：真 Shift_JIS 不得被改判 GB18030', () => {
    const text = 'これは日本語の文章です'
    const buf = iconv.encode(text, 'shift_jis')
    const info = detectTextEncoding(buf)
    expect(info.encoding).not.toBe('GB18030')
    expect(decodeTextBuffer(buf, info).text).toBe(text)
  })

  it('F2 >64KB 且前 64KB 纯 ASCII、中文在后 → 判 GB18030，无 U+FFFD', async () => {
    dir = await mkdtemp(join(tmpRoot, 'enc-f2-'))
    const body = `${'a'.repeat(200 * 1024)}座签活测一键启动\r\n第二行中文内容\r\n`
    const file = join(dir, 'big-ascii-prefix-gbk.txt')
    await writeFile(file, iconv.encode(body, 'GB18030'))
    const { text, info } = await readTextFileDecoded(file)
    expect(info.encoding).toBe('GB18030')
    expect(text).toBe(body)
    expect(text.includes('\uFFFD')).toBe(false)
  })

  it('readTextSample 头尾抽样：尾部标记可见且总长 ≤ maxBytes（不整文件读入）', async () => {
    dir = await mkdtemp(join(tmpRoot, 'enc-tail-'))
    const head = 'H'.repeat(200 * 1024)
    const tailMarker = 'TAIL-MARKER-座签'
    const file = join(dir, 'big-head-tail.txt')
    await writeFile(file, `${head}${tailMarker}`, 'utf-8')
    const sample = await readTextSample(file)
    expect(sample).not.toBeNull()
    expect(sample!.length).toBeLessThanOrEqual(64 * 1024)
    expect(sample!.toString('utf-8').includes(tailMarker)).toBe(true)
  })

  it('detectFileEncoding：不存在 → null；正常 GBK → lossy=false；非法字节 → lossy=true', async () => {
    dir = await mkdtemp(join(tmpRoot, 'enc-detect-'))
    expect(await detectFileEncoding(join(dir, 'ghost.txt'))).toBeNull()

    const okFile = join(dir, 'ok-gbk.txt')
    await writeFile(okFile, iconv.encode(batchLikeContent(), 'GB18030'))
    const ok = await detectFileEncoding(okFile)
    expect(ok?.info.encoding).toBe('GB18030')
    expect(ok?.lossy).toBe(false)

    const lossyFile = join(dir, 'lossy.txt')
    await writeFile(lossyFile, Buffer.concat([iconv.encode(batchLikeContent(), 'GB18030'), Buffer.from([0xff])]))
    const lossy = await detectFileEncoding(lossyFile)
    expect(lossy?.lossy).toBe(true)
  })
})
