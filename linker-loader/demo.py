from toolchain import *

# main.o calls two functions it does not define (addresses left as 0)
main_o = obj("main.o",
             [PUSH, 2, PUSH, 3, CALL, 0, CALL, 0, HALT],
             {"start": 0},
             [(5, "add_print"), (7, "answer")])

# lib.o defines them
lib_o = obj("lib.o",
            [ADD, PRINT, RET, PUSH, 40, PUSH, 2, CALL, 0, RET],
            {"add_print": 0, "answer": 3},
            [(8, "add_print")])

exe = link([main_o, lib_o])
print("linked symbols:", exe["symbols"])
print("fixups to apply at load:", exe["fixups"])

memory = bytearray(64)
entry = load(exe, memory, base=16)
print("loaded at 16, entry =", entry)

out = run(memory, entry)
print("program output:", out)
assert out == [5, 42]

for label, objs in [("undefined", [main_o]), ("duplicate", [lib_o, lib_o])]:
    try:
        link(objs)
    except SystemExit as e:
        print(f"{label} test:", e)
print("PASS")
