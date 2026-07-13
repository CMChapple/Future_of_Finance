if __name__ == "__main__":
    # Run directly (e.g. `python CashFlowStatement.py`) rather than imported via
    # GUI.py, so src/ isn't already on sys.path — add it so the package-qualified
    # imports below can resolve.
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pandas import DataFrame, concat, to_numeric
from numpy import sum
import numpy as np
from Alias import alias
from numpy import nan
from datetime import date, timedelta, datetime
from API_Clients.ClaudeClient import ask
from Currency import convert_dataframe, currency, convert_currency, uncurrency
from Reports.PDF_Creator import buildPDF
from Styles import COLORS, text_colors, red_print, months
import QueryHandler as q
from concurrent.futures import ThreadPoolExecutor



def activity_summary(category_summary, subsidiaries, start_date, end_date, native_currency, display_currency, convert):
    closing_cash = {}
    summary = DataFrame(index=["Operating Activities", 
                            "Investing Activities", 
                            "Financing Activities", 
                            "Total Change in Cash", 
                            "Cash at Period Start", 
                            "Effects of FX on Cash", 
                            "TOTAL CASH AT END OF PERIOD"], 
                    columns=subsidiaries)
    for subsidiary in subsidiaries:
        data = q.get_cash(start_date, end_date, subsidiaries[subsidiary])[0]
        if convert:
            data["opening_cash"] = convert_currency(data["opening_cash"], start_date, native_currency, display_currency)
            data["closing_cash"] = convert_currency(data["closing_cash"], end_date, native_currency, display_currency)
        df = DataFrame(index=["Operating Activities", 
                            "Investing Activities", 
                            "Financing Activities", 
                            "Total Change in Cash", 
                            "Cash at Period Start", 
                            "Effects of FX on Cash", 
                            "TOTAL CASH AT END OF PERIOD"], 
                    columns=["amount"])
        category_summary[subsidiary] = category_summary[subsidiary].map(uncurrency, currency="$")
        df.loc["Operating Activities"] = category_summary.loc["TOTAL OPERATING ACTIVITIES", subsidiary]
        df.loc["Investing Activities"] = category_summary.loc["TOTAL INVESTING ACTIVITIES", subsidiary]
        df.loc["Financing Activities"] = category_summary.loc["TOTAL FINANCING ACTIVITIES", subsidiary]
        df.astype(float)
        df.loc["Total Change in Cash"] = df.loc[["Operating Activities", 
                                             "Investing Activities", 
                                             "Financing Activities"], ["amount"]].sum()
        df.loc["Cash at Period Start"] = data["opening_cash"]
        df.loc["Effects of FX on Cash"] = float(data["closing_cash"]) - float(data["opening_cash"]) - df.loc["Total Change in Cash"]
        df.loc["TOTAL CASH AT END OF PERIOD"] = data["closing_cash"]

        df["amount"] = df["amount"].map(currency, currency="$")
        df = df.fillna("-")
        summary[subsidiary] = df
        closing_cash[subsidiary] = data["closing_cash"]
    summary.insert(0,"category", summary.index)
    return summary, closing_cash
    

