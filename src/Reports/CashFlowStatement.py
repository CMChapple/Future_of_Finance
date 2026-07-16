if __name__ == "__main__":
    # Run directly (e.g. `python CashFlowStatement.py`) rather than imported via
    # GUI.py, so src/ isn't already on sys.path — add it so the package-qualified
    # imports below can resolve.
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pandas import DataFrame, concat, to_numeric, Series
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
    

def build_table(start_date:str, end_date:str, subsidiaries:list, 
                native_currency:str, display_currency:str, 
                forecasted_months:int, convert=False):
    """
    Creates a concatenated table of operating, investing, and financing activity for the specified period, converting currencies in the process if desired.

    :param dates: `start_date` is the lower bound of the search and `end_date`, the upper. Formatted in 'DD/MM/YYYY' format. 
    :type dates: String
    :param subsidiaries: A dictionary of {name: id} for each subsidiary searched
    :type subsidiaries: Dictionary{String:String}
    :param currencies: `native_currency` is the original currency and `display_currency` is the desired output currency. Both should be in the form of a the officially recognized three letter code (i.e. 'USD', 'GBP', 'EUR', etc.). Display currency must be passed additionally with " (chars)" where chars is the character(s) representing the currency (i.e. 'USD ($)', 'DKK (kr)'). Native currency may be passed in this way but has no effect/will be truncated.
    :type currencies: String
    :param forecasted_months: #! this is actually incorrect logic now that I look back on it and need to fix
    :param convert: Gets wether the user wants the numbers converted over

    :returns: A tuple containing the constructed dataframe, and a two dimensional Dictionary containing {subsidiary: category: per-month average}
    :rtype: Tuple(DataFrame, Dictionary{String:{String:Float}})
    """

    kwargs = {"start_date":start_date, "end_date": end_date, "subsidiaries":subsidiaries}
    with ThreadPoolExecutor(max_workers=2) as ex:
        data = ex.submit(q.get_activities, **kwargs)
        net_data = ex.submit(q.getCategories, categories=["Net Income"],  **kwargs)

    data                = data.result()
    net_data            = net_data.result()
    df                  = DataFrame(data)
    net_df              = DataFrame(net_data)
    opac, invac, finac  = DataFrame(), DataFrame(), DataFrame()
    average_month       = {}

    # Establishes the lines on which the DataFrame is partitioned, based off of assigned names, not NetSuite accounts
    # TODO Perhaps splitting operating activity into three categories would allow for further abstraction and organization
    operating_accounts  = ["Accounts Receivable", "Pledges Receivable", 
                           "Grants Receivable", "Inventory Asset", "Prepaid Expenses", 
                           "Accounts Payable", "Total Adjustments",
                           "Net Income", "Tax on Sales", "Tax on Purchases"]
    investing_accounts  = ["Fixed Assets", "Other Assets"]
    financial_accounts  = ["Long-Term Liabilities", "Opening Balance / Equity", "Other Equity"]
    
    ############################### OPERATING ACTIVITIES ###############################
    def operating_activities(subsidiary_data_agg : DataFrame):
        is_operating = subsidiary_data_agg.index.isin(operating_accounts)
        operating_data = DataFrame(subsidiary_data_agg[is_operating][["amount"]])
        print(type(operating_data))
        
        # Creates Sales Tax Payables row from Tax on Purchases and Tax on Sales
        purchase_tax = operating_data.loc["Tax on Purchases"]["amount"]
        sales_tax = operating_data.loc["Tax on Sales"]["amount"]
        operating_data = concat([operating_data, DataFrame({"amount":purchase_tax + sales_tax}, 
                                                           index=["Sales Tax Payable"])])
        print(type(operating_data))

        operating_data = operating_data.reindex(["Net Income", "Accounts Receivable", 
                                                   "Pledges Receivable", "Grants Receivable", 
                                                   "Inventory Asset", "Prepaid Expenses", 
                                                   "Accounts Payable",
                                                   "Sales Tax Payable", "Total Adjustments", 
                                                   "TOTAL OPERATING ACTIVITIES"], fill_value=nan)
        
        total_adjustments = operating_data[operating_data.index != "Net Income"]["amount"].sum()
        operating_data.loc["Total Adjustments", "amount"] = total_adjustments
        total_activity = (operating_data.loc["Net Income"] + total_adjustments).values
        operating_data.loc["TOTAL OPERATING ACTIVITIES", "amount"] = total_activity
        
        ### CALCULATE AVERAGE PER MONTHS
        average_month = float(operating_data.loc["TOTAL OPERATING ACTIVITIES", "amount"] / forecasted_months)

        return operating_data, average_month
    
    ############################### INVESTING ACTIVITIES ###############################
    def investing_activities(subsidiary_data : DataFrame):
        is_investing = subsidiary_data.index.isin(investing_accounts)
        investing_data = DataFrame(subsidiary_data[is_investing]["amount"])
        investing_data = investing_data.reindex(investing_accounts + ["TOTAL INVESTING ACTIVITIES"], fill_value=0)
        investing_data.loc["TOTAL INVESTING ACTIVITIES", "amount"] = investing_data["amount"].sum()

        average_month = float(investing_data.loc["TOTAL INVESTING ACTIVITIES", "amount"] / forecasted_months)

        return investing_data, average_month

    ############################### FINANCIAL ACTIVITIES ###############################
    def financial_activities(subsidiary_data : DataFrame):
        is_financial = subsidiary_data.index.isin(financial_accounts)
        finance_data = DataFrame(subsidiary_data[is_financial]["amount"])
        finance_data = finance_data.reindex(financial_accounts + ["TOTAL FINANCING ACTIVITIES"], fill_value=0)
        finance_data.loc["TOTAL FINANCING ACTIVITIES", "amount"] = finance_data["amount"].sum()

        average_month = float(finance_data.loc["TOTAL FINANCING ACTIVITIES", "amount"] / forecasted_months)

        return finance_data, average_month
        
    
    for subsidiary in subsidiaries:
        subsidiary_match = df[subsidiary.replace(" ", "").lower()] == "True"
        subsidiary_data = df[subsidiary_match][['amount', 'account', 'period']]

        net_df = net_df.rename(columns={'category':'account'})
        subsidiary_match = net_df[subsidiary.replace(" ", "").lower()] == "True"
        subsidiary_data = concat([subsidiary_data, net_df[subsidiary_match]])

        # Converts currency from native to display based on period, then sums periods for each account
        
        subsidiary_data["amount"] = to_numeric(subsidiary_data["amount"])
        if convert:
            subsidiary_data = convert_dataframe(subsidiary_data, native_currency, display_currency)
        subsidiary_data_agg = subsidiary_data.groupby("account", as_index=True).agg(amount=("amount", 'sum'))

        average_month[subsidiary] = {}

        opac[subsidiary], average_month[subsidiary]["Operating CF"] = operating_activities(subsidiary_data_agg)
        invac[subsidiary], average_month[subsidiary]["Investing CF"] = investing_activities(subsidiary_data_agg)
        finac[subsidiary], average_month[subsidiary]["Financial CF"] = financial_activities(subsidiary_data_agg)
    return concat([opac, invac, finac]), average_month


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
        data["Net Income"] = data[data.index != "Closing Cash"].sum()
        for category in data.index:
            forecast.loc[0, category] = data[category] * (1 + growth)
            for index in range(1,months):
                forecast.loc[index, category] = forecast.loc[index-1, category] * (1 + growth)
        forecast.loc[0, "Net Income"] = data.sum()
        for index in range(1,months):
                forecast.loc[index, category] = forecast.loc[index-1, category] * (1 + growth)
    
        forecast = forecast.rename(columns={0: "period"})
        forecast = forecast.set_index("period", drop=False)
        # forecast = forecast.map(currency, currency="$")
        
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
              "end_date":end, "convert":convert, "forecasted_months": forecasted_months}


    operating = build_table(**kwargs)

    category_detail = operating[0]
    average_months  = operating[1]

    category_detail.insert(loc=0, column="category", value=category_detail.index)
    red_print(category_detail, text_colors['BLUE'])


    del kwargs["forecasted_months"]

    summary, close = activity_summary(category_detail.copy(), **kwargs)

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