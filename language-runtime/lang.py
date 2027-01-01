import sys

KEYWORDS = {"let", "fn", "if", "else", "while", "return", "true", "false", "nil", "and", "or", "not"}


class LangError(Exception):
    def __init__(self, message, line, trace=()):
        super().__init__(message)
        self.message, self.line, self.trace = message, line, list(trace)

    def __str__(self):
        return "\n".join([f"Error: {self.message} (line {self.line})"] + [f"  at {t}" for t in self.trace])


# ---------- 1. lexer: text -> tokens ----------
def lex(src):
    tokens, i, line = [], 0, 1
    while i < len(src):
        c = src[i]
        if c == "\n":
            line, i = line + 1, i + 1
        elif c in " \t\r":
            i += 1
        elif c == "#":
            while i < len(src) and src[i] != "\n":
                i += 1
        elif c.isdigit():
            j = i
            while j < len(src) and (src[j].isdigit() or src[j] == "."):
                j += 1
            text = src[i:j]
            tokens.append(("num", float(text) if "." in text else int(text), line))
            i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < len(src) and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            tokens.append(("kw" if word in KEYWORDS else "id", word, line))
            i = j
        elif c == '"':
            j = src.find('"', i + 1)
            if j < 0:
                raise LangError("unterminated string", line)
            tokens.append(("str", src[i + 1:j], line))
            i = j + 1
        elif src[i:i + 2] in ("==", "!=", "<=", ">="):
            tokens.append(("op", src[i:i + 2], line))
            i += 2
        elif c in "+-*/%<>=(){}[],;":
            tokens.append(("op", c, line))
            i += 1
        else:
            raise LangError(f"unexpected character '{c}'", line)
    tokens.append(("eof", None, line))
    return tokens


# ---------- 2. parser: tokens -> tree (tuples) ----------
class Parser:
    def __init__(self, tokens):
        self.t, self.p = tokens, 0

    def peek(self):
        return self.t[self.p]

    def next(self):
        tok = self.t[self.p]
        self.p += 1
        return tok

    def at(self, value):
        return self.peek()[1] == value and self.peek()[0] in ("op", "kw")

    def accept(self, value):
        if self.at(value):
            return self.next()

    def expect(self, value):
        if not self.at(value):
            kind, v, line = self.peek()
            raise LangError(f"expected '{value}' but found {v if v is not None else 'end of file'}", line)
        return self.next()

    def name(self):
        kind, v, line = self.next()
        if kind != "id":
            raise LangError("expected a name", line)
        return v

    def program(self):
        body = []
        while self.peek()[0] != "eof":
            body.append(self.statement())
        return body

    def block(self):
        self.expect("{")
        body = []
        while not self.at("}"):
            if self.peek()[0] == "eof":
                raise LangError("missing '}'", self.peek()[2])
            body.append(self.statement())
        self.expect("}")
        return body

    def statement(self):
        kind, v, line = self.peek()
        if self.accept("let"):
            name = self.name()
            self.expect("=")
            node = ("let", name, self.expr(), line)
        elif self.accept("fn"):
            name = self.name()
            self.expect("(")
            params = []
            while not self.at(")"):
                params.append(self.name())
                if not self.accept(","):
                    break
            self.expect(")")
            return ("fn", name, params, self.block(), line)
        elif self.accept("if"):
            cond, then, other = self.expr(), self.block(), []
            if self.accept("else"):
                other = [self.statement()] if self.at("if") else self.block()
            return ("if", cond, then, other, line)
        elif self.accept("while"):
            return ("while", self.expr(), self.block(), line)
        elif self.accept("return"):
            value = ("nil", line) if self.at("}") or self.at(";") or self.peek()[0] == "eof" else self.expr()
            node = ("return", value, line)
        else:
            target = self.expr()
            if self.accept("="):
                if target[0] not in ("var", "index"):
                    raise LangError("cannot assign to this", line)
                node = ("assign", target, self.expr(), line)
            else:
                node = ("expr", target, line)
        self.accept(";")
        return node

    def expr(self):
        return self.binary(0)

    LEVELS = [["or"], ["and"], ["==", "!="], ["<", "<=", ">", ">="], ["+", "-"], ["*", "/", "%"]]

    def binary(self, level):
        if level == len(self.LEVELS):
            return self.unary()
        left = self.binary(level + 1)
        while self.peek()[0] in ("op", "kw") and self.peek()[1] in self.LEVELS[level]:
            op, line = self.next()[1], self.peek()[2]
            left = ("bin", op, left, self.binary(level + 1), line)
        return left

    def unary(self):
        kind, v, line = self.peek()
        if self.accept("-") or self.accept("not"):
            return ("un", v, self.unary(), line)
        return self.postfix()

    def postfix(self):
        node = self.primary()
        while True:
            line = self.peek()[2]
            if self.accept("("):
                args = []
                while not self.at(")"):
                    args.append(self.expr())
                    if not self.accept(","):
                        break
                self.expect(")")
                node = ("call", node, args, line)
            elif self.accept("["):
                idx = self.expr()
                self.expect("]")
                node = ("index", node, idx, line)
            else:
                return node

    def primary(self):
        kind, v, line = self.next()
        if kind in ("num", "str"):
            return ("const", v, line)
        if kind == "id":
            return ("var", v, line)
        if kind == "kw" and v in ("true", "false", "nil"):
            return ("const", {"true": True, "false": False, "nil": None}[v], line)
        if v == "(" and kind == "op":
            e = self.expr()
            self.expect(")")
            return e
        if v == "[" and kind == "op":
            items = []
            while not self.at("]"):
                items.append(self.expr())
                if not self.accept(","):
                    break
            self.expect("]")
            return ("list", items, line)
        raise LangError(f"unexpected {v if v is not None else 'end of file'}", line)


