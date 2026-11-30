import threading
import time
import random

random.seed(int(time.time()))

orderQueue = threading.Semaphore(1)
resourceAccess = threading.Semaphore(1)
readCountAccess = threading.Semaphore(1)
readCount = 0
shared_data = 0

NUM_THREADS = 6
vc_lock = threading.Lock()
vc = [[0] * NUM_THREADS for _ in range(NUM_THREADS)]
last_writer_id = 0


def tick(pid):
    with vc_lock:
        vc[pid][pid] += 1
        return list(vc[pid])


def sync_clock(receiver, sender):
    with vc_lock:
        for i in range(NUM_THREADS):
            vc[receiver][i] = max(vc[receiver][i], vc[sender][i])
        vc[receiver][receiver] += 1
        return list(vc[receiver])


def reader(rid):
    global readCount
    for _ in range(2):
        orderQueue.acquire()
        readCountAccess.acquire()
        readCount += 1
        if readCount == 1:
            resourceAccess.acquire()
        readCountAccess.release()
        orderQueue.release()

        c = sync_clock(rid, last_writer_id)
        msg = f"Reader {rid} read value={shared_data}"
        print(f"{msg:<30} | VC={c}")
        time.sleep(0.02)

        readCountAccess.acquire()
        readCount -= 1
        if readCount == 0:
            resourceAccess.release()
        readCountAccess.release()
        time.sleep(random.uniform(0.01, 0.03))


def writer(wid):
    global shared_data, last_writer_id
    for _ in range(2):
        orderQueue.acquire()
        resourceAccess.acquire()
        orderQueue.release()

        shared_data += 1
        last_writer_id = wid
        c = tick(wid)
        msg = f"Writer {wid} wrote value={shared_data}"
        print(f"{msg:<30} | VC={c}")
        time.sleep(0.03)

        resourceAccess.release()
        time.sleep(random.uniform(0.01, 0.03))


def main():
    t1 = time.perf_counter_ns()
    threads = [
        threading.Thread(target=reader, args=(0,)),
        threading.Thread(target=reader, args=(1,)),
        threading.Thread(target=writer, args=(2,)),
        threading.Thread(target=reader, args=(3,)),
        threading.Thread(target=writer, args=(4,)),
        threading.Thread(target=reader, args=(5,)),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    t2 = time.perf_counter_ns()
    print(f"Delta t2-t1: {t2 - t1} nanoseconds")


if __name__ == "__main__":
    main()
