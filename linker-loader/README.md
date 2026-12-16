# linker-loader: a toy linker and loader in Python

A small linker and loader built from scratch, with no dependencies. The linker merges object files, resolves symbols and patches addresses. The loader places the program in memory and runs it on a tiny virtual machine. I wrote it to understand what happens between compiling and running a program.

## How it works

- An object file has code, a symbol table (names it defines) and relocations (places that need an address).
- The linker lays the files out one after another and writes each resolved address into the code.
- It reports `undefined symbol` and `duplicate symbol` errors.
- The loader copies the program to a base address, adds the base to every recorded fixup, and returns the entry point.

## Run

```bash
python3 demo.py
```

## Next

Read real ELF files, static libraries, sections (`.text`, `.data`), and dynamic loading.