# ---------- 3. compiler: tree -> bytecode ----------
class Function:
    def __init__(self, name, params, code):
        self.name, self.params, self.code = name, params, code


class Compiler:
    def __init__(self, params=None):
        self.code = []
        self.locals = None if params is None else set(params)        # None = top level (everything is global)

    def emit(self, op, arg=None, line=0):
        self.code.append([op, arg, line])
        return len(self.code) - 1

    def patch(self, at):
        self.code[at][1] = len(self.code)

    def store(self, name, line):
        self.emit("STORE_L" if self.locals is not None and name in self.locals else "STORE_G", name, line)

    def stmts(self, body):
        for s in body:
            self.stmt(s)

    def stmt(self, s):
        kind = s[0]
        if kind == "let":
            self.expr(s[2])
            if self.locals is not None:
                self.locals.add(s[1])
            self.store(s[1], s[3])
        elif kind == "assign":
            target, line = s[1], s[3]
            if target[0] == "var":
                self.expr(s[2])
                self.store(target[1], line)
            else:
                self.expr(target[1]); self.expr(target[2]); self.expr(s[2])
                self.emit("STORE_INDEX", None, line)
        elif kind == "expr":
            self.expr(s[1])
            self.emit("POP", None, s[2])
        elif kind == "if":
            self.expr(s[1])
            jf = self.emit("JUMP_IF_FALSE", None, s[4])
            self.stmts(s[2])
            jend = self.emit("JUMP", None, s[4])
            self.patch(jf)
            self.stmts(s[3])
            self.patch(jend)
        elif kind == "while":
            top = len(self.code)
            self.expr(s[1])
            jf = self.emit("JUMP_IF_FALSE", None, s[3])
            self.stmts(s[2])
            self.emit("JUMP", top, s[3])
            self.patch(jf)
        elif kind == "fn":
            if self.locals is not None:
                self.locals.add(s[1])
            inner = Compiler(s[2])
            inner.stmts(s[3])
            inner.emit("CONST", None, s[4]); inner.emit("RETURN", None, s[4])
            self.emit("CONST", Function(s[1], s[2], inner.code), s[4])
            self.store(s[1], s[4])
        elif kind == "return":
            if self.locals is None:
                raise LangError("'return' outside a function", s[2])
            self.expr(s[1])
            self.emit("RETURN", None, s[2])

    def expr(self, e):
        kind, line = e[0], e[-1]
        if kind == "const":
            self.emit("CONST", e[1], line)
        elif kind == "nil":
            self.emit("CONST", None, line)
        elif kind == "var":
            self.emit("LOAD_L" if self.locals is not None and e[1] in self.locals else "LOAD_G", e[1], line)
        elif kind == "list":
            for item in e[1]:
                self.expr(item)
            self.emit("LIST", len(e[1]), line)
        elif kind == "index":
            self.expr(e[1]); self.expr(e[2])
            self.emit("INDEX", None, line)
        elif kind == "call":
            self.expr(e[1])
            for a in e[2]:
                self.expr(a)
            self.emit("CALL", len(e[2]), line)
        elif kind == "un":
            self.expr(e[2])
            self.emit("NOT" if e[1] == "not" else "NEG", None, line)
        elif kind == "bin":
            op = e[1]
            if op in ("and", "or"):                      # short circuit: the right side may never run
                self.expr(e[2])
                j = self.emit("JUMP_IF_FALSE_KEEP" if op == "and" else "JUMP_IF_TRUE_KEEP", None, line)
                self.emit("POP", None, line)
                self.expr(e[3])
                self.patch(j)
            else:
                self.expr(e[2]); self.expr(e[3])
                self.emit("BIN", op, line)