def operating_activities(start_date, end_date, subsidiary_id, native_currency, display_currency, convert=False):
    """
    Pulls operating activity and net income data, then creates a one column Data Frame. Meant to be used to break down DataFrame construction by subsidiary, then concatonated together.

    :param subsidiary: the ID of the desired subsidiary, used as a key for the subsidiaries dictionary
    :type subsidiary: string
    :returns: A one column DataFrame for the specified subsidiary
    :rtype: DataFrame
    """

    # Pulls Operating Activity data for the subsidiary
    data = q.operatingActivities(start=start_date, end=end_date, subsidiary=subsidiary_id)
    # Pulls Net Income for the subsidiary
    net_data = q.getCategories(["Net Income"], start_date=start_date, end_date=end_date, subsidiary_id=subsidiary_id, group_by="ap.enddate, category")

    net = DataFrame(net_data)                          # Transforms data into a DF
    net["amount"] = to_numeric(net["amount"])     # Transforms amount column into numerical values for calculations
    net = net.rename(columns={'category':'account'})

    df = DataFrame(data=data)
    df = concat([df,net])
    
    data += net_data

    df = df.reset_index(drop=True)
    
    df["amount"] = to_numeric(df["amount"])
    
    # Converts currency from native to display based on period, then sums periods for each account
    if convert:
        df = convert_dataframe(df, native_currency, display_currency)
    df = df.groupby("account", as_index=False).agg(amount=("amount", 'sum'))

    # Set index to account for descriptive parsing
    df.set_index("account", drop=True, inplace=True) 


    # Creates Sales Tax Payables row from Tax on Purchases and Tax on Sales
    df = concat([df, 
                    DataFrame({"amount":
                            df.loc["Tax on Purchases"]["amount"] + df.loc["Tax on Sales"]["amount"]}, 
                            index=["Sales Tax Payable"])])


    df = df.reindex(["Net Income", "Accounts Receivable", "Pledges Receivable", "Grants Receivable", 
                        "Inventory Asset", "Prepaid Expenses", "Accounts Payable",
                        "Sales Tax Payable", "Total Adjustments", "TOTAL OPERATING ACTIVITIES"], fill_value=nan)
    
    df.loc["Total Adjustments", "amount"] = df[df.index != "Net Income"]["amount"].sum()
    df.loc["TOTAL OPERATING ACTIVITIES", "amount"] = sum([df.loc["Net Income"], df.loc["Total Adjustments"]])
    

    data_df = DataFrame(data)
    data_df["amount"] = to_numeric(data_df["amount"])
    data_df = data_df.groupby("period").agg(amount=("amount", "sum"))
    average_month = data_df["amount"].mean()
    print(subsidiary_id, average_month)


    return df, average_month


def investing_activities(start_date, end_date, subsidiary_id, convert, native_currency, display_currency):
    data = q.investingActivities(start_date, end_date, subsidiary_id)
    if data:
        df = DataFrame(data)
        df["amount"] = to_numeric(df["amount"])

        if convert:
            df = convert_dataframe(df, native_currency, display_currency)

        fixed_assets = alias['fixed_assets'].strip("'")

        df_fixed = df[df["type"] == fixed_assets].groupby("account").agg(amount=("amount", "sum"))
        df_other = df[df["type"] != fixed_assets].groupby("account").agg(amount=("amount", "sum"))

        fixed = {"amount": df_fixed["amount"].sum(), "account": "Total Fixed Assets"}
        other = {"amount": df_other["amount"].sum(), "account": "Total Other Assets"}
        total = {"amount": fixed["amount"] + other["amount"], "account": "TOTAL INVESTING ACTIVITIES"}

        df = concat([DataFrame(fixed, index=[fixed["account"]]), df_fixed, DataFrame(other, index=[other["account"]]), df_other, DataFrame(total, index=[total["account"]])])

        df.drop(columns="account", inplace=True)
    else:
        df = DataFrame(index=["Total Fixed Assets", "Total Other Assets", "TOTAL INVESTING ACTIVITIY"], 
                       columns=["amount"])
        red_print(df)
        data = ['']

    data_df = DataFrame(data)
    data_df = data_df.fillna(0)
    data_df["amount"] = to_numeric(data_df["amount"])
    data_df = data_df.groupby("period").agg(amount=("amount", "sum"))
    average_month = data_df["amount"].mean()
    print(subsidiary_id, average_month)

    return df, average_month


def financial_activities(start_date, end_date, subsidiary_id, convert, native_currency, display_currency):
    data = q.financialActivities(start_date=start_date, end_date=end_date, subsidiary_id=subsidiary_id)
    if data:
        df = DataFrame(data)
        df["amount"] = to_numeric(df["amount"])

        if convert:
            df = convert_dataframe(df, native_currency, display_currency)
        df = df.groupby("account").agg(amount=("amount", "sum"))

        df.reindex(["Long-Term Liabilities", 
                      "Opening Balance / Equity", 
                      "Other Equity", 
                      "TOTAL FINANCING ACTIVITIES"], fill_value=nan)

        total = DataFrame({"amount": df["amount"].sum()}, index=["TOTAL FINANCING ACTIVITIES"])
        df = concat([df, total])

        data_df = DataFrame(data)
        data_df = data_df.fillna(0)
        data_df["amount"] = to_numeric(data_df["amount"])
        data_df = data_df.groupby("period").agg(amount=("amount", "sum"))
        average_month = data_df["amount"].mean()
        print(subsidiary_id, average_month)
    else:
        df = DataFrame(index=["Long-Term Liabilities", 
                        "Opening Balance / Equity", 
                        "Other Equity", 
                        "TOTAL FINANCING ACTIVITIES"], 
                    columns=["amount"])
        average_month = 0
    
    

    return df, average_month


