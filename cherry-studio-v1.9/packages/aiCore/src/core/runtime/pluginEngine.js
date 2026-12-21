import { wrapLanguageModel } from 'ai';
import { ModelResolutionError, RecursiveDepthError } from '../errors';
import { createContext, PluginManager } from '../plugins';
/**
 * 插件增强的 AI 客户端
 * 专注于插件处理，不暴露用户API
 */
export class PluginEngine {
    providerId;
    /**
     * Plugin storage with explicit any/any generics
     *
     * SAFETY: Plugins are contravariant in TParams and covariant in TResult.
     * The cast to AiPlugin<TParams, TResult>[] in PluginManager is safe due to variance rules:
     * - A plugin accepting any params (TParams = any) can handle specific params
     * - A plugin returning any result (TResult = any) can be used as any specific result type
     *
     * Using AiPlugin<any, any> instead of AiPlugin preserves generic type information
     * and makes the variance relationship explicit for type checking.
     */
    basePlugins = [];
    constructor(providerId, plugins = []) {
        this.providerId = providerId;
        this.basePlugins = plugins;
    }
    /**
     * 添加插件
     */
    use(plugin) {
        this.basePlugins.push(plugin);
        return this;
    }
    /**
     * 批量添加插件
     */
    usePlugins(plugins) {
        this.basePlugins.push(...plugins);
        return this;
    }
    /**
     * 移除插件
     */
    removePlugin(pluginName) {
        this.basePlugins = this.basePlugins.filter((p) => p.name !== pluginName);
        return this;
    }
    /**
     * 获取插件统计
     */
    getPluginStats() {
        // 创建临时 manager 来获取统计信息
        const tempManager = new PluginManager(this.basePlugins);
        return tempManager.getStats();
    }
    /**
     * 获取所有插件
     */
    getPlugins() {
        return [...this.basePlugins];
    }
    /**
     * 执行带插件的操作（非流式）
     * 提供给AiExecutor使用
     */
    async executeWithPlugins(methodName, params, executor, _context) {
        // 统一处理模型解析
        let resolvedModel;
        let modelId;
        const { model } = params;
        if (typeof model === 'string') {
            // 字符串：需要通过插件解析
            modelId = model;
        }
        else {
            // 模型对象：直接使用
            resolvedModel = model;
            modelId = model.modelId;
        }
        // 创建类型安全的 context
        const context = _context ?? createContext(this.providerId, model, params);
        // ✅ 创建类型化的 manager（逆变安全）
        const manager = new PluginManager(this.basePlugins);
        // ✅ 递归调用泛型化，增加深度限制
        context.recursiveCall = async (newParams) => {
            if (context.recursiveDepth >= context.maxRecursiveDepth) {
                throw new RecursiveDepthError(context.requestId, context.recursiveDepth, context.maxRecursiveDepth);
            }
            const previousDepth = context.recursiveDepth;
            const wasRecursive = context.isRecursiveCall;
            try {
                context.recursiveDepth = previousDepth + 1;
                context.isRecursiveCall = true;
                return (await this.executeWithPlugins(methodName, { ...params, ...newParams }, executor, context));
            }
            finally {
                // ✅ finally 确保状态恢复
                context.recursiveDepth = previousDepth;
                context.isRecursiveCall = wasRecursive;
            }
        };
        try {
            // 0. 配置上下文
            await manager.executeConfigureContext(context);
            // 1. 触发请求开始事件
            await manager.executeParallel('onRequestStart', context);
            // 2. 解析模型（如果是字符串）
            if (typeof model === 'string') {
                const resolved = await manager.executeFirst('resolveModel', modelId, context);
                if (!resolved) {
                    throw new ModelResolutionError(modelId, this.providerId);
                }
                resolvedModel = resolved;
            }
            if (!resolvedModel) {
                throw new ModelResolutionError(modelId, this.providerId);
            }
            // 2.5 统一应用 context.middlewares（由各插件在 configureContext 阶段写入）
            if (context.middlewares && context.middlewares.length > 0) {
                resolvedModel = wrapLanguageModel({
                    model: resolvedModel,
                    middleware: context.middlewares
                });
            }
            // 3. 转换请求参数
            const transformedParams = await manager.executeTransformParams(params, context);
            // 4. 执行具体的 API 调用
            const result = await executor(resolvedModel, transformedParams);
            // 5. 转换结果（对于非流式调用）
            const transformedResult = await manager.executeTransformResult(result, context);
            // 6. 触发完成事件
            await manager.executeParallel('onRequestEnd', context, transformedResult);
            return transformedResult;
        }
        catch (error) {
            // 7. 触发错误事件
            await manager.executeParallel('onError', context, undefined, error);
            throw error;
        }
    }
    /**
     * 执行带插件的图像生成操作
     * 提供给AiExecutor使用
     */
    async executeImageWithPlugins(methodName, params, executor, _context) {
        // 统一处理模型解析
        let resolvedModel;
        let modelId;
        const { model } = params;
        if (typeof model === 'string') {
            // 字符串：需要通过插件解析
            modelId = model;
        }
        else {
            // 模型对象：直接使用
            resolvedModel = model;
            modelId = model.modelId;
        }
        // 创建类型安全的 context
        const context = _context ?? createContext(this.providerId, model, params);
        // ✅ 创建类型化的 manager（逆变安全）
        const manager = new PluginManager(this.basePlugins);
        // ✅ 递归调用泛型化，增加深度限制
        context.recursiveCall = async (newParams) => {
            if (context.recursiveDepth >= context.maxRecursiveDepth) {
                throw new RecursiveDepthError(context.requestId, context.recursiveDepth, context.maxRecursiveDepth);
            }
            const previousDepth = context.recursiveDepth;
            const wasRecursive = context.isRecursiveCall;
            try {
                context.recursiveDepth = previousDepth + 1;
                context.isRecursiveCall = true;
                return (await this.executeImageWithPlugins(methodName, { ...params, ...newParams }, executor, context));
            }
            finally {
                // ✅ finally 确保状态恢复
                context.recursiveDepth = previousDepth;
                context.isRecursiveCall = wasRecursive;
            }
        };
        try {
            // 0. 配置上下文
            await manager.executeConfigureContext(context);
            // 1. 触发请求开始事件
            await manager.executeParallel('onRequestStart', context);
            // 2. 解析模型（如果是字符串）
            if (typeof model === 'string') {
                const resolved = await manager.executeFirst('resolveModel', modelId, context);
                if (!resolved) {
                    throw new ModelResolutionError(modelId, this.providerId);
                }
                resolvedModel = resolved;
            }
            if (!resolvedModel) {
                throw new ModelResolutionError(modelId, this.providerId);
            }
            // 3. 转换请求参数
            const transformedParams = await manager.executeTransformParams(params, context);
            // 4. 执行具体的 API 调用
            const result = await executor(resolvedModel, transformedParams);
            // 5. 转换结果
            const transformedResult = await manager.executeTransformResult(result, context);
            // 6. 触发完成事件
            await manager.executeParallel('onRequestEnd', context, transformedResult);
            return transformedResult;
        }
        catch (error) {
            // 7. 触发错误事件
            await manager.executeParallel('onError', context, undefined, error);
            throw error;
        }
    }
    /**
     * 执行流式调用的通用逻辑（支持流转换器）
     * 提供给AiExecutor使用
     */
    async executeStreamWithPlugins(methodName, params, executor, _context) {
        // 统一处理模型解析
        let resolvedModel;
        let modelId;
        const { model } = params;
        if (typeof model === 'string') {
            // 字符串：需要通过插件解析
            modelId = model;
        }
        else {
            // 模型对象：直接使用
            resolvedModel = model;
            modelId = model.modelId;
        }
        // 创建类型安全的 context
        const context = _context ?? createContext(this.providerId, model, params);
        // ✅ 创建类型化的 manager（逆变安全）
        const manager = new PluginManager(this.basePlugins);
        // ✅ 递归调用泛型化，增加深度限制
        context.recursiveCall = async (newParams) => {
            if (context.recursiveDepth >= context.maxRecursiveDepth) {
                throw new RecursiveDepthError(context.requestId, context.recursiveDepth, context.maxRecursiveDepth);
            }
            const previousDepth = context.recursiveDepth;
            const wasRecursive = context.isRecursiveCall;
            try {
                context.recursiveDepth = previousDepth + 1;
                context.isRecursiveCall = true;
                return (await this.executeStreamWithPlugins(methodName, { ...params, ...newParams }, executor, context));
            }
            finally {
                // ✅ finally 确保状态恢复
                context.recursiveDepth = previousDepth;
                context.isRecursiveCall = wasRecursive;
            }
        };
        try {
            // 0. 配置上下文
            await manager.executeConfigureContext(context);
            // 1. 触发请求开始事件
            await manager.executeParallel('onRequestStart', context);
            // 2. 解析模型（如果是字符串）
            if (typeof model === 'string') {
                const resolved = await manager.executeFirst('resolveModel', modelId, context);
                if (!resolved) {
                    throw new ModelResolutionError(modelId, this.providerId);
                }
                resolvedModel = resolved;
                // 更新 context.model 为已解析的 LanguageModel 实例
                // 后续 plugin（如 providerToolPlugin）需要 model.provider 来识别聚合供应商的协议
                context.model = resolvedModel;
            }
            if (!resolvedModel) {
                throw new ModelResolutionError(modelId, this.providerId);
            }
            // 2.5 应用 context.middlewares 到模型
            if (context.middlewares && context.middlewares.length > 0) {
                if (typeof resolvedModel === 'string') {
                    throw new Error(`Model must be resolved before applying middlewares, got string: ${resolvedModel}`);
                }
                resolvedModel = wrapLanguageModel({
                    model: resolvedModel,
                    middleware: context.middlewares
                });
            }
            // 3. 转换请求参数
            const transformedParams = await manager.executeTransformParams(params, context);
            // 4. 收集流转换器
            const streamTransforms = manager.collectStreamTransforms(transformedParams, context);
            // 5. 执行流式 API 调用
            const result = executor(resolvedModel, transformedParams, streamTransforms);
            const transformedResult = await manager.executeTransformResult(result, context);
            // 6. 触发完成事件（注意：对于流式调用，这里触发的是开始流式响应的事件）
            await manager.executeParallel('onRequestEnd', context, transformedResult);
            return transformedResult;
        }
        catch (error) {
            // 7. 触发错误事件
            await manager.executeParallel('onError', context, undefined, error);
            throw error;
        }
    }
}
