# build-your-own

One small project slice per day: I rebuild core tools from scratch to understand how they work.

## Projects

| # | Project | Status |
|---|---------|--------|
| 02 | [Mini Git](02-mini-git) | core done |

## 02 - Mini Git (`mgit`)

A tiny version control system in Python, about 150 lines, no dependencies.

**How it works**
- Files are stored by the SHA-1 hash of their content (compressed with zlib).
- A commit points to a tree (list of files) and to its parent commit.
- `HEAD` points to the latest commit. Following the parents gives the history.

**Commands**
```bash
python3 mgit.py init                # create the .mgit repository
python3 mgit.py add <files>         # stage files
python3 mgit.py commit "message"    # save a snapshot
python3 mgit.py log                 # show the history
python3 mgit.py checkout <sha>      # restore an old snapshot
```

**Next**: `status`, branches, `diff`, nested trees.
