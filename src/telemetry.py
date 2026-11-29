"""Low-cardinality OpenTelemetry metrics and Prometheus exposition for CarbonCalc."""

from __future__ import annotations

from typing import Dict, Iterable, Tuple

from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.resources import Resource

_READER = InMemoryMetricReader()
_PROVIDER = MeterProvider(
    resource=Resource.create({"service.name": "carboncalc-mlops"}),
    metric_readers=[_READER],
)
metrics.set_meter_provider(_PROVIDER)
_METER = metrics.get_meter("carboncalc.telemetry", "1.0.0")

_HTTP_REQUESTS = _METER.create_counter(
    name="carboncalc_http_requests_total",
    description="Total HTTP requests handled by CarbonCalc API",
)
_HTTP_DURATION_MS = _METER.create_histogram(
    name="carboncalc_http_request_duration_ms",
    description="HTTP request latency in milliseconds",
    unit="ms",
)
_PREDICTIONS_TOTAL = _METER.create_counter(
    name="carboncalc_predictions_total",
    description="Total forecast predictions served",
)
_PREDICTION_ERRORS = _METER.create_counter(
    name="carboncalc_prediction_errors_total",
    description="Total failed forecast predictions",
)


def record_http_request(method: str, path: str, status_code: int, duration_ms: float) -> None:
    """Record low-cardinality HTTP request count and latency."""
    attrs = {
        "method": str(method),
        "path": str(path),
        "status_code": str(status_code),
    }
    _HTTP_REQUESTS.add(1, attrs)
    _HTTP_DURATION_MS.record(float(duration_ms), attrs)


def record_prediction_metric(
    model_name: str,
    model_version: str | None,
    status: str,
    error_type: str | None = None,
) -> None:
    """Record low-cardinality prediction outcome metrics (no raw feature values)."""
    _PREDICTIONS_TOTAL.add(
        1,
        {
            "model_name": str(model_name or "unknown"),
            "model_version": str(model_version or "local"),
            "status": str(status),
        },
    )
    if error_type:
        _PREDICTION_ERRORS.add(1, {"error_type": str(error_type)})


def _format_labels(attributes: Dict[str, object] | None) -> str:
    if not attributes:
        return ""
    pairs = [f'{k}="{str(v).replace(chr(34), chr(92) + chr(34))}"' for k, v in sorted(attributes.items())]
    return "{" + ",".join(pairs) + "}"


def render_prometheus_metrics() -> str:
    """Render collected OpenTelemetry metrics in Prometheus text exposition format."""
    data = _READER.get_metrics_data()
    if data is None:
        return ""

    lines: list[str] = []
    for rm in data.resource_metrics:
        for sm in rm.scope_metrics:
            for metric in sm.metrics:
                name = metric.name
                desc = (metric.description or "").replace("\n", " ")
                lines.append(f"# HELP {name} {desc}")
                data_points = getattr(metric.data, "data_points", [])
                if hasattr(metric.data, "is_monotonic"):
                    lines.append(f"# TYPE {name} counter")
                    for dp in data_points:
                        lines.append(f"{name}{_format_labels(dp.attributes)} {dp.value}")
                else:
                    lines.append(f"# TYPE {name} histogram")
                    for dp in data_points:
                        base_attrs = dict(dp.attributes or {})
                        lines.append(f"{name}_count{_format_labels(base_attrs)} {dp.count}")
                        lines.append(f"{name}_sum{_format_labels(base_attrs)} {dp.sum}")
    return "\n".join(lines) + ("\n" if lines else "")
