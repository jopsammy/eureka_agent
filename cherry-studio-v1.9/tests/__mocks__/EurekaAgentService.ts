// F17 R5 B1（2026-10-06）主进程测试替身出口——§4.9 规范做法：rolldown-vite 下本地模块
// vi.mock 拦截失效（vitest 3.2.4 实测，b1 探针 _probe*.log），vitest.config main project
// alias 将 SessionMessageService.ts 的 './EurekaAgentService' 指向本文件。
//
// 透明性纪律（防劣化）：默认导出真实实现与真实模块恒等（同一 class 引用）；
// 仅当测试经 vi.hoisted 预置 globalThis.__F17_M7_EUREKA_CTOR__（替换构造器）时切替身。
// 现有使用方零感知：未注入替换的测试行为与直连真实模块完全一致。
export * from '../../src/main/services/agents/services/EurekaAgentService'
import RealEurekaAgentService from '../../src/main/services/agents/services/EurekaAgentService'

const substitute = (globalThis as { __F17_M7_EUREKA_CTOR__?: unknown }).__F17_M7_EUREKA_CTOR__
export default (substitute ?? RealEurekaAgentService) as typeof RealEurekaAgentService
