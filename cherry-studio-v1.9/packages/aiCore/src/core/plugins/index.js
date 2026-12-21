// 插件管理器
export { PluginManager } from './manager';
// 工具函数
export function createContext(providerId, model, originalParams) {
    return {
        providerId,
        model,
        originalParams,
        metadata: {},
        startTime: Date.now(),
        requestId: `${providerId}-${typeof model === 'string' ? model : model?.modelId}-${Date.now()}-${Math.random().toString(36).slice(2)}`,
        isRecursiveCall: false,
        recursiveDepth: 0, // 初始化递归深度为 0
        maxRecursiveDepth: 10, // 默认最大递归深度为 10
        extensions: new Map(),
        middlewares: [],
        // 占位递归调用函数，实际使用时会被 PluginEngine 替换
        recursiveCall: () => Promise.resolve(null)
    };
}
// 实现
export function definePlugin(plugin) {
    return plugin;
}
