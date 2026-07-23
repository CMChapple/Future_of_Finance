"""
:author: Christopher Chapple
:credits: Christopher Chapple
:version: 0.26.7.21
:maintainer: Christopher Chapple
:email: christopher@cloudoingood.com
:status: Development

The Future of Finance — Excel Creator.

A program that handles printing information from NetSuite onto excel sheets 
to allow the viewer to manually verify the factuality of the report and do 
more in depth analysis or trouble shoot sources of error
"""

if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
from openpyxl.styles import PatternFill, Font
from openpyxl import Workbook, load_workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from Formatting import COLORS
import QueryHandler as q



def write_df(data:list, sections:list=None, indent=0, sheets=["DATA OUTPUT"], path="/Users/chris/Documents/Documents/Future_of_Finance/sample.xlsx"):
    
    """Takes a list of dictionaries and writes the data they contain to an .xlsx file. This allows the user to read the line by line transaction data to verify the integrity of the program as well as troubleshoot potential gaps in permissions if inconsistencies arise.

    :param data: A list of dataframes. Each dataframe is to be written to a different sheet on the excel file.
    :param sections: A list of strings that relate to a column name in the df, these are used to sort the date into clean sections with section totals. This is often ['categories', 'accountsearchdisplayname']. 
    :param indent: A variable used for recursive iteration. This should not be altered outside of the method
    :param sheets: A list of sheet names. This needs to be the same length as data or an indexoutofbounds error will occur
    :param path: The path in which the output is stored
    """

    wb = Workbook()
    ws = wb.active
    

    rows = []

    for i in range(len(data)):
        df = data[i]
        if not indent:
            rows = []
            ws = wb.create_sheet(sheets[i])


        df["amount"] = pd.to_numeric(df["amount"])

        name = path.split("/")[-1].replace(".xlsx", "")

        ### Reorder the columns to keep sections at the end
        columns = df.columns.values.tolist()
        for cat in sections:
            columns.remove(cat)
        columns += sections[::-1]

        
        ws["A1"] = f"{name} Data Sheet"
        fill = PatternFill(start_color=COLORS["bgc"][1:], end_color=COLORS["bgc"][1:], fill_type="solid")
        ws["A1"].fill = fill
        ws["A1"].font = Font(color="FFFFFF", bold=True, size=18)
        alph = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L']
        last_column = alph[len(columns)-1]
        ws.merge_cells(f"A1:{last_column}1")
        

        ws.append(columns)
        fill = PatternFill(start_color=COLORS["fgc"][1:], end_color=COLORS["fgc"][1:], fill_type="solid")
        for row in ws[f"A2:{last_column}2"]:
            for cell in row:
                cell.fill = fill
                cell.font = Font(color="FFFFFF", bold=True, size=14)

        
        if sections:
            selection = sections[0]
            for section in df[selection].unique():                                  # For each section
                section_df = df[df[selection] == section].drop(columns=selection)   # Get only the data from this section
                n = len(columns) - 2
                rows.append([section_df["amount"].sum(), *(["-"] * n), section])
                if len(sections) > 1:                                               # If there are more sub-sections
                    output = write_df([section_df],   # Then recursivley call the next sub-section
                                sections=sections[1:],
                                indent = indent + 1,
                                sheets = [sheets[i]],
                                path = path)
                    if output:
                        rows += output
                else:                                                               # Else (base case) write the section
                    for row in dataframe_to_rows(section_df, index=False, header=False):
                        rows += [row]
        else:                                                                 # If there are no sections, write all data
            for row in dataframe_to_rows(section_df, index=False, header=False):
                rows += [row]
        
        if not indent:
            for row in rows:
                if type(row) == list:
                    ws.append(row)
        else:
            return rows
    wb.remove(wb.active)
    wb.save(path)
                
    

if __name__ == "main":
    df = pd.DataFrame(q.get_categories(categories=["Current Assets"], 
                            date="30/06/2026", 
                            subsidiary_id=[""], 
                            startDate="01/01/2026", 
                            group_by=None))

    df["amount"] = pd.to_numeric(df["amount"])
                        


    write_df(df = df,
            sections=["category", "accountsearchdisplayname"],
            indent="",
            sheet="Position Summary")