/**
 * Monaco 编辑器面（S4.5 T14 Batch 3 · 裁决-1：Monaco = 唯一编辑器载体；
 * C1 定义核心，E4 硬依赖）。
 *
 * 设计书出处：
 * - E4.1 编辑器选区 → `@path#L10-20` chip（载荷原子提取——「引用选中行」命令
 *   形态；snippet 逐字一致由 buildLineRef 承载）；
 * - E5.1 openFile + revealLineInCenter + 行高亮 decoration（行越界 clamp 由
 *   Monaco 自然兜底；missing 降级在 IdePanel reveal effect 处理）；
 * - E6.1 流式档——file.content 由 IdePanel 的 fs-event 订阅更新（follow 文件
 *   实时刷写），本组件内容变化时保留 viewState 重设值（E2「保存 view state →
 *   set value → 恢复」）；
 * - E9 锁即归属——gateLocked 切 readOnly（锁定 = agent 所有，解锁 = 人类可编辑）。
 */
import type * as MonacoNS from 'monaco-editor'
import { Code, Expand, Eye, FileCode2, Lock, Maximize2, Minimize2, Quote, Shrink } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { getIdePanelMarkdownPreview } from './deps'
import { toFileUrl } from './htmlPreviewUrl'
import { isImageFilePath } from './imagePreview'
import { isMarpSource } from './marpDetect'
import { MarpPreview } from './MarpPreview'
import { isPdfFilePath } from './pdfViewMath'
import { PdfViewer } from './PdfViewer'
import type { IdePanelFileView, IdeRevealState } from './idePanelStore'
import { idePanelStore, registerDirtySaver, unregisterDirtySaver, useIdePanelStoreSelector } from './idePanelStore'
import { buildLineRef, type DroppedRef } from './refChip'
import { loadMonaco, getMonacoLoadState, recoverMonacoByReload, subscribeMonacoLoadState, type MonacoLoadState } from './monacoLoader'

/** E5 行高亮 decoration class（global style 由 IdePanel 注入）。 */
export const IDE_REVEAL_LINE_CLASS = 'ide-reveal-line'

export interface IdeEditorPaneProps {
  file: IdePanelFileView | null
  gateLocked: boolean
  reveal: IdeRevealState | null
  /** E4：选中行引用回调（chip 生成 → idePanelStore.publishRef）。 */
  onLineRef?: (ref: DroppedRef) => void
  /** 保存回调（解锁窗口人类编辑保存——saveFile baseHash 闸门在调用方）。
   * E7.2：返回 Promise<boolean>（true=已落盘）供 saveAllDirty 顺序消费。 */
  onSave?: (file: IdePanelFileView, nextContent: string) => Promise<boolean> | void
  /** E12（f13 T9-F.2）：编辑器最大化态（占满整个 IDE 面板——布局切换在 IdePanel）。 */
  maximized?: boolean
  /** E12：最大化/还原切换回调（宿主未接则不渲染按钮——向后兼容）。 */
  onToggleMaximize?: () => void
  /** fs1：编辑器全屏态（覆盖整个 Electron 窗口内容区——布局切换在 IdePanel）。 */
  fullscreen?: boolean
  /** fs1：全屏/退出切换回调（宿主未接则不渲染按钮——向后兼容，沿用 maximize 先例）。 */
  onToggleFullscreen?: () => void
}

interface SelectionLines {
  start: number
  end: number
}

