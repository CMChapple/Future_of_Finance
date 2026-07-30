"""
:author: Christopher Chapple
:credits: Christopher Chapple
:version: 0.26.7.23
:maintainer: Christopher Chapple
:email: christopher@cloudoingood.com
:status: Development

The Future of Finance — Budget Vs Actual.

This program creates a budget vs actual report by requesting data to be pulled from netsuite, compiling the numbers and caluclating differences, and then requesting the data to be printed to a pdf.
"""

if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from QueryHandler           import get_actual, get_budget, getSubsidiary
from Formatting             import red_print, split_dict, COLORS, text_colors, percentage
from Reports.PDF_Creator    import buildPDF as build_pdf
from Reports.PDF_Creator    import view_story
from Reports.ExcelCreator   import write_df as build_xl
from Currency               import convert_currency, as_currency

from pandas                 import DataFrame, NA, to_numeric, set_option

def budget_details(start_date:str, end_date:str, subsidiaries:list, toggle_convert:bool, currency:str):
    """
    Calls the bva query and transforms data from a list of dictionaries into a dictionary of dictionaries, then after calculations are done, the dictionary of dictionaries is then turned into a Pandas DataFrame object.
    """

    budget_raw = get_budget(start_date, end_date, subsidiaries)
    actual_raw = get_actual(start_date, end_date, subsidiaries)
    details = {}
    summaries = {}
    for subsidiary in subsidiaries:
        data = {}
        for item in budget_raw:
            # 
            category    = item['category']
            nat_curr    = item['currency']
            parent      = item['parent']
            budget      = item['amount']
            name        = item['name']
            period      = item['period']

            # Converts budget if desired
            budget      = (budget if (not toggle_convert) else convert_currency(budget, period, nat_curr, currency))

            # Creates a dictionary entry from the closest possible path. 
            # If one exists then instead add the amount to the existing amount
            if item[subsidiary.lower().replace(" ",'')] == "True":
                if category         in data:
                    if parent       in data[category]:
                        if name     in data[category][parent]:
                            data[category][parent][name]['budget'] += budget
                        else:
                            data[category][parent][name] = {'actual': 0, 'budget': budget}
                    else:
                        data[category][parent]   = {name:{'actual': 0, 'budget': budget}}
                else: 
                    data[category]       = {parent:{name:{'actual': 0, 'budget': budget}}}
                        
        
        # Repeats above process for the Actual data
        for item in actual_raw:
            category    = item['category']
            nat_curr    = item['currency']
            parent      = item['parent']
            actual      = item['amount']
            name        = item['name']
            period      = item['period']

            # Converts budget if desired
            actual      = (actual if (not toggle_convert) else convert_currency(actual, period, nat_curr, currency))

            # Creates a dictionary entry from the closest possible path. 
            # If one exists then instead add the amount to the existing amount
            if category         in data:
                if parent       in data[category]:
                    if name     in data[category][parent]:
                        data[category][parent][name]['actual'] += actual
                    else:
                        data[category][parent][name] = {'actual': actual, 'budget': 0}
                else:
                    data[category][parent]    = {name:{'actual': actual, 'budget': 0}}
            else: 
                data[category]       = {parent:{name:{'actual': actual, 'budget': 0}}}


        category_total  = [0,0]
        parent_total    = [0,0]
        income_total    = [0,0]
        expense_total   = [0,0]
        grand_total     = [0,0]

        for category in data:
            category_total  = [0,0]
            for parent in data[category]:
                parent_total = [0,0]
                for account in data[category][parent]:
                    parent_total[0] += data[category][parent][account]['actual']
                    parent_total[1] += data[category][parent][account]['budget']
                data[category][parent][f"Total {parent}"] = {'actual': parent_total[0], 'budget': parent_total[1]}
                category_total[0] += parent_total[0]
                category_total[1] += parent_total[1]
            data[category]['Total'] = {f'TOTAL {category}':{'actual': category_total[0], 'budget': category_total[1]}}

            if category == 'Income' or category == 'Other Income':
                income_total[0] += category_total[0]
                income_total[1] += category_total[1]
            else:
                expense_total[0] += category_total[0]
                expense_total[1] += category_total[1]

        grand_total[0] = income_total[0] - expense_total[0]
        grand_total[1] = income_total[1] - expense_total[1]

        income_var  = income_total[0]  / income_total[1]  if income_total[1]  != 0 else NA
        expense_var = expense_total[0] / expense_total[1] if expense_total[1] != 0 else NA
        grand_var = grand_total[0] / grand_total[1] if grand_total[1] != 0 else NA
             
        summary = { 'Income Total':  {'actual':  income_total[0],   'budget': income_total[1],
                                     'variance': income_total[0]    - income_total[1],
                                     'var %':    income_var},
                    'Expense Total': {'actual':  expense_total[0],  'budget': expense_total[1],
                                     'variance': expense_total[0]   - expense_total[1],
                                     'var %':    expense_var},
                    'Total (Net Surplus)':     {'actual':  grand_total[0],    'budget': grand_total[1],
                                     'variance': grand_total[0]     - grand_total[1],
                                     'var %':    grand_var}}
    

        
        station = {}    # Stations dictionary to be translated into dataframe
        for         category    in data:
            for     parent      in data[category]:
                for account     in data[category][parent]:
                    station[(category, parent, account)] = data[category][parent][account]


        for item in station:
                    print(item)
                    budget = station[item]['budget']
                    actual = station[item]['actual']
                    station[item]['variance'] = actual - budget
                    try:
                        station[item]['var %'] = actual / budget
                    except(ZeroDivisionError):
                         station[item]['var %'] = NA


        df = DataFrame().from_dict(station, 'index')
        df['actual']    = to_numeric(df['actual']).map(as_currency, currency=currency[3:].strip("( )"))
        df['budget']    = to_numeric(df['budget']).map(as_currency, currency=currency[3:].strip("( )"))
        df['variance']  = to_numeric(df['variance']).map(as_currency, currency=currency[3:].strip("( )"))
        df['var %']     = to_numeric(df['var %']).map(percentage)
        # df['category'] = df.index
        set_option('display.max_colwidth', None)
        red_print(df, text_colors['MAGENTA']) 
        for i in range(df.index.nlevels):
            red_print(df.index.get_level_values(i))

        for col1 in df.index.get_level_values(0).unique():
            print(col1)
            select = df[df.index.get_level_values(0) == col1]
            for col2 in select.index.get_level_values(1).unique():
                print("   " * 1 + col2)
                select = df[df.index.get_level_values(1) == col2]
                for col3 in select.index.get_level_values(2).unique():
                    print("   " * 2 + col3)

        summary_df = DataFrame().from_dict(summary, 'index')
        summary_df['actual']   = to_numeric(summary_df['actual']  ).map(as_currency, currency=currency[3:].strip("( )"))
        summary_df['budget']   = to_numeric(summary_df['budget']  ).map(as_currency, currency=currency[3:].strip("( )"))
        summary_df['variance'] = to_numeric(summary_df['variance']).map(as_currency, currency=currency[3:].strip("( )"))
        summary_df['var %']    = to_numeric(summary_df['var %']   ).map(percentage)
        summary_df.insert(0, "category", summary_df.index)

        red_print(summary_df, text_colors['GREEN'])

        details[subsidiary] = df
        summaries[subsidiary] = summary_df

    return summaries, details
    

