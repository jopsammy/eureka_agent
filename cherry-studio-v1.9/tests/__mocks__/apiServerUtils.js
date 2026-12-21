import { vi } from 'vitest';
// rolldown-vite 下 vi.mock('@main/apiServer/utils') 别名路径拦截失效（AGENTS.md §4.9，
// F20 批 3 实证：真实 utils 经 ReduxService→WindowService→ThemeService→ConfigManager
// 链拉入模块图并炸 "this.store.get is not a function"）。改由 vitest.config.ts main
// project 的 resolve.alias 直钉本替身（与 '@logger' 同法）。src/main 内唯一消费者是
// EurekaAgentService（:45 import，:1000 await 调用），全测试族统一期望空 providers。
export const getAvailableProviders = vi.fn(async () => []);
