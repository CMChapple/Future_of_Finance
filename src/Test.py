# import API_KeyStore
# from ClaudeClient import ask
from NetSuiteClient import query
import time
from ClaudeClient import ask
from HealthCheck import main as hc
# from HealthCheck import df

def timeTrial(reps=3, log=10, floor=1, scale=4):
    timeRecord = {}
    for rep in range(reps):
        timeRecord[f"Trial {rep}"] = {}
        for j in range(floor, scale+1):
            start = time.time()

            test = query("SELECT closedate FROM transaction", limit=(log**j), getAll=True)

            print(test)
            print(len(test))

            end = time.time()
            length = end - start
            print("Code finished in", length, "seconds")
            timeRecord[f"Trial {rep}"][str(10**j)] = length
    print(timeRecord)

def recordTime(execute, kwargs):
    start = time.time()
    execute(**kwargs)
    end = time.time()
    length = end - start
    print("Code finished in", length, "seconds")


# kwargs = {"date": ["11", "6", "2026"], "currencyType": "GBP (\u00A3)", "fy": ["1", "4", "2026"], "directory":"", "subsidiary":"Consolidated"}
# recordTime(hc, kwargs)
subsidiaries = []
for subsidiary in query("""SELECT id FROM subsidiary s WHERE name = 'Subsidiary 1'"""):
    subsidiaries += [subsidiary["id"]]

print(subsidiaries)