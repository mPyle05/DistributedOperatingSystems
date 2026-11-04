import threading, time, random

INGREDIENTS = ("tobacco", "paper", "matches")
ROUNDS = 6
semaphores = {name: threading.Semaphore(0) for name in INGREDIENTS}
finishedSmoke = threading.Semaphore(0)
availableIngredients = []

def agent():
    for _ in range(ROUNDS):
        picked = random.choice(INGREDIENTS)
        availableIngredients[:] = [i for i in INGREDIENTS if i != picked]
        print(f"\nAgent: puts {availableIngredients} on the table")

        semaphores[picked].release() 
        finishedSmoke.acquire()          

    print("\nAgent: done.")

def smoker(my_ingredient):
    while True:
        semaphores[my_ingredient].acquire()

        print(f"Smoker ({my_ingredient}): rolls and smokes")
        time.sleep(random.uniform(0.3, 0.8))
        availableIngredients.clear()

        finishedSmoke.release()         

if __name__ == "__main__":
    for ingredient in INGREDIENTS:
        threading.Thread(target=smoker, args=(ingredient,), daemon=True).start()

    agent()