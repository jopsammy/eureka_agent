/**
 * 模块8 —— PDF 浏览纯函数数学（通道 A）。
 *
 * 变更档：.trae/documents/20261205_模块8_PDF浏览.md（模块8-viewer 叶）。
 *
 * 红先证（popper-sword-coding）：本文件先于 pdfViewMath.ts 存在，改前 import 直接失败
 * （模块不存在）⇒ RED 可归因；实现后转 GREEN。纯函数零 DOM/零 IO，是 PDF viewer 组件
 * 缩放/适配宽度/页码 clamp 的单一数学真相源（组件与测试同源消费）。
 */
import { describe, expect, it } from 'vitest'

import {
  PDF_DEFAULT_ZOOM,
  PDF_ZOOM_MAX,
  PDF_ZOOM_MIN,
  PDF_ZOOM_STEP,
  clampPageNumber,
  clampPdfZoom,
  fitWidthScale,
  isPdfFilePath,
  zoomIn,
  zoomOut
} from '../pdfViewMath'

describe('PM-R1 isPdfFilePath：扩展名判定', () => {
  it('.pdf / .PDF / 带查询串 / 反斜杠路径 → true', () => {
    expect(isPdfFilePath('D:/ws/doc.pdf')).toBe(true)
    expect(isPdfFilePath('D:/ws/DOC.PDF')).toBe(true)
    expect(isPdfFilePath('D:/ws/doc.pdf?download=1')).toBe(true)
    expect(isPdfFilePath('D:/ws/doc.pdf#page=2')).toBe(true)
    expect(isPdfFilePath('D:\\ws\\doc.pdf')).toBe(true)
    expect(isPdfFilePath('relative/中文 目录/说明.PdF')).toBe(true)
  })

  it('无扩展 / 目录形 / 点结尾 / 非 pdf / 空串 → false', () => {
    expect(isPdfFilePath('')).toBe(false)
    expect(isPdfFilePath('D:/ws/doc')).toBe(false)
    expect(isPdfFilePath('D:/ws/pdf')).toBe(false)
    expect(isPdfFilePath('D:/ws/doc.pdf/')).toBe(false)
    expect(isPdfFilePath('D:/ws/doc.')).toBe(false)
    expect(isPdfFilePath('D:/ws/doc.png')).toBe(false)
    expect(isPdfFilePath('D:/ws/pdf.txt')).toBe(false)
  })
})

describe('PM-R2 缩放：步进与上下限 clamp', () => {
  it('常量区间自洽（min < default < max，step > 0）', () => {
    expect(PDF_ZOOM_MIN).toBeLessThan(PDF_DEFAULT_ZOOM)
    expect(PDF_DEFAULT_ZOOM).toBeLessThan(PDF_ZOOM_MAX)
    expect(PDF_ZOOM_STEP).toBeGreaterThan(0)
  })

  it('zoomIn 按步进递增；zoomOut 按步进递减', () => {
    expect(zoomIn(PDF_DEFAULT_ZOOM)).toBeCloseTo(PDF_DEFAULT_ZOOM + PDF_ZOOM_STEP, 5)
    expect(zoomOut(PDF_DEFAULT_ZOOM)).toBeCloseTo(PDF_DEFAULT_ZOOM - PDF_ZOOM_STEP, 5)
  })

  it('连续放大 clamp 到上限，连续缩小 clamp 到下限', () => {
    let z = PDF_DEFAULT_ZOOM
    for (let i = 0; i < 100; i += 1) z = zoomIn(z)
    expect(z).toBe(PDF_ZOOM_MAX)
    for (let i = 0; i < 100; i += 1) z = zoomOut(z)
    expect(z).toBe(PDF_ZOOM_MIN)
  })

  it('clampPdfZoom：越界夹取，NaN / 非有限回落默认', () => {
    expect(clampPdfZoom(PDF_ZOOM_MAX + 10)).toBe(PDF_ZOOM_MAX)
    expect(clampPdfZoom(PDF_ZOOM_MIN - 10)).toBe(PDF_ZOOM_MIN)
    expect(clampPdfZoom(Number.NaN)).toBe(PDF_DEFAULT_ZOOM)
    expect(clampPdfZoom(Number.POSITIVE_INFINITY)).toBe(PDF_DEFAULT_ZOOM)
  })
})

describe('PM-R3 适配宽度：容器宽 / 页宽 → scale（含除零保护）', () => {
  it('正常比例', () => {
    expect(fitWidthScale(600, 300)).toBeCloseTo(2, 5)
    expect(fitWidthScale(300, 600)).toBeCloseTo(0.5, 5)
  })

  it('容器 0 / 页宽 0 / NaN → 回落默认（不产生 Infinity/NaN）', () => {
    expect(fitWidthScale(0, 600)).toBe(PDF_DEFAULT_ZOOM)
    expect(fitWidthScale(600, 0)).toBe(PDF_DEFAULT_ZOOM)
    expect(fitWidthScale(Number.NaN, 600)).toBe(PDF_DEFAULT_ZOOM)
    expect(fitWidthScale(600, Number.NaN)).toBe(PDF_DEFAULT_ZOOM)
  })

  it('极端比例被上下限夹取', () => {
    expect(fitWidthScale(100000, 100)).toBe(PDF_ZOOM_MAX)
    expect(fitWidthScale(1, 100000)).toBe(PDF_ZOOM_MIN)
  })
})

describe('PM-R4 页码 clamp（1..numPages）', () => {
  it('正常夹取 + 四舍五入', () => {
    expect(clampPageNumber(3, 5)).toBe(3)
    expect(clampPageNumber(2.7, 5)).toBe(3)
    expect(clampPageNumber(0, 5)).toBe(1)
    expect(clampPageNumber(6, 5)).toBe(5)
    expect(clampPageNumber(-9, 5)).toBe(1)
  })

  it('numPages 非法 / NaN 页码 → 退化为 1（不产生 NaN）', () => {
    expect(clampPageNumber(2, 0)).toBe(1)
    expect(clampPageNumber(2, -1)).toBe(1)
    expect(clampPageNumber(Number.NaN, 5)).toBe(1)
    expect(clampPageNumber(2, Number.NaN)).toBe(1)
  })
})
