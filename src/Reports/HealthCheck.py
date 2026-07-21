"""
:author: Christopher Chapple
:credits: Christopher Chapple, Serhii Tymoshenko
:version: 0.26.7.21
:maintainer: Christopher Chapple
:email: christopher@cloudoingood.com
:status: Development

The Future of Finance — Health Check.

A simple financial health check report. Makes several calls to Oracle's SuiteQL API to gather only the relevant data, then stores the data in a python readable format. After sending this information to Anthropic API to get a human readable insights section, all the collected data is sent onwards to download the formatted report.
"""

if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# External imports
from pandas import DataFrame
from concurrent.futures import ThreadPoolExecutor
# Local imports
from API_Clients.ClaudeClient import ask
from Reports.ExcelCreator import write_df
from Reports.PDF_Creator import buildPDF
from Styles import COLORS, percentage, red_print
import QueryHandler as q
from Currency import convert_currency, as_currency


def main(start_date:list, display_currency:str, end_date:list, directory:list, subsidiaries:list, native_currency=None, convert=True, toggle_ai=False, save_data=True):
    """
    Makes SQL Calls to gather information and prepares 
    it for pdf display, then calls Anthropic to make insights.

    :param start_date: The lower bound of the query, often the fiscal year's start or period's start. These are passed in as a list in the format of ['DD', 'MM', 'YYYY'] and is then stored in Strings with the format "DD/MM/YYYY"

    :param end_date: The upper bound of queries, often the period end or current date. Passed in as a list in the format of ['DD', 'MM', 'YYYY'] and is then stored in Strings with the format "DD/MM/YYYY"
    
    :param display_currency: Holds the type of currency as a String in form 'SYM (Ut)' such as 'USD ($)' or 'DNK (kr)'. Used for display and 
    :type display_currency: str

    :param directory: The path to the desired download location for
        the completed pdf. Passed through this method so that it can 
        be passed on to the pdf creator further on but does not serve 
        a particular purpose in this section of the code.
    :type directory: str

    :param subsidiary: The targeted subsidiary of the report
    """
    symbol = display_currency[3:].strip(" ()")          # Character(s) that represent the chosen currency
    end_date:str    = f"{end_date[0]  }/{end_date[1]  }/{end_date[2]  }"
    start_date:str  = f"{start_date[0]}/{start_date[1]}/{start_date[2]}"
    

    # Gets a dictionary of subsidiary display names and their respective internal IDs
    subsidiary_ids = q.getSubsidiary(subsidiaries)


    def split_dict(data:list, index:str, subsidiary:str, template:list = None, columns:list = None):
        """Takes a list of dictionaries and converts it into a singular dictionary consisting of nested dictionaries to allow for better navigation of the data without relying on DataFrames. Data is filtered by subsidiary then sorted by the defined column.

        :param data: A list of dictionaries that contains the data to be filtered and sorted. Can be taken directly from a QueryHandler method without cleaning. Must contain a currency, index, period, and amount column
        :param index: The category that will be used as the index of the nested dictionaries
        :param subsidiary: The display name of the subsidiary that is to be used as a filter
        :param template: An optional predefined index that will autofill with zeros
        :param columns: An optional list of columns which will perserve the values of rows. If left as None only the amount will be returned
        """
        
        data_store = {item:0 for item in template} if template else {}
        for item in data:
            if item[subsidiary.replace(" ", "").lower()] == 'True':
                currency    = item["currency"]
                category    = item[index]
                period      = item["period"]
                amount      = item["amount"]

                amount      = convert_currency(amount, period, currency, display_currency) if convert else amount
                
                if not columns:
                    if category in data_store.keys():
                        data_store[category] += amount
                    else:
                        data_store[category] = amount
                else:
                    if category in data_store.keys():
                        data_store[category]["amount"] += amount
                    else:
                        data_store[category] = {"amount": amount, **{column: item[column] for column in columns}}
        return data_store


    def callQueries():
        """
        Executes four threads to get all SuiteQL information 
        required for the continuing calculations

        :returns: A two item tuple with the position summary 
            df and the significant accounts df in that order 
            in the form of lists of dictionaries
        :rtype: tuple
        """

        kwargs = {"end_date":end_date, "subsidiaries":subsidiary_ids}

        # All queries are executed simultaneously to reduce impact of the overhead time cost of API calls
        with ThreadPoolExecutor(max_workers=4) as ex:
            f_summary   = ex.submit(q.get_categories,
                                    categories=["Current Assets", "Fixed Assets", 
                                     "Other Assets", "Current Liabilities", 
                                     "Long-Term Liabilities"],
                                    **kwargs)
            
            f_netincome = ex.submit(q.get_categories, categories=["Net Income"], 
                                    start_date=start_date, **kwargs)
            
            f_retained  = ex.submit(q.get_categories, categories=["Retained Earnings"], 
                                    start_date=start_date, **kwargs)
            
            f_cats      = ex.submit(q.get_significant_accounts, end_date=end_date, start_date=start_date,            subsidiaries=subsidiary_ids, head=1000)

        # Compiles the results of the queries into their respective lists
        summary =  f_summary.result()    # The position summary without the net or retained income
        summary += f_netincome.result()  # The net income
        summary += f_retained.result()   # The retained income
        accounts = f_cats.result()       # The significant accounts

        return summary, accounts    # Return the two lists as a tuple
    

    def buildSummaryDF():
        """
        Takes a list of dictionaries from the query caller, computes the totals of each category, then converts it to a DataFrame

        :rtype: DataFrame  
        """
        all_categories = ["Current Assets", "Fixed Assets", "Other Assets", 
                          "Total Assets", "Current Liabilities", "Long-Term Liabilities", 
                          "Total Liabilities", "Retained Earnings", "Net Income", "Total Equity"]
        
        df = DataFrame()

        for subsidiary in subsidiaries:
            data_store = split_dict(summary, "category", template=all_categories, subsidiary=subsidiary)

            data_store["Total Assets"]      = (data_store["Current Assets"] + 
                                               data_store["Fixed Assets"] + 
                                               data_store["Other Assets"])
            data_store["Total Liabilities"] = data_store["Current Liabilities"] + data_store["Long-Term Liabilities"]
            data_store["Total Equity"]      = data_store["Net Income"] + data_store["Retained Earnings"]

            df[subsidiary] = data_store
       
        df.insert(0, "category", df.index)
        return df
    

    def buildSignificanceDF(accounts, subsidiaries, threshold=0.2):
        """ Builds a DataFrame containing significant accounts, defined by consisting of <threshold>% of their respective category. Receives the top N accounts from query handler then computes their respective percentage, and formats the amount, truncating any account that does not score above the threshold value.

        :param threshold: The percentage amount (in decimal) of how large the account must be with respect to its category to be inlcuded as a significant account. Defaults to 20% (0.2).

        :rtype: DataFrame
        :returns: Consists of columns "account" (as 'account_name' in alias), "category" (from the position summary categories), "percentage" (as xx.xx%), and "amount" (as $xxx,xxx.xx).
        """

        dfs = {}
        for subsidiary in subsidiaries:
            remove = []
            data_store = split_dict(accounts, "account", subsidiary, index=["category"])

            for item in data_store.keys():
                category_total = position_summary.loc[data_store[item]["category"], subsidiary]
                data_store[item]["percentage"] = data_store[item]["amount"] / category_total
                if abs(data_store[item]["percentage"]) < threshold:
                    remove += [item]
                else:
                    data_store[item]["percentage"] = percentage(data_store[item]["percentage"])
            for item in remove:
                del data_store[item]
            dfs[subsidiary] = DataFrame.from_dict(data=data_store, orient="index")
            dfs[subsidiary].insert(0, "account", dfs[subsidiary].index)
            dfs[subsidiary] = dfs[subsidiary].iloc[:,[0,2,3,1]]

        
        return dfs

    def getClaudeQuote():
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
        quote = str(ask(prompt, system=system, max_tokens=1000))
        return quote

    # Gather DataFrames from SuiteQL and format them to match desired output
    summary, accounts = callQueries()
    position_summary = buildSummaryDF()
    significant_accounts = buildSignificanceDF(accounts, subsidiary_ids, 0.20)

    health_check = {}
    for subsidiary in subsidiaries:
        current_assets       = float(position_summary.loc["Current Assets",     subsidiary])
        current_liabilities  = float(position_summary.loc["Current Liabilities",subsidiary])

        ratio = f"{current_assets / current_liabilities:.2f}" if current_liabilities != 0 else as_currency(current_assets, symbol) + " : 0"
        
        position_summary[subsidiary] = position_summary[subsidiary].map(as_currency, currency=symbol)
        health_check[subsidiary] = [subsidiary,
                                    [f"Current Ratio: {ratio}",[
                                        f"<i>Current Ratio = Current Assets ÷ Current Liabilities = {as_currency(current_assets, symbol)} ÷ {as_currency(current_liabilities, symbol)}</i>",
                                        significant_accounts[subsidiary]]]]
    
    story = [
        f'<font color="{COLORS["fgc"]}">Financial Report: {", ".join(subsidiaries)}</font>',
        [
            f"As of {end_date} | Currency: {display_currency}",
            [
                "Section 1: Position Summary",
                [[[
                    position_summary,
                    "<i>Currencies are converted using the European Central Bank's conversions</i>"
                ]]],
                "Section 2: Health Check (Per Subsidiary)", *[health_check[subsidiary] for subsidiary in health_check]
            ]
        ]
    ]
    
    with ThreadPoolExecutor(max_workers=4) as ex:
        if toggle_ai:
            claude = ex.submit(getClaudeQuote)
        if save_data:
            categories = ex.submit(q.get_categories, categories=["Current Assets", "Fixed Assets", 
                                     "Other Assets", "Current Liabilities", 
                                     "Long-Term Liabilities"], end_date=end_date,
                                    subsidiaries=subsidiary_ids, group=False,)
            income = ex.submit(q.get_categories, categories=["Net Income"], end_date=end_date,
                                start_date=start_date, subsidiaries=subsidiary_ids, group=False,)
            earnings = ex.submit(q.get_categories, categories=["Retained Earnings"], 
                                 end_date=end_date, start_date=start_date, subsidiaries=subsidiary_ids, group=False,)

    if toggle_ai:
        story[1][1] += ["Insights", [[[claude.result()]]]]
    if save_data:
        df = DataFrame(data=categories.result() + income.result() + earnings.result())
        write_df([df], ["category", "accountsearchdisplayname"], sheets=["Position Summary"], 
                 path= directory + "/HealthCheck.xlsx")

    buildPDF(story, path=f"{directory}HealthCheck.pdf")

if __name__ == "__main__":

    test_date = "30-6-2026"
    start_date = "01-01-2026"
    end_date = test_date.split("-")
    start_date = start_date.split("-")

    

    main(end_date=             [end_date[0], end_date[1], end_date[2]], 
         display_currency=  "GBP ($)" ,
         start_date=       [start_date[0], start_date[1], start_date[2]], 
         directory=         "/Users/chris/Documents/Documents/Future_of_Finance/", 
         subsidiaries=      ["Consolidated", "Subsidiary 1"],
         native_currency=   "GBP",
         toggle_ai=         False,
         save_data=         True)