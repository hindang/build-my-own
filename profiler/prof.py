import os
import sys
import time
from collections import defaultdict


class Stat:
    __slots__ = ("calls", "self", "cum", "active")

    def __init__(self):
        self.calls, self.self, self.cum, self.active = 0, 0.0, 0.0, 0


class Profiler:
    def __init__(self):
        self.stats = {}                     # function -> Stat
        self.folded = defaultdict(float)    # "main;work;slow" -> seconds spent in that exact call path
        self.stack = []                     # running calls: [key, short name, start time, time in children]
        self.clock = time.perf_counter

    # ----- start and stop -----
    def start(self):
        self.t0 = self.clock()
        sys.setprofile(self.handler)        # Python now reports every call and return to us

    def stop(self):
        sys.setprofile(None)
        self.total = self.clock() - self.t0
        for key, _, _, _ in self.stack:     # calls that never returned (our own stop code): forget them
            st = self.stats[key]
            st.calls -= 1
            st.active -= 1
            if st.calls == 0:
                del self.stats[key]
        self.stack.clear()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.stop()
        return False

    # ----- the hook -----
    def handler(self, frame, event, arg):
        now = self.clock()
        if event == "call":                                   # a Python function starts
            code = frame.f_code
            short = code.co_name
            self.push(f"{short} ({os.path.basename(code.co_filename)}:{code.co_firstlineno})", short, now)
        elif event == "c_call":                               # a built-in function starts
            name = f"{getattr(arg, '__module__', None) or 'builtins'}.{arg.__name__}"
            self.push(name, name, now)
        elif event in ("return", "c_return", "c_exception"):
            self.pop(now)

    def push(self, key, short, now):
        st = self.stats.setdefault(key, Stat())
        st.calls += 1
        st.active += 1
        self.stack.append([key, short, now, 0.0])

    def pop(self, now):
        if not self.stack:                                    # a function that started before profiling
            return
        names = [e[1] for e in self.stack]
        key, _, start, child = self.stack.pop()
        elapsed = now - start
        mine = elapsed - child                                # self time: without the functions it called
        st = self.stats[key]
        st.self += mine
        st.active -= 1
        if st.active == 0:                                    # outermost call: don't count recursion twice
            st.cum += elapsed
        if self.stack:
            self.stack[-1][3] += elapsed
        self.folded[";".join(names)] += mine

    # ----- results -----
    def get(self, name):
        for key, st in self.stats.items():
            if key == name or key.startswith(name + " ("):
                return st
        raise KeyError(name)

    def report(self, top=10):
        total = sum(s.self for s in self.stats.values()) or 1
        print(f"{'calls':>7} {'self ms':>9} {'self %':>7} {'cum ms':>9}  {'':<12} function")
        for key, s in sorted(self.stats.items(), key=lambda kv: -kv[1].self)[:top]:
            pct = 100 * s.self / total
            print(f"{s.calls:>7} {s.self * 1000:>9.2f} {pct:>6.1f}% {s.cum * 1000:>9.2f}  "
                  f"{'#' * round(pct / 100 * 12):<12} {key}")

    def write_folded(self, path):
        """The 'folded stacks' format that flame graph tools (like speedscope.app) can open."""
        with open(path, "w") as f:
            for stack, seconds in sorted(self.folded.items()):
                if seconds > 0:
                    f.write(f"{stack} {int(seconds * 1e6)}\n")


def profile(func, *args, **kwargs):
    p = Profiler()
    with p:
        func(*args, **kwargs)
    return p


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python3 prof.py script.py")
    path = os.path.abspath(sys.argv[1])
    sys.argv = sys.argv[1:]
    with open(path) as f:
        code = compile(f.read(), path, "exec")
    p = Profiler()
    with p:
        exec(code, {"__name__": "__main__", "__file__": path})
    print(f"\nprofile of {os.path.basename(path)}  (total {p.total * 1000:.0f} ms)")
    p.report(12)
    p.write_folded("profile.folded")
    print("saved profile.folded (open it at https://www.speedscope.app to see a flame graph)")
