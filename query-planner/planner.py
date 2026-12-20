import operator
import re

OPS = {"=": operator.eq, "<": operator.lt, ">": operator.gt,
       "<=": operator.le, ">=": operator.ge}


# ---------- parser ----------
def literal(tok):
    if tok.startswith("'"):
        return tok[1:-1]
    return float(tok) if "." in tok else int(tok)


def parse(sql):
    toks = re.findall(r"'[^']*'|\d+\.?\d*|[A-Za-z_]\w*(?:\.\w+)?|<=|>=|=|<|>|,|\*", sql)

    def peek():
        return toks[0].upper() if toks else None

    def take(expect=None):
        if not toks:
            raise SyntaxError("unexpected end of query")
        tok = toks.pop(0)
        if expect and tok.upper() != expect:
            raise SyntaxError(f"expected {expect}, got {tok}")
        return tok

    take("SELECT")
    cols = [take()]
    while peek() == ",":
        take()
        cols.append(take())
    take("FROM")
    table = take()
    join = None
    if peek() == "JOIN":
        take()
        jt = take()
        take("ON")
        left = take()
        take("=")
        join = (jt, left, take())
    where = []
    if peek() == "WHERE":
        take()
        while True:
            col, op = take(), take()
            if op not in OPS:
                raise SyntaxError(f"unknown operator {op}")
            where.append((col, op, literal(take())))
            if peek() != "AND":
                break
            take()
    if toks:
        raise SyntaxError(f"unexpected {toks[0]}")
    return {"cols": cols, "table": table, "join": join, "where": where}


# ---------- data ----------
class Table:
    def __init__(self, name, cols, rows, indexes=()):
        self.name, self.cols, self.rows = name, cols, rows
        self.stats = {c: len({r[c] for r in rows}) for c in cols}    # distinct values
        self.index = {c: {} for c in indexes}
        for i, r in enumerate(rows):
            for c in self.index:
                self.index[c].setdefault(r[c], []).append(i)


def fmt(conds):
    return " AND ".join(f"{c} {op} {v!r}" for c, op, v in conds)


# ---------- plan nodes ----------
class Node:
    children = ()
    actual = None

    def run(self):
        out = self._run()
        self.actual = len(out)
        return out

    def explain(self, depth=0):
        act = "" if self.actual is None else f" actual={self.actual}"
        print("  " * depth + f"{self.label()}  (est={self.rows} cost={self.cost}{act})")
        for c in self.children:
            c.explain(depth + 1)


def passes(row, conds):
    return all(OPS[op](row[c], v) for c, op, v in conds)


def prefixed(table, r):
    return {f"{table.name}.{c}": r[c] for c in table.cols}


def estimate(n, conds, stats):
    for c, op, _ in conds:
        n = n / stats[c] if op == "=" else n / 3
    return max(1, round(n))


class SeqScan(Node):
    def __init__(self, table, conds, stats):
        self.table, self.conds = table, conds
        self.rows, self.cost = estimate(len(table.rows), conds, stats), len(table.rows)

    def label(self):
        return f"SeqScan {self.table.name}" + (f"  filter: {fmt(self.conds)}" if self.conds else "")

    def _run(self):
        return [p for r in self.table.rows
                if passes(p := prefixed(self.table, r), self.conds)]


class IndexScan(Node):
    def __init__(self, table, key, rest, stats):
        self.table, self.key, self.rest = table, key, rest      # key = (col, '=', value)
        self.rows = estimate(len(table.rows), [key] + rest, stats)
        self.cost = 1 + estimate(len(table.rows), [key], stats)

    def label(self):
        col, _, v = self.key
        extra = f"  filter: {fmt(self.rest)}" if self.rest else ""
        return f"IndexScan {self.table.name} using {col} = {v!r}{extra}"

    def _run(self):
        col, _, v = self.key
        ids = self.table.index[col.split(".")[1]].get(v, [])
        out = [prefixed(self.table, self.table.rows[i]) for i in ids]
        return [p for p in out if passes(p, self.rest)]


