from API_Clients.NetSuiteClient import query
from Alias import alias

category_search = {
    "Current Assets" : f"a.{alias['account_type']} IN ({alias['bank']},{alias['accounts_receivable']},{alias['other_current_assets']},{alias['unbilled_receivable']})",
    "Fixed Assets" : f"a.{alias['account_type']} = {alias['fixed_assets']}",
    "Other Assets" : f"a.{alias['account_type']} IN ({alias['other_assets']},{alias['deferred_expense']})",
    "Current Liabilities" : f"a.{alias['account_type']} IN ({alias['accounts_payable']},{alias['credit_card']},{alias['other_current_liabilities']},{alias['deferred_revenue']})",
    "Long-Term Liabilities" : f"a.{alias['account_type']} = {alias['long_term_liabilities']}",
    "Net Income" : f"a.{alias['account_type']} IN ({alias['income']},{alias['other_income']},{alias['expense']},{alias['other_expense']},{alias['cost_of_goods_sold']})",
    "Retained Earnings" : f"a.{alias['account_type']} IN ({alias['income']},{alias['other_income']},{alias['expense']},{alias['other_expense']},{alias['cost_of_goods_sold']})"
}

joined_table = f"""
        {alias['transaction_accounting_line']} tal
        INNER JOIN {alias['account']} a
            ON tal.{alias['accounting_line_account']} = a.{alias['account_id']}
        INNER JOIN {alias['transaction']} t
            ON tal.{alias['accounting_line_transaction']} = t.{alias['transaction_id']}
        INNER JOIN {alias['transaction_line']} tl
            ON tal.{alias['accounting_line_transaction']} = tl.{alias['transaction_line_transaction']}
            AND tal.{alias['accounting_line_transactionline']} = tl.{alias['transaction_line_id']}
        INNER JOIN accountingperiod ap
            ON ap.id = t.postingperiod
    """

def querifyVar(start_date:str, end_date:str, subsidiary_id:str):
    start_date = f"TO_DATE('{start_date}','DD/MM/YYYY')"
    end_date = f"TO_DATE('{end_date}','DD/MM/YYYY')"
    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = {subsidiary_id}" if subsidiary_id else ""

    return (start_date, end_date, subsidiary_search)


def getSubsidiary(names:list):
    """
    Returns the internal id for a subsidiary given its name.

    :param name: The name of the chosen subsidiary
    :type name: str
    :returns: The subsidiary's internal id (a number, returned as a string), or
        "" for "Consolidated" (which applies no subsidiary filter)
    :rtype: dict
    """
    subsidiary_IDs = {}
    for name in names:
        if name == "Consolidated":
            subsidiary_IDs[name] = [""]
        else:
            prompt = f"SELECT {alias['subsidiary_id']} FROM {alias['subsidiary']} WHERE {alias['subsidiary_name']} = '{name}'"
            subsidiary_IDs[name] = [query(prompt)[0]["id"]]
    return subsidiary_IDs

#  TODO: alias this

def getCurrencies():
    prompt = """SELECT name, symbol code, displaysymbol sym FROM currency"""
    output = query(prompt)
    currencies = {}
    for i in range(len(output)):
        currencies[output[i]["name"]] = output[i]
    return currencies
        

def getCategories(categories: list, date: str, 
                  subsidiary_id: str = "", startDate = None):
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
    as_of = f"t.{alias['transaction_date']} <= TO_DATE('{date}','DD/MM/YYYY')"
    startDate = f"AND t.{alias['transaction_date']} >= TO_DATE('{startDate}','DD/MM/YYYY')" if startDate else ""

    # subsidiary_id is the bare internal id (or ""), so build the predicate here.
    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = {subsidiary_id}" if subsidiary_id[0] else ""
            

    branches = []
    for cat in categories:
        branches.append(f"WHEN {category_search[cat]} THEN '{cat}'")

    classify = "CASE\n" + "\n                    ".join(branches) + " END"

    balance_sheet_account_types = ",".join([
        alias['bank'], alias['accounts_receivable'], alias['other_current_assets'], alias['unbilled_receivable'],
        alias['fixed_assets'], alias['other_assets'], alias['deferred_expense'],
        alias['accounts_payable'], alias['credit_card'], alias['other_current_liabilities'], alias['deferred_revenue'],
        alias['long_term_liabilities']
    ])

    prompt = f"""
        WITH classified AS
            (SELECT
                {classify} AS category,
                tal.amount AS amount,
                ap.enddate AS period
            FROM {joined_table}
            WHERE
                tal.{alias['accounting_line_posting']} = 'T'
                AND {as_of}
                AND a.{alias['account_type']} IN ({balance_sheet_account_types})
                {subsidiary_search}
                {startDate})
        SELECT
            category,
            CASE
                WHEN category IN ('Current Liabilities', 'Long-Term Liabilities') 
                    THEN -1 * SUM(amount)
                ELSE SUM(amount)
            END AS amount,
            period
        FROM classified
        WHERE category IS NOT NULL
        GROUP BY period, category
        """

    return query(prompt)