export function IdeEditorPane({ file, gateLocked, reveal, onLineRef, onSave, maximized, onToggleMaximize, fullscreen, onToggleFullscreen }: IdeEditorPaneProps) {
  const { t } = useTranslation()
  const containerRef = useRef<HTMLDivElement>(null)
  const editorRef = useRef<MonacoNS.editor.IStandaloneCodeEditor | null>(null)
  const modelRef = useRef<MonacoNS.editor.ITextModel | null>(null)
  const modelPathRef = useRef<string | null>(null)
  const [selection, setSelection] = useState<SelectionLines | null>(null)
  const [dirty, setDirty] = useState(false)
  // 2026-12-05 图片浏览：img onError 降级态（路径非法 / 文件被删 → 中文提示而非白屏）。
  const [imageError, setImageError] = useState(false)
  // C3 错误面（f13 T9-A.3）：monaco 加载状态订阅——失败渲染错误面而非静默白屏
  const [monacoLoad, setMonacoLoad] = useState<MonacoLoadState>(getMonacoLoadState)
  useEffect(() => subscribeMonacoLoadState(setMonacoLoad), [])
  // T9-A.8：手工重试升级为 reload 级（import-fetch 类失败同文档重试平台层无效，
  // A.6 J5 实锤；梯度自愈 L1/L2 已由 loader 自动承担，人工按钮是最后一级）
  const handleMonacoRetry = () => recoverMonacoByReload()
  // 回调 ref 化（编辑器实例 effect 不因回调身份重建）
  const fileRef = useRef(file)
  fileRef.current = file
  const gateLockedRef = useRef(gateLocked)
  gateLockedRef.current = gateLocked
  const onLineRefRef = useRef(onLineRef)
  onLineRefRef.current = onLineRef
  const onSaveRef = useRef(onSave)
  onSaveRef.current = onSave

  // F21-E1（CP2 定稿）：.md 预览/原始切换——默认预览态（idePanelStore.markdownPreview），
  // 纯 UI 态不入 public 契约；store 单例跨面板开合存活 ⇒ 重开面板保持。
  // 预览可用 = markdown 文件（非 oversize）+ 宿主已注入 MarkdownPreview（旧挂点/旧
  // dist 未注入 → 降级 Monaco 源码态，向后兼容——E1-C2 对照格）。
  // F21 R14 Lane B（热点②，2026-10-11）：全量 useIdePanelStore → 字段 selector 收窄——
  // 本组件在 store 面的唯一消费字段即 markdownPreview；trace 批/gate/fs 噪声等
  // setState 不再重渲编辑器面（经热点①曾是「点文件重解析」的放大链一环）。
  const markdownPreview = useIdePanelStoreSelector((s) => s.markdownPreview)
  // 2026-12-05 HTML 预览（人类裁决：打开 .html/.htm 默认渲染预览，工具栏可切回源码；
  // 与 markdownPreview 正交——各自独立承载，互不影响）。变更档 20261205_模块8_HTML预览.md。
  const htmlPreview = useIdePanelStoreSelector((s) => s.htmlPreview)
  // 2026-12-07 Marp 幻灯片预览（人类裁决：打开 .marp.md / marp:true 的 Markdown 默认以
  // 幻灯片形态展示，工具栏可切回源码；与 markdownPreview / htmlPreview 正交）。
  // 变更档 20261207_模块8_Marp预览.md。
  const marpPreview = useIdePanelStoreSelector((s) => s.marpPreview)
  const MarkdownPreviewComponent = getIdePanelMarkdownPreview()
  const isMarkdownFile = Boolean(file && !file.oversize && /\.(md|markdown)$/i.test(file.path))
  const isHtmlFile = Boolean(file && !file.oversize && /\.html?$/i.test(file.path))
  // Marp 文件：Markdown 源 +（路径 .marp.md 或 front-matter marp:true）。优先于普通 Markdown。
  const isMarpFile = Boolean(file && isMarkdownFile && isMarpSource(file.path, file.content))
  // 2026-12-05 图片浏览（人类裁决：打开图片直接渲染 img，不走 Monaco 二进制乱码 / oversize 空态）。
  // 变更档 20261205_模块8_IDE浏览图片.md。注意**不加 !file.oversize**——大图也要能看；
  // oversize 只是文本 readFile 的 2MB 限制，图片渲染只依赖路径。
  const isImageFile = Boolean(file && isImageFilePath(file.path))
  // 2026-12-05 PDF 只读浏览（人类裁决：打开 .pdf 直接渲染，不走 Monaco 二进制乱码 /
  // oversize 空态）。变更档 20261205_模块8_PDF浏览.md。同图片：不加 !file.oversize
  // （pdf 走 readFileBinary 二进制通路，不受 readFile 文本上限约束）。
  const isPdfFile = Boolean(file && isPdfFilePath(file.path))
  // 预览可用：Marp 自带渲染器（不依赖注入组件）；markdown 需宿主注入组件（旧挂点/旧 dist
  // 未注入 → 降级 Monaco 源码态）；HTML 用原生 iframe，不依赖任何注入组件。
  const previewAvailable = Boolean(isMarpFile || (isMarkdownFile && !isMarpFile && MarkdownPreviewComponent) || isHtmlFile)
  const showPreview = Boolean(
    (isMarpFile && marpPreview) ||
      (isMarkdownFile && !isMarpFile && markdownPreview && MarkdownPreviewComponent) ||
      (isHtmlFile && htmlPreview)
  )
  // HTML 预览内容源 = 磁盘 file:// 绝对路径（人类裁决：只反映已保存内容）。
  const htmlPreviewUrl = isHtmlFile && file ? toFileUrl(file.path) : null
  // 图片渲染源 = 磁盘 file:// 绝对路径（复用 toFileUrl；不复制其实现）。
  const imageSrc = isImageFile && file ? toFileUrl(file.path) : null
  const imageAlt = file ? file.path.split(/[\\/]/).pop() || file.path : ''
  // 切换文件 / 保存回写（hash 变化）→ 复位 img 错误态（不残留上一张图的降级提示）。
  useEffect(() => {
    setImageError(false)
  }, [file?.path, file?.hash])
  const handleTogglePreview = () => {
    // 按文件类型切换对应字段（独立 UI 态）；优先级 Marp → HTML → Markdown。
    if (isMarpFile) {
      idePanelStore.setMarpPreview(!marpPreview)
      return
    }
    if (isHtmlFile) {
      idePanelStore.setHtmlPreview(!htmlPreview)
      return
    }
    idePanelStore.setMarkdownPreview(!markdownPreview)
  }

  // 编辑器实例创建（每次容器挂载期一次）：选区监听（E4）+ 内容变更 dirty + Ctrl/Cmd+S
  // D-B6-B（2026-09-24）：EditorBody 由条件渲染（file && !oversize）控制——deps=[] 在
  // 「面板先开（file=null → EditorEmpty 分支）、文件后到」的常规路径下，loadMonaco
  // resolve 时 containerRef.current 仍 null → 早退且永不重跑 → Monaco 永不创建
  // （同款坑警示见 IdeTerminal.tsx 恒定容器注释）。deps 收紧为容器挂载态
  // （editorBodyMounted）：挂载态翻转时重跑创建 effect；非 oversize 文件间切换
  // mounted 恒真不重跑（保留「实例一次创建」性能意图——model 切换由下方 effect 承载）。
  // F21-E1：预览态不挂载 EditorBody（mounted 含 !showPreview）——预览/原始切换即
  // 容器挂载态翻转，编辑器按需卸载/重建（模块已缓存，重建代价低；viewState 不跨
  // 重建恢复，与「跨文件不恢复」语义一致）。
  const editorBodyMounted = Boolean(file && !file.oversize && !showPreview && !isImageFile && !isPdfFile)
  useEffect(() => {
    let disposed = false
    void loadMonaco().then((monaco) => {
      if (disposed || !containerRef.current) return
      const editor = monaco.editor.create(containerRef.current, {
        readOnly: true,
        automaticLayout: true,
        fontSize: 12,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        wordBasedSuggestions: 'off',
        lineNumbersMinChars: 3
      })
      editorRef.current = editor
      // 创建完成即应用当前锁态（E9）：gate effect 同步执行，若跑在编辑器异步
      // 创建完成前其 updateOptions 信号丢失 → 初始 readOnly:true 永驻（T14
      // Batch 4 对抗用例暴露的竞态窗口——IPC 快于 monaco 懒加载时输入被吞）
      editor.updateOptions({ readOnly: gateLockedRef.current || !fileRef.current })
      editor.onDidChangeCursorSelection((e) => {
        const start = Math.min(e.selection.startLineNumber, e.selection.endLineNumber)
        const end = Math.max(e.selection.startLineNumber, e.selection.endLineNumber)
        setSelection({ start, end })
      })
      editor.onDidChangeModelContent(() => {
        const current = fileRef.current
        setDirty(Boolean(current && editor.getValue() !== current.content))
      })
      editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
        const current = fileRef.current
        if (current && !current.oversize) {
          onSaveRef.current?.(current, editor.getValue())
        }
      })
      // D-B6-B 第二层：electron + motion 动画容器下 automaticLayout 的 ResizeObserver
      // 首布局回调可能丢失（容器尺寸此后不变 → RO 永不再触发 → 视图层渲染静默丢失，
      // model/layoutInfo 均正常而 view-lines 恒空——活测 fiber+layout() 实验实锤）。
      // create 后显式 layout 一次：确定性自愈，不依赖 RO 事件。
      editor.layout()
      // F21-E1 兜底首绑：预览→原始切换重挂载窗口下，文件切换 effect（deps=[file]）
      // 不因 showPreview 翻转重跑——editor 重建时若当前文件在场则立即绑 model，
      // 否则空 model 编辑器静默空白。与文件 effect 的换 model 分支协同：此处先绑，
      // 后续 file 变化照常走该 effect（modelPathRef 去重，无双绑）。
      const current = fileRef.current
      if (current && !current.oversize && modelPathRef.current !== current.path) {
        const model = monaco.editor.createModel(current.content)
        modelRef.current?.dispose()
        modelRef.current = model
        modelPathRef.current = current.path
        editor.setModel(model)
        setDirty(false)
        editor.layout()
      }
    }).catch(() => {
      // C3：失败已由 loader 状态机发布并渲染错误面（含重试入口），此处不再静默吞错
    })
    return () => {
      disposed = true
      editorRef.current?.dispose()
      editorRef.current = null
      modelRef.current?.dispose()
      modelRef.current = null
      modelPathRef.current = null
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editorBodyMounted])

  // 文件切换/内容刷写（E6 流式档：同文件内容变化保留 viewState——E2 语义）
  useEffect(() => {
    let cancelled = false
    void loadMonaco().then((monaco) => {
      if (cancelled || !editorRef.current) return
      const editor = editorRef.current
      if (!file) {
        editor.setModel(null)
        modelRef.current?.dispose()
        modelRef.current = null
        modelPathRef.current = null
        setDirty(false)
        return
      }
      if (modelPathRef.current !== file.path) {
        // 切文件：换 model（viewState 不跨文件恢复——Monaco 每文件独立）
        const model = monaco.editor.createModel(file.content)
        modelRef.current?.dispose()
        modelRef.current = model
        modelPathRef.current = file.path
        editor.setModel(model)
        setDirty(false)
        // D-B6-B 第二层：setModel 后显式 layout——RO 丢失窗口下视图渲染静默丢弃的自愈
        editor.layout()
      } else if (modelRef.current && modelRef.current.getValue() !== file.content) {
        // 同文件内容刷写（E6 流式 / 保存后回写）：E2 指纹闸门已保证只有真变化到达
        const state = editor.saveViewState()
        modelRef.current.setValue(file.content)
        if (state) editor.restoreViewState(state)
        setDirty(false)
        editor.layout()
      }
    }).catch(() => {
      // C3：加载失败由 loader 状态机统一发布错误面；本 effect 无编辑器可操作，直接返回
    })
    return () => {
      cancelled = true
    }
  }, [file])

  // E9 锁即归属：gate 切换 readOnly
  useEffect(() => {
    editorRef.current?.updateOptions({ readOnly: gateLocked || !file })
  }, [gateLocked, file])

  // E7.2 dirty 登记（人类裁决 O-3=A，2026-09-03）：dirty 缓冲注册进全局登记表，
  // sendMessage/launchAgent 前 saveAllDirty 顺序消费（T17 ④-5 硬门槛判据承载）。
  // 锁定（E9 readOnly 无编辑）/ oversize / 非 dirty 状态不登记。
  useEffect(() => {
    const path = file?.path
    if (!path || !dirty || file.oversize || gateLocked) {
      if (path) unregisterDirtySaver(path)
      return
    }
    registerDirtySaver(path, async () => {
      const editor = editorRef.current
      const current = fileRef.current
      if (!editor || !current || current.path !== path || current.oversize) return false
      const ok = await onSaveRef.current?.(current, editor.getValue())
      return ok === true
    })
    return () => unregisterDirtySaver(path)
  }, [dirty, file, gateLocked])

  // E5 reveal：revealLineInCenter + 行高亮 decoration（nonce 驱动，同 nonce 不重放；
  // D-B6-B 同族第三处时序：requestJump 同帧置 reveal（store 同步）而 file 经 reveal→
  // readFile IPC 异步后到 → nonce effect 首跑时 reveal.path !== file.path 早退，nonce
  // 不再变 → 行高亮永不出现。deps 增 file?.path：目标文件就位时重放一次（decoration
  // 覆盖式幂等；内容刷写 path 不变不重放，不破坏 E6 阅读位置）。
  const revealNonce = reveal?.nonce ?? 0
  useEffect(() => {
    if (!reveal || !file || reveal.path !== file.path) return
    let cancelled = false
    void loadMonaco().then((monaco) => {
      if (cancelled || !editorRef.current) return
      const editor = editorRef.current
      const line = Math.max(1, reveal.line ?? 1)
      // 行越界由 Monaco revealLineInCenter 自然 clamp（E5.1 降级语义）
      editor.revealLineInCenter(line)
      editor.setPosition({ lineNumber: line, column: 1 })
      const endLine = Math.max(line, reveal.lineEnd ?? line)
      editor.createDecorationsCollection([
        {
          range: new monaco.Range(line, 1, endLine, 1),
          options: { isWholeLine: true, className: IDE_REVEAL_LINE_CLASS }
        }
      ])
      // D-B6-B 第二层（reveal 面）：RO 丢失窗口下 decoration 注册后视图渲染同样
      // 静默挂起（活测实锤：decorBefore=0 → layout() 后=1）——显式 layout 自愈
      editor.layout()
    }).catch(() => {
      // C3：加载失败由 loader 状态机统一发布错误面；行高亮为增强面，降级缺失
    })
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revealNonce, file?.path])

  const handleQuote = () => {
    const current = fileRef.current
    if (!current || !selection || !editorRef.current) return
    const ref = buildLineRef(current.path, editorRef.current.getValue(), selection.start, selection.end)
    if (ref) onLineRefRef.current?.(ref)
  }

  const handleSave = () => {
    const current = fileRef.current
    if (!current || !editorRef.current) return
    onSaveRef.current?.(current, editorRef.current.getValue())
  }

  return (
    <EditorPaneContainer data-testid="ide-panel-editor" data-maximized={maximized ? 'true' : 'false'}>
      <EditorToolbar data-testid="ide-panel-editor-toolbar" data-path={file?.path ?? ''}>
        <PathText title={file?.path ?? ''}>{file?.path ?? t('agent.idePanel.editorEmpty')}</PathText>
        {file?.oversize && !isImageFile && <OversizeTag data-testid="ide-panel-editor-oversize-tag">{t('agent.idePanel.editorOversize')}</OversizeTag>}
        {selection && file && !file.oversize && !showPreview && !isImageFile && !isPdfFile && (
          <QuoteButton data-testid="ide-panel-quote-selection" onClick={handleQuote} title={t('agent.idePanel.quoteSelection')}>
            <Quote size={12} />
            <span>{selection.start === selection.end ? `L${selection.start}` : `L${selection.start}-${selection.end}`}</span>
          </QuoteButton>
        )}
        {dirty && !gateLocked && !file?.oversize && !showPreview && !isImageFile && !isPdfFile && (
          <SaveButton data-testid="ide-panel-editor-save" onClick={handleSave}>
            <FileCode2 size={12} />
            <span>{t('agent.idePanel.editorSave')}</span>
          </SaveButton>
        )}
        {/* F21-R5（2026-10-06 人类裁决）：锁定 tag 去文字化——icon-only 色点（title
            承载语义），消除与顶部状态条灯牌的文字级二重呈现；E9 readOnly 视觉
            提示保留。字面 title——模块8 可写范围不含 cherry i18n 资源（C6/E12 先例）。 */}
        {gateLocked && (
          <LockTag data-testid="ide-panel-editor-locked" title="agent 运行中（编辑锁定）">
            <Lock size={11} />
          </LockTag>
        )}
        {/* C6 降级标签（f13 T9-A.3）：worker 构造失败 → 无 worker 模式提示。
            字面中文文案——cherry 侧 i18n 资源文件不在本模块可写范围内，新增 key 会渲染裸 key。 */}
        {monacoLoad.workerDegraded && (
          <DegradedTag data-testid="ide-panel-editor-worker-degraded" title={monacoLoad.error ?? ''}>
            worker 降级：diff 主线程计算
          </DegradedTag>
        )}
        {/* F21-E1（CP2 定稿）：预览/原始切换——仅 markdown 文件 + 组件已注入时渲染
            （MaximizeButton 同族风格）。字面中文文案——同上方 C6/E12 先例（模块8 可写
            范围不含 cherry i18n 资源文件）。 */}
        {previewAvailable && !isImageFile && !isPdfFile && (
          <PreviewToggleButton
            data-testid="ide-panel-editor-preview-toggle"
            data-preview={showPreview ? 'true' : 'false'}
            onClick={handleTogglePreview}
            title={showPreview ? '查看原始文本' : '查看渲染预览'}
            aria-label={showPreview ? '查看原始文本' : '查看渲染预览'}>
            {showPreview ? <Code size={12} /> : <Eye size={12} />}
          </PreviewToggleButton>
        )}
        {/* E12（f13 T9-F.2）：最大化到整个 IDE 面板 / 还原。字面中文文案——cherry 侧
            i18n 资源文件不在本模块可写范围内（同上方 C6 降级标签先例）。 */}
        {onToggleMaximize && (
          <MaximizeButton
            data-testid="ide-panel-editor-maximize"
            data-maximized={maximized ? 'true' : 'false'}
            onClick={onToggleMaximize}
            title={maximized ? '还原编辑器' : '最大化编辑器'}
            aria-label={maximized ? '还原编辑器' : '最大化编辑器'}>
            {maximized ? <Minimize2 size={12} /> : <Maximize2 size={12} />}
          </MaximizeButton>
        )}
        {/* fs1：全屏到整个 Electron 窗口 / 退出（紧邻最大化按钮；退出按钮在编辑器 toolbar
            保留——全屏时 PanelHeader 等隐藏，此为可达退出入口。字面中文文案——同 C6/E12 先例）。 */}
        {onToggleFullscreen && (
          <FullscreenButton
            data-testid="ide-panel-editor-fullscreen"
            data-fullscreen={fullscreen ? 'true' : 'false'}
            onClick={onToggleFullscreen}
            title={fullscreen ? '退出全屏编辑器' : '全屏编辑器'}
            aria-label={fullscreen ? '退出全屏编辑器' : '全屏编辑器'}>
            {fullscreen ? <Shrink size={12} /> : <Expand size={12} />}
          </FullscreenButton>
        )}
      </EditorToolbar>
      {/* F21-E1/2026-12-05：预览体优先于 monaco error 面——markdown/HTML 渲染不依赖
          monaco，加载失败（含 L1/L2 自愈窗口）时预览照常可读；切回原始态即见错误面 + 重试。
          HTML 分支先行（原生 iframe，与 markdown 渲染载体完全分离）。 */}
      {file && isImageFile ? (
        <ImagePreviewBody data-testid="ide-panel-image-preview-body">
          {imageError || !imageSrc ? (
            <ImagePreviewError data-testid="ide-panel-image-preview-error">
              无法预览此图片（文件不存在或路径无效）
            </ImagePreviewError>
          ) : (
            <ImagePreviewImg
              key={`${file.path}:${file.hash}`}
              data-testid="ide-panel-image-preview"
              src={imageSrc}
              alt={imageAlt}
              onError={() => setImageError(true)}
            />
          )}
        </ImagePreviewBody>
      ) : file && isPdfFile && !file.oversize ? (
        <PdfViewer file={file} />
      ) : file && isMarpFile && showPreview ? (
        // 2026-12-07 Marp 幻灯片预览（优先于 HTML/Markdown 分支；切原始态回 Monaco 源码）。
        <MarpPreview file={file} />
      ) : file && !file.oversize && showPreview ? (
        isHtmlFile ? (
          <PreviewBody data-testid="ide-panel-editor-preview">
            {htmlPreviewUrl ? (
              <HtmlPreviewFrame
                key={`${file.path}:${file.hash}`}
                data-testid="ide-panel-html-preview-frame"
                src={htmlPreviewUrl}
                title={file.path || 'HTML 预览'}
                sandbox="allow-scripts allow-forms allow-modals allow-popups"
              />
            ) : null}
          </PreviewBody>
        ) : MarkdownPreviewComponent ? (
          <PreviewBody data-testid="ide-panel-editor-preview">
            {/* F21 R15A（2026-10-11）：filePath 透传——预览侧区分换文件/同文件流式刷新
                （首开解析延后策略的判定键；见 MarkdownPreview.tsx R15A 段）。 */}
            <MarkdownPreviewComponent content={file.content} filePath={file.path} />
          </PreviewBody>
        ) : null
      ) : monacoLoad.status === 'error' ? (
        <EditorEmpty data-testid="ide-panel-editor-load-error">
          <LoadErrorBox>
            <span>Monaco 编辑器加载失败</span>
            <LoadErrorDetail>{monacoLoad.error}</LoadErrorDetail>
            <RetryButton data-testid="ide-panel-editor-load-retry" onClick={handleMonacoRetry}>
              重试（整页刷新）
            </RetryButton>
          </LoadErrorBox>
        </EditorEmpty>
      ) : file && !file.oversize ? (
        <EditorBody ref={containerRef} data-testid="ide-panel-editor-body" />
      ) : (
        <EditorEmpty data-testid="ide-panel-editor-empty">
          {file ? t('agent.idePanel.editorOversizeBody') : t('agent.idePanel.editorEmptyBody')}
        </EditorEmpty>
      )}
    </EditorPaneContainer>
  )
}

