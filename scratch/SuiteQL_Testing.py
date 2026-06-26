from NetSuiteClient import query
from pandas import DataFrame


prompt = """
    SELECT a.id AS account_id, a.acctNumber AS account_number, a.fullName AS account_name, a.acctType AS account_type, CASE a.acctType WHEN 'Income' THEN '1 - Revenue' WHEN 'OthIncome' THEN '2 - Other Income' WHEN 'COGS' THEN '3 - Cost of Goods Sold' WHEN 'Expense' THEN '4 - Operating Expenses' WHEN 'OthExpense' THEN '5 - Other Expenses' END AS pl_section, a.class AS account_class, NVL(SUM(tl.amount), 0) AS net_balance FROM account a LEFT JOIN transactionline tl ON tl.account = a.id AND tl.posting = 'T' LEFT JOIN transaction t ON t.id = tl.transaction AND t.posting = 'T' AND t.trandate >= TO_DATE('2025-01-01', 'YYYY-MM-DD') AND t.trandate <= TO_DATE('2025-12-31', 'YYYY-MM-DD') WHERE a.acctType IN ('Income', 'OthIncome', 'COGS', 'Expense', 'OthExpense') GROUP BY a.id, a.acctNumber, a.fullName, a.acctType, a.class HAVING NVL(SUM(tl.amount), 0) <> 0 ORDER BY pl_section, a.acctNumber
"""

output = query(prompt=prompt)
output = DataFrame(data = output)

print(output)