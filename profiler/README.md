# profiler: a function profiler in Python

A small profiler built from scratch, with no dependencies. It runs a program and reports how many times each function was called and where the time went. I wrote it to understand how tools like `cProfile` find bottlenecks.

## How it works

- **Hook:** `sys.setprofile` reports every call and return, including built-in functions.
- **Self vs cumulative time:** self time is a function's own work, cumulative time includes the functions it called.
- **Recursion:** counted once, so cumulative times stay correct.
- **Flame graph data:** time per call path, saved in the folded-stacks format that speedscope.app can open.
- **Workflow:** profile, fix the top bottleneck, profile again.

## Run

```bash
python3 demo.py                 # tests against known timings
python3 prof.py example.py      # profile any script
```

## Next

A sampling profiler (look at the stack every millisecond, with much less overhead), memory profiling, and a call-tree view.