const EditorPaneContainer = styled.div`
  display: flex;
  flex-direction: column;
  flex: 2;
  min-height: 120px;
  border-bottom: 0.5px solid var(--color-border);
`

const EditorToolbar = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-bottom: 0.5px solid var(--color-border);
  flex-shrink: 0;
`

const PathText = styled.span`
  flex: 1;
  min-width: 0;
  font-size: 11px;
  color: var(--color-text-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

const OversizeTag = styled.span`
  font-size: 10px;
  color: #d97706;
  flex-shrink: 0;
`

const QuoteButton = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: 1px solid var(--color-primary);
  border-radius: 4px;
  background: transparent;
  color: var(--color-primary);
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
  flex-shrink: 0;
`

const SaveButton = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
  flex-shrink: 0;
`

/** F21-R5：icon-only 锁定色点（去文字化——语义进 title）。 */
const LockTag = styled.span`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #d97706;
  border: 1px dashed rgba(217, 119, 6, 0.5);
  border-radius: 4px;
  padding: 1px 3px;
  flex-shrink: 0;
`

const EditorBody = styled.div`
  flex: 1;
  min-height: 0;
`

const EditorEmpty = styled.div`
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-3, var(--color-text-2));
  font-size: 12px;
`

const LoadErrorBox = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 12px;
`

const LoadErrorDetail = styled.span`
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
  max-width: 360px;
  word-break: break-all;
`

const RetryButton = styled.button`
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--color-primary);
  border-radius: 4px;
  background: transparent;
  color: var(--color-primary);
  font-size: 11px;
  padding: 2px 12px;
  cursor: pointer;
