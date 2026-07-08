"""
@author: Christopher Chapple
@credits: Christopher Chapple, Serhii Tymoshenko
@version 0.26.7.3
@maintainer: Christopher Chapple
@email: christopher@cloudoingood.com
@status Development

The Future of Finance — Health Check.

A simple financial health check report. Makes several calls to Oracle's SuiteQL API to gather only the relevant data, then stores the data in a python readable format. After sending this information to Anthropic API to get a human readable insights section, all the collected data is sent onwards to download the formatted report.
"""

if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# External imports
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from currency_converter import CurrencyConverter, RateNotFoundError
# Local imports
from API_Clients.ClaudeClient import ask
from Reports.ExcelCreator import write_df
from Reports.PDF_Creator import buildPDF
from Styles import COLORS, currency, percentage
from Alias import alias
import QueryHandler as q


def main(as_of:str, display_currency:str, fiscal_year:str, directory:str, subsidiary:str, native_currency=None, convert=True, toggle_ai=False, save_data=True):
    """
    Makes SQL Calls to gather information and prepares 
    it for pdf display, then calls Anthropic to make insights.

    :param as_of: The "as of" date for the desired report 
        stored in "DD/MM/YYYY" format
    :type as_of: str
    
    :param display_currency: Holds the type of currency (right now 
    just for display purposes) as, for example, "USD ($)"
    :type display_currency: str

    :param fiscal_year: The start date of the last fiscal year, stored in 
        DD/MM/YYYY format. Typically 01/01/XXXX but may very from 
        company to company
    :type fiscal_year: str

    :param directory: The path to the desired download location for
        the completed pdf. Passed through this method so that it can 
        be passed on to the pdf creator further on but does not serve 
        a particular purpose in this section of the code.
    :type directory: str

    :param subsidiary: The targeted subsidiary of the report
    """

    c = CurrencyConverter()                             # Converter object to handle calculations
    symbol = display_currency[3:].strip(" ()")          # Character(s) that represent the chosen currency
    as_of = f"{as_of[0]}/{as_of[1]}/{as_of[2]}"         # The requested report date
    fyDate = f"{fiscal_year[0]}/{fiscal_year[1]}/{fiscal_year[2]}"  # The day the fiscal year starts
    
    if not native_currency or native_currency == "":    # If no native currency is given, set it to the display
        native_currency = display_currency
        convert = False                                 # Disable conversion to avoid unnecessary rounding errors

    subsidiary_id = q.getSubsidiary([subsidiary])[subsidiary]

    def convertCurrency(amount:float, date:str):
        """ Converts a currency between display_currency and native_currency, using currency_converter to get the  European Central Bank's conversion rate for the given date. If date does not have a conversion (such as the case where a transaction from the current period is called) the next date within a month will be called. Should this fail it will raise a RateNotFoundError from the currency_converter library.
        
        :param amount: The monetary amount to be converted
        :type amount: float
        :param date: The date of the conversion. Must be passed as a string of format "dd/mm/yyyy" and may be within 31 days of the closest logged exchange rate. 
        :type date: str
        :rtype: float
        """
        convert_date = datetime.strptime(date, "%d/%m/%Y").date()
        iteration = 0
        while iteration < 31: # Gets the closest day within a month
            try:
                # Gets the exchanged amount rounded to the nearest cent
                return float(f"{c.convert(amount, native_currency[:3], display_currency[:3], convert_date):.2f}")
            except(RateNotFoundError): #RateNotFoundError raised when date is not valid, catch and find working date
                iteration = iteration + 1
                convert_date = convert_date - timedelta(days=1)
        raise RateNotFoundError     # Throws caught exception should it be unfixable

    def callQueries():
        """
        Executes four threads to get all SuiteQL information 
        required for the continuing calculations

        :returns: A two item tuple with the position summary 
            df and the significant accounts df in that order 
            in the form of lists of dictionaries
        :rtype: tuple
        """

        kwargs = {"end_date":as_of, "subsidiary_id":subsidiary_id[0]}

        # All queries are executed simultaneously to reduce impact of the overhead time cost of API calls
        with ThreadPoolExecutor(max_workers=4) as ex:
            f_summary   = ex.submit(q.getCategories,
                                    categories=["Current Assets", "Fixed Assets", 
                                     "Other Assets", "Current Liabilities", 
                                     "Long-Term Liabilities"],
                                    **kwargs)
            
            f_netincome = ex.submit(q.getCategories, categories=["Net Income"], 
                                    start_date=fyDate, group_by="ap.enddate", **kwargs)
            
            f_retained  = ex.submit(q.getCategories, categories=["Retained Earnings"], 
                                    start_date=fyDate, group_by="ap.enddate",**kwargs)
            
            f_cats      = ex.submit(q.getSignificantAccounts, as_of, fyDate, subsidiary_id, 3)

        # Compiles the results of the queries into their respective lists
        summary =  f_summary.result()    # The position summary without the net or retained income
        summary += f_netincome.result()  # The net income
        summary += f_retained.result()   # The retained income
        accounts = f_cats.result()       # The significant accounts

        return summary, accounts    # Return the two lists as a tuple
    

    def buildSummaryDF():
        """
        Takes the previously build dictionary and turns it into a 
        dataframe then adds category total rows

        :rtype: DataFrame  
        """

        df = pd.DataFrame(data=summary)             # Loads position summary data from callQueries method
        df["amount"] = pd.to_numeric(df["amount"])  # Converts string amounts to numerical values

            
        if convert:                                 # Only executes if the user has requested a conversion
            for row in range(len(df["amount"])):    # Iterates through the df rows and converts each amount
                df.loc[row, "amount"] = convertCurrency(amount=df.loc[row, "amount"], date=df.loc[row, "period"])

        # Sums amounts by categories, eliminating periods
        df = df.groupby("category", as_index=False).agg(amount=("amount", 'sum'))


        # Sets the index to a complete list of categories, filling 0s to ensure complete data
        df = (df.set_index('category').reindex(["Current Assets", "Fixed Assets", "Other Assets", 
                                                "Current Liabilities", "Long-Term Liabilities", 
                                                "Retained Earnings", "Net Income"], fill_value=0)).reset_index()
        
        # Adds category totals by stitching together given and calculated rows
        totals = pd.DataFrame(data = [
                {"category": "Total Assets", "amount": sum(df.iloc[0:3]["amount"])},
                {"category": "Total Liabilities", "amount": sum(df.iloc[3:5]["amount"])},
                {"category": "Total Equity", "amount": sum(df.iloc[5:]["amount"])}], )
        df = pd.concat([df.iloc[:3], totals.iloc[0:1], 
                        df.iloc[3:5], totals.iloc[1:2], 
                        df.iloc[5:], totals.iloc[2:3]]).reset_index(drop=True)
         # Sets index making it easier to parse, does not drop category column as it is needed
        df = df.set_index(df["category"])
        df.to_excel("transaction_verification.xlsx", index=False, sheet_name="Transactions")
        return df
    
    #TODO needs more comments (and methods below)
    def buildSignificanceDF(threshold=0.2):
        """ Builds a DataFrame containing significant accounts, defined by consisting of <threshold>% of their respective category. The query grabs the top 3 (TODO fix) and then the method computes their respective percentage, and formats the amount.

        :rtype: DataFrame
        :returns: Consists of columns "account", "category", "percentage", and "amount".
        """

        rows = []                           # An empty list to be filled with the DF's rows
        item = 0 
        while item < len(accounts): #TODO Moving away from undescriptive 'i' iterator, but find better word than 'item'
            
            category = accounts[item]["category"]

            try:
                amount = float(accounts[item]["amount"])
                if convert:
                    amount = convertCurrency(amount, as_of)
                # ratio now uses converted numerator vs converted denominator
                accounts[item]["percentage"] = float(amount) / float(position_summary.loc[category, "amount"])
            except(ZeroDivisionError): # If the category balances to 0, protect against division error
                accounts[item]["percentage"] = 0

            if accounts[item]["percentage"] < threshold:
                accounts.pop(item)
                continue
            
            accounts[item]["percentage"] = percentage(accounts[item]["percentage"])
            accounts[item]["amount"] = currency(amount, symbol)
            item += 1
        rows += accounts
    

        df = pd.DataFrame(data=rows)
        df = df.iloc[:,[0,2,3,1]]
        return df
    
    def isBalanced():
        balanced = currencyTotalAssets == currency(total_liabilities + total_equity, symbol)
        if balanced:
            balance_script = f"""Your <b>Assets</b> ({currencyTotalAssets}) are equal to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}).""" 
            balance_text = "<b>Your books are balanced.</b>"
            verdict_color = "#009130"
        else:
            balance_script = f"""Your <b>Assets</b> ({currencyTotalAssets}) are <b>not equal</b> to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}) which is {currency(total_liabilities + total_equity, symbol)}."""
            balance_text = "<b>Your books are not balanced.</b>"
            verdict_color = "#D10000"

        ratio = current_assets / current_liabilities

        return balance_script, balance_text, verdict_color, ratio

    def getClaudeQuote():
        quote = ""
        system = """
            You are a financial analyst writing the insights section of a health-check report for a non-profit organization. The reader is a board member or director who is not a financial expert.
            Rules:
            - Use ONLY the figures in the user's message. Never invent numbers, ratios, industry benchmarks, prior-year comparisons, or external facts. If the data can't support a claim, omit the claim.
            - When you state a conclusion about performance, cite the specific figure it rests on.
            - The reader can already see these figures in the report's tables — interpret them (what they mean, why they matter), don't restate them.
            - This is a non-profit: call net income a "surplus" or "deficit," never "profit."
            - Cover at least: liquidity (via the ratio), whether the books are balanced/solvent, and any account that is a large share of its category.
            - Tone: professional and plain-spoken.
            Output:
            - Respond with ONLY the body paragraphs — no title, no headers, no preamble like "Here is...".
            - Wrap each paragraph in <p> and </p>. Use <b> and <i> for emphasis on key terms and figures; no other tags.
            - Keep the entire report under 250 words."""
        prompt = f"""
            Write the insights section for this organization. All amounts are in {symbol}.
            <position_summary>
            {position_summary.to_string(index=False)}
            </position_summary>
            <flagged_accounts>
            {significant_accounts.to_string(index=False)}
            </flagged_accounts>
            <assets_to_liabilities_ratio>
            {ratio}
            </assets_to_liabilities_ratio>"""
        print("Generating Quote...\n")
        quote = str(ask(prompt, system=system, max_tokens=1000))
        return quote

    # Gather DataFrames from SuiteQL and format them to match desired output
    summary, accounts = callQueries()
    position_summary = buildSummaryDF()
    significant_accounts = buildSignificanceDF()

    print(position_summary)
    print(significant_accounts)

    current_assets       = position_summary.loc["Current Assets", "amount"]
    current_liabilities  = position_summary.loc["Current Liabilities", "amount"]
    total_assets         = position_summary.loc["Total Assets", "amount"]
    total_liabilities    = position_summary.loc["Total Liabilities", "amount"]
    total_equity         = position_summary.loc["Total Equity", "amount"]

    currencyTotalAssets  = currency(total_assets, symbol)
    curLia               = currency(total_liabilities, symbol)
    curEqu               = currency(total_equity, symbol)
    
    balance_script, balance_text, verdict_color, ratio = isBalanced()
    position_summary["amount"] = position_summary["amount"].map(currency, currency=symbol)


    story = [
        f'<font color="{COLORS["fgc"]}">Financial Report: {subsidiary}</font>',
        [
            f"As of {as_of} | Currency: {display_currency}",
            [
                "Position Summary",
                [[[
                    position_summary,
                    "<i>Currencies are converted using the European Central Bank's conversions</i>",
                    balance_script + f'<font color="{verdict_color}">{balance_text}</font>'
                ]]],
                "Health Check",
                [
                    f"Current Ratio: {ratio:.2f}",
                    [[
                        f"<i>Current Ratio = Current Assets ÷ Current Liabilities = {currency(current_assets, symbol)} ÷ {currency(current_liabilities, symbol)}</i>",
                        significant_accounts,
                    ]]
                ],
            ]
        ]
    ]

    with ThreadPoolExecutor(max_workers=4) as ex:
        if toggle_ai:
            claude = ex.submit(getClaudeQuote)
        if save_data:
            categories = ex.submit(q.getCategories, categories=["Current Assets", "Fixed Assets", 
                                     "Other Assets", "Current Liabilities", 
                                     "Long-Term Liabilities"], end_date=as_of,
                                    subsidiary_id=subsidiary_id[0], group_by=None,)
            income = ex.submit(q.getCategories, categories=["Net Income"], end_date=as_of,
                                    start_date=fyDate, subsidiary_id=subsidiary_id[0], group_by=None,)
            earnings = ex.submit(q.getCategories, categories=["Retained Earnings"], end_date=as_of,
                                    start_date=fyDate, subsidiary_id=subsidiary_id[0], group_by=None,)

    if toggle_ai:
        story[1][1] += ["Insights", [[[claude.result()]]]]
    if save_data:
        df = pd.DataFrame(data=categories.result() + income.result() + earnings.result())
        write_df(df, ["category", "accountsearchdisplayname"], sheet="Position Summary", path=directory+"/HealthCheck.xlsx")

    buildPDF(story, path=f"{directory}HealthCheck.pdf")

if __name__ == "__main__":
    test_date = "30-6-2026"
    as_of = test_date.split("-")

    if int(as_of[1]) >= int(alias["fiscal_month"]):
        fiscal_year = as_of[2]
    else:
        fiscal_year = str(int(as_of[2])-1)
    

    main(as_of=          ["30", as_of[1], as_of[2]], 
         display_currency=  "GBP ()" , 
         fiscal_year=            [alias["fiscal_day"], alias["fiscal_month"], fiscal_year], 
         directory=     ".", 
         subsidiary=    "Consolidated",
         native_currency= "GBP")