import './assets/styles/index.css'
import './assets/styles/tailwind.css'
import '@ant-design/v5-patch-for-react-19'

import { createRoot } from 'react-dom/client'

import App from './App'
import { installDevMeasureGuard } from './devMeasureGuard'

// dev-only：React 19 dev 组件级性能埋点的有界缓冲守卫（防 performance.measure 无界累积
// 导致的渲染进程 OOM）。生产构建不含该埋点，故守卫仅在 DEV 装载。
// 变更文档：.trae/documents/20260914_模块0_OOM消融测量方法修复.md
if (import.meta.env.DEV) {
  installDevMeasureGuard()
}

const root = createRoot(document.getElementById('root') as HTMLElement)
root.render(<App />)