def compile_source(src):
    tree = Parser(lex(src)).program()
    c = Compiler()
    c.stmts(tree)
    return c.code


def disassemble(code):
    return "\n".join(f"{i:3}  {op:<18} {'' if arg is None else (arg.name + '()' if isinstance(arg, Function) else repr(arg))}"
                     for i, (op, arg, line) in enumerate(code))


# ---------- 4. the runtime: a stack machine ----------
def show(v):
    if v is None:
        return "nil"
    if v is True or v is False:
        return "true" if v else "false"
    if isinstance(v, list):
        return "[" + ", ".join(show(x) if not isinstance(x, str) else f'"{x}"' for x in v) + "]"
    return str(v)


class Frame:
    def __init__(self, func, code):
        self.func, self.code, self.ip, self.locals = func, code, 0, {}


class VM:
    def __init__(self, out=print, max_depth=100, max_steps=1_000_000):
        self.out, self.max_depth, self.max_steps = out, max_depth, max_steps
        self.globals = {"print": lambda *a: self.out(" ".join(show(x) if not isinstance(x, str) else x for x in a)),
                        "len": lambda x: len(x), "str": show,
                        "push": lambda lst, x: lst.append(x), "int": lambda x: int(x)}

    def run(self, code):
        frames, stack, steps = [Frame("main", code)], [], 0

        def fail(message, line):
            raise LangError(message, line, [f"{f.func} (line {f.code[max(f.ip - 1, 0)][2]})" for f in reversed(frames)])

        while True:
            f = frames[-1]
            if f.ip >= len(f.code):
                return
            op, arg, line = f.code[f.ip]
            f.ip += 1
            steps += 1
            if steps > self.max_steps:
                fail("step limit exceeded (infinite loop?)", line)
            if op == "CONST":
                stack.append(arg)
            elif op == "POP":
                stack.pop()
            elif op == "LOAD_G":
                if arg not in self.globals:
                    fail(f"undefined variable '{arg}'", line)
                stack.append(self.globals[arg])
            elif op == "STORE_G":
                self.globals[arg] = stack.pop()
            elif op == "LOAD_L":
                if arg not in f.locals:
                    fail(f"variable '{arg}' used before it was set", line)
                stack.append(f.locals[arg])
            elif op == "STORE_L":
                f.locals[arg] = stack.pop()
            elif op == "BIN":
                b, a = stack.pop(), stack.pop()
                try:
                    stack.append(self.binary(arg, a, b))
                except LangError as e:
                    fail(e.message, line)
            elif op == "NEG":
                v = stack.pop()
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    fail("can only negate a number", line)
                stack.append(-v)
            elif op == "NOT":
                stack.append(not self.truthy(stack.pop()))
            elif op == "JUMP":
                f.ip = arg
            elif op == "JUMP_IF_FALSE":
                if not self.truthy(stack.pop()):
                    f.ip = arg
            elif op == "JUMP_IF_FALSE_KEEP":
                if not self.truthy(stack[-1]):
                    f.ip = arg
            elif op == "JUMP_IF_TRUE_KEEP":
                if self.truthy(stack[-1]):
                    f.ip = arg
            elif op == "LIST":
                items = stack[len(stack) - arg:]
                del stack[len(stack) - arg:]
                stack.append(items)
            elif op == "INDEX":
                i, obj = stack.pop(), stack.pop()
                if not isinstance(obj, (list, str)) or not isinstance(i, int) or isinstance(i, bool):
                    fail("can only index a list or string with a number", line)
                if not 0 <= i < len(obj):
                    fail(f"index {i} out of range (length {len(obj)})", line)
                stack.append(obj[i])
            elif op == "STORE_INDEX":
                v, i, obj = stack.pop(), stack.pop(), stack.pop()
                if not isinstance(obj, list) or not isinstance(i, int) or not 0 <= i < len(obj):
                    fail("bad list assignment", line)
                obj[i] = v
            elif op == "CALL":
                args = stack[len(stack) - arg:]
                del stack[len(stack) - arg:]
                callee = stack.pop()
                if isinstance(callee, Function):
                    if len(args) != len(callee.params):
                        fail(f"{callee.name}() takes {len(callee.params)} argument(s) but got {len(args)}", line)
                    if len(frames) >= self.max_depth:
                        fail("stack overflow (too much recursion)", line)
                    frame = Frame(callee.name, callee.code)
                    frame.locals = dict(zip(callee.params, args))
                    frames.append(frame)
                elif callable(callee):
                    try:
                        stack.append(callee(*args))
                    except Exception as e:
                        fail(f"{type(e).__name__}: {e}", line)
                else:
                    fail("can only call functions", line)
            elif op == "RETURN":
                value = stack.pop()
                frames.pop()
                if not frames:
                    return
                stack.append(value)

    @staticmethod
    def truthy(v):
        return v is not None and v is not False

    @staticmethod
    def binary(op, a, b):
        num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
        if op == "==":
            return a == b and type(a) == type(b) or (num(a) and num(b) and a == b)
        if op == "!=":
            return not VM.binary("==", a, b)
        if op == "+" and isinstance(a, str) and isinstance(b, str):
            return a + b
        if op == "+" and isinstance(a, list) and isinstance(b, list):
            return a + b
        if not (num(a) and num(b)):
            if op in ("<", "<=", ">", ">=") and isinstance(a, str) and isinstance(b, str):
                return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]
            raise LangError(f"cannot use '{op}' on {show(a)} and {show(b)}", 0)
        if op == "+": return a + b
        if op == "-": return a - b
        if op == "*": return a * b
        if op in ("/", "%"):
            if b == 0:
                raise LangError("division by zero", 0)
            if op == "%":
                return a % b
            r = a / b
            return int(r) if r == int(r) else r
        return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]


def run(src, out=print, **limits):
    vm = VM(out, **limits)
    vm.run(compile_source(src))
    return vm


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--dis"]
    if not args:
        sys.exit("usage: python3 lang.py [--dis] program.mini")
    source = open(args[0]).read()
    try:
        if "--dis" in sys.argv:
            print(disassemble(compile_source(source)))
        else:
            run(source)
    except LangError as e:
        sys.exit(str(e))
