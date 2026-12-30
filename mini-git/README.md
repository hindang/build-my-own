# mgit: a mini Git in Python

A tiny version control system, built from scratch in about 150 lines of Python with no dependencies. I wrote it to understand how Git works inside.

## How it works

- Every file is stored under the SHA-1 hash of its content, compressed with zlib.
- A commit points to a tree (the list of files) and to its parent commit.
- `HEAD` points to the latest commit, and following the parents gives the history.

## Commands

```bash
python3 mgit.py init                # create the .mgit repository
python3 mgit.py add <files>         # stage files
python3 mgit.py commit "message"    # save a snapshot
python3 mgit.py log                 # show the history
python3 mgit.py checkout <sha>      # restore an old snapshot
```

## Next

`status`, branches, `diff`, nested trees.

