# language-runtime: a programming language from scratch

`mini` is a small programming language with its own lexer, parser, bytecode compiler and stack-machine runtime, written in pure Python (no dependencies).

- **Language**: numbers, strings, booleans, `nil`, lists, `let`, `if`/`else`, `while`, functions with recursion, `and`/`or`/`not` (short-circuit), comments with `#`.
- **Builtins**: `print`, `len`, `str`, `push`, `int`.
- **Pipeline**: source -> tokens -> tree -> bytecode -> VM.
- **Runtime**: value stack, call frames, local and global variables, recursion limit, step limit.
- **Errors**: syntax errors before running; runtime errors with the line number and a call stack trace.
- **Disassembler**: `python3 lang.py --dis file.mini` prints the bytecode.

## Run

    python3 demo.py
    python3 lang.py hello.mini

## Next

- Closures (functions that capture outer variables)
- Dictionaries and a `for` loop
- A REPL
- A garbage collector for the VM's own heap
