"""
:author: Christopher Chapple
:credits: Christopher Chapple
:version: 0.26.7.21
:maintainer: Christopher Chapple
:email: christopher@cloudoingood.com
:status: Development

The Future of Finance — Query Handler.

This file serves to organize the SuiteQL prompting and calls. It
contains several useful functions to help generalize queries to
reduce potential errors and also serves to decenteralize queries to
allow for different reports to reuse the same code without making a
mess of importing reports into reports.
"""


from API_Clients.NetSuiteClient import query
from Alias import alias
from Styles import red_print

currency = f"c.{alias['cur-symbol']} || ' (' || c.{alias['cur-icon']} || ')' AS currency"

category_search = {
    "Current Assets" : f"a.{alias['acc-type']} IN ({alias['bank']},{alias['accounts_receivable']},{alias['other_current_assets']},{alias['unbilled_receivable']})",

    "Fixed Assets" : f"a.{alias['acc-type']} = {alias['fixed_assets']}",

    "Other Assets" : f"a.{alias['acc-type']} IN ({alias['other_assets']},{alias['deferred_expense']})",

    "Current Liabilities" : f"a.{alias['acc-type']} IN ({alias['accounts_payable']},{alias['credit_card']},{alias['other_current_liabilities']},{alias['deferred_revenue']})",

    "Long-Term Liabilities" : f"a.{alias['acc-type']} = {alias['long_term_liabilities']}",

    "Net Income" : f"a.{alias['acc-type']} IN ({alias['income']},{alias['other_income']},{alias['expense']},{alias['other_expense']},{alias['cost_of_goods_sold']})",

    "Retained Earnings" : f"a.{alias['acc-type']} IN ({alias['income']},{alias['other_income']},{alias['expense']},{alias['other_expense']},{alias['cost_of_goods_sold']})"
}

def join_table(tables:list):
    """
    ## Join Table
    Creates a table using inner joins to further remove risk of minor errors. Takes a list of string table names and creates a FROM/JOIN statement but does not include FROM keyword. Transaction Accounting Line is always given as it is required for most other joins. Takes (as either name or code)
    ### Tables
    - transaction accounting line (tal)<br>Included by default, required for non ap joins
    - account (a)<br>Required for identifying entities
    - transaction (t)<br>Required for dates and accounting period searches
    - transaction line (tl)<br>Required for subsidiary searches
    - accounting period (ap)<br>Required for period dates used for currency conversions. Uses transactions as a dependency
    - currency (c) <br>Required for currency conversions, uses transactions as a dependency
    ### Proper Call
    FROM {join_table(['a', 't', 'tl', 'ap', 'c'])}

    :rtype: String
    :returns: A SQL statement fragment used as FROM {join_table(['tables'])}"""

    joined = f"{alias['trans-accounting_line']} tal"
    if "account" in tables or "a" in tables:
        joined += f"""        
        INNER JOIN {alias['acc-table']} AS a
            ON tal.{alias['tal-account']} = a.{alias['acc-id']}"""
        
    if "transaction" in tables or "t" in tables:
        joined += f"""        
        INNER JOIN {alias['trans-table']} AS t
            ON tal.{alias['tal-transaction']} = t.{alias['trans-id']}"""
        
    if "transaction line" in tables or "tl" in tables:
        joined += f"""        
        INNER JOIN {alias['trans_line-table']} AS tl
            ON tal.{alias['tal-transaction']} = tl.{alias['trans_line-transaction']}
            AND tal.{alias['tal-trans-line']} = tl.{alias['trans_line-id']}"""
        
    if "accounting period" in tables or "ap" in tables:
        joined += f"""        
        INNER JOIN {alias['accounting_period_table']} AS ap
            ON ap.{alias['acp-id']} = t.{alias['trans-period']}"""
        
    if "currency" in tables or 'c' in tables:
        joined += f"""
        INNER JOIN {alias['currency-table']} AS c
            on t.{alias['trans-currency']} = c.{alias['cur-id']}
        """
    return joined

def querifyVar(start_date:str=None, end_date:str=None):
    """DEPRECIATED USE SEARCH BUILDER INSTEAD Takes in variables and returns SQL processable strings. Still used in one method, fix then remove this"""

    start_date = f"TO_DATE('{start_date}','DD/MM/YYYY')" if start_date else None
    end_date = f"TO_DATE('{end_date}','DD/MM/YYYY')" if end_date else None

    return (start_date, end_date)

