import pandas as pd
from GUI import COLORS
from ClaudeClient import ask
from NetSuiteClient import query
from PDF_Creator import buildPDF, currency

# A4 dimensions, unpacked so the page-drawing callback can reference them.

# Height of the banner that sits behind the title, in points.
BANNER_HEIGHT = 100

############ VARIABLES For INPUTS ############
# These variables are printed onto the pdf and will be passed down from the previous code. Currently contains place holders
subsidiary = "UK Parent Company"
symbol = "\u00A3"
currencyType = f"GBP ({symbol})"
basis = "Accural"


classify = """(
    SELECT CASE 
        WHEN a.accttype IN ('Bank','AcctRec','OthCurrAsset','UnbilledRec') 
            THEN 'Current Assets' 
        WHEN a.accttype = 'FixedAsset' 
            THEN 'Fixed Assets' 
        WHEN a.accttype IN ('OthAsset','DeferExpense') 
            THEN 'Other Assets' 
        WHEN a.accttype IN ('AcctPay','CredCard','OthCurrLiab','DeferRevenue') 
            THEN 'Current Liabilities' 
        WHEN a.accttype = 'LongTermLiab' 
            THEN 'Long-Term Liabilities' 
    END AS"""
joinedTable = """
    transactionaccountingline tal 
    INNER JOIN account a ON tal.account = a.id 
    INNER JOIN transaction t ON tal.transaction = t.id 
"""
date = "11/6/2026"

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
                    SUM(amount) AS balance 
                FROM classified 
                GROUP BY category 
                """)
print(summary)
df = pd.DataFrame(data=summary)
df["balance"] = pd.to_numeric(df["balance"])

df = (df.set_index('category').reindex(["Current Assets", "Fixed Assets", "Other Assets", "Current Liabilities", "Long-Term Liabilities", "Retained Earnings", "Net Income"], fill_value=0)).reset_index()

totals = pd.DataFrame(data = [
        {"category": "Total Assets", "balance": sum(df.iloc[0:3]["balance"])},
        {"category": "Total Liabilities", "balance": sum(df.iloc[3:5]["balance"])},
        {"category": "Total Equity", "balance": sum(df.iloc[5:]["balance"])}], 
    index=[0,1,2])
df = pd.concat([df.iloc[:3], totals.iloc[0:1], df.iloc[3:5], totals.iloc[1:2], df.iloc[5:], totals.iloc[2:3]]).reset_index(drop=True)

posSum = pd.DataFrame(df.loc[:,"balance"]).set_index(df["category"])

balanced = False
balanceText = ""


# Build the position-summary table straight from df: it already holds the rows
# in display order with the "Total ..." subtotal rows interleaved. Format each
# balance through currency() and remember which rows are subtotals (category
# starts with "Total") so we can style them below.


# Pull the three group totals as scalars (posSum is indexed by category and has
# a single "balance" column, so .loc[label, "balance"] is a single number).
total_assets      = posSum.loc["Total Assets", "balance"]
total_liabilities = abs(posSum.loc["Total Liabilities", "balance"])
total_equity      = posSum.loc["Total Equity", "balance"]

# Books balance when Assets == Liabilities + Equity. Comparing the currency()
# strings rounds both to the penny before checking (a built-in tolerance).
balanced = currency(total_assets) == currency(total_liabilities + total_equity)
if balanced:
    balanceScript = [
        f"Your <b>Assets</b> ({currency(total_assets)}) are equal to your "
        f"<b>Liabilities</b> ({currency(total_liabilities)}) plus your "
        f"<b>Equity</b> ({currency(total_equity)})",
        f"which is {currency(total_liabilities + total_equity)}.",
    ]
    balanceText = "<b>Your books are balanced.</b>"
    verdict_color = "#009130"
else:
    balanceScript = [
        f"Your <b>Assets</b> ({currency(total_assets)}) are <b>not equal</b> to your "
        f"<b>Liabilities</b> ({currency(total_liabilities)}) plus your "
        f"<b>Equity</b> ({currency(total_equity)})",
        f"which is {currency(total_liabilities + total_equity)}.",
    ]
    balanceText = "<b>Your books are not balanced.</b>"
    verdict_color = "#D10000"



# colWidths sum to doc.width (page width minus L/R margins) so the table
# stretches edge to edge; 70/30 favors the sub-category labels over amounts.
# position_table = Table(table_data, hAlign="CENTER",
#                        colWidths=[doc.width * 0.7, doc.width * 0.3])
# position_table.setStyle(TableStyle(table_style))

ratio = total_assets / total_liabilities

# Title 
story = [
    f'<font color="{COLORS["fgc"]}">Financial Report beep: {subsidiary}</font>',
    [
        f"As of {date} | Currency: {currencyType} | Basis: {basis}",
        [
            "Position Summary",
            [[[
                df,
                balanceScript[0],
                f'{balanceScript[1]} <font color="{verdict_color}">{balanceText}</font>'
            ]]],
            "Health Check",
            [[[
                f"Current Ratio: {ratio:.2f}",
                f"<i>Current Ratio = Current Assets ÷ Total Liabilities = {currency(total_assets)} + {currency(total_liabilities)}</i>"
            ]]]
        ]
    ]
]

buildPDF(story)