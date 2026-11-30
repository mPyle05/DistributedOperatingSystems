import threading
import time
import random
from collections import deque

random.seed(int(time.time()))

MAX_CHAIRS = 3
NUM_STUDENTS = 6

waiting = threading.Lock()
queue = deque()
studentReady = threading.Semaphore(0)
taReady = threading.Semaphore(0)
helpDone = threading.Semaphore(0)
studentLeft = threading.Semaphore(0)

vc_lock = threading.Lock()
vc = [[0] * (NUM_STUDENTS + 1) for _ in range(NUM_STUDENTS + 1)]


def tick(pid):
    with vc_lock:
        vc[pid][pid] += 1
        return list(vc[pid])


def sync_clock(receiver, sender):
    with vc_lock:
        for i in range(len(vc[receiver])):
            vc[receiver][i] = max(vc[receiver][i], vc[sender][i])
        vc[receiver][receiver] += 1
        return list(vc[receiver])


def ta():
    while True:
        studentReady.acquire()
        with waiting:
            sid = queue.popleft()
        c = sync_clock(0, sid)
        taReady.release()
        msg = f"TA helping Student {sid}"
        print(f"{msg:<40} | VC={c}")
        time.sleep(0.05)
        tick(0)
        helpDone.release()
        studentLeft.acquire()
        sync_clock(0, sid)


def student(sid):
    t1 = time.perf_counter_ns()
    tick(sid)
    with waiting:
        if len(queue) < MAX_CHAIRS:
            queue.append(sid)
        else:
            msg = f"Student {sid} left (no hallway chairs)"
            print(f"{msg:<40} | VC={tick(sid)}")
            return
    studentReady.release()
    taReady.acquire()
    sync_clock(sid, 0)
    helpDone.acquire()
    c = sync_clock(sid, 0)
    t2 = time.perf_counter_ns()
    msg = f"Student {sid} helped in {t2 - t1} ns"
    print(f"{msg:<40} | VC={c}")
    studentLeft.release()


def main():
    t1 = time.perf_counter_ns()
    threading.Thread(target=ta, daemon=True).start()
    threads = []
    for i in range(1, NUM_STUDENTS + 1):
        time.sleep(random.uniform(0.01, 0.04))
        t = threading.Thread(target=student, args=(i,))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    t2 = time.perf_counter_ns()
    print(f"Delta t2-t1: {t2 - t1} nanoseconds")


if __name__ == "__main__":
    main()
