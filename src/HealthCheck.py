"""
@author: Christopher Chapple
@credits: Christopher Chapple, Serhii Tymoshenko
@version 0.26.6.25
@maintainer: Christopher Chapple
@email: christopher@cloudoingood.com
@status Development

The Future of Finance — Health Check.

A simple financial health check report. Makes several calls to Oracle's SuiteQL API to gather only the relevant data, then stores the data in a python readable format. After sending this information to Anthropic API to get a human readable insights section, all the collected data is sent onwards to download the formatted report.
"""

import pandas as pd
from ClaudeClient import ask
from PDF_Creator import buildPDF
from Styles import COLORS, currency, percentage
import QueryHandler as q
from concurrent.futures import ThreadPoolExecutor

# Toggles whether to call the Anthropic API (time-consuming) or run with previously generated output *for testing purposes*
toggleAI = False


def main(date:str, currencyType:str, fy:str, 
         directory:str, subsidiary:str):
    """
    Makes SQL Calls to gather information and prepares 
    it for pdf display, then calls Anthropic to make insights.

    :param date: The "as of" date for the desired transaction 
    stored in "DD/MM/YYYY" format
    :type date: str
    
    :param currencyType: Holds the type of currency (right now 
    just for display purposes) as, for example, "USD ($)"
    :type currencyType: str

    :param fy: The start date of the last fiscal year, for some
    companies this may be 01/01/XXXX but for some it may be 01/04/XXXX or perhaps some other date.
    :type fy: str

    :param directory: The path to the desired download location for
    the completed pdf. Passed through this method so that it can be passed on to the pdf creator further on but does not serve a particular purpose in this section of the code.
    :type directory: str

    :param subsidiary: The targeted subsidiary of the report
    """


    ######################## VARIABLE DECLARATIONS ########################
    symbol = currencyType.split("(")[1].strip(")")  # "USD ($)" -> "$"
    date = f"{date[0]}/{date[1]}/{date[2]}"
    fyDate = f"{fy[0]}/{fy[1]}/{fy[2]}"

    subsidiary_id = q.getSubsidiary(subsidiary)

    ################### ASSETS, LIABILITIES, AND EQUITY ###################
    # getCategories returns the five balance-sheet category totals; Net Income
    # and Retained Earnings need their own date windows, so they run separately.
    # All four queries run concurrently — wall-clock is the slowest one.
    with ThreadPoolExecutor(max_workers=4) as ex:
        f_summary   = ex.submit(q.getCategories,
                                ["Current Assets", "Fixed Assets", "Other Assets", "Current Liabilities", "Long-Term Liabilities"],
                                date, subsidiary_id)
        f_netincome = ex.submit(q.getNetIncome, date, subsidiary_id, fyDate)
        f_retained  = ex.submit(q.getRetainedEarnings, date, subsidiary_id, fyDate)
        f_cats      = ex.submit(q.getSignificantAccounts, date, fyDate, subsidiary_id, 3)

    summary = f_summary.result()
    summary += [{"category":"Net Income", "amount":f_netincome.result()[0]["net_income"]}]
    summary += [{"category":"Retained Earnings", "amount":f_retained.result()[0]["retained_earnings"]}]
    accounts = f_cats.result()

    df = pd.DataFrame(data=summary)
    df["amount"] = pd.to_numeric(df["amount"])

    df = (df.set_index('category').reindex(["Current Assets", "Fixed Assets", "Other Assets", "Current Liabilities", "Long-Term Liabilities", "Retained Earnings", "Net Income"], fill_value=0)).reset_index()

    totals = pd.DataFrame(data = [
            {"category": "Total Assets", "amount": sum(df.iloc[0:3]["amount"])},
            {"category": "Total Liabilities", "amount": sum(df.iloc[3:5]["amount"])},
            {"category": "Total Equity", "amount": sum(df.iloc[5:]["amount"])}], 
        index=[0,1,2])
    df = pd.concat([df.iloc[:3], totals.iloc[0:1], df.iloc[3:5], totals.iloc[1:2], df.iloc[5:], totals.iloc[2:3]]).reset_index(drop=True)

    # print("\nData Processed:\n", df)

    posSum = pd.DataFrame(df.loc[:,"amount"]).set_index(df["category"])


    sigAcc = []
    """A list of accounts that hold a significant proportion of their respective category"""

    i = 0
    while i < len(accounts):
        cat = accounts[i]["category"]
        try:
            accounts[i]["percentage"] = float(accounts[i]["amount"]) / float(df[df["category"] == cat]["amount"].item())
        except(ZeroDivisionError):
            accounts[i]["percentage"] = 0
        if accounts[i]["percentage"] < 0.2:
            accounts.pop(i)
            continue
        accounts[i]["percentage"] = percentage(accounts[i]["percentage"])
        accounts[i]["category"] = cat
        accounts[i]["amount"] = currency(symbol, float(accounts[i]["amount"]))
        i += 1
    sigAcc += accounts
    

    sigAcc = pd.DataFrame(data=sigAcc)
    sigAcc = sigAcc.iloc[:,[0,2,3,1]]
    # print(sigAcc)


    current_assets = posSum.loc["Current Assets", "amount"]
    current_liabilities = posSum.loc["Current Liabilities", "amount"]

    total_assets = posSum.loc["Total Assets", "amount"]
    currencyTotalAssets = currency(symbol, total_assets)

    total_liabilities = posSum.loc["Total Liabilities", "amount"]
    curLia = currency(symbol, total_liabilities)

    total_equity      = posSum.loc["Total Equity", "amount"]
    curEqu = currency(symbol, total_equity)

    balanced = currencyTotalAssets == currency(symbol, total_liabilities + total_equity)
    if balanced:
        balanceScript = f"""Your <b>Assets</b> ({currencyTotalAssets}) are equal to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}) which is {currency(symbol, total_liabilities + total_equity)}.""" 
        balanceText = "<b>Your books are balanced.</b>"
        verdict_color = "#009130"
    else:
        balanceScript = f"""Your <b>Assets</b> ({currencyTotalAssets}) are <b>not equal</b> to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}) which is {currency(symbol, total_liabilities + total_equity)}."""
        balanceText = "<b>Your books are not balanced.</b>"
        verdict_color = "#D10000"


    ratio = current_assets / current_liabilities

    

    quote = ""
    if toggleAI:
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
            {df.to_string(index=False)}
            </position_summary>
            <flagged_accounts>
            {sigAcc.to_string(index=False)}
            </flagged_accounts>
            <assets_to_liabilities_ratio>
            {ratio}
            </assets_to_liabilities_ratio>"""
        print("Generating Quote...\n")
        quote = str(ask(prompt, system=system, max_tokens=1000))

    else:
        quote = """
            <p>The organization demonstrates a robust financial position, with <b>total assets of £7,295,469.43</b> underpinned predominantly by <b>current assets of £7,232,279.43</b>, reflecting an asset base that is highly liquid in nature. This is further corroborated by an exceptionally strong current ratio of <b>238.79</b>, indicating that the organization holds nearly 239 times more current assets than current liabilities of <b>£30,551.20</b>. While this extraordinary liquidity ratio signals an impressive capacity to meet short-term obligations, it may also suggest that funds are not being deployed as efficiently as possible, and the organization may wish to consider more strategic allocation of its reserves.</p>
            <p>A significant concentration risk is evident within the current assets, with the <b>1010 Current Account Parent holding £4,923,698.40</b>, representing approximately <b>68.08%</b> of total current assets. Additionally, <b>pledges receivable stand at £766,985.00 (10.61%)</b>, which warrants monitoring given the inherent uncertainty in pledge fulfilment. On the income side, the organization is notably reliant on <b>corporate donations (£5,859,625.00)</b>, which account for a striking <b>316.31%</b> of net income, and <b>special events gift revenue (£3,324,405.00)</b> at <b>179.46%</b> of net income, suggesting these revenue streams significantly shape overall financial performance. <b>Salaries and wages of £1,617,000.00</b> represent a considerable <b>87.29%</b> of net income, highlighting staffing as the dominant operational expenditure. The organization's <b>net income of £1,852,487.23</b> and <b>total equity of £7,264,918.23</b> reflect a financially stable entity, though diversification of revenue streams and more active asset deployment should be considered as strategic priorities going forward.</p>"""

    story = [
        f'<font color="{COLORS["fgc"]}">Financial Report: {subsidiary}</font>',
        [
            f"As of {date} | Currency: {currencyType}",
            [
                "Position Summary",
                [[[
                    df,
                    balanceScript + f'<font color="{verdict_color}">{balanceText}</font>'
                ]]],
                "Health Check",
                [
                    f"Current Ratio: {ratio:.2f}",
                    [[
                        f"<i>Current Ratio = Current Assets ÷ Current Liabilities = {currency(symbol, current_assets)} ÷ {currency(symbol, current_liabilities)}</i>",
                        sigAcc,
                    ]]
                ],
                "Insights",
                [[[
                    quote
                ]]]
            ]
        ]
    ]

    buildPDF(story, path=f"{directory}HealthCheck.pdf")
    print("Health Check Completed")

if __name__ == "__main__":
    main(["11", "6", "2026"], "GBP (\u00A3)", ["1", "4", "2026"], "", "Consolidated")