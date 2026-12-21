/**
 * 模块8 —— Marp 资源重写 / 尺寸解析纯函数（通道 A）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 红先证：改前无 `marpAssets` 模块 ⇒ import 失败（RED）；实现后 GREEN。
 */
import { describe, expect, it } from 'vitest'

import {
  DEFAULT_SLIDE_HEIGHT,
  DEFAULT_SLIDE_WIDTH,
  dirnameOf,
  parseSlideSize,
  resolveRelativePath,
  rewriteMarpAssetUrls,
  stripEmbeddedTags
} from '../marpAssets'

const BASE = 'D:/ws/slides'

describe('MA-R1：stripEmbeddedTags 剥离 script / style', () => {
  it('移除 marp-core 追加的 script / style，保留 section 内容', () => {
    const input = '<section id="1"><h1>x</h1></section><script>var a=1</script><style>.x{color:red}</style>'
    expect(stripEmbeddedTags(input)).toBe('<section id="1"><h1>x</h1></section>')
  })

  it('多行 / 大小写标签均可剥离', () => {
    const input = '<section>ok</section><SCRIPT type="x">\nconst a=1\n</SCRIPT><STYLE>\n.a{}\n</STYLE>'
    expect(stripEmbeddedTags(input)).toBe('<section>ok</section>')
  })
})

describe('MA-R2：parseSlideSize 从 CSS 解析尺寸', () => {
  it('@page size 优先（4:3 → 960×720）', () => {
    const css = 'div.marpit > section{width:1280px;height:720px}@page {size:960px 720px;margin:0}'
    expect(parseSlideSize(css)).toEqual({ width: 960, height: 720 })
  })

  it('无 @page 时取最后一条 section 尺寸规则（层叠覆盖）', () => {
    const css = 'div.marpit > section{width:1280px;height:720px}div.marpit > section{width:960px;height:720px}'
    expect(parseSlideSize(css)).toEqual({ width: 960, height: 720 })
  })

  it('无尺寸信息回落 1280×720', () => {
    expect(parseSlideSize('body{color:red}')).toEqual({ width: DEFAULT_SLIDE_WIDTH, height: DEFAULT_SLIDE_HEIGHT })
    expect(parseSlideSize('')).toEqual({ width: DEFAULT_SLIDE_WIDTH, height: DEFAULT_SLIDE_HEIGHT })
  })
})

describe('MA-R3：dirnameOf / resolveRelativePath', () => {
  it('目录提取保留盘符，分隔符归一', () => {
    expect(dirnameOf('D:\\ws\\slides\\deck.marp.md')).toBe('D:/ws/slides')
    expect(dirnameOf('D:/ws/slides/deck.marp.md')).toBe('D:/ws/slides')
  })

  it('相对路径解析处理 . / ..', () => {
    expect(resolveRelativePath(BASE, 'pic/a.png')).toBe('D:/ws/slides/pic/a.png')
    expect(resolveRelativePath(BASE, '../img/b.png')).toBe('D:/ws/img/b.png')
    expect(resolveRelativePath(BASE, './x/./y.png')).toBe('D:/ws/slides/x/y.png')
  })
})

describe('MA-R4：rewriteMarpAssetUrls 相对资源 → file URL', () => {
  it('src 相对路径按文件目录解析', () => {
    const out = rewriteMarpAssetUrls('<img src="pic/a.png" />', BASE)
    expect(out).toContain('src="file:///D:/ws/slides/pic/a.png"')
  })

  it('src ../ 上跳解析', () => {
    const out = rewriteMarpAssetUrls('<img src="../img/b.png" />', BASE)
    expect(out).toContain('src="file:///D:/ws/img/b.png"')
  })

  it('单引号 src 同样重写', () => {
    const out = rewriteMarpAssetUrls("<img src='pic/a.png' />", BASE)
    expect(out).toContain("src='file:///D:/ws/slides/pic/a.png'")
  })

  it('内联 style 的 url() 相对路径重写', () => {
    const out = rewriteMarpAssetUrls('<div style="background-image:url(\'bg/c.jpg\')"></div>', BASE)
    expect(out).toContain("url('file:///D:/ws/slides/bg/c.jpg')")
  })

  it('中文 / 空格路径逐段编码', () => {
    const out = rewriteMarpAssetUrls('<img src="pic/图 1.png" />', BASE)
    expect(out).toContain('file:///D:/ws/slides/pic/%E5%9B%BE%201.png')
  })

  it('绝对 Windows 路径直接转 file URL', () => {
    const out = rewriteMarpAssetUrls('<img src="D:/abs/x.png" />', BASE)
    expect(out).toContain('src="file:///D:/abs/x.png"')
  })

  it('http(s) / data / blob / file / # / // 原样保留', () => {
    const html =
      '<img src="https://x/y.png"><img src="http://x/y.png"><img src="data:image/png;base64,AAAA">' +
      '<img src="blob:abc"><img src="file:///D:/a.png"><a href="#frag">f</a><img src="//cdn/x.png">'
    expect(rewriteMarpAssetUrls(html, BASE)).toBe(html)
  })

  it('data url 出现在 url() 内也不被改写', () => {
    const html = '<div style="background:url(data:image/png;base64,AAAA)"></div>'
    expect(rewriteMarpAssetUrls(html, BASE)).toBe(html)
  })

  it('srcset 不被 src 正则误伤', () => {
    const html = '<img srcset="a.png 1x, b.png 2x">'
    expect(rewriteMarpAssetUrls(html, BASE)).toBe(html)
  })
})

describe('MA-R5：通用 URL scheme 原样返回（ftp / cid / 未知 scheme）', () => {
  it('ftp: / cid: / mailto: 等 scheme 不被当相对路径误拼', () => {
    const html =
      '<img src="ftp://host/x.png"><img src="cid:image001@abc"><a href="mailto:a@b.c">m</a>'
    expect(rewriteMarpAssetUrls(html, BASE)).toBe(html)
  })

  it('url() 内的 ftp scheme 同样原样', () => {
    const html = '<div style="background:url(ftp://host/x.png)"></div>'
    expect(rewriteMarpAssetUrls(html, BASE)).toBe(html)
  })

  it('Windows 盘符绝对路径仍按绝对路径处理（不误判为 scheme）', () => {
    const out = rewriteMarpAssetUrls('<img src="D:/abs/x.png" />', BASE)
    expect(out).toContain('src="file:///D:/abs/x.png"')
  })
})

describe('MA-R6：data-src 等前缀变体不被 src 正则改写', () => {
  it('同一标签内 data-src 原样、src 改写', () => {
    const out = rewriteMarpAssetUrls('<img data-src="pic/a.png" src="pic/a.png">', BASE)
    expect(out).toContain('data-src="pic/a.png"')
    expect(out).toContain('src="file:///D:/ws/slides/pic/a.png"')
  })

  it('x-src / data:src 前缀不被改写；空白后裸 src 仍改写', () => {
    const out = rewriteMarpAssetUrls('<img x-src="pic/a.png" src="pic/b.png">', BASE)
    expect(out).toContain('x-src="pic/a.png"')
    expect(out).toContain('src="file:///D:/ws/slides/pic/b.png"')
  })
})
