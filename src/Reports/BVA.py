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

from QueryHandler           import get_actual, get_budget
from Formatting             import red_print, split_dict, COLORS, text_colors
from Reports.PDF_Creator    import buildPDF as build_pdf
from Reports.ExcelCreator   import write_df as build_xl

from pandas                 import DataFrame

def budget_details(start_date:str, end_date:str, subsidiaries:list, toggle_convert:bool, currency:str):
    """
    Calls the bva query and transforms data from a list of dictionaries into a dictionary of dictionaries, then after calculations are done, the dictionary of dictionaries is then turned into a Pandas DataFrame object.
    """

    raw_budget = get_budget(start_date, end_date, subsidiaries)
    raw_actual = get_actual(start_date, end_date, subsidiaries)
    for subsidiary in subsidiaries:
        ""



def budget_summary():
    ""


def main(start_year:str, end_year:str, subsidiaries:list, currency:str, directory:str, 
         toggle_convert:bool, toggle_ai = False, toggle_save = False):
    """
    The core function of this program, handles calling other functions split apart for organization. 
    """

    # TODO Make sure it starts on the fiscal year using the settings dictionary from Alias.py in case the customer does not use 1/1 start date (also requires calculating the last day)
    start_date  = f"01/01/{start_year}"
    end_date    = f"31/12/{ end_year }"

    budget_details(start_date, end_date, subsidiaries, toggle_convert, currency)

    return

if __name__ == "__main__":
    main(start_year=2026,
         end_year=2026,
         subsidiaries=["Consolidated", "Subsidiary 1", "Subsidiary 2"],
         currency="GBP",
         directory="/",
         toggle_convert=True,
         toggle_ai=False,
         toggle_save=False)