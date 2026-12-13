#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")#!/usr/bin/env python3
import hashlib, json, os, sys, time, zlib

DIR = ".mgit"
HEAD = os.path.join(DIR, "HEAD")
INDEX = os.path.join(DIR, "index")


# ---------- object storage ----------
def hash_object(content: bytes, kind: str = "blob") -> str:
    data = f"{kind} {len(content)}".encode() + b"\0" + content
    sha = hashlib.sha1(data).hexdigest()
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(data))
    return sha


def read_obj(sha: str):
    path = os.path.join(DIR, "objects", sha[:2], sha[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    return header.split()[0].decode(), body


def resolve(prefix: str) -> str:
    d = os.path.join(DIR, "objects", prefix[:2])
    if os.path.isdir(d):
        for name in os.listdir(d):
            if (prefix[:2] + name).startswith(prefix):
                return prefix[:2] + name
    sys.exit(f"unknown object: {prefix}")


# ---------- helpers ----------
def head():
    with open(HEAD) as f:
        return f.read().strip() or None


def load_index():
    with open(INDEX) as f:
        return json.load(f)


def save_index(index):
    with open(INDEX, "w") as f:
        json.dump(index, f)


def files_in(path):
    if os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (DIR, ".git")]
            for name in files:
                yield os.path.normpath(os.path.join(root, name))
    else:
        yield os.path.normpath(path)


# ---------- commands ----------
def cmd_init():
    os.makedirs(os.path.join(DIR, "objects"), exist_ok=True)
    open(HEAD, "w").close()
    save_index({})
    print("Initialized empty mgit repository in", os.path.abspath(DIR))


def cmd_add(paths):
    index = load_index()
    for p in paths:
        for f in files_in(p):
            with open(f, "rb") as fh:
                index[f] = hash_object(fh.read())
            print("added", f)
    save_index(index)


def cmd_commit(msg):
    index = load_index()
    if not index:
        sys.exit("nothing to commit (use 'add' first)")
    tree = "".join(f"{sha} {path}\n" for path, sha in sorted(index.items()))
    tree_sha = hash_object(tree.encode(), "tree")
    lines = [f"tree {tree_sha}"]
    if head():
        lines.append(f"parent {head()}")
    lines.append(f"time {int(time.time())}")
    body = "\n".join(lines) + "\n\n" + msg + "\n"
    sha = hash_object(body.encode(), "commit")
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"[{sha[:7]}] {msg}")


def parse_commit(sha):
    _, body = read_obj(sha)
    meta, _, msg = body.decode().partition("\n\n")
    fields = dict(line.split(" ", 1) for line in meta.splitlines())
    return fields, msg.strip()


def cmd_log():
    sha = head()
    if not sha:
        sys.exit("no commits yet")
    while sha:
        fields, msg = parse_commit(sha)
        print(f"commit {sha}")
        print(f"Date:   {time.ctime(int(fields['time']))}\n")
        print(f"    {msg}\n")
        sha = fields.get("parent")


def cmd_checkout(prefix):
    sha = resolve(prefix)
    fields, _ = parse_commit(sha)
    _, tree = read_obj(fields["tree"])
    index = {}
    for line in tree.decode().splitlines():
        blob_sha, path = line.split(" ", 1)
        _, content = read_obj(blob_sha)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        index[path] = blob_sha
    save_index(index)
    with open(HEAD, "w") as f:
        f.write(sha)
    print(f"Restored commit {sha[:7]}")


# ---------- entry point ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: mgit.py init | add <files> | commit <msg> | log | checkout <sha>")
    cmd = args[0]
    if cmd == "init":
        cmd_init()
    elif not os.path.isdir(DIR):
        sys.exit("not an mgit repository (run 'init' first)")
    elif cmd == "add":
        cmd_add(args[1:])
    elif cmd == "commit":
        cmd_commit(args[1])
    elif cmd == "log":
        cmd_log()
    elif cmd == "checkout":
        cmd_checkout(args[1])
    else:
        sys.exit(f"unknown command: {cmd}")
