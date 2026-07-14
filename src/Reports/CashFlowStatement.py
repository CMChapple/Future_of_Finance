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
from Reports.PDF_Creator import buildPDF, view_story
from Styles import COLORS, text_colors, red_print, months
import QueryHandler as q
from concurrent.futures import ThreadPoolExecutor

CONCURRENCY = 0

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
        # category_summary[subsidiary] = category_summary[subsidiary].map(uncurrency, currency="$")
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

        # df["amount"] = df["amount"].map(currency, currency="$")
        # df = df.fillna("-")
        summary[subsidiary] = df
        closing_cash[subsidiary] = data["closing_cash"]
    summary.insert(0,"category", summary.index)
    return summary, closing_cash
    

def operating_activities(start_date, end_date, subsidiary_id, native_currency, display_currency, convert=False, subsidiaries=None):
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


    return df, average_month


def investing_activities(start_date, end_date, subsidiary_id, convert, native_currency, display_currency, subsidiaries=None):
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

    return df, average_month


def financial_activities(start_date, end_date, subsidiary_id, convert, native_currency, display_currency, subsidiaries=None):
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
    else:
        df = DataFrame(index=["Long-Term Liabilities", 
                        "Opening Balance / Equity", 
                        "Other Equity", 
                        "TOTAL FINANCING ACTIVITIES"], 
                    columns=["amount"])
        average_month = 0
    
    

    return df, average_month


def build_table(table:function, func_name, color="GREEN", kwargs=None):
    threads = {}

    opac = DataFrame()
    print(kwargs)
    average_months = kwargs["average_months"]
    del kwargs["average_months"]

    subsidiaries = kwargs["subsidiaries"]
    with ThreadPoolExecutor(max_workers=len(subsidiaries)) as ex:
        for subsidiary in subsidiaries:
            kwargs["subsidiary_id"] = subsidiaries[subsidiary]
            threads[subsidiary] = ex.submit(table, **kwargs)

    
    for subsidiary in threads.keys():
        opac[subsidiary] = threads[subsidiary].result()[0]
        average_months[subsidiary][func_name] = threads[subsidiary].result()[1]

    # opac = opac.map(currency, currency="$")
    # opac = opac.replace(nan, "-")
    red_print(opac, text_colors[color])
    opac.insert(0,"category", opac.index)

    return opac, average_months


