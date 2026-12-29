import itertools
import json
import urllib.error
import urllib.request

from obs import Observability, serve


class FakeClock:
    """Time that only moves when we say so, so every number below is exact."""
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


clock = FakeClock()
logs = []
counter = itertools.count(1)
obs = Observability(clock=clock, wall=clock, log_out=logs.append,
                    new_id=lambda: f"{next(counter):08x}")          # predictable ids, only for the demo
m = obs.metrics

# 1. metrics: counter, gauge, histogram
m.inc("requests_total", method="GET", status="200")
m.inc("requests_total", 2, method="GET", status="200")
m.inc("requests_total", method="POST", status="500")
m.set("queue_size", 7)
for _ in range(90):
    m.observe("latency_seconds", 0.02)
for _ in range(10):
    m.observe("latency_seconds", 0.7)
text = m.render()
print("1. metrics page (Prometheus format), first lines:")
print("\n".join("   " + l for l in text.splitlines()[:5]))
assert 'requests_total{method="GET",status="200"} 3' in text
assert "queue_size 7" in text
assert 'latency_seconds_bucket{le="0.025"} 90' in text and 'latency_seconds_bucket{le="+Inf"} 100' in text
assert "latency_seconds_count 100" in text
p50, p99 = m.quantile("latency_seconds", 0.5), m.quantile("latency_seconds", 0.99)
print(f"   p50 = {p50 * 1000:.1f} ms, p99 = {p99 * 1000:.1f} ms")
assert 0.01 < p50 <= 0.025 and 0.5 < p99 <= 1

# 2. traces: nested spans, durations from the fake clock
with obs.span("checkout") as root:
    clock.advance(0.010)
    with obs.span("validate"):
        clock.advance(0.020)
    with obs.span("charge_card"):
        clock.advance(0.010)
        with obs.span("bank_api"):
            clock.advance(0.040)
    clock.advance(0.020)
tid = root.trace_id
by_name = {s.name: s for s in obs.trace(tid)}
print("\n2. a trace:")
print(obs.waterfall(tid))
assert abs(by_name["checkout"].duration - 0.100) < 1e-9
assert abs(by_name["bank_api"].duration - 0.040) < 1e-9
assert by_name["bank_api"].parent_id == by_name["charge_card"].span_id
assert by_name["validate"].parent_id == by_name["checkout"].span_id
assert all(s.trace_id == tid for s in obs.trace(tid))

# 3. an error is recorded in the span and still raised
try:
    with obs.span("payment") as bad:
        clock.advance(0.05)
        raise ValueError("card declined")
except ValueError:
    pass
print("\n3. failed span:", bad.status, "|", bad.attrs["error"])
assert bad.status == "error" and "card declined" in bad.attrs["error"]

# 4. logs carry the trace id, so you can find them from a trace
logs.clear()
with obs.span("request") as req:
    obs.log.info("order received", user="hind", items=3)
    obs.log.error("payment failed", reason="declined")
obs.log.info("outside any trace")
print("\n4. structured logs:")
for line in logs:
    print("  ", line)
first = json.loads(logs[0])
assert first["trace_id"] == req.trace_id and first["items"] == 3
assert json.loads(logs[2])["trace_id"] is None
assert 'log_messages_total{level="error"} 1' in m.render()

# 5. one trace across two services
with obs.span("frontend") as front:
    clock.advance(0.01)
    headers = obs.inject()                         # sent to the other service with the request
with obs.span("backend", remote=headers):
    clock.advance(0.03)
assert {s.name for s in obs.trace(front.trace_id)} == {"frontend", "backend"}
back = [s for s in obs.trace(front.trace_id) if s.name == "backend"][0]
assert back.parent_id == front.span_id
print("\n5. the backend span joined the frontend's trace:", front.trace_id)

# 6. a small shop, instrumented: 20 requests, every 5th payment fails
@obs.traced
def validate():
    clock.advance(0.005)

@obs.traced
def charge_card(n):
    clock.advance(0.060 if n % 7 else 0.400)          # now and then the bank is slow
    if n % 5 == 0:
        raise RuntimeError("card declined")

@obs.traced
def send_email():
    clock.advance(0.015)

def handle_request(n):
    m.set("in_flight", 1)
    try:
        with obs.span("checkout", order=n) as span:
            validate()
            charge_card(n)
            send_email()
        status = "200"
    except RuntimeError:
        status = "500"
    m.set("in_flight", 0)
    m.inc("http_requests_total", route="/checkout", status=status)
    m.observe("http_request_seconds", span.duration, route="/checkout")
    return span

spans = [handle_request(n) for n in range(1, 21)]
ok = sum(1 for s in spans if s.status == "ok")
print(f"\n6. shop: {ok} ok, {20 - ok} failed | p50 = {m.quantile('http_request_seconds', 0.5, route='/checkout') * 1000:.0f} ms,"
      f" p95 = {m.quantile('http_request_seconds', 0.95, route='/checkout') * 1000:.0f} ms")
assert ok == 16
assert 'http_requests_total{route="/checkout",status="500"} 4' in m.render()
slowest = max((s for s in spans if s.status == "ok"), key=lambda s: s.duration)
failed = [s for s in spans if s.status == "error"][0]
print("   the slowest successful request:")
print("\n".join("   " + l for l in obs.waterfall(slowest.trace_id).splitlines()))
print("   a failed request:")
print("\n".join("   " + l for l in obs.waterfall(failed.trace_id).splitlines()))
assert slowest.duration > 0.4 and slowest.attrs["order"] == 7
assert [s.name for s in obs.trace(slowest.trace_id)] == ["checkout", "validate", "charge_card", "send_email"]

# 7. the web endpoints
server = serve(obs)
base = f"http://{server.server_address[0]}:{server.server_address[1]}"
get = lambda path: urllib.request.urlopen(base + path).read().decode()
assert get("/health") == "ok\n"
assert "http_requests_total" in get("/metrics")
assert any(s["name"] == "checkout" for s in json.loads(get("/traces")))
assert json.loads(get("/logs"))[0]["message"] == "order received"
try:
    get("/nothing")
except urllib.error.HTTPError as e:
    assert e.code == 404
server.shutdown()
print("\n7. endpoints /metrics /traces /logs /health work")
print("PASS")