class Filter(Node):
    def __init__(self, child, conds, stats):
        self.child, self.conds, self.children = child, conds, (child,)
        self.rows, self.cost = estimate(child.rows, conds, stats), child.cost

    def label(self):
        return f"Filter  {fmt(self.conds)}"

    def _run(self):
        return [r for r in self.child.run() if passes(r, self.conds)]


class NestedLoopJoin(Node):
    def __init__(self, left, right, lcol, rcol, rows):
        self.left, self.right, self.lcol, self.rcol = left, right, lcol, rcol
        self.children, self.rows = (left, right), rows
        self.cost = left.cost + right.cost + left.rows * right.rows

    def label(self):
        return f"NestedLoopJoin {self.lcol} = {self.rcol}"

    def _run(self):
        rights = self.right.run()
        return [{**a, **b} for a in self.left.run() for b in rights if a[self.lcol] == b[self.rcol]]


class HashJoin(Node):
    def __init__(self, left, right, lcol, rcol, rows):
        self.left, self.right, self.lcol, self.rcol = left, right, lcol, rcol
        self.children, self.rows = (left, right), rows
        self.cost = left.cost + right.cost + left.rows + right.rows

    def label(self):
        return f"HashJoin {self.lcol} = {self.rcol}"

    def _run(self):
        buckets = {}
        for b in self.right.run():                    # build a hash table on the right side
            buckets.setdefault(b[self.rcol], []).append(b)
        return [{**a, **b} for a in self.left.run() for b in buckets.get(a[self.lcol], [])]


class Project(Node):
    def __init__(self, child, cols):
        self.child, self.cols, self.children = child, cols, (child,)
        self.rows, self.cost = child.rows, child.cost

    def label(self):
        return f"Project {', '.join(self.cols)}"

    def _run(self):
        return [{c: r[c] for c in self.cols} for r in self.child.run()]


# ---------- planner ----------
class Planner:
    def __init__(self, tables):
        self.tables = {t.name: t for t in tables}
        self.stats = {f"{t.name}.{c}": d for t in tables for c, d in t.stats.items()}

    def resolve(self, col, names):
        if "." in col:
            t, c = col.split(".")
            if t not in names or c not in self.tables[t].cols:
                raise NameError(f"unknown column {col}")
            return col
        found = [n for n in names if col in self.tables[n].cols]
        if len(found) != 1:
            raise NameError(f"column {col} is " + ("ambiguous" if found else "unknown"))
        return f"{found[0]}.{col}"

    def access_path(self, table, conds, optimize):
        if not optimize:
            return SeqScan(table, [], self.stats)
        best = SeqScan(table, conds, self.stats)
        for c in conds:
            if c[1] == "=" and c[0].split(".")[1] in table.index:
                rest = [x for x in conds if x is not c]
                cand = IndexScan(table, c, rest, self.stats)
                if cand.cost < best.cost:
                    best = cand
        return best

    def plan(self, sql, optimize=True):
        q = parse(sql)
        names = [q["table"]] + ([q["join"][0]] if q["join"] else [])
        for n in names:
            if n not in self.tables:
                raise NameError(f"no such table: {n}")
        conds = [(self.resolve(c, names), op, v) for c, op, v in q["where"]]
        if q["cols"] == ["*"]:
            cols = [f"{n}.{c}" for n in names for c in self.tables[n].cols]
        else:
            cols = [self.resolve(c, names) for c in q["cols"]]
        scans = {n: self.access_path(self.tables[n], [c for c in conds if c[0].split(".")[0] == n],
                                     optimize) for n in names}
        top = scans[names[0]]
        if q["join"]:
            _, a, b = q["join"]
            lcol, rcol = self.resolve(a, names), self.resolve(b, names)
            if lcol.split(".")[0] != names[0]:
                lcol, rcol = rcol, lcol
            left, right = scans[names[0]], scans[names[1]]
            rows = max(1, left.rows * right.rows // max(self.stats[lcol], self.stats[rcol]))
            nlj = NestedLoopJoin(left, right, lcol, rcol, rows)
            hj = HashJoin(left, right, lcol, rcol, rows)
            top = hj if optimize and hj.cost < nlj.cost else nlj
        if not optimize and conds:
            top = Filter(top, conds, self.stats)
        return Project(top, cols)