# I wanted to include getRet... and getNet... in the previous method but they were slowing down performance, even when called separately due to the size of the COGS category so I left them split

def getRetainedEarnings(date: str, subsidiary_id: str = "", fiscal_year: str = None):

    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = {subsidiary_id}" if subsidiary_id[0] else ""

    prompt = f"""
    SELECT 
        -1 * SUM(tal.{alias['accounting_line_amount']}) AS amount,
        'Retained Earnings' AS category,
        ap.enddate AS period
    FROM {joined_table}
    WHERE tal.{alias['accounting_line_posting']} = 'T'
        AND (({category_search["Net Income"]}
            AND t.{alias['transaction_date']} < TO_DATE('{fiscal_year}','DD/MM/YYYY'))
        OR (a.{alias['account_type']} = {alias['equity']}
            AND t.{alias['transaction_date']} <= TO_DATE('{date}','DD/MM/YYYY')))
        {subsidiary_search}
    GROUP BY ap.enddate
    """
    return query(prompt)

def getNetIncome(date: str, subsidiary_id: str = "", fiscal_year: str = None):

    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = {subsidiary_id}" if subsidiary_id[0] else ""

    prompt = f"""
        SELECT 
            -1 * SUM(tal.{alias['accounting_line_amount']}) AS amount,
            ap.enddate AS period,
            'Net Income' AS category
        FROM {joined_table}
        WHERE tal.{alias['accounting_line_posting']} = 'T'
            AND {category_search["Net Income"]}
            AND t.{alias['transaction_date']} >= TO_DATE('{fiscal_year}','DD/MM/YYYY')
            AND t.{alias['transaction_date']} <= TO_DATE('{date}','DD/MM/YYYY')
            {subsidiary_search}
        GROUP BY ap.enddate
"""

    return query(prompt)

def getSignificantAccounts(date:str, fiscal_year:str, subsidiary_id:str, head:int):

    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = {subsidiary_id}" if subsidiary_id[0] else ""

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
                    AND t.{alias['transaction_date']} >= TO_DATE('{fiscal_year}','DD/MM/YYYY')
                    THEN 'Net Income'
                WHEN {category_search["Net Income"]}
                    AND t.{alias['transaction_date']} <  TO_DATE('{fiscal_year}','DD/MM/YYYY')
                    THEN 'Retained Earnings'
                WHEN a.{alias['account_type']} = {alias['equity']}
                    THEN 'Retained Earnings'
            END AS category,
            a.{alias['account_name']} AS account,
            tal.{alias['accounting_line_amount']} AS amount
        FROM {joined_table}
        WHERE tal.{alias['accounting_line_posting']} = 'T'
            AND t.{alias['transaction_date']} <= TO_DATE('{date}','DD/MM/YYYY')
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


def cashflow1b(start:str, end:str, subsidiary:dict):
    """
    Returns the operational activities for the cash flow statement
    """

    start_date, end_date, subsidiary_search = querifyVar(start, end, subsidiary)

    prompt = f"""
        SELECT
            a.{alias['account_name']},
            -1 * SUM(tal.{alias['accounting_line_amount']}) amount
        FROM {joined_table}
        WHERE  tal.{alias['accounting_line_posting']} = 'T'
            AND t.{alias['transaction_date']} >= {start_date}
            AND t.{alias['transaction_date']} <= {end_date}
            AND a.{alias['account_type']} = {alias['accounts_receivable']}
            {subsidiary_search}
        GROUP BY a.{alias['account_name']}
        """
    return query(prompt)