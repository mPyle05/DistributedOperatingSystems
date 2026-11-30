import threading
import time
import random

random.seed(int(time.time()))

turnstile = threading.Semaphore(1)
bridge = threading.Semaphore(1)
northMutex = threading.Lock()
southMutex = threading.Lock()
northCount = 0
southCount = 0


def northbound(fid):
    global northCount
    turnstile.acquire()
    with northMutex:
        northCount += 1
        if northCount == 1:
            bridge.acquire()
    turnstile.release()

    print(f"Northbound farmer {fid} crossing bridge")
    time.sleep(random.uniform(0.02, 0.06))
    print(f"Northbound farmer {fid} done")

    with northMutex:
        northCount -= 1
        if northCount == 0:
            bridge.release()


def southbound(fid):
    global southCount
    turnstile.acquire()
    with southMutex:
        southCount += 1
        if southCount == 1:
            bridge.acquire()
    turnstile.release()

    print(f"Southbound farmer {fid} crossing bridge")
    time.sleep(random.uniform(0.02, 0.06))
    print(f"Southbound farmer {fid} done")

    with southMutex:
        southCount -= 1
        if southCount == 0:
            bridge.release()


def main():
    t1 = time.perf_counter_ns()
    threads = []
    for i in range(4):
        threads.append(threading.Thread(target=northbound, args=(i,)))
        threads.append(threading.Thread(target=southbound, args=(i,)))
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    t2 = time.perf_counter_ns()
    print(f"Delta t2-t1: {t2 - t1} nanoseconds")


if __name__ == "__main__":
    main()
