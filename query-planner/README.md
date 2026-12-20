# query-planner: a mini SQL query planner in Python

A small database query planner built from scratch, with no dependencies. It parses a SQL query, builds a plan, estimates its cost, picks the cheapest option, and runs it. I wrote it to understand how a database decides how to execute a query.

## How it works

- **Parser:** `SELECT cols FROM table [JOIN table ON a = b] [WHERE cond AND ...]`.
- **Access path:** an equality on an indexed column becomes an index scan, otherwise a sequential scan, whichever is cheaper.
- **Pushdown:** each `WHERE` condition runs inside the scan of its own table, before the join.
- **Join choice:** hash join or nested-loop join, whichever has the lower estimated cost.
- **Cost model:** row estimates come from the number of distinct values per column.
- Plans print like `EXPLAIN`, with estimated and actual row counts side by side.

## Run

```bash
python3 demo.py
```

## Next

Histograms for better estimates, `ORDER BY` and `LIMIT`, join order for 3 or more tables, `OR` conditions, and `EXPLAIN ANALYZE` timings.
