"""
@author: Christopher Chapple
@credits: Christopher Chapple, Serhii Tymoshenko
@version 0.26.7.2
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
from datetime import datetime, date
from currency_converter import CurrencyConverter
# Local imports
from API_Clients.ClaudeClient import ask
from Reports.PDF_Creator import buildPDF
from Styles import COLORS, currency, percentage
import QueryHandler as q
from Alias import alias

# Toggles whether to call the Anthropic API (time-consuming) or run with previously generated output for testing purposes
toggleAI = False


def main(asOf:str, currencyType:str, fy:str, 
         directory:str, subsidiary:str, nativeCurrency=None,
         convert=False):
    """
    Makes SQL Calls to gather information and prepares 
    it for pdf display, then calls Anthropic to make insights.

    :param date: The "as of" date for the desired report 
        stored in "DD/MM/YYYY" format
    :type date: str
    
    :param currencyType: Holds the type of currency (right now 
    just for display purposes) as, for example, "USD ($)"
    :type currencyType: str

    :param fy: The start date of the last fiscal year, stored in 
        DD/MM/YYYY format. Typically 01/01/XXXX but may very from 
        company to company
    :type fy: str

    :param directory: The path to the desired download location for
        the completed pdf. Passed through this method so that it can 
        be passed on to the pdf creator further on but does not serve 
        a particular purpose in this section of the code.
    :type directory: str

    :param subsidiary: The targeted subsidiary of the report
    """

    c = CurrencyConverter()
    symbol = currencyType.split("(")[1].strip(")")  # "USD ($)" -> "$"
    date = f"{asOf[0]}/{asOf[1]}/{asOf[2]}"
    fyDate = f"{fy[0]}/{fy[1]}/{fy[2]}"
    if not nativeCurrency:
        nativeCurrency = currencyType

    subsidiary_id = q.getSubsidiary([subsidiary])[subsidiary]


    def callQueries():
        """
        Executes four threads to get all SuiteQL information 
        required for the continuing calculations

        :returns: A two item tuple with the position summary 
            df and the significant accounts df in that order 
            in the form of lists of dictionaries
        :rtype: tuple
        """

        with ThreadPoolExecutor(max_workers=4) as ex:
            f_summary   = ex.submit(q.getCategories,
                                    ["Current Assets", "Fixed Assets", 
                                     "Other Assets", "Current Liabilities", 
                                     "Long-Term Liabilities"],
                                    date, subsidiary_id)
            f_netincome = ex.submit(q.getNetIncome, date, subsidiary_id, fyDate)
            f_retained  = ex.submit(q.getRetainedEarnings, date, subsidiary_id, fyDate)
            f_cats      = ex.submit(q.getSignificantAccounts, date, fyDate, subsidiary_id, 3)

        summary = f_summary.result()
        summary += [{"category":"Net Income", 
                     "amount":f_netincome.result()[0]["net_income"]}]
        summary += [{"category":"Retained Earnings", 
                     "amount":f_retained.result()[0]["retained_earnings"]}]
        accounts = f_cats.result()
        return summary, accounts
    

    def buildSummaryDF():
        """
        Takes the previously build dictionary and turns it into a 
        dataframe then adds category total rows

        :rtype: DataFrame
        """
        df = pd.DataFrame(data=summary)
        df["amount"] = pd.to_numeric(df["amount"])
        trandate = date(asOf[2], asOf[1], asOf[0])
        if convert:
            df["amount"].apply(lambda x: c.convert(x, "GBP", "USD"))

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
        df = df.set_index(df["category"])

        return df
    

    def buildSignificanceDF():
        rows = []
        i = 0
        while i < len(accounts):
            cat = accounts[i]["category"]
            try:
                accounts[i]["percentage"] = (float(accounts[i]["amount"]) / 
                                             float(position_summary.loc[cat, "amount"]))
            except(ZeroDivisionError):
                accounts[i]["percentage"] = 0
            if accounts[i]["percentage"] < 0.2:
                accounts.pop(i)
                continue
            accounts[i]["percentage"] = percentage(accounts[i]["percentage"])
            accounts[i]["category"] = cat
            accounts[i]["amount"] = currency(float(accounts[i]["amount"]))
            i += 1
        rows += accounts
    

        df = pd.DataFrame(data=rows)
        df = df.iloc[:,[0,2,3,1]]
        return df
    
    def isBalanced():
        balanced = currencyTotalAssets == currency(total_liabilities + total_equity)
        if balanced:
            balance_script = f"""Your <b>Assets</b> ({currencyTotalAssets}) are equal to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}) which is {currency(total_liabilities + total_equity)}.""" 
            balance_text = "<b>Your books are balanced.</b>"
            verdict_color = "#009130"
        else:
            balance_script = f"""Your <b>Assets</b> ({currencyTotalAssets}) are <b>not equal</b> to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}) which is {currency(total_liabilities + total_equity)}."""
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

    current_assets       = position_summary.loc["Current Assets", "amount"]
    current_liabilities  = position_summary.loc["Current Liabilities", "amount"]
    total_assets         = position_summary.loc["Total Assets", "amount"]
    total_liabilities    = position_summary.loc["Total Liabilities", "amount"]
    total_equity         = position_summary.loc["Total Equity", "amount"]

    currencyTotalAssets  = currency(total_assets)
    curLia               = currency(total_liabilities)
    curEqu               = currency(total_equity)
    
    balance_script, balance_text, verdict_color, ratio = isBalanced()
    position_summary["amount"] = position_summary["amount"].map(currency)


    story = [
        f'<font color="{COLORS["fgc"]}">Financial Report: {subsidiary}</font>',
        [
            f"As of {date} | Currency: {currencyType}",
            [
                "Position Summary",
                [[[
                    position_summary,
                    balance_script + f'<font color="{verdict_color}">{balance_text}</font>'
                ]]],
                "Health Check",
                [
                    f"Current Ratio: {ratio:.2f}",
                    [[
                        f"<i>Current Ratio = Current Assets ÷ Current Liabilities = {currency(current_assets)} ÷ {currency(current_liabilities)}</i>",
                        significant_accounts,
                    ]]
                ],
            ]
        ]
    ]

    if toggleAI:
        story[1][1] += ["Insights", [[[getClaudeQuote()]]]]

    buildPDF(story, path=f"{directory}HealthCheck.pdf")

if __name__ == "__main__":
    test_date = datetime.today().strftime('%d-%m-%Y')
    asOf = test_date.split("-")

    if int(asOf[1]) >= int(alias["fiscal_month"]):
        fiscal_year = asOf[2]
    else:
        fiscal_year = str(int(asOf[2])-1)
    

    main(date=          ["31", asOf[1], asOf[2]], 
         currencyType=  "GBP", 
         fy=            [alias["fiscal_day"], alias["fiscal_month"], fiscal_year], 
         directory=     "", 
         subsidiary=    "Consolidated")