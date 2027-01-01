"""OpenTelemetry: where the spans go. Who creates them does not know it."""

import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import SpanLimits, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Long conversations are cut off. Tempo has the same limit (infrastructure/tempo/tempo.yml).
MAX_ATTRIBUTE_LENGTH = 50_000


def configure_tracing() -> None:
    """Sends the spans to the address in OTEL_EXPORTER_OTLP_ENDPOINT. The name of the service is in OTEL_SERVICE_NAME.

    Both are standard variables that the library reads itself. Without the address, spans cost nothing and go nowhere.
    """
    if "OTEL_EXPORTER_OTLP_ENDPOINT" in os.environ:
        provider = TracerProvider(span_limits=SpanLimits(max_span_attribute_length=MAX_ATTRIBUTE_LENGTH))
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        trace.set_tracer_provider(provider)
