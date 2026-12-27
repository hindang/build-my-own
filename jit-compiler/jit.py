import ctypes
import platform
import re
import struct

MASK = 1 << 64


def wrap(v):
    """Wrap a number to a signed 64-bit integer, like the CPU does."""
    return ((v + (MASK >> 1)) % MASK) - (MASK >> 1)


# ---------- 1. parser: "x*x + 3*y - 1"  ->  tree ----------
def parse(src):
    toks = re.findall(r"\d+|[xy]|[-+*()]|\S", src)
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else None

    def take():
        nonlocal pos
        pos += 1
        return toks[pos - 1]

    def expr():
        node = term()
        while peek() in ("+", "-"):
            node = ("add" if take() == "+" else "sub", node, term())
        return node

    def term():
        node = unary()
        while peek() == "*":
            take()
            node = ("mul", node, unary())
        return node

    def unary():
        if peek() == "-":
            take()
            return ("neg", unary())
        return atom()

    def atom():
        t = peek()
        if t is None:
            raise SyntaxError("unexpected end of expression")
        take()
        if t.isdigit():
            return ("num", wrap(int(t)))
        if t in ("x", "y"):
            return ("var", t)
        if t == "(":
            node = expr()
            if peek() != ")":
                raise SyntaxError("missing )")
            take()
            return node
        raise SyntaxError(f"unexpected {t!r}")

    tree = expr()
    if peek() is not None:
        raise SyntaxError(f"unexpected {peek()!r}")
    return tree


# ---------- 2. the slow way: walk the tree ----------
def evaluate(t, x, y):
    k = t[0]
    if k == "num":
        return t[1]
    if k == "var":
        return x if t[1] == "x" else y
    if k == "neg":
        return wrap(-evaluate(t[1], x, y))
    a, b = evaluate(t[1], x, y), evaluate(t[2], x, y)
    return wrap(a + b if k == "add" else a - b if k == "sub" else a * b)


# ---------- 3. optimization: compute constant parts once ----------
def fold(t):
    if t[0] in ("num", "var"):
        return t
    parts = [fold(c) for c in t[1:]]
    if all(p[0] == "num" for p in parts):
        return ("num", evaluate((t[0], *parts), 0, 0))
    return (t[0], *parts)


# ---------- 4. the JIT: tree -> x86-64 machine code ----------
class Asm:
    def __init__(self):
        self.code, self.listing = bytearray(), []

    def emit(self, text, *byte_values):
        data = bytes(byte_values)
        self.code += data
        self.listing.append((text, data.hex(" ")))


def generate(t, a):
    """A stack machine: every sub-expression leaves its result on the CPU stack."""
    k = t[0]
    if k == "num":
        a.emit(f"mov rax, {t[1]}", 0x48, 0xB8, *struct.pack("<q", t[1]))
        a.emit("push rax", 0x50)
    elif k == "var":                                   # x arrives in rdi, y in rsi
        a.emit("push rdi", 0x57) if t[1] == "x" else a.emit("push rsi", 0x56)
    elif k == "neg":
        generate(t[1], a)
        a.emit("pop rax", 0x58)
        a.emit("neg rax", 0x48, 0xF7, 0xD8)
        a.emit("push rax", 0x50)
    else:
        generate(t[1], a)
        generate(t[2], a)
        a.emit("pop rcx", 0x59)                        # right side
        a.emit("pop rax", 0x58)                        # left side
        if k == "add":
            a.emit("add rax, rcx", 0x48, 0x01, 0xC8)
        elif k == "sub":
            a.emit("sub rax, rcx", 0x48, 0x29, 0xC8)
        else:
            a.emit("imul rax, rcx", 0x48, 0x0F, 0xAF, 0xC1)
        a.emit("push rax", 0x50)


def assemble(tree):
    a = Asm()
    generate(tree, a)
    a.emit("pop rax", 0x58)                            # the result goes back in rax
    a.emit("ret", 0xC3)
    return a


class NativeCode:
    """Machine code in executable memory, callable like a Python function."""
    PROT_READ, PROT_WRITE, PROT_EXEC = 1, 2, 4
    MAP_PRIVATE, MAP_ANONYMOUS = 0x02, 0x20

    def __init__(self, code):
        if platform.system() != "Linux" or platform.machine() not in ("x86_64", "AMD64"):
            raise RuntimeError("this JIT needs Linux on an x86-64 CPU")
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mmap.restype = ctypes.c_void_p
        libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int,
                              ctypes.c_int, ctypes.c_int, ctypes.c_long]
        self.size = 4096
        addr = libc.mmap(None, self.size, self.PROT_READ | self.PROT_WRITE,
                         self.MAP_PRIVATE | self.MAP_ANONYMOUS, -1, 0)
        if addr in (None, 2 ** 64 - 1):
            raise RuntimeError("cannot allocate memory")
        ctypes.memmove(addr, bytes(code), len(code))                     # 1. write the code
        if libc.mprotect(ctypes.c_void_p(addr), self.size, self.PROT_READ | self.PROT_EXEC) != 0:
            raise RuntimeError("cannot make the memory executable")      # 2. then allow running it
        self.libc, self.addr = libc, addr
        self.fn = ctypes.CFUNCTYPE(ctypes.c_int64, ctypes.c_int64, ctypes.c_int64)(addr)

    def __call__(self, x, y):
        return self.fn(x, y)

    def free(self):
        self.libc.munmap(ctypes.c_void_p(self.addr), self.size)


# ---------- 5. tiers: interpret first, compile when the function is "hot" ----------
class Function:
    def __init__(self, source, threshold=3):
        self.tree = fold(parse(source))
        self.threshold, self.calls, self.native, self.asm = threshold, 0, None, None

    def __call__(self, x=0, y=0):
        x, y = wrap(x), wrap(y)
        if self.native:
            return self.native(x, y)
        self.calls += 1
        if self.calls >= self.threshold:                # hot: compile it now
            self.asm = assemble(self.tree)
            self.native = NativeCode(self.asm.code)
        return evaluate(self.tree, x, y)

    def listing(self):
        asm = self.asm or assemble(self.tree)
        return "\n".join(f"  {text:<22} {hexa}" for text, hexa in asm.listing)