def search_builder(start_date:str=None, end_date:str=None, subsidiary_ids:str=None):
    """
    Builds the general search form.
    
    :param dates: Takes `start_date` and `end_date` as strings in the form of "DD/MM/YYYY". Omitted by default or set to None
    :param subsidiary_ids: Can take a string of subsidiaries in the form "s_id, s_id, s_id" but can not handle consolidated. TODO add consolidated support. Omitted by default or set to None

    :returns: A string search in the form of <br>tal.posting = 'T'<br>AND trandate >= TO_DATE('{start_date}','DD/MM/YYYY')<br>AND trandate <= TO_DATE('{start_date}','DD/MM/YYYY')<br>AND tl.subsidiary IN ('{subsidiary_ids}')<br>returning empty lines when no parameter is specified
    """
    end_date = f"AND {alias["trans-date"]} <= TO_DATE('{end_date}','DD/MM/YYYY')" if end_date else ""
    start_date = f"AND {alias["trans-date"]} >= TO_DATE('{start_date}','DD/MM/YYYY')" if start_date else ""
    subsidiary_search = f"AND tl.{alias['trans_line-subsidiary']} IN ('{subsidiary_ids}')" if subsidiary_ids and subsidiary_ids != "" else ""

    search = f"""tal.{alias["tal-posting"]} = 'T'
        {end_date}
        {start_date}
        {subsidiary_search}
        """
    return search

def subsidiary_grouping(subsidiaries):
    grouping = []
    subs = []
    for subsidiary in subsidiaries:
        subsidiary_id = subsidiaries[subsidiary]
        subsidiary = subsidiary.replace(" ", "").lower()
        if subsidiary == 'consolidated':
            grouping += ["'True' AS consolidated"]
            subs += ['consolidated']
        else:
            grouping +=[f"\n                 CASE WHEN tl.{alias["trans_line-subsidiary"]} = {subsidiary_id} THEN 'True' ELSE 'False' END AS {subsidiary}"]
            subs += {subsidiary}
    return ", ".join(grouping), ", ".join(subs)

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
                  subsidiaries: dict = "",
                  group=True):
    """
    Computes the as-of-date total for each requested balance-sheet category in
    a single query.

    Query for retrieving amount, category, period, and currency of transactions from a given set of predefined categories based on acc-type. Currently defined categories are as follows, `Current Assets`, `Fixed Assets`, `Other Assets`, `Current Liabilities`, `Long-Term Liabilities` as well as `Net Income` and `Retained Earnings`. Please note that the last two are seperated as they have similar mechanics of the previous categories but lack similarity in data causing the inclusion to tear the data search window open causing massive loss of efficiency. It is recommended to call them seperately unless a fix is put in place.

    :param categories: The category names to retrieve data for, `Current Assets`, `Fixed Assets`, `Other Assets`, `Current Liabilities`, `Long-Term Liabilities` as well as `Net Income` and `Retained Earnings`.
    :param end_date: The "as of" date in a str with "DD/MM/YYYY" format
    :param start_date: The start of the search, often the start of the fiscal year, in a str with "DD/MM/YYYY" format
    :param subsidiaries: A dictionary containing the names and internal ids for requested subsidiaries in form `{name:str : internal_id:str}`. Each subsidiary is to be stored as a True/False string in its own column to allow for consolidated.
    :param group: A toggle for if the query is to be grouped or if it should return individual transactions. Please note that toggling off leads to massive decrease in performance so this should only be touched if the inention is to see line level transaction details such as for the XLSX data store mechanic.
    :returns: A list of dictionaries. Each dictionary is a single row of data containing a string name of the data being pulled as well as the data itself. The data retrieved is `category` with user requested categories, `amount` with the monetary activity, `period` with the closing date of the transactions period, `currency` with the currency of the transaction, and a 'True'/'False' for each subsidiary with the naming convention of `Subisidary 1` -> `subsidiary1`
    :rtype: list[dict{str:str}]
    """

    search = search_builder(start_date, end_date)
    select_subsidiaries, select_names = subsidiary_grouping(subsidiaries)


    if group:
        group_by    = "GROUP BY category, period, currency, " + select_names
        amount      = "SUM(amount)"
        select      = ""
        order_by    = ""
    else:
        select      = f", {alias["trans-name"]}, {alias["trans-date"]}, {alias["acc-name"]}"
        group_by    = ""
        amount      = "amount"
        order_by    = f"ORDER BY category, {alias["acc-name"]}, {alias["trans-date"]}"

    net_income, ret_income = False, False

    if "Net Income" in categories:
        categories.remove("Net Income")
        net_income = True
    if "Retained Earnings" in categories:
        categories.remove("Retained Earnings")
        ret_income = True

    branches = []
    for cat in categories:
        branches.append(f"WHEN {category_search[cat]} THEN '{cat}'")

    classify = "CASE\n" + "\n                    ".join(branches) + " END"

    output = []

    if len(categories): # Runs if there is an item in categories (len!=0)
        prompt = f"""
            WITH classified AS
                (SELECT
                    {classify} AS category,
                    tal.{alias["tal-amount"]} AS amount,
                    ap.enddate AS period, {select_subsidiaries} {select},
                    {currency},
                FROM {join_table(['a', 't', 'tl', 'ap', 'c'])}
                WHERE {search})
            SELECT
                category,
                CASE
                    WHEN category IN ('Current Liabilities', 'Long-Term Liabilities') 
                        THEN -1 * {amount}
                    ELSE {amount}
                END AS amount,
                currency,
                period, {select_names}{select}
            FROM classified
            WHERE category IS NOT NULL
            {group_by}
            {order_by}
            """
        output += query(prompt)

    ####################### RETAINED EARNINGS #######################
    if ret_income:
        search = search_builder()
        fy_date, as_of = querifyVar(start_date, end_date)
        order_by = order_by.replace("category,", "")
        prompt = f"""WITH query AS (
            SELECT 
                'Retained Earnings' AS category,
                tal.{alias["tal-amount"]} AS amount,
                {currency},
                ap.enddate AS period, 
                {select_subsidiaries}{select}
            FROM {join_table(['a', 't', 'tl', 'ap', 'c'])}
            WHERE {search} 
                AND (({category_search['Retained Earnings']} 
                    AND t.trandate < {fy_date})
                OR (a.accttype = 'Equity'
                    AND t.trandate <= {as_of})))
        SELECT -1 * {amount} AS amount, category, period, currency, {select_names}{select}
        FROM query
        {group_by}
        {order_by}
        """
        print(prompt)
        output += query(prompt)
    
    ####################### NET INCOME #######################
    if net_income:
        order_by = order_by.replace("category,", "")
        prompt = f"""
        WITH query AS (
            SELECT 
                -1 * tal.{alias["tal-amount"]} AS amount,
                ap.{alias['ap_end']} AS period,
                'Net Income' AS category,
                {currency},
                {select_subsidiaries}
                {select}
            FROM {join_table(['a', 't', 'tl', 'ap', 'c'])}
            WHERE {search} 
                AND {category_search["Net Income"]})
        SELECT
            {amount} AS amount, 
            period, 
            category, 
            currency,
            {select_names} {select}
        FROM query
        {group_by}, currency
        {order_by}"""
        output += query(prompt)
    return output

