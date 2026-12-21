/**
 * Runtime 模块导出
 * 专注于运行时插件化AI调用处理
 */
// 主要的运行时执行器
export { RuntimeExecutor } from './executor';
import { extensionRegistry } from '../providers';
import { RuntimeExecutor } from './executor';
/**
 * 创建运行时执行器 - 支持类型安全的已知provider
 * 自动确保 provider 已初始化
 */
export async function createExecutor(providerId, options, plugins) {
    if (!extensionRegistry.has(providerId)) {
        throw new Error(`Provider extension "${providerId}" not registered`);
    }
    const provider = await extensionRegistry.createProvider(providerId, options || {});
    // Extract model resolver from variant's resolveModel declaration (type-safe at extension level)
    const resolver = extensionRegistry.getModelResolver(providerId);
    const modelResolver = resolver ? (modelId) => resolver(provider, modelId) : undefined;
    return RuntimeExecutor.create(providerId, provider, options, plugins, modelResolver);
}
/**
 * 直接流式文本生成
 */
export async function streamText(providerId, options, params, plugins) {
    const executor = await createExecutor(providerId, options, plugins);
    return executor.streamText(params);
}
/**
 * 直接生成文本
 */
export async function generateText(providerId, options, params, plugins) {
    const executor = await createExecutor(providerId, options, plugins);
    return executor.generateText(params);
}
/**
 * 直接生成图像 - 支持middlewares
 */
export async function generateImage(providerId, options, params, plugins) {
    const executor = await createExecutor(providerId, options, plugins);
    return executor.generateImage(params);
}
/**
 * 直接批量嵌入文本
 * AI SDK v6 只有 embedMany，没有 embed
 */
export async function embedMany(providerId, options, params, plugins) {
    const executor = await createExecutor(providerId, options, plugins);
    return executor.embedMany(params);
}
/**
 * 创建 OpenAI Compatible 执行器
 */
export async function createOpenAICompatibleExecutor(options, plugins) {
    const provider = await extensionRegistry.createProvider('openai-compatible', options);
    return RuntimeExecutor.createOpenAICompatible(provider, options, plugins);
}
// === Agent 功能预留 ===
// 未来将在 ../agents/ 文件夹中添加：
// - AgentExecutor.ts
// - WorkflowManager.ts
// - ConversationManager.ts
// 并在此处导出相关API
