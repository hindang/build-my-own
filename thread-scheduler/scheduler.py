import heapq
from collections import deque


class Sleep:
    """A request a task yields to say: wake me up in N ticks."""
    def __init__(self, ticks):
        self.ticks = ticks


class Task:
    def __init__(self, tid, name, gen):
        self.tid = tid
        self.name = name
        self.gen = gen


class Scheduler:
    def __init__(self):
        self.ready = deque()      # tasks waiting for the CPU
        self.sleeping = []        # heap of (wake_time, tid, task)
        self.time = 0             # one tick = one task step
        self.next_tid = 1
        self.trace = []           # (time, task name) for every step

    def spawn(self, name, gen):
        task = Task(self.next_tid, name, gen)
        self.next_tid += 1
        self.ready.append(task)
        return task

    def _wake_sleepers(self):
        while self.sleeping and self.sleeping[0][0] <= self.time:
            _, _, task = heapq.heappop(self.sleeping)
            self.ready.append(task)

    def run(self):
        while self.ready or self.sleeping:
            self._wake_sleepers()
            if not self.ready:                 # everyone sleeps: jump ahead
                self.time = self.sleeping[0][0]
                continue
            task = self.ready.popleft()        # pick the next task
            self.trace.append((self.time, task.name))
            try:
                request = next(task.gen)       # run it for one step
            except StopIteration:
                print(f"[t={self.time}] {task.name} finished")
                self.time += 1
                continue
            self.time += 1
            if isinstance(request, Sleep):
                wake = self.time + request.ticks
                heapq.heappush(self.sleeping, (wake, task.tid, task))
            else:
                self.ready.append(task)        # back of the queue

