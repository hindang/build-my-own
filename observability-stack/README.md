# observability-stack: metrics, logs and traces from scratch

A tiny observability library in pure Python (no dependencies). It covers the three pillars:

- **Metrics**: counters, gauges and histograms, rendered in the Prometheus text format, with percentile estimates (p50, p95, p99) from histogram buckets.
- **Logs**: structured JSON lines. Each one carries the `trace_id` of the request that wrote it.
- **Traces**: nested spans (`with obs.span("name")`), error capture, a `@obs.traced` decorator, trace propagation between services (`inject()` and `remote=`), and a text waterfall view.

`serve(obs)` exposes `/metrics`, `/traces`, `/logs` and `/health` over HTTP.

## Run

    python3 demo.py

The demo uses a fake clock, so the output is exact and repeatable.

## Next

- Alert rules (for example, p95 above 300 ms)
- Trace sampling
- Real-time demo with `time.sleep`
- Dashboards
