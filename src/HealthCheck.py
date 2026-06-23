import pandas as pd
from GUI import COLORS
from ClaudeClient import ask
from NetSuiteClient import query
from PDF_Creator import buildPDF, currency
import time

# Calculate the start time
start = time.time()

# A4 dimensions, unpacked so the page-drawing callback can reference them.

# Height of the banner that sits behind the title, in points.
BANNER_HEIGHT = 100

############ VARIABLES For INPUTS ############
# These variables are printed onto the pdf and will be passed down from the previous code. Currently contains place holders
subsidiary = "UK Parent Company"
symbol = "\u00A3"
currencyType = f"GBP ({symbol})"
basis = "Accural"
date = "11/6/2026"
fyDate = "01/04/2026"

currentAssets = "a.accttype IN ('Bank','AcctRec','OthCurrAsset','UnbilledRec')"
fixedAssets = "a.accttype = 'FixedAsset'"
otherAssets = "a.accttype IN ('OthAsset','DeferExpense')"
currentLiabilities = "a.accttype IN ('AcctPay','CredCard','OthCurrLiab','DeferRevenue')"
longtermLiabilities = "a.accttype = 'LongTermLiab'"
net_Income = "a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')"
retEarnings = "a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')"


categories = {"Current Assets": currentAssets,
              "Fixed Assets": fixedAssets,
              "Other Assets": otherAssets,
              "Current Liabilities": currentLiabilities,
              "Long-Term Liabilities": longtermLiabilities,
              "Retained Earnings": retEarnings,
              "Net Income": net_Income}

classify = f"""(
    SELECT CASE 
        WHEN {currentAssets}
            THEN 'Current Assets' 
        WHEN {fixedAssets}
            THEN 'Fixed Assets' 
        WHEN {otherAssets}
            THEN 'Other Assets' 
        WHEN {currentLiabilities}
            THEN 'Current Liabilities' 
        WHEN {longtermLiabilities}
            THEN 'Long-Term Liabilities' 
    END AS"""
joinedTable = """
    transactionaccountingline tal 
    INNER JOIN account a ON tal.account = a.id 
    INNER JOIN transaction t ON tal.transaction = t.id 
"""

print("Beginning Summary Query")
summary = query(f"""
    WITH classified AS {classify} category, 
        tal.amount AS amount 
    FROM {joinedTable}
    WHERE 
        tal.posting = 'T' 
        AND t.trandate <= TO_DATE('{date}','DD/MM/YYYY') 
        AND a.accttype IN ('Bank','AcctRec','OthCurrAsset','UnbilledRec','FixedAsset','OthAsset','DeferExpense','AcctPay','CredCard','OthCurrLiab','DeferRevenue','LongTermLiab')) 
    SELECT 
        category, 
        SUM(amount) AS amount 
    FROM classified 
    GROUP BY category""")

print("Beginning Net Income Query")
netIncome = query(f"""
    SELECT -1 * SUM(tal.amount) AS net_income 
    FROM {joinedTable}
    WHERE tal.posting = 'T' 
        AND a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS') 
        AND t.trandate >= TO_DATE('01/01/2026','DD/MM/YYYY') 
        AND t.trandate <= TO_DATE('11/06/2026','DD/MM/YYYY')"""
    )[0]["net_income"]

print("Beginning Retained Earnings Query")
retainedEarnings = query(""
                         "SELECT -1 * SUM(tal.amount) AS retained_earnings FROM transactionaccountingline tal INNER JOIN account a ON tal.account = a.id INNER JOIN transaction t ON tal.transaction = t.id WHERE tal.posting = 'T' AND ((a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS') AND t.trandate < TO_DATE('01/01/2026','DD/MM/YYYY')) OR (a.accttype = 'Equity' AND t.trandate <= TO_DATE('11/06/2026','DD/MM/YYYY')))""")[0]["retained_earnings"]

