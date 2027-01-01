from lang import run, compile_source, disassemble, LangError, Function


def output(src, **limits):
    lines = []
    run(src, out=lines.append, **limits)
    return lines


def error(src, **limits):
    try:
        output(src, **limits)
    except LangError as e:
        return e
    raise AssertionError("expected an error")


# 1. expressions and precedence
print("1. expressions:", output('print(2 + 3 * 4, (2 + 3) * 4, 7 / 2, 6 / 3, 7 % 3, -2 * 3)\n'
                                'print("mini" + "lang", 1 < 2, "a" == "a", 1 == true, not nil)'))
assert output("print(2 + 3 * 4, (2 + 3) * 4, 7 / 2, 6 / 3, 7 % 3, -2 * 3)") == ["14 20 3.5 2 1 -6"]
assert output('print("a" + "b", 1 < 2, 1 == true, not nil, nil == nil)') == ["ab true false true true"]

# 2. variables, if/else, while
prog = """
let total = 0
let i = 1
while i <= 100 { total = total + i
                 i = i + 1 }
if total == 5050 { print("sum ok:", total) } else { print("wrong") }
"""
print("2. loop:", output(prog))
assert output(prog) == ["sum ok: 5050"]

# 3. functions and recursion
fib = """
fn fib(n) {
    if n < 2 { return n }
    return fib(n - 1) + fib(n - 2)
}
fn fact(n) { if n <= 1 { return 1 } return n * fact(n - 1) }
print(fib(20), fact(10))
"""
print("3. recursion:", output(fib))
assert output(fib) == ["6765 3628800"]

# 4. scope: function variables are local, globals are shared
scope = """
let x = "global"
fn f() { let x = "local"  return x }
fn g() { x = "changed by g" }
print(f(), x)
g()
print(x)
"""
print("4. scope:", output(scope))
assert output(scope) == ["local global", "changed by g"]

# 5. lists
lists = """
let primes = []
let n = 2
while len(primes) < 8 {
    let ok = true
    let i = 0
    while i < len(primes) { if n % primes[i] == 0 { ok = false } i = i + 1 }
    if ok { push(primes, n) }
    n = n + 1
}
primes[0] = 1
print(primes, len(primes), "abc"[1])
"""
print("5. lists:", output(lists))
assert output(lists) == ['[1, 3, 5, 7, 11, 13, 17, 19] 8 b']

# 6. short circuit: the right side is never evaluated
sc = 'fn boom() { print("boom!") return true }\nprint(false and boom(), true or boom())\nprint(nil or "default")'
print("6. short circuit:", output(sc))
assert output(sc) == ["false true", "default"]

# 7. fizzbuzz as a normal program
fb = """
let i = 1
let out = []
while i <= 15 {
    if i % 15 == 0 { push(out, "FizzBuzz") }
    else if i % 3 == 0 { push(out, "Fizz") }
    else if i % 5 == 0 { push(out, "Buzz") }
    else { push(out, str(i)) }
    i = i + 1
}
print(out)
"""
print("7. fizzbuzz:", output(fb)[0])
assert output(fb)[0].startswith('["1", "2", "Fizz", "4", "Buzz"') and output(fb)[0].endswith('"FizzBuzz"]')

# 8. bytecode
code = compile_source("fn add(a, b) { return a + b }\nprint(add(1, 2))")
print("\n8. bytecode of the main program:")
print(disassemble(code))
fn = [arg for op, arg, _ in code if isinstance(arg, Function)][0]
print("   bytecode of add():")
print("\n".join("   " + l for l in disassemble(fn.code).splitlines()))
assert [op for op, _, _ in fn.code] == ["LOAD_L", "LOAD_L", "BIN", "RETURN", "CONST", "RETURN"]

# 9. errors carry line numbers and a call stack
e1 = error("let a = 1\nprint(b)")
e2 = error("fn half(x) {\n  return x / 0\n}\nfn run() {\n  return half(4)\n}\nrun()")
e3 = error('print("a" + 1)')
e4 = error("fn f(a) { return a }\nf(1, 2)")
e5 = error("fn loop(n) { return loop(n + 1) }\nloop(0)")
e6 = error("while true { }", max_steps=10_000)
e7 = error("let l = [1, 2]\nprint(l[5])")
print("\n9. runtime errors:")
print("  ", str(e2).replace("\n", "\n   "))
for e in (e1, e3, e4, e5, e6, e7):
    print("  ", str(e).splitlines()[0])
assert e1.message == "undefined variable 'b'" and e1.line == 2
assert e2.message == "division by zero" and e2.line == 2
assert [t.split(" (")[0] for t in e2.trace] == ["half", "run", "main"]
assert "cannot use '+'" in e3.message and "takes 1 argument" in e4.message
assert "stack overflow" in e5.message and "step limit" in e6.message and "out of range" in e7.message

# 10. syntax errors are reported with the line, before anything runs
for bad, want in (("let = 5", "expected a name"), ("print(1 +)", "unexpected )"),
                  ("if true { print(1)", "missing '}'"), ("return 5", "outside a function"),
                  ('print("x)', "unterminated string")):
    e = error(bad)
    assert want in e.message, (bad, e.message)
print("\n10. syntax errors: caught before running")
print("PASS")
