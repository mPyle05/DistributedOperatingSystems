import threading, time, random

MAX_CHAIRS = 3
NUM_CUSTOMERS = 10
waiting = threading.Lock()
numWaiting = 0
haircutDone = threading.Semaphore(0)
customerReady = threading.Semaphore(0)
barberReady = threading.Semaphore(0)


def barber():
    global numWaiting
    while True:
        customerReady.acquire()

        with waiting:
            numWaiting -= 1

        barberReady.release() 

        print("Barber: cutting hair...")
        time.sleep(random.uniform(0.5, 1.5))

        haircutDone.release() 


def customer(cid):
    global numWaiting
    with waiting:
        if numWaiting < MAX_CHAIRS:
            numWaiting += 1            
            print(f"Customer {cid}: sits down ({numWaiting} waiting)")
        else:
            print(f"Customer {cid}: no free chairs, leaving")
            return

    customerReady.release()
    barberReady.acquire()
    haircutDone.acquire()
    print(f"Customer {cid}: got a haircut, leaving") 


if __name__ == "__main__":
    threading.Thread(target=barber, daemon=True).start()

    threads = []
    for i in range(1, NUM_CUSTOMERS + 1):
        t = threading.Thread(target=customer, args=(i,))
        t.start()
        threads.append(t)
        time.sleep(random.uniform(0.1, 0.5))

    for t in threads:
        t.join()
    print("All customers done.")