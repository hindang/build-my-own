# debugger: a debugger for Python programs

A small interactive debugger built from scratch, with no dependencies. It pauses a program on any line, runs it step by step, and lets you inspect variables and the call stack. I wrote it to understand how tools like `pdb` work.

## How it works

- **Trace hook:** `sys.settrace` makes Python call the debugger before every line.
- **Breakpoints:** the debugger stops when the next line is in its breakpoint list.
- **Stepping:** `step` stops at every line, `next` steps over function calls, and `finish` runs until the function returns. They compare the call depth.
- **Inspection:** `p expr` evaluates in the paused frame, `locals` lists variables, `bt` shows the call stack, and `l` shows the source.
- **Crashes:** it stops at the line where an exception is raised, with all variables still available.

## Run

```bash
python3 demo.py              # scripted sessions with checks
python3 mdb.py target.py     # interactive
```

Commands: `b N`, `d N`, `c`, `s`, `n`, `f`, `p EXPR`, `locals`, `bt`, `l`, `q`.

## Next

Conditional breakpoints (`b 4 if i == 3`), `watch` a variable, `up`/`down` through frames, and a native debugger for compiled programs using `ptrace`.
