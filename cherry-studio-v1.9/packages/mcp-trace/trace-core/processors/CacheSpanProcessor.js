import { trace } from '@opentelemetry/api';
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
export class CacheBatchSpanProcessor extends BatchSpanProcessor {
    cache;
    constructor(_exporter, cache, config) {
        super(_exporter, config);
        this.cache = cache;
    }
    onEnd(span) {
        super.onEnd(span);
        this.cache.endSpan(span);
    }
    onStart(span, parentContext) {
        super.onStart(span, parentContext);
        this.cache.createSpan({
            name: span.name,
            kind: span.kind,
            spanContext: () => span.spanContext(),
            parentSpanContext: trace.getSpanContext(parentContext),
            startTime: span.startTime,
            status: span.status,
            attributes: span.attributes,
            links: span.links,
            events: span.events,
            duration: span.duration,
            ended: span.ended,
            resource: span.resource,
            instrumentationScope: span.instrumentationScope,
            droppedAttributesCount: span.droppedAttributesCount,
            droppedEventsCount: span.droppedEventsCount,
            droppedLinksCount: span.droppedLinksCount
        });
    }
}
