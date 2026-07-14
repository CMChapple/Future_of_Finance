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

# TODO make alias for AP
def joinTable(tables:list):
    """
    Creates a table using inner joins to further remove risk of minor errors. Takes a list of string table names and creates a FROM/JOIN statement. transaction accounting line is always given as it is required for most other joins. Takes (as either name or code)
    - account (a)
    - transaction (t)
    - transaction line (tl)
    - accounting period (ap) (NOTE: transaction is a dependency for accounting period)"""

    joined = f"        FROM {alias['transaction_accounting_line']} tal"
    if "account" in tables or "a" in tables:
        joined += f"""        
        INNER JOIN {alias['account']} AS a
            ON tal.{alias['accounting_line_account']} = a.{alias['account_id']}"""
        
    if "transaction" in tables or "t" in tables:
        joined += f"""        
        INNER JOIN {alias['transaction']} AS t
            ON tal.{alias['accounting_line_transaction']} = t.{alias['transaction_id']}"""
        
    if "transaction line" in tables or "tl" in tables:
        joined += f"""        
        INNER JOIN {alias['transaction_line']} AS tl
            ON tal.{alias['accounting_line_transaction']} = tl.{alias['transaction_line_transaction']}
            AND tal.{alias['accounting_line_transactionline']} = tl.{alias['transaction_line_id']}"""
        
    if "accounting period" in tables or "ap" in tables:
        joined += f"""        
        INNER JOIN accountingperiod AS ap
            ON ap.id = t.postingperiod"""
    return joined

def querifyVar(start_date:str=None, end_date:str=None, subsidiary_id:str=None):
    """Takes in variables and returns SQL processable strings"""

    start_date = f"TO_DATE('{start_date}','DD/MM/YYYY')" if start_date else None
    end_date = f"TO_DATE('{end_date}','DD/MM/YYYY')" if end_date else None
    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = '{subsidiary_id[0]}'" if subsidiary_id and subsidiary_id[0] != "" else ""

    return (start_date, end_date, subsidiary_search)

def search_builder(start_date:str=None, end_date:str=None, subsidiary_id:str=None):

    end_date = f"AND {alias["transaction_date"]} <= TO_DATE('{end_date}','DD/MM/YYYY')" if end_date else ""
    start_date = f"AND {alias["transaction_date"]} >= TO_DATE('{start_date}','DD/MM/YYYY')" if start_date else ""
    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = '{subsidiary_id}'" if subsidiary_id and subsidiary_id != "" else ""

    search = f"""tal.{alias["accounting_line_posting"]} = 'T'
        {end_date}
        {start_date}
        {subsidiary_search}
        """
    return search

# def subsidiary_grouping(subsidiaries):
#     grouping = "CASE "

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
            subsidiary_IDs[name] = ""
        else:
            prompt = f"""SELECT {alias['subsidiary_id']} 
    FROM {alias['subsidiary']} 
    WHERE {alias['subsidiary_name']} = '{name}'"""
            subsidiary_IDs[name] = query(prompt)[0]["id"]
    return subsidiary_IDs
        
