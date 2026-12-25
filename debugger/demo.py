import os
import tempfile

from mdb import Debugger

print("=== session 1: a breakpoint inside the loop ===")
d = Debugger("target.py", ["b 4", "c", "p i", "p result", "bt", "c", "c", "p result", "locals", "q"])
d.run()
assert d.history[1:] == [("factorial", 4)] * 3
print()

print("=== session 2: step into, next (step over), finish ===")
d = Debugger("target.py", ["n", "n", "s", "n", "n", "s", "f", "l", "c"])
d.run()
print("stops:", d.history)
assert ("factorial", 2) in d.history               # s stepped into the function
assert d.history[-1] == ("main", 10)               # f ran factorial to its end and came back to main
print()

print("=== session 3: it stops on an exception ===")
with tempfile.TemporaryDirectory() as tmp:
    bug = os.path.join(tmp, "bug.py")
    with open(bug, "w") as f:
        f.write("def divide(a, b):\n    return a / b\n\n\nprint(divide(10, 2))\nprint(divide(1, 0))\n")
    d = Debugger(bug, ["c", "p a", "p b", "bt", "q"])
    d.run()
assert d.history[-1] == ("divide", 2)
print()

print("=== session 4: q stops the program ===")
d = Debugger("target.py", ["q"])
d.run()
assert d.history == [("<module>", 1)]
print("PASS")