print("Queries Finished")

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

print("\nData Processed:", df)

posSum = pd.DataFrame(df.loc[:,"amount"]).set_index(df["category"])

balanced = False
balanceText = ""

sigAcc = []
cats = [currentAssets, fixedAssets, otherAssets, currentLiabilities, longtermLiabilities, retEarnings, net_Income]

print("\nBeginning Catagorical Queries")
for cat in categories:
    print(cat)
    accounts =  query(f"""
                     SELECT 
                        a.accountsearchdisplayname AS account, 
                        ABS(SUM(tal.amount)) AS amount 
                    FROM {joinedTable} 
                    WHERE {categories[cat]} AND t.trandate <= TO_DATE('11/06/2026','DD/MM/YYYY') GROUP BY a.accountsearchdisplayname ORDER BY -abs(sum(tal.amount))""", limit=3, getAll=False)
    for i in range(len(accounts)):
        accounts[i]["category"] = cat
        accounts[i]["amount"] = float(accounts[i]["amount"])
        accounts[i]["percentage"] = accounts[i]["amount"] / df[df["category"] == cat]["amount"].item()
        keep = accounts[i]["percentage"] >= 0.2
        if keep:
            sigAcc += accounts
        

sigAcc = pd.DataFrame(data=sigAcc)
print(sigAcc)

# Pull the three group totals as scalars (posSum is indexed by category and has
# a single "amount" column, so .loc[label, "amount"] is a single number).
total_assets      = posSum.loc["Total Assets", "amount"]
total_liabilities = abs(posSum.loc["Total Liabilities", "amount"])
total_equity      = posSum.loc["Total Equity", "amount"]

# Books amount when Assets == Liabilities + Equity. Comparing the currency()
# strings rounds both to the penny before checking (a built-in tolerance).
balanced = currency(total_assets) == currency(total_liabilities + total_equity)
if balanced:
    balanceScript = f"""Your <b>Assets</b> ({currency(total_assets)}) are equal to your <b>Liabilities</b> ({currency(total_liabilities)}) plus your <b>Equity</b> ({currency(total_equity)}) which is {currency(total_liabilities + total_equity)}.""" 
    balanceText = "<b>Your books are balanced.</b>"
    verdict_color = "#009130"
else:
    balanceScript = f"""Your <b>Assets</b> ({currency(total_assets)}) are <b>not equal</b> to your <b>Liabilities</b> ({currency(total_liabilities)}) plus your <b>Equity</b> ({currency(total_equity)}) which is {currency(total_liabilities + total_equity)}."""
    balanceText = "<b>Your books are not balanced.</b>"
    verdict_color = "#D10000"


ratio = total_assets / total_liabilities

prompt = f"""You are to give a 300 to 500 word report about a non-profit organization based on the given statistics.
The position summary is as follows:
{df}
Some flagged accounts are as follows:
{sigAcc}
The current ratio is {ratio}
It is vital that you use only the numbers given here, and prefered that you reference these numbers when making statements about the companies performance. Your output will only be read as text so please keep that in mind when formatting your answer.
"""

quote = str(ask(prompt, max_tokens=1000))


story = [
    f'<font color="{COLORS["fgc"]}">Financial Report beep: {subsidiary}</font>',
    [
        f"As of {date} | Currency: {currencyType} | Basis: {basis}",
        [
            "Position Summary",
            [[[
                df,
                balanceScript + f'<font color="{verdict_color}">{balanceText}</font>'
            ]]],
            "Health Check",
            [[[
                f"Current Ratio: {ratio:.2f}",
                f"<i>Current Ratio = Current Assets ÷ Total Liabilities = {currency(total_assets)} + {currency(total_liabilities)}</i>",
                sigAcc,
                quote
            ]]]
        ]
    ]
]

buildPDF(story)


end = time.time()
length = end - start
# Show the results : this can be altered however you like
print("Code finished in", length, "seconds")