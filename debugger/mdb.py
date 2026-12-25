import linecache
import os
import sys


class Quit(BaseException):
    pass


HELP = ("commands: b N (breakpoint) | d N (delete) | c (continue) | s (step into) | n (next line) | "
        "f (finish function) | p EXPR | locals | bt | l | q")


class Debugger:
    def __init__(self, path, commands=None, show=print):
        self.path = os.path.abspath(path)
        self.commands = iter(commands) if commands is not None else None
        self.show = show
        self.breaks = set()
        self.mode = "step"          # we stop on the very first line
        self.limit = 0
        self.frame = None
        self.history = []           # (function, line) of every stop, handy for tests
        self.reported = None        # the exception we already stopped for

    # ----- running the program under control -----
    def run(self):
        with open(self.path) as f:
            code = compile(f.read(), self.path, "exec")
        env = {"__name__": "__main__", "__file__": self.path}
        sys.settrace(self.trace)                      # Python now calls us for every event
        try:
            exec(code, env)
            self.show("program finished")
        except Quit:
            self.show("quit")
        except Exception as e:
            self.show(f"program died: {type(e).__name__}: {e}")
        finally:
            sys.settrace(None)

    @staticmethod
    def depth(frame):
        n = 0
        while frame:
            n, frame = n + 1, frame.f_back
        return n

    def trace(self, frame, event, arg):
        if frame.f_code.co_filename != self.path:
            return None                               # ignore other files (the standard library...)
        return self.local_trace

    def local_trace(self, frame, event, arg):
        if event == "line":
            line = frame.f_lineno
            if (line in self.breaks or self.mode == "step"
                    or (self.mode == "next" and self.depth(frame) <= self.limit)
                    or (self.mode == "finish" and self.depth(frame) < self.limit)):
                self.stop(frame, "breakpoint" if line in self.breaks else "")
        elif event == "exception" and self.reported is not arg[1]:
            self.reported = arg[1]
            self.show(f"exception: {arg[0].__name__}: {arg[1]}")
            self.stop(frame, "exception")
        return self.local_trace

    # ----- the prompt -----
    def stop(self, frame, why):
        self.frame = frame
        name, line = frame.f_code.co_name, frame.f_lineno
        self.history.append((name, line))
        text = linecache.getline(self.path, line).strip()
        self.show(f"-> {name}() line {line}: {text}" + (f"   [{why}]" if why else ""))
        while True:
            if self.commands is not None:
                cmd = next(self.commands, "q")
                self.show(f"(mdb) {cmd}")
            else:
                try:
                    cmd = input("(mdb) ")
                except EOFError:
                    cmd = "q"
            if self.command(cmd.strip()):
                return

    def command(self, line):
        name, _, arg = line.partition(" ")
        arg, f = arg.strip(), self.frame
        if name in ("c", "continue"):
            self.mode = "continue"
            return True
        if name in ("s", "step"):
            self.mode = "step"
            return True
        if name in ("n", "next"):
            self.mode, self.limit = "next", self.depth(f)
            return True
        if name in ("f", "finish"):
            self.mode, self.limit = "finish", self.depth(f)
            return True
        if name in ("q", "quit"):
            raise Quit
        if name in ("b", "break"):
            if not arg:
                self.show("breakpoints: " + (", ".join(map(str, sorted(self.breaks))) or "none"))
            elif not linecache.getline(self.path, int(arg)).strip() \
                    or linecache.getline(self.path, int(arg)).strip().startswith("#"):
                self.show(f"no code at line {arg}")
            else:
                self.breaks.add(int(arg))
                self.show(f"breakpoint set at line {arg}")
        elif name in ("d", "delete"):
            self.breaks.discard(int(arg))
            self.show(f"breakpoint {arg} deleted")
        elif name in ("p", "print"):
            try:
                self.show(repr(eval(arg, f.f_globals, f.f_locals)))
            except Exception as e:
                self.show(f"error: {type(e).__name__}: {e}")
        elif name == "locals":
            for k, v in f.f_locals.items():
                if not k.startswith("__"):
                    self.show(f"  {k} = {v!r}")
        elif name in ("bt", "where"):
            fr, i = f, 0
            while fr:
                if fr.f_code.co_filename == self.path:
                    self.show(f"  #{i} {fr.f_code.co_name}() line {fr.f_lineno}")
                    i += 1
                fr = fr.f_back
        elif name in ("l", "list"):
            for n in range(max(1, f.f_lineno - 3), f.f_lineno + 4):
                text = linecache.getline(self.path, n).rstrip()
                if text or n <= f.f_lineno:
                    self.show(f"{'->' if n == f.f_lineno else '  '} {n:3} {text}")
        else:
            self.show(HELP)
        return False


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 mdb.py script.py")
    print(f"mdb: debugging {sys.argv[1]}  ({HELP})")
    Debugger(sys.argv[1]).run()