def main(start_year:str, end_year:str, subsidiaries:list, currency:str, directory:str, 
         toggle_convert:bool, toggle_ai = False, toggle_save = False):
    """
    The core function of this program, handles calling other functions split apart for organization. 
    """

    # TODO Make sure it starts on the fiscal year using the settings dictionary from Alias.py in case the customer does not use 1/1 start date (also requires calculating the last day)
    start_date  = f"01/01/{start_year}"
    end_date    = f"31/12/{ end_year }"

    subsidiaries = getSubsidiary(subsidiaries)

    summaries, details = budget_details(start_date, end_date, subsidiaries, toggle_convert, currency)

    story = [f'<font color="{COLORS["fgc"]}">Budget V. Actual</font>',
        [(f"Fiscal Year {start_year}" if start_year == end_year else f"Fiscal Years {start_year} - {end_year}") + f" | Currency: {currency}",
            ["Section 1: Summary", *[([subsidiary, [summaries[subsidiary]]]) for subsidiary in summaries], 
             "Section 2: Details", *[([subsidiary, [details[subsidiary]]]) for subsidiary in details]
    ]]]

    view_story(story)
    
    build_pdf(story, directory + "BudgetVActual.pdf")

    return

if __name__ == "__main__":
    main(start_year=2025,
         end_year=2026,
         subsidiaries=["Consolidated", "Subsidiary 1", "Subsidiary 2"],
         currency="GBP (\u00A3)",
         directory="",
         toggle_convert=True,
         toggle_ai=False,
         toggle_save=False)