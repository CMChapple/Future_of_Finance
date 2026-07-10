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
from Currency import convert_dataframe
from Reports.PDF_Creator import buildPDF
from Styles import COLORS, currency, text_colors, red_print, months
import QueryHandler as q
from concurrent.futures import ThreadPoolExecutor



def sumActivityCategory():
    print("")

def operating_activities(start_date, end_date, subsidiaries, native_currency, display_currency, convert=False):

    index = []

    opAc = DataFrame()
    def build_column(subsidiary:str):
        """
        Pulls operating activity and net income data, then creates a one column Data Frame. Meant to be used to break down DataFrame construction by subsidiary, then concatonated together.

        :param subsidiary: the ID of the desired subsidiary, used as a key for the subsidiaries dictionary
        :type subsidiary: string
        :returns: A one column DataFrame for the specified subsidiary
        :rtype: DataFrame
        """

        # Pulls Operating Activity data for the subsidiary
        data = q.operatingActivities(start=start_date, end=end_date, subsidiary=subsidiaries[subsidiary])
        # Pulls Net Income for the subsidiary
        net = q.getCategories(["Net Income"], start_date=start_date, end_date=end_date, subsidiary_id=subsidiaries[subsidiary], group_by="ap.enddate, category")

        net = DataFrame(net)                          # Transforms data into a DF
        net["amount"] = to_numeric(net["amount"])     # Transforms amount column into numerical values for calculations
        net = net.rename(columns={'category':'account'})

        df = DataFrame(data=data)
        df = concat([df,net])
        
        df = df.reset_index(drop=True)
        
        df["amount"] = to_numeric(df["amount"])
        
        # Converts currency from native to display based on period, then sums periods for each account
        if convert:
            convert_dataframe(df, native_currency, display_currency)
        df = df.groupby("account", as_index=False).agg(amount=("amount", 'sum'))

        # Set index to account for descriptive parsing
        df.set_index("account", drop=True, inplace=True) 


        # Creates Sales Tax Payables row from Tax on Purchases and Tax on Sales
        df = concat([df, 
                     DataFrame({"amount":
                                df.loc["Tax on Purchases"]["amount"] + df.loc["Tax on Sales"]["amount"]}, 
                                index=["Sales Tax Payable"])])


        df = df.reindex(["Net Income", "Accounts Receivable", "Pledges Receivable", "Grants Receivable", 
                         "Inventory Asset", "Prepaid Expenses", "Accounts Payable",
                         "Sales Tax Payable", "Total Adjustments", "TOTAL Operating Activities"], fill_value=nan)
        
        df.loc["Total Adjustments", "amount"] = df[df.index != "Net Income"]["amount"].sum()
                         
        print(df)

        df.loc["TOTAL Operating Activities", "amount"] = sum([df.loc["Net Income"], df.loc["Total Adjustments"]])
        
        return df, data

    threads = {}
    data = {}
    with ThreadPoolExecutor(max_workers=len(subsidiaries)) as ex:
        for subsidiary in subsidiaries:
            threads[subsidiary] = ex.submit(build_column, subsidiary)

    
    for subsidiary in threads.keys():
        opAc[subsidiary] = threads[subsidiary].result()[0]
        data[subsidiary] = threads[subsidiary].result()[1]
    
    opAc = opAc.map(currency, currency="$")
    opAc = opAc.replace(nan, "-")
    print(opAc)
    opAc.insert(0,"category", opAc.index)
    return opAc, data


def investingActivities(start_date, end_date, subsidiaries, convert, native_currency, display_currency):

    def build_column(subsidiary):
        subsidiary_id = subsidiaries[subsidiary]
        data = q.investingActivities(start_date, end_date, subsidiary_id)
        df = DataFrame(data)
        df["amount"] = to_numeric(df["amount"])

        if convert:
            convert_dataframe(df, native_currency, display_currency)

        print(alias['fixed_assets'])
        fixed_assets = alias['fixed_assets'].strip("'")

        df_fixed = df[df["type"] == fixed_assets].groupby("account").agg(amount=("amount", "sum"))
        df_other = df[df["type"] != fixed_assets].groupby("account").agg(amount=("amount", "sum"))

        fixed = {"amount": df_fixed["amount"].sum(), "account": "Total Fixed Assets"}
        other = {"amount": df_other["amount"].sum(), "account": "Total Other Assets"}
        total = {"amount": fixed["amount"] + other["amount"], "account": "TOTAL INVESTING ACTIVITY"}

        df = concat([DataFrame(fixed, index=[fixed["account"]]), df_fixed, DataFrame(other, index=[other["account"]]), df_other, DataFrame(total, index=[total["account"]])])

        df.drop(columns="account", inplace=True)

        red_print(df, text_colors['GREEN'])

        return df, data

    threads = {}
    data = {}

    opAc = DataFrame()

    with ThreadPoolExecutor(max_workers=len(subsidiaries)) as ex:
        for subsidiary in subsidiaries:
            threads[subsidiary] = ex.submit(build_column, subsidiary)

    
    for subsidiary in threads.keys():
        opAc[subsidiary] = threads[subsidiary].result()[0]
        data[subsidiary] = threads[subsidiary].result()[1]
    
    opAc = opAc.map(currency, currency="$")
    opAc = opAc.replace(nan, "-")
    print(opAc)
    opAc.insert(0,"category", opAc.index)
    return opAc, data




def main(start_date:list = ["1","1","2026"], 
         end_date:list = ["30","6","2026"],
         subsidiaries:list = ["Consolidated", "Subsidiary 1", "Subsidiary 2"],
         native_currency="GBP",
         display_currency="EUR"):
    start = f"{start_date[0]}/{start_date[1]}/{start_date[2]}"
    end = f"{end_date[0]}/{end_date[1]}/{end_date[2]}"

    subsidiary_IDs = q.getSubsidiary(subsidiaries)
    convert = True

    kwargs = {"native_currency": native_currency, "display_currency": 
              display_currency, "subsidiaries": subsidiary_IDs, "start_date":start,
              "end_date":end, "convert":convert}

    category_detail = operating_activities(**kwargs)[0]
    category_detail = concat([category_detail, investingActivities(**kwargs)[0]])

    red_print(category_detail, text_colors['BLUE'])
    summary = None


    story = [ "Consolidated Cash Flow Statement",
                [ f"{start_date[0]} {months[int(start_date[1])]}, {start_date[2]} to {end_date[0]} {months[int(end_date[1])]}, {end_date[2]}",
                 [ "Section 1 - Cash Flow Summary",
                     ["Cash Flow Summary",
                        [[
                            summary
                        ]],
                      "Cash Flow Details by Category",
                         [[
                             category_detail
                         ]]
                    ]]]]
    buildPDF(story, "CashFlowStatement.pdf")

if __name__ == "__main__":
    main()