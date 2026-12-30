# logging-system: a logging library from scratch

A small logging framework in pure Python (no dependencies), modelled on the ideas behind the standard `logging` module.

- **Logger tree**: dotted names (`app.db`), level inheritance, records propagate to parent handlers.
- **Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL.
- **Handlers**: stream, in-memory list, and a size-based rotating file (`app.log`, `app.log.1`, `app.log.2`).
- **Formatters**: human-readable text and JSON lines.
- **Filters**: drop records with any function.
- **Context**: `logger.bind(request_id=...)` adds fields to every record.
- **Exceptions**: `logger.exception(...)` attaches the traceback.
- Thread-safe handlers.

## Run

    python3 demo.py

The demo uses a fake clock, so the output is exact and repeatable.

## Next

- Time-based rotation
- Async queue handler
- Colored console output
- Config from a dict or file
