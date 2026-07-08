if __name__ == "__main__":
    # Run directly (e.g. `python CashFlowStatement.py`) rather than imported via
    # GUI.py, so src/ isn't already on sys.path — add it so the package-qualified
    # imports below can resolve.
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pandas import DataFrame, Series, concat, to_numeric
from numpy import sum
from Alias import alias
from numpy import nan
from API_Clients.ClaudeClient import ask
from Reports.PDF_Creator import buildPDF
from Styles import COLORS, currency
import QueryHandler as q
from concurrent.futures import ThreadPoolExecutor



def sumActivityCategory():
    print("")

def operatingActivities(start_date, end_date, subsidiaries):
    
    # for subsidiary in subsidiaries:
    #     data = DataFrame(q.cashflow1b(start_date, end_date, subsidiaries[subsidiary][0])[0])

    index = []

    opAc = DataFrame()
    def buildColumn(subsidiary:str):
        """
        Pulls operating activity and net income data, then creates a one column Data Frame. Meant to be used to break down DataFrame construction by subsidiary, then concatonated together.

        :param subsidiary: the ID of the desired subsidiary, used as a key for the subsidiaries dictionary
        :type subsidiary: string
        :returns: A one column DataFrame for the specified subsidiary
        :rtype: DataFrame
        """

        # Pulls Operating Activity data for the subsidiary
        data = q.operatingActivities(start=start_date, end=end_date, subsidiary=subsidiaries[subsidiary][0])
        # Pulls Net Income for the subsidiary
        net = q.getNetIncome(fiscal_year=start_date, start_date=end_date, subsidiary_id=subsidiaries[subsidiary])
        net = DataFrame(net)                          # Transforms data into a DF
        net["amount"] = to_numeric(net["amount"])     # Transforms amount column into numerical values for calculations
        net = DataFrame({"amount":net["amount"].sum()}, index=["Net Income"]) # Sums all Net Income activity

        df = DataFrame(data=data)

        df.set_index("account", drop=True, inplace=True) 
        df["amount"] = to_numeric(df["amount"])

        df = concat([df, 
                     DataFrame({"amount":
                                df.loc["Tax on Purchases"]["amount"] + df.loc["Tax on Sales"]["amount"]}, 
                                index=["Sales Tax Payable"])])

        df.drop("Tax on Purchases", axis=0, inplace=True)
        df.drop("Tax on Sales", axis=0, inplace=True)

        df = concat([df, DataFrame({"amount":df["amount"].sum()}, index=["Total Adjustments"])])

        df = df.reindex(["Accounts Receivable", "Pledges Receivable", "Grants Receivable", 
                         "Inventory Asset", "Prepaid Expenses", "Accounts Payable", 
                         "Sales Tax Payable", "Total Adjustments"], fill_value=nan)

        total_operating = sum([net["amount"], df.loc["Total Adjustments"]])
        df = concat([DataFrame({"amount":net["amount"]}, index=["Net Income"]), df, 
                     DataFrame({"amount":total_operating}, 
                               index = ["Total Operating Activities"])])
        
        return df

    threads = {}
    with ThreadPoolExecutor(max_workers=len(subsidiaries)) as ex:
        for subsidiary in subsidiaries:
            threads[subsidiary] = ex.submit(buildColumn, subsidiary)
    
    for subsidiary in threads.keys():
        opAc[subsidiary] = threads[subsidiary].result()
    
    opAc = opAc.map(currency, currency="$")
    opAc = opAc.replace(nan, "-")
    print(opAc)
    opAc.insert(0,"category", opAc.index)
    return opAc


def investingActivities():
    ""







def main(start_date:list = ["1","1","2026"], 
         end_date:list = ["30","6","2026"],
         subsidiaries:list = ["Consolidated", "Subsidiary 1", "Subsidiary 2"]):
    start_date = f"{start_date[0]}/{start_date[1]}/{start_date[2]}"
    end_date = f"{end_date[0]}/{end_date[1]}/{end_date[2]}"

    subsidiary_IDs = q.getSubsidiary(subsidiaries)

    opAc = operatingActivities(start_date, end_date, subsidiary_IDs)


    story = [ "Consolidated Cash Flow Statement",
                [ f"Reporting Period: {start_date}-{end_date}",
                 [ "Section 1 - Cash Flow Summary",
                     ["1b. Operating Activity Details",
                         [[
                             opAc
                         ]]
                    ]]]]
    buildPDF(story, "CashFlowStatement.pdf")

if __name__ == "__main__":
    main()