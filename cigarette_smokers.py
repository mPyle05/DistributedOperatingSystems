import threading
import time
import random

random.seed(int(time.time()))

INGREDIENTS = ("tobacco", "paper", "matches")
ROUNDS = 6

table_lock = threading.Condition()
available = []
finishedSmoke = threading.Semaphore(0)

# Vector clock: 0 = agent, 1 = tobacco, 2 = paper, 3 = matches
vc_lock = threading.Lock()
vc = [[0] * 4 for _ in range(4)]


def tick(pid):
    with vc_lock:
        vc[pid][pid] += 1
        return list(vc[pid])


def sync_clock(receiver, sender):
    with vc_lock:
        for i in range(4):
            vc[receiver][i] = max(vc[receiver][i], vc[sender][i])
        vc[receiver][receiver] += 1
        return list(vc[receiver])


def agent():
    global available
    for _ in range(ROUNDS):
        missing = random.choice(INGREDIENTS)
        with table_lock:
            available = [x for x in INGREDIENTS if x != missing]
            c = tick(0)
            msg = f"Agent placed {available} (needs {missing})"
            print(f"{msg:<50} | VC={c}")
            table_lock.notify_all()
        finishedSmoke.acquire()
        sync_clock(0, INGREDIENTS.index(missing) + 1)


def smoker(sid, my_ingredient):
    global available
    while True:
        with table_lock:
            while not available or my_ingredient in available:
                table_lock.wait()
            available = []
            c = sync_clock(sid, 0)
            msg = f"Smoker ({my_ingredient}) rolling and smoking"
            print(f"{msg:<50} | VC={c}")
        time.sleep(0.03)
        tick(sid)
        finishedSmoke.release()


def main():
    t1 = time.perf_counter_ns()
    for i, ing in enumerate(INGREDIENTS, start=1):
        threading.Thread(target=smoker, args=(i, ing), daemon=True).start()
    a = threading.Thread(target=agent)
    a.start()
    a.join()
    t2 = time.perf_counter_ns()
    print(f"Delta t2-t1: {t2 - t1} nanoseconds")


if __name__ == "__main__":
    main()