def getSignificantAccounts(start_date:str, end_date:str, subsidiaries:str, head:int):

    search = search_builder(end_date=end_date)
    select_inner, select_outer = subsidiary_grouping(subsidiaries)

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
                    AND t.{alias['trans-date']} >= TO_DATE('{start_date}','DD/MM/YYYY')
                    THEN 'Net Income'
                WHEN {category_search["Net Income"]}
                    AND t.{alias['trans-date']} <  TO_DATE('{start_date}','DD/MM/YYYY')
                    THEN 'Retained Earnings'
                WHEN a.{alias['acc-type']} = {alias['equity']}
                    THEN 'Retained Earnings'
            END AS category,
            a.{alias['acc-name']} AS account,
            tal.{alias['tal-amount']} AS amount,
            {select_inner},
            c.{alias['cur-symbol']} || ' (' || c.{alias['cur-icon']} || ')'
                        AS currency,
            ap.{alias['ap_end']} as period
        FROM {join_table(['a', 't', 'tl', 'c', 'ap'])}
        WHERE {search}
    ),
    aggregated AS (
        SELECT category, account, 
            ABS(SUM(amount)) AS amount, currency, period,
            {select_outer}
        FROM classified
        WHERE category IS NOT NULL
        GROUP BY category, account, {select_outer}, currency, period
    )
    SELECT account, category, amount, {select_outer}, currency, period
    FROM aggregated
    WHERE ABS(amount) > 0
    ORDER BY category, amount DESC
    """
    return query(prompt)

def get_activities(start_date:str, end_date:str, subsidiaries:str, group=True):
    """
    Returns the operational activities for the cash flow statement
    """

    search = search_builder(start_date=start_date, end_date=end_date)
    # Inner select defines the name, outer gets it from the query
    select_inner, select_outer = subsidiary_grouping(subsidiaries)

    if group:
        group_by    = f"GROUP BY category, period, currency, {select_outer}"
        amount      = "SUM(amount)"
        select      = ""
        order_by    = ""
    else:
        group_by    = ""
        amount      = "amount"
        select      = f", {alias["trans-name"]}, {alias["trans-date"]}, {alias["acc-name"]}"
        order_by    = f"ORDER BY category, {alias["acc-name"]}, {alias["trans-date"]}"

    # TODO This could probably be folded into getCategory if we put these cases into category search
    account = f"""                    WHEN a.{alias["acc-number"]} IN ({alias["id_accounts_receivable"]})
                        THEN 'Accounts Receivable'
                    WHEN a.{alias["acc-number"]} IN ({alias["id_pledges_receivable"]})
                        THEN 'Pledges Receivable' 
                    WHEN a.{alias["acc-number"]} IN ({alias["id_grants_receivable"]})
                        THEN 'Grants Receivable'
                    WHEN a.{alias["acc-number"]} IN ({alias["id_inventory"]})
                        THEN 'Inventory Asset'
                    WHEN a.{alias["acc-number"]} IN ({alias["id_prepaid_expense"]})
                        THEN 'Prepaid Expenses'
                    WHEN a.{alias["acc-number"]} IN ({alias["id_tax_sales"]})
                        THEN 'Tax on Sales'
                    WHEN a.{alias["acc-number"]} IN ({alias["id_tax_purchase"]})
                        THEN 'Tax on Purchases'
                    WHEN a.{alias["acc-number"]} IN ({alias["id_accounts_payable"]})
                        THEN 'Accounts Payable'
                    WHEN {category_search["Fixed Assets"]}
                        THEN 'Fixed Assets'
                    WHEN {category_search['Other Assets']}
                        THEN 'Other Assets'
                    WHEN a.{alias['acc-type']} in ({alias["long_term_liabilities"]})
                        THEN 'Long-Term Liabilities'
                    WHEN a.{alias['acc-special']} in ({alias['opening_balance']}) 
                        THEN 'Opening Balance / Equity'
                    WHEN a.accttype in ({alias['equity']})
                        AND COALESCE(a.{alias['acc-special']}, '') NOT IN 
                        ({alias['opening_balance']}, {alias['retained_earnings']})
                        THEN 'Other Equity'"""

    prompt = f"""
        WITH query AS (
            SELECT
                CASE {account}
                END AS category,
                CASE
                    WHEN a.{alias["acc-number"]} IN ({alias["id_accounts_payable"]})
                        THEN -1 * tal.{alias["tal-amount"]}
                    ELSE -1 * tal.{alias["tal-amount"]} 
                    END AS amount,
                ap.{alias['ap_end']} AS period,
                {currency},
                {select_inner}{select}
            FROM {join_table(['a', 't', 'tl', 'ap', 'c'])}
            WHERE {search})
        SELECT 
            {amount} AS amount,
            category,
            period, 
            currency,
            {select_outer}{select}
        FROM query
        WHERE category IS NOT NULL
        {group_by}
        {order_by}
        """
    return query(prompt)

def get_cash(start_date, end_date, subsidiaries, group=True):

    search = search_builder(end_date=end_date)
    start_date, end_date = querifyVar(start_date, end_date)
    select_inner, select_outer = subsidiary_grouping(subsidiaries)
    if group:
        group_by    = f"GROUP BY category, currency, {select_outer}"
        amount      = "SUM(amount) AS amount"
        select      = ""
        order_by    = ""
    else:
        group_by    = ""
        amount      = "amount"
        select      = f", {alias["trans-name"]}, {alias["trans-date"]}, {alias["acc-name"]}"
        order_by    = f"ORDER BY category, {alias["acc-name"]}, {alias["trans-date"]}"

    prompt=f"""
            WITH query AS (
                SELECT
                    CASE 
                        WHEN t.{alias['trans-date']} <  {start_date}
                        THEN 'opening_cash'
                        WHEN t.{alias['trans-date']} <= {end_date}
                        THEN 'net_change'
                    END AS category,
                    {currency},
                    tal.{alias["tal-amount"]} AS amount,
                    {select_inner}{select}
                FROM {join_table(['a', 't', 'tl', 'ap', 'c'])}
                WHERE {search}
                    AND a.{alias['acc-type']} IN ({alias['bank']}))
            SELECT
                {amount},
                currency,
                category,
                {select},
                {select_outer}
            FROM query
            {group_by}
            {order_by}"""
    return query(prompt)

if __name__ == "__main__":
    start_date = "01/01/2026"
    end_date = "31/07/2026"
    subsidiaries = {"Consolidated": "", "Subsidiary 1": "4", "Subsidiary 2": "5"}
    group = False
    kwargs = {"start_date": start_date, "end_date": end_date, "subsidiaries": subsidiaries, "group": group}
    # print(get_cash(**kwargs))

    