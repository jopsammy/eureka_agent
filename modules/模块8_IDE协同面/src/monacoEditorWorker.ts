/**
 * Monaco editor worker 入口（S4.5 T14 Batch 3）。
 *
 * 为什么需要本文件：rolldown-vite 对「裸包说明符 + ?worker 查询」不剥离查询
 * 直接 resolve（实证 import-analysis 期 Failed to resolve）——相对路径 +
 * ?worker 是 Vite 核心特性（仓内先例：workers/shiki-stream.worker?worker）。
 * 本文件作为 worker 打包入口，内部加载 monaco 官方 worker 实现。
 */
import 'monaco-editor/editor/editor.worker.js'
