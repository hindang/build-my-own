import io
import json
import os
import tempfile
import threading

import logsys
from logsys import (Manager, TextFormatter, JsonFormatter, ListHandler, StreamHandler,
                    RotatingFileHandler, Filter, DEBUG, INFO, WARNING, ERROR)

T = [1000.0]
mgr = Manager(clock=lambda: T[0])                       # fake clock: the output is the same every run
root, app, db = mgr.get(), mgr.get("app"), mgr.get("app.db")

# 1. levels: a message below the logger's level is dropped
console = ListHandler(formatter=TextFormatter())
root.handlers.append(console)
root.level = INFO
root.debug("hidden")
root.info("server %s on port %d", "started", 8080)
print("1. levels:")
for line in console.lines:
    print("  ", line)
assert len(console.lines) == 1 and "server started on port 8080" in console.lines[0]

# 2. hierarchy: app.db inherits from app, records bubble up to the root's handler
console.lines.clear()
app.level = WARNING
db.info("ignored: app.db inherits WARNING from app")
db.warning("slow query", ms=420, table="users")
print("\n2. hierarchy (app.db inherits level from app):")
for line in console.lines:
    print("  ", line)
assert len(console.lines) == 1 and "app.db: slow query ms=420 table=users" in console.lines[0]
assert db.effective_level() == WARNING and mgr.get("app.db") is db

# 3. two handlers, two formats, two levels
console.lines.clear()
errors_json = ListHandler(level=ERROR, formatter=JsonFormatter())
app.handlers.append(errors_json)
db.error("connection lost", host="db1")
db.warning("retrying")
print("\n3. same record, two destinations:")
print("   text:", console.lines)
print("   json:", errors_json.lines)
assert len(console.lines) == 2 and len(errors_json.lines) == 1
assert json.loads(errors_json.lines[0]) == {"ts": 1000.0, "level": "ERROR", "logger": "app.db",
                                            "message": "connection lost", "host": "db1"}

# 4. bind: add fields to every record from one logger
console.lines.clear()
req = app.bind(request_id="r-17", user="hind")
req.warning("login failed")
print("\n4. bound context:", console.lines[0])
assert "request_id=r-17 user=hind" in console.lines[0]

# 5. exceptions
console.lines.clear()
try:
    1 / 0
except ZeroDivisionError:
    app.exception("calculation failed")
print("\n5. exception:")
print("\n".join("   " + l for l in console.lines[0].splitlines()[:1] + console.lines[0].splitlines()[-1:]))
assert "Traceback" in console.lines[0] and "ZeroDivisionError" in console.lines[0]

# 6. filters
console.lines.clear()
console.filters.append(Filter(lambda r: "password" not in r.message))
app.warning("user typed password=hunter2")
app.warning("ok message")
print("\n6. filter kept:", [l.split(": ", 1)[1] for l in console.lines])
assert len(console.lines) == 1 and "ok message" in console.lines[0]

# 7. a rotating file: app.log -> app.log.1 -> app.log.2, oldest is deleted
tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "app.log")
fh = RotatingFileHandler(path, max_bytes=120, backups=2, formatter=TextFormatter("{level} {message}"))
files = mgr.get("files")
files.level, files.handlers = DEBUG, [fh]
files.propagate = False
for i in range(1, 21):
    files.info(f"line number {i:02d}")
names = sorted(os.listdir(tmp))
print("\n7. rotation:", names)
assert names == ["app.log", "app.log.1", "app.log.2"]
assert all(os.path.getsize(os.path.join(tmp, n)) <= 120 for n in names)
newest = open(path).read().splitlines()
assert newest[-1] == "INFO line number 20"
oldest = open(path + ".2").read().splitlines()
assert "line number 01" not in "".join(oldest)          # the first lines are gone
print("   newest file ends with:", newest[-1], "| oldest backup starts with:", oldest[0])

# 8. a real stream, and thread safety
buf = io.StringIO()
threads_log = mgr.get("threads")
threads_log.level = INFO
threads_log.propagate = False
threads_log.handlers = [StreamHandler(buf, formatter=TextFormatter("{message}"))]
def work(n):
    for i in range(50):
        threads_log.info(f"t{n}-{i}")
ts = [threading.Thread(target=work, args=(n,)) for n in range(4)]
[t.start() for t in ts]
[t.join() for t in ts]
lines = buf.getvalue().splitlines()
print("\n8. 4 threads x 50 messages ->", len(lines), "complete lines")
assert len(lines) == 200 and all(l.startswith("t") and "-" in l for l in lines)

# 9. the default global logger works too (stderr), default level is WARNING
logsys.get_logger("x").info("nothing printed, default level is WARNING")
assert logsys.get_logger("x").effective_level() == WARNING
print("\nPASS")
