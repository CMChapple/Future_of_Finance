from NetSuiteClient import query

category_search = {
    "Current Assets" : "a.accttype IN ('Bank','AcctRec','OthCurrAsset','UnbilledRec')",
    "Fixed Assets" : "a.accttype = 'FixedAsset'",
    "Other Assets" : "a.accttype IN ('OthAsset','DeferExpense')",
    "Current Liabilities" : "a.accttype IN ('AcctPay','CredCard','OthCurrLiab','DeferRevenue')",
    "Long-Term Liabilities" : "a.accttype = 'LongTermLiab'",
    "Net Income" : "a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')",
    "Retained Earnings" : "a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')"
}

joined_table = """
        transactionaccountingline tal 
        INNER JOIN account a 
            ON tal.account = a.id 
        INNER JOIN transaction t 
            ON tal.transaction = t.id 
        INNER JOIN transactionline tl
            ON tal.transaction = tl.transaction
            AND tal.transactionline = tl.id
    """



def getSubsidiary(name:str):
    """
    Returns the internal id for a subsidiary given its name.

    :param name: The name of the chosen subsidiary
    :type name: str
    :returns: The subsidiary's internal id (a number, returned as a string), or
        "" for "Consolidated" (which applies no subsidiary filter)
    :rtype: str
    """
    if name == "Consolidated":
        return ""
    else:
        prompt = f"SELECT id FROM subsidiary WHERE name = '{name}'"
        return query(prompt)[0]["id"]

def getCategories(categories: list, date: str, subsidiary_id: str = ""):
    """
    Computes the as-of-date total for each requested balance-sheet category in
    a single query.

    A CASE assigns every transaction line to one category (or NULL), then the
    outer query aggregates per category as-of `date`. Liability categories are
    negated so their credit balances read as positive. Net Income and Retained
    Earnings are date-window-specific and come from their own functions.

    :param categories: The category names to compute (keys of category_search)
    :param date: The "as of" date in DD/MM/YYYY format
    :param subsidiary_id: A subsidiary internal id, or "" for consolidated
    :returns: One row per category: {"category", "amount"}
    :rtype: list
    """
    as_of = f"t.trandate <= TO_DATE('{date}','DD/MM/YYYY')"

    # subsidiary_id is the bare internal id (or ""), so build the predicate here.
    subsidiary_search = f"AND tl.subsidiary = {subsidiary_id}" if subsidiary_id else ""
    
    branches = []
    for cat in categories:
        branches.append(f"WHEN {category_search[cat]} THEN '{cat}'")

    classify = "CASE " + " ".join(branches) + " END"

    prompt = f"""
        WITH classified AS
            (SELECT
                {classify} AS category,
                tal.amount AS amount
            FROM {joined_table}
            WHERE
                tal.posting = 'T'
                AND {as_of}
                AND a.accttype IN ('Bank','AcctRec','OthCurrAsset','UnbilledRec','FixedAsset','OthAsset','DeferExpense','AcctPay','CredCard','OthCurrLiab','DeferRevenue','LongTermLiab')
                {subsidiary_search})
        SELECT
            category,
            CASE
                WHEN category IN ('Net Income','Retained Earnings', 'Current Liabilities', 'Long-Term Liabilities') THEN -1 * SUM(amount)
                ELSE ABS(SUM(amount))
            END AS amount
        FROM classified
        WHERE category IS NOT NULL
        GROUP BY category
        """
    return query(prompt)

# I wanted to include getRet... and getNet... in the previous method but they were slowing down performance, even when called seperately due to the size of the COGS category so I left them split

def getRetainedEarnings(date: str, subsidiary_id: str = "", fy: str = None):
    
    subsidiary_search = f"AND tl.subsidiary = {subsidiary_id}" if subsidiary_id else ""

    prompt = f"""
    SELECT -1 * SUM(tal.amount) AS retained_earnings
        FROM {joined_table}
        WHERE tal.posting = 'T'
            AND ((a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS')
                AND t.trandate < TO_DATE('{fy}','DD/MM/YYYY'))
            OR (a.accttype = 'Equity'
                AND t.trandate <= TO_DATE('{date}','DD/MM/YYYY')))
            {subsidiary_search}
        """
    return query(prompt)

def getNetIncome(date: str, subsidiary_id: str = "", fy: str = None):
     
    subsidiary_search = f"AND tl.subsidiary = {subsidiary_id}" if subsidiary_id else ""
    
    prompt = f"""
        SELECT -1 * SUM(tal.amount) AS net_income 
        FROM {joined_table}
        WHERE tal.posting = 'T' 
            AND a.accttype IN ('Income','OthIncome','Expense','OthExpense','COGS') 
            AND t.trandate >= TO_DATE('{fy}','DD/MM/YYYY')
            AND t.trandate <= TO_DATE('{date}','DD/MM/YYYY')
            {subsidiary_search}"""
    
    return query(prompt)

def getSignificantAccounts(date:str, fy:str, subsidiary_id:str, head:int):

    subsidiary_search = f"AND tl.subsidiary = {subsidiary_id}" if subsidiary_id else ""

    prompt = f"""
    WITH classified AS (
        SELECT
            CASE
                WHEN {category_search["Current Assets"]}      
                    THEN 'Current Assets'
                WHEN {category_search["Fixed Assets"]}        
                    THEN 'Fixed Assets'
                WHEN {category_search["Other Assets"]}        
                    THEN 'Other Assets'
                WHEN {category_search["Current Liabilities"]} 
                    THEN 'Current Liabilities'
                WHEN {category_search["Long-Term Liabilities"]} 
                    THEN 'Long-Term Liabilities'
                WHEN {category_search["Net Income"]} 
                    AND t.trandate >= TO_DATE('{fy}','DD/MM/YYYY') 
                    THEN 'Net Income'
                WHEN {category_search["Net Income"]} 
                    AND t.trandate <  TO_DATE('{fy}','DD/MM/YYYY') 
                    THEN 'Retained Earnings'
                WHEN a.accttype = 'Equity'
                    THEN 'Retained Earnings'
            END AS category,
            a.accountsearchdisplayname AS account,
            tal.amount AS amount
        FROM {joined_table}
        WHERE tal.posting = 'T' 
            AND t.trandate <= TO_DATE('{date}','DD/MM/YYYY')
            {subsidiary_search}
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

    return query(prompt)