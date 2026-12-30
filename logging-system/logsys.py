import json
import os
import sys
import threading
import time
import traceback

DEBUG, INFO, WARNING, ERROR, CRITICAL = 10, 20, 30, 40, 50
LEVEL_NAMES = {DEBUG: "DEBUG", INFO: "INFO", WARNING: "WARNING", ERROR: "ERROR", CRITICAL: "CRITICAL"}
NAME_LEVELS = {v: k for k, v in LEVEL_NAMES.items()}


class Record:
    """One log event: everything we know at the moment of the call."""
    def __init__(self, logger, level, message, fields, exc_text, ts):
        self.logger, self.level, self.levelname = logger, level, LEVEL_NAMES[level]
        self.message, self.fields, self.exc_text, self.ts = message, fields, exc_text, ts


# ---------- formatters: Record -> text ----------
class TextFormatter:
    def __init__(self, fmt="{time} {level:<8} {logger}: {message}{fields}"):
        self.fmt = fmt

    def format(self, r):
        t = time.strftime("%H:%M:%S", time.gmtime(r.ts)) + f".{int(r.ts % 1 * 1000):03d}"
        fields = "".join(f" {k}={v}" for k, v in r.fields.items())
        text = self.fmt.format(time=t, level=r.levelname, logger=r.logger, message=r.message, fields=fields)
        return text + ("\n" + r.exc_text if r.exc_text else "")


class JsonFormatter:
    def format(self, r):
        data = {"ts": round(r.ts, 3), "level": r.levelname, "logger": r.logger, "message": r.message, **r.fields}
        if r.exc_text:
            data["exception"] = r.exc_text
        return json.dumps(data)


# ---------- filters: should this record pass? ----------
class Filter:
    def __init__(self, fn):
        self.fn = fn

    def __call__(self, record):
        return self.fn(record)


# ---------- handlers: where records go ----------
class Handler:
    def __init__(self, level=DEBUG, formatter=None):
        self.level, self.formatter, self.filters = level, formatter or TextFormatter(), []
        self.lock = threading.Lock()

    def handle(self, record):
        if record.level < self.level or not all(f(record) for f in self.filters):
            return
        with self.lock:
            self.emit(self.formatter.format(record))

    def emit(self, text):
        raise NotImplementedError


class StreamHandler(Handler):
    def __init__(self, stream=None, **kw):
        super().__init__(**kw)
        self.stream = stream or sys.stderr

    def emit(self, text):
        self.stream.write(text + "\n")
        self.stream.flush()


class ListHandler(Handler):
    """Keeps lines in memory: handy for tests."""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.lines = []

    def emit(self, text):
        self.lines.append(text)


class RotatingFileHandler(Handler):
    """Writes to a file; when it gets too big: app.log -> app.log.1 -> app.log.2 ..."""
    def __init__(self, path, max_bytes=1000, backups=2, **kw):
        super().__init__(**kw)
        self.path, self.max_bytes, self.backups = path, max_bytes, backups

    def emit(self, text):
        data = text + "\n"
        if os.path.exists(self.path) and os.path.getsize(self.path) + len(data) > self.max_bytes:
            self.rotate()
        with open(self.path, "a") as f:
            f.write(data)

    def rotate(self):
        for i in range(self.backups, 0, -1):
            src = self.path if i == 1 else f"{self.path}.{i - 1}"
            if os.path.exists(src):
                os.replace(src, f"{self.path}.{i}")        # the oldest one is overwritten (deleted)


# ---------- loggers: a tree, named with dots ----------
class Logger:
    def __init__(self, name, manager, parent=None):
        self.name, self.manager, self.parent = name, manager, parent
        self.level, self.handlers, self.context, self.propagate = None, [], {}, True

    def effective_level(self):
        """Own level, or the nearest parent's."""
        node = self
        while node:
            if node.level is not None:
                return node.level
            node = node.parent
        return WARNING

    def bind(self, **fields):
        """A child view of this logger that adds `fields` to every record."""
        child = Logger(self.name, self.manager, self.parent)
        child.level, child.handlers, child.propagate = self.level, self.handlers, self.propagate
        child.context = {**self.context, **fields}
        return child

    def log(self, level, message, *args, exc_info=False, **fields):
        if level < self.effective_level():
            return
        if args:
            message = message % args
        exc_text = None
        if exc_info:
            exc_text = "".join(traceback.format_exception(*sys.exc_info())).rstrip()
        record = Record(self.name, level, message, {**self.context, **fields}, exc_text, self.manager.clock())
        node = self
        while node:                                         # walk up the tree; stop at a logger that does not propagate
            for h in node.handlers:
                h.handle(record)
            node = node.parent if node.propagate else None

    def debug(self, m, *a, **k): self.log(DEBUG, m, *a, **k)
    def info(self, m, *a, **k): self.log(INFO, m, *a, **k)
    def warning(self, m, *a, **k): self.log(WARNING, m, *a, **k)
    def error(self, m, *a, **k): self.log(ERROR, m, *a, **k)
    def critical(self, m, *a, **k): self.log(CRITICAL, m, *a, **k)
    def exception(self, m, *a, **k): self.log(ERROR, m, *a, exc_info=True, **k)


class Manager:
    def __init__(self, clock=time.time):
        self.clock = clock
        self.root = Logger("root", self)
        self.root.level = WARNING
        self.loggers = {}

    def get(self, name=None):
        if not name:
            return self.root
        if name not in self.loggers:
            parent = self.get(name.rpartition(".")[0]) if "." in name else self.root   # "app.db" -> parent "app"
            self.loggers[name] = Logger(name, self, parent)
        return self.loggers[name]


default_manager = Manager()
get_logger = default_manager.get
