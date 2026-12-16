# tiny instruction set
PUSH, ADD, PRINT, CALL, RET, HALT = 1, 2, 3, 4, 5, 6


def obj(name, code, symbols, relocs):
    """An object file: code, symbols it defines, and relocations it needs."""
    return {"name": name, "code": code, "symbols": symbols, "relocs": relocs}


# ---------- linker ----------
def link(objects, entry="start"):
    image, table, bases = [], {}, {}
    for o in objects:
        bases[o["name"]] = len(image)
        for sym, off in o["symbols"].items():
            if sym in table:
                raise SystemExit(f"duplicate symbol: {sym}")
            table[sym] = len(image) + off
        image += o["code"]
    fixups = []
    for o in objects:
        for off, sym in o["relocs"]:
            if sym not in table:
                raise SystemExit(f"undefined symbol: {sym}")
            pos = bases[o["name"]] + off
            image[pos] = table[sym]
            fixups.append(pos)
    if entry not in table:
        raise SystemExit(f"undefined symbol: {entry}")
    return {"code": image, "entry": table[entry], "fixups": fixups, "symbols": table}


# ---------- loader ----------
def load(exe, memory, base):
    size = len(exe["code"])
    if base + size > len(memory):
        raise SystemExit("not enough memory")
    memory[base:base + size] = bytes(exe["code"])
    for pos in exe["fixups"]:
        memory[base + pos] += base
    return base + exe["entry"]


# ---------- virtual machine ----------
def run(memory, pc):
    stack, calls, out = [], [], []
    while True:
        op = memory[pc]
        if op == PUSH:
            stack.append(memory[pc + 1])
            pc += 2
        elif op == ADD:
            b, a = stack.pop(), stack.pop()
            stack.append(a + b)
            pc += 1
        elif op == PRINT:
            out.append(stack.pop())
            pc += 1
        elif op == CALL:
            calls.append(pc + 2)
            pc = memory[pc + 1]
        elif op == RET:
            pc = calls.pop()
        elif op == HALT:
            return out
        else:
            raise SystemExit(f"bad opcode {op} at address {pc}")
