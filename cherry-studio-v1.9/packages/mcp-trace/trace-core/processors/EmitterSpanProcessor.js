import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
import { convertSpanToSpanEntity } from '../core/spanConvert';
export const TRACE_DATA_EVENT = 'trace_data_event';
export const ON_START = 'start';
export const ON_END = 'end';
export class EmitterSpanProcessor extends BatchSpanProcessor {
    emitter;
    constructor(_exporter, emitter, config) {
        super(_exporter, config);
        this.emitter = emitter;
    }
    onEnd(span) {
        super.onEnd(span);
        this.emitter.emit(TRACE_DATA_EVENT, ON_END, convertSpanToSpanEntity(span));
    }
    onStart(span, parentContext) {
        super.onStart(span, parentContext);
        this.emitter.emit(TRACE_DATA_EVENT, ON_START, convertSpanToSpanEntity(span));
    }
}
