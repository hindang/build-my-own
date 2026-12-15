class Obj:
    def __init__(self, name):
        self.name = name
        self.refs = []
        self.marked = False


class Heap:
    def __init__(self, threshold=None):
        self.objects = []
        self.roots = []
        self.threshold = threshold
        self.collections = 0

    def alloc(self, name):
        if self.threshold and len(self.objects) >= self.threshold:
            freed = self.collect()
            print(f"  auto-collect triggered, freed {freed}")
        obj = Obj(name)
        self.objects.append(obj)
        return obj

    def mark(self):
        stack = list(self.roots)
        while stack:
            obj = stack.pop()
            if obj.marked:
                continue
            obj.marked = True
            stack.extend(obj.refs)

    def sweep(self):
        dead = [o.name for o in self.objects if not o.marked]
        self.objects = [o for o in self.objects if o.marked]
        for o in self.objects:
            o.marked = False
        return dead

    def collect(self):
        self.mark()
        dead = self.sweep()
        self.collections += 1
        return dead

    def names(self):
        return [o.name for o in self.objects]


if __name__ == "__main__":
    print("cycle test")
    heap = Heap()
    a, b, c, d, e, f = (heap.alloc(n) for n in "abcdef")
    a.refs = [b]        # a -> b
    b.refs = [a, f]     # b -> a (cycle) and b -> f
    c.refs = [d]        # c <-> d is a cycle nobody can reach
    d.refs = [c]
    e.refs = [e]        # e points to itself, unreachable
    heap.roots.append(a)
    freed = heap.collect()
    print("freed:", freed)
    print("alive:", heap.names())
    assert freed == ["c", "d", "e"] and heap.names() == ["a", "b", "f"]

    print("drop the root")
    heap.roots.clear()
    freed = heap.collect()
    print("freed:", freed)
    print("alive:", heap.names())
    assert freed == ["a", "b", "f"] and heap.names() == []

    print("auto-collect test")
    heap = Heap(threshold=5)
    heap.roots.append(heap.alloc("root"))
    for i in range(12):
        heap.alloc(f"tmp{i}")
    print("alive:", heap.names())
    print("collections:", heap.collections)
    assert heap.collections == 2 and "root" in heap.names()
    print("PASS")
