import { ExportResultCode } from '@opentelemetry/core';
export class FunctionSpanExporter {
    exportFunction;
    constructor(fn) {
        this.exportFunction = fn;
    }
    shutdown() {
        return Promise.resolve();
    }
    export(spans, resultCallback) {
        this.exportFunction(spans)
            .then(() => {
            resultCallback({ code: ExportResultCode.SUCCESS });
        })
            .catch((error) => {
            resultCallback({ code: ExportResultCode.FAILED, error: error });
        });
    }
}
