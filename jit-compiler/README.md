# jit-compiler: a JIT compiler that generates x86-64 machine code in Python

A small just-in-time compiler built from scratch, with no dependencies. It translates arithmetic expressions into real x86-64 machine code at run time, places it in executable memory, and calls it. I wrote it to understand how JIT engines work.

## How it works

- **Parser:** turns `x*y + 1` into a tree.
- **Constant folding:** parts without variables (like `2*3`) are computed once, before generating code.
- **Code generation:** a stack machine that emits x86-64 instructions (`push`, `pop`, `add`, `sub`, `imul`, `neg`, `ret`) as raw bytes.
- **Executable memory:** `mmap` a page, write the bytes, `mprotect` it to read + execute, and wrap its address with `ctypes`.
- **Tiers:** a function runs in the interpreter first and is compiled when it has been called 3 times.
- **Testing:** 300 random programs on 3000 random inputs must give identical results in machine code and in the interpreter, including 64-bit overflow.

Linux on an x86-64 CPU only.

## Run

```bash
python3 demo.py
```

## Next

Division (with a check for zero), comparisons and `if`, loops compiled to jumps, register allocation instead of the stack, and ARM64 support.
