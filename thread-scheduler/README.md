# thread-scheduler: a cooperative round-robin scheduler in Python

A small thread scheduler built from scratch, with no dependencies. Tasks are generators that run one step at a time and give the CPU back with `yield`. I wrote it to understand how an operating system shares one CPU between many tasks.

## How it works

- **Ready queue:** the scheduler runs the first task for one step, then puts it at the back (round-robin).
- **Sleep:** a task can `yield Sleep(n)`. It waits in a list sorted by wake-up time and returns to the queue when its time comes.
- **Clock:** one task step is one tick. When every task is asleep, the clock jumps to the next wake-up.
- A `trace` records which task ran at each tick.

## Run

```bash
python3 demo.py
```

## Next

Priorities, preemption with time slices, locks and semaphores, and waiting for another task to finish.
