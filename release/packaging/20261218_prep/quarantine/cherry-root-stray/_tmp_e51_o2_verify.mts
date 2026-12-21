// E51-c / E61 O-2 断言级验证（临时脚本，验证后即删，不入库）
// 对端：electron.vite.config.ts 渲染层 Vite 口求值（已改为 portSpectrum.resolvePort('vite')）
// 验证矩阵覆盖：裸 env / 专用 env / 谱偏移 / self_iteration（O-2 病根场景）/ suffix / 优先级
import { resolvePort } from './src/main/apiServer/portSpectrum'

// 旧内联表达式（E51-c 修前形态，作行为差对照）
const legacyExpr = () =>
  Number(process.env.EUREKA_VITE_PORT ?? 5173 + Number(process.env.EUREKA_SPECTRUM_OFFSET ?? 0))

let failures = 0
const check = (label: string, env: Record<string, string | undefined>, expected: number, legacyExpect?: number) => {
  for (const k of ['EUREKA_VITE_PORT', 'EUREKA_SPECTRUM_OFFSET', 'EUREKA_SELF_ITERATION', 'EUREKA_SELF_ITERATION_SUFFIX']) {
    if (env[k] === undefined) delete process.env[k]
    else process.env[k] = env[k] as string
  }
  const got = resolvePort('vite')
  const legacy = legacyExpr()
  const ok = got === expected
  if (!ok) failures++
  console.log(
    `${ok ? 'PASS' : 'FAIL'} | ${label} | resolvePort('vite')=${got} (expect ${expected}) | 旧内联表达式=${legacy}${legacyExpect !== undefined ? ` (旧 expect ${legacyExpect})` : ''}`
  )
}

// 1. 裸 env：主谱基口
check('裸 env', {}, 5173, 5173)
// 2. 专用 env 优先
check('EUREKA_VITE_PORT=6000', { EUREKA_VITE_PORT: '6000' }, 6000, 6000)
// 3. 谱整体偏移
check('EUREKA_SPECTRUM_OFFSET=100', { EUREKA_SPECTRUM_OFFSET: '100' }, 5173 + 100, 5173 + 100)
// 4. O-2 病根场景：自迭代模式（裸 env + EUREKA_SELF_ITERATION=1）
//    主进程侧口 = 20000 + 0*100 偏移；旧 Vite 内联表达式不认该模式停在 5173（断链）
check('O-2 病根：EUREKA_SELF_ITERATION=1', { EUREKA_SELF_ITERATION: '1' }, 5173 + 20000, 5173)
// 5. 自迭代 + suffix
check('EUREKA_SELF_ITERATION=1 + SUFFIX=3', { EUREKA_SELF_ITERATION: '1', EUREKA_SELF_ITERATION_SUFFIX: '3' }, 5173 + 20000 + 300, 5173)
// 6. 专用 env 优先于偏移
check('EUREKA_VITE_PORT=6000 + OFFSET=100（专用 env 胜出）', { EUREKA_VITE_PORT: '6000', EUREKA_SPECTRUM_OFFSET: '100' }, 6000, 6000)

console.log(failures === 0 ? 'ALL PASS（6/6）' : `FAILED（${failures}）`)
process.exit(failures === 0 ? 0 : 1)
