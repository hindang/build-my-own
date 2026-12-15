# garbage-collector: a mark-and-sweep GC in Python

A small garbage collector built from scratch, with no dependencies. It simulates a heap of objects, finds the ones nothing can reach, and frees them. I wrote it to understand how automatic memory management works.

## How it works

- **Mark:** starting from the roots, follow every reference and mark what is reachable.
- **Sweep:** remove every object that was not marked.
- Unreachable reference cycles are collected correctly.
- The heap triggers a collection automatically when it reaches a size threshold.

## Run

```bash
python3 mark_sweep.py
```

## Next

Generational collection, a copying collector, and a reference-counting version to compare.
