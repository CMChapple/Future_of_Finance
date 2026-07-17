from sys import path
path.append(path[0].replace("/scratch", "/src"))

from API_Clients.ClaudeClient import ask
from API_Clients.NetSuiteClient import query
import QueryHandler as q
import time
import datetime
from Reports.HealthCheck import main as hc
import pandas as pd
from currency_converter import CurrencyConverter
c = CurrencyConverter()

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
    return length

def hcTimeTrial(reps = 10):
    kwargs = {"date": ["11", "6", "2026"], "currencyType": "GBP (\u00A3)", "fy": ["1", "4", "2026"], "directory":"", "subsidiary":"Consolidated"}
    times = pd.Series()
    for i in range(reps):
        print(i)
        a = recordTime(hc,kwargs)
        times._set_value(i, a)
    print(times.describe())
    print(times.to_string())



dict = {"a": 1, "b":2}
print(*[dict[item] for item in dict])