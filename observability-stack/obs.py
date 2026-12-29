import contextvars
import functools
import itertools
import json
import threading
import time
import uuid
from collections import defaultdict, deque
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10]
current_span = contextvars.ContextVar("current_span", default=None)


def label_key(labels):
    return tuple(sorted(labels.items()))


def label_text(key, extra=""):
    parts = [f'{k}="{v}"' for k, v in key] + ([extra] if extra else [])
    return "{" + ",".join(parts) + "}" if parts else ""


# ---------- pillar 1: metrics (numbers over time) ----------
class Metrics:
    def __init__(self):
        self.counters = defaultdict(float)                  # (name, labels) -> value that only goes up
        self.gauges = {}                                    # (name, labels) -> value that goes up and down
        self.hists = {}                                     # (name, labels) -> [bucket counts, sum, count]
        self.lock = threading.Lock()

    def inc(self, name, value=1, **labels):
        with self.lock:
            self.counters[(name, label_key(labels))] += value

    def set(self, name, value, **labels):
        with self.lock:
            self.gauges[(name, label_key(labels))] = value

    def observe(self, name, value, **labels):
        with self.lock:
            h = self.hists.setdefault((name, label_key(labels)), [[0] * (len(BUCKETS) + 1), 0.0, 0])
            for i, bound in enumerate(BUCKETS):
                if value <= bound:
                    h[0][i] += 1
                    break
            else:
                h[0][-1] += 1                               # bigger than every bucket
            h[1] += value
            h[2] += 1

    def quantile(self, name, q, **labels):
        """Estimate a percentile from the buckets (like Prometheus' histogram_quantile)."""
        buckets, _, count = self.hists[(name, label_key(labels))]
        rank, seen, lower = q * count, 0, 0.0
        for i, bound in enumerate(BUCKETS):
            if buckets[i] and seen + buckets[i] >= rank:
                return lower + (bound - lower) * (rank - seen) / buckets[i]
            seen, lower = seen + buckets[i], bound
        return BUCKETS[-1]

    def render(self):
        """The Prometheus text format: what a /metrics page looks like."""
        out = []
        with self.lock:
            for kind, items in (("counter", self.counters), ("gauge", self.gauges)):
                for name in sorted({n for n, _ in items}):
                    out.append(f"# TYPE {name} {kind}")
                    for (n, key), value in sorted(items.items()):
                        if n == name:
                            out.append(f"{name}{label_text(key)} {value:g}")
            for name in sorted({n for n, _ in self.hists}):
                out.append(f"# TYPE {name} histogram")
                for (n, key), (buckets, total, count) in sorted(self.hists.items()):
                    if n != name:
                        continue
                    running = 0
                    for bound, c in zip(BUCKETS + ["+Inf"], buckets):
                        running += c
                        le = 'le="%s"' % bound
                        out.append(f"{name}_bucket{label_text(key, le)} {running}")
                    out.append(f"{name}_sum{label_text(key)} {total:g}")
                    out.append(f"{name}_count{label_text(key)} {count}")
        return "\n".join(out) + "\n"


# ---------- pillar 2: logs (what happened) ----------
class Logger:
    def __init__(self, obs, out=print):
        self.obs, self.out = obs, out
        self.records = deque(maxlen=1000)

    def log(self, level, message, **fields):
        span = current_span.get()
        record = {"ts": round(self.obs.wall(), 3), "level": level, "message": message,
                  "trace_id": span.trace_id if span else None, **fields}   # the trace id links logs to traces
        self.records.append(record)
        self.obs.metrics.inc("log_messages_total", level=level)
        if self.out:
            self.out(json.dumps(record))

    def info(self, message, **fields): self.log("info", message, **fields)
    def warn(self, message, **fields): self.log("warn", message, **fields)
    def error(self, message, **fields): self.log("error", message, **fields)


# ---------- pillar 3: traces (where the time went) ----------
class Span:
    def __init__(self, name, trace_id, span_id, parent_id, start, attrs):
        self.name, self.trace_id, self.span_id, self.parent_id = name, trace_id, span_id, parent_id
        self.start, self.end, self.attrs, self.status = start, None, attrs, "ok"

    @property
    def duration(self):
        return self.end - self.start

    def to_dict(self):
        return {"name": self.name, "trace_id": self.trace_id, "span_id": self.span_id,
                "parent_id": self.parent_id, "start": self.start, "duration": self.duration,
                "status": self.status, "attrs": self.attrs}


class Observability:
    def __init__(self, clock=time.perf_counter, wall=time.time, log_out=print, new_id=None):
        self.clock, self.wall = clock, wall
        self.new_id = new_id or (lambda: uuid.uuid4().hex[:12])
        self.metrics = Metrics()
        self.log = Logger(self, log_out)
        self.spans = []
        self.seq = itertools.count()                        # creation order: a parent is always before its children

    @contextmanager
    def span(self, name, remote=None, **attrs):
        """Time a block. Spans started inside it become its children. `remote` continues a trace
        started by another service (its trace_id and span_id, sent in a request header)."""
        parent = current_span.get()
        if remote:
            trace_id, parent_id = remote["trace_id"], remote["span_id"]
        elif parent:
            trace_id, parent_id = parent.trace_id, parent.span_id
        else:
            trace_id, parent_id = self.new_id(), None
        span = Span(name, trace_id, self.new_id(), parent_id, self.clock(), attrs)
        span.seq = next(self.seq)
        token = current_span.set(span)
        try:
            yield span
        except Exception as e:
            span.status = "error"
            span.attrs["error"] = f"{type(e).__name__}: {e}"
            raise
        finally:
            span.end = self.clock()
            current_span.reset(token)
            self.spans.append(span)
            self.metrics.observe("span_duration_seconds", span.duration, span=name)

    def traced(self, fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            with self.span(fn.__name__):
                return fn(*args, **kwargs)
        return wrapper

    @staticmethod
    def inject():
        """What to send to another service so it can continue this trace."""
        s = current_span.get()
        return {"trace_id": s.trace_id, "span_id": s.span_id}

    def trace(self, trace_id):
        return sorted((s for s in self.spans if s.trace_id == trace_id), key=lambda s: (s.start, s.seq))

    def waterfall(self, trace_id, width=30):
        spans = self.trace(trace_id)
        t0, total = min(s.start for s in spans), (max(s.end for s in spans) - min(s.start for s in spans)) or 1e-9
        depth = {}
        lines = [f"trace {trace_id}  (total {total * 1000:.1f} ms)"]
        for s in spans:
            depth[s.span_id] = depth.get(s.parent_id, -1) + 1
            off = round((s.start - t0) / total * width)
            length = max(1, round(s.duration / total * width))
            bar = " " * off + ("!" if s.status == "error" else "#") * length
            lines.append(f"{'  ' * depth[s.span_id] + s.name:<24} [{bar:<{width}}] {s.duration * 1000:6.1f} ms"
                         + ("  ERROR" if s.status == "error" else ""))
        return "\n".join(lines)


# ---------- the web page: /metrics /traces /logs /health ----------
def serve(obs, host="127.0.0.1", port=0):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            routes = {"/metrics": (obs.metrics.render, "text/plain; version=0.0.4"),
                      "/traces": (lambda: json.dumps([s.to_dict() for s in obs.spans]), "application/json"),
                      "/logs": (lambda: json.dumps(list(obs.log.records)), "application/json"),
                      "/health": (lambda: "ok\n", "text/plain")}
            if self.path not in routes:
                self.send_error(404)
                return
            body, ctype = routes[self.path][0]().encode(), routes[self.path][1]
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
