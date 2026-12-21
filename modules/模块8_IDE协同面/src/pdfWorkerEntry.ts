/**
 * pdfjs worker 入口（2026-12-05）。
 *
 * 为什么需要本文件：镜像 monacoEditorWorker.ts 的接线原因——rolldown-vite 对
 * 「裸包说明符 + ?worker 查询」不剥离查询直接 resolve（import-analysis 期
 * Failed to resolve）。相对路径 + `?worker&inline` 是 Vite 核心特性；本文件作为
 * worker 打包入口，内部加载 pdfjs 官方 worker 实现，实例仍由 pdfjsLoader 按需构造。
 */
import 'pdfjs-dist/build/pdf.worker.mjs'