def forecast(average_months: dict, start_date, growth = 0.02, months = 6):
    forecasts = {}
    average_months = DataFrame(average_months)
    for subsidiary in average_months:
        month_range=[]

        # Stores period in mm-yyyy format for i months
        for i in range(1,months+1):
            start_month = int(start_date[1])
            start_year = int(start_date[2])
            month_range += [str((start_month+i)%12) + "-" + str(start_year + ((start_month+i)//12))]

        forecast = DataFrame(data=month_range)
            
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
        # forecast = forecast.map(currency, currency="$")

        forecast.insert(0, "period", forecast.index)
        
        
        forecasts[subsidiary] = forecast
    return forecasts

def generate_quote(summary, categories, forecast, growth, months, display_currency, 
                   thinking_level, model_level, max_tokens):
    system = """
            You are a financial analyst writing the insights section of a cash-flow report for a non-profit organization. The reader is a board member or director who is not a financial expert.
            Rules:
            - Use ONLY the figures in the user's message. Never invent numbers, ratios, industry benchmarks, prior-year comparisons, or external facts. If the data can't support a claim, omit the claim.
            - When you state a conclusion about performance, cite the specific figure it rests on.
            - The reader can already see these figures in the report's tables — interpret them (what they mean, why they matter), don't restate them.
            - This is a non-profit: call net income a "surplus" or "deficit," never "profit."
            - Cover at least: 
            - Tone: professional and plain-spoken.
            Output:
            - Respond with ONLY the body paragraphs — no title, no headers, no preamble like "Here is...".
            - Wrap each paragraph in <p> and </p>. Use <b> and <i> for emphasis on key terms and figures; no other tags.
            - Keep the entire report under 250 words."""
    prompt = f"""
            Please write the insight section for this organization. All amounts are in {display_currency}. The forecast is calculated with a growth of {growth} over {months} months. If no forecast is provided please ignore it and focus on the activity summary and category summary alone.
            <activity_summary>
            {summary.to_string(index=False)}
            </activity_summary>
            <category_summary>
            {categories.to_string(index=False)}
            </category_summary>
            <forecasted_growth>
            {forecast.to_string(index=False)}
            </forecasted_growth>
            """
    quote = ask(prompt=prompt, system=system, 
                max_tokens=max_tokens, modelLevel=model_level, thinkingLevel=thinking_level)
    return quote

def format_df(df):
    for column in df:
        if column != "category" and column != "period":
            df[column] = df[column].map(currency, currency="$")
    df = df.fillna("-")
    return df

def main(start_date:list = ["1","1","2026"], 
         end_date:list = ["30","6","2026"],
         subsidiaries:list = ["Consolidated", "Subsidiary 1", "Subsidiary 2"],
         native_currency="GBP",
         display_currency="EUR",
         convert = True,
         growth = 0.02,
         forecasted_months = 6,
         toggle_ai = False,
         toggle_forecast = True):
    
    
    start = f"{start_date[0]}/{start_date[1]}/{start_date[2]}"
    end = f"{end_date[0]}/{end_date[1]}/{end_date[2]}"

    subsidiary_ids = q.getSubsidiary(subsidiaries)
    
    average_months = {x:{} for x in subsidiaries}

    kwargs = {"native_currency": native_currency, "display_currency": 
              display_currency, "subsidiaries": subsidiary_ids, "start_date":start,
              "end_date":end, "convert":convert, "average_months": average_months}

    
    with ThreadPoolExecutor(max_workers=3) as ex:
        operating = ex.submit(build_table, table=operating_activities, kwargs=kwargs.copy(),
                                    color="GREEN", func_name="Operating CF")
        investing = ex.submit(build_table, table=investing_activities, kwargs=kwargs.copy(),
                                    color="YELLOW", func_name="Investing CF")
        financing = ex.submit(build_table, table=financial_activities, kwargs=kwargs.copy(),
                                    color="GREEN", func_name="Financial CF")
    
    
    category_detail =   operating.result()[0]
    category_detail =   concat([category_detail, investing.result()[0]])
    category_detail =   concat([category_detail, financing.result()[0]])

    red_print(category_detail, text_colors['BLUE'])

    del kwargs["average_months"]

    (summary, close) = activity_summary(category_detail.copy(), **kwargs)

    red_print(summary)


    sections = 1
    
    forecast_section = []
    if toggle_forecast:
        sections += 1
        for subsidiary in average_months:
            average_months[subsidiary]["Closing Cash"] = close[subsidiary]

        forecasts = forecast(average_months=average_months, 
                            start_date=end_date, growth=growth, 
                            months=forecasted_months)
        
        red_print(forecasts, color=text_colors["GREEN"])
        forecast_print = []
        for subs in forecasts.keys():
            forecast_print += [subs, [forecasts[subs]]]
        forecast_section = [f"Section {sections} - Cash Flow Forecast and Analysis", [[f"The following is a profit forecast for {forecasted_months} months. These figures were calculated from the average cashflow from the Section 1 period, increasing by the specified {growth*100:.2f}% per month."]], forecast_print]


    disclaimer = ""
    if convert:
        disclaimer = "<i>All cash amounts have been retroactively converted using the European Central Bank's historical exchange rates. These figures are theoretical and should be treated as such</i>"

    ai_inights = []
    if toggle_ai:
        sectoins += 1
        quote = generate_quote(summary, category_detail, forecasts, growth, forecasted_months, display_currency,
                               0, 1, 1000)
        red_print(quote, text_colors["MAGENTA"])
        ai_insights = [f"Section {sections} - Insights", [[[f"The following has been generated by Claude AI. Please refer to the "]]]]

    summary = format_df(summary)
    category_detail = format_df(category_detail)
    if toggle_forecast:
        for subsidiary in forecasts:
            forecasts[subsidiary] = format_df(forecasts[subsidiary])

    story = ["Consolidated Cash Flow Statement",
            [f"{start_date[0]} {months[int(start_date[1])]}, {start_date[2]} to {end_date[0]} {months[int(end_date[1])]}, {end_date[2]}",
                [[[[disclaimer]]],
                    "Section 1 - Cash Flow Summary",
                    ["Cash Flow Summary",
                        [[
                            summary
                        ]],
                      "Cash Flow Details by Category",
                         [[
                            category_detail
                         ]]
                    ],
                    forecast_section
                    ]]]
    
    buildPDF(story, "CashFlowStatement.pdf")

    

if __name__ == "__main__":
    main()