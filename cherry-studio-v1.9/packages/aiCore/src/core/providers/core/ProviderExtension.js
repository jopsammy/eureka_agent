import { LRUCache } from 'lru-cache';
import { deepMergeObjects } from '../../utils';
/**
 * Provider Extension 类
 *
 * @typeParam TSettings - Provider 配置类型
 * @typeParam TProvider - 实际 provider 类型（用于 variants）
 * @typeParam TConfig - 配置对象类型（幻影类型参数，用于自动推导 Provider IDs）
 */
export class ProviderExtension {
    config;
    /** Provider 实例缓存 - 按 settings hash 存储，LRU 自动清理 */
    instances;
    /** In-flight promise map - 防止并发创建相同 settings 的 provider */
    pendingCreations = new Map();
    constructor(config) {
        this.config = config;
        if (!config.name) {
            throw new Error('ProviderExtension: name is required');
        }
        this.instances = new LRUCache({
            max: 10,
            updateAgeOnGet: true
        });
    }
    static create(config) {
        const resolvedConfig = typeof config === 'function' ? config() : config;
        return new ProviderExtension(resolvedConfig);
    }
    /**
     * Options getter - 只读配置
     */
    get options() {
        return Object.freeze({ ...this.config.defaultOptions });
    }
    /**
     * 计算 settings 的稳定 hash
     */
    computeHash(settings, variantSuffix) {
        const baseKey = (() => {
            if (settings === undefined || settings === null) {
                return 'default';
            }
            const stableStringify = (obj) => {
                if (obj === null || obj === undefined)
                    return 'null';
                if (typeof obj === 'function')
                    return '"[function]"';
                if (typeof obj !== 'object')
                    return JSON.stringify(obj);
                if (Array.isArray(obj))
                    return `[${obj.map(stableStringify).join(',')}]`;
                const keys = Object.keys(obj).sort();
                const pairs = keys.map((key) => `${JSON.stringify(key)}:${stableStringify(obj[key])}`);
                return `{${pairs.join(',')}}`;
            };
            return stableStringify(settings);
        })();
        return variantSuffix ? `${baseKey}:${variantSuffix}` : baseKey;
    }
    /**
     * 创建 Provider 实例
     * 相同 settings 会复用实例，不同 settings 会创建新实例
     */
    async createProvider(settings, variantSuffix) {
        if (variantSuffix) {
            const variant = this.getVariant(variantSuffix);
            if (!variant) {
                throw new Error(`ProviderExtension "${this.config.name}": variant "${variantSuffix}" not found. ` +
                    `Available variants: ${this.config.variants?.map((v) => v.suffix).join(', ') || 'none'}`);
            }
        }
        const mergedSettings = deepMergeObjects(this.config.defaultOptions || {}, settings || {});
        const hash = this.computeHash(mergedSettings, variantSuffix);
        const cachedInstance = this.instances.get(hash);
        if (cachedInstance) {
            return cachedInstance;
        }
        const pending = this.pendingCreations.get(hash);
        if (pending) {
            return pending;
        }
        const creationPromise = this._doCreateProvider(mergedSettings, variantSuffix, hash);
        this.pendingCreations.set(hash, creationPromise);
        try {
            return await creationPromise;
        }
        finally {
            this.pendingCreations.delete(hash);
        }
    }
    /**
     * 获取基础 provider 实例（无变体转换）
     * 用于访问 provider 的 .tools 属性
     */
    async getBaseProvider(settings) {
        return this.createProvider(settings);
    }
    async _doCreateProvider(mergedSettings, variantSuffix, hash) {
        let baseProvider;
        if (this.config.create) {
            baseProvider = await Promise.resolve(this.config.create(mergedSettings));
        }
        else if (this.config.import && this.config.creatorFunctionName) {
            const module = await this.config.import();
            const creatorFn = module[this.config.creatorFunctionName];
            if (!creatorFn || typeof creatorFn !== 'function') {
                throw new Error(`ProviderExtension "${this.config.name}": creatorFunctionName "${this.config.creatorFunctionName}" not found in imported module`);
            }
            baseProvider = await Promise.resolve(creatorFn(mergedSettings));
        }
        else {
            throw new Error(`ProviderExtension "${this.config.name}": cannot create provider, invalid configuration`);
        }
        let finalProvider;
        if (variantSuffix) {
            const variant = this.getVariant(variantSuffix);
            if (variant.transform) {
                const baseHash = this.computeHash(mergedSettings);
                if (!this.instances.has(baseHash)) {
                    this.instances.set(baseHash, baseProvider);
                }
                finalProvider = (await Promise.resolve(variant.transform(baseProvider, mergedSettings)));
            }
            else {
                finalProvider = baseProvider;
            }
        }
        else {
            finalProvider = baseProvider;
        }
        this.instances.set(hash, finalProvider);
        return finalProvider;
    }
    /**
     * 配置 provider（链式调用）
     * 返回一个新的 Extension 实例，不修改原实例
     */
    configure(settings) {
        return new ProviderExtension({
            ...this.config,
            defaultOptions: deepMergeObjects(this.config.defaultOptions || {}, settings)
        });
    }
    /**
     * 获取所有 provider IDs（包含变体和别名）
     */
    getProviderIds() {
        const ids = [this.config.name, ...(this.config.aliases || [])];
        if (this.config.variants) {
            for (const variant of this.config.variants) {
                ids.push(`${this.config.name}-${variant.suffix}`);
            }
        }
        return ids;
    }
    /**
     * 检查给定 ID 是否属于此 Extension
     */
    hasProviderId(id) {
        return this.getProviderIds().includes(id);
    }
    /**
     * 获取变体配置
     */
    getVariant(suffix) {
        return this.config.variants?.find((v) => v.suffix === suffix);
    }
    /**
     * 清除所有缓存的 Provider 实例
     */
    clearCache() {
        this.instances.clear();
        this.pendingCreations.clear();
    }
    /**
     * 获取已缓存的 provider 实例（如果存在）
     */
    getCachedProvider() {
        for (const [key, value] of this.instances.entries()) {
            if (!key.includes(':'))
                return value;
        }
        for (const [, value] of this.instances.entries()) {
            return value;
        }
        return undefined;
    }
    /**
     * 获取缓存统计信息
     */
    getCacheStats() {
        return {
            cachedInstances: this.instances.size
        };
    }
}
