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



# end_date="30-06-2026"
# start_date= "01-01-2026"
# subsidiary_ids = {"Consolidated": '', "Subsidiary 1": "4"}

# output = q.getCategories(categories=["Retained Earnings"], end_date=end_date,
#                         start_date=start_date, subsidiaries=subsidiary_ids, group_by=None)
# df = pd.DataFrame(output)
# df["amount"] = pd.to_numeric(df["amount"])
# print(df)
# print(df["amount"].sum())

# output = q.getCategories( categories=["Current Assets", "Fixed Assets", 
#                                      "Other Assets", "Current Liabilities", 
#                                      "Long-Term Liabilities"], end_date=end_date,
#                                     subsidiaries=subsidiary_ids, group_by=None)

# df = pd.DataFrame(output)
# df["amount"] = pd.to_numeric(df["amount"])
# print(df)
# print(df["amount"].sum())