def build_table(start_date, end_date, subsidiaries, convert, 
                native_currency, display_currency, table:function, 
                average_months, func_name, color="GREEN"):
    threads = {}

    opac = DataFrame()


    kwargs = {"start_date":start_date, "end_date":end_date, 
              "subsidiary_id":subsidiaries, "convert":convert, 
              "native_currency":native_currency, "display_currency":display_currency}

    with ThreadPoolExecutor(max_workers=len(subsidiaries)) as ex:
        for subsidiary in subsidiaries:
            kwargs["subsidiary_id"] = subsidiaries[subsidiary]
            threads[subsidiary] = ex.submit(table, **kwargs)

    
    for subsidiary in threads.keys():
        opac[subsidiary] = threads[subsidiary].result()[0]
        average_months[subsidiary][func_name] = threads[subsidiary].result()[1]

    opac = opac.map(currency, currency="$")
    opac = opac.replace(nan, "-")
    red_print(opac, text_colors[color])
    opac.insert(0,"category", opac.index)

    return opac, average_months


def forecast(average_months: dict, start_date, growth = 0.02, months = 6):
    forecasts = {}
    print(average_months)
    average_months = DataFrame(average_months)
    for subsidiary in average_months:
        forecast = DataFrame([str(int(start_date[1]) + i) + "-" + start_date[2]  for i in range(1,months+1)])
        data = average_months[subsidiary]
        data["Net Income"] = data.sum()
        for category in data.index:
            forecast.loc[0, category] = data[category] * (1 + growth)
            for index in range(1,months):
                forecast.loc[index, category] = forecast.loc[index-1, category] * (1 + growth)
        forecast.loc[0, "Net Income"] = data.sum()
        for index in range(1,months):
                forecast.loc[index, category] = forecast.loc[index-1, category] * (1 + growth)
    
        forecast = forecast.rename(columns={0: "period"})
        forecast = forecast.set_index("period")
        forecast = forecast.map(currency, currency="$")

        forecast.insert(0, "period", forecast.index)
        
        
        forecasts[subsidiary] = [forecast]
    return forecasts


def main(start_date:list = ["1","1","2026"], 
         end_date:list = ["30","6","2026"],
         subsidiaries:list = ["Consolidated", "Subsidiary 1", "Subsidiary 2"],
         native_currency="GBP",
         display_currency="EUR",
         convert = True):
    
    
    start = f"{start_date[0]}/{start_date[1]}/{start_date[2]}"
    end = f"{end_date[0]}/{end_date[1]}/{end_date[2]}"

    subsidiary_ids = q.getSubsidiary(subsidiaries)
    
    average_months = {x:{} for x in subsidiaries}

    kwargs = {"native_currency": native_currency, "display_currency": 
              display_currency, "subsidiaries": subsidiary_ids, "start_date":start,
              "end_date":end, "convert":convert, "average_months": average_months}

    category_detail =   build_table(color="GREEN", func_name="Operating CF", **kwargs, table=operating_activities)[0]
    category_detail =   concat([category_detail, build_table(color="YELLOW", func_name="Investing CF", **kwargs, table=investing_activities)[0]])
    category_detail =   concat([category_detail, build_table(color="GREEN", func_name="Financing CF", **kwargs, table=financial_activities)[0]])
    red_print(category_detail, text_colors['BLUE'])

    del kwargs["average_months"]

    (summary, close) = activity_summary(category_detail.copy(), **kwargs)

    red_print     (summary)

    for subsidiary in average_months:
        average_months[subsidiary]["Closing Cash"] = close[subsidiary]

    forecasts = forecast(average_months, end_date, growth=0.02)
    
    print(forecasts)


    story = ["Consolidated Cash Flow Statement",
            [f"{start_date[0]} {months[int(start_date[1])]}, {start_date[2]} to {end_date[0]} {months[int(end_date[1])]}, {end_date[2]}",
                [ "Section 1 - Cash Flow Summary",
                    ["Cash Flow Summary",
                        [[
                            summary
                        ]],
                      "Cash Flow Details by Category",
                         [[
                            category_detail
                         ]]
                    ],
                    "Section 2 - Cash Flow Forcast and Analysis",
                    [(subs, [forecasts[subs]]) for subs in forecasts.keys()]
                    ]]]
    buildPDF(story, "CashFlowStatement.pdf")

    

if __name__ == "__main__":
    main()