def getCategories(categories: list, 
                  end_date: str, start_date = None, 
                  subsidiary_id: str = "",
                  group_by="period, category"):
    """
    Computes the as-of-date total for each requested balance-sheet category in
    a single query.

    A CASE assigns every transaction line to one category (or NULL), then the
    outer query aggregates per category as-of `date`. Liability categories are
    negated so their credit balances read as positive. Net Income and Retained
    Earnings are date-window-specific and come from their own functions.

    :param categories: The category names to compute (keys of category_search)
    :param end_date: The "as of" date in a str with "DD/MM/YYYY" format
    :param start_date: The start of the search, often the start of the fiscal year, in a str with "DD/MM/YYYY" format
    :param subsidiary_id: A subsidiary internal id, or "" for consolidated
    :returns:
    :rtype: list
    """

    start_date, end_date, subsidiary_search = querifyVar(start_date, end_date, subsidiary_id) 

    as_of = f"t.{alias['transaction_date']} <= {end_date}"
    start_date_text = f"AND t.{alias['transaction_date']} >= {start_date})" if start_date else ""

    
    if not group_by:
        select = f""", tranid, trandate, accountsearchdisplayname""" if not group_by else ""
        order_by = "ORDER BY category, accountsearchdisplayname, trandate"
        group = ""
        group_by = ""
        amount = "amount"
    else:
        select = ""
        group = "GROUP BY"
        amount = "SUM(amount)"
        order_by = ""

    net_income = False
    if "Net Income" in categories:
        categories.remove("Net Income")
        net_income = True

    ret_income = False
    if "Retained Earnings" in categories:
        categories.remove("Retained Earnings")
        ret_income = True

    branches = []
    for cat in categories:
        branches.append(f"WHEN {category_search[cat]} THEN '{cat}'")

    classify = "CASE\n" + "\n                    ".join(branches) + " END"

    output = []

    if len(categories): # Runs if there is an item in categories (same as != 0)
        prompt = f"""
            WITH classified AS
                (SELECT
                    {classify} AS category,
                    tal.amount AS amount,
                    ap.enddate AS period{select}
                {joinTable(['a', 't', 'tl', 'ap'])}
                WHERE
                    tal.{alias['accounting_line_posting']} = 'T'
                    AND {as_of}
                    {subsidiary_search}
                    {start_date_text})
            SELECT
                category,
                CASE
                    WHEN category IN ('Current Liabilities', 'Long-Term Liabilities') 
                        THEN -1 * {amount}
                    ELSE {amount}
                END AS amount,
                period{select}
            FROM classified
            WHERE category IS NOT NULL
            {group} {group_by}
            {order_by}
            """
        output += query(prompt)

    """ Net Income and Retained Earnings are more efficient as an independent query call.
    COGS is too big of a category and pulling it without special querying cases the program to slow down 7 fold.
    It is recommended to make these two their own calls within a thread for max efficiency """

    ####################### RETAINED EARNINGS #######################
    if ret_income:
        order_by = order_by.replace("category,", "").replace("category", "")
        prompt = f"""
        SELECT 
            -1 * {amount} AS amount,
            'Retained Earnings' AS category,
            ap.enddate AS period{select}
        {joinTable(['a', 't', 'tl', 'ap'])}
        WHERE tal.{alias['accounting_line_posting']} = 'T'
            AND ({category_search["Net Income"]}
                AND t.{alias['transaction_date']} < {start_date})
            OR (a.{alias['account_type']} = {alias['equity']}
                AND t.{alias['transaction_date']} <= {end_date})
            {subsidiary_search}
        {group} {group_by}
        {order_by}
        """
        output += query(prompt)
    
    ####################### NET INCOME #######################
    if net_income:
        order_by = order_by.replace("category,", "").replace("category", "")
        prompt = f"""
        SELECT 
            -1 * {amount} AS amount,
            ap.enddate AS period,
            'Net Income' AS category{select}
        {joinTable(['a', 't', 'tl', 'ap'])}
        WHERE tal.{alias['accounting_line_posting']} = 'T'
            AND {category_search["Net Income"]}
            AND t.{alias['transaction_date']} >= {start_date}
            AND t.{alias['transaction_date']} <= {end_date}
            {subsidiary_search}
        {group} {group_by}
        {order_by}"""
        output += query(prompt)
    return output


def getSignificantAccounts(date:str, fiscal_year:str, subsidiary_id:str, head:int):

    subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} = {subsidiary_id}" if subsidiary_id else ""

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
        {joinTable(['a', 't', 'tl'])}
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

