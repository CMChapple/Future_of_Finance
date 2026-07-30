# from sys import path
# path.append(path[0].replace("/scratch", "/src"))

# from API_Clients.ClaudeClient import ask
# from API_Clients.NetSuiteClient import query
# import QueryHandler as q
# import time
# import datetime
# from Reports.HealthCheck import main as hc
# from Reports.CashFlowStatement import main as cash_flow
# import pandas as pd
# from currency_converter import CurrencyConverter
# c = CurrencyConverter()

# from HealthCheck import df

# def timeTrial(reps=3, log=10, floor=1, scale=4):
#     timeRecord = {}
#     for rep in range(reps):
#         timeRecord[f"Trial {rep}"] = {}
#         for j in range(floor, scale+1):
#             start = time.time()

#             test = query("SELECT closedate FROM transaction", limit=(log**j), getAll=True)

#             print(test)
#             print(len(test))

#             end = time.time()
#             length = end - start
#             print("Code finished in", length, "seconds")
#             timeRecord[f"Trial {rep}"][str(10**j)] = length
#     print(timeRecord)

# def recordTime(execute, kwargs):
#     start = time.time()
#     execute(**kwargs)
#     end = time.time()
#     length = end - start
#     return length

# def hcTimeTrial(reps = 10):
#     kwargs = {"date": ["11", "6", "2026"], "currencyType": "GBP (\u00A3)", "fy": ["1", "4", "2026"], "directory":"", "subsidiary":"Consolidated"}
#     times = pd.Series()
#     for i in range(reps):
#         print(i)
#         a = recordTime(hc,kwargs)
#         times._set_value(i, a)
#     print(times.describe())
#     print(times.to_string())


# def cash_flow_timetrial(reps = 20):
#     kwargs = {"end_date": ["31", "7", "2026"], "display_currency": "GBP ($)", "start_date": ["1", "1", "2026"], "directory":"", "subsidiaries":["Consolidated", "Subsidiary 1", "Subsidiary 2"], "toggle_ai": True, "toggle_save":True, "toggle_forecast": True, "forecasted_months": 6, "growth": 0.02, "convert": False}
#     times = pd.Series()
#     for i in range(reps):
#         print(i)
#         a = recordTime(cash_flow,kwargs)
#         times._set_value(i, a)
#     print(times.describe())
#     print(times.to_string())


# cash_flow_timetrial()
# # end_date="30-06-2026"
# # start_date= "01-01-2026"
# # subsidiary_ids = {"Consolidated": '', "Subsidiary 1": "4"}

# # output = q.getCategories(categories=["Retained Earnings"], end_date=end_date,
# #                         start_date=start_date, subsidiaries=subsidiary_ids, group_by=None)
# # df = pd.DataFrame(output)
# # df["amount"] = pd.to_numeric(df["amount"])
# # print(df)
# # print(df["amount"].sum())

# # output = q.getCategories( categories=["Current Assets", "Fixed Assets", 
# #                                      "Other Assets", "Current Liabilities", 
# #                                      "Long-Term Liabilities"], end_date=end_date,
# #                                     subsidiaries=subsidiary_ids, group_by=None)

# df = pd.DataFrame(output)
# df["amount"] = pd.to_numeric(df["amount"])
# print(df)
# print(df["amount"].sum())

this = None

print(this)
print(type(this))

# that = float(this)
# print(that)
# print(type(that))