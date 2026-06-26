"""
@author: Christopher Chapple
@credits: Christopher Chapple, Serhii Tymoshenko
@version 0.26.6.25
@maintainer: Christopher Chapple
@email: christopher@cloudoingood.com
@status Development

The Future of Finance — Health Check.

A simple financial health check report. Makes several calls to Oracle's SuiteQL API to gather only the relevant data, then stores the data in a python readable format. After sending this information to Anthropic API to get a human readable insights section, all the colected data is sent onwards to download the formatted report.
"""

import pandas as pd
from ClaudeClient import ask
from NetSuiteClient import query
from PDF_Creator import buildPDF
from Styles import COLORS, currency, percentage

# Toggles wether to call Anthropic API which is timeconsuming or to run with previously generated output *for testing pruposes*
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


    ######################## VARIABLES DECLERATIONS ########################
    symbol = currencyType.split("(")[1].strip(")")  # "USD ($)" -> "$"
    basis = "Accural"
    date = f"{date[0]}/{date[1]}/{date[2]}"
    fyDate = f"{fy[0]}/{fy[1]}/{fy[2]}"

    ####################### SQL STATEMENT SHORTHANDS #######################
    # Simplifies SQL by storing redundant statments in variables
    subsidiary_search = ""
    if subsidiary != "Consolidated":
        subsidiary_id = query(
            f"SELECT id FROM subsidiary WHERE name = '{subsidiary}'")[0]["id"]
        subsidiary_search = f"AND tl.subsidiary = {subsidiary_id}"

    # The 
    current_assets = "a.accttype IN ('Bank','AcctRec','OthCurrAsset','UnbilledRec')"
    fixed_assets = "a.accttype = 'FixedAsset'"
    other_assets = "a.accttype IN ('OthAsset','DeferExpense')"
    current_liabilities = "a.accttype IN ('AcctPay','CredCard','OthCurrLiab','DeferRevenue')"
    long_term = "a.accttype = 'LongTermLiab'"
    net_Income = "a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')"
    retained_earnings = "a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')"

    # A shorthand for the Grouping statement that puts transactions into the categories we are looking for
    classify = f"""(
        SELECT CASE 
            WHEN {current_assets}
                THEN 'Current Assets' 
            WHEN {fixed_assets}
                THEN 'Fixed Assets' 
            WHEN {other_assets}
                THEN 'Other Assets' 
            WHEN {current_liabilities}
                THEN 'Current Liabilities' 
            WHEN {long_term}
                THEN 'Long-Term Liabilities' 
        END AS"""
    # The joined table that all of the queries use
    joinedTable = """
        transactionaccountingline tal 
        INNER JOIN account a 
            ON tal.account = a.id 
        INNER JOIN transaction t 
            ON tal.transaction = t.id 
        INNER JOIN transactionline tl
            ON tal.transaction = tl.transaction
            AND tal.transactionline = tl.id
    """
    
    ################### ASSETS, LIABILITIES, AND EQUITY ###################

    ######## ASSETS AND LIABILITIES ########
    print("Beginning Summary Query...\n")
    summary = query(f"""
        WITH classified AS {classify} category, 
            tal.amount AS amount 
        FROM {joinedTable}
        WHERE 
            tal.posting = 'T' 
            AND t.trandate <= TO_DATE('{date}','DD/MM/YYYY') 
            AND a.accttype IN ('Bank','AcctRec','OthCurrAsset','UnbilledRec','FixedAsset','OthAsset','DeferExpense','AcctPay','CredCard','OthCurrLiab','DeferRevenue','LongTermLiab')
            {subsidiary_search})
        SELECT 
            category, 
            ABS(SUM(amount)) AS amount 
        FROM classified 
        GROUP BY category""")

    ############# NET INCOME #############
    print("Beginning Net Income Query...\n")
    netIncome = query(f"""
        SELECT -1 * SUM(tal.amount) AS net_income 
        FROM {joinedTable}
        WHERE tal.posting = 'T' 
            AND a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS') 
            AND t.trandate >= TO_DATE('{fyDate}','DD/MM/YYYY')
            AND t.trandate <= TO_DATE('{date}','DD/MM/YYYY')
            {subsidiary_search}"""
        )[0]["net_income"]

    ########## RETAINED EARNINGS ##########
    print("Beginning Retained Earnings Query...\n")
    retainedEarnings = query(f"""
        SELECT -1 * SUM(tal.amount) AS retained_earnings
        FROM {joinedTable}
        WHERE tal.posting = 'T'
            AND ((a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')
                AND t.trandate < TO_DATE('{fyDate}','DD/MM/YYYY'))
            OR (a.accttype = 'Equity'
                AND t.trandate <= TO_DATE('{date}','DD/MM/YYYY')))
            {subsidiary_search}""")[0]["retained_earnings"]

    print("Queries Finished\n")

    summary += [{'amount': netIncome, 'category': "Net Income"}]
    summary += [{'amount': retainedEarnings, 'category': "Retained Earnings"}]
    df = pd.DataFrame(data=summary)
    df["amount"] = pd.to_numeric(df["amount"])

    df = (df.set_index('category').reindex(["Current Assets", "Fixed Assets", "Other Assets", "Current Liabilities", "Long-Term Liabilities", "Retained Earnings", "Net Income"], fill_value=0)).reset_index()

    totals = pd.DataFrame(data = [
            {"category": "Total Assets", "amount": sum(df.iloc[0:3]["amount"])},
            {"category": "Total Liabilities", "amount": sum(df.iloc[3:5]["amount"])},
            {"category": "Total Equity", "amount": sum(df.iloc[5:]["amount"])}], 
        index=[0,1,2])
    df = pd.concat([df.iloc[:3], totals.iloc[0:1], df.iloc[3:5], totals.iloc[1:2], df.iloc[5:], totals.iloc[2:3]]).reset_index(drop=True)

    print("\nData Processed:\n", df)

    posSum = pd.DataFrame(df.loc[:,"amount"]).set_index(df["category"])


    sigAcc = []
    """A list of accounts that hold a significant proportion of their respective category"""

    asOf = f"t.trandate <= TO_DATE('{date}','DD/MM/YYYY')"

    head = 3

    prompt = f"""
    WITH classified AS (
        SELECT
            CASE
                WHEN {current_assets}      
                    THEN 'Current Assets'
                WHEN {fixed_assets}        
                    THEN 'Fixed Assets'
                WHEN {other_assets}        
                    THEN 'Other Assets'
                WHEN {current_liabilities} 
                    THEN 'Current Liabilities'
                WHEN {long_term} 
                    THEN 'Long-Term Liabilities'
                WHEN {net_Income} 
                    AND t.trandate >= TO_DATE('{fyDate}','DD/MM/YYYY') 
                    THEN 'Net Income'
                WHEN {net_Income} 
                    AND t.trandate <  TO_DATE('{fyDate}','DD/MM/YYYY') 
                    THEN 'Retained Earnings'
                WHEN a.accttype = 'Equity'
                    THEN 'Retained Earnings'
            END AS category,
            a.accountsearchdisplayname AS account,
            tal.amount AS amount
        FROM {joinedTable}
        WHERE tal.posting = 'T' AND {asOf} {subsidiary_search}
    ),
    aggregated AS (
        SELECT category, account, 
            ABS(SUM(amount)) AS amount
        FROM classified
        WHERE category IS NOT NULL
        GROUP BY category, account
    ),
    ranked AS (
        SELECT category, account, amount,
            ROW_NUMBER() OVER (PARTITION BY category ORDER BY amount DESC) AS rn
        FROM aggregated
    )
    SELECT account, category, amount
    FROM ranked
    WHERE rn <= {head}
    ORDER BY category, amount DESC
    """
    
    print("\nBeginning Catagorical Queries...")

    accounts =  query(prompt)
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
    print(sigAcc)



    total_assets      = posSum.loc["Total Assets", "amount"]
    currencyTotalAssets = currency(symbol, total_assets)

    total_liabilities = abs(posSum.loc["Total Liabilities", "amount"])
    curLia = currency(symbol, total_liabilities)

    total_equity      = posSum.loc["Total Equity", "amount"]
    curEqu = currency(symbol, total_equity)

    balanceText = ""
    balanced = currencyTotalAssets == currency(symbol, total_liabilities + total_equity)
    if balanced:
        balanceScript = f"""Your <b>Assets</b> ({currencyTotalAssets}) are equal to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}) which is {currency(symbol, total_liabilities + total_equity)}.""" 
        balanceText = "<b>Your books are balanced.</b>"
        verdict_color = "#009130"
    else:
        balanceScript = f"""Your <b>Assets</b> ({currencyTotalAssets}) are <b>not equal</b> to your <b>Liabilities</b> ({curLia}) plus your <b>Equity</b> ({curEqu}) which is {currency(symbol, total_liabilities + total_equity)}."""
        balanceText = "<b>Your books are not balanced.</b>"
        verdict_color = "#D10000"


    ratio = total_assets / total_liabilities

    

    quote = ""
    if toggleAI:
        prompt = f"You are to give a 250 word report about a non-profit organization based on the given statistics. Keep the tone professional. The position summary is as follows: {df}. Some flagged accounts are as follows: {sigAcc}. The current ratio is {ratio}. The report is in {symbol}. Assume that all of these statistics can be plainly viewed and focus your response on deeper level insights. It is vital that you use only the numbers given here, and preferred that you reference these numbers when making statements about the companies performance. Please give your answer as a paragraph(s) of text, using HTML tags to bold or italicize words and numbers for emphasis. The headers are provided for you so provide ONLY the paragraph(s). Please seperate paragraphs using the tags <p> and </p>"
        print("Generating Quote...\n")
        quote = str(ask(prompt, max_tokens=1000))
        print(quote)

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
                        f"<i>Current Ratio = Current Assets ÷ Total Liabilities = {currencyTotalAssets} + {curLia}</i>",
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

if __name__ == "__main__":
    main(["11", "6", "2026"], "GBP (\u00A3)", ["1", "4", "2026"], "", "Consolidated")