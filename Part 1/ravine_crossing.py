import threading
import time
import random

random.seed(int(time.time()))

EAST = "EAST"
WEST = "WEST"


def CrossRavine(tid, dest, label="Monkey"):
    print(f"{label} {tid} crossing {dest}")
    time.sleep(random.uniform(0.02, 0.05))


# Part (a): Max throughput, max 5, same direction
rope_a = threading.Semaphore(5)
dirLock_a = threading.Semaphore(1)
eastMutex_a = threading.Semaphore(1)
westMutex_a = threading.Semaphore(1)
eastCount_a = 0
westCount_a = 0


def wait_part_a(dest):
    global eastCount_a, westCount_a
    if dest == EAST:
        eastMutex_a.acquire()
        eastCount_a += 1
        if eastCount_a == 1:
            dirLock_a.acquire()
        eastMutex_a.release()
    else:
        westMutex_a.acquire()
        westCount_a += 1
        if westCount_a == 1:
            dirLock_a.acquire()
        westMutex_a.release()
    rope_a.acquire()


def done_part_a(dest):
    global eastCount_a, westCount_a
    rope_a.release()
    if dest == EAST:
        eastMutex_a.acquire()
        eastCount_a -= 1
        if eastCount_a == 0:
            dirLock_a.release()
        eastMutex_a.release()
    else:
        westMutex_a.acquire()
        westCount_a -= 1
        if westCount_a == 0:
            dirLock_a.release()
        westMutex_a.release()


# Part (b): Starvation-free with FIFO turnstile
rope_b = threading.Semaphore(5)
turnstile_b = threading.Semaphore(1)
dirLock_b = threading.Semaphore(1)
eastMutex_b = threading.Semaphore(1)
westMutex_b = threading.Semaphore(1)
eastCount_b = 0
westCount_b = 0


def wait_part_b(dest):
    global eastCount_b, westCount_b
    turnstile_b.acquire()
    if dest == EAST:
        eastMutex_b.acquire()
        eastCount_b += 1
        if eastCount_b == 1:
            dirLock_b.acquire()
        eastMutex_b.release()
    else:
        westMutex_b.acquire()
        westCount_b += 1
        if westCount_b == 1:
            dirLock_b.acquire()
        westMutex_b.release()
    turnstile_b.release()
    rope_b.acquire()


def done_part_b(dest):
    global eastCount_b, westCount_b
    rope_b.release()
    if dest == EAST:
        eastMutex_b.acquire()
        eastCount_b -= 1
        if eastCount_b == 0:
            dirLock_b.release()
        eastMutex_b.release()
    else:
        westMutex_b.acquire()
        westCount_b -= 1
        if westCount_b == 0:
            dirLock_b.release()
        westMutex_b.release()


# Part (c): Students bidirectional (M east, N west, K total)
M, N, K = 3, 3, 4
eastSlots = threading.Semaphore(M)
westSlots = threading.Semaphore(N)
totalSlots = threading.Semaphore(K)


def wait_part_c(dest):
    if dest == EAST:
        eastSlots.acquire()
    else:
        westSlots.acquire()
    totalSlots.acquire()


def done_part_c(dest):
    totalSlots.release()
    if dest == EAST:
        eastSlots.release()
    else:
        westSlots.release()


def run_monkey(tid, dest, wait_fn, done_fn, label):
    wait_fn(dest)
    CrossRavine(tid, dest, label)
    done_fn(dest)


def main():
    t1 = time.perf_counter_ns()
    for title, wait_fn, done_fn, label in [
        ("Part (a): Monkeys Max Throughput", wait_part_a, done_part_a, "MonkeyA"),
        ("\nPart (b): Monkeys Starvation-Free", wait_part_b, done_part_b, "MonkeyB"),
        ("\nPart (c): Students Bidirectional", wait_part_c, done_part_c, "StudentC"),
    ]:
        print(title)
        threads = [
            threading.Thread(target=run_monkey, args=(i, EAST if i % 2 == 0 else WEST, wait_fn, done_fn, label))
            for i in range(6)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    t2 = time.perf_counter_ns()
    print(f"Delta t2-t1: {t2 - t1} nanoseconds")


if __name__ == "__main__":
    main()
