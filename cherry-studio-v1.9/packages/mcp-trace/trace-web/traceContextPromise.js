import { context } from '@opentelemetry/api';
const originalPromise = globalThis.Promise;
class TraceContextPromise extends Promise {
    _context;
    constructor(executor, ctx) {
        const capturedContext = ctx || context.active();
        super((resolve, reject) => {
            context.with(capturedContext, () => {
                executor((value) => context.with(capturedContext, () => resolve(value)), (reason) => context.with(capturedContext, () => reject(reason)));
            });
        });
        this._context = capturedContext;
    }
    static resolve(value, ctx) {
        return new TraceContextPromise((resolve) => resolve(value), ctx);
    }
    static reject(reason, ctx) {
        return new TraceContextPromise((_, reject) => reject(reason), ctx);
    }
    static all(values) {
        // 尝试从缓存获取 context
        let capturedContext = context.active();
        const newValues = values.map((v) => {
            if (v instanceof Promise && !(v instanceof TraceContextPromise)) {
                return new TraceContextPromise((resolve, reject) => v.then(resolve, reject), capturedContext);
            }
            else if (typeof v === 'function') {
                // 如果 v 是一个 Function，使用 context 传递 trace 上下文
                return (...args) => context.with(capturedContext, () => v(...args));
            }
            else {
                return v;
            }
        });
        if (Array.isArray(values) && values.length > 0 && values[0] instanceof TraceContextPromise) {
            capturedContext = values[0]._context;
        }
        return originalPromise.all(newValues);
    }
    static race(values) {
        const capturedContext = context.active();
        return new TraceContextPromise((resolve, reject) => {
            originalPromise.race(values).then((result) => context.with(capturedContext, () => resolve(result)), (err) => context.with(capturedContext, () => reject(err)));
        }, capturedContext);
    }
    static allSettled(values) {
        const capturedContext = context.active();
        return new TraceContextPromise((resolve, reject) => {
            originalPromise.allSettled(values).then((result) => context.with(capturedContext, () => resolve(result)), (err) => context.with(capturedContext, () => reject(err)));
        }, capturedContext);
    }
    static any(values) {
        const capturedContext = context.active();
        return new TraceContextPromise((resolve, reject) => {
            originalPromise.any(values).then((result) => context.with(capturedContext, () => resolve(result)), (err) => context.with(capturedContext, () => reject(err)));
        }, capturedContext);
    }
}
/**
 * 用 TraceContextPromise 替换全局 Promise
 */
export function instrumentPromises() {
    globalThis.Promise = TraceContextPromise;
}
/**
 * 恢复原生 Promise
 */
export function uninstrumentPromises() {
    globalThis.Promise = originalPromise;
}
