/**
 * Extension Registry
 * 管理所有 Provider Extensions 的注册、查询和实例化
 */
import { ProviderCreationError } from './utils';
/**
 * Provider Extension 注册表
 *
 * 职责:
 * - 注册和管理 Provider Extensions
 * - 根据 ID 查找对应的 Extension
 * - 创建并注册 provider 实例（包括变体）
 *
 * @example
 * ```typescript
 * import { extensionRegistry } from '@cherrystudio/ai-core/provider'
 * import { OpenAIExtension } from './extensions/openai'
 *
 * // 注册 extension
 * extensionRegistry.register(OpenAIExtension)
 *
 * // 批量注册
 * extensionRegistry.registerAll([
 *   OpenAIExtension,
 *   AzureExtension,
 *   AnthropicExtension
 * ])
 *
 * // 创建并注册 provider 实例
 * await extensionRegistry.createAndRegisterProvider('openai', {
 *   apiKey: 'sk-xxx'
 * })
 * ```
 */
export class ExtensionRegistry {
    /** Extension 存储: name -> Extension */
    extensions = new Map();
    /** 别名映射: alias -> name */
    aliasMap = new Map();
    /**
     * 注册单个 Extension
     * 支持链式调用
     */
    register(extension) {
        const { name, aliases, variants } = extension.config;
        // Idempotent: skip if already registered (supports HMR / re-import)
        if (this.extensions.has(name)) {
            return this;
        }
        this.extensions.set(name, extension);
        if (aliases) {
            for (const alias of aliases) {
                if (this.aliasMap.has(alias)) {
                    throw new Error(`Provider alias "${alias}" is already registered for "${this.aliasMap.get(alias)}"`);
                }
                this.aliasMap.set(alias, name);
            }
        }
        if (variants) {
            for (const variant of variants) {
                const variantId = `${name}-${variant.suffix}`;
                if (this.aliasMap.has(variantId)) {
                    throw new Error(`Provider variant ID "${variantId}" is already registered for "${this.aliasMap.get(variantId)}"`);
                }
                this.aliasMap.set(variantId, name);
            }
        }
        return this;
    }
    /**
     * 批量注册 Extensions
     * 支持 readonly 数组（用于 as const 数组）
     */
    registerAll(extensions) {
        for (const ext of extensions) {
            this.register(ext);
        }
        return this;
    }
    /**
     * 取消注册 Extension
     */
    unregister(name) {
        const extension = this.extensions.get(name);
        if (!extension) {
            return false;
        }
        extension.clearCache();
        this.extensions.delete(name);
        if (extension.config.aliases) {
            for (const alias of extension.config.aliases) {
                this.aliasMap.delete(alias);
            }
        }
        if (extension.config.variants) {
            for (const variant of extension.config.variants) {
                this.aliasMap.delete(`${name}-${variant.suffix}`);
            }
        }
        return true;
    }
    /**
     * 获取 Extension（支持别名）
     */
    get(id) {
        if (this.extensions.has(id)) {
            return this.extensions.get(id);
        }
        const realName = this.aliasMap.get(id);
        if (realName) {
            return this.extensions.get(realName);
        }
        return undefined;
    }
    /**
     * 获取 Extension
     *
     * @param id - Provider ID（必须是 RegisteredProviderId）
     * @returns Extension 或 undefined
     *
     * @example
     * ```typescript
     * const ext = extensionRegistry.getTyped('openai')
     * if (ext) {
     *   const provider = await ext.createProvider({
     *     apiKey: 'sk-...'
     *   })
     * }
     * ```
     */
    getTyped(id) {
        return this.get(id);
    }
    /**
     * 检查 Extension 是否已注册
     */
    has(id) {
        return this.extensions.has(id) || this.aliasMap.has(id);
    }
    /**
     * 获取所有已注册的 Extension
     */
    getAll() {
        return Array.from(this.extensions.values());
    }
    /**
     * 获取所有已注册的 provider IDs（包含变体）
     * 返回类型安全的 RegisteredProviderId 数组，自动去重
     */
    getAllProviderIds() {
        const ids = new Set();
        for (const extension of this.extensions.values()) {
            for (const id of extension.getProviderIds()) {
                ids.add(id);
            }
        }
        // oxlint-disable-next-line typescript/no-unnecessary-type-assertion
        return Array.from(ids);
    }
    /**
     * 根据 base ID + mode 解析到完整的 provider ID
     *
     * 支持别名：如果 baseId 是别名，会先解析到规范 ID
     *
     * @param baseId - 基础 provider ID（可以是别名）
     * @param mode - 模式（如 'chat', 'responses'）
     * @returns 完整的 provider ID，如果无法解析则返回 null
     *
     * @example
     * ```typescript
     * resolveProviderIdWithMode('openai', 'chat')        // → 'openai-chat'
     * resolveProviderIdWithMode('azure', 'responses')    // → 'azure-responses'
     * resolveProviderIdWithMode('gemini', 'chat')        // → null (google 没有 chat 变体)
     * resolveProviderIdWithMode('openai')                // → 'openai' (没有 mode)
     * ```
     */
    resolveProviderIdWithMode(baseId, mode) {
        // 如果没有 mode，直接返回解析后的 ID
        if (!mode) {
            const extension = this.get(baseId);
            return extension ? extension.config.name : null;
        }
        // 获取 extension（支持别名）
        const extension = this.get(baseId);
        if (!extension) {
            return null;
        }
        // 检查是否有对应的变体
        if (!extension.config.variants) {
            return null;
        }
        // 查找匹配的变体
        const variant = extension.config.variants.find((v) => v.suffix === mode);
        if (!variant) {
            return null;
        }
        // 返回变体 ID: ${name}-${suffix}
        return `${extension.config.name}-${variant.suffix}`;
    }
    /**
     * 反向解析：从完整 ID 提取 base ID 和 mode
     *
     * 遍历所有 extensions 的变体，匹配 `${name}-${suffix}` 模式
     *
     * @param providerId - 完整的 provider ID
     * @returns 解析结果，如果无法解析返回 null
     *
     * @example
     * ```typescript
     * parseProviderId('openai-chat')        // → { baseId: 'openai', mode: 'chat', isVariant: true }
     * parseProviderId('azure-responses')    // → { baseId: 'azure', mode: 'responses', isVariant: true }
     * parseProviderId('openai')             // → { baseId: 'openai', isVariant: false }
     * parseProviderId('oai')                // → { baseId: 'openai', isVariant: false } (别名)
     * parseProviderId('unknown')            // → null
     * ```
     */
    parseProviderId(providerId) {
        // 先遍历所有 extensions，查找匹配的变体（优先于别名检查）
        for (const ext of this.extensions.values()) {
            if (!ext.config.variants) {
                continue;
            }
            // 检查每个变体
            for (const variant of ext.config.variants) {
                const variantId = `${ext.config.name}-${variant.suffix}`;
                if (variantId === providerId) {
                    return {
                        baseId: ext.config.name,
                        mode: variant.suffix,
                        isVariant: true
                    };
                }
            }
        }
        // 再检查是否是已注册的 extension（直接或通过别名）
        const extension = this.get(providerId);
        if (extension) {
            // 是基础 ID 或别名，不是变体
            return {
                baseId: extension.config.name,
                isVariant: false
            };
        }
        // 无法解析
        return null;
    }
    /**
     * 检查是否为变体 ID
     *
     * @param id - Provider ID
     * @returns 如果是变体 ID 返回 true
     *
     * @example
     * ```typescript
     * isVariant('openai-chat')      // → true
     * isVariant('azure-responses')  // → true
     * isVariant('openai')           // → false
     * isVariant('unknown')          // → false
     * ```
     */
    isVariant(id) {
        const parsed = this.parseProviderId(id);
        return parsed?.isVariant ?? false;
    }
    /**
     * 获取基础 provider ID
     *
     * 对于变体ID，返回其基础provider ID；
     * 对于基础ID或别名，返回规范的provider ID；
     * 对于未知ID，返回null
     *
     * @param id - Provider ID（可以是基础ID、变体ID或别名）
     * @returns 基础 provider ID，如果无法解析则返回 null
     *
     * @example
     * ```typescript
     * getBaseProviderId('openai-chat')      // → 'openai' (变体)
     * getBaseProviderId('azure-responses')  // → 'azure' (变体)
     * getBaseProviderId('openai')           // → 'openai' (基础ID)
     * getBaseProviderId('oai')              // → 'openai' (别名)
     * getBaseProviderId('unknown')          // → null
     * ```
     */
    getBaseProviderId(id) {
        const parsed = this.parseProviderId(id);
        return parsed?.baseId ?? null;
    }
    /**
     * 获取变体的模式/后缀
     *
     * @param variantId - 变体 ID
     * @returns 模式/后缀，如果不是变体则返回 null
     *
     * @example
     * ```typescript
     * getVariantMode('openai-chat')      // → 'chat'
     * getVariantMode('azure-responses')  // → 'responses'
     * getVariantMode('openai')           // → null (不是变体)
     * getVariantMode('unknown')          // → null
     * ```
     */
    getVariantMode(variantId) {
        const parsed = this.parseProviderId(variantId);
        return parsed?.mode ?? null;
    }
    /** 获取 variant 的 resolveModel 函数（类型安全在 extension 声明处保证） */
    getModelResolver(providerId) {
        const parsed = this.parseProviderId(providerId);
        if (!parsed)
            return undefined;
        const extension = this.get(parsed.baseId);
        if (!extension)
            return undefined;
        // Variant resolveModel（类型安全，在 extension 声明处校验）
        if (parsed.isVariant && parsed.mode) {
            const variant = extension.getVariant(parsed.mode);
            if (variant?.resolveModel)
                return variant.resolveModel;
        }
        return undefined;
    }
    /**
     * 获取某个基础 provider 的所有变体 IDs
     *
     * @param baseId - 基础 provider ID（可以是别名）
     * @returns 变体 ID 数组，如果没有变体则返回空数组
     *
     * @example
     * ```typescript
     * getVariants('openai')   // → ['openai-chat']
     * getVariants('azure')    // → ['azure-responses']
     * getVariants('google')   // → ['google-chat']
     * getVariants('xai')      // → [] (没有变体)
     * getVariants('unknown')  // → [] (未注册)
     * ```
     */
    getVariants(baseId) {
        const extension = this.get(baseId);
        if (!extension?.config.variants) {
            return [];
        }
        return extension.config.variants.map((v) => `${extension.config.name}-${v.suffix}`);
    }
    /** 获取指定 provider 的工具工厂（变体优先，回退到 base） */
    getToolFactory(providerId, capability) {
        const parsed = this.parseProviderId(providerId);
        if (!parsed)
            return undefined;
        const { baseId, mode, isVariant } = parsed;
        const extension = this.get(baseId);
        if (!extension)
            return undefined;
        // For variants, check variant-level toolFactories first
        if (isVariant && mode) {
            const variant = extension.getVariant(mode);
            if (variant?.toolFactories?.[capability]) {
                return variant.toolFactories[capability];
            }
        }
        // Fall back to base extension's toolFactories
        return extension.config.toolFactories?.[capability];
    }
    /**
     * 解析工具能力：返回 factory + provider 实例
     *
     * 1. Direct — provider 自己有 toolFactories
     * 2. Aggregator fallback — 从 model.provider 段解析（如 "aihubmix.google" → google extension）
     */
    async resolveToolCapability(providerId, capability, modelProvider) {
        // 1. Direct: provider 自己有 toolFactories
        const directFactory = this.getToolFactory(providerId, capability);
        if (directFactory) {
            const provider = await this.getToolProvider(providerId);
            if (provider)
                return { factory: directFactory, provider };
        }
        // 2. Aggregator fallback: 从 model.provider 段解析真实 provider
        //    e.g., "aihubmix.google" → try "google" → found via google extension
        //    e.g., "cherryin.gemini" → try "gemini" → found via alias → google extension
        if (typeof modelProvider === 'string') {
            const segments = modelProvider.split('.');
            for (let i = segments.length - 1; i >= 0; i--) {
                const factory = this.getToolFactory(segments[i], capability);
                if (factory) {
                    const provider = await this.getToolProvider(segments[i]);
                    if (provider)
                        return { factory, provider };
                }
            }
        }
        return undefined;
    }
    /** Get provider for .tools extraction (cached or dummy instance) */
    async getToolProvider(providerId) {
        const parsed = this.parseProviderId(providerId);
        if (!parsed)
            return undefined;
        const extension = this.get(parsed.baseId);
        if (!extension)
            return undefined;
        try {
            // For variants, create the variant-transformed provider so that
            // toolFactories receive the correct provider type (e.g. AnthropicProvider
            // for azure-anthropic instead of AzureOpenAIProvider).
            return await extension.createProvider(extension.getCachedProvider() ? undefined : { apiKey: '_tool_descriptor' }, parsed.isVariant ? parsed.mode : undefined);
        }
        catch {
            return undefined;
        }
    }
    /**
     * 清空所有注册
     */
    clear() {
        this.extensions.clear();
        this.aliasMap.clear();
    }
    async createProvider(id, settings) {
        const parsed = this.parseProviderId(id);
        if (!parsed) {
            throw new Error(`Provider extension "${id}" not found. Did you forget to register it?`);
        }
        const { baseId, mode: variantSuffix } = parsed;
        const extension = this.get(baseId);
        if (!extension) {
            throw new Error(`Provider extension "${baseId}" not found. Did you forget to register it?`);
        }
        try {
            return await extension.createProvider(settings, variantSuffix);
        }
        catch (error) {
            throw new ProviderCreationError(`Failed to create provider "${id}"`, id, error instanceof Error ? error : new Error(String(error)));
        }
    }
}
/**
 * 全局 Extension Registry 实例
 * 单例模式，确保整个应用只有一个注册表
 */
export const extensionRegistry = new ExtensionRegistry();
