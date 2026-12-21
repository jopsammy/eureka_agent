import { describe, expect, it } from 'vitest'

import remarkClickableFilePaths, { splitFilePathsInText } from '../plugins/remarkClickableFilePaths'

type Seg = { type: 'text' | 'path'; value: string }

const paths = (segs: Seg[]): string[] => segs.filter((s) => s.type === 'path').map((s) => s.value)

describe('splitFilePathsInText', () => {
  it('命中工作区根相对路径（含 CJK / 点目录 / 多级目录）', () => {
    expect(paths(splitFilePathsInText('.eureka/current-note.md'))).toEqual(['.eureka/current-note.md'])
    expect(paths(splitFilePathsInText('模块8_IDE协同面/src/idePanelStore.ts'))).toEqual([
      '模块8_IDE协同面/src/idePanelStore.ts'
    ])
    expect(paths(splitFilePathsInText('test_reports/a/REPORT.md'))).toEqual(['test_reports/a/REPORT.md'])
    expect(paths(splitFilePathsInText('./src/index.ts'))).toEqual(['./src/index.ts'])
  })

  it('引号外壳保留为 text，仅路径本身成为 path 段', () => {
    const segs = splitFilePathsInText("'./src/index.ts'")
    expect(segs).toEqual([
      { type: 'text', value: "'" },
      { type: 'path', value: './src/index.ts' },
      { type: 'text', value: "'" }
    ])
  })

  it('无命中：单词 / 无扩展名 / URL / 反斜杠绝对 / 无分隔符', () => {
    expect(paths(splitFilePathsInText('foo'))).toEqual([])
    expect(paths(splitFilePathsInText('a/b'))).toEqual([])
    expect(paths(splitFilePathsInText('https://a/b.md'))).toEqual([])
    expect(paths(splitFilePathsInText('D:\\x\\y.md'))).toEqual([])
    expect(paths(splitFilePathsInText('rules-0'))).toEqual([])
  })

  it('句末句号不被吞：路径命中但不含尾句号，标点保留为 text', () => {
    const segs = splitFilePathsInText('see a/b.md.')
    expect(paths(segs)).toEqual(['a/b.md'])
    expect(segs.map((s) => s.value).join('')).toBe('see a/b.md.')
    expect(segs[segs.length - 1]).toEqual({ type: 'text', value: '.' })
  })

  it('中文标点 / 空格不被吞，路径前后文本保留', () => {
    const segs = splitFilePathsInText('详见 ./docs/a.md，然后继续')
    expect(paths(segs)).toEqual(['./docs/a.md'])
    expect(segs.map((s) => s.value).join('')).toBe('详见 ./docs/a.md，然后继续')
  })

  it('无命中返回单 text 段（可逆重构）', () => {
    const text = 'plain text without paths'
    expect(splitFilePathsInText(text)).toEqual([{ type: 'text', value: text }])
  })
})

describe('remarkClickableFilePaths（插件级）', () => {
  const run = (tree: any): any => {
    const transformer = remarkClickableFilePaths() as unknown as (t: any) => void
    transformer(tree)
    return tree
  }

  it('把文本中的相对路径替换为 inlineCode 序列', () => {
    const tree = {
      type: 'root',
      children: [
        {
          type: 'paragraph',
          children: [{ type: 'text', value: '改动见 模块8_IDE协同面/src/idePanelStore.ts 结束' }]
        }
      ]
    }
    run(tree)
    expect(tree.children[0].children).toEqual([
      { type: 'text', value: '改动见 ' },
      { type: 'inlineCode', value: '模块8_IDE协同面/src/idePanelStore.ts' },
      { type: 'text', value: ' 结束' }
    ])
  })

  it('普通文本节点保持原样', () => {
    const textNode = { type: 'text', value: 'nothing here' }
    const tree = { type: 'root', children: [{ type: 'paragraph', children: [textNode] }] }
    run(tree)
    expect(tree.children[0].children[0]).toBe(textNode)
  })

  it('围栏代码块恰好只有一行路径 → paragraph > inlineCode', () => {
    const tree = { type: 'root', children: [{ type: 'code', lang: 'text', value: ' src/a.ts \n' }] }
    run(tree)
    expect(tree.children[0]).toEqual({
      type: 'paragraph',
      children: [{ type: 'inlineCode', value: 'src/a.ts' }]
    })
  })

  it('多行代码块 / 非路径代码块保持不变', () => {
    const multi = { type: 'code', lang: 'ts', value: 'a/b.ts\nc/d.ts\n' }
    const notPath = { type: 'code', lang: '', value: 'just text' }
    const url = { type: 'code', lang: '', value: 'https://a/b.md' }
    const tree = { type: 'root', children: [multi, notPath, url] }
    run(tree)
    expect(tree.children[0]).toBe(multi)
    expect(tree.children[1]).toBe(notPath)
    expect(tree.children[2]).toBe(url)
  })

  it('链接 / 行内代码内部文本不处理（跳过上下文）', () => {
    const linkText = { type: 'text', value: 'a/b.md' }
    const link = { type: 'link', url: 'https://x', children: [linkText] }
    const inline = { type: 'inlineCode', value: 'a/b.md' }
    const tree = { type: 'root', children: [{ type: 'paragraph', children: [link, inline] }] }
    run(tree)
    expect(tree.children[0].children[0]).toBe(link)
    expect(tree.children[0].children[0].children[0]).toBe(linkText)
    expect(tree.children[0].children[1]).toBe(inline)
  })
})