def operatingActivities(start:str, end:str, subsidiary:str, group_by='period'):
    """
    Returns the operational activities for the cash flow statement
    """

    search = search_builder(start, end, subsidiary)

    # if subsidiary:
    #     subsidiary_search = f"AND tl.{alias['transaction_line_subsidiary']} IN ("
    #     subsidiary_search += ", ".join(subsidiary) + ")"

    group = "GROUP BY account"

    if group_by:
        group = group + ", " + group_by
        amount = "SUM(amount)"
    else:
        amount = "amount"

    prompt = f"""
        WITH query AS (
            SELECT
                CASE 
                    WHEN a.{alias["account_number"]} IN ({alias["id_accounts_receivable"]})
                        THEN 'Accounts Receivable'
                    WHEN a.{alias["account_number"]} IN ({alias["id_pledges_receivable"]})
                        THEN 'Pledges Receivable' 
                    WHEN a.{alias["account_number"]} IN ({alias["id_grants_receivable"]})
                        THEN 'Grants Receivable'
                    WHEN a.{alias["account_number"]} IN ({alias["id_inventory"]})
                        THEN 'Inventory Asset'
                    WHEN a.{alias["account_number"]} IN ({alias["id_prepaid_expense"]})
                        THEN 'Prepaid Expenses'
                    WHEN a.{alias["account_number"]} IN ({alias["id_tax_sales"]})
                        THEN 'Tax on Sales'
                    WHEN a.{alias["account_number"]} IN ({alias["id_tax_purchase"]})
                        THEN 'Tax on Purchases'
                    WHEN a.{alias["account_number"]} IN ({alias["id_accounts_payable"]})
                        THEN 'Accounts Payable'
                END AS account,
                CASE
                    WHEN a.{alias["account_number"]} IN ({alias["id_accounts_payable"]})
                        THEN -1 * tal.{alias["accounting_line_amount"]}
                    ELSE -1 * tal.{alias["accounting_line_amount"]} 
                END AS amount,
                ap.{alias['period_enddate']} AS period
            {joinTable(['a', 't', 'tl', 'ap'])}
            WHERE {search})
        SELECT 
            {amount} AS amount,
            account,
            period
        FROM query
        WHERE account IS NOT NULL
        {group}
        """
    return query(prompt)

def investingActivities(start_date, end_date, subsidiary_id):

    search = search_builder(start_date, end_date, subsidiary_id)

    prompt = f"""        SELECT 
            a.{alias['account_desc']} AS 'account',
            -1 * SUM(tal.{alias['accounting_line_amount']}) AS amount,
            ap.{alias['period_enddate']} AS period,
            a.{alias['account_type']} AS type
        {joinTable(['a', 't', 'tl', 'ap'])}
        WHERE ({category_search["Fixed Assets"]} OR {category_search['Other Assets']})
            AND {search}
        GROUP BY ap.{alias["period_enddate"]}, a.{alias['account_desc']}, a.{alias['account_type']}"""
    return query(prompt=prompt)

def financialActivities(start_date, end_date, subsidiary_id):

    search = search_builder(start_date, end_date, subsidiary_id)

    prompt = f"""
        WITH query AS (
            SELECT
                CASE
                    WHEN a.accttype in ('LongTermLiab') 
                        THEN 'Long-Term Liabilities'
                    WHEN a.sspecacct in ('OpeningBalEquity') 
                        THEN 'Opening Balance / Equity'
                    WHEN a.accttype in ('Equity')
                        AND COALESCE(a.sspecacct, '') NOT IN ('OpeningBalEquity', 'RetEarnings')
                        THEN 'Other Equity'
                END AS account,
                tal.amount as amount,
                ap.enddate as period
            {joinTable(['a', 't', 'tl', 'ap'])}
            WHERE {search})
        SELECT
            account,
            SUM(amount) amount,
            period
        FROM query
        WHERE account IS NOT NULL
        GROUP BY account, period
        ORDER BY account, period DESC
        """
    return query(prompt)

def get_cash(start_date, end_date, subsidiary_id):

    search = search_builder(end_date=end_date, subsidiary_id=subsidiary_id)
    start_date, end_date, subsidiary_id = querifyVar(start_date, end_date, subsidiary_id)

    prompt=f"""        SELECT
            SUM(CASE WHEN ap.enddate <  {start_date}
                    THEN tal.amount ELSE 0 END) 
                    AS opening_cash,
            SUM(CASE WHEN ap.enddate <= {end_date}
                    THEN tal.amount ELSE 0 END)
                    AS closing_cash,
            SUM(CASE WHEN ap.enddate >= TO_DATE('1/1/2026','DD/MM/YYYY')
                    AND ap.enddate <= TO_DATE('30/6/2026','DD/MM/YYYY')
                    THEN tal.amount ELSE 0 END)                       AS net_change
        {joinTable(['a', 't', 'tl', 'ap'])}
        WHERE {search}
        AND a.accttype = 'Bank'
    """
    return query(prompt)

if __name__ == "__main__":
    print("OUT:", get_cash("01/01/2026", "30/06/2026", ""))