`

const DegradedTag = styled.span`
  font-size: 10px;
  color: #d97706;
  border: 1px dashed rgba(217, 119, 6, 0.5);
  border-radius: 4px;
  padding: 1px 6px;
  flex-shrink: 0;
`

/** E12：最大化/还原按钮（工具栏右端小按钮，与 Quote/Save 同族风格）。 */
const MaximizeButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  padding: 2px 4px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

/** fs1：全屏/退出按钮（MaximizeButton 同族风格，紧邻最大化按钮）。 */
const FullscreenButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  padding: 2px 4px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

/** F21-E1：预览/原始切换按钮（MaximizeButton 左邻、同族风格）。 */
const PreviewToggleButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  padding: 2px 4px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

/** F21-E1：预览体容器（可滚动；排版样式由注入组件自带 .markdown 类承载——cherry 全局）。 */
const PreviewBody = styled.div`
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 12px 16px;
`

/** 2026-12-05：HTML 预览 iframe（铺满预览容器——width/height 100%、无边框；
 *  沙箱由调用侧 sandbox 属性承载，本样式不涉安全语义）。 */
const HtmlPreviewFrame = styled.iframe`
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
  background: var(--color-background);
`

/** 2026-12-05：图片预览体（flex 居中、可滚动；图片可直接查看）。 */
const ImagePreviewBody = styled.div`
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: auto;
  padding: 12px;
  background: var(--color-background);
`

/** 2026-12-05：图片本体（等比缩放，不超出容器）。 */
const ImagePreviewImg = styled.img`
  display: block;
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
`

/** 2026-12-05：图片加载失败降级提示（不白屏）。 */
const ImagePreviewError = styled.div`
  color: var(--color-text-2);
  font-size: 12px;
`
