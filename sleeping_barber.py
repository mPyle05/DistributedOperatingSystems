import threading
import time
import random
from collections import deque

random.seed(int(time.time()))

MAX_CHAIRS = 3
NUM_CUSTOMERS = 6

waiting = threading.Lock()
queue = deque()
customerReady = threading.Semaphore(0)
barberReady = threading.Semaphore(0)
haircutDone = threading.Semaphore(0)
customerLeft = threading.Semaphore(0)

# Vector clock: index 0 = barber, 1..NUM_CUSTOMERS = customers
vc_lock = threading.Lock()
vc = [[0] * (NUM_CUSTOMERS + 1) for _ in range(NUM_CUSTOMERS + 1)]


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


def barber():
    while True:
        customerReady.acquire()
        with waiting:
            cid = queue.popleft()
        c = sync_clock(0, cid)
        barberReady.release()
        msg = f"Barber cutting hair (Customer {cid})"
        print(f"{msg:<38} | VC={c}")
        time.sleep(0.05)
        tick(0)
        haircutDone.release()
        customerLeft.acquire()
        sync_clock(0, cid)


def customer(cid):
    t1 = time.perf_counter_ns()
    tick(cid)
    with waiting:
        if len(queue) < MAX_CHAIRS:
            queue.append(cid)
        else:
            msg = f"Customer {cid} left (no chairs)"
            print(f"{msg:<38} | VC={tick(cid)}")
            return
    customerReady.release()
    barberReady.acquire()
    sync_clock(cid, 0)
    haircutDone.acquire()
    c = sync_clock(cid, 0)
    t2 = time.perf_counter_ns()
    msg = f"Customer {cid} done in {t2 - t1} ns"
    print(f"{msg:<38} | VC={c}")
    customerLeft.release()


def main():
    t1 = time.perf_counter_ns()
    threading.Thread(target=barber, daemon=True).start()
    threads = []
    for i in range(1, NUM_CUSTOMERS + 1):
        time.sleep(random.uniform(0.01, 0.04))
        t = threading.Thread(target=customer, args=(i,))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    t2 = time.perf_counter_ns()
    print(f"Delta t2-t1: {t2 - t1} nanoseconds")


if __name__ == "__main__":
    